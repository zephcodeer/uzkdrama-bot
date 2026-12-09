"""Pure text helpers shared by the autopilot (no Telegram / DB side effects).

Everything here is deterministic so it can be unit-tested without a session:
title folding (soft g, apostrophes, Uzbek Cyrillic), match-key variants for
composite titles, a generic-title guard, and markdown stripping for episode
parsing.
"""

from __future__ import annotations

import re
import unicodedata
from typing import List

_ZERO_WIDTH = re.compile("[​‌‍‎‏⁠﻿]")
_APOSTROPHES = re.compile("[ʻʼ‘’‛ʹ′`´]")

# Soft-g and friends: the donor channels mix 'ğ' into otherwise Latin Uzbek text.
_LATIN_FOLD = str.maketrans(
    {"ğ": "g", "Ğ": "G", "ǧ": "g", "ġ": "g", "ĝ": "g", "ı": "i", "İ": "I", "ş": "sh", "Ş": "Sh", "ç": "ch", "Ç": "Ch"}
)

# Uzbek Cyrillic -> Latin (matches the bot's apostrophe-free search keys).
_CYRILLIC = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo", "ж": "j",
    "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o",
    "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f", "х": "x", "ц": "ts",
    "ч": "ch", "ш": "sh", "щ": "shch", "ъ": "", "ь": "", "ы": "i", "э": "e", "ю": "yu",
    "я": "ya", "ў": "o'", "ғ": "g'", "қ": "q", "ҳ": "h",
}

_GENERIC_WORDS = frozenset(
    {
        "qism", "qisim", "seriya", "ep", "episode", "drama", "dorama", "kino", "serial",
        "film", "premyera", "yangi", "new", "uzbek", "tilida", "uzbek tilida", "hd",
    }
)
_YEAR_ONLY = re.compile(r"^(?:19|20)\d{2}$")
_QUALITY_ONLY = re.compile(r"^\d{3,4}p$")
_MIN_VARIANT_TOKENS = 2
_MIN_BASE_LEN = 4


def fold_text(text: str) -> str:
    """Lower-case, NFKC-fold, transliterate Cyrillic and unify apostrophes."""
    if not text:
        return ""
    folded = unicodedata.normalize("NFKC", text)
    folded = _ZERO_WIDTH.sub("", folded)
    folded = folded.translate(_LATIN_FOLD).lower()
    folded = _APOSTROPHES.sub("'", folded)
    if re.search("[Ѐ-ӿ]", folded):
        folded = "".join(_CYRILLIC.get(ch, ch) for ch in folded)
    return folded


def _normalize_key(text: str) -> str:
    """Delegate to the bot's own search normaliser so DB rows and posts agree."""
    try:
        from database import normalize_search_text
    except Exception:  # pragma: no cover - database import is always available in prod
        normalize_search_text = None
    if normalize_search_text is not None:
        return normalize_search_text(text)
    plain = re.sub(r"['`]", "", text)
    plain = re.sub(r"[\-_/()\[\].,:;!?+]", " ", plain)
    return re.sub(r"\s+", " ", plain).strip()


def title_key(text: str) -> str:
    """Canonical comparison key for a dorama title or alias."""
    return _normalize_key(fold_text(text))


def title_variants(title: str) -> List[str]:
    """Match keys for a (possibly composite) title.

    'Kvartira talonchiligi / Kvartira (The Apartment)' yields the full key plus
    'kvartira talonchiligi' and 'the apartment'. Fragments with fewer than two
    tokens are dropped so that a lone word never links two different doramas.
    """
    seen: List[str] = []

    def add(candidate: str, *, force: bool = False) -> None:
        key = title_key(candidate)
        if not key or key in seen:
            return
        if force or len(key.split()) >= _MIN_VARIANT_TOKENS:
            seen.append(key)

    add(title, force=True)
    base_key = title_key(re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", fold_text(title)))
    if len(base_key) >= _MIN_BASE_LEN and base_key not in seen:
        seen.append(base_key)
    folded = fold_text(title)
    for segment in re.split(r"\s*[/|]\s*|\s+[-–—]\s+", folded):
        outer = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", segment)
        add(outer)
        for inner in re.findall(r"[(\[]([^)\]]*)[)\]]", segment):
            add(inner)
    return seen


def is_generic_title(text: str) -> bool:
    """True when the text cannot identify a dorama (empty, a year, noise word...)."""
    key = title_key(text)
    if not key:
        return True
    compact = key.strip()
    if _YEAR_ONLY.match(compact) or _QUALITY_ONLY.match(compact):
        return True
    letters = re.sub(r"[^a-z]", "", compact)
    if len(letters) < 2:
        return True
    return compact in _GENERIC_WORDS


def strip_markup_for_episodes(text: str) -> str:
    """Drop Telegram/markdown emphasis so '**4**-qism' parses like '4-qism'."""
    if not text:
        return ""
    cleaned = _ZERO_WIDTH.sub("", text)
    cleaned = re.sub(r"[*~`]+", "", cleaned)
    cleaned = re.sub(r"_+", " ", cleaned)
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    return "\n".join(line.strip() for line in cleaned.split("\n")).strip()
