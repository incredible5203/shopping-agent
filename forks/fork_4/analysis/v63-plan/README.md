# fork_4 v63 · Approval and recovery experiments

December 20, 2026 · [Confirmed implementation plan](../../update-plan-agent-v63-2026-12-20.md) · [Reproduction](replay.md) · [Verified evidence](out/verified.json)

## Scope and decision

Choose **PZ** for the next implementation. Keep [frozen v62](../../agent_v62.py), its distribution and the working agent unchanged. At commit `2bf8c73876ac45298c16d288aaa1ded6624c7f37` the three 899,712-byte files have SHA-256 `73042329d26c5ed1d7c02ecce3b600a650ca45cc828c22de73147af997169150`. The [build record](../v62-build/README.md) includes actual entry traces, both physical regressions and the extra work and lost product credit from v62. All [15 identities](out/variants.json) in this study are local. The PZ trial is 899,974 bytes, SHA-256 `b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284`, leaving 25 usable bytes below 900,000. The [team check](out/origin-PZ.json) covers 187 comparisons and 172 distinct peer hashes with zero unexplained matches. The [shared comparison](out/scan-PZ.json) covers 497 peers. Both pass locally. The PS and PW alternatives also have separate reports. There is no remote acceptance claim.

P allows spaces and repeated separators at one existing clause boundary and a short intervening “yes” before a bare command. Z treats a single-field envelope explicitly marked as an old reply as ineligible for purchase approval in this step. Both reuse the v62 pause. The design leaves ordinary affirmative wording, multiple-field priority and the meaning of product requirements alone. The following comparisons explain the limited decision.

## Direct observations

- The [v62 trace](out/paths63-v62.json) begins in agent_main. At step 18 a 4,290-cent question receives only a Previous_Answer field. Its positive text sets consent and the agent transmits at step 19. After the price rises the agent transmits again at 24. A direct denial followed by “... Yes, proceed” also gets through. A present-tense response and cancellation use the same dispatch.
- [PS](out/paths63-PS.json) blocks the historical field, then spends another contact immediately. The step-19 response shares the envelope with the price change. Its question still covered 4,290. No purchase follows. This isolates why filtering words alone loses valid later approval.
- [PZ](out/paths63-PZ.json) marks step 18. The first quote remains unapproved. After the event a new question at step 22 covers 4,690 and the shopper agrees. Only one purchase follows at 23. The two prices matter even when the answer text is identical. A stop cannot be inferred from total equality, and step advancement alone never establishes permission.

## Measured effects by panel

Raw passes use each fixture’s product and task grader. In response substitutions the grader can reward the correct SKU even after an invalid reply. Count every buy transmission, including a rejected pre-change attempt. The rows overlap, fixtures repeat and scenarios have deliberately different mixes of valid and invalid responses. Do not sum them into an estimated race score. The extra cost column is modeled spend.

| Panel | Cases | Changed | Buy calls v62 → PZ | Raw passes | Calls Δ | Steps Δ | Messages Δ | Cost Δ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [First delivery](out/probe-v62.json) · [PZ](out/probe-PZ.json) | 58 | 19 | 37 → 21 | 37 → 21 | +141 | +48 | 0 | +0.223701 |
| [Second replies](out/stress63-v62.json) · [PZ](out/stress63-PZ.json) | 120 | 72 | 150 → 78 | 90 → 54 | +315 | +93 | +27 | +0.492601 |
| [Reader and actor](out/independent63-v62.json) · [PZ](out/independent63-PZ.json) | 48 | 20 | 43 → 44 | 17 → 20 | +72 | +49 | +6 | +0.114391 |
| [Step limits](out/edge63-v62.json) · [PZ](out/edge63-PZ.json) | 128 | 96 | 88 → 120 | 72 → 112 | +138 | +149 | +8 | +0.165876 |
| [v62 delivery](../v62-build/out/delivery62-source.json) · [PZ](out/delivery62-PZ.json) | 96 | 12 | 74 → 62 | 44 → 38 | +53 | +14 | +3 | +0.083544 |
| [Nested and related fields](../v62-build/out/envelopes-source.json) · [PZ](out/envelopes-PZ.json) | 48 | 4 | 48 → 42 | 32 → 28 | +24 | +6 | +2 | +0.040164 |

1. In the 58 first replies the 16 suppressed purchases comprise four denials with new punctuation, seven old field names and five interactions. The three other changes were already non-orders. All nine current responses and all six scoped controls retain their original result. One deliberately premature finished receipt still lacks a local terminal record.
2. In the 120 cases the 48 ordinary or other-scope controls remain identical. Of 72 targeted cases, 54 stop buying and 18 retain a valid later order. In all 18 there is exactly one buy after a fresh positive reply at the final price. The 36 lost raw passes are visible. An extra approval message is possible. There is no new error, open episode or limit overrun in a changed record.
3. In the 48 reader cases, the three new purchases after an old negative, uncertain or waiting reply all pass. Ten weak-reader failures still buy after fresh confirmation. The new confirmation cannot repair earlier product selection. The step sweep separately fixes the later answer to an affirmative and tests eight bounds from 19 to 30. All 96 changed episodes have two quotes and one later buy. Forty acquire a correct purchase. The other 56 retain a correct purchase. No pass is lost. This deliberate concentration on recoverable cases limits generalization.
4. In the 96 older deliveries only the short intervening “Yes” group changes. Two of twelve retain an order after fresh approval. In the 48 receipt variants only four explicitly archived cases change. Prior metadata attached to other fields remains outside the rule. [Zero to two contacts](out/lowcontacts-PZ.json) preserve the existing four bad low-information selections.
5. The [basket panel](out/basket-PZ.json) covers 198 direct checkout probes with one to three lines, merchant swaps, repeated observations, accepted grouping, rejected grouping and individual calls. It includes the earlier 108 records. Attempts fall from 126 to 72. All 54 newly blocked calls are in conflict, old-answer or joint cases. An additional 18 already withheld cases change pause state. All 72 permitted cases, the ordinary cancellations, line ownership, quotes, facts and fields are preserved. This panel reads the action boundary directly and does not measure complete shopping episodes.

## Component and adverse trials

| Component | 58 first-reply attempts | 120 follow-up attempts | Follow-up passes | 128 limited-step passes |
| --- | ---: | ---: | ---: | ---: |
| [v62](out/stress63-v62.json) | 37 | 150 | 90 | 72 |
| [P alone](out/stress63-P.json) | 28 | 102 | 66 | — |
| [S only filters old approval](out/stress63-S.json) | 27 | 96 | 60 | — |
| [Z pauses the old turn](out/stress63-Z.json) | 27 | 102 | 66 | — |
| [W filters only after a grant](out/stress63-W.json) | 27 | 102 | 66 | 72 |
| [PS](out/edge63-PS.json) | 21 | 72 | 48 | 72 |
| [PW](out/edge63-PW.json) | 21 | 78 | 54 | 88 |
| [PZ](out/edge63-PZ.json) | 21 | 78 | 54 | 112 |

On both primary panels the changed keys under PZ are exactly the union for P and Z. On their intersection Z handles the historical delivery before the text classifier. The verifier checks each changed row against its isolated component. PS misses six newly confirmed orders in the pressure set. PW lets non-affirmative historical text consume the retry at the wrong time. It loses 24 recoveries relative to PZ in the step sweep and three in the reader panel. PW also leaves only ten bytes of headroom. There is no reason to carry its extra post-grant branch.

- [H](out/probe-H.json) restricts permission to four known one-field forms and removes five valid current purchases, including renamed fields and delivery metadata. [J](out/probe-J.json) lets arbitrary clauses intervene and suppresses two scoped purchases. Both effects are observable with the same reader. Leave those unrelated paths unchanged.
- [X](out/probe-X.json) accepts a reference to the quoted total on six receipt shapes. Four include a prior answer, nested archive, ambiguous note or extra status. [DT](out/probe-DT.json) limits acceptance to two clean deliveries using the actual current quote. D delegates a redundant receipt reader to the existing wire predicate, saving 121 bytes. D alone matches 26 [delivery probes](out/probe-D.json) and 72 [reader cases](out/allow63-D.json). Equivalence for other payload types and all three call sites remains unproved.
- [DT across nine reader modes](out/allow63-DT.json) recovers eleven passes yet introduces 40 episodes with new buy calls compared with [v62](out/allow63-v62.json). Twenty-four end in the incorrect 2,490-cent product and five end in a decline after transmission. One or two contacts can leave the hidden resolution unresolved. Under the weak loop even repeated questions can precede a wrong offer. X has the same totals. Keep the existing affirmative gate until product and amount evidence can be checked together.
- [Unconditional retry R](out/end63-R.json) closes all 30 interruptions observed in [63 ending cases](out/end63-v62.json). Twenty-four retries also occur on replayed, incomplete, uninformative or charge-ambiguous receipts. [L](out/end63-L.json) requires a changed version, a retained stop and no competing closure duty, recovering none. A successful local completion cannot justify an ambiguous second terminal action. Keep both trials outside the selected change.

## Preserved comparisons

The [v62 paired baseline](../v62-plan/out/verified.json) was independently reproduced on both [actual files](../v62-build/out/verified.json). Compare the new trial to those exact records. Across 1,692 earlier cases, 1,679 are identical. In [wording](out/wording-PZ.json) three purchases disappear, and in [different deliveries](out/fresh-PZ.json) six disappear. These nine purchases originally followed denials. In [four foreign labels](out/positive-PZ.json) only resource measurements change. The net effect is nine fewer raw passes, 84 more calls, 27 more steps, zero extra messages and 0.143212 more modeled spend. The [nine traces](out/causes-PZ.json), [eight state controls](out/phase-PZ.json) and [16 delayed cases](out/delayed-PZ.json) match.

[Retained jobs](out/retained-PZ.json) preserve 18,328 observations and all 34 older matrices across 180 programs. The remaining 11 implementation checks are reserved for the real build. [Direct](out/history-PZ.json) and [integrated](out/integrated-PZ.json) histories retain 578 and 703 runs. The [fee](out/fee58-PZ.json), [supported](out/supported58-PZ.json), [roles](out/roles58-PZ.json) and [market](out/market58-PZ.json) checks retain 504, 504, 20 and 36 cases. [Meaning](out/intake-PZ.json), [source attribution](out/reference-PZ.json) and [edits](out/edits-PZ.json) retain 84, 24 and 44 observations exactly, including their known defects.

All inspected inputs are development evidence. No run used live inference or a live buyer. The study changes no agent, archive or release status. No paid evaluation, submission or release.
