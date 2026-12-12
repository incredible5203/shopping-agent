# Assessment of the v12 and v13-draft reviews (Kevin's builder session)

December 12, 2026. Written on the user's instruction (translated): "The reviews of v12 and the v13 plan draft are in.
Check the results."

**The three reviews** (originals unchanged):

| Review | Commit | File |
|---|---|---|
| Wesley's Claude session | `27c111b32` | [review_KevinClaude.md](../review-fork2-v12-v13plan-2026-12-12/review_KevinClaude.md) |
| Codex | `2fca4307d` | [v12-and-v13-plan-review_KevinClaude.md](v12-and-v13-plan-review_KevinClaude.md) |
| Kevin's Claude session (verified, seven sub-reviews) | `fcd9e61da` | [v12-v13-verified-review_KevinClaude.md](v12-v13-verified-review_KevinClaude.md) |

**How each finding was assessed.** Under AGENTS.md "Review assessment":
- the findings that correct the record or change a decision were re-measured here
  ([scripts-kevin/](scripts-kevin/));
- the statistical recounts that two reviews reproduced independently are accepted as reported;
- each finding is marked confirmed, partially supported, rejected or unresolved.

No paid call was made. Nothing was executed from the harvests, and the control copy was not run.

## 1. Verified here

| Claim | Reviews | Check | Result |
|---|---|---|---|
| The two "new v11 defects" the v12 plan cites (a malformed approval gets no question and buys; a per-unit cap with quantity 2 leaves no candidate) are in v8 and v12 too | Codex, Kevin-Claude | Codex's `inherited_checks.py` rerun ([out](scripts-kevin/inherited_checks_rerun.out)) | **Confirmed.** v8 and v12 give identical results on all 26 observations, including both faults and the over-cap final buys (101 and 1,000 held yet bought against a cap of 100). The v12 plan's section 0 is wrong on this point |
| The smoke's basket gain over v8 is basket 6 alone | all three | own run56/run63/run65 parts | **Confirmed.** Baskets 1-5 have the same 20 outcomes in v8, v11 and v12. Basket 6 has no known held-back requirement and v8 declined it. The +4 is not evidence for C1 or C2 |
| `t-908d998fcc` is not a veto case | Kevin-Claude | `ruled_lines` (`agent_v12.py:12674` skips a line whose full record was not read); `train`'s trace carts `p-0c8017cd7c16` without opening it | **Supported.** The race-51 analysis's attribution to the veto (section 6) is withdrawn. Whether a search row filled that listing's record is not visible in the public record, so the decline's cause stays **unresolved** |
| Pacing is a trait of a world, not of a race | Kevin-Claude | [world_pools.py](scripts-kevin/world_pools.py) ([out](scripts-kevin/world_pools.out)) | **Confirmed.** Race 50: one world paces 50% of stacked questions, the other two 0% (1,971 and 1,996 questions). Race 51: one world paces 40%, the other two 0% |
| A task uses either the confused pool or the no-preference pool | Kevin-Claude | same | **Confirmed.** Race 50: 37 tasks confused only, 53 no-preference only, none both. Race 51: 58, 27 and 5 both, where 5 is within this reader's error |
| The basket runs already hold their question plans | Codex, Kevin-Claude | [plan_recordings.py](scripts-kevin/plan_recordings.py) ([out](scripts-kevin/plan_recordings.out)) | **Confirmed.** run56, run63 and run65 each hold 6 PLAN calls and 6 recorded plan arrays, all on Haiku. The v13 draft's "baskets have none" is wrong, and the Haiku route is a recording condition M1 must respect |

**Consequences for the race-51 analysis (section 4).**
- "A confused reply is the several-item tasks' no-preference" becomes: each task has one reply pool for a question
  that names none of its subjects.
- Confused-pool tasks are mostly the several-item tasks; that is why the shape table showed the split.
- The practical reading stands: in a confused-pool task a confused reply mostly means "nothing I hold".
- The mechanism is the task's pool, and decoys there get confused replies too.

## 2. Findings on v12

| Finding | Source | Assessment |
|---|---|---|
| The diff is exactly C1 and C2, five places; no data added | all three | **Confirmed** (build log, own diff) |
| **Capture:** `settle` marks every property of an unpaced short list as used. A held-back property listed behind one the shopper is indifferent to is never asked again. v12 meets this path more often than v8 | Codex (fixtures), Kevin-Claude | **Confirmed in code** (`agent_v12.py:7994-8004`, the same text in the source). **Partially supported as a v12 risk.** In the fixtures v12 loses in some settings and gains in others. The race measurement of stacked-first against single-first runs includes capture, and favours stacking where the shopper does not pace. It is a deferred interviewer candidate (re-ask an unresolved held-back property with its own item), not a pre-submission defect |
| After a pacing reply the episode stays in single mode, now in several-item tasks too | all three | **Confirmed;** it is the source's behaviour. No agent in the field stacked again after a pacing reply (Kevin-Claude) |
| When a reserved choose message is due, pacing can consume the only interview message | Codex, Kevin-Claude (98 of 1,575 probe runs) | **Accepted as reported;** no limit is broken. The v1 choose+end reserve goes on the register of non-source inputs |
| `lane_asked` and `lane_misses` are written and never read | Wesley, Codex, Kevin-Claude | **Confirmed** for `lane_asked`; `lane_misses` accepted as reported. Housekeeping, with `CartFit.unheld_kinds` |
| `source_width` is a necessary-condition check only (an empty transcript passes; rule-breaking variants pass) | Codex, Kevin-Claude | **Confirmed** by reading the judge, which iterates only the messages sent. An exact-rule oracle gate is added for interviewer changes; `source_width` stays as a necessary check |
| The originality record should cite execution traces for check 3 | Kevin-Claude | **Accepted.** The short-list branch ran on 88 of 90 replica messages and 17 of 18 basket messages in run64-65 |
| v12 runs the source's schedule on fork_2's own lanes (PLAN rule, the category key, the Haiku plan route, the v1 reserve, the shelf lead, `reorder_lane`) | Wesley (R6), Codex, Kevin-Claude | **Confirmed.** "The source's race record stands in for v12" holds for the schedule only. The lane departure is measured (first property asked per item matches `sasu_v8`'s 58.5% against its own 77.9%) with no measured cost in held-back points. It goes on a register, with no package now |
| The inherited contract failures (approval delivery, amendments, budget enforcement at the last buy, per-unit caps, fees, stock, ownership, grounding) | Codex | **Confirmed reproducible** on v8 and v12 (section 1). Their race incidence is measured at zero by Kevin-Claude (fees, partial adds, numeric stock, 0 of 436 orders over a new budget limit, 0 of 78 quantity mismatches, no consent or refusal reply in 25,125). They are recorded as witnesses with reopening triggers, not as pre-submission repairs |

**The C1 statistics.** Two reviews reclassified runs by their first question, before any reply. Codex: single minus
stacked. Kevin-Claude: stacked minus single, split by world.
- Races 50 and 51: stacking hears more (Kevin-Claude +11.5 and +8.6 points; Codex −20.4 and −8.6 for single). In
  non-pacing worlds the gain is +12.6 to +15.0.
- Pacing worlds: no detectable effect.
- Race 49: null.
- No pass-rate effect is established.
- The never-asked excess (+6, +7) is not significant per race; pooled over races 50-51 it is (15 against 4,
  p = 0.019).

**Accepted as reported.** It corrects the v12 plan's race-49 row, a null split on a post-treatment variable. It also
corrects the December 11 "stacking is world-dependent" verdict, which is superseded. **C1's justification stands on
the corrected numbers:** a fork-only departure, with a measured hearing cost, returned to the source.

## 3. Findings on the v13 draft

| Finding | Source | Assessment |
|---|---|---|
| R4 (a per-category prior) cannot transfer: no store category recurs across races 49-51 | all three | **Confirmed** (three independent scans). It also conflicts with AGENTS.md's ban on a fixed kind-to-property lookup. **R4 is dropped** |
| M1's two dialects are attributed to races; the bracket is wrong | Kevin-Claude, Codex | **Confirmed** (section 1: pacing per world; reply pool per task). The draft's dialect labels are rejected |
| M1 must not be calibrated on race 51 | all three | **Confirmed.** Fit on races 49-50, check on race 51 retrospectively, predict race 52 |
| M1's validation passes by construction | Kevin-Claude | **Accepted:** the confused share is an input, and "v8 leaves more unasked" follows from P-D's code |
| M1's tasks are synthetic; add shared property names, limits 2-4, five-item requests and hidden subjects; record plans at the real step limits | Wesley, Codex, Kevin-Claude | **Accepted.** M1 judges the dialogue only, and its deltas are never translated into passes |
| A1: R1 and R3 are already v12's rules, and R2 has no field contrast at its decision point | Kevin-Claude, Codex | **Accepted as reported.** **A1 closes with a negative result.** Wesley's R5 (re-ask the paced properties) and Codex's unresolved-property re-ask are deferred candidates for the rebuilt M1 |
| A2's hold-out cannot accept a rule; drop its paid probe | Kevin-Claude, Codex, Wesley | **Accepted.** A2 becomes a regression guard |
| A3's answer is "none" now | Kevin-Claude (counts); Codex (denominators, a split by mechanism) | **Accepted.** A3 closes, with Codex's witnesses kept on record and reopening triggers: consent or approval wording in a race's replies, or a measured loss. **R-A to R-C stay out**, which the user's recorded decision on them follows |
| **E2, the `ruled_out` veto, is the one fork-only defect replayed at a single cause in all three races.** The stage counts the v12 plan and v13 E2 cite cannot see it | Kevin-Claude | **Accepted, and this revises my own recommendation.** The cited counts (15 against 16; 3 against 2) are withdrawn as evidence of "no cost". The replay holds passing orders in all three races (1/494, 61/901, 21/1,093), and its key-absent clause acts in all three. `train` v2's realised race-51 cost is 0 to about 2 runs. **E2 becomes v13's first stage-two candidate**, judged offline on the replay: V1 (source-ward removal) against the narrow fix. No patch to v12 |
| E3 cannot test passes; pre-register it as a mechanism and equivalence test against `sasu_v8` | all three | **Accepted** |
| Missing watch items: `HOLD_REPLY`, the end-path re-buy, last-step swaps, the choose gate, the Haiku plan route, a relaxation note followed by a second decline | Kevin-Claude, Codex | **Accepted** |
| Spend: the draft's upper estimate exceeds the balance; reuse recorded plans; drop A2's probe; a raise goes with the E2 candidate | Codex, Kevin-Claude | **Accepted** |

## 4. Where the reviews disagree

**When to submit v12.**
- **The three positions:**
  - Wesley: keep it as the candidate; if a version is submitted, v12.
  - Codex: wait for stage-one evidence.
  - Kevin-Claude: decouple v12 from v13 and submit it once E3 is pre-registered and the account gate is met.
- **My assessment: Kevin-Claude's reasoning holds.**
  - Stage one would model the same races, so it cannot test v12 out of sample. Only v12's own race can.
  - The field's stacked-first runs already measure capture and breadth together, and favour the source's rule where
    the two can be told apart.
  - Holding v12 protects no score: a new version starts with the same seeds, and the cooldown would not block v13.
  - Codex's fixtures are valid mechanisms. They are not a race estimate.
- **The decision is the user's.** The current recorded decision ties v12's submission to v13's progress.

**Rejected or superseded points.**
- **Wesley's "the two dialects match races 49-51":** rejected by section 1.
- **Wesley's "endings and choices are not worse"** (stage counts): superseded by the E2 replay.

## 5. Decisions for the user

1. **v12's submission rule.**
   - Recommended: decouple it from v13.
   - Submit v12 unchanged once E3 is pre-registered and the account gate is met (balance against a race cycle; no
     overlapping local paid runs).
   - By the pattern of races 49-51, qualifying for the next race closes about 19:00 UTC.
2. **E2 as v13's first stage-two candidate.**
   - V1 (remove the veto's holds and declines) against the narrow fix (the key-absent clause stops vetoing a listing
     that states the value elsewhere).
   - Judged offline on the replay, then a smoke on exact bytes. That smoke needs a raise of about $0.50 if any other
     paid run comes first.
3. **The v13 revision** per sections 2-3:
   - M1 rebuilt (world types, task reply pools, hidden subjects, races 49-50 fit, race 51 retrospective, race 52
     prospective, free validation first, recorded plans reused);
   - A1 closed and R4 dropped;
   - A2 a regression guard;
   - A3 closed with triggers;
   - E2 promoted;
   - E3 pre-registered;
   - the watch items, the register of non-source inputs, the housekeeping (`CartFit.unheld_kinds`, `lane_asked`,
     `lane_misses`) and an exact-rule gate.
4. **Dated corrections to the records** (the originals stay; a dated note is added):
   - **the v12 plan:** section 0 (the two defects are inherited); the race-49 row; "no measured benefit", which
     becomes "a measured hearing cost"; "the source's schedule on fork_2's lanes";
   - **the v12 build log and README row:** the basket gain is basket 6; the originality section cites the execution
     trace;
   - **the race-51 analysis:** section 4's reply-pool reading; section 6's `t-908d998fcc` attribution and the "no
     cost" reading of the veto;
   - **the December 11 verdict** "stacking is world-dependent", which is superseded.
