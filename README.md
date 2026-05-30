# Marginalia

> An MCP server for your Kindle highlights. 100% local, no scraping, no API key required.

Marginalia turns every passage you've ever marked in a Kindle into a library that
any MCP-compatible AI assistant — Claude Desktop, Claude Code, Cursor — can search
and reason over.

Drop your `My Clippings.txt` (the file your Kindle already writes) into Marginalia
and start asking questions:

- *"Find every passage I've highlighted about decision-making."*
- *"Across all my books, what have I marked about attention and focus?"*
- *"Recommend 5 books I'd enjoy based on what I actually highlight."*
- *"Summarize the ideas I highlighted in the books I read last year."*

## Why

Most "AI for your reading" tools assume you'll hand over your highlights to a SaaS
backend. Your reading reveals more about you than almost anything else you produce —
it shouldn't have to leave your machine. Marginalia uses the file your Kindle
already creates for you and stores everything in a local SQLite database. No
scraping, no cloud, no API key.

## Design principles

- **Local-first.** Your reading data never leaves your laptop.
- **No TOS gray areas.** The primary ingestion path is the `My Clippings.txt` file
  your Kindle device already writes — Amazon explicitly supports copying it off.
- **Boring stack.** SQLite + FTS5 + Python. Optional Ollama for semantic search.
- **Client-agnostic.** Pure MCP — works with Claude Desktop, Claude Code, Cursor,
  or anything else that speaks the Model Context Protocol.

## Quick start

```bash
# 1. Clone and install
git clone https://github.com/YOUR_USERNAME/marginalia.git
cd marginalia
python3 -m venv .venv
.venv/bin/pip install -e .

# 2. Try it with the included demo data (synthetic, for testing only)
.venv/bin/marginalia ingest examples/clippings_demo.txt

# 3. Or use your own Kindle highlights (plug in via USB)
.venv/bin/marginalia ingest "/Volumes/Kindle/documents/My Clippings.txt"

# 4. Inspect what loaded
.venv/bin/marginalia stats
.venv/bin/marginalia books

# 5. Wire into Claude Desktop — see examples/claude_desktop_config.json
```

## MCP tools

Once connected to an MCP client, Marginalia exposes seven tools:

| Tool | What it does |
|---|---|
| `search_highlights` | Hybrid lexical + (optional) semantic search across every highlight |
| `get_book_highlights` | Pull every highlight from one book (fuzzy title match) |
| `list_books` | List the library sorted by recency, count, or title |
| `find_passages_about` | Cross-book thematic search, grouped by book |
| `get_highlight_context` | Show a highlight plus its neighbors in the same book |
| `library_stats` | Histogram by year / author / month |
| `recommend_books` | Snapshot reading taste so the client model recommends new books |

## Optional: semantic search via Ollama

Lexical search works out of the box. For semantic recall — *finding what you meant,
not just what you typed* — install [Ollama](https://ollama.com) and run:

```bash
ollama pull nomic-embed-text
.venv/bin/marginalia embed
```

Embeddings are computed locally, stored in the same SQLite file, and used to
re-rank `search_highlights` and `find_passages_about` results.

## Roadmap

- [x] `My Clippings.txt` parser
- [x] SQLite + FTS5 store
- [x] MCP server with seven tools
- [x] Ollama-based local embeddings
- [ ] Readwise importer
- [ ] Optional Kindle Cloud Reader importer
- [ ] PyPI release
- [ ] Submit to the MCP registry

## License

MIT.
