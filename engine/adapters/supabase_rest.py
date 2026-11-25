"""Supabase를 표준 라이브러리 HTTP로 부르는 한 곳(PostgREST /rest/v1, Auth /auth/v1, Storage /storage/v1).

새 라이브러리 없이 쓰기로 했다(2026-11-25). secret 키는 apikey 머리글에만 넣는다. 새 sb_secret_ 키는
Authorization에 넣으면 거절되고, Authorization에는 사용자 토큰을 확인할 때만 사용자 토큰을 넣는다.
"""

import json
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Mapping
from typing import Any

TIMEOUT_SECONDS = 20
Send = Callable[[urllib.request.Request], bytes]


class RestError(Exception):
    """HTTP 호출 실패. status가 None이면 연결 실패·시간 초과. 메시지에 키·토큰을 넣지 않는다."""

    def __init__(self, status: int | None, detail: str) -> None:
        super().__init__(f"HTTP {status}: {detail}" if status else detail)
        self.status, self.detail = status, detail


def _send(request: urllib.request.Request) -> bytes:
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        return response.read()


class SupabaseRest:
    def __init__(self, base_url: str, secret_key: str, send: Send = _send) -> None:
        self.base_url, self._secret, self._send = base_url.rstrip("/"), secret_key, send

    def call(self, method: str, path: str, *, query: Mapping[str, str] | None = None, body: Any = None,
             headers: Mapping[str, str] | None = None, raw: bool = False) -> Any:
        """raw=True면 받은 바이트 그대로(보관함 파일), 아니면 JSON(빈 응답은 None)."""
        url = self.base_url + path + ("?" + urllib.parse.urlencode(query) if query else "")
        data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
        all_headers = {"apikey": self._secret, "Content-Type": "application/json", **(headers or {})}
        request = urllib.request.Request(url, data=data, headers=all_headers, method=method)
        try:
            payload = self._send(request)
        except urllib.error.HTTPError as error:
            raise RestError(error.code, _error_detail(error)) from None
        except (urllib.error.URLError, TimeoutError) as error:
            raise RestError(None, f"연결 실패({type(error).__name__})") from None
        if raw:
            return payload
        return json.loads(payload) if payload else None


def _error_detail(error: urllib.error.HTTPError) -> str:
    """Supabase 오류 본문에서 사람이 읽을 부분만(message·msg·error)."""
    try:
        parsed = json.loads(error.read() or b"{}")
    except (ValueError, AttributeError, OSError):  # 본문이 없거나 JSON이 아닌 오류 응답
        return str(error.reason or "응답을 읽을 수 없음")
    if isinstance(parsed, dict):
        return str(parsed.get("message") or parsed.get("msg") or parsed.get("error") or error.reason)
    return str(error.reason)
