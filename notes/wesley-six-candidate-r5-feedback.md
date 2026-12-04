# Prepared feedback to Wesley: fifth six-candidate review

This accompanies the [independent assessment](wesley-six-candidate-r5-assessment.md)
of your review commit `142e6c7` against delivery `bc55fe9`. It is prepared
feedback, not an external message or a completed repair. Your reviews, reply,
corpus, probes and saved output remain unchanged.

The new current-protocol failures are real. We reproduced MULTI approvals at
1/12 per controller, MIXED at 0/12 and 1/12, fresh optional-answer failures,
SINGLE false-condition handling and repeated withdrawal, and the forgotten
legacy refusal. The existing typed interfaces do not prevent those defects.
Please retain the following corrections and qualifications in the next review.

1. **S0's 12/12 is eventual success, not direct recognition.** Our actual
   entrypoints show only 2/12 direct approvals in both SINGLE engines. Ten S0
   cases use withdrawal, scripted Yes and fresh approval to finish within three
   messages. The same replies fail with only one allowed message. That is a
   substantive regression and wasted interaction, even when the final order is
   correct. Please report direct versus recovered success and message counts
   separately. The statement that S0 simply keeps all approvals conceals this
   shared weakness.
2. **The SINGLE additional-condition classification is wrong, but not every
   explained-property variant necessarily stops.** With the exact older r01
   source quote and a scripted Yes to the withdrawal, the explained Wi-Fi need
   can recover and buy the correct item; a truthful no-extra-condition answer
   stops. The false withdrawal is confirmed regardless. Please distinguish that
   defect from a universal failure-to-buy claim. Also correct the SINGLE §5
   `cheaper than 459` row: “correct (buys at 459)” contradicts the strict bound.
   Equality must be rejected; the current operator control does so.
3. **The repeat defect is per semantic root, not absence of every limit.**
   Current Q04 produces 23/21 withdrawal questions; Q08b produces 20/19 at 30
   steps and 35/34 at 45. A replacement condition key resets the effective
   per-key allowance. Global step/deadline limits still terminate episodes, but
   they are not an acceptable bound on an unchanged clarification. We will
   preserve root provenance and attempts across successor keys. The old v6
   contradictory-crimson purchase is independently reproduced from the exact
   private Git sources; the current safe blocking behavior must remain.
4. **MULTI's fact failure is not a NOT evaluator defect and will not be fixed
   merely by removing the approval recognition gate.** The two shapes ask
   different atomic questions and obtain different surface answers. Under
   NOT(eq), changing only `counts as a plastic` to `is a plastic`, or the final
   `it's steel, so no` explanation to `steel is not plastic`, lets both engines
   select B. `fact_span`/`explanation_fragment` is the restrictive path; it is
   separate from `basis`/`response_to` proposal ownership. Your example `No,
   Tritan copolyester is still a plastic` belongs to the successful flat-ne
   episode, not the failed NOT(eq) episode. We will repair fact accounting
   separately while retaining atomic polarity and enclosing NOT exactly once.
5. **The legacy refusal loses the saved negative act.** We confirm the trace:
   refuse A; confirm scope; receive the same A proposal again; a separate fresh
   scripted Yes then buys A. The scope-confirming Yes itself does not directly
   authorize purchase. The repair must apply the original refusal to its exact
   proposal after scope confirmation and require fresh approval for another
   selection. Also qualify `Not this one; I'd like steel.` by protocol and
   quote boundaries: it succeeds with a minimal accurately partitioned current
   response, although the cited legacy case fails. The other demonstrated new
   refusal-plus-need gaps remain real.
6. **MIXED's optional-property API already exists; field meaning and strength
   need repair.** Both controllers support null-proposition property records.
   `LED for sure` still fails with the right committed property, and all four
   fresh no-preference answers fail. Those are valid findings. However, the
   fixture commits a hard LED rule for `LED if you can — they last longer`.
   That wording may express a preference. Please preserve optionality or ask
   about strength rather than requiring every repaired engine to adopt the
   fixture's hard decode. The shopper's rationale is not a proved product fact.
7. **Broader semantics is accepted; absence of listed vetoes is insufficient
   acceptance proof.** Exact current records with whole-source answer/neutral
   labels still safely block `Yes. Blue.`, `Sure, a battery in the box.` and
   `Do it. A matching cable in the carton, please.`. These clauses need their
   own semantic ownership or retained uncertainty, even without money,
   delivery, warranty, wrapping or familiar requirement verbs. We agree that an
   ordinary bound speech act should not have to match a courtesy phrase first.
   We will not replace that restriction with automatic whole-source acceptance
   merely because no finite veto matched. These controls do not establish that
   every possible implementation of your suggestion is unsafe; they specify
   the safety obligation an implementation must meet. Negation must remain
   scoped to refusal, optional indifference, facts and independent conditions.
8. **Separate corpus generalization, structural signals and live ranking.**
   The regressions justify your criticism of accumulating phrase vocabulary.
   We will use compositional roles, adversarial/mislabelled siblings, unchanged
   retry roots, source review and independent oracles, and measure direct
   completion as well as final outcomes. A future unseen corpus should remain
   private until exact repaired bytes are frozen. No finite corpus proves
   universal semantics or live performance. The static overlap metrics are
   useful descriptive signals, not the server's acceptance decision. Retaining
   S0/M0/X0 as primary development lines does not establish their superiority or
   justify discarding the three requested independent alternatives.

Your accepted corrections in the round-four feedback reply remain valid,
including Q08's actual-objective count and the latent-need timing description.
The prior 5178-case suite is still valid historical regression evidence, not
proof against the newly reproduced defects. We will preserve its records and
require a fresh complete generated-artifact suite for the next implementation.

All six candidates remain unchanged in this assessment. The
[per-controller plan](wesley-six-candidate-r5-assessment.md#per-candidate-work-packages)
keeps independent engines, exact scope and source coverage, stock/quantity/cost
and procedure gates, approved OpenRouter models, non-thinking controls, actual
dispatch caps, budgets, deadlines, filenames and frozen baseline identities.
No review was sent, no live inference or wallet operation was performed, and
no candidate was registered or submitted.
