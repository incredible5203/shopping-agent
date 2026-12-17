# Fork 2 v25 development build

December 17, 2026 · [Update plan](update-plan-agent-v25-Codex-2026-12-17.md) · [Reproduction](analysis/v25-build/README.md) · [v24 control](freeze-agent-v24-Codex-2026-12-17.md)

**Status.** The [working source](agent.py) and [local distribution](dist/agent.py) are identical at 899,846 bytes, SHA-256 `3bcd9f4e0fd144fd3905eb4f9d7ab0b03c2ea121a1b11d8d34faf9422ff02df3`. The [local build](analysis/v25-build/build-Codex.json) passed. The [team comparison](analysis/v25-build/team-Codex.txt) used 353 public sources and 44 comparisons. It found no additional shared functions or long paragraphs after accounting for public material. Frozen [v24](agent_v24.py) remains unchanged. This working build has no new version file, paid evaluation, registration or submission. Service acceptance remains untested.

## Changes retained

1. **Customer instructions.** A generic invitation to ask for information could consume a compulsory choice contact and block every cart edit. [Choice interpretation](agent.py#L2997) now requires compatible evidence in the request and its summary before treating a question as optional. Conflicting selection or permission language keeps the gate. The ordinary interview remains available. A separately represented authorization still reserves its own contact.
2. **Scope and display.** A summary can lose the subject of a shelf question. The parser uses a single named item in the relevant request section or an explicit adjacent introduction, checks the property, and keeps separately scoped copies of identical wording. Collective wording and conflicting owners do not justify selecting just one item. [The choice check](agent.py#L8196) requires the currently offered display where requested. An earlier answer to a plain question can still be reused for a plain preference. A reordered or incomplete display cannot transfer an ordinal answer. An unrelated answer cannot satisfy a recognized explicit choice. Approval of an order remains separate.
3. **Local holds.** [The action handler](agent.py#L2373) distinguishes a pending edit, unpresented options, missing selection and conflict with a choice. [Tool feedback](agent.py#L15821) reports the hold and [the reminder](agent.py#L3544) stops urging immediate checkout while held. Store refusals and network errors keep their own handling. Later writes in a failed batch remain suppressed, and a permitted read can still run.
4. **Last step.** [The loop](agent.py#L16026) hands control to the existing finish path only after two consecutive identical single-call checkout holds on the final step. It covers unresolved stock refresh and a cart review veto. It requires a usable refusal route, no pending edit, buffered observation or ending duty, and unchanged recorded state across both attempts. The purchase checks still run. Nothing ends early solely because of repeated cart edits.

The biggest implementation hazards were a notice incorrectly made binding by approval language, two named duties expanding into four questions, and a lossy summary concealing a separate mandatory instruction. Independent controls for these cases now pass. Search ranking, message limits, price and stock proof, assignment, approval rules, models and spend guards remain unchanged.

## Independent comparisons

The [stage measurements](analysis/v25-build/stages-Codex.json) start from v24 at 899,965 bytes. Local annotation and grouping cleanup, equivalent raw string literals and continuation indentation save 5,209 bytes in total. The clean control preserves all 1,252 signatures and nested executable code, excluding source coordinates. Internal signature stripping was excluded. The two functional changes use 5,090 bytes together. **153 bytes remain** below the largest allowed length of 899,999.

| Arm | Bytes | Customer duty tests | Exact v24 replays | Credited histories reproduced |
|---|---:|---:|---:|---:|
| Frozen v24 | 899,965 | 45/67 | 74/74 | 52/52 |
| Cleanup only | 894,756 | 45/67 | 74/74 | 52/52 |
| Customer duties only, after cleanup | 898,412 | 67/67 | 71/74 | 52/52 |
| Local feedback and final-step handoff only, after cleanup | 896,190 | 45/67 | 68/74 | 52/52 |
| Combined v25 | 899,846 | 67/67 | 68/74 | 52/52 |

The [67 duty checks](analysis/v25-build/duties-Codex.json) comprise 62 scripted cases and five branches from recorded shop prefixes. The two footwear branches used three authorized questions and dispatched one edit each, compared with zero questions and zero edits in v24. The four-item branch asked one relevant pack-type question and retained two contacts. Both existing six-item disclosures survived. These tests use scripted customer or replica responses and local model stubs. The branches demonstrate a restored action path. They do not measure a new purchase rate.

The [separate choice suite](analysis/v25-build/choice-Codex.json) passes 27 existing checks and 11/11 unmodified extensions, up from 7/11. Two deliberately altered controls still expose the risk of deleting all choice requirements. [Local action tests](analysis/v25-build/local-holds-Codex.json) passed 56/56. [Five more checks](analysis/v25-build/review-Codex.json) cover 409, grouped 422, 503 and intervening dispatches on shared and separate ending tools.

### Recovery and unaffected behavior

- [Independent tests](analysis/v25-build/independent-Codex.json) preserved both 240-case basket representations, all 768 stock, amount and approval vetoes, 90 scope cases, 24 shared cases, 32 order permutations, 64 full-detail empty-cart cases, 54 quote cases and 781 cart-reader checks. All 672 post-refusal histories matched v24, including 156 orders and zero invalid or unfinished results. All three unrestricted secondary-preference scenarios, 21 paging cases and nine resource timelines passed.
- [Current checks](analysis/v25-build/checks-Codex.json) passed 49/49, including 74,896 integer allocations and 408 dispatch variants. [Comparisons](analysis/v25-build/parity-Codex.json) matched all 54 logs for each arm after seed and timing normalization. Five historical diagnostics retain earlier misses. The language suite still misses eight of 68 cases. Sparse evidence still produces 32 declines, including 20 feasible purchases.
- [Replay of December 17 calls](analysis/v25-build/replay-Codex.json) preserves the 46 purchases and six correct declines, including all 18 successful repeated checkouts and all eight without intervening edits. One recording uses the matching provider-time estimate documented in the [original analysis](analysis/v24-paid/basket-and-blocking-Codex-2026-12-17.md). Six formerly unsuccessful v24 episodes reached a changed model request. The runner stopped before reusing a reply. All six final v25 outcomes remain unknown.
- The isolated handoff with the original feedback preserved all store calls and omitted five and eighteen recorded model requests in two failing episodes. Both still failed. The $0.012051500 recorded suffix is an offline counterfactual. Feedback changes earlier in the combined build, so this is not a forecast of savings.
- [Earlier archive](analysis/v25-build/review-Codex.json) matched 173 of 176 v24 comparison summaries. Three previously unsuccessful cases stopped at a different model request. The proportional clock has 18 native mismatches, 130 stops at changed requests, 26 identical runs and two different endings. The alternate clock and supplementary checks are reported separately. An unchanged summary can itself describe an incomplete replay.

## Remaining scope

The update handles the choice-related basket failure and a narrow class of terminal repetitions. It leaves early model repetition possible when an action could still change the outcome. It does not attempt to skip stock refreshes, trust conflicting size fields, reorder the interview or expand partial reviews. Those interventions require separate positive order evidence and the same safety checks. Recognition of natural language remains conservative, and the original evidence covers one shopper seed. A new paired evaluation would be needed to claim an improvement in complete baskets, item credits, time or spending.
