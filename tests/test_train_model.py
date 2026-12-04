import csv

import pytest

from scripts.train_model import load_rows, train
from tests.labelled_messages import EMPLOYER, FREELANCER, OTHER


def _rows():
    # tiny synthetic corpus: each message repeated so every class clears the minimum
    return [(t, "employer") for t in EMPLOYER] * 2 + [(t, "freelancer") for t in FREELANCER] * 2 + \
           [(t, "other") for t in OTHER] * 3


def test_trains_saves_and_is_loadable_with_three_classes(tmp_path):
    train(_rows(), model_dir=tmp_path, min_per_class=10)
    import joblib
    assert set(joblib.load(tmp_path / "message_classifier_model.pkl").classes_) == {"employer", "freelancer", "other"}


def test_refuses_when_a_class_is_too_small(tmp_path):
    with pytest.raises(SystemExit):
        train([("x" * 30, "employer")] * 3, model_dir=tmp_path)
    assert not list(tmp_path.iterdir())          # nothing overwritten


def test_load_rows_ignores_blank_and_invalid_labels(tmp_path):
    p = tmp_path / "m.csv"
    with open(p, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["group_id", "message_id", "date", "text", "guess", "label"])
        w.writerow(["1", "1", "d", "hiring a va now", "employer", "Employer"])
        w.writerow(["1", "2", "d", "no label yet", "other", ""])
        w.writerow(["1", "3", "d", "typo label", "other", "emploer"])
    assert load_rows(p) == [("hiring a va now", "employer")]
