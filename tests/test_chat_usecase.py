"""챗봇 질문 처리 순서(Spec-chatbot FR-403·408·409, SC-404). 에이전트·기록소·저장소는 가짜."""

import pytest

from engine.usecases.case_ports import AuthRequired, CaseNotFound
from engine.usecases.chat import (
    DAILY_LIMIT,
    MAX_HISTORY,
    ChatAnswer,
    ChatDeps,
    ChatLimitReached,
    ChatTurn,
    EmptyQuestion,
    ask,
)
from engine.usecases.chat_tools import ChatContext
from tests.test_save_analysis import FakeAccess

CONTEXT = ChatContext(None, (), (), ())


class FakeContexts:
    def __init__(self):
        self.calls = []

    def context_for(self, case_id, user_id):
        self.calls.append((case_id, user_id))
        return CONTEXT


class FakeLog:
    def __init__(self, today=0):
        self.today, self.records = today, []

    def count_today(self, user_id):
        return self.today

    def record(self, case_id, user_id, question, answer, status):
        self.records.append((case_id, user_id, question, answer.answer if answer else None, status))


class FakeAgent:
    def __init__(self, fail=False):
        self.fail, self.calls = fail, []

    def answer(self, question, history, context):
        self.calls.append((question, list(history), context))
        if self.fail:
            raise RuntimeError("AI 실패")
        return ChatAnswer("R-001은 DV-01에서 확인했습니다.", [{"kind": "requirement", "code": "R-001"}],
                          [{"tool": "lookup_requirement", "input": {"code": "R-001"}}])


def deps(log=None, agent=None, contexts=None):
    return ChatDeps(FakeAccess(), contexts or FakeContexts(), log or FakeLog(), agent or FakeAgent())


def test_answers_and_records_the_turn():
    log, contexts = FakeLog(), FakeContexts()
    result = ask("case-1", "token-a", "R-001은 어디서 확인했어?", [], deps(log, contexts=contexts))
    assert result.answer.startswith("R-001") and result.sources[0]["code"] == "R-001"
    assert log.records == [("case-1", "user-a", "R-001은 어디서 확인했어?", result.answer, "answered")]
    assert contexts.calls == [("case-1", "user-a")]  # 맥락은 서버가 정한 검토 건·사용자로만


def test_history_is_trimmed_to_the_most_recent_turns():
    agent = FakeAgent()
    history = [ChatTurn("user" if n % 2 == 0 else "assistant", f"m{n}") for n in range(25)]
    ask("case-1", "token-a", "질문", history, deps(agent=agent))
    assert len(agent.calls[0][1]) == MAX_HISTORY and agent.calls[0][1][-1].content == "m24"


def test_daily_limit_refuses_before_calling_ai():
    agent = FakeAgent()
    with pytest.raises(ChatLimitReached):
        ask("case-1", "token-a", "질문", [], deps(FakeLog(today=DAILY_LIMIT), agent))
    assert agent.calls == []


def test_failed_answer_is_recorded_as_failed_and_raised():
    log = FakeLog()
    with pytest.raises(RuntimeError):
        ask("case-1", "token-a", "질문", [], deps(log, FakeAgent(fail=True)))
    assert log.records[0][-1] == "failed"


@pytest.mark.parametrize("question", ["", "   "])
def test_empty_question_is_refused(question):
    with pytest.raises(EmptyQuestion):
        ask("case-1", "token-a", question, [], deps())


def test_login_and_ownership_are_checked_first():
    agent = FakeAgent()
    with pytest.raises(AuthRequired):
        ask("case-1", None, "질문", [], deps(agent=agent))
    with pytest.raises(CaseNotFound):
        ask("case-2", "token-a", "질문", [], deps(agent=agent))
    assert agent.calls == []


def test_overlong_question_is_refused():
    with pytest.raises(EmptyQuestion):
        ask("case-1", "token-a", "가" * 2001, [], deps())
