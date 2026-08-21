from __future__ import annotations

import os
import re

URL_RE = re.compile(r"https?://\S+", re.I)
# X counts each URL as 23 characters via t.co.
TCO = 23


def weighted_len(text: str) -> int:
    urls = URL_RE.findall(text)
    stripped = URL_RE.sub("", text)
    return len(stripped) + TCO * len(urls)


def limit() -> int:
    if os.environ.get("X_LONG_POSTS", "0") in {"1", "true", "yes"}:
        return 1800
    return 270


def fits(text: str, cap: int | None = None) -> bool:
    return weighted_len(text) <= (cap or limit())


def clip_paragraphs(paragraphs: list[str], cap: int | None = None) -> list[str]:
    """Pack paragraphs into posts under the weighted limit. Never split a URL."""
    cap = cap or limit()
    posts: list[str] = []
    buf = ""
    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        candidate = para if not buf else f"{buf}\n\n{para}"
        if fits(candidate, cap):
            buf = candidate
            continue
        if buf:
            posts.append(buf)
            buf = ""
        if fits(para, cap):
            buf = para
            continue
        # Hard wrap by sentences, then words.
        for chunk in _split_hard(para, cap):
            if buf and not fits(f"{buf} {chunk}", cap):
                posts.append(buf)
                buf = chunk
            else:
                buf = f"{buf} {chunk}".strip() if buf else chunk
    if buf:
        posts.append(buf)
    return posts


def _split_hard(text: str, cap: int) -> list[str]:
    sentences = re.split(r"(?<=[.!?])\s+", text)
    out: list[str] = []
    buf = ""
    for s in sentences:
        cand = s if not buf else f"{buf} {s}"
        if fits(cand, cap):
            buf = cand
        else:
            if buf:
                out.append(buf)
            if fits(s, cap):
                buf = s
            else:
                out.extend(_words(s, cap))
                buf = ""
    if buf:
        out.append(buf)
    return out


def _words(text: str, cap: int) -> list[str]:
    words = text.split()
    out: list[str] = []
    buf = ""
    for w in words:
        cand = w if not buf else f"{buf} {w}"
        if fits(cand, cap):
            buf = cand
        else:
            if buf:
                out.append(buf)
            buf = w
    if buf:
        out.append(buf)
    return out
