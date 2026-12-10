# X2: the joint basket frontier (child of the X family)

X2 is the X family's child agent, created in R19 under "X-family focus and child agents" (AGENTS.md). Its parent is
the X family (X0 and X1). It carries the M strengths that would conflict with X0 and X1: multi-item joint basket
optimisation with its own work bound, ordered fallback tiers, and seller and voucher joint constraints. Under D25
(December 9, 2026) it is rebuilt with the distinctness design of
[r20-x2-rebuild-plan.md](../../notes/r20-x2-rebuild-plan.md) section 6: it shares only the scoring policy with X0
and no code.

**Working source and build.** These stay where the gates and tests read them:
- working source: `implementations/mixed_adaptive/x2.py`;
- release step: `release_x.py X2` writes `release/x2/agent.py` and `release/x2/release.json`, which stay as its
  working output. A completed version's release artifact is copied here as the next `agent_vN.py`.
- identity: registry-owned (`notes/six-candidate-r19-remediation/identities.json`); the release artifact carries
  none.

**Former paths.** None: this directory was created on December 9, 2026. Submissions stage `xfamily/X2/agent_vN.py`
by hash.

## Versions

| Version | Completed | Build commit | Identity | Bytes | SHA-256 | Gates | Paid evaluations | Submissions | Status |
|---|---|---|---|---:|---|---|---|---|---|
| v0 | 2026-12-09 | `d92fb60b9` (source `x2.py` `5f7fcf70…` at `4c8adc33e`) | `mixed_adaptive.joint_frontier.v5` | 238,850 | `c2301f05dda78f1096c704a608cea252dd7f41044ef24bcd163c99dba97b6159` | `release/x2/release.json` at `d92fb60b9`: all gates pass (identity list 2026-12-09.1) | none of v5 (v4: run9 16/30 with one wrong order; run10 mixed 4/10) | none | not submitted; stopped by D15, superseded when X2 resumed under D25 |
| v1 | 2026-12-10 | `1adca8ea1` (release `35a1f18ec`) | `mixed_adaptive.joint_frontier.v12` | 340,713 | `f28fbf1b5a0d9583a2878fa52254a68fc9365b385efc710888210d3eb9bdc997` | `release/x2/release.json` at `35a1f18ec`: all 12 gates pass; v11 verification review fixes (D35); shared corpus 364/736 | none (its sealed run was held after X0's protocol failure, section 69) | none | superseded by v2 before any run |
| v2 | 2026-12-10 | `ab74d22c5` (release `6f01f6156`) | `mixed_adaptive.joint_frontier.v13` | 343,755 | `383d47f7df5f49f9df2c9a8f256e662eb9f7b3b24bf531708de137cd2ad2aed0` | `release/x2/release.json` at `6f01f6156`: all 12 gates pass; real output shapes read (package 13); shared corpus 364/736 | D37 real-output check (replica, 10 tasks): 10/10 finished, 3 correct, $0.015; sealed run `x2-v2-sealed` (2026-12-10 13:06 UTC): **0.067** (2 correct, 25 did not finish, 3 request not met; 1 violating order, 2 wrong declines; key total $0.035); see the R19 record, section 72 | none | failed its sealed run; not submitted |

**Status: stopped by D39 (December 10, 2026).**

- v14 is not built, and D38's sealed run is withdrawn.
- v2's sealed run (0.067) is the last measurement.
- The version files and records stay as history.

## History (builds without a version file)

- v1-v4: R19 builds, recorded in the [R19 remediation record](../../notes/six-candidate-r19-remediation.md) and
  `notes/six-candidate-r19-remediation/x2/`. v1, v2 and v4 were paid-evaluated
  (`notes/submissions/r19-paid-eval-2026-12-08/` run4, run6, run9, run10).
- **D25 rebuild builds without a version file (December 9-10, 2026):** v6 (`945db6e89`), v7 (`13206c39d`), v8
  (`6eb29a746`), v9 (`c48329754`), v10 (`96e497fdf`), v11 (`bb64f89ad`). Records:
  `notes/six-candidate-r19-remediation/x2/x2-package7.md` to `x2-package12.md` and their reviews.
