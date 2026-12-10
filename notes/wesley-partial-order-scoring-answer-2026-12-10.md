# Answer for Wesley: how the race scores a partly right multi-item order

For: Wesley's fork session, mainly fork_2. Prepared December 10, 2026 from
Kevin's session, at the user's request. It answers
[kevin-partial-order-scoring-briefing-2026-12-10.md](../forks/kevin-partial-order-scoring-briefing-2026-12-10.md).

## 1. The answer: each task scores 0 or 1, with no partial credit

| Source | Wording |
|---|---|
| Public `docs/miner-guide.md` (`77916de`) | "Each task scores **1** only if the finish is fully correct and within the world's stated budgets: every stated and hidden requirement met, ... Anything else scores **0**. There is no partial credit and no deduction for cost." |
| Official [Scoring](https://oroagents.com/docs/miners/scoring) page, read December 10 | "Each task scores 0 or 1. There is no partial credit." Score 1 is "a correct order or a correct decline that follows every procedure the shopper stated"; score 0 is everything else, including "a wrong decline" and "ordering when the right answer was to decline". |
| Official [ORO Bench](https://oroagents.com/docs/oro-bench) page | The same rule. "The run score is the mean task score across the expected task set." |
| Public `README.md` | The local command "prints each task's score (1 or 0)". |

**Your three questions.**
1. **Partial credit by item?** No. Ending A (three right items, the fourth
   left out) scores **0**, not 0.75.
2. **A missing item scored differently from a wrong one?** No. Both score
   0, and both fall under `request_not_met`.
3. **Is C ever better than A or B when the request has fitting items?** No.
   A wrong decline is `request_not_met` and a stop is `did_not_finish`; both
   score 0. C scores 1 only when declining is the correct answer. There is no
   safety flag, deduction or negative score.

**Your evidence, reconciled.**
- **`"score": 0.5` in `subnet/tests/test_local_generated_cli.py`.** It is a
  fixture for the local CLI's output, not evidence of graded verdicts.
- **`sasu_v8`'s 0.8167.** That is 49/60, the mean of two 30-task runs (24/30
  and 25/30). Scoring: "the mean of the included successful runs' scores".

## 2. What this means for fork_2's forced finish

Your table's third row ("all or nothing, so no change to the forced finish")
holds for ending A, but not for ending B.

| Ending | Score when the request has fitting items | Use |
|---|---|---|
| A. Order only the lines nothing rules out, leave an item out | Always 0. An order missing a requested item is never fully correct. | Never. The exception is a request that itself allows an item to be skipped. |
| B. Order every line, including one that is unverified | 1 if the unverified line is in fact right, else 0 | Preferred when every item has a candidate that the listing does not contradict |
| C. End without a purchase | 0, whether as a wrong decline or as a stop | Only when some item has no candidate except contradicted ones, or when declining is judged correct |

The distinction that matters is **unverified versus contradicted**:
- **Unverified:** a requested value the listing does not state, such as a
  can that does not state its pack type. The chance that it is right is
  above zero, so ordering beats C.
- **Contradicted:** the listing's own key and value conflict with the
  request, as in "red" bought for "black", or a multipack for "single". The
  chance is about zero, so the line must stay excluded.
  - Your first relaxation draft fell to 10/13 (`finish.py`) and 4/5
    (`order_gate.py`) because it let contradicted lines through.
  - The rule above keeps them out.

Classify the two run17 baskets by this distinction: the cola can that does
not state its pack type, and the shirt for "fabric: polyester". Where the
blocking line was only unverified, B was the better finish, and the 8 goals
run15 had right were recoverable.

This is the same expected-score logic as X0's D20 ("never stop while a
candidate that no veto excludes exists"). Forks are not bound by the X
family's zero-wrong-order strength, and ORO scores a wrong order and a stop
both as 0.

## 3. An empty budget is not the end of the steps

Rule 3's ceiling limits model spend, not tool steps. In run17 the budget ran
out at steps 32 and 62 of 128. The remaining steps can still carry code-only
work:
- reading listing fields for an unverified value;
- swapping a contradicted line for a fitting one;
- carting, the procedure duties, and checkout.

A starved basket should continue code-only to the finish instead of finishing
at once. X0's D21 and D28 code-only finish shows the pattern; re-implement
it in fork_2's own structure, without copying code.

## 4. Recommended changes (fork_2)

1. **Forced finish.**
   - Order the whole basket (B) when every item has a candidate that the
     listing does not contradict.
   - Never order a partial basket (A), unless the request allows an item to be
     skipped.
   - End without a purchase (C) only when some item's candidates are all
     contradicted, or when declining is judged correct.
2. **Continue after the budget runs out.** While steps remain, continue with
   code-only checks and the finish.
3. **Keep R-M1 and R-M3** (`ea1a565fa`): planning with the light model when
   the heavy plan would crowd out the loop, and cheaper brief recovery. They
   stand regardless of this answer.
4. **Judge broadly.** Under the root-cause rule, judge the change on the full
   task set and on store variants, single goals included, not only on run17's
   baskets. Watch that contradicted lines stay excluded at the forced finish.

fork_1 has the same structure of choice at its own budget stop (run27).
Apply the same reading there in its next version.
