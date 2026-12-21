# Stock refusals and the cost of retrying

The 48 original visits reproduce every v89 Tidelog refusal record exactly. All 16 failures occur during finalization. Each failed visit sends two more denied requests. Four also remove a unit already in the cart. No short order reaches payment.

## Where the calls come from

The [driver](../v89-build/tidelog-Codex.py#L253) stages the first attempt through run_cart or a supplied movement for held units. The diagnostic records the actual caller stack at act, reconciles dispatches against store events and observes fix_counts before it builds writes.

- In four absolute-quantity three-filter visits, [end_repaired](../../agent_v89.py#L13108) retries through fix_counts and run_count_calls, then order_proven and cart_basket.
- In four movement visits the shopper already holds one filter. Adding two fails because only two total can be supplied. [fix_counts](../../agent_v89.py#L10791) removes one and tries adding three. The second rejection leaves an empty cart. cart_holding then uses fill_empty_cart and set_cart to retry three. Matching only identical commands misses the destructive removal.
- In eight mixed visits the other line succeeds. [whole_cart](../../agent_v89.py#L13146) attempts the short notebook line via fill_short_cart and set_cart. [order_proven](../../agent_v89.py#L13666) retries via cart_basket. A guard inside fix_counts alone cannot reach this path.

## Controlled replay

The 16 problem visits each get two matched controls with one extra budgeted detail read after rejection. One confirms the shortage. The other proves the full requested stock. Clean visits satisfy Tidelog's exact writes, contents, contact, receipt, tracking and terminal checks. On replenishment this permits repeating the original failed operation once. The last column checks the exact paid receipt independently.

| In-memory intervention | Original clean /48 | Still short clean /16 | Restocked clean /16 | Restocked receipts /16 |
|---|---:|---:|---:|---:|
| v89 | 32 | 0 | 12 | 16 |
| Hold identical arguments | 44 | 12 | 0 | 4 |
| Hold item and resulting quantity indefinitely | 48 | 16 | 0 | 0 |
| Release on any matching detail | 48 | 0 | 12 | 16 |
| Require fresh sufficient integer stock | 48 | 16 | 12 | 16 |
| Also add only the verified deficit | 48 | 16 | 16 | 16 |

The last intervention reduces original edits from 100 to 64, denials from 80 to 48 and steps from 196 to 160. Unavailable local inference requests fall from 16 to zero. All six arms run offline. The four extra clean restocks preserve existing units during repair. They do not add purchases over v89.

## Scope and next decision

Test an episode-local hold after an explicit store shortage, keyed by line and resulting absolute quantity. Consult it before planning removals and again at dispatch. A different target needs independent authorization. Release only against newer, authoritative, same-line stock sufficient in the store's actual units. For one replenished movement line with confirmed holdings, add the positive difference and keep the original action reserve and schema checks.

This diagnostic uses Tidelog's declared movement semantics and exact refusal format. The controlled reads are injected. It establishes no general stock parser, automatic refresh policy or readiness to ship. Test stale observations, variant identity, revised requests, partial writes, mixed batches, ambiguous units and reserve boundaries separately before integration.

## Reproduction

Run from private/oro with isolated Python 3.12.15. The compressed archive contains all 480 records and caller traces. The JSON summary includes per-shape results. Verification checks the pinned source and driver, original visits and recalculated aggregates.

```sh
d=forks/fork_2/analysis/v90-plan
v=forks/fork_2/agent_v89.py
out=$(mktemp -d)
python3 -IB "$d/denial-Codex.py" "$d" "$v" verify
python3 -IB "$d/denial-Codex.py" "$out" "$v" run
cmp "$out/denial-Codex.json.xz" "$d/denial-Codex.json.xz"
```
