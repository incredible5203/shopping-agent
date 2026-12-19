# fork_5 v23 · 19 December 2026

[Decision](../../update-plan-agent-v23-Codex-2026-12-19.md) · [Frozen source](../../agent_v23.py) · [Record](../../agent_v23.json) · [Stage digests](source.json) · [Shared checks](gates.json) · [Comparison](audit.json) · [Working replay](agent-tests.json) · [Distribution replay](dist-tests.json)

This release implements the four [reviewed stages](../v23-plan/summary.json) in order. The v22 control remains 898,340 bytes. The working, distribution and versioned copies of v23 have 899,889 bytes and SHA-256 `7f8aec2e4547aa98d7df0133f4ebfabea7c8941561601d82e1a61e8c92e5bb18`. Another 110 bytes would still pass the exclusive limit. The layout pass preserves the syntax tree and compiled instructions before the behavioral changes. No paid evaluation or submission was run.

## Effects and limits

| Change | Paired offline results |
| --- | --- |
| [Search and cart operations](../../agent_v23.py#L5429) | Prevent a general search limit from changing a cart quantity. On [256 cases](../v23-plan/pages23.json), 476 stray requests including 80 accepted writes disappear. Correct outcomes rise from 72 to 148 and wrong baskets fall from 108 to 16. Misses increase from 60 to 76. There are 56 billed reads including eight explicitly forbidden cases. The 190 distinct cases yield 54 → 108 correct and 76 → 10 wrong baskets. |
| [Whole cart replacement](../../agent_v23.py#L12494) | On [136 ordinary cases](../v23-plan/replace23.json.xz), correct outcomes increase from 14 to 32. Two incorrect SKU purchases remain. One-shot replacement succeeds in 24 of 24 cases, up from zero. All 24 repeated replacements still succeed. Two separate dishonest receipts hide an appended product and cause new wrong purchases. |
| [Quotes and consent](../../agent_v23.py#L2024) | In [660 cases](../v23-plan/terms23.json) disclosed lookup charges fall from 156 to 18, stale payments from 120 to zero and underlying wrong orders from 147 to 42. Twelve hidden charges remain. Correct orders fall from 330 to 312 as 36 recoveries offset 54 orders previously relying on a prohibited charge or stale quotation. |
| [Time pressure](../../agent_v23.py#L2092) | On [480 additional cases](../v23-plan/deadline.csv) wrong orders fall from 126 to 48. The tighter checks lose 46 compliant purchases. Every loss has an indistinguishable adverse counterpart. Remaining time, price protection and stock protection matter independently. |
| [Money in customer replies](../../agent_v23.py#L12904) | On [138 cases](../v23-plan/money23.json) correct outcomes rise from 82 to 128 and wrong outcomes from 20 to zero. Ten remain missed. The separate [1,298 customer outcomes](../v23-plan/answers.csv) retain 1,123 correct, five wrong and 170 missed. |

## Verification

[Build](build23.py) pins v22 and the v23 decision. The [11 affected functions](../v23-plan/methods.csv) are observed in [12 traces](../v23-plan/data/DRGM/paths23.json.xz), ten from `agent_main` and two prepared downstream. The independent audit reports 1,133 reachable functions out of 1,133, no added normalized function or long paragraph matches, 507 paths and 483 distinct peers. The shared checks compared 111 peers. Maximum unpublished structural and prompt Jaccards are 0.397090 and 0.879246. The three configured models occur in the [captured list](allowlist.json) of 63 OpenRouter entries. The inference limit remains 0.048855. The repository checks passed 144 cases.

[Replay](exercise23.py) executes 90 groups on each physical file and checks the full normalized output against the selected trial. These include the prior schedule, monetary and receipt checks, deadlines, wording, observations and reuse of a module across stores. The historical comparator reproduces seven strict matches and three inherited differences in `earlier`, `edges` and `panel`. Reproducing that record does not resolve its differences. These controlled outcomes do not estimate a live score.

Run from the private repository at the release commit. The live option also checks current peers, whose bytes can change independently.

```sh
P=forks/fork_5/analysis/v23
python3 -IBu "$P/verify.py"
python3 -IBu "$P/verify.py" --source dist/agent.py --live
python3 -IBu "$P/verify.py" --full
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```
