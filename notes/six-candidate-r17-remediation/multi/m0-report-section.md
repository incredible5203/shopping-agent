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
