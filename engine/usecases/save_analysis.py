"""검토 건 분석을 서버에서 끝까지 이어 돌리며 단계마다 저장한다(Spec-save-results FR-201~210·213).

화면이 결과를 되돌려 보내 저장하게 하면 판정을 고쳐 보낼 수 있어, AI 결과는 서버만 쓴다는 ERD 원칙을 지키려고
서버가 읽기 → 짝 → 판정 → 설명을 직접 잇는다. 도중에 실패하면 반쪽 결과를 지우고 실패 기록만 남긴다(FR-209).
"""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

from engine.usecases.analyze import judge_all, match_items
from engine.usecases.case_ports import (
    AnalysisExists,
    CaseAccess,
    CaseDocument,
    CaseToAnalyze,
    DocumentsInvalid,
    ResultStore,
    RunInfo,
    SavedRows,
)
from engine.usecases.explaining import explain_records
from engine.usecases.extraction import extract_all
from engine.usecases.ports import DocumentInput, EnginePorts
from engine.usecases.records import AnalysisFailed, AnalysisRequest, DocumentError, RequirementRecord, TestItemRecord


@dataclass(frozen=True)
class SaveDeps:
    engine: EnginePorts
    access: CaseAccess
    store: ResultStore
    run_info: Callable[[], RunInfo]
    ai_summary: Callable[[], Mapping[str, object]]  # 쓴 제공사·바꾼 이유(분석이 끝난 뒤 읽는다)
    clock: Callable[[], float]


@dataclass(frozen=True)
class SaveOutcome:
    run_id: str
    counts: dict[str, int]


class StepLog:
    """실행 기록의 단계 기록(step_log). 화면이 1~2초마다 읽어 진행을 보여 준다(FR-206)."""

    def __init__(self, clock: Callable[[], float]) -> None:
        self.clock, self.steps, self.current = clock, [], "extract"
        self._started = clock()

    def begin(self, step: str) -> None:
        self.current, self._started = step, self.clock()

    def done(self, count: object) -> list[dict]:
        self.steps.append({"step": self.current, "status": "done", "count": count, "seconds": self._elapsed()})
        return self.steps

    def failed(self, step: str, error: str) -> list[dict]:
        self.steps.append({"step": step, "status": "failed", "error": error, "seconds": self._elapsed()})
        return self.steps

    def _elapsed(self) -> float:
        return round(self.clock() - self._started, 1)


def analyze_and_save(case_id: str, token: str | None, deps: SaveDeps) -> SaveOutcome:
    """주인 확인 → 문서 확인 → 실행 기록 → 단계마다 저장. 주인·문서·중복 문제는 실행 기록을 만들기 전에 거절한다."""
    case = deps.access.case_for(case_id, deps.access.user_of(token))
    requirement_doc, test_docs = _documents_of(case)
    if deps.store.has_succeeded_run(case.case_id):
        raise AnalysisExists("succeeded")
    run_id = deps.store.start_run(case.case_id, deps.run_info())
    log = StepLog(deps.clock)
    try:
        counts = _run(case, (requirement_doc, test_docs), run_id, deps, log)
    except Exception as error:
        _record_failure(case, run_id, deps, log, error)
        raise
    deps.store.finish_run(run_id, "succeeded", log.steps, deps.ai_summary())
    return SaveOutcome(run_id, counts)


def _run(case: CaseToAnalyze, documents: tuple, run_id: str, deps: SaveDeps, log: StepLog) -> dict[str, int]:
    requirement_doc, test_docs = documents
    request = AnalysisRequest(case.kind, _input(requirement_doc, deps), tuple(_input(d, deps) for d in test_docs))
    requirements, test_items, errors = extract_all(request, deps.engine)
    _mark_parsed(case, errors, deps)
    _require_readable(requirement_doc, errors)
    rows = deps.store.save_extraction(case, requirements, test_items)
    deps.store.log_steps(run_id, log.done({"requirements": len(requirements), "test_items": len(test_items)}))
    return match_judge_explain(requirements, test_items, rows, run_id, deps, log)


def match_judge_explain(requirements: Sequence[RequirementRecord], test_items: Sequence[TestItemRecord], rows: SavedRows,
                        run_id: str, deps: SaveDeps, log: StepLog) -> dict[str, int]:
    """짝 → 판정 → 설명을 단계마다 저장한다. 첫 분석과 다시 분석(reanalyze)이 같이 쓴다."""
    log.begin("match")
    matches = match_items(deps.engine, [r.requirement for r in requirements], [t.test_item for t in test_items])
    deps.store.log_steps(run_id, log.done(sum(len(m.matches) for m in matches.values())))

    log.begin("judge")
    verdicts = judge_all(requirements, test_items, matches, deps.engine.criteria)
    verdict_rows = deps.store.save_judgement(run_id, verdicts, matches, rows)
    deps.store.log_steps(run_id, log.done(len(verdicts)))

    log.begin("explain")
    explained = explain_records(deps.engine, [r.requirement for r in requirements], [t.test_item for t in test_items], verdicts)
    deps.store.save_explanations(explained, verdict_rows)
    log.done(sum(1 for v in explained if v.explanation is not None))
    return {"requirements": len(requirements), "test_items": len(test_items), "verdicts": len(verdicts)}


def _documents_of(case: CaseToAnalyze) -> tuple[CaseDocument, tuple[CaseDocument, ...]]:
    requirement_docs = [d for d in case.documents if d.side == "requirement"]
    if len(requirement_docs) != 1:
        raise DocumentsInvalid(f"요구 문서는 하나여야 합니다(지금 {len(requirement_docs)}개). 요구 문서를 하나만 올려 주세요")
    missing = [d.file_name for d in case.documents if not d.storage_path]
    if missing:
        raise DocumentsInvalid(f"보관함에 올라가지 않은 문서: {', '.join(missing)}. 파일을 다시 올려 주세요")
    return requirement_docs[0], tuple(d for d in case.documents if d.side == "test")


def _input(document: CaseDocument, deps: SaveDeps) -> DocumentInput:
    return DocumentInput(document.document_number, document.file_name, deps.access.download(document), document.version)


def _mark_parsed(case: CaseToAnalyze, errors: tuple[DocumentError, ...], deps: SaveDeps) -> None:
    failed = {e.document_id for e in errors}
    for document in case.documents:
        deps.access.mark_parsed(document, document.document_number not in failed)


def _require_readable(requirement_doc: CaseDocument, errors: tuple[DocumentError, ...]) -> None:
    for error in errors:
        if error.document_id == requirement_doc.document_number:
            raise DocumentsInvalid(f"요구 문서를 읽지 못함({error.cause}). {error.hint}")


def _record_failure(case: CaseToAnalyze, run_id: str, deps: SaveDeps, log: StepLog, error: Exception) -> None:
    """반쪽 결과를 지우고 실패를 남긴다. 지우기가 실패해도 실패 기록은 남기려 한다(원래 오류는 호출한 쪽이 다시 올린다)."""
    step = error.stage if isinstance(error, AnalysisFailed) else log.current
    try:
        deps.store.discard_case_results(case.case_id)
    finally:
        deps.store.finish_run(run_id, "failed", log.failed(step, str(error)), deps.ai_summary())
