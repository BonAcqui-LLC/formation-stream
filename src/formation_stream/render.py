from __future__ import annotations

from .types import Formation, RenderPlan, RenderedPost
from .xtext import clip_paragraphs, fits

EPI_VOICE = {
    "observed": "This is observed, not interpreted beyond the record.",
    "derived": "Derived from the stated premises — not independently measured.",
    "strongly_inferred": "Strongly inferred. Still not a demonstration.",
    "model_dependent": "This holds inside the model. Outside it, we do not know.",
    "consistent_with": "Consistent with the evidence. Not established by it.",
    "speculative": "We don't know yet.",
    "unknown": "Status: UNKNOWN. That is the honest result.",
    "not_applicable": "",
}

STATUS_VOICE = {
    "proposed": None,
    "testing": "In test.",
    "hold": "HOLD.",
    "supported": "Supported inside the declared assay.",
    "constrained": "Constrained — weaker than earlier wording.",
    "rejected": "Rejected under the declared test.",
    "frozen": "Frozen.",
    "reproduced": "Reproduced.",
    "not_reproduced": "Not reproduced.",
}


def render(f: Formation, *, prior_x_id: str | None = None) -> RenderPlan:
    d = f.data
    kind = d["type"]
    prefer = (d.get("publish") or {}).get("prefer") or "auto"
    notes: list[str] = []

    paras = _paragraphs(d, kind)
    link = (d.get("artifact") or {}).get("url")

    # X 2026 pay-per-use charges ~13x for posts that contain a URL.
    # Keep the root post URL-free; put the canonical link in a reply.
    link_reply = None
    if link:
        notes.append("canonical URL placed in a reply, not the root post")
        link_reply = f"Canonical: {link}"

    form = prefer
    if prefer == "auto":
        form = _auto_form(kind, paras, prior_x_id)

    quote_of = prior_x_id if form == "quote" or kind in {"correction", "rejection"} else None
    if quote_of:
        notes.append("correction/rejection quotes the parent post when an X id is known")

    packed = clip_paragraphs(paras)
    if form == "single" and len(packed) > 1:
        notes.append("could not fit honestly in one post; emitted a short thread")
        form = "thread"
    if form in {"single", "quote"} or (form == "auto" and len(packed) == 1):
        posts = [RenderedPost(text=packed[0], role="root", quote_of=quote_of)]
        form = "quote" if quote_of else "single"
    else:
        posts = [
            RenderedPost(
                text=p,
                role="root" if i == 0 else "body",
                quote_of=quote_of if i == 0 else None,
            )
            for i, p in enumerate(packed)
        ]
        form = "thread" if len(posts) > 1 else ("quote" if quote_of else "single")
        if len(posts) > 6:
            notes.append("first post still carries the load; later legs are optional reading")

    if link_reply:
        posts.append(RenderedPost(text=link_reply, role="link_reply"))

    # Never let a URL sneak into the root if we can help it.
    if posts and "http" in posts[0].text.lower() and link and posts[0].text.strip() != (link_reply or ""):
        notes.append("root post still contains a URL; check capsule body")

    return RenderPlan(form=form, posts=posts, link=link, notes=notes)


def _auto_form(kind: str, paras: list[str], prior_x_id: str | None) -> str:
    if kind in {"correction", "rejection"} and prior_x_id:
        return "quote"
    joined = "\n\n".join(paras)
    if kind in {"negative_result", "hold", "question", "open_question", "falsifier", "thought"}:
        return "single" if fits(joined) else "thread"
    if kind == "paper":
        return "thread"
    return "single" if fits(joined) else "thread"


def _paragraphs(d: dict, kind: str) -> list[str]:
    title = d["title"].rstrip(".")
    q = (d.get("question") or "").strip()
    body = (d.get("body") or "").strip()
    epi = d.get("epistemic_status")
    pst = d.get("project_status")
    holds = d.get("holds") or []
    fals = d.get("falsifiers") or []
    claims = d.get("claims") or []
    evidence = d.get("evidence") or []
    invite = (d.get("invitation") or "").strip()
    pred = d.get("prediction") or {}

    p: list[str] = []

    if kind == "negative_result":
        p.append(f"{title}.")
        if body:
            p.append(body)
        elif q:
            p.append(q)
        if evidence:
            p.append(evidence[0])
        p.append(_status_line(epi, pst, frozen_negative=True))
        if holds:
            p.append("Do not cite this as support for a stronger claim.")
        if invite:
            p.append(invite)
        else:
            p.append("If you see a simpler reading, say so.")
        return p

    if kind in {"hold", "rejection"}:
        p.append(f"{title}.")
        if body:
            p.append(body)
        p.append(_status_line(epi, pst))
        if holds:
            p.append(holds[0])
        return p

    if kind == "correction":
        p.append(f"Correction: {title}.")
        if body:
            p.append(body)
        if claims:
            p.append(f"What stands now: {claims[0]}")
        p.append(_status_line(epi, pst))
        p.append("The original formation stays in the record.")
        return p

    if kind in {"prediction", "preregistration"}:
        stmt = pred.get("statement") or q or title
        p.append(stmt)
        if pred.get("baseline"):
            p.append(f"Baseline: {pred['baseline']}")
        if pred.get("scoring_rule"):
            p.append(f"Score: {pred['scoring_rule']}")
        p.append("Adjudicating evidence is withheld. This wording is frozen.")
        p.append(_status_line(epi, pst))
        return p

    if kind in {"question", "open_question"}:
        p.append(q or f"{title}?")
        if body:
            p.append(body)
        p.append(_status_line(epi, pst) or "We don't know yet.")
        p.append(invite or "If you see the next move, tell us.")
        return p

    # Default: notebook voice. Question first if we have one.
    if q:
        p.append(q)
    else:
        p.append(title)

    if body:
        p.append(body)
    elif claims:
        p.append(claims[0])

    if evidence and kind in {"result", "paper", "replication", "milestone"}:
        p.append(evidence[0])

    status = _status_line(epi, pst)
    if status:
        p.append(status)

    if fals and kind in {"conjecture", "working_note", "paper", "result"}:
        p.append(f"The thing that would kill it: {fals[0]}")

    if holds and kind in {"working_note", "paper", "conjecture"}:
        p.append(f"Not claimed: {holds[0]}")

    p.append(invite or "If you see something we don't, say so.")
    return p


def _status_line(epi: str | None, pst: str | None, frozen_negative: bool = False) -> str:
    bits = []
    if frozen_negative:
        bits.append("Frozen negative control.")
    else:
        sv = STATUS_VOICE.get(pst or "", None)
        if sv:
            bits.append(sv)
    ev = EPI_VOICE.get(epi or "", "")
    if ev:
        bits.append(ev)
    return " ".join(bits)
