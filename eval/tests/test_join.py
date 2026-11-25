"""정답 ↔ 엔진 짝짓기 규칙 시험 (정답셋-모양 6절)."""

import pytest

from eval import codes
from eval.normalize import location_key
from eval.scoring import join, metric_by_key, score
from eval.tests.helpers import engine, gold


def test_join_uses_location_not_requirement_id():
    joined = join([gold("R-5", "4.3.2", "partial")], [engine("E-99", "§4.3.2", "partial")])
    assert len(joined["pairs"]) == 1
    assert joined["pairs"][0][1]["requirement_ids"] == ["E-99"]


def test_location_key_normalizes_section_marks():
    assert location_key({"document_id": "D", "section": "§ 3.1"}) == location_key({"document_id": "D", "section": "3.1"})
    assert location_key({"document_id": "D", "page": 12}) == ("", "D", "page:12")
    assert location_key({"document_id": "D"}) is None


def test_split_requirement_takes_worst_verdict_and_union_of_reasons():
    gold_labels = [gold("R-5", "4.3.2", "partial", reasons=["condition_subset", "below_criteria"])]
    engine_records = [
        engine("R-5a", "4.3.2", "satisfied", candidates=[("T-1", 0.9)]),
        engine("R-5b", "4.3.2", "partial", reasons=["condition_subset"], candidates=[("T-2", 0.95)]),
        engine("R-5c", "4.3.2", "needs_review", reasons=["value_missing"]),
        engine("R-5d", "4.3.2", "partial", reasons=["below_criteria"]),
    ]
    (_, aggregated), = join(gold_labels, engine_records)["pairs"]
    assert aggregated["verdict"] == codes.PARTIAL
    assert aggregated["reasons"] == ["below_criteria", "condition_subset", "value_missing"]
    assert [test_id for test_id, _ in aggregated["candidates"]] == ["T-2", "T-1"]


def test_missing_beats_everything_when_split():
    engine_records = [engine("a", "1", "partial"), engine("b", "1", "missing"), engine("c", "1", "needs_review")]
    (_, aggregated), = join([gold("R", "1", "missing")], engine_records)["pairs"]
    assert aggregated["verdict"] == codes.MISSING


def test_spurious_and_not_extracted_are_counted():
    gold_labels = [gold("R-1", "1", "satisfied"), gold("R-2", "2", "satisfied")]
    engine_records = [engine("E-1", "1", "satisfied"), engine("E-9", "9", "partial")]
    joined = join(gold_labels, engine_records)
    assert [g["requirement_id"] for g in joined["not_extracted"]] == ["R-2"]
    assert joined["spurious"][0]["requirement_ids"] == ["E-9"]
    assert metric_by_key(score(gold_labels, engine_records), "extraction_rate")["value"] == pytest.approx(0.5)


def test_manual_requirements_are_excluded_from_ai_scores():
    gold_labels = [gold("R-1", "1", "partial"), gold("R-M", "M1", "missing", origin="manual")]
    engine_records = [engine("E-1", "1", "partial"), engine("E-M", "M1", "satisfied", origin="manual"),
                      engine("E-M2", "M2", "satisfied", origin="manual")]
    result = score(gold_labels, engine_records)
    joined = result["joined"]
    assert len(joined["pairs"]) == 1 and joined["spurious"] == []
    assert joined["manual_excluded"] == (1, 2)
    assert metric_by_key(result, "detection_rate")["denominator"] == 1


def test_same_section_in_different_cases_does_not_collide():
    gold_labels = [gold("R-1", "1", "satisfied", case="A"), gold("R-1", "1", "partial", case="B")]
    engine_records = [engine("E", "1", "satisfied", case="A"), engine("E", "1", "partial", case="B")]
    assert metric_by_key(score(gold_labels, engine_records), "verdict_agreement")["value"] == 1.0


def test_engine_without_case_id_uses_single_gold_case():
    joined = join([gold("R-1", "1", "satisfied", case="A")], [engine("E", "1", "satisfied", case="")])
    assert len(joined["pairs"]) == 1


def test_engine_without_case_id_and_many_gold_cases_is_an_error():
    gold_labels = [gold("R-1", "1", "satisfied", case="A"), gold("R-2", "1", "satisfied", case="B")]
    with pytest.raises(ValueError, match="case_id"):
        join(gold_labels, [engine("E", "1", "satisfied", case="")])


def test_duplicate_gold_location_is_an_error():
    with pytest.raises(ValueError, match="원문 위치가 같습니다"):
        join([gold("R-1", "1", "satisfied"), gold("R-2", "1", "partial")], [])


def test_engine_without_location_is_reported_not_joined():
    record = engine("E", "1", "satisfied")
    record["source"] = None
    joined = join([gold("R-1", "1", "satisfied")], [record])
    assert joined["unlocated"] == [record] and joined["pairs"] == []


def test_unknown_verdict_code_is_rejected():
    with pytest.raises(ValueError, match="판정 값"):
        gold("R", "1", "pass")
