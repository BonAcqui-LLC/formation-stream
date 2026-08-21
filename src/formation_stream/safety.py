from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path

from .receipts import load_receipt, receipt_path
from .types import DEFAULT_MODE, Formation


class SafetyHalt(Exception):
    pass


def root_from(path: Path) -> Path:
    """Walk up until we find pyproject/formations or fall back to file parent."""
    cur = path if path.is_dir() else path.parent
    for p in [cur, *cur.parents]:
        if (p / "formations").is_dir() or (p / "pyproject.toml").exists():
            return p
        if p == p.parent:
            break
    return cur


def disabled(root: Path) -> str | None:
    if os.environ.get("FORMATION_STREAM_DISABLED", "0") in {"1", "true", "yes"}:
        return "FORMATION_STREAM_DISABLED is set"
    lock = root / ".formation-stream.lock"
    if lock.exists():
        return f"kill switch file present: {lock}"
    return None


def dry_run_default() -> bool:
    return os.environ.get("FORMATION_STREAM_DRY_RUN", "1") not in {"0", "false", "no"}


def max_posts_per_day() -> int:
    try:
        return int(os.environ.get("FORMATION_MAX_POSTS_PER_DAY", "8"))
    except ValueError:
        return 8


def thread_gap_s() -> float:
    try:
        return max(0.5, int(os.environ.get("FORMATION_THREAD_GAP_MS", "2500")) / 1000)
    except ValueError:
        return 2.5


def effective_mode(f: Formation) -> str:
    declared = (f.data.get("publish") or {}).get("mode")
    if declared:
        return declared
    return DEFAULT_MODE.get(f.data.get("type"), "review")


def assert_publishable(f: Formation, root: Path, *, live: bool) -> None:
    why = disabled(root)
    if why and live:
        raise SafetyHalt(why)
    mode = effective_mode(f)
    if mode in {"hold", "private", "do_not_publish"}:
        raise SafetyHalt(f"publish.mode is {mode}")
    if mode == "review" and live:
        raise SafetyHalt("publish.mode is review — preview only until approved as auto")
    if not (f.data.get("publish") or {}).get("x", True):
        raise SafetyHalt("publish.x is false")
    if live and daily_count(root) >= max_posts_per_day():
        raise SafetyHalt(f"daily cap {max_posts_per_day()} reached")


def daily_count(root: Path) -> int:
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    n = 0
    rec_dir = root / "receipts"
    if not rec_dir.exists():
        return 0
    for p in rec_dir.glob("FS-*.json"):
        try:
            text = p.read_text(encoding="utf-8")
        except OSError:
            continue
        if f"\"created_at\": \"{today}" in text and '"status": "posted"' in text:
            n += 1
        elif f"\"created_at\": \"{today}" in text and '"status": "partial"' in text:
            n += 1
    return n


def duplicate_guard(root: Path, formation_id: str, new_hash: str) -> dict | None:
    rec = load_receipt(root, formation_id)
    if not rec:
        return None
    if rec.get("status") in {"dry_run", "started", "failed"}:
        return None
    if rec.get("status") == "posted" and rec.get("content_hash") == new_hash:
        return rec
    if rec.get("status") == "partial":
        return rec
    if rec.get("status") == "posted" and rec.get("content_hash") != new_hash:
        raise SafetyHalt(
            f"{formation_id} already posted; capsule changed. Use a new id or a correction."
        )
    return rec
