"""요구 조건 하나 ↔ 짝 시험들의 조건을 비교해 덮었는지, 무엇이 빠졌는지 본다(Spec 부록 A 비교 방식)."""

from engine.domain.coverage import compare_condition
from engine.domain.models import Condition


def cond(key, lo=None, hi=None, unit=None, items=()):
    return Condition(key=key, min=lo, max=hi, unit=unit, items=tuple(items))


def piece(outcome):
    return [(m.min, m.min_inclusive, m.max, m.max_inclusive) for m in outcome.missing]


# 범위 포함
def test_range_fully_covered_by_one_test():
    out = compare_condition(cond("temperature", -40, 85, "degC"), {"T1": cond("temperature", -40, 85, "degC")})
    assert out.status == "covered"
    assert out.covering_test_ids == ("T1",)


def test_range_low_end_missing_reports_closed_low_open_high():
    out = compare_condition(cond("temperature", -40, 85, "degC"), {"T1": cond("temperature", -20, 85, "degC")})
    assert out.status == "shortfall"
    assert out.reason == "condition_subset"
    assert piece(out) == [(-40, True, -20, False)]


def test_s2_both_ends_tested_in_separate_rows_is_covered():
    """라벨링 S2: 범위의 양 끝을 다른 행에서 각각 시험했으면 충족(실제 Claude 실행 C-DEV-02 C-03에서 드러남)."""
    tests = {"T1": cond("temperature", -40, None, "degC"), "T2": cond("temperature", 85, None, "degC")}
    out = compare_condition(cond("temperature", -40, 85, "degC"), tests)
    assert out.status == "covered"
    assert out.covering_test_ids == ("T1", "T2")


def test_range_hole_in_the_middle_counts_as_covered_when_both_ends_are_tested():
    tests = {"T1": cond("temperature", -40, 0, "degC"), "T2": cond("temperature", 20, 85, "degC")}
    assert compare_condition(cond("temperature", -40, 85, "degC"), tests).status == "covered"


def test_range_more_extreme_ends_cover():
    tests = {"T1": cond("temperature", -45, None, "degC"), "T2": cond("temperature", 90, None, "degC")}
    assert compare_condition(cond("temperature", -40, 85, "degC"), tests).status == "covered"


def test_range_both_ends_missing_reports_two_pieces():
    out = compare_condition(cond("temperature", -40, 85, "degC"), {"T1": cond("temperature", -20, 60, "degC")})
    assert piece(out) == [(-40, True, -20, False), (60, False, 85, True)]


def test_range_only_high_end_tested_misses_low_part():
    out = compare_condition(cond("temperature", -40, 85, "degC"), {"T1": cond("temperature", 85, 85, "degC")})
    assert piece(out) == [(-40, True, 85, False)]


def test_range_two_rows_together_cover_and_need_both():
    tests = {"T1": cond("temperature", -40, -40, "degC"), "T2": cond("temperature", -40, 85, "degC")}
    assert compare_condition(cond("temperature", -40, 85, "degC"), tests).covering_test_ids == ("T2",)
    tests = {"T1": cond("temperature", -40, 20, "degC"), "T2": cond("temperature", 20, 85, "degC")}
    out = compare_condition(cond("temperature", -40, 85, "degC"), tests)
    assert out.status == "covered"
    assert out.covering_test_ids == ("T1", "T2")


def test_single_value_requirement_matches_single_value_test():
    out = compare_condition(cond("temperature", -40, -40, "degC"), {"T1": cond("temperature", -40, -40, "degC")})
    assert out.status == "covered"


def test_range_key_absent_from_all_tests_is_value_missing():
    """판정 기준서 4-1절 R4(한솔 결정 D2, 2026-11-25): 짝 행에 그 키가 없으면 부족이 아니라 판단 불가(값 없음)."""
    out = compare_condition(cond("frequency", 10, 1000, "Hz"), {"T1": cond("duration", 8, 8, "h")})
    assert (out.status, out.reason, out.missing) == ("undecidable", "value_missing", ())


# 최소 이상
def test_at_least_shortfall_is_below_criteria_from_test_to_requirement():
    out = compare_condition(cond("cycles", 30), {"T1": cond("cycles", 15)})
    assert out.reason == "below_criteria"
    assert piece(out) == [(15, False, 30, True)]


def test_at_least_stronger_test_is_covered():
    assert compare_condition(cond("cycles", 30), {"T1": cond("cycles", 60)}).status == "covered"


def test_sample_size_shortfall_is_insufficient_samples():
    out = compare_condition(cond("sample_size", 3), {"T1": cond("sample_size", 2)})
    assert out.reason == "insufficient_samples"
    assert piece(out) == [(2, False, 3, True)]


def test_at_least_converts_units_before_comparing():
    out = compare_condition(cond("duration", 1, unit="min"), {"T1": cond("duration", 60, unit="s")})
    assert out.status == "covered"


# 최대 이하
def test_at_most_looser_test_limit_is_below_criteria():
    out = compare_condition(cond("leakage_current", None, 10, "mA"), {"T1": cond("leakage_current", None, 20, "mA")})
    assert out.reason == "below_criteria"
    assert piece(out) == [(10, False, 20, True)]


def test_at_most_equal_limit_is_covered():
    out = compare_condition(cond("leakage_current", None, 10, "mA"), {"T1": cond("leakage_current", None, 10, "mA")})
    assert out.status == "covered"


# 목록
def test_items_missing_axes_are_listed_in_requirement_order():
    out = compare_condition(cond("axes", items=["X", "Y", "Z"]), {"T1": cond("axes", items=["Z"])})
    assert out.reason == "condition_subset"
    assert out.missing[0].items == ("X", "Y")


def test_items_union_of_rows_covers():
    tests = {"T1": cond("axes", items=["X"]), "T2": cond("axes", items=["Y", "Z"])}
    assert compare_condition(cond("axes", items=["X", "Y", "Z"]), tests).status == "covered"


# 판단 불가
def test_requirement_without_value_is_value_missing():
    out = compare_condition(cond("temperature", unit="degC"), {"T1": cond("temperature", -40, 85, "degC")})
    assert (out.status, out.reason) == ("undecidable", "value_missing")


def test_test_has_key_but_no_value_is_value_missing():
    out = compare_condition(cond("cycles", 30), {"T1": cond("cycles")})
    assert (out.status, out.reason) == ("undecidable", "value_missing")


def test_ac_requirement_vs_dc_test_is_unit_unconvertible():
    out = compare_condition(cond("applied_voltage", 3000, unit="Vrms"), {"T1": cond("applied_voltage", 4250, unit="VDC")})
    assert (out.status, out.reason) == ("undecidable", "unit_unconvertible")


def test_comparable_row_wins_over_unconvertible_row():
    tests = {"T1": cond("applied_voltage", 4250, unit="VDC"), "T2": cond("applied_voltage", 3000, unit="Vrms")}
    out = compare_condition(cond("applied_voltage", 3000, unit="Vrms"), tests)
    assert out.status == "covered"
    assert out.covering_test_ids == ("T2",)


# 축·방향: 부호 없는 축(X)은 +X·-X 어느 쪽 시험이든 덮고, 부호 있는 방향(+X, -X, ±X)은 그 방향 시험만 덮는다
# (실제 Claude 실행 C-DEV-03 3.3.3: 6방향 요구 ↔ +X·+Y·+Z 시험을 충족으로 놓친 유출에서 고침, 2026-11-25)
def test_signed_test_directions_cover_unsigned_axes():
    tests = {"T1": cond("axes", items=["+X", "-X", "+Y", "-Y", "±Z"])}
    assert compare_condition(cond("axes", items=["X", "Y", "Z"]), tests).status == "covered"


def test_six_directions_need_both_signs():
    out = compare_condition(cond("axes", items=["±X", "±Y", "±Z"]), {"T1": cond("axes", items=["+X", "+Y", "+Z"])})
    assert out.reason == "condition_subset"
    assert out.missing[0].items == ("-X", "-Y", "-Z")


def test_signed_requirement_listed_explicitly():
    out = compare_condition(cond("axes", items=["+X", "-X"]), {"T1": cond("axes", items=["+X"])})
    assert out.missing[0].items == ("-X",)


def test_unsigned_test_axis_does_not_cover_a_signed_direction():
    out = compare_condition(cond("axes", items=["+X", "-X"]), {"T1": cond("axes", items=["X"])})
    assert out.missing[0].items == ("+X", "-X")


def test_axes_case_and_spaces_are_ignored():
    out = compare_condition(cond("axes", items=["X", "y"]), {"T1": cond("axes", items=[" x "])})
    assert out.missing[0].items == ("y",)


def test_absent_key_outcome_is_marked_absent():
    out = compare_condition(cond("operations", 1), {"T1": cond("current", 1000, unit="A")})
    assert (out.reason, out.absent) == ("value_missing", True)
    assert compare_condition(cond("cycles", 30), {"T1": cond("cycles", 15)}).absent is False
