from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from . import __version__
from .load import load_formation
from .publish import preview, publish
from .safety import SafetyHalt, dry_run_default, effective_mode, root_from
from .validate import ValidationError, validate_formation
from .x_client import XError


def _load_env() -> None:
    p = Path(".env")
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


def main(argv: list[str] | None = None) -> int:
    _load_env()
    parser = argparse.ArgumentParser(
        prog="formation",
        description="Publish Fractalish formation events to X without turning speculation into fact.",
    )
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_new = sub.add_parser("new", help="scaffold a formation capsule")
    p_new.add_argument("id")
    p_new.add_argument("--type", default="working_note")
    p_new.add_argument("--title", default="Untitled formation")
    p_new.add_argument("--dir", default="formations/drafts")

    p_val = sub.add_parser("validate", help="validate a capsule")
    p_val.add_argument("path")

    p_pre = sub.add_parser("preview", help="render X posts without publishing")
    p_pre.add_argument("path")

    p_pub = sub.add_parser("publish", help="dry-run by default; --live posts")
    p_pub.add_argument("path")
    p_pub.add_argument("--live", action="store_true", help="actually post to X")
    p_pub.add_argument("--yes", action="store_true", help="skip confirmation on --live")

    p_stat = sub.add_parser("status", help="show receipt for a formation id")
    p_stat.add_argument("id")
    p_stat.add_argument("--root", default=".")

    args = parser.parse_args(argv)
    try:
        if args.cmd == "new":
            return cmd_new(args)
        if args.cmd == "validate":
            return cmd_validate(args.path)
        if args.cmd == "preview":
            return cmd_preview(args.path)
        if args.cmd == "publish":
            return cmd_publish(args)
        if args.cmd == "status":
            return cmd_status(args)
    except (ValidationError, SafetyHalt, XError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 1


def cmd_new(args: argparse.Namespace) -> int:
    dest = Path(args.dir)
    dest.mkdir(parents=True, exist_ok=True)
    path = dest / f"{args.id}.yaml"
    if path.exists():
        print(f"error: {path} exists", file=sys.stderr)
        return 2
    path.write_text(
        _scaffold(args.id, args.type, args.title),
        encoding="utf-8",
    )
    print(path)
    return 0


def cmd_validate(path: str) -> int:
    f = load_formation(path)
    errors = validate_formation(f)
    if errors:
        print("INVALID")
        for e in errors:
            print(f"  - {e}")
        return 2
    print(f"OK {f.id}  mode={effective_mode(f)}")
    return 0


def cmd_preview(path: str) -> int:
    f, plan = preview(path)
    print(f"{f.id}  type={f.data['type']}  epistemic={f.data['epistemic_status']}")
    print(f"form={plan.form}  posts={len(plan.posts)}  mode={effective_mode(f)}")
    for n in plan.notes:
        print(f"note: {n}")
    print()
    for i, post in enumerate(plan.posts, 1):
        print(f"— {i}/{len(plan.posts)} [{post.role}]")
        print(post.text)
        print()
    return 0


def cmd_publish(args: argparse.Namespace) -> int:
    live = bool(args.live) and not dry_run_default()
    if args.live and dry_run_default():
        print("FORMATION_STREAM_DRY_RUN is on — forcing dry-run. Set it to 0 for live.")
        live = False
    if args.live and live and not args.yes:
        print("Refusing --live without --yes (fail closed).")
        return 2
    rec = publish(args.path, live=live)
    print(json.dumps({k: rec[k] for k in ("formation_id", "status", "form", "x_ids", "dry_run", "x_url") if k in rec}, indent=2))
    if rec.get("duplicate"):
        print("duplicate: already posted with identical content hash")
    return 0 if rec.get("status") in {"posted", "dry_run", "partial"} else 2


def cmd_status(args: argparse.Namespace) -> int:
    from .receipts import load_receipt

    rec = load_receipt(Path(args.root), args.id)
    if not rec:
        print("no receipt")
        return 1
    print(json.dumps(rec, indent=2, ensure_ascii=False))
    return 0


def _scaffold(fid: str, typ: str, title: str) -> str:
    return f"""schema_version: formation.v0.1
id: {fid}
type: {typ}
title: {title}
projects:
  - Fractalish
question: >
  What is the actual question?
body: >
  Notebook language. Not a press release.
epistemic_status: speculative
project_status: proposed
claims: []
evidence: []
holds:
  - no demonstration yet
falsifiers:
  - a simpler present-state description absorbs the effect
invitation: If you see something we don't, tell us.
visibility: public
sensitivity: []
artifact:
  url:
  sha256:
publish:
  x: true
  mode: review
  prefer: auto
"""


if __name__ == "__main__":
    raise SystemExit(main())
