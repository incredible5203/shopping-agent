# How an unsupported sentence removes a payment restriction

December 17, 2026 · [Protocol](original-protocol-Codex.md) · [Trial code](original-trial-Codex.py) · [Recorded interventions](original-study-Codex.json) · [Interactions](original-interaction-Codex.json)

**The original reader can return the same empty string for a valid purchase and a failed parse.** That distinction disappears before the cart is written. The final check ran in all 12 affected paths. A missing duty and a valid basket then allowed payment. The bounded reader trial corrected all 12 while preserving the original cart and every successful action observed in this study. Its 188-byte increase exceeds the 12 bytes available on the virtual follow-up. No package is proposed here.

## State and control flow

The links refer to working v28. The [manifest](../v28-followup/source-Codex.json) pins the separate `scr` source used by the experiments. Its line numbers below refer to that reconstructed file.

| Point | State read or written | What the probes establish |
|---|---|---|
| [Request initialization](../../agent.py#L3290) | After parsing items and limits, `read_request` assigns `self.mandate = self.request_scope()` once. | The fixture keeps the same one or two correct item names and quantities, an empty process list and the same 4,000-cent budget. |
| [Original instruction reader](../../agent.py#L3319) | The loop carries local `scope`, `revised` and, on `scr`, `no_edit`. An unsupported sentence exits at `scr` line 3263. Invalid product syntax can return even earlier. | The exit can skip a later veto or discard an already identified restriction. Direct orders and unsupported language both produce `''`. |
| [Cart action](../../agent.py#L2433) | An unconditional `stop` protects writes. A `hold` still permits the customer’s requested cart. | Replacing a payment hold with a stop would remove requested items. A checkout check cannot undo a write already sent. |
| [Customer answer](../../agent.py#L8991) | `note_reply` can release or renew the mandate. | No answer is required to reproduce the 12 failures. The new dialogue controls include a failed delivery, an approval and a second refusal. |
| [Automatic ending](../../agent.py#L14456) and [payment check](../../agent.py#L14282) | A purchase from either route enters `act` and `purchase_hold`. Stock, financial, item and review checks precede [the mandate and process fallback](../../agent.py#L14335). | In the failed paths `spending_hold` and `purchase_duty_hold` both returned `''`. With `hold`, the call returned `Payment withheld` before the duty fallback and the episode ended by declining. |

### Which input first caused the divergence?

- **Preference plus veto.** The cart command matched. “Pick any color, but don't check out” combines product discretion and a restriction. The earlier reader rejected the entire sentence. The trial recognizes only a bounded preference immediately before a complete negative command.
- **Correction plus cart instruction.** “Actually, do not pay” triggered the first exit. Adding the corrective preface alone exposed a second exit at “Just prepare my cart”. A separate cart-only rule is necessary. Neither fragment by itself fixed the four paths in this group.
- **Closed inscription before a veto.** “The printed title is 'Pay now'” caused an exit before the independent “Do not pay”. The proposed neutral clause requires a complete quoted title, label or caption with a restricted character set. Its text never grants permission. The reversed control “Do not pay. This is the title I want printed.” still allows purchase.

[The intervention runner](original-study-Codex.py) records parser returns and checks the exact store actions against the uninstrumented execution. It then changes just the resulting mandate before the cart operation. On all 12 paths forcing `hold` in the original produced the trial's actions, receipts and step counts. Clearing that field in the trial reproduced the original unauthorized checkout. On a two-item automatic completion the actions were `p-c00002=1`, `p-h00001=1`, then `checkout 2001`. Only the last action became `end_without_buying`. A blocked direct attempt can produce several local checks during completion. There was no additional remote action.

## Isolated and combined results

Each group uses the same scenarios and expected outcomes for all arms. The prior 352, 40, 212 and 20 cases use the existing independent request and follow-up evaluators. The fresh 136 cover 34 requests, two basket sizes and two routes. The six additional prefilled paths start after stocking the cart.

| Trial on `scr` | Bytes added | Correct / 352 | Fresh / 136 | Prefilled / 6 |
|---|---:|---:|---:|---:|
| Unchanged | 0 | 306 | 68 | 4 |
| Prefixed negatives | 62 | 310 | 96 | 4 |
| Cart-only preparation | 30 | 306 | 72 | 4 |
| Both negative rules | 92 | 314 | 104 | 4 |
| Neutral inscription | 96 | 310 | 76 | 4 |
| Three rules | 188 | 318 | 124 | 6 |
| Ignore unsupported sentences | −1 | 266 | 80 | 4 |

The combined three rules retained 36/40, 196/212 and 14/20 on the other prior groups. The original 352 retained 480 writes, 68 contacts, 900 store actions and 24 unsuccessful local inference attempts. Charges fell from 297,696 to 279,090 simulated cents. The 136 fresh paths had eight prohibited edit paths before the trial and none afterward. They retained 20 contacts, reduced writes from 204 to 192 and reduced steps from 360 to 348. Every change in these six families was a gain. Skipping every unknown sentence lost 44 prior successes in the 352, eight in the 212 and four in the fresh 136, including a veto quoted inside a longer title.

A separate scripted `agent_main` loop on 33 single-item cases improved from 16 to 30 correct endings, with 231 → 225 simulated model calls and 132 → 128 store actions. It preserved every prior win. The three remaining requests include an unsupported descriptive preface, punctuation inside an inscription, and a mismatched product. The controlled loops use local model responses. They cannot establish a paid score.

## Why spending and action authority must be evaluated separately

A second [factorial study](original-interaction-Codex.py) crosses the [amount reader](amount-trial-Codex.py) with independent recognition of the complete “Do not check out if the total exceeds … US cents” clause. The `numerical` fragment keeps an earlier hold or stop. The `coexist` fragment permits the same monetary clause to precede a later ban. Both leave the spending comparison to the separate amount reader. Neither modifies the three-rule trial above.

| Action parser and amount reader | Prior / 124 | New / 64 | New cart writes | New simulated charges in cents |
|---|---:|---:|---:|---:|
| Unchanged | 62 | 22 | 96 | 99,232 |
| Keep earlier ban | 74 | 46 | 84 | 62,020 |
| Initial amount trial alone | 112 | 22 | 96 | 99,232 |
| Keep earlier ban and read amounts | 124 | 46 | 84 | 62,020 |
| Keep either order of the clauses | 74 | 54 | 78 | 49,616 |
| Either order with the initial amount trial | 124 | 54 | 78 | 49,616 |

In the original 124, twelve cases combine a cap with cart-only preparation, a payment veto or cancellation. The quote is below the cap. A perfectly valid amount cannot grant authority. The additional 64 paths expose eight more order-sensitive failures when the veto comes after the ceiling. The 127-byte symmetric fragment handles both orders. The combined amount trial reaches 902,451 bytes. Prior valid calls, receipts, steps, charges and model attempts matched.

Ten paths still paid without permission in the initial combined amount trial. A later unqualified order can release a payment hold while an independent ceiling remains active. A renewed order can also introduce a new ceiling. At 1,700 cents the single is legitimate and the paired order exceeds the limit. The earlier action parser cannot decide which terms remain in force. Any broader proposal must prove ownership and lifetime of the numerical term through a real revision. Revert the neutral-clause treatment independently if it changes a previously valid restart.

## Remaining boundaries

The three-rule trial leaves 30 unauthorized payments in the original 352. The separate 212 still contain a conditional amount, an edit exception, mismatched product evidence and a color reply mistaken for permission. The 20 extra paths retain six unauthorized payments involving either a real multi-unit order or disagreement between the request and extracted quantity. The existing one-unit product grammar rejects these before processing the negative clause. Make agreement on product identity and quantity an independent decision before expanding recognition. Inferring a new authority from a mismatched item risks suppressing a legitimate purchase. Keep the current negative controls and rollback boundaries.

## Reproduction

Run in `private/oro` with CPython 3.12. All stores are local. Neither runner requires saved private conversations or credentials. In the first report, `keys` gives the order of `actual` indices into `traces`. In the second, each result key encodes the zero-based case number, basket flag and route.

```bash
set -eu
A=forks/fork_2/analysis/v28-authority
T=$(mktemp -d)
for name in original-study original-interaction; do
  python3 -IB "$A/$name-Codex.py" > "$T/$name.json"
  cmp "$T/$name.json" "$A/$name-Codex.json"
done
```
