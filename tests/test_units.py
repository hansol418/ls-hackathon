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

