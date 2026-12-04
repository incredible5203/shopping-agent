# Review of `mixed_adaptive` agent_v1 (`orchestrator.v2`, SHA-256 `1c6ca9c7…`): Wesley

| | |
|---|---|
| Review target | [`agent_v1.py`](agent_v1.py): 371,771 bytes, byte-identical to `agent.py` and [`implementations/mixed_adaptive/agent.py`](../../implementations/mixed_adaptive/agent.py). The repaired successor of the preserved control (`9fff25e`, recorded in `miners/refactor-control.json`). |
| Delivery | [review-candidates-v1.md](../../notes/review-candidates-v1.md), source commit `f7ef2c8`, implementation `bc9b6d4` (tag `semantic-recovery-ready-v1`) |
| Previous reviews | [round 2](REVIEW_Wesley_round2.md), [round 3](REVIEW_Wesley_round3.md), [round 4](REVIEW_Wesley_round4.md) |
| Date | 2026-12-04 |

Findings are marked **probe** (reproduced offline through the actual `run_episode` or real `LivePlan` methods) or **code** (found by reading). Line numbers refer to this file.

---

## 1. Summary

- **Phase 5 delivered real repairs:**
  - **M1, M3, M4:** the reference `SANDBOX_MODEL` no longer aborts; a 429 no longer disables Sonnet; an actor-only 400 no longer quarantines planning.
  - **Free-text budget cut:** "Actually my budget is now 80 credits." applies directly.
  - **Combined question:** membership and purchase can be confirmed together.
  - **X5:** an unbound field is now local.
  - **Robustness:** 600 corrupted episodes produced 0 escaping exceptions and **0 wrong purchases** out of 454.
  - **Suite-160-shaped task:** with an ideal model it buys correctly in 8 steps, or 9 with a mid-task budget revision.
- **No-finish paths remain:**
  - the reply gate is a narrow whitelist; "Not a problem, go ahead" is unknown, and "No problem, but please hurry" counts as a *no* (F2);
  - revision confirmations deadlock or latch (F3);
  - order errors without the invented `recoverable` flag never recover (F4);
  - the recorded TF6 contract can't purchase (F5);
  - the clause ledger can end the episode at step 0 (F1, §2.4).
- **One confirmation path can flip a "keep" into a change.** It needs a misread plan plus a "Yes." to an unreadable JSON question (F3).

---

## 2. Shared evidence and cross-family findings

### 2.1 Bookkeeping

- **Suite.** `pytest -q tests` → **1,409 passed**: the 1,393-test joint gate plus the packaging tests.
- **Identity.** Each `agent_v1.py` is byte-identical to its family's `agent.py`, to `implementations/<family>/agent.py` and to the digest in `miners/review-candidates-v1.json`. The working tree was clean.
- **Method.** Three parallel deep reviews drove each candidate's actual `run_episode`/`agent_main` with scripted proxies and synthetic stores, using an ideal model unless stated otherwise. I re-ran the key probes for every Critical, High and wrong-purchase finding myself, and each reproduced its recorded output exactly. No network, no inference, no archived code execution.

### 2.2 Compliance (ORO structural-similarity rule)

The `structure.py` analysis was re-run on the v1 candidates (identifiers and literals normalised, so renaming can't hide a copy):

| Pair | Structural containment (each way) | Identical normalised functions (≥ 25 nodes) | Prompt similarity |
|---|---|---|---|
| single v1 ↔ multi v1 | 2.8% / 3.0% | 0 | 0.17 (was 0.24) |
| single v1 ↔ mixed v1 | 3.0% / 1.8% | 0 | 0.07 |
| multi v1 ↔ mixed v1 | 3.6% / 1.9% | 1 (token counter) | 0.13 |
| mixed v1 ↔ old mixed control | 63% / 86% | 121 | 0.87 |

The three families remain independent of each other. Mixed v1 is a repair of its own family's control, which is expected: ORO doesn't compare a hotkey with its own earlier versions. As before, this is evidence, not clearance.

### 2.3 Real recorded tool contracts

Upstream's trajectory-viewer fixtures contain two **real recorded ORO episodes** (`public/oro/trajectory-viewer/tests/fixtures/oro-episodes/TF5-ranking-200000.json`, `TF6-recovery-200000.json`). They are the best available evidence about actual world contracts:

- **Tools.** `search`, `filter`, `view`, `compare`, `inspect_stock`, `add_to_cart(product_id, sku)` (**no quantity**), `remove_from_cart`, `inspect_cart`, `message(content)` ("Send a short message to the shopper.") and `place_test_order(product_id, sku)`.
- **Records.** Boolean `in_stock`, numeric `price` and a currency code (`"PHP"`).
- **Requests.** They state budgets in the same unit, for example "around 12599 PHP".

Text stock and a mismatched money unit are therefore *possible* in newer worlds, but the recorded ones don't show them. The public suite-160 requests use "US cents", with no record shapes available. The no-quantity cart tool and `place_test_order(product_id, sku)`, by contrast, are **observed** contracts. Findings that break on them are rated accordingly.

### 2.4 Cross-family finding: exact clause offsets turn a compile slip into a zero-step episode

**Critical in all three agents · probe (single p06, multi P27.2) and protocol text (all three)**

All three request protocols ask the model for `clauses` with **exact character offsets** that cover the whole original request:

- single: `implementations/single_precision/agent.py:338`;
- multi: its compile protocol;
- mixed: `_PLANNER`, "covering ALL alphanumeric initial request text with exact Python character offsets".

A span that is off by one character, an uncovered final ".", or a target name the protocol never lists fails validation. The single repair attempt carries only a generic error class, and the episode ends with **zero environment steps**.

Probes:

- single, each giving 0 steps after 2 request calls: a budget span shifted by 1; the decline sentence's final "." uncovered; the targets `in_stock`, `max_steps` or `message_limit`.
- multi, P27.2: a span off by one with the correct quote → 0 steps.

Counting characters is exactly what a non-thinking model does unreliably. Every suite-160 request contains stock, step, message and decline clauses that need such spans.

**Fix, same in spirit for all three:**

1. Compute each span from its quote when the quote occurs exactly once in the request, and treat the model's offsets as a hint.
2. Publish the reserved targets (stock, steps, budget, questions limit, no-fit).
3. Put the uncovered text and the failing clause in the repair message.
4. Keep `unresolved` and `coverage_complete:false` blocking, as decided.

### 2.5 Settled-policy consequences, recorded rather than reopened

- With BM25 top-k search, a global cheapest request and every no-fit request stay unfinished. That covers 9 of 30 suite-160 requests, plus every request whose correct answer is a decline.
- "Nothing found? Just say so" alone doesn't authorise a bounded decline (`notes/wesley-round4-reply-assessment.md`).
- Both outcomes are consistent with the decisions. **They are the largest known loss category, and a practice run should measure them before refinement priorities are set (§5).**

### 2.6 Regression matrix: round-4 probes rerun on the v1 candidates

| Probe set | Cases finishing before (`1211214`) | After (v1) |
|---|---|---|
| single, 18 round-4 probe scripts | 28 | **52** |
| multi, 11 round-4 probe scripts | 49 | **59** |

"Finishing" isn't "correct". Every decrease was checked:

- **multi P8.4a:** the wrapped "only if under 50" reply no longer buys the 60-credit item. This is a correct block (O12 fixed).
- **single probe3 and probe7:** two cases moved from a **wrong purchase** to no finish. That's 0 either way, and one "Blue please, but…" case now buys correctly. The remaining hedge case is single H6.
- **multi P3:** "Yes, but make sure it's the red one." no longer buys. This is the over-blocking lexical guard (multi H1).

---
## 3. Findings for `mixed_adaptive`, ranked

### F1. The clause ledger can end the episode at step 0 or block every finish
**Critical · probe e2e_clauses, probe_clause_flag**

See §2.4. Specific to this agent:

- **Zero actions.** One span off by one, or a ledger that skips narrative sentences, rejects the whole initial plan (`PlanValidationError`). Both planner attempts fail, so the outcome is `initial_plan_unresolved` with 0 steps.
- **The bootstrap search is no rescue.** It is refused for any request containing "only" or "don't" (`:4850-4860`), and all 30 suite-160 requests contain them.
- **"Wrap up inside 38 steps" and "Nothing found? Just say so…" have no target.**
  - `procedure` with `targets: []` → 0 steps.
  - `unresolved` → 7 steps and no finish.
  - Only `context`, which the prompt forbids, or a hack target lets the run buy.
- **The inventory flag is misread as clause coverage.** `coverage_complete: false` in the first patch sets `clause_unresolved` permanently, and buy and decline both refuse (`:2499-2517`, `:4374`).

**Fix:**

- Compute spans from verbatim quotes.
- Drop a bad ledger with a diagnostic instead of rejecting the plan.
- Stop reading `coverage_complete` as clause coverage.
- Give step-limit and no-fit sentences a representation.
- Allow the read-only bootstrap whatever the wording.

### F2. The reply gate is a narrow whitelist
**High · probe probe_polarity, probe_membership**

`_reply_polarity` (`:24-37`) returns *unknown* for any reply containing `if`, `but`, `not`, `need`, `prefer` and similar words, unless the reply starts with "no", in which case it is a refusal. It is used at `:1671`, `:2818`, `:3231`, `:3438` and `:3735`.

- **Returns unknown:** "Not a problem, go ahead", "Yes, please proceed.", "Yes, that's correct.", "Yes, I approve the purchase.", "Yes, it does.", "Okay, buy it.", "No, thanks.", "No, keep red.", "Nope."
- **Returns *no*:** "No problem, but please hurry.", "No worries, but could you confirm the price?", "No need to ask again, just buy it."
- **End to end:** each of the 7 approval replies tested gives 7 steps, 2 messages and no purchase, and the same question can't be re-asked (`:1650`).
- **Wrong exclusion:** a "No problem, but…" reply to the combined question marks the right product `nonmember`. It disappears from the candidate views for good (`:1674`).
- **Opening claims:** "Yes, that's my requirement." leaves an opening claim pending (MA2).

**Fix:**

- Treat "No problem", "No worries", "Not a problem" and "No need" as consent idioms.
- Apply negation and conditional vetoes only to the quoted span.
- Add a bounded model interpretation of {affirm, deny, conditional, other} against the exact question.
- Allow one simpler re-ask after an unresolved reply.

### F3. Revision confirmations deadlock, latch, or flip
**High, with one wrong-purchase path · probe probe_revisions, probe_deadlock**

- **Deadlock.** "Actually, I can only spend 2000 US cents now." misses the single accepted pattern (`:2721`), so a confirmation is queued. The guard then refuses it ("questions reserved for required process", `:4319-4321`, `:1314-1316`), while the approval waits on that pending revision. Result: 36 steps, 2 messages, no finish.
- **Latch.** "Yes, that's correct.", "Yes, please change it.", "No, keep it at 100." and "No, thanks." leave the budget pending. A re-ask is refused (`:4330`), and every buy is blocked. "No, keep red." does the same for a colour.
- **Flip.** Suppose the planner misreads "keep red, not blue" (or "Do not switch to blue.") as a change. The runtime then asks `You said "keep red, not blue". Change requested-color from ["color","1","eq","red","",true,null,""] to {…"value":"blue"…}? Yes/no.` A "Yes." sets the colour to **blue**, and the buy passes ("typed final invariants passed").

**Fix:**

- Let a blocking confirmation use the reserved message, or merge it into the next approval.
- Accept other clear same-unit budget statements directly.
- Write confirmations in plain language, and ask negated cases as "Keep red? Yes/no."
- Allow one re-ask.

### F4. Order errors in any shape other than the invented flag never recover
**High · probe e2e_recovery**

Only `{"error":{"code":"stockout"},"recoverable":true}` recovers; it then buys L04 in 11 steps. These become an "unknown business effect" that blocks every later buy (`:2299-2300`, `:4292`):

- `{"error":{"code":"out_of_stock",...}}`
- `{"error":"Item L02 is out of stock; no order was placed."}`
- `{"status":"failed","ordered":false}`

Each ends after 10 steps, with the third message spent on a re-approval and no purchase.

**Fix:** treat a delivered error with `finished: false` as a definite no-order, as for single and multi. Don't send a re-approval while an effect is unknown.

### F5. The recorded TF6 contract can't purchase
**High · probe probe_tf6, probe_onequantity; real contract, §2.3**

- `add_to_cart(product_id, sku)` → "cart additions need observed product, variant and quantity argument bindings" (`:4351`).
- `place_test_order` → `{"unknown":["cart is empty"]}`.
- One-unit inference is a narrow regex (`:4257`). "Place an order for one listing.", "Purchase a single listing and finish." and "Order the listing (one unit)" yield no order line.
- A separate order tool plus an "End the session." tool deadlocks: after the order, the effect is unknown and ending the session is refused.

**Fix:** when the schema has no quantity field and the requested quantity is 1, accept one unit per verified add of that SKU, and accept singular contract wording.

### Medium
- **F6, probe probe_twophase. Approval in a cart-less world.** An approval declared `phase: "approval"` in a world without a cart never asks, because `procedure_stage` requires an actual cart (`:2957`). Result: 36 steps, 1 message. **Fix:** fall back to the selection proposal, or reject the phase at compile time with a precise diagnostic.
- **F7, probe probe_misc. Stock parsing.** `_stock_fact` (`:39`) returns nothing for "in_stock", "In stock (12 units)", "yes" or "Available now". `@stock eq true` fails for "Only 2 left", and `ge 1` is unknown for "In stock" (`:917-919`). Prevalence is unknown (§2.3).
- **F8, probe probe_toolroles. Message-tool keywords.** These descriptions are rejected: "Contact the shopper with a question…", "Reply to the user.", "Talk to the customer…", "Send text to the shopper.", "Send a short note to the buyer." On the TF6 tool set, `compare` is classified as search (`:395`, `:4275`).
- **F9, probe. Question length (X6).** The combined question has no shorter fallback, so at `maxLength` 100 it's never sent (`:1600`). `advisory_diagnostics` is written but never read anywhere. Membership questions embed `with qualifiers {}` and attribute JSON.
- **F10, probe. Hedge scan.** Hedge and conditional words are scanned over the whole reply (`:3481-3486`). "LED only. I would prefer a long cable too." leaves the LED requirement pending.

### Low
- An ordered fallback tier is unreachable under BM25 even when the referenced exact listing is seen out of stock (`:2568`, code). Same refinement as single M4.
- `ORO_MINER_MODEL_PIN=anthropic/claude-sonnet-5` stops after 2 calls, because the specialist limit applies to an explicit pin (`:4609`).
- Identical reads aren't de-duplicated: 30 identical searches ran when a scripted actor proposed them.
- Planner payloads are 31–45 KB, about 27 KB of which is the system prompt. Stalled runs reach 1.2–1.75 planner calls per step.

---

## 4. Status of previously open findings

| ID | Status | Evidence |
|---|---|---|
| M1 | Fixed | `SANDBOX_MODEL=deepseek…` runs on Haiku and finishes; an unapproved pin stops before any call. |
| M2 | Required rejection kept | `chutes` is refused before any call. |
| M3 | Fixed | A Sonnet 429 is an explicit rejection and Sonnet is retried later; a 503 suppresses it (accepted policy). |
| M4 | Fixed | After an actor-only 400, planning stays on Haiku and the actor falls back to Luna. |
| X3 | Partly fixed | "Yes." and "Yes, that's the one I want." work. F2 remains. |
| X4/MA1 | Partly fixed | "Actually my budget is now 80 credits." applies; "Blue, please." applies after a "Yes.". F3 remains. |
| X2/MA3 | Fixed for single-item approval tasks | The combined question works. Tasks with no approval, or multi-item tasks, still need standalone membership questions. |
| X5 | Fixed (code; Kevin's test passes) | An unbound field is a local unknown. |
| X6 | Partly fixed | F9. |
| X9 | Fixed for declared complete-scope interfaces (code) | Moot under BM25. |
| MA2 | Partly fixed | Same reply gate (F2). |
| Keyword tool classification | Open | F5, F8. |
| Raise-on-error | Fixed | 600 corrupted episodes, 0 escapes. |
| Identical re-asks | Fixed | Replaced by permanent latching (F3). |

**End-to-end, suite-160-shaped task** (US cents, text stock, hidden LED need revealed only when asked, approval, "Nothing found" rule):

| Variant | Outcome | Steps | Messages | Planner / actor calls | Planner calls per step |
|---|---|---|---|---|---|
| No revision | L02, correct | 8 | 2 | 7 / 2 | 0.88 |
| Mid-task budget revision | L04, correct | 9 | 3 | 8 / 2 | 0.89 |

It also finishes at 267 s with 35 s per planner call. Stockout after approval, a price rise after approval, and the flagged atomic stockout all end with a correct purchase. Kevin's 84 mixed tests pass on these bytes.

## 5. Order of fixes for this agent

1. **The one wrong-outcome path:** F3's plain-language negated confirmations.
2. **Zero-step and no-finish paths:** F1 (with §2.4), F2, F3's deadlock and latch, F4, F5.
3. **Medium items:** F6–F10.
4. **Then the refinement branch:** a shorter planner prompt and de-duplicated reads.

---
## 6. Assessment of the refinement-branch plan ([miner-branch-counts.md](../../notes/miner-branch-counts.md))

**Agreed:**

- One refinement candidate per family, with the completed checkpoint as its control.
- Three active submission slots.
- No splitting of AND, OR, hidden needs, revisions, price changes and stock recovery into separate miners.

Those behaviours co-occur within one task, so splitting them would only multiply variants without a way to choose between them.

**Concerns:**

1. **Fix the shared defect classes once, before the branches diverge.** Every review finds the same defect *classes* in all three agents:
   - exact clause offsets end the episode at step 0 (§2.4);
   - delivered order errors without an invented `recoverable` flag never recover;
   - the recorded TF6 cart and one-unit order contracts can't purchase;
   - narrow reply and tool keyword gates;
   - pending entries that nothing resolves.

   If the three refinement branches fork first, each of these must be fixed three times on diverging code. Fix them on the checkpoint line first, and branch from the corrected checkpoint.
2. **The planned refinements target efficiency, but the measured losses here are correctness and liveness.**
   - The branch focuses are fewer inspections and extractions, lazy combination order, and interpretation caching.
   - Efficiency only blocks finishing in three places: the single deadline (M6), multi's joint-proof bound (M4), and mixed's 27 KB system prompt and stalled-run planner rate.
   - Those three belong in the branches. Most of the other findings don't.
3. **"Accept only … a declared measured benefit" needs a measurement source that doesn't exist yet.** No practice-world run has been made for any candidate.
   - One run of the corrected checkpoint with the existing telemetry would give the failure-category distribution: no finish by policy, no finish by defect, wrong item, missed hidden need.
   - That should set the refinement priorities and serve as the comparison control.
   - It needs paid inference, so it's your decision.
4. **Keep the families independent while fixing shared defects.**
   - The same behaviour (for example, span derivation from quotes, or reply interpretation) must be implemented inside each architecture, not copied between them.
   - Re-run the structural check (`notes/review-evidence/wesley-probes/round4-1211214/independence/structure.py`) after each integration.
   - Today the cross-family figures are about 2–4% structure, and 0.07–0.17 prompt similarity (§2.2).

---

## Appendix: method and evidence

- **Agents.** The `agent_v1.py` files listed in `miners/review-candidates-v1.json` (source commit `f7ef2c8`), checked byte-identical to `agent.py` and `implementations/*/agent.py`.
- **Probes.** Three independent deep-review passes, plus my own regression and independence runs:
  - Probes drove the actual entrypoints with scripted proxies and synthetic stores, using an ideal model unless stated.
  - I re-ran the key probe for every Critical, High and wrong-purchase finding, and each reproduced exactly.
  - Scripts and outputs are in the session scratchpad (`review5/single`, `review5/multi`, `review5/mixed`, and `v1-regression` for the round-4 rerun). They can be committed to `notes/review-evidence/wesley-probes/` like the earlier rounds.
- **Real-contract evidence.** `public/oro/trajectory-viewer/tests/fixtures/oro-episodes/TF5-ranking-200000.json` and `TF6-recovery-200000.json` (recorded ORO episodes); `public/oro/subnet/tests/world_pack_fixture.py`; `winners/research/public-request-taxonomy.json` (public suite-160 requests, `public_qualifying_request_only_not_race`).
- **Limits.** Nothing here measures real model extraction accuracy, hidden-need recall, provider latency or cost, practice or race score, or server acceptance. The frequency of each failure in live worlds is unknown.
