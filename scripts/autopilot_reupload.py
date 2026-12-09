"""Download + re-upload fallback for donors that forbid forwarding.

Cloud-to-cloud forwarding stays the default. This path only runs for
'noforwards' channels and is guarded: size cap, free-disk check, one transfer
at a time, and the temp file is always removed.
"""

from __future__ import annotations

import asyncio
import shutil
import weakref
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

DEFAULT_MAX_BYTES = 4 * 1024 ** 3
DEFAULT_MIN_FREE_AFTER = 1 * 1024 ** 3


def _disk_free(path: Path) -> int:
    return shutil.disk_usage(path).free


@dataclass(frozen=True)
class ReuploadPolicy:
    max_bytes: int = DEFAULT_MAX_BYTES
    min_free_after: int = DEFAULT_MIN_FREE_AFTER
    free_bytes: Callable[[Path], int] = field(default=_disk_free)


class ReuploadSkipped(Exception):
    """The message was deliberately not transferred (reason: too_big / low_disk / no_media)."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


_LOCKS: "weakref.WeakKeyDictionary[asyncio.AbstractEventLoop, asyncio.Lock]" = weakref.WeakKeyDictionary()


def _transfer_lock() -> asyncio.Lock:
    loop = asyncio.get_running_loop()
    lock = _LOCKS.get(loop)
    if lock is None:
        lock = _LOCKS[loop] = asyncio.Lock()
    return lock


def _media_size(msg: Any) -> int:
    media = getattr(msg, "video", None) or getattr(msg, "document", None)
    return int(getattr(media, "size", 0) or 0)


async def reupload_message(client: Any, msg: Any, storage_id: int, tmp_dir: Path, policy: ReuploadPolicy) -> Any:
    media = getattr(msg, "video", None) or getattr(msg, "document", None)
    if media is None:
        raise ReuploadSkipped("no_media")
    size = _media_size(msg)
    if size > policy.max_bytes:
        raise ReuploadSkipped("too_big")

    tmp_dir = Path(tmp_dir)
    tmp_dir.mkdir(parents=True, exist_ok=True)
    if policy.free_bytes(tmp_dir) < size + policy.min_free_after:
        raise ReuploadSkipped("low_disk")

    target = tmp_dir / f"restricted_{abs(int(msg.chat_id))}_{msg.id}.mp4"
    async with _transfer_lock():
        try:
            await client.download_media(msg, file=str(target))
            return await client.send_file(
                storage_id,
                str(target),
                caption=(getattr(msg, "message", "") or "")[:1024],
                attributes=getattr(media, "attributes", None),
                supports_streaming=True,
                part_size_kb=512,
            )
        finally:
            try:
                target.unlink()
            except FileNotFoundError:
                pass
