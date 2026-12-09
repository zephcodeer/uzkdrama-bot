"""Donor tarixini katalog bilan solishtirish (faqat hisobot, bazaga yozmaydi)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Set, Tuple

from scripts.autopilot_text import title_key

QUALITY_ORDER = {"1080p": 3, "720p": 2, "480p": 1, "unknown": 0}


@dataclass
class AuditEntry:
    title: str
    eps: Dict[int, Tuple[int, int, str]] = field(default_factory=dict)  # ep -> (chat_id, msg_id, quality)
    channels: Set[str] = field(default_factory=set)


class AuditCollector:
    def __init__(self) -> None:
        self._entries: Dict[str, AuditEntry] = {}

    def add(self, chat_id: int, chat_title: str, msg_id: int, title: str, eps: Iterable[int], quality: str) -> None:
        key = title_key(title)
        if not key:
            return
        entry = self._entries.setdefault(key, AuditEntry(title=title))
        entry.channels.add(chat_title)
        for ep in eps:
            current = entry.eps.get(ep)
            if current is None or QUALITY_ORDER.get(quality, 0) > QUALITY_ORDER.get(current[2], 0):
                entry.eps[ep] = (chat_id, msg_id, quality)

    def entries(self) -> Dict[str, AuditEntry]:
        return self._entries


def build_report(
    entries: Dict[str, AuditEntry],
    known: Dict[str, Tuple[Optional[int], Set[int]]],
) -> dict:
    """known[key] = (dorama_id or None, episode numbers already stored)."""
    new: List[dict] = []
    missing: List[dict] = []
    for key, entry in entries.items():
        dorama_id, have = known.get(key, (None, set()))
        eps = sorted(entry.eps)
        row = {
            "title": entry.title,
            "channels": sorted(entry.channels)[:5],
            "episodes_available": eps,
            "best_quality": max((v[2] for v in entry.eps.values()), key=lambda q: QUALITY_ORDER.get(q, 0)),
            "sources": {str(ep): [entry.eps[ep][0], entry.eps[ep][1]] for ep in eps},
        }
        if dorama_id is None:
            row["starts_from_ep1"] = 1 in entry.eps
            new.append(row)
        else:
            lacking = [ep for ep in eps if ep not in have]
            if lacking:
                row.update({"dorama_id": dorama_id, "missing_episodes": lacking})
                missing.append(row)
    new.sort(key=lambda r: (-r["starts_from_ep1"], -len(r["episodes_available"])))
    missing.sort(key=lambda r: -len(r["missing_episodes"]))
    return {
        "summary": {
            "new_doramas": len(new),
            "new_doramas_from_ep1": sum(1 for r in new if r["starts_from_ep1"]),
            "doramas_with_missing_eps": len(missing),
            "missing_eps_total": sum(len(r["missing_episodes"]) for r in missing),
        },
        "new": new,
        "missing": missing,
    }
