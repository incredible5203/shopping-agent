# How a shop reply can erase a buyer limit

December 18, 2026 · [Protocol](protocol-Codex.md) · [Second comparison](seller-revision-protocol-Codex.md) · [Call paths](authority-Codex.md)

## A rejected payment can change the next payment

Follow `full stock/under/0/buy/none/race` in the [original experiment](seller-Codex.json). Resolve each arm's row key in `records`. The shopper permits an order **under 1,873 US cents**. A checkout of the original teapot at 1,319 is allowed, but the store rejects it. A replacement costs 1,844 plus a 29 fee. At 1,873 strict equality fails, while inclusive equality should pass.

1. [checkout_refused](../../agent_v33.py#L14183) records the refusal and sends its text to [record_spending](../../agent_v33.py#L2589) before completing stock processing. On v33 an active checkout term can disappear on a text-only stock update. No change in amount or buyer instruction is required.
2. Recording the same reply via [take_note](../../agent_v33.py#L4469) invokes the same cleanup under a different channel. The ordinary observation can also arrive on its own. Protecting only the first invocation leaves the second destructive. A restriction also disappears on some unrelated price and availability observations.
3. [purchase_hold](../../agent_v33.py#L13829) reads the current payable total and tests the term only while it exists. In the two runs with identical replacement price, fee and item, restoring the missing predicate changes the dispatch. Comparison arithmetic is sufficient on the retained term. Recalculating the same total alone cannot repair a missing predicate.

The [fixture](seller-Codex.py) varies eight event families, strict and inclusive buyer terms and a brief term, three totals one cent apart, direct and automatic exits and two return shapes. It adds 32 continuation checks for waiver, failed waiver and neutral replies. The first fee fixture used a list where this shop expects a scalar. All sources then missed 146 allowed purchases. That run was discarded as an instrument failure. The corrected test checks the actual cart, amount and calls. Both runs of the corrected 320 rows produced the same file.

## Simpler changes failed independently

| Change | Correct / 320 | Prohibited charges | Old successes lost / 4,156 |
|---|---:|---:|---:|
| v33 or layout alone | 190 | 130 | 0 |
| Clear on every non-brief observation | 190 | 130 | 24 |
| Make a term permanent | 314 | 0 | 112 |
| Protect refusal only | 206 | 114 | 0 |
| Allow clearing only on a shopper reply | 320 | 0 | 16 |
| Selected scope D, alone or integrated | 320 | 0 | 0 |

The [first comparison](capacity-matrix-Codex.json) identifies the 16 lost successes in `extended.threshold`, `extended.prices`, `extended.revisions` and `price.fresh`. Those four families include an explicit relayed replacement of an earlier limit. A permanent condition also loses six valid waivers in the small shop. [The adverse variants](capacity-Codex.py) remain reproducible because each defeats a plausible simplification.

## Which text actually changes a condition

The [revised trials](revision-Codex.py) cross the same store events with [34 additional routes](seller-revision-Codex.py). They include mixed events, replacement, waiver, unrelated wording, quotation, negation, lower and higher budgets and delivery failures. The old teapot remains available on the standalone reduced-budget route. A fixed-price judge there would have rejected the legitimate 1,319 purchase under a new 1,500 budget. The corrected judge checks that exact alternate item and amount on both exits for every source.

| Revision | Original / 320 | Additional / 34 | Additional old successes lost |
|---|---:|---:|---:|
| Control | 190 | 16 | 0 |
| Suppress same-step clearing | 282 | 22 | 4 |
| Accept only a fully matched relay | 320 | 28 | 6 |
| Same-step exception for broad keywords | 282 | 22 | 0 |
| Allow only buyer replies | 320 | 26 | 8 |
| D alone and combined | 320 | 32 | 0 |

The broad exception reads a seller waiving shipping or replacing a listing as a possible waiver of the buyer's condition. The full-message rule loses real mixed-event withdrawals. See the [second store results](seller-revision-Codex.json), the [earlier controls](revision-matrix-Codex.json) and the [combined comparison](matrix-Codex.json).

[Selected D](sources-Codex.py) narrows only entry to the existing term cleanup. A delivered buyer reply still uses its existing checks. Other non-brief text may enter only for a sentence that names a first-person withdrawal of a payment, checkout or price restriction, or an explicit replacement of the earlier limit or condition. The existing spending evidence, independent budget updates, affordability calculations, quote, refusal and checkout code remain intact. D recovers four old checks. Neither the 320 nor 34 rows show a changed protected outcome on D.

**Remaining blocker.** The two `note literal` exits still pay when a label quotes a replacement sentence. D recognizes wording without proving its speaker. It also cannot prove that a bare relay came from the shopper. A follow-up must distinguish quoted content and require trusted origin for a release while preserving verified replacements. Keep the two failures, mixed stock and budget events and the 16 old legitimate replacements as simultaneous acceptance tests. The 320/320 result covers the original test shop only.
