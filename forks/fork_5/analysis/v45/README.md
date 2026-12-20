# fork_5 v45 · 20 December 2026

[Version](../../agent_v45.py) · [Manifest](../../agent_v45.json) · [Decision](../../update-plan-agent-v45-Codex-2026-12-20.md) · [Study](../v45-plan/README.md) · [Source checks](source.json) · [Common build](gates.json) · [Independent inspection](audit.json)

Decision `5512fc42cfe5b6618f7868855e1dbcfb4fc993b1` selected AGSCRTVN. Implementation `176afd994774c87a8b17c60d866bb7155c3489f0` is 897,264 bytes with SHA-256 `530afe96f7c84ba1ff45fe0a7c2544d5e4bd7885621454a2d2611c41ba4bc971`. The strict 900,000-byte limit leaves 2,735 usable bytes or 2,646 after the historical 89-byte insertion. Earlier releases are preserved.

## Changes and boundaries

[Runtime.note_seen](../../agent_v45.py#L2312) inspects a single delivered reply from the shopper message tool. A later unambiguous demand for approval activates a procedure through [Request.explicit_duties](../../agent_v45.py#L2513) and [keep_messages](../../agent_v45.py#L2610). It registers the step even when an identical approval duty already exists. This prevents a message from authorizing itself or reviving an earlier permission. With only one future contact and a mandatory unresolved property, the existing single-owner check can hold the order. [Request._state](../../agent_v45.py#L2421) initializes the new state separately for every episode.

[CartGate.order_signature](../../agent_v45.py#L11597) binds the demand to the observed cart rows and the request step. [keep_receipt](../../agent_v45.py#L11779) checks a later, explicit grant after a single question with a current price and uppercase three-letter unit. [Runtime.dispatch_issue](../../agent_v45.py#L2141) rechecks the supporting receipt at payment, including after any refresh. Direct cancellation stops further questions and purchases. A final question prohibition still permits narrowly required notices. The general procedure for previously stated approval requirements is preserved. The layout adjustment in SearchStore through SearchHunt saves 4,378 bytes with equal syntax trees and 2,026 equivalent compiled units.

## Offline verification

| Paired stress study | v44 | v45 |
|---|---:|---:|
| Purchases without the newly demanded approval | 128 | 0 |
| Purchases after direct cancellation | 12 | 0 |
| Additional questions after the tested stops or cancellations | 100 | 0 |
| Product hits across 480 cases | 188 | 92 |
| Wrong orders | 184 | 84 |
| Declines | 108 | 304 |
| Open endings | 0 | 0 |

All 96 lost product hits involved an unapproved order (68), cancellation (8) or prohibited question (20). The other 100 prevented orders previously missed the target. All 176 continuing purchases retain their contents and price. All 200 cases outside the trigger or without a delivered reply retain their trajectories. Overall there are 204 fewer messages, 628 fewer model calls, 1,557 fewer steps and 1,355,450 fewer simulated micro-units. Some approval paths increase cost. The [paired tables](../v45-plan/formats.csv) and [transaction traces](../v45-plan/decisions.csv) separate the effects.

Of 16,659 earlier records, 16,515 are identical. In the 488 old order cases 32 change, with hits falling from 130 to 118. In 224 diagnostic interventions 112 change, with hits falling from 24 to 12. The two sets overlap the stress study. No public race outcome can be inferred. Among 2,998 visible replies from races 57–59 the late instruction rule never activates.

[Source](agent-panels.json) and [distribution](dist-panels.json) independently reproduce 62 groups of 21,052 records each. These include the earlier 16,659 plus 480 paired orders, 576 delivery states, 135 receipt trials, 20 revisions, 120 repeated visits, 64 scripted approval sequences and 2,998 archived reply observations. No archived competitor was executed. The 135 receipt trials allow all 21 narrowly supported grants and block the other 114. Only two of 64 controlled gate paths proceed. The model proposals and shopper responses are scripted.

[Source regression](agent-tests.json) and [distribution regression](dist-tests.json) each cover 243 groups. These comprise 219 direct comparisons, 22 comparisons with the existing location normalization, a 32-part history and a static comparison. The strict historical exceptions `earlier`, `edges` and `panel` remain recorded. All 144 private tests passed. The three original models remain on the 63-entry [provider response](allowlist.json) from the [public endpoint](https://api.oroagents.com/v1/public/inference/models?provider=openrouter). Model selection and the 0.048855 hard spend limit are unchanged.

The shared build compared 163 files. Maximum unpublished structural and prompt Jaccards were 0.382746 and 0.814896. The separate comparison covered 559 paths and 536 distinct programs. All 1,138 definitions were reachable. There were no new function or paragraph matches, identity findings or unparsed peers. The [input hashes](gate-inputs.json) and [additional frozen copies](peer-copies.json) distinguish the inventories. Each additional numbered copy must match an already measured distribution and its Git build exactly.

## Remaining risk

The late grant rule excludes cents and declines after an intervening refresh even with unchanged terms. Compound approval demands and negated cancellations are still poorly handled. An explicit property requested second can be retired or misread. The 1,680 hard tasks still include 416 wrong purchases. No paid evaluation, public submission or wallet operation was performed.

## Reproduction

Use Python 3.12 with assertions enabled in the private repository at the freeze commit. Run record regeneration in a disposable checkout. A live inventory comparison may fail after other lines advance. The candidate generator checks an isolated copy of the previous release during import.

```sh
set -e
H=forks/fork_5/analysis/v45
python3 -IB "$H/verify.py"
python3 -IB "$H/verify.py" --source dist/agent.py --live
D="$(mktemp -d)/review"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$D"
for file in agent.py dist/agent.py
do
    python3 -IB "$H/verify.py" --source "$file" --full
    python3 -IB "$H/panels45.py" "$file" "$D"
done
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```

To withdraw the new behavior, use the preserved [v44](../../agent_v44.py) without rewriting a numbered release.
