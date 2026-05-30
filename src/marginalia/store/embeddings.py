"""Local embedding generation via Ollama. Filled in during Week 3."""

from __future__ import annotations

import sqlite3

import httpx
import numpy as np

from marginalia.config import EMBEDDING_MODEL, OLLAMA_URL


def embed(text: str) -> np.ndarray:
    r = httpx.post(
        f"{OLLAMA_URL}/api/embeddings",
        json={"model": EMBEDDING_MODEL, "prompt": text},
        timeout=30.0,
    )
    r.raise_for_status()
    return np.asarray(r.json()["embedding"], dtype=np.float32)


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


def backfill_embeddings(conn: sqlite3.Connection, batch_size: int = 50) -> int:
    """Generate embeddings for every highlight that doesn't have one. Returns count processed."""
    rows = conn.execute(
        "SELECT id, text FROM highlights WHERE embedding IS NULL"
    ).fetchall()
    for row in rows:
        vec = embed(row["text"])
        conn.execute(
            "UPDATE highlights SET embedding = ? WHERE id = ?", (vec.tobytes(), row["id"])
        )
    conn.commit()
    return len(rows)
