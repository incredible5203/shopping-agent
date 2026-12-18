# How an accepted product choice can erase spending authority

December 18, 2026 · [Protocol](choice-protocol-Codex.md) · [Independent challenge](choice-challenge-protocol-Codex.md) · [Disposable changes](choice-Codex.py) · [Store results](choice-store-Codex.json) · [Crossed traces](choice-trace-Codex.json) · [Combined stores](choice-final-Codex.json) · [Combined traces](choice-trace-final-Codex.json)

**Retain the narrow color rule and the separate condition replacement for development. Keep release blocked.** A verified product choice can change which item enters the basket. Permission to edit or pay can remain restricted. A later buyer instruction can also change the price limit without changing the product. The incidents occur at two different transitions.

## From the shopper's words to a store action

1. [Request.read_budget](../../agent_v33.py#L2480) creates an optional `pay_term` tuple containing a US-cent amount and a strictness flag. The spending ledger, `mandate`, `cart_cancelled` and basket-specific approval are independent. In particular, `hold` blocks purchase while `stop` also blocks writes. The ledger can be stricter than the payment condition.
2. [Interview.offer_choices](../../agent_v33.py#L7904) first identifies a product owner, ranks fields, checks earlier answers and chooses which values to show. For a fresh question it snapshots the mandate and tuple. [send](../../agent_v33.py#L8599) contacts the shopper. [note_reply](../../agent_v33.py#L8622) counts the message, checks delivery and calls [record_spending](../../agent_v33.py#L2587) **before the product choice is resolved**. A bare color phrase can erase the tuple. The [mandate fallback](../../agent_v33.py#L8664) can independently clear a hold or stop.
3. On a delivered answer, [the selection code](../../agent_v33.py#L7990) resolves one value with an owner. The [restoration test](../../agent_v33.py#L8010) admits an ordinal, one word or a short personal preference. A two-word bare answer can satisfy the product test while failing the restoration test. The customer need and choice are recorded correctly. A missing stop can now expose an edit, even if a separate approval rule later denies checkout.
4. On a subsequent order reply, [the supplemental buyer reader](../../agent_v33.py#L8641) can be closed by the original brief or an earlier choice. An exact withdrawal followed by a new condition also fails the whole-string pattern. The old tuple clears and its replacement never reaches the comparator. A loose quote can produce a correct purchase despite this loss. The fee tests move the total across equality to distinguish that accident from a correct decision.
5. [Runtime.act](../../agent_v33.py#L2301) checks edit restrictions before requesting a missing choice, checks conflicts and calls [Ending.purchase_hold](../../agent_v33.py#L13788) for payment. That method refreshes stock and quote evidence, checks spending limits and [compares the total](../../agent_v33.py#L13822) against the remaining tuple before mandate and process checks. A fresh quote cannot reconstruct an erased instruction. A new denial arriving inside the offer can also postdate the first edit check. That dispatch issue needs its own protection.
6. [CartGate.approval_hold](../../agent_v33.py#L10994) and [reply_holds](../../agent_v33.py#L11245) can still refuse an order on separate grounds. Store events can independently erase the same buyer tuple. The [combined trials](choice-trace-final-Codex.json) keep the selected store protection and buyer-origin revision as distinct changes.

In the 1,651-cent bowl store, the same accepted “Misty blue, please.” cleared a 1,650-cent cap, a hold or a stop in three separate v33 runs. The first two runs paid for the correct product without authorization. The stop run also wrote it. With a 1,652-cent initial cap, the later explicit withdrawal and replacement below 1,651 should block equality. Restoring only the old cap would still pay. The combined source retained the first tuple through the choice and then installed `(1651, True)`. Inclusive equality bought the same item. The 12 [counterfactual runs](choice-trace-Codex.py) restored missing buyer state at the relevant boundaries on v33. All reproduced the final candidate's actual calls and receipts with the price, alternatives and dispatch code unchanged.

## What qualifies

- **H, 301 bytes.** Broaden the existing fresh-answer restoration only for a displayed, uniquely matched color, colour or finish. Require the exact two- or three-word label to end in a basic English hue category, allow both gray spellings and keep command exclusions. The vocabulary classifies buyer wording. It cannot select an item or infer a color missing from the store. Existing ordinal, personal, hyphenated and earlier-answer behavior remains. Drop this one eligibility extension if any protected offer, grant or ambiguous command changes.
- **R, 398 bytes.** Capture the active tuple before generic cleanup. Track the message number of each accepted conditional term and advance it through a verified fresh choice only when the sequence is uninterrupted. The initial brief corresponds to turn zero. Require a direct order-topic answer, an active prior tuple, no active mandate and the next message number. Within this path, accept the existing conditional grammar alone or after the exact withdrawal prefix. Preserve the unit, amount and strictness checks. A waiver may clear the old term. A failed, unrelated or literal turn breaks the sequence. Remove the snapshot, sequence updates and conditional branch together if a receipt, quote or clarification regresses.
- **Composition.** The two edits commute. They add 699 bytes to the inspected 898,254-byte spacing control. The isolated pair is 898,953 bytes. The [combined source](sources-Codex.py) tested here is 899,816 bytes, SHA-256 `8a508aa754cfc8553013a533afbeefd04015453cea0ab125cc768f11c9a35d25`. The original source has only four usable bytes. Initial uncompressed behavior probes were diagnostic. All retained comparisons use size-admissible copies. After any removal rerun the exact remaining combination.

## Controlled outcomes

The [runner](choice-store-Codex.py) compares independent store actions, owner, quantity, receipts and refreshed fees. A correct decline requires no dispatched checkout. Each case checks termination. Variant names `hue` and `revise` denote H and R, `selected` is H plus R. The `label` and `both` arms contain the rejected wider filter. Every [final store](choice-final-Codex.json) observation matched `selected`, including the public entry scripts.

| Panel | v33 | H | R | H + R and combined | Authorized purchases retained |
|---|---:|---:|---:|---:|---:|
| Planter, public entry | 58/62 | 62 | 58 | 62 | 30 |
| Bowl and pitcher | 36/40 | 38 | 38 | 40 | 20 |
| Previous mug | 88/98 | 88 | 94 | 94 | 44 |
| New nonbasic finishes | 90/162 | 90 | 90 | 90 | 78 |
| New basic color families | 48/144 | 120 | 48 | 144 | 48 |
| Lamp and vase | 188/196 | 188 | 192 | 192 | 76 |
| Lamp replacement boundaries | 8/12 | 8 | 12 | 12 | 8 |
| Kettle and flask | 42/44 | 42 | 44 | 44 | 22 |
| Order and literal histories | 60/96 | 60 | 84 | 84 | 52 |

H repaired 78 paths and R repaired 42. A further 24 required both. The combined run retained all 618 existing successes, including 378 valid purchases, with no changed successful public trace, added prohibited action or changed contact. The basic-color panel removed 24 prohibited edit paths and reduced its actions from 648 to 624. The four newly corrected entry refusals each took one more scripted model request, 834 to 838 in total, at a simulated extra cost of $0.0012. The 465 store actions and 62 contacts stayed constant. Repeated exit routes and fee changes share scenarios. These counts do not estimate customer frequency or a competition score.

The 128 ungraded paths cover ambiguous labels and follow-up clarifications. The 12 clarification observations preserve the original states, actions and four purchases. Eight still lacked a unique choice. The comparison checks all 12 for behavioral identity. A bare-name filter using only command exclusions initially improved the 162 new nonbasic finishes to 162/162 with R. The independent holdout exposed 36 changed ambiguous decisions, including “green light”, “all set” and “by card”. The wider version without a filter changed 70. Both were rejected. H changed zero. Keeping all earlier conditions lost 118 graded purchases. Extracting a replacement without checking turn continuity lost eight purchases on literal label text. One superficially better score can therefore hide authorization failures.

## Crossed events and entry reachability

The [bowl traces](choice-trace-final-Codex.json) improved from 10/28 to 18/28 with H and R, then 24/28 with the combined source. A refused checkout included seller text identical to a buyer withdrawal with a new 2,300-cent cap. The buyer's 1,652-cent cap survived that observation. An actual later buyer reply with the same wording allowed the 1,653-cent replacement. Failed delivery did not. This checks that exact observation. It does not authenticate every possible relay.

Four interrupted-history paths still failed. An answer declared to be printed verbatim can consume the intervening color reply, leaving a later genuine order revision unrecognized. If the **next order answer** is literal instead, an earlier lower cap can disappear on its receipt. The oracle distinguishes those two time scopes. An initial reading of “next answer” incorrectly carried it past the color question. The corrected expectation counts the subsequent order instruction as binding on both versions. The narrower comparison still leaves 72 prohibited payments and six prohibited edits in the 162 nonbasic finish trials. Additional misses include longer phrases, command-like options, a gap before a genuine instruction and an unsupported currency. None is cleared for release.

The 14 [extra public-entry probes](choice-trace-Codex.py) use scripted transports and extracted duties. With one order question, the real entry installed the revised strict or inclusive tuple at step five. The separate `reply_holds` test interpreted “I withdraw” as a hold even at valid inclusive equality and on the tested waiver. Direct inclusive consent bought for 1,651 cents. Direct strict consent declined. When both order and product duties were supplied, the scheduler could ask about an empty basket before asking the color question. Extra message capacity alone did not repair the order. The public calls and cost of these 14 probes stayed unchanged. The controlled direct exits establish a payment mechanism. They do not prove that the ordinary scheduler will expose each opportunity.

## Reproduce from private/oro

Use CPython 3.12 with assertions, the stated Git control and local fixtures. The [evidence audit](choice-audit-Codex.py) also checks the previous entry and two-item records and the exact joint source.

```bash
set -euo pipefail
N=forks/fork_2/analysis/v34-plan
K=$(mktemp -d)
python3 -IB "$N/sources-Codex.py" "$K/arms" > "$K/pins.json"
python3 -IB "$N/choice-store-Codex.py" | cmp - "$N/choice-store-Codex.json"
python3 -IB "$N/choice-trace-Codex.py" | cmp - "$N/choice-trace-Codex.json"
python3 -IB "$N/choice-store-Codex.py" "$K/arms/dcis.py" | cmp - "$N/choice-final-Codex.json"
python3 -IB "$N/choice-trace-Codex.py" "$K/arms/dcis.py" | cmp - "$N/choice-trace-final-Codex.json"
python3 -IB "$N/choice-audit-Codex.py"
```
