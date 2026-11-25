"""판정·짝·이유·빠진 조건·유출·일괄 제외 지표 시험 (정답셋-모양 7절)."""

import pytest

from eval.scoring import metric_by_key, score
from eval.tests.helpers import engine, gold


def value(result, key):
    return metric_by_key(result, key)["value"]


@pytest.fixture
def verdict_case():
    """충족 3 · 부분 검증 2 · 누락 1 · 확인 필요 1인 손으로 만든 검토 건."""
    gold_labels = [
        gold("R1", "1", "satisfied"), gold("R2", "2", "satisfied"), gold("R3", "3", "satisfied"),
        gold("R4", "4", "partial", reasons=["condition_subset"]), gold("R5", "5", "partial", reasons=["below_criteria"]),
        gold("R6", "6", "missing"), gold("R7", "7", "needs_review", reasons=["unit_unconvertible"]),
    ]
    engine_records = [
        engine("E1", "1", "satisfied"), engine("E2", "2", "partial"), engine("E3", "3", "needs_review"),
        engine("E4", "4", "partial", reasons=["condition_subset"]), engine("E5", "5", "satisfied"),
        engine("E6", "6", "needs_review"), engine("E7", "7", "satisfied"),
    ]
    return gold_labels, engine_records


def test_detection_counts_needs_review_as_detected(verdict_case):
    result = score(*verdict_case)
    detection = metric_by_key(result, "detection_rate")
    assert (detection["numerator"], detection["denominator"]) == (2, 3)
    assert value(result, "miss_rate") == pytest.approx(1 - detection["value"])


def test_unextracted_gap_counts_as_missed_in_detection():
    """엔진이 뽑지 못한 검증 갭은 검출률 분모에 들어가 놓침으로 센다(한솔 결정 11/25)."""
    gold_labels = [
        gold("R1", "1", "partial", reasons=["below_criteria"]), gold("R2", "2", "missing"),
        gold("R3", "3", "satisfied"), gold("R4", "4", "satisfied"),
    ]
    engine_records = [engine("E1", "1", "partial"), engine("E3", "3", "satisfied")]  # R2(갭)·R4(충족) 못 뽑음
    result = score(gold_labels, engine_records)
    detection = metric_by_key(result, "detection_rate")
    miss = metric_by_key(result, "miss_rate")
    assert (detection["numerator"], detection["denominator"]) == (1, 2)
    assert (miss["numerator"], miss["denominator"]) == (1, 2)
    # 과검률·유출은 엔진이 판정을 낸 요구만 본다
    false_call = metric_by_key(result, "false_call_rate")
    assert (false_call["numerator"], false_call["denominator"]) == (0, 1)
    assert result["escape_count"] == 0


def test_false_call_denominator_is_gold_satisfied(verdict_case):
    false_call = metric_by_key(score(*verdict_case), "false_call_rate")
    assert (false_call["numerator"], false_call["denominator"]) == (2, 3)


def test_gold_needs_review_is_outside_gap_metrics_and_reported(verdict_case):
    result = score(*verdict_case)
    assert metric_by_key(result, "detection_rate")["denominator"] == 3
    assert [(g["requirement_id"], e["verdict"]) for g, e in result["gold_needs_review"]] == [("R7", "satisfied")]


def test_needs_review_rate_agreement_and_confusion(verdict_case):
    result = score(*verdict_case)
    assert value(result, "needs_review_rate") == pytest.approx(2 / 7)
    assert value(result, "verdict_agreement") == pytest.approx(2 / 7)
    assert result["confusion"]["missing"]["needs_review"] == 1
    assert result["confusion"]["needs_review"]["satisfied"] == 1
    assert sum(sum(row.values()) for row in result["confusion"].values()) == 7


def test_partial_detection_rate(verdict_case):
    assert value(score(*verdict_case), "partial_detection_rate") == pytest.approx(0.5)


def test_escape_requires_empty_bulk_exclude_reasons(verdict_case):
    result = score(*verdict_case)
    assert result["escape_count"] == 1
    assert value(result, "escape_rate") == pytest.approx(1 / 3)
    gold_labels, engine_records = verdict_case
    engine_records[4] = engine("E5", "5", "satisfied", bulk=["combined_rows"])
    guarded = score(gold_labels, engine_records)
    assert guarded["escape_count"] == 0 and value(guarded, "escape_rate") == 0.0


def test_match_hit_at_k_precision_and_hard_negatives():
    gold_labels = [
        gold("R1", "1", "satisfied", match=["T1"]),
        gold("R2", "2", "partial", match=["T2"], hard=["T9"]),
        gold("R3", "3", "missing", hard=["T5"]),
    ]
    engine_records = [
        engine("E1", "1", "satisfied", candidates=[("T1", 0.9), ("T7", 0.2)]),
        engine("E2", "2", "partial", candidates=[("T9", 0.8), ("T3", 0.5), ("T2", 0.4)], matches=["T9", "T2"]),
        engine("E3", "3", "satisfied", candidates=[("T5", 0.6)]),
    ]
    result = score(gold_labels, engine_records)
    assert value(result, "match_hit_at_1") == pytest.approx(0.5)
    assert value(result, "match_hit_at_3") == pytest.approx(1.0)
    precision = metric_by_key(result, "match_precision")
    assert (precision["numerator"], precision["denominator"]) == (2, 4)
    hard = metric_by_key(result, "hard_negative_rate")
    assert (hard["numerator"], hard["denominator"]) == (2, 4)


def test_reason_jaccard_and_per_reason_precision_recall():
    gold_labels = [
        gold("R1", "1", "partial", reasons=["condition_subset", "below_criteria"]),
        gold("R2", "2", "partial", reasons=["method_mismatch"]),
        gold("R3", "3", "partial", reasons=["insufficient_samples"]),
    ]
    engine_records = [
        engine("E1", "1", "partial", reasons=["condition_subset"]),
        engine("E2", "2", "partial", reasons=["method_mismatch"]),
        engine("E3", "3", "missing"),
    ]
    result = score(gold_labels, engine_records)
    reason = metric_by_key(result, "reason_accuracy")
    assert reason["value"] == pytest.approx((0.5 + 1.0) / 2) and reason["denominator"] == 2
    assert value(result, "reason_precision:condition_subset") == 1.0
    assert value(result, "reason_recall:below_criteria") == 0.0
    assert metric_by_key(result, "reason_recall:insufficient_samples")["denominator"] == 0


def test_missing_condition_accuracy_matches_key_end_and_items():
    temp_gap = {"key": "temperature", "min": -40, "min_inclusive": True, "max": 85, "max_inclusive": False, "unit": "degC"}
    wrong_end = dict(temp_gap, max_inclusive=True)
    axes = {"key": "axes", "missing_items": ["X", "Y"]}
    old_shape = {"key": "cycles", "uncovered": {"min": 15, "max": 30}, "unit": "count"}
    flat_cycles = {"key": "cycles", "min": 15, "min_inclusive": True, "max": 30, "max_inclusive": True, "unit": "count"}
    gold_labels = [
        gold("R1", "1", "partial", missing=[temp_gap]), gold("R2", "2", "partial", missing=[axes]),
        gold("R3", "3", "partial", missing=[flat_cycles]), gold("R4", "4", "partial"),
    ]
    engine_records = [
        engine("E1", "1", "partial", missing=[wrong_end]),
        engine("E2", "2", "partial", missing=[{"key": "axes", "missing_items": ["Y", "X"]}]),
        engine("E3", "3", "partial", missing=[old_shape]), engine("E4", "4", "partial"),
    ]
    result = score(gold_labels, engine_records)
    exact = metric_by_key(result, "missing_condition_accuracy")
    assert (exact["numerator"], exact["denominator"]) == (3, 4)
    assert value(result, "missing_condition_recall") == pytest.approx(2 / 3)


def test_bulk_exclusion_accuracy_ignores_confidence_reason():
    gold_labels = [
        gold("R1", "1", "satisfied", bulk="no"), gold("R2", "2", "satisfied", bulk="yes"),
        gold("R3", "3", "satisfied", bulk="no"), gold("R4", "4", "satisfied", bulk="no"),
        gold("R5", "5", "partial"),
    ]
    engine_records = [
        engine("E1", "1", "satisfied", bulk=["confidence_below_threshold"]),
        engine("E2", "2", "satisfied", bulk=["combined_rows"]),
        engine("E3", "3", "satisfied", bulk=["edition_value_compared"]),
        engine("E4", "4", "partial"),
        engine("E5", "5", "satisfied"),
    ]
    bulk = metric_by_key(score(gold_labels, engine_records), "bulk_exclusion_accuracy")
    assert (bulk["numerator"], bulk["denominator"]) == (2, 3)


def test_every_proportion_has_wilson_and_multi_case_bootstrap():
    gold_labels = [gold(f"R{i}", str(i), "partial", case=f"C{i % 3}") for i in range(9)]
    engine_records = [engine(f"E{i}", str(i), "partial" if i % 2 else "satisfied", case=f"C{i % 3}") for i in range(9)]
    detection = metric_by_key(score(gold_labels, engine_records), "detection_rate")
    assert detection["wilson_ci"] is not None and detection["bootstrap_ci"] is not None
    assert detection["wilson_ci"][0] <= detection["value"] <= detection["wilson_ci"][1]


def test_s9_is_tallied_separately():
    """S9(규격 코드만)는 엔진 1차가 확인 필요(값 없음)를 내므로 따로 집계한다(한솔 결정 11/25)."""
    gold_labels = [
        gold("R1", "1", "satisfied", edge=["S2", "S9"]), gold("R2", "2", "partial", reasons=["below_criteria"]),
        gold("R3", "3", "satisfied", edge="S9"), gold("R4", "4", "satisfied"),
    ]
    engine_records = [
        engine("E1", "1", "needs_review", reasons=["value_missing"]), engine("E2", "2", "partial"),
        engine("E3", "3", "satisfied"), engine("E4", "4", "satisfied"),
    ]
    result = score(gold_labels, engine_records)
    assert [g["requirement_id"] for g, _ in result["s9"]["pairs"]] == ["R1", "R3"]
    assert metric_by_key(result, "false_call_rate")["numerator"] == 1          # 전체에서는 R1이 과검
    without = {m["key"]: m for m in result["s9"]["metrics_without"]}
    assert (without["false_call_rate"]["numerator"], without["false_call_rate"]["denominator"]) == (0, 1)
    assert (without["detection_rate"]["numerator"], without["detection_rate"]["denominator"]) == (1, 1)
