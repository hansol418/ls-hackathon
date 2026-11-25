"""분석 결과 저장 어댑터(Spec-save-results FR-202~206·209·211, ERD 4절 행 모양). 가짜 HTTP."""

import pytest

from engine.adapters.supabase_rest import SupabaseRest
from engine.adapters.supabase_results import SupabaseResultStore
from engine.domain.explanation_guard import Explanation
from engine.domain.models import Condition, Match, Requirement, TestItem, Verdict
from engine.usecases.case_ports import AnalysisExists, CaseDocument, CaseToAnalyze, RunInfo, SavedRows, StoreFailed
from engine.usecases.ports import MatchResult, SourceLocation
from engine.usecases.records import RequirementRecord, TestItemRecord, VerdictRecord
from tests.supabase_fakes import SECRET, URL, Routes, body_of, headers_of, query_of

CASE = CaseToAnalyze("case-1", "same_project", (
    CaseDocument("d-req", "requirement", "HVR-C-2026 Rev.A.docx", "p/req", "HVR-C-2026", "Rev.A"),
    CaseDocument("d-test", "test", "DVPR-B.xlsx", "p/test", "DVPR-B", None),
))
REQ = RequirementRecord(Requirement("R-001", (Condition("cycles", min=30),), "ai", "30 cycles shall pass."),
                        SourceLocation("HVR-C-2026", section="4.1", version="Rev.A"), "durability_env", "en")
TEST = TestItemRecord(TestItem("DV-01", (Condition("cycles", min=15),), "pass", "DV-01 | 15사이클 | 합"),
                      SourceLocation("DVPR-B", sheet="DVP&R", row=8))
VERDICT = VerdictRecord(Verdict("R-001", "partial", ("condition_subset",), used_test_ids=("DV-01",), notes=("메모",)),
                        ("confidence_below_threshold",), (Match("DV-01", 0.7),), None)


def store(routes: Routes) -> SupabaseResultStore:
    return SupabaseResultStore(SupabaseRest(URL, SECRET, routes), now=lambda: "2026-11-25T12:00:00+00:00")


def test_start_run_creates_a_running_run_and_returns_its_id():
    routes = Routes([("POST", "/rest/v1/analysis_runs", [{"id": "run-1"}])])
    assert store(routes).start_run("case-1", RunInfo("rule-1", "0.5.0", "claude:x@low")) == "run-1"
    sent = body_of(routes.requests[0])
    assert sent == {"case_id": "case-1", "status": "running", "rule_version": "rule-1", "prompt_version": "0.5.0",
                    "model_name": "claude:x@low", "step_log": []}
    assert "return=representation" in headers_of(routes.requests[0])["prefer"]


def test_start_run_conflict_reports_the_existing_status():
    routes = Routes([("POST", "/rest/v1/analysis_runs", 409), ("GET", "/rest/v1/analysis_runs", [{"status": "running"}])])
    with pytest.raises(AnalysisExists) as raised:
        store(routes).start_run("case-1", RunInfo("r", "p", "m"))
    assert raised.value.status == "running"


def test_extraction_rows_follow_the_erd():
    routes = Routes([("POST", "/rest/v1/requirements", [{"id": "row-r1", "req_code": "R-001"}]),
                     ("POST", "/rest/v1/test_items", [{"id": "row-t1", "test_code": "DV-01"}])])
    rows = store(routes).save_extraction(CASE, [REQ], [TEST])
    assert rows == SavedRows({"R-001": "row-r1"}, {"DV-01": "row-t1"})
    requirement = body_of(routes.sent("POST", "/requirements")[0])[0]
    assert requirement["origin"] == "ai" and requirement["document_id"] == "d-req" and requirement["case_id"] == "case-1"
    assert requirement["req_code"] == "R-001" and requirement["category"] == "durability_env"
    assert requirement["source_location"] == {"document_id": "HVR-C-2026", "section": "4.1", "version": "Rev.A"}
    assert requirement["conditions"][0]["key"] == "cycles"
    test_item = body_of(routes.sent("POST", "/test_items")[0])[0]
    assert test_item["document_id"] == "d-test" and test_item["test_code"] == "DV-01" and test_item["result"] == "pass"


def test_no_test_items_skips_the_test_item_insert():
    routes = Routes([("POST", "/rest/v1/requirements", [{"id": "row-r1", "req_code": "R-001"}])])
    assert store(routes).save_extraction(CASE, [REQ], []).test_items == {}


def test_judgement_saves_matches_and_verdicts_with_evidence():
    routes = Routes([("POST", "/rest/v1/matches", None),
                     ("POST", "/rest/v1/verdicts", [{"id": "v-1", "requirement_id": "row-r1"}])])
    matches = {"R-001": MatchResult((Match("DV-01", 0.7),), (Match("DV-01", 0.7),))}
    verdict_rows = store(routes).save_judgement("run-1", [VERDICT], matches, SavedRows({"R-001": "row-r1"}, {"DV-01": "row-t1"}))
    assert verdict_rows == {"R-001": "v-1"}
    assert body_of(routes.sent("POST", "/matches")[0]) == [
        {"run_id": "run-1", "requirement_id": "row-r1", "test_item_id": "row-t1", "confidence": 0.7}]
    verdict = body_of(routes.sent("POST", "/verdicts")[0])[0]
    assert verdict["verdict"] == "partial" and verdict["reasons"] == ["condition_subset"]
    assert verdict["evidence"] == {"used_test_item_ids": ["DV-01"], "notes": ["메모"]}
    assert verdict["bulk_exclude_reasons"] == ["confidence_below_threshold"]


def test_explanations_patch_only_explained_verdicts():
    routes = Routes([("PATCH", "/rest/v1/verdicts", None)])
    explained = VerdictRecord(VERDICT.verdict, (), (), Explanation("15회만 시험", "수명 부족", (Condition("cycles", min=30),)))
    store(routes).save_explanations([explained, VERDICT],
                                    {"R-001": "v-1"})
    assert len(routes.requests) == 1
    sent = body_of(routes.requests[0])
    assert sent["explanation"] == "15회만 시험" and sent["risk"] == "수명 부족"
    assert sent["supplementary_test"][0]["key"] == "cycles"
    assert query_of(routes.requests[0])["id"] == ["eq.v-1"]


def test_finish_run_records_status_steps_time_and_ai():
    routes = Routes([("PATCH", "/rest/v1/analysis_runs", None)])
    store(routes).finish_run("run-1", "failed", [{"step": "match", "status": "failed"}],
                             {"providers_used": ["claude:x", "gemini:y"], "switch_reason": "401"})
    sent = body_of(routes.requests[0])
    assert sent == {"status": "failed", "step_log": [{"step": "match", "status": "failed"}],
                    "finished_at": "2026-11-25T12:00:00+00:00", "ai_provider": "claude:x,gemini:y", "ai_switch_reason": "401"}


def test_discard_removes_ai_requirements_and_test_items_of_the_case():
    routes = Routes([("DELETE", "/rest/v1/requirements", None), ("DELETE", "/rest/v1/test_items", None)])
    store(routes).discard_case_results("case-1")
    requirement_delete = query_of(routes.sent("DELETE", "/requirements")[0])
    assert requirement_delete["case_id"] == ["eq.case-1"] and requirement_delete["origin"] == ["eq.ai"]
    assert query_of(routes.sent("DELETE", "/test_items")[0])["case_id"] == ["eq.case-1"]


def test_server_error_is_store_failed_and_secret_stays_in_apikey_only():
    routes = Routes([("POST", "/rest/v1/requirements", 500)])
    with pytest.raises(StoreFailed) as raised:
        store(routes).save_extraction(CASE, [REQ], [])
    assert "requirements" in raised.value.where and SECRET not in str(raised.value)
    headers = headers_of(routes.requests[0])
    assert headers["apikey"] == SECRET and "authorization" not in headers
