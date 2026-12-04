import datetime
import json
import os
import tempfile
import traceback
from pathlib import Path

from telethon.tl.types import PeerChat

from bot_handler import handle_incoming
from constants.keywords import GROUPS

DATA_DIR = Path(__file__).resolve().parent.parent / 'data'
LAST_READ_FILE = DATA_DIR / 'last_read.json'
REPLAY_WINDOW = datetime.timedelta(hours=12)


def load_last_read(path=LAST_READ_FILE):
    try:
        with open(path, 'r') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def save_last_read(data, path=LAST_READ_FILE):
    path = Path(path)
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix='.tmp')
    with os.fdopen(fd, 'w') as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, path)


def group_key(group) -> str:
    """Normalise a GROUPS entry to the string key used in last_read.json."""
    if isinstance(group, PeerChat):
        return str(-abs(group.chat_id))
    return str(group)


async def process_missed_messages(client, last_read, contacts, groups=GROUPS, save=save_last_read,
                                  dry_run=False, decision_log=None):
    """Replay messages that arrived while the bot was offline (oldest first)."""
    now = datetime.datetime.now(datetime.timezone.utc)
    my_id = (await client.get_me()).id

    for group in groups:
        key = group_key(group)
        stored = last_read.get(key)
        if not stored:
            print(f"🕒 No previous timestamp for group {key}. Skipping...")
            continue

        last_time = datetime.datetime.fromisoformat(stored)
        if now - last_time > REPLAY_WINDOW:
            print(f"⏱️ Last message was more than 12h ago for group {key}. Skipping...")
            continue

        try:
            async for message in client.iter_messages(
                    group, offset_date=last_time - datetime.timedelta(seconds=10), reverse=True):
                msg_time = message.date
                if msg_time.tzinfo is None:
                    msg_time = msg_time.replace(tzinfo=datetime.timezone.utc)
                if msg_time <= last_time:
                    continue

                sender = await message.get_sender()
                if sender is not None and sender.id == my_id:
                    continue

                outcome = await handle_incoming(client, contacts, sender=sender,
                                                text=message.message or "", message_id=message.id,
                                                dry_run=dry_run, decision_log=decision_log)
                print(f"📨 [Replay] message {message.id} -> {outcome}")
                # Advance the bookmark to this message's own time (not "now"), so a crash
                # mid-replay resumes exactly where it stopped.
                if not dry_run:
                    last_read[key] = msg_time.isoformat()
                    save(last_read)
        except Exception as e:
            print(f"❌ Failed replaying group {key}: {type(e).__name__} - {e}")
            traceback.print_exc()
