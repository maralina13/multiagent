from __future__ import annotations

from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
SCHEMAS_DIR = ROOT_DIR / "schemas"


def load_schema_text(file_name: str) -> str:
    path = SCHEMAS_DIR / file_name
    if not path.exists():
        return "{}"
    return path.read_text(encoding="utf-8").strip()

