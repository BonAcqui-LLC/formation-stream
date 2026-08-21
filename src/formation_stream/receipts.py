from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .types import Formation, RenderPlan

RECEIPT_VERSION = "receipt.v0.1"


def content_hash(f: Formation, plan: RenderPlan) -> str:
    payload = {
        "id": f.id,
        "posts": [p.text for p in plan.posts],
        "form": plan.form,
    }
    blob = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def receipt_path(root: Path, formation_id: str) -> Path:
    return root / "receipts" / f"{formation_id}.json"


def load_receipt(root: Path, formation_id: str) -> dict[str, Any] | None:
    p = receipt_path(root, formation_id)
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def write_receipt(root: Path, rec: dict[str, Any]) -> Path:
    p = receipt_path(root, rec["formation_id"])
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(p)
    return p


def write_orphan(root: Path, rec: dict[str, Any], reason: str) -> Path:
    d = root / "receipts" / "orphans"
    d.mkdir(parents=True, exist_ok=True)
    rec = dict(rec)
    rec["orphan_reason"] = reason
    p = d / f"{rec.get('formation_id', 'unknown')}-{_now()}.json"
    p.write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return p


def new_receipt(f: Formation, plan: RenderPlan, *, mode: str) -> dict[str, Any]:
    return {
        "receipt_version": RECEIPT_VERSION,
        "formation_id": f.id,
        "artifact_path": str(f.path),
        "content_hash": content_hash(f, plan),
        "created_at": _now(),
        "updated_at": _now(),
        "mode": mode,
        "status": "started",
        "form": plan.form,
        "posts": [{"text": p.text, "role": p.role, "x_id": None} for p in plan.posts],
        "x_ids": [],
        "link": plan.link,
        "notes": plan.notes,
        "publisher": "formation-stream/0.1.0",
    }


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
