"""Posts the autopilot could not place yet must be queued, retried and finally expired - never lost."""

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
for p in (BASE_DIR, BASE_DIR / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from scripts.autopilot_unresolved import UnresolvedQueue


class Clock:
    def __init__(self, now: float = 1_000_000.0):
        self.now = now

    def __call__(self) -> float:
        return self.now


def make_queue(tmp_path, clock=None):
    return UnresolvedQueue(tmp_path / "unresolved.json", ttl_days=7, clock=clock or Clock())


def test_add_and_persist_across_instances(tmp_path):
    clock = Clock()
    q = make_queue(tmp_path, clock)
    assert q.add(-1001, 55, "Kvartira Talonchiligi", [3], "orphan") is True
    reloaded = make_queue(tmp_path, clock)
    items = reloaded.due()
    assert [(i.chat_id, i.msg_id, i.title, i.eps, i.reason) for i in items] == [
        (-1001, 55, "Kvartira Talonchiligi", [3], "orphan")
    ]


def test_duplicate_add_is_ignored(tmp_path):
    q = make_queue(tmp_path)
    assert q.add(-1001, 55, "A", [1], "orphan") is True
    assert q.add(-1001, 55, "A", [1], "orphan") is False
    assert len(q.due()) == 1


def test_backoff_delays_retry_and_grows(tmp_path):
    clock = Clock()
    q = make_queue(tmp_path, clock)
    q.add(-1001, 1, "A", [2], "orphan")
    item = q.due()[0]
    q.mark_attempt(item.key)
    assert q.due() == []
    clock.now += 60 * 60 * 2
    assert len(q.due()) == 1
    first_delay = q.get(item.key).next_try - 1_000_000.0
    q.mark_attempt(item.key)
    second_delay = q.get(item.key).next_try - clock.now
    assert second_delay > 0 and first_delay > 0
    assert second_delay >= first_delay


def test_resolve_removes_entry(tmp_path):
    q = make_queue(tmp_path)
    q.add(-1001, 1, "A", [2], "orphan")
    key = q.due()[0].key
    q.resolve(key)
    assert q.due() == []
    assert make_queue(tmp_path).due() == []


def test_expire_drops_entries_older_than_ttl(tmp_path):
    clock = Clock()
    q = make_queue(tmp_path, clock)
    q.add(-1001, 1, "Old", [2], "orphan")
    clock.now += 60 * 60 * 24 * 8
    q.add(-1001, 2, "Fresh", [3], "orphan")
    removed = q.expire()
    assert removed == 1
    assert [i.title for i in q.due()] == ["Fresh"]


def test_summary_counts_by_reason(tmp_path):
    q = make_queue(tmp_path)
    q.add(-1, 1, "A", [1], "orphan")
    q.add(-1, 2, "B", [1], "restricted")
    q.add(-1, 3, "C", [1], "restricted")
    assert q.summary() == {"orphan": 1, "restricted": 2}


def test_corrupt_file_is_treated_as_empty(tmp_path):
    path = tmp_path / "unresolved.json"
    path.write_text("{not json", encoding="utf-8")
    q = UnresolvedQueue(path, ttl_days=7, clock=Clock())
    assert q.due() == []
    assert q.add(-1, 1, "A", [1], "orphan") is True
