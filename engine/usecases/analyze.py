"""분석 한 번: 읽기·조건 뽑기(AI, 동시에) → 짝짓기(AI) → 판정(규칙) → 설명(AI, 동시에, 걸러냄). Spec FR-050~052.

explain=False면 판정까지만 하고 설명은 비워 둔다. 화면은 판정을 먼저 보여 주고 explain_verdicts로 설명을 채운다.
"""

from collections.abc import Sequence
from dataclasses import replace

from engine.domain.bulk import bulk_exclude_reasons
from engine.domain.criteria import CriterionRange, expand_standard_codes
from engine.domain.judge import judge_requirement
from engine.domain.models import Requirement, TestItem
from engine.usecases.explaining import explain_records, explain_verdicts
from engine.usecases.extraction import assign_test_item_ids, extract_all
from engine.usecases.ports import EnginePorts, MatchResult
from engine.usecases.records import (
    CASE_KINDS,
    AnalysisFailed,
    AnalysisRequest,
    AnalysisResult,
    DocumentError,
    RequirementRecord,
    TestItemRecord,
    VerdictRecord,
    call_ai,
)

__all__ = [
    "AnalysisFailed",
    "AnalysisRequest",
    "AnalysisResult",
    "DocumentError",
    "RequirementRecord",
    "TestItemRecord",
    "VerdictRecord",
    "analyze",
    "assign_test_item_ids",
    "explain_records",
    "explain_verdicts",
    "match_items",
]


def analyze(request: AnalysisRequest, ports: EnginePorts, explain: bool = True) -> AnalysisResult:
    if request.case_kind not in CASE_KINDS:
        raise ValueError(f"검토 건 종류는 {CASE_KINDS} 중 하나여야 한다: {request.case_kind!r}")
    requirements, test_items, errors = extract_all(request, ports)
    matches = match_items(ports, [r.requirement for r in requirements], [t.test_item for t in test_items])
    verdicts = judge_all(requirements, test_items, matches, ports.criteria)
    result = AnalysisResult(request.case_kind, requirements, test_items, verdicts, errors)
    return explain_verdicts(result, ports) if explain else result


def match_items(ports: EnginePorts, requirements: Sequence[Requirement], test_items: Sequence[TestItem]) -> dict[str, MatchResult]:
    """짝짓기(AI). 요구나 시험 항목이 없으면 AI를 부르지 않는다."""
    if not requirements or not test_items:
        return {}
    return call_ai("match", lambda: ports.matcher.match(list(requirements), list(test_items)))


def judge_all(
    requirements: Sequence[RequirementRecord], test_items: Sequence[TestItemRecord], matches: dict[str, MatchResult],
    criteria: Sequence[CriterionRange] = (),
) -> tuple[VerdictRecord, ...]:
    """판정(규칙, AI 없음). 분석 응답과 분석 결과 저장이 같은 판정을 쓴다.
    criteria(판정 기준표)가 있으면 규격 코드만 적은 요구를 그 값으로 풀어 판정한다(S9)."""
    tests_by_id = {record.test_item.test_item_id: record.test_item for record in test_items}
    return tuple(_judge_one(record.requirement, matches, tests_by_id, criteria) for record in requirements)


def _judge_one(requirement: Requirement, matches: dict, tests_by_id: dict, criteria: Sequence[CriterionRange]) -> VerdictRecord:
    found = matches.get(requirement.requirement_id, MatchResult((), ()))
    known = tuple(m for m in found.matches if m.test_item_id in tests_by_id)
    expanded, note = expand_standard_codes(requirement, criteria)
    verdict = judge_requirement(expanded, known, tests_by_id)
    if note:
        verdict = replace(verdict, notes=verdict.notes + (note,))
    return VerdictRecord(verdict, bulk_exclude_reasons(verdict, requirement), found.candidates[:3], None)
