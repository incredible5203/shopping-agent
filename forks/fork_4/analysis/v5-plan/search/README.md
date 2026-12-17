# Cheaper searches under incomplete catalog data · December 17, 2026

**Defer the search changes.** [The experiment](probe.py) reconstructs v4 from `be67e48d5`, SHA-256 `07aa4c4b005ab595a77140bf87c67111281daaf9b40e18fe1d8a16cf13f1c67f`. Disposable modules test the same first proposed operation. [Results](results.json) include hashes, gains, losses and two follow-up shop responses. No production source changed.

## Earliest wrong decision and scope

With two populated shelf fields in three rows, [category inference](../../../agent.py#L2838) rejects that column at the 80% threshold. It can select the short title. [The price-capped query](../../../agent.py#L5163) then uses the title as a shelf value even though the cap and search role are correct. Conversely, another store can accept literal titles as shelf labels while a matching field name carries a seller's taxonomy. Neither a larger step budget nor a different cap resolves that ambiguity.

The original 80 controls come from the [prior investigation](../../v4-plan/search/probe.py). The additional 80 are 20 controlled histories under four argument names. They include incompatible modes on one shared tool, a different tool, missing fields, another seller, mismatched records, old versions, conflicting pages, extra filters, one observed row, no steps and a non-price objective. The expected operation comes from each synthetic store contract. The two repeated sets are development evidence. No population frequency follows from four spellings of a case.

| Trial | Bytes | Prior passes / 80 | Prior gains / losses | Added passes / 80 | Added gains / losses |
| --- | ---: | ---: | ---: | ---: | ---: |
| v4 | 899,994 | 44 | 0 / 0 | 68 | 0 / 0 |
| Schema override | 900,210 | 72 | 36 / 8 | 20 | 12 / 60 |
| Observed tool, argument and active SKU | 900,533 | 44 | 0 / 0 | 44 | 12 / 36 |
| Strict observation checks | 901,058 | 44 | 0 / 0 | 72 | 8 / 4 |

The first local history trial requires that the exact tool previously returned the active SKU under the same shelf value, with that value present on the returned row. It still accepts old versions, other modes and contradictory results. The strict trial additionally requires the current version, the complete browse argument set, at least two distinct unchanged records, matching fields throughout the result and no conflicting current observation for that line. It preserves all earlier successes but loses one previously correct decision per spelling in the additional set. Each edit also exceeds the byte limit before any space recovery.

## Why a corrected request can still fail

Two simulated stores expose identical uncapped readings. Both return the two known products. With a cap of 9, only the matching query also returns a new product priced at 5. Their capped search contracts differ. The earlier browse cannot distinguish them.

- In `aligned`, the strict trial finds the new row through `mugs`. [The ownership path](../../../agent.py#L3171) still uses the title field. It records the new row in `claim_rows` but excludes it from ownership and the [cheaper comparison pool](../../../agent.py#L2990).
- In `literal_under_cap`, v4 finds a valid cheaper candidate under `Mug` and includes it in the pool. Reusing the earlier `mugs` value misses that candidate.
- In both stores a second [first-lines pass](../../../agent.py#L5247) emits no new query. The original title remains in `walked`. [Coverage](../../../agent.py#L5132) remains unproved in these short responses. No inference, shopper message, cart edit or checkout occurs. The traces demonstrate possible loss of discovery before ranking. They do not measure purchase performance.

Keep the query change outside the v5 combination. Any subsequent trial should bind observed evidence to the exact capped mode, line, filter and page chain. Require an alternative lookup to preserve known useful reads, leave a terminal reserve and carry each new eligible row through ownership, price comparison and selection. Reject any lost valid row, false coverage or additional unbudgeted call. Rollback removes the local label substitution in one step.

## Reproduction

Run from `private/oro` with CPython 3.12 and Git history available.

~~~sh
V=forks/fork_4/analysis/v5-plan/search
python3 -IB "$V/probe.py" | cmp - "$V/results.json"
~~~
