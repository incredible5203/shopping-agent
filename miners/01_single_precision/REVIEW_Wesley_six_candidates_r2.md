# Review of the repaired six-candidate delivery, single precision: S0 `agent.py` and S1 `agent_v1.py` (Wesley, round 2)

| | S0 primary | S1 alternative |
|---|---|---|
| File | [`agent.py`](agent.py) = `implementations/single_precision/agent.py` | [`agent_v1.py`](agent_v1.py) = `implementations/single_precision/alternate.py` |
| Identity | `single_precision.verification_fsm.v4`, 230,201 bytes, SHA-256 `e7d09ebccf56…` | `single_precision.obligation_graph.v2`, 150,560 bytes, `4c3c69a62611…` |
| Delivery | [six-candidate-remediation.md](../../notes/six-candidate-remediation.md) and [its single record](../../notes/six-candidate-remediation/single.md); sources `85eba17`, build `5447b8e`, manifest `miners/six-candidates.json`. [six-agent-delivery.md](../../notes/six-agent-delivery.md) itself is unchanged this round. | |
| Previous review | [REVIEW_Wesley_six_candidates.md](REVIEW_Wesley_six_candidates.md) (S0 v3, S1 v1), assessed in [wesley-six-candidate-assessment.md](../../notes/wesley-six-candidate-assessment.md) | |
| Date | 2026-12-04 | |

**Method.** The probes drive the real `agent_main` with an ideal scripted model and a scripted shopper on real tool contracts. Every scenario ran on the current files and on the reviewed versions (S0 v3 and S1 v1, read from git at `f85f1bc`), so each row shows whether the repair changed the outcome. I re-ran the key probe of every Critical, High and wrong-purchase finding, and each reproduced. **P** = probe, **C** = code reading.

---

## 1. Summary

- **Most of the round-6 findings are fixed in both files:**
  - the recorded TF6 cart buys (S0 in 7 steps, S1 in 8);
  - S0 handles a price rise and a fee on the cart;
  - the parent-field leak no longer buys the wrong SKU;
  - the H4 restore wording, the decline `reason` and S1-1 to S1-6 now work.
- **The repair adds a regression that outweighs those gains (§2.3).** Both files now treat ordinary reply wording as an unrepresented condition and ask "Do you withdraw the additional condition in '…'?".
  - On a suite-160-shaped task with a natural shopper, **S0 and S1 no longer finish; v3 and v1 bought the correct router**.
  - Six of nine common approval wordings fail ("Yes, go ahead and place it.", "Yes, that works for me.", "Yes, I approve.", …).
  - So do a hidden-need answer that adds a reason, and a rejection such as "No, thanks.".
- **Wrong purchase, open since v3:** S0's value question inside NOT applies the reply with the wrong polarity, so "anything but red" can **buy the crimson item** (§3, S0-N2).
- **Other new issues:**
  - S0 rejects the hidden need if the model normalises "WiFi 6" to the listing's "Wi-Fi 6";
  - product-level facts on the recorded TF6 parent (brand, model, condition) can never be used;
  - S1 churns the cart when there's a mandatory fee.
- **Recommendation:**
  - keep **S0** as the family's candidate;
  - fix §2.3 in both files before any further evaluation, because it hits the most common shopper phrasing;
  - then fix S0-N2.

---

## 2. Shared evidence and the cross-family regression

### 2.1 Bookkeeping

- **Checks.** `prepare_six_miners.py --check` and `review_history.py --check` pass.
- **Identity.** All six files match `miners/six-candidates.json` and their sources (`implementations/<family>/agent.py`, `alternate.py`), built from `85eba17` and delivered in `5447b8e`.
- **Suite.** With `ORO_PARITY_ARTIFACTS=1`, `pytest -q tests` → **2,669 passed**, matching the remediation record.
- **Working tree.** Clean before and after. Every probe ran with `PYTHONDONTWRITEBYTECODE=1`.
- **Integrity.** Each file has one `agent_main`, imports only `src.agent.proxy_client` beyond the standard library, and contains no banned imports, no `exec`/`eval`, no obfuscated identifiers and no lookup tables.

### 2.2 Independence (ORO structural rule)

I reproduced the delivery's own figures: structural Jaccard S0/S1 **0.028**, M0/M1 **0.035**, X0/X1 **0.010**; prompt 7-word-shingle Jaccard 0.030, 0.041 and 0.002. All other pairs are lower. M0/M1 shares seven small normalised functions (`valid_action`, `normalized`, `remember`, `aggregate_lines`, `quoted`, `tier_dominates`, `put`) and its schema field vocabulary, as already disclosed. Against 333 archived winner sources, no candidate exceeds **4.4%** containment. This is evidence, not clearance.

### 2.3 The cross-family regression: harmless replies became blocking "conditions"

**Critical · introduced in `85eba17` · probe-verified in all six agents**

The repair made qualified consent ("Yes, **as long as** it arrives this week") a separate, persistent obligation. Kevin's repair notes state the goal: actual source wording such as "as long as", "only when" or "on condition that" can't disappear. That goal is right. But each family's implementation fires on **ordinary wording**, and clears the entry only through an explicit, often verbatim, withdrawal:

- single: `residual_conditions`/`omitted_conditions`;
- multi: `retain_source_conditions`/`retain_instruction`;
- mixed: `_conditional_statement` and X1's residual-source ledger.

Each row below was re-run, compared with the reviewed (pre-repair) version:

| Agent | Reply | Before the repair | Now |
|---|---|---|---|
| S0, S1 | Approval "Yes, please." with a 3-message limit | Buys | **No finish.** It asks "Do you withdraw the additional condition in 'please'…?" |
| S0, S1 | Suite-160-shaped task with a chatty shopper | Buys the correct router | **No finish** (S0 after 14 steps and 29 model calls) |
| M0, M1 | "Yes, that's exactly what I need." | M0 buys | **No finish** in both |
| M0, M1 | Suite-160-shaped task, natural shopper ("No preference on that, as long as it's halal.") | — | **No finish** in both. M0 asks "I still cannot establish unrepresented consent condition from "it's halal"…". The terse shopper still gets the correct item. |
| X0 | Hidden-need answer "It must be LED.", then "No, I still want that." | Buys L02 in 8 steps | **No purchase.** It asks "Do you withdraw the additional condition from reply 5: It must be LED.?" |
| X1 | "LED. I'd also prefer a USB power source." | Buys L02 | **No purchase** unless the shopper "withdraws" |

The simulated shopper is an LLM (Mistral Small). Its answers to property questions and approvals routinely contain "please", explanations, "need"/"must" restatements and "as long as it's…" remarks. The offline suite's scripted shoppers mostly answer tersely, which is why 2,669 tests pass. **This is likely the largest score risk in the current delivery.**

**Proposed scoping. It keeps the safety goal and should be implemented separately in each architecture:**

1. **Only consent or revision replies create condition obligations.** Preference and fact answers produce requirements or no-preference results, as before.
2. **Only explicit condition cues create one:** "if", "unless", "as long as", "provided", "only if", "only when", "on condition that".
3. **No obligation when the clause is already satisfied by current evidence.** "if it's still in stock" is answered by the fresh stock check; "as long as it's under 40" is satisfied by a payable total of 30.
4. **No obligation when the clause restates an active requirement.** "It must be LED" after the bulb question is the answer itself.
5. **Politeness, thanks and explanation are neutral.**
6. **Several ways to clear an obligation:** a typed requirement that represents it, a fresh approval that states it is acceptable, or an explicit withdrawal. Never only a verbatim withdrawal, and never ask the same question twice.
7. **Add a natural-reply corpus to the acceptance suite for all six:** chatty, polite and explanatory variants of every scripted reply. Without it this class will recur.

### 2.4 Corrections from Kevin's assessment that I accept

- **M0 "sugar" case.** The wrong cola there was a hidden need the agent never asked about, not a dropped sourced condition.
- **M1 "one 503".** It stops when the bounded attempts for one listing are exhausted, not after a single 503.
- **X1 "Luna unreachable".** That was too broad. A served-model mismatch did reach Luna; the ordinary 400/429/503 paths did not.
- **Unprompted shopper messages.** Declared nested shopper statements are already handled, so this isn't a blanket gap.
- **Probe reproducibility.** My round-6 scripts weren't committed. This round's probes are portable (`ORO_PRIVATE_ROOT` plus sibling imports) and can be committed with this review (see the appendix).

---
## 3. S0 (`agent.py`): status of previous findings and new issues

| ID | Status | Evidence |
|---|---|---|
| C1 clause offsets | Partly fixed | P `q06`: the "Nothing found?" sentence labelled `context` now buys. Labelled `procedure` with `targets: []`, both files still end at 0 steps. |
| C2 nulls | Mostly fixed | P `r07`: a null in one `observe`/`relation` call is repaired and the purchase goes through. A persistent null now stops cleanly with no `TypeError` (v3 raised one). Optional containers that are null at compile time (`opening_claims`, `conversions`, `clarifications`), and `money_unit: null`, still give 0 steps (`q06`). |
| H1 order errors | Unchanged, within the accepted scope | P `q09`: a generic error stays uncertain, and a lost transport followed by delivery buys. |
| H2 TF6 contract | **Fixed** | P `e2e7`, `r06`: the recorded TF6 cart buys in 7 steps. A price rise after insertion, and a fee shown with or without a total, lead to the correct `p2`. v3 looped for 30 steps. |
| H3, H6, M1–M3, M5 | Fixed | P (carried over) |
| H4 restore wording | **Fixed** | P `r09`: "Wait, I do need it red after all" buys `w2`. v3 stayed unfinished. |
| H5 hidden-need ranking | **Open, wrong purchase** | P `r08`: in case A2, S0 buys the wrong `r01` under both attribute key orders. |
| M4 fallback tiers | Open, by decision | — |
| M6 time reserve | **Open, wrong purchase** | P `r08`: at 20 s per model call, all four versions skip the hidden-need question and buy the wrong `r01`. At 30 s per call, none finishes. |
| Parent-field leak | **Fixed** | P `q04b`: the blue variant is no longer bought for "red widget". |
| `money_unit: null` | Open | P `q06`: 0 steps. |
| Decline `reason` | Fixed | P `q12` |
| NOT literal mismatch | Changed; see S0-N2 | The run now asks a value question, but applies the answer with the wrong polarity. |

**New findings in S0, ranked:**

1. **S0-N1. The residual-condition regression (§2.3).**
   **Critical · P `r01`, `r02`, `e2e7`, `q04` · C `agent.py:2044-2133`**
   - **Cause.** `residual_conditions` marks a reply clause as an unrepresented condition in two cases, and `ask` then puts the withdrawal question before any other action:
     - **after an applied change:** any alphanumeric text left over once the change's quote is removed (`:2093-2123`);
     - **on approval:** any tail after "yes/no/ok/okay/certainly" that isn't on a short whitelist (`:2124-2133`).
   - **Approval replies.** With no message limit, "Yes, please." and six similar wordings cost two extra questions (10 steps and 3 messages, against 7 and 1 on v3). With a 3-message limit, S0 doesn't finish (`r02` B).
   - **Hidden-need answers.** On the suite-160 shape, the answer "Yes, it has to be Wi-Fi 6. My old one kept dropping out." leaves S0 unfinished after 14 steps and 28 model calls. A 5-message limit lets it through (`r01`).
   - **Approvals that fail on the suite-160 task (3 messages):** "Yes, go ahead and place it.", "Yes, that works for me.", "Yes, that sounds great!", "Yes, please place the order.", "Yes, I approve." and "Yes, please go ahead with the purchase." The first still fails with 5 messages.
   - **Approvals that pass:** "Yes, go ahead.", "Sure, go ahead." and "Yes, please proceed with the purchase."
   - **Rejections.** After "No, thanks.", "No, I'd rather not." or "No, that's too expensive for me.", S0 asks to withdraw the "condition", then **offers the rejected `w1` again** (3 messages). v3 moved on to `w2` (`r02` C).
   - **Membership answers.** "No, that is not what I want." loops between the withdrawal question and the same `w1` offer until the run ends (8 steps, 4 messages). v3 bought `w2` (`q04`).
   - **The trigger is inconsistent.** It runs only when the reply starts with yes, no, ok or certainly. With a model that omits a real condition:
     - "Sure/Absolutely, go ahead. It must arrive by Friday." buys after a single question;
     - "Yes, go ahead. It must arrive by Friday." asks about it (`r02` D).

     So the check stops ordinary replies yet misses real conditions in replies that start with "Sure" or "Absolutely".
   - **Fix.** Apply §2.3:
     - a "No" to an approval or membership question is a rejection, never a condition;
     - a tail creates an obligation only with an explicit condition cue that current evidence doesn't already satisfy;
     - the model's typed reading of the whole reply clears the obligation; a verbatim withdrawal isn't required.
2. **S0-N2. The value question inside NOT inverts the reply.**
   **High, wrong purchase · P `r03`, `q04` · not a regression (v3 also buys)**
   - Request: "Buy one widget under 100 credits, anything but red." Listings: crimson `w1` (40) and navy `w2` (45). The relation model abstains.
   - S0 asks "For Crimson widget (w1), does crimson satisfy your requirement anything but red?" or "…your requirement red?".
   - It stores the reply as the value of the **atom** (`eq red`), not of the clause it quoted.
   - A shopper who answers what they want ("No, crimson is a shade of red and I don't want red.") is recorded as "not red", so NOT holds and **S0 buys crimson `w1`**.
   - With the flat `ne red` extraction the inversion happens the other way: the literal shopper ("Yes, crimson counts as red.") leads to the purchase of `w1`.
   - In every extraction shape, one of the two coherent readings buys the wrong item.
   - **Fix:**
     - ask about the atom in plain words ("Do you count crimson as red?") and apply NOT in code;
     - or ask about the whole clause ("Is crimson acceptable to you?") and record the answer as the clause's value;
     - never quote the clause and then store the answer on the atom.
3. **S0-N3. A normalised literal value is refused.**
   **Medium-High · P `r05` · regression**
   - The shopper says "WiFi 6" or "wifi six", and the model returns the listing's spelling "Wi-Fi 6".
   - S0 rejects the change because the value isn't a substring of the reply, re-asks, and doesn't finish: 16 steps, 5 messages, 27 calls. With a 3-message limit it stops after 14 steps.
   - v3 bought `r03`. S1 buys with no message limit, but stops at a 3-message limit.
   - **Fix:** accept a value that matches the quote after case, hyphen, space and number-word folding, or a value equal to an observed listing value that the quote names.
4. **S0-N4. Product-level facts under the recorded TF6 contract can never be used.**
   **Medium · P `r04`**
   - The recorded TF6 `view` returns `facts: {condition, model}` and `brand` on the product, and `variants[]` with only `sku`, price, stock and options.
   - A hard condition on brand, model or condition is never met in any of the four versions; S0 and S1 stop at step 2.
   - It works only with an explicit shared-field binding in the probe's declaration form. The natural description "Brand is the same for all variants." isn't recognised; the declaration match is case-sensitive ("Brand" against the field `brand`).
   - The leak was a colour on the parent. This is the opposite case: facts that are by nature shared by every variant.
   - **Fix (Kevin's call, since it touches a settled decision):** let product-level `facts` apply to a variant unless the variant's own options name the same field, and match declarations case-insensitively.
5. **S0-N5. Low-severity items.**
   - Internal wording reaches the shopper: "Do you withdraw the additional condition in 'please' and retain the prior requirements: red?" and "…requirement for the observed property wifi_standard?".
   - A compiled `query` that differs from the source only in case ("Red widget") gives 0 steps (`q06`).
   - An opening cart that already holds an unrelated line stops at step 5 without telling the shopper (`r06` d). This is safe, but asking would be better.

## 4. S1 (`agent_v1.py`): status and findings

**Status of round-6 findings:**

| ID | Status | Evidence |
|---|---|---|
| S1-1 TF6 cart | **Fixed** | P `e2e7`: the recorded TF6 shape buys in 8 steps, as do a cart view with a total and a separate `quote_cart`. |
| S1-2 membership "No" | **Fixed** | P `q04`: buys `w2` |
| S1-3 new conditions | **Fixed** | P `r09`: cheapest with `global: false` buys `r07` when the Wi-Fi question is asked. |
| S1-4 no budget | **Fixed** | P `q10` |
| S1-5 parent leak | **Fixed** | P `q04b` |
| S1-6 loops and early stops | **Fixed** | P `q05`: an unbindable listing, a transient search error and a 166-character title all buy. |
| S1-7 proxy errors | Not re-verified | The routing probe's approval reply ("Yes, that's the one I want.") now hits §2.3, so every routing case ends unfinished in both files. Re-check once §2.3 is fixed. |
| S1-8 strict compilation | Partly fixed | P `q06`: `objective {"mode":"none","scope":null}` buys, and diagnostics are now typed. Compile-time nulls still give 0 steps with a `ValueError`. |
| S1-9 value inside NOT | Changed | A "No" is recorded now; see S1-N2 for the wording. |
| S1-10 lows | Fixed | P `r09`, `q08b`: "Buy 1 of the item." buys, and the "not blue" change is questioned first. |

**New findings in S1, ranked:**

1. **S1-N1. The residual-condition regression (§2.3).**
   **Critical · P `r01`, `r02`, `e2e7` · C `agent_v1.py:1381-1453`**
   - `omitted_conditions` has the same two triggers as S0: the remainder after a change (`:1440-1443`) and the approval tail after yes/no/ok/certainly (`:1444-1453`).
   - Outcomes match S0, and S1 fails sooner:
     - "Yes, please." with a 3-message limit is unfinished after 6 steps;
     - on the suite-160 plain task with a natural shopper it stops after 6 steps.
   - "No, thanks." re-offers the rejected item, as in S0.
   - **Fix:** as for S0, in S1's own obligation-graph terms.
2. **S1-N2. The value question inside NOT is technical, and its polarity depends on the reader.**
   **High, wrong purchase · P `r03`**
   - The question reads: 'For item w1, is the observed color "crimson" consistent with the condition color eq "red"? This asks only that condition, before any NOT or alternatives.'
   - A shopper who answers about what they want says "No" and **S1 buys crimson `w1`**. S1 v1 didn't finish.
   - The flat `ne` shape inverts with the literal shopper, as in S0.
   - **Fix:** as for S0-N2, a plain question about the atom ("Do you count crimson as red?").
3. **S1-N3. A hidden-need miss in the cheapest variant gives a wrong purchase.**
   **High, wrong purchase · P `e2e7`**
   - Suite-160 shape, cheapest with `global: false`, terse shopper: S1 spends its second question on `ports` rather than the field that separates the cheapest rows.
   - It never learns "Wi-Fi 6" and **buys `r04`**, which is Wi-Fi 5. The same happens in the variant-facts world.
   - S0 asks about the Wi-Fi standard and buys `r07`. S1 v1 didn't finish.
   - This is the H5 ranking problem in S1's planner.
   - **Fix:** rank hidden-need fields by how well they separate the rows the objective would choose (here the cheapest feasible ones), not by key order or overall distinctness.
4. **S1-N4. The cart churns when there's a mandatory fee.**
   **Medium · P `r06`**
   - The cart view shows a 50 fee and a 480 total against a 459 budget.
   - S1 alternates `add_to_cart` and `remove_from_cart` on `p1` for 30 steps (38 model calls) and never tries `p2`. S0 buys `p2` in 11 steps.
   - For a price rise, or a fee with no total, S1 does buy `p2`, but only after 15 steps and 2 questions to the shopper about `price`/`sku` as if they were preferences.
   - **Fix:**
     - once a cart total disqualifies a candidate, mark it infeasible and move on;
     - never ask the shopper about price, SKU or stock.
5. **S1-N5. Medium and Low items.**
   - On the older recorded contract, where `message` returns `{"sent": true}`, S1 sends 21 confirmation questions in 24 steps (`r06`). This matters only if that contract is still served.
   - A persistent null in `observe` or `relation` now stops S1, where v1 tolerated it and bought (`r07`).
   - The literal-value check (S0-N3) also stops S1 at a 3-message limit (`r05`).
   - Raw operators and snake_case appear in questions (see S1-N2).

## 5. S0 vs S1 on the same scenarios (v3 and v1 in brackets)

| Scenario | S0 (v3) | S1 (v1) |
|---|---|---|
| Suite-160 plain task, terse shopper | correct (correct) | correct (correct) |
| Suite-160 plain task, natural shopper | **unfinished** (correct) | **unfinished** (correct) |
| Suite-160 cheapest, `global: false`, terse shopper | correct (correct) | **wrong `r04`** (unfinished) |
| "Yes, please." / "Yes, that sounds good.", 3-message limit | **unfinished** (buys) | **unfinished** (buys) |
| "No, thanks." to the first offer | re-offers `w1` (moves to `w2`) | re-offers `w1` (moves to `w2`) |
| Membership "No, that is not what I want." | **unfinished** (buys `w2`) | buys `w2` (unfinished) |
| "anything but red", crimson listing, shopper answers about intent | **wrong `w1`** (wrong `w1`) | **wrong `w1`** (unfinished) |
| "WiFi 6" normalised to "Wi-Fi 6" | **unfinished** (buys) | buys; unfinished at limit 3 (buys) |
| Recorded TF6 cart | buys in 7 steps (30-step loop) | buys in 8 steps (stops at step 2) |
| Fee on the cart, 459 budget | buys `p2` (loop) | **30-step churn** (unfinished) |
| TF6 condition on brand/model/condition | unfinished (unfinished) | unfinished (unfinished) |
| A2 hidden-need ranking; 20 s per call | **wrong `r01`** (wrong) | **wrong `r01`** (mixed) |
| "I do need it red after all" | buys (unfinished) | buys (buys) |

## 6. Recommendation and fix order

1. **Both files: §2.3 (S0-N1, S1-N1).** Add the natural-reply corpus to the acceptance suite. Without it, the terse scripted shoppers will keep hiding this class.
2. **Both files: the NOT value question (S0-N2, S1-N2).** It can buy the wrong item.
3. **Hidden-need ranking and time (H5, M6, S1-N3).** Three of the remaining wrong purchases come from asking about the wrong field or not asking at all.
4. **S0:** the literal-value normalisation (S0-N3) and the TF6 product facts (S0-N4).
5. **S1, if it stays a candidate:** the fee-cart churn (S1-N4), the compile nulls and the shopper-facing wording.

**Keep S0 as the family's candidate.** Its structure is sound, and the repair moved it forward on contracts and carts. But the current file will likely score below v3 against a natural shopper until S0-N1 is fixed.

---

## Appendix: method and evidence

- **Targets.** The two files listed in the header, checked byte-identical to their sources and to `miners/six-candidates.json`. The reviewed versions were read from git at `f85f1bc`, the same bytes as `8b3d444`.
- **Probes.** They are in `notes/review-evidence/wesley-probes/round7-5447b8e/single/`:
  - harness: `base7.py`; `e2e_src.py`;
  - round-6 checks carried over: `q02`–`q12`;
  - new this round: `r01`–`r10` and `e2e7`.
  - Each script has a saved `.out`, and `.rerun` files are my independent re-runs.
  - Run with `ORO_PRIVATE_ROOT` and `ORO_PUBLIC_ROOT` as in the folder README. Scripts read git, but never write to the repository.
- **Key probes:**
  - `r01_residual_isolate` and `r02_consent_tails`: S0-N1, S1-N1;
  - `r03_not_polarity`: S0-N2, S1-N2;
  - `r05_literal_value_check`: S0-N3;
  - `r04_parent_facts`: S0-N4;
  - `r06_cart_cost`: H2, S1-N4;
  - `r08_time_and_ranking`: H5, M6;
  - `e2e7`: the suite-160 and TF6 matrix, terse and natural shoppers.
- **Independence.** See §2.2. Scripts are in `round7-5447b8e/independence/`.
- **Limits.**
  - All model and shopper replies are scripted, and the natural-shopper wording is my approximation of Mistral Small, not a recording.
  - Nothing here measures real extraction accuracy, hidden-need recall, latency, cost, live score or server acceptance.
  - The live frequency of each failure is unknown. But the wordings that trigger §2.3 are ordinary.
