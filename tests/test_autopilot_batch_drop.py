"""Dramalar'ga bir vaqtda tashlangan ko'p video: bitta tushuncha, bitta savol, bitta sync."""

import asyncio
import json
import sqlite3
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from scripts import autopilot_donor_listener as ap
from test_autopilot_integration import make_db


def drop(msg_id, text, grouped_id=None):
    return SimpleNamespace(id=msg_id, text=text, message=text, video=None, document=None, grouped_id=grouped_id, date=None)


def run_batch(db, msgs, existing=False):
    async def go():
        with (
            patch.object(ap, "DB_PATH", db),
            patch.object(ap, "get_video_attributes", return_value=(True, 1800, 1280, 720, 1000)),
            patch.object(ap, "notify_subscribers_async", new_callable=AsyncMock),
            patch.object(ap, "send_admin_notification", new_callable=AsyncMock) as admin,
            patch.object(ap, "_send_admin_text", new_callable=AsyncMock) as text_admin,
            patch.object(ap, "schedule_catalog_sync") as sync,
        ):
            n = await ap.process_direct_batch(object(), msgs)
            return n, admin, text_admin, sync
    return asyncio.run(go())


def seed_dorama(db):
    with sqlite3.connect(db) as c:
        c.execute("INSERT INTO doramas (id, code, title, slug, total_episodes) VALUES (1, 1, 'Baxt Qasri', 'baxt-qasri', 0)")


def test_many_videos_one_title_ingested_with_single_notification_and_sync(tmp_path):
    db = make_db(tmp_path)
    seed_dorama(db)
    msgs = [drop(100 + i, f"Baxt Qasri\n{i}-qism o'zbek tilida") for i in range(1, 6)]
    n, admin, _text, sync = run_batch(db, msgs)
    assert n == 5
    admin.assert_awaited_once()
    assert admin.await_args.kwargs["ep_list"] == [1, 2, 3, 4, 5]
    sync.assert_called_once()
    with sqlite3.connect(db) as c:
        rows = c.execute("SELECT episode_number, channel_message_id FROM episodes ORDER BY 1").fetchall()
    assert rows == [(i, 100 + i) for i in range(1, 6)]


def test_new_dorama_batch_asks_admin_once_with_all_episodes(tmp_path):
    db = make_db(tmp_path)
    msgs = [drop(200 + i, f"Yangi Sarguzasht\n{i}-qism o'zbek tilida") for i in range(1, 4)]
    asked = []

    async def fake_text(text, keyboard=None):
        asked.append(text)

    async def go():
        with (
            patch.object(ap, "DB_PATH", db),
            patch.object(ap, "get_video_attributes", return_value=(True, 1800, 1280, 720, 1000)),
            patch.object(ap, "_send_admin_text", new=fake_text),
            patch.object(ap, "schedule_catalog_sync") as sync,
        ):
            await ap.process_direct_batch(object(), msgs)
            sync.assert_not_called()

    asyncio.run(go())
    assert len(asked) == 1
    assert "Qismlar:" in asked[0] and "1=201, 2=202, 3=203" in asked[0]
    pending = json.loads(ap.PENDING_DROPS_FILE.read_text(encoding="utf-8"))
    assert [i["storage_msg_id"] for i in pending["201"]["items"]] == [201, 202, 203]


def test_unparsed_videos_are_reported_once(tmp_path):
    db = make_db(tmp_path)
    seed_dorama(db)
    msgs = [drop(300, "Baxt Qasri\n1-qism o'zbek tilida"), drop(301, ""), drop(302, "nimadir")]
    n, admin, text_admin, _ = run_batch(db, msgs)
    assert n == 1
    text_admin.assert_awaited_once()
    assert "301" in text_admin.await_args.args[0]


def test_buffer_groups_rapid_drops_into_one_batch():
    seen = []

    async def go():
        async def fake(client, batch, notify_unparsed=True):
            seen.append([m.id for m in batch])
            return len(batch)

        with patch.object(ap, "process_direct_batch", new=fake):
            buf = ap.DropBuffer(object(), quiet=0.05, max_wait=1.0)
            for i in (3, 1, 2):
                buf.add(SimpleNamespace(id=i))
                await asyncio.sleep(0.01)
            assert buf.add(SimpleNamespace(id=1)) is False  # dublikat
            await buf.drain()

    asyncio.run(go())
    assert seen == [[1, 2, 3]]
