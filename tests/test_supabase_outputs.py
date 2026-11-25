"""결과물 스냅숏 읽기 어댑터(Spec-outputs FR-301·302·309). 가짜 HTTP."""

import pytest

from engine.adapters.supabase_outputs import SupabaseOutputSource
from engine.adapters.supabase_rest import SupabaseRest
from engine.usecases.case_outputs import NoAnalysisYet
from tests.supabase_fakes import SECRET, URL, Routes, headers_of, query_of

CASE = {"id": "case-1", "title": "EV 릴레이 C사", "kind": "carry_over"}
RUN = {"id": "run-1", "started_at": "2026-11-25T10:00:00+00:00"}
REQUIREMENTS = [
    {"id": "r1", "req_code": "R-001", "text_original": "a", "category": "electrical", "source_location": {"section": "4.1"},
     "excluded_at": None, "supersedes_id": None},
    {"id": "r2", "req_code": "R-002", "text_original": "b", "category": None, "source_location": None,
     "excluded_at": "2026-11-25T11:00:00+00:00", "supersedes_id": None},
    {"id": "r3", "req_code": "R-001a", "text_original": "a2", "category": "electrical", "source_location": {"section": "4.1"},
     "excluded_at": None, "supersedes_id": "r1"},
]
TESTS = [{"id": "t1", "test_code": "DV-01", "text_original": "row", "source_location": {"row": 8}}]
VERDICTS = [{"requirement_id": "r1", "verdict": "partial", "reasons": ["below_criteria"], "missing_conditions": [{"key": "current"}],
             "explanation": "설명", "risk": "위험", "supplementary_test": [{"key": "current"}],
             "evidence": {"used_test_item_ids": ["DV-01"], "notes": []}}]
MATCHES = [{"requirement_id": "r1", "test_item_id": "t1", "confidence": 0.9}]
CONFIRMATIONS = [{"requirement_id": "r1", "kind": "verdict_confirmed", "confirmed_verdict": "partial",
                  "confirmed_reasons": ["below_criteria"], "confirmed_missing_conditions": [], "reuse_acceptance": None,
                  "confirmed_by": "u1", "confirmed_at": "2026-11-25T12:00:00+00:00", "profiles": {"display_name": "김연구"}}]


def routes(run=(RUN,)):
    return Routes([
        ("GET", "/rest/v1/review_cases", [CASE]), ("GET", "/rest/v1/analysis_runs", list(run)),
        ("GET", "/rest/v1/requirements", REQUIREMENTS), ("GET", "/rest/v1/test_items", TESTS),
        ("GET", "/rest/v1/verdicts", VERDICTS), ("GET", "/rest/v1/matches", MATCHES),
        ("GET", "/rest/v1/confirmations", CONFIRMATIONS),
    ])


def test_snapshot_maps_rows_and_marks_excluded_and_superseded():
    fake = routes()
    snap = SupabaseOutputSource(SupabaseRest(URL, SECRET, fake)).snapshot("case-1")
    assert (snap.title, snap.kind, snap.run_started_at) == ("EV 릴레이 C사", "carry_over", RUN["started_at"])
    by_code = {r.code: r for r in snap.requirements}
    assert (by_code["R-001"].superseded, by_code["R-002"].excluded, by_code["R-001a"].superseded) == (True, True, False)
    assert snap.verdicts[0].used_tests == ("DV-01",) and snap.verdicts[0].missing == ({"key": "current"},)
    assert snap.confirmations[0].by == "김연구" and snap.matches[0].test_row == "t1"
    assert query_of(fake.sent("GET", "/analysis_runs")[0])["status"] == ["eq.succeeded"]
    assert all("authorization" not in headers_of(r) for r in fake.requests)


def test_no_successful_run_is_no_analysis_yet():
    with pytest.raises(NoAnalysisYet):
        SupabaseOutputSource(SupabaseRest(URL, SECRET, routes(run=()))).snapshot("case-1")


def test_confirmer_without_profile_name_falls_back_to_id():
    fake = routes()
    fake.routes[-1] = ("GET", "/rest/v1/confirmations", [CONFIRMATIONS[0] | {"profiles": {"display_name": ""}}])
    snap = SupabaseOutputSource(SupabaseRest(URL, SECRET, fake)).snapshot("case-1")
    assert snap.confirmations[0].by == "u1"
