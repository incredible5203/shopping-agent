# Train v119 update decision

22 December 2026 in Berlin · [Frozen control](freeze-agent-v118-Codex-2026-12-22.md) · [Failure analysis](analysis/v119-plan/review-Codex.md) · [Experiments and risks](analysis/v119-plan/design-Codex.md) · [Reproduction](analysis/v119-plan/README-Codex.md) · [Decision record](analysis/v119-plan/decision-Codex.json)

## Scope approved for implementation and repeat evaluation

Start from [v118](agent_v118.py) at `26bc744e8b97c12b398f1889ee0cb3593e6b9816`, 899,708 bytes, SHA-256 `940d252555b1a8d006c096ba86ba24e77bfa61db6336894da53b67ed5abc70a6`. The only approved target is `joined` in [the trial generator](analysis/v119-plan/trials-Codex.py), 899,258 bytes, SHA-256 `0b482f28a37aa5acd7f6376bc27bf75a45fdae06440b840b73baf774f37534ef`. This decision leaves v118 installed. No v119 archive, paid inference, live result or submission is authorized by the plan.

**First priority is to keep product attributes, explicit price limits and buyer approval attached to the same request.** For example, a buyer requests steel, asks for approval and limits the total to 503 cents. The selected trial recovers the property, permits the quoted amount after “Please pay now” and prevents payment after a one-cent increase. “Yes, go ahead” can still erase the limit. The plan expressly retains this as an open defect.

### Ordered steps and minimum rollback

| Stage | Bytes | Change and check | Roll back to |
|---|---:|---|---|
| `compact` | 898,758 | Factor 13 strings, reverse-expand to the frozen syntax tree, check every literal, external key and indirect field read. | Frozen v118 |
| `cap` | 898,835 | Extend the full order-head match in `Request.read_budget` to one exact item with one literal property. Preserve unit, fee, strictness, scheduling, actor and all remaining clauses. | `compact` |
| `terms` | 898,917 | In `Request.read_items` allow the terminal wait or prohibition followed by one bounded US-cent clause when recovering a missing property. Retain the full original text for every other reader. | `cap` |
| `limited` | 899,244 | After grant tracking in `Interview.note_reply` retain an already existing hold for a complete eligible report, hesitation or explicit wait. Never turn a preference, merchant statement or failed delivery into consent. | `terms` |
| `joined` | 899,258 | Let a verified cancellation in response to a pending hold pause edits. Preserve the existing exclusions for checkout-only stops, later resumptions, untrusted answers and scheduled processing. | `limited` |

Each stage has its own [size and SHA-256](analysis/v119-plan/final/bindings-Codex.json). Compile and reverse each stage. The release target leaves 741 usable bytes under the strict limit. On failure roll back the offending stage and its dependents. Reassess any other combination against the same tests. Do not copy model outputs, fixture identifiers, program metadata or evaluation logic into the agent.

### Acceptance gates

* Reproduce the [1,040 individual property and price comparisons](analysis/v119-plan/properties-Codex.tsv). Require the observed 308/464, 176/384 and 144/192 including the original successes. There must be no new errors per case, no additional model prompt, charge, contact, read, edit or step. Compare the accepted operations as well as the final receipt. Preserve 128/128 confirmation controls and 16/16 initial cancellation follow-ups.
* Reproduce all [4,480 main and timed observations](analysis/v119-plan/coverage-Codex.tsv) exactly. Keep the 3,880 mixed, reversed and isolated seller visits, both insertion orders and all 3,080 revisions. Require 24/48 exact briefs, 144/144 seller decisions, 36 unchanged ambiguity controls and an unchanged 15-case dispatch boundary. These are preservation floors. The 368 remaining failures require further work.
* Repeat all retained tests with the original input and scoring code. Permit only the audited `mandate` transitions from empty to `hold` in the recorded waiting histories. Match each full action, buyer exchange, quantity, intermediate write, quote, charge, receipt, termination and resource account. Require the exact transition ledger and dynamic observations described in the [evidence guide](analysis/v119-plan/README-Codex.md). Stop replay at a changed model request and obtain a fresh independent result before acceptance.
* Reconcile every old and additional binding, indirect key, checked load and consumer. Require all 46,157 original load origins, 188 new loads, unchanged field ownership and method resolution. Recheck both installed artifacts, independent builder comparisons, team similarity and all 49 current local checks. Retain all legacy failures in the report. An unexplained difference, weakened positive control or new unauthorized action blocks freezing.

## Separate work in priority order

1. **Price and reply lifetime.** Do not discard a ceiling on cosmetic changes to a grant. Track the existing limit, explicit withdrawal or replacement, and quoted amount independently of whether a purchase was approved. Preserve strict equality. Correct the twelve remaining negative replies in the 192-case diagnostic combination. Require real waivers and stricter replacement terms to survive before touching shared `record_spending`.
2. **Positive cart increases.** Resolve the active item, operation schema, confirmed old count, signed change, seller revision and evidence before allowing an increase. Protect explicit reductions and removals. Check the conflicting and unknown controls from [the dispatch probe](analysis/v119-plan/guard-Codex.json). Budget detail reads for sparse sellers and require the customer exchange and termination to remain feasible. A blanket veto and unconditional lookup are excluded.
3. **Copying, interruption and restart.** Derive live action, literal count, authenticated speaker and order revision separately. Reproduce the 46 failing scripts and all passing controls before trying changes to cancellation grammar or the recent-grant window. Distinguish approval to prepare from approval to buy. Require zero new errors under the 970-case [alternate tests](analysis/v119-plan/interruptions-Codex.json), both timing cohorts and every original order.
4. **Other independent changes.** Recompute seller ownership on relevant item or category changes, then test quantities, pack units, substitutions, incompatible variants and links separately. Keep the 11 compound wrong payments, 84 approval misses, 24 unfinished chronological cases and false success reports visible. Verify replacements against receipts, available actions and the actual buyer requirement. The [review](analysis/v119-plan/review-Codex.md) specifies each shared path and its controls.

These priorities define further research. Only the five byte-pinned stages above enter the next implementation.
