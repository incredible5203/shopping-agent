# Race 60 evidence for the jasmine review

[한국어 분석](race60_jasmine.md) · 21 December 2026 in Berlin · [Race detail](https://api.oroagents.com/v1/public/races/05a46bda-6def-42c7-b19f-dfd7c6bbfde5) · [History](https://api.oroagents.com/v1/public/races/history?limit=10)

Suite 160, race `05a46bda-6def-42c7-b19f-dfd7c6bbfde5` ran from 2026-12-20 19:00:06 to 23:48:05 UTC. The history feed listed 130 qualifiers. The final detail contained 121 qualifiers, 121 scored versions and 121 public result inventories. The latter population defines every field denominator. The history feed supplies the top-half mean, which is null on the detail page. The 61 highest raw scores average 0.3367147541. [Elimination](https://oroagents.com/docs/miners/evaluation-lifecycle#race-candidate-rules) uses this race's raw standings. [Overall scoring](https://oroagents.com/docs/miners/scoring) uses the three-race window.

## Sources and version identity

The submitted code mapping joins local receipts and freezes to public identifiers. The public race response cannot certify the submitted bytes by itself. The reviewed versions are fixed even if the development tips have since moved.

| Public record | Local evidence | Local SHA-256 |
|---|---|---|
| [train v9](https://api.oroagents.com/v1/public/agent-versions/06b28192-064b-748c-8000-9342aec7f79c/status) | [fork_2 v81](../../../notes/submissions/fork2-v81-emerald-hot2-2026-12-20/README.md) | `638a5d367ebd9fde9faaea157508779150d3daa8a462087429cb7fc3777cbd94` |
| [jasmine v3](https://api.oroagents.com/v1/public/agent-versions/06b2818f-d1dd-796f-8000-39a04826feb4/status) | [fork_5 v45](../../../notes/submissions/fork5-v45-ridge-hot1-2026-12-20/README.md) | `530afe96f7c84ba1ff45fe0a7c2544d5e4bd7885621454a2d2611c41ba4bc971` |
| [kite v1](https://api.oroagents.com/v1/public/agent-versions/06b280a4-e8c6-7f6b-8000-13890219d62f/status) | [fork_4 v63](../../../notes/submissions/fork4-v63-ridge-hot2-2026-12-20/README.md) | `b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284` |
| [Marklatte v14](https://api.oroagents.com/v1/public/agent-versions/06b22c03-a082-7fd5-8000-7c5c8fb2e232/status) | Race winner, released observations only | No source required |

The following compressed public data can be checked without network access. The two shared files were checked object by object against the working set, including all 127 field records and 720 responses. This review reuses the tracked files from `144fd0191` to avoid duplicating them. The independent analysis treats cart snapshots inside `nozupu` and `fefobu` as visible. Treating only unwrapped top-level lists as visible leaves 31 common-validator winner orders for matching. Including wrapped lists gives 33.

| Snapshot | Contents | SHA-256 |
|---|---|---|
| [Field](../race60-Codex_train/field-Codex_train.jsonl.xz) | Detail, history, four statuses, 121 inventories from `/v1/public/agent-versions/{version}/problems?race_id={race}` | `b8a56bb500b8cae666dc27b2cdc38d58a7fe82a60a1636b74a69356030d89f63` |
| [Feedback](../race60-Codex_train/feedback-Codex_train.jsonl.xz) | 720 released responses from `/v1/public/episode-results/{episode}/feedback` | `d6a57e00275b075d41090d571ed272dbce3f92869054156535fa8f733cf8c4e3` |
| [Qualification comparison](qualification_jasmine.json.xz) | [Unfiltered jasmine inventory](https://api.oroagents.com/v1/public/agent-versions/06b2818f-d1dd-796f-8000-39a04826feb4/problems), including two qualifying runs of 30 and two race runs of 90 | `7e45137b844804bbe59cc4ea708856f59e2031ea1e2593356be56490bd999604` |

## Reproduce

From `private/oro`, using Python's standard library. The default commands read the evidence without overwriting it. The optional `--write` argument to the verifier rebuilds the two CSV tables.

```sh
D=winners/research/race60-Codex_jasmine
python3 -IB "$D/verify_jasmine.py"
python3 -IB "$D/start_jasmine.py"
```

- [verify_jasmine.py](verify_jasmine.py) joins the released `generated_results` by version, run, task, full validator key and episode ID. The 242 successful runs used six validators and contained 21,780 distinct completed results. Each version had two different validators. Every validator ran the same 90 task IDs. Reward totals reconcile with the rounded run and race scores. The four versions intersect on only one validator, `5FRa6…`. All 720 trace IDs, task IDs, worlds, rewards, lengths and outcomes reconcile. Only the CSV display abbreviates validator keys.
- [tasks_jasmine.csv](tasks_jasmine.csv) has one row per task. The field count is out of 242 and each named count out of two. `model_consensus` means that train, kite and Marklatte each used a search argument containing the world-specific ROT or LUV prefix followed by four digits on at least one run. This post hoc grouping approximates exposure to product compatibility work.
- [episodes_jasmine.csv](episodes_jasmine.csv) records actual tool names, aggregated as search, ask, add and drop counts. `notice` includes any of three public change wrappers. `refusal` records the tool receiving a direct refusal. A blank final SKU count means no fresh list after the last edit. A zero is an observed empty list. A blank winner comparison means outside the paired comparison. `detail` means every winner SKU appeared in a detailed response, `search` means all appeared in the union of search and detail but at least one lacked detail, and `missing` means at least one appeared in neither. `matched_cart` requires all SKU IDs, quantities and the total in a single observed snapshot. It cannot certify eligibility, approval or subsequent stock.
- [replies_jasmine.json](replies_jasmine.json) retains the exact 82 distinct answers and human-readable category definitions. The verifier applies the labels to 364 turns from 152 orders by the two active team versions with a pass or a process failure. A specific answer takes precedence within an episode. Remaining episodes each have a single response category. This is a retrospective text classification, not a reconstruction of any private grading rule.
- [start_jasmine.py](start_jasmine.py) checks the source digest and tests only the team's frozen v45. A stub reader supplies correct roles. A sentinel stops at the entry to `first_moves`. The ten outcomes include four pre-shopping stops and six entries, two of which still have an unresolved decline tool. The experiment establishes a possible failure mechanism under synthetic schemas. [Public feedback](https://oroagents.com/docs/oro-bench#grading-and-scores) cannot identify the deployed descriptions or model calls. No archived winner was executed.

The general archive check `python3 -IB winners/verify_archive.py` stops at its pre-existing source count assertion. The manifest contains 181 versions, while 183 directories contain source, including Curlew2 and VENUS outside the manifest. A separate read-only comparison of all 183 files with their individual metadata hashes passed. The Race 60 checks above are independent of this archive inventory mismatch.
