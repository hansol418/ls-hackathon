"""요구사항 하나의 판정(Spec FR-020~037). 위에서 아래로 먼저 맞는 규칙이 판정을 정한다."""

from collections.abc import Mapping, Sequence

from engine.domain.codes import (
    EDITION_INCOMPARABLE,
    LOW_MATCH_CONFIDENCE,
    MATCH_CONFIDENCE_THRESHOLD,
    METHOD_MISMATCH,
    METHOD_TEST,
    METHOD_UNSPECIFIED,
    MISSING,
    NEEDS_REVIEW,
    NEEDS_REVIEW_REASON_ORDER,
    PARTIAL,
    PARTIAL_REASON_ORDER,
    RESULT_FAIL,
    RESULT_PASS,
    SATISFIED,
    STANDARD_EDITION_KEY,
    VALUE_MISSING,
    VERIFICATION_METHOD_KEY,
)
from engine.domain.coverage import COVERED, SHORTFALL, UNDECIDABLE, ConditionOutcome, compare_condition
from engine.domain.models import Condition, Match, Requirement, TestItem, Verdict

_CATEGORY_KEYS = (VERIFICATION_METHOD_KEY, STANDARD_EDITION_KEY)


def judge_requirement(requirement: Requirement, matches: Sequence[Match], test_items: Mapping[str, TestItem]) -> Verdict:
    rid = requirement.requirement_id
    if not matches:
        return Verdict(rid, MISSING)
    usable = sorted((m for m in matches if m.confidence >= MATCH_CONFIDENCE_THRESHOLD), key=lambda m: m.test_item_id)
    if not usable:
        return Verdict(rid, NEEDS_REVIEW, (LOW_MATCH_CONFIDENCE,))
    tests = [test_items[m.test_item_id] for m in usable]
    passing = [t for t in tests if t.result == RESULT_PASS]
    if not passing:
        if all(t.result == RESULT_FAIL for t in tests):
            return Verdict(rid, MISSING, used_test_ids=tuple(t.test_item_id for t in tests))
        return Verdict(rid, NEEDS_REVIEW, (VALUE_MISSING,), used_test_ids=_ids(tests))
    confidence = min(m.confidence for m in usable if test_items[m.test_item_id].result == RESULT_PASS)
    return _judge_against_passing(requirement, passing, confidence)


def _judge_against_passing(requirement: Requirement, passing: list[TestItem], confidence: float) -> Verdict:
    rid = requirement.requirement_id
    measured = [c for c in requirement.conditions if c.key not in _CATEGORY_KEYS]
    editions_differ = _editions_differ(requirement, passing)
    base = {"used_test_ids": _ids(passing), "min_used_confidence": confidence}
    if not measured:
        reason = EDITION_INCOMPARABLE if editions_differ else VALUE_MISSING
        return Verdict(rid, NEEDS_REVIEW, (reason,), **base)
    required_method = _value_of(requirement.conditions, VERIFICATION_METHOD_KEY)
    really_tested = any(_method_of(t) == METHOD_TEST for t in passing)
    if required_method is None and not really_tested:
        return Verdict(rid, NEEDS_REVIEW, (METHOD_UNSPECIFIED,), **base)

    outcomes = [compare_condition(c, {t.test_item_id: t.conditions for t in passing}) for c in measured]
    method_mismatch = required_method == METHOD_TEST and not really_tested
    if method_mismatch:
        # 시험이 아니라 해석으로 확인했으면 해석 보고서에 없는 조건은 따로 세지 않는다(한솔 결정 2026-11-25).
        outcomes = [o for o in outcomes if not (o.status == SHORTFALL and o.absent)]
    shortfall_reasons = {o.reason for o in outcomes if o.status == SHORTFALL}
    if method_mismatch:
        shortfall_reasons.add(METHOD_MISMATCH)
    undecidable = _ordered({o.reason for o in outcomes if o.status == UNDECIDABLE}, NEEDS_REVIEW_REASON_ORDER)

    if shortfall_reasons:
        missing = tuple(m for o in outcomes if o.status == SHORTFALL for m in o.missing)
        reasons = _ordered(shortfall_reasons, PARTIAL_REASON_ORDER)
        return Verdict(rid, PARTIAL, reasons, missing, notes=undecidable, **base)
    if undecidable:
        return Verdict(rid, NEEDS_REVIEW, undecidable, **base)
    return Verdict(
        rid,
        SATISFIED,
        combined_rows=not _one_test_covers_all(measured, passing, outcomes),
        edition_value_compared=editions_differ,
        **base,
    )


def _one_test_covers_all(measured: list[Condition], passing: list[TestItem], outcomes: list[ConditionOutcome]) -> bool:
    if all(len(o.covering_test_ids) == 1 for o in outcomes) and len({o.covering_test_ids for o in outcomes}) == 1:
        return True
    for test in passing:
        alone = {test.test_item_id: test.conditions}
        if all(compare_condition(c, alone).status == COVERED for c in measured):
            return True
    return False


def _editions_differ(requirement: Requirement, passing: list[TestItem]) -> bool:
    required = _value_of(requirement.conditions, STANDARD_EDITION_KEY)
    if required is None:
        return False
    tested = {_value_of(t.conditions, STANDARD_EDITION_KEY) for t in passing} - {None}
    return bool(tested) and tested != {required}


def _method_of(test: TestItem) -> str:
    return _value_of(test.conditions, VERIFICATION_METHOD_KEY) or METHOD_TEST


def _value_of(conditions: Sequence[Condition], key: str) -> str | None:
    return next((c.value for c in conditions if c.key == key and c.value), None)


def _ordered(reasons: set, order: tuple[str, ...]) -> tuple[str, ...]:
    return tuple(r for r in order if r in reasons)


def _ids(tests: Sequence[TestItem]) -> tuple[str, ...]:
    return tuple(sorted(t.test_item_id for t in tests))
