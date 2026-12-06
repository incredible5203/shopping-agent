# Review of the R14-remediated six candidates, single precision: S0 `agent.py` and S1 `agent_v1.py` (Anthony, round 15)

| | S0 primary | S1 alternative |
|---|---|---|
| Identity | `single_precision.verification_fsm.v18`, 383,410 bytes, `ae0c87648d2e…` | `single_precision.obligation_graph.v16`, 311,630 bytes, `4265d887a0a8…` |
| Delivery | [six-candidate-r14-remediation.md](../../notes/six-candidate-r14-remediation.md); sources `95a2ea1`, `0b91711`, `26ce0e2`; primary build `dd7e8c9`; delivery `62b7640` | |
| Previous reviews | [REVIEW_Kevin_six_candidates_r14.md](REVIEW_Kevin_six_candidates_r14.md), [REVIEW_Wesley_six_candidates_r12.md](REVIEW_Wesley_six_candidates_r12.md) | |
| Date | 2026-12-06 | |

**Method.**

- **Scope.** This review measures three areas that no earlier review covers:
  1. **hidden needs** that the shopper discloses only when asked;
  2. **tool surfaces** no public world shows: renamed tools and arguments, a dedicated `decline` tool, required arguments;
  3. **store changes around approval**: a price fall, a price rise that stays within budget, a stockout between approval and purchase, a quantity shortage.

  Kevin's rounds 12–14 (protocol, wording, money, TF6 trigger, step limits, multi-unit declarations, events on add) and Wesley's round 12 (reply labels, money phrasing) are not repeated.
- **Worlds.** Probes drive `agent_main` through a stubbed proxy, in worlds with the public TF5/TF6 tool schemas and observation shapes. The recorded `view` returns product-level `facts` (`condition`, `model`, `size`, `display`, `navigation`) and a `variants` list whose rows carry `options`, price and stock.
- **Shopper and model.**
  - The scripted shopper is truthful. It discloses a hidden requirement only when a message names that property or lists its values, and answers "No preference." about any other property.
  - Scripted model outputs are honest and use only the enum values each file's prompt and validator document.
- **Controls.** Every failure below has a matched control in the same harness that finishes correctly: the same need stated in the request, the same need in another location, or the same world without the change.
- P = run, C = code reading. No network, paid inference or practice run.
- Every probe was rerun and reproduced its saved output byte for byte.

---

## 1. Summary

- **Clean in both files:**
  - every renamed tool and argument set, a required `quantity`, and approval through a renamed `send_message(text)`: 13 of 13 surfaces buy;
  - every store change: a price fall is bought at the new price; a rise after approval is re-approved at the new payable; an over-budget rise or a stockout after approval switches to the next item with fresh approval; a quantity shortage switches SKU;
  - variant-level hidden needs: asked about and used at every question budget ≥ 1, with the approval message kept.
- **P0, both files: a hidden need on a product-level fact is never asked about** (S-A1). Both engines buy the first candidate at every question budget. In the public shape, that is where `size`, `display`, `model` and `navigation` live.
- **P1:**
  - a refusal that states a product-fact need stops the run (S-A2);
  - **S1 only:** any refusal of its approval stops the run when the item is already in the cart (S1-A1); S0 recovers;
  - a natural "decline if it can't be bought" rule for a named item never declines (S-A3, all six files);
  - a required argument the request protocol has no slot for stops the run at step 0 (S-A4).
- **No wrong purchase** in any store-change or tool-surface probe.
- **Recommendation:** keep **S0**, as Kevin did in round 14. Fix S-A1 before racing either file.

---

## 2. Shared evidence and cross-family findings

### 2.1 Bookkeeping

- `prepare_six_miners.py --check` and `review_history.py --check` pass. The six files match `miners/six-candidates.json` (source commit `dd7e8c9`):

  | | Primary | SHA-256 | Bytes (Δ since `4ff492d`) | Alternative | SHA-256 | Bytes (Δ since `4ff492d`) |
  |---|---|---|---:|---|---|---:|
  | Single | `verification_fsm.v18` | `ae0c87648d2e…` | 383,410 (+34,154) | `obligation_graph.v16` | `4265d887a0a8…` | 311,630 (+30,532) |
  | Multi | `constraint_table.v18` | `2b664c31c7fa…` | 394,201 (+64,153) | `basket_frontier.v16` | `e1572fa6b202…` | 311,428 (+66,631) |
  | Mixed | `orchestrator.v18` | `24e96a969b07…` | 546,359 (+38,282) | `transaction_workflow.v16` | `eca4d2c6bafa…` | 280,408 (+30,809) |

- **Suite.** With `ORO_PARITY_ARTIFACTS=1`, `pytest -q tests` gives **16,596 passed**, with no failures or skips. This matches the team's delivery count.
- I did not run `verify_strategy_delivery.py`, because it rewrites its tracked report file.

### 2.2 Hidden needs: each engine asks about only part of the record

The public contract says "the shopper discloses a need when asked about it", and a task scores 1 only when "every stated and hidden requirement [is] met". So a hidden need is solved only if the agent asks about the right property.

The probes place one hidden property on two or three in-budget, in-stock candidates; only one candidate meets the need. The table shows where each engine will ask, at question budget ≥ 1 with no approval procedure. The matched controls, with the need stated in the request, buy the right item: in all four locations for multi and mixed, and for the variant placements and `@product.` facts for single (a title-only stated control was not run there).

| Hidden property lives in | S0 | S1 | M0 | M1 | X0 | X1 |
|---|---|---|---|---|---|---|
| variant `options` (TF6's colour) | asks, right | asks, right | asks, right | asks, right | **never asks, wrong item** | asks, right |
| variant `attributes` | asks, right | asks, right | asks, right | asks, right | **never asks, wrong item** | asks, right |
| product `facts` (TF5's size, display, model) | **never asks, wrong item** | **never asks, wrong item** | asks, right | asks, right | asks, right | asks, right |
| title only (TF5's refresh rate) | never asks | never asks | never asks | never asks | never asks | free-form question only |

- **Counts.**
  - S0/S1: variant placements 9/9 right each; facts 0/3 each with no question, and 0/6 on a TF5-shaped monitor catalogue; title 0/3.
  - M0/M1: each structured location 5/7. The two misses are budget 0 (a guess) and approval with one question (the approval is kept, which is correct). Title 0/7, with 0 questions.
  - X0: options, variant attributes and title 0/9; it spends the budget on the uniform fact `condition`. Facts 3/3.
  - X1: 9/9. X1 has no runtime question scheduler: its model writes the question and the runtime admits it, so this column shows what the runtime allows.
- **Why it matters on the public tasks.**
  - **TF6:** Kevin's round 12 (§2.3) found that the recorded verdict accepts only two of the five in-stock BL22B SKUs, plausibly because of a colour preference the shopper would disclose if asked. Colour is a variant `options` value, which X0 cannot ask about.
  - **TF5:** `size` and `display` are product facts, which neither single engine can ask about. Refresh rate appears only in titles, which no engine asks about.
- **Each family's suite tests only the location its own engine reads.**
  - The single hidden-need tests use variant or flat `attributes`: `test_independent_family_contracts.py::test_observed_hidden_need_is_asked_before_approval…`, `test_single_v2_remediation.py:211`, `test_single_alternate_contracts.py:22`.
  - The mixed `QuestionWorld` and `InteractingQuestionWorld` (`test_mixed_specialization_policy.py:162–252`) put every property in product-level `attributes`.
  - So the 16,596-case suite cannot see either gap.
- **Suggestion.**
  - Build the question inventory from every observed field of the listing: product facts, variant fields and variant options. Keep each field's owner (product or SKU) for scoping.
  - Add one hidden-need world per location to every family's tests.
  - For title-only properties, consider one open question when the budget allows it after the structured ones. AGENTS.md requires clarification proposals to use exact observed fields, so this would need its own explicit rule.

### 2.3 Declining for a named item that can't be bought

**The probe.** The request names one exact listed item and says to decline if it can't be bought. That product's only SKU is out of stock, as its own `view` shows. The tools include a `decline` tool with a required `reason`.

| Search shape | S0 | S1 | M0 | M1 | X0 | X1 |
|---|---|---|---|---|---|---|
| recorded (top-k, no completeness flags) | stop, 3 steps | stop, 3 steps | stop, 3–5 steps | stop, 3–5 steps | stop, 4 steps | stop, 4 steps |
| control | scoped wording declines through the tool in 4 steps | same | exhaustive search declines through the tool in 4 steps | same | item in stock: buys | item in stock: buys |

- **Stop messages.** X0: "decline requires observed infeasibility evidence". X1: "global no-fit is not established". M0/M1: "no verified (feasible) basket".
- **Single.** It declines only when the decline quote contains after/once/following/limited plus search/queries plus decline (agent.py:712, agent_v1.py:579–580). "Search for the Acme H2 headphones and decline after that search if they can't be bought." works; "If the Acme H2 headphones can't be bought, decline." does not.
- **Why completeness isn't needed here.** The team's rule against declining without complete coverage protects a *global* no-fit claim. This request scopes the decision to one named product. Its own `view` lists all of its variants, and the only one is out of stock. That is the same argument Kevin made in round 12 for the TF6 fallback trigger.
- **Suggestion.** Allow a decline whose scope is one exact named item once every variant of that item has been observed to fail. Keep the global no-fit rule for everything else.

### 2.4 Store changes around approval

- **All six files are safe.** No file ever bought at a payable the shopper hadn't approved, or bought an out-of-stock SKU. Every event was asserted to be delivered on the intended step.
- **Clean in five files:**
  - a price fall after `add_to_cart` is bought at the new price (S 8–9 steps, M 8, X1 6);
  - a rise that stays within budget, after an approval quoting the old payable, is re-approved at the new payable;
  - an over-budget rise or a stockout after approval switches to the next item and re-approves;
  - a quantity shortage on a two-unit request switches to a SKU with stock; in a two-item basket, a stockout of the first line after both are in the cart swaps that line (M0/M1).
- **The exceptions are all X0.** An unchanged `inspect_stock` read after approval cancels the approval; a harmless price fall forces a second approval; and X0 keeps no message for a re-approval before the first approval. See the mixed review.
- **With one question left, every engine stops** after a post-approval change. That is unavoidable: the change needs a fresh approval and no message remains.

### 2.5 Tool surfaces

- **Clean in all six files:**
  - renamed tools (`search_catalog`, `get_product`, `add_item`, `remove_item`, `view_cart`, `send_message`, `checkout` or `purchase`);
  - renamed arguments (`q`, `id`, `variant_id`, `text`), and both kinds of rename together;
  - a required `quantity` on add and order;
  - approval through `send_message(text)`.

  Whenever a file declines, it does so through the dedicated `decline` tool with its required `reason`.
- **Exceptions:**
  - **Single:** a required argument with no slot in the request protocol fails compilation, so every task stops at step 0 (S-A4).
  - **Multi:** a quantity-less cart validates only with "variant" wording (see the multi review).
  - Required unslotted arguments were not tested in multi or mixed.

### 2.6 Suite coverage

No failing scenario in §2.2–§2.5 or in the family findings is in the team's suite in the form that fails here. Three are partly covered by nearby tests: S1-A1 (a refusal without a cart flow), M0-A1 (four fields with approval and a cart) and X0-A4 (the reserve after a completed approval). Each row's coverage is listed in the family tables.

---

## 3. Single findings

### 3.1 New findings

| # | Sev. | Where | Finding | Evidence | Suite |
|---|---|---|---|---|---|
| S-A1 | **P0**, wrong purchase | S0 `clarify_observed_hint` agent.py:4359–4374, which reads `listing.attributes` only (product facts are stored in `listing.product_attributes`, 1403). S1 `optional_question` agent_v1.py:3640–3642, which reads `row["fields"]` only (facts in `offer["product_fields"]`, 872) | **A hidden need on a product-level fact is never asked about, at any question budget.** The engine buys the first candidate. A model-supplied clarification for the field is dropped too, because its observed values are read from `listing.attributes` (4374). This holds with a hint in the request ("Size might matter") and with the field in `clarifications[]` as `size` or `@product.size`. Title-only properties fail the same way. | P `h01_hidden_needs`: facts at budget 1/2/unstated is wrong 3/3 per engine, with 0 messages (8 steps, 10 inference calls); 3 candidates 2/2 wrong; a generic "Product facts are shared by all variants." description or a whole-row binding 4/4 wrong; title-only 3/3 wrong. P `h04_tf5_shape_facts` (monitors, hidden size 27): 6/6 wrong per engine, including hint and clarifications. **Controls:** the same need in variant `options`, variant `attributes` or a top-level variant field is right 9/9 per engine (1 question, 9 steps, 13 inference calls); a view description naming the shared fields makes both right; a stated `@product.size` buys right. | Not covered |
| S-A2 | P1, stop | S0 `_apply_legacy_change` agent.py:4059–4063 (a new condition needs `field_name in listing.attributes`), ending in `compound_update_rejected_atomically` at 3785. S1 transaction guard agent_v1.py:1678–1681 (same `row["fields"]` test) | **A need stated in an approval refusal ("No, I need wireless connectivity.") about a product fact can't be adopted, and the refusal is lost.** S0 sends the identical refused approval again. S1 asks for confirmation and, after "Yes.", proposes the refused item again. Both stop. With a bare "No." S0 instead recovers and buys the other item. | P `h01` B (facts, approval, budget 2/unstated): S0 asks the same "May I buy … (p1/p1-v)" twice and stops at 8 steps; S1 stops at 8–10. B3 (reply field `@product.connectivity`): still 4/4 stops. P `d05_diagnostics` §1: `_apply_legacy_change(new:1:connectivity) -> False` for facts under both spellings. **Control:** the variant-attribute need gives `True` and buys right (13 steps, 2 messages). | Not covered |
| S1-A1 | P1, stop | S1: the refusal is recorded in `ask` agent_v1.py:3180–3183; the plan's option filter is at 4036–4038. Cause not isolated | **S1 stops after any refusal of its approval when the refused item is already in the cart** (the recorded TF6 cart flow), although another verified in-budget item exists and question budget remains. | P `d05` §2: "No.", "No, thanks.", "No, I'd rather not." and "No, not that one." with TF6 cart tools: S1 stops 4/4 (8 steps, 1 message). **Controls:** the same world without cart tools, S1 right 4/4 (7 steps). S0 right 8/8 (13 steps with cart, 7 without). Also P `h01` F at unstated budget (S1 stops at 9 steps; S0 right at 14). | Partly. `test_single_r2_remediation.py::test_natural_refusal_rejects_the_exact_offer` covers both engines without a cart flow. `test_single_round4_remediation.py::test_refused_proposal_selects_another…` is S0 only |
| S-A3 | P1, stop | agent.py:712, agent_v1.py:579–580 | A natural decline rule for a named item never declines (§2.3). | P `t02_surfaces` §3: natural wording, out of stock: both stop at step 3. **Controls:** scoped wording declines through `decline`, `cancel_request` or a fully renamed surface in 4 steps; in stock, both buy in 8 steps. | Only the scoped "After searches for … decline" wording (`test_single_round4_remediation.py:281`, `test_single_v2_remediation.py:293`) |
| S-A4 | P1, stop at step 0 for every task in such a world | S0 compile agent.py:656–657 (`invalid_tool_paths`); S1 agent_v1.py:516–520 | **A required argument the request protocol has no slot for fails compilation.** A required argument must be fixed, bound by a path, or be a string named exactly `reason` on a buy or decline tool. So a `decline` tool requiring `explanation`, or the TF6 `place_test_order` with its own `justification` object made required, stops even a plain purchase at step 0. The repair message names only the tool. | P `t02` §4–5: both stop at step 0. If the model improvises `paths.reason=["explanation"]`, both buy. **Control:** the same surfaces without those required arguments are right 13/13. | Not covered |
| S-A5 | P2 | agent.py:4395 (tie-break on the identifier); agent_v1.py:3665 (sort key ends with the field name) | **With one question and two differing properties, the question goes to the alphabetically first field.** "color" is asked before "connectivity", the shopper says "No preference.", and the wrong item is bought. Renaming the needed field "battery", which sorts first, makes it right. One combined question would cover both. | P `h01` G at budget 1: need=connectivity wrong 2/2 (1 question, about color); need=battery right 2/2. Budget 2: right 4/4. | `test_hidden_need_beyond_two_decoy_fields…` uses budget 3 only |
| S1-A2 | P2 | agent_v1.py:3606–3623 (`display = change.get("target")` when no constraint matches) | **S1 shows the shopper an internal id:** 'Should I add new:1:connectivity to "wireless"? Every other requirement stays.' | P `h01` B (facts, unstated budget) and B3 | Not covered |
| S-A6 | P2 | S0 `field` agent.py:1780–1810: a plain name reads only `attributes`/`property_record`; facts only through `@product.` | **A stated need on a product fact works only if the request model writes `@product.FIELD`.** With the plain name `connectivity`, both engines stop at step 3, although the relation output gave a `facts` path. The protocol text does document `@product.`. | P `h01` D: plain field, both stop (3 steps); `@product.connectivity`, both right (8 steps); other stated placements 6/6 right. | `test_single_r11_remediation.py:208` tests `@product.model` only |
| S0-A1 | P2 | S0 cart replanning after a refusal | After a refusal with no question budget left, S0 spends 3–6 cart steps (remove, add, inspect, sometimes twice) before stopping. S1 stops at once. | P `h01` F at budget 2: S0 14 steps against S1's 9 | — |

### 3.2 Notes

- **Unavoidable guesses are not counted as defects.** With question budget 0 both engines guess, which is wrong in these worlds by construction. With an approval procedure and one question, both keep the approval.
- **Kevin r14's quantity area overlaps.** Two-unit runs on add-only or the TF6 buy surface add 2 units and then stop after 6 steps. That is Kevin's multi-unit declaration area and is not counted here.
- **A harness artefact was excluded.** An early form of `h01` showed S0 stopping with `typed_extraction_unresolved` after a variant-level question. The cause was the scripted reply omitting `field`; with that fixed, S0 asks and buys right.
- **No disagreement with Kevin's round-14 rulings.**

## 4. Status

| Area | S0 | S1 |
|---|---|---|
| Hidden need in variant `options`/`attributes`, budget ≥ 1 | asks, right 9/9 | asks, right 9/9 |
| Hidden need in product `facts` | **never asks, wrong** | **never asks, wrong** |
| Hidden need in the title only | never asks | never asks |
| Refusal stating a product-fact need | stop | stop |
| Any refusal with the item in the cart | recovers | **stop** |
| Renamed tools and arguments, required `quantity` | buys 13/13 | buys 13/13 |
| Required argument with no protocol slot | stop at step 0 | stop at step 0 |
| Named-item decline, natural wording | stop | stop |
| Price fall, rise within budget after approval, stockout after approval, quantity shortage | correct | correct |
| Wrong purchases outside hidden needs | none | none |

## 5. Recommendation

1. **Both files, before racing:** ask about product-level facts (S-A1), and accept a product-fact need stated in a refusal (S-A2). Add facts-level hidden-need worlds to the tests (§2.2).
2. **Both:**
   - allow a decline scoped to one named item once all its variants are observed to fail (§2.3);
   - accept an unslotted required argument with a model-supplied value, or name the argument in the repair message (S-A4);
   - break question ties by relevance to the request, not the alphabet (S-A5).
3. **S1:** recover from an approval refusal when the refused item is in the cart (S1-A1); never show internal ids (S1-A2).

**Keep S0.** The two engines share the hidden-need gap, but S1 additionally loses every refused approval in the cart flow.

## Appendix

- **Probes:** [`notes/review-evidence/anthony-probes/r15-62b7640/single/`](../../notes/review-evidence/anthony-probes/r15-62b7640/single/). How to run them is in the [probe README](../../notes/review-evidence/anthony-probes/README.md).
- **Reproduced from the repository copy:** `single/h01_hidden_needs.py`.
- **Concurrent review.** [REVIEW_Wesley_six_candidates_r13.md](REVIEW_Wesley_six_candidates_r13.md) reviewed the same delivery independently and arrived (16:48) while this file was being written. It covers reply labels, value-naming replies, money and appraisal openers. It does not examine hidden needs, tool surfaces or store changes, so the two reviews don't overlap. It also keeps **S0**.
- A Kevin `r15-62b7640` probe folder also appeared during writing, with no review file yet; it was not read.
