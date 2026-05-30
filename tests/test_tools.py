"""Smoke tests for the MCP tools (the layer the server registers).

We point MARGINALIA_DB at a tmp file, ingest the fixture, and call each tool.
"""

from __future__ import annotations

import importlib
from pathlib import Path

import pytest

FIXTURE = Path(__file__).parent / "fixtures" / "clippings_sample.txt"


@pytest.fixture()
def library(tmp_path, monkeypatch):
    db_path = tmp_path / "lib.db"
    monkeypatch.setenv("MARGINALIA_DB", str(db_path))
    # Re-import config/store so DEFAULT_DB_PATH picks up the env var.
    import marginalia.config as cfg
    importlib.reload(cfg)
    import marginalia.store.db as dbmod
    importlib.reload(dbmod)
    import marginalia.store as store
    importlib.reload(store)
    import marginalia.tools as tools
    importlib.reload(tools)

    from marginalia.ingest import parse_clippings

    conn = store.connect(db_path)
    store.ingest_clippings(conn, parse_clippings(FIXTURE))
    conn.close()
    return tools


def test_list_books(library):
    out = library.list_books(sort="title")
    assert "Pride and Prejudice" in out
    assert "Thinking, Fast and Slow" in out
    assert "3 books" in out


def test_search_highlights_lexical(library):
    out = library.search_highlights("falsehoods", semantic=False)
    assert "falsehoods" in out
    assert "Kahneman" in out


def test_search_highlights_no_match(library):
    out = library.search_highlights("blockchain quantum", semantic=False)
    assert "No highlights matched" in out


def test_get_book_highlights_fuzzy(library):
    out = library.get_book_highlights("infinity")
    assert "Deutsch" in out
    assert "Problems are inevitable" in out


def test_find_passages_about_groups_by_book(library):
    out = library.find_passages_about("truth", group_by_book=True, limit_per_book=5)
    # The Kahneman highlight mentions "truth"; should appear under that book.
    assert "Thinking, Fast and Slow" in out


def test_library_stats(library):
    out = library.library_stats(by="year")
    assert "**3** books" in out
    assert "By year" in out
    assert "2025" in out


def test_recommend_books_default(library):
    out = library.recommend_books(n=3)
    assert "Book recommendations brief" in out
    assert "Recommend **3** books" in out
    assert "Most-highlighted books" in out
    # Excluded section lists titles already in the library.
    assert "Already read" in out
    assert "Thinking, Fast and Slow" in out
    assert "Representative passages" in out


def test_recommend_books_with_focus(library):
    out = library.recommend_books(n=4, focus="cognitive bias")
    assert "focus on **cognitive bias**" in out
    assert "relating to *cognitive bias*" in out


def test_recommend_books_no_exclude(library):
    out = library.recommend_books(n=2, exclude_read=False)
    assert "Already read" not in out
    assert "Do not recommend" not in out


def test_get_highlight_context(library):
    # Find a highlight id, then ask for context around it.
    import sqlite3
    from marginalia.config import DEFAULT_DB_PATH
    conn = sqlite3.connect(DEFAULT_DB_PATH)
    row = conn.execute(
        "SELECT id FROM highlights WHERE text LIKE '%falsehoods%' LIMIT 1"
    ).fetchone()
    conn.close()
    out = library.get_highlight_context(row[0], window=1)
    assert "Highlight #" in out
    assert "falsehoods" in out
