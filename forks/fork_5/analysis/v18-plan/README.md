# Evidence from frozen fork_5 v17 · 19 December 2026

[Decision](../../update-plan-agent-v18-Codex-2026-12-19.md) · [Protocol](protocol.md) · [Frozen control](../../agent_v17.json) · [Summary](summary.json) · [935 paired records](effects.csv) · [Verifier](verify18.py)

The [control](core18.py) checks the three matching v17 sources and their manifest against commit `f7c78c7ba8c36fc8003296bd3b31dc36af4b165a`. It checks the build reference, earlier tracked evidence and the v10 paid data digest. The [static inventory](dependencies.json.xz) includes 1,128 definitions and 520 fields. The [trial generator](trial18.py) makes exact, single-occurrence replacements in memory. All source hashes and sizes are under `source` in the summary. Only the frozen fork and disposable variants run as agents. The [comparison](QPLNESGM-compare.json.xz) uses 474 distinct archived and peer hashes from the [release inventory](../v17/audit.json) as data.

## How to read the experiments

* [probes18.py](probes18.py) varies one-word answers under 52 questions and number handling in 62 stores. Lists of field names go through the agent's own `compose`. String questions and the label handed to `send` are test inputs. A controlled interpretation, price, stock, approval and readback drive the purchase path. A correct order must match a permitted line and quantity. A required stop also counts as correct.
* [owners18.py](owners18.py) uses the agent entrypoint. It installs the later condition at the first opportunity to review an edit. The store follows advice or independently proposes the same replacement. It checks actual two-unit payment, instructions, messages, terminal action and budget. Later condition extraction and how often the proposer would follow advice remain unknown.
* [extra18.py](extra18.py) supplies 46 further cases after the first combinations. These exposed two newly wrong payments. They became development controls for L. [blind18.py](blind18.py) allows only the v17 digest and the final trial digest. Its 16 additional cases stay outside the 935. They are now open regression data. No inference provider was queried. Model responses come from each current scripted request. The simulated debit excludes injected interpretations.
* [proof18.py](proof18.py) records line events, call counts and the returned records for 13 histories from each of [v17](v17-proof.json.xz) and [the selection](QPLNESGM-proof.json.xz). The instrumented and ordinary records must agree. Each source's line numbers refer to that particular source. All 11 watched baseline bodies and 12 trial bodies are exercised across the traces.
* [measure18.py](measure18.py) aligns the same keys and expectations, checks payment and termination and builds the ledger. `expected` may permit alternatives. `v17` and `chosen` are paid lines. The two cart columns preserve the store state even on a refusal. `new_unpaid_cart` identifies 13 newly nonempty unpaid carts. A blank comparison means the corresponding field was unavailable. Deltas are trial minus control. Debit is in simulated microdollars.
* [verify18.py](verify18.py) defines the exact experiment matrix. Files use `arm-group.json.xz`. [The frozen run](../v17/README.md) supplies the prior baseline for the 660 earlier comparisons, 23 additional stores and retained schedules. The 252 other paired cases cover questions, numbers, both owner schedules and the extra stores. The 935 rows deliberately overlap by task. Read effects by group. The separate confirmation set and 2,612 stress histories never enter the 935.

| Arm | Scope |
|---|---|
| B, Q | Blanket punctuation veto, then the selected field-sensitive check |
| P, L | Recover polite wording on an empty list and check the literal reading and control words |
| N, E | Verify a complete numbered fact and recover it on an empty list |
| S, G, M | Check advice, check the actual basket and permit a verified initial requirement alongside later ones |
| T | Apply seller checks even without an observed field in scope, rejected |
| QPNESG, QPNESGM | Early combinations, both rejected after losing two successful controls |
| **QPLNESGM** | Selected combination, 894,177 bytes, no deployable version created |

## Reproduce from the private repository root

Use the repository Python environment and intact frozen controls. The default checks the pinned inputs, regenerates the source sizes, digests and dependency inventory, reruns the two sets of instrumented histories and recomputes all outcome and regression checks from the 106 recorded groups. It checks the 107 compressed file digests, including the inventory. `--only` executes selected named groups again. `--full` re-executes all groups including the expensive static comparisons before the same checks. Mutable peer files are needed for a fresh comparison. A future release must also repeat the common builder and refresh the live peer inventory.

```sh
python3 -IBu forks/fork_5/analysis/v17/verify.py
python3 -IBu forks/fork_5/analysis/v18-plan/verify18.py
python3 -IBu forks/fork_5/analysis/v18-plan/verify18.py --only v17-inquiry QPLNESGM-inquiry v17-owner QPLNESGM-owner v17-external QPLNESGM-external v17-blind QPLNESGM-blind
python3 -IBu forks/fork_5/analysis/v18-plan/verify18.py --full
```

All groups were run when collecting the records. The review also repeated the main control and selected probes, including the 16 confirmation cases, and ran the default check. The full command is provided for independent reproduction. No paid run or submission is part of this evidence.
