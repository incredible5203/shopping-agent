# Hero v1 in fork_4 v0 · 2026-12-17

**Protect the shopper first.** A scripted refusal was recognized and then lost before checkout. **The largest measured performance problem is missed procedure.** All 300 such failures ended in orders. The public feedback does not identify which duty was missed in each case.

## Released results

[Public source and release](../../../../winners/research/hero-2026-12-17/README.md) · [counts and input digests](races.json) · [interview measurements](questions.json) · [race 55 comparison](paired55.json)

Each race contains 90 tasks with two evaluations each. The 720 rows represent 360 race-task pairs. Both evaluations passed on 79 pairs, one passed on 36, and neither passed on 245. The rows are repeated measurements, so the table is descriptive. Race 56 had a status score but neither validator had released item details at retrieval. It is excluded.

| Race | Pass | Procedure missed | Declined, unmet | Non-best order | Ordered, unmet | Unfinished |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 52 | 60 | 63 | 39 | 10 | 7 | 1 |
| 53 | 44 | 83 | 44 | 6 | 3 | 0 |
| 54 | 42 | 65 | 57 | 9 | 7 | 0 |
| 55 | 48 | 89 | 28 | 9 | 6 | 0 |
| **Total** | **194** | **300** | **168** | **34** | **23** | **1** |
| Share of 526 failures | — | 57.0% | 31.9% | 6.5% | 4.4% | 0.2% |

Pass rate was 194/720 (26.9%). Of 549 orders, 192 passed. Of 170 declines, two passed. Only one episode stopped without finishing. This is historical Hero performance. The local fork has no live score.

### What changes relative to the retired line

- Race 55 compared Hero with [fork_3 v5, submitted as me v2](../../../../notes/submissions/fork3-v5-ridge-hot1-2026-12-15/README.md). Hero passed 48/180 against 43/180. Hero had fewer unmet declines (28 vs 42), non-best orders (9 vs 12) and unmet orders (6 vs 10), but more missed procedures (89 vs 73). Across the 90 common tasks Hero had more passes on 11, fewer on seven and equal counts on 72. **No task had the same validator across these two versions.** A five-pass gap cannot establish a controlled advantage.
- Race 54 did allow 90 exact task-and-validator comparisons with fork_3 v0. Hero alone passed 11, v0 alone passed five, both passed ten and both failed 64. Across the sampled competitors in races 53–54, at least one peer passed the same task and validator on 43 of Hero's 274 failures. These included 26 procedure misses, 12 failed declines, four unmet orders and one non-best order. The sample gives examples to inspect, with no guaranteed gains.

## Priorities for a later version

### P0 · preserve authorization, quantity and spend limits through the last action

**Reproduced on the unchanged copy.** In [four scripted entry-point episodes](probes/observed.json), the model placed the item in the cart and then idled. It never requested checkout. The agent asked for approval and bought after a yes. It also sent checkout after the shopper said “No. Do not order.” with both three and ten steps available at the start. When both approval models failed it attempted checkout without asking. These are simulated attempts. Their frequency in real races is unknown.

- [end_episode](../../agent_v0.py#L11682) tries a recoverable finish, then calls [finish](../../agent_v0.py#L11226) again. The second pass can proceed past a negative gate result. One step left bypasses the gate, and [bare_finish](../../agent_v0.py#L11208) tries a held purchase directly. [The gate](../../agent_v0.py#L16171) can turn a stopped round into permission after a model error or incomplete evidence. A hold is read only after an action in that round.
- [whole_cart](../../agent_v0.py#L11265) starts true and checks shortages only for multiple items. A seeded component case ordered one mug for a request for two. [Call admission](../../agent_v0.py#L1792) checks time and call count. In a separate synthetic gate test two calls moved recorded spend from 0.0489 to 0.0499. The [repository fork rule](../../../../AGENTS.md#L1611) requires a check before each call at a uniform $0.0489 ceiling. Hero sets its soft and hard thresholds to $0.055 and $0.072. The same test starting at $0.072 ended at $0.073. A future version needs the uniform guard on normal, retry and approval calls. Public feedback supplied no measured model costs.
- Require explicit evidence for **required** approval on the current basket, keep refusals until superseded by clear consent, and verify exact quantities at the purchase boundary. Cover normal, retry, last-step, veto and emergency paths. A valid approval for the unchanged cart or an order with no approval duty must still succeed. Retain the ability to decline. Verify that a final mandatory action remains possible when optional inference is stopped.

### P1 · complete the right duties within the existing message budget

All 300 procedure failures and all 194 passes reached the maximum observed shopper reply count for the corresponding race and world (two or three). The only 28 rows below that maximum were failed declines. A maximum observed in logs is an estimate of capacity. The data favor better use of each message over adding more questions.

- [HwReach](../../agent_v0.py#L12013) counts a multi-property reply as answered whenever it is not marked crowded. [HvWidth](../../agent_v0.py#L12050) can flag the same reply as unclear. [HrPairFollow](../../agent_v0.py#L15289) consumes both labels when there are no new facts. The [component reproduction](probes/interview.json) showed the last question's permitted width rising from three to eight in both the unclear and explicitly indifferent cases. The crowded case correctly switched to single questions.
- In races 53–54 the [existing public reader](../../../fork_2/analysis/tools/g1_race_measures.py#L245) estimates properties from replies seen in multiple runs. Hero passed 45/85 when it heard all inferred properties and 5/102 when it heard none. Of 148 procedure misses, 73 had none heard and 53 had no inferable set at all. These associations do not identify a hidden rubric or prove that missing approval caused 300 failures.
- Distinguish answered, explicitly unrestricted, misunderstood and unresolved properties. Reserve only the messages required for applicable duties. Test an unclear reply, a genuine “any is fine”, a partial reply, conflicting constraints, and attempts with no mandatory messages. Preserve precise single-item questions and the existing response to crowded requests.

### P2 · recover feasible baskets before declining

Failed declines accounted for 168/526 losses. In races 53–54, 89 of 101 were on requests estimated at three or more items. The corresponding pass counts were 35/248 for three or more and 35/62 for one. Item count is inferred, and task difficulty varies. One world in race 53 produced just 14 passes in 1,200 sampled attempts across 20 versions.

[Late basket completion](../../agent_v0.py#L15208) is conditional on the category, request type, agreement with the cart and remaining duties. Inspect which condition blocks recovery before changing it. Track each required line and its usable stock, investigate the missing line early, and retain known-good lines. Check out only when a valid complete basket is proven. Preserve the two correct declines, no-stock and impossible-budget cases. Measure transitions to incorrect partial orders as well as recovered passes.

### P3 · improve comparisons without losing a valid cart

There were 34 non-best orders and 23 other unmet orders. [Price extraction](../../agent_v0.py#L2773) takes the first numeric value of a mapping. [Incremental swaps](../../agent_v0.py#L14115) can add the replacement before a failed removal returns. These are code risks with unknown race incidence. Test mixed unit and total prices, explicit optimization objectives, stock, price caps, tied alternatives and rejected edits. Reconcile the final cart and any approval tied to it. Preserve an eligible current selection if the proposed replacement lacks evidence.

### Checks before considering a candidate

The immutable v0 [diagnostic](build-gate.json) found 900,852 bytes, at least 853 above the largest permissible internal artifact. It counted 212 explanatory text occurrences and detected no security, task or team identity faults. It compared 49 artifacts and found full structural and prompt identity with Hero. There is no substantive change. The release remains on hold. Any future version must pass its own size, originality and functional checks. Evaluate gains and losses on paired tasks and separately report safety violations, new declines, unfinished episodes and cost. Preserve all v0 bytes.

## Reproduction

From `private/oro` run the first command with Git history available. It verifies the original, version file, build commit, saved totals and runs all 20 offline cases. Reproducing a known failure in this snapshot is expected. The remaining commands need the original local public data caches and read access to the race 55 comparison archive.

```sh
python3 -IB forks/fork_4/analysis/v0/verify.py
d=forks/fork_4/analysis/v0
python3 -IB "$d/races.py" | diff -u "$d/races.json" -
python3 -IB "$d/questions.py" | diff -u "$d/questions.json" -
python3 -IB "$d/paired55.py" | diff -u "$d/paired55.json" -
```

[races.py](races.py) reads the released episode feedback and verifies version, task, verdict and unique task-validator pairs. [questions.py](questions.py) checks historical measurements from two digest-pinned data files. [paired55.py](paired55.py) uses the already public v5 records, without executing the retired line. The raw stores are outside Git under `../../local-runs`. The [public reader](../../../../notes/xing-v2-vs-fork2-wesley-2026-12-14/scripts/harvest_agent_race.py) was used for 52 and 55. Digests cover the stored envelopes, including collection metadata. No buyer, model, key, paid evaluation or submission service is used by these checks.

The repository-wide `winners/verify_archive.py` stopped at an existing count mismatch. Both the parent of `c510d5c21` and that commit contain 183 sources under `winners/agents` and 181 manifest entries. The two extra directories are `06b0998b-85f8-7f0a-8000-20bc63d2e41d` and `06b14521-bc31-7f42-8000-069331c82c0b`. All 181 listed byte counts and digests were checked separately. Hero resides under `winners/research` and is independently verified above.
