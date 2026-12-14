"""Rule-based first pass: weighted, word-boundary keyword scoring.

Why not plain substring counts (the old version)? Substrings made "lead" match
"leader", "we are" match nearly everything, and the upper-case barred words
("IOS", "PH") never matched because the text was lower-cased first.
"""
import re
from dataclasses import dataclass, field

from constants.keywords import (
    ALLOWED_WITH_JAILBREAK,
    JAILBREAK_PATTERNS,
    BARRED_PATTERNS,
    EMPLOYER_PATTERNS,
    FREELANCER_PATTERNS,
    SOFT_NEGATIVE_PATTERNS,
)

MIN_SCORE = 2          # evidence needed before the rules commit to a side
MIN_MARGIN = 1.5       # winner must beat the other side by this much


def _compile(patterns):
    return re.compile(r"(?<!\w)(?:" + "|".join(patterns) + r")(?!\w)", re.IGNORECASE)


_BARRED = _compile(BARRED_PATTERNS)
_BARRED_JAILBREAK = _compile([p for p in BARRED_PATTERNS if p not in ALLOWED_WITH_JAILBREAK])
_JAILBREAK = _compile(JAILBREAK_PATTERNS)
_SOFT_NEG = _compile(SOFT_NEGATIVE_PATTERNS)
_EMPLOYER = {w: _compile(p) for w, p in EMPLOYER_PATTERNS.items()}
_FREELANCER = {w: _compile(p) for w, p in FREELANCER_PATTERNS.items()}


@dataclass
class RuleResult:
    label: str                      # employer | freelancer | barred | unsure
    confidence: float               # 0..1, share of the evidence on the winning side
    employer_score: float = 0.0
    freelancer_score: float = 0.0
    reasons: list = field(default_factory=list)


def _score(text, table):
    total, hits = 0, []
    for weight, rx in table.items():
        found = {m.group(0).lower() for m in rx.finditer(text)}
        total += weight * len(found)
        hits.extend(sorted(found))
    return total, hits


def score_message(text) -> RuleResult:
    text = text or ""
    barred = (_BARRED_JAILBREAK if _JAILBREAK.search(text) else _BARRED).search(text)
    if barred:
        return RuleResult("barred", 1.0, reasons=[f"barred:{barred.group(0).lower()}"])

    e, e_hits = _score(text, _EMPLOYER)
    f, f_hits = _score(text, _FREELANCER)
    soft = {m.group(0).lower() for m in _SOFT_NEG.finditer(text)}
    e = max(0, e - len(soft))
    reasons = [f"e:{h}" for h in e_hits] + [f"f:{h}" for h in f_hits] + [f"soft-:{h}" for h in sorted(soft)]

    total = e + f
    if e >= MIN_SCORE and e - f >= MIN_MARGIN:
        return RuleResult("employer", e / total, e, f, reasons)
    if f >= MIN_SCORE and f - e >= MIN_MARGIN:
        return RuleResult("freelancer", f / total, e, f, reasons)
    return RuleResult("unsure", 0.0, e, f, reasons)


def label_message_keywords(text) -> str:
    """Backwards-compatible: just the label."""
    return score_message(text).label


# Words a person uses when selling THEMSELVES. Tested on 71 real "rules said freelancer" posts
# (Haiku labels): with one of these present, 44/48 were freelancers and none were employers;
# without one, 12/23 were employers ("Looking for social media va please dm me").
_SELLER_CUES = re.compile(
    r"\b(?:i am|i'm|im|we are|we're|my name is)\b"
    r"|\b(?:i have|i've|my)\s+(?:\d+\+?\s*)?(?:years?|experience|portfolio|services|rates)\b"
    r"|years? of experience|\d\+? years"
    r"|available (?:for|now|to work)|open to (?:work|offers)|for hire|hire me|you've found one"
    r"|looking for (?:work|a job|clients|opportunit\w+|a (?:long|direct|team|new))"
    r"|\bi (?:help|can|will|do|offer|provide|manage|handle)\b|\bwe (?:help|handle|offer|provide|manage)\b",
    re.IGNORECASE,
)


def has_seller_cue(text) -> bool:
    return bool(_SELLER_CUES.search((text or "").replace("’", "'")))
