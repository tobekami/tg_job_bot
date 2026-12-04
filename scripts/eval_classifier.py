"""Score the rules+model stage (no LLM, no network) on tests/labelled_messages.py
plus the owner's real pitches (data/pitches.txt, all freelancer-style posts).

    python scripts/eval_classifier.py
"""
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from classifier.keyword_classifier import score_message  # noqa: E402
from classifier.model_classifier import classify_message_model  # noqa: E402
from tests.labelled_messages import LABELLED  # noqa: E402


def predict(text):
    """Collapse the pipeline's pre-LLM output to employer | freelancer | other."""
    rules = score_message(text)
    label = rules.label
    if label == "unsure":
        label, _ = classify_message_model(text)
    return label if label in ("employer", "freelancer") else "other"


def pitches():
    raw = (ROOT / "data" / "pitches.txt").read_text(encoding="utf-8")
    return [p.strip() for p in raw.split("---") if p.strip()]


def report(name, rows):
    cm = Counter((gold, pred) for _, gold, pred in rows)
    print(f"\n== {name} (n={len(rows)}) ==")
    correct = sum(v for (g, p), v in cm.items() if g == p)
    print(f"accuracy: {correct}/{len(rows)} = {correct / len(rows):.0%}")
    for cls in ("employer", "freelancer", "other"):
        tp = cm[(cls, cls)]
        fn = sum(v for (g, p), v in cm.items() if g == cls and p != cls)
        fp = sum(v for (g, p), v in cm.items() if p == cls and g != cls)
        print(f"  {cls:10s} recall {tp}/{tp + fn}   precision {tp}/{tp + fp}")
    return rows


if __name__ == "__main__":
    rows = [(t, g, predict(t)) for t, g in LABELLED]
    report("hand-written labelled set", rows)
    from classifier.keyword_classifier import _BARRED
    ps = pitches()
    masked = [_BARRED.sub("social media", t) for t in ps]
    for name, texts in (("owner's real pitches, as written", ps), ("owner's real pitches, barred words masked", masked)):
        preds = Counter(predict(t) for t in texts)
        print(f"\n== {name} (n={len(texts)}) ==  predicted: {dict(preds)}  <- 'employer' here is a false positive")
    bad = [(g, p, t[:70]) for t, g, p in rows if g != p]
    print("\nMisses on the labelled set:")
    for g, p, t in bad:
        print(f"  gold={g:10s} pred={p:10s} | {t}")
