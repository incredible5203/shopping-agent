# fork_2 update plan: the version after v1 (`agent_v2.py`), confirmed

**Status.** Written and confirmed at the user's instruction on December 11, 2026, about 00:40 UTC ("Freeze the
current version and confirm the plan for the next version's update", translated). It follows the
[train v2 plan](update-plan-train-v2-2026-12-10.md), whose version is now frozen.

**Builder and author.** Kevin's session.

**Version names.**
- **v1** (`agent_v1.py`, `a98e7064…`) is frozen and not submitted.
- **The user decides after race 50** whether v1 is submitted as `train` v2. Race 50 measures `train` v1.
- **This plan builds `agent_v2.py`.** Its ORO name is `train` v3 if v1 is submitted, else `train` v2.

**Scope.** Similarity stays excluded, as before. It is handled only by the gate and by the wallet and hotkey check at
submission.

## 1. Method (unchanged and binding)

Updates come from root causes (AGENTS.md "Standing development guidelines"):
- each package states the failure stage, the wrong assumption and the general change before code changes;
- passed episodes are checked for the same latent weakness;
- a change is judged on the whole task set and on store variants, never framed as "make these tasks pass";
- causes are ranked by expected race score, with qualifying as a must-pass condition.

The build rules also hold:
- the run-cost ceiling with its pre-call check, and key refusals read as the validator reads them;
- no explanatory text and no identity strings;
- under 900,000 bytes;
- no code from other lines or unpublished agents;
- version files with records;
- paid runs under D-F2-1.

## 2. Where v1 stands

| | v1 (`agent_v1.py`) | `train` v1 (`agent_v0.py`) |
|---|---|---|
| R20 replica, 30 goals | run27: 28/30, $0.0138 per episode | run22: 28/30 |
| Four-goal baskets | run28: 20/24 goals, 4 of 6 complete | run20: 15/24, 2 of 6 |
| Real qualifying | not submitted | 0.9333 (28/30 twice) |
| Race | none | race 50, completing about 01:30 UTC on December 11 |

v1 added seven packages:
1. a model decline is checked against what the code has proven;
2. stated procedures are carried out by code when the gate's model gives no answer;
3. capability ranges are read correctly;
4. a contradicted cart line is not ordered when too few steps are left;
5. a value stated under a twin key stops the silence rule;
6. a late review cannot hold a decline on a listing the code rules out;
7. a requirement stated at the choose stage is searched for.

## 3. The deep analysis: what is still short

The full evidence is in [analysis/phase0-race-process-2026-12-11.md](analysis/phase0-race-process-2026-12-11.md),
with the tool [analysis/tools/race_process_probe.py](analysis/tools/race_process_probe.py).

**F1. The race's first failure class is set by the task, for the whole field.**
- In race 49, 37 of 88 tasks had every placed order labelled `process_requirement_missed`, and 45 had 90% or more.
  Only 12 of 918 orders on those 45 tasks passed.
- The field misses at the same rate: 60-66% of placed orders for every agent, `sasu_v8` 64% (`cruz` 85%).
- So it is a step almost no agent performs, on about half of the race. No other cause comes close in size.

**F2. Rejected explanations.** These join the eight rejected in Phase 1 of the last plan:
- a listing id named in a message (3 of 1,796 orders);
- an unstated message limit (0 of 355 misses sent more messages than any passed episode);
- stacked questions (93% missed on near-universal tasks even when every message asked one thing).

**F3. The lead: requirements the shopper never stated to the agent.**
- On mixed tasks:
  - an order that heard every requirement the task's shopper states had **0%** process misses (77% passed);
  - one that heard none had **87%**.
- Paired cases on the same task show the passing agent asked the one property that drew the requirement out ("fruit
  type", "card type"), and `sasu_v8` did not.
- `needs_not_found` is only 6 of 2,340 race episodes. So in the race a missed stated requirement mostly carries the
  process label.
- It is not the whole class. On the near-universal tasks, hearing every stated requirement still missed in 89% of
  orders, and 20 of those tasks have no requirement any agent drew out. **A further duty there is unknown (U).**

**F4. Most of the message budget buys no information.**
- `sasu_v8`'s replies in race 49: confused 24%, pacing 15%, no preference 14%, a stated requirement 8%. On the
  near-universal tasks: confused 33% and pacing 18%.
- By question form, over all agents:

  | Question | Stated requirement | Pacing reply |
  |---|---|---|
  | One property | 15% | 2% |
  | Two properties | 8% | 15% |
  | Three or more | 4% | 22% |

- Confusion runs at 23-39% whatever the form.

**F5. A code defect in v1, inherited from `sasu_v8`: a confused reply counts as an answer.**
- The reply classifier has a class for pacing replies ("crowded") and explicitly excludes replies that did not follow
  the message.
- `settle` then marks every asked property done when no requirement came back. So "say that again more simply"
  removes the asked properties from the pool, exactly like "no preference".
- On race 49, after a confused reply to a property question, `sasu_v8`:
  - moved on in 64 cases;
  - had no message left in 40;
  - asked the same property again in 19.

  So 104 of 123 questions were lost. GLORY does the same (72 moved on, 7 asked again).

**F6. No local test sees the race's first class.**
- The qualifying replica has no process label (0 of 3,922 labelled outcomes) and almost no confused shopper.
- The paid replica and basket runs therefore guard qualifying-like behaviour only.

**F7. Smaller, replica-level causes left open by v1's guards.**
- **H7.** Value searches drop the item's name when they search several values.
- **H8.** The checkout check's model read a listing's variant label ("options: Black / Small (S)") as the cart line's
  size and refused a correct listing.
- **The interview still misses hidden needs** in the replica: basket 1 lost three goals in run26 and run28, and the
  cola goal was lost in run25, run27 and both basket runs.

**F8. The practice world cannot show race duties.**
- Its grader's only process check is a substitute named in a decline note.
- **Decision:** it stays sealed for the X lines. The user can reverse this.

## 4. Root causes, ranked

| Rank | Cause (stage) | Status | Wrong assumption | General change |
|---|---|---|---|---|
| **1** | **C1. A confused reply settles the questions it answered (dialogue)** | Confirmed: code reading and race 49 (104 of 123 questions lost) | A reply with no requirement means the shopper has no preference | The reply classifier gains an "unclear" class (did not follow, wants it again, simpler, other words). An unclear reply settles nothing: the asked properties stay open, the next message asks the first of them alone, in plain words, and the episode switches to one-property questions. A message is still spent. |
| **2** | **C2. Questions ask several properties at once (dialogue)** | Confirmed on race 49 (F4); qualifying effect to measure | Asking more properties per message finds more requirements | One property per question while the shopper has given no sign that wider questions work. v1 asks two properties per question (three in its last message, four once widened), and widens after an answer to two or more asked properties. The order of questions follows the requirement yield. The qualifying replica decides whether the first question may stay two-wide. |
| **3** | **C3. The asked property is not the one holding the requirement (dialogue)** | Lead: F3's paired cases; to confirm in Phase 1 | Any open property is as good a question as another | Decided in Phase 1. Candidates: properties the request hints at (v1 has hints), properties whose values split the item's candidates, and plain names instead of raw attribute keys (run27 asked "fa general styles", "mus dress styles"). |
| 4 | **U. The near-universal tasks' further duty** | Unknown | — | Phase 1 analysis on race 50 with more agents. Nothing is built until a mechanism is found. |
| 5 | H8. The checkout check's model reads a variant label as the cart line's attribute | One case (run27) | The check model reads attributes as the code does | Weigh a check refusal against `states_needs`, as packages 1 and 6 do. Built only if Phase 1 finds more cases in runs 20-28. |
| 6 | H7. Value-search queries drop the item's name | Three runs on one task | A value search without the noun finds the item's rows | Add the item's name to every value-search query. Checked against the replica's search first. |

H5 (title contradiction) stays deferred.

## 5. Phases and schedule

### Phase 0: race 50 (from about 01:30 UTC on December 11)

- Harvest race 50: `train` v1, `cruz` v2 and the same field ranks as race 49 (D-F2-2, public GETs, no cost).
- Re-run `race_process_probe.py` with `--follow train sasu_v8 cruz`. Confirm F1, F3, F4 and F5 on `train` v1's own
  episodes, and record its race profile beside `sasu_v8`'s.
- Hand the race-50 profile to the user for the v1 submission decision. That decision is the user's; this plan does not
  wait for it.

### Phase 1: confirm and design (no paid call)

- **C1 and C2.**
  - Write the exact reply classes and the follow-up rule.
  - Measure the requirement yield per question form on race 49 and race 50 by item count.
  - Measure on the qualifying replica's recorded shopper replies how often a two-property question revealed a need
    that a one-property question would have missed.
- **C3.** Compare, per task, the properties agents asked with the properties the shopper's requirements named. Measure
  whether hints, splitting properties or plain names predict them.
- **U.** On race 50:
  - look for an action present in the near-universal tasks' passed orders and absent from their misses;
  - test the reply-driven leads: confusion left unanswered at the end, a final restatement of the basket, quantities.
- **H8.**
  - Count checkout-check refusals that contradict `states_needs` in runs 20-28.
  - Build the package only if more than one case is found.

### Phase 2: build `agent_v2.py`

- Packages in rank order, each in fork_2's own structure with thin hooks.
- **C1 first.** It is confirmed and its change is local (`HEAR`, `settle` and the follow-up queue).
- **C2 and C3** after Phase 1 confirms them.
- Every new model call passes the pre-call check. Each package shows its four-goal basket cost.

### Phase 3: gates and acceptance

1. **Build gate** (`build_fork.py --line fork_2`): size, `agent_main`, security, identity, explanatory text, and the
   cost and refusal rules.
2. **A race-shaped offline check, new: `checks/race_shopper.py`.** The agent's real interview runs against scripted
   shoppers built from race-49 reply forms:
   - a shopper who replies confused once, then states the requirement when asked that property alone;
   - a shopper who asks for one question at a time;
   - a shopper who states a requirement only when its own property is asked.

   Pass: the requirement is heard and in force at checkout, with no more messages than the limit. `train` v1 and v1
   are run for comparison.
3. **The existing checks** stay identical to their baselines where a package does not touch them. Each changed output
   is adjudicated.
4. **Paid no-regression guards (D-F2-1):**
   - R20 replica: at least 27/30, with no new contradicted order;
   - four-goal baskets: not below v1's 20/24 goals and 4 complete baskets, adjudicated pair by pair.
5. **Cost.** Every episode within the $0.0377 ceiling. The projected key total for qualifying and for the race stays
   at or below 80% of the cap, with the validator's share.
6. **Freeze** with `build_fork.py --freeze` as `agent_v2.py` and `agent_v2.json`.

**The race is the measurement.** A frozen version's race episodes become the next round's evidence, through
`race_process_probe.py`.

### Phase 4: submission

- **Wallet and hotkey.** Run the check-and-recommend procedure for `emerald`/`hot2` before any submission.
- **Decision.** The author (Kevin) decides, and the user uploads.

**Schedule (target, UTC).**

| When | Step |
|---|---|
| December 11, about 01:30 | Race 50 completes; Phase 0 harvest and probe |
| December 11, morning | User's v1 decision; Phase 1 |
| December 11, by about 15:00 | C1 (and C2 if confirmed) built, offline checks, paid guards |
| December 11, 19:00 | Race 51 qualifying closes. `agent_v2.py` goes to race 51 only if it is frozen in time and the user prefers it to v1; otherwise race 52 (about 19:00 UTC on December 12) |

## 6. Budget

D-F2-1 is $5. The update to v1 spent $1.5525, leaving **$3.45**.

| Run | Cost |
|---|---|
| Two R20 replica runs | about $0.85 |
| Two four-goal basket runs | about $0.26 |

That is about $1.1, leaving about $2.3 in reserve. The user's standing approval of paid evaluations for updates applies
("The paid evaluations the update needs are approved", translated). Every run is recorded in the build log with its command, bytes, cost and result.

## 7. Shared with fork_1

- **F1-F5 hold for `cruz` too, more strongly.** It misses 85% of its placed orders on process, and 32% of its replies
  are pacing replies.
- The analysis and the race-shaped check's shopper forms are shared.
- Each fork writes its own change in its own structure. No code is copied between forks or into an X agent.

## 8. What this plan does not do

- **No similarity work.**
- **No package for U** until its mechanism is found.
- **No grader reimplementation.** The checks test what our agent does against stated duties and scripted replies; they
  do not rebuild ORO's grading.
- **No opening of the practice world's request texts** (F8).
- **No change to `agent_v0.py`, `agent_v1.py` or their records.** A fix makes the next version.
