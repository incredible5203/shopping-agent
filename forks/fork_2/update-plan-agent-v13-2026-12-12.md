# fork_2 update plan: agent v13 (revised after the three reviews, approved, December 12, 2026)

Kevin's session.

**Status: approved as revised.** The user's instruction (translated): "I approve the v13 plan revision. Correct the
records. Whether v12 or v13 is submitted will be decided by when v13 is complete, and the paid checks needed are
approved."

**History.**
- **The draft:** `8210aa0b5`, `f4ce3f448`, `d0d70f64c`.
- **The three reviews** examined it with v12:
  - [Wesley's Claude session](../../notes/review-fork2-v12-v13plan-2026-12-12/review_KevinClaude.md);
  - [Codex](../../notes/review-fork2-v12-2026-12-12/v12-and-v13-plan-review_KevinClaude.md);
  - [Kevin's Claude session](../../notes/review-fork2-v12-2026-12-12/v12-v13-verified-review_KevinClaude.md).
- **This revision follows the [assessment](../../notes/review-fork2-v12-2026-12-12/assessment-kevin.md).** The record
  corrections it lists are made (`ea612f1e2`).

**The starting point.**
- **v12** (`agent_v12.py`, `4569ca72…`) is frozen. It is the submission candidate until v13 is complete.
- **v12 runs the source's question schedule** (C1, C2) **on fork_2's own lanes.**

**The principle.**
- **What a change may do.** It removes a defect seen in two or more races (worlds) at its cause, or returns a
  fork-only departure that has a measured cost.
- **Learned from race records, judged out of sample.** Anything learned from race records is fitted on races 49 and
  50, checked on race 51 retrospectively, and claimed only on a later race.
- **One change at a time** against v12, and against the source where it can be run. Source-ward changes are
  preferred.
- **No layer comes back without race incidence.**

## 0. What the reviews changed

| Draft item | Now | Why (assessment section) |
|---|---|---|
| E2, the `ruled_out` veto, a watch item | **The first stage-two candidate, and v13's main change** | Replayed at a single cause in all three races; the stage counts cited for "no cost" cannot see it (3) |
| M1, two dialects by race, calibrated on races 49-51 | **Rebuilt** on world types, per-task reply pools and hidden subjects; fitted on 49-50; validated free first; not needed for v13's build | Pacing is a world trait; each task has one reply pool; the old validation passed by construction (1, 3) |
| A1 (R1-R4) | **Closed with a negative result.** R4 dropped | R1 and R3 are v12's rules; R2 has no field contrast; no category recurs across races (3) |
| A2 | **A regression guard;** paid probe dropped | Its hold-out cannot accept a rule (3) |
| A3 | **Closed ("none")** with reopening triggers; R-A to R-C stay out | Zero race incidence of each group; Codex's witnesses kept on record (2, 3) |
| E3 | **Pre-registered** (section 4) for whichever version races | A race cannot test passes at this effect size (3) |
| Spend | Recorded plans reused; no A2 probe | The basket runs already hold their plans (1) |

## 1. v13: v12 with E2 resolved, and housekeeping

v13 is v12 with two kinds of change, and nothing else.

### E2. The `ruled_out` veto at checkout

**What it is.** A fork-only rule (P-A, from v0; `late_ruled_decline` from v8); the source has none of it. At checkout
it acts in three places:
- `ruled_hold` holds the checkout, swaps the line, or declines;
- the `late_ruled_decline` block in the checkout path declines at the last steps;
- `finish`'s `swap_ruled(..., loose=True)` stops a buy.

It uses `ruled_out`: a listing is ruled out when its record states an excluded value, holds another value for the
property, or leaves the property unstated while the shelf states it (the key-absent clause).

**The evidence** (Kevin's Claude session, replay of v12's own gate on the field's placed orders, each run's own heard
needs; `notes/review-fork2-v12-2026-12-12/evidence_KevinClaude/e2-veto/`):

| | Race 49 | Race 50 | Race 51 |
|---|---|---|---|
| Passing orders the veto would hold | 1 of 494 | 61 of 901 | 21 of 1,093 |
| Of those, ending in a decline or a swap to a listing no passing run bought | 1 | 49 | 15 |
| Failing orders it would rescue (a swap to an all-accepted cart) | about 0-1 | (replay) | 0 at the inferred steps; 1 with 20 steps left |

- **Clauses.** The key-absent clause acts in all three races. The own-value clause acts in race 50 only.
- **Realised cost.** `train` v2's own race-51 runs show no demonstrated veto action on an accepted line, so the
  realised cost is 0 to about 2 runs.

**The two arms.**
- **V1, source-ward.** Remove the veto's checkout actions: the three places above. The checkout returns to the
  source's model-judged path.
  - `ruled_out` stays where it ranks or filters candidates in the fill paths (P-A). There it is ranking evidence, as
    the v11 assessment recommended.
  - Code with no caller left is deleted.
- **V2, the narrow fix.** Keep the veto, but its key-absent clause no longer rules out a listing whose record states
  the wanted value elsewhere: in its title, its description, or under a differently named key.

**How the arm is chosen.** This is pre-registered here, before any arm is run.
- **The judge.** The replay engine on races 49, 50 and 51, run on v12, V1 and V2, on each run's own heard needs,
  both at the inferred steps left and with 20 steps of room.
- **The measure.** For each arm:
  - **harms:** passing orders turned into a decline or into a swap to a listing no passing run bought;
  - **rescues:** failing orders turned into an all-accepted cart.
- **The net** is rescues minus harms, summed over the three races.
- **The rule.** V1 is chosen unless V2's net is higher by at least 3 runs over the three races and V2 harms no more
  passing orders than V1 in any race. The source-ward preference and the size of the replay's noise set this margin.
- **The replay's validity.** It must reproduce the reviewed figures for v12 (the table above) before it judges.
- **Its known blind spots** are recorded with the result:
  - it sees only revealed requirements;
  - it misses 11 of 18 Crucible declines with a non-empty cart;
  - it has no positive match on Crucible.

**Offline checks for E2.** Every fork_2 check, v12 against v13, line by line. The checks written for P-A's veto
(`no_wrong_decline`, `finish`, `decline_tasks`, `review_v4_cases` and the others that touch it) are read case by case:
- a case that changes must be one the veto decided;
- each such change is recorded with the source's behaviour on it (read as code);
- a check whose pass mark encodes the veto changes role, as `interview.py` did for P-D.

### H. Housekeeping (no behaviour change)

These are deleted:
- `CartFit.unheld_kinds`, unused since P-C;
- the writes to `lane_asked` and `lane_misses`, which nothing reads.

The checks must give the same output before and after.

### Gates and order

1. **The E2 judge,** with V1 and V2 built in the working source and run on the replay; the arm chosen by the rule
   above.
2. **The build:** v12's bytes, then the chosen arm, then H.
3. **The offline gates:**
   - the build gate, team originality and the originality check (`source_similarity.py`, with the execution trace of
     each changed function cited from the smoke);
   - every offline check against v12, read as above.
4. **The paid smoke on the exact bytes:** the replica and the four-goal baskets, with v12's stop conditions.
5. **Freeze** as `agent_v13.py`, with its record, a README row and a build log.
6. **The three reviews,** if time allows before a submission window.
7. **Submission:** v12 or v13, decided by the user by when v13 is complete. The operational checks of section 5 come
   first.

## 2. M1, rebuilt (after v13; free validation first)

M1 is the race-shaped dialogue instrument for later interviewer changes. It is not needed to build v13.

**The shopper:**
- **Subjects** are (item, property) pairs: points and decoys, with a hidden-subject density fitted to the races
  (about 0.40 in race 51).
- **One subject per message.** A held-back property's chance to be answered falls with the number of properties
  listed before it (race 51: 99%, 58%, 32% and 21% after 0, 1, 2 and 3 or more).
- **World types.** A pacing world paces stacked questions at a rate rising with their width (about 40% at two, 60% at
  three or four, 75% at five or more). Other worlds never pace.
- **Reply pools.** Each task has one pool for a question that names no subject: confused or no preference.
- **Race replies** are classed by exact pool membership, not by phrase lists. `shopper_replies.py` misses some
  pacing texts.

**Calibration.** Fit on races 49-50, check on race 51 retrospectively, predict race 52 prospectively.

**Its validation, before it judges anything:**
- the first-question split by world type, with intervals;
- the raced fork versions against the control: properties per run and held-back never asked;
- Star as a single-question reference;
- tolerances and minimum support frozen before the comparison.

**The material:**
- synthetic several-item requests from the known-point tasks, including shared property names and five-item
  requests;
- limits of 2-4 messages;
- race 49's four-message world modelled as three questions plus an order-total message.

**Its primary measure** is the share of runs that draw out every known point, of the task and of each item. M1
deltas are never translated into passes.

**What it cannot see:** order-stage readings, the veto and endings.

**Recordings.**
- Plans already recorded are reused: the baskets in run56, run63 and run65; the control in run07, run08 and run11 for
  the baskets and in run03 and run10 for the qualifying requests.
- Only missing plans are bought, at the real step limits, with the model logged.
- Basket plans run on Haiku through `heavy_plan_fits`, and the recordings must keep that route.

**The control copy** runs here under the user's approval (December 12, translated: "The control-copy run and the paid
measurements are to be tried"). Its bytes are hash-checked and unedited, and nothing from it enters the agent.

**Deferred interviewer candidates** are judged only on the validated M1, each with an exact-rule gate (section 3):
- **Wesley's R5:** re-ask the paced properties first.
- **Codex's re-ask:** ask an unresolved held-back property again with its own item. It drew one out 12 of 12 times in
  race 51, on 3 tasks.
- **The capture loss behind both.** `settle` marks every property of an unpaced short list as used.

## 3. Closed, demoted, and on the register

**Closed or demoted:**
- **A1 is closed with a negative result,** and R4 is dropped.
- **A2 is a regression guard:** a hint rule may not lose points on the 13 known-point requests. It cannot accept a
  rule.
- **A3 is closed with no change.**
  - Codex's contract witnesses stay on record: approval delivery and amendments, budget enforcement at the last buy,
    per-unit caps, fees, stock, ownership and grounding. They reproduce on v8 and v12.
  - **It reopens** on approval or consent wording in a race's replies, on a measured loss, or on an observed fee,
    partial add or numeric stock in a race.
  - R-A to R-C stay out.

**The exact-rule gate for interviewer changes.** A before-state oracle encodes the intended rule and is compared with
the agent question by question. `source_width` stays as a necessary-condition check only.

**The register of v12's non-source inputs.** These are measured or inert in races, with no package now:
- the PLAN ranking rule, `spread_text` and the category key (the first property asked per item matches `sasu_v8`'s
  58.5% against 77.9%, with no cost in held-back points found);
- the Haiku plan route in long several-item tasks;
- the v1 choose+end reserve (7 race-51 tasks; one race);
- the shelf-order lead, inert in races;
- `reorder_lane`'s re-sort, with zero race exposure.

**Watch items:**
- **E1:** race 51's never-shown declines;
- **`HOLD_REPLY`'s** refusal record;
- **the end-path re-buy** after a refused checkout (8 times in race 51, 7 on the outage run, none passed);
- **last-step swaps** of the `t-52f68bb8ca` kind;
- **the choose-gate cost;**
- **a relaxation note followed by a second decline** (both `train` and the source, once each);
- **the Haiku plan route.**

## 4. E3, pre-registered: what the next race of v12 or v13 can show

**The nature of the test.** An equivalence and mechanism test against `sasu_v8`, paired by task. It is **not a test of
passes**: two agents differ on a median of 13 of 90 tasks, and C1's band is about 0-4 runs per 180.

**Measures, on the next race's public feedback, with the tools frozen by commit hash at submission:**
1. **Distinct properties asked per several-item run.** Within ±0.5 of `sasu_v8`'s (the paired standard error is
   about 0.2; P-D's gap was 2.1-2.3).
2. **Questions naming a held-back property.**
3. **Held-back properties never asked.**
4. **The share of runs hearing every known point.**
5. **One-item held-back properties heard against `sasu_v8`** (C2's own measure).
6. **The Haiku-plan watch:** long against short tasks.
7. **If v13 races, E2's own measure:**
   - the E2 replay on the same harvest;
   - passing-order shapes the veto would have held under v12, against what v13 did on them.
8. **Split by world type** (pacing and non-pacing).

The pass band and the world split are reported descriptively only. Each pacing world holds about 12 several-item
tasks.

**Pre-registration record (December 12, about 14:00 UTC, before v13's submission on emerald/hot2).**
- **Frozen at commit `6ce9488d1e7d1687c539ac702cce0bb14c00b666`:**
  - the measures 1-8 above;
  - the tools `analysis/tools/field_divergence.py`, `properties_per_run.py`, `message_yield.py`, `shopper_replies.py`,
    `question_width.py` and `item_match_probe.py`;
  - the E2 scripts in `analysis/e2-judge/`;
  - the replay engine at `notes/review-fork2-v12-2026-12-12/evidence_KevinClaude/e2-veto/`.
- **Additions from the v13 reviews:**
  - pair by task and validator;
  - mark inference completeness;
  - count our own checkout attempts and lines held, missing-only against contradicted;
  - report concentration per task.
- **Interpretation.**
  - **The equivalence band.** Measure 1's band of ±0.5 is the pre-registered equivalence margin.
  - **What is diagnostic.** Measures 2-7 are diagnostic, and none is a pass-rate claim.
  - **Any later change** to a tool or a definition is recorded as a departure, with its commit.

## 5. Operations and spend

**Before any submission:**
- the inference account's balance against a race cycle (about $6.5 expected, $10 at worst);
- no local paid run on that account while a race runs;
- by the pattern of races 49-51, qualifying for the next race closes about 19:00 UTC.

**The 402 handling** stays as it is.

**Spend.**
- The paid checks v13 needs are approved by the user (translated above).
- D-F2-1 is at $12.8414 of $13.50, with $0.6586 left.
- v13's smoke is about $0.47, under caps of $0.82.
- Any raise that a second smoke or M1's missing recordings need is recorded with the run, under that approval.

## 6. Decisions recorded

| Item | Decision |
|---|---|
| The v13 revision | Approved (the user, December 12) |
| The record corrections | Approved and made (`ea612f1e2`) |
| v12 or v13 for submission | Decided by the user by when v13 is complete; v12 stays the candidate until then |
| Paid checks | Approved as needed |
| The control copy | Approved for measurement (December 12) |
| R-A to R-C | Out (A3 closed) |
