# Why fork_3 v3 still loses complete orders

**Codex · 15 December 2026 · Independent analysis of the XING v2 fork**

**The most promising change is to protect a good basket when one line is challenged.** In the four-item run that ended in a decline, v3 had already assembled the exact basket that passed in v0 and v2. It removed a disputed line, opened another historically accepted option and still declined. Three other lines were in the cart at the end. The existing build report's description of an empty cart would lead development toward the wrong repair.

The broader weakness is how the agent chooses what to ask and what to believe. Ten long orders filled every slot. Only one passed as a whole. Five missed by just one goal. Improving the response rate of planning calls alone cannot address those errors.

## What improved and what did not

The target is the **895,013-byte** [working source](../../forks/fork_3/agent.py) at `9b48e488a`, SHA-256 `58bf45d20fe4239af129956cb902f4f2ea54ed7846aea414fae63ce99bea037d`. It was evaluated and left unfrozen. There is no v3 race result in the reviewed records. Line references below refer to those bytes.

I recounted the [saved evaluations](../../forks/fork_3/eval/) using the requested number of goals even when no order was placed. A–D repeat 30 single tasks under four store and shopper conditions. K2 through K5 join qualifying tasks into baskets of the indicated size. Each cell has one shopper seed. The XING row comes from the [recorded comparison](../../forks/fork_3/build-log-agent-v3.md). Its spending policy differs.

| Version | Single passes / 120 | K2–3 goals / 53 | Whole K2–3 / 22 | K4–5 goals / 49 | Whole K4–5 / 11 |
|---|---:|---:|---:|---:|---:|
| XING v2 | 95 | 41 | 12 | 37 | 3 |
| v0 | 97 | 41 | 12 | 33 | 1 |
| v1 | 94 | 39 | 10 | 28 | 1 |
| v2 | 94 | 39 | 13 | 32 | 4 |
| **v3** | **92** | **44** | **14** | **30** | **1** |

- **v0 to v3.** Short baskets gained three correct goals and two whole orders. Long baskets lost three goals. The combined count stayed at **74/102 goals**, while whole orders rose from 13 to 15 out of 33. Against v2, whole orders fell from 17 to 15. These observations give no stable version ranking.
- **Single tasks.** Six v3 orders and three v0 orders were unjudged. On pairs that both runs could grade, v3 won five and lost six. The apparent five-pass deficit overstates the evidence of a regression.
- **Call reliability.** [v1](../../forks/fork_3/build-log-agent-v1.md) allowed the heavy planner to use money previously reserved for later work. [v2](../../forks/fork_3/build-log-agent-v2.md) restored the reserve and used low effort for light planning. v3 applied low effort to the light **decline review**. All 13 light plans and 13 light decline reviews returned text. One heavy planning call failed in transit and recovered through the light planner. **No v3 basket invoked the decline review.** The decisive K4 call was a cart check, a different operation. The v3 change did not run on this failure path. The [42 passing offline checks](../../forks/fork_3/analysis/v3-build/out/guard_fixtures_v3.out) establish the configured behavior within their fixtures.

## 1. The loss of a complete basket is reproducible

The [K4 trace folder](../../../../local-runs/kevin-2026-12-15/f3v3/K4-f3v3-s0/) contains the run beginning `t-b47de9595e`. I replayed the saved model replies through `Cairn.run`, checking all 93 store tool names and arguments and all 25 model choices and call types. The clock uses recorded inference durations. This reproduces the decisions without a fresh model sample.

| Point in the trace | Evidence | Consequence |
|---|---|---|
| Store steps 56 and 74 | Four lines at the same quantities as the correct v0 and v2 orders | The search had already found a complete solution by the replica's criteria. |
| Step 82 and model call 22 | The shoe's `material` was `pu` and `material_filter` was `pu leather`. The light cart check treated the filter as conclusive evidence against “not leather”. | The agent let a secondary field overturn a line accepted in 18/18 recorded single orders. This is a conflict between evidence sources, with no universal rule about PU implied. |
| Step 86 | The removal response listed three remaining lines, subtotal 5,087. | The agent removed the contested item before securing a replacement. |
| Step 92 | It opened a brown, in-stock candidate at 982 against the item's 1,300 ceiling. Both material fields said `knits`. The recorded label was correct in 75/75 observations. | This independent alternative avoided the disputed material entirely. |
| Step 93 | The terminal action was `pass_request`. At the end 35 of 128 steps remained. | The basket lost all four goals. |

**Two mechanisms interacted.** Lines 4981–5005 retain the highest observed cost for a call type and model class. With $0.045410 spent, the remaining $0.003446 was below the earlier $0.004146 loop peak. Both loop options failed the check. The replay produced `spend_out=True`. Remaining store steps could still support local recovery. They did not guarantee affordable inference or sufficient wall time.

At [lines 8734–8769](../../forks/fork_3/agent.py#L8734-L8769), `states_needs` requires the words of the requested value to occur in an observed value. It looks for the words “not” and “leather” even when a listing positively states a different material. The matching color and explicit knit material therefore did not pass. `fill_short_cart` returned false, and neither the later review nor the stricter rescue supplied a complete set. The finish declined at lines 11577–11599.

**Controlled intervention.** With only the simple exclusion check changed in memory, the same prefix through step 92 and the same 25 model replies led to selection of the knit option. A simulated successful cart update and four rereads led to checkout at step 98. A simulated refused update also led to checkout. The latter exposes a second defect. These are simulated continuations. Neither is a measured pass.

**Effect on the comparison.** This single basket accounts for a four-goal swing against v0. Excluding it as a sensitivity check leaves v3 at 30/45 and v0 at 29/45. Even perfect recovery of this one basket would leave only 2/11 long baskets complete. It is an important failure mechanism and insufficient as the entire improvement plan.

**Measurement correction.** [The replica](../../forks/fork_1/replica_basket.py#L113-L119) returns `items_covered=0` and `parts=[]` for every no-order outcome. That field measures ordered lines. The [reader](../../forks/fork_3/analysis/v3-build/judge34_read_v3.py) uses `len(parts) or 1` and prints 13/21 for K4. The six requests contain **24** goals. The build log's K4 count of 13/24 is correct. Its empty-cart failure classification is contradicted by step 86. Keep the low long-basket result and the failed heavy call in the decision record.

## 2. A usable plan often spends the questions on the wrong evidence

I grouped goals using the presence of a `hidden_needs` entry in the [replica task data](../qualifying-replica/data/tasks.json.gz). These are **goal pass counts**. A correct order can occur without eliciting the hidden need. An unmarked goal can still be difficult.

| K4–5 | Marked goals / 12 | Other goals / 37 |
|---|---:|---:|
| v0 | 0 | 33 |
| v1 | 4 | 24 |
| v2 | 2 | 30 |
| v3 | 2 | 28 |

In v3 the 49 slots comprise 30 correct, eight `needs_not_found`, seven `request_not_met` and four in the declined basket. The eight hidden-need misses are four underlying tasks repeated twice. Six received a routed question. In six of eight, a historically accepted listing had already appeared in a detail or comparison response. The other two had one in search results. All 11 single-task `needs_not_found` orders also had a historical match in detail responses. This shows opportunity in the returned records. It does not show the agent recognized the right listing or knew what the shopper had withheld.

**Same goals in a different context.** Cell C uses the same store and shopper variants as K4–5. The six marked tasks occur once each in C and twice each across K4–5. Four passed as singles. All four failed in both long placements. One of the other two, the shirt, went from a miss to two passes. The dining set failed throughout. This comparison accounts for the task mix while leaving different message pressure and fresh model samples in play.

**Where the question disappears.** The dining-set task `t-20fcb00ff0` failed with `needs_not_found` in all eight v3 placements and all 32 placements across v0–v3. In the four v3 single plans, the decisive table-base field ranked fourth, fifth, sixth and sixth. None of the actual messages asked about it. In K2–K5 the proposed field list omitted it entirely. These are two different problems. A selector can rescue a low-ranked field only when the planner supplies it. The selection rule at lines 14761–14770 favors items by discoveries, prior spending and plan order, then takes the next available label. It does not directly compare how different answers would change the best basket.

**Control for simulator behavior.** Of 33 K4–5 replies, seven requested slower questioning. All seven questions asked one field but contained “or” in the product name. [The simulator](../../tests/r20_replica_world.py#L440-L442) counts every such conjunction. Treating all seven as a real conversation failure would bias the next change. Only two replies supplied concrete preferences, both on shirt style. Preserve this successful route and compare on shoppers with different reply rules.

## 3. The final review misses both unsuitable purchases and harmful substitutions

All ten placed K4–5 orders had a positive final cart-check response. Nine still failed. A check can only assess known requirements, so hidden misses alone do not indict the reviewer. Two stronger examples isolate decisions it can influence.

- **A cheaper item displaces better evidence.** In K4 beginning `t-9bcd8e8a37` the store returned both options at steps 19–20. The agent added the 3,199 line at step 44, removed it at 49 and added the 900 line at 50. Only this goal failed. The cheaper listing mixed several sizes with a separate small-size field and omitted sleeve length. The other explicitly stated long sleeves. The 900 line had 36 recorded failures and the 3,199 line had 61 passes. The exact grading field is unresolved. A cheaper challenger should preserve evidence on each required dimension before displacing the current choice.
- **A correct decline remains elusive.** The glasses request `t-fc0b16b797` received `request_not_met` in every single cell of all four versions, 16 repetitions. All four v3 final checks said OK. In cell A the agent translated a one-sided `-600` value into support for a signed range. All 13 observed declines for this task were correct. Require evidence for the requested range, units and combination of options. An incomplete catalog still cannot prove no fit.

The structured request also loses scope. All 11 initial K4–5 briefs returned a null global budget, while the constructed requests carried separate item ceilings. `Item` has no budget or pick field (5017–5027). The fallback and price guard read a scalar budget (1282–1287, 5563–5575, 8756–8760). The original text remains available to models. This is a gap in deterministic checks, with no count of attributable over-budget orders.

## 4. Correctness defects to fix before expanding automatic recovery

Both tests use the unmodified v3 finish with ten steps left and a scripted store.

| Controlled contrast | Observed behavior | Required change |
|---|---|---|
| A missing line is accepted versus explicitly refused with the old one-line cart returned | Both branches recorded the requested second line locally and called `order`. Lines 8767–8769 only reject a missing response. | Reconcile the actual SKU and quantity after every write. Invalidate the affected cost and approval when state changes. |
| The shopper approves versus explicitly refuses, with the refusal recognized by the procedure model | Both branches ordered. On refusal the approval was still due. `gate` returns false at 8144–8146, but `finish` discards that return at 11553–11557. | Make refusal and unresolved mandatory permission stop every checkout path, including the forced finish. |

These probes establish reachable behavior in prepared states. They do not measure race incidence. They also show why broadening the exclusion matcher by itself is unsafe.

## Next experiments and decision criteria

1. **Protect checkout first.** Require confirmed writes and approval, then test one disputed line at a time. Compare an incumbent, a challenger and an independent alternative before removal. Include a cheaper option with missing evidence, actual forbidden material, absent fields and changed stock. A repair must preserve valid approvals and correct declines.
2. **Allocate questions by expected change in the final basket.** Log fields observed, proposed, asked, answered and used per item. Separate missing proposals from low ranking. Compare against v3 on two- and three-message stores with different item orders. Preserve steps for required consent. Never use task IDs or a fixed product-to-field map.
3. **Judge complete orders first.** Pair all versions on identical tasks, variants and multiple seeds. Track whole wins and losses, lost previously correct baskets, unjudged lines, time and spend. Keep a separate set of correct-decline requests because the constructed baskets exclude them. Test a bounded last-step repair before changing cost limits. One K4 episode already reached $0.04931 against the $0.048856 estimate-based allowance.

**Race context.** The [saved race 54 status](../../../../local-runs/wesley-2026-12-15/race54-status.json) gives **v0** (`me`) raw 0.1723, rank 82, versus XING v2 raw 0.1667, rank 89. The weighted scores were 0.1775 and 0.2286 respectively. v0 was eliminated. The two comparisons go in opposite directions because they use different histories. Neither establishes a v3 race gain or loss.

## Reproduction

From `private/oro`, the first command reads repository summaries. The other two also use the existing `local-runs` tree. [The recount](scripts/recount-Codex.py) joins single-unit empirical order labels to returned listing IDs. [The replay](scripts/finish-v3-Codex.py) runs the scripted controls first. Omit `--replay` for just those controls. No paid calls or world code are involved.

```bash
python3 -I -B notes/fork-diagnostics-2026-12-15/scripts/recount-Codex.py
python3 -I -B notes/fork-diagnostics-2026-12-15/scripts/recount-Codex.py --local
python3 -I -B notes/fork-diagnostics-2026-12-15/scripts/finish-v3-Codex.py --replay
```

The local trace root is [f3v3](../../../../local-runs/kevin-2026-12-15/f3v3/). Each cell holds `calls.jsonl` and per-request `worlds` and `events` files. The [runner](../../forks/fork_3/analysis/v3-build/run_f3v3_cell.sh) defines the variants. All examples and labels are for evaluation only.
