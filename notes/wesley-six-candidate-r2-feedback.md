# Feedback to Wesley on the second six-candidate review

This feedback concerns review commit `7784411`, source/input checkpoint
`85eba17` and delivery `5447b8e`. The independent decisions and unchanged-script
replays are in [the assessment](wesley-six-candidate-r2-assessment.md). The
subsequent implementation is recorded separately in
[the repair record](six-candidate-r2-remediation.md). Your original reviews,
scripts and saved outputs are preserved.

The ordinary-reply regression, missed substantive conditions, initial multi
budget strictness, cost-acquisition loops and X1's contradictory revisions are
actionable findings. The qualifications below distinguish incorrect premises,
unsafe proposed remedies and claims that remain unresolved. They do not dismiss
the independently reproduced failures.

## Proposed remedies that require correction

| Review reference | Decision and reason | Required behavior |
| --- | --- | --- |
| Shared section 2.3(1): only consent/revision replies create obligations | **Rejected as a general rule.** A property reply or declared nested shopper event can contain another hard requirement. Both mixed controllers bought after `LED. Delivery this week is required.` when the scripted interpreter represented LED only. Question type does not remove source authority. | Account for substantive clauses on every authoritative shopper channel; separately bind answers, consent, changes and conditions. |
| Shared section 2.3(2): only explicit conditional cues create obligations | **Rejected as a completeness rule.** `Delivery this week is required.` and `Sure, go ahead. It must arrive by Friday.` contain real requirements without the proposed conditional introducers. The multi review itself supplies missed `make sure`, `assuming` and `should` cases. Adding a few more cue words cannot establish complete interpretation. | Use cues to detect a possible interpretation gap, with source-bound clause accounting and bounded clarification. Do not equate all remaining text with a requirement either. |
| Shared section 2.3(3): no obligation when current evidence satisfies it | **Accept current proof; reject forgetting the condition.** A new strict under-40 condition is still binding when today's total is 30. A later total of 45 must invalidate eligibility and consent. Stock satisfaction depends on exact SKU, aggregate quantity and fresh evidence. | Retain the represented condition and its dependencies. Current proof can avoid an unnecessary question, but later relevant changes reopen verification. |
| Shared section 2.3(6): fresh approval or an empty decoded condition list can clear pending content | **Rejected without exact scope.** Model output is not shopper authority. A generic later Yes does not withdraw an earlier arrival condition; an omitted `conditions` array does not establish that the actual source had none. Naming an arrival condition in an approval also does not prove delivery. | Allow verified representation, precise clarification, actual scoped relaxation/correction or explicit withdrawal. Keep fulfillment proof and purchase approval separate. |
| Shared section 2.3(5) and the broad harmless-reply examples | **Partially supported.** `It must be LED.` may simply answer the actual bulb question. `LED, but nothing too bright.` adds brightness content if it is not represented. `Sturdy`, `cheap`, `quickly` and `best option` can introduce unresolved facts, bounds or objectives. The previous version buying is not proof of correct fulfillment. | Cover pure politeness and genuine restatements without a withdrawal tax; retain or clarify substantive additions. Do not make every verbose example an unconditional buy test. |
| S0-N4: inherit product-level facts whenever the variant omits the same field | **Rejected without an actual shared-field guarantee.** A container named `facts`, common product knowledge, or the absence of a variant override proves no invariance in the supplied store. This would reopen the parent-to-SKU leakage defect. | Accept an affirmative grounded invariant declaration, including unambiguous case-insensitive field-name binding, while retaining exact source quotes and variant conflicts. Parent price/stock are not SKU evidence. |
| M0-N3/M1-N3: keep cart quotes after every mutation | **Partially supported.** Measured basket history is useful for finite exploration, but a quote for the actual cart may legitimately depend on that cart remaining unchanged. Removal cannot create an undeclared validity window or price lock. | Separate comparison measurements from current actionable payable evidence. Reuse only within actual scope/validity and refresh the selected checkout basket. Stop with a concrete proof limitation when reuse is unavailable. |
| M0-N4: read a reply from an obvious envelope | **Rejected as an authority shortcut.** Names such as `reply`, `turn` or `sent` do not authorize stripping other material fields. Independent declared reply/transport-metadata cases already finish; a material sibling remains blocking. | Unwrap only actual declared paths and transport metadata. An acknowledgement-only receipt is not a shopper answer. Bound unanswered retries by the original proposition. |
| X1-N4: combine membership and approval whenever an approval duty exists | **Partially supported.** A legal combined proposition can save a message. A duty requiring membership before insertion cannot be merged into purchase approval after obtaining a current-cart quote at an incompatible phase. Fixed wording and batch-answer scope also matter. | Combine only when actual tool contracts, duty dependencies and the exact proposal permit it; otherwise reserve the required separate messages. |
| S1-N5 and X1-N5: turn null containers into empty collections generally | **Rejected as a blanket repair.** Null may conceal an approval duty, hard condition or coverage omission. Ignoring source-bearing malformed data merely because an older version bought can reproduce unsafe omission. The mixed probe injects ten fields; not all are semantically optional. | Normalize genuinely absent optional envelopes under a documented protocol; perform bounded typed repair for required semantics and preserve unresolved evidence after exhaustion. |

## Findings whose premise or interpretation needs correction

| Review reference | Correction and evidence |
| --- | --- |
| S0-N5 capitalization; multi H7 duty quote casing | The single fixture changes the actual request to `Red widget` but retains nonverbatim `red widget`/`red` evidence quotes. Correcting those quotes while retaining a lowercase search query completes in both single implementations. The multi duty quote likewise differs from its actual source. These cases do not justify weakening literal provenance checks. See the [single controls](wesley-six-candidate-r2-assessment/single/independent-controls.json) and [multi controls](wesley-six-candidate-r2-assessment/multi/independent-controls.json). |
| S1-N2: the NOT evaluator itself inverts truth | S1 already stores atom truth and applies NOT separately. Its explicit operator wording is difficult, and a scripted intent answer can contradict the actual atomic question while the model returns only the prefix Boolean. The unsafe trace is real, but it does not prove a broken NOT evaluator. S0's whole-clause-to-atom mapping is a distinct confirmed defect. Plain proposition-bound questions and full-reply conflict handling are warranted; forcing success from every contradictory reply is not. See the [single decisions](wesley-six-candidate-r2-assessment/single.md). |
| M0-N5/M1-N5: a Sonnet pin stopping after two model calls is a defect | The two-dispatch episode cap, fixed-pin behavior and unknown-billing suppression are explicit standing policy. Do not add a third attempt or silently change the pinned model to make a task finish. A cap-exhausted diagnostic is appropriate. |
| M0-N6/M1-N5: an absent or unrelated decoded approval quote proves fabricated approval | The published Q11 case has an actual literal Yes to the exact fresh approval. That source establishes consent independently of an unused model quote. Actual No and unsupported nonliteral Yes controls remain blocked. Likewise a fresh exact shopper membership confirmation can independently establish membership after malformed model output; an `UNSAFE-BUY` label alone does not establish that the malformed value was accepted. See the [multi controls](wesley-six-candidate-r2-assessment/multi/independent-controls.json). |
| X1-N5: there is no pre-call remaining-time check | The ninth call at t=240 is already configured with timeout 22 seconds, preserving the eight-second reserve before the 270-second deadline. The published fake advances by 30 regardless of that timeout. A timeout-respecting twin stops safely at t=262; nine 30-second calls cannot finish inside that budget. Fewer calls can help, but removing deadline checks or dispatching late is not a repair. See the [mixed independent traces](wesley-six-candidate-r2-assessment/mixed/independent-checks.json). |
| Multi oracle `OK-NONE` described as objective-free successful results | In the published oracle, `OK-NONE` means no feasible basket exists. Our 120-seed replay gives 103 OPT and 17 OK-NONE per implementation at each source/artifact target. Do not count those 17 as completed objective-free purchases. |
| Single Q09/Q09-derived printed BUY outcomes | A printed last-called order is not necessarily an accepted purchase. S1's generic-error trace remains `finished:false` and uncertain; it establishes an attempted order, not a successful or repeated purchase. The declared-refusal fixture also leaves rejected stock unchanged, so it is not the physical-stockout recovery control. A corrected stockout/refusal world recovers to the alternative in both implementations. |
| Single R09 one-unit positive | Its original handler reads the omitted `quantity` argument after setting `finished=True`; the printed BUY conceals a handler error. A contract-correct quantity-less schema/handler completes in four steps for both implementations. This validates the capability without treating the flawed handler as clean success. |
| Hidden-need misses described as lost hard requirements | If the shopper never supplied the sugar/Wi-Fi requirement, the trace demonstrates a discovery/ranking limitation, not deletion of a received instruction. Improve observed-field questions against the current decision frontier; a finite budget cannot guarantee every unspoken need. Do not install product-to-property lookup tables or infer the latent answer from inventory. |

## Claims that remain unresolved or unmeasured

- The exact reported 25-message M0 compound-response failure depends on an
  unpublished P22.B fixture. Minimal undeclared controls stop boundedly and
  declared controls complete. This does not disprove every possible repetition
  bug; it means that exact claim is not reproduced by the supplied evidence.
- The missing round-six scripts' precise scale, fuzz, routing and timing totals
  remain attributed observations. The committed round-seven cases and our own
  controls are the independently reproducible evidence.
- A finite synthetic natural-reply corpus is not a recording of the deployed
  shopper distribution. It does not establish live failure frequency, recall,
  latency, model cost, a universal ranking of the six candidates or race score.
- Static 15-pair separation and the rounded 4.4% archive containment maximum
  reproduce local scripts. They do not certify server originality acceptance.

## Feedback requested for future reviews

For each claim, retain the exact reviewed hash, supplied contract, full actual
shopper reply, model proposal, dispatched actions and final business effect.
Separate an attempted order, a confirmed order and an effect-unknown result.
Pair a suspected failure with a valid positive and the smallest truthful
counterexample. Report whether a malformed proposal was accepted or whether a
later independent shopper confirmation legitimately established the fact.

The implementation and new passing repair gates belong in the repair record;
the assessment's intentional defect demonstrations remain historical evidence.
Restatement credit must follow the actual eligibility formula: a positive atom
under NOT or an optional OR branch is not an entailed positive requirement. Its
presence in a model's flat predicate table cannot clear a new mandatory clause.
Likewise, an existing `one_of(red, blue)` condition does not already represent
the stronger `red only` condition. A committed tuple with the wrong `eq`/`ne`
polarity cannot provide coverage merely because it repeats the same value.
This document is prepared feedback only and was not sent through an external
messaging service.
