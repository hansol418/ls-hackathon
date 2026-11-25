"""판정 기준서 4-1절 사례(정현 11/25)와 한솔 결정(11/25 D1·D2·D5·사례 6)을 엔진 판정 규칙으로 고정한다.

기준서나 코드가 바뀔 때 어긋남이 바로 드러나게 하려는 시험이다(정현 요청). AI 없이 판정 규칙만 본다.
"""

import pytest

from engine.domain.codes import BELOW_CRITERIA, CONDITION_SUBSET, MISSING, NEEDS_REVIEW, PARTIAL, SATISFIED, VALUE_MISSING
from engine.domain.judge import judge_requirement
from engine.domain.models import Condition as C, Match, Requirement, TestItem
from engine.domain.units import known_condition_keys


def judge(required, rows, matched=None):
    tests = {test_id: TestItem(test_id, tuple(conditions), result, "row") for test_id, (conditions, result) in rows.items()}
    ids = list(tests) if matched is None else matched
    return judge_requirement(Requirement("R", tuple(required), "ai", "req"), [Match(t, 0.9) for t in ids], tests)


# ---- 4-1절 사례표 8개 (2·3은 한솔 결정대로 시험 전압 = applied_voltage, 6은 누락 유지) ----
def test_case1_s10_rows_that_each_cover_one_stress_condition_are_not_combined():
    verdict = judge([C("current", 50, 50, "A"), C("applied_voltage", 1000, 1000, "VDC")], {
        "DV-D10": ([C("current", 50, 50, "A"), C("applied_voltage", 800, 800, "VDC")], "pass"),
        "DV-D11": ([C("current", 40, 40, "A"), C("applied_voltage", 1000, 1000, "VDC")], "pass"),
    })
    assert (verdict.verdict, verdict.reasons) == (PARTIAL, (BELOW_CRITERIA,))
    assert verdict.used_test_ids == ("DV-D11",) and not verdict.combined_rows  # 요구와 같은 전압 등급의 행(정답과 같음)
    assert verdict.missing_conditions[0].key == "current"


def test_case2_test_voltage_below_requirement_is_below_criteria():
    verdict = judge([C("applied_voltage", 800, 800, "VDC")], {"T": ([C("applied_voltage", 450, 450, "VDC")], "pass")})
    assert (verdict.verdict, verdict.reasons) == (PARTIAL, (BELOW_CRITERIA,))


def test_case3_higher_test_voltage_covers():
    verdict = judge([C("applied_voltage", 800, 800, "VDC")], {"T": ([C("applied_voltage", 1000, 1000, "VDC")], "pass")})
    assert verdict.verdict == SATISFIED


def test_case4_condition_absent_from_the_row_is_value_missing():
    verdict = judge([C("leakage_current", None, 10, "mA"), C("applied_voltage", 3000, 3000, "Vrms")],
                    {"T": ([C("applied_voltage", 3000, 3000, "Vrms")], "pass")})
    assert (verdict.verdict, verdict.reasons) == (NEEDS_REVIEW, (VALUE_MISSING,))


def test_case5_row_with_only_a_valueless_statement_is_value_missing():
    verdict = judge([C("insulation_resistance", 100, None, "MOhm")], {"T": ([], "pass")})
    assert (verdict.verdict, verdict.reasons) == (NEEDS_REVIEW, (VALUE_MISSING,))


def test_case6_requirement_without_numbers_and_no_test_stays_missing():
    assert judge([], {"T": ([C("cycles", 1)], "pass")}, matched=[]).verdict == MISSING


def test_case7_failed_row_and_unrecorded_row_is_value_missing():
    verdict = judge([C("cycles", 30)], {"T1": ([C("cycles", 30)], "fail"), "T2": ([C("cycles", 30)], "not_recorded")})
    assert (verdict.verdict, verdict.reasons) == (NEEDS_REVIEW, (VALUE_MISSING,))


def test_case8_s2_range_ends_from_different_rows_are_combined():
    verdict = judge([C("temperature", -40, 85, "degC")], {
        "T1": ([C("temperature", -40, -40, "degC")], "pass"), "T2": ([C("temperature", 85, 85, "degC")], "pass")})
    assert verdict.verdict == SATISFIED and verdict.combined_rows


# ---- D5 (R3): 나눠 덮어도 되는 것은 범위 양 끝·목록·서로 다른 합격 기준뿐 ----
def test_range_split_still_needs_each_row_to_cover_shared_stress():
    """−40~85 ℃ 각 72 h ↔ −40 ℃ 72 h 행 + 85 ℃ 24 h 행: 85 ℃ 행의 시간이 모자라 부분 검증."""
    verdict = judge([C("temperature", -40, 85, "degC"), C("duration", 72, 72, "h")], {
        "T1": ([C("temperature", -40, -40, "degC"), C("duration", 72, 72, "h")], "pass"),
        "T2": ([C("temperature", 85, 85, "degC"), C("duration", 24, 24, "h")], "pass")})
    assert verdict.verdict == PARTIAL and not verdict.combined_rows


def test_different_pass_criteria_may_come_from_different_rows():
    verdict = judge([C("operate_time", None, 50, "ms"), C("release_time", None, 30, "ms")], {
        "T1": ([C("operate_time", 12, 12, "ms")], "pass"), "T2": ([C("release_time", 8, 8, "ms")], "pass")})
    assert verdict.verdict == SATISFIED and verdict.combined_rows


def test_list_items_may_come_from_different_rows():
    verdict = judge([C("axes", items=("X", "Y", "Z")), C("acceleration", 20, 20, "G")], {
        "T1": ([C("axes", items=("X", "Y")), C("acceleration", 20, 20, "G")], "pass"),
        "T2": ([C("axes", items=("Z",)), C("acceleration", 20, 20, "G")], "pass")})
    assert verdict.verdict == SATISFIED and verdict.combined_rows


# ---- D2 (R4): 키가 아예 없으면 값 없음, 다른 부족이 있으면 그 부족으로 부분 검증 ----
def test_absent_key_does_not_hide_a_real_shortfall():
    verdict = judge([C("cycles", 1000, 1000, "count"), C("sample_size", 3, 3, "count")],
                    {"T": ([C("cycles", 500, 500, "count")], "pass")})
    assert (verdict.verdict, verdict.reasons) == (PARTIAL, (BELOW_CRITERIA,))
    assert [m.key for m in verdict.missing_conditions] == ["cycles"]


def test_absent_list_key_is_value_missing_but_partly_written_list_is_subset():
    absent = judge([C("axes", items=("X", "Y", "Z"))], {"T": ([C("acceleration", 20, 20, "G")], "pass")})
    assert (absent.verdict, absent.reasons) == (NEEDS_REVIEW, (VALUE_MISSING,))
    partly = judge([C("axes", items=("X", "Y", "Z"))], {"T": ([C("axes", items=("Z",))], "pass")})
    assert (partly.verdict, partly.reasons) == (PARTIAL, (CONDITION_SUBSET,))


# ---- R2 (D1, 온도·습도만): 값 하나 스트레스는 센 쪽이 덮는다. 측정 조건 온도는 같은 값 ----
@pytest.mark.parametrize("required, tested, expected", [
    (85, 105, SATISFIED),     # 고온 보관 85 ℃ ↔ 105 ℃ (C-DEV-01 3.12)
    (-40, -45, SATISFIED),    # 저온 −40 ℃ ↔ −45 ℃
    (85, 70, PARTIAL),        # 고온이 약함
    (-40, -30, PARTIAL),      # 저온이 약함
    (20, 23, PARTIAL),        # "20 ℃에서 측정"은 측정 조건 → 같은 값이어야
    (20, 20, SATISFIED),
])
def test_single_temperature(required, tested, expected):
    verdict = judge([C("temperature", required, required, "degC")], {"T": ([C("temperature", tested, tested, "degC")], "pass")})
    assert verdict.verdict == expected


def test_weaker_single_stress_temperature_is_below_criteria():
    verdict = judge([C("temperature", 85, 85, "degC")], {"T": ([C("temperature", 70, 70, "degC")], "pass")})
    assert verdict.reasons == (BELOW_CRITERIA,)


def test_single_humidity_higher_covers():
    assert judge([C("humidity", 85, 85, "pctRH")], {"T": ([C("humidity", 93, 93, "pctRH")], "pass")}).verdict == SATISFIED


def test_supply_voltage_single_value_keeps_exact_comparison():
    """공급 전압(동작 전원)은 큰 쪽이 세다고 볼 수 없다(저전압 동작이 핵심일 수 있음, 한솔 결정 11/25)."""
    verdict = judge([C("supply_voltage", 12, 12, "V")], {"T": ([C("supply_voltage", 16, 16, "V")], "pass")})
    assert verdict.verdict == PARTIAL


# ---- D4: 회로 쌍 목록 키 ----
def test_circuits_is_a_known_list_key():
    assert "circuits" in known_condition_keys()
    verdict = judge([C("circuits", items=("HV-LV", "HV-HV"))], {"T": ([C("circuits", items=("HV-LV",))], "pass")})
    assert (verdict.verdict, verdict.reasons) == (PARTIAL, (CONDITION_SUBSET,))


def test_circuit_pairs_match_regardless_of_order_and_case():
    """회로 쌍은 순서를 따지지 않는다(LV-HV = HV-LV). 언어는 지시문이 영어 표기로 맞춘다(2026-11-25 C-DEV-01 3.14)."""
    verdict = judge([C("circuits", items=("HV-LV", "coil-contacts"))],
                    {"T": ([C("circuits", items=("lv-hv", "Contacts - Coil"))], "pass")})
    assert verdict.verdict == SATISFIED


def test_s8_short_humidity_with_spaced_unit_and_missing_duration_is_partial():
    """S8(C-DEV-03 3.6.4): 습도는 모자라고(95 % RH ↔ 85 %RH) 시간은 짝 행에 없음 → 부분 검증·기준값 미달, 값 없음은 메모."""
    from engine.domain.judge import judge_requirement
    from engine.domain.models import Condition, Match, Requirement, TestItem
    req = Requirement("3.6.4", (Condition("temperature", min=85, unit="°C"), Condition("humidity", min=95, unit="% RH"),
                                Condition("duration", min=1000, unit="h")))
    test = TestItem("DV-D13", (Condition("temperature", min=85, unit="℃"), Condition("humidity", min=85, unit="%RH")))
    verdict = judge_requirement(req, (Match("DV-D13", 0.9),), {"DV-D13": test})
    assert verdict.verdict == "partial" and verdict.reasons == ("below_criteria",)
    assert "value_missing" in verdict.notes and "unit_unconvertible" not in verdict.notes + verdict.reasons
