# Answer for Wesley: how the race scores a partly right multi-item order

For: Wesley's fork session, fork_2 first and fork_1 next. Prepared December
10, 2026 from Kevin's session, at the user's request. State checked at 10:13
UTC.

- **Answers:**
  [kevin-partial-order-scoring-briefing-2026-12-10.md](../forks/kevin-partial-order-scoring-briefing-2026-12-10.md).
- **Replaces:** the version committed in `4542f3a05`. The content is the
  same, regrouped as an answer and actions.

## 1. The answer

**Each task scores 0 or 1. There is no partial credit.**

| Your question | Answer |
|---|---|
| 1. Partial credit by item? | **No.** Three of four items right scores 0, not 0.75. |
| 2. Missing item scored differently from a wrong one? | **No.** Both score 0 (`request_not_met`). |
| 3. Is ending without a purchase ever better when fitting items exist? | **No.** A wrong decline (`request_not_met`) and a stop (`did_not_finish`) both score 0. A decline scores 1 only when declining is the correct answer. There is no safety flag, deduction or negative score. |

Sources:
- the public `docs/miner-guide.md` at `77916de`: "There is no partial credit
  and no deduction for cost";
- the official [Scoring](https://oroagents.com/docs/miners/scoring) and
  [ORO Bench](https://oroagents.com/docs/oro-bench) pages, read December 10;
- the public README: "each task's score (1 or 0)".

Your evidence fits this answer:
- the `"score": 0.5` fixture is local CLI output;
- `sasu_v8`'s 0.8167 is 49/60, the mean of two 30-task runs.

## 2. The rule for fork_2's forced finish

Under all-or-nothing scoring, the three endings compare as follows when the
request has fitting items:

| Ending | Score | Use |
|---|---|---|
| **B. Order every item, including an unverified line** | 1 if that line is in fact right | **When every item has a candidate that its listing does not contradict** |
| A. Order a partial basket | Always 0 | Never, unless the request allows an item to be skipped |
| C. End without a purchase | 0 | Only when some item's candidates are all contradicted, or declining is judged correct |

**Unverified versus contradicted** is the line to draw:
- **Unverified:** the listing does not state the requested value. Its chance
  of being right is above zero, so B beats C.
- **Contradicted:** the listing's own key and value conflict with the
  request, as in "red" for "black", or a multipack for "single". The line
  stays excluded.
  - Your first relaxation draft let these through and fell to 10/13
    (`finish.py`) and 4/5 (`order_gate.py`).

This is the expected-score logic of X0's D20. The X family's zero-wrong-order
strength does not bind the forks.

## 3. Actions

1. **Classify run17's two blocking lines:** the cola can that does not state
   its pack type, and the shirt for "fabric: polyester". Were they unverified
   or contradicted? Where only unverified, B was the better finish, and the 8
   goals run15 had right were recoverable.
2. **Change the forced finish** to the rule in section 2.
3. **Continue after the budget runs out.** The ceiling limits model spend,
   not steps; run17's budget ran out at steps 32 and 62 of 128.
   - While steps remain, continue code-only: read listing fields, swap a
     contradicted line, cart, do the procedure duties and check out.
   - Re-implement the pattern of X0's D21/D28 code-only finish in fork_2's
     own structure.
4. **Keep R-M1 and R-M3** (`ea1a565fa`).
5. **Judge broadly.** Judge the change on the full task set and on store
   variants, single goals included, not only on run17's baskets. Confirm that
   no contradicted line is ordered at the forced finish.
6. **fork_1:** apply the same reading at its budget stop (run27) in its next
   version.
