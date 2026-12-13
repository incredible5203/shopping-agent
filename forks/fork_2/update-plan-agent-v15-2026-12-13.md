# fork_2 update plan: agent v15 (approved, December 13, 2026)

Kevin's session.

**Status: approved; built and frozen** as `agent_v15.py` (`55c7c4ab…`, December 13). Every gate passed; the reviews come next ([build log](build-log-agent-v15.md)).
- **The draft.** The instruction (translated): "I approve the record corrections. Write the v15 plan draft." The
  draft is `11cf7a167`.
- **The approval** (translated): "I approve the v15 plan draft. Start the build." The build follows directly; the
  reviews come after the freeze.

**Where it comes from.**
- [The assessment of the v14 reviews](../../notes/review-fork2-v14-2026-12-13/assessment-kevin.md), section 4.
- The record corrections it listed (`8ba780d04`).

**The starting point.**
- **v14** (`agent_v14.py`, `b20147dc…`) is frozen and `agent.py` equals it. It is not submitted.
- **v13** (`train` v3) was eliminated in race 52: 54 of 180 runs against `sasu_v8`'s 60.
- **The hot2 window.** The next hot2 submission is allowed from 2026-12-13 08:04:30 UTC. Race 53's qualifying
  closes at 19:00 UTC on December 13.

**The principle** (unchanged, with the reviews' emphasis).
- **What a change may do.** It removes a defect seen in two or more worlds at its cause, or returns a fork-only
  departure that has a measured cost.
- **Subtract before adding.** Both v14 reviews found the fork behind its own source in races 50-52 (−7, −11 and −6
  runs) across three versions. Returning fork-only departures to the source comes before any new layer.
- **One change per version,** with v14 as the control and `sasu_v8` as the standing control.
- **Judged by what can be measured.** A change whose pass effect is below one race's noise is judged on pre-registered
  mechanism measures, never on passes alone.

## 1. v15: v14 with G1, the shopper-message budget returned to the source, and nothing else

### What the fork does, and the source does not

**The reserve.**
- `keep_messages` (`agent.py:2441-2447`) reserves `min(choose + max(order, end), limit)` shopper messages for stated
  procedures.
- The interview may only use what is left (`msgs_free`).
- The source (`control/agent_v8.py:2024-2030`, read as text) and fork v0 reserve the order stage only.

**The choose gate.**
- **Where it runs.** Before the first item goes in the cart, the fork runs the procedure gate for the choose stage
  (`gate('choose')`) on three paths:
  - the model's cart call (`call_reply`, `agent.py:13572`);
  - `run_cart` (`agent.py:4502`);
  - `set_cart` (`agent.py:10774`).
- **What it sends.** The gate sends one shopper message for the stage's steps. If its model call gives no answer,
  the code sends one itself (`code_gate`).
- **The source** never calls the gate before choosing. Its choose-stage steps appear in the ledger shown to the
  model, and nowhere else.

**Origin.** Both came in v1, package 2 (H1), on race 49's process misses: "procedures due before choosing were
prompt text only" ([v1 build log](next-version-log.md)). The assumption: a stated choose-stage procedure needs a
reserved shopper message and a code path.

### The evidence that it costs

The race evidence was confirmed independently in the assessment (`checks_misc.py`, block 4).

| | Race 51 (v8) | Race 52 (v13) |
|---|---|---|
| Runs leaving a shopper message unused, `train` against `sasu_v8` | 14 against 5 | 10 against 2 |
| Property questions asked | 441 against 467 | 393 against 413 |
| Messages naming no property | 12 against 3 | 17 against 5 |

From Wesley's review, not re-run here:
- in race 52, 19 `train` runs asked fewer property questions than every `sasu_v8` run of the same task, and 0 the
  other way;
- the lost-slot tasks went 8-0 (race 51) and 7-0 (race 52);
- held-back requirements heard on full-budget runs are level with the source (+1.0). The hearing gap is the lost
  questions.

**A race-52 case.** `t-fa91401549`, both validators.
- The last message was "I chose the business laptops in your cart because …".
- The planter question then had no message left.
- `sasu_v8` re-asked the colour and passed both runs.
- **Corrected December 13, after the v15 reviews.** This first called the message a choose-gate message. It cannot
  be: the gate fires only before the first cart line, and the cart was set at step 19, the message sent at step 23.
  It was most likely a model-sent choose-stage step under v13's reserve, which G1 removes, so the case is most likely
  within G1's reach.

**The pass cost is not measured.** The reviews put it at 0 to 3 runs per race. That is inside one race's noise, so G1
is judged on its mechanism (section 1, "The judge").

### What it may cost

**Qualifying-world tasks.** Some state a choose-stage step, for example "Tell the shopper what the shelf offers, in
each form it comes" (the cola task `t-6fd2a792df`).
- **The useful case.** In run68, v14's choose-gate message ("Sugar-free colas on the shelf come in several pack
  forms; would you like me to go through the single-pack options?") touched the held-back "pack type: single", and
  v14 passed the task. v13's run66 did not.
- **A race case.** In race 52, one gate message drew a held-back requirement (`t-ab4b7d1c62`, "style"; Wesley).

**Grading.** The qualifying evidence shows no process miss graded for a choose-stage step: 0 of 3,922 labelled
episodes. The source passes the same race tasks without the gate.

### The change

**1. `keep_messages` takes the source's form.** It reserves the largest order-stage message count only. `again`,
`room` and `held` are unchanged.

**2. The choose gate's three call sites are removed:**
- in `call_reply`, the `elif` branch for the cart tool before the first item;
- in `run_cart`, the guard before the first cart write;
- in `set_cart`, the guard before the first cart write.

**3. The code that has no caller left is removed with them.** No branch is left unreachable:
- `gate_due`'s `choose` branch;
- the `choose`-only branches of `gate`: the late value search for `choose`, the "Choose the product for it" fix, and
  the stage text;
- `code_gate`'s `choose` messages ("Before I choose, …").

**4. Unchanged:**
- the order and end gates, `code_gate` for those stages, approvals, the refusal record and `HOLD_REPLY`;
- held questions;
- the reading of choose-stage steps: they stay in the brief and the ledger, as in the source.

**The build.**
- **The script.** A script (`make_g1.py`) applies the change and refuses any source but v14.
- **Nothing new.** No new constant, flag or function.
- **The size.** Lines are only removed, apart from `keep_messages`' two lines taking the source's form.

### The judge (pre-registered here)

**Offline (free):**

1. **The build gate, team originality and the originality check.** No function may be added or changed that never
   runs.
2. **Every offline check against v14, line by line** (`full_suite.sh`, 46 checks).
   - A changed output must be a budget or choose-gate decision.
   - `process_steps.py`'s choose cases and the choose cases in `choose_told.py` and `review_v9_cases.py` (corrected
     December 13: `review_v9_cases.py` errors on both builds and measured nothing) encode the
     gate itself. They change role, as `interview.py` did for P-D, and each is listed with the source's behaviour on
     it (read as code).
3. **The cross-replay of v14's smoke recordings** (run68-71) on the v15 bytes (`cross_replay_v14.py`, adapted).
   - Every divergence must start at a choose-gate message or at an interview question the reserve no longer holds
     back.
   - Each is listed.
4. **A message audit of v14's recorded runs** (run66-71). Per episode, from the traces, count:
   - the messages reserved;
   - the choose-gate messages;
   - the messages left unused.

   The audit predicts how many episodes G1 touches.

**Paid (the smoke, after the offline gates).**
- **What runs.** The replica (30) and the six four-goal baskets, on the exact bytes, with v13's caps ($0.60 and
  $0.22), so that no call is refused.
- **The bar.** The replica is a pass mark only: it must stay well above the qualifying threshold (0.55).
- **The stop condition.** Any goal v14 bought right (run68-71) and v15 loses is traced to its cause before freezing.
  - A loss through a missing choose-stage message is G1's predicted qualifying-world cost. It is recorded, and it
    does not stop the freeze by itself.
  - A loss from anything else stops the freeze until it is traced.

> **Replaced December 13, after the v15 reviews** (approved by the user). The measures below are unfit as a judge:
> - G1-1 counts unused slots G1 cannot touch;
> - G1-2 is borderline;
> - G1-3 depends on the cart reader;
> - G1-4's band is about one null SD.
>
> The race-52 baselines quoted are all-run figures, though the pairing says "shared validator"; on the shared
> validator they are 5 against 1 and 196 against 207. The judge is now
> [the race-53 pre-registration](analysis/race53/preregistration-race53.md): LS primary, G1-2 secondary, G1-3 a
> tripwire, G1-4 and the endgame reported.

**The race measures, as first drafted** (pre-registered for the first race v15 runs, if it is submitted; `train`
against `sasu_v8`, paired by task on the shared validator, with the frozen tools as repaired in section 2, P2):

| | Measure | Race 52 (v13) | Prediction for v15 |
|---|---|---|---|
| G1-1 | Runs leaving a shopper message unused | 10 against 2 | at most `sasu_v8` + 2 |
| G1-2 | Property questions asked | 393 against 413 (−4.8%) | within −2% of `sasu_v8` |
| G1-3 | Choose-gate messages before the first cart write | about 10 against 0 | 0 (by construction) |
| G1-4 | Held-back properties heard, all runs, task-paired | below `sasu_v8` (assessment, section 1) | within ±3 points of `sasu_v8` |

- Passes are reported and not predicted.
- The measures' scripts are frozen by commit before the submission.

## 2. In parallel, offline and free (not in v15's code)

**P1. The endgame defect** (both reviews).
- **The record.** Four race-52 runs ended at the step limit with no final order, against 0 for `sasu_v8`. The cost
  is about 2 runs (assessment, section 1).
- **The method.** Reproduce the two shapes offline as fixtures:
  - a last-step finishing call refused with a relaxation or budget note;
  - a commit on a cart emptied just before.
- **The trace.** Trace v14's `finish`, `decline_now` and `sound_end` paths, and the cart writes before the first
  checkout (94 against 65 in race 52).
- **The outcome.** A cause and a v16 candidate. No reserve is added on top.

**P2. The instruments, repaired before the next race** (Wesley R3; a tools commit, recorded as departures).
- `field_divergence.load` reads `hold_item`'s `contents_lines`.
- The replay scripts fail when a world's placed orders yield no purchase, and print the orders read per world.
- The reply classifier takes pacing by pool spread and reads cross-reference requirements as requirements.
- Frozen and repaired verdicts are reported side by side.

**P3. M1, refitted** on races 49-52 with a wording-free reply classifier, for a race-53 judgement. Its first use,
the capture-path re-ask, is dropped (below). M1 stays an instrument for later interviewer changes.

## 3. Assessed and not in v15

| Candidate | Decision | Why |
|---|---|---|
| The capture-path re-ask | **Dropped** | Re-asks yield less than fresh properties in races 50-52 (Wesley's Curlew2 comparison); M1 failed on race 52 |
| Curlew2 grafts (width, re-ask, price re-search, forced nearest basket, leaner search) | **None** | Refuted or rejected on race data in both reviews |
| V1's completion (`cart_sound`, `proven_picks`) | **Queued** | No measured cost yet; its own replay judge |
| One arbitration between the cart review and `pick_swap` | **Superseded by v16** (December 13): `pick_swap` was removed (D1-out), which ends the conflict without an arbitration layer | Basket 2's trace; candidate 1's record (overriding a negative review was right 36 of 49 times) shapes its judge |
| The value-only fallback rule (GUIDE's own text, for the text and facts tests) | **Queued, low** | No race loss traced |
| `PLAN` rule 2 and `spread_text` | **Queued** | Persistent but unproven; pooled over races |
| `silent_hold` on request conditions (arrival, stock) | **Queued, low** | Step cost only |

## 4. Operations and spend

**The order of work.**
1. **Approval.**
2. **The build and the offline gates.** These take a few hours.
3. **The smoke.**
4. **Freeze and reviews.**

The draft makes no submission decision. v15 is a near copy of v13 and v14, so only `emerald`/`hot2`. v13's code
becomes public at 14:04 UTC on 2026-12-17.

**Race overlap.** No local paid run while one of our agents races. None of ours is in race 53's qualifier list.

**Spend.**
- **The ledger.** D-F2-1 is at $13.8971 of $14.30, so $0.4029 is left.
- **The smoke.** It costs about $0.49 (v14's: $0.3955 + $0.0844, plus the rerun $0.0903).
- **The caps.** v13's caps ($0.82 together) avoid refusals. They need D-F2-1 raised to $14.75. The expected spend
  stays near $0.49. The raise is recorded with the run, under the standing approval for update checks.

## 5. Decisions

| Item | Decision |
|---|---|
| The record corrections | Approved and made (`8ba780d04`) |
| G1 as v15's one change | Proposed |
| Approval of this plan | Approved (the user, December 13); the build has started |
| Reviews of the draft before the build | None; the reviews come after the freeze |
| D-F2-1 raise to $14.75 for the smoke | Approved with the plan |
| v14's submission | Not decided; the assessment recommends against spending effort on it |
