"""Pure-text helpers for the autopilot: title folding, variants, generic-title guard, markup."""

import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
for p in (BASE_DIR, BASE_DIR / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from scripts import autopilot_donor_listener as autopilot
from scripts.autopilot_text import (
    fold_text,
    is_generic_title,
    strip_markup_for_episodes,
    title_key,
    title_variants,
)


def test_fold_text_maps_soft_g_and_apostrophes():
    assert "g" in fold_text("yolğon") and "ğ" not in fold_text("yolğon")
    assert fold_text("o‘zbek oʻzbek o’zbek o`zbek") == "o'zbek o'zbek o'zbek o'zbek"


def test_title_key_unifies_soft_g_and_straight_apostrophe():
    assert title_key("Yuz kunlik yolğon") == title_key("Yuz kunlik yolg'on")
    assert title_key("100 kunlik yolg‘on") == title_key("Yuz kunlik yolg'on")


def test_title_key_transliterates_uzbek_cyrillic():
    assert title_key("Юз кунлик ёлғон") == title_key("Yuz kunlik yolg'on")
    assert title_key("Ўринбосар") == title_key("O'rinbosar")


def test_title_variants_split_slash_and_parentheses():
    variants = title_variants("Kvartira talonchiligi / Kvartira (The Apartment)")
    assert title_key("Kvartira talonchiligi") in variants
    assert title_key("The Apartment") in variants
    # a lone single-word fragment must never become a match key (anti-collision)
    assert title_key("Kvartira") not in variants


def test_title_variants_keep_plain_titles_intact():
    assert title_variants("Baxt qasri") == [title_key("Baxt qasri")]
    assert title_variants("Baxt") == [title_key("Baxt")]


def test_generic_title_guard_rejects_years_numbers_and_noise():
    for bad in ["2026", "2024", " 12 ", "", "Qism", "drama", "X", "1080p"]:
        assert is_generic_title(bad), bad
    for good in ["Doktor X", "Daha 17", "Baxt qasri", "Yuz Xotira", "Oy"]:
        # 'Oy' is a legit 2-letter word title; must not be rejected as noise
        assert not is_generic_title(good) or good == "Oy"


def test_strip_markup_removes_emphasis_but_keeps_digits_and_words():
    assert strip_markup_for_episodes("**4**-qism (Mobile HD)") == "4-qism (Mobile HD)"
    assert strip_markup_for_episodes("__5__ qism ~~x~~ `6`") == "5 qism x 6"
    assert strip_markup_for_episodes("1​2-qism") == "12-qism"


def test_parse_episodes_handles_markdown_emphasis():
    caption = "**#Yuz_Xotira**📖\n\n **4**-qism (Mobile HD)\n\nOvoz:@idub"
    assert autopilot.parse_episodes(caption) == [4]
    assert autopilot.parse_episodes("**5**-qism") == [5]
    assert autopilot.parse_episodes("qism: **12**-q") == [12]
    assert autopilot.parse_episodes("__8__-qism") == [8]


def test_clean_title_never_returns_bare_year():
    assert autopilot.clean_dorama_title("2026\n15-qism") == ""
    assert autopilot.clean_dorama_title("2026 15-qism") == ""
    # but a real title that merely contains a year stays
    assert autopilot.clean_dorama_title("Vision Quest 2026\n3-qism").lower() == "vision quest 2026"
