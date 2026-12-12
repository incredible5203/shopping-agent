# fork_2 after v3: the deferred candidates, measured (December 11, 2026)

**Context.**
- v3 (`agent_v3.py`, `d16586b8…`) was frozen as the submission candidate at the user's instruction: "The adjudication
  is accepted. Freeze v3 to make the submission candidate, and continue the update." (translated)
- This note measures the candidates the [agent_v3 plan](../update-plan-agent-v3-2026-12-11.md) deferred (section 5),
  under the same method: root causes, tested within tasks, in both race worlds.

**Data.** Races 49 and 50, harvested public feedback (outside the repository). Nothing downloaded is executed.

## 1. Questions in several-item tasks (Wesley's F8, the dialogue part)

**Tools.** `tools/several_items_probe.py` (`race49_several_items_probe.out`, `race50_several_items_probe.out`) and
`tools/cover_depth_probe.py` (`race49_cover_depth_probe.out`, `race50_cover_depth_probe.out`).

**When the shopper asks for one question at a time.** The pacing forms of both races are covered.

| Properties in the message | Race 49 | Race 50 |
|---|---|---|
| 1 | 2.3% | 0.9% |
| 2 | 16.6% | 10.5% |
| 3 | 22.2% | 10.7% |
| 4 | 58.3% | 11.6% |
| 5 or more | 35.1% | 14.4% |

Both worlds send pacing replies to stacked messages. Race 49 sends more of them, and more as width grows.

**`train` v0 against `sasu_v8`, race 50, the same 49 several-item tasks (98 episodes each).**

| | `sasu_v8` | `train` v0 |
|---|---|---|
| Passed | 14.3% | 9.2% |
| Process missed | 48.0% | 54.1% |
| Properties asked per episode | 6.35 | 3.59 |
| Items asked per episode | 2.46 | 2.61 |
| Message shape | one item, 2-3 properties | one item, 1 property |

**Coverage against depth, within tasks.** The baseline is v3's policy: all items asked, one property each.

| Cell | Race 49 | Race 50 |
|---|---|---|
| All items, stacked | passed -3.1, process missed +9.1 (37 tasks) | passed +4.8, process missed -0.3 (47 tasks) |
| Some items, stacked | passed -2.9, process missed +15.3 (10 tasks) | passed +1.1, process missed -4.5 (27 tasks) |
| Some items, one property each | passed -6.8, process missed +1.3 (32 tasks) | passed -6.8, process missed +5.1 (39 tasks) |

**Reading.**
- **Covering every item pays in both races.** Some items asked, one property each, is 6.8 points below in both.
  v1 to v3 already cover every item (P-D).
- **Whether to stack properties per item depends on the world.**
  - It is better in race 50, which matches `sasu_v8`'s lead over `train` v0 there.
  - It is worse in race 49, where pacing replies are frequent.
  - The episode-style comparison (`several_items_probe`) points the same way. Against single questions, stacked
    questions that drew no pacing reply gained +3.7 (race 49) and +7.2 (race 50). Stacked questions that drew one
    gained -2.0 and +0.0.
  - The next race's dialect is not known in advance.
- **No package.** A policy that stacks and switches after the first pacing reply would pay one message in a
  pacing-heavy world. The two analyses do not agree on its sign in race 49. This stays the world-dependent rule it
  was in 7f.

> **Superseded (December 12; [assessment](../../../notes/review-fork2-v12-2026-12-12/assessment-kevin.md)).** "Whether to stack depends on the world" rested on splits by the pacing
> reply, a post-treatment variable.
> - **Classed by the first question,** stacking hears more held-back properties in races 50 and 51 (+11.5, +8.6) and
>   is a null in race 49.
> - **By world.** Pacing is a trait of one world per race, and no effect is detectable there.
> - **The consequence.** fork_2 v12 returned to the source's stacking (C1).

## 2. Item names with "or" in questions (Wesley's F10)

**Tool.** `tools/item_or_probe.py` (`race49_item_or_probe.out`, `race50_item_or_probe.out`). Messages about one
item, within tasks, item name with "or" against without:

| Message | Race 49 | Race 50 |
|---|---|---|
| One property | pacing -2.3, confused +8.5 (8 tasks) | pacing +0.9, confused -20.8 (20 tasks) |
| Stacked | pacing +21.4, confused -0.8 (8 tasks) | pacing -10.9, confused -9.4 (20 tasks) |

**Reading.**
- The race 47-48 result (+2.2 and +4.8 points of confused or pacing replies) does not repeat.
- In race 50 the item names with "or" drew fewer confused replies, and race 49 has eight tasks with both forms.
- **No package.** The replica's shopper still counts "or" as another property, so basket guards read with that
  artefact in mind (Wesley's F10).

## 3. What is left

| Candidate | State |
|---|---|
| Plain property names in questions (F11, package C) | Not measured alone yet. Race 48 put the cost of raw-key wording at +1.5 points of confused first replies. |
| Not-the-best-option after a price note | Not measurable: whether a race request asked for the cheapest is not public. |
| `train` v0's 12 race-50 process misses with every held-back requirement heard | **Explained** (section 4). |
| Hint to property (D3) | No general predictor found (section 7c). |

## 4. The 12 process misses with "every held-back requirement heard" (section 7f), explained

The 12 episodes cover 9 tasks: `t-4cdbfd0fa3`, `t-18b94e7da4`, `t-b8ae871e0c`, `t-d1e73b0d2c`, `t-dc63f5de12`,
`t-bc85d2a9be`, `t-1558ade947`, `t-f43bb61750` and one repeat. In each:
- **Several items.** The task has three or four items.
- **The whole field fails it.** The field misses on process in 13 to 28 of its 28 episodes, and in most of them in
  25 to 28.
- **Only one item's requirement was ever drawn out.** `train` v0 heard it, for example "tea type ... has to land on
  fruit" or "toe style ... square". Its questions about the other items drew confused replies, for example "What
  capacity would you like for the computer memory?" and "Could you try that another way?", in its own episodes and
  across the field.

**The cause is the detector.** `race_order_probe.py` counts as held back only a property stated to at least two
episodes. A requirement that no agent drew out is invisible to it, so these episodes were classed "heard every one".
They are the several-item whole-field failures of section 7e (42 of the 45 such tasks in race 49 are several-item),
not a defect of our line.

