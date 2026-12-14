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

## The paid steps (not yet run)

**When.** They wait for the user's word that the API key has been replaced (the instruction above). They must also
finish before race 54 starts after 19:00 UTC, if the key draws on the account that ridge/hot1's management key uses.

**The ledger.** D-F2-1 is at $15.4010 of $15.75. The user's permission covers raising it for these steps, to about
$27.

**What will run:**
1. **The smoke on the bytes to freeze**, as for v17: run78 (the subject-shopper replica, 30 tasks, cap $0.60) and
   run79 (six four-goal baskets, cap $0.22). About $0.5.
2. **The briefing's exit judge** (its section 7), with [`run_cell_v18.sh`](analysis/v18-build/run_cell_v18.sh). This
   is Wesley's `run_cell.sh` with the key file passed by path.
   - **The runs.** The six cells (A, B, C, D, K2, K3) at four seeds, about $8. K4 and K5 at seeds 0-7 for D, about
     $2.
   - **The comparison.** Against Wesley's runs of v17, the controls and the reference (`e10/`, `e15/`), which are
     not run again.
   - **It passes when:**
     - no cell is below v17 or the control at z ≤ −2;
     - the one-item cells are not below the source at its own limits;
     - there is no soft crash;
     - no episode is above $0.0489;
     - no heavy call is paid with more than $0.0377 spent after it.
   - **And when it agrees with the reference:** within 18 one-item passes of its 361, and near its 163 basket goals.
