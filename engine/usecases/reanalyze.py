"""다시 분석(ERD 0009, 2026-11-26): 문서를 다시 읽지 않고 지금의 요구사항·시험 항목으로 짝 → 판정 → 설명만 새 실행으로 돌린다.

문서를 다시 읽으면 요구 번호가 바뀌어 확정 이력이 끊긴다. 그래서 연구원이 고치거나 추가한 요구까지 포함한 "지금 요구"를
입력으로 쓴다. 실패하면 이 실행의 짝·판정만 지우고, 요구사항·시험 항목·확정 이력은 건드리지 않는다.
"""

from engine.usecases.case_ports import LiveInputs
from engine.usecases.records import AnalysisFailed
from engine.usecases.save_analysis import SaveDeps, SaveOutcome, StepLog, match_judge_explain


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
    # 문서 읽기는 하지 않았지만 화면의 단계 표시가 같은 모양이도록 "저장된 요구·시험을 씀"으로 첫 단계를 남긴다
    counts = {"requirements": len(inputs.requirements), "test_items": len(inputs.test_items)}
    deps.store.log_steps(run_id, log.done(counts))
    return match_judge_explain(inputs.requirements, inputs.test_items, inputs.rows, run_id, deps, log)
