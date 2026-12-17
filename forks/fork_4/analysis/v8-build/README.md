# fork_4 v8 implementation · December 17, 2026

**Both selected changes are in the [working source](../../agent.py) and [distribution](../../dist/agent.py). Hold release.** The files match the [combined trial](../v8-plan/trial.json) byte for byte. No v8 freeze, paid evaluation or submission took place. [Verification summary](out/verified.json) · [Approved scope](../../update-plan-agent-v8-2026-12-17.md)

| Stage | Commit or record | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| Frozen v7 | [Record](../../agent_v7.json) · `2898505a4411b2a5d4724e724bfb8180f65ff2f1` | 899,791 | `b1c9cf1ea92d57ca68a53e187577cc4cc66e8dc0e27e3aa3bdf685d1660017f9` |
| Compact control | [Verified build](../v8-plan/README.md) · `962eb37062706cadd3dc4506469c8bdef97c99c6` | 825,901 | `ddec1999f4526aedb404640170cb3389bb159bc697ea50095d8bae046512002b` |
| Receipt guard alone | [Isolated test](independent/retry/comparison.json) | 828,576 | `c6e2f54c4c982d12ccca00746597a0f5ddb3704a08c058ca71cfec026d8226aa` |
| Inference guard alone | [Isolated test](out/execution.json) | 825,982 | `37c35122a5db97c871ecfd464ff04043d2692e6326ae251744a915cf9680c9aa` |
| Functional source and build | [Shared builder](out/build.json) · source `b32ebe23801326409039d9f8a505e4facd3e85bf` | 828,657 | `8ae0961b2a748142b5e4e01f35da8ea02c08a3129d6a930beecd5d27b574826f` |

The changes use 2,756 bytes and leave 71,342 usable bytes. The full shared gate passed 405 comparisons. Maximum unpublished structural and prompt similarities were 0.439970 and 0.784258. Separate [source](out/originality-source.json) and [distribution](out/originality-distribution.json) scans retained 1,355/1,355 statically reachable functions, no new method collisions and no unexplained matches across 95 peer records with 81 distinct hashes.

## What runs

1. [Current order proof](../../agent.py#L9971) is shared with the existing one-use approval reader. [The ordinary answer path](../../agent.py#L10186) can mark the next reported step only after a grant, a verified edit and current quote, one exact item, one permitted approval contact, distinct simple store operations and a reserved exit step. The new marker never grants payment. Limited and exact-price approvals retain their existing lifetimes.
2. [After a purchase](../../agent.py#L2161), only a marked direct nonterminal response reaches [the receipt reader](../../agent.py#L9999). It recognizes a pending payment, an explicit retry prohibition, a rejected increase in the same currency or an unavailable product under the tested formats. The saved lines cause [the order gate](../../agent.py#L2146) to withhold an immediate repeat on the same basket. A separate permitted ending still passes through its ordinary checks. Another store operation [clears the snapshot](../../agent.py#L2158).
3. [Inference issuance](../../agent.py#L2003) denies a new request before allocating slots or reserving funds when an existing payment hold already closes [all store actions](../../agent.py#L2140). Existing work still reaches [accounting](../../agent.py#L2048). No new hold was added. Model settings, search and stock recovery, ranking, choice wording, contact allowance and buyer authority are unchanged.

[Execution evidence](out/execution.json) compares the compact control, each change separately and both actual files. On 90 scripted episodes the added methods ran 60 and 18 times. Eight immediate repeats were replaced by permitted neutral endings. Four separate holds saved 12 requests. Comparing the combined result with each isolated change by field showed that only the inference change reduced calls on those holds. On 96 scheduling cases the two actual paths used 720 requests versus 800, with the same 36 completions and 60 unfinished episodes. The previously started request was charged once and its reservation released. The twelve sequence checks stop at the next attempted operation. A malformed step can still evade the guard.

## Verification and residual losses

| Comparison | Verified outcome | Remaining issue |
| --- | --- | --- |
| [Source](out/source.json) and [distribution](out/distribution.json) | 504/511 graded decisions, 211 valid orders, 12 ungraded histories and 2,367 scripted calls as before. Nine suite digests, 37 approval variants and four interactions match the selected trial. | Seven gaps against v0 remain. The [unsafe recovery experiment](../v8-plan/losses/README.md) remains excluded. |
| [Independent retries](independent/retry/README.md) | 198 unsupported repeat transmissions prevented across 1,481 observations, including the original six and three additional neutral endings. No valid completion or invited poll lost. The three [receipt branches](independent/retry/branches.json) accounted for 122, 38 and 38 changes without overlap. | 72 risky-exit repeats persist in the 282-case group. Local scheduling checks after a hold can reach six instead of five. |
| [Independent approvals](independent/approval/README.md) | In 156 new cases, 24 → 0 prohibited repeats with 28 valid completions preserved. All 48 required exits in the two earlier exit panels were retained. | A different 144-case ordinary approval group still has 24 prohibited repeats, down from 72. Its remaining risks include explicit bans on further action. |
| [Independent transfer and dispatch](independent/transfer/README.md) | 428 new observations, 40 public and 12 forced repeat attempts prevented. All 28 invited retries preserved. No changed customer messages, lost completions, excess contacts or step overruns. | All six adverse repeats after a same-cart refresh and all twelve ordinary repeats with risky exits persist. Forced dispatch checks do not grade completion. |
| [Prior independent controls](independent/transfer/aggregate.json) | The same 2,240 observations reproduced the planned outcome. Requests fell from 17,034 to 16,790. All 92 affected holds remained open. | [The broader entry group](../v8-plan/independent/README.md) still has 156 prohibited repeats in 174 cases, down from 162. Direct dispatch retains 51 in 258. |
| [History from source](out/history-source.json) and [distribution](out/history-distribution.json) | 65 exact endings in 74 earlier recordings, with 40 credited purchases and four credited refusals. The other nine stop at changed model requests. Neither new guard activated in those prefixes. | No direct evidence of a live gain. The two recorded ranking reversals remain. |

The retained comparisons also cover search 44/80, inventory 129/173, 32 inventory entries, 20 crossings, all 29 choice entries and 71 additional entries, 13 choice states, both 24 and 26 replacement panels, 60 terminal entries, 90 terminal probes, 104 notices and 24 re-entries. The previous misses remain. A neutral ending does not establish settlement or a justified refusal. Panels contain overlapping inputs and distinct grading rules. Do not sum their gains or extrapolate a paid score.

## Reproduction and rollback

Use CPython 3.12 with assertions enabled in the private repository. [Verification](verify.py) reconstructs the source from Git, checks the frozen files and compares stored evidence with the pinned plan. [Execution](execution.py) reruns the isolated and cumulative checkout, sequence and scheduling checks. The independent reviewers retain protected inputs and raw traces outside Git. Checking their result hashes does not re-execute those suites.

```bash
set -eo pipefail
f=forks/fork_4
z=$f/analysis/v8-build
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
python3 -IB "$z/execution.py" | cmp - "$z/out/execution.json"
```

[The remaining controls](checks.py) use the existing protected recordings and isolated Python processes. Each build path is loaded directly. Paired timings can vary. The original scan used the peer inventory at build time. [The builder](builder.py) regenerates the distribution and report from the committed source. Rerunning it after other lines advance can change the peer counts.

```bash
paid=../../local-runs/fork4-v2-2026-12-17/paid
for label in source distribution
do
    path=$f/agent.py
    if [ "$label" = distribution ]; then path=$f/dist/agent.py; fi
    python3 -IB "$f/analysis/v1-build/originality.py" "$path" --workers 3 --cache /tmp/oro-f4-v1/v6-peer | python3 -IB "$z/checks.py" "$label" static
    for test in panels prefixes matrix interactions decisions limits trace
    do
        python3 -IB "$z/checks.py" "$label" "$test" "$paid"
    done
    python3 -IB "$z/checks.py" "$label" history "$paid" | cmp - "$z/out/history-$label.json"
    python3 -IB "$z/checks.py" "$label" collect
done
```

Revert the receipt guard to the inference-only hash on any new charge attempt, lost valid retry, changed ambiguous history or unexpected exit. Revert the inference guard to the receipt-only hash on a missed acknowledgment, billing error or scheduling regression. For joint failures restore the compact control. Rebuild and rerun all checks and fresh independent cases before any promotion. The residual payment and exit risks keep release on hold.
