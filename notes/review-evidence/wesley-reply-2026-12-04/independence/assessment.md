# Independence evidence reassessment

Assessed 2026-12-04 at private HEAD `07dad854c6440eea42ee9286949b5d28b7eb3999`.
This supplements the round-four decision record after Wesley committed the
previously unavailable scripts. It changes no miner, original review, archive,
frozen baseline or submission state.

## Method and execution boundary

Both published scripts were read before execution. `structure.py` parses source
text, transforms ASTs and compares strings; `winners_scan.py` globs source paths
and parses text with `ast`. Neither imports or executes any inspected miner or
archived source. Their own imports are standard-library analysis code. This
audit used only those analysis operations, hashes and local `git show`.

The three current generated agents were checked byte-for-byte against reviewed
commit `1211214`; the current single/multi implementation inputs also match their
generated agents. Historical `9fff25e:miners/01_single_precision/agent.py` was
extracted into a temporary directory for parsing, then removed. No historical
or frozen agent was executed.

The original four-input `structure.py` invocation was interrupted with exit
code 130 while its optional, expensive normalized-function near-match search
was still running. **The complete original invocation did not finish.** Its
near-match list is not independently reproduced or accepted here. The completed
core checks use the exact published `Normalize`, `tokens`, `shingles` and
`functions` APIs without that optional search. The prompt-text checks and the
unmodified winner sweep completed separately. The runner defaults to these
core checks and gives the external winner sweep a 300-second timeout.

## Numerical findings

The metric uses sets of 12 consecutive AST **type-name** tokens in breadth-first
`ast.walk` order. Containment is asymmetric: shared shingles divided by the
first source's shingle count. It is not a percentage of copied source lines or
proof of semantic equivalence.

| Pair, first → second | First contained in second | Second contained in first | Jaccard |
| --- | ---: | ---: | ---: |
| Current single → current multi | 3.1% | 3.0% | 1.6% |
| Current single → current mixed | 3.3% | 1.6% | 1.1% |
| Current multi → current mixed | 3.7% | 1.8% | 1.2% |
| Historical single → current mixed | 100% | 100% | 100% |

Wesley's approximate 3% single/multi claim and 3–4% new-to-mixed claim are
confirmed under this explicit metric. The reverse mixed-to-new values are
smaller and should not be described as 3–4% in both directions. The historical
calibration is also confirmed; it does not mean the two files are byte-identical.

The exact normalized-function check, excluding functions with fewer than 25
AST nodes, reproduces the reported counts:

- Single/multi: zero exact matches.
- Single/mixed: one generic number parser, `number` / `_decimal`.
- Multi/mixed: one generic counter, `count` / `tokens`.

For string literals of at least 200 characters, concatenated with newlines in
AST walk order and compared with `SequenceMatcher(autojunk=False)`:

| Pair | Longest exact character run | Sequence ratio |
| --- | ---: | ---: |
| Single/multi | 65 | 0.242948 |
| Single/mixed | 64 | 0.089567 |
| Multi/mixed | 40 | 0.091008 |

The 65-character and approximate 0.24/0.09 claims are confirmed for this text
extraction. Calling it strictly a prompt-only measurement is imprecise: the
extractor includes every qualifying long string literal, without identifying
its runtime purpose.

The unmodified winner sweep completed: **333 source paths, zero syntax skips**.
The maximum new-source containment was **4.6% for single** and **5.2% for multi**,
confirming the reported approximate 5% result. The first matching directory
prefixes are respectively `06ae4e4e-d41e` and `06b08753-4cbd`. This is one-way
containment in individual files from the local corpus, not a server clearance,
a whole-corpus originality proof or a score measured by ORO's detector.

## Decisions and limits

The previously unavailable numerical diagnostics are now reproducible for the
identified inputs. The earlier assessment's lack-of-script qualification was
correct at that time; it should be supplemented by these completed checks.

The scripts' opening suggestion that reordering cannot hide copied logic is
stronger than the implementation establishes. Consecutive breadth-first AST
tokens depend on order. Names and literal contents are discarded, and the
metric does not compare meaning. These limitations require qualification;
they do not authorize tuning miners against a guessed detector.

The observed distinct FSM, constraint-table optimizer and legacy mixed
architectures support the independent implementation record. Small generic
helper matches do not establish substantial private-engine copying. Neither
the percentages nor the absence of exact function matches settles all forms
of copied logic or prompts. No server acceptance threshold, remote hotkey
history, model quality, practice score or live performance was measured.

Wesley's reply correctly retracts M2 as a defect and accepts required
OpenRouter-only rejection. The mixed X1 erratum is also integrated correctly:
the feasible-purchase positive has no optimum/no-fit objective and does not
disprove universal optimum/decline blockage. Keep the unchanged mixed control,
the recorded uncertainty and the separate future repair identity. Nothing in
this numerical reassessment requires a miner edit or weakens a hard condition.

## Reproduction

From `private/oro`:

```bash
python3 notes/review-evidence/wesley-reply-2026-12-04/independence/runner.py
```

This recomputes the completed core checks and reruns the AST-only winner sweep.
To validate and reuse this audit's completed winner output against exactly the
same script, artifact hashes and complete corpus manifest:

```bash
python3 notes/review-evidence/wesley-reply-2026-12-04/independence/runner.py --reuse-completed-winner
```

`results.json`, `structure.stdout`, `winners_scan.stdout` and
`winner-receipt.json` retain the values and exact input identities. No result
claims completion of the interrupted optional near-match search.
