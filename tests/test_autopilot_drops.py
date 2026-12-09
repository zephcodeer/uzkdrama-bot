"""Direct-drop batches: many videos dropped at once must be understood together."""

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
for p in (BASE_DIR, BASE_DIR / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from scripts import autopilot_donor_listener as ap
from scripts.autopilot_drops import DropItem, pending_entry, resolve_batch


def item(msg_id, text="", filename="", grouped_id=None, quality="720p", size=1000, date=0):
    return DropItem(msg_id=msg_id, text=text, filename=filename, grouped_id=grouped_id, quality=quality, size=size, date=date, is_micro=False)


def resolve(items):
    return resolve_batch(items, title_fn=ap.clean_dorama_title, episodes_fn=lambda t: ap.parse_episodes(t, is_micro=False, allow_large_explicit_range=True))


def test_each_captioned_video_resolves_independently_and_sorted():
    batch = resolve([
        item(12, "Doktor X\n3-qism"),
        item(10, "Doktor X\n1-qism"),
        item(11, "Doktor X\n2-qism"),
    ])
    assert [(r.item.msg_id, r.title, r.eps) for r in batch.ready] == [
        (10, "Doktor X", [1]), (11, "Doktor X", [2]), (12, "Doktor X", [3]),
    ]
    assert batch.unparsed == []


def test_album_members_inherit_title_from_captioned_sibling():
    batch = resolve([
        item(20, "Baxt Qasri\n1-qism", grouped_id=9),
        item(21, "", filename="video_2.mp4", grouped_id=9),
        item(22, "", filename="3-qism.mp4", grouped_id=9),
    ])
    assert [(r.item.msg_id, r.title) for r in batch.ready] == [(20, "Baxt Qasri"), (22, "Baxt Qasri")]
    assert [u.msg_id for u in batch.unparsed] == [21]


def test_filename_supplies_episode_when_caption_is_empty():
    batch = resolve([item(30, "", filename="Doktor_X_Oq_Mafiya_11_qism_1080p.mp4")])
    assert batch.ready[0].eps == [11]
    assert "doktor x" in batch.ready[0].title.lower()


def test_year_only_caption_is_not_a_title():
    batch = resolve([item(40, "2026\n15-qism")])
    assert batch.ready == []
    assert [u.msg_id for u in batch.unparsed] == [40]


def test_markdown_bold_episode_is_understood():
    batch = resolve([item(50, "**#Yuz_Xotira**\n\n **4**-qism (Mobile HD)")])
    assert batch.ready[0].eps == [4]
    assert batch.ready[0].title == "Yuz Xotira"


def test_group_by_title_key_merges_spelling_variants():
    batch = resolve([
        item(60, "Yuz kunlik yolğon\n1-qism"),
        item(61, "Yuz kunlik yolg'on\n2-qism"),
    ])
    groups = batch.by_title()
    assert len(groups) == 1
    assert [r.eps for r in next(iter(groups.values()))] == [[1], [2]]


def test_pending_entry_is_legacy_compatible_and_lists_every_item():
    batch = resolve([item(70, "Baxt Qasri\n1-qism", quality="1080p", size=5), item(71, "Baxt Qasri\n2-qism", quality="720p", size=7)])
    group = next(iter(batch.by_title().values()))
    entry = pending_entry(group)
    assert entry["raw_title"] == "Baxt Qasri"
    assert entry["storage_msg_id"] == 70 and entry["ep_list"] == [1]
    assert [(i["storage_msg_id"], i["ep_list"], i["quality"], i["size"]) for i in entry["items"]] == [
        (70, [1], "1080p", 5), (71, [2], "720p", 7),
    ]
