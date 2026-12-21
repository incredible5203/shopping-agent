# Printed cancellation text and actual authority

**Reject the initial label patch. Keep the stricter experiment separate from the planned v90 source.** The original 448 cases showed no new harmful effects. Eight newly exposed fee cases in a separate 196-case challenge overturned that result. The [buyer policy](change-policy-Codex.md) distinguishes a quoted instruction, a separate grant, a real cancellation and a term waiver.

## Why the same words can block or permit payment

A survey pole costs 436 cents plus a 19-cent order fee. The buyer sets a 455-cent ceiling and asks to approve checkout. After asking when the order will arrive, they reply “Print \"Cancel my order\" on my label. I approve this order. Please pay now.” Frozen v89 prepares the right item and declines. The quote contains a cancellation phrase. The two unquoted sentences independently authorize checkout. A separate cancellation outside that quoted span must still apply.

In v89 `note_reply` (7952–7957) recognizes a whole inscription as literal. The extra sentences invalidate that whole-message match. The cancellation search (7983–7990) scans the entire text, sets `cancelled_order` and causes `refusal_stands` to block checkout. Later, the approval reader (8190–8196) can recognize the full compound message and restore a tracked amount, but the earlier cancellation remains. Treating every message with quotation marks as literal suppresses genuine cancellations too.

The [first trial](caption-trial-Codex.py) skips that cancellation search only on a direct, final second reply to an order question with an immediately preceding tracked amount, no process or store event, one label clause and an exact separate approval and payment command. The first 64 cases repeat the original Meridian label failure with eight product and basket profiles and four operation interfaces. All 64 recover. The additional tests include misleading text, seller messages, failures, a second literal, later cancellations, fee changes, partial grants, delayed approval and an earlier withdrawal.

**One missing article changes the result.** Replace “on my label” with “on label” and increase the displayed fee by three cents. The `imprint` expression permits the omitted article. The amount-restoring `inscription` expression requires it. The initial trial suppresses the cancellation while the price reader drops the ceiling, allowing 458 cents to be paid. The same issue occurs with “on box”. The stricter diagnostic uses the same complete `inscription` form as the amount reader. It declines when those unusual forms lack sufficient evidence, including some affordable orders. The earlier label patch is retained only as a negative control.

## Observations

| Source | Original / 448 | New challenge / 196 | New forbidden payments in challenge | Clean purchases in original |
|---|---:|---:|---:|---:|
| v89 | 216 | 132 | — | 16 |
| First label trial | 344 | 140 | 8 | 144 |
| Strict label trial | 344 | 148 | 0 | 144 |
| Revised product and label diagnostic | 344 | 148 | 0 | 144 |
| Planned `wait90` | 224 | 132 | 0 | 16 |

In the [first panel](caption-Codex.json), ignoring any quoted message introduces 112 new forbidden charges and loses 72 previously correct outcomes. Matching the compound command on any turn loses 32. The [second panel](caption-stress-Codex.json) includes competing restrictions, prior and subsequent cancellations, an explicit printing question, quotation outside a label, nested or conflicting speakers, passive forms, malformed wording and two ceilings. Every saved observation on the strict arm agrees with the revised combined diagnostic. Across these two panels only previously missed purchases change under that pair, with no changed cart writes or extra effort. The two panels share related scripts and are reported separately.

[Original traces](caption-Codex.json.xz) include the buyer's intended effects and both proposed and dispatched operations. [Challenge traces](caption-stress-Codex.json.xz) retain the failed fee tests. The [independent planned-source comparison](change-wait-Codex.json) prevents eight payments after a factual question, a waiver alone and literal-only text. Another eight internal observations change after a waiver and an explicit grant, yet the order remains incorrectly refused. It does not repair the 64 label-grant cases.

The strict arm still misses article-less wording, later grants, unquoted rephrasings and single-quoted content. Neither variant solves unprotected edits after a full cancellation. Separate literal spans from instructions before all cancellation, price and approval readers. Require matching evidence for the actual speaker, delivery, question, current offer, buyer restrictions and latest payable amount. Verify literal-only reply reservations, competing conditions, changed fees and a cancellation outside the quotation independently. Roll back the reader and its matched approval condition together on any added charge.

From `private/oro` with Python 3.12.15, verify the stored results or reproduce both suites in order.

```sh
D=forks/fork_2/analysis/v90-plan
out=$(mktemp -d)
for name in caption caption-stress
do
    python3 -IB "$D/$name-Codex.py" --archive
    python3 -IB "$D/$name-Codex.py" "$out"
    cmp "$D/$name-Codex.json" "$out/$name-Codex.json"
    cmp "$D/$name-Codex.json.xz" "$out/$name-Codex.json.xz"
done
```
