# fork_5 v36 · 20 December 2026

[Decision](../../update-plan-agent-v36-Codex-2026-12-20.md) · [Frozen source](../../agent_v36.py) · [Record](../../agent_v36.json) · [Stage hashes](source.json) · [Gate inputs](gate-inputs.json) · [Shared checks](gates.json) · [Independent inspection](audit.json) · [Source replay](agent-tests.json) · [Distribution replay](dist-tests.json)

Decision `258d0499f4fcbc97d6bf68417727a1fccbf22a79` and implementation `ea4ec7e4fb9bf84694197d9f9ed99452d9111f07` pin [HGNFWSA](../v36-plan/summary.json) at 899,862 bytes with SHA-256 `268352de4cb951b2ef8b1b323e2e2a1631e88d06505d84c0c3d98934dff59deb`. The strict limit permits 137 additional bytes, 48 after the historical 89-byte injected comparator. Preserve the earlier releases through [v35](../../agent_v35.json).

| Method | Behavior and limits |
| --- | --- |
| [page_limits](../../agent_v36.py#L2178), [act](../../agent_v36.py#L2184), [dispatch_issue](../../agent_v36.py#L2141), [search_note](../../agent_v36.py#L2181) | H shares the budget patterns for page permission and the final total. G shares an incomplete comparison exit. N passes substring matching only to the existing fee searches. The caller still decides whether an action is permitted. |
| [_join_twins](../../agent_v36.py#L591) and [key_table](../../agent_v36.py#L3517) | F carries the original spelling on each merged string. Four independent literals in twelve probes stop borrowing another field's spelling. Three cross-store histories retain identical question inputs across repetitions. The scripted endings did not change. |
| [property_conflict](../../agent_v36.py#L11257) | W accepts additional price wording, S verifies a narrow mandatory seller condition alongside the exact product condition and A screens competing source labels. Multiple sellers, missing values, earlier rules and conflicting evidence remain unresolved. |
| [carry_out](../../agent_v36.py#L15848), [eligible_price](../../agent_v36.py#L13140), [reconsider_edit](../../agent_v36.py#L15674), [basket_issue](../../agent_v36.py#L11294) | Preserve the complete opening comparison, price selection, correction, approval and dispatch checks. The price fallback can still buy a wrong item on unresolved evidence. |

## Results and limitations

Across [1,312 targeted cases](../v36-plan/decisions.csv) with 1,296 distinct evidence keys, correct orders rise from 80 to 472, wrong orders fall from 736 to 344, misses fall from 424 to 32 and justified holds rise from 72 to 464. Inaccurate contacts fall from 776 to 188 and incompatible edits from 1,144 to 360. Calls rise from 10,212 to 13,868. Peak simulated spend increases from 0.039 to 0.042. The 16 wrong payments on incomplete comparisons persist. All 352 ambiguity records remain unchanged. The additional page layouts each recover 52 purchases. Their residual 76 wrong orders per layout and the 64 missed reviewer cases warrant separate follow-up. No paid inference or submission took place. These offline tests do not estimate a race score.

Each physical file reproduces the 214 main groups and five supplements. The supplements contain 34 instrumented histories, 320 single-page, 320 two-page, 240 reviewer cases and three influence sequences. The prior carryover diagnostic is checked against its original result on v35. The v36 replay requires the observed tables to agree after the change. Seven original historical comparisons match exactly and the documented differences in `earlier`, `edges` and `panel` remain. All 144 repository tests passed.

All [seven changed functions](../v36-plan/methods.csv) execute through `agent_main` in 18 instrumented runs. All 1,138 functions are reachable. The [public provider snapshot](allowlist.json) from [ORO](https://api.oroagents.com/v1/public/inference/models?provider=openrouter) includes all three models among 63 entries. The hard limit remains 0.048855. The fork retains inherited low reasoning effort where applicable.

The shared comparison covers 144 peers. The independent audit covers 541 paths and 518 distinct peers. A concurrent fork_2 distribution change triggered a fresh independent comparison. Both inventories agree on shared paths. Every additional [numbered peer](peer-copies.json) was independently checked and is byte-identical to the included distribution. No new normalized function or long paragraph matches appeared. Live inventories can change independently of this release.

Run from the private repository at the release.

```sh
P=forks/fork_5/analysis/v36
python3 -IBu "$P/verify.py"
python3 -IBu "$P/verify.py" --source dist/agent.py --live
python3 -IBu "$P/verify.py" --full
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```
