from pathlib import Path

import pytest

from formation_stream.publish import publish
from formation_stream.safety import SafetyHalt
from formation_stream.x_client import MemoryPoster, XError

EX = Path(__file__).resolve().parents[1] / "formations" / "examples"


def test_dry_run_default(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "formations").mkdir()
    src = EX / "FS-2026-08-18-crr-question.yaml"
    dest = tmp_path / "formations" / src.name
    dest.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
    rec = publish(dest, live=False)
    assert rec["status"] == "dry_run"
    assert rec["x_ids"] == []
    assert (tmp_path / "receipts" / f"{rec['formation_id']}.json").exists()


def test_duplicate_live_is_noop(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("FORMATION_STREAM_DRY_RUN", "0")
    (tmp_path / "formations").mkdir()
    dest = tmp_path / "formations" / "FS-2026-08-18-crr-question.yaml"
    dest.write_text(
        (EX / "FS-2026-08-18-crr-question.yaml").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    poster = MemoryPoster()
    rec1 = publish(dest, live=True, poster=poster)
    rec2 = publish(dest, live=True, poster=poster)
    assert rec1["status"] == "posted"
    assert rec2.get("duplicate") is True
    assert len(poster.posts) == len(rec1["x_ids"])


def test_thread_partial_does_not_repost_prefix(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("FORMATION_STREAM_DRY_RUN", "0")
    monkeypatch.setenv("FORMATION_THREAD_GAP_MS", "0")
    (tmp_path / "formations").mkdir()
    dest = tmp_path / "formations" / "FS-2026-08-18-crr-question.yaml"
    # Force a multi-post thread by stuffing body.
    text = (EX / "FS-2026-08-18-crr-question.yaml").read_text(encoding="utf-8")
    text = text.replace("prefer: auto", "prefer: thread")
    text = text.replace(
        "without a controller",
        "without a controller. " + ("The destination must not be smuggled through ordinary addressing. " * 12),
    )
    dest.write_text(text, encoding="utf-8")
    monkeypatch.setattr("formation_stream.xtext.limit", lambda: 80)
    poster = MemoryPoster(fail_at=1)
    with pytest.raises(XError):
        publish(dest, live=True, poster=poster)
    assert len(poster.posts) == 1
    poster.fail_at = None
    rec = publish(dest, live=True, poster=poster)
    assert rec["status"] == "posted"
    assert poster.posts[0]["id"] == rec["posts"][0]["x_id"]
    assert len(poster.posts) == len(rec["x_ids"])


def test_kill_switch(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("FORMATION_STREAM_DRY_RUN", "0")
    monkeypatch.setenv("FORMATION_STREAM_DISABLED", "1")
    dest = tmp_path / "FS-2026-08-18-crr-question.yaml"
    dest.write_text(
        (EX / "FS-2026-08-18-crr-question.yaml").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    with pytest.raises(SafetyHalt):
        publish(dest, live=True, poster=MemoryPoster())


def test_review_mode_blocks_live(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("FORMATION_STREAM_DRY_RUN", "0")
    dest = tmp_path / "FS-2026-08-18-prediction-demo.yaml"
    dest.write_text(
        (EX / "FS-2026-08-18-prediction-demo.yaml").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    with pytest.raises(SafetyHalt, match="review"):
        publish(dest, live=True, poster=MemoryPoster())


def test_missing_parent_correction(tmp_path):
    p = tmp_path / "corr.yaml"
    p.write_text(
        """
id: FS-2026-08-18-orphan-corr
type: correction
title: A correction with no parent
epistemic_status: observed
project_status: constrained
body: changed our mind
publish: {x: true, mode: auto}
""",
        encoding="utf-8",
    )
    from formation_stream.load import load_formation
    from formation_stream.validate import validate_formation

    errors = validate_formation(load_formation(p))
    assert any("parent_id" in e for e in errors)
