# fork_3 v8 residual checkout failures

December 16, 2026 · [Repair record](../../build-log-agent-v8-repair.md) · [Case traces](out/cases.json) · [Controlled comparisons](out/controls.json) · [Verified totals](out/summary.json)

**The first refusal changes what the agent can safely assume about the cart. The final
checkout still accepts the old evidence.** Every one of the 14 wrong purchases was
a retry of the same two lines in the same quantities. The first attempt was refused,
so these are single accepted orders with invalid contents. A separate scheduling
defect used the last step on a refused order in nine cases.

The working and distribution files both match commit `4de23a356`, SHA-256
`65c01170c590a3d70f2c04b8f8af3c7b9e4cb08eeee2930ab81e2cb586e937c2`.
Line references below refer to that source. This analysis changes no agent, fixture,
paid outcome, threshold or release decision.

## Where the 23 failures occur

The [driver](../v7-build/probes/refusal_fixtures_v7.py#L37-L110) builds a two-line cart,
scripts the note interpretation and returns empty JSON for other model replies. The
[store](../../../fork_2/analysis/v21-instruments/fixture_store.py#L102-L125) changes
inventory or price during the first checkout. It accepts a subsequent order without
enforcing the changed facts. We grade against actual positive quantities, live stock,
current prices, the applicable cap and whether an affordable alternative exists.

| Listing lookup | Steps entering finish | Wrong stock | Over budget | No ending | Correct purchase | Correct decline |
|---|---:|---:|---:|---:|---:|---:|
| Unavailable | 2 | 4 | 2 | 0 | 2 | 1 |
| Unavailable | 10 | 4 | 2 | 0 | 2 | 1 |
| Available | 2 | 0 | 0 | 9 | 0 | 0 |
| Available | 10 | 0 | 2 | 0 | 4 | 3 |
| **Total** | | **8** | **6** | **9** | **8** | **5** |

The 36 trials combine nine scenarios, two tool configurations and two step limits.
They measure specific failure paths. They cannot estimate live incidence.
[The v8 comparison](../v8-build/checkout.py#L558-L589) counts regressions against B.
All 36 retained their outcomes, but only 13 met the purchase or decline objective.

## 1. Stock evidence fails to block the final order

All eight failures occurred without a listing tool. The cart holds one $10 bowl
and one $11 cup. The store marks the cup unavailable. The agent retries both items.

- **Four with an identified line.** The fixture supplies the cup ID in the scripted
  interpretation, although the raw message is generic. [take_note](../../agent.py#L8578-L8588)
  puts the cup in `unavailable`. The [named trace](out/cases.json#L593) still records
  an empty fault list immediately before the retry. [line_faults](../../agent.py#L9299-L9301)
  recognizes sold items, but [act](../../agent.py#L5634-L5646) uses
  [buy_faults](../../agent.py#L9177-L9208) as its final check. That function does not
  apply the sold-item test. A known invalid line survives the fallback path.
- **Four without an identified line.** The [unnamed trace](out/cases.json#L3) has
  `note_sold=True` and an empty unavailable set. [The page check](../../agent.py#L2045-L2056)
  needs a new, negative stock observation. [The retry path](../../agent.py#L2107-L2123)
  returns no blocked lines when it lacks a usable page. Nothing requires the unresolved
  stock warning to be cleared before retrying.

With a truthful page and ten steps the four controls all succeeded, replacing the cup
twice and declining twice. [Concealing just the changed stock value](out/controls.json#L3274)
turned all four into wrong orders. A fresh timestamp does not establish that the refusal
has been resolved.

## 2. A price warning is treated as a verified price

Four over-budget purchases had no lookup tool. Two had a lookup tool and seven steps
remaining after refusal. The cup rose from $11 to $15. The final check saw $21, the
store charged $25 and the cap was $22. Both the agent and store recorded the same units.

The [trace with an alternative](out/cases.json#L4179) shows listing reads at steps 33
and 34, refusal at 35 and a second order at 36. [take_note](../../agent.py#L8622-L8644)
marks the price change. [The explanation flag](../../agent.py#L2078-L2088) treats a fresh,
interpreted nonstock change as explained. This suppresses the refusal-specific reread.
The [ordinary unread test](../../agent.py#L5497-L5500) compares the last offer with the
cart edit, which predates the refusal. [The budget check](../../agent.py#L9198-L9205)
therefore accepts the old numeric price. The earlier repair can consume a fresh quote
when supplied. This path never requests one.

**Causal check.** With only the explained-state predicate forced false, [both listings
were reread](out/controls.json#L796). The $13 cup still passed under the $40 cap.
For the $15 cup and $22 cap, one run bought the $11 alternative and the other declined.
[Without a listing tool](out/controls.json#L78), both over-budget attempts still went
through. The note alone supplies neither a new amount nor an affected ID. By contrast,
a lowered limit of $15 is explicit and updates the actual budget.

## 3. The first attempt consumes the last step

The nine missing endings cover four stock, three price, one dropped requirement and
one lower budget scenario. All follow [this sequence](out/cases.json#L4930).

| Agent step | Action | Steps remaining |
|---:|---|---:|
| 32 | Enter finish with both items in the cart | 2 |
| 33 | Open the bowl page | 1 |
| 34 | Store refuses the first order | 0 |

[finish](../../agent.py#L12104-L12135) requests a preflight reread at two steps.
[reread_offers](../../agent.py#L10169-L10188) reserves one step for the order. The
environment advances the step in [act](../../agent.py#L5666-L5670). The zero-step
return at lines 12127–12128 precedes note handling. The
[second finish](../../agent.py#L12064-L12066) immediately exits. The agent never
places an accepted order or sends a decline. The local replica may label step
exhaustion [step_limit](../../../../tests/r20_replica_world.py#L1026-L1031).

Two measurement details hid this sequence. The driver sets the allowance
[before the first finish](../v7-build/probes/refusal_fixtures_v7.py#L82-L96), despite
its description. [Page reads](../v7-build/probes/refusal_fixtures_v7.py#L76-L81) bypass
the store logger and still consume agent steps. The original grader marked four
missing endings RIGHT and five LOST based on affordability. The current reader
checks terminal actions first. The new trace reconciles router calls with the agent
dialogue and the store ledger.

[Step sweep](out/controls.json#L1926) with listing access, nine cases per allowance

| Steps before finish | Remaining after refusal | Observed outcome |
|---|---:|---|
| 2 or 3 | 0 | Nine missing endings |
| 4 through 7 | 1 through 4 | Six wrong orders and three correct endings |
| 8 | 5 | Two wrong orders, two unnecessary declines and five correct endings |
| 9, 10 or 13 | 6, 7 or 10 | Two wrong orders and seven correct endings |

Five remaining steps allow two stock reads under [the reread rule](../../agent.py#L2117-L2120).
Three then remain. [Rescue](../../agent.py#L1451-L1466) reserves four for two edits,
checkout and a possible decline. [The same replacement plan](out/controls.json#L1454)
runs with one more step. Reserving extra time alone has a cost. [Skipping only the
initial read](out/controls.json#L125) removes all nine missing endings but creates
six wrong purchases. [Sending the first attempt through run_calls](out/controls.json#L248)
instead of finish also yielded 20 wrong purchases and zero missing endings across
36 cases. The two-step [model route](../../agent.py#L11689-L11695) skips the longer
preflight. This control substitutes the first call only.

## Historical attribution and limits

The [source comparison](out/summary.json) found eight relevant functions with identical
syntax trees after removing docstrings from the public XING v2 source and the repair.
These include the note parser, refusal classifier, stock page check and reread logic.
The fork inherited those decisions. The v6 final purchase check added in `fda55bff7`
left this gap open. The [five-build comparison](out/history.json) reproduced identical
tool sequences, accepted contents, charges and outcomes for v6, v7 B, paid v8 and the repair.
It establishes the behavior at least as far back as v6.

The excluded v7 C candidate reduced wrong orders to four. It also lost three valid
purchases and retained nine missing endings. Its [S2 and S3 rejection](../../build-log-agent-v7.md#scope-c-decision)
stands. In a recorded basket the agent replaced boots while the sold shirt remained.
A changed cart alone cannot prove that the correct line changed.

### What the archived checkout events add

[Paired offline playback](out/ce_replay.json) verified the native v6 and v7 C histories
first, 104/104. The repair exactly matched 103 histories and 1,756 of 1,757 model
requests. One v7 C three-item history ended after 18 of 19 replies and remains
unscored. No fresh model calls were made.

| Recorded replies | Single-item stock cases retaining sold line | Basket stock cases retaining sold line |
|---|---:|---:|
| v6 | 0/14 | 7/9 |
| v7 C | 0/14 | 7/8 scored, one unscored |

These 14 basket histories represent eight distinct basket IDs across two sources
of replies. They are separate from the 14 controlled wrong orders above. In each
history the agent reread the affected product. All 24 reads returned `stock_ok=True`.
No refusal included the exact ID or full product name. The replica [selects the
sold line internally](../../../../tests/r20_replica_world.py#L1467-L1495) without
updating the visible stock flag, then [penalizes retaining it](../../../../tests/r20_replica_world.py#L1685-L1691).
The controlled store exposes the change. Real stores can also expose
[stock changes](../v7-build/out/stock_flips.out). The replica limits what can be
inferred about which item failed. Hidden event labels are for evaluation only.

### Separate failure sets

- [Paid KL](../v8-build/out/paid/kl.json) had 11 failed baskets. All 53 goals received
  the correct quantity within the initial cap. Eight goals were labeled
  `request_not_met` and six `needs_not_found`. No checkout refusal occurred.
  Neither this analysis nor the replay establishes a gain on KL.
- [Interface counts](../v8-repair/out/interfaces.json) show 39 of 62 wrong orders
  on flat twins and 23 on varied interfaces under scripted search. Fifteen of the
  23 occur in message formats. Twelve of 26 stops occur in the references and
  definitions group. These aggregate counts cannot establish a per-order cause.
- [A lost checkout response](../v8-build/checkout.py#L475-L481) has an unknown
  first outcome. Equal step and payload establish transport retry behavior only.
  The 14 wrong purchases here all had an explicit refusal on the first attempt.

## Priorities for a future change

1. Check known unavailable IDs at every order dispatch. Keep an unresolved stock
   refusal tied to the affected candidate lines. Replacing an unrelated item or
   obtaining a page that still contradicts the refusal should not clear it.
2. Invalidate pre-refusal price evidence on a price warning. Require a current
   payable amount, recheck the cap and approval, and preserve the valid price-rise
   control. Test the absence of a trustworthy quote separately.
3. Budget the first order, verification, any edits and a terminal action together.
   Report wrong purchases, unnecessary declines and missing endings separately.
   Preserve both the short and long paths and test each entrypoint.

## Reproduction

Run from `private/oro` with the archived local recordings available. Use a fresh
directory for each run. The event reader refuses to overwrite an existing report.

```bash
J=forks/fork_3/analysis/v8-residuals
W=$(mktemp -d)
python3 -I -B "$J/refusals.py" "$W"
python3 -I -B "$J/ce_replay.py" "$W/ce_replay.json"
python3 -I -B "$J/summarize.py"
for name in cases controls history manifest ce_replay; do
    cmp "$W/$name.json" "$J/out/$name.json"
done
```

[refusals.py](refusals.py) pins each build and fixture, grades the actual store,
and repeats the repair against B without tracing. [ce_replay.py](ce_replay.py)
checks six cell hashes and matches each model request before using its response.
[summarize.py](summarize.py) verifies the committed evidence and records the
[summary](out/summary.json). The diagnostic interventions exist only inside
the offline harness.
