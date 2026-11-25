"""분석 결과 저장에 쓸 실제 부품 조립(AI 호출기, Supabase 검토 건·결과 저장소). API가 요청마다 부른다."""

import os
import time
from datetime import datetime, timezone

from engine.adapters.criteria_rows import criteria_from_supabase
from engine.adapters.ai_factory import build_asker, build_test_cache, cache_tag
from engine.adapters.ai_ports import AiExplainer, AiExtractor, AiMatcher
from engine.adapters.ai_prompts import PROMPT_VERSION
from engine.adapters.env_settings import SettingMissing
from engine.adapters.readers import FileDocumentReader
from engine.adapters.supabase_cases import SupabaseCaseAccess
from engine.adapters.supabase_outputs import SupabaseOutputSource
from engine.adapters.supabase_rest import SupabaseRest
from engine.adapters.supabase_results import SupabaseResultStore
from engine.domain.codes import RULE_VERSION
from engine.usecases.case_outputs import OutputDeps
from engine.usecases.case_ports import RunInfo
from engine.usecases.ports import EnginePorts
from engine.usecases.save_analysis import SaveDeps


class StoreSettingsMissing(SettingMissing):
    """Supabase 서버 설정(SUPABASE_URL, SUPABASE_SECRET_KEY)이 없음. 저장하려면 반드시 있어야 한다."""


def supabase_rest() -> SupabaseRest:
    url = os.environ.get("SUPABASE_URL", "").strip()
    secret = os.environ.get("SUPABASE_SECRET_KEY", "").strip()
    if not url or not secret:
        raise StoreSettingsMissing(
            "환경변수 SUPABASE_URL·SUPABASE_SECRET_KEY가 비어 있음. 로컬은 .env, 배포는 Vercel 환경변수에 넣어 주세요"
        )
    return SupabaseRest(url, secret)


def build_output_deps() -> OutputDeps:
    """결과물은 AI를 쓰지 않으므로 AI 설정 없이 Supabase만 있으면 된다."""
    rest = supabase_rest()
    return OutputDeps(SupabaseCaseAccess(rest), SupabaseOutputSource(rest))


def build_save_deps() -> SaveDeps:
    rest = supabase_rest()
    asker = build_asker()
    engine = EnginePorts(FileDocumentReader(), AiExtractor(asker), AiMatcher(asker), AiExplainer(asker),
                         build_test_cache(), cache_tag(asker), providers=asker, criteria=criteria_from_supabase(rest))
    model_name = cache_tag(asker).split("|")[0]
    return SaveDeps(
        engine=engine,
        access=SupabaseCaseAccess(rest),
        store=SupabaseResultStore(rest, now=lambda: datetime.now(timezone.utc).isoformat()),
        run_info=lambda: RunInfo(RULE_VERSION, PROMPT_VERSION, model_name),
        ai_summary=lambda: {"providers_used": list(asker.providers_used()), "switch_reason": asker.switch_reason},
        clock=time.perf_counter,
    )
