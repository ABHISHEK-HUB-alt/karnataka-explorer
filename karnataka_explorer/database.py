"""SQLite setup and connection helpers."""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


@contextmanager
def connect(database_path: str) -> Iterator[sqlite3.Connection]:
    """Open a row-aware SQLite connection with foreign key checks enabled."""
    path = Path(database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def initialize(database_path: str) -> None:
    """Create the schema and insert the bundled place catalogue once."""
    with connect(database_path) as db:
        db.executescript(
            """
            CREATE TABLE IF NOT EXISTS places (
                id INTEGER PRIMARY KEY,
                slug TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                district TEXT NOT NULL,
                region TEXT NOT NULL,
                category TEXT NOT NULL,
                summary TEXT NOT NULL,
                description TEXT NOT NULL,
                tags TEXT NOT NULL,
                best_time TEXT NOT NULL,
                duration TEXT NOT NULL,
                source_url TEXT NOT NULL,
                featured INTEGER NOT NULL DEFAULT 0 CHECK (featured IN (0, 1))
            );
            CREATE INDEX IF NOT EXISTS idx_places_region_category ON places(region, category);
            CREATE TABLE IF NOT EXISTS itinerary_items (
                session_id TEXT NOT NULL,
                place_id INTEGER NOT NULL REFERENCES places(id) ON DELETE CASCADE,
                added_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (session_id, place_id)
            );
            """
        )
        if db.execute("SELECT COUNT(*) FROM places").fetchone()[0] == 0:
            data_path = Path(__file__).parent / "data" / "places.json"
            places = json.loads(data_path.read_text(encoding="utf-8"))
            db.executemany(
                """INSERT INTO places
                   (slug, name, district, region, category, summary, description, tags,
                    best_time, duration, source_url, featured)
                   VALUES (:slug, :name, :district, :region, :category, :summary, :description,
                           :tags, :best_time, :duration, :source_url, :featured)""",
                places,
            )

