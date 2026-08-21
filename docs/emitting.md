# How the team should emit a formation

A commit is not a formation. A chat message is not a formation.

Emit a capsule when something **consequential** froze: a result, a null, a HOLD, a correction, a prediction, a paper, a real question.

## Checklist

1. One idea per id. New claim → new id. Corrections get a new id and `parent_id`.
2. Fill `epistemic_status`. If you cannot, you are not ready.
3. Fill at least one falsifier for conjectures, notes, papers, results.
4. `artifact.url` is https, or omit it. No `C:\` paths.
5. `publish.mode: review` until a human says otherwise.
6. `formation preview path.yaml`
7. If the rendered voice sounds like a press release, rewrite the capsule, not the renderer.

## Suggested defaults

| happened | type | mode |
|---|---|---|
| we noticed a question | question / open_question | auto |
| we ran it and it failed usefully | negative_result | auto |
| we are not claiming this yet | hold | auto |
| we overspoke | correction | auto |
| we froze a bet | prediction / preregistration | review |
| we shipped a paper | paper | review |
| we tagged a release | code / dataset | review |
| someone emailed a citation | correspondence | hold |

## R2R

Hot assimilation stays in R2R. This publisher only sees formations that have already been named as public. Do not point it at the whole repo.
