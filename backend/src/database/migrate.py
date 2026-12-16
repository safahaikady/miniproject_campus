"""Safe database upgrade.  Nothing is ever deleted.

    python src/database/migrate.py        (run from the backend folder)

The app also runs this automatically at start-up.  It
  1. backs up data/campusvoice.db before the first change,
  2. creates the knowledge tables (or adds missing columns to yours),
  3. adds the AI&ML and AI&DS departments if they are missing,
  4. loads backend/knowledge_seed.json for pages you have not crawled yet.
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import sys
import time

BACKEND = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PROJECT = os.path.dirname(BACKEND)
DB_PATH = os.path.join(PROJECT, "data", "campusvoice.db")
SEED_PATH = os.path.join(BACKEND, "knowledge_seed.json")

CHUNK_COLUMNS = {
    "topic": "TEXT", "section": "TEXT", "text": "TEXT", "source_url": "TEXT",
    "category": "TEXT", "content_hash": "TEXT", "origin": "TEXT",
    "updated_at": "TEXT", "text_kn": "TEXT", "text_tu": "TEXT",
}
FACULTY_COLUMNS = {
    "department": "TEXT", "name": "TEXT", "designation": "TEXT",
    "source_url": "TEXT", "origin": "TEXT", "updated_at": "TEXT",
}

DEPARTMENT_NAMES = {
    "cse": "Computer Science and Engineering",
    "ece": "Electronics and Communication Engineering",
    "aiml": "Artificial Intelligence and Machine Learning",
    "aids": "Artificial Intelligence and Data Science",
    "mech": "Mechanical Engineering",
    "civil": "Civil Engineering",
    "mba": "Master of Business Administration (MBA)",
}
NEW_DEPARTMENTS = [
    ("aiml", "B.E.", DEPARTMENT_NAMES["aiml"],
     "ಆರ್ಟಿಫಿಷಿಯಲ್ ಇಂಟೆಲಿಜೆನ್ಸ್ ಮತ್ತು ಮೆಷಿನ್ ಲರ್ನಿಂಗ್",
     "ಆರ್ಟಿಫಿಷಿಯಲ್ ಇಂಟೆಲಿಜೆನ್ಸ್ ಬೊಕ್ಕ ಮೆಷಿನ್ ಲರ್ನಿಂಗ್", "Mr. Raghavendra I. Hegde", "admin"),
    ("aids", "B.E.", DEPARTMENT_NAMES["aids"],
     "ಆರ್ಟಿಫಿಷಿಯಲ್ ಇಂಟೆಲಿಜೆನ್ಸ್ ಮತ್ತು ಡೇಟಾ ಸೈನ್ಸ್",
     "ಆರ್ಟಿಫಿಷಿಯಲ್ ಇಂಟೆಲಿಜೆನ್ಸ್ ಬೊಕ್ಕ ಡೇಟಾ ಸೈನ್ಸ್", "Dr. Tejaswini H (In-charge HOD)", "admin"),
]


def now() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S")


def text_hash(text: str) -> str:
    return hashlib.sha1(" ".join(text.lower().split()).encode("utf-8")).hexdigest()


def backup(db_path: str) -> str:
    """Copy the database using SQLite's own backup API."""
    target = f"{db_path}.backup-{time.strftime('%Y%m%d-%H%M%S')}"
    src, dst = sqlite3.connect(db_path), sqlite3.connect(target)
    try:
        src.backup(dst)
    finally:
        src.close()
        dst.close()
    return target


def _columns(con, table):
    return {r[1] for r in con.execute(f"PRAGMA table_info({table})")}


def ensure_tables(con) -> None:
    for table, columns in (("college_chunks", CHUNK_COLUMNS), ("college_faculty", FACULTY_COLUMNS),
                           ("college_chunks_archive", CHUNK_COLUMNS),
                           ("college_faculty_archive", FACULTY_COLUMNS)):
        con.execute(f"CREATE TABLE IF NOT EXISTS {table} (id INTEGER PRIMARY KEY AUTOINCREMENT)")
        have = _columns(con, table)
        for name, kind in columns.items():
            if name not in have:
                con.execute(f"ALTER TABLE {table} ADD COLUMN {name} {kind}")


def _needs_work(con, seed) -> bool:
    tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if not {"college_chunks", "college_faculty", "college_chunks_archive",
            "college_faculty_archive"} <= tables:
        return True
    if not set(CHUNK_COLUMNS) <= _columns(con, "college_chunks"):
        return True
    have = {r[0] for r in con.execute("SELECT code FROM departments")}
    if any(d[0] not in have for d in NEW_DEPARTMENTS):
        return True
    urls = {r[0] for r in con.execute("SELECT DISTINCT source_url FROM college_chunks")}
    return any(c["source_url"] not in urls for c in seed["chunks"])


def load_seed(con, seed) -> None:
    # Decide per page BEFORE inserting: a page already in your database is left alone.
    existing = {r[0] for r in con.execute("SELECT DISTINCT source_url FROM college_chunks")}
    for c in seed["chunks"]:
        if c["source_url"] in existing:
            continue
        con.execute(
            "INSERT INTO college_chunks (topic, section, text, source_url, category, content_hash,"
            " origin, updated_at, text_kn, text_tu) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (c["topic"], c["section"], c["text"], c["source_url"], c["category"],
             text_hash(c["text"]), "seed", now(), c.get("kn"), c.get("tu")))
    for code, info in seed["faculty"].items():
        department = DEPARTMENT_NAMES[code]
        if con.execute("SELECT 1 FROM college_faculty WHERE department=? OR source_url=?",
                       (department, info["source_url"])).fetchone():
            continue
        con.executemany(
            "INSERT INTO college_faculty (department, name, designation, source_url, origin, updated_at)"
            " VALUES (?,?,?,?,?,?)",
            [(department, n, d, info["source_url"], "seed", now()) for n, d in info["members"]])


def migrate(db_path: str = DB_PATH, seed_path: str = SEED_PATH, make_backup: bool = True) -> bool:
    """Upgrade the database.  Returns True if anything changed.  Safe to repeat."""
    with open(seed_path, encoding="utf-8") as f:
        seed = json.load(f)
    con = sqlite3.connect(db_path)
    try:
        if not _needs_work(con, seed):
            return False
        if make_backup:
            print("[migrate] backup written:", backup(db_path))
        with con:
            ensure_tables(con)
            con.executemany(
                "INSERT OR IGNORE INTO departments (code, programme, name_en, name_kn, name_tu,"
                " hod_name, location_id) VALUES (?,?,?,?,?,?,?)", NEW_DEPARTMENTS)
            load_seed(con, seed)
        return True
    finally:
        con.close()


if __name__ == "__main__":
    print("Database updated." if migrate() else "Database already up to date.")
    sys.exit(0)
