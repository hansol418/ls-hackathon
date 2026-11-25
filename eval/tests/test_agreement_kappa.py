"""평가자 간 일치도 양식·비교 시험 (판정 기준서 6절)."""

import json

import openpyxl
import pytest

from eval import agreement_kappa as ak


@pytest.fixture
def dev_dir(tmp_path):
    case = tmp_path / "C-DEV-09"
    case.mkdir()
    requirements = [{"requirement_id": rid, "text_original": f"text {rid}",
                     "source": {"document_id": "D-1", "version": "Rev.A", "section": rid}} for rid in ("1", "2", "3")]
    golds = [
        {"requirement_id": "1", "verdict": "satisfied", "reasons": [], "match": {"test_item_ids": ["T-1"]}},
        {"requirement_id": "2", "verdict": "partial", "reasons": ["below_criteria"], "match": {"test_item_ids": ["T-2"]}},
        {"requirement_id": "3", "verdict": "missing", "reasons": [], "match": {"test_item_ids": []}},
    ]
    (case / "requirements.json").write_text(json.dumps({"requirements": requirements}), encoding="utf-8")
    (case / "gold.json").write_text(json.dumps({"labels": golds}), encoding="utf-8")
    return tmp_path


def fill(path, answers):
    workbook = openpyxl.load_workbook(path)
    sheet = workbook["라벨"]
    for row in sheet.iter_rows(min_row=2):
        verdict, reasons, matches = answers[row[1].value]
        row[4].value, row[5].value, row[6].value = matches, verdict, reasons
    workbook.save(path)


def test_read_discussed_merges_repeated_rows(tmp_path):
    md = tmp_path / "agreement.md"
    md.write_text("| 검토 건 | 요구 | 어디서 |\n|---|---|---|\n| C-DEV-02 | C-01 | 질문 1 |\n"
                  "| C-DEV-02 | C-01, C-05 | 질문 4 |\n| C-DEV-03 | 3.3.2 | 질문 3 |\n", encoding="utf-8")
    assert ak.read_discussed(md) == {("C-DEV-02", "C-01"), ("C-DEV-02", "C-05"), ("C-DEV-03", "3.3.2")}


def test_sheet_leaves_out_discussed_and_answers(dev_dir, tmp_path):
    out = tmp_path / "sheet.xlsx"
    assert ak.write_sheet(dev_dir, {("C-DEV-09", "2")}, out) == 2
    rows = list(openpyxl.load_workbook(out)["라벨"].iter_rows(values_only=True))
    assert [r[1] for r in rows[1:]] == ["1", "3"]
    assert all(r[4] is None and r[5] is None for r in rows[1:])  # 정답(짝·판정)은 비어 있다


def test_compare_reports_kappa_split_and_discussed_view(dev_dir, tmp_path):
    out = tmp_path / "sheet.xlsx"
    ak.write_sheet(dev_dir, set(), out)
    fill(out, {"1": ("충족", "", "T-1"), "2": ("부분 검증", "기준값 미달", "T-2"), "3": ("확인 필요", "값 없음", "")})
    dev_set, labels = ak.read_dev_set(dev_dir), ak.read_labels(out)
    result = ak.agreement(dev_set, labels, list(labels))
    assert (result["n"], result["verdict_agree"], result["match_agree"]) == (3, 2, 3)
    assert result["reason_agree"] == (1, 1)
    assert result["split"] == [(("C-DEV-09", "3"), "missing", "needs_review")]
    text = ak.render(dev_dir, out, {("C-DEV-09", "3")})
    assert "| 논의한 요구 뺌 | 2 | 1.000 |" in text


def test_unfilled_rows_are_skipped(dev_dir, tmp_path):
    out = tmp_path / "sheet.xlsx"
    ak.write_sheet(dev_dir, set(), out)
    fill(out, {"1": ("충족", "", "T-1"), "2": (None, None, None), "3": (None, None, None)})
    assert list(ak.read_labels(out)) == [("C-DEV-09", "1")]
