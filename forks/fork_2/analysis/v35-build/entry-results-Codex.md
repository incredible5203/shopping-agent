# Buyer permission while an edit is in progress

December 18, 2026 in Berlin · [Protocol](entry-protocol-Codex.md) · [Teapot shop](entry-Codex.py) · [Public results and call stacks](entry-Codex.json) · [Reproduction checks](entry-replay-Codex.json)

**The installed v35 corrected 14 of 32 new scripts, including thirteen during a pending cart proposal.** All eleven previously correct scripts retained the same public calls, model sequence, contacts, receipts and observed internal trace. Seven scripts still failed. Six of those included a payment without authorization. These failures block submission.

## What reached the shop

The fresh shop offered two ceramic teapots. It charged 1,531 cents for the requested item or 1,617 for the alternative, plus a separate 73-cent shipping fee. The scripts supplied local model responses and called the public `agent_main`. The shopper's questions, delivery checks, timing, purchase decisions, declines and repair attempts ran through the loaded agent. The shop checked the item, quantity, fee, payable total and actual checkout receipt. Each script ran again with the observers removed. All public records matched.

| Outcome | Frozen v34 | Installed v35 |
|---|---:|---:|
| Required choice, clean | 11/28 | 24/28 |
| Optional question, clean | 0/4 | 1/4 |
| Previously correct purchases preserved | 7 | 7 |
| Forbidden writes sent to the shop | 11 | 2 |
| Forbidden charges | 20 | 6 |
| Unauthorized amount, simulated US cents | 32,338 | 9,796 |
| All shop writes | 34 | 25 |
| All purchases | 28 | 14 |
| Shop calls | 306 | 301 |
| Buyer contacts | 32 | 32 |
| Scripted model calls | 418 | 436 |

At 0.00038 simulated dollars per model call, the total rose from $0.15884 to $0.16568. The protected eleven had 145 model calls, 108 shop calls and eleven contacts on both versions. All eighteen extra model calls arose on corrected cases. The thirteen mandatory corrections added one call each. The optional refusal added five. The seven unresolved scripts retained the same actions. No paid service was used.

## Where the change took effect

In the `jade/full` script the first proposal was rejected at step 2 before options were available. At step 7, a proposed decline entered `fill_at_decline`, `fill_empty_cart` and `set_cart`. While this proposal was active, [the choice question](../../dist/agent.py#L7908) delivered the buyer's preference and dual refusal at step 8. In v34 the restriction stayed empty. Step 9 changed the cart and step 10 paid 1,604 cents. In v35 [the reply reader](../../dist/agent.py#L8718) set `stop`. [The check after the choice](../../dist/agent.py#L2320) prevented the pending edit. The shop ended at step 9 without any write. In the payment-only companion, the reader set `hold`, the chosen item entered the cart exactly once and the agent declined payment.

Seven corrected nested stops each produced four local cancellations. The first came from `set_cart`, two more from `order_proven` through `cart_basket`, and the last from `sound_end` through `run_cart`. The optional stop at step 2 also rejected two model-proposed edits through `carry_out`. The eight scripts therefore had 34 locally blocked proposals. None increased the existing failed-edit counter, sent another buyer question or reached the store as an edit. Each terminated within the 24-step budget. Repeated local work remains an efficiency concern.

The failed delivery preserved its invalid-choice path and empty cart. The explicit approval and the quoted engraving still purchased the selected teapot. A ceiling of 1,604 cents allowed payment. Reducing the ceiling to 1,603 preserved preparation and prevented payment. The original approval request and each of the six newly corrected payment-only routes also preserved exactly one requested line without a charge.

## Unresolved cases

- A comma between instructions, a different personal-payment phrase, a four-word color and the extra sentence “It is a gift.” each left the permission empty. All four paid 1,604 cents. The comma and gift cases also forbade the edit.
- The optional question did not establish the requested color as a binding selection under this scripted interpreter. The replacement proposal selected plum in all three remaining optional cases. Personal payment and unapproved payment each charged 1,690 cents without permission. The unrestricted purchase also got the wrong product. Its receipt counts as a separate selection failure. These scripts do not establish how often a live interpreter would propose that replacement.

## Reproducing the planning evidence

The [replay script](entry-replay-Codex.py) checks the v34 artifact against its immutable record, checks the installed v35 against the working source and compares the generated candidate with the installed distribution. It copies the distribution to a temporary `qasec.py` for the combined comparison. The retained store, pressure, scope and joint outputs reproduced byte for byte. Across those 206 records the installed combination matched the restricted pair, including the 116 previously clean public paths. Candle scored 40/40, carafe 33/44, skillet 86/94 and the short episodes 20/28. Some scenarios overlap. The local counts provide no live score estimate.

Run from `private/oro` with CPython 3.12 and the v35 pair installed. The check is pinned to 899,314 bytes and SHA-256 `23d3b69d3d40f4635cc930311aa3dcdbd2da040fdaea69484d8dcd3b4849700e`.

```bash
set -euo pipefail
D=forks/fork_2/analysis/v35-build
python3 -IB "$D/entry-Codex.py" | cmp - "$D/entry-Codex.json"
python3 -IB "$D/entry-replay-Codex.py" | cmp - "$D/entry-replay-Codex.json"
```
