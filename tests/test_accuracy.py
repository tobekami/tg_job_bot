"""Regression guard on the labelled set (see its honesty caveat). Not a production accuracy claim."""
import re

from scripts.eval_classifier import pitches, predict
from classifier.keyword_classifier import _BARRED
from tests.labelled_messages import LABELLED


def test_overall_accuracy_floor():
    right = sum(predict(t) == g for t, g in LABELLED)
    assert right / len(LABELLED) >= 0.90, f"{right}/{len(LABELLED)}"


def test_never_calls_chatter_or_barred_an_employer():
    wrong = [t for t, g in LABELLED if g == "other" and predict(t) == "employer"]
    assert wrong == []


def test_real_pitches_as_written_are_never_employer_candidates():
    for text in pitches():
        assert predict(text) != "employer"


def test_masked_pitches_candidate_rate_is_capped():
    """With the barred words masked out, the model's low 0.30 bar flags some of the owner's own
    pitches as employer CANDIDATES (4/12 on 2026-12-04). The LLM stage vetoes freelancers, so this is
    an LLM-cost issue, not a wrong DM. Cap it so a worse model or threshold shows up here."""
    flagged = sum(predict(_BARRED.sub("social media", t)) == "employer" for t in pitches())
    assert flagged <= 5, f"{flagged}/12"
