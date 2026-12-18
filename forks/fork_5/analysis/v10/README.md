# fork_5 · v10 build and verification · 18 December 2026

[Plan](../../update-plan-agent-v10-Codex-2026-12-18.md) · [Source](../../agent.py) · [Distribution](../../dist/agent.py) · [Builder checks](gates.json) · [Input digests](gate-inputs.json) · [Comparison](audit.json) · [Verifier](verify.py)

The baseline is [frozen v9](../../agent_v9.py) at `99ea234ef238fe4dfa5dc696a92f34415a6b856f`. The plan and its observations are pinned to `2a4887cca2d0742ff1d2639d16cf8d7094182790`. The build is 852,898 UTF-8 bytes, SHA-256 `a440004065b50b7faa932db829fe39ca3614fa04133a2944739f34ad266703d7`. It grew by 3,337 bytes. Another 47,101 bytes would fit under the exclusive 900,000-byte limit.

## Decision changes

1. [Runtime.act](../../agent.py#L2125) requires an exclusive basket reader, an unambiguous supported name and description, a closed parameterless schema and an empty argument object. This applies to the automatic inspection, the existing confirmation path and buyer requests. The existing stricter timing, approval, role and response checks for `verify_echo` remain in force. A numeric zero in a schema cannot stand in for the JSON Boolean false.
2. [CartLines.learn_units](../../agent.py#L11578) excludes three availability labels from learning. [CartGate.read_basket](../../agent.py#L10535) validates them separately against the independent ordered count and known stock. Counts must agree and be integers. [CartLines.unit_counts](../../agent.py#L11568) uses the same exclusions in its fallback scan. This fifth changed method closes an additional path found during implementation. With only five available units on a line, the old scan returned five ordered units. The new scan returns no observed count. The local estimate can still support display, while payment needs independent quantity evidence.
3. [CartGate.collect_fields](../../agent.py#L10696) binds a narrow affirmative instruction at the end of the English request to a unique observed key for one requested item and category. It preserves conflicting values as unresolved and excludes questions and nonspecific values such as “any”. It runs within the existing exact-property workflow before cart changes, approvals, receipts and outstanding field questions. Existing checks use the same field evidence for a proposed alternative and for payment. Neither a profile nor a model summary creates a requirement.

The plan's broader price advice, unconditional retries, early exits and retention of evidence after a stock change remain excluded. Model choice, prompts, pricing, approval rules, ending control and budget settings are unchanged.

## Behavioral evidence

[Exercise runner](exercise10.py) · [Paired histories](../v10-plan/effects.csv) · [Reference summaries](../v10-plan/summary.json) · [Independent inputs](extra10.py) · [Traces](additional.json)

The verifier runs the supplied source through isolated scripted transports. It compares the full observations against the selected histories from the plan, then records their counts and digests. The additional tests include eight two-item stores under both versions, twelve reader checks and fourteen instruction boundaries. Each of the eight entrypoint histories traverses all five changed methods. Three valid two-item payments return. An order previously paid because availability equalled the missing ordered count stops. Contradictory, insufficient and fractional availability all hold.

| Set | Replayed outcome |
|---|---|
| [105 reader histories](read.json) | All 18 risky mock calls stop. Payments fall from 56 to 49. Six involved a consequential reader and one lacked a description. All six delayed valid reads survive. Model requests increase from 2,468 to 2,692. |
| [57 stock histories](stock.json) | Six valid purchases return. Eleven unreliable payments stop. The three other previously sound orders still pay. |
| [216 property histories](terms.json) | All 105 verified purchases survive, 21 more become verified and 48 unsupported payments stop. There are 126 verified purchases, 15 unsupported purchases, 57 correct holds and 18 feasible refusals. |
| [69 additional planned probes](edges.json) | Ten supported direct calls across the two property states and four supported names pass. Withdrawal, conflict, approval and changing stock controls match. |
| [2,612 decisions](panel.json) and [8,091 earlier decisions](restored.json) | All records match. The older schedules reuse the same underlying tasks. |
| [Stores](stores.json), [sequences](chains.json), [extra cases](extras.json) and [prior checks](earlier.json) | The 37 stores match the selected trial. Relative to v9, 35 are identical, the adequate reserved line pays and the short line remains held. All 25 sequences, 12 selected interactions, additional v9 controls and earlier histories match. Two nested digests containing the source hash are rederived for this artifact. |

The private candidate structure, agent, runtime and model suites passed 144 tests. The [public provider list](https://api.oroagents.com/v1/public/inference/models?provider=openrouter) was [captured during the build](allowlist.json). All three configured names are present among 63 entries. The fixed ceiling remains 48,855 microdollars. The peak in the three primary schedules was 41,000 scripted microdollars.

## Source integrity

The [build runner](build10.py) uses the shared fork builder and rechecks every input hash. The peer inventory changed during the initial verification. The final gate and source audit use refreshed inputs. The builder completed 88 comparisons. The reachability audit measured 484 paths and 462 distinct source digests. All 1,124 functions remain statically reachable. The audit found no new normalized function or long paragraph matches beyond public inheritance. Against the public parent, structural Jaccard is 0.838011, candidate containment 0.870637, parent containment 0.957196 and prompt Jaccard 0.981473. There are 1,002 identical normalized functions.

## Release limits

Release remains on hold. The remaining property cases, previously recorded 163 missing-line refusals, 61 nonminimum orders and 81 price-related refusals are distinct measurements on overlapping schedules. They cannot be combined into an estimated failure rate. The stricter reader rule can reject valid opaque aliases. Repeated blocked proposals still use model requests. The tests simulate buyer behavior, tool responses and charges. They establish no paid performance, run-cost projection or server acceptance. No paid v10 evaluation or submission occurred.

## Reproduction

Run in the private ORO checkout. Use `--live` only while the peer inventory is unchanged. Before release, repeat the comparison against the then-current inventory. Keep the historical gate files immutable.

```sh
python3 -IB forks/fork_5/analysis/v10/verify.py --source dist/agent.py --live --workers 4
python3 -IB forks/fork_5/analysis/v10/verify.py --full --workers 4
python3 -IB forks/fork_5/analysis/v10/build10.py audit
PYTHONPATH=/tmp/oro-private-test-deps python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py
```
