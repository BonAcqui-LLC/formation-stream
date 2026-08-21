from __future__ import annotations

import json
import re
from pathlib import Path

from jsonschema import Draft202012Validator

from .types import CLAIM_TYPES, SENSITIVE, Formation

_SCHEMA = json.loads(
    (Path(__file__).parent / "schema" / "formation.schema.json").read_text(encoding="utf-8")
)
_VALIDATOR = Draft202012Validator(_SCHEMA)

_SECRETISH = re.compile(
    r"(api[_-]?key|secret|token|password|BEGIN [A-Z ]+PRIVATE KEY|sk-[a-zA-Z0-9]{10,})",
    re.I,
)
_LOCAL_PATH = re.compile(r"(?i)([A-Z]:\\| /Users/|/home/)")


class ValidationError(Exception):
    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("\n".join(errors))


def validate_formation(f: Formation) -> list[str]:
    errors: list[str] = []
    for err in _VALIDATOR.iter_errors(f.data):
        loc = ".".join(str(p) for p in err.path) or "(root)"
        errors.append(f"{loc}: {err.message}")

    d = f.data
    kind = d.get("type")
    epi = d.get("epistemic_status")
    if kind in CLAIM_TYPES and epi == "not_applicable":
        errors.append("epistemic_status: scientific formations cannot use not_applicable")

    if kind in {"prediction", "preregistration"}:
        pred = d.get("prediction") or {}
        if not pred.get("statement"):
            errors.append("prediction.statement is required for prediction/preregistration")
        if pred.get("adjudicating_evidence") == "opened":
            errors.append(
                "prediction.adjudicating_evidence is opened — refuse publish; freeze first"
            )

    if kind in {"correction", "rejection"} and not d.get("parent_id"):
        errors.append(f"{kind} requires parent_id")

    vis = d.get("visibility", "public")
    if vis != "public" and d.get("publish", {}).get("x"):
        errors.append("private/internal formations cannot set publish.x true")

    sense = set(d.get("sensitivity") or [])
    if sense & SENSITIVE:
        mode = (d.get("publish") or {}).get("mode")
        if mode in {"auto", "review"}:
            errors.append(
                f"sensitivity {sorted(sense & SENSITIVE)} forces HOLD/DO_NOT_PUBLISH"
            )

    blob = json.dumps(d, ensure_ascii=False)
    if _SECRETISH.search(blob):
        errors.append("capsule looks like it contains a secret or private key")
    if _LOCAL_PATH.search(blob):
        errors.append("capsule contains a local filesystem path; public artifacts need URLs")

    art = d.get("artifact") or {}
    url = art.get("url") or ""
    if url and not (url.startswith("https://") or url.startswith("http://")):
        errors.append("artifact.url must be http(s)")

    if d.get("publish", {}).get("x") and not d.get("question") and not d.get("body"):
        if kind not in {"milestone", "code", "dataset"}:
            errors.append("need question or body to render a public post")

    return errors


def assert_valid(f: Formation) -> None:
    errors = validate_formation(f)
    if errors:
        raise ValidationError(errors)
