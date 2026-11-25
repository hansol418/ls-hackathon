"""축·방향 목록 비교. 부호 없는 축(X)과 부호 있는 방향(+X, -X)을 구분한다.

- 부호 없는 축 X는 +X·-X 어느 쪽 시험이든 덮는다(진동처럼 축만 정하는 요구).
- 부호 있는 방향은 그 방향 시험만 덮는다. ±X는 +X와 -X 둘이다(충격 6방향처럼 방향을 정하는 요구).
- 부호 없는 시험 축 X는 부호 있는 요구 방향을 덮지 않는다(어느 쪽으로 했는지 모르므로).
실제 Claude 실행(C-DEV-03 3.3.3, 2026-11-25)에서 6방향 요구 ↔ +X·+Y·+Z 시험을 충족으로 놓친 유출을 막으려는 것이다.
"""

from collections.abc import Iterable

_SIGNS = ("+", "-")


def tokens(item: str) -> list[str]:
    text = item.replace(" ", "").upper()
    if text.startswith("±"):
        return [f"+{text[1:]}", f"-{text[1:]}"]
    return [text]


def tested_tokens(items: Iterable[str]) -> set[str]:
    return {token for item in items for token in tokens(item)}


def is_covered(required_token: str, tested: set[str]) -> bool:
    if required_token.startswith(_SIGNS):
        return required_token in tested
    return any(t == required_token or (t.startswith(_SIGNS) and t[1:] == required_token) for t in tested)


def uncovered(required_items: Iterable[str], tested: set[str]) -> tuple[str, ...]:
    """덮이지 않은 요구 항목. 부호 없는 항목은 원문 그대로, ±는 빠진 쪽 방향(+X 또는 -X)으로 적는다."""
    lacking = []
    for item in required_items:
        parts = tokens(item)
        for token in parts:
            if not is_covered(token, tested):
                lacking.append(item.strip() if len(parts) == 1 and not token.startswith(_SIGNS) else token)
    return tuple(lacking)
