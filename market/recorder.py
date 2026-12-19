"""Keep every group post, in full, for studying demand. No filtering, no classifying, sends nothing.

Live posts are added as they arrive; on start, `backfill` reads what was posted while the bot was off
(the last BACKFILL_DAYS on the very first run). Sender IDs and names are not stored."""
import asyncio
import csv
import datetime
import json
from pathlib import Path

from on_start.get_last_messages import group_key, save_last_read

BACKFILL_DAYS = 30
FIELDS = ["posted", "group_id", "message_id", "text"]


class PostStore:
    def __init__(self, path, bookmarks):
        self.path, self.bookmarks_path = Path(path), Path(bookmarks)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        csv.field_size_limit(10 ** 7)
        self.seen = set()
        if self.path.exists():
            with open(self.path, encoding="utf-8", newline="") as f:
                self.seen = {(r["group_id"], r["message_id"]) for r in csv.DictReader(f)}
        try:
            self.bookmarks = json.loads(self.bookmarks_path.read_text())
        except (FileNotFoundError, json.JSONDecodeError):
            self.bookmarks = {}

    def add(self, group_id, message_id, posted, text) -> bool:
        key = (str(group_id), str(message_id))
        if not (text or "").strip() or key in self.seen:
            return False
        self.seen.add(key)
        new = not self.path.exists()
        with open(self.path, "a", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            if new:
                w.writerow(FIELDS)
            w.writerow([posted.isoformat(timespec="seconds"), *key, text])
        return True

    def _mark(self, key, message_id):
        if message_id > self.bookmarks.get(key, 0):
            self.bookmarks[key] = message_id
            save_last_read(self.bookmarks, self.bookmarks_path)


async def backfill(client, store, groups, days=BACKFILL_DAYS):
    """Read history oldest-first from each group's bookmark (or `days` ago)."""
    since = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)
    total = 0
    for group in groups:
        key = group_key(group)
        last = store.bookmarks.get(key)
        where = {"min_id": last} if last else {"offset_date": since}
        newest, added = last or 0, 0
        try:
            async for m in client.iter_messages(group, reverse=True, **where):
                added += store.add(key, m.id, m.date, m.message)
                newest = m.id
                if added and added % 500 == 0:
                    store._mark(key, newest)
            store._mark(key, newest)
        except Exception as e:
            print(f"⚠️ Could not read history of {key}: {type(e).__name__} - {e}")
        total += added
        print(f"🗄️ {key}: stored {added} posts from history")
    print(f"🗄️ History catch-up done: {total} posts stored")
    return total


async def keep_backfilled(client, store, groups, every=3600):
    """Sweep history again and again: live updates can be lost while the laptop sleeps. Only the sweep
    moves bookmarks, so a live post can never jump one past a gap."""
    while True:
        await backfill(client, store, groups)
        await asyncio.sleep(every)
