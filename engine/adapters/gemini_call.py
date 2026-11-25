"""Gemini 호출기(Claude 키에 문제가 생겼을 때의 대체, 한솔 결정 2026-11-25).

google-genai SDK의 response_json_schema로 Claude와 같은 JSON 스키마를 넘긴다. 키는 SDK가 GEMINI_API_KEY에서 읽는다.
모델은 .env의 GEMINI_MODEL에서만 정한다(코드에 기본값 없음). .env.example의 gemini-3.8-flash는 SDK(3.6.1) 예시에서
가져온 이름이라 실제 호출로 확인해야 한다.
"""

import json
from dataclasses import dataclass
from typing import Any

from google.genai import errors, types

from engine.adapters.env_settings import required_env
from engine.usecases.ports import AiCallFailed

MAX_OUTPUT_TOKENS = 16000
_STOPPED_OK = {"STOP", "FINISH_REASON_UNSPECIFIED"}


@dataclass(frozen=True)
class GeminiSettings:
    model: str

    @classmethod
    def from_env(cls) -> "GeminiSettings":
        return cls(model=required_env("GEMINI_MODEL", "gemini-3.8-flash"))


class GeminiAsker:
    """asker(prompt=(system, user), schema) -> dict."""

    def __init__(self, client: Any, settings: GeminiSettings) -> None:
        self.client, self.settings = client, settings
        self.label = f"gemini:{settings.model}"

    def __call__(self, prompt: tuple[str, str], schema: dict) -> dict:
        system, user = prompt
        config = types.GenerateContentConfig(
            system_instruction=system,
            response_mime_type="application/json",
            response_json_schema=schema,
            max_output_tokens=MAX_OUTPUT_TOKENS,
        )
        try:
            response = self.client.models.generate_content(model=self.settings.model, contents=user, config=config)
        except errors.APIError as error:
            raise AiCallFailed(f"Gemini 서버가 오류를 돌려줌(HTTP {error.code}, {type(error).__name__})") from error
        return _parse(response)


def _parse(response: Any) -> dict:
    finish = _finish_reason(response)
    if finish == "MAX_TOKENS":
        raise AiCallFailed("Gemini 응답이 길이 상한에서 잘림. 문서를 나눠 올려 주세요")
    if finish not in _STOPPED_OK:
        raise AiCallFailed(f"Gemini가 응답을 멈춤({finish})")
    try:
        return json.loads(response.text or "")
    except json.JSONDecodeError as error:
        raise AiCallFailed("Gemini 응답이 약속한 JSON 형식이 아님") from error


def _finish_reason(response: Any) -> str:
    candidates = getattr(response, "candidates", None) or []
    if not candidates:
        return "NO_CANDIDATE"
    reason = candidates[0].finish_reason
    return getattr(reason, "name", None) or str(reason)
