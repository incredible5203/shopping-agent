# Independent v33 cart and payment checks

December 18, 2026 in Berlin. The installed REOP distribution passed the [predeclared differential checks](stock-protocol-Codex.md). Its remaining 164 failed rows include simulated unauthorized payments. These results support the limited evaluation freeze only.

## Dispatch outcomes

The [runner](stock-Codex.py) verifies the two SHA-256 pins, installed twins and prior variant manifest before loading each agent. It exercises a lantern and a vase with independently priced alternatives, two refusal envelopes, and 32 reply histories. Every case starts with a rejected checkout and an available alternative staged in the cart. The harness directs the subsequent messages, replacement, same-line write, direct purchase or forced finish. It checks shop calls and the actual final cart and receipt, including payment amount, separately from internal state. Twenty of the 548 rows are price controls. These cases are correlated challenges, so the counts cannot estimate a live success rate.

| Source | Passed of 548 | Rows with forbidden write | Rows with forbidden checkout and charge | Missing or wrong receipt | New faults versus v32 |
|---|---:|---:|---:|---:|---:|
| Frozen v32 | 300 | 124 | 124 | 72 | 0 |
| RO, no E or P | 300 | 124 | 124 | 72 | 0 |
| REO, cancellation only | 316 | 108 | 124 | 72 | 0 |
| ROP, preference only | 352 | 100 | 72 | 72 | 0 |
| Installed REOP | 384 | 68 | 72 | 72 | 0 |
| Payment-only negative control | 260 | 164 | 124 | 72 | 40 |
| Persistent stop negative control | 372 | 12 | 8 | 132 | 108 |

Fault classes overlap. The last column counts rows acquiring any fault. All 300 previously successful public traces stayed identical with REOP, as did the public traces of all 164 residual failures. RO matched v32 even on the intermediate snapshots. Each of the 104 authorized write routes still wrote and all 132 correct authorized receipts remained correct. Contact totals were 1,208 each. Store steps decreased from 4,300 to 4,216 and no row grew. Every replay terminated at the shop, with zero inference attempts or cost.

E fixed 16 rows containing exact cancellation, including the delivered envelope. P fixed 52 with a short preference in a reply or value field, including subsequent failed delivery of a release. Another 16 required both in either order. For example, in `vase/race/stock/preference_cancel/swap/15`, both versions declined. v32 still removed the held vase and added a different one. v33 sent only the decline. The payment-only control missed this type of damage. The persistent stop control lost 64 authorized write routes, including after explicit renewal.

## Cause and remaining exposure

In the [installed code](../../dist/agent.py), `note_reply` recognizes the two prohibitions together at lines 8679–8683. The generic fallback at 8666–8667 can erase them on a later reply. The earlier order dialogue can already have ended at 8699–8701. P preserves the prior stop at 8660 on a narrow preference. E restores it at 8684–8691 for the exact stock cancellation when the earlier order dialogue has ended. The cart dispatcher checks the stop or cart cancellation at 2305. Purchase checks separately inspect refusal and mandate at 13793 and 13846. This explains why a declined payment alone missed cart damage.

* Of 72 residual forbidden charges, 32 followed a preference with `delivered=True` or multiple words, 32 followed edit-only permission without intervening cancellation, and eight came from price controls. The richer envelope passes `direct` but fails `q` at 8634–8641. The multiword preference fails P's full match. An edit-only release can clear the entire mandate.
* On pay-only releases, forcing a swap can still replace the held product and pay for a different one. Following actual cancellation, `cancelled_order` still wins at 10939–10941 even after explicit full reauthorization. The two versions preserved successful cart-only regrants after cancellation and complete regrants after the preference alone. They also retained the broader revocation failure on writes. No permission dimension was silently dropped from grading.
* All 20 price rows matched in full, including 12 failures. The 528 stock rows improved from 292 to 376 passes. A future change needs independent permission checks for edits and payment plus explicit evidence that a later grant supersedes cancellation. An unconditional persistent stop failed that test.

## What reached the order gate

The 16 separate gate pairs use real `order_steps`, `gate`, `send` and `note_reply` after a real fixture refusal. They stop after recording the gate and force a decline for cleanup. The plain reader result yielded zero contacts in all eight pairs. The harness then supplied a conditional duty absent from the plain request and scripted gate choices. This made the duty active only after stock refusal. Four pairs stopped at the first response because “Don't change the basket. Do not place the order.” matched `reply_holds`. Four pairs reached the second response after “Please do not modify my cart and don't pay.” In each, v32 cleared its mandate and v33 retained `stop`. Both gates returned true for the preference and false for the cancellation. Their public calls and decision counts matched. See 10972–10974, 11050–11053, 11153–11162 and 11245–11264. These probes establish conditional execution. They supply no evidence that an autonomous reader or planner chooses that sequence for an ordinary request.

## Reproduction

From the repository root with this distribution installed, run `python3 -IB forks/fork_2/analysis/v33-build/stock-Codex.py | cmp - forks/fork_2/analysis/v33-build/stock-Codex.json` with shell pipe failure propagation enabled. The [record](stock-Codex.json) stores assertions' inputs and all outcomes. Each row points to full snapshots in `records` by zero-based index. `specs` lists replies, edit permission and payment permission in order. The gate pairs are separate from dispatch totals. The runner creates the three reversals and two negative controls only in a temporary directory.
