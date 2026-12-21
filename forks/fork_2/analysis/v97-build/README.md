# Reproducing the fork_2 v97 evaluation

21 December 2026 in Berlin · [Decision](../../update-plan-agent-v97-Codex-2026-12-21.md) · [Discovered interactions](amendment-Codex.md) · [Build record](../../build-log-agent-v97-Codex.md) · [Evidence index](validation-Codex.json)

## Identity

[The constructor](implement-Codex.py) checks the v96 bytes and decision against commit `809348241f48eec5ba3620a78d02d2857bb19b05`. [The first edits](edits-Codex.json) recover the proposed receipt and permission stages using 100 direct calls to getattr and 993 to len. Reversing the aliases must recover the full source. [The interval edit](literal-Codex.json) replaces a failed two-position lookback. The last rename covers 96 private fullmatch tokens. The constructor also checks every existing decorator, method signature, comment and standalone string. Only the internal quote_lines method gains an optional argument.

## Reconstruction and adverse evidence

* [The rejected proposal](rejected-Codex.json) has 40 lost successes on a previously separate store. [The isolated contrasts](interval-Codex.json) use the same cancellation inside and outside text declarations and include a deliberately broad keyword version. [The expired window](expiry-Codex.json.xz) retains the next rejected implementation's closure observations. [The transfer check](transfer-Codex.py) reconstructs earlier observations, inspects the errors of each changed visit and verifies all 80 losses are removed.
* [The protected basket comparison](weaving-Codex.json) keeps [the charge-producing variant](unpaired-Codex.json.xz) as a negative control. [The scope audit](scope-Codex.py) checks the exact 128 subsequent differences against the original proposal. [The deployment-independent run](physical-Codex.py) then requires the resulting full observation hashes, even on unchanged panels. [An earlier run](recheck-Codex.json) of the discarded unpaired variant differed only in suppressed local proposals in two panels. Both complete repeats matched. These results belong to the discarded program.
* [The physical groups](physical-Codex.json) contain 22 primary panels and eight other groups. [The chronological checks](authority-Codex.json) distinguish the moment of an edit or charge from the final basket. [Mixed schedules](mix-Codex.json) retain 1,097 pairs in each of three orders, CPU and wall times, and action allowance. Timings depend on the machine. Counts across studies overlap.
* [The inherited observations](observations-Codex.json) compare 71 files, allowing only the arm label in two keyed files. [Historical reconciliation](history-Codex.py) maps trace locations by matching the unchanged statements after alias expansion and compares original results, including the incomplete historical groups. [The common builder](development-Codex.json) and [the overlap scan](team-Codex.txt) are separate from task scoring.

## Local reproduction

From `private/oro` with isolated CPython 3.12.15, run the archive check first. For full reproduction use a separate checkout with the same peer inventory, the [v96 retained directory](../v96-build/replay-Codex.sh) and its sibling focus directory, local recorded responses and loopback access for the simulator. The second command rebuilds the working distribution. It never submits a program. Time and candidate inventory can differ on another machine. Investigate every unexpected observation or changed manifest before using new results.

```sh
B=forks/fork_2/analysis/v97-build
bash "$B/replay-Codex.sh" --check
bash "$B/replay-Codex.sh" "$V96_RETAINED"
```

[The writer](freeze-Codex.py) requires a committed build plus the matching live evidence and creates the next numbered files exclusively. It must only run once.
