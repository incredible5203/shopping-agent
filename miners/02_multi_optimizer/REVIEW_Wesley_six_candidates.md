# Review of the six-candidate delivery, multi optimizer: M0 `agent.py` and M1 `agent_v1.py` (Wesley)

| | M0 primary | M1 alternative |
|---|---|---|
| File | [`agent.py`](agent.py) = `implementations/multi_optimizer/agent.py` | [`agent_v1.py`](agent_v1.py) = `implementations/multi_optimizer/alternate.py` |
| Identity | `multi_optimizer.constraint_table.v3`, 198,850 bytes, SHA-256 `f75a7b8bb14b…` | `multi_optimizer.basket_frontier.v1`, 110,402 bytes, `7fa8a70405dd…` |
| Delivery | [six-agent-delivery.md](../../notes/six-agent-delivery.md), sources `f85f1bc`, build `36a046b`, manifest `miners/six-candidates.json` | |
| Previous review | [REVIEW_Wesley_agent_v1.md](REVIEW_Wesley_agent_v1.md), assessed in [wesley-agent-v1-assessment.md](../../notes/wesley-agent-v1-assessment.md) | |
| Date | 2026-12-04 | |

Method: probes drive the real `run_episode`/`agent_main` with an ideal scripted model and a scripted shopper; the same scenario was run on both files through one harness. I re-ran the key probe of every High and wrong-purchase finding on both files, and each reproduced. **P** = probe, **C** = code reading, "isolated" = a direct method call.

---

## 1. Summary

- **Both optimizers are correct in exhaustive worlds:** vouchers (threshold, cap, eligible subset), same-seller coupling, shared-SKU stock, lexicographic tie-breaks, choice groups, payable totals, and pruning of dominated rivals.
- **M0 fixed last round's wrong purchases:**
  - **H3:** the negated material condition now buys the right item.
  - **H1:** the "as long as under 25" condition now blocks the 30-credit item.
  - **H2:** no question repeats any more.
  - **H6:** the recorded TF6 cart works when declared.
- **M0 still has:** a **wrong purchase** from text stock combined with a revealed need (P41); stops on natural-language answers to condition questions; and a new block introduced by the H1 repair.
- **M1 has the better hidden-need behaviour**, and aggregates shared SKUs correctly. But it has liveness defects that M0 doesn't:
  - Pareto requests with several non-dominated options never finish. That is the normal TF5 situation.
  - Asking for approval before the cart busy-loops until the deadline.
  - One failed listing call ends the episode.
  - The basket search enumerates everything (241 s of CPU on 4 items).
  - Its compile prompt omits fields the code depends on.
- **Recommendation:** keep **M0** as the family's candidate; it finishes more reliably. Port the *behaviour* of M1's better hidden-need handling into M0's own design (§6).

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

## 3. M0 (`agent.py`): status of previous findings and new issues

| ID | Status | Evidence |
|---|---|---|
| H1 qualified approvals | Partly fixed | P30: an "as long as under 25" condition with a 30-credit item is not bought. Over-blocking is fixed only when the clarification is answered with exactly "Yes."; a natural answer ("Yes, that was just a reminder") stops the run. The clarification is a double negative ("Does that add no new requirement…?", `:2271`). |
| H2 repeats | Fixed for repeats; **liveness regression** | P31: no repeated questions. But only a literal "Yes."/"No." settles a condition (`:2193`). "Yes, steel is not plastic." and "Yes, 20000mAh is plenty." never settle it (P31.B, natural replies → no finish). |
| H3 negation | Fixed | P23.A, P31: no wrong purchase with literal, natural or explanatory replies. |
| H4 field order | Partly fixed | Fields are ranked by number of distinct values, with ties still alphabetical. P41: the hidden "sugar-free" need is missed. |
| H5 unmatched needs | Mostly fixed | A title fact bound through `facts` buys (P44). An unresolved row still reads "replace predicate:dishwasher_safe from None to None". |
| H6 contracts | Fixed when declared | P36: the TF6 cart with a declared `variant_membership` recovers from stockout on add, stockout after approval and a price rise. Bare IDs remain identity-only. |
| H7 compile | Partly fixed | P42: off-by-one spans are recovered, and the repair carries the detail. Still 0 steps on kind casing ("cola" vs "Cola"), gaps of only "," or ".", and null optional containers. |
| H8 text stock | Partly fixed; **wrong purchase** | A stock reading is tied to the request revision (`:1144`). Once a hidden need is revealed, c2's stock becomes unknown and c2 is never re-read. P41 with text stock: hidden "caffeine" → no finish; hidden "sugar" → **buys c1, the wrong cola**. With boolean stock it buys correctly. |
| M1/M3 | Unchanged, by decision | — |
| M2 counter-questions | Partly fixed | With no message limit, an "OK." reply to the info message stops the run (`:2261`). M1 finishes this case. |
| M4 search bound | Partly fixed | `@price` and objective "none" are instant. `@payable_total` with basket scope (the field M0's own prompt prescribes) still hits the 4,096 bound at 3 × 16 (isolated). At the entrypoint, 3 items take 32 steps and 4 items don't finish (P35). |
| M5 | Fixed | — |
| L2 duplicate lines | Unchanged | P24.4b: duplicate purchase lines for a shared SKU. |

**New regression from the H1 repair (M0 only):** "No, keep it under 50 credits." is applied as a budget change, but a stale `consent_condition` entry (`:2176-2182`) then blocks forever (P47).

## 4. M1 (`agent_v1.py`): findings, ranked

1. **M1-1. The compile prompt omits fields the code depends on.**
   **High · C, with consequences P**
   - `COMPILE` (`:199`, 2,887 characters) never names:
     - `line_slots`, `line_args`, or cart `mode: variant_membership`;
     - the `@price`/`@payable_total`/`@stock` field names;
     - `decline_scope`, `opening_claims`, `requires_quote`, `number_format`, `conversions`, `unit_literal`, `records.events`;
     - what Pareto means.
   - Kevin's tests pass only because scripted contracts supply these fields.
   - Consequences: no `line_slots` → no purchase (P51); no cart mode → 24 consecutive `inspect_cart` calls (P25.1); criterion `price` instead of `@price` → no finish (P32.6).
   - **Fix:** document M1's own vocabulary in its own words, independently of M0's text.
2. **M1-2. Busy loop until the deadline.**
   **High · P52, P40**
   - "Ask me before adding anything to the cart" (`when: before_cart`) in a cart world: after 7 steps M1 loops with no action until 262 simulated seconds and never checks out. M0 checks out.
   - The same happens when a message after approval returns an error.
   - Cause: `:1101`, `:1106` and `:394` clear consent but keep the approval duty marked done, so `:1251` continues without acting.
   - **Fix:** when consent no longer matches the proposal, re-open the approval duty. Add a no-progress guard that stops with a reason.
3. **M1-3. Pareto never finishes when more than one option is non-dominated.**
   **High · P32.1**
   - Three non-dominated options end "potentially competitive unknown basket"; M0 buys. This is the normal shape of the recorded TF5 request.
   - Cause: `:779` treats *incomparable* the same as *unknown*.
   - **Fix:** in Pareto mode, accept a selection that nothing strictly dominates when every vector is defined.
4. **M1-4. The basket search enumerates everything and never stops early.**
   **High · P35, isolated P34**
   - 4 items × top-10: 241 s of CPU and no finish.
   - The 20,000 bound is hit at 3 × 27 and 4 × 12, even with objective "none".
   - `:741-760` has no early exit, and `:745` puts unopened rows of other kinds into every item's domain.
   - **Fix:** return the first verified basket when the objective is "none"; keep unopened other-kind rows out of a domain; add a lower bound for price-only objectives.
5. **M1-5. One failed listing-interpretation call ends the episode.**
   **Medium-High · P38**
   A 503 on one call stops the run at step 2 (nothing catches it at `:942`/`:953`). M0 recovers and buys. **Fix:** catch per listing and continue.
6. **M1-6. Conditions settle only on a literal "Yes."/"No."**
   **Medium · P31, shared with M0**
   The questions also show raw operators: "is material=steel ne plastic ? … NOT is applied separately" (`:1019`). **Fix:** ask a neutral natural-language fact question, and accept the interpreted yes/no when the reply carries no contrary explanation.
7. **M1-7. A stale consent condition blocks reselection.**
   **Medium · P47b**
   "Yes, but keep it under 50 credits." is applied, yet the run stops with "unresolved shopper update" (`:1041-1043`). **Fix:** tie the condition to that proposal, and clear it when the new total satisfies it.
8. **M1-8. Medium-severity items.**
   - Optional containers sent as `null` give 0 steps (P50, `:234-298`).
   - Revision wording gates stop runs: "doesn't matter anymore", "not essential", "Keep red, not blue" (P37, `:820`/`:824`).
   - Model roles are swapped: optional preference answers go to Sonnet and the purchase approval to Haiku, because both branches of `:879` evaluate to the same value (P43).
9. **M1-9. Low-severity items.**
   - A view tool whose description says "…ends the session" is classed as a purchase (`:332`).
   - With `max_steps` 6, the last step is spent on a re-read after approval (P27.1; M0 buys).
   - A schema pattern Python's `re` can't compile (`\p{L}`) raises `re.error` out of `agent_main` (P39.a; same in M0).
   - An unapproved model pin stops without a telemetry event.

## 5. M0 vs M1 on the same scenarios

| Scenario | M0 | M1 |
|---|---|---|
| Vouchers, same seller, tie-break (P24) | correct | correct |
| Shared-SKU stock and purchase lines (P24.4b) | correct; duplicate lines | correct; one aggregated line |
| TF6 cart, stockout and price changes, declared mode (P36) | correct | correct |
| Pareto, three non-dominated options (P32.1) | buys | **no finish** |
| Approval before cart (P52) | checks out | **busy loop** |
| 503 on one listing call (P38) | buys | **stops** |
| 3 items / 4 items × top-10 (P35) | 32 steps / no finish | 16 steps / no finish after 241 s of CPU |
| Hidden need, no message limit (P8.1) | **wrong item** | correct |
| Text stock plus a revealed need (P41) | **wrong item** or no finish | correct |
| Counter-question, then "OK." (P21b) | stops | buys |
| "No, keep it under 50" (P47) | stops | buys |
| Natural answers to condition questions (P31) | stops | stops |
| `max_steps` 6 (P27.1) | buys | no finish |
| Global cheapest; nothing fits | unfinished (policy) | unfinished (policy) |

Neither agent silently dropped an obligation the other keeps. The divergences are over-blocks or liveness failures, and the only wrong purchases are M0's hidden-need and text-stock cases.

## 6. Recommendation and fix order

1. **M0:**
   - the text-stock re-read after a revealed need (wrong purchase);
   - evidence-ranked hidden-need fields, taking M1's behaviour as the reference but implementing it independently;
   - natural answers to condition questions;
   - the stale `consent_condition` regression;
   - payable-total basket search beyond 3 × 16.
2. **M1, if it stays a candidate:** M1-1 to M1-5 first.

**Keep M0 as the family's candidate for now.**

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
