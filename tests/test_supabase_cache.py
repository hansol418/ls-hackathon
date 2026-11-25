"""성적서 시험 항목 저장소(Supabase). 네트워크 없이 가짜 HTTP로 요청 모양과 오류 처리를 본다."""

import json
import logging
import urllib.error
import urllib.parse

import pytest

from engine.adapters.ai_factory import build_test_cache
from engine.adapters.supabase_cache import SupabaseTestItemCache
from engine.adapters.test_item_cache import FileTestItemCache, item_to_json
from tests.test_test_item_cache import ITEM

SECRET = "sb_secret_fake"


class FakeHttp:
    def __init__(self, reply: object = None, error: Exception | None = None) -> None:
        self.reply, self.error, self.requests = reply, error, []

    def __call__(self, request) -> bytes:
        self.requests.append(request)
        if self.error:
            raise self.error
        return json.dumps(self.reply).encode("utf-8")


def make_cache(http: FakeHttp) -> SupabaseTestItemCache:
    return SupabaseTestItemCache("https://proj.supabase.co/", SECRET, http)


def test_get_returns_stored_items_and_queries_by_key():
    http = FakeHttp([{"items": [item_to_json(ITEM)]}])
    assert make_cache(http).get("abc|claude:x@low|0.4.0") == [ITEM]
    request = http.requests[0]
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(request.full_url).query)
    assert request.full_url.startswith("https://proj.supabase.co/rest/v1/test_item_extractions?")
    assert query["cache_key"] == ["eq.abc|claude:x@low|0.4.0"]
    assert request.get_method() == "GET"


def test_secret_key_goes_only_in_apikey_header():
    http = FakeHttp([])
    make_cache(http).get("k")
    headers = {k.lower(): v for k, v in http.requests[0].header_items()}
    assert headers["apikey"] == SECRET
    assert "authorization" not in headers


def test_unknown_key_is_none():
    assert make_cache(FakeHttp([])).get("nope") is None


def test_broken_row_is_treated_as_missing():
    assert make_cache(FakeHttp([{"items": [{"source": {}}]}])).get("k") is None


def test_network_error_on_get_is_logged_without_secret_and_treated_as_missing(caplog):
    http = FakeHttp(error=urllib.error.URLError("timed out"))
    with caplog.at_level(logging.WARNING):
        assert make_cache(http).get("k") is None
    assert "test_item_extractions" in caplog.text
    assert SECRET not in caplog.text


def test_put_upserts_items_as_json():
    http = FakeHttp([])
    make_cache(http).put("k", [ITEM])
    request = http.requests[0]
    headers = {k.lower(): v for k, v in request.header_items()}
    assert request.get_method() == "POST"
    assert "resolution=merge-duplicates" in headers["prefer"]
    assert json.loads(request.data) == {"cache_key": "k", "items": [item_to_json(ITEM)]}


def test_put_failure_is_logged_and_does_not_stop_analysis(caplog):
    http = FakeHttp(error=urllib.error.HTTPError("u", 500, "boom", None, None))
    with caplog.at_level(logging.WARNING):
        make_cache(http).put("k", [ITEM])
    assert "500" in caplog.text and SECRET not in caplog.text


def test_factory_uses_supabase_when_both_settings_exist(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://proj.supabase.co")
    monkeypatch.setenv("SUPABASE_SECRET_KEY", SECRET)
    assert isinstance(build_test_cache(), SupabaseTestItemCache)


@pytest.mark.parametrize("missing", ["SUPABASE_URL", "SUPABASE_SECRET_KEY"])
def test_factory_falls_back_to_file_cache_when_a_setting_is_missing(monkeypatch, tmp_path, missing):
    monkeypatch.setenv("SUPABASE_URL", "https://proj.supabase.co")
    monkeypatch.setenv("SUPABASE_SECRET_KEY", SECRET)
    monkeypatch.setenv(missing, "")
    monkeypatch.setenv("ENGINE_CACHE_DIR", str(tmp_path))
    assert isinstance(build_test_cache(), FileTestItemCache)


def test_factory_strips_pasted_whitespace_from_supabase_settings(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", " https://proj.supabase.co\n")
    monkeypatch.setenv("SUPABASE_SECRET_KEY", f"{SECRET}\n")
    cache = build_test_cache()
    assert cache.endpoint == "https://proj.supabase.co/rest/v1/test_item_extractions"
    assert cache._headers["apikey"] == SECRET
