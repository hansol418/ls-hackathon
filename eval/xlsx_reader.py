"""샘플 정답 엑셀 읽기(관대하게). 시트·열은 위치가 아니라 머리글 이름으로 찾는다.

대상 예: ev-relay-sample/v2/EV릴레이-샘플-정답.xlsx
  - '정답' 시트: 요구 ID, 판정, 이유, 빠진 조건, 짝 시험, 착각하기 쉬운 시험, 갭 번호, 의도한 갭, 한도 사례, 일괄 제외돼야 함, 메모
  - '요구 목록(고객 A)' 시트: 요구 ID, 원문 위치("CTS-A-0001 Rev.B §3.1")
"""

import json
import re

from eval import codes, normalize

GOLD_COLUMNS = {
    "requirement_id": ("요구 ID",),
    "verdict": ("판정",),
    "reasons": ("이유",),
    "missing_conditions": ("빠진 조건",),
    "match_ids": ("짝 시험",),
    "hard_negatives": ("착각하기 쉬운 시험", "hard_negatives"),
    "gap_id": ("갭 번호",),
    "intended_gap": ("의도한 갭",),
    "edge_case": ("한도 사례",),
    "bulk_should_exclude": ("일괄 제외",),
    "note": ("메모",),
}
_EMPTY_MARKS = {"", "-", "—", "(없음)", "없음", "none", "n/a"}


def _open_workbook(path):
    try:
        import openpyxl
    except ImportError as error:
        raise ImportError("엑셀을 읽으려면 openpyxl이 필요합니다: pip install openpyxl") from error
    return openpyxl.load_workbook(path, data_only=True, read_only=True)


def _find_sheet(workbook, prefix):
    for name in workbook.sheetnames:
        if name.strip().startswith(prefix):
            return workbook[name]
    raise KeyError(f"'{prefix}'로 시작하는 시트가 없습니다. 있는 시트: {workbook.sheetnames}")


def _header_columns(rows, wanted):
    """'요구 ID' 칸이 있는 행을 머리글로 보고 {필드: 열 번호}를 만든다. 정확히 같은 이름을 먼저 찾는다."""
    for row_index, row in enumerate(rows):
        headers = [str(cell).strip() if cell is not None else "" for cell in row]
        if "요구 ID" not in headers:
            continue
        columns = {}
        for field, names in wanted.items():
            exact = [i for i, header in enumerate(headers) if header in names]
            loose = [i for i, header in enumerate(headers) if any(header.startswith(name) for name in names)]
            if exact or loose:
                columns[field] = (exact or loose)[0]
        return row_index, columns
    raise ValueError("'요구 ID' 머리글 행을 찾지 못했습니다")


def _cell(row, columns, field):
    index = columns.get(field)
    if index is None or index >= len(row) or row[index] is None:
        return None
    text = str(row[index]).strip()
    return None if text.lower() in _EMPTY_MARKS else text


def split_ids(text):
    if not text:
        return []
    return [part for part in re.split(r"[,\s/·;]+", text) if part and part.lower() not in _EMPTY_MARKS]


def parse_loose_conditions(text):
    """'{key: cycles, min: 15, ...}'처럼 따옴표 없는 표기도 받아 조건 dict 목록으로 바꾼다."""
    if not text:
        return []
    conditions = []
    for block in re.findall(r"\{[^{}]*\}", text):
        try:
            conditions.append(json.loads(block))
            continue
        except json.JSONDecodeError:
            pass
        quoted = re.sub(r"([{,]\s*)([A-Za-z_]\w*)\s*:", r'\1"\2":', block)
        quoted = re.sub(r":\s*([A-Za-z_][\w.\-]*)\s*(?=[,}])", _quote_bare_value, quoted)
        try:
            conditions.append(json.loads(quoted))
        except json.JSONDecodeError as error:
            raise ValueError(f"빠진 조건 '{block}'을(를) 읽지 못했습니다: {error}") from error
    return conditions


def _quote_bare_value(match):
    value = match.group(1)
    return f": {value}" if value in ("true", "false", "null") else f': "{value}"'


def parse_location(text):
    """'CTS-A-0001 Rev.B §3.1' → {document_id, version, section}."""
    if not text:
        return None
    text = str(text).strip()
    if "§" in text:
        head, section = text.split("§", 1)
    else:
        head, _, section = text.rpartition(" ")
    tokens = head.split()
    if not tokens:
        return None
    return {"document_id": tokens[0], "version": " ".join(tokens[1:]) or None, "section": section.strip()}


def read_requirement_sources(workbook):
    """'요구 목록' 시트에서 {요구 ID: 원문 위치 source dict}."""
    rows = list(_find_sheet(workbook, "요구 목록").iter_rows(values_only=True))
    header_index, columns = _header_columns(rows, {"requirement_id": ("요구 ID",), "location": ("원문 위치",)})
    sources = {}
    for row in rows[header_index + 1:]:
        requirement_id = _cell(row, columns, "requirement_id")
        if requirement_id:
            sources[requirement_id] = parse_location(_cell(row, columns, "location"))
    return sources


def _gold_row_to_label(row, columns, sources):
    edge_text = _cell(row, columns, "edge_case")
    edge_codes = re.findall(r"\bS\d+\b", edge_text or "")
    requirement_id = _cell(row, columns, "requirement_id")
    return {
        "requirement_id": requirement_id,
        "source": sources.get(requirement_id),
        "verdict": _cell(row, columns, "verdict"),
        "reasons": _cell(row, columns, "reasons"),
        "missing_conditions": parse_loose_conditions(_cell(row, columns, "missing_conditions")),
        "match": {
            "test_item_ids": split_ids(_cell(row, columns, "match_ids")),
            "hard_negatives": split_ids(_cell(row, columns, "hard_negatives")),
        },
        "gold": {
            "gap_id": _cell(row, columns, "gap_id"),
            "intended_gap": _cell(row, columns, "intended_gap"),
            "edge_case": ",".join(edge_codes) or None,
            "bulk_should_exclude": _cell(row, columns, "bulk_should_exclude"),
            "note": _cell(row, columns, "note"),
        },
    }


def load_gold_xlsx(path, case_id="EV-SAMPLE"):
    """'정답' 시트를 normalize 된 정답 라벨 목록으로. 판정 칸이 판정 이름이 아닌 행(집계·주의 행)은 건너뛴다."""
    workbook = _open_workbook(path)
    try:
        sources = read_requirement_sources(workbook)
        rows = list(_find_sheet(workbook, "정답").iter_rows(values_only=True))
    finally:
        workbook.close()
    header_index, columns = _header_columns(rows, GOLD_COLUMNS)
    labels = []
    for row in rows[header_index + 1:]:
        if not _cell(row, columns, "requirement_id") or codes.verdict_from_text(_cell(row, columns, "verdict")) is None:
            continue
        labels.append(normalize.normalize_gold(_gold_row_to_label(row, columns, sources), case_id))
    return labels


def load_test_rows_xlsx(path, sheet_prefix="DVP&R (가)"):
    """DVP&R 시트의 시험 행을 {test_item_id, text_original, result} 목록으로(키워드 기준선 입력용).

    '요구사항 출처' 칸은 넣지 않는다. 요구 번호가 그대로 적힌 (가) 양식에서 답을 흘리지 않기 위해서다.
    """
    workbook = _open_workbook(path)
    try:
        rows = list(_find_sheet(workbook, sheet_prefix).iter_rows(values_only=True))
    finally:
        workbook.close()
    header_index = next(i for i, row in enumerate(rows) if row and str(row[0] or "").strip() == "시험 번호")
    headers = [str(cell or "").strip() for cell in rows[header_index]]
    text_fields = ("시험 구분", "시험항목", "시험규격", "시험조건", "판정기준", "시료수", "결과", "비고")
    items = []
    for row in rows[header_index + 1:]:
        values = dict(zip(headers, row))
        test_id = str(values.get("시험 번호") or "").strip()
        if not test_id or test_id.startswith("※"):
            continue
        text = " ".join(str(values[field]) for field in text_fields if values.get(field) not in (None, ""))
        verdict_mark = str(values.get("합·불") or "").strip()
        result = {"합": "pass", "불": "fail"}.get(verdict_mark, "not_recorded")
        items.append({"test_item_id": test_id, "text_original": text, "result": result})
    return items


def load_requirements_xlsx(path):
    """'요구 목록' 시트를 {requirement_id, text_original, source} 목록으로(키워드 기준선 입력용)."""
    workbook = _open_workbook(path)
    try:
        rows = list(_find_sheet(workbook, "요구 목록").iter_rows(values_only=True))
    finally:
        workbook.close()
    wanted = {"requirement_id": ("요구 ID",), "location": ("원문 위치",), "text": ("요구 문장",)}
    header_index, columns = _header_columns(rows, wanted)
    requirements = []
    for row in rows[header_index + 1:]:
        requirement_id = _cell(row, columns, "requirement_id")
        if requirement_id and not requirement_id.startswith("※"):
            requirements.append({
                "requirement_id": requirement_id,
                "text_original": _cell(row, columns, "text") or "",
                "source": parse_location(_cell(row, columns, "location")),
            })
    return requirements
