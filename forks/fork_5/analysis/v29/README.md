# fork_5 v29 · 19 December 2026

[Decision](../../update-plan-agent-v29-Codex-2026-12-19.md) · [Frozen source](../../agent_v29.py) · [Record](../../agent_v29.json) · [Stage hashes](source.json) · [Gate inputs](gate-inputs.json) · [Shared checks](gates.json) · [Independent inspection](audit.json) · [Source replay](agent-tests.json) · [Distribution replay](dist-tests.json)

Decision `ad01e1ef22b0e4bcfc2feb0c2fdc558e859f466c` and implementation `b25014946081ee020b9438999077743ebebbba3f` produce exactly the reviewed [ABUQFGRS candidate](../v29-plan/summary.json). Source and distribution match at 899,705 bytes, SHA-256 `40b3548046f1b2076a347be857a22a3ff4f8c3aaf0c13011673a36928f3f142b`. The strict limit permits 294 additional bytes. The formatting pass preserved the parsed structure and 2,002 compiled units. All releases through [v28](../../agent_v28.json) remain intact.

| Functions in the physical file | Decision |
| --- | --- |
| [tools_kept](../../agent_v29.py#L15265), [carry_out](../../agent_v29.py#L15803), [pick_pages](../../agent_v29.py#L5018) | A and B reserve an ending and open a shorter free search. They recover 88 orders in 176 short cases with the same gains on one and two lines. |
| [read_budget](../../agent_v29.py#L2525), [take_fit](../../agent_v29.py#L13654) | U resolves a conflicting unit only with repeated explicit evidence, matching amount and scope. Q preserves an explicit marking requirement after a quoted sentence. In 80 cases they recover 24 orders and prevent four wrong orders by holding. |
| [act](../../agent_v29.py#L2170), [turn_open](../../agent_v29.py#L16073) | F and G reject conflicting and unsupported page charges before dispatch. S stops one explicit forbidden-page loop. The 192 billing cases avoid 96 unauthorized charges but model requests rise from 2,784 to 4,688. |
| [carry_out](../../agent_v29.py#L15803) | R retries one interrupted free query and accepts a restored cursor only with otherwise matching data. In 128 interrupted openings it recovers 32 orders, converts 40 wrong orders to misses and retains 24 wrong orders. The 176 other continuation cases keep 76 wrong orders. |

## Results and limitations

Across [752 new rows](../v29-plan/decisions.csv) correct orders rise from 216 to 360, wrong orders fall from 168 to 100 and unauthorized simulated charges fall from 96 to zero. Misses increase from 256 to 272 and justified holds from 16 to 20. Requests fall from 13,708 to 10,536 while store actions rise from 3,284 to 3,440. Eight inaccurate approval requests remain and 152 payments lack complete comparison evidence. Correct orders on the [previous 608](../v29-plan/previous.csv) increase from 336 to 344 and on the [earlier 476](../v29-plan/earlier.csv) from 248 to 264. Panels overlap. No paid inference or submission took place. Live model accuracy, service timing and race scores remain unmeasured.

Each file matches all 141 main groups and the [25 instrumented episodes](../v29-plan/evidence.json.xz), [32 pairs of stores](../v29-plan/twins.json.xz) and [48 approval controls](../v29-plan/limits.json.xz) for 144 groups per file. Historical checks retain seven strict matches and three existing deviations (`earlier`, `edges` and `panel`) under the original predicates. All 144 repository tests pass.

The [seven changed methods](../v29-plan/methods.csv) execute from the public entrypoint. The shared build compares 127 peers, with maximum unpublished structural and prompt Jaccards of 0.389354 and 0.868260. The independent audit covers 523 paths and 500 distinct peers. Both inventories were refreshed after the fork_4 source and distribution changed during verification. Their shared paths agree. All 1,133 functions are reachable. There are no new normalized function or long paragraph matches. The [public provider snapshot](allowlist.json) from [ORO](https://api.oroagents.com/v1/public/inference/models?provider=openrouter) contains 63 entries including all three models. The hard limit remains 0.048855. The fork retains inherited low reasoning effort on the applicable calls.

Run these checks from the private repository at the release. Live peer inventories can change independently of the freeze.

```sh
P=forks/fork_5/analysis/v29
python3 -IBu "$P/verify.py"
python3 -IBu "$P/verify.py" --source dist/agent.py --live
python3 -IBu "$P/verify.py" --full
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```
