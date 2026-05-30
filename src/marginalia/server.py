"""Marginalia MCP server. Exposes the library to any MCP-compatible client over stdio."""

from __future__ import annotations

from typing import Literal

from mcp.server.fastmcp import FastMCP

from marginalia import tools

mcp = FastMCP("marginalia")


@mcp.tool()
def search_highlights(query: str, limit: int = 10, semantic: bool = True) -> str:
    """Search highlights across all books. Hybrid lexical + semantic (when embeddings exist)."""
    return tools.search_highlights(query, limit=limit, semantic=semantic)


@mcp.tool()
def get_book_highlights(book: str, limit: int = 100) -> str:
    """All highlights from a specific book. Fuzzy title match."""
    return tools.get_book_highlights(book, limit=limit)


@mcp.tool()
def list_books(
    sort: Literal["recent", "most_highlighted", "title"] = "most_highlighted",
) -> str:
    """List books in the library with highlight counts."""
    return tools.list_books(sort=sort)


@mcp.tool()
def find_passages_about(
    topic: str, group_by_book: bool = True, limit_per_book: int = 3
) -> str:
    """Cross-book thematic search. Best passages for a topic, optionally grouped per book."""
    return tools.find_passages_about(
        topic, group_by_book=group_by_book, limit_per_book=limit_per_book
    )


@mcp.tool()
def get_highlight_context(highlight_id: int, window: int = 2) -> str:
    """Show a highlight plus its neighbors in the same book."""
    return tools.get_highlight_context(highlight_id, window=window)


@mcp.tool()
def library_stats(by: Literal["year", "author", "month"] = "year") -> str:
    """Library overview: counts plus a histogram by year, author, or month."""
    return tools.library_stats(by=by)


@mcp.tool()
def recommend_books(n: int = 5, focus: str = "", exclude_read: bool = True) -> str:
    """Recommend N new books based on the reader's library.

    Returns a structured brief (top books, sample passages, and explicit instructions)
    for you, the model, to use your own knowledge of books to pick recommendations.
    Optional `focus` biases the sample toward a theme like "AI alignment" or "stoicism".
    """
    return tools.recommend_books(n=n, focus=focus, exclude_read=exclude_read)


def run() -> None:
    mcp.run()


if __name__ == "__main__":
    run()
