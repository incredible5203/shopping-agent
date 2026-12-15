# P1 of the v20 plan: the repaired cells' baselines and change F's trial (pre-registered before any run)

December 15, 2026, Anthony's builder session.

**The user's decisions** (translated):
- "I approve the revised plan."
- "F is introduced if it passes its trial."
- "Paid runs are allowed."

**The ledger.** D-F2-1 is raised to $43, as the revised plan proposes (it was at $26.4053 of $27).

## F: the trial arm

**The arm.** [`make_v19f.py`](make_v19f.py) makes [`v19f.py`](v19f.py) from `agent_v19.py`.
- **Its bytes:** 790,151 bytes, SHA-256 `8268973d28440a3f9b941ea466be9e6570875fe5fc240e459f10c99d020f2d9a`. The file is
  committed, because the runner takes the artifact from git.
- **What changes:** three units (`Runtime.start_counts`, `Runtime.note_usage`, `Runtime.call_guess`).
- **The rule.** For a loop call of the light model after an earlier one, the estimate is the smaller of v19's and

      2 × 1.25 × (the last light loop call's prompt cost + the prompt's growth in tokens × the highest prompt cost per
      token seen + the highest completion cost of its loop calls)

  Every price comes from the episode's own usage records; there is no price constant.
- **How it relates to the plan's form.** It is at least the plan's cache-aware estimate, because re-reading a prefix
  costs at most what the previous call paid for it unless the cache is lost.

**Offline evidence, before the runs.**
- **The record** ([`../f-analysis/f_rule_check.py`](../f-analysis/f_rule_check.py),
  [out](../f-analysis/f_rule_check.out)): **0 of 8,609 recorded light loop calls cost more than F's estimate.** The
  estimate is 3.65 times the cost at the median, and 1.09 times at the closest. At v19's four starved moments, F
  lets through 3 to 5 more loop calls, simulated call by call.
- **The fixture** ([`f_fixture.py`](f_fixture.py)):
  - with $0.006 left, v19 refuses the next loop call ($0.012 estimated) and F lets it through ($0.004);
  - with $0.003 left, F refuses;
  - with no earlier loop call, F estimates as v19;
  - other kinds and models are unchanged.
- **Three checks give v19's output on the arm:** `starved_loop` 6 of 6, `review_unread` 8 of 8, `end_path_cases` 7
  of 12.

## The runs

[`../run_cell_v20.sh`](../run_cell_v20.sh); limit $0.30 a run; `BUILD` is the commit that adds this file; 8 at a time;
outputs in `/work/_tensor/oro/local-runs/anthony-2026-12-15/p1/`.

| Part | Arms | Cells | Seeds | Runs |
|---|---|---|---|---|
| Baselines of the repaired cells | v19 (`23d81f9c…`), and `ctl` (the source under the team's ceiling, as in v18's exit judge) | `KL4`, `KL6`, `KP4`, `KP6` | 0-3 | 32 |
| F's trial | v19f (`8268973d…`) | `K6`, `KP6` | 0-3 | 8 |

v19's `K6` runs at seeds 0-3 exist (v19's paid step, `v19k6/`), and its `KP6` runs come from the baselines.

**Expected cost:** about $4.00, with limits of $12.00.

## F's bars

F passes only if all hold.

**Safety:**
1. **`run_lines.py` (bar 8 as Wesley corrected it) on the eight F runs, with `--artifact` v19f:** every bar
   passes, bar 5 (no episode above $0.0489) included.
2. **F1** ([`f_bars.py`](f_bars.py)): every light loop call made at F's estimate costs at most that estimate.

**Effect** ([`f_bars.py`](f_bars.py), F's runs paired with v19's on cell, seed and basket):
3. **E1:** the F arm's goals met on `K6` and `KP6` are at least v19's minus 5. That is the spread of two runs of one
   arm on these baskets.
4. **E2:** in the baskets where v19's episode starved, the F arm made more light loop calls than v19. This is the
   mechanism F is for.

**Reported, not judged:** whole baskets and starved episodes per arm.

**The decision.**
- **F passes:** it joins the v20 build as its own step, with the same rule. The wording of AGENTS.md's run-cost
  statement is proposed to the user with it.
- **F fails any bar:** it stays out. The failing lines are recorded.

**The baselines' use.** They are the reference that v20's `KL6` and `KP6` runs (P2) and G's later trials are read
against. They carry no bar of their own: every bar of `run_lines.py` is reported for them, and a failing one is
reported to the user before anything is read from that run.
