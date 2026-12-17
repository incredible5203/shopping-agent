# fork_4 v6 working build · December 17, 2026

**Hold release.** V6 repairs a shared payment and refusal command after a direct cancellation. The [original plan](../../update-plan-agent-v6-2026-12-17.md) also proposed broader notices and new receipt interpretations. Independent tests found premature exits, so those changes were removed. The narrower build preserves the tested v5 controls and misses the plan's performance floors. V5 remains the latest frozen version. There was no new paid evaluation, freeze, submission or release.

| Input | Commit | Bytes | SHA-256 |
|---|---|---:|---|
| [Frozen v5](../../agent_v5.py) | `6f59d3ada1fa65214882063718fafd5d7230d484` | 899,995 | `36e58fd653f5e3041bc779b36a9594e7069855d37af775e252f959481f683e3e` |
| [Plan and starting files](../v6-plan/README.md) | `1365f6d67c36245b2eac6d2fe75ab86c9d10d309` | 899,995 | Same as v5 |
| [Working source](../../agent.py) and [distribution](../../dist/agent.py) | Source input `e61fb577e7511a98628d58ab822d47d75eb91d72` | 899,982 | `4e791a119249fb4639e288301a94d08210e7aecd0a89ca0511669b97400a3906` |

## What changes during a purchase

A store can expose one terminal operation for both payment and refusal. Before dispatch, [v5 quiet](../../agent_v5.py#L11944) could replace the string selecting the refusal with a sentence explaining the refusal. The next validator then rejected the command. The cancellation already prevented payment, but the episode stayed unfinished.

1. [Message evidence](../../agent.py#L10062) records the current message number and order key only for a singleton reply, answer or response containing an explicit cancellation to a current single-unit order question. It checks quantity, title and the quoted amount and currency. At least one of the catalog and basket must supply a currency. All supplied values must agree. A budget alone is insufficient.
2. [Direct order](../../agent.py#L9914) restricts that evidence to the first contact, one order permission step, a narrowly worded request and simple interfaces. Custom service descriptions can change the meaning of the response. The [shared permission expression](../../agent.py#L9809) and [unit question](../../agent.py#L9928) come from the affirmative approval path. [Expanding the shared expressions](out/approval-equivalence.json) restores the original approval syntax tree.
3. [Quiet](../../agent.py#L11970) preserves one declared selector only when the refusal uses the purchase tool, the pair of command values agrees literally with the property description, the original cancellation is active, both keys still match and no closing duty exists. The allowed field names are `mode`, `action`, `operation` and `decision`. Product identifiers and oversized commands remain excluded. Other fields, enum handling, message limits, argument checks and dispatch keep their existing paths.

The [source trace](out/execution-source.json) and [distribution trace](out/execution-distribution.json) cover all five changed or added methods from the agent entry point. The direct text case writes the evidence once, takes the new branch once and dispatches `finish(mode="decline")` after one contact and seven scripted requests. Both affirmative cases still pay. The enum case bypasses the exception. A mixed response with a secondary cancellation still blocks payment and leaves the text case pending after ten requests. The change does not add a contact or grant permission.

## Gains, limits and rejected changes

| Offline measure | Frozen v5 | Planned minimum | Actual v6 |
|---|---:|---:|---:|
| [Successful scripted entries](out/execution-distribution.json) | 40/60 | 56/60 | **48/60** |
| [Graded selector probes](out/matrix-distribution.json) | 65/85 | 81/85 | 65/85 |
| [Notice decisions](out/execution-distribution.json) | 50/104 | 98/104 | 50/104 |
| [Verified endings in combined duties](out/execution-distribution.json) | 3/72 | 16/72 | 3/72 |
| [Earlier approval and procedure controls](independent/approval/final.json) | 1,232/1,850 | 1,342/1,850 | 1,232/1,850 |
| [Planning supplement](independent/approval/final.json) | 70/108 | 88/108 | 70/108 |
| [Successful terminals in additional notice controls](independent/notice/final.json) | 5/160 | 45/160 | 5/160 |

All eight entry gains are direct refusals across four selector names and two budgets. The 60 cases retain 60 contacts and 450 simulated requests. In the 104 notice cases, 33 attempts and 16 finishes include ten valid endings and six invalid ones. The two duplicate attempts remain. Of the 72 combined cases, 19 decisions are correct. The group still includes 36 prohibited purchases, three unsupported closures and two duplicates. On the 160-case supplement the five successful terminals are purchases. No additional notification or decline was credited there.

The [approval review](independent/approval/README.md) reports **1,593 → 1,611 correct of 2,718 graded** across 2,802 observations. Eighteen unfinished cases gained a justified refusal. All 602 successful purchase traces and 84 ungraded traces were retained. There were no new unsafe decisions, extra contacts or additional inference calls. There are still 430 unsafe observations, including 324 unsafe purchases. The 304 earlier unsafe decisions and 18 in the planning supplement are included in these counts.

The [independent messaging review](independent/notice/README.md) recovered 24 supported refusals in 150 selector tests, with six affirmative payments preserved. The 54 currency checks recovered all 18 supported refusals and preserved all 36 missing, conflicting or mismatched cases. A [separate 64-case review](independent/approval/currency.json) preserved 32 ungraded traces and gained 12 justified declines. Some conflicting currencies prevented the question itself. Those cases give no evidence about later dispatch. These panels overlap and their gains cannot be summed.

### Why the implementation narrowed

| Candidate | First unsafe or lost behavior | Decision |
|---|---|---|
| [FmDR working source](initial/source.json) | On [189 fresh contract observations](independent/notice/contracts.json), an acknowledgment could refer to a relay, draft or previous contact. The implementation sent 36 unsupported declines and displaced 12 correct decisions. Another 108 observations exposed 32 new wrong exits. | Remove expanded receipt recognition R. |
| FmD, Fm, FD and [contract filter](scope.py) | Removing R left 32 new wrong exits on the second panel. The marker m and broader fallback D each exposed eight in isolation. Filtering local descriptions missed clauses elsewhere and [lost six successes](independent/approval/initial.json). | Remove D and the marker for closing duties. Keep the v5 receipt and notice paths intact. |
| [Fs](interim/source.json) at `ca2c4b89f`, Fq and Fq2 | A cancellation flag alone let five negative or conditional statements trigger unjustified refusals in 24 checks. Requiring a question still admitted previous or superseded decisions. [Authority results](independent/approval/correction.json) | Require an explicit singleton answer and a matching current quote. |
| [Fu](interim/u-source.json), Fv and [Fw](interim/w-source.json) | Agreement on item and price still lost four correct pending decisions under [different service semantics](independent/approval/scope.json). Partial mapping and case folding led to rejected operations. [Selector results](independent/approval/selectors.json) | Restrict the request and service contract, then match the declared command pair literally. |
| [Fx](literal/build.json) at `1a2ff93ad` and the first currency check | Fx changed eight unresolved traces on the separate 64-case panel. Requiring any currency still changed four. [Cart receipt probes](independent/stock/currency.json) exposed disagreement between product and basket. | Require one distinct nonempty observed currency and check the quote. Rebuild and replay both paths. |

The [21-way comparison](out/matrix-source.json) includes the stage combinations, layout controls and a deliberately overbroad selector exception. The last reaches 60/60 entries but loses five valid seeded decisions and produces ten unsafe observations. It runs only the terminal controls because premature exits prevent the re-entry setup. The seeded controls do not establish the currency needed by the corrected logic. Retaining their prior outcomes costs the apparent selector gains of earlier candidates.

## Preservation and build checks

- [Source](out/source.json) and [distribution](out/distribution.json) agree across 523 previous observations, nine suite digests, 494 passes, 12 ungraded cases and 2,376 requests. The [integrated v5 reference](../v5-build/out/source.json) retains 29 choice episodes and 44/80 search outcomes. The historical comparison retains 65 exact episodes of 74, including 40 credited orders and four credited refusals. Nine stop at the first differing model request. No subsequent recorded reply was used. The purchase-tool reader runs seven more times across the same episodes, with no change to dispatch.
- The [stock review](independent/stock/README.md) preserves seven planning groups, 24 additional entry attempts, 82 recovery controls and both recorded recovery traces. One recorded replacement still succeeds and the six-line retry still fails. Delayed repeat purchases, multi-contact approval and required notices remain open.
- The [resource checks](independent/notice/final.json) retain 31 earlier and ten supplementary cases, including simultaneous reservations. The highest committed amount including pending work is 48,855 microdollars. No paired median increase exceeded the 20 ms review threshold. These are local simulated costs and timings.
- [Reconstruction](out/stages.json) removes 939 redundant grouping pairs in F and 346 more in the final layout. The expanded diagnostic is 902,552 bytes. The two layout comparisons preserve syntax trees, instructions, constants, line mappings and exception regions. The final strict UTF-8 output has 17 usable bytes below the exclusive 900,000-byte limit.
- [Originality](out/originality.json) reports 93 comparisons against 80 distinct hashes, zero unexplained matches and static paths to all 1,350 functions. The [shared builder](out/build.json) made 403 comparisons and retained the top 12. It passed the entry point, security, identity, explanatory text and local similarity checks. These are local results. External acceptance and competitive performance remain unknown.

## Reproduction

Run from the private repository root on CPython 3.12 with assertions enabled. [Verification](verify.py) reconstructs the source from frozen inputs and checks the stored records without accessing private fixtures. The [verified result](out/verification.json) records the unmet targets and release hold. The remaining commands replay the development controls stored in the repository on each actual file. The historical command requires the local recording directory. The independent reports retain aggregate evidence and fingerprints only.

```sh
v=forks/fork_4/analysis/v6-build
python3 -IB "$v/verify.py"
for path in forks/fork_4/agent.py forks/fork_4/dist/agent.py
do
    python3 -IB "$v/execution.py" "$path"
    python3 -IB "$v/matrix.py" "$path"
    python3 -IB "$v/checks.py" "$path" ../../local-runs/fork4-v2-2026-12-17/paid
done
```

The [build wrapper](build.py) invokes the shared `--line fork_4 --all-public` builder on the committed input. It parallelizes static peer reads, checks input hashes and leaves the comparison list and decisions to the builder. Archived agents are never executed. Running the wrapper regenerates the distribution and build report against the peers present at that time.

These tests became development evidence when examined. Repeat fresh independent checks on the next candidate. If the new refusal path loses a valid action or produces an unsupported exit, revert its evidence writer and selector exception together, restore both files from frozen v5 and repeat the gates. Preserve the frozen record and public archive.
