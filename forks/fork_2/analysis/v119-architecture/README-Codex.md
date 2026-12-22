# Reproducing the whole-agent review

[Analysis](review-Codex.md) · [Revised plan](../../update-plan-agent-v119-Codex-2026-12-22.md) · [Frozen control](../../agent_v118.json) · [Hashes and decision](audit-Codex.json)

Use the private repository root, Python 3.12.15, Linux and enabled assertions. All experiments use a local merchant. Run the following to verify the two earlier records, check this study, regenerate the six disposable schedule variants in memory and read examples. The earlier verifier authenticates an earlier experiment. Its selection was superseded by this study.

```bash
f=forks/fork_2
a=$f/analysis
u=$a/v119-architecture
v=$a/v119-plan
python3 -IB "$a/v118-build/verify-Codex.py"
python3 -IB "$v/decision-Codex.py"
python3 -IB "$u/evidence-Codex.py" --source
python3 -IB "$u/evidence-Codex.py" --read test/frames
python3 -IB "$u/evidence-Codex.py" --read test/increase
python3 -IB "$u/evidence-Codex.py" --read test/challenge --rows > /tmp/train-challenge-local.json
```

Running [evidence-Codex.py](evidence-Codex.py) without arguments checks the retained archive, source pin, script hashes, paired results and human-readable tables. `--source` also reconstructs and compiles the schedule variants. The [archive](observations-Codex.zip) stores 101 JSON summaries and 50 distinct compressed observations. Repeated deltas share a content hash. `programs.json` describes the generation directory, where the old `selected` alias means `joined`. In the separate regression directory [stage-Codex.py](stage-Codex.py) binds `selected` to `local_explicit_pause`. Use the actual variant name or SHA-256 to identify a program. No new release file is inside this archive.

## What to inspect

| Question | Data and interpretation |
|---|---|
| Which results changed? | [Experiments](experiments-Codex.tsv) contains each tested arm per suite. `data` covers cancellation and duty alternatives, `effects` the edit and interruption controls, `last` early insertion and explicit permission, `test` local scheduling, `replay` retained checks. A dash indicates a metric absent from that summary. Counts of gains, losses and added error types can differ. The ceiling extensions compare with the new reference in the slot named `joined`. |
| Where did a particular visit fail? | Join [all 368 failures](failures-Codex.tsv) and [the buyer messages](../v119-plan/losses-Codex.tsv) by `case`. A dash under reference errors denotes recovery. `test/local_explicit_pause-visits` stores all changed records. Overlay `rows` on [the 3,880 frozen records](../v119-plan/base-visits-Codex.json.xz). The new baseline was byte-identical. `test/trace-pairs` includes 970 paired visits with 3,510 answers per arm. Watchers compare with the uninstrumented merchant ledger. |
| How are questions judged? | `test/episodes` and `test/challenge` contain cases, events, buyer questions, seller actions, request hashes and actual outcomes. Event columns are event name, step, used contacts, allowance, reserve, held, free, mandate, price term, requirements, basket, write and view indices, then event-specific details. A broad keyword predicate distinguishes the fixture's order questions from color questions. It is not a production consent parser. The stub changes replies with the current question and proposes edits and purchases from live state. Auxiliary model calls are controlled and never billed. The scenario key names the answer available if the approval question is asked. |
| What did the seller reveal? | [Seller controls](sellers-Codex.tsv), `test/sellers` and [read allowances](increase-Codex.tsv) distinguish visible details, hidden old quantity, before/after state and dispatch. `test/increase` reuses all 30 controls and adds 15. `direct0` is the proposed program without the diagnostic wrapper. `cart2` keeps the old property judgment. `product2` passes through unknown absolute changes. `both0/1/2` bind both inputs with the indicated maximum extra reads. These wrappers act on the declared contract outside the release. They do not predict end-to-end success. |
| Which arithmetic and identity checks failed? | [43 counterexamples](boundaries-Codex.tsv) come from `data/boundaries`. It includes all 1,288 probes and checks that v118, the earlier proposal, two early duty variants and the new reference agree. Independent rules use declared price scopes, explicit product namespaces, item text and typed dimensions. For a required proof, both unknown and false forbid acceptance. The trace retains their distinct meanings. The 1,288 reference answers are constrained controls, not agent scores. |
| How can a field be traced? | [Owner index](owners-Codex.tsv), [additional field sites](access-Codex.tsv), `test/inventory` and `test/bindings` join the [frozen scope and state tables](../v118-build/README.md). In `--rows` mode inspect `groups` by feature, `control.keys` and `trial.keys` by source position, `mapping` for old to trial lines, `changed_fields` for raw offsets and `added_origins` for uses. The frozen [graph](../v118-build/graph-Codex.json.xz) retains the full class resolution and indirect references. The 14 added field sites touch nine fields. Seven more raw field lists differ in nested lambda labels after line movement. The check removes location suffixes only when comparing owner and operation at a mapped line. Full original coordinates remain in the graph and binding records. |
| How are equivalent results verified? | `test/frames` retains intermediate changes across the broad historical suites. `test/states` separately checks quantities. `test/separate` checks each shop independently. `replay/approval` and `replay/constraints` store both full histories. Their headline statistics use an older comparator, so the verifier compares `base` and `selected` rows directly. |

### Interpreting digest changes

For the broad suite, v118 matches the retained screen and chronology controls. Comparing v118 with the new program yields the following differences. Each changed frame was compared field by field. The recorded dispatches, local request lists, outcomes and resource accounts for these histories are equal.

| Suite | Changed histories | Recorded value changes |
|---|---:|---|
| 39,554 store histories | 1,504 | 3,656 empty mandates become stop, 504 become hold, 600 pauses become true |
| 8,597 conversations in a reversed interleaving | 384 | 576 empty mandates become stop |
| 10,704 chronological cases | 480 | 864 empty mandates become stop |
| 568 protection cases | 96 | 264 empty mandates become stop |
| 3,080 revisions | 48 | 148 empty mandates become stop |
| 4,576 quantity histories | 1,568 | 2,424 empty mandates become stop, 336 become hold |

The [revision recheck](frames-Codex.py) caught an input-order issue. The serialized fixture sorts keys. Restoring those keys in sorted order changed a blocked attempt in 12 linked cases per program. All 24 affected pairs remained undispatched. Generating the original order reproduces every pinned digest. Both attempts are retained under `reordered`. These data do not establish that arbitrary argument permutations are safe.

### Full regeneration

Use a disposable checkout for regeneration. `--collect` writes the local research archive and tables. The command sequence below never installs the trial. Keep the generation steps in order because they extend the same metadata file. Historical replays may take several minutes.

```bash
set -eu
f=forks/fork_2
a=$f/analysis
u=$a/v119-architecture
v=$a/v119-plan
k=$a/v112-plan
root=$(mktemp -d)
q=$root/lab
python3 -IB "$u/branches-Codex.py" "$q" "$root/data"
python3 -IB "$u/scope-Codex.py" "$q" "$root/data"
for group in effects last test
do
    mkdir -p "$root/$group"
    cp "$root"/data/base-visits-Codex.json* "$root/$group/"
done
python3 -IB "$u/effects-Codex.py" "$q" "$root/effects"
python3 -IB "$u/decision-trial-Codex.py" "$q" "$root/last"
python3 -IB "$u/schedule-Codex.py" "$q" "$root/test"
for panel in episodes challenge
do
    python3 -IB "$u/episodes-Codex.py" "$q" "$root/data" "$panel"
    python3 -IB "$u/episodes-Codex.py" "$q" "$root/last" final "$panel"
    python3 -IB "$u/episodes-Codex.py" "$q" "$root/test" schedule "$panel"
done
for panel in --controls --fresh
do
    python3 -IB "$v/conditions-Codex.py" "$q" "$root/last" joined explicit_duty explicit_duty_check explicit_duty_pause joined_explicit_duty "$panel"
    python3 -IB "$v/conditions-Codex.py" "$q" "$root/test" joined slim local local_explicit pause_slim local_explicit_pause local_explicit_pause_guard "$panel"
done
python3 -IB "$u/boundaries-Codex.py" "$q" "$root/data"
python3 -IB "$u/sellers-Codex.py" "$q" "$root/test"
r=$root/replay
python3 -IB "$u/stage-Codex.py" "$q" "$r"
python3 -IB "$v/bindings-Codex.py" "$r" "$root/test"
for mode in approval constraints products full screen
do
    python3 -IB "$k/replay-Codex.py" "$r" "$mode" - selected
done
for name in repeat inventory dialogue retries ceiling increase frames
do
    python3 -IB "$u/$name-Codex.py" "$r" "$root/test"
done
python3 -IB "$u/evidence-Codex.py" --collect "$root"
python3 -IB "$u/evidence-Codex.py" --source
```

The schedules assume the original generator order, no network and the existing historical inputs. Do not copy fixture constants, solution labels or private seller state into the agent. If model inputs diverge in a real evaluation, end transcript reuse at that point. Generated evidence must be compared with the committed counts and histories before changing the decision.
