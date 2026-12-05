# SINGLE round-twelve remediation

Status: implementation inputs and all owned Python tests/helpers are frozen.
The earlier 1237-pass affected source gate was reopened after a same-scope
financial-source audit demonstrated omitted compact and standalone foreign-unit
bounds. Its complete prior report and freeze remain in
[report-pre-compact.md](report-pre-compact.md) and
[code-freeze-pre-compact.json](code-freeze-pre-compact.json).
The new finite compact/nominal-context matrix passed **80 native cases**.
The final affected source/common/R5/R8/partial-money/native-specialization/parity
gate passed **2001 tests**, with **210 inapplicable parity cases deselected**.
It includes all **351 new tests** (349 entrypoint test cases and two exact
source-AST checks). The previous whole-family source gate's
two financial-permission failures are also preserved and repaired without
changing their old no-order assertions. The coordinator will run the entire
rebuilt-artifact suite on final bytes. This is offline development evidence,
not a measured model-accuracy, race-score or paid-cost improvement.

## Inputs and fixed boundaries

The authorized implementation starts at `690fe2a672c80fa364fd0fd97019280bd6bc96be`.
[before.json](before.json) records the source, approved plan and assessment
inputs before editing. The exact reviewed Git control is `4ff492d`, with S0
SHA-256 `8e612a51408aa9ab3ba432ed4fce995edd4fb4163cde18e7083779f09f222ef7`
and S1 SHA-256 `b478e004f85a065f8191f1c3eb27ba3dc912503420d34aa36a869bb4e2c044f2`.
The comparison helper exports those Git objects into disposable temporary
directories and verifies their hashes before import. It never imports an
archived winner.

Only the two SINGLE implementation inputs, the new
`tests/test_single_r12_remediation.py` and new files in this evidence directory
were written by this worker. Existing tests, reviews, published probes,
assessment notes, baselines, controls and winners were preserved. The root
coordinator owns the explicitly approved old-test migrations, builders,
AGENTS changes, builds, complete preservation inventory and commits.

The identities are S0 `single_precision.verification_fsm.v16` and S1
`single_precision.obligation_graph.v14`. [code-freeze.json](code-freeze.json)
binds both implementation files, the new test file and the sole new Python
comparison helper. The two `InferenceModelPolicy` class AST fingerprints are
unchanged from the reviewed inputs:

| Source | UTF-8 bytes | SHA-256 | Model-policy AST SHA-256 |
| --- | ---: | --- | --- |
| S0 | 365728 | `ea53280f127b1c9a7a4575beb0045701732acfde927aa9bc22fa75447ec9ecc3` | `a0dd28322d93f4b8f9907b9ea79ad9aebf1ec36ebe4c14ac7e5ae36694fa1854` |
| S1 | 295956 | `6557737b531c250a7be68e81a642e80f6621e8f141bde463148b9210a5ab2bb0` | `e3c0cdebd9ee05f6951f675c0f8fa097869381f00d1ee858fa4227a28ed2b108` |

Both source inputs remain below the strict 900000-byte limit. Generated
submission bytes and build provenance require the coordinator's subsequent
committed-input build. Model roles, pins, caps, non-thinking checks and the
number of allowed inference attempts were not changed.

## Implemented native changes

| Accepted work | Implementation and scope | Native acceptance controls |
| --- | --- | --- |
| Financial meaning and complete answers | S0 `scalar_money_source`/`money_answer_text` and S1 `nominal_money_node`/`financial_readback` bind the existing registered source operand, literal unit and revision. Every nominal-source token must have a monetary role. Informative restatements and independently owned polite tails can resolve that debt; substantive tails cannot disappear. Complete intervals preserve both endpoints. A pure approximate target can receive a different explicit complete bound or range; every independent hard bound survives. | Seven compositional sources crossed with five answer forms; wrong value/unit, bare Yes, new cable/delivery duties, unknown/negated approximation; changed precise amounts and complete intervals; independent hard cap. |
| Receipt framing before frozen policy validation | S0 `StructuredTransport.framed` (line 39) and S1 `JsonReceiptBridge.decode_frame` (line 39) use a non-executable validation view for malformed messages and absent/empty/malformed choices. They retain the raw invalid receipt separately and preserve actual usage/model/error metadata. Invalid JSON fences never throw before policy checks. No executable answer is invented. | Both post routes; null/list messages; malformed JSON fence; missing, empty, non-object and empty-object choices; actual reasoning usage quarantines a pinned model after one request, with its finite reported cost retained; reasoning-zero malformed receipts can be followed by a valid answer. |
| Tool paths, current cart and roles | Truly argument-free tools may normalize null/array path placeholders only when the actual required arguments are empty and fixed arguments satisfy the actual schema. S0 empty-cart identity stays bound to an exact observed result path and affirmative cart-read declaration. Exact-SKU stock/price reads cannot become repeated basket quote acquisition from the words final/total/quote alone. A declared shopper-text envelope may contain `error:null`, while substantive siblings/non-null errors retain their own authority checks. | No-arg path twins; Show/Return/Inspect cart descriptions; whole-cart checkout descriptions; stock/price wording variants; null-error positive and substantive/error negative envelope siblings. Existing missing-path, unrelated empty-list, stale-cart, quantity and unit controls remain in the family gate. |
| Whole declaration quantity proof | S0 `one_unit_contract` (line 4561) and S1 `one_unit` (line 3188) inspect all clauses, including parentheticals, before a singular first clause can authorize insertion/purchase. Explicit quantity assignments, batch size and per-call counts other than one reject the certificate. Inventory quantity and unrelated dimensions do not become action multiplicity. | Actual native entrypoints reject fourteen multiplicity declarations, including Quantity is/equals/:/= 2, 1.5, batch size, per-call, variable/all-unit clauses; six single-unit/unrelated-stock declaration twins still buy. |
| Product provenance and native prompt clarity | The request and observation contracts now both explain product-owned `@product.FIELD`, actual parent bindings and conflicting SKU overrides. The repeated R11 appendices are replaced by separate FSM and graph instructions that describe their own typed contracts, financial roles and source-bound contingency. This does not change ordinary SKU facts into inherited product facts. | Existing product/SKU, exact/ordinary equality, typed transaction, source-owner and native specialization controls; prompt changes are not presented as measured model-accuracy gains. |
| S1 useful discovery order and real reserve | `discovery_order` binds actual observed result-list positions at observation time (line 835), independently of identifier spelling or extractor record iteration. Native profile/bottleneck priority remains first; rank breaks ties. Optional remaining reads respect `essential_reserve` (lines 3789, 3916). Existing staged cart and question bottlenecks remain intact. S0's optional scheduling was not replaced. | Ten-row adverse-ID case at ten actions; renamed-ID twin; reversed extraction-order twin; real normal-action budget sweep; old S0 economy and S1 bottleneck/staged controls. |
| Selected-offer-loss fallback | S0 `selected_loss_allows` (line 953) and S1 `contingency_proved` (line 1364) require an actual unique conditional source, the selected exact offer and current request/quantity origin, a fresh post-insertion failure, and the immediately authorized tier 0 to tier 1 transition. A source-negative/global contingency, wrong/stale event, unexamined visible competitor or still-feasible preferred rival cannot manufacture global exhaustion. Known current payable infeasibility can exclude a preferred rival; unknown payable evidence cannot. | Incomplete-search local-loss positive; global/preferred-rival/global-cheapest/wrong-target/stale/negative-transition/wrong-next-tier negatives; full-catalog preferred price rise from 459 to 499 with a 459 hard cap chooses a feasible fallback. |
| Scoped failed-observation debt | S0 `bounded_detail_record` (line 580)/`evidence_irrelevant` (line 3620) and S1 `ordinary_detail_projection`/`pending_required` (line 3633) require a read-only ordinary detail response, surviving typed root record bindings, actual requested ID, and complete raw top-level role coverage. Any shopper route, unknown sideband, arbitrary invented binding or unbound event/conversion stays debt. A nonselected, nonreference record can cease to block only after fresh selected hard/soft tier-zero proof and with no objective. | Ordinary nonselected decode failure plus fresh selected read buys; shopper-change, store-event, conversion, unknown-condition, fake-binding, reference and objective twins remain blocked. A failed possible candidate need not block an independently certified different candidate. |
| Meaning-question external scope | Compact meaning checks retain the exact disputed fragment and the actual original delivered question. Internal registration alone does not give a vague new Yes authority over an unrelated proposition. Both controllers validate the complete wording against the message schema before sending. Meaning-only remains distinct from explicit withdrawal and fresh purchase approval. | Entire old R5 suite passes; a truthful scoped meaning answer completes with three messages at a 1000-character limit; the same full question safely stops at a 240-character limit rather than sending invalid or underspecified wording. |

A monetary source edge alone cannot complete a positive purchase answer,
even after the same comparison was correctly retained. S0 checks that role at
line 3566 and S1 at line 3068. Existing native literal decision, deictic purchase
act, appraisal and independently bound answer roles can supply a separate
permission; neutral thanks and a model Boolean for the whole financial answer
cannot. Actual refusals are preserved.

The reopened P0 source inventory at S0 line 2419 and S1 line 1785 preserves
literal foreign-unit operands with or without a number/unit gap. An isolated
complete comparison can continue an actual source spending relation or the
already supported native closed-cap shorthand with its literal amount and
unit. A compiler budget flag alone supplies no such ownership. Corresponding
native declared-unit readers preserve the tighter compact cap and endpoint
inclusion. Signed/unowned units and unit suffix mismatches remain unknown.
Actual property predicates retain their quoted value/unit; validated request
quantities and agent question/step limits retain their numeric owner; an
identifier such as `X10TOKENS` is not split into a monetary operand. No currency
registry, conversion inference, product table or blanket numeric rejection was
introduced.

The behavior changes are native FSM transitions or native graph dependencies.
No common optional scheduler, race identifier, product/color ontology, runtime
ablation flag or new model route was added.

## Exact old-control comparison

[compare_native.py](compare_native.py) runs 20 fresh scripted worlds per slot
through both exact Git `4ff492d` and the frozen current implementation: 80
actual entrypoint executions. [native-comparison-final-6.json](native-comparison-final-6.json)
contains every actual action, order, step, inference and message count, plus
start/end source hashes. [native-comparison-summary.json](native-comparison-summary.json)
summarizes the finite rows. The worlds and evidence adapters are identical
within each old/current pair; the controller chooses every action.

| Slot | Old/current bought rows | Lost old completions | Concrete observed changes |
| --- | --- | ---: | --- |
| S0 | 13/20 to 18/20 | 0 | Local selected-offer-loss fallback and four financial clarification rows complete. All thirteen jointly completed rows retain the same action and inference counts. |
| S1 | 11/20 to 17/20 | 0 | The same five recoveries plus the adverse-ID rank row complete. All eleven jointly completed rows retain the same action and inference counts. The adverse-ID row now buys in 8 actions/10 inferences; the old controller stopped after 10 actions/20 inferences. That is a recovered completion, not a jointly-correct cost saving. |

The normal source-budget sweep is 6 through 14 actions. S0 completes every
normal row with the same old/current resource count. S1 still stops at six
actions and completes at seven and above, again with the same old/current
counts. The normal 30-action world uses 9 actions/12 inferences in both slots
and both versions. Complete-catalog stockout recovery remains S0 14/17 and S1
14/18 actions/inferences. The incomplete-search source-authorized contingency
now completes in S0 13/16 and S1 14/18. The two negative money rows (wrong known
cap amount and independent cable duty) remain no-order in both versions.

These are conditioned protocol/correctness observations. They neither measure
real model extraction accuracy nor resolve the public TF6 scorer's unavailable
color/identity discriminator. Lower stopped-run cost is never reported as a
benefit; cost deltas are defined only on jointly completed rows.

## Verification and retained development failures

All pytest commands use `PYTHONDONTWRITEBYTECODE=1`,
`PYTHONPATH=/tmp/oro-private-test-deps` and `ORO_PARITY_ARTIFACTS=0`. There were no
network, model-service, practice, external-shopper or winner executions.
Commands and raw-output ownership are recorded in [commands.json](commands.json).
The focused counts overlap the whole-family gate and are not added into a
single total. [preservation.json](preservation.json) checks the final owned
Python hashes, exact fixed-policy ASTs and unchanged approved plan/old family
assessment records; the coordinator owns the complete original-file audit.
[evidence-manifest.json](evidence-manifest.json) binds the finished local
records and raw streams; its own entry is excluded from that manifest.

| Gate | Result | Evidence |
| --- | --- | --- |
| Final affected native/common/R5/R8/partial-money/specialization/parity gate, including all 351 new tests (349 entrypoint cases and 2 AST checks) | 2001 passed, 210 inapplicable parity cases deselected | [focused-final-6.stdout](focused-final-6.stdout), matching stderr |
| Entire old R5 native family | 298 passed | [r5-after-scope.stdout](r5-after-scope.stdout), matching stderr |
| Previous whole SINGLE source family and SINGLE parity | 4972 passed, 2 failed, 210 deselected on the pre-permission-fix checkpoint; not final acceptance | [family-final-2.stdout](family-final-2.stdout), matching stderr |
| Exact old/current native comparison | 80 entrypoints completed; source hashes stable; no lost old completions in these finite rows | [native-comparison-final-6.json](native-comparison-final-6.json) |
| Model-policy AST and source size | Exact frozen-policy AST; both sources below 900000 bytes | [code-freeze.json](code-freeze.json), new native AST test |

Earlier outputs are deliberately retained:

- `native-first.*`: 14 failures/80 passes on a development checkpoint. One new
  assertion incorrectly demanded a monetary question even where the source
  compiled directly; whole-cart wording support was not yet implemented.
- `native-second.*`: three failures/109 passes. They exposed an uninspected
  visible preferred rival and a tuple-versus-total error in the first fallback
  implementation; both were repaired before freeze.
- `debt-conflict.*`: two protected observation assertions failed because the
  newly bounded ordinary nonselected record no longer blocked a valid order.
  The root approved exactly two expectation migrations only after the new raw
  sideband and dependency adversaries passed. No assertion was edited here.
- `native-fifth.*`: an explicitly developmental 460-pass/10-deselected run
  while that migration was pending. It is not the final delivery gate.
- `family-final.*` and `family-stop-first.*`: interrupted old-source gate and
  diagnostic, both exit 130. The first reached approximately 56 percent and
  showed failures; neither has a final test count. The separately preserved
  `explanation-old-first.*` reproduced the first wrong-owner R5 purchase.
  Compact wording had removed the actual original property question and
  therefore changed the scripted shopper's reply from the original property
  statement to a generic Yes. Actual source context was restored; all 298 old
  R5 assertions now pass. The incomplete gate is not relabelled a success.
- `family-final-2.*`: a complete source gate found 4972 passes and two genuine
  failures after the approved approximate-target migration. Repeated financial
  wording was incorrectly treated as approval of the fresh purchase question.
  `approval-financial-audit.*` preserves the actual six-action wrong-authority
  traces. The final source-role guard rejects a monetary assertion without an
  independent actual permission act, while preserving explicit Yes plus the
  financial bound, native purchase acts, actual No and fresh alternative
  approval. Twenty-two new native financial/permission cases plus all old
  common cases cover that distinction. No further expectation migration was
  made. `family-final-3.*` and `focused-final-3.*` are interrupted developmental
  runs, not acceptance. Per coordinator guidance, the final affected source
  gate precedes the complete all-node rebuilt-artifact gate.
- `compact-foreign-audit.*`: 18 actual entrypoints at the previous freeze
  demonstrated both controllers buying after an omitted `Total under 10TOKENS`
  and `My budget is at most 10TOKENS`; the spaced explicit Total clause
  correctly blocked. A standalone `at most 10 TOKENS` was also omitted even
  with a space. Each unsupported purchase used four actual actions. This does
  not prove a numerical conversion from credits to TOKENS; it proves an
  independent monetary requirement was left unverified before buying.
- `compact-nominal-context-audit.*`: six further actual entrypoints showed
  native `Budget 30 credits` buys alone but did not yet preserve its standalone
  foreign comparison sibling, spaced or compact. The correction aligns
  context with the existing actual-source cap shorthand, not a model flag.
  The combined 80-case native matrix includes both source forms, foreign
  lower/equality/upper siblings, exact same-unit tighter-bound endpoints,
  property units, model identifiers and item/agent resource owners.
  `compact-focused-first.*` (62 passes) preceded that final nominal-context
  correction; `compact-focused-final.*` has all 80 passes.
  `focused-final-5.*` is a preserved interrupted run before the last finite
  nominal-context correction, not final acceptance. The earlier passing
  `focused-final-4.*` is historical pre-compact evidence.
- `quantity-declaration-audit.*`: both native entrypoints accepted the
  first provisional description `Add a variant to the cart. Quantity is 2.`.
  The fixture still physically adds one; this demonstrates an unsupported
  quantity certificate, not an observed wrong physical count. The final
  all-clause assignment guard and positive/negative matrix address it.
- `native-comparison.*`: the first helper launch had a repository-root import
  error and performed no comparison. `native-comparison.json`, `native-comparison-final.json` and
  `native-comparison-final-2.json` are earlier checkpoint comparisons, not final
  source acceptance. The later `native-comparison-final-3.json`, `native-comparison-final-4.json` and `native-comparison-final-5.json` are additional pre-final checkpoints.
  Only `native-comparison-final-6.json` binds the final freeze. No failed output or original evidence was overwritten.

The root's approved SINGLE financial migration preserves no-order for repeated
non-consent after `At most 120 credits.` while permitting the legitimate extra
financial/fresh-approval questions for a genuinely approximate original
target. The two additional observation migrations preserve selected,
reference and objective dependencies. Their exact original bytes, amended
assertions and reasons belong to the coordinator's transformation and
specification-migration records; they are not hidden by a historical-artifact
test route.

## Finite limits

- Complete source ownership remains required. Opaque monetary modifiers,
  unparsed duties, negated approximations and unresolved units stay unknown;
  the broader nominal grammar is not a universal natural-language parser.
- Selected-offer recovery covers the explicitly proved adjacent transition.
  It does not prove a global preferred tier absent, certify an unknown quote,
  or generalize an observed stockout onto hidden competitors. General
  multi-stage tier transitions retain the existing completeness proof.
- Failed observation debt is narrowed only for the witnessed bounded ordinary
  record shape. An actual timeout with no surviving bindings, raw unknown
  sideband, authoritative shopper-change channel or mandatory conversion
  remains blocking. Kevin's original timeout-style failed-observe claim is
  not reported as generally solved.
- A useful full meaning question that cannot fit the actual message schema
  stops safely. There is no truncated JSON or guessed shorter authority.
- S1 still spends its intended budget on early store profiling and live
  bottlenecks. The six-action normal failure remains; there is no claim of
  universal minimum action count or universally superior candidate.
- Generated artifact/full-delivery validation is the coordinator's subsequent
  gate. This worker did not build, submit or commit, and did not rerun every
  published reviewer corpus or claim the old full-suite counts as fresh.
