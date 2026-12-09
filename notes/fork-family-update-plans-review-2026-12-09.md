# Fork family update plans: essential defects and root-cause countermeasures (Kevin, December 9, 2026)

Written by Kevin's review session, with the same method as the
[X-family review](x-family-essential-defects-2026-12-09.md).

Scope:

- The [fork_1 version 3 plan](../forks/fork_1/plan-v3-2026-12-09.md). Steps A, B and E are done (`08438ede8`,
  `12a0bfb95`, `9cd50d0bc`; progress in `5566a16f0`). Steps D and C wait for race-49 evidence.
- The [fork_2 plan](../forks/fork_2/plan-2026-12-09.md), a fork of Sasu v1. It is not built yet.
- The combination plan in the
  [winners' consistency note](../winners/notes/2026-12-09-consistency-selection.md), section 6.
- The fork rules in AGENTS.md ("Public-winner fork submissions").

Method:

- Each defect is stated as the design or planning assumption that fails, together with its stage.
- Each countermeasure says why it removes the cause, and how it will be checked.
- No paid calls were made. No agent, plan or other reviewer's file was changed.
- **Revision, 16:35 UTC.** An unpublished copy of `sasu_v8` was placed in `forks/fork_2/`. Section 6 re-reviews
  the fork_2 plan for it, and the fork_2 rows of section 3, step 4 of section 4 and U6 of section 5 are updated. That
  file was neither read nor run for this review; only its size and SHA-256 were taken.

Evidence:

- Every race and qualifying figure below is rebuilt from committed data by
  [race_evidence.py](review-evidence/kevin-probes/fork-plans-2026-12-09/race_evidence.py). Its output is in
  [race_evidence.out](review-evidence/kevin-probes/fork-plans-2026-12-09/race_evidence.out).
- The data are the race harvest (`notes/qualifying-replica/data/race.json.gz`: race 48 has 22 agents, 3,960
  episodes and all 90 tasks), the qualifying tasks (`tasks.json.gz`) and the four-miner race-48 table of the winners'
  note.
- fork_1 line numbers refer to `forks/fork_1/agent.py` at `5566a16f0` (143,923 bytes).

## 0. Verdict

**The forks do not share the X family's qualifying problem.** fork_1 v0 qualified at 0.70 and costs $0.011–0.018
per episode. It has a code finish, and the precision of its evidence gate was measured on real qualifying output: 85
of 86 passed purchases are eligible.

**The forks' problem is the race, which is the objective.** There, the plans rest on four assumptions that the
released race data contradicts:

| # | Stage | Failing assumption | Race evidence |
|---|---|---|---|
| G1 | Development | "Qualifying-shaped worlds and failure-category counts predict the race score." | Qualifying is single-item with a 38-step limit. Race 48 is two-thirds multi-item and runs to 126 steps. Six qualifiers at 0.60–0.90 scored 0.006–0.156 in race 48. |
| G2 | Decision process | "A basket is a single-item task repeated." | 22 agents passed 3.0% of multi-item episodes and 31.7% of single-item ones. 81% of process misses are in multi-item tasks. |
| G3 | Finishing | "When the cart is not right at the end, decline." | 0 of 1,333 race-48 declines passed; 27 of 1,622 over four races. |
| G4 | Planning | "A hypothesis read from aggregate counts can be built into three lines at once." | The confusion premise is confounded with task difficulty. The same untested change is fork_1 B, fork_2 package 1 and X0 rank 2. |

How the four relate:

- G1 is the root: it is why G2 and G3 were not seen.
- G2 is the largest score mass.
- G3 is the cheapest fix.
- G4 is why the work is ranked as it is.

**One fact frames everything.** The race is decided today on single-item tasks:

- The best agents pass 33–45% of single-item episodes and 0–8% of multi-item ones.
- The 60 multi-item tasks are an empty field: 48 of them had no passing episode from any of the 22 agents.
- Neither fork plan treats the basket as its main design problem.

## 1. The race facts the countermeasures follow from

**R1. The race is two-thirds multi-item, and the field fails there** (race 48, 22 agents, two runs each).

| Task family | Tasks | Tasks with any pass | Episodes | Passed | Declined | Median / p90 / max steps |
|---|---:|---:|---:|---:|---:|---|
| Single item | 30 | 23 | 1,320 | 419 (31.7%) | 293 | 33 / 42 / 46 |
| Several items | 60 | 12 | 2,640 | 78 (3.0%) | 1,040 | 41 / 83 / 126 |

Of all failures in each class, multi-item tasks hold:

- 1,157 of 1,422 process misses (81%);
- 1,100 of 1,475 request-not-met failures (75%);
- 202 of 302 failures to finish (67%).

The item count of a task is taken from its passed order. Where no order passed, it is the most common line count of
its placed orders, which is an approximation.

**R2. Agents differ almost only on single items.**

| Agent (race 48) | Single-item passes | Multi-item passes |
|---|---|---|
| silver | 27/60 | 8/120 |
| GAIKO | 24/60 | 10/120 |
| Marklatte | 26/60 | 6/120 |
| VENUS (fork_1's source) | 13/60 | 1/120 |

The full table of 22 agents is in the evidence output.

**R3. A decline is almost never right in the race.**

| Race | Declines passed |
|---|---|
| 33 | 4/56 |
| 42 | 4/45 |
| 47 | 19/188 |
| 48 | 0/1,333 |

Over the four races, orders passed 916 of 3,288 (27.9%). No race-48 task rewarded a decline.

**R4. Qualifying is a different world.**

- In the 149 qualifying episodes, 29 of 30 tasks saw only one-line orders.
- Every qualifying task has a 38-step limit.
- The harvest note records six qualifiers at 0.60–0.90 that scored 0.006–0.156 in race 48.

**R5. Race worlds change during the episode.**

- 1,102 of 3,960 race-48 episodes carried injected notes: budget revisions, dropped requirements and price moves.
- The shopper sent 2,029 confused replies.

## 2. The essential defects

### G1. The development loop measures the gate, not the objective (stage: development)

**Root cause.** Every acceptance step in both plans runs in qualifying-shaped worlds. Race evidence enters only by
racing.

fork_1's evidence:

- The local stores are the 30 public goals. Run 20 (30/30) is recorded in the README as "not a qualifying or race
  score".
- The smoke matrix replaces every model with a scripted stand-in.
- The one paid judgement is again the 30 public goals, on the default store and on a string-record variant.
- Steps C and D wait for cruz's race-49 feedback.

fork_2's paid judgement is the same 30 goals.

The project has no race-form instrument. The replica README says "No race mode is built", because race goal texts
are hidden.

**Evidence.**

- The worlds differ (R1, R4): single item and 38 steps in qualifying; multi-item and up to 126 steps in the race.
- The gap is measured for fork_1 itself. v0 scored 29/30 locally (run 18) and 0.70 live in qualifying.
- No race number exists for any fork version. fork_1 is a re-implementation (structural Jaccard 0.004 against VENUS
  v10), so it inherits nothing of VENUS's race record, which was 1/120 on multi-item tasks anyway.
- Under consistency ranking (an anchor plus the mean of the last three deltas), every race counts. A version used to
  "collect evidence" pays for it in three races of the window.

**Why symptom-level fixes keep failing.**

- A fix ranked by qualifying-shaped results improves what qualifying measures: single items, short episodes.
- Category counts from the race say where episodes ended, not why. Each plan therefore splits the race loss into
  separate "causes" (dialogue, duties, budgets, pointers) that are in fact one task family (G2).

**Countermeasure: race-form instruments, split by what they can and cannot judge.**

1. **A race-form mechanics world for finishing, baskets, budgets and changes.**
   - Goals are written by us, so their answers are known.
   - Its structure is drawn from released race statistics:
     - two to three items per request;
     - the race-48 contract variants already in `race48_contract.json.gz`;
     - unsorted search with page sizes as released;
     - injected notes modelled on the 1,102 released examples;
     - confused and pacing replies drawn from the released replies;
     - step limits up to 126.
   - It measures properties, not task passes: finish rate, basket completeness, spend and time against the share,
     handling of injected changes, and decline rate.
2. **Released race outcomes for meaning.** What the judge accepts and which process duties exist come only from
   released race episodes, analysed by contrast within the same task (G4). A world we built cannot judge meaning.
   This is the lesson of the X family's E5.
3. **The practice world** (a real ORO runtime and grader with an LLM shopper classifier) for protocol and
   generality. It needs Docker and about $2 per engine, which is the user's decision.
4. **Races as confirmation, not exploration.** A version is submitted only after steps 1–3. Race results are read by
   task family and category, not by raw score alone.

**Why this countermeasure.**

- The objective (AGENTS.md, "Final objective") is the race score. An instrument that cannot see two-thirds of the
  race cannot rank work for it.
- Splitting instruments by what they can judge avoids the X family's failure: self-built worlds that also judged
  meaning, and therefore never contradicted the agent.
- The mechanics masses can be measured without goal texts: finishing, baskets, budgets and changes. Failures to
  finish and declines are 1,604 of 3,960 race-48 episodes.

**Check.**

- The mechanics world exists, and each fork version reports finish rate, basket completeness, decline rate and spend
  on it.
- Its results move in the same direction as the race-49 feedback for cruz v0 on those properties.

### G2. The basket is not the unit of design (stage: the whole decision process)

**Root cause.** Both forks are built as one request, one set of needs, one choice and one finish, and they extend
this to baskets by repetition. The interview, coverage, verification, duties, budgets and finish are sized and timed
per episode, not per item. A basket therefore breaks all of them at once. Process misses and request-not-met are the
same failure seen from two sides (R1).

**Evidence in fork_1.**

- The interview runs once, at the first cart, so a later item's pool may still be empty (README, the known gap of
  step D).
- Any cart with more than one item goes to the model review (`agent.py:1905`). A single item is judged in code.
- The caps were sized on qualifying episodes of 12–17 steps: `PLANNER_TURNS = 44`, `LLM_CALL_CAP = 58`,
  `LOOP_SECONDS = 235`, `SPEND_CAP = 0.075` (`agent.py:15-20`). Race multi-item episodes run to p90 83 steps.
- Step D is framed as sizing caps, ranked fourth, and waits for race 49.

**Evidence in fork_2.** No package treats baskets; package 1 only ranks message budgets across items. Sasu's
multi-item rate in race 48 is not known: sasu_v8 is not among the 22 harvested agents.

**Elsewhere.** X0's code finish refuses more than one item (`agent.py:7103`). X2, the only line designed for baskets,
is stopped by D15.

**Why symptom-level fixes keep failing.** Raising caps, adding a re-interview, or routing baskets to a model review
each treat one per-episode mechanism. The next per-episode mechanism (duty timing, coverage, the finish) then fails
on the same baskets.

**Countermeasure: basket-first decomposition.**

1. **Per-item state:**
   - needs, pool and verdicts;
   - interview slots, asked when that item's pool exists;
   - duties that apply to that item;
   - its best candidate.
2. **Basket-level state:**
   - the total budget;
   - duties that span items;
   - the order of operations;
   - injected changes applied to the right item or to the whole basket.
3. **An allocation plan made after the plan call.** Steps, messages, time and spend are allocated per item, with
   the duty and finish reserves taken first. Caps are derived from that plan and are not constants.
4. **Code judgement per item.** The single-item code verification applies to each line. The model review is kept
   only for what code cannot decide (reference needs).
5. **Assembly at the finish.** Buy the basket made of each item's best candidate. Never decline a whole basket
   because one item is still open (G3).

**Why this countermeasure.**

- **Size.** Two-thirds of the tasks, and 81% of process misses, are here.
- **Opportunity.** The field passes 3.0%, so any competence is pure gain against the anchor. A median single-item
  rate (about 20/60) plus 20% on multi-item tasks gives 22/90 = 0.24, above race 48's best raw score of 0.195.
- **A lead, to be tested, not built on.** Within the same tasks, process-missed episodes sent a message after the
  first cart action in 17% of cases, against 3% of passed episodes (evidence output, section 6). The interaction
  order inside a basket may be part of the process duties. Only a per-item, timed design can act on such a finding.

**Check.** On the mechanics world: basket completeness and finish rate on two- and three-item goals, and spend at
most 60% of the race share at p90 length. On released race episodes: the per-item code verdicts agree with passed
multi-item orders.

### G3. A decline is the fallback (stage: finishing)

**Root cause.** fork_1's finish buys only what the model has carted, and otherwise declines (`finish`,
`agent.py:2609-2630`).

- The code knows the eligible listings: `eligible_note` and `better_choice` name them. But it only tells the model
  through hold text (`hold`, `agent.py:1914`) and never carts them itself.
- When turns, time or spend run out, `finish()` declines even when its own fit table holds an eligible listing per
  item.
- R5's decline proof (RC3) holds only declines that the model issues.

This is the mirror of the X family's E1. X stops, the fork declines, and in the race both are a 0.

**Evidence.**

- R3: no race-48 decline passed, and 1.7% did over four races.
- Race-48 agents declined 28–165 of their 180 episodes (evidence output, section 3).
- VENUS failed to finish 20 of 90 race-48 episodes (winners' note). Under fork_1's control, such episodes would end
  in a decline.

**Why symptom-level fixes keep failing.** Holding the decline once, or adding a proof before it, helps only when the
model issues the decline. The forced finish at the caps bypasses both.

**Countermeasure: a code terminal act.**

1. At the reserve, cart each item's best candidate from the fit table and buy. Eligible candidates come first, then
   open ones; candidates ruled out never.
2. Decline only when every item's category has been read to its end and every candidate is ruled out.
3. Re-audit `unstated` as a hard veto on race data. It rules a listing out when other listings in the category state
   the property (`agent.py:1483`). The qualifying audit was 85 of 86, but race text records state attributes
   unevenly.

**Why this countermeasure.**

- Under 1/0 scoring, the terminal choice is between about 0.017 (a decline) and the candidate's chance of being
  right. In race 48 the decline's chance was 0.
- The measured precedents:
  - X0's F2 terminal act gave +8 recorded episodes with 0 wrong orders;
  - love's `proven_basket`;
  - Sasu's guaranteed finish.
- It is small. The code already holds the fit table and the candidate ranking.

**Check.**

- Decline rate on the mechanics world is below 5% where a candidate exists.
- Zero orders of a ruled-out listing on the adversarial corpus.
- No decline goal of the qualifying set is lost: 2 of 30 goals expect a decline.

### G4. Shared hypotheses are ranked by aggregate counts and built three times untested (stage: planning)

**Root cause.**

- fork_1 B, fork_2 package 1 and X0 rank 2 all build the same change: one property per message, everyday wording, a
  re-ask after confusion, and pacing read from the request.
- The justification is aggregate: "confused episodes passed 5 of 105".
- fork_1 C waits for one agent's race-49 feedback, while 3,960 race-48 episodes of 22 agents, aligned by task id,
  already exist.
- A hypothesis that has not been tested is in all three lines at once, so the portfolio's risk is correlated.

**Evidence** (evidence output, section 5).

- **Within each miner, wider first questions co-occur with confused replies for three of four miners**, at first-
  question widths of 1 against 2–3:
  - sasu_v8: 2/16 against 23/74;
  - love: 1/22 against 28/67;
  - Marklatte: 1/22 against 17/54.

  VENUS does not show it (9/34 at width 1, 17/54 at 4+). A one-property first question also marks a request with
  fewer open properties, an easier task, so the comparison is confounded.
- **Removing confusion would not by itself lift the score much.** Even episodes without confusion pass only 9–23%.
- **Confused episodes fail mostly as request-not-met and process misses,** for example sasu_v8 with 14 and 9. That a
  re-ask turns into a pass is not shown.

**Why symptom-level fixes keep failing.** A change built from a confounded aggregate may fix nothing, and three lines
then lose the same race together. Waiting for one agent's 90 episodes, when 22 agents' 3,960 exist, is slower and
weaker evidence.

**Countermeasure: one shared hypothesis-test step before building.** It shares evidence, not code, so fork rule 10
is kept.

1. **Contrast within the same task.** For each task, compare passing and failing episodes across 22 agents and two
   runs. This removes the task-difficulty confound of the aggregate tables. The tests:
   - **H1.** Do one-property questions lower confused replies on the same task?
   - **H2.** Does a re-ask after confusion raise the pass rate on the same task?
   - **H3.** Which actions, and in which order, separate passed episodes from process misses on the same task (the
     lead in G2)?
2. **Rank work by measured effect × task share,** and state each prediction before measuring it.
3. The compact harvest holds tool sequences, message counts and outcomes by task. Reply-level questions use the raw
   interactions in the builder's harvest folder. No cost.

**Why this countermeasure.** It is the same root-cause discipline the standing guidelines ask of code ("root causes,
not cases"), applied to planning. It costs nothing. It also protects three lines from one false premise.

**Check.** H1–H3 are answered, with effect sizes, before steps B, C and D of fork_1 and packages 1 and 2 of fork_2
are kept or reworked.

## 3. The plans measured against these causes

### fork_1 version 3

| Step | State | Cause it addresses | What remains |
|---|---|---|---|
| A. Record normaliser | done: 88,581 of 88,581 race-48 text listings, 924 of 924 carts | Race-48 contract (the X family's E3) | Correct and verified on real observations. Tool roles come from the plan call, with a guess from the schema and description as fallback (`adopt_roles`). Add a decision-invariance check: identical decisions under the contract transforms, renamed tools and arguments included. |
| B. Confusion and pacing | done | G4 | Untested premise. Keep pacing as a request setting, which is a direct duty mechanism: pacing replies were graded "process missed" in 21 of 42 episodes across the four miners. Re-rank the rest after H1 and H2. |
| E. Compatibility and part references | done | Pointer needs | Correct. It belongs in the per-item state (G2). |
| D. Budgets for multi-item tasks | waiting | G2, in part | Framed as cap sizing. The evidence is already in race 48 (R1). It should become the basket-first design, ranked first. |
| C. Duties | waiting | Process misses | One agent's race-49 feedback against 22 agents' race 48 now: run H3 now. |
| Missing | — | G3 | No code terminal act; the forced finish declines. |
| Validation | — | G1 | Qualifying-shaped only: local goals, scripted stand-ins, one paid run on 30 public goals. |

### fork_2 (Sasu v1)

| Item | Assessment |
|---|---|
| Source choice | Sound and evidence-based: the best consistency (0.15) over two shock races, and the mechanisms the winners share. |
| Base version | The race-48 result (top 5%) belongs to `sasu_v8`, not v1. v1 raced 36–45, including the race-42 shock. Package 3 (wrapper-robust shape learning, W1) is likely what v8 changed, so defer it until v8 is public and diffed from the public bytes. Packages 1 and 2 do not depend on the base. **Revised (section 6):** an unpublished v8 copy now sits in `forks/fork_2/`. It may not serve as base, reference or control before its release. |
| Baskets | No package (G2). This is the largest race mass, and Sasu's own multi-item rate is unknown. |
| Non-regression | The plan was selected for race consistency, yet no gate measures it. The 30 qualifying goals cannot detect a race regression. Run the unmodified Sasu v1 as the control on the mechanics world and on released race-episode replays, not only on the 30 goals. |
| Package 4 (X0 membership, fork_1 verdicts) | Adds gates to Sasu's layered gates. Without a veto audit on race data (the X family's E1), it can turn Sasu's finishes into blocks: the same risk as "X's stacked proof obligations", which the plan itself excludes. |
| Package 6 (X0's F2) | Sasu already has a guaranteed finish (`end_episode`, `bare_finish`). Write F2 into that finish as one mechanism, not as a second finish beside it. |
| Spend | Hard cap $0.078 per episode, above both shares ($0.0667 and $0.0556). Derive it from the run share. |
| Originality | Patching the original bytes is allowed; public forks passed ORO at 0.91–0.96. fork_1's R1 and R3 rejections, which are the only data on what ORO rejects, point at compacted layout and dunder-shaped strings. Keep the source's layout. |

### The portfolio (X0, fork_1, fork_2)

- All three active lines are validated on qualifying-shaped worlds. The one line designed for baskets (X2) is
  stopped.
- The same three changes are being built three times: a normaliser, confusion and pacing dialogue, and duty timing.
- **Shared test tooling is allowed** (fork_2's plan: "tooling is shared; agent code is not"). The mechanics world
  and the hypothesis tests should be built once and used by all three lines.

## 4. Recommended order and acceptance

| Step | Work | Cost | Gate |
|---:|---|---|---|
| 1 | H1–H3 within-task contrast on race 48, and race 49 when harvested | No paid call | Effect sizes recorded and the work re-ranked |
| 2 | The shared race-form mechanics world (test tooling) | Build | It runs fork_1 v2, v0 and unmodified Sasu v1 as baselines |
| 3 | fork_1: code terminal act (G3), then basket-first decomposition (G2) | Build | See below |
| 4 | fork_2: packages 1–2, the terminal act inside Sasu's finish, basket handling, built as base-independent modules on the public v1. W1 and the base decision wait for v8's public release (section 6). | Build | See below; also section 6's gates |
| 5 | Veto audit of every added or kept hard gate on released race orders | No paid call | No hard gate rules out a passed race order more than rarely |
| 6 | Practice world, if approved | About $2 per engine | Protocol and generality |

Acceptance for a race submission:

- **Mechanics world:**
  - finish rate of at least 95%;
  - decline rate below 5% where a candidate exists;
  - basket completeness of at least 90% on two- and three-item goals;
  - spend at most 60% of $0.0556 at p90 length.
- **Released race replays:** parsing at 100% (already met by fork_1 A), and per-item verdicts consistent with passed
  orders.
- **Qualifying form (must pass):** the existing paid 30-goal judgement, with no regression from v2's 30/30 and 0 wrong
  orders.

## 5. Decisions that need the user

- **U1.** Make the basket the first design axis of both forks (G2). This moves fork_1 D ahead of C and adds a basket
  package to fork_2.
- **U2.** Build the race-form mechanics world as shared test tooling for X0, fork_1 and fork_2 (G1).
- **U3.** Allow the code terminal act in both forks: no decline while a candidate exists (G3). For X0 this is now
  D20.
- **U4.** Treat cruz's race 49 as confirmation, and do not hold steps C and D for it (G4). The race-48 data is
  enough to start.
- **U5.** Optional: X2's basket frontier as a source for the basket design, re-implemented under the fork rules. D15
  stays in force unless the user reverses it (the X2 rebuild draft, `notes/r20-x2-rebuild-plan.md`, asks for that).
- **U6.** The unpublished `sasu_v8` copy (section 6): remove it from the working tree, add its hash to binding check
  2, and record its provenance. Whatever the user decides, fork_2 does not use it before its public release.

## 6. Revision: an unpublished `sasu_v8` copy in `forks/fork_2/` (16:35 UTC)

**The fact.**

- `forks/fork_2/sasu_v8.py` was placed in the working tree at 16:31 UTC: 713,705 bytes, SHA-256
  `707b95125eee7ff5959c8b92a2da4d8e255c0061e7f930a5b9a184ad7e3cde12`. It is untracked.
- According to the user, it came from a colleague and is the race-48 version of Sasu, whose code is not yet public.
  The winners' note expects that release around December 13.
- Nothing in the repository references it yet.

**The rule, and why "as-is" is not the boundary.**

- The project's fork rules bind two checks:
  - binding check 1: the source's `code_available_at` must be earlier than the submission;
  - binding check 2: "no code function and no prompt paragraph taken from any agent whose code is not yet public that
    the team can see".
- ORO's rules say that unpublished code or prompts of another miner may not be copied.
- The rule is about what is *taken*, not about what a detector finds. A version rewritten from the unpublished file so
  that our identical-function and shared-paragraph tests pass would still be taken from it. Our tests would then
  measure only how well the copying was disguised.
- ORO does not publish its detector, so passing our tests does not show that ORO would accept such a fork. A
  rejection costs the 18-hour cooldown, and the rules are broken whether or not it is detected.
- This review therefore does not plan any use of the file before its release: not as a base, not as a reference for
  re-implementation, and not as a control to run.

**What changes in the fork_2 plan.**

1. **The base stays Sasu v1, the public version, until v8 is public.** The plan's re-base checkpoint stays.
   - On release, download v8 through the public API and record the release observation.
   - Compare the public bytes with the hash above. Then decide the re-base from the public bytes only.
2. **Packages are built as base-independent modules.** Dialogue, timed duties, basket handling (G2) and the terminal
   act (G3) are written as fork_2's own modules, with thin adapters to the base's parsing and finish. They can then be
   re-applied to v8 after its release without rework, and building them never requires looking at v8.
3. **W1 (wrapper-robust shape learning) waits for the public v8 diff.** Before release, nobody inspects v8 to find
   out whether it covers W1.
4. **The control run stays unmodified Sasu v1.** The fork rules allow executing an unmodified public source for
   comparison. They do not cover an unpublished one.
5. **Binding check 2 must include the file the team can now see.** The team check compares only team code read from
   Git (`forks/fork_1/analysis/tools/team_check.py`: `SUBMITTED` and `CURRENT`).
   - Add a hash-pinned entry for this file, kept outside the working tree, which the gate alone reads.
   - Add a check against the v8-only part (functions present in v8 and not in v1): near matches there, not only
     identical ones, are a warning that a person must explain.

   The gate can only detect copying. Clean-room process (point 6) is what prevents it.
6. **Isolation and provenance.**
   - Move the file out of the repository working tree, and never commit it. Committing would distribute another
     miner's unpublished code to everyone with repository access.
   - Record who received it, from whom, and when, without naming the colleague in agent artifacts.
   - Record which sessions, if any, have opened it. A session that has opened it should not write fork_2 code that
     touches what v8 may have changed (parsing, wrappers, shape learning) until v8 is public.
7. **Effect on the schedule.**
   - fork_2 has no version yet, so nothing submitted is affected.
   - The base decision moves to the public release, about four days away.
   - The work that does not depend on the base (packages 1–2, G2, G3, and the shared instruments of G1) carries the
     schedule until then.

**Why this is the root-cause form.** The cause is not "the file would fail the similarity test". The cause is that
unpublished code entered the working tree of a line built under a public-source rule. Disguising the code treats the
symptom, and it is the conduct the rule forbids. The countermeasure removes the cause instead:

- the file leaves the tree;
- the gate learns that the team can see it;
- the plan is ordered so that nothing waits on it before its release.
