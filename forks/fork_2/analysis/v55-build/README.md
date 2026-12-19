# fork_2 v55 installation and verification

December 19, 2026 in Berlin · [Decision](../../update-plan-agent-v55-Codex-2026-12-19.md) · [Verification](audit-Codex.json) · [Implementation](../../build-log-agent-v55-Codex.md)

The [installation audit](audit-Codex.py) pins 36 decision inputs, including the previous version and record. It compares all 1,279 existing function definitions with only the three permitted method bodies removed. The [builder wrapper](builder-Codex.py) schedules independent feature computations by content and verifies each input hash. It calls the existing builder for development and again after the implementation commit. The [team comparison](team-Codex.py) caches only identical inputs. The [version writer](freeze-Codex.py) checks the refreshed builder report against committed sources and uses the existing version mechanism.

## Fresh workshop evidence

[An independent workshop](independent-Codex.py) uses a file, five wedges, an opaque MX-18 gauge, a pad kit and combinations of these. Each of five worlds has ten requests, three initial view conditions and two fee settings. The model proposals are scripted. The order oracle is independent of the action selection. It checks every write, exact goods and quantities, receipt total, purchases, refusal and step limits. A write of the existing quantity counts. A later refusal cannot repair it.

| [Observed histories](independent-Codex.json) | Correct v54 → v55 | Valid orders kept | Prohibited charges | Forbidden writes | Missed orders |
|---|---:|---:|---:|---:|---:|
| Empty /100 | 40 → 80 | 40 | 60 → 20 | 40 → 20 | 0 → 0 |
| Full view /100 | 50 → 90 | 50 | 50 → 10 | 0 → 0 | 0 → 0 |
| Partial view /100 | 28 → 56 | 16 | 20 → 4 | 40 → 20 | 30 → 30 |
| All /300 | 118 → 226 | 106 | 130 → 34 | 80 → 40 | 30 → 30 |

Each single-line shape improved from 22 to 42 of 60. Each compound shape improved from 26 to 50. No lost success, new error, extra store call or additional model call appeared per history. Store calls decreased from 2,240 to 2,088 and scripted model requests from 3,440 to 3,192. Remaining errors overlap. The unsupported combination of keeping a cart as it is and arranging one's own payment still produces 24 charges. Edit-only instructions on empty carts account for ten more. Partial reads still leave 30 misses.

## Reproduction

From `private/oro` at the implementation checkout, use the existing local archives in `../../local-runs` or `ARCHIVES`. The [regression runner](regression-Codex.sh) verifies the approved manifest and runs the prior controls on a fresh copy of the installed distribution. It compares all fifteen decision reports other than the two renewed builder and gate reports. The separate [gates](gates-Codex.json) and [team comparison](team-Codex.txt) are also required. The actual peer set can change on subsequent checkouts. All store and model results here are offline.

```sh
F=forks/fork_2
A=$F/analysis
C=$A/v55-build
N=$(mktemp -d)
bash "$C/regression-Codex.sh" "$N/verify"
python3 -IB "$C/independent-Codex.py" "$F/agent_v54.py" "$F/dist/agent.py" > "$N/independent.json"
cmp "$N/independent.json" "$C/independent-Codex.json"
python3 -IB "$C/team-Codex.py" "$F/dist/agent.py" "$N/public" > "$N/verify/team.txt"
python3 -IB "$A/v54-plan/gates-Codex.py" "$N/verify/arms/ustnr.py" "$N/gates-work" "${ARCHIVES:-../../local-runs}/fork2-v24-2026-12-17/paid" > "$N/gates.json"
cmp "$N/gates.json" "$C/gates-Codex.json"
python3 -IB "$C/audit-Codex.py"
```

After freeze, use `--frozen` to check the immutable version, gate metadata and build commit. The release check must stop on the existing unsafe transactions. No part of this verification submits an agent.
