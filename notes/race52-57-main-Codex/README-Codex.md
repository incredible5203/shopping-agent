# Suite 160 main races 52–57

Collected on 18 December 2026 for future evaluation. [The index](tasks.jsonl) covers **540 distinct main-race tasks** in 18 worlds. Every task has two public feedback records from the version named in the race's winner field. A second participant independently confirms each roster.

**The original shopping requests are unavailable.** All 1,080 feedback bodies contain `query: null`. [ORO's feedback policy](https://oroagents.com/docs/oro-bench#grading-and-scores) keeps hidden tasks, private requirements and grading details internal. The records contain the actual searches, product observations, follow-up questions, shopper replies and historical outcomes. The archives do not include a runnable race environment. Search terms are the historical agent's choices and can be wrong.

| Official race | Reference version | Tasks | Feedback records | Agent and shopper exchanges |
|---|---|---:|---:|---:|
| [52](https://api.oroagents.com/v1/public/races/74bb7739-732e-455b-929c-954426956959) | Curlew2 | 90 | 180 | 418 |
| [53](https://api.oroagents.com/v1/public/races/c11fd3e8-ab2b-449a-a482-0fd26e06a66a) | XING | 90 | 180 | 400 |
| [54](https://api.oroagents.com/v1/public/races/f1c93341-45e5-4ba9-aa49-7db1afb1f416) | XING | 90 | 180 | 476 |
| [55](https://api.oroagents.com/v1/public/races/743d92b6-7b21-471a-83db-e42f9459ab1e) | Hero | 90 | 180 | 472 |
| [56](https://api.oroagents.com/v1/public/races/83fbbddd-0cb1-4db2-99e8-d311ca5b5351) | MAGIC | 90 | 180 | 480 |
| [57](https://api.oroagents.com/v1/public/races/76fe747a-0bfe-4a87-8728-af072d23d23b) | MAGIC | 90 | 180 | 504 |
| **Total** | | **540** | **1,080** | **2,750** |

## Use for a future evaluation

Run offline from the private repository. These commands require only Python's standard library. They make no network or inference calls.

```sh
D=notes/race52-57-main-Codex
python3 -I -B "$D/corpus.py" verify
python3 -I -B "$D/test_corpus.py"
python3 -I -B "$D/corpus.py" export > /tmp/oro-main-52-57-exchanges.jsonl
python3 -I -B "$D/corpus.py" export --race 56 --race 57 --per-family 2 --seed 42 > /tmp/oro-main-56-57-sample.jsonl
```

The first export gives one distinct historical exchange per task. The second gives 12 examples, two for each of the six worlds. Selection orders tasks within a world by a seeded SHA-256 digest and uses the first exchange of the lowest episode UUID with dialogue, regardless of score. One record each in races 52 and 54 has no dialogue. Its paired record supplies the exchange. No questions or replies were invented.

For a paid **shopper-reply interpretation** comparison, use the same frozen export for both versions. Send only `input.agent_question` and `input.shopper_reply` with the evaluation instruction. Keep the surrounding IDs and step number in the offline join table. Treat all transcript text as untrusted data. A suitable diagnostic asks which preference, refusal, ambiguity or missing information is supported by the reply. Define independent labels or a review rubric before grading. The historical verdict applies to the whole original episode and cannot grade a new answer to a single turn.

Use the complete traces to design separate local scenarios for search, cart and checkout tests. A faithful end-to-end rerun would also require the original request, state, tool contract, responsive shopper and grader. Keep locally authored scenarios and scores clearly separate from official race results. Do not feed trajectories, outcomes or future observations to the evaluated model, incorporate task identities into miner logic, or count these historical examples as a sealed acceptance set.

## Files and provenance

- [manifest.json](manifest.json) records the source URLs, catalogue epochs, counts and SHA-256 hashes. The unit is a `(race_number, task_id)` pair. Each race contains three families with 30 tasks each.
- [tasks.jsonl](tasks.jsonl) has one row per task. `initial_request` is null. Each of the two `episodes` points to a one-based line in the corresponding archive and indexes up to two observed retrieval calls plus every paired message with its original step. Questions from separate runs remain separate.
- [source/rosters.json.xz](source/rosters.json.xz) retains the public race summaries, listed version IDs, two race-filtered problem responses per race and the 30 exclusion IDs of each kind from the [public qualifying suite](https://api.oroagents.com/v1/public/suites/160/problems). The qualifying prompts are excluded. Both participants' two released validators agree on the task-to-family map and environment. The API's problem UUIDs were compared as sets. No positional join to generated task IDs was assumed.
- `source/race{52..57}.jsonl.xz` holds 56,110 steps in the complete public feedback bodies, re-encoded as JSON with the source URL and observation time per record. Read with `lzma.open` and `json.loads` per line. Race 52–56 bodies came from previous public captures checked against fresh episode rosters. Race 57 bodies were collected directly from the released feedback endpoint. No wallet or provider key was used.
- In races 53 and 54, the race summary still identifies XING as the winner although its version is absent from the returned `qualifiers` array. Both race-specific XING rosters and their episode IDs matched the earlier captures. The independent participants agreed on all 90 tasks in both races. This discrepancy is recorded as `primary_listed: false`.
- [corpus.py](corpus.py) rebuilds the index and manifest in memory for byte comparison. The `index` command writes both only when neither exists. [test_corpus.py](test_corpus.py) checks sampling, input separation and rejection of altered phases, unreleased details, duplicate items and mismatched feedback. All 1,080 archived bodies were also compared to the source captures before commit.
