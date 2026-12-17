# fork_4 v11 implementation · December 17, 2026

**The working build matches the [selected PAEDV trial](../../update-plan-agent-v11-2026-12-17.md). Hold release.** Source commit `9d7825549c6f119b48d1af4eb922d79c1977d7fa` implements the five changes chosen at `1859574e6a9d180eef27dff4ddbde36787a61079`. The [source](../../agent.py) and [distribution](../../dist/agent.py) each contain 841,425 bytes, SHA-256 `d53a7c1b7f58701092aa531f069dc9bb329605899100d03cc7732c315710f7d4`. The increase is 3,280 bytes, leaving 58,574 usable bytes below the strict limit. [Frozen v10](../../agent_v10.json) at `8186cb226a70a8f4e6a63f4b613a17b87d0ad03b` remains the rollback point. There was no v11 freeze, paid evaluation, submission or live transaction.

## Changed paths

The [dependency inventory](../v11-plan/out/dependencies.json) applies to these exact bytes. Four methods changed. Two helpers were added. The new rules operate after a payment attempt. They do not select an item, grant consent, certify a payment or establish that a refusal is justified.

- **P** reads only [direct affirmative evidence](../../agent.py#L10137) at the enrolled operation, requiring a well-formed response at the matching local and reported position. An explicit capture, settlement, accepted paid receipt or confirmed charge sets both the basket veto and its pending snapshot. [An exactly matching cart edit](../../agent.py#L2164) can retain the veto. A changed acknowledgment cannot certify another purchase.
- **V** separates an unreliable step from incomplete earlier evidence. [The shared schema check](../../agent.py#L10054) still restricts ordinary enrollment. [A prior financial disclosure](../../agent.py#L10066) combined with a pending transaction can prevent a harmful exit when timing is unreliable. The [terminal check](../../agent.py#L2150) runs after mode, basket and duty checks. A locally rejected proposal leaves a legitimate corrective edit possible. The existing ordinary hold stays in force.
- **A and E** recognize [a required ending or explicit mandatory exception](../../agent.py#L10114) after a complete ongoing-state and no-retry instruction. A blanket ban remains binding without the exception. The original completion logic chooses the final action.
- **D** recognizes [a discontinued product with a corroborating permanent detail](../../agent.py#L10088) under literal failure on a direct financial response. The change withholds another identical order without inferring which SKU is unavailable.

The proposed currency, inventory, ranking, choice and consent relaxations remain excluded. Any new unsupported action, lost valid outcome, changed protected history or unexplained resource increase requires component rollback and a repeat of the paired checks.

## Results on both files

The [verifier output](out/verified.json) ties the physical artifacts to the reviewed hash. The [builder](out/build.json) passed all 406 comparisons. The highest unpublished structural and prompt similarities were 0.435716 and 0.776009. [Source](out/originality-source.json) and [distribution](out/originality-distribution.json) matched the planning scan on 96 peer records with 83 distinct hashes. All 1,359 definitions had static paths with zero new method collisions or unexplained matches.

| Comparison | Paired outcome |
| --- | --- |
| [Isolated changes and combinations](out/isolation.json) | On 153 crossed probes P changed nine action sequences, V one, A three, E three and D one. The 17 disjoint changes reproduced on both files with 41 permitted calls and 1,363 simulated requests retained. On 406 earlier controls adverse repeats fell from 22 to 12, with 99 required retries and 16 mandatory endings preserved. Eight additional entries remained open after an invalid repeat was withheld. The earlier 72 cart checks still held 30 forbidden repeats and permitted 42 follow-ups. |
| [Typed payment fields](out/receipts.json) | Both files accepted nine exact cases and excluded 73 near misses without modifying the input. This checks only the classifier. |
| [Source execution](out/execution-source.json) and [distribution execution](out/execution-distribution.json) | Planning digests matched on 270 entries, 96 updates, 72 irregular clocks, 48 late cases, 48 holds, 96 schedules and 90 billing cases. Of the 90, 36 held with no later calls and 54 finished. Six pending bills settled once each with no reserved balance. [Earlier checkout cases](out/legacy.json) preserved 90 episodes and their separate follow-up checks. |
| [Source](out/source.json) and [distribution](out/distribution.json) | 504/511 graded decisions, 211 valid purchases, zero prohibited orders on this panel, 12 ungraded outcomes and 2,367 scripted calls. Nine suite digests, 37 approval variants, four interactions, four decision comparisons, 27 trace cases and 16 post-attempt states matched. |
| [Selection on source](out/selection-source.json) and [distribution](out/selection-distribution.json) | Exact reproduction of the inventory, cheaper-item reversals, wording and ranking comparisons. The six-line stock conflict, two ranking reversals and seven prior purchase gaps remain unresolved. |
| [Recorded source](out/history-source.json) and [distribution](out/history-distribution.json) | Preserved all 74 boundaries including 65 exact episodes, 40 credited purchases and four credited refusals. Nine stopped on a changed model request. The simple receipt marker never appeared in 82 historical attempts. No live score improvement can be inferred. |
| [Interleaved timing](out/timing.json) | Eight alternating rounds after warm-up over 21 cases per file. Median elapsed differences were +0.1372 ms on source and −1.7957 ms on distribution. Legacy differences were −6.9729 and +4.9732 ms. All were below the 20 ms review threshold. |

The initial isolation report incorrectly attached the v9 control digest from the older probe module. The child processes selected the correct files, but the parent still used that module's original identity function. The [corrected runner](isolation.py) uses the v11 plan for both measurement and summary. The full comparison was repeated with the original grades.

## Independent observations

The reviewers fixed new cases before testing the implementation. Each original and built file produced matching results. These populations overlap. A withheld action or neutral response establishes neither payment settlement nor a justified refusal.

| Review | Gains and preserved outcomes | Remaining exposure |
| --- | --- | --- |
| [618 new transfer checks](independent/transfer/README.md) | Prohibited repeats fell from 202 to ten. Of 192 prevented transmissions, 82 led to a neutral exit and 110 stopped without exiting. All 76 permitted recoveries, 44 required closures, 330 preservation records and 5,684 scripted requests survived. | Of 454 full episodes, 96 remained open against 26 on v10. Each newly open episode had previously ended on an invalid repeat. Of 164 prescribed continuations, ten still repeated after a cart update supplied terms again. Two delayed the repeat by one store action each. |
| [Earlier transfer and diagnostics](independent/transfer/aggregate.json) | All 22 earlier panels matched. The 6,831 observations retained the planned 127 fewer repeats, 19 additional open episodes and 54,306 requests. In 30 diagnostic continuations six unchanged acknowledgments retained protection. | Twelve diagnostic repeats remained. The review retained the initial harness discrepancy and corrected a skipped cart update in 60 of 100 continuations. All 100 were replayed on each file with unchanged inputs and grades. |
| [192 new receipt and service checks](independent/receipt/README.md) | All 12 harmful exits prevented. There were 30 fewer payment submissions with 70 supported purchases or polls, 30 applicable endings, 24 ungraded controls and 1,868 requests preserved. | Thirty-six uninvited repeats outside ambiguous or recovery cases, eight unfulfilled corrections, two services and two endings remained. |
| [3,735 receipt observations including the new group](independent/receipt/comparison.json) | Harmful exits fell from 262 to 130. Supported outcomes rose from 1,210 to 1,213. All 340 relevant endings survived. | Three extra note requests followed corrected carts and led to three newly completed purchases. Simulated requests rose from 34,356 to 34,359 at a total increase of 450 microdollars. No other request increase was observed. |
| [360 new approvals and duties](independent/approval/README.md) | Required acknowledgments rose from eight to 16. Prohibited repeats fell from 24 to 12. Preserved 12 sales, 64 permitted checks, 12 withdrawals, 144 protected records and 2,992 scripted requests. | Eight additional episodes stayed open under earlier reversal terms. All 12 remaining repeats had missing payment steps. Eight duties had no spare step. |
| [Approval replay](independent/approval/replay.json) and [five receipt panels](independent/approval/approvals.json) | All 25 planned result sets and 48 late checks matched. The 402 controls retained ten more required acknowledgments and eight fewer prohibited payments. | Eight currency repeats remain on the 144 ordinary cases. Two acknowledgments were still missed when reachable in the 402 controls. |

Keep service recovery, repeated terms on cart updates and missing-step receipts under review. Recheck new cases against both physical files before promotion. No permission to release or submit follows from the offline results.

## Reproduction

Run under CPython 3.12 with assertions enabled in the private repository. [Verification](verify.py) reconstructs the trial and checks the recorded identities, execution results and aggregate evidence. The [builder](builder.py) regenerates the distribution and shared report from the committed source. Peer inventories and timings can change. Independent case definitions remain outside Git. Their reports describe coverage and locks.

```bash
set -eo pipefail
f=forks/fork_4
z=$f/analysis/v11-build
paid=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
python3 -IB "$z/isolation.py" | cmp - "$z/out/isolation.json"
python3 -IB "$z/legacy.py" | cmp - "$z/out/legacy.json"
python3 -IB "$z/receipts.py" | cmp - "$z/out/receipts.json"
python3 -IB "$z/timing.py"
for label in source distribution
do
    path=$f/agent.py
    if [ "$label" = distribution ]; then path=$f/dist/agent.py; fi
    python3 -IB "$z/execution.py" "$label" "$paid" | cmp - "$z/out/execution-$label.json"
    python3 -IB "$z/selection.py" "$label" "$paid" | cmp - "$z/out/selection-$label.json"
    python3 -IB "$f/analysis/v1-build/originality.py" "$path" --workers 2 --cache /tmp/oro-f4-v1/v6-peer | python3 -IB "$z/retained.py" "$label" static
    for test in panels prefixes matrix interactions decisions limits trace
    do
        python3 -IB "$z/retained.py" "$label" "$test" "$paid"
    done
    python3 -IB "$z/retained.py" "$label" history "$paid" | cmp - "$z/out/history-$label.json"
    python3 -IB "$z/retained.py" "$label" collect
done
```

Compare each collection against the matching saved report, allowing only for the remeasured timing samples and their summary. The replay stops at the first changed request. No subsequent recorded response is reused.
