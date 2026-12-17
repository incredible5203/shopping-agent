# Fork 2 v28 planning evidence

December 17, 2026 · [Final plan](../../update-plan-agent-v28-Codex-2026-12-17.md) · [Initial protocol](protocol-Codex.md) · [v27 paid comparison](../../paid-eval-agent-v27-Codex-2026-12-17.md)

This directory contains offline experiments. The selected scope is in the final plan. A trial called `final`, `guarded` or `last` records a stage in an experiment. The subsequent adversarial tests disqualified every purchase behavior change. No candidate source, model credentials or raw transcripts are distributed here.

## What to inspect

| Question | Results and rejection evidence |
|---|---|
| Which failures are independent? | [Inventory and transition table](outcomes-Codex.md), [all 74 pairs](outcomes-Codex.json). Full ordered lists identify baskets, even where abbreviations share the first task. |
| Can restoring a choice owner or explaining a hold help? | [Choice tests and exact commands](choice-notes-Codex.md), [transactions](choice-Codex.json), [feedback](choice-feedback-Codex.json), [eight exposed records](choice-replay-Codex.json). |
| Can checkout finish earlier or read different evidence first? | [Handoff](basket-notes-Codex.md), [28 plus four cases](basket-Codex.json), [13 veto histories](basket-replay-Codex.json), [read order](refresh-Codex.md), [48 cases](refresh-Codex.json), [96 including related listings](refresh-tail-Codex.json). |
| Can the last answer stop payment safely? | [Initial controls](authority-notes-Codex.md), [whole-request and earlier-turn counterexamples](authority-context-Codex.md), [question exposure](authority-exposure-Codex.json). The context experiment supersedes the earlier assessment. |
| Does exact SI arithmetic suffice? | [Initial comparison](range-Codex.json), [record origin audit](range-audit-Codex.md), [revision audit](range-flat-audit-Codex.md). The last two include standalone commands. |
| Can combinations hide losses? | [Crossed trials](coupling-Codex.json), [legacy and paired checks](preservation-Codex.json), [resource observations](resources-Codex.json), [selected reserve checks](gates-reserve-Codex.json). The [range-only](gates-range-Codex.json) and [combined](verification-Codex.json) versions passed older suites yet failed later purchase tests. |
| What did the histories establish? | [First replay](first-replay-Codex.json), [combination replay](replay-Codex.json) and [revised replay](revised-replay-Codex.json). Each records changes, incomplete prefixes, successful repeats and totals per group. |

## Reproduce from private/oro

Use Bash and CPython 3.12 with assertions enabled. Use the v27 working and distribution bytes from `1d129dc8d` and the matching freeze and paid evidence. All paths below are local. The four paid roots contain previously collected private records. Missing archives preclude transcript reproduction. No command initiates paid inference. Use fresh scratch paths and do not point them at a source directory. The inventory, type, local store, context and measurement checks can also run without those archives.

```bash
set -eu
F=forks/fork_2
A=$F/analysis/v28-plan
T=$(mktemp -d)
D24=../../local-runs/fork2-v24-2026-12-17/paid
D25=../../local-runs/fork2-v25-2026-12-17/paid
D26=../../local-runs/fork2-v26-2026-12-17/paid
D27=../../local-runs/fork2-v27-2026-12-17/paid
git show 1d129dc8d:forks/fork_2/agent.py | cmp - "$F/agent_v27.py"
cmp "$F/agent_v27.py" "$F/agent.py"
cmp "$F/agent.py" "$F/dist/agent.py"
python3 -IB "$A/outcomes-Codex.py" > "$T/outcomes.json"
python3 -IB "$A/source-Codex.py" "$T/space" d t dt > "$T/space.json"
python3 -IB "$A/source-Codex.py" --initial "$T/first" raw_p raw_c raw_a raw_b raw_ca dt_ca > "$T/first.json"
python3 -IB "$A/source-Codex.py" "$T/arms" d_ar d_a d_r raw_ar raw_a raw_r dt_ca raw_c > "$T/arms.json"
python3 -IB "$A/source-Codex.py" "$T/revised" d d_s raw_s d_as > "$T/revised.json"
for name in outcomes space first arms revised
do
    cmp "$T/$name.json" "$A/$name-Codex.json"
done
```

`raw` starts with the frozen source. `d` and `t` factor only plain dictionary or string checks and `dt` applies both. `p` tries the first owner correction, `c` tightens it and `b` tries a two-step handoff. `a` is the last-contact payment check, `r` the narrow SI extension and `s` its scalar-only revision. The first directory uses the earlier delivery criteria for `a`. Source creation checks the original signatures, formatted strings, extraction reversal and both transformation orders. Some intentionally rejected studies exceed the byte limit.

```bash
python3 -IB "$A/range-Codex.py" "$T/space/d.py" "$T/arms/d_a.py" "$T/arms/d_r.py" "$T/arms/d_ar.py" > "$T/range.json"
python3 -IB "$A/refresh-Codex.py" "$D26" "$D27" > "$T/refresh.json"
python3 -IB "$A/refresh-tail-Codex.py" "$D26" "$D27" > "$T/refresh-tail.json"
python3 -IB "$A/coupling-Codex.py" "$D26" "$T/revised/d.py" "$T/arms/d_a.py" "$T/arms/d_r.py" "$T/arms/d_ar.py" "$T/revised/d_s.py" "$T/revised/d_as.py" > "$T/coupling.json"
python3 -IB "$A/preservation-Codex.py" "$T/preserve" "$D25" "$T/revised/d.py" "$T/arms/d_ar.py" "$T/revised/d_s.py" > "$T/preservation.json"
for name in range refresh refresh-tail coupling preservation
do
    cmp "$T/$name.json" "$A/$name-Codex.json"
done
```

The choice, handoff, authority and independent evidence reports linked above give their own commands. Use their separate temporary directories. The scripts use the original store fixtures and check terminal receipts and holds. The crossed study compares all 414 earlier authority branches and 208 context branches with the corresponding recorded control. It then crosses listing layout, span, final contact and dispatch route in 64 cases. It compares all 33 owner probes, 32 retry routes and 825 original SI boundaries. Frozen v27, `d` and `d_s` also run the closed v27 checkout and preview fixtures. Do not sum overlapping case families as independent evaluations.

```bash
python3 -IB "$A/replay-Codex.py" "$T/space" d,t,dt 7 "$D27" > "$T/space-replay.json"
python3 -IB "$A/replay-Codex.py" "$T/first" raw_p,raw_c,raw_a,raw_b,raw_ca,dt_ca 7 "$D27" > "$T/first-replay.json"
python3 -IB "$A/replay-Codex.py" "$T/arms" d_ar,d_a,d_r 8 "$D27" "$D26" "$D25" "$D24" > "$T/replay.json"
python3 -IB "$A/replay-Codex.py" "$T/revised" d,d_s,d_as 9 "$D27" "$D26" "$D25" "$D24" > "$T/revised-replay.json"
for name in space-replay first-replay replay revised-replay
do
    cmp "$T/$name.json" "$A/$name-Codex.json"
done
```

Native replay checks every recorded call before evaluating any trial. Reuse stops at a different model request, shopper state or store prefix. Counts of requests and actions include matching prefixes. Contacts, historical dollars, item positions and charges aggregate only complete paths. The original task rows stay in the local archive. Summaries retain per-group totals, all exceptions and digests. A matching outcome cannot demonstrate a benefit on a path that never triggered.

```bash
python3 -IB "$A/gates-Codex.py" "$T/revised/d.py" "$T/check-d" "$D24" > "$T/gates-reserve.json"
python3 -IB "$A/gates-Codex.py" "$T/arms/d_r.py" "$T/check-r" "$D24" > "$T/gates-range.json"
python3 -IB "$A/gates-Codex.py" "$T/arms/d_ar.py" "$T/check-ar" "$D24" > "$T/check-ar.json"
python3 -IB "$F/analysis/v26-plan/verification-Codex.py" "$T/arms/d_ar.py" "$T/check-ar/rev" > "$T/verification.json"
for name in gates-reserve gates-range verification
do
    cmp "$T/$name.json" "$A/$name-Codex.json"
done
cmp "$T/check-ar/team.txt" "$A/team-Codex.txt"
python3 -IB "$A/resources-Codex.py" "$T/revised/d.py"
```

Static scans depend on the local team and public archives at verification time. An updated archive can change reported counts. Resource measurements are host-specific. Compare state, limits and relative cost, without requiring identical timing. These checks do not submit an agent or guarantee server acceptance.
