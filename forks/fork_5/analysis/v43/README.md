# fork_5 v43 · 20 December 2026

[Version](../../agent_v43.py) · [Manifest](../../agent_v43.json) · [Decision](../../update-plan-agent-v43-Codex-2026-12-20.md) · [Study](../v43-plan/README.md) · [Source checks](source.json) · [Common build](gates.json) · [Independent inspection](audit.json)

Decision `59a8ba165640842ea71a596fe7f0930f2c03edd4` selected TRVJ. Implementation `fd34c1394c0b00e0118dc29513c578d4aef4f07a` has 898,095 bytes and SHA-256 `07b5236888e329824aa44dbf35a8d1e48a92f02e146497871f7448c3a3579c5b`. The strict 900,000-byte limit leaves 1,904 usable bytes or 1,815 after the historical 89-byte insertion. Earlier releases are preserved.

## Changes and limits

[Interview](../../agent_v43.py#L7784) now records which two-field message was actually delivered and ties its reply to that message. When the reading is empty or only says the question was crowded, [hear_answer](../../agent_v43.py#L8289) can recover one clearly stated property requested for the single item. It can also read several more affirmative forms after a verified follow-up. For example, “The finish must be pale oak” can settle finish without settling color. A different outstanding field can still use the existing second turn. There is no new message allowance.

The answer must name the field, match the observed catalog exactly and be unambiguous against alternatives. The rule excludes conflicting evidence, unsafe state, procedural demands, ambiguous owners and unsupported values. It cannot approve payment. [Send](../../agent_v43.py#L8535) checks the outbound context. A hearing fixture without an outbound record exposed a missing-attribute failure in a discarded draft. Both [fixtures](../v43-plan/cold.csv) pass on these bytes. The layout change in Chains and Follow saves 3,228 bytes with equal syntax trees and 2,019 equal compiled units.

## Offline verification

| Paired test | v42 | v43 | Newly correct | Lost |
|---|---:|---:|---:|---:|
| Selection from recorded requirements | 85/276 | 103/276 | 18 | 0 |
| New products including timing trials | 95/300 | 200/300 | 105 | 0 |
| Firm statements | 24/144 | 120/144 | 96 | 0 |
| Selector given the target | 323/670 | 323/670 | 0 | 0 |
| Hard purchases | 604/1,680 | 604/1,680 | 0 | 0 |

Panels overlap. [Paired totals](../v43-plan/totals.csv) and [decisions](../v43-plan/decisions.csv) separate grading from the effects of giving the selector the hidden target. The 276 cases use 66 more steps in aggregate, two fewer messages, two fewer model calls and 50 fewer simulated micro-units. The 288 probes of uncertain wording retain their full records. In 519 direct checks, 122 supported cases store the intended condition and 397 ineligible cases remain identical.

[Source](agent-panels.json) and [distribution](dist-panels.json) independently reproduce 48 groups of 11,961 records each. These include the prior 10,522 entries plus 300 product cases, 432 wording cases, 519 transitions, 96 contact withdrawals and controls, 72 repeated visits, 18 explicit action sequences and two hearing fixtures. These include multiple views of the same tasks. No archived competitor was executed.

[Source regression](agent-tests.json) and [distribution regression](dist-tests.json) each cover 243 groups. These comprise 221 direct matches, 20 comparisons with the existing location normalization, a 32-part history and a static comparison. The strict historical exceptions `earlier`, `edges` and `panel` remain recorded. All 144 private tests passed. Under the fork inference rule the original model configuration stays in place. All three models appear in the 63-entry [provider response](allowlist.json) from the [public endpoint](https://api.oroagents.com/v1/public/inference/models?provider=openrouter). The hard model spend limit remains 0.048855.

The shared build compared 160 files. Maximum unpublished structural and prompt Jaccards were 0.38433 and 0.822049. The separate comparison covered 556 paths and 534 distinct programs. All 1,138 definitions were reachable. There were no new function or paragraph matches, identity findings or unparsed peers. The [input hashes](gate-inputs.json) and [additional frozen copies](peer-copies.json) distinguish the inventories. Each additional numbered copy must match an already measured distribution and its Git build exactly.

## Remaining risk

No match was found among 68 archived disclosures following a recognizable request for one question and a repeat of the first topic. The 276-case panel still contains 173 failures without the needed disclosure, including three prohibited retries. Separate withdrawal tests expose the hazard of blocking further contact while allowing an order with unresolved requirements. All 416 wrong purchases on the hard panel remain, as do the 20 incomplete payment proofs and the ambiguous ending interfaces. There was no paid evaluation, public submission or wallet operation. The local results cannot establish race performance.

## Reproduction

Use Python 3.12 with assertions enabled in the private repository at the freeze commit. Run record regeneration in a disposable checkout. A live inventory comparison may fail after other lines advance. The candidate generator checks an isolated copy of the previous release during import.

```sh
set -e
H=forks/fork_5/analysis/v43
python3 -IB "$H/verify.py"
python3 -IB "$H/verify.py" --source dist/agent.py --live
D="$(mktemp -d)/review"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$D"
for file in agent.py dist/agent.py
do
    python3 -IB "$H/verify.py" --source "$file" --full
    python3 -IB "$H/panels43.py" "$file" "$D"
done
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```

To withdraw the new behavior, use the preserved [v42](../../agent_v42.py) without rewriting a numbered release.
