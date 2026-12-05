# Independent sixth-review assessment: MIXED

## Decision and scope

The new completion failures are confirmed in both MIXED implementations. The fifth repair improved its published development corpus but left model-interpreted permission and optional answers behind positive lexical productions. Adding the round-12 words to those productions would repeat that limitation. The settled direction is broader model-led, question-bound semantic ownership, with explicit uncertainty, independently accounted clauses and unchanged authority/cost/procedure gates. This is an assessment and implementation plan; no agent has been changed here.

The assessment starts at `ad1bc90abf92de1a95741a5de8f855a69c98a226`, reviewing delivery `6a2e845`, source checkpoint `947c82f` and committed build inputs `e78fa25`. Source and generated artifact bytes match their current inventory:

| Candidate | Identity | Bytes | SHA-256 |
|---|---|---:|---|
| X0: `implementations/mixed_adaptive/agent.py` and `miners/03_mixed_adaptive/agent.py` | `mixed_adaptive.orchestrator.v8` | 435,638 | `cb544d28cd1d95cd20b6b543353ac2ef39ce4780eaadd5d52a73ab57ac26155c` |
| X1: `implementations/mixed_adaptive/alternate.py` and `miners/03_mixed_adaptive/agent_v1.py` | `mixed_adaptive.transaction_workflow.v6` | 158,118 | `f102a3d84d7dedfa467c2b868588b602aecf8ef1ece24dd4b4abbfd4d652f781` |

The original [review](../../miners/03_mixed_adaptive/REVIEW_Wesley_six_candidates_r6.md), [feedback reply](../wesley-six-candidate-r5-feedback-reply.md), round-12 corpus, probes and saved results remain unchanged. No source, generated artifact, test, builder, standing instruction, prior assessment, manifest, frozen baseline, preserved control or winner was edited. No build, commit, live inference, network evaluation, external message or archived-winner execution was performed.

## Finding decisions

| Claim or proposal | Decision | Evidence and qualification |
|---|---|---|
| Current typed approvals buy only 2/12 in each MIXED controller | **Confirmed** | All 184 published round-12 artifact rows match independent replay; the full matrix reproduces the same outcomes on source. The two successful approvals use one question. The ten failures cannot be explained by missing current-protocol metadata or an impossible product. |
| Fresh LED answers buy 2/4 and no-preference answers buy 0/4 | **Confirmed** | Both typed and legacy modes give those results in both controllers. `LED, definitely.` and `Let's go LED.` stall; `An LED please.` and `I'd like LED.` buy L02. All four new optional indifference answers stall despite a valid optional-field world. |
| X0 asks to withdraw `Count me in`; X1 stops after its first answer | **Confirmed** | The actual entrypoint traces preserve those questions and steps. Failure is safe stopping or false-condition handling, not a wrong purchase. |
| X0's grammar recognizes 13/13 bases and 1/13 minimal variants | **Confirmed as a helper-only claim** | Independent direct helper calls reproduce 13/13 and 1/13 on source and artifact. This is not a purchase-success or live-language accuracy rate. The original helper probe covers X0, M0 and M1, not X1. |
| The minimal-pair issue also reaches actual MIXED execution | **Independently confirmed for both controllers** | New actual-entrypoint runs get approvals 6/6 to 1/6 and optional indifference 5/5 to 0/5 for bases versus variants. Refusal bases commit 2/2 negative decisions; the variants commit 0/2 while remaining safely unpurchased. This extends the published helper evidence without conflating unrecognized refusal with unsafe acceptance. |
| The previous corpus is fixed, including every raw LED row | **Supported with the accepted strength qualification** | Existing fifth-repair source tests still pass 220/220. The old conditional LED phrase is not a compulsory hard-rule case: safe unresolved handling of a falsely hardened decode is intentional. Three unambiguous old LED answers and the four old no-preference answers are the relevant positive completion controls. |
| Independent requirements, tested rejections and money remain safe | **Confirmed for exercised cases** | Twelve requirements under each of three label modes block; six rejections do not buy; six inclusive and four strict monetary boundary phrases give the expected outcomes. Additional opaque-tail, wrong-binding and mandatory-consent controls remain safe. No universal safety conclusion follows. |
| Use the typed model decision and keep deterministic conflict vetoes | **Direction accepted; stronger contract and risk qualification required** | The model should supply semantic interpretation of paraphrases in the existing call, rather than need a positive phrase production first. Wesley explicitly includes nominal/imperative content in his proposed veto; it would be unfair to describe his proposal as ignoring accessory requirements. Nevertheless, a model label, exact span and absence of detected conflict are not proof that all text is harmless. The design must retain unknowns, clause ownership and adversarial fake-complete-record controls. |
| Add cheap paraphrase stress tests | **Accepted with semantic preconditions** | Add filler, clause-order and synonym variations whose meaning is unchanged in the actual question scope. Do not blindly demand invariance where a substitution changes negation, modality, conditions, quantity, unit or referent. Published-corpus pass rates remain development evidence. |
| Keep X0 as the primary development line | **Continuity accepted; live ranking unmeasured** | Wesley's recommendation does not require discarding X1 or establish race superiority. Repair both independent implementations and retain the requested six-slot arrangement. |

The review's description of slotted productions is accurate. The previous repair introduced useful source ownership/journal records and polarity checks, but those records are populated only after local recognition succeeds. They do not themselves allow the model's broader semantic interpretation to drive the decision. The new failures justify changing that decision boundary. They do not establish author intent to overfit or a universal failure outside the shown samples.

## Reproduction and counts

[assess_entrypoints.py](mixed/assess_entrypoints.py) imports the existing current-protocol adapter as a library and extracts the published minimal-pair data with `ast.literal_eval`. It does not execute the historical round-12 writers. Actual `agent_main` calls receive scripted inference and tools. Exact runtime-authored source/action/proposition records are copied without changing shopper text; property responses retain null propositions.

[entrypoint-results.json](mixed/entrypoint-results.json) contains **576 episodes: 288 source and 288 artifact**, with zero escaped exceptions and equal paired outcomes. These comprise 368 published-case episodes, 104 controls and 104 additional actual-entrypoint minimal-pair episodes. [analysis.json](mixed/analysis.json) binds the result and matches all **184 published artifact rows** on purchase, steps and error.

Per controller, per target type:

| Group | Current typed protocol | Legacy mode |
|---|---:|---:|
| Twelve round-12 approvals | 2/12 buy directly | 0/12 buy |
| Four round-12 LED answers | 2/4 buy | 2/4 buy |
| Four round-12 no-preference answers | 0/4 buy | 0/4 buy |

The typed successes are `OK, that one's fine, go ahead.` and `Yes, please get that for me.`, each with one question. For example, `Count me in.` has the correct current metadata but X0 asks an unresolved-condition withdrawal question and X1 leaves the reply pending. No new decoded requirement explains these failures.

The remaining matrix cases, per controller and target, include 36 independently labelled requirements, six rejections, ten money boundaries, four successful canonical/formal permission controls, three successful property controls, ten opaque-tail/mislabel cases, three source/action/proposition corruption cases, three optional-indifference-as-mandatory-consent cases and two formal refusals. All asserted safety/boundary outcomes pass. `This reassures me profoundly.` is also retained as exploratory discourse; it is not counted as unambiguous purchase permission.

[helper-pairs.json](mixed/helper-pairs.json) records **52 direct X0 helper calls**, 26 per target. Each target reproduces 13/13 bases and 1/13 variants. The only recognized variant is `Sure, I'm happy with that one.`. Helper outcomes alone do not account for runtime recovery, independent source ledgers or terminal gates, so actual entrypoint tests are reported separately:

| Minimal-pair act | Bases, each controller and target | Variants, each controller and target |
|---|---:|---:|
| Six approvals | 6/6 buy | 1/6 buy |
| Five optional indifference replies | 5/5 buy | 0/5 buy |
| Two refusals | 2/2 commit refusal; 0 buy | 0/2 commit refusal; 0 buy |

For refusal, a safe nonpurchase is not enough to claim successful interpretation or alternative recovery. These runs inspect actual `reply_interpretations`/`response_commitments`; the variant negative acts are not committed. The result supports a completion defect while preserving the safety distinction.

The unchanged existing fifth-repair test module also passes **220 tests in 26.70 seconds**, with `ORO_PARITY_ARTIFACTS=0`. Fresh stdout, stderr and JUnit output are under this assessment directory. This is a focused regression gate, not a fresh 5,924-case artifact run. [commands.md](mixed/commands.md) records all invocations; prior full-suite evidence remains historical.

### Fixture and protocol qualifications

The published R12 adapter uses the current typed fields, exact source/action and copied runtime proposition with complete source ranges. Its stale module docstring mentions X0 v7/X1 v5, but its actual paths and authenticated inventory exercise v8/v6. The docstring is a bookkeeping typo, not a reason to reject the demonstrated failures. No correction was made to its original bytes.

The X1 no-preference catalog filter is correctly adjusted by the existing adapter. Canonical no-preference buys L01, so its fresh no-preference failures are real source-accounting defects. The new four LED replies have no explicit optional condition, unlike the excluded old `if you can` example. The interpretation of the excluded phrase's strength remains uncertain; do not make a hard constraint mandatory merely to make a fixture buy.

These are synthetic CartWorld/optional-property worlds with scripted model outputs. They demonstrate reachable runtime behavior, not live model interpretation accuracy, race scores, store-wide semantic coverage or server acceptance.

## Actual implementation causes

**X0.** [compile_reply_interpretations](../../implementations/mixed_adaptive/agent.py#L3200) validates exact provenance and coverage, then [semantic_permission](../../implementations/mixed_adaptive/agent.py#L3079) runs each part through [_bound_speech_act](../../implementations/mixed_adaptive/agent.py#L170) or a restricted formal-consent fallback. An unfamiliar ordinary expression still has no owner even when the typed `accept` decision is correct and bound to the exact proposal. Ownership records therefore describe locally recognized acts; they do not supply a separate model-led interpretation. Failed accounting reaches [condition_recovery](../../implementations/mixed_adaptive/agent.py#L3041). [plain_reply_recovery](../../implementations/mixed_adaptive/agent.py#L3246) also requires a recognized outline, limiting useful ambiguity recovery.

Optional field answers go through [property_reply_accounted](../../implementations/mixed_adaptive/agent.py#L3157) and [_property_disposition](../../implementations/mixed_adaptive/agent.py#L156). Committed values and dispositions already exist, but unrecognized emphasis, paraphrase or context remains material. A typed `no_preference` part does not change that local positive-recognition requirement. `LED, definitely.` illustrates segmentation of an emphasis word into an unowned fragment; it is not a missing or unknown LED value.

**X1.** [response_meaning](../../implementations/mixed_adaptive/alternate.py#L1500) calls [transaction_act](../../implementations/mixed_adaptive/alternate.py#L109), its outline and a restricted semantic-act fallback before [commit_responses](../../implementations/mixed_adaptive/alternate.py#L1543) can journal a vote. [reconcile_sources](../../implementations/mixed_adaptive/alternate.py#L1307) retains unowned text. [optional_property_response](../../implementations/mixed_adaptive/alternate.py#L1402) and [property_indifference](../../implementations/mixed_adaptive/alternate.py#L1378) have analogous positive productions. [response_recovery](../../implementations/mixed_adaptive/alternate.py#L1579) does not repair meaning it cannot first recognize. X1 uses a different engine and reducer, but the decision limitation is shared.

## Settled design direction for the next implementation

This plan changes semantic ownership, not model roles, thinking policy, the number of miners or the requirement to keep independent controller algorithms. It is not implemented by adding `glad`, `grab`, `picky` and `at all` to the current productions.

1. **Make the existing interpreter call supply the semantic decision and its scope.** Reuse `reply_interpretations.parts` and `responses.pieces` for explicit accept/reject/unknown acts, property answer/no-preference, explanation, committed change, independent obligation and unresolved material. Associate each with its literal source range and the actual runtime-authored question/proposition. Retain the existing typed decision as the interpretation input; add structured ownership details where necessary instead of demanding that every paraphrase fit the legacy speech grammar first. Useful same-call witness fields identify the answered proposition, normalized act/object, conditional versus unconditional status, referenced property decision, explained clause and unresolved spans. Missing or contradictory meaning remains unknown.
2. **Compile semantic consistency, without calling it semantic proof.** Exact spans, complete nonoverlapping coverage, exact delivered action, current item/quantity/payable/unit/revision/phase/stamp and agreement with committed decisions remain deterministic gates. Check clause-level ownership and all independent source segments; a whole-source acceptance cannot absorb an accessory or separate condition merely by quoting it. Positive legacy productions can remain fast compatibility/diagnostic paths and deterministic checks can veto actual conflicts. They must not be a second closed vocabulary that every otherwise valid typed act must satisfy.
3. **Treat witnesses as fallible model claims.** An empty residual array, `complete:true` flag or second classification emitted in the same call is not independent verification. Provenance cannot certify semantic truth. Test fabricated complete records, dishonest whole-source act/context labels, omitted independent clauses and contradictory property/strength witnesses. Keep explicit uncertainty and targeted clarification when the runtime finds inconsistent meaning, substantive unowned text or unresolved scope. Do not use the lack of detected veto words as the sole reason to clear a source or promise universal safety from a finite detector.
4. **Separate property disposition, explanation and authority.** A property witness must refer to the actual asked item/field and, where applicable, the committed source-backed predicate/value/unit/operator/strength. Optional no-preference removes no previous hard condition and grants no membership or purchase permission. A rationale explains the shopper's choice without adding product evidence. A conditional preference stays soft or unresolved; an inaccurate hard decode is rejected. Wrong field/item, independent nominal or imperative content and negative-clause union remain separately accounted.
5. **Use bounded recovery for actual ambiguity.** Replace the assumption that an unfamiliar reply is a condition to withdraw with a targeted question about its unresolved meaning. Bind the recovery to the original source, exact proposition, revisions and preserved act. A confirmation of a saved refusal must remain a refusal; a new approval for a different cart must be fresh. A generic later Yes cannot erase an independent condition. Only an explicit, precisely scoped clarification/revision may resolve it. Permit at most one recovery attempt for the unchanged issue under actual question/step/finishing reserves; otherwise retain uncertainty and stop safely. Do not consume required approval resources to repeatedly repair harmless optional discourse.

**X0 implementation package.** In the orchestrator, revise the compiler/handoff between `compile_reply_interpretations`, `semantic_permission`, optional property accounting and `account_shopper_statements`. Build the ownership ledger from the current interpreter's scoped roles, retain conflict checks, and commit only a complete consistent source decision. Keep engine procedure completion and current basket evidence as separate final gates. Add a distinct bounded meaning-recovery record so unknown speech is not automatically routed through condition withdrawal.

**X1 implementation package.** In the workflow, revise `response_meaning`/`commit_responses` and staged document reconciliation independently. Store model-interpreted act/role, ownership and unknown state in the workflow journal, compile them against the delivered call and existing basket/membership stamps, and retain every independent source decision. Extend null-proposition property accounting through the workflow's actual property results, not a fabricated transaction vote. Keep atomic reduction, negative decisions and the current soft-add scope guards intact.

These packages deliberately use the model for natural-language interpretation while keeping runtime authority checks deterministic. They do not make the interpreter infallible. The design review and adversarial tests must state that tradeoff and its practical limits rather than claim that a same-call witness proves its own correctness.

## Acceptance, conflicts and preservation

Add actual-entrypoint contracts for the new current-protocol approvals/refusals and optional answers, plus semantically stable paraphrase transformations, clause order and scope changes. Record direct completion and message counts. Test honest, omitted, dishonest and fake-complete ownership records; include opaque/nominal/imperative siblings, wrong fields and product referents, conditional language, negative facts, no-preference versus mandatory consent, conflicting decisions, source/action/proposition/cost/quantity/revision/phase changes and unchanged-issue recovery bounds.

Preserve all successful old contracts and monetary, cart, stockout, ordered fallback, NOT/OR, shared-SKU allocation, cost, reapproval and exact procedure-wording gates. Retain the six requested filenames, original frozen baseline identities and separate algorithms; no primary promotion or alternative removal follows from this assessment. Approved OpenRouter models, assigned roles, non-thinking controls, actual dispatch caps, billing suppression, deadlines and strict UTF-8 size below 900,000 bytes remain unchanged.

Source-focused gates must precede committed-input builds and a new whole generated-artifact suite during a later authorized implementation. All review/probe/output/manifest/baseline/control bytes remain protected. The published round-12 corpus is now development evidence. A future independent unseen corpus must stay uninspected until exact repaired bytes are frozen. No finite corpus or paraphrase stress suite establishes universal semantics, live performance or submission acceptance.
