# Reproducing the v115 review and v116 decision

[Approved scope](../../update-plan-agent-v116-Codex-2026-12-22.md) · [Failure analysis](review-Codex.md) · [Alternatives and rollback](design-Codex.md) · [Case ledger](coverage-Codex.tsv) · [Verification record](decision-Codex.json)

Use Python 3.12.15 with assertions enabled in the private repository. The following checks require neither credentials nor a network connection.

```bash
f=forks/fork_2
a=$f/analysis
v=$a/v116-plan
python3 -IB "$a/v115-build/verify-Codex.py"
python3 -IB "$v/decision-Codex.py"
```

## What was inventoried

The [frozen indexes](../v115-build/README.md) cover 38 classes, 1,290 functions, 619 fields and 19,246 compiled scope and name pairs. The [binding archive](decision/bindings-Codex.json.xz) compares every prior definition and use in the isolated, combined and selected arms. In `selected` 19,110 bindings retain identical mapped uses, 136 change uses or positions in 45 scopes, and 68 new scope and name pairs account for 109 instructions in 59 scopes. No old binding is unmatched. There are 87 removed and 90 added indirect access descriptions in changed hunks, including the same dictionary lookups now expressed with constant keys. Unchanged method resolution and field sets are required.

The [literal ledger](literal-sites-Codex.tsv) maps five definitions and 104 compiled reads to exact source strings. Each replacement is a read of an immutable module string. There is no local or closure binding to those names. Each original token is matched to one load, even when several share a line. `trials-Codex.py` expands the constants and checks the original abstract syntax tree. The verifier then compares every trial's source outside the body of `note_reply` to the compacted control. The new conditional load of `eligible` at trial line 8246 follows its assignment at 8235 in the same live-reply block. No such local is read on a failed or literal reply.

| Evidence | Contents |
|---|---|
| [Graph](decision/graph-Codex.json.xz), [callers](decision/functions-Codex.tsv), [field sites](decision/state-Codex.tsv) | 2,144 compiled scopes, 619 fields, 267 fields with multiple writers, 192 spanning areas and 323 Loom fields. Includes aliases, optional reads and component activity. |
| [Variables](decision/variables-Codex.tsv.xz), [flow](decision/flow-Codex.json.xz), [conditional loads](decision/conditional-Codex.tsv) | 19,314 bindings, 45,872 loads, 48,332 arcs and 1,731 joins with multiple possible origins. The conditional ledger has 48 rows. Possible origins still require path-specific checks. |
| [Instance profile](decision/trace-Codex.json.xz), [other objects](decision/components-Codex.json), [differences](profile-diff-Codex.json) | 1,222 retained visits, 312 of 323 Loom fields observed including missing-key probes, 40 transition examples and 210 component fields at 395 sites. All observations match their archived expected observations. The separate opening cases exercise `initial_read`. The 11 absent fields in the [profile summary](decision/trace-Codex.json) remain unobserved by that sample. |
| [Reply traces](trace-pairs-Codex.json.xz), [interventions](edges-Codex.json.xz), [timing](interleave-Codex.json.xz) | 418 paired cases with 1,726 replies per program. Snapshots at selected line entries and return record changes since the previous snapshot. Each wrapped visit must reproduce the original. The interventions deliberately change one field. The timing test moves a real write. |
| [Request checks](requests-Codex.json), [ownership](ownership-Codex.json), [combined restrictions](duties-Codex.json.xz) | Controlled complete and incomplete briefs, eight fresh-versus-retained cache checks and four runs of 152 obligations. These do not measure autonomous model error rates. |
| [Opening controls](decision/baskets-Codex.json.xz), [cart responses](decision/partial-Codex.json), [prices](decision/pricing-Codex.json), [order](decision/order-Codex.json) | 190 opening cases, 66 altered responses, 22 price probes and eight passes on 252 product histories. Frozen, compact and selected programs preserve the original observations. |
| [Historical record](decision/history-Codex.json), [screen](decision/screen-selected-Codex.json), [chronology](decision/full-selected-Codex.json), [dialogue](decision/dialogue-Codex.json) | The same 39,554 store histories, 10,704 chronological cases and 568 protections, plus 8,597 conversations in three orders. Unchanged weaknesses include 24 unfinished chronological cases and 384 missed purchases in the dialogue panel. The separate 34,640 physical labels reuse earlier observations. |
| [Revisions](decision/combined-Codex.json), [approval](decision/approval-Codex.json), [constraints](decision/constraints-Codex.json), [products](decision/products-Codex.json) | The scripts also retain v110 as a reference. Use the paired v115 observations for the plan. The `gain` field relative to v110 does not measure a gain over v115. |

Trial archives store only differences against [frozen visits](base-visits-Codex.json.xz). The per-arm revision deltas reference [frozen revisions](../v115-build/combined-Codex.json.xz). Inputs, effects, charges, contacts, model requests and terminal observations remain available. No recorded model result is used to continue a changed request. The controlled fixtures prescribe what the agent is asked to attempt. A traced match alone cannot establish untested runtime keys, spontaneous model behavior or a race result.

## Regenerating the study

Use a disposable checkout. Regeneration writes lab evidence. The offline compatibility run needs the existing private historical observations. The peer inventory can change as other forks advance. Neither the plan nor the commands install a numbered v116.

```bash
set -eu
f=forks/fork_2
a=$f/analysis
v=$a/v116-plan
k=$a/v112-plan
root=$(mktemp -d)
q=$root/lab
mkdir -p "$v/decision"
python3 -IB -Werror "$v/trials-Codex.py" "$q" limited
python3 -IB "$v/panels-Codex.py" "$q" "$v" base
for arm in compact indirect broad order grant narrow neutral paired active combined limited
do
    python3 -IB "$v/panels-Codex.py" "$q" "$v" "$arm"
    python3 -IB "$v/revisions-Codex.py" "$q" "$v" "$arm"
done
for arm in base limited
do
    python3 -IB "$v/panels-Codex.py" "$q" "$v" "$arm" --reverse
done > "$q/reverse.log"
python3 -IB "$v/bindings-Codex.py" "$q" "$v/decision"
python3 -IB "$v/literals-Codex.py" --write
python3 -IB "$v/inventory-Codex.py" "$q"
python3 -IB "$v/inventory-Codex.py" "$q" --check
python3 -IB "$v/profile-diff-Codex.py" --write
python3 -IB "$v/controls-Codex.py" "$q" "$v/decision"
python3 -IB "$v/causes-Codex.py" "$v"
python3 -IB "$v/duties-Codex.py" "$v"
for name in trace ownership edges boundary interleave requests
do
    python3 -IB "$v/$name-Codex.py" "$q" "$v"
done
for mode in revisions approval constraints products contracts full screen
do
    python3 -IB "$k/replay-Codex.py" "$q" "$mode" - selected
done
python3 -IB "$a/v59-build/team-Codex.py" "$q/arms/selected.py" "$root/public" > "$q/team.txt"
python3 -IB "$k/replay-Codex.py" "$q" compat ../../local-runs/fork2-v24-2026-12-17/paid selected
python3 -IB "$a/v71-plan/peer-Codex.py" "$root/features" "$q/arms/selected.py" > "$q/builder.json"
python3 -IB "$v/decision-Codex.py" "$q"
python3 -IB "$v/decision-Codex.py"
```

The first run produced the isolated arms before assigning the `selected` alias. The generated source hashes must match either way. When reproducing the profile, only an equal shift in three short-circuited owner lookups is permitted beyond the four named new reads. Any other difference requires review. The case ledger has 1,928 rows across the main comparison and extra language panel. The timing test keeps a separate ledger because the first approved write precedes the cancellation.
