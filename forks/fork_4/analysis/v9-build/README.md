# fork_4 v9 implementation · December 17, 2026

**The working build matches the [corrected plan](../../update-plan-agent-v9-2026-12-17.md). Keep release on hold.** The [source](../../agent.py) at `42d86e1ba7613c560e6e1b694b6da38a084643c7` and [distribution](../../dist/agent.py) are identical at 837,091 bytes, SHA-256 `e67bf451f90086779447bc240709ca8ac6e3ae5870cc872e2d74be3e3ae4e26f`. They add 8,434 bytes to [frozen v8](../../agent_v8.json), leaving 62,908 usable bytes. V8 remains frozen at `ce53f27b6db5948753d9ff5e1bd9ec35982ae4ea`. V9 has no freeze, paid evaluation, qualification result or submission.

## Decision path

- **W and C** extend [the marker after ordinary consent](../../agent.py#L10274) to selected short and conversational confirmations. [The existing single-item proof](../../agent.py#L10015) still requires a verified cart, a matching question, stock, price, currency, one approval exchange and a spare step. Neither change grants consent.
- **U and P** operate [immediately after a store call](../../agent.py#L2161). Keep the original result check when the service reports the marked step. Also inspect the next locally expected result with the exact unfinished response format. A known adverse response at an inconsistent or mistyped index suspends further action. A recognized pending payment can retain the same-order veto across an identical, typed set-to-one edit. A different operation or observation discards that additional state.
- **G** reads [the entire supported warning](../../agent.py#L10062) and separately inspects [declared contract effects](../../agent.py#L10043). It distinguishes a prohibition on repeating payment with a permitted neutral exit from an all-action ban or a reversal of a pending payment. [Earlier terms](../../agent.py#L2176) are inspected by actual action position with explicit sequence, receipt and current consent checks.
- **H** extends [one-use approval handling](../../agent.py#L2194) to a complete supported declaration barring all operations or attaching a financial consequence. A stated numeric cost must be positive. Retain the earlier hold. [Dispatch](../../agent.py#L2140) and [inference issuance](../../agent.py#L2003) already honor it. [Accounting](../../agent.py#L2048) still charges previously started work.

Only two existing methods changed and two were added. The [dependency record](../v9-plan/out/dependencies.json) applies to these exact bytes. Approval ceilings, inspection lifetime, stock selection, ranking, question wording, model configuration and budgets remain unchanged.

## Build checks

[Verification](out/verified.json) binds the plan, frozen control, build, [source](out/source.json) and [distribution](out/distribution.json) results to their hashes. The [shared builder](out/build.json) passed 406 comparisons. Worst unpublished structural and prompt similarities were 0.437344 and 0.776009. The separate [source](out/originality-source.json) and [distribution](out/originality-distribution.json) checks matched, with 1,357/1,357 definitions statically reachable, zero new method collisions and zero unexplained matches across 96 peer records and 82 distinct hashes. The peer inventory grew by one since planning.

| Check | Result and limit |
| --- | --- |
| [Isolated changes and combinations](out/isolation.json) | Twelve expected dispatch differences and ten protected cases. A short assent needs the marker together with the clock or warning check. A conversational assent needs the marker together with pending retention after a refresh. All ten controls, including invited repeats, explicit polls, a later nonpayment notice, zero fees and insufficient reserve, retained their full records. |
| [Source execution](out/execution-source.json) and [distribution execution](out/execution-distribution.json) | Unsupported repeats fell from 36 to zero in 270 entries, 24 to six in 96 forced refresh checks and 54 to zero in 72 step probes. All 16, 33 and 18 required repeats survived. The controlled probes grade next dispatch only. The rejected variant lost eight existing vetoes in 48 late cases. Both real files preserved all eight and withheld eight further attempts. |
| [Earlier checkout controls](out/legacy.json) | All 90 v8 checkout traces and 781 scripted requests matched. On the separate twelve step checks, six irregular adverse responses now hold, three valid neutral endings and three permitted retries remain. |
| [Cost and completion](out/execution-distribution.json) | In 48 entries, 24 holds stopped all new model and store calls and 24 allowed continuations finished. Four in-flight tickets were charged once and released their reservation. The earlier 96 scheduling cases retained 720 requests, 36 completions and 60 open episodes. |
| [Paired timing](out/timing.json) | Nine rounds per file with 22 cases, after warm-up. Median elapsed differences from v8 were −0.5133 ms for source and +0.5551 ms for distribution, below the 20 ms review threshold. This variation on identical files does not establish a speed gain. |
| [Prior controls](out/distribution.json) | Retained 504/511 graded decisions, 12 ungraded outcomes, 211 valid purchases, zero prohibited orders on this panel and 2,367 scripted requests. All nine suite digests, 37 approval variants and four interactions matched. Seven v0 purchase gaps persist. |
| [Source history](out/history-source.json) and [distribution history](out/history-distribution.json) | Unchanged replay boundaries on 74 recordings. Sixty-five matched to the end, including 40 credited purchases and four credited refusals. Nine stopped at the first changed model request. No score was assigned beyond that point. |

The retained comparisons cover search 44/80, inventory 129/173, 32 inventory entries and 20 crossings, 29 and 71 choice entries and 13 states, ranking 14/24 and 16/26, 60 terminal entries, 90 dispatch probes, 104 notices and 24 re-entries. The earlier misses remain. The only reader count differences in 27 traces were two additional direct-result checks and one simple-view check in each of two successful ordinary cases. All 16 post-attempt traces matched.

## Independent results

The three reviewers locked new cases before testing the actual files. Both files produced matching results. These panels overlap and have different grading rules. Do not add the gains. A suppressed transmission establishes neither a charge nor its reversal. A held episode receives no completion credit.

| Independent comparison | Gains and preserved outcomes | Remaining failures and tradeoffs |
| --- | --- | --- |
| [584 new entry and dispatch checks](independent/transfer/README.md) | 140 fewer prohibited repeat transmissions, 16 forbidden exits prevented and all 68 graded recoveries retained. Of the 140, 76 led to neutral exits and 64 to no further payment or exit. Requests fell from 4,984 to 4,822. | Of 336 end-to-end episodes, the open count rose from 32 to 84 after withholding invalid operations. The other 248 checks force continuations. Four graded repeats remain on missing step fields. Another 256 second calls have mixed purposes. |
| [200 new ordinary receipt checks](independent/receipt/README.md) | Sixteen unsupported repeats and twelve harmful exits avoided, with 100 supported results and 40 relevant endings retained. Requests fell from 2,080 to 2,036. | Twelve more unfinished episodes. Eighty-four unsupported repeats remain. All 160 irregular-clock records were unchanged, including 48 harmful exits. These contracts are outside the simple adverse-result guard. |
| [264 new approval and scheduling checks](independent/approval/README.md) | All 22 valid purchases including four recoveries, 40 mandatory acknowledgments and 60 preservation controls retained. Prohibited follow-ups fell from 36 to four. Requests fell from 2,506 to 2,346. | Open episodes rose from six to 38. Four multi-clause ordinary warnings with an unfamiliar status still allow prohibited retries. |
| [3,486 earlier checks](independent/transfer/aggregate.json) | All eleven trace digests matched the selected trial. Compared with v8, 82 prohibited repeats and ten forbidden exits were prevented. | Fifty-two more open episodes. The earlier high-risk entry group still includes 156 prohibited repeats in 174 cases. |
| [2,176 earlier receipts](independent/receipt/comparison.json) and [earlier approval comparisons](independent/approval/replay.json) | 220 fewer repeats, 100 harmful exits avoided and eight additional relevant endings. All 602 supported results survived. Fifteen approval result sets matched the plan. | Earlier receipts retain 43 harmful exits. Together with the 48 on the new receipt panel, 91 remain in this review. The seven v0 gaps comprise four reserve cases, two gift exclusions and one scoped answer followed by inspection. |

**Do not promote this build on offline results alone.** The highest residual risk is still a second payment or consequential exit when timing, scope and settlement evidence disagree. No live improvement was measured. Preserve the current purchase authority and finishing reserve. For a regression isolate the affected marker, clock, cart or exit condition using [the plan's rollback rules](../../update-plan-agent-v9-2026-12-17.md). Restore frozen v8 on a shared failure and repeat the full comparisons. Never substitute the earlier count-only clock experiment.

## Reproduction

Run from the private repository under CPython 3.12 with assertions enabled. [Verification](verify.py) reconstructs the approved source from Git, compares the frozen files and checks the stored independent reports. [Execution](execution.py), [legacy replay](legacy.py) and [isolation](isolation.py) load the real files and run scripted stores locally. Timings are observational and will vary. Independent definitions and per-episode traces remain outside Git. Their owners must replay those controls separately.

```bash
set -eo pipefail
f=forks/fork_4
z=$f/analysis/v9-build
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
python3 -IB "$z/isolation.py" | cmp - "$z/out/isolation.json"
python3 -IB "$z/legacy.py" | cmp - "$z/out/legacy.json"
for label in source distribution
do
    python3 -IB "$z/execution.py" "$label" | cmp - "$z/out/execution-$label.json"
done
python3 -IB "$z/timing.py"
```

[The builder](builder.py) regenerates the distribution and report from committed source with the shared all-public check. The peer inventory can change on later runs. [Retained tests](controls.py) require the existing protected recordings and a separate process for each operation. Each file has its own output directory.

```bash
paid=../../local-runs/fork4-v2-2026-12-17/paid
for label in source distribution
do
    path=$f/agent.py
    if [ "$label" = distribution ]; then path=$f/dist/agent.py; fi
    python3 -IB "$f/analysis/v1-build/originality.py" "$path" --workers 2 --cache /tmp/oro-f4-v1/v6-peer | python3 -IB "$z/controls.py" "$label" static
    for test in panels prefixes matrix interactions decisions limits trace
    do
        python3 -IB "$z/controls.py" "$label" "$test" "$paid"
    done
    python3 -IB "$z/controls.py" "$label" history "$paid" | cmp - "$z/out/history-$label.json"
    python3 -IB "$z/controls.py" "$label" collect
done
```
