# fork_5 v35 · 20 December 2026

[Decision](../../update-plan-agent-v35-Codex-2026-12-19.md) · [Frozen source](../../agent_v35.py) · [Record](../../agent_v35.json) · [Stage hashes](source.json) · [Gate inputs](gate-inputs.json) · [Shared checks](gates.json) · [Independent inspection](audit.json) · [Source replay](agent-tests.json) · [Distribution replay](dist-tests.json)

Decision `327fbe80ad5640cbdcb20f85c7164d808d621169` and implementation `f0e4edd9b2e35396a9b1437c0727a29fb1c186f9` pin the [HSWGCDP study](../v35-plan/summary.json) at 899,900 bytes with SHA-256 `dc3bd9de80c134326b9a67884cf594a02950053ebaf14fcd6a77c41c6463df39`. The strict limit permits 99 additional bytes, ten after the historical 89-byte injected comparator. Preserve the earlier releases through [v34](../../agent_v34.json).

| Method | Behavior and limits |
| --- | --- |
| [search_note](../../agent_v35.py#L2177), [act](../../agent_v35.py#L2180), [note_seen](../../agent_v35.py#L2299), [read_shape](../../agent_v35.py#L3882), [pick_pages](../../agent_v35.py#L5033), [opening_search](../../agent_v35.py#L15299) | H shares four free-search and two zero-price description checks. The application-specific permission and fee rules stay with the callers. |
| [property_conflict](../../agent_v35.py#L11261) | S accepts a unique labelled product mapping. W recognizes exact equality and one to three quoted words with edge spaces. G limits expansion to the verified opening or its probe. C checks for competing normalized keys, D leaves joined values unresolved and P limits expansion when the customer prefix contains unexplained words. The prior grammar remains available. |
| [carry_out](../../agent_v35.py#L15846), [eligible_price](../../agent_v35.py#L13138), [reconsider_edit](../../agent_v35.py#L15672), [basket_issue](../../agent_v35.py#L11292) | These consumers continue to use the exact comparison for ranking, private feedback and cart review. Preserve the opportunity to review late proposals and the buyer's final authority. |

## Results and limitations

Across [1,312 scripted records](../v35-plan/decisions.csv) with 1,264 distinct pairs, correct orders rise from 360 to 664 and wrong orders fall from 480 to 176. Misses fall from 344 to 40 and justified holds rise from 128 to 432. Inaccurate contacts fall from 560 to 104 and incompatible edits from 800 to 192. Calls increase from 11,150 to 12,416. Peak simulated spend stays at 0.042. The control and release each make 24 wrong payments on incomplete comparisons. All 360 explicit compound orders retain their earlier outcomes, including 160 wrong payments. [Additional comparisons](../v35-plan/contrast.csv) cover one and two pages, delayed revisions, objections, extra constraints and short budgets.

Each physical file matches 199 main groups and eight supplements. These cover 34 instrumented episodes, 320 single-page, 320 two-page, 180 reviewer, 360 explicit compound and two 240-case declarative schedules, plus the [known spelling carryover](../v35-plan/carry.json). The original expectations retain seven strict matches and three documented differences in `earlier`, `edges` and `panel`. All 144 repository tests passed. These offline results do not estimate a live score. No paid inference or submission took place.

All [seven changed methods](../v35-plan/methods.csv) execute from the public entrypoint. All 1,137 functions are reachable. The [public provider snapshot](allowlist.json) from [ORO](https://api.oroagents.com/v1/public/inference/models?provider=openrouter) includes the three selected models among 63 entries. The hard limit remains 0.048855. The fork retains inherited low reasoning effort where applicable.

The shared comparison covers 142 peers. The independent audit covers 538 paths and 516 distinct peers. No new normalized function or long paragraph matches appeared. Live inventories can change independently of this release.

Run the checks from the private repository at the release.

```sh
P=forks/fork_5/analysis/v35
python3 -IBu "$P/verify.py"
python3 -IBu "$P/verify.py" --source dist/agent.py --live
python3 -IBu "$P/verify.py" --full
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```
