# fork_2 `agent_v3.py`: build log

Kept by Kevin's session under the [agent_v3 plan](update-plan-agent-v3-2026-12-11.md). The working source is
`agent.py`. It starts from v2's bytes (`e6d9c0c1…`).

**Paid runs.** These fall under the user's standing approval of the paid evaluations an update needs ("The paid
evaluations the update needs are approved. They may proceed without asking for permission. Keep an exact record of
their progress.", translated). D-F2-1 has $0.7310 left at the start (build-log-agent-v2.md).

| Run | When (UTC) | What | Bytes | Cost | Result |
|---|---|---|---|---|---|
| run35 | 2026-12-11 06:20-06:24 | R20 replica, 30 goals (`replica_eval.py --workers 4 --limit-usd 0.55 --per-episode-calls 120`) | v3 working source, `d16586b8…` (build `1aaac159a`) | $0.3688 | 28/30 (`t-a9bf915ffc` declined, `t-fa3dff6e42` request not met). **Contaminated:** the runner refused 16 calls at its spend limit, in 8 episodes (see below). No 402 from the provider. |
| run36 | same, in parallel | Six four-goal replica baskets (`fork_eval.py --replica-basket 4 --workers 3 --limit-usd 0.17 --per-episode-calls 120`) | same | $0.0812 | 2 complete, 2 incomplete, 2 declined. **Contaminated:** 54 calls refused at the runner's limit, in 3 baskets. Not usable as a guard. |

## Build (December 11, 06:00-06:20 UTC)

The working source `agent.py` is v2 plus the five packages of the plan. It is 765,785 bytes, SHA-256
`d16586b8…`. `dist/agent.py` holds the same bytes.

| Package | What changed in `agent.py` | Offline evidence |
|---|---|---|
| **E'** | **Proof.** `need_holds`, `need_stated`, `excluded_held`, `_near_holds` and `_words_held` take a `strict` flag, off by default, so every other caller keeps its behaviour. Strict means a key named exactly for the property and no word prefix; `_word_alike` inflections (embroidered/embroidery) and variant lists still count. **Overrule.** `check_overruled` requires an "about" string that equals exactly one live need (`needs_named`; an "item N:" prefix allowed) and tests every owning item's lines with the strict proof. **Fails closed** (`overrule_barred`) on empty problems, a non-list "about", a better listing named, a problem naming a listing outside the cart, a sold-out line, a wrong quantity, an unknown item, a price-cap breach, or a budget breach. Empty problems now refuse, as in v1. | `checks/overrule_strict.py` (new): **20/20**. v2 gets 5/20 (15 wrong passes: Wesley's F1-F3 and Kevin's review); v1 gets 16/20 (it never overrules). `checks/check_overrule.py` 5/5: E's labelled wrong refusals (`t-a9bf915ffc`, `t-9dd842ad5e`) are still overruled, so the plan's fallback (withdrawing E) is not taken. Wesley's `case1_full.py` now refuses, as v1 does. |
| **A''** | **(1) Plan order.** `set_lanes` keeps each lane's plan rank (`lane_rank`), and `reorder_lane` returns the lane to plan order instead of putting a question's unanswered tail first. **(2) Leads per item.** `next_ask` gives `lead_first` the item's share of the free messages, the ceiling of free messages over the items with properties left. In the late single question the share is 1. **(3) Fresh fillers.** Filler slots take properties never asked before ones already asked (`lane_asked`, recorded in `settle`), so wide questions with no answer do not repeat the same fillers. | Wesley's `lead_sim.py`, 11 cases: leads follow plan rank in every case, and no rank v1 asked is skipped. Two items with four messages ask ranks 1-4 and 1-5 (v2 skipped rank 3); wide mode leads 1, 2, 3 and asks all 8 ranks (v2 led 1, 4, 6). `checks/interview.py` 4/4, unchanged. `checks/race_shopper.py` unchanged from v2: 81% / 44% / 54%. |
| **H** | `hear` passes its reading through `named_needs`. A need whose property words (letters and digits, the agent's `_spelled` spelling) are not all in the replies is dropped, and the drop is traced (`heard_unnamed`). | `checks/heard_named.py` (new), replaying the recorded readings (probe05, probe08, probe09): all **78 true needs kept**, all **15 invented needs dropped** ("speed: quick", "latency: quick", "season: fall/winter"). |
| **P-cost** | **Projection.** `call_guess(model, messages, kind)` is the input part plus the output part, times 1.25. The input part is the characters times the model's largest observed input cost per character (`in_rate`; prior `IN_PRIOR`: Sonnet 1e-6, Haiku 6e-8). The output part is the largest output cost seen for this model and call kind (`out_seen`), or else the larger of the model's prior (`OUT_PRIOR`: Sonnet $0.012, Haiku $0.0025) and any output cost seen for the model. **Inputs.** Both parts come from each call's `cost_details` (`note_rates`). **Callers.** `heavy_guess` uses the same rule with its $0.02 floor. `fits`, `heavy_plan_fits`, `trail_models`, `dear_review` and `start_forbid` pass the call kind. **Priors.** They come from runs 25-34: Sonnet input at most 8.9e-7 $/char and output at most $0.0102; Haiku 5.4e-8 and $0.0021. | `checks/cost_replay.py` (new): 2,759 recorded calls of runs 25-34 through the agent's own code. **0 overshoots** (v2's rule: 1, run25 `t-19e695ad40`). 19 calls cost more than their projection (v2's rule: 768). 23 calls would be refused: 15 loop calls at the end of four-goal baskets ($0.029+ spent) and 8 heavy calls with large prompts. A refused heavy call falls to the light model in `think`. `checks/ceiling.py` 7/7: one case now seeds the new observed rates as well, and a run25 case was added. v2 fails the run25 case (6/7). |
| **P-gate** | `code_gate`: after a hold reply at the choose stage, the stage is recorded as asked (`gate_ok`), as the model gate does after a told or held reply. The order stage keeps asking for a changed cart, so a held order is never bought without approval. | Wesley's `choose_hold.py`: one message instead of three, and the order-stage message is kept. `checks/order_gate.py` 6/6 and `checks/process_steps.py` 8/8, unchanged. |

**All checks on the working source** (v2 → v3):
- **The 21 existing checks** pass, with identical output except as stated:
  - `budgets` 7/7, `caps` 5/5, `ceiling` 6/6 → 7/7 (new case), `evidence` 13/13, `finish` 13/13,
    `finish_rule` 6/6;
  - `interview` 4/4, `items` 5/5, `order_gate` 6/6, `picks` 8/8, `plan_room` 5/5 (only the projected amount in
    one trace changes), `refusals` 5/5;
  - `process_steps` 8/8, `twin_keys` 4/4, `check_overrule` 5/5, `choose_told` 6/6, `decline_verify` 9/9,
    `late_buy` 4/4, `reading` 9/9, `decline_tasks` 3/3, `near_hold_cases` 8/8.
- **The new checks.** `overrule_strict` 20/20, `heard_named` passed, and `cost_replay` with no overshoot.

**Build gate** (`forks/fork_1/build_fork.py --line fork_2 --all-public`): `ok`.
- 765,785 bytes, `agent_main` present.
- No security fault, identity finding, team identity or explanatory text.
- Similarity: `sasu_v8` structural Jaccard 0.846 (v2 0.859); `similarity_ok`.
- Team originality (`team_check.py`): at most 0.012, 0 identical functions, 0 shared prompt paragraphs.

## Paid guards run35 and run36: contaminated by the runner's spend limit

**The cause.**
- To stay inside the $0.731 left in D-F2-1, the runs were given limits of $0.55 and $0.17. v2's runs had $1.2 and
  $0.9.
- The runner (`paid_eval.py`, `Budget.reserve`) reserves, before each call, an upper estimate: the prompt plus the
  whole `max_tokens` at a conservative price. It refuses the call when spend plus all in-flight reservations plus that
  estimate would pass the limit.
- With four workers, several in-flight Sonnet reservations passed the low limit late in the run. Actual spend was far
  below it ($0.369 and $0.081).
- A refused call reaches the agent as "no response (network error or timeout)" and is logged as `llm_fail`.

So these refusals are the run's setting, not the agent's spend check.

**What is still clean.**
- **run35.** 22 episodes had no refused call. 21 are correct.
- **The clean loss.** `t-a9bf915ffc` had no spend skip, no overrule and no dropped need. Its plan and first cart
  differed from v2's run by model variation:
  - The check correctly refused a dearer listing as not the cheapest (about "", better: the labelled listing).
  - The loop then carted another listing, and v1's `late_ruled_decline` ended the episode at step 38 of 38.
  - The same task was lost the same way with v1 (run27) and package A (run29). It is not attributed to v3's changes.
- **The 8 episodes with refused calls:** `t-6d9462687c`, `t-b47de9595e`, `t-cfa0144fb0`, `t-dea5de2a48`,
  `t-e0ee1dc390`, `t-e622afe641`, `t-fa3dff6e42` (lost) and `t-fc0b16b797`.
- **P-cost in run35.** It skipped two heavy reviews (`dear_review_skipped`; v2's run33 skipped one). No episode
  exceeded $0.0228. In run36 the largest was $0.0183.

**Spend.** run35 and run36 cost $0.4500. D-F2-1 spend is now $4.7190, leaving $0.2810. A clean rerun needs the
runner limits v2 used ($1.2 and $0.9, with expected actual spend about $0.5), which D-F2-1 cannot cover. The plan
requires the user's word for more budget.

