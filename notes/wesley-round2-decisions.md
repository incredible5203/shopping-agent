# Wesley round-two review: verified findings and update decisions

Decision date: 2026-12-03. Reviewed implementation: `6280bf1`; review input:
`a67909f`. Status: **review complete; update specification approved here,
production changes not implemented by this review**. The three generated
candidates and their frozen v1 bases remain unchanged.

Subsequent update: [Ken-inspired model routing](ken-model-routing-update.md)
changes the candidates' inference selection and explicitly disables thinking.
It does not implement the separate semantic, coverage and optimizer repairs
specified by this review. Frozen v1 bases remain unchanged.

Reviewed inputs:

- [Single precision](../miners/01_single_precision/REVIEW_Wesley_round2.md)
- [Multi optimizer](../miners/02_multi_optimizer/REVIEW_Wesley_round2.md)
- [Mixed adaptive](../miners/03_mixed_adaptive/REVIEW_Wesley_round2.md)

The central finding is correct: the certificate-only protocol and exact reply
handling prevent completion under the demonstrated ordinary-tool conditions.
The previous implementation record disclosed this as a capability limit;
the new probes establish concrete blocked paths rather than only a possible
loss of completion. This is a practical integration defect. A passing
657-test synthetic suite did not establish ordinary-world completion.

The proposed repairs are accepted with the authority, semantic and coverage
boundaries below. Binary scoring does not itself justify turning unsupported
assumptions into hard evidence. There is still no measured race improvement.

## Independent verification

The [evidence record](review-evidence/wesley-round2-2026-12-03/README.md)
contains reproducible offline scripts and results from **all three actual
generated bundles**, with exact hashes. No archived agent, network, inference,
practice environment or submission was executed.

- Thirteen plain-tool probe groups per family reproduce punctuation/free-text
  confirmation failures, question length/reserve failures, blocked decline and
  optimum, latched free-text revisions, semantic overlap, unbound fields and
  completed approval with unresolved membership.
- Ten optimizer scenarios per family, 30 assertion cases in total, reproduce
  the membership-before-pruning defect, cross-item pending hits and a further
  distinct-kind basket coverage defect. Better competitors, requested
  tie-breakers, payable totals and missing costs are negative controls.
- A minimal membership question is 231 characters in the probe. A 200-character
  message limit silently removes it. The current planner prompt has 18,818
  characters; this is a source measurement, not a latency measurement.

Corrections to the review's broad wording:

1. Boolean replies are already accepted, as are exact `yes`/`no` forms.
   A genuine structured shopper relation can establish membership without a
   tool extension. The blocking claims need the additional assumption that
   no relevant structured shopper or contract evidence is available.
2. Existing tests include named-kind confirmation with exact `yes` and no
   tool certificate. The important missing coverage is realistic free-text
   completion in the generated candidates; not every positive test requires
   a certificate world.
3. [The checked-in miner guide](../../../public/oro/docs/miner-guide.md)
   supports binary fully-correct scoring and says race worlds/tools vary and
   are unpublished. It does not establish that every live world lacks useful
   contract semantics. Neither winner prompts nor these probes measure live
   task frequency, guaranteed live scores, or T3's expected score.

## Decisions on X1-X9

| Finding | Decision | Required implementation boundary |
|---|---|---|
| X1: ordinary-tool capability gap | Accept as critical under the reproduced conditions | Replace dependency on one extension spelling with per-capability discovery from actual schemas, descriptions, observations and supported contracts. Preserve certified evidence where supplied. Missing `evidence_contract` does not activate a blanket permissive mode. |
| X2: separate membership question and approval | Accept the defect; amend the repair | Add a deliberately combined membership-and-purchase question where procedure wording permits. Generic completed approval does not automatically prove requested-kind membership. Also permit the scoped observed interpretation described below for clear current listings. |
| X3: exact yes/no only | Accept; replace the broad prefix algorithm | Use a shared proposition-aware reply interpreter for membership, binding, opening, value meaning, revisions and approval. Support punctuation, ordinary affirmative sentences and actual answer wrappers; keep conditional, contradictory or unrelated clauses unresolved or separately processed. |
| X4: free-text revisions and permanent pending state | Accept as high, critical for mixed adaptive | Recognize explicit fresh shopper changes to one scoped target, retain verbatim evidence and add runtime-authored confirmation for every unresolved requirement/rule revision. Preserve operator, unit, hardness, references and other items unless separately authorized. Value occurrence and a local negation check are insufficient authority. |
| X5: one unbound field disables the whole engine | Accept | Separate request-compilation completeness from candidate-specific evidence completeness. An unbound property is UNKNOWN for that property; it does not erase independently established failures or freeze unrelated work. Missing evidence is never a hard failure. |
| X6: oversized questions silently disappear | Accept | Generate concise natural questions within the actual message schema. Preserve essential item/SKU/component identity and required wording. If no valid wording fits, expose the exact diagnostic and retain uncertainty. |
| X7: large universal protocol prompt | Accept source growth; timing claim unmeasured | Compose protocol sections by actual capability. Preserve common hard gates, typed repair feedback and unknown state. Record payload size, field repair rates, tier, calls, elapsed time and completion; do not infer latency impact from character counts alone. |
| X8: unrealistic positive coverage | Accept with the test-history correction above | Add ordinary-schema, named-kind, free-text traces against all three generated candidates alongside each fix. Preserve certificate controls and original negative cases. |
| X9: unrelated searches become pending everywhere | Accept the behavior; amend the repair | Track search origin, declared purpose, supported scope and overlapping item relevance separately. Planner routing alone cannot discard possible competitors; unclassified or overlapping hits remain relevant until evidence resolves them. |

## Final evidence and interpretation policy

**Certified evidence remains supported.** Read actual supplied contract
semantics, whether structured or expressed by the tool's documented ordinary
interface. The miner must not manufacture a certificate extension, conversion,
catalog scope or authoritative shopper record.

**Confirmed evidence accepts ordinary shopper language.** Bind the reply to
the exact actual question, its proposition, item/SKU/quantity, current decision
snapshot and fresh response. Store the shopper's text and the miner's typed
interpretation separately. An interpreted record is not a structured record
that the shopper supplied. Unknown/partial answers get at most one useful
rephrasing within required approval, reapproval and finish reserves.

`Yes.` and `Yes, that's the one` can confirm the stated proposition.
`Yes, but not in red` cannot approve the unchanged red selection. A leading
`not` is not a general refusal rule: `Not a problem, go ahead` is a
counterexample. An arbitrary single-string error/metadata object is not
automatically an answer. Interpret actual response fields and preserve extra
conditions and revisions.

**Observed semantic interpretation is accepted in a restricted form.** It
can establish an item-scoped product-kind relation or an intent-to-field/value
relation from actual current opened title, category, description or attributes.
It must name the exact source/path/quote, request quote, preserved qualifiers,
relation and scope, and check relevant contradictory or accessory/component
evidence. Record it as interpreted evidence, never as certified fact.

This changes the previous certificate-only semantic boundary. It enables
ordinary clear listings without making a separate question mandatory for
every named product. It does not make citation presence or model confidence
a proof of arbitrary meaning. Ambiguous relations still require confirmation
or remain unknown. Coinciding values cannot rebind a red handle to a red body;
exact identifiers cannot become broad synonyms. Do not add fixed kind,
property, synonym or unit tables.

T3 is not a deadline/no-question override. The same evidence standard applies
throughout the episode. Stock, numeric bounds, quantity, money unit, current
cost, freshness, required procedures and unresolved hard facts remain
mandatory. Tier and interpreted uncertainty must be visible in the decision
record and telemetry.

**Approval and membership may share one actual question.** Its permitted
wording must identify the exact listing/variant and request proposition and
ask both whether it is the requested item and whether to buy the exact
quantity/cost. The actual reply must resolve both without unresolved new
conditions. Preserve any user-required exact approval text; a fixed phrase
such as `READY TO CHECKOUT` cannot be silently rewritten or retrospectively
treated as a kind confirmation.

An approved extra carrying case cannot replace the requested widget. The
probe completed approval for both a widget and a carrying case; unconditionally
promoting either approval would remove the existing accessory safeguard.
Snapshot changes invalidate the dependent joint evidence as appropriate.

**Every pending revision/value relation gets a recovery path.** Runtime
questions state the exact item and old/new value or disputed relation, with
operator and unit where relevant. Free-text changes such as `Actually my
budget is now 80 credits` and `Blue, please` after an exact colour question
must be usable without requiring customer JSON. Distinguish them from `Do
not lower my budget to 80`, seller suggestions and multi-item ambiguity.
Recompile supported independent changes and invalidate dependent costs,
optimality and approval; omitted patches must not revive old preferences.

A tentative tightening may restrict exploration or cart additions while
confirmation is pending. It cannot authorize purchase or a no-fit decline.
For example, an incorrectly inferred lower budget must not make all valid
90-credit products disappear from a confirmed 100-credit request. Do not
assume quantity, seller or voucher changes are monotone scalar tightenings.

Value questions must state their actual predicate. `No, avoid any black`
rejects a Jet Black candidate under a black exclusion; it does not mechanically
mean that Jet Black is semantically different from black. A generic negative
purchase reply also cannot establish a particular colour relation.

## Coverage, optimization and additional findings

Accept **observed query exhaustion** as an operational record: exact query
and filters, purpose/item scopes, actual pagination/cursors, deduplicated IDs,
totals/continuation, retrieval caps, relevant revisions and earlier hits.
It is not automatically complete requested-kind inventory.

Add adapters for actual ordinary tools that support unfiltered catalog or
complete relevant-category enumeration, with all pages and requested scopes
accounted for. This supplies a non-extension completion path. Human-readable
tool semantics can support that path; a custom certificate key is not
mandatory. The miner must check what the actual interface guarantees.

Reject Wesley's sufficient-condition claim that a broad kind keyword plus
`has_more:false` or a reached query total proves global coverage. A query can
omit a synonym, a seller, a retrieval suffix or an unindexed field. The local
[search implementation](../../../public/oro/src/search_engine/worlds.py)
uses top-k retrieval; returned results are not the complete catalog.

If the interface cannot establish relevant scope, retain that coverage
uncertainty explicitly. Do not relabel an observed-best candidate as a proven
global optimum or infer no valid item from a query-local zero. More query
variants may improve recall but do not by themselves prove it. Finishing
under an unproved global objective is not approved as a deadline fallback.

| Finding | Final decision |
|---|---|
| MO2: membership gate runs before objective pruning | Fix first as a shared deterministic defect. Reuse the same current scoped ranking/ObjectiveEvidence used for the chosen objective. Rank-pruned alternatives can bypass only the optimization-pending gate; retain their unknown eligibility. Never use optimality pruning to justify decline. |
| MO2 controls | Better competitors, better requested tie-breakers and unknown competitive final costs still block. Unit price cannot prune a lower payable total. An exact tie may be pruned for any-best semantics; proving an entire Pareto frontier has a stronger obligation. |
| MO3: comparison questions/quotes multiply | Batch separately identified propositions when useful; parse partial answers per line and never spread a yes across unanswered listings. Quote targeting needs supported bounds for the actual objective, including discounts and basket coupling. |
| R2-J1: distinct-kind basket coverage, independently found | Add a validated per-item coverage map or genuinely authoritative shared multi-kind scope. Currently both individual proofs pass and the 180-credit cart passes, but neither single `coverage_evidence` can prove both kinds. Preserve freshness, quantities, units, sellers, vouchers, full-basket costs and the 4,096-combination bound. |

Removing the global unbound flag must preserve three-valued logic. With
complete relevant coverage, independently proven hard failures can support
decline even if another property is unknown. A missing waterproof field alone
cannot support decline and cannot establish a valid purchase.

## Delivery order and acceptance criteria

1. **Small shared repairs and ordinary fixtures:** MO2 rank integration,
   punctuation/answer-wrapper handling, concise schema-valid questions and
   visible diagnostics. Start named-kind/free-text candidate traces here.
2. **Scoped language and recovery:** full proposition-aware replies,
   requirement-scoped unknown fields, value/binding/opening questions,
   requirement/rule revision confirmation, explicit combined approval and
   restricted observed semantic interpretation. Preserve all prior negative
   controls and approval reserves.
3. **Inventory and multi-item scope:** X9 typed/overlapping scopes, R2-J1
   per-item coverage, ordinary enumeration adapters, query-exhaustion ledgers,
   objective-specific quote targeting and safe partial batched answers.
4. **Prompt and measurement:** capability-selected protocol, tier/repair
   telemetry and offline budget traces. Live/practice inference and score
   comparisons require a separately authorized task; none ran for this review.

| Family | Priority within the shared delivery |
|---|---|
| `single_precision` | SP1 value-meaning questions, SP2 supported ordinary decline, SP3 combined approval, SP4 local binding uncertainty. Preserve exact exclusions, ranges and component identity. |
| `multi_optimizer` | MO2 pruning first, MO1 ordinary coverage, MO3 question/quote targeting, MO4/X9 and R2-J1 basket scope. Preserve payable-versus-unit-price and joint-optimum distinctions. |
| `mixed_adaptive` | MA1 free-text revisions/recovery, MA2 opening/binding replies, MA3 explicit combined approval; measure MA4 refresh costs after shared correctness work. |

Minimum positive and negative traces, against all three rebuilt bundles:

- Named widget, no extension, one permitted approval question, ordinary
  affirmative sentence: finish when the valid combined question establishes
  both propositions. Fixed approval wording and accessory/bundle controls
  must not gain extra authority.
- `Yes, but not red`, `No, avoid black`, `keep red, not blue`, seller-reported
  values, unrelated numbers, multi-item answers and partial batches.
- Budget reduction to 80 rejects a 90-credit purchase; a feasible selection
  can finish after the required fresh approval. Pending ambiguity cannot be
  erased by omission or used as a decline proof.
- Missing-field-only uncertainty blocks unsupported purchase and decline;
  independently established hard failures still participate in supported
  full-scope infeasibility.
- Complete supported enumeration permits cheapest/decline without a custom
  extension. A broad exhausted keyword query omitting a feasible synonymous
  product does not. Cover duplicate pages, caps, changed filters, old hits,
  overlapping items and real per-item basket proofs.
- Known inferior/tied any-best competitors need no membership question;
  better tie-breakers, lower final totals and unknown competitive costs remain
  relevant. Preserve stock, quantity, voucher and seller coupling.
- A 200-character message schema yields a valid concise question or explicit
  failure diagnostic, not silent loss of the recovery path.

Keep three families; no extra miner directory or baseline promotion is needed.
Implement shared sources, rebuild all three candidates, preserve frozen v1
bytes, enforce the strict 900,000-byte UTF-8 limit and rerun appropriate
regressions and delivery checks. These are approved next-update criteria,
not claims that the current artifacts have been changed or live-tested.
