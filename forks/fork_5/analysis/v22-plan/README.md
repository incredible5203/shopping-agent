# Offline decision record for fork_5 v22 · 19 December 2026

[Decision and remaining work](../../update-plan-agent-v22-Codex-2026-12-19.md) · [Frozen control](../../agent_v21.json) · [Scope](protocol.md) · [Summary](summary.json) · [Call and field map](dependencies.json.xz)

The three release files stay at v21. The candidate exists as reversible transformations of a checked source string. All experiments use local drivers. A request digest describes what was asked of the scripted model. A matching digest does not establish that an external model would have answered identically. After a difference, the driver handles the new request independently. No recorded external reply is grafted onto the changed path.

## What to inspect

| Question | Evidence |
| --- | --- |
| Which calls share evidence and which of the proposed methods ran? | [v21 static dependencies](dependencies.json.xz), [reachability and comparison](data/TIFALN/compare.json.xz), [seven paired traces](data/TIFALN/witness.json.xz), [trace driver](trace22.py). Five start at the agent entrypoint. The shelf and price probes start from prepared states. |
| Where did a cart, payment, refusal, fee, step or first different request change? | [Case ledger](coverage.csv), [customer ledger](answers.csv), [grouped results](summary.json). Zero in `first_request` means no observed request difference. Blank columns denote unavailable measurements. See `data/TIFALN/full.json.xz` for complete model and action records for the older mixed panel. |
| Can a category override a stronger competing field? | [Ten alternatives](shelves22.json), [full intermediate states](shelves22.json.xz), [first choices and retained candidates](discovery.csv), [later clarifications](data/TIFALN/revision.json.xz), [overlapping evidence](data/TIFALN/overlap.json.xz). The visible and underlying labels rescore the same histories. |
| Is the chosen article really the requested one? | [Cross-shelf variants](items22.py), [controls and affected orders](items22.json.xz), [all new outcomes](data/TIFALN/articles.json.xz). The preliminary filters are tested again in complete scripted interactions. |
| Did the store charge for checking, and was the subsequent order correct? | [Reader alternatives and indistinguishable histories](reader22.json), [raw observations](reader22.json.xz), [boundary cases](data/TIFALN/surcharge.json.xz). Use `checkout` alongside `result` and `fees`. A fee can hide a correct or an incorrect payment in the single result column. |
| Can a price limit be read safely? | [Unit comparison and four label corrections](prices22.json), [actions](prices22.json.xz). Only `rescore` changes those four expectations on copies of an older control. The original expectations still participate unchanged in the strict replays. |
| Should retries stop earlier? | [Repeated proposals](reserve22.json), [notice control](notice.json), [single and repeated replacements](cross22.py), [time and order](data/TIFALN/sequence.json.xz). The 24 repeats change only how often the replacement is proposed. They share inputs with the single-proposal test. |
| What failed? | [First integrated trial](data/SIFAR/), [revised search with a remaining procedure error](data/TIFAR/), [retained scope](data/TIFALN/). `SIFAR` drops plausible unlabelled rows. Both early arms change a historical notice trace. The verifier requires the original failure in those two negative controls. |

Groups overlap. Summing rows across files would double-count tasks, intermediate observations, counterfactuals and shared controls. A held wrong basket is a safer ending and can still be an unsuccessful shopping task. An unfinished payment remains pending. Model cost is reported in simulated millionths per episode and store fees have their own fields. An unknown label carries no assertion that checkout was valid.

## Reproduce from private/oro at the decision commit

Run with Python 3.12 and assertions enabled. Check the existing evidence first. The longer commands recompute it in place in memory and compare every saved record. No network, credentials, practice execution, archive execution or submission is needed.

```sh
Q=forks/fork_5/analysis/v22-plan
python3 -IBu "$Q/verify22.py"
python3 -IBu "$Q/measure22.py" prices reserve
python3 -IBu "$Q/items22.py"
python3 -IBu "$Q/reader22.py"
python3 -IBu "$Q/shelves22.py"
python3 -IBu "$Q/trial22.py" v21 new
python3 -IBu "$Q/trial22.py" SIFAR all
python3 -IBu "$Q/trial22.py" TIFAR all
python3 -IBu "$Q/trial22.py" TIFAL all
python3 -IBu "$Q/trial22.py" TIFALN all
python3 -IBu "$Q/cross22.py" v21 two R TIFAL TIFALN
python3 -IBu "$Q/cross22.py" SIFAR TIFAR
python3 -IBu "$Q/boundaries22.py"
python3 -IBu "$Q/trace22.py" v21 SIFAR TIFAL TIFALN
python3 -IBu "$Q/verify22.py"
```

The unmodified [historical negative control](../v12/independent.py#L87) adds 89 bytes to its own disposable global-block copy. Its loader refused that copy at 900,043 bytes in [TIFAL](data/TIFAL/history.json.xz). The 899,954-byte proposed source itself loaded. A formatting pass removed two spaces around each of 807 return arrows while retaining the complete syntax tree, compiled behavior and line numbers. The final replay requires every non-identity, non-history record to match the first copy, and all 34 original independent cases to run in the full historical comparator. No prior fixture, size limit or expected outcome changed.

The historical price group is saved as `formerprices` and the new monetary conditions as `prices`. A duplicate group name during collection was detected by matching keys against the old panel. The historical group was rerun on each source, with an explicit 72-unique-name assertion added. The 66 control values come from the verified [physical v21 replay](../v21/agent-tests.json). The additional six panels and supplemental comparisons have their own baseline rows. `--record` writes evidence during collection and is deliberately absent above.
