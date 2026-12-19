# Follow-up experiments on frozen fork_5 v20

[Decision](../../update-plan-agent-v21-Codex-2026-12-19.md) · [Frozen control](../../agent_v20.json) · [Prior protocol](protocol.md) · [Summary](summary.json) · [Source map](dependencies.json.xz) · [Customer ledger](answers.csv) · [Store and prepared-state ledger](coverage.csv)

All tests use the exact [frozen source](../../agent_v20.py) or a reversible in-memory edit. The proposal is not a new working version. The control is tied to freeze `5fbee2708b3537244be664f4f4a0e0ad49ff10`. The earlier [54 groups](../v20/agent-tests.json) come from independent working-file and distribution runs with full equality to [the decision inputs](../v20-plan/README.md). Their records are read in place. The [new control data](data/v20) and [combined trial](data/MTFAO) are JSON compressed with XZ. No external model, archived miner or real shopping service is called.

## What was measured

| Evidence | Variables and important limits |
| --- | --- |
| [Scope and layout](gap21.py) · [trial generation](trial21.py) | The layout removes spaces after 1,654 commas in function headers and the redundant inner parentheses of 346 sole generator arguments. Compare AST, compiled instructions, exception tables and constants recursively. No behavioral gain is credited. |
| [Property isolation](mixed21.py) · [results](mixed21.json) | Whole-loop and copied first checkout states. Compare raw, narrow, approximate, qualified, negated and noisy interpretations. Product loops control proposed edits and payment. They cannot establish autonomous alternative selection. |
| [Catalogue isolation](catalog21.py) · [results](catalog21.json) | Nine arms. Prepared histories stop at intercepted calls. Brand interpretations reuse 120 of the original histories. Missing markers and suppliers have separate controls. The 96 six-stage evolutions are paired by page and never pooled with checkout success. |
| [Reservation isolation](locks21.py) · [results](locks21.json) | Ten arms including unchanged layout, strict, observed, earlier reads and stale protection. Negative controls use specified subsets. The 504 ordinary and 24 adverse cases include a strict comparison on hidden twin histories. |
| [Fees](fee21.py) · [conditions](conditional21.py) · [alternative comparisons](ablate21.py) | [Fee summary](fee21.json), [all fee responses](fee21.json.xz), [condition summary](condition21.json) and [all answer responses](condition21.json.xz). The per-use charge verdict is a simulator label. Condition labels ending in `/0` have no approval duty. `/1` requires an approval. |
| [Crossed fees and reservations](contact21.py) · [action limits](pressure21.py) | Contact combines three tool descriptions, three interfaces, three policies and three price/stock outcomes. Pressure crosses four limits, two families, two shelf combinations and four order shapes. Each panel uses a separate model driver with fixed proposals. |
| [Ordering and traces](sequence21.py) | Compare each scheduled record with an independent fresh module. The 20 tasks cover four stores, four product histories, four changed offers, four fees and four reservation outcomes. The [eight trace pairs](data/MTFAO/events.json.xz) must equal their untraced runs, with observed calls in all ten changed functions. |
| [Aggregate checks](verify21.py) | Check identity, release and trial hashes, negative controls, resource limits, typed outcomes, affected groups, unchanged controls, new matches, readiness and history. Unchanged call paths can have different source coordinates after an edit. Only coordinates are ignored when comparing the corresponding event maps. |

The customer ledger contains 1,298 outcomes. The store ledger contains 2,882 comparisons, including alternative labels, repeated formats and overlapping controls. Do not sum those rows to estimate an independent success rate. `correct` normally marks a supported purchase and `held` a justified stop, including an intercepted hold. In the answer panels `correct` includes required refusals. `miss` denotes an expected purchase that did not occur. A pending action is still unresolved. A charge label takes precedence over the purchase verdict. Six crossed fee rows already had a wrong payment and a paid lookup on v20. The proposal removes only the lookup in those rows. The paired raw records retain both events.

`actions_changed` compares actual actions or the intercepted dispatch result. `first_request` counts from one at the first changed model request or extra request. Zero means no measured change or no model in a prepared state. The drivers generate subsequent scripted responses independently. No paid response is assigned to a changed request. The simulated debit is measured in millionths and has a ceiling of 48,855 per episode. The same-shelf and mixed-shelf scripts can consume different numbers of requests even with the same number of store actions. The [full case data](data/MTFAO) carry step sequences and applicable state. Older mixed cases use the compact records and first-request offsets in [the isolated study](mixed21.json).

## Reproduction

Run in the private repository at the decision commit, with the working and distribution files still equal to v20. All commands below compare with saved expectations. The first two check the release and the decision. The remaining commands recompute the full trial and the component studies. The full historical comparison has inherited strict mismatches documented in the decision. Its expected mapping is checked by the verifier.

```sh
P=forks/fork_5/analysis/v21-plan
python3 -IBu forks/fork_5/analysis/v20/verify.py
python3 -IBu "$P/verify21.py"
python3 -IBu "$P/trial21.py" v20 condition cost owners inventory locks stresslocks suppliers placeholders
python3 -IBu "$P/trial21.py" MTFAO all
python3 -IBu "$P/sequence21.py" v20 MTFAO
python3 -IBu "$P/contact21.py" v20 MTFAO
python3 -IBu "$P/pressure21.py" v20 MTFAO
python3 -IBu "$P/catalog21.py"
python3 -IBu "$P/mixed21.py"
python3 -IBu "$P/locks21.py"
python3 -IBu "$P/ablate21.py" fee condition
```

The aggregation checks source and result hashes against the [pinned inventory](../v20/audit.json). Another fork may have advanced since the freeze. A future release needs a fresh live audit. The [v20 verification instructions](../v20/README.md) include private tests and physical replays.
