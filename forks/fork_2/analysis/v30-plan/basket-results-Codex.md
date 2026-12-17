# v29 basket coverage and the cost of showing extra comparisons

**Decision.** Preserve the existing read sequence and checkout feedback. Neither [disposable change](basket-Codex.py) meets the [pretrial requirements](basket-protocol-Codex.md). There is no evidence for replacing a detail read or appending cached product data in the next build. Neither experiment changes the frozen source, the build or the shop judge.

## Where the losses arise

The [authenticated histories](basket-history-Codex.json) contain all 14 paid baskets, 288 model requests and 1,220 shop actions. A profile on the unchanged v29 had to reproduce the [paid replay](../v29-paid/impact-Codex.json) first. The observer counted every search, compare and direct detail against the actual store log. It made exploratory eligibility checks on copies of the live state. Traces are independent of the new store probes.

| Outcome | Episodes | Credited positions | Searches | Comparisons | Details | Blocked choice edits | Checkout vetoes |
|---|---:|---:|---:|---:|---:|---:|---:|
| Complete | 5 | 22/22 | 218 | 61 | 45 | 0 | 0 |
| Partially credited orders | 5 | 15/26 | 220 | 70 | 43 | 0 | 0 |
| Declines | 4 | 0/24 | 208 | 94 | 104 | 46 | 14 |

- Two declined six-product tasks beginning `t-56b3551396` account for all 46 blocked choice edits. The four-product task with that same first ID succeeded. The [choice exits](../v29-paid/choices-Codex.json) distinguish an empty set of fields from a missing item match on a basket too large for the group offer. Scheduling an extra read alone would not ensure an offer satisfying the customer's choice requirement.
- The six-product event task beginning `t-0040fbe66b` accounted for all 14 checkout vetoes and 83 detail requests. Its ordinary six-product counterpart placed a partial order with the first three positions uncredited. The six-product event decline beginning `t-a38af7fbd2` had neither choice nor checkout veto. The ordinary counterpart earned all six credits. It would be incorrect to treat all four declines as one failure.
- Five actual orders lost eleven positions, eight graded `needs_not_found` and three `request_not_met`. The two six-product orders beginning `t-3254025544` missed the same first and fifth positions despite 117 versus 57 store operations. None of the five partial orders used the ranked refusal reads targeted by the old substitution. Treating every missing grade as lack of search does not explain the evidence.

Every one of 72 parsed item positions had an interval with an active requirement, no proven candidate and at least one as-yet unread, uniquely owned listing with observable stock and an affordable known price. Every position also had at least one such listing selected for reading. For each item, `first` in the trace records the first observed opportunity, actual use and last use. This screen uses the current basket subtotal, quantity, observed spending constraints and reserve. It cannot certify hidden attributes, the final price or feasibility after filling all other positions. Parsed item numbers are separate from the judge's task order.

## Exact coupling

1. [Absorption](../../agent_v29.py#L3631) walks a deeper tree than [records_in](../../agent_v29.py#L3874). Five observed [compare_batches](../../agent_v29.py#L4367) exits had two requested records in `full` and zero rendered rows for the final nested batch. That changes the comparison-width estimate and may put both IDs back on the [fallback detail schedule](../../agent_v29.py#L4391). It does not erase the stored attributes.
2. [Ranked refusal recovery](../../agent_v29.py#L6308) obtains its order from [rank_pool](../../agent_v29.py#L6240) and protects [remaining work](../../agent_v29.py#L5568). Its [caller](../../agent_v29.py#L15278) discards the returned display text. Seven observations came from this path. The ordinary six-product refusal at actions 45–47 repeated two detail records after a nested comparison while both choice and edit duties were active. The fully successful four-product task beginning `t-b47de9595e` also used a direct fallback at action 53. It is unsafe to infer which read can be removed from a repeated ID alone.
3. [Checkout review](../../agent_v29.py#L15243) instead uses the text from [rank_unstated](../../agent_v29.py#L6469) and its truth value. An extra truthy result can trigger another turn after review. [near_hold](../../agent_v29.py#L6434) separately derives alternatives from what has already been absorbed. Across 28 entries to `rank_unstated` on the paid baskets, none had a net increase in full records while returning no text. The five representation mismatches are real, but they do not prove a lost decision on this boundary.

## Controlled comparison

The [four inputs](basket-check-Codex.json) are frozen v29, a 700-byte visibility change, the previously rejected read exchange, and both together. Applying the transformations in either order gives the same bytes. Each reproduced all 14 recorded baskets without the first changed model request, store operation, observation or customer exchange. The strict replay would stop immediately at a mismatch. The same historical outcomes cannot establish a gain on a new store.

**Original 40 stores.** The visibility arm matched every original result. The unsafe equal-step exchange and its combination recovered seven constructed orders, lost three correct purchases and replaced a correct 1,200-cent purchase with a 1,380-cent purchase. All five ordinary wins and 24 guarded cases survived. One original positive prefix and four adverse stores have the same visible evidence before the direct read. The trial cannot tell whether that read will correct color, price or stock.

**26 fresh checkout stores.** The visibility arm keeps `ranked` unchanged and inserts at most two freshly absorbed records into an existing review message. No new read or checkout hold is created. Direct rechecks, ordinary shallow comparisons and missing comparisons remain in the controls. Both paired comparisons kept the same physical calls, model attempts, held state, comparison capacity, contacts, charge, order or decline and terminal reserve. These tests run up to the feedback and then force the real low-budget ending with offline model failures. They do not predict how a live model will interpret different feedback.

Ten of 26 feedback messages grew by 497–506 bytes each. Nine already named the target. For `nested` the original near-match message identified the correct product at 480 cents. Both versions already purchased the correct 1,380-cent basket. The candidate grew that message from 516 to 1,014 bytes and described two rows from a single comparison as costing one action each. A price-constrained case displayed extra evidence before declining. In the stale comparison control both arms bought a green product after seeing a black comparison record. The otherwise matching direct recheck exposed the correction and declined. Repeating cached facts does not resolve source disagreements.

Two protected messages changed. In `pending-edit` and `checkout-pending` the flags were set on entry but cleared during checkout preparation, before the late guard. The original expectations remain explicit in `protected_changes`. This rules out the proposal even though scripted terminal actions matched. New input bytes can change token charges, context truncation and the next answer. No paid inference was used to value them.

**Next evidence needed.** Check whether a line's visible grade-relevant condition was known and mapped to the right product before the first irreversible edit. Preserve unresolved owner and choice obligations across refresh. Reconsider a display change only with a demonstrated missing fact, a measured resource budget, an independent conflicting-source control and full protection of successful orders. Roll back either trial by omitting the corresponding transform. No read or display change is selected here.

## Reproduction

Run from `private/oro` with CPython 3.12 and assertions enabled. Both commands stay offline and write only temporary source files.

```bash
Y=forks/fork_2/analysis/v30-plan
N=../../local-runs/fork2-v29-2026-12-17/paid
python3 -IB "$Y/basket-history-Codex.py" "$N" | cmp - "$Y/basket-history-Codex.json"
python3 -IB "$Y/basket-check-Codex.py" | cmp - "$Y/basket-check-Codex.json"
```
