# Race readout for fork_3 v4: definitions and readings, registered before the upload

**Registered.** December 15, 2026, by Anthony's builder session, before `forks/fork_3/agent_v4.py` is uploaded and
before any race result of it exists. It applies to the first race v4 runs in: race 55 if it qualifies before race
55's qualifying closes (19:00 UTC), otherwise the next.

**The user's instruction** (translated): "Freeze as agent_v4.py and proceed with the race 55 submission preparation."

**The candidate.** [`agent_v4.py`](../../agent_v4.py): 898,325 bytes, SHA-256 `cc58443e…`, frozen from
the build of `6e4c3b738` ([build log](../../build-log-agent-v4.md)). It is v3 with A1, A2 and B of
[the v4 plan](../../update-plan-agent-v4-2026-12-15.md); v3 is XING v2 with the money guard (F1, L2-L4), F0 and F3.

**What is predicted, and what is not.**
- **No level is predicted.** On the replica v4 is level with v3 (108 against 107 of 153 at one seed), and v0 was level
  with XING v2 in race 54 (31 against 30 runs).
- **What the changes can do in a race.** A1 and A2 stop orders the shopper refused or the store did not take (rare in
  races 51-53: 1 of 3,746 cart writes refused). B lets the wrap-up and the strict rescue fill an item whose must is an
  exclusion; it acts only when the loop ends with that item missing.
- **What race bodies cannot show.** Requests are not public (`query` is null), so a task's exclusion cannot be read
  from a body: B is read only through its effect on declines that hold lines.

## The controls inside the race

- **XING v2** (`06b1adc2-…`, the incumbent of race 55): the source, unchanged. Every paired measure is v4 against it.
- **fork_2 v18** (`train` v5) and `sasu_v8`: reported beside it.
- If XING v2 is not in v4's race, `sasu_v8` and the harvested median of each world stand in, and the paired readings
  (R3, R5, R8) are marked weaker.

## Measures, baselines and readings

| Measure | How it is computed | Baseline | Reading |
|---|---|---|---|
| R1. Carried into the next race | the version is among the next race's qualifiers | race 54: every new version at the anchor less one run or better was carried, none below | carried: a window has started |
| R2. Raw passes against the anchor | the public status record | v0 in race 54: −5 runs | at the anchor less one run or above: carried by race 54's rule. Below: not carried |
| **R3. Passes against XING v2, total** | passes of 180, the same race | v0 against XING v2 in race 54: +1 | **−6 or lower:** A1, A2 or B costs in a race what the replica did not show; the declines and orders of the losing runs are traced before any further version. **−5 to +5:** not decided by one race. **+6 or higher:** reported; one race does not credit the changes |
| **R4. Runs the validator stopped** (`end_reason` `budget_exhausted`) | race bodies | v0: 0 in race 54; XING v2: 25 in race 53 | **0. One or more falsifies the guard's bound**; no further fork_3 submission until it is traced |
| R5. Worst world against XING v2 | per world, passes of 60 | — | −5 or lower in any world: trace that world before the next version |
| R6. By message budget (two, three) | worlds grouped by budget | XING v2 against `sasu_v8`, races 51-53: +22 / −4 runs | reported; v4 changes nothing of the interview |
| R7. By number of items (1, 2, 3, 4 or more) | per task, from the orders and the cart answers | XING v2, races 51-53: 95/176, 29/92, 28/164, 10/108 | reported |
| **R8. Declines that hold lines** (the effect B and A can have) | a run that ends without an order while its last cart answer lists one or more lines; as a share of runs on tasks of two items or more | — | reported, v4 against XING v2. Fewer for v4 is what B allows; more would point at A2 stopping code orders, and its runs are traced |
| R9. Orders after a refused cart write | a cart write whose answer carries an error, then an order with no later accepted write | v4's judges: 0 | **0.** Any is A2's defect in a race shape the fixtures missed |
| R10. Held-back properties heard | Wesley's reading (`hearing_decides.py`, `held_exploration.py` of `notes/review-fork3-v3-wesley-2026-12-15/`) | XING v2: 33-50% of runs heard every one, races 51-53 | reported; no change expected (C stayed out by JC) |

**The noise.** The noise of one 180-run total is 2 to 4 runs; a difference between two agents in one race has a
standard deviation of about 3 to 5. One race decides little, and the readings above say what each outcome leads to,
not what v4 is worth.

## What each outcome leads to

- **R4 or R9 at 1 or more:** stop. Trace the run, and submit no further fork_3 version until it is corrected.
- **R3 at −6 or lower:** the losing runs are read first; the next version starts from that reading, with v3's ending
  as the fallback.
- **Not carried (R1) with R3 within ±5:** the line is at XING v2's level, which cleared the carry line in three of its
  four races; the next version's work stays the interview's reach (the plan's R1), on a design that holds on pacing
  shoppers.

## How to run it

After the race's bodies are public (about two and a half hours after the race completes): harvest v4, XING v2, fork_2
v18 and `sasu_v8` with the public routes, as for race 53; then the scripts named above. The readings are written into
fork_3's README and the submission ledger.

## Addendum (December 15, about 10:45 UTC, before any upload of v4): two readings from Wesley's review (W6)

Registered before v4 is uploaded (race 55's qualifying closes at 19:00 UTC; at 10:32 UTC no fork_3 version was among
its qualifiers).

| Measure | How it is computed | Baseline | Reading |
|---|---|---|---|
| **R11. Tasks of four items or more** | v4 against XING v2 on those tasks: declines, runs stopped by the validator, the median of steps left at a decline, and the cost of the failed declines at the other harvested versions' pass rate on the same tasks | race 54, v0: 63 declines of 92 runs, 47 steps left at the median, about 3 passes (Wesley's race-54 readout) | reported; it is the measure R4 would move |
| **R9, read again.** Orders after a refused cart write | a refusal is a cart write whose line no later cart answer holds, with carts rebuilt from the calls' arguments and the answers used only to accept or refuse (the method of the fork_2 v21 notice, section 3) | v4's judges: 0 | as registered: **0**; any is traced. The answer's words are not used to find refusals |
