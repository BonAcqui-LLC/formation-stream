# X-specific decisions (deliberate departures)

This file is the record of where Formation Stream did **not** follow the original sketch, because X's current product, pricing, and reading habits make a different shape better.

None of this is a claim about confidential ranking. It is ordinary 2026 operator knowledge plus fail-closed engineering.

## 1. One post is the default. Seven-post threads are a last resort.

Most readers see post 1. Posts 4–7 are a filing cabinet. A paper does not automatically become a 7-beat thread.

The renderer packs the question, the finding, the status, and the killer test into as few posts as will fit. Threads happen when the argument actually has beats, not because a template has seven slots.

Premium long posts (env `X_LONG_POSTS=1`) may emit up to ~1.8k characters as a *single* post. We still do not dump a paper into 25k characters on X. X is the invitation. The artifact is the record.

## 2. Canonical URLs go in a reply, not the root.

As of 2026, X API pay-per-use charges **about thirteen times more** for a post that contains a URL than for a text/media post without one. Independently, many operators put links in a reply because the root stays readable in the timeline.

Formation Stream therefore:

- keeps the root post URL-free when an artifact URL exists;
- appends a `link_reply`: `Canonical: https://...`;
- still requires that a reader can reach the artifact.

If that pricing or product behavior changes, change the renderer. Do not romanticize the workaround.

## 3. Corrections quote. They do not impersonate a new discovery.

X already has a public lineage primitive: the quote post. A `correction` or `rejection` quotes the parent formation's X id when a receipt exists. That is better than a new thread that pretends history started today.

## 4. Do not schedule a drumbeat.

Uniform 3×/day posting looks like a bot and trains people to ignore you. This publisher emits when a formation is frozen. Silence is a valid output.

Daily cap default: 8 X posts (thread legs count). Research orgs that remain readable are usually under that without a cap.

## 5. Do not harvest replies in v1.

Automatic reply scraping is a ToS, spam, privacy, and epistemic trap. Popularity is not evidence. v1 writes a **manual inbox format** (`formation inbox` is reserved) and a machine-readable `feed/formations.json` of *our* emissions.

v2 may pull mentions into `inbox/` as `candidate_external_evidence` with `likes ≠ evidence` stamped on the object. Nothing auto-promotes. Nothing auto-replies.

## 6. OAuth 1.0a user context, not app-only, not 2-hour OAuth 2 tokens.

Posting as Jim/Melissa's research account needs user context. OAuth 2 PKCE access tokens that expire every two hours are a good way to get "maybe posted" states. OAuth 1.0a access tokens are the boring stable choice for a fail-closed publisher.

## 7. Dry-run is the default. Live requires two keys.

`FORMATION_STREAM_DRY_RUN=1` by default. `--live` without `--yes` refuses. `--live` while dry-run is on becomes a dry-run and says so. Kill switch: env or `.formation-stream.lock`.

A timeout must never become a second post of the same text. Thread resume publishes *only* unpublished legs, using stored X ids.

## 8. House ads, hashtags, and @-spam are off.

No hashtag soup. No tagging famous accounts to juice distribution. No "BREAKTHROUGH". Negative results use the same pipe as papers.

## 9. GitHub commits are not formations.

The Action validates. It does not tweet every push. Live publish is `workflow_dispatch` with an explicit path and `live=yes`, plus secrets, plus dry-run off.

A merge is engineering. A YAML in `formations/` with `publish.mode: auto` and a human moving it to `approved/` is still not enough to fire the API without dispatch. That is intentional friction.

## 10. Native Articles / Communities / Spaces

Out of v1. Articles would be right for a finished paper *if* the account has Premium and the paper is already canonical elsewhere. Do not generate Articles from speculative notes.
