# fork_5 v37 · 20 December 2026

[Decision](../../update-plan-agent-v37-Codex-2026-12-20.md) · [Frozen source](../../agent_v37.py) · [Record](../../agent_v37.json) · [Stage hashes](source.json) · [Gate inputs](gate-inputs.json) · [Shared checks](gates.json) · [Independent inspection](audit.json) · [Source replay](agent-tests.json) · [Distribution replay](dist-tests.json)

Decision `6b45e9c06bfa3796225a7a991fc37cef56f9b587` and implementation `e37bfe53a2b8d0566cb2bcbe434c6abed8d9386e` pin [XPSO](../v37-plan/summary.json) at 899,862 bytes with SHA-256 `805c0242d4a8e684759dc4cb54270c25b4ef04ff46669eb06903eb23e91f5f23`. The strict limit permits 137 additional bytes, 48 with the historical 89-byte comparison patch. Preserve all earlier numbered versions, including [v36](../../agent_v36.json).

## Changes and execution

| Stage | Bytes | Effect and verification |
| --- | ---: | --- |
| X | 899,650 | Remove redundant raw markers on escape-free literals. The original and transformed syntax trees and all 2,009 compiled units agree. |
| XP | 899,706 | [property_conflict](../../agent_v37.py#L11257) accepts a direct sole seller declaration with one alphabetic name inside the existing literal request checks. |
| XPS | 899,765 | An imperative request naming a store or seller may contain more than one word. Require the remaining words after the first to agree across the relevant seller fields, then compare the entire name. Unmatched suffixes and competing roles stay unresolved. |
| XPSO | 899,862 | Ignore a zero-stock row in this comparison after the existing detail shape and owner checks. Only integer zero qualifies. Other stock representations and absent detail blocks remain separate questions. |

[Four observed callers](../v37-plan/methods.csv) use the changed method. [carry_out](../../agent_v37.py#L15850) checks complete opening results. [eligible_price](../../agent_v37.py#L13142) filters candidates, [reconsider_edit](../../agent_v37.py#L15676) corrects proposals and [basket_issue](../../agent_v37.py#L11296) checks the basket. The 16 sampled entrypoint paths contain 165 visits in 15 cases. One partial two-line search never reaches the method. All 1,138 functions remain reachable. No model or spending limit changed. The [public provider snapshot](allowlist.json) from [ORO](https://api.oroagents.com/v1/public/inference/models?provider=openrouter) contains all three models among 63 entries. Inherited low reasoning effort where applicable and the hard limit of 0.048855 remain.

## Results and limitations

Across [1,336 focused episodes](../v37-plan/decisions.csv) with 1,224 distinct evidence keys, correct purchases rise from 96 to 248, wrong orders fall from 744 to 592, misses fall from 440 to 288 and justified holds rise from 56 to 208. Incompatible edits fall from 1,168 to 864 and inaccurate contacts from 796 to 568. Model calls rise from 10,356 to 12,136. Peak simulated spend increases from 0.039 to 0.042. The 16 unsupported payments on incomplete pages persist. On the [earlier controls](../v37-plan/previous.csv), eight wrong purchases become correct and eight become missed orders with the correct cart. Additional one-page and two-page schedules each gain 28 correct purchases. Correct purchases in the independent 240 reviewer cases rise from 44 to 132. Forty reviews of different earlier carts are no longer requested. No review of the same purchased basket is lost on that schedule.

The first distribution process ended with status 143 before writing its aggregate report. The parent had received 219 [completion receipts](dist-resume.json). [The worker](exercise37.py) compares the full result with the pinned expectation and rereads the physical source before returning each receipt. [The resumption](resume37.py) rechecked the file, ran the 12 missing groups, checked every earlier receipt against the pinned full digest and reconstructed the distribution ledger. The two complete ledgers must agree exactly. A fresh standalone replay does not require the interrupted process or its log.

Both physical replays cover 225 main groups and six supplements. The supplements contain 42 instrumented histories and 320 single-page, 320 two-page, 240 review, 256 hidden and stock, and 100 delayed review cases. Seven strict historical comparisons match. The existing differences in `earlier`, `edges` and `panel` remain documented. All 144 repository tests passed. These offline simulations do not predict live costs, eligibility or competition scores. No paid inference or submission took place.

The shared comparison covers 147 peers. The independent inspection covered 543 paths and 521 distinct peers. A concurrent fork_2 v72 freeze added [one numbered copy](peer-copies.json) with exactly the bytes and digest of its previously inspected distribution. Its path is included in the comparison record and the live inventory check, bringing the totals to 544 paths and 521 distinct peers. No shared path differs between the two inventories. No new normalized function or long paragraph matches appeared. The measured peak similarities against unpublished peers are 0.387177 for structure and 0.847975 for prompt shingles. Live peer versions may advance independently after the build.

Run from the private repository at the release. The live option also checks current peers. A future peer update can change that comparison.

```sh
P=forks/fork_5/analysis/v37
python3 -IBu "$P/verify.py"
python3 -IBu "$P/verify.py" --source dist/agent.py --live
python3 -IBu "$P/verify.py" --full
python3 -IBu "$P/verify.py" --source dist/agent.py --full
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```
