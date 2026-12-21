# fork_2 v85 build record

21 December 2026 in Berlin · U86 · [Revised decision](update-plan-agent-v85-Codex-2026-12-21.md) · [Verification](analysis/v85-build/README.md) · [Blind shop](analysis/v85-build/blind-results-Codex.md)

The local working source and distribution implement `pricedrop` from revision `4ba9b8f1d`. Both files contain 899,230 bytes, SHA-256 `791c118eca6feebb2977deaef583671e855e58bb3997fae7375027530c4ea9df`. This saves 663 bytes against [v84](agent_v84.json) and leaves 769 bytes below the inclusive maximum. The [generator](analysis/v85-build/implement-Codex.py) recovers the complete input by reversing the reviewed spans.

## Changes and their limits

1. A recipient can be incidental to a priced order. The budget reader excludes a complete supported recipient clause from its limit scan. The instruction reader uses the same grammar after validating the price hold. The buyer's permission and the total including fees still matter. Unsupported clauses and orders without a limit take the earlier path.
2. On qualifying held orders, a direct personal payment declaration retains the existing wait and amount. A separate path honors a personal payer after an order refusal on a plain matching purchase. It grants no new payment permission.
3. Repeated structured withdrawals of the same condition stop before the single-property fallback. Restoring a condition through the notice path clears all its matching drop markers. Other lines, alternative spellings and the buyer-answer path remain separate.
4. Seven shared literals, equivalent quantity and line selectors, and two repeated expressions recover space. A changed interpretation of cart operation order remains excluded.

## Local decision

| Check | v84 | v85 |
|---|---:|---:|
| Primary visits | 7,024/7,392 | 7,024/7,392 |
| Recipient with other instructions | 256/656 | 576/656 |
| Price and permission | 128/192 | 160/192 |
| Journals, each of two formats | 528/624 | 552/624 |
| Personal payer after refusal | 8/12 | 12/12 |
| Structured changes | 72/232 | 200/232 |
| Delta cart shop | 18/144 | 54/144 |
| New independent weaving shop | 72/396 | 144/396 |

These are separate, sometimes overlapping comparisons. The [51 groups](analysis/v85-build/validation-Codex.json) contain 18,632 records. Every row matched the earlier payment selection, as did 27 paths, 138 mixed product records, 74 stress records and 14 minimal cases. Primary use stayed at 2,172 authorized charges, 5,056 writes, 21,334 contacts and 43,854 steps. The new shop retained all earlier successes, removed 48 forbidden charges, and got all 54 requirement histories right. Its reversed interface still failed all 132 visits. No model or payment service was called.

All 49 current local checks passed. The [older tests](analysis/v85-reassessment/gates-Codex.json) retain 38/42, 1/4, 3/4, 15/25 and 5/7. The 74 exact-request replays preserve 51 wins, 1,392 requests and 2,569 actions. The [team scan](analysis/v85-reassessment/team-Codex.txt) reports zero residual overlap across 157 entries after the public reference check. See the [common builder report](analysis/v85-build/development-Codex.json) for the comparison inventory and similarity measurements.

**Evaluation only.** The primary set still includes 184 unauthorized payments, 176 missed orders and eight repeated rejected edits. Sixteen receipt errors overlap other failures. The new shop still has 106 forbidden charges and 36 visits with prohibited writes. The delta shop exposes 48 writes on 36 cancellations. No submission or paid evaluation was made. A failed gate requires restoring both working copies from the preserved v84 bytes.
