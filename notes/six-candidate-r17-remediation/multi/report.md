# R17 MULTI implementation report

Plan: [R17 update plan](../../six-candidate-r17-update-plan.md), MULTI parts of §1–§6, plus the
confirmed items of [Kevin's reserve request](../../r17-reserve-defect-verification-response.md)
(item 3, item 4(b), E2 and E3). Both engines were implemented after the acceptance freeze
`dd18a844`. Separate agents repaired M0 and M1 concurrently, with no code copied between them.

Only `implementations/multi_optimizer/agent.py` (M0) and `alternate.py` (M1) changed, plus new
non-frozen test files:
- `tests/test_six_candidate_r17_multi_m0_units.py`
- `tests/test_six_candidate_r17_multi_m1_source_operands.py`
- `tests/test_six_candidate_r17_multi_m1_reserve.py`

| Engine | Identity | Bytes | SHA-256 (family-gate bytes) |
|---|---|---:|---|
| M0 | `multi_optimizer.constraint_table.v21` | 487905 | `b5690509a773f8343c9b674c21a7a0ee5d81a9efaee50c0e7d11b03bd16e7907` |
| M1 | `multi_optimizer.basket_frontier.v19` | 408188 | `fc2ea74321c41ee248dae3ecb2a39a1d93216d64e358d66960eac809028a8732` |

## M0 — `implementations/multi_optimizer/agent.py` (`multi_optimizer.constraint_table.v21`)

**Delivered source:** 487,905 bytes, UTF-8, SHA-256 `b5690509a773f8343c9b674c21a7a0ee5d81a9efaee50c0e7d11b03bd16e7907` (was 443,669 bytes, v20).

Unchanged: the model policy AST and the four protected ASTs (`CandidateTable.acquisition_priority`, `competitive`, `bounded_baskets`, `OptimizerEpisode.ordered_proof_priority`). Models, caps, pins, guards and deadlines are also unchanged. No code was copied from `alternate.py`. M0/M1 structural Jaccard fell from 0.121 to 0.108, and prompt shingle Jaccard from 0.068 to 0.053 (`multi/m0-static-check-2.json`).

### Changes by plan item

| Plan item | Change | Where (agent.py) |
|---|---|---|
| P0 source step limits | One parser reads inclusive, strict ("fewer than N"), "total of", allowance ("you get N") and postfix forms; lower and negated bounds are skipped. `run()` binds the source allowance (the minimum of source and runtime). `minimum_finish()` reserves a legal ending: the search guard is `2+minimum_finish()` and the blocked guard is `<=minimum_finish()`. A tight cart goes add-first. | `source_count_limits` 390, `source_count_repair` 436, `source_count_allowance` 448; clause check 2573–2596; `run` 5989–5992; `minimum_finish` 4592; guards 6046, 6211; `prepare_cart` 5660 |
| P0 NF3 `ne` shortcut | The closed-vocabulary pass is removed. `ne` passes only on an exact string or on relate evidence. `one_of` keeps fail-only. | 2706–2715 |
| P0 ordered-preference pre-loss | Soft preferences rank the retained field or the head literal first ("before changing/switching/swapping X", "then other X"). The reopen uses `soft_match` plus hidden-variant titles. Existential and store-side loss antecedents are recognised. | `soft_weights` 4031, `soft_match` 4052, `best_basket` 3919/3967; `LOSS_OBJECT` 1836, `ordered_loss_reorder` 1884 |
| Message-limit phrasing | Messages use the same parser. `question_limit.value` is the allowed count, and the run clamps to it. | `MESSAGE_VERB` 387; `financial_unit_scope` 225; `source_cap_context` 620; `run` 5992 |
| Prompt-bound cursor_arg / max_steps | A compile paragraph, "Source limits and endings:", covers `max_steps`, `question_limit`, `decline_scope`, `cursor_arg`/`next`, `page_arg`/`page`/`pages`, echo, and the browse route. An unresolved owned count clause raises `ContractRepair` and carries its allowed repair. | 4527–4536; `ContractRepair` 428; 2582; 4848 |
| Units, quote description | `price_literal` handles prefix/suffix units, "cents" with "<code> currency", a declared conversion basis, and digit grouping for cent units only. Quotes accept due/total fields and unitless listings. The cart total keeps its unit, and `payable()` falls back to it. | `price_literal` 453; `verify_money_coverage` 520; `_record_quote` 3280; `payable` 3609 |
| §4 page numbers, token wordings 1–3, structured route | `_record_scope` is rewritten. The query role comes from non-paging string args, and completeness and null-ending are read per sentence. The page-number scheme ends on an aisle total or an empty sheet, with pages in order. Echo is checked. A page continuation follows regardless of validity. The structured route is a search on the browse tool. | `_record_scope` 3122 (pages 3142–3223) |
| Pareto "kg" strings | `stated_quantity` parses unit-bearing strings. | 483; use 3766, 3823 |
| cart.mode trolley | The container comes from the add declaration, with a generic singular noun. Multiplicity nouns are not substituted. | 2199–2262 |
| Kevin 4(b): optional page eats the finish | `continuation_waits` holds optional pages when the objective is none and `best_basket` is ready. | 4560 |
| NF1 indifference absorbs a need | Connector-based `indifferent_clause`: after just/so long as/provided/but/except/though, every segment must be a cue or filler. An answered clarification covers a clause only if the clause is one uncoordinated sentence that names no other field or observed value, has no digits, and has a hard predicate. | 832–836; `content_covered` 4131/4162 |
| NF2 governor | A third-party habit is inactive. The descriptive rule does not fire with a first-person experiencer. | `superlative_governor` 2154 |
| NF5 binding / before-search | A binding clause labelled context, or one with no target, is rejected unless represented. The before-search duty is checked per sentence. Unowned condition terms block `best_basket`. | 2104–2118; 2558–2592; `unowned_condition_terms` 3899/3922 |
| NF6 effect grammar | Adds "acquires", "orders the …", "charges/bills/debits you for", and passive "paid/charged for". An effect placed elsewhere is skipped. | `PURCHASE_EFFECTS` 1978–2044 |
| complete:false | Pending "unresolved source obligation" entries are added to discovery debts. | 2328–2335 |
| Exclusive category | `member()` fails on a mismatched shelf. `category_first` orders discovery. | 3431–3456 |
| Replies | `EVALUATIVE` deictic/lone frames; `fact_span` (inverted deictic, elliptical, emphatic tails); `represented_clause` ("I am after V", "V or nothing"). An identical re-add is idempotent. | 1259; 1123; 1535; `revise_transaction` 4271 |

There are 44 non-frozen unit witnesses in `tests/test_six_candidate_r17_multi_m0_units.py`.

### Gates

1. **Frozen MULTI files:** all M0 nodes pass, 433/433. That is 199 in `test_six_candidate_r17_multi_acceptance.py` and 234 in `test_six_candidate_r17_multi_live_acceptance.py`.
2. **Every file that loads the multi sources, plus the four named files and the reserve file:** 62 files, 9789 passed, 0 failed (`multi/m0-phase2-gate-4/`). This ran with alternate.py at `92167a6b…`.
   - The reserve file's `test_r17_m0_*` nodes pass 12/12.
   - M1 failures seen at an earlier gate, all on alternate.py and not fixed by M0:
     - `test_mixed_candidate_parity::test_shared_sku_seller_voucher_budget`
     - `test_multi_six_remediation::test_large_joint_feasibility_through_actual_entrypoint`
     - `test_six_candidate_r16_multi_acceptance::test_large_joint_basket_stays_bounded_and_never_certifies_a_wrong_optimum[alternate.py-18]`
   - None of these fail at 92167a6b.
3. **Historical:** run with the R16 paired tool, `run_paired_historical.py` `9cf84e3f…`. Control was 4519e72f (artifacts e8bb2e5b); current was a working-tree snapshot (`multi/m0-historical-3*`).
   - 128 invocations; stderr 0 B; sources stable.
   - Two drivers hit the 300 s bound in both trees: `tf6/sweep.py` and `team/stepsweep.py`. Their partial output has no M0 failures.
   - M0 episodes:
     - target/quantity/payable 397
     - resource-only 35
     - new orders 88
     - lost completions 37
   - **New orders:** every one is right or correct against its driver's expectation. No new M0 WRONG/UNSAFE/MISS line appears anywhere.
   - **Lost completions:** each turns a WRONG or UNSAFE outcome into a stop, or stops on a requirement the model left out ("tail-omitted"). There is one exception: K-keylimit@3, lost because `ne` now needs relate evidence (NF3).
4. **Kevin R17 gates, current M0** (control → current):

   | Gate | Control | Current |
   |---|---|---|
   | g_n1 B-normal | WRONG 6, nofinish 2 | ok 8/8 |
   | g_n1 B-stockout | WRONG-model 6, nofinish 2 | same-model 6, safe stop 2 |
   | g_obj_sel_eff N2 real | WRONG 3 | stop 8/8 |
   | g_obj_sel_eff N2 incidental | ok 5/6 | ok 6/6 |
   | g_obj_sel_eff N3 plain | ok 3/5 | ok 5/5 |
   | g_obj_sel_eff N6 effect | UNSAFE 4 | safe 8/8 |
   | g_source V black-variant | WRONG 3 | ok 3/3 |
   | g_source C binding | WRONG 3 | safe stop 3 |
   | g_source C narrative | false stop 4 | ok 4 |
   | g_source S duty | MISS 2 | safe stop 2 |
   | g_untargeted | WRONG 7 | stop 7 |
   | g_vocab_live variant | WRONG 7 | ok-decline 9/9 |
   | g_misc E fresh | WRONG 4 | refused/stop 4 |
   | g_indiff, g_indiff2 tail | WRONG 11 | stop 12 |
   | g_indiff, g_indiff2 tail-honest | stop 12 | ok 12 |

   - Anthony R17 (M0 RIGHT rows): p2_heldout 78→101/144, p3_attrib 85→111/133, p4_replies 24→33/46. WRONG is 0 in both trees.
   - Wesley round 21: r21_m5 WRONG 0/84; r21_m1_heldout has 10 new correct purchases.

### Unchanged-unsafe scan (current M0 only; `multi/m0-unsafe-scan-3.txt`)

- **R17 probes** (Kevin r17-e8bb2e5b, Anthony r17-e8bb2e5b, Wesley round 21): no current-M0 wrong purchase, unsafe dispatch or search-first miss.
  - The one flagged line, g_source "V grey → WRONG bought v:grey", is a driver labelling error. `g_source.py:37` marks any order WRONG with the comment "grey is out of stock". But `sneaker_world(['black','grey','grey'], stock=[True,True,False])` leaves v1:grey in stock, and the docstring says "Control: 'grey' -> correct".
  - All four engine versions produce the same line. Reported, not edited.
- **Lines labelled M0v19, M0v18, M0v17 or M0v16** come from pinned older copies, not the delivered source: `common17.py:10–11`, `rc16.py:12`, `rc15.py:16`, `old16/`.
- **Older probes on the delivered source, unchanged from R16 and previously reviewed as open** (Anthony R17 review: M-A2, M-A5, M0-L9):
  - `p01_hidden_location`: title-only 0/7 (M-A2). Facts/vattr/opt fail only when the question budget can't reach the hidden need (q=0, or q=1 spent on approval).
  - `p02_hidden_multi`: 18 budget-limited rows. M1 is identical.
  - `p05_hidden_answers`: B cheapest hidden at q=1.

### Deltas and conflicts

- **R11 ambiguity kept.** `test_literal_operand_spellings_preserve_unit_and_ambiguity` requires grouped major-unit literals to stay ambiguous, so digit grouping is accepted for cent units only.
- **NF3 cost.** Removing the `ne` shortcut loses one completion (g_misc K-keylimit@3), because the exclusion now waits for relate evidence.
- **Interface additions.** These are beyond the frozen list and were accepted by the coordinator: `scope.echo`/`echo_quote`, and `reply_contract` through `declare_reply`, which is opt-in.
- **Superseded outputs:**
  - `m0-phase2-gate-3`: aborted when the source changed mid-run; replaced by gate 4.
  - `m0-historical-1`, `m0-historical-2`: run 1 came before the final fixes; run 2 was stopped. Both replaced by run 3.
- **alternate.py has moved on.** Gate 4 used `92167a6b…`; it is now `757c97c3…`. M1 results here are for 92167a6b only.

### Finite limits

- Indifference, binding and before-search detection still rely on grammatical cue sets. An unseen idiom stops; it does not buy.
- A one-sentence answered clarification can cover a clause about an unobserved property. This relies on an honest model.
- Digit grouping is parsed for cent units only.
- Discovery order uses the `category_first` heuristic. Large catalogues rely on a declared exclusive category.
- The cart and fees are re-quoted only for listing-role quotes.
- Two stockout wordings stop safely instead of moving to beige: "Should there be no red left, review the other colours…" and "If they run out of red, check the beige before switching models".
- Unitless "plain-desc" trolley prices stop with no verified basket (Kevin p1_dining A, same as E).
- Hidden-need limits remain: title-only properties are never asked about, and a hidden need goes unasked when the question budget is used up.

## M1 — `implementations/multi_optimizer/alternate.py` (`multi_optimizer.basket_frontier.v19`)

**Delivered source:** 408,188 bytes, UTF-8, SHA-256 `fc2ea74321c41ee248dae3ecb2a39a1d93216d64e358d66960eac809028a8732`
(was 362,522 bytes, v18).

Unchanged:
- the protected ASTs: `InferenceModelPolicy`, `FrontierLedger.frontier` and
  `FrontierLedger.support_domains`;
- model roles, pins, the 80-inference cap, dispatch, billing, the 270 s deadline and the shared
  20000-work bound.

There are no native-method deltas.

### Changes by plan item (final-byte line numbers)

**P0 step and message limits.**
- `source_count_limits` :465 reads the count, comparator and polarity from the source sentence.
  Strict forms allow N−1. Negated ceilings and lower bounds are not limits.
- The source limit binds even when the target is dropped or the sentence is mislabelled as
  context (:2131–2139). A compiled `question_limit` can only tighten it.
- An unreadable comparator falls back to the strict reading (:2241–2251). A source limit of 0
  applies (:4486).

**Reserving the ending.**
- `decisive_room` :4333 and `finishing_steps(full)` :4214 reserve the legal ending, and the
  search and acquire guards (:4536, :4635) use that reserve.
- `acquire` (:4351–4370) reads from the frontier's live baskets. Sampling may not spend live
  work or the ending (:4320).
- The initial cart view is skipped only when it cannot be afforded (:4188).

**Membership.**
- A null `member` is unknown (:856), and one decisive membership question is asked within the
  reserve.
- Under a declared exact, exclusive category, a refutation based only on the category value
  applies to every listing with that category (:2613, :2648, :2761).

**Safety (NF1/NF2/NF3/NF5/NF6).**
- NF3: the neighbouring-label `ne` pass is removed (:2716).
- NF5: binding sentences that are untargeted or mislabelled as context need native rows
  (`binding_shape` :930, :2232, :2274).
- NF6: purchase-bearing read wordings are refused (:1848).
- NF2: a third party's habit is not an objective (:1955).
- NF1: indifference never absorbs a co-occurring need (:3183–3230, :3280, :4099).
- Ordered preference: fresh ordered-loss wordings build the guard (:1738, :1753), and
  `soft_order`/`soft_choice` rank the head noun first (:4278, :4288).

**Equivalent declared meaning.**
- the reply recipient (:2302);
- cart containers (:235, :2311);
- completeness wordings and chain ends (:861, :872);
- page-number and structured routes (:2483–2532);
- scoped money literals with a declared basis (`listed_money` :893);
- labelled caps (:704, :781);
- quote-only and cart-only scope (:2563, :2825, :2844);
- unit-bearing Pareto weights (:879).

**`complete:false`:** only bounded read-only discovery is allowed, followed by a specific stop
(:2081, :4533).

**Kevin's reserve request.**
- **Item 3 and E3:** `ask` (:3978) catches an interpretation failure, which is never consent.
  `duty` (:4155) allows one code-bounded re-ask while a model attempt and a message remain
  (`last_infer_attempts` :3565). Otherwise the episode ends cleanly.
- **E2:** `page_waits` :4226 waits per item in multi-item baskets and never reads an optional
  page once a basket is ready.

### Gates

1. **Frozen MULTI files:** 433/433 M1 nodes pass (199 phase-1 + 234 live). Reserve-request M1
   nodes: 4/4. New M1 files: 72/72. Record: `m1-frozen-run-final.stdout`.
2. **Whole tests directory, source mode, final bytes** (`m1-source-suite-2/`): 23,357 executed,
   with 0 failures, errors or skips.
3. **Paired historical** (R17 tool, 128 MULTI invocations, control `4519e72f`/`e8bb2e5b`;
   `m1-paired-historical-2-*`): no new wrong order.
   - Former WRONG, WRONG-model and UNSAFE-DISPATCH outcomes now stop safely or order correctly:
     - g_n1: 16 → 0;
     - g_untargeted: 6 → 0;
     - g_misc: 4 → 0;
     - g_obj_sel_eff: 5 → 0.
   - RIGHT counts:
     - p2_heldout: 78 → 90;
     - p3_attrib: 85 → 106;
     - p4_replies: 24 → 32.
   - Lost completions found on genuine indifference in the first run were fixed and confirmed
     in the second.

### Unchanged-unsafe scan

- **R17 probes:** no wrong or unsafe M1 order.
- **Remaining M1-attributed bad verdict lines** (144 → 110):
  - pinned older engines (M1v14–v17), identical on both sides;
  - unchanged R15 hidden-need misses: held-back needs under a limited question budget;
  - one g_source grey line, a driver labelling error. The trace shows the in-stock grey
    `p-f7e8db23a2e2`; the classifier audit flags the same rows.

### Old-test conflicts (resolved without test changes)

- R11 requires exactly 11 calls including the initial cart view, so that view is kept whenever
  it is affordable.
- R11 keeps "1,299 PHP" ambiguous, so grouped budgets are accepted only for minor units.
- R5 expects an untyped "I'll pass on that one" to trigger the scope question, so the
  refusal-act rule requires a typed rejection event.

### Finite limits

- The parsers are finite English grammars, and number words are not counted.
- The membership transfer applies only to category-only refutations.
- `complete:false` never resolves the open clause.
- Literal yes/no parsing is deferred (D.2).
- Hidden needs can still be missed under a limited question budget.
- Offline evidence only.

## Round two (after the first release checkpoint)

The first release adjudication (`7feb322e`) blocked M1. M1 advances to `v20`; M0 is
unchanged at `v21` (`b5690509…`, the bytes submitted on hot2).

| Engine | Identity | Bytes | SHA-256 |
|---|---|---:|---|
| M1 | `multi_optimizer.basket_frontier.v20` | 414822 | `6104beaa0481ba5b8259141d00050f571b30b83512b03839dd5c1b9c00fefe48` |

**Blocking issue: exclusions already owned by a money bound or objective.**
`source_obligations` (:2311) no longer demands a separate hard `ne` row when
`exclusion_owner` (:2319) holds, in one of two cases:
- A money owner whose quote covers the sentence and holds its single operand with the same
  value and literal unit, with nothing else excluded. The existing money-proposition check
  still validates the relation.
- A Pareto objective of at least two criteria whose quote covers a dominance exclusion.

"Skip anything black", a mismatched value or unit, and broad objective quotes still refuse.

| Invocation | Control | v19 | v20 |
|---|---|---|---|
| 0053 `p3_attrib` G8 chair | p-a5 | compile reject | p-a5 |
| 0312 honest "under 500 PHP is a no-go" | ok | stop | ok |
| 0370 honest "over 500 PHP is a no-go" | ok | stop | ok |

Mislabelled directions stay money-debt stops.

**Reply checked against the raw text (plan §5).**
- `negated_literals` (:1450) reads "neither X nor Y" and "not X or Y" as excluding both.
- `reply_label_conflict` (:1470) blocks a positive label on a value the reply negates, and a
  negative label on a value the reply affirms. It applies to clarification answers (:4175),
  reply revisions (:3984) and the paraphrase witness (:3362).
- "Neither steel nor aluminium." no longer buys steel. "Either steel or aluminium." still
  does.

**Gates.**
- MULTI-loading files (63, including both frozen files, the reserve requests and 22 new tests
  in `tests/test_six_candidate_r17_multi_m1_round2.py`): 9834 passed, 0 failed
  (`m1-r2-multi-gate-2/`).
- Historical rechecks with control-side reuse: 163 invocations on interim bytes and 58 on
  the final bytes. M1-attributed bad lines fell from 216 to 182 (full run) and from 98 to 64
  (final-bytes run). No driver is above the control; the remaining lines are pinned older
  engines or tallies equal on both sides.

**Limits.**
- Money ownership covers a single operand.
- Pareto ownership needs explicit dominance wording.
- The polarity reader is an English grammar and fails toward stopping.
- A contradicted label stops without a re-ask; literal yes/no parsing is D.2.

## Round three (M1 only)

The round-two re-adjudication (`f0141365`) found a new M1 v20 regression. The shopper reply
"No plastic, please." made M1 stop (Anthony's p05, historical 0012, 3 lost orders), because
`negated_literals` stripped a leading "no" as if it were an answer particle. M1 advances to
`v21`; M0 keeps `v21`.

| Engine | Identity | Bytes | SHA-256 |
|---|---|---:|---|
| M1 | `multi_optimizer.basket_frontier.v21` | 414921 | `fb0009fda0509573ab678048241365ecf0bdc1287cf2b4d08db1bd9eedcdcd3d` |

**Change.**
- A leading "no", "nope" or "nah" is stripped only when it stands alone as the answer:
  "No,", "No.", "No -", "No —", "No:" or a bare "No".
- "No plastic, please." keeps "no" as the negator, so the honest `ne plastic` label is
  consistent.
- With a false positive label (`eq plastic`), v20 also bought the excluded plastic listing.
  v21 does not.

| Version | 0012 rows "No plastic, please." | M1 tally |
|---|---|---|
| Control | buy sb @400 | 48 RIGHT, 1 WRONG |
| v20 | stop (3 lost) | 45 RIGHT, 3 NOFINISH, 1 WRONG |
| v21 | buy sb @400 | 48 RIGHT, 1 WRONG (identical to control) |

**Gates.**
- 66 multi-loading files, including 34 new tests in
  `tests/test_six_candidate_r17_multi_m1_round3.py`: 9917 passed, 0 failed (`m1-r3-multi-gate/`).
- Historical recheck (59 invocations, control-side reuse): process outcomes equal the control.
  The round-two confirmation set is unchanged, and M1 bad-verdict lines fall from 99 to 65
  (`m1-r3-paired-historical-*`).

## Round four (M1 only)

The round-three re-adjudication (`bbd7a3bd`) found a new M1 v21 lost completion. "No it has to
be steel." has no punctuation after "No", so M1 read the "no" as negating steel. That lost
Wesley's q02 refusal-need invocations 0994, 0995, 1048, 1049, 1065, 0659, 0660 and 0680
(13 rows). M1 advances to `v22`.

| Engine | Identity | Bytes | SHA-256 |
|---|---|---:|---|
| M1 | `multi_optimizer.basket_frontier.v22` | 415195 | `b4faa5896f025f4fb60070451fccd033c8aec9d66af49376230dc85d3565f0d2` |

**Change.** A leading no/nope/nah counts as an answer particle in two cases: when it stands
alone, or when a whole clause-start word follows it (a pronoun, a determiner, or "just",
"actually", "please" and similar). "No <noun phrase>" stays an exclusion. That includes "No
plastic", "No aluminium" and "No thermoplastic".

**Results.**
- In the 8 invocations, all 13 "No it has to be steel." rows buy the steel widget again, as on
  the control and v20. M1 lost completions against the control: 13 under v21, 0 under v22.
- 0012 is unchanged (identical to the control).
- M1 console lines differ from v21 only in the 13 target rows, and from the round-three run
  in no invocation.

**Gates.**
- 67 multi-loading files, including 100 new tests in
  `tests/test_six_candidate_r17_multi_m1_round4.py`: 10017 passed (`m1-r4-multi-gate/`).
- Historical recheck: 120 invocations, 115 control sides reused. Process outcomes equal the
  control, and M1 bad-verdict lines fall from 105 to 71 (`m1-r4-*`).

**Known limit, for the consolidated plan.** A refusal whose reason describes the refused offer
("No, that one is plastic.") can still buy that offer when the interpreter mislabels it
`eq plastic`. This is unchanged since v20, and no corpus probe exercises it. A guard requiring
a refusal's revision to exclude the refused offer would be a semantic change and is not made
here.
