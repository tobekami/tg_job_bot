"""Barred posts that state high pay go on a list for the owner to read. Nobody is ever DMed from it.

Pay is whatever the poster CLAIMS; nothing here says a post is real."""
import csv
import datetime
import re
from pathlib import Path

MIN_MONTHLY_PAY = 1000
MAX_MONTHLY_PAY = 20000  # above this it is almost always an income brag or an agency pitch

_HIRE = re.compile(r"hiring|looking for|we need|i need|need(?:ed)?\b|wanted|recruit|vacanc|open role|"
                   r"join (?:our|the) team|apply|требу|ищем|набор|recrut|cherch", re.I)
_MONEY = re.compile(r"(?:(\$|€|£|usd|eur)\s?(\d[\d,.]*)\s?(k)?|(\d[\d,.]*)\s?(k)?\s?(\$|€|£|usd|eur))", re.I)
_UNITS = [(r"(?:/|per|a|each|every)\s?(?:hour|hr|h)\b|hourly|/h\b", 160),
          (r"(?:/|per|a|each)\s?day|daily|per shift|/day", 22),
          (r"(?:/|per|a|each)\s?week|weekly|/wk", 4.3),
          (r"(?:/|per|a|each)\s?month|monthly|/mo\b|salary", 1)]
# people advertising themselves, and agencies pitching models
_SELF = re.compile(r"\b(?:i am|i'm|i’m|im|my name|hire me|looking for (?:a )?(?:job|work|agency|new role|opportunit)|"
                   r"i've been|i have been|i earn|i can work|available (?:for|now))\b|80\+ models|potential|"
                   r"partners at|rev share|your model|new pages", re.I)
_JUNK = re.compile(r"gmail|casino|ashley|crypto purchas|nude|streamer|webcam|escort|courier|security staff|"
                   r"police|telemarket|captcha", re.I)


def monthly_pay(text) -> float:
    """Highest stated pay in the text, converted to a rough monthly figure (0 if none has a unit)."""
    best = 0.0
    for m in _MONEY.finditer(text or ""):
        raw, k = m.group(2) or m.group(4), m.group(3) or m.group(5)
        try:
            value = float(raw.replace(",", "").rstrip("."))
        except ValueError:
            continue
        if k:
            value *= 1000
        window = text[max(0, m.start() - 25): m.end() + 40]
        for pattern, per_month in _UNITS:
            if re.search(pattern, window, re.I):
                best = max(best, value * per_month)
                break
    return best


def qualifies(text) -> bool:
    text = text or ""
    if not _HIRE.search(text) or _SELF.search(text) or _JUNK.search(text):
        return False
    return MIN_MONTHLY_PAY <= monthly_pay(text) <= MAX_MONTHLY_PAY


def _key(text) -> str:
    # Reposts often change only a handle or an emoji, so compare the first letters only.
    text = re.sub(r"@\w+|https?://\S+", "", (text or "").lower())
    return re.sub(r"\W+", "", text)[:80]


def make_review_log(path):
    """Append each new qualifying post once: time, rough monthly pay, why it was barred, full text."""
    path = Path(path)
    seen = set()
    if path.exists():
        with open(path, encoding="utf-8", newline="") as f:
            seen = {_key(row["text"]) for row in csv.DictReader(f)}

    def log(text, reason):
        if _key(text) in seen or not qualifies(text):
            return False
        seen.add(_key(text))
        path.parent.mkdir(parents=True, exist_ok=True)
        new = not path.exists()
        with open(path, "a", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["time", "monthly_pay", "barred_for", "text"])
            w.writerow([datetime.datetime.now().isoformat(timespec="seconds"), int(monthly_pay(text)), reason, text])
        return True

    return log
