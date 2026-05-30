"""Parser for Kindle's `My Clippings.txt` file.

Format reference (English locale):

    Title (Author Name)
    - Your Highlight on page 12 | Location 88-89 | Added on Saturday, May 17, 2025 9:32:17 PM

    It is a truth universally acknowledged, that a single man in possession
    of a good fortune, must be in want of a wife.
    ==========

Entries are separated by a line containing exactly `==========`. Each entry
can be a Highlight, a Note, or a Bookmark. Notes are attached to the highlight
at the same location when possible; bookmarks are skipped.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterator

ENTRY_SEPARATOR = "=========="


@dataclass(frozen=True)
class Clipping:
    title: str
    author: str | None
    kind: str  # "highlight" | "note"
    text: str
    location: str | None
    page: str | None
    added_at: datetime | None


def parse_clippings(path: Path) -> list[Clipping]:
    """Parse a `My Clippings.txt` file into a list of Clipping records."""
    raw = Path(path).read_text(encoding="utf-8-sig")
    return list(_iter_clippings(raw))


def _iter_clippings(raw: str) -> Iterator[Clipping]:
    for block in raw.split(ENTRY_SEPARATOR):
        block = block.strip("﻿\n\r ")
        if not block:
            continue
        parsed = _parse_block(block)
        if parsed is not None:
            yield parsed


def _parse_block(block: str) -> Clipping | None:
    lines = block.splitlines()
    if len(lines) < 3:
        return None

    title, author = _split_title_author(lines[0].strip())
    meta = lines[1].strip()

    kind = _detect_kind(meta)
    if kind is None:
        # Bookmark or unknown — skip.
        return None

    page, location, added_at = _parse_meta(meta)
    text = "\n".join(lines[2:]).strip()
    if not text:
        return None

    return Clipping(
        title=title,
        author=author,
        kind=kind,
        text=text,
        location=location,
        page=page,
        added_at=added_at,
    )


def _split_title_author(line: str) -> tuple[str, str | None]:
    """Title is the prefix; author is the LAST parenthesized group (if any)."""
    idx = line.rfind("(")
    if idx == -1 or not line.endswith(")"):
        return line, None
    title = line[:idx].rstrip()
    author = line[idx + 1 : -1].strip()
    return title, author or None


def _detect_kind(meta: str) -> str | None:
    low = meta.lower()
    if "your highlight" in low:
        return "highlight"
    if "your note" in low:
        return "note"
    return None  # bookmark / other


def _parse_meta(meta: str) -> tuple[str | None, str | None, datetime | None]:
    parts = [p.strip() for p in meta.split("|")]
    page = location = added_at = None
    for part in parts:
        low = part.lower()
        if "page" in low and page is None:
            page = _strip_prefix_word(part, "page")
        elif "location" in low and location is None:
            location = _strip_prefix_word(part, "location")
        elif low.startswith("added on") or "added on" in low:
            added_at = _parse_added_on(part)
    return page, location, added_at


def _strip_prefix_word(part: str, word: str) -> str:
    low = part.lower()
    idx = low.find(word)
    return part[idx + len(word) :].strip()


_DATE_FORMATS = (
    "%A, %B %d, %Y %I:%M:%S %p",   # Saturday, May 17, 2025 9:32:17 PM
    "%A, %d %B %Y %H:%M:%S",       # Saturday, 17 May 2025 21:32:17
    "%B %d, %Y %I:%M:%S %p",       # May 17, 2025 9:32:17 PM
    "%d %B %Y %H:%M:%S",           # 17 May 2025 21:32:17
)


def _parse_added_on(part: str) -> datetime | None:
    low = part.lower()
    idx = low.find("added on")
    if idx == -1:
        return None
    raw = part[idx + len("added on") :].strip()
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(raw, fmt)
        except ValueError:
            continue
    return None
