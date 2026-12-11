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

| Item | State |
|---|---|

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

