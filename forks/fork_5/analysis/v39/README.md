# fork_5 v39 · 20 December 2026

[Decision](../../update-plan-agent-v39-Codex-2026-12-20.md) · [Replacement for the rejected prefix rule](../v39-plan/after-v38/README.md) · [Version](../../agent_v39.py) · [Record](../../agent_v39.json) · [Source checks](source.json) · [Build](gates.json) · [Independent inspection](audit.json) · [Trace](trace.json)

Decision `6693bb2855e6463dae77a71622858c8979821efd` and implementation `17b3f23bfbb18e4e8f41176709b1e88078c19755` pin K at 899,891 bytes with SHA-256 `c686c0e284d5e6ec22e0ad8b3a20d17622787b5041439a7946d5f1609f5bf152`. The strict limit leaves 108 bytes, 19 after the historical 89-byte comparison insertion. The [v38 source](../../agent_v38.py) and all preceding numbered files remain unchanged.

## Behavioral change

[Interview.next_question](../../agent_v39.py#L8174) is the only method with a changed syntax tree. The older layout reduction in [CartGate](../v39-plan/variants39.py) makes room without changing instructions. The same [models](allowlist.json) remain in use. The [public provider list](https://api.oroagents.com/v1/public/inference/models?provider=openrouter) returned 63 entries at build time. The hard model spend limit remains 0.048855.

* [ask_next](../../agent_v39.py#L8164) takes the pending follow-up or asks [lane_pick](../../agent_v39.py#L8217) for potential properties. Earlier mandatory field handling, approval and procedure reserves keep priority. The change applies only to one requested line, multiple proposed labels and one available contact out of one, with no separate twin or pending procedure.
* Match one bounded question in the shopper's request. Require a single unresolved proposed field to match exactly. Preserve the old list if another label occurs, additional instructions are suspected, the remainder has an unrecognized sentence opening, or the request is negative, conditional or ambiguous under the tested rules. This is limited English syntax. It cannot certify every request is unambiguous.
* [compose](../../agent_v39.py#L8266) receives the chosen list. The [sender](../../agent_v39.py#L8478) and [answer interpreter](../../agent_v39.py#L8282) see the same topic. No additional inference, tool, payment or retry permission was introduced. A more useful answer can lead to more product work.

[The execution log](trace.json) records 24 scripted episodes on each physical file and the v38 control. In a planter request the planner proposes color first and glaze second. V38 asks about both, gets a request for a single question and buys a 1,200-cent item with the wrong glaze. V39 asks only about glaze, receives the required matte finish and orders the correct 2,200-cent item. In the compound request and its paraphrase both labels remain. The 24 illustrative rows are drawn from the broader scope panel, with 12 correct purchases on v38 and 18 on v39.

## Verification and limits

The [shared check](gate-inputs.json) compared 153 other paths. Its worst unpublished structural and prompt Jaccards were 0.386609 and 0.839126 respectively. The [separate inventory](audit.json) covers 549 paths and 527 distinct programs, including the refreshed fork_2 distribution. All 1,138 definitions were reachable in the static graph. There were no unparsed peers, newly matching functions or paragraphs, or newly dead definitions. These are local measurements. They cannot establish the platform's acceptance. [Additional copies](peer-copies.json) are allowed only for numbered files byte-identical to an inspected distribution and its recorded build.

The [source](agent-tests.json) and [distribution](dist-tests.json) were replayed independently against the pinned K records. The 243 checks include 221 exact historical matches, 20 comparisons normalizing instrumentation locations, the 32-part history check preserving three pre-existing strict mismatches (`earlier`, `edges` and `panel`), and the static comparison. Normalization is the same as in the original decision. Each file's recorded digests must match even for normalized rows.

[Source panels](agent-panels.json) and [distribution panels](dist-panels.json) independently reproduce 925 records per file. This includes 126 scheduler decisions and repeated visits. Do not combine the counts as a representative success rate.

| Matched scripted panel | v38 | v39 |
|---|---:|---:|
| One-contact order and tolerance | 8/16 | 16/16 |
| One-contact variants | 36/81 | 57/81 |
| New products | 36/72 | 60/72 |
| Resource pressure | 0/40 | 12/40 |
| Interface transfers | 4/39 | 6/39 |
| Repeated and interleaved visits | 9/32 | 14/32 |
| Detailed scope | 192/384 | 216/384 |
| Original 23 constructed tasks in three modes | 0/69 | 0/69 |
| Approval and adverse controls | 46 and 20 cases | Same actions |

Of the 384 detailed cases, all 336 compound, corrective or paraphrased histories retain the v38 results. The 168 wrong purchases under strict recipients persist. This release also leaves the predecessor's 416 wrong orders on a separate 1,680-case seller and inventory panel. It does not expand ambiguous terminal tools, accept new approval forms, or resolve repeated answers by textual similarity. The tests use scripts, including models that can see the synthetic target. They do not measure main-race or paid performance. No paid inference or submission.

## Reproduction

Run at the release commit from the private repository with Python 3.12 and assertions enabled. [build39.py](build39.py) imports the original generator in a private snapshot with three identical copies of v38. The replay drivers feed the checked source or distribution bytes directly to the simulator. No archived winning miner is loaded. Execute regenerations in a disposable checkout. A later change in the peer inventory can invalidate the live snapshot.

```sh
H=forks/fork_5/analysis/v39
python3 -IB "$H/verify.py"
python3 -IB "$H/verify.py" --source dist/agent.py --live
D="$(mktemp -d)/review"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$D"
for file in agent.py dist/agent.py
do
    python3 -IB "$H/verify.py" --source "$file" --full || exit 1
    python3 -IB "$H/exercise39.py" "$file" --panels "$D" || exit 1
done
python3 -IB "$H/trace39.py" "$D"
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```

The four private test files passed 144 tests. To roll back, use the intact v38 artifact. Keep every frozen source and record immutable.
