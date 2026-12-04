# Independent assessment of Wesley's fifth SINGLE review

Status: assessment and settled repair plan only. No current miner, generated
artifact, old test, review, probe or control was changed for this assessment.
The reviewed delivery is `bc55fe9`; repository assessment HEAD is
`142e6c7d18790192dd7b8545d4a7b5b4013d194d`.

## Exact targets and method

| Target | Implementation | UTF-8 bytes | SHA-256 |
|---|---|---:|---|
| S0 `miners/01_single_precision/agent.py` and its source | `single_precision.verification_fsm.v7` | 270949 | `539bd4103cd2135309d2fd9c15b9419e375e1a6da00911f0a75edba3885fb270` |
| S1 `miners/01_single_precision/agent_v1.py` and its source | `single_precision.obligation_graph.v5` | 192223 | `1830dbe93e9a0ec60554302f911257d5ce5141dc6b1dfeeb78493fae58302988` |

Inputs were [the family review](../../miners/01_single_precision/REVIEW_Wesley_six_candidates_r5.md),
[Wesley's reply](../wesley-six-candidate-r4-feedback-reply.md), their published
round-11 and prior fixtures, the actual current sources and the actual tool
schemas. The harness replaces `ProxyClient` with a deterministic local fake;
the agent still enters through its real `run_episode` and submits its own
actions. Scripted interpretation is a test precondition, not evidence about a
live model's extraction accuracy.

New evidence:

- [assess_entrypoints.py](single/assess_entrypoints.py),
  [entrypoints.json](single/entrypoints.json),
  [entrypoints.out](single/entrypoints.out): 232 current actual-entrypoint
  episodes, complete action/message/event traces and source hashes.
- [assess_legacy_controls.py](single/assess_legacy_controls.py),
  [legacy-controls.json](single/legacy-controls.json),
  [legacy-controls.out](single/legacy-controls.out): 16 exact prior-style need
  and NOT controls, including read-only prior implementation blobs from
  `06c1461`. Those are our previous miners, not archived winner agents.
- Unmodified published scripts rerun with stdout saved separately:
  [R11-S1](single/r11-s1-rerun.out),
  [R11-S2](single/r11-s2-rerun.out),
  [R11-S4](single/r11-s4-rerun.out).

These are diagnostic episodes with deliberately both successful and failing
outcomes, not a passing test-suite total, race result or submission guarantee.
The R11-S4 fixture uses a synthetic catalog under public TF6-shaped tools; it
does not replay the full original public episode. The property declaration
import used by the new runner is explicitly documented in its source; its
helper's extra printed controls are saved in
[property-import-controls.out](single/property-import-controls.out).

## Decisions on each SINGLE finding

| Finding | Decision | Evidence and qualification |
|---|---|---|
| S0-B1 / S1-B1, previously omitted personal needs | Confirmed fixed on the published cases | All 12 R11 requirements block, in legacy, ideal and dishonest-neutral modes, in both candidates. The reviewed R10 `I also need...` case also blocks. This is coverage, not a proof of complete natural-language requirement safety. |
| S0-B2 / S1-B2, strict price operator | Confirmed fixed on the published boundary cases | Both current miners satisfy all 20 R11 phrase/price rows. Equality is allowed for inclusive phrases, excluded for strict phrases. Do not weaken this parser while changing reply ownership. |
| S0-C1, ordinary approval becomes an additional condition | Confirmed | The repeated `Yes, please go ahead with the purchase.` fixture stops under a three-message budget in both candidates. Its harmless action tail becomes a pending condition. Correct source labels do not help. |
| S0-C1, explained property answers | Confirmed false-condition classification; partially supported blanket stop claim | The exact prior short need buys `r03` in two messages. Adding `The old one kept dropping out.` creates a withdrawal. If the shopper says `Yes.` to withdrawal, both still buy `r03` in three messages. If the shopper truthfully says `No, there's nothing else.`, they stop. The published held-out explained answer stops even with correct labels. |
| S0-C2, repeated unchanged withdrawal | Confirmed | Q04 produces 23 S0 and 21 S1 withdrawal messages under 30 steps. Q08b produces 20 and 19; raising steps to 45 raises these to 35 and 34. This is a missing independent repetition bound, not a literally unbounded run: step/message/deadline limits still exist. |
| S1-C1, held-out approval purchase 2/12 | Confirmed | All three model modes produce two purchases and ten safe unfinished episodes. The typed ideal labels do not repair the missing ownership. |
| S1-C2, same approval/explanation and repeat failures | Confirmed, with the same qualifications as S0-C1/C2 | Separate source implementations have the same externally visible false-condition behavior and key-churn flaw. They require separate repairs, not a copied engine. |
| Q04 correction concerning the previous delivery | Confirmed | At `06c1461`, both previous SINGLE implementations buy forbidden crimson for both atom quote variants. Current v7/v5 never buy crimson in the same fixture; they loop. Preserve that safety improvement. |
| M6 timing concern | Unresolved as a new performance finding; prior trade-off unchanged | This review supplies no new measurement that turns a not-yet-received latent need into an ignored received instruction. Existing timing and finishing reserves must remain. |
| Prefer S0 temporarily | Partially supported | It completes more of this scripted three-message corpus. That does not establish a general live-score lead. Keep and repair both requested candidates rather than retire S1. |
| Accept any neutral/answer clause unless a known deterministic veto fires | Rejected as a sufficient safety rule; accepted direction of removing phrase enumeration | A source-aligned label proves provenance, not correct disposition. Arbitrary new requirements can have no listed verb, noun or money token. Unknown material still needs an owner or must remain pending. A typed bound semantic path should broaden ownership without converting lack of a known veto into permission. |

## Corrections Wesley should make to the interpretation of his results

The review's S0 **12/12** is eventual completion, not twelve fresh approvals
accepted directly. In each mode only **2/12** buy after the first message.
The other ten receive a withdrawal question, a terse `Yes.` to withdraw the
invented condition, and a fresh approval. The three-message shopper permits
this detour. S0 and S1 each buy **2/12** when the same ideal-labelled corpus has
a one-message limit. The repair therefore belongs in both candidates; merely
retaining S0 does not fix approval liveness.

Similarly, both current candidates eventually buy `w2` for all six rejection
sentences in every mode, but five of six include unnecessary withdrawal
messages. Safe rejection of `w1` is demonstrated. Efficient refusal handling
and initial acceptance of the semantic act are different questions.

The review's section 5 row `cheaper than 459 ... correct (buys at 459)` is
incorrect wording. Its own saved R10 rerun rejects 459 and buys 458 for that
strict phrase. The R11 strict rows likewise exclude equality. Buying at the
strict bound is not the correct acceptance criterion.

The explained-need failure must be described as unnecessary condition creation
and budget consumption, not an unconditional inability to buy. The prior
fixture explicitly answers `Yes.` to the withdrawal, and the saved R01 rerun
and the new exact prior-style control both finish. A truthful refusal to
withdraw something that was never a condition exposes the failure much more
directly. The held-out property fixture supplies that refusal and then also
uses a difficult final approval; it contains more than one liveness trigger.

## Source causes

### S0: source ownership is still positively gated by a small grammar

In [agent.py](../../implementations/single_precision/agent.py#L2380),
`residual_conditions` first accounts committed scalar changes, represented
requirements and mandatory price/stock gates. For an otherwise unowned clause,
it calls `material_clause`, checks semantic condition spans, then requires
`speech_clause_owner`. A local variable named `neutral` is calculated from
`source_clauses` near line 2507 and is never consumed. Even a correctly aligned
neutral disposition therefore does not account for an unfamiliar explanation.

`bound_purchase_act` near line 2201 recognises complete token sequences such as
`go ahead` and `place the order`. It does not own the harmless longer act
`please go ahead with the purchase`. `speech_clause_owner` near line 2214 also
uses finite evaluation and historical-context shapes. `The old one kept...`
does not have an accepted personal subject; `our old router can't keep up`
does not have an accepted past predicate. Their source labels are irrelevant
at the final ownership decision. The direct two-of-twelve result is consistent
with this reachable code path.

A separate cropped-scalar diagnostic in the new runner intentionally quotes
only `Wi-Fi 6` in a longer source assertion. It demonstrates an additional
ownership edge, not the exact old R01 extractor: `really` remains outside the
scalar role grammar, whereas the old fixture's longer quote can supply
retained-restatement credit. Do not conflate this diagnostic with an unchanged
short-need regression. In the exact old fixture, the short need passes.

### S1: graph proof nodes have the same restrictive discharge condition

In [alternate.py](../../implementations/single_precision/alternate.py#L1830),
`omitted_conditions` retains every clause that has no scalar witness,
entailed-restatement witness, numeric witness or `speech_proof` edge.
Correct neutral `source_clauses` do not create an edge. `proposed_action_owner`
near line 1650 and `speech_proof` near line 1673 therefore reproduce S0's
closed act/context shapes despite the independent graph algorithm.

After the invented condition is explicitly withdrawn, S1 can also stop because
`recover` requires `can_probe`, which reserves an extra optional-question slot
before it unlocks a pending approval duty. In the published three-message
fixture two slots have already been spent, and the recovery cannot reach the
last fresh approval despite one legal message remaining. Removing the bogus
condition is the first fix; mandatory duty recovery should also be assessed
against its actual completion reserve rather than an optional-probe reserve.
Do not globally relax `can_probe` or waive a required fresh approval.

### Both: a pending-key bound is not a condition-root bound

S0's `recover_pending` near line 3067 marks an individual pending record
`retried=True`. Its call to `reply` can add `condition:<new step>` from the same
unchanged answer. The next record is new and has no retry mark.

S1's `recover` near line 2295 already counts both a pending key and
`root:<root>`. But the `ask` path near line 2035 creates a new
`condition:<step>` without retaining the root of the condition being clarified.
That fresh key becomes its own root, bypassing the intended one-follow-up
bound. The 30-to-45-step experiment demonstrates that both controllers consume
the additional allowance on the same unresolved content.

Q04 also demonstrates why a loop repair must retain fact safety. A bare leading
`No` cannot override an explicit affirmative equality explanation. The current
recognisers understand some exact atomic equality forms, but `basically red`
does not get a verified fact owner. Stopping is safer than accepting a false
atomic vote and applying NOT to buy the excluded variant. The next repair may
resolve a genuinely supported atomic relation or skip a local unknown, but
must not restore the former crimson purchase merely to finish the fixture.

## Settled implementation plan

1. **S0: broaden verified clause ownership within the verification FSM.**
   Keep the source-span ledger, committed scalar ownership, exact procedure
   stamp and independent-condition gates. Let a source-aligned typed speech
   act supply an owner when it is tied to the actual question and proposal,
   including the act's polarity, object, current item/SKU/quantity/payable/unit
   and revision. Treat deictic purchase commands as that act, without adding
   full sentence lists. A neutral explanatory clause needs an explicit context
   relation to the answered question/change and source coverage of its own
   content; it is not purchase permission and cannot own a sibling directive.
   Incomplete or contradictory ownership stays pending. Existing imperative,
   nominal, monetary and negation checks remain independent omission alarms.
2. **S1: create equivalent local proof edges inside its obligation graph.**
   Give each clause its own typed speech/context/scalar/requirement node with
   a valid bound parent; validate quoted occurrence and proposition before
   adding its edge. Do not call or copy the FSM or use another controller's
   prompt. A property change can discharge only its own scalar node; an
   explanation can discharge only its context node. Missing, dishonest or
   wrong-scope labels never turn an unowned required object into a graph fact.
   Revisit mandatory duty recovery's optional-reserve coupling as a narrow
   independent state-machine change with explicit remaining-step/message tests.
3. **Both: preserve one origin across recovery descendants.**
   Allocate an obligation-root identity at the first unresolved shopper clause
   using its actual source, question/proposal scope and relevant request
   revision. Carry that root through nested recovery answers and new pending
   keys. Allow at most one clarification/re-ask for unchanged material under
   that root. Punctuation, quote cropping, a new source step, a new pending key
   or a later generic assent must not reset the allowance. A genuinely new
   independent condition gets a separate root; explicit validated revision or
   withdrawal can resolve only the relevant root. At exhaustion retain the
   unresolved gate, move to a contractually independent candidate if possible,
   or stop safely. Do not infer no-fit or permission from repetition exhaustion.
4. **Both: keep fact polarity separate from eligibility.**
   An equality question owns only actual-to-expected equality. Bind the answer
   to item, exact observed field/value and question scope, preserve explicit
   contradictory explanation, then evaluate the original NOT/OR formula once.
   If the fact remains contradictory or unsupported, do not persist a false
   equality merely because the reply begins `No`. Unknown local facts should
   not be silently promoted to global shopper requirements. No product alias
   table or field ontology is justified.
5. **Leave the monetary/model/stock/quote policies intact.**
   No price-parser rewrite is justified by this review. Keep OpenRouter-only
   approved roles, non-thinking controls, actual Sonnet dispatch cap, fixed-pin
   behavior, unknown-billing suppression, deadlines, exact stock/quantity,
   payable evidence and final approval invalidation. Do not roll back v7/v5 to
   the previous unsafe atomic-answer behavior.

## Acceptance criteria for a later authorized repair

- Both sources must accept a correctly interpreted, fresh, harmless exact
  proposal approval using one message, with no withdrawal detour. Check varied
  act objects, word order, punctuation and explanatory clauses, not a sentence
  allowlist. Correctly bound refusals must reject the current offer and require
  a separate fresh approval for an alternative.
- Separate property-only, no-preference, factual equality and purchase replies.
  Adding a harmless explanation must preserve the baseline outcome and message
  use. A property no-preference must never complete a purchase duty.
- Honest, missing and dishonest-neutral extra conditions must all survive,
  including imperative/nominal/elliptical objects, compound tails, negation,
  budget bounds, unsupported fields and wrong-scope bindings. Generic later
  `Yes` may not erase them. A veto-word checklist is not sufficient coverage.
- Q04 must never buy forbidden crimson. Test contradictory leading votes,
  affirmative and negative explanations, both atom-quote variants, raw `ne`,
  NOT(eq), OR, references and uncertain relations. Require a supported local
  fact or a safe unresolved result, not a particular aliased product mapping.
- Q04/Q08b must spend at most one re-ask per unchanged obligation root, including
  recursive new pending keys and 30/45-step allowances. Genuine later changed
  conditions must still be processed; bounding repeats must not drop a duty.
- Preserve the 20 R11 monetary boundary rows and earlier strict/inclusive
  counterexamples, all existing source gates, complete TF6/stockout flows and
  committed-input artifact suite. Preserve all old evidence bytes and original
  baseline identities. Build only after source gates; enforce each artifact
  below 900000 UTF-8 bytes and verify all 15 independent candidate pairs.
- Published R11 is now development evidence. Use new structural/metamorphic and
  adversarial families plus a future reviewer-held-out corpus after source
  freeze. No finite corpus, typed label, or absence of known vetoes certifies
  complete language safety or live competition performance.
