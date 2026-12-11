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

**How v1 (and `train` v1, from `sasu_v8`) loses RC1: three defects.**
- **D1. A confused reply counts as an answer.**
  - The reply classifier has no class for "say that again more simply".
  - `settle` therefore marks the asked properties done.
  - Race 49: after a confused reply to a property question, `sasu_v8` moved on in 64 cases, had no message left in
    40, and asked again in 19.
- **D2. Questions ask two to four properties.**
  - Race shoppers often refuse stacked questions with a pacing reply that states nothing.
  - By question form over all agents, a stated requirement follows 15% of one-property questions, 8% of two-property
    and 4% of three-or-more. Pacing replies follow 2%, 15% and 22%.
- **D3. The asked property is not the held-back one.** The questions are drawn from the store's attribute names and the
  request's hints, and the held-back property is often not among those asked.

**`sasu_v8`'s 97 race-49 process misses on placed orders:**

| Misses | Mechanism | Defect |
|---|---|---|
| 44 | No agent drew any requirement out of the task | D3 (the right property is never asked) |
| 29 | Missed a requirement other agents drew out, with a message lost to a pacing or confused reply | D1, D2 |
| 11 | Missed a requirement other agents drew out, no message lost | D3 |
| 2 | Told a total that was not the ordered cart's | RC2 |
| 11 | Unexplained | — |

`cruz` (fork_1) has the same causes: 20, 32, 17, 1 and 1.

**RC2 in v1's code.**
- **The model gate re-tells a changed total only while a message is left.** `tell_total` re-tells when the cart has
  changed since the total was told, but only if a message remains.
- **The code fallback ignores a changed cart.** `code_gate` treats the total step as done once any total was told,
  whatever the cart is now.

**Other findings.**
- **No local test sees RC1 or RC2.** The qualifying replica has no process label (0 of 3,922 labelled outcomes) and
  almost no confused shopper. The paid replica and basket runs guard qualifying-like behaviour only.
- **Replica-level causes left open by v1's guards.**
  - H7: value searches drop the item's name when they search several values.
  - H8: the checkout check's model read a variant label as the cart line's size.
- **The practice world cannot show RC1 or RC2.** Its grader's only process check is a substitute named in a decline
  note. Its request texts stay sealed for the X lines; the user can reverse this.

## 4. Root causes and packages, ranked

| Rank | Root cause and defect | Reach (`sasu_v8`, race 49) | Wrong assumption | General change |
|---|---|---|---|---|
| **1** | **RC1 through D1: a confused reply settles the asked properties** | Part of 29 misses; 104 of 123 confused property questions lost | A reply without a requirement means the shopper has no preference | **P1.** The reply classifier gains an "unclear" class (did not follow, wants it again, simpler or in other words). An unclear reply settles nothing: the asked properties stay open, the next message asks the first of them alone in plain words, and the episode switches to one-property questions. |
| **2** | **RC1 through D2: several properties per question** | Part of 29 misses | More properties per message draw out more requirements | **P2.** One property per question by default. A wider question is used only after the shopper has answered one, as v1's widening rule already requires. Phase 1 measures the qualifying cost on the replica's recorded replies. |
| **3** | **RC1 through D3: the asked property is not the held-back one** | 44 + 11 misses | Any open property is as good a question as another | **P3**, designed in Phase 1 from evidence. Which signal predicts the held-back property is measured on race 49 and 50: properties the request hints at, properties whose values split the item's candidates, and plain names instead of raw attribute keys ("fa general styles"). Built only if a predictor is shown. |
| 4 | **RC2: a told total that is not the ordered cart's** | 2 misses; 66 field orders | A total told once stays valid | **P4.** The told total must be the ordered cart's. Tell it when the cart is final, and tell it again before checkout if the cart changes, with a message kept for it. `code_gate` checks the told cart, not only that a total was told. |
| 5 | H8: the check model reads a variant label as the cart line's attribute | One replica case | The check model reads attributes as the code does | Weigh a check refusal against `states_needs`. Built only if Phase 1 finds more cases in runs 20-28. |
| 6 | H7: value-search queries drop the item's name | Three replica runs, one task | A value search without the noun finds the item's rows | Add the item's name to every value-search query, after checking against the replica's search. |

The unexplained residual and H5 (title contradiction) get no package.

## 5. Phases and schedule

### Phase 0: race 50 (from about 01:30 UTC on December 11)

- Harvest race 50: `train` v1, `cruz` v2 and the same field ranks as race 49 (D-F2-2, public GETs, no cost).
- Re-run `race_process_probe.py` and `race_order_probe.py` with `train`, `sasu_v8` and `cruz` named. Confirm RC1,
  RC2 and D1-D3 on `train` v1's own episodes, and record its race profile beside `sasu_v8`'s.
- Hand the race-50 profile to the user for the v1 submission decision. That decision is the user's; this plan does not
  wait for it.

### Phase 1: confirm and design (no paid call)

- **P1 and P2.**
  - Write the exact reply classes and the follow-up rule.
  - Measure the requirement yield per question form on race 49 and race 50 by item count and message limit.
  - Measure on the qualifying replica's recorded shopper replies how often a two-property question revealed a need
    that a one-property question would have missed.
- **P3.** Per task, compare the properties agents asked with the held-back properties. Measure whether request hints
  (from our own traces, where the request is known), splitting properties or plain names predict them.
- **P4.** Confirm the two code paths of RC2 offline: a cart changed after the total was told, with and without a
  message left.
- **The residual.** On race 50, test whether the per-run variation seen on `t-81a409d2cc` recurs.
- **H8.**
  - Count checkout-check refusals that contradict `states_needs` in runs 20-28.
  - Build the package only if more than one case is found.

### Phase 2: build `agent_v2.py`

- Packages in rank order, each in fork_2's own structure with thin hooks.
- **P1 first.** Its root cause and defect are confirmed, and its change is local (`HEAR`, `settle` and the follow-up
  queue).
- **P2 and P4** next, with their Phase 1 measurements.
- **P3** only if Phase 1 shows a predictor.
- Every new model call passes the pre-call check. Each package shows its four-goal basket cost.

### Phase 3: gates and acceptance

1. **Build gate** (`build_fork.py --line fork_2`): size, `agent_main`, security, identity, explanatory text, and the
   cost and refusal rules.
2. **A race-shaped offline check, new: `checks/race_shopper.py`.** The agent's real interview runs against scripted
   shoppers built from race-49 reply forms:
   - a shopper who replies confused once, then states the requirement when asked that property alone;
   - a shopper who refuses a stacked question with a pacing reply;
   - a shopper who holds back two requirements and states each only when its own property is asked;
   - a total procedure with a cart that changes after the total was told.

   Pass: every held-back requirement is heard and in force at checkout, within a message limit of two or three, and
   the last told total is the ordered cart's. `train` v1 and v1 are run for comparison.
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
| December 11, by about 15:00 | P1 (and P2 and P4 if confirmed) built, offline checks, paid guards |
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
- **No opening of the practice world's request texts** (section 3).
- **No change to `agent_v0.py`, `agent_v1.py` or their records.** A fix makes the next version.
