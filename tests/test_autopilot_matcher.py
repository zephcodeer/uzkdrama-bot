"""find_dorama_id must link the same drama across spelling/script variants."""

import asyncio
import sqlite3
import sys
from pathlib import Path

import aiosqlite

BASE_DIR = Path(__file__).resolve().parent.parent
for p in (BASE_DIR, BASE_DIR / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from scripts import autopilot_donor_listener as autopilot


def _make_db(path: Path, rows):
    with sqlite3.connect(path) as db:
        db.executescript(
            """
            CREATE TABLE doramas (
                id INTEGER PRIMARY KEY AUTOINCREMENT, code INTEGER UNIQUE, title TEXT,
                slug TEXT UNIQUE, status TEXT, country TEXT, total_episodes INTEGER DEFAULT 0,
                views INTEGER DEFAULT 0, category TEXT, genre TEXT, description TEXT, aliases TEXT
            );
            CREATE TABLE episodes (
                id INTEGER PRIMARY KEY AUTOINCREMENT, dorama_id INTEGER, episode_number INTEGER,
                channel_message_id INTEGER, quality TEXT, file_size INTEGER,
                UNIQUE(dorama_id, episode_number)
            );
            """
        )
        for idx, (title, aliases) in enumerate(rows, start=1):
            db.execute(
                "INSERT INTO doramas (code, title, slug, status, category, aliases) VALUES (?,?,?,?,?,?)",
                (100 + idx, title, f"slug-{idx}", "Ongoing", "korea", aliases),
            )


def _find(path: Path, raw: str):
    async def run():
        async with aiosqlite.connect(path) as db:
            return await autopilot.find_dorama_id(db, raw)

    return asyncio.run(run())


CATALOG = [
    ("100 kunlik yolg'on (100 Days of Deception)", "100 Days of Deception, Yuz kunlik yolg'on, Yuz kunlik yolgon"),
    ("Kvartira talonchiligi / Kvartira (The Apartment)", ""),
    ("Baxt qasri", ""),
    ("Daha 17 (Hali 17)", "Hali 17"),
    ("Doktor X: Oq xalatli mafia", ""),
]


def test_soft_g_variant_links_to_existing_dorama(tmp_path):
    db = tmp_path / "d.db"
    _make_db(db, CATALOG)
    assert _find(db, "Yuz kunlik yolğon 16-qism") == 1
    assert _find(db, "100 kunlik yolğon") == 1


def test_cyrillic_post_links_to_latin_title(tmp_path):
    db = tmp_path / "d.db"
    _make_db(db, CATALOG)
    assert _find(db, "Юз кунлик ёлғон 3-қисм") == 1


def test_composite_title_matches_its_first_half(tmp_path):
    db = tmp_path / "d.db"
    _make_db(db, CATALOG)
    assert _find(db, "Kvartira Talonchiligi 3-qism") == 2
    assert _find(db, "The Apartment") == 2


def test_single_word_never_collides_with_longer_title(tmp_path):
    db = tmp_path / "d.db"
    _make_db(db, CATALOG)
    assert _find(db, "Baxt") is None
    assert _find(db, "Kvartira") is None


def test_different_season_number_does_not_match(tmp_path):
    db = tmp_path / "d.db"
    _make_db(db, CATALOG)
    assert _find(db, "Daha 17") == 4
    assert _find(db, "Daha 18") is None


def test_index_sees_rows_inserted_after_first_lookup(tmp_path):
    db = tmp_path / "d.db"
    _make_db(db, CATALOG)
    assert _find(db, "Yangi Dorama Nomi") is None
    with sqlite3.connect(db) as conn:
        conn.execute(
            "INSERT INTO doramas (code, title, slug, status, category, aliases) VALUES (900,'Yangi Dorama Nomi','yangi','Ongoing','korea','')"
        )
    assert _find(db, "Yangi Dorama Nomi") == 6


def test_index_sees_alias_edits_after_first_lookup(tmp_path):
    db = tmp_path / "d.db"
    _make_db(db, CATALOG)
    assert _find(db, "Oq Mafiya Doktori") is None
    with sqlite3.connect(db) as conn:
        conn.execute("UPDATE doramas SET aliases = 'Oq Mafiya Doktori' WHERE id = 5")
    assert _find(db, "Oq Mafiya Doktori") == 5
