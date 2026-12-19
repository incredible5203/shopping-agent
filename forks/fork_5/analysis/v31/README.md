# fork_5 v31 · 19 December 2026

[Decision](../../update-plan-agent-v31-Codex-2026-12-19.md) · [Frozen source](../../agent_v31.py) · [Record](../../agent_v31.json) · [Stage hashes](source.json) · [Gate inputs](gate-inputs.json) · [Shared checks](gates.json) · [Independent inspection](audit.json) · [Source replay](agent-tests.json) · [Distribution replay](dist-tests.json)

Decision `60e776b3d4adf2a3bb2bf17dd0c55e9e45e042c6` and implementation `a627e1ec344931050d688c3f2729b686eee47979` produce the reviewed [DOGVK candidate](../v31-plan/summary.json). The working and distribution files match at 899,240 bytes with SHA-256 `68f9d7c612bb16cd9e57044f6652cf378eccd015b4bb2b648915608ca035c161`. A further 759 bytes fit the strict limit. Layout alone saves 409 bytes while preserving the parsed tree and 2,012 compiled units. All releases through [v30](../../agent_v30.json) remain intact.

| Functions in the physical file | Decision and result |
| --- | --- |
| [act](../../agent_v31.py#L2174) | D keeps a decimal amount in its sentence when deciding whether a service is independent. O includes optional engraving. The broad alternative incorrectly authorizes eight extra charges on the quote panel. |
| [act](../../agent_v31.py#L2174), [read charge expression](../../agent_v31.py#L1703) | G checks additional paid reads at the point of dispatch. K includes lookup fees. Without K the [contrasts](../v31-plan/contrast.csv) leave four unauthorized debits. |
| [note_seen](../../agent_v31.py#L2289), [read_shape](../../agent_v31.py#L3873), [pick_pages](../../agent_v31.py#L5024), [tools_kept](../../agent_v31.py#L15271), [carry_out](../../agent_v31.py#L15811) | V shares the [explicit free-search rule](../../agent_v31.py#L1705) across seven sites. A bounded item-price or unrelated-service clause can precede a free statement. Approval, final cart checks and settlement retain their existing rules. |

## Results and limitations

Across [928 scripted rows](../v31-plan/decisions.csv), correct orders rise from 256 to 328, wrong orders fall from 188 to 176 and unauthorized simulated charges fall from 24 to zero. Misses fall from 320 to 284, justified holds stay at 140, model requests fall from 13,800 to 12,144 and store actions rise from 4,836 to 5,004. There are still 316 unpaid carts, 204 inaccurate contacts and 276 payments without a complete opening comparison. These categories overlap. On 256 additional cost cases, correct orders rise from 72 to 120 and unauthorized charges fall from 36 to zero. The 336 zero-price contrasts retain 110 correct and 108 wrong orders, 56 holds and 62 misses. None of these counts estimates a live race score. There was no paid inference or submission.

Each physical file matches 160 main groups and three supplements for 163 groups per file. The supplements cover [32 instrumented episodes](../v31-plan/evidence.json.xz), [256 cost contrasts](../v31-plan/cross31.py) and [336 zero-price contrasts](../v31-plan/zero31.py). The original predicates yield seven strict historical matches and the three documented deviations (`earlier`, `edges` and `panel`). All 144 repository tests pass.

The [six changed methods](../v31-plan/methods.csv) execute from the public entrypoint. The shared build compares 132 peers. The independent audit covers 529 paths and 505 distinct peers. The independent inspection was refreshed for concurrent releases. [One new version path](peer-copies.json) appeared after the shared inventory closed. The separate audit includes that file and the live check requires its bytes to match the measured fork_2 distribution. All 1,133 functions are reachable. There are no new normalized function or long paragraph matches. The [public provider snapshot](allowlist.json) from [ORO](https://api.oroagents.com/v1/public/inference/models?provider=openrouter) contains 63 entries including all three models. The hard limit remains 0.048855. The fork retains inherited low reasoning effort on applicable calls.

Run these checks from the private repository at the release. Live peer inventories can change independently of the freeze.

```sh
P=forks/fork_5/analysis/v31
python3 -IBu "$P/verify.py"
python3 -IBu "$P/verify.py" --source dist/agent.py --live
python3 -IBu "$P/verify.py" --full
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```
