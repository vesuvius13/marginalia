import os
from pathlib import Path

DEFAULT_DATA_DIR = Path(os.environ.get("MARGINALIA_HOME", Path.home() / ".marginalia"))
DEFAULT_DB_PATH = Path(os.environ.get("MARGINALIA_DB", DEFAULT_DATA_DIR / "library.db"))

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
EMBEDDING_MODEL = os.environ.get("MARGINALIA_EMBED_MODEL", "nomic-embed-text")
EMBEDDING_DIM = 768


def ensure_data_dir() -> Path:
    DEFAULT_DATA_DIR.mkdir(parents=True, exist_ok=True)
    return DEFAULT_DATA_DIR
