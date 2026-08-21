from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from .types import Formation

ALLOWED_SUFFIX = {".yaml", ".yml", ".json"}


def load_formation(path: str | Path) -> Formation:
    p = Path(path)
    if p.suffix.lower() not in ALLOWED_SUFFIX:
        raise ValueError(f"unsupported formation suffix: {p.suffix}")
    text = p.read_text(encoding="utf-8")
    if p.suffix.lower() == ".json":
        import json

        data: Any = json.loads(text)
    else:
        data = yaml.safe_load(text)
    if not isinstance(data, dict):
        raise ValueError("formation must be a mapping")
    data.setdefault("schema_version", "formation.v0.1")
    data.setdefault("projects", ["Fractalish"])
    data.setdefault("visibility", "public")
    data.setdefault("sensitivity", [])
    pub = data.setdefault("publish", {})
    if isinstance(pub, dict):
        pub.setdefault("x", True)
        pub.setdefault("prefer", "auto")
    return Formation(path=p, data=data)
