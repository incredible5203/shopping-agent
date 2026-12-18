# fork_4 v17 planning evidence · December 18, 2026

The [decision](../../update-plan-agent-v17-2026-12-18.md) selects BDNQU from [frozen v16](../../agent_v16.json). [Verification](out/verified.json) binds the decision, grades and rejected alternatives to exact source hashes. The temporary generator checks the source, distribution and freeze at `2d1798417503a681f54d2015e2e0544dac5581ba`. All trial agents are disposable. No operational v17 file is written.

| Evidence | What it establishes |
|---|---|
| [Dependency graph](out/anatomy17.json) and [paths](out/paths17.json) | Name-based calls, inherited methods, field access and nested environment accesses. Historical checkout and choice paths use the same request boundaries. The test stops at a changed request. |
| [Shop](out/shop17.json), [envelopes](out/groups17.json) and [widths](out/width17.json) | Recreate 82 full v16 shops against their original action and method traces, then independently change 14 envelope contracts at three budgets and 11 group modes at three widths in both orders. B checks fresh group metadata before unwrapping. G drops request equality. L assumes one extra result per group. Only the width test is a prescribed continuation. |
| [Customer](out/customer17.json), [paired responses](out/sequence17.json) and [varied follow-ups](out/follow17.json) | Real `agent_main` with scripted replies, models and store. D recognizes delays, N an alternative color, Q stops unnecessary gate work, U uses the latest recorded choice reply. BDNQ tracks individual lines, BDNQT tracks prior lines until another recognized offer. Both lose supported outcomes. XQ uses an overbroad prefix and KQ compares a nominal price to a total. |
| [Legacy replies](out/answers16.json), [displays](out/displays16.json), [choice](out/choice16.json), [entry](out/entry16.json) and [stock](out/stock16.json) | Reuse frozen grades and input digests. The 96 choice cases are accompanied by separate sets of 29, 71 and 13 supporting checks. The 46 entry cases and 105 stock continuations preserve all earlier traces. |
| [Reservation](out/schedule17.json) | Reconstruct the v16 PAVESF trial. Combine it with BDNQU only in a separate directory. Compare the same 63 replies, 162 displays and an additional 108 variations against v16. Positive display results do not overcome the new violations on the two reply sets. |
| [Payment](out/payment.json), [challenge](out/challenge.json), [choices](out/choices.json), [shortages](out/shortages.json) and [interface scope](out/scope17.json) | Recheck 578 and 226 cases, 153 additional payment cases, 42 alias cases, 16 stock cases on both original and aligned clocks, 432 store contracts and 412 step limits. |
| [Prior paths](out/prior.json), [intersections](out/intersections.json), [replay](out/replay.json), [interface](out/interface.json), [authority](out/authority.json) and [reversal](out/reversal.json) | Protect valid retries, exit obligations, recovery, cancellation, quote and delivery checks. Keep the existing gaps visible. |
| [BDNQ](out/BDNQ.json), [BDNQT](out/BDNQT.json), [BDNQU](out/BDNQU.json), [timing](out/timing.json), [gate](out/gate-BDNQU.json) and [peer comparison](out/originality-BDNQU.json) | All three pass broad checks. The paired reply tests distinguish the failures. The [first scan interruption](out/peer-change.json) records the failed read-stability check and the independent before and after peer totals. |

## Grading limits

Customer and stock fixtures are synthetic. A changed wire digest includes arguments. Exact text checks use all customer messages. The 52-case lamp comparison extends the original targeted grade to the explicit counteroffer. Other catalog risks remain outside that count. Alternative wording, conditional totals and corrections have separate grades. The 98-case reply fixture includes 24 ungraded controls, including mixed or stale replies and a separate duty. A matching gray spelling or ceramic material agrees with the row. Each step and message cap is a separate trial. The two-contact tests vary the citation a reader supplies even when both offers are visible.

The original wrong-step simulator rejected the next request because it assumed the server ordinal always equaled the local log length. The fixture now tracks the log index separately and returns the actual requested server step after the stale response. The width comparison records both added and removed checkout transmissions. The earlier choice report measured deltas from v15. Here the control is v16, so compare raw actions and grades before computing new deltas. Tests already inspected belong to the development set.

Completion, transmission, correctness, warranted refusal and a retained boundary are separate measures. Scripts charge a fixture-specific amount per model call. No live inference, wallet, submission, archived-agent execution or private held-out material was used.

## Reproduction

Run in the private repository with CPython 3.12 and assertions enabled. The first verification uses the saved data. Historical replays need the existing local recordings. Run the full sequence serially because inherited checks share working files. Recreate the panels before the scheduling and follow-up checks.

```bash
set -eo pipefail
f=forks/fork_4
z=$f/analysis/v17-plan
lab=/tmp/oro-f4-v1/v17-plan
recordings=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
python3 -IB "$z/candidate17.py" base B DNQU BDNQ BDNQT BDNQU
python3 -IB "$z/paths17.py" "$recordings" | cmp - "$z/out/paths17.json"
for test in anatomy17 scope17 groups17 width17 shop17 customer17 sequence17 follow17
do
  python3 -IB "$z/$test.py" | cmp - "$z/out/$test.json"
done
for test in answers16 displays16 entry16 choice16 stock16
do
  python3 -IB "$z/adjacent17.py" "$test" "$recordings" | cmp - "$z/out/$test.json"
done
python3 -IB "$z/schedule17.py" | cmp - "$z/out/schedule17.json"
for test in payment choices shortages challenge
do
  python3 -IB "$z/kept17.py" "$test" | cmp - "$z/out/$test.json"
done
for test in prior intersections interface replay reversal authority
do
  python3 -IB "$z/recheck17.py" "$test" "$recordings" | cmp - "$z/out/$test.json"
done
python3 -IB "$z/recheck17.py" timing "$recordings"
for arm in BDNQ BDNQT BDNQU
do
  python3 -IB "$f/analysis/v1-build/originality.py" "$lab/$arm.py" --workers 2 --cache /tmp/oro-f4-v1/v6-peer |
    python3 -IB "$z/controls17.py" "$arm" static
  for test in scan panels prefixes matrix interactions decisions limits trace history collect
  do
    python3 -IB "$z/controls17.py" "$arm" "$test" "$recordings"
  done
done
```

Timing and peer inventories can change. A successful scan requires a stable input during fingerprinting. On any digest mismatch retain the failing result, compare the actions, questions and grades, and investigate the [known concurrent startup ordering](../v16-build/out/ordering.json) before attributing the difference. Keep raw recordings and temporary agents outside Git.
