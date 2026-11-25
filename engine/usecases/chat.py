"""챗봇 질문 처리 순서(Spec-chatbot FR-401·403·408·409): 주인 확인 → 질문 확인 → 하루 한도 → 맥락 → 에이전트 → 기록.

에이전트(LangGraph)·기록소·맥락 읽기는 포트 뒤에 둔다. 검토 건은 서버가 정하고 AI가 고르지 못한다(FR-403).
"""

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Protocol

from engine.usecases.case_ports import CaseAccess
from engine.usecases.chat_tools import ChatContext

DAILY_LIMIT = 100  # 사용자당 하루 질문 수(how-we-build 9장 "한도", 값은 2026-11-25 Claude 추천)
MAX_HISTORY = 10  # 에이전트에 넘기는 최근 대화 수
MAX_QUESTION_CHARS = 2000


class ChatLimitReached(Exception):
    """오늘 질문 한도를 넘었다."""


class EmptyQuestion(ValueError):
    """질문이 비었거나 너무 길다."""


@dataclass(frozen=True)
class ChatTurn:
    role: str  # user / assistant
    content: str


@dataclass(frozen=True)
class ChatAnswer:
    answer: str
    sources: list[dict] = field(default_factory=list)  # 근거로 쓴 요구·시험·기준표 행
    steps: list[dict] = field(default_factory=list)  # 도구 호출 기록(이름, 입력)


class ChatAgent(Protocol):
    def answer(self, question: str, history: Sequence[ChatTurn], context: ChatContext) -> ChatAnswer: ...


class ChatContextSource(Protocol):
    def context_for(self, case_id: str, user_id: str) -> ChatContext: ...


class ChatLog(Protocol):
    def count_today(self, user_id: str) -> int: ...

    def record(self, case_id: str, user_id: str, question: str, answer: ChatAnswer | None, status: str) -> None: ...


@dataclass(frozen=True)
class ChatDeps:
    access: CaseAccess
    contexts: ChatContextSource
    log: ChatLog
    agent: ChatAgent


def ask(case_id: str, token: str | None, question: str, history: Sequence[ChatTurn], deps: ChatDeps) -> ChatAnswer:
    user_id = deps.access.user_of(token)
    case = deps.access.case_for(case_id, user_id)
    question = question.strip()
    if not question or len(question) > MAX_QUESTION_CHARS:
        raise EmptyQuestion(f"질문은 1~{MAX_QUESTION_CHARS}자로 적어 주세요")
    if deps.log.count_today(user_id) >= DAILY_LIMIT:
        raise ChatLimitReached(f"오늘 질문 한도({DAILY_LIMIT}개)를 넘었습니다")
    context = deps.contexts.context_for(case.case_id, user_id)
    try:
        result = deps.agent.answer(question, list(history)[-MAX_HISTORY:], context)
    except Exception:
        deps.log.record(case.case_id, user_id, question, None, "failed")
        raise
    deps.log.record(case.case_id, user_id, question, result, "answered")
    return result
