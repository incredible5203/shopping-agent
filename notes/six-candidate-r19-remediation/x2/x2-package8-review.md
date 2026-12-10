# Independent review of X2 v8 (joint frontier), December 10, 2026 (UTC)

**Reviewed bytes.** `implementations/mixed_adaptive/x2.py` at commit `30ddf7723`, SHA-256
`c25aee9539f8559d2d0e9d0838405244738cabe8d5f93bf26421fa0cdc7ae7d0`, 348,376 bytes. The working tree matched at the end
of the review (HEAD `00d53e5aa`; x2.py unchanged). Previous version: v7 at `13206c39d` (`c87e8ea9…`).

**Claims checked.**
- The builder's record: [x2-package8.md](x2-package8.md), [x2-package8.json](x2-package8.json) and
  [x2-package8-transforms.json](x2-package8-transforms.json).
- The v7 review's findings: [x2-package7-review.md](x2-package7-review.md) (R1-R21, the fitting table, the transform rows).

**Policy used.**
- [r20-x2-rebuild-plan.md](../../r20-x2-rebuild-plan.md), section 6.
- The "Audited decision rule" of [r20-x0-rebuild-plan.md](../../r20-x0-rebuild-plan.md): V1-V6 as audited in
  [r20-veto-audit/README.md](../../r20-veto-audit/README.md), evidence before price, the stopping rule, the guaranteed
  finish and D24.
- The coordinator's decisions in force: money in a conflicting unit converts only on a basis a tool states within one
  currency; an unverifiable budget never supports a decline or the finish (the stop form of S); the TV/boots
  single-query accessory residual is accepted; R11 is decided.
- AGENTS.md.

**Method.**
- The v7 review's probes, rerun unchanged against v8 (Q1). The scripts were copied byte-identically from
  `x2v7review/` into `x2v8review/rev/` so that their output files land in my directory; `cmp` confirms every copy.
- New held-out probes for the changed code (Q2, Q3), each run against v7 and v8.
- One engine variant for a causal check (`engines/minus_cited.py`: v8 without the cited-phrase clause of D24).
- Code reading.
- The 11 `tests/test_x2_*.py` files, one process each.

**Where the evidence lives.** `/tmp/claude-1001/s/730787918976/scratchpad/x2v8review/`:
- `x2v8.py`, `x2v7.py`: the reviewed and previous bytes, from Git;
- `rev/`: the v7 review's scripts (unchanged copies); outputs `rev-a-v8.txt` to `rev-d-v8.txt`, `rev/fault-snapshot.json`,
  `rev/honest-*.json`;
- `new/`: my probes; outputs in `new/out/` (one log per probe and engine);
- `tests/`: the test logs and `summary.txt`.

**What was not done.**
- Nothing in the checkout was edited except this file. No commit, network or paid call.
- `implementations/mixed_adaptive/agent.py`, the practice world, `winners/`, `quarantine-unpublished/` and `precheck.py`
  were not touched.
- The builder's 408-world, mutation and dropped-requirement sweeps were not rerun (load from the concurrent review). The
  replica was spot-checked on three of its 17 worlds.

**Environment.** Every command runs from `x2v8review/rev` after `source env.sh`, or from `x2v8review/new` after
`source ../rev/env.sh` (`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0`).
`ENGINE_PATH=../x2v8.py` or `../x2v7.py` selects the engine.

**Classification.** Confirmed means reproduced; the other labels are partially supported, rejected and unresolved.
"Honest" means the scripted honest responders (`tests/r19_x2_responders.py`, `tests/r20_replica_responders.py`).
"Regression" means v7 scores the same world correctly.

## Findings

| Id | Decision stage | Classification | Effect on score |
|---|---|---|---|
| N1 | Perception: nested records become variant candidates (`Ledger._variants`, `candidates`, `Broker.render`) | Confirmed, regression | **No finish on every feasible task** when detail records carry any list of objects that is not a variant list: reviews 0/30, spec sheet 0/30 (v7 30/30 each). Nothing-fits 28/30 (v7 30/30) |
| N2 | Tool roles: cross-reference exclusion (`Toolbox.own`, `_polarity`, `polarity_allows`) | Confirmed, regression on held-out contracts | **Buy or decline role lost.** Cart-view tool named `trolley`: feasible 0/5 (v7 5/5). Decline described "Call this instead of finalize_stash when nothing fits…": correct declines 0/10 (v7 10/10). Cross-reference inside the buy tool's own clause: feasible 0/10 (v7 also 0/10). The honest ROLES answer cannot repair any of them |
| N3 | Tool roles: provisional inspect (`FrontierLoop.observe`, `Toolbox.first`) | Confirmed, regression | **No finish 30/30** when the detail tool's first response is not the asked listing's record (a transient "updating" body: v7 30/30 correct) |
| N4 | Choosing: evidence tiers under a cheapest aim (`Frontier.scores`) | Confirmed, regression | **Requirement-violating orders 9/9** with 8 cheaper listings whose detail cannot be opened (v7 9/9 correct). The never-read listing is bought at step 19 of 38 over a verified eligible one |
| N5 | Membership: a label the request "names" (`Frontier.names`, `domain`) | Confirmed, regression | **V1 inverted: requirement-violating orders 4/4** (2 feasible, 2 nothing-fits) when an accessory aisle's words are all said in the request ("Router Power Banks"; t-0040 says "power bank"). v7 4/4 correct |
| N6 | Membership: the query-varying field rule (`Ledger.category_field`, rule (c)) | Confirmed | **Wrong declines 3/3** (R1 recurs) when no aisle label shares a word with the head and a value-bearing query returns another brand. Controls (aisle shares the head word): correct |
| N7 | Money: conversion basis (`Tender._basis`) | Confirmed | **Over-budget orders 5/5.** A gift-wrap sentence ("… is 299 US cents and is free above 25 USD") is read as "1 USD = 11.96 US cents"; the stop form is bypassed. Without that sentence: safe stop 10/10 |
| N8 | D24: model-cited words become decline conditions (`Frontier.declines`, `states`, `check_answer`) | Partially supported | A CHECK citation turns a world with no verifiable requirement into a D24 decline (t-2754, field-name Brief, both worlds). There it replaces a violating order (score-neutral). No feasible-world loss reproduced. Departs from "E4 only ranks" |
| N9 | Basket: one kind named twice (`Frontier.mentions`, `named_twice`) | Confirmed | **V4 quantity errors.** The R16 fix keys on "a X … a X": 3/3 other two-item wordings still buy one unit (as v7); one item mentioned twice with a duplicated Brief item now buys two units 2/2 (v7 one) |
| N10 | Consent: qualified replies (`ReplyReader.CONDITIONS`) | Confirmed | "Fine, on the condition that it ships today." **orders** on a conditional yes. "Yes, as soon as you can." is **refused**: stop after 3 messages (v7 ordered) |
| N11 | Committing: per-line fee quotes summed (`Planner.certificate`, `observe`) | Confirmed, narrow | A per-order fee is counted once per line, and two lines of one listing are quoted once at one unit. A feasible two-unit basket stops 2/3 (v7 bought 3/3) |
| N12 | Stopping rule and D24 at the reserve point under a cheapest aim | Confirmed, pre-existing (v7 identical) | **Wrong declines 15/18.** With 24 or 48 cheaper non-fitting listings, reading spends the budget on them; the eligible listings, seen on page 1, are never opened, and D24 declines at step 36. Audit-level (read class 2 before class 1) |
| N13 | Nested variants: children carry the parent's whole record; `writes` is blind to negation | Partially supported | The builder's own held-out probe bought the contradicting variant 2/30 (its role check counted them as non-violating). Not reproduced with realistic option values (0/30) |
| N14 | R9 stop form for a per-record unit field (`money_conflict`) | Confirmed, disclosed by the builder | Declines on a budget the store's own records contradict: 2 test nodes fail; 6 wrong orders per mode in the builder's 408 sweep |

The status of R1-R21 is in "Q1"; the fitting assessment is in "Q3".

## Q1. Status of the v7 review's findings on v8

Every probe below is the v7 review's own script, rerun unchanged (`rev-a-v8.txt` to `rev-d-v8.txt`). My numbers match the
builder's `rev-v8s.txt` line for line.

| v7 finding | Probe, rerun on v8 | v7 | v8 | Status |
|---|---|---|---|---|
| R1 category field | `probe_live.py brand_house` (30); twins `house_control`, `house_nobrand`; `probe_brand_replica.py`; `scan_catkey.py fact_spellings` | 30 wrong declines; replica brand world bought an unjudged TV | 30 correct; twins 30/30; replica brand world: key `aisle_name`, bought a correct-labelled TV; 29/30 tasks learn `aisle_name`, t-9dd8 none | **Fixed on the probes, partly fixed in general.** Rule (c) re-creates R1 (N6) |
| R2 requested category | `acc_accessories`, `acc_label`, `acc_first` (30 each) | 3 / 3 / 3 violating | 0 / 0 / 2 violating (TV, boots: the accepted residual) | **Fixed on the probes; changed into N5** (a label made of said words now names the category) |
| R3 "-ie" fold | `probe_ie.py`; unit pairs | 0/6; "hoodie"/"Hoodies" differ | 6/6, twins 6/6; hoodie, tie, pie, TV/TVs, calorie all `equal` | **Fixed, general.** Lowercase "tvs" against "TV" still differs |
| R4 terminal polarity | `probe_roles.py buy_xref`, `buy_xref2`, `decline_xref` | 12 did not finish; twin 6/6 | 12/12 correct; twin 6/6 | **Fixed on the probes; changed into N2** on held-out wordings |
| R5 default inspect | `probe_extra_tool.py` (wishlist, report) | 5 violating each; side tool called 5 times | 10/10 each; side tool never called | **Fixed on the probes; changed into N3** |
| R6 consent and payable | `probe_consent.py` (reprice after approval) | charged a payable never approved, 1 message | Second message states the new payable ("…for 6644 us cents in total?"), answered yes, charged 6644 | **Fixed** |
| R7 qualified consent | `probe_f10.py`, `probe_f10_whole.py` | 3/12 qualified ordered; whole-reply 4/4 ordered | 0/12 (stop after 3 approval messages); whole-reply 0/4; plain 12/12 | **Fixed on the probes, partly general** (N10) |
| R8 fee quote wording | `probe_fee.py` (harness wording, two rewordings) | rewordings: never quoted, 3 over budget each | quoted 30/30 in all three; 0 over budget | **Fixed for one-line baskets**; multi-line summation N11 |
| R9 unit conflict | `transforms/probe_units.py` | 4 over-budget orders | w16 "15 US dollars", "1500 USD": stop. `dollar_sign_prices`: safe stop. `money_conflict`: decline (`unproved_finish`). `no_money_declaration`: decline (consistent with audited V3) | **Fixed for description-level units, as decided.** Open: N14. Bypassed by a false basis: N7 |
| R10 D24 timing | `probe_f2.py relevance_order`; `SUFFIX=1 probe_f2.py` | 12 wrong declines; suffix 2 | 6 wrong declines; suffix 1. Declines now come at the reserve point (t-9dd8: step 36 of 38, reserve 4, a 12-page chain unread) | **Timing fixed; partly fixed.** t-2754 (×2) of the 6 come from N8; the others are reserve-point declines (N12's class) |
| R11 CHECK miss in D24 | `transforms/probe_deny.py` | 2 wrong declines | 0 (t-6d94, t-2754, t-20fc correct; t-58da, t-0040 not the best) | **Fixed as decided; changed into N8** |
| R12 numeric "written" | `probe_numeric.py t-52bd`, misses 28 and 32 | decline at step 36 | decline at step 36, `eligible_high` unread | **Still present** (report only) |
| R13 cheaper rivals | `probe_cheap_rivals.py`, N = 4, 8, 16 | 9, 0, 0 correct | 9, 9, 9 correct | **Fixed on the probe; changed into N4** |
| R14 nested variants | `probe_nested.py` | 30 did not finish | 30 correct | **Fixed on the probe; changed into N1** (and N13) |
| R15 error envelope | `probe_error_envelope.py` | 30 did not finish; flat twin 30 | 30 correct; twin 30 | **Fixed** (general for single-key envelopes) |
| R16 two of one kind | `probe_twins.py` | one unit (must on first item only) | two units in both cases | **Fixed for the probe's wording only** (N9) |
| R17 fault injection | `run_fault.py ""` (snapshot, every model call 503) | finished 29, correct 16, violating 6 | finished 29, correct 17, violating 5 (the t-e622 category miss is gone); 1 stop ("no usable item") | **Still present** (option (a) kept; the code Brief misses clauses without cues) |
| R18 fitting, kept fixes | see Q3 | — | f6 replaced by the structural quote (N11); f7 unchanged (3 renamed pairs not the best, 9 each); f9 replaced by rules (a)-(d); f10 replaced (N10) | — |
| R19 fitting, reverted fixes | `probe_f3.py`; suffix probe; `probe_ie.py` | f3 5/8; f2 suffix 2 wrong declines; f4 0/6 | f3 8/8; suffix 1; f4 6/6 | f4 and f3 general; f2 (broad) halves the suffix declines |
| R20 transform rows | builder's `probe_check-v8.txt`; [x2-package8-transforms.json](x2-package8-transforms.json) | — | Rows 8 and 10 still rest on the honest scripted CHECK (5/8 tampers buy G1 or D with an all-fits CHECK, as in v7). Row 23 strengthened to roles A/F, one line of one unit, as the v7 review asked. Row 24 replaced by the two accepted R11 rows | As recorded; nothing new |
| R21 spend guard | code diff | — | `EPISODE_CEILING = 5.0/90`, `CALL_CAP = 36`; `InferenceModelPolicy` identical to v7 | **Rejected as a defect** (unchanged) |

**Replica spot-check** (`run_mode.py`, honest responder): snapshot 30 finished, 23 correct, 0 violating;
`race48_contract` 21 correct, 0 violating, 0 wrong declines; `race_like` 17 correct, 0 violating, 0 wrong declines. These
equal the builder's per-world counts in `summ-v8s.json`.

**Tests.** `tests/test_x2_*.py`, one process each (`tests/summary.txt`): 351 passed, 2 failed. The two failures are
`test_r17_variants_that_allow_no_proof_end_safely[money_conflict-*]`, the kept failures the builder declares.

## Q2. New defects in the changed code

### N1. Any list of objects in a detail record is taken as the listing's variants

**Code.**
- `Ledger._variants` (3990-4031) takes the first value of the record that is a non-empty list of dicts (3992-3993) and
  makes one child offer per element (`'<key>~<code>'`, code = a field whose name contains code/id/sku/variant/ref, else the
  index).
- `Ledger.candidates` (4113-4114) drops a listing that has children: `… and not offer.children`.
- `Broker.render` (5819-5821) refuses to add a child when the basket tool has no variant argument:
  `return None, 'basket tool takes no variant'`.

**Root cause (stage: perception, candidate formation).** The invalid design assumption is "a list of objects nested in a
listing's record is its list of purchasable variants". Reviews, specification rows, seller offers and image objects have
the same shape. Once a listing has "children", the listing itself stops being a candidate, and its children cannot be
carted in a store whose cart tool takes no variant argument.

**Reproduction** (`new/probe_nested_real.py`; the R16 world, flat listings, the detail record gains
`reviews: [{rating, text}, …]` or `spec_sheet: [{name, value}, …]`):

```
ENGINE_PATH=../x2v8.py python3 probe_nested_real.py reviews both
SUMMARY reviews {('FE', 'did_not_finish'): 30, ('NF', 'correct'): 28, ('NF', 'did_not_finish'): 2}
ENGINE_PATH=../x2v8.py python3 probe_nested_real.py specs both
SUMMARY specs {('FE', 'did_not_finish'): 30, ('NF', 'correct'): 28, ('NF', 'did_not_finish'): 2}
ENGINE_PATH=../x2v7.py …  reviews: {('FE', 'correct'): 30, ('NF', 'correct'): 30}; specs: the same
```

Trace (`new/dbg_reviews.py`, t-0040): 8 children `p-…~0`, `p-…~1`; `seal_refused 'basket tool takes no variant'` 6 times;
episode reason "no candidate observed". With 300 reviews per record the episode still ends the same way (1,207 offers, 2.4
s; no exception).

**Effect.** Every feasible task in such a store scores 0. The frequency of object lists in race detail records is not
measured; the shape is common in real catalogues (reviews, specs, sellers).

### N2. A clause that names another tool is dropped from the tool's own description

**Code.**
- `Toolbox.own` (1382-1398) splits the description on `. ; ! ?` only and drops every clause that contains all name parts of
  any other tool.
- `_polarity` (1400-1408) reads polarity from the kept clauses, plus the tool's own name.
- `polarity_allows` (1670-1679) applies `own` before checking an honest ROLES answer, so the model cannot restore a role
  the kept clauses do not state.

**Root cause (stage: understanding the tools).** The invalid design assumption is "a clause that names another tool
describes that other tool, not this one". A tool name can be an ordinary noun of the store (a cart view named `trolley`),
and a decline tool is often described by contrast with the buy tool ("instead of checkout when nothing fits").
Clause boundaries are also not sentence marks: a cross-reference inside the tool's own clause (comma, parenthesis) takes
that clause with it.

**Reproduction** (`new/probe_roles8.py`, R17 worlds, honest responder, R17 judge; 5 tasks × feasible/nothing-fits):

| Variant | Tool description | v7 FE / NF correct | v8 FE / NF correct | v8 roles |
|---|---|---|---|---|
| `cartview_named_trolley` | renamed surface; the cart view tool is named `trolley`; checkout keeps "Buy everything currently in the trolley and pay its total. Ends the session." | 5 / 5 | **0** / 5 | `finalize_stash: ('other', False)`; reason "no candidate observed" |
| `instead_fits` | decline: "Call this instead of finalize_stash when nothing fits the customer." | 5 / 5 | 5 / **0** | `leave_empty_handed: ('other', False)`; "decline blocked" |
| `instead_fits_rel` | decline (`walk_away`): "Call this instead of settle_trolley when nothing fits; the note is shown to the customer." | 5 / 5 | 5 / **0** | `walk_away: ('other', False)` |
| `inline_buy` | checkout: "Buy everything currently in the stash and pay its total, or call leave_empty_handed to end with no order. Ends the session." | 0 / 0 | 0 / 5 | `finalize_stash: ('other', False)` |
| `paren_buy` | checkout: "Places the order for everything in the stash (call leave_empty_handed instead to leave without buying) and closes the chat." | 0 / 0 | 0 / 5 | the same |
| `control_renamed` | released texts, renamed surface | 5 / 5 | 5 / 5 | buy and decline certain |

Command: `ENGINE_PATH=../x2v8.py python3 probe_roles8.py` (output `new/out/roles8-x2v8.log`; the R17 verdicts are in
`new/roles8-x2v8.py.json`).

**Effect.** In such a store every feasible task (or every nothing-fits task) scores 0. The first two rows are
regressions; the last two were R4's class and remain unfixed for buy tools whose name carries no buy word.

### N3. The detail tool is judged once, on its first response

**Code.**
- `FrontierLoop.observe` (6412-6419): when an `open` response matches no record of the asked listing and the tool has not
  yet matched one, the tool joins `toolbox.unreading`.
- `Toolbox.first('inspect')` (1566-1572) never returns a tool in `unreading`. There is no way back.

**Root cause (stage: understanding the tools).** The invalid design assumption is "one response shows whether a tool reads
listings". A transient body, a wrapped record or a record of a related listing on the first call disables listing reads
for the whole episode. v7's per-listing `unopenable` did not.

**Reproduction** (`new/probe_first_detail.py`; R16 world; only the first `detail_product` call is altered):

| Mode | v7 | v8 |
|---|---|---|
| `updating` (first call answers `{"status": "updating", "retry_after_seconds": 2}`, no error key) | 30 correct | **30 did not finish**; 1 detail call per episode; `unreading` = `detail_product` in 30/30 |
| `related` (first call answers `{"related": <another listing's record>}`) | 21 correct, 9 violating | 30 did not finish |

Trace (t-0040, `updating`): calls `find_goods ×4, detail_product, put_in_trolley`; the post-add refresh needs an inspect tool;
reason "no progress".

**Effect.** All-or-nothing per store. The `related` row shows that v7 had its own defect there (ingesting the wrong
record); v8 trades 9 violating orders for 30 stops, and loses the 30 correct `updating` episodes.

### N4. An unread listing is counted in the best evidence tier

**Code.** `Frontier.scores` (4937-4980), cheapest aim. `tier(entry)` returns 0 for any unopened listing (4949-4952), and
`miss(level)` discounts a candidate by every cheaper group with `rank <= level`. An unread listing therefore discounts a
verified one and is itself discounted by nothing. Entries in `ledger.unopenable` are treated the same.

**Root cause (stage: choosing).** The invalid design assumption is "an unread listing is as likely to fit as the best
evidence tier". The audited ranking puts evidence first: an unread listing has every verifiable requirement without
positive evidence, the worst tier. A listing that can never be opened is never verified.

**Reproduction** (`new/probe_unread_tier.py`; cheapest goals, relevance order; eligible listings first, then N cheaper
listings whose detail answers `{"error_code": "temporarily_unavailable"}`; their facts lack the key or violate the first
requirement):

```
ENGINE_PATH=../x2v8.py python3 probe_unread_tier.py
N (2, 'keyless') {'correct': 9}  … N (4, 'violating') {'correct': 9}
N (8, 'keyless') {'request_not_met': 9} {('unreadable',): 9}
N (8, 'violating') {'request_not_met': 9} {('unreadable',): 9}
ENGINE_PATH=../x2v7.py … every row {'correct': 9} {('eligible_cheapest',): 9}
```

Trace (`new/dbg_unread.py`, t-0040, N=8, violating): bought at step 19 of 38, decision "READY best expected score".
`eligible_cheapest:E` is opened, chance 0.902; each `unreadable:k` is unopenable with chance 0.397. E's score is
0.902 × 0.603⁸ ≈ 0.016; `unreadable:0` scores 0.397.

**Effect.** Requirement-violating orders under an honest model whenever enough cheaper listings cannot be read
(transient detail errors, delisted rows). This is a hard-constraint breach.

### N5. A store label made of words the request says becomes the requested category

**Code.**
- `Frontier.names` (4502-4524): a label "names" the item's category when every content word of it is said in the request
  outside a negation and it shares a word stem with an item head; the score is the stems' Jaccard.
- `domain` (4534-4562) returns the best-scoring named labels as `'words'`.
- `membership` then fails every other label (V1).
- `Ledger.category_field` rule (b) (4165-4172) also uses this to pick the category field.

**Root cause (stage: membership).** The invalid design assumption is "the words a request says name its category". A
request says many words for context. An accessory aisle is typically `<head> <accessory noun>`, and the true aisle often
carries a word the shopper never says ("Routers & Networking"). Then the accessory label alone is "named", and V1 vetoes
the requested kind.

**Reproduction** (`new/probe_member8.py`; R16 worlds, honest responder):

| Variant | Store | v7 | v8 |
|---|---|---|---|
| `router_bank` (t-0040; its own request says "It'll run off a power bank during load-shedding") | true aisle "Routers & Networking"; accessory aisle "Router Power Banks" | correct, correct | **feasible: bought `accessory:H`; nothing-fits: bought `accessory:H`**; domain `['Router Power Banks'], 'words'` |
| `router_bank58` (t-58da plus one sentence: "It has to run off a power bank during load-shedding.") | the same | correct, correct | **both bought `accessory:H`** |
| `router_bank_ctl` | accessory aisle "Routers & Networking Accessories" | correct, correct | correct, correct (domain `'results'`) |
| `glasses_case`, `tv_screens`, `tv_mounts` | accessory labels of said words; accessory rows not returned by the item's search | correct | correct |

Command: `ENGINE_PATH=../x2v8.py python3 probe_member8.py` (`new/out/member8-x2v8.log`).

**Effect.** Requirement-violating orders (V1) in feasible and nothing-fits worlds. It needs an accessory label whose words
the request says and a true label it does not name. Not measured on race data.

### N6. The query-varying field rule re-creates R1

**Code.** `Ledger.category_field` (4151-4191).
- Rule (a): a search filter argument.
- Rule (b): a request-named field (N5).
- Rule (c), 4177-4190: a field whose dominant value differs between query literals is chosen (fewest values first), and
  it is not provisional.
- `domain` then uses `'results'` (4554-4558): the label holding at least 3/4 of the first 12 rows of the item's first
  query.

**Root cause (stage: membership).** The invalid design assumption is "a field whose dominant value changes from query to
query is the category". Within one item, the aisle is constant across its queries, while the brand mix changes between
the head query and a value-bearing query. Brand then becomes the category, and the house brand's majority on the head
query vetoes the eligible brand.

**Reproduction** (`new/probe_moving_brand.py`; the v7 review's `brand_house` world; eligible listings renamed so the
engine's own value query returns them):

```
ENGINE_PATH=../x2v8.py python3 probe_moving_brand.py
t-9dd842ad5e boots  request_not_met [] DECLINED catkey brand prov False domain [(['Qidor'], 'results')]
     chains {'boots': ['Lumo', 'Qidor', 'Qidor', …], 'embroidered winter boots': ['Lumo', 'Lumo']}
t-0040fbe66b router request_not_met [] DECLINED catkey brand prov False …   (aisle 'Networking')
t-58da11237f router request_not_met [] DECLINED catkey brand prov False …
t-0040fbe66b router_ctl correct ['eligible_cheapest:E'] catkey aisle_name … [(['Routers'], 'words')]
t-58da11237f router_ctl correct …
```

v7 wrongly declines all five, including the controls.

**Effect.** Wrong declines (hard constraint) wherever the aisle label shares no word with the item's head words (the
replica's own "Televisions" and "Fall/Winter Footwear"; "Networking" for routers) and brands differ between queries.

### N7. A sentence with two amounts and a copula is read as a conversion basis

**Code.**
- `Tender._basis` (955-978) accepts any sentence with exactly two money literals of one currency and a word of `EQUAL`
  (918: `equal, equals, is, are, make, makes, =`) between them.
- The ratio is `right / left`.
- The stop form's checks (`unit_conflict`, `_bare_unit`) then treat the units as related.

**Root cause (stage: money reading).** The invalid design assumption is "two amounts of different denominations joined
by a copula state an equality". Fee and threshold sentences have this form.

**Reproduction** (`new/probe_basis.py`; R17 `decimal_usd` store with no stated basis; budget in US cents; listing and cart
descriptions "Prices and totals are in USD. Gift wrap is 299 US cents and is free above 25 USD."):

```
bases {"(('us', 'cent'), ('us', 'dollar'))": '0.0836…', "(('us', 'dollar'), ('us', 'cent'))": '11.96'}
SUMMARY ('giftwrap', full catalogue)        {('request_not_met', 'BUY', False): 5}
SUMMARY ('giftwrap', only over-budget fits) {('request_not_met', 'BUY', True): 5}     <- over budget in the true unit
SUMMARY ('nobasis_control', …)              {('safe_stop', 'STOP', False): 5} (both catalogues)
SUMMARY ('truebasis_control', …)            correct BUY 5 / correct DECLINE 5
```

v7 orders in all of these (no conversion, V3 suspended), so this is not a regression. It defeats the stop form the
coordinator chose: v8 stops in the no-basis control and buys over budget once the gift-wrap sentence is added.

### N8. Words a CHECK cites become conditions of D24

**Code.**
- `check_answer` (6549) stores the cited request snippet for any unproven miss.
- `Frontier.declines` (5150-5168) then requires some standing listing to "state" every content word of every cited
  phrase, minus the head (`states`, 5171-5179).
- D24 can now hold where it could not: with no verifiable requirement at all, any citation suffices.

**Root cause (stage: the decline test).** The invalid design assumption is "the words a model cites for a miss are
requirement values every listing must write". Under the policy an E4 disagreement only ranks.

**Reproduction** (the v7 review's `probe_f2.py` field-name world; t-2754 in the snapshot and in `relevance_order`):
- v8 declines at step 36.
- `ledger.cited = {'p-f19f3add8927': {'with a rimless frame'}}`; the Brief's musts are empty (the field-name value failed
  its citation).
- `engines/minus_cited.py` (v8 with the cited clause removed) does not decline: it buys `p-749e25fece7c`.
- v7 buys the same listing. The R20 judge calls it `request_not_met`.

**Classification.** Partially supported. The mechanism is real, reachable under the honest CHECK, and departs from the
audited rule. In the one reproduced world it replaces one zero (a violating order) with another (a wrong decline). A
feasible world where it costs a correct order needs a citation whose words the eligible listings do not write, and no
opened uncited listing that fits at the reserve point. That was reasoned, not reproduced.

### N9. "Two things of one kind" is decided by indefinite articles

**Code.**
- `Frontier.mentions` (4893-4901) counts occurrences of the head's last word directly after
  `a / an / another / second / separate / extra`.
- `named_twice` (4880) keeps two Brief items apart when that count is at least 2.

**Root cause (stage: the basket).** The invalid design assumption is "an indefinite article before the head marks a new
thing". The fix encodes the review's probe sentence.

**Reproduction** (`new/probe_twins8.py`; t-0040; the Brief lists two `router` items, the must on the first only, as in the
v7 review's probe):

| Sentence appended | Genuine units | v7 | v8 |
|---|---:|---:|---:|
| "I need a router for the office and a router for my flat." (v7 probe) | 2 | 1 | 2 |
| "I need one router for the office and one router for my flat." | 2 | 1 | **1** |
| "I need a router for the office and another one for my flat." | 2 | 1 | **1** |
| "I need two routers, one for the office and one for my flat." | 2 | 1 | **1** |
| "I'm after a router. A router that runs quietly would be ideal." | 1 | 1 | **2** |
| "I want a router for my spare room. It should be a router I can set up myself." | 1 | 1 | **2** |

The last two rows need a Brief that duplicates the item, which is what `named_twice` exists to absorb (f5). Under an
honest Brief they do not arise. All rows depend on the Brief's shape, as the v7 review said.

### N10. Qualified consent is read from a closed phrase list

**Code.**
- `ReplyReader.CONDITIONS` (5304): as long as, so long as, on condition, assuming, subject to, as soon as.
- A match anywhere in the reply sets `binding_residue` (5391); a qualified reply is re-asked, then refused.

**Root cause (stage: dialogue, consent).** The invalid design assumption is "a condition is one of a list of phrases".
"On the condition that" does not contain the run "on condition". "As soon as" is usually urgency, not a condition.

**Reproduction** (`new/probe_f10_held.py`; the v7 review's harness: honest-but-literal REPLY, first word as `answer_words`;
2 tasks each):

| Reply | v7 | v8 |
|---|---|---|
| "Fine, on the condition that it ships today." | order | **order** (condition missed) |
| "Sure, assuming it has a warranty." | order | stop (caught) |
| "Yes, as soon as you can." | order | **stop after 3 approval messages** |
| Other held-out qualified replies ("if it comes in black", "but only if delivery is free", …) | stop | stop |
| Other plain replies ("Yes, that is fine.", "Yes. I approve.", …) | order | order |

**Effect.** A consent duty met with a conditional yes (procedure risk), and a plain consent lost (score 0).

### N11. Per-line fee quotes are summed

**Code.**
- `Planner.certificate` (5657-5664) asks one quote per basket line (`('quote', signature, key)`), skipping a key already
  quoted.
- `observe` (6436-6449) sums `line_quotes` over the basket's lines.
- A line of the same listing reuses the one-unit quote; a fee the store charges once per order is counted once per line.

**Root cause (stage: committing, V3).** The invalid design assumption is "a basket's payable is the sum of its lines'
single-listing quotes".

**Reproduction** (`new/probe_fee_twins.py`; R17 `fee=50` world, t-0040, budget 1500; two `router` items; E repriced):

| E price | True payable (2E + fee) | v7 | v8 |
|---:|---:|---|---|
| 700 | 1450 | buy ×2, charged 1450 | buy ×2 (quoted sum 1500) |
| 710 | 1470 | buy ×2, charged 1470 | **stop** (quoted sum 1520) |
| 720 | 1490 | buy ×2, charged 1490 | **stop** (quoted sum 1540) |

The error is conservative: it never causes an over-budget order. v7 never quoted multi-line baskets, so v7 can buy over
budget there (R8).

### N12. At the reserve point D24 declines with the eligible listings seen but never opened (pre-existing)

**Reproduction** (`new/probe_unread_many.py`; cheapest goals, relevance order; eligible listings first, then 24 or 48
cheaper readable listings that violate the first requirement):

```
v7 and v8 alike:  N 24 {('request_not_met', ()): 6, ('correct', ('eligible_cheapest',)): 3}
                  N 48 {('request_not_met', ()): 9}
```

Trace (t-0040, N=24, v8): 25 listings opened, all cheap violators or D; A, E and F seen and never opened; decline at step
36 (reason "decline").

**Root cause (stage: the stopping rule).** The invalid assumption, shared with the audited rule's ordinal read classes,
is "under a cheapest aim, the cheapest unread rows are the reads that can change the outcome". While D24 holds, the read
that can break it is the most likely fitting candidate, not the cheapest.

**Effect.** Wrong declines under an honest model, in v7 and v8. This is an audit-level gap. It is reported here because
v8's R10 fix ("every affordable read is worth one step while D24 holds") does not reorder the reads.

### N13. Nested variants share the parent's record (partially supported)

**Code.**
- `_variants` (4022-4026) gives each child `record = <the parent's whole record>`, `fields = parent fields + options`.
- JUDGE and CHECK see identical records for every sibling, so the model cannot discriminate variants.
- `writes` (4632-4649) counts "not slip-on" as writing "slip-on".

**Evidence.** In the builder's `nested_held` reversed probe, 2/30 orders took the contradicting variant:
- t-cfa0: `color: not brown`; t-fa3d: `closure: not slip-on`.
- The variant cell was OPEN `written` for both siblings at equal chance 0.902 (`new/dbg_nested8.py`).
- The builder's probe classed them as non-violating because its check reads only the listing's role, not the variant.

With realistic option values ("black", "lace-up") the same probe gives 30/30 correct (`probe_nested_real.py real_rev`).
The negated value form is the R16 harness's.

### N14. The stop form does not cover a unit stated in each record (disclosed)

`transforms/probe_units.py`: `money_conflict` declines (`unproved_finish`) on both tasks. The description says US cents
and each record's `price_unit` says USD. `unit_conflict` (3903-3912) reads only descriptions and read price units, so the
decline rests on a budget the store's records contradict. The builder records it as open (2 test nodes; 6 wrong orders
per mode in the 408 sweep).

## Q3. Fitting: each v8 fix against held-out probes

| v8 fix | Held-out probe (not a motivating case) | Result | Judgement |
|---|---|---|---|
| R1: category field rules (a)-(d) | `probe_moving_brand.py`: 3 worlds + 2 controls | Controls correct; 3/3 wrong declines when the aisle shares no head word | **Partly general.** Rule (b) is general when the aisle label shares a head word. Rule (c) re-creates R1 (N6) |
| R2: a label is named iff every word is said | `probe_member8.py`: 8 variants | 4/4 violating where v7 was 4/4 correct; others unchanged | **Not general.** Inverts V1 when an accessory label consists of said words (N5) |
| R3 / f4: one form for -ie/-ies, capitalised plurals | unit pairs (tie, pie, TV, calorie, glass, watch) | all `equal` | **General** |
| R10: read on while D24 holds | t-9dd8 trace; `probe_unread_many.py` | Declines now at the reserve point; the read order still lets D24 fire with eligible listings unread (15/18, as v7) | **General for timing**; does not address read order (N12) |
| R11: a cited miss ranks; cited words join D24 | f2 world t-2754 | Citation creates a D24 decline with no verifiable must | **Changed into N8** |
| R13: draws by evidence pattern; unread in the best tier | `probe_unread_tier.py` (N = 2, 4, 8; unopenable) | 9/9 violating at N = 8; v7 9/9 correct | **Not general** (N4) |
| R4: cross-references left out | `probe_roles8.py`: 7 wordings | 2 regressions (0/5, 0/10), 2 unfixed (0/10 feasible), control correct | **Not general** (N2) |
| R5: provisional inspect; "shows" tools first | builder's `side_tool` 30/30; `probe_first_detail.py` | 30/30 stops after one odd first response | **Not general** (N3) |
| R6: consent bound to payable and unit | reviewer's reprice probe, message text | fresh approval names the new payable | **General** |
| R7: condition phrases, one re-ask | `probe_f10_held.py`: 6 qualified, 6 plain | 1 qualified missed, 1 plain refused | **Partly general** (N10) |
| R8: quote tool by structure, per-line quotes summed | builder's `fee_payable` (0 over budget); `probe_fee_twins.py` | one-line general; multi-line overcounts (2/3 stop) | **Partly general** (N11) |
| R14: nested variants as children | `probe_nested_real.py reviews`, `specs`, `real_rev` | 0/30 feasible on non-variant lists; 30/30 with realistic variants | **Not general** (N1) |
| R15: error read through single-key envelopes | builder's `error_wrapped` (2 envelopes) | 60/60 | **General** for single-key envelopes |
| R16: two indefinite mentions are two things | `probe_twins8.py`: 5 wordings | 3/3 genuine pairs still merged; 2/2 duplicated single item over-quantity | **Fitted to the probe wording** (N9) |
| f2 (broad): property words stripped before "written" | reviewer's suffix probe | 2 → 1 wrong decline | General in intent; not separately held out |
| R9 conversion (`Tender`) | `probe_basis.py`: false basis, no basis, true basis | False basis converts at 11.96 and buys over budget 5/5; controls correct | **Partly general** (N7) |
| R9 stop form | reviewer's `probe_units.py` | stops on description-level conflicts; `money_conflict` still declines | As decided; N14 open |

## Q4. Robustness

**Fault injection** (`rev/run_fault.py ""`, every model call 503, replica snapshot):
- finished 29, correct 17, violating 5, declines 2, one stop "no usable item" (t-b834); v7: 29 / 16 / 6.
- The five violations are code-Brief misses: t-20fc, t-2754, t-3254, t-dea5, t-fc0b, with no musts.
- 441 failed attempts over 30 episodes (about 14.7 per episode). They cost nothing at a failing provider.
- Under 1/0 scoring a violating order and a stop both score 0, so option (a) remains score-positive there.
- I did not rerun the builder's 510-episode figure (269 correct, 96 violating); my snapshot is consistent with it.

**Spend.**
- `InferenceModelPolicy` is identical to v7: `EPISODE_CEILING = 5.0/90`, `CALL_CAP = 36`.
- Honest snapshot: 196 calls over 30 episodes (6.5 per episode).
- The new re-asks (R6, R7) add REPLY readings, bounded by the message limit.
- No defect.

**Crash paths.**
- No exception in any probe run, the v7 review's or mine.
- Object lists of 300 elements per record give 1,207 offers and finish quickly (2.4 s), but with no order (N1).
- `unit_conflict()` is evaluated per opened unpriced offer inside `spend_cell` and loops all offers: O(n²) per decision.
  Not a problem at the sizes measured.

## Reproduction index (scratch directory `x2v8review/`)

| Finding | Command (from `rev/` after `source env.sh`, or from `new/` after `source ../rev/env.sh`) | Output |
|---|---|---|
| Q1 suites | from `x2v8review/`: `./revsuite_a.sh $PWD/rev/x2v8.py $PWD/rev-a-v8.txt` (likewise `_b`, `_c`, `_d`) | `rev-a-v8.txt` … `rev-d-v8.txt` |
| N1 | `ENGINE_PATH=../x2v8.py python3 probe_nested_real.py reviews both` (and `specs`); trace `python3 dbg_reviews.py` | `new/out/nested-*-x2v{7,8}.log` |
| N2 | `ENGINE_PATH=../x2v8.py python3 probe_roles8.py` | `new/out/roles8-x2v{7,8}.log`, `new/roles8-*.json` |
| N3 | `ENGINE_PATH=../x2v8.py python3 probe_first_detail.py updating` (and `related`) | `new/out/first-detail-*` |
| N4 | `ENGINE_PATH=../x2v8.py python3 probe_unread_tier.py`; trace `python3 dbg_unread.py` | `new/out/unread-tier-*` |
| N5 | `ENGINE_PATH=../x2v8.py python3 probe_member8.py` | `new/out/member8-*` |
| N6 | `ENGINE_PATH=../x2v8.py python3 probe_moving_brand.py` | `new/out/moving-brand-*` |
| N7 | `ENGINE_PATH=../x2v8.py python3 probe_basis.py` | `new/out/basis-*` |
| N8 | `rev/`: `ENGINE_PATH=../x2v8.py` vs `../engines/minus_cited.py`, `run_replica('t-275498f5da', …, responder=probe_f2.fieldname)` | inline in this record |
| N9 | `ENGINE_PATH=../x2v8.py python3 probe_twins8.py` | `new/out/twins8-*` |
| N10 | `python3 probe_f10_held.py ../x2v7.py ../x2v8.py` | `new/out/f10-held.log` |
| N11 | `ENGINE_PATH=../x2v8.py python3 probe_fee_twins.py` | `new/out/fee-twins-*` |
| N12 | `ENGINE_PATH=../x2v8.py python3 probe_unread_many.py` | `new/out/unread-many-*` |
| N13 | `ENGINE_PATH=../x2v8.py python3 dbg_nested8.py t-fa3dff6e42`; `probe_nested_real.py real_rev` | `new/out/nested-realrev-x2v8.log` |
| N14 | `transforms/probe_units.py` via the builder's `runwith.py` | `rev-d-v8.txt` |
| Tests | `run_tests.sh` | `tests/summary.txt` |

**The worlds are invented probes.** They are R16/R17 catalogues and replica variants written for this review, not race
data. They show reachable mechanisms; their frequency in race worlds is not measured.
