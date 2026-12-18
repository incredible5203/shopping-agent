# Offline investigation of fork_4 v26 · December 18, 2026

[Decision and rollback](../../update-plan-agent-v27-2026-12-18.md) · [Frozen control](../../agent_v26.json) · [Paid reference](../v26-eval/README.md) · [Checks and hashes](out/verified.json)

**The implementation selection is `RAF`**, pinned by [split27.py](split27.py). The initial four-change trial `RAFZ`, pinned by [anatomy27.py](anatomy27.py), failed the old approval and event digests. Both runs are preserved. The [candidate generator](candidate27.py) builds disposable copies of v26 from `bdfc15084c807f6897f746c89b7941d6e031a935`. The [evaluation commit](../v26-eval/results.json) is `417e126e4d273b857578016fa30721da0a24e567`. No paid call, public practice, agent edit or freeze is part of this investigation.

| Trial | Question |
| --- | --- |
| R, D, L | Can the attribute reader tolerate one proven rejected group? D drops the count check. L blocks every unread line. |
| A, W | Can a bare approval proposal be clarified before sending? W also changes proposals with conditions or other subjects. |
| F | Can an alternate fabric offer, a Jute reply and two incompatible alternatives be handled on the one-contact path? |
| Z, G | Can a longer withdrawal or a simultaneous same-item price or stock event safely cancel an apparent grant? |
| RAFZ, RAF | Test the full interaction first. Remove only Z and rerun independently against the original controls. |

## How to read the records

* [Paid facts](out/paid27.json) use the pinned shop actions and actual fixture answers. [The paired summary](out/summary27.json) expresses money deltas as integer billionths of a dollar. [The existing regrader](../v26-eval/report.py) checks the source evidence, v20 reference and costs.
* [Dispatch](dispatch27.py) uses a controlled role and duty projection, a live shop copy, an explicit gate stage for recorded messages and a scripted proposal when requested. It has no model inference. [Coverage](coverage27.py) stops at the first divergent action, withholds recorded final declines and checks the purchase boundary only on recorded orders. [Visible detail pairs](visible27.py) restrict the group to already known distinct products. Neither can observe the original model batch boundaries. [Authority](approval27.py), [contact timing](slots27.py) and [ownership](owners27.py) isolate competing causes. The known fixture column is diagnostic only.
* [Substitution and filling](branch27.py) branch directly in a copy of the static shop. Compare [post-edit](post27.py) and [empty-cart](empty27.py) delayed corrections before drawing any conclusion about automatic edits. [Transport](transport27.py) counts eight stale cuts separately. The artificial discrepancy probes change only the indicated local state.
* [The batch](batch27.py) compares 50 previous panels and 35 inherited jobs. [The second run](out/split27.json) repeats these and 18 further checks with `RAF`. Each job has a fresh interpreter. An equal result is stored as a digest of the normalized comparison's actual output. A differing result includes the actual data. For the 32 exact inherited jobs the nested digest contains the candidate identity, so the digest changes while both runs still equal their independently normalized older control. [The verifier](verify.py) separately checks the two carried changes and the ten revised permission proposals. [Remaining IDs](out/remaining27.json) are per-suite, potentially overlapping, and include transmission-only checks. Avoid summing them into an episode score.
* [Strict RAF checks](out/RAF.json) include the original prefixes. [Six other checks on RAFZ](out/retained27.json) omit the failed prefixes. [The failure capture](prefix27.py) requires precisely the original assertion and captures the compared values from its frame. [Approval rows](out/earlier27.json) and [event rows](out/events27.json) decompose it independently. None of the previous test expectations has been edited.
* [Paths](paths27.py) and [contact reach](reach27.py) use 74 local v2-era recordings, independent of the 540 paid tasks. Nine model boundaries terminate replay. [Originality](out/originality-RAF.json), [the local gate](out/gate-RAF.json) and paired timing are snapshots. New peers and machine load can change those measurements.

## Verify the saved evidence

Run from the private repository root while v26 is the working source. The verifier checks the working bytes and immutable records. It does not need the older private recordings.

```bash
set -euo pipefail
f=forks/fork_4
z=$f/analysis/v27-plan
python3 -IB "$f/analysis/v26-build/verify.py" | cmp - "$f/analysis/v26-build/out/verified.json"
python3 -IB "$f/analysis/v26-eval/report.py"
python3 -IB "$f/analysis/v26-eval/terminal.py" | cmp - "$f/analysis/v26-eval/terminal.json"
python3 -IB "$z/verify.py" | cmp - "$z/out/verified.json"
```

## Reproduce the experiments

Use a separate working copy for regeneration. These commands refresh local evidence files. The older private inputs must be available for history and inherited controls. Use the same frozen revision and Python 3.12 with assertions enabled. Keep the saved audit for comparison because clock measurements and peer catalogs can vary.

```bash
set -euo pipefail
f=forks/fork_4
z=$f/analysis/v27-plan
lab=/tmp/oro-f4-v1/v27-plan
recordings=../../local-runs/fork4-v2-2026-12-17/paid
mkdir -p "$z/out" "$lab"
run_probe() {
  local label="$1" script="$2"
  shift 2
  python3 -IB "$z/$script.py" "$@" > "$lab/$label.json"
  cp "$lab/$label.json" "$z/out/$label.json"
}
python3 -IB "$z/candidate27.py" base RAF RAFZ
for probe in anatomy27 paid27 transport27 post27 empty27 owners27 branch27 visible27
do
  run_probe "$probe" "$probe"
done
run_probe dispatch27 dispatch27 R RAFZ
run_probe coverage27 coverage27 3
for probe in approval27 slots27 summary27
do
  run_probe "$probe" "$probe"
done
run_probe earlier27 earlier27 Z G RAFZ RAFZG
run_probe events27 events27 R A F Z RAF RAFZ
run_probe scope27 scope27 A Z RAFZ RAFZG
run_probe preserve27 preserve27 RAFZ
run_probe fresh27-approvals fresh27 approvals A W Z AZ RAFZ
run_probe fresh27-fabrics fresh27 fabrics F RAFZ
run_probe fresh27-events fresh27 events G RAFZ RAFZG
run_probe fresh27-context fresh27 context Z RAFZ
run_probe paths27 paths27 "$recordings"
run_probe reach27 reach27 "$recordings"
run_probe carry27 carry27 timing "$recordings"
python3 -IB "$z/batch27.py" "$recordings" 6
run_probe denial27 denial27
run_probe split27 split27 "$recordings" 7
run_probe remaining27 remaining27
for arm in RAFZ RAF
do
  python3 -IB "$f/analysis/v1-build/originality.py" "$lab/$arm.py" --workers 2 --cache /tmp/oro-f4-v1/v6-peer |
    python3 -IB "$z/controls27.py" "$arm" static > "$z/out/originality-$arm.json"
  python3 -IB "$z/controls27.py" "$arm" scan "$recordings"
  cp "$lab/$arm-scan.json" "$z/out/gate-$arm.json"
  run_probe "history-$arm" controls27 "$arm" history "$recordings"
  for name in panels matrix interactions decisions limits trace
  do
    python3 -IB "$z/controls27.py" "$arm" "$name" "$recordings"
  done
done
python3 -IB "$z/controls27.py" RAF prefixes "$recordings"
run_probe RAF controls27 RAF collect "$recordings"
run_probe prefix27 prefix27 "$recordings"
run_probe retained27 retained27
python3 -IB "$z/verify.py" > "$lab/verified.json"
```

Run `python3 -IB "$z/controls27.py" RAFZ prefixes "$recordings"` separately to see the raw failure. The [saved comparison](out/prefix27.json) records both mismatches. Stop if a new mismatch appears. A script that emits only a digest can be inspected with `python3 -IB "$z/split27.py" "$recordings" --one coverage27` or another job name. Development examples have now been inspected. Reserve new tests for the physical build.
