# Review of `single_precision` agent_v1 (`verification_fsm.v2`, SHA-256 `4cfa75d8…`): Wesley

| | |
|---|---|
| Review target | [`agent_v1.py`](agent_v1.py): 197,752 bytes, byte-identical to `agent.py` and [`implementations/single_precision/agent.py`](../../implementations/single_precision/agent.py) |
| Delivery | [review-candidates-v1.md](../../notes/review-candidates-v1.md), source commit `f7ef2c8`, implementation `bc9b6d4` (tag `semantic-recovery-ready-v1`) |
| Previous review | [REVIEW_Wesley_round4.md](REVIEW_Wesley_round4.md) (S1–S13), with [errata](../../notes/wesley-round4-reply.md) |
| Date | 2026-12-04 |

Findings are marked **probe** (reproduced offline through the actual entrypoint) or **code** (found by reading). Line numbers refer to this file.

---

## 1. Summary

- **Large, real progress.**
  - Approvals now name the item and total, and remember a refusal (S6).
  - Error observations stay local (S4).
  - Ordinary message-tool wording works (S3).
  - Text stock works when the store declares it.
  - The upstream `find`/`ask`/`buy(id)` fixture world buys.
  - No exception escaped in 300 fuzz trials.
  - On my round-4 probes, finishes rose from **28 to 52** (§2.6).
  - A suite-160-shaped task with a hidden need buys the right product in 9 steps.
- **The remaining failures are mostly no-finish paths for plausible model output or real tools:**
  - an exact-offset clause ledger (§2.4);
  - null optional fields (C2);
  - the recorded TF6 cart contract (H2);
  - order errors without an invented `recoverable` flag (H1);
  - pending entries that can't be resolved (H4).
- **Wrong purchases still occur in two ways:** hidden needs are asked about in alphabetical order (H5), and an "if possible" preference is dropped (H6).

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
## 3. Findings for `single_precision`, ranked

### C1. Clause-ledger offsets end the episode at step 0
**Critical · probe p06**

See §2.4. This agent also accepts the reserved targets `stock`, `steps`, `budget` and `questions_limit` (`:604`) that its protocol (`:338`) never lists. It has no valid target for the "Nothing found? Just say so…" sentence: only `context` passes, and the protocol forbids labelling an obligation as `context`. The exact ledger buys in 4 steps.

### C2. Null optional fields crash or block at step 0 or 2
**Critical · probe p10**

| Extraction | Null fields | Result |
|---|---|---|
| `single.request` | `constraints`, `procedures`, `opening_claims`, `searches`, `conversions` | `TypeError` |
| `single.request` | `objective` | `AttributeError` (`:530`) |
| `single.request` | `choice_groups`, `fallbacks`, `relations` | Rejected twice |
| `single.observe` | `records`, `events`, `conversions`, `number_formats` | `TypeError` at step 2 (`:1125`, `:1140`) |
| `single.relation` | `relations`, `values`, `bindings` | `TypeError` (`:1454-1468`) |
| `single.reply` | `answers`, `changes`, `conditions`, `transactions` | Consent is never recognised (`:1903-1909`) |

**Fix:** at each extraction boundary, convert a null into the documented empty container. That changes structure, not facts. Route compile `TypeError`s to the repair path, with a field-specific message.

### H1. A delivered order error freezes purchasing unless it carries `recoverable: true`
**High · probe p04**

- `{"error": "Item is out of stock"}` → `purchase_uncertain` → unfinished after 7 steps.
- With the flag → switches to w2, gets fresh approval, buys (10 steps).

The flag comes from Kevin's fixture (`tests/round4_cart_world.py`), not from ORO. The miner guide says erroring calls "return an error observation and don't run".

**Fix:** treat a delivered `error` observation with `finished: false` on a buy as a definite *no order*, and recover. Keep transport ambiguity, where no result was delivered, separate (`:779`, `:837`, `:2904`).

### H2. The recorded TF6 tool contract can't complete a purchase
**High · probe p03, p21; real contract, §2.3**

- `add_to_cart(product_id, sku)` has no quantity, so `arguments()` raises (`:2611` via `:711`). The episode ends after 2 steps.
- `place_test_order(product_id, sku)` is never sent, because one-unit acceptance needs the literal word "one" (`:2767`). "A single listing", "exactly 1 unit" and "quantity is always 1" are rejected too.
- Variant listings drop the parent's facts (`:1024-1027`). A condition on a parent field stays unknown and is never asked about (`:2226`).

**Fix:**

- Omit an unbound quantity slot when the quantity is 1, and verify the line through the cart view.
- Allow an id/SKU order when the verified cart equals the exact single-line scope.
- Merge parent attributes into variants, keeping offers variant-only.

### H3. Effect classification still blocks ordinary tools
**High · probe p02b, p20**

- Message tools named `respond`, `chat`, `contact`, `tell_shopper`, `say` or `reply` are classed as reads, because the verb list at `:761` is narrow. No question or approval is ever possible.
- The cart rule runs before the read rule (`:758`). "Search products to add to the cart." → 0 steps. "Get product details. Check these before you add an item to the cart." → the detail tool is disabled.

**Fix:**

- Accept a shopper-addressed tool with a single free-text argument as a message tool, subject to the effect checks.
- Test read-verb prefixes before the cart rule.

### H4. Pending entries that nothing can resolve block every finish
**High · probe p08, p08b, p18**

| Case | Result |
|---|---|
| A change targets the field name `color` instead of the condition ID; `recover_pending` skips it (`:2327`) | Unfinished |
| A withdrawn requirement is restated as `replace` on the retired ID | Unfinished |
| The agent's own optional question is answered with a counter-question, leaving a `clarify:` entry | A later "Yes, go ahead" is blocked (`:1951`, `:2451`) |

**Fix:**

- When a target can't be resolved, ask one plain clarification.
- Treat a change on a retired ID as restoring that condition.
- After the bounded follow-up to an unhinted question yields no value, record "no requirement stated".

### H5. Hidden-need questions: one field per question, ties broken alphabetically
**High, wrong purchase · probe e2e A2**

At most two field questions, one field each, are asked, with ties broken alphabetically (`:2405-2431`). In the probe the agent asked about colour and ports, never about the hidden `wifi_standard`, and bought the Wi-Fi 5 router, a wrong finish. The run without an approval sentence used only 2 of its 3 messages.

**Fix:**

- Ask one question that lists every distinguishing observed field with its values, which stays within AGENTS.md's exact-field rule.
- Don't cap at two while message budget remains.
- Order fields by how well they separate the remaining candidates.

### H6. "If possible" preferences are dropped
**High · probe p13**

An `add` change with a hedge ("I'd prefer blue if possible") is rejected by the regex at `:2057` and stays pending, so the run never finishes. Sent as `replace`, the same change buys the blue item (the check at `:2151` allows it).

**Fix:** accept hedged wording on `add` when the change is `hard: false`.

### Medium
- **M1, probe p15.** A price notice that recurs in every detail view and is reported as an event invalidates the record just read (`:1136`, `:1140-1153`). Result: 16 repeated `view_item` calls. **Fix:** don't invalidate a record observed in the same step.
- **M2, probe p07.** A reference product with variants is looked up with SKU `""` (`:1098`). Result: 18 repeated views. **Fix:** match any opened listing with that ID.
- **M3, probe p08c.** A result contract (`shopper_path`) bound to the message tool adds a confirmation question. With a 2-question limit the run ends unfinished (`:852`). **Fix:** ignore it for the message role.
- **M4, probe p07.** Moving to a lower fallback tier needs complete coverage (`:685`), so TF6's "red disappears → another colour" path never finishes under BM25. **Sound refinement:** if a tier pins an exact SKU, that SKU's observed stockout proves the tier unavailable without global coverage.
- **M5, probe p14b.** The guarantee regex (`:1223`) rejects "Returns all matching products" and "Returns every matching item", so decline and cheapest stay unreachable even with a complete enumeration tool.
- **M6, probe p11.** There is no time or model-call reserve for finishing. At 20 s per call, approval was obtained and then time ran out.

### Low
- With a model pin, quarantine can leave an empty model list → `IndexError` (`:219`; probe p17).
- A recovery question that quotes a 178-character reply can't fit a 200-character message limit (probe p12).
- Wording glitches: "your requested a router", "us cents".
- A failed compile emits no `episode` telemetry event.

---

## 4. Status of S1–S13

| ID | Status | Evidence |
|---|---|---|
| S1 | Partly fixed | Text stock works with grounded availability; a declared unit ("Prices are listed in US cents") works. "USD cents" vs "cents" stays unknown, by policy (p01). |
| S2 | Partly fixed | "Order one…" works, and search records serve when there is no detail tool (p19). The TF6 shapes fail (H2). |
| S3 | Partly fixed | "buyer", "client" and buy-words in read tools are fixed (p02). H3 remains. |
| S4 | Mostly fixed | Detail, search and message errors stay local, and store IDs in the opening are ignored. Order errors need the invented flag (H1). |
| S5 | Fixed in scope | The budget-gap decline works with complete enumeration (p14b). M5 remains. |
| S6 | Fixed | Approvals name identity and total; a refusal leads to an alternative; counter-questions are bounded (p09, p05). |
| S7 | Partly fixed | H4 remains. |
| S8 | Fixed | A harmless "if"/"but" buys; a genuine condition stays pending (p09). |
| S9 | Partly fixed | The "Yes, I do." follow-up works (p13). H5 and H6 remain. |
| S10 | Fixed | No answer churn across refreshes (e2e, p09). |
| S11 | Mostly fixed | A 178-character title gives a 66-character approval. Recovery questions can still overflow. |
| S12 | Unchanged, by decision | One 503 still disables Sonnet (p17). |
| S13 | Fixed | 0 escapes in 300 fuzz trials (p22). |

**End-to-end, suite-160-shaped task** (budget in US cents in request and records, text stock, 3 messages, 38 steps, approval, hidden `wifi_standard`):

| Variant | Outcome | Steps | Questions | Model calls |
|---|---|---|---|---|
| Plain | Correct (r03) | 9 | 3 | 16 |
| Without the approval sentence | Correct | 8 | 2 | 15 |
| Cheapest, `global: false` | Correct (r07) | 16 | 3 | 30 |
| Cheapest, `global: true` | Unfinished (policy) | 13 | 2 | 28 |
| Nothing fits | Unfinished (policy) | 5 | 0 | 12 |

With `max_steps` 12 the plain task stays correct. With 8 or 6 it buys the wrong router, because the hidden-need question no longer fits the step budget.

## 5. Order of fixes for this agent

1. **No-finish paths with zero or few steps:** C1 (derive spans from quotes), C2, H1, H2.
2. **Interaction:** H3, H4.
3. **Wrong-purchase risks:** H5, H6.
4. **Medium items:** M1, M2, M4 (exact-SKU fallback), M5, M6.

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
