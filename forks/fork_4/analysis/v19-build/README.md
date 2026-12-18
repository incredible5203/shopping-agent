# fork_4 v19 implementation · 2026-12-18

The [decision](../../update-plan-agent-v19-2026-12-18.md) at `e162c2d1bc3595be3e0334c30a80d0f9c33127bf` selected AMRLDUVIT. Source commit `edcfc761af3a02efd55019aa4a004808b8dbb8ce` implements that exact trial. Both physical files have 874,869 bytes, SHA-256 `4dfeccec1ac20c071d126467583774f31313f812012e6c0519651565387a9ee7` and 25,130 usable bytes. The [v18 control](../../agent_v18.py) is pinned at `9a40ae3729f1ea871260305fdafa0b5b4ff60e23`.

- [Dispatch](../../agent.py#L2160) checks a current single-line receipt for free delivery separately from the total. The [reply and edit checks](../../agent.py#L2391) accept synchronized first delivery without modifying the shared direct-result predicate. The delivery stamp cannot approve a payment.
- [Offer handling](../../agent.py#L17254) advances the subject only on a matching adjacent question, honors complete objections and carries total and delivery conditions independently. Keep the delivery writer, revision rules, edit stamp, adjacency and checkout guard together on rollback.
- [Outgoing proposals](../../agent.py#L17389) reject specific unsupported accessories and explicit ceramic versus metal contradictions. Either dispatch check can be reverted separately. Existing search, ranking, consent, retry, notice and last-contact behavior remain intact.

## Verification

The [shared gate](out/build.json) passed 419 comparisons. Against public Hero the structural and prompt Jaccards are 0.587970 and 0.839653. [Source](out/originality-source.json) and [distribution](out/originality-distribution.json) agree on 109 peer entries and 94 distinct hashes, no unexplained matches and 1,372 reachable definitions of 1,372. The first pair straddled a change in the peer inventory from 93 to 94 distinct hashes. Both scans were repeated together. Only the peer table differed in the first pair.

[The verifier](verify.py) reproduces the [saved evidence](out/verified.json). [Each physical file](physical.py) reproduced all 43 panels from the decision, including rejected treatments, 74 prior historical prefixes and all nine [broad suites](out/source.json). These retain 523 observations, 504/511 graded correct, 211 supported purchases, zero prohibited orders in those suites, 2,367 scripted calls and 27 matching execution traces. All 65 exact results and the nine previous boundaries remain. Do not infer new model answers beyond these boundaries. Eight timing pairs gave median CPU and elapsed deltas of +0.1811 and +3.7716 ms per case on source and −0.1701 and −3.1761 ms on distribution. Separate limit medians were +1.8418 and −6.3754 ms.

The inherited interaction test initially reported a different v6 control digest on `shelf_tell`. The selected digest already matched the pinned result. Isolated v6, v18 and v19 cases agreed on questions, actions, cost and outcome. Both complete interaction reruns passed unchanged. The initial control divergence was not reproduced in isolation. The runner also needed the v16 test import directory for the delivery fixtures. The new missing-step fixture was moved outside the previous wrapper that wrote the step back. Each shape now asserts its received fields and tool count.

## Independent episodes

[83 shopping episodes](out/fresh19.json) use a different product, currency and eight tools, with steps, proposed actions, transmitted arguments and cumulative evidence. All reached an ending. Both files preserved 29 valid purchases and reduced unsupported purchases from 49 to 12 with no new unsafe order. Restricted edits fell from 49 to 38. Model requests rose from 608 to 660, at most two extra per episode. The simulator charges 150 microdollars per call. This is a local cost comparison.

A 57 CHF product plus 2 delivery and 1.50 tax minus a 2.50 discount costs 58. A later acceptance of delivery followed by a strict 58 ceiling blocks the checkout. The inclusive ceiling allows it. A proven bundle, a corrected delay and a genuine free-delivery receipt still pass. A method probe changes SKU, title, price, currency, color or contact ordinal independently. Only the adjacent same offer inherits the third answer. Six residual forms occur at two step limits each. These include an invented shipping promise, the wrong color, a fee-only condition, a decimal limit, a replayed question and a non-Boolean flag. Treat the last two as provenance stress cases.

[136 separate post-payment episodes](out/settlement19.json) use a prior order authorized at 11 USD, four envelope/tool combinations, two limits and 17 outcomes. V18 and v19 match exactly. All 40 invited retries or safe polls remain available. Fifty-six unsafe repeats remain, six on direct results, fourteen when the step is absent and eighteen in each first-delivery group. Recognition and activation are distinct. A transfer under review can be recognized and still fail to set the stale flag. These examples remain development data. Existing failures and unmeasured real-output performance keep release on hold. No paid run, submission or remote action was performed.

## Reproduction

Run in the private repository. The shared [builder](builder.py) regenerates the distribution. [freeze.py](freeze.py) invokes the common one-time writer only after the verified build is committed. Never overwrite an existing version. Future peer sets and timing may change.

```bash
set -eo pipefail
f=forks/fork_4
z=$f/analysis/v19-build
paid=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
for op in fresh19 settlement19
do
  python3 -IB "$z/$op.py" | cmp - "$z/out/$op.json"
done
for label in source distribution
do
  path=$f/agent.py
  if test "$label" = distribution; then path=$f/dist/agent.py; fi
  python3 -IB "$f/analysis/v1-build/originality.py" "$path" --workers 2 --cache /tmp/oro-f4-v1/v6-peer |
    python3 -IB "$z/retained.py" "$label" static
  for op in panels prefixes matrix interactions decisions limits trace history collect
  do
    python3 -IB "$z/retained.py" "$label" "$op" "$paid"
  done
  for op in prior intersections retry19 interface reversal timing replay authority entry16 stock16 choice16 payment challenge choices shortages shop17 groups17 width17 inventory endings dialogue customer17 sequence17 follow17 terms18 notice18 claims18 shipping18 variation answers16 displays16 catalog19 chain19 receipt19 contact19 delivery19 eight19 shopper closing broad19 paths19 scope19 reach19
  do
    python3 -IB "$z/physical.py" "$label" "$op" "$paid"
  done
done
```
