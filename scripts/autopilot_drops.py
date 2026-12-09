"""Understand a whole batch of videos dropped into the storage channel at once.

Albums only caption their first video and forwarded files often only have a
file name, so each item is resolved with caption -> filename -> album sibling.
The episode number is never guessed: an item without an explicit number is
reported back as 'unparsed' so the admin sees it instead of it vanishing.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Sequence

from scripts.autopilot_text import title_key


@dataclass(frozen=True)
class DropItem:
    msg_id: int
    text: str
    filename: str
    grouped_id: Optional[int]
    quality: str
    size: int
    date: float
    is_micro: bool = False


@dataclass(frozen=True)
class ResolvedDrop:
    item: DropItem
    title: str
    eps: List[int]


@dataclass(frozen=True)
class BatchResult:
    ready: List[ResolvedDrop]
    unparsed: List[DropItem]

    def by_title(self) -> Dict[str, List[ResolvedDrop]]:
        groups: Dict[str, List[ResolvedDrop]] = {}
        for drop in self.ready:
            groups.setdefault(title_key(drop.title), []).append(drop)
        return groups


def _filename_text(filename: str) -> str:
    stem = filename.rsplit(".", 1)[0] if "." in filename else filename
    return re.sub(r"[_]+", " ", stem).strip()


def resolve_batch(
    items: Sequence[DropItem],
    *,
    title_fn: Callable[[str], str],
    episodes_fn: Callable[[str], Optional[List[int]]],
) -> BatchResult:
    ordered = sorted(items, key=lambda it: it.msg_id)

    own: Dict[int, tuple] = {}
    for it in ordered:
        file_text = _filename_text(it.filename)
        title = title_fn(it.text) if it.text else ""
        eps = episodes_fn(it.text) if it.text else None
        if not eps and file_text:
            eps = episodes_fn(file_text)
            if eps and not title:
                title = title_fn(file_text)
        own[it.msg_id] = (title or "", eps)

    album_title: Dict[int, str] = {}
    for it in ordered:
        title = own[it.msg_id][0]
        if title and it.grouped_id is not None:
            album_title.setdefault(it.grouped_id, title)

    ready: List[ResolvedDrop] = []
    unparsed: List[DropItem] = []
    for it in ordered:
        title, eps = own[it.msg_id]
        if not title and it.grouped_id is not None:
            title = album_title.get(it.grouped_id, "")
        if title and eps:
            ready.append(ResolvedDrop(item=it, title=title, eps=list(eps)))
        else:
            unparsed.append(it)
    return BatchResult(ready=ready, unparsed=unparsed)


def pending_entry(group: Sequence[ResolvedDrop]) -> dict:
    """One admin-confirmation record for every video of one title.

    The top-level fields mirror the legacy single-video format so an older bot
    keeps working; 'items' carries the full batch.
    """
    first = group[0]
    return {
        "raw_title": first.title,
        "ep_list": list(first.eps),
        "quality": first.item.quality,
        "size": first.item.size,
        "storage_msg_id": first.item.msg_id,
        "is_micro": first.item.is_micro,
        "items": [
            {
                "storage_msg_id": drop.item.msg_id,
                "ep_list": list(drop.eps),
                "quality": drop.item.quality,
                "size": drop.item.size,
            }
            for drop in group
        ],
    }
