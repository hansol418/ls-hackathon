"""검증에서 찾은 문제의 회귀 시험 (쪼갠 요구의 유출, 제외 사유 칸 없음, 이유 포함률, 위치 키)."""

import pytest

from eval.normalize import location_key, normalize_engine
from eval.scoring import metric_by_key, score
from eval.tests.helpers import engine, gold


def counts(result, key):
    metric = metric_by_key(result, key)
    return metric["numerator"], metric["denominator"]


def test_split_escape_when_one_satisfied_part_is_bulk_eligible():
    # 정답 누락. 엔진이 둘로 쪼개 둘 다 충족, 한 조각만 제외 사유가 있다
    # → 다른 조각은 연구원 확인 없이 일괄 확정될 수 있으므로 유출이다
    result = score(
        [gold("R1", "5", "missing")],
        [engine("A", "5", "satisfied", bulk=["combined_rows"]), engine("B", "5", "satisfied")],
    )
    assert result["escape_count"] == 1
    assert counts(result, "escape_rate") == (1, 1)


def test_no_escape_when_every_satisfied_part_is_excluded():
    result = score(
        [gold("R1", "5", "missing")],
        [engine("A", "5", "satisfied", bulk=["combined_rows"]),
         engine("B", "5", "satisfied", bulk=["edition_value_compared"])],
    )
    assert result["escape_count"] == 0
    assert counts(result, "escape_rate") == (0, 1)


def _engine_without_bulk_field(rid, section, verdict):
    return normalize_engine({
        "requirement_id": rid, "case_id": "C1",
        "source": {"document_id": "D-REQ-1", "section": section},
        "verdict": verdict,
    })


def test_missing_bulk_field_is_unknown_not_escape():
    result = score([gold("R1", "2", "missing")], [_engine_without_bulk_field("A", "2", "satisfied")])
    assert result["escape_count"] == 0
    assert counts(result, "escape_rate") == (0, 0)
    assert [g["requirement_id"] for g, _ in result["escape_unknown"]] == ["R1"]


def test_bulk_exclusion_needs_every_satisfied_part_excluded():
    result = score(
        [gold("R1", "3", "satisfied", bulk=True)],
        [engine("A", "3", "satisfied", bulk=["combined_rows"]), engine("B", "3", "satisfied")],
    )
    # 한 조각은 일괄 확정 대상이라 "엔진이 제외했다"가 아니다 → 정답(제외해야 함)과 불일치
    assert counts(result, "bulk_exclusion_accuracy") == (0, 1)


def test_reason_inclusion():
    result = score(
        [gold("R1", "1", "partial", reasons=["condition_subset", "below_criteria"]),
         gold("R2", "2", "partial", reasons=["insufficient_samples"])],
        [engine("A", "1", "partial", reasons=["condition_subset"]),
         engine("B", "2", "partial", reasons=["insufficient_samples", "below_criteria"])],
    )
    # R1: 정답 이유 2개 중 1개만 냄 → 포함 아님. R2: 정답 이유를 모두 냄(더 낸 것은 Jaccard가 센다)
    assert counts(result, "reason_inclusion") == (1, 2)
    assert metric_by_key(result, "reason_accuracy")["value"] == pytest.approx((0.5 + 0.5) / 2)


def test_location_key_cell_and_row_normalization():
    a = location_key({"document_id": "D1", "section": "3.5", "cell": "s1"}, "C1")
    b = location_key({"document_id": "D1", "section": "3.5", "cell": "s2"}, "C1")
    assert a != b  # 같은 절의 두 요구를 셀로 나눌 수 있다
    assert location_key({"document_id": "D1", "section": "3.5"}, "C1") == ("C1", "D1", "section:3.5")
    assert (location_key({"document_id": "D2", "sheet": "DVP&R", "row": 12.0}, "C1")
            == location_key({"document_id": "D2", "sheet": " DVP&R ", "row": " 12 "}, "C1"))


def test_dev_gold_links_with_xlsx_baseline():
    # 개발용 정답의 원문 위치는 document_id와 version을 나눠 적는다(정답셋-모양 4절).
    # 엑셀 샘플에서 만든 기준선 출력과 요구 15개가 모두 이어져야 한다(11/25 규칙 사례 4개 추가)
    from pathlib import Path

    from eval.baseline_keyword import predict
    from eval.io import load_gold
    from eval.normalize import normalize_engine
    from eval.xlsx_reader import load_requirements_xlsx, load_test_rows_xlsx

    case_dir = Path(__file__).resolve().parents[1] / "dev" / "C-DEV-01"
    # 11/25 요구 문서와 시험 문서를 파일로 나눔(한솔 요청)
    gold_labels = load_gold(case_dir)
    requirements = load_requirements_xlsx(case_dir / "CTS-A-0001 Rev.B.xlsx")
    test_rows = load_test_rows_xlsx(case_dir / "DVPR-EVR-2026-01.xlsx", "DVP&R")
    engine_records = [normalize_engine(r, "C-DEV-01") for r in predict(requirements, test_rows)]
    result = score(gold_labels, engine_records)
    assert len(result["joined"]["pairs"]) == 15
    assert result["joined"]["not_extracted"] == []


def test_judge_api_used_test_item_ids_are_chosen_matches():
    record = normalize_engine({
        "requirement_id": "R-1", "case_id": "C1",
        "source": {"document_id": "D-REQ-1", "section": "1"},
        "verdict": "partial", "reasons": ["below_criteria"],
        "used_test_item_ids": ["T-1"],
        "candidates": [{"test_item_id": "T-9", "confidence": 0.95}, {"test_item_id": "T-1", "confidence": 0.9}],
        "bulk_exclude_reasons": [],
    })
    assert record["matches"] == ["T-1"]
    assert [t for t, _ in record["candidates"]] == ["T-9", "T-1"]
