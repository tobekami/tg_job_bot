"""Old (git HEAD) model vs a new-style model, on the SAME held-out messages.

    python scripts/compare_models.py <old_vectorizer.pkl> <old_model.pkl> [labelled.csv]

Fairness: the new-style model is trained only on the OLDEST 80% of messages and both models are
scored on the NEWEST 20%. (The model saved in models/ saw every row, so scoring it here would be
cheating.) The old model was trained elsewhere, so every row here is unseen for it too.
The old model only knows employer/freelancer, so we compare employer-vs-rest and freelancer-vs-rest.
Labels are Haiku's, so this measures agreement with Haiku, not truth.
"""
import csv
import sys
from pathlib import Path

import joblib

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from classifier.keyword_classifier import _BARRED  # noqa: E402
from scripts.train_model import CLASSES, build  # noqa: E402


def prf(gold, pred, cls):
    tp = sum(g == cls and p == cls for g, p in zip(gold, pred))
    fp = sum(g != cls and p == cls for g, p in zip(gold, pred))
    fn = sum(g == cls and p != cls for g, p in zip(gold, pred))
    pr = f"{tp}/{tp + fp}" if tp + fp else "0/0"
    rc = f"{tp}/{tp + fn}"
    return f"precision {pr:>8s} ({tp / (tp + fp) if tp + fp else 0:4.0%})  recall {rc:>8s} ({tp / (tp + fn) if tp + fn else 0:4.0%})"


def report(title, gold, preds):
    print(f"\n=== {title} (n={len(gold)}) ===")
    for name, pred in preds.items():
        print(f"  {name}")
        for cls in ("employer", "freelancer"):
            print(f"     {cls:10s} {prf(gold, pred, cls)}")


def main(old_v, old_m, csv_path):
    with open(csv_path, encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["label"].strip().lower() in CLASSES and r["text"].strip()]
    rows.sort(key=lambda r: r["date"])
    cut = int(len(rows) * 0.8)
    train, test = rows[:cut], rows[cut:]
    new = build().fit([r["text"] for r in train], [r["label"] for r in train])
    ov, om = joblib.load(old_v), joblib.load(old_m)

    def old_argmax(texts):
        return list(om.predict(ov.transform(texts)))

    def old_conf(texts, thr=0.8):
        out = []
        for p, c in zip(om.predict_proba(ov.transform(texts)), om.classes_):
            pass
        probs = om.predict_proba(ov.transform(texts))
        for row in probs:
            i = row.argmax()
            out.append(str(om.classes_[i]) if row[i] >= thr else "unsure")
        return out

    def new_conf(texts, thr=0.8):
        probs = new.predict_proba(texts)
        return [str(new.classes_[r.argmax()]) if r.max() >= thr else "unsure" for r in probs]

    for title, subset in (("ALL newest messages", test),
                          ("only messages the barred filter lets through (what the model really sees)",
                           [r for r in test if not _BARRED.search(r["text"])])):
        texts = [r["text"] for r in subset]
        gold = [r["label"].strip().lower() for r in subset]
        report(title, gold, {
            "OLD model, argmax (how the old bot used it)": old_argmax(texts),
            "OLD model, only if >=80% sure": old_conf(texts),
            "NEW model, argmax": list(new.predict(texts)),
            "NEW model, only if >=80% sure (how the bot uses it)": new_conf(texts),
        })
        print(f"  class mix of this test set: " + ", ".join(f"{c} {gold.count(c)}" for c in CLASSES))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else ROOT / "data/exports/messages_labelled.csv")
