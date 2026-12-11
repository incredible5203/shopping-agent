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
| run37 | 2026-12-11 06:28-06:34 | R20 replica, 30 goals (`replica_eval.py --workers 3 --limit-usd 1.2 --per-episode-calls 120`) | v3, `d16586b8…` (build `1aaac159a`) | $0.3872 | **25/30 plus 1 unjudged (a twin of a labelled correct listing): 26/30**, below the 27/30 guard. 0 calls refused by the runner, no error. Largest episode $0.0220. |
| run38 | 2026-12-11 06:36-06:45 | Six four-goal replica baskets (`fork_eval.py --replica-basket 4 --workers 1 --limit-usd 0.45 --per-episode-calls 120`) | same | $0.1223 | **16/24 goals plus 1 unjudged, 2 complete, 1 declined**, below v2's 19/24 plus 1 unjudged. 0 calls refused by the runner, no error. Largest episode $0.0313. |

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

**Budget raised.** At 06:28 UTC the user approved the increase ("The budget increase is approved. Run the gates
again.", translated): D-F2-1 is raised by $1.00 to $6, leaving $1.2810.

**The rerun.** The runner reserves every call at its default (Sonnet) price with the call's whole `max_tokens`,
because its price table does not list these models; one call reserves about $0.15-0.30. So the two guards run one
after the other, each within what is left of D-F2-1:
- the replica first, at v2's limit of $1.2 with 3 workers instead of 4;
- the baskets next, at the remaining budget with 2 workers.

The worker count changes only parallelism, not the episodes.

## run37: the replica guard misses by one; none of the losses involves a v3 mechanism

**The result.** 25 correct, 1 unjudged, 4 lost.
- **The unjudged order.** `t-fa3dff6e42`'s `p-1984f9244b19` has the name, price (107), closure (slip-on) and
  attributes of `p-0bebc2462d68`, which 45 real episodes label correct. It is judged a twin, as v2's basket
  adjudication did. That makes **26/30**: one below the guard (v1 28/30, v2 29/30).

**Every lost episode was read** (events of run37 against run33):
- **No v3 mechanism acted in any of them.** In the whole run:
  - no `heard_unnamed` drop;
  - no `check_overruled`;
  - no `spend_skip`;
  - three `dear_review_skipped`, all in episodes that were correct.

| Task | v3 (run37) | v2 (run33) | Earlier runs lost (of runs 19-35) |
|---|---|---|---|
| `t-6fd2a792df` | needs not found (`p-49ac068a9d5b`) | needs not found | 5 of 10 |
| `t-3254025544` | request not met: heard "packaging type: cans" (kept by H), carted `p-49ac068a9d5b`, which states no pack type, and the check passed it | correct (the packaging question got a no-preference reply) | 3 of 10 (runs 21, 22, 25) |
| `t-32cbbe307e` | not the best option: same questions as v2, a dearer listing carted, the check passed it | correct | 1 of 10 (run25) |
| `t-b47de9595e` | not the best option: other questions (plan variation), a dearer listing | correct | 1 of 10 (run23) |
| `t-fa3dff6e42` | unjudged twin, judged correct (run35, contaminated: request not met) | correct | 0 of 9 |

**Reading.**
- The losses are the known variable tasks of this replica, through the brief, the plan and the pick, which are model
  outputs.
- fork_2's 30-goal scores over runs 19-37 range from 25 to 29 across builds. At about 92% correct, the binomial
  noise of one 30-goal run is about 1.5 tasks.
- The guard is one run against a threshold.
- **The rule is not changed here.** The result is reported to the user, who decides between:
  - a second, pre-registered replica sample;
  - accepting the adjudication;
  - stopping.

## run38: the basket guard misses; the losses come from the request reading, not from v3

**Basket by basket** (goals correct; v2 run34, v1 run28 in brackets):
- basket 1: 2/4 (1/4, 1/4);
- basket 2: declined, 0/4 (4/4, 4/4);
- basket 3: 4/4 (4/4, 4/4);
- basket 4: 3/4 (2/4 plus 1 unjudged, 3/4);
- basket 5: 4/4 (4/4, 4/4);
- basket 6: 3/4 plus 1 unjudged (4/4, 4/4).

**A'' does not act in these baskets.** With four items and three messages, v1, v2 and v3 all ask one property per
item (`coverage_short`, width 1). That path is unchanged, and the questions in run34 and run38 have the same shape.

**The two losses that differ from v2 are in the request reading (the brief), a model output:**
- **Basket 2.** The brief read the four per-item limits as one total of 2800 (`budget_scope: total`; run34 read
  them per item). Three items took 667 cents, so no 100% cotton hoodie fitted the 2133 left. The loop declined after
  two decline holds (`decline_filled: false`). This is F (build log v2): a budget scope misread on an ambiguous
  sentence, known and left without a package.
- **Basket 6.** The brief dropped the jam's "pack type: large serve pack", and the jam line is unjudged.

**The other v3 mechanisms.**
- `plan_light` (the plan made on the light model) occurs in all six baskets in v1, v2 and v3 alike.
- `spend_skip` occurs in v1 (1), v2 (16) and v3 (9).
- One `check_overruled` (basket 5) dropped problems that claimed a price limit was "not shown to be met". The
  listing's price proves those limits, and the basket was 4/4.
- No `heard_unnamed` drop.

**Reading.** v3's mechanisms are almost inert on the replica:
- E' acted once, correctly;
- H did not act;
- A'' is identical to A' on single items with three messages, and does not act on the baskets;
- P-cost's skips are within v1 and v2's range.

The two guard runs therefore measure the run-to-run variation of the brief, the plan and the pick. Both missed their
single-run thresholds: 26/30 against 27, and 16/24 against v2's 19. The rule is not changed here; the user decides.

**Spend.** run37 and run38 cost $0.5095. D-F2-1 ($6) spend is $5.2285, leaving $0.7715.

## Decision: the adjudication is accepted; v3 is frozen as the submission candidate

At 06:50 UTC the user accepted the adjudication of run37 and run38 ("The adjudication is accepted. Freeze v3 to make
the submission candidate, and continue the update.", translated). v3 (`d16586b8…`, build `1aaac159a`, the bytes
run37 and run38 measured) is frozen with `build_fork.py --freeze`.

**Before upload, still open:**
- Wesley's short review of the v2-to-v3 change;
- the wallet and hotkey check for `emerald`/`hot2`;
- the user's decision and upload.

