"""판정 설명 쓰기. 판정을 먼저 보여 주고 설명은 나중에, 여러 개를 동시에 쓴다(속도 결정 2026-11-25 한솔)."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

from engine.domain.codes import SATISFIED
from engine.domain.explanation_guard import Explanation, explanation_problem
from engine.domain.models import Requirement, TestItem, Verdict
from engine.usecases.ports import AiCallFailed, EnginePorts
from engine.usecases.records import AnalysisResult, VerdictRecord

MAX_PARALLEL_EXPLANATIONS = 8


def explain_verdicts(result: AnalysisResult, ports: EnginePorts) -> AnalysisResult:
    requirements = {r.requirement.requirement_id: r.requirement for r in result.requirements}
    tests = {t.test_item.test_item_id: t.test_item for t in result.test_items}

    def explain_one(record: VerdictRecord) -> VerdictRecord:
        if record.verdict.verdict == SATISFIED:
            return record
        used_tests = [tests[t] for t in record.verdict.used_test_ids]
        explanation, note = _explain(ports, requirements[record.verdict.requirement_id], record.verdict, used_tests)
        return replace(record, explanation=explanation, explanation_note=note)

    with ThreadPoolExecutor(max_workers=MAX_PARALLEL_EXPLANATIONS) as pool:
        verdicts = tuple(pool.map(explain_one, result.verdicts))
    return replace(result, verdicts=verdicts)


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
