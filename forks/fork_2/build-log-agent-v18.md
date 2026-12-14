# fork_2 `agent_v18.py`: build log

Kept by Kevin's builder session. **The plan is Wesley's**
[v18 briefing](../../notes/fork2-phase1-phase2-wesley-2026-12-13/v18-briefing.md), with the user's decisions of
December 14 (its section 8). It was assessed in
[assessment-kevin.md](../../notes/fork2-phase1-phase2-wesley-2026-12-13/assessment-kevin.md); the record
corrections were approved.

**The instructions** (December 14, translated):
- "Start the v18 offline build. Paid tests are allowed too."
- "I will replace the API key for v18's paid tests, so tell me before they run."

**The starting point.** v17's bytes (`agent_v17.py`, `2b23198a…`).

## The build

[`make_v18.py`](analysis/v18-build/make_v18.py) ([out](analysis/v18-build/out/make_v18.out)) works in two stages.

**1. It rebuilds the briefing's reference from v17** with Wesley's own build scripts, in the briefing's order:

| Script | What it is |
|---|---|
| `arms/build_j.py ej5` | **B:** the cart judge is told each cheaper listing's category, and a heavy review is not undone by a light one |
| `arms/build_k.py k6` | **C:** the planner picks among the keys read, names a misspelt key in a field of its own, and replies with nothing but the JSON |
| `arms/build_cap.py 1.0 0.8` | **D:** the spend ceiling rises to $0.0489 for calls of the light model; every heavy call keeps $0.0377 |

The result equals `arms/v17_j5k6_capl.py` byte for byte (788,526 bytes, `646b572c…`).

**2. It makes the two changes the briefing leaves to the build** (its section 2.1):
- **Was the review heavy? It is now read from the call, not its cost.** `CartCheck.check_cart` reads it from the
  last judgment call of this check that answered: a `model_rows` row of kind `check` or `check.judges` with no
  `status` (`failed_call` sets one). The prototype took a cost of at least $0.004 instead. A reply served from the
  `ask` cache writes no row, so it counts as not heavy, as it did by cost.
- **The prototype's state moves out of `self.__dict__`.** It made its state on first use; the state now lives where
  each class keeps its own:
  - `review_named` and `review_stands` in `CartCheck._state`;
  - `said_as` in `Interview._state`.

**The result.** **788,651 bytes, SHA-256 `9ea1bde8769a937686a5c316140eea3629138006986c6cf15c098f341716b8d7`.**
- **Against the reference,** seven units differ: the two `_state` methods and the five users of that state.
- **Against v17,** 14 functions differ, `_spelt_alike` is new, and `PLAN` and three spend constants change.

**A check restated** ([`checks/ceiling.py`](checks/ceiling.py)).
- **Why.** Its two cases that stated the one line of $0.0377 now read which form the agent has. An agent that
  defines `HEAVY_CEILING` is held to $0.0489 for light calls and $0.0377 for heavy calls.
- **v17's output is unchanged** (7 of 7). **v18 passes 7 of 7.**

## The offline gates

| Gate | Result |
|---|---|
| Build gate ([`dist/gate-v18.json`](dist/gate-v18.json)) | pass: 788,651 bytes; no security fault, identity finding, team identity or explanatory text; structural Jaccard 0.811 against `sasu_v8` (v17 0.823), prompt 0.892; worst unpublished 0.077 / 0.361 |
| Binding check 2 (team code) | `team_check.py` counts 138 functions and 82 paragraphs shared with fork_3. **All occur in a public agent** (`Cairn`, the common ancestor): [team_overlap_public.out](analysis/v18-build/out/team_overlap_public.out) |
| Originality ([source_similarity.out](analysis/v18-build/out/source_similarity.out)) | 157 substantive reachable changes (v17: 152), none unreached; 2 unreachable functions, the source's 2 |
| The suite, 46 checks, against v17 at the same time | **40 identical; 6 change, none for the worse:** `caps` (the thresholds D moves), `ceiling` (restated, 7 of 7), `cost_replay` (the ceiling it prints), `picks` (the record now carries the category), `lead_allocation` 23 → 24 of 32, `race_shopper` 26 → 27 points revealed |
| The suite against the reference | identical in every check but the restated `ceiling`: the build's two changes change no output |
| Cross-replay of v17's smoke (run76, run77) ([`cross_replay_v18.py`](analysis/v18-build/cross_replay_v18.py), [out](analysis/v18-build/out/cross_replay.out)) | all 36 episodes diverge, each at its first question-plan call: C changes the plan's prompt. This is a record, not a gate |

## The paid steps

**The key** (translated): "I have replaced the key. Start the paid tests."
- The user replaced `/root/.oro-openrouter-key` at 12:02 UTC. Its account is not the one behind ridge/hot1's
  management key: $27.94 of credit was left on it, against $182.59 on that one.
- So the runs did not overlap race 54's account, whose qualifying was still open and whose race starts after
  19:00 UTC.
- No other paid run was in flight.

**The ledger.** D-F2-1 was raised from $15.75 to $27 under the user's permission ("Paid tests are allowed too").

| Run | When (UTC) | What | Bytes | Cost | Result |
|---|---|---|---|---|---|
| run78-f2v18-subject-replica | 12:03-12:20 Dec 14 | Smoke on the bytes to freeze (`9ea1bde8`, build `890e06a09`): the subject-shopper replica, 30 tasks (`replica_eval.py ... --limit-usd 0.60 --workers 1 --per-episode-calls 120 --store-variants subject_shopper`) | 788,651 | $0.3967 | **28/30**; no call refused |
| run79-f2v18-basket4-subject | 12:03-12:12 Dec 14 | The same bytes: six four-goal baskets (`fork_eval.py --replica-basket 4 --replica-variants subject_shopper --limit-usd 0.22 --workers 1 --per-episode-calls 120`) | same | $0.0905 | **19/24 goals**, 3/6 complete, none declined; no call refused |
| exit judge (`v18x/`, 40 runs) | 12:03-12:30 Dec 14 | The briefing's exit judge with [`run_cell_v18.sh`](analysis/v18-build/run_cell_v18.sh): cells A, B, C, D, K2, K3 at seeds 0-3, and K4, K5 at seeds 0-7; limit $1.50 a run; 24 at a time | same | $9.6171 | 656 episodes; no error, hang, soft crash or refused call |

**Spend after them.** $25.5053 of $27. The new key's account was left with $17.85.

### The exit judge

The runs are compared with Wesley's runs of the same cells and seeds (`e10/`, linked into `v18cmp/`). The arms are:
- `ctl`: the source under the team's ceiling;
- `wide`: the source at its own limits;
- `v17`;
- `v18b`: the briefing's reference with B and C, at $0.0377.

The outputs are [matrix_v18.out](analysis/v18-build/out/matrix_v18.out), the direct pairs
`matrix_{v17,wide,ctl}_v18.out` and [ceiling_v18.out](analysis/v18-build/out/ceiling_v18.out).

| | ctl | wide | v17 | v18b (reference) | **v18** |
|---|---|---|---|---|---|
| One-item cells, of 480 | 325 (67.7%) | 354 (73.8%) | 349 (72.7%) | 361 (75.2%) | **370 (77.1%)** |
| Basket goals K2 + K3, of 212 | 121 | 127 | 161 | 163 | **166** |
| Held-back needs heard, of 128 | 59 | 66 | 64 | 69 | 68 |

| v18 paired against | Cells A, B, C, D (net, z) | One-item, all | Basket goals |
|---|---|---|---|
| v17 | +8 (+2.14), +14 (+2.33), −2 (−0.53), +1 (+0.17) | +21, z = +2.13 | +5 |
| wide | +4, +7, +2, +3 | +16, z = +1.89 | +39 |
| ctl | +14, +13, +8, +10 | +45, z = +4.57 | +45 |
| v18b | +2, +5, −2, +4 | +9, z = +1.10 | +3 |

**The bars (briefing, section 7): all pass.**
- **No cell below v17 or the control at z ≤ −2.** The lowest is cell C against v17, at −0.53.
- **Not below the source at its own limits over the one-item cells:** +16.
- **No soft crash, error or hang** in 656 episodes.
- **No episode above $0.0489.** The dearest was $0.0427.
- **No heavy call paid with more than $0.0377 spent after it.** The most was $0.0293.
- **It agrees with the reference:** 370 one-item passes against 361 (the bar is within 18), and 166 basket goals
  against 163.

**Change D, on the long baskets** (`ceiling_report.py`, part 5; v18 against the reference, 176 paired episodes):
- **Where the reference's loop was refused for want of money** (13 pairs): v18 met 44 goals of 56 against 29, and
  declined 2 baskets against 5.
- **Where it was not** (160 pairs): level, 394 against 400 of 538.
- **A light call was refused for money** in 1 episode of 176, against 14.
- **Four goals** are 10 against 20 in the pairs. Two of those pairs are the briefing's known fault, a first reading
  that gives one item's budget to the whole order (section 6 there): 0 goals against 7. Without them it is 10
  against 13.

### The smoke against v17's (run76, run77)

([out](analysis/v18-build/out/smoke_compare.out))

| Measure | v18 (run78, run79) | v17 (run76, run77) |
|---|---|---|
| Correct of 30 | 28 | 28 |
| Basket goals of 24 | **19** | 17 (+1 unjudged) |
| Baskets complete / declined | 3 / 0 | 2 / 0 |

- **Gained:**
  - `t-e622afe641` (replica);
  - basket 2's `t-32cbbe307e`;
  - basket 6's `t-dea5de2a48` (unjudged in run77).
- **Lost: `t-6fd2a792df` (the cola, held-back pack type), traced.**
  - **v17.** It asked "pack size or capacity" second and heard "pack type locked to single".
  - **v18.** It planned the same first three keys (packaging type, storage type, pack size) and asked "pack size or
    flavor" second. The shopper answered generically.
  - **The cause:** dialogue variance in the pairing of the second question and the shopper's answer. It is not a
    defect of B, C or D.

**The stop condition is traced:** the one loss is variance.

## Frozen

The bytes are frozen as `agent_v18.py` ([record](agent_v18.json)):
- **Label:** "U19 (v18: v17 with the v18 briefing's B, C and D: the cart judge told each cheaper listing's category
  and a heavy review kept; the planner choosing among keys read, with spelt names and a JSON-only reply; the ceiling
  raised to $0.0489 for the light model only)".
- **Build commit:** `e36d7b4ea`, as the record gives it. The source bytes are unchanged since `890e06a09`, the build
  the smoke and the exit judge measured.
- **Size:** 788,651 bytes.
- **SHA-256:** `9ea1bde8769a937686a5c316140eea3629138006986c6cf15c098f341716b8d7`.
- **Gate report:** `dist/gate-v18.json`, rewritten by the freeze run, which passed again.

**Not reviewed.** Whether v18 races is the user's decision. Only `emerald`/`hot2` carries the line; its next
submission has been allowed since 2026-12-14 10:27 UTC.

**AGENTS.md's run-cost rules 1 and 3** now state the decision for forks: the cap itself, and $0.0489 an episode,
with heavy calls allowed a lower line inside the episode (`33b3e54a4`, approved by the user as proposed).

