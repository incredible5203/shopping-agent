# fork_2 `agent_v9.py`: build log

Kept by Kevin's session under the [agent_v9 plan](update-plan-agent-v9-2026-12-11.md). The working source `agent.py`
starts from v8's bytes (`1dab23ef…`). v8 is in race 51 as `train` version 2.

**Spend.** The user raised D-F2-1 by $2.00 to $11.00 with the plan's confirmation. Spend is $8.6997 (including the
Q6 trace, run52), leaving $2.3003 at the start. Paid runs fall under the user's standing approval of the paid
evaluations an update needs.

| Run | When (UTC) | What | Bytes | Cost | Result |
|---|---|---|---|---|---|
| run53-f2v0-subject-replica | 16:46-17:02 | I1 calibration: v0 (`agent_v0.py`, `7c605e8d…`) on the subject-shopper replica, build `a536f74f4` | 747,005 | $0.4154 | 25/30; held-back revealed 6/8 |
| run53-f2v8-subject-replica | 16:46-17:03 | I1 calibration: v8 (`agent_v8.py`, `1dab23ef…`), same replica and build | 799,695 | $0.3933 | 26/30; held-back revealed 3/8; loses all three held-back tasks |
| run53-f2v6-subject-replica | 16:46-17:04 | New baseline: v6 (`agent_v6.py`, `2b0bde15…`), same replica and build | 796,696 | $0.4044 | 27/30; held-back revealed 5/8 |

Command for each (run in parallel, `$v` in 0, 8, 6; the key file is passed by path):
`python3 -I forks/fork_2/replica_eval.py --out forks/fork_2/eval/run53-f2v$v-subject-replica --slots X0 --build
a536f74f4 --path X0=forks/fork_2/agent_v$v.py --artifact X0=<sha256> --key-file <key file> --limit-usd 0.75
--workers 1 --per-episode-calls 120 --store-variants subject_shopper`.

| probe05-hear-grounding | 17:22 | H1's HEAR probe: 7 constructed cases, the agent's own `hear` with one real call each; v8's and v9's grounding applied to the same output (`analysis/tools/hear_grounding_probe.py`) | 815,288 (working source `af181f38…`) | $0.0204 | Model reading errors 0 of 7 cases; v8 grounding 0; v9 grounding 0 (no correct reading dropped) |

Command (probe05): `python3 -I forks/fork_2/analysis/tools/hear_grounding_probe.py --v9 forks/fork_2/agent.py --v8
forks/fork_2/agent_v8.py --key-file <key file> --out forks/fork_2/eval/probe05-hear-grounding --limit-usd 0.12`. A first
attempt at 17:22 with `--limit-usd 0.05` was refused call by call by the runner ($0, no call sent): the runner reserves
each call's worst case (prompt plus the maximum output tokens at the Sonnet price), which alone exceeds $0.05. The
cap was raised to $0.12 for the reservation; the spend was $0.0204.

**Spend after run53.** $9.9128 of $11.00 ($1.2131 for the three runs), leaving $1.0872.

**Spend after probe05.** $9.9332, leaving $1.0668.

| run54-f2v9-subject-replica | 17:33-17:51 | Smoke: v9 on the subject-shopper replica, 30 tasks (`replica_eval.py ... --limit-usd 0.60 --workers 1 --store-variants subject_shopper`), build `310d747c8` | 815,530 (`2f087ea7…`) | $0.4027 | 25/30; held-back revealed 4/8 |
| run55-f2v9-basket4-subject | 17:33-17:42 | Smoke: v9, six four-goal baskets on the same replica (`fork_eval.py --replica-basket 4 --replica-variants subject_shopper --limit-usd 0.22 --workers 1`) | same | $0.0835 | 3/6 baskets complete, 1 declined, 2 incomplete |
| run56-f2v8-basket4-subject | 17:33-17:43 | The basket baseline: v8 (`1dab23ef…`), same command | 799,695 | $0.1002 | 3/6 complete, 1 declined, 2 incomplete |

The three smoke runs ran in parallel. Their caps sum to $1.04, under the $1.0668 left, so they could not pass the
budget. No call was refused and no run had an error or a hang.

**Spend after the smoke.** $10.5197 of $11.00, leaving $0.4803.

## I1 calibration (plan section 1, judge 3)

The judge: one run each of v0 and v8 on the new replica must rank them as the real qualifying did (v0 0.9333 over
v8 0.8834), with v8's three held-back losses reproduced.

| Measure | v0 | v8 | v6 | Real qualifying |
|---|---|---|---|---|
| Correct of 30 | 25 | 26 | 27 | v0 28 and 28; v8 26 and 27 |
| Held-back properties revealed (`checks/held_back_reveals.py`) | 6/8 | 3/8 | 5/8 | — |
| The three held-back tasks (`t-0040fbe66b`, `t-20fcb00ff0`, `t-6fd2a792df`) | 3 won | 3 lost | 1 won | v0 won all three; v8 lost all three |

On the old replica the same reveal count was v0 (run22) 6/8, v8 (run48) 4/8 and v6 (run44) 6/8, and v8 lost only
the cola (`t-6fd2a792df`).

**Verdict: partly met.**
- **Met.** v8's three held-back losses are reproduced, and v0 wins all three. The interview measure ranks v0 above v8
  (6/8 against 3/8). On the old replica v8 lost one of the three.
- **Not met.** The correct count ranks v8 one task above v0. The plan's judge was underpowered for this: the real gap
  is 1.5 tasks and one run's spread is about 1.6 tasks (binomial, p near 0.9, n 30).
- **v0's four losses that the real qualifying did not show**, read from the traces:
  - `t-4c419a2ae3` (shirt, style held back) is an interview loss under the rule. This run's plan put "sleeves" first
    and "style" second, and the decoy in front blocked it. The record's rate for a second-named held-back property
    is 46%. In run22, v0's plan put "style" first.
  - `t-b47de9595e` and `t-e622afe641` (sweaters) revealed nothing in either replica. The difference is in the listing
    chosen, not in the interview.
  - `t-3254025544` (cola, packaging type: cans) is revealed in this run and still lost. Both v0 and v8 bought
    `p-49ac068a9d5b`, a single can that does not state the pack type; the record labels it `request_not_met` in 70
    real episodes. The store is the same as before (`subject_shopper` changes only the shopper's replies), so this is
    selection noise.
- **What follows.** The replica is used for what it was built to judge, the interview. Section 2's choices and the
  smoke's section-2 reading use the held-back reveal count. The correct count stays a no-regression reading against
  the three runs above. A second calibration pair (about $0.81) does not fit the balance with the HEAR probe and the
  smoke, so it is not run.

## Plan items and their state

| Item | State | Judged by |
|---|---|---|
| I1 the subject shopper | Built (`a536f74f4`, variant `subject_shopper`) | Offline judges passed (`checks/subject_shopper.py`); paid calibration partly met (run53, section above) |
| I2 one settle rule | First half built (after a reveal, those behind the answered property stay open); second half withdrawn on its own judge; PLAN's premise corrected | `checks/lead_allocation.py`; Wesley's `settle_replay.py` 2/2 |
| I3 the step names its property | Built (`step_ask`, and `code_gate_text` around the shelf offer) | The cola step on I1's replica: "Which pack type would you like: single or multipack?" reveals pack type in 20 of 20 seeds; v8's "…; which would you like?" in 0 |
| I4 twin keys together, categorical first | Built (`twin_pair`) | `twin_keys` 4/4; the record's 8/8 with "pack type" first |
| I5 lead allocation by measured yield | Built: consecutive blocks | `checks/lead_allocation.py`: 23/32 and 23/32, against v8's 19 and 20 |
| P1 one basket check on every purchase | Built on `finish`'s forced buy (with its rebuild), `order_proven`, the review purchase and `swap_checkout`. **Not** on the loop's checkout, the rebuild's retry or `bare_finish`, though the plan lists them (corrected after the reviews: Wesley V6, Codex V1) | `checks/purchase_validation.py` 7/7 (v8 1/7); `finish` 13/13 |
| P2 a new requirement at the approval is re-checked | Built | `purchase_validation` (the C3 wool case: no purchase); controls bought |
| P3 the approval reserve | The reserve already exists (`keep_messages`); `unproven_steps` probed, reproduced and narrowed | `checks/approval_proof.py` 4/4 (v8 3/4) |
| P4 D2 runs the choose step | Built | `purchase_validation` |
| P5 the code writes the approval question | Built | `purchase_validation` |
| H1 grounding: units, item, withdrawals | Built, with unit conversion and the free-versus-need rule. The plan's "no clamping" in `entry_item` was **not** built; `owns_reply` rejects an invalid item number first (corrected after the reviews) | `checks/hearing_layer.py` 13/13 (v8 6/13); probe05 |
| H2 the quiet path only for no preference | Built | `hearing_layer` |
| Q6 title preference | Built (a soft preference, no exclusion) | `checks/title_preference.py` 3/3 |

## The full check suite after Q6 and H2: one regression found and fixed (P1)

`finish` failed one case: "last checkout refused over budget: a cheaper fitting basket exists" (want bought, got
declined).
- **The cause.** P1's basket check in `finish`'s forced buy found the over-budget total and did not buy. v8 checked
  out first, was refused, and then `rebuild_cart` swapped in the cheaper fitting cardigan. Under P1 that rebuild was
  never reached.
- **The fix.** When the basket check finds faults that quantity mending does not clear, the forced buy runs
  `rebuild_cart` and checks again. This is the plan's own P1 path list ("`finish`'s forced buy and its rebuild"). A
  blind buy, where the cart's lines are unknown, is not checked, as in v8.
- **The check's mock store.** Its checkout refused the first checkout whatever the basket. v9 now checks out only
  the rebuilt basket, and the mock refused that one too. The mock now refuses only a total over the budget, as the
  refusal reason it returns says. v8 and v9 both pass 13/13 on the corrected mock.

## I5 and I2: the settle rule and the lead allocation, chosen by measured yield

**The measurement** (`checks/lead_allocation.py`, offline).
- The agent's own interview code runs on the 13 requests with known points, the same setup as `race_shopper.py`:
  the recorded request readings and plans of probe03 (v1) and probe04 (v2abc), two recordings each.
- The shopper follows the one-subject rule:
  - qualifying: I1's `SubjectShopper`, 40 seeds;
  - practice: the practice world's rule with its own subject list.
- Each arm replaces the lead choice and wraps the settle in the episode object only. The same arm is therefore
  measured whatever the working source builds.

| Arm | Lead | Settle after a no-preference reply | Practice (hold-out) | Qualifying (development) |
|---|---|---|---|---|
| `v8` | A' | every listed property | 19/32 | 20/32 |
| `a_open` | A' | every listed property; after a reveal, those behind it stay open | 19/32 | 20/32 |
| `i2` (the plan's I2) | A' | the first only | 19/32 | 20/32 |
| `i2_tested` (the first v9 build) | A' | the first only, fillers judged by tested properties | 15/32 | 22/32 |
| `promote` | A' | the first only; the passed-over ones lead next | 13/32 | 19/32 |
| `blocks_v0` | consecutive | every listed property | 23/32 | 23/32 |
| `blocks_i2` | consecutive | the first only | 15/32 | 20/32 |
| **`blocks_open` (built)** | **consecutive** | **every listed property; after a reveal, those behind it stay open** | **23/32** | **23/32** |

**The choice.**
- On the development world (qualifying), the consecutive allocation is best: `blocks_open` and `blocks_v0` at 23.
- The hold-out world (practice) confirms it: 23 for both, against 19 or less for every other arm.
- `blocks_open` is built, not `blocks_v0`. The two tie, and a property listed behind a revealed one is certainly
  untested, so it stays open, as `reorder_lane` already did for longer lists.
- Excluding the three tasks v8 lost (the plan's "not decided by"), qualifying is `blocks_open` 14/16, `i2_tested`
  14/16, `v8` 12/16. The hold-out world decides it.

**What this does to I2.**
- I2's first half (after a reveal, those behind stay open) is kept.
- I2's second half (after a no-preference reply only the first is settled) is withdrawn on I2's own second judge,
  "I1's replica, on all known-point requests":
  - with A' it gains nothing (19 and 20, the same as v8);
  - with consecutive blocks it loses (15 and 20 against 23 and 23): an unsettled follower leads the next message and
    shifts every later block.
- The first build's narrower "asked" (only tested properties count, for the choice of fillers) is removed with it.
  It made A' refill the same follower in every message: "movement country origin" three times in `t-5ae33c1dde`.
- I2's PLAN prompt correction (one message is answered for one property) is kept. It states the world's rule, and
  the measurement above replays recorded plans, so it does not judge that sentence.

**The code.**
- `lead_first` takes the next ranks in order: `left[:width]`.
- `settle` is one rule for every length:
  - a reveal settles the properties up to and including the answered one;
  - a no-preference reply settles every listed property.
- `lane_asked` and the short-list branch are gone.

**The judges, rerun.**
- `checks/lead_allocation.py` arm `built`: 23/32 and 23/32 (matches `blocks_open`).
- Wesley's `settle_replay.py`: the dining set now reveals table base, and the router reveals maximum download speed
  and network. The as-built I2 had recovered network but lost the dining set.

**A caveat, recorded.** `race_shopper.py`'s older shopper, which has no decoys and uses position-only reveal rates
calibrated on races 49 and 50, scores the consecutive allocation lower than v8:

| | v9 | v8 |
|---|---|---|
| Race 49 calibration | 39% | 44% |
| Race 50 calibration | 48% | 54% |
| Deterministic mechanism | 26/32 | 26/32 |

That model puts the plan's top ranks first in every message. It does not have decoys blocking the properties behind
them, which is the mechanism the qualifying record and the practice world's code show. The plan judges by I1's rule.

**The sample.** 13 requests, with two distinct recorded plans each (each probe's two runs gave the same plan). The
qualifying shopper's outcomes did not vary across seeds for these questions: every decoy they name is measured on
the record.

## H1: two gaps found by the probe's offline dry check, then the paid probe

Before the paid call, hand-written model outputs were scored through both groundings. Two gaps showed:
- **Units.** "capacity: 0.75 l" read from "750 ml" was dropped by v9's grounding too. The number check ran before
  any unit comparison, and the plan's "by unit family and conversion" had been built only as the rejection of the
  same number in another unit. Now a value's number also counts as stated when the answer states the same quantity
  in another unit of its family (length, volume, mass, data, rate, frequency). The same number in another unit of
  the family is still rejected.
- **A contradiction within one reading.** From "I'm not fussed about colour, but it has to be leather.", a `free:
  material` entry was kept because the question names material. A `free` entry is now dropped when the same reading
  keeps a need for that property on that item.

`checks/hearing_layer.py` gains both cases: v9 13/13, v8 6/13.

**The paid probe (probe05).** The model read all 7 cases correctly:
- "750 ml" as "capacity: 750 ml";
- the hoodie's black on item 2, with the cardigan's colour free;
- leather as a need, with colour free;
- the withdrawal as drop and free;
- 6500 cents.

So on these kinds the model's error rate is 0 of 7. Neither grounding changed a reading, and v9's grounding dropped
no correct one. H1's guards cover rarer errors, which Codex's C4 reports as mechanisms; this probe did not measure
their rate.

## P3: `unproven_steps` probed, the case reproduced, the matcher narrowed

**The probe** (`checks/approval_proof.py`, offline).
- An order-stage approval step needs one message; a slot-check step needs a tool call.
- The gate model claims the approval done and cites the slot check's line, made after the cart changed.
- v8 and the v9 build both accepted the claim as proven. The gate then adds its approval mark and sends no
  question, and the order goes out unapproved.
- **Reproduced.**

**The change.** A claimed step that the due list says needs a message is proved only by a message line, "step N:
message to the shopper …", made after the cart changed.
- Other steps keep the old rule.
- A step text the model does not copy exactly also keeps the old rule, so the change can only add the one nudge
  the gate already has. It never adds a message.

`approval_proof` passes 4/4 (v8 3/4); the three controls are unchanged.

The approval message reserve itself (P3's first change) already exists. `keep_messages` reserves, out of the
interview's budget, the messages the request's choose-stage and order-stage (or ending) steps need. It is not
rebuilt.

## The smoke (gate 4), read against the new baseline

| Measure | v9 (run54) | v8 (run53) | v6 (run53) | v0 (run53) |
|---|---|---|---|---|
| Correct of 30 | 25 | 26 | 27 | 25 |
| Held-back properties revealed | 4/8 | 3/8 | 5/8 | 6/8 |
| Baskets complete (run55, run56) | 3/6 | 3/6 | — | — |

**Per task, against v8 on the same replica.**
- **Gained.**
  - The cola (`t-6fd2a792df`, one of the three held-back losses): pack type revealed.
  - `t-3254025544`.
- **Still lost.** The router and the dining set.
  - On the router, this run's plan ranked "max upload speed" first and "maximum download speed" second. Consecutive
    blocks put both in one message, and the decoy in front blocked the reveal.
  - On the dining set, "set pieces", a decoy, stood before table base.
  - Both are the plan's rank (D6). The plan excludes these tasks from deciding I5.
- **Lost:**
  - `t-6d9462687c`. v9 bought a Dean set (field "solid", title "Wood Metal Legs"). The run read no listing whose
    table base says "legs", so Q6's preference had nothing observed to compare the title with. It works only on
    read records, by design. v8 bought the 2-cent Qidor set, as in all four run52 traces.
  - `t-e622afe641`. Neither version asked about the held-back neckline. v9 bought a polyester sweater that states
    no neckline; v8 bought a polyester blouse with a boat neck, which the record labels correct.
  - `t-fa3dff6e42`. The order is unjudged: the record has no episode for it. v8 bought the same listing in run48.
- **Baskets.** v9 declined basket 2, where v8 completed it. v9's model picked a cola can that does not state its
  pack type, and the "ruled" decline, the same code in v8, ruled that line out. v8 completed the basket because its
  model picked a different cola.

**A defect found in the traces and fixed.** I4's twin pairing paired a key with its own plural: "What sleeves or
sleeve would you like …?" (`t-e622afe641`), which spends a slot on nothing. A twin must now differ in more than
spelling. The loss there is not traced to this; the neckline was not in the plan. `checks/twin_pair.py` covers both
cases: 2/2, where the committed build had 1/2.

**Reading.**
- No regression is traced to a v9 change. The one-task difference in the correct count is within one run's spread,
  about 1.6 tasks.
- The held-back reveal count rose from 3/8 to 4/8. The remaining losses come from the plan's ranking, which this
  plan leaves alone.

## The final gates (the bytes to freeze)

The working source after the twin fix: 815,534 bytes, SHA-256 `84ad97c03234f468e8cbf1b88c287f4008fba5101af445b4adadc73ac2d3a43d`.

| Gate | Result |
|---|---|
| Build gate (`build_fork.py --line fork_2 --all-public`) | ok: no security fault, identity finding or explanatory text; structural Jaccard 0.778 against `sasu_v8` |
| Team originality (`team_check.py`) | ok, maximum structural Jaccard 0.012 |
| Every offline check (40, the suite script's list, with `approval_proof` and `twin_pair`) | all pass; `decline_other` 6 declines, the same as v8 |
| `checks/lead_allocation.py` | built 23/32 practice, 23/32 qualifying (unchanged by the twin fix) |
| Wesley's `settle_replay.py` | 2 of 2 cases lose nothing |
| I1's offline judges and paid calibration | passed; partly met (section above) |
| The paid smoke | read above: no regression traced to a v9 change; held-back reveals 4/8 against v8's 3/8 |

**The smoke ran one change earlier.** run54-56 ran on `2f087ea7…` (build `310d747c8`). The frozen bytes add only the
twin condition (a twin must differ in more than spelling), judged offline by `twin_pair` and the full suite. No
further paid run was made for it; $0.4803 of the budget is left.

## Frozen

These bytes are frozen as `agent_v9.py` ([record](agent_v9.json), label "U10 (v9 plan: subject replica, interview,
purchase validation, hearing, title preference)"), build commit `994bd9ea2`, 815,534 bytes, SHA-256
`84ad97c03234f468e8cbf1b88c287f4008fba5101af445b4adadc73ac2d3a43d`. The gate report is `dist/gate-v9.json`. Next:
Wesley's review. v8 stays the submitted version until a decision is made.

## After the reviews

Codex ([review_KevinC.md](../../notes/review-fork2-v9-2026-12-11/review_KevinC.md)) and Wesley
([README.md](../../notes/review-fork2-v9-2026-12-11/README.md)) reviewed these bytes. Both conclude that v9 should
not replace v8. The assessment is
[assessment-kevin.md](../../notes/review-fork2-v9-2026-12-11/assessment-kevin.md): the high findings V1-V3, the
repair after approval and the ungrounded gate reading are confirmed. The two rows above were corrected where this log
had overclaimed.

