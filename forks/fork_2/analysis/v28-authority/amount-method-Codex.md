# Where does a conditional amount lose its owner?

December 17, 2026 · [Prior threshold tests](../v28-followup/threshold-Codex.md) · [Control hashes](../v28-followup/source-Codex.json)

## Decision protocol

The working v28 is pinned at `1573798d7`. The trial input is the proposed follow-up `scr` with SHA-256 `424e7d6112e17855e20699834b5112818928a390556d3a8a21900787360e0a33`. The agent, distribution and frozen v27 remain unchanged. The trial runs on synthetic data without external purchases, messages or inference.

The likely failure is a missing association between a condition and payment. The original request may leave only the larger brief budget. On reply, `record_spending` may miss the numeric clause at the same time that `note_reply` releases the mandate. A missing process duty can prevent `reply_holds` from checking a price it already knows how to evaluate. An alternative explanation is a wrong quote. Trace the actual cart, quote, budget entries, reply attribution, approval context and final authorization on successful and failing cases before deciding.

The candidate keeps a separate numerical condition. It can only veto an attempted transaction. Test original and reply conditions apart and together. Recheck the latest payable amount inside `purchase_hold`, after stock, receipt and ordinary spending checks. Keep item screening, search and retry ranking outside the change. A shared budget entry can erase an earlier lower limit. A permanent second cap can erase a legitimate release. An unconditional listener can mistake gift text for a spending condition. Include those alternatives or their adverse cases. Compare direct checkout and automatic completion on single and multi-item baskets.

Require strict and inclusive boundaries, changed prices, fees, unit conversion, scope, cancellations, properties, quoted conditions, explicit later releases, retained lower limits, failed communication, real receipts and bounded resources. Keep successful calls identical. Reject any newly unsafe charge, lost authorization, lost useful contact, changed valid receipt or unexplained resource increase. Separate unsupported revisions and gains in controlled routes from historical outcomes. An oversize research arm cannot be packaged.

## Additional interaction protocol

The first price-only arm left twelve unauthorized charges when a second condition followed an unconditional restriction. The independent [order study](original-protocol-Codex.md) preserves unconditional restrictions. Pair its two-order operator with a separate read of the price condition. Preserve a clear numeric ceiling across a generic instruction to place the order. The latter can release a no-payment instruction without waiving a lower price ceiling. Reject any interpretation which treats later authorization as automatic release of all monetary conditions, or keeps an earlier cap after an explicit replacement. Probe fresh combination cases, including clarification, reassignment, ambiguity, superseding payment instructions and a failed delivery. Retain the first price-only result even if the second study is better.

## Observed control flow

All links in this section refer to working v28. The [first study](amount-study-Codex.json) records the equivalent calls on its reconstructed follow-up. In each matched pair the supplied customer request, question, answer, items, store and budget remain identical. Only the extracted approval duty changes.

| 1,100-cent receipt, 4,000-cent brief | Reply | Approval steps | Reply checks on the direct route | Store ending |
|---|---|---:|---|---|
| `same_missing` | Yes, if the total is under 1000 US cents. | 0 | None | Charged 1,100 |
| `same_present` | Same restrictive answer | 1 | Vetoed | Declined |
| `same_missing_ok` | Yes, if the total is under 3500 US cents. | 0 | None | Charged 1,100 |
| `same_present_ok` | Same permissive answer | 1 | Accepted at reply and payment | Charged 1,100 |

1. [Budget intake](../../agent.py#L2615) takes the brief and calls [record_spending](../../agent.py#L2710). The tested standalone checkout ceiling does not populate the ordinary ledger. [Original instruction parsing](../../agent.py#L3319) can discard a preceding unconditional prohibition on encountering a price clause.
2. [note_reply](../../agent.py#L8991) defines an approval context only when the prompt asks about the order **and** [order_approval_steps](../../agent.py#L11351) is nonempty. Both missing-duty replies clear the original hold. Neither enters a monetary limit. The recognized-duty case calls [reply_holds](../../agent.py#L11628), which already compares supported conditional language to [cart_total](../../agent.py#L11232). The excessive amount becomes a refused basket. The permitted version receives a second check in [approval_hold](../../agent.py#L11369).
3. [act](../../agent.py#L2433) checks [purchase_hold](../../agent.py#L14282) before invoking the store. [spending_hold](../../agent.py#L3016) compares the verified [payable_amount](../../agent.py#L2929) with the 4,000-cent fallback. The correctly measured 1,100 cents passes. The mandate is empty and [purchase_duty_hold](../../agent.py#L11386) has no further requirement. The wrong decision is already determined by the missing limit and missing approval evidence.
4. The [bounded experiment](amount-trial-Codex.py) reads original and delivered monetary conditions separately. It adds a veto immediately after the ordinary payable checks in `purchase_hold`. This placement avoids changing planning, item eligibility or the existing budget. A tighter existing budget still vetoes first. In the 1,000-cent example the trial retains the strict term even when the mandate is cleared. A failed delivery never overwrites it.
5. The 31 corrected direct routes in the new price study rechecked the transaction at direct dispatch, [forced checkout](../../agent.py#L14512) and [order_proven](../../agent.py#L15207). The 31 corrected automatic routes rechecked only the last two. These local retries all failed closed. Each path declined once without sending any checkout to the store. A veto at this point cannot reverse an earlier cart edit.

## Measured effects

The experimental arms retain distinct permission and price information. The second study crosses [coexisting original clauses](original-trial-Codex.py) with [price lifetime across a restart](amount-ownership-Codex.py). The forms are deliberately bounded. The two studies retain the original arithmetic controls and pair each one with two basket sizes and two endings. The counts in the table are correct outcomes. Each column has its own scenarios and should be read separately.

| Trial | Prior 124 | Mixed 64 | Price 164 | New revisions 80 |
|---|---:|---:|---:|---:|
| Proposed follow-up control | 62 | 22 | 98 | 28 |
| Original amount only | 112 | — | 122 | — |
| Reply amount only | 62 | — | 136 | — |
| Both amount readers | 112 | — | 160 | — |
| Both readers plus coexisting clauses | 124 | 54 | 160 | 40 |
| Extended amount lifetime without coexisting clauses | 112 | 38 | 160 | 64 |
| Extended amount lifetime with coexisting clauses | 124 | 64 | 160 | 72 |
| Permanently retained cap with coexisting clauses | 108 | 64 | 152 | 64 |

In the [combined study](amount-ownership-Codex.json) the extended version lost zero correct outcomes and added zero payments. It retained 80, 32, 104 and 40 correctly purchased units respectively. On the 164 price paths the same 164 contacts, 582 store steps, 246 edits and 48 simulated model attempts produced 114,632 cents in charges, down from 217,470. A price increase to 1,200 exceeded a 1,151-cent condition. A decrease to 1,000 stayed within a 1,051-cent condition. A 25-cent fee brought a 1,100-cent purchase to exactly 1,125, which violates “under 1,125” but satisfies “under 1,126”. The first study's eight injected quote checks rose from six to eight correct, including USD conversion at a strict cent boundary. Those eight probes do not establish live quote quality.

**Keep this as a diagnostic trial.** The 902,760-byte interaction variant exceeds the size limit. Its narrow recognition loses the ceiling on unfamiliar language. The unresolved 4/164 paths involve “Teal, please.” The 8/80 involve “Blue would be great.” or “Please submit the order right away.” The unchanged control already fails those cases. A permanent cap would also lose 16, zero, 12 and 16 previously correct paths respectively, including explicit replacements. The earlier [shared-ledger trial](../v28-followup/threshold-Codex.md) created four new unauthorized orders. Neither approach is safe.

The precise changes to evaluate next are a separate checkout condition at intake, attribution of each delivered change to that condition, and a final comparison with the current receipt after ordinary spending checks. [Store notes](../../agent.py#L4643), [checkout refusals](../../agent.py#L14697) and customer answers all reach the same mutable ledger. An action-level restart can leave an independent cap intact. Treat withdrawal, replacement, genuine ambiguity and unrelated product information as different events. A production proposal must demonstrate that ordinary replies cannot erase the cap and that valid explicit waivers still work. It also needs a verified size reduction, independent regression checks and measurements on actual exposures. Reverting the separate reader and final veto together leaves the ordinary spending checks intact.

## Reproduction

Run from `private/oro` with CPython 3.12. The two result files retain the exact variants, task-level differences, state snapshots and controls. The setup reuses the established local test store.

```bash
set -eu
A=forks/fork_2/analysis/v28-authority
T=$(mktemp -d)
python3 -IB "$A/../v28-followup/source-Codex.py" "$T/arms" scr > "$T/manifest.json"
python3 -IB "$A/amount-study-Codex.py" "$T/arms/scr.py" > "$T/prices.json"
python3 -IB "$A/amount-ownership-Codex.py" "$T/arms/scr.py" > "$T/ownership.json"
cmp "$T/prices.json" "$A/amount-study-Codex.json"
cmp "$T/ownership.json" "$A/amount-ownership-Codex.json"
```
