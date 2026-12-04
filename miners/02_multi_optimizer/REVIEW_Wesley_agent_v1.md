# Review of `multi_optimizer` agent_v1 (`constraint_table.v2`, SHA-256 `012e17c8…`): Wesley

| | |
|---|---|
| Review target | [`agent_v1.py`](agent_v1.py): 180,792 bytes, byte-identical to `agent.py` and [`implementations/multi_optimizer/agent.py`](../../implementations/multi_optimizer/agent.py) |
| Delivery | [review-candidates-v1.md](../../notes/review-candidates-v1.md), source commit `f7ef2c8`, implementation `bc9b6d4` (tag `semantic-recovery-ready-v1`) |
| Previous review | [REVIEW_Wesley_round4.md](REVIEW_Wesley_round4.md) (O1–O15), with [errata](../../notes/wesley-round4-reply.md) |
| Date | 2026-12-04 |

Findings are marked **probe** (reproduced offline through the actual entrypoint) or **code** (found by reading). Line numbers refer to this file.

---

## 1. Summary

- **The optimizer core is right in an exhaustive world.** In probe P24, each of these picks the true optimum:
  - a fixed-threshold voucher (w2 + g1 = 31);
  - a percent voucher with a cap and an eligible subset;
  - same-seller coupling;
  - shared-SKU stock;
  - a lexicographic tie-break;
  - a quote-tool basket.

  A choice group ("any two of three") also works.
- **Round-4 fixes:**
  - a "no" no longer loops;
  - a refusal carrying a new requirement reselects;
  - wrapped and bare replies behave the same;
  - query refinement exists;
  - procedure phases exist;
  - approvals are readable.

  Finishes on my round-4 probes rose from **49 to 59** (§2.6).
- **Two wrong-purchase paths remain:**
  - a negated condition answered through a "meaning" question buys the excluded item (H3);
  - alphabetical hidden-need fields miss the real need (H4).
- **Several no-finish paths remain:**
  - ordinary approval wording trips a lexical guard and stops the run (H1);
  - membership and meaning questions repeat until the steps run out (H2);
  - the recorded TF6 cart contract and the upstream fixture tools can't complete (H6);
  - clause offsets (§2.4) and other optional fields abort compilation (H7).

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
## 3. Findings for `multi_optimizer`, ranked

### H1. Ordinary approvals stop the run silently
**High · probe P21, P28.C**

The lexical guard at `:2079-2082` voids an answer containing `if`, `unless`, `but`, `must be` and similar words, and the run then `break`s (`:2616`) with no `blocked` event. Each of these replies, with an interpreter that answers yes, stops at step 6 of 38:

- "Yes, go ahead - but please be quick about it."
- "Yes please, if it's still in stock."
- "Yes. It must be in stock, of course."
- "Sounds great, why not? Go ahead."

The guard also *misses* conditions. "Yes, as long as it costs under 25 credits." with an extractor that says yes buys the 30-credit item (P28.C).

**Fix:**

- Have the interpreter return typed conditions, and check each against evidence.
- When the guard fires, send one short yes/no reconfirmation that restates the facts, instead of stopping.

### H2. The same question repeats until the steps run out
**High · probe P22.D, P24.9, P29**

`ask` remembers a proposal only when the answer is None (`:2147-2150`).

- **Meaning answers.** "At least 10000 mAh" against a listing value of "20000mAh": "For Power bank A (a), does capacity=20000mAh satisfy your condition ge 10000 mAh?" is sent **25 times in 28 steps**. A meaning answer records nothing for `lt`/`le`/`gt`/`ge` (`:2089`).
- **Parent records.** `member()` always returns unknown for a product-level parent record (`:1139`), yet acquisition keeps asking about it (`:2257`). "Is BL22B headphones red (h1) the requested headphones?" is sent 24 times. With a 3-message limit, the last two messages are spent on it.

**Fix:**

- Remember every asked proposal.
- Skip parent lines during acquisition.
- Store a pass/fail per listing and condition from a confirmed answer, or parse the quoted number when its unit literal equals the condition's unit.

### H3. A negated condition buys the excluded item
**High, wrong purchase · probe P23.A, control P23.A2**

The request "not plastic" is compiled as `not(material eq plastic)`. Listing `a` is "Tritan copolyester" (20 credits) and `b` is steel (30).

1. The agent asks: "does material=Tritan copolyester satisfy your condition eq plastic?"
2. The shopper replies: "No, that doesn't satisfy it - Tritan is a plastic and I said no plastic."
3. The interpreter reads "no", so the atom is stored as "different" and the negation passes. **`a` is bought.**

The same intent compiled as a flat `ne` buys `b` (`:2275`, `:2087-2091`, `:1219-1220`).

**Fix:** ask the fact neutrally ("Is Tritan copolyester plastic?") and apply the polarity inside the table. Alternatively, ask about the whole condition and store one verdict for it.

### H4. Hidden-need questions follow alphabetical field order
**High, wrong purchase · probe P26, P28.D, P27.1**

The agent picks fields with `sorted(fields - explicit)` (`:2364`):

- **P26, hidden "sugar-free":** it asked about brand, then caffeine, then bought a full-sugar cola.
- **P28.D, 2 messages plus approval:** it asked only about brand and missed "caffeine-free".
- **P27.1, `max_steps` 6–12:** at most one field question.

**Fix:** rank fields by how well they separate the current candidates, and ask about two or three observed fields in one message. Both stay within AGENTS.md's exact-field rule.

### H5. Shopper needs with no matching field block the run for good
**High · probe P22b, P28.B, P27.5**

"No preference on material, but it has to be dishwasher-safe." That fact appears only in `b`'s title. The agent sends "Please confirm the proposed changes: replace predicate:dishwasher_safe from None to None. All other requirements stay." A "Yes" leaves it stuck at "unresolved request revisions", with 32 steps unused.

The same happens for:

- a forced add on a field no listing has;
- withdrawing one alternative of an either/or condition without the revised condition tree (P28.B);
- one malformed revision row (P27.5).

The code is at `:1681-1682` and `:2092-2106`.

**Fix:**

- Check such needs against the listing text through the relate step, quoted as evidence.
- Never keep a pending entry that a confirmation can't resolve.
- Write confirmations in plain language.

### H6. Contracts the agent can't complete
**High · probe P25.1, P20, P22.B; real contract, §2.3**

- **(a) The recorded TF6 cart.** `add_to_cart(product_id, sku)` has no quantity, and cart rows carry none. The agent inspects, adds, inspects, inspects, then stops: "required actual cart cannot be established" (`:904-916`). Compiled without the cart, it orders a variant it never added, although the order tool says "Place the order for a variant in the cart".
- **(b) The upstream fixture tools (`find`/`ask`/`buy`).** Three searches, then "no verified feasible basket", for both bare-ID and full-record rows. Offers become verified only through a detail read (`:861`), rows must be dicts (`:806`, `:837`), and the `offer` role is never run.
- **(c) A message result with an extra key.** `{"reply":"Yes.","turn":1}` and `{"sent":true,"reply":"Yes."}` stop the run after the approval (`:2073`).

**Fix:**

- When the add tool takes no quantity, count one unit per successful add of that SKU, and check the rows are present.
- When no detail tool exists, accept a declared full-record search as evidence, and support bare-ID rows.
- Read the reply from a declared reply path.

### H7. Optional compile fields abort the episode
**High · probe P27.2, P27.3, P20b**

Each of these gives 0 steps after the single repair attempt:

- a clause span off by one character (§2.4);
- `coverage_complete: false`;
- an approval duty with `args: {}`.

The repair message carries only `{"error_class":"ValueError"}` (`:1906-1909`), not the validation message (`:559`, `:567`).

**Fix:** derive spans from quotes; drop an invalid optional clause list with a diagnostic; include the validation message in the repair.

### H8. Text stock is never verified
**High if newer worlds use text stock · probe P26**

`assess` treats any non-boolean, non-numeric stock as unknown (`:1204-1207`). On the suite-160 cola task with stock "In stock" or "Only 2 left", the run stops at step 11 with "no verified feasible basket". With boolean stock, it buys the right product.

The recorded TF5/TF6 worlds use boolean `in_stock` (§2.3), so the prevalence is unknown. Single already supports grounded availability text; multi and mixed don't.

**Fix:** have the relate step return an availability reading tied to that listing's quoted stock text ("Only 2 left" becomes 2). Ambiguous text stays unknown.

### Medium
- **M1, probe P25.4. Order errors.** `{"error":{"code":"stockout"}}` or `{"status":"rejected"}` stops with "order completion remains uncertain", although `b` was available. Only the invented `recoverable: true` flag recovers (`:1779`). **Fix:** treat a delivered error with `finished: false` as a definite no-order, as for single.
- **M2, probe P21, P21b. Counter-questions.** Under a 3-message limit, the approval reserve blocks the factual reply (`:2165`), and the run stops. With no limit, the plain reply "OK." stops it. **Fix:** send one message with the facts plus the approval question.
- **M3, probe P26. Money units (decision).** A store pricing in USD dollars against a request in "450 US cents" never buys (`:1354`). Note that the recorded worlds use one unit in both request and records (§2.3).
- **M4, direct method calls. The bounded search blocks provable optima.** Every item's candidate list includes every non-failing offer, including unopened rows of other kinds (`:1484`), and the 4,096 bound counts internal nodes too. 3 items × 16, 4 × 8, and 3 × 6 plus 20 unopened rows all end "joint proof budget exceeded". Each `best_basket` call takes 0.08–0.40 s and runs at least twice per loop. **Fix:** this belongs in the refinement branch (§5): visit cheaper combinations first, use the listed subtotal as a lower bound, cache per-listing verdicts, drop dominated rows and unopened rows of other kinds.
- **M5, probe P23.B, P27.4. Two more no-finish paths.**
  - A relation between brand labels such as "Samsung Electronics" and "Samsung" has no question path.
  - A detail result that is a string or a list resets the whole store, and search/view repeats for 28 steps (`:921-935`).

### Low
- Query refinement can shrink `k` below the backend default (`k=2` or 4; `:2411`).
- A shared SKU is sent as duplicate purchase lines (P24.4b; `:730`).
- A membership question is asked about a dominated, unopened accessory (P26, cheapest variant).
- Some loop exits `break` without telemetry (`:2615-2623`).

---

## 4. Status of O1–O15

| ID | Status | Evidence |
|---|---|---|
| O1 | Open, by policy | P26 cheapest stops with "complete relevant inventory is not established" at step 9 of 38. |
| O2 | Open, by policy | "Nothing found?" alone doesn't decline (P26). |
| O3 | Partly fixed | The fixture message wording compiles and runs, but the fixture world can't buy (H6b). |
| O4 | Partly fixed | A "no" no longer loops, and one counter-question is answered (P21, P21b). H2 and M2 remain. |
| O5 | Fixed for observed fields | A refusal carrying "stainless steel" reselects `b` and buys (P21). H5 remains. |
| O6 | Partly fixed | The allowance check is fixed. Field order is still alphabetical (H4). |
| O7 | Fixed for the three reviewed shapes | The recorded TF6 shape is still blocked (H6a). |
| O8 | Partly fixed | Detail errors stay local. Order errors (M1) and non-dict results (M5) remain. |
| O9 | Partly fixed | Reply types are validated. H7 remains. |
| O10 | Fixed | Refinement queries run (`k=14`, a "halal" query). The low item about shrinking `k` remains. |
| O11 | Unchanged, by decision | — |
| O12 | Partly fixed | Wrapped and bare replies match, but the guard over- and under-blocks (H1). |
| O13 | Fixed | Procedure phases exist (Kevin's tests). |
| O14 | Fixed for approvals | "May I buy 1 x Widget A (ID a); final payable 30 credits?" Revision confirmations still show internal dicts. |
| O15 | Partly fixed | Sonnet is now used for approvals. Useless membership questions and re-asks remain. |

**End-to-end, realistic task** (boolean stock, hidden need in the 2nd distinguishing field): correct product in 12 steps, 3 messages, 11 model calls (1 compile, 7 relate, 3 interpret; 10 Haiku, 1 Sonnet).

## 5. Order of fixes for this agent

1. **Wrong purchases:** H3, H4.
2. **Zero-step and no-finish paths:** H7 (with §2.4), H1, H2, H6, M1.
3. **Stuck revisions:** H5, M2.
4. **Optional decision:** H8 text stock, once newer record shapes are known.
5. **Then the refinement branch:** M4.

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
