"""규격 코드만 적은 요구를 판정 기준표로 풀기(라벨링 지침서 S9, 2026-11-25 확정). 순수 함수."""

from engine.domain.criteria import CriterionRange, expand_standard_codes
from engine.domain.models import Condition, Requirement

CODE_G = CriterionRange("ISO 16750-4", "2010", "Operating temperature code G", "temperature", -40, 85, "degC")
CODE_K = CriterionRange("ISO 16750-4", "2010", "Operating temperature code K", "temperature", -40, 105, "degC")
SUPPLY_A = CriterionRange("ISO 16750-2", "2012", "Supply voltage code A", "supply_voltage", 6, 16, "V")
TABLE = (CODE_G, CODE_K, SUPPLY_A)


def requirement(*conditions):
    return Requirement("3.3.1", tuple(conditions), "ai", "operate within ISO 16750-4 code G")


def test_code_only_requirement_gets_the_table_conditions_and_a_note():
    expanded, note = expand_standard_codes(requirement(Condition("standard", value="ISO 16750-4", code="G")), TABLE)
    added = [c for c in expanded.conditions if c.key == "temperature"]
    assert added == [Condition("temperature", min=-40, max=85, unit="degC")]
    assert "ISO 16750-4:2010" in note and "code G" in note


def test_code_match_is_whole_word_and_case_insensitive():
    expanded, _ = expand_standard_codes(requirement(Condition("standard", value="iso 16750-4", code="g")), TABLE)
    assert any(c.key == "temperature" and c.max == 85 for c in expanded.conditions)  # code G만, code K(105)는 아님


def test_requirement_values_win_over_the_table():
    own = Condition("temperature", min=-30, max=70, unit="degC")
    expanded, note = expand_standard_codes(requirement(Condition("standard", value="ISO 16750-4", code="G"), own), TABLE)
    assert [c for c in expanded.conditions if c.key == "temperature"] == [own] and note is None


def test_edition_given_must_match_the_table_row():
    other_edition = Condition("standard", value="ISO 16750-4", edition="2023", code="G")
    expanded, note = expand_standard_codes(requirement(other_edition), TABLE)
    assert not any(c.key == "temperature" for c in expanded.conditions) and note is None
    same = Condition("standard", value="ISO 16750-4", edition="2010", code="G")
    assert any(c.key == "temperature" for c in expand_standard_codes(requirement(same), TABLE)[0].conditions)


def test_conflicting_rows_or_unknown_code_leave_the_requirement_as_is():
    conflict = (CODE_G, CriterionRange("ISO 16750-4", "2023", "Operating temperature code G", "temperature", -40, 90, "degC"))
    plain = requirement(Condition("standard", value="ISO 16750-4", code="G"))
    assert expand_standard_codes(plain, conflict) == (plain, None)
    unknown = requirement(Condition("standard", value="ISO 16750-4", code="Z"))
    assert expand_standard_codes(unknown, TABLE) == (unknown, None)


def test_requirement_without_standard_code_is_untouched():
    plain = requirement(Condition("temperature", min=-40, max=85, unit="degC"))
    assert expand_standard_codes(plain, TABLE) == (plain, None)


def test_judge_all_uses_the_table_for_code_only_requirements():
    from engine.domain.models import Match, TestItem
    from engine.usecases.analyze import judge_all
    from engine.usecases.ports import MatchResult, SourceLocation
    from engine.usecases.records import RequirementRecord, TestItemRecord

    source = SourceLocation("SRS-D-31", section="3.3.1")
    req = RequirementRecord(requirement(Condition("standard", value="ISO 16750-4", code="G")), source, "durability_env", "en")
    cold = TestItemRecord(TestItem("DV-D02", (Condition("temperature", min=-40, max=25, unit="degC"),)), source)
    hot = TestItemRecord(TestItem("DV-D03", (Condition("temperature", min=25, max=85, unit="degC"),)), source)
    matches = {"3.3.1": MatchResult((Match("DV-D02", 0.9), Match("DV-D03", 0.9)), ())}
    without = judge_all([req], [cold, hot], matches)[0].verdict
    with_table = judge_all([req], [cold, hot], matches, TABLE)[0].verdict
    assert without.verdict == "needs_review"
    assert with_table.verdict == "satisfied" and any("판정 기준표" in n for n in with_table.notes)
