"""Hosted bot has no pending_drops.json: batch must be rebuilt from the admin message text."""

import importlib.util
import sys
from pathlib import Path

_BOT_PATH = Path(__file__).resolve().parent.parent / "bot.py"
_spec = importlib.util.spec_from_file_location("bot_real_for_dd_tests", _BOT_PATH)
bot = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = bot
_spec.loader.exec_module(bot)

TEXT = (
    "YANGI DORAMA TOPILDI\nNomi: Yangi Sarguzasht\nQism: 1-4 (720p) — jami 3 ta video\n"
    "Qismlar: 1=201, 2-3=202, 4=203\nStorage ID: 201\n"
)


def test_batch_line_is_parsed_into_items():
    item = bot._pending_item_from_text("201", TEXT)
    assert item["raw_title"] == "Yangi Sarguzasht"
    assert [(i["storage_msg_id"], i["ep_list"]) for i in item["items"]] == [(201, [1]), (202, [2, 3]), (203, [4])]
    assert bot._pending_all_eps(item) == [1, 2, 3, 4]


def test_legacy_single_message_still_works():
    item = bot._pending_item_from_text("55", "Nomi: Eski Dorama\nQism: 7 (1080p)\n")
    assert item["items"] == [{"storage_msg_id": 55, "ep_list": [7], "quality": "1080p", "size": 0}]


def test_non_contiguous_episode_list_is_not_expanded():
    item = bot._pending_item_from_text("9", "Nomi: X Dorama\nQism: 3-5 (720p)\nQismlar: 3,5=9\n")
    assert item["items"][0]["ep_list"] == [3, 5]
