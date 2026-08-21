# Architecture

```
formation YAML  →  validate  →  render  →  safety  →  (dry-run | X)  →  receipt
                                                                      →  feed/formations.json
```

X prose is **not** the scientific record. The YAML (plus Git, hashes, papers, code) is. The post is a public invitation to attack that record.

## Objects

| Object | Role |
|---|---|
| Formation capsule | Machine-readable event. Lives in `formations/` |
| Render plan | X-specific posts, decided after the capsule |
| Receipt | Exact publication state. One file per formation id |
| Feed | Machine-readable list of *successfully* posted ids |

## Lifecycle

1. `formation new FS-YYYY-MM-DD-slug`
2. Edit. Keep `visibility: public` only if the artifact is actually public.
3. `formation validate` / `preview`
4. `publish.mode`: `review` until someone changes it to `auto` **and** means it
5. `formation publish path.yaml` dry-runs
6. `FORMATION_STREAM_DRY_RUN=0 formation publish path.yaml --live --yes`

## Modes

| mode | meaning |
|---|---|
| auto | may go live if dry-run is off and kill switch is clear |
| review | preview only |
| hold / private / do_not_publish | never posts |

Defaults: questions, HOLDs, negative results, corrections, falsifiers may auto. Papers, predictions, preregistrations, results, datasets, code stay **review**. Correspondence stays **hold**. Medical/legal/security/personal/unreleased sensitivity forces hold.

## Thread failure

Each successful X id is written to the receipt **before** the next post. If post 3/6 fails, status is `partial`. Retry continues from slot 3. It never recreates 1–2.

If the receipt cannot be written after a successful post, an orphan file is stored under `receipts/orphans/` and the process exits. Do not republish by guesswork.

## Feedback loop (not v1 runtime)

Desired later:

```
X replies → inbox candidate → R2R qualification → new formation
likes ≠ evidence
```

See `docs/x-decisions.md`.
