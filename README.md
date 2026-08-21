# Formation Stream

Public research-formation publisher for Fractalish.

X is a megaphone and a sensor, not a pulpit. The scientific record stays in Git, papers, hashes, and receipts. The post is an invitation to attack that record.

This is **not** a marketing bot. It will happily publish a frozen null. It will refuse to publish a vibe.

```
research event  →  YAML capsule  →  validate  →  render  →  X (maybe)
                                      ↓
                                   receipt
```

## Why this shape

Documented in [`docs/x-decisions.md`](docs/x-decisions.md). Short version:

- One post by default. Threads only when the argument has beats.
- Canonical links live in a **reply**, not the root (2026 X API bills URL posts ~13× text posts; also reads better).
- Corrections **quote** the parent post.
- Dry-run is default. Live needs `--live --yes` and `FORMATION_STREAM_DRY_RUN=0`.
- Commits are not tweets. GitHub Actions will not fire the API on every push.
- Reply harvesting is **not** in v1.

## Install

```bash
cd formation-stream
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
```

## Daily use

```bash
formation new FS-2026-08-20-ssd-question --type question --title "Where does the missing history live"
formation validate formations/drafts/FS-2026-08-20-ssd-question.yaml
formation preview formations/examples/FS-2026-08-18-frrt-negative.yaml
formation publish formations/examples/FS-2026-08-18-frrt-negative.yaml
```

Live (after copying `.env.example` → `.env` and turning dry-run off):

```bash
# Windows PowerShell
$env:FORMATION_STREAM_DRY_RUN="0"
formation publish path.yaml --live --yes
```

Kill switch: set `FORMATION_STREAM_DISABLED=1` or write `.formation-stream.lock`.

## Capsule

See examples in `formations/examples/`. Required fields: `id`, `type`, `title`, `epistemic_status`, `project_status`, `publish`.

Epistemic statuses: `observed | derived | strongly_inferred | model_dependent | consistent_with | speculative | unknown | not_applicable`

`not_applicable` is illegal on scientific types. Interesting is not true. Code executed is not claim validated.

## Tests

```bash
pytest -q
```

Failure cases covered: invalid epistemic status, secrets/local paths, opened prediction evidence, dry-run receipts, duplicate live posts, thread failure after post 1, kill switch, review-mode block, correction without parent.

## Secrets

Never in git. X OAuth **1.0a** user-context tokens in the environment. See `.env.example`.

## v1 / later

v1: schema, validator, preview, dry-run, live single+thread, receipts, idempotency, partial-thread resume, kill switch, CLI, Action, JSON feed.

Later, on purpose: media upload, cover cards, mention inbox as candidate evidence (not truth), scheduling, dashboard, R2R hook.

## License

Same split as Fractalish: research text CC BY 4.0, software MIT, names and marks reserved. See [LICENSE](LICENSE).
