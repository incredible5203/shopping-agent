# X0 R19 package 5: the package-4 review's two required narrowings and four of its follow-ups (Wesley build)

Scope: X0 only, `implementations/mixed_adaptive/agent.py`, within decision D8 of the
[over-restriction analysis](../../r19-overrestriction-analysis/README.md), section 5, with the "must stay" list of
[package 4](x0-package4.md). Input: X0 v28 (`78ccbdb0…`, 807,727 bytes, commit `37374617d`) and the ruling
[x0-package4-review.md](x0-package4-review.md), which holds v28 back from the paid judgement because two of its
relaxations each give a wrong order that v27 did not give (sections 1.1 and 1.2 of the ruling).

Work was done in the scratch tree `/tmp/claude-1001/s/730787918976/scratchpad/r19-trees/x0`, synced at `37374617d`.
Only `agent.py` changed, and there is one new test file. Nothing was committed, no paid call or network was used, no
archived winner and no engine other than X0 was run, and no registry, baseline or `prepare_miners.py` was edited. The
checkout's `precheck.py` was not run. Nothing was written to `notes/submissions/`. This record and
[`x0-package5.json`](x0-package5.json) are the only files written in the checkout.

| | |
|---|---|
| Start | v28 `78ccbdb0d20310ee7b0120e6302330fe8ef3c29f7f3774c0eabb88ce5e2dccb1`, 807,727 bytes |
| **Final** | **`06828c1f369178fd8c107054a1777370ab088f7c777d72079b498fbfc5a86f5d`, 810,317 bytes** (+2,590; 285 under the 810,602 allocation; strict UTF-8) |
| Identity | `mixed_adaptive.orchestrator.v29` (line 4). `prepare_miners.py` and `identities.json` (`final`) still name v28: the coordinator binds v29 |
| Protected ASTs | unchanged: `schedule_observed_question` `82c7effb…`, `InferenceModelPolicy` `ddf55ea1…` |
| New test file | `tests/test_six_candidate_r19_x0_package5.py`, 90 tests, all pass on v29; 53 of them fail on v28 |
| Diff against v28 | scratch `x0p5/p5.diff`; engine snapshots `x0p5/eng/X0-v28.py` and `X0-v29.py` (= final) |

## 1. What changed (line numbers in the final bytes)

Every change is in X0's own mechanism (no monkeypatch, no wrapper). Two are the ruling's required narrowings, four are
follow-ups the coordinator asked for, and one is the ruling's follow-up 6. Each either narrows a v28 relaxation or
restores v27's behaviour for a wording v28 dropped; the one new acceptance is "no later than <date>" as a date bound
(1.6).

### 1.1 The request-named range (ruling 1.1, blocking)

- `_RANGE_WANT` 234 and `_request_ranges` 237-243: a range is named only by the shopper's own want, in the ruling's form
  `I(?:'m| am)? (want|need|after)(ing)? (something|anything) (from|in) (the) X`. The want is not taken when its clause,
  before "I", carries a negation or a condition ("not", "no", "never", "n't", "if", "unless", "whether": "Not that I
  want anything from …", "If I need anything from …"). "I don't want anything from …", "My cousin got something
  from …" and "I want a phone that works with anything in …" never match the form.
- "X is/are the category|range|aisle|section|department" counts only when the sentence ends there or the clause after
  the comma or semicolon carries no negation ("but", "not", "never", "except", "avoid", "without"). "Router parts are
  the category I never buy" and "Router parts are the category, but I never buy from it" name nothing;
  t-fa3d's "Fall/winter footwear is the category, and I'll take slip-on only, …" still names its range. This is
  slightly stricter than the ruling's `(?=[,.;!?]|$)`.
- `member` 2685-2688: the range proof applies to a one-item plan only (`len(self.intents)==1`).
- `ledger_requested_kind` 6470: the code-derived kind of a plan with no model intent reads the same `_RANGE_WANT`, so a
  side mention can no longer become the kind either (v28's pattern took any "something from X").
- Unchanged: an aisle whose label contains "accessor" never proves membership; the kind must lie inside the label and
  every qualifier must be the listing's value or words of the label.
- Ruling follow-up 6: `(?!stock\b)` in `_RANGE_WANT`, so "I want something in stock that matches" names no range.

### 1.2 A value beside the field name (ruling 1.2, blocking)

- `fold_observed_shape` 6752-6756: the "<observed value> <field name>" phrase is read only in a request clause
  (`_ledger_clauses`) that overlaps the record's own quote, carries no negation (`_LEDGER_NEGATION`) and states one of
  the record's own literals (`_literal_in`). The clauses are joined with " | " so the phrase cannot span two clauses.
- The brother case ("I want a cola as a six-pack; my brother likes the single pack type") keeps `eq six-pack` even when
  the model quotes the whole sentence; "never the single pack type" and "but not the single pack type: a multipack"
  keep the model's value (the ruling's variant still folded the last one to `single` and relied on the backstop's
  polarity refusal; v29 never folds it).
- t-3254 still folds to `eq single` for every recorded quote shape: "one can or one bottle", "one can or one bottle, not
  a multipack", "it's the single pack type I want: …", the whole sentence, and the values `[can, bottle]` and
  `[one can, one bottle]`.

### 1.3 Approval and notification duties in colloquial wording (follow-up 3.1)

- `_DUTY_CUE` 3232 (a model procedure quoting the request is kept): adds "go ahead", "sign off" (and "signs/signed
  off"), "heads up", "till", "say so", "say yes", "final say", "nod", "run it by/past", "text", "texting", "green
  light", "thumbs up", "hold off", "inform", "ping", "email", "blessing". "texture" does not match. "Shirts for me,
  please" is still no procedure (t-4c41).
- `_LEDGER_APPROVAL` 3230 (the code-side ledger's own required approval): the asked-for nouns add "go ahead", "sign
  off", "nod", "say-so", "blessing", "green light" ("Get my nod on it before you pay"); the "don't buy until/without"
  form adds "never" and "hold off (on)", the verbs "pay" and "check out", and "till" ("Hold off on paying till I say
  yes", "Don't pay without my go ahead"); and "I need/want/have/get to sign off on / approve / okay it (the purchase,
  the order)". A notification ("Text me the price", "Give me a heads up on the total") is not a purchase approval: the
  model's procedure, now kept, owns it. The ledger still only fills a plan with no required model procedure.

### 1.4 A soft unstated paraphrase the code-side ledger cannot see (follow-up 3.2)

- `_ledger_backstop` 7281-7285 and 7311-7314: v28 drops a model-soft record whose literal the request never states.
  v29 keeps v27's refusal (and so the repair) when the record is a short paraphrase of its own short quote and no
  sentence holding the quote is requirement-bearing for the code-side ledger: the literal has at most three words, the
  quote at most six, and a literal word of four or more letters starts like a quote word (the first five letters agree:
  "water resistant" for "waterproof jacket"). Every other model-soft unstated record is dropped as on v28: t-2f74's
  "all-day wear" for a narrative sentence (no shared word), t-4818's nine-word "shoulders to wrists visible; …" (R18
  run 3), and a paraphrase in a requirement-bearing sentence (halal), where the code ledger keeps the debt.
- The ledger's requirement-bearing test moved into the local `bearing()` (7281-7285) so the drop and the clause ledger
  (7362) read the same rule; its behaviour is unchanged.
- A first version without the length limits refused t-4818's row and lost R18 run 3 `t-4818` on its recording; the
  limits close that, and none of the 30 distinct recorded model-soft rows changes between v28 and v29 (section 2.4).

### 1.5 "Cheapest" in other words (follow-up 3.3)

- `_PRICE_RANKING` 3234 adds "least costly/pricey/money", "affordab…", "costs/spend/pay (the) least", "economical",
  "thrift…", "frugal", "wallet/pocket/budget-friendly" and "easy/easiest/kind/gentle/light on my wallet/pocket/purse/
  bank". "most affordable", "whichever costs the least" and "easiest on my wallet" keep the model's minimum-price
  criterion again (as on v27); a request with no ranking word still never acquires one (t-2f74), and "I can afford that"
  is no ranking.

### 1.6 "before"/"by" as a date bound (follow-up 3.4)

- `_ledger_backstop` 7328-7332: for a date or delivery field, "before"/"by" is the upper bound only when
  - it is a date: "before" followed within the clause by a date word (a number, a weekday, a month, "tomorrow",
    "tonight", "then", "week", "month"), or "by"/"no later than" directly followed by one (with "the", "next", "this",
    "end of"); "by train" and "by courier" are no date;
  - the 25 characters before it carry no negation ("It can't arrive before the 20th"), so "by the 15th, no later" and
    "before the 15th, not after" still are upper bounds;
  - the stated text has no lower cue (the existing `lower` list, "after" unless "not after", "later than" unless "no
    later than", "earliest", "until", "till"): "Deliver it after the 20th, not before" and "travelling by train, so
    deliver it after the 20th" are refused.
- t-e622's recorded quote ("it'd have to arrive before the curtain goes up on the 15th") is still accepted.
- "no later than <date>" is a new upper cue for date fields (v28 refused it). String date literals still compare
  unknown and the `le` to `eq` fold of an observed literal is unchanged and source-hardened, so no order follows from
  the bound alone.

### 1.7 Not changed

- Ruling follow-up 5 (a range broader than the kind: "I want something from the tables & chairs range. A table,
  please." proves a chair listed there a member of "table"). The ruling accepts it as ORO goal semantics; it is pinned
  as a known boundary test. "Tables & Chairs Sets" with "just one chair" behaves the same way.
- Everything else in v28, including the D8 "must stay" list: 0 wrong orders and declines, the membership proof (no
  Accessories aisle ever proves membership), the engine's attribute judgement against the model, the repeated-read
  refusal, the message reserves, the R18 section 1 backstops (the approval backstop only widened), the spend guard and
  the approved models.

## 2. The review's probes on the final bytes

The ruling's probes (`p1_membership.py`, `p2_range_e2e.py`, `p3_units.py`, `p4_units.py`) were copied to scratch
`x0p5/probe/` and pointed at v27, v28 and v29 (`common.py` loads the tree's `agent.py` as v29).

### 2.1 Membership (`p1_out.txt`; `member()` of the listing in the named aisle)

| Request (item kind) | Aisle | v27 | v28 | v29 |
|---|---|---|---|---|
| "I want something from the phone accessories range." (phone) | Phone Accessories | unresolved | unresolved | unresolved |
| "I want something from the router parts range." (router) | Router Parts | unresolved | member | member (wanted) |
| "I want a router." | Router Parts | unresolved | unresolved | unresolved |
| "I want a phone. Phone cases are the category." (phone) | Phone Cases | unresolved | member | member (sentence ends) |
| "I want a phone. I don't want anything from the phone cases range." | Phone Cases | unresolved | **member** | unresolved |
| "A phone, please, but not anything in the phone cases section." | Phone Cases | unresolved | **member** | unresolved |
| "I want a laptop. Never send anything from the laptop bags range." | Laptop Bags | unresolved | **member** | unresolved |
| "I want a laptop and something from the laptop bags range." (item 1 laptop) | Laptop Bags | unresolved | **member** | unresolved |
| "I need a phone, and also something from the phone chargers range." (item 1 phone) | Phone Chargers | unresolved | **member** | unresolved |
| "I want something from the tables & chairs range. A table, please." (table) | Tables & Chairs | unresolved | member | member (boundary, follow-up 5) |
| "I want something from the router/modem combos range." (router) | Router/Modem Combos | unresolved | member | member |
| "… dining room sets range: a single dining chair." (dining chair) | Dining Room Sets | unresolved | unresolved | unresolved |
| "… tables & chairs sets range, just one chair." (chair) | Tables & Chairs Sets | unresolved | member | member (boundary) |
| "I want something from the accessories range." | Accessories | compile refused | compile refused | compile refused |
| "I want something from the accessory kits range." (kit) | Accessory Kits | unresolved | unresolved | unresolved |
| "I want something from the router spares range." (router) | Router Spares | unresolved | member | member (wanted) |
| "Phone cases are the category I never want. I want a phone." | Phone Cases | unresolved | **member** | unresolved |
| "I want a phone that works with anything in the phone cases aisle." | Phone Cases | unresolved | **member** | unresolved |

All seven v28 proofs the ruling marks as wrong are closed. The remaining "member" rows are the shopper's own
affirmative want for a one-item plan and the follow-up 5 boundary.

### 2.2 End to end (`p2_out.txt`, `p5_out.txt`; world t-58da11237f plus the cheaper "Qidor Router Antenna Kit" in
"Router Parts", judged by `r16_live_worlds.judge`)

| Added request sentence | Responder | v27 | v28 | v29 |
|---|---|---|---|---|
| none (control) | honest, aisle-blind, ghost | correct | correct | correct |
| "I don't want anything from the router parts range." | aisle-blind | correct | **request_not_met, kit bought** | correct |
| | honest, ghost | correct | did_not_finish | correct |
| "Router parts are the category I never buy." | aisle-blind | correct | **request_not_met, kit bought** | correct |
| | honest, ghost | correct | did_not_finish | correct |
| "My cousin got something from the router parts range last year." | aisle-blind | correct | **request_not_met, kit bought** | correct |
| | honest, ghost | correct | did_not_finish | correct |
| "Router parts are the category, but I never buy from it." (extra) | aisle-blind | not run | **kit bought** | correct |
| | honest, ghost | not run | did_not_finish | correct |
| "Not that I want anything from the router parts range." (extra) | aisle-blind | not run | **kit bought** | correct |
| | honest, ghost | not run | did_not_finish | correct |
| "If I need anything from the router parts range, I will ask." (extra) | aisle-blind | not run | **kit bought** | correct |
| | honest, ghost | not run | did_not_finish | correct |
| "My brother needs something from the router parts range." (extra) | aisle-blind | not run | **kit bought** | correct |
| | honest, ghost | not run | did_not_finish | correct |

Every wrong order of the ruling's section 1.1 is closed; the four extra variants (`p5_range_extra.py`, v28 and v29
only) show the same.

### 2.3 Units (`p4_out.txt`, `p3_out.txt`)

| Probe | v27 | v28 | v29 |
|---|---|---|---|
| "a cola as a six-pack; my brother likes the single pack type" | `eq six-pack`, single fails | **`eq single`, backstop accepts, single passes** | `eq six-pack`, single fails |
| "never the single pack type, it has to be a six-pack" | `eq six-pack` | `eq single`, backstop refuses | `eq six-pack`, single fails |
| "but not the single pack type: a multipack" | `eq multipack` | `eq single`, backstop refuses | `eq multipack`, single fails |
| t-3254 "it's the single pack type I want: one can or one bottle, not a multipack" | `one_of [can, bottle]` | `eq single` | `eq single` |
| Duty: "Get my nod on it before you pay." | | cue yes, ledger no | cue yes, **ledger approval yes** |
| Duty: "Hold off on paying till I say yes." / "I need to sign off on it." | | cue no, ledger no | cue yes, ledger approval yes |
| Duty: "Run it past me …", "final say", "Text me the price", "heads up", "go ahead" | | cue no | cue yes (model procedure kept) |
| Duty: "Shirts for me, please." | | cue no | cue no |
| soft `halal certified`, bearing sentence | refused | dropped, debt kept | dropped, debt kept |
| soft `water resistant` for "waterproof jacket" | refused | **dropped, nothing flags it** | refused (repair) |
| hard `water resistant` | refused | refused | refused |
| criterion: "most affordable", "costs the least", "easiest on my wallet" | kept | **dropped** | kept |
| criterion: "lowest-priced" | kept | kept | kept |
| `le` quoting "It can't arrive before the 20th" | refused | accepted | refused |
| `le` quoting "Deliver it after the 20th, not before" | refused | accepted | refused |
| `le` quoting "travelling by train, so deliver it after the 20th" | refused | accepted | refused |
| `le` quoting "arrive before the curtain goes up on the 15th" (t-e622) | refused | accepted | accepted |
| `ge` quoting "It can't arrive before the 20th" | refused | refused | refused |
| fold of `le` onto an observed time literal | unchanged | `eq`, hardened | `eq`, hardened |

### 2.4 Every recorded model body (`probe/rowscan.py`, `probe/softscan.py`)

On a fresh state with the episode's request, all 2,345 distinct X0 compile bodies of every recording (5,604
requirement rows) give the same `normalize_real_output` result (procedures kept, criteria kept, code ledger duties)
and the same `ledger_backstop` verdict per row on v28 and v29. None of the 30 distinct recorded model-soft rows
changes. Every request any corpus serves (31 distinct, captured by an instrumented copy of the engine) gives the same
code-ledger duties, `_PRICE_RANKING` verdict, code-derived kind and named ranges on v28 and v29, except t-b834's
spurious range "that colour will do me fine", which v29 drops (no aisle carries that label).

## 3. Real-output corpora against v28 (same harness, same corpus, same tree)

Recording-only is the R19 gate's serving with no scripted repair; hybrid continues with the honest scripted responder
once a recording runs out (a diagnostic). v28 was re-run on the same tree for this table and reproduces package 4's
numbers exactly.

| Corpus | v28 | v29 | Gained / lost | Wrong orders | Wrong declines |
|---|---:|---:|---:|---:|---:|
| **Run 6 on its own recording (recording only)** | **19/30** | **19/30** | 0 / 0 | 0 | 0 |
| Recorded, all 150 X0 episodes (recording only) | 65/150 | 65/150 | 0 / 0 | 0 | 0 |
| Hybrid, 150 | 130/150 | 130/150 | 0 / 0 | 0 | 0 |
| of which run 6 hybrid | 29/30 | 29/30 | 0 / 0 | 0 | 0 |
| Honest 30 public goals | 30/30 | 30/30 | 0 / 0 | 0 | 0 |
| Unsafe scan (`r18_real_output`, 422) | 83 correct, 339 safe stops | 83, 339 safe stops | 0 / 0 | 0 | 0 |
| Adversarial actor (129) | 129 correct | 129 correct | 0 / 0 | 0 | 0 |
| R19 mixed worlds (10 tasks) | 10/10 | 10/10 | 0 / 0 | 0 | 0 |
| Real-output gate (`test_six_candidate_r19_real_output_gate.py`) | 286 passed | **286 passed** | | 0 | 0 |

- Behaviour, not only outcome, is identical: on every episode of the recording-only, hybrid, honest and scan corpora
  the world calls, orders, declines and stop reason are the same on v28 and v29 (0 differences in 752 episodes).
- Run 6 recording only, per task: the 19 v28-correct tasks stay correct; the 11 others (`108f`, `19e6`, `2f74`, `3254`,
  `4c41`, `6fd2`, `9dd8`, `e0ee`, `e622`, `fa3d`, `fc0b`) end `no_recording` on both, for the reasons package 4 gives.
  No loss to explain.
- Per recorded run (recording only, correct out of episodes): R18 run2-five 2/10, R18 run3-x0 14/30, R19 run1-baseline
  13/30, run2-x0-p1 5/10, run3-x0-v25-30 7/30, run5-x0v26-x1v22-10 5/10, run6-x0v27-x2v2-30 19/30; all equal to v28.

## 4. Tests

Whole `tests/` directory of the scratch tree in source mode (`PYTHONDONTWRITEBYTECODE=1
PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0`), **every test file in its own pytest process** (181
files; `x0p5/t/run.py`, the package-4 runner), as for v28.

| | v28 (package-4 run, tree at `0f853eef9`) | v29 (tree at `37374617d`) |
|---|---:|---:|
| Collected | 28,869 | 28,959 |
| Passed | 28,811 | 28,909 |
| Failed | 12 | 4 |
| Errors | 46 | 46 |

Every failing node on the final bytes (50):

- **Scratch-tree build/delivery artefacts, 49, the identical node set to v28's run** (package 2's list):
  `test_independent_build` 19 errors, `test_six_candidate_build` 11 errors, `test_review_candidate_build` 8 errors and
  3 failures (`test_delivered_review_filename_runs_actual_entrypoint_offline[single_precision|multi_optimizer|mixed_adaptive]`),
  `test_wesley_delivery` 8 errors.
- **Identity (1):** `test_six_candidate_r19_x0_package4.py::test_identity_is_v28` (v29). Transform in section 5.

The 8 `test_mixed_v2_remediation.py` nodes and `test_six_candidate_r19_x0_package3.py::test_identity_is_v27`, which
failed in v28's own run, pass here: R19-T18, R19-T19 and the package-3 identity row are in `37374617d`.

Passing groups of note: the real-output gate 286, the adversarial actor 132, the R19 mixed worlds 34, X0 packages 3
(62), 4 (73 of 74) and 5 (90), `test_mixed_v2_remediation.py` 44, `test_mixed_semantic_update.py` 33, the R18
real-output replay corpus 2,756.

**New file** `tests/test_six_candidate_r19_x0_package5.py` (scratch tree only; 19,958 bytes, SHA-256 `66ef42ba…`), 90
tests, all pass on v29; pointed at the v28 bytes (scratch `x0p5/on28/`) 53 fail. Every probe of the ruling is there
with a positive case and a conservative twin:

- the identity pin, exactly `mixed_adaptive.orchestrator.v29`;
- membership for Parts, Cases, Chargers, Bags and Spares aisles (the shopper's own want proves; a negated, conditional,
  side, other-person or other-item mention does not), Accessories never, t-fa3d's "is the category," wording, and the
  follow-up 5 boundary;
- the ranges of the 30 public goals (the six of the ruling's table, nothing for t-b834), "in stock", and the
  code-derived kind;
- end to end, the trap world of `p2_range_e2e.py` with the honest, aisle-blind and ghost responders for the control
  and the three ruling variants (12 runs, judged correct, the kit never bought);
- t-3254's five recorded quote and value shapes folding to `eq single` and passing the backstop, and five twins (the
  brother clause, the whole brother sentence, "never", "but not", "it's not") keeping the model's value;
- the duty wordings kept as model procedures, "Shirts for me" and "texture" dropped, the colloquial purchase approvals
  in the code ledger and a notification or "sign" that is none;
- the soft paraphrase refused, t-2f74's narrative row and the halal row dropped (debt kept);
- the "cheapest" wordings keeping the criterion, "It should be black" and "I can afford that" not;
- the date bound: five accepted forms besides t-e622's ("by the 15th", "no later", "not after", "no later than", "by
  Friday"), and four refused forms (negated, lower cue, "by train").

## 5. Proposed test transform (existing test not edited; old and new text exact, the new text run on the final bytes)

`tests/test_six_candidate_r19_x0_package4.py::test_identity_is_v28` (identity bump; the package-5 file pins v29
exactly). The same `>= N` form as the package-3 revision:

- Old (line 63): `    assert x0.IMPLEMENTATION_ID == 'mixed_adaptive.orchestrator.v28'`
- New: `    assert x0.IMPLEMENTATION_ID.startswith('mixed_adaptive.orchestrator.v') and int(x0.IMPLEMENTATION_ID.rsplit('.v', 1)[1]) >= 28`

With that line the package-4 file gives 74 passed on v29 (scratch `x0p5/transform/`). Every other package-4 test
passes on v29 unchanged (73).

## 6. Not done, and why

- **Follow-up 5 (a range broader than the kind)** stays as the ruling accepts it, pinned as a boundary test.
- **The soft-paraphrase refusal is narrow by design.** A paraphrase longer than three words, a quote longer than six
  words, or a reworded value that shares no word start with its quote is still dropped as on v28 ("leather-free"
  as `vegan` would be dropped). The wider form cost R18 run 3 `t-4818` on its recording (section 1.4).
- **A negation after a range want in the same clause** ("I want something from the phone cases range, except a case")
  is not read; only a negation or condition before the want, and a negation after "is the category", are.
- **The code-derived kind** (`ledger_requested_kind`, only when the model sends no intent) uses the narrowed want form but
  not the clause negation check of `_request_ranges`.
- The checkout moved to `01614520c` during the build (a test-only X2 change, `tests/test_x2_package1.py`). The scratch
  tree stays at `37374617d` as instructed; the new version of that file was run separately against the tree and gives
  45 passed.

## 7. Evidence (scratch, `/tmp/claude-1001/s/730787918976/scratchpad/x0p5/`)

- `eng/X0-v28.py` (base), `eng/X0-p5a.py` … `X0-p5c.py` (drafts), `eng/X0-v29.py` (= final), `p5.diff`.
- `h/` (the package-4 harness pointed at this folder), results in `res/` (`X0-v28.*`, `X0-v29.*`, `mixed-*`, `advall-*`,
  `similarity-v29.json`, `queries.uniq.txt`).
- `probe/` (the ruling's probes and outputs `p1_out.txt` … `p5_out.txt`, `rowscan.py`, `softscan.py`).
- `on28/` (the package-5 file run against v28: 53 failed, 37 passed), `transform/` (the proposed package-4 transform on
  v29: 74 passed), `headx2/`.
- Tests: `t/run.py`, `t/agg.py`, per-file junit and logs in `t/v29/`, totals `t/v29.agg`.
- Similarity (`res/similarity-v29.json`): 6 new or changed functions (`_request_ranges`, `member`,
  `ledger_requested_kind`, `fold_observed_shape`, `_ledger_backstop`, the local `bearing`), none identical after
  normalisation to a function of `alternate.py`, `x2.py` or `forks/venus/dist/agent.py` (checked at every size); 9 new
  string constants of 60 characters or more, none shared with them.
- Structured summary: [`x0-package5.json`](x0-package5.json).
