"""챗봇 도구 본체(Spec-chatbot FR-402·403·406, SC-401). LangGraph 없이 순수 함수로 본다."""

from engine.usecases import chat_tools as tools
from engine.usecases.chat_tools import ChatContext, CriterionRow, HistoryRow
from engine.usecases.outputs import build_outputs
from tests.test_outputs import MISSING_TEMP, confirmation, requirement, snapshot, verdict


def context(with_analysis=True):
    snap = snapshot(
        [requirement("R-001"), requirement("R-002")],
        [verdict("R-001", "satisfied", used=["DV-01"]), verdict("R-002", "partial", ["below_criteria"], [MISSING_TEMP], used=["DV-01"])],
        [confirmation("R-001", "verdict_confirmed", "2026-11-25T11:00:00+00:00", "satisfied")],
    )
    snap = snap.__class__(**{**snap.__dict__, "requirements": (
        snap.requirements[0].__class__(**{**snap.requirements[0].__dict__, "text": "The relay shall withstand -40 °C storage for 24 h."}),
        snap.requirements[1].__class__(**{**snap.requirements[1].__dict__, "text": "Insulation resistance shall be at least 100 MΩ at 1,000 V DC."}),
    )})
    criteria = (CriterionRow("ev_relay", "ISO 16750-4:2023", "5.1.1.1 Low temperature storage", "temperature", -40, True, -40, True,
                             None, "degC", "https://example.invalid/iso", "confirmed"),
                CriterionRow("common", "ISO 16750-2:2012", "Supply voltage code A", "supply_voltage", 6, True, 16, True, None, "V",
                             "https://example.invalid/iso2", "confirmed"))
    history = (HistoryRow("이전 건 B사", "R-003", "Low temperature storage at -30 °C for 48 h", "partial", ("condition_subset",),
                          "2026-10-01T09:00:00+00:00"),)
    return ChatContext(build_outputs(snap) if with_analysis else None, snap.tests, criteria, history)


def test_search_finds_requirement_and_test_text_with_sources():
    found = tools.search_documents(context(), "insulation 1,000 V")
    assert found["results"][0]["code"] == "R-002" and found["results"][0]["kind"] == "requirement"
    assert found["results"][0]["source"]


def test_search_matches_korean_and_english_keywords_together():
    found = tools.search_documents(context(), "저온 storage")
    assert [r["code"] for r in found["results"]][:1] == ["R-001"]


def test_search_without_hits_says_nothing_found():
    assert tools.search_documents(context(), "vibration shock")["results"] == []


def test_lookup_requirement_gives_current_verdict_reasons_and_tests():
    found = tools.lookup_requirement(context(), "r-002")
    assert (found["code"], found["verdict"], found["reasons"]) == ("R-002", "partial", ["below_criteria"])
    assert found["missing_conditions"][0]["key"] == "temperature"
    assert found["tests"][0]["code"] == "DV-01" and found["tests"][0]["text"]
    assert tools.lookup_requirement(context(), "R-001")["confirmed"] is True


def test_lookup_unknown_requirement_is_not_found():
    assert tools.lookup_requirement(context(), "R-999")["found"] is False


def test_list_requirements_can_filter_by_verdict():
    assert [r["code"] for r in tools.list_requirements(context(), "partial")["requirements"]] == ["R-002"]
    assert len(tools.list_requirements(context())["requirements"]) == 2


def test_lookup_criteria_returns_table_values_as_is():
    found = tools.lookup_criteria(context(), standard="16750-4", keyword="storage")
    row = found["criteria"][0]
    assert (row["standard"], row["min"], row["max"], row["unit"], row["evidence_level"]) == ("ISO 16750-4:2023", -40, -40, "degC", "confirmed")
    assert tools.lookup_criteria(context(), standard="IEC 60947")["criteria"] == []


def test_search_history_finds_past_confirmations_of_the_same_user():
    found = tools.search_history(context(), "low temperature")
    assert found["history"][0]["case_title"] == "이전 건 B사" and found["history"][0]["confirmed_verdict"] == "partial"


def test_explain_reason_and_unknown_code():
    assert "기준" in tools.explain_reason("below_criteria")["meaning"]
    assert tools.explain_reason("nope")["found"] is False


def test_tools_say_when_there_is_no_analysis_yet():
    empty = context(with_analysis=False)
    assert tools.lookup_requirement(empty, "R-001")["found"] is False
    assert "분석" in tools.list_requirements(empty)["note"]


def test_tool_names_are_read_only():
    assert set(tools.READ_ONLY_TOOLS) == {"search_documents", "lookup_requirement", "list_requirements", "lookup_test_item",
                                          "lookup_criteria", "search_history", "explain_reason"}


def test_search_history_without_words_returns_recent_confirmations():
    assert tools.search_history(context(), "")["history"][0]["requirement_code"] == "R-003"


def test_confirmed_times_are_korean_time():
    """확정 시각은 한국 시간으로 준다(UTC 그대로면 자정 무렵 날짜가 하루 어긋나 답에 그대로 나온다)."""
    assert tools.search_history(context(), "")["history"][0]["confirmed_at"] == "2026-10-01 18:00 (한국 시간)"
    assert tools.lookup_requirement(context(), "R-001")["confirmed_at"].endswith("(한국 시간)")
