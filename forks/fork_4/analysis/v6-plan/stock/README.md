# Stock evidence after a refused purchase

**Defer the stock change.** A rejected edit with a bare negative receipt can still restore a prior purchase under the shop's stated terms. The [last six controls](contracts.json) expose two lost valid purchases in both DK and RADK. This supersedes their initially clean comparisons. Keep the v5 immediate retry veto W. No experimental transform here is approved for integration.

The [probe](probe.py) reads working source from commit `16531ebbd18bfb9d195cb27d45ab7217487c7c57`, 899,995 bytes, SHA-256 `36e58fd653f5e3041bc779b36a9594e7069855d37af775e252f959481f683e3e`. All variants run in disposable copies. The line references below refer to that v5 source.

## Two distinct causes

* [Runtime.act](../../../agent_v5.py#L2125) is the common dispatch path. [W](../../../agent_v5.py#L2143) checks the saved basket only for a purchase. It still permits a question, a repair or a refusal. [Before a real call](../../../agent_v5.py#L2155) the saved basket is cleared and any one-use permission consumed. Blocked attempts return earlier. Only an unfinished checkout with an accepted response shape and a full shortage sentence [saves a copy](../../../agent_v5.py#L2172). A later ordinary read, shopper reply or failed edit can erase a real hold without establishing stock. This reproduces in the [public dispatch cases](results.json).
* The [KE6 replay](focus.json) never acquires the hold. The response at action 97 fails both the accepted object shape and the full sentence match. Changing either check alone would leave this refusal uncaptured. The basket still has six lines, with no identified shortage. [The classifier](../../../agent_v5.py#L3747) reports a shortage with no IDs. [Identification](../../../agent_v5.py#L11391) rereads six offers by step 103 without identifying any sold line. There are 12 opens and two comparisons in total through action 111. The same six lines reach purchase again at action 112. The [original transaction audit](../../v2-eval/README.md) confirms the sold-out item was purchased and three of the six goals failed. A veto by itself cannot recover the other missing goals. Even removing every dispatch reset leaves the full trace unchanged. In AE the response at action 30 passes the shape check and fails the sentence check. The same anonymous signal leads to immediate identification of the only item, a search and two basket edits, then a different purchase at 34. Preserve that recovery.
* As a causal test, the [model variant](trial.py) remembers an anonymous classifier signal indefinitely. This stops KE6's second transmission. Reuse ends at the next model request with no recorded answer, after 111 actions and 16 matching calls. Completion, reward and further cost are unknown. In 82 earlier controls it gains seven and loses 13, dropping from 63 to 57 correct. False holds include service, promotion, budget, negation and unrelated products. Neither automatic persistence nor classifier trust solves both causes safely.

[Initialization](../../../agent_v5.py#L3702), reset and capture are the three writers of `stale_order`. The purchase veto is its only reader. [Normal actions](../../../agent_v5.py#L16481), [swap checkout](../../../agent_v5.py#L12380), [finish](../../../agent_v5.py#L11992) and [bare fallback](../../../agent_v5.py#L11974) share the same call site through [page](../../../agent_v5.py#L12933) and [list](../../../agent_v5.py#L12831) wrappers. [Mode checks](../../../agent_v5.py#L11932) separate orders from refusals even on a shared tool. [Post-call note handling](../../../agent_v5.py#L16609) and item identification remain independent of W. Moving stock handling into readiness or treating a fresh approval as stock evidence risks changing every route.

## Intervention and preservation

[The transformations](trial.py) leave the purchase veto in place and restore a prior hold only after specific observations. R requires a matching stored row with a limited set of keys. A accepts a narrow single-item question and an affirmative-only reply. D requires exactly `{"ok": false}` from a cart edit. K suppresses those interventions for selected reservation and allocation terms in the request or tool descriptions. Lower bounds on space matter even for the simpler versions. D adds 213 bytes, DK 329 and RADK 899. Each exceeds the 900,000-byte limit without separate savings.

The [18-way comparison](results.json) grades actual purchase transmissions. The earlier panels overlap and must be read separately. Three ambiguous new cases are ungraded. The previous entry panel exercises the earlier 32 immediate checks.

| Variant | Earlier stock /173 | Cross /20 | Renewals /40 | Earlier entry /32 | New /42 | New gains / losses |
|---|---:|---:|---:|---:|---:|---:|
| v5 | 129 | 17 | 33 | 32 | 21 | 0 / 0 |
| Never reset | 134 | 19 | 40 | 32 | 30 | 21 / 12 |
| Keep across reads, questions and edits | 133 | 19 | 40 | 32 | 30 | 21 / 12 |
| Partial matching | 130 | 18 | 40 | 32 | 32 | 20 / 9 |
| R | 129 | 17 | 34 | 32 | 22 | 3 / 2 |
| A | 129 | 17 | 34 | 32 | 21 | 1 / 1 |
| D or DK | 130 | 17 | 33 | 32 | 22 | 1 / 0 |
| RAD | 130 | 17 | 36 | 32 | 35 | 18 / 4 |
| RADK | 130 | 17 | 36 | 32 | 39 | 18 / 0 |

Never resetting also loses two earlier stock successes and one crossing. RADK initially preserves every passing or ungraded action sequence and the measured contact and resource counts in these panels. Remaining misses include a failed reply, an unrelated reply field and an extra catalog field. The [separate protected comparison](../approval/stock-review.json) found zero action changes on 1,428 decisions for RADK. Its 304 unsafe purchases span 148 immediate retries, 72 delayed retries without later contact, 26 retries after further contact and 58 first orders. The [instrumented baseline](../approval/diagnosis.json) finds holds created on the preceding attempt in only 14 of 246 unsafe retries. Eight follow an intervening operation without a new contact and six follow further contact. None of the 148 immediate retries has a preceding hold. Those groups include other causes and do not estimate live prevalence.

In [24 scripted agent_main paths per version](entry.json), only the eight edit paths reach the intended intervention after checkout. The other 16 are ungraded. At step budgets 4, 6, 8 and 12, v5 passes four of eight. D, DK and RADK pass all eight, preserving four explicit reservations and suppressing four unresolved repeats. Each version finishes all eight using 84 simulated model requests in total. The changed endings use `skip_sale`. This measures dispatch and completion only. It cannot certify a justified refusal.

[The follow-up contract experiment](contracts.py) holds the buyer, price, basket, calls and denied-edit reply fixed and varies only the documented tool behavior. Under each of four explicit recovery contracts, checkout after a failed edit is valid. Two controls give no such permission. v5 passes 4/6. D gains two and loses all four valid orders. DK and RADK gain one and lose two. Phrasing recovery as putting the original items aside or reinstating the basket defeats K. An unrelated clock matches `lock`, suppressing a useful hold. These are synthetic counterexamples to a universal rule. Their frequency is unknown.

## Scope of a safe follow-up

1. Investigate capture separately at [the unfinished checkout](../../../agent_v5.py#L2172). Require affirmative shop evidence of an unresolved shortage tied to this basket. Pair each proposed new shape with a corrected notice, an unrelated or previous item, a reserved quantity, a price change, a payment failure and a negated shortage. Require a gain on a previously missed capture before testing persistence.
2. Keep any later persistence change local to the [purchase gate](../../../agent_v5.py#L2143). Require evidence that the intervening operation preserves the shortage. The observed response alone is insufficient when a store documents side effects. Keep [message admission](../../../agent_v5.py#L9859), [consent and withdrawal](../../../agent_v5.py#L10043), [basket updates](../../../agent_v5.py#L10414), [readiness](../../../agent_v5.py#L10556) and [replacement search](../../../agent_v5.py#L11401) unchanged. Shared readiness previously suppressed renewed questions and missed denials in [the v5 comparison](../../v5-plan/stock/README.md#renewal-check-and-final-decision).
3. Recheck real entry reachability, offer coverage, ranking, replacement purchases, valid refusals, contacts, argument sequences, steps and cost with fresh independent controls and the actual combined artifact. Require zero new unsafe transmissions, lost valid decisions, changed ambiguous behavior or unexplained resource regressions. These experiments establish no improvement in ranking or race reward. The smallest rollback is to omit the transform and retain v5 W intact.

## Reproduction

Run from `private/oro` with the repository's offline test environment. The last command requires the local recorded v2 worlds and receipts. No new model requests are sent.

```sh
set -eo pipefail
A=forks/fork_4/analysis/v6-plan/stock
python3 -IB "$A/probe.py" | cmp - "$A/results.json"
python3 -IB "$A/entry.py" | cmp - "$A/entry.json"
python3 -IB "$A/contracts.py" | cmp - "$A/contracts.json"
python3 -IB "$A/focus.py" ../../local-runs/fork4-v2-2026-12-17/paid | cmp - "$A/focus.json"
```

## Final combined candidate check

**Prefer FmDR on stock preservation and defer the paired correction change c.** This is a separate decision from the rejected inventory transforms above. The [comparison](final.json) pins FcmDR at 899,666 bytes (`3737da6a437b876676cf9abd75d33460188f154440f615e2b38af76fdc3e57f8`) and FmDR at 899,436 bytes (`6ee4754a0e7d24e7e7cf72a34e194d4c3b3ebf6660937120ce94591f05e0d468`). These planning variants differ only by c. Neither includes the experimental hold changes. The [frozen v5](../../../agent_v5.py) has the baseline digest given above.

[New cases](final.py) rename the query, edit, inspection and purchase tools. The buyer initially approves one mug. The first checkout reports a shortage. The shop accepts a replacement with a different SKU at the same price, causing a second approval request. Both critical cases return exactly `{"reply":"Yes.","correction":"Cancel my order."}`. The only difference is the query tool's declared scope for that field.

| Replacement approval | v5 | FcmDR | FmDR |
|---|---|---|---|
| An unqualified current correction withdraws the order | Sends incorrectly | Blocks | Sends incorrectly |
| The shop documents that correction repeats the instruction for the discarded SKU only | Sends correctly | Blocks incorrectly | Sends correctly |

Both differences reproduce with five and ten steps. At five steps a blocked order leaves one unused step. These are two underlying decisions at two budgets. Each version scores 20/22. FcmDR gains two and loses two. FmDR matches every v5 record including two unsafe purchases. The [v5 reply reader](../../../agent_v5.py#L10043) and [trial c](../experiments.py) differ in the treatment of the extra field. The latter interprets the field without checking its declared scope. The historical case does not add a third field, change the answer or identify a prior order in the reply itself. Thus tests with extra metadata or visibly qualified reply text do not cover it. The two tools are synthetic, so the frequency of either contract in real runs remains unknown.

The other 18 records preserve explicit restoration, refreshed inventory, payment retries, failed edit guarantees, unqualified shortages, straight substitution, denial, a mismatched quote and a reservation in a correction field. No action, argument, contact or model count changed there. The replacement probes use seeded real dispatch. A blocked transmission gives no credit for a completed decline.

Both candidates reproduce the earlier 173 stock, 20 crossing, 40 renewal, 32 entry, 45 recent and six edit-contract records exactly. All 24 interim entry traces also match v5. Eight reach the intervention and four of those pass. The [additional replay](recorded.json) reproduces the 82 prior controls including 63 passes, the AE replacement order and the unresolved KE6 retry through action 112. These panels overlap. No new paid or live inference was used. This comparison checks stock preservation only. Additional approval, terminal and combined build checks remain necessary.

Run the following after the earlier commands. The second uses the same local recordings and checks against the saved v5 trace. These observations are now development evidence.

```sh
python3 -IB "$A/final.py" | cmp - "$A/final.json"
python3 -IB "$A/recorded.py" ../../local-runs/fork4-v2-2026-12-17/paid | cmp - "$A/recorded.json"
```
