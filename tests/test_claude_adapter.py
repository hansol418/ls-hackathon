"""Claude 어댑터(조건 뽑기·짝짓기·설명). 실제 API 대신 가짜 클라이언트로 요청 모양과 응답 처리를 시험한다.

실제 호출은 비용이 들어 단계 E 수작업 확인에서만 한다(Plan 3장).
"""

import json
from types import SimpleNamespace

import anthropic
import httpx2
import pytest

from engine.adapters.claude_ai import ClaudeExplainer, ClaudeExtractor, ClaudeMatcher, ClaudeSettings
from engine.domain.models import Condition, Requirement, TestItem, Verdict
from engine.usecases.ports import AiCallFailed, SourceLocation, TextChunk


class FakeMessages:
    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        stop_reason, payload = reply
        text = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False)
        return SimpleNamespace(stop_reason=stop_reason, content=[SimpleNamespace(type="text", text=text)])


def fake_client(*replies):
    messages = FakeMessages(replies)
    return SimpleNamespace(beta=SimpleNamespace(messages=messages)), messages


SETTINGS = ClaudeSettings(model="claude-opus-5-5")
REQ_CHUNK = TextChunk(SourceLocation("D-REQ-A", section="4.1"), "4.1 The relay shall withstand 30 temperature cycles between -40 °C and +85 °C.")
TEST_CHUNK = TextChunk(SourceLocation("D-DVPR-A", sheet="DVP&R", row=8), "DV-02 | 온도사이클시험 | -40 ℃ ↔ +85 ℃, 15사이클 | 합")


def requirement_reply(quote="The relay shall withstand 30 temperature cycles between -40 °C and +85 °C."):
    return ("end_turn", {"requirements": [{
        "chunk_index": 0, "text_original": quote, "category": "durability_env", "language": "en",
        "conditions": [
            {"key": "temperature", "min": -40, "max": 85, "unit": "degC", "items": [], "value": None},
            {"key": "cycles", "min": 30, "max": None, "unit": None, "items": [], "value": None},
        ],
    }]})


# ---- 조건 뽑기 ----
def test_extract_requirements_keeps_chunk_location_and_conditions():
    client, _ = fake_client(requirement_reply())
    [item] = ClaudeExtractor(client, SETTINGS).extract_requirements([REQ_CHUNK])
    assert item.source == SourceLocation("D-REQ-A", section="4.1")
    assert item.category == "durability_env"
    assert item.conditions[1] == Condition(key="cycles", min=30.0)


def test_quote_not_in_chunk_falls_back_to_whole_chunk_text():
    client, _ = fake_client(requirement_reply(quote="The relay shall survive 30 cycles."))
    [item] = ClaudeExtractor(client, SETTINGS).extract_requirements([REQ_CHUNK])
    assert item.text_original == REQ_CHUNK.text


def test_chunk_index_out_of_range_is_ai_failure():
    bad = requirement_reply()
    bad[1]["requirements"][0]["chunk_index"] = 7
    client, _ = fake_client(bad)
    with pytest.raises(AiCallFailed):
        ClaudeExtractor(client, SETTINGS).extract_requirements([REQ_CHUNK])


def test_extract_test_items_reads_result():
    reply = ("end_turn", {"test_items": [{
        "chunk_index": 0, "text_original": "온도사이클시험 | -40 ℃ ↔ +85 ℃, 15사이클 | 합", "result": "pass",
        "conditions": [{"key": "cycles", "min": 15, "max": None, "unit": None, "items": [], "value": None}],
    }]})
    client, _ = fake_client(reply)
    [item] = ClaudeExtractor(client, SETTINGS).extract_test_items([TEST_CHUNK])
    assert (item.result, item.source.row) == ("pass", 8)


def test_request_uses_model_structured_output_and_fallback():
    client, messages = fake_client(requirement_reply())
    ClaudeExtractor(client, SETTINGS).extract_requirements([REQ_CHUNK])
    call = messages.calls[0]
    assert call["model"] == "claude-opus-5-5"
    assert call["output_config"]["format"]["type"] == "json_schema"
    assert call["fallbacks"] == "default"
    assert "server-side-fallback-2026-07-01" in call["betas"]


# ---- 실패 처리 ----
@pytest.mark.parametrize("reply", [("refusal", {}), ("max_tokens", {"requirements": []}), ("end_turn", "{not json")])
def test_refusal_truncation_and_bad_json_are_ai_failures(reply):
    client, _ = fake_client(reply)
    with pytest.raises(AiCallFailed):
        ClaudeExtractor(client, SETTINGS).extract_requirements([REQ_CHUNK])


def test_api_connection_error_is_ai_failure_without_details_leak():
    error = anthropic.APIConnectionError(request=httpx2.Request("POST", "https://api.anthropic.com/v1/messages"))
    client, _ = fake_client(error)
    with pytest.raises(AiCallFailed) as raised:
        ClaudeExtractor(client, SETTINGS).extract_requirements([REQ_CHUNK])
    assert "연결" in str(raised.value)


def test_empty_chunks_do_not_call_api():
    client, messages = fake_client()
    assert ClaudeExtractor(client, SETTINGS).extract_requirements([]) == []
    assert messages.calls == []


# ---- 짝짓기 ----
REQS = [Requirement("R-001", (Condition("cycles", min=30),), text_original="30 cycles"),
        Requirement("R-002", (Condition("current", min=225, unit="A"),), text_original="225 A for 2 min")]
TESTS = [TestItem("T-001", (Condition("cycles", min=15),), text_original="15사이클 합"),
         TestItem("T-002", (Condition("current", min=50, unit="A"),), text_original="50 A 수명 합")]


def match_reply(r2_candidates):
    return ("end_turn", {"requirements": [
        {"requirement_id": "R-001", "candidates": [
            {"test_item_id": "T-001", "confidence": 0.92, "is_match": True},
            {"test_item_id": "T-002", "confidence": 0.1, "is_match": False},
        ]},
        {"requirement_id": "R-002", "candidates": r2_candidates},
    ]})


def test_matcher_splits_matches_from_candidates_and_sorts():
    client, _ = fake_client(match_reply([{"test_item_id": "T-002", "confidence": 0.3, "is_match": False}]))
    result = ClaudeMatcher(client, SETTINGS).match(REQS, TESTS)
    assert [m.test_item_id for m in result["R-001"].matches] == ["T-001"]
    assert [m.test_item_id for m in result["R-001"].candidates] == ["T-001", "T-002"]
    assert result["R-002"].matches == ()


def test_matcher_drops_unknown_test_ids_and_clamps_confidence():
    client, _ = fake_client(match_reply([{"test_item_id": "T-999", "confidence": 0.9, "is_match": True},
                                          {"test_item_id": "T-002", "confidence": 1.4, "is_match": True}]))
    result = ClaudeMatcher(client, SETTINGS).match(REQS, TESTS)
    assert [(m.test_item_id, m.confidence) for m in result["R-002"].matches] == [("T-002", 1.0)]


def test_matcher_missing_requirement_in_reply_is_ai_failure():
    client, _ = fake_client(("end_turn", {"requirements": [{"requirement_id": "R-001", "candidates": []}]}))
    with pytest.raises(AiCallFailed):
        ClaudeMatcher(client, SETTINGS).match(REQS, TESTS)


# ---- 설명 ----
def test_explainer_returns_explanation_with_conditions():
    reply = ("end_turn", {"text": "30회 요구 중 15회만 시험했습니다.", "risk": "열 피로 누적 위험",
                          "supplementary_test": [{"key": "cycles", "min": 30, "max": None, "unit": None, "items": [], "value": None}]})
    client, messages = fake_client(reply)
    verdict = Verdict("R-001", "partial", ("below_criteria",))
    explanation = ClaudeExplainer(client, SETTINGS).explain(REQS[0], verdict, [TESTS[0]])
    assert explanation.text.startswith("30회")
    assert explanation.supplementary_test == (Condition("cycles", min=30.0),)
    assert "below_criteria" in messages.calls[0]["messages"][0]["content"]
