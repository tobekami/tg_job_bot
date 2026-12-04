import pytest

from bot_handler import escape_markdown, handle_incoming
from classifier.pipeline import Decision
from managers.contact_manager import ContactManager


class Sender:
    def __init__(self, id=100):
        self.id, self.username, self.first_name, self.last_name = id, "emp", "Em", "Ployer"


class FakeClient:
    def __init__(self, fail_dm=False):
        self.sent, self.fail_dm = [], fail_dm

    async def send_message(self, target, text, **kw):
        if self.fail_dm and isinstance(target, int):
            raise RuntimeError("PeerFlood")
        self.sent.append((target, text, kw))


async def nosleep(_):
    return None


def decide(label, response=""):
    async def fn(text):
        return Decision(label, "llm", "stub", 0.9, response)
    return fn


@pytest.fixture
def contacts(tmp_path):
    return ContactManager(tmp_path)


async def run(client, contacts, fn, sender=None, text="We're hiring!"):
    return await handle_incoming(client, contacts, sender=sender or Sender(), text=text, message_id=9,
                                 classify_fn=fn, sleep=nosleep)


async def test_contacts_employer_and_notifies_owner(contacts):
    c = FakeClient()
    assert await run(c, contacts, decide("employer", "Hi!")) == "contacted"
    assert c.sent[0][:2] == (100, "Hi!") and c.sent[0][2]["reply_to"] == 9
    assert "tg://user?id=100" in c.sent[1][1]
    assert 100 in contacts.messaged_users and 100 not in contacts.processing_users


async def test_non_employer_is_released_so_they_can_post_again(contacts):
    # Old bug: non-employers stayed in processing_users forever, so a later real job post was ignored.
    c = FakeClient()
    assert await run(c, contacts, decide("freelancer")) == "ignored"
    assert not contacts.is_known(100)
    assert await run(c, contacts, decide("employer", "Hi!")) == "contacted"


async def test_failed_dm_is_not_recorded_as_messaged(contacts):
    c = FakeClient(fail_dm=True)
    assert await run(c, contacts, decide("employer", "Hi!")) == "failed"
    assert 100 not in contacts.messaged_users and 100 not in contacts.processing_users
    assert "failed" in c.sent[-1][1]


async def test_already_messaged_is_skipped_without_classifying(contacts):
    contacts.messaged_users.add(100)

    async def boom(text):
        raise AssertionError("classified a known user")
    assert await run(FakeClient(), contacts, boom) == "known"


async def test_missing_sender(contacts):
    assert await handle_incoming(FakeClient(), contacts, sender=None, text="x", message_id=1) == "no_sender"


async def test_classifier_exception_releases_user(contacts):
    async def boom(text):
        raise RuntimeError("llm exploded")
    with pytest.raises(RuntimeError):
        await run(FakeClient(), contacts, boom)
    assert not contacts.is_known(100)


def test_escape_markdown():
    assert escape_markdown("a_b [x](y) *z* `c`") == r"a\_b \[x\](y) \*z\* \`c\`"


async def test_dry_run_sends_nothing_and_remembers_nobody(contacts):
    c, logged = FakeClient(), []
    out = await handle_incoming(c, contacts, sender=Sender(), text="We're hiring!", message_id=9,
                                classify_fn=decide("employer", "Hi!"), sleep=nosleep, dry_run=True,
                                decision_log=lambda t, d, o: logged.append(o))
    assert out == "would_contact" and c.sent == [] and not contacts.messaged_users and logged == ["would_contact"]
