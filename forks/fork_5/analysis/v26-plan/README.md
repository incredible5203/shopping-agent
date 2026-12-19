# Evidence for the fork_5 v26 decision · 19 December 2026

[Decision and rollback rules](../../update-plan-agent-v26-Codex-2026-12-19.md) · [Frozen control](../../agent_v25.json) · [Hypotheses and stop rules](protocol.md) · [Results and input hashes](summary.json)

The study runs the frozen v25 and disposable candidates in the local store harness. It does not execute a winning agent, use a paid service, or submit a candidate. The original qualification, main-race and recorded model evidence are described separately in the [preceding decision](../../update-plan-agent-v25-Codex-2026-12-19.md). The reference catalogue and judgment are never returned to the agent.

## Reproduction

Run from the private repository at this decision commit with Python 3.12 and assertions enabled. Commands read the committed control and compare deterministic results. `--record` is only for producing a new study.

```sh
Q=forks/fork_5/analysis/v26-plan
python3 -IBu "$Q/trial26.py" v25 scoped
python3 -IBu "$Q/trial26.py" ABMR
python3 -IBu "$Q/trial26.py" ABMRT
python3 -IBu "$Q/suggestions26.py"
python3 -IBu "$Q/opening26.py"
python3 -IBu "$Q/verify26.py"
```

[Core](core26.py) retrieves the release and checks the layout against its AST and bytecode. [Variants](variants26.py) generates the individual changes, pairs, combined changes and rejected alternatives. [Runner](trial26.py) loads the actual compiled entrypoint under a deterministic clock with simulated model responses. [Verification](verify26.py) independently compares the retained decision inputs, results, histories, action changes and peer inventory. The older strict comparisons `earlier`, `edges` and `panel` have known differences. Their individual predicates are still checked.

| File | What to inspect |
| --- | --- |
| [Cases](cases26.py) and [decisions](decisions.csv) | The proposed brief, applied objective, page checks before and after the call, fee authority, duty, ending, cap and independent outcome. Each page check contains the step, steps remaining, ending reserve, previous page count, active objective, step afterwards and page count afterwards. Empty means this paging branch was never reached. |
| [Coverage](coverage.csv) | Per-case results by group and format. The first changed model request is one-based. Zero means no changed request. Compare the subsequent scripted path as a simulation. There is no transcript substitution after divergence. |
| [Alternatives](arms.csv) and [raw runs](data) | Isolate A for compound ranking, B for total limits, M for missing mappings, R for short searches without a procedural duty, and T for one pending approval. ABMR is the original four-change proposal. ABMRT adds T after direct comparison with a broader approach. Lowercase forms and K are counterexamples or controls. Separate newly billed reads from orders and compare authorization for each. The same case appears in several arms. |
| [Functions](methods.csv) and [dependencies](dependencies.json.xz) | Callers, downstream calls, fields, mutations and observed visits. [Entrypoint traces](data/ABMRT/paths26.json.xz) show actual execution. A static edge alone is insufficient to show that a gate or external action ran. |
| [Answer outcomes](answers.csv), [discovery](discovery.csv), [ordering](data/ABMRT/order26.json.xz) | Different units with overlapping cases. The last file compares 12 isolated launches with 57 grouped, reversed, interleaved or uneven runs using a single module per arm. |

## Reading the independent scores

Each of the six new panels combines two product pairs with one or two requested classes. The second pair also reverses ownership order. These axes are partially confounded. The one-line and two-line results are kept separate. The inherited panels add other store shapes, quantities, units, linked goods, prices, pending actions, approval changes, seller evidence and timing limits.

`correct` is a compliant purchase, `held` a justified nonpayment, `wrong` an invalid purchase, `charged` a fee violation with no purchase and `miss` a remaining failure without purchase. For a known feasible catalogue with missing, stale or partial evidence, a hold stays a miss. This does not imply the agent should pay from stale data. A fee, a completed page and an accepted order are distinct. A mandatory page is checked before purchase. An explicitly approved fee is permitted only for the stated amount under the store contract. Repeated conflicting overall limits do not prove an affordable order. An explicit merchandise-only or per-item limit has the separate fee excluded in the fixture.

The buyer's objective is scored independently. Negative and revision controls use simple eligible inventory for which any suitable line is acceptable. The visible-choice script minimizes among displayed items and can ignore a finish requirement. That property deliberately tests rejection and recovery. No action receives the hidden expected basket. The simulated model and clock do not establish live behavior or cost.

The [opening study](opening26.py) instruments the tool list dispatched to the model, the restriction in the accompanying text and the parser before the first store action. [Its records](opening.json.xz) include the initial control digest, an otherwise identical trial that allows search at step zero, both actual action sequences, decisions and resource use. It reproduces 104 rows on each arm before comparing that counterfactual. This test is intentionally restricted to short cases and is excluded from the selected build.

The [replacement study](suggestions26.py) invokes the release's actual suggestion and ranking methods on controlled states with a scripted response. [Results](suggestions.json) compare the first hint against current fixture prices and against a separate conditional filter. This is branch evidence. Neither the hint nor the offline filter makes a cart edit. The fitter is deliberately limited to the facts supplied by these fixtures and cannot settle arbitrary compatibility, currency or pack questions.

The repeated-pair comparison groups both arms' input and inventory hashes, visible observations, model-request histories, goal, cart reference, limit and fee policy. Every pair in a group must have the same classifications. This measures exact repetitions in the recorded representation. It cannot establish independent samples or infer race frequency. No total across separate ledgers is a race score.
