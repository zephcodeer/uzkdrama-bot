"""Channel reputation: learn which donor channels are genuinely Uzbek-dubbed."""

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
for p in (BASE_DIR, BASE_DIR / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from scripts.autopilot_trust import ChannelReputation


def make(tmp_path):
    return ChannelReputation(tmp_path / "rep.json", tmp_path / "overrides.json")


def test_new_channel_is_not_trusted(tmp_path):
    assert make(tmp_path).is_trusted(-1001) is False


def test_dub_marked_posts_build_trust_without_subtitles(tmp_path):
    rep = make(tmp_path)
    for _ in range(6):
        rep.record(-1001, "dub")
    assert rep.is_trusted(-1001) is True


def test_a_single_subtitle_post_revokes_trust(tmp_path):
    rep = make(tmp_path)
    for _ in range(8):
        rep.record(-1001, "dub")
    rep.record(-1001, "sub")
    assert rep.is_trusted(-1001) is False


def test_mixed_channel_with_low_dub_ratio_is_not_trusted(tmp_path):
    rep = make(tmp_path)
    for _ in range(5):
        rep.record(-1001, "dub")
    for _ in range(30):
        rep.record(-1001, "unmarked")
    assert rep.is_trusted(-1001) is False


def test_about_text_marks_channel_as_dubbed(tmp_path):
    rep = make(tmp_path)
    rep.set_about_dub(-1001, True)
    assert rep.is_trusted(-1001) is True
    rep.record(-1001, "sub")
    assert rep.is_trusted(-1001) is False


def test_overrides_beat_everything(tmp_path):
    rep = make(tmp_path)
    for _ in range(10):
        rep.record(-1002, "dub")
    rep.deny(-1002)
    assert rep.is_trusted(-1002) is False
    rep.allow(-1003)
    rep.record(-1003, "sub")
    assert rep.is_trusted(-1003) is True
    rep.allow(-1002)
    assert rep.is_trusted(-1002) is True


def test_state_persists_across_instances(tmp_path):
    rep = make(tmp_path)
    for _ in range(6):
        rep.record(-1001, "dub")
    rep.allow(-1005)
    again = make(tmp_path)
    assert again.is_trusted(-1001) is True
    assert again.is_trusted(-1005) is True


def test_blocked_report_counts_and_keeps_few_samples(tmp_path):
    rep = make(tmp_path)
    for i in range(7):
        rep.record_block(-1001, "Kuz nolasi", f"caption {i}")
    report = rep.blocked_report()
    assert report[-1001]["blocked"] == 7
    assert report[-1001]["title"] == "Kuz nolasi"
    assert len(report[-1001]["samples"]) <= 3


def test_window_forgets_old_subtitle_marks(tmp_path):
    rep = make(tmp_path)
    rep.record(-1001, "sub")
    for _ in range(120):
        rep.record(-1001, "dub")
    assert rep.is_trusted(-1001) is True
