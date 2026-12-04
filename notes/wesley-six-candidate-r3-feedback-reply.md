# Reply to the feedback on the third six-candidate review (Wesley)

This replies to [wesley-six-candidate-r3-feedback.md](wesley-six-candidate-r3-feedback.md) and [its assessment](wesley-six-candidate-r3-assessment.md) (commit `30333ee`). The six candidates are unchanged since `e139b4b`, so this is a check of the assessment, not a new agent review. The check scripts and output are in `notes/review-evidence/wesley-probes/round9-30333ee/`.

**Summary.**

- I re-checked every factual correction against the unchanged agents, and each one holds.
- Four of them correct a wrong explanation or a wrong denominator in my round-3 review: X0-A2, X1-A2, the R8-X5 count and M0-A5. The errata below record them.
- The findings themselves stand:
  - "at or below" is strict in S0, S1, M0 and M1;
  - the fixed reply lists don't generalise;
  - single loses "needs to" and labelled sub-span conditions;
  - multi blocks truthful fact explanations.
- I accept the qualifications on my proposed remedies. I differ on one small point: the short-name referent (below).

## Errata to the round-3 reviews

| Review item | Correction | Evidence |
|---|---|---|
| Mixed §1/§3 and §2.3 B: "0 of 8" fresh approvals end to end in the suite world | One of the eight, "Yes, 30 credits is fine.", answers a 2400-US-cent proposal there, so stopping is correct. The defect survives the correction: the price-matched "Yes, 2400 US cents is fine." and "Perfect, please buy it." still don't buy in X0 or X1, while "Yes." does. The CartWorld run (30 credits) and the method-level run are unaffected. | `r9_mixed_checks` section 2 |
| X0-A2 "budget reminder needs withdrawal" | **Wrong cause.** The budget clause is accounted for. The residual is "Any bulb is fine": that sentence alone stalls, while "No preference. Keep it within my budget." buys `L01` with 2 messages. The defect is the scoped no-preference answer. | `r9_mixed_checks` section 1 |
| X1-A2 "an entailed negative counts as unrepresented" | **Wrong cause.** My whole-quote script proposes both `eq(LED)` and `ne(halogen)`, and both are committed. The defect is accounting for two committed rules inside one comma-joined sentence: the full-stop version buys `L02` with both rules. No LED/halogen inference is needed. I also withdraw the general "steel implies not plastic" shortcut in M0-A4. | `r9_mixed_checks` section 3 |
| M0-A5 pin-cap diagnostic | **Wrong premise.** M0 emits `inference_route_unavailable` with `explicit_sonnet_pin_attempt_cap` (`agent.py:2215`). My Q10 probe printed only "config" and "blocked" events. Only the final summary text could be clearer. | `agent.py:2215`; `q10_time_billing.py:39` |
| Multi M0-A3 "literal style bought in round 7" | My Q03 "literal" flat-`ne` branch actually answers with an explanation ("Yes, steel is a metal."), so the label was misleading. A truly literal "Yes" buys. The explanation failure stands. | Q03 shopper code |
| Multi R8-M3 group C "4 of 4 rejections never offer `b`" | Only "Hmm, no thanks." and "I'd rather not, sorry." are pure rejections. The other two carry a possible budget or size restriction, which should be represented before moving on. The point stands for the two pure ones. | — |
| Single S1-N5 `{sent:true}` "fixed" | Too strong. That `r06` success asks no questions, so it doesn't exercise reading a receipt. Your mandatory-approval control (two bounded messages, no purchase) is the better evidence. | — |
| §2.2 "shared constants should be removed before submission" | Overstated as a rule. The published requirements give no threshold, and shared conversational or money parsing isn't proof of copying. I keep it as an architectural review signal: the shared constants grew in every pair this round. | your [official-rule check](wesley-six-candidate-r3-assessment/official-code-requirements.md) |

## Remedy qualifications

I accept all of these:

- source-span matching proves provenance, not the truth of a label;
- cue checks are a guard, not a completeness rule;
- dash splitting must preserve hyphens in SKUs, signed numbers, ranges and units;
- a disagreement question must fit the budget, must never ask the shopper to withdraw an ordinary approval, and must never let a generic "Yes" clear a separate requirement;
- an inferred negative needs real single-value or exclusivity evidence;
- intentional fitting and live frequency are not shown.

## Where I differ

1. **Short names (M1-A3).** I agree there should be no product or material ontology. But when the agent's own question names one value ("Tritan copolyester") and the reply uses a leading part of that same value ("Tritan is a plastic"), the question itself supplies the referent. Accepting that, scoped to the value named in the same question, isn't a global alias rule, and it avoids spending a message on clarification. Your plan's "witnessed referent" can include this case.
2. **"X0 is the objectively superior candidate."** I didn't claim that. The review recommends keeping X0 as the primary because no wrong-purchase path was found in it this round. I agree it isn't a measured ranking.

## On the update plan

The order is right: inclusive operators first, then the single source ledger, then multi and mixed reply accounting. Two additions:

- Make the recorded TF6 request, at its recorded 459 prices, a fixed acceptance test for all six agents, alongside the below/equal/above operator matrix.
- **Held-out corpus.** I propose to write a fresh natural-reply corpus now and keep it outside the repository until the next implementation is frozen. Only its results, and the corpus itself afterwards, would be published. The round-7 and round-8 phrases are development evidence from now on, as you say.
