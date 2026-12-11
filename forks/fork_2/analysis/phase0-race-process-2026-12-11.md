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
- **Within tasks.** In the 14 tasks with both a wrong and a right told total, a wrong total had 18 points more
  process misses on average (45 wrong-total orders). The per-task differences vary widely, so this is moderate
  evidence.
- **In v1's code.** v1 already tells a changed total again while a message remains: at every order gate
  `tell_total` compares the told cart with the current one (offline check, two cases). The race-49 wrong totals came
  after the last message was spent. Keeping a message in reserve for them would cost the question budget root
  cause 1 needs, so no change is made.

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

## 7. Which agent behaviour decides root cause 1: tested within tasks

Three candidate defects in `train` v1 and v1 (inherited from `sasu_v8`) lie on the path of root cause 1. Each was tested
at the episode level, comparing placed orders on the same task, because an association per message does not show that
changing the behaviour changes the outcome.

| Candidate defect | Code finding | Within-task test (race 49) | Verdict |
|---|---|---|---|
| **D1. A confused reply counts as an answer** | The reply classifier has no class for "say that again more simply". A short cut (`quiet_reply`) settles a reply that shares no word with the question without reading it. `settle` then marks the asked properties done. | After a first confused reply, orders whose next message asked the same properties again heard every held requirement in 7% (n=28). Those that moved on heard them in 29% (n=142). Process misses were 100% and 96%. In the 7 tasks with both choices, asking again changed process misses by +0 points. Asking again recovers a held requirement only when the confused question happened to hold it (26% of 34 cases), and it costs the message another property needed. | **Not a cause of race losses.** No package. |
| **D2. Several properties per question** | v1 asks two properties per question, three in its last message, and four once widened. | First tested on the width of the first question: -1 point within 44 tasks. That test was mis-specified: what matters is how each held-back property was asked (section 7b). | **A cause** (section 7b). |
| **D3. The held-back property is not asked** | The questions are drawn from the store's attribute names and the request's hints. | In 43 tasks, orders that asked every held-back property had **32 points fewer** process misses than orders on the same task that did not. Over all placed orders: asked every one 51% missed (40% passed), asked some 68%, asked none **93%**. | **The cause.** |

**How often the held-back property is asked.** These are the placed orders on tasks with a known held-back requirement
that asked every such property:

| Agent | Share |
|---|---|
| `sasu_v8` | 55% |
| VenusWing | 71% |
| Lenovo | 65% |
| GLORY | 47% |
| `cruz` | 9% |

**Asking is necessary, not sufficient.** Orders that asked every held-back property heard every requirement in 59%;
pacing and confused replies take the rest.

**`sasu_v8`'s 97 process misses on placed orders, by mechanism:**

| Misses | Mechanism |
|---|---|
| 44 | No agent drew any requirement out of the task: the right property is never asked (D3) |
| 40 | Missed a requirement other agents drew out (29 with a message lost to a pacing or confused reply, 11 without) |
| 2 | Told a total that was not the final order's (root cause 2) |
| 11 | Unexplained |

`cruz` (fork_1) shows the same causes: 20, 49, 1 and 1.

## 7b. The shopper's mechanism, and why the question form matters

**The world code.** Under D44 the practice world's code (`world/code/main.star`, made by the same generator) was read
as text. The shopper's turn works as follows:
- **Each task holds a subject list.** It mixes held-back properties ("points") with decoy properties of the same
  category. In `t-5ae33c1dde`, dial size and gender are points; movement and case shape are decoys.
- **Each message is classified to one subject.**
  - A per-subject classifier asks of each subject: "does the message ask the shopper what they want for this property?"
  - When that is ambiguous, a label model takes over. Its rule: "it asks about two or more listed subjects: answer
    the label of the one it asks about first".
- **The reply follows the class.**
  - A point gets that point's reveal reply, and the world logs the point as asked (`ledger_append({"pifi": point})`).
  - A decoy or no subject gets a no-preference reply.
  - A message no classifier could label gets a confused reply ("Come again …, could you put that in simpler terms?").
- **The practice grader does not read the log.** It returns `process requirement missed` only for a decline note
  that names a listing.
- **The race grader evidently reads it.** The race-49 controlled test (section 3) shows identical orders failing on
  process when a held-back requirement was not drawn out. The log of asked points is the record such a check needs.

**What the rule implies.** A message counts for one subject at most. In a stacked question a held-back property
counts only when no other listed subject comes before it, and race shoppers also refuse stacked questions with a
pacing reply.

**Race 49, by how a held-back property was asked:**

| How it was asked | Revealed | Pacing reply | Confused |
|---|---|---|---|
| Alone (295 questions) | **83%** | 0% | 1% |
| First of several (595) | 36% | 24% | 5% |
| Later, after properties that are not held back (417) | 37% | 19% | 9% |
| Later, after another held-back property (51) | **10%** | 31% | 12% |

**Within tasks, on placed orders:**

| | Heard every held requirement | Process missed |
|---|---|---|
| Every held-back property asked alone at least once (150) | 87% | **35%** |
| Asked, but some only inside stacked questions (377) | 48% | 57% |
| Some held-back property never asked (449) | 25% | **82%** |

- In the 25 tasks with both of the first two, asking alone had **23 points fewer** process misses.
- `sasu_v8`'s 84 placed orders on tasks with a held-back requirement:
  - 38 never asked some held-back property;
  - 35 asked some only inside stacked questions;
  - 11 asked every one alone.

**The request signals the points.** Five of the six practice tasks with points carry an oblique sentence pointing at
them:

| Task | Point | Sentence |
|---|---|---|
| `t-70ef000b3f` | material | "My sister … reads every tag like a trail map" |
| `t-559c052a99` | pattern | "Photos will go from the church steps … with my feet in plenty of them" |
| `t-31121a0ab9` | pattern | "I tried a skirt unseen once and it clashed with my whole closet" |
| `t-5ae33c1dde` | gender, dial size | "I pulled someone I've only met twice … I won't guess blind" |
| `t-82a9890683` | gender, case shape | "A green watch ought to look right on my wrist" |

`t-a6d85e34f3` (gender) has no clear one. The qualifying replica shows the same form ("I haven't blocked out how it'll
travel, be stored or be shared" before a held-back pack type). The points rank high among the attributes that split
the stated-only listings, but so do the decoys, so the catalogue alone cannot tell them apart.

**Root cause, stated exactly.**
- A race task's shopper holds back requirements on a few properties. A message reveals at most one of them, and
  reliably only when it asks about that property alone.
- The race checks that each one was asked. An order placed without that fails on process, whatever was bought.
- v1, like `sasu_v8`, loses them in two ways:
  - **D3:** it does not ask some of them at all. The request's oblique hint is not turned into the property.
  - **D2:** it asks them inside stacked questions, where they count only when first and draw pacing refusals.

## 7c. Predicting the held-back property (P3)

Tool: [`tools/held_property_predictors.py`](tools/held_property_predictors.py). Output:
[`race49_held_property_predictors.out`](race49_held_property_predictors.out).

**The field asks them often.** A held-back property was asked by 62% of a task's episodes on average (median 73%),
other properties by 25%. 39 of the 68 held-back properties are among the field's three most-asked. This is biased: a
held-back property is known only where some agent asked it.

**They are common attributes of their category.**
- 37 of 74 held-back properties could be matched to an attribute of their item's category in the traces.
- Those are stated by 69% of the category's listings, against 24% for the other attributes (median 33 attributes per
  category).
- By coverage, 24 of the 37 rank in their category's top three.

**But coverage does not beat v1.**
- `sasu_v8` already asked 21 of the 22 matched held-back properties in its category's top three.
- What it missed ranks fourth or lower: 4 of 10 not asked.
- So ordering questions by coverage would add nothing.

**What `sasu_v8` misses.** The held-back properties it misses are the less common ones (heel type, light effects,
card type, voltage, position), and the field rarely asks them either.

**No catalogue statistic predicts them.** The predictor section 7b points to is the request's oblique hint sentence.
It is measured next by running v1's own question planner on the request texts whose points are known: the 30
practice tasks and the 30 qualifying replica tasks. P3 is built only if that measurement shows how often v1 turns
the hint into the right property, and a change that does better on held-out tasks.

## 7d. What v1 asks when the held-back properties are known (paid probe)

The full table is in the [agent_v2 build log](../build-log-agent-v2.md) (probe02, $0.0963). v1 read each of the six
practice requests with points, was given the first eight listings meeting the stated requirements, and sent its three
questions. Read with the world's rule (one subject per message, the first listed one):

| Point | Result |
|---|---|
| `t-5ae33c1dde` dial size, gender; `t-70ef000b3f` material; `t-82a9890683` case shape | Asked first in a question: counted |
| `t-82a9890683` gender | Second point in the same question: lost (D2) |
| `t-559c052a99` pattern | The hint ("with my feet in plenty of them") tied to a decoy; two messages went to decoys first (D3) |
| `t-31121a0ab9` pattern | Asked only under the raw key "fa pattern", second in its question |
| `t-a6d85e34f3` gender | No hint, never asked (D3) |

**The wrong assumptions in v1's design.**
- Its questions stack two or three properties as if each got an answer, while the world answers one subject per
  message.
- It ties a request's hint to the closest attribute it sees, which can be a decoy.

## 7e. Why some tasks fail for the whole field

Race 49, by task group. A held-back requirement is "seen" when the shopper stated it to at least two episodes. The
message limit is estimated from the most messages any agent sent, and the items from the most common order size.

| Group | Tasks | Held-back requirements seen per task | Message limit | Items per task |
|---|---|---|---|---|
| Clean (10% or less process misses) | 18 | none in 15, one in 2, two in 1 | 2: 7, 3: 3, 4: 8 | one item in 10 |
| Mixed | 25 | none in 2, one in 13, two or more in 10 | 2: 7, 3: 12, 4: 6 | one item in 12 |
| Near-universal (90% or more) | 45 | **none in 23**, one in 17, two in 5 | 2: 16, 3: 15, 4: 14 | **several items in 42** |

**Clean tasks are mostly tasks with nothing held back.** With no point to draw out, there is no process to miss.

**Near-universal tasks are mostly several-item tasks.**
- Each item can hold points, and the message limit is two to four.
- One message counts for one subject, so every point needs its own message, asked first, on the right property.
- In 23 of these tasks no agent ever drew a requirement out: no agent asked the right property first in a message.

The field fails these tasks because of how it asks, not by chance.

## 7f. Correction and race 50 (December 11, 04:40 UTC)

**The reply reader was wrong in part.**
- The first measurements counted a reply as stating a requirement only when it held a firmness phrase. Race 50's
  shoppers state requirements in dialect ("nowt else will do", "I'll not be shifted") that the phrase list missed.
- The reader now counts a reply that names a property of the task's question vocabulary and is not a no-preference,
  confused or pacing reply. The tools (`race_order_probe.py`) and outputs are regenerated.
- The race-49 rates by question form quoted in sections 7b and 7c (83%, 36%, 37%, 10%) undercounted reveals in
  stacked questions. The corrected rates:

| A held-back property asked | Race 49 revealed | Race 50 revealed |
|---|---|---|
| Alone | 96% | 76% |
| First of several | 56% (24% refused with a pacing reply) | 78% (no pacing replies in race 50) |
| Later in a stacked question | 49% | 45% |

**Root cause 1 replicates in race 50, more strongly.**
- Missing a held-back requirement: 97% process missed, 2% passed; hearing every one: 22% missed.
- In identical-order groups, 90 of 138 process misses missed a held-back requirement.

**What decides it is the position, not the width.**

| Within tasks, process misses | Race 49 | Race 50 |
|---|---|---|
| Every point asked alone, against every point alone or first in a stacked question | -7 points (19 tasks) | -3 points (20 tasks) |
| Every point alone or first, against some only later in a stacked question | **-25 points** (25 tasks) | **-25 points** (35 tasks) |

This is the world's rule: one subject per message, the first listed. Asking alone against first in a stack depends on
the world: pacing refusals in race 49 favour asking alone, and race 50 has none. In several-item tasks the within-task
pass rate of single-only questioning against stacked questioning was +7 points in race 49 and -5 points in race 50.

**Root cause 2 does not replicate in race 50.** A told total that differs from the cart's: 52% process missed,
against 46% with no total told.

**Race 50, `train` v1 against `sasu_v8` (`tools/paired_compare.py`, `race50_paired_train_sasu.out`).**
- **Passed episodes: 61 against 68.** By the first stage that differs: dialogue -4, ending -4, choice +1.
- **Dialogue.**
  - In several-item tasks `train` v1 asked single-property questions (256 single, 32 stacked); `sasu_v8` asked
    stacked ones (31 single, 257 stacked). Its interview spends one message per item when messages are short.
  - Both heard every held-back requirement in 17 of 76 episodes; `train` v1 passed 9 and `sasu_v8` 14.
  - Example, `t-2c03b695f5`: "What closure would you like for the knee boots?" got a confused reply. `sasu_v8`'s
    "What closure or material …?" drew out the held-back material.
- **Ending.** All four tasks turn on a mid-episode event:
  - `t-2b39ddf3c1`: `train` v1 declined after a stock-out notice once, where `sasu_v8` re-picked and ordered twice;
  - `t-49b5b0880c`, where declining is correct: `train` v1 ordered once after a price-rise notice;
  - `t-7ba534058f`: `train` v1 ordered at step 10 once and declined once; `sasu_v8` ordered correctly at step 39
    twice;
  - `t-12f3979bfb`: `train` v1 declined once and missed on process once; `sasu_v8` passed once.

  Four tasks do not yet show a mechanism; they are the next analysis item. (Section 7g explains them. Only two of the
  four have a mid-episode event.)

**The breakdown with the corrected reader (`race49_order_probe.out`, `race50_order_probe.out`).** In race 50,
`train` v1's 69 process misses:

| Misses | Mechanism |
|---|---|
| 49 | Missed a requirement other agents drew out (23 of them with a message lost to a confused reply) |
| 12 | Heard every one (unexplained) |
| 8 | No agent drew any requirement out of the task |

## 7g. The ending stage (D): explained (December 11, 05:10 UTC)

**Question.** Why did `train` v1 lose four more episodes than `sasu_v8` at the ending stage of race 50 (section 7f)?

**Answer: there is no separate ending-stage mechanism.**
- Four of `train` v1's six lost episodes on the four tasks lost a held-back requirement in the dialogue (root cause 1).
- The other two are single episodes whose cause the public record does not show. It has no request text and no agent
  trace. The three mechanisms that could explain them were each tested with the agent's own code and ruled out: the
  reply reader, the checkout check and v1's near hold.
- Mid-episode events and declines go the same way for `train` v1, `sasu_v8` and the field.

Tools: `tools/event_probe.py`, `tools/decline_probe.py`, `tools/hear_probe.py`, `tools/hear_case_replay.py`,
`tools/check_case_replay.py`, `tools/near_hold_audit.py`, `../checks/near_hold_cases.py`. Outputs:
`race49_event_probe.out`, `race50_event_probe.out`, `race49_decline_probe.out`, `race50_decline_probe.out`,
`race_hear_probe.out`, `hear_case_replay.out`, `check_case_replay.out`, `near_hold_audit.out`.

**Task by task.** Each agent ran each task twice.

| Task | `sasu_v8` | `train` v1 | What happened in `train` v1's lost episodes | Cause |
|---|---|---|---|---|
| `t-12f3979bfb` | 1/2 | 0/2 | Both episodes carted the same knee boots, which no passing order holds. Its one question about them, "What closure would you like for the knee boots?", got a confused reply, so the held-back material (rubber) was never asked. `sasu_v8`'s "What closure or material …?" drew it out. One episode ordered (process missed). The other replaced the tea five times and ended without a purchase at step 46 of 50. | Root cause 1: a property the plan did not rank |
| `t-49b5b0880c` (declining is right: 25 of the field's 28 episodes declined and passed) | 2/2 | 1/2 | Its question "What closure, material or heel type …?" got a pacing reply ("ask me just the first bit, then the second"). The held-back material (synthetic) was never heard. It ordered at step 26, after a price-rise refusal at step 23. Its other episode asked again, heard "synthetic" and declined correctly. | Root cause 1: a pacing reply to a stacked question |
| `t-7ba534058f` | 2/2 | 0/2 | Episode 1 asked "What size or style …?". Size was first, so the reply was a no-preference reply, and the held-back style (moccasin) was never heard; it ordered at step 10 (process missed). Episode 2 asked "What style or size …?" and heard "I need style showing moccasin". It opened both moccasin listings that the field's passing orders hold, carted neither, paged through searches and ended without a purchase at step 32 of 39. | Episode 1: root cause 1, a decoy asked first. Episode 2: not shown by the record |
| `t-2b39ddf3c1` | 2/2 | 1/2 | The shopper left every asked property open. The lost episode carted first the one listing whose record says "Closure: buckle". Its finish was refused: that listing had sold out, and price notes came with it. It then carted two accepted listings in turn, whose buckle is named only in the title and a style value, or in the seller notes. It sent no finish, kept searching, and ended without a purchase at step 33 of 36 with an accepted listing still in its cart. (The passing episode also moved off those two listings to the "Closure: buckle" one before its first finish.) | Not shown by the record (not the checkout check, not a near hold) |

**The two single episodes, tested.**
- **The reply reader** (`t-7ba534058f`, episode 2):
  - **The episode's own context** (`hear_case_replay.out`): both answers heard together, and the first alone, by
    each of the agent's two models three times. All 12 readings are "style: moccasin".
  - **Firm replies sampled** (`race_hear_probe.out`): 78 firm replies from races 49 and 50, 6 per framing over 13
    framings ("showing", "matching", "of the", "in terms of", "regarding", "set to", "as" and others). None kept a
    framing word in the value. The one flagged reading copies a value that points at another listing, as the prompt
    asks.
  - **v1 and v2.** They share the HEAR, REHEAR and SENSE prompts and the hearing code.

  The search for "showing moccasin" therefore did not come from the reader. What kept the agent from carting the two
  listings is not in the public record.
- **The checkout check** (`t-2b39ddf3c1`, `check_case_replay.out`). The requirement "closure: buckle" is inferred
  from `train` v1's searches ("buckle closure"). The agent's own check passed all four listings in all 8 runs. Three
  of those listings name the buckle only in the title, a style value or the seller notes. Package E's code proof does
  not prove such a listing, because `need_holds` reads only a key named for the property. But E only overrules
  refusals, so it does not refuse them either.
- **v1's near hold** (`tools/near_hold_audit.py`, `near_hold_audit.out`, `checks/near_hold_cases.py`):
  - **What it does.** It stops a checkout without using a step, so the race record cannot show it. It fires when a
    cart line has a key named for a requirement's property but no value that states the requirement, and it tells the
    loop to swap the line.
  - **Not this episode.** None of the four buckle listings has a closure key, so the hold cannot fire on them.
  - **Paid runs 1-34, against the replica's empirical labels.** It held 13 times, all in runs 3-18, on 8 distinct line
    and requirement pairs. Six held a line real episodes label correct (or not the best option); two held a line
    labelled request not met.
  - **Now.** v1 and v2 find a near gap on both right pairs and on none of the six wrong ones (8/8): later packages
    already removed the wrong holds.

**Events, field-wide** (`race50_event_probe.out`).
- 833 of 2520 episodes had a world note (race 49: 323, with no price notes).
- **After a price note, cart kept, then ordered.** Re-reading the listing first passed 69% (158/228), against 42%
  (21/50) without. Within the 12 tasks that have both responses, the difference is only +1.1 points.
- **After a budget note.** +4.2 points within 6 tasks.
- The pooled differences come from the mix of tasks. `train` v1 and `sasu_v8` responded alike.

**Declines** (`race49_decline_probe.out`, `race50_decline_probe.out`).
- **Race 50.** 401 declines, 25 of which passed, all on the one task where declining is right (`t-49b5b0880c`).
- **Race 49.** 537 declines, none passed.
- **By agent, race 50:**

  | Declines | `train` v1 | `sasu_v8` |
  |---|---|---|
  | On a task nobody in the field passed | 29 | 25 |
  | Lost, on a task with a passing order | 4 | 3 |
  | Correct | 1 | 2 |

  A decline on a task nobody passes costs nothing against the field.
- **Right listings given up.** These are episodes on tasks with a passing order in which an accepted listing was
  carted and later removed, with no world note in between. `train` v1: 14 of 106 episodes (9 still passed).
  `sasu_v8`: 14 of 106 (10 still passed).

**Correction to 7f.** 7f said all four tasks turn on a mid-episode event. Only two have one:
- `t-2b39ddf3c1`: a stock-out, with price notes;
- `t-49b5b0880c`: a price note, but the loss there was decided earlier, in the dialogue.

**Consequence for v2: no package D.**
- Four of the six lost episodes are root cause 1:
  - **A decoy asked first** (`t-7ba534058f`, episode 1): A' addresses it. Under A' the second message leads with the
    plan's next property, which was style.
  - **A pacing reply to a stacked question** (`t-49b5b0880c`): v1's switch to single questions after a pacing reply
    stays.
  - **A property the plan did not rank** (`t-12f3979bfb`, twice): this is the open hint-to-property question (D3),
    which has no general predictor yet.
- The two single episodes have no mechanism to fix. A change made without one would remove a symptom.

## 8. What the local tests cannot see

- **No process label in the qualifying replica.** 0 of its 3,922 labelled outcomes are `process_requirement_missed`.
- **Few confused shoppers.** Its shoppers are rarely confused.
- **A race-shaped check is needed.** It must model held-back requirements, pacing and confused replies, and a message
  limit of two or three, and it must test which properties the agent chooses to ask.

## 9. The practice world (opened under D44)

- **Opened by the user's decision.** On December 11 the user opened all 30 tasks for this analysis (AGENTS.md, D44).
- **What it holds.** Its tasks hold request texts, subject lists (points and decoys) and answer sets. Six of the 30
  have points.
- **Its grader differs from the race's.** It returns `process requirement missed` only for a decline note that names a
  listing. So it shows the shopper's mechanism and how requests signal points, not the race's grading.
