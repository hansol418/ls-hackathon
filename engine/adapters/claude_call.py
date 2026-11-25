"""Claude 호출기: 구조화된 JSON(output_config.format)으로 받고, 실패를 AiCallFailed로 바꾼다.

모델과 생각 깊이는 .env의 CLAUDE_MODEL·CLAUDE_EFFORT에서만 정한다(한솔 결정 2026-11-25: 같은 설정이면 같은 모델이어야 점수를 비교할 수 있어,
코드에 기본값을 두지 않는다). 거절(refusal)에 대비해 서버 쪽 대체 모델
(fallbacks="default")을 켠다. 키는 SDK가 환경변수(ANTHROPIC_API_KEY 등)에서 읽고, 코드·로그에 남기지 않는다.
키 문제(401·402·403·자격 증명 없음)는 AiCredentialFailed로 구분해, 전환기가 Gemini로 넘길 수 있게 한다.
"""

import json
from dataclasses import dataclass
from typing import Any

import anthropic

from engine.adapters.env_settings import required_env
from engine.usecases.ports import AiCallFailed, AiCredentialFailed

FALLBACK_BETA = "server-side-fallback-2026-07-01"
MAX_TOKENS = 16000
_KEY_PROBLEMS = (anthropic.AuthenticationError, anthropic.PaymentRequiredError, anthropic.PermissionDeniedError)


@dataclass(frozen=True)
class ClaudeSettings:
    model: str
    effort: str

    @classmethod
    def from_env(cls) -> "ClaudeSettings":
        return cls(model=required_env("CLAUDE_MODEL", "claude-opus-5-5"), effort=required_env("CLAUDE_EFFORT", "medium"))


class ClaudeAsker:
    """asker(prompt=(system, user), schema) -> dict."""

    def __init__(self, client: Any, settings: ClaudeSettings) -> None:
        self.client, self.settings = client, settings
        self.label = f"claude:{settings.model}@{settings.effort}"

    def __call__(self, prompt: tuple[str, str], schema: dict) -> dict:
        system, user = prompt
        try:
            response = self.client.beta.messages.create(
                model=self.settings.model,
                max_tokens=MAX_TOKENS,
                betas=[FALLBACK_BETA],
                fallbacks="default",
                system=system,
                messages=[{"role": "user", "content": user}],
                output_config={"format": {"type": "json_schema", "schema": schema}, "effort": self.settings.effort},
            )
        except _KEY_PROBLEMS as error:
            raise AiCredentialFailed(f"Claude 키 문제(HTTP {error.status_code}, {type(error).__name__})") from error
        except anthropic.CredentialsError as error:
            raise AiCredentialFailed("Claude 자격 증명을 찾지 못함(ANTHROPIC_API_KEY 없음)") from error
        except anthropic.APIConnectionError as error:
            raise AiCallFailed("Claude 서버에 연결하지 못함(네트워크·시간 초과)") from error
        except anthropic.APIStatusError as error:
            raise AiCallFailed(f"Claude 서버가 오류를 돌려줌(HTTP {error.status_code}, {type(error).__name__})") from error
        return _parse(response)


def _parse(response: Any) -> dict:
    if response.stop_reason == "refusal":
        raise AiCallFailed("Claude가 요청을 거절함(refusal)")
    if response.stop_reason == "max_tokens":
        raise AiCallFailed("Claude 응답이 길이 상한에서 잘림. 문서를 나눠 올려 주세요")
    text = next((block.text for block in response.content if block.type == "text"), "")
    try:
        return json.loads(text)
    except json.JSONDecodeError as error:
        raise AiCallFailed("Claude 응답이 약속한 JSON 형식이 아님") from error
