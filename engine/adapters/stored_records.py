"""저장된 요구사항·시험 항목 행(Supabase) → 엔진 기록. 다시 분석(ERD 0009)이 문서를 다시 읽지 않고 이 기록을 입력으로 쓴다."""

from engine.adapters.contract_json import condition_from_json
from engine.domain.models import Requirement, TestItem
from engine.usecases.case_ports import LiveInputs, SavedRows
from engine.usecases.ports import SourceLocation
from engine.usecases.records import RequirementRecord, TestItemRecord

_MANUAL_SOURCE = SourceLocation("연구원 추가")  # 연구원이 화면에서 넣은 요구는 출처 문서가 없다


def _source(raw: dict | None) -> SourceLocation:
    return SourceLocation(**raw) if raw else _MANUAL_SOURCE


def _conditions(raw: list | None) -> tuple:
    return tuple(condition_from_json(c) for c in raw or [])


def live_inputs(requirement_rows: list[dict], test_rows: list[dict]) -> LiveInputs:
    """제외 표시된 것과 수정본으로 대체된 원본은 빼고, 연구원이 넣은 요구(조건 없음)는 넣는다."""
    superseded = {row["supersedes_id"] for row in requirement_rows if row.get("supersedes_id")}
    live = [row for row in requirement_rows if not row.get("excluded_at") and row["id"] not in superseded]
    requirements = tuple(
        RequirementRecord(Requirement(row["req_code"], _conditions(row.get("conditions")), row["origin"], row["text_original"]),
                          _source(row.get("source_location")), row.get("category") or "", "")
        for row in live
    )
    tests = tuple(
        TestItemRecord(TestItem(row["test_code"], _conditions(row.get("conditions")), row["result"], row["text_original"]),
                       _source(row.get("source_location")))
        for row in test_rows
    )
    rows = SavedRows({row["req_code"]: row["id"] for row in live}, {row["test_code"]: row["id"] for row in test_rows})
    return LiveInputs(requirements, tests, rows)
