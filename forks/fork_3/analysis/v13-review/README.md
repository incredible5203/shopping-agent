# fork_3 v13 review for v14

December 17, 2026 · [V14 plan](../../update-plan-agent-v14-2026-12-17.md) · [V13 build](../../build-log-agent-v13.md) · [Recomputed bounds](analysis.json) · [Public baseline](controls.json)

**Prioritize lawful purchase recovery.** Start at the payment boundary. V13 sometimes loses a valid order and sometimes pays on obsolete terms for the same structural reason. Fix the evidence used by checkout and approval before finding more items to send there. Then measure a limited continuation of search. Retain the release hold.

The isolated source and distribution match SHA-256 `2a7e0061b98e589f43812a4d013662f0c3dc6bceb3f1a04c624ee6f84d660ddc`. The 44, 32 and 14 public cases from the build reproduced the full original report hashes. All matched their v13 contracts. The new tests below exercise additional behavior. Their frequencies depend on the chosen examples. They do not measure v14 or estimate effects on a competition score.

## New evidence and counterexamples

| Public comparison | Failure on the pin | Risk of a wider change | Narrowest promising direction |
|---|---|---|---|
| [Current amount and outer terms](receipts/README.md) | 16/29 eligible payments sent, 14 at the right internally determined amount. 12/69 prohibited payments sent. Three routes agreed. | Taking the inner cart alone still sends 11 prohibited orders. Rolling back to v9 sends 59. | Preserve every applicable term and the newest revision at the point of receipt. The test adapter achieved 29/29 with correct terms and 0/69 prohibited sends. |
| [Approval, stock and conditional close](stock/README.md) | 50/87 public contracts matched. A duty can be credited from an approval line alone. A genuine stock read can also fail. | Considering only message duties loses 19 correct holds in the main panel. A strict citation rule loses two proven purchases. Fixing proof alone still misfires on six approval fallbacks. | Bind actual current evidence to each duty. Let the close decision consult consent separately. The observer matched 87/87 but cost 90 additional simulated requests. |
| [Inventory quantity and objective](recovery/README.md) | V13 buys short in 16 of 96 replacement trials and two of eight held cases on each route. It misses six strict improvements. | Comparing every integer as units gains 16 and loses 16. Unconditional rescue loses four of eight interrupted swaps. | Check compatible quantities at allocation and dispatch. Preserve a lawful tie. Scoped replacement matched 96/96, yet the held path remained 6/8. A strict improvement still led to six empty checkout attempts after second-write refusals. |
| [Search continuation and exhaustion](discovery/README.md) | A later valid item stays unread under an idle script. Splitting the same sold inventory over two pages suppresses a required close. A promoted-only page can cause a false close. | Equating complete results with complete inventory adds a lost case while preserving the total. Using only seen items gives nine false closes. | Separate eligibility, coverage and scope. The best diagnostic matched 42/44, with ten additional orders, two additional correct closes and three additional correct holds. Six unchanged outcomes cost more calls. |
| [No inventory operation](discovery/no_read.json) | Eight unproved closes in 48 trials. All 20 required closes retained. | Always waiting for a stock read would lose those 20 closes. | Distinguish “only if sold out” from “if you cannot verify” and from immediate cancellation. |

An observer knows the declared test contract. The candidate must infer it from the documented operation and the returned evidence. Several panels start with a cart. Only the discovery and approval panels establish behavior from the start of their respective scripts. No single panel tests their integration. Counts across scripts and routes must remain separate.

## What the independent totals require

[Approved interface totals and transitions](../v13-build/out/interfaces.json) · [Calculation](bounds.py)

| Script | Correct / 720 | Correct orders | Wrong orders | Wrong declines | Stops | Proposed minimum correct / orders | Stop limit |
|---|---:|---:|---:|---:|---:|---:|---:|
| No action | 298 | 0 | 0 | 367 | 55 | 324 / 0 | 29 |
| Read-only search | 413 | 115 | 18 | 231 | 58 | 504 / 141 | 26 |

The v12 to v13 change is seven wrong search declines becoming stops. The combined first three edits account for that paired change. The final two edits made no additional verdict change. No action was unchanged. These observations cannot assign a particular cause to any protected outcome.

- No action needs 26 more correct results. Under zero new wrong orders or declines, at least 26 of its 55 stops must become correct. Search needs 91 more correct outcomes, 26 more correct purchases and at least 32 current stops corrected.
- Search lost 25 v9 successes, including 24 purchases. Even full restoration leaves 66 additional correct outcomes and two additional purchases to find. V9 had 31 procedure misses in this arm. Reversing its successors wholesale would put that strength at risk.
- Even if every current wrong order and stop became correct, at least `91 − 18 − 58 = 15` current wrong declines must become correct. The paired requirements are stronger. Of the 66 new wrong declines against v9, 23 were correct and must be recovered. The other 43 were wrong orders. They may become correct or stop, as a wrong order would be new against v13 and a wrong decline new against v9. At most 26 can stop. Therefore at least **23 + (43 − 26) = 40** current wrong declines must become correct. The bound rises if any other case consumes a stop.
- These are overlapping lower bounds. They are conditional on the [prior paired requirements](../../update-plan-agent-v13-2026-12-16.md#4-preservation-gates-before-any-promotion). They do not say how many individual cases should be bought or declined, or that a public example explains a particular lost purchase.

## Reproduce

From `private/oro` with Python 3.12 and the original local checkouts. The [v13 rebuild](../v13-build/README.md) describes the source inputs. The public helper also checks v12, and the receipt comparison checks v9. Run in Bash with assertions enabled.

```bash
set -eo pipefail
M=forks/fork_3/analysis/v13-review
C=../../local-runs/fork3-v13-2026-12-16/checkout/agent.py
python3 -IB "$M/bounds.py" "$C" | cmp - "$M/analysis.json"
python3 -IB "$M/recheck.py" "$C" | cmp - "$M/controls.json"
python3 -IB "$M/receipts/check.py" | cmp - "$M/receipts/results.json"
python3 -IB "$M/stock/check.py" "$C"
python3 -IB "$M/recovery/probe.py" | cmp - "$M/recovery/results.json"
python3 -IB "$M/recovery/interrupt.py" | cmp - "$M/recovery/interrupt.json"
python3 -IB "$M/discovery/no_read.py" "$C" | cmp - "$M/discovery/no_read.json"
python3 -IB "$M/discovery/probe.py" "$C" | cmp - "$M/discovery/results.json"
```

During review the original v13 parity, runtime entry and duty checks reproduced their recorded files using the [build intermediates](../v13-build/README.md#technical-and-public-comparisons). Recomputing the summary from the existing outputs matched its recorded bytes. This last comparison uses saved history and independent reports. The historical suite and the independent interface evaluation were not rerun. No external service, practice execution or paid run was used.
