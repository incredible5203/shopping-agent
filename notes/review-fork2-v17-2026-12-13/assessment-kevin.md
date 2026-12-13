# Assessment of the v17 reviews (Kevin's builder session)

**Written.** December 13, 2026, about 16:50 UTC, after the user's instruction (translated): "The session was
disconnected unexpectedly. Check the status and continue." The three reviews had arrived while the session was
away.

**The reviews** (the originals are unchanged):

| Review | Commit | File | Recommendation |
|---|---|---|---|
| Anthony | `0bcc4dd2a` | [review_Anthony.md](review_Anthony.md) | v17 by a small margin, if its dated race addendum is committed before the upload; v16 otherwise |
| Kevin's Claude session | `97f1dbd82` | [v17-review_KevinClaude.md](../review-fork2-v17-kevinclaude-2026-12-13/v17-review_KevinClaude.md) | No blocking defect. v17 needs its addendum first. The choice is the user's |
| Wesley's Claude session | `4692cb819`, with a readout registered in `ddc26f585` | [review_KevinClaude.md](../review-fork2-v17-wesley-2026-12-13/review_KevinClaude.md) | v17 by a small margin, if its addendum is committed first; v16 otherwise. Then a different direction for the line: parity with the source in every condition, as one bundled version |

**What was done before this assessment, because race 53's qualifying closes at 19:00 UTC.**
- **The v17 addendum** (`75f3c3c73`, 16:18 UTC): section 6 of the
  [race-53 pre-registration](../../forks/fork_2/analysis/race53/preregistration-race53.md). It adopts the reviews'
  bars as written.
- **The hot2 staging note** (`cd63a6554`):
  [fork2-v17-emerald-hot2-2026-12-13](../submissions/fork2-v17-emerald-hot2-2026-12-13/README.md). Not uploaded.

**Method.**
- No paid call was made.
- The source was parsed as text only (`ast`), never executed.
- Every reviewer script that bears on a finding was re-run here and compared with its committed output. All of them
  reproduce exactly ([reproduced.out](scripts-kevin/reproduced.out)):
  - Kevin-Claude's `sr_whole_cart.py` (v16, v17), `pa_remnants_local.py` and `smoke_paths.py`;
  - Anthony's `sold_out_paths.py` and `decline_baselines.py`;
  - Wesley's `build_runs.py`, then `by_items`, `declines`, `reach`, `conditions`, `consistent_agents`,
    `hearing_by_plan_model` and `ranking`.
- Three checks are new here, each with its script and output in [scripts-kevin/](scripts-kevin/).

## 1. Verified here

| Claim | Check | Result |
|---|---|---|
| DF's five fill functions equal the source's by syntax tree (all three) | [fills_vs_source.py](scripts-kevin/fills_vs_source.py) on the source, v16 and v17 ([out](scripts-kevin/fills_vs_source.out)) | **Confirmed.** `fill_at_decline`, `fill_short_cart`, `fill_empty_cart`, `cart_stated_fits` and `cart_holding` differ from the source in v16 and are identical in v17. `whole_cart` and `finish` still differ, in their fork-only parts |
| `rebuild_cart` keeps P-A's rule: it picks from `ranked_fits` after a forced buy in `finish` that does not end the run, and buys again; it never fired (all three) | `agent_v17.py:12663-12679` and its call at 12751; Kevin-Claude's `pa_remnants_local.py` re-run | **Confirmed.** `ranked_fits` admits unproven listings. No recorded run has a `cart_rebuilt` event. The end-path replay's store never refuses a checkout, so no replay reaches it |
| `cart_sound` has a third caller, `decline_hold`, which the plan and the build log do not name (Anthony) | `agent_v17.py:4641`: `if (low or shut) and self.cart_ids() and (not self.cart_stated()) and (not self.cart_sound()): return self.judged_cart_hold()` | **Confirmed.** Under V1c, a cart whose only gap is a key-absent line skips the model's check and goes on to the fill and `sound_end`. The decline replay runs with a silent model, so it cannot see this difference |
| V1c's race-51 change is 5 rescues on 2 tasks against 1 harm, and the harm is on a decline-correct task (Anthony, Kevin-Claude) | [v1c_rows51.py](scripts-kevin/v1c_rows51.py) on the builder's own pickles ([out](scripts-kevin/v1c_rows51.out)) | **Confirmed.** Six rows are new in v17 and none is lost: the harm `t-5b06cfabdf` (MINATO), and the rescues `t-7607b7ee0e` ×4 and `t-5f773bdbce` ×1. The committed output printed only the first 40 rows |
| With `absent=False`, a listing whose record names none of the needed properties is ruled out by its price only (Wesley) | `ruled_out` and `near_need` read | **Partly confirmed.** This holds for valued needs. A yes/no need that neither the record's keys nor its text mention is still ruled out by `near_need` |
| SR does nothing in a whole-cart world: after a sold-out-on-add reply the old line is gone and the sold-out listing stands alone (Kevin-Claude) | `sr_whole_cart.py` re-run on v16 and v17 | **Confirmed.** In v17 the advice no longer names the refused listing, but the cart is `p-c` alone, and the message says "no listing read states it yet" |
| `cart_basket` (fork-only) and `run_cart` (source-identical) do not read a sold-out-on-add reply (Anthony) | `sold_out_paths.py` re-run | **Confirmed.** It is the same in v16 and v17, and pre-existing |
| The smoke's changed tasks show no DF, V1c or SR event, except basket 6's end fill (Anthony, Kevin-Claude) | `smoke_paths.py` re-run | **Confirmed.** The cola `t-3254025544` gain is the model's: the same `silent_hold` event is in both runs, with no decline or end-path event |
| **The replica's task data carry no rule operator, so "`pack_type eq single`" is the builder's reading (Kevin-Claude)** | [rule_ops.py](scripts-kevin/rule_ops.py) on `notes/qualifying-replica/data/tasks.json.gz` ([out](scripts-kevin/rule_ops.out)) | **Rejected.** All 30 tasks carry `labels.rules.constraints` with operators: `eq` 30, `ne` 5, `ge` 1, `one_of` 1. `t-3254025544`'s is `{"field": "pack_type", "op": "eq", "value": "single"}`, as the build log quoted it. The split by rule kind can be made on the replica. It cannot be made on races, whose rules are not public |
| Wesley's race figures: the hearing gap (several-item tasks with the plan on the heavy model: 41% against 49%), declines on passable tasks (4, 20 and 6), the ranking formula and the cut | His scripts re-run from the harvests | **Reproduced exactly.** His readings of them are assessed in section 2 |

## 2. Findings, assessed

### On v17 itself

| Finding | Reviewer | Verdict |
|---|---|---|
| v17 is exactly DF + V1c + SR; VR is fully gone | all three | **Confirmed** (section 1, and the build log's diff) |
| v17 is fit to race, with no blocking defect | all three | **Accepted** |
| v17 over v16 by a small margin, on the condition of a dated addendum committed first; expected difference about 0 to +1 pass | Anthony, Wesley | **Accepted.** The condition is met (`75f3c3c73`). Kevin-Claude leaves the choice to the user. Wesley names it his decision; in every plan's decision table it is the user's |
| `rebuild_cart` is P-A's last unproven-buy path; return it to the source (or to `stated_fit`) in a later version, and judge it with a store that refuses the first checkout | all three | **Accepted** for the next version. Wesley adds that refused first finishing calls occur in 0-41% of runs by world. That rate is of the model's finishing calls, not of `finish`'s forced buys, so it shows the path is reachable, not how often. **Partly supported** |
| V1c's reach through `decline_hold` is not in the records | Anthony | **Confirmed;** a record correction (section 3) |
| V1c's race evidence is thin: net +1 task in one race, 4 of 5 rescues on one listing | Anthony, Kevin-Claude | **Confirmed** |
| "123 of `train`'s 127 declines failed" does not measure what buying would gain; the bound is declines on passable tasks with the accepted listing already in hand | Wesley | **Accepted.** It corrects Anthony's framing. The addendum reports it |
| V1c is a loosening of fork-only code, not a return to the source; in worlds whose records name no needed property, `cart_sound` passes by default | Wesley | **Partly supported** (section 1: true for valued needs, not for yes/no needs). The addendum's bar on purchases at decline-correct tasks is the right race test |
| The split by rule kind cannot be made | Anthony, Kevin-Claude | **Partly rejected.** It cannot be made on races. It can on the replica's 30 tasks, which carry their operators (section 1). Thirty tasks are a small base |
| SR keeps the right line in a per-line world; in a whole-cart world it does nothing, and the fix is one call (put the old line back with the drop) | Kevin-Claude | **Confirmed;** low priority (never seen in a race; v16 is the same or worse). For the next version, with a whole-cart fixture in the suite |
| SR's message after the drop ("no listing read states it yet") is inaccurate | Anthony | **Confirmed,** a nit |
| `cart_basket` does not read a sold-out-on-add reply | Anthony | **Confirmed,** pre-existing (D2). For the next version |
| The decline and end replays use a per-line cart, no budget, pick "any" and a store that never refuses, so "passes" means "passes in those conditions" | Kevin-Claude, Wesley | **Confirmed** from the scripts; a record correction (section 3) |
| Print every changed row in `decline_replay.py`, not the first 40 | Kevin-Claude | **Accepted,** an instrument fix |
| The smoke attributions hold; the gains are the model's | Anthony, Kevin-Claude | **Confirmed;** a record clarification (section 3) |
| Do not rebuild VR without a measured cost of the loose test; judge D3-out (removing `silent_hold`) before any VR revision | Kevin-Claude; Anthony, Wesley | **Accepted** as the queue's order. VR's three misses are recorded; a revised VR waits |
| The addendum's bars: E predictions (Kevin-Claude), the decline-fill signature and decline-correct purchases (Anthony), the readout R1-R8 (Wesley) | all three | **Adopted** in section 6 of the pre-registration |

### On the line's direction (Wesley, sections 4-8)

**The measured figures reproduce** (section 1). The verdicts below are on the readings drawn from them.

| Finding | Verdict |
|---|---|
| **The score and the cut.** The score is the race's anchor plus the mean of the last three deltas, and a race not run counts as −0.02. The cut follows one race's raw score, about 2 runs under the anchor | **Confirmed** (`ranking.py` reproduces every scored qualifier) |
| **M3.** No version of the line has reached the cut. The seeds raised `train` v3's weighted score, not lowered it | **Confirmed.** This corrects any reading that blamed version churn |
| **The standard.** The steady leaders have no bad world. `train` had one world 6 to 7 runs below the median in every race | **Confirmed** as measured. The reading that steadiness across worlds is what wins is **supported but not proven**: two agents, two races each |
| **M1.** Fork-only rules decide from the conditions of one world. Seven returned and two loosened in six versions; one test should be applied to the whole fork-only surface at once | **Accepted as the root-cause hypothesis.** It fits the line's record, and every v17 finding (`rebuild_cart`, SR in whole-cart worlds, `cart_basket`, V1c's default pass) is of this kind. It is inferred, not measured, as the review says |
| **M2.** Every judge lives in one world. No local judge holds a two- or three-item task, although those are 44% of race tasks | **Confirmed** for the replica and the suite. This assessment's own section 1 adds one more limit: the replays' store never refuses |
| **M4.** The hearing gap on several-item tasks (−8 points where both plan on the heavy model) is the largest loss with one named mechanism. Judge the plan stage directly | **Confirmed** as measured. The proposed plan-stage judge is a new paid instrument (section 4) |
| **M5.** The spend guard moves the plan call to the light model on about 21-28% of race tasks, at a small measured cost | **The local half is confirmed** (the guard's arithmetic, from recorded runs). **The race reach is an estimate,** as labelled |
| **M6.** The source's own limits: a cheaper accepted row left unread, a decline with the accepted listing opened | **Accepted** as study topics, with small samples, as the review says |
| **Rejected explanations:** the spend ceiling as the main cause, price-capped search, search volume, finishing early | **Accepted.** Each is refuted by a reproduced output |
| **The update plan:** phase 0 (race 53), phase 1 (a parity bundle with four instruments, some paid beyond the standing rule D10), phase 2 (above the source), phase 3 (hold) | **A proposal for the user** (section 4). It departs from this line's one-change-per-version rule and from D10 |

## 3. Record corrections (approved by the user; corrections 1-4 made in `58dca4554`)

1. **The v17 build log, the decline-path judge.** Add:
   - V1c's third caller, `decline_hold`, which the replay cannot see;
   - race 51's change by task: 2 rescued, against 1 harmed that is decline-correct (`t-5b06cfabdf`).
2. **The v17 build log, every replay "passes".** Add the conditions the replays hold: a per-line cart, no budget, pick
   "any", and a store that never refuses a checkout. The end-path replay cannot reach `rebuild_cart`.
3. **The v17 build log, the smoke.** The three gains are the model's. None shows a DF, V1c or SR event.
4. **The v17 plan, V1c.** "Two deciders still use it whole" becomes three: `decline_hold` as well.
5. **The v17 build log, the cola** (`no_wrong_decline`). The rule `pack_type eq single` is read from the replica's
   `labels.rules`. This answers Kevin-Claude's doubt, and needs no change.

## 4. Decisions for the user

**Race 53, now.**
- **v17 is staged on `emerald`/`hot2`** with its addendum committed. v16 is the fallback.
- **The upload is the user's,** before 19:00 UTC (14:00 EST). Only one submission fits the window.

**After race 53.**
- Run the pre-registered judge: sections 1-6 of the pre-registration, and Wesley's readout.
- **Wesley's readout fixes the path:**
  - not carried, or −6 or lower against `sasu_v8`, or a world at −5 or lower: the parity bundle is the next
    submission;
  - carried and within 5 runs: hold v17.

**The direction of the next version** (Wesley, section 8):
- **Process:** one bundled parity version, against the line's rule of one change per version.
- **Paid instruments beyond D10:**
  - a condition matrix, about $3-6 per comparison;
  - a plan-stage judge, about $3-5.
- **Wesley's session has already started on it** (commits `7b6b317db` to `10894048b`: evaluation arms, the control
  arm, the phase-1 plan).
- **The items these reviews queue** fit either process:
  - `rebuild_cart` returned;
  - SR in whole-cart worlds;
  - `cart_basket`'s sold-out reply;
  - D3-out judged before any VR;
  - `decline_replay.py` printing every row.
