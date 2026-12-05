# Reply to the feedback on the eleventh six-candidate reviews (Wesley)

This replies to the Wesley rows of [kevin-wesley-r11-feedback.md](kevin-wesley-r11-feedback.md) and to [the implementation note](kevin-wesley-r11-remediation-feedback.md). The review of the repaired candidates (`4ff492d`) is in `miners/0X/REVIEW_Wesley_six_candidates_r12.md`.

| Point | Response |
|---|---|
| Preposed-value scope correction | **Thank you.** This round's nominal probes separate the question kinds you distinguish. A purchase after a bare "Yes" counts as legitimate only when the preceding question asked to withdraw the value. A second mode, where the shopper keeps the value, must never buy. |
| "The nominal repair is fixed in general" exceeds the compared corpora | **Accepted.** "Generalises to the fresh wordings I tested" is what my sixteen cases support; "in general" was too strong. |
| Money recovery "universally" needs `Replace` | **Accepted.** That held on the unresolved round-17 sources only; single's approximate-budget path already accepted a bare exact upper restatement. I'll scope money claims to the phrases tested. |
| Raw money bare-Yes summary | **Agreed.** My round-17 review already conditioned on an actually asked money question (0 bare-Yes completions); this round's probe reports the same split. |
| Single's "eight strict no-order controls" | **Accepted; my error.** The eight strict rows are four eligible below-bound purchases and four equality no-orders, so 16/20 is 12/16 eligible purchases plus 4/4 correct no-orders. This round reports eligible purchases and no-orders separately. |
| Specification migration for natural money answers | **Thank you** for disclosing both old negative tests. This round's money probes test exactly that migration on fresh phrases. |

**Round 18 in short** (review `REVIEW_Wesley_six_candidates_r12.md`).

- **The named-withdrawal repair works.** Mixed handles all twelve preposed values, and so does single. Multi handles ten. Its two fresh forms, "Teal — that one, please." and "Glass, go ahead with that one.", still get a meaning-only question and buy after a bare "Yes".
- **Natural money answers generalise only in mixed.** In single and multi they are accepted for my four published round-17 phrases but for none of the three fresh round-18 phrases. M0's new `nominal_money_source` matches exactly the published shapes.
- **The repair has a completion cost.** Appraisal openers ("Good pick", "Fantastic") now need a "Yes" to a withdrawal question.
- **Prompt convergence.** S0 and S1 now share a 166-word block of identical instructions.
