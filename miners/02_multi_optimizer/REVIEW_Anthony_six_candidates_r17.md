# Review of the R16-remediated six candidates, multi-attribute optimization: M0 `agent.py` and M1 `agent_v1.py` (Anthony, round 17)

| | M0 primary | M1 alternative |
|---|---|---|
| Identity | `multi_optimizer.constraint_table.v20`, 443,669 bytes, `404aa9e2485e…` | `multi_optimizer.basket_frontier.v18`, 362,522 bytes, `8bfb7402aaec…` |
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

- **M0 and M1 are indistinguishable.** They give the same verdict in all 330 paired held-out rows, so every generalisation failure hits both at once (M-H9).
- **Round 16, on the public wording:**
  - **fixed:** "I've got N US cents to spend" (M-L3: 14/14 now buy);
  - **partly fixed:** honest boilerplate (M-L1: a clause ledger with the new `max_steps`/`decline_scope` targets compiles 8/8), and cheapest and no-fit goals (M-L6, M-L7), but only under the team's completeness sentence;
  - **still open:** "Total of 3 messages" read as money without `questions_limit` (M-L2), result keys unknown at compile (M-L4), cart wording (M-L8) and the round-15 leftovers.
- **Held-out wording costs a lot.** The public-wording control passes 9/10; everything held out at once passes **3/10**, and every cheapest and no-fit goal is among the failures.
  - **M-H1:** step or message caps written as numeric comparisons ("Don't take more than 25 steps on this.") reject the compile under every honest representation.
  - **M-H2:** 8 of 14 held-out budget forms never buy.
  - **M-H3:** completeness is certified only by the team's invented sentence shape ("is returned" passes, "comes back" fails).
  - **M-H4:** "$" and "dollars" can't meet a `USD` field.
  - **M-H5:** a pareto request never finishes when weights carry a unit ("9.5 kg").
- **No wrong purchase, wrong decline or limit breach** in any run.
- **Recommendation:** a tie. There is nothing to choose between them, and nothing to hedge with.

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

## 3. Multi findings

### 3.1 Round-16 findings, row by row

| Finding | Ruling | Evidence | Note |
|---|---|---|---|
| M-L1: honest boilerplate rejected; repair told to preserve it | **partly fixed** | P `r16-rerun/multi/p01_compile_gate.v20.out`: F1, F2 and C1 are still 0/8 in both engines, identical to round 16. P `multi/p1_partA.out` L1: a clause ledger with the new targets (step sentence → `max_steps`, nothing-found sentences → `decline_scope`) compiles 8/8 in both. C: M0's repair text at agent.py:4373 is unchanged ("Preserve explicit incomplete coverage, unresolved needs…") | A legal route exists. M1 documents it (agent_v1.py:1438); M0 only in code (2329, 2343–2348; M0-H1). The `unresolved` route still deadlocks, and held-out step operands break every route (M-H1) |
| M-L2: "Total of 3 messages" read as money without `questions_limit` | **open** | P `p02_money_30.v20.out`: `questions_limit` null still raises on 30/30 in both; `p01` Q0 0/8 | Only change: `strict` None→False on the two "I've got" goals |
| M-L3: "I've got N US cents to spend" | **fixed** for the live sentences | P `p03_money_debt.v20.out`: 14/14 rows NOFINISH → BUY per engine (10 steps, 0 messages, 1 compile) | Phrase-level: "I've got 2400 cents to play with, that's my limit." still stops (M-H2) |
| M-L4: result keys unknown at compile → search-only | **open** | P `p05_live_rows.v20.out`: every current outcome matches round 16 | — |
| M-L5: unit-less prices never bought | **open, by design** | P `p04` U unchanged; the team lists `missing_unit` as safe-stop only | A project rule, and safe |
| M-L6: cheapest never finishes on paged search | **partly fixed** | P `p04` O unchanged under round-16 descriptions. P `p1_partA.out`: with the team's completeness sentence both engines follow `further` → `token_token` and buy the page-2 cheapest | Only that exact grammar (M-H3) |
| M-L7: no-fit goals stop silently | **partly fixed** | P `p1_partA.out`: team sentence plus a decline tool → DECLINE in both; `p2_heldout` CTRL G6/G7 decline | Same dependency (M-H3) |
| M-L8: quantity-less cart needs "cart" wording | **open** | P `p04` K: all current M0 rows identical; M1 changed only its stop text | — |
| M0-L9: extra question on the stated-need cheapest control | **open** | P round-15 `p05_hidden_answers.v20.out` B: 10 steps, 1 message, unchanged | Separately improved: "At least 15000 mAh" now settles in 1 message (was 3, or a stop) |
| M-A2 title-only, M-A4 named-item decline, M-A5 redundant question | **open** | P round-15 `p01`, `p03`, `p02` reruns unchanged | — |

### 3.2 Held-out results

**Corpus provenance.** The corpus (`multi/corpus.py`) was written at 08:33 UTC, before opening `tests/r16_live_worlds.py` or any `tests/test_six_candidate_r16_*` file. It was written after reading the engines' step-target code and compile prompt, which may have biased the step sentences. The first scan (whole sentences and every 5-word window against `tests/`, `notes/` and the 30 goals) found 0/65 sentence hits and 6 shingle hits; four sentences were replaced. The final scan has 0/97 sentences and 0/405 shingles (`s0_overlap_first.txt`, `s0_overlap_final.txt`). The team's tests contain no step comparisons, alternative completeness wording, page pagination or rationale-tail disclosures.

**Design.** Ten goals:
- G1 plain kettle; G2 cheapest lamp; G3 backpack with an exclusion; G4 bars, "skip nuts"; G5 cheapest headphones with an exclusion;
- G6 and G7 no-fit;
- G8 a pareto chair; G9 a two-item basket under a joint budget; G10 a hidden-need mat.

The control uses the public templates, live tool names, integer US-cent prices with "Prices are in US cents.", and the team's completeness sentence.

| Axis (one change from the control) | M0 = M1 | Control, same goals |
|---|---|---|
| WB: held-out step, message, decline and stock sentences (flat contract) | 7/10 | 9/10 |
| WB-C3: same sentences, clause ledger with targets | 3/10 | 8/10 |
| WM: held-out budget form, the world in the same unit word | 3/10 | 9/10 |
| WMx: held-out budget, decimal prices with a `currency` field | 1/9 | 8/9 |
| WO: objective and exclusion paraphrases | 5/5 | 5/5 |
| WTc / WT1 / WT2 / WT3: held-out completeness sentence; renamed `lookup_items(text, page_key)` surface; page numbers | 5/10 each | 9/10 |
| **WALL: everything held out** | **3/10** | **9/10** |

- **By goal class.** The control passes plain 5/6, cheapest 2/2 and no-fit 2/2. WALL passes plain 3/6, cheapest 0/2 and no-fit 0/2.
- **Cost.** The control averages 10.7 steps and 5.3 inference calls; WALL 3.6 steps, because the engines stop early.
- **Fresh replies (G10).** "6 mm." and "No preference." pass under both caps. "6 mm, my knees complain otherwise." and "Six millimetres." stop, while "6 mm, please." and "It needs to be 6 mm." buy. Two of three fresh indifference replies pass.

### 3.3 New findings

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| M-H1 | **P0** if race wording differs (0 steps) | M0 agent.py:418–492 (raises at 492; `question_limit` owns only question(s)/message(s) at 472); M1 agent_v1.py:546–568 | **A step or message cap written as a numeric comparison with a non-money unit rejects the compile under every honest representation**, flat or clause ledger. The `max_steps` target doesn't own the operand. Failing forms: "Don't take more than N steps on this.", "No more than N steps, please.", "Use at most N steps.", "Finish in under N steps.", "You may message me at most 2 times.". Each costs 2 inference calls and ends `contract_or_evidence_unresolved`. | P `p3_attrib.out` A-step/A-msgs; the repair says "an independent comparison has an unrepresented literal unit". **Controls:** "Wrap up inside N steps…", "You get N steps for this." and "Ask at most 2 questions." buy |
| M-H2 | **P0** if race wording differs | money-relation grammar, both engines | **8 of 14 held-out budget forms never buy.** Seven ask the formulaic money question and stop after 1 step; one is rejected at compile. Failing: "I'm capping this at 24 dollars.", "Spending limit: 24 dollars.", "I have 2400 cents for this, not more.", "I've got 2,400 cents to play with, that's my limit.", "Up to 2,400 cents is fine.", "Twenty-four dollars is my absolute limit." Minimal pair: "My budget is up to 2,400 cents." stops, "…2400 cents." buys. Fresh answers to the money question all stop; only the engine's own `Replace "…" with at most 24 dollars` buys. | P `p3_attrib.out` B; `p4_replies.out` R2; `p2` WM 3/10 vs 9/10 |
| M-H3 | **P0** if the live search description differs (cheapest 9/30 live goals; every no-fit goal) | M0 2855–2892 (`returns all`/keyword pattern 2868/2879, query-argument pattern 2872, token "named … null … last page" 2884–2890); M1 2243–2257 | **Completeness, and so cheapest and no-fit finishing, is certified only by the team's invented sentence shape.** It needs "Every/All … listing/product/item … contains/matches … is returned", a sentence naming the next and cursor keys with "null on the last page", and a search argument whose name contains query/search/filter/keyword. Each single change stops cheapest and no-fit goals: "is returned"→"comes back", "Every"→"Each", dropping "; further is null on the last page", an argument named `text` (so `q` fails too, C), page numbers, or any of three held-out completeness sentences. | P `p3_attrib.out` D; `p2` WTc/WT1/WT2/WT3 cheapest 0/2 and no-fit 0/2 vs control 2/2 and 2/2 |
| M-H4 | P1 | budget-unit vs offer-currency literal equality | **"$" or "dollars" budgets can't meet a `currency: "USD"` field.** Keeping the literal ends in a stop after 9–15 steps; normalising the budget unit to "USD" is rejected at compile. Only identical literals buy. | P `p3_attrib.out` C; `p2` WMx 1/9 vs 8/9 |
| M-H5 | P1, the family's own niche | pareto comparison on fact strings | **A pareto request never finishes when weights carry a unit ("9.5 kg").** M0 stops with "complete relevant inventory is not established", M1 with "potentially competitive unknown basket". Numeric weights buy the non-dominated item. | P `p3_attrib.out` E; G8 fails in every arm |
| M-H6 | P1 | M0 agent.py:3800–3817; M1 agent_v1.py:3044 | **Hidden-need disclosures with a rationale tail, or a spelled-out unit, are not accepted.** The engine re-asks with its last message, then stops. | P `p4_replies.out` R1, R3, R4 |
| M-H7 | P2 | M0 `BINDING_CONTEXT` 1912; M1 2018 | "If you need to know anything else, ask and I will reply." labelled `context` rejects the clause-ledger compile; the flat contract passes. | P `p2` control C0/C3 G10 |
| M-H8 | P2 | M0 2343–2347; M1 2016–2020 | The `max_steps` target accepts only `\d+ (steps\|actions\|moves\|turns)`. "30 tool calls" and "thirty moves" are rejected when targeted, which is how M1's prompt (1438) invites them to be written. | P `p3_attrib.out` A-step C3; `p2` WB-C3 3/10 |
| M0-H1 | P2 | M0 prompt 4050, 4062; repair text 4373 | M0's prompt never names the `max_steps`/`decline_scope` clause targets, and still tells the repair to preserve unresolved needs. M-L1's route relies on an undocumented target. | C; P `p1_partA.out` L1 |
| M-H9 | P2, diversity | parallel gate copies (completeness pattern M0 2879 / M1 2251, `BINDING_CONTEXT`, the step-count pattern) | **No hedge between the two files:** all 330 paired held-out rows give identical verdicts. | P paired-row check across p1–p4 |

## 4. Status

| Area | M0 | M1 |
|---|---|---|
| "I've got N" (live sentences) | fixed | fixed |
| Honest boilerplate via the new targets (public wording) | compiles | compiles |
| Cheapest and no-fit with the team's completeness sentence | finish | finish |
| Held-out step operands, budget forms, completeness wording | **0 steps, stop, stop** | same |
| Everything held out at once (control 9/10) | **3/10** | **3/10** |
| Pareto with unit-bearing facts | never finishes | never finishes |
| Wrong purchases, wrong declines | none | none |

## 5. Recommendation

1. **The project, before the next submission:** the same decision as §2.3. Completeness, budget and reply gates proved by exact local grammar hold safety but fail most held-out wording.
2. **Both:**
   - let `max_steps` and `questions_limit` own numeric comparisons over steps, actions, moves and messages (M-H1, M-H8);
   - broaden the budget grammar to grouped amounts, "$" and "limit/cap" phrasing, and resolve the money question from natural answers (M-H2);
   - certify completeness from the declaration's structure, not one sentence shape, and accept any query argument the schema marks as the search text (M-H3);
   - compare literal units and currency fields when they name the same money (M-H4, within the project's no-alias rule this needs an explicit decision);
   - parse unit-bearing numeric facts for pareto comparison (M-H5);
   - accept disclosures with tails (M-H6).
3. **M0:** document the clause targets and stop telling the repair to preserve the rejected entry (M0-H1).

**A tie.** M0 and M1 match row for row, so choosing between them changes nothing. Their duplicated gates also mean neither covers the other's failures (M-H9).

## Appendix

- **Probes:** [`notes/review-evidence/anthony-probes/r17-e8bb2e5b/multi/`](../../notes/review-evidence/anthony-probes/r17-e8bb2e5b/multi/), plus `r16-rerun/multi/` and `multi/r15rerun/`. Run `sh restore_controls.sh` first. `hw.py` imports Wesley's round-7 `h7` runner read-only, and `p1_partA.py` imports the committed round-16 harness.
- **Reproduced from the repository copies:** `multi/a0_rerun_diff.py`, `multi/p1_partA.py`, `multi/p3_attrib.py`.
- **Concurrent reviews.** These arrived while this file was being written and were read only for this note. [REVIEW_Kevin_six_candidates_r17.md](REVIEW_Kevin_six_candidates_r17.md) reviewed the same delivery and independently finds the dependence on the team's invented search wording: 30/30 with it, 21/30 with a plain live-like description, losing all 9 cheapest goals. [REVIEW_Wesley_six_candidates_r15.md](REVIEW_Wesley_six_candidates_r15.md) was still in progress. Kevin prefers **M1** because he found two new M0-only wrong orders, one with an honest model on 5/30 live goal patterns. This review's probes didn't exercise those cases: they show M0 and M1 identical, with no wrong order. Kevin's M0 finding should decide the tie. Wesley provisionally keeps M0.
