"""짝 맞추기 나눠 동시에(엔진 속도 2차 Spec FR-107·113, SC-103). AI는 가짜."""

import threading

import pytest

from engine.domain.models import Condition, Match, Requirement, TestItem
from engine.usecases.analyze import AnalysisFailed, match_items
from engine.usecases.ports import AiCallFailed, EnginePorts, MatchResult

REQUIREMENTS = [Requirement(f"R-{n:03d}", (Condition("cycles", min=1),), "ai", f"req {n}") for n in range(1, 21)]
TESTS = [TestItem(f"T-{n:02d}", (Condition("cycles", min=1),), "pass", f"test {n}") for n in range(1, 6)]


class RecordingMatcher:
    def __init__(self, fail_on: str | None = None) -> None:
        self.calls: list[tuple[list[str], list[str]]] = []
        self.fail_on, self.lock = fail_on, threading.Lock()

    def match(self, requirements, test_items):
        with self.lock:
            self.calls.append(([r.requirement_id for r in requirements], [t.test_item_id for t in test_items]))
        if any(r.requirement_id == self.fail_on for r in requirements):
            raise AiCallFailed("짝짓기 응답에 요구사항이 없음")
        return {r.requirement_id: MatchResult((Match("T-01", 0.9),), (Match("T-01", 0.9),)) for r in requirements}


def ports(matcher) -> EnginePorts:
    return EnginePorts(None, None, matcher, None)


def test_matching_is_split_and_every_requirement_gets_a_result():
    matcher = RecordingMatcher()
    results = match_items(ports(matcher), REQUIREMENTS, TESTS)
    assert set(results) == {r.requirement_id for r in REQUIREMENTS}
    assert len(matcher.calls) >= 2
    assert sorted(rid for ids, _ in matcher.calls for rid in ids) == sorted(r.requirement_id for r in REQUIREMENTS)


def test_every_matching_call_sees_all_test_items():
    matcher = RecordingMatcher()
    match_items(ports(matcher), REQUIREMENTS, TESTS)
    assert all(tests == [t.test_item_id for t in TESTS] for _, tests in matcher.calls)


def test_one_failing_matching_batch_fails_the_stage():
    with pytest.raises(AnalysisFailed) as raised:
        match_items(ports(RecordingMatcher(fail_on="R-015")), REQUIREMENTS, TESTS)
    assert raised.value.stage == "match"


def test_no_requirements_or_no_tests_calls_nothing():
    matcher = RecordingMatcher()
    assert match_items(ports(matcher), [], TESTS) == {}
    assert match_items(ports(matcher), REQUIREMENTS, []) == {}
    assert matcher.calls == []
