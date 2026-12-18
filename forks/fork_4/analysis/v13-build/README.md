# fork_4 v13 implementation · December 18, 2026

**The [source](../../agent.py) and [distribution](../../dist/agent.py) implement exactly the [CNQELVMU plan](../../update-plan-agent-v13-2026-12-18.md). Keep release on hold.** The extra safeguards address specific checkout histories. The historical comparison provides no new credited purchase or race score.

| Pin | Reference |
|---|---|
| [Frozen v12](../../agent_v12.json) | `68f0d4c727a6e78f767322ee6e34f50215dde137` · 844,626 bytes · `6c32d4382c228ea1ad51bf885e5086a98fa653c0af54a4724aeea4f61ed74c01` |
| [Planning experiment](../v13-plan/out/verified.json) | `3753f92fc9d4c2fef6e57fbbfcb87a638d975b60` |
| Working source commit | `e323c2dbb0794cd89db41578a110614b795ea0dd` · 849,080 bytes · `2e7b0c96d12328676388ab6bc72c0c2fb015023c2ac9832486c48d35f2d3af6e` |

## What changes during execution

The [dependency inventory](../v13-plan/out/anatomy13.json) applies to these exact bytes. Six existing definitions change and two reply predicates share the previous grammar. The [flow checks](out/flow.json) start from `agent_main` and prescribe a competing action after the first checkout. All eight effects reproduced on both paths with identical commands, arguments and request counts through the first order.

| Change | Evidence and effect | Removal condition |
|---|---|---|
| C, N, Q | An ordinary approval can leave [a receipt marker](../../agent.py#L10434) for one conflicting or missing cart currency, or a numeric 1.0 quantity. The exact affirmative receipt now protects an unchanged cart. Limited permission retains the old strict predicate. | Undo the affected variation on a changed first authorization or lost valid poll. |
| E | [The edit ordinal](../../agent.py#L2164) can agree with the single request actually sent while the local history is ahead. In the permissive test, the reply repeats the disclosure at the index sent. The veto advances to position four. | Remove the additional clock proof on a changed price, scope or instruction reaching the carry. |
| L | [Physical exhaustion](../../agent.py#L2265) overrides a rollback after the last in-budget purchase. V12 attempted an extra ending. The bounded shop refused the excess request. V13 reports zero remaining. | Remove the override if it suppresses an in-budget action or alters an earlier plan. |
| V, M | The second pending warning can still be a required poll. [Only a repeated warning](../../agent.py#L2256) with the matching history withholds the decline at position four or five. The latter includes a confirming cart edit. | Remove the new reply scope or edit carry, respectively, on a missing correction or required close. |
| U | [First-delivery evidence](../../agent.py#L2171) with literal false and the exact edit, inquiry and payment sequence preserves the positive receipt even with delivery metadata. It grants no authority. | Remove U on a cached response, changed first purchase, lost required follow-up or unknown schema reaching the new guard. |

The tests distinguish a blocked proposal, a transmitted command, a neutral exit and a credited purchase. A prescribed continuation demonstrates what the action gate permits. It cannot establish that the agent would have proposed it autonomously.

## Physical comparisons

- [Source](out/source.json) and [distribution](out/distribution.json) use the nine original suites and unchanged grading. They preserve 523 observations, 504 of 511 graded decisions, 211 valid orders, zero prohibited orders in these suites and 2,367 scripted requests. All 37 approval variants, four interactions, 27 trace and 16 post-attempt controls retain their original decisions. [Receipt types](out/receipts-source.json) test nine accepted and 73 excluded values on each file.
- The [runner](physical.py) selects the physical pathname in place of the chosen experiment. It checks full result equality before retaining digests. Both paths reproduce [406 earlier decisions](../v13-plan/out/final-prior.json), [153 intersections](../v13-plan/out/final-intersections.json), [dispatch, scheduling and accounting](../v13-plan/out/final-replay.json), [216 delivery combinations](../v13-plan/out/final-interface.json), [the seven v0 gaps](../v13-plan/out/final-cases.json), [stock](../v13-plan/out/supply.json) and [price](../v13-plan/out/reversal.json) controls. Twelve adverse repeats in the 406 and ten residual intersections remain. A diagnostic hold need not end in a purchase.
- The [recorded prefixes](out/coverage.json) match on both files. Of 74 assignments, 40 credited orders, four credited declines, 16 uncredited orders and five uncredited declines ran to the same endpoint. Nine ended at a replay boundary. All 82 payments carried the literal first-delivery marker. None had only four tools. Of 26 unfinished orders, 17 occurred in ultimately credited orders. Two histories immediately sent another purchase, one of them credited. Blanket retry suppression would therefore affect known positive paths. On five bounded histories, all 14 calls to the choice gate preceded a cart and came after the last available contact. The replay cannot supply a new buyer answer. No paid response was reused after divergence.
- [Shared verification](out/build.json) passed 408 comparisons. The candidate adds 4,454 bytes and leaves 50,919 usable bytes. Both [source](out/originality-source.json) and [distribution](out/originality-distribution.json) have 1,362 statically reachable definitions out of 1,362 and no new unexplained local matches across 98 records. [Recomputing the peer table](out/peers.json) with just the two working fork_2 inputs from the approved planning revision restored the old 84-hash digest from the build's 85 distinct hashes. No peer file was modified.

## Independent observations

The separate comparisons use protected inputs and fixed original labels. Their denominators overlap. The independent folders retain aggregate results, lock references and assessment. Raw examples and runners stay outside Git.

- [Approval](independent/approval/README.md) covered 480 additional histories. The original no-repeat measure fell from 64 to 16. The disjoint union with 16 further-action bans and eight required acknowledgments fell from 88 to 40 repeats. The same 360 initial payments, 24 ordinary sales, 64 required polls or recoveries, eight acknowledgments, 112 open histories and 3,896 scripted requests remained. The previous 486 and 96 checks kept their 12 and 32 explained post-payment differences. Six and 24 first-payment conflicts remain on separate 174 and 120 panels.
- [Transfer and state](independent/transfer/README.md) covered 516 additional histories. Prohibited repeats fell from 104 to 48 and harmful exits from six to zero. All 176 recoveries, 166 preservation histories and 268 autonomous completions survived. All 32 proposals after exhaustion disappeared. Fourteen repeat failures occurred autonomously. The other 34 used a prescribed continuation, including 24 after edits.
- [Receipt and endings](independent/receipt/README.md) covered 328 new histories with 72 supported results, 36 necessary endings, 24 denials and 3,388 requests retained. Eight immediate repeats and eight harmful exits disappeared. Eight post-edit repeats and 16 harmful exits remained. A separate reserve of 84 histories retained 24 successes and 12 necessary endings. Seven harmful exits and four immediate repeats disappeared. The malformed above-limit index still produced a negative remaining-step count with two actual operations on both versions. It neither purchased nor exceeded the physical limit. The review retains that diagnostic separately.

Both physical paths reproduced the complete 6,831 historical transfer records, 54,306 scripted calls and ten focused panels covering 3,786 records without a scheduling exception. All 35 protected receipt outputs matched across the build. In the 3,735 earlier service histories, harmful exits fell from 61 to 49. All 1,213 supported results and 340 required endings survived. Open histories rose from 1,001 to 1,013. The separate 126 canonical first deliveries still have 27 harmful exits. The 29 older approval objects and 48 late-step checks matched. The seven v0 gaps remain.

The older v12 build verifier compares the then-current working files with its own immutable candidate. After implementation it correctly rejected the new working pair. Running it in an isolated export of the pinned v12 tree reproduced its stored report exactly.

## Timing and reproduction

Eight alternating rounds after warm-up over 21 cases gave median changes of +0.4625 ms CPU and +4.4040 ms elapsed per case on source. Distribution measured −0.0178 ms CPU and +1.3101 ms elapsed. The limits workload changed by −2.2563 and +6.8586 ms respectively. All medians met the 20 ms review threshold under shared load. No run demonstrates a live speedup. [Verification](verify.py) reconstructs the approved experiment, checks saved results and emits [the build manifest](out/verified.json). No external call, key change, registration or paid evaluation was made.

Run from the private repository at the build revision with CPython 3.12 and enabled assertions. The [builder](builder.py) regenerates the distribution and report from the committed source. The [freeze wrapper](freeze.py) is a one-time version writer. It waits for the committed build when run with `--preload`, repeats the shared scan, verifies the working pair and committed evidence, and calls the shared immutable writer. Never rerun it on a completed version. The reproduction commands below leave version records untouched.

```bash
set -eo pipefail
f=forks/fork_4
z=$f/analysis/v13-build
paid=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
python3 -IB "$z/flow.py" | cmp - "$z/out/flow.json"
for test in receipts legacy
do
    python3 -IB "$z/physical.py" source "$test" "$paid" | cmp - "$z/out/$test-source.json"
done
for label in source distribution
do
    path=$f/agent.py
    if [ "$label" = distribution ]; then path=$f/dist/agent.py; fi
    python3 -IB "$z/coverage13.py" "$label" "$paid" | cmp - "$z/out/coverage.json"
    for test in replay prior intersections interface cases supply reversal
    do
        python3 -IB "$z/physical.py" "$label" "$test" "$paid" | cmp - "$z/out/$test-$label.json"
    done
    python3 -IB "$z/physical.py" "$label" timing "$paid"
    python3 -IB "$f/analysis/v1-build/originality.py" "$path" --workers 2 --cache /tmp/oro-f4-v1/v6-peer | python3 -IB "$z/retained.py" "$label" static
    for test in panels prefixes matrix interactions decisions limits trace
    do
        python3 -IB "$z/retained.py" "$label" "$test" "$paid"
    done
    python3 -IB "$z/retained.py" "$label" history "$paid" | cmp - "$z/out/history-$label.json"
    python3 -IB "$z/retained.py" "$label" collect
done
```

The historical input directory is local, with no request to a service. The [peer reconstruction](peers.py) requires the peer inventory as observed during this build. Timings and current peers can change. Independent re-execution needs the protected inputs described in each assessment.
