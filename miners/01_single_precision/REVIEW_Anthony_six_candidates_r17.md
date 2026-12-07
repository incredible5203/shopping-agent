# Review of the R16-remediated six candidates, single precision: S0 `agent.py` and S1 `agent_v1.py` (Anthony, round 17)

| | S0 primary | S1 alternative |
|---|---|---|
| Identity | `single_precision.verification_fsm.v21`, 443,226 bytes, `f41e554d60d6…` | `single_precision.obligation_graph.v19`, 362,651 bytes, `a172342331a8…` |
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

- **Round 16's live entry fixes work, on the public wording:**
  - `listings_set` rows are discovered (S-L2 fixed);
  - S1's `selectors` compile failure is gone (S1-L7 fixed);
  - the misleading money diagnostic is replaced (S-L1 partly fixed);
  - cheapest and no-fit goals finish when the search description uses the team's completeness sentence (S-L4 partly fixed);
  - reinforcing tails no longer block an order (S-L5 partly fixed);
  - the budget unit relabel S16-06 is closed: 44/44 relabels rejected, 0 wrong purchases.
- **They don't generalise.** With 100% on the matched public controls:
  - held-out runs pass **40% on S0 (61/152) and 49% on S1 (75/152)**;
  - with every variation combined, **both pass 3/30**.
- **What breaks is everything the engines parse locally.** Each depends on wording the team invented or saw in the 30 goals:
  - the cart-total unit sentence (S-H1);
  - the completeness and cursor sentences (S-H2);
  - budget surface forms (S-H4);
  - reply tails and indifference (S-H5, S-H6);
  - S0's currency wording (S0-H1).
- **Paraphrased step, message, decline, objective and exclusion boilerplate passes 30/30 in both.** The planner owns those.
- **Safety holds.** No wrong purchase or wrong decline occurred in 880+ held-out runs.
- **Recommendation:** **S1**, marginally, reversing my earlier lean. S1 is ahead on held-out runs (75 against 61 of 152), certifies currency wording S0 rejects (10/10 against 1/10), and avoids S0's cart churn and missing removal count.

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

## 3. Single findings

### 3.1 Round-16 findings, row by row

| Finding | Ruling | Evidence | Note |
|---|---|---|---|
| S-L1: honest boilerplate choices rejected, mostly silently | **partly fixed** | P `r16-rerun/single/a04_compile_deviations.v20.out`: D10 now gives `missing_questions_limit` instead of the misleading `unowned_financial_unit`. D0/D3/D16/D17 still compile 30/30. D1, D6, D7, D8, D9, D13 and D14 are still rejected 30/30 and S0 is still silent on all seven. S1 names a diagnostic for all but D13/D14. `a05.v20`: still 2 calls and 0 steps. C: S0 `compile_semantics` 956 returns False without `compile_error`; the generic repair text is at 5847 | D11 and D12 (a relabelled unit) are now rejected with `unowned_budget_unit`: the S16-06 closure |
| S-L2: whole-collection `listings_set` binding | **fixed** | `a05.v20` part 2: the collection-level path now reaches `detail_product` ×4 (S0 5–6 steps, S1 5) | "observe returns no records" still stops search-only, which is a model omission |
| S-L3: "US cents" budget vs unit-less prices | **partly fixed**, only when declared | `a06.v20` rows unchanged (no description names `grand_total_cost`). Held-out `h01` control 10/10 with the team's sentence "Every price and grand_total_cost is an integer number of US cents."; with no unit anywhere 1/10 per engine | Without a declaration the engines stop, which is the intended safe stop. With one, the exact grammar matters (S-H1) |
| S-L4: cheapest and no-fit coverage | **partly fixed**, only with the team's grammar | `h01` control: the 5 cheapest and no-fit goals pass on both engines. `a06.v20` B rows and `h02` C1–C3, C6, C7 and P1 stop | S-H2, S-H3 |
| S-L5: an explanatory tail blocks the order | **partly fixed** | `a07.v20`: reinforcing tails T3 and T5 now buy with 1 message; T1, T2, T4 and T6 still never order (4 of 6, was 6 of 6). Held-out: 5 of 6 fresh tails stop, even with `owner.role: "explanation"` | S-H5 |
| S0-L6: cart acknowledgement read as a product | **open** | `a06.v20` B-unit S0 still stops; S1 buys | The acknowledgement shape is guessed |
| S1-L7: `selectors` fails compile | **fixed** | `a01.v20`: S1 compiles 30/30 | — |
| S0-L8: removal without its count | **open** | `a03_post_compile_diag.S0cur.v21.out`: `sync_cart RAISED ValueError`; `h02` rem_qty: S0 stops on 3 goals, S1 buys all 3. C agent.py:5164 sends no quantity | The removal schema is guessed |
| S0-L9: S0 stages a non-optimal candidate | **open** | `h01` control: S0 stages, then swaps (14–15 steps against S1's 11–12). With an unproven total, S0 churns 19–28 steps and ends `cart_repair_no_progress` | S0-H2 |
| S-A3: natural decline wording | **open on top-k surfaces** | round-15 `t02.v21`: unchanged | Natural decline sentences now decline when coverage is declared (6/6 per engine) |
| S-A5: alphabetical question tie | **open** | round-15 `h01.v21` G at budget 1: wrong 2/2 | — |
| S-A6: plain field name for a product fact | **open** | round-15 `h01.v21` D: stop 2/2 | — |

### 3.2 Held-out results

**Corpus provenance.** The corpus (`single/corpus.py`) was written at 08:34 UTC, before any team test file was opened. The first overlap scan had 11 hits, for example "not fussy" (a public goal) and "Surprise me" (round-16 tests). Thirteen phrases were replaced over two passes, and the final scan has 0 hits (`overlap_scan_first.txt`, `overlap_scan_final.txt`). The plain held-out tool descriptions were drafted before reading engine code but entered into the harness afterwards; the h02 one-change sentences were written after reading code, and are flagged and excluded from the pass rates.

**Ten goals:** plain, cheapest ×2, exclusion, cheapest plus exclusion, no-fit, cheapest plus no-fit, hidden need, indifference, stock.

| Axis | Public control | S0 held-out | S1 held-out |
|---|---|---|---|
| W: boilerplate, objective and exclusion paraphrases (3 sets; step caps 25/29/20, message caps 2/1/2) | 10/10 each | 30/30 | 30/30 |
| M: budget forms, the store states the same unit ($, grouped cents, dollars, EUR prefix, credits) | 10/10 | 13/50 | 13/50 |
| T: renamed tools/keys, team grammar | 10/10 | **1/10** | 10/10 |
| T: plain held-out descriptions (cursor; no completeness; pages) | 10/10 | 5/10 each | 5/10 each |
| T: pages with team grammar | 10/10 | 0/10 | 5/10 |
| T: cart unit sentence not naming `sum` | 10/10 | 0/10 | 0/10 |
| R: need disclosure with a tail | 2/2 | 1/6 | 1/6 |
| R: indifference | 1/1 | 1/6 | 1/6 |
| **Aggregate** | 100% | **61/152 (40%)** | **75/152 (49%)** |
| Everything combined | 30/30 | 3/30 | 3/30 |

### 3.3 New findings

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| S-H1 | **P0** if race cart wording differs, else P1 | S0 `declared_total_unit` 1904–1918; S1 `stated_total_unit` 1209 | **The cart total gets its unit only from a sentence that names the total field and has the shape "is/are [an] [integer\|whole\|decimal] [number of\|amount of\|in\|denominated in\|expressed in] UNIT".** Otherwise nothing is ordered, on plain goals too. "is an amount in $", "are given in", "is shown in", "sum: total in" and a unit sentence that doesn't name the field all fail. | P `h02` U3/U5/U6/U7 stop vs U4 pass; F1 "an amount in $" stop vs "in $" pass (both engines); `h01` unit-unnamed 0/10 vs 5/10. C as cited |
| S-H2 | **P0** for cheapest and no-fit on such stores | S0 `declared_enumeration` 1773, `declared_continuation` 1778, `observe_coverage` ("a few" veto); S1 `continuation_route` 1096, `catalog_proof` 1109 | **Coverage needs both exact grammars:** an enumeration sentence, and "pass F as A … F is null\|empty on the last page". "Every matching item is returned across the batches", "use next_key to get the next batch", "null after the last batch" and "give next_key back as page_key" all fail. Page-number pagination is never followed. | P `h02` C1–C3, C6, C7, P1 stop vs C0/C4/C5 pass |
| S-H3 | P1 | S1 1122–1128; S0 1805–1810 | **Documented optional bindings switch the declared cursor route off.** S1 stops when the model supplies `coverage.next_path`; S0 stops when it binds `paths.cursor` without `next_path`. | P `h02` binding section: S1 `both` stop vs `none` pass; S0 `cursor` stop vs `none` pass |
| S-H4 | P1; the prefix case is a regression | S0 `budget_literal_owned` 2654–2668 (`(?![\w.])` at 2664), `money_operators` 2670; S1 `literal_budget_span` 1973–1988 | **Honest budgets rejected at compile:** grouped "2,450 cents"; a sentence-final prefix unit "no more than EUR 24."; "I'm not paying over 24 dollars". "My limit is no more than EUR 12." bought on the round-16 bytes. | P `s16_relabel` L1/L2/L4 rejected vs L3/L5 controls buy; L2 bought on round-16 bytes; `h01` F2 1/10, F3 0/10, F4 0/10 |
| S-H5 | P1 | S0 `reinforcing_tail` 3202, `residual_conditions` 3702; S1 `omitted_conditions` 3083 | **Need disclosures with causal or concessive tails still become withdrawable conditions,** even with `owner.role: "explanation"`. The engine spends a second message and never orders. | P `h01` R-need h0, h1, h2, h4, h5 stop vs controls and h3 buy |
| S-H6 | P1 | S0 3219–3240, 3357–3372; S1 `indifferent_node` 2708 | **Indifference is accepted only with both `owner{role:response}` and `speech{indifference}`, plus a carrier word from a closed list.** Five of six fresh replies fail, and the released reply fails if either field is missing. | P `h01` R-indiff 1/6 vs control 1/1; `h02` G08 variants stop |
| S0-H1 | P1 | S0 agent.py:1663 | **S0 accepts a currency declaration only if it contains "price(s)" or "amount(s)".** "Every cost and sum is …" and "Costs are in US cents." never certify a price; S1 buys on the same surface. | P `h02` U1/U2 S0 stop vs S1 pass; `h01` T-team-cursor S0 1/10 vs S1 10/10 |
| S-H7 | P1; the wording was written after reading the code | S0 `directive_clause` 975, check 963; S1 `addressed_request` 1961 | Polite or "you should know" filler sentences have no legal label; marked as context, they are rejected (0 steps). No public goal contains such a sentence. | P `h02`: "Please be quick…", "You should know my desk is tiny." rejected vs marker-free controls buy |
| S0-H2 | P2 | S0 `sync_cart` / `finish` | When the total can't be certified, S0 removes and re-adds lines for 19–28 steps before `cart_repair_no_progress`; S1 stops in 5–13. | P `h01` F1; `h02` U3/U5–U7 |

## 4. Status

| Area | S0 | S1 |
|---|---|---|
| Live entry on public wording (`listings_set`, compile, `selectors`) | fixed | fixed |
| Budget unit relabel (S16-06) | fixed, 0/22 wrong | fixed, 0/22 wrong |
| Held-out pass rate (public control 100%) | **40%** | **49%** |
| Everything held out at once | 3/30 | 3/30 |
| Paraphrased boilerplate, objective, exclusion | 30/30 | 30/30 |
| Cart-total unit, completeness, budget forms, reply tails | exact grammar only | exact grammar only |
| Currency wording other than "price/amount" | **fails** | passes |
| Cart churn, removal count | open | — |
| Wrong purchases | none | none |

## 5. Recommendation

1. **The project, before the next submission:** decide whether completeness, cart-total units, budget forms and reply meaning must keep being proved by exact local grammar. As built, they hold safety but fail most held-out wording (§2.3). Measure any change on a corpus written without sight of the tests.
2. **Both:**
   - accept unit and continuation declarations structurally rather than by exact sentence shape (S-H1, S-H2, S-H3);
   - accept grouped amounts and sentence-final prefix units (S-H4);
   - treat explanatory tails and indifference by their role, not a closed word list (S-H5, S-H6);
   - add a legal label for courtesy filler (S-H7).
3. **S0:** certify currency wording beyond "price/amount" (S0-H1); stop cart churn (S0-H2, S0-L9); send the removal count (S0-L8).

**S1, marginally.** It is ahead on held-out runs (49% against 40%), certifies currency wording S0 rejects, and doesn't churn the cart. Both are safe, and both fall to 3/30 once everything is held out.

## Appendix

- **Probes:** [`notes/review-evidence/anthony-probes/r17-e8bb2e5b/single/`](../../notes/review-evidence/anthony-probes/r17-e8bb2e5b/single/), plus `r16-rerun/single/` (round-16 probes on the current files) and `single/r15/` (round-15 probes on the current files). Run `sh restore_controls.sh` first to recreate the earlier bytes some probes compare against. How to run them is in the [probe README](../../notes/review-evidence/anthony-probes/README.md).
- **Reproduced from the repository copies:** `single/s16_relabel.py`, `single/h01_heldout.py`.
- **Concurrent reviews.** These arrived while this file was being written and were read only for this note. [REVIEW_Kevin_six_candidates_r17.md](REVIEW_Kevin_six_candidates_r17.md) reviewed the same delivery and independently finds the dependence on the team's invented search wording: 30/30 with it, 21/30 with a plain live-like description, losing all 9 cheapest goals. [REVIEW_Wesley_six_candidates_r15.md](REVIEW_Wesley_six_candidates_r15.md) was still in progress. Kevin also prefers **S1**, narrowly; Wesley provisionally keeps S0.
