# fork_5 · Evidence for the v46 decision

20 December 2026 · [Decision](../../update-plan-agent-v46-Codex-2026-12-20.md) · [Frozen control](../../agent_v45.py) · [Release verification](../v45/README.md) · [Study hashes](summary.json)

The study compares changes in memory. Production, distribution and the numbered release remain byte-identical v45. No paid calls, submission, private contest feedback or competitor execution are involved. Each controlled model sees the request built from the current state. Its answers follow a script, so neither the costs nor the outcome frequencies predict race performance.

## What to inspect

| Question | Data and checks |
|---|---|
| Which functions consume each decision? | [Function map](related.csv), [all definitions and state references](dependencies.json.xz), [generator](map46.py). Calls resolved statically are leads. Follow the actual tool sequences for each failure. |
| Which combinations help? | [Source transformations](trial46.py), [candidate hashes](sizes.json), [all 37 totals](totals.csv), [separate formats](breakdown.csv), [changed cases](changes.csv), [residuals](residual.csv), [complete order records](orders.json.xz). The tool sequence is hashed again and compared with each order or decline. Amounts distinguish the two admissible targets by construction. |
| Which reading may be replaced? | [State counts](controls.csv), [inputs and transitions](evidence.csv), [raw states](states.json.xz), [public conditions](terms.json.xz). The ledger contains every selected comparison plus unexpected changes from other arms. The request trials inject observations into real send and hearing methods. The authority trials isolate the later instruction and terminal dispatch. |
| What if only one value has been seen? | [Prior conflict and timing trials](contrast.csv), [all records](contrast.json.xz), [visible values and choices](limited.csv), [depth effects](depth.csv). The 96 conflict trials are included in the 160 depth trials and in the historical replay. |
| Can two identical conversations require different choices? | [Paired histories](twins.csv), [full results](twins.json.xz). Each pair shares the same initial query, observed actions and replies through the first question, model request hashes through the first reading and state after hearing. The private rule and the answer to a later question may differ. The `keep` intervention is checked against the exact selected program hash. |
| Are earlier successes preserved? | [All replay groups](replay.csv), [each change by hash](differences.csv), [order effects](effects.csv), [other transitions](trace.csv), [older cue labels](ambiguous.csv), [the 176 earlier misses](questions.csv). Each changed record has the same ID as in its original group. IDs for lists start at zero. Diagnostic rows with `scored=0` stay outside scored totals. Repeated interventions and overlapping panels must never be added as independent wins. |
| Which store problems remain? | [Basket slices](basket.csv), [individual earlier attempts](../v39-plan/after-v38/purchase.csv), [original interface controls](../v39-plan/stores.csv). Basket groups are compared against the pinned replay digests. The linked ledger contains the earlier causal annotations. |
| Do different wordings mean the same thing? | [Visible text test](visible.csv), [by race, world and reply category](coverage.csv), [matched questions](pairs.csv). Every archived text is placed into a fixed fabric/color question with an empty interpretation, in both orders. An activation denotes a queued retry. It is not a judgment of the original contestant's next action. Matched pairs use the first play of the same visible question in a task. A shared response class does not establish equal values or consent. |
| What about carryover and older releases? | [Visit order](visits.json), [candidate regressions](inherited-CREDPJHAVQ.json), [v45 controls](../v45/agent-tests.json). The same module runs 24 isolated cases in forward, reverse, alternating and repeated-prefix orders for 120 visits per program. None of the original history tests were edited. |

## Regeneration

Use the decision commit in a disposable private checkout with Python 3.12 and assertions enabled. Start at the private repository root. The first two commands below read the stored evidence. The rest regenerate it. The prepared review provides the existing offline simulator and public observations. The program under test comes from `trial46.py`.

```sh
set -e
P=forks/fork_5/analysis/v46-plan
python3 -IB forks/fork_5/analysis/v45/verify.py
python3 -IB "$P/verify46.py"
D="$(mktemp -d)/review"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$D"
python3 -IB "$P/trial46.py" --record
python3 -IB "$P/map46.py"
python3 -IB "$P/orders46.py" "$D"
python3 -IB "$P/orders46.py" "$D" B CREDPJHAVQ
python3 -IB "$P/cases46.py"
python3 -IB "$P/cases46.py" B CREDPJHAVQ
python3 -IB "$P/terms46.py" --record
python3 -IB "$P/contrast46.py" "$D"
python3 -IB "$P/limited46.py" "$D" --record
python3 -IB "$P/twins46.py" "$D" --record
python3 -IB "$P/visible46.py" "$D"
for arm in CREDP CREDPJ CREDPJH CREDPJHA CREDPJHAV CREDPJHAVQ
do
    python3 -IB "$P/replay46.py" "$D" "$arm"
done
python3 -IB "$P/legacy46.py" CREDPJHAVQ
python3 -IB "$P/verify46.py" --record
python3 -IB "$P/verify46.py"
```

Long simulations can start against the already verified working and distribution bytes. Each arm can run independently. The final checks pin the freeze, build, source, full variant set and evidence. The split legacy runner accepts ordinary groups only with the same base and candidate digests. It then executes the unmodified history and source comparison against the numbered release. The original strict history discrepancies remain visible. Review [the plan](../../update-plan-agent-v46-Codex-2026-12-20.md) before interpreting raw product matches as permissible orders.
