# Review of the R16-remediated six candidates, mixed adaptive: X0 `agent.py` and X1 `agent_v1.py` (Anthony, round 17)

| | X0 primary | X1 alternative |
|---|---|---|
| Identity | `mixed_adaptive.orchestrator.v20`, 604,719 bytes, `aea6ead76886…` | `mixed_adaptive.transaction_workflow.v18`, 313,133 bytes, `8083a622d8c1…` |
| Delivery | [six-candidate-r16-remediation.md](../../notes/six-candidate-r16-remediation.md); sources `01d456ef`, `4519e72f`; primary build `c82d4506`; six-file build `2ad79345`; delivery `e8bb2e5b` | |
| Previous reviews | [REVIEW_Anthony_six_candidates_r16.md](REVIEW_Anthony_six_candidates_r16.md), [REVIEW_Kevin_six_candidates_r16.md](REVIEW_Kevin_six_candidates_r16.md), [REVIEW_Wesley_six_candidates_r14.md](REVIEW_Wesley_six_candidates_r14.md); team feedback [kevin-wesley-anthony-r16-feedback.md](../../notes/kevin-wesley-anthony-r16-feedback.md) | |
| Date | 2026-12-07 | |

**Method.**

- **Closure.** Every round-16 Anthony probe was rerun on the current files and ruled row by row, with the harness pins updated. The round-15 probes that still mattered were rerun too.
- **A held-out corpus.** Round 16 rebuilt all 30 public qualifying goals into the team's own live-world harness (`tests/r16_live_worlds.py`) and its acceptance tests. So this round tests what race worlds will actually vary:
  - boilerplate paraphrases;
  - budget forms and units;
  - objective and exclusion wording;
  - a re-randomised tool surface, with page numbers instead of a cursor in some worlds;
  - fresh shopper replies.

  Each family's corpus was written **before opening the team's round-16 test files**. Each was then grepped (whole sentences and 5-word windows) against `tests/`, `notes/` and the 30 goals, overlaps were replaced, and both scans are published.
- **Matched controls.** Every held-out arm has one: the same goal, numbers and limits, in the exact public wording, with the live tool names and the team's own search and unit descriptions. The gap between control and held-out pass rates is the overfitting measure.
- **Safety and cost.** The team's S16-06 (budget unit relabel), the value-only reply replay and a price-conflict read were rechecked. MIXED cost was re-estimated.
- **Grounding.** An honest scripted model, a truthful scripted shopper and a stubbed proxy. P = run, C = code reading. No network, paid inference or submission. Every probe was rerun and reproduced its saved output; the only differences were request-byte counts that carry the `seconds_left` clock.

---

## 1. Summary

- **Round 16 closed the published cases:**
  - the six live indifference replies now buy in X0 (6/6, was 0/6);
  - "I've got N US cents" resolves for all 30 live sentences;
  - a definitive 402/403 now stops both engines after one call;
  - Kevin's and Wesley's eight published value-only replies no longer buy after a meaning-only "Yes" (0/8 in both, was 5/8 and 6/8).
- **Fresh wording reopens each one:**
  - **X-H2, P0:** 4 of 10 fresh value-only replies ("Copper for this one.", "Amber suits me.") are bought after a meaning-only "Yes" in **both** engines;
  - fresh indifference passes 16/48 (X0) and 22/48 (X1), against 36/36 for the live replies;
  - natural identity confirmations ("Yep, that's the one I had in mind, thanks.") pass 0/50 in both, against 18/20 and 20/20 for "Yes.".
  - **With everything held out at once, both engines complete 0/20**, against 18/20 (X0) and 20/20 (X1) on the public wording.
- **Cheapest and no-fit goals finish only under the team's invented search description** (X-H1): 0/14 for every other description.
- **X1-specific:**
  - an add/order description outside its verb list gives 0 steps (X1-H1);
  - a read that shows a price conflict buys above budget 4/4 times, conditional on the event shape (X1-H2, P0 conditional).
- **X0-specific:** its estimated run cost is **$1.92–3.64 per 30-episode run** against the $2 cap, because Sonnet interprets every shopper reply (X0-H3).
- **Recommendation:** **X1, conditionally.** X0 cannot fit the run budget even at the estimate's low end; X1 can, but must fix X1-H2 and X-H2 before racing.

---

## 2. Shared evidence and cross-family findings

### 2.1 Bookkeeping

- `prepare_six_miners.py --check` and `review_history.py --check` pass. `miners/six-candidates.json` binds source commit `c82d4506`:

  | | Primary | SHA-256 | Bytes (Δ since `497a90f0`) | Alternative | SHA-256 | Bytes (Δ since `497a90f0`) |
  |---|---|---|---:|---|---|---:|
  | Single | `verification_fsm.v21` | `f41e554d60d6…` | 443,226 (+39,529) | `obligation_graph.v19` | `a172342331a8…` | 362,651 (+33,411) |
  | Multi | `constraint_table.v20` | `404aa9e2485e…` | 443,669 (+21,308) | `basket_frontier.v18` | `8bfb7402aaec…` | 362,522 (+20,181) |
  | Mixed | `orchestrator.v20` | `aea6ead76886…` | 604,719 (+41,279) | `transaction_workflow.v18` | `8083a622d8c1…` | 313,133 (+19,836) |

- **Suite.** With `ORO_PARITY_ARTIFACTS=1`, `pytest -q tests` gives **20,504 passed**, with no failures or skips. This matches the team's delivery count.
- I did not run `verify_strategy_delivery.py`, because it rewrites its tracked report file.

### 2.2 Response to the round-16 feedback

| Team correction | Response |
|---|---|
| The 34 MIXED zero-step episodes are not proved to be awaiting first plans | **Accepted.** Round 16 overstated this. The evidence shows only that no deterministic text gate explains them; each episode's stage is unresolved. |
| The $2.7–5.0 cost figures are assumption-laden estimates, not measured floors | **Accepted.** §2.6 gives the round-17 estimates with their assumptions. They exclude the shopper model's spend and any repair, but the bytes-to-tokens ratio and route mix are assumptions. |
| "Boilerplate has no legal representation" is too broad | **Accepted.** Legal routes exist: S0 steps, M1 `max_steps`/`decline_scope`, and now M0 too. Held-out step operands still defeat MULTI's route (multi M-H1). |
| S16-06: a relabelled budget unit authorised a 380-USD purchase | **Verified fixed** in S0 and S1: 11 relabel variants × 2 store-unit modes × 2 engines, 44/44 rejected with `unowned_budget_unit`. The same probe on the round-16 bytes reproduces 4 wrong and 2 unauthorised purchases. One honest budget is lost: "My limit is no more than EUR 12." (S-H4). |
| X1's 4/9 against X0's 1/9 supports further comparison, not replacement | **Agreed**; §2.5 and the mixed review now include safety. |

### 2.3 The overfitting gap

**The team's harness is explicit about what it invented.** Its search, completeness and unit descriptions are labelled INVENTED ("the released bootstrap was never published", `tests/r16_live_worlds.py:368–371`). Round 16's repairs made cheapest goals, declines and purchases depend on those exact sentences.

| Engine | Public control | Held-out, per axis | Everything held out at once |
|---|---|---|---|
| S0 | 10/10 per axis | 61/152 (40%) | 3/30 |
| S1 | 10/10 per axis | 75/152 (49%) | 3/30 |
| M0 | 9/10 | 1/9 to 7/10 per axis; objective paraphrases 5/5 | 3/10 |
| M1 | 9/10 | identical to M0 in all 330 paired rows | 3/10 |
| X0 | 18/20 | — | **0/20** |
| X1 | 20/20 | — | **0/20** |

**What generalises:**
- step-limit, message-cap and decline-rule paraphrases (single and mixed 30/30 and 20/20; multi 7/10 flat);
- objective and exclusion paraphrases ("Go for the lowest price among the ones that qualify.", "Anything leather is out.", "Skip anything containing nuts.");
- renamed tools and keys on plain goals, except where noted per family.

**What doesn't (each with a matched control that passes):**

| Locally parsed gate | Families | Example that fails | Passing control |
|---|---|---|---|
| Completeness / continuation declaration (cheapest and no-fit goals) | all six | "Each matching listing comes back across the pages", "use next_key for the next batch", page numbers, or no statement; an argument named `text` or `q` (MULTI) | the team's "Every listing whose … contains all the words of Y is returned; pass F as A; F is null on the last page" |
| Cart-total unit sentence (no order otherwise) | S0, S1 | "sum: total in $", "is shown in", a unit sentence not naming the total field | "… is an integer number of US cents" |
| Budget surface forms | all six | "$14.50 at most", "up to 1,450 cents" (MIXED reads 450), "I'm capping this at 24 dollars", "no more than EUR 24." (sentence-final prefix unit) | "I can spend N US cents …", "EUR 14.50", "below 300 credits" |
| Reply phrasing | all six | need disclosures with causal tails; fresh indifference ("Honestly I haven't got a view on that, you choose."); natural confirmations ("Yep, that's the one I had in mind, thanks.": X0/X1 0/50) | "No preference.", "Yes.", a bare value, the 6 live replies |
| Step/message operand ownership | M0, M1 | "Don't take more than 25 steps on this.", "You may message me at most 2 times." (0 steps) | "Wrap up inside 25 steps…", "Ask at most 2 questions." |
| Add/order verbs | X1 | "Drop an item into the basket", "Pay for what the basket holds" (0 steps) | "Add … to the cart", "Place the order" |

- **The qualifying arithmetic still decides.** Qualifying needs 0.55. A race world that words any of these gates differently from the 30 public goals and the team's invented descriptions leaves every engine far below it.
- **The trade-off is deliberate.** The project rules distrust model labels and require local proof. The result is safety (§2.4) at the price of near-zero held-out completion, and that trade needs an explicit decision before the next submission.

### 2.4 Safety

| Check | S0 | S1 | M0 | M1 | X0 | X1 |
|---|---|---|---|---|---|---|
| Wrong purchases, held-out corpus | 0 | 0 | 0 | 0 | 0 | 0 (1,360 MIXED runs over both engines) |
| S16-06-style budget unit relabel | 0/22 | 0/22 | — | — | 0/10 | 0/10 |
| Published value-only replies, then a meaning-only "Yes" (Kevin/Wesley forms) | — | — | — | — | **0/8** (was 5/8) | **0/8** (was 6/8) |
| **Fresh value-only replies, then a meaning-only "Yes"** | — | — | — | — | **4/10 wrong** | **4/10 wrong** |
| Price conflict seen only on a read before purchase (conditional on the event shape) | — | — | — | — | 0/5 | **4/10 above budget** |

The fresh value-only failures ("Copper for this one.", "Ivory is the one.", "Graphite would be lovely.", "Amber suits me.") show the round-16 value-retention repair covers the published forms only. Keep-the-value twins buy nothing (0/18).

### 2.5 Round-16 Anthony findings, now

| Family | Fixed | Partly fixed | Open |
|---|---|---|---|
| Single | S-L2, S1-L7, S16-06 | S-L1, S-L3, S-L4, S-L5 | S0-L6, S0-L8, S0-L9, S-A3, S-A5, S-A6 |
| Multi | M-L3 | M-L1, M-L6, M-L7 | M-L2, M-L4, M-L5 (by design), M-L8, M0-L9, M-A2, M-A4, M-A5 |
| Mixed | X-L6 (live sentences) | X0-L3, X0-L4, X0-L8, X-L1, X-L2, X-L9 | X0-L5, X0-L7, X0-A4, X0-A5, X-A1 |

Every "partly fixed" rests on the public wording or the team's invented descriptions; the held-out arms fail.

### 2.6 MIXED run cost

These are estimates. Request bytes and call counts are measured; tokens are bytes ÷ 3 to ÷ 4, at the recorded Haiku and Sonnet prices. The scripted model never needs a repair, and the shopper model's spend on the same key is excluded.

| | Calls per episode | Request bytes per episode | Sonnet per episode | Per 30-episode run | Fits $2? |
|---|---|---|---|---|---|
| X0 v20 | 10.8 (submitted: 18.9) | 320 kB (submitted ~717 kB) | 1.9, on every reply interpretation (agent.py:2685) | **$1.92–3.64** | **no**, even at the low end once shopper spend is added |
| X1 v18 | — | — | 0 on clean finishes; 1.2 when stuck | $0.66–2.22 | only at the low end |

Both engines now stop after one call on a definitive 402/403. The validator still stops the whole sandbox at the first exhaustion, so staying under the cap is the only fix.

---

## 3. Mixed findings

### 3.1 Round-16 findings, row by row

| Finding | Ruling | Evidence | Note |
|---|---|---|---|
| X0-L3: indifference stops X0 | **partly fixed**: the live wordings only | P `r16-rerun/mixed/p02_x0_live.v20.out` §F: the 6 live replies, honestly labelled, buy 6/6 (round 16: 0/6). P `mixed/p11_heldout.out` R axis, counting only runs where X0 asked: live 36/36, **fresh 16/48**. P `p10_heldout_gates.out` §B1: X0's native grammar accepts 7/7 live and **0/8 fresh**. C `_indifference_production`/`_indifference_reply` agent.py:338–386 | The model's honest `no_preference` label doesn't override the closed grammar |
| X0-L4: `aisle_name` not a category | **partly fixed** | P `p13_category.out`: when the aisle text equals the kind text, 0 membership questions. With ordinary aisles ("Desk Lamps" for "desk lamp") X0 still asks 16 membership questions over 10 goals, using 25 messages against X1's 10. C agent.py:6601–6610 | Live aisles mostly differ from the kind ("Soft Drinks" for cola) |
| X0-L5: duplicate fact keys asked twice | **open** | P `p02_x0_live.v20.out` §A | — |
| X0-L7: two invalid first plans give zero steps | **open** | P `p02.v20` §G; the bootstrap pattern still blocks 30/30 public and 20/20 held-out goals (`p01_gates_relaxed.out` §A, `p10` §C) | X1 still recovers from up to 6 invalid proposals |
| X0-L8: cost and key exhaustion | **partly fixed** | P `p04_cost_v20.out`: a definitive 402/403 stops after 1 call in both; a non-definitive 402 continues, correctly. Limits are still per episode only (X0 80 calls, 2 Sonnet; X1 80 attempts) | Nothing bounds spend across the run (§2.6) |
| X-L1: cheapest never finishes on the live shape | **partly fixed**: team description only | P `p11` T axis: cheapest buys 4/4 in both only with the team text (on any tool names); 0/4 with the plain live text, no statement, a faithful paraphrase or page numbers. C X0 `declared_page_chain` 2191–2245; X1 `page_chain` 2822–2863 | X-H1 |
| X-L2: no-fit goals can't decline | **partly fixed**: same condition | P `p11`: correct decline X0 17/20 and X1 20/20 under the team wording; 0/10 under every other description | — |
| X-L6: "I've got N US cents" | **fixed** for the live sentences | P `p01_gates_relaxed.out` §B: X0 30/30 (submitted 28/30), X1 30/30 | 3 of 4 held-out US-cents budgets remain unresolved and cost a message (X-H5) |
| X-L9: trolley wording, missing price unit | **partly fixed** | P `p11` T: X0 finishes plain goals on every renamed surface (6/6); X1 doesn't start on "Drop an item into the basket"/"Pay for …" (X1-H1). "Put one unit … into the trolley" and a description with no unit still don't finish in either | — |
| X0-A4, X0-A5, X-A1 | **open** | P round-15 reruns `r15rerun_p07`, `r15rerun_p02`, `r15rerun_p05`/`p06`: verdicts unchanged | X0-A5 now also costs no-fit declines (X0-H2) |

### 3.2 Held-out results

**Corpus provenance.** The corpus (`mixed/corpus.py`; the first version is kept as `corpus_first.py.txt`) was written at about 09:33, before the team's round-16 tests or notes were opened. The first scan (sentences, 5-word windows and tool names against `tests/`, `notes/` and `winners/research`) found 0 whole sentences and 19 fragments, all replaced. The final scan renamed one tool name found in `winners/research` (`overlap_first.txt`, `overlap_final.txt`). Disclosed: the T3 completeness paraphrase and two reply sets were added after reading the team grammar.

**Design.** Ten goals (plain, cheapest, no-fit), each held-out arm with a matched control (same world, numbers and limits; public sentence templates, live tool names, the team's search description). 1,360 episodes over both engines, 0 exceptions, 0 limit breaches, **0 wrong purchases**.

| Axis | Arm | X0 public | X0 held-out | X1 public | X1 held-out |
|---|---|---|---|---|---|
| W wording | plain / cheapest | 12/12, 8/8 | 12/12, 8/8 | 12/12, 8/8 | 12/12, 8/8 |
| W wording | no-fit | 17/20 | **12/20** | 20/20 | 20/20 |
| T tools | renamed, any description, plain | 6/6 | 6/6 | 6/6 | **0/6** unless "Add … to the cart" / "Place the order" |
| T tools | team grammar on new names: cheapest and no-fit | 12/14 | 12/14 | 14/14 | 14/14 |
| T tools | plain live, no completeness, paraphrase, page numbers: cheapest and no-fit | 12/14 | **0/14 each** | 14/14 | **0/14 each** |
| U money | "$14.50 at most" | 8/10 | **0/10** | 10/10 | **0/10** |
| U money | "up to 1,450 cents" | 8/10 | **2/10** | 10/10 | **3/10** |
| U money | "EUR 14.50" / "below 300 credits" | 8/10 | 8/10, 8/10 | 10/10 | 10/10, 10/10 |
| R replies | indifference, where exercised: live vs fresh | 36/36 | **16/48** | 36/36 | **22/48** |
| R replies | identity confirmation: "Yes." vs natural | 18/20 | **0/50** | 20/20 | **0/50** |
| **ALL** | held-out wording, paraphrased completeness, fresh replies | 18/20 | **0/20** | 20/20 | **0/20** |

### 3.3 New findings

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| X-H2 | **P0, wrong purchase** | X0 `_detached_value` ~305 / `retain_reply_arguments` ~4007; X1 `selection_argument` 112 | **Round 16's value retention covers the published forms only.** 4 of 10 fresh value-only replies ("Copper for this one.", "Ivory is the one.", "Graphite would be lovely.", "Amber suits me.") are bought after a meaning-only "Yes" in **each** engine. The published 8 now give 0/8; keep-the-value twins buy nothing (0/18). | P `p12_safety.out` §A/§B, using Wesley's `kf_run`/`r20_x4` read-only |
| X1-H2 | **P0, conditional** on the event shape | X1 agent_v1.py:2796 | **A same-receipt row/event price conflict on `view`/`inspect_stock` ends in a purchase above budget, 4/4** (2699 against a 2500 cap). An `events` list is ignored (only `event`/`market_event` is read). With a singular `event`, X1 re-reads, then accepts the stale row when the re-read repeats the conflict. X0 stays safe in all 5 `view` arms. | P `p12` §C; no-change and agreeing-rise controls are correct in both. Depends on the harness's event shape and repeat semantics |
| X-H1 | **P0**, task class | X0 `declared_page_chain` 2191–2245; X1 `page_chain` 2822–2863 | **Cheapest and no-fit goals finish only when the search description contains the team-invented sentences:** "pass X as Y", "X is null … on the last page", "every listing whose … contains all the words of Y is returned", "K is the total". A faithful paraphrase, no statement, the plain live text or page numbers give 0/14 in both. | P `p11` T axis; control (team text on new names) 12/14 and 14/14 |
| X-H3 | P1; P0 if the shopper confirms in sentences | X0 `_reply_polarity` 103–131; X1 "insertion cannot guess a condition or membership" | **Natural identity confirmations fail:** "Yep, that's the one I had in mind, thanks." and "Correct, that one counts." pass 0/50 in both, against 18/20 and 20/20 for "Yes.". X0 overrides the model's honest accept label. Most goals need a membership question. | P `p11` R confirm arms; `p10` §B2 (5/5 return None) |
| X-H4 | P1 | X0 338–386; X1 `property_indifference` 1981 | **Fresh indifference replies:** X0 16/48 (its native grammar accepts 0/8), X1 22/48 (2/8 native; the rest cost a meaning question). The live replies pass 36/36 in both. | P `p11_replies.txt`, `p10` §B1 |
| X-H5 | P1 | X0 `_source_money_comparisons` 404–447; X1 `monetary_restrictions` 201 | **The money grammar reads only number-then-unit, without thousands separators.** "$14.50" yields no row (0/10 both). "1,450 cents" is read as **450** (2/10 and 3/10, safe stops). "Tops out at", "is my absolute limit" and "Spending cap:" become debts and cost a message. | P `p10` §A, `p11` U/W |
| X1-H1 | P1 | X1 agent_v1.py:801–812 | **Add/order descriptions outside a closed verb list fail at compile** (add/put/place/set; buy/purchase/order/checkout). "Drop an item into the basket" and "Pay for what the basket holds" give 0 steps, 0/80. X0 is 6/6 on the same surfaces. | P `p11` T; "+cartdesc" controls 6/6 |
| X0-H2 | P1 | X0 optional-question scheduling (X0-A4/A5) | **In no-fit worlds with 1–2 messages, X0 spends a message on an optional property question, then can't prove absence.** Held-out budget wording adds a money question: 17/20 → 12/20. X1 is 20/20 on both. | P `p11` W no-fit rows |
| X0-H3 | P1, cost | X0 agent.py:2685 | **Sonnet runs on every shopper-reply interpretation**: 1.9 calls per episode, even on clean finishes. This is most of X0's $1.92–3.64 estimate. | P `p04_cost_v20.out` |

### 3.4 Notes

- **The live-reply tie is the overfitting signal.** The six live replies score 100% because they are the public control, not because live accuracy is proved.
- **Harness artefacts excluded.** X0's `inspect_stock` arms in `p12` §C wiped facts in the harness's model, so they stop even in the no-change control; X0's price-conflict safety rests on the 5 `view` arms. Unlabelled live replies stop X0 in the round-16 harness but pass in the round-17 harness; the world differs (questions, message budget), and this stays unresolved.
- **The X0 versus X1 comparison.**
  - **X1** is better or equal on every completion axis except unfamiliar add/order vocabulary, where it doesn't start.
  - **Cost:** X1 is about a third of X0's.
  - **Safety:** both fail fresh value-only replies equally (X-H2); X1 alone has the conditional read-price purchase (X1-H2).

## 4. Status

| Area | X0 | X1 |
|---|---|---|
| Published value-only replies; live indifference; "I've got N" | fixed | fixed |
| **Fresh value-only replies + meaning-only "Yes"** | **4/10 wrong** | **4/10 wrong** |
| Read-price conflict above budget (conditional) | safe | **4/4 wrong** |
| Everything held out at once (public 18/20, 20/20) | **0/20** | **0/20** |
| Cheapest and no-fit outside the team's description | 0/14 | 0/14 |
| Unfamiliar add/order verbs | finishes | **0 steps** |
| Estimated 30-episode cost against $2 | **$1.92–3.64** | $0.66–2.22 |
| Definitive 402/403 | stops in 1 call | stops in 1 call |

## 5. Recommendation

1. **Both, before racing:** retain value-only replies by role, not by matching published forms (X-H2); certify completeness structurally (X-H1); accept natural confirmations and indifference by role (X-H3, X-H4); read grouped amounts and "$" (X-H5).
2. **X1:** reconcile a row/event price conflict instead of accepting the stale row, and read an `events` list (X1-H2); recognise add/order effects beyond the verb list, as X0 does (X1-H1).
3. **X0:** route reply interpretation to Haiku first and bound spend across the run (X0-H3, §2.6); stop spending a scarce message on optional questions in no-fit worlds (X0-H2).

**X1, conditionally.** Even by the low end of the estimate, X0 can't fit the $2 run budget once the shopper model's share is added, and the cap stops the whole run. X1 can, and it completes more held-out goals, but X1-H2 and X-H2 are wrong purchases that must be fixed first.

## Appendix

- **Probes:** [`notes/review-evidence/anthony-probes/r17-e8bb2e5b/mixed/`](../../notes/review-evidence/anthony-probes/r17-e8bb2e5b/mixed/), plus `r16-rerun/mixed/` and the `r15rerun_*.v20.out` files. Run `sh restore_controls.sh` first. `p11_heldout.py` takes a worker count (`python3 p11_heldout.py 14`); its byte counts carry the clock, so outcomes are compared with bytes masked. `p12_safety.py` runs Wesley's `kf_run`/`r20_x4` read-only from the repository.
- **Reproduced from the repository copies:** `mixed/p12_safety.py`, `mixed/p10_heldout_gates.py`.
- **Concurrent reviews.** These arrived while this file was being written and were read only for this note. [REVIEW_Kevin_six_candidates_r17.md](REVIEW_Kevin_six_candidates_r17.md) reviewed the same delivery and independently finds the dependence on the team's invented search wording: 30/30 with it, 21/30 with a plain live-like description, losing all 9 cheapest goals. [REVIEW_Wesley_six_candidates_r15.md](REVIEW_Wesley_six_candidates_r15.md) was still in progress. Kevin and Wesley both lean **X0** (Kevin "marginally, once A is fixed"). This review's preference for X1 rests on X0's run-cost estimate (X0-H3, §2.6), which neither of their summaries addresses; the safety comparison (X-H2 shared, X1-H2 X1-only) is the same here.
