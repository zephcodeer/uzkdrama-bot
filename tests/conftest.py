"""Testlar hech qachon haqiqiy scripts/*.json fayllarga yozmasligi uchun."""

import sys
from pathlib import Path

import pytest

BASE_DIR = Path(__file__).resolve().parent.parent
for p in (BASE_DIR, BASE_DIR / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))


@pytest.fixture(autouse=True)
def _isolate_autopilot_files(tmp_path, monkeypatch):
    from scripts import autopilot_donor_listener as ap

    for name, fname in (
        ("UNRESOLVED_FILE", "unresolved.json"),
        ("TRUST_STATE_FILE", "trust_state.json"),
        ("TRUST_OVERRIDES_FILE", "trust_overrides.json"),
        ("PENDING_DROPS_FILE", "pending_drops.json"),
        ("RESTRICTED_CHANNELS_FILE", "restricted.json"),
        ("BLOCKED_REPORT_FILE", "blocked.json"),
    ):
        if hasattr(ap, name):
            monkeypatch.setattr(ap, name, tmp_path / fname)
    yield
