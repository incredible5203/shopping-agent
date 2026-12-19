# fork_5 v32 · 19 December 2026

[Decision](../../update-plan-agent-v32-Codex-2026-12-19.md) · [Frozen source](../../agent_v32.py) · [Record](../../agent_v32.json) · [Stage hashes](source.json) · [Gate inputs](gate-inputs.json) · [Shared checks](gates.json) · [Independent inspection](audit.json) · [Source replay](agent-tests.json) · [Distribution replay](dist-tests.json)

Decision `8914ecd2ac74405c8fbe4367f868280b7ba7d416` and implementation `61dd1837045f7d2e23859106959d5d4b78c5e1a2` pin the [TPQLRSDN trial](../v32-plan/summary.json) at 899,788 bytes with SHA-256 `7e14404907f0c64079f0c09e3a6e13583c5feaf16ad1beaf1756ec4cc8a4d454`. A further 211 bytes fit the strict limit. T removes 141 redundant pairs of parentheses around returned tuples. The parsed tree and 2,012 compiled units match. All releases through [v31](../../agent_v31.json) remain intact.

| Physical path | Decision and boundary |
| --- | --- |
| [act](../../agent_v32.py#L2176) | P recognizes per-use amounts on a continuation. Q checks for additional amounts before a valid base quote. L and R cover lookup charges in both word orders. A charge for a different optional service stays separate. |
| [read_shape](../../agent_v32.py#L3876) and [pick_pages](../../agent_v32.py#L5027) | S and D use narrow free-read evidence after an observed response and prevent an unsupported shortcut on those cases. A global expansion lost 28 previously correct orders. Enlarging the first page violated 24 instructions and caused 16 debits on separate controls. |
| [turn_open](../../agent_v32.py#L16084) | N ends a repeated hold when an empty cart and the disputed price meet the existing exit conditions. On 160 mandatory cases adding N lowers model requests from 4,816 to 3,304. A broader exit lost 32 delayed and 20 legal successes in separate contrasts. A direct blocked read can still recur. |

## Results and limitations

Across [1,056 scripted rows](../v32-plan/decisions.csv), correct orders rise from 454 to 462, wrong orders fall from 126 to 122 and unauthorized simulated charges fall from 136 to zero. Misses increase from 168 to 300 and justified holds stay at 172. Model requests increase from 12,778 to 14,234 and store actions fall from 5,596 to 5,200. There are 280 unpaid carts. Of the 768 opening and exclusion cases, 138 of 444 contacts are inaccurate and 198 payments lack a complete initial comparison. Of those payments 100 happen to be correct and 98 are wrong. These categories overlap. No live race score follows from these counts. There was no paid inference or submission.

Each physical file is compared with 169 main groups and four supplements for 173 groups per file. The supplements cover [instrumented episodes](../v32-plan/evidence.json.xz), [96 manual cases, 672 interrupted cases and 48 controls](../v32-plan/contrast.csv). The manual cases gain 16 correct orders and avoid 16 charges. In the interrupted panel 96 model histories change, with no change in store actions or outcomes. The original predicates yield seven strict historical matches and the three documented deviations (`earlier`, `edges` and `panel`). All 144 repository tests pass.

The [four changed methods](../v32-plan/methods.csv) execute from the public entrypoint. All 1,133 functions are reachable. The [public provider snapshot](allowlist.json) from [ORO](https://api.oroagents.com/v1/public/inference/models?provider=openrouter) contains 63 entries including all three models. The hard limit remains 0.048855. The fork retains inherited low reasoning effort on applicable calls.

The shared comparison covers 135 peers. The independent audit covers 531 paths and 508 distinct peers. A concurrent fork_4 build changed the working and distribution files during verification. We repeated the independent inspection against the new bytes and verified both inventories together. No new normalized function or long paragraph matches appeared.

Run these checks from the private repository at the release. Live peer inventories can change independently of the freeze.

```sh
P=forks/fork_5/analysis/v32
python3 -IBu "$P/verify.py"
python3 -IBu "$P/verify.py" --source dist/agent.py --live
python3 -IBu "$P/verify.py" --full
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```
