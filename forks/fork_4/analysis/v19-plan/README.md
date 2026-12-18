# v19 planning experiments · 2026-12-18

[Decision and rollback](../../update-plan-agent-v19-2026-12-18.md) · [Verification](out/verified.json) · [Trial generator](candidate19.py) · [Method and field index](out/anatomy19.json)

These are open, offline experiments against [frozen v18](../../agent_v18.json). The only generated agent files belong under `/tmp/oro-f4-v1/v19-plan`. The selected trial is `AMRLDUVIT`. `AMRLDUVI` is the rejected first candidate that passed the broad suites but mishandled first delivery. Neither trial is a release. No external calls, submissions, archived winner execution or wallet operations are part of this procedure.

## Reading the evidence

| Question | Experimental design and records |
| --- | --- |
| Which code can change? | [anatomy19.py](anatomy19.py) indexes definitions, callers, field reads, field writes, nested environment accesses and class order on both inputs. [paths19.py](paths19.py) and [reach19.py](reach19.py) record the actual attempt and message entry paths on matched historical prefixes. |
| Which claims can be intercepted safely? | [compare19.py](compare19.py) reruns the original cases and grades. It compares raw v18 baseline rows or the full digest with the saved v18 experiment before reporting new treatments. A checks free accessories, M rejects explicit ceramic versus metal contradictions and X rejects any differing adjective. [catalog19.py](catalog19.py) changes the product, phrasing, metadata, messages and step cap. A separately documented included accessory is a positive control. |
| Can a later answer reverse an earlier one? | [chain19.py](chain19.py) drives the public entry through a quote and two further questions at two step limits. The reader cites the first message, third message or all three. R checks complete objections. L advances only an adjacent matching offer. G accepts any past offer. Direct changes of SKU, title, color, price, currency and contact gap are separate method probes. |
| Can shipping be checked independently? | [receipt19.py](receipt19.py) instruments cart receipts, edits, attempted blocks and final actions. D separates a free-delivery requirement, U accepts a scoped revision, V retains textual zeroes and named service charges, and I applies an explicit all-in cap. N tests a net-charge shortcut. [First run](out/first.json) retains the adverse cases. The [full run](out/receipt19.json) repeats the inputs with the revisions. |
| Does the response actually reach the new checks? | [delivery19.py](delivery19.py) changes only the envelopes around the shopper answer and the edit. T accepts an exact first delivery in these two places. [eight19.py](eight19.py) repeats the first-delivery receipts with eight tools, then exercises 57 three-turn decisions. A cached edit with no demonstrated original receipt cannot establish a fresh free-delivery fact in this test. Four such rows have favorable values. Keep them separate from proven valid purchases. |
| Does contact reservation improve completion? | S holds the last contact for a narrowly defined display. P further requires a positive response naming the offered product. [contact19.py](contact19.py) uses a deliberately fallible reader that omits an earlier budget. Only the shopper's words determine the grade. [broad19.py](broad19.py) removes the singleton restriction for a separate historical probe. No recorded response is carried beyond a changed request. |
| Which neighboring paths still work? | [revisit19.py](revisit19.py) checks all originally fresh v18 episodes including internal states. It permits only the expected ordinal advance on 18 rows. Both labels in that older runner point to one disposable file. [repeat19.py](repeat19.py), [adjacent19.py](adjacent19.py), [kept19.py](kept19.py), [recheck19.py](recheck19.py), [scope19.py](scope19.py) and [controls19.py](controls19.py) retain earlier grades, payment authority, stock recovery, search, procedure, costs and history. [retry19.py](retry19.py) independently compares unconditional cart and order-key vetoes with exactly the same 406 cases. |

Each result is local to one panel. Some inputs overlap across panels. The repeat controls include both attempted and sent actions under the original grading rules. The shopping panels count actual checkout calls. A cart edit, a rejected local proposal, a completed terminal action and a correct refusal are distinct. Scripted requests cost 150 microdollars where the simulator reports that fixed rate. This is a measurement convention. Live cost and race gains remain unknown. All inspected examples are now development examples.

## Reproduction

Run in the private repository with assertions enabled. Use the existing local recordings. The archived verification command checks stored identities, counters, negative controls and evidence hashes. Regeneration of the original shared scan requires the still-frozen v18 working pair. Current peer inventories, timing and concurrent machine load can change.

```bash
set -eo pipefail
f=forks/fork_4
z=$f/analysis/v19-plan
lab=/tmp/oro-f4-v1/v19-plan
recordings=../../local-runs/fork4-v2-2026-12-17/paid
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
python3 -IB "$z/candidate19.py" base AMRLDUVI AMRLDUVIT
for name in paths19 reach19 broad19
do
  python3 -IB "$z/$name.py" "$recordings" | cmp - "$z/out/$name.json"
done
for name in anatomy19 scope19 contact19 catalog19 chain19 delivery19 eight19 retry19
do
  python3 -IB "$z/$name.py" | cmp - "$z/out/$name.json"
done
python3 -IB "$z/receipt19.py" D DU AMRLDU | cmp - "$z/out/first.json"
python3 -IB "$z/receipt19.py" N D DU DV DUV I DUVI AMRLDUVIT AMRLDUVITSP | cmp - "$z/out/receipt19.json"
for name in answers16 displays16 variation claims18 shipping18 terms18 notice18
do
  python3 -IB "$z/compare19.py" "$name" | cmp - "$z/out/$name.json"
done
for name in shopper closing
do
  python3 -IB "$z/revisit19.py" "$name" | cmp - "$z/out/$name.json"
done
for name in inventory endings dialogue groups17 width17 shop17 customer17 sequence17 follow17
do
  python3 -IB "$z/repeat19.py" "$name" | cmp - "$z/out/$name.json"
done
for name in entry16 choice16 stock16
do
  python3 -IB "$z/adjacent19.py" "$name" "$recordings" | cmp - "$z/out/$name.json"
done
for name in payment choices shortages challenge
do
  python3 -IB "$z/kept19.py" "$name" | cmp - "$z/out/$name.json"
done
for name in prior intersections interface replay reversal authority
do
  python3 -IB "$z/recheck19.py" "$name" "$recordings" | cmp - "$z/out/$name.json"
done
python3 -IB "$z/recheck19.py" timing "$recordings"
for arm in AMRLDUVI AMRLDUVIT
do
  python3 -IB "$f/analysis/v1-build/originality.py" "$lab/$arm.py" --workers 2 --cache /tmp/oro-f4-v1/v6-peer |
    python3 -IB "$z/controls19.py" "$arm" static
  python3 -IB "$z/controls19.py" "$arm" scan "$recordings"
  python3 -IB "$z/controls19.py" "$arm" history "$recordings" | cmp - "$z/out/history-$arm.json"
  for name in panels prefixes matrix interactions decisions limits trace collect
  do
    python3 -IB "$z/controls19.py" "$arm" "$name" "$recordings"
  done
done
```

Keep the trial paths, temporary logs and raw histories out of Git. [verify.py](verify.py) records SHA-256 for each local script and evidence file except the verification output itself. Pin a fresh independent test set after selecting actual build bytes.
