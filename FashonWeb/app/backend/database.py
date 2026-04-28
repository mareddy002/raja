import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "fashion.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db()
    cursor = conn.cursor()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS garments (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            filename    TEXT NOT NULL,
            image_path  TEXT NOT NULL,
            garment_type TEXT,
            style       TEXT,
            material    TEXT,
            color       TEXT,
            pattern     TEXT,
            season      TEXT,
            occasion    TEXT,
            consumer_profile TEXT,
            trend_notes TEXT,
            location_context TEXT,
            description TEXT,
            raw_json    TEXT,
            created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS annotations (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            garment_id  INTEGER NOT NULL REFERENCES garments(id) ON DELETE CASCADE,
            tags        TEXT,
            notes       TEXT,
            created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE INDEX IF NOT EXISTS idx_garments_color   ON garments(color);
        CREATE INDEX IF NOT EXISTS idx_garments_season  ON garments(season);
        CREATE INDEX IF NOT EXISTS idx_garments_type    ON garments(garment_type);
        CREATE INDEX IF NOT EXISTS idx_annotations_gid  ON annotations(garment_id);
    """)

    conn.commit()
    conn.close()
