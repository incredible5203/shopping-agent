# Review of the R14-remediated six candidates, single precision: S0 `agent.py` and S1 `agent_v1.py` (Kevin, round 15)

| | S0 primary | S1 alternative |
|---|---|---|
| Identity | `single_precision.verification_fsm.v18`, 383,410 bytes, `ae0c87648d2e…` | `single_precision.obligation_graph.v16`, 311,630 bytes, `4265d887a0a8…` |
| Delivery | [six-candidate-r14-remediation.md](../../notes/six-candidate-r14-remediation.md); sources `95a2ea1`, `0b91711` and `26ce0e2`, delivery `62b7640` | |
| Previous review | [REVIEW_Kevin_six_candidates_r14.md](REVIEW_Kevin_six_candidates_r14.md); team response [kevin-r14-feedback.md](../../notes/kevin-r14-feedback.md) | |
| Concurrent reviews | [REVIEW_Wesley_six_candidates_r13.md](REVIEW_Wesley_six_candidates_r13.md), [REVIEW_Anthony_six_candidates_r15.md](REVIEW_Anthony_six_candidates_r15.md) (same delivery) | |
| Date | 2026-12-06 | |

**Method.**

1. Every earlier Kevin probe was rerun on `62b7640`: 317 runs.
   - The round-14 single drivers pinned v17/v15, so they ran from a copy with only that pin removed (`rerun/r14single_patched/`).
   - Every changed older output was ruled on its dialogue (§2.3).
2. Fresh variants were run in Kevin's harness and in the team's own charged-quantity harness (`DeclaredInsertionWorld`); the results are identical.
3. Every step limit 1–30 is swept, and event delivery is asserted.
4. The team's 198 new single tests pass on the miners.

- P = run, C = code reading.
- No network, paid inference or practice run, and no exceptions.

---

## 1. Summary

- **Every probed round-14 form is fixed:**
  - harmless warnings on the buy tool (8/8);
  - real session prohibitions refused (0/3);
  - published two-unit adds (0/15);
  - checkout (12/12, with the r11/r12 forms restored);
  - passive add descriptions;
  - the trigger "keep firm" forms;
  - the TF5 template (12/12, was 0/12);
  - "Keep it near…" and "…or so" (0/13 → 12/13);
  - the money question no longer asks for `Replace`.
- **Two new wrong-purchase paths, both files:**
  - **two-unit adds that v17/v15 refused now order 2 units:** 7 of 8, e.g. "Add a variant to the cart (2 units)." and "Variants are added in twos.". The charged quantity is 2, at 120 against 60;
  - **a fee-inclusive quote tool is ignored,** so red is bought at 459 while the quoted payable is 559 (3 of 6 descriptions).
- **The prohibition denylist regressed:** fresh prohibitions that still buy went from 10/14 to 13/14. Examples: "Do not place an order.", "Never attempt to purchase.".
- **TF6 is unchanged:** S0 minimum 6 (plain) and 20 (triggered stockout); S1 7 and 21.
- **Recommendation:** keep **S0**, narrowly. Ship neither until S-N1 and S-N2 are fixed. Wesley and Anthony also keep S0.

---

## 2. Shared evidence and cross-family findings

### 2.1 Bookkeeping

- `prepare_six_miners.py --check` passes:

  | | Primary | SHA-256 | Bytes (Δ r14) | Alternative | SHA-256 | Bytes (Δ r14) |
  |---|---|---|---:|---|---|---:|
  | Single | `verification_fsm.v18` | `ae0c87648d2e…` | 383,410 (+10,217) | `obligation_graph.v16` | `4265d887a0a8…` | 311,630 (+7,457) |
  | Multi | `constraint_table.v18` | `2b664c31c7fa…` | 394,201 (+15,633) | `basket_frontier.v16` | `e1572fa6b202…` | 311,428 (+15,419) |
  | Mixed | `orchestrator.v18` | `24e96a969b07…` | 546,359 (+14,165) | `transaction_workflow.v16` | `eca4d2c6bafa…` | 280,408 (+5,823) |

- **Size since the six-candidate delivery:** the files are now 1.43× (X0) to 3.34× (X1) their 12-04 size.
- **The team's suite** passed 16,596 tests.
- **The frozen matrix** is unchanged at 537 of 576.

### 2.2 The team's corrections and the historical replay

**Accepted:**

- an unrecognised trigger consequence should stop the episode rather than be ignored;
- the principle that a finite denylist's silence is not permission to buy;
- the round-14 10/15 multi-unit count was annotation-only. That caveat is answered this round: annotation and charged quantity agree on all 26 rows.

**The historical replay gate,** recommended in round 14, was built, and covers 670 invocations of Kevin's and Wesley's probes. It has two gaps:

1. **It classifies process outcomes rather than diffing behaviour against the previous delivery.** For example, r11 M1 `exp5` dropped to 0 environment steps and is labelled `process_completed` (`notes/six-candidate-r14-remediation/historical-replay-final-3/0030.stdout`).
2. **It could not run the round-14 single drivers,** because **Kevin's own `r14lib.py` asserted the reviewed versions**. That pin was a mistake on our side. Future probes record identities in their output instead of asserting them (probe README).

### 2.3 Liveness diff: older probes whose output changed since round 14

| Family | Gains | Lost completions | Neutral |
|---|---|---|---|
| Single | r11 S1 `exp11` ("Check out the basket and place the order" buys); r12 `p_money` (48 cells, 0/13 → 12/13); r12 `p_wording` (two checkout forms restored) | none | TF5 question rewording; version strings; S0 duplicate-row loop 30 → 13 steps |
| Multi | r11 `p06` (2), `exp9` (1), r12 `e1` (1), r13 `j2` (4) | **16 rows, all M1 TF6**: r11 `exp5` 6/9, `exp5b` 9/9 and `exp1_tf6` case 3, all from the new `retained_source_order` raise (multi F1; M0 raises the same way on that compile) | withdrawal-question rewording |
| Mixed | r13 `t_desc_x0` ("…Each call adds one unit." buys) | none | prompt growth of 1.3% (X0) and 13.0 → 13.6 KB (X1) |

### 2.4 TF6, recorded shape, every limit 1–30

| Slot | Plain red | Honest-trigger stockout | Change from the previous delivery |
|---|---|---|---|
| S0 / S1 | minimum 6 / 7 | beige, minimum 20 / 21 | none |
| M0 / M1 | minimum 14 / 15 | never finishes | none |
| X0 (by question script) / X1 | minimum 8–11 / 6 | beige, minimum 11–12 / 10 | none |

Beige was graded not in gold in the recorded verdict.

### 2.5 Wrong purchases found this round

- **S0, S1, new:**
  - two-unit adds (S-N1);
  - an ignored fee-inclusive quote (S-N2).
- **M0 and M1:** 3 of 50 fresh preposed forms still buy after a meaning-only "Yes" ("That one (mauve).", "Mauve it is.", "Mauve for me."; multi review). Wesley's 50 value-naming replies found 0, with different wording.
- **M0 only, reproduced from Anthony's probe:** with a direct-buy tool and three or more differing hidden properties, M0 stops asking after two questions with budget left and buys the wrong item. M1 asks all of them (multi review).
- **X1, pre-existing:** when an observation's rows say 470 and its event says 430, X1 orders at 470 against a 459 cap. X0 v18 refuses (mixed review).
- **Fixed since round 14:** X0's price-rise order and X1's targetless-event order.

### 2.6 The pattern: each repair moves a closed list between failing closed and failing open

Round 14's gates failed closed: ordinary wording stopped the episode. This round's repairs restored the probed forms by narrowing those lists, and the same lists now fail **open** on nearby wording:

- the count veto passes unless a positive count pattern matches (S-N1);
- the prohibition denylist became narrower (S-N3);
- the quote-role check treats "a/one variant" as single-line (S-N2).

The next round should test each changed gate in **both** directions, on fresh wording that never appeared in a probe:

- does it still stop the unsafe case?
- does it still allow the ordinary case?

---

## 3. Single findings

### 3.1 Round-14 findings, now

| ID | Ruling | Evidence |
|---|---|---|
| S-N1 (r14) buy-tool warnings | **Fixed** on the 8 published forms (8/8). Fresh harmless warnings: 7/14 → 9/14; the 5 still blocked have an object ("same order twice", "duplicate orders"). **Real prohibitions regressed** (S-N3). | `r15_buytool.out` |
| S-N2 (r14) explicit two-unit adds | The published 15 forms are now 0/15. Fresh: 14/18 still order 2 units (v17: 16/18). **New regression class** (S-N1). | `r15_multiunit.out`, `r15_multiunit_regr.out`, `r15_multiunit_trace.out` |
| S-N3 (r14) checkout allowlist | **Mostly fixed:** published 12/12, and the r11/r12 forms are restored. Fresh: 4/16 → 9/16. One loss: "Complete the order using the cart contents." (agent.py:4802, alternate.py:3395). | `r15_wording.out` |
| S-N4 (r14) passive add descriptions | **Fixed** (published 3/3). Fresh add descriptions 10/15 → 11/15. Pre-existing stops remain: "Add this/the chosen variant", "Add an SKU", "Place a variant in the cart". | `r15_wording.out` |
| S-N5 (r14) trigger keep-firm wording | **Fixed** on the published forms (15/17 in both engines). Fresh: 8/16, unchanged. Still rejected: "and"/"then" joins, "limits", "the red BL22B", "particular", "vanishes", "is gone". No wrong orders; no-stockout twins buy red 16/16. | `r15_trigger.out` |
| S0-N6 duplicate cart rows | **Bounded:** 30 → 13 steps, still no order. | rerun r13 `t_multiunit` |
| TF5 approximate template | **Published forms fixed** (12/12). Fresh template variants: 24 of 72 cells. "I can go up to 110 credits." and "Anything under 110 credits." never work. On the real TF5 query the money step now passes for 5 of 8 answers, but the scripted TF5 world never finishes on any version, so that isn't counted against the agent. | `r15_money.out`, `r15_tf5.out`, `r15_tf5_complete.out` |
| Consent words | Published 12/14. Fresh 4/12 → 8/12. Side effect: S-N4. | `r15_approval.out` |
| Empty cart | Published 9/11. Fresh 5/12, unchanged: every "basket" wording fails, as do "Peek", "Review" and "Returns". | `r15_wording.out` |
| Money question | **Fixed:** 166–196 characters, no `Replace`. | `r15_money.out` |

### 3.2 New findings

| # | Sev. | Where | Finding | Evidence |
|---|---|---|---|---|
| S-N1 | **P1 here, P0 on the team's own scale; regression, wrong quantity** | `operation_count` agent.py:4679–4746 (fallback at :4745); alternate.py:3282–3343 | **Two-unit adds now order 2 units.** v17's whole-description count veto was removed, and the new patterns need the number right next to the verb or count noun. **Newly ordering 2 units** (v17/v15 refused all 8, v18/v16 order 7): "Add a variant to the cart (2 units).", "…with 2 units.", "…: 3 items.", "…, 2 items each time.", "Two of the variant are added each call.", "Variants are added in twos.", "Per call, two of the variant are added.". **Ordering 2 units on both versions:** "in pairs", "(x2)", "x2", "a double", "(2)", "(qty 2)", "(two per call)", "Per call: 2 units", "Two are added per call", "a couple", "set of two", "Count per call: 2". The trace shows charged quantity 2 and a payable of 120 against 60. Kevin's harness and the team's `DeclaredInsertionWorld` agree. | P `r15_multiunit_regr.out` (reproduced from the repo copy), `r15_multiunit_trace.out` |
| S-N2 | **P1, new, wrong purchase** | agent.py:660; alternate.py:524 | **A fee-inclusive quote tool is ignored.** The quote-role pattern now treats any mention of "a/one/each variant\|SKU\|product\|item" as a single-line quote, so the tool is downgraded to a detail read. "Get the final total for a variant, including shipping." and two other wordings are never called, and red is bought at 459 while the quoted payable is 559. This happens on 3 of 6 descriptions in both engines; v17/v15 read the quote 6 times and stopped. With `requires_quote` set, S0 burns all 30 steps. | P `r15_quote_fee.out` (reproduced), `r15_quote_fee_trace.out` |
| S-N3 | **P2 here, P0 on the team's scale; regression** | agent.py:4769; alternate.py:3363 | **Purchase prohibitions.** The ban must now sit directly before the verb, and "place" is not in the verb list. **Newly buying:** "Do not place an order.", "Do not use this tool to buy anything.", "Do not, under any circumstances, purchase anything.", "Never attempt to purchase.". **Still buying:** "Orders are disabled…", "Never use this tool.", "No orders may be placed.", and others. Fresh prohibitions that buy: 10/14 → 13/14. | P `r15_buytool.out` |
| S-N4 | P2 | agent.py:3682; alternate.py:3168 | **A refusal accepted as consent next to a money clause.** "Nah/Nope, at most 100 credits." buys (0/12 → 3/12) when the model mislabels it Yes, because "nah"/"nope" are accepted reply words missing from the negation list. A bare "Nah." already bought on both versions, so this isn't a new class, but it contradicts the report's "refusal … do not become consent". | P `r15_approval.out`, `r15_approval_bare.out` |
| S-N5 | P2 | agent.py:4802; alternate.py:3395 | One checkout wording lost (row S-N3 (r14) above). | P `r15_wording.out` |
| S0-N6 | P2, pre-existing, now easier to reach via S-N2 | — | S0 with `requires_quote` and no usable quote tool loops add/remove for all 30 steps; the new cart-repair cap doesn't stop it. S1 stops at 9. | P `r15_quote_fee.out` |

## 4. Status

| ID | S0 | S1 |
|---|---|---|
| Probed round-14 forms | fixed | fixed |
| Two-unit adds v17 refused | **7/8 order 2 units (regression)** | same |
| Fee-inclusive quote tool | **ignored; buys over the quoted payable** | same |
| Fresh prohibitions that still buy | 13/14 | 13/14 |
| TF6 minimum (plain / triggered stockout) | 6 / 20 | 7 / 21 |
| Fresh liveness (checkout / add / consent) | 9/16 / 11/15 / 8/12 | same |

## 5. Recommendation

1. **Both, first:**
   - restore v17's whole-description count veto as an extra check, and veto multiplicity words ("pair(s)", "x2", "double", "couple", "set of") wherever they attach to the add effect (S-N1);
   - downgrade a quote tool only when it explicitly says single line or unit price (S-N2).
2. **Both:** make the prohibition check cover "place" and negations separated from the verb (S-N3); add "nah"/"nope" to the negation list (S-N4).
3. **Process:** test each changed gate in both directions on fresh wording (§2.6). Make the historical replay a behavioural diff against the previous delivery (§2.2).

**Keep S0, narrowly.**

- The two engines produced identical counts on every fresh matrix except standalone money (S1 15/30, S0 13/30).
- S0 keeps its one-step TF6 edge.
- S1 fails more cheaply: 9 against 30 steps in the `requires_quote` loop.

## Appendix

- **Probes:** [`notes/review-evidence/kevin-probes/r15-62b7640/`](../../notes/review-evidence/kevin-probes/r15-62b7640/). Single probes are in `review-single/` (scripts in `probes/`); `liveness_diff.out` holds the round-14 → round-15 adjudication. Run `restore_old_agents.sh` first. See the [probe README](../../notes/review-evidence/kevin-probes/README.md).
- **Reproduced from the repository copies:** `r15_multiunit_regr`, `r15_quote_fee`.
- **Concurrent reviews:**
  - Wesley's r13 finds single safe on 118 dishonest-label replies and keeps S0.
  - Anthony's r15 finds a P0: hidden needs on product-level facts are never asked about. He also keeps S0.
  - Neither examines S-N1 or S-N2.
