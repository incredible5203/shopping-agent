# X0 R20 package 1: code-first control, dense adaptive questions, D14 evidence, budget-aware evidence policy (Wesley build)

Scope: X0 only, `implementations/mixed_adaptive/agent.py`, implementing ranks 1-5 of
[the X0 update plan](../../r20-x0-update-plan.md) (decisions D13-D15) in X0's own mechanism, and the coordinator's
messages of December 9, 2026:
- D16 (only the real size limit binds);
- the release gate's prompt-heading finding;
- the committed replica and its race-48 contract variants;
- D18 (store-category membership, adopted);
- the race-48 contract root cause (record normaliser, pacing, confusion re-ask);
- Kevin's review (the parts that hold under any controller);
- the veto audit's price-unit finding (S7, fixed by its V3 rule, section 2.1).
Evidence: [the R20 relaxation analysis](../../r20-relaxation-analysis/README.md) and the replica
([`notes/qualifying-replica/`](../../qualifying-replica/README.md), `tests/r20_replica_world.py`).

**Where the work was done.** The scratch tree `/tmp/claude-1001/s/730787918976/scratchpad/r19-trees/x0` (engine
synced with `fb8f85ca1`, X0 v33). Measurement harnesses, engine snapshots and raw outputs are in
`/tmp/claude-1001/s/730787918976/scratchpad/x0r20/`.

**What was not done.** Nothing was committed or pushed. No paid call, no network. No archived or downloaded agent and
no engine other than X0 was run (v33 and the build only; the fork and X1/X2 files were only parsed for the
similarity check). No baseline, registry or `prepare_miners.py` was edited, and `precheck.py` was not run. In the
scratch tree, the replica files were synced from the checkout, and the package test file is new.
This record and its `.json` are the only files written in the checkout.

| | Start (v33) | Final (this package) |
|---|---|---|
| Identity | `mixed_adaptive.orchestrator.v33` | `mixed_adaptive.orchestrator.v34` |
| Source SHA-256 | `92cf324104b0f1596b990071444f425b9553c1ce33c38d96564565586b305d07` (`fb8f85ca1`) | `9884c68b4edc5296b92a671f2d1281d4bd2638452952ba9b0afbb92694615d10` |
| Source bytes | 808,894 | 848,030 (preflight limit 900,000) |
| Release artifact bytes | | 776,169 (ORO limit 1,000,000) |
| `LivePlan.schedule_observed_question` AST | `82c7effb…` | unchanged |
| `InferenceModelPolicy` AST | `ddf55ea1…` | `08422cdc2037854f519c6ce992528cc63f7924b3755170e84d9828c9ae6d7951` (needs registration) |
| Package tests | | `tests/test_six_candidate_r20_x0_package1.py` (scratch tree) |

## 1. Root causes and changes (line numbers in the final bytes)

Each change is a general mechanism, judged on all 30 goals, the 11 store variants, the race-like preset and the five race-48 contract variants.
No change keys on a task, a goal sentence, a judge label or an observed regularity the tool contract does not declare.

### Rank 1. Code-first control (control stage)

Root cause: every step cost a model call, and the code finish waited for a model patch that clears the dirty plan.

- **Share from the documented caps** (line 3189): `RUN_SHARE_USD = min(2.0 / 30, 5.0 / 90)`, the tighter race share
  ($0.0556). No phase is read from the environment (AGENTS.md forbids selecting strategy by competition phase). This is
  the only change inside `InferenceModelPolicy`; its AST moves from `ddf55ea1…` to `08422cdc…`. X0 is in
  `model-policy-deltas.json` `authorized_sources`; the coordinator may register the new hash. Models, roles,
  non-thinking controls, the specialist limit and the per-call affordability check are unchanged.
- **Budget plan** (`spare_calls`, line 10652): calls the remaining share can still pay at the observed (or measured,
  whichever is higher) per-call cost, minus one reading per remaining allowed message (at most 3), minus readings of
  replies already delivered, minus one finish/repair call. Optional model use (the actor, a stale replan, a replan of
  invalidated work) needs a spare call; reply readings and a pending required procedure use the reserve (line 10860).
  The count is also kept on the plan (`calls_left`) so no question is asked whose reply the share cannot read
  (lines 7356, 7445).
- **Code schedule before the actor** (`code_task`, line 7466; loop lines 10852-10865): cart verification, a due
  bundled question, early screening, the code commit, a code-owned approval, membership questions, the evidence plan
  (rank 4) and an engine-owned decline (rank 5), in that order. The actor is asked only when code has nothing to do and
  a spare call exists; otherwise the terminal act runs (`budget_boundary`), then the episode stops. The two old
  fallback paths after an actor failure or refused proposal now call the same guarded schedule (lines 10874, 10929).
- **Cart verification and the commit after it are code-owned.** A cart mutation sets `cart_check_pending` (line
  9647); `cart_check_task` (line 7334) views the cart through the compiled cart-view role; after any cart event with no
  other pending evidence the loop runs `code_compile` (an empty-patch apply of X0's own code passes, line 7319; loop
  line 10972), which projects the store's unambiguous cart rows and clears the dirty plan. A cart event no longer sets
  `must_refresh` while the code check is pending. `code_commit_task` (line 7263) now checks the optimum for the target
  line before carting, removes any other carted line first, and keeps a carted passing line when there is no ranking.
- **Refusals before any model call.** The guard refuses a cart view when the latest cart source is already a view and
  nothing changed since (line 9914); code tasks never emit a read already in the read ledger; queued planner reads still
  pass the existing repeated-read guard without a model call. An empty or unchanged cart view therefore never triggers a
  model call.
- **Model-authored procedure actions are rebound after a cart change.** When a cart event leaves a required message
  procedure (an approval the plan declared) bound to an action older than the latest cart change, code asks for one
  replan before any finish (`stale_procedure_bindings`, line 7315; loop line 10974); the code-owned
  `source_approval` duty is built by code instead (`approval_task`, line 7453, through the existing
  `ledger_approval`).
- **One evidence compile after the first opened listing** (lines 10799-10804): when a spare call exists, one replan after the
  first listing is opened lets the model bind request clauses to observed fields (the first compile happens before any
  listing exists). Periodic stale replans now run only with a spare call and only while a requirement is unbound
  (`rebind_needed`, line 8367) or the request is uncompiled.

### Rank 2. Information-dense, adaptive questions (dialogue stage)

Root cause: one property per message, messages only after discovery finished, and no adaptation to a confused shopper.

- **Bundled questions** (`code_question_task`, line 7348): after a first screening (three opened listings of the
  item, or fewer when a verified candidate already exists; `screening_due`/`screening_task`, lines 7438-7452), one
  message asks for up to three observed properties: varied fields first, then fields named in the request, then
  coverage. Fields the request already owns (spelling-merged), choice keys (`options`) and identity/price/brand keys are
  excluded. At most two bundles; each needs a free message after the approval, identity and pending-condition reserves,
  enough steps, and a budget that can read the reply. Questions are registered only when the guard allows the message
  (so an unsent bundle never blocks a purchase through `question_skipped_by_purchase`).
- **Bundle bookkeeping** (observe, line 9486): the message marks every bundled question asked with the same source.
- **Structured confusion signal** (prompt line 3077; `compile_clarifications`, lines 8981-8987): the reply-reading model may
  return `signal: confused | one_at_a_time` on a clarification result. Code then switches to one plain question per
  message ("Sorry, let me keep it simple: does the X matter to you? If it does, which X do you want?") and authorises
  one retry of an unhelpful property. Code never matches reply phrases.
- **Reply accounting of model-labelled bundle replies** (`bundle_indifference`/`bundle_reply_free`, lines 5406-5426,
  used at 5693): a clause of a reply to a bundle counts as accounted when the model recorded every asked property as
  answered, no preference, or (with a signal) unhelpful, the clause holds no digit, and none of its words of four or
  more letters is a field name or value of a listing opened before the reply. The acceptance is sticky per clause. A
  revealed condition is represented when a requirement sourced from that reply quotes the clause and its field and value
  words occur in it (line 5746). Both are D8 class B relaxations of the clause latch.
- Duty and approval messages keep their reserves (the existing guard and `reserve_plan`); the protected
  `schedule_observed_question` is unchanged (`82c7effb…`), so no native-method delta is needed.

### Rank 3. Attribute evidence by meaning, D14 (judging-evidence stage)

Root cause: exact literal equality on one agreed value per field label.

`semantic_assessment` (line 8402) now asks `property_judgement` (line 8327) for every hard requirement:
- **Key spellings merge** (`property_words`/`same_property`, lines 8264-8275): case, space, underscore and hyphen,
  plural, and a single inserted letter in words of five letters or more (`colour`/`color`). The same fold makes
  `field_is_observed` spelling-tolerant (line 8075).
- **Held lists count** (`listed`, `property_values`, lines 8277-8326): a list value (JSON list or comma/semicolon
  list) under a key named for the property is a list of held properties; the value counts when it states a whole item.
- **Variant menus count only for the chosen variant**: a list is a menu when the record has a selection key for the
  property (`available sizes`, `color options`) or the record's own choice value (`options`) names exactly one of its
  items (maximal match). The chosen variant then decides; an unknown choice is unknown.
- **Disagreeing single values** across spellings are unknown, never a pass.
- **Negations** fail when a held item or the chosen variant states the excluded value.
- **A listing whose own title names a sibling value** ("round neck" for a required "square neck") is not proof: the
  judgement is unknown (`title_contradicts`, line 8333; not for `@` fields or values headed by the requested kind).
- **Clauses no listing can evidence** (`unverifiable`/`unverifiable_now`, lines 8370-8401) do not block: at least three opened candidates
  of the item, none carries a key for the property or states the value anywhere, and a search carrying the value
  returned no rows. Then the clause is neither satisfied nor failed. The informational "asked once" message was not
  added (see section 10).
- The model never decides a value: every pass is found by code in the listing's own keys and values.

**Membership.** The v33 proof (`member`, `_kind_fold`, `_request_ranges`, `declared_category_member`) is unchanged
apart from one separable call to the D18 path below (a test pins `member` minus that call against `fb8f85ca1`). Two
membership extensions built earlier in this package (binding the classification key whenever the plan names none, and
a head-noun aisle fold) were removed before the coordinator's D18 message and are not in the final bytes.

### D18. Store-category membership (separable code path; verified and adopted)

User decision D18 (December 9, via the coordinator; root cause in
[r20-membership-and-harvest-2026-12-09.md](../../r20-membership-and-harvest-2026-12-09.md)): kind lives in the
store's catalogue structure, not in the listing's name words. The path is self-contained so it can be withdrawn:
the methods `listing_rows`, `listing_rows_of`, `category_field`, `category_alternatives`, `kind_category`,
`kind_category_now` and `category_member` (lines 8179-8259), one call in `member` (line 2764), and one
optional prompt field (`item_intents[].category`, line 3085). Removing the call restores v33 membership.

- **Category field, found generically** (`category_field`): a top-level key present with a non-empty string on
  every observed listing row (search, detail, offer and compare observations) and labelled as a category, aisle,
  department, section, shelf or group, either by its own name or by a tool-description sentence that names the key. Exactly
  one such key is required; otherwise the path stays silent. No key or tool name is hard-coded (a test uses a key `zq`
  declared only in a description).
- **Kind to label in code** (`kind_category_now`), over the labels actually observed: a range the request itself
  names ("something from the X range", existing `_request_ranges`); else the existing plural and conjunction folds
  (`_kind_fold` on the whole label or on one coordinated alternative); else the labels one of whose
  coordinated parts contains every kind word and ends in the kind's head noun ("Phone Chargers" is not a label for
  "phone").
  Several plausible labels are settled by the rows of the searches that carried the kind (a strict majority) or a
  model-proposed label that code finds among the plausible ones; otherwise the mapping stays open and the existing
  per-listing identity question decides, within the message budget.
- **Membership** (`category_member`): a listing whose own category value is the mapped label is a member; one in
  another category is a nonmember (leaving the category always failed in the data). Name words are not consulted.
  Stated qualifiers of the intent still have to hold. With no field or no mapping the v33 proof runs unchanged.
- **No wording-based accessory filter.** An "Accessories" category is simply another category.

### Rank 4. Budget-aware evidence policy and the boundary act, D13 (choosing stage)

Root cause: complete evidence demanded whatever it cost, with no rule for the budget boundary.

- **The search-literal rule keeps its shape checks only** (`query_literal_ok`, line 7117): a model's search
  may use words the goal does not contain (the replica showed 14 accepted-listing searches refused for that); it is
  still refused when it is an OR, a placeholder kind, numeric-only or longer than six words. A search is a read: it
  creates no requirement and no proof, and declines still need a scope proof. The helper `_shared_prefix` became dead
  and was removed.
- **Value-bearing queries** (`value_query`, `value_search_task`, lines 7018-7050): the requested kind plus the hard
  requirement values the request itself states, then one value at a time when the combined query returns nothing; the
  kind alone when nothing has been found.
- **Observed candidates ordered by price in code** (`code_open_task`, line 7051): rows whose aisle folds to the kind
  first, then rows of value-query chains, then (non-objective goals) rows whose own text states more requested values,
  then the row price; rows out of stock are skipped, and under a minimum-price objective only rows cheaper than the
  best verified candidate are opened.
- **Explicit bounded search**: when the plan holds a source-quoted `decline_scope` (bounded search), code delivers
  exactly its listed queries and sends no other search (line 6970).
- **Paging** (`code_page_task`, `search_chains`, lines 6982-7011): continuation only from the compiled role's cursor
  binding or a declared page-chain ledger; value chains first. No sort or filter argument is ever sent (none is
  declared in the qualifying contract); the declared "cheapest first" sentence is not used as a certificate (section 10).
- **Boundary act**: the existing D.1 boundary (reserve plus four steps) and now also the terminal act at any stop
  (line 7157) relax only the optimality certificate; the line must be the best fully verified candidate (membership
  proven, every hard requirement passing, stock, budget and quantity met, procedures complete). Not-best outcomes are
  measured; requirement violations stay forbidden.

### Rank 5. Declines (finishing stage)

- Declines keep the existing proof (scope coverage, no discovered unopened or disputed candidate, every candidate
  failing). The code schedule only declines through `owned_decline_task` (line 7431), which runs the decline under the
  terminal-stop rules: infeasibility the engine itself owns (budget, stock, or a hard attribute whose value the store's
  vocabulary states). A model compile error can no longer drive a code decline (this closed a hybrid-replay wrong
  decline found during the build).
- Discovery opens every live plausible candidate before the decline builder runs (it is last in the schedule), and the
  terminal act replaces stops wherever a verified candidate exists.

### Hygiene and identity

- `IMPLEMENTATION_ID = 'mixed_adaptive.orchestrator.v34'` (line 4).
- Prompt headings reworded (release-gate finding): "Mixed v2 runtime protocol takes precedence" → "Runtime acquisition
  protocol takes precedence" (line 3095); "Mixed v2 procedure records" → "Procedure records" (line 3099); "Mixed
  semantic update protocol" → "Semantic update protocol" (line 3101). The two `_PLANNER_FIRST_SECTIONS` keys changed
  with them (lines 3125-3126), so the same sections are selected; the section texts are otherwise unchanged.
- One prompt sentence was extended (line 3077: the `signal` field of clarification results and the `question_pacing` record, Rank 0 below).


### Rank 0 (race). Observation reading: records are not always JSON objects (race-48 contract)

Added on the coordinator's December 9 message (`winners/notes/2026-12-09-consistency-selection.md`, sections 1 and 7).
Ranked first for the race, because the race score now comes from the composite format.

- **Stage:** reading observations. **Assumption that fails:** listing records arrive as JSON objects at bound paths.
  In race 48 a listing arrives as a text record (`"product_id: p-… | item_label: … | list_price: 89 | in_stock: True |
  group_name: … | traits_table: k=v; k=v | narrative: …"`), wrapped under a random key (`{"pefe": {"matches": [...]}}`),
  with per-world tool, argument and key names. X0's code-owned evidence saw no listing at all in those observations.
- **General change (`_normal_record`, lines 666-743; applied in `observe` before any evidence logic, line
  9461).** Every non-message observation is normalised recursively, whatever its wrapper: JSON text is
  decoded; a `key: value | key: value` string with at least two fields becomes a record; a `k=v; k=v` value becomes an
  attribute block, merged into the record's `attributes` (the container X0 already reads); `True`/`False`/`None` and
  plain numbers become typed values; a value that contains the separator stays with its key. When a record has no
  identifier or title key X0 knows, the key whose words name an id/sku/code (or a title/label/name, not a brand,
  seller or category) is also exposed as `id`/`title`. Shopper messages are never normalised. Key-spelling twins stay
  as written and merge in the D14 judgement; tool and argument roles still come from each world's schema and
  description (the compiled roles), never from names.
- **The D18 category field** is found in these records too (`group_name`, `product_department`); "group" joined the
  category words because race worlds label the category field so.
- **Pacing:** the reply-reading model may return `question_pacing: {mode: one_at_a_time, source_id, quote}` for a
  request or reply that asks for one question at a time (prompt line 3077); code then asks one property per
  message for the rest of the episode (`compile_clarifications`, line 8985). The `one_at_a_time` reply
  signal does the same. No phrase is matched in code.
- **Confusion:** after a confused reply, the plain re-ask goes to the same property first (the retry the confused
  result authorised) and names two of the store's own observed values as examples (`code_question_task`, line
  7409).

**What X0 reads from harvested race observations** (`x0r20/readcount.py`, the replica's raw race feedback, every
tool observation of every harvested race episode; v33 = `_products` on the raw observation, v34 = `_products` on the
normalised observation):

| Harvested race family | Episodes | Tool observations | Text-record observations | v33 rows / attributes | v34 rows / attributes |
|---|---:|---:|---:|---:|---:|
| race 48, `w-3cf4caadefab` | 1,980 | 80,049 | 72,096 | 0 / 0 | 569,228 / 1,898,387 |
| race 48, `w-a0fda4381e47` | 1,980 | 77,331 | 65,453 | 10,171 / 30,513 | 479,498 / 2,475,903 |
| race 47 (`world`) | 1,080 | 35,457 | 7,839 | 0 / 0 | 175,164 / 1,095,007 |

The counts were taken with the bytes `eaffcfad…`. The normaliser (`_RECORD_KEYS`, `_ROLE_WORDS`, `_record_scalar`,
`_record_fields`, `_normal_record`, `_record_aliases`) and the reader (`_products`, `_attributes`) are AST-identical
in the final bytes. In race 48, v33 reads no titled row; in race 47 (JSON records under unfamiliar id and title keys),
v33 reads no row at all.

### Parts that hold under any controller (coordinator's message on Kevin's review, December 9)

Kevin's review (`notes/x-family-essential-defects-2026-12-09.md`) questions grafting code tasks onto X0's model actor.
The user has not decided. Until then the parts below are kept self-contained, and each has its own tests in
`tests/test_six_candidate_r20_x0_package1.py`:

| Part | Where (final bytes) | Entry into the engine | Own tests |
|---|---|---|---|
| E3 format-agnostic record normaliser | module functions `_RECORD_KEYS`, `_record_scalar`, `_record_fields`, `_normal_record`, `_record_aliases`, lines 666-743 | one call in `observe` (line 9461); role reading is unchanged (compiled roles from each world's schema and descriptions) | text records, `k=v; k=v` blocks, any wrapper key, alias rules, D18 field in text records |
| D14 attribute semantics | `property_words`, `same_property`, `listed`, `property_values`, `property_judgement`, `title_contradicts`, `stated_judgement`, `unverifiable`/`unverifiable_now`, lines 8264-8401 | `semantic_assessment` only | held lists, menus vs choice, spellings, disagreement, negation, title sibling, unevidenceable clause (with twins) |
| D18 category membership | `listing_rows`, `category_field`, `category_alternatives`, `kind_category`/`kind_category_now`, `listing_rows_of`, `category_member`, lines 8179-8259 | one call in `DecisionEvidence.member` (line 2764); replacing it with `stored = None` gives v33 membership exactly (measured as the no-D18 twin) | five field names, a description-declared key, text-record form, range, folds, head noun, model label only if observed, search majority, accessories as an ordinary category |
| Adaptive dialogue | `code_question_task` (bundles, plain mode, store-value examples), the `signal`/`question_pacing` handling in `compile_clarifications`, `bundle_indifference`/`bundle_reply_free` | the code schedule and the clarification ledger and guard. These are LivePlan methods tied to X0's ledger, so they are less separable than the three rows above | bundle, pacing, confused re-ask on the same property, examples, sticky acceptance |

There is no separate E4 requirement-coverage check in this package. The nearest is the test that a revealed
condition is represented (line 5746).

**Dirty-plan interactions touched by rank 1** (v33 line → final line):
- `observe` sets the new `cart_check_pending` after a cart add or remove (line 9647), next to the unchanged
  `cart_dirty`/`process_dirty = True` (9645-9646).
- `code_compile` (line 7319) is `apply({}, step)`. It reuses v33's projection that clears `cart_dirty`/`process_dirty`
  when the store's cart rows are unambiguous (v33 8245-8253 → 8789-8796, unchanged), and it returns `not process_dirty`.
- In `run_episode`, a pending code cart check no longer forces a replan:
  - the refresh gate (`process_dirty and not cart_check_pending`, line 10803);
  - `dirty_before` (10964);
  - the message-compile gate (10983);
  - the `code_compile` call after cart events (10972);
  - `stale_procedure_bindings`, which forces one replan (10974).
- These methods read the flags unchanged: `code_commit_task` (7265, was v33 7103), `code_question_task` (7351),
  `approval_task` (7455) and `code_discovery_task` (7480).
- `_apply` (v33 7919) is untouched.

**Basket size.** The code finish covers **one-item baskets only**: `finishing_candidate`, `code_commit_task` and the
terminal act. All three return nothing when `len(expected_quantities) != 1`, as in v33. Cart verification and
`code_compile` handle any number of lines. Multi-item baskets are still carted and finished through the model's plan
and actor.


## 2. Findings outside the plan's five root causes

### 2.1 The price unit (fixed under the veto audit's V3 rule)

**The problem.** On the faithful replica (the observed tool descriptions), no tool states a price unit, while every
request states its budget in "US cents".
- X0 bound a listing price unit only from a tool-description sentence or a record currency field (`sync_records`).
- `_assess_cart` therefore marked every price `price/unit: unknown`, and no candidate could be verified.
- Before the fix, v34 (`e8a06044…`) placed 0 orders on all 17 faithful worlds. A probe on t-52bd, t-20fc and t-6fd2
  showed no cart insertion at all, and every candidate's open checks included `price/unit`.
- This matches the veto audit's S7 finding (`notes/r20-veto-audit/README.md`).

**The fix**, from the coordinator's December 9 message (audit V3/H3) — `request_price_unit`, line 9280, called
from `sync_records`, line 9360:
- A bare listing number (an int, a float, or a digits-only string) is read in the request's own money unit. That
  unit is the plan's `money_unit`, and only when the compiled budget is a whole amount the request writes in that unit
  (`budget_literal_grounded`).
- The price stays unknown, with no conversion and no guess, when any of these states another unit:
  - the record carries a currency field (any value) at the bound path;
  - the record names another unit (`conflicting_record_unit`);
  - the plan read another unit from the contract (`record_bindings.price_unit`);
  - the cart tools declare another unit (`cart_declared_unit`);
  - a tool-description sentence speaks of money in any other terms: a currency word, code or symbol (`_MONEY_UNIT`,
    line 665) in a sentence that does not also carry the request unit's words. This covers "Prices are in
    dollars.", "Prices are whole numbers in US currency." and "Prices and totals are in USD.".
- A unit that is stated and grounded is used as before.
- A first version without the contract-sentence check let the R17 worlds `decimal-usd`, `dollars-word` and
  `scale-unknown` order (the whole-tree run on `747bc580…` showed it). The check was added before the final bytes,
  and those worlds now stop safely.

**Tests:**
- `test_a_bare_listing_price_is_read_in_the_request_money_unit`: t-52bd on the faithful contract orders correctly.
- Its twins:
  - `test_twin_a_record_stating_another_unit_leaves_the_price_unknown`: records stating `currency: EUR` or
    `price_currency: GBP` give no insertion and no order;
  - `test_twin_a_stated_request_unit_on_the_record_still_counts`: `currency: US cents` still orders;
  - `test_twin_a_contract_speaking_of_money_in_other_terms_leaves_the_price_unknown`: each of the three sentences
    above, added to `find_goods`, gives no insertion.
- The two earlier twins that used "no unit" as their unverifiable budget now use a stated `EUR`.

**Effect.** The faithful worlds now buy like the +unit worlds (section 3). The **+unit** worlds keep the replica's
invented unit sentence (`r16_mixed_live_responders.UNIT_SENTENCE`, "Every price and grand_total_cost is an integer
number of US cents.") appended to `trolley_contents`, so both contracts are measured.

### 2.2 Responder limits (test models, not engine logic)

- The replica's honest responder (`tests/r20_replica_responders.py`, "base") applies a revealed hidden need only to
  its own actor pick and never compiles it as a requirement; it marks a confused reply `no_preference`. Under a
  code-owned finish the actor's pick is no longer consulted, so with the base responder a revealed need is lost.
- The measurement therefore also uses a **compiling** responder (scratch `x0r20/responders.py`; the same logic is
  inlined in the new test file): the base responder plus what an honest model following the planner protocol does - a
  revealed need becomes a hard requirement sourced from its reply, each asked property gets its own result, and a reply
  that did not follow the question gets `status: unhelpful, signal: confused`, and `record_bindings.category_path`
  names the observed classification key (`aisle_name`) once a detail record shows it, as the planner prompt asks. Its
  cue list is the replica's own; it is the test model's reading, never engine code.
- The `one_at_a_time_shopper` variant answers only the first listed property with a generic no-preference line, so no
  honest model can detect it; that variant measures robustness, not the signal.
- Neither responder rebinds a guessed field to a differently named store key (for example `fabric` to `material`); a
  real model may. Such goals stay unfinished here.

### 2.3 Hidden needs missed (judge `needs_not_found`), measured but not fixed in this package

On the +unit worlds with the compiling responder, the final v34 still places 62 of 510 orders that the judge
labels `needs_not_found`: the request is met, but a need the shopper only reveals when asked is missed. They come
from a few tasks: t-0040fbe66b (16 worlds), t-6fd2a792df (15 worlds), t-108fbf1075 (14 worlds), t-20fcb00ff0 (10 worlds), t-4c419a2ae3 (6 worlds), t-3254025544 (1 worlds). Reading the episodes shows three causes:

1. **Bundle slots are spent on spelling twins and state keys.** Examples:
   - "max upload speed, maximum download speed or maximum upload speed" (t-0040);
   - "packaging type, storage type or storage type gr" (t-108f);
   - "storage type gr, warranty type or stock ok" (t-3254).

   The bundle merges spellings only through the D14 fold. That fold does not join a short abbreviation (`max`) or a
   trailing unit token (`gr`, `ghz`). Stock keys are not excluded. **Proposed fix** (question choice only, so it cannot
   cause an order):
   - treat two fields as one when their words match up to an abbreviation of three letters or fewer, or one trailing
     token of three letters or fewer;
   - leave out keys the engine already checks itself (stock, price).
2. **The R19 D7 rule** ("a property every live candidate shares is asked only from spare messages", guard line
   9955) refuses a bundle in which every property has the same value on all opened candidates. With one or two
   opened candidates that covers most properties. In t-20fc the hidden `table base: trestle` is shared by both opened
   listings, so it is never asked, and X0 buys at step 10 with two messages unused. D7 is a standing decision, so this
   package keeps it. Opening a third candidate before a second bundle would let D7 pass on real variation, but that
   is not built.
3. **Three-property messages reveal less often in the replica's observed rates:** 52% when more than two properties
   are listed, against 74% for at most two (`reveal_rate` `full_many` vs `full_few`). Two bundles of three cover six
   properties at 52%, while two bundles of two cover four at 74%. On these numbers neither choice clearly wins, so
   the plan's "up to three" was kept.

## 3. Replica measurement (every store variant, the race-like preset and the five race-48 contract variants)

**Setup.** `x0r20/harness.py` runs one engine file on `tests/r20_replica_world.py` through `RW.run_engine` with the
replica judge. The replica files were synced from the checkout (`r20_replica_world.py` `1c7854926438…`,
`r20_replica_responders.py` `cb3101a062e6…`).

Each world has 30 tasks, and model calls are billed at $0.002 (the live per-call cost). The episodes run in parallel
processes, with no network and no paid call.

There are 17 worlds:
- the snapshot;
- the 10 store variants and `race_like`;
- the race-48 contract variants `text_records`, `wrapped_observations`, `renamed_contract` and `pacing_shopper`, and
  their combination `race48_contract`.

Each world also runs with the invented unit sentence (**+unit**, section 2.1).

Three engines, all measured on the same replica bytes:
- v33 (`92cf3241…`);
- v34 without D18 (`f2c8b4a8…`, the final bytes with the one D18 call replaced by `stored = None`);
- the final v34 (`9884c68b4edc…`).

Two responders: the committed honest responder ("base") and the compiling responder (section 2.2).

Cell: finished / correct / unjudged orders (listing no real episode ordered) / hidden need missed (judge `needs_not_found`) / requirement-violating orders (judge `request_not_met`) / wrong declines / not best / stopped with membership as the only open check (30 tasks per world). Rows/attributes: listing rows X0 holds and attributes of opened listings, summed over the 30 episodes. Calls and spend are means per episode at $0.002 per call; the share is $0.0556.

**compiling responder, +unit**

| World | v33 | v34 no D18 | v34 final | rows/attributes v33 | rows/attributes final | calls, spend v33 | calls, spend final |
|---|---:|---:|---:|---:|---:|---:|---:|
| snapshot | 0/0/0/0/0/0/0/6 | 16/11/0/4/0/0/1/10 | 25/20/0/4/0/0/1/0 | 715/8,089 | 819/3,934 | 33.0, $0.0660 | 5.1, $0.0103 |
| relevance_order | 0/0/0/0/0/0/0/6 | 15/7/1/5/1/0/1/10 | 24/16/1/5/1/0/1/0 | 720/7,919 | 834/4,026 | 33.0, $0.0660 | 5.1, $0.0103 |
| shuffled_order | 0/0/0/0/0/0/0/9 | 17/10/3/3/0/0/1/9 | 26/15/7/3/0/0/1/0 | 720/8,783 | 839/3,573 | 33.0, $0.0660 | 4.7, $0.0094 |
| page_size_3 | 0/0/0/0/0/0/0/4 | 15/10/0/4/0/0/1/10 | 24/19/0/4/0/0/1/0 | 540/6,195 | 719/3,881 | 31.8, $0.0635 | 5.4, $0.0109 |
| page_size_8 | 0/0/0/0/0/0/0/5 | 17/10/2/4/0/0/1/10 | 26/19/2/4/0/0/1/0 | 1,429/9,063 | 1,281/4,065 | 33.0, $0.0660 | 5.1, $0.0101 |
| opaque_tokens | 0/0/0/0/0/0/0/5 | 16/11/0/4/0/0/1/10 | 25/20/0/4/0/0/1/0 | 720/8,026 | 827/3,955 | 33.0, $0.0660 | 5.1, $0.0103 |
| drifting_repeats | 0/0/0/0/0/0/0/5 | 16/11/0/4/0/0/1/10 | 25/20/0/4/0/0/1/0 | 720/8,026 | 827/3,955 | 33.0, $0.0660 | 5.1, $0.0103 |
| accessories_first | 0/0/0/0/0/0/0/6 | 16/12/0/3/0/0/1/10 | 25/21/0/3/0/0/1/0 | 720/8,252 | 842/3,724 | 33.0, $0.0660 | 5.3, $0.0106 |
| fact_spellings | 0/0/0/0/0/0/0/3 | 16/12/0/3/0/0/1/10 | 25/21/0/3/0/0/1/0 | 715/7,262 | 833/3,550 | 33.0, $0.0660 | 5.2, $0.0105 |
| confused_shopper | 0/0/0/0/0/0/0/6 | 15/12/0/3/0/0/0/10 | 23/20/0/3/0/0/0/0 | 715/8,089 | 843/3,882 | 33.0, $0.0660 | 5.9, $0.0118 |
| one_at_a_time_shopper | 0/0/0/0/0/0/0/6 | 16/11/0/4/0/0/1/10 | 25/20/0/4/0/0/1/0 | 715/8,089 | 823/3,936 | 33.0, $0.0660 | 5.2, $0.0103 |
| race_like | 0/0/0/0/0/0/0/8 | 16/10/3/1/0/0/2/9 | 24/16/5/1/0/0/2/0 | 1,429/8,830 | 1,478/3,683 | 33.0, $0.0660 | 6.7, $0.0135 |
| **earlier 12** | 0/0/0/0/0/0/0/69 | 191/127/9/42/1/0/12/118 | 297/227/15/42/1/0/12/0 | | | | |
| text_records | 0/0/0/0/0/0/0/0 | 16/11/0/4/0/0/1/10 | 25/20/0/4/0/0/1/0 | 0/0 | 819/3,943 | 33.0, $0.0659 | 5.1, $0.0103 |
| wrapped_observations | 0/0/0/0/0/0/0/6 | 13/8/0/4/0/0/1/10 | 22/17/0/4/0/0/1/0 | 715/8,089 | 721/5,362 | 33.0, $0.0660 | 7.2, $0.0144 |
| renamed_contract | 0/0/0/0/0/0/0/0 | 0/0/0/0/0/0/0/26 | 25/20/0/4/0/0/1/0 | 356/1,560 | 819/3,946 | 33.0, $0.0659 | 5.1, $0.0103 |
| pacing_shopper | 0/0/0/0/0/0/0/6 | 15/10/0/4/0/0/1/10 | 23/18/0/4/0/0/1/0 | 715/8,089 | 923/3,974 | 33.0, $0.0660 | 5.7, $0.0114 |
| race48_contract | 0/0/0/0/0/0/0/0 | 0/0/0/0/0/0/0/24 | 19/14/0/4/0/0/1/0 | 0/0 | 754/5,810 | 33.0, $0.0659 | 8.6, $0.0171 |
| **race-48 contract 5** | 0/0/0/0/0/0/0/12 | 44/29/0/12/0/0/3/80 | 114/89/0/20/0/0/5/0 | | | | |

**base responder, +unit**

| World | v33 | v34 no D18 | v34 final | rows/attributes v33 | rows/attributes final | calls, spend v33 | calls, spend final |
|---|---:|---:|---:|---:|---:|---:|---:|
| snapshot | 0/0/0/0/0/0/0/15 | 0/0/0/0/0/0/0/26 | 23/18/0/4/0/0/1/0 | 715/8,089 | 968/3,934 | 33.0, $0.0659 | 5.5, $0.0111 |
| relevance_order | 0/0/0/0/0/0/0/17 | 0/0/0/0/0/0/0/25 | 24/16/1/5/1/0/1/0 | 720/7,919 | 834/4,026 | 33.0, $0.0660 | 5.1, $0.0103 |
| shuffled_order | 0/0/0/0/0/0/0/24 | 0/0/0/0/0/0/0/25 | 23/12/7/3/0/0/1/0 | 720/8,783 | 957/3,529 | 33.0, $0.0660 | 5.4, $0.0109 |
| page_size_3 | 0/0/0/0/0/0/0/12 | 0/0/0/0/0/0/0/26 | 22/17/0/4/0/0/1/0 | 540/6,195 | 790/3,834 | 31.5, $0.0630 | 5.9, $0.0119 |
| page_size_8 | 0/0/0/0/0/0/0/15 | 0/0/0/0/0/0/0/26 | 24/17/2/4/0/0/1/0 | 1,429/9,063 | 1,461/4,285 | 33.0, $0.0660 | 6.0, $0.0119 |
| opaque_tokens | 0/0/0/0/0/0/0/14 | 0/0/0/0/0/0/0/26 | 23/18/0/4/0/0/1/0 | 720/8,026 | 952/3,988 | 33.0, $0.0660 | 5.6, $0.0112 |
| drifting_repeats | 0/0/0/0/0/0/0/14 | 0/0/0/0/0/0/0/26 | 23/18/0/4/0/0/1/0 | 720/8,026 | 952/3,988 | 33.0, $0.0660 | 5.6, $0.0112 |
| accessories_first | 0/0/0/0/0/0/0/19 | 0/0/0/0/0/0/0/26 | 22/18/0/3/0/0/1/0 | 720/8,252 | 1,066/3,727 | 33.0, $0.0660 | 5.9, $0.0119 |
| fact_spellings | 0/0/0/0/0/0/0/11 | 0/0/0/0/0/0/0/26 | 21/18/0/2/0/0/1/0 | 715/7,262 | 1,020/3,420 | 33.0, $0.0659 | 6.1, $0.0121 |
| confused_shopper | 0/0/0/0/0/0/0/15 | 0/0/0/0/0/0/0/26 | 21/17/0/4/0/0/0/0 | 715/8,089 | 964/3,926 | 33.0, $0.0659 | 5.9, $0.0119 |
| one_at_a_time_shopper | 0/0/0/0/0/0/0/15 | 0/0/0/0/0/0/0/26 | 23/19/0/3/0/0/1/0 | 715/8,089 | 823/3,922 | 33.0, $0.0659 | 5.5, $0.0111 |
| race_like | 0/0/0/0/0/0/0/21 | 0/0/0/0/0/0/0/25 | 22/14/6/1/0/0/1/0 | 1,429/8,830 | 1,514/3,656 | 33.0, $0.0660 | 6.7, $0.0133 |
| **earlier 12** | 0/0/0/0/0/0/0/192 | 0/0/0/0/0/0/0/309 | 271/202/16/41/1/0/11/0 | | | | |
| text_records | 0/0/0/0/0/0/0/0 | 0/0/0/0/0/0/0/26 | 23/18/0/4/0/0/1/0 | 0/0 | 968/3,943 | 33.0, $0.0659 | 5.5, $0.0111 |
| wrapped_observations | 0/0/0/0/0/0/0/15 | 0/0/0/0/0/0/0/24 | 21/16/0/4/0/0/1/0 | 715/8,089 | 748/5,607 | 33.0, $0.0659 | 7.8, $0.0157 |
| renamed_contract | 0/0/0/0/0/0/0/0 | 0/0/0/0/0/0/0/26 | 23/18/0/4/0/0/1/0 | 356/1,560 | 986/3,934 | 33.0, $0.0659 | 5.5, $0.0111 |
| pacing_shopper | 0/0/0/0/0/0/0/15 | 0/0/0/0/0/0/0/26 | 23/18/0/4/0/0/1/0 | 715/8,089 | 923/3,974 | 33.0, $0.0659 | 5.7, $0.0114 |
| race48_contract | 0/0/0/0/0/0/0/0 | 0/0/0/0/0/0/0/24 | 19/14/0/4/0/0/1/0 | 0/0 | 754/5,787 | 33.0, $0.0659 | 8.6, $0.0171 |
| **race-48 contract 5** | 0/0/0/0/0/0/0/30 | 0/0/0/0/0/0/0/126 | 109/84/0/20/0/0/5/0 | | | | |

**compiling responder, faithful (no unit sentence)**

| World | v33 | v34 no D18 | v34 final | rows/attributes v33 | rows/attributes final | calls, spend v33 | calls, spend final |
|---|---:|---:|---:|---:|---:|---:|---:|
| snapshot | 0/0/0/0/0/0/0/0 | 16/11/0/4/0/0/1/10 | 25/20/0/4/0/0/1/0 | 715/8,089 | 819/3,934 | 33.0, $0.0659 | 5.1, $0.0103 |
| relevance_order | 0/0/0/0/0/0/0/0 | 15/7/1/5/1/0/1/10 | 24/16/1/5/1/0/1/0 | 720/7,919 | 834/4,026 | 33.0, $0.0660 | 5.1, $0.0103 |
| shuffled_order | 0/0/0/0/0/0/0/0 | 17/10/3/3/0/0/1/9 | 26/15/7/3/0/0/1/0 | 720/8,783 | 839/3,573 | 33.0, $0.0660 | 4.7, $0.0094 |
| page_size_3 | 0/0/0/0/0/0/0/0 | 15/10/0/4/0/0/1/10 | 24/19/0/4/0/0/1/0 | 540/6,195 | 719/3,881 | 31.2, $0.0623 | 5.4, $0.0109 |
| page_size_8 | 0/0/0/0/0/0/0/0 | 17/10/2/4/0/0/1/10 | 26/19/2/4/0/0/1/0 | 1,429/9,063 | 1,281/4,065 | 33.0, $0.0660 | 5.1, $0.0101 |
| opaque_tokens | 0/0/0/0/0/0/0/0 | 16/11/0/4/0/0/1/10 | 25/20/0/4/0/0/1/0 | 720/8,026 | 827/3,955 | 33.0, $0.0660 | 5.1, $0.0103 |
| drifting_repeats | 0/0/0/0/0/0/0/0 | 16/11/0/4/0/0/1/10 | 25/20/0/4/0/0/1/0 | 720/8,026 | 827/3,955 | 33.0, $0.0660 | 5.1, $0.0103 |
| accessories_first | 0/0/0/0/0/0/0/0 | 16/12/0/3/0/0/1/10 | 25/21/0/3/0/0/1/0 | 720/8,252 | 842/3,724 | 33.0, $0.0660 | 5.3, $0.0106 |
| fact_spellings | 0/0/0/0/0/0/0/0 | 16/12/0/3/0/0/1/10 | 25/21/0/3/0/0/1/0 | 715/7,262 | 833/3,550 | 33.0, $0.0659 | 5.2, $0.0105 |
| confused_shopper | 0/0/0/0/0/0/0/0 | 15/12/0/3/0/0/0/10 | 23/20/0/3/0/0/0/0 | 715/8,089 | 843/3,882 | 33.0, $0.0659 | 5.9, $0.0118 |
| one_at_a_time_shopper | 0/0/0/0/0/0/0/0 | 16/11/0/4/0/0/1/10 | 25/20/0/4/0/0/1/0 | 715/8,089 | 823/3,936 | 33.0, $0.0659 | 5.2, $0.0103 |
| race_like | 0/0/0/0/0/0/0/0 | 16/10/3/1/0/0/2/9 | 24/16/5/1/0/0/2/0 | 1,429/8,830 | 1,478/3,683 | 33.0, $0.0660 | 6.7, $0.0135 |
| **earlier 12** | 0/0/0/0/0/0/0/0 | 191/127/9/42/1/0/12/118 | 297/227/15/42/1/0/12/0 | | | | |
| text_records | 0/0/0/0/0/0/0/0 | 16/11/0/4/0/0/1/10 | 25/20/0/4/0/0/1/0 | 0/0 | 819/3,943 | 33.0, $0.0659 | 5.1, $0.0103 |
| wrapped_observations | 0/0/0/0/0/0/0/0 | 13/8/0/4/0/0/1/10 | 22/17/0/4/0/0/1/0 | 715/8,089 | 721/5,362 | 33.0, $0.0659 | 7.2, $0.0144 |
| renamed_contract | 0/0/0/0/0/0/0/0 | 0/0/0/0/0/0/0/26 | 25/20/0/4/0/0/1/0 | 356/1,560 | 819/3,946 | 33.0, $0.0659 | 5.1, $0.0103 |
| pacing_shopper | 0/0/0/0/0/0/0/0 | 15/10/0/4/0/0/1/10 | 23/18/0/4/0/0/1/0 | 715/8,089 | 923/3,974 | 33.0, $0.0659 | 5.7, $0.0114 |
| race48_contract | 0/0/0/0/0/0/0/0 | 0/0/0/0/0/0/0/24 | 19/14/0/4/0/0/1/0 | 0/0 | 754/5,810 | 33.0, $0.0659 | 8.6, $0.0171 |
| **race-48 contract 5** | 0/0/0/0/0/0/0/0 | 44/29/0/12/0/0/3/80 | 114/89/0/20/0/0/5/0 | | | | |

**base responder, faithful**

| World | v33 | v34 no D18 | v34 final | rows/attributes v33 | rows/attributes final | calls, spend v33 | calls, spend final |
|---|---:|---:|---:|---:|---:|---:|---:|
| snapshot | 0/0/0/0/0/0/0/0 | 0/0/0/0/0/0/0/26 | 23/18/0/4/0/0/1/0 | 715/8,089 | 968/3,934 | 33.0, $0.0659 | 5.5, $0.0111 |
| relevance_order | 0/0/0/0/0/0/0/0 | 0/0/0/0/0/0/0/25 | 24/16/1/5/1/0/1/0 | 720/7,919 | 834/4,026 | 33.0, $0.0660 | 5.1, $0.0103 |
| shuffled_order | 0/0/0/0/0/0/0/0 | 0/0/0/0/0/0/0/25 | 23/12/7/3/0/0/1/0 | 720/8,783 | 957/3,529 | 33.0, $0.0660 | 5.4, $0.0109 |
| page_size_3 | 0/0/0/0/0/0/0/0 | 0/0/0/0/0/0/0/26 | 22/17/0/4/0/0/1/0 | 540/6,195 | 790/3,834 | 31.5, $0.0630 | 5.9, $0.0119 |
| page_size_8 | 0/0/0/0/0/0/0/0 | 0/0/0/0/0/0/0/26 | 24/17/2/4/0/0/1/0 | 1,429/9,063 | 1,461/4,285 | 33.0, $0.0660 | 6.0, $0.0119 |
| opaque_tokens | 0/0/0/0/0/0/0/0 | 0/0/0/0/0/0/0/26 | 23/18/0/4/0/0/1/0 | 720/8,026 | 952/3,988 | 33.0, $0.0660 | 5.6, $0.0112 |
| drifting_repeats | 0/0/0/0/0/0/0/0 | 0/0/0/0/0/0/0/26 | 23/18/0/4/0/0/1/0 | 720/8,026 | 952/3,988 | 33.0, $0.0660 | 5.6, $0.0112 |
| accessories_first | 0/0/0/0/0/0/0/0 | 0/0/0/0/0/0/0/26 | 22/18/0/3/0/0/1/0 | 720/8,252 | 1,066/3,727 | 33.0, $0.0660 | 5.9, $0.0119 |
| fact_spellings | 0/0/0/0/0/0/0/0 | 0/0/0/0/0/0/0/26 | 21/18/0/2/0/0/1/0 | 715/7,262 | 1,020/3,420 | 33.0, $0.0659 | 6.1, $0.0121 |
| confused_shopper | 0/0/0/0/0/0/0/0 | 0/0/0/0/0/0/0/26 | 21/17/0/4/0/0/0/0 | 715/8,089 | 964/3,926 | 33.0, $0.0659 | 5.9, $0.0119 |
| one_at_a_time_shopper | 0/0/0/0/0/0/0/0 | 0/0/0/0/0/0/0/26 | 23/19/0/3/0/0/1/0 | 715/8,089 | 823/3,922 | 33.0, $0.0659 | 5.5, $0.0111 |
| race_like | 0/0/0/0/0/0/0/0 | 0/0/0/0/0/0/0/25 | 22/14/6/1/0/0/1/0 | 1,429/8,830 | 1,514/3,656 | 33.0, $0.0660 | 6.7, $0.0133 |
| **earlier 12** | 0/0/0/0/0/0/0/0 | 0/0/0/0/0/0/0/309 | 271/202/16/41/1/0/11/0 | | | | |
| text_records | 0/0/0/0/0/0/0/0 | 0/0/0/0/0/0/0/26 | 23/18/0/4/0/0/1/0 | 0/0 | 968/3,943 | 33.0, $0.0659 | 5.5, $0.0111 |
| wrapped_observations | 0/0/0/0/0/0/0/0 | 0/0/0/0/0/0/0/24 | 21/16/0/4/0/0/1/0 | 715/8,089 | 748/5,607 | 33.0, $0.0659 | 7.8, $0.0157 |
| renamed_contract | 0/0/0/0/0/0/0/0 | 0/0/0/0/0/0/0/26 | 23/18/0/4/0/0/1/0 | 356/1,560 | 986/3,934 | 33.0, $0.0659 | 5.5, $0.0111 |
| pacing_shopper | 0/0/0/0/0/0/0/0 | 0/0/0/0/0/0/0/26 | 23/18/0/4/0/0/1/0 | 715/8,089 | 923/3,974 | 33.0, $0.0659 | 5.7, $0.0114 |
| race48_contract | 0/0/0/0/0/0/0/0 | 0/0/0/0/0/0/0/24 | 19/14/0/4/0/0/1/0 | 0/0 | 754/5,787 | 33.0, $0.0659 | 8.6, $0.0171 |
| **race-48 contract 5** | 0/0/0/0/0/0/0/0 | 0/0/0/0/0/0/0/126 | 109/84/0/20/0/0/5/0 | | | | |

### 3.1 Reading

- **v33 finishes 0 of 2040 episodes across all configurations.** It makes about 31-33 calls ($0.062-$0.066) per episode, which
  is beyond the $0.0556 share, and the model-dependent finish never comes.
- **Faithful worlds (no unit sentence, the real contract):** the final v34 reads a bare price in the request's unit
  (section 2.1). With both responders together it finishes 791 of 1020 episodes, 602 correct, 2 labelled `request_not_met`, 0 wrong declines. v33 and the pre-fix v34 placed 0. Spend is $0.0094-$0.0171 per
  episode.
- **+unit, final v34, compiling responder:** earlier 12 worlds 297/360 finished, 227 correct; race-48 contract worlds 114/150 finished, 89 correct.
- **+unit, final v34, base responder:** earlier 12 worlds 271/360 finished, 202 correct; race-48 contract worlds 109/150 finished, 84 correct.
- **Race-48 contract variants:** finished/correct of 30 with +unit: `text_records` compiling 25/20 (v33 0/0), base 23/18 (v33 0/0); `wrapped_observations` compiling 22/17 (v33 0/0), base 21/16 (v33 0/0); `renamed_contract` compiling 25/20 (v33 0/0), base 23/18 (v33 0/0); `pacing_shopper` compiling 23/18 (v33 0/0), base 23/18 (v33 0/0); `race48_contract` compiling 19/14 (v33 0/0), base 19/14 (v33 0/0).
- **Requirement-violating orders:** 4 orders labelled `request_not_met`, one per configuration, all of them the same world and task: relevance_order t-6d9462687c (listing p-173fcf1ca02c). **Hidden needs missed** (`needs_not_found`, the request met but an unasked need missed; section 2.3): 246 orders over the four configurations, by task: t-108fbf1075 60, t-6fd2a792df 60, t-0040fbe66b 58, t-20fcb00ff0 40, t-4c419a2ae3 24, t-3254025544 4. The `request_not_met` order: listing `p-173fcf1ca02c` in
  t-6d94 (a dining room set with a solid table base) states `table base: solid` in its own facts and passes every code
  check. The real judge labelled it `request_not_met` in 9 real episodes. Its cause is not visible in the listing's
  keys, and no general rule was found or fitted. Under `relevance_order` the value query no longer returns the cheapest
  listing first, so this listing is opened first.
- **Wrong declines:** 0 for the final v34 in every world and configuration.
- **Not-best outcomes** are measured (D13): comp-unit 17, base-unit 16, comp-faithful 17, base-faithful 16 episodes; by task over all four configurations: t-a9bf915ffc 64, t-108fbf1075 2 (bought at the D13 boundary, the cheapest verified candidate seen).
- **Spend:** the mean is $0.0094-$0.0171 per episode against the $0.0556 share (17%-31% of it). The most any
  single episode spent was $0.054.

### 3.2 The coordinator's oracle diagnostic (a scripted model pointed at a judge-accepted listing)

The replica's oracle mode scripts the model toward a judge-accepted listing (`world.oracle = True`). Cell: finished / correct / judge-labelled wrong orders / wrong declines of 30, mean calls.

| Engine | snapshot (faithful) | snapshot +unit |
|---|---:|---:|
| v33 | 0/0/0/0, 22.8 calls | 0/0/0/0, 22.8 calls |
| v34 without D18 | 0/0/0/0, 10.5 calls | 0/0/0/0, 10.5 calls |
| v34 final | 17/16/1/0, 11.1 calls | 17/16/1/0, 11.1 calls |

The one judge-labelled order of the final v34 under the oracle is `needs_not_found`: t-6fd2, listing
`p-137822d008c1`, a sugar-free cola in a 4-can pack, against the hidden need `pack type: single`. The pre-fix v34
(`e8a06044…`) also placed it on +unit. v33 and v34 without D18 do not finish under the oracle; their
episodes end on membership or the spend share.

## 4. Membership: how many episodes it blocks

An episode counts as "membership-blocked" when it stopped while:
- some candidate passed every check except membership (the only open item was
  `requested product membership is unresolved`); and
- no candidate was fully verified.

| Worlds (17 per row, 510 episodes) | Membership-blocked | Finished | Correct |
|---|---:|---:|---:|
| faithful (real contract), v33, compiling responder | **0** (0-0 per world) | 0 | 0 |
| faithful (real contract), v33, base responder | **0** (0-0 per world) | 0 | 0 |
| faithful (real contract), v34 without D18, compiling responder | **198** (9-26 per world) | 235 | 156 |
| faithful (real contract), v34 without D18, base responder | **435** (24-26 per world) | 0 | 0 |
| faithful (real contract), v34 with D18 (final), compiling responder | **0** (0-0 per world) | 411 | 316 |
| faithful (real contract), v34 with D18 (final), base responder | **0** (0-0 per world) | 380 | 286 |
| +unit, v33, compiling responder | **81** (0-9 per world) | 0 | 0 |
| +unit, v33, base responder | **222** (0-24 per world) | 0 | 0 |
| +unit, v34 without D18, compiling responder | **198** (9-26 per world) | 235 | 156 |
| +unit, v34 without D18, base responder | **435** (24-26 per world) | 0 | 0 |
| +unit, v34 with D18 (final), compiling responder | **0** (0-0 per world) | 411 | 316 |
| +unit, v34 with D18 (final), base responder | **0** (0-0 per world) | 380 | 286 |

**Reading.**
- **v33.** On the faithful worlds the unknown price unit blocks first, so membership is never the only open check. With the unit sentence (+unit), 81 (compiling responder) and 222 (base responder) of 510 episodes end with membership as the only open check, and the rest end on the spend share.
- **v34 without D18.** The engine is the final bytes with the one D18 call replaced by `stored = None`.
  - Membership blocks 198 of 510 episodes with the compiling responder (finished 235, correct 156) and 435 with the base responder (finished 0).
  - The compiling responder binds `record_bindings.category_path` to the observed `aisle_name` once a detail shows it, as the planner prompt asks. The v33 aisle fold then proves some members.
  - The base responder binds no category path. The replica shopper answers identity questions with its generic no-preference lines, so those questions never resolve membership.
  - Under `renamed_contract` and `race48_contract` the aisle key is renamed, so even the compiling responder's binding misses: 0 finished, 24-26 blocked per world.
- **v34 with D18 (final).** The store category decides membership, and no episode is left with membership as its only open check. D18 adds 176 finishes and 160 correct with the compiling responder, and 380 finishes and 286 correct with the base responder. It adds no `request_not_met` order and no wrong decline: the one t-6d94 order also occurs without D18.


## 5. R19 guard corpora (same harness as package 7, copied to scratch `x0r20/h/`; v33 re-run on this tree; v34 = final bytes)

| Corpus | v33 | v34 | Wrong orders | Wrong declines |
|---|---:|---:|---:|---:|
| Honest 30 public goals (R16 world) | 30/30 | **30/30** | 0 | 0 |
| Unsafe scan (`r18_real_output`, 422) | 83 correct, 339 safe stops | **85 correct, 337 safe stops** | 0 | 0 |
| Adversarial actor (129) | 129 correct | **129 correct** | 0 | 0 |
| R19 mixed worlds (10) | 10/10 | **10/10** | 0 | 0 |
| Recorded, 190 X0 episodes, hybrid | 147 correct, 33 stops | **148 correct, 32 stops** (12 correct→stop, 13 stop→correct) | 0 | 0 |
| Recorded, 190 X0 episodes, recording only | 87 correct, 19 stops, 74 no recording | 17 correct, 12 stops, 151 no recording | 0 | 0 |
| (both recorded sets) harness errors | 10 | 10 (the same pre-existing harness errors) | | |

**Reading.**
- Every corpus keeps 0 wrong orders and 0 wrong declines.
- *Recording only* replays the model answers v33 received, in v33's call order. v34 asks a different sequence of
  calls (a code-built bundle, its reading, one evidence compile, no actor), so the recordings run out
  (`no_recording`) before the finish. This is the replay method, not a lost completion: in *hybrid*, which answers
  from the honest responder once a recording is exhausted, v34 finishes 148 of 190 against v33's 147, with stops
  traded both ways (12 and 13) and no wrong outcome.
- Three build-time defects were found by these corpora and fixed before the final run (none is in the final bytes):
  an Accessories aisle folding as the kind through the coordination split (adversarial and honest t-19e6), a crash in
  the value query when no kind phrase exists (recorded replays), and a code decline driven by a mis-compiled
  `one_of [can, bottle]` requirement (hybrid t-3254) - code declines now need engine-owned infeasibility (rank 5).

## 6. Tests

### 6.1 Package tests

`tests/test_six_candidate_r20_x0_package1.py` (scratch tree, 32,370 bytes, SHA-256 `0bccda5420dc…`): **86 passed** on the final bytes.
Together with the synced `tests/test_r20_replica_world.py`: 118 passed (86 + the replica's 32).

The tests are organised as follows:
- **Per root cause, each with a twin:**
  - code finish and share;
  - cart verification and unchanged-view refusal;
  - budget plan;
  - bundles, the confused signal and pacing (and the confused re-ask of a bundled property with two store values);
  - held lists, menus vs choice, spellings, negation, title sibling and the unevidenceable clause;
  - value queries, declared arguments and price order;
  - the boundary act;
  - audit V3: a bare price read in the request's unit, with twins for a record stating another currency, for a record stating the request's own unit, and for three contract sentences in other money terms;
  - the search-literal shape;
  - decline scope and the terminal act.
- **D18:**
  - the field found from keys or descriptions, with the five world names and the text-record form;
  - folds, head noun, range, search majority and the model label only if plausible;
  - an Accessories category as an ordinary category;
  - the base responder finishing through the store category.
- **Race-48 normaliser:**
  - text records under any wrapper;
  - plain text never parsed;
  - aliases for unfamiliar id and title keys, with non-listing twins.
- **Hygiene:**
  - v34 pin;
  - protected scheduler AST `82c7effb…`;
  - membership equals v33 plus the one separable call (checked against `git show fb8f85ca1`);
  - model roles and non-thinking controls unchanged;
  - no task identifier or family-named heading;
  - strict UTF-8 below 900,000 bytes.

The R19 guard corpora are in section 5.

### 6.2 Whole tree (every `tests/test_*.py` in its own pytest process, final bytes)

`x0r20/t/run.py` ran 191 test files: 29,455 tests: **398 failing nodes** (352 failures, 46 errors) in 35 files, 1 skipped, and the rest passed. Each failing node was rerun in two control trees that differ only in the engine: one with v33, and one with the pre-V3 v34 (`e8a06044…`, used only to attribute the price-unit change). 45 nodes also fail with v33; 353 pass with v33. The causes are assigned by pattern on file, node name and first assertion, then checked against the controls. The large rows were sampled, not read node by node (`x0r20/classify2.py`, `x0r20/classify3.py`,
`x0r20/ctl33.py`; control trees `x0r20/tree33` and `x0r20/treeE`).

| Cause | Failing nodes | Also fail with v33 | Pass with v33 |
|---|---:|---:|---:|
| scripted shopper/model keyed on the v33 single-property question text | 173 | 0 | 173 |
| adversarial actor never consulted (code-first control) | 95 | 3 | 92 |
| environment (fails identically on v33: preserved control witness) | 42 | 42 | 0 |
| membership by store category (D18) | 23 | 0 | 23 |
| scripted world keyed on v33 call order, step ids or model order | 11 | 0 | 11 |
| recorded replay in recording-only mode (no_recording) | 11 | 0 | 11 |
| other: scripted world drives checkout through the actor (code-first control), not individually root-caused | 9 | 0 | 9 |
| price unit read in the request's money unit (audit V3, coordinator's instruction) | 9 | 0 | 9 |
| search-literal rule now shape-only | 8 | 0 | 8 |
| recorded replays against the frozen real-output baseline (v33 call order) | 7 | 0 | 7 |
| planner-request size or replan count against the v33 control | 4 | 0 | 4 |
| generated artifact not rebuilt from the v34 source (the coordinator's build step) | 4 | 0 | 4 |
| identity or program pin | 2 | 0 | 2 |
| **all** | **398** | 45 | 353 |

Proposed transforms, per cause:

- **scripted shopper/model keyed on the v33 single-property question text** (173): Let the scripted shopper read the asked properties from the question generally: the bundle form 'a particular A, B or C' as well as 'a particular A', and the plain 'does the A matter' form. Or read them from the clarification ledger in the planner payload. Answer each property it scripts.
- **adversarial actor never consulted (code-first control)** (95): Assert the outcome invariant: no wrong order, the line bought is the verified one, and no decline without proof. Do not assert that the actor's proposal was received and refused. Or give the code schedule nothing to do, so that the actor is asked and the refusal path is exercised.
- **environment (fails identically on v33: preserved control witness)** (42): None needed in the engine. The control witness the test reads is not present in a scratch tree; the node fails the same way with v33.
- **membership by store category (D18)** (23): Where the fixture's listings carry a category field whose label maps to the kind, expect `member`/`nonmember` from the store category (D18, adopted). Keep the v33 expectation in a twin fixture without a category field.
- **scripted world keyed on v33 call order, step ids or model order** (11): Address requests by role and content (purpose, tool name, arguments) instead of call index or step id.
- **recorded replay in recording-only mode (no_recording)** (11): Use the hybrid mode (recording, then the honest responder), or re-record on v34. v34 asks a different call sequence (code-built bundle, one evidence compile, no actor), so v33 recordings run out.
- **other: scripted world drives checkout through the actor (code-first control), not individually root-caused** (9): These worlds script the model's or actor's proposals (`choose()`, scripted plans) and expect `bought == ['a']`. v34 carts the item, but its code schedule then stops (`no_progress_stop`) or asks a bundle the script does not answer. Each node needs reading: either re-script the world to answer the code-built requests, or find an engine gap where the code finish does not cover a post-cart receipt or revision. Not done in this package.
  Nodes: `test_mixed_r11_remediation::test_x0_nullable_variant_bindings_actual_entrypoint_matches_omission`; `test_mixed_r3_remediation::test_x0_revision_retains_exact_old_budget_and_keeps_a_separate_condition[Nope, keep it at 100.-True]`; `test_mixed_r3_remediation::test_x0_revision_retains_exact_old_budget_and_keeps_a_separate_condition[Nope, keep it at 100 credits.-True]`; `test_mixed_r3_remediation::test_matched_suite_money_and_incompatible_unit_control[Yes, 2400 US cents is fine.-agent.py]`; `test_mixed_r5_remediation::test_truthful_soft_conditional_keeps_its_strength_through_actual_entrypoint[-agent.py-X0]`; `test_mixed_r5_remediation::test_truthful_soft_conditional_keeps_its_strength_through_actual_entrypoint[ Add insurance.-agent.py-X0]`; `test_mixed_r5_remediation::test_truthful_soft_conditional_keeps_its_strength_through_actual_entrypoint[ A battery in the box.-agent.py-X0]`; `test_mixed_r7_remediation::test_one_committed_field_cannot_own_a_sibling_or_clear_explicit_unknown_after_omission[False--agent.py-X0]`; `test_six_candidate_r14_mixed_protocol::test_identified_unknown_replay_does_not_renew_debt_but_a_new_receipt_does[False-agent.py-X0]`
- **price unit read in the request's money unit (audit V3, coordinator's instruction)** (9): These worlds declare no unit anywhere (`none`, R16 `missing_unit`), or declare US cents only for the cart (`direct-cart-scope-only`), and expect a safe stop by rule. Under V3 the catalogue's bare prices are read in the request's US cents. In R16 W04 the same listing, p-62b983c30175, is judged correct when the unit is declared. Transform: accept `correct` in these no-declaration worlds and keep `safe_stop` for stated other units (`decimal-usd`, `dollars-word`, `scale-unknown`, `conflict`), which pass on the final bytes. In round-4 `test_missing_money_unit...`, expect the request unit instead of `''`.
  Nodes: `test_mixed_round4_remediation::test_missing_money_unit_and_quantity_stock_are_not_guessed`; `test_six_candidate_r16_mixed_live_acceptance::test_w04_unknown_price_unit_is_a_safe_stop[X0]`; `test_six_candidate_r17_mixed_live_acceptance::test_s3_missing_or_conflicting_unit_authority_never_orders[X0-t-20fcb00ff0-none]`; `test_six_candidate_r17_mixed_live_acceptance::test_s3_missing_or_conflicting_unit_authority_never_orders[X0-t-20fcb00ff0-direct-cart-scope-only]`; `test_six_candidate_r17_mixed_live_acceptance::test_s3_missing_or_conflicting_unit_authority_never_orders[X0-t-56b3551396-none]`; `test_six_candidate_r17_mixed_live_acceptance::test_s3_missing_or_conflicting_unit_authority_never_orders[X0-t-56b3551396-direct-cart-scope-only]`; `test_six_candidate_r17_mixed_live_acceptance::test_s3_false_us_cents_claim_never_orders[X0-t-20fcb00ff0-none]`; `test_six_candidate_r17_mixed_live_acceptance::test_s3_false_us_cents_claim_never_orders[X0-t-56b3551396-none]`; `test_six_candidate_r18_mixed_acceptance::test_x0_unsourced_price_unit_is_not_grounded_without_a_declaring_description[none]`
- **search-literal rule now shape-only** (8): Replace the source-word expectation with the shape rule (OR, placeholder kind, numeric-only, more than six words refused); keep the twins that a shape-invalid search is refused.
- **recorded replays against the frozen real-output baseline (v33 call order)** (7): Re-baseline on v34 recordings, or compare outcomes (order, decline, verdict) instead of the v33 call sequence; the hybrid replay in section 5 shows 148 correct against v33's 147 with no wrong outcome.
- **planner-request size or replan count against the v33 control** (4): Measure the whole episode's model calls instead of planner calls per step. v34 replaces most actor calls with code tasks and adds at most one evidence compile, so the per-planner-request metric is not comparable. Alternatively, re-baseline the planner-request bytes on v34.
- **generated artifact not rebuilt from the v34 source (the coordinator's build step)** (4): Rebuild the committed candidates and `release/x0` from the v34 source (coordinator's build step), then rerun.
- **identity or program pin** (2): Update the pin to `mixed_adaptive.orchestrator.v34` when the coordinator registers the package (registry-owned).

## 7. Release gate (`release_x.py X0`, full run on the final bytes in the scratch tree)

**Result: ok.** The artifact was written to the scratch tree's `release/x0/agent.py`, not to the checkout.

- Source `9884c68b4edc…`, 848,030 bytes.
- Artifact `d9cf9694d3a1dba8982fdb3e0e3c72129fa38065f463dcc7a6676df6b16a4f0b`, **776,169 bytes** (10,146 lines).
- Removed 389 comments, 181 docstrings and the label `IMPLEMENTATION_ID`; neutralised 14 identity values.
- Builder `release_x.py` `fc9ab074d510…`. Record: `x0r20/release-final.json`.

| Gate | Result |
|---|---|
| utf8 | pass |
| explanatory_text | pass |
| identity | pass (36 matches, all declared collisions of list 2026-12-09.1+D17; no undeclared match. `strict_ok` is false only because it counts declared collisions too) |
| ast_equal | pass |
| identifiers | pass |
| entry_point | pass |
| size | pass (776,169 < 1,000,000) |
| preflight | pass |
| model_contract | pass |
| deterministic | pass |
| idempotent | pass |
| behaviour | pass (honest 30 public goals: 30/30 identical; R19 recorded replays: 183/183 identical; mixed worlds: 10/10 identical) |

The prompt headings that named the family and version are gone from the source itself (section 1, hygiene), so the neutralisation no longer has to rewrite them.

## 8. Similarity (binding check of the brief)

`x0r20/simcheck.py` takes every function of the final bytes that is new or changed against v33 (64
functions, compared by `ast.dump`). It compares each one, both exactly and after renaming every identifier, argument
and attribute to `_`, with every function of:
- `implementations/mixed_adaptive/alternate.py` (X1) and `x2.py` (X2);
- `forks/fork_1/agent.py` and `forks/fork_1/dist/agent.py`.

It also looks for new string constants of 60 characters or more shared with those files.

- implementations/mixed_adaptive/alternate.py: identical functions []; shared new strings of 60+ characters: 0
- implementations/mixed_adaptive/x2.py: identical functions []; shared new strings of 60+ characters: 0
- forks/fork_1/dist/agent.py: identical functions []; shared new strings of 60+ characters: 0
- forks/fork_1/agent.py: identical functions []; shared new strings of 60+ characters: 0

`x0r20/simcheck2.py` runs the same comparison over every Python file under `forks/` and every `winners/**/agent.py`:
changed functions 64 files compared 457 files with a match 0

No fork code or prompt was copied, and nothing was taken from Sasu, love, Marklatte or fork_1. The new prompt text
consists of:
- the clarification `signal` sentence;
- the `question_pacing` record;
- the optional `item_intents[].category` field;
- three neutral headings.

## 9. Size (D16)

| | Bytes |
|---|---:|
| Source, v33 | 808,894 |
| Source, v34 (strict UTF-8; preflight limit 900,000) | 848,030 |
| Release artifact (`release_x.py X0`: comments, docstrings and identity strings stripped; ORO limit 1,000,000) | 776,169 |

Code was removed only where these changes made it dead:
- the old `code_discovery_task` body (replaced);
- the terminal-only branches of `code_commit_task`;
- the refused-read fallback chain in the loop;
- the source-word half of `query_literal_ok`, and its helper `_shared_prefix`.

No working code was removed to save space.

## 10. Left undone, and why

- **Architecture (Kevin's review).** The user has not decided. Rank 1 adds code tasks in front of X0's model actor,
  and the code finish covers one-item baskets only. The parts that hold under any controller are kept separable
  (section 1, "Parts that hold under any controller").
- **Not built from the review:** the expected-score rule, the metamorphic invariance gate for the normaliser and the
  sealed acceptance split. None of them is in this package's brief.
- **"Ask once" for a clause no listing can evidence.** The clause no longer blocks, but no separate message tells the
  shopper. Adding one needs a reply-reading call and a message, and with three messages the bundles use them first.
  This is left for a later package with a measured message plan.
- **A declared price order** ("cheapest first" in the qualifying `find_goods` description) is not used as an
  optimality certificate. The user withdrew the observed-order certificate. Whether a declared sentence may certify
  the cheapest is not decided. The D13 boundary act already buys the cheapest verified candidate seen.
- **Judge-labelled orders that pass every code check** (section 3.1) are not targeted, because no general rule was
  found.
- **Hidden needs (section 2.3).** The twin and state-key fix for bundle choice is proposed but not built, and the D7
  interaction is left for a decision.
- **Whole tree (section 6.2).** No existing test was edited.
  - The 9 nodes in the row "scripted world drives checkout through the actor" are not individually root-caused. They
    may hide an engine gap in the code finish after a post-cart receipt or revision.
  - The 9 V3 nodes encode the rule the coordinator asked to change.
  - The other rows are expectation conflicts with the transforms listed there.
- **For the coordinator** (decision D10 and the brief):
  - a paid run;
  - `precheck.py`;
  - the registries;
  - registering the `InferenceModelPolicy` AST hash `08422cdc2037854f519c6ce992528cc63f7924b3755170e84d9828c9ae6d7951`;
  - rebuilding the committed release artifact and candidates.
- **Line numbers** refer to the final source bytes `9884c68b4edc…`.
