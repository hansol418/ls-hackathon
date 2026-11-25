"""같은 ①·② 입력이면 ③ 결과가 글자 하나 다르지 않다(Spec FR-037, SC-002)."""

from dataclasses import asdict

from engine.domain.judge import judge_requirement
from engine.domain.models import Condition, Match, Requirement, TestItem


def _inputs():
    requirement = Requirement(
        requirement_id="R-001",
        conditions=(
            Condition(key="temperature", min=-40, max=85, unit="degC"),
            Condition(key="cycles", min=30),
            Condition(key="axes", items=("X", "Y", "Z")),
        ),
    )
    tests = {
        "T2": TestItem(test_item_id="T2", conditions=(Condition(key="temperature", min=0, max=85, unit="degC"),)),
        "T1": TestItem(test_item_id="T1", conditions=(Condition(key="cycles", min=15), Condition(key="axes", items=("Z",)))),
    }
    matches = [Match(test_item_id="T2", confidence=0.9), Match(test_item_id="T1", confidence=0.85)]
    return requirement, matches, tests


def test_same_input_gives_identical_result():
    first = asdict(judge_requirement(*_inputs()))
    second = asdict(judge_requirement(*_inputs()))
    assert first == second


def test_match_order_does_not_change_result():
    requirement, matches, tests = _inputs()
    assert judge_requirement(requirement, matches, tests) == judge_requirement(requirement, list(reversed(matches)), tests)
