import csv

from bot_handler import make_decision_logger
from classifier.keyword_classifier import score_message
from classifier.pipeline import Decision
from classifier.review import make_review_log, monthly_pay, qualifies

CHATTER = "LOOKING FOR EXPERIENCE CHATTERS. Payment: $15/hr + 15% of your NET sales!"


def test_monthly_pay_converts_units():
    assert monthly_pay("$15/hr") == 2400
    assert monthly_pay("We pay $1,000 weekly") == 4300
    assert monthly_pay("2k$ per month") == 2000
    assert monthly_pay("$500 bonus") == 0


def test_only_hiring_posts_with_high_pay_qualify():
    assert qualifies(CHATTER)
    assert not qualifies("I'm a chatter looking for a job, I earn $500 per day")
    assert not qualifies("Hiring chatters, $2 per hour")


def test_review_log_writes_each_post_once_and_survives_restart(tmp_path):
    path = tmp_path / "review.csv"
    assert make_review_log(path)(CHATTER, "barred:chatters")
    log = make_review_log(path)
    assert not log(CHATTER + " @other", "barred:chatters")
    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 1 and rows[0]["monthly_pay"] == "2400" and rows[0]["text"] == CHATTER


def test_decision_logger_adds_only_barred_posts_to_review(tmp_path):
    log = make_decision_logger(tmp_path / "d.csv", review_path=tmp_path / "r.csv")
    log(CHATTER, Decision("other", "model", "x"), "ignored")
    assert not (tmp_path / "r.csv").exists()
    log(CHATTER, Decision("barred", "rules", "barred:chatters"), "ignored")
    assert (tmp_path / "r.csv").exists()


def test_jailbreak_jobs_are_no_longer_barred():
    for text in ("JAILBREAK INSTAGRAM VAs WANTED, JB iPHONE",
                 "Hiring Reddit VA. Factory reset and Jailbroken iPhone required",
                 "VA Instagram, iPhone jailbreaké obligatoire",
                 "2 phones or 1 jailbroken iPhone, Threads VA team"):
        assert score_message(text).label != "barred", text


def test_other_barred_words_still_apply_to_jailbreak_posts():
    assert score_message("Hiring Filipino VAs with a jailbroken iPhone").label == "barred"
    assert score_message("Instagram VA wanted, no special phone").label == "barred"


def test_iphone_jobs_are_allowed():
    for text in ("Must own an iPhone, hiring VA", "Hiring Instagram VA, iOS phone needed"):
        assert score_message(text).label != "barred", text
