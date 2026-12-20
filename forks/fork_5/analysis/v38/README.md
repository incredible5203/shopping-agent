# fork_5 v38 · 20 December 2026

[Decision](../../update-plan-agent-v38-Codex-2026-12-20.md) · [Frozen source](../../agent_v38.py) · [Record](../../agent_v38.json) · [Stage hashes](source.json) · [Gate inputs](gate-inputs.json) · [Shared checks](gates.json) · [Independent inspection](audit.json) · [Source replay](agent-tests.json) · [Distribution replay](dist-tests.json)

Decision `920614e892f7baa3e0dd4cec5d5a37849309db73` and implementation `cc1c35c5d3d81cbb4f3925208f7e82cf80e17750` pin [XWPG](../v38-plan/summary.json) at 899,906 bytes with SHA-256 `529b4b2b1bde68e8a822f525475ec12f1f45cbcaf70f41898facc6245b883cb6`. The strict limit permits 93 additional bytes or four after the historical 89-byte comparison patch. Earlier versions through [v37](../../agent_v37.json) remain intact.

## Changes and execution

| Stage | Bytes | Effect and verification |
| --- | ---: | --- |
| X | 899,597 | Shorter equivalent literal spellings recover 265 bytes. Syntax trees and all 2,009 compiled units match v37. |
| XW | 899,593 | Check for integer zero stock before requiring a detail block in the guarded explicit seller and exact property comparison. An unavailable offer can have no details at all. |
| XWP | 899,616 | Accept multiple words in a sole-seller declaration. Preserve the suffix and full-name comparisons. Keep leading placeholder terms from establishing a seller match. |
| XWPG | 899,906 | A row with uncertain seller can be excluded when a strictly cheaper, eligible full record is available on the same requested line. The inner check cannot seek another witness. Cheaper rows from another line, ties and unresolved alternatives cannot supply this proof. |

Only [CartGate.property_conflict](../../agent_v38.py#L11257) changes semantically. [carry_out](../../agent_v38.py#L15850) checks initial coverage, [eligible_price](../../agent_v38.py#L13142) filters candidates, [reconsider_edit](../../agent_v38.py#L15676) corrects proposals and [basket_issue](../../agent_v38.py#L11296) checks the selected basket. The [entrypoint traces](../v38-plan/methods.csv) contain 285 visits in 19 of 20 cases, including bounded inner checks. The remaining partial search does not reach this method. All 1,138 functions remain reachable. The [ORO model snapshot](allowlist.json) from the [public provider endpoint](https://api.oroagents.com/v1/public/inference/models?provider=openrouter) includes all three configured models among 63 entries. Reasoning settings and the per-episode ceiling of 0.048855 are unchanged.

## Results and limitations

Across [1,680 focused histories](../v38-plan/decisions.csv) with 1,592 distinct evidence keys, correct purchases increase from 76 to 604, wrong purchases fall from 944 to 416, misses fall from 612 to 84 and justified holds rise from 48 to 576. Incompatible edits fall from 1,520 to 464 and inaccurate contacts from 1,048 to 256. [Older controls](../v38-plan/previous.csv) gain 16 purchases and 16 justified holds. No previous correct purchase or justified hold was lost on these comparisons.

The [extra page schedules](../v38-plan/contrast.csv) each gain 96 correct purchases. Correct purchases on the 240 review cases rise from 18 to 150. Sixty of these histories pay a different basket without a fresh review after the planner persists. No past review of the same purchased basket is lost on this schedule. The 320 checkout cases remain unchanged with 112 misses.

Focused requests rise from 13,196 to 16,996. There are 66 histories with at least 40 calls, up from two. Peak simulated spend increases from 0.040 to 0.042. The trial leaves 20 payments with incomplete search or stock evidence, including four accidentally correct orders. The price comparison relies on comparable single-unit prices. Exchange rates, additional fees, linked discounts and overlapping stock require separate evidence. No paid inference, submission or live race measurement took place.

## Release verification

Each physical file matched the 238 main groups and five supplements. The supplements contain 53 instrumented histories and 320 single-page, 320 two-page, 240 review and 320 checkout cases. The validator checks [89 shared-module visits](../v38-plan/data/XWPG/order38.json.xz) against isolated histories. Seven strict historical comparisons pass. The documented differences in `earlier`, `edges` and `panel` remain. All 144 tests in the four repository suites below passed.

The shared checks covered 149 peers. The independent inspection covered 545 paths and 523 distinct peers. No new normalized function or long paragraph matches appeared. The measured peak similarities against unpublished peers were 0.387019 for structure and 0.847975 for prompt shingles. Two other forks froze [numbered copies](peer-copies.json) during testing. The additional fork_2 v73 and fork_4 v58 paths each match the corresponding measured distribution and its committed build byte for byte. Including these copies brings the independent inventory to 547 paths with the same 523 distinct peers. The live check requires exact agreement for every path.

Run from the private repository at this release. The live option also checks current peers. A future peer update can change that inventory.

```sh
P=forks/fork_5/analysis/v38
python3 -IBu "$P/verify.py"
python3 -IBu "$P/verify.py" --source dist/agent.py --live
python3 -IBu "$P/verify.py" --full
python3 -IBu "$P/verify.py" --source dist/agent.py --full
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```
