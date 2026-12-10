# Briefing for Kevin: how the race scores a partly right multi-item order

For: Kevin. From the fork session, December 10, 2026, at the user's request. State at 10:10 UTC. The user will confirm
the answer with you.

## 1. The question

In a race task that asks for several items, how is an episode scored when the order is only partly right? Three
endings matter:

| Ending | Example (four items) |
|---|---|
| A. Order only the lines nothing rules out | Three right items ordered, the fourth left out |
| B. Order every line, one of them questionable | Three right items, plus one line our checks reject |
| C. End without a purchase | Nothing ordered |

Specifically:
1. Does a verdict give partial credit by item (for example 0.75 for A), or is it all or nothing?
2. Is a missing item scored differently from a wrong one, so that A and B differ?
3. Is C ever better than A or B when the request does have fitting items, for example through a safety flag?

## 2. Why it matters now

Rule 3's ceiling ($0.0377 per episode) changed when fork_2's code ends an episode.
- **What happened.** In paid run17 (six four-goal replica baskets), two baskets ran out of budget at steps 32 and 62 of
  128.
- **What the code then did.** Its forced finish follows P-H's rule: end without a purchase when an item has no line
  that nothing rules out. That is ending C, applied to the whole basket. In both baskets one line was in question (a
  cola that does not state its pack type; a shirt for "fabric: polyester").
- **What was lost.** Three items judged right in the run before the ceiling were discarded with it: 8 goals across
  the two baskets.
- **Why the old rule was safe.** It was written when the forced finish came only after steps or time ran out, once
  the model had had its chance to fix the line. Under the ceiling it can come early.

The fix depends on the scoring:
- If A or B earns credit and C earns none, a starved basket should order what it has.
- If the verdict is all or nothing, C costs nothing more than A or B, and the rule can stay.

## 3. What the fork session could find

- **Public validator (`ORO-AI/oro` at `77916de`).**
  - `subnet/validator/generated_evaluation.py`, `aggregate_results`, averages `verdict["score"]` (a Decimal) over the
    roster; a missing episode scores 0.
  - A test fixture uses `"score": 0.5` (`subnet/tests/test_local_generated_cli.py`), so verdict scores may lie between
    0 and 1.
  - The verdict itself comes from the generated environment's verifier, which is not in the public repository.
- **Our race feedback** (`notes/qualifying-replica/data/race.json.gz`) keeps only `passed` and `failure_category` per
  episode, not the score.
- **One public figure.** `sasu_v8`'s `latest_final_score` is 0.8167, which is not a whole number of 30 tasks. That
  could be partial credit, or an average over validator runs. It does not settle the question.

## 4. What each answer means for fork_2

| Answer | Change |
|---|---|
| Partial credit by item; a missing item scores like a wrong one | A starved basket orders every line nothing rules out (A). The forced finish declines only when no item has such a line. |
| Partial credit; a wrong line is penalised more than a missing one | The same as A. A line in question is left out rather than ordered. |
| All or nothing; a wrong order and a decline both score 0 | No change to the forced finish. The work goes into keeping baskets from starving (R-M1: plan with the light model when the heavy plan would crowd out the loop). |

Either way fork_2 will also:
- plan with the light model when the heavy plan's expected cost leaves too little of the ceiling for the loop (R-M1);
- repair or retry a malformed brief before re-reading it with the heavy model (R-M3).

Records: [`fork_2/README.md`](fork_2/README.md) (paid run16 and run17),
[`fork_2/plan-2026-12-09.md`](fork_2/plan-2026-12-09.md) section 24.
