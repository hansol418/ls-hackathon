"""분석 결과 저장의 경계(Spec-save-results). 업무 순서(save_analysis)가 아는 것은 이 인터페이스와 값뿐이다.

검토 건·문서·주인 확인과 결과 저장은 바깥(Supabase 어댑터)이 구현한다. 오류는 종류별로 나눠 API가 상태 코드로 바꾼다.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol

from engine.usecases.ports import MatchResult
from engine.usecases.records import RequirementRecord, TestItemRecord, VerdictRecord


class AuthRequired(Exception):
    """로그인 토큰이 없거나 만료·위조됨(FR-207)."""


class CaseNotFound(Exception):
    """검토 건이 없거나 요청자가 주인이 아님. 남의 검토 건이 있는지 알리지 않으려 둘을 구분하지 않는다(FR-207)."""


class AnalysisExists(Exception):
    """진행 중이거나 성공한 분석 실행이 이미 있음(FR-208). status에 그 상태."""

    def __init__(self, status: str) -> None:
        # 화면에 그대로 나가는 문장이라 상태 코드(running 등)는 넣지 않는다(리허설 11/26)
        done = status == "succeeded"
        super().__init__("이 검토 건은 이미 분석을 마쳤습니다" if done else "이 검토 건은 지금 분석하고 있습니다")
        self.status = status


class DocumentsInvalid(Exception):
    """요구 문서가 하나가 아니거나, 보관함에 파일이 없거나, 요구 문서를 읽지 못함."""


class StoreFailed(Exception):
    """저장소(DB·보관함) 호출 실패. where는 무엇을 하다 실패했는지."""

    def __init__(self, where: str, cause: str) -> None:
        super().__init__(f"{where}: {cause}")
        self.where, self.cause = where, cause


@dataclass(frozen=True)
class CaseDocument:
    row_id: str  # documents.id
    side: str  # requirement / test
    file_name: str
    storage_path: str | None
    document_number: str  # 출처 위치에 적는 문서 번호(파일 이름에서 판을 뗀 것, 정답셋 4절)
    version: str | None


@dataclass(frozen=True)
class CaseToAnalyze:
    case_id: str
    kind: str  # same_project / carry_over
    documents: tuple[CaseDocument, ...]


@dataclass(frozen=True)
class RunInfo:
    rule_version: str
    prompt_version: str
    model_name: str


@dataclass(frozen=True)
class SavedRows:
    """엔진 번호(R-001, DV-01) → 저장된 행 번호(uuid)."""

    requirements: Mapping[str, str]
    test_items: Mapping[str, str]


@dataclass(frozen=True)
class LiveInputs:
    """다시 분석에 쓰는 지금의 요구사항(제외·대체 빼고)·시험 항목과 그 행 번호(ERD 0009)."""

    requirements: tuple[RequirementRecord, ...]
    test_items: tuple[TestItemRecord, ...]
    rows: SavedRows


class CaseAccess(Protocol):
    def user_of(self, token: str | None) -> str: ...

    def case_for(self, case_id: str, user_id: str) -> CaseToAnalyze: ...

    def download(self, document: CaseDocument) -> bytes: ...

    def mark_parsed(self, document: CaseDocument, parsed: bool) -> None: ...


class ResultStore(Protocol):
    def start_run(self, case_id: str, info: RunInfo) -> str: ...

    def log_steps(self, run_id: str, steps: Sequence[dict]) -> None: ...

    def save_extraction(
        self, case: CaseToAnalyze, requirements: Sequence[RequirementRecord], test_items: Sequence[TestItemRecord]
    ) -> SavedRows: ...

    def save_judgement(
        self, run_id: str, verdicts: Sequence[VerdictRecord], matches: Mapping[str, MatchResult], rows: SavedRows
    ) -> Mapping[str, str]:
        """짝(AI가 짝이라고 본 것)과 판정을 저장하고 요구사항 번호 → 판정 행 번호를 돌려준다."""
        ...

    def save_explanations(self, verdicts: Sequence[VerdictRecord], verdict_rows: Mapping[str, str]) -> None: ...

    def finish_run(self, run_id: str, status: str, steps: Sequence[dict], ai: Mapping[str, object]) -> None: ...

    def discard_case_results(self, case_id: str) -> None: ...

    def has_succeeded_run(self, case_id: str) -> bool:
        """성공한 분석 실행이 있는가. 0009부터 DB는 진행 중 실행만 막으므로 첫 분석 거절은 코드가 한다."""
        ...

    def live_inputs(self, case_id: str) -> LiveInputs:
        """다시 분석 입력. 성공한 실행이 없으면 NoAnalysisYet."""
        ...

    def discard_run(self, run_id: str) -> None:
        """다시 분석이 실패하면 그 실행의 짝·판정만 지운다(요구사항·시험 항목·확정 이력은 그대로)."""
        ...
