"""분석 한 번: 읽기 → 조건 뽑기(AI) → 짝짓기(AI) → 판정(규칙) → 설명(AI, 걸러냄). Spec FR-050~052."""

from collections.abc import Sequence
from dataclasses import dataclass

from engine.domain.bulk import bulk_exclude_reasons
from engine.domain.codes import SATISFIED
from engine.domain.explanation_guard import Explanation, explanation_problem
from engine.domain.judge import judge_requirement
from engine.domain.models import Match, Requirement, TestItem, Verdict
from engine.usecases.ports import (
    AiCallFailed,
    DocumentInput,
    EnginePorts,
    ExtractedTestItem,
    MatchResult,
    SourceLocation,
    TextChunk,
)

CASE_KINDS = ("same_project", "carry_over")
_RETRY_HINT = "잠시 뒤 '다시 분석'을 눌러 주세요. 계속 실패하면 문서를 나눠 올려 주세요."


class AnalysisFailed(Exception):
    def __init__(self, stage: str, cause: str, hint: str) -> None:
        super().__init__(f"[{stage}] {cause} — {hint}")
        self.stage, self.cause, self.hint = stage, cause, hint


@dataclass(frozen=True)
class AnalysisRequest:
    case_kind: str
    requirement_document: DocumentInput
    test_documents: tuple[DocumentInput, ...]


@dataclass(frozen=True)
class DocumentError:
    document_id: str
    filename: str
    error_code: str
    cause: str
    hint: str


@dataclass(frozen=True)
class RequirementRecord:
    requirement: Requirement
    source: SourceLocation
    category: str
    language: str


@dataclass(frozen=True)
class TestItemRecord:
    __test__ = False  # pytest가 이름 때문에 시험 클래스로 착각하지 않게 한다

    test_item: TestItem
    source: SourceLocation


@dataclass(frozen=True)
class VerdictRecord:
    verdict: Verdict
    bulk_exclude_reasons: tuple[str, ...]
    candidates: tuple[Match, ...]
    explanation: Explanation | None
    explanation_note: str | None = None  # 설명이 없을 때 그 이유(AI 실패, 걸러짐)


@dataclass(frozen=True)
class AnalysisResult:
    case_kind: str
    requirements: tuple[RequirementRecord, ...]
    test_items: tuple[TestItemRecord, ...]
    verdicts: tuple[VerdictRecord, ...]
    document_errors: tuple[DocumentError, ...]


def analyze(request: AnalysisRequest, ports: EnginePorts) -> AnalysisResult:
    if request.case_kind not in CASE_KINDS:
        raise ValueError(f"검토 건 종류는 {CASE_KINDS} 중 하나여야 한다: {request.case_kind!r}")
    errors: list[DocumentError] = []
    requirement_chunks = _read(ports, [request.requirement_document], errors)
    test_chunks = _read(ports, list(request.test_documents), errors)
    requirements = _extract_requirements(ports, requirement_chunks)
    test_items = _extract_test_items(ports, test_chunks)
    matches = _match(ports, requirements, test_items)
    tests_by_id = {record.test_item.test_item_id: record.test_item for record in test_items}
    verdicts = tuple(_judge_one(ports, record.requirement, matches, tests_by_id) for record in requirements)
    return AnalysisResult(request.case_kind, requirements, test_items, verdicts, tuple(errors))


def _read(ports: EnginePorts, documents: Sequence[DocumentInput], errors: list[DocumentError]) -> list[TextChunk]:
    chunks: list[TextChunk] = []
    for document in documents:
        result = ports.reader.read(document)
        if result.error_code:
            errors.append(DocumentError(document.document_id, document.filename, result.error_code, result.cause, result.hint))
            continue
        chunks.extend(result.chunks)
    return chunks


def _extract_requirements(ports: EnginePorts, chunks: list[TextChunk]) -> tuple[RequirementRecord, ...]:
    if not chunks:
        return ()
    extracted = _call_ai("extract", lambda: ports.extractor.extract_requirements(chunks))
    return tuple(
        RequirementRecord(Requirement(f"R-{n:03d}", item.conditions, "ai", item.text_original), item.source, item.category, item.language)
        for n, item in enumerate(extracted, start=1)
    )


def _extract_test_items(ports: EnginePorts, chunks: list[TextChunk]) -> tuple[TestItemRecord, ...]:
    if not chunks:
        return ()
    extracted = _call_ai("extract", lambda: ports.extractor.extract_test_items(chunks))
    ids = assign_test_item_ids(extracted)
    return tuple(
        TestItemRecord(TestItem(test_id, item.conditions, item.result, item.text_original), item.source)
        for test_id, item in zip(ids, extracted)
    )


def assign_test_item_ids(extracted: Sequence[ExtractedTestItem]) -> list[str]:
    """문서의 시험 번호를 그대로 쓴다(정답·화면과 같은 번호). 번호가 없거나 겹치면 엔진 번호 T-nnn을 붙인다."""
    labels = [item.label.strip() for item in extracted]
    taken = {label for label in labels if label}
    used: set[str] = set()
    ids = []
    for n, label in enumerate(labels, start=1):
        test_id = label if label and label not in used else _fresh(f"T-{n:03d}", taken | used)
        used.add(test_id)
        ids.append(test_id)
    return ids


def _fresh(candidate: str, taken: set[str]) -> str:
    suffix, test_id = 2, candidate
    while test_id in taken:
        test_id, suffix = f"{candidate}#{suffix}", suffix + 1
    return test_id


def _match(ports: EnginePorts, requirements: tuple, test_items: tuple) -> dict[str, MatchResult]:
    if not requirements or not test_items:
        return {}
    plain_requirements = [r.requirement for r in requirements]
    plain_tests = [t.test_item for t in test_items]
    return _call_ai("match", lambda: ports.matcher.match(plain_requirements, plain_tests))


def _judge_one(ports: EnginePorts, requirement: Requirement, matches: dict, tests_by_id: dict) -> VerdictRecord:
    found = matches.get(requirement.requirement_id, MatchResult((), ()))
    known = tuple(m for m in found.matches if m.test_item_id in tests_by_id)
    verdict = judge_requirement(requirement, known, tests_by_id)
    explanation, note = None, None
    if verdict.verdict != SATISFIED:
        used_tests = [tests_by_id[t] for t in verdict.used_test_ids]
        explanation, note = _explain(ports, requirement, verdict, used_tests)
    return VerdictRecord(verdict, bulk_exclude_reasons(verdict, requirement), found.candidates[:3], explanation, note)


def _explain(
    ports: EnginePorts, requirement: Requirement, verdict: Verdict, used_tests: list[TestItem]
) -> tuple[Explanation | None, str | None]:
    # 설명은 판정의 보조라서, 실패하거나 걸러지면 판정은 그대로 두고 "설명 없음"과 그 이유를 남긴다.
    try:
        explanation = ports.explainer.explain(requirement, verdict, used_tests)
    except AiCallFailed as error:
        return None, f"설명 AI 실패: {error}"
    problem = explanation_problem(explanation, verdict, requirement, used_tests)
    return (None, f"설명 걸러짐: {problem}") if problem else (explanation, None)


def _call_ai(stage: str, call):
    try:
        return call()
    except AiCallFailed as error:
        raise AnalysisFailed(stage, str(error), _RETRY_HINT) from error
