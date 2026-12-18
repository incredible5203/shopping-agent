# fork_4 v12 implementation · December 18, 2026

**The [source](../../agent.py) and [distribution](../../dist/agent.py) match the [selected PDHUBR experiment](../../update-plan-agent-v12-2026-12-17.md). Hold release.** The new evidence supports withholding specific unsafe transmissions. It does not show a gain in live purchases or race score.

| Reference | Revision or SHA-256 |
| --- | --- |
| [Frozen v11](../../agent_v11.json) · 841,425 bytes | `84e4b08b0f274b71e7f84118694fc8c52f64e9ee` · `d53a7c1b7f58701092aa531f069dc9bb329605899100d03cc7732c315710f7d4` |
| [Approved plan](../v12-plan/README.md) | `bdca74becc4f826f00cbb1acb897155ea57c9650` |
| Source commit · 844,626 bytes | `d32e67976c02ff2f36559738323cd4633b79704b` · `6c32d4382c228ea1ad51bf885e5086a98fa653c0af54a4724aeea4f61ed74c01` |

## Change and rollback boundaries

The [dependency inventory](../v12-plan/out/dependencies.json) applies to these exact bytes. Only `Runtime.act` and `CartGate.payment_warning` changed. The new [current_warning](../../agent.py#L10110) checks for a simple current order with no earlier terms. It grants no consent. Search, inspection, ranking, questions, consent lifetime, prices, stock handling, model calls and budget policies retain their existing implementations.

| Guard | Condition and effect | Preservation requirement |
| --- | --- | --- |
| P and D | At the [first enrolled receipt](../../agent.py#L2211), a missing step can still carry affirmative payment evidence or a [corroborated discontinuation](../../agent.py#L10118). Block the same order. Only P also marks the basket pending. | Exclude malformed and displaced indices from the extension. Preserve requested status checks, permitted retries and acknowledgments. |
| H | An [unchanged unit edit](../../agent.py#L2164) can repeat a previously disclosed financial warning. Retain the pending order and advance the existing veto one operation when the approval, step, price, currency, receipt and basket still agree. | Do not extend through changed terms, new evidence, an intervening operation, changed items or stale consent. |
| U | [Explicit stop instructions](../../agent.py#L2224) can apply after an early step anomaly under a typed pending or failed response without terms. | Keep an instruction to stop separate from a request to check status or a prescribed ending. |
| B | [Simultaneous retry and exit bans](../../agent.py#L10166) on an explicit pending receipt protect the current position. | Preserve later authorized corrections. |
| R | A [reversal warning](../../agent.py#L10169) leaves the second status or payment call available. Only the exact [repeat on the fourth response](../../agent.py#L2225) blocks the immediate [decline](../../agent.py#L2150). | Retain permissible polling and required closure. The independent planning generator calls R by the name W. |

The [six traced paths](out/flow.json) exercised each new effect in both physical files. Initial actions and arguments through the first payment matched v11. H uses a prescribed edit and R a scripted second receipt. Withholding an operation and reaching a neutral exit earn no purchase credit. A new violation, lost valid outcome or unexplained resource increase calls for removing the responsible change and retesting its interactions. Restore the frozen v11 pair if a shared writer or reader cannot be isolated.

## Regression evidence

| Check | Observations on each file |
| --- | --- |
| [Source](out/source.json) and [distribution](out/distribution.json) | All nine retained suites matched. Of 523 observations, 504 of 511 graded decisions were correct. There were 211 valid orders, zero prohibited orders under these grades and 2,367 scripted requests. All 37 approval variants, four interactions, 27 execution traces and 16 post-attempt records matched. |
| [Isolation](out/isolation.json), [receipt types](out/receipts.json) and [earlier controls](out/legacy.json) | The 153 crossed cases retained all 41 permissible probes. Only the four planned missing-index cases changed. The earlier 406 decisions retained 99 requested retries, 16 required exits and 12 bad repeats. All 72 earlier cart states matched. Nine receipt forms qualified and 73 were excluded. |
| [Source execution](out/execution-source.json) and [distribution execution](out/execution-distribution.json) | Reproduced 438 dispatch histories, 48 late cases, 48 earlier holds, 96 scheduling episodes and 90 billing cases. All six outstanding bills settled once with zero remaining reserve. The USD 0.0489 ceiling and customer-message limits were unchanged. |
| [Source history](out/history-source.json) and [distribution history](out/history-distribution.json) | Preserved all 74 historical replay boundaries, with 65 exact episodes and 44 credited outcomes among them. The other nine histories stop at their boundary. No new marker appeared in 82 historical attempts. The seven lost v0 purchases remain unresolved. |
| [Stock and price controls on source](out/selection-source.json) and [distribution](out/selection-distribution.json) | Reproduced the [22 stock cases](../v12-plan/out/supply.json), [50 substitution cases and 12 negative checks](../v12-plan/out/reversal.json) and the bounded recorded examples. Broader stock and price rules still lose valid decisions. Neither was adopted. |
| [Paired timing](out/timing.json) | After warm-up, eight alternating rounds over 21 cases gave median per-case CPU changes of +0.2853 ms on source and +0.4166 ms on distribution. Elapsed changes were −0.3681 and +2.2530 ms. The separate limits workload changed by +1.3504 and −0.6713 ms. All medians met the 20 ms review threshold under shared load. |

The initial prefix runner imported a same-named module from the matrix test. Both attempts stopped before comparison. The [runner](retained.py) now loads that dependency only for the matrix. The two complete prefix runs passed. No agent bytes or grading thresholds changed.

## Independent observations

The panels below overlap. Counts are separate. The independent reports retain locks and aggregate results. The case inputs, grading implementations and individual traces stay outside the repository.

- **[Approvals](independent/approval/README.md)**. The 486 new cases reduced prohibited repeats from 16 to zero. All 18 ordinary purchases, 18 denials, 60 polls or recoveries, 12 required acknowledgments and 3,990 scripted calls survived. Two of 246 preservation labels changed because an intended currency mismatch assigned the active currency again. Both original failures remain recorded. In the separate 96-case follow-up all 64 preservation checks matched. The 48 true missing or mismatched currency cases still sent two payment commands each on both versions. Floating-point quantities also left twelve repeats in eighteen examples.
- **[Transfers and basket state](independent/transfer/README.md)**. Of 218 autonomous entries, 32 replaced a prohibited repeat with a neutral exit. Completion stayed at 140. Across 324 prescribed continuations, 76 repeats and 26 harmful exits were withheld. All 46 valid recoveries and 278 preservation histories matched across both groups. The 44 stopped prefixes include eight attempts beyond the allowance. Six prescribed tails reached an additional edit. No autonomous trace gained an edit.
- **[Service and endings](independent/receipt/README.md)**. Of 410 new histories, harmful exits fell from 48 to zero. All 114 supported outcomes and 54 relevant endings survived. Open histories rose from 66 to 114. Scripted requests fell from 4,090 to 4,058. On the earlier 3,735 histories, harmful exits fell from 130 to 61. All 1,213 supported results and 340 relevant endings survived. Open histories rose from 904 to 1,001. None of the newly open histories receives completion credit. The overlapping 115-case state review allowed all 28 follow-up operations after a reversal notice and observed four actual decline vetoes.

Resolve the remaining clock conflicts, untrusted monetary evidence, missed service and open histories before inferring broader safety. The seven prior purchase gaps include four cases with no spare step, two missing proofs of an excluded service and one intervening inspection. No paid run, external registration or change to the [v11 operator submission](../../../../notes/submissions/fork4-v11-ridge-hot2-2026-12-17/README.md) occurred.

The earlier transfer review reproduced all 22 historical groups with the six planned changes among 6,831 observations. In the 548-case group one pair of concurrent scripted requests arrived in reverse order on the distribution. All subsequent requests, store actions, customer messages, costs and outcomes matched. A separate rerun reproduced the expected order. Both hashes are in the [aggregate](independent/transfer/aggregate.json). Two existing step overruns in that permissive simulator remain unresolved. The [approval replay](independent/approval/replay.json) reproduced all 25 earlier objects on both files and ten directly on the frozen control.

## Build evidence and reproduction

The [shared check](out/build.json) passed all 407 comparisons. The build adds 3,201 bytes with 55,373 usable below the strict 900,000-byte limit. The [source](out/originality-source.json) and [distribution](out/originality-distribution.json) each had 1,360 of 1,360 definitions statically reachable, 97 peer records and zero unexplained matches. The distinct peer count rose from 83 to 84. Substituting just the two working fork_2 files from the plan revision in the static comparison reproduced the old peer table digest. The public comparison uses static analysis only.

Run from the private repository at the build revision with CPython 3.12 and assertions enabled. [Verification](verify.py) reconstructs the plan and verifies the hashes, saved outcomes and independent evidence in the [checked report](out/verified.json). The [builder](builder.py) regenerates the distribution and the initial shared report from the committed source. Rerunning the experiments requires the separate offline replay data. Peer inventories and timing samples may change.

```bash
set -eo pipefail
f=forks/fork_4
z=$f/analysis/v12-build
paid=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
for test in isolation flow
do
    python3 -IB "$z/$test.py" | cmp - "$z/out/$test.json"
done
for test in receipts legacy
do
    python3 -IB "$z/checks.py" "$test" | cmp - "$z/out/$test.json"
done
python3 -IB "$z/checks.py" timing
for label in source distribution
do
    path=$f/agent.py
    if [ "$label" = distribution ]; then path=$f/dist/agent.py; fi
    for test in execution selection
    do
        python3 -IB "$z/checks.py" "$test" "$label" "$paid" | cmp - "$z/out/$test-$label.json"
    done
    python3 -IB "$f/analysis/v1-build/originality.py" "$path" --workers 2 --cache /tmp/oro-f4-v1/v6-peer | python3 -IB "$z/retained.py" "$label" static
    for test in panels prefixes matrix interactions decisions limits trace
    do
        python3 -IB "$z/retained.py" "$label" "$test" "$paid"
    done
    python3 -IB "$z/retained.py" "$label" history "$paid" | cmp - "$z/out/history-$label.json"
    python3 -IB "$z/retained.py" "$label" collect
done
```

Compare the two collected reports with their saved counterparts, allowing only for measured timings. End each historical replay at the first changed or unavailable request. Never supply the prior response after that boundary.
