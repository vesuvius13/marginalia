"""Tool implementations. The server in `server.py` registers these with FastMCP.

Each tool returns a Markdown string. Markdown is what Claude renders best and
what most MCP clients display directly.
"""

from __future__ import annotations

import re
import sqlite3
from typing import Literal

import numpy as np

from marginalia import store

SortOrder = Literal["recent", "most_highlighted", "title"]
StatsBucket = Literal["year", "author", "month"]


# ---- public tools ---------------------------------------------------------


def search_highlights(query: str, limit: int = 10, semantic: bool = True) -> str:
    """Search highlights across all books. Hybrid lexical (FTS5) + optional semantic re-rank."""
    if not query.strip():
        return "_No query provided._"
    with store.connect() as conn:
        store.init_schema(conn)
        ids = _hybrid_search(conn, query, limit=limit, semantic=semantic)
        if not ids:
            return f"_No highlights matched **{query}**._"
        return _format_highlight_rows(conn, ids)


def get_book_highlights(book: str, limit: int = 100) -> str:
    """All highlights from a specific book. Fuzzy match on title."""
    with store.connect() as conn:
        store.init_schema(conn)
        match = conn.execute(
            """
            SELECT id, title, author FROM books
            WHERE title LIKE ? COLLATE NOCASE
            ORDER BY title LIMIT 1
            """,
            (f"%{book}%",),
        ).fetchone()
        if match is None:
            return f"_No book matching **{book}** in your library. Try `list_books`._"
        rows = conn.execute(
            """
            SELECT id FROM highlights
            WHERE book_id = ? AND kind = 'highlight'
            ORDER BY COALESCE(location, '') ASC, id ASC
            LIMIT ?
            """,
            (match["id"], limit),
        ).fetchall()
        header = f"### {match['title']} — {match['author'] or 'Unknown'}\n\n"
        if not rows:
            return header + "_No highlights._"
        return header + _format_highlight_rows(conn, [r["id"] for r in rows], with_book_header=False)


def list_books(sort: SortOrder = "most_highlighted") -> str:
    """List books in the library with their highlight counts."""
    with store.connect() as conn:
        rows = store.list_books(conn, sort=sort)
        if not rows:
            return "_Library is empty. Run `marginalia ingest <path>` first._"
        lines = [f"**{len(rows)} books** (sorted by {sort.replace('_', ' ')}):", ""]
        for r in rows:
            author = r["author"] or "Unknown"
            lines.append(f"- *{r['title']}* — {author} ({r['highlight_count']} highlights)")
        return "\n".join(lines)


def find_passages_about(
    topic: str, group_by_book: bool = True, limit_per_book: int = 3
) -> str:
    """Cross-book thematic search. Returns the best passages for a topic, optionally grouped per book."""
    if not topic.strip():
        return "_No topic provided._"
    with store.connect() as conn:
        store.init_schema(conn)
        # Cast a wide net, then bucket per book.
        ids = _hybrid_search(conn, topic, limit=max(40, limit_per_book * 20), semantic=True)
        if not ids:
            return f"_No passages found about **{topic}**._"
        if not group_by_book:
            return f"### Passages about *{topic}*\n\n" + _format_highlight_rows(conn, ids[: limit_per_book * 5])
        per_book: dict[int, list[int]] = {}
        for hid in ids:
            row = conn.execute("SELECT book_id FROM highlights WHERE id = ?", (hid,)).fetchone()
            per_book.setdefault(row["book_id"], []).append(hid)
        out = [f"### Passages about *{topic}*", ""]
        for book_id, hids in per_book.items():
            book = conn.execute(
                "SELECT title, author FROM books WHERE id = ?", (book_id,)
            ).fetchone()
            author = book["author"] or "Unknown"
            out.append(f"#### {book['title']} — {author}")
            out.append("")
            out.append(_format_highlight_rows(conn, hids[:limit_per_book], with_book_header=False))
            out.append("")
        return "\n".join(out).rstrip() + "\n"


def get_highlight_context(highlight_id: int, window: int = 2) -> str:
    """Show a highlight along with its neighbors in the same book."""
    with store.connect() as conn:
        store.init_schema(conn)
        center = conn.execute(
            """
            SELECT h.id, h.book_id, h.location, b.title, b.author
            FROM highlights h JOIN books b ON b.id = h.book_id
            WHERE h.id = ?
            """,
            (highlight_id,),
        ).fetchone()
        if center is None:
            return f"_No highlight with id {highlight_id}._"
        all_rows = conn.execute(
            """
            SELECT id, location FROM highlights
            WHERE book_id = ? AND kind = 'highlight'
            ORDER BY id ASC
            """,
            (center["book_id"],),
        ).fetchall()
        ids_in_order = [r["id"] for r in all_rows]
        idx = ids_in_order.index(highlight_id)
        lo, hi = max(0, idx - window), min(len(ids_in_order), idx + window + 1)
        slice_ids = ids_in_order[lo:hi]
        author = center["author"] or "Unknown"
        header = f"### {center['title']} — {author}  \n_Highlight #{highlight_id} in context_\n\n"
        return header + _format_highlight_rows(
            conn, slice_ids, with_book_header=False, highlight_id=highlight_id
        )


def recommend_books(n: int = 5, focus: str = "", exclude_read: bool = True) -> str:
    """Snapshot the reader's taste and instruct the client model to recommend N new books.

    This tool deliberately does NOT call an LLM. It returns structured context so the
    MCP client (Claude) can use its own knowledge of books to recommend titles.

    - n: how many books to recommend
    - focus: optional theme/topic to bias the sample (e.g. "AI alignment", "cognitive bias")
    - exclude_read: if True, the brief tells Claude to skip books already in the library
    """
    if n < 1:
        return "_Pass n >= 1._"
    with store.connect() as conn:
        store.init_schema(conn)
        books = conn.execute(
            """
            SELECT b.id, b.title, b.author,
                   COUNT(h.id) FILTER (WHERE h.kind = 'highlight') AS hc
            FROM books b LEFT JOIN highlights h ON h.book_id = b.id
            GROUP BY b.id
            HAVING hc > 0
            ORDER BY hc DESC, b.title ASC
            """
        ).fetchall()
        if not books:
            return "_Library is empty. Run `marginalia ingest <path>` first._"

        # 1. Choose highlight sample.
        if focus.strip():
            ids = _hybrid_search(conn, focus, limit=25, semantic=True)
        else:
            ids = _diverse_sample(conn, per_book=4, total_cap=30)

        sample_rows = []
        if ids:
            placeholders = ",".join("?" * len(ids))
            sample_rows = conn.execute(
                f"""
                SELECT h.text, h.note, b.title, b.author
                FROM highlights h JOIN books b ON b.id = h.book_id
                WHERE h.id IN ({placeholders})
                ORDER BY b.title ASC, h.id ASC
                """,
                ids,
            ).fetchall()

        # 2. Format the brief.
        out: list[str] = ["# Book recommendations brief", ""]
        focus_clause = f" with a focus on **{focus}**" if focus.strip() else ""
        excl_clause = (
            " **Do not recommend any book listed under 'Already read'.**"
            if exclude_read
            else ""
        )
        out.append(
            f"Recommend **{n}** books this reader is likely to enjoy{focus_clause}.{excl_clause} "
            "For each pick give: the title and author, a one-sentence reason citing a specific "
            "theme or passage they have highlighted, and one line on the book's premise. "
            "Prefer books with a distinctive point of view; lean into the patterns the data "
            "below reveals."
        )
        out.append("")

        out.append("## Most-highlighted books")
        for b in books[:10]:
            author = b["author"] or "Unknown"
            out.append(f"- *{b['title']}* — {author} ({b['hc']} highlights)")
        out.append("")

        if exclude_read:
            out.append("## Already read (exclude from recommendations)")
            for b in books:
                author = b["author"] or "Unknown"
                out.append(f"- *{b['title']}* — {author}")
            out.append("")

        sample_label = (
            f"## Passages they marked relating to *{focus}*"
            if focus.strip()
            else "## Representative passages they marked"
        )
        out.append(sample_label)
        out.append("")
        if not sample_rows:
            out.append("_(no matching passages — fall back to the books listed above)_")
        else:
            last_book = None
            for r in sample_rows:
                book = f"{r['title']} — {r['author'] or 'Unknown'}"
                if book != last_book:
                    out.append(f"**{book}**")
                    last_book = book
                out.append(f"- {r['text']}")
                if r["note"]:
                    out.append(f"  - *their note:* {r['note']}")
        out.append("")
        out.append(
            "Use the patterns in their highlights — the kinds of ideas they mark — "
            "to guide your picks. Avoid recommending books that are merely famous; "
            "recommend books that fit *this* reader."
        )
        return "\n".join(out)


def _diverse_sample(
    conn: sqlite3.Connection, per_book: int = 4, total_cap: int = 30
) -> list[int]:
    """Sample highlights across books, prioritizing noted highlights, capped at total_cap."""
    book_rows = conn.execute(
        """
        SELECT b.id FROM books b
        JOIN highlights h ON h.book_id = b.id
        WHERE h.kind = 'highlight'
        GROUP BY b.id
        ORDER BY COUNT(h.id) DESC
        """
    ).fetchall()
    picked: list[int] = []
    for b in book_rows:
        rows = conn.execute(
            """
            SELECT id FROM highlights
            WHERE book_id = ? AND kind = 'highlight'
            ORDER BY (note IS NOT NULL) DESC, id ASC
            LIMIT ?
            """,
            (b["id"], per_book),
        ).fetchall()
        for r in rows:
            picked.append(r["id"])
            if len(picked) >= total_cap:
                return picked
    return picked


def library_stats(by: StatsBucket = "year") -> str:
    """Overview of the library. Aggregates highlights by year, author, or month."""
    with store.connect() as conn:
        store.init_schema(conn)
        base = store.stats(conn)
        out = [
            "### Library",
            "",
            f"- **{base['books']}** books",
            f"- **{base['highlights']}** highlights",
            f"- **{base['notes']}** notes",
            f"- **{base['with_embedding']}** highlights embedded for semantic search",
            "",
            f"#### By {by}",
            "",
        ]
        if by == "year":
            rows = conn.execute(
                """
                SELECT substr(added_at, 1, 4) AS bucket, COUNT(*) AS n
                FROM highlights WHERE added_at IS NOT NULL AND kind = 'highlight'
                GROUP BY bucket ORDER BY bucket DESC
                """
            ).fetchall()
        elif by == "month":
            rows = conn.execute(
                """
                SELECT substr(added_at, 1, 7) AS bucket, COUNT(*) AS n
                FROM highlights WHERE added_at IS NOT NULL AND kind = 'highlight'
                GROUP BY bucket ORDER BY bucket DESC LIMIT 24
                """
            ).fetchall()
        else:  # author
            rows = conn.execute(
                """
                SELECT COALESCE(b.author, 'Unknown') AS bucket, COUNT(h.id) AS n
                FROM books b JOIN highlights h ON h.book_id = b.id
                WHERE h.kind = 'highlight'
                GROUP BY bucket ORDER BY n DESC, bucket ASC
                """
            ).fetchall()
        if not rows:
            out.append("_No data yet._")
            return "\n".join(out)
        max_n = max(r["n"] for r in rows)
        for r in rows:
            bar = "█" * max(1, round(r["n"] / max_n * 24))
            out.append(f"- `{r['bucket']:<8}` {bar} {r['n']}")
        return "\n".join(out)


# ---- internals ------------------------------------------------------------


_FTS_TOKEN_RE = re.compile(r"[A-Za-z0-9]+")


def _to_fts_query(query: str) -> str:
    """Tokenize and OR the words. Keeps FTS5 syntax safe from user input."""
    tokens = _FTS_TOKEN_RE.findall(query)
    if not tokens:
        return ""
    quoted = [f'"{t}"' for t in tokens]
    return " OR ".join(quoted)


def _hybrid_search(
    conn: sqlite3.Connection, query: str, limit: int, semantic: bool
) -> list[int]:
    fts_q = _to_fts_query(query)
    lexical_ids: list[int] = []
    if fts_q:
        rows = conn.execute(
            """
            SELECT rowid FROM highlights_fts
            WHERE highlights_fts MATCH ?
            ORDER BY rank LIMIT ?
            """,
            (fts_q, limit * 4),
        ).fetchall()
        lexical_ids = [r["rowid"] for r in rows]

    if not semantic:
        return lexical_ids[:limit]

    has_embeddings = conn.execute(
        "SELECT 1 FROM highlights WHERE embedding IS NOT NULL LIMIT 1"
    ).fetchone()
    if not has_embeddings:
        return lexical_ids[:limit]

    # Lazy import so the module doesn't require httpx/Ollama running.
    from marginalia.store.embeddings import cosine, embed

    try:
        q_vec = embed(query)
    except Exception:
        return lexical_ids[:limit]

    emb_rows = conn.execute(
        "SELECT id, embedding FROM highlights WHERE embedding IS NOT NULL"
    ).fetchall()
    scored = [
        (r["id"], cosine(q_vec, np.frombuffer(r["embedding"], dtype=np.float32)))
        for r in emb_rows
    ]
    scored.sort(key=lambda x: -x[1])
    semantic_ids = [rid for rid, _ in scored[: limit * 2]]

    # Merge: keep semantic order, append unique lexical hits.
    seen: set[int] = set()
    merged: list[int] = []
    for rid in semantic_ids + lexical_ids:
        if rid in seen:
            continue
        seen.add(rid)
        merged.append(rid)
        if len(merged) >= limit:
            break
    return merged


def _format_highlight_rows(
    conn: sqlite3.Connection,
    ids: list[int],
    *,
    with_book_header: bool = True,
    highlight_id: int | None = None,
) -> str:
    if not ids:
        return ""
    placeholders = ",".join("?" * len(ids))
    rows = conn.execute(
        f"""
        SELECT h.id, h.text, h.note, h.page, h.location, h.added_at,
               b.title, b.author
        FROM highlights h JOIN books b ON b.id = h.book_id
        WHERE h.id IN ({placeholders})
        """,
        ids,
    ).fetchall()
    by_id = {r["id"]: r for r in rows}
    out: list[str] = []
    last_book: str | None = None
    for hid in ids:
        r = by_id.get(hid)
        if r is None:
            continue
        marker = " ←" if r["id"] == highlight_id else ""
        if with_book_header:
            book = f"{r['title']} — {r['author'] or 'Unknown'}"
            if book != last_book:
                out.append(f"**{book}**")
                last_book = book
        loc = r["location"] or (f"page {r['page']}" if r["page"] else "")
        out.append(f"> {r['text']}")
        meta = []
        if loc:
            meta.append(f"loc {loc}")
        if r["added_at"]:
            meta.append(r["added_at"][:10])
        meta.append(f"#{r['id']}{marker}")
        out.append(f"<sub>{' · '.join(meta)}</sub>")
        if r["note"]:
            out.append(f"&nbsp;&nbsp;📝 *{r['note']}*")
        out.append("")
    return "\n".join(out).rstrip() + "\n"
