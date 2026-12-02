"""Offline tests: use a fake client so no API key or network is needed."""
import httpx
import pytest
from openai import APIConnectionError, AuthenticationError, RateLimitError

import chat_assistant as ca


class _Msg:
    def __init__(self, content): self.content = content
class _Choice:
    def __init__(self, content): self.message = _Msg(content)
class _Resp:
    def __init__(self, content): self.choices = [_Choice(content)]


class FakeClient:
    """Mimics client.chat.completions.create; records calls, can raise errors."""
    def __init__(self, replies=None, error=None):
        self.replies = list(replies or ["ok"])
        self.error = error
        self.calls = []
        self.chat = self
        self.completions = self

    def create(self, model, messages):
        self.calls.append(list(messages))
        if self.error:
            raise self.error
        return _Resp(self.replies.pop(0))


def _req():
    return httpx.Request("POST", "https://api.openai.com/v1/chat/completions")


def test_single_turn():
    c = FakeClient(["Paris"])
    assert ca.ask(c, "Capital of France?") == "Paris"
    assert len(c.calls[0]) == 2  # system + user only


def test_single_turn_empty_raises():
    with pytest.raises(ValueError):
        ca.ask(FakeClient(), "  ")


def test_memory_is_sent_on_second_turn():
    c = FakeClient(["Hi Aryan", "Your name is Aryan"])
    bot = ca.ChatAssistant(c)
    bot.chat("My name is Aryan")
    bot.chat("What is my name?")
    second = c.calls[1]
    assert [m["role"] for m in second] == ["system", "user", "assistant", "user"]


def test_reset_clears_memory():
    bot = ca.ChatAssistant(FakeClient(["a", "b"]))
    bot.chat("x")
    bot.reset()
    assert bot.history == []


def test_history_trimmed():
    bot = ca.ChatAssistant(FakeClient([str(i) for i in range(10)]), max_history=4)
    for i in range(10):
        bot.chat(f"q{i}")
    assert len(bot.history) <= 4


def test_empty_input_does_not_call_api():
    c = FakeClient()
    assert ca.ChatAssistant(c).chat("").startswith("[Error]")
    assert c.calls == []


def test_auth_error_handled_and_not_stored():
    err = AuthenticationError("bad", response=httpx.Response(401, request=_req()), body=None)
    bot = ca.ChatAssistant(FakeClient(error=err))
    assert "Invalid or missing API key" in bot.chat("hello")
    assert bot.history == []


def test_rate_limit_retries_then_reports(monkeypatch):
    monkeypatch.setattr(ca.time, "sleep", lambda s: None)
    err = RateLimitError("slow", response=httpx.Response(429, request=_req()), body=None)
    c = FakeClient(error=err)
    bot = ca.ChatAssistant(c, max_retries=3)
    assert "Rate limit" in bot.chat("hello")
    assert len(c.calls) == 3


def test_connection_error_handled(monkeypatch):
    monkeypatch.setattr(ca.time, "sleep", lambda s: None)
    bot = ca.ChatAssistant(FakeClient(error=APIConnectionError(request=_req())))
    assert "internet" in bot.chat("hello")


def test_missing_key_message(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setattr("dotenv.load_dotenv", lambda *a, **k: None, raising=False)
    with pytest.raises(RuntimeError):
        ca.load_api_key()
