# Reproduce fork_2 v110

22 December 2026 in Berlin · [Approved changes](../../update-plan-agent-v110-Codex-2026-12-22.md) · [Implementation](../../build-log-agent-v110-Codex.md) · [Freeze](../../freeze-agent-v110-Codex-2026-12-22.md)

Run from `private/oro` with isolated Python 3.12.15 and assertions enabled. Check the original plan, archived gate, evidence and both build-commit files with

```bash
bash forks/fork_2/analysis/v110-build/replay-Codex.sh --check
```

For a complete replay use a disposable checkout of this freeze. Supply the original retained v109 comparison directory and keep the v24 and v29 local response archives in their original locations. The test HTTP server needs local loopback. The builder writes the distribution from the working source.

```bash
bash forks/fork_2/analysis/v110-build/replay-Codex.sh /path/to/retained-scale109
```

The [constructor](implement-Codex.py) recovers the control and checks each change independently of the trial generator. Only initial installation uses `--install`. The [common version writer](freeze-Codex.py) refuses to replace an archive.

* [Contracts](contracts-Codex.py) reproduce the approved three dialogue orders, 844 raw price inputs, 3,312 extended price cases, scope, speakers, sellers, 120 scripted approvals and the 624 independent substitution cases. The workload runner repeats both programs on all 2,056 product visits three times. It checks every action trace before using a timing.
* [Physical panels](physical-Codex.py), [chronology](authority-Codex.py) and [literal intervals](interval-Codex.py) keep the original buyer and resource oracles. [Product retention](retention-Codex.py) regenerates the earlier five product panels and checks the exact differences against the approved plan.
* [Orchard](orchard-Codex.py), [coastal](coastal-Codex.py) and [weaving](weaving-Codex.py) preserve earlier controls, including quantity wording, prices, corrections and substitutions. The two weaving panels overlap.
* [Verification](verify-Codex.py) reconciles locations after reversible local renaming. The historical interface adapters only operate on pinned input. A stored reply is evidence for its original request only.

All new trials are offline. Timings on a shared machine vary. The check compares observations, orders, call counts and the number of measured pairs independently of elapsed time. The frozen check uses archived CPU measurements.
