"""분석 요청·결과 값과 AI 실패를 단계 오류로 바꾸는 도우미. analyze·extraction·explaining이 함께 쓴다."""

from dataclasses import dataclass

from engine.domain.explanation_guard import Explanation
from engine.domain.models import Match, Requirement, TestItem, Verdict
from engine.usecases.ports import AiCallFailed, DocumentInput, SourceLocation

CASE_KINDS = ("same_project", "carry_over")
RETRY_HINT = "잠시 뒤 '다시 분석'을 눌러 주세요. 계속 실패하면 문서를 나눠 올려 주세요."


class AnalysisFailed(Exception):
    def __init__(self, stage: str, cause: str, hint: str) -> None:
        super().__init__(f"[{stage}] {cause} — {hint}")
        self.stage, self.cause, self.hint = stage, cause, hint


@dataclass(frozen=True)
class AnalysisRequest:
    case_kind: str
    requirement_document: DocumentInput
    test_documents: tuple[DocumentInput, ...]


@dataclass(frozen=True)
class DocumentError:
    document_id: str
    filename: str
    error_code: str
    cause: str
    hint: str


@dataclass(frozen=True)
class RequirementRecord:
    requirement: Requirement
    source: SourceLocation
    category: str
    language: str


@dataclass(frozen=True)
class TestItemRecord:
    __test__ = False  # pytest가 이름 때문에 시험 클래스로 착각하지 않게 한다

    test_item: TestItem
    source: SourceLocation


@dataclass(frozen=True)
class VerdictRecord:
    verdict: Verdict
    bulk_exclude_reasons: tuple[str, ...]
    candidates: tuple[Match, ...]
    explanation: Explanation | None
    explanation_note: str | None = None  # 설명이 없을 때 그 이유(AI 실패, 걸러짐)


@dataclass(frozen=True)
class AnalysisResult:
    case_kind: str
    requirements: tuple[RequirementRecord, ...]
    test_items: tuple[TestItemRecord, ...]
    verdicts: tuple[VerdictRecord, ...]
    document_errors: tuple[DocumentError, ...]


def call_ai(stage: str, call):
    try:
        return call()
    except AiCallFailed as error:
        raise AnalysisFailed(stage, str(error), RETRY_HINT) from error
