# v36 build verification

December 18, 2026 in Berlin · [Build record](../../build-log-agent-v36-Codex.md) · [Approved scope](../../update-plan-agent-v36-Codex-2026-12-18.md) · [Official build](build-Codex.json) · [Audit](audit-Codex.json)

The test source is the repository distribution at 899,916 bytes and SHA-256 `7bb95502066341a4d2308d82c602ac752981ad3169e718c84a3cff313f0e3dc2`. The v35 control comes from commit `d16f1d28c9d1d0462890857347b73049369218ed`. The three fresh shops use local tooling. They do not call a live merchant, model or evaluator.

| Independent panel | Correct v35 | Correct v36 | Prohibited purchases | Paths with prohibited edits |
|---|---:|---:|---:|---:|
| [Lamp choices and service fees](choice-results-Codex.md) | 154/238 | 210/238 | 84 → 28 | 12 → 4 |
| [Scoop replacements and restarts](stock-results-Codex.md) | 140/232 | 212/232 | 44 → 12 | 48 → 4 |
| [Banner observations](relay-results-Codex.md) | 128/156 | 144/156 | 20 → 4 | 0 → 0 |
| Banner public entry | 6/13 | 11/13 | 7 → 2 | 3 → 1 |
| Total simulated paths | 428/639 | 577/639 | 155 → 46 | 63 → 9 |

No clean public trace changed in these panels. The four remaining scoop edit paths made eight actual writes. Faults can overlap. The shop accepts a direct renewal on the reported replacement in four missed cases, although the shopper's own visibility of the replacement is unresolved. The public entry test added five simulated requests costing $0.0019 on newly corrected paths. The combined count includes alternate endings and does not estimate a real failure rate.

## Verification

Run the following in Bash from `private/oro` at the development revision. The repeat script uses a fresh directory, regenerates all component combinations and then replaces the combined temporary file with a byte-checked copy of the actual distribution. It compares 26 reports with the original [plan records](../v36-plan/README.md). Historical playback needs the original v24–v27 and v29 local archives in `../../local-runs` or an equivalent `ARCHIVES` directory. The static comparisons depend on the repository snapshot.

```bash
set -euo pipefail
F=forks/fork_2
T=$F/analysis/v36-build
K=$(mktemp -d)
bash "$T/reproduce-Codex.sh" "$K"
for suite in stock choice relay
do
    python3 -IB "$T/$suite-Codex.py" "$F/dist/agent.py" | cmp - "$T/$suite-Codex.json"
done
python3 -IB "$T/audit-Codex.py" "$K" | cmp - "$T/audit-Codex.json"
```

The audit can also verify the stored evidence without the optional scratch directory. After freezing use `--frozen` to verify the version, gate and both Git objects from the build commit, plus `--working` if the installed pair should still equal the snapshot. The independent shop runners also accept `agent_v36.py`. The `--release` test must exit 1 while the authorization failures remain.
