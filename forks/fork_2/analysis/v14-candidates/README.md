# v14 candidates: offline preparation (2026-12-12)

This is the preparation the plan owner asked for ("start preparing the v14 candidates", translated). It covers
the candidates listed in `notes/review-fork2-v13-2026-12-12/assessment-kevin.md` section 5.
- **Cost.** All of it is offline and free, and ran while race 52 was open. No paid run.
- **Agents.** The working source (`agent.py` = `agent_v13.py`, SHA-256 `e40decee…`) is untouched. The
  prototypes are scratch copies; the one proposed (B) is recorded here as a diff.
- **Principle.** The plan principle holds. A change must fix a world-independent defect seen in two or more worlds,
  and no race's wording or rates are fitted.

The `silent_on` fix (3b) is F1 of the [v14 plan draft](../../update-plan-agent-v14-2026-12-12.md).

| # | Candidate | Result | Proposal for the v14 plan |
|---|---|---|---|
| 1 | Keep a negative cart review in force while the cart is unchanged | Overriding the review was right far more often than wrong | **Not pursued** |
| 3a | `pick_swap` (D1) | 6 rescues, 0 harms in the recorded runs | **Keep as is** |
| 3b | `silent_hold` (D3) | One defect: it treats a line as silent when the record states the value under another key name. The fix removes every possible loss and keeps every rescue | **Fix `silent_on`** (prototype B, diff below) |
| 2 | Capture-path re-ask | Design only | Judge on M1 after race 52 validates it |
| 4 | Unfilled-item detail read (basket 6) | Design only | A read-policy experiment (below) |
| 5 | `ruled_out`'s remaining recovery uses | Not started | Unchanged in the queue |

## 1. A negative cart review kept in force (Codex, Kevin-Claude)

**The path.**
- `check_cart` reviews each cart key once.
- On a negative verdict the model is told the problems and may "show the review is wrong by re-reading the records".
- A repeated checkout of the same cart gets `''` from `check_cart` and goes on.
- The candidate would hold that second checkout.

**The measure** (`recorded_checkout_paths.py`, `out/recorded_checkout_paths.out`).
- **Scope.** All 72 recorded runs of `forks/fork_2/eval`.
- **What is counted.** Episodes that ordered exactly the cart a negative check had judged. These are the episodes
  the candidate would hold.

| | Correct | Wrong |
|---|---|---|
| Episodes | **36** | 13 |
| of which fork_2 builds | 32 | 9 |
| of which the v8 control | 4 | 4 |
| Distinct tasks (12), by majority | **9** | 2 (1 tie) |

- **Problem types.** The 36 correct orders came after negative reviews of every type:
  - "cheaper listing": 11 correct, 2 wrong;
  - "requirement not stated": 16 correct, 10 wrong;
  - other: 9 correct, 1 wrong.
- **Example.** On `t-a9bf915ffc`, the review called the correct Pro Club listing (3199) "not the cheapest fit". The
  two cheaper listings it named state no sleeve length, and one of them is labelled request-not-met in 36 real
  episodes.

**Reading.**
- **The defect is real.** The cache path is real: a stored negative verdict is not enforced.
- **Enforcing it would cost more than it saves.** It would hold at least 36 correct orders to rescue at most 13.
  Even those 13 count only where a held run would then find the right listing.
- **The cause.** The review's negative verdicts are often wrong. This is the same over-strictness that E2 found in
  the `ruled_out` veto.
- **Not pursued.**

## 3. `pick_swap` (D1) and `silent_hold` (D3) (Wesley)

### Why the race replay judges only D3

The E2 field replay (races 49-51) cannot judge `pick_swap`.
- **The pick rule is unknown.** The race records carry no request text: the public feedback's `query` is null. A
  task's cheapest-pick rule is `pick_swap`'s precondition.
- **The request's requirements are unknown too.** `pick_swap`'s "proven" pool needs them, so a replay would swap
  on an incomplete proof.

~~`silent_hold` acts only on heard requirements, so the race replay can judge it.~~

> **Correction (December 13, after the v14 reviews; approved by the user).** `silent_hold` iterates over
> `needs_now()`: the request's requirements (`musts`) and the heard ones (`told`). In the paid smokes run64-71, 13 of
> 14 `silent_search` events were on request requirements. The race replay installs only heard requirements, so it
> judges the dialogue half of `silent_hold`. The request half rests on the replica's labels: `d123_replay`,
> `swap_counterfactual.py` and the cross-replay.

### The recorded runs: the replica's empirical labels (`swap_counterfactual.py`, `out/swap_counterfactual.out`)

**Scope and method.**
- **Scope.** Every `pick_swap` / `silent_search` event with `moved` true, in the replica and basket runs.
- **The two labels.** Each swap gets the label of the order placed, and the label of the same order with the
  replaced line put back.
- **Basket runs.** They combine replica tasks, so their parts are judged by the part's own task labels.

| | Rescue | Same | Harm | Unjudged | Swap not in the final order |
|---|---|---|---|---|---|
| `pick_swap` | **6** | 1 | **0** | 5 | 22 (18 parts ended correct, 4 `not_the_best_option`) |
| `silent_hold` | **2** | 0 | **0** | 0 | 1 (ended correct) |

- **The 5 unjudged.** All are `t-a9bf915ffc`: a 4800 jogger swapped for the 3199 Pro Club. The replica accepts 3199
  as the cheapest fit, so under the cheapest rule the jogger is wrong. These are likely rescues, but the replica's
  rule for this task is not validated.
- **The 3 wrong parts traced.** These are `t-32cbbe307e`, in runs 43, 45 and 58. In each, `pick_swap` moved the line
  to the correct listing and the model later put the wrong one back. The swap was right; the model reverted it.
- **An upper bound.** "All else equal" overstates the rescues. Without the swap, a later `check_cart` might have
  caught the same line.

**D1: keep as is.** It has no recorded harm.

### The race replay of `silent_hold` (`field_silent.py`, `out/field_silent*.out`)

**Method.**
- **Scope.** Every placed order of every harvested agent in races 49-51, with each run's own heard requirements,
  as in `e2-judge/replay/field_own.py`.
- **Two replays.** One with the steps left that the run had, one with 20 steps left.
- **Undercount.** The replay store returns empty search pages, so the moves found are a lower bound.

| v13 | Race 49 | Race 50 | Race 51 |
|---|---|---|---|
| Steps the run had: fires on passed runs | 0 | 0 | 0 |
| Steps the run had: fires on failed runs | 0 | 0 | 6 (5 holds, 1 move to non-accepted) |
| 20 steps left: **passed run moved off accepted listings (possible loss)** | 0 | **16** | **1** |
| 20 steps left: failed run moved onto accepted listings (possible gain) | 1 | 1 | 0 |

**The defect behind every possible loss.** The record states the required value under a key whose name differs
from the shopper's property.
- **Race 50.** `t-bea985d140`, 16 runs. "light effects: flashing" against `light_features=flashing`.
- **Race 51.** `t-b6ef554be8`. "water resistance: no waterproof" against `Water resistant: no waterproof`.
- **Why `silent_on` misses it.**
  - It looks for a key with the same name (`prop_pairs`) or a bound key (`bound_key` needs the property's core
    words in the key name, and "effects" is not in "light features").
  - It then looks for the value in the record's **string fields only**. The facts block is a dict, so its values
    are never read.
- **Two worlds.** The defect is seen in two worlds (races 50 and 51), and nothing in it is specific to a race.

**The two possible gains.**
- **Race 49, `t-50e2e067d1`.** A genuine one: the line has no occasion, and the swap goes to a listing stating
  "occasion: work".
- **Race 50, `t-683a67f0b7`.** Partly a replay artefact: the line was never opened in that run. v13's checkout first
  reads the cart's details (`fill_facts`), which the replay does not do.

### The fix: `silent_on` also reads the facts block, value by value (`silent_on_facts.diff`)

```diff
         record = self.full.get(line) or self.rows.get(line) or {}
         text = ' '.join((str(v) for k, v in record.items() if isinstance(v, str)))
-        return not _near_holds(value, text)
+        if _near_holds(value, text):
+            return False
+        return not any((_near_holds(value, str(v)) for v in (_fact_block(record) or {}).values()))
```

- **Prototype B.** A scratch copy, SHA-256 `b20147dc…`, 790,153 bytes.
- **Scope.** `silent_on` is called only from `silent_hold`, so nothing else changes.
- **Direction.** The change is source-ward: the source has no `silent_hold` at all, and the fix makes it fire less.

**Why value by value.**
- **The first prototype (A, `8f44cedf…`).** It appended every fact value to the text and made one test.
- **What went wrong.** `_near_holds` reads a negated form anywhere in its text as a clash. On `t-fa3dff6e42` the
  title says "non-slip", so "slip-on" failed against the text even though `closure: slip-on` was in it.
- **The fix.** B tests each fact value on its own. That also prevents a match assembled from words of different
  facts.

| | v13 | Prototype A | **Prototype B** |
|---|---|---|---|
| Race replay, 20 steps left: possible losses (49 / 50 / 51) | 0 / 16 / 1 | 0 / 0 / 0 | **0 / 0 / 0** |
| Race replay, 20 steps left: possible gains | 1 / 1 / 0 | 1 / 1 / 0 | 1 / 1 / 0 |
| Race replay, failed runs: holds with nothing to swap (race 51) | 7 | 0 | 0 |
| `d123_replay`: searches on ordered lines labelled correct | 19 | 9 | **6** |
| `d123_replay`: searches on ordered lines labelled wrong | 10 | 10 | **10** |
| Offline checks with output identical to v13 (40 one- or two-argument checks, `run_checks.sh`) | | 39 of 40 | 39 of 40 |

- **The 40th check.** It is `d123_replay`, the rows above.
- **The other D1 and D2 rows** of `d123_replay` are the same in all three:
  - D1 swapped 4 lines, each from `not_the_best_option` to correct;
  - no correct order was turned into anything else.
- **Reproducibility.** `run_checks.sh` was re-run from the repository on prototype A and gave the same 40 outputs.

**The 6 searches left on correct lines** are request conditions, not listing facts:
- "arrival: before the 15th", 4 runs of `t-e622afe641`;
- "stock: on the shelf only" / "availability: on the shelf", 2 runs of `t-52bddabbe7`.

The hold costs steps there, and nothing else. It is a possible later refinement, not part of this fix.

**Gaps.**
- **Checks not run.** The checks that need run directories or plan-call files were not run on the prototypes:
  `brief_conflicts`, `cost_replay`, `held_back_reveals`, `hidden_needs`, `lead_allocation`, `race_shopper`,
  `subject_shopper`, `value_match`. None of them reaches `silent_hold`.
- **Errors in all.** Three checks stop with the same `AttributeError` on v13 and on both prototypes
  (`review_v9_cases`, `step_wordings`, `twin_pair`). These are old fixtures of functions removed before v13.

## 2. Design: the capture-path re-ask (judged on M1 after race 52)

**The path.**
- In `settle` (`agent_v13.py` line 7997), an unpaced reply to a short stacked question marks **every** listed
  property used (`list_settled`, `short: True`).
- The race shopper answers only the first listed subject. A held-back property listed second is therefore never
  heard and never asked again.
- The path is seen in:
  - the races, in the race-51 failure trace;
  - v8's real qualifying;
  - the replica: run66 `t-4c419a2ae3` and `t-6fd2a792df`.
- The source has the same code, so the change would be a new departure. It needs a measured gain.

**The change to test.**
- When the reply brought no requirement (`new` empty), mark only the first listed property used.
- The others stay eligible for a later one-property question on their own item, if a question remains.

**The judge.**
- **The pre-registered criteria.** M1 must first pass M1-1 to M1-5 on race 52 (`../m1/preregistration-race52.md`).
- **The measure.** On races 49-52, M1's predicted requirement yield of the re-asks the change would add, against
  the questions they displace. The fork's question budget is the same three messages.
- **If M1 fails.** M1 is refitted on races 49-52 and judged on race 53 first.

## 4. Design: the unfilled item's detail read (basket 6, Codex 3.3)

**What Codex's experiment found** (`notes/review-fork2-v13-2026-12-12/scripts/basket_read.py`).
- The run67 decline is recoverable. Eight steps were left, with 82 unread candidates for the fourth item.
- Reading the one listing that run65 bought let both builds order four correct goals.
- Reading the first or the cheapest unread candidate did not.

**The policy to test.** Rank the unfilled item's unread candidates by how much their missing detail could settle the
binding requirement, against three baselines: first, cheapest, and no read.
- **The score.** Complete orders, steps, and valid declines lost, on tasks not used to design the policy.
- **What it must not encode.** The ordinal or the reference order.
- **Status.** Not yet built.

## Files

- **`recorded_checkout_paths.py`**: candidate 1, and the first per-episode count for D1/D3.
- **`swap_counterfactual.py`**: D1/D3 on the replica's empirical labels.
- **`field_silent.py`**: D3 on the race replay. Run it in a replay work directory built by
  `e2-judge/replay/run_pipeline.sh`. `NAME=PATH` adds a prototype.
- **`run_checks.sh`**: the 40 one- or two-argument offline checks for one agent path.
- **`silent_on_facts.diff`**: prototype B's change.
- **`out/`**: every output quoted above.
  - `*_v13sf.*` and `d123_replay_silentfacts.out` are prototype A.
  - `*_v13sf2.*` and `d123_replay_silentfacts2.out` are prototype B.
