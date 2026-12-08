# R18 paid real-model evaluation

Plan section 7.4 of the [R18 update](../../six-candidate-r18-update-plan.md)
requires a paid real-model evaluation of the exact built bytes before any
submission decision. The user authorised its scope; each run starts only on
the user's instruction. With the 19:00 UTC submission deadline the user
instructed on December 8 to evaluate the three primaries in parallel with the
remaining release gates (M0 first, S0 and X0 after their rebuild), then, after
run 1, to evaluate five engines at 10 goals each at once.

## Runner

[`paid_eval.py`](paid_eval.py) is adapted from the R17 reproduction runner
([`live_compile_repro.py`](../r17-m0-hot2-2026-12-07/real-inference-repro/live_compile_repro.py)).

- **Bytes.** It extracts the six artifacts from the build commit `1b20c249`
  ("Build six R18 candidates from committed inputs") and checks each SHA-256:
  S0 `27c6e731`, S1 `635776f6`, M0 `fcd81127`, M1 `478a85bf`, X0 `7dad89e9`,
  X1 `332f09d9`.
- **World.** The R16 `LiveWorld`, the same released-style harness as the R17
  paid reproduction, judged by `r16_live_worlds.judge`.
- **Inference.** Requests go to OpenRouter after the public proxy's outbound
  transforms; the raw upstream body is returned to the engine.
- **Scope (decided by the user).** All 30 public goals for S0, M0 and X0; 10
  goals for S1, M1 and X1 (every third goal in `GOAL_SPECS` order, starting
  with the first): 120 episodes.
- **Limits.** A hard total of $15 (the runner refuses a higher limit). Before
  each call it reserves a conservative estimate from the payload size and
  `max_tokens`; a call starts only while spent plus reserved plus its estimate
  stays within the limit, so concurrent workers cannot exceed it. There is a
  per-episode cap of 60 calls and a 900 s watchdog per episode.
- **Records.** `calls.jsonl` holds every request and raw response; these
  become the new offline fixtures. `episodes.jsonl` and `events/` hold each
  episode's world actions, orders, declines, verdict and inference events.
  `summary.json` reports, per engine, the verdicts, wrong orders, first world
  actions, mean episode cost and the projected cost of a 30-episode run
  against the $2 cap.
- **Key.** It is read from `--key-file`, never printed or recorded; every
  record line is checked, and the output folder is scanned for key material
  at the end.

## Dry-run validation (no network)

- `--dry` over the full scope: 120 episodes, 442 calls, $0, no error, no
  watchdog expiry, no key material.
- `--dry --limit-usd 0.05` on two episodes: 2 calls admitted and 8 refused by
  the limit.
- `--limit-usd 20` is refused.

## Command for the paid run (on the user's instruction)

```
python3 -I notes/submissions/r18-paid-eval-2026-12-08/paid_eval.py \
    --out notes/submissions/r18-paid-eval-2026-12-08/run1 --workers 6 --key-file <path>
```

## Run 1: M0, 30 public goals (13:20-13:22 UTC)

Runner SHA-256 `356fad07`, build `1b20c249`, M0 `fcd81127` (final M0 bytes).
Output: [`run1-m0/`](run1-m0/).

- **0 of 30 correct; 0 world actions.** Every episode made three compile
  calls (Haiku, a cited Haiku repair, Luna) and stopped at the first stage
  (`contract_or_evidence_unresolved`). No wrong order. Spend $0.112 for 90
  calls (projected $0.11 per 30-episode run).
- **Cause, from the 90 real responses:** 89 declare `complete:false` with
  paraphrase notes in `unresolved`, and 74 of them carry no clause ledger, so
  M0's completeness rule (a false flag gives way only to a full clause ledger)
  refuses them. 53 use the placeholder kind `"product"`; the cited same-model
  repair returns the same kind. Cited checks: "request compilation is
  incomplete" 39, "item kind must come from the request quote" 39.
- **Why the offline gates passed:** the replay gate served the recorded real
  body and then a *scripted* minimal repair of it, which fixes exactly these
  fields; the real models do not. The real-output gate therefore measured the
  scripted repair, not the models' own repair.
- The 90 real responses in `run1-m0/calls.jsonl` are kept as offline fixtures.

## Run 2: five engines, 10 public goals each (13:27-13:32 UTC)

Runner with `--build`/`--artifact` options (default build `1b20c249`), same 10
goals for every engine (every third goal in `GOAL_SPECS` order). M1, S1 and
X1 are their final bytes; S0 and X0 are the checkpoint bytes before the R1/R2
repairs. Output: [`run2-five/`](run2-five/). Spend $1.071 for 439 calls
(cumulative $1.18 of the $15 limit).

| Engine | Correct | Reached a world action | Projected 30-episode run | Main stop |
|---|---:|---:|---:|---|
| X0 | 1/10 | 8/10 | $1.25 | `no_progress_stop` 5 |
| S0 | 0/10 | 3/10 | $0.07 | `unresolved` at compile 6 |
| M1 | 0/10 | 2/10 | $0.11 | coverage 8 |
| S1 | 0/10 | 0/10 | $0.08 | configure 10 |
| X1 | 0/10 | 0/10 | $1.71 | first stage 10 |

No wrong order in any run. X0's most frequent refusals of real output: a
stated minimum-price objective in model wording not accepted (141), read
refusals as repeats leading to no progress (223), the decline-rule sentence
rejected as a clause target (109), and "an unverified or currently
unaffordable item cannot enter the cart" (100).

**Decision (user, 13:35 UTC):** repair X0 (hot3) and S0 (hot1) first against
the recorded real responses offline, M1 (hot2) in parallel at lower priority,
re-check them with a paid run, and submit only engines that complete real
goals with zero wrong orders.

## Run 3: X0 v23 (`da7b2308`, commit `a3321749`), 30 public goals (14:06-14:14 UTC)

Staged from `implementations/mixed_adaptive/agent.py` at `a3321749` (a
committed source equals its built artifact). Output: [`run3-x0/`](run3-x0/).
**3 of 30 correct** (was 1 of 10), 27 reach world actions, 0 wrong orders,
$1.143 for 752 calls (projected $1.14 per 30-episode run, under the $2 cap).
22 episodes end in `no_progress_stop`: the actor keeps proposing reads the
guard refuses as repeats (1221 refusals) and the code finish is blocked by
"an unverified or currently unaffordable item cannot enter the cart" (292).

## Run 4: M1 v24 (`47aca185`, commit `d1270695`), 30 public goals (14:14-14:15 UTC)

Output: [`run4-m1/`](run4-m1/). **0 of 30 correct**, 10 reach world actions,
0 wrong orders, $0.167 for 155 calls. Stops: coverage 20, unresolved shopper
update 4, no verified basket 4, other 2. (A first start with a mistyped
build hash failed at staging before any call and was removed.)

Cumulative paid spend after run 4: about $2.49 of the $15 limit.

## Run 5: S0 v26 (`82edc25c`, commit `3dad05db`), 30 public goals (14:16-14:18 UTC)

Output: [`run5-s0/`](run5-s0/). **0 of 30 correct**, 11 reach world actions,
0 wrong orders, $0.117 for 261 calls. Stops: compile 19, observation evidence
9, resolve 2. Cumulative paid spend: about $2.61 of $15.

## Cancelled

At about 14:30 UTC the user cancelled the remaining paid evaluation of
December 8 and today's submission (qualifying needs at least 0.55; the best
measured result is 0.10). The later repairs (X0 v24, M1 v25, S0 v27) were
measured only offline on these recordings.
