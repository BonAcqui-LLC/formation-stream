from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from .load import load_formation
from .receipts import (
    content_hash,
    load_receipt,
    new_receipt,
    write_orphan,
    write_receipt,
)
from .render import render
from .safety import (
    SafetyHalt,
    assert_publishable,
    dry_run_default,
    duplicate_guard,
    effective_mode,
    root_from,
    thread_gap_s,
)
from .types import Formation, RenderPlan
from .validate import assert_valid
from .x_client import MemoryPoster, Poster, XError, client_from_env, sleep_retry


def preview(path: str | Path) -> tuple[Formation, RenderPlan]:
    f = load_formation(path)
    assert_valid(f)
    rec = load_receipt(root_from(Path(path)), f.id)
    prior = None
    if rec and rec.get("x_ids"):
        prior = rec["x_ids"][0]
    if f.data.get("parent_id"):
        parent = load_receipt(root_from(Path(path)), f.data["parent_id"])
        if parent and parent.get("x_ids"):
            prior = parent["x_ids"][0]
    plan = render(f, prior_x_id=prior)
    return f, plan


def publish(
    path: str | Path,
    *,
    live: bool = False,
    poster: Poster | None = None,
) -> dict[str, Any]:
    path = Path(path)
    root = root_from(path)
    f, plan = preview(path)
    mode = effective_mode(f)

    if live and dry_run_default():
        live = False

    assert_publishable(f, root, live=live)

    h = content_hash(f, plan)
    existing = duplicate_guard(root, f.id, h)
    if existing and existing.get("status") == "posted" and existing.get("content_hash") == h:
        existing = dict(existing)
        existing["duplicate"] = True
        return existing

    rec = existing if (existing and existing.get("status") == "partial") else new_receipt(f, plan, mode=mode)
    rec["content_hash"] = h
    rec["dry_run"] = not live
    rec["mode"] = mode

    if not live:
        rec["status"] = "dry_run"
        rec["posts"] = [{"text": p.text, "role": p.role, "x_id": None} for p in plan.posts]
        write_receipt(root, rec)
        return rec

    poster = poster or client_from_env()
    return _live_publish(root, f, plan, rec, poster)


def _live_publish(
    root: Path,
    f: Formation,
    plan: RenderPlan,
    rec: dict[str, Any],
    poster: Poster,
) -> dict[str, Any]:
    # Resume from first unpublished slot. Never recreate a successful post.
    start = 0
    for i, slot in enumerate(rec.get("posts") or []):
        if slot.get("x_id"):
            start = i + 1
        else:
            break

    rec["status"] = "publishing"
    write_receipt(root, rec)

    reply_to = None
    if start > 0:
        reply_to = rec["posts"][start - 1].get("x_id")
        # Continue the thread under the previous successful post.

    for i, post in enumerate(plan.posts):
        if i < start:
            continue
        quote = post.quote_of if i == start or (i == 0) else None
        x_id = _post_with_retry(poster, post.text, reply_to=reply_to, quote_of=quote)
        rec["posts"][i]["x_id"] = x_id
        rec["x_ids"] = [p["x_id"] for p in rec["posts"] if p.get("x_id")]
        rec["status"] = "partial"
        try:
            write_receipt(root, rec)
        except OSError as exc:
            write_orphan(root, rec, f"receipt write failed after post {x_id}: {exc}")
            raise
        reply_to = x_id
        if i < len(plan.posts) - 1:
            time.sleep(thread_gap_s())

    rec["status"] = "posted"
    rec["x_url"] = f"https://x.com/i/web/status/{rec['x_ids'][0]}"
    write_receipt(root, rec)
    _append_feed(root, f, rec)
    return rec


def _post_with_retry(poster: Poster, text: str, *, reply_to, quote_of) -> str:
    last: Exception | None = None
    for attempt in range(4):
        try:
            return poster.create_post(text, reply_to=reply_to, quote_of=quote_of)
        except XError as exc:
            last = exc
            if not exc.retryable or attempt == 3:
                raise
            sleep_retry(attempt)
    raise last or XError("publish failed")


def _append_feed(root: Path, f: Formation, rec: dict[str, Any]) -> None:
    import json

    feed_dir = root / "feed"
    feed_dir.mkdir(parents=True, exist_ok=True)
    path = feed_dir / "formations.json"
    items = []
    if path.exists():
        try:
            items = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(items, list):
                items = []
        except json.JSONDecodeError:
            items = []
    items = [it for it in items if it.get("id") != f.id]
    items.insert(
        0,
        {
            "id": f.id,
            "type": f.data["type"],
            "title": f.data["title"],
            "epistemic_status": f.data["epistemic_status"],
            "project_status": f.data["project_status"],
            "x_url": rec.get("x_url"),
            "canonical": (f.data.get("artifact") or {}).get("url"),
            "published_at": rec.get("updated_at") or rec.get("created_at"),
        },
    )
    path.write_text(json.dumps(items, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
