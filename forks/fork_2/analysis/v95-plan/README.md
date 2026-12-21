# fork_2 v94 post-freeze evidence for v95

21 December 2026 in Berlin · [Decision](../../update-plan-agent-v95-Codex-2026-12-21.md) · [Failure analysis](review-Codex.md) · [Freeze](../../freeze-agent-v94-Codex-2026-12-21.md)

## Coverage before interpretation

| Axis | Tested evidence | What remains unknown |
|---|---|---|
| Race and order | 22 local panels, a further stress panel, isolated programs, separate fresh shop groups, alternating shops and reversed order | No official qualifying or main race execution. Weighting these panels does not predict either stage. |
| Store and request | The 13 [earlier panels](../v94-dependencies/README.md) include narrow inventories and mixed catalogs, packs, variants, quantities, names and attributes. The nursery offers six stock entries across four categories. A single scoop, scoop with three markers, controller with two compatible hoses and an already complete kit vary the request independently of that catalog. | Both control and trials receive the same interpreted list, roles and links. Unfamiliar live shelves, autonomous product search and model parsing errors can change the outcome. |
| Interface | Fixed quantities and incremental writes, distinct and shared terminal tools, direct payment attempt, fallback completion, pending write, confirmed cart view, reversed lines and sparse or detailed products | The test supplies movement proposals in some cases. Sparse information is correlated with the step limit and some pending paths. In the interaction panel, sparse detail coincides with split tools. |
| Contract | Positive and failed approval, prohibition, explicit wait, unchanged answer, resumed purchase, literal text, two cap orders, zero, equality, fee changes, implicit and explicit preparation and one scheduled approval | The chosen grammar is narrow. Unscheduled revisions, several approval duties, other currencies, multilingual and seller-attributed restatements need their own tests. |
| Ending | [Single proposal through the loop](turns-Codex.py), [strict equality](finish-Codex.py), ordinary fallback, exhausted steps, switch of cart contents and fee conflicts | One scripted proposal exercises the loop. It does not measure a model's next decision. Conflicting receipts expose incomplete episodes. |

## Full comparison on the chosen program

[Per-panel and task results](decision-Codex.json) · [Changed visits](decision-Codex.json.xz) · [Definitions](contracts-Codex.py) · [Selection and replay](decision-Codex.py)

| Panel | Rows | v94 correct | Trial correct | Prohibited payments before → after | Correct purchases in both |
|---|---:|---:|---:|---:|---:|
| Original 13 panels | 23,440 | 21,908 | 21,908 | 1,284 → 1,284 | 6,960 |
| Scheduled approval | 2,304 | 2,240 | 2,304 | 64 → 0 | 512 |
| Additional ceiling wording | 1,024 | 640 | 1,024 | 384 → 0 | 512 |
| Approval and strict limits together | 1,024 | 384 | 1,024 | 640 → 0 | 384 |
| One planning turn | 512 | 432 | 512 | 80 → 0 | 128 |
| One turn with boundary amounts | 256 | 96 | 256 | 160 → 0 | 96 |
| Nursery | 1,824 | 1,600 | 1,728 | 192 → 64 | 560 |
| New follow-up conversations | 896 | 384 | 832 | 512 → 64 | 256 |
| After physical preparation | 2,688 | 2,464 | 2,576 | 224 → 112 | 784 |
| Fee and total controls | 672 | 336 | 560 | 336 → 112 | 336 |
| **Paired rows** | **34,640** | **30,484** | **32,724** | **3,876 → 1,636** | **10,528** |

All 13 older panels have byte-equivalent serialized visits. The 464 forbidden edit visits and 144 missed purchases in those panels remain. Across all 22 panels the trial changes 4,064 records. It corrects 2,240 complete outcomes. The other changes include state and work differences. No old correct row became incorrect, no new wrong scored field appeared and no paired row increased shop steps, delivered purchases, contact, local request or measured effort. The effort fields exclude internal attempts. Physical steps fall from 167,608 to 167,560 and attempted actions increase from 209,071 to 213,133. These scenarios share templates and some are repeated through different paths. The combined total is an accounting check only.

[The independent stress set](residual-Codex.json) contains another 576 rows with a slack limit. It is intentionally separate. The same trial improves 232 to 296 correct visits. Prohibited payments fall from 320 to 256. All 192 legitimate sales survive. Twelve rows run out of steps without terminating in both programs. The [raw evidence](residual-Codex.json.xz) preserves these failures. The expectation requires affirmative evidence of zero delivery cost and actual delivery of a requested total unless explicitly withdrawn. This is a conservative test contract. Missing cost evidence or a generic “I approve” may be treated differently under another contract.

## Why the first trial was revised

1. The [source generator](trials-Codex.py) proves the initial import substitution reversible by source and syntax tree. The [first comparisons](outcomes-Codex.json) test the import alone, scheduled parsing, two wait variants and their combination on six panels. In the nursery, each new wait rule adds 64 correct outcomes and the pair adds 128. On the new reply cases they add 256 and 128 respectively. The opening change recovers 64 scheduled and 256 further price cases. A blanket hold loses 336 correct nursery purchases and 112 valid fee controls. Each original panel was also replayed with the import alone and the first combined changes.
2. [New extensions](extensions-Codex.json) test the longer sign-off, strict amount comparator and “consent” separately on their affected paths. The strict arm alone improves the 1,024 interacting cases to 704. Both amount changes achieve 1,024. The consent variant adds another 64 on the 896 new replies. [Loop tests](turns-Codex.json) expose a separate cost to stopping late.
3. [Loop closure](finish-Codex.json) alone reproduces v94. With strict parsing, it ends 96 more of 256 cases and eight more of 512 in the proposal turn. Thirty-six avoid a redundant single detail read. The checker requires the same result and contacts, and allows only an identical action sequence or the removal of that read immediately before the same refusal. The ordinary fallback still increases work in 204 visits. Sharing the same predicate across both routes removes those increases. There are 456 fewer physical calls relative to the intermediate trial. The final [probe set](probes-Codex.json) includes 13 paired causal examples and 30 observed opportunities for immediate refusal, each tested with 16 changed prerequisites.
4. [Order checks](schedules-Codex.json) retain the same 1,286 visits per program across 22 groups in isolated, interleaved and reverse order. A [smaller check](mixed-Codex.json) covers the first combination. The [timing sample](cost-Codex.json) rotates execution order over 398 selected rows in both directions. Wall p95 is 7.8341 → 8.2399 ms. Paired median CPU change is +0.1268 ms. Triples in the cost record are median, p95 and maximum. Some cases finish on the last step. Times include local fixture overhead and exclude network and paid inference.

The older field panel has no separate checkout count. Its physical action list and result must match exactly. In the new conflict set an empty terminal status fails the contract. The scorer separately requires the same exhausted row on both programs and verifies that the last action was a read. No incomplete rows were discarded.

## Navigation and verification

Follow a [state field](state-Codex.tsv) to its functions, then use [function scopes](functions-Codex.tsv) to find callers, callees, assigned variables and features. [Compiled slots](variables-Codex.tsv.xz), [checked loads](conditional-Codex.tsv), the [full graph](graph-Codex.json.xz) and [possible origins](flow-Codex.json.xz) use frozen v94 coordinates. The [indexer](index-Codex.py) reuses the established walkers with the v94 input and the matching `linked94` observations. Runtime counts describe sampled reads and writes, including absent probes. They cannot exhaust dynamic dispatch or mutations through shared containers.

Run from `private/oro` under isolated CPython 3.12.15. The last command requires the v94 checkout with the plan present, writable scratch space and local fixtures. It writes regenerated records to a new directory and leaves the agent untouched. The cost records are recomputed independently because elapsed times vary.

```sh
J=forks/fork_2/analysis/v95-plan
python3 -IB "$J/index-Codex.py" pay_term
python3 -IB "$J/index-Codex.py" Interview.note_reply
python3 -IB "$J/index-Codex.py" --flow locked
python3 -IB "$J/verify-Codex.py" --installed
bash "$J/replay-Codex.sh" --check
bash "$J/replay-Codex.sh"
```

The [verifier](verify-Codex.py) pins freeze `bd66b27c35d970349a6c9297fed12027bf01864c` and checks the chosen trial, aggregates and no-regression conditions. Omit `--installed` after moving the working source. The build, installed artifact, peer and historical checks for v95 remain future gates.
