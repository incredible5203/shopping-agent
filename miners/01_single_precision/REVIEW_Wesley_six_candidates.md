# Review of the six-candidate delivery, single precision: S0 `agent.py` and S1 `agent_v1.py` (Wesley)

| | S0 primary | S1 alternative |
|---|---|---|
| File | [`agent.py`](agent.py) = `implementations/single_precision/agent.py` | [`agent_v1.py`](agent_v1.py) = `implementations/single_precision/alternate.py` |
| Identity | `single_precision.verification_fsm.v3`, 212,740 bytes, SHA-256 `1f8adf52d9b9…` | `single_precision.obligation_graph.v1`, 128,688 bytes, `b1554821972d…` |
| Delivery | [six-agent-delivery.md](../../notes/six-agent-delivery.md), sources `f85f1bc`, build `36a046b`, manifest `miners/six-candidates.json` | |
| Previous review | [REVIEW_Wesley_agent_v1.md](REVIEW_Wesley_agent_v1.md), assessed in [wesley-agent-v1-assessment.md](../../notes/wesley-agent-v1-assessment.md) | |
| Date | 2026-12-04 | |

Method: probes drive the real `run_episode`/`agent_main` with an ideal scripted model and a scripted shopper; the same scenario was run on both files. I re-ran the key probe of every High and wrong-purchase finding, and each reproduced. **P** = probe, **C** = code reading. Line numbers apply to the file named.

---

## 1. Summary

- **S0 has fixed most of last round's findings within the accepted boundaries.**
  - An off-by-one clause span no longer ends the episode.
  - Message verbs are recognised; one-unit order wording works; parent variants buy; hedged preferences are kept.
  - The repeated-read loops are gone.
  - 0 of 300 fuzz runs let an exception escape.
- **S0's remaining defects:**
  - optional nulls in later extractions still crash (C2);
  - the recorded TF6 cart now loops `inspect_cart` until the steps run out (a regression from H2's repair);
  - hidden-need ties still break alphabetically and buy the wrong router;
  - a **wrong SKU is bought from an undeclared parent field**. This is new, and S1 shares it.
- **S1 is a genuine rewrite with real strengths** (cleaner routing, quote-based handling of the ledger, no answer churn). But it has **no purchase path for the recorded TF5/TF6 cart contract**, and several liveness gaps that S0 handles: a membership "No", an unbindable listing, one search error, a request with no budget, and hidden needs on cheapest tasks.
- **Recommendation:** keep **S0** as the single-family candidate. Treat S1 as an experimental alternative until S1-1 to S1-6 are fixed (§5).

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

## 3. S0 (`agent.py`): status of previous findings and new issues

| ID | Status | Evidence |
|---|---|---|
| C1 clause offsets | Partly fixed | P: a +1 span shift and a missing final "." now buy in 4 steps (previously 0). Reserved targets are published. The "Nothing found?" sentence still has no documented target, and `:344` forbids labelling an obligation `context`. Labelled `procedure` with `[]`, it ends at 0 steps with a generic diagnostic. |
| C2 nulls | Partly fixed | P: a typed re-extraction is added. Optional nulls in `observe` (events, conversions, number formats), in `relation` (values, bindings) and `clarifications: null` still raise `TypeError` at step 2–3 (`list(None)`, `:2549`). `opening_claims`/`conversions` null still gives 0 steps. |
| H1 order errors | Fixed in accepted scope | P: a generic error stays uncertain (by decision); declared refusals recover. |
| H2 TF6 contract | Partly fixed, **regression** | P: all six one-unit wordings buy, and variants buy. **On the recorded TF6 cart (rows have no quantity and no total), S0 calls `inspect_cart` 28 times until step 30**, with 34 model calls. Previously it raised at step 2. It buys only if the cart view reports a total (`observe_cost` needs a total, `:1416-1418`; `sync_cart` has no futility bound, `:2750-2757`). |
| H3 tool roles | Fixed | P: 6 of 6 message verbs, 5 of 5 read wordings. |
| H4 pending entries | Partly fixed | P: a field-name target is confirmed. Restoring a retired requirement with wording like "I do need it red after all" stays unresolved (the regex at `:2166` needs restore/again/require). The confirmation can read "Should I replace color from red to red ?". |
| H5 hidden needs | Partly fixed | The two-question cap is lifted when reserves allow. P: case A2 still buys the **wrong router** (alphabetical tie-break, one field per question). |
| H6, M1, M2, M3, M5 | Fixed | P (hedged add; 6 steps instead of 17; 5 instead of 18; `shopper_path`; enumeration wording) |
| M4 fallback tiers | Open, by decision | P: a colour-tier stockout under BM25 stays unfinished. |
| M6 time reserve | Partly fixed | P, 20 s per call: the task now finishes but skips the hidden-need question and buys the **wrong router**. |
| Lows | Fixed | New wording glitches: "for 45 ?" and "from red to red ?". |

**New in S0, shared with S1:**

- **Wrong SKU from an undeclared parent field.** P, `q04b`: for "red widget", both agents buy the **blue** variant `blue-1`. The parent row's top-level `color: "red"` is inherited by every variant, because `field()` falls back to the parent record (`agent.py:1466-1469`; S1 `:819`). **Fix:** read parent fields for a variant only through a declared shared-attribute binding; otherwise the field is unknown for that variant.
- **`money_unit: null` gives 0 steps** (P, both).
- **A decline tool that requires `reason` raises `ValueError`** (P, both).
- **Under NOT, a literal mismatch counts as "different"** (`:1514-1515`). "crimson" passes "anything but red" without a question; only the approval reply can catch it.

## 4. S1 (`agent_v1.py`): findings, ranked

1. **S1-1. No purchase where a cart view exists without a line-argument quote tool. This includes the recorded TF5/TF6 contract.**
   **Critical · P `q02`**
   - On the recorded TF6 tools and response shapes, S1 stops after `search` and `view` (2 steps).
   - It also stops when `inspect_cart` reports a total, and when an argumentless `quote_cart` exists. S0 buys when the cart view reports a total.
   - Causes:
     - `cost()` returns None whenever a cart-view or quote action exists without a current quote (`:1005-1006`), so there are no options;
     - `cart_work` runs only for options (`:1782`);
     - `do_quote` can't call an argumentless quote (`:1383-1389`);
     - `payable_proof` needs a total (`:789`);
     - `read_cart_lines` reads only `observation["lines"]`, while TF6 uses `cart` (`:687`).
   - Kevin's parity worlds all include a quote tool with line arguments, so the tests miss this.
   - **Fix:** select candidates without requiring a quote, then add the item, view the cart, and require the quote (where one exists) before approval. In a price-only contract, accept the observed `id`/`sku` cart rows of single-unit insertions as the known cart, with payable = the current offer price.
2. **S1-2. A membership "No" stalls the episode.**
   **High · P `q04`**
   "Does Red widget holder (w1) satisfy…?" answered "No, that is not what I want." leaves S1 unfinished at step 4; S0 buys w2. A "No" is stored only in `answers` (`:1327`), and the plan just skips w1's question (`:1776`). **Fix:** record the membership as false on "No", and prefer known members before asking.
3. **S1-3. New conditions aren't re-checked against listings already opened.**
   **High · P `q03`**
   Suite-160 shape, cheapest with `global: false`: the hidden "Wi-Fi 6" leaves the cheaper Wi-Fi 5 rows unknown, so the optimum fails (`:1127`) and the run doesn't finish. S0 buys r07. `transaction()` never re-interprets (`:1213-1266`). **Fix:** after a committed string condition, re-run the relation extraction on live listings, within reserves.
4. **S1-4. A request with no budget can't buy priced listings.**
   **High · P `q10`**
   With an empty money unit and a listing priced in credits, S1 stops at step 2; S0 buys. `cost()` always converts to the rules' unit (`:980`, `:604-615`). **Fix:** with no budget, compare only like units, and still require a known price.
5. **S1-5. Wrong SKU from an undeclared parent field.**
   **High, wrong purchase · P `q04b`**
   Shared with S0; see §3.
6. **S1-6. Loops and early termination that S0 handles.**
   **Medium-High · P `q05`**
   - An unbindable listing is read 29 times, and w2 is never read (no read bound, `:1724-1736`).
   - A property follow-up is sent 22 times (`ask()` overwrites `pending`, `:1321`, and drops `retried`, `:1529`).
   - One transient search error ends the episode, because the signature is recorded before the call and the same arguments are refused (`:1338`, `:1363`).
   - A 166-character title over a 200-character limit ends the run with no message (`:1778`, `:1870`).
7. **S1-7. Proxy errors are treated as uncertain dispatch.**
   **Medium · P `q07`**
   A `PostResult` with status 429 or 400, and fenced non-JSON content, are classed as uncertain dispatch, so Sonnet is disabled for the rest of the episode (`:175`, `:218`). S0 classifies these correctly. **Fix:** read the error status first, and treat non-JSON as invalid output.
8. **S1-8. Strict compilation.**
   **Medium · P `q06`**
   - `objective {"mode":"none","scope":null}` gives 0 steps.
   - Repair diagnostics are bare names (`invalid_clause`), contrary to the accepted C1 repair.
   - The protocol never lists clause kinds (`:234`), yet the validator accepts only five (`:432`).
9. **S1-9. Value questions inside NOT.**
   **Medium · P `q04`**
   Only a "Yes" is recorded as atom-true (`:1825`); a "No" is discarded (`:1327`). **Fix:** phrase the question with the atom's polarity, and record "No" as false.
10. **S1-10. Low-severity items.**
    - A change extracted from "not blue" is applied with no guard (`q08b`).
    - "Buy 1 of the item" isn't recognised as one unit (`:1400`).
    - Internal IDs and snake_case field names appear in questions.
    - **An obligation S1 loses that S0 keeps:** a conditional approval ("as long as it arrives this week") is never queried, and a bare "Yes" to the re-asked approval drops the condition (`:1531-1535`).

## 5. S0 vs S1 on the same scenarios

| Scenario | S0 | S1 |
|---|---|---|
| Plain purchase with "Yes." / "Not a problem, go ahead" / counter-question then yes | buys | buys |
| Budget cut to 80; "Blue, please." | correct | correct |
| Retired requirement restored ("after all") | unfinished | buys |
| Suite-160 plain, hidden Wi-Fi 6 | correct | correct |
| Hidden need with ports also distinct (A2) | **wrong router** | correct only through record key order; with the field order changed, **wrong router** |
| Cheapest, `global: false`, plus a hidden need | correct (r07) | unfinished |
| Recorded TF6 cart | unfinished after 30 steps (loop) | unfinished at 2 steps |
| TF6 cart view with a total | buys | unfinished |
| Membership "No" / unbindable listing / search error | buys / buys / buys | unfinished ×3 |
| Request with no budget | buys | unfinished |
| Stockout or price change after approval | recovers | recovers |
| Upstream `find`/`ask`/`buy` | buys | buys |
| Parent `color` leak | **wrong SKU** | **wrong SKU** |
| Global cheapest; nothing fits | unfinished (policy) | unfinished (policy) |

## 6. Recommendation and fix order

1. **Both files:** the parent-field leak (wrong SKU) and the recorded TF6 cart (S0 loop, S1-1).
2. **S0:** the remaining C2 nulls; deterministic, evidence-ranked hidden-need fields (H5, M6); the H4 restore wording.
3. **S1, if it stays a candidate:** S1-2 to S1-9.

**Keep S0 as the family's candidate for now.**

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
