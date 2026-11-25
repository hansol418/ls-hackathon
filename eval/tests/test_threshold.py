"""짝 확신도 기준값별 일괄 확정 표 시험 (한솔 결정 B1)."""

from eval.normalize import normalize_engine
from eval.scoring import score
from eval.tests.helpers import engine, gold


def table_at(result, threshold):
    return next(row for row in result["threshold_table"] if row["threshold"] == threshold)


def make_case():
    gold_labels = [
        gold("R1", "1", "satisfied"), gold("R2", "2", "satisfied"), gold("R3", "3", "partial", reasons=["below_criteria"]),
        gold("R4", "4", "satisfied"), gold("R5", "5", "missing"), gold("R6", "6", "needs_review", reasons=["value_missing"]),
    ]
    engine_records = [
        engine("E1", "1", "satisfied", candidates=[("T1", 0.95)], matches=["T1"]),
        engine("E2", "2", "satisfied", candidates=[("T2", 0.75)], matches=["T2"], bulk=["confidence_below_threshold"]),
        engine("E3", "3", "satisfied", candidates=[("T3", 0.65)], matches=["T3"], bulk=["confidence_below_threshold"]),
        engine("E4", "4", "satisfied", candidates=[("T4", 0.99), ("T5", 0.9)], matches=["T4", "T5"], bulk=["combined_rows"]),
        engine("E5", "5", "partial", candidates=[("T6", 0.9)], matches=["T6"]),
        engine("E6", "6", "satisfied", candidates=[("T7", 0.85)], matches=["T7"]),
    ]
    return gold_labels, engine_records


def test_lower_threshold_automates_more_and_lets_gaps_escape():
    result = score(*make_case())
    low, current, high = table_at(result, 0.6), table_at(result, 0.8), table_at(result, 0.9)
    # 0.6: R1·R2(정답 충족)와 R3(검증 갭), R6(정답 확인 필요)이 대상
    assert (low["eligible"], low["auto"], low["escape"], low["needs_review"]) == (4, 2, 1, 1)
    # 0.8: R2(0.75)·R3(0.65)이 빠진다
    assert (current["eligible"], current["auto"], current["escape"], current["needs_review"]) == (2, 1, 0, 1)
    # 0.9: R6(0.85)도 빠진다. R4는 여러 행 합침이라 기준값과 상관없이 늘 빠진다
    assert (high["eligible"], high["auto"], high["escape"]) == (1, 1, 0)
    assert (high["gold_satisfied"], high["gold_gaps"]) == (3, 2)


def test_threshold_uses_lowest_confidence_of_chosen_matches():
    gold_labels = [gold("R1", "1", "satisfied")]
    engine_records = [engine("E1", "1", "satisfied", candidates=[("T1", 0.95), ("T2", 0.72)], matches=["T1", "T2"])]
    result = score(gold_labels, engine_records)
    assert table_at(result, 0.7)["eligible"] == 1 and table_at(result, 0.8)["eligible"] == 0


def test_missing_bulk_column_is_counted_as_unknown():
    record = {"requirement_id": "E1", "case_id": "C1", "source": {"document_id": "D-REQ-1", "section": "1"},
              "verdict": "satisfied", "candidates": [{"test_item_id": "T1", "confidence": 0.9}], "matches": ["T1"]}
    result = score([gold("R1", "1", "partial", reasons=["below_criteria"])], [normalize_engine(record)])
    row = table_at(result, 0.8)
    assert (row["eligible"], row["escape"], row["unknown"]) == (0, 0, 1)


def test_confidence_equal_to_threshold_is_eligible():
    """엔진은 확신도 < 기준값일 때만 뺀다. 같으면 일괄 확정 대상이다."""
    result = score([gold("R1", "1", "satisfied")], [engine("E1", "1", "satisfied", candidates=[("T1", 0.8)], matches=["T1"])])
    assert table_at(result, 0.8)["eligible"] == 1 and table_at(result, 0.9)["eligible"] == 0


def test_split_requirement_is_eligible_if_any_satisfied_part_is():
    """엔진이 한 요구를 둘로 쪼갰을 때 충족 조각 하나라도 대상이면 그 요구는 연구원 확인 없이 확정될 수 있다."""
    gold_labels = [gold("R1", "1", "partial", reasons=["below_criteria"])]
    engine_records = [
        engine("E1a", "1", "satisfied", candidates=[("T1", 0.85)], matches=["T1"]),
        engine("E1b", "1", "satisfied", candidates=[("T2", 0.6)], matches=["T2"], bulk=["confidence_below_threshold"]),
    ]
    result = score(gold_labels, engine_records)
    assert [table_at(result, t)["escape"] for t in (0.5, 0.8, 0.9)] == [1, 1, 0]  # 0.85 조각이 0.9에서야 빠진다
    assert result["escape_count"] == 1  # 대표 숫자의 유출(엔진 0.8)과 같은 판단
