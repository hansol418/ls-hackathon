"""/api/py/analyze/extract 요청 모양. 파일은 JSON 안에 base64로 받는다(새 라이브러리 없이, 2026-11-25 결정).

api/ 폴더의 .py는 Vercel이 각각 함수로 배포하므로, 요청 모델은 엔진 어댑터에 둔다.
"""

import base64
import binascii
from typing import Literal

from pydantic import BaseModel, Field

from engine.usecases.analyze import AnalysisRequest
from engine.usecases.ports import DocumentInput


class BadDocumentInput(ValueError):
    def __init__(self, where: str, cause: str) -> None:
        super().__init__(f"{where}: {cause}")
        self.where, self.cause = where, cause


class DocumentIn(BaseModel):
    document_id: str
    filename: str
    content_base64: str
    version: str | None = None

    def to_domain(self, where: str) -> DocumentInput:
        try:
            content = base64.b64decode(self.content_base64, validate=True)
        except (binascii.Error, ValueError) as error:
            raise BadDocumentInput(where, f"{self.filename}: base64로 읽을 수 없음({error})") from error
        return DocumentInput(self.document_id, self.filename, content, self.version)


class ExtractRequest(BaseModel):
    case_kind: Literal["same_project", "carry_over"]
    requirement_document: DocumentIn
    test_documents: list[DocumentIn] = []

    def to_domain(self) -> AnalysisRequest:
        return AnalysisRequest(
            case_kind=self.case_kind,
            requirement_document=self.requirement_document.to_domain("body.requirement_document"),
            test_documents=tuple(d.to_domain(f"body.test_documents.{i}") for i, d in enumerate(self.test_documents)),
        )


class RequirementsExtractRequest(BaseModel):
    """요구 문서만 읽기(엔진 속도 2차 FR-110). 화면은 시험 문서 읽기와 동시에 보내 요구사항 목록을 먼저 띄운다."""

    case_kind: Literal["same_project", "carry_over"]
    requirement_document: DocumentIn

    def to_domain(self) -> DocumentInput:
        return self.requirement_document.to_domain("body.requirement_document")


class TestsExtractRequest(BaseModel):
    """시험 문서만 읽기(FR-111). 시험 문서가 하나도 없으면 읽을 것이 없으니 400으로 알린다."""

    case_kind: Literal["same_project", "carry_over"]
    test_documents: list[DocumentIn] = Field(min_length=1)

    def to_domain(self) -> tuple[DocumentInput, ...]:
        return tuple(d.to_domain(f"body.test_documents.{i}") for i, d in enumerate(self.test_documents))
