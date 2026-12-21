# Verifying fork_2 v105

22 December 2026 in Berlin · [Decision](../../update-plan-agent-v105-Codex-2026-12-22.md) · [Build record](../../build-log-agent-v105-Codex.md) · [Numbered source](../../agent_v105.py) · [Manifest](../../agent_v105.json)

Run from private/oro using isolated Python 3.12 with assertions enabled.

```bash
bash forks/fork_2/analysis/v105-build/replay-Codex.sh --check
bash forks/fork_2/analysis/v105-build/replay-Codex.sh /path/to/retained-buyer104
```

The first command rebuilds the approved bytes in memory, checks the freeze against its Git objects and reconciles the recorded comparison. The second runs the historical fixtures in a fresh directory at the v105 checkout. It requires the retained v104 run, the local comparison archive, recorded responses, and a loopback-capable simulator. Neither command submits a miner or buys inference. The archive writer is for the initial freeze only.

* [Construction](implement-Codex.py) reverses three identifier substitutions and compares the syntax outside the modified method. The approved trial is an independent expected digest.
* [Physical runs](physical-Codex.py) compare all 30 shop panels, then repeat a mixed subset in three orders. [Chronology](authority-Codex.py) checks raw calls against the approved deltas, preserving reply order and the actual time of each edit. [Controls](contracts-Codex.py) replay buyer, fee, revision and snapshot experiments. CPU measurements are descriptive.
* [Retention](retention-Codex.py), [focus](focus-Codex.py) and [historical comparisons](retained-Codex.sh) check contacts, recorded requests, quantities, alternative products, receipt histories and prior decisions. Two direct serializer lookups in an older harness use the [compatibility adapter](compat-Codex.py). The [matrix adapter](matrix-Codex.py) retains the prior private list helper mapping. Neither changes agent actions or expectations.
* [Validation](validation-Codex.json) records the current gates, the five incomplete older suites, the common comparison, team entries and checksums. Read the primary, protected and chronological denominators independently. A later successful checkout never clears an earlier prohibited edit.
