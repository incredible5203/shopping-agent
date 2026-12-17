# Conditional payment and authorization on integrated v28

December 17, 2026 · [Protocol](price-protocol-Codex.md) · [Trial code](price-Codex.py) · [Runner](price-check-Codex.py) · [Per-case evidence](price-check-Codex.json)

**Use the two changes together in the next integration trial.** An original prohibition, a price ceiling and a later affirmative answer can all be valid simultaneously. The data used to decide whether to pay has two separate points of loss. Changing the final comparison would address neither. The integrated control is `aabed4ce0`, SHA-256 `47e93caf68b77011cdc2f0a736e63f5ebb07dca6e68defc6faa9520a70796b08`. The disposable combined arm adds 619 bytes, reaching 894,220. No new method or parameter is required.

## Evidence along the actual call path

1. [`read_request`](../../agent.py#L3156) and [`request_scope`](../../agent.py#L3185) supply action authority. [`read_budget`](../../agent.py#L2480) separately initializes `pay_term`. A term is a pair of the ceiling in cents and a strict-boundary flag. The original amount reader requires every residual clause to be monetary. Even a recognized absolute restriction makes that test fail. In `generic_buy` the initial hold survives but the 1,050-cent ceiling is absent. The ordinary budget is 4,000. In `new_ceiling` a repeated order after a restart also makes the condition disappear. The same flaw is invisible on a 1,100-cent receipt below the 1,650-cent cap and visible on the 2,001-cent basket.
2. [`send`](../../agent.py#L8586) passes the question, delivery metadata and response to [`note_reply`](../../agent.py#L8609). A delivered answer calls [`record_spending`](../../agent.py#L2584) before interpreting the new mandate. An unqualified payment command currently clears a price condition. In `prior_consent` a strict 1,001-cent term recorded on the first reply becomes absent on the second. Restoring the intake alone cannot repair this route. Store notes through [`take_note`](../../agent.py#L4466) and [checkout refusals](../../agent.py#L14123) also reach the same ledger. A global change at the ledger would change all three channels.
3. [`act`](../../agent.py#L2301) checks [`purchase_hold`](../../agent.py#L13728) before store dispatch. The ordinary [spending check](../../agent.py#L2888) runs before the condition is checked against the [current payable amount](../../agent.py#L2805). [`finish`](../../agent.py#L13897) and [`order_proven`](../../agent.py#L14551) can attempt the same guarded action again. In the one-product direct `generic_buy` trace, the combined arm vetoes three internal attempts before declining. Both versions make exactly three store calls including the cart write and one question. The changed final call prevents a 1,100-cent payment. The matched `generic_enough` control retains the 2,400-cent cap and completes the identical 1,100-cent purchase. Suppressing every attempt to order after a hold would lose this valid receipt.

The reporting harness asserts the same quote, mandate, ledger, ordinary budget and approval step count at corresponding states for every instrumented price, revision and fresh path. It checks actual charges against the store receipt, ends within 24 steps, and checks delivery, writes, contact count, model attempts and costs. Tests use controlled questions and simulated calls. They do not measure free-form question selection, the paid score or latency.

## Two precise changes and their interaction

- Filter only complete recognized action clauses and repeated orders for the same products from the monetary list in `read_budget`. The one-unit grammar, price syntax, currency checks and minimum of all recognized conditions stay intact. Every unrecognized clause still invalidates the extraction. This change cannot release a cart or payment hold.
- Within the delivered-reply branch of `note_reply`, save the previous price term immediately before updating spending. Restore it only for a complete unqualified payment instruction in answer to a neutral request for final or further instructions. A price waiver question must remain distinguishable from a general question. New numeric replies still run through the normal parser afterward. Removing this local block and the intake filter together returns the original behavior. Either can be removed separately for diagnosis.

| Family | Paths | Original correct | Intake only | Reply only | Both | Gains requiring both |
|---|---:|---:|---:|---:|---:|---:|
| Threshold | 124 | 124 | 124 | 124 | 124 | 0 |
| Authority and threshold | 64 | 54 | 58 | 54 | 64 | 6 |
| Prices | 164 | 160 | 160 | 160 | 160 | 0 |
| Revisions | 80 | 40 | 46 | 44 | 76 | 26 |
| Fresh controls | 132 | 78 | 82 | 86 | 112 | 22 |

The fresh group crosses 33 scripts with both basket sizes and both endings. The 564 paths include variants of common scenarios. Of the 80 prevented unsafe checkouts, 54 require both changes. No previously correct external result changed. Correctly purchased units, messages, steps, edits and simulated model attempts stayed equal in each family. Eight injected quote checks also matched, including strict equality, conversion, missing amounts and ambiguous units. Internal state did change on 20 revision and 46 fresh paths that retained the same external actions. Their identifiers remain in `state_changed`. This is a reason to require longer dialogue checks before promotion.

## Rejection evidence and limits

- A permanent ceiling loses 80 previous successes across the five families. Legitimate replacements and waivers fail.
- Ignoring all unrecognized clauses loses 24. Inscription text and corrections can be mistaken for active price rules.
- Retaining the cap from the answer alone loses 16 fresh approvals. The same answer to an explicit question about waiving the cap has a different meaning.
- Treating arbitrary short preferences as neutral improves the two older monetary suites to 164/164 and 80/80. It loses four fresh cases on an unconditional waiver. This alternative is excluded.

Four price and four revision paths still lose a cap after an unfamiliar property answer. Twenty fresh paths expose other limits, including a nonfinancial store note, two unrecognized preferences, an unfamiliar replacement price and a different question. An ordinary reply can still clear a valid condition. The trial does not solve general attribution, combined price changes in a later reply, unsupported product quantities or quotation syntax. Never infer that a changed mandate by itself waives the ceiling. Test the narrow two-site change with other authority and retry changes before adopting it.

## Reproduction

Run from `private/oro`. The default input is reconstructed from Git and compared to its original distribution. Reuse the earlier threshold, amount and interaction scenarios with their original expectations. The result indexes traces through `arms` and lists the changes requiring both interventions under `attribution`.

```bash
D=forks/fork_2/analysis/v28-residual
W=$(mktemp -d)
python3 -IB "$D/price-check-Codex.py" > "$W/price.json"
cmp "$W/price.json" "$D/price-check-Codex.json"
```
