# Reproducing the fork_2 v21 freeze review

15 December 2026 · [Review by Codex](review-Codex.md)

Run from `private/oro` with the repository history through `a270b1f50` and this review directory present. The review used Python 3.12.15. All commands are offline. The only candidate code executed comes from the local fork. Historical contestants' observations are inputs. The scripts do not start a paid evaluation or write into the build tree.

| Candidate | Bytes | SHA-256 |
|---|---:|---|
| v20 | 790,448 | `5bd97c54a80a862161c51296d7e0b44e52c813ed8b14dcf699e03772a1986b37` |
| v21 F | 799,686 | `a69689fddf4eb8a1a321c28375a2eae487652ef78dffded5bd8de5d5bb305b5b` |
| v21 G | 801,114 | `68b816451ce4161d27cac5efa0591e669c15eb4d371e5bea4b997fc4ad45dd08` |

## Repository checks and scripted stores

```bash
set -euo pipefail
R=notes/review-fork2-v21-codex-2026-12-15
python3 -I -B "$R/scripts/checks-Codex.py"
python3 -I -B "$R/scripts/budget-Codex.py"
for name in cart approval
do
    python3 -I -B "$R/scripts/$name-Codex.py" | diff -u "$R/out/$name.txt" -
done
```

- [checks](scripts/checks-Codex.py) hashes the frozen source, reads the archived gate, verifies build and freeze blobs, compares syntax trees and runs the final registered fixtures on three versions. Nonzero fixture exits on older versions are expected. The status of the moving `agent.py` and `dist/agent.py` is informational. The [saved report](out/checks.txt) includes the optional cost run.
- [budget](scripts/budget-Codex.py) uses the [I9 store](../../forks/fork_2/analysis/v21-instruments/fixture_store.py) for normal endings and a repeat-checkout model stub for the agent loop. The store may accept a second purchase after the first refusal. The paid amount is reconstructed from store prices and purchased quantities. Running without `--history` skips lines 27–46 of the [report](out/budget.txt).
- [cart](scripts/cart-Codex.py) verifies the original A3 and A7 controls against the builder's store before varying refusal shape, store enforcement, available actions and slot capacity. It records the actual purchased cart alongside the agent's local record.
- [approval](scripts/approval-Codex.py) supplies scripted model decisions, delivery results, tool calls and reviewer outputs. It checks final store orders and whether saved R2 wording triggers the veto. The approval request in the adversarial store explicitly requires a yes.

## Additional local inputs

These inputs are outside Git. The review includes the resulting text reports. Use the original trusted builder files only for scripts that read serialized Python objects.

- `../../local-runs/anthony-2026-12-15/` holds `p1`, `p2`, `v21-p2`, `v21-events`, `v21-events-g`, `v21-stages/agent_v21_f.py` and `v21-replay49` through `v21-replay54`. The stage F file has the same hash as the [tracked run 84 artifact](../../forks/fork_2/eval/run84-f2v21-subject-replica/artifacts/X0-a69689fd.py).
- Race feedback is under `../../harvest/race49-2026-12-10/raw`, `race50-2026-12-11/raw`, `race51-2026-12-12/raw` and `race52-2026-12-13/raw2` relative to the same harvest directory. Races 53 and 54 use `../../local-runs/wesley-2026-12-14/race53/raw` and `../../local-runs/wesley-2026-12-15/race54/raw`. Only gzip JSON feedback is read from those roots.
- Runs 82–85 are under [fork_2/eval](../../forks/fork_2/eval). Original builder outputs are under [v21-build](../../forks/fork_2/analysis/v21-build). The build's [instrument directory](../../forks/fork_2/analysis/v21-instruments) supplies role inference, replay utilities and case labels.

```bash
set -euo pipefail
R=notes/review-fork2-v21-codex-2026-12-15
python3 -I -B "$R/scripts/checks-Codex.py" --cost | diff -u "$R/out/checks.txt" -
python3 -I -B "$R/scripts/budget-Codex.py" --history | diff -u "$R/out/budget.txt" -
for name in cart-history cart-impact snapshot repairs outcomes replay
do
    python3 -I -B "$R/scripts/$name-Codex.py" | diff -u "$R/out/$name.txt" -
done
for label in Final Prior Singles Ordinary Six-goal Earlier
do
    PYTHONHASHSEED=0 python3 -B -s -P "$R/scripts/playback-Codex.py" "$label"
done | diff -u "$R/out/playback.txt" -
```

## What each additional test measures

| Test | Scope and interpretation |
|---|---|
| [Cost replay](out/checks.txt#L19) | Runs the existing [v20 review estimator](../review-fork2-v20-wesley-2026-12-15/scripts/f_replay.py) on P1, P2 and runs 82–83 against each frozen candidate. Compares totals to saved reports. |
| [Wording stress](out/budget.txt#L27) | Uses the builder's R3 budget-down labels. Counts the full observation once per original checkout occurrence. Sets prices to 125% and 110% of the extracted amount, rounded up. Repeats with only the limit sentence in a neutral wrapper. |
| [Cart history](scripts/cart-history-Codex.py) | Checks single-field error and issue shapes, then removes all signals from each prefix and measures the reconstructed cart at the finish cutoff. Opaque codes remain uncertain. |
| [Cart impact](scripts/cart-impact-Codex.py) | Replays the one changed input before and after removing the failed write on three versions, two modes and two action budgets. Checks that no stock refusal would change the comparison. |
| [Snapshots](scripts/snapshot-Codex.py) | Uses the same race 54 tools as the [v20 check](../review-fork2-v20-codex-2026-12-15/scripts/snapshot54-Codex.py). Keeps nonempty last views whose line prices and quantities reproduce the total. Compares both engines and the new state immediately before the final view. |
| [Build repairs](scripts/repairs-Codex.py) | Runs the instrument with a focused driver on the named race 49 and 52 examples and the race 53 task in the freeze log. Tests the actual frozen file. |
| [Outcomes](scripts/outcomes-Codex.py) | Verifies artifact hashes and planned tasks, counts saved verdicts, then replays event actions and checks canonical calls, orders, declines and verdicts. Uses the unique aisle of the changed product to identify the applicable budget. |
| [Historical replay](scripts/replay-Codex.py) | Recomputes both comparison tables from local caches. Regenerates race 49 finish outputs in a temporary directory, using both item modes and both versions. Other races use the archived replay states except for the targeted checks above. |
| [Model playback](scripts/playback-Codex.py) | Serves replies only for identical request bodies. Confirms native terminal results, call sequence, complete recorded tool arguments where available and verdicts before comparing arms. A different request stops playback. The runner first scales inference time to wall time, then retries native mismatches using saved completion times. Both arms use the clock that reproduced the native run. |

The three omitted single-item event tasks are `t-e622afe641`, `t-fa3dff6e42` and `t-fc0b16b797`. The same exclusions apply to all arms. The six playback batches use separate Python processes. [Playback output](out/playback.txt) reports the native mismatch count for each batch. A changed tool sequence, order, decline or verdict counts as a divergence even when all model requests match.
