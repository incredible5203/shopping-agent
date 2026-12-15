# Why fork_2 v19 still misses complete baskets

**Codex · 15 December 2026 · Independent analysis of the sasu_v8 fork**

**v19 made the agent stop cleanly when another model call would cost too much. The largest measured loss occurs in runs where the spending limit never stopped the loop.** On the six-item replica, 12 episodes never reached the new stop condition. Only one of those 12 passed. Each of the 11 failures missed a hidden requirement. The logs show that a historically accepted listing had already reached the agent in a detailed response for 16 of the 19 hidden-need misses.

The highest-value experiment is to change which uncertainty gets the next shopper message, then verify that the answer survives selection and checkout. Two more immediate correctness issues deserve separate fixes. A forced purchase can bypass a known requirement, and a feasible basket can be declined because the first item is already in the cart.

## What the update actually changed

The reviewed file is [agent_v19.py](../../forks/fork_2/agent_v19.py), 789,004 bytes, SHA-256 `23d81f9c26caa4abba3177b448acdafd4f2784c0a6c20f6b663b899f620e360c`. The tested build was `fd1b8e044`. The [frozen record](../../forks/fork_2/agent_v19.json) names the repository head at freezing, `999d005d7`. The hash identifies the same bytes. The reviewed records contain no main-race score for v19.

[v18](../../forks/fork_2/build-log-agent-v18.md) changed the shopping decisions. It added category context to cart reviews, revised question planning and allowed more spending on light calls. Its larger paired evaluation recorded **370/480 single passes versus 349/480 for v17**, and **166/212 versus 161/212 goals** in two- and three-item baskets. Those gains are worth preserving. The [v19 change](../../forks/fork_2/build-log-agent-v19.md) touched four functions and two narrow paths.

| Repair | Verified effect | Limit of the improvement |
|---|---|---|
| E, unread heavy review | A discarded reply can no longer give the light review the authority of a heavy review. The focused check passed 8/8. | This condition was absent from the 52 saved v19 episodes. A parsed empty object remains a separate problem. |
| F, unaffordable loop | After every loop model is refused locally, `starved` ends retries. The focused check passed 6/6. | This happened four times on the same six-item request. None of the four baskets passed. The recovery and checkout decisions were unchanged. |

All eight [run checks](../../forks/fork_2/analysis/v19-build/out/run_lines.out) passed across 835 model responses. Those checks cover run completion, identity, failures, spend, time and retry behavior. None requires more correct orders.

## 1. The repeated loss is visible across versions

I matched the [four-item runs](../../forks/fork_2/eval/) by identical task lists and verified each run's recorded artifact hash against the frozen version. The available v9 and v10 basket runs used intermediate bytes and are excluded.

| Frozen version | v8 | v11 | v12 | v13 | v14 | v15 | v16 | v17 | v18 | v19 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Run | 56 | 63 | 65 | 67 | 69 | 73 | 75 | 77 | 79 | 81 |
| Correct goals / 24 | 16 | 19 | 20 | 15 | 16 | 18 | 19 | 17 | 19 | 18 |
| Whole baskets / 6 | 3 | 3 | 4 | 2 | 3 | 2 | 3 | 2 | 3 | 2 |

The router, dining set and one cola request (`0040f`, `20fcb`, `6fd2a`) each received `needs_not_found` in **all ten** versions. Another cola request (`108fb`) had nine such labels and one unjudged order. These are repeated measurements of four underlying tasks. They show persistence on fixed inputs. They cannot establish a population failure rate.

**The latest small decline is inconclusive.** [Run80](../../forks/fork_2/eval/run80-f2v19-subject-replica/) recorded 27/30 singles against v18's 28/30. [Run81](../../forks/fork_2/eval/run81-f2v19-basket4-subject/) recorded 18/24 goals and 2/6 whole against 19/24 and 3/6. Two of the three lost goals were unjudged, including the sole K4 loss. The remaining loss and one gain were graded. Neither v19 repair triggered in these 36 episodes. [The traces](../../forks/fork_2/analysis/v19-build/out/smoke_parting.out) diverge at early model outputs. This is consistent with run variation and gives no basis for attributing the difference to E or F.

### What changes when goals share three messages

I joined each task to its [recorded hidden requirements](../qualifying-replica/data/tasks.json.gz). “Marked” means the data contain at least one hidden requirement for that goal. The table counts correct outcomes, including successful declines in singles. It cannot measure detection directly.

| v19 sample | Marked goals correct | Other goals correct | Episode passes |
|---|---:|---:|---:|
| Run80, single | 5/7 | 22/23 | 27/30 |
| Run81, K4 | 1/6 | 17/18 | 2/6 |
| K6, four baskets × four seeds | **1/24** | **53/72** | **1/16** |

**A closer comparison holds the goals fixed.** Of the 24 tasks joined in run81, the same v19 code passed 23 as singles in run80. The other single was unjudged. Of those 23 passes, 18 stayed correct, four became hidden-need misses and one became unjudged. All four graded losses were on marked goals. This is the clearest reason to investigate shared question budgets even before changing the cost model.

The K6 store also changes the contract and reply behavior. These rows do not isolate basket size. K6 has 14 placed orders covering all six slots each. The 84 ordered slots comprise 54 correct, 19 `needs_not_found`, seven `request_not_met`, two `not_the_best_option` and two unjudged. Two declines account for the other 12 requested slots. The [comparison arm](../review-fork2-v19-wesley-2026-12-15/out/k6_pairs_capl_v19.out) scored 59/96 and also completed 1/16. That arm was a v18 prototype. It is an unsuitable substitute for frozen v18 in a regression claim.

## 2. The planner often has the right question but never asks it

**First, the scheduling problem exists even without a pacing complaint.** In [the first K4 plan and interview](../../forks/fork_2/eval/run81-f2v19-basket4-subject/events/X0-t-0040fbe66b+t-108fbf1075+t-20fcb00ff0+t-275498f5da.json), the planner proposed all four fields below. The numbers are positions within each item's proposed list.

| Goal | What worked in the corresponding single run | What the four-item run asked | K4 outcome |
|---|---|---|---|
| Router | Download speed and network on messages 2 and 3 | Power consumption and upload speed. The needed fields ranked 3 and 6. | Hidden need missed |
| Cola | Pack type on message 1 | No question. Pack type ranked 3. | Hidden need missed |
| Dining set | Table base on message 3 | Seats and style. Table base ranked 6. | Hidden need missed |
| Glasses | Correct | Color, shape and power | Correct |

The three difficult goals consumed separate message budgets as singles. The basket had only three messages for all four items. This comparison diagnoses information loss without assuming every hidden value could have been obtained. All three misses returned in every seed of the first K6 group, accounting for 12 of 19 hidden-need labels.

**Second, an explicit one-at-a-time request still costs a message.** In [the K6 traces](../../../../local-runs/anthony-2026-12-15/v19k6/), all 16 opening questions combined two fields. All drew a pacing complaint. In every case the second message retried one field on that same item. Three messages reached only two distinct goals per basket. Of the 19 hidden misses, 13 had no routed message and six had one or more. Sixteen had a historically correct option in detail or comparison responses, two in search only and one had no known correct option returned. The labels describe the order. The returned records establish what the agent could inspect, without proving that it identified the shopper's requirement.

[The v12 decision](../../forks/fork_2/build-log-agent-v12.md#L58-L81) deliberately restored paired questions. In v19, `list_now` starts with pairs, `next_ask` orders items by prior discoveries, attempts and planned priority, and `ask_next` takes follow-ups first (7897–7914, 7936–7955, 7976–8021). The policy reacts after a complaint. Test honoring an explicit single-question rule on the first turn and preserving pairs where the shopper permits them. Rank competing fields by whether different answers would change a viable choice, taking account of the remaining messages and mandatory procedures.

The [replica router](../../forks/fork_1/replica_basket.py#L80-L111) selects one destination per message. [Its pacing check](../../tests/r20_replica_world.py#L440-L442) counts commas and “or” even inside product names. The 16 opening pairs were genuine. Two additional complaints among the 48 replies are weaker evidence. A universal ban on pairs would discard useful single-task behavior.

## 3. Final decisions can undo good work

**A price and category conflict changed the answer.** In K6 group one the requirement was the cheapest qualifying cotton item. The 3,500 listing was in the requested department but had “Jogger” in its title. In seeds 0 and 3 a review challenged the category. Steps 91–92 replaced it with a 4,818 item. The replica returned `not_the_best_option`. Seed 1 kept the cheaper item. Seed 2 changed away and back. Both passed that goal. The historical single-order labels were 92 correct for the cheaper option and 12 non-best for the other. The example supports an explicit rule for resolving conflicting evidence under each store contract. It does not justify ignoring titles in every store.

**The forced finish treats a held item differently from an alternative.** In K6 group four, seeds 0 and 3 both ordered the 900 item on goal `t-a9bf915ffc` after seeing a historically accepted 3,199 alternative. The cheaper item's size evidence was mixed and sleeve length was unstated. Both traces proceeded through `starved` to `forced_buy` without a `check` event. The existing [selection fixture](../../forks/fork_2/checks/picks.py#L70-L76) exercises the cheaper silent option as a challenger. It leaves the reversed case open. The empirical label alone cannot identify the precise field that caused rejection.

**A positive review is weak evidence of complete success.** Nine K6 orders had a final positive check on the same listing IDs that were ordered. Eight were incomplete. Some missing conditions were never elicited and therefore unavailable to the reviewer. Separate quality measures for finding a requirement, enforcing a known one and optimizing price would show which stage a change improves.

## 4. A stopped loop can still have unused resources

| K6 group | Episodes | Goals correct | Whole baskets | Declines |
|---|---:|---:|---:|---:|
| No `starved` event | 12 | 46/72 | 1 | 0 |
| `starved` event | 4 | 8/24 | 0 | 2 |

The four stops occurred on one basket, with 41–65 steps left **at refusal** and roughly $0.0093–$0.0113 below the light ceiling. The full loop cost estimate exceeded that room (2137–2156). [The recovery pass](../../forks/fork_2/agent_v19.py#L13846-L13862) also returned immediately because $0.004 or more remained (13846–13862). The agent could still attempt a forced finish. These observations establish a mismatch between the two decisions. They do not prove another full model call was affordable.

[The existing starvation check](../../forks/fork_2/checks/starved_loop.py) passes even when the same synthetic task declines with $0.006 left and buys both items with $0.002 left. The smaller amount triggers extra inspection. The [previous paid experiment](../review-fork2-v18-wesley-2026-12-14/f3-root-cause.md#L292-L347) found no additional whole basket attributable to enabling that pass unconditionally. Test a bounded check on the unresolved lines, with an explicit cost and time reserve. Even making all four stopped baskets perfect while holding other outcomes fixed would reach only **5/16**.

## 5. Separate correctness defects reproduced offline

[The probe](scripts/finish-v19-Codex.py) initializes inspected listings and cart state through the existing offline fixture. The store accepts an attempted checkout. The first two cases enter the real loop with a deliberately high rate estimate and $0.006 left. The procedure and verdict cases use scripted replies. Their race frequency and origin by version remain unknown.

| Probe | Observed result and relevant v19 lines |
|---|---|
| Held single item | In separate runs the agent bought brown when blue was required and available, paid 1,500 against a 1,200 cap, and ordered one unit when two were requested. The empty-cart control selected blue. `whole_cart` defaults to true for singles and `finish` tries checkout before `order_proven` (12788–12854). |
| Feasible joint budget | With a 2,000 cap, a held 1,500 item blocked a required 900 item. A valid 1,000 replacement was already inspected. The agent declined. Starting empty or holding the cheaper item produced the 1,900 basket. `fill_short_cart` adds missing lines, and `proven_basket` prefers a held candidate without reconsidering the earlier choice (11996–12018, 12969–12984). |
| Mandatory approval | Two procedure replies both said `done=false` with no supporting line or action. The agent prompted the model again once, then checked out without contacting the shopper despite two messages available (10576–10589, 10668–10674). This is missing consent, distinct from an explicit shopper refusal. |
| Empty heavy verdict | An unread response correctly triggers another review. An empty JSON object still gives a retained light verdict the heavy review's privileges. `judged_check` falls back to the light result while `check_cart` infers its source independently (2285–2298, 11664–11690, 11713–11716, 11819–11829). Carry the validated verdict and its producer together. |

## Development priorities and race interpretation

1. **Fix terminal correctness before increasing order volume.** Apply quantity, price, positive contradictions, stock and consent checks to the actual cart at every ending. Test both initial cart states and allow a bounded reconsideration of a held line that makes the joint budget impossible.
2. **Test question allocation independently from the finish.** Use paired variants for explicit pacing, permissive replies, two and three messages, reordered goals and unfamiliar fields. Track proposed versus asked fields, useful answers, resulting changes and whole orders. Preserve valid single-task outcomes.
3. **Measure complete orders and correct declines on new tasks.** Keep unjudged cases separate. Report paired wins and losses by underlying request across seeds. Retain the current spend and stability checks. Use both the 46 existing checks and the two focused v19 checks. No change should derive a rule from a task ID or a fixed product list.

The [race 53 assessment](../../forks/fork_2/analysis/race53/judgement/README.md) recorded **v17** at 25/180 against 34/180 for the source, with 66 versus 48 declines. The [saved race 54 status](../../../../local-runs/wesley-2026-12-15/race54-status.json) places **v18** (`train`) at raw 0.2000, rank 31, against `sasu_v8` at 0.1889, rank 52. Weighted scores were 0.1868 and 0.2008. This is encouraging for v18 compared with its same-race source. It cannot identify which change helped or measure v19. The local four- and six-goal tests use different conditions from fork_3's main comparison, so the two reports do not establish a head-to-head ranking.

## Reproduction

Run from `private/oro`. [The recount](scripts/recount-Codex.py) reads saved verdicts and empirical single-unit order labels. Omit `--local` to use only Git-resident results without K6 or race 54. The remaining commands use offline fixtures. No new paid evaluation was run.

```bash
python3 -I -B notes/fork-diagnostics-2026-12-15/scripts/recount-Codex.py --local
python3 -I -B notes/fork-diagnostics-2026-12-15/scripts/finish-v19-Codex.py
python3 -I -B forks/fork_2/checks/starved_loop.py forks/fork_2/agent_v19.py
python3 -I -B forks/fork_2/checks/review_unread.py forks/fork_2/agent_v19.py
```
