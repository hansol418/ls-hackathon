"""Claude 호출 한 번: 구조화된 JSON(output_config.format)으로 받고, 실패를 AiCallFailed 하나로 바꾼다.

모델 기본값은 claude-opus-5-5이고 환경변수 ENGINE_AI_MODEL로 바꾼다. 거절(refusal)에 대비해 서버 쪽 대체 모델
(fallbacks="default")을 켠다. 키는 SDK가 환경변수(ANTHROPIC_API_KEY 등)에서 읽고, 코드·로그에 남기지 않는다.
"""

import json
import os
from dataclasses import dataclass
from typing import Any

import anthropic

from engine.usecases.ports import AiCallFailed

DEFAULT_MODEL = "claude-opus-5-5"
FALLBACK_BETA = "server-side-fallback-2026-07-01"
MAX_TOKENS = 16000


@dataclass(frozen=True)
class ClaudeSettings:
    model: str = DEFAULT_MODEL
    effort: str = "medium"

    @classmethod
    def from_env(cls) -> "ClaudeSettings":
        return cls(model=os.environ.get("ENGINE_AI_MODEL", DEFAULT_MODEL), effort=os.environ.get("ENGINE_AI_EFFORT", "medium"))


def ask_json(client: Any, settings: ClaudeSettings, prompt: tuple[str, str], schema: dict) -> dict:
    """prompt = (system, user). 응답 JSON을 dict로 돌려준다."""
    system, user = prompt
    try:
        response = client.beta.messages.create(
            model=settings.model,
            max_tokens=MAX_TOKENS,
            betas=[FALLBACK_BETA],
            fallbacks="default",
            system=system,
            messages=[{"role": "user", "content": user}],
            output_config={"format": {"type": "json_schema", "schema": schema}, "effort": settings.effort},
        )
    except anthropic.APIConnectionError as error:
        raise AiCallFailed("AI 서버에 연결하지 못함(네트워크·시간 초과)") from error
    except anthropic.APIStatusError as error:
        raise AiCallFailed(f"AI 서버가 오류를 돌려줌(HTTP {error.status_code}, {type(error).__name__})") from error
    return _parse(response)


def _parse(response: Any) -> dict:
    if response.stop_reason == "refusal":
        raise AiCallFailed("AI가 요청을 거절함(refusal)")
    if response.stop_reason == "max_tokens":
        raise AiCallFailed("AI 응답이 길이 상한에서 잘림. 문서를 나눠 올려 주세요")
    text = next((block.text for block in response.content if block.type == "text"), "")
    try:
        return json.loads(text)
    except json.JSONDecodeError as error:
        raise AiCallFailed("AI 응답이 약속한 JSON 형식이 아님") from error
