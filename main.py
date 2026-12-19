import asyncio
import datetime
import sys

from telethon import TelegramClient, events

from bot_handler import handle_incoming, make_decision_logger
from config import require_telegram_credentials, session_name
from constants.keywords import BROADCAST_GROUPS, GROUPS, PER_GROUP_DELAY
from managers.contact_manager import ContactManager
from managers.pitch_manager import PitchManager
from market.recorder import PostStore, keep_backfilled
from on_start.get_last_messages import load_last_read, process_missed_messages, save_last_read

DRY_RUN = '--dry-run' in sys.argv   # watch + classify + log, but send nothing at all
BROADCAST_EVERY = datetime.timedelta(hours=24)
CHECK_EVERY_SECONDS = 3600

api_id, api_hash = require_telegram_credentials()
# Keep reconnecting through network drops (Wi-Fi, sleep) instead of giving up after 5 tries.
client = TelegramClient(session_name, api_id, api_hash, connection_retries=-1, retry_delay=15)
contacts = ContactManager()          # the ONLY instance; replay gets it passed in
pitch_manager = PitchManager()
group_entities = {}


async def broadcast_if_due(last_read):
    if DRY_RUN:
        return
    now = datetime.datetime.now(datetime.timezone.utc)
    stamp = last_read.get("last_group_message")
    last = datetime.datetime.fromisoformat(stamp) if stamp else None
    if last and now - last < BROADCAST_EVERY:
        print("🕒 Last group message was less than 24 hours ago. Skipping...")
        return

    print("🔁 Starting new broadcast round")
    for group in BROADCAST_GROUPS:
        try:
            key = str(group)
            if key not in group_entities:
                group_entities[key] = await client.get_entity(group)
            await client.send_message(group_entities[key], pitch_manager.get_random_group_pitch())
            print(f"📣 Sent broadcast to group: {group}")
        except Exception as e:
            print(f"❌ Failed to send group message to {group}: {e}")
        await asyncio.sleep(PER_GROUP_DELAY)

    last_read["last_group_message"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    save_last_read(last_read)


async def main():
    await client.start()
    print("🧪 DRY RUN: nothing will be sent" if DRY_RUN else "🤖 Listening to group chats...")
    decision_log = make_decision_logger("data/decisions.csv", review_path="data/review.csv")
    last_read = load_last_read()
    posts = PostStore("data/posts.csv", "data/posts_bookmarks.json")

    # Registered first so nothing posted during the (slow) catch-up below is missed.
    @client.on(events.NewMessage(chats=GROUPS))
    async def record_post(event):
        posts.add(event.chat_id, event.message.id, event.message.date, event.message.message)

    await process_missed_messages(client, last_read, contacts, dry_run=DRY_RUN, decision_log=decision_log)

    @client.on(events.NewMessage(chats=GROUPS))
    async def on_group_message(event):
        outcome = await handle_incoming(
            client, contacts,
            sender=await event.get_sender(),
            text=event.message.message or "",
            message_id=event.message.id,
            dry_run=DRY_RUN, decision_log=decision_log,
        )
        if outcome in ('contacted', 'failed'):
            last_read[str(event.chat_id)] = datetime.datetime.now(datetime.timezone.utc).isoformat()
            save_last_read(last_read)

    async def broadcast_loop():
        while True:
            await broadcast_if_due(last_read)
            await asyncio.sleep(CHECK_EVERY_SECONDS)

    try:
        await asyncio.gather(broadcast_loop(), keep_backfilled(client, posts, GROUPS), client.run_until_disconnected())
    finally:
        contacts.save_to_disk()
        save_last_read(last_read)


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n🛑 Bot stopped by user")
