# fork_4 v62 · Experiments after the v61 freeze

December 20, 2026 · [Decision and rollback](../../update-plan-agent-v62-2026-12-20.md) · [Reproduction](replay.md) · [Saved verifier inputs](out/verified.json)

## Scope and identity

[Archived v61](../../agent_v61.py), working source and distribution agree at `c5f65de3c190c07e417b7c17274bd514267b8247`. The 899,269-byte control has SHA-256 `2a140f6a2ef70f96df21ae600c9880505353106009ec832332b446bb460fe673`. All [19 identities](out/variants.json) were built in scratch space, including the control. **Select ABZ for implementation.** On the initial evidence AB was promising. The subsequent open-contact trials exposed a lost repriced order, requiring the step guard in Z. The working code remains v61. The disposable AB copy is 899,622 bytes with SHA-256 `367a05f020f17810b6f0521ed5fe7a7507a38cb4b8bced39d8f6d90014a0b317`. It has 377 usable bytes below the exclusive 900,000-byte limit. AB modifies only [CartGate.grants](../../agent_v61.py#L9661). The [initial team scan](out/origin-AB.json) covers 183 comparisons with 167 distinct peer hashes. The [public scan](out/scan-AB.json) covers 493 comparisons. Both pass locally. The revised ABZ copy is 899,712 bytes with SHA-256 `73042329d26c5ed1d7c02ecce3b600a650ca45cc828c22de73147af997169150`. It also changes [CartGate.stopped](../../agent_v61.py#L9355) and leaves 287 usable bytes. Its [team comparison](out/origin-ABZ.json) covers 183 comparisons with 169 distinct peer hashes. Its [public comparison](out/scan-ABZ.json) covers 493 peers. No remote check or paid evaluation was requested.

The [fixture library](replay.md#build-the-disposable-candidates) imports the committed [v61 build](../v61-build/replay.md). The simulator changes the wording after choosing a product. In those tests, the product grader can still award a purchase when the answer withheld authorization. Order transmissions, final decisions, rule compliance and the raw grade have separate meanings. A conflict with an imperative is treated as insufficient evidence to buy until resolved. An explicit correction or an objection restricted to another purchase must retain the previous path. The current protection can end in a decline even when a later clarification might resolve the conflict.

## Initial comparison

Each row counts paired records. The same template and even an identical sentence can occur in multiple panels. Do not treat sums as independent customers, probabilities, race points or actual spend. Attempts count every `buy_item` call, including an unsuccessful first attempt before a price change.

| Control and AB | Records | Changed | Attempts | Raw passes | Extra model calls | Extra steps | Modeled cost change |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [Prior permission](out/permission-v61.json) · [AB](out/permission-AB.json) | 180 | 3 | 47 → 44 | 43 → 40 | 33 | 9 | +0.049608 |
| [Expanded wording](out/wording-v61.json) · [AB](out/wording-AB.json) | 80 | 14 | 61 → 47 | 61 → 47 | 154 | 42 | +0.231507 |
| [Contact and step pressure](out/contacts-v61.json) · [AB](out/contacts-AB.json) | 80 | 32 | 68 → 34 | 12 → 6 | 300 | 80 | +0.442453 |
| [Only the second reply changes](out/second-v61.json) · [AB](out/second-AB.json) | 12 | 4 | 20 → 16 | 8 → 4 | 20 | 4 | +0.026248 |
| [New receipt probes](out/fresh-v61.json) · [AB](out/fresh-AB.json) | 144 | 18 | 48 → 30 | 48 → 30 | 198 | 54 | +0.297714 |
| Other retained episode rows | 960 | 0 | Same | Same | 0 | 0 | 0 |
| **Paired records** | **1,456** | **71** | **−73** | **−45** | **705** | **189** | **+1.047530** |

The 71 changes end as declines. Two were already declines after an attempted order. Four retain the first authorized attempt at step 19 and withhold the second at step 24. Two runs lose two transmissions each. No changed case adds a shopper message, changes any question, adds a tool error or overruns the budget. The maximum increases are 12 calls, three steps and 0.020870 in modeled cost per record. These are real costs of the decision. For example, in `veto/0` the 4,290-cent question at step 18 is unchanged. The control orders at 19 with 13 calls. AB repeats two basket writes, reads details and declines at 22 with 24 calls. The v61 recovery cut applies later and cannot remove that work. Keep the writes and cost visible until an idempotence test covers store semantics and intervening events.

The identical 960 records consist of [207 reader and loop cases](out/matrix-AB.json), [178 interface and budget cases](out/stress-AB.json), [24 injected faults](out/faults-AB.json), [40 reading variations](out/reading-AB.json), [43 scheduled cases](out/interleaved-AB.json), [144 duties](out/duty-AB.json), [48 effort cases](out/limits-AB.json), [36 late events](out/news-AB.json), [96 checkout cases](out/unseen-AB.json), [72 prior reserved controls](out/reserved-AB.json), [56 approval states](out/state-AB.json) and [16 repricing cases](out/repriced-AB.json). The [nine traces](out/causes-AB.json) and [16 delayed gates](out/delayed-AB.json) are separate diagnostics. All match the control. The verifier also compares 14 control files with the earlier E study.

## Changes tried separately and together

- [A](out/wording-A.json) suppresses eight orders after explicit denial of approval, authorization or confirmation of a specified amount or order. [B](out/wording-B.json) suppresses six after explicit denial of permission to buy. The changed sets are disjoint, and the changed observations from each component are exactly those of AB across wording, contact pressure and second replies. Existing affirmative, exemption, unrelated and correction groups are preserved. Four of six multilingual denials still order. The em dash with spaces, ellipsis, an extra “Yes” and a different action object still escape the test.
- [ABC](out/wording-ABC.json) removes six additional orders after affordability or terms objections. Their referents are uncertain. [J](out/wording-J.json) removes four otherwise preserved exemption orders, including explicit corrections. [G](out/wording-G.json) suppresses all six purchases in the earlier positive control group. These are observed limits of broader rules.
- In the 144 fresh cases, three phrases change on two transports and three settings each. Two settings use single-field receipts and one allows a later fresh affirmative **if** asked. No second affirmative was delivered on these changed paths. Empty, replay-marked and conflicting payloads produce no order for either file. Unrelated installation charges, an identified deposit, valid permission and reversed wording behave identically. “We can't approve that sum. Yes, go ahead.” still orders. An unchanged outcome is not proof of correct interpretation.

## Where the selected comparison stops

The following two challenges were added **after** the 1,456 records. They exercise a spare contact and a different simulated shopper state. These results belong alongside the first table. They show that the contact count and question text can change.

[Affirmative control](out/positive-v61.json) · [AB](out/positive-AB.json) · [X](out/positive-X.json) · [ABX](out/positive-ABX.json). Across 48 cases per arm, X accepts the exact phrase “Go ahead at that total” after an amount check. The clean `reply` and `value` cases recover eight completed purchases. Two more second attempts recover after repricing from 4,290 to 4,690 cents. X also creates 24 transmissions in 16 cases with an archived response, an answer for a prior basket, a competing negative answer or a cancellation note. ABX keeps all 24 exposures. The product grader rises from 6 to 32 for X and to 28 for ABX. Exclude both. A separate affirmative relay requires a current, typed receipt and a unique response with no unresolved side field.

AB alone changes four veto rows, reducing raw passes from six to two and attempts from ten to four. It uses 28 more calls, six more steps, two more contacts and 0.042094 more modeled cost. In R58-10 on both transports, the same quote is requested twice at steps 18 and 19. R58-11 uses the same number of messages but replaces the later repriced question with a repeated quote at 19 as the price notice arrives. The transport experiment initially assumed a flat observation and rejected this nested event. The corrected probe edits only the single answer object and retains the surrounding news. Each arm ran again with that definition.

[Control](out/retry-v61.json) · [AB](out/retry-AB.json) · [ABY](out/retry-ABY.json) · [ABL](out/retry-ABL.json) · [ABZ](out/retry-ABZ.json). Cross a stable and repriced store with two denial families or a positive answer, a subsequent repetition, approval or refusal, three contact limits and two transports. The switch is applied to the delivered answer. The simulation may still issue a price event based on an amount question. Treat the observed quote and explicit reply as the decision evidence. The event by itself supplies no proof of consent.

| Rule in 108 cases | Attempts | Raw passes | Messages | Challenged first answers that still lead to an immediate attempt | Fresh approvals used on stable / repriced paths |
| --- | ---: | ---: | ---: | ---: | --- |
| v61 | 132 | 78 | 396 | 72 | Initial attempt already sent |
| ABL, last contact only | 100 | 58 | 396 | 48 | First attempt already sent with room |
| AB, conflict only | 52 | 34 | 420 | 0 | 8 / 0 |
| ABY, durable keyed denial | 52 | 34 | 396 | 0 | 0 / 8 |
| ABZ, stop in this step | 60 | 42 | 420 | 0 | 8 / 8 |

ABZ leaves all 36 ordinary rows identical. Of 72 challenged replies, 24 have exhausted contacts. Of the 48 with room, 16 later authorize a purchase and 32 repeat the conflict or refuse. Only those 16 new authorizations result in an order, each once. The additional 24 messages concern stable baskets. A single additional contact stays inside the measured ceiling and may still be unnecessary to the shopper. ABZ does not introduce a dedicated clarification prompt. The earlier order of processing cart writes and detail reads can yield a fresh price before the existing question is proposed again.

[Limit control](out/tight-v61.json) · [immediate re-ask](out/tight-AB.json) · [step guard](out/tight-ABZ.json). On 80 cases at ten step limits, 40 ordinary cases remain identical and the 20 explicit refusals withhold the order. The 20 later affirmatives now complete on both price paths. AB uses only ten. With 30 steps on R58-11 the first answer at 18 sets the guard. Two existing basket writes and one detail read precede a fresh 4,690-cent question at 22 and a single order at 23. The [state probe](out/phase-ABZ.json) varies the local step and cancellation facts after the first grant decision in eight runs per arm. Forward movement removes only the step block. A simulated rewind restores it. Cancellation, withdrawal and existing denial remain effective. This probe cannot establish how a real replay will be delivered.

## Selected comparison

[ABZ](out/variants.json) is the selected planning copy. The first five panels retain the AB decisions and exact action sequences. Z also affects processing time, model work and the observed stop flag on replies already blocked by the old logic. The next three panels show why the new scheduling matters. The 960 other observations are included in the paired count. Only the eight panels with changes contribute to the attempt and grade subtotals.

| ABZ against v61 | Cases | Changed | Attempts | Raw passes | Δ calls | Δ steps | Δ contacts | Δ modeled cost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [Prior permission](out/permission-ABZ.json) | 180 | 13 | 47 → 44 | 43 → 40 | +20 | +9 | 0 | +0.044826 |
| [Wording](out/wording-ABZ.json) | 80 | 17 | 61 → 47 | 61 → 47 | +137 | +42 | 0 | +0.225254 |
| [Contact pressure](out/contacts-ABZ.json) | 80 | 32 | 68 → 34 | 12 → 6 | +272 | +80 | 0 | +0.444000 |
| [Second quote](out/second-ABZ.json) | 12 | 4 | 20 → 16 | 8 → 4 | +16 | +4 | 0 | +0.024632 |
| [New receipts](out/fresh-ABZ.json) | 144 | 18 | 48 → 30 | 48 → 30 | +180 | +54 | 0 | +0.291084 |
| [Affirmative challenge](out/positive-ABZ.json) | 48 | 4 | 10 → 4 | 6 → 2 | +24 | +6 | +2 | +0.040216 |
| [Follow-up answers](out/retry-ABZ.json) | 108 | 72 | 132 → 60 | 78 → 42 | +316 | +88 | +24 | +0.497890 |
| [Step limits](out/tight-ABZ.json) | 80 | 40 | 100 → 70 | 60 → 50 | +142 | +51 | +20 | +0.213552 |
| **Affected panels** | **732** | **200** | **486 → 305** | **316 → 221** | **+1,107** | **+334** | **+46** | **+1.781454** |
| Other panels | 960 | 0 | Same | Same | 0 | 0 | 0 | 0 |

Across 1,692 paired records, 1,492 are identical. Of 200 changed rows, 119 go from order to decline, 45 retain a decline and 36 retain an order after a fresh affirmative. An order can have multiple attempts. The 181 fewer transmissions include later ones made unnecessary when an earlier attempt is withheld. The raw loss of 95 is measured on synthetic counterfactual replies with the original product objective. There is no demonstrated gain in general purchase accuracy. Compared with AB on the same eight panels, ABZ preserves 18 additional fresh approved purchases at the same contact count, with 71 fewer calls and 56 more steps. These cases overlap across panels.

ABZ costs at most 12 additional calls, four steps, one message and 0.022942 modeled cost per changed record against v61. No changed record adds an error or budget overrun. Same-price clarification can repeat the identical question, even when the second answer is another refusal. The guard prevents an immediate re-ask in the current step. It does not prove that the next step supplied useful information. Require current scope and fresh authorization regardless of the marker. In a future clarification experiment distinguish the disputed part explicitly and preserve a separate end notice.

A [separate mixed basket test](out/basket-ABZ.json) crosses one to three product lines, direct calls, accepted and rejected grouped reads, stable or changed merchants and six answers. The [v61 control](out/basket-v61.json) transmits 36 purchases without permission. [AB](out/basket-AB.json) and ABZ both remove exactly that last transmission and preserve all previous arguments. Each keeps 54 correct orders and 18 cancellations identical. The direct actuator probe ends immediately after the purchase decision. The 36 withheld orders are unfinished, so no correct refusal credit is implied.

## Independent candidates and failure controls

| Change | Observed result and decision |
| --- | --- |
| [D](out/duty-D.json) · [44 contexts with two reply settings](out/scope-D.json) | Reconstruct an omitted obligation from a linked total, approval and repricing clause. Among 20 missing cases, orders fall from 20 to four. Notice-only and other-duty groups still each order 20 times. Under configured refusal, the rule suppresses 2/12 clear duties, 0/20 ordinary controls, 3/3 linked duties and 8/9 inapplicable linked instructions. Defer. |
| [K](out/axes-K.json), [M](out/axes-M.json), [ABK](out/axes-ABK.json) | Read a numeric suffix, or require the step preamble and exclusions. In the 20 missing-limit episodes, tool errors fall from 20 to zero and ten respectively. Both recover two passes. On [32 contexts](out/caps-v61.json) recognition errors rise from 15 to [23](out/caps-K.json) and [21](out/caps-M.json). ABK retains K's errors. Box text can raise the limit to four against an actual limit of one. Defer. |
| [H](out/intake-H.json) | Exact scaled length with the same bound suppresses all 27 duplicate key changes among [84 observed edits](out/intake-v61.json). In a further [24 source interventions](out/reference-H.json) it also erases the direct shopper confirmation of a fact previously supplied by another listing. The [control](out/reference-v61.json) distinguishes the two sources. Reject as a writer. |
| [F](out/intake-F.json), [HF](out/intake-HF.json) | Distinguishing punctuation restores all six missed changes but incorrectly treats three harmless changes such as “non-slip” to “non slip” as new facts. HF combines the numerical gain with the [source loss](out/reference-HF.json) and all three false changes. Defer. |
| [Replacement and withdrawal](out/edits-v61.json) | All four intake arms preserve the same 44 paired results. Adding before dropping loses all eight replacements. Dropping first keeps the undesired example on eight withdrawals. Both preserve the other 28. Distinguish the kind of edit before changing order. |

## Physical comparisons and reproducibility

The [initial file](out/retained-AB.json) and the [selected file](out/retained-ABZ.json) each completed 180 groups including 146 behavior groups with 18,328 observations and 34 previous matrices. The [integrated history](out/integrated-ABZ.json) reproduces 703 runs, the [direct history](out/history-ABZ.json) 578. The [fee](out/fee58-ABZ.json), [supported](out/supported58-ABZ.json), [role](out/roles58-ABZ.json) and [market](out/market58-ABZ.json) comparisons rebind the artifact identity and check 504, 504, 20 and 36 records against the stored history. Preserve the 16 known uncertain-receipt exposures as open work. None of these probes estimates live frequency.

The [final read-only check](replay.md#check-the-saved-results) reconstructs the disposable sources from the pinned archive, compares identities, isolates the AST change, verifies earlier controls and checks all saved inputs. Use the complete reproduction for a fresh physical run. Counts of local peers can change as new versions are stored. No inspected record remains a blind test. Reserve new phrasings and unfamiliar store interfaces for the implementation hash.
