"""계약 JSON ↔ 도메인 값. 규격은 정답셋 4.1절과 같은 {id, edition, code} 모양을 읽고 쓴다(2026-11-25 결정 A4)."""

from engine.adapters.contract_json import condition_from_json, condition_to_json
from engine.domain.models import Condition


def test_standard_object_value_is_read():
    raw = {"key": "standard", "value": {"id": "ISO 16750-4", "edition": "2023", "code": "G"}}
    assert condition_from_json(raw) == Condition(key="standard", value="ISO 16750-4", edition="2023", code="G")


def test_standard_with_flat_fields_is_read():
    raw = {"key": "standard", "value": "ISO 16750-4", "edition": "2010", "code": None}
    assert condition_from_json(raw) == Condition(key="standard", value="ISO 16750-4", edition="2010")


def test_standard_is_written_back_as_object():
    condition = Condition(key="standard", value="ISO 16750-4", edition="2023", code="G")
    assert condition_to_json(condition)["value"] == {"id": "ISO 16750-4", "edition": "2023", "code": "G"}


def test_edition_number_is_kept_as_text():
    raw = {"key": "standard", "value": {"id": "ISO 16750-4", "edition": 2023}}
    assert condition_from_json(raw).edition == "2023"


def test_plain_condition_round_trip():
    condition = Condition(key="cycles", min=30.0)
    assert condition_from_json(condition_to_json(condition)) == condition
