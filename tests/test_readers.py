"""문서 읽기(Spec FR-001·002·004~006, EC-1·10): Excel·Word·텍스트 PDF → 위치가 붙은 원문 조각.

위치 표기는 정현 정답셋과 같게 한다: Word·PDF는 절 번호(section), Excel은 시트·행, 셀에 "§3.1"이 있으면 그 절.
시험 파일은 시험 안에서 작게 만든다.
"""

import io

import docx
import openpyxl
import pypdf
import pytest

from engine.adapters.readers import FileDocumentReader
from engine.usecases.ports import DocumentInput

READER = FileDocumentReader()


def xlsx_bytes(rows_by_sheet):
    workbook = openpyxl.Workbook()
    workbook.remove(workbook.active)
    for title, rows in rows_by_sheet.items():
        sheet = workbook.create_sheet(title)
        for row in rows:
            sheet.append(row)
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def docx_bytes(paragraphs, table=None):
    document = docx.Document()
    for text in paragraphs:
        document.add_paragraph(text)
    if table:
        grid = document.add_table(rows=len(table), cols=len(table[0]))
        for r, row in enumerate(table):
            for c, value in enumerate(row):
                grid.cell(r, c).text = value
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def pdf_bytes(lines):
    body = "BT /F1 12 Tf 20 750 Td " + " ".join(f"({line}) Tj 0 -20 Td" for line in lines) + " ET"
    objects = [
        "<</Type/Catalog/Pages 2 0 R>>",
        "<</Type/Pages/Kids[3 0 R]/Count 1>>",
        "<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>",
        f"<</Length {len(body)}>>stream\n{body}\nendstream",
        "<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>",
    ]
    out, offsets = b"%PDF-1.4\n", []
    for number, obj in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{number} 0 obj\n{obj}\nendobj\n".encode("latin-1")
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    out += "".join(f"{o:010d} 00000 n \n" for o in offsets).encode()
    out += f"trailer<</Size {len(objects) + 1}/Root 1 0 R>>\nstartxref\n{xref}\n%%EOF".encode()
    return out


def read(filename, content, version=None):
    return READER.read(DocumentInput("DOC-1", filename, content, version))


# ---- Excel ----
def test_excel_rows_become_chunks_with_sheet_row_and_version():
    content = xlsx_bytes({"DVP&R": [["시험 번호", "시험항목", "시료수"], [None, None, None], ["DV-01", "저온보존시험", 3]]})
    result = read("dvpr.xlsx", content, version="v2")
    assert result.error_code is None
    assert [(c.location.sheet, c.location.row, c.text) for c in result.chunks] == [
        ("DVP&R", 1, "시험 번호 | 시험항목 | 시료수"),
        ("DVP&R", 3, "DV-01 | 저온보존시험 | 3"),
    ]
    assert {c.location.version for c in result.chunks} == {"v2"}


def test_excel_cell_with_section_mark_sets_section():
    content = xlsx_bytes({"요구 목록": [["REQ_A_ENV_010", "CTS-A-0001 Rev.B §3.1", "The relay shall ..."]]})
    [chunk] = read("req.xlsx", content).chunks
    assert chunk.location.section == "3.1"


# ---- Word ----
def test_word_numbered_paragraph_sets_section_and_following_lines_inherit():
    content = docx_bytes(["Customer C Requirement Specification", "4.1.1  [C-01]  The relay shall withstand -40 °C.",
                          "Note: measured after recovery.", "4.1.2  [C-02]  The relay shall withstand +85 °C."])
    chunks = read("spec.docx", content).chunks
    assert [(c.location.section, c.text[:6]) for c in chunks] == [
        (None, "Custom"), ("4.1.1", "4.1.1 "), ("4.1.1", "Note: "), ("4.1.2", "4.1.2 "),
    ]
    assert chunks[0].location.cell == "P1"
    assert {c.location.cell for c in chunks[1:]} == {None}  # 절 번호가 있으면 cell은 비운다(정현 채점의 위치 키와 같게)


def test_word_table_rows_keep_order_and_take_section_from_first_cell():
    content = docx_bytes(["3.2.1 Coil. The relay shall pick up at 9 V DC or less."],
                         table=[["Req.", "Title", "Method"], ["3.2.1", "Coil", "Test"]])
    chunks = read("srs.docx", content).chunks
    assert [(c.location.section, c.location.cell, c.text) for c in chunks[1:]] == [
        (None, "T1R1", "Req. | Title | Method"), ("3.2.1", None, "3.2.1 | Coil | Test"),
    ]


# ---- PDF ----
def test_text_pdf_lines_group_by_section_with_page():
    content = pdf_bytes(["3.1.1 The relay shall withstand 30 cycles.", "between -40 C and +85 C.", "3.1.2 Second requirement."])
    chunks = read("spec.pdf", content).chunks
    assert [(c.location.page, c.location.section) for c in chunks] == [(1, "3.1.1"), (1, "3.1.2")]
    assert "between -40 C" in chunks[0].text


def test_scanned_pdf_without_text_is_unreadable():
    writer = pypdf.PdfWriter()
    writer.add_blank_page(200, 200)
    buffer = io.BytesIO()
    writer.write(buffer)
    result = read("scan.pdf", buffer.getvalue())
    assert (result.error_code, result.chunks) == ("READ_UNREADABLE", ())
    assert result.cause and result.hint


# ---- 오류 ----
def test_unsupported_format_names_supported_ones():
    result = read("spec.hwp", b"hwp bytes")
    assert result.error_code == "READ_UNSUPPORTED"
    assert ".xlsx" in result.hint and ".docx" in result.hint and ".pdf" in result.hint


@pytest.mark.parametrize("filename", ["broken.xlsx", "broken.docx", "broken.pdf"])
def test_corrupt_file_is_reported(filename):
    result = read(filename, b"not really a document")
    assert result.error_code == "READ_CORRUPT"
    assert filename in result.cause


def test_same_file_gives_same_chunks():
    content = docx_bytes(["4.1.1 A.", "4.1.2 B."])
    assert read("a.docx", content) == read("a.docx", content)
