# Cart edit permissions on the integrated v28 snapshot

**Decision after independent challenge.** Reject the terminal-aware alternative and the earlier edit trials. The [later substitution checks](edit-survivors-Codex.json) found 20 lost successes, including ten payments for a superseded item. The original checks below also reproduce six inherited cancellation and conditional restart failures. See the [final assessment](../../update-plan-agent-v29-Codex-2026-12-17.md).

## Where the decisions cross

In `aabed4ce0`, `Request.request_scope` records the cart instruction in a local flag. It only reaches `Runtime.act` as a combined stop alongside a payment hold. A later payment reply can clear the combined state. Neither `CartLines.note_cart` nor checkout validation can undo a cart write after dispatch. The edit experiment keeps the existing stop, stores a separate restriction for the recognized request, and tests it before writing. A prefilled exact basket can proceed through the unmodified payment checks.

A no-edit request disallows even a reduction. A no-add request allows a strictly decreasing quantity for an existing line when the operation has recognizable absolute or delta semantics. The complete batch must pass. Duplicate identifiers, malformed quantities, mixed additions, pending confirmation and discrepancies with a current receipt or view fail closed. The test treats a reduction as permissible under no-add, not as evidence of a separate request to remove an item. The helper uses the internal holdings when neither corroborating record exists. It does not protect against a stale internal count if there is no newer observation, or detect hidden side effects of a store tool.

A received edit revision has to match a bounded instruction and answer context. Raw payment approval alone cannot clear either restriction. After an explicit waiver a new recognized no-edit message blocks writing again. A stronger ban cannot be downgraded by repeating only a ban on additions. These are narrow English forms. A waiver releases the episode-level restriction, so the trial does not bind the next operation to a particular listing. Broader paraphrases, unrelated questions, ambiguous delivery envelopes and unsupported mutation schemas need additional work before general adoption.

## What failed and what was preserved

Run `python3 -IB edit-check-Codex.py` and `python3 -IB edit-end-check-Codex.py` from this directory. The companion JSON files record inputs, trial fingerprints and outcomes. The first runner pins both historical baseline result sets before comparison. The second reconstructs the exact combined trial and requires the original 209 results to remain identical to the refined trial. A synthetic dispatch test raises immediately upon entering the store call. It measures admission and does not simulate completion. The other cases use an offline store with ordinary checkout and finalization paths. They measure no live inference cost or production success rate.

| Check | Integrated v28 | First edit trial | Refined | Terminal-aware |
|---|---:|---:|---:|---:|
| Original orders, including prefilled baskets | 72/96 | 96/96 | 96/96 | 96/96 |
| Original corrections and waivers | 8/16 | 16/16 | 16/16 | 16/16 |
| New message variants | 4/20 | 20/20 | 20/20 | 20/20 |
| Dispatch, quantity, conflict and relock probes | 10/45 | 45/45 | 45/45 | 45/45 |
| Cancellation, restart and alternative authorization | 6/12 | 2/12 | 6/12 | 6/12 |
| Other product, delivery and wording holdouts | 4/20 | 16/20 | 20/20 | 20/20 |

A blanket restriction loses eight valid correction or waiver outcomes in the original 16. Enabling only correction or only release loses four each. The first combined trial still loses a precise single-product revision and a delivered-status wrapper. The refinement restores both. On the first 96 orders all 72 prior successful traces are identical. The 24 corrected traces reduce store calls from 188 to 152 across that suite with no increase in calls, charged amount or contacts in any row.

| Additional challenge | Integrated v28 | Refined with price and reserve | Terminal-aware |
|---|---:|---:|---:|
| Prefilled checkout with the cart and checkout roles aliased | 8/8 | 4/8 | 8/8 |
| Three roles using one simulated tool | 18/32 | 28/32 | 32/32 |
| Plain single-item waiver and nearby negatives | 6/20 | 14/20 | 20/20 |

The alias challenge intentionally remaps the role after the initial cart fill. It is a counterexample to independence of the roles, not an observed race frequency. A tool name by itself does not identify a mutation. The alternative accepts an exact declared checkout with an empty object and empty properties or a single explicit checkout action or mode. It preserves a matching quiet refusal with only a possible reason or a single decline mode or action. Every terminal candidate still goes through the original payment or refusal path. Mixed item, quantity and nested lines stayed blocked even when a polluted fixed argument already included them. The 60 additional checks passed on edit alone, edit with the price package and both with the reserve change. The last source is 899,970 bytes, leaving 29 bytes under the strict limit.

## Remaining blockers

* A reply cancelling the order sets `cancelled_order`. Checkout then declines, but both routes still write one item before declining.
* A conditional restart that requires a free product falls through the original request parser. Both routes write and buy for 1,100 simulated cents. An unconditional explicit restart remains valid.
* An initially cancelled request followed by a bare yes to a general final-instructions question also writes and pays 1,100 simulated cents on both routes.

These six results are unchanged from v28. They require a separate check on cancellation lifetime, the meaning of a later reply, and the difference between plain and conditional restarts. Do not infer safety from the edit tests alone. The tests do not establish protection for arbitrary terminal schemas, unobserved wording, partial dispatch across multiple independent calls, or an intervention after a store has already accepted a write.
