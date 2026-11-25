"""개발용 검토 건 폴더 → 분석 요청. 기본은 실제 문서 파일(Word·Excel·PDF)을 읽고, --from-text면 원문 문장 JSON을 쓴다.

문서 번호와 판은 case.json의 문서 이름에서 나눈다("HVR-C-2026 Rev.A.docx" → HVR-C-2026, Rev.A). 정현 정답셋의
원문 위치 표기(document_id, version)와 같게 하려는 것이다.
"""

import json
import re
from pathlib import Path

from engine.adapters.readers import SUPPORTED, FileDocumentReader
from engine.usecases.analyze import AnalysisRequest
from engine.usecases.ports import DocumentInput, DocumentReader, ReadResult, SourceLocation, TextChunk

_VERSIONED = re.compile(r"^(?P<id>.+?)\s+(?P<version>(?:Rev\.?|Issue|Ver\.?|v)\s*\S+)$", re.IGNORECASE)


class CaseInputMissing(FileNotFoundError):
    """검토 건 폴더에 case.json이 가리키는 문서 파일이 없다."""


def split_document_name(name: str) -> tuple[str, str | None]:
    stem = name[: -len(Path(name).suffix)] if Path(name).suffix.lower() in SUPPORTED else name
    match = _VERSIONED.match(stem.strip())
    return (match.group("id"), match.group("version")) if match else (stem.strip(), None)


def file_inputs(case_dir: Path, case: dict) -> tuple[AnalysisRequest, DocumentReader]:
    request = AnalysisRequest(
        case_kind=case["case_type"],
        requirement_document=_document(case_dir, case["requirement_docs"][0]),
        test_documents=tuple(_document(case_dir, name) for name in case["test_docs"]),
    )
    return request, FileDocumentReader()


def _document(case_dir: Path, name: str) -> DocumentInput:
    path = case_dir / name
    if not path.is_file():
        raise CaseInputMissing(
            f"{case_dir.name}: case.json의 문서 '{name}' 파일이 폴더에 없음. "
            "요구·시험이 한 엑셀에 같이 있는 검토 건은 아직 파일로 돌릴 수 없습니다(문서를 나눠 주세요)."
        )
    document_id, version = split_document_name(name)
    return DocumentInput(document_id, path.name, path.read_bytes(), version)


class PreparedReader:
    """문서 ID → 미리 만든 조각. 문서 파일이 없는 시험 데이터(tests/fixtures)용."""

    def __init__(self, chunks_by_document: dict[str, tuple[TextChunk, ...]]) -> None:
        self.chunks_by_document = chunks_by_document

    def read(self, document: DocumentInput) -> ReadResult:
        return ReadResult(self.chunks_by_document.get(document.document_id, ()))


def text_inputs(case_dir: Path, case: dict) -> tuple[AnalysisRequest, DocumentReader]:
    rows = [*_read_list(case_dir / "requirements.json"), *_read_list(case_dir / "test_items.json")]
    grouped: dict[str, list[TextChunk]] = {}
    for row in rows:
        location = SourceLocation(**row["source"])
        grouped.setdefault(location.document_id, []).append(TextChunk(location, row["text_original"]))

    def document(doc_id: str, kind: str) -> DocumentInput:
        # 내용 칸에 조각 원문을 넣어, 성적서 저장소의 열쇠(내용 지문)가 문서마다 달라지게 한다.
        content = "\n".join(chunk.text for chunk in grouped.get(doc_id, [])).encode("utf-8")
        return DocumentInput(doc_id, kind, content)

    request = AnalysisRequest(
        case_kind=case["case_type"],
        requirement_document=document(case["requirement_docs"][0], "requirements"),
        test_documents=tuple(document(doc, "tests") for doc in case["test_docs"]),
    )
    return request, PreparedReader({doc: tuple(chunks) for doc, chunks in grouped.items()})


def _read_list(path: Path) -> list[dict]:
    content = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(content, list):
        raise CaseInputMissing(f"{path}: --from-text는 원문 문장 목록 JSON(tests/fixtures 모양)에만 씁니다")
    return content
