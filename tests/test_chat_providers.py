from datetime import datetime, timezone
from email.utils import format_datetime
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import requests

from src import chat_providers as chat


@pytest.fixture(autouse=True)
def isolated_configuration(monkeypatch):
    for name in ("CHAT_PROVIDER_ORDER", "GEMINI_CHAT_API_KEY", "MISTRAL_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    for provider in chat.ENDPOINTS:
        for suffix in ("_CHAT_API_KEYS", "_CHAT_MODEL"):
            monkeypatch.delenv(provider.upper() + suffix, raising=False)


def response(status=200, *, text="Helpful reply", finish="stop", retry=None):
    result = Mock(status_code=status, headers={"Retry-After": retry} if retry else {}, text=text)
    result.json.return_value = {"choices": [{"message": {"content": text}, "finish_reason": finish}]}
    return result


def test_rate_limited_key_recovers_after_retry_after(monkeypatch, caplog):
    monkeypatch.setenv("GROQ_CHAT_API_KEYS", "test-first,\n test-backup,test-first")
    now = 1000
    monkeypatch.setattr(chat, "time", SimpleNamespace(monotonic=lambda: now, time=lambda: now))
    reset = format_datetime(datetime.fromtimestamp(now + 60, timezone.utc), usegmt=True)
    post = Mock(side_effect=[response(429, retry=reset), response(), response(), response()])
    monkeypatch.setattr(chat.requests, "post", post)
    pool = chat.ChatProviders(groq_key="test-first")
    assert len(pool.targets) == 2
    for now in (1000, 1059, 1060):
        assert pool.reply("Explain a grant")[0] == "Helpful reply"
    assert [call.kwargs["headers"]["Authorization"] for call in post.call_args_list] == [
        "Bearer test-first", "Bearer test-backup", "Bearer test-backup", "Bearer test-first"]
    assert "test-first" not in caplog.text and "test-backup" not in repr(pool.targets)


@pytest.mark.parametrize("failed", [
    response(429, retry="30"), response(401), response(402), response(503), requests.Timeout(),
    response(text=""), response(text="partial", finish="length"), response(413),
])
def test_switches_carrier_on_failure_and_keeps_context(monkeypatch, failed):
    monkeypatch.setenv("CHAT_PROVIDER_ORDER", "gemini,mistral")
    monkeypatch.setenv("GEMINI_CHAT_API_KEYS", "first,extra")
    monkeypatch.setenv("MISTRAL_CHAT_API_KEYS", "backup")
    post = Mock(side_effect=[failed, response()])
    monkeypatch.setattr(chat.requests, "post", post)
    pool = chat.ChatProviders()
    assert pool.reply("Follow-up with context") == ("Helpful reply", "Mistral (mistral-small-latest)")
    first, second = post.call_args_list
    assert [first.args[0], second.args[0]] == [chat.ENDPOINTS["gemini"], chat.ENDPOINTS["mistral"]]
    assert first.kwargs["json"]["messages"] == second.kwargs["json"]["messages"]
    assert second.kwargs["headers"]["Authorization"] == "Bearer backup"


def test_invalid_gemini_credential_400_tries_another_key(monkeypatch):
    monkeypatch.setenv("GEMINI_CHAT_API_KEYS", "invalid,working")
    post = Mock(side_effect=[response(400, text='{"reason":"API_KEY_INVALID"}'), response()])
    monkeypatch.setattr(chat.requests, "post", post)
    assert chat.ChatProviders().reply("question")[1].startswith("Gemini (")
    assert post.call_args.kwargs["headers"]["Authorization"] == "Bearer working"


def test_outage_pauses_carrier_and_returns_local_control(monkeypatch):
    monkeypatch.setenv("GROQ_CHAT_API_KEYS", "one,two")
    monkeypatch.setenv("MISTRAL_CHAT_API_KEYS", "three")
    post = Mock(side_effect=[response(503), response(401)])
    monkeypatch.setattr(chat.requests, "post", post)
    pool = chat.ChatProviders()
    assert pool.reply("question") == pool.reply("next question") == (None, "Unavailable")
    assert post.call_count == 2


def test_request_budget_returns_control_before_starting_another_call(monkeypatch):
    monkeypatch.setenv("GROQ_CHAT_API_KEYS", "one,two")
    now = 1000
    monkeypatch.setattr(chat, "time", SimpleNamespace(monotonic=lambda: now))
    def slow_request(*args, **kwargs):
        nonlocal now
        assert kwargs["timeout"].total <= 7
        now += 20
        return response(429)
    post = Mock(side_effect=slow_request)
    monkeypatch.setattr(chat.requests, "post", post)
    assert chat.ChatProviders().reply("question") == (None, "Unavailable")
    assert post.call_count == 1
