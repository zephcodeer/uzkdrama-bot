"""Admin dorama nomini o'zgartirishi: validatsiya, to'qnashuv, taxallus."""

import asyncio
import sqlite3
from unittest.mock import patch

import database as db


def make(tmp_path):
    path = tmp_path / "d.db"
    with sqlite3.connect(path) as c:
        c.executescript(
            "CREATE TABLE doramas (id INTEGER PRIMARY KEY, code INTEGER, title TEXT, aliases TEXT);"
            "INSERT INTO doramas VALUES (1, 10, 'Kambag', 'Poor One');"
            "INSERT INTO doramas VALUES (2, 11, 'Baxt Qasri', '');"
        )
    return path


def rename(path, did, title):
    async def go():
        with patch.object(db, "DB_PATH", path):
            return await db.rename_dorama(did, title)
    return asyncio.run(go())


def row(path, did):
    with sqlite3.connect(path) as c:
        return c.execute("SELECT title, aliases FROM doramas WHERE id=?", (did,)).fetchone()


def test_rename_keeps_old_title_as_alias(tmp_path):
    p = make(tmp_path)
    r = rename(p, 1, "  Kambag   Qiz  ")
    assert r == {"ok": True, "old": "Kambag", "new": "Kambag Qiz"}
    assert row(p, 1) == ("Kambag Qiz", "Poor One, Kambag")


def test_conflict_with_other_dorama_is_rejected(tmp_path):
    p = make(tmp_path)
    r = rename(p, 1, "baxt qasri")
    assert r["ok"] is False and r["reason"] == "conflict" and r["other_code"] == 11
    assert row(p, 1)[0] == "Kambag"


def test_invalid_inputs(tmp_path):
    p = make(tmp_path)
    assert rename(p, 1, "x")["reason"] == "length"
    assert rename(p, 1, "a" * 121)["reason"] == "length"
    assert rename(p, 1, "Kambag")["reason"] == "same"
    assert rename(p, 99, "Yangi Nom")["reason"] == "not_found"
