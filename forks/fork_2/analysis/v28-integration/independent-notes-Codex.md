# Independent checks for both size reductions

The [checker](independent-Codex.py) consumes the source files directly. It does not import the generators, apply their patches, or read their reports. The only runtime dependency outside Python is the existing offline store fixture in `analysis/v25-build/duties.py` and its local dependencies. The fixture supplies the brief and blocks paid inference.

## Structural checks

The [first comparison](independent-reductions-Codex.json) checks four inputs. The [full comparison](independent-Codex.json) takes the same four inputs and the integrated file. Both pin the original build, expanded trial and separately reviewed compact trial by SHA-256. The checker also verifies that all input hashes remain unchanged during the run.

| Comparison | Independent condition |
| --- | --- |
| Original to reduced baseline | Same normalized tree and executable code for all 2,085 code objects |
| Original to expanded trial | Exactly ten changed function bodies distributed across six source regions |
| Expanded to compact trial | Only `Request.read_budget`, `Request.request_scope` and `Interview.note_reply` change |
| Compact trial to integrated file | Same normalized tree and executable code for all 2,089 code objects |
| All five inputs | Same ordered declarations and signatures for 1,243 module functions and direct methods |

Normalization permits one private function rename and 54 direct loads. It also checks 31 local references in `Loom.carry_out` and five in `SearchQuery.value_search`. The former is a closure variable captured by two generator expressions. Both captures are covered. External wire keys and strings stay literal. The executable comparison retains raw instruction bytes, exception tables, typed constants, stack size, flags, argument counts, name tables and closure layout. It omits file paths and source positions. The private helper's name and traceback positions can therefore differ.

The first reflow candidate failed the executable comparison in 20 code objects across 17 methods. Some conditional jumps compiled to a different branch layout and one no-op disappeared. The accepted version keeps the affected formatting at a cost of 512 source bytes. The checker retains the strict bytecode requirement.

The six regions are `_Limits` and the five payment methods. The checker slices the files using syntax boundaries, then compares all intervening bytes and the six regions independently. The single overlap is the direct helper call in `Interview.note_reply`. Restoring its eight bytes in memory makes the six reduced baseline regions match the original exactly. The integrated file has every intervening byte from the reduced baseline and all six regions from the compact trial after the same one-call adjustment.

## Local store checks

The suite crosses 28 requests and dialogue sequences with single and two-product baskets and direct and automatic checkout. Each file runs 112 cases. Forty should buy and 72 should decline. The fixture checks the receipt, cart, edit counts, message history, tool actions, budget, authority state, conditional amount, model attempts, step limits and crashes. The two reductions must each preserve complete recorded rows within their own comparison group.

The original and reduced baseline both made 48 unauthorized purchases on this targeted set. The expanded trial, compact trial and integrated file each made zero and retained all 40 authorized purchases. Two isolated fault controls removed the numeric condition or the approval hold immediately before a direct checkout. Each made a previously blocked purchase, confirming that the test can observe the lost guard.

These are deterministic examples selected for the changed branches. They do not measure production failure rates or establish safety on arbitrary wording. The [broader checkout checks](compact-authority-notes-Codex.md) still report unresolved cases, including price revisions.

## Reproduction

Run from `private/oro` with CPython 3.12.15 for the recorded bytecode fingerprints. The generation step only supplies inputs. To use independently obtained sources, point `S` to a directory with the same five filenames and skip generation.

```bash
set -eu
I=forks/fork_2/analysis/v28-integration
T=$(mktemp -d)
S="$T/sources"
python3 -IB "$I/source-Codex.py" "$S" > "$T/inputs.json"
python3 -IB "$I/independent-Codex.py" "$S"/{base,lean,odank,compact}.py > "$T/reductions.json"
cmp "$I/independent-reductions-Codex.json" "$T/reductions.json"
python3 -IB "$I/independent-Codex.py" "$S"/{base,lean,odank,compact,combined}.py > "$T/full.json"
cmp "$I/independent-Codex.json" "$T/full.json"
```
