# Evidence for the fork_5 v34 decision · 19 December 2026

[Decision](../../update-plan-agent-v34-Codex-2026-12-19.md) · [Frozen control](../../agent_v33.json) · [Design](protocol.md) · [Checks and input hashes](summary.json)

The frozen release is v33. The study generates trial code in memory from the audited bytes. Independent store rules evaluate actual actions. Model replies are scripted on the current history. This does not predict a live race score. There was no paid evaluation, submission, practice-world run or execution of downloaded agents.

## Reproduction

Run in the private repository at the decision commit with Python 3.12 and assertions enabled. These commands check existing files without changing recorded outcomes. The working, distribution and version copy must still match. The comparison uses the release's pinned peer inventory.

```sh
P=forks/fork_5/analysis/v33
Q=forks/fork_5/analysis/v34-plan
python3 -IBu "$P/verify.py"
python3 -IBu "$Q/trial34.py" v33 scoped
python3 -IBu "$Q/trial34.py" HFUGKMJ HFUMTDJ
python3 -IBu "$Q/contrast34.py" v33 HS HF HFU HFUG HFUKMJ HFUGKMJ HFUMTDJ HFUTD HFUMT HFUMTJ
python3 -IBu "$Q/boundary34.py"
python3 -IBu "$Q/flat34.py"
python3 -IBu "$Q/evidence34.py"
python3 -IBu "$Q/verify34.py"
```

| Evidence | What it establishes |
| --- | --- |
| [Control](core34.py) · [Operations](variants34.py) · [Schedule](trial34.py) | H shares the opening condition, F ranks eligible results, U preserves unknowns, M recognizes explicit shared scope, T requires complete observations, D repeats feedback under that condition and J checks the second new item. HFUMTDJ is selected. [HFUGKMJ](data/HFUGKMJ/) is a rejected full trial. |
| [Stores](stores34.py) · [796 matched cases](decisions.csv) · [Control](data/v33/) · [Selected trial](data/HFUMTDJ/) | 788 distinct pairs. Check what the buyer requested separately from what the seller supplied. Vary inventory, order, stock, price, deadlines, wording, owners, evidence, approval and the planner's correction threshold. |
| [Coverage](coverage.csv) · [Residuals](residuals.csv) · [Alternatives](arms.csv) | 12,722 matched records in 90 panels and 24,162 trial comparisons. An index of zero indicates no detected difference in the request sequence. Otherwise the first difference is one-based. Cases overlap between schedules. |
| [Earlier 664](previous.csv) · [1,056](middle.csv) · [928](earlier.csv) · [Answers](answers.csv) · [Discovery](discovery.csv) | Check older purchases, justified holds, fees, contact quality, quantities, ownership and revisions. The older review panel and two separate planner checks recover purchases. Other changes in inherited records concern path traces and replay evidence. |
| [Extra stores](contrast34.py) · [Observation checks](boundary34.py) · [One page](flat34.py) · [7,488 comparisons](contrast.csv) · [Raw histories](cross/) | Ten alternatives on 640 separate episodes and two full alternatives on 416 varied responses and 128 one-page cases. The original `drift` label is a clean control. Only `total` in the boundary test explicitly observes a changing total. |
| [Graph](dependencies.json.xz) · [98 related entries](related.csv) · [Ten affected methods](methods.csv) · [Observed callers](data/HFUMTDJ/paths34.json.xz) | Trace static callers and shared fields alongside the methods actually reached from the entrypoint. The two added helpers have no pre-existing graph node. |
| [Instrumentation](evidence34.py) · [66 episodes](evidence.json.xz) · [Reuse](data/HFUMTDJ/order34.json.xz) | Inspect price selection, rejected proposals, dispatch, state changes and terminal outcome. Compare 16 isolated episodes with 73 shared-module visits per policy. |
| [Checks](verify34.py) · [Additional checks](supplement34.py) · [History](data/HFUMTDJ/history.json.xz) | Match all 182 previous groups to both physical v33 replays. Keep seven historical matches and three known differences. Verify model set, spend, size, peer inventory, reachability and 536 pinned inputs. |

A correct purchase requires the expected basket and process. A justified hold requires a correctly quoted negative decision or a complete no-match result with no buyer contact or purchase. Misses include lawful abstentions. Incomplete comparison, an inaccurate quote and an incompatible edit can overlap with the endpoint labels. The store's hidden eligibility is unavailable to the agent.
