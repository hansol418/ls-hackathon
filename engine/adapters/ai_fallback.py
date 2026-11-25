"""AI 제공사 전환기: 기본(Claude)에 키 문제가 생기면 대체(Gemini)로 넘어가고, 그 뒤로는 대체만 쓴다.

일시적 오류(429·5xx·네트워크)로는 넘어가지 않는다. 한 분석 안에서 제공사가 섞이면 점수를 비교할 수 없어서,
넘어간 뒤에는 돌아가지 않고 어느 제공사를 썼는지(providers_used)를 결과에 남긴다(정현 C1 요청).
"""

from collections.abc import Callable

from engine.usecases.ports import AiCredentialFailed

Asker = Callable[[tuple[str, str], dict], dict]


class FallbackAsker:
    def __init__(self, primary: Asker, secondary: Asker | None) -> None:
        self.primary, self.secondary = primary, secondary
        self.switch_reason: str | None = None
        self._used: list[str] = []

    def __call__(self, prompt: tuple[str, str], schema: dict) -> dict:
        if self.switch_reason is None:
            try:
                return self._record(self.primary, prompt, schema)
            except AiCredentialFailed as error:
                if self.secondary is None:
                    raise
                self.switch_reason = str(error)
        return self._record(self.secondary, prompt, schema)

    def providers_used(self) -> tuple[str, ...]:
        return tuple(self._used)

    def _record(self, asker: Asker, prompt: tuple[str, str], schema: dict) -> dict:
        reply = asker(prompt, schema)
        label = getattr(asker, "label", type(asker).__name__)
        if label not in self._used:
            self._used.append(label)
        return reply
