# fork_2 v18 review

**Written.** December 14, 2026, 12:40 to 13:05 UTC, by Wesley's Claude session (marked `_KevinClaude`, as the v17
review was), on the user's instruction ("v18 is ready. Proceed with the review."). Race 54's qualifying closes at
19:00 UTC.

**For.** The user, for the submission decision; Kevin's builder session.

**What was reviewed.** [`forks/fork_2/agent_v18.py`](../../forks/fork_2/agent_v18.py) (`9ea1bde8…`, 788,651
bytes), its [build log](../../forks/fork_2/build-log-agent-v18.md), record and gate report, and the builder's
smoke and exit judge with their run records (`/work/_tensor/oro/local-runs/kevin-2026-12-14/`). Measured against
[the v18 briefing](../fork2-phase1-phase2-wesley-2026-12-13/v18-briefing.md) and AGENTS.md: the fork rules,
"Submitted source explains nothing", and "Run cost and key refusals" as reworded for forks on December 14.

**What this review can and cannot be.** I wrote the briefing and the reference that v18 was built from. So this
review answers three questions: is the build the briefing's, are the builder's own changes right, and do the
builder's measurements hold when someone else reads the run records. It is not a second opinion on the design;
that is [the builder's assessment](../fork2-phase1-phase2-wesley-2026-12-13/assessment-kevin.md) of the briefing.
No paid call was made for this review, and no downloaded source was executed.

Statements are marked **MEASURED** (read from code, records or run data by a script in [`scripts/`](scripts/)
with its output in [`out/`](out/), or by a script of the briefing's folder named beside it) or **INFERRED**.

## Verdict in brief

1. **v18 is what its build log says, and I found no blocking defect.** The frozen file differs from the
   briefing's reference in 15 lines of seven units, all of them the two points the briefing left to the build.
   Against v17: 14 functions, one new helper, the plan prompt and three constants.
2. **The builder's two own changes are right.** Whether a review was heavy is now read from the call that
   answered, and it agrees with the reply actually used in all 5,979 cart judgments of the runs I hold. The
   prototype's state lives in the two `_state` methods, which run at construction. One edge is not closed and has
   never occurred (finding F1).
3. **The exit judge holds.** Its 40 runs are whole and ran on the frozen bytes. My scripts give the builder's
   matrix report byte for byte from the builder's run records, and every bar of the briefing passes.
4. **What it shows.** Two tasks of change B carry the one-item gain over v17 (15 of the 21 passes). Change D
   does what it is for: the loop's call was refused for money in 1 of v18's 656 episodes where the reference
   with B and C had 15, and in the pairs concerned v18 met 45 goals of 57 against 30. Elsewhere the two are
   level. That v18 sits 9 one-item passes above that reference is not a finding: change D does not act on those
   cells (same cost, same heavy calls), and two runs of one arm differ by more.
5. **v18 carries three weaknesses it did not set out to fix** (findings F2 to F4): a first reading that gives one
   item's budget to the whole order, the pass by code that does not run when the guard stops the loop, and
   needs on baskets that are rarely heard. None is new in v18. F2 cost 7 basket goals in the exit judge; its
   root cause turned out to lie in the replica's joined request text, not in the agent
   ([f2-root-cause.md](f2-root-cause.md), written after this review).
6. **For race 54 I recommend submitting v18**, if the hotkey checks pass. v17 is out of the race, v18 is not
   below it in any condition measured, and what change D is worth can only be read from a race. The decision is
   the user's. [A readout is registered](race54-readout-preregistration.md) before the race.
7. **Three counts in my own records were wrong, and are corrected** from the builder's assessment (section 6).

## 1. What I checked

| Claim of the build log | Check | Result |
|---|---|---|
| The frozen file is 788,651 bytes, `9ea1bde8…`; `agent.py`, `dist/agent.py` and `agent_v18.py` are the same bytes | sizes and SHA-256 | **Confirmed** |
| Against the reference, seven units differ: the two `_state` methods and the five users of that state | `compare_build.py`, and a line diff ([`out/diff_reference_v18.txt`](out/diff_reference_v18.txt)) | **Confirmed**: 15 changed lines |
| Against v17, 14 functions differ, `_spelt_alike` is new, `PLAN` and three spend constants change | `compare_build.py` ([`out/compare_v17_v18.out`](out/compare_v17_v18.out)) | **Confirmed** |
| No explanatory text, no identity, no security fault; `agent_main` present | [`scripts/static_checks.py`](scripts/static_checks.py) ([out](out/static_checks.out)), written for this review | **Confirmed**: 0 comments, 0 docstrings, no forbidden call, no id-shaped string |
| Shared with fork_3: only what a public agent holds | [`scripts/team_overlap.py`](scripts/team_overlap.py) ([out](out/team_overlap_fork3.out)), by another route than `team_check.py` | **Confirmed**: 85 shared functions, all in fork_2's public source; none of v18's 16 new or changed functions and none of its 5 new paragraphs is in fork_3 v0 |
| The suite is identical to the reference's but for the restated `ceiling.py` | the 38 checks that take only an agent file, on the reference and on v18 at the same time ([out](out/fork_checks_v18_reference.out)) | **Confirmed**: 38 of 38 the same result (one differs in a clock value) |
| Against v17 the suite changes in `caps`, `ceiling`, `picks`, none for the worse | the same 38 on v17 and v18 ([out](out/fork_checks_v18_v17.out)) | **Confirmed**. `cost_replay`, `lead_allocation` and `race_shopper` are outside my 38 |
| `ceiling.py` restated: v17 7 of 7 unchanged, v18 7 of 7 | the diff of the check, and both runs | **Confirmed**. The restated case asks more of a split agent, not less: both lines are checked |
| Exit judge: 656 episodes, no error, hang, soft crash or refused call, $9.6171 | every `summary.json`, `calls.jsonl` and `episodes.jsonl` of `v18x/` | **Confirmed**: 40 runs, every call answered, no episode without cost, artifact `9ea1bde8…` in every run |
| The judge's figures (370 of 480; 166 basket goals; pairs against v17, `wide`, `ctl`, the reference) | `matrix_report.py` on `v18cmp/` | **Reproduced byte for byte** (the five-arm report and the three pair reports) |
| Change D on long baskets (13 pairs, 44 goals of 56 against 29; 160 pairs level) | `ceiling_report.py v18b v18` ([out](out/ceiling_v18b_v18.out); mine has the one-item cells as well) | **Reproduced** |
| No episode above $0.0489 (dearest $0.0427); no heavy call paid with more than $0.0377 spent after it (most $0.0293) | the same report, part 6 | **Confirmed** |
| The smoke's one loss (`t-6fd2a792df`) is variance | the task over 16 episodes an arm in the exit judge | **Supported**, with one addition (section 3.5) |

**Not checked here**: the hotkey's state, the source's public status at staging time (binding check 1), and the
connected provider's credit. They belong to the submission steps.

## 2. The build

### 2.1 What differs from the reference (MEASURED)

Fifteen lines. Six replace `self.__dict__.get('said_as', …)` by `self.said_as`, three do the same for
`review_named` and `review_stands`, three add the three attributes to `Interview._state` and `CartCheck._state`,
and three change how `check_cart` tells a heavy review:

```python
rows_before = len(self.model_rows)
got = self.judged_check(limit, lead, prompt)
answered = [row for row in self.model_rows[rows_before:] if row.get('call') in ('check', 'check.judges') and 'status' not in row]
by_heavy = bool(answered) and answered[-1].get('model') == HEAVY
```

- **The state is created where it must be.** `Runtime.__init__` calls `part._state(self)` for `Interview` and
  `Cart`, and `Cart._state` calls `CartCheck._state`. `review_named` starts as `(-1, set())`; the test
  `ids[0] in named[1]` is false on the empty set, so the start value never matches a cart.
- **The new rule follows the reply that was used** ([`out/run_facts_all_arms.out`](out/run_facts_all_arms.out),
  part 1). Over the recorded runs of eleven arms (5,979 cart judgments, 1,717 of them heavy) the last call that
  answered was the call whose reply could be read, every time. The prototype's rule (at least $0.004 paid) said
  "heavy" for 15 judgments whose last answer was the light model's; the build's rule does not. In v18's own 643
  judgments the three rules agree.
- **A reply from the `ask` cache writes no row**, so it counts as not heavy, as the log says.

### 2.2 Rules the artifact must meet (MEASURED)

- **Size and form**: 788,651 bytes, strict UTF-8, `agent_main` present, imports limited to the standard library
  and the proxy client, no `exec`, `eval` or builtin `compile`.
- **"Submitted source explains nothing"**: no comment, no docstring, no bare string statement. The new names
  (`HEAVY_SHARE`, `HEAVY_CEILING`, `heavy_hard`, `said_as`, `review_named`, `review_stands`) and the four new
  trace kinds name no source, version or fix.
- **No identity**: no string shaped like a task, listing or world id, a key or a run id.
- **Every change runs** (fork rule 4), in the exit judge: `named_cart_kept` in 22 episodes and `review_stands` in
  4 (B); `respelt` in 42 and `plan_unlisted` in 8 (C); 5 episodes above $0.0377, where only light calls were paid
  past that line (D).
- **Between forks** (rule 10): section 1. fork_3 v0 holds its own form of "a heavy review is not undone by a
  light one"; no function of v18's is in it.
- **Run cost**: AGENTS.md now states the cap itself and $0.0489 for forks (`33b3e54a4`, approved by the user).
  The build and the rule agree. See F5 for what that leaves.

## 3. The exit judge, read from the builder's run records

### 3.1 The bars (MEASURED)

[`out/matrix_v17_v18b_v18.out`](out/matrix_v17_v18b_v18.out). All pass, as the log says.

| | The source under the ceiling | The source at its own limits | v17 | The reference with B and C | **v18** |
|---|---|---|---|---|---|
| One-item cells, of 480 | 325 | 354 | 349 | 361 | **370** |
| Basket goals of two and three, of 212 | 121 | 127 | 161 | 163 | **166** |
| Held-back needs heard, of 128 | 59 | 66 | 64 | 69 | 68 |
| Dearest episode | $0.0349 | $0.0756 | $0.0345 | $0.0348 | $0.0427 |

- **Against v17**: 59 one-item wins, 38 losses (z = +2.13). By cell +8, +14, −2, +1.
- **Against the reference** (B and C at $0.0377): 38 wins, 29 losses (z = +1.10). Two runs of one arm differ by
  14 to 19 passes, and change D does not act on these cells, so this is no gain of v18 over the reference.
- **One-item cost is unchanged**: $0.0136 an episode in v18 and in the reference, with 152 and 156 heavy cart
  judgments. Change D does not act there, as designed.

### 3.2 Where the gain over v17 is (MEASURED)

[`out/run_facts.out`](out/run_facts.out), part 5: each one-item task over 16 episodes an arm.

| Task | v17 | Reference | v18 | |
|---|---|---|---|---|
| `t-b47de9595e` (the cardigan, cheapest rule) | 7 | 15 | 16 | change B's task |
| `t-32cbbe307e` (the hoodie, cheapest rule) | 9 | 14 | 15 | change B's task |
| `t-0040fbe66b` | 8 | 10 | 12 | |
| `t-6fd2a792df` (the cola, a held-back pack type) | 10 | 8 | 7 | section 3.5 |
| `t-a9bf915ffc` | 12 | 13 | 9 | 4 orders no rule could judge, 3 "request not met" |
| The other 25 tasks | 303 | 301 | 311 | none more than 2 from v17 |

Change B's two tasks give 15 of the 21 passes. That is the triage of the briefing's section 2.1 seen again on
the frozen bytes.

### 3.3 Change D on long baskets (MEASURED)

v18 against the reference at $0.0377, all 656 pairs.

| Size | Pairs | Goals met: reference, then v18 | Pairs: v18 only, reference only | Light call refused: reference, then v18 |
|---|---|---|---|---|
| One item | 480 | 361, then 370 | 38, 29 | 1, then 0 |
| Two goals | 52 | 79, then 83 of 104 | 9, 5 | 1, then 0 |
| Three goals | 36 | 84, then 83 of 108 | 4, 5 | 2, then 0 |
| Four goals | 48 | 137, then 127 of 192 | 10, 20 | 3, then 1 |
| Five goals | 40 | 137, then 146 of 200 | 16, 7 | 8, then 0 |

- **Where the reference's loop was refused for money** (14 pairs): it met 30 goals of 57, v18 met 45; baskets
  declined 5, then 2.
- **Where it was not** (622 pairs): 748 and 750 goals of 1,000.
- **Four goals are 10 below the reference.** Two of the 48 pairs are finding F2: v18's first reading gave the
  first item's budget to the whole order, the baskets were declined, 0 goals against 7. The other 46 pairs stand
  at 10 to 13. In the briefing's own run of the same form the fault-free pairs of four goals stood at 10 to 2.
  Together 20 to 15: no sign that D costs four-goal baskets.
- **What the room was used for**: 5 episodes went past $0.0377; four of them met every goal (2 of 2, 3 of 3, 4
  of 4, 3 of 3) and one is an F2 basket. Only loop, audit and row calls of the light model were paid past the
  line.
- **Time**: 3 episodes past the wind-down at 175 seconds, the longest 192; none hung.

### 3.4 What the judge does not show (INFERRED)

- **Nothing about a race.** The six cells did not predict race 53 (the briefing, section 5).
- **Nothing on D's worth in a race.** On the replica the guard stops the loop in 15 of 656 episodes of the
  reference. In race 53 the picture that fits such stops is 27 of v17's 116 runs on tasks of three items and
  more. Whether those were money is concluded, not seen.

### 3.5 The cola task (MEASURED)

The builder traced the smoke's one loss to "variance in the pairing of the second question and the shopper's
answer". Over the exit judge's 16 episodes an arm the task passes 10 times in v17, 8 in the reference and 7 in
v18, with a recorded answer in 12, 9 and 11 episodes. So the loss is no larger than the task's own spread.

One thing is worth knowing about this task on the replica. v17 words its first question the same way every time
("What packaging type or storage type …"), as the source did when the real episodes were recorded, and the
replica answers such a question from the record. v18's planner orders the same keys in several ways ("storage
type or packaging type", "pack size or packaging type"), and those questions fall to the replica's simulated
shopper. A difference on this task between v17 and any build with change C is partly the replica's (the phase 2
study, section 3.7, on what the replica cannot judge).

## 4. Findings

None blocks v18. F1 is the build's; F2 to F4 were in v17; F5 and F6 are notes.

**What became of them** (December 14, 21:00 UTC). The
[v19 build brief](../fork2-v19-wesley-2026-12-14/v19-build-brief.md) carries two repairs: F1's change, and of F3
the state and the loop's exit. Running the pass by code on that state is left out (measured: it completes no
basket). F6's example is prepared there and left out, because it changes a measured prompt. F2, F4 and F5 change
no code of the agent.

### F1. An unread heavy reply would count as the answering call (minor; never seen)

- **MEASURED.** `ask_models` marks a reply it cannot read as JSON with `unread` on its row and goes on. The new
  filter in `check_cart` leaves out rows with a `status` and keeps rows marked `unread`. If the light pre-check
  says "not ok" and the heavy judge's reply cannot be read, `judged_check` keeps the light verdict, and
  `by_heavy` is true.
- **What would follow.** The light verdict's first "better" listing would be kept without a second review, and
  the review would stand once: the two rules of change B, applied to a light verdict.
- **How often.** Never in 5,979 judgments. An unread heavy cart reply occurred twice in 1,738 heavy cart calls,
  both times followed by a reply that was read.
- **The change**, for the next build: `and not row.get('unread')` in the filter.

### F2. A first reading that gives one item's budget to the whole order is kept (carried from v17; the largest measured loss on baskets)

- **MEASURED** ([`out/run_facts.out`](out/run_facts.out), part 3, and the briefing's `out/brief_replay.out`). On
  one four-goal basket the first budget sentence stands before the item it belongs to. The light model's first
  reading gave that amount to the whole order in 8 of 28 runs, and in 10 of 40 replays of the identical request.
  The code check sees that the whole-order budget is below another item's own limit and asks again; the second
  reading repeated the first in 6 of the 8. Each of those 6 baskets was declined with nothing met.
- **In the exit judge**: 3 of v18's 8 runs on that basket, 2 kept, 0 goals against 7.
- **Where in the code**: `checked_brief` keeps the first reading when `budget_fields` refuses the second.
- **Root cause, analysed on the user's instruction after this review** ([f2-root-cause.md](f2-root-cause.md),
  December 14, 15:25 UTC). It is in the test world: the basket replica joins one-item requests, and where the
  first part states its amount before it names its item, the joined text reads as an order's budget and then
  contradicts itself. A whole-order budget was read in 72 of 260 first readings on the 8 such requests and in 0
  of 820 on the others. Race 53 shows no sign of it.
- **What this review first proposed is withdrawn.** It said that the code should decide when the conflict
  survives the second reading. The agent gets no rule for this sentence: it would fit our own replica. The repair
  belongs to the composer of the basket request, and the basket cells should not be read as the fork against its
  source (the analysis, sections 5 and 7).

### F3. When the guard stops the loop, the pass by code seldom runs (carried from v17)

- **MEASURED** ([`out/run_facts.out`](out/run_facts.out), part 2). The loop's call is refused when
  `cost + guess` passes the ceiling, and the guess for that call is $0.005 to $0.011. `code_pass` runs only when
  less than `light_room`, $0.004, is left. Between the two neither runs. Over seven arms the guard refused a
  light call in 42 episodes; the pass by code ran in 6 of them; 23 of the 42 ended declined for a short cart.
- **INFERRED.** The pass by code exists for exactly this moment, and its gate assumes the loop stops with less
  than $0.004 left. What the pass would have recovered in those 36 episodes is not measured.
- **v18 makes the moment rare** (1 episode of 656), so this is no reason to hold v18. In a race the moment may
  be less rare (section 3.4).
- **Root cause, analysed on the user's instruction after this review** ([f3-root-cause.md](f3-root-cause.md),
  December 14, 16:00 UTC). The episode has no state for a loop call that no longer fits. The guard's refusal
  reaches the loop as a provider miss, so the loop retries and waits to 150 seconds. The pass by code keeps a
  test of its own, under $0.004 left, from the day before the guard's estimate changed; the loop's call is now
  refused with $0.0068 left. In arms that hold the pass it ran in 6 of 44 starved episodes, exactly those with
  under $0.004 left.
- **What making it run is worth is not shown.** In 21,992 recorded episodes the pass ran in 13 and no listing it
  opened was put in a cart. The repair of the handling stands by itself; a gain has to be measured first (the
  analysis, sections 3 and 6).
- **Correction to the count above.** Of the 42 episodes, 6 are in the control and the arm at the source's limits,
  which are the source's functions and hold no pass by code. In the arms that hold it the count is 6 of 36.
- **The stated change, tested on the user's instruction** (the analysis, section 9; 92 paired baskets, $1.68).
  The handling is repaired: one refused attempt, no wait, the pass by code in 12 of 12 starved episodes against 1
  of 14. It completes no basket: whole baskets 30 against 30, and 3 of 12 against 2 of 14 among starved episodes.

### F4. Needs held back on baskets are rarely heard (carried; not addressed by v18)

- **MEASURED.** On baskets of two and three goals v18 heard 10 held-back needs of 64, v17 10, the reference 12.
  On one-item cells v18 heard 68 of 128.
- **Why it matters**: in races no run on a task of several items passed without hearing every held-back property
  (the phase 2 study, section 3.7). Tasks of three items and more were 64% of race 53.
- This is the subject of the phase 2 candidates the briefing lists as not in v18 (its section 6). I add no new
  evidence here.
- **Root cause, analysed on the user's instruction after this review** ([f4-root-cause.md](f4-root-cause.md),
  December 14, 18:06 UTC). The figure is made by the measuring cell: every basket cell carries the pacing
  shopper, which refuses every list and every question about an item whose own name holds "or", so two names
  are answered a basket and a need is heard only when it leads one of two lanes. The source's functions hear 13
  of 64 there. Setting it beside the one-item figure compared unlike cells.
- **In races the fork hears on tasks of several items as the field does** (race 53: 46% of the known points, the
  field 40%). Its own loss there comes after the hearing: it declined 17 of the 31 runs that had heard
  everything. No change to the agent follows from F4; the analysis lists repairs for the test tooling.

### F5. The worst case of a run is the cap itself (a note; the rule now says so)

- **MEASURED.** v18's episodes cost $0.0136 on one item and $0.016 to $0.019 on baskets of two to five goals.
  With race 53's sizes that is $1.45 for 90 tasks, and $2.05 with the validator's share at $0.0067 a task: 41% of
  the cap.
- **A hard case**: every task of three items and more at the whole light line and every smaller task at the
  dearest episode seen ($0.0427) gives $4.80.
- **INFERRED.** The cap is reached only if nearly every episode ends at its ceiling and the validator's share is
  at or above the estimate. Nothing measured comes near that. The bound that remains is the guard's check before
  each call; in the 1,408 recorded episodes at the $0.0489 line (v18 and the briefing's two arms) none passed it,
  and the dearest cost $0.0461.
- **Root cause, analysed on the user's instruction after this review** ([f5-root-cause.md](f5-root-cause.md),
  December 14, 18:35 UTC). No fault of the code: the run's limit is made a constant for one episode from things
  an episode cannot see (the run's tasks, the validator's spend, one attempt a task, a complete count), and the
  20% that change D spent was the only allowance for an error in them. The validator's share has never been
  measured, and the validator runs an episode again after an environment fault, so "the worst case equals the
  cap" is not exact either.
- **Nothing measured puts v18 near the cap** (41% projected; its source spends half as much again and was never
  stopped in ten race runs). What is missing is a reading of what a live run costs; the analysis says how to
  take it at no cost.

### F6. The plan prompt's example of a run-together key is a key race worlds carry (a note)

- **MEASURED.** `PLAN` gives `"closuretype": "closure type"` as its example. A key `shoes closuretype` is in
  race worlds (the phase 2 study, section 6.6: 38 of the 44 respellings on race keys).
- It is not an identity under fork rule 6, and the rule it illustrates is general (letters swapped, missing or
  run together). An invented key would illustrate it as well without pointing at a world. Changing it changes a
  measured prompt, so it is for a build that measures the prompt again, not for v18.
- **Root cause, analysed on the user's instruction after this review** ([f6-root-cause.md](f6-root-cause.md),
  December 14, 19:02 UTC). The example is mine (arms `k2` and `k6`), taken from the case that prompted the rule,
  and it is the only example in the agent's prompts that is a catalogue key. It is a key of the store's
  catalogue in practice, qualifying and races alike, so it names no race. What it does: the `spelt` field
  returns it. Of 303 entries in 3,668 recorded plan replies, 262 are on that key and 12 copy an example with no
  such key listed; the key is put right in 87% of its listings and like keys in 17%.
- **Two readings of the phase 2 study counted the example as evidence** and are corrected there. The constructed
  condition, which names no key of the prompt, stands, and with it the case made for change C.

## 5. For race 54

**I recommend submitting v18**, if the checks of "Submission wallet and hotkey" pass.

- **v17 was not carried out of race 53, and nothing else is ready for its hotkey.** Without a submission the line
  has no run in race 54.
- **v18 is not below v17 in any condition measured**, and above it where change B acts.
- **Change D can only be measured in a race.** Its local evidence is 14 pairs; its reason is race 53.
- **What a submission is not.** A first-race version has not placed first in the races read so far (the v17
  review, section 4.1). The aims are the cut and the measurement.
- **Against it**: the six cells said v17 would be near its source, and it was nine runs behind. The same cells
  now say v18 is above v17. That is a reason not to expect a score, not a reason to hold the build.

**Before the race**: [the readout](race54-readout-preregistration.md) says what will be read and what each
outcome means. The fork's own pre-registered judge stays the binding one; the readout adds the reading for
change D.

## 6. Corrections to my own records

From [the builder's assessment](../fork2-phase1-phase2-wesley-2026-12-13/assessment-kevin.md), verified by
running my script again with the repaired cart reader: the reader could not read the cart writes of one race-53
world, so one task was sized as one item where it wants three.

| In the briefing (sections 2.3 and 5) and the plan | Was | Is |
|---|---|---|
| Tasks of three items and more in race 53 | 57 | 58 |
| Declines on them: v17, `sasu_v8`, XING v2 | 50, 35, 23 | 52, 37, 25 |
| Of v17's 27 early declines: carts short, empty or unread | 11, 16 | 20, 7 |

The early declines themselves (27, 2 and 10), the 18 tasks and every conclusion are unchanged. The briefing, the
plan and `out/race53_by_size.out` now carry the corrected counts.

## 7. Limits

- **One author.** The design, the reference and this review are mine. The builder's assessment is the
  independent reading of the design.
- **One run of the judge.** Differences under about 18 one-item passes of 480 are not findings (the phase 2
  study, section 6.5). The one-item gain over v17 rests on two tasks.
- **The replica.** Its tasks are short, its baskets are joined one-item requests, its shopper answers recorded
  questions from the record, and its verdict goes by the order placed.
- **F2 to F4 are sized on the replica only.**

## Appendix: scripts and outputs

| Script | Output | What it gives |
|---|---|---|
| [`scripts/static_checks.py`](scripts/static_checks.py) | [`out/static_checks.out`](out/static_checks.out) | size, comments, docstrings, forbidden calls, identity-shaped strings |
| [`scripts/team_overlap.py`](scripts/team_overlap.py) | [`out/team_overlap_fork3.out`](out/team_overlap_fork3.out) | functions and paragraphs v18 shares with fork_3 v0, public inheritance set apart |
| [`scripts/run_facts.py`](scripts/run_facts.py) | [`out/run_facts.out`](out/run_facts.out) (seven arms), [`out/run_facts_all_arms.out`](out/run_facts_all_arms.out) (eleven) | the heavy-review rule, money stops and the pass by code, the first reading, new trace kinds, passes by task |
| the briefing's `compare_build.py` | [`out/compare_v18_reference.out`](out/compare_v18_reference.out), [`out/compare_v17_v18.out`](out/compare_v17_v18.out), [`out/diff_reference_v18.txt`](out/diff_reference_v18.txt) | the build against the reference and v17 |
| the briefing's `fork_checks.py` | [`out/fork_checks_v18_reference.out`](out/fork_checks_v18_reference.out), [`out/fork_checks_v18_v17.out`](out/fork_checks_v18_v17.out) | the fork's offline checks, read-only, on copies |
| the briefing's `matrix_report.py` | [`out/matrix_v17_v18b_v18.out`](out/matrix_v17_v18b_v18.out) | the exit judge's matrix, from the builder's run records |
| the briefing's `ceiling_report.py` | [`out/ceiling_v18b_v18.out`](out/ceiling_v18b_v18.out) | what the guard did by task size, v18 beside the reference |
