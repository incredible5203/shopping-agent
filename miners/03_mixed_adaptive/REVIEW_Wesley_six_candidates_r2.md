# Review of the repaired six-candidate delivery, mixed adaptive: X0 `agent.py` and X1 `agent_v1.py` (Wesley, round 2)

| | X0 primary | X1 alternative |
|---|---|---|
| File | [`agent.py`](agent.py) = `implementations/mixed_adaptive/agent.py` | [`agent_v1.py`](agent_v1.py) = `implementations/mixed_adaptive/alternate.py` |
| Identity | `mixed_adaptive.orchestrator.v4`, 388,006 bytes, SHA-256 `75d9054e7a0c…` | `mixed_adaptive.transaction_workflow.v2`, 106,016 bytes, `05cc8d6ceac2…` |
| Delivery | [six-candidate-remediation.md](../../notes/six-candidate-remediation.md) and [its mixed record](../../notes/six-candidate-remediation/mixed.md); sources `85eba17`, build `5447b8e`, manifest `miners/six-candidates.json`. [six-agent-delivery.md](../../notes/six-agent-delivery.md) itself is unchanged this round. | |
| Previous review | [REVIEW_Wesley_six_candidates.md](REVIEW_Wesley_six_candidates.md) (X0 v3, X1 v1), assessed in [wesley-six-candidate-assessment.md](../../notes/wesley-six-candidate-assessment.md) | |
| Date | 2026-12-04 | |

**Method.** Each probe drives the real `agent_main` with an ideal scripted model and a scripted shopper on real tool contracts. Some probes instead call the same `LivePlan`/`TransactionWorkflow` methods that the controller calls. Every scenario ran on the current files and on the reviewed versions (X0 v3 and X1 v1, read from git at `f85f1bc`). The repository's own test fixtures were used read-only where noted. I also re-ran the round-6 X0 probes, and none of them lost a purchase. I re-ran the key probe of every Critical, High and wrong-purchase finding, and each reproduced. **P** = probe, **C** = code reading.

---

## 1. Summary

- **X0 is still the most robust agent in the delivery.**
  - The round-6 "No, don't change it." latch is fixed, as are "Keep it at 100." and "Keep red.".
  - It now accepts 15 of 21 approval wordings (v3 accepted 12).
  - The suite-160 shape buys in 8 steps, or 9 with a mid-task budget cut.
  - The recorded TF6 stockout recovers to the beige BL22B.
- **But X0 has the cross-family regression (§2.3).** `_conditional_statement` now treats any reply containing "must", "need", "not" or "but" as a condition that needs a withdrawal question.
  - Seven of eight ordinary hidden-need answers ("It must be LED.", "I need an LED bulb.", "LED, not halogen.", …) now cost a third message.
  - They block the purchase outright if the shopper answers the withdrawal question with "No, I still want that.". v3 bought `L02` in all of them.
  - An approval X0 doesn't classify ("Sounds good, go ahead.", "Yes, that's fine.") now triggers the same question instead of a re-ask. v3 bought; v4 doesn't.
- **X1 fixed most of its round-6 list:**
  - 0 escapes in 350 fuzz runs of the new protocol surface;
  - a Luna fallback;
  - fenced JSON;
  - the opening;
  - batch membership;
  - 14 of 21 approvals accepted (v1: 7).
- **But X1 now has two wrong-purchase paths:**
  - a **negated** withdrawal ("And don't drop the black requirement.") that the model misreads is now applied, and **X1 buys the white lamp**. v1 refused it;
  - "Black rather than white." misread as white still buys white, as in v1.
- **X1's other new issues:**
  - its residual ledger blocks multi-clause replies even when every clause is represented;
  - its approval text (116–128 characters) fails a 100-character `maxLength`.
- **Recommendation:**
  - keep **X0**;
  - fix §2.3 in both files and X1's negation guard before any comparison;
  - X0's remaining approval and revision wordings come next.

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
## 3. X0 (`agent.py`): status of previous findings and new issues

| ID | Status | Evidence |
|---|---|---|
| F1 clause ledger | Fixed (carried) | Round-6 reruns (`e2e_clauses`, `probe_clause_flag`): no change |
| F2 reply gate | **Improved; new interaction** | P `p7_reply_forms`: 15 of 21 accepted (v3 12), adding "Yes, that works for me.", "Yep, buy it." and "Yes, please proceed with the purchase.". Still unclassified: "Yes, that's fine.", "OK, buy it.", "Yes, I confirm.", "Sounds good, go ahead.", "Yes, that's within my budget." and "Yeah, that's the one.". These now lead to a withdrawal question instead of a re-ask (X0-N1). |
| F3 revisions | **Mixed** | P `p7_x0_revision_replies`. **Fixed:** "No, don't change it." (the round-6 latch), "Keep it at 100.", "Keep it at 100 credits." and "Keep red.". **Regressed** (resolved in v3, pending in v4): "No, keep it.", "No, keep it as it is.", "No, keep the current budget." and "No, keep it red.". **Still latched:** "Yes, 80.", "Yes, blue." and "No, leave it at 100." (X0-N2). |
| F4 order errors | Unchanged, within policy | — |
| F5 TF6 contract | Fixed for the recorded run | P `p7_e2e_tf6`: the red BL22B stockout on insertion recovers to beige `4547174329-3` in 12 steps. The membership reply "Yeah, that's the one." stops at step 4 (X0-N4). |
| F6–F8, F10 | Fixed (carried) | Round-6 reruns: no change |
| Recovery after approval | Partly fixed | P `p7_e2e_recovery`: a named-kind stockout after approval buys `L04`. A named-kind price rise after approval doesn't finish, the same as v3. |
| Cheapest, no-fit (suite-160) | Unfinished, by decision | P `p7_e2e_suite` |

**New and remaining findings in X0, ranked:**

1. **X0-N1. The condition ledger now opens on ordinary replies (§2.3).**
   **Critical · P `p7_x0_hidden_need`, `p7_supersede`, `p7_e2e_suite` · C `agent.py:57`**
   - **Cause.** `_conditional_statement` returns true for any reply that contains `if|unless|but|provided|except|as long as|…|not|instead|must|need`. Every such reply opens an entry that blocks both buy and decline until a withdrawal question gets a "Yes".
   - **Hidden-need answers** (approval world, 3 messages). Of eight ordinary answers, only "LED, please." still buys in 8 steps with 2 messages. The other seven:
     - "It must be LED.", "I need an LED bulb.", "LED, not halogen.", "LED only, I do not want halogen.", "LED, but nothing too bright.", "Any bulb is fine, as long as it stays within my budget." and "No preference, I just need it to work."
     - each need a third message, "Do you withdraw the additional condition from reply 5: It must be LED.?";
     - each end unresolved if the shopper answers "No, I still want that.". v3 bought in every case.
   - **With a mid-task revision**, the third message is already needed, so "It must be LED." plus a budget cut ends unresolved even when the shopper says "Yes." to the withdrawal.
   - **Unclassified approvals** (the repository's CartWorld fixture): "Sounds good, go ahead.", "Yes, that's fine." and "Yes, as long as it arrives this week." get the withdrawal question instead of a re-ask. None of them buys afterwards, whatever the answer. v3 re-asked and bought.
   - **The question is confusing.** "Do you withdraw the additional condition from reply 6: Sounds good, go…" quotes an internal reply number and cuts the quote short. A shopper who never stated a condition has no good answer to it.
   - **Fix:** apply §2.3.
     - "must/need/not" in an answer to a property question is the requirement itself; record it as such.
     - An unclassified approval should void only that approval attempt, which X0 v3 already did; it isn't a condition.
     - Open a condition entry only for explicit cue words that current evidence doesn't already satisfy.
2. **X0-N2. "Yes, 80." and "Yes, blue." are still discarded.**
   **High · P `p7_x0_yes_value`, `p7_x0_revision_replies` · C `agent.py:3296-3308`**
   - `observe_revision_answer` recognises the value-bearing "yes". But `authority_record` checks `_reply_polarity(source) is True` again, and that check returns `None` for those replies.
   - So the confirmation is dropped and the revision stays pending.
   - Changing only that authority check to accept the same target-aware form makes both apply: budget 80, colour blue.
   - The newly regressed "No, keep it…" forms need the same treatment.
   - **Fix:**
     - one polarity reader, used by both `observe_revision_answer` and `authority_record`;
     - test it with value-bearing and "keep"-bearing replies.
3. **X0-N3. A price rise after approval doesn't recover for a named kind.**
   **Medium · P `p7_e2e_recovery` · same in v3**
   - L02 goes from 2400 to 2450 after the combined membership-and-approval question. X0 sends 2 messages and stops unresolved after 9 steps, with 11 planner and 11 actor calls.
   - A stockout in the same position recovers to `L04`.
   - **Fix:** after a price change on the approved line, re-approve the same item at the new payable (one message) before searching for others.
4. **X0-N4. "Yeah, that's the one." stalls on TF6.**
   **Medium · P `p7_e2e_tf6`, `p7_reply_forms`**
   - The membership reply stays unclassified, and the run ends at step 4 after 15 model calls (3.75 per step). X1 behaves the same.
   - **Fix:** accept common affirmations ("yeah", "yep", "that's the one", "that's it") when they answer a single-item membership question.
5. **X0-N5. Low-severity items.**
   - Planner and actor calls rise to 2.2–2.7 per step on stalled runs (`p7_e2e_suite`).
   - Withdrawal questions show internal reply numbers.

## 4. X1 (`agent_v1.py`): status and findings

**Status of round-6 findings:**

| ID | Status | Evidence |
|---|---|---|
| X1-1 pending latch | Partly fixed | P `p7_reply_forms`: 14 of 21 approvals accepted (v1 7), including "Yes, go ahead.", "Sure, go ahead." and "Absolutely.". "Yes please, go ahead and buy it." is still unclassified (X0 accepts it). Unclassified replies still never buy (`p7_supersede`). |
| X1-2 negated revisions | **Partly fixed; new wrong purchase** | See X1-N2 |
| X1-3 escapes | **Fixed** | Round-6 `fuzz_escape` rerun: 0 escapes in 600 runs (45 before). P `p7_x1_fuzz_newkeys`: 0 escapes and 0 wrong purchases in 350 runs on the new protocol keys. |
| X1-4 Luna fallback | **Fixed** | Round-6 `probe_routing` rerun: with Haiku always returning 400, 429 or 503, X1 alternates to Luna and buys `L02` in 8 steps. |
| X1-5 membership question | Partly fixed | Batch membership, with the title, is added. P `p7_e2e_suite`: the named-kind baseline buys in 9 steps. A named kind with an approval duty and a mid-task revision runs out of messages (X1-N4). |
| X1-6 mediums | Mostly fixed | Reruns: the opening text reaches the model, and fenced JSON buys `L02` in 8 steps. Optional keys sent as `null` still give 0 steps (X1-N5). |
| X1-7 lows | Changed | The approval text is now too long (X1-N3). |

**New and remaining findings in X1, ranked:**

1. **X1-N1. The residual-source ledger blocks represented replies (§2.3).**
   **Critical · P `p7_x1_residual` · C `agent_v1.py:1080-1083`**
   - **Cause.** After an update, X1 removes **one** quoted span from the reply (`text.replace(quoted, '', 1)`). If anything is left, it records a material `unrepresented_statement` that only a "Yes" to a condition-withdrawal question clears.
   - **Every clause represented, one update per clause:**
     - "LED. I'd also prefer a USB power source." and "LED, please. And keep it within my budget." **no longer buy**; v1 bought `L02` in 8 steps;
     - with a withdrawal question, "No, I still want that." blocks and "Yes." buys in 9 steps with all 3 messages.
   - **One improvement:** "LED only, I do not want halogen.", quoted whole, now buys; v1 didn't.
   - **Fix:** remove every applied update's quote, plus politeness and connectives, before deciding that anything is unrepresented. Treat a typed `no_change` or `no_preference` for a clause as representing it.
2. **X1-N2. Negated revisions: a new wrong purchase, and an old one still open.**
   **High, wrong purchase · P `p7_x1_polarity`, `p7_x1_polarity_e2e2` · C `agent_v1.py:1047`**
   - **New in v2.** The general don't/never guard was replaced by a target-polarity check that covers only replacements. Negated **withdrawals and strength changes** are now applied when the model misreads them:
     - "Don't drop the black requirement.", "Never remove the black colour rule.", "Please do not withdraw black.", "Don't make black optional." and "Never treat black as optional.";
     - so is the budget change "Don't raise my budget to 3000 US cents.".
     - v1 refused all six.
   - **End to end (suite world, no approval duty):** "LED, please. And don't drop the black requirement." with the misread withdrawal **buys the white `L03`** in 7 steps. v1 didn't buy.
   - **Still open:** "Black rather than white.", "Anything but white.", "Forget white, I want black.", "Black over white, please.", "White? Nah, black." and "White is out; black." are still applied as "colour = white". "Black rather than white." **buys `L03`** with or without an approval duty, as in v1.
   - **Fixed:** "Keep black, not white." and "Not white, black." are now refused.
   - **Fix:**
     - apply one polarity check to every revision kind;
     - treat a value inside a negated or contrastive span ("not", "n't", "never", "rather than", "over", "but", "instead of", "forget", "is out") as forbidden, not as the new value;
     - route anything ambiguous to the plain revision question;
     - name the changed property in the approval text.
3. **X1-N3. The approval text exceeds a common `maxLength`.**
   **High where the schema sets a limit · P `p7_x1_msglen`**
   - v2 renders the title and a JSON object of every tested field, including `@stock`: 'May I buy 1 x Studio LED Desk Lamp - Black {"@stock": 2, "bulb type": "LED", "colour": "black"} (L02, item 1) for 2400 US cents?'.
   - That's 128 characters, or 116 in compact form.
   - At `maxLength` 60 or 100, the run stops ("scoped exact message exceeds the actual schema"); v1's 45-character text bought.
   - **Fix:**
     - render only the item's title, the properties the shopper asked for, and the payable;
     - drop internal keys such as `@stock`;
     - when the schema allows fewer characters, fall back to a shorter form.
4. **X1-N4. A named kind with approval and a revision runs out of messages.**
   **Medium-High · P `p7_e2e_suite`, `p7_e2e_recovery`**
   - The membership batch, the approval and one revision or recovery need 4 messages; suite-160 allows 3.
   - A mid-task revision, a stockout after approval and a price rise after approval all end with "actual message budget exhausted". A generic kind buys in all three. X0 buys `L04` for the stockout.
   - **Fix:** when an approval duty exists, combine membership and approval in one message (as X0 does), and keep one message in reserve for a recovery.
5. **X1-N5. Medium and Low items.**
   - Optional keys sent as `null` give 0 steps (`p7_x1_nulls`).
     - `goals.clauses: null` and `dispositions: null` are regressions: v1 bought.
     - The other seven also failed in v1.
     - Accepting `null` as empty for optional containers would avoid a whole class of 0-step runs.
   - "Yeah, that's the one." stalls on TF6, as in X0-N4.
   - At 30 s per model call, a 9-step task makes its ninth model call (ending at 270 s) and then doesn't dispatch the action (round-6 `e2e_latency` rerun); at 25 s per call it buys. Check the remaining time before the call, not after.

## 5. X0 vs X1 on the same scenarios

| Scenario | X0 (v3) | X1 (v1) |
|---|---|---|
| Suite-160 shape, approval world, "LED, please." | `L02`, 8 steps / 2 messages (same) | `L02`, 9 / 3 named (8 / 2 generic) |
| Hidden need "It must be LED." | **withdrawal question; no purchase if the shopper declines** (`L02`) | `L02`, named batch |
| "LED. I'd also prefer a USB power source.", one update per clause | — | **no purchase** (`L02`) |
| "Sounds good, go ahead." then "Yes." | **no purchase** (buys) | no purchase (no purchase) |
| Mid-task budget cut at approval | `L04` (same) | named: **no purchase**; generic: `L04` |
| "Yes, 80." / "Yes, blue." to a revision question | **latched** (latched) | — |
| "No, keep it." / "No, keep it red." | **latched** (resolved) | — |
| Misread "And don't drop the black requirement." | — | **buys white `L03`** (no purchase) |
| Misread "Black rather than white." | not tested this round | **buys white `L03`** (same) |
| Stockout after approval, named kind | `L04` | **no purchase** |
| Price rise after approval, named kind | no purchase (same) | no purchase |
| Recorded TF6 stockout, "Yes." / "Yeah, that's the one." | beige / **stall** | beige / **stall** |
| Approval text at `maxLength` 100 | fits | **too long** (fits) |
| Fuzz escapes | 0 in 600 (round 6) | 0 in 600 and 0 in 350 new-key runs (45 in 600) |
| Cheapest; nothing fits (suite-160) | unfinished (policy) | unfinished (policy) |

## 6. Recommendation and fix order

1. **Both files: §2.3 (X0-N1, X1-N1).** For X0 this means removing "must/need/not/but/instead" from `_conditional_statement`'s triggers for property answers. Unclassified approvals should go back to v3's re-ask.
2. **X1: the negation guard for every revision kind (X1-N2).** It's a wrong purchase.
3. **X0: one polarity reader for revision confirmations (X0-N2)**, including the regressed "No, keep it…" forms.
4. **X1:** the approval text length (X1-N3) and the named-kind message budget (X1-N4).
5. **Both:** "Yeah, that's the one." (X0-N4); X0's price-rise recovery (X0-N3); null optional keys in X1.

**Keep X0 as the family's candidate.** It has the fewest wrong-purchase paths of the six agents. But until X0-N1 is fixed it will often lose to v3 against a natural shopper.

---

## Appendix: method and evidence

- **Targets.** The two files listed in the header, checked byte-identical to their sources and to `miners/six-candidates.json`. The reviewed versions were read from git at `f85f1bc`.
- **Probes.** They are in `notes/review-evidence/wesley-probes/round7-5447b8e/mixed/`:
  - harness: `common7.py`, `x0world.py`, `x1world.py`, `tf6world.py`;
  - probes: `p7_*.py`, each with its saved `.out`; `.rerun` files are my independent re-runs.
  - The round-6 reruns (`rerun_x0/`, `rerun_x1/`) used the uncommitted round-6 scripts and aren't included.
  - Some probes import the repository's test fixtures (`tests/test_mining_runtime.py`) read-only.
- **Key probes:**
  - `p7_x0_hidden_need` and `p7_supersede`: X0-N1;
  - `p7_x0_revision_replies` and `p7_x0_yes_value`: X0-N2, including the one-check patch demonstration, which runs in memory only;
  - `p7_x1_residual`: X1-N1;
  - `p7_x1_polarity` and `p7_x1_polarity_e2e2`: X1-N2;
  - `p7_x1_msglen`: X1-N3;
  - `p7_e2e_suite`, `p7_e2e_recovery` and `p7_e2e_tf6`: the end-to-end tables.
- **Independence.** See §2.2.
- **Limits.**
  - All model and shopper replies are scripted, and the natural wordings are my approximation of Mistral Small.
  - Nothing here measures real extraction accuracy, latency, cost, live score or server acceptance. The live frequency of each failure is unknown.
