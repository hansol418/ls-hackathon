"""분석 한 번: 읽기·조건 뽑기(AI, 동시에) → 짝짓기(AI) → 판정(규칙) → 설명(AI, 동시에, 걸러냄). Spec FR-050~052.

explain=False면 판정까지만 하고 설명은 비워 둔다. 화면은 판정을 먼저 보여 주고 explain_verdicts로 설명을 채운다.
"""

from collections.abc import Sequence

from engine.domain.bulk import bulk_exclude_reasons
from engine.domain.judge import judge_requirement
from engine.domain.models import Requirement, TestItem
from engine.usecases.batching import run_stage
from engine.usecases.explaining import explain_records, explain_verdicts
from engine.usecases.extraction import MAX_PARALLEL_AI, assign_test_item_ids, extract_all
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

# 짝 맞추기 한 번에 넣는 요구사항 수(엔진 속도 2차 FR-107). 2026-11-25 로컬 실측에서 2·4는 짝 맞추기 약 3초로 비슷했고
# 4가 호출 수(시험 항목 목록 반복)가 적다.
MATCH_BATCH_SIZE = 4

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
    tests_by_id = {record.test_item.test_item_id: record.test_item for record in test_items}
    verdicts = tuple(_judge_one(record.requirement, matches, tests_by_id) for record in requirements)
    result = AnalysisResult(request.case_kind, requirements, test_items, verdicts, errors)
    return explain_verdicts(result, ports) if explain else result


def match_items(ports: EnginePorts, requirements: Sequence[Requirement], test_items: Sequence[TestItem]) -> dict[str, MatchResult]:
    """짝짓기(AI). 요구사항을 묶음으로 나눠 동시에 부르고, 묶음마다 시험 항목 전체를 준다(엔진 속도 2차 FR-107).
    요구나 시험 항목이 없으면 AI를 부르지 않는다."""
    if not requirements or not test_items:
        return {}
    tests = list(test_items)
    batches = [list(requirements[i:i + MATCH_BATCH_SIZE]) for i in range(0, len(requirements), MATCH_BATCH_SIZE)]
    per_batch = call_ai("match", lambda: run_stage(batches, lambda batch: ports.matcher.match(batch, tests),
                                                   ports.providers, MAX_PARALLEL_AI))
    return {rid: result for results in per_batch for rid, result in results.items()}


def _judge_one(requirement: Requirement, matches: dict, tests_by_id: dict) -> VerdictRecord:
    found = matches.get(requirement.requirement_id, MatchResult((), ()))
    known = tuple(m for m in found.matches if m.test_item_id in tests_by_id)
    verdict = judge_requirement(requirement, known, tests_by_id)
    return VerdictRecord(verdict, bulk_exclude_reasons(verdict, requirement), found.candidates[:3], None)
