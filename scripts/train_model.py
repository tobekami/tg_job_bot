"""Train the TF-IDF + logistic-regression model from your labelled CSV.

    python scripts/train_model.py data/exports/messages.csv

Classes: employer | freelancer | other. Reports cross-validated results BEFORE saving,
and refuses to overwrite models/ if there is too little data.
"""
import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from classifier.keyword_classifier import _BARRED, score_message  # noqa: E402
CLASSES = ("employer", "freelancer", "other")
MIN_PER_CLASS = 25


def model_sees(text) -> bool:
    """True only for messages that reach the model at run time.

    The barred-topic filter and the keyword rules run BEFORE the model (classifier/pipeline.py), so
    those messages are never shown to it. Training on them wastes capacity on a different
    distribution (in our data ~65% of rows are barred topics, mostly chatter/Instagram ads).
    """
    return not _BARRED.search(text) and score_message(text).label == "unsure"


def load_rows(path, outer_filter=False):
    with open(path, encoding="utf-8", newline="") as f:
        rows = [(r["text"], r["label"].strip().lower()) for r in csv.DictReader(f)]
    rows = [(t, l) for t, l in rows if l in CLASSES and t.strip()]
    return [(t, l) for t, l in rows if model_sees(t)] if outer_filter else rows


def time_split_report(path, holdout=0.2):
    """Train on the OLDEST messages, test on the NEWEST `holdout` share.

    This is the question that matters for the live bot: 'trained on the past, how does it do on
    messages it has not seen yet?'. Random k-fold is more flattering because reposted ads land
    in both train and test.
    """
    with open(path, encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["label"].strip().lower() in CLASSES and r["text"].strip()]
    rows.sort(key=lambda r: r["date"])
    cut = int(len(rows) * (1 - holdout))
    train_rows, test_rows = rows[:cut], rows[cut:]
    model = build().fit([r["text"] for r in train_rows], [r["label"].strip().lower() for r in train_rows])
    gold = [r["label"].strip().lower() for r in test_rows]
    pred = model.predict([r["text"] for r in test_rows])
    print(f"\nTime split: trained on {len(train_rows)} oldest, tested on {len(test_rows)} newest "
          f"({train_rows[-1]['date'][:10]} -> {test_rows[-1]['date'][:10]})")
    print(classification_report(gold, pred, labels=list(CLASSES), zero_division=0))
    return model


def build():
    return make_pipeline(
        TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True, lowercase=True),
        LogisticRegression(max_iter=2000, class_weight="balanced"),
    )


def train(rows, model_dir=ROOT / "models", min_per_class=MIN_PER_CLASS, save=True):
    texts, labels = [r[0] for r in rows], [r[1] for r in rows]
    counts = Counter(labels)
    print(f"Labelled rows: {len(rows)}  per class: {dict(counts)}")
    short = [c for c in CLASSES if counts[c] < min_per_class]
    if short:
        raise SystemExit(f"Need at least {min_per_class} labelled rows per class; too few: {short}")

    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
    preds = cross_val_predict(build(), texts, labels, cv=folds)
    print("\n5-fold cross-validated report (each row predicted by a model that never saw it):")
    print(classification_report(labels, preds, labels=list(CLASSES), zero_division=0))

    model = build().fit(texts, labels)
    if save:
        model_dir = Path(model_dir)
        model_dir.mkdir(exist_ok=True)
        # Same two files model_classifier.py already loads.
        joblib.dump(model[0], model_dir / "tfidf_vectorizer.pkl")
        joblib.dump(model[1], model_dir / "message_classifier_model.pkl")
        import sklearn
        print(f"Saved to {model_dir} (scikit-learn {sklearn.__version__}; keep the same version when running the bot)")
    return model


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("csv", type=Path)
    ap.add_argument("--no-save", action="store_true")
    ap.add_argument("--outer-filter", action="store_true",
                    help="train ONLY on messages that get past the barred filter and the rules. "
                         "Default is all rows (owner's choice: the model sees barred topics too, "
                         "the barred filter stays a separate outside layer at run time).")
    a = ap.parse_args()
    train(load_rows(a.csv, outer_filter=a.outer_filter), save=not a.no_save)
