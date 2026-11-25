"""AI 호출기 만들기(Claude, 키 문제 때 Gemini)와 성적서 저장소 고르기. API와 개발용 실행 명령이 같은 것을 쓴다."""

import os
import tempfile
from pathlib import Path

import anthropic
from google import genai

from engine.adapters.ai_fallback import FallbackAsker
from engine.adapters.ai_prompts import PROMPT_VERSION
from engine.adapters.claude_call import ClaudeAsker, ClaudeSettings
from engine.adapters.env_settings import SettingMissing, required_env
from engine.adapters.gemini_call import GeminiAsker, GeminiSettings
from engine.adapters.supabase_cache import SupabaseTestItemCache
from engine.adapters.test_item_cache import FileTestItemCache


def build_asker() -> FallbackAsker:
    """Claude 설정(.env)이 없으면 SettingMissing. Gemini 설정이 없으면 대체 없이 Claude만 쓴다."""
    claude = ClaudeAsker(anthropic.Anthropic(), ClaudeSettings.from_env())
    try:
        gemini = GeminiAsker(genai.Client(api_key=required_env("GEMINI_API_KEY", "...")), GeminiSettings.from_env())
    except SettingMissing:
        gemini = None
    return FallbackAsker(claude, gemini)


def cache_tag(asker) -> str:
    """저장된 성적서 결과를 쓸 수 있는 AI 설정(제공사·모델·생각 깊이·지시문 버전). 하나라도 바뀌면 새로 읽는다."""
    labels = [getattr(a, "label", "") for a in (getattr(asker, "primary", asker), getattr(asker, "secondary", None)) if a]
    return f"{'+'.join(labels)}|{PROMPT_VERSION}"


def default_cache_dir() -> Path:
    """ENGINE_CACHE_DIR이 있으면 그곳, 없으면 임시 폴더. Vercel 함수의 임시 폴더는 인스턴스가 살아 있는 동안만 남는다
    배포는 build_test_cache가 Supabase를 고른다."""
    return Path(os.environ.get("ENGINE_CACHE_DIR") or Path(tempfile.gettempdir()) / "ls-engine-cache" / "test_items")


def build_test_cache() -> SupabaseTestItemCache | FileTestItemCache:
    """SUPABASE_URL과 SUPABASE_SECRET_KEY가 둘 다 있으면 Supabase(배포·팀 공용), 아니면 파일(로컬)."""
    url, secret = os.environ.get("SUPABASE_URL", ""), os.environ.get("SUPABASE_SECRET_KEY", "")
    if url and secret:
        return SupabaseTestItemCache(url, secret)
    return FileTestItemCache(default_cache_dir())
