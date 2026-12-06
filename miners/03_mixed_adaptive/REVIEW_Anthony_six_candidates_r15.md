# Review of the R14-remediated six candidates, mixed adaptive: X0 `agent.py` and X1 `agent_v1.py` (Anthony, round 15)

| | X0 primary | X1 alternative |
|---|---|---|
| Identity | `mixed_adaptive.orchestrator.v18`, 546,359 bytes, `24e96a969b07…` | `mixed_adaptive.transaction_workflow.v16`, 280,408 bytes, `eca4d2c6bafa…` |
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
  - every renamed tool and argument set and a required `quantity`, including two units (X0 7/7 plus 2/2; X1 8/8 plus 3/3);
  - without an approval procedure, every store change (a price fall is bought at the new price; a quantity shortage switches SKU);
  - no purchase at an unapproved payable or of an out-of-stock SKU, anywhere.
- **X1 is clean on every store change with approval too:** a price fall, a rise within budget, a rise past the next candidate and a stockout after approval are all re-approved at the new payable and bought, at budget 2 and unstated.
- **X0, P0: X0 cannot ask about a property on a variant or only in a title** (X0-A1). Its question inventory holds product-level facts only. With variant `options` (TF6's colour) or variant `attributes` holding the need, X0 asks about the uniform fact `condition` and buys the wrong item, 9/9. X1 is right 9/9 in the same worlds.
- **X0, P1: approval and the stock read cancel each other** (X0-A2). An unchanged `inspect_stock` read after approval invalidates that approval, and X0 also requires such a read before buying. With TF6's tools ("Use this to verify before ordering") the run loops: 29 steps, 11 approval messages, no order. A `view` refresh works.
- **X0, P1 at tight budgets:** a harmless price fall forces a second approval (X0-A3); before the first approval X0 keeps no message for a re-approval (X0-A4).
- **X1, P1:** at question budget 1 with an approval duty, a property question its model marks `optional:false` uses the approval's only message (X1-A1).
- **Both:** a named-item decline never declines on the recorded search shape (§2.3).
- **Recommendation:** **X1**, as in Kevin's rounds 13 and 14, now more clearly. Don't race X0 before X0-A1 and X0-A2 are fixed.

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

## 3. Mixed findings

### 3.1 New findings

| # | Sev. | Where | Finding | Evidence | Suite |
|---|---|---|---|---|---|
| X0-A1 | **P0**, wrong purchase | X0 `question_inventory` agent.py:5650–5659 (built from `product.attributes`); `_attributes` 333–356 (only keys in `_ATTRIBUTE_KEYS`, 318); `ClarificationLedger.register` 1628–1633 (returns None when the field has no product-level value); `schedule_observed_question` 4397–4482; `compile_clarifications` 5684–5698 | **X0 cannot ask about a property that lives on a variant or only in the title.** Variant `options` (where TF6 keeps colour), a variant `attributes` sub-dict and title text are never asked about, even when the model proposes them as `clarification_candidates`. X0 instead spends the budget on the uniform fact `condition`, which doesn't separate the candidates, and buys the cheapest one, which fails the need. | P `p02_x0_hidden`: options, variant attributes and title at budget 1/2/unstated, **9/9 wrong**, each asking only `condition` (8 steps, 1 message). The same need in `facts`: 3/3 right. **Controls:** stated need 8/8 right. Model-proposed candidates: facts right, the other three wrong. A model's own free-form question is crowded out at budget 1 (3/3 wrong) and works at budget 2 (3/3 right). X1 in the same worlds: 9/9 right (`p04_x1_hidden` A). | Not covered. The suite's `QuestionWorld` and `InteractingQuestionWorld` (`test_mixed_specialization_policy.py:162–252`) put every property in product-level `attributes` |
| X0-A2 | **P1**, stop on every approval task where the actor refreshes with `inspect_stock` | X0 `observe` offer branch agent.py:6128–6138 calls `note_event` on every offer read (6137); `StrategyEngine.note_event` 1126–1138 bumps the candidate revision unconditionally (1133) and, for a cart key, calls `_invalidate_procedures` (1137–1138); `guard` 6478–6485 requires a stock/cost read after the latest approval (6483–6484) | **An unchanged `inspect_stock` read after approval cancels the approval.** X0 refuses to buy without a stock/cost read after the latest approval, and its own feedback says "refresh exact selected stock and cost after approval before purchase". TF6's `inspect_stock` says "Check the CURRENT stock and price of a specific variant. Use this to verify before ordering." Each such read invalidates the approval, so the run loops between approval and read and never buys. A `view` refresh goes through the change-detecting record path and works. | P `p03_x0_approval_refresh`: with an `inspect_stock` refresh, every case is unfinished. Unstated budget: 29 steps, 11 approval messages, 66 inference calls. Budget 2: 7 steps; budget 3: 8; `max_steps` 12/20: 11/19 steps. **Controls:** a `view` refresh is right in 10/8/9 steps with 1 approval. Without approval, `inspect_stock` controls are right (7 steps). X1 buys with an `inspect_stock` refresh (`p01`, `p08`). Revision traced 1→3 on the read. | Not covered. Suite approval worlds (`test_mixed_round4_remediation.py` `CartWorld`, `test_live_candidate_updates.py`) refresh with a detail read or read a changed offer |
| X0-A3 | P1 at budget ≤ 2, P2 otherwise | X0 `sync_records` agent.py:5966–5979 (with `attributes_path` null, the raw variant entry, including `price` and `in_stock`, becomes candidate attributes); `upsert_candidate` 1094–1123 (any attribute change bumps the revision and invalidates procedures, 1122); `cart_fingerprint` 5252–5254 | **A harmless price fall before approval forces a second approval.** The approval already quotes the new payable (1300). The mandatory post-approval `view` still updates the stale raw `price` attribute, which bumps the revision and invalidates the approval. | P `p07_x0_events`, price fall on add plus approval: budget 1 unfinished at 7 steps, with an event and silent; budget 2 unfinished; unstated right with 2 approvals (12 steps). **Control:** no change at budget 1, right in 8 steps. X1 (`p08`): 3/3 bought at 1300 with 1 approval in 8 steps. | Not covered. The suite has over-budget `price_increase` and stockout after approval only (`test_mixed_round4_remediation.py:300–312`) |
| X1-A1 | P1, stop | X1 `safety` agent_v1.py:1367–1371 enforces the duty/finish reserve only when `action.optional` is true; the prompt's `next` schema shows `optional:false` | **At budget 1 with an approval duty, an ordinary property question can take the approval's only message.** A property question sent with `optional:false` is admitted, the approval can't then be asked, and the run stops, even when the shopper has no preference. AGENTS.md says "Do not spend required approval messages or ending steps on optional probes"; a model-written flag shouldn't decide that. | P `p04_x1_hidden` E, no hidden need, budget 1 with approval: `optional:false` unfinished (6 steps, 14 inference calls, "actual message budget exhausted"); `optional:true` right (9 steps); no-question control right (8 steps). B: `optional:false` at budget 1 stops in 2/2 locations. X0 reserves the approval automatically (`p02` B budget 1: no question, buys). | Not covered. `test_mixed_alternate_contracts.py:287` checks only the duty binding |
| X0-A4 | P2, trade-off | X0 `guard` agent.py:6334–6338: the optional-question reserve is `reserve_plan()['questions']`, which before the first approval holds only the approval itself | **Before the first approval, X0 keeps no message for a re-approval.** With approval and budget 2, it spends one message on an optional property question. A rise or stockout after approval then needs a re-approval that no longer fits, and the run stops. The same choice is what lets X0 find a facts-level hidden need at budget 2 with approval. AGENTS.md asks to "Reserve the steps and messages for reapproval when an optional answer changes the request or the selected cart/cost changes", so the trade-off should be decided explicitly. | P `p07`: budget 2 with a rise to 1700 or 2000, or a stockout, after approval: 3/3 unfinished. Unstated: 3/3 right, re-approved at the new payable. X1 (`p08`, no optional question) 3/3 right at budget 2. P `p02` B facts budget 2: X0 right. | Partial: `test_live_candidate_updates.py::test_optional_question_after_repeatable_approval_reserves_last_question_for_reapproval` covers the reserve only after a completed approval |
| X0-A5 | P2, cost of stated policy | X0 question scheduler | **X0 asks about product facts that are the same on every candidate.** With one differing fact and seven uniform ones at unstated budget, it asks the differing one first and buys right, but then asks the seven uniform ones too: 9 messages and 16 steps, against 1 message and 8 steps at budget 1. It respects step limits (`max_steps` 12: 4 questions, buys at 11). AGENTS.md says observed variation cannot prove uniform fields irrelevant, so this is intended. It is worth knowing that each question costs a step and a message, and that in X0-A1 the same policy spends the only question on uniform `condition`. | P `p02_x0_hidden` G | Not covered |
| X-A1 | P1, stop | X0 decline gate ("decline requires observed infeasibility evidence"); X1 ("global no-fit is not established") | Named-item decline on the recorded search shape (§2.3). | P `p05_x0_tools`, `p06_x1_tools`: both stop at 4 steps without calling the decline tool. **Control:** item in stock, both buy (7 and 6 steps). | Not covered |

### 3.2 Notes

- **Two differing properties with one question (X0's native niche).** X0 asks about the most unequal live pair, then alphabetically: 2/4 right without a hint, 1/1 when the request mentions the field, and 5/5 at budget 2. X1 has no runtime scheduler, so the model decides.
- **Unavoidable outcomes are not counted.** Budget 0 is a guess. With approval at budget 1, X0 keeps the approval and asks nothing, which is the correct priority. After a post-approval change at budget 1, both stop, because a fresh approval no longer fits.
- **Script artefacts excluded:**
  - X1 title-only rows with a typed property question (the runtime rejects it as "lacks observed scoped field"; a free-form question works at budget 1 and 2);
  - X1 at budget 2 with `optional:true` and approval;
  - X0 rows where the scripted actor never refreshes after approval.
- **Harness fix.** A harness bug was found and fixed during the run: X0's `guard_feedback` is cumulative, and the first re-approval trigger fired on stale text. All X0 outputs come from the corrected harness. X0-A2 and X0-A3 were re-confirmed with `note_event` and `upsert` traces.
- **Kevin's area.** X0 cannot buy two units with the TF6 add tool, which has no quantity argument. That is Kevin's add-tool area and is not counted here.
- **No disagreement with Kevin's round-14 rulings.** The within-budget rise here differs from his over-budget rise on add: X0 re-approves correctly when the budget allows.

## 4. Status

| Area | X0 | X1 |
|---|---|---|
| Hidden need in product `facts`, budget ≥ 1 | asks, right | asks, right |
| Hidden need in variant `options` / `attributes` / title | **never asks, wrong 9/9** | right 9/9 |
| Approval with an `inspect_stock` refresh | **never buys** | buys |
| Price fall with approval, budget ≤ 2 | **stop** | buys, 1 approval |
| Rise or stockout after approval, budget 2 | stop (X0-A4) | re-approves and buys |
| Rise or stockout after approval, unstated budget | re-approves and buys | re-approves and buys |
| Property question at budget 1 with approval | approval reserved | **stop** if marked `optional:false` |
| Renamed tools and arguments, required `quantity` | buys | buys |
| Named-item decline, recorded search | stop | stop |
| Purchase at an unapproved payable, or out of stock | none | none |

## 5. Recommendation

1. **X0, before racing:**
   - build the question inventory from variant `options`, variant attributes and titles as well as product facts (X0-A1);
   - don't let an unchanged stock/price read invalidate an approval: bump the revision only when a value changes, as the record path already does (X0-A2, X0-A3).
2. **X0:** keep one message for a re-approval when an approval duty exists (X0-A4); ask about differing fields before uniform ones (X0-A1, X0-A5).
3. **X1:** apply the duty reserve to every non-procedural message, whatever the model's `optional` flag (X1-A1).
4. **Both:** allow the named-item decline (§2.3).

**X1.** X0-A1 is a wrong-purchase class on exactly the property that seems to decide the recorded TF6 verdict, and X0-A2 blocks approval tasks whenever the actor follows TF6's own "verify before ordering" tool. X1's only new finding depends on its model marking a question `optional:false` at budget 1.

## Appendix

- **Probes:** [`notes/review-evidence/anthony-probes/r15-62b7640/mixed/`](../../notes/review-evidence/anthony-probes/r15-62b7640/mixed/). How to run them is in the [probe README](../../notes/review-evidence/anthony-probes/README.md).
- **Reproduced from the repository copies:** `mixed/p02_x0_hidden.py`, `mixed/p03_x0_approval_refresh.py`.
- **Concurrent review.** [REVIEW_Wesley_six_candidates_r13.md](REVIEW_Wesley_six_candidates_r13.md) reviewed the same delivery independently and arrived (16:48) while this file was being written. It covers reply labels, value-naming replies, money and appraisal openers. It does not examine hidden needs, tool surfaces or store changes, so the two reviews don't overlap. It keeps **X0** on reply handling; the recommendation here differs because X0-A1 and X0-A2 lie outside its corpus.
- A Kevin `r15-62b7640` probe folder also appeared during writing, with no review file yet; it was not read.
