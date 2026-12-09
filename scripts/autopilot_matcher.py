"""Dorama title matching for the autopilot.

The rules are the ones the listener always had (exact / token-set / 3+ word
subset / 0.88 fuzzy / alias), but they now run on precomputed folded keys so
'yolğon', 'yolg'on', Cyrillic spellings and composite 'A / B (C)' titles all
meet the same row, and the table is read once per change instead of per post.
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass
from difflib import SequenceMatcher
from typing import Dict, List, Optional, Sequence, Tuple

from scripts.autopilot_text import title_key, title_variants

FUZZY_THRESHOLD = 0.88
INDEX_TTL_SECONDS = 30.0
_MIN_COLLAPSED_LEN = 6
_MIN_BASE_LEN = 4


@dataclass(frozen=True)
class IndexedDorama:
    dorama_id: int
    title_keys: Tuple[str, ...]
    alias_keys: Tuple[str, ...]


def _strip_trailing_number(key: str) -> str:
    return re.sub(r"\s+\d{1,4}$", "", key).strip()


class DoramaIndex:
    """Immutable snapshot of the catalog used for title lookups."""

    def __init__(self, entries: Sequence[IndexedDorama]):
        self._entries = tuple(entries)

    @classmethod
    def from_rows(cls, rows: Sequence[Tuple[int, str, str]]) -> "DoramaIndex":
        entries: List[IndexedDorama] = []
        for dorama_id, title, aliases in rows:
            alias_keys: List[str] = []
            for alias in str(aliases or "").split(","):
                key = title_key(alias.strip())
                if key and key not in alias_keys:
                    alias_keys.append(key)
            entries.append(
                IndexedDorama(
                    dorama_id=int(dorama_id),
                    title_keys=tuple(title_variants(title or "")),
                    alias_keys=tuple(alias_keys),
                )
            )
        return cls(entries)

    def __len__(self) -> int:
        return len(self._entries)

    def find(self, clean_title: str) -> Optional[int]:
        target = title_key(clean_title)
        if not target or len(target) < 2:
            return None
        target_no_num = _strip_trailing_number(target)
        target_tokens = frozenset(target.split())
        collapsed = target.replace(" ", "")

        best_id: Optional[int] = None
        best_score = 0.0
        for entry in self._entries:
            for key in entry.title_keys:
                if self._exact(target, target_no_num, collapsed, key):
                    return entry.dorama_id
                tokens = frozenset(key.split())
                if tokens == target_tokens:
                    return entry.dorama_id
                if self._subset(target_tokens, tokens):
                    return entry.dorama_id
                if abs(len(target_tokens) - len(tokens)) <= 1:
                    score = SequenceMatcher(None, target, key).ratio()
                    if score > FUZZY_THRESHOLD and score > best_score:
                        best_score, best_id = score, entry.dorama_id
            for alias in entry.alias_keys:
                if self._exact(target, target_no_num, collapsed, alias):
                    return entry.dorama_id
        return best_id

    @staticmethod
    def _exact(target: str, target_no_num: str, collapsed: str, key: str) -> bool:
        if target == key:
            return True
        if len(collapsed) >= _MIN_COLLAPSED_LEN and collapsed == key.replace(" ", ""):
            return True
        return len(target_no_num) >= _MIN_BASE_LEN and target_no_num == key

    @staticmethod
    def _subset(target_tokens: frozenset, db_tokens: frozenset) -> bool:
        if len(db_tokens) < 3 or len(target_tokens) < 3:
            return False
        if not (db_tokens <= target_tokens or target_tokens <= db_tokens):
            return False
        return {t for t in db_tokens if t.isdigit()} == {t for t in target_tokens if t.isdigit()}


_CACHE: Dict[str, Tuple[tuple, float, DoramaIndex]] = {}
_FINGERPRINT_SQL = (
    "SELECT COUNT(*), COALESCE(MAX(id), 0), COALESCE(SUM(LENGTH(title)), 0), "
    "COALESCE(SUM(LENGTH(COALESCE(aliases, ''))), 0), COALESCE(SUM(COALESCE(code, 0)), 0) FROM doramas"
)


async def get_index(db) -> DoramaIndex:
    """Return a catalog index, rebuilding only when the table changed or aged out."""
    async with db.execute("PRAGMA database_list") as cur:
        listing = await cur.fetchall()
    path = next((row[2] for row in listing if row[1] == "main"), "") or ""

    async with db.execute(_FINGERPRINT_SQL) as cur:
        fingerprint = tuple(await cur.fetchone())

    now = time.monotonic()
    cached = _CACHE.get(path) if path else None
    if cached and cached[0] == fingerprint and now - cached[1] < INDEX_TTL_SECONDS:
        return cached[2]

    async with db.execute("SELECT id, title, aliases FROM doramas ORDER BY id") as cur:
        rows = await cur.fetchall()
    index = DoramaIndex.from_rows(rows)
    if path:
        _CACHE[path] = (fingerprint, now, index)
    return index


def clear_index_cache() -> None:
    _CACHE.clear()
