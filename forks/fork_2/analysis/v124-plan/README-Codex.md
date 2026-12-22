# Reproduce the v123 review and v124 selection

22 December 2026 in Berlin · [Review](review-Codex.md) · [Decision](../../update-plan-agent-v124-Codex-2026-12-22.md) · [Manifest](decision-Codex.json) · [Experiments](experiments-Codex.tsv) · [Individual effects](effects-Codex.tsv)

Run from the private repository using Python 3.12 with assertions enabled. These commands do not call a live model, write a working agent or submit an artifact.

```bash
f=forks/fork_2
a=$f/analysis
n=$a/v124-plan
p=$a/v122-plan
k=$a/v123-plan
python3 -IB "$a/v123-build/verify-Codex.py" --source
python3 -IB "$n/evidence-Codex.py" --source
```

The second command verifies the immutable control at its freeze commit, regenerates each trial source under a temporary directory, compares its digest with the archived one, reads the [case archive](observations-Codex.zip), checks the outcomes and regenerates the tables in memory. It checks the stored runs. The following sections describe fresh runs.

## How to read the evidence

The archive has 113 panel cards and seven additional historical comparisons. Each panel uses `group/panel.json` and `rows/<archive>.xz`. The latter is LZMA-compressed JSON keyed by its SHA-256. A sparse arm inherits each absent key from the matching control. Every group has its own program manifest. An arm named `combined` in a different group can be a rejected earlier source.

* `out` covers the first factoring, individual interventions, interaction tests and an initial candidate. The 96-case slice is a subset of the 384-case order sweep. `chosen` is the second experiment. Its preliminary success regressed on a new transfer test. `retest` is the final selection. `separate` covers quantity direction, renewal and cache controls. Only `retest/combined` is proposed for implementation.
* [Experiments](experiments-Codex.tsv) has 373 rows. [Effects](effects-Codex.tsv) has 19,042 comparisons, including unrepaired failures, regained cases and changes in internal effort. Some panels overlap. A new error category can arise on a previously failing case. A loss specifically requires a formerly passing case. A dash denotes an unavailable metric. Direct proposer costs of zero mean the fixture has no tariff. Only the accounting fixtures estimate charges.
* The 24 paths in `retest/watch` cover 12 inputs twice. Each was compared with an uninstrumented call. Trace columns are function, event, source line, prior observed line, changes and return value. The prior line need not belong to the same stack frame. Confirm state writes against source. The raw action ledger retains tool arguments, the response actually delivered, before and after carts and refusal flags.
* The [3,406 field and function relationships](dependencies-Codex.tsv) enumerate read, optional read, write and mutation sites. The [binding comparison](bindings-Codex.tsv.xz) preserves the 20,135 initial bindings and lists added class entries. The final reference contains 20,145 bindings. In `retest/relations-combined` inspect `origin`, `added`, `source_lines`, `graph`, `fields` and `flow` for changes, aliases, upstream definitions, callers, consumers and compiler sites. The six new methods reuse current values. Code locations can move while semantics stay the same. Compiler conditional reads rose from 154 to 156. The review explains both paths and their prerequisites.
* The `dispatch` report grades `baseline` against `expected` for each loaded source. Its `trial` field is a separate calculation from the prior boundary harness. The 64 movement controls are additional. Mixed reports use the historical series as a fixed reference. Both v123 and the final candidate have the same digest, including all 252 price frames restored in v123.
* The historical replay uses the same fixed scorer roles as the v123 build. [The comparator](history-Codex.py) pins each original compressed observation to the build's digest, changes only the identified program metadata and requires all other rows and report fields to agree. Five observation files match byte for byte. The approval and constraint files differ only in the program table. The timing fixture originally referred to an earlier control. It was rebound to v123 before accepting a result. The restart panels require the challenge inputs to exist first.

## Regenerate sources and run the selected panels

```bash
root=$(mktemp -d)
u=$root/next
r=$root/finalpick
q=$root/approved
z=$root/retest
mkdir -p "$z" "$root/out" "$root/chosen" "$root/separate"
python3 -IB "$n/trials-Codex.py" "$f/agent_v123.py" "$u"
python3 -IB "$n/selection-Codex.py" "$u" "$r"
python3 -IB "$n/approved-Codex.py" "$r" "$q"
for name in entry orders more edge validation tariffs
do
    python3 -IB "$n/entry-Codex.py" "$q" "$z" "$name" combined
done
python3 -IB "$n/transfer-Codex.py" "$q" "$z" share combined
python3 -IB "$n/watch-Codex.py" "$q" "$z" combined
python3 -IB "$n/controls-Codex.py" "$q" "$z" challenge ceiling wording extra fresh negation separate holdout unseen
python3 -IB "$n/controls-Codex.py" "$q" "$z" stale resources timing expiry
for name in air conditions transition joint omission
do
    python3 -IB "$p/panels-Codex.py" "$q" "$z" "$name" share combined
done
python3 -IB "$p/cross-Codex.py" "$q" "$z" share combined
python3 -IB "$p/merchants-Codex.py" "$q" "$z" share combined
python3 -IB "$p/retry-Codex.py" "$q" "$z"
python3 -IB "$p/mixed-Codex.py" "$q" "$z" combined
python3 -IB "$k/isolated-Codex.py" "$q" "$z"
python3 -IB "$n/relations-Codex.py" "$q" "$z" combined
python3 -IB "$a/v59-build/team-Codex.py" "$q/arms/combined.py" "$root/private" > "$z/peer.log"
for name in prepare full screen dialogue revisions approval constraints products
do
    python3 -IB "$n/history-Codex.py" "$q" "$root/projected" "$name"
done
```

The trial scripts use the same neutral runner label on all entry arms. The historical replay reads existing repository fixtures. The independent peer set can change when more releases appear. At the time of selection the last pass included 200 entries and 354 public artifacts.

## Repeat the rejected interventions

```bash
z=$root/out
python3 -IB "$n/entry-Codex.py" "$u" "$z" slice share joint partial fast combined reserve retain assent scope pair prior explicit
for name in entry orders tariffs more validation
do
    arms="share joint partial fast combined"
    if [ "$name" = more ] || [ "$name" = validation ]; then arms="$arms prior explicit"; fi
    python3 -IB "$n/entry-Codex.py" "$u" "$z" "$name" $arms
done
python3 -IB "$n/entry-Codex.py" "$u" "$z" edge share fast combined
python3 -IB "$n/watch-Codex.py" "$u" "$z" combined fast
python3 -IB "$n/entry-Codex.py" "$r" "$root/chosen" edge first short target limit both combined
python3 -IB "$n/transfer-Codex.py" "$r" "$root/chosen" both combined
python3 -IB "$n/controls-Codex.py" "$u" "$z" challenge
d=$root/other
z=$root/separate
python3 -IB "$n/alternatives-Codex.py" "$u" "$d"
cp "$root/out/challenge-Codex.json.xz" "$z/challenge-Codex.json.xz"
python3 -IB "$p/merchants-Codex.py" "$d" "$z" blind empty
python3 -IB "$p/cross-Codex.py" "$d" "$z" blind empty
python3 -IB "$p/panels-Codex.py" "$d" "$z" joint renew proved empty
python3 -IB "$p/panels-Codex.py" "$d" "$z" conditions renew proved empty
python3 -IB "$p/mixed-Codex.py" "$d" "$z" flush proved
```

For the additional controls in `out` and `chosen`, repeat the selected panel commands with their respective program and output directories. Include `share` after `combined` in the first mixed and relations runs. The intermediate target-only probe at exactly 900,000 bytes was a diagnostic and fails the strict size rule. Use the actual named arm for each comparison. Regenerating the archive is a maintainers' capture operation that needs the original v123 comparison files as well as all trial folders. Read-only verification needs only the repository.
