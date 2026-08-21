from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Any, Protocol

import httpx
from authlib.integrations.httpx_client import OAuth1Auth


class XError(Exception):
    def __init__(self, message: str, *, status: int | None = None, retryable: bool = False):
        super().__init__(message)
        self.status = status
        self.retryable = retryable


class Poster(Protocol):
    def create_post(
        self,
        text: str,
        *,
        reply_to: str | None = None,
        quote_of: str | None = None,
    ) -> str: ...


@dataclass
class MemoryPoster:
    """Tests and dry-run. Never talks to X."""

    posts: list[dict] = None
    fail_at: int | None = None
    fail_message: str = "injected failure"

    def __post_init__(self):
        if self.posts is None:
            self.posts = []

    def create_post(
        self,
        text: str,
        *,
        reply_to: str | None = None,
        quote_of: str | None = None,
    ) -> str:
        idx = len(self.posts)
        if self.fail_at is not None and idx == self.fail_at:
            raise XError(self.fail_message, status=500, retryable=True)
        pid = f"mem_{idx + 1:04d}"
        self.posts.append(
            {"id": pid, "text": text, "reply_to": reply_to, "quote_of": quote_of}
        )
        return pid


class XClient:
    """OAuth 1.0a user-context client for POST /2/tweets.

    Chosen over OAuth 2.0 PKCE because access tokens do not expire every two
    hours, which is what you want for a fail-closed publisher.
    """

    def __init__(
        self,
        *,
        api_key: str,
        api_secret: str,
        access_token: str,
        access_token_secret: str,
        base: str = "https://api.x.com",
    ):
        self._auth = OAuth1Auth(api_key, api_secret, access_token, access_token_secret)
        self._base = base.rstrip("/")

    def create_post(
        self,
        text: str,
        *,
        reply_to: str | None = None,
        quote_of: str | None = None,
    ) -> str:
        body: dict[str, Any] = {"text": text}
        if reply_to:
            body["reply"] = {"in_reply_to_tweet_id": reply_to}
        if quote_of:
            body["quote_tweet_id"] = quote_of
        with httpx.Client(auth=self._auth, timeout=30.0) as client:
            r = client.post(f"{self._base}/2/tweets", json=body)
        return _parse_create(r)


def client_from_env() -> XClient:
    missing = [
        k
        for k in (
            "X_API_KEY",
            "X_API_SECRET",
            "X_ACCESS_TOKEN",
            "X_ACCESS_TOKEN_SECRET",
        )
        if not os.environ.get(k)
    ]
    if missing:
        raise XError(f"missing credentials: {', '.join(missing)}")
    return XClient(
        api_key=os.environ["X_API_KEY"],
        api_secret=os.environ["X_API_SECRET"],
        access_token=os.environ["X_ACCESS_TOKEN"],
        access_token_secret=os.environ["X_ACCESS_TOKEN_SECRET"],
    )


def _parse_create(r: httpx.Response) -> str:
    if r.status_code == 429:
        raise XError("rate limited", status=429, retryable=True)
    if r.status_code in {500, 502, 503, 504}:
        raise XError(f"X server {r.status_code}", status=r.status_code, retryable=True)
    if r.status_code in {401, 403}:
        raise XError(f"auth/permission {r.status_code}: {r.text[:300]}", status=r.status_code)
    if r.status_code >= 400:
        raise XError(f"X error {r.status_code}: {r.text[:300]}", status=r.status_code)
    try:
        data = r.json()
        return str(data["data"]["id"])
    except Exception as exc:
        raise XError(f"unreadable X response: {r.text[:300]}") from exc


def sleep_retry(attempt: int) -> None:
    time.sleep(min(30.0, 1.5 ** attempt))
