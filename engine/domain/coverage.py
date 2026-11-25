"""요구 조건 하나를 짝 시험들의 같은 키 조건과 비교한다(Spec 부록 A 비교 방식, FR-025·026·028~032)."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from engine.domain.codes import (
    BELOW_CRITERIA,
    CONDITION_SUBSET,
    INSUFFICIENT_SAMPLES,
    UNIT_UNCONVERTIBLE,
    VALUE_MISSING,
)
from engine.domain.directions import tested_tokens, uncovered
from engine.domain.models import Condition, MissingCondition
from engine.domain.units import AT_LEAST, AT_MOST, ITEMS, UnitUnconvertible, comparison_mode, from_base, to_base, unit_kind

COVERED = "covered"
SHORTFALL = "shortfall"
UNDECIDABLE = "undecidable"

Interval = tuple[float, float]


@dataclass(frozen=True)
class ConditionOutcome:
    status: str
    reason: str | None = None
    missing: tuple[MissingCondition, ...] = ()
    covering_test_ids: tuple[str, ...] = ()
    absent: bool = False  # 짝 시험 어디에도 이 조건 키가 없음


def compare_condition(required: Condition, tests: Mapping[str, Condition | Sequence[Condition]]) -> ConditionOutcome:
    """tests는 시험 항목 ID → 그 시험의 조건(하나 또는 여럿). 키가 다른 조건은 무시한다."""
    present = {}
    for test_id in sorted(tests):
        same_key = tuple(c for c in _as_tuple(tests[test_id]) if c.key == required.key)
        if same_key:
            present[test_id] = same_key
    if comparison_mode(required.key) == ITEMS:
        return _compare_items(required, present)
    if not required.has_number():
        return ConditionOutcome(UNDECIDABLE, VALUE_MISSING)
    try:
        required_kind = unit_kind(required.key, required.unit)
    except UnitUnconvertible:
        return ConditionOutcome(UNDECIDABLE, UNIT_UNCONVERTIBLE)
    if not present:
        return _absent(required)
    intervals, problem = _comparable_intervals(required, required_kind, present)
    if not intervals:
        return ConditionOutcome(UNDECIDABLE, problem)
    mode = comparison_mode(required.key)
    if mode == AT_LEAST:
        return _compare_at_least(required, intervals)
    if mode == AT_MOST:
        return _compare_at_most(required, intervals)
    return _compare_range(required, intervals)


def _as_tuple(value: Condition | Sequence[Condition]) -> tuple[Condition, ...]:
    return (value,) if isinstance(value, Condition) else tuple(value)


def _bounds(condition: Condition) -> Interval:
    low = condition.min if condition.min is not None else condition.max
    high = condition.max if condition.max is not None else condition.min
    return low, high


def _base_interval(condition: Condition) -> Interval:
    low, high = _bounds(condition)
    return to_base(condition.key, low, condition.unit), to_base(condition.key, high, condition.unit)


def _comparable_intervals(required: Condition, kind: str, present: dict) -> tuple[dict[str, list[Interval]], str]:
    intervals: dict[str, list[Interval]] = {}
    problem = VALUE_MISSING
    for test_id, conditions in present.items():
        for condition in conditions:
            if not condition.has_number():
                continue
            try:
                same_kind = unit_kind(condition.key, condition.unit) == kind
            except UnitUnconvertible:
                same_kind = False
            if not same_kind:
                problem = UNIT_UNCONVERTIBLE
                continue
            intervals.setdefault(test_id, []).append(_base_interval(condition))
    return intervals, problem


def _absent(required: Condition) -> ConditionOutcome:
    low, high = _bounds(required)
    gap = MissingCondition(key=required.key, min=low, max=high, unit=required.unit)
    return ConditionOutcome(SHORTFALL, CONDITION_SUBSET, (gap,), absent=True)


def _missing(required: Condition, gap: tuple[float, bool, float, bool]) -> MissingCondition:
    low, low_inclusive, high, high_inclusive = gap
    return MissingCondition(
        key=required.key,
        min=from_base(required.key, low, required.unit),
        min_inclusive=low_inclusive,
        max=from_base(required.key, high, required.unit),
        max_inclusive=high_inclusive,
        unit=required.unit,
    )


def _compare_at_least(required: Condition, intervals: dict[str, list[Interval]]) -> ConditionOutcome:
    needed = _base_interval(required)[0]
    strength = {test_id: max(high for _, high in spans) for test_id, spans in intervals.items()}
    meeting = [test_id for test_id, value in strength.items() if value >= needed]
    if meeting:
        return ConditionOutcome(COVERED, covering_test_ids=(meeting[0],))
    best = max(strength.values())
    reason = INSUFFICIENT_SAMPLES if required.key == "sample_size" else BELOW_CRITERIA
    return ConditionOutcome(SHORTFALL, reason, (_missing(required, (best, False, needed, True)),))


def _compare_at_most(required: Condition, intervals: dict[str, list[Interval]]) -> ConditionOutcome:
    limit = _base_interval(required)[1]
    looseness = {test_id: min(high for _, high in spans) for test_id, spans in intervals.items()}
    meeting = [test_id for test_id, value in looseness.items() if value <= limit]
    if meeting:
        return ConditionOutcome(COVERED, covering_test_ids=(meeting[0],))
    best = min(looseness.values())
    return ConditionOutcome(SHORTFALL, BELOW_CRITERIA, (_missing(required, (limit, False, best, True)),))


def _compare_range(required: Condition, intervals: dict[str, list[Interval]]) -> ConditionOutcome:
    """범위는 양 끝을 시험했으면 덮었다고 본다(라벨링 S2: 끝을 다른 행에서 각각 시험해도 충족, 더 센 끝도 인정)."""
    low, high = _base_interval(required)
    alone = [t for t, spans in intervals.items() if any(a <= low and b >= high for a, b in spans)]
    if alone:
        return ConditionOutcome(COVERED, covering_test_ids=(alone[0],))
    low_end = [t for t, spans in intervals.items() if any(a <= low for a, _ in spans)]
    high_end = [t for t, spans in intervals.items() if any(b >= high for _, b in spans)]
    if low_end and high_end:
        return ConditionOutcome(COVERED, covering_test_ids=tuple(sorted({low_end[0], high_end[0]})))
    gaps = _gaps(low, high, _merge([span for spans in intervals.values() for span in spans]))
    ends = [g for g in gaps if (g[0] == low and g[1]) or (g[2] == high and g[3])]
    return ConditionOutcome(SHORTFALL, CONDITION_SUBSET, tuple(_missing(required, gap) for gap in ends))


def _merge(spans: list[Interval]) -> list[Interval]:
    merged: list[Interval] = []
    for start, end in sorted(spans):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def _gaps(low: float, high: float, merged: list[Interval]) -> list[tuple[float, bool, float, bool]]:
    """요구 [low, high]에서 닫힌 시험 구간들이 덮지 못한 조각. 시험 끝점은 덮였으므로 조각에서 빠진다."""
    gaps = []
    cursor, cursor_inclusive = low, True
    for start, end in merged:
        if end < cursor:
            continue
        if start > high:
            break
        if start > cursor:
            gaps.append((cursor, cursor_inclusive, start, False))
        cursor, cursor_inclusive = max(cursor, end), False
    if cursor < high or (cursor == high and cursor_inclusive):
        gaps.append((cursor, cursor_inclusive, high, True))
    return gaps


def _compare_items(required: Condition, present: dict) -> ConditionOutcome:
    if not required.items:
        return ConditionOutcome(UNDECIDABLE, VALUE_MISSING)
    tested = {test_id: tested_tokens(c_item for c in conditions for c_item in c.items) for test_id, conditions in present.items()}
    tested = {test_id: items for test_id, items in tested.items() if items}
    if not tested and present:
        return ConditionOutcome(UNDECIDABLE, VALUE_MISSING)
    alone = [t for t, items in tested.items() if not uncovered(required.items, items)]
    if alone:
        return ConditionOutcome(COVERED, covering_test_ids=(alone[0],))
    lacking = uncovered(required.items, set().union(*tested.values()) if tested else set())
    if lacking:
        gap = MissingCondition(key=required.key, items=lacking)
        return ConditionOutcome(SHORTFALL, CONDITION_SUBSET, (gap,), absent=not present)
    return ConditionOutcome(COVERED, covering_test_ids=tuple(sorted(tested)))
