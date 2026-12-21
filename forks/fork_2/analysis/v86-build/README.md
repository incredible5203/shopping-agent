# Local v86 verification

21 December 2026 in Berlin · [Implementation record](../../build-log-agent-v86-Codex.md) · [Decision](../../update-plan-agent-v86-Codex-2026-12-21.md) · [Validation](validation-Codex.json) · [Independent test](orchard-results-Codex.md)

The [generator](implement-Codex.py) pins 45 files by Git object at the approved revision. It regenerates the selected source from frozen v85 and restores every input byte by independently removing the additions at the three approved locations. The [focused comparison](focus-Codex.sh) repeats the cancellation, quantity, continuation and payment tests on the selected source. The [panel comparison](../v86-plan/panels-Codex.py) checks all outcomes against the earlier reference with exactly twelve individually verified transitions. It checks paths, mixed products, stress, controls and minimal requests separately.

The [reconciliation](verify-Codex.py) uses the already computed v85 historical control, fresh v86 reports and the retained local store preparation. The [historical comparator](../v86-plan/history-Codex.py) compares 13 complete reports, verifies the source at 470 trace locations and permits normalization of line positions and program identity only. The local simulator preparation had 19 passing tests and solved 23/23 scripted scenarios. Those are fixture checks. No simulator pass is counted as a miner success. The common builder processes both a separate scratch source and the actual installed source. The peer inventory gained a frozen fork_4 v68 file whose content was already represented by its distribution.

The [orchard protocol](orchard-protocol-Codex.md) and [raw visits](orchard-Codex.json.xz) provide an independent buyer oracle. Every visit records attempts, observations and intermediate permission states. The [archive check](verify-Codex.py) recalculates the measures from the records. The one-time [writer](freeze-Codex.py) requires a committed build, all checks and an unused version number.

Run from `private/oro` with Python 3.12.15. The first two commands use local archives. The full replay needs v86 as the installed version, the same comparison inventory, local v24 and v29 recordings, loopback and an isolated checkout. It rebuilds the reference and the distribution. No provider, submission or live store is involved.

```sh
python3 -IB forks/fork_2/analysis/v86-build/verify-Codex.py --frozen
python3 -IB forks/fork_2/analysis/v86-build/orchard-Codex.py --archive
bash forks/fork_2/analysis/v86-build/replay-Codex.sh
```
