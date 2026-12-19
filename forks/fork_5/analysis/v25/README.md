# fork_5 v25 · 19 December 2026

[Decision](../../update-plan-agent-v25-Codex-2026-12-19.md) · [Frozen source](../../agent_v25.py) · [Record](../../agent_v25.json) · [Stage digests](source.json) · [Gate inputs](gate-inputs.json) · [Checks](gates.json) · [Independent comparison](audit.json) · [Source replay](agent-tests.json) · [Distribution replay](dist-tests.json)

The release reproduces the selected [FPLS experiment](../v25-plan/summary.json) at 899,175 UTF-8 bytes and SHA-256 `c1693f960539b459718090a135a494fda1568e1ffb1ac4e6342e40efef2fc35b`. The exclusive size limit leaves room for 824 bytes. [v24](../../agent_v24.json) is preserved. The layout step preserves the AST and 1,974 compiled units before applying the four measured changes. The implementation is pinned to decision `346d702dd410af8b11a04bd6b151261ab06d4c5e`. No paid inference or submission was performed.

| Change and path | Verified behavior and limits |
| --- | --- |
| [Read fee](../../agent_v25.py#L2170) and [checkout](../../agent_v25.py#L2133) | Keep the separate fee and check its unit and amount against an explicit total. The 48 total cases retain all eight valid purchases and remove 16 over-limit payments. Four undisclosed fee violations remain. The actual number of charged reads drops from 40 to 32. |
| [Ranking](../../agent_v25.py#L2638) | Recover a clear leading instruction for the cheapest option when omitted or flattened to any. Objective errors in 48 intent cases fall from 24 to zero, with 40 valid purchases. A sentence later in a compound request may still be missed. |
| [Direct evidence](../../agent_v25.py#L2382) | Use explicit quoted required values to collect item-owned evidence without requiring a question. Combined with the page mapping this recovers 18 valid purchases among 64 exact cases. All 36 justified holds stay intact. The older 48-case field panel gains four purchases. |
| [Search structure](../../agent_v25.py#L3835) | Restore a tightly specified free cursor mapping supported by the observed response and input schema. The 64 shape cases rise from 12 to 36 valid purchases. Twenty-two wrong purchases and six misses remain. A second plausible list precludes the repair. |

In [272 controlled cases](../v25-plan/coverage.csv) v24 → v25 gives 48 → 110 correct purchases, 60 → 80 justified holds, 96 → 26 wrong payments, 60 → 52 misses and eight → four fee-only violations. The mixed-constraint panel has 14 → 22 misses as eight wrong orders are withheld. Calls rise from 6,010 to 6,312 and actions from 2,042 to 2,234. All eight contacts are preserved. [The 120 controlled CHECK cases](../v25-plan/judges25.py) remain unchanged. The trial that replaced a negative model verdict on the strength of a low subtotal introduced six wrong payments and was excluded. These measurements are offline and overlap earlier stress studies.

## Verification

The [builder](build25.py) checks all five changed methods against [the function inventory](../v25-plan/methods.csv) and [12 entrypoint traces](../v25-plan/data/FPLS/paths25.json.xz). The three configured models occur among 63 entries in the [OpenRouter snapshot](allowlist.json) retrieved from the [public provider endpoint](https://api.oroagents.com/v1/public/inference/models?provider=openrouter). The hard limit is 0.048855. The source and distribution are replayed separately against the 99 inherited groups, five additional panels, order25, paths25 and judges. The historical comparison retains seven strict matches and three earlier differences in `earlier`, `edges` and `panel`. Repository tests passed 144 cases.

All 1,133 functions are reachable. The independent audit finds no new normalized function or long paragraph matches across 511 paths and 489 distinct peers. The shared gate compares 115 peers with worst unpublished structural and prompt Jaccards of 0.393817 and 0.879246. The two inventories have different scopes. Their common paths are checked for equal bytes.

Run from the private repository at the release commit. The live option also checks current local peer files, which may change after the freeze.

```sh
P=forks/fork_5/analysis/v25
python3 -IBu "$P/verify.py"
python3 -IBu "$P/verify.py" --source dist/agent.py --live
python3 -IBu "$P/verify.py" --full
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```
