# Reproducing the fork 2 v29 development build

December 17, 2026 · [Build decision](../../build-log-agent-v29-Codex.md) · [Protocol](protocol-Codex.md) · [Independent cart checks](cancel-results-Codex.md) · [Structural and reserve checks](independent-Codex.md)

Use CPython 3.12.15 with assertions enabled in `private/oro`. These scripts use local fixtures, existing git objects and the archived inputs below. They need no credentials or external inference. Recreate candidates in a new scratch directory. The active files should still be the v29 development pair when testing this commit. The builder regenerates the distribution from the working source.

```bash
set -eu
F=forks/fork_2
A=$F/analysis
B=$A/v29-build
P=$A/v29-plan
Q=$A/v29-review
G=$A/v28-plan
T=$(mktemp -d)
U=$T/selected
D27=../../local-runs/fork2-v27-2026-12-17/paid
D26=../../local-runs/fork2-v26-2026-12-17/paid
D25=../../local-runs/fork2-v25-2026-12-17/paid
D24=../../local-runs/fork2-v24-2026-12-17/paid
python3 -IB "$B/sources-Codex.py" "$U" > "$T/sources.json"
cmp "$T/sources.json" "$B/sources-Codex.json"
cmp "$F/agent_v28.py" "$U/base.py"
cmp "$F/agent.py" "$U/narrow.py"
python3 -IB forks/fork_1/build_fork.py --line fork_2 --json "$T/build.json"
cmp "$F/dist/agent.py" "$U/narrow.py"
```

## Candidate names

The [source generator](sources-Codex.py) and [manifest](sources-Codex.json) retain the rejected candidates. Name resolution is local to each report. In the older review, `narrow` is the proposed `644d5c3a` candidate. In the new manifest `prior` reproduces that proposal and `narrow` is the selected `d0192b6c` build. The separate cancellation scripts use `working` and `dist` for the installed pair. Always compare hashes across studies.

| Candidate | Meaning |
|---|---|
| `base`, `reserve` | Frozen v28 and the one-action optimization in isolation |
| `prior` | The earlier combined trial that overwrote the general shopping mandate |
| `context` | Limit the new stop to a simple order without allowing a restart |
| `reopen` | Allow a cart-only restart without the positive intake and conversation checks |
| `initial` | Stop and restart together, with too few delayed restart cases supported |
| `wide` | Revised delayed handling with a mismatch between cancellation and reactivation on two items |
| `cancel` | Single-item cancellation, persistence and explicit cart-only restart |
| `narrow` | Selected cancellation behavior plus the reserve guard, identical in both application orders |

## Local tests

Reproduce the installed cancellation reports and rejected inputs with the commands in [the cart record](cancel-results-Codex.md), keeping `U` as above. The two independent auditors write their evidence in this directory. The following commands run the old probes without changing their assertions. The copied comparison inputs are exact byte matches to the installed output. The [loop wrapper](loops-Codex.py) executes the installed entry point and checks complete traces against the [one-proposal](../v29-review/loops-Codex.json) and [retry](../v29-review/retry-Codex.json) records.

```bash
python3 -IB "$B/independent-Codex.py"
python3 -IB "$B/independent-reserve-Codex.py"
python3 -IB "$B/loops-Codex.py" > "$T/loops.json"
python3 -IB "$Q/compare-Codex.py" "$U" "$T/sources.json" > "$T/compare.json"
python3 -IB "$Q/matrix-Codex.py" "$U" "$D26" "$T/sources.json" > "$T/matrix.json"
python3 -IB "$P/reserve-check-Codex.py" "$U" "$T/sources.json" base,reserve,cancel,narrow > "$T/reserve.json"
python3 -IB "$P/endpoints-Codex.py" "$U" "$T/sources.json" base,narrow > "$T/endpoints.json"
python3 -IB "$G/gates-Codex.py" "$F/dist/agent.py" "$T/installed-gates" "$D24" > "$T/gates.json"
python3 -IB "$Q/paired-Codex.py" "$U/narrow.py" "$T/pair" "$D25" "$T/sources.json" > "$T/paired.json"
python3 -IB "$G/replay-Codex.py" "$U" base,narrow 4 "$D27" "$D26" "$D25" "$D24" > "$T/replay.json"
for n in loops compare matrix reserve endpoints replay
do
    cmp "$T/$n.json" "$B/$n-Codex.json"
done
python3 -IB "$B/audit-Codex.py" "$U" > "$T/audit.json"
cmp "$T/audit.json" "$B/audit-Codex.json"
```

[Paired comparisons](paired-Codex.json) use a fresh seed block shared within each run. Require 396 identical results in each family. The [regular checks](gates-Codex.json) and [builder](build-Codex.json) use the local public and team corpus, which may change after this build. Inspect their source pins, gate summaries and any changed corpus counts. The [cross-check](audit-Codex.py) reads the committed reports and the regenerated files. It does not launch the suites itself. The [archive replay](replay-Codex.json) stops at the first difference from each authenticated record. The eight partial histories carry no new verdict.
