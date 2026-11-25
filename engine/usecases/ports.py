"""바깥이 구현할 인터페이스와 경계를 넘는 값. 실제 구현은 engine/adapters(파일 읽기, Claude)에 둔다."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from engine.domain.criteria import CriterionRange
from engine.domain.explanation_guard import Explanation
from engine.domain.models import Condition, Match, Requirement, TestItem, Verdict


class AiCallFailed(Exception):
    """AI 호출이 실패했거나 응답이 약속한 형식이 아니다. 메시지는 원인이다."""


class AiCredentialFailed(AiCallFailed):
    """키 문제(인증 실패·크레딧 소진·권한 없음·자격 증명 없음). 이때만 대체 AI 제공사로 넘어간다."""


@dataclass(frozen=True)
class SourceLocation:
    document_id: str
    page: int | None = None
    section: str | None = None
    sheet: str | None = None
    row: int | None = None
    cell: str | None = None
    version: str | None = None  # 문서 판(Rev.B 등). 문서 번호와 나눠 적는다(정답셋 4절)


@dataclass(frozen=True)
class DocumentInput:
    document_id: str
    filename: str
    content: bytes
    version: str | None = None


@dataclass(frozen=True)
class TextChunk:
    location: SourceLocation
    text: str


@dataclass(frozen=True)
class ReadResult:
    chunks: tuple[TextChunk, ...]
    error_code: str | None = None
    cause: str = ""
    hint: str = ""


@dataclass(frozen=True)
class ExtractedRequirement:
    source: SourceLocation
    text_original: str
    conditions: tuple[Condition, ...]
    category: str
    language: str


@dataclass(frozen=True)
class ExtractedTestItem:
    source: SourceLocation
    text_original: str
    conditions: tuple[Condition, ...]
    result: str
    label: str = ""  # 문서에 적힌 시험 번호(예: DV-01). 있으면 시험 항목 번호로 쓴다


@dataclass(frozen=True)
class MatchResult:
    """matches는 AI가 짝이라고 본 것, candidates는 채점용 상위 후보(최대 3개)."""

    matches: tuple[Match, ...]
    candidates: tuple[Match, ...]


class DocumentReader(Protocol):
    def read(self, document: DocumentInput) -> ReadResult: ...


class Extractor(Protocol):
    def extract_requirements(self, chunks: Sequence[TextChunk]) -> list[ExtractedRequirement]: ...

    def extract_test_items(self, chunks: Sequence[TextChunk]) -> list[ExtractedTestItem]: ...


class Matcher(Protocol):
    def match(self, requirements: Sequence[Requirement], test_items: Sequence[TestItem]) -> dict[str, MatchResult]: ...


class Explainer(Protocol):
    def explain(self, requirement: Requirement, verdict: Verdict, used_tests: Sequence[TestItem]) -> Explanation: ...


class TestItemCache(Protocol):
    """성적서에서 뽑은 시험 항목 저장소. 키 = 파일 내용 지문 + AI 설정(모델·지시문 버전)."""

    __test__ = False

    def get(self, key: str) -> list[ExtractedTestItem] | None: ...

    def put(self, key: str, items: Sequence[ExtractedTestItem]) -> None: ...


class ProviderLog(Protocol):
    """AI 제공사 사용 기록. 나눠 부른 한 단계 안에서 제공사가 섞였는지만 묻는다(엔진 속도 2차 FR-113)."""

    def mark(self) -> int: ...

    def mixed_since(self, mark: int) -> bool: ...


@dataclass(frozen=True)
class EnginePorts:
    reader: DocumentReader
    extractor: Extractor
    matcher: Matcher
    explainer: Explainer
    test_cache: TestItemCache | None = None
    cache_tag: str = ""  # AI 제공사·모델·지시문 버전. 바뀌면 저장된 결과를 쓰지 않는다
    providers: ProviderLog | None = None
    criteria: tuple[CriterionRange, ...] = ()  # 판정 기준표(최신 판). 규격 코드만 적은 요구를 풀 때 쓴다(S9)
