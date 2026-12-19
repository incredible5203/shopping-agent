# fork_5 v26 · 19 December 2026

[Decision](../../update-plan-agent-v26-Codex-2026-12-19.md) · [Frozen source](../../agent_v26.py) · [Record](../../agent_v26.json) · [Stage digests](source.json) · [Gate inputs](gate-inputs.json) · [Checks](gates.json) · [Independent inspection](audit.json) · [Source replay](agent-tests.json) · [Distribution replay](dist-tests.json)

The build reproduces [the selected ABMRT trial](../v26-plan/summary.json) at 898,140 UTF-8 bytes and SHA-256 `b9f50cd9dbf6a634164a5414682345c803c15c3274589c7bbc4d83da29d90b54`. The strict limit permits 1,859 more bytes. The [v25 release](../../agent_v25.json) is preserved. The layout proof preserves the AST and 1,978 compiled units before the behavior changes. Decision `af2adf957efa402b50407b2d688221da25ad39f4` and source `26adf6ab5a26817e8d2fe07e8c7af701dbf205c5` pin the implementation. No paid inference or submission was performed.

| Change and execution path | Measured scope and limitations |
| --- | --- |
| [A · read_request](../../agent_v26.py#L2638) | Recover a clear later global ranking instruction only when omitted or generic. The compound-instruction panel rises from 32 to 52 valid purchases. Local preferences and conditional wording remain outside the repair. |
| [B · act](../../agent_v26.py#L2170) and [dispatch_issue](../../agent_v26.py#L2133) | Keep equivalent explicit ceilings consistent at fee and checkout. Preserve all 16 valid purchases and avert 32 wrong orders in the 60 ceiling cases. Repeated blocked proposals add 1,056 scripted requests on this panel. |
| [M · read_shape](../../agent_v26.py#L3840) | Recover an absent mapping for a declared and mandatory continuation with exact authorization. Eight more valid purchases in the access panel. Partial and imprecisely priced pages remain a risk. |
| [R and T · pick_pages](../../agent_v26.py#L4991) | Permit one supported free continuation for a short simple basket with no procedure or one pending approval, preserving the final steps. The short panel rises from 4 to 30 valid orders. In 80 approval cases, 14 wrong orders become correct, 42 holds stay intact and 24 very short cases still miss before paging. |

The [372 controlled rows](../v26-plan/decisions.csv) give 68 → 158 correct purchases, 74 → 106 justified holds, 92 → 20 wrong purchases and 138 → 88 misses. Scripted requests change from 8,248 to 7,558, store actions from 2,194 to 2,546 and contacts stay at 72. Billed reads change from 64 to 68. Twenty are prevented and 24 approved reads are added, including four partial and four over-budget endings. Sixteen additional approved reads occur in the separate inherited total and joint panels. The wider [6,546 paired rows](../v26-plan/coverage.csv) include these controls. Counts across overlapping tests cannot predict a race score.

## Verification

The [builder](build26.py) checks five changed methods against [the trace inventory](../v26-plan/methods.csv) and [12 entrypoint traces](../v26-plan/data/ABMRT/paths26.json.xz). The three configured models occur among 63 entries in the [OpenRouter snapshot](allowlist.json) retrieved from the [public provider endpoint](https://api.oroagents.com/v1/public/inference/models?provider=openrouter). The hard limit is 0.048855. Both physical files were replayed separately against the 107 inherited groups, six store panels, order26 and paths26. The historical comparison retains seven strict matches and three earlier differences in `earlier`, `edges` and `panel`. Repository tests passed 144 cases.

The shared gate compares 118 peers with worst unpublished structural and prompt Jaccards of 0.393097 and 0.871630. The independent audit finds all 1,133 functions reachable and no new normalized function or long paragraph matches across 514 paths and 491 distinct peers. The inventories have different scopes. Shared file bytes agree. Both inventories were refreshed after another fork added a release.

Run from the private repository at the release commit. The live option also checks current local peer files, which may change after the freeze.

```sh
P=forks/fork_5/analysis/v26
python3 -IBu "$P/verify.py"
python3 -IBu "$P/verify.py" --source dist/agent.py --live
python3 -IBu "$P/verify.py" --full
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```
