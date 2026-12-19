# fork_5 v27 · 19 December 2026

[Decision](../../update-plan-agent-v27-Codex-2026-12-19.md) · [Frozen source](../../agent_v27.py) · [Record](../../agent_v27.json) · [Intermediate digests](source.json) · [Gate inventory](gate-inputs.json) · [Checks](gates.json) · [Independent inspection](audit.json) · [Source replay](agent-tests.json) · [Distribution replay](dist-tests.json)

The build reproduces the [selected OVDSPHZY trial](../v27-plan/summary.json) at 899,264 UTF-8 bytes with SHA-256 `3a253997e154c718ed15b098874ccb9fb2b2a92084e77ddad288367f014389f1`. The strict limit permits 735 more bytes. The [v26 release](../../agent_v26.json) is preserved. The layout proof preserves the parsed tree and 1,982 compiled units before the functional changes. Decision `b62dce2bb6f6b0ed05559764bb5468bcbb6d3afc` and source `c109d6c25b1961bb9d604b07acdb9e62cddf4bca` pin the implementation. No paid inference or submission was performed.

| Change and execution path | Measured scope and limitations |
| --- | --- |
| [O · tools_kept](../../agent_v27.py#L15241) and [carry_out](../../agent_v27.py#L15778) | In a short free search, reserve the actions to finish and require coherent result counts, distinct IDs, usable prices, stock and final cursor. The entry group gains 48 correct purchases. A limited query can still miss a relevant product. |
| [V · context](../../agent_v27.py#L15270) | Align the declared opening tools with what can run. In the menu-aware group the 2,392 blocked proposals disappear and 16 more purchases succeed. The persistent script can still make a rejected proposal. |
| [D · note_seen](../../agent_v27.py#L2270) | Retain a required second-page obligation even under uncertain pricing. In 112 contractual cases 24 wrong payments become misses with no extra charge. This also leaves 24 more unpaid carts on that panel. |
| [S, P and H · take_fit](../../agent_v27.py#L13635) | Exclude unavailable alternatives. Use the observed unit price only on the simple, comparable shelf. The 60 insertion-stockout cases rise from 12 to 44 correct purchases. The 40 extra price contracts rise from 28 to 32. The price-shape guard prevents the loss of twenty successes on sales and fees. |
| [Z · act](../../agent_v27.py#L2170) and [Y · turn_open](../../agent_v27.py#L16033) | Block speculative first edits after an incomplete short opening and stop a search that can no longer run. Compared with the intermediate build, 80 unpaid baskets disappear in the 96 uncertain trials and eight in entry. All 96 uncertain cases remain misses. All eight later recoveries survive. |

The [476 controlled comparisons](../v27-plan/decisions.csv) give 112 → 212 correct purchases, 12 → 12 justified holds, 60 → 12 wrong purchases and 292 → 240 misses. Requests change from 13,312 to 6,608, store actions from 2,144 to 2,504 and unpaid baskets from 52 to 64. Contacts remain at eight and simulated billed reads at 32. These observations are included in [7,022 paired rows](../v27-plan/coverage.csv) with overlapping conditions. They do not predict a live score.

## Verification

The [builder](build27.py) checks seven changed methods against [the trace inventory](../v27-plan/methods.csv) and [16 entrypoint traces](../v27-plan/data/OVDSPHZY/paths27.json.xz). The three configured models occur among 63 entries in the [OpenRouter snapshot](allowlist.json) retrieved from the [public provider endpoint](https://api.oroagents.com/v1/public/inference/models?provider=openrouter). The hard limit is 0.048855. Both physical files were replayed separately against 115 inherited groups, five additional panels, order27 and paths27. Two further checks cover 40 effective price cases and 18 instrumented cart paths per file. All 124 recorded groups agree with the decision. Seven historical comparisons match strictly, and `earlier`, `edges` and `panel` retain their three previously recorded differences. Repository tests passed 144 cases.

The shared gate compares 121 peers with worst unpublished structural and prompt Jaccards of 0.390782 and 0.871630. The independent audit finds all 1,133 functions reachable and no new normalized function or long paragraph matches across 517 paths and 494 distinct peers. These inventories have different scopes. Their shared files agree. Both inventories were refreshed after changes in fork_2 and fork_4 during validation.

Run from the private repository at the release commit. The live option also checks current local peer files, which may change after the freeze.

```sh
P=forks/fork_5/analysis/v27
python3 -IBu "$P/verify.py"
python3 -IBu "$P/verify.py" --source dist/agent.py --live
python3 -IBu "$P/verify.py" --full
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```
