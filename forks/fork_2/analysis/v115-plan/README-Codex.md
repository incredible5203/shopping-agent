# Reproducing the v114 review and v115 choice

[Summary](../../update-plan-agent-v115-Codex-2026-12-22.md) · [Failure analysis](review-Codex.md) · [Selection and rollback](design-Codex.md) · [Case table](coverage-Codex.tsv) · [Manifest](decision-Codex.json)

Use Python 3.12.15 with assertions enabled in the private repository. These commands verify the archived evidence without network access, inference costs or an installation.

```bash
f=forks/fork_2
a=$f/analysis
v=$a/v115-plan
python3 -IB "$a/v114-build/verify-Codex.py"
python3 -IB "$v/decision-Codex.py"
```

## What the evidence covers

The [frozen inventory](../v114-build/README.md) records 38 classes, 1,290 functions, 620 fields and 19,243 compiled scope and name pairs. [The lab comparison](bindings-Codex.json.xz) reconciles every previous binding with the isolated arms, combined alternatives and initial alias. Its [graph](graph-Codex.json) belongs to the rejected arm. The [chosen comparison](decision/bindings-Codex.json.xz) keeps 19,219 bindings with identical remapped uses, accounts for 24 changed uses or positions and adds three local names, `eligible, waived, marked`. No old compiled binding is unmatched. The owner-qualified optional field `Loom.waived_grant` disappears. Five indirect accesses enter and four leave in the changed regions. All method resolution orders are preserved. Computed tool fields and runtime envelopes require the paired observations as well as static indexes.

| Candidate evidence | Interpretation |
|---|---|
| [Graph](decision/graph-Codex.json.xz), [callers](decision/functions-Codex.tsv), [field sites](decision/state-Codex.tsv) | 2,144 compiled scopes, 619 fields, 267 fields with multiple writers and 192 spanning areas. Includes 323 Loom fields. |
| [Variables](decision/variables-Codex.tsv.xz), [flow](decision/flow-Codex.json.xz), [conditional loads](decision/conditional-Codex.tsv) | 19,246 bindings, 45,752 loads, 48,212 arcs and 1,731 joins with multiple possible origins. The conditional index has 48 rows. Joins are possible sources, not proof of actual execution. |
| [Observed sites](decision/trace-Codex.json.xz), [other objects](decision/components-Codex.json) | 1,222 retained visits observe 312 of 323 Loom fields, including optional reads of missing keys. Other components cover 210 fields and 395 sites. Read counts in short-circuited owner lookups can vary as documented in the frozen build. |
| [Paired locals](trace-pairs-Codex.json.xz), [state interventions](edges-Codex.json.xz), [compound tests](duties-Codex.json.xz) | 149 scripts, two contrasting seller routes, both programs and 2,616 reply calls. The line tracer records the state visible before executing each line and at return. A recorded change can originate on the preceding line. Wrapping must reproduce the original uninstrumented visit. |
| [Opening controls](decision/baskets-Codex.json.xz), [altered cart views](decision/partial-Codex.json), [prices](decision/pricing-Codex.json), [order](decision/order-Codex.json) | 190 opening cases, 66 responses, 22 price probes and eight passes on 252 product histories. The selected, factoring and control versions match the original observations. |
| [Replays](decision/history-Codex.json), [failed physical cases](decision/cases-Codex.json.xz), [rejected histories](rejected-full-selected-Codex.json) | The accepted scope repeats 39,554 store histories, 10,704 chronological cases and 568 protections. It preserves 8,208 and 552 correct in the latter two, including the same 24 unfinished chronological cases. Three orders of 8,597 conversations yield the same 4,569 correct and 384 misses. The 3,080 revisions agree with v114 in full across all three candidate orders. |

The broad trace does not exercise `basket_choice, bindings, cancel_pair, card_ok, failed_scope, initial_read, list_free, loop_sent, overruled_lines, renew_at, status_start`. Separate opening tests exercise `initial_read`. The broad trace reads `waived_swap` and `copy_left` without setting either. Paired scripts observe both writes. The remaining fields stay in the review even when no event was observed. The [ownership experiments](ownership-Codex.json) separate cache lifetime from iteration order. Unknown world formats, dynamic seller keys, multilingual text and arbitrary user-defined tool shapes remain unverified.

## Regenerating the results

Use a disposable checkout. Regeneration writes lab evidence. Keep the two scratch roots separate. The first is a lab across 18 alternatives where the old replay runner uses `selected` for the rejected `complete`. The second uses `selected` for `letter`. Neither changes the installed artifact. Only the numbered v114, earlier controls and local fixture code supply the agent and data. Local compatibility requires the existing private historical observations.

```bash
set -eu
f=forks/fork_2
a=$f/analysis
v=$a/v115-plan
k=$a/v112-plan
root=$(mktemp -d)
lab=$root/lab
q=$root/scope
control=$root/control
mkdir -p "$v/decision"
python3 -IB -Werror "$v/trials-Codex.py" "$lab" "$q"
python3 -IB "$v/causes-Codex.py" "$v"
python3 -IB "$v/panels-Codex.py" "$lab" "$v" base
for arm in eligible chain chain-copy report cancel block restart chain-copy-report report-cancel chain-copy-cancel chain-copy-report-cancel chain-copy-report-cancel-restart inscription lift quote focused letter complete
do
    python3 -IB "$v/panels-Codex.py" "$lab" "$v" "$arm"
    python3 -IB "$v/revisions-Codex.py" "$lab" "$v" "$arm"
done
for arm in base complete letter
do
    python3 -IB "$v/panels-Codex.py" "$lab" "$v" "$arm" --reverse
done
python3 -IB "$v/challenge-Codex.py" "$lab" "$v"
python3 -IB "$v/bindings-Codex.py" "$lab" "$v"
python3 -IB "$v/bindings-Codex.py" "$q" "$v/decision"
python3 -IB "$v/inventory-Codex.py" "$q"
python3 -IB "$v/inventory-Codex.py" "$q" --check
python3 -IB "$v/controls-Codex.py" "$q" "$v/decision"
python3 -IB "$v/trace-Codex.py" "$q" "$v"
python3 -IB "$v/ownership-Codex.py" "$q" "$v"
python3 -IB "$v/edges-Codex.py" "$q" "$v"
python3 -IB "$v/duties-Codex.py" "$v"
python3 -IB "$v/rejected-Codex.py" "$lab" "$v"
python3 -IB "$k/replay-Codex.py" "$lab" full - selected
for mode in screen contracts
do
    if python3 -IB "$k/replay-Codex.py" "$lab" "$mode" - selected
    then
        echo 'Unexpected agreement of the rejected arm'
        exit 1
    fi
done
python3 -IB "$a/v114-plan/trials-Codex.py" "$control"
cmp "$control/arms/selected.py" "$f/agent_v114.py"
for path in "$control" "$q"
do
    for mode in revisions approval constraints products contracts full screen
    do
        python3 -IB "$k/replay-Codex.py" "$path" "$mode" - selected
    done
done
python3 -IB "$a/v59-build/team-Codex.py" "$q/arms/selected.py" "$root/public" > "$q/team.txt"
python3 -IB "$k/replay-Codex.py" "$q" compat ../../local-runs/fork2-v24-2026-12-17/paid selected
python3 -IB "$a/v71-plan/peer-Codex.py" "$root/features" "$q/arms/selected.py" > "$q/builder.json"
python3 -IB "$v/decision-Codex.py" "$q" "$lab" "$control"
python3 -IB "$v/decision-Codex.py"
```

The rejected screen stops on a required write. The rejected contract replay stops on the expanded quantity comparison after writing the three-order dialogue evidence. Verify both concrete differences in the saved archives. A different failure does not substantiate rejection. The approved replay must finish. The original run repeated interrupted checks individually, with the contract extras run against the already matched three dialogue orders. Static peer sets may change as other forks advance. Use the original snapshots when comparing counts. A passing local check gives no assurance of backend acceptance or a race result.
