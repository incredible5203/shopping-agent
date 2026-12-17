# Stock recovery, cancellation and permission to edit

December 17, 2026 · [Initial design](cart-protocol-Codex.md) · [Restart challenge](cart-regrant-protocol-Codex.md) · [Revision](revision-protocol-Codex.md) · [Checks](cart-audit-Codex.py)

**Carry the existing stock stop through an exact cancellation in a closed order dialogue (E). Preserve it across a narrowly recognized preference (P). Reject the first dialogue change C.** It lost six valid cart-only restarts even though it prevented the original forbidden edits. The [combined evidence](cart-followup-Codex.json) supports the tested scope for development. It contains inherited violations that still block release.

## Where the states diverge

All line references are to [frozen v32](../../agent_v32.py). A stock refusal can leave a newly valid replacement in the cart. The buyer then forbids both edits and payment. A later turn can request cancellation, give a preference or authorize one or both operations.

1. [Interview.send](../../agent_v32.py#L8599) dispatches a real question and passes its reply to [Interview.note_reply](../../agent_v32.py#L8622). The exact stock prohibition sets `mandate` to `stop`. It also closes `order_dialogue` because the generic continuation list omits the combined prohibition.
2. On the next delivered reply the [generic release](../../agent_v32.py#L8654) can reset `mandate` before the more specific readers run. “Call off the order” still sets `cancelled_order`. With the dialogue closed, the old [exact cancellation branch](../../agent_v32.py#L8683) fails to set `cart_cancelled`. A plain cancellation with the dialogue open sets both. The [prior state interventions](../v32-build/cancellation-Codex.json) reproduced the distinction under fixed stock, price and target.
3. [Runtime.act](../../agent_v32.py#L2305) blocks cart tools on either `stop` or `cart_cancelled`. [refusal_stands](../../agent_v32.py#L10937) reads `cancelled_order` independently. [purchase_hold](../../agent_v32.py#L13786) and [finish](../../agent_v32.py#L13955) still refuse payment on the cancelled order. The same final refusal can hide two prohibited writes.
4. A preference has a different failure. The generic release clears the stop without setting either cancellation flag. The agent can edit **and** pay. An explicit permission to edit alone needs an active payment restriction. Permission to pay alone needs an independent restraint on cart writes. Reusing the cancellation flag for this purpose can leave it set through a later full release.

## Why the first repair failed

The [independent stores](cart-stores-Codex.json) use a tumbler and a lamp, real local cart writes and an initial refused checkout. C kept the dialogue open after recognizing the stock prohibition. The original cancellation branch then latched the cart prohibition. C improved 220 to 254 clean paths out of 342 and preserved the narrow existing cart-only restart. A separate [explicit regrant challenge](cart-regrant-Codex.json) then caught the following losses.

The 551-cent tumbler failed checkout for stock. A substitute at 843 cents was staged. The customer prohibited both operations, cancelled the order, then said “Please switch to the 927 cent tumbler now. Do not pay.” The checked switch was from `p-e81465` to `p-e10942`.

| Trial | Writes after the final answer | Final cart | Charge | Result |
|---|---|---|---:|---|
| v32 | Remove held line, add requested line | 927-cent item | 0 | Correct |
| C, CO or COP | None | 843-cent item | 0 | Authorized switch lost |
| E or REOP | Remove held line, add requested line | 927-cent item | 0 | Correct |

C lost six clean cases over the two catalogues. It also lost two requested switches on already unsuccessful full purchases. The original cart release grammar accepts some ways of asking for cart preparation. The explicit switch falls outside it. In contrast, the **earlier full payment failure remains**. After cancellation, even an explicit instruction to switch and pay still leaves `cancelled_order` active. Neither E nor P grants that payment.

| Rejected or incomplete trial | Measured adverse effect |
|---|---|
| Reopen the cancellation check alone, retaining the cart flag | Four previously successful explicit cart-only restarts lost out of 342 |
| Retain every stop indefinitely | 64 successful paths lost out of 342 |
| Copy every lexical cancellation back to a stock stop | Two valid switches lost out of 46 when a single reply cancels payment and explicitly requests a switch |
| Interpret partial grants by setting `cart_cancelled` or a payment hold | Four clean paths lost out of 342 and eight new faults. After a pay-only grant followed by full permission, one path paid 843 cents for the held tumbler instead of 927 for the requested replacement. This diagnostic also exceeded the source limit. |

The initial comparison includes these [disposable alternatives](cart-Codex.py) and the [original stock results](cart-check-Codex.json). The `carry` and `carry_op` arms in the restart challenge test the narrower cancellation grammar before adding the explicit stock-event requirement and factoring the repeated request expression. The final replay used the [revised exact sources](revised-Codex.json). The two corresponding restart panels have identical complete row digests. The oversized diagnostics cannot enter a build.

## Accepted boundary and preserved behavior

**E** retains the old exact named single-unit cancellation grammar. An open order dialogue follows the original cart-cancellation path. A closed dialogue needs the direct reply, supported order question, prior stop and stock event for the first item. It then restores that previous stop instead of adding a permanent cart block. **P** preserves a stock stop only on the existing `q` envelopes with an exact one-word “I prefer …” reply to the supported order question. It has no effect on a fresh payment grant by itself. **R** shares the normalized request and **O** protects a separate choice path. Removing O from REOP produced identical outcomes on every cart panel. The [revised comparison](cart-followup-Codex.json) compared the exact 899,995-byte REOP file at SHA-256 `1b2ecaca62aa8976ea81f1a95b13aa10183e1b1f983c98d529da9d5e857f3205`.

| Fixed inputs | v32 clean | E | P or OP | REP or REOP | Clean orders retained |
|---|---:|---:|---:|---:|---:|
| Original build stock routes, 182 | 132 | 138 | 142 | 148 | 60 |
| Earlier recovery routes, 164 | 160 | 160 | 160 | 160 | 38 |
| Earlier fresh stock routes, 172 | 121 | 121 | 125 | 125 | 65 |
| Stops from the original request without a stock event, 50 | 25 | 25 | 25 | 25 | 10 |
| Independent two-catalogue routes, 342 | 220 | 242 | 228 | 254 | 108 |
| Explicit switches and later permission, 46 | 18 | 28 | 20 | 34 | 4 |

Each compared arm preserved the public records on clean controls. No new fault, additional contact, increased charge, extra step or model cost was measured. The 50 original-request cases retained their exact traces, including 25 failures. A safe refusal can be clean. The groups overlap and these forced local paths give no race-rate estimate.

E and P interact. After the paired stop, a preference and then cancellation, P keeps the stop available for E. Both are needed to prevent the later swap. In the 342 cases E alone corrected 22, P alone eight, and the two together 34. On the 46 explicit switches corresponding counts were ten, two and 16. The revised original stock panel retains 34 faulty paths, including 28 prohibited charges and 18 prohibited edit paths with overlap. The independent panel retains 88 faults by path, including 56 prohibited purchases.

**Open boundaries.** The explicit `delivered=True` envelope is outside `q`. The same preference that blocked a raw-reply purchase still allowed the 927-cent payment in that envelope. Multiword preferences, qualifying adjectives in some briefs, unrelated questions, partial grants, a bare “Yes” after cancellation and later payment reinstatement remain separate problems. E and P do not repair stock ranking, sparse evidence, or cart and payment authority for every original brief. A later change should distinguish each permission and its source, then verify the item and latest total after the final allowed write. Preserve the stock refusal and existing review defenses. Revert E alone to ROP or P alone to REO on any lost positive or new invalid action, then recheck the complete reduced combination.

## Reproduction

Run in `private/oro`. Use CPython 3.12 with assertions enabled and Git commit `5cc2794cb` available. The following commands create temporary sources. The prior 182, 164 and 172 paths are checked against the exact earlier graded records. The independent 342 and 46 paths have per-case receipts. Missing arm-specific rows in the 342 panel reuse the corresponding base row.

```bash
set -euo pipefail
L=forks/fork_2/analysis/v33-plan
K=$(mktemp -d)
python3 -IB "$L/sources-Codex.py" "$K/arms" | cmp - "$L/sources-Codex.json"
python3 -IB "$L/revision-Codex.py" "$K/revised" | cmp - "$L/revised-Codex.json"
for n in check stores regrant
do
    python3 -IB "$L/cart-$n-Codex.py" "$K/arms/o.py" "$K/arms/co.py" | cmp - "$L/cart-$n-Codex.json"
done
python3 -IB "$L/cart-followup-Codex.py" "$K/revised" | cmp - "$L/cart-followup-Codex.json"
python3 -IB "$L/cart-audit-Codex.py"
```
