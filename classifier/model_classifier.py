"""Second pass: TF-IDF + logistic regression ("is this an employer candidate?").

Trained (scripts/train_model.py) on ALL labelled rows, barred topics included; at run time the
barred filter still runs first as a separate outside layer.
"""
from functools import lru_cache
from pathlib import Path

import joblib

MODEL_DIR = Path(__file__).resolve().parent.parent / "models"
# Chosen on a held-out set of 128 messages for the all-rows model: 37/39 employers caught with 20/89
# false alarms (0.30 gave 33/39 and 10/89). Re-tune after retraining or after a dry run.
EMPLOYER_THRESHOLD = 0.25


@lru_cache(maxsize=1)
def _load():
    vectorizer = joblib.load(MODEL_DIR / "tfidf_vectorizer.pkl")
    model = joblib.load(MODEL_DIR / "message_classifier_model.pkl")
    return vectorizer, model


def predict_proba(text) -> dict:
    """{label: probability} for every class the model knows."""
    vectorizer, model = _load()
    probs = model.predict_proba(vectorizer.transform([text or ""]))[0]
    return {str(c): float(p) for c, p in zip(model.classes_, probs)}


def classify_message_model(text, employer_threshold=EMPLOYER_THRESHOLD):
    """Returns (label, p_employer).

    Only the employer decision matters downstream: every employer candidate is re-checked by the LLM
    before a DM is sent, so a false alarm costs one LLM call while a miss is a lost lead. Hence the
    low bar. Anything else is reported as the best non-employer class (it is ignored either way).
    """
    probs = predict_proba(text)
    p_employer = probs.get("employer", 0.0)
    if p_employer >= employer_threshold:
        return "employer", p_employer
    rest = {k: v for k, v in probs.items() if k != "employer"}
    return max(rest, key=rest.get), p_employer
