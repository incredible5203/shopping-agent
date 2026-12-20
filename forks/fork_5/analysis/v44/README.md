# fork_5 v44 · 20 December 2026

[Version](../../agent_v44.py) · [Manifest](../../agent_v44.json) · [Decision](../../update-plan-agent-v44-Codex-2026-12-20.md) · [Study](../v44-plan/README.md) · [Source checks](source.json) · [Common build](gates.json) · [Independent inspection](audit.json)

Decision `dcaed7013c76c6e5612ebfd4a39476156dcde853` selected QLRS. Implementation `27fab20f001dc5057537e994e8ecb9f606edebb3` has 899,038 bytes and SHA-256 `c5fa490a9e9e6ca5d97a281d9ebed4276aa4baa517087b6c7613c6fdcf15958f`. The strict 900,000-byte limit leaves 961 usable bytes or 872 after the historical 89-byte insertion. All previous releases are preserved.

## Changes and limits

[Request._state](../../agent_v44.py#L2402) initializes the new state. [Runtime.note_seen](../../agent_v44.py#L2308) reads a single delivered shopper answer from the actual message tool. A request to stop questions sets a separate flag. A request to stop all contact uses the existing contact ban. An explicit, still unanswered property on an unambiguous single item can also hold purchase. Missing information alone never creates a condition, an answer or approval.

[Runtime.act](../../agent_v44.py#L2227) checks outgoing messages. A question stop still permits a required exact current total or a recognized mandatory refusal notice. The stricter contact ban wins. [Loom.turn_open](../../agent_v44.py#L16224) and [Ending.finish](../../agent_v44.py#L14556) stop further shopping and use the refusal path when the property is unresolved. [Runtime.dispatch_issue](../../agent_v44.py#L2141) checks the hold again at payment. The layout change in Request and CatalogRows saves 2,466 bytes with equal syntax trees and 2,021 equal compiled units.

## Offline verification

| Paired stress test | v43 | v44 |
|---|---:|---:|
| Additional questions after 228 recognized replies | 212 | 0 |
| Purchases with an explicit unanswered topic in 144 cases | 120 | 0 |
| Target hits on all 488 cases | 200 | 130 |
| Wrong orders | 216 | 166 |
| Declines | 72 | 192 |
| Open endings | 0 | 0 |

All 70 lost target hits relied on a prohibited question. Of these, 52 end in refusal and 18 become wrong orders when the new hold does not apply. In total 68 previously wrong orders are prevented. All 260 controls outside the delivered stops stay identical. Across all cases steps fall by 1,288, model calls by 574 and simulated cost by 1,091,180 micro-units. See the [totals](../v44-plan/totals.csv), [paired cases](../v44-plan/decisions.csv) and [indistinguishable inputs](../v44-plan/twins.csv).

Of 11,961 previous records, 11,907 stay identical. Target hits fall from 103 to 100 in 276 recorded-requirement cases, from 323 to 317 in 670 trials with target information and from 16 to 10 on the original 96 withdrawal cases. These panels overlap. The 1,680 hard purchases retain 604 correct, 416 wrong, 576 holds and 84 misses. No recognized stop is found among 2,998 visible replies from races 57–59. These are controlled local effects. They do not measure race performance.

[Source](agent-panels.json) and [distribution](dist-panels.json) independently reproduce 55 groups of 16,659 records each. These comprise 11,961 earlier records, 488 paired orders, 512 message and state checks, 384 checks of mandatory messages, 80 repeated visits, 12 additional controls, 224 interventions and 2,998 visible replies. No archived competitor was executed.

[Source regression](agent-tests.json) and [distribution regression](dist-tests.json) each cover 243 groups. These comprise 219 direct matches, 22 comparisons with the existing location normalization, a 32-part history and a static comparison. The strict historical exceptions `earlier`, `edges` and `panel` remain recorded. All 144 private tests passed. All three models appear in the 63-entry [provider response](allowlist.json) from the [public endpoint](https://api.oroagents.com/v1/public/inference/models?provider=openrouter). Model selection and the 0.048855 hard spend limit are unchanged.

The shared build compared 162 files. Maximum unpublished structural and prompt Jaccards were 0.383417 and 0.814896. The separate comparison covered 558 paths and 535 distinct programs. All 1,138 definitions were reachable. There were no new function or paragraph matches, identity findings or unparsed peers. The [input hashes](gate-inputs.json) and [additional frozen copies](peer-copies.json) distinguish the inventories. Each additional numbered copy must match an already measured distribution and its Git build exactly.

## Remaining risk

The stop recognizer excludes compound and indirect phrasing, localized bans and many later instructions. A new demand for approval during a product conversation can still reach payment. A cancellation can still consume another question. Distinct hidden preferences can be consistent with exactly the same observations. Old cart, budget, payment and tool-mapping risks remain. No paid evaluation, public submission or wallet operation was performed.

## Reproduction

Use Python 3.12 with assertions enabled in the private repository at the freeze commit. Run record regeneration in a disposable checkout. A live inventory comparison may fail after other lines advance. The candidate generator checks an isolated copy of the previous release during import.

```sh
set -e
H=forks/fork_5/analysis/v44
python3 -IB "$H/verify.py"
python3 -IB "$H/verify.py" --source dist/agent.py --live
D="$(mktemp -d)/review"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$D"
for file in agent.py dist/agent.py
do
    python3 -IB "$H/verify.py" --source "$file" --full
    python3 -IB "$H/panels44.py" "$file" "$D"
done
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```

To withdraw the new behavior, use the preserved [v43](../../agent_v43.py) without rewriting a numbered release.
