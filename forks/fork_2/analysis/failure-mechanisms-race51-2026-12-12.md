# fork_2: failure mechanisms in race 51, with races 49 and 50 (December 12, 2026)

Prepared from Kevin's builder session. No paid call.

**The instruction.** The user asked whether comparison alone can reveal a root cause, then asked: "Collect race 51's
public feedback and start the failure-mechanism analysis" (both translated).

**The method.**
- A comparison of scores shows where and how much. It does not show why.
- Each failed run is therefore traced to the first decision that parts from a run that passed the same task.
- The false assumption behind that decision is then named.
- A mechanism becomes an update target only if it recurs in two or more races (worlds) and is not specific to one
  task. Comparison with the source and the field is then the acceptance test, not the diagnosis.
- The source's own failures are traced the same way.

**Data.** The public feedback for 24 race-51 agents was collected on December 12: 4,320 runs. It is stored outside
the repository, as are the race-49 (13 agents) and race-50 (14 agents) harvests. Request texts are not public, so
every test compares what runs did, heard and bought.

**Tools** (in [`tools/`](tools/); all run with `python3 -I` on a harvest directory):

| Tool | What it does |
|---|---|
| [`shopper_replies.py`](tools/shopper_replies.py) | Classes shopper replies without depending on the race's dialect (section 1) |
| [`field_divergence.py`](tools/field_divergence.py) | Gives each failed run its first stage of divergence from the runs that passed the task, anywhere in the field |
| [`first_divergence.py`](tools/first_divergence.py) | Prints two agents' runs of the same tasks as condensed timelines (search, view, message and reply, cart, end) |
| [`outcome_noise.py`](tools/outcome_noise.py) | Run-to-run and agent-to-agent disagreement, from item results alone |
| [`repeat_messages.py`](tools/repeat_messages.py) | Whether identical messages on a task get the same reply class |
| [`us_money_note.py`](tools/us_money_note.py) | Store notes stating money with "US", and later "US" searches |
| [`task_shape.py`](tools/task_shape.py) | Tasks and the field's pass rate by shape (one item or several) |
| [`confusion_signal.py`](tools/confusion_signal.py) | Replies by task shape and by whether the question named a held-back property; what follows a confused reply |
| [`confusion_by_task.py`](tools/confusion_by_task.py), [`confusion_by_form.py`](tools/confusion_by_form.py) | Reply classes by task group, and confused replies by message form |
| [`two_points.py`](tools/two_points.py) | Replies to questions naming one held-back property against two or more |
| [`question_width.py`](tools/question_width.py), [`properties_per_run.py`](tools/properties_per_run.py), [`width_within_task.py`](tools/width_within_task.py) | Single against stacked questions: share per agent, replies, distinct properties per run, and a within-task comparison |
| [`message_yield.py`](tools/message_yield.py) | What each message bought, by question width and by agent; messages left unsent |
| [`decline_probe.py`](tools/decline_probe.py) (existing) | Declines, and how far a declining run got with an accepted listing |
| [`failure_mechanisms.py`](tools/failure_mechanisms.py), [`coverage_lever.py`](tools/coverage_lever.py) | First drafts with phrase-list reply classes, kept for the record; superseded by the tools above |

Outputs are the `race49_*.out`, `race50_*.out`, `race51_*.out` and `races49-51_*.out` files of this folder
(December 12), and `race51_field_rows.jsonl` (one row per failed run of the agents named).

## 1. A measurement correction: race 51's shopper dialect

The earlier tools class a shopper reply with phrase lists written for races 48-50. Race 51's shopper speaks a new
dialect.

- In a sample, the lists classed 853 of 1,130 race-51 replies as "other". Many of those are stated requirements:
  - "I'm afraid I'll only look at material of the clothes hangers when it reads wood"
  - "Please keep to at least 34.93 cm where depth of the bookshelves and wall shelves is concerned"
- The lists caught about 40% of the stated requirements, so the held-back requirements were undercounted.

**The dialect-free reader** (`shopper_replies.py`) uses the race's structure instead:
- **Generic replies.** No-preference, pacing, confused and acknowledgement replies come from fixed pools, so the same
  text recurs across many tasks.
  - Of 356 distinct race-51 replies in a partial harvest, 65 appear in five or more tasks.
  - 280 appear in one task only.
- **Stated requirements.** A stated requirement carries the task's own property and value.
  - A reply that appears in fewer than five tasks and names a property is a stated requirement.
  - So is one with the form "<property> of the <item>".

Every race-51 figure below uses this reader. The race-49 and race-50 stage tables were rerun with it.

**The agent itself is not exposed to this.** fork_2 reads shopper replies with a model call (the `HEAR` prompt), not
with phrase lists. The dialect problem was in the measurement only.

## 2. Race 51 at a glance, and why a score comparison cannot name a cause

**Outcomes** (item results; [`race51_outcome_noise.out`](race51_outcome_noise.out)):
- **The field.** Apart from `train` and Meridian (16%), the 24 agents passed 23-32% of their 180 runs.
- **`sasu_v8`** passed 50 runs (27.78%). **`train` v2** (fork_2 v8) passed 39 (21.67%).
- **The shared validator.** On Crucible, the one validator both ran on, `train` passed 22 of 90 and `sasu_v8` 27.
  - 19 tasks passed for both, 60 failed for both.
  - 8 passed only for `sasu_v8` and 3 only for `train`: sign-test p = 0.23.
- **`train`'s other run** was on tao.bot during the credit outage (17 of 90).

**The noise floor.**
- **Two agents.** Two agents on one validator differ on a median of 13 of 90 tasks (range 4-22, 201 pairs).
- **One agent.** An agent's own two runs of a task differ on 4-15 tasks.
- **`train` against `sasu_v8`.** Their 11 differing tasks are below the median; only the 8-to-3 split carries
  signal, and weakly.

A score comparison therefore locates a gap; it cannot attribute it. The rest of this note traces runs.

## 3. Where failed runs part from passing runs

**The stages.** `field_divergence.py` compares every failed run with every run in the field that passed the same task.
It then assigns the first stage in time where the failed run differs:
- **dialogue:** missed a held-back property that most passing runs heard;
- **ending:** declined where passing runs bought;
- **choice:** ordered a different listing;
- **same order:** the order matched a passing run's.

Tasks no run passed form their own group.

**Failed runs by first stage** (`race49_field_divergence.out`, `race50_field_divergence.out`,
`race51_field_divergence*.out`):

| Race, agent | Failed | No run passed | Dialogue (held-back property never asked) | Ending | Choice | Same order |
|---|---|---|---|---|---|---|
| 49 `sasu_v8` | 135 | 104 | 23 (16) | 5 | 2 | 1 |
| 50 `train` v1 | 119 | 72 | 30 (18) | 3 | 9 | 5 |
| 50 `sasu_v8` | 112 | 72 | 27 (12) | 2 | 7 | 4 |
| 50 Curlew2 | 99 | 72 | 23 (12) | 0 | 2 | 2 |
| 50 Star | 112 | 72 | 25 (25) | 3 | 9 | 3 |
| 51 `train` v2 | 141 | 78 | 30 (23) | 15 | 16 | 2 |
| 51 `sasu_v8` | 130 | 78 | 26 (16) | 16 | 10 | 0 |
| 51 Star | 132 | 78 | 30 (27) | 11 | 13 | 0 |
| 51 `train` v2, Crucible only | 68 | 39 | 18 (13) | 7 | 4 | 0 |
| 51 `sasu_v8`, Crucible only | 63 | 39 | 11 (7) | 7 | 6 | 0 |

**Two readings.**
- **The field-wide wall.** Most failures of every agent are on tasks no run in the field passed: 104 of 135 for
  `sasu_v8` in race 49, 72 of 112 in race 50 and 78 of 130 in race 51. This is section 4.
- **The repeated excess.** On tasks the field can pass, `train`'s excess over `sasu_v8` repeats in one place: a
  held-back property the passing runs heard and `train` never asked.
  - Race 50: +6.
  - Race 51: +7, of which +6 on the shared validator.
- **Part of it is offset.** Stacked questions lose held-back properties another way: a subject listed earlier in the
  same question takes the reply. Counting every dialogue-stage failure, `train`'s net excess over `sasu_v8` is:
  - Race 50: +3.
  - Race 51: +4.
  - Race 51, shared validator: +7.

  Section 5 covers this.

## 4. Field-wide mechanism: several-item tasks, where a confused reply means "nothing I hold"

**The wall is the several-item tasks** ([`races49-51_task_shape.out`](races49-51_task_shape.out)):

| Race | One-item tasks: field pass rate | Several-item tasks: field pass rate | Tasks no run passed (several-item / one-item) |
|---|---|---|---|
| 49 | 48% | 9% | 47 / 5 |
| 50 | 66% | 12% | 33 / 3 |
| 51 | 51% | 15% | 38 / 1 |

**The confused reply is the several-item tasks' "no preference"** (`race49_confusion_signal.out`,
`race50_confusion_signal.out`, `race51_confusion_signal.out`). The table covers questions that named none of the
task's held-back properties:

| Race | One-item tasks | Several-item tasks |
|---|---|---|
| 49 | no preference 55%, confused 4% | confused 50%, no preference 11% |
| 50 | no preference 87%, confused 0% | confused 68%, no preference 20% |
| 51 | no preference 92%, confused 0% | confused 82%, no preference 1% |

**The wording does not decide it:**
- **One-item tasks.** Every agent's confused share there is 0-3% (`race50_question_width.out`, `race51_question_width.out`,
  `race49_question_width.out`).
- **Repeated messages.** Identical messages on the same task got the same reply class in most repeated groups
  (`race49_repeat_messages.out`, `race50_repeat_messages.out`, `race51_repeat_messages.out`):

  | Race | Groups with the same reply class |
  |---|---|
  | 50 | 1,152 of 1,176 (98%) |
  | 51 | 1,503 of 1,651 (91%) |
  | 49 | 817 of 1,085 (75%) |
- **Message form.** Neither the question's width, its length nor example values move the confused share far
  (`race49_confusion_by_form.out`).
- **The practice-world code** (read as text under D44). The confused pool is the reply when the shopper's classifiers
  produce no usable label. Race worlds also have reply paths the practice code lacks (pacing), so the race's exact
  rule cannot be read from it.

**What this means.**
- **The signal.** In a several-item task, a confused reply mostly says that the question named none of the shopper's
  subjects, not that it needs plainer words.
- **Asking again.** Re-asking the same property after a confused reply drew out a requirement in 14% (race 50) and
  24% (race 51). New properties drew out one in 22% and 15%. Some confused replies therefore also follow a question
  that named a subject: in race 51, 34% of several-item questions that named a held-back property got one.
- **The field is short of subjects.**
  - Agents send 2-3 messages per run.
  - In several-item tasks of race 51, 82% of the questions that named no held-back property got a confused reply.
  - In 13 tasks of race 51 no run passed and no run drew out any requirement; 71% of the replies there were confused
    ([`race51_confusion_by_task.out`](race51_confusion_by_task.out)).

**Status.** The mechanism is world-independent (races 49, 50 and 51). It explains the field's ceiling rather than a
fork_2 regression. No package is proposed yet: what the few passing several-item runs did differently is the next
analysis (section 9).

## 5. fork_2-specific mechanism: one property per question in several-item tasks (P-D)

**The decision.**
- `list_now` returns a width of 1 when a task has several items and coverage is short (`agent_v8.py:7880-7882`). This
  is P-D: present in v0-v11, absent from the source.
- `train` therefore asked single-property questions:

| | Single-property share of questions in several-item tasks |
|---|---|
| `train`, race 50 | 89% |
| `train`, race 51 | 89% |
| Most other agents, races 50 and 51 | 7-29% |
| Star, races 50 and 51 | 100% |

**What it costs** ([`race50_properties_per_run.out`](race50_properties_per_run.out),
[`race51_properties_per_run.out`](race51_properties_per_run.out)). Distinct properties asked per run:

| | One-item tasks | Several-item tasks |
|---|---|---|
| `train` v1, race 50 | 6.12 | **3.46** |
| `sasu_v8`, race 50 | 5.87 | 5.60 |
| `train` v2, race 51 | 6.05 | **2.70** |
| `sasu_v8`, race 51 | 6.11 | 4.98 |
| Star, race 50 / 51 | 4.87 / 4.55 | 2.74 / 2.35 |

- **Replies.** In several-item tasks of race 51, `train`'s single questions got confused replies in 79%; `sasu_v8`'s
  stacked questions got them in 65%.
- **Coverage.** A single question tests one property, so the held-back property is never reached more often.
  - The "never asked" excess in section 3 is +6 in race 50 and +7 in race 51.
  - The one-item rows are equal, which locates the cost where P-D acts.
  - Star, the other agent that asks single questions, shows the same shift: 25 and 27 never-asked dialogue failures.
- **The net is smaller.** Stacked questions lose some held-back properties to an earlier subject in the same
  question, so the net dialogue excess is +3 (race 50) and +4 (race 51). Star passed as many runs as `sasu_v8` in race
  50 (68).

**The false assumption.** When messages are short, one message per item covers more items, and a single question is
answered more clearly. In several-item race tasks, a question naming no subject is spent either way. A single
question names fewer candidate subjects per message.

**The counterfactual, from the field** ([`races49-51_width_within_task.out`](races49-51_width_within_task.out)).
Within several-item tasks, runs that asked mostly single questions are compared with runs that asked mostly stacked
ones on the same task:

| Race | Tasks | Held-back properties heard (single minus stacked) | Passed (single minus stacked) |
|---|---|---|---|
| 49 | 34 | +1% | +4 points |
| 50 | 38 | -20% | -6 points |
| 51 | 39 | -8% | -2 points |

**Status.**
- **Confirmed as a fork_2 defect in two races (50 and 51)**, with no gain in race 49. This agrees with the v11
  assessment's first recommendation (remove P-D).
- **The expected gain is small**, a few runs per race. P-D does not explain the field-wide wall.

**Matched cases on the shared validator** ([`race51_first_divergence_common.out`](race51_first_divergence_common.out)):
- **`t-41307896fc`.** "What style would you like for the workwear & suits?" and "What material would you like for the
  food containers?" both got confused replies. The held-back packaging type was never asked. `sasu_v8` reached it
  with "What packaging or warranty type …".
- **`t-bf5645d595`** (two messages). "What size would you like for the bed sheets?" got a confused reply. `sasu_v8`
  asked "color or material" for the hangers, got a pacing reply, asked "color" alone, and heard "walnut".
- **`t-36bbeb0166`** (two messages). `train` spent its first on "What patterned would you like for the floor mats"
  (confused). Its second message is in section 7. `sasu_v8` drew out the stabilizer type as in `t-bf5645d595`.

## 6. Endings: declines are shared with the source

- **Race 51 declines.** 1,215 of 4,320 runs declined; 85 of those were right
  ([`race51_decline_probe.out`](race51_decline_probe.out)).
- **`train` and `sasu_v8`.** Each lost 20 declines on tasks with a passing order, and 36-37 on tasks nobody passed.
- **First stage.** By time order, the ending stage holds 15 failures for `train` and 16 for `sasu_v8` (Crucible:
  7 and 7).
  - The largest part is "accepted listing never shown": 6 and 8.
  - That is a search failure the source shares.
- **One case of the v8 veto.** In `t-908d998fcc` both agents tried to decline, and the refusal observation relaxed the
  colour requirement.
  - `sasu_v8` then carted a listing and bought.
  - `train` carted one and declined again.

  This fits the `ruled_out` / `late_ruled_decline` path the v11 assessment found. It is one case here, so it is not
  counted as race evidence.
- **The outage.** On the tao.bot run:
  - `train`'s losing declines ended sooner: median 28 steps (minimum 13), against 33 (minimum 31) on Crucible.
  - The run had 12 choice-stage failures, against 4 on Crucible.

  Both fit degraded inference, not a design mechanism.

## 7. Observed once, not taken as targets

- **`sasu_v8` (and brindle_v9), `t-a5f4ca068d`.**
  - A mid-episode budget note said "868 cents, US and no more".
  - Both agents then searched for "US movement" watches and declined; Turnstone42 bought the carted listing and
    passed.
  - In race 51, 22 runs on this task searched "US" after the note (`train` once); no other task had one.
  - Races 49 and 50 have such notes in 22-44 runs per agent and no "US" search after them
    (`race49_us_money_note.out`, `race50_us_money_note.out`, `race51_us_money_note.out`).
  - It is one task in one race, so it is a single-task misreading.
- **`train`'s non-question messages.** 12 of its 453 race-51 messages were statements or offers. Examples:
  - "For the wobble on the lanes, the part you need is a stabilizer, the kind you fit under the car."
  - "Shall I show you the clothes hangers that measure at least 16.7 inches across?"

  Seven of the 12 got confused replies. They come from request duties (advise, show) and `sasu_v8` sent three. The
  count is too small to be a mechanism.

## 8. The 11 matched tasks on the shared validator

| Task | Won by | First divergence |
|---|---|---|
| `t-36bbeb0166` | `sasu_v8` | Dialogue: `train` asked the wrong item and then sent a statement; held-back "type" never asked |
| `t-3b44b6a7d6` | `sasu_v8` | Dialogue: `train` put depth after width (a decoy) in its last stack; `sasu_v8` put it after a non-subject |
| `t-3d691c0a0b` | `sasu_v8` | Dialogue: age group never asked (`train` then declined) |
| `t-41307896fc` | `sasu_v8` | Dialogue: P-D single questions confused; packaging type never asked |
| `t-bf5645d595` | `sasu_v8` | Dialogue: P-D single question confused, then an offer message |
| `t-e0bc813fa3` | `sasu_v8` | Dialogue: `train` led with two decoys; collar type came in a stack on the last message (pacing reply) |
| `t-908d998fcc` | `sasu_v8` | Ending: after the refusal note relaxed colour, `train` declined again |
| `t-52f68bb8ca` | `sasu_v8` | Choice: nothing drawn out by either; `train` rebuilt the cart six times in 121 steps and bought another mat |
| `t-b6ef554be8` | `train` | Dialogue: `sasu_v8` put water resistance after strap material (a point) in one stack |
| `t-255250c2cf` | `train` | Choice: after a stock-out, the two re-picked different rings |
| `t-fe02ea0df3` | `train` | Choice: every message confused for both; different picks |

Six of the eight `sasu_v8` wins turn on the dialogue, and three of those on P-D or the order of properties within a
question. Two of the three `train` wins are choices after nothing was drawn out.

## 9. Conclusions and next steps

**Answer to the question.** Comparison located the gap. Tracing named its parts:
- **One fork_2 defect seen in two races:** P-D, which costs coverage of held-back properties in several-item tasks.
  Its net cost is a few runs per race.
- **The race-51 outage.**
- **Small single cases.**

The rest of the gap is noise. The much larger loss, for every agent, is the several-item wall.

**Next analyses (no paid call):**
1. **What the passing several-item runs did.** In races 49-51, take the passing runs on several-item tasks with a
   held-back requirement. Check which property they asked first, whether they named the item in the shopper's
   category words, how they spread messages over items, and what they did after a confused reply.
2. **The ending stage's search failures.** Accepted listings never shown: which queries passing runs used.
3. **The `t-908d998fcc` pattern** (a relaxation note on a refusal, then a second refusal): count it in races 49-51
   before it becomes a target.

**For the update plan.**
- Removing P-D is supported (sections 3 and 5).
- No other fork_2-specific defect is confirmed by race data yet.
- The decision on the scope of the next version stays with the user.
