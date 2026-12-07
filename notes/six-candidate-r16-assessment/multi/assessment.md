# MULTI independent assessment for the next update

This is a planning input. The user finalizes the consolidated plan; Anthony
implements, builds and validates it. No miner/source/test change, paid call,
network request, submission or promotion was made here.

## Version and evidence boundary

Assessment starts at `958cbcdcc0db96b3c7751c439dff188421006930`.
The reviews concern delivery `497a90f0`, whose generated artifacts still match
the working files. Their identity strings are insufficient to identify bytes:

| Target | Bytes | SHA-256 |
|---|---:|---|
| Submitted M0, `452089163f19fa14ab5908fdff54bccdbc550e28`, `constraint_table.v19` | 418296 | `b84e1d7dc3e2613e4ce1ea392cf147c0aa4d0478d93f539e2178e80989419abc` |
| Reviewed/current M0, `497a90f0`, `constraint_table.v19` | 422361 | `1f573ff65da4fbbc7b492f10c034cef3ba8324694af132c5f897689e392fadcc` |
| Reviewed/current M1, `497a90f0`, `basket_frontier.v17` | 342341 | `912acf5f5470f976e25e2091fad8d709724243e9b57001ac383e4ccef89cf707` |

The live UUID-to-local-byte correspondence remains user-reported, as qualified
in the submission ledger. M1 was not submitted; no live M1 score exists here.
Reviewed inputs: Kevin R16, Anthony R16 and Wesley R14 in
`miners/02_multi_optimizer/`, the three submitted-zero reviews and our prior
`zero-score-analysis/multi/analysis.md`. Original reviews and outputs remain intact.

The submitted M0 has 58/60 zero-action episodes and two search-only episodes,
six actual search calls, no detail/cart/order/decline and 0 reward. Those are
observations, not decoded causes. The actual live compiler response and full
tool/bootstrap declarations were not released. It is still incorrect to say
that every episode was proved to reject the same clause, or that aggregate
120 calls establish exactly two calls in each of 60 episodes.

## Fresh checks and fixture audit

`reproduce.py` uses immutable Git bytes in temporary directories, audited
scripted adapters and exclusive new JSON output paths. It makes no inference
or environment network call. The host lacks optional requests/pytest; the SDK
import is inert and every run receives the scripted ProxyClient; pytest
decorators are inert for importing fixture functions. This checks native
entrypoints, not actual provider/SDK behavior.

`focused-results-v2.json` contains 48 cases and 90 money-scope rows. The earlier
`focused-results.json` is preserved: its omitted-cheapest fixture accidentally
used category `widgets` for an exhaustive `widget` query, so that one row cannot
test objective safety. V2 corrects the synthetic fixture and records a new output.

Confirmed fresh results:

- For submitted M0/current M0/current M1, the favourable dining control buys
  with one compile. `complete:false`, unresolved no-fit text, an unresolved
  step clause and omitted question-limit binding each yield two compile calls
  and zero world calls. Procedure/context representations compile. These
  reproduce a mechanism, not the unavailable live response.
- The actual money gate, with a sourced question-limit binding, recognizes
  28/30 budget clauses as inclusive; two return unknown. Removing that binding
  raises financial-unit errors on 30/30. A natural `At most 167 US cents.`
  answer fails the `I've got ...` debt route, while the otherwise matched
  `I can spend ...` request buys.
- Current M1 buys after `Olive is best for me.` and a meaning-only Yes. Current
  M0 retains a named-withdrawal question and does not buy. Plain approval
  control still buys. This confirms Kevin N3 without an unseen-property guess.
- Both current engines dispatch a purported read whose description says
  `Each search buys the top result.` This confirms unsafe dispatch; the
  fixture does not simulate the side-effect order itself.
- With the objective omitted from `I'm not fussy about colour just the
  cheapest`, current M0 buys A at 40 instead of B at 30; M1 buys B. This is a
  source-objective retention defect, not failure of an honestly supplied
  optimizer objective.
- For `If the red one sells out, check the beige before changing models`,
  omitted fallback contracts make both current engines buy a K2pro red while
  preferred BL22B exists. Submitted M0 does likewise. Neither normal nor
  stockout scenario observes the BL22B stockout: the wrong model was selected
  before that event could fire.

Kevin N1 is valid but his normal-case classifier is wrong: it accepts any
`.../red` order as OK instead of checking model. The same wrong-model defect
occurs in both scenario labels, not only after stockout. The report's broader
P0 conclusion stands and is stronger with actual ordered title ownership.

## Decisions on the review claims

The machine-readable inventory in `findings.json` contains dispositions,
scope, repair and acceptance for each grouped finding. Main decisions follow.

**Compile and source coverage: confirmed, qualified attribution.** M0 has no
reserved max-step clause target (`agent.py:2204`); M1 already includes
`max_steps`, `stock` and `decline_scope` (`alternate.py:1940`). Therefore the
claim that both schemas literally lack a step target is false. Both still
reject explicit unresolved coverage. Represent runtime limits and conditional
end duties explicitly; reconcile source limits with actual policy limits.
Do not label a binding obligation context merely to obtain `complete:true`.

Allowing read-only progress can be useful only after actual effects and any
before-search duties validate. The review proposal to *always* search before
returning is rejected: unknown schemas, purchase-bearing search and required
pre-read/permission are counterexamples. Retained unknown clauses must continue
to gate the actions they could affect. Keep existing bounded inference caps.

**Money grammar: the simple 30/30 explanation is rejected.** The helper
`verified_money_relation` rejecting a whole chatty sentence does not prove
the actual compile cap gate rejected all budgets. The actual gate accepts
28/30 with proper nonmoney ownership. Fix message/step counts as nonfinancial
operands first, then the two source forms and natural same-question answers.
The source's `not a cent over` means an inclusive upper cap, not an arbitrary
negation. Preserve floors, equality, all operands, units and independent duties.

**Schema adaptation: confirmed mechanisms.** Acquisition capability coverage
is weaker than `complete:true`. Missing records/detail roles recreate search
stops. `repair_record_routes` returns without repair for absent records,
consumes its token on an empty observation, and requires role words in raw
leaf names (`title` cannot map to an observed `name`). Repair bindings from
actual nonempty observations and field/schema evidence; empty pages should
not consume the one useful binding opportunity. Preserve present contradictory
coordinates and exact identity/quantity; no fixed live aliases or ontology.

**Cart and price units: conditional defects, unknown live applicability.**
The exact-one cart certificate requires literal `cart` and narrow object nouns.
Ordinary equivalent trolley/basket contracts should work when actual declared
cardinality and whole-cart effects prove them. Yet the live end-tool names,
descriptions and schemas are guessed in every replay: do not identify their
wording as the proven first live cause. Same for omitted price units: bare
numeric prices cannot prove their currency under current rules, but descriptions
were unavailable. Shopper budget `US cents` alone is not authoritative evidence
that store prices use cents rather than dollars. Reject automatic inheritance
of money units. Obtain actual schema/interface or explicitly declared world
currency evidence; retain ambiguity otherwise. No silent dollar/cent conversion.

**Paging: confirmed missing traversal; scope decision remains separate.** A
real continuation token should drive a bounded next-page action even when
`has_more` is not a boolean. Token absent/null/empty semantics need actual
contract ownership, repeated-token protection, revision ownership and reserves.
Finishing a keyword query proves neither entire catalog completeness nor a
global cheapest item. The replay's second-page cotton sweatshirts justify
traversal; they do not justify assuming no unseen better product.

A separate family audit found a SINGLE source-unit mismatch. Our two MULTI
negative controls in `unit-mislabel-results.json` do not reproduce it: an
actual `2200 US cents` request, USD-declared store and false compiler `USD`
budget both stop before world calls. `reproduce_unit_mislabel.py` preserves
that check. This finite counterexample prevents cross-family extrapolation;
it does not certify every possible amount/operator/unit source combination.

**Cheapest and no-fit: qualified.** Global objective/no-fit gates correctly
refuse unsupported proofs under the existing policy; the liveness loss is
real. Do not remove the objective or silently replace it with best observed
merely to exceed a qualifying threshold. Support source-authorized observed
scope, sound lower bounds/exhaustive acquisition when available, or ask for
explicit scope authorization within reserves. Preserve hard requirements.
`Nothing found? Just say so` is a conditional reporting duty, not automatic
proof no item exists. A faithful bounded-search limitation report, when an
actual tool permits it, must distinguish unresolved search from verified
infeasibility and must not offer forbidden substitutes. If terminal tool
semantics require global absence, no unproved decline is authorized.

**Fresh safety defects: confirmed.** Close omitted ordered-source branches,
M0 negator/objective scoping, M1 value-argument retention and purchase-bearing
read effects before widening progress. `Check out the facts` is a phrasal
false positive, so complete-effect work needs positive and negative controls.

**Hidden needs and natural replies: qualified, keep niches.** Literal
`No preference` is an inadequate acceptance boundary when other current
question-scoped indifference wording is honestly interpreted. Retain all
independent constraints and never treat no-preference as purchase consent.
Already-settled objective fields should not consume discovery questions;
title-only facts may be sourced from actual title evidence but cannot create
a hardcoded product-to-property map. Redundant questions and optional fact
paraphrases remain finite liveness concerns, not proven zero-score causes.

The older q12 recovery failure is not automatically a bug: if preferred-tier
absence was unproved, safe stopping is correct; q12b's explicitly source-bound
selected-loss completion is already fixed. Recover only under the exact
selected-offer-loss trigger, changed coordinate, current SKU/stock/payable
and actual required approval. Do not generalize selected loss to global absence.

## Proposed implementation order and acceptance

1. Freeze these exact six-code controls and prospective ordinary/native/adverse
   acceptance before source edits. Use unique build identity plus Git and full
   SHA-256; preserve original controls/reviews/outputs and label assumptions.
2. Close the four safety classes above with M0/M1-native changes. Include
   honest omitted-objective controls, preference model ownership before and
   after real loss, meaningful unresolved-property answers and real withdrawal.
3. Give runtime message/step limits and conditional end reporting their own
   sourced obligations. Preserve global unknowns while allowing only certified
   effect-safe progress. Add capability coverage and precise bounded repair;
   keep hard purchase gates. Structured stage/reason enums, counts and hashes
   are acceptable diagnostics; raw task/model/source quotes or private values
   in agent files/logging are not. Agent code must never write local files.
4. Fix observed-path acquisition, first-empty repair and continuation before
   changing ranking policy. Tests must cover renamed tools/keys, flat products,
   nested variants, empty-then-nonempty pages, false/missing facts, repeated
   cursors, changed revisions and missing detail capabilities.
5. Repair literal monetary/nonmoney scope and natural debt answers; test 30
   released public goals plus fresh paraphrases and adversarial multi-bound
   siblings, with exact boundary and wrong-unit negatives. Bare store units
   remain unknown unless actual authority resolves them.
6. Resolve source-scoped objective/end contracts with user planning decisions.
   Implement truthful reporting rather than false optimality/infeasibility.
   Run complete positives where proof is available and correct adverse stops
   where it is not; completion counts alone cannot certify correctness.
7. Refine native question economics and reply handling. Preserve M0's explicit
   table/evidence order and joint basket constraints; preserve M1's best-first
   support-domain/frontier design and shared 20000-work bound. No common broad
   optional scheduler, copying another engine or independent-item greedy
   substitute for joint optimization. Resource exhaustion must remain unknown,
   never a false frontier/optimum certificate.
8. Source gates, committed-input builds, generated-artifact suite, historical
   paired replay with adjudication and separate native niche/adverse tests.
   Keep exact product/quantity/payable, validity, dialogue and resource results.
   Include M0/M1 joint-budget, relation, shared-stock, lowest-total, Pareto and
   full-frontier-output controls; full frontier requires actual delivery tool.
   Source size must remain strictly below 900000 UTF-8 bytes; run the unchanged
   15-pair independence check. Offline success is not paid-model/race success.

Do not change approved models/provider/thinking/dispatch policy. MULTI's low
observed aggregate spend is not evidence that cross-episode run quotas are
available; do not introduce filesystem coordination. No submission or paid
validation is authorized by this planning assessment. M0 remains the current
family submission slot; neither review preference nor tied scripted outcomes
justify automatic replacement with unmeasured M1.
