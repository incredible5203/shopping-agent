# fork_4 v18 planning evidence · December 18, 2026

The [decision](../../update-plan-agent-v18-2026-12-18.md) selects **RFSTUZ** from [frozen v17](../../agent_v17.json). [The saved checks](out/verified.json) identify the exact candidate and hash each experiment script and result. The [generator](candidate18.py) reads committed bytes and writes disposable files under `/tmp/oro-f4-v1/v18-plan`. No working agent or frozen version is generated here.

## How to read the comparisons

| Test | Scope |
| --- | --- |
| [Anatomy](anatomy18.py) and [exposure](reach18.py) | Name-based definition and state index, nested environment receivers, observed call stacks, counts at the last available contact and internal method-count changes. [Historical paths](paths18.py) retain the first changed request boundary. |
| [Repeat](repeat18.py) | Reuse the original v17 source rows for dialogue, inventory and endings. Replace the build-specific two-file equality check with comparisons against a pinned control and multiple distinct trial files. For other retained panels change the variant list and reference version. Recheck original inputs and raw rows, traces or stable digests. |
| [Terms](terms18.py) | 26 single replies at two step caps plus 14 pairs with three choices of citation. A qualifying discount is itemized. The older case reporting only a lower total has inconsistent arithmetic and cannot establish discount recovery. A later plain affirmative keeps the prior ceiling. |
| [Notice](notice18.py) | 25 modes at four step caps. The stale-step mutation applies only to the actual offer. Applying it to earlier interview questions made the simulator reject the next call for a local ordinal mismatch. A denied contact check is recorded separately from an actual send. |
| [Shipping](shipping18.py) and [claims](claims18.py) | Separate diagnostic variants on the selected bytes. The shipping revision uses two step caps with a confirmed two-turn conversation. A long interview can otherwise consume a contact before the first offer. Material truth is graded from the listing, including finish and shape. |
| [Schedule](schedule18.py) | Reconstruct the earlier reservation and display filter, then reapply the frozen v17 changes and each new unit. Compare the same shopper scripts and across-step contact counts. |
| [Adjacent](adjacent18.py), [retained](kept18.py), [cross-checks](recheck18.py), [scope](scope18.py) and [controls](controls18.py) | Established payment, authority, cart, search, ranking, choice, stock, timing, procedure, historical and tool-interface checks. The final gate and originality scans use local peers. |

R expands complete reply forms, S handles explicit size substitution, F binds a follow-up to the prior offer, T checks the final payable ceiling and U recognizes direct removal of the ceiling. Z closes a narrow requested notice. H attempts an end notice without the contact exception. E adds the exception with a redundant direct-result check. W removes the request and store restrictions for a negative control. X rejects answer prefixes, G binds unrelated questions, and K applies the ceiling to sticker price. RFTE is retained as a rejected first trial. It lost valid corrections and increased direct-result reads on three cancellation cases. The narrower notice experiment Z can be rolled back separately.

The control has no change relative to itself, even when it performs poorly. Totals refer to one panel at a time. A completed refusal can still be unwarranted. A contact, a proposed action and a transmitted checkout are distinct events. Customer wording and order eligibility are fixed within each paired comparison. The failed trials are development observations. Keep fresh cases for the physical build.

## Reproduction

Run from the private repository with assertions enabled. Use the existing local recordings for historical replay. The first command verifies the saved evidence. The rest regenerate comparison inputs in a disposable directory and check deterministic outputs. Local timing and the inventory of comparison files can change.

```bash
set -eo pipefail
f=forks/fork_4
z=$f/analysis/v18-plan
lab=/tmp/oro-f4-v1/v18-plan
recordings=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
python3 -IB "$z/candidate18.py" base RFTE RFSTU Z RFSTUZ
for name in paths18 reach18
do
  python3 -IB "$z/$name.py" "$recordings" | cmp - "$z/out/$name.json"
done
for name in anatomy18 scope18 terms18 notice18 shipping18 claims18
do
  python3 -IB "$z/$name.py" | cmp - "$z/out/$name.json"
done
for name in dialogue inventory endings groups17 width17 shop17 customer17 sequence17 follow17
do
  python3 -IB "$z/repeat18.py" "$name" | cmp - "$z/out/$name.json"
done
for name in answers16 displays16 entry16 choice16 stock16
do
  python3 -IB "$z/adjacent18.py" "$name" "$recordings" | cmp - "$z/out/$name.json"
done
python3 -IB "$z/schedule18.py" | cmp - "$z/out/schedule18.json"
for name in payment choices shortages challenge
do
  python3 -IB "$z/kept18.py" "$name" | cmp - "$z/out/$name.json"
done
for name in prior intersections interface replay reversal authority
do
  python3 -IB "$z/recheck18.py" "$name" "$recordings" | cmp - "$z/out/$name.json"
done
python3 -IB "$z/recheck18.py" timing "$recordings"
for arm in RFTE RFSTUZ
do
  python3 -IB "$f/analysis/v1-build/originality.py" "$lab/$arm.py" --workers 2 --cache /tmp/oro-f4-v1/v6-peer |
    python3 -IB "$z/controls18.py" "$arm" static
  python3 -IB "$z/controls18.py" "$arm" scan "$recordings"
  python3 -IB "$z/controls18.py" "$arm" history "$recordings" | cmp - "$z/out/history-$arm.json"
done
for name in panels prefixes matrix interactions decisions limits trace collect
do
  python3 -IB "$z/controls18.py" RFSTUZ "$name" "$recordings"
done
```

The strict legacy trace check rejected RFTE on the extra reads. [The independent comparison](out/reach18.json) records those exact deltas. Only RFSTUZ is eligible for the full collection above. Do not copy raw histories or temporary agents into Git. No live inference, wallet operation, archived winner execution or held-out test is needed.
