# fork_4 v15 working build · December 18, 2026

**Implemented the [KOTUCL plan](../../update-plan-agent-v15-2026-12-18.md). Hold release.** The [working source](../../agent.py) and [distribution](../../dist/agent.py) match the approved 857,674 bytes. Both passed [verification](out/verified.json). The improvement concerns a bounded payment and ending protocol. No additional credited purchases appeared in recorded histories. The latest frozen version remains v13.

| Input | Commit | SHA-256 |
|---|---|---|
| [Frozen v13](../../agent_v13.json) | `c1376095a243d3b2492145590bbf4e4775344099` | `2e7b0c96d12328676388ab6bc72c0c2fb015023c2ac9832486c48d35f2d3af6e` |
| [Working v14 pair](../v14-build/README.md) | `dca2881422fc79aa2a818427d2d6b8c66ea0b6d3` | `7c24ce08f72cc7987f66f6e6f1fd25d51233b44658a041c6b98790b25e200654` |
| [Approved v15 trial](../v15-plan/out/verified.json) | `54afd4c0822c82b3708c1021d580afdf5115e37f` | `d03ee01162d5cf1e9d3868d9826006ed37b960d2b222c3a022460a44b9ab7fa6` |
| Working v15 source | `5f22697e23613b099e8353124011fcc910d16be5` | `d03ee01162d5cf1e9d3868d9826006ed37b960d2b222c3a022460a44b9ab7fa6` |

### What changed

The [before and after index](../v15-plan/out/anatomy15.json) identifies three modified methods, 1,208 unchanged members and no new state fields. The [builder](builder.py) reconstructs v14 in a temporary directory, validates the selected source against Git and calls the shared all-public builder.

- **K and O** reuse [required_payment_exit](../../agent.py#L10302) on [direct and omitted-step replies](../../agent.py#L2257) with matching local chronology. A confirmed receipt retains precedence. A mandatory ending marks the cart stale, allowing a separately qualified closing action.
- **T and U** use the shared [payment warning grammar](../../agent.py#L10223) for single-field stops on first delivery and compound instructions on older replies. The existing full hold retains precedence. A later exit that cancels a charge remains a separate decision.
- **C** advances [the first-delivery marker](../../agent.py#L2214) over a verified identical cart edit. A corrected response or changed quote breaks continuity. A confirmed payment keeps its separate receipt marker. The imposed edit itself can still reach the service.
- **L** bounds [remaining actions](../../agent.py#L1890) at zero when the service overreports progress. It preserves the step sent to the shop and earlier handling of delayed acknowledgments.

Roll back K or O for a lost mandatory ending on its wrapper, T or U for a lost poll or exception, C for a suppressed correction and L for any changed legal action. Restore the complete verified v14 pair if the combined build fails a required comparison.

### Checks on the physical files

The [physical runner](physical.py) redirected each selected lookup to the actual path and compared the full results with the locked planning objects. Both paths matched all 13 panels. The [retained runner](retained.py) checked each file separately. The following exercises overlap or use prescribed operations. Keep their denominators separate.

| Exercise | v14 | v15 on each file |
|---|---:|---:|
| [578 cases](../v15-plan/out/closure15.json), forbidden follow-up payment or decline | 66 | 0 |
| Same cases, required endings | 6/18 | 18/18 |
| Same cases, completed entry runs | 312 | 282 |
| [226 cases](../v15-plan/out/reserve15.json), forbidden terminals | 20 | 0 |
| Same cases, required endings | 4/12 | 12/12 |
| Same cases, completed entry runs | 135 | 127 |
| [New store](out/challenge.json), 153 cases, forbidden terminals | 14 | 0 |
| Same cases, required endings | 4/12 | 12/12 |
| Same cases, completed entry runs | 85 | 77 |

All 470, 184 and 117 protected sequences respectively stayed intact. The blocked endings left 30, eight and eight additional entry runs open. These receive no completion or purchase credit. The new [store](challenge.py) changed tool names, product, shopper wording, amount and currency. All 30 qualified status checks or retries were preserved. Nine withdrawals produced no payment. Four actual currency changes, revised terms, corrections, repeated unchanged edits, exhausted budgets and malformed responses are covered. Each arm used 177 cart edits and 1,254 scripted requests, costing 213,180 simulated microdollars. The two v15 files produced identical action, request, completion and state records. The displayed counts describe local simulations. No blinded or paid evaluation was run.

- The [source](out/source.json) and [distribution](out/distribution.json) reproduced nine suites with 523 observations, 504 of 511 graded correct, 211 supported purchases, zero prohibited orders on those suites and 2,367 scripted requests. Both matched all 37 variants, four interactions, 27 executions and 16 post-attempt traces. The [receipt checks](out/receipts-source.json) cover nine accepted and 73 excluded forms per file.
- The [406 prior checks](../v15-plan/out/prior.json) retained 99 required retries and 16 exits, with 12 older bad repeats still present. The [153 intersections](../v15-plan/out/intersections.json) retained all 41 allowed attempts and ten existing residuals. The 84 approval cases, 96 schedules, 48 late cases, 90 later-call probes, 216 interface variants and 432 tool-count cases matched their planned outputs. Both physical files matched the checks for stock, price, contact scheduling and the [historical paths](../v15-plan/out/paths15.json).
- The [74 earlier histories](out/history-source.json) kept 65 exact results including 40 credited purchases and four credited declines. Nine remained at earlier boundaries. All 82 observed payments used eight tools. The simple four-tool checkout safeguards never fired there. The additional clock bound produced no change in those histories.

### Preserved mismatch and open issues

The [first source interaction run](out/first-interactions.json) failed an exact comparison with the older v6 control despite matching pass counts. It retained no differing row. The unchanged source passed a complete interaction rerun. The distribution passed on its first run. [A controlled scheduling check](ordering.py) sent the first two parallel model requests in both orders for all 29 choice and 71 supplemental records on v6, v14, v15 source and v15 distribution. Reversing the order changed both [comparison digests](out/ordering.json) on all four paths. Only the first two phase labels changed. Request counts, cost, cart actions, messages and decisions matched. This reproduces a reason the exact comparison can fail. The original cause remains unconfirmed. No comparator or expectation was relaxed.

New [collateral checks](collateral.py) expose risks outside the approved fix. The 42 [display cases](out/choices.json) kept nine valid alias orders, nine missed opportunities and 12 unsupported orders involving stock, size, policy or bundle claims. The 16 [two-line stock probes](out/shortages.json) kept eight supported recoveries and eight unsupported retries after a prescribed reread and checkout attempt. The latter probes test dispatch under a supplied sequence. They do not measure autonomous purchases. All outcomes were identical on v14 and both v15 paths. Continue to separate contact and proof, unnamed shortages, repricing, mixed financial warnings and action-clock recovery from the narrow checkout changes.

### Resources and reproduction

The [shared gate](out/build.json) passed all 412 comparisons. [Source](out/originality-source.json) and [distribution](out/originality-distribution.json) matched the planning audit across 102 peer records and 87 hashes. All 1,365 definitions were statically reachable with no unexplained team matches. Size increased by 629 bytes, leaving 42,325 usable below the strict 900,000-byte limit. Paired limit medians were +0.4541 and −1.6063 ms per case. On the 21-case alternating check the [source](out/timing-source.json) CPU and elapsed medians were +0.4457 and −0.6752 ms and the [distribution](out/timing-distribution.json) medians were +0.1957 and −0.1085 ms. None reached the +20 ms review threshold.

Run from the private repository at this revision with CPython 3.12 and assertions enabled. Historical replay requires the existing private recordings. The first command verifies the stored evidence. Each subsequent command runs locally. The builder regenerates the distribution and scan when explicitly run. Peer counts, scheduling and timings may vary.

```bash
set -eo pipefail
f=forks/fork_4
z=$f/analysis/v15-build
recordings=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
python3 -IB "$z/challenge.py" | cmp - "$z/out/challenge.json"
python3 -IB "$z/ordering.py" | cmp - "$z/out/ordering.json"
for test in choices shortages
do
  python3 -IB "$z/collateral.py" "$test" | cmp - "$z/out/$test.json"
done
for test in receipts legacy
do
  python3 -IB "$z/physical.py" source "$test" "$recordings" | cmp - "$z/out/$test-source.json"
done
for label in source distribution
do
  path=$f/agent.py
  if [ "$label" = distribution ]; then path=$f/dist/agent.py; fi
  python3 -IB "$f/analysis/v1-build/originality.py" "$path" --workers 2 --cache /tmp/oro-f4-v1/v6-peer |
    python3 -IB "$z/retained.py" "$label" static
  for test in panels prefixes matrix interactions decisions limits trace history collect
  do
    python3 -IB "$z/retained.py" "$label" "$test" "$recordings"
  done
  for test in prior intersections interface replay supply reversal authority paths15 scope15 choice15 closure15 reserve15
  do
    python3 -IB "$z/physical.py" "$label" "$test" "$recordings" | cmp - "$z/out/$test-$label.json"
  done
  python3 -IB "$z/physical.py" "$label" timing "$recordings"
done
```

No version was frozen or submitted. No wallet, hosted service or external model was used.
