"""챗봇 부품 조립(Claude 모델, LangGraph 에이전트, Supabase 맥락·기록). API가 요청마다 부른다.

모델·생각 깊이는 엔진과 같은 .env·Vercel 값(CLAUDE_MODEL, CLAUDE_EFFORT)을 쓰고 코드에 기본값을 두지 않는다.
"""

from datetime import datetime, timedelta, timezone

from langchain_anthropic import ChatAnthropic

from engine.adapters.chat_agent import LangGraphChatAgent
from engine.adapters.env_settings import required_env
from engine.adapters.save_factory import supabase_rest
from engine.adapters.supabase_cases import SupabaseCaseAccess
from engine.adapters.supabase_chat import SupabaseChatContextSource, SupabaseChatLog
from engine.adapters.supabase_outputs import SupabaseOutputSource
from engine.usecases.chat import ChatDeps

ANSWER_MAX_TOKENS = 1500  # 답 길이 한도(Spec-chatbot FR-410)
_KST = timezone(timedelta(hours=9))


def build_chat_deps() -> ChatDeps:
    rest = supabase_rest()
    model = ChatAnthropic(
        model=required_env("CLAUDE_MODEL", "claude-opus-5-5"),
        effort=required_env("CLAUDE_EFFORT", "low"),
        api_key=required_env("ANTHROPIC_API_KEY", "sk-ant-..."),
        max_tokens=ANSWER_MAX_TOKENS,
        max_retries=2,
    )
    return ChatDeps(
        access=SupabaseCaseAccess(rest),
        contexts=SupabaseChatContextSource(rest, SupabaseOutputSource(rest)),
        log=SupabaseChatLog(rest, today_start=_today_start_utc),
        agent=LangGraphChatAgent(model),
    )


def _today_start_utc() -> str:
    """하루 한도는 한국 날짜 기준. 한국 시간 오늘 0시를 UTC ISO로."""
    start = datetime.now(_KST).replace(hour=0, minute=0, second=0, microsecond=0)
    return start.astimezone(timezone.utc).isoformat()
