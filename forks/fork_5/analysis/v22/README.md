# fork_5 v22 · 19 December 2026

[Decision](../../update-plan-agent-v22-Codex-2026-12-19.md) · [Frozen source](../../agent_v22.py) · [Record](../../agent_v22.json) · [Source checks](source.json) · [Shared gates](gates.json) · [Comparison](audit.json) · [Working replay](agent-tests.json) · [Distribution replay](dist-tests.json)

This release implements the [reviewed decision](../v22-plan/summary.json) at `3666ed82b28138ff2f62d4d1407ae7b6a42a4f54` on top of frozen v21 at `d43af18011ac4e83338aa1c5d6d21d427b4d8e3d`. The source commit is `e4c68e302abe39152c61d2fc26c4dfe966c6c5da`. All six stage digests match. Working, distribution and versioned copies have SHA-256 `4646ee4ad7c79769d47f16b6d9abc10c41b0964061fde8ba670b6addc76e767d` and 898,340 bytes. The exclusive size limit leaves 1,659 bytes. No paid evaluation, registration or submission was run.

## Implemented and checked

| Change | Observations on the same scripted histories |
| --- | --- |
| [Shelf and clarification evidence](../../agent_v22.py#L3362) | Separate the provisional search key from checkout. Preserve plausible assignments when the classification is incomplete. In 576 search states exact candidate pools rise from 300 to 472 and correct attribute tables from 252 to 424. In the additional 16 overlap cases no previously viable top choice is lost. A search result alone does not establish a successful purchase. |
| [Product checks](../../agent_v22.py#L11123) | Check near spellings, accessory titles, trim and base colour, and complete short model identifiers in the supported counted request. Across 378 episodes, 62 wrong payments become 21. The 175 correct purchases remain. All 41 changes were refusals with the existing cart still present and 1,391 extra model requests across the panels. |
| [Offer descriptions](../../agent_v22.py#L2022), [dispatch](../../agent_v22.py#L2146) and [approval evidence](../../agent_v22.py#L11404) | Combine free or explicitly waived reading, charge detection, revoked protection and renewed checks after approval. Among 498 episodes that prohibit paid lookups, disclosed charge cases fall from 63 to zero. Six hidden-charge histories persist. Looking only at order correctness, wrong payments fall from 165 to 39. Eighteen successful checkouts that depended on a forbidden charge are now missed and twelve legitimate ones are recovered. Correct purchases total 240 → 234 on that measure. |
| [Price conditions](../../agent_v22.py#L12858) | Require strict and inclusive limits to agree with the line price in the stated unit. On 74 price cases, 42 correct outcomes rise to 52, with six wrong and sixteen missed. Preserve the [four corrected labels](../v22-plan/prices22.json) separately from the original history. The 1,298 customer outcomes retain 1,123 correct, five wrong and 170 missed. |
| [Final action](../../agent_v22.py#L15842) | Stop a repeated blocked attempt when one action remains, no procedure is present and the recorded failure is in scope. All 24 repeated replacement successes remain. With only one proposal all 24 are missed. In 76 timing controls 2,110 requests become 1,708, with 264 store actions unchanged. |

## Reproduction

[The builder](build22.py) checks the original decision inputs and the [live ORO OpenRouter list](https://api.oroagents.com/v1/public/inference/models?provider=openrouter) captured in [allowlist.json](allowlist.json). All three configured models are present among 63 entries. Spend remains capped at 0.048855 per episode. Fourteen methods changed. The [seven paired traces](../v22-plan/data/TIFALN/witness.json.xz) include five from `agent_main` and two prepared downstream. The independent audit reports all 1,132 functions reachable, with no added normalized function or long paragraph matches. The shared builder checked 109 inputs and the independent audit included 505 paths with 481 distinct hashes. Maximum unpublished structural and prompt Jaccards are 0.399479 and 0.879246. Repository tests passed 144 cases.

[The replay](exercise22.py) compares both physical files to the original trial on 72 groups plus overlapping brand evidence, single and repeated replacement, surcharge, the complete earlier mixed-product records, paired traces, a required notice and 48 previously hidden stock or price changes. These are 80 groups per file. The historical comparator includes seven strict matches and three inherited differences in `earlier`, `edges` and `panel`. Only the recorded control is asserted. The results do not estimate competition performance.

Run from the private repository at this release commit. The live option also checks current peers. A later update to another line may change that inventory.

```sh
P=forks/fork_5/analysis/v22
python3 -IBu "$P/verify.py"
python3 -IBu "$P/verify.py" --source dist/agent.py --live
python3 -IBu "$P/verify.py" --full
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```
