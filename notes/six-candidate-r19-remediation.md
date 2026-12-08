# R19 remediation record (implementer: Wesley)

Implementation and evidence record for the
[R19 update plan](six-candidate-r19-update-plan.md) (X family, consolidated
and confirmed by the user on December 8, 2026). Wesley implements and builds;
Kevin, Wesley and Anthony review the frozen builds in their own sessions.
Times are UTC.

## 1. Start (December 8, 2026, 18:02 UTC)

- **HEAD:** `676646f6` ("Consolidate the R19 plan for the X family").
- **Concurrent work:** the fork track (`forks/venus/`, Wesley's fork session)
  commits in the same checkout; it touches no X-family file. No other process
  writes `implementations/mixed_adaptive/`.
- **Starting heads** (plan section 1):

| Agent | Hotkey | Identity | Source commit | SHA-256 |
|---|---|---|---|---|
| X0 | `hot3` | `mixed_adaptive.orchestrator.v24` | `f2eeb389` | `e1b45f36…` |
| X1 | `hot4` | `mixed_adaptive.transaction_workflow.v21` | `ebf712d2` | `332f09d9…` |
| X2 | `hot5` | new, version 1 | — | — |

- **Planned identities:** X0 v25, X1 v22, X2 v1 (plan section 7).
- **Paid budget:** a $30 hard limit for the cycle, enforced by the R19 runner's
  cycle ledger (`submissions/r19-paid-eval-2026-12-08/cycle-ledger.json`).

## 2. Before any source edit (plan section 5, step 1)

| Item | Owner | Status |
|---|---|---|
| Baseline paid run, X0 v24 and X1 v21, 30 goals each (step 2; started early because it needs no source edit) | lead | done 18:14: X0 v24 5/30, X1 v21 0/30, 0 wrong orders, $2.79 ([run1-baseline](submissions/r19-paid-eval-2026-12-08/run1-baseline/)) |
| Conflict forecast and adjudication (section 6.1) | independent adjudicator | done ([conflict-forecast.md](six-candidate-r19-remediation/conflict-forecast.md)): drafts R19-T01-T10 (T09/T10 conditional) and R19-F01-F05; one item (C-1) decided by the user as D7 |
| Fixture feasibility check (section 6.2) | real-output gate pass | done ([fixture-feasibility.md](six-candidate-r19-remediation/fixture-feasibility.md)): 389 positive X nodes checked; 23 nodes in 14 entries fail (served model, scripted-repair-only passing paths); sent to the adjudicator |
| Offline real-output gate, frozen (section 2) | real-output gate pass | built (`tests/r19_real_replay.py`, `tests/test_six_candidate_r19_real_output_gate.py`, 129 nodes, about 14 s): no scripted repair, no honest stand-in, `no_recording` counted apart; baseline X0 13/73 correct (67 act), X1 0/43 (5 act), 0 wrong orders and declines |
| Mixed-world robustness set, frozen (section 2) | mixed-world pass | built: seed 20261208, 10 goals over r16_live 4, r17_live 3, search_mode 3 ([mixed-worlds.md](six-candidate-r19-remediation/mixed-worlds.md)); offline honest baseline X0 10/10, X1 10/10, 0 wrong; paid `mixed_paid.py` dry-run checked |
| Pre-check command for the X set (section 6.3) | lead | written ([precheck.py](six-candidate-r19-remediation/precheck.py)); structure baseline frozen (X0-X1 0.0278, X0-fork 0.0118, X1-fork 0.0074, 0 identical functions) |
| X2 design document, reviewed (section 4.3) | X2 design pass | reviewed ([review](six-candidate-r19-remediation/x2-design-review.md): approve with eleven required changes, all settled in the revised design `aae8647c`); the `hot5` agent name stays with the user at registration |

### Pre-check trial on the starting heads

`precheck.py` (before the shared-long-text check was added) ran 18:31-18:52
UTC on X0 v24 and X1 v21: clean. 28075 nodes executed with 0 failures,
including the new real-output gate (129), the mixed-world set (33), the R18
real-output replay (2756) and the R18 MIXED acceptance (469); no matrix
completion lost (X0 88, X1 88 of 96); no new identical normalised function.
The structure baseline was then rewritten with the shared long-text sets
(X0-X1 already share 45 long string constants, all regular-expression
grammars from before R19; they are the baseline, and any new one fails).

### Decision (user, December 8, 2026)

- **D7, P3 as a priority, not a ban** (conflict forecast C-1): recorded in the
  [plan](six-candidate-r19-update-plan.md#8-decisions-recorded).
