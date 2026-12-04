import datetime

from classifier.pipeline import Decision
import bot_handler
from managers.contact_manager import ContactManager
from on_start import get_last_messages as glm

UTC = datetime.timezone.utc


class Sender:
    def __init__(self, id):
        self.id = id
        self.username = f"u{id}"
        self.first_name, self.last_name = "F", "L"


class Msg:
    def __init__(self, id, sender_id, minutes_ago, text="hiring VA"):
        self.id, self.message, self._s = id, text, Sender(sender_id)
        self.date = datetime.datetime.now(UTC) - datetime.timedelta(minutes=minutes_ago)

    async def get_sender(self):
        return self._s


class Client:
    def __init__(self, per_group):
        self.per_group, self.sent = per_group, []

    async def get_me(self):
        return Sender(1)

    async def iter_messages(self, group, **kw):
        for m in self.per_group[group]:
            yield m

    async def send_message(self, target, text, **kw):
        self.sent.append((target, text))


async def test_replay_continues_past_known_users_and_into_next_group(tmp_path, monkeypatch):
    """Old code did `return` on the first already-messaged user, abandoning every later message AND group."""
    async def decide(text):
        return Decision("employer", "llm", "stub", 1.0, "Hi!")

    async def nosleep(_):
        return None
    monkeypatch.setattr(bot_handler, "classify", decide)
    real = bot_handler.handle_incoming

    async def patched(client, contacts, **kw):
        return await real(client, contacts, classify_fn=decide, sleep=nosleep, **kw)
    monkeypatch.setattr(glm, "handle_incoming", patched)

    contacts = ContactManager(tmp_path)
    contacts.messaged_users.add(10)
    now = datetime.datetime.now(UTC)
    stamp = (now - datetime.timedelta(hours=1)).isoformat()
    last_read = {"-100": stamp, "-200": stamp}
    client = Client({-100: [Msg(1, 10, 30), Msg(2, 11, 20)], -200: [Msg(3, 12, 10)]})

    saved = []
    await glm.process_missed_messages(client, last_read, contacts, groups=[-100, -200], save=lambda d: saved.append(dict(d)))

    assert {11, 12} <= contacts.messaged_users           # both later users reached
    assert saved and last_read["-200"] > stamp           # bookmark advanced


async def test_replay_skips_old_bookmarks(tmp_path):
    contacts = ContactManager(tmp_path)
    old = (datetime.datetime.now(UTC) - datetime.timedelta(hours=30)).isoformat()
    client = Client({-100: [Msg(1, 11, 5)]})
    await glm.process_missed_messages(client, {"-100": old}, contacts, groups=[-100], save=lambda d: None)
    assert 11 not in contacts.messaged_users


def test_group_key_normalises_peerchat():
    from telethon.tl.types import PeerChat
    assert glm.group_key(PeerChat(4760383950)) == "-4760383950"
    assert glm.group_key(-1001) == "-1001"
