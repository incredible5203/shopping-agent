# fork_2 update plan: agent v13 (draft for review, December 12, 2026)

Kevin's session. **Status: draft for the three reviews, with the user's decisions of December 12 recorded (section
7).** No part of it is built. The build starts on the user's confirmation after the reviews.

**The drafting instruction** (translated): "Commit the recommended update options as the v13 update plan draft. The
three reviews will examine the current v12 and the plan draft together."

**The user's decisions on it** (translated): "The control-copy run and the paid measurements are to be tried. Whether
v12 is submitted will be decided by how far v13 gets; for now it stays a candidate. For the remaining items, reflect
the recommendations in the plan and commit."

**The starting point.**
- **v12** (`agent_v12.py`, `4569ca72…`) is frozen and is the submission candidate. It is v8 with the source's
  question-width and lead rules (C1 removes P-D, C2 reverts A').
  - [Plan](update-plan-agent-v12-2026-12-12.md), [build log](build-log-agent-v12.md).
  - The v8-to-v12 diff is five places in three functions.
  - Every offline check gives v8's output, except `source_width` (10/10, v8 0/10) and `interview` (1/4, no longer a
    gate).
  - Smoke on the exact bytes: replica 30/30, held-back reveals 7/8, baskets 20/24.
- **The race analysis** behind both plans:
  [failure-mechanisms-race51-2026-12-12.md](analysis/failure-mechanisms-race51-2026-12-12.md) (races 49-51, public
  feedback).

**What v13 is.** v13 is a programme in two stages:
- **First, an instrument and three analyses, with no agent change.** The largest losses are field-wide, and no
  instrument the line has can judge a change aimed at them.
- **Then agent changes**, only those the analyses support.

**The principle.**
- As in every plan: a change removes a defect seen in two or more races (worlds), at its cause, with no tuning to one
  race's wording or catalogue.
- **Learned from race data, judged on a held-out race.** Anything learned from race records is built on races 49 and
  50 and judged on race 51 before it goes into the agent.
- **One change at a time**, each judged against v12 on the race-shaped instrument. Changes that move toward the source
  are preferred.
- **No layer comes back without race evidence**, including those v12 dropped.

## 1. What the race data say, and what is not yet known

| Finding (races 49-51) | Evidence | What is not known |
|---|---|---|
| **The wall is the several-item tasks.** The field passes 48-66% of one-item tasks and 9-15% of several-item tasks; the tasks no run passed are almost all several-item (47/52, 33/36, 38/39) | Analysis 4, 10b | Which question policy draws out more there |
| **The shopper's subject is an (item, property) pair.** A held-back property asked of the item that holds it gets a stated requirement in 64-72%; asked of another item, a confused reply | Analysis 10a | How an agent should choose the pair with 2-3 messages |
| **A confused reply in a several-item task mostly means "nothing I hold".** A question naming no held-back property got a confused reply in 50/68/82% of several-item cases and a no-preference reply in one-item tasks | Analysis 4 | Whether reading it that way, and moving on, gains anything |
| **Requirements no run draws out.** In several-item tasks of races 49 and 50, 59% and 57% of the failures after hearing every known held-back requirement were process misses | Analysis 10b | Which property they are on, and how the request hints at it |
| **Race 51's declines.** Accepted listings never shown; on the same query, passing runs found them on the 9th call | Analysis 10c | Whether this recurs; deep paging by habit does not help |
| **P-D**, now removed in v12 | Analysis 5 | Its race effect after removal (v12's next race) |

## 2. Stage one: the instrument and the analyses (no agent change)

**The order** (recommended, recorded as decided in section 7):
1. M1 and A1's analysis of the public race records start together. A1's first step needs no instrument.
2. A3's incidence counts run alongside. They are free and read only the public records.
3. A1's judging on M1, A2's planner work and every stage-two change wait until M1 has reproduced the race (M1's
   validation below).

### M1. A race-shaped offline check: the several-item subject shopper

**Why first.** Every candidate in A1-A3 acts in several-item tasks. Neither the qualifying replica nor the four-goal
baskets reproduce the race's several-item shopper.

**The shopper, from race measurements:**
- Subjects are (item, property) pairs: each item's held-back properties ("points") and decoys.
- A message counts for one subject.
  - A question naming no subject gets a confused reply in a several-item task, and a no-preference reply in a
    one-item task.
  - A decoy gets a no-preference reply.
  - A point gets its stated requirement.
- **A question naming two or more subjects** is answered in one of two dialects, both run:
  - **Pacing:** it gets a pacing reply, as in races 49 and 51.
  - **One answered:** one of the named subjects is answered, as in about half of race 50's cases (50%, with 45%
    pacing). The practice-world code's label model answers the first listed one.
- Reveal rates by position are calibrated to races 49-51 with the dialect-free reader (`analysis/tools/shopper_replies.py`),
  replacing `race_shopper.py`'s phrase-list calibrations.

**The tasks:**
- Several-item tasks with known points: the four-goal baskets of the qualifying replica (each goal's hidden needs) and
  the D44 practice-world tasks, combined two to four per request.
- Message limits of 2 and 3, as in the races.
- The agent's request reading and plan come from recorded planner outputs. Baskets have none, so one planner probe on
  the basket requests is needed (paid, about $0.10-0.20; section 5).

**The instrument must reproduce the race before it judges anything:**
- the confused share by task shape (about 0% in one-item tasks, 50-80% in several-item tasks);
- the direction of v8 against v12: more held-back properties never asked under v8 in several-item tasks;
- the control copy and v12 asking alike in several-item tasks, since v12 restored the source's question rules there.

**It reports, per agent version:** points drawn out per run, messages used, and the reply classes, by dialect.

**What it is not.** It is our measurement code, built from public race data and D44 data. It does not run the world
code, does not reimplement the grader, and nothing from it is copied into the agent.

### A1. Question allocation in several-item tasks (from the public race records)

**The question.** With two or three messages and two to four items, which allocation draws out the held-back (item,
property) pairs?

**The candidates, judged on what the field actually sent and heard:**
- **R1 (v12, the source):** stack the item's next properties; after a pacing reply, ask the first alone.
- **R2:** one stacked question per item before any item gets a second.
- **R3:** after a confused reply in a several-item task, move to the next item or the next properties, never re-ask
  the same ones.
- **R4:** a per-category prior of the properties that tend to be held back.
  - Built on races 49 and 50, judged on race 51.
  - It is kept only if it beats the hold-out baseline. It is a store-category statistic, not one race's wording.

**The method.**
- **Within-task comparisons** of the field's runs that followed each candidate's pattern: held-back pairs drawn out
  and passes.
- **Then on M1**, with the agent's own interviewer.

**A candidate goes forward only if** its sign holds in at least two races and in the hold-out, and on M1 in both
dialects.

### A2. Hints to properties (requirements no run draws out)

**The question.** How does a request's hint sentence point at a held-back property? This revisits D3 and Q5, earlier
deferred: for a hinted property, prefer the key whose values are kinds.

**The data.** The 13 requests with known points and request texts (six practice-world, seven qualifying replica), and
the D44 practice-world tasks.

**The method.**
- The planner's choice is measured offline on the recorded plans first.
- One paid planner probe follows, if a candidate rule needs it (about $0.20).
- The rule is developed on the qualifying requests and judged on the practice-world requests, which are held out.

**A rule goes forward only if** it reaches more points on the held-out requests and on M1, without fewer elsewhere.

### A3. Triage of the v8 defects v12 brought back

v12's base is v8, so the review findings v9-v11 had fixed are present again:

| Group | Fixed earlier by |
|---|---|
| Approval and order: a reserved approval message, a requirement stated at approval checked before buying, a changed basket approved again, R-A to R-C | v9 P1-P5, v10 F4 and R-A to R-C |
| Reply reading: grounding with units and item ownership; the quiet path only on a positive no-preference reading | v9 H1-H2, v11 G3-G4 |
| The purchase boundary: line ownership, count mending, a check at every dispatch, the ten-times rule | v11 G1 |
| Codex's unresolved items: a partial add booked as the command's quantity, fees in the payable total, numeric stock counts, line ownership in several-item baskets | v11 plan section 4 |

**The method.**
- For each group, measure its incidence in races 49-51:
  - how many tasks carry an approval duty, and how the runs that met or missed it ended;
  - orders with a line of uncertain ownership, fees, partial adds.
- Then compare `train` with `sasu_v8` and the field on those tasks.

**A group comes back only if** the races show a loss it would remove.
- It comes back as one change, rebuilt from the code the reviews confirmed sound, with the reviews' later findings
  on it fixed.
- R-A to R-C were the user's own decisions. Their return is put to the user with the triage result.

## 3. Stage two: agent changes (only what stage one supports)

**Every candidate change from A1-A3 is judged against v12, one at a time:**
1. **M1 in both dialects:** points drawn out, with no loss in one-item tasks.
2. **Every offline check:** v12's outputs are unchanged except where the change is meant to act.
3. **The paid smoke on the exact bytes:** the replica and the four-goal baskets, as a safety check with v12's
   stop conditions.
4. **Freeze**, then the three reviews.

**Housekeeping in the first v13 build.** Delete `CartFit.unheld_kinds`, the source's function, which has been unused
since P-C (`d2447ed6f`) rewrote its only caller. Fork rule 2 says a removal must not leave unreachable code. The
similarity check found it ([build log v12](build-log-agent-v12.md), originality section).

**The `sasu_v8` control copy** (`control/agent_v8.py`) makes M1 a paired comparison against the source.
- **The user's word.** AGENTS.md says "Do not execute the archived agents to inspect them". The user approved running
  the copy for measurement on December 12 (section 7), as on December 10 for the paid comparison in the README.
- **How it is run.** It is an unmodified measurement subject:
  - its bytes are not edited and stay checked against their hash;
  - it runs only inside M1 and the paid comparisons of this plan;
  - nothing from it is copied into the agent.
- **What it needs.** Its own planner recordings, because its request-reading and plan prompts differ from fork_2's
  (section 5).
- **What it is for.** Each stage-two candidate is judged against v12 and against the control copy, so a change cannot
  pass by beating only our own earlier version.

## 4. Watch items (no change now)

- **E1. Race 51's never-shown declines** (analysis 10c). Re-measured in the next race. A paging rule is considered
  only if the pattern recurs and separates passing runs from failing ones.
- **E2. The `ruled_out` veto and `late_ruled_decline`.**
  - The offline replay falsely ruled out 11 of 293 accepted listings.
  - The race shows no ending-stage cost against the source: race 51, 15 against 16; race 50, 3 against 2.
  - The decision is revisited if the next race shows one.
- **E3. v12's own race, if submitted.** v12 stays the submission candidate, and whether it is submitted depends on how
  far v13 gets (section 7). If it races, its runs are traced with the same tools (`field_divergence.py`,
  `properties_per_run.py`, `message_yield.py`). This is the real test of C1 and C2: whether several-item runs ask as
  many distinct properties as the source, and whether held-back properties are still left unasked.

## 5. Operations and spend

**Before any submission** (unchanged from the v12 plan):
- the inference account's balance against a race cycle (about $6.5 expected, $10 at worst);
- no local paid run on that account while a race runs.

**The 402 handling.** In-flight 402 refusals are retried without setting `no_credit` (`agent_v12.py`, from v8).
- **Not built in v13** (recommended, recorded in section 7). Its benefit is limited, because race 51's outage came
  from the account balance. The operational checks above come first.
- It is reconsidered only if those checks cannot secure the account for a race cycle.

**Spend.** D-F2-1 is at $12.8414 of $13.50, so $0.6586 is left.

| Item | Estimate |
|---|---|
| M1's planner recordings for v12 on the basket requests | about $0.10-0.20 |
| M1's planner recordings for the control copy (the basket requests and the 13 known-point requests) | about $0.10-0.30 |
| A2's planner probe, if needed | about $0.20 |
| One stage-two smoke on exact bytes | about $0.47, under caps of $0.82 |

**How stage one is paid for.**
- The paid measurements are approved for trial (section 7), and every run is recorded with its command, bytes, cost
  and result.
- Stage one is planned within the remaining $0.6586, in this order: the recordings for v12 and the control copy
  first, then A2's probe.
- If the recordings cost more than estimated, A2's probe waits. A raise is then asked for with the measured cost.
- A stage-two smoke needs a raise, asked for with the candidate.

## 6. For the three reviews

The reviews examine v12 and this draft together. The questions this session most wants checked:

**v12:**
1. Does the diff change anything beyond the intended functions? For example:
   - `lane_asked` is still written but no longer read;
   - the single-question mode after a pacing reply now applies in several-item tasks too.
2. Do any of the v8 defects v12 brought back (A3's table) carry a race-relevant risk large enough to restore before
   v12 is submitted, rather than through A3?

**This draft:**

3. Is M1's shopper faithful to the race measurements, and are the two dialects the right bracket?
4. Is the hold-out design for A1's R4 and for A2 adequate to keep race-learned rules from fitting one race?
5. Is A3's triage the right test for bringing a dropped layer back?
6. What is missing from the list of deferred items?

## 7. Decisions recorded (the user, December 12)

| Item | Decision |
|---|---|
| Running the `sasu_v8` control copy for measurement | **Approved for trial** (section 3) |
| The paid measurements of stage one | **Approved for trial**, within the remaining budget; a raise is asked for when needed (section 5) |
| v12 | **Stays the submission candidate.** Whether it is submitted is decided by how far v13 gets |
| The scope and order of stage one | As recommended: M1 and A1's record analysis together, A3's counts alongside, the rest after M1's validation (section 2) |
| R-A to R-C | As recommended: they come back only if A3 shows a race loss they would remove. The triage result goes to the user before any return |
| The 402 handling | As recommended: not built in v13; the operational checks come first (section 5) |
| The watch items E1-E3 | As recommended (section 4) |
| The plan's status | A draft for the three reviews, which examine v12 and this plan together. The build starts on the user's confirmation after them |
