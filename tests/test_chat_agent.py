"""LangGraph ReAct 에이전트(Spec-chatbot FR-401·404·405·410, SC-402·403). 도구를 부르는 가짜 모델로 루프를 돈다."""

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from engine.adapters.chat_agent import MAX_LOOPS, LangGraphChatAgent, tool_names
from engine.usecases.chat import ChatTurn
from engine.usecases.records import AnalysisFailed
from tests.test_chat_tools import context


class ToolCallingFake(GenericFakeChatModel):
    """정해 둔 AI 메시지를 차례로 낸다. bind_tools는 도구 목록을 기록만 한다."""

    bound: list = []

    def bind_tools(self, tools, **kwargs):
        ToolCallingFake.bound = [t.name for t in tools]
        return self


def fake(*messages):
    return ToolCallingFake(messages=iter(messages))


def call(name, args, call_id="c1"):
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": call_id, "type": "tool_call"}])


def test_react_loop_calls_a_tool_then_answers_with_sources_and_steps():
    model = fake(call("lookup_requirement", {"code": "R-002"}),
                 AIMessage(content="R-002는 DV-01에서 확인했고 저온 끝이 빠져 부분 검증입니다.\n근거: R-002, DV-01"))
    result = LangGraphChatAgent(model).answer("R-002는 왜 부분 검증이야?", [], context())
    assert result.answer.startswith("R-002는")
    assert result.steps == [{"tool": "lookup_requirement", "input": {"code": "R-002"}}]
    assert {"kind": "requirement", "code": "R-002"} in result.sources
    assert {"kind": "test_item", "code": "DV-01"} in result.sources


def test_criteria_lookup_becomes_a_source():
    model = fake(call("lookup_criteria", {"standard": "16750-4", "keyword": "storage"}),
                 AIMessage(content="ISO 16750-4:2023 5.1.1.1 저온 보관은 -40 ℃입니다."))
    result = LangGraphChatAgent(model).answer("ISO 16750-4 저온 보관 조건?", [], context())
    assert {"kind": "criterion", "standard": "ISO 16750-4:2023", "clause": "5.1.1.1 Low temperature storage"} in result.sources


def test_history_is_passed_as_previous_turns():
    model = fake(AIMessage(content="네, R-001은 충족입니다."))
    result = LangGraphChatAgent(model).answer("그럼 R-001은?", [ChatTurn("user", "R-002는?"), ChatTurn("assistant", "부분 검증")],
                                              context())
    assert result.answer == "네, R-001은 충족입니다." and result.steps == []


def test_only_read_only_tools_are_offered():
    LangGraphChatAgent(fake(AIMessage(content="안녕하세요"))).answer("안녕", [], context())
    assert set(ToolCallingFake.bound) == set(tool_names())
    assert not any(word in name for name in tool_names() for word in ("update", "confirm", "write", "delete", "set_"))


def test_endless_tool_calls_are_cut_off():
    model = fake(*[call("list_requirements", {}, f"c{n}") for n in range(MAX_LOOPS * 3)])
    with pytest.raises(AnalysisFailed) as raised:
        LangGraphChatAgent(model).answer("계속 찾아", [], context())
    assert raised.value.stage == "chat"


def test_list_results_become_sources_but_only_codes_the_answer_mentions():
    model = fake(call("list_requirements", {"verdict": ""}), AIMessage(content="부분 검증은 R-002 한 건입니다.\n근거: R-002"))
    result = LangGraphChatAgent(model).answer("부분 검증은?", [], context())
    assert result.sources == [{"kind": "requirement", "code": "R-002"}]


def test_search_hits_not_used_in_the_answer_are_not_sources():
    model = fake(call("search_documents", {"query": "insulation storage"}), AIMessage(content="단가는 찾을 수 없습니다."))
    assert LangGraphChatAgent(model).answer("단가는?", [], context()).sources == []
