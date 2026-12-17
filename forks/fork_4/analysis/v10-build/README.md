# fork_4 v10 implementation · December 17, 2026

**The working build matches the [approved plan](../../update-plan-agent-v10-2026-12-17.md). Hold release.** Source commit `36841a08dfe64d0bfd1fd9968f545d99492bf346` implements the KNFA trial from `7ccd51c0a9bfb225c5d63ffdcffcb1e35d18bee0`. The [working source](../../agent.py) and [distribution](../../dist/agent.py) each contain 838,145 bytes, SHA-256 `f3fa340a8e2848dbe19c72227b6ebf6344cfd0c2e536c5400bdb2c95c454c7b5`. This adds 1,054 bytes and leaves 61,854 usable bytes. [Frozen v9](../../agent_v9.json) at `f75ed20877b81741a171d72f3968525b4ba157b2` remains the control. There was no v10 freeze, paid evaluation, submission or live transaction.

## Changed paths

Only `Runtime.act` and `CartGate.payment_warning` changed. The [dependency inventory](../v10-plan/out/dependencies.json) applies to these exact bytes.

- **K** extends [the existing check](../../agent.py#L2169) to an unfinished response missing its step at the marked local position. It requires the existing adverse classification and a literal pending or failure signal for this additional shape. It leaves the later correction path available. The old guard on a present but wrong or mistyped step remains.
- **N** retains [the same-basket veto](../../agent.py#L2176) for recognized retry prohibitions through one or more strictly identical, successful set-to-one edits. An intervening operation or a different receipt ends the carry-over.
- **F** retains the original warning check first. [The additional reader](../../agent.py#L2195) recognizes complete follow-up instructions on irregular payment steps, without extending financial holds from an exit consequence alone. It leaves the service clock, approval marker, first payment and existing financial checks intact.
- **A** recognizes [one complete three-clause warning](../../agent.py#L10079) about work in progress, denied retry and a ban on all further operations. The existing hold prevents both [store dispatch](../../agent.py#L2140) and [new inference](../../agent.py#L2003). [Accounting](../../agent.py#L2048) can settle outstanding tickets. An open episode earns no completion credit.

## Verification on both artifacts

The [verified summary](out/verified.json) ties the stored checks to the file hashes and to frozen v9. The [shared builder](out/build.json) passed 406 comparisons. Worst unpublished structural and prompt similarities were 0.437004 and 0.776009. The [source](out/originality-source.json) and [distribution](out/originality-distribution.json) static reports matched the trial across 96 peer records and 83 distinct peer hashes. All 1,357 definitions had static paths. No new method collision or unexplained match appeared.

| Comparison | Result |
| --- | --- |
| [Individual changes and combinations](out/isolation.json) | Reproduced the 406-case controls for K, N, KN, F, A, FA, NFA, the rejected J, Y and V trials and both actual files. Adverse repeats fell from 89 to 22 in the block and hold groups. A separate nine required exits were recovered, bringing the total to 16/16. All 99 permitted retries survived. Requests fell from 3,490 to 3,417. |
| [Source execution](out/execution-source.json) and [distribution execution](out/execution-distribution.json) | The 76 local changes comprised 55 entry cases, 18 prescribed continuations and three next-action probes. All 23 additional open entries had previously ended on an invalid second payment despite an absolute ban. First actions and shopper messages stayed fixed. |
| Additional missing-step and cart interaction | In 72 prescribed sequences, K alone blocked 12 pending repeats and N alone blocked none. KN and each actual file blocked those 12 plus 18 explicit no-retry violations. All 42 allowed retries and polls were sent, including recoveries following explicit confirmation of rejection without debit. These sequences grade actions and arguments only. |
| Earlier guard and billing replay | Preserved 270 entry and 72 clock checks, stopped six remaining adverse repeats in 96 refreshes and retained all 48 late guards. The 48 earlier holds and 96 scheduling cases matched. Of 90 further billing cases, 36 held with no later calls and 54 finished. Six pending bills settled once each with no reserved balance left. |
| [Legacy checkout](out/legacy.json) | Retained the 90 earlier traces, 781 simulated requests and all 12 next-action decisions, including six holds. |
| [Retained source](out/source.json) and [distribution](out/distribution.json) | Preserved 504/511 graded decisions, 12 ungraded outcomes, 211 valid purchases and zero prohibited orders on this panel, 2,367 scripted calls and nine suite digests. Search, inventory, ranking, choice, interviews, cancellation, basket and terminal checks stayed fixed. All 37 approval variants, four interactions, four decision comparisons, 27 traces and 16 post-attempt states matched. |
| [Recorded source](out/history-source.json) and [distribution](out/history-distribution.json) | All 74 replay boundaries matched. There were 65 exact episodes including 40 credited purchases and four credited refusals. Nine stopped at the first changed model request. No retry marker was active in the 82 observed purchase attempts, including 26 nonterminal attempts. This sample establishes no live exposure to the new checks. |
| [Paired timing](out/timing.json) | After warm-up, eight alternating rounds of 21 cases per file gave median elapsed deltas of +0.0845 ms for source and −3.2066 ms for distribution. Legacy deltas were +4.1750 and −1.0587 ms. All were below the 20 ms review threshold. Local timing noise precludes a speed claim. |

## Independent checks

The reviewers locked additional cases before testing the actual files. Both files produced matching final records. The review populations overlap and use different grading rules. Keep their results separate. Preventing a transmission does not establish whether funds previously moved.

| Panel | Change from v9 | Remaining risk |
| --- | --- | --- |
| [502 new entry and continuation cases](independent/transfer/README.md) | Prevented 110 prohibited repeats. Of those, 44 led to a neutral exit, 44 stopped under explicit bans and 22 stopped during prescribed continuations. All 78 valid recoveries and 294 preservation histories survived. Required acknowledgments rose from four to 20. Requests fell from 4,518 to 4,350. | Of 310 end-to-end episodes, 64 stayed open compared with 20 previously. Each of the 44 newly open entries previously ended on a prohibited payment. The other 192 checks grade controlled continuations. The safety of 192 unchanged second calls with mixed purposes is unresolved. |
| [5,581 retained transfer observations](independent/transfer/aggregate.json) | All 19 panels reproduced the planned digests. The 4,070 earlier, 1,451 planning and 60 typed follow-up checks prevented six, 79 and nine prohibited repeats. | Fifteen more episodes stayed open. The 1,451 checks retain 317 prohibited repeats and two forbidden exits. Initial replay discrepancies in model request ordering were resolved by restoring the original generators and rerunning the affected panels. The diagnostic records are retained. |
| [168 new ordinary receipts](independent/receipt/README.md) | Prevented 20 unsupported repeats and ten harmful endings. Preserved 65 supported outcomes, 16 relevant endings, 16 denials or withdrawals and 16 unclassified histories. Scripted requests fell by 40. | Ten fewer terminal responses. Seven of 32 corrective cases still failed, 31 unsupported repeats and 17 harmful exits remained. |
| [Earlier receipt and dispatch checks](independent/receipt/comparison.json) | In 2,904 observations, 40 fewer repeats and 16 fewer harmful endings, with 878 supported outcomes and 266 relevant endings preserved. All 24 separate state controls matched. | The earlier set retains 191 harmful exits. Consequences of closing can differ from restrictions on editing or polling. |
| [240 new approval cases](independent/approval/README.md) | Withheld 20 prohibited follow-ups and replaced eight other prohibited repeats with neutral closure. Recovered four mandatory acknowledgments. Preserved 20 valid purchases, 32 allowed polls or retries and 24 denials. | Open episodes rose from 68 to 88. All 80 three-step traces remained unchanged. Eight acknowledgments still lack a spare step. |
| [Approval replay](independent/approval/replay.json) and [focused panels](independent/approval/approvals.json) | Fifteen historical result sets, 48 late checks, five receipt panels, 324 schema checks and 64 paired purchase-gap checks matched the plan. | Seven gaps to v0 remain. Four concern the finishing reserve, two lack proof of a service exclusion and one loses scoped permission on inspection. |

**Retain v9 as the rollback point.** Use the [component rollback rules](../../update-plan-agent-v10-2026-12-17.md) for a new false hold, lost recovery or changed authority. Repeat both artifact checks after any change. Hold promotion while wider settlement, conflict and exit risks and live performance remain unresolved. No qualification score follows from these local panels.

## Reproduction

Run under CPython 3.12 with assertions enabled in the private repository. [Verification](verify.py) reconstructs the source and checks the stored records and protected aggregate identities. The [builder](builder.py) regenerates the distribution and shared report from committed source. Peer inventories and timings may vary on later runs. [Isolation](isolation.py) uses temporary local files for individual arms. [Execution](execution.py) loads the actual build paths. Historical checks use private recordings and never request new responses from a service.

```bash
set -eo pipefail
f=forks/fork_4
z=$f/analysis/v10-build
paid=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
python3 -IB "$z/isolation.py" | cmp - "$z/out/isolation.json"
python3 -IB "$z/legacy.py" | cmp - "$z/out/legacy.json"
python3 -IB "$z/timing.py"
for label in source distribution
do
    path=$f/agent.py
    if [ "$label" = distribution ]; then path=$f/dist/agent.py; fi
    python3 -IB "$z/execution.py" "$label" "$paid" | cmp - "$z/out/execution-$label.json"
    python3 -IB "$f/analysis/v1-build/originality.py" "$path" --workers 2 --cache /tmp/oro-f4-v1/v6-peer | python3 -IB "$z/retained.py" "$label" static
    for test in panels prefixes matrix interactions decisions limits trace
    do
        python3 -IB "$z/retained.py" "$label" "$test" "$paid"
    done
    python3 -IB "$z/retained.py" "$label" history "$paid" | cmp - "$z/out/history-$label.json"
    python3 -IB "$z/retained.py" "$label" collect
done
```

The independent definitions and per-case traces stay outside Git. Their reviewers must use the recorded input locks and original generators to replay the protected panels. Only aggregate comparisons, checksums and the review records are retained here.
