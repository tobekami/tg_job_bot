import pytest

from classifier.llm_classifier import DEFAULT_RESPONSE, parse_llm_json


def test_plain_json():
    out = parse_llm_json('{"label": "employer", "reason": "hiring", "response": "Hi there"}')
    assert out == {"label": "employer", "reason": "hiring", "response": "Hi there"}


def test_fenced_json_with_chatter_around_it():
    raw = 'Sure! ```json\n{"label": "skip", "reason": "PH only"}\n``` hope that helps'
    assert parse_llm_json(raw)["label"] == "skip"


def test_json_buried_in_prose_without_fences():
    assert parse_llm_json('Answer: {"label": "spam", "reason": "x"} done')["label"] == "spam"


def test_employer_with_empty_response_gets_default_not_empty_string():
    # Empty string used to be sent as the DM and Telegram rejects empty messages.
    assert parse_llm_json('{"label": "employer", "reason": "r", "response": ""}')["response"] == DEFAULT_RESPONSE


def test_response_is_length_capped():
    out = parse_llm_json('{"label": "employer", "reason": "r", "response": "%s"}' % ("a" * 5000))
    assert len(out["response"]) <= 600


@pytest.mark.parametrize("raw", [None, "", "not json", '{"label": "maybe"}', '["employer"]', '{"reason": "no label"}'])
def test_garbage_returns_none(raw):
    assert parse_llm_json(raw) is None
