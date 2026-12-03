# Public model metadata evidence

This directory records unauthenticated, read-only GET responses retrieved on
December 3, 2026 for the [model recommendation](../../openrouter-model-selection-2026-12-03.md).
No inference endpoint was called and no API credential was used.

Each JSON envelope contains the URL, retrieval time, HTTP status, SHA-256 of
the original HTTP response body and the parsed response. `openrouter-catalog.json`
retains only the eight selected model records; its `selection_only: true`
and source-body hash distinguish that subset from the full fetched catalog.
Other JSON files retain their complete parsed response. Parsing and pretty
printing change bytes; `source_body_sha256` does not hash the envelope file.

The ORO allowlist and OpenRouter availability are separate checks. Model-level
capabilities can be a union of capabilities that differ by endpoint. No
response here demonstrates that a paid request through a specific account or
the ORO proxy succeeds, disables reasoning in practice, or earns a race score.

`manifest.json` hashes the saved JSON evidence envelopes, excluding itself.
Provider prices/capabilities and allowlists can change; consult their recorded
retrieval times before reusing this snapshot.
