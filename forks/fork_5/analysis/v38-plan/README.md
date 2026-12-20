# Evidence for the fork_5 v38 decision · 20 December 2026

[Decision](../../update-plan-agent-v38-Codex-2026-12-20.md) · [Frozen control](../../agent_v37.json) · [Release verification](../v37/README.md) · [Coverage design](protocol.md) · [Checks and input hashes](summary.json)

The frozen release is v37. The study generates candidate source in memory. All catalogues, models, reviews, customer answers, store results and costs are scripted. Model replies follow the changed history. Private targets are for scoring only. Multiple schedules share cases. Results do not predict live eligibility, race score or inference costs. No paid calls, submissions or practice-world runs were made.

## Reproduction

Use the private repository root at this decision. The commands compare against existing records without writing them. The distribution replay below also ran successfully in one uninterrupted pass after the freeze, matching all 231 groups. The [original release record](../v37/dist-resume.json) preserves the earlier interruption and resumption.

```sh
P=forks/fork_5/analysis/v37
Q=forks/fork_5/analysis/v38-plan
python3 -IBu "$P/verify.py"
python3 -IBu "$P/verify.py" --source dist/agent.py --full
python3 -IBu "$Q/trial38.py" v37 scoped
python3 -IBu "$Q/trial38.py" XWPG
python3 -IBu "$Q/contrast38.py"
python3 -IBu "$Q/evidence38.py"
python3 -IBu "$Q/verify38.py"
```

| Evidence | Contents |
| --- | --- |
| [Control and equivalent layout](core38.py) · [Alternatives](variants38.py) · [Schedule](trial38.py) | X checks literal equivalence. W handles zero stock before the detail block, P checks sole merchant names, G checks the eligibility of a cheaper offer. [XWPG](data/XWPG/) has 238 group records, including 231 earlier groups. The inherited trace driver now compares the instrumented run to a fresh uninstrumented run of the same candidate. [Retained checks](verify38.py) compare both against the original frozen outcomes. |
| [New store drivers](stores38.py) · [Control](data/v37/) · [1,680 paired cases](decisions.csv) | Vary availability, owner, price, spelling, delay, buyer answer, category, request lines and step reserve. There are 1,592 distinct keys over both histories and their targets. Keys do not identify independent worlds. |
| [18,362 paired rows](coverage.csv) · [107 groups](residuals.csv) · [26,410 alternative comparisons](arms.csv) | Inspect outcome, actual order, contact, first changed model request, fees and terminal decisions. Request indices start at one. Zero denotes no observed change. Each panel keeps its own definition of failure. |
| [Previous 1,336](previous.csv) · [Middle 1,312](middle.csv) · [Earlier 1,312](earlier.csv) · [1,298 buyer answers](answers.csv) · [1,344 discovery records](discovery.csv) | Among older outcomes only `facts37/early` changes. Test ordering by comparing 20 isolated cases with 89 visits to a shared module [in four schedules](data/XWPG/order38.json.xz). |
| [Crossovers](contrast38.py) · [4,240 comparisons](contrast.csv) · [18 full records](cross/) · [Failure checks](supplement38.py) | Compare extra one-page and two-page layouts, a separate reviewer and the effect of seller spelling on termination. Count lost purchases, changed wrong IDs and skipped same-basket reviews. Require unsafe alternatives to fail the intended checks. |
| [Collector](evidence38.py) · [106 instrumented episodes](evidence.json.xz) · [20 entrypoint traces](data/XWPG/paths38.json.xz) | 53 cases per arm, including the independent checkout crossover. Full episodes must match their uninstrumented outcomes. Bulk leaf lookups iterate unordered sets. For comparison, sort only adjacent runs of at least six stock, price or line lookups at the same step. Keep all arguments, counts, answers and intervening decision order. Both original trace sets matched after this normalization and two fresh processes reproduced them. |
| [Complete graph](dependencies.json.xz) · [124 related entries](related.csv) · [Changed method](methods.csv) | The static graph uses frozen v37 line numbers. The observed paths also show the bounded inner probe. Nineteen reach the changed method. The remaining partial search is a negative control. |

The summary pins 329 inputs and excludes itself and this guide. It also checks the added fork_4 v57 copy against the distribution already in the comparison. Refresh live peer and model inventories at implementation. Seven strict historical comparisons pass. The previously documented differences in `earlier`, `edges` and `panel` remain.
