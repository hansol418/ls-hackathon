"""챗봇 맥락 읽기·기록 어댑터(Spec-chatbot FR-403·408·409·411). 가짜 HTTP."""

from engine.adapters.supabase_chat import SupabaseChatContextSource, SupabaseChatLog
from engine.adapters.supabase_rest import SupabaseRest
from engine.usecases.case_outputs import NoAnalysisYet
from engine.usecases.chat import ChatAnswer
from tests.supabase_fakes import SECRET, URL, Routes, body_of, query_of
from tests.test_outputs import requirement, snapshot, verdict

CRITERIA = [{"part_family": "ev_relay", "standard": "ISO 16750-4:2023", "clause": "5.1.1.1 Low temperature storage",
             "condition_key": "temperature", "min": -40, "min_inclusive": True, "max": -40, "max_inclusive": True,
             "value": None, "unit": "degC", "source_url": "u", "evidence_level": "confirmed"}]
OTHER_CASES = [{"id": "case-9", "title": "이전 건 B사"}]
OTHER_REQUIREMENTS = [{"id": "q9", "req_code": "R-003", "text_original": "Low temperature storage", "case_id": "case-9"}]
OTHER_CONFIRMATIONS = [{"requirement_id": "q9", "confirmed_verdict": "partial", "confirmed_reasons": ["condition_subset"],
                        "confirmed_at": "2026-10-01T09:00:00+00:00"}]


class FakeOutputs:
    def __init__(self, ready=True):
        self.ready = ready

    def snapshot(self, case_id):
        if not self.ready:
            raise NoAnalysisYet(case_id)
        return snapshot([requirement("R-001")], [verdict("R-001", "satisfied")])


def routes():
    return Routes([("GET", "/rest/v1/judgement_criteria", CRITERIA), ("GET", "/rest/v1/review_cases", OTHER_CASES),
                   ("GET", "/rest/v1/requirements", OTHER_REQUIREMENTS), ("GET", "/rest/v1/confirmations", OTHER_CONFIRMATIONS)])


def test_context_has_outputs_criteria_and_history_of_the_same_user_only():
    fake = routes()
    context = SupabaseChatContextSource(SupabaseRest(URL, SECRET, fake), FakeOutputs()).context_for("case-1", "user-a")
    assert context.outputs.matrix[0].code == "R-001" and context.tests[0].code == "DV-01"
    assert context.criteria[0].standard == "ISO 16750-4:2023" and context.criteria[0].min == -40
    assert (context.history[0].case_title, context.history[0].requirement_code) == ("이전 건 B사", "R-003")
    cases_query = query_of(fake.sent("GET", "/review_cases")[0])
    assert cases_query["owner_id"] == ["eq.user-a"] and cases_query["id"] == ["neq.case-1"]


def test_context_without_analysis_has_no_outputs_but_still_criteria():
    context = SupabaseChatContextSource(SupabaseRest(URL, SECRET, routes()), FakeOutputs(ready=False)).context_for("case-1", "user-a")
    assert context.outputs is None and context.tests == () and len(context.criteria) == 1


def test_no_other_cases_means_no_history_queries():
    fake = Routes([("GET", "/rest/v1/judgement_criteria", CRITERIA), ("GET", "/rest/v1/review_cases", [])])
    context = SupabaseChatContextSource(SupabaseRest(URL, SECRET, fake), FakeOutputs()).context_for("case-1", "user-a")
    assert context.history == () and not fake.sent("GET", "/requirements")


def test_log_counts_today_from_kst_midnight_and_records_turns():
    fake = Routes([("GET", "/rest/v1/chat_messages", [{"id": "1"}, {"id": "2"}]), ("POST", "/rest/v1/chat_messages", None)])
    log = SupabaseChatLog(SupabaseRest(URL, SECRET, fake), today_start=lambda: "2026-11-24T15:00:00+00:00")
    assert log.count_today("user-a") == 2
    query = query_of(fake.sent("GET", "/chat_messages")[0])
    assert query["user_id"] == ["eq.user-a"] and query["created_at"] == ["gte.2026-11-24T15:00:00+00:00"]
    log.record("case-1", "user-a", "질문", ChatAnswer("답", [{"kind": "requirement", "code": "R-001"}], [{"tool": "t", "input": {}}]),
               "answered")
    sent = body_of(fake.sent("POST", "/chat_messages")[0])
    assert (sent["question"], sent["answer"], sent["status"], sent["sources"][0]["code"]) == ("질문", "답", "answered", "R-001")


def test_failed_turn_is_recorded_without_answer():
    fake = Routes([("POST", "/rest/v1/chat_messages", None)])
    SupabaseChatLog(SupabaseRest(URL, SECRET, fake), today_start=lambda: "x").record("case-1", "user-a", "질문", None, "failed")
    sent = body_of(fake.requests[0])
    assert sent["answer"] is None and sent["status"] == "failed" and sent["steps"] == []


def test_context_uses_only_the_latest_criteria_version():
    old = {**CRITERIA[0], "min": -30, "version_label": "v0.2-2026-11-25"}
    new = {**CRITERIA[0], "version_label": "v0.3-2026-11-25"}
    fake = Routes([("GET", "/rest/v1/judgement_criteria", [old, new]), ("GET", "/rest/v1/review_cases", [])])
    context = SupabaseChatContextSource(SupabaseRest(URL, SECRET, fake), FakeOutputs()).context_for("case-1", "user-a")
    assert [c.min for c in context.criteria] == [-40]
