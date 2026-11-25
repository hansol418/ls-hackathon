"""Spec 부록 A의 단위 환산: 같은 물리량만 바꾸고, 성격이 다른 단위는 환산하지 않는다(FR-025, FR-026)."""

import pytest

from engine.domain.units import UnitUnconvertible, comparison_mode, to_base, unit_kind


@pytest.mark.parametrize(
    ("key", "value", "unit", "expected"),
    [
        ("duration", 2, "h", 7200),
        ("duration", 1, "min", 60),
        ("duration", 30, "s", 30),
        ("acceleration", 1.0, "G", 9.80665),
        ("acceleration", 9.8, "m/s²", 9.8),
        ("applied_voltage", 4.25, "kVDC", 4250),
        ("applied_voltage", 800, "V", 800),
        ("insulation_resistance", 500, "kΩ", 0.5),
        ("leakage_current", 8, "µA", 0.008),
        ("current", 1, "kA", 1000),
        ("temperature", -40, "°C", -40),
        ("temperature", -40, "℃", -40),
        ("frequency", 1, "kHz", 1000),
        ("sample_size", 3, "개", 3),
        ("cycles", 30, None, 30),
    ],
)
def test_converts_within_same_quantity(key, value, unit, expected):
    assert to_base(key, value, unit) == pytest.approx(expected)


def test_ac_rms_and_dc_are_different_kinds():
    assert unit_kind("applied_voltage", "Vrms") != unit_kind("applied_voltage", "VDC")
    assert unit_kind("applied_voltage", "kVrms") == unit_kind("applied_voltage", "Vrms")
    assert unit_kind("applied_voltage", "V") == unit_kind("applied_voltage", "VDC")


def test_unknown_unit_is_unconvertible():
    with pytest.raises(UnitUnconvertible):
        to_base("duration", 3, "fortnight")


def test_unit_of_other_quantity_is_unconvertible():
    with pytest.raises(UnitUnconvertible):
        to_base("duration", 3, "V")


@pytest.mark.parametrize(
    ("key", "mode"),
    [
        ("temperature", "range"),
        ("frequency", "range"),
        ("cycles", "at_least"),
        ("sample_size", "at_least"),
        ("leakage_current", "at_most"),
        ("axes", "items"),
        ("verification_method", "category"),
    ],
)
def test_comparison_mode_follows_spec_appendix(key, mode):
    assert comparison_mode(key) == mode



# 정답셋 4.1절의 영문 단위 코드도 받는다(2026-11-25 결정 A5: 둘 다 받기)
@pytest.mark.parametrize(
    ("key", "value", "unit", "expected"),
    [
        ("temperature", -40, "degC", -40),
        ("insulation_resistance", 100, "MOhm", 100),
        ("insulation_resistance", 1, "GOhm", 1000),
        ("acceleration", 1, "m_s2", 1),
        ("acceleration", 1, "g", 9.80665),
        ("duration", 1, "d", 86400),
        ("cycles", 30, "count", 30),
        ("humidity", 95, "pctRH", 95),
        ("humidity", 95, "%RH", 95),
        ("noise", 45, "dBA", 45),
        ("operate_time", 1, "s", 1000),
    ],
)
def test_english_unit_codes_are_accepted(key, value, unit, expected):
    assert to_base(key, value, unit) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("key", "mode"),
    [
        ("humidity", "range"),
        ("coil_voltage", "range"),
        ("pickup_voltage", "at_most"),
        ("contact_voltage_drop", "at_most"),
        ("operate_time", "at_most"),
        ("release_time", "at_most"),
        ("ip_code", "category"),
        ("chemicals", "items"),
        ("operating_mode", "category"),
        ("standard", "category"),
    ],
)
def test_keys_added_from_answer_set(key, mode):
    assert comparison_mode(key) == mode


# 셈 단위는 AI가 단어로 적기도 한다(실제 Claude 실행에서 operations에 unit="operations", 2026-11-25)
@pytest.mark.parametrize("unit", ["operations", "operation", "ops", "cycle", "cycles", "samples", "sample", "pcs", "times", "shocks", "Operations"])
def test_count_words_are_count_units(unit):
    assert to_base("operations", 3000, unit) == 3000
    assert to_base("sample_size", 3, unit) == 3


def test_spaces_inside_a_unit_are_ignored():
    """AI가 '% RH', 'm/s 2'처럼 단위 안에 띄어쓰기를 넣어 뽑으면 단위 변환 불가로 확인 필요가 되던 버그(C-DEV-03 3.6.4, 정현 11/26)."""
    from engine.domain.units import unit_kind
    assert unit_kind("humidity", "% RH") == unit_kind("humidity", "%RH")
    assert unit_kind("humidity", " % RH ") == unit_kind("humidity", "%")
