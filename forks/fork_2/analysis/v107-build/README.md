# Reproduce fork_2 v107

22 December 2026 in Berlin · [Decision](../../update-plan-agent-v107-Codex-2026-12-22.md) · [Build record](../../build-log-agent-v107-Codex.md) · [Evaluation freeze](../../freeze-agent-v107-Codex-2026-12-22.md)

Use isolated Python 3.12 with assertions enabled in `private/oro`. At any later checkout verify the numbered artifact against the recorded build commit and the preserved plan with

```bash
bash forks/fork_2/analysis/v107-build/replay-Codex.sh --check
```

At the freeze checkout use the following full replay with the local v106 comparison outputs and the existing archived v24 and v29 responses. The simulator requires local loopback. The common builder writes distribution bytes from the current working source. Use a disposable checkout. No inference key or submission is required.

```bash
bash forks/fork_2/analysis/v107-build/replay-Codex.sh /path/to/retained-basket106
```

* [Construction](implement-Codex.py) checks the v106 bytes and the decision commit, recreates the approved changes without loading the trial source, verifies binding sites and compares all syntax outside `note_reply`. Installation is a separate one-time operation before the freeze.
* [Contract replay](contracts-Codex.py) regenerates the long-dialogue, negative and wording inputs, then compares every observation to its previous control or selected change. The three v107 orderings must agree. CPU measurements may differ. The additional historical and seller checks use the unchanged earlier fixtures. The optional `--resume` command repeats only that last phase, with the candidate hash checked first.
* [Shop cases](physical-Codex.py), [chronology](authority-Codex.py) and [older observations](retained-Codex.sh) keep their original expectations. [The independent adapter](compat-Codex.py) resolves the previous name of a private serializer solely for a pinned source. [Validation](verify-Codex.py) checks the build and compressed records. The version writer is excluded from replay.
* Groups overlap. Timing, cost, buyer contacts, actions and final results have distinct meanings. The checks cannot measure live model behavior or a race score.
