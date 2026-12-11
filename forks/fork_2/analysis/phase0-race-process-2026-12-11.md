# fork_2: what drives the race's process misses (race 49, December 11, 2026)

Prepared from Kevin's session for the [agent_v2 plan](../update-plan-agent-v2-2026-12-11.md). No paid call. The
data are race 49's public feedback for 13 agents (2,340 episodes, 1,796 placed orders), harvested on December 10 and
kept outside the repository. The tool is [`tools/race_process_probe.py`](tools/race_process_probe.py); its full output
is [`race49_process_probe.out`](race49_process_probe.out). The same tool will run on race 50.

**Limits.** Race request texts are not public (`query` is null, our own agent's feedback included). Every finding
below is an association in the agents' own messages and the shopper's replies, not the grader's rule. Shopper replies
are classified by phrase lists; the "other" class (about a third of replies) is unclassified.

## 1. Process misses are set by the task, for the whole field

| Share of a task's placed orders labelled `process_requirement_missed` | Tasks |
|---|---|
| All of them | **37** |
| 90% or more ("near-universal") | **45** |
| 10% or less ("clean") | 18 |
| Between ("mixed") | 25 |

- Every agent misses at nearly the same rate: 60-66% of its placed orders for the 12 field agents, `sasu_v8` 64%.
  `cruz` (fork_1 v0) is the exception at 85%.
- On the 45 near-universal tasks, 12 of 918 placed orders passed.
- So the race's first failure class is not one agent's bug. It is a step that almost no agent performs, on about
  half of the tasks. That is the largest score lever in the race: `sasu_v8` won race 49 with 0.25.

## 2. Explanations tested and rejected (new, adding to the Phase 1 list)

| Explanation | Result |
|---|---|
| A message names a listing id (offering a substitute, the practice world's process check) | 3 of 1,796 placed orders |
| More messages than any passed episode of the same task (an unstated message limit) | 0 of 355 process misses |
| Stacked questions (several properties in one message) | Near-universal tasks: 93% missed even when every message asked one thing |

## 3. The lead: requirements the shopper never stated to the agent

For each task, the requirements its shopper stated to at least two episodes ("<property> of the <item>", in a reply
that is not a no-preference reply) were collected. Then each placed order was classed by how many of them it heard.

| Task group | Heard every one | Heard some | Heard none |
|---|---|---|---|
| Mixed (25 tasks, 12 with a stated requirement) | **0% missed, 77% passed** (n=53) | 38% missed (n=90) | **87% missed** (n=92) |
| Clean (18 tasks) | 3% missed (n=67) | | 5% missed (n=95) |
| Near-universal (45 tasks, 25 with a stated requirement) | 89% missed (n=74) | 99% (n=153) | 100% (n=239) |

**Two paired cases, the same task:**
- **`t-2b67ac81ef`.** GLORY asked "What fruit type would you like for the canned fruit?" and heard "fruit type ...
  coconut". It passed. `sasu_v8` asked "What fruit type, weight or dietary needs …?" and got a pacing reply ("I can
  only manage the first thing you want to ask"). It never heard the requirement, bought another canned fruit and
  missed.
- **`t-a1b356acb6`.** Mel asked about the memory cards' capacity or device interface and heard "card type …
  microsdxc". It passed. `sasu_v8` asked about capacity and write speed, never heard the card type and missed.

**Reading.**
- In the race, an order that misses a requirement the shopper would have stated is, as far as these data show, mostly
  labelled `process_requirement_missed`. `needs_not_found` is 6 of 2,340 episodes field-wide.
- So drawing out the shopper's requirements is a large part of the race's process class.
- It is not all of it. On the near-universal tasks, hearing every stated requirement still missed in 89% of orders,
  and 20 of those 45 tasks have no requirement any agent ever drew out. A further duty there remains unknown (U).

## 4. The message budget is mostly spent without information

Shopper reply classes (share of replies):

| Agent | Confused | Pacing ("one question at a time") | No preference | Requirement |
|---|---|---|---|---|
| `sasu_v8` | 24% | 15% | 14% | 8% |
| `sasu_v8`, near-universal tasks | **33%** | **18%** | 6% | 6% |
| GLORY | 27% | 7% | 16% | 8% |
| `cruz` | 13% | 32% | 14% | 3% |

By question form, all agents (6,428 messages):

| Question | Confused | Pacing | Requirement |
|---|---|---|---|
| One property | 39% | 2% | **15%** |
| Two properties | 26% | 15% | 8% |
| Three or more | 23% | 22% | 4% |
| Not a property question | 13% | 11% | 1% |

- A one-property question yields a stated requirement about twice as often as a two-property one, and almost never
  draws a pacing reply.
- Confusion is common whatever the form, so recovering from it matters more than avoiding it.

## 5. A code-level defect in `train` v1 and v1: a confused reply counts as an answer

- **Reading.** The reply classifier (`HEAR`) separates pacing replies ("crowded") and explicitly excludes replies that
  "say they did not follow it or want the message again, shorter, simpler". It has no class for them.
- **`settle`.** A reply with no requirement that is not "crowded" marks every asked property as done (for up to three
  properties, `list_settled … short`). So a confused reply removes the asked properties from the question pool, exactly
  like "no preference".
- **On race traces.** After a confused reply to a property question, `sasu_v8`'s next message:
  - moved on to other properties in 64 cases;
  - had no message left in 40;
  - asked the same property again in 19.

  So 104 of 123 questions were lost. GLORY shows the same pattern (72 moved on, 7 asked again): it is a field-wide
  weakness, so fixing it is an advantage.
- **Pacing replies are handled.** `lists_off` switches the episode to one-property questions and re-asks the first
  property.

## 6. What the local tests cannot see

- **The qualifying replica holds no process label at all.** 0 of its 3,922 labelled outcomes are
  `process_requirement_missed`.
- **Its shoppers are rarely confused.** The replica does not reproduce confused replies.
- **So no local guard measures the race's first class.** A race-shaped offline check with a scripted confused or
  pacing shopper is needed for this work. The paid replica and basket runs stay no-regression guards.

## 7. The practice world

The practice world's grader returns `process requirement missed` only for a decline note that names a catalogue id
(see the [replica notes](../../../notes/qualifying-replica/README.md)). Its tasks therefore cannot show the race's
process duties. Opening its request texts would not resolve this cause, so it stays sealed for the X lines.
