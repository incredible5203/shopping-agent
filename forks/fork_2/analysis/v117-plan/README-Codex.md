# Reproducing the v116 review and v117 decision

[Approved scope](../../update-plan-agent-v117-Codex-2026-12-22.md) · [Failure analysis](review-Codex.md) · [Experiments and rollback](design-Codex.md) · [Per-case evidence](coverage-Codex.tsv) · [Verification record](decision-Codex.json)

Use Python 3.12.15 with assertions enabled in the private repository. These two read-only checks require no credentials or network connection.

```bash
f=forks/fork_2
a=$f/analysis
v=$a/v117-plan
python3 -IB "$a/v116-build/verify-Codex.py"
python3 -IB "$v/decision-Codex.py"
```

## Evidence index

The numbered control is pinned to commit `4df5077f8f30423d0b96797180e2dbb76bb1a3df`. The [frozen indexes](../v116-build/README.md) cover 38 classes, 1,290 functions, 619 fields and 19,314 compiled scope and name pairs. The [binding comparison](final/bindings-Codex.json.xz) covers all 16 trial programs and the selected alias. It records source hunks, changed uses, new definitions and indirect lookups. The [summary](final/bindings-Codex.json) gives program hashes, affected scopes and names. In the selected program 19,239 pairs retain identical mapped uses, 75 change uses or locations in 31 scopes, and 42 new pairs account for 56 instructions in 30 scopes. All previous bindings are matched. The two added indirect descriptions are the optional grant read and its turn index. The field set and method resolution are unchanged.

The [literal ledger](literal-sites-Codex.tsv) maps each original constant token to its replacement. There are three definitions and 47 reads per program. The [generator](trials-Codex.py) checks inverse syntax trees for the constant and local extractions. The verifier then compares the full source outside `Interview.note_reply` for every behavioral variant. [The design notes](design-Codex.md) describe all new values, missing defaults, direct consumers, causal tests and rollback.

| Artifact | Scope |
|---|---|
| [Graph](final/graph-Codex.json.xz), [callers](final/functions-Codex.tsv), [field sites](final/state-Codex.tsv) | 2,144 compiled scopes, 619 fields, 267 fields with multiple writers, 192 used across areas and 323 Loom fields. Includes alias, optional, indexed and component access information. |
| [Variables](final/variables-Codex.tsv.xz), [flow](final/flow-Codex.json.xz), [conditional loads](final/conditional-Codex.tsv) | 19,356 compiled pairs, 45,932 loads, 48,392 arcs, 1,731 joins with multiple possible origins and 50 guarded-name rows. Static possibilities alone cannot establish executed values. |
| [Loom profile](final/trace-Codex.json.xz), [other objects](final/components-Codex.json), [differences](profile-diff-Codex.json) | 1,222 retained visits, 312 of 323 Loom fields observed including missing-key probes, 40 transition examples and 210 component fields at 395 sites. Each visit matches its archived observation. The [summary](final/trace-Codex.json) identifies 11 fields unobserved by this sample. `initial_read` has additional opening coverage. |
| [Mixed baseline](base-visits-Codex.json.xz), [selected differences](bounded-visits-Codex.json.xz), [separate shop checks](final/separate-Codex.json) | 2,440 visits with action arguments, state, costs, contacts, buyer wording and outcomes. Compare reverse interleaving and a fresh program per shop panel with the forward mixed run. Revision deltas reference [frozen observations](../v116-build/combined-Codex.json.xz). |
| [Traces](final/trace-pairs-Codex.json.xz), [fresh traces](final/probe-trace-Codex.json.xz), [interventions](edges-Codex.json.xz) | 610 and 112 history pairs plus eight single-field interventions against 512 controls. Samples include the single full direct and linked sparse finish routes. Local snapshots and actual method inputs complement the static inventory. |
| [Write timing](final/timing-Codex.json.xz), [language](final/boundary-Codex.json.xz), [new scripts](final/holdout-Codex.json.xz), [additional timing](final/later-Codex.json.xz), [one-factor checks](final/isolate-Codex.json.xz) | Separate cohorts and controls. The 112 later histories cover 14 scripts with fixed targets, four linked profiles and two placements. A preceding accepted line is retained in the expected cart on a stop. |
| [Omissions](final/requests-Codex.json), [temporary parsing views](extraction-Codex.json), [ownership](final/ownership-Codex.json), [duties](duties-Codex.json.xz) | 48 briefs, 144 seller decisions, 36 ambiguity controls, eight cache comparisons and four runs of 152 obligations. These are controlled interventions. |
| [Opening](final/baskets-Codex.json.xz), [cart responses](final/partial-Codex.json), [prices](final/pricing-Codex.json), [order](final/order-Codex.json) | 190 opening cases, 66 altered responses, 22 price probes and eight passes on 252 product histories. Frozen, compact and selected programs preserve the original observations. |
| [Historical record](final/history-Codex.json), [screen](final/screen-selected-Codex.json), [chronology](final/full-selected-Codex.json), [dialogue](final/dialogue-Codex.json) | 39,554 store histories, 10,704 chronological cases and 568 protections, plus 8,597 conversations in three orders. Residuals include 24 unfinished chronological cases and 384 missed purchases on the dialogue panel. The separate physical classification reuses 34,640 older records. |
| [Revisions](final/combined-Codex.json), [approval](final/approval-Codex.json), [constraints](final/constraints-Codex.json), [products](final/products-Codex.json) | The historical runner also keeps v110. Use paired v116 observations for comparisons. The older reference gain cannot measure a gain over v116. |

The only sampled read-count changes relative to the frozen profile are 2,751 prior-grant reads at trial line 8027 and an equal increase of 48 for three `owner_of` reads. [The fixed-seed control](../v116-build/owners-Codex.json) explains how unordered label iteration short-circuits those three reads. The transitions and component accesses match after line remapping. The separate changing-category tests still show stale assignments. A dynamic key or unvisited path cannot be declared safe or unused from these traces.

**Which trial is which.** In `final/`, `selected` is the bounded proposal. In [the preliminary inventory](decision/bindings-Codex.json), [initial timing](timing-Codex.json), [initial boundary](boundary-Codex.json) and [initial trace](trace-pairs-Codex.json), `selected` is the rejected `joined` proposal. The preliminary records preserve its adverse behavior. The root-level ownership and request records also match the final and frozen results. Root-level per-arm results retain their explicit arm names. The manifest [decision-Codex.json](decision-Codex.json) pins the final choice and every non-document evidence file.

## Regenerating the study

Use a disposable checkout. Regeneration writes lab evidence. The offline compatibility run needs the private historical observations already present on the host. A changed team or peer repository may change the peer counts. None of these commands installs v117.

```bash
set -eu
f=forks/fork_2
a=$f/analysis
v=$a/v117-plan
k=$a/v112-plan
root=$(mktemp -d)
q=$root/lab
first=$root/first
mkdir -p "$v/decision" "$v/final"
python3 -IB -Werror "$v/trials-Codex.py" "$q" bounded
python3 -IB -Werror "$v/trials-Codex.py" "$first" joined
python3 -IB "$v/panels-Codex.py" "$q" "$v" base
for arm in factor compact revoke any verbs suffix neutral wide words both guard spacing coupled joined recent bounded
do
    python3 -IB "$v/panels-Codex.py" "$q" "$v" "$arm"
    python3 -IB "$v/revisions-Codex.py" "$q" "$v" "$arm"
done
for arm in base bounded
do
    python3 -IB "$v/panels-Codex.py" "$q" "$v" "$arm" --reverse
done > "$q/reverse.log"
python3 -IB "$v/separate-Codex.py" "$q" "$v/final"
for part in decision final
do
    src=$q
    if test "$part" = decision
    then
        src=$first
        python3 -IB "$v/timing-Codex.py" "$src" "$v" selected coupled revoke any
        python3 -IB "$v/boundary-Codex.py" "$src" "$v" selected coupled wide
        target=$v
    else
        python3 -IB "$v/timing-Codex.py" "$src" "$v/final" selected recent
        python3 -IB "$v/boundary-Codex.py" "$src" "$v/final" selected
        target=$v/final
    fi
    python3 -IB "$v/bindings-Codex.py" "$src" "$v/$part"
    python3 -IB "$v/inventory-Codex.py" "$src"
    python3 -IB "$v/inventory-Codex.py" "$src" --check
    python3 -IB "$v/controls-Codex.py" "$src" "$v/$part"
    for name in trace ownership requests
    do
        python3 -IB "$v/$name-Codex.py" "$src" "$target"
    done
done
python3 -IB "$v/literals-Codex.py" --write
python3 -IB "$v/profile-diff-Codex.py" --write
python3 -IB "$v/causes-Codex.py" "$v"
python3 -IB "$v/duties-Codex.py" "$v"
for name in edges extraction
do
    python3 -IB "$v/$name-Codex.py" "$q" "$v"
done
for name in holdout isolate
do
    python3 -IB "$v/$name-Codex.py" "$q" "$v/final"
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

The first inventory predates the two adjacency programs, so regeneration also lists those arms in the preliminary comparison. Its selected source stays the same. The verifier checks the final source and every prior binding against their actual pinned files. The archived results can be checked without repeating the expensive generation phase.
