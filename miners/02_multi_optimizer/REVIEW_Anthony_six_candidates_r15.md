# Review of the R14-remediated six candidates, multi-attribute optimization: M0 `agent.py` and M1 `agent_v1.py` (Anthony, round 15)

| | M0 primary | M1 alternative |
|---|---|---|
| Identity | `multi_optimizer.constraint_table.v18`, 394,201 bytes, `2b664c31c7fa…` | `multi_optimizer.basket_frontier.v16`, 311,428 bytes, `e1572fa6b202…` |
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
  - every renamed tool and argument set, a required `quantity`, and approval through a renamed `send_message(text)`;
  - all 12 store-change scenarios per engine, including two-item baskets: a price fall recomputes the joint total, a rise over budget stops correctly, a line's stockout after both lines are in the cart swaps that line with fresh approval;
  - hidden needs in product facts, variant attributes or variant options: asked about and honoured at budget ≥ 1, or ≥ 2 with approval.
- **Wrong purchases, M0 only:**
  - **M0-A2:** with a single-criterion objective ("cheapest", "lowest weight") M0 never asks a hidden-need question and buys the objective winner, which fails the need. M1 gets 2/3.
  - **M0-A1:** in a direct-buy world with three or more differing properties, M0 stops asking after two questions, with budget left, and buys the wrong item. M1 gets 3/3.
- **P1, both files:**
  - natural "anything but X" and "either X or Y" answers to a hidden-need question are never accepted (M-A1);
  - requests opening "Want a…", "Need a…", "Looking for a…" or "I'd like a…" with "within 500 PHP" stop at step 0 (M-A6);
  - an ordinary quantity-less cart wording ("Add a product to the cart.") fails compilation (M-A3);
  - a named-item decline never declines on the recorded search shape (§2.3).
- **M1 only:** it asks about the request's own objective coordinates first, so on a TF5-style task a small budget never reaches the hidden property (M1-A1).
- **Recommendation:** **M1**, marginally. This reverses Kevin's marginal round-14 lean to M0, because M0-A1 and M0-A2 are wrong purchases and M1-A1 is a stop.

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

## 3. Multi findings

### 3.1 New findings

| # | Sev. | Where | Finding | Evidence | Suite |
|---|---|---|---|---|---|
| M0-A2 | **P0**, wrong purchase, on interfaces that can prove the objective | M0 `clarify_hints` agent.py:4651–4653: when an objective is set and `ordered_proof_priority` (4688–4703, which needs at least two criteria) is false, discovery considers only `competitive(item)` | **With a single-criterion objective, M0 never asks a hidden-need question.** The competitive set is the single best offer, so no field differs and nothing is asked. M0 buys the objective winner even when it fails the hidden need, at every budget, with 0 questions. | P `p05_hidden_answers` part B (exhaustive search): lowest weight with a hidden material need, M0 **0/3**, 0 messages, at budget unstated/1/2; cheapest with a hidden material need, M0 **0/3**, 0 messages. M1 2/3 in each. Stated-need controls 2/2 in both. | Not covered. The only objective-plus-hidden-need test is the two-criterion ordered case (`test_multi_specialization_policy.py:73–110`), which skips this filter |
| M0-A1 | **P0**, wrong purchase, conditional: a direct-buy tool and three or more differing properties | M0 `clarify_hints` agent.py:4629–4686 (`return self.ask(...)` at 4685); `ask`'s final return at 4289; main loop 4949–4951 | **After "No preference." with the documented label `unknown`, `ask` returns False, so `clarify_hints` returns False and the loop falls through to `best_basket` and buys in the same iteration.** In a world with a direct buy tool and no cart, M0 asks at most two discovery questions, with budget left, then buys. With approval it spends the approval before the hidden question, so it needs two approvals or stops. `unknown` is the label the team's own fixture uses (`test_multi_r12_interfaces.py:104`). | P `p02_hidden_multi`: three differing properties, hidden one ranked third, direct buy, no approval: M0 **0/3** (2 messages, wrong item at budget unstated/3/4), M1 3/3. Five properties: M0 **0/2**, M1 2/2. With approval: at budget 4 M0 stops after approving the wrong item, M1 right; unstated, M0 right with 5 messages, M1 with 4. **Controls:** M0 in the cart world 3/3 and 2/2; M0 with the label `no` 3/3; stated need right. | Partial. `test_multi_six_remediation.py::test_observed_hidden_fields_have_no_undeclared_two_question_cap…` covers four fields with approval and a cart, and passes. The round-4 helper labels "No preference." as `yes`, which hides the defect |
| M-A1 | P1, stop, a whole class of answers | M0 `content_covered` agent.py:3186–3262 (negation pattern 3239/3257; `literal=str(value)` 3250). M1 `witnessed` agent_v1.py:2401–2480 (2459/2476; literal 2470) | **A hidden need disclosed as a `one_of` answer is never treated as covered:** for a list value the literal is `str(list)`, which never appears in the reply. An `ne` answer is covered only when it uses not/no/without/different from. The run asks for restatement and confirmation and stops, even when the shopper restates honestly and confirms. | P `p05` part A at budget unstated/1/2: "Anything but plastic", "Anything except plastic", "Avoid plastic" **0/9** per engine; "Steel or aluminium only", "Either steel or aluminium" **0/6** per engine. At unstated budget, 2–4 messages, then M0 stops on "unresolved request revisions" and M1 on "unresolved shopper update". **Controls:** "Not plastic." and "No plastic, please." 6/6; equality answers 9/9; stated `ne` and `one_of` predicates right. | Only the adversarial mislabel `test_multi_r2_remediation.py:295–308`, which asserts no purchase |
| M-A6 | P1, stop at step 0 for a whole request shape | agent.py:552 and agent_v1.py:513: the same purchase-lead pattern in both engines, `(please )?(buy\|get\|find\|purchase\|order\|take)( me)?\|i (need\|want\|would like)` | **A budget clause is resolved only after a recognised purchase lead.** "Want a…", "Need a…", "Looking for a…", "I'm looking for a…" and "I'd like a…" followed by "within 500 PHP" give 0 environment calls in both engines, after 2 compile attempts. M1 reports "unknown source budget relation". The recorded TF5 request also opens with "Want a…". | P `p02` S9: those five openings 0/5 per engine, 0 steps. **Controls:** "I want a…" and "Buy one…" buy in 11 steps in both. | Not covered |
| M-A3 | P1, stop at step 0 | M0 agent.py:1936–1943; M1 agent_v1.py:1614–1619 | **A quantity-less cart (TF6's shape) validates only if the add description matches `add … variant` and the order description `variant … cart`.** "Add a product to the cart.", "Add an item to your cart." with "Buy an item from your cart.", or a `checkout()` that orders "every item" in the cart, all fail compilation. No honest alternative representation finished. | P `p03_tool_surfaces` T5a, T7a, T7b: **0/3** per engine, 0 environment calls (M1: "quantity-less add/order semantics are not affirmative"). Three alternative representations for T7a: 0/3 per engine. **Controls:** "every variant" wording (T5b) and the same ordinary wording with a required `quantity` (T5c, T7c): 3/3 per engine. | Not covered. `variant_membership` tests (`test_multi_six_remediation.py:369`, `test_multi_alternate_contracts.py:173`) all use "variant" wording |
| M1-A1 | P1, wrong item or extra messages | M1 `optional_preference` agent_v1.py:3254–3275: `explicit` holds only rule fields (3264); the hint ranks fields named in the request first (3270). M0 excludes objective criteria (agent.py:4644) | **M1 asks the shopper about the request's own objective coordinates**, for example "any preference for refresh_rate?" when refresh rate is the stated ranking criterion. The hint ranking puts these first, so a small budget is spent before the hidden property. | P `p02` S8 (TF5-style not-dominated, exhaustive search, hidden panel IPS): M1 budget 1 wrong (asked refresh_rate), budget 2 wrong (refresh_rate, size), unstated right with 3 messages and 14 steps. M0 right at all three, 1 message, 12 steps. P `p05` B: lowest weight at budget 1, M1 asks about "weight" and buys the wrong item. Stated controls right in both. | Not covered |
| M-A2 | P1 | M0 `clarify_hints` 4645–4662 (fields only from `o.values`); M1 `optional_preference` 3264 (`offer['fields']`) | A hidden property that appears only in the title is never asked about, at any budget (§2.2). In the recorded TF5 data, refresh rate, curvature and panel type appear only in titles. | P `p01_hidden_location`: title only, **0/7** cells with 0 discovery questions in both engines, including unstated budget at 30 steps. **Control:** a stated `@title` need 4/4 in both. | Not covered |
| M-A4 | P1, stop | M0 declines only when `best_basket` is infeasible (agent.py:5053–5075), which needs `complete_scope` (2458) or `decline_scope` (2466); M1 3509–3514 with `complete()` 2097 and `bounded_stop` 2104 | Named-item decline on the recorded search shape (§2.3). | P `p03` D1/D2: recorded search, stop after 3–5 steps in both. **Controls:** exhaustive search declines through the decline tool with a reason in 4 steps, with TF6 and with renamed tools; in stock, 4/4 buy in both. | Not covered |
| M-A5 | P2 | discovery code above | Once a disclosed need leaves one feasible candidate, both engines still ask about another property that no longer separates feasible candidates. | P `p02` S6, no approval, unstated budget: right, but 2 messages and 11 steps where 1 and 10 suffice; the same at budget 2, both engines. | Not covered |

### 3.2 Notes

- **Unavoidable outcomes are not counted.** Budget 0 is a guess. With approval and one question, both engines keep the approval, which is the correct priority. After a refusal stating a need ("No, it has to be steel."), budget 1 cannot hold a fresh approval; budget ≥ 2 is right in both.
- **The exhaustive-search caveat.** M0-A2, M1-A1 and the S8 rows use a declared exhaustive search, a stronger synthetic interface. On the recorded search shape these objective tasks stop instead, which Kevin ruled intended policy in round 12.
- **Answer phrasing outside the findings.** A unit-carrying "At least 15000 mAh." costs two extra meaning questions (1/3 right), which is Kevin's dimension-gate area; "At least 15000." is 3/3.
- **Identical code in both engines.** The purchase-lead pattern behind M-A6 is the same string in both files.
- **No disagreement with Kevin's round-14 rulings.** The TF5 recorded-shape stops match his round-11 and round-12 rulings.

## 4. Status

| Area | M0 | M1 |
|---|---|---|
| Hidden need in facts / variant attributes / options, budget ≥ 1 | asks, right | asks, right |
| Hidden need in the title only | never asks | never asks |
| Single-criterion objective with a hidden need | **0/6, wrong item** | 4/6 |
| Direct buy, three or more differing properties | **0/5, wrong item** | 5/5 |
| TF5-style objective with a hidden need, budget 1–2 | right | **wrong** (asks objective fields) |
| "Anything but X" / "either X or Y" answers | stop | stop |
| "Want a / Need a / Looking for a … within N" | stop at step 0 | stop at step 0 |
| Ordinary quantity-less cart wording | stop at step 0 | stop at step 0 |
| Renamed tools and arguments, required `quantity` | buys | buys |
| Store changes, single items and two-item baskets | 12/12 correct | 12/12 correct |
| Named-item decline, recorded search | stop | stop |

## 5. Recommendation

1. **Both files, before racing:** ask about every observed field (§2.2); accept `one_of` and natural `ne` answers (M-A1); resolve budget clauses after any request opening (M-A6).
2. **M0:**
   - consider runners-up, not only the objective winner, when choosing a hidden-need question (M0-A2);
   - treat an answered "No preference." as answered, whatever its label, and continue discovery (M0-A1).
3. **M1:** exclude the request's own objective and rule coordinates from discovery questions, as M0 does (M1-A1).
4. **Both:** accept ordinary cart wording without "variant" (M-A3); allow the named-item decline (§2.3); stop asking once the feasible set has one member (M-A5).

**M1, marginally.** Neither file should race before M-A1 and M-A6 are fixed. M0's two wrong-purchase classes outweigh M1's objective-question stop.

## Appendix

- **Probes:** [`notes/review-evidence/anthony-probes/r15-62b7640/multi/`](../../notes/review-evidence/anthony-probes/r15-62b7640/multi/). How to run them is in the [probe README](../../notes/review-evidence/anthony-probes/README.md). `ah.py` imports Wesley's round-7 `h7` runner read-only.
- **Reproduced from the repository copy:** `multi/p05_hidden_answers.py`.
- **Concurrent review.** [REVIEW_Wesley_six_candidates_r13.md](REVIEW_Wesley_six_candidates_r13.md) reviewed the same delivery independently and arrived (16:48) while this file was being written. It covers reply labels, value-naming replies, money and appraisal openers. It does not examine hidden needs, tool surfaces or store changes, so the two reviews don't overlap. It keeps **M0**, finding the two engines identical on its corpus; the difference here comes from hidden-need discovery (M0-A1, M0-A2), which its corpus does not exercise.
- A Kevin `r15-62b7640` probe folder also appeared during writing, with no review file yet; it was not read.
