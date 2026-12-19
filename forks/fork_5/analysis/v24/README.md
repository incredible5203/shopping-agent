# fork_5 v24 · 19 December 2026

[Decision](../../update-plan-agent-v24-Codex-2026-12-19.md) · [Frozen source](../../agent_v24.py) · [Manifest](../../agent_v24.json) · [Stage digests](source.json) · [Shared checks](gates.json) · [Independent comparison](audit.json) · [Working replay](agent-tests.json) · [Distribution replay](dist-tests.json)

The frozen, working and distribution files match the selected in-memory [BOSR trial](../v24-plan/summary.json) at 898,463 bytes and SHA-256 `dab53c82bb0bc1b85046f91be18ff0f5a9e5b06febfa16a4dc1c93d3f1bf823e`. The previous control is [v23](../../agent_v23.json). The layout pass preserves AST and bytecode before each behavioral change is applied in the approved order. There is room for 1,536 additional bytes under the exclusive cap. No paid evaluation or submission was run.

| Change | Observed effects and limits |
| --- | --- |
| [Paid search](../../agent_v24.py#L2165) and [checkout](../../agent_v24.py#L2133) | Keep the cursor unsettled until a permitted continuation completes. In 256 page cases unauthorized billed reads fall from 48 to zero and eight explicitly approved reads remain. In 48 additional fee cases four undisclosed charges remain. A held payment does not establish an empty store. |
| [Field evidence](../../agent_v24.py#L2373) | Associate an explicit reply with reliable search records while retaining newer details and uncertainty. On 48 field cases 12 correct decisions rise to 30 with 40 contacts and 649 actions unchanged. No general permission to overwrite an existing detail. |
| [Single visible product](../../agent_v24.py#L3820) | Admit a constrained free continuation. In 40 one-row cases six correct decisions rise to 14. Two gains require both the reply and the page. Ten wrong baskets remain. |
| [Receipt](../../agent_v24.py#L10976) | Compare a declared whole-basket edit against observed lines. Two wrong purchases become holds among 136 controls. All 32 correct outcomes remain. Both 24-case replacement panels still pass. The four dishonest-receipt cells in 48 separate stress cases still defeat the check. |

Across the page panel fully correct handling rises from 148 to 164, one-class 76 → 84 and two-class 72 → 80. Wrong baskets fall from 16 to 12. Missed purchases rise from 76 to 80 and scripted calls from 4,352 to 4,632. In the 190 distinct rows correctness rises from 108 to 120. Eight delayed recoveries remain. The customer panel retains 1,123 correct, five wrong and 170 missed decisions. These are offline comparisons with overlapping populations. The [case ledger](../v24-plan/coverage.csv) records the first differing request and effects on each order.

## Verification

The [builder](build24.py) pins the decision, v23, all four stages, the three configured models among 63 entries in the [captured ORO list](allowlist.json) and the 0.048855 limit. The [nine affected functions](../v24-plan/methods.csv) all occur in the [12 entrypoint traces](../v24-plan/data/BOSR/paths24.json.xz). The comparison finds all 1,133 functions reachable with no added normalized function or long paragraph matches across 509 paths and 485 distinct peers. The shared builder compares 113 peers with maximum unpublished structural and prompt Jaccards of 0.395239 and 0.879246. The repository checks passed 144 cases.

[The driver](exercise24.py) replays 99 groups separately on both files. The 90 previous groups are joined by charge, one, facts, delay, receipt, order24, paths24, precedence and revisions. The archived comparator preserves seven strict matches and three prior differences in `earlier`, `edges` and `panel`. Reproducing those results leaves the original differences visible.

Run from the private repository at this release commit. The live option also checks current peers. A later change to another fork can change that inventory.

```sh
P=forks/fork_5/analysis/v24
python3 -IBu "$P/verify.py"
python3 -IBu "$P/verify.py" --source dist/agent.py --live
python3 -IBu "$P/verify.py" --full
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```
