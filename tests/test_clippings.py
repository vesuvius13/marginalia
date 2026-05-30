from datetime import datetime
from pathlib import Path

from marginalia.ingest import parse_clippings
from marginalia.store import connect, ingest_clippings, list_books, stats

FIXTURE = Path(__file__).parent / "fixtures" / "clippings_sample.txt"


def test_parse_clippings_counts():
    clippings = parse_clippings(FIXTURE)
    kinds = [c.kind for c in clippings]
    assert kinds.count("highlight") == 3
    assert kinds.count("note") == 1
    # Bookmark is skipped.
    assert "bookmark" not in kinds


def test_parse_clippings_fields():
    clippings = parse_clippings(FIXTURE)
    austen = next(c for c in clippings if "Pride" in c.title)
    assert austen.author == "Jane Austen"
    assert austen.kind == "highlight"
    assert austen.location == "88-89"
    assert austen.page is None
    assert austen.added_at == datetime(2025, 5, 17, 21, 32, 17)
    assert "single man in possession" in austen.text


def test_ingest_attaches_note_to_highlight(tmp_path):
    db = tmp_path / "test.db"
    conn = connect(db)
    clippings = parse_clippings(FIXTURE)
    result = ingest_clippings(conn, clippings)
    assert result["inserted"] == 4  # 3 highlights + 1 note merged onto an existing highlight

    s = stats(conn)
    assert s["books"] == 3
    assert s["highlights"] == 3

    # The note "cf. illusory truth effect" should be attached to the Kahneman highlight.
    row = conn.execute(
        "SELECT note FROM highlights WHERE text LIKE '%falsehoods%'"
    ).fetchone()
    assert row["note"] == "cf. illusory truth effect"


def test_ingest_is_idempotent(tmp_path):
    db = tmp_path / "test.db"
    conn = connect(db)
    clippings = parse_clippings(FIXTURE)
    first = ingest_clippings(conn, clippings)
    second = ingest_clippings(conn, clippings)
    assert second["inserted"] == 0
    assert second["skipped"] == first["inserted"]


def test_list_books_returns_counts(tmp_path):
    db = tmp_path / "test.db"
    conn = connect(db)
    ingest_clippings(conn, parse_clippings(FIXTURE))
    books = list_books(conn, sort="most_highlighted")
    titles = [b["title"] for b in books]
    assert "Thinking, Fast and Slow" in titles
    assert all(b["highlight_count"] >= 1 for b in books)
