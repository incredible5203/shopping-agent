# fork_2 `agent_v14.py`: build log

Kept by Kevin's session under the [agent_v14 plan](update-plan-agent-v14-2026-12-12.md).

**The approval** (translated): "I approve the v14 plan draft. Start the build."
- The build follows the approval directly.
- The three reviews come after the freeze.

**The starting point.** `agent.py` starts from v13's bytes (`e40decee…`).
- **v13 is submitted.** It is `train` v3 on emerald/hot2: eligible at 0.9334, and racing in race 52.

**Spend.**
- **D-F2-1** is at $13.3270 of $13.50, so $0.1730 is left.
- **The raise.** The plan's approval raises it by $0.50, to $14.00, for the smoke.
- **When.** The smoke runs after race 52 completes, about 01:30 UTC on December 13. There is no local paid run
  while a race runs.

| Run | When (UTC) | What | Bytes | Cost | Result |
|---|---|---|---|---|---|
| (pending) | after race 52 | The smoke on the bytes to freeze: the subject-shopper replica (30) and six four-goal baskets, as run66 and run67 | 790,153 | | |

## The build

`agent.py` is v13 plus F1, applied by [`make_f1.py`](analysis/v14-candidates/make_f1.py). That script refuses to run
on any source but v13 and needs its target exactly once.

```diff
         record = self.full.get(line) or self.rows.get(line) or {}
         text = ' '.join((str(v) for k, v in record.items() if isinstance(v, str)))
-        return not _near_holds(value, text)
+        if _near_holds(value, text):
+            return False
+        return not any((_near_holds(value, str(v)) for v in (_fact_block(record) or {}).values()))
```

- **The result.** 790,153 bytes, SHA-256 `b20147dc48a6cab276de201d58d1d5517a5aaf4833c4ea1ded07a233bda79994`.
- **The same bytes as prototype B** (`cmp`). The plan's evidence was measured on these bytes.
- **The build commit.** `12584a090`.

## The offline gates

**The build gate** (`build_fork.py --line fork_2 --all-public`, `dist/gate-v14.json`) passes:
- no security fault, identity finding or team identity;
- 790,153 bytes, with `agent_main`;
- structural Jaccard 0.810 against `sasu_v8` (v13: 0.811).

**Team originality** (`team_check.py`) passes: at most 0.0124, no identical function, no shared prompt paragraph.

**The originality check** (`source_similarity.py`) against `sasu_v8`, v13 and v14 side by side:
- 166 functions changed in logic or added, all reachable, for both. `silent_on` was already a fork function.
- None is added or changed that never runs.
- 2 unreachable functions, the same 2 that are unreachable in the source.
- Structural Jaccard is 0.8103 (v13: 0.8105). Identical functions are 953 of 1,118 for both.

**Every offline check against v13, line by line.**
- **The suite.** [`full_suite.sh`](analysis/v14-candidates/full_suite.sh) runs 46 checks, on both builds at once:
  - the 40 of `run_checks.sh`;
  - `brief_conflicts`, `cost_replay`, `lead_allocation` and `race_shopper` (40 seeds each);
  - `settle_replay` and `decline_other_aisle`.
- **The table.** [out/build/suite_v13_v14.txt](analysis/v14-candidates/out/build/suite_v13_v14.txt).
- **45 give identical output.** The other is `d123_replay`, and only its D3 rows change, as with prototype B:

| `d123_replay`, D3 | v13 | v14 |
|---|---|---|
| Searches on ordered lines labelled correct | 19 | **6** |
| Searches on ordered lines labelled wrong (needs not found, request not met) | 4 + 6 | 4 + 6 |
| Searches on unjudged lines | 1 | 0 |
| D1 and D2 rows; correct orders turned into something else | unchanged; 0 | unchanged; 0 |

- **Unchanged results that look like failures.** These are the same on v13 and v14:
  - `review_v9_cases`, `step_wordings` and `twin_pair` stop with an `AttributeError`. They are fixtures of functions
    removed before v13.
  - `lead_allocation` prints "FAILED" because its old comparison arms call removed functions. The agent's own arm is
    at 23/32 (practice and qualifying), as in v12.
  - The pass counts below the maximum (`evidence` 9/13, `late_buy` 2/4 and others) are v13's. They come from the
    veto cases E2 removed.
- **Not run.** Three checks are left out:
  - `subject_shopper` and `held_back_reveals` read no agent;
  - `hidden_needs` and `value_match` need plan-call files never recorded for fork_2. They were not in v13's suite.

**The cross-replay of v13's smoke recordings** ([`cross_replay_v14.py`](analysis/v14-candidates/cross_replay_v14.py),
adapted from Codex's `trace_cross.py`; [out/build/cross_replay.out](analysis/v14-candidates/out/build/cross_replay.out)).
- **Native replay.** v13 reproduces every recorded episode exactly: 30 replica tasks and 6 baskets.

| Recording | Episodes | Equal under v14 | Diverging |
|---|---|---|---|
| run66 (replica) | 30 | 28 | 2 |
| run67 (baskets) | 6 | **6** | 0 |

- **Where both run66 divergences start.** Both start at v13's `silent_hold` search (`value_search`, then
  `silent_search` with no move). v14 does not make that search, because the record states the value in its facts.
  Both episodes were correct under v13:
  - task 19, `t-9bcd8e8a37`: "fabric: polyester" on `p-e28019b54cf9`;
  - task 29, `t-fa3dff6e42`: "fastening: slip-on" on `p-ee497ff6a7cc`.
- **The plan's condition holds.** Every divergence starts at a `silent_hold` decision.
- **What the replay cannot show.** It stops before the first changed model request, so v14's continuation of these
  two episodes is for the smoke.

**The race replay** (`field_silent.py` on races 49-51, the build bytes;
[out/build/](analysis/v14-candidates/out/build/)).
- **Prototype B reproduced.** Each race's output is identical to prototype B's, apart from the version name.

| | v13 | v14 |
|---|---|---|
| 20 steps left: passing orders moved off accepted listings (races 49 / 50 / 51) | 0 / 16 / 1 | **0 / 0 / 0** |
| 20 steps left: failing orders moved onto accepted listings | 1 / 1 / 0 | 1 / 1 / 0 |
| Steps the runs had: fires on passing orders | 0 / 0 / 0 | 0 / 0 / 0 |

## Still to come

1. **The race-52 check** (plan, gate 3), after race 52 is harvested. It runs `field_silent.py` on race 52, v13
   against v14.
2. **The paid smoke** on these bytes, after race 52 completes.
3. **The freeze** as `agent_v14.py` (`build_fork.py --freeze`), then the three reviews.
