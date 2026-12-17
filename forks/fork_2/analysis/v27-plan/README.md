# Fork 2 v27 planning experiments

December 17, 2026 · [Plan and decisions](../../update-plan-agent-v27-Codex-2026-12-17.md) · [Frozen control](../../agent_v26.py) · [Source evaluation](../../paid-eval-agent-v26-Codex-2026-12-17.md) · [Planning rules](../../../../AGENTS.md#test-for-regressions-before-finalizing-every-update-plan-user-december-17-2026)

This is a set of offline experiments. The only miner files created by the commands below are disposable copies in a new temporary directory. The working agent, distribution and version records stay untouched. Some experiments intentionally exceed the size budget or violate behavioral expectations. They must never be staged for use.

## How to read the records

| Question | Evidence and scope |
|---|---|
| What changed in the previous evaluation? | [Outcomes](outcomes-Codex.json) lists all 24 misses, the nine full-credit changes, position gains and losses and all internal holds. It compares the selected source against the frozen authority and range diagnostics. [Single items](singles-Codex.json) isolates contact order and purchase decisions on sixty histories. |
| Is the proposed reduction reversible? | [Space](space-Codex.json) lists the edited callers, counts, inverse and hashes. [Boundaries](boundaries-Codex.json) exercises type helpers, duplicate cart loops and snapshot sizes. Numeric extraction applies only to local names. The optional shape extraction is a separate control. |
| Does the comparison change live facts? | [Independent cases](challenge-Codex.json) include 61 authored previews per arm and four cold or warm cache tests. [Isolation](isolation-Codex.json) compares those tests, inbound stale entries, the misleading example field and a real comparison. The `private_cache_and_trace` reference in the challenge starts empty. The plan selects `selected` in the isolation report, which copies existing entries. |
| Could a wider treatment help? | [Evidence](evidence-Codex.json) measures the first changed request and advisory eligibility. [Authority](authority-Codex.json) distinguishes customer replies, cart edits, approvals and completed orders in 51 scripted scenarios. [Ranges](ranges-Codex.json) checks 24 numeric boundaries and three revisions. Failed arms remain visible. |
| Did the old successes survive? | [Replay](replay-Codex.json) compares the entire recorded prefix and stops on a changed model request or shop history. Exact means the history ended identically. Differences are relative to v26 on those same inputs. Per-task exceptions are listed even when shared by all arms. |
| What did the existing suites cover? | [Preservation](preservation-Codex.json) repeats the historical branch checks and uses both sets of variant seeds on both sources. [Verification](verification-Codex.json) and the [team check](team-Codex.txt) apply to the selected source. The [blank-cache checks](verification-blank-Codex.json) and [corresponding scan](team-blank-Codex.txt) show why these checks alone were insufficient. |

## Reproduce from private/oro

Use CPython 3.12 with the v26 source from commit `16233fb9c` and this planning directory. The first block works without private transcripts. The second requires the three original local archives. No inference credentials or network access are needed. The working and distribution files must still match the v26 control for this historical experiment.

```bash
set -eu
F=forks/fork_2
B=$F/analysis/v27-plan
G=$F/analysis/v25-build
H=$F/analysis/v24-build
P=$F/analysis/v26-plan
V=$F/analysis/v26-build
T=$(mktemp -d)
D24=../../local-runs/fork2-v24-2026-12-17/paid
D25=../../local-runs/fork2-v25-2026-12-17/paid
D26=../../local-runs/fork2-v26-2026-12-17/paid
git show 16233fb9c:forks/fork_2/agent_v26.py | cmp - "$F/agent_v26.py"
python3 -IB "$B/space-Codex.py" "$T/arms" > "$T/space.json"
cmp "$B/space-Codex.json" "$T/space.json"
S=$T/arms/selected.py
for check in challenge authority ranges
do
    python3 -IB "$B/$check-Codex.py" > "$T/$check.json"
    cmp "$B/$check-Codex.json" "$T/$check.json"
done
for check in outcomes boundaries
do
    python3 -IB "$B/$check-Codex.py" "$S" > "$T/$check.json"
    cmp "$B/$check-Codex.json" "$T/$check.json"
done
```

```bash
python3 -IB "$B/evidence-Codex.py" "$D26" > "$T/evidence.json"
python3 -IB "$B/singles-Codex.py" "$D26" > "$T/singles.json"
python3 -IB "$B/isolation-Codex.py" "$T/arms" "$D26" > "$T/isolation.json"
python3 -IB "$B/replay-Codex.py" "$T/arms" "$D24" "$D25" "$D26" > "$T/replay.json"
mkdir "$T/history"
for check in guards decisions variants refusal actions
do
    python3 -IB "$V/$check-Codex.py" "$S" "$D25" > "$T/history/$check.json"
done
python3 -IB "$B/preservation-Codex.py" "$S" "$T/history" "$D25" > "$T/preservation.json"
for check in evidence singles isolation replay preservation
do
    cmp "$B/$check-Codex.json" "$T/$check.json"
done
```

### Existing suites and originality

The verification summary compares the original expectations, including historical failures, and normalizes machine-dependent times and memory in the old independent suite. The team scanner reads the available source pool on the day of execution. A later source pool may differ.

```bash
for arm in selected blank_numeric
do
    S=$T/arms/$arm.py
    O=$T/$arm
    mkdir "$O"
    python3 -IB "$H/verify.py" "$S" "$O/logs" --workers 4 > "$O/rev-checks.json"
    python3 -IB "$G/duties.py" "$S" --records "$D24" --require > "$O/rev-duties.json"
    python3 -IB "$G/local_tests.py" "$S" > "$O/rev-holds.json"
    python3 -IB "$G/independent.py" "$S" > "$O/rev-ind.json"
    python3 -IB "$G/transport.py" "$S" > "$O/transport.txt"
    cmp "$V/transport-Codex.txt" "$O/transport.txt"
    python3 -IB "$P/verification-Codex.py" "$S" "$O/rev" > "$O/verification.json"
    suffix=
    if test "$arm" = blank_numeric
    then
        suffix=-blank
    fi
    cmp "$B/verification$suffix-Codex.json" "$O/verification.json"
    python3 -IB "$F/analysis/v23-build/team.py" "$S" > "$O/team.txt"
    head -1 "$O/team.txt"
    tail -1 "$O/team.txt"
done
```

The replay helper compares the entire model body, preceding actions, observations and cart before a saved reply can be consumed. A divergent continuation is unknown. The capability probes use controlled decisions only. A prevented action, a newly disclosed field or a changed advisory earns no inferred task credit. The reported byte counts cover UTF-8 source. Container sizes in the stress probe measure only the two shallow containers on the tested interpreter.
