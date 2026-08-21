# Formation schema

JSON Schema: `src/formation_stream/schema/formation.schema.json`

Id format: `FS-YYYY-MM-DD-slug`

Types, epistemic statuses, and project statuses are enums. Additional properties are rejected so we cannot smuggle claims in mystery fields.

Scientific types cannot use `epistemic_status: not_applicable`.

Predictions require `prediction.statement` and refuse publish if `adjudicating_evidence: opened`.
