
import json
import sqlite3
from pathlib import Path
from datetime import datetime

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = BACKEND_DIR.parent

INPUT_FILE = BACKEND_DIR / "crawler" / "pages" / "college_chunks.json"
DB_FILE = PROJECT_DIR / "data" / "campusvoice.db"


def store_chunks():

    print("JSON file:", INPUT_FILE)
    print("Database:", DB_FILE)

    if not INPUT_FILE.exists():
        print("ERROR: college_chunks.json not found!")
        return

    if not DB_FILE.exists():
        print("ERROR: campusvoice.db not found!")
        return

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        chunks = json.load(file)

    connection = sqlite3.connect(DB_FILE)
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS college_chunks (
            id TEXT PRIMARY KEY,
            topic TEXT,
            section TEXT,
            text TEXT NOT NULL,
            source_url TEXT,
            updated_at TEXT
        )
    """)

    for chunk in chunks:
        chunk_id = str(chunk.get("id", ""))

        if not chunk_id or not chunk.get("text", "").strip():
            continue

        cursor.execute("""
            INSERT INTO college_chunks
            (id, topic, section, text, source_url, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                topic = excluded.topic,
                section = excluded.section,
                text = excluded.text,
                source_url = excluded.source_url,
                updated_at = excluded.updated_at
        """, (
            chunk_id,
            chunk.get("topic", ""),
            chunk.get("section", ""),
            chunk.get("text", ""),
            chunk.get("source_url", ""),
            datetime.now().isoformat(timespec="seconds")
        ))

    connection.commit()

    cursor.execute("SELECT COUNT(*) FROM college_chunks")
    total = cursor.fetchone()[0]

    connection.close()

    print("\n========== SQLITE IMPORT SUCCESS ==========")
    print("Chunks processed:", len(chunks))
    print("Total chunks stored:", total)


if __name__ == "__main__":
    store_chunks()
