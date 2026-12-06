"""The verdict must be repeatable (only the DM wording may vary), and bursts must queue, not fail."""
import json

import pytest

from classifier import llm_classifier as llm


@pytest.fixture(autouse=True)
def fast_clean_queue(monkeypatch):
    llm._verdicts.clear()
    llm._reset_queue()
    monkeypatch.setattr(llm, "MAX_WAIT", 0.02)
    monkeypatch.setattr(llm, "MIN_CALL_GAP", 0.0)
    monkeypatch.setattr(llm, "COOLDOWN", 0.02)
    monkeypatch.setattr(llm, "open_router_api_key", None)

    async def no_dm(m):
        return "Hey!"
    monkeypatch.setattr(llm, "write_dm", no_dm)
    yield
    llm._verdicts.clear()
    llm._reset_queue()


def reply(labels):
    return json.dumps([{"id": i, "label": lab, "reason": "r"} for i, lab in enumerate(labels)])


def fake_google(monkeypatch, handler):
    calls = []

    def _fake(system, contents, temperature, max_tokens, json_mode):
        calls.append((system, contents, temperature))
        return handler(contents, len(calls))
    monkeypatch.setattr(llm, "_google_text_sync", _fake)
    return calls


def items(contents):
    return json.loads(contents.split("Messages:\n", 1)[1])


def test_classification_is_temperature_zero_with_fixed_seed():
    assert llm.CLASSIFY_TEMPERATURE == 0.0
    assert llm.DM_TEMPERATURE > 0.0
    assert isinstance(llm.SEED, int)


def test_parse_batch_handles_fences_missing_and_bad_entries():
    raw = '```json\n[{"id":0,"label":"employer","reason":"x"},{"id":1,"label":"nonsense"},{"id":5,"label":"skip"}]\n```'
    out = llm.parse_batch_json(raw, 3)
    assert list(out) == [0] and out[0]["label"] == "employer"
    assert llm.parse_batch_json("not json", 3) == {}


async def test_classify_uses_temperature_zero(monkeypatch):
    calls = fake_google(monkeypatch, lambda c, n: reply(["employer"]))
    result = await llm.classify_with_google("Need posting VA")
    assert result["label"] == "employer"
    assert calls[0][0] is llm.SYSTEM_PROMPT and calls[0][2] == 0.0


async def test_eight_messages_go_in_one_call(monkeypatch):
    import asyncio
    calls = fake_google(monkeypatch, lambda c, n: reply(["employer"] * len(items(c))))
    results = await asyncio.gather(*[llm.classify_message_llm(f"Need VA number {i} please") for i in range(8)])
    assert len(calls) == 1 and len(items(calls[0][1])) == 8
    assert all(r["label"] == "employer" for r in results)


async def test_nine_messages_split_into_two_calls(monkeypatch):
    import asyncio
    calls = fake_google(monkeypatch, lambda c, n: reply(["skip"] * len(items(c))))
    await asyncio.gather(*[llm.classify_message_llm(f"Looking for a VA {i}") for i in range(9)])
    assert [len(items(c[1])) for c in calls] == [8, 1]


async def test_each_message_gets_its_own_verdict_by_id(monkeypatch):
    import asyncio
    fake_google(monkeypatch, lambda c, n: reply([("employer" if "VA" in m["text"] else "spam") for m in items(c)]))
    a, b = await asyncio.gather(llm.classify_message_llm("Hiring a VA now"),
                                llm.classify_message_llm("make gmail accounts $1 each"))
    assert (a["label"], b["label"]) == ("employer", "spam")


async def test_failed_call_is_queued_again_not_dropped(monkeypatch):
    def handler(c, n):
        if n == 1:
            raise RuntimeError("429 RESOURCE_EXHAUSTED retry in 1s")
        return reply(["employer"] * len(items(c)))
    calls = fake_google(monkeypatch, handler)
    r = await llm.classify_message_llm("Hiring a VA now")
    assert r["label"] == "employer" and len(calls) == 2


async def test_gives_up_as_unclear_after_max_requeues(monkeypatch):
    def handler(c, n):
        raise RuntimeError("503 UNAVAILABLE")
    calls = fake_google(monkeypatch, handler)
    r = await llm.classify_message_llm("Hiring a VA now")
    assert r["label"] == "unclear" and len(calls) == llm.MAX_REQUEUES
    # and the outage is not remembered
    assert llm._norm("Hiring a VA now") not in llm._verdicts


async def test_message_missing_from_reply_is_retried(monkeypatch):
    import asyncio

    def handler(c, n):
        its = items(c)
        if n == 1:
            return json.dumps([{"id": 0, "label": "employer", "reason": "r"}])  # id 1 missing
        return reply(["skip"] * len(its))
    calls = fake_google(monkeypatch, handler)
    a, b = await asyncio.gather(llm.classify_message_llm("Hiring a VA now"), llm.classify_message_llm("casino jobs"))
    assert (a["label"], b["label"]) == ("employer", "skip") and len(calls) == 2


async def test_same_text_gets_same_verdict_even_if_llm_would_flip(monkeypatch):
    answers = iter([reply(["skip"]), reply(["employer"])])
    fake_google(monkeypatch, lambda c, n: next(answers))
    first = await llm.classify_message_llm("Need graphic designer.  High salary")
    second = await llm.classify_message_llm("need graphic designer. high   salary")
    assert first["label"] == second["label"] == "skip"


async def test_duplicate_messages_in_flight_share_one_slot(monkeypatch):
    import asyncio
    calls = fake_google(monkeypatch, lambda c, n: reply(["employer"] * len(items(c))))
    await asyncio.gather(*[llm.classify_message_llm("Reddit Posters Wanted") for _ in range(5)])
    assert len(items(calls[0][1])) == 1 and len(calls) == 1


async def test_retry_honours_the_wait_gemini_asks_for():
    naps, n = [], []

    def flaky():
        n.append(1)
        if len(n) == 1:
            raise RuntimeError("429 RESOURCE_EXHAUSTED. Please retry in 18.89s.")
        return "ok"
    assert llm.call_with_retry(flaky, sleep=naps.append) == "ok"
    assert naps == [pytest.approx(19.89)]


async def test_dm_is_written_separately_and_only_for_employers(monkeypatch):
    dm_calls = []

    async def fake_dm(m):
        dm_calls.append(m)
        return "Hey! Applying, keyword: banana"
    monkeypatch.setattr(llm, "write_dm", fake_dm)
    fake_google(monkeypatch, lambda c, n: reply(["employer" if "banana" in m["text"] else "spam" for m in items(c)]))
    r = await llm.classify_message_llm("Hiring VA, include the word banana")
    assert r["response"] == "Hey! Applying, keyword: banana"
    r = await llm.classify_message_llm("Create Gmail accounts $0.8 each")
    assert r["response"] == "" and len(dm_calls) == 1


async def test_dm_falls_back_to_default_when_llm_down(monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("503 UNAVAILABLE")
    monkeypatch.setattr(llm, "_google_text_sync", boom)
    monkeypatch.undo()  # restore real write_dm; keep the cleanup fixture's state sane
    monkeypatch.setattr(llm, "_google_text_sync", boom)
    monkeypatch.setattr(llm, "open_router_api_key", None)
    monkeypatch.setattr(llm, "MIN_CALL_GAP", 0.0)
    assert await llm.write_dm("Hiring VA") == llm.DEFAULT_RESPONSE
