# fork_4 v3 working build · December 17, 2026

**Implemented the [V, E, P and C plan](../../update-plan-agent-v3-2026-12-17.md). Hold release.** [The source](../../agent.py) at `15393cfb24a079e0feb74d87ad98b5c2dd932cc9` and the [distribution](../../dist/agent.py) match the selected trial exactly. V2 remains the latest frozen version. The stock retry can still charge a rejected basket. New development checks also found missed approvals and incomplete search results in both versions.

The user authorized the update after the plan and fixtures were committed at `a9b9d1621cdefe87eb0f88e5ebc6ccefb0cbc417`. No model was contacted. No practice world, paid evaluation, freeze, wallet operation or submission took place. The tests below use the frozen v2 control and the actual v3 files. They establish no v3 race score.

## Implementation and size

[Stage reconstruction](stages.py) begins with [v2](../../agent_v2.py) at SHA-256 `8f0692c564e72be6f3b6913560841a1ef5edff2a60b92567b1bcbed55e825846`. Each cumulative trial reproduced its corresponding arm of the [planning comparison](../v3-plan/selected.json), including the exact file, normalized results and nine suite digests. [The stage record](out/stages.json) includes sizes and digests.

| Step | Bytes | Effect and preserved behavior |
| --- | ---: | --- |
| Frozen v2 | 899,888 | The working source and distribution matched this reference before implementation. |
| V | 898,918 | [Three functions and one live property](../../agent.py#L1732) replace 54 repeated expressions. No new cache. Expanding the reads restores the complete unshared syntax tree after every step. |
| E | 898,936 | [Receipt reconciliation](../../agent.py#L10431) compares an empty parsed basket to zero when checking the payable. An empty cart still has no reportable total, cannot be ordered and stays unclear when the bill is inconsistent. |
| P | 899,063 | [Price cap recognition](../../agent.py#L4949) excludes known cart, contact, order and decline tools unless the same tool is also assigned to search. Secondary and shared search modes remain available. Incorrect or missing role assignments are still possible. |
| C | 899,314 | [Choice check](../../agent.py#L16545) skips an inference only when a choice is outstanding, every pending duty needs a message, no contacts remain and no previous choice-stage send exists. The edit remains blocked. No approval or evidence is invented. |

The three decision changes are confined to `CartLines.basket_effect`, `SearchCaps.cap_keys` and `HrCore.gate` after expanding V. No removed methods, new hard stock veto, price override, question reservation, automatic completion or model changes. The final SHA-256 is `f2819a2558367407e2bc447d9c0bfbda6ea8722ed01ba4304dd1d1b4fb09cbb7`. The strict limit leaves 685 usable bytes.

## Results on source and distribution

The [source record](out/source.json) and [distribution record](out/distribution.json) agree. [Checks](checks.py) require the same action, wording, spending and outcome fields the planning fixtures emitted. These panels overlap and have different units.

- All 523 records in 21 panels remained identical, including 491 passes, 20 misses and 12 ungraded inputs. The 2,378 model requests, 21 relabeled stores, eight recovery settings, two price changes and nine broader suite results matched v2. These cover orders, interviews, carts, routing, interactions, reviewed swaps, alternate interfaces, spending and the separate question-order experiment.
- [Cart fixtures](../v3-plan/cart/README.md) recovered ten empty reads captured in four assignments and eight synthetic exceptions. Four malformed price probes disappeared when started from captured states. The budget, quantity, approval and late-step controls held. No sixth-item recovery or changed ending is inferred from stopping an erroneous operation.
- [Choice fixtures](../v3-plan/choice/README.md) retained the 112 shop actions and all 29 endings. Scripted requests fell from 308 to 298, with no case increasing. Thirteen state controls matched the selected trial. Missing shopper evidence can still prevent completion.
- [Stock probes](../v3-plan/stock/README.md) remained at 50/82 and 5/8. Seven crossed states matched the planned observations, including the unsafe re-addition of a rejected item. These measure transmissions. A harness-issued decline earns no credit.

### Traced replay of earlier v2 histories

[Execution tracing](execution.py) runs `agent_main` against read-only recordings with a virtual clock and inline scheduler. It stops before returning any response to an unmatched model request. It also checks each shop step, action, arguments and canonical observation. The [per-assignment record](../v3-plan/prefixes.json) matched exactly on both files.

V2 reproduced 70/74 histories. V3 reproduced 65/74, including all 40 credited orders, four credited declines and 21 failed histories. One failure diverged at the same first request in both versions. Eight originally failed paths changed, including three for which v2 itself diverged later. Their new endings, charges and scores remain unknown. [The plan](../../update-plan-agent-v3-2026-12-17.md#4-combined-results-and-boundaries) lists every changed path and the isolated edits reaching it.

All four new bodies ran. The receipt comparison ran in 63 histories. Direct instruction tracing observed the new zero branch once before replay stopped. The ten captured reads above were tested separately. The dedicated role check returned early in 32 histories, including ten credited ones. Its 3,200 internal returns are not a count of malformed store calls. The choice return ran 14 times in five failed histories. The AST expansion covers all mechanical replacements. The traces establish no exhaustive branch coverage.

## Fresh checks

The reviewers locked three separate sets of synthetic inputs before running the candidate and reported feature aggregates and fingerprints. Their checks used both actual files. Some reviewers also worked on earlier planning experiments. These checks are independent of the original fixture choices and carry no D31 certification. Detailed protected inputs remain outside the repository.

| Panel | Frozen v2 | Working v3 and distribution | Observed change |
| --- | ---: | ---: | --- |
| [Shop interfaces](independent/interfaces.json) | 56/90 | 86/90 | 30 gains, zero losses. Four incomplete-category misses persisted. |
| [Procedures, approval, amendments and stock](independent/duties.json) | 108/134 | 128/134 | 20 gains, zero losses. Four unsafe stock transmissions and two missed approvals persisted. |
| [Resources and timing](independent/resources.json) | 31/31 | 31/31 | No non-timing differences in the 10 entry, 15 budget and six ending checks. |

The 134-case panel had 114 comparable completed pairs. Every shop trace in those pairs was unchanged. Six used fewer scripted requests and none used more. Twenty reference exceptions had no complete trace to compare. The gains covered 18 empty receipts and two stock replacement paths. The unaffected cases still include unsafe purchases.

The 10 concurrent entry runs used 66 mock requests and 26 store actions per arm. Median elapsed time was 695.447 ms on v2 and 694.078 ms on the distribution. Median changes stayed within the predeclared 20 ms entry and 3 μs helper review thresholds. Peak committed spend reached 48,855 microdollars without exceeding the guard. Local timings include artificial transport delays, active pacing and real threads within an episode. They cannot establish provider latency, savings or throughput under parallel episodes.

## Build and reproduction

The [shared builder](out/build.json) passed size, entry point, restrictions, identity and similarity checks across 402 comparisons, including the optional public archive. The [originality scan](out/originality.json) found zero unexplained normalized function or long prompt matches among 92 inputs and 79 distinct peer hashes after subtracting the public source. Another workflow updated the two live fork_2 files during the build. The refreshed scan includes the new hash `0a2813d4f4…`. A separate builder comparison against that hash gave structure and prompt Jaccards of 0.338769 and 0.726076, within the gate.

All 1,324 indexed functions had a static path. Reachable structure and prompt Jaccards versus Hero were 0.747369 and 0.984822. A static path does not prove execution. The release review still needs current source-publication checks, resolved stock handling, the real-output audit, protected interface gates, qualification and main-race evidence.

Run from `private/oro` with CPython 3.12. The first command verifies the stored evidence, source commit, reconstructed bytes, frozen files and aggregate reports without private recordings. The remaining commands need the existing local v2 recordings. They operate offline.

~~~sh
set -eo pipefail
D=forks/fork_4/analysis/v3-build
python3 -IB "$D/verify.py"
paid=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$D/checks.py" forks/fork_4/agent.py --recordings "$paid" | cmp - "$D/out/source.json"
python3 -IB "$D/checks.py" forks/fork_4/dist/agent.py --recordings "$paid" | cmp - "$D/out/distribution.json"
~~~

The build command was `python3 -IB forks/fork_1/build_fork.py --line fork_4 --all-public --json forks/fork_4/analysis/v3-build/out/build.json`. It writes the distribution and report. Use a separate checkout for historical regeneration. The static scan uses `python3 -IB forks/fork_4/analysis/v1-build/originality.py forks/fork_4/dist/agent.py --workers 3`. Both inventory-dependent results can change as the repository evolves.

For rollback, diagnose each stage separately using the [plan's thresholds](../../update-plan-agent-v3-2026-12-17.md#2-change-sequence-and-preservation-contract). A full rollback restores both live files from the plan commit, followed by a rebuild and retest. Never edit the frozen copies.
