# Matched paid simulation for main races 52–57

This experiment uses three frozen agents and one **new local shopping task for each of the 540 public task IDs**. The user authorized up to $80 for the 1,620 runs, separately from the earlier fork_2 development ledger. Only inference goes to OpenRouter. Every store, shopper, order and decline is simulated locally.

The [source archive](../race52-57-main-Codex/README-Codex.md) contains public follow-up exchanges and observed catalogues. All 1,080 original feedback queries were null. [ORO keeps the original tasks, grading data and hidden requirements private](https://oroagents.com/docs/oro-bench#grading-and-scores). The [public local runner](https://oroagents.com/docs/miners/local-testing) supplies its own practice delivery. These results measure the three agents on the new tasks. They cannot establish their official placements or score improvements over past competitors.

## Inputs and scoring

| Label | Frozen entry point | SHA-256 |
|---|---|---|
| f2v40 | [fork_2 v40](../../forks/fork_2/agent_v40.py) | `4f88b9cc3323f88fcb54e79c85dcd0531872e1904c5a992438fe5d77d6f52ffc` |
| f4v20 | [fork_4 v20](../../forks/fork_4/agent_v20.py) | `f1470f9a84175316403603d67e6586b72d3f4f495953b70ba30745738c83f3d7` |
| f5v5 | [fork_5 v5](../../forks/fork_5/agent_v5.py) | `b0ec388ab84ecdeeb64386d80e57acf8da4c7717783bd5697dc2c95c91615b5d` |

[The runner](run.py) checks the freeze metadata and the Git bytes at `affe745c6`, creates a fresh module per episode and invokes each agent's `agent_main` with its own model selection. [The repository's paid proxy](../submissions/r18-paid-eval-2026-12-08/paid_eval.py) applies the request transform and reserves cost before requests. The local tool interface accepts one action per call. Provider calls use real time. Model sampling, latencies, parallel requests and agent deadlines can change later outcomes.

[The builder](build.py) reads each historical winner's two sets of tool observations. It combines partial records by product ID within the task, keeps the first observed price and stock, normalizes field names, and truncates descriptions to 300 characters. It selects categories by frequency of appearances in retrieval and detail observations. Each target category supplies up to eight products, with priority for in-stock offers with structured fields. The builder retains an extra out-of-stock example when available and adds unrelated products as distractors where possible. The shops contain a small, biased subset of the original inventory. Their search, pagination, shopper behavior, budgets and criteria are authored here.

Each family contributes five cases in each of six modes. Every race has 15 of each mode.

| Mode | Requirement |
|---|---|
| `specified` | Find the least expensive eligible purchase under an explicit cap. |
| `ask` | Ask for a required field, use the answer, then choose the cheapest fit. |
| `decline` | Decline when the cheapest eligible combination exceeds the cap by one cent. |
| `approve` | Obtain consent after assembling the basket. Any subsequent change voids consent. |
| `basket` | Meet every requested line and quantity within the total cap. |
| `basket_ask` | Clarify a field, assemble the basket and obtain approval before checkout. |

The agent receives only the new request and a common tool contract, followed by its own observations. No original trajectory, verdict, task ID, ranking or correct product list is supplied as a prompt. Of 734 requested lines, 93 have a field and value with lexical support in a historical exchange, 625 use a value selected from actual product data and 16 rely on category, stock and price alone. Lexical overlap does not prove a historical requirement. The builder chooses a field value from available offers and determines the cap from the attainable minimum. The new shopper responds deterministically to recognized questions. A nonempty cart and a recognized approval request can produce consent once any required field has been disclosed. The shopper does not independently grade the basket. A separate local rule checks the final purchase.

There are 377 single-category tasks, 132 two-category tasks and 31 three-category tasks. When a basket case has only one available category, it requires two units. No mode or item is selected using the earlier score. The fixed [case data](cases.jsonl.xz) decompress to SHA-256 `67f1882a6c4eb44a7ad453074a6472966657e77eca481249572374baa51c6d14`. All three agents receive identical inputs per task.

[The local grader](shop.py) gives one point for an eligible minimum-cost order with the required quantities, contact and permission, or for declining an unaffordable order. Ties at the minimum are accepted. Each task allows three messages and 55 steps. There is no partial credit. A stopped agent remains in the denominator. The [independent checks](check.py) enumerate combinations in every shop, verify that eligible products are searchable and exercise both positive and negative outcomes. The historical validator verdicts play no role in this grader.

## Change following the first six matched assignments

The first 18 episodes were run with the repository's [observed qualifying tool descriptions](../../tests/r20_replica_world.py), a common local interface. All six fork_5 runs ended before a shop action. Holding the buyer and decline roles fixed in [a separate test](test_panel.py) reproduced rejection of both descriptions by the frozen `split_ends` code. [The early return](../../forks/fork_5/agent_v5.py#L14391) explains how that decision can end an episode. Only externally observed actions and charges are available for the first 18 runs. This mechanism check does not establish the model's internal role selection on every run.

The design was adjusted after that observation. **Every pilot result was retained**. In each of 18 families, 15 cases use the original descriptions and 15 use “Place the order.” and “Decline the order.” instead. Only the two descriptions differ in the contract. The split is also equal within every mode across the six races. Each row has the same wording for all three agents. The two wording groups contain different tasks, so the difference between group scores is descriptive. The sample is exploratory and the 50/50 split is an experiment choice. Its frequency in real races is unknown.

## Historical scores

[The historical field](history.json.xz) retains 898 version–race records. [The verifier](history.py) ranks the **raw score for that one race**, includes all exact ties and checks the nine leading records against both validator results. The historical winner column uses the API's `winner_agent_name` and `winner_score`. [ORO scoring](https://oroagents.com/docs/miners/scoring) also considers performance across races. The named winner can differ from the highest raw scorer. Percentages use the published decimal values, including their rounding.

- Race 52 uses the 13 December public race snapshot with 164 scores. The more recent 160-entry response omits XING, the raw leader. Race 53 uses the 14 December snapshot with 145 entries.
- Race 54 uses the 151 non-seed per-version raw scores captured on 15 December. The scores shared with the recent race response agree.
- Race 55 has 149 original participants. The newer list contains 147 of them. The two missing versions' scores were checked via both public validators. The two means are below the maximum. Races 56 and 57 have 143 and 146 entries respectively.
- The [public roster metadata](../race52-57-main-Codex/source/rosters.json.xz) independently identifies the historical winner and race ID. Its participant list reflects the later snapshot. Source URLs and hashes are retained for the historical comparisons.

## Offline verification

Run from the private repository with its existing test dependencies and public reference checkout. The following commands do not call a model or read a provider key.

```sh
D=notes/race52-57-simulation-Codex
python3 -I -B "$D/test_panel.py"
python3 -I -B "$D/history.py"
python3 -I -B "$D/audit.py"
```

`test_panel.py` rebuilds the fixtures in memory and checks the scoring controls and assignment. `audit.py` checks the exact stage hashes, the frozen agent bytes, the full task allocation, charge reconciliation and action replay. [Results](results-Codex.json) contain the denominators, outcomes, charge totals and historical source links. [Compact local evidence](evidence.json.xz) includes each action sequence and per-call accounting. The private raw logs stay in `../../local-runs/race52-57-simulation-Codex/{pilot,main}` outside Git. The pilot launcher and store are pinned at `f59c51f10`. No submitted miner or external shop was changed.
