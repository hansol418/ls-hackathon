"""다시 분석(ERD 0009, 2026-11-26): 문서를 다시 읽지 않고 지금의 요구사항·시험 항목으로 짝 → 판정 → 설명만 새 실행으로 돌린다.

문서를 다시 읽으면 요구 번호가 바뀌어 확정 이력이 끊긴다. 그래서 연구원이 고치거나 추가한 요구까지 포함한 "지금 요구"를
입력으로 쓴다. 실패하면 이 실행의 짝·판정만 지우고, 요구사항·시험 항목·확정 이력은 건드리지 않는다.
"""

from dataclasses import replace

from engine.domain.codes import ORIGIN_MANUAL
from engine.usecases.case_ports import LiveInputs
from engine.usecases.ports import AiCallFailed, SourceLocation, TextChunk
from engine.usecases.records import AnalysisFailed, RequirementRecord
from engine.usecases.save_analysis import SaveDeps, SaveOutcome, StepLog, match_judge_explain

_MANUAL_DOC = "연구원 추가"  # 연구원이 넣은 요구는 출처 문서가 없다(stored_records와 같은 이름)


def reanalyze_and_save(case_id: str, token: str | None, deps: SaveDeps) -> SaveOutcome:
    """주인 확인 → 지금 입력(성공 실행이 없으면 NoAnalysisYet) → 새 실행(진행 중이면 AnalysisExists) → 짝·판정·설명 저장."""
    case = deps.access.case_for(case_id, deps.access.user_of(token))
    inputs = deps.store.live_inputs(case.case_id)
    run_id = deps.store.start_run(case.case_id, deps.run_info())
    log = StepLog(deps.clock)
    try:
        counts = _rerun(inputs, run_id, deps, log)
    except Exception as error:
        step = error.stage if isinstance(error, AnalysisFailed) else log.current
        try:
            deps.store.discard_run(run_id)
        finally:
            deps.store.finish_run(run_id, "failed", log.failed(step, str(error)), deps.ai_summary())
        raise
    deps.store.finish_run(run_id, "succeeded", log.steps, deps.ai_summary())
    return SaveOutcome(run_id, counts)


def _rerun(inputs: LiveInputs, run_id: str, deps: SaveDeps, log: StepLog) -> dict[str, int]:
    # 문서는 다시 읽지 않는다. 연구원이 넣은 요구만 그 문장에서 조건을 뽑아 채우고, 단계 표시는 "읽기"로 남긴다
    requirements = _with_manual_conditions(inputs.requirements, deps)
    counts = {"requirements": len(requirements), "test_items": len(inputs.test_items)}
    deps.store.log_steps(run_id, log.done(counts))
    return match_judge_explain(requirements, inputs.test_items, inputs.rows, run_id, deps, log)


def _with_manual_conditions(records: tuple[RequirementRecord, ...], deps: SaveDeps) -> tuple[RequirementRecord, ...]:
    """연구원이 화면에서 넣은 요구(origin=manual)는 조건이 없어 늘 값 없음·누락으로 나왔다. 그 문장 하나를 조각 하나로
    읽기 AI에 넘겨 조건을 채운다. 행의 조건 칸은 트리거가 바꾸지 못하게 해 저장하지 않고, 다시 분석할 때마다 뽑는다.
    읽기에 실패하면 조건 없이 그대로 간다(다시 분석 전체를 멈추지 않는다)."""
    todo = [r for r in records if r.requirement.origin == ORIGIN_MANUAL and not r.requirement.conditions]
    if not todo:
        return records
    chunks = [TextChunk(SourceLocation(_MANUAL_DOC, section=r.requirement.requirement_id), r.requirement.text_original) for r in todo]
    try:
        extracted = deps.engine.extractor.extract_requirements(chunks)
    except AiCallFailed:
        return records
    found: dict[str, tuple] = {}
    for item in extracted:
        code = item.source.section or ""
        found[code] = found.get(code, ()) + tuple(item.conditions)
    return tuple(
        replace(r, requirement=replace(r.requirement, conditions=found[r.requirement.requirement_id]))
        if r in todo and found.get(r.requirement.requirement_id) else r
        for r in records
    )
