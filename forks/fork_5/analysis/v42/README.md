# fork_5 v42 · 20 December 2026

[Version](../../agent_v42.py) · [Manifest](../../agent_v42.json) · [Decision](../../update-plan-agent-v42-Codex-2026-12-20.md) · [Evidence and limitations](../v42-plan/README.md) · [Source checks](source.json) · [Shared checks](gates.json) · [Independent inspection](audit.json)

Decision `29b9c1af84e87d4afea0f5d7379250f9e693b0b8` selected G. Implementation `d8a04a8c23c4105cbd6fc630ce685bc33b916e1f` is 898,746 bytes with SHA-256 `45d1de10aa3116124bc8347d03662f047979fc68079a2bd5818e4fc514299a37`. The strict 900,000-byte bound leaves room for 1,253 bytes or 1,164 after the historical 89-byte insertion. All earlier numbered files and records remain unchanged.

## Functional boundary

[Interview._state](../../agent_v42.py#L7784) clears the pending field in each episode. [Interview.send](../../agent_v42.py#L8518) pairs the second question with its answer only on a matching field and a direct string or a single string-valued value, answer or reply. [Interview.hear_answer](../../agent_v42.py#L8288) tracks the first field of an eligible two-topic split when the first reading is empty or consists solely of a crowd signal. It requires the delivered split, one item, an explicit unresolved first property, the existing contact budget and no conflicting duty.

After the single-field reply, a blank reading may be completed from a whole affirmative sentence naming that field. The value must match the observed catalog exactly, with at least two distinct values for that key and no competing case variant. A prior answer, matching obligation, withdrawal, indifference, procedural field, conflicting model evidence or unsafe order state prevents this path. The result goes through the normal fact and settlement machinery. V42 does not create contacts or confer approval through this rule. The other edits shorten indentation in Ending and Loom, saving 3,602 bytes. The layout comparison preserves the syntax tree and 2,014 compiled units.

## Verification

| Paired simulated test | v41 | v42 |
|---|---:|---:|
| Selection from stored conditions | 79/276 | 85/276 |
| Fresh gradeable cases | 56/450 | 106/450 |
| Cost and step limits | 144/252 | 180/252 |
| Empty or conflicting readings | 42/96 | 48/96 |
| Selector given the disclosed target | 323/670 | 323/670 |
| Hard purchases | 604/1,680 | 604/1,680 |

The cases overlap. [Case decisions](../v42-plan/decisions.csv) and [concrete actions](../v42-plan/paths.json.xz) distinguish the six new correct purchases from correct orders already attainable with access to the answer key. In cases 301, 304, 313, 337, 340 and 349 the final inspection follows the newly selected 2,200-cent item. Request ten is the first changed model input. The six cases cost 24 additional searches and 170 extra simulated micro-units together. No new contact or model call was needed. Of the 288 separate timing controls, 66 internal histories change and 18 take different search paths. Messages, detail reads, cart actions and final purchases there remain identical. Across 95 direct transitions the rule recovers eight verified answers without unsupported storage.

The [source](agent-panels.json) and [distribution](dist-panels.json) independently reproduce 41 groups and 10,522 records apiece. These include the prior 9,039 entries, 538 new product and answer cases including 88 ungraded probes, 252 timing cases, 96 disagreement controls, 95 dispatch transitions, 139 extra utterances, 64 repeat visits and 299 explicit action sequences. Several are nested views of the same tasks. The simulator and old cart driver have separate interpreters because they install different model proxies. No archived implementation was executed.

[Source regression](agent-tests.json) and [distribution regression](dist-tests.json) each cover 243 groups. These comprise 221 direct matches, 20 comparisons using the existing location normalization, a 32-part historical replay and a static comparison. The strict historical exceptions `earlier`, `edges` and `panel` remain recorded. All 144 private tests passed. The three configured models appear in the 63-entry [provider response](allowlist.json) captured from the [public endpoint](https://api.oroagents.com/v1/public/inference/models?provider=openrouter). The hard model spend limit remains 0.048855.

The shared build compared 158 files. Maximum unpublished structural and prompt Jaccards were 0.385042 and 0.822525. The separate comparison covered 554 paths and 532 distinct programs. All 1,138 definitions were reachable. There were no new function or paragraph matches, identity findings or unparsed peers. The [input hashes](gate-inputs.json) and [additional frozen copies](peer-copies.json) distinguish the inventories. An additional numbered path must match an already measured distribution and its Git build exactly.

## Outstanding limitations

The 276-case panel retains 18 failures after a disclosure on the initial list, plus 173 failures without disclosure. The strict sentence pattern did not match any of 68 archived disclosures following a recognizable split and first-topic retry. Genuine but indirect statements, revisions, other fields and linked conditions still need separate evidence. All 416 wrong purchases on the hard panel remain, as do the 20 incomplete payment proofs and the ambiguous ending interfaces. There was no paid evaluation, public submission or wallet operation. The local results cannot establish race performance.

## Reproduction

Use Python 3.12 with assertions enabled in the private repository at the freeze commit. Run record regeneration in a disposable checkout. A live inventory comparison may fail after other lines advance. The candidate generator checks an isolated copy of the previous release during import.

```sh
set -e
H=forks/fork_5/analysis/v42
python3 -IB "$H/verify.py"
python3 -IB "$H/verify.py" --source dist/agent.py --live
D="$(mktemp -d)/review"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$D"
for file in agent.py dist/agent.py
do
    python3 -IB "$H/verify.py" --source "$file" --full
    python3 -IB "$H/panels42.py" "$file" "$D"
done
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```

To withdraw the new behavior, use the preserved [v41](../../agent_v41.py) without rewriting a numbered release.
