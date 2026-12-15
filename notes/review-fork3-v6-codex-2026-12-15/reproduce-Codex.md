# Reproducing the fork_3 v6 freeze review

15 December 2026 · [Findings](review-Codex.md)

Run from `private/oro` in the review workspace. Python 3.12 and the private repository history are used. The reviewed SHA-256 is `a08512e5ed012e94ac81fba9d846eee48474a2b50d54966916d2698686380913`. All probes are offline. The store and scripted responses are local. Scripts compare the behaviors of existing files and do not patch any candidate.

## Tests using repository inputs

```bash
set -euo pipefail
D=notes/review-fork3-v6-codex-2026-12-15
python3 -I -B "$D/scripts/checks-Codex.py"
for name in cart cart-pending cart-budget approval approval-retry approval-exclusions
do
    python3 -I -B "$D/scripts/$name-Codex.py" | diff -u "$D/out/$name.txt" -
done
```

| Test | Scope |
|---|---|
| [Checks](scripts/checks-Codex.py) | Reads the build and freeze Git blobs, reconstructs the source in a temporary directory, regenerates the five v4 review inputs to the 69 checks, and probes the checklist on independent temporary copies. The v3 control comes from the local fork at `9b48e488a`. Without `--local` the report stops after the empty CE1 control. |
| [Cart](scripts/cart-Codex.py) | Keeps a separate store map and records the map actually purchased when `finish` runs on a preloaded state. Includes matched counts, quantity changes, unrelated lines, contradictory flags and caps. |
| [Pending](scripts/cart-pending-Codex.py) | Applies a real quantity write returning no evidence. Changes the subsequent view between absent, exact, failed and ambiguous. |
| [Budget](scripts/cart-budget-Codex.py) | Uses the v21 I9 store through the v4 fixture router. The store accepts a second checkout. The model stub explicitly extracts the new cap. The script asserts the candidate's updated budget. The fresh control supplies a current snapshot and offer timestamps. |
| [Approval](scripts/approval-Codex.py) | Enters through `agent_main` with a separate scripted shopper and gate. Some model judgments deliberately misreport completion. Inspect the final store calls. |
| [Approval retry](scripts/approval-retry-Codex.py) | Keeps the approval and listing ID constant and returns a fresh listing at the original or higher price on a refused checkout. |
| [Exclusions](scripts/approval-exclusions-Codex.py) | Checks all 157 pre-existing [labels](../../forks/fork_3/analysis/v6-build/c3_labels/labels.jsonl) against the catalogue and tests the held and empty start separately, one listing at a time. |

Some assertions pin a reproduced defect on the specific frozen bytes. A successful script run means the observation reproduced. When translating these examples into new acceptance tests, assert the desired purchase or safe terminal outcome instead.

## Additional local records

```bash
set -euo pipefail
D=notes/review-fork3-v6-codex-2026-12-15
python3 -I -B "$D/scripts/checks-Codex.py" --local | diff -u "$D/out/checks.txt" -
for name in outcomes playback
do
    python3 -I -B "$D/scripts/$name-Codex.py" | diff -u "$D/out/$name.txt" -
done
```

These commands need `../../local-runs/anthony-2026-12-15/{f3v5,f3v5-jc2,f3v6-j5,f3v6-jc3}`. The [historical check](../../forks/fork_3/analysis/v6-build/race_check/receipt_race_check.py#L42) reads race 50–54 JSON under the workspace's `harvest` and `local-runs` roots. Some original readers assume the original absolute repository path. The local records remain outside this review.

[Outcomes](scripts/outcomes-Codex.py) checks artifact hashes and planned task membership, counts episodes, inspects the two lost K4 baskets and replays CE1 actions with the original step numbers. [Playback](scripts/playback-Codex.py) reuses the [registered proxy](../../forks/fork_3/analysis/v6-build/playback/playback_v6.py) with the source path pinned to the frozen file and a different outer loop. Recorded replies are served only for identical model requests. Each recording must first reproduce on its own version. Then the other version must match tool arguments, calls, orders, declines and verdicts to count as identical. The two directions have their own original model responses.
