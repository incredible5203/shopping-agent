# fork_5 v46 · 20 December 2026

[Version](../../agent_v46.py) · [Manifest](../../agent_v46.json) · [Decision](../../update-plan-agent-v46-Codex-2026-12-20.md) · [Study](../v46-plan/README.md) · [Source checks](source.json) · [Common build](gates.json) · [Independent inspection](audit.json)

Decision `3529165b6556e76a857205b3ce25bc27d73a1c4d` selected CREDPJHAVQ. Implementation `d41da57c3c8c71480c7e11d3d81c723ef6d1862a` is 899,356 bytes with SHA-256 `75e861e5f7ba974e1e00048bea9e7752c625e96ee88ef64b4df852a52ef9392b`. The strict 900,000-byte limit leaves 643 usable bytes or 554 after the historical 89-byte insertion. All earlier numbered files and records remain intact.

## Changes and boundaries

[Interview.hear_answer](../../agent_v46.py#L8344) handles a single delivered reply to a question about two properties of one product. It can correct the reader's sole conflicting fact only for the same property when the shopper's entire statement is supported and the catalog distinguishes both values. Existing facts, multiple readings and other owners prevent this correction. A narrow request to split or name one question may now queue one follow-up when values actually differ. An existing first-property follow-up survives when the reader explicitly reports crowding and the newly considered property is second. [next_question](../../agent_v46.py#L8232), contact limits and the existing ending reserve still control delivery.

[Runtime.note_seen](../../agent_v46.py#L2312) recognizes additional later demands to check before charging or never pay without approval. The existing procedure reserves contact, timestamps the requirement and checks a later receipt on the current basket. The demand does not grant consent. No tool schema, model, price ceiling or basket rule changes. Reducing indentation from SearchOpening up to Interview recovers 1,194 bytes with identical syntax trees and 2,029 equivalent compiled units.

## Offline verification

| Paired stress study | v45 | v46 |
|---|---:|---:|
| Product hits across 496 cases | 270 | 385 |
| Wrong orders | 186 | 63 |
| Declines | 40 | 48 |
| Open endings | 0 | 0 |

The 119 recovered hits and four losses include no new wrong order. All four losses are holds for newly required approval. The net cost of this panel is 194 additional contacts, 170 additional model calls and 858 additional steps with 8,200 fewer simulated micro-units. The core product subset costs 29,360 more micro-units. These are scripted observations. They cannot establish production savings or a race score.

Of 21,052 earlier records, 20,430 are identical and 622 change in 13 groups. Hits in the parsed panel rise from 100 to 168 of 276. All 192 alternate-need cases retain their exact records. In isolated trials the new logic changes 120/537 conflicting readings, 28/800 question states, 80/1,024 procedure states and 21/1,296 ordering conditions. The conflict, timing and depth trials respectively reach 94/96, 234/252 and 154/160 hits. These sets overlap. In the fixed two-property test with 2,998 public replies, ten queue a retry. The [paired histories](../v46-plan/twins.csv) expose the remaining uncertainty about which property matters.

[Source](agent-panels.json) and [distribution](dist-panels.json) independently reproduce 73 groups of 29,023 records each, including the 21,052 earlier records. During verification the generic loader reported 257.4 instead of 256.8 simulated seconds at timing index 5. The release replay now uses the planning simulator's clock for the four instrumented timing and interaction groups. The agent bytes and reference records are unchanged. No archived competitor was executed.

[Source regression](agent-tests.json) and [distribution regression](dist-tests.json) each cover 243 groups. These comprise 219 direct comparisons, 22 comparisons with the existing location normalization, a 32-part history and a static comparison. The strict historical exceptions `earlier`, `edges` and `panel` remain recorded. All 144 private tests passed. The three original models remain on the 63-entry [provider response](allowlist.json) from the [public endpoint](https://api.oroagents.com/v1/public/inference/models?provider=openrouter). Model selection and the 0.048855 hard spend limit are unchanged.

The shared build compared 165 files. Maximum unpublished structural and prompt Jaccards were 0.381602 and 0.814896. The separate comparison covered 561 paths and 538 distinct programs. All 1,138 definitions were reachable. There were no new function or paragraph matches, identity findings or unparsed peers. The [input hashes](gate-inputs.json) and [additional frozen copies](peer-copies.json) distinguish the inventories. Each additional numbered copy must match an already measured distribution and its Git build exactly.

## Remaining risk

Most split requests still fall outside the tested wording. Competing hidden properties, negated cancellations, prices with cents and late approvals after refresh remain open. The 1,680 hard tasks include 416 wrong purchases. No paid evaluation, submission or wallet operation was performed for v46. The [operator submission of v45](../../../../notes/submissions/fork5-v45-ridge-hot1-2026-12-20/README.md) is a separate event.

## Reproduction

Use Python 3.12 with assertions enabled in the private repository at the freeze commit. Run record regeneration in a disposable checkout. A live inventory comparison may fail after other lines advance. The candidate generator checks an isolated copy of the previous release during import.

```sh
set -e
H=forks/fork_5/analysis/v46
python3 -IB "$H/verify.py"
python3 -IB "$H/verify.py" --source dist/agent.py --live
D="$(mktemp -d)/review"
python3 -IB winners/research/race57-59-claude-review/verify.py --prepare "$D"
for file in agent.py dist/agent.py
do
    python3 -IB "$H/verify.py" --source "$file" --full
    python3 -IB "$H/panels46.py" "$file" "$D"
done
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```

To withdraw the new behavior, use the preserved [v45](../../agent_v45.py) without rewriting a numbered release.
