"""Persistent retry queue for donor posts the autopilot could not place yet.

Before this queue existed, a post whose dorama was not matched (or whose donor
forbids forwarding) was marked 'done' and silently lost. Now it waits here with
exponential backoff until it can be ingested, and is only dropped after a TTL.
"""

from __future__ import annotations

import json
import os
import tempfile
import threading
import time
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Callable, Dict, List, Optional

DEFAULT_TTL_DAYS = 7
BASE_DELAY_SECONDS = 600
MAX_DELAY_SECONDS = 6 * 3600


@dataclass(frozen=True)
class Unresolved:
    key: str
    chat_id: int
    msg_id: int
    title: str
    eps: List[int]
    reason: str
    first_seen: float
    attempts: int = 0
    next_try: float = 0.0


def make_key(chat_id: int, msg_id: int) -> str:
    return f"{chat_id}:{msg_id}"


def _write_atomic(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=f".{path.stem}_", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


class UnresolvedQueue:
    def __init__(self, path: Path, ttl_days: int = DEFAULT_TTL_DAYS, clock: Callable[[], float] = time.time):
        self._path = Path(path)
        self._ttl = ttl_days * 86400
        self._clock = clock
        self._lock = threading.RLock()

    def _load(self) -> Dict[str, Unresolved]:
        if not self._path.exists():
            return {}
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
            return {key: Unresolved(**value) for key, value in raw.items()}
        except (OSError, ValueError, TypeError):
            return {}

    def _save(self, items: Dict[str, Unresolved]) -> None:
        _write_atomic(self._path, {key: asdict(value) for key, value in items.items()})

    def add(self, chat_id: int, msg_id: int, title: str, eps: List[int], reason: str) -> bool:
        key = make_key(chat_id, msg_id)
        with self._lock:
            items = self._load()
            if key in items:
                return False
            now = self._clock()
            items[key] = Unresolved(
                key=key, chat_id=int(chat_id), msg_id=int(msg_id), title=title,
                eps=list(eps or []), reason=reason, first_seen=now, attempts=0, next_try=now,
            )
            self._save(items)
            return True

    def get(self, key: str) -> Optional[Unresolved]:
        with self._lock:
            return self._load().get(key)

    def due(self) -> List[Unresolved]:
        now = self._clock()
        with self._lock:
            return sorted(
                (item for item in self._load().values() if item.next_try <= now),
                key=lambda item: item.first_seen,
            )

    def mark_attempt(self, key: str) -> None:
        with self._lock:
            items = self._load()
            item = items.get(key)
            if item is None:
                return
            attempts = item.attempts + 1
            delay = min(BASE_DELAY_SECONDS * (2 ** (attempts - 1)), MAX_DELAY_SECONDS)
            items[key] = replace(item, attempts=attempts, next_try=self._clock() + delay)
            self._save(items)

    def resolve(self, key: str) -> None:
        with self._lock:
            items = self._load()
            if items.pop(key, None) is not None:
                self._save(items)

    def expire(self) -> int:
        cutoff = self._clock() - self._ttl
        with self._lock:
            items = self._load()
            kept = {key: item for key, item in items.items() if item.first_seen >= cutoff}
            removed = len(items) - len(kept)
            if removed:
                self._save(kept)
            return removed

    def summary(self) -> Dict[str, int]:
        counts: Dict[str, int] = {}
        with self._lock:
            for item in self._load().values():
                counts[item.reason] = counts.get(item.reason, 0) + 1
        return counts
