# Cart experiments for fork_4 v3

Use **E** and **P** independently, after making byte room. Defer automatic completion from audit leads. The [measurements](result.json) compare disposable copies of [frozen v2](../../../agent_v2.py) at `fc36a24b24f9cbe93813d190122f36a9a3e80284`, also the working and built bytes at `cc4a3ee954905811e87d14404420f0d7c6b6f53d`. SHA-256 starts with `8f0692c564`. [The parent comparison](../matrix.py) pins all three files and the v0 reference. Only v2 and its derivatives ran here.

## Two independent repairs

| Change in [trial.py](trial.py) | First wrong operation and downstream risk | Measured effect and rollback |
| --- | --- | --- |
| E, `transform`, +18 bytes | [Receipt reconciliation](../../../agent_v2.py#L10416) subtracts a float from an absent [cart total](../../../agent_v2.py#L9968) before updating the cart timestamp. Both writes and views reach this branch. Other consumers include basket identity, approval, budget, total disclosure and retry. | Use zero solely for this comparison when the parsed line map is empty. All 10 recorded empty reads across four episodes returned normally. The empty basket still fails checkout, its exposed total remains absent and an inconsistent positive bill marks it unclear. Revert this one expression for any changed nonempty receipt, stale approval or unsolicited disclosure. Hold the build if the exception returns. |
| P, `protect_dedicated`, +127 bytes | After a cart edit, [first_lines](../../../agent_v2.py#L5207) and [list_below](../../../agent_v2.py#L5123) can both reach [probe_shelf](../../../agent_v2.py#L4857). [cap_keys](../../../agent_v2.py#L4936) misreads the quantity field as a price ceiling. An unexplained ID parameter then receives a shelf label. A named category parameter could also reach a direct price search, bypassing discovery. | Exclude dedicated cart, ask, buy and refuse tools from cap detection. Preserve an explicit search role on a shared endpoint. Both observed K6 edits and both KE6 edits disappeared at the first request boundary. Revert only P for any lost legitimate price search, new side effect or changed valid ending. Keep the affected capability under review. |

**Resource and control checks.** E alone measured 899,906 bytes, P alone 900,015 and EP 900,033. Only use P with proven size reduction. The first [factoring step](../room.py) plus EP measured 899,529 with identical expanded syntax and cart results. Recheck the actual integrated artifact, originality and total size separately. All four experimental arms retained the 62 prior basket records byte-for-byte after canonical JSON serialization. In 17 new receipt cases E removed eight exceptions and preserved the other nine. Only the free item and the item exactly at budget checked out. A changed order required new approval. The one-step finish declined, a zero-step finish transmitted nothing further, and malformed, stale, partial, over-limit, short-stock and mismatched totals did not authorize payment. No provider calls, spend or customer messages occurred in these receipt tests.

**Counterexamples.** Returning zero globally changed seven exposed totals versus E. It generated a zero-total message in a direct helper test, although the full order gate prevented it. Skipping empty comparisons left a nonzero empty bill clear. Across 13 search cases, restricting caps to the primary search lost two secondary routes. The first role filter (`protect_probes`) lost a valid shared browse mode. P preserved all three, both tight-room and non-cheapest skips, and the original primary request. A blocked cart probe also gave a legitimate secondary search the first opportunity. Unassigned tools remain ambiguous, and a misleading role assignment can still direct a probe to a mutator. This is a bounded role guard. Cap interpretation also feeds coverage and ignored-cap explanations. Recheck these when changing schemas or role inference.

## The incomplete six-item order

The [recorded evidence](recorded.py) finds four erroneous v2 shelf probes and eight in v0. The associated model turns omitted these edits. In K6 beginning `t-a38af7fbd2`, the first held sweater's price, 3,719, became the requested quantity at actions 71 and 77. KE6 sent 982 twice. The replica rejected all four. V0 made the same two 3,719 mistakes and still completed the K6 order.

At K6 action 110 the recorded records and receipts reconstruct five lines worth 6,142 under an aggregate budget of 20,346. The last bad edit leaves the reconstructed cart unclear. Clearing that flag alone still gives [fill_short_cart](../../../agent_v2.py#L11316) no [stated fit](../../../agent_v2.py#L10844) for item six. V0's winning SKU appeared at 90 and was inspected at 110. All three 107-cent audit leads have a closure attribute. The parsed requirement uses fastening. The [evidence check](../../../agent_v2.py#L15513) returns `other` for all three. Renaming only that requirement admits all three and attempts a different ID from v0. In a separate conflicting-fields test the same rename makes an explicitly contradicted item pass. Preserve the refusal guard and seek corroboration before changing matching or ranking.

## Reproduce

From `private/oro`, run the first command for synthetic controls. The others require the existing private recordings. Append a candidate path to either Python command to require EP-equivalent cart behavior on that build.

~~~sh
D=forks/fork_4/analysis/v3-plan/cart
python3 -IB "$D/check_cart.py" --fixtures
P=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$D/check_cart.py" "$P" | cmp - "$D/result.json"
~~~

The baseline and each arm's tested fields and differences are recorded separately. Each recorded empty read uses its own exact merchant response. Each shelf probe starts from a separate listing and receipt snapshot, then stops at the first proposed action. No model responses are reused. The terminal reconstruction omits unrecorded internal state and shopper reasoning. It isolates a sufficient failure mechanism. Neither a score gain nor the full effect on later model requests, time or spending is established. These are development tests. Reserve new independent controls for the integrated hash.
