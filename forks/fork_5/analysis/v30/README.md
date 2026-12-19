# fork_5 v30 · 19 December 2026

[Decision](../../update-plan-agent-v30-Codex-2026-12-19.md) · [Frozen source](../../agent_v30.py) · [Record](../../agent_v30.json) · [Stage hashes](source.json) · [Gate inputs](gate-inputs.json) · [Shared checks](gates.json) · [Independent inspection](audit.json) · [Source replay](agent-tests.json) · [Distribution replay](dist-tests.json)

Decision `0258a4643471d9557b0b336817292e010997d2fc` and implementation `c4dc90d36c8aa5e78ef50f4a82084894bfc7f22c` produce exactly the reviewed [ABRNUFGZSH candidate](../v30-plan/summary.json). The working and distribution files match at 899,747 bytes with SHA-256 `9afd7158d8992c20fb9eb52e540f8e506af8c7ee184cf6fe5d5e359c5ae683f3`. A further 252 bytes fit the strict limit. Layout alone preserved the parsed tree and 2,006 compiled units. All releases through [v29](../../agent_v29.json) remain intact.

| Functions in the physical file | Decision and result |
| --- | --- |
| [tools_kept](../../agent_v30.py#L15267), [carry_out](../../agent_v30.py#L15807), [pick_pages](../../agent_v30.py#L5020) | A and B make the first eligible free search available when the remaining actions just cover the next page, unit insertions, any required approval and the ending. Correct orders rise from eight to 104 across 192 short cases. |
| [carry_out](../../agent_v30.py#L15807) | R and N restore a single interrupted opening on the protected path. A blank, absent or null cursor can be retried if the stated total requires a second page. The new cursor must be nonempty and the rest of the observations identical. Interrupted and approval panels recover 56 and 40 orders respectively, with 16 wrong orders left on each. |
| [read_budget](../../agent_v30.py#L2525) | U reconciles contradictory single-unit amounts or scope only under a direct final cap and a matching explicit currency requirement. The 80 budget cases recover 24 purchases and withhold four incorrect purchases. |
| [act](../../agent_v30.py#L2170), [note_seen](../../agent_v30.py#L2285), [turn_open](../../agent_v30.py#L16077) | F and G reject disputed or unsupported charges. Z distinguishes a stated zero fee and a successful final read. S stops a limited blocked loop. H protects separate services. Removing H lost 32 out of 48 legal purchases. The selected candidate preserves all 48 along with 48 delayed paid reads. |

## Results and limitations

Across [896 scripted rows](../v30-plan/decisions.csv) correct orders rise from 124 to 356, wrong orders fall from 36 to 32 and unauthorized simulated charges fall from 112 to zero. Misses fall from 584 to 384, justified holds increase from 40 to 124 and model requests fall from 23,264 to 12,980. Store actions increase from 3,476 to 4,492. The 132 unpaid carts include 80 buyer refusals or cancellations, 44 budget holds and eight misses with a misleading approval request. There are 24 misleading contacts in total. On [752 earlier cases](../v30-plan/previous.csv), correct orders rise from 360 to 400, with 100 wrong orders and 152 purchases without complete comparisons. On [608 earlier cases](../v30-plan/earlier.csv) correct orders rise from 344 to 352 with 24 wrong orders. The panels overlap. No paid inference or submission took place. Live latency, costs and qualification or race performance remain unmeasured.

Each file matches all 152 main groups and two supplements for 154 groups per file. The supplements cover [25 instrumented episodes](../v30-plan/evidence.json.xz) plus [48 separate services, 80 interrupted approvals and 48 prior approval limits](../v30-plan/stress.json.xz). The original predicates yield seven strict historical matches and the three documented deviations (`earlier`, `edges` and `panel`). All 144 repository tests pass.

The [seven changed methods](../v30-plan/methods.csv) execute from the public entrypoint. The shared build compares 129 peers. The independent audit covers 526 paths and 503 distinct peers. When fork_2 changed, the independent comparison was repeated. A [new version path](peer-copies.json) on fork_4 appeared during these checks. It is byte-identical to that line's measured distribution. The shared count retains its original file set. The independent audit includes the separate version path and the live check requires full byte equality. All 1,133 functions are reachable. There are no new normalized function or long paragraph matches. The [public provider snapshot](allowlist.json) from [ORO](https://api.oroagents.com/v1/public/inference/models?provider=openrouter) contains 63 entries including all three models. The hard limit remains 0.048855. The fork retains inherited low reasoning effort on the applicable calls.

Run these checks from the private repository at the release. Live peer inventories can change independently of the freeze.

```sh
P=forks/fork_5/analysis/v30
python3 -IBu "$P/verify.py"
python3 -IBu "$P/verify.py" --source dist/agent.py --live
python3 -IBu "$P/verify.py" --full
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```
