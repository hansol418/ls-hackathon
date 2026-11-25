"""Word·텍스트 PDF 읽기. 절 번호("4.1.1")로 시작하는 줄이 새 조각을 열고, 번호 없는 뒤 줄은 앞 절에 붙는다.

위치에 절 번호가 있으면 cell(문단·표 번호)은 비운다. 정현 채점은 절과 cell을 함께 비교하므로(cell = 한 절 안의
몇 번째 요구), 문단 번호를 넣으면 정답의 "4.1.1"과 이어지지 않는다(2026-11-25 실제 실행에서 확인).
"""

import io
import re

import docx
import pypdf
from docx.table import Table

from engine.usecases.ports import DocumentInput, SourceLocation, TextChunk

_SECTION = re.compile(r"^\s*(\d+(?:\.\d+)+)\b")


def section_of(text: str) -> str | None:
    match = _SECTION.match(text)
    return match.group(1) if match else None


def read_word(document: DocumentInput) -> list[TextChunk]:
    word = docx.Document(io.BytesIO(document.content))
    chunks: list[TextChunk] = []
    current, paragraph_no, table_no = None, 0, 0
    for block in word.iter_inner_content():
        if isinstance(block, Table):
            table_no += 1
            chunks.extend(_table_chunks(document, block, table_no))
            continue
        paragraph_no += 1
        text = block.text.strip()
        if not text:
            continue
        current = section_of(text) or current
        cell = None if current else f"P{paragraph_no}"
        location = SourceLocation(document.document_id, section=current, cell=cell, version=document.version)
        chunks.append(TextChunk(location, text))
    return chunks


def _table_chunks(document: DocumentInput, table: Table, table_no: int) -> list[TextChunk]:
    chunks = []
    for row_no, row in enumerate(table.rows, start=1):
        cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
        if not cells:
            continue
        section = section_of(cells[0])
        cell = None if section else f"T{table_no}R{row_no}"
        location = SourceLocation(document.document_id, section=section, cell=cell, version=document.version)
        chunks.append(TextChunk(location, " | ".join(cells)))
    return chunks


def read_pdf(document: DocumentInput) -> list[TextChunk]:
    try:
        reader = pypdf.PdfReader(io.BytesIO(document.content))
        pages = [page.extract_text() or "" for page in reader.pages]
    except pypdf.errors.PdfReadError as error:
        raise ValueError(str(error)) from error
    chunks: list[TextChunk] = []
    for page_no, page_text in enumerate(pages, start=1):
        chunks.extend(_page_chunks(document, page_no, page_text))
    return chunks


def _page_chunks(document: DocumentInput, page_no: int, page_text: str) -> list[TextChunk]:
    groups: list[tuple[str | None, list[str]]] = []
    for line in (line.strip() for line in page_text.splitlines()):
        if not line:
            continue
        section = section_of(line)
        if section or not groups:
            groups.append((section, [line]))
        else:
            groups[-1][1].append(line)
    return [
        TextChunk(SourceLocation(document.document_id, page=page_no, section=section, version=document.version), " ".join(lines))
        for section, lines in groups
    ]
