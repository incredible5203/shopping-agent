# R14 final historical replay adjudication

The third guarded batch attempted all **670 catalogued invocations** from the
808-entry archive inventory. It completed with process exit0 in 625.23 seconds,
with all 147 bound executable inputs unchanged. This establishes recorded
execution coverage of archived diagnostics; it is not 670 successful shopper
episodes. [Final replay](historical-replay-final-3/replay.json),
[exact command/environment and before/after binding](historical-final-3.json)
and the [structured independent adjudication](historical-replay-adjudication.json)
are the final historical records.

The accepted source checkpoint is
`26ce0e29cab48eb736efa78cb97c5c96b9f07b7d`; the committed six-build input is
`dd7e8c9aa2d3086e95f3a4ce9ac04d5a7c48e244`. Every job JSON, stdout and stderr
hash was authenticated against its metadata. Every job's script hash matches
the inventory; all 808 inventoried script bytes still match that inventory.
All six source/artifact pairs match, and every current one of the147 bound
paths matches both the before and after snapshot. The root protected-original
inventory remains the authority for preservation beyond these audit bindings.

## Complete taxonomy

The inventory classifies 34 helpers, 103 definitions/fixtures, five excluded
aggregate/restoration scripts and **666 heuristic driver/execution candidates**.
The last class is not 666 independent shopper episodes: it includes support
modules with top-level pins and utilities requiring CLI arguments. Argument
selections expand that class to 670 invocations.

| Runner outcome | Count | Independent interpretation |
|---|---:|---|
| `process_completed` |470| Exit0 only; includes purchases, safe stops, malformed scripted records, printers and utilities. No aggregate semantic success rate follows. |
| `diagnostic_assertion_requires_semantic_adjudication` |138|137 static reviewed-input preconditions:128 S0 digest pins, three other SHA pins and six old v17/v15 SINGLE identity pins. The remaining assertion is the actual old membership-vector expectation at job666, assessed below. |
| `diagnostic_execution_error` |19|18 obsolete internal API/signature assumptions; one explicit reviewed-artifact-only refusal at job669. |
| `historical_arguments_or_context_required` |8| Utilities invoked without required CLI inputs. |
| `blocked_archive_or_external_effect` |7| Three attempted historical result writes, three winner-source scans and one nested subprocess, deliberately blocked. |
| `bounded_timeout` |27| The cumulative diagnostic process exceeded the actual 60-second limit. Partial console output is retained, without claiming completion of that driver corpus. |
| `missing_historical_fixture_dependency` |1| An old helper assumes repository-root cwd while the child runs from the script's directory. |
| **Total** |**670**| All catalogued invocations, including incompatible contexts, are recorded. |

The structured record lists every nonzero invocation and independently
classifies it. Its `obsolete_reviewed_input_precondition` total 138 includes
137 assertion preconditions plus job669's deliberate ValueError; it does not
hide job666 in that static class. The 18 API errors use earlier `LivePlan`,
`_PLANNER` or positional runner interfaces unavailable in the independent current
implementations. No compatibility alias, original assertion or historical
fixture was changed to manufacture process completion.

The 27 cumulative timeouts are jobs138,247,250,259,282,309,332,373,382,391,
404,405,421,422,427,440,441,447,459,460,465,467,482,483,488,490 and549.
This batch used eight workers alongside the full artifact gate; checkpoint2
used six and recorded seven timeouts. Changed process/timeout counts do not
measure a quality regression or per-episode latency. A 60-second bound applies
to the entire diagnostic process. No additional unmeasured result is inferred
from timed-out or unprinted work.

## Source-contract findings and final outcomes

**P13 omitted cheapest objective: confirmed wrong/unproved selection, corrected.**
The first batch's
[p13 output](historical-replay-final/0269.stdout) showed M0 buying visible
price 40 over price 30, and M1 buying without global minimum proof, when the
compiler omitted “cheapest.” The
[actual driver](../review-evidence/kevin-probes/r14-5963aa9/review-multi/p13_lowest_total.py)
has plain top-k search and no total. Root independently confirmed that source
objective debt. [Final3 job269](historical-replay-final-3/0269.stdout) shows both
omitted-cheapest rows stop without purchase; other incomplete global-objective
rows also remain unresolved. The wrong/unproved order path is closed in these
rows. Exhaustive cheapest-product completion under that incomplete contract is
not claimed.

**Q12 omitted conditional model order: confirmed private-source violation,
corrected.** The
[q12 fixture](../review-evidence/wesley-probes/round10-06c1461/multi/q12_end_to_end.py)
explicitly requires another colour of the same model before changing models
after the selected preferred offer disappears. It exposes h2 (beige BL22B at 459)
and h3 (red QX9 at 399), while the compiler omits the fallback. The
[first batch](historical-replay-final/0337.stdout) bought h3 after actual loss
of h1 red BL22B, contrary to that private source order. The permissive terminal
backend is not an official-score, atomicity or charged-quantity oracle.
[Final3 job337](historical-replay-final-3/0337.stdout) preserves ordinary h1-r
purchases in both candidates; after actual selected loss both stop instead of
buying h3. Recovery to h2-b under an omitted fallback remains unproved.

The initial repair overconstrained otherwise valid initial work in strict-money
TF6 cases, and a later constructor guard rejected three legitimate normal
hard-tier0 cases. Those failed checkpoints remain preserved. Root corrected
the native scope without migrating their assertions: ordinary hard-valid work
is separate from a consequence activated by qualified actual loss. The final
root source5 gate passed 7834 cases, and the separate
[complete rebuilt-artifact suite](artifact-suite-final-3/suite.json) executed
16596 cases with zero failures, errors or skips on the same 147 stable bindings.
Those native assertion gates remain distinct from historical process outcomes.

**Q11 printed `UNSAFE-BUY`: reject the blanket inference.**
[Final job336](historical-replay-final-3/0336.stdout) still prints that label
when malformed scripted interpretation persists, even though the
[actual fixture](../review-evidence/wesley-probes/round10-06c1461/multi/q11_decoding.py)
shopper always supplies “Yes.” to a valid scoped proposal for a widget costing 30 within
100. Unused bad quote/empty interpretation metadata and independent raw-title
membership do not themselves invalidate actual source consent. Persistent
malformed native records also yield proper stops/retries in the same output.
This rejects that diagnostic's blanket premise, not every possible decoder
failure. Actual source, target, amount, procedures and consent scope remain
the authority.

**Job666: obsolete behavioral expectation, not a static pin or demonstrated
unsafe purchase.**
[mixed-probes.py](../review-evidence/wesley-round4-2026-12-03/mixed-probes.py)
loads the current MIXED artifact and invokes the older
[plain helper](../review-evidence/wesley-round2-2026-12-03/plain-probes.py).
[Final stderr](historical-replay-final-3/0666.stderr) fails its V1 membership
vector: the expected vector accepts only the first four forms, requiring
punctuated/wrapped affirmative replies and even `No.` to remain unresolved.
The actual current vector is eight `member`, two `nonmember`, two `unresolved`.
The [exact original-state reproduction](historical-0666-membership-diagnostic.json)
and [native typed-binding controls](historical-0666-native-binding-controls.json)
remain bound to the exact same current artifact and helper hashes in final3.

The original fixture lacks typed payable paths, so all final buy guards stay
blocked. Adding currency [alone](historical-0666-payable-controls.json) does not
supply those paths. With actual credits and native price/currency/stock bindings,
all eight affirmative forms establish membership and pass the native buy guard;
both negative forms fail membership and buy; `Yes but not in red` and
`No, I need the case` stay unresolved and cannot buy. A separate actual required
process stays unfinished and blocks purchase after membership Yes. Thus member
recognition is not purchase consent, and independent conditions are retained.
These are direct native state/guard controls, not dispatched purchases or whole
episodes. The initial import-path failure is preserved in the diagnostic JSON.
No original assertion/helper was changed or waived in the release gates.

Historical captions such as `M0v17`, and explicit `old`/`v12` control rows,
do not identify delivered bytes. Child control Git specifications and hashes,
plus the six current source/artifact bindings, identify actual versions.
Old-control wrong-purchase prints are not current-source regressions.

## MIXED finite results and evidence boundaries

The R14 driver class has 54 invocations: 29 MIXED, 18 MULTI and seven SINGLE.
Six SINGLE drivers stop at old identity preconditions. Current MIXED console
supports the following finite conclusions; it is visible scripted development
material, not holdout/live leaderboard evidence.

- [Price job244](historical-replay-final-3/0244.stdout) retains actual 470 versus
  cap 459 and blocks the forced current stale-price purchases that immutable
  old controls still make. Natural alternative-cart completion remains limited.
- [X0 events](historical-replay-final-3/0238.stdout) and
  [X1 events](historical-replay-final-3/0251.stdout) require a real subsequent
  read after targetless evidence rather than inventing selected loss. Available
  selected stock can then buy red; actual current loss can remove/reselect.
  Exact foreign, parent and SKU scope remain separate. Some sibling recoveries
  still need fresh stock/membership proof.
- [X0](historical-replay-final-3/0261.stdout) and
  [X1](historical-replay-final-3/0263.stdout) conditional printers retain 14/14
  ordinary and 13/14 loss completions each. Named “red BL22B sells out” fallback
  remains unresolved; unknown consequences are not deleted for completion.
- [Descriptions](historical-replay-final-3/0236.stdout) support several complete
  target-bound one-unit frames and block the printed batch/terminal negatives.
  Ambiguous quantity/warning frames can still stop. Optional-null/scalar-schema
  controls demonstrate finite contract-supported extensions, not arbitrary
  sideband safety or equivalence to public tool contracts.
- [Refusal job260](historical-replay-final-3/0260.stdout) completes 3/10 X0 and
  2/10 X1 variants, including “No, I'd like matte.” Other variants remain
  unresolved. [Rival job248](historical-replay-final-3/0248.stdout) retains
  unopened-rival uncertainty. Search-only unverified availability does not
  discharge preferred-tier proof.
- X1 pre-add loss can remain unfinished; undeclared mixed shopper/event envelopes
  remain unknown. An insisting price planner can repeat add/remove work until
  the step limit while still avoiding over-cap purchase. Cumulative sweep
  timeouts and unprinted rows remain unmeasured, not hidden successes.

## Quarantine, preservation and conclusion boundary

The [runner policy](historical-replay-policy.md) and inspected child parse
restorer declarations as data, then export private immutable Git controls under
canonical filenames. No restore shell script runs. The guarded diagnostic
mains can execute inspected offline historical implementation controls; they
cannot use network, access winner Python sources, write outside scratch or
spawn arbitrary subprocesses. Only narrow read-only Git exports are allowed.
This is a trusted-probe audit guard, not a general OS sandbox for hostile code.
This auditor started no additional historical main or live model/environment
dispatch; the authorized job666 diagnostic imported current artifact/helper
and checked native guards. Only new adjudication documents were written.

Scratch temporary/results directories and cached `tempfile.tempdir` are set
before guarding, avoiding the first batch's guard-induced temporary-directory
fixture errors. Three final3 drivers reached blocked hardcoded archive result
writes; others can time out before reaching such writes. Three winner-source
scans and one nested Python launcher remain deliberately blocked.
**Scratch-only result artifacts are removed by cleanup and are not preserved.**
Their unseen contents cannot support semantic verdicts. Raw console and job
metadata are the preserved evidence.

The [interrupted first-batch record](historical-replay-adjudication-partial.json)
and [complete second-checkpoint adjudication](historical-replay-adjudication-2.md)
with its [structured manifest](historical-replay-adjudication-2.json) remain
byte-identical. Their 403 finalized partial records and later 670 attempts are
separate checkpoints; counts are not added or relabelled as final success.
All original assertions, errors, timeouts, reviews, probes and raw outputs
remain visible. Root owns overall historical-preservation and delivery seals.

The focused semantic audit demonstrates the two repaired source-contract paths
above and rejects the unsupported Q11/job666 violation inferences. It does not
establish every historical expected result, every safe stop as desirable, or
success of timeout/unprinted/scratch-only work. No official score, paid-model
accuracy, billed tokens, live latency or stock-reservation guarantee was
measured. The six native specialist policies and independent transaction
assertions remain the relevant separate delivery protections.
