# fork_3, a fork of XING v2: plan of the first version

**Written.** December 14, 2026, from 06:30 UTC, by Wesley's Claude session, on the user's instruction ("make the
plan of the XING v2 fork version"). It follows [the study of XING v2](analysis.md), whose sections it cites as
"study, section n".

**For.** The user; Kevin's builder session, which builds every fork line; Anthony.

**State of this file.** Section 2 (the measurement and the rule for the ceiling) was written and committed before
any paid call of that measurement was made. The other sections follow in later commits.

## 1. The user's decisions (December 14, about 06:20 UTC)

In the user's words, translated:

1. "XING v2 becomes the third fork."
2. "The cost ceiling: as recommended." The recommendation was: measure XING v2's spend, then take the lowest
   ceiling that keeps the sonnet reading of the request and one heavy cart judgment (study, section 9).
3. "Whether v18 races is my decision."
4. "The hotkey is decided after the fork version is built. For now ridge/hot1 is foreseen."

And about the measurement:

5. "Running XING v2 on the replica matrix, paid: approved."
6. "Check that it does not overlap with the paid tests of Wesley's other session, and do not waste cost."

Earlier the same day, in the other session, the user allowed a fork build a ceiling up to what the validator's
own evaluation permits ([v18 briefing](../fork2-phase1-phase2-wesley-2026-12-13/v18-briefing.md), section 8).

## 2. M0: XING v2's spend, measured before the ceiling is chosen

### 2.1 Overlap with the other session's paid runs (checked at 06:27 UTC)

- **No arm is run twice.** The other session's wave in flight (`e12`, 40 runs) holds fork_2 arms only: the v18
  reference with its ceiling at $0.0489 (`v17_j5k6_cap10.py`) on cells A to D and K2 to K5 at four seeds, and the
  v18 reference itself (`v17_j5k6.py`) on K4 and K5. No run of XING v2 exists under
  `/work/_tensor/oro/local-runs/`.
- **No comparison arm is run here.** v17, the source under the ceiling and at its own limits, and the v18
  reference were measured by that session on the same cells and seeds; their runs are read, not repeated.
- **Headroom (06:29 UTC, `key_headroom.py`).** The account's credit is the bound: $52.92 left, from which the
  other session's wave is still to be paid.

### 2.2 Design: staged, so that no more is spent than the rule needs

The approval covered the whole matrix: six cells at four seeds, 568 episodes, estimated at $25 to $35. The rule of
2.4 reads spend, which varies with the task far more than with the shopper's seed, so it is run in stages:

| Stage | Runs | Episodes | Estimated cost | Runs when |
|---|---|---|---|---|
| 0, smoke | cell A, seed 0, two tasks | 2 | $0.10 | first. It checks only that the unmodified source runs under the runner: the episodes end by themselves, a message reaches the shopper, every call is logged with its cost |
| 1 | cells A, B, C, D, K2, K3 at seed 0 | 142 | $7 (range $5 to $10) | after the smoke |
| 2 | the same cells at seed 1 | 142 | the same | only if the rule of 2.4 is undecided after stage 1 |

Not run: seeds 2 and 3, and baskets of four to six goals. Each would need a question of its own.

**The instrument.** [`scripts/run_xing_cell.sh`](scripts/run_xing_cell.sh) over
[`scripts/run_xing.py`](scripts/run_xing.py): the logged runner of the phase 1 plan, unchanged. The source is
staged by the runner from the commit that archived it, by SHA-256 (`85dc6834…ca4e`), so it runs byte for byte.
XING v2 creates two module-level proxy clients more than the fork runner replaces (`_km_llm` and `_km_env`, for
its interviewer); the wrapper makes those two names forward to the clients the runner does replace. Neither the
source nor the runner is edited. Outputs go to `/work/_tensor/oro/local-runs/wesley-2026-12-14/m0/`.

### 2.3 What is read (fixed before the run)

1. **Spend of each episode, and spend by kind of call.** A call's kind is read from its prompt: the head of its
   system message or of its first message, matched against XING v2's own prompt constants (taken from the source
   by syntax tree). Kinds: the request reading, the loop, the question plan, the reply reader, the note reader,
   the cart judgment (heavy, light), the decline review, the gate, the chain reader, the alternates, the shape
   reader, others.
2. **For every episode with a heavy cart judgment**: c1, the spend before the first one starts, and h, its cost.
   H90 is the 90th percentile of h over all heavy cart judgments of the stage.
3. **Passes by cell**, beside the arms already measured on the same cells and seed. Reported, and no part of the
   rule: the matrix did not predict race 53 (study, section 7.1).
4. **Whether an episode was whole**: no call refused for the key's limit or the account's credit (status 402 or
   403), some spend. Only whole episodes are read.

### 2.4 The rule for the ceiling (fixed before the run)

The user's decision: the lowest ceiling that keeps the sonnet reading of the request and one heavy cart judgment.

- **The levels.** $0.0377, $0.0433 and $0.0489 an episode: 80%, 90% and 100% of the race cap by the formula of the
  run-cost rules for a ceiling that holds for any task mix, `(share × $5 − $0.0067 × 90) / 90`.
- **The sonnet reading of the request** is the first call of an episode and is kept at every level: the fork does
  not move it to the light model. What a level changes is what is left after it.
- **A heavy cart judgment is kept at level L** in an episode when c1 + H90 ≤ L. A guard that checks a call before
  it is made has to assume a dear judgment, so the 90th percentile stands for the call's cost.
- **kept(L)** is the share of the episodes with a heavy cart judgment in which it is kept at L, one-item cells and
  baskets together. It is reported for the two apart as well.
- **The level taken** is the lowest L with kept(L) of 90% or more. If no level reaches 90%: $0.0489 when
  kept($0.0489) is 75% or more; otherwise no level is taken, and the request read by the light model at high
  effort is measured before a ceiling is set (a new paid run, which needs its own approval).
- **Undecided**, and stage 2 runs: when kept(L) of the level that decides lies within 5 points of its threshold,
  or fewer than 40 episodes of the stage carry a heavy cart judgment.
- **Mine, not the user's:** the 90%, the 75% and the use of H90 are my operational reading of the user's sentence.
  They are fixed here before any result exists, and they are the user's to change.

**What the rule does not decide:** what a ceiling costs in passes. That is the judge of the build, the fork
against XING v2 unmodified (section 6).
