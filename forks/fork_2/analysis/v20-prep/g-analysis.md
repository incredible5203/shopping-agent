# G: question allocation on baskets — what can be judged now, and what cannot

December 15, 2026, Anthony's builder session, for the v20 plan. No paid call was made.

## The claim and its evidence

Codex's v19 analysis, section 2, measured three things on v19's six-goal runs (K6, 16 baskets):
- all 16 opening questions paired two fields and drew a pacing reply;
- three messages reached two distinct goals per basket;
- of 19 missed held-back needs, 13 had no message routed to their goal.

It proposes ranking the next field to ask by whether its answer would change a viable choice, and honouring an
explicit one-at-a-time rule on the first turn. The figures are reproduced
([recount](../../../../notes/review-fork2-v19-wesley-2026-12-15/out-anthony/recount_codex_rerun.out)).

## Why it cannot be judged on the current cells

**The K cells measure the cell as much as the agent** (Wesley's v18 review,
[F4](../../../../notes/review-fork2-v18-wesley-2026-12-14/f4-root-cause.md), section 7):
- **Its shopper refuses every list for pace.** In races, 9 of 15 worlds pace, 6 do not, and where one paces, half
  the pairs are answered.
- **It refuses a one-name question about an item whose own name holds "or"** ("sweatshirt or hoodie") every time.
  A race refuses one 11% of the time.
- **Its basket verdict has no price for hearing.** A race fails an order placed with a point unasked; the cell
  judges lines only.

**So any change toward single questions would win on K6 by construction** (F4, point 4 of "For the agent").

**In races the fork hears as the field does** (F4, section 7). The loss is arithmetic that every agent meets: one or
two points on different items, two or three messages.

## What is ready now (I3, free)

**New opt-in cells** in the replica, none of which changes a default
([variants_check.out](i3/variants_check.out), 6 of 6; [default digests](i3/default_digest_after.out) equal to the
[digests before](i3/default_digest_before.out)):

| Cell | Variants | What it repairs |
|---|---|---|
| `KLn` (lists answered) | `race48_contract,subject_shopper,no_pacing,not_followed,tied_budgets,ask_rule` | no pacing; "did not follow" for a name held nothing (race: 89%); each goal's amount tied to its item (F2); a point unasked fails the goal (the race's rule), with points asked, led and heard reported |
| `KPn` (pacing half) | `race48_contract,subject_shopper,list_names,pacing_half,not_followed,tied_budgets,ask_rule` | a pair refused for pace half the time; an item's own "or" not counted as a list; the rest as `KLn` |

[`run_cell_v20.sh`](run_cell_v20.sh) runs them. It is `run_cell_v18.sh` with these cells added and the key file
required.

## The candidates, and how each is judged

| Candidate | Source | Expected size | Judge |
|---|---|---|---|
| g1. Name the item in a question without its "or" or a comma | F4, point 3 | 2-3% of one-name questions are lost to pace in races for it | `KPn` with and without (`list_names` off shows the replica's old bias) |
| g2. One name a message where the budget is two messages (H1) | F4, point 4 | where a world paces, both questions are answered and each reveals the point it names 87% of the time; where lists are answered, the pair is better (a second name at 70%) | **the user's decision.** It leans on a regularity of the worlds seen. `KLn` against `KPn` shows both sides |
| g3. Rank the next field by whether its answer changes a viable choice (Codex) | Codex's section 2 | not known | `KLn` and `KPn`, after their baselines |

## The order

1. **The baselines on the repaired cells** (paid; the user's word).
   - v19 and the source arm on `KL4`, `KL6`, `KP4` and `KP6`, at seeds 0-3: 32 runs.
   - At v19's six-goal cost (about $0.10 a run), about $3.20, with limits of $0.30 a run.
2. **The trial arms g1 and g3** against v19 on the same cells and seeds (paid), with bars registered before the runs.
3. **G joins a build only through that judge.** Until then the v20 plan keeps G out.
