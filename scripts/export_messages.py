"""Read recent messages from your monitored groups into a CSV you can label. READ-ONLY: sends nothing.

    python scripts/export_messages.py --per-group 400

Writes data/exports/messages.csv with columns: group_id, message_id, date, text, guess, label
  guess = what the CURRENT pipeline's rules+model think (to speed you up)
  label = YOU fill this in: employer | freelancer | other   (leave blank to skip a row)
Sender IDs/names are deliberately NOT saved.
"""
import argparse
import asyncio
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from telethon import TelegramClient  # noqa: E402

from classifier.keyword_classifier import score_message  # noqa: E402
from classifier.model_classifier import classify_message_model  # noqa: E402
from config import require_telegram_credentials, session_name  # noqa: E402
from constants.keywords import GROUPS  # noqa: E402

MIN_CHARS = 20


def guess(text):
    label = score_message(text).label
    if label == "unsure":
        label, _ = classify_message_model(text)
    return label if label in ("employer", "freelancer") else "other"


async def main(per_group, out):
    api_id, api_hash = require_telegram_credentials()
    seen, rows = set(), []
    async with TelegramClient(session_name, api_id, api_hash) as client:
        me = (await client.get_me()).id
        for group in GROUPS:
            n = 0
            try:
                async for m in client.iter_messages(group, limit=per_group):
                    text = (m.message or "").strip()
                    if len(text) < MIN_CHARS or m.sender_id == me or text in seen:
                        continue
                    seen.add(text)
                    rows.append([str(group), m.id, m.date.isoformat(), text, guess(text), ""])
                    n += 1
            except Exception as e:
                print(f"⚠️ Could not read {group}: {e}")
            print(f"{group}: kept {n} messages")
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["group_id", "message_id", "date", "text", "guess", "label"])
        w.writerows(rows)
    print(f"Wrote {len(rows)} unique messages to {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-group", type=int, default=400)
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "exports" / "messages.csv")
    a = ap.parse_args()
    asyncio.run(main(a.per_group, a.out))
