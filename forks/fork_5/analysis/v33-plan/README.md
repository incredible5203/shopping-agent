# Evidence for the fork_5 v33 decision · 19 December 2026

[Decision](../../update-plan-agent-v33-Codex-2026-12-19.md) · [Frozen control](../../agent_v32.json) · [Protocol](protocol.md) · [Checks and input hashes](summary.json)

The frozen release is v32. The study generates trial code in memory from the audited bytes. The local simulators use independent store outcomes and scripted model replies on the current history. This does not predict a live race score. There was no paid evaluation, submission, practice-world run or execution of downloaded agents.

## Reproduction

Run in the private repository at the decision commit with Python 3.12 and assertions enabled. These commands check existing files without changing recorded outcomes. The original source, distribution and version copy must still match. The historical comparison uses the release's pinned peer inventory.

```sh
P=forks/fork_5/analysis/v32
Q=forks/fork_5/analysis/v33-plan
python3 -IBu "$P/verify.py"
python3 -IBu "$Q/trial33.py" v32 scoped
python3 -IBu "$Q/trial33.py" XABCR
python3 -IBu "$Q/contrast33.py" v32 XA XB XAB XLAB XAC XBC XABC XABCR
python3 -IBu "$Q/evidence33.py"
python3 -IBu "$Q/verify33.py"
```

| Evidence | What it establishes |
| --- | --- |
| [Control and grouping](core33.py) · [Operations](variants33.py) · [Schedule](trial33.py) | X preserves the parsed tree and compiled behavior. A checks the first insertion, B guards the basket, C excludes surrounding contexts and R retains the cause of a blocked read. L, E and W widen the rule in different ways. The intermediate operations are counterfactuals. Only XABCR is selected. |
| [Stores](stores33.py) · [664 paired cases](decisions.csv) · [Control data](data/v32/) · [Selected trial](data/XABCR/) | Compare exact and ordinary property wording, intent and observation, one or two lines, mixed shelves, stock, vetoes, review and delayed fee decisions. There are 528 distinct paired evidence keys. Repeated inputs are retained to compare the independent controls. |
| [Coverage](coverage.csv) · [Residuals](residuals.csv) · [Alternatives](arms.csv) | 11,926 paired records in 86 panels, plus 16,006 comparisons on declared variants. The first changed model request is one-based. Zero means no detected difference in that request sequence. The tables also report action changes and the actual final outcome. |
| [Earlier 1,056](previous.csv) · [928](middle.csv) · [896](earlier.csv) · [Answers](answers.csv) · [Discovery](discovery.csv) | Keep prior correct purchases, holds, approvals, charges, orders, deadline behavior, the original revision expectations and earlier limitations. Six inherited sets of outcome records have different model histories. Store actions are identical there. |
| [Extra stores](contrast33.py) · [3,584 comparisons](contrast.csv) · [Raw records](cross/) | Each of eight experimental choices is compared to the same 448 controls using short or longer action budgets, unfamiliar property names, obsolete or conditional rules, hidden details and two planner responses. Distinguish an improved order from a missed order or a correct hold. |
| [Graph](dependencies.json.xz) · [73 method entries](related.csv) · [Affected functions](methods.csv) · [Observed callers](data/XABCR/paths33.json.xz) | Trace caller, downstream function and shared-field risks on the frozen release. The added helper has no pre-existing graph node. Observe all four changed functions from the entrypoint. |
| [Instrumentation](evidence33.py) · [64 episodes](evidence.json.xz) · [Reuse](data/XABCR/order33.json.xz) | A denied request is recorded separately from a dispatched step. The property path records the proposal, field terms, feedback, actual insertions, review and basket result. Repeat 16 isolated episodes in 73 visits on a shared module per policy. |
| [Verifier](verify33.py) · [Additional checks](supplement33.py) · [History](data/XABCR/history.json.xz) | Match all 173 previous group digests with both v32 files, the earlier seven strict passes and three known differences. Check the actual model set, spend ceiling, 89-byte injected comparison, candidate reachability and 307 pinned inputs. |

A correct order requires the scripted store's requested basket at its actual prices and any necessary buyer approval. A justified hold requires a matching approval question followed by a denial or cancellation. A missed order includes a lawful refusal when the required read cannot be purchased on the given authority. Unknown or charged outcomes from older tests keep their original definitions. One order can also have an incompatible edit, an inaccurate quote or an incomplete comparison. Do not sum those categories. The hidden eligibility labels in the paired missing-detail test are intentionally unavailable to the agent.
