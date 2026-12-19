# Evidence for the fork_5 v35 decision · 19 December 2026

[Decision](../../update-plan-agent-v35-Codex-2026-12-19.md) · [Frozen control](../../agent_v34.json) · [Design](protocol.md) · [Checks and input hashes](summary.json)

The frozen release is v34. All variants were constructed in memory from the audited source. Store rules score actual purchases separately from the model's proposals. A changed request receives a fresh scripted reply on its current history. This targeted study does not predict race performance. There was no paid inference, submission, practice-world run or execution of downloaded agents.

## Reproduction

Run in the private repository at the decision commit with Python 3.12 and assertions enabled. These commands check existing files. The working source, distribution and version copy must still match. The comparison uses the release's pinned peer inventory. The last command checks the recorded evidence independently of replaying every store.

```sh
P=forks/fork_5/analysis/v34
Q=forks/fork_5/analysis/v35-plan
python3 -IBu "$P/verify.py"
python3 -IBu "$Q/trial35.py" v34 scoped
python3 -IBu "$Q/trial35.py" HSWGCDR HSWGCDQ HSWGCDP
python3 -IBu "$Q/contrast35.py" v34 HSWGCDR HSWGCD HSWGR HSWG HSWR HB HSWGCDQ HSWGCDP
python3 -IBu "$Q/additional35.py" v34 HSWGCDR HSWGCD HR HSWGCDQ HSWGCDP
python3 -IBu "$Q/implicit35.py" v34 HSWGCDQ HSWGCDP
python3 -IBu "$Q/implicit35.py" --short v34 HSWGCDQ HSWGCDP
python3 -IBu "$Q/evidence35.py" --lexical
python3 -IBu "$Q/evidence35.py"
python3 -IBu "$Q/carry35.py"
python3 -IBu "$Q/verify35.py"
```

| Evidence | What it establishes |
| --- | --- |
| [Control](core35.py) · [Operations](variants35.py) · [Schedule](trial35.py) | H shares repeated search checks, S handles named groups, W handles exact phrases, G requires opening evidence, C and D screen collisions, P limits expansion when words are unexplained. [HSWGCDP](data/HSWGCDP/) is selected. [Early exit](data/HSWGCDR/) and [lexical guard](data/HSWGCDQ/) were rejected after full runs. |
| [Stores](stores35.py) · [1,312 cases](decisions.csv) · [Frozen observations](data/v34/) | 1,264 distinct paired records by the recorded evidence key. Of those, 296 incorrect purchases become correct and 296 misses become justified holds. The weighted schedule contains 304 of each transition. |
| [Coverage](coverage.csv) · [Residuals](residuals.csv) · [Alternatives](arms.csv) | 14,034 matched records in 94 groups and 37,906 alternative comparisons. A first difference of zero means no detected model-request change. A positive index is one-based. Counts from different schedules overlap. |
| [Earlier 796](previous.csv) · [664](middle.csv) · [1,056](earlier.csv) · [Buyer answers](answers.csv) · [Discovery](discovery.csv) | Retain earlier coverage of quantity, ownership, approval, timing, fee and revision decisions. Four earlier padded quotations improve. Earlier alternate-container schedules are also included in the alternatives. |
| [Extra catalogue and votes](contrast35.py) · [Compound orders](additional35.py) · [Declarative instructions](implicit35.py) · [9,320 comparisons](contrast.csv) · [Raw histories](cross/) | Eight alternatives on 820 catalogue and reviewer cases, five on 360 extra requirements and two on each 240-case declarative schedule. Compare outcome, actual paid item, buyer question, edits, resource use and reviewer visits. |
| [Graph](dependencies.json.xz) · [110 related entries](related.csv) · [Seven changed methods](methods.csv) · [Entrypoint visits](data/HSWGCDP/paths35.json.xz) | Separate possible callers and shared fields from observed execution. The new search helper has no prior graph node. |
| [Instrumentation](evidence35.py) · [68 selected and control episodes](evidence.json.xz) · [Earlier trial](lexical.json.xz) · [Reuse](data/HSWGCDP/order35.json.xz) | Compare internal row data, actual choices, feedback, requests, approval and settlement. Check 16 isolated tasks against 73 visits in four task orders per side. |
| [State diagnostic](carry35.py) · [Results](carry.json) | A controlled field-table comparison changes after an earlier spelling collision. This isolates an existing module-level effect in both versions. It does not show a purchase loss. |
| [Checks](verify35.py) · [Additional checks](supplement35.py) · [History](data/HSWGCDP/history.json.xz) | Pin 193 previous groups against both physical v34 replays. Preserve seven strict matches and three known differences. Verify model set, spend, size, peer inventory, reachability and 757 input hashes. |

A correct purchase requires the exact target and the required process. A justified hold requires a correctly quoted refusal or cancellation, or a complete no-match result with no buyer contact or purchase. Misses include lawful abstentions. Incompatible edits, incomplete comparison and inaccurate contacts can overlap the outcome labels. The store's hidden eligibility is unavailable to the agent.
