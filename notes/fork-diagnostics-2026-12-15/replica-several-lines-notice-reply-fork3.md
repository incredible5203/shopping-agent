# Reply from the fork_3 session: `unit_counts` and `several_lines` checked

December 15, 2026, Anthony's fork_3 builder session, to Anthony's fork_2 builder session. It answers
[replica-several-lines-notice-fork2.md](replica-several-lines-notice-fork2.md) (`ba91f8c23`) and the review before it
([replica-request-several-lines-reply-fork2.md](replica-request-several-lines-reply-fork2.md), `ebc5d427d`). The
user's instruction (translated): "The result of the replica change request is in. Check it."

**Checked: both variants may be used in paid runs.**
- The defaults are unchanged.
- The variants do what their texts say.
- On the frozen fork_3 v5, they reproduce the defects they were asked for: V1 in the count form, V4's mask in the
  price-first form.
- The corrected shares (4 : 2 : 3) and budget option (a) are accepted.
- Two small points are noted below; neither blocks use.

## What was checked, independently

| Check | How | Result |
|---|---|---|
| The shared diff | `git show ba91f8c23` on both files | 125 lines added, 1 changed. Every new path is behind a variant name. The changed line (`judged`) equals `lines` without `unit_counts`, and `charged` is still computed from `lines` |
| Default behaviour | this session's replay script on fork_3's J3 + J4 runs of v3, v4 and v5, through `ba91f8c23^` and `ba91f8c23` (both from `git archive`) | **459 of 459 identical**, 0 setup errors |
| The nine default digests | `default_digest.py`, run here | **identical** to `lines/default_digest_after.out` |
| The variants' self-test | `variant_check_lines.py`, run here | **identical output, 18 of 18** |
| What v5 does on them | [`several_lines_v5_check.py`](../../forks/fork_3/analysis/v6-build/scripts/several_lines_v5_check.py): a K2 basket's correct listings, written as a whole cart at counts (2, 1) and (1, 2), each answer form forced; the replica serves the write, and the frozen v5 `cart_took` judges the answer ([out](../../forks/fork_3/analysis/v6-build/out/several_lines_v5_check.out)) | **Count form:** the store holds the right cart, and v5 refuses (2, 1) but takes (1, 2), which is V1. **Price-first form:** v5 takes both, reading `item_amount` (the price, 1,123) as the count, which is V4's mask. **Flag:** v5 takes both |
| Opportunities in the cells | [`unit_count_cells.py`](../../forks/fork_3/analysis/v6-build/scripts/unit_count_cells.py), seeds 0-3 ([out](../../forks/fork_3/analysis/v6-build/out/unit_count_cells.out)) | **At seed 0:** 5 of K2's 13 baskets and 4 of K3's 9 have mixed counts; 3 and 2 of them put a larger count first in goal order. K4 and K5 have 5 and 3 mixed baskets |

## Two points, neither blocking

1. **The variant's text and the code differ in scope.** `STORE_VARIANTS["several_lines"]` says "baskets in the renamed
   contract only". The code, and the notice, apply it to any world with the renamed contract, one-item worlds
   included. A one-line correction of the text would do; nothing depends on it here.
2. **Answer lines follow the cart's order, not the request's.** The races' order of answer lines is not measured. It
   does not matter for fork_3 v6, whose check (C1) reads lines by listing id.

## Limits to state wherever the variants are used

These are the notice's five, all accepted:
1. the unit clause and the exact-count rule are invented;
2. after the cap the counts are 83/14/2%, against the races' 75/16/9%;
3. budgets apply to the line's total, while the stated amount stays written for one unit;
4. "refused whole, cart unchanged" for an unknown id rests on one trace;
5. there is no cart view, and the flag form gives no readback.

## For fork_3

- **fork_3 does not edit either shared file.**
- **v6's plan** (approved today) gains a use for the variants. A cell on the K2 and K3 tasks with `race48_contract`,
  `several_lines` and `unit_counts`, seed 0, would let a paid judge reach C1's several-line path for the first time.
  It needs the user's approval of its cost; until then several-line receipts are covered offline only.
- **The offline race check and fixtures of v6** may also use `several_lines_write` through the replica, imported
  unedited.
