"""요구사항 하나의 판정(Spec FR-020~037). 위에서 아래로 먼저 맞는 규칙이 판정을 정한다."""

from collections.abc import Mapping, Sequence
from dataclasses import replace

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
    STANDARD_KEY,
    VALUE_MISSING,
    VERIFICATION_METHOD_KEY,
)
from engine.domain.coverage import COVERED, SHORTFALL, UNDECIDABLE, ConditionOutcome, compare_condition
from engine.domain.editions import split_by_edition
from engine.domain.models import Condition, Match, Requirement, TestItem, Verdict
from engine.domain.units import GRADE_KEYS, may_split_across_rows

_CATEGORY_KEYS = (VERIFICATION_METHOD_KEY, STANDARD_KEY)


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
    same_edition, other_edition = split_by_edition(requirement, passing)
    if not other_edition:
        return _judge_rows(requirement, passing, confidence)
    if same_edition:
        # 요구와 같은 판의 행만으로 덮이면 다른 판 행은 보지 않는다(S7 규칙 4).
        alone = _judge_rows(requirement, same_edition, confidence)
        if alone.verdict == SATISFIED:
            return alone
    return _with_edition_doubt(_judge_rows(requirement, passing, confidence))


def _with_edition_doubt(verdict: Verdict) -> Verdict:
    """판이 다른 행이 판정에 쓰였다: 부족이 있으면 부분 검증(판 차이는 메모), 아니면 확인 필요(S7 규칙 2·3)."""
    if verdict.verdict == PARTIAL:
        return replace(verdict, notes=_ordered(set(verdict.notes) | {EDITION_INCOMPARABLE}, NEEDS_REVIEW_REASON_ORDER))
    kept = set(verdict.reasons) - {VALUE_MISSING} if verdict.verdict == NEEDS_REVIEW else set()
    reasons = _ordered(kept | {EDITION_INCOMPARABLE}, NEEDS_REVIEW_REASON_ORDER)
    return replace(verdict, verdict=NEEDS_REVIEW, reasons=reasons, missing_conditions=(), combined_rows=False)


def _judge_rows(requirement: Requirement, passing: list[TestItem], confidence: float) -> Verdict:
    rid = requirement.requirement_id
    measured = [c for c in requirement.conditions if c.key not in _CATEGORY_KEYS]
    base = {"used_test_ids": _ids(passing), "min_used_confidence": confidence}
    if not measured:
        return Verdict(rid, NEEDS_REVIEW, (VALUE_MISSING,), **base)
    required_method = _value_of(requirement.conditions, VERIFICATION_METHOD_KEY)
    really_tested = any(_method_of(t) == METHOD_TEST for t in passing)
    if required_method is None and not really_tested:
        return Verdict(rid, NEEDS_REVIEW, (METHOD_UNSPECIFIED,), **base)

    outcomes = [compare_condition(c, {t.test_item_id: t.conditions for t in passing}) for c in measured]
    method_mismatch = required_method == METHOD_TEST and not really_tested
    if method_mismatch:
        # 시험이 아니라 해석으로 확인했으면 해석 보고서에 없는 조건은 따로 세지 않는다(한솔 결정 2026-11-25).
        outcomes = [o for o in outcomes if not o.absent]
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
    combined = not _one_test_covers_all(measured, passing, outcomes)
    if combined and len(passing) > 1 and _shared_stress_split(measured, passing, outcomes):
        return _judge_rows(requirement, [_best_single_row(measured, passing)], confidence)
    return Verdict(rid, SATISFIED, combined_rows=combined, **base)


def _shared_stress_split(measured: list[Condition], passing: list[TestItem], outcomes: list[ConditionOutcome]) -> bool:
    """여러 행을 합쳐 덮었는데, 덮는 데 쓴 행 중 하나라도 한 시험에 같이 거는 조건을 스스로 못 덮으면 참(S10)."""
    shared = [c for c in measured if not may_split_across_rows(c.key)]
    used = {test_id for o in outcomes for test_id in o.covering_test_ids}
    rows = {t.test_item_id: t for t in passing if t.test_item_id in used}
    return any(compare_condition(c, {tid: row.conditions}).status != COVERED for tid, row in rows.items() for c in shared)


def _best_single_row(measured: list[Condition], passing: list[TestItem]) -> TestItem:
    """조건을 가장 많이 덮는 한 행. 동점이면 요구 등급(전압 등)을 덮는 행, 그다음 번호 순(판정 기준서 S10)."""
    def score(test: TestItem) -> tuple:
        alone = {test.test_item_id: test.conditions}
        covered = [c for c in measured if compare_condition(c, alone).status == COVERED]
        grade = sum(1 for c in covered if c.key in GRADE_KEYS)
        return (-len(covered), -grade, test.test_item_id)

    return min(passing, key=score)


def _one_test_covers_all(measured: list[Condition], passing: list[TestItem], outcomes: list[ConditionOutcome]) -> bool:
    if all(len(o.covering_test_ids) == 1 for o in outcomes) and len({o.covering_test_ids for o in outcomes}) == 1:
        return True
    for test in passing:
        alone = {test.test_item_id: test.conditions}
        if all(compare_condition(c, alone).status == COVERED for c in measured):
            return True
    return False


def _method_of(test: TestItem) -> str:
    return _value_of(test.conditions, VERIFICATION_METHOD_KEY) or METHOD_TEST


def _value_of(conditions: Sequence[Condition], key: str) -> str | None:
    return next((c.value for c in conditions if c.key == key and c.value), None)


def _ordered(reasons: set, order: tuple[str, ...]) -> tuple[str, ...]:
    return tuple(r for r in order if r in reasons)


def _ids(tests: Sequence[TestItem]) -> tuple[str, ...]:
    return tuple(sorted(t.test_item_id for t in tests))
