# v13 recovery at checkout

The pinned controller bought a known short quantity and sometimes paid for an inferior held listing even though its own recovery planner found a better one. Two broad changes each lost working purchases in paired controls. The smaller contrasts isolate where to intervene. They do not measure race performance.

## Reproduce

From this directory, run the following command with the original workspace layout.

```sh
python3 -I -B probe.py | cmp - results.json
```

[Probe](probe.py) · [Counts, representative actions and trace digest](results.json)

The probe checks the SHA-256 of `local-runs/fork3-v13-2026-12-16/checkout/agent.py` from the workspace root, `2a7e0061b98e589f43812a4d013662f0c3dc6bceb3f1a04c624ee6f84d660ddc`. It reuses the [v4 public basket and router](../../v4-build/guard_fixtures_v4.py) and [v3 proxy stub](../../v3-build/guard_fixtures_v3.py) used by the earlier public checks. Both helper hashes are checked before import. Each case seeds an already-read request, full listings and a held cart, then drives the named real controller method. The store records its own cart, every attempted edit, charge and backordered quantity. Simulated model calls return `{}`. There are ten steps left, no shopper messages, no extra duties, fixed unit prices in US cents and no charges beyond the listed prices. The order accepts backorders, which the shopper explicitly forbids. All products in each synthetic catalog are known. The oracle enumerates qualifying rows independently of the agent and accepts ties.

Each arm runs twice on fresh state, once without diagnostics and once with a read of both plans. The probe checks identical store actions, edits, mock model counts, charges and remaining steps. It checks all 188 case and route combinations in three arms each. The 24 held-route combinations reuse eight fixtures. These are deterministic checkout tests with intentionally chosen boundaries. They provide no estimate of production frequency or of the performance of an autonomous search or a live model. No candidate file is generated. The two contrasts for each panel are local to the test process.

## Quantity and scope

| Panel | v13 | Treat every integer as units | Compare only for an explicitly unit-counted field |
|---|---:|---:|---:|
| Replacement under a total cap | 80/96 | 80/96 | 96/96 |
| Held cart through `act` | 6/8 | 6/8 | 6/8 |
| Same held cases through `run_calls` | 6/8 | 6/8 | 6/8 |
| Same held cases through `finish` | 6/8 | 6/8 | 6/8 |

The replacement panel crosses two or three requested units, two stock contracts, two caps, strict and inclusive equivalents, forward and reverse listing order, and three counts for the lowest-priced alternative. Its stock is zero, one or equal to the request. The held price of 11 exceeds the cap. The alternatives cost 8 and 9 per unit. For two units and a cap of 18, a stock count of one unit at 8 led to a charge of 16 with one backorder. The 18-cent alternative could have filled the entire request.

The general category path at pinned lines 1314–1337 calls `buyable` (6213–6219), which admits a positive count. The category-free branch checks quantity at 1309. `basket_plan` checks assignment and spending (12010–12034). The final `buy_faults` checks held quantities against requested quantities (9877–9895). These checks can all pass with too few physical units.

Both test predicates wrap only this controller instance's `buyable`. The broad version rejects any integer below the requested quantity. It recovered 16 cases and lost 16, including eight unnecessary declines and eight more expensive purchases. In the paired contract, one carton supplies three individually priced units. The scoped contrast applies the extra check only under the literal explicit unit-count declaration used in the fixture. The carton arm retains native behavior. This is a controlled comparison, with no claim of general unit recognition.

In the held panel the scoped planner proposes the valid alternate, yet every tested route still orders the already-held short listing in both listing orders. A change to candidate ranking alone cannot fix that dispatch. Require compatible stock units and evidence for the exact listing, variant and total quantity both when forming a proposal and at the final dispatch. Include repeated allocations, post-edit stock changes, reservation semantics and explicit backorder permission in further tests. An unclear count leaves availability unresolved.

## Ordering objective and interrupted edits

| Panel | v13 | Always invoke recovery first | Invoke early only for strict improvement |
|---|---:|---:|---:|
| Cheapest, largest capacity or smallest capacity | 54/60 | 60/60 | 60/60 |
| Tied capacity, first or second write refused | 8/8 | 4/8 | 8/8 |

The objective panel crosses three objectives, two listing orders, caps of 10 and 11, and better, tied, worse, sold or wrong-color alternatives. When the held 11-cent listing fits the cap, all six strictly better eligible alternatives are missed. Changing only the cap to 10 recovers all six. At lines 13093–13110, `finish` can dispatch the held listing before the review and recovery at 13120–13133. A separate read of `_v16_rescue_plan` already identifies the better option in all six misses.

The blanket contrast invokes the existing `_v16_rescue` before `finish` and falls through if unfinished. At equal capacity, its price tie-break can remove a qualifying line. With the second edit refused, all four such trials attempted an empty checkout, which the store rejected, then declined despite a valid choice. The first-write refusal leaves the original cart intact. This is a regression of the hypothetical change. Native v13 buys correctly in all eight.

The narrower contrast invokes early recovery only when the held amount fits and the proposal strictly improves the named objective under the same known unit. All 54 previously correct objective traces and eight interruption traces remain unchanged. The six improvements add two store edits each and no mock model requests. This comparison covers a single goal, one unit and known price or same-unit capacity. Broader use needs a complete eligible proposal, comparable payable cost, the ability to finish all edits and duties, refreshed approval when due, and a safe response to failed writes. Keep an eligible tie in place.

## Strict improvement with a failed write

A follow-up review challenged the tied interruption control. The separate [crossed test](interrupt.py) repeats the six real improvements in both write-failure positions. [All 12 traces](interrupt.json) use the same fixed-price store. A refused write has a definite no-effect response with the actual cart. Only that one write is refused. The preview and plain executions agreed.

- V13 kept the inferior 11-cent selection in all 12. It never tried the switch. These were already failures of the stated objective.
- The strict-improvement sensitivity kept the same inferior selection on all six rejected first writes. On all six rejected second writes it had already removed the held item, attempted an empty checkout, received a refusal and then declined. Six steps remained. A rejected edit supplies no evidence that the preferred product sold out.

Thus the strict comparison resolves ties yet still cannot authorize a safe edit sequence by itself. A future design needs confirmed cart state, an authorized route to finish or restore, enough reserve for that route, and a distinct rule for uncertain effects. Avoid editing a valid basket solely for optimization if those conditions fail. A definite refusal and an ambiguous delivery need different handling. From this directory use the following additional check.

```sh
python3 -IB interrupt.py | cmp - interrupt.json
```
