"""배포 환경변수에 붙여 넣다 들어간 줄바꿈·공백 때문에 AI 호출이 '연결 실패'로 끝나지 않게 한다(2026-11-25 배포 실측)."""

import pytest

from engine.adapters.ai_factory import build_asker
from engine.adapters.env_settings import SettingMissing


@pytest.fixture
def ai_settings(monkeypatch):
    monkeypatch.setenv("CLAUDE_MODEL", "claude-opus-5-5")
    monkeypatch.setenv("CLAUDE_EFFORT", "low")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.8-flash")
    return monkeypatch


def test_api_keys_are_stripped_before_reaching_the_clients(ai_settings):
    ai_settings.setenv("ANTHROPIC_API_KEY", "sk-ant-fake\n")
    ai_settings.setenv("GEMINI_API_KEY", " gemini-fake ")
    asker = build_asker()
    assert asker.primary.client.api_key == "sk-ant-fake"
    assert asker.secondary.client._api_client.api_key == "gemini-fake"


def test_missing_claude_key_is_a_setting_error_with_a_hint(ai_settings):
    ai_settings.setenv("ANTHROPIC_API_KEY", "  ")
    with pytest.raises(SettingMissing, match="ANTHROPIC_API_KEY"):
        build_asker()
