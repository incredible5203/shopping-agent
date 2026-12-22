# Reproduce fork_2 v108

22 December 2026 in Berlin · [Approved scope](../../update-plan-agent-v108-Codex-2026-12-22.md) · [Results](../../build-log-agent-v108-Codex.md) · [Evaluation freeze](../../freeze-agent-v108-Codex-2026-12-22.md)

Use isolated Python 3.12 with assertions enabled in `private/oro`. To verify the archived code against both files at the recorded commit, the implementation recipe, the approved plan, the archived gate and the stored evidence, run

```bash
bash forks/fork_2/analysis/v108-build/replay-Codex.sh --check
```

For a complete local replay, use a disposable checkout of the freeze with the original v107 retained results and the existing v24 and v29 local response archives. The simulator requires local loopback. The builder writes the distribution from the working source. No key, paid inference or submission is needed.

```bash
bash forks/fork_2/analysis/v108-build/replay-Codex.sh /path/to/retained-chain107
```

* [Construction](implement-Codex.py) recovers the v107 input and decision from Git, checks the local rename in both directions, verifies intermediate hashes and restricts changes to three methods. Only initial installation uses `--install`. The [common version writer](freeze-Codex.py) runs separately and refuses to replace numbered files.
* [Contract checks](contracts-Codex.py) recreate the original inputs and compare each action, response and end state to the approved observation for each version, in three orders. They also check 520 price inputs, retained dialogue and seller controls. The optional `--resume` repeats the last phase for a verified source. Timing values may vary.
* [Primary shop runs](physical-Codex.py), [action order](authority-Codex.py), [older panels](focus-Codex.py) and [historical comparisons](retained-Codex.sh) keep their original scoring rules. The [compatibility adapter](compat-Codex.py) resolves two calls to the old private serializer only for the pinned file. [Validation](verify-Codex.py) checks the changed outdoor visits and compares their aggregate separately before reconciling unchanged historical outputs.
* The compact check verifies the preserved record. A full run also needs local fixtures that are outside Git. Keep overlapping panels separate and interpret proposal counts as replay workload. They cannot establish live model cost or a race score.
