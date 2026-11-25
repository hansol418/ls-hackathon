"""결과물 → Excel 파일 하나(시트 셋: Compliance Matrix, DR 요약, 보완 시험 계획 초안). Spec-outputs FR-306.

시트마다 맨 위에 검토 건 이름과 "현재 판정 기준"을 적어, 회의·제출 때 어느 시점의 판정인지 알 수 있게 한다.
"""

import io

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from engine.adapters.output_labels import CATEGORY, REASON, REUSE, VERDICT, condition_text, source_text, time_text
from engine.usecases.outputs import CaseOutputs, MatrixRow

_HEADER_FILL = PatternFill("solid", fgColor="E8E8E8")
_NOTE = "현재 판정 = 확정 값이 있으면 확정 값, 없으면 가장 최근 분석의 AI 판정"
_PLAN_COLUMNS = ["시험 번호(초안)", "요구 번호", "요구 출처", "시험 항목", "시험 조건", "담당", "계획 시작", "계획 완료", "상태"]


def outputs_to_xlsx(outputs: CaseOutputs) -> bytes:
    book = Workbook()
    _matrix_sheet(book.active, outputs)
    _dr_sheet(book.create_sheet("DR 요약"), outputs)
    _plan_sheet(book.create_sheet("보완 시험 계획 초안"), outputs)
    buffer = io.BytesIO()
    book.save(buffer)
    return buffer.getvalue()


def _matrix_sheet(sheet, outputs: CaseOutputs) -> None:
    sheet.title = "Compliance Matrix"
    columns = ["번호", "요구 원문", "분류", "출처", "근거 시험", "판정", "이유", "빠진 조건"]
    if outputs.kind == "carry_over":
        columns.append("재사용 인정")
    columns += ["확정", "확정자", "확정 시각(KST)"]
    rows = []
    for row in outputs.matrix:
        values = [row.code, row.text, CATEGORY.get(row.category or "", row.category), source_text(row.source),
                  ", ".join(row.tests), VERDICT.get(row.verdict, row.verdict), _reasons(row), _conditions(row.missing)]
        if outputs.kind == "carry_over":
            values.append(REUSE.get(row.reuse or "", row.reuse))
        values += ["확정" if row.confirmed else "확정 전", row.confirmed_by, time_text(row.confirmed_at)]
        rows.append(values)
    _table(sheet, outputs, columns, rows, start=3)


def _dr_sheet(sheet, outputs: CaseOutputs) -> None:
    counts = " · ".join(f"{VERDICT[v]} {n}" for v, n in outputs.counts.items())
    sheet.cell(3, 1, "판정별 건수")
    sheet.cell(3, 2, counts)
    if outputs.kind == "carry_over":
        sheet.cell(4, 1, "재사용 인정 미입력")
        sheet.cell(4, 2, outputs.unrecorded_reuse)
    columns = ["번호", "요구 원문", "판정", "이유", "빠진 조건", "위험", "보완 시험 후보"]
    rows = [[row.code, row.text, VERDICT.get(row.verdict, row.verdict), _reasons(row), _conditions(row.missing),
             row.risk, _conditions(row.supplementary)] for row in outputs.dr_items]
    if not rows:
        rows = [["검증 갭 없음"] + [None] * (len(columns) - 1)]
    _table(sheet, outputs, columns, rows, start=6)


def _plan_sheet(sheet, outputs: CaseOutputs) -> None:
    rows = [[row.draft_id, row.requirement_code, source_text(row.source), row.requirement_text,
             _conditions(row.conditions) or "요구 전체(누락)", None, None, None, row.status] for row in outputs.plan]
    if not rows:
        rows = [["검증 갭 없음"] + [None] * (len(_PLAN_COLUMNS) - 1)]
    _table(sheet, outputs, _PLAN_COLUMNS, rows, start=3)


def _table(sheet, outputs: CaseOutputs, columns: list[str], rows: list[list], start: int) -> None:
    sheet.cell(1, 1, f"{outputs.title} ({'기존 결과 재사용' if outputs.kind == 'carry_over' else '같은 프로젝트'})").font = Font(bold=True)
    sheet.cell(2, 1, _NOTE)
    for index, name in enumerate(columns, start=1):
        cell = sheet.cell(start, index, name)
        cell.font, cell.fill = Font(bold=True), _HEADER_FILL
    for offset, values in enumerate(rows, start=1):
        for index, value in enumerate(values, start=1):
            sheet.cell(start + offset, index, value).alignment = Alignment(wrap_text=True, vertical="top")
    for index, name in enumerate(columns, start=1):
        sheet.column_dimensions[get_column_letter(index)].width = 48 if name in ("요구 원문", "시험 항목") else 18
    sheet.freeze_panes = sheet.cell(start + 1, 1)


def _reasons(row: MatrixRow) -> str:
    return ", ".join(REASON.get(r, r) for r in row.reasons)


def _conditions(conditions) -> str:
    return "\n".join(condition_text(c) for c in conditions)
