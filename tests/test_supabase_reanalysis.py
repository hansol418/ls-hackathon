"""다시 분석 저장소 쪽(ERD 0009): 성공 실행 확인, 지금 입력 읽기(제외·대체 빼기), 실패한 실행만 지우기. 가짜 HTTP."""

import pytest

from engine.adapters.supabase_rest import SupabaseRest
from engine.adapters.supabase_results import SupabaseResultStore
from engine.usecases.case_outputs import NoAnalysisYet
from tests.supabase_fakes import SECRET, URL, Routes, query_of

TEMP = {"key": "temperature", "min": -40, "max": 85, "unit": "degC", "items": [], "value": None}
REQUIREMENTS = [
    {"id": "q1", "req_code": "R-001", "origin": "ai", "category": "environmental", "text_original": "Operate -40..85 °C",
     "source_location": {"document_id": "HVR-C", "section": "4.1"}, "conditions": [TEMP], "excluded_at": None, "supersedes_id": None},
    {"id": "q2", "req_code": "R-002", "origin": "ai", "category": "electrical", "text_original": "원본", "source_location": {"document_id": "HVR-C"},
     "conditions": [], "excluded_at": None, "supersedes_id": None},
    {"id": "q3", "req_code": "R-003", "origin": "ai", "category": "", "text_original": "제외됨", "source_location": {"document_id": "HVR-C"},
     "conditions": [], "excluded_at": "2026-11-26T00:00:00+00:00", "supersedes_id": None},
    {"id": "q17", "req_code": "R-017", "origin": "manual", "category": None, "text_original": "R-002 수정본", "source_location": None,
     "conditions": None, "excluded_at": None, "supersedes_id": "q2"},
]
TESTS = [{"id": "t1", "test_code": "T-01", "text_original": "온도", "result": "pass", "source_location": {"document_id": "DVPR", "row": 8},
          "conditions": [TEMP]}]


def store(routes):
    return SupabaseResultStore(SupabaseRest(URL, SECRET, routes), now=lambda: "2026-11-26T00:00:00+00:00")


def test_live_inputs_skip_excluded_and_superseded_and_keep_manual():
    routes = Routes([("GET", "/rest/v1/analysis_runs", [{"id": "run-1"}]), ("GET", "/rest/v1/requirements", REQUIREMENTS),
                     ("GET", "/rest/v1/test_items", TESTS)])
    live = store(routes).live_inputs("case-1")
    assert [r.requirement.requirement_id for r in live.requirements] == ["R-001", "R-017"]
    first, manual = live.requirements
    assert first.requirement.conditions[0].key == "temperature" and first.source.section == "4.1"
    assert manual.requirement.origin == "manual" and manual.requirement.conditions == () and manual.requirement.text_original == "R-002 수정본"
    assert live.test_items[0].test_item.test_item_id == "T-01" and live.test_items[0].source.row == 8
    assert live.rows.requirements == {"R-001": "q1", "R-017": "q17"} and live.rows.test_items == {"T-01": "t1"}
    assert query_of(routes.sent("GET", "/analysis_runs")[0])["status"] == ["eq.succeeded"]


def test_live_inputs_need_a_succeeded_run():
    routes = Routes([("GET", "/rest/v1/analysis_runs", [])])
    with pytest.raises(NoAnalysisYet):
        store(routes).live_inputs("case-1")


def test_has_succeeded_run():
    assert store(Routes([("GET", "/rest/v1/analysis_runs", [{"id": "run-1"}])])).has_succeeded_run("case-1") is True
    assert store(Routes([("GET", "/rest/v1/analysis_runs", [])])).has_succeeded_run("case-1") is False


def test_discard_run_deletes_only_that_runs_matches_and_verdicts():
    routes = Routes([("DELETE", "/rest/v1/matches", None), ("DELETE", "/rest/v1/verdicts", None)])
    store(routes).discard_run("run-9")
    assert [query_of(r)["run_id"] for r in routes.requests] == [["eq.run-9"], ["eq.run-9"]]
    assert not routes.sent("DELETE", "/requirements")
