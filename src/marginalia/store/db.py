"""SQLite store for books and highlights."""

from __future__ import annotations

import re
import sqlite3
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path

from marginalia.config import DEFAULT_DB_PATH, ensure_data_dir
from marginalia.ingest.clippings import Clipping

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    id            INTEGER PRIMARY KEY,
    title         TEXT NOT NULL,
    author        TEXT,
    UNIQUE(title, author)
);

CREATE TABLE IF NOT EXISTS highlights (
    id             INTEGER PRIMARY KEY,
    book_id        INTEGER NOT NULL REFERENCES books(id),
    kind           TEXT NOT NULL,
    text           TEXT NOT NULL,
    note           TEXT,
    page           TEXT,
    location       TEXT,
    added_at       TIMESTAMP,
    embedding      BLOB,
    UNIQUE(book_id, kind, text, location)
);

CREATE INDEX IF NOT EXISTS idx_highlights_book ON highlights(book_id);
CREATE INDEX IF NOT EXISTS idx_highlights_added_at ON highlights(added_at);

CREATE VIRTUAL TABLE IF NOT EXISTS highlights_fts USING fts5(
    text, note, content='highlights', content_rowid='id', tokenize='porter unicode61'
);

CREATE TRIGGER IF NOT EXISTS highlights_fts_insert
AFTER INSERT ON highlights BEGIN
    INSERT INTO highlights_fts(rowid, text, note) VALUES (new.id, new.text, COALESCE(new.note, ''));
END;

CREATE TRIGGER IF NOT EXISTS highlights_fts_delete
AFTER DELETE ON highlights BEGIN
    INSERT INTO highlights_fts(highlights_fts, rowid, text, note)
        VALUES('delete', old.id, old.text, COALESCE(old.note, ''));
END;

CREATE TRIGGER IF NOT EXISTS highlights_fts_update
AFTER UPDATE ON highlights BEGIN
    INSERT INTO highlights_fts(highlights_fts, rowid, text, note)
        VALUES('delete', old.id, old.text, COALESCE(old.note, ''));
    INSERT INTO highlights_fts(rowid, text, note)
        VALUES (new.id, new.text, COALESCE(new.note, ''));
END;
"""


def connect(db_path: Path | None = None) -> sqlite3.Connection:
    path = Path(db_path) if db_path else DEFAULT_DB_PATH
    if path == DEFAULT_DB_PATH:
        ensure_data_dir()
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)
    conn.commit()


def ingest_clippings(conn: sqlite3.Connection, clippings: Iterable[Clipping]) -> dict[str, int]:
    """Insert clippings into the store. Returns counts of inserts and skips."""
    init_schema(conn)
    inserted = skipped = 0

    # Notes get attached to a highlight at the same location when possible; otherwise stored as
    # a standalone "note" record. We do this in two passes so highlights exist before notes.
    clippings = list(clippings)
    highlights = [c for c in clippings if c.kind == "highlight"]
    notes = [c for c in clippings if c.kind == "note"]

    for c in highlights:
        book_id = _upsert_book(conn, c.title, c.author)
        try:
            conn.execute(
                """
                INSERT INTO highlights (book_id, kind, text, page, location, added_at)
                VALUES (?, 'highlight', ?, ?, ?, ?)
                """,
                (book_id, c.text, c.page, c.location, _iso(c.added_at)),
            )
            inserted += 1
        except sqlite3.IntegrityError:
            skipped += 1

    for n in notes:
        book_id = _upsert_book(conn, n.title, n.author)
        match_id = _find_highlight_for_note(conn, book_id, n.location)
        if match_id is not None:
            existing = conn.execute(
                "SELECT note FROM highlights WHERE id = ?", (match_id,)
            ).fetchone()
            if existing["note"] == n.text:
                skipped += 1
            else:
                conn.execute(
                    "UPDATE highlights SET note = ? WHERE id = ?", (n.text, match_id)
                )
                inserted += 1
            continue
        try:
            conn.execute(
                """
                INSERT INTO highlights (book_id, kind, text, page, location, added_at)
                VALUES (?, 'note', ?, ?, ?, ?)
                """,
                (book_id, n.text, n.page, n.location, _iso(n.added_at)),
            )
            inserted += 1
        except sqlite3.IntegrityError:
            skipped += 1

    conn.commit()
    return {"inserted": inserted, "skipped": skipped, "total": len(clippings)}


def _iso(dt: datetime | None) -> str | None:
    return dt.isoformat() if dt is not None else None


def _find_highlight_for_note(
    conn: sqlite3.Connection, book_id: int, note_location: str | None
) -> int | None:
    """Find the highlight a note belongs to. Kindle notes point to a single location;
    highlights span a range. We match exactly first, then by numeric inclusion."""
    if not note_location:
        return None
    row = conn.execute(
        "SELECT id FROM highlights WHERE book_id = ? AND location = ? AND kind = 'highlight'",
        (book_id, note_location),
    ).fetchone()
    if row is not None:
        return row["id"]

    note_pos = _parse_first_int(note_location)
    if note_pos is None:
        return None
    rows = conn.execute(
        "SELECT id, location FROM highlights WHERE book_id = ? AND kind = 'highlight'",
        (book_id,),
    ).fetchall()
    for r in rows:
        rng = _parse_location_range(r["location"])
        if rng is not None and rng[0] <= note_pos <= rng[1]:
            return r["id"]
    return None


_RANGE_RE = re.compile(r"^\s*(\d+)\s*-\s*(\d+)\s*$")
_SINGLE_RE = re.compile(r"^\s*(\d+)\s*$")


def _parse_first_int(s: str | None) -> int | None:
    if not s:
        return None
    m = re.search(r"\d+", s)
    return int(m.group()) if m else None


def _parse_location_range(s: str | None) -> tuple[int, int] | None:
    if not s:
        return None
    m = _RANGE_RE.match(s)
    if m:
        return int(m.group(1)), int(m.group(2))
    m = _SINGLE_RE.match(s)
    if m:
        v = int(m.group(1))
        return v, v
    return None


def _upsert_book(conn: sqlite3.Connection, title: str, author: str | None) -> int:
    row = conn.execute(
        "SELECT id FROM books WHERE title = ? AND author IS ?", (title, author)
    ).fetchone()
    if row is not None:
        return row["id"]
    cur = conn.execute("INSERT INTO books (title, author) VALUES (?, ?)", (title, author))
    return cur.lastrowid


def stats(conn: sqlite3.Connection) -> dict[str, int]:
    init_schema(conn)
    return {
        "books": conn.execute("SELECT COUNT(*) FROM books").fetchone()[0],
        "highlights": conn.execute(
            "SELECT COUNT(*) FROM highlights WHERE kind = 'highlight'"
        ).fetchone()[0],
        "notes": conn.execute(
            "SELECT COUNT(*) FROM highlights WHERE kind = 'note' OR note IS NOT NULL"
        ).fetchone()[0],
        "with_embedding": conn.execute(
            "SELECT COUNT(*) FROM highlights WHERE embedding IS NOT NULL"
        ).fetchone()[0],
    }


def list_books(conn: sqlite3.Connection, sort: str = "most_highlighted") -> list[dict]:
    init_schema(conn)
    order = {
        "most_highlighted": "highlight_count DESC, title ASC",
        "title": "title ASC",
        "recent": "last_highlight_at DESC NULLS LAST, title ASC",
    }.get(sort, "highlight_count DESC")

    rows = conn.execute(f"""
        SELECT
            b.id, b.title, b.author,
            COUNT(h.id) FILTER (WHERE h.kind = 'highlight') AS highlight_count,
            MAX(h.added_at) AS last_highlight_at
        FROM books b
        LEFT JOIN highlights h ON h.book_id = b.id
        GROUP BY b.id
        ORDER BY {order}
    """).fetchall()
    return [dict(r) for r in rows]
