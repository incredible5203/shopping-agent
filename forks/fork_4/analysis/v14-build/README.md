# fork_4 v14 working build · December 18, 2026

**Implemented the [DKATVRHL decision](../../update-plan-agent-v14-2026-12-18.md) on the [source](../../agent.py) and [distribution](../../dist/agent.py). Hold release.** Both files are exactly the approved 857,045 bytes and passed the [shared gate](out/build.json) and [local verification](out/verified.json). The evidence supports specific payment and ending protections. No credited purchase gain was observed in the earlier recorded histories. V13 remains the frozen rollback point.

| Input | Commit | SHA-256 |
|---|---|---|
| [Frozen v13](../../agent_v13.json) | `c1376095a243d3b2492145590bbf4e4775344099` | `2e7b0c96d12328676388ab6bc72c0c2fb015023c2ac9832486c48d35f2d3af6e` |
| [Approved trial](../v14-plan/out/verified.json) | `73b11c77fb07f987cca8a0d1e039ce618cb54173` | `7c24ce08f72cc7987f66f6e6f1fd25d51233b44658a041c6b98790b25e200654` |
| Working v14 source | `c8e9f44c887e8217136fe4c2c27d9ee9adada82d` | `7c24ce08f72cc7987f66f6e6f1fd25d51233b44658a041c6b98790b25e200654` |

## What actually ran

The [class and state index](../v14-plan/out/anatomy14.json) matches the committed input. Three existing methods change, three predicates are added and seven state fields track evidence and positions. The [entry-point probes](flow.py) call `agent_main` and prescribe competing operations at the affected boundary. Both files produced the same [commands, state observations and request counts](out/flow.json). The probes exercise the dispatcher. They do not measure autonomous purchases.

| Change | Decision and recovery boundary |
|---|---|
| A | [Conflicting charge](../../agent.py#L10469) withholds an ordinary approval for a verified one-line quote when a current explicit settlement statement names another supported currency. A correction does not trigger it. Remove A on lost valid authorization or conflicting precedence. |
| D, K | [First-delivery classification](../../agent.py#L2171) marks only the current cart stale on corroborated permanent discontinuation or a narrowly defined mandatory ending. A required neutral acknowledgment still reaches the store. Undo D or K independently on a lost poll or ending. |
| T | [Terminal dispatch](../../agent.py#L2151) vetoes payment and decline at the position of a complete stop. An intervening operation ends that specific protection. A global stop earlier lost corrections and mandatory endings. |
| V, R | [Pending evidence](../../agent.py#L10240) and [repeated warning](../../agent.py#L2181) block the harmful decline after a matching status reply. R includes an additional explicit retry restriction. A corrected reply still permits closure. Remove R on a mixed-instruction loss and both on broken continuity. The earlier payment-shaped retrieval is still possible. |
| H | [Receipt continuity](../../agent.py#L2214) reapplies the stale-order veto only across consecutive verified identical edits under current consent. Corrective evidence can still release it. Remove H on a lost authorized retry. |
| L | [Delayed exhaustion](../../agent.py#L2296) closes the remaining allowance after the last acknowledged edit when the service clock lags. The transmitted step stays unchanged. Fall back to the checkout-only stop on any shortened legal prefix. |

The controls also cover customer withdrawal, invitation to retry, an explicit status poll, correction of the settlement statement, a corrected payment and a revised warning. Scenarios with an unsupported wrapper or a different contract do not acquire broader authorization.

## Independent comparisons with frozen v13

Inputs were locked before running new comparisons. Each review used the two physical files separately. The panels overlap, so their outcomes must be read separately.

| Panel | Change | Protected outcomes and cost |
|---|---|---|
| [228 initial charge cases](independent/approval/README.md) | 24 unauthorized first charges to zero | All 48 sales and eight polls retained, 1,734 scripted requests. Both files also passed 50 typed predicate checks. |
| [408 post-payment cases](independent/approval/approval.json) | 37 restricted repeats to 19. Eight permanent-stock repeats removed. Acknowledgments increased from 17 to 25. | 24 sales, 64 polls and 3,451 requests held. Open histories rose from 122 to 124. Twelve blanket-stop violations and seven missed acknowledgments on the older response format remain. |
| [698 cart and action-limit cases](independent/transfer/README.md) | 54 graded repeats to zero. Accepted overruns fell from 48 to zero and ceiling rejections from 64 to eight. All 48 ordinal refusals remain. | All 260 recoveries and 36 autonomous completions held with 4,966 requests. Of 50 autonomous and 648 prescribed histories, 18 prescribed finishes switched to neutral exits. Original preservation labels matched 267 of 270. |
| [420 payment and ending cases](independent/receipt/README.md) | 39 harmful exits to zero. Nine post-edit repeats removed. Payment or status calls fell from 756 to 738. | All 96 supported outcomes, 48 required endings and 204 protected histories held with 4,398 requests. The 39 withheld exits leave additional histories open. Three others now end neutrally. Open histories rose from 21 to 57. |

**Preservation discrepancy.** Three intended currency changes assigned the starting currency again. They left identical paid baskets and the new guard withheld another payment. The original grades are retained. The [72-case follow-up](independent/transfer/aggregate.json) reproduced all six earlier assignments and isolated the three equal values. All 36 changed or missing currency controls and 18 authorized retrievals survived. All 18 identical paid baskets withheld repeats.

**Retained evidence.** Each file reproduced the 5,122 focused and 6,831 broader transfer histories, including their original grades. The [receipt review](independent/receipt/comparison.json) reproduced 31 earlier outputs and observed the same 32 protected outputs across the builds. The earlier 3,735 service histories still include 49 harmful exits. The new panel leaves 15 possible early retries and 33 externally introduced edits after stops. [Fourteen approval panels](independent/approval/retained.json) matched the planned results. A single swap in arrival order of the first two concurrent model requests on one distribution history disappeared on a full 276-case rerun. Both digests are retained. [All 29 previous result objects and 48 late-action controls](independent/approval/replay.json) matched. The independent inputs, transcripts and drivers remain outside Git. Their checksums and aggregate grades are recorded here.

## Preservation, resources and limits

- [Source](out/source.json) and [distribution](out/distribution.json) independently reproduced all nine suites. The 523 observations include 511 graded, 504 correct, 211 supported purchases, zero prohibited orders on those suites and 2,367 scripted requests. Both passed the 37 variants, four interactions, 27 execution traces and 16 post-attempt traces. The planning harness permits the additional pure view check at three known ordinary approvals.
- The [recorded prefixes](out/history-source.json) keep the same 74 boundaries. There are 65 exact results including 40 credited purchases and four credited declines, with nine earlier stops. [The 82 observed attempts](../v14-plan/out/reach14.json) all used eight tools and none entered the protected four-tool sequence. Five uncredited histories used their final message outside the required choice step. The [seven purchase gaps against v0](../v14-plan/out/authority.json) remain. A blocked transmission, an open history and a neutral ending earn no recovered purchase credit.
- Both [physical checks](physical.py) reproduce the planned results for 406 prior checks, 153 overlapping contracts, 216 interface variants, 288 tool-count and checkout cases, stock, price, approval, interview, billing, scheduling and late dispatch. Stock and price controls retain failed alternatives. The [standalone typed tests](out/receipts-source.json) accepted nine payment forms and excluded 73 on each file.
- The build added 7,965 bytes with 42,954 usable below the strict 900,000-byte bound. All 409 shared comparisons passed. [Source](out/originality-source.json) and [distribution](out/originality-distribution.json) had 1,365 of 1,365 statically reachable definitions, no unexplained team matches and no newly unreachable methods. The [peer reconstruction](out/peers.json) reproduced the change from 85 to 86 distinct hashes across 99 records by substituting the two working fork_2 inputs from the planning revision in memory. No peer was edited.
- The paired limit medians were −0.8628 and −5.5296 ms per case. On a separate alternating 21-case panel, the CPU medians were +0.0116 and +0.0456 ms, and elapsed medians were −0.3259 and −0.0418 ms for [source](out/timing-source.json) and [distribution](out/timing-distribution.json). Both stayed below the +20 ms review threshold. Local timing under concurrent load cannot estimate live service latency.

The first version of the build harness expected one selected path lookup. The planning wrapper pins the same path once before the retained harness loads it again. The corrected harness requires both lookups to use that physical path. All retained tests ran again in an isolated output directory. The preliminary runs were excluded. The candidate code was unchanged.

## Reproduction

Run from the private repository at this build revision with CPython 3.12 and enabled assertions. The [builder](builder.py) regenerates the distribution and scan from the committed source. The commands below verify saved evidence and reapply local controls without changing the version records. Timing and active peer inputs can change. Independent case regeneration requires the protected inputs described above.

```bash
set -eo pipefail
f=forks/fork_4
z=$f/analysis/v14-build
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
  python3 -IB "$f/analysis/v1-build/originality.py" "$path" --workers 2 --cache /tmp/oro-f4-v1/v6-peer |
    python3 -IB "$z/retained.py" "$label" static
  for test in panels prefixes matrix interactions decisions limits trace history collect
  do
    python3 -IB "$z/retained.py" "$label" "$test" "$paid"
  done
  for test in prior intersections interface replay supply reversal authority reach14 scope14 choice14 coverage
  do
    python3 -IB "$z/physical.py" "$label" "$test" "$paid" | cmp - "$z/out/$test-$label.json"
  done
  python3 -IB "$z/physical.py" "$label" timing "$paid"
done
```

No paid inference, release, wallet operation, freeze or submission was performed.
