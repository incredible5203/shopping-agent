# Reproducing the train v118 review and v119 decision

[Review](review-Codex.md) · [Trial design](design-Codex.md) · [Plan](../../update-plan-agent-v119-Codex-2026-12-22.md) · [Decision and hashes](decision-Codex.json) · [Control archive](../../agent_v118.json)

Run from the private repository under Python 3.12.15 with assertions enabled. Both verification commands are read-only and use the committed evidence.

```bash
f=forks/fork_2
a=$f/analysis
v=$a/v119-plan
python3 -IB "$a/v118-build/verify-Codex.py"
python3 -IB "$v/decision-Codex.py"
```

## Evidence index

* The [coverage table](coverage-Codex.tsv) includes all 4,480 main and timed visits. The [loss ledger](losses-Codex.tsv) maps each of the 368 failed mixed visits to a paired trace. The [property table](properties-Codex.tsv) joins 1,040 buyer requests, replies and seller outcomes. These cases are separate analyses with possible overlap.
* The [trace pairs](final/trace-pairs-Codex.json.xz) include 970 matched cases and 3,510 replies per program with method entries, state changes, local variables, arguments and payment checks. The [filter](conditions-trace-Codex.json.xz) and [appliance](air-trace-Codex.json.xz) records include full, sparse and mismatched observations. Instrumented visits must reproduce uninstrumented actions and results.
* [Source bindings](final/bindings-Codex.json.xz) cover every full proposal against v118. [Graph](final/graph-Codex.json.xz), [methods](final/functions-Codex.tsv), [fields](final/state-Codex.tsv), [names](final/variables-Codex.tsv.xz), [possible definitions](final/flow-Codex.json.xz), [checked variables](final/conditional-Codex.tsv) and [consumer groups](dependencies-Codex.json.xz) link each value to its users. Locations in the review refer to v118. Candidate locations incorporate thirteen inserted definitions after line 21 and a new branch after line 8255.
* The [binding report](final/bindings-Codex.json) reconciles 19,486 names by compiled scope. Of these, 19,225 preserve all mapped uses and 261 change position or use within 70 scopes. The 128 additional pairs across 97 scopes have 184 defining or reading instructions. The selected candidate has 19,614 pairs, 2,144 compiled scopes, 38 classes, 1,290 functions and 619 fields, including 267 with multiple writers and 192 shared across features. The class resolution order and field set match the control.
* [Literal sites](literal-sites-Codex.tsv) link 171 reads and 13 assignments in each of two programs to the original spelling. Re-expansion recovers the original syntax tree and 96 indirect expressions. Two formatted strings have different quote renderings after unparsing. The verifier compares parsed expressions, retaining each line, operation and multiplicity. The unmodified index could not resolve six `PERMIT` and five `DENY` accesses through `_ga`. [The extended index](aliases-Codex.py) proves a unique module binding for each constant and the getter alias and checks the actual owner, optional field, offset and call site. It leaves the analyzed bytecode intact.
* [Load origins](origins-Codex.json) reconcile 46,157 original loads by qualified name, operation, mapped line and complete set of possible definition sites. The 188 additions yield 46,345 loads, 48,807 definition links and 1,733 joins. All 50 names subject to checked loads remain in the index. The one additional checked use is `eligible` at trial line 8269. Its only possible binding is the store at 8259 before the new branch. That same branch reads `ban` from 8018, `fm` from 7953, `msg` from 8000, `reported` from 8057 and the `self` parameter.
* The [runtime profile](final/trace-Codex.json) includes 1,222 histories and 3,475,463 accesses. Of 323 Loom fields, 312 were observed. `basket_choice, bindings, cancel_pair, card_ok, failed_scope, initial_read, list_free, loop_sent, overruled_lines, renew_at, status_start` remain static-only in this sample. Runtime role aliases, arbitrary computed keys and other tool schemas remain open coverage limits.

## Exact differences from the frozen history

The first strict history checks stopped on a changed intermediate value. The [store sweep](final/screen-selected-Codex.json) records 144 changed visits among 39,554, split across field 64, scope 16 and studio 64. Every one answers “Please wait.” Only `mandate` changes from empty to `hold` in 504 frames. A [separate uninstrumented replay](final/profile-changes-Codex.json.xz) identifies six of these cases within the profile, two in each store. Every one must match its complete record from the full sweep before its instrumented version is accepted. Actions, contacts, quantities, receipts, endings and effort match the original.

The [4,576 quantity tests](final/products-Codex.json) change 96 internal state digests. The [independent replay](final/states-Codex.json.xz) verifies 336 instances of the same single-field transition and checks all other data including action and proposal digests. On the focused contrast set the [frozen program](final/base-retained-Codex.json) already differed from the historical reference in 38 records. The [candidate](final/selected-retained-Codex.json) differs in 40. Only the two additional studio waits change, again in that one field. Both controls and both repetitions agree byte for byte. The original strict comparison failure is retained in this explanation. The new verifier rejects any unaccounted change.

The [profile difference](profile-diff-Codex.json) contains 176 new reads and six writes of `mandate`. The cancellation branch makes 23 additional pause assignments, checks `resumed_at` 23 more times and skips 23 paired lookups of `grant_note` and `cart_at`. An earlier true payment hold bypasses 13 reads each of `delivery_turn` and `msg_used` in `purchase_hold` and `msg_used` in `opening_block`. The hold causes 13 further `personal_stop` checks in `act`. Three owner lookups all increase by 241, consistent with the [independent hash-seed study](../v118-build/owners-Codex.json). All 40 recorded transition examples and 1,306,454 component events agree. Static graph equality alone cannot establish equal runtime behavior.

The [history report](final/history-Codex.json) includes 176 builder peers, 194 team comparisons with zero worst overlap, 49/49 current checks, 67 duties, 56 holds, 21 page checks, nine resource scenarios and 672 recovery histories. Legacy suites remain 3/4, 1/4, 5/7, 15/25 and 38/42 with the final suite exiting 1. The same 10,704 chronology, 568 protection, 3,080 revision and three orders of 8,597 conversations retain their respective observation contracts. No paid inference ran.

## Regenerating the studies

Use a disposable checkout. These commands overwrite generated research evidence. The programs under test go into scratch. A local historical control directory is required for compatibility checks. If a changed model request occurs, stop reusing the history and retain that discrepancy.

```bash
set -eu
f=forks/fork_2
a=$f/analysis
v=$a/v119-plan
k=$a/v112-plan
dst=$v/final
root=$(mktemp -d)
q=$root/next
mkdir -p "$dst"
python3 -IB "$v/trials-Codex.py" "$q" joined
echo '"joined"' > "$q/choice.json"
python3 -IB "$v/sweep-Codex.py" "$q"
for arm in base joined
do
    python3 -IB "$v/panels-Codex.py" "$q" "$v" "$arm" --reverse
done > "$q/reverse.log"
python3 -IB "$v/separate-Codex.py" "$q" "$dst"
python3 -IB "$v/timing-Codex.py" "$q" "$dst" joined limited keep cancel all selected
for flag in '' --fresh
do
    python3 -IB "$v/conditions-Codex.py" "$q" "$v" joined compact attr cap terms keep plain all cancel limited veto proof mixed strict lookup $flag
    python3 -IB "$v/conditions-Codex.py" "$q" "$v" joined mixed --trace $flag
    python3 -IB "$v/conditions-Codex.py" "$q" "$v" joined --reverse $flag
done
for name in guard extraction ceiling
do
    python3 -IB "$v/$name-Codex.py" "$q" "$v"
done
for name in causes duties
do
    python3 -IB "$v/$name-Codex.py" "$v"
done
python3 -IB "$v/interruptions-Codex.py" "$root/interruptions" "$v"
for name in controls ownership trace bindings
do
    python3 -IB "$v/$name-Codex.py" "$q" "$dst"
done
python3 -IB "$v/inventory-Codex.py" "$q"
python3 -IB "$v/inventory-Codex.py" "$q" --check
for name in dependencies literals profile-diff origins losses
do
    python3 -IB "$v/$name-Codex.py" --write
done
for mode in revisions approval constraints products full screen
do
    python3 -IB "$k/replay-Codex.py" "$q" "$mode" - selected
done
python3 -IB "$v/states-Codex.py" "$q" "$dst"
```

The historical contract runner first produces three complete dialogue replays. Its older equality assertion then detects the two additional waiting histories described above. Keep the error and require that exact location before running the paired collector. Any other failure needs investigation.

```bash
if ! python3 -IB "$k/replay-Codex.py" "$q" contracts - selected > "$q/strict.log" 2>&1
then
    grep -F "assert data['results']==read(P/'retained-Codex.json')['results']" "$q/strict.log"
fi
python3 -IB "$v/contracts-Codex.py" "$q"
python3 -IB "$a/v59-build/team-Codex.py" "$q/arms/selected.py" "$root/public" > "$q/team.txt"
python3 -IB "$k/replay-Codex.py" "$q" compat ../../local-runs/fork2-v24-2026-12-17/paid selected
python3 -IB "$a/v71-plan/peer-Codex.py" "$root/features" "$q/arms/selected.py" > "$q/builder.json"
python3 -IB "$v/decision-Codex.py" "$q"
python3 -IB "$v/decision-Codex.py"
```

The read-only verifier checks the archived hashes. Regeneration can encounter more comparison peers, a different owner-lookup count or a different Python bytecode layout. Review those changes explicitly before any subsequent build.
