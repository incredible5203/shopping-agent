# fork_4 v8 · Size reduction and offline experiments

[Decision and rollback plan](../../update-plan-agent-v8-2026-12-17.md) · [Verification summary](verified.json) · [Independent results](independent/README.md)

**Only block indentation changed in the working agent.** The functional experiments use disposable files. All tests are local. Recorded model responses are reused only while the original request matches. No new paid evaluation, qualification, v8 freeze or submission took place.

## Lineage

| File or experiment | UTF-8 bytes | SHA-256 |
| --- | ---: | --- |
| [Frozen v7](../../agent_v7.py) | 899,791 | `b1c9cf1ea92d57ca68a53e187577cc4cc66e8dc0e27e3aa3bdf685d1660017f9` |
| [Current source](../../agent.py) and [distribution](../../dist/agent.py) | 825,901 | `ddec1999f4526aedb404640170cb3389bb159bc697ea50095d8bae046512002b` |
| Retry only | 828,576 | `c6e2f54c4c982d12ccca00746597a0f5ddb3704a08c058ca71cfec026d8226aa` |
| Scheduling only | 825,982 | `37c35122a5db97c871ecfd464ff04043d2692e6326ae251744a915cf9680c9aa` |
| [Combined trial](trial.json) | 828,657 | `8ae0961b2a748142b5e4e01f35da8ea02c08a3129d6a930beecd5d27b574826f` |

The [v7 verification](../v7-build/out/verified.json) was repeated before freezing. Source input `3714ddfa0fc57a7a2297aa987a26ecfe7cfe1426` produced build `38ad41b07b9bf3d2de76e65afa9e205dc820400f`. The [freeze record](../../agent_v7.json) names `50e6928decb90bb432e1e88f86d2ff4f49354e35` because another line advanced the repository during the scan. The complete fork_4 tree was identical across those two builds. The [shared gate](../../dist/gate-v7.json) passed 405 comparisons. Commit `2898505a4411b2a5d4724e724bfb8180f65ff2f1` preserves the frozen files. The compact source is committed at `d631f297d6f2da170629093c4f7f6a396f6250fc`.

[Capacity](capacity.py) derives eligible block levels from Python tokens and protects multiline literals. [Results](capacity.json) retain 16,874 lines and 224,144 tokens after normalizing indentation. Only leading spaces on 14,829 lines changed. Three spaces saved 36,945 bytes. Two saved 73,890 and left 74,098 usable bytes below the exclusive size ceiling. [Recursive code comparison](../v6-plan/layout.py) checks instructions, typed literals, line mapping and exception regions. Column offsets change. Source and distribution match byte for byte.

## Evidence and limits

- [Build](out/build.json) passed 405 comparisons. Worst unpublished structural and prompt Jaccard values were 0.440880 and 0.784258. Separate scans of [source](out/originality-source.json), [distribution](out/originality-distribution.json) and [trial](out/originality-trial.json) covered 95 peer records with 81 distinct hashes. No unexplained matches or new method collisions appeared. Static reach was 1,353/1,353 for compact and 1,355/1,355 for the trial. A static scan cannot establish live execution.
- [Source](out/source.json), [distribution](out/distribution.json) and [combined trial](out/trial.json) repeat the [v7 controls](../v7-build/README.md). Each preserved 504/511 graded decisions, 12 ungraded records, 211 valid orders, zero prohibited orders on this panel only, 2,367 scripted requests and nine suite digests. Both compact files retained all compared actions and requests. The combined trace separately allowed 30 fewer requests after existing holds. The measured median overhead stayed below the 20 ms review threshold.
- Checks include 37 approval variants, four interactions, 44/80 search, 129/173 inventory, 32 inventory entries, 20 crossings, 29 choice entries, 71 additional entries, 13 choice states, 24 and 26 replacement decisions, 60 terminal entries, 90 terminal probes, 104 notices and 24 re-entries. The historical prefix panel preserved 65 exact endings and nine stops at changed model requests. These comparisons retain existing failures.
- [Dependency inventory](dependencies.json) identifies the changed methods and indexes static callers, shared field accesses and mutations in the combined trial. Line numbers in this index refer to the reconstructed trial. [First changed operations](dispatch.json) include execution counts for the two added methods. [Sequence probes](sequence.json) stop before a fourth response and show that the proposed guard can miss a malformed step. [Scheduling](economy.json) isolates post-hold savings, premature stops, required endings and accounting for previously started work.
- [Retry experiments](retry/README.md) compare 24 variants. The full combined trial covers 1,385 observations. [Purchase gaps](losses/README.md) isolate reserve, service and inspection failures. [Independent review](independent/README.md) compares 2,240 observations on the frozen control, compact copies and both proposals. The data include protected controls, overlapping cases and deliberately enriched response tests. Each report gives its own denominators. Do not pool them.
- [Exposure](exposure.json), [recorded ranking and retry checks](history.json) and [choice wording](choice.json) retain failed alternatives. Neither proposed change reached the recorded prefixes. Outside those histories, 156 prohibited repeats in 174 entry cases and 51 in 258 dispatch cases remain in the trial. A blocked transmission or a neutral ending alone earns no purchase credit.

## Reproduction

Run from the private repository with CPython 3.12 and assertions enabled. [Verification](verify.py) reconstructs the source and trial, compares Git objects, recomputes the dependency inventory and checks saved results and counterexamples. It writes disposable source under `/tmp/oro-f4-v1/v8-plan`. The pinned v7 verifier requires a checkout of the v7 build. The following commands target the compact checkout.

```bash
set -eo pipefail
f=forks/fork_4
z=$f/analysis/v8-plan
python3 -IB "$z/capacity.py" | cmp - "$z/capacity.json"
python3 -IB "$z/retry/retry.py"
python3 -IB "$z/anatomy.py" | cmp - "$z/dependencies.json"
python3 -IB "$z/anatomy.py" --trace | cmp - "$z/dispatch.json"
python3 -IB "$z/sequence.py" | cmp - "$z/sequence.json"
python3 -IB "$z/economy.py" --combined | cmp - "$z/economy.json"
python3 -IB "$z/choice8.py" | cmp - "$z/choice.json"
python3 -IB "$z/verify.py" | cmp - "$z/verified.json"
```

For the full local replay use the protected v2 recordings. [Preservation](preserve.py) uses the prior runners with the actual candidate in the selected arm. Comparator arms stay pinned. Run each check in a fresh interpreter. The collected timing samples vary. Historical requests never go to a provider.

```bash
paid=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$z/history8.py" "$paid" --trial | cmp - "$z/history.json"
python3 -IB "$z/exposure.py" "$paid" | cmp - "$z/exposure.json"
for label in source distribution trial
do
    path=$f/agent.py
    if [ "$label" = distribution ]; then path=$f/dist/agent.py; fi
    if [ "$label" = trial ]; then path=/tmp/oro-f4-v1/v8-plan/trial.py; fi
    python3 -IB "$f/analysis/v1-build/originality.py" "$path" --workers 3 --cache /tmp/oro-f4-v1/v6-peer | python3 -IB "$z/preserve.py" "$label" static
    for test in panels prefixes matrix interactions decisions limits trace
    do
        python3 -IB "$z/preserve.py" "$label" "$test" "$paid"
    done
    python3 -IB "$z/preserve.py" "$label" collect
done
```

The [build wrapper](builder.py) invokes the shared all-public builder on the committed compact source. Running it rewrites the distribution and build report. Peer counts can change as other lines advance. Private independent runners and traces remain outside Git. Their aggregate records, input hashes and reproduction limits are documented in the three review directories. A saved-result comparison alone does not rerun those panels. Recheck both actual files and commission fresh independent controls before adopting any functional trial.
