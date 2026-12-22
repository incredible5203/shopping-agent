# Reproducing the train v117 review and v118 decision

[Review](review-Codex.md) · [Design](design-Codex.md) · [Plan](../../update-plan-agent-v118-Codex-2026-12-22.md) · [Coverage](coverage-Codex.tsv) · [Source and evidence hashes](decision-Codex.json)

Use Python 3.12.15 with assertions enabled in the private repository. The checks read the numbered archive and recorded trial evidence. No account, payment or network connection is involved.

```bash
f=forks/fork_2
a=$f/analysis
v=$a/v118-plan
python3 -IB "$a/v117-build/verify-Codex.py"
python3 -IB "$v/decision-Codex.py"
```

## From names to actions

The control is frozen in `38efd5afb73468a6893d1497b44d9e7042a6e7bf`. Use the [frozen inventory](../v117-build/README.md) and [candidate inventory](final/graph-Codex.json.xz) together. The indexes cover every module, base, class and compiled scope. [Functions](final/functions-Codex.tsv) joins definitions and references, including nested scopes, parameters, writes, reads, deletes and non-instance attributes. [Fields](final/state-Codex.tsv) gives source sites, method owners, other readers and writers, feature groups and observed counts. [Bindings](final/variables-Codex.tsv.xz) maps qualified names, locals, captures and instruction locations. [Flow](final/flow-Codex.json.xz) keeps competing origins and joins and [checked loads](final/conditional-Codex.tsv) identify possible unbound paths. These are potential edges. A path taken on a real visit is checked separately.

The [dependency slices](dependencies-Codex.json.xz) join originating methods and their nested scopes to each direct state dependency, all its other writers and readers, and caller and callee references. They compare the same edges on both programs. The six overlapping groups cover interpretation, permission, prices, ownership, seller evidence and external effects. For example, the reply writer can change the next payment through `delivery_turn` or stop a write through `cart_pause`. The graph also includes possible accesses through other methods even when a test never invokes them.

[All trial deltas](final/bindings-Codex.json.xz) include exact changed instruction lists, added names, removed names, indirect expressions and source hunks for every hypothesis. [Summary](final/bindings-Codex.json) identifies the affected scopes. Of 19,356 original pairs, 19,076 preserve mapped uses and 280 change positions or uses within 98 scopes. All old definitions are accounted for. The 130 additional pairs introduce 223 instructions across 111 scopes, yielding 19,486 pairs in 2,144 compiled scopes. There are 38 classes, 1,290 functions, 619 fields, 267 fields with multiple writers and 192 shared across features. The ordered method resolution and field set match. Counts are by qualified scope. One name used in ten scopes counts ten times.

[Literal reconciliation](literal-sites-Codex.tsv) maps 213 former token sites to six module definitions and 215 load instructions per program. The two content accesses in the loop at frozen line 1657 are emitted at both the entry and the back edge. The definition of `PICKS` loads `CHEAP` once by module name. The other 214 reads use global lookup. The [verifier](literals-Codex.py) expands the 98 changed mapping or default expressions back to identical expressions with their original multiplicity. There is no new external key. The only other new references in the selection are the existing helpers `_u` in `read_items` and `_n` in `request_scope`.

The [instrumented runs](final/trace-Codex.json.xz) check 1,222 current visits and compare the uninstrumented expected actions. The [profile difference](profile-diff-Codex.json) remaps the six inserted lines. The new one-item guard adds 9,214 reads of `items` in `request_scope`. The remaining shift is the common change of minus 249 reads at three `CatalogRows.owner_of` sites, consistent with the [independent seed isolation](../v117-build/owners-Codex.json). Observed transitions and the 1,306,454 component events agree. Of 323 Loom fields, 312 have observed access. The unobserved set is `basket_choice`, `bindings`, `cancel_pair`, `card_ok`, `failed_scope`, `initial_read`, `list_free`, `loop_sent`, `overruled_lines`, `renew_at` and `status_start`. They remain in the static review. Computed keys, runtime role aliases and other shop response shapes require actual examples before claiming coverage.

## Running the local studies again

Use a disposable checkout for regeneration. Evidence files are rewritten by these commands. The source generator checks the numbered Python file against the freeze commit. It writes all experimental programs in a scratch directory. The working and numbered agents stay unchanged.

```bash
set -eu
f=forks/fork_2
a=$f/analysis
v=$a/v118-plan
k=$a/v112-plan
dst=$v/final
root=$(mktemp -d)
q=$root/next
mkdir -p "$dst"
python3 -IB "$v/trials-Codex.py" "$q" narrow
echo '"narrow"' > "$q/choice.json"
python3 -IB "$v/sweep-Codex.py" "$q"
for arm in base narrow
do
    python3 -IB "$v/panels-Codex.py" "$q" "$v" "$arm" --reverse
done > "$q/reverse.log"
python3 -IB "$v/separate-Codex.py" "$q" "$dst"
python3 -IB "$v/timing-Codex.py" "$q" "$dst" narrow safe joint write stop gap literal default selected
python3 -IB "$v/procedure-Codex.py" "$q" "$v" compact attr cut scope opening procedure goods joint narrow selected
python3 -IB "$v/extraction-Codex.py" "$q" "$v"
for name in causes duties
do
    python3 -IB "$v/$name-Codex.py" "$v"
done
for name in controls ownership channels confirmation late trace bindings
do
    python3 -IB "$v/$name-Codex.py" "$q" "$dst"
done
python3 -IB "$v/inventory-Codex.py" "$q"
python3 -IB "$v/inventory-Codex.py" "$q" --check
for name in dependencies literals profile-diff
do
    python3 -IB "$v/$name-Codex.py" --write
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

The historical runner uses a local recorded control directory. The small read-only check at the top uses the committed records. A later checkout may have more peers. Hash seed can vary the number of short-circuit owner reads. Keep those differences explicit. Recheck changes to all trial code, all observation archives, selected bytes and variable indexes before taking another decision.

## Independent release checks for the trial

The [retained report](final/history-Codex.json) pins the scratch build, its control histories, reversed digests and independent results. The ordinary builder accepts the 899,708-byte trial against 175 peers. The team check reports zero worst overlap across 193 comparisons. The independent panel passes 49/49 current checks. The legacy 3/4, 1/4, 5/7, 15/25 and 38/42 results remain visible, including the last suite's nonzero exit. The historical harness carries an older v110 reference for some labels. The decision compares the actual selected observations and deltas against the v117 build, including earlier edits and successful controls.

The candidate flow ledger has 46,157 load instructions, 48,619 reaching-definition links, 1,733 joins with more than one origin and 50 names subject to checked loads. The six overlapping dependency groups contain 9, 19, 8, 7, 12 and 10 roots respectively, including nested scopes. Their direct field sets contain 9, 75, 51, 15, 7 and 83 entries. Nested lambda labels are aligned by original line and order on that line before comparing both sides. The full graph remains authoritative for indirect references.
