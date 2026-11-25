"""일괄 확정 제외 이유(Spec FR-040, SC-007)와 설명 걸러내기(FR-043, SC-005)."""

from engine.domain.bulk import bulk_exclude_reasons
from engine.domain.explanation_guard import Explanation, guard_explanation
from engine.domain.judge import judge_requirement
from engine.domain.models import Condition, Match, Requirement, TestItem


def c(key, lo=None, hi=None, unit=None, items=(), value=None):
    return Condition(key=key, min=lo, max=hi, unit=unit, items=tuple(items), value=value)


def judged(requirement, tests, confidence=0.9):
    matches = [Match(t.test_item_id, confidence) for t in tests]
    return judge_requirement(requirement, matches, {t.test_item_id: t for t in tests})


CYCLES_REQ = Requirement("R-001", (c("cycles", 30),), text_original="The relay shall withstand 30 temperature cycles.")
CYCLES_OK = TestItem("T1", (c("cycles", 30),), text_original="온도사이클 30사이클, 합")


# ---- 일괄 확정 제외 ----
def test_confident_single_row_satisfied_is_bulk_eligible():
    assert bulk_exclude_reasons(judged(CYCLES_REQ, [CYCLES_OK]), CYCLES_REQ) == ()


def test_confidence_below_point_eight_is_excluded():
    verdict = judged(CYCLES_REQ, [CYCLES_OK], confidence=0.7)
    assert bulk_exclude_reasons(verdict, CYCLES_REQ) == ("confidence_below_threshold",)


def test_confidence_exactly_point_eight_is_eligible():
    assert bulk_exclude_reasons(judged(CYCLES_REQ, [CYCLES_OK], confidence=0.8), CYCLES_REQ) == ()


def test_two_rows_combined_is_excluded():
    requirement = Requirement("R-002", (c("temperature", -40, 85, "degC"),))
    tests = [TestItem("T1", (c("temperature", -40, 20, "degC"),)), TestItem("T2", (c("temperature", 20, 85, "degC"),))]
    assert bulk_exclude_reasons(judged(requirement, tests), requirement) == ("combined_rows",)


def test_edition_value_compared_is_excluded():
    requirement = Requirement("R-003", (c("cycles", 30), c("standard_edition", value="ISO 16750-4:2023")))
    tests = [TestItem("T1", (c("cycles", 30), c("standard_edition", value="ISO 16750-4:2010")))]
    assert bulk_exclude_reasons(judged(requirement, tests), requirement) == ("edition_value_compared",)


def test_manual_requirement_is_excluded():
    requirement = Requirement("M-001", (c("cycles", 30),), origin="manual")
    assert bulk_exclude_reasons(judged(requirement, [CYCLES_OK]), requirement) == ("manual_requirement",)


def test_all_exclusion_reasons_in_fixed_order():
    requirement = Requirement("M-002", (c("temperature", -40, 85, "degC"), c("standard_edition", value="A:2023")), origin="manual")
    tests = [
        TestItem("T1", (c("temperature", -40, 20, "degC"), c("standard_edition", value="A:2010"))),
        TestItem("T2", (c("temperature", 20, 85, "degC"), c("standard_edition", value="A:2010"))),
    ]
    assert bulk_exclude_reasons(judged(requirement, tests, confidence=0.6), requirement) == (
        "confidence_below_threshold",
        "combined_rows",
        "edition_value_compared",
        "manual_requirement",
    )


def test_non_satisfied_verdicts_have_no_exclusion_reasons():
    partial = judged(CYCLES_REQ, [TestItem("T1", (c("cycles", 15),))], confidence=0.6)
    assert partial.verdict == "partial"
    assert bulk_exclude_reasons(partial, CYCLES_REQ) == ()


# ---- 설명 걸러내기 ----
PARTIAL_REQ = Requirement("R-010", (c("temperature", -40, 85, "degC"),), text_original="The unit shall operate within -40 to +85 °C.")
PARTIAL_TEST = TestItem("T-12", (c("temperature", 85, 85, "degC"), c("sample_size", 3)), text_original="고온 동작 시험 +85 ℃, 72 h, 시료 3개 — 합격")


def guard(explanation):
    verdict = judged(PARTIAL_REQ, [PARTIAL_TEST])
    return guard_explanation(explanation, verdict, PARTIAL_REQ, [PARTIAL_TEST])


def test_explanation_using_only_source_numbers_is_kept():
    explanation = Explanation(
        text="저온 -40 ℃ 시험 기록이 없습니다. 고온 +85 ℃만 72 h 시험했습니다.",
        risk="저온 동작 불량을 고객 심사에서 지적받을 수 있습니다.",
        supplementary_test=(c("temperature", -40, -40, "degC"),),
    )
    assert guard(explanation) == explanation


def test_invented_number_in_text_drops_explanation():
    explanation = Explanation(text="저온 -55 ℃ 시험이 필요합니다.", risk="", supplementary_test=())
    assert guard(explanation) is None


def test_invented_number_in_risk_drops_explanation():
    explanation = Explanation(text="저온 시험 기록이 없습니다.", risk="불량률이 30 % 늘 수 있습니다.", supplementary_test=())
    assert guard(explanation) is None


def test_supplementary_test_with_condition_key_not_in_requirement_is_dropped():
    explanation = Explanation(text="저온 시험이 필요합니다.", risk="", supplementary_test=(c("humidity", 95, 95, "%RH"),))
    assert guard(explanation) is None


def test_supplementary_test_with_invented_value_is_dropped():
    explanation = Explanation(text="저온 시험이 필요합니다.", risk="", supplementary_test=(c("temperature", -50, -50, "degC"),))
    assert guard(explanation) is None


def test_thousands_separator_matches_source_number():
    requirement = Requirement("R-011", (c("operations", 200000),), text_original="Mechanical life shall be at least 200,000 operations.")
    test_item = TestItem("T-1", (c("operations", 100000),), text_original="기계적 수명 100,000회 합")
    verdict = judged(requirement, [test_item])
    explanation = Explanation(text="요구 200,000회 중 100,000회만 시험했습니다.", risk="", supplementary_test=())
    assert guard_explanation(explanation, verdict, requirement, [test_item]) == explanation


def test_empty_explanation_is_kept():
    explanation = Explanation(text="", risk="", supplementary_test=())
    assert guard(explanation) == explanation


# ---- 걸러진 이유 (실제 Claude에서 설명 4개가 이유 없이 빠져, 원인을 보려고 추가) ----
from engine.domain.explanation_guard import explanation_problem  # noqa: E402


def problem(explanation):
    verdict = judged(PARTIAL_REQ, [PARTIAL_TEST])
    return explanation_problem(explanation, verdict, PARTIAL_REQ, [PARTIAL_TEST])


def test_problem_names_invented_number():
    reason = problem(Explanation(text="저온 -55 ℃ 시험이 필요합니다.", risk="", supplementary_test=()))
    assert "55" in reason and "text" in reason


def test_problem_names_unknown_supplementary_key():
    reason = problem(Explanation(text="", risk="", supplementary_test=(c("humidity", 95, 95, "%RH"),)))
    assert "humidity" in reason


def test_no_problem_for_clean_explanation():
    assert problem(Explanation(text="저온 -40 ℃ 기록이 없습니다.", risk="", supplementary_test=())) is None


# 보완 시험에는 검증 방법·시료 수처럼 요구 문장에 없어도 원문(시험 행)에 있는 조건이 붙는다(실제 Claude 결과, 2026-11-25)
def test_supplementary_test_may_state_method_and_sample_size_from_sources():
    explanation = Explanation(text="저온 시험이 필요합니다.", risk="", supplementary_test=(
        c("temperature", -40, -40, "degC"), c("verification_method", value="test"), c("sample_size", 3)))
    assert guard(explanation) == explanation


def test_supplementary_sample_size_with_invented_number_is_dropped():
    explanation = Explanation(text="", risk="", supplementary_test=(c("sample_size", 5),))
    assert guard(explanation) is None
