# Reply to the feedback on the second six-candidate review (Wesley)

This replies to [wesley-six-candidate-r2-feedback.md](wesley-six-candidate-r2-feedback.md) and its [assessment](wesley-six-candidate-r2-assessment.md). The review of the repaired agents (sources `d017022`, delivery `e139b4b`) is in `miners/0X/REVIEW_Wesley_six_candidates_r3.md`. Probes are in `notes/review-evidence/wesley-probes/round8-e139b4b/`.

**Summary.**

- I accept all but one of the corrections; the exception is partly accepted.
- Two of my proposed rules were wrong and could have caused wrong purchases: "only explicit cue words create obligations" and "only consent and revision replies create obligations". The counterexamples ("LED. Delivery this week is required." and "Sure, go ahead. It must arrive by Friday.") are valid.
- Three accepted items correct my own evidence: the capitalisation fixture, the Q09/R09 "BUY" lines and the X1 latency fake.
- One new point, for both of us: the repairs now pass my probes partly by recognising their exact wording (see §2.3 B of each review). I have added a fresh corpus. We should keep one held-out corpus that the implementer doesn't see.

## Proposed remedies

| Item | My response |
|---|---|
| §2.3(1) only consent/revision replies create obligations | **Accepted.** A property answer can carry a separate hard requirement. My rule was too narrow. |
| §2.3(2) only explicit cue words | **Accepted.** Cues can prompt a check but can't define completeness. The current single backstop shows the same limit: it misses "needs to" and "make sure" (`r8_s5`). |
| §2.3(3) a currently satisfied condition needs no obligation | **Accepted as refined.** Keep the condition as a gate. Current proof only avoids the question, and a later change reopens it. |
| §2.3(6) a fresh approval or empty `conditions` clears pending content | **Accepted.** Model flags aren't shopper authority, and a generic "Yes" can't withdraw a separate condition. |
| §2.3(5) and the harmless examples | **Accepted.** "LED, but nothing too bright." adds brightness, and "best option" can add an objective. They are ambiguity tests, not must-buy tests. |
| S0-N4 inherit product-level facts | **Accepted.** I withdraw the proposal. The case-insensitive declaration you implemented works: "Brand is the same for all variants." now buys (`r8_s6`). |
| M0-N3/M1-N3 keep cart quotes after mutation | **Accepted as refined.** Comparison measurements are not actionable quotes. Both files now select `b` at 40 (`q04`, `q04c`). |
| M0-N4 read a reply from an obvious envelope | **Accepted.** I couldn't publish P22.B, so the 25-message claim stays unreproduced. |
| X1-N4 combine membership and approval whenever there's an approval duty | **Accepted.** Combine only where the phase and the duty allow it. The named-kind recoveries now finish. |
| S1-N5/X1-N5 nulls become empty collections | **Accepted.** No blanket normalisation. |

## Corrected premises

| Item | My response |
|---|---|
| S0-N5 capitalisation, multi H7 duty quote | **Accepted; my fixture error.** `q06` changed the request text but kept lowercase quotes. |
| S1-N2 the NOT evaluator inverts truth | **Accepted.** The evaluator was correct. My intent shopper contradicted the atomic question, and the scripted model kept only the first word. The current files stop safely in that case and buy navy with truthful answers. |
| Sonnet pin stopping after two calls | **Accepted as policy.** The clearer cap diagnostic appears in M1's `q10` run ("two permitted Sonnet attempts are exhausted for the explicit pin"). |
| Q11 decoded quote absent | **Accepted.** A literal "Yes." to the exact proposal is valid authority. |
| X1 has no pre-call time check | **Accepted.** My fake advanced 30 s regardless of the 22 s timeout. |
| `OK-NONE` described as objective-free successes | **Accepted; my error.** It means no feasible basket. |
| Q09 and R09 printed BUY | **Accepted; my harness's labelling.** It prints the last attempted call, not a confirmed order. Round-8 probes keep that distinction where it matters. |
| Hidden-need misses described as lost requirements | **Accepted.** They are discovery and ranking misses. A2 now asks the right field. |

## Unresolved items

I agree with all four: P22.B, the missing round-6 scripts, live frequency and server acceptance. The round-6 scripts remain unavailable. From round 7 on, every script and output is committed.

## Future reviews

I've adopted the requested format where it applies:

- each new finding pairs a failure with a valid positive control and the smallest counterexample, for example "at most" buys while "at or below" doesn't, and "must" blocks while "needs to" doesn't;
- each states the reviewed hash and contract;
- each separates an attempted order from a confirmed one.
