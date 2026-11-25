"""판정 순서(Spec FR-020~037). EV 릴레이 개발용 샘플 11개와 라벨링 지침서 S1~S8을 조건이 뽑힌 입력으로 확인한다."""

import pytest

from engine.domain.judge import judge_requirement
from engine.domain.models import Condition, Match, Requirement, TestItem


def c(key, lo=None, hi=None, unit=None, items=(), value=None):
    return Condition(key=key, min=lo, max=hi, unit=unit, items=tuple(items), value=value)


def std(standard_id, edition=None, code=None):
    return Condition(key="standard", value=standard_id, edition=edition, code=code)


def req(*conditions, rid="R-001", origin="ai"):
    return Requirement(requirement_id=rid, conditions=tuple(conditions), origin=origin)


def make_test(tid, *conditions, result="pass"):
    return TestItem(test_item_id=tid, conditions=tuple(conditions), result=result)


def run(requirement, tests, confidences=None):
    confidences = confidences or {t.test_item_id: 0.9 for t in tests}
    matches = [Match(test_item_id=tid, confidence=conf) for tid, conf in confidences.items()]
    return judge_requirement(requirement, matches, {t.test_item_id: t for t in tests})


def missing(verdict):
    return [(m.key, m.min, m.min_inclusive, m.max, m.max_inclusive, m.items) for m in verdict.missing_conditions]


# ---- EV 릴레이 개발용 샘플(정현 PR #13, 정답 11개) ----
METHOD_TEST = c("verification_method", value="test")

EV_CASES = {
    "REQ_A_ENV_010": (
        req(c("temperature", -40, -40, "degC"), c("duration", 24, unit="h")),
        [make_test("DV-01", c("temperature", -40, -40, "degC"), c("duration", 24, unit="h"), c("sample_size", 3))],
        ("satisfied", ()),
    ),
    "REQ_A_ENV_020": (
        req(c("temperature", -40, 85, "degC"), c("cycles", 30)),
        [make_test("DV-02", c("temperature", -40, 85, "degC"), c("cycles", 15), c("sample_size", 3))],
        ("partial", ("below_criteria",)),
    ),
    "REQ_A_ELE_010": (
        req(c("insulation_resistance", 100, unit="MΩ"), c("applied_voltage", 1000, unit="VDC")),
        [make_test("DV-03", c("insulation_resistance", 100, unit="MΩ"), c("applied_voltage", 1000, unit="V"))],
        ("satisfied", ()),
    ),
    "REQ_A_ELE_020": (
        req(c("applied_voltage", 3000, unit="Vrms"), c("duration", 1, unit="min"), c("leakage_current", None, 10, "mA")),
        [make_test("DV-04", c("applied_voltage", 4250, unit="VDC"), c("duration", 1, unit="min"), c("leakage_current", None, 10, "mA"))],
        ("needs_review", ("unit_unconvertible",)),
    ),
    "REQ_A_MECH_010": (
        req(c("frequency", 10, 1000, "Hz"), c("acceleration", 1.0, unit="G"), c("duration", 8, unit="h"), c("axes", items=["X", "Y", "Z"])),
        [make_test("DV-05", c("frequency", 10, 1000, "Hz"), c("acceleration", 1.0, unit="G"), c("duration", 8, unit="h"), c("axes", items=["Z"]))],
        ("partial", ("condition_subset",)),
    ),
    "REQ_A_MECH_020": (
        req(c("frequency", 10, 200, "Hz"), c("acceleration", 4.5, unit="G"), c("duration", 4, unit="h"), c("axes", items=["X", "Y", "Z"])),
        [make_test("DV-06", c("frequency", 10, 200, "Hz"), c("acceleration", 4.5, unit="G"), c("duration", 4, unit="h"), c("axes", items=["X", "Y", "Z"]))],
        ("satisfied", ()),
    ),
    "REQ_A_MECH_030": (
        req(c("acceleration", 20, unit="G"), c("acceleration", 50, unit="G"), c("pulse_duration", 9, 11, "ms")),
        [make_test("DV-07", c("acceleration", 50, unit="G"), c("pulse_duration", 9, 11, "ms"), c("axes", items=["X", "Y", "Z"]))],
        ("satisfied", ()),
    ),
    "REQ_A_LIFE_010": (
        req(c("operations", 200000)),
        [make_test("DV-08", c("operations", 200000), c("sample_size", 3))],
        ("satisfied", ()),
    ),
    "REQ_A_LIFE_020": (
        req(c("current", 50, unit="A"), c("applied_voltage", 800, unit="VDC"), c("operations", 3000), c("sample_size", 3)),
        [make_test("DV-09", c("current", 50, unit="A"), c("applied_voltage", 800, unit="VDC"), c("operations", 3000), c("sample_size", 2))],
        ("partial", ("insufficient_samples",)),
    ),
    "REQ_A_ELE_030": (
        req(c("current", 1000, unit="A"), c("applied_voltage", 450, unit="VDC"), c("operations", 1), METHOD_TEST),
        [make_test("DV-10", c("current", 1000, unit="A"), c("applied_voltage", 450, unit="VDC"), c("operations", 1), c("verification_method", value="analysis"))],
        ("partial", ("method_mismatch",)),
    ),
}


@pytest.mark.parametrize("case_id", sorted(EV_CASES))
def test_ev_relay_dev_sample_matches_answer(case_id):
    requirement, tests, (verdict, reasons) = EV_CASES[case_id]
    result = run(requirement, tests)
    assert (result.verdict, result.reasons) == (verdict, reasons)


def test_ev_missing_short_time_current_has_no_match():
    result = judge_requirement(req(c("current", 225, unit="A")), [], {})
    assert result.verdict == "missing"
    assert result.reasons == ()


def test_ev_cycles_missing_range_matches_answer_notation():
    requirement, tests, _ = EV_CASES["REQ_A_ENV_020"]
    assert missing(run(requirement, tests)) == [("cycles", 15, False, 30, True, ())]


def test_ev_axes_missing_items_matches_answer_notation():
    requirement, tests, _ = EV_CASES["REQ_A_MECH_010"]
    assert missing(run(requirement, tests)) == [("axes", None, True, None, True, ("X", "Y"))]


def test_ev_method_mismatch_has_no_missing_condition():
    requirement, tests, _ = EV_CASES["REQ_A_ELE_030"]
    assert missing(run(requirement, tests)) == []


# ---- 짝과 결과 (FR-020~023) ----
def test_low_confidence_matches_only_is_needs_review():
    result = run(req(c("cycles", 30)), [make_test("T1", c("cycles", 30))], {"T1": 0.4})
    assert (result.verdict, result.reasons) == ("needs_review", ("low_match_confidence",))


def test_low_confidence_match_is_ignored_when_a_confident_one_exists():
    tests = [make_test("T1", c("cycles", 10)), make_test("T2", c("cycles", 30))]
    result = run(req(c("cycles", 30)), tests, {"T1": 0.4, "T2": 0.9})
    assert result.verdict == "satisfied"
    assert result.used_test_ids == ("T2",)


def test_s1_only_failed_tests_is_missing_and_keeps_failed_rows_as_evidence():
    result = run(req(c("cycles", 30)), [make_test("T1", c("cycles", 30), result="fail")])
    assert result.verdict == "missing"
    assert result.used_test_ids == ("T1",)


def test_failed_row_does_not_cover_but_passing_row_does():
    tests = [make_test("T1", c("cycles", 30), result="fail"), make_test("T2", c("cycles", 15))]
    result = run(req(c("cycles", 30)), tests)
    assert (result.verdict, result.reasons) == ("partial", ("below_criteria",))


def test_s3_plan_without_result_is_value_missing():
    result = run(req(c("cycles", 30)), [make_test("T1", c("cycles", 30), result="not_recorded")])
    assert (result.verdict, result.reasons) == ("needs_review", ("value_missing",))


def test_s6_requirement_without_numbers_is_value_missing():
    result = run(req(std("ISO 16750-4", "2023")), [make_test("T1", c("cycles", 30), std("ISO 16750-4", "2023"))])
    assert (result.verdict, result.reasons) == ("needs_review", ("value_missing",))


# ---- 검증 방법 (FR-024, FR-031) ----
def test_unspecified_method_and_analysis_only_is_method_unspecified():
    result = run(req(c("cycles", 30)), [make_test("T1", c("cycles", 30), c("verification_method", value="analysis"))])
    assert (result.verdict, result.reasons) == ("needs_review", ("method_unspecified",))


def test_unspecified_method_with_real_test_compares_normally():
    assert run(req(c("cycles", 30)), [make_test("T1", c("cycles", 30))]).verdict == "satisfied"


# ---- 규격판 (FR-027, S7: 2026-11-25 변경, 정현·원준 제안 한솔 동의) ----
ISO_2023, ISO_2010 = std("ISO 16750-4", "2023"), std("ISO 16750-4", "2010")


def test_s7_different_edition_same_values_is_needs_review():
    result = run(req(c("cycles", 30), ISO_2023), [make_test("T1", c("cycles", 30), ISO_2010)])
    assert (result.verdict, result.reasons) == ("needs_review", ("edition_incomparable",))


def test_s7_different_edition_stronger_values_is_still_needs_review():
    result = run(req(c("cycles", 30), ISO_2023), [make_test("T1", c("cycles", 60), ISO_2010)])
    assert (result.verdict, result.reasons) == ("needs_review", ("edition_incomparable",))


def test_s7_different_edition_weaker_values_is_partial_with_edition_note():
    result = run(req(c("cycles", 30), ISO_2023), [make_test("T1", c("cycles", 15), ISO_2010)])
    assert (result.verdict, result.reasons) == ("partial", ("below_criteria",))
    assert "edition_incomparable" in result.notes


def test_s7_same_edition_rows_alone_cover_so_other_edition_row_is_ignored():
    tests = [make_test("T1", c("cycles", 30), ISO_2023), make_test("T2", c("cycles", 30), ISO_2010)]
    result = run(req(c("cycles", 30), ISO_2023), tests)
    assert result.verdict == "satisfied"
    assert result.used_test_ids == ("T1",)


def test_s7_requirement_without_edition_compares_values_only():
    result = run(req(c("cycles", 30), std("ISO 16750-4")), [make_test("T1", c("cycles", 30), ISO_2010)])
    assert result.verdict == "satisfied"


def test_s7_test_row_without_edition_compares_values_only():
    assert run(req(c("cycles", 30), ISO_2023), [make_test("T1", c("cycles", 30))]).verdict == "satisfied"


def test_s7_different_standard_is_not_an_edition_question():
    result = run(req(c("cycles", 30), ISO_2023), [make_test("T1", c("cycles", 30), std("IEC 60068-2-14", "2009"))])
    assert result.verdict == "satisfied"


def test_s7_edition_compare_ignores_spacing_and_case():
    result = run(req(c("cycles", 30), std("ISO 16750-4", "2023")), [make_test("T1", c("cycles", 30), std("iso  16750-4", "2023"))])
    assert result.verdict == "satisfied"


def test_different_edition_without_values_is_edition_incomparable():
    result = run(req(ISO_2023), [make_test("T1", c("cycles", 30), ISO_2010)])
    assert (result.verdict, result.reasons) == ("needs_review", ("edition_incomparable",))


# ---- 여러 이유, 판단 불가 섞임 (FR-028, FR-033, FR-034, S2, S4, S8) ----
def test_s2_two_rows_together_satisfy_and_are_marked_combined():
    tests = [make_test("T1", c("temperature", -40, 20, "degC")), make_test("T2", c("temperature", 20, 85, "degC"))]
    result = run(req(c("temperature", -40, 85, "degC")), tests)
    assert result.verdict == "satisfied"
    assert result.combined_rows is True


def test_single_row_satisfying_is_not_combined():
    result = run(req(c("cycles", 30)), [make_test("T1", c("cycles", 30))])
    assert result.combined_rows is False


def test_s4_stronger_conditions_are_satisfied():
    result = run(req(c("temperature", -20, 60, "degC"), c("cycles", 30)), [make_test("T1", c("temperature", -40, 85, "degC"), c("cycles", 50))])
    assert result.verdict == "satisfied"


def test_all_partial_reasons_are_listed_in_fixed_order():
    requirement = req(c("temperature", -40, 85, "degC"), c("cycles", 30), c("sample_size", 3), METHOD_TEST)
    tests = [make_test("T1", c("temperature", 0, 85, "degC"), c("cycles", 15), c("sample_size", 2), c("verification_method", value="analysis"))]
    result = run(requirement, tests)
    assert result.reasons == ("condition_subset", "below_criteria", "method_mismatch", "insufficient_samples")


def test_s8_shortfall_with_undecidable_is_partial_with_note():
    requirement = req(c("cycles", 30), c("applied_voltage", 3000, unit="Vrms"))
    result = run(requirement, [make_test("T1", c("cycles", 15), c("applied_voltage", 4250, unit="VDC"))])
    assert (result.verdict, result.reasons) == ("partial", ("below_criteria",))
    assert result.notes == ("unit_unconvertible",)


def test_one_test_can_be_matched_by_many_requirements():
    shared = make_test("T1", c("temperature", -40, 85, "degC"), c("cycles", 30))
    first = run(req(c("temperature", -40, 85, "degC"), rid="R-001"), [shared])
    second = run(req(c("cycles", 60), rid="R-002"), [shared])
    assert (first.verdict, second.verdict) == ("satisfied", "partial")


def test_verdict_carries_rule_version():
    assert run(req(c("cycles", 30)), [make_test("T1", c("cycles", 30))]).rule_version


# ---- 검증 방법 불일치일 때 시험에 없는 조건은 따로 세지 않는다(한솔 결정 2026-11-25) ----
def test_method_mismatch_does_not_add_condition_subset_for_absent_keys():
    requirement = req(c("current", 1000, unit="A"), c("operations", 1), METHOD_TEST)
    analysis_only = make_test("T1", c("current", 1000, unit="A"), c("verification_method", value="analysis"))
    result = run(requirement, [analysis_only])
    assert (result.verdict, result.reasons) == ("partial", ("method_mismatch",))
    assert result.missing_conditions == ()


def test_method_mismatch_still_reports_weaker_values_that_were_written():
    requirement = req(c("current", 1000, unit="A"), METHOD_TEST)
    weaker = make_test("T1", c("current", 500, unit="A"), c("verification_method", value="analysis"))
    assert run(requirement, [weaker]).reasons == ("below_criteria", "method_mismatch")


def test_absent_key_with_real_test_is_value_missing():
    """판정 기준서 4-1절 R4(한솔 결정 D2, 2026-11-25): 실제 시험인데 그 조건이 행에 없으면 확인 필요(값 없음)."""
    requirement = req(c("current", 1000, unit="A"), c("operations", 1))
    verdict = run(requirement, [make_test("T1", c("current", 1000, unit="A"))])
    assert (verdict.verdict, verdict.reasons) == ("needs_review", ("value_missing",))
