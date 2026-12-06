# R14 MIXED implementation and verification

Status: both owned sources are frozen after the stable 869-case source gate.
Root owns committed-input builds, generated submissions and the complete
rebuilt-artifact suite; this family record does not claim those gates passed.
No live model, paid inference, practice, submission or archived winner was run.

## Source and acceptance binding

The immutable implementation baseline is
`a6615faeb0064ff777da0ff440d153a0c362e417`. The prospective acceptance was
written and run before source edits, then committed by root at
`4dc046055e2bfb3cc3dafcfe2116d1935b0a4b3c`. Its 67 expectations remain
unchanged. [Implementation freeze](implementation-freeze.json) binds all owned
Python, exact prior/current source hashes, byte sizes and AST comparisons.

| Slot | Source | Current identity | UTF-8 bytes | SHA-256 |
|---|---|---|---:|---|
| X0 | [agent.py](../../../implementations/mixed_adaptive/agent.py) | `mixed_adaptive.orchestrator.v18` | 546359 | `24e96a969b0753572007a00bfa0370e88e5e2970899d126ecfc03d0c67e50fa0` |
| X1 | [alternate.py](../../../implementations/mixed_adaptive/alternate.py) | `mixed_adaptive.transaction_workflow.v16` | 280408 | `eca4d2c6bafa431e9ae0290ccc5cb75c6b66c5b9277e83e0479175dc9d0d0e0e` |

Both files remain readable and below 900000 bytes. Both `InferenceModelPolicy`
class ASTs are exactly equal to a661. X0 `schedule_observed_question` and X1
`progress`/`choose_action` ASTs are also exactly equal. The independent
orchestrator and bounded transaction controller remain separate; no scheduler,
four-choice bound, model routing, attempts, thinking, price cap or pin policy
was changed. The new mandatory helpers supply truthful live evidence to those
existing policies.

Tests are [frozen acceptance](../../../tests/test_six_candidate_r14_mixed_acceptance.py)
and [supplementary protocol controls](../../../tests/test_six_candidate_r14_mixed_protocol.py).
They contain 67 and 128 cases respectively. The frozen acceptance SHA-256 is
`69c3868c524e70313b087ab204fb94e7e4accf65da56d7e112e9cecc80721e21`;
the final supplement is
`7d6306d228a2c12df6a44371b6fc41cdc640d3e3e3d6104d59ae724c00195770`.
The supplement was developed separately; its early failures and corrections
were not applied to the frozen acceptance or any original test.

## Completed repairs and retained boundaries

**A2: current physical price and event authority.** X0 now consumes the actual
current per-offer price in validated cart/added rows independently of event
wording (`observe_current_prices`, line 4574). It groups simultaneous witnesses
before installation: conflicting price/unit/target observations remain unknown.
Historical `price_at_add` is not a current-price certificate. A changed price
revises eligibility, quotes and affected approval evidence through the native
state machinery; a stale plan cannot keep its old payable proof.

X0 `business_target` (line 4526) and X1 `event_owner` (line 2461) now resolve
physical identity from the actual event. Nested target IDs are physical;
generic outer receipt ID/code are not physical product evidence. Explicit
product/SKU disagreement, nested `id` versus `product_id` disagreement, invalid
types and boolean SKU remain unknown. Parent scope does not invent an exact
selected-SKU loss. An exact unrelated physical event preserves selected-offer
proof; a targetless or conflicting stock event invalidates possibly affected
stock and requires a subsequent actual read, without granting fallback.

Observation ordering matters. A cart row captured before an event in the same
receipt cannot clear the new stock floor. X1 uses the next-step floor; X0
`unknown_stock_event` and `queue_stock_refresh` (lines 4541/4552) create native
mandatory read debt using a previously observed, schema-validated scoped read.
The queue recognizes native `_ABSENT` as unknown. It never replaces a missing
stock fact with the dispatch argument. Identical identified receipt replay does
not renew debt after a subsequent read; a new identity or changed payload does.
Unidentified repeated events retain conservative uncertainty.

**B2: complete scoped conditional effects.** X0 `conditional_effects` (line
3090) and X1 `transition_effects` (line 1000) parse each controller's source-bound
conditional into retention and ordered alternative effects. Productive frames
such as same-model-first, keeping the actual budget, another/different observed
field, and before changing a field preserve their represented requirements.
Source-bound deictic loss antecedents and mid-sentence conditionals can proceed.
An unknown named-offer relation can allow only genuinely independent normal
work; it cannot license fallback. Dependent else/otherwise/procedure/extra-item
continuations stay blocking, including a branch after a sentence break or
intervening discourse. Arbitrary unknown consequences are not deleted.

**B1: precise monetary and informative replies.** Approximate targets cover
around/about/roughly/approximately in the existing one-proposition staging.
Registered precision accepts complete literal-unit ranges and bounded natural
upper relations, retaining all original proven hard bounds and independent
siblings. A financial answer is not purchase consent: successful cases still
obtain separate fresh approval. Foreign units, strict boundary violations and
extra purchase duties remain blocked. A refusal such as “No, I'd like matte”
can provide one unique actually observed value under the registered retained
argument; it does not erase another rule or waive an added cable condition.

**B3: whole effects, optional nulls and result channels.** X0's complete
single-unit certificate accepts target-bound unit-of-selected/given frames
without certifying batch scope, an extra mutation or a terminal effect. The
new tests retain actual terminal/charged-quantity controls. Optional null
normalization covers the five demonstrated advisory arrays; mandatory
`procedures:null` remains invalid. A genuinely supplied scalar response schema
is validated before scalar routing in each wrapper. Mismatched types,
substantive unknown sidebands, errors and delivery acknowledgements do not
become shopper consent. Event/version subtrees are excluded from product-field
flattening; they no longer create optional product questions. Existing visible
rival proof, incomplete inventory and source-owned exclusion guards remain.

These are finite contract repairs, not a universal natural-language parser or
an exhaustive event taxonomy. The review's requested blanket unknown-trigger
ignore, arbitrary sideband deletion and title-based unopened-rival waiver were
not implemented.

## Stable verification and development history

Every accepted local gate used `ORO_PARITY_ARTIFACTS=0`,
`PYTHONDONTWRITEBYTECODE=1` and
`PYTHONPATH=/tmp/oro-private-test-deps`. JSON records contain the exact command,
working directory, before/after source/test/helper inventory and output hashes.
Raw stderr is retained even when empty. Overlapping counts are not added.

| Evidence | Result | Interpretation |
|---|---|---|
| [Prospective baseline](prospective-final.json), [stdout](prospective-final.stdout) | 29 failed / 38 passed | Frozen requirements demonstrated red paths before implementation. |
| [Final scoped gate](final-scoped-2.json), [stdout](final-scoped-2.stdout), [stderr](final-scoped-2.stderr) | **869 passed, zero failed/skipped; stable inputs** | All 195 new cases plus entire selected original R3, round-four, alternate, R11/finishing, R12, specialization-policy and candidate-parity files. Pytest 122.54s; runner 124.18s. |
| [Queue correction](queue-correction.json), [stdout](queue-correction.stdout) | 60 passed / 363 deselected, stable | Targeted original cart-stockout/quantity recovery, decline, selected-loss, native policy and new receipt controls. |
| [Repeated receipt](repeated-receipt.json), [stdout](repeated-receipt.stdout) | 4 passed / 124 deselected, stable | Identified replay after a fresh read completes; a genuinely new event after that read invalidates again. Included again in the final gate. |

The final scoped gate intentionally contains the original matched 2400-US-cent
payable controls and wrong-unit counterparts. It also contains both niche
policy suites and source parity. Root will run every remaining original case
against rebuilt artifacts; this record does not call a selected gate the whole
family suite.

All developmental evidence remains intact. `p0-development` had 10 failures
and 45 passes (12 deselected), including an amount-wrapper type error and a
legitimate scalar-boolean completion shape. `acceptance-development-2` then
passed all 67; `protocol-development` passed 170 at that earlier source.
`receipt-controls` had three failures: the first new adverse fixture allowed a
later genuine selected-loss proof, and an unknown-kind stock path required the
native repair. The corrected supplementary fixture preserves actual available
stock while rejecting the false planner label; `receipt-controls-2` passed.

`full-family-1` was deliberately interrupted with exit 130 when the actual
same-receipt event-order counterexample was confirmed. Its start inventory,
stdout/stderr and [interruption record](full-family-1-interrupted.json) are
preserved; it provides no passing whole-family count. `ordering-focused` then
passed 416 on its prior checkpoint. `final-scoped` passed 850 but failed eight:
six X0 paths exposed the `_ABSENT` refresh-queue bug, and two X1 old total-call
comparisons omitted the newly mandatory stock read. Those failures are retained
in [raw output](final-scoped.stdout). The sentinel repair restored actual X0
recovery; no original behavior assertion was waived by this worker.

Root independently adjudicated the two X1 comparison expectations using 30
native rows over the current, a661 and common checkpoints, recorded in
[native recovery ruling](../native-recovery-ruling-final.json). In cart-stockout
the current controller takes 11 calls, reviewed a661 10 and common 11. The
extra current read of the uncertain selected item is mandatory; the controller
still avoids the redundant alternative-item read and emits
`native_verified_commit`. Eight other mode/order rows retain a one-call total
saving against common. Root owns the narrow two-case expectation migration;
all fixtures, completion checks and native-owner assertions remain. No claim
of a total-call improvement is made for those two stockout rows.

## Native development comparisons

The reviewed probe code was inspected before use. `historical_replay.py`
exports immutable a661 controls and current sources into temporary directories
under canonical `agent.py`/`agent_v1.py` names; it does not run restore scripts,
overwrite old runners or execute winners. Each replay records imported probe
hashes and source/generated-artifact equality before/after. Published cases
are development material, not independent holdout or official score evidence.

- [Final X0 conditional replay](triggers-final-x0-selected.json),
  [raw](triggers-final-x0-selected.stdout), and
  [final X1 replay](triggers-final-x1-selected.json),
  [raw](triggers-final-x1-selected.stdout): per candidate, a661 completes 5/14
  ordinary and 3/14 stockout cases; current completes 14/14 and 13/14. The named
  “red BL22B sells out” fallback remains unresolved; its ordinary route works.
  These 112 engine/version/world episodes are paired development cases, not
  112 independent competition successes.
- [Final X0 current-price replay](price-final.json), [raw](price-final.stdout):
  all ten current forced/natural planner rows with actual price470 against cap459
  stop before purchase and retain price470. The prior a661 comparison in
  [price-replay](price-replay.json) exposes forced stale-price wrong purchases.
  The natural planner still leaves an unreconciled alternative cart in this
  fixture, so this is a demonstrated safety gain rather than universal recovery.
- [Final X1 event replay](events-final.json), [raw](events-final.stdout): 13
  reported controls exit normally. Targetless-but-available selected stock is
  actually reread before buying red; actual post-capture stock loss is reread,
  removed and recovered to beige. Forced false fallback stays unfinished.
  Parent and genuine foreign-target controls preserve their distinct scope.
  The price-insisting planner still loops under a changed price until the step
  limit rather than buying over cap; no recovery success is claimed for it.
- Earlier `effects-replay` and `scalar-x0`/`scalar-x1` bind their own prior-source
  checkpoint. Their restored shapes and adverse twins are tested again on final
  bytes in the frozen/new acceptance. They are not relabelled final-source runs.

Two first final-trigger commands omitted the script's engine-selection
arguments. They encountered historical `common` module import collisions while
the default script crossed engines. Their nonzero raw results remain in
`triggers-final-x0`/`triggers-final-x1`; these are runner invocation errors,
not miner episode outcomes. The explicit `x0:control x0:new` and
`x1:control x1:new` reruns above are the accepted comparisons.

## Remaining limits and delivery boundary

Unknown event scope requires real evidence and can cost a step; a small budget
can therefore lose a previously unsafe completion. A read cannot guarantee
future stock reservation. Genuine exact-loss proof still requires selection,
source, revision and target scope. No top-k/deadline/title/profile observation
proves global preferred-tier exhaustion. Unsupported consequence grammar,
unidentified repeated events, ambiguous packaging/effects, unknown substantive
sidebands and unresolved named-offer bindings may stop safely. Supplied scalar
schema support does not establish that the public tools use that extension.

The six specialist policies remain distinct and exact optional-body ASTs are
preserved. These offline comparisons do not measure paid-model decoding,
latency, tokens, cost or competition rank; mandatory safety and restored finite
liveness are the demonstrated outcomes. Root's final source/static/build,
historical inventory and complete rebuilt-artifact gates remain the delivery
authority after this family freeze.
