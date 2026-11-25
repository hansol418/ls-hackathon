"""판정 기준표 행(DB·시드 CSV) → CriterionRange. 최신 판만, 규격 번호와 판을 나눈다."""

from pathlib import Path

from engine.adapters.criteria_rows import criteria_from_csv, latest_ranges
from engine.domain.criteria import CriterionRange

ROWS = [
    {"standard": "ISO 16750-4:2010", "clause": "Operating temperature code G", "condition_key": "temperature", "min": "-40", "max": "85",
     "value": None, "unit": "degC", "version_label": "v0.3-2026-11-25"},
    {"standard": "ISO 16750-4:2010", "clause": "Operating temperature code G", "condition_key": "temperature", "min": -30, "max": 80,
     "value": None, "unit": "degC", "version_label": "v0.2-2026-11-25"},
    {"standard": "LS e-Mobility HV DC Relay Catalog 2024-11", "clause": "GER-M100ST: Insulation", "condition_key": "applied_voltage",
     "min": None, "max": None, "value": 1000, "unit": "V", "version_label": "v0.3-2026-11-25"},
]


def test_only_the_latest_version_and_standard_split_into_id_and_edition():
    ranges = latest_ranges(ROWS)
    assert ranges[0] == CriterionRange("ISO 16750-4", "2010", "Operating temperature code G", "temperature", -40.0, 85.0, "degC")
    assert len(ranges) == 2


def test_single_value_becomes_min_and_max_and_no_edition_stays_none():
    single = latest_ranges(ROWS)[1]
    assert (single.standard_id, single.edition, single.min, single.max) == ("LS e-Mobility HV DC Relay Catalog 2024-11", None, 1000.0, 1000.0)


def test_empty_table_is_empty():
    assert latest_ranges([]) == ()


def test_seed_csv_in_the_repo_loads_code_g():
    seed = Path(__file__).resolve().parents[1] / "docs" / "research" / "data" / "seed" / "judgement_criteria_seed_v0.3.csv"
    ranges = criteria_from_csv(seed)
    assert any(r.clause == "Operating temperature code G" and r.max == 85 for r in ranges) and len(ranges) > 100
