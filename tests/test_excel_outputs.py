"""결과물 Excel(Spec-outputs FR-306, SC-304). 만든 파일을 다시 열어 시트·머리글·행을 본다."""

import io

from openpyxl import load_workbook

from engine.adapters.excel_outputs import outputs_to_xlsx
from engine.usecases.outputs import build_outputs
from tests.test_outputs import MISSING_TEMP, SUPPLEMENT, confirmation, requirement, snapshot, verdict


def workbook(kind="carry_over"):
    verdicts = [verdict("R-001", "satisfied", used=["DV-01"]),
                verdict("R-002", "partial", ["below_criteria"], [MISSING_TEMP], [SUPPLEMENT]),
                verdict("R-003", "missing")]
    confirmations = [confirmation("R-001", "verdict_confirmed", "2026-11-25T11:00:00+00:00", "satisfied"),
                     confirmation("R-001", "reuse_recorded", "2026-11-25T11:30:00+00:00", reuse="accepted")]
    outputs = build_outputs(snapshot([requirement(c) for c in ("R-001", "R-002", "R-003")], verdicts, confirmations, kind=kind))
    return load_workbook(io.BytesIO(outputs_to_xlsx(outputs)))


def header(sheet, row=1):
    return [cell.value for cell in sheet[row] if cell.value is not None]


def find_header_row(sheet, first):
    return next(r for r in range(1, sheet.max_row + 1) if sheet.cell(r, 1).value == first)


def test_three_sheets_in_order():
    assert workbook().sheetnames == ["Compliance Matrix", "DR 요약", "보완 시험 계획 초안"]


def test_compliance_matrix_has_every_requirement_and_reuse_for_carry_over():
    sheet = workbook()["Compliance Matrix"]
    start = find_header_row(sheet, "번호")
    columns = header(sheet, start)
    assert columns[:6] == ["번호", "요구 원문", "분류", "출처", "근거 시험", "판정"] and "재사용 인정" in columns
    rows = [[c.value for c in r] for r in sheet.iter_rows(min_row=start + 1) if r[0].value]
    assert [r[0] for r in rows] == ["R-001", "R-002", "R-003"]
    first = dict(zip(columns, rows[0]))
    assert (first["판정"], first["확정"], first["재사용 인정"], first["근거 시험"]) == ("충족", "확정", "인정", "DV-01")
    second = dict(zip(columns, rows[1]))
    assert second["이유"] == "기준값 미달" and "온도" in second["빠진 조건"] and second["재사용 인정"] == "미입력"


def test_same_project_matrix_has_no_reuse_column():
    sheet = workbook(kind="same_project")["Compliance Matrix"]
    assert "재사용 인정" not in header(sheet, find_header_row(sheet, "번호"))


def test_dr_summary_lists_only_gaps_with_counts():
    sheet = workbook()["DR 요약"]
    values = [c.value for row in sheet.iter_rows() for c in row if c.value is not None]
    assert "충족 1" in " ".join(str(v) for v in values) or ("충족" in values and 1 in values)
    start = find_header_row(sheet, "번호")
    codes = [sheet.cell(r, 1).value for r in range(start + 1, sheet.max_row + 1) if sheet.cell(r, 1).value]
    assert codes == ["R-002", "R-003"]
    columns = header(sheet, start)
    assert "위험" in columns and "보완 시험 후보" in columns


def test_plan_sheet_has_dvpr_like_rows_marked_draft():
    sheet = workbook()["보완 시험 계획 초안"]
    start = find_header_row(sheet, "시험 번호(초안)")
    columns = header(sheet, start)
    assert columns[:5] == ["시험 번호(초안)", "요구 번호", "요구 출처", "시험 항목", "시험 조건"] and "상태" in columns
    first = dict(zip(columns, [c.value for c in sheet[start + 1]]))
    assert (first["시험 번호(초안)"], first["요구 번호"], first["상태"]) == ("ST-001", "R-002", "초안")
    assert "온도" in first["시험 조건"] and "유지 시간" in first["시험 조건"]


def test_condition_text_uses_comparison_direction_of_the_key():
    from engine.adapters.output_labels import condition_text, time_text

    assert condition_text({"key": "applied_voltage", "min": None, "max": 1000, "unit": "VDC"}) == "인가 전압 1000 VDC"
    assert condition_text({"key": "leakage_current", "min": None, "max": 1, "unit": "mA"}) == "누설전류 1 mA 이하"
    assert condition_text({"key": "insulation_resistance", "min": 100, "max": None, "unit": "MOhm"}) == "절연저항 100 MΩ 이상"
    assert condition_text({"key": "circuits", "missing_items": ["HV-LV"]}) == "회로 쌍 HV-LV"
    assert time_text("2026-11-25T13:34:39.113857+00:00") == "2026-11-25 22:34"
    assert time_text(None) is None
