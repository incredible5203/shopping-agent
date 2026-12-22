# Reproduce fork_2 v109

22 December 2026 in Berlin · [Approved changes](../../update-plan-agent-v109-Codex-2026-12-22.md) · [Implementation](../../build-log-agent-v109-Codex.md) · [Freeze](../../freeze-agent-v109-Codex-2026-12-22.md)

Run from `private/oro` with isolated Python 3.12.15 and assertions enabled. Check the original plan, archived gate, evidence and both build-commit files with

```bash
bash forks/fork_2/analysis/v109-build/replay-Codex.sh --check
```

For a complete replay use a disposable checkout of this freeze. Supply the original retained v108 comparison directory and keep the v24 and v29 local response archives in their original locations. The test HTTP server needs local loopback. The builder writes the distribution from the working source.

```bash
bash forks/fork_2/analysis/v109-build/replay-Codex.sh /path/to/retained-close108
```

The [constructor](implement-Codex.py) recovers the control and checks each change independently of the trial generator. Only initial installation uses `--install`. The [common version writer](freeze-Codex.py) refuses to replace an archive.

* [Contracts](contracts-Codex.py) compare both programs with all selected dialogue observations in three schedules. They also check 844 raw price visits, both speaker screens, the 3,312 quantity cases, earlier contacts and seller observations. Use `--resume` to repeat the second phase in a verified scratch directory.
* [Store replay](physical-Codex.py), [chronology](authority-Codex.py) and [earlier contacts](interval-Codex.py) retain their original buyer and resource oracles. [Product history](retention-Codex.py) checks all 520 changed quantity cases using the approved archive.
* [Orchard](orchard-Codex.py) matches each changed word quantity to the digit control and to the older independent quantity trial. [Weaving](weaving-Codex.py) replays v108 and v109 on the same fixtures. When cancelled, only the previously forbidden writes may disappear. Otherwise a charge correction must preserve the preceding call sequence. The two weaving panels overlap.
* [Verification](verify-Codex.py) checks previous traces against the reversible rename before reconciling source lines. The two older interface adapters remain confined to the pinned source. Independent archived responses are usable only until the first request changes.

The compressed observations are for offline evaluation. No live model, submission or charge is required. Shared-machine timings vary. A repeated run compares the case order, action observations and workload separately from wall time.
