"""문서 읽기 어댑터(Spec FR-001·004~006): 파일 → 위치가 붙은 원문 조각. 파일 형식 판별과 오류 안내를 맡는다.

위치 표기는 정현 정답셋과 같다(Excel은 시트·행, Word·PDF는 절 번호). 이 파일은 Excel을, Word·PDF는
readers_text.py가 읽는다.
"""

import io
import re
import zipfile

import openpyxl

from engine.adapters.readers_text import read_pdf, read_word
from engine.usecases.ports import DocumentInput, ReadResult, SourceLocation, TextChunk

SUPPORTED = (".xlsx", ".docx", ".pdf")
_SECTION_MARK = re.compile(r"§\s*(\d+(?:\.\d+)*)")


class FileDocumentReader:
    def read(self, document: DocumentInput) -> ReadResult:
        suffix = "." + document.filename.rsplit(".", 1)[-1].lower() if "." in document.filename else ""
        readers = {".xlsx": _read_excel, ".docx": read_word, ".pdf": read_pdf}
        if suffix not in readers:
            return ReadResult(
                (), "READ_UNSUPPORTED", f"{document.filename}: 지원하지 않는 형식({suffix or '확장자 없음'})",
                f"지원 형식: {', '.join(SUPPORTED)}. 한글(.hwp)·이미지는 Word나 텍스트 PDF로 바꿔 올려 주세요.",
            )
        try:
            chunks = readers[suffix](document)
        except (zipfile.BadZipFile, KeyError, ValueError, OSError) as error:
            return ReadResult(
                (), "READ_CORRUPT", f"{document.filename}: 파일을 열 수 없음({type(error).__name__})",
                "파일이 손상됐거나 암호가 걸려 있을 수 있습니다. 원본 프로그램에서 다시 저장해 올려 주세요.",
            )
        if not chunks:
            return ReadResult(
                (), "READ_UNREADABLE", f"{document.filename}: 글자를 뽑을 수 없음(스캔 이미지일 수 있음)",
                "글자를 선택할 수 있는 PDF나 Word로 올려 주세요. 스캔 문서의 글자 인식(OCR)은 아직 지원하지 않습니다.",
            )
        return ReadResult(tuple(chunks))


def _read_excel(document: DocumentInput) -> list[TextChunk]:
    workbook = openpyxl.load_workbook(io.BytesIO(document.content), read_only=True, data_only=True)
    chunks = []
    for sheet in workbook.worksheets:
        for row_number, row in enumerate(sheet.iter_rows(values_only=True), start=1):
            cells = [_cell_text(value) for value in row if _cell_text(value)]
            if not cells:
                continue
            text = " | ".join(cells)
            mark = _SECTION_MARK.search(text)
            location = SourceLocation(
                document.document_id, section=mark.group(1) if mark else None,
                sheet=sheet.title, row=row_number, version=document.version,
            )
            chunks.append(TextChunk(location, text))
    workbook.close()
    return chunks


def _cell_text(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value).strip()
