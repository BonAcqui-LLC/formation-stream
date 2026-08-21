from pathlib import Path

import pytest

from formation_stream.load import load_formation
from formation_stream.render import render
from formation_stream.validate import validate_formation
from formation_stream.xtext import weighted_len

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "formations" / "examples"


def test_examples_validate():
    for p in EX.glob("FS-*.yaml"):
        f = load_formation(p)
        errors = validate_formation(f)
        assert not errors, (p.name, errors)


def test_scientific_cannot_use_na(tmp_path):
    p = tmp_path / "bad.yaml"
    p.write_text(
        """
id: FS-2026-08-18-bad-epi
type: result
title: A result with no epistemic honesty
epistemic_status: not_applicable
project_status: supported
publish: {x: true, mode: auto}
body: nope
""",
        encoding="utf-8",
    )
    errors = validate_formation(load_formation(p))
    assert any("not_applicable" in e for e in errors)


def test_secret_and_local_path_blocked(tmp_path):
    p = tmp_path / "secret.yaml"
    p.write_text(
        """
id: FS-2026-08-18-secret
type: working_note
title: Contains a path
question: why
epistemic_status: speculative
project_status: proposed
body: see C:\\\\Users\\\\moop\\\\secret and api_key=sk-abcdefghijklmnop
publish: {x: true, mode: auto}
""",
        encoding="utf-8",
    )
    errors = validate_formation(load_formation(p))
    assert any("secret" in e.lower() or "path" in e.lower() for e in errors)


def test_prediction_opened_evidence_blocked():
    p = EX / "FS-2026-08-18-prediction-demo.yaml"
    f = load_formation(p)
    f.data["prediction"]["adjudicating_evidence"] = "opened"
    errors = validate_formation(f)
    assert any("opened" in e for e in errors)


def test_negative_result_is_one_post():
    f = load_formation(EX / "FS-2026-08-18-frrt-negative.yaml")
    plan = render(f)
    assert plan.form in {"single", "thread"}
    root = [p for p in plan.posts if p.role == "root"][0]
    assert "http" not in root.text.lower()
    assert any(p.role == "link_reply" for p in plan.posts)
    joined = " ".join(p.text for p in plan.posts)
    assert "Frozen" in joined or "not cite" in joined.lower() or "DATA_RESOLUTION" in joined


def test_url_weighted_length():
    text = "see https://example.com/very/long/path/that/would/blow/280"
    assert weighted_len(text) == len("see ") + 23
