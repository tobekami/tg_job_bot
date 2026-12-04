import pytest

from classifier import llm_classifier as llm


def test_retries_transient_errors_then_succeeds():
    calls, naps = [], []

    def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise RuntimeError("503 UNAVAILABLE: high demand")
        return "ok"
    assert llm.call_with_retry(flaky, sleep=naps.append) == "ok"
    assert len(calls) == 3 and naps == [2.0, 4.0]


def test_does_not_retry_permanent_errors():
    calls = []

    def dead():
        calls.append(1)
        raise RuntimeError("404 NOT_FOUND model retired")
    with pytest.raises(RuntimeError):
        llm.call_with_retry(dead, sleep=lambda s: None)
    assert len(calls) == 1


async def test_openrouter_without_key_is_skipped_quietly(monkeypatch):
    monkeypatch.setattr(llm, "open_router_api_key", None)
    assert await llm.classify_with_openrouter("hiring a VA") is None
