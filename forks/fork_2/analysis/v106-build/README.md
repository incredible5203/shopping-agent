# Reproduce fork_2 v106

22 December 2026 in Berlin · [Decision](../../update-plan-agent-v106-Codex-2026-12-22.md) · [Build record](../../build-log-agent-v106-Codex.md) · [Evaluation freeze](../../freeze-agent-v106-Codex-2026-12-22.md)

Use isolated Python 3.12 with assertions enabled in private/oro. Run the first command for an offline check of the committed files. The second runs the original local fixtures at the freeze checkout using an existing v105 history directory, comparison archive, recorded responses and a loopback-capable simulator. Neither command buys inference or submits a miner.

```bash
bash forks/fork_2/analysis/v106-build/replay-Codex.sh --check
bash forks/fork_2/analysis/v106-build/replay-Codex.sh /path/to/retained-hold105
```

[Construction](implement-Codex.py) pins the decision, reverses three local helper substitutions, checks the syntax tree outside the two changed method bodies and matches the revised digest. [Validation](verify-Codex.py) reconciles the complete run against the earlier observations, approved deltas, installed bytes, Git source and immutable record. The one-time archive writer is excluded from replay.

* [Contracts](contracts-Codex.py) checks all focused inputs, three orderings of the contrast group, buyer wording, repeated amounts, literal text and seller evidence. The two interruption groups use fresh executions of the original, renamed control and selected variant. Compare every observation against the approved raw result. Independently test payment timing, amount and receipt. CPU times are descriptive.
* [Physical](physical-Codex.py) compares 30 panels, then reorders mixed visits. [Authority](authority-Codex.py) compares each chronological and protected visit, mixed schedules and a held-out control. Correct results require compliance at the time of each action.
* [Retention](retention-Codex.py), [focus](focus-Codex.py) and [earlier controls](retained-Codex.sh) preserve the earlier expectations. The [compatibility](compat-Codex.py) and [matrix](matrix-Codex.py) adapters resolve private helper spellings only.
* [Results](validation-Codex.json) keep historical coverage gaps separate from current checks. The panels overlap. Do not sum them into a race score.
