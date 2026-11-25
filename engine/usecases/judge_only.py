"""AI 없이 규칙 판정만: 이미 뽑힌 요구·시험 항목과 짝을 받아 판정한다(/api/py/judge, Spec FR-037·040)."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from engine.domain.bulk import bulk_exclude_reasons
from engine.domain.judge import judge_requirement
from engine.domain.models import Match, Requirement, TestItem, Verdict
from engine.usecases.ports import MatchResult


class InvalidJudgeInput(ValueError):
    def __init__(self, where: str, cause: str) -> None:
        super().__init__(f"{where}: {cause}")
        self.where, self.cause = where, cause


@dataclass(frozen=True)
class JudgedRequirement:
    verdict: Verdict
    bulk_exclude_reasons: tuple[str, ...]
    candidates: tuple[Match, ...]


def judge_extracted(
    requirements: Sequence[Requirement], test_items: Sequence[TestItem], match_results: Mapping[str, MatchResult]
) -> tuple[JudgedRequirement, ...]:
    tests_by_id = _unique({t.test_item_id: t for t in test_items}, len(test_items), "test_items")
    _unique({r.requirement_id: r for r in requirements}, len(requirements), "requirements")
    _check_references(requirements, tests_by_id, match_results)
    judged = []
    for requirement in requirements:
        found = match_results.get(requirement.requirement_id, MatchResult((), ()))
        verdict = judge_requirement(requirement, found.matches, tests_by_id)
        judged.append(JudgedRequirement(verdict, bulk_exclude_reasons(verdict, requirement), found.candidates[:3]))
    return tuple(judged)


def _unique(by_id: dict, count: int, where: str) -> dict:
    if len(by_id) != count:
        raise InvalidJudgeInput(where, "ID가 겹치는 항목이 있다")
    return by_id


def _check_references(requirements: Sequence[Requirement], tests_by_id: dict, match_results: Mapping[str, MatchResult]) -> None:
    known_requirements = {r.requirement_id for r in requirements}
    for requirement_id, result in match_results.items():
        if requirement_id not in known_requirements:
            raise InvalidJudgeInput("matches", f"요구사항 {requirement_id}이(가) requirements에 없다")
        for match in (*result.matches, *result.candidates):
            if match.test_item_id not in tests_by_id:
                raise InvalidJudgeInput("matches", f"{requirement_id}의 짝 시험 항목 {match.test_item_id}이(가) test_items에 없다")
