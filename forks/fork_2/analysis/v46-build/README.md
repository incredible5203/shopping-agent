# Verifying fork 2 v46

December 18, 2026 in Berlin · [Development decision](../../update-plan-agent-v46-Codex-2026-12-18.md) · [Approved source](../v46-plan/finalists-Codex.json) · [Implementation](../../build-log-agent-v46-Codex.md) · [Installed audit](audit-Codex.json)

Use Python 3.12 from `private/oro` with assertions enabled. [The independent store](independent-Codex.py) supplies new item IDs, fees and customer histories. It runs one jug or a three-item order including a coaster and goblet, at the exact fee-inclusive limit. Each case exercises the direct checkout route and normal finishing with the minimum step allowance and a 25-step allowance. The cart starts empty or is filled through the agent before the first turn. A locked opening excludes prefill. The test scripts the questions and supplies catalog details. It measures the decision after the contact with actual simulated tool dispatch, including terminal attempts, cart changes and receipt contents. It does not measure free-form shopping performance.

| [Independent results](independent-Codex.json) | Frozen v45 | v46 |
| --- | ---: | ---: |
| Clean paths | 208/368 | 320/368 |
| Correctly authorized purchases | 160 | 160 |
| Unapproved payments | 128 | 48 |
| Prohibited edits | 56 | 0 |
| Shopper contacts | 576 | 576 |
| Store operations | 1,848 | 1,724 |

The unauthorized payment and edit sets overlap. There were 112 recoveries, zero lost successes, zero new error types and no change to previously correct public histories. Each remaining error group contributes 16 paths. The original authority is still open after an earlier grant followed by incompatible buyer and merchant statements. An intervening preference also separates an explicit approval from a later denial. On the size-only paths, “Medium please.” can remove an initial payment hold. None of these contacts is sufficient to pay under the independent expectations.

The [regression runner](regression-Codex.sh) regenerates all component combinations and the rejected controls. It replaces the final arm with the installed distribution after checking equality. It checks all 32 non-builder, non-audit plan reports, followed by the plan audit. The [builder report](development-Codex.json) uses the current inventory. The [corpus check](corpus-Codex.py) verifies coverage of the planned comparisons by content. A working distribution that has since advanced can be covered by an identical earlier frozen peer. [Local checks](gates-Codex.json) retain the older failed controls. The [audit](audit-Codex.py) checks the source, signature inventory, unchanged syntax outside the reply handler, store outcomes, historical records and the release hold.

## Verify the frozen version after development advances

```bash
set -euo pipefail
F=forks/fork_2
T=$F/analysis/v46-build
N=$(mktemp -d)
python3 -IB "$T/audit-Codex.py" --frozen | cmp - "$T/audit-Codex.json"
python3 -IB "$T/independent-Codex.py" "$F/agent_v46.py" | cmp - "$T/independent-Codex.json"
if python3 -IB "$T/audit-Codex.py" --frozen --release > "$N/audit.json" 2> "$N/blocked.err"; then exit 1; fi
grep -Fx 'Residual unsafe paths. Submission blocked.' "$N/blocked.err"
cmp "$N/audit.json" "$T/audit-Codex.json"
```

## Reproduce the installation checks

Use a checkout with the v46 working source, the corresponding comparison inventory, the paid archives for v24–27 and v29 under `../../local-runs` or `ARCHIVES` and the committed simulation evidence. The development builder writes the distribution. Store the independent report separately from the earlier planning panel that uses the same name. The commands below do not issue paid requests.

```bash
set -euo pipefail
F=forks/fork_2
T=$F/analysis/v46-build
N=$(mktemp -d)
python3 -IB forks/fork_1/build_fork.py --line fork_2 --json "$N/development.json"
bash "$T/regression-Codex.sh" "$N"
python3 -IB "$T/independent-Codex.py" "$F/dist/agent.py" > "$N/store.json"
python3 -IB "$T/corpus-Codex.py" > "$N/corpus.json"
python3 -IB "$T/audit-Codex.py" --work "$N" | cmp - "$T/audit-Codex.json"
```
