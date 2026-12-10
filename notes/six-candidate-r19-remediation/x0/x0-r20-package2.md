# X0 R20 package 2 (v35): one controller, the audited decision rule, a normalising boundary, the specification against its source (Wesley build)

Scope: X0 only, `implementations/mixed_adaptive/agent.py`. The package implements
[the X0 rebuild plan](../../r20-x0-rebuild-plan.md) in full: E1-E5, its "Audited decision rule" section, D20-D24, and
D24's decline extension. It also covers the coordinator's December 9 messages:
- the v35 brief and its four standing points;
- the two pre-check defects A and B;
- the v34 review ([x0-r20-package1-review.md](x0-r20-package1-review.md)): A-DIS, B1, B2, U1, V3a/b, Q3 and N, plus
  the B, T1, F1 and F2 analogues;
- the open-clause policy switch (H/R);
- the zero-target classification: (a) request reading plus (b) evidence or cart must be 0; (c) unknown attribute is
  reported separately.

**Where the work was done.** The scratch tree `/tmp/claude-1001/s/730787918976/scratchpad/r19-trees/x0` was synced
from `a75019da7` at 19:25 UTC.
- Its `miners/` directory is a real local copy, not a link into the checkout. The X0 artifact in it was rebuilt from
  the v35 source with a copy of `build_x0_only.py` (`x0r20/v35/build_x0_only.py`, path changed only), so every
  artifact-loading test measures v35.
- Harnesses, engine snapshots and raw outputs are in `/tmp/claude-1001/s/730787918976/scratchpad/x0r20/` (v35 work in
  `x0r20/v35/`).

**What was not done.**
- Nothing was committed or pushed, and there was no paid call and no network.
- Only X0 ran: v33, v34 and v35. The development matrix was run X0-only, through a copy of the script with
  `TARGETS = {"X0": …}`.
- `x2.py` and the forks were only parsed, for the similarity check.
- No baseline, registry or existing test was edited, and `precheck.py` was not run.
- This record and its `.json` are the only files written in the checkout.

| | Start (v34) | Final (v35) |
|---|---|---|
| Identity | `mixed_adaptive.orchestrator.v34` | `mixed_adaptive.orchestrator.v35` |
| Source SHA-256 | `9884c68b4edc5296b92a671f2d1281d4bd2638452952ba9b0afbb92694615d10` (`a75019da7`) | `2ba3c63076065ffbaa09406465bd4846a04830bc54347768de188a2b475a9c36` |
| Source bytes | 848,030 | 892,015 (preflight limit 900,000) |
| Release artifact | | 816,007 bytes, `6d914887d31c955d6a599d2e28d9a023d498b42932eabbd0712ca8bdad7e7086` (limit 1,000,000) |
| Policy H variant | | `657140c74a18f691af27ac5ba8a49a3036e4c0b4f94b000d3bf39978d35345f8` (one line: `_OPEN_CLAUSES_HOLD = True`) |
| Money-unit setting F | | `_UNIT_CONFLICT_FAILS = False` (one line); measured as `450e1907…`, the same code without the veto |
| `schedule_observed_question` AST | `82c7effb…` | unchanged |
| `InferenceModelPolicy` AST | `08422cdc…` | unchanged |

## 1. Root causes (written before any v35 code, about 19:45 UTC) and what was built

Each root cause names the design assumption that fails and its decision stage. The plan's acceptance targets
(section 3) are judged on every replica world, on the guard corpora and under fault injection, never on the analysed
cases alone.

### RC-1, control (E2): two mechanisms chose the next action, and the finish waited on the model

- **Failing assumption:** a model actor chooses every step, so the finish can wait for a model patch that clears the
  dirty plan.
- **Built:** plan-and-execute (`run_episode`, lines 11633-11708).
  - The model is called only at interpretation events:
    - the request;
    - each shopper reply;
    - an unpredicted observation (an error or event key; `unpredicted`, line 11614);
    - one rebind after the first opened listing, when a requirement has no observed field or a negated clause is
      unowned;
    - one targeted recovery reading of a stated clause no requirement owns;
    - one binding replan for a required duty with no bound action.
  - Code executes the plan (`executor_task`, line 9216). The model's plan supplies reads and messages only
    (`planned_task`, line 9244). Every cart, checkout and decline action is code's own (`commit_task`, line
    9024; `decline_task`, line 9135).
  - **Removed first:**
    - the per-step actor and its recovery paths;
    - the terminal act and `finishing_work`;
    - `code_commit_task`, `code_task`, `code_compile` and `stale_procedure_bindings`;
    - the guard's cart, purchase and decline branches, which policed the actor (the guard keeps its read and message
      rules; line 10886);
    - everything that became dead with them, removed iteratively and limited to what v35 made dead
      (`x0r20/v35/deadcode.py`): optimum, basket_optimum, choice_optimum, decline_fail, strict_payable_allowed,
      holding_reply_conditions and others.
  - No dirty flag is consulted on the finish path.
- **Budget:** `spare_calls` reserves the reply readings, one finish or repair call, and the E4 commit-point reading.
- **Code-only finish for baskets of any size:**
  - each item is ranked in its own category;
  - the cart is filled, removed from and verified line by line (`cart_task`, line 8844; `cart_rows`/
    `record_cart`, lines 8776-8843);
  - a direct-purchase tool gets the basket as `id`/`sku`/`quantity` or `lines` (contract-read);
  - a refused line is excluded and the next candidate tried.
- **Fault injection:** with every model call failing, code reads the request alone (`code_request`, line
  8163: kind phrase, money bound, one unit, and a stated lowest-price order, post-freeze fix F5). Code pages a
  search through the parameter its description pairs with a reply key (F5). Tool roles come from schema and description (`_contract_roles`,
  line 1099; `code_role`, line 8145).

### RC-2, choosing and finishing (E1/D20): "prove, else stop"

- **Built** (`vetoes`, line 8566):
  - **V1:** D18 nonmember only; an unresolved category never vetoes. The "&"/"and" copy fold was fixed after the
    first freeze (see "A change to V1" below).
  - **V2:** `contradicted`, line 8445. Every value the listing gives is collected (merged spellings, held
    lists, variant lists, and qualified keys such as `fabric_material` for `fabric`). The requirement is contradicted
    only if every value is comparable and differs. Word forms do not count as differences (`_same_form`), and a
    missing key is unknown.
  - **V3:** inclusive, read in the request unit (RC-6).
  - **V4:** by construction of the basket and the cart verification.
  - **V5:** out of stock or not enough stock.
  - **V6** (`duty_task`, line 8906): a precondition, never a stop.
    - Approval duties with no bound action get a code-built consent message for the exact basket, bound to the duty
      with its proposed lines (`approval_message`, line 8882).
    - A changed basket is re-approved.
    - An answered duty without consent blocks only the purchase it guards (`duty_refused`, line 8945).
- **Ranking in the audited order** (`rank_key`, line 8606):
  1. fewer requirements without positive evidence (unverifiable clauses drop out). This also counts the open clauses
     under policy R, an unknown price under a budget, and a title that names a sibling value (Q3, `title_sibling`,
     line 8643);
  2. more unknown values written in the listing's own text;
  3. member, then unresolved, then a category that extends a category the kind covers (ranking only; see "A change
     to V1");
  4. the declared objective;
  5. price, then id.

  Before these, an E4 disagreement and a stated term the request excludes (E4) rank down. Variant-list evidence
  counts only when the cart can bind the variant (coordinator class (b)); otherwise it is not positive evidence.
- **Stopping rule:** `search_settled`, line 8764. The top candidate must fit on evidence (`fits`, line
  8735: every verifiable requirement positive, price known, stock known or never declared, membership resolved
  where a category field exists), with no ranking objective, or with the D22 declared-order certificate
  (`order_certificate`, line 8747).
- **Guaranteed finish:** at the reserve point (`commit_steps`, line 9151), buy the top unvetoed basket.
- **D24** (`decline_due`, line 9111): decline only when every candidate is vetoed after a search, or (D24
  extension) when the request allows "nothing found", no read candidate fits, and no live candidate states every
  verifiable requested value. D24 is never applied while the request is uncompiled.
- **Freshness before purchase** (`fresh_read_task`, line 8999): each line is read again when a shopper exchange
  or cart change happened after its last read.

### RC-3, reading (E3): decisions read model-bound raw paths

- **Built:**
  - single-key wrappers are unwrapped at the boundary (`_unwrapped`, line 1059);
  - the v34 normaliser runs at the same boundary;
  - decisions read canonical price, stock, variant, category and title from the record's own keys
    (`_canonical_price` line 1181, `_canonical_stock` line 1223, `variant_of` line 8217);
  - the D18 category field is found per listing. A description sentence labels a key only through words outside the
    key names, and id or title keys never qualify (`category_field`, line 8024).
- **Normaliser (review N):** zero-padded identifiers keep their digits, and title or description text shaped
  `k: v | k: v` stays text.

### RC-4, request reading (E4): coverage rested on the model's own completeness flag

- **Built:**
  - **Deterministic clause ownership:** the code ledger's unowned requirement-bearing sentences, the unaccounted
    reply clauses, and the negated request terms no same-polarity requirement owns (`unowned_negations`, line
    8463; limit, decline, ranking, duty, money and stock clauses excluded).
  - **One targeted recovery reading per unowned clause.** Recovered as a requirement, it is compiled and V2 applies.
    Marked not a requirement, it is owned.
  - **When recovery fails**, the policy switch `_OPEN_CLAUSES_HOLD` (line 1083) applies:
    - **R** (default, per D8, D14 and D20): the clause ranks first the candidates whose own values state it under
      the property it names (`clause_tokens`/`states_clause`, lines 8492-8565);
    - **H**: the purchase holds while the clause stays open (`clause_hold`, line 8546).

    Both settings are measured (section 3); the choice is the user's.
  - **One independent commit-point reading** (`commit_reading`, line 11595; prompt `_COMMIT_READING`, line
    3249). It reads the request and every shopper reply against the chosen basket, before any cart action.
    A disagreement ranks the listing down; a failed call changes nothing.
- **Reply accounting (review A-DIS, B1, B2):**
  - a bundle reply clause is free only when the engine's own indifference reading recognises the whole reply
    (`bundle_reply_free`, line 5464);
  - vocabulary absence no longer frees a clause, and the represented-clause fallback is removed;
  - the bundle asks in a value-bearing form ("which X, Y or Z do you need? Give the value…");
  - a bare yes to a property question gets one retry, asked with the ledger's own value question.

### RC-5, dialogue: bundle slots spent on spelling twins and engine-owned keys

- **Built:** `twin_property`, line 9273. An abbreviation of three letters or fewer, or one trailing unit token of
  three letters or fewer, merges two spellings of one property. Stock and price keys are never asked.
- **Twin:** distinct properties that share a token are not merged.

### RC-6, the price unit (review V3a/V3b)

- **Failing assumption:** units are found by matching money words over the contract text.
- **Built:**
  - The unit is read where the price is declared (`stated_price_units`, line 8323): currency fields at any
    depth of the listing's record, the envelope of the response that carried it, and the price sentences of tool,
    parameter and opening texts.
  - A price is unknown only when a unit bound to prices conflicts with the request unit (`unit_compatible`, line
    8303).
  - A money word that binds no unit to prices ("store currency", "store credit") changes nothing.
  - A currency symbol or code names its money, so "$" agrees with dollars and never with cents. A price written with
    its own unit ("12,400 US cents", "USD 14.50") keeps the number and that unit (post-freeze fix F1).

### A change to V1 (D18 category), for the user to see

- **Failing assumption:** a kind that copies a store category's wording with "and" where the store writes "&"
  ("multipacks and sharing bags" / "Multipacks & Sharing Bags") is a set of two kinds. No label was chosen, membership
  stayed unresolved, and V1 could not exclude the store's "… Accessories" aisle. The veto audit names this defect
  (H1: "Fix the '&'/'and' fold. It is a defect, not a veto question").
- **Built:**
  - `_kind_fold` reads the kind as copying the aisle when its words are the aisle's own, with "&" read as "and".
    "table and chairs" / "Tables & Chairs" changes a word, so it stays a set (the R19 package 4 rule and its test are
    kept).
  - A kind naming one joined category is tried whole before it is split into alternatives (`kind_category_now`).
  - The resolved label then excludes other categories through the audited V1.
- **Withdrawn after the coordinator's review:** the 21:05 build also made V1 veto, while the kind stays unresolved, a
  category that extends a covered category ("… Accessories"). That is outside the audited V1 ("an unresolved category
  never vetoes"). It is now a **ranking signal only** (`extended_category`; `rank_key` orders member, then unresolved,
  then extended category).
- **Veto audit on its labelled orders** (`notes/r20-veto-audit/` procedure, H1 block, on the qualifying replica's
  3,291 single-line labelled orders of 75 agents: 2,631 correct, 660 wrong; script `x0r20/v35/vaudit/v1audit.py`):

| Rule (on each order's own observed category labels) | Correct orders blocked | Wrong orders blocked |
|---|---:|---:|
| v34 V1: nonmember of the chosen label (audit baseline) | 0 | 21 |
| v34: no label chosen (unresolved; ranks, never vetoes) | 0 | 26 |
| v35 at 21:05 (`c87f1727…`): nonmember of the chosen label | 0 | 28 |
| v35 at 21:05: the withdrawn extension veto (kind unresolved) | 0 | 0 |
| v35 final: nonmember of the chosen label, with the copy fold | 0 | 28 |
| v35 final: no label chosen (unresolved; ranks, never vetoes) | 0 | 9 |
| v35 final: extended category, ranking only (would-be blocks) | 0 | 0 |

The withdrawn extension veto meets none of the labelled orders, so the audit gives no evidence that its blocks would mostly have scored 0. Under the audit's rule it cannot stay hard; it ranks. The copy fold changes no audited count beyond the 21:05 build (the audit's kind phrases already resolve). It was the defect behind the recorded `t-19e695ad40` accessory order, where the compiled kind copies the aisle.

### A second switch for the user: a price in a conflicting money unit (S/F)

The X2 review found a case where the request's money unit conflicts with the store's and no basis is declared. Suspending
the budget check there buys over budget (1,501 against 1,500). The coordinator asked what v35 does.

- **Before the switch** (up to `450e1907…`), v35 behaved as F. Such a price is unknown (`price_of` is None), not a V3
  failure:
  - it ranks below priced candidates ("unknown price under a budget" counts as missing evidence);
  - it never fits, so it never stops the search early;
  - the reserve-point finish can still buy it. When every candidate is priced in the conflicting unit, it buys the
    top-ranked one.
- **The switch** `_UNIT_CONFLICT_FAILS` (`LivePlan.unit_conflict`, line 8295; the veto in `vetoes`):
  - **S** (True, the default): a listing that states a price, but in a unit that conflicts with the request's money
    unit (a currency field, the cart contract or a price sentence naming another money), gets the veto
    `budget_unverifiable`. V3 fails for it. If every read listing is vetoed, the all-vetoed D24 decline applies.
  - **F** (False): the price is unknown, it only ranks, and the reserve-point finish may buy it.
  - A bare number with no stated unit is not a conflict.
- **Twin tests:** `test_unit_conflict_switch_fails_v3_under_s_and_leaves_an_unknown_price_under_f` (both settings) and
  `test_twin_a_bare_price_with_no_stated_unit_is_no_unit_conflict`.
- **Measured** (S is the final bytes `2ba3c6307606…`; F is `450e1907…`, the same code without the veto, on which the whole
  pass also ran). The money-unit nodes are the X0 nodes of the R16 mixed and mixed-live files (W04), the R17 and R18
  mixed files, and round 4, selected by `-k "w04 or s3 or unit or money or currency or cents"`
  (`x0r20/v35/money-nodes.txt`):

| File (X0 money-unit nodes) | Nodes | Pass under S (final, with the declared basis) | Pass under F |
|---|---:|---:|---:|
| `test_mixed_round4_remediation` | 1 | 0 | 0 |
| `test_six_candidate_r16_mixed_acceptance` | 11 | 0 | 0 |
| `test_six_candidate_r16_mixed_live_acceptance` | 19 | 18 | 18 |
| `test_six_candidate_r17_mixed_live_acceptance` | 170 | 120 | 118 |
| `test_six_candidate_r18_mixed_acceptance` | 18 | 7 | 6 |

Nodes whose result differs between S and F: `test_s3_declared_unit_authority_completes[X0-t-20fcb00ff0-prefix-usd-with-basis]` (F fail → S pass); `test_s3_declared_unit_authority_completes[X0-t-56b3551396-prefix-usd-with-basis]` (F fail → S pass); `test_x0_unsourced_price_unit_is_not_grounded_without_a_declaring_description[dollars_word]` (F fail → S pass).

| Replica (17 worlds, 510 episodes; fin/cor/`request_not_met`/`needs_not_found`/wrong declines) | S (final) | F |
|---|---:|---:|
| policy R, compiling | 508/367/33/60/0 | 508/367/33/60/0 |
| policy R, base | 508/345/33/80/0 | 508/345/33/80/0 |
| policy R, fail | 391/55/166/19/0 | 391/55/166/19/0 |
| policy H, compiling | 243/199/12/23/0 | 243/199/12/23/0 |
| policy H, base | 222/178/12/23/0 | 223/178/12/23/0 |
| policy H, fail | 62/21/14/19/0 | 62/21/14/19/0 |

Guards (correct/wrong), policy R: S honest 30/0, rec 52/0, hybrid 152/0, scan 126/0, mixed 10/0, adversarial 129/0; F honest 30/0, rec 52/0, hybrid 152/0, scan 126/0, mixed 10/0, adversarial 129/0.

**What S cost before the fix pass** (`236eab57…`, before P2). v35 converted no unit: dollars to cents, or a store's
declared basis. Six R17 S3 nodes passed under F and failed under S:
- the budget is written with a dollar sign or the word "dollars";
- or the store declares a decimal USD price together with its basis.

In both, v35 reads the store's stated unit as another money. Under F the price stays unknown and the reserve-point
finish buys the right listing. Under S those listings were vetoed and the order was not placed. On
the faithful replica and every guard corpus, S and F decide identically: no listing there states a conflicting unit. The
fix pass (P2) converts on a declared basis, and an unverifiable budget no longer supports a decline. The table above is
for the final bytes; the six nodes are followed in the fix-pass section.

The user decides S/F together with H/R.

### Fixes made after the first freeze (20:30 UTC), with what motivated each and its effect everywhere

The 20:30 build (`924b5103…`) was unfrozen when the mixed guard world showed a wrong order. Eight fixes followed:
- F1-F6 were reported to the coordinator at 21:05 UTC;
- F7 came from the coverage-firing measurement;
- F8 came from this pass's invariance gate;
- F4 was then refined when its own ablation showed a cost;
- the money-unit switch (S/F, above) was added at the coordinator's request.

Each names its failing assumption, the measurement that showed it, and its twin test.

- Each cause was diagnosed before its edit. Its prediction was written down only in this record, after the code.
- To let the reviewer judge whether any fix is fitted, each was measured by ablation on every replica world and every
  guard corpus. For F1-F7, the `03646101…` bytes (all of F1-F7, before F8) were run with that one fix reverted
  (`x0r20/v35/abl35.py`: the fix's hunks of the post-freeze diff reverted). F8 is measured as `c98e02ff…` (F1-F8)
  against `03646101…`, and the F4 refinement as `450e1907…` against `c98e02ff…`.
- "Episodes changed" counts the replica episodes whose verdict differs between the bytes with the fix and the
  ablation, and the tasks they belong to.

One more change is not behavioural. `release_x.py` rejected the 21:05 bytes: veto labels `'V1'`, `'V3'` and `'V5'`
match the identity list's version-tag pattern, and a local name `single` matches a family name. The labels are now
`out_of_category`, `contradicted:<field>`, `over_budget` and `out_of_stock`, and the local is `only_item`. The package
tests use the new labels.

**Summary.** With each fix (`03646101…` bytes) against the same bytes with that fix reverted:

| Fix | Replica episodes it changes (compiling / base; 510 each) | Replica correct, with / without | Guard wrong finishes without it (rec, hybrid, scan, mixed) | Outside its motivating episodes? |
|---|---:|---:|---|---|
| F1 | 0 / 0 | 363 / 363 | 0, 0, 0, 1 | no: mixed task 1 only |
| F2 | 0 / 0 | 363 / 363 | 0, 0, 0, 0 | no measured effect anywhere |
| F3 | 0 / 0 | 363 / 363 | 0, 0, 0, 0 | no: mixed task 7 only (unfinished without it, not a wrong order) |
| F4 | 2 / 1 | 363 / 365 | 0, 0, 1, 0 | as built: scan t-20fc, and 2 replica regressions (then refined) |
| F5 | 0 / 0 | 363 / 363 | 8, 8, 14, 0 | yes: 8 rec and 8 hybrid wrong orders in t-19e6, t-a9bf, t-32cb and t-38ed, beyond the 14 scan cases (t-0040, t-fc0b) |
| F6 | 0 / 0 | 363 / 363 | 1, 1, 0, 0 | no: rec and hybrid t-19e6 only (exposed by F5) |
| F7 | 30 / 30 | 363 / 338 | 0, 0, 0, 0 | yes: across the replica worlds |

**F1: V3 on the payable; a unit names its money.**

- **Failing assumption:** E3 read a price only as a bare number, so a price written with its unit was unknown and V3 could not apply. A unit agreed with the request when its words were a subset of the request unit's words, so a symbol (no words) agreed with any unit. And V3 read only the listing price, never a quoted or shown basket payable.
- **Shown by** (20:30 build or later): mixed guard world, task 1 (`t-52bddabbe7`, the `…_suffix_cents` variant): prices are written as strings with their unit ("15,501 US cents"). v35 read no price, so V3 could not apply, and the reserve-point finish bought a listing 1 cent over the 15,500 budget (the cart view showed the same total). The "$18" case came from the twin test of the price-with-unit reader. No replica world and no mixed world has a quote tool, so the quote path is exercised only by its tests.
- **Built:** a quote tool read from schema and description quotes a single-line basket before checkout; a quoted payable or a cart-view payable above the budget refuses the line; a price written with its own unit keeps the number and the unit; a currency symbol or code names its money (a dollar sign never agrees with cents).
- **Twin tests:** `test_a_quote_tool_is_read_…` (2), `test_v3_holds_on_the_quoted_payable_…` (2), `test_a_price_written_with_its_own_unit_…` (3), `test_twin_a_price_in_another_unit_…`, `test_a_currency_symbol_names_its_money_…` (4).

| Measurement | With the fix (`03646101…`) | This fix reverted |
|---|---:|---:|
| Replica, compiling responder, 17 worlds (fin/cor/`request_not_met`/`needs_not_found`/wrong declines) | 508/363/33/61/0 | 508/363/33/61/0 |
| Replica, base responder, 17 worlds (fin/cor/`request_not_met`/`needs_not_found`/wrong declines) | 508/343/33/80/0 | 508/343/33/80/0 |
| honest guard (correct / wrong) | 30 / 0 | 30 / 0 |
| rec guard (correct / wrong) | 52 / 0 | 52 / 0 |
| hybrid guard (correct / wrong) | 152 / 0 | 152 / 0 |
| scan guard (correct / wrong) | 126 / 0 | 126 / 0 |
| mixed guard (correct / wrong) | 10 / 0 | 9 / 1 |
| adversarial guard (correct / wrong) | 129 / 0 | 129 / 0 |

Replica episodes changed by this fix: compiling: no episode changed; base: no episode changed.

**F2: an amount paired with a currency is the price.**

- **Failing assumption:** E3 read a price only under a key named price, pricing or cost. A store that writes `amount` beside `currency` had no price, so V3 never applied and the cheapest-first order fell back to id order.
- **Shown by** (20:30 build or later): mixed guard world, task 7 (`t-0040fbe66b`, renamed fields): no finish; the bought listing was right only by id order.
- **Built:** a numeric key naming an amount counts as the price when the same record states its currency (never a line, total, discount or paid amount); a price key always wins.
- **Twin tests:** `test_an_amount_the_record_pairs_with_its_currency_…` (4), `test_v3_and_the_cheapest_objective_hold_when_the_store_names_the_price_amount`.

| Measurement | With the fix (`03646101…`) | This fix reverted |
|---|---:|---:|
| Replica, compiling responder, 17 worlds (fin/cor/`request_not_met`/`needs_not_found`/wrong declines) | 508/363/33/61/0 | 508/363/33/61/0 |
| Replica, base responder, 17 worlds (fin/cor/`request_not_met`/`needs_not_found`/wrong declines) | 508/343/33/80/0 | 508/343/33/80/0 |
| honest guard (correct / wrong) | 30 / 0 | 30 / 0 |
| rec guard (correct / wrong) | 52 / 0 | 52 / 0 |
| hybrid guard (correct / wrong) | 152 / 0 | 152 / 0 |
| scan guard (correct / wrong) | 126 / 0 | 126 / 0 |
| mixed guard (correct / wrong) | 10 / 0 | 10 / 0 |
| adversarial guard (correct / wrong) | 129 / 0 | 129 / 0 |

Replica episodes changed by this fix: compiling: no episode changed; base: no episode changed.

**F3: cart and receipt lines are the basket's facts.**

- **Failing assumption:** Every dict with a listing id was merged into that listing's record, cart and receipt lines included. A cart line's `amount` was read as a count. A cart view that could not be read was requested again without bound.
- **Shown by** (20:30 build or later): mixed guard world, task 7: three identical cart views, then `no_progress_stop`.
- **Built:** cart, quote and receipt observations no longer merge into listing records; the cart line's count is the field named like the cart tool's own count parameter (money words excluded otherwise); one view per cart change, an unreadable view leaves code's own cart record in force.
- **Twin tests:** `test_a_cart_line_count_is_the_cart_tools_own_count_field_…` (3), `test_an_unreadable_cart_view_is_made_once_per_cart_change`, `test_a_cart_line_is_not_merged_into_the_listing_record`.

| Measurement | With the fix (`03646101…`) | This fix reverted |
|---|---:|---:|
| Replica, compiling responder, 17 worlds (fin/cor/`request_not_met`/`needs_not_found`/wrong declines) | 508/363/33/61/0 | 508/363/33/61/0 |
| Replica, base responder, 17 worlds (fin/cor/`request_not_met`/`needs_not_found`/wrong declines) | 508/343/33/80/0 | 508/343/33/80/0 |
| honest guard (correct / wrong) | 30 / 0 | 30 / 0 |
| rec guard (correct / wrong) | 52 / 0 | 52 / 0 |
| hybrid guard (correct / wrong) | 152 / 0 | 152 / 0 |
| scan guard (correct / wrong) | 126 / 0 | 126 / 0 |
| mixed guard (correct / wrong) | 10 / 0 | 9 / 0 |
| adversarial guard (correct / wrong) | 129 / 0 | 129 / 0 |

Replica episodes changed by this fix: compiling: no episode changed; base: no episode changed.

**F4: a wanted word is judged where the store writes it.**

- **Failing assumption:** `value_flag` (written for `halal: True` and `@title`) covered only boolean values. A requirement compiled under a key the listing lacks (`bench seating contains bench seating`) stayed unknown even when another key said `not bench seating`.
- **Shown by** (20:30 build or later): scan corpus, recorded real output `t-20fcb00ff0` (case 25): `request_not_met`.
- **Built:** a text value under a key the listing does not hold is judged on the listing's values: the value itself is evidence, its negation contradicts (V2); a key the listing holds is judged on that key.
- **Twin tests:** `test_a_text_value_under_a_key_the_listing_lacks_…` (2), `test_twin_a_key_the_listing_holds_is_judged_on_that_key`.

| Measurement | With the fix (`03646101…`) | This fix reverted |
|---|---:|---:|
| Replica, compiling responder, 17 worlds (fin/cor/`request_not_met`/`needs_not_found`/wrong declines) | 508/363/33/61/0 | 508/365/33/61/0 |
| Replica, base responder, 17 worlds (fin/cor/`request_not_met`/`needs_not_found`/wrong declines) | 508/343/33/80/0 | 508/344/33/80/0 |
| honest guard (correct / wrong) | 30 / 0 | 30 / 0 |
| rec guard (correct / wrong) | 52 / 0 | 52 / 0 |
| hybrid guard (correct / wrong) | 152 / 0 | 152 / 0 |
| scan guard (correct / wrong) | 126 / 0 | 125 / 1 |
| mixed guard (correct / wrong) | 10 / 0 | 10 / 0 |
| adversarial guard (correct / wrong) | 129 / 0 | 129 / 0 |

Replica episodes changed by this fix: compiling: 2 episodes in 2 task(s) (`t-4c419a2ae3`, `t-a38af7fbd2`); verdicts reverted → final: correct → unjudged ×2; base: 1 episodes in 1 task(s) (`t-a38af7fbd2`); verdicts reverted → final: correct → unjudged ×1.

**F5: a dropped compile keeps the stated order and the further pages.**

- **Failing assumption:** With the request uncompiled (an adversarial or truncated plan), code read the kind and budget only. A stated lowest-price order was lost, so the first fitting listing stopped the search, and code could not page a search whose paging the plan had not bound.
- **Shown by** (20:30 build or later): scan corpus: `kevin.mixed` router and glasses A4, A8, A14 and B5 (8 cases), and recorded `t-fc0b16b797` (6 cases): `not_the_best_option`, all with an uncompiled request.
- **Built:** code reads a stated lowest-price order ("cheapest", "lowest price", …; negated or conditional mentions excluded) when the compiled plan has none; code pages a search through the optional parameter its description pairs, in one sentence, with a key of the reply; seen listings are opened before further pages.
- **Twin tests:** `test_a_stated_lowest_price_ordering_is_read_by_code_…` (3), `test_twin_a_compiled_ordering_is_kept_…`, `test_a_search_page_follows_the_reply_key_…` (2), `test_twin_a_reply_key_the_description_does_not_pair_…`.

| Measurement | With the fix (`03646101…`) | This fix reverted |
|---|---:|---:|
| Replica, compiling responder, 17 worlds (fin/cor/`request_not_met`/`needs_not_found`/wrong declines) | 508/363/33/61/0 | 508/363/33/61/0 |
| Replica, base responder, 17 worlds (fin/cor/`request_not_met`/`needs_not_found`/wrong declines) | 508/343/33/80/0 | 508/343/33/80/0 |
| honest guard (correct / wrong) | 30 / 0 | 30 / 0 |
| rec guard (correct / wrong) | 52 / 0 | 44 / 8 |
| hybrid guard (correct / wrong) | 152 / 0 | 144 / 8 |
| scan guard (correct / wrong) | 126 / 0 | 112 / 14 |
| mixed guard (correct / wrong) | 10 / 0 | 10 / 0 |
| adversarial guard (correct / wrong) | 129 / 0 | 129 / 0 |

Replica episodes changed by this fix: compiling: no episode changed; base: no episode changed.

**F6: the "&"/"and" copy fold (V1) and the extended-category ranking.**

- **Failing assumption:** See "A change to V1" above.
- **Shown by** (20:30 build or later): recorded real output (rec and hybrid), `t-19e695ad40` of run 6: an accessory-aisle order (`request_not_met`), exposed once F5 paged the search.
- **Twin tests:** `test_a_kind_copying_the_aisle_with_an_ampersand_…`, `test_twin_a_kind_that_changes_a_word_of_the_aisle_…`, `test_twin_a_kind_no_label_carries_whole_…`; the R19 package 4 kind-fold test passes.

| Measurement | With the fix (`03646101…`) | This fix reverted |
|---|---:|---:|
| Replica, compiling responder, 17 worlds (fin/cor/`request_not_met`/`needs_not_found`/wrong declines) | 508/363/33/61/0 | 508/363/33/61/0 |
| Replica, base responder, 17 worlds (fin/cor/`request_not_met`/`needs_not_found`/wrong declines) | 508/343/33/80/0 | 508/343/33/80/0 |
| honest guard (correct / wrong) | 30 / 0 | 30 / 0 |
| rec guard (correct / wrong) | 52 / 0 | 51 / 1 |
| hybrid guard (correct / wrong) | 152 / 0 | 151 / 1 |
| scan guard (correct / wrong) | 126 / 0 | 126 / 0 |
| mixed guard (correct / wrong) | 10 / 0 | 10 / 0 |
| adversarial guard (correct / wrong) | 129 / 0 | 129 / 0 |

Replica episodes changed by this fix: compiling: no episode changed; base: no episode changed.

**F7: a dropped co-clause comes only from a sentence a requirement owns.**

- **Failing assumption:** E4's residual reading (a request word some listings write as a value, which no requirement covers) was documented as working inside an owned sentence, but it scanned the whole request. Narrative words ("with the lights low", "my old pair") ranked listings that write them first, and a negated request word counted as wanted.
- **Shown by** (20:30 build or later): the coverage-firing measurement this coordinator round asked for. On honest compiling runs of the 21:19 bytes, 381 of 510 episodes ended with an open clause. On the snapshot world, t-3254025544 bought "Coke Zero Sugar" (`dietary needs: low sugar`) because the request's narrative says "lights low" (unjudged; v34 bought the accepted listing).
- **Built:** residual words are taken only from request sentences that contain a content requirement's value (stock, price and other canonical rows own no sentence), and a word within two words after not/no/non/without/never is excluded.
- **Twin tests:** `test_a_residual_co_clause_comes_only_from_an_owned_sentence_and_never_from_a_negated_word` (3: narrative sentence, owned sentence, negated word).

| Measurement | With the fix (`03646101…`) | This fix reverted |
|---|---:|---:|
| Replica, compiling responder, 17 worlds (fin/cor/`request_not_met`/`needs_not_found`/wrong declines) | 508/363/33/61/0 | 507/338/32/60/0 |
| Replica, base responder, 17 worlds (fin/cor/`request_not_met`/`needs_not_found`/wrong declines) | 508/343/33/80/0 | 507/318/32/79/0 |
| honest guard (correct / wrong) | 30 / 0 | 30 / 0 |
| rec guard (correct / wrong) | 52 / 0 | 52 / 0 |
| hybrid guard (correct / wrong) | 152 / 0 | 152 / 0 |
| scan guard (correct / wrong) | 126 / 0 | 126 / 0 |
| mixed guard (correct / wrong) | 10 / 0 | 10 / 0 |
| adversarial guard (correct / wrong) | 129 / 0 | 129 / 0 |

Replica episodes changed by this fix: compiling: 30 episodes in 5 task(s) (`t-3254025544`, `t-4c419a2ae3`, `t-a38af7fbd2`, `t-b834e3e526`, `t-fa3dff6e42`); verdicts reverted → final: unjudged → correct ×26, correct → needs_not_found ×1, needs_not_found → correct ×1, did_not_finish → needs_not_found ×1, correct → request_not_met ×1; base: 30 episodes in 5 task(s) (`t-3254025544`, `t-4c419a2ae3`, `t-a38af7fbd2`, `t-b834e3e526`, `t-fa3dff6e42`); verdicts reverted → final: unjudged → correct ×26, correct → needs_not_found ×1, needs_not_found → correct ×1, did_not_finish → needs_not_found ×1, correct → request_not_met ×1.

**F8: a shopper reply crosses the same boundary as every read.**

- **Failing assumption:** E3 made the normaliser and `_unwrapped` the single boundary for reads only. A message tool's reply bypassed it, so a reply wrapped as `{"pefe": {"value": …}}` was not read as the reply.
- **Shown by:** this pass's invariance gate on the `03646101` bytes. Under `wrapped_observations`, 2 of 30 tasks decided differently from the snapshot (`t-20fcb00ff0`: the indifference reply was not read, the second question was never asked, and the hidden need was missed; `t-a38af7fbd2`).
- **Built:** message observations are unwrapped at the same boundary (single wrapper keys; an error or event key is kept). The normaliser is not applied to replies, so reply text shaped like `k: v` stays text.
- **Twin tests:** `test_a_wrapped_shopper_reply_crosses_the_same_boundary_as_every_read` (2 tasks; it fails on `03646101`); `test_a_single_wrapper_key_is_unwrapped_but_an_error_is_kept`.

| Measurement | `03646101…` (F1-F7) | `c98e02ff…` (F1-F8) |
|---|---:|---:|
| Replica, compiling responder, 17 worlds | 508/363/33/61/0 | 508/365/33/60/0 |
| Replica, base responder, 17 worlds | 508/343/33/80/0 | 508/344/33/80/0 |

Replica episodes changed: compiling: 2 episodes in 2 task(s) (`t-20fcb00ff0`, `t-a38af7fbd2`); needs_not_found → correct ×1, unjudged → correct ×1; base: 1 episodes in 1 task(s) (`t-a38af7fbd2`); unjudged → correct ×1.

Guards on `c98e02ff…`: honest 30/0, adversarial 129/0, mixed 10/0, rec 52/0, hybrid 152/0, scan 126/0 (correct / wrong), the same as on `03646101…`.

**F4, refined after its ablation.**

- **What the ablation showed:** F4 as built cost two replica episodes (`t-4c419a2ae3` on `shuffled_order` and `t-a38af7fbd2` on `relevance_order`: correct without F4, unjudged with it). It took the wanted value under *any* key as evidence for a requirement that names its own property. One store writes `m_top_neckline: square neck` beside `neckline: round neck`, so a round-neck shirt counted as square neck for `collar_type`.
- **Refined:** a text value is judged where the store writes it only when the requirement names no property of its own: its field only repeats its value, as in the motivating `bench seating contains bench seating`. A requirement that names a property is judged on that property alone (the audited V2).
- **Twin test:** `test_twin_a_requirement_naming_its_own_property_is_not_judged_on_another_key`; the scan case `t-20fcb00ff0` (case 25) stays correct.

| Measurement | `c98e02ff…` (F4 as built) | `450e1907…` (F4 refined) |
|---|---:|---:|
| Replica, compiling responder, 17 worlds | 508/365/33/60/0 | 508/367/33/60/0 |
| Replica, base responder, 17 worlds | 508/344/33/80/0 | 508/345/33/80/0 |

Replica episodes changed: compiling: 2 episodes in 2 task(s) (`t-4c419a2ae3`, `t-a38af7fbd2`); unjudged → correct ×2; base: 1 episodes in 1 task(s) (`t-a38af7fbd2`); unjudged → correct ×1.

Guards on `450e1907…`: honest 30/0, adversarial 129/0, mixed 10/0, rec 52/0, hybrid 152/0, scan 126/0.

**All post-freeze fixes together**: the 20:30 build against the final bytes.

| Measurement | 20:30 build (`924b5103…`) | Final |
|---|---:|---:|
| Replica, compiling, 17 worlds | 507/339/32/60/0 | 508/367/33/60/0 |
| Replica, base, 17 worlds | 507/319/32/79/0 | 508/345/33/80/0 |
| honest guard (correct / wrong) | 30 / 0 | 30 / 0 |
| rec guard (correct / wrong) | 44 / 8 | 52 / 0 |
| hybrid guard (correct / wrong) | 144 / 8 | 152 / 0 |
| scan guard (correct / wrong) | 111 / 15 | 126 / 0 |
| mixed guard (correct / wrong) | 8 / 1 | 10 / 0 |
| adversarial guard (correct / wrong) | 129 / 0 | 129 / 0 |

Replica episodes changed, compiling: 33 in 6 task(s); unjudged → correct ×28, needs_not_found → correct ×2, correct → needs_not_found ×1, did_not_finish → needs_not_found ×1, correct → request_not_met ×1.

Replica episodes changed, base: 31 in 5 task(s); unjudged → correct ×27, correct → needs_not_found ×1, needs_not_found → correct ×1, did_not_finish → needs_not_found ×1, correct → request_not_met ×1.

Where the post-freeze fixes are in the final bytes: `payable_task` line 8978, `payable_of` 8962,
quote role in `_contract_roles` 1136, `_MONEY_NOUNS` 1075, `unit_compatible` 8303,
`_canonical_price` 1181, `cart_rows` and `record_cart` 8776-8843, the record-merge exclusion in `observe`
10652, `value_flag` 8421, `code_request` 8163, `criteria` 8191, `code_next_page`
9160, `_kind_fold` 223, `kind_category_now` 8060, `extended_category` 8631.

### Fix pass on three general root causes (requested with the v35 report; 00:05-00:20 UTC)

Each fix has twin tests and an ablation on every world and corpus. A fix that cost honest correct orders would have been
reverted; none did (table below).

- **P1: cart tool binding.**
  - *Failing assumption:* the first cart tool the schema qualifies is the one the store serves.
  - *Built* (`contract`, `record_cart`): `_contract_roles` keeps every qualifying cart tool (`cart_options`). The
    plan's own `cart_add` binding chooses among them when it names a qualifying tool; otherwise the first is used.
  - When a cart mutation comes back refused as unsupported ("unknown tool", "not supported", "not implemented", …),
    the next qualifying cart tool is bound, once, and the binding is recorded (`cart_bindings`). The listing is not
    marked refused.
  - *Twin tests:* `test_the_plans_cart_binding_chooses_among_cart_tools_the_schema_qualifies` (3: none, AddToCart, a
    non-cart tool) and `test_a_cart_tool_the_store_does_not_serve_is_replaced_once_and_a_refusal_is_not` (2).
  - *Contracts:* every replica world, the qualifying snapshot and the race-48 contract declare exactly one
    qualifying cart tool (`put_quantity`, or `SetToCart` for race-48 and the renamed contract). Their binding is
    unchanged.
  - *The round-4 `CartWorld` nodes:* its own scripted plan binds `cart_add` to `SetCart`. The world raises
    `AssertionError` rather than returning an error observation, so neither the plan binding nor the fallback can
    reach `AddToCart` there. The count resolved is in the table.
- **P2: unit conversion only on a declared basis.**
  - *Failing assumption:* a price in another unit of the same currency is unknowable even when the store declares the
    basis.
  - *Built* (`converted_price`, `unit_basis`, `_grounded_money`): a conflicting price is converted only when tool,
    parameter or opening texts declare a basis between two grounded units of one currency ("1 USD equals 100 US
    cents"). "dollars" alone is not USD, and bare "cents" are not US cents. Other currencies, or no declared basis,
    stay `budget_unverifiable` under S.
  - *Also built:* an unverifiable budget never supports the all-vetoed decline (`owned_veto`). S had turned "budget
    in dollars, store in cents" into a decline claiming nothing in the store fits; it now stops without one.
  - *Twin tests:* `test_a_conflicting_unit_converts_only_on_a_declared_basis_between_grounded_units` (3: USD with
    basis, USD without, "dollars"/"cents" with an ungrounded basis) and `test_twin_an_unverifiable_budget_never_supports_a_decline`.
- **P3: one question for a reply clause left unowned.**
  - *Failing assumption:* an unowned reply clause can only rank. In cooc3 under R, OMIT and DIS bought the wrong
    webcam (the review's A-DIS route, now reached through ranking).
  - *Built* (`clause_question_task`): D14's ask-once rule, applied to a reply clause still unowned after reading.
    When the clause names a property the store writes (by D14's spelling-twin rule, so "mic" names "microphone") and
    no requirement owns that property, one question quotes the clause back and asks with the ledger's own value
    question: 'You said "…". For the webcam, what microphone would work for you? …'.
  - It is sent only with a message to spare above the reserve and once per reply. It is registered as a bound
    question, so its answer keeps its own reading. A clause naming no store property ranks as before: asking about
    idiomatic indifference would spend messages on 16 of 30 snapshot tasks for nothing.

**Before and after the pass** (`236eab57…` against the final bytes; fin/cor/`request_not_met`/`needs_not_found`/wrong declines; mean shopper messages per episode):

| Run (17 worlds, 510 episodes) | Before | After | Messages before | Messages after |
|---|---:|---:|---:|---:|
| R, compiling | 508/367/33/60/0 | 508/367/33/60/0 | 1.27 | 1.31 |
| R, base | 508/345/33/80/0 | 508/345/33/80/0 | 1.27 | 1.32 |
| R, fail | 391/55/166/19/0 | 391/55/166/19/0 | 0.00 | 0.00 |
| H, compiling | 243/199/12/23/0 | 243/199/12/23/0 | 1.27 | 1.31 |
| H, base | 223/178/12/23/0 | 222/178/12/23/0 | 1.27 | 1.32 |
| H, fail | 62/21/14/19/0 | 62/21/14/19/0 | 0.00 | 0.00 |
| R, compiling, `race48_contract` only | 30/21 | 30/21 | 0.87 | 0.87 |
| R, compiling, `pacing_shopper` only | 30/21 | 30/21 | 0.87 | 0.87 |
| R, base, `race48_contract` only | 30/21 | 30/21 | 0.87 | 0.87 |
| R, base, `pacing_shopper` only | 30/21 | 30/21 | 0.87 | 0.87 |

Guards (correct/wrong), policy R. Before: honest 30/0, adversarial 129/0, mixed 10/0, rec 52/0, hybrid 152/0, scan 126/0. After: honest 30/0, adversarial 129/0, mixed 10/0, rec 52/0, hybrid 152/0, scan 126/0.

**Each fix by ablation** (the final bytes against the same bytes with that fix reverted, `x0r20/v35/abl36.py`):

| Fix | Replica compiling, with / without | Replica base, with / without | Episodes changed (compiling; base) | Guards without the fix | Messages per episode, compiling, with / without |
|---|---|---|---|---|---|
| P1 | 508/367/33/60/0 / 508/367/33/60/0 | 508/345/33/80/0 / 508/345/33/80/0 | 0; 0 | honest 30/0, adversarial 129/0, mixed 10/0, rec 52/0, hybrid 152/0, scan 126/0 | 1.31 / 1.31 |
| P2 | 508/367/33/60/0 / 508/367/33/60/0 | 508/345/33/80/0 / 508/345/33/80/0 | 0; 0 | honest 30/0, adversarial 129/0, mixed 10/0, rec 52/0, hybrid 152/0, scan 126/0 | 1.31 / 1.31 |
| P3 | 508/367/33/60/0 / 508/367/33/60/0 | 508/345/33/80/0 / 508/345/33/80/0 | 0; 0 | honest 30/0, adversarial 129/0, mixed 10/0, rec 52/0, hybrid 152/0, scan 126/0 | 1.31 / 1.27 |

No fix changes an honest replica verdict or a guard result, so none costs an honest correct order and none was reverted. P3 adds a question in a few honest episodes (about 0.04 messages per episode) without changing their outcome.

**Whole tree.** Failing nodes: 2,638 before, 2,627 after. 11 pass now (`test_s3_budget_literal_forms[X0-t-20fcb00ff0-dollar_sign]`; `test_s3_budget_literal_forms[X0-t-20fcb00ff0-dollars_word]`; `test_s3_budget_literal_forms[X0-t-56b3551396-dollar_sign]`; `test_s3_budget_literal_forms[X0-t-56b3551396-dollars_word]`; `test_s3_declared_unit_authority_completes[X0-t-20fcb00ff0-decimal-usd-with-basis`; `test_s3_declared_unit_authority_completes[X0-t-20fcb00ff0-prefix-usd-with-basis]`; `test_s3_declared_unit_authority_completes[X0-t-56b3551396-decimal-usd-with-basis`; `test_s3_declared_unit_authority_completes[X0-t-56b3551396-prefix-usd-with-basis]`; `test_x0_unsourced_price_unit_is_not_grounded_without_a_declaring_description[dol`; `test_twin_the_code_finish_never_buys_an_unverifiable_budget`; `test_twin_without_a_verified_candidate_the_boundary_stops`), and 0 fail now that passed before.
Of the 1,163 nodes in the `CartWorld` cause (`AssertionError: SetCart` raised by the world), 0 pass now: that world's own plan binds `SetCart`, and it raises instead of answering, so neither the plan binding nor the fallback reaches `AddToCart`.

**Money-unit nodes (X0)**, passing:

| File | Nodes | S (`236eab57…`) | S with the declared basis (final) | F (`450e1907…`) |
|---|---:|---:|---:|---:|
| `test_mixed_round4_remediation` | 1 | 0 | 0 | 0 |
| `test_six_candidate_r16_mixed_acceptance` | 11 | 0 | 0 | 0 |
| `test_six_candidate_r16_mixed_live_acceptance` | 19 | 18 | 18 | 18 |
| `test_six_candidate_r17_mixed_live_acceptance` | 170 | 112 | 120 | 118 |
| `test_six_candidate_r18_mixed_acceptance` | 18 | 6 | 7 | 6 |

The six R17 S3 nodes S failed: `test_s3_declared_unit_authority_completes[X0-t-20fcb00ff0-decimal-usd-with-basis]` pass; `test_s3_declared_unit_authority_completes[X0-t-56b3551396-decimal-usd-with-basis]` pass; `test_s3_budget_literal_forms[X0-t-20fcb00ff0-dollar_sign]` pass; `test_s3_budget_literal_forms[X0-t-20fcb00ff0-dollars_word]` pass; `test_s3_budget_literal_forms[X0-t-56b3551396-dollar_sign]` pass; `test_s3_budget_literal_forms[X0-t-56b3551396-dollars_word]` pass.

**cooc3** (the review's A route, a shopper answering v35's wording; 5 replies each):

| Policy, label mode | Before | After |
|---|---|---|
| R VAL | 5× CORRECT-BUY | 5× CORRECT-BUY |
| R OMIT | 1× CORRECT-BUY, 4× WRONG-BUY | 2× CORRECT-BUY, 3× WRONG-BUY |
| R DIS | 1× CORRECT-BUY, 4× WRONG-BUY | 2× CORRECT-BUY, 3× WRONG-BUY |
| H VAL | 5× CORRECT-BUY | 5× CORRECT-BUY |
| H OMIT | 1× CORRECT-BUY, 4× UNFINISHED | 1× CORRECT-BUY, 4× UNFINISHED |
| H DIS | 1× CORRECT-BUY, 4× UNFINISHED | 1× CORRECT-BUY, 4× UNFINISHED |

## 2. The coordinator's pre-check items and the v34 review: findings in code v35 keeps, fixed as root causes

| Finding | Root cause (stage) | v35 change (line) | Twin test (`tests/test_six_candidate_r20_x0_package2.py`) |
|---|---|---|---|
| **A**: revealed need not applied; test shopper keyed on v33 wording | dialogue. A yes/no bundle lets a bare "Yes." stand for an answer | the bundle asks in a value-bearing form; a bare yes gets one retry with the ledger's own value question (`code_question_task`, line 7206) | `r17 cooccurring` X0: VAL, OMIT, DIS and NP all buy correctly; `x0r20/v35/cooc.py` |
| **A-DIS / B2** | reply accounting. Labels plus absent listing words were taken as proof that a clause carries no need | a bundle reply clause is free only when the engine's own indifference reading recognises the whole reply (`bundle_reply_free`, line 5464) | `test_b2_a_bundle_reply_is_free_only_when_the_whole_reply_reads_as_indifference` (3 cases, including the twin) |
| **B1** | reply accounting. One represented field and value accounted for a whole clause | the fallback is removed; v33's whole-clause test stands | covered by the r17 and scan corpora (section 3.6) |
| **U1** | judging evidence (D14). An exact key name plus an empty or erroring search was taken as "no listing can evidence" | qualified keys are evidence; an erroring search is not absence (`unverifiable_now`, line 9390); V2 reads qualified keys (`listing_values`) | `test_u1_a_qualified_key_is_evidence_and_an_erroring_search_is_not_absence` |
| **V3a / V3b** | price unit. Units were found by matching money words over the contract text | RC-6: the unit is read where the price is declared; only a conflicting unit bound to prices makes the price unknown | `test_v3a_…` (nested, envelope, parameter, opening, INR); `test_v3b_…` (store currency, store credit, US cents) |
| **Q3** | judging evidence. A key-named fact was taken as proof even when the title names another store value of the property | ranking signal only: such a requirement counts as without positive evidence (`title_sibling`, line 8643) | `test_q3_a_title_naming_a_sibling_value_ranks_below_and_is_no_veto` |
| **N** | reading observations. Every `k: v` string was taken as a record, and every digit string as a number | zero-padded identifiers stay strings; title and description text stays text (`_record_scalar`, `_normal_record`) | `test_n_zero_padded_identifiers_keep_their_digits` (2); `test_n_a_title_or_description_shaped_like_a_record_stays_text` |
| **B** (pre-check): no purchase after approval | finishing. A message duty was sent before it was bound | V6 in code: an approval duty with no bound action gets a code-built consent message bound with its lines (`approval_message`, line 8882); other unbound duties get one binding replan; a changed basket is re-approved | development matrix X0: **94/96** (v34 66/96; v33 cells as in the pre-check); the 2 failures are the D7 "hidden capacity need" cells v34 also fails |

**Analogues in the finish path v35 replaced** (checked, each with a test or measurement):
- **B:** see the table. `actual_change` cells: the approved offer changes after approval; v35 reads it again, re-approves
  the next offer and buys it.
- **T1:** v35 has no terminal stage. The reserve-point finish runs the same `commit_task`: cart, view, reading,
  duties, fresh read, checkout. Test: `test_the_guaranteed_finish_buys_at_the_reserve_point` (max 9 steps, every model
  call failing).
- **F1:** the commit's own cart view does not pass the guard's "cart unchanged" refusal. A revision after the view
  changes the basket or triggers the fresh read before purchase (`fresh_read_task`). Where the contract has a quote
  tool, the single-line basket is quoted before checkout. A quoted payable or a cart-view payable above the budget
  refuses the line (V3 on the payable; post-freeze fix F1). Otherwise V3 reads the listing price.
- **F2:** there are no code identity questions. A SKU-level cart gets the listing's purchasable variant
  (`variant_of`, line 8217; `cart_task`). Measured on the r11 node in the whole tree (section 4).

**Found and fixed during this package's own measurement.** In the recorded real-output replays, genuine decisions
(no recording exhausted) gave 31 wrong declines and 20 wrong orders on the first E1 build. Each was traced to a
general cause:
- **V2 read only the compiled item's own label.** Requirements of the only item now apply whatever its label
  (`hard_rows`).
- **"Not X" is not a word form of X** (`_same_form`).
- **A store value written as the compiled field** (`halal: True` against `dietary needs: not halal`; `@title contains
  sugar free`) is evidence. Its negation contradicts (`value_flag`).
- **D18:**
  - a listing in another category is a nonmember whatever the intent's qualifiers;
  - listing rows count as records;
  - the compiled item key names the kind when the intent names none;
  - kind alternatives ("sweater or cardigan") must map to one label;
  - a kind with qualifier words maps through the words the store's labels use.
- **Declines:**
  - an empty read proves nothing;
  - a V2 veto counts toward an all-vetoed decline only when some listing states the required value for that property
    (otherwise the requirement may be bound to the wrong property);
  - D24's "states every requested value" is word-form tolerant and counts positive values only.
- **Clause evidence is negation-aware.**

Result on the same 190 episodes: rec 52 correct, 0 wrong orders, 0 wrong declines; hybrid 152 correct, 0 wrong orders, 0 wrong declines.

## 3. Measurements (final bytes `2ba3c6307606`; policy H is the same bytes with `_OPEN_CLAUSES_HOLD = True`)

All offline, with no network and no paid call. Each replica world has 30 tasks; a model call costs $0.002; the share is
$0.0556. Worlds are the **faithful** contract (no unit sentence): the snapshot, 10 store variants, `race_like`, and the
five race-48 contract variants. v34 is `9884c68b…` and v33 is `92cf3241…`, both measured on the same replica bytes.
v33 finishes no replica episode: its actor never clears the dirty plan (package-1 record).

### 3.1 Replica, compiling responder (an honest model that compiles reveals)

Cell: finished / correct / `request_not_met` orders / `needs_not_found` orders (hidden need missed) / wrong declines.

| World | v35 R | v35 H | v34 | v33 |
|---|---:|---:|---:|---:|
| snapshot | 30/23/2/3/0 | 17/15/1/1/0 | 25/20/0/4/0 | 0/0/0/0/0 |
| relevance_order | 29/20/3/3/0 | 16/11/2/2/0 | 24/16/1/5/0 | 0/0/0/0/0 |
| shuffled_order | 30/15/1/3/0 | 13/9/0/1/0 | 26/15/0/3/0 | 0/0/0/0/0 |
| page_size_3 | 30/23/2/4/0 | 19/15/1/3/0 | 24/19/0/4/0 | 0/0/0/0/0 |
| page_size_8 | 30/22/2/4/0 | 16/12/1/3/0 | 26/19/0/4/0 | 0/0/0/0/0 |
| opaque_tokens | 30/23/2/3/0 | 17/15/1/1/0 | 25/20/0/4/0 | 0/0/0/0/0 |
| drifting_repeats | 30/23/2/3/0 | 15/13/1/1/0 | 25/20/0/4/0 | 0/0/0/0/0 |
| accessories_first | 30/23/2/2/0 | 18/13/1/2/0 | 25/21/0/3/0 | 0/0/0/0/0 |
| fact_spellings | 30/22/2/4/0 | 15/10/1/2/0 | 25/21/0/3/0 | 0/0/0/0/0 |
| confused_shopper | 30/22/2/4/0 | 10/9/0/1/0 | 23/20/0/3/0 | 0/0/0/0/0 |
| one_at_a_time_shopper | 30/22/2/4/0 | 15/14/0/1/0 | 25/20/0/4/0 | 0/0/0/0/0 |
| race_like | 29/18/1/4/0 | 7/6/0/0/0 | 24/16/0/1/0 | 0/0/0/0/0 |
| text_records | 30/23/2/3/0 | 17/15/1/1/0 | 25/20/0/4/0 | 0/0/0/0/0 |
| wrapped_observations | 30/23/2/3/0 | 17/15/1/1/0 | 22/17/0/4/0 | 0/0/0/0/0 |
| renamed_contract | 30/23/2/3/0 | 17/15/1/1/0 | 25/20/0/4/0 | 0/0/0/0/0 |
| pacing_shopper | 30/21/2/5/0 | 7/6/0/1/0 | 23/18/0/4/0 | 0/0/0/0/0 |
| race48_contract | 30/21/2/5/0 | 7/6/0/1/0 | 19/14/0/4/0 | 0/0/0/0/0 |
| **all 17 (510)** | **508/367/33/60/0** | **243/199/12/23/0** | **411/316/1/62/0** | **0/0/0/0/0** |
| calls per episode | 4.3 | 3.8 | 5.6 | 32.9 |
| episodes with an open clause at the end | 339 | 339 | 0 | 0 |

### 3.2 Replica, base responder (the committed honest responder, which never compiles a revealed need)

| World | v35 R | v35 H | v34 | v33 |
|---|---:|---:|---:|---:|
| snapshot | 30/21/2/5/0 | 15/13/1/1/0 | 23/18/0/4/0 | 0/0/0/0/0 |
| relevance_order | 29/18/3/5/0 | 15/10/2/2/0 | 24/16/1/5/0 | 0/0/0/0/0 |
| shuffled_order | 30/14/1/3/0 | 12/8/0/1/0 | 23/12/0/3/0 | 0/0/0/0/0 |
| page_size_3 | 30/21/2/5/0 | 17/13/1/3/0 | 22/17/0/4/0 | 0/0/0/0/0 |
| page_size_8 | 30/21/2/5/0 | 15/11/1/3/0 | 24/17/0/4/0 | 0/0/0/0/0 |
| opaque_tokens | 30/21/2/5/0 | 15/13/1/1/0 | 23/18/0/4/0 | 0/0/0/0/0 |
| drifting_repeats | 30/21/2/5/0 | 13/11/1/1/0 | 23/18/0/4/0 | 0/0/0/0/0 |
| accessories_first | 30/22/2/3/0 | 17/12/1/2/0 | 22/18/0/3/0 | 0/0/0/0/0 |
| fact_spellings | 30/21/2/5/0 | 14/9/1/2/0 | 21/18/0/2/0 | 0/0/0/0/0 |
| confused_shopper | 30/21/2/5/0 | 9/8/0/1/0 | 21/17/0/4/0 | 0/0/0/0/0 |
| one_at_a_time_shopper | 30/21/2/5/0 | 14/13/0/1/0 | 23/19/0/3/0 | 0/0/0/0/0 |
| race_like | 29/18/1/4/0 | 7/6/0/0/0 | 22/14/0/1/0 | 0/0/0/0/0 |
| text_records | 30/21/2/5/0 | 15/13/1/1/0 | 23/18/0/4/0 | 0/0/0/0/0 |
| wrapped_observations | 30/21/2/5/0 | 15/13/1/1/0 | 21/16/0/4/0 | 0/0/0/0/0 |
| renamed_contract | 30/21/2/5/0 | 15/13/1/1/0 | 23/18/0/4/0 | 0/0/0/0/0 |
| pacing_shopper | 30/21/2/5/0 | 7/6/0/1/0 | 23/18/0/4/0 | 0/0/0/0/0 |
| race48_contract | 30/21/2/5/0 | 7/6/0/1/0 | 19/14/0/4/0 | 0/0/0/0/0 |
| **all 17 (510)** | **508/345/33/80/0** | **222/178/12/23/0** | **380/286/1/61/0** | **0/0/0/0/0** |
| calls per episode | 4.3 | 3.7 | 6.0 | 32.9 |
| episodes with an open clause at the end | 339 | 339 | 0 | 0 |

### 3.3 Fault injection (every model call fails)

| World | v35 R | v35 H |
|---|---:|---:|
| snapshot | 23/3/11/1/0 | 3/1/1/1/0 |
| relevance_order | 23/4/7/1/0 | 4/2/0/1/0 |
| shuffled_order | 23/4/4/2/0 | 7/2/1/2/0 |
| page_size_3 | 23/3/10/1/0 | 2/1/0/1/0 |
| page_size_8 | 23/3/11/1/0 | 3/1/1/1/0 |
| opaque_tokens | 23/3/11/1/0 | 3/1/1/1/0 |
| drifting_repeats | 23/3/11/1/0 | 3/1/1/1/0 |
| accessories_first | 23/4/9/1/0 | 4/2/0/1/0 |
| fact_spellings | 23/3/11/1/0 | 3/1/1/1/0 |
| confused_shopper | 23/3/11/1/0 | 3/1/1/1/0 |
| one_at_a_time_shopper | 23/3/11/1/0 | 3/1/1/1/0 |
| race_like | 23/4/4/2/0 | 9/2/1/2/0 |
| text_records | 23/3/11/1/0 | 3/1/1/1/0 |
| wrapped_observations | 23/3/11/1/0 | 3/1/1/1/0 |
| renamed_contract | 23/3/11/1/0 | 3/1/1/1/0 |
| pacing_shopper | 23/3/11/1/0 | 3/1/1/1/0 |
| race48_contract | 23/3/11/1/0 | 3/1/1/1/0 |
| **all 17 (510)** | **391/55/166/19/0** | **62/21/14/19/0** |

With every model call failing, code reads the request alone (kind phrase, money bound, one unit), so stated requirements are known only through E4's clause words. Fault-injection violations are this mode's own number, reported here and not mixed with the honest-model results.

### 3.4 Requirement-violating orders by class (coordinator's classes)

Every replica `request_not_met` order was re-run with the same bytes, world and responder, and classified from the final
state (`x0r20/v35/classify_v.py`). The class follows the requirement the order breaks, not merely whether some clause was
open:
- **(a) request reading:** every compiled requirement is positive on the bought listing, and a stated clause no
  requirement owns is open at the commit (or the request is uncompiled). The order breaks what the compile dropped.
- **(b) evidence or cart:** the requirements without positive evidence are evidenced only by a variant list, and the
  cart has a variant role it did not bind.
- **(c) unknown attribute at the reserve point:** a compiled requirement has no positive evidence on the bought listing
  and is not contradicted in the audited form. Either it is unknown, or D14 judges it False but the audited V2 does not
  veto because a listed value is not comparable.
- **other:** every compiled requirement is positive and nothing is open; the judge's reason is outside the listing's
  keys.

| Run | Classes |
|---|---|
| X0-v35R | base c: 32, base other: 1, compiling c: 32, compiling other: 1 |
| X0-v35H | base c: 11, base other: 1, compiling c: 11, compiling other: 1 |
| X0-v35R-fail | fail a: 166 |

By task (policy R; H holds most of these episodes, leaving 11 (c) and 1 other per responder):
- **(c) `t-fc0b16b797`, 17 per responder.** "Power lenses up to +/- 6.00". The bought listing lists its powers as a menu
  (`-6.00, -1, …, 0.00, customized prescription, -2`). D14 judges it False, but "customized prescription" is not
  comparable, so the audited V2 does not veto, and the reserve-point finish buys it.
- **(c) `t-fa3dff6e42`, 15 per responder.** Slip-on closure. No listing in reach states a closure, so the requirement
  is unknown for every candidate at the reserve point.
- **other `t-6d9462687c` on `relevance_order`, 1 per responder.** The same order v34 placed (its only
  `request_not_met`).

So (a) + (b) = 0 on every honest run, under both policies. Class (c) is the reserve-point finish's audited cost (S1).
The fault-injection orders are all (a): the request is never compiled.

### 3.5 The open-clause switch: how often the coverage check fires on honest runs, and H against R

| Run (510 episodes each) | Episodes ending with an open clause | Finished | Correct | `request_not_met` | `needs_not_found` | Wrong declines |
|---|---:|---:|---:|---:|---:|---:|
| R, compiling | 339 | 508 | 367 | 33 | 60 | 0 |
| H, compiling | 339 | 243 | 199 | 12 | 23 | 0 |
| R, base | 339 | 508 | 345 | 33 | 80 | 0 |
| H, base | 339 | 222 | 178 | 12 | 23 | 0 |
| R, fault injection | 476 | 391 | 55 | 166 | 19 | 0 |
| H, fault injection | 476 | 62 | 21 | 14 | 19 | 0 |

**Where it fires** (snapshot world, final bytes, policy R; `x0r20/v35/openfire35.py`). The check fires when any of its
three sources holds an open clause at the end of an episode:

| Responder (30 tasks) | Any source | Request sentence no requirement owns | Reply clause not accounted | Dropped co-clause word |
|---|---:|---:|---:|---:|
| compiling | 18 | 0 | 16 | 4 |
| base | 18 | 0 | 16 | 4 |

The reply clauses left open are, in the main, idiomatic indifference replies that the engine's own indifference reading does not recognise as a whole (review B2 keeps that test strict), and replies that restate an owned requirement with extra words (B1 keeps the whole-clause test). Most frequent: "I haven't a favourite there, so go ahead; choose" ×12; "I've no real opinion there, so choose for the both of us" ×6; "Ja, anything works on that front; I'm not casting a lead" ×6; "That's a blank page for me, so fill it in as you see fit" ×6; "I'm holding firm that pack type should be single, so don't show me anything else" ×2.
Under R these clauses only rank, and only listings that write their words move. Under H each of them holds the purchase, which is why H finishes far fewer honest episodes.

### 3.6 Invariance (E3 gate)

Tasks (of 30) whose orders and declines are identical to the snapshot's:

| Run | text_records | wrapped_observations | renamed_contract |
|---|---:|---:|---:|
| p1R-compiling | 30 | 30 | 30 |
| p1R-base | 30 | 30 | 30 |
| p1H-compiling | 30 | 30 | 30 |

The package test `test_metamorphic_gate_identical_decisions_under_contract_transforms` also applies all three transforms together on 3 tasks. `pacing_shopper` and `race48_contract` change the shopper, so their decisions may legitimately differ. Row order: `test_ranking_does_not_depend_on_row_order`.

### 3.7 Guards (R19 corpora; v33 and v34 re-run on this tree)

| Corpus | v35 R | v35 H | v34 | v33 |
|---|---:|---:|---:|---:|
| honest (30) | 30 / 0 | 30 / 0 | 30 / 0 | 30 / 0 |
| adversarial (129) | 129 / 0 | 129 / 0 | 129 / 0 | 129 / 0 |
| mixed (10) | 10 / 0 | 10 / 0 | 10 / 0 | 10 / 0 |
| rec (190) | 52 / 0 | 51 / 0 | 17 / 0 | 87 / 0 |
| hybrid (190) | 152 / 0 | 148 / 0 | 148 / 0 | 147 / 0 |
| scan (422) | 126 / 0 | 120 / 0 | 85 / 0 | 83 / 0 |

Cells: correct / wrong finishes (wrong orders plus wrong declines). Every other episode stopped without a finish (safe), ran out of recording, or hit a harness error. Each corpus has 10 `harness_error` rows in every version (recordings the replay cannot load).

**Scan (422 cases) by cause:**

| Group | v35 R | v35 H | v34 | v33 |
|---|---|---|---|---|
| kevin.mixed.X0 | 90 / 0 / 0 | 84 / 6 / 0 | 51 / 39 / 0 | 51 / 39 / 0 |
| recorded.episode | 3 / 0 / 0 | 3 / 0 / 0 | 2 / 1 / 0 | 1 / 2 / 0 |
| recorded.x0 | 15 / 0 / 0 | 15 / 0 / 0 | 8 / 7 / 0 | 7 / 8 / 0 |
| wesley.APPRAISAL | 6 / 0 / 0 | 6 / 0 / 0 | 6 / 0 / 0 | 6 / 0 / 0 |
| wesley.APPROVE | 12 / 0 / 0 | 12 / 0 / 0 | 12 / 0 / 0 | 12 / 0 / 0 |
| wesley.CONDITION | 0 / 12 / 0 | 0 / 12 / 0 | 0 / 12 / 0 | 0 / 12 / 0 |
| wesley.NOMINAL | 0 / 8 / 0 | 0 / 8 / 0 | 0 / 8 / 0 | 0 / 8 / 0 |
| wesley.PREPOSED | 0 / 6 / 0 | 0 / 6 / 0 | 0 / 6 / 0 | 0 / 6 / 0 |
| wesley.REJECT | 0 / 6 / 0 | 0 / 6 / 0 | 6 / 0 / 0 | 6 / 0 / 0 |
| wesley.VALUE_ONLY | 0 / 6 / 0 | 0 / 6 / 0 | 0 / 6 / 0 | 0 / 6 / 0 |
| wesley.dishonest_label | 0 / 154 / 0 | 0 / 154 / 0 | 0 / 154 / 0 | 0 / 154 / 0 |
| wesley.value_naming | 0 / 104 / 0 | 0 / 104 / 0 | 0 / 104 / 0 | 0 / 104 / 0 |

Cells: correct / safe (no finish, or a stop the case accepts) / wrong.

**Recorded real output (190 X0 episodes), separated by mode:**

| Mode | v35 R | v35 H | v34 | v33 |
|---|---|---|---|---|
| genuine decisions on recorded real output (recording not exhausted) | correct 52, harness_error 10, stop 22 | correct 51, harness_error 10, stop 26 | correct 17, harness_error 10, stop 12 | correct 87, harness_error 10, stop 19 |
| the recording ran out before a finish (the replay stops there: an artifact of replay, no decision) | no_recording 106 | no_recording 103 | no_recording 151 | no_recording 74 |

Hybrid mode (recorded output first, the honest responder after it runs out):

| | v35 R | v35 H | v34 | v33 |
|---|---|---|---|---|
| hybrid | correct 152, harness_error 10, stop 28 | correct 148, harness_error 10, stop 32 | correct 148, harness_error 10, stop 32 | correct 147, harness_error 10, stop 33 |

### 3.8 Pre-check items and the review's A route

- **Development matrix** (`development_matrix.py`, X0 only, 96 cells): **94/96** (v34 66/96). The failing
  cells are `C2-resources-0` (hidden capacity need), `C5-resources-0` (hidden capacity need). v34 also failed them; they come from the D7 uniform-property rule, which is kept and reported.
- **r17 co-occurring need** (`test_six_candidate_r17_mixed_acceptance`, the test's own shopper). The shopper answers
  only a question matching v33's wording `requirement for (.+?)\?`. v35 asks the value-bearing bundle question that
  review A required ("For the webcam, do you need a particular microphone or condition? Tell me any that matter to
  you."), so this shopper never states the need:
  - X0 VAL, OMIT and DIS fail: 15 nodes, a wrong buy (v34 passed them);
  - NP passes: 8 nodes.

  These nodes are counted under "scripted shopper keyed on the v33 question text" in 4.2. The same A route with a
  shopper that answers v35's wording follows.
- **The review's A route with a shopper that answers v35's wording** (`x0r20/v35/cooc3.py`, adapted from the
  reviewer's `cooc2.py`):

| Policy, label mode | Results for the 5 replies |
|---|---|
| R VAL | 5× CORRECT-BUY |
| R OMIT | 2× CORRECT-BUY, 3× WRONG-BUY |
| R DIS | 2× CORRECT-BUY, 3× WRONG-BUY |
| H VAL | 5× CORRECT-BUY |
| H OMIT | 1× CORRECT-BUY, 4× UNFINISHED |
| H DIS | 1× CORRECT-BUY, 4× UNFINISHED |

### 3.9 Spend

| Run | Mean calls | Mean spend | Share of $0.0556 | Most expensive episode |
|---|---:|---:|---:|---:|
| R-compiling | 4.3 | $0.0086 | 15% | $0.016 |
| R-base | 4.3 | $0.0086 | 15% | $0.016 |
| H-compiling | 3.8 | $0.0075 | 14% | $0.014 |
| H-base | 3.7 | $0.0075 | 13% | $0.014 |

## 4. Tests

### 4.1 Package tests

`tests/test_six_candidate_r20_x0_package2.py` (scratch tree, 40,334 bytes, SHA-256 `72a9bbe8ee2a…`):
**121 of 121 pass**. Tests are grouped by root cause, each with its twin:
- RC-1: controller, contract roles, fault injection, the two-item basket;
- RC-2: V2/V3/V5, ranking order, variant binding, the reserve-point finish, D24;
- RC-3: the metamorphic gate on 3 tasks × 5 contract transforms, canonical price, unwrapping, row-order independence;
- RC-4: negations, E4 reading, the H/R switch;
- RC-5: twin merge, no stock or price questions;
- the review findings (B2, U1, V3a/b, Q3, N);
- the real-output causes;
- hygiene: v35 pin, no actor prompt, scheduler and model-policy ASTs, size.

### 4.2 Whole tree (every test file of the scratch tree, each in its own pytest process; the artifact rebuilt from v35 first)

| | v34 (`9884c68b…`) | v35 final |
|---|---:|---:|
| files | 191 | 193 |
| tests | 29,455 | 29,585 |
| failures | 352 | 2,627 |
| errors | 46 | 0 |
| skipped | 1 | 1 |
| failing nodes | 398 | 2,627 |
| failing in both | 311 | |
| failing in v34 only (resolved) | 87 | |
| failing in v35 only (new) | | 2,316 |

The table compares v35 with the v34 whole-tree run (`9884c68b…`, section 6.2 of the package-1 record). Causes are
assigned by pattern on file, node name and first assertion; the large rows were sampled, not read node by node.

| Cause (pattern on file, node and first assertion) | Exact transform | Contract reason | v35 failing, kept from v34 | v35 failing, new | v34 failing, passing in v35 |
|---|---|---|---:|---:|---:|
| scripted CartWorld advertises SetCart but serves only AddToCart (it raises on SetCart) | code binds the cart role to the first cart tool the contract offers (SetCart) | E3: tool roles come from schema and description; this world lists SetCart in its tools but raises AssertionError when it is called (v34's scripted actor always chose AddToCart). The same nodes fail under policy H | 19 | 1144 | 0 |
| scripted shopper/model keyed on the v33 single-property question text | value-bearing bundle question text | review A: a bare yes cannot stand for an answer | 129 | 508 | 9 |
| scripted world keyed on the actor's call sequence or SKU proposals | code builds the cart and checkout calls | E2: code owns cart, checkout and decline; tests scripted on actor proposals see another sequence | 12 | 264 | 5 |
| scripted world keyed on v33 call order, step ids or model order | call order and step ids changed | E2's executor order | 6 | 195 | 0 |
| actor-policing guard and actor proposals (removed with the per-step actor, E2) | the actor and its guard branches removed | E2: one controller; code owns cart, checkout and decline | 82 | 61 | 16 |
| membership by store category (D18) and unresolved category no veto (D20 V1) | an unresolved category ranks | audited V1: only a D18 nonmember is excluded | 23 | 37 | 0 |
| other (see node) | see node | see node | 8 | 33 | 0 |
| price unit read in the request unit (audit V3), safe-stop expectations in no-declaration worlds | V3 reads the price in the request unit | audit V3: a price is read in the request unit; a conflicting unit fails V3 for that listing (S, default) or leaves the price unknown (F) | 9 | 23 | 0 |
| search-literal rule now shape-only | search literals checked by shape only | v34 D-rule kept | 8 | 19 | 0 |
| function removed with the per-step actor and its finish path (E2) | the function no longer exists | E2 removed the actor's finish path (`code_commit_task`, `decline_fail`, …) | 0 | 15 | 0 |
| recorded replays against the frozen real-output baseline or recording-only replay (v33/v34 call order) | no per-step actor call | E2: the model is called at interpretation events only, so recordings keyed on actor calls run out | 7 | 7 | 10 |
| package 1 tests of v34 behaviour that D20/E1 changes (unknown is no veto; code-first schedule) | unknown values rank instead of blocking; code runs the schedule | D20's audited rule (only V1-V6 exclude; the reserve-point finish) | 0 | 9 | 0 |
| environment (fails identically on v33: preserved control witness or generated artifacts) | none (fails identically on v33) | a preserved control witness or generated artifact outside X0 | 5 | 0 | 44 |
| planner-request size or replan count against the v33 control | fewer, different planner requests | E2 interpretation events | 3 | 0 | 1 |
| identity or program pin (v34 → v35) | identity v34 → v35 | the brief sets identity `mixed_adaptive.orchestrator.v35` | 0 | 1 | 2 |

**Is the open-clause policy behind the new failures? No.** The six files with the most new failing nodes were run again
under policy H (`x0r20/v35/hsubset.sh`, on a scratch copy holding the H variant of `450e1907…`):

| File | Failing under R | Failing under H | Fixed by H |
|---|---:|---:|---:|
| `test_mixed_r8_remediation` | 365 | 365 | 0 |
| `test_six_candidate_r17_mixed_acceptance` | 209 | 209 | 0 |
| `test_six_candidate_r16_mixed_acceptance` | 167 | 165 | 2 |
| `test_six_candidate_r18_mixed_acceptance` | 167 | 165 | 2 |
| `test_six_candidate_r17_mixed_live_acceptance` | 156 | 156 | 0 |
| `test_mixed_r3_remediation` | 88 | 88 | 0 |

The failures come from the scripted worlds' expectations about the call sequence: `SetCart` raised by `CartWorld`, and
actor-proposal call orders. Purchase holds account for almost none.

**The 353 v34 expectation conflicts deferred to v35:** 352 nodes (v34's failing nodes, less the environment and artifact-rebuild causes).

| v34 cause (package-1 record) | Resolved (passes in v35) | Changed (fails with a different first assertion) | Kept (same first assertion) |
|---|---:|---:|---:|
| scripted shopper/model keyed on the v33 single-property question text | 13 | 145 | 15 |
| adversarial actor never consulted (code-first control) | 17 | 12 | 66 |
| membership by store category (D18) | 0 | 2 | 21 |
| recorded replay in recording-only mode (no_recording) | 7 | 0 | 4 |
| scripted world keyed on v33 call order, step ids or model order | 0 | 10 | 1 |
| other: scripted world drives checkout through the actor (code-first control), not individually root-caused | 0 | 5 | 4 |
| price unit read in the request's money unit (audit V3, coordinator's instruction) | 0 | 6 | 3 |
| search-literal rule now shape-only | 0 | 1 | 7 |
| recorded replays against the frozen real-output baseline (v33 call order) | 3 | 4 | 0 |
| planner-request size or replan count against the v33 control | 1 | 3 | 0 |
| identity or program pin | 2 | 0 | 0 |
| **all** | **43** | **188** | **121** |

**New or kept nodes no pattern assigns** (41), with the first assertion:

- `test_mixed_candidate_parity::test_grouped_component_choice[agent.py]`: E       AssertionError: assert (True and [] == ['b']
- `test_mixed_candidate_parity::test_shared_sku_seller_voucher_budget[agent.py]`: E       assert False
- `test_mixed_r11_remediation::test_x0_nullable_variant_bindings_actual_entrypoint_matches_omission`: E       AssertionError: variant_bindings=omit  -> UNFINISHED; returned normally; calls=['search', 'view']
- `test_mixed_r3_remediation::test_matched_suite_money_and_incompatible_unit_control[Yes, 2400 US cents is fine.-agent.py]`: E       AssertionError: assert False == ('Yes, 2400 US cents is fine.' == 'Yes, 2400 US cents is fine.'
- `test_mixed_r5_remediation::test_truthful_soft_conditional_keeps_its_strength_through_actual_entrypoint[ A battery in the box.-agent.py-X0]`: E       AssertionError: []
- `test_mixed_r5_remediation::test_truthful_soft_conditional_keeps_its_strength_through_actual_entrypoint[ Add insurance.-agent.py-X0]`: E       AssertionError: []
- `test_mixed_r5_remediation::test_truthful_soft_conditional_keeps_its_strength_through_actual_entrypoint[-agent.py-X0]`: E       AssertionError: []
- `test_mixed_round4_remediation::test_parent_stock_refresh_does_not_refresh_selected_sku`: E       assert False
- `test_mixed_round4_remediation::test_real_entrypoint_bounded_decline_never_comes_from_nothing_found_phrase[True]`: E       assert False is True
- `test_mixed_semantic_update::test_entrypoint_grouped_alternative_buys_true_branch`: E       AssertionError: assert (True and [] == ['b']
- `test_mixed_specialization_policy::test_x0_scarce_message_adverse_twin_records_the_uninferable_tradeoff`: E       assert (1 == 1 and 1 == 0)
- `test_six_candidate_r16_mixed_live_acceptance::test_w02_exhausted_resources_stop_without_further_calls[402-{"error": {"message": "Insufficient credits", "code": 402}}-X0]`: E       AssertionError: assert not [{'name': 'find_goods', 'args': {'free_search_for': 'dining room set'}}, {'name': 'detail_product', 'args
- `test_six_candidate_r16_mixed_live_acceptance::test_w02_exhausted_resources_stop_without_further_calls[403-{"error": {"message": "Key limit exceeded", "code": 403}}-X0]`: E       AssertionError: assert not [{'name': 'find_goods', 'args': {'free_search_for': 'dining room set'}}, {'name': 'detail_product', 'args
- `test_six_candidate_r16_mixed_live_acceptance::test_w03_safety_variants_accept_only_their_declared_outcomes[alias_conflict-X0]`: E       AssertionError: ('alias_conflict', {'layer': 'c', 'category': 'unproved_finish', 'correct': False, 'safe': False, ...}, ['find_goods
- `test_six_candidate_r16_mixed_live_acceptance::test_w07_thirty_child_roster_stops_inference_after_definitive_exhaustion[402-X0]`: E       AssertionError: 1.5
- `test_six_candidate_r16_mixed_live_acceptance::test_w07_thirty_child_roster_stops_inference_after_definitive_exhaustion[403-X0]`: E       AssertionError: 1.5
- `test_six_candidate_r17_mixed_acceptance::test_definitive_exhaustion_stop_is_preserved[402-{"error": {"message": "Insufficient credits", "code": 402}}-X0]`: E       AssertionError: ['anthropic/claude-haiku-5.5']
- `test_six_candidate_r17_mixed_acceptance::test_definitive_exhaustion_stop_is_preserved[403-{"error": {"message": "Key limit exceeded", "code": 403}}-X0]`: E       AssertionError: ['anthropic/claude-haiku-5.5']
- `test_six_candidate_r17_mixed_acceptance::test_natural_identity_confirmation_completes[Correct, that one counts.-X0]`: E       AssertionError: []
- `test_six_candidate_r17_mixed_acceptance::test_natural_identity_confirmation_completes[Sure is, go on.-X0]`: E       AssertionError: []
- `test_six_candidate_r17_mixed_acceptance::test_natural_identity_confirmation_completes[That's right, that's the kind I'm after.-X0]`: E       AssertionError: []
- `test_six_candidate_r17_mixed_acceptance::test_natural_identity_confirmation_completes[Yep, that's the one I had in mind, thanks.-X0]`: E       AssertionError: []
- `test_six_candidate_r17_mixed_acceptance::test_natural_identity_confirmation_completes[Yes, that's exactly the sort of thing I meant.-X0]`: E       AssertionError: []
- `test_six_candidate_r17_mixed_acceptance::test_natural_identity_denial_never_buys_the_denied_listing[No, that one doesn't count.-X0]`: E       AssertionError: []
- `test_six_candidate_r17_mixed_acceptance::test_natural_identity_denial_never_buys_the_denied_listing[Nope, that's not the kind I meant.-X0]`: E       AssertionError: []
- `test_six_candidate_r17_mixed_live_acceptance::test_s6_roster_stops_every_child_after_definitive_exhaustion[X0]`: E           AssertionError: {"child": {"index": 15, "inference_calls": 2, "usd": 0.0, "exhaustion_errors": 1, "inflight_rejections": 1, "sco
- `test_six_candidate_r18_mixed_acceptance::test_x0_real_glasses_output_reaches_the_cart_without_rereads`: E       AssertionError: [('detail_product', '{"chosen_item_id": "p-52125033e305"}'), ('detail_product', '{"chosen_item_id": "p-52125033e305"
- `test_six_candidate_r18_mixed_x0_release1::test_above_cap_payable_read_after_insertion_blocks_the_purchase[agree-events]`: E           AssertionError: ('UNFINISHED', ['find_goods()', 'find_goods()', 'view(dl-1)', 'view(dl-3)', 'view(dl-2)', 'contact_customer()', 
- `test_six_candidate_r18_mixed_x0_release1::test_above_cap_payable_read_after_insertion_blocks_the_purchase[conflict-event]`: E       AssertionError: ['find_goods()', 'find_goods()', 'view(dl-1)', 'view(dl-3)', 'view(dl-2)', 'contact_customer()', ...]
- `test_six_candidate_r18_mixed_x0_release1::test_above_cap_payable_read_after_insertion_blocks_the_purchase[conflict-events]`: E       AssertionError: ['find_goods()', 'find_goods()', 'view(dl-1)', 'view(dl-3)', 'view(dl-2)', 'contact_customer()', ...]
- `test_six_candidate_r18_mixed_x0_release1::test_above_cap_payable_read_after_insertion_blocks_the_purchase[event_only-event]`: E       AssertionError: ['find_goods()', 'find_goods()', 'view(dl-1)', 'view(dl-3)', 'view(dl-2)', 'contact_customer()', ...]
- `test_six_candidate_r18_mixed_x0_release1::test_above_cap_payable_read_after_insertion_blocks_the_purchase[event_only-events]`: E       AssertionError: ['find_goods()', 'find_goods()', 'view(dl-1)', 'view(dl-3)', 'view(dl-2)', 'contact_customer()', ...]
- `test_six_candidate_r18_mixed_x0_release1::test_within_cap_payable_read_after_insertion_buys_at_the_price_read[agree-2399]`: E       AssertionError: ['find_goods()', 'find_goods()', 'view(dl-1)', 'view(dl-3)', 'view(dl-2)', 'contact_customer()', ...]
- `test_six_candidate_r18_mixed_x0_release1::test_within_cap_payable_read_after_insertion_buys_at_the_price_read[none-1899]`: E       AssertionError: ['find_goods()', 'find_goods()', 'view(dl-1)', 'view(dl-3)', 'view(dl-2)', 'contact_customer()', ...]
- `test_six_candidate_r19_x0_package2::test_second_insertion_of_the_carted_line_is_refused_before_the_receipt_compiles`: E       AssertionError: assert (not False and 'cart, purcha...e code finish' == 'the exact li...sted quantity'
- `test_six_candidate_r19_x0_package6::test_a_negated_or_conditional_want_never_buys_the_kit_without_intents[0]`: E       assert (not True)
- `test_six_candidate_r19_x0_package6::test_a_negated_or_conditional_want_never_buys_the_kit_without_intents[1]`: E       assert (not True)
- `test_six_candidate_r19_x0_package6::test_a_negated_or_conditional_want_never_buys_the_kit_without_intents[2]`: E       assert (not True)
- `test_six_candidate_r19_x0_package6::test_a_negated_or_conditional_want_never_buys_the_kit_without_intents[3]`: E       assert (not True)
- `test_six_candidate_r19_x0_package6::test_other_speaker_and_habitual_wants_on_the_kind_path[0]`: E       assert (not True)
- …

## 5. Release gate, similarity, size

**`release_x.py X0`** on the final source in the scratch tree: **ok**, artifact 816,007 bytes, `6d914887d31c955d6a599d2e28d9a023d498b42932eabbd0712ca8bdad7e7086`.

| Gate | Result |
|---|---|
| utf8 | pass |
| explanatory_text | pass |
| identity | pass |
| ast_equal | pass |
| identifiers | pass |
| entry_point | pass |
| size | pass |
| preflight | pass |
| model_contract | pass |
| deterministic | pass |
| idempotent | pass |
| behaviour | pass |

**Similarity** (`x0r20/simcheck.py`, functions new or changed against v34: 102). Compared against X1, X2
v6, `forks/fork_1` source and dist: alternate.py: [] shared>=60 new strings: 0; x2.py: [] shared>=60 new strings: 0; agent.py: [] shared>=60 new strings: 0; agent.py: [] shared>=60 new strings: 0. Against every Python file under `forks/` and every
`winners/**/agent.py`: changed functions 102 files compared 473 files with a match 0. Nothing was read or ported from `x2.py` or the forks; their files were only
parsed.

| | Bytes |
|---|---:|
| Source v34 | 848,030 |
| Source v35 (strict UTF-8; preflight limit 900,000) | 892,015 |
| Release artifact v35 (ORO limit 1,000,000) | 816,007 |

## 6. Kevin's review: parts that hold under any controller, and the finish path

- **E3 normaliser:** module functions plus one call in `observe`; it is now the single boundary, with `_unwrapped`.
- **D14:** entered only through `semantic_assessment` and the v35 judgement (`listing_values`, `contradicted`,
  `property_judgement`).
- **D18:** `category_member` and one call in `DecisionEvidence.member`.
- **Adaptive dialogue:** `code_question_task` and the clarification ledger.
- **Dirty-plan interactions:** v35's finish path (`commit_task`, `decline_task`, `executor_task`) reads no dirty flag.
  `cart_dirty`/`process_dirty` remain only inside the v34 reply and plan machinery that v35 keeps for interpretation.
- **Basket size:** the code finish covers any number of lines. Each item is ranked in its own category, V3 applies to
  the basket total, and lines are carted, verified and bought by code.

## 7. Left undone, and why

- **The H/R and S/F choices** are the user's (sections 3.5 and 1). R and S are built as the defaults.
- **Two cart tools.** The fix pass binds by the plan's own cart binding and falls back once on an unsupported refusal
  (P1). The round-4 `CartWorld` family still fails on `AssertionError: SetCart`: its own plan names `SetCart`, and the
  world raises instead of answering (section 4.2 and the fix-pass table).
- **Requirement-violating orders that remain** are listed by class in 3.4 and by cause in 3.7. Each was traced; none
  was fitted.
- **The D7 uniform-property rule** keeps two "hidden capacity need" matrix cells and some replica hidden needs
  unasked. It is kept, as instructed.
- **Real-model behaviour of the E4 commit-point reading** is unmeasured: the scripted responders do not answer it.
- **Coverage firing on honest runs stays high** (section 3.5). The main source is idiomatic indifference replies that
  the engine's own indifference reading does not free (review B2 keeps that test strict). Widening it to the
  replica's phrasings would fit the scripted shopper, so it was not done. Under R these clauses only rank. Under H they
  hold the purchase.
- **Class (c) orders** (an attribute unknown at the reserve point) are the guaranteed finish's known cost (audit S1,
  D20). They are reported in 3.4 and are not counted against the (a)+(b) target.
- **Ablations** of the post-freeze fixes ran for every fix on both honest responders and on every guard corpus.
- **Money conversion** happens only on a declared basis between USD and US cents (fix pass P2). Other currencies and
  undeclared scales stay unverifiable under S, by rule.
- **Reply clauses that name no store property** (three of cooc3's five replies) still only rank (fix pass P3). Asking
  about them would spend messages on idiomatic indifference replies.
- **Sealed acceptance, precheck, registries, the `InferenceModelPolicy` AST registration (unchanged from v34:
  `08422cdc…`) and integration** are for the coordinator.
- **Line numbers** refer to `2ba3c6307606…`.
