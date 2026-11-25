"""Supabase 어댑터 시험용 가짜 HTTP. 요청을 기록하고, (메서드, 경로 일부)로 정해 둔 응답을 돌려준다."""

import io
import json
import urllib.error
import urllib.parse

SECRET = "sb_secret_fake"
URL = "https://proj.supabase.co"


class Routes:
    def __init__(self, routes: list[tuple[str, str, object]]) -> None:
        self.routes, self.requests = routes, []

    def __call__(self, request) -> bytes:
        self.requests.append(request)
        path = urllib.parse.urlsplit(request.full_url).path
        for method, fragment, reply in self.routes:
            if request.get_method() == method and fragment in path:
                if isinstance(reply, int):
                    raise urllib.error.HTTPError(request.full_url, reply, "error", {}, io.BytesIO(b'{"message":"boom"}'))
                if isinstance(reply, bytes):
                    return reply
                return json.dumps(reply).encode("utf-8") if reply is not None else b""
        raise AssertionError(f"예상하지 않은 요청: {request.get_method()} {path}")

    def sent(self, method: str, fragment: str) -> list:
        return [r for r in self.requests if r.get_method() == method and fragment in urllib.parse.urlsplit(r.full_url).path]


def body_of(request) -> object:
    return json.loads(request.data)


def headers_of(request) -> dict[str, str]:
    return {k.lower(): v for k, v in request.header_items()}


def query_of(request) -> dict[str, list[str]]:
    return urllib.parse.parse_qs(urllib.parse.urlsplit(request.full_url).query)
