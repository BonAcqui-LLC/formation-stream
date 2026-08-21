from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

EPISTEMIC = {
    "observed",
    "derived",
    "strongly_inferred",
    "model_dependent",
    "consistent_with",
    "speculative",
    "unknown",
    "not_applicable",
}

PROJECT_STATUS = {
    "proposed",
    "testing",
    "hold",
    "supported",
    "constrained",
    "rejected",
    "frozen",
    "reproduced",
    "not_reproduced",
}

# Types that are scientific claims and MUST carry a real epistemic status
# (not_applicable is allowed only for operational milestones).
CLAIM_TYPES = {
    "conjecture",
    "working_note",
    "prediction",
    "preregistration",
    "result",
    "negative_result",
    "correction",
    "rejection",
    "paper",
    "replication",
    "falsifier",
}

SENSITIVE = {"medical", "legal", "security", "personal", "unreleased"}

DEFAULT_MODE = {
    "thought": "review",
    "connection": "review",
    "question": "auto",
    "conjecture": "review",
    "working_note": "auto",
    "prediction": "review",
    "preregistration": "review",
    "experiment_start": "review",
    "result": "review",
    "negative_result": "auto",
    "hold": "auto",
    "correction": "auto",
    "rejection": "auto",
    "milestone": "review",
    "paper": "review",
    "dataset": "review",
    "code": "review",
    "correspondence": "hold",
    "replication": "review",
    "falsifier": "auto",
    "open_question": "auto",
    "collab_request": "review",
}


@dataclass
class RenderedPost:
    text: str
    role: str  # root | body | link_reply
    quote_of: str | None = None


@dataclass
class RenderPlan:
    form: str  # single | thread | quote
    posts: list[RenderedPost]
    link: str | None = None
    notes: list[str] = field(default_factory=list)


@dataclass
class Formation:
    path: Path
    data: dict[str, Any]

    @property
    def id(self) -> str:
        return self.data["id"]
