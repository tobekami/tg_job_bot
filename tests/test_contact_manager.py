import time

from managers.contact_manager import ContactManager


class Sender:
    username = "bob"
    first_name = "Bob"
    last_name = None


def test_roundtrip(tmp_path):
    cm = ContactManager(tmp_path)
    cm.add_messaged_user(42)
    assert ContactManager(tmp_path).messaged_users == {42}


async def test_cache_user_handles_missing_last_name_and_username(tmp_path):
    cm = ContactManager(tmp_path)
    info = await cm.get_or_cache_user(None, 7, Sender())
    assert info["full_name"] == "Bob"              # old code produced "Bob None"-style names
    assert (await ContactManager(tmp_path).get_or_cache_user(None, 7)) is not None


async def test_no_sender_and_no_cache_returns_none(tmp_path):
    assert await ContactManager(tmp_path).get_or_cache_user(None, 1) is None


def test_stale_cache_is_not_returned(tmp_path):
    cm = ContactManager(tmp_path)
    cm.contact_cache[5] = {"username": "x", "full_name": "x", "timestamp": time.time() - 99999}
    import asyncio
    assert asyncio.run(cm.get_or_cache_user(None, 5)) is None


def test_is_known_covers_both_sets(tmp_path):
    cm = ContactManager(tmp_path)
    cm.processing_users.add(1)
    cm.messaged_users.add(2)
    assert cm.is_known(1) and cm.is_known(2) and not cm.is_known(3)


def test_atomic_write_leaves_no_tmp_files(tmp_path):
    ContactManager(tmp_path).add_messaged_user(1)
    assert not list(tmp_path.glob("*.tmp"))
