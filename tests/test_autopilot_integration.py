"""Autopilot yadrosi: navbat, restricted kanal, ishonchli kanal, sifat darvozasi."""

import asyncio
import sqlite3
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from telethon.errors import ChatForwardsRestrictedError
from telethon.tl.types import Message, PeerChannel

from scripts import autopilot_donor_listener as ap

SCHEMA = """
CREATE TABLE doramas (
    id INTEGER PRIMARY KEY, code INTEGER UNIQUE, title TEXT,
    slug TEXT UNIQUE, status TEXT, country TEXT,
    total_episodes INTEGER, views INTEGER, category TEXT,
    genre TEXT, description TEXT, aliases TEXT
);
CREATE TABLE episodes (
    dorama_id INTEGER, episode_number INTEGER,
    channel_message_id INTEGER, quality TEXT, file_size INTEGER,
    UNIQUE(dorama_id, episode_number)
);
"""


def make_db(tmp_path):
    path = tmp_path / "doramas.db"
    with sqlite3.connect(path) as db:
        db.executescript(SCHEMA)
    return path


def make_msg(text, msg_id=42, noforwards=False):
    chat = SimpleNamespace(title="Donor", username="donor", noforwards=noforwards)
    return SimpleNamespace(
        id=msg_id, chat_id=-1001234567890, text=text, message=text,
        get_chat=AsyncMock(return_value=chat),
    )


def run_core(db_path, msg, client, attrs=(True, 1800, 1920, 1080, 1234), **kw):
    async def go():
        with (
            patch.object(ap, "DB_PATH", db_path),
            patch.object(ap, "get_video_attributes", return_value=attrs),
            patch.object(ap, "update_channel_state"),
            patch.object(ap, "notify_subscribers_async", new_callable=AsyncMock),
            patch.object(ap, "send_admin_notification", new_callable=AsyncMock),
            patch.object(ap, "schedule_catalog_sync"),
        ):
            return await ap.process_donor_message(client, msg, **kw)
    return asyncio.run(go())


def ok_client():
    return SimpleNamespace(forward_messages=AsyncMock(return_value=Message(id=777, peer_id=PeerChannel(1))))


def test_orphan_is_queued_instead_of_lost(tmp_path):
    db = make_db(tmp_path)
    msg = make_msg("Sirli dunyo 5-qism o'zbek tilida")
    assert run_core(db, msg, ok_client()) is False
    items = ap.get_unresolved_queue().due()
    assert [(i.chat_id, i.msg_id, i.reason) for i in items] == [(msg.chat_id, 42, "orphan")]


def test_restricted_channel_is_queued_not_forwarded(tmp_path):
    db = make_db(tmp_path)
    msg = make_msg("Sirli dunyo 1-qism o'zbek tilida", noforwards=True)
    client = ok_client()
    assert run_core(db, msg, client) is False
    client.forward_messages.assert_not_awaited()
    assert [i.reason for i in ap.get_unresolved_queue().due()] == ["restricted"]


def test_forward_restricted_error_is_queued(tmp_path):
    db = make_db(tmp_path)
    msg = make_msg("Sirli dunyo 1-qism o'zbek tilida")
    client = SimpleNamespace(forward_messages=AsyncMock(side_effect=ChatForwardsRestrictedError(request=None)))
    assert run_core(db, msg, client) is False
    assert [i.reason for i in ap.get_unresolved_queue().due()] == ["restricted"]


def test_restricted_message_is_reuploaded_when_allowed(tmp_path):
    db = make_db(tmp_path)
    msg = make_msg("Sirli dunyo 1-qism o'zbek tilida", noforwards=True)
    client = ok_client()
    uploaded = Message(id=888, peer_id=PeerChannel(1))
    with patch.object(ap, "reupload_message", new=AsyncMock(return_value=uploaded)) as re_up:
        assert run_core(db, msg, client, allow_reupload=True) is True
    re_up.assert_awaited_once()
    client.forward_messages.assert_not_awaited()
    with sqlite3.connect(db) as c:
        assert c.execute("SELECT channel_message_id FROM episodes").fetchone() == (888,)


def test_trusted_channel_accepts_post_without_dub_marker(tmp_path):
    db = make_db(tmp_path)
    msg = make_msg("Sirli dunyo 1-qism")
    ap.get_reputation().allow(msg.chat_id)
    assert run_core(db, msg, ok_client()) is True


def test_untrusted_channel_without_marker_is_blocked_and_reported(tmp_path):
    db = make_db(tmp_path)
    msg = make_msg("Sirli dunyo 1-qism")
    client = ok_client()
    assert run_core(db, msg, client) is False
    client.forward_messages.assert_not_awaited()
    assert ap.get_reputation().blocked_report()[msg.chat_id]["blocked"] == 1


def test_subtitle_post_never_trusted_even_if_allowed_by_reputation(tmp_path):
    db = make_db(tmp_path)
    msg = make_msg("Sirli dunyo 1-qism o'zbek subtitr")
    ap.get_reputation().allow(msg.chat_id)
    assert run_core(db, msg, ok_client()) is False


def test_low_quality_blocked_for_new_dorama_only(tmp_path):
    db = make_db(tmp_path)
    msg = make_msg("Sirli dunyo 1-qism o'zbek tilida 480p")
    client = ok_client()
    assert run_core(db, msg, client, attrs=(True, 1800, 854, 480, 1234)) is False
    client.forward_messages.assert_not_awaited()
    with sqlite3.connect(db) as c:
        assert c.execute("SELECT COUNT(*) FROM doramas").fetchone() == (0,)


def test_low_quality_allowed_for_existing_dorama(tmp_path):
    db = make_db(tmp_path)
    with sqlite3.connect(db) as c:
        c.execute("INSERT INTO doramas (id, code, title, slug, total_episodes) VALUES (1, 1, 'Sirli Dunyo', 'sirli-dunyo', 1)")
        c.execute("INSERT INTO episodes VALUES (1, 1, 5, '720p', 10)")
    msg = make_msg("Sirli dunyo 2-qism o'zbek tilida 480p")
    assert run_core(db, msg, ok_client(), attrs=(True, 1800, 854, 480, 1234)) is True


def test_queue_worker_step_resolves_and_retries(tmp_path):
    q = ap.get_unresolved_queue()
    q.add(-100, 1, "A", [1], "orphan")
    q.add(-100, 2, "B", [1], "orphan")
    msgs = {1: make_msg("x", 1), 2: None}
    client = SimpleNamespace(get_messages=AsyncMock(side_effect=lambda cid, ids: msgs[ids]))

    async def go():
        with patch.object(ap, "_process_donor_message", new=AsyncMock(return_value=(True, None))):
            await ap.run_unresolved_pass(client)

    asyncio.run(go())
    assert q.due() == []


def test_forward_error_in_live_path_is_queued_not_lost(tmp_path):
    db = make_db(tmp_path)
    with sqlite3.connect(db) as c:
        c.execute("INSERT INTO doramas (id, code, title, slug, total_episodes) VALUES (1, 1, 'Sirli Dunyo', 'sirli-dunyo', 0)")
    msg = make_msg("Sirli dunyo 1-qism o'zbek tilida")
    client = SimpleNamespace(forward_messages=AsyncMock(side_effect=RuntimeError("boom")))
    assert run_core(db, msg, client) is False
    assert [i.reason for i in ap.get_unresolved_queue().due()] == ["error"]


def test_dry_run_keeps_queue_intact():
    q = ap.get_unresolved_queue()
    q.add(-100, 1, "A", [1], "orphan")
    client = SimpleNamespace(get_messages=AsyncMock())
    asyncio.run(ap.run_unresolved_pass(client, dry_run=True))
    assert len(q.due()) == 1
