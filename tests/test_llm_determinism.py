"""The verdict must be repeatable; only the DM wording may vary."""
import pytest

from classifier import llm_classifier as llm


@pytest.fixture(autouse=True)
def clean_cache():
    llm._verdicts.clear()
    yield
    llm._verdicts.clear()


def test_classification_is_temperature_zero_with_fixed_seed():
    assert llm.CLASSIFY_TEMPERATURE == 0.0
    assert llm.DM_TEMPERATURE > 0.0
    assert isinstance(llm.SEED, int)


async def test_classify_calls_use_temperature_zero(monkeypatch):
    seen = []

    def fake_google(system, message, temperature, max_tokens, json_mode):
        seen.append((system is llm.SYSTEM_PROMPT, temperature))
        return '{"label": "employer", "reason": "hiring VA"}'
    monkeypatch.setattr(llm, "_google_text_sync", fake_google)
    result = await llm.classify_with_google("Need posting VA")
    assert result["label"] == "employer"
    assert seen == [(True, 0.0)]


async def test_same_text_gets_same_verdict_even_if_llm_would_flip(monkeypatch):
    answers = iter(['{"label": "skip", "reason": "x"}', '{"label": "employer", "reason": "y"}'])
    monkeypatch.setattr(llm, "_google_text_sync", lambda *a, **k: next(answers))
    first = await llm.classify_message_llm("Need graphic designer.  High salary")
    second = await llm.classify_message_llm("need graphic designer. high   salary")
    assert first["label"] == second["label"] == "skip"


async def test_outage_is_not_cached(monkeypatch):
    monkeypatch.setattr(llm, "_google_text_sync", lambda *a, **k: None)
    monkeypatch.setattr(llm, "open_router_api_key", None)
    assert (await llm.classify_message_llm("Need VA"))["label"] == "unclear"
    monkeypatch.setattr(llm, "_google_text_sync", lambda *a, **k: '{"label": "employer", "reason": "ok"}')

    async def no_dm(m):
        return "Hey!"
    monkeypatch.setattr(llm, "write_dm", no_dm)
    assert (await llm.classify_message_llm("Need VA"))["label"] == "employer"


async def test_dm_is_written_separately_and_only_for_employers(monkeypatch):
    dm_calls = []

    async def fake_dm(m):
        dm_calls.append(m)
        return "Hey! Applying, keyword: banana"
    monkeypatch.setattr(llm, "write_dm", fake_dm)
    monkeypatch.setattr(llm, "_google_text_sync", lambda *a, **k: '{"label": "employer", "reason": "ok"}')
    r = await llm.classify_message_llm("Hiring VA, include the word banana")
    assert r["response"] == "Hey! Applying, keyword: banana"
    monkeypatch.setattr(llm, "_google_text_sync", lambda *a, **k: '{"label": "spam", "reason": "scam"}')
    r = await llm.classify_message_llm("Create Gmail accounts $0.8 each")
    assert r["response"] == "" and len(dm_calls) == 1


async def test_dm_falls_back_to_default_when_llm_down(monkeypatch):
    monkeypatch.setattr(llm, "_google_text_sync", lambda *a, **k: None)
    monkeypatch.setattr(llm, "open_router_api_key", None)
    assert await llm.write_dm("Hiring VA") == llm.DEFAULT_RESPONSE
