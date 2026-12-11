# fork_2 `agent_v3.py`: build log

Kept by Kevin's session under the [agent_v3 plan](update-plan-agent-v3-2026-12-11.md). The working source is
`agent.py`. It starts from v2's bytes (`e6d9c0c1…`).

**Paid runs.** These fall under the user's standing approval of the paid evaluations an update needs ("The paid
evaluations the update needs are approved. They may proceed without asking for permission. Keep an exact record of
their progress.", translated). D-F2-1 has $0.7310 left at the start (build-log-agent-v2.md).

| Run | When (UTC) | What | Bytes | Cost | Result |
|---|---|---|---|---|---|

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
