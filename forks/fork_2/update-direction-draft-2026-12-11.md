# fork_2: direction of the next update (draft)

**Status.** Draft for the user, written on December 11, 2026, about 07:30 UTC. Nothing is built from it.

**The principle (binding).** The user's words: "Updating to fit an environment that changes with every race can never
raise performance. Examine what our miner's weaknesses are and where their root causes arise, and remove the
defects." (translated)

So, for this and every later update:
- **What counts as a weakness.** A weakness of our miner shows in **two or more worlds**: different races, the
  qualifying replica, the practice world. A rule whose sign differs by race is world-fitting and is not built (for
  example, stacking questions in several-item tasks: +4.8 points in race 50, -3.1 in race 49).
- **Ground truth.** Each weakness is measured against ground truth that does not depend on one race:
  - the practice world's points, requests and answer sets (D44);
  - the replica's empirical labels;
  - controlled within-task comparisons.
- **The fix.** A package removes the cause in our code: the stage and the wrong assumption. It does not remove the
  symptom on the tasks that showed it.

**Baseline.** v3 (`agent_v3.py`, `d16586b8…`), the submission candidate.

## 1. Where our miner loses, in every world

**Race 50, `train` v0 (180 episodes, 61 passed).**

| Loss | Episodes |
|---|---|
| Process missed | 69 |
| Declined | 33 (29 on tasks nobody passed) |
| Not the best option | 12 |
| Request not met (orders) | 4 |
| Needs not found | 1 |

**Process misses, by the held-back requirement that was missed.** These are requirements other agents drew out of
the same task. Missed: `train` v0 race 50, 64; `sasu_v8` race 50, 55; `sasu_v8` race 49, 62.

| Stage | `train` v0, race 50 | `sasu_v8`, race 50 | `sasu_v8`, race 49 |
|---|---|---|---|
| **Never asked** | **38 (59%)** | 26 (47%) | **41 (66%)** |
| Asked later in a stacked question | 14 | 20 | 3 |
| Asked; the reply was confused or pacing | 6 | 6 | 17 |
| Asked first or alone, still missed | 6 | 3 | 1 |

Of `train` v0's 38 never-asked requirements, 36 shared no word with any property it asked, so they were not
synonyms. Examples:
- it missed "size" while asking "shape, speed, toe shape";
- it missed "material" while asking "speed" and "tea type".

**The replica, fork_2 runs 19-38 (300 single goals, 48 four-goal baskets).**
- **Baskets.** Goals were lost mostly to `needs_not_found` (31): a held-back requirement not drawn out.
- **Single goals,** lost 26 of 300:
  - request not met 12, of which 5 on `t-fc0b16b797` (decline is correct, the agent ordered), 3-4 on `t-3254025544`
    (a cola listing that states no pack type was ordered for "pack type: one can") and 3 on `t-a9bf915ffc`;
  - needs not found 8, of which 6 on the cola task `t-6fd2a792df`;
  - not the best option 4.

**Reply quality, race 50, all messages.** Confused replies: `train` v0 18%, `sasu_v8` 15%, the field 14%.

## 2. The weaknesses and what causes them

Ranked by measured loss. Each row gives the cause to establish before any package.

| # | Weakness (stage) | Evidence in 2+ worlds | Root cause to establish | Ground truth for the measurement |
|---|---|---|---|---|
| **W1** | **The held-back property is never asked** (the plan's choice of properties) | 59-66% of missed requirements in races 49 and 50; `needs_not_found` dominates the replica baskets | Which of these: (a) the request's hint sentence is not read as pointing at a property; (b) it is read but mapped to the wrong property; (c) the right property is ranked below store keys; (d) the property is outside the vocabulary the plan sees (keys of the listings read). The effect is sharpest in several-item tasks, where each item gets one question, so the point must be ranked first. | The practice world: 30 requests, each with its subject list (points and decoys) and the store. Run the agent's own brief and plan on all 30 (paid, about $0.3; the planner probe covered 13) and record each point's rank and which of (a)-(d) failed. The replica's 7 tasks with hidden needs. |
| **W2** | **Our questions draw more confused replies than the field** (question wording) | Race 50: 18% against the field's 14%. Race 48 (H1b): raw-key wording +1.5 points of confused first replies. run33's questions include "packaging type or organic", "style or set pieces" and "fa general styles". | The labels come from store keys and plan text, not from plain property names. Values or vague words sit in the property slot (F11; package C was never measured alone). | The practice world's subject names, which are what the shopper's classifier is asked about: compare our question labels with them on the 30 tasks. Within-task confused rates in races 48-50, by whether the label is a plain property name. |
| **W3** | **A listing that does not state a required value is ordered** (the pick and its proof) | Replica: the two cola tasks were lost in 9 of 22 task-runs, 8 of them on the same listing `p-49ac068a9d5b` (no pack type); `t-fc0b16b797` 5 times. Race 50: 4 request-not-met orders. | The checkout check passes a listing that states nothing for the requirement ("a requirement no record addresses" should refuse). The code's holds fire only when a key named for the property exists. Nothing prefers a listing that states the value over one that is silent. | The replica's empirical labels per listing; the runs' traces (check verdict, holds, the alternatives read) for every such order. |
| **W4** | **Under a cheapest pick, a dearer acceptable listing is ordered** (the pick) | Race 50: 12 not-best (6 after a price note on the first carted listing); replica: 4 (`t-32cbbe307e`, `t-b47de9595e`) | The cart is committed before the comparison is complete. The cheaper hunt and the check's "better" do not cover the listings the search showed. | Replica traces: for each not-best order, was the cheaper accepted listing among the rows read before the order? Yes means a comparison defect; no means a search defect. |
| **W5** | **Requirements stated in the request are misread or dropped** (request reading) | The budget scope read as a total (F: 2 of 72 readings; run38 basket 2 declined on it); a basket's "pack type: large serve pack" dropped (run38); "speed: quick" invented (fixed by H) | One model reading with no completeness check against the request's sentences | The practice world's 30 request texts and answer sets: the brief's recall and precision of stated requirements, on the probe of W1 |
| **W6** | **Tools with nested schemas** (robustness) | Unmeasured. `_shape` has no `$ref`, `anyOf` or `oneOf` handling. Both X engines lost almost every world whose tool parameters were not flat. | The schema shaper assumes flat or simple arrays | D43's held-out interface set, run by someone who does not build fork_2 (Wesley or the coordinator) |

**Not weaknesses of the miner (world-dependent or field-wide, no package):**
- stacking in several-item tasks (opposite signs in races 49 and 50);
- item names with "or" (race 47-48 effect not repeated in 49-50);
- the not-best grade after a price note when the cheapest listing was not carted first;
- declines on tasks nobody passes;
- several-item tasks where points outnumber messages. The shopper reveals at most one subject per message, so no
  agent can draw them all out.

## 3. Order of work

1. **W1 first.** It is the largest loss in every world.
   - The analysis is the practice-world plan audit, about $0.3 of the $0.77 left in D-F2-1.
   - A package follows only for a cause that (a)-(d) identifies and that the audit shows on several tasks. Example: if
     the hinted property is detected but ranked below store keys, the general change is the ranking rule. It is
     never a property list.
2. **W3 and W4.** These are offline analyses of the replica traces already recorded, with no cost. They use
   general rules: a stated value beats silence; no cart commitment before the pick rule's comparison.
3. **W2.** An offline audit of question labels against the practice world's subject names. Package C is measured on
   its own.
4. **W5.** It is measured inside W1's probe, from the same recordings.
5. **W6.** It is asked of Wesley or the coordinator under D43.

**Gates for any package.**
- It shows its effect in two or more worlds: the practice world, the replica, and races 49 and 50 by within-task
  comparison.
- No regression on the existing checks.
- The paid guards, read against several runs (single runs vary by about 1.5 tasks in 30), not one.

## 4. Open

- **The race 51 decision on v3.** It is separate from this direction. Race 51 itself (if v3 runs) is a third world
  for W1-W4.
- **The budget.** W1's probe needs about $0.3; the rest is offline.
