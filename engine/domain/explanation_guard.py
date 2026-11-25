"""AI 설명에 규칙 결과·원문에 없는 조건이나 숫자가 들어가면 설명을 버린다(Spec FR-043, adoption B7).

판정은 그대로 두고 설명만 "설명 없음"으로 바꾸려는 것이다. 지어낸 조건이 DR 요약으로 새어 나가는 것을 막는다.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass

from engine.domain.codes import VERIFICATION_METHOD_KEY
from engine.domain.models import Condition, Requirement, TestItem, Verdict

_NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")


@dataclass(frozen=True)
class Explanation:
    text: str
    risk: str
    supplementary_test: tuple[Condition, ...] = ()


def guard_explanation(
    explanation: Explanation, verdict: Verdict, requirement: Requirement, used_tests: Sequence[TestItem]
) -> Explanation | None:
    return None if explanation_problem(explanation, verdict, requirement, used_tests) else explanation


def explanation_problem(
    explanation: Explanation, verdict: Verdict, requirement: Requirement, used_tests: Sequence[TestItem]
) -> str | None:
    """설명을 버려야 하는 이유. 없으면 None. 걸러진 이유를 결과에 남겨 지시문을 고칠 근거로 쓴다."""
    allowed = _allowed_numbers(verdict, requirement, used_tests)
    for field, sentence in (("text", explanation.text), ("risk", explanation.risk)):
        invented = sorted(_numbers_in(sentence) - allowed)
        if invented:
            return f"{field}에 원문에 없는 숫자 {_show(invented)}"
    # 보완 시험은 요구·짝 시험에 나온 조건과 검증 방법만 쓸 수 있다(값은 위 숫자 검사로 원문에 묶인다).
    known_keys = {c.key for c in requirement.conditions} | {c.key for t in used_tests for c in t.conditions} | {VERIFICATION_METHOD_KEY}
    for condition in explanation.supplementary_test:
        if condition.key not in known_keys:
            return f"보완 시험에 원문에 없는 조건 {condition.key}"
        invented = sorted(_condition_numbers(condition) - allowed)
        if invented:
            return f"보완 시험 {condition.key}에 원문에 없는 값 {_show(invented)}"
    return None


def _show(numbers: list[float]) -> str:
    return ", ".join(f"{n:g}" for n in numbers)


def _allowed_numbers(verdict: Verdict, requirement: Requirement, used_tests: Sequence[TestItem]) -> set[float]:
    allowed = _numbers_in(requirement.text_original)
    for condition in requirement.conditions:
        allowed |= _condition_numbers(condition)
    for test_item in used_tests:
        allowed |= _numbers_in(test_item.text_original)
        for condition in test_item.conditions:
            allowed |= _condition_numbers(condition)
    for gap in verdict.missing_conditions:
        allowed |= {abs(v) for v in (gap.min, gap.max) if v is not None}
    return allowed


def _condition_numbers(condition: Condition) -> set[float]:
    return {abs(float(v)) for v in (condition.min, condition.max) if v is not None}


def _numbers_in(sentence: str) -> set[float]:
    # 부호는 보지 않는다: "-40"과 "DV-01"의 하이픈을 가려낼 수 없어서 크기만 비교한다.
    return {float(match.replace(",", "")) for match in _NUMBER.findall(sentence or "")}
