# Review of the six-candidate delivery, mixed adaptive: X0 `agent.py` and X1 `agent_v1.py` (Wesley)

| | X0 primary | X1 alternative |
|---|---|---|
| File | [`agent.py`](agent.py) = `implementations/mixed_adaptive/agent.py` | [`agent_v1.py`](agent_v1.py) = `implementations/mixed_adaptive/alternate.py` |
| Identity | `mixed_adaptive.orchestrator.v3`, 382,512 bytes, SHA-256 `50f2ad94ddd2…` | `mixed_adaptive.transaction_workflow.v1`, 83,876 bytes, `a6df2bf8c512…` |
| Delivery | [six-agent-delivery.md](../../notes/six-agent-delivery.md), sources `f85f1bc`, build `36a046b`, manifest `miners/six-candidates.json` | |
| Previous review | [REVIEW_Wesley_agent_v1.md](REVIEW_Wesley_agent_v1.md), assessed in [wesley-agent-v1-assessment.md](../../notes/wesley-agent-v1-assessment.md) | |
| Date | 2026-12-04 | |

Method: probes drive the real `run_episode`/`agent_main` with an ideal scripted model and a scripted shopper on actual tool contracts; the same scenario was run on both files. I re-ran the key probe of every High and wrong-purchase finding, and each reproduced. **P** = probe, **C** = code reading.

---

## 1. Summary

- **X0 is the most robust agent in the delivery.**
  - Clause-ledger offsets, inventory-vs-clause coverage and the max-steps/no-fit/finish targets are fixed.
  - Most ordinary approvals, including "Not a problem, go ahead" and "No problem, but please hurry", now buy, and the wrong-exclusion is fixed.
  - The recorded TF6 cart, quantity-less rows and `place_test_order` work.
  - 0 of 600 fuzz runs let an exception escape, with 0 wrong purchases.
  - A suite-160-shaped task buys correctly in 8 steps, or 9 with a mid-task budget cut.
- **X0's remaining defects:** a few approval and revision wordings, and some unflagged order-error shapes (by policy). One new latch: "No, don't change it." in reply to a revision confirmation.
- **X1 is a small, clean rewrite** (84 KB, ≤ 17 KB requests, one model call per step on productive paths). But it isn't ready:
  - it can **buy the wrong item after a misread negated revision, without asking** (X1-2);
  - exceptions escape `agent_main` in 45 of 600 fuzz runs;
  - the GPT-6 Luna fallback is unreachable;
  - a single unresolved reply blocks every later purchase;
  - it drops the opening, the contract price unit and the bounded-decline scope that X0 supports.
- **Recommendation:** keep **X0** as the family's candidate. X1 needs X1-1 to X1-5 fixed before any comparison (§6).

---

## 2. Shared evidence

### 2.1 Bookkeeping

- **Checks.** `prepare_six_miners.py --check` and `review_history.py --check` pass. I confirmed beforehand that both write only when `--check` is absent.
- **Identity.** All six files match `miners/six-candidates.json` and their implementation sources byte for byte: `implementations/<family>/agent.py` for the primaries and `alternate.py` for the alternatives.
- **Suite.** With `ORO_PARITY_ARTIFACTS=1`, `pytest -q tests` → **2,177 passed**, matching the delivery record.
- **Working tree.** Clean before and after. Every probe ran with `PYTHONDONTWRITEBYTECODE=1`.

### 2.2 Compliance with ORO's code rules

| Check | Result |
|---|---|
| Structural overlap, 15 pairs (identifiers and literals normalised; 12-node shingles) | Reproduces the delivery table. Jaccard from 0.009 (X0/X1) to **0.034 (M0/M1)**. Same-family pairs: S0/S1 0.025, M0/M1 0.034, X0/X1 0.009. |
| Identical normalised functions (≥ 25 nodes) | M0/M1: 6 (`valid_action`, `tier_dominates`, `normalized`, `aggregate_lines`, `put`, `quoted`). M0/X0: 1 (token counter). All other pairs: 0. |
| Prompts, 7-word shingle Jaccard (ORO checks prompts separately) | Reproduces the delivery table exactly. Highest is **M0/M1 at 0.044**, with 109 shared shingles. These form 12 runs, 181 words in total, all **extraction-schema field lists** such as "predicates key item field op eq ne lt le gt ge one_of value unit hard quote…", not natural-language instructions. Every other pair is ≤ 0.025. |
| Banned constructs and lookup tables | None in any of the six: no `base64`/`binascii`/`codecs`/`zlib`, no `exec`/`eval`/`__import__`, no obfuscated or non-ASCII identifiers. Each imports only `src.agent.proxy_client` beyond the standard library, so no candidate loads another. The large literal dicts are record and context builders, not product, unit or attribute tables. |
| Archived winners and raw leaders (333 sources, parsed with `ast` only) | Highest structural containment of any one source in each candidate: S0 3.8%, S1 4.2%, M0 4.3%, M1 4.5%, X0 4.1%, X1 4.1%. That is generic Python-pattern level. |

**Conclusion:** six genuinely different architectures. M0/M1 is the closest pair: its six shared functions are small invariants (quantity aggregation, dominance, path setting), and M1 mirrors M0's JSON field names. This is evidence, not clearance, and ORO publishes no threshold. If M0 and M1 ever go on separate hotkeys, the mirrored schema vocabulary is the one place where the pair resembles each other. Don't rename fields just to move a score; change them only for a real design reason.

### 2.3 Real recorded contracts: a correction for this round

The recorded TF5/TF6 episodes use an **older contract** (`oro.environment_episode.v1`, with a `call_trace` of responses carrying `calls`, `turn` and `user_message`). In those recordings, the shopper's reply, and even unprompted remarks such as "wait, is that still available?", arrive in `user_message`, while the message tool itself returns `{"sent": true}`.

The current validator returns only `{observation, finished, step}` (`public/oro/subnet/validator/session_registry.py`). The current reference agent says the reply "comes back as the tool result". So the multi reviewer's "neither agent can obtain consent with the TF5 reply shape" describes the old contract, not a current defect. Kevin should still confirm that current worlds never send unprompted shopper messages, since no agent has a channel for them.

The recorded **tool schemas** are still relevant evidence: `add_to_cart(product_id, sku)` without a quantity, `place_test_order(product_id, sku)`, and cart rows without quantities.

### 2.4 Corrections from Kevin's assessment that I accept

- `finished: false` alone doesn't prove that no order was placed.
- Declared no-order refusals already recovered without the `recoverable` flag. The real defect was the order in which effects are classified.
- A fresh explicit "Yes" to an exact change question is new authorisation. The defect was the confusing wording, not an unauthorised flip.
- A model-supplied clause ledger must not be silently dropped.
- "Only `context` can pass" was too broad. An existing item ID can also pass.

The findings below are judged against those boundaries.

---

## 3. X0 (`agent.py`): status of previous findings and new issues

| ID | Status | Evidence |
|---|---|---|
| F1 clause ledger | Fixed within the boundary | P: an off-by-one span buys (8 steps); `coverage_complete: false` and the max-steps/no-fit/finish targets buy. `targets: []` still gives 0 steps, as intended. |
| F2 reply gate | Partly fixed | P: "Not a problem, go ahead", "No problem, but please hurry", "Yes, please proceed.", "Okay, buy it." and "Yes/Sure, go ahead." buy, and the nonmember exclusion is fixed. "Yes, that works for me.", "Yep, buy it." and "Yes, please proceed with the purchase." still don't. |
| F3 revisions | Partly fixed | P: "can only spend 2000 US cents" buys (9 steps, 3 messages), and confirmations read plainly. Still deadlocked: "I can't go over…" and "Make it … max" (the reserve refuses the confirmation). Still latched: "Yes, blue." and "Keep it at 100." |
| F4 order errors | Partly fixed, within policy | P: the literal "no order was placed" recovers. Unflagged shapes stay unknown (accepted), but the agent still spends its 3rd message on a re-approval while the effect is unknown. |
| F5 TF6 contract | Mostly fixed | P: the real `add_to_cart`, quantity-less cart rows and `place_test_order` work. `place_test_order {}` and "Buy 1 unit…" still fail. |
| F6, F7, F8 | Fixed | P |
| F9 question length | Partly fixed | A 55-character combined question exists but is ID-only. The TF6 standalone membership question is about 400 characters. |
| F10 hedge scan | Fixed within scope | A comma-joined clause still stays pending. |
| Lows | Duplicate reads fixed; Sonnet pin unchanged (policy) | The planner prompt is 27,285 bytes, and requests run 33–46 KB. |

**New regression in X0:** "No, don't change it." in reply to a revision confirmation now latches the revision. It passed on the preserved v1.

## 4. X1 (`agent_v1.py`): findings, ranked

1. **X1-1. One unresolved reply blocks every later purchase.**
   **High · P `probe_latch`, `e2e_x1_matrix`**
   - An unclassified approval or revision reply goes into `pending`, as does any reply containing "budget", "instead", "change", "drop", "withdraw", "no longer" or "only spend" (`:1024-1027`). Buy and decline both refuse while anything is pending (`:830`, `:841`).
   - 12 of 19 ordinary approvals stay unresolved, including "Yes, go ahead.", "sure, go ahead", "Absolutely." and "Yes! Go ahead.". X0 accepts all four.
   - A re-asked "Yes." doesn't clear the entry: 8 steps, 3 messages, no purchase.
   - The hidden-need reply "Any bulb is fine, as long as it stays within my budget." blocks forever; X0 buys.
   - **Fix:**
     - let an unresolved reply void only that approval attempt;
     - let a fresh unconditional approval of the same basket supersede it;
     - let the model close a keyword flag with a sourced "no change" disposition;
     - keep conditions and counter-questions unresolved.
2. **X1-2. A misread negated revision is applied without any question.**
   **High, wrong purchase · P `e2e_negation`, `probe_negation`**
   - The guard (`:866`) only matches do not / don't / never / if / unless / maybe / perhaps, and a replacement needs only the new value to appear somewhere in the quote (`:895`). 9 of 12 negated phrasings apply directly, including "keep red, not blue", "I said red, not blue." and "Blue? No, red.".
   - End to end: the reply "LED, please. Keep it black, not white." with a misread change **buys the white L03**, with or without an approval duty. The approval text "May I buy 1 x L03 (item 1) for 1500 US cents?" never shows the colour, so the shopper can't catch it.
   - X0 asks for confirmation first.
   - **Fix:** any negation token ("not", "no", "n't", "instead of"), or a new value inside a negated span, routes to the plain revision question. Name the changed property in the approval text.
3. **X1-3. Exceptions escape `agent_main`.**
   **High · P `fuzz_escape`, `probe_escape`**
   - 45 of 600 fuzz runs escape; X0 has 0. Examples: `AttributeError` at `validate_goals:329` and `:284`, and in a generator at `:853`.
   - Causes: `AttributeError` isn't caught (`:1108`), and `observe`/`reduce` run outside the `try` (`:1129`, `:1021`). A missing `next`, `next` or `question` given as a string, a bare string inside `interfaces`/`updates`/`profile`, and a "Yes." to a generated withdraw on a grouped test (`ContractError`) all escape.
   - **Fix:** catch per round, add `isinstance` guards, and pre-validate revision propositions.
4. **X1-4. The Luna fallback is unreachable.**
   **High if the provider misbehaves · P `probe_routing`**
   - The code always takes `candidates[0]` (`:1099`), and Haiku is disabled only for a model mismatch or returned reasoning.
   - With Haiku returning 429 or 400 every time, X1 uses Sonnet twice, then only Haiku, and stops at step 2. With Haiku returning 503, it stops at 0 steps after 6 calls. X0 buys in all three cases via Luna.
   - **Fix:** try the next approved model within the same round.
5. **X1-5. The membership question shows only IDs, and is mandatory for every named kind.**
   **High · P `x1tf6`, `e2e_x1_matrix`**
   - "Does 6654650946622172303/4547174329-4 meet your requested headphones identity for item 1?" (`:740`). On TF6, "yeah that's the one" and a counter-question both end with no purchase.
   - Every suite-160 request names a kind and allows 3 messages. In the approval world, a mid-task revision and the stockout/price recovery after approval both fail with "message budget exhausted" for a named kind; X0 buys. `reserve()` ignores the membership message (`:686`, code).
   - **Fix:** show the title and relevant attributes; offer a combined membership-plus-purchase question when approval is required; reserve that message.
6. **X1-6. Medium-severity items.**
   - Fenced JSON, or JSON after a prose line, gives 0 steps: X1 uses bare `json.loads` (`:187`), while X0 strips fences.
   - A comma-joined hidden-need clause ("LED only, I don't want halogen.") stops at step 5; X0 buys.
   - Unflagged order errors stay unknown permanently, by policy, but X1 still spends a message re-approving.
   - Requests with no budget can't buy when the store reports a currency (`:522`, `:601`).
   - **`policy_view.opening` is never read** (`:203-209`); X0 ingests it.
   - Attribute units are never populated, so "40 W" and "5 V" stay unknown; list attributes are unknown and `contains` is rejected; "$24.00" and "2,400" don't parse; there's no contract price unit.
7. **X1-7. Low-severity items.**
   - The revision confirmation (107 characters) fails at `maxLength` 100.
   - There's no bounded-decline scope (X0 has `decline_scope`).
   - A 9-step task needs ≤ 30 s per model call.
   - The worst-case time after the 262 s check is about 460 s, against the 300 s sandbox limit (code).

## 5. X0 vs X1 on the same scenarios

| Scenario | X0 | X1 |
|---|---|---|
| Approval world, ideal model | L02, 8 steps / 2 messages | L02, 8/2 for a generic kind; 9/3 for a named kind |
| "Yes, go ahead." / "sure, go ahead" / "Absolutely." | buys | **blocked** |
| Mid-task budget cut, approval world | L04, 9/3 | generic kind: L04; named kind: **no purchase** |
| Hidden-need reply that mentions the budget | L01 | **blocked** |
| "LED only, I don't want halogen." | L02 | **stops** |
| Misread "keep black, not white" | asks first | **buys white** |
| Stockout or price change after approval | correct | generic kind correct; named kind fails |
| Literal no-order sentence or `recoverable` flag | L04 | L04 |
| Recorded TF6 tools | buys | buys |
| Fenced JSON | buys | **0 steps** |
| Haiku returning 400/429/503 | buys via Luna | **0–2 steps** |
| Fuzz escapes | 0 of 600 | **45 of 600** |
| Opening, contract price unit, bounded decline | supported | **not supported** |
| Global cheapest; nothing fits; fallback tiers under BM25 | unfinished (policy) | unfinished (policy) |

Model calls per environment step: X0 makes about 0.88 planner calls plus actor calls (about 1.13 in total). X1 makes 1.0 on productive paths and 1.75–2.5 in stalled runs.

## 6. Recommendation and fix order

1. **X0:** the remaining approval and revision wordings (F2, F3, including the new "No, don't change it." latch); no re-approval message while an order effect is unknown; a compact, titled membership question for TF6-style listings.
2. **X1, before any comparison:**
   - X1-2 (wrong purchase);
   - X1-3 (escapes);
   - X1-4 (Luna fallback);
   - X1-1 (pending latch);
   - X1-5 (membership question);
   - then restore the opening, price unit and bounded-decline support.

**Keep X0 as the family's candidate.**

---

## Appendix: method and evidence

- **Targets.** The six files in `miners/six-candidates.json` (sources `f85f1bc`, delivery `36a046b`), checked byte-identical to `implementations/<family>/agent.py` and `alternate.py`.
- **Probes.** Three family reviews drove both files of each family through the same scripted worlds, using the previous rounds' probes plus new ones. I re-ran the key probe of every High and wrong-purchase finding on the file concerned, and each reproduced its recorded outcome. Scripts and outputs are in the session scratchpad (`review6/single`, `review6/multi`, `review6/mixed`, `six-independence`). They can be added to `notes/review-evidence/wesley-probes/` like the earlier rounds.
- **Independence.**
  - The structural comparison is `notes/review-evidence/wesley-probes/round4-1211214/independence/structure.py`, run with its quadratic near-function step skipped.
  - The prompt comparison is an independent 7-word-shingle computation.
  - The winners scan parsed 333 archived sources with `ast` only; nothing was imported or run.
- **Upstream evidence.**
  - `public/oro/subnet/validator/session_registry.py`: the current response shape.
  - `public/oro/src/agent/environment_agent.py`: the reply comes back as the tool result.
  - `public/oro/trajectory-viewer/tests/fixtures/oro-episodes/TF5-ranking-200000.json` and `TF6-recovery-200000.json`: recorded episodes under the older `oro.environment_episode.v1` contract.
  - `public/oro/subnet/tests/world_pack_fixture.py`; `winners/research/public-request-taxonomy.json`.
- **Limits.** All model and shopper replies are scripted. Nothing here measures real extraction accuracy, hidden-need recall, latency, cost, practice or race score, or server acceptance. The live frequency of each failure is unknown.
