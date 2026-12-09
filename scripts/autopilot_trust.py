"""Channel reputation for the Uzbek-dub filter.

The per-post dub marker stays the primary rule. A channel that has *proven*
itself (most of its recent episode posts carry the marker, none carry a
subtitle marker, or its own 'about' says it is Uzbek-dubbed) is also allowed to
post without repeating the marker. Manual allow/deny always wins.
"""

from __future__ import annotations

import json
import os
import tempfile
import threading
from pathlib import Path
from typing import Dict, List

WINDOW_SIZE = 100
MIN_DUB_POSTS = 5
MIN_DUB_RATIO = 0.6
MAX_SAMPLES = 3
_KIND_CODE = {"dub": "d", "sub": "s", "unmarked": "u"}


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


def _read_json(path: Path) -> dict:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


class ChannelReputation:
    def __init__(self, state_path: Path, overrides_path: Path):
        self._state_path = Path(state_path)
        self._overrides_path = Path(overrides_path)
        self._lock = threading.RLock()

    # -- storage ---------------------------------------------------------
    def _state(self) -> Dict[str, dict]:
        return _read_json(self._state_path).get("channels", {})

    def _save_state(self, channels: Dict[str, dict]) -> None:
        _write_atomic(self._state_path, {"channels": channels})

    def _overrides(self) -> Dict[str, List[int]]:
        raw = _read_json(self._overrides_path)
        return {"allow": [int(x) for x in raw.get("allow", [])], "deny": [int(x) for x in raw.get("deny", [])]}

    def _save_overrides(self, data: Dict[str, List[int]]) -> None:
        _write_atomic(self._overrides_path, data)

    @staticmethod
    def _entry(channels: Dict[str, dict], chat_id: int) -> dict:
        return channels.setdefault(
            str(chat_id), {"window": "", "about_dub": False, "blocked": 0, "title": "", "samples": []}
        )

    # -- recording -------------------------------------------------------
    def record(self, chat_id: int, kind: str) -> None:
        code = _KIND_CODE[kind]
        with self._lock:
            channels = self._state()
            entry = self._entry(channels, chat_id)
            entry["window"] = (entry["window"] + code)[-WINDOW_SIZE:]
            self._save_state(channels)

    def set_about_dub(self, chat_id: int, value: bool) -> None:
        with self._lock:
            channels = self._state()
            self._entry(channels, chat_id)["about_dub"] = bool(value)
            self._save_state(channels)

    def record_block(self, chat_id: int, title: str, sample: str) -> None:
        with self._lock:
            channels = self._state()
            entry = self._entry(channels, chat_id)
            entry["blocked"] = int(entry.get("blocked", 0)) + 1
            entry["title"] = title or entry.get("title", "")
            if len(entry["samples"]) < MAX_SAMPLES and sample:
                entry["samples"].append(sample[:120])
            self._save_state(channels)

    # -- decisions -------------------------------------------------------
    def is_trusted(self, chat_id: int) -> bool:
        overrides = self._overrides()
        if chat_id in overrides["deny"]:
            return False
        if chat_id in overrides["allow"]:
            return True
        entry = self._state().get(str(chat_id))
        if not entry:
            return False
        window = entry.get("window", "")
        if "s" in window:
            return False
        if entry.get("about_dub"):
            return True
        dub, unmarked = window.count("d"), window.count("u")
        if dub < MIN_DUB_POSTS:
            return False
        return dub / (dub + unmarked) >= MIN_DUB_RATIO

    def allow(self, chat_id: int) -> None:
        with self._lock:
            data = self._overrides()
            data["deny"] = [c for c in data["deny"] if c != chat_id]
            if chat_id not in data["allow"]:
                data["allow"].append(chat_id)
            self._save_overrides(data)

    def deny(self, chat_id: int) -> None:
        with self._lock:
            data = self._overrides()
            data["allow"] = [c for c in data["allow"] if c != chat_id]
            if chat_id not in data["deny"]:
                data["deny"].append(chat_id)
            self._save_overrides(data)

    def blocked_report(self) -> Dict[int, dict]:
        report = {}
        for key, entry in self._state().items():
            if entry.get("blocked"):
                report[int(key)] = {
                    "title": entry.get("title", ""),
                    "blocked": int(entry["blocked"]),
                    "samples": list(entry.get("samples", [])),
                    "trusted": self.is_trusted(int(key)),
                }
        return report
