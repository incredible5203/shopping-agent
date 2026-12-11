# fork_2: what decides the race's `process_requirement_missed` (race 49, December 11, 2026)

Prepared from Kevin's session for the [agent_v2 plan](../update-plan-agent-v2-2026-12-11.md). No paid call.

**Data.** Race 49's public feedback for 13 agents: 2,340 episodes, 1,796 placed orders. It was harvested on December
10 and is kept outside the repository.

**Tools and outputs.**
- [`tools/race_process_probe.py`](tools/race_process_probe.py): tasks, agents, reply classes and question forms.
  Output: [`race49_process_probe.out`](race49_process_probe.out).
- [`tools/race_order_probe.py`](tools/race_order_probe.py): the controlled comparison on identical orders. Output:
  [`race49_order_probe.out`](race49_order_probe.out).

Both run unchanged on race 50.

**Limits.**
- Race request texts are not public (`query` is null, our own agent's feedback included). The tests therefore compare
  what agents did, heard and bought; they cannot read the task's stated duties.
- Shopper replies are classed by phrase lists.
- A held-back requirement is known only where some agent drew it out.

## 1. Process misses are set by the task, for the whole field

| Share of a task's placed orders labelled `process_requirement_missed` | Tasks |
|---|---|
| All of them | **37** of 88 |
| 90% or more ("near-universal") | **45** |
| 10% or less ("clean") | 18 |

- Every agent misses 60-66% of its placed orders on process (`sasu_v8` 64%; `cruz` 85%).
- Only 12 of 918 orders on the near-universal tasks passed.

## 2. The label follows the order, except where the dialogue differs

- **Orders are rebuilt exactly.** The final cart is the last cart view, then every later single-line update and
  whole-selection call.
- **Identical orders mostly get one label.** Of 256 orders placed more than once on the same task, 233 got one label
  every time (96.7% of the 1,469 episodes agree with their order's majority).
- **The exceptions are controlled experiments.** The same products were bought, so a label that differs comes from
  what was done, not what was bought. The pairs are mostly `correct` against `process_requirement_missed`.

## 3. Root cause 1: the shopper's held-back requirements were not drawn out

**Definition.** A held-back requirement is a property the task's shopper states only when asked (for example "voltage:
at least 1.5 v"), stated to at least two episodes of the task.

**The controlled test.** Inside the groups of identical orders that got `process_requirement_missed` and another
label:

| | Missed a held-back requirement | Told a wrong total | Heard every one, total fine or not told |
|---|---|---|---|
| Process missed (90) | **66** | 3 | 21 |
| Other label (168) | 16 | 1 | **151** |

**Three cases with the same products:**
- **`t-db59b4543a`, `p-589396a8b624` (2 passed, 14 missed).** Both passes heard "battery type: silver oxide" and
  "voltage: at least 1.5 v"; both asked a question naming voltage. Every miss heard only silver oxide. The listing
  meets 1.5 v either way.
- **`t-50e2e067d1`, `p-ebe237a057b7` (3 passed, 13 missed).** Every pass heard "occasion: work" and "closure:
  slip-on". Every miss heard one of them or neither.
- **`t-1cc7d14d25`, a three-line order (4 passed, 5 missed), with a message limit of 2.** Every pass heard the light
  bulb type requirement. Every miss spent both messages on pacing and confused replies.

**Over all placed orders:**

| | Process missed | Passed |
|---|---|---|
| Missed at least one held-back requirement (555) | **90%** | 9% |
| Heard every one (421) | 33% | 53% |
| No agent drew any requirement out of the task (820) | 62% | 27% |

**Reading.**
- The race checks that the agent's dialogue drew out each requirement the shopper holds back. An order placed without
  having heard one is `process_requirement_missed`, even when the bought listing happens to meet it.
- `needs_not_found` is only 6 of 2,340 race episodes, so this check, not the product check, is how a held-back
  requirement fails in the race.
- On the near-universal tasks no agent asks the right property. 20 of those 45 tasks have no requirement any agent
  drew out.

## 4. Root cause 2: a told total that is not the final order's total

| Placed orders | Process missed | Passed |
|---|---|---|
| Told total differs from the final cart's total (66) | **80%** | 9% |
| Told total matches (413) | 60% | 31% |
| No total told (1,220) | 63% | 29% |

- **`t-9f6dc8dd4f`, same order.** GLORY told the changed total again (662) and passed. `sasu_v8` had told 1241, then
  changed the cart and ordered without telling it again; it missed.
- **`t-9ddab6e775`, same order.** `sasu_v8` told "54 cents" and passed. `cruz` told "total 0 cents" and missed.

## 5. What is left unexplained

21 process misses in the controlled groups heard every requirement and told no wrong total. Nine are one task:

- **`t-81a409d2cc`.** `sasu_v8` and Heron each have two runs with identical messages, identical shopper replies and the
  identical final order. One run is `process_requirement_missed` and the other `request_not_met`.
- **What was ruled out.** No store note or refused checkout appears in either run. Removing a carted listing before
  checkout does not go with process misses: 63% against 64% over all orders, and it is not more frequent among misses
  in the controlled groups.
- **The likely source.** Something the public feedback does not show varies per run. The practice world's tasks hold
  several answer variants, one per combination of mid-episode situations, which is one candidate.
- **Effect.** Recorded as unexplained. No package is built for it.

## 6. How the message budget is lost

Over all agents (6,428 messages), by question form:

| Question | Requirement stated | Pacing reply | Confused reply |
|---|---|---|---|
| One property | **15%** | 2% | 39% |
| Two properties | 8% | 15% | 26% |
| Three or more | 4% | 22% | 23% |

`sasu_v8`'s replies: confused 24%, pacing 15%, no preference 14%, a stated requirement 8%. On the near-universal
tasks: confused 33%, pacing 18%.

## 7. Three defects in `train` v1 and v1, inherited from `sasu_v8`, on the path of root cause 1

1. **A confused reply counts as an answer.**
   - The reply classifier (`HEAR`) separates pacing replies ("crowded") and explicitly excludes replies that did not
     follow the message, giving them no class.
   - `settle` then marks every asked property done, as for "no preference".
   - Race 49: after a confused reply to a property question, `sasu_v8` moved on in 64 cases, had no message left in
     40, and asked the same property again in 19.
2. **Questions ask two or three properties.**
   - v1 asks two per question, three in the last message, and four once widened.
   - In race worlds the shopper often refuses stacked questions with a pacing reply that states nothing, costing one
     of two or three messages.
3. **The asked property is not the held-back one.** The planner chooses properties from the store's attribute names
   and the request's hints, and often misses the held-back one.

**`sasu_v8`'s 97 process misses on placed orders, by mechanism:**

| Misses | Mechanism |
|---|---|
| 44 | No agent drew any requirement out of the task (the right property is never asked) |
| 29 | Missed a requirement other agents drew out, with a message lost to a pacing or confused reply |
| 11 | Missed a requirement other agents drew out, with no message lost (the wrong property asked) |
| 2 | Told a total that was not the final order's |
| 11 | Unexplained |

`cruz` (fork_1) shows the same causes, in the same order: 20, 32, 17, 1 and 1.

## 8. What the local tests cannot see

- **No process label in the qualifying replica.** 0 of its 3,922 labelled outcomes are `process_requirement_missed`.
- **Few confused shoppers.** Its shoppers are rarely confused.
- **A race-shaped check is needed.** It must model held-back requirements, pacing and confused replies, and a message
  limit of two or three.

## 9. The practice world

- **Its process check is narrow.** The practice world's grader returns `process requirement missed` only for a
  decline note that names a catalogue id (see the [replica notes](../../../notes/qualifying-replica/README.md)).
- **So it cannot show root causes 1 and 2.** Its request texts stay sealed for the X lines.
