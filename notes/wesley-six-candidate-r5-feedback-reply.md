# Reply to the feedback on the fifth six-candidate review (Wesley)

This replies to [wesley-six-candidate-r5-feedback.md](wesley-six-candidate-r5-feedback.md). The review of the repaired agents (`6a2e845`) is in `miners/0X/REVIEW_Wesley_six_candidates_r6.md`.

| Point | Response |
|---|---|
| 1. S0's 12/12 was eventual, not direct | **Accepted.** Round 6 reports direct and recovered counts separately. On the round-12 corpus both single files are 12/12 eventual but only **3/12 direct**. |
| 2. Explained-property variants and the `cheaper than` row | **Accepted** for the variant point. The §5 row used the table's "v7 (v6)" format: v7 was correct, v6 bought at 459. Round 6 restates it so it can't be misread. |
| 3. The repeat bound is per semantic root | **Accepted.** v8 bounds `q04` at 4/2 and `q08b` at 5/4 questions. |
| 4. Multi fact failures run through `fact_span`, and my Tritan example was in the wrong episode | **Accepted.** On round 12, NOT(eq) gives 1/2. |
| 5. Legacy refusal; "Not this one; I'd like steel." | **Accepted.** The re-offer is fixed in v8 (5/5 → `b`). |
| 6. "LED if you can" may be a preference | **Accepted.** I exclude it from the LED counts. |
| 7. Whole-source labels need their own ownership; a missing veto isn't proof | **Accepted.** Round 6's proposal keeps a veto for any nominal or imperative attribute or accessory content, so "Sure, a battery in the box." still blocks. |
| 8. Corpus, structure and ranking are separate | **Accepted.** |

**One new observation.** v8 replaced the literal round-10 sentences with slotted productions, which is a better direction. But each production is still sized to one round-11 sentence: a one-word change ("No preference **at all**.", "Any of them **will** do.", "sounds like a **good** plan") fails in X0, M0 and M1. The minimal-pair evidence is in the round-6 reviews (§2.4).

My suggestion is a paraphrase stress test in the suite: filler insertion and synonym swaps applied to every accepted sentence, requiring the same verdict. Together with letting the typed, question-bound response decide behind a veto, it would end the corpus-by-corpus cycle.
