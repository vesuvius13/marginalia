"""Marginalia CLI."""

from __future__ import annotations

from pathlib import Path

import typer

from marginalia import store
from marginalia.ingest import parse_clippings

app = typer.Typer(help="Marginalia — local MCP server for your Kindle highlights.", no_args_is_help=True)


@app.command()
def ingest(path: Path = typer.Argument(..., exists=True, readable=True)) -> None:
    """Load a `My Clippings.txt` file into the local library."""
    clippings = parse_clippings(path)
    conn = store.connect()
    result = store.ingest_clippings(conn, clippings)
    typer.echo(
        f"Parsed {result['total']} entries — "
        f"inserted {result['inserted']}, skipped duplicates {result['skipped']}."
    )


@app.command()
def stats() -> None:
    """Show counts: books, highlights, notes, embeddings."""
    conn = store.connect()
    s = store.stats(conn)
    for k, v in s.items():
        typer.echo(f"{k:>16}: {v}")


@app.command()
def books(sort: str = typer.Option("most_highlighted", "--sort", "-s")) -> None:
    """List books with highlight counts."""
    conn = store.connect()
    rows = store.list_books(conn, sort=sort)
    if not rows:
        typer.echo("No books found. Run `marginalia ingest <path>` first.")
        raise typer.Exit()
    for r in rows:
        author = r["author"] or "Unknown"
        typer.echo(f"{r['highlight_count']:>4}  {r['title']} — {author}")


@app.command()
def embed(batch_size: int = 50) -> None:
    """Backfill embeddings for highlights that don't have one. Requires Ollama."""
    from marginalia.store.embeddings import backfill_embeddings

    conn = store.connect()
    n = backfill_embeddings(conn, batch_size=batch_size)
    typer.echo(f"Embedded {n} highlights.")


@app.command()
def serve() -> None:
    """Start the MCP server over stdio (for Claude Desktop, Claude Code, etc.)."""
    from marginalia.server import run

    run()


if __name__ == "__main__":
    app()
