import asyncio
import csv
import datetime
from types import SimpleNamespace

from market.recorder import PostStore, backfill

NOW = datetime.datetime(2026, 12, 19, tzinfo=datetime.timezone.utc)


class History:
    def __init__(self, ids):
        self.ids, self.calls = ids, []

    async def iter_messages(self, group, reverse=False, min_id=0, offset_date=None):
        self.calls.append((min_id, offset_date))
        for i in self.ids:
            if i > min_id:
                yield SimpleNamespace(id=i, date=NOW, message=f"post {i}" if i != 2 else "")


def store(tmp_path):
    return PostStore(tmp_path / "posts.csv", tmp_path / "marks.json")


def rows(tmp_path):
    with open(tmp_path / "posts.csv", encoding="utf-8", newline="") as f:
        return [r["message_id"] for r in csv.DictReader(f)]


def test_backfill_resumes_from_bookmark_without_duplicates(tmp_path):
    asyncio.run(backfill(History([1, 2, 3]), store(tmp_path), [-100]))
    again = History([1, 2, 3, 4])
    asyncio.run(backfill(again, store(tmp_path), [-100]))
    assert again.calls[0][0] == 3
    assert rows(tmp_path) == ["1", "3", "4"]


def test_live_post_never_moves_the_bookmark_past_a_gap(tmp_path):
    s = store(tmp_path)
    asyncio.run(backfill(History([10]), s, [-100]))
    s.add(-100, 50, NOW, "arrived after sleep")
    history = History([10, 30, 50])
    asyncio.run(backfill(history, s, [-100]))
    assert history.calls[0][0] == 10
    assert rows(tmp_path) == ["10", "50", "30"]


def test_long_text_is_kept_whole(tmp_path):
    store(tmp_path).add(-100, 1, NOW, "x" * 5000)
    with open(tmp_path / "posts.csv", encoding="utf-8", newline="") as f:
        assert len(next(csv.DictReader(f))["text"]) == 5000
