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

**Next.** The working source is v6 (`945db6e89`: v5 plus the package-5 review's guard). The rebuild under the
distinctness design (v7) is running; its release artifact becomes v1 when it passes its gates.

## History (builds without a version file)

- v1-v4: R19 builds, recorded in the [R19 remediation record](../../notes/six-candidate-r19-remediation.md) and
  `notes/six-candidate-r19-remediation/x2/`. v1, v2 and v4 were paid-evaluated
  (`notes/submissions/r19-paid-eval-2026-12-08/` run4, run6, run9, run10).
