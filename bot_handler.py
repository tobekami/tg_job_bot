"""The one place that decides what to do with an incoming group message.

Both the live listener (main.py) and the catch-up replay (on_start/) call
handle_incoming, so behaviour can't drift between them.
"""
import asyncio
import random
import re

from classifier.pipeline import classify
from classifier.review import make_review_log
from constants.keywords import PRIVATE_GROUP_ID

_MD_SPECIAL = re.compile(r'([\\`*_\[\]])')


def escape_markdown(text: str) -> str:
    """Telegram markdown breaks on stray _ * [ ] ` - and sender text is untrusted."""
    return _MD_SPECIAL.sub(r'\\\1', text or '')


def _display_name(info, sender_id):
    if not info:
        return str(sender_id)
    return info.get('username') or info.get('full_name') or str(sender_id)


async def _human_delay(lo, hi, sleep):
    await sleep(random.uniform(lo, hi))


async def handle_incoming(client, contacts, *, sender, text, message_id,
                          classify_fn=classify, sleep=asyncio.sleep, notify_to=PRIVATE_GROUP_ID,
                          dry_run=False, decision_log=None):
    """Returns one of: 'no_sender', 'known', 'ignored', 'would_contact' (dry run), 'contacted', 'failed'.

    dry_run: classify and log, but send nothing and remember nobody.
    decision_log: optional callable(text, decision, outcome) for reviewing what the bot thought.
    """
    if sender is None:
        return 'no_sender'
    sender_id = sender.id
    if contacts.is_known(sender_id):
        return 'known'

    contacts.processing_users.add(sender_id)
    try:
        decision = await classify_fn(text)
        print(f"🔍 {decision.label} via {decision.source}: {decision.reason}")
        if not decision.should_contact:
            if decision_log:
                decision_log(text, decision, 'ignored')
            return 'ignored'
        if dry_run:
            print(f"🧪 DRY RUN: would DM {sender_id} with: {decision.response[:80]}")
            if decision_log:
                decision_log(text, decision, 'would_contact')
            return 'would_contact'

        preview = escape_markdown((text or '')[:300])
        user_info = await contacts.get_or_cache_user(client, sender_id, sender)
        try:
            await _human_delay(5, 15, sleep)
            await client.send_message(sender_id, decision.response, reply_to=message_id)
        except Exception as e:
            print(f"⚠️ Failed to message {sender_id}: {e}")
            await _notify(client, notify_to,
                          f'📢 Tried to text [this employer](tg://user?id={sender_id}) but failed.\n\nMessage: "{preview}"')
            return 'failed'

        # Only count them as contacted once the send actually worked.
        contacts.add_messaged_user(sender_id)
        print(f"💬 Messaged: {_display_name(user_info, sender_id)} (ID: {sender_id})")
        if decision_log:
            decision_log(text, decision, 'contacted')
        await _human_delay(2, 3, sleep)
        await _notify(client, notify_to,
                      f'📢 You just texted [this employer](tg://user?id={sender_id}) regarding a job.\n\nMessage: "{preview}"')
        return 'contacted'
    finally:
        contacts.processing_users.discard(sender_id)


async def _notify(client, target, body):
    try:
        await client.send_message(target, body, parse_mode='markdown')
    except Exception as e:
        print(f"⚠️ Could not notify private group: {e}")


def make_decision_logger(path, review_path=None):
    """Append one CSV row per judged message (local file only) so you can review the bot's thinking."""
    import csv
    import datetime
    from pathlib import Path
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    review = make_review_log(review_path) if review_path else None

    def log(text, decision, outcome):
        new = not path.exists()
        with open(path, 'a', encoding='utf-8', newline='') as f:
            w = csv.writer(f)
            if new:
                w.writerow(['time', 'outcome', 'label', 'source', 'confidence', 'reason', 'text'])
            w.writerow([datetime.datetime.now().isoformat(timespec='seconds'), outcome, decision.label,
                        decision.source, f"{decision.confidence:.2f}", decision.reason, (text or '')[:500]])
        if review and decision.label == 'barred':
            review(text or '', decision.reason)
    return log
