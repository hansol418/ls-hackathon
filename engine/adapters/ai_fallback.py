"""AI 제공사 전환기: 기본(Claude)에 키 문제가 생기면 대체(Gemini)로 넘어가고, 그 뒤로는 대체만 쓴다.

일시적 오류(429·5xx·네트워크)로는 넘어가지 않는다. 한 분석 안에서 제공사가 섞이면 점수를 비교할 수 없어서,
넘어간 뒤에는 돌아가지 않고 어느 제공사를 썼는지(providers_used)를 결과에 남긴다(정현 C1 요청).
"""

import threading
from collections.abc import Callable

from engine.usecases.ports import AiCredentialFailed

Asker = Callable[[tuple[str, str], dict], dict]


class FallbackAsker:
    def __init__(self, primary: Asker, secondary: Asker | None) -> None:
        self.primary, self.secondary = primary, secondary
        self.switch_reason: str | None = None
        self._calls: list[str] = []  # 성공한 호출마다 쓴 제공사. 나눠 부르는 호출이 동시에 기록한다
        self._lock = threading.Lock()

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
        with self._lock:
            return tuple(dict.fromkeys(self._calls))

    def mark(self) -> int:
        with self._lock:
            return len(self._calls)

    def mixed_since(self, mark: int) -> bool:
        with self._lock:
            return len(set(self._calls[mark:])) > 1

    def _record(self, asker: Asker, prompt: tuple[str, str], schema: dict) -> dict:
        reply = asker(prompt, schema)
        with self._lock:
            self._calls.append(getattr(asker, "label", type(asker).__name__))
        return reply
