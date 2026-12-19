# fork_5 v28 · 19 December 2026

[Decision](../../update-plan-agent-v28-Codex-2026-12-19.md) · [Frozen source](../../agent_v28.py) · [Manifest](../../agent_v28.json) · [Stage digests](source.json) · [Gate inventory](gate-inputs.json) · [Checks](gates.json) · [Independent inspection](audit.json) · [Source replay](agent-tests.json) · [Distribution replay](dist-tests.json)

Decision `88cc416faeb3de4c0990231f762307c91fbe8a5b` and source `c21d1a354890f98c4671720d53f59d05667893b5` fix [ABRTFGCDL](../v28-plan/summary.json) at 899,667 bytes with SHA-256 `b03b15df23dcaf8c92e04e7e53c177b5dbe4fe76041a9893a2dadecfa182c06c`. The strict byte limit permits 332 more bytes. The [v27 freeze](../../agent_v27.json) is preserved. The layout check verifies the parsed tree and 1,996 compiled units before functional changes. No paid inference or submission took place.

| Function and change | Scope and evidence |
| --- | --- |
| [tools_kept](../../agent_v28.py#L15255) and [carry_out](../../agent_v28.py#L15793) | A reserves one required approval while permitting an initial free query. A two-line order can finish with the buyer's decision at seven available actions. |
| [pick_pages](../../agent_v28.py#L5008) and [carry_out](../../agent_v28.py#L15835) | B counts the approval reserve once. R and T require evidence beyond an increasing price sample at the tested limits. The approval and ordering panels each gain 48 correct purchases. At adjacent limits 24 purchases remain wrong. |
| [act](../../agent_v28.py#L2170) | F and G reject ambiguous manual page charges and retain recognized neutral suffixes. D defers speculative first writes under a pending page obligation. The specific 160-case billing test removes 80 unauthorized debits. New billing grammars require separate tests. |
| [take_fit](../../agent_v28.py#L13644) | C and L distinguish explicit printed currency and simple descriptions from default units and complex charges. The 88-case replacement panel gains 28 correct orders. Eight conflicting currency interpretations remain unpaid. |

In [608 scripted cases](../v28-plan/decisions.csv) correct purchases rise from 180 to 336, wrong purchases fall from 76 to 24 and misses fall from 272 to 232. The release preserves all 180 correct orders and reaches 16 new justified holds. The added 64 buyer contacts are required reviews. Requests drop from 11,512 to 9,888 overall, but cases with at least 40 requests rise from 100 to 116. Unpaid baskets fall from 104 to 24. Across [476 earlier rows](../v28-plan/previous.csv) correct orders rise from 212 to 248 and wrong orders fall from 12 to zero. The tests overlap and cannot estimate race performance.

## Checks and limitations

Both physical source and distribution match 131 groups plus three supplemental checks, 134 groups per file. These include the [instrumented paths](../v28-plan/evidence.json.xz), [currency intervention](../v28-plan/units.json.xz) and [adjacent margins](../v28-plan/margin.json.xz). The 124 inherited groups retain seven strict historical matches and the known `earlier`, `edges` and `panel` deviations under their original predicates. The 144 private repository tests pass.

The [five changed functions](../v28-plan/methods.csv) execute from the public entrypoint. The shared build compares 124 peers, with maximum unpublished structural and prompt Jaccards of 0.390117 and 0.868260. The independent audit covers 520 paths and 497 distinct peers. All 1,133 functions are reachable. No new normalized function or long paragraph matches were found. The inventories were refreshed after fork_2 changed its distribution and fork_4 froze v44 during validation. Their shared files agree and both match the live peer paths at the check.

The [public OpenRouter snapshot](allowlist.json) from [ORO](https://api.oroagents.com/v1/public/inference/models?provider=openrouter) contains 63 entries including all three configured roles. The hard spending limit remains 0.048855. The plan's wording about disabled reasoning was inaccurate. This fork preserves its inherited settings under [the fork rules](../../../../AGENTS.md). Several [request roles](../../agent_v28.py#L1520) explicitly use [low effort](../../agent_v28.py#L136). No provider-level conclusion follows from an offline replay.

From the private repository at this release, run the following. The live option also checks current local peer files, which can change independently.

```sh
P=forks/fork_5/analysis/v28
python3 -IBu "$P/verify.py"
python3 -IBu "$P/verify.py" --source dist/agent.py --live
python3 -IBu "$P/verify.py" --full
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```
