import pytest

from classifier.keyword_classifier import label_message_keywords, score_message


@pytest.mark.parametrize("text", [
    "Join our hackathon this weekend",     # old substring "hack" matched "hackathon"
    "Photography threading needle",        # no bare 'thread' word
])
def test_word_boundaries_prevent_substring_hits(text):
    assert label_message_keywords(text) != "barred"


@pytest.mark.parametrize("text", [
    "Looking for IOS developers",          # upper-case barred words used to be dead
    "Need a VA, PH only",
    "Hiring for Instagram growth",
])
def test_barred_is_case_insensitive(text):
    assert label_message_keywords(text) == "barred"


def test_employer_needs_enough_evidence():
    assert label_message_keywords("we need a dev") != "employer"   # one weak-ish hit
    assert label_message_keywords("We're hiring a VA. Salary $400/month. DM to apply") == "employer"


def test_freelancer_ad_that_starts_with_need_a_is_not_employer():
    text = "Need a Virtual Assistant who gets real results? Hire me, see my portfolio. My rate is $5/hr."
    assert label_message_keywords(text) == "freelancer"


def test_soft_negative_reduces_employer_score():
    plain = score_message("We're hiring a VA. Salary $400/month.")
    soft = score_message("We're hiring a VA. Salary $400/month. Don't DM me twice.")
    assert soft.employer_score == plain.employer_score - 1


def test_none_and_empty_do_not_crash():
    assert label_message_keywords(None) == "unsure"
    assert label_message_keywords("") == "unsure"


def test_reasons_explain_the_decision():
    result = score_message("Now hiring! Salary $5/hr. DM to apply")
    assert result.label == "employer" and any(r.startswith("e:") for r in result.reasons)
