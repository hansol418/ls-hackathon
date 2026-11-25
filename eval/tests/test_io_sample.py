"""파일 읽기 시험: 실제 샘플 엑셀, JSON 모양들, 보고서 CLI, 키워드 기준선."""

import json
from collections import Counter
from pathlib import Path

import pytest

from eval import baseline_keyword, report
from eval.io import load_engine, load_gold
from eval.scoring import metric_by_key, score
from eval.xlsx_reader import load_requirements_xlsx, load_test_rows_xlsx, parse_loose_conditions, parse_location

SAMPLE_XLSX = Path(r"C:\Claude Code Folder\ls-hackathon-notes\deliverables-20261125\ev-relay-sample\v2"
                   r"\EV릴레이-샘플-정답.xlsx")
needs_sample = pytest.mark.skipif(not SAMPLE_XLSX.exists(), reason="샘플 엑셀은 저장소 밖에 있다")


def gold_as_engine(label):
    """정답 라벨을 엔진 출력 모양으로 되돌린다(완벽한 엔진 가정의 점검용)."""
    return {
        "requirement_id": label["requirement_id"], "source": label["source"], "verdict": label["verdict"],
        "reasons": label["reasons"], "missing_conditions": label["missing_conditions"],
        "candidates": [{"test_item_id": t, "confidence": 0.95} for t in label["match_ids"]],
        "matches": label["match_ids"],
        "bulk_exclude_reasons": ["combined_rows"] if label["bulk_should_exclude"] else [],
    }


@needs_sample
def test_sample_xlsx_counts():
    labels = load_gold(SAMPLE_XLSX)
    assert len(labels) == 11
    counts = Counter(label["verdict"] for label in labels)
    assert counts == {"satisfied": 5, "partial": 4, "needs_review": 1, "missing": 1}


@needs_sample
def test_sample_xlsx_fields_are_parsed():
    by_id = {label["requirement_id"]: label for label in load_gold(SAMPLE_XLSX)}
    assert by_id["REQ_A_ENV_010"]["source"] == {"document_id": "CTS-A-0001", "version": "Rev.B", "section": "3.1"}
    assert by_id["REQ_A_ENV_020"]["reasons"] == ["below_criteria"]
    assert by_id["REQ_A_ENV_020"]["missing_conditions"][0]["min_inclusive"] is False
    assert by_id["REQ_A_MECH_010"]["missing_conditions"] == [{"key": "axes", "missing_items": ["X", "Y"]}]
    assert by_id["REQ_A_ELE_040"]["match_ids"] == [] and by_id["REQ_A_ELE_040"]["hard_negatives"] == ["DV-09"]
    assert by_id["REQ_A_ELE_020"]["reasons"] == ["unit_unconvertible"]
    assert by_id["REQ_A_ELE_010"]["bulk_should_exclude"] is False
    assert by_id["REQ_A_ENV_020"]["bulk_should_exclude"] is None


@needs_sample
def test_perfect_engine_scores_perfectly_on_sample():
    labels = load_gold(SAMPLE_XLSX)
    records = load_engine_from_object([gold_as_engine(label) for label in labels])
    result = score(labels, records)
    for key in ("extraction_rate", "match_hit_at_1", "detection_rate", "verdict_agreement",
                "reason_accuracy", "missing_condition_accuracy", "bulk_exclusion_accuracy"):
        assert metric_by_key(result, key)["value"] == pytest.approx(1.0), key
    assert metric_by_key(result, "false_call_rate")["value"] == 0.0
    assert result["escape_count"] == 0


def load_engine_from_object(content):
    from eval.io import engine_records_from_object
    return engine_records_from_object(content)


@needs_sample
def test_keyword_baseline_runs_on_sample(tmp_path):
    requirements = load_requirements_xlsx(SAMPLE_XLSX)
    test_rows = load_test_rows_xlsx(SAMPLE_XLSX, "DVP&R (가)")
    assert len(requirements) == 11 and len(test_rows) == 10
    assert all("REQ_A" not in row["text_original"] for row in test_rows)
    predictions = baseline_keyword.predict(requirements, test_rows)
    result = score(load_gold(SAMPLE_XLSX), load_engine_from_object(predictions))
    assert metric_by_key(result, "extraction_rate")["value"] == 1.0
    out = tmp_path / "baseline.json"
    baseline_keyword.main(["--xlsx", str(SAMPLE_XLSX), "--out", str(out)])
    assert len(json.loads(out.read_text(encoding="utf-8"))["requirements"]) == 11


def test_report_cli_writes_korean_markdown(tmp_path, capsys):
    case_dir = tmp_path / "C-DEV-01"
    case_dir.mkdir()
    requirements = [{"requirement_id": "R-5", "source": {"document_id": "D-REQ-1", "section": "4.3.2"}},
                    {"requirement_id": "R-6", "source": {"document_id": "D-REQ-1", "section": "4.3.3"}}]
    gold_labels = {"case_id": "C-DEV-01", "labels": [
        {"requirement_id": "R-5", "match": {"test_item_ids": ["T-12"]}, "verdict": "partial",
         "reasons": ["condition_subset"], "gold": {"gap_id": "G-03", "label_status": "final"}},
        {"requirement_id": "R-6", "match": {"test_item_ids": ["T-13"]}, "verdict": "satisfied",
         "gold": {"bulk_should_exclude": "no", "label_status": "final"}}]}
    (case_dir / "requirements.json").write_text(json.dumps(requirements), encoding="utf-8")
    (case_dir / "gold.json").write_text(json.dumps(gold_labels), encoding="utf-8")
    engine_output = {"case_id": "C-DEV-01",
                     "requirements": [{"requirement_id": "X-1", "source": {"document_id": "D-REQ-1", "section": "4.3.2"}},
                                      {"requirement_id": "X-2", "source": {"document_id": "D-REQ-1", "section": "4.3.3"}}],
                     "matches": [{"requirement_id": "X-1", "candidates": [{"test_item_id": "T-12", "confidence": 0.9}]}],
                     "verdicts": [{"requirement_id": "X-1", "verdict": "satisfied", "bulk_exclude_reasons": []},
                                  {"requirement_id": "X-2", "verdict": "satisfied", "bulk_exclude_reasons": []}]}
    pred_path = tmp_path / "pred.json"
    pred_path.write_text(json.dumps(engine_output), encoding="utf-8")
    out = tmp_path / "report.md"
    report.main(["--gold", str(case_dir), "--pred", str(pred_path), "--out", str(out)])
    text = out.read_text(encoding="utf-8")
    for name in ("검출률", "과검률", "미검률", "유출", "요구 추출률", "짝 적중률@3", "Wilson 95 % CI"):
        assert name in text
    assert "**유출** 1건" in text
    assert "채점 보고서" in capsys.readouterr().out
    assert len(load_engine(pred_path)) == 2


def test_parse_loose_conditions_and_location():
    parsed = parse_loose_conditions("{key: cycles, min: 15, min_inclusive: false, max: 30, max_inclusive: true, unit: count}")
    assert parsed == [{"key": "cycles", "min": 15, "min_inclusive": False, "max": 30, "max_inclusive": True,
                       "unit": "count"}]
    assert parse_loose_conditions('{"key": "axes", "missing_items": ["X"]}') == [{"key": "axes", "missing_items": ["X"]}]
    assert parse_loose_conditions(None) == []
    assert parse_location("CTS-A-0001 Rev.B §3.10")["section"] == "3.10"


def test_keyword_baseline_threshold():
    rows = [{"test_item_id": "T1", "text_original": "salt spray 96 h"},
            {"test_item_id": "T2", "text_original": "vibration 10 Hz"}]
    requirement = {"requirement_id": "R", "text_original": "Salt spray for 96 h", "source": None}
    prediction = baseline_keyword.predict_one(requirement, rows, threshold=0.5)
    assert prediction["verdict"] == "satisfied" and prediction["matches"] == ["T1"]
    assert baseline_keyword.predict_one(requirement, rows, threshold=0.99)["verdict"] == "missing"
    assert baseline_keyword.tokenize("1,000 V") == {"1000", "v"}
