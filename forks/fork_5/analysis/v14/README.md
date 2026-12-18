# fork_5 · v14 build and verification · 18 December 2026

[Decision](../../update-plan-agent-v14-Codex-2026-12-18.md) · [Frozen control](../../agent_v13.py) · [Working source](../../agent.py) · [Distribution](../../dist/agent.py) · [Version file](../../agent_v14.py) · [Version record](../../agent_v14.json)

**Release remains on hold.** The artifact contains 877,172 bytes with SHA-256 `a945c3f4791db0a8d8bf80d3ef832bf71f0a7e320ebdf0b0c65e882e229daf90`. The [source measurements](source.json) start at v13, include the individual experiments and end 10,471 bytes above the control, 22,828 bytes below the size limit. No paid evaluation or submission took place.

## Scope and build findings

[reconsider_edit](../../agent_v14.py#L14978) used to return as soon as the proposed item matched the named properties. The matching branch now considers a lower observed price before [carry_out](../../agent_v14.py#L15130) performs the first addition on that shelf. [priced_order](../../agent_v14.py#L14906) requires one explicit minimum objective, a total budget, a matching quantity and ownership for each line, and recognized request clauses. It withholds advice on an unresolved later condition. [comparable_offer](../../agent_v14.py#L14852) checks the listing facts, stock, price and payment unit. Unknown evidence, an unfinished page or a recognized live reader can stop the new branch. No prompt, model configuration, spending ceiling, automatic substitution, approval rewrite, payment veto or cart retry was added.

A suggestion consumes no store step. It records the shelf and requests a recheck. The next proposal still has to pass the normal write, basket, consent and dispatch checks. The [entrypoint traces](controls.json.xz) include the state, return value, source line and actual store actions. In `verified`, both offers pass at step zero. The first suggestion leaves an empty cart. The accepted edit inserts two units at 7 GBP, then asks about 14 GBP and orders once. An uncertain prior echo never becomes proof of a successful edit through this branch.

The [27 additional controls](challenge14.py) exposed seven suggestions that did not satisfy the design's evidence requirement. The selected planning program had 13 suggestions in these stores. We tested the three corrections separately and together. The labels below apply to these build experiments only.

| Build check | Cause and correction | Suggestions across 27 |
|---|---|---:|
| Original plan | An omitted stock field never entered the per-key check. The third-offer scan skipped zero stock unconditionally and ordered higher amounts numerically across units. | 13 |
| S alone | Require an explicit stock field on the proposed listing as well as the alternative. | 12 |
| C alone | A zero count cannot establish a clear stockout with another availability count, flag, nested stock record or incompatible status. | 8 |
| U alone | Withhold ranking across absent or conflicting currency labels and inconsistent price fields. | 12 |
| **v14 together** | Preserve the verified pair, two exact-stock controls, an independent stockout, a cheaper third offer and a true tie. | **6** |

Each of the six suggestions reaches a cheaper purchase, using one more scripted request and no additional shopper contact. The other 21 preserve the complete v13 actions, requests and outcomes. An abstention can still leave the original expensive choice in place. The seven withheld cases receive no purchase improvement credit. Revert the new matching branch as a unit if evidence checks fail. Retain the previous conflict and missing-field advice.

## Behavior of the distribution

[exercise14.py](exercise14.py) binds the source under test directly into the drivers. The [behavior summary](behavior.json) records the source-dependent digests. The [2,612 stress histories](stress.json.xz) equal every selected row in the [decision ledger](../v14-plan/effects.csv), including request and action evidence, charges and counts. The earlier label inside a reused driver is a comparison key. The source hash identifies the program actually tested.

| Complete catalogue, scripted proposer | Correct purchases | Necessary refusals | Avoidable refusals | Above minimum |
|---|---:|---:|---:|---:|
| v13 | 308 | 90 | 81 | 61 |
| v14 | 336 | 90 | 66 | 48 |

- Among 540 cases the driver proposes a dearer match on 168. Following advice recovers 15 purchases that previously ended in refusal and 13 above-minimum payments. All previously correct outcomes remain. No suggestion fails this store grader. Ignoring advice changes no actual store history. Each partial-page schedule gains five purchases. The 1,079 historical decisions in the stress ledger are identical.
- The 163 ordinary and 163 stale-but-intact baskets each yield 163 correct purchases. All 163 lost-line cases stop. The [earlier paired observations](../v14-plan/twins.json.xz) explain why a repeated additive edit is unsafe.
- In the [full-entrypoint stores](stores.json.xz) all 63 cases with a recognized live reader agree with v13. Without that reader, 12 of 63 change. Nine pay less, one ignores advice, one retains a refusal after denial and one previous 16 GBP payment becomes a refusal when a lower offer reports conflicting prices after insertion. The earlier payment did not prove the required minimum. Neither decision is credited as a recovery. The 29 joint cases and 12 further boundaries reproduce the selected program.
- The [32 historical groups](history.json.xz) retain the 2,786 downstream decisions, 216 property cases with 135 verified purchases, 69 holds and 12 misses, 74 exclusions, 34 independent controls and the 33 spacing checks. The historical proposal projection remains at 14 of 137. Seven of ten original strict comparisons match. `earlier` and `edges` keep their v13 differences. `panel` first differs on `t-ab4b7d1c62/dearer`, where advice replaces an above-minimum payment with a correct order. The original expectations stay intact. All 1,079 decisions in the older continuation and its 64 predicate differences remain. Overlapping schedules must not be added as independent wins.
- In the stress ledger 38 store histories and ten captured model request sequences change. Steps rise by 29, simulated calls by 16, contacts by eight and simulated charges by 16,000 microdollars. The proposer is scripted. Separate full-entrypoint stores without a reader use 518 requests compared with 505. The inherited high-spend case still reaches 48,600 against the unchanged 48,855 ceiling. Real proposer acceptance, latency, cost and qualification remain unmeasured.

## Build gates and reproduction

The [shared builder](gates.json) passed 96 comparisons with [recorded inputs](gate-inputs.json). The highest structural and prompt Jaccard scores against unpublished artifacts were 0.414334 and 0.879246. The [reachable-code audit](audit.json) covers 492 paths and 469 distinct hashes. All 1,128 functions are reachable. There are no new normalized function or long-passage matches beyond public inheritance. The archived winners were read as source only. The [public provider response](allowlist.json) captured during the build contains all three unchanged models among 63 entries. The four private test modules passed 144 tests.

Run from the private repository root. Normal verification checks the immutable build, recorded inputs and paired results. Live mode detects later peer changes. Full mode also replays the store and historical tests in memory.

```sh
python3 -IB forks/fork_5/analysis/v14/verify.py
python3 -IB forks/fork_5/analysis/v14/verify.py --source dist/agent.py --live
python3 -IB forks/fork_5/analysis/v14/verify.py --full
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```

[build14.py](build14.py) runs the shared builder and reachable-source checks. Before release, test real outputs on authorized independent interfaces, audit vetoes and successful orders, check full-run cost including validator charges, and assess qualification and main-race behavior separately. There is no inference of a paid score from these simulations.
