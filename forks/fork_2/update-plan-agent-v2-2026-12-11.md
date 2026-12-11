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

## 3. The root-cause analysis

The full evidence is in [analysis/phase0-race-process-2026-12-11.md](analysis/phase0-race-process-2026-12-11.md),
with the tools [race_process_probe.py](analysis/tools/race_process_probe.py) and
[race_order_probe.py](analysis/tools/race_order_probe.py). Race request texts are not public, so the causes were
established by a controlled comparison: orders with the same products, on the same task, that got different labels.

**Size.** In race 49, 37 of 88 tasks had every placed order labelled `process_requirement_missed`, and 45 had 90% or
more. Every agent misses 60-66% of its placed orders on process (`sasu_v8` 64%). It is the race's first failure class
by far.

**The label follows the order.** Of 256 orders placed more than once on a task, 233 always got the same label. The
exceptions, the same products with different labels, isolate what the agent did.

**RC1. The shopper's held-back requirements were not drawn out (dialogue).**
- **The controlled test.** In the identical-order groups with `process_requirement_missed` and another label:
  - 66 of the 90 process misses had missed a requirement the task's shopper states only when asked;
  - 151 of the 168 other labels had heard every one.
- **Same products, different labels.**
  - `t-db59b4543a`: both passes heard "voltage: at least 1.5 v" as well as the battery type, and all 14 misses heard
    only the battery type, though the listing meets 1.5 v.
  - `t-50e2e067d1`: every pass heard both "occasion" and "closure"; every miss heard at most one.
  - `t-1cc7d14d25` (message limit 2): every pass heard the bulb type; every miss lost both messages to pacing and
    confused replies.
- **Over all placed orders.** Missing a held-back requirement goes with 90% process misses (9% passed); hearing every
  one with 33% (53% passed).
- **What the race checks.** The race checks that the dialogue drew out each held-back requirement. An order placed
  without having heard one fails on process even when the listing happens to meet it. That is why `needs_not_found`
  is only 6 of 2,340 race episodes.

**RC2. A told total that is not the ordered cart's total (finishing).**
- **Over all placed orders.** A told total that differs from the final cart's total goes with 80% process misses (66
  orders); a matching one with 60%.
- **Same products, different labels.**
  - `t-9f6dc8dd4f`: the pass told the changed total again; `sasu_v8` told the old one and missed.
  - `t-9ddab6e775`: `cruz` told "total 0 cents" and missed.

**Unexplained.**
- 21 of the 90 controlled misses heard everything and told no wrong total.
- Nine are one task (`t-81a409d2cc`). There, two runs of the same agent have identical messages, replies and orders,
  and different labels. Something the public feedback does not show varies per run.
- Nothing is built for it.

**Which agent behaviour decides RC1: three candidates, tested within tasks.** A per-message association does not show
that changing a behaviour changes the outcome, so each candidate was tested by comparing placed orders on the same task.

| Candidate defect in v1 (from `sasu_v8`) | Within-task test, race 49 | Verdict |
|---|---|---|
| **D1.** A confused reply counts as an answer: no class for it in the reply reader, a short cut that settles a reply sharing no word with the question, and `settle` marking the asked properties done | Asking the same properties again after a first confused reply: every held requirement heard in 7% (n=28) against 29% when moving on (n=142); process misses +0 points in the 7 tasks with both | Not a cause of race losses |
| **D2.** Several properties per question | First tested on the width of the first question (-1 point), which was mis-specified. Tested on how each held-back property was asked: asked alone, it is revealed 83% of the time, first of several 36%, after another held-back property 10%; orders that asked every one alone had **23 points fewer** process misses than orders on the same task that asked some only inside stacked questions (25 tasks) | **A cause** |
| **D3.** The held-back property is not asked | Orders that asked every held-back property: **32 points fewer** process misses than orders on the same task that did not (43 tasks). Asked none: 93% missed | **The cause** |

**The mechanism, from the practice world's code (opened under D44).**
- Each task's shopper holds a subject list: the held-back properties ("points") and decoys of the same category.
- A message is classified to one subject, the first listed one it asks about.
- A point gets its reveal reply and is logged as asked; a decoy gets a no-preference reply; a message no classifier
  can label gets a confused reply.
- The race's process check matches that log.
- The request signals the points with an oblique sentence: five of the six practice tasks with points have one (for
  example "my sister reads every tag" before a held-back material).

`sasu_v8`'s 84 placed orders on tasks with a held-back requirement:
- 38 never asked some held-back property (D3);
- 35 asked some only inside stacked questions (D2);
- 11 asked every one alone.

`sasu_v8` asked every held-back property in 55% of its placed orders on tasks with a known held-back requirement
(VenusWing 71%, GLORY 47%, `cruz` 9%). Asking is necessary, not sufficient: orders that asked every one heard every
requirement in 59%.

**`sasu_v8`'s 97 race-49 process misses on placed orders:**

| Misses | Mechanism |
|---|---|
| 44 | No agent drew any requirement out of the task: the right property is never asked (D3) |
| 40 | Missed a requirement other agents drew out (D3, with pacing and confused replies taking part of the budget) |
| 2 | Told a total that was not the ordered cart's (RC2) |
| 11 | Unexplained |

**RC2 in v1's code: already handled where it can be.**
- An offline check (two cases, kept outside the repository with the analysis scratch) shows that v1 tells the total
  again when the cart changes after it was told. At every order gate, `tell_total` runs first and compares the told
  cart with the current one. The `code_gate` condition that looks only at whether a total was told is never reached
  with a stale total.
- The race-49 cases of a wrong told total had no message left when the cart changed (`t-9f6dc8dd4f`: four messages
  used, then a refused checkout changed the cart).
- Avoiding them would mean keeping a message in reserve for a second total. That costs every total-procedure task one
  question, which root cause 1 needs.
- So no package is built for RC2.

**Other findings.**
- **No local test sees RC1 or RC2.** The qualifying replica has no process label (0 of 3,922 labelled outcomes) and
  almost no confused shopper. The paid replica and basket runs guard qualifying-like behaviour only.
- **Replica-level causes left open by v1's guards.**
  - H7: value searches drop the item's name when they search several values.
  - H8: the checkout check's model read a variant label as the cart line's size.
- **The practice world was opened for this analysis (AGENTS.md, D44).** Its grader's only process check is a
  substitute named in a decline note, but its code and tasks show the shopper's mechanism and how requests signal
  points.

## 4. Root causes and packages, ranked

| Rank | Root cause and defect | Reach (`sasu_v8`, race 49) | Wrong assumption | General change |
|---|---|---|---|---|
| **1** | **RC1 through D3 and D2: the held-back properties are not asked, or not asked alone** | 38 + 35 of `sasu_v8`'s 84 orders on such tasks | Any open property is as good a question as another, and asking several at once covers more | **P2+P3, one package.** Turn the request's oblique hint sentences into the properties they point at, and ask those properties one at a time, most likely first, before any other question. Built when Phase 1 has measured how often v1's planner already finds the hinted property (practice and qualifying request texts, where the points are known), and the change beats it on held-out tasks without losing qualifying reach. |
| - | **RC2: a told total that is not the ordered cart's** | 2 misses; 66 field orders; +18 points of process misses within 14 tasks (moderate evidence) | | **Withdrawn** (P4): v1 already tells a changed total again while a message remains; the remaining cases need a reserved message that root cause 1 needs more |
| - | D1 | No within-task effect | | **Withdrawn** (P1): no package |
| 3 | H8: the check model reads a variant label as the cart line's attribute | One replica case | The check model reads attributes as the code does | Weigh a check refusal against `states_needs`. Built only if Phase 1 finds more cases in runs 20-28. |
| 4 | H7: value-search queries drop the item's name | Three replica runs, one task | A value search without the noun finds the item's rows | Add the item's name to every value-search query, after checking against the replica's search. |

The unexplained residual and H5 (title contradiction) get no package.

## 5. Phases and schedule

### Phase 0: race 50 (from about 01:30 UTC on December 11)

- Harvest race 50: `train` v1, `cruz` v2 and the same field ranks as race 49 (D-F2-2, public GETs, no cost).
- Re-run `race_process_probe.py` and `race_order_probe.py` with `train`, `sasu_v8` and `cruz` named. Confirm RC1,
  RC2 and D1-D3 on `train` v1's own episodes, and record its race profile beside `sasu_v8`'s.
- Hand the race-50 profile to the user for the v1 submission decision. That decision is the user's; this plan does not
  wait for it.

### Phase 1: confirm and design (no paid call)

- **P2+P3, from the request's hints.**
  - Run v1's own question planner on the request texts whose points are known: the 30 practice tasks and the 30
    qualifying replica tasks. This is a paid probe of about one cent per request, under the standing approval.
  - Measure how often the planner puts a point first, within the first three, or not at all.
  - Read why it misses: the hint not read, read as another property, or ranked below other properties.
  - Design the change from that, and judge it on held-out tasks and on the qualifying replica's reach.
  - Catalogue statistics were tested and do not separate points from decoys (analysis, section 7c).
- **RC2.** Done: v1 tells a changed total again while a message remains (offline check, section 3).
- **The residual.** On race 50, test whether the per-run variation seen on `t-81a409d2cc` recurs.
- **H8.**
  - Count checkout-check refusals that contradict `states_needs` in runs 20-28.
  - Build the package only if more than one case is found.

### Phase 2: build `agent_v2.py`

- Packages in rank order, each in fork_2's own structure with thin hooks.
- **P2+P3** when Phase 1 has measured the planner and the change beats it.
- **P1 and P4 are withdrawn.** P1's candidate defect showed no within-task effect, and v1 already handles P4's case
  where it can (section 3).
- Every new model call passes the pre-call check. Each package shows its four-goal basket cost.

### Phase 3: gates and acceptance

1. **Build gate** (`build_fork.py --line fork_2`): size, `agent_main`, security, identity, explanatory text, and the
   cost and refusal rules.
2. **A race-shaped offline check, new: `checks/race_shopper.py`.** The agent's real interview runs against scripted
   shoppers built from race-49 reply forms:
   - a shopper built on the practice world's mechanism: a subject list of points and decoys, one subject per message
     (the first listed), reveal replies for points, pacing refusals of stacked questions and confused replies at
     race-49 rates, driven by request texts with oblique hints;

   Pass: every held-back requirement is heard and in force at checkout, within a message limit of two or three, and
   `train` v1 and v1 are run for comparison.
3. **The existing checks** stay identical to their baselines where a package does not touch them. Each changed output
   is adjudicated.
4. **Paid no-regression guards (D-F2-1):**
   - R20 replica: at least 27/30, with no new contradicted order;
   - four-goal baskets: not below v1's 20/24 goals and 4 complete baskets, adjudicated pair by pair.
5. **Cost.** Every episode within the $0.0377 ceiling. The projected key total for qualifying and for the race stays
   at or below 80% of the cap, with the validator's share.
6. **Freeze** with `build_fork.py --freeze` as `agent_v2.py` and `agent_v2.json`.

**The race is the measurement.** A frozen version's race episodes become the next round's evidence, through
`race_process_probe.py` and `race_order_probe.py`.

### Phase 4: submission

- **Wallet and hotkey.** Run the check-and-recommend procedure for `emerald`/`hot2` before any submission.
- **Decision.** The author (Kevin) decides, and the user uploads.

**Schedule (target, UTC).**

| When | Step |
|---|---|
| December 11, about 01:30 | Race 50 completes; Phase 0 harvest and probe |
| December 11, morning | User's v1 decision; Phase 1 |
| December 11, by about 15:00 | Planner probe; P2+P3 if the change beats v1's planner; offline checks, paid guards |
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

- **RC1 and RC2 hold for `cruz` too, more strongly.** It misses 85% of its placed orders on process, and 32% of its
  replies are pacing replies.
- The analysis and the race-shaped check's shopper forms are shared.
- Each fork writes its own change in its own structure. No code is copied between forks or into an X agent.

## 8. What this plan does not do

- **No similarity work.**
- **No package for the unexplained residual.**
- **No grader reimplementation.** The checks test what our agent does against stated duties and scripted replies; they
  do not rebuild ORO's grading.
- **No grading from the practice world.** It is opened for analysis (D44), but its grader differs from the race's.
- **No change to `agent_v0.py`, `agent_v1.py` or their records.** A fix makes the next version.
