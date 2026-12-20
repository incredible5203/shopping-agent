# From v46 to v47 · experimental record

20 December 2026 · [Frozen control](../../agent_v46.py) · [Release](../v46/README.md) · [Decision](../../update-plan-agent-v47-Codex-2026-12-20.md)

All trials use this line's own code, isolated local stores, deterministic answers and independent hidden shopping targets. The simulator generates subsequent model requests from each new history. No competitor program, live inference, wallet or practice service is used. Public dialogue replay and the [v45 qualifier](../../../../notes/submissions/fork5-v45-ridge-hot1-2026-12-20/README.md) have different purposes. Neither estimates v46 or v47 race performance.

## Reading the evidence

| Question | Files and interpretation |
|---|---|
| Which bytes and functions? | [Generator](trial47.py), [candidate hashes](sizes.json), [graph](dependencies.json.xz), [caller and state map](related.csv). The graph includes possible calls. Check the actual dispatches before inferring causes. The study contains source transformations and measurements. It produces no numbered agent. |
| Which orders change? | [Counts](totals.csv), [format slices](formats.csv), [paired changes](changes.csv), [new situations](breakdown.csv). A correct order matches the entire reference basket. A hold is a correctly handled refusal or cancellation. A miss can also be a refusal after asking about an invalid cart. A wrong order has an actual payment. Contacts, calls, steps and simulated micro-units in the summary tables are differences from the corresponding control. Counts of bad edits, bad contacts and incomplete payments are levels. |
| How can the baseline be checked? | [Frozen and wider trial](market.json.xz), [selected trial](chosen.json.xz), [every changed order](edits.json.xz), [baseline ledger](../v39-plan/after-v38/purchase.csv). Each pair contains full-record hashes. The control is replayed against the original records from five [inventory groups](../v38-plan/stores38.py) and three [transfer groups](../v38-plan/contrast38.py). No labels are changed. |
| Where does the decision diverge? | [59 paired routes](routes.csv), [result and ordered call trace](routes.json.xz), [20 prior path probes](locations.json.xz), [original event probes](events.json.xz). The probe columns cover calls before the first insert or final action. An uncertain probe stops the outer comparison at the first missing answer. Nested checks with probe 2 do not launch another witness search. |
| Could a simpler change suffice? | [Factorial runs and unsafe controls](matrix.json.xz), [design](matrix47.py). Compare arms within the same cases only. The principal eight configurations plus layout share 80 interventions. Broader controls have different denominators. An independent combined intervention uses 64 new cases. |
| Does the change generalize? | [New stores and test design](fresh47.py), [full fresh records](fresh.json.xz), [indistinguishable inputs](twins.csv), [repeat visits](visits.json). One paired family changes the hidden target while preserving all visible turns. Some order pairs legitimately share the same target. The tests keep the original grader's single exact winner even for a tie. |
| What did the earlier suites say? | [Historical comparisons](inherited-NGJL.json), [earlier controls](../v46/agent-tests.json), [other 65 panels](other-NGJ.json.xz), [comparison by panel](replay.csv), [verification](summary.json). The original expectations remain intact. Nine groups have a reviewed difference. The [case ledger](historical.csv) and [full comparisons](history.json.xz) distinguish new decisions from internal lookups and line changes. The observer for evidence37 still rejects a changed order on its original assertion. Keep this failure and compare the entire paired output separately. These panels overlap the intervention sets. |
| How to reproduce? | Work in a disposable private checkout at this decision commit with Python 3.12 and assertions enabled. Use the private simulator preparation command below for the dialogue groups. A fresh comparison against a later peer inventory belongs to the release. |

The [bounded comparison](bounded.json.xz) replays NGJL against every NGJ result in the 1,680 hard tasks, 880 transfer tasks, 592 new cases and 100 visits. The totals and changes tables use NGJ for these shared records. See [the cap implementation](bound47.py) and [lookup counts](probes.csv) for the distinction. The counts come from a controlled line and stubbed lookup methods. They do not predict wall time. The larger, unbounded variants are retained as counterexamples.

## Regeneration

```sh
set -e
G=forks/fork_5/analysis/v47-plan
python3 -IB "$G/verify47.py"
python3 -IB "$G/trial47.py"
python3 -IB "$G/map47.py"
python3 -IB "$G/market47.py" market NZH B
python3 -IB "$G/market47.py" chosen NGJ
python3 -IB "$G/matrix47.py"
python3 -IB "$G/fresh47.py"
python3 -IB "$G/fresh47.py" --visits
python3 -IB "$G/routes47.py"
python3 -IB "$G/exact47.py"
python3 -IB "$G/probes47.py"
python3 -IB "$G/bound47.py"
python3 -IB "$G/history47.py"
python3 -IB "$G/report47.py"
D="$(mktemp -d)/review"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$D"
for arm in NZH NGJ NGJL
do
    python3 -IB "$G/replay47.py" "$D" "$arm"
done
python3 -IB "$G/legacy47.py" NGJL --additional
python3 -IB "$G/legacy47.py" NGJL
python3 -IB "$G/verify47.py"
```

The dependency graph, CSV summaries, full before/after record hashes and original mismatch examples are part of the evidence. Use a disposable checkout for regeneration. Optional checkpoints for the two long drivers are separate from the recorded results. A static comparison and the old history are separate from the 241 ordinary groups. The release must keep the original strict comparison and additionally check each reviewed difference against its exact selected record.
