"""AI 어댑터: 조건 뽑기·짝짓기·설명(제공사 무관)과 그 아래 Claude·Gemini 호출, 키 문제 때 Gemini로 넘기는 전환기.

실제 API 대신 가짜 클라이언트·가짜 호출기로 요청 모양과 응답 처리를 시험한다. 실제 호출은 비용이 들어 수작업 확인에서만 한다.
"""

import json
from types import SimpleNamespace

import anthropic
import httpx2
import pytest
from google.genai import errors as genai_errors

from engine.adapters.ai_fallback import FallbackAsker
from engine.adapters.ai_ports import AiExplainer, AiExtractor, AiMatcher
from engine.adapters.claude_call import ClaudeAsker, ClaudeSettings
from engine.adapters.env_settings import SettingMissing
from engine.adapters.gemini_call import GeminiAsker, GeminiSettings
from engine.domain.models import Condition, Requirement, TestItem, Verdict
from engine.usecases.ports import AiCallFailed, AiCredentialFailed, SourceLocation, TextChunk

SCHEMA = {"type": "object"}
PROMPT = ("system", "user")


# ---------------- Claude 호출 ----------------
class FakeClaudeMessages:
    def __init__(self, replies):
        self.replies, self.calls = list(replies), []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        stop_reason, payload = reply
        text = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False)
        return SimpleNamespace(stop_reason=stop_reason, content=[SimpleNamespace(type="text", text=text)])


def claude(*replies):
    messages = FakeClaudeMessages(replies)
    return ClaudeAsker(SimpleNamespace(beta=SimpleNamespace(messages=messages)), ClaudeSettings(model="claude-opus-5-5", effort="medium")), messages


def http_response(status):
    return httpx2.Response(status, request=httpx2.Request("POST", "https://api.anthropic.com/v1/messages"))


def test_claude_request_uses_model_structured_output_and_fallback():
    asker, messages = claude(("end_turn", {"ok": True}))
    assert asker(PROMPT, SCHEMA) == {"ok": True}
    call = messages.calls[0]
    assert call["model"] == "claude-opus-5-5"
    assert call["output_config"]["format"] == {"type": "json_schema", "schema": SCHEMA}
    assert call["fallbacks"] == "default"
    assert "server-side-fallback-2026-07-01" in call["betas"]


@pytest.mark.parametrize("reply", [("refusal", {}), ("max_tokens", {}), ("end_turn", "{not json")])
def test_claude_refusal_truncation_and_bad_json_are_ai_failures(reply):
    asker, _ = claude(reply)
    with pytest.raises(AiCallFailed) as raised:
        asker(PROMPT, SCHEMA)
    assert not isinstance(raised.value, AiCredentialFailed)


@pytest.mark.parametrize(
    "error",
    [
        anthropic.AuthenticationError("bad key", response=http_response(401), body=None),
        anthropic.PaymentRequiredError("no credit", response=http_response(402), body=None),
        anthropic.PermissionDeniedError("forbidden", response=http_response(403), body=None),
    ],
)
def test_claude_key_problems_are_credential_failures(error):
    asker, _ = claude(error)
    with pytest.raises(AiCredentialFailed):
        asker(PROMPT, SCHEMA)


@pytest.mark.parametrize(
    "error",
    [
        anthropic.RateLimitError("slow down", response=http_response(429), body=None),
        anthropic.InternalServerError("boom", response=http_response(500), body=None),
        anthropic.APIConnectionError(request=httpx2.Request("POST", "https://api.anthropic.com/v1/messages")),
    ],
)
def test_claude_temporary_problems_are_plain_failures(error):
    asker, _ = claude(error)
    with pytest.raises(AiCallFailed) as raised:
        asker(PROMPT, SCHEMA)
    assert not isinstance(raised.value, AiCredentialFailed)


# ---------------- Gemini 호출 ----------------
class FakeGeminiModels:
    def __init__(self, replies):
        self.replies, self.calls = list(replies), []

    def generate_content(self, **kwargs):
        self.calls.append(kwargs)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        finish, text = reply
        return SimpleNamespace(text=text, candidates=[SimpleNamespace(finish_reason=finish)])


def gemini(*replies):
    models = FakeGeminiModels(replies)
    return GeminiAsker(SimpleNamespace(models=models), GeminiSettings(model="gemini-3.8-flash")), models


def test_gemini_request_uses_json_schema_and_system_instruction():
    asker, models = gemini(("STOP", '{"ok": true}'))
    assert asker(PROMPT, SCHEMA) == {"ok": True}
    call = models.calls[0]
    assert call["model"] == "gemini-3.8-flash"
    assert call["contents"] == "user"
    assert call["config"].response_mime_type == "application/json"
    assert call["config"].response_json_schema == SCHEMA
    assert call["config"].system_instruction == "system"


@pytest.mark.parametrize("reply", [("MAX_TOKENS", '{"ok": true}'), ("SAFETY", None), ("STOP", "{not json")])
def test_gemini_truncation_safety_and_bad_json_are_ai_failures(reply):
    asker, _ = gemini(reply)
    with pytest.raises(AiCallFailed):
        asker(PROMPT, SCHEMA)


def test_gemini_api_error_is_ai_failure():
    asker, _ = gemini(genai_errors.ClientError(400, {"error": {"message": "API key not valid"}}))
    with pytest.raises(AiCallFailed):
        asker(PROMPT, SCHEMA)


# ---------------- 전환기 ----------------
class ScriptedAsker:
    def __init__(self, label, outcomes):
        self.label, self.outcomes, self.calls = label, list(outcomes), 0

    def __call__(self, prompt, schema):
        self.calls += 1
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def test_fallback_switches_to_secondary_on_key_problem_and_stays_there():
    primary = ScriptedAsker("claude:claude-opus-5-5", [AiCredentialFailed("401")])
    secondary = ScriptedAsker("gemini:gemini-3.8-flash", [{"n": 1}, {"n": 2}])
    asker = FallbackAsker(primary, secondary)
    assert asker(PROMPT, SCHEMA) == {"n": 1}
    assert asker(PROMPT, SCHEMA) == {"n": 2}
    assert primary.calls == 1
    assert asker.providers_used() == ("gemini:gemini-3.8-flash",)
    assert asker.switch_reason == "401"


def test_fallback_does_not_switch_on_temporary_failure():
    primary = ScriptedAsker("claude:x", [AiCallFailed("429")])
    secondary = ScriptedAsker("gemini:y", [{"n": 1}])
    with pytest.raises(AiCallFailed):
        FallbackAsker(primary, secondary)(PROMPT, SCHEMA)
    assert secondary.calls == 0


def test_fallback_records_primary_when_it_works():
    asker = FallbackAsker(ScriptedAsker("claude:x", [{"n": 1}]), ScriptedAsker("gemini:y", []))
    asker(PROMPT, SCHEMA)
    assert asker.providers_used() == ("claude:x",)
    assert asker.switch_reason is None


def test_fallback_without_secondary_reports_credential_failure():
    with pytest.raises(AiCredentialFailed):
        FallbackAsker(ScriptedAsker("claude:x", [AiCredentialFailed("401")]), None)(PROMPT, SCHEMA)


def test_fallback_reports_mixed_providers_since_a_mark():
    """나눠 부르던 단계 안에서 키가 만료돼 제공사가 바뀐 경우(엔진 속도 2차 FR-113)."""
    primary = ScriptedAsker("claude:x", [{"n": 1}, AiCredentialFailed("401")])
    asker = FallbackAsker(primary, ScriptedAsker("gemini:y", [{"n": 2}, {"n": 3}]))
    mark = asker.mark()
    asker(PROMPT, SCHEMA)
    assert not asker.mixed_since(mark)
    asker(PROMPT, SCHEMA)
    assert asker.mixed_since(mark)
    rerun = asker.mark()
    asker(PROMPT, SCHEMA)
    assert not asker.mixed_since(rerun)


def test_fallback_records_each_provider_once_under_concurrent_calls():
    from concurrent.futures import ThreadPoolExecutor

    class Echo:
        label = "claude:x"

        def __call__(self, prompt, schema):
            return {"n": 1}

    asker = FallbackAsker(Echo(), None)
    with ThreadPoolExecutor(max_workers=16) as pool:
        list(pool.map(lambda _: asker(PROMPT, SCHEMA), range(200)))
    assert asker.providers_used() == ("claude:x",)


# ---------------- 조건 뽑기·짝짓기·설명 ----------------
REQ_CHUNK = TextChunk(SourceLocation("D-REQ-A", section="4.1"), "4.1 The relay shall withstand 30 temperature cycles between -40 °C and +85 °C.")
TEST_CHUNK = TextChunk(SourceLocation("D-DVPR-A", sheet="DVP&R", row=8), "DV-02 | 온도사이클시험 | -40 ℃ ↔ +85 ℃, 15사이클 | 합")


def requirement_reply(quote="The relay shall withstand 30 temperature cycles between -40 °C and +85 °C.", index=0):
    return {"requirements": [{
        "chunk_index": index, "text_original": quote, "category": "durability_env", "language": "en",
        "conditions": [
            {"key": "temperature", "min": -40, "max": 85, "unit": "degC", "items": [], "value": None},
            {"key": "cycles", "min": 30, "max": None, "unit": None, "items": [], "value": None},
        ],
    }]}


def asker_returning(*replies):
    return ScriptedAsker("fake", list(replies))


def test_extract_requirements_keeps_chunk_location_and_conditions():
    [item] = AiExtractor(asker_returning(requirement_reply())).extract_requirements([REQ_CHUNK])
    assert item.source == SourceLocation("D-REQ-A", section="4.1")
    assert item.category == "durability_env"
    assert item.conditions[1] == Condition(key="cycles", min=30.0)


def test_quote_not_in_chunk_falls_back_to_whole_chunk_text():
    [item] = AiExtractor(asker_returning(requirement_reply(quote="The relay shall survive 30 cycles."))).extract_requirements([REQ_CHUNK])
    assert item.text_original == REQ_CHUNK.text


def test_chunk_index_out_of_range_is_ai_failure():
    with pytest.raises(AiCallFailed):
        AiExtractor(asker_returning(requirement_reply(index=7))).extract_requirements([REQ_CHUNK])


def test_extract_test_items_reads_result():
    reply = {"test_items": [{
        "chunk_index": 0, "text_original": "온도사이클시험 | -40 ℃ ↔ +85 ℃, 15사이클 | 합", "result": "pass",
        "conditions": [{"key": "cycles", "min": 15, "max": None, "unit": None, "items": [], "value": None}],
    }]}
    [item] = AiExtractor(asker_returning(reply)).extract_test_items([TEST_CHUNK])
    assert (item.result, item.source.row) == ("pass", 8)


def test_empty_chunks_do_not_call_ai():
    asker = asker_returning()
    assert AiExtractor(asker).extract_requirements([]) == []
    assert asker.calls == 0


REQS = [Requirement("R-001", (Condition("cycles", min=30),), text_original="30 cycles"),
        Requirement("R-002", (Condition("current", min=225, unit="A"),), text_original="225 A for 2 min")]
TESTS = [TestItem("T-001", (Condition("cycles", min=15),), text_original="15사이클 합"),
         TestItem("T-002", (Condition("current", min=50, unit="A"),), text_original="50 A 수명 합")]


def match_reply(r2_candidates):
    return {"requirements": [
        {"requirement_id": "R-001", "candidates": [
            {"test_item_id": "T-001", "confidence": 0.92, "is_match": True},
            {"test_item_id": "T-002", "confidence": 0.1, "is_match": False},
        ]},
        {"requirement_id": "R-002", "candidates": r2_candidates},
    ]}


def test_matcher_splits_matches_from_candidates_and_sorts():
    result = AiMatcher(asker_returning(match_reply([{"test_item_id": "T-002", "confidence": 0.3, "is_match": False}]))).match(REQS, TESTS)
    assert [m.test_item_id for m in result["R-001"].matches] == ["T-001"]
    assert [m.test_item_id for m in result["R-001"].candidates] == ["T-001", "T-002"]
    assert result["R-002"].matches == ()


def test_matcher_drops_unknown_test_ids_and_clamps_confidence():
    reply = match_reply([{"test_item_id": "T-999", "confidence": 0.9, "is_match": True},
                         {"test_item_id": "T-002", "confidence": 1.4, "is_match": True}])
    result = AiMatcher(asker_returning(reply)).match(REQS, TESTS)
    assert [(m.test_item_id, m.confidence) for m in result["R-002"].matches] == [("T-002", 1.0)]


def test_matcher_missing_requirement_in_reply_is_ai_failure():
    with pytest.raises(AiCallFailed):
        AiMatcher(asker_returning({"requirements": [{"requirement_id": "R-001", "candidates": []}]})).match(REQS, TESTS)


def test_explainer_returns_explanation_with_conditions():
    reply = {"text": "30회 요구 중 15회만 시험했습니다.", "risk": "열 피로 누적 위험",
             "supplementary_test": [{"key": "cycles", "min": 30, "max": None, "unit": None, "items": [], "value": None}]}
    explanation = AiExplainer(asker_returning(reply)).explain(REQS[0], Verdict("R-001", "partial", ("below_criteria",)), [TESTS[0]])
    assert explanation.text.startswith("30회")
    assert explanation.supplementary_test == (Condition("cycles", min=30.0),)


# ---------------- 설정(.env) ----------------
def test_models_come_from_env(monkeypatch):
    monkeypatch.setenv("CLAUDE_MODEL", "claude-opus-5-5")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.8-flash")
    monkeypatch.setenv("CLAUDE_EFFORT", "medium")
    assert ClaudeSettings.from_env() == ClaudeSettings(model="claude-opus-5-5", effort="medium")
    assert GeminiSettings.from_env() == GeminiSettings(model="gemini-3.8-flash")


@pytest.mark.parametrize("value", [None, "", "   "])
def test_missing_or_blank_model_stops_with_hint(monkeypatch, value):
    monkeypatch.setenv("CLAUDE_EFFORT", "medium")
    for name in ("CLAUDE_MODEL", "GEMINI_MODEL"):
        if value is None:
            monkeypatch.delenv(name, raising=False)
        else:
            monkeypatch.setenv(name, value)
    with pytest.raises(SettingMissing) as raised:
        ClaudeSettings.from_env()
    assert "CLAUDE_MODEL" in str(raised.value) and ".env" in str(raised.value)
    with pytest.raises(SettingMissing):
        GeminiSettings.from_env()


@pytest.mark.parametrize("value", [None, ""])
def test_missing_or_blank_effort_stops_with_hint(monkeypatch, value):
    monkeypatch.setenv("CLAUDE_MODEL", "claude-opus-5-5")
    if value is None:
        monkeypatch.delenv("CLAUDE_EFFORT", raising=False)
    else:
        monkeypatch.setenv("CLAUDE_EFFORT", value)
    with pytest.raises(SettingMissing) as raised:
        ClaudeSettings.from_env()
    assert "CLAUDE_EFFORT" in str(raised.value)


def test_claude_label_carries_model_and_effort():
    """결과 기록과 성적서 저장소 열쇠가 생각 깊이까지 구분하도록(effort가 바뀌면 뽑힌 결과도 달라질 수 있다)."""
    asker, _ = claude()
    assert asker.label == "claude:claude-opus-5-5@medium"


def test_dotenv_wins_over_existing_process_env(tmp_path, monkeypatch):
    """로컬 .env가 이미 있는 같은 이름의 환경변수보다 우선한다. Claude Code 같은 도구가 CLAUDE_EFFORT를 따로 설정해 두어
    .env의 low가 무시되고 medium으로 돈 일이 있었다(2026-11-25). 배포(Vercel)에는 .env가 없으니 영향이 없다."""
    from engine.adapters.env_settings import load_dotenv

    monkeypatch.setenv("CLAUDE_EFFORT", "medium")
    (tmp_path / ".env").write_text("CLAUDE_EFFORT=low\n", encoding="utf-8")
    load_dotenv(tmp_path / ".env")
    import os

    assert os.environ["CLAUDE_EFFORT"] == "low"
