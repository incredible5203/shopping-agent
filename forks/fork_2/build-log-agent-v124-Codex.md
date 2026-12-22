# Train v124 implementation and verification

22 December 2026 in Berlin · [Approved work](update-plan-agent-v124-Codex-2026-12-22.md) · [Reproduction](analysis/v124-build/README-Codex.md) · [Validation](analysis/v124-build/validation-Codex.json)

The pinned [generator](analysis/v124-build/implement-Codex.py) reproduced `retest/combined` from commit `647628be7e844a863d2ca47b44a99a5c5ad249a9`. Source and distribution contain 899,992 UTF-8 bytes with SHA-256 `4adb786399735c7315838b9a1d3993125616cfe63e35d89f9c18682d5952b0a4`. Seven bytes remain below the exclusive size ceiling. v123 is intact.

## What changed

* Six short Runtime methods replace repeated expressions, recovering 596 bytes before the decision changes. They read live state on every call.
* `Interview.interview` and `Loom.call_reply` share the single-order match. For supported wait instructions with a trailing cent limit, `read_process` and `keep_messages` reserve the approval question within the existing allowance. An existing step keeps its place.
* `CartGate.approval_hold` requires an affirmative answer and a known price for that order. `Interview.note_reply` and `apply_instruction` preserve the applicable limit separately from approval. They distinguish limited approval of an attribute, a question about approval and a refusal from the supported direct approval forms. Explicit replacement and withdrawal keep their own paths.
* A trailing condition can change which question is asked and when a payment stops. The [case changes](analysis/v124-plan/effects-Codex.tsv) identify the seller effects. No public race, product identity or grading rule enters the working file.

## Verification

The [replay](analysis/v124-build/history-Codex.json) reproduced all 35 selected reports and seven historical series, including the compressed row digests. The common build compared 182 entries. An independent comparison found zero additional overlap across 200 peer entries after accounting for 354 public artifacts. The compatibility harness passed 49 current checks, compared 21 pages and covered 67 duties, 56 holds and nine resource scenarios. Older compatibility scores in the record still include failures.

| Local panel | v123 | v124 |
|---|---:|---:|
| Direct entry | 140/192 | 192/192 |
| Four price conditions | 220/384 | 384/384 |
| Other products and contexts | 72/480 | 480/480 |
| Reply target and question | 48/256 | 256/256 |
| Transfer | 32/96 | 96/96 |
| Tariff replay | 268/384 | 320/384 |
| Additional tariff replay | 144/240 | 224/240 |

The panels overlap. No previously correct case regressed on these comparisons. Customer contacts and seller actions did not increase per case. Some prevented payments required up to 18 more proposed model calls. The two accounted panels changed from 2,588 to 2,112 and 1,480 to 1,488 calls. Their simulated charges changed from $2.7162 to $2.1792 and $2.1620 to $1.7752. High-cost paths still missed 64 and 16 purchases respectively. These are local results with scripted replies.

The [graph](analysis/v124-build/graph-Codex.json) covers 38 classes, 1,305 functions, 2,162 compiled scopes, 20,145 names bound or referenced within scopes and 621 fields. Of those fields 272 have multiple writers. The [conditional reads](analysis/v124-build/conditional-Codex.tsv) include `lim` and `msg`, whose deferred uses depend on reply and process eligibility. [Dynamic checks](analysis/v124-build/trace-Codex.json) observed 315 of 325 Loom fields in 1,222 visits. [Hash seeds](analysis/v124-build/owners-Codex.json) changed only the number of short-circuited generator calls under `Interview.adopt_labels` in the owner counters. The independent physical panels scored 34,624 of 34,640 with 16 edit-only outcomes. Neither the trace nor a passing build certifies every possible seller or approval expression.
