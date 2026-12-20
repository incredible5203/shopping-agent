# fork_2 v70 evaluation freeze

December 20, 2026 in Berlin · [Implementation](build-log-agent-v70-Codex.md) · [Frozen program](agent_v70.py) · [Metadata](agent_v70.json) · [Technical gate](dist/gate-v70.json) · [Independent results](analysis/v70-build/README.md)

**Evaluation only.** Unauthorized payments and edits remain reproducible. The release check rejects this program. There was no live submission, qualification, main race or paid run.

[Decision](update-plan-agent-v70-Codex-2026-12-19.md) `29b17d0d0ae0fab4535470381d66c278df0d8a7c` and implementation `d65a1f05ff925142e464b49e90ba293eacd563a8` produce the same 899,826 UTF-8 bytes. The working source, distribution, approved trial and archive share SHA-256 `96027452b922df32c61cd25b8a23a86acdc390f8b454da5007aad6cef24acb5b`. The strict limit leaves 173 usable bytes. The layout proof preserves executable behavior. Only `Interview.note_reply` changes semantics.

Both installed build reports agree across 110 peer comparisons. The [team comparison](analysis/v70-build/team-Codex.txt) matches the fresh pre-freeze check and includes 354 public references. All 49 current checks pass. Earlier partial scores remain visible. All [25 regenerated reports](analysis/v70-build/validation-Codex.json) match the decision. In 5,605 offline visits the change preserves 1,659 valid purchases and prevents 92 prohibited payments, leaving 503. A new 364-visit optical store retains 118 valid purchases, gains 96 correct refusals and still has 68 prohibited payments. Across 648 fixed drum orders 128 unauthorized payments and 36 unauthorized edits remain.

The [release check](analysis/v70-plan/audit-Codex.py) evaluates the approved program. The [build verifier](analysis/v70-build/verify-Codex.py) checks the frozen bytes, metadata and local gate. The safety decision is independent of the technical result. Scores here are specific to their fixtures.
