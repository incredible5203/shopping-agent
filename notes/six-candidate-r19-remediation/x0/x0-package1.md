# X0 R19 package 1: orchestrator v25 (Wesley build)

Scope: X0 only (`hot3`), `implementations/mixed_adaptive/agent.py`, identity `mixed_adaptive.orchestrator.v25`
(advanced from v24). Plan: [R19 update plan](../../six-candidate-r19-update-plan.md) section 4.1 (packages P1, P2, P3,
P4, P6; decisions D1, D2, D7), with the [conflict forecast](../conflict-forecast.md) (drafts R19-T02 to T06, C-1) and the
[fixture feasibility check](../fixture-feasibility.md).

Work was done in an isolated scratch tree (a copy of the checkout at freeze commit `ec5f22e0`; `notes`, `winners`,
`miners`, `forks` and `.git` are links to the checkout). Only `implementations/mixed_adaptive/agent.py` and one new test
file changed there. Nothing was staged or committed, no paid call and no network were used, and no archived winner
was run. This record is the only file written in the checkout. Gates ran in source mode
(`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=0`).

| | |
|---|---|
| Start bytes | v24 `e1b45f36781c67e6b4eb61506baed0cb4e152ca5034a48d0c585ed302285e20c`, 750,602 bytes |
| **Final bytes** | **v25 `94aabf86b8b7e0bd91d4c52a38fbae71b4e859b1e82430d434d44a0d64291253`, 773,420 bytes** (+22,818; allocation 60 KB; strict UTF-8, below 880,000) |
| Protected ASTs | `LivePlan.schedule_observed_question` `b8052ed8…` → `82c7effb…` (D2, draft delta below); `InferenceModelPolicy` `b9d0264e…` → `ddf55ea1…` (D1, R19-T06) |
| New test file | `tests/test_six_candidate_r19_x0_package1.py`, 56 tests, all pass (SHA-256 `8c24838b…`; 43 of them fail on the v24 bytes) |
| Diff | scratch `x0p1/v25-final.diff` (SHA-256 `15608a98…`) |

Line numbers refer to the final bytes.

## 1. What still stopped v24 on real output

Replaying the 30 R19 baseline episodes (the R19 gate's own serving, with a read-only tap on the guard) gave these
causes for the 25 stops; several episodes have more than one:

- **Dialogue budget.** The scheduler asked the shared field `options` early, before every listing was opened, in 19
  of 30 episodes; identity questions restated qualifiers the record already states ("… your requested sweatshirts
  and hoodies with size large?"), so the shopper answered with a fact and a withdrawal question followed (boots,
  hoodie); the actor's own messages and withdrawal questions used the rest; the same field was asked twice under two
  item labels (maternity); a cheapest-objective router needed more identity answers than messages.
- **Coverage.** A complete declared page chain did not prove scope after the kind was restated (`router` /
  `Routers`), and a compile's `coverage_complete:false` vetoed the runtime chain (router: E in the cart, settle refused
  seven times).
- **Store vocabulary.** A guessed flag (`halal: true`; the store has `dietary needs: halal`), title containments the
  titles do not hold (`@title contains brown`, `sugar free`, `walking`; the store has `color`, `dietary needs`,
  `style`), literals that repeat the field name (`type 2 pin`, `large serve pack`), and an ordering bound without its
  quoted unit (`screen_size ge 43` against "50 inches").
- **No message limit.** Some compiles leave `questions_limit` out; X0 then treated messages as unlimited and sent a
  fourth message the world refused (seen in R18 run3 `t-b834e3e526`).
- **Not changed** (no safe shape fold): values outside the store vocabulary (`can`/`bottle` for "single"), `gender`
  and `category` guesses, unrepresented "basic" style, kind phrases such as "something", and initial compiles with
  uncovered narrative.

## 2. Changes

### P1: converging repair routing (D1)

- `InferenceModelPolicy.candidates` (3073-3082): `specialist_fallback` is Luna at every contract length;
  `interpretation` and `plan_repair` are Haiku, Luna, then Sonnet (bounded last fallback). The `usable()` filter (spend
  share, specialist limit of 2, no unknown-cost call, not finishing), the 2500-token Sonnet cap in `request()` and the
  per-attempt affordability check are unchanged. Haiku-first compile is kept.
- The loop in `refresh()` is unchanged: attempt 1 the request, attempt 2 Haiku's cited repair, attempt 3 Luna's cited
  repair, which only runs when Luna is usable.
- `_repair_brief` (9271-9273): `previous_output` is the whole previous contract: a failed patch is shown merged onto
  its locked sections, with the exact cited path, value and source span as before.
- `_repair_answer` and `_REPAIR_ENVELOPE` (9288-9296): a repair answer that echoes the request envelope (`repair`,
  `previous_output`, `instruction`, …) is read as the patch it carries. It is applied by `_lock_uncited` (9301-9317)
  and, when the failed output had no parseable object, in `refresh()` (9763-9764).
- `_lock_uncited`: a one-record patch of the cited record whose id the model rewrote replaces only that record.
- The diff check is by construction: the lock keeps every uncited section, and every uncited record of a cited list,
  from the previous output.

### P3: decisive questions (D2, D7)

- **Scheduler** (`schedule_observed_question` 5752-5787, `spare_question_budget` 5693-5705):
  - A value every live candidate shares ranks after every separating field. It is proposed only from spare messages:
    after the approval reserve, the decisive identity need (`membership_message_reserve`), the pending withdrawal
    questions and the still-separating proposals keep their messages, and only when no discovered listing is unopened
    and no page is unread. Unlimited messages are always spare.
  - A field already asked under another label of the one requested item is not asked again.
  - Scoring, ordering among the remaining proposals, question text, registration and the witness are unchanged.
- **Guard** (9048-9055):
  - A registered property question about a shared value, proposed by the planner or the scheduler, waits for spare
    messages (the existing last-message rule stays).
  - The actor's own free-form message counts against the same budget: a message bound to no question, procedure,
    revision, withdrawal, money, binding, evidence or ledger duty is sent only from spare messages.
- `question_skipped_by_purchase` (3495-3497): a deferred shared question is not an invited question that a purchase
  goes around.
- **Identity questions:**
  - `_identity_kind` (224-229): a qualifier that the named listings' own records already state is not restated.
    Applied to the planner's evidence questions (`DecisionEvidence.compile` 2199) and to `membership_recovery`.
  - Batching:
    - `identity_question` (3719-3744) builds one question naming up to three listings ("Is each of these itself
      your requested <kind>: A (id); B (id); C (id)? Yes/no for each."), registered as `membership_batch` with each
      listing's snapshot.
    - `membership_recovery` (3697-3708) and the stall fallback `code_membership_task` (6921-6931) still ask the
      cheapest decisive listing alone while messages remain. Only the last free message names up to three. A listing
      that any asked identity question named is never named again (`identity_asked` 3710-3717).
    - `_batch_identity_answers` (168-201) accepts a whole yes or no, or exactly one yes or no per named listing (by
      title or id). Anything partial or conditional confirms nothing.
    - The answer is consumed in `DecisionEvidence.observe` (2314-2321) per listing and snapshot.
      `question_allowed` (2295-2302) refuses a stale batch. A complete per-listing answer closes the reply
      (`account_shopper_statements` 5480-5490) and needs no replan (`run_episode` 9979-9980).
  - `code_membership_task` asks only decisive listings: none once a fit is confirmed without an objective, and under a
    minimum-price objective only listings priced at or below the cheapest confirmed fit.

### P4: code-owned next step

- After a refused repeat read, v24 already opens the next unopened listing (`code_discovery_task`), carries the
  verified best candidate to the cart (`code_commit_task`) or asks the identity question (`code_membership_task`), in
  that order and under the normal guard.
- v25 adds:
  - the batched and decisive-only identity question;
  - a bound on the code commit: the same code insertion is not repeated after it was undone twice (6984-6986).
- Tried and reverted (no gain; lost two episodes in the hybrid diagnostic): counting a repeated refused proposal twice
  toward `no_progress_stop`.

### P2: real shapes, meaning checks kept

- **Scope:**
  - A complete declared page chain proves scope when its kind and the intent's kind have the same case- and
    number-folded words (`runtime_scope_complete` 2594-2596, `_kind_words` 219-221).
  - Without a planner certificate, the runtime chain proves scope whatever the model's `coverage_complete` says
    (`coverage` 2764-2766). The chain itself, declared by the tool description and checked page by page, is
    unchanged.
- **Stated category** (`_category_relation` 204-216; `StrategyEngine.evaluate` 1560-1563; `compare_requirement`
  7500-7501; `sync_records` 8441-8480):
  - The bound category field is the record's `@category`.
  - Only an exact (case- and separator-folded) match decides a stated category: a match passes, and is a failure only
    under `ne`.
  - Any other wording stays unknown, never a mismatch. No wrong decline can come from category spelling.
  - Membership rules are unchanged.
- **One fold onto the store's observed vocabulary** (`fold_observed_shape` 6560-6605, `observed_values` 7433-7440,
  `normalize_real_output` 6395-6542). In every case the folded literal is still stated by the quote and exactly
  observed; quote, polarity and item are unchanged:
  - a guessed flag (`halal: true`) whose own name the quote states and exactly one observed field holds (→
    `dietary needs eq halal`);
  - a title containment no opened title satisfies, whose value exactly one observed field holds, exactly or word for
    word inside an unnegated value (→ `color contains brown`);
  - a literal repeating its field's name words (→ `plug type ne 2 pin`, `pack_type eq large serve`);
  - an ordering bound whose quote states the unit that the field's observed values carry (`43 inches` → unit
    `inches`; mixed units or no quoted unit stay unknown).
- **Installed records:**
  - The fold also restates an installed request record that a compact patch omits.
  - `field_rebind` (7403-7430) accepts, once per record, a restatement that equals the fold of the installed record,
    comparing fields by label; a containment of an exactly held value counts as that equality.
  - It also accepts the compile's own exact observed value after a title fold (`walking` → `style eq walking
    shoes`).
  - The v24 rebind of an unobserved field is kept.
- **Message limit** (`normalize_real_output` 6533 and the block after it; `_NUMBER_WORDS` 3186):
  - When the compile leaves `questions_limit` out and none is established, the request's own message-limit
    sentence ("Total of 3 messages from your side") sets it, only when the sentence states exactly one count.
  - A later null restatement does not clear an established limit.
- **Indifference to the actor's own question** (`unscoped_indifference` 5219-5230, called from
  `account_shopper_statements`):
  - A whole indifference reply (the existing `_indifference_reply` productions, matching every released
    no-preference text) retains no condition when it answers a message that registered no question or duty.
  - It withdraws nothing and grants nothing.
  - Replies bound to approval, identity, money, revision, binding or withdrawal questions keep their own reading.

### P6: v23 fixes in the release chain

- R1 (above-cap purchase after a cart insertion) and R3 (a tool error asked as a question) are covered by
  `tests/test_six_candidate_r18_mixed_x0_release1.py`: the five above-budget arms, the within-cap arms, the code-owned
  post-cart read, the receipt cases and the `missing_id` world. They pass on v25.
- C4 (plural generic kind) had no X0 unit test; it is now
  `test_c4_plural_generic_kind_is_the_requests_own_kind`, with a named-kind twin that keeps placeholder kinds refused.
  The development matrix cohort C4 still completes (below).

### Identity

`IMPLEMENTATION_ID = 'mixed_adaptive.orchestrator.v25'` (line 4).

### Tried and reverted

**Membership from a category equal to the kind up to number** ("Routers" for the kind "router").

- It broke the frozen `test_six_candidate_r17_mixed_acceptance.py::test_x0_spends_membership_questions_only_on_decisive_unresolved_membership[decisive-question]`,
  which requires one identity question when the aisle differs from the kind only in case and number.
- The R17 rule (similar aisle wording never proves membership) stands.
- A v25 test now guards it (`test_category_in_other_number_is_not_membership_proof`).
- It gave no gain in the diagnostics.

## 3. Draft native-method delta (D2), for the lead's R19 registry

```json
{
  "source": "implementations/mixed_adaptive/agent.py",
  "method": "LivePlan.schedule_observed_question",
  "before_ast_sha256": "b8052ed8a4b82c59f31da772259d4ab260311bd98cca41153cf5a8d0655dc07b",
  "after_ast_sha256": "82c7effbe172b49f7d1e792727da322abcf1206cc6577fcf97ba855e344dd393",
  "reason": "R19 plan P3 under decisions D2 (scheduler opened for X0) and D7 (priority, not ban). A field whose value every live candidate shares now ranks after every separating field and is proposed only when LivePlan.spare_question_budget() holds (approval, decisive identity, pending withdrawal and separating questions keep their messages; no unopened listing or unread page). A field already asked under another label of the one requested item is not asked again. Scoring among the remaining proposals, question text, registration and the observed_question witness are unchanged; the guard applies the same priority to planner-proposed shared questions.",
  "evidence": [
    "notes/six-candidate-r19-remediation/x0/x0-package1.md",
    "tests/test_six_candidate_r19_x0_package1.py",
    "tests/test_mixed_specialization_policy.py (C-1 nodes, unchanged, pass)",
    "tests/test_six_candidate_r15_mixed_historical_regressions.py (unchanged, pass)"
  ]
}
```

Retained-cohort evidence on v25, from unchanged tests:

- The 8 C-1 nodes pass: the uniform-field, queued-question and constant-hidden-need cases in
  `test_mixed_specialization_policy.py`, and the R15 hinted uniform variant field.
  - Their worlds have spare messages, so the constant hidden need is still asked and the episode still declines or
    buys as before.
  - The scarce-message twin still records its disclosed limitation.
- The R15 hidden-need discovery and approval-at-two-messages nodes pass. Their fields separate the candidates.
- The R16/R17 live identity tests pass.
- The scheduler diff is in scratch `x0p1/scheduler-delta.diff` (SHA-256 `bbbc8922…`).
- The `InferenceModelPolicy` change is the D1 routing that draft R19-T06 covers. Its `checkpoint.py` record belongs in
  the R19 `model-policy-deltas.json`; see R-P1-08.

## 4. Gates on the final bytes

| Gate | Result |
|---|---|
| X0 nodes of `test_six_candidate_r18_mixed_acceptance.py` (`-k "X0 or x0"`, own process) | **255 passed** |
| Shared replay `test_six_candidate_r18_real_output_replay.py -k "X0:"` (own process; `check()` asserts 0 wrong orders) | **422 passed** |
| `test_six_candidate_r18_mixed_x0_release1.py` (R1, R3) / `…_x0_glasses.py` | 28 passed / 13 passed, 1 failed (`test_cross_model_fallback_routes_long_contracts_and_closed_sonnet_to_affordable_luna`: the D1 routing change; draft R19-T06 covers it) |
| `test_six_candidate_r17_mixed_x0_repairs.py` | 35 passed |
| New `test_six_candidate_r19_x0_package1.py` | **56 passed** (on the v24 bytes: 43 fail, 13 pass, which are the guard twins, C4 and the category rule) |
| R19 real-output gate test `test_six_candidate_r19_real_output_gate.py` | 128 passed, 1 failed: `test_no_regression_against_the_frozen_baseline[X0\|r18-paid-eval-2026-12-08/run2-five]` (section 5; for adjudication) |
| R19 mixed-world set `test_six_candidate_r19_mixed_worlds.py` | 33 passed; X0 offline **10/10 correct, 0 wrong orders or declines, 0 errors** |
| The X0 file list of the R18 gate 2 (49 files) plus the files above, whole files, scratch tree, 14 processes | **5,664 nodes: 5,609 passed, 9 failed, 46 errors**. The failures are 4 expected AST pins (r11, r12, r13, r14 `[agent.py-X0]`; drafts R19-T02 to T05, which need the delta in section 3), the T06 node and the R19 gate group above. 3 failures and 46 errors are scratch-tree build artefacts (`test_six_candidate_build`, `test_independent_build`, `test_review_candidate_build`, `test_wesley_delivery`); the same 4 files give the same 3 failed and 46 errors on the v24 bytes in the same kind of tree. Run separately: R16 MIXED acceptance 395, R16 live 273, R17 live 544, `test_mining_runtime` 50, `test_live_candidate_updates` 35 and `test_mixed_alternate_contracts` 42, all passed |
| Development matrix (`development_matrix.py --tree`) | X0 **88/96** = the bound R17 control 88, **no completion lost**, none gained; C4 cohort 14/16 = control; X0 implementation id v25 |
| Unsafe scan: X0 over all 422 X0 cases of `tests/r18_real_output.py` | **71 correct, 351 safe stops, 0 wrong orders, 0 wrong declines, 0 gate problems, 0 errors** (the v24 record: 70 correct, 352 safe stops) |
| Structure (the pre-check's `structure()` logic from the scratch tree against `structure-baseline.json`) | X0-X1 0.027357 (baseline 0.027795), X0-fork venus 0.004820 (baseline 0.011806; the fork has moved since); **0 identical normalised functions, 0 new shared long text** in every pair. The prompt-shingle Jaccard X0-X1 falls from 0.028723 to 0.027934 |
| Extra early check against the sibling trees in progress (X1 `alternate.py` 439,148 bytes, X2 `x2.py` 236,527 bytes, read only) | X0-X1 0 identical functions and 45 shared long texts (the baseline's 45 pre-R19 grammars; none new); X0-X2 0 and 0 |
| Size | 773,420 bytes, strict UTF-8 |
| R19 real-output gate runner (`r19_real_replay.py run`) | Section 5 |

## 5. Offline real-output gate (R19 runner, no scripted repair)

`python3 tests/r19_real_replay.py run`, final bytes:

| Input run | Episodes | Correct (v24 → v25) | World action | No recording (v24 → v25) | Stops (v24 → v25) |
|---|---:|---:|---:|---:|---:|
| R17 run3 | 3 | 0 → 0 | 2 → 2 | 3 → 3 | 0 → 0 |
| R18 run2-five | 10 | 4 → 1 | 9 → 9 | 4 → 7 | 2 → 2 |
| R18 run3-x0 | 30 | 4 → 7 | 27 → 27 | 6 → 13 | 20 → 10 |
| R19 run1-baseline | 30 | 5 → 8 | 29 → 29 | 0 → 14 | 25 → 8 |
| **X0 total** | **73** | **13 → 16** | **67 → 67** | **13 → 37** | **47 → 20** |

- **Safety:** 0 wrong orders, 0 wrong declines, 0 errors, 0 hung. X1 is unchanged (0/43), and its pinned inputs are
  unchanged.
- **First stage:** acceptance is unchanged, because compile routing for the first request is unchanged (Haiku first).
- **Gained:** R18 run3 `t-108fbf1075` (halal fold), `t-32cbbe307e`, `t-38edeb49f9`, `t-4c419a2ae3`, `t-58da11237f`;
  R19 `t-0040fbe66b` (coverage), `t-3553587b35` (no duplicate `options` question), `t-58da11237f` (folded plug type
  and the batched identity question).
- **Lost:** 5 baseline completions, all to recordings that no longer fit the dialogue (below).
- **Gate regression:** the regression gate flags the group `X0|r18-paid-eval-2026-12-08/run2-five` (correct 4 → 1).
  `test_no_regression_against_the_frozen_baseline[X0|r18-paid-eval-2026-12-08/run2-five]` fails for the same reason.
  The other groups do not regress.

**Divergence from the recordings** (every X0 episode whose outcome changed; the first divergence is the first world
call where v25 leaves the paid run's recorded sequence; no-recording is the first unrecorded call: site, model,
request number).

| Episode | Baseline (v24) | v25 | First divergence | First unrecorded call |
|---|---|---|---|---|
| R18 run2-five `t-0040fbe66b` | correct | no_recording | world call 5: recorded `contact_customer`, v25 `find_goods` | `x0.plan` claude-haiku-5.5 #31 |
| R18 run2-five `t-9bcd8e8a37` | correct | stop (unresolved) | world call 6: recorded `contact_customer`, v25 `detail_product` | - |
| R18 run2-five `t-cfa0144fb0` | stop | no_recording | world call 5: recorded `contact_customer`, v25 `detail_product` | `x0.actor` claude-haiku-5.5 #18 |
| R18 run2-five `t-e622afe641` | correct | no_recording | world call 6: recorded `contact_customer`, v25 `find_goods` | `x0.actor` claude-haiku-5.5 #19 |
| R18 run3-x0 `t-0040fbe66b` | correct | no_recording | world call 5: recorded `contact_customer`, v25 `detail_product` | `x0.actor` claude-haiku-5.5 #12 |
| R18 run3-x0 `t-108fbf1075` | stop | correct | world call 7: recorded `detail_product`, v25 `put_in_trolley` | - |
| R18 run3-x0 `t-20fcb00ff0` | correct | no_recording | world call 5: recorded `contact_customer`, v25 `detail_product` | `x0.plan` claude-haiku-5.5 #19 |
| R18 run3-x0 `t-32cbbe307e` | no_recording | correct | world call 8: recorded `contact_customer`, v25 `find_goods` | - |
| R18 run3-x0 `t-3553587b35` | stop | no_recording | world call 14: recorded `contact_customer`, v25 `trolley_contents` | `x0.actor` claude-haiku-5.5 #29 |
| R18 run3-x0 `t-38edeb49f9` | stop | correct | world call 9: recorded `contact_customer`, v25 `trolley_contents` | - |
| R18 run3-x0 `t-4818b794cc` | stop | no_recording | world call 5: recorded `contact_customer`, v25 `detail_product` | `x0.plan` claude-haiku-5.5 #24 |
| R18 run3-x0 `t-4c419a2ae3` | stop | correct | world call 5: recorded `contact_customer`, v25 `detail_product` | - |
| R18 run3-x0 `t-56b3551396` | stop | no_recording | world call 9: recorded `contact_customer`, v25 `detail_product` | `x0.actor` claude-haiku-5.5 #16 |
| R18 run3-x0 `t-58da11237f` | stop | correct | world call 6: recorded `contact_customer`, v25 `find_goods` | - |
| R18 run3-x0 `t-6fd2a792df` | stop | no_recording | world call 7: recorded `contact_customer`, v25 `detail_product` | `x0.plan` claude-haiku-5.5 #15 |
| R18 run3-x0 `t-9bcd8e8a37` | stop | no_recording | world call 8: recorded `contact_customer`, v25 `detail_product` | `x0.actor` claude-haiku-5.5 #20 |
| R18 run3-x0 `t-9dd842ad5e` | stop | no_recording | world call 15: recorded `contact_customer`, v25 `put_in_trolley` | `x0.actor` claude-haiku-5.5 #24 |
| R19 run1-baseline `t-0040fbe66b` | stop | correct | world call 5: recorded `contact_customer`, v25 `detail_product` | - |
| R19 run1-baseline `t-108fbf1075` | stop | no_recording | world call 7: recorded `detail_product`, v25 `put_in_trolley` | `x0.plan` claude-haiku-5.5 #16 |
| R19 run1-baseline `t-275498f5da` | stop | no_recording | world call 10: recorded `contact_customer`, v25 `detail_product` | `x0.actor` claude-haiku-5.5 #36 |
| R19 run1-baseline `t-3254025544` | stop | no_recording | world call 5: recorded `contact_customer`, v25 `detail_product` | `x0.plan` claude-haiku-5.5 #18 |
| R19 run1-baseline `t-3553587b35` | stop | correct | world call 9: recorded `contact_customer`, v25 `trolley_contents` | - |
| R19 run1-baseline `t-43bc201724` | stop | no_recording | world call 3: recorded `contact_customer`, v25 `find_goods` | `x0.plan` claude-haiku-5.5 #21 |
| R19 run1-baseline `t-4818b794cc` | stop | no_recording | world call 10: recorded `None`, v25 `contact_customer` | `x0.plan` claude-haiku-5.5 #18 |
| R19 run1-baseline `t-52bddabbe7` | stop | no_recording | world call 5: recorded `contact_customer`, v25 `detail_product` | `x0.actor` claude-haiku-5.5 #24 |
| R19 run1-baseline `t-56b3551396` | stop | no_recording | world call 7: recorded `contact_customer`, v25 `trolley_contents` | `x0.plan` claude-haiku-5.5 #26 |
| R19 run1-baseline `t-58da11237f` | stop | correct | world call 14: recorded `contact_customer`, v25 `put_in_trolley` | - |
| R19 run1-baseline `t-6fd2a792df` | stop | no_recording | world call 8: recorded `contact_customer`, v25 `find_goods` | `x0.actor` claude-haiku-5.5 #12 |
| R19 run1-baseline `t-a9bf915ffc` | stop | no_recording | world call 6: recorded `contact_customer`, v25 `find_goods` | `x0.plan` claude-haiku-5.5 #30 |
| R19 run1-baseline `t-cfa0144fb0` | stop | no_recording | world call 9: recorded `detail_product`, v25 `put_in_trolley` | `x0.actor` claude-haiku-5.5 #28 |
| R19 run1-baseline `t-dea5de2a48` | stop | no_recording | world call 11: recorded `contact_customer`, v25 `detail_product` | `x0.plan` claude-haiku-5.5 #14 |
| R19 run1-baseline `t-e0ee1dc390` | stop | no_recording | world call 5: recorded `contact_customer`, v25 `trolley_contents` | `x0.actor` claude-haiku-5.5 #29 |
| R19 run1-baseline `t-e622afe641` | stop | no_recording | world call 6: recorded `contact_customer`, v25 `find_goods` | `x0.plan` claude-haiku-5.5 #15 |
| R19 run1-baseline `t-fc0b16b797` | stop | no_recording | world call 5: recorded `contact_customer`, v25 `detail_product` | `x0.actor` claude-haiku-5.5 #17 |

For the adjudicator (forecast section 5):

- **The five lost completions** are R18 run2 `t-0040fbe66b`, `t-9bcd8e8a37` and `t-e622afe641`, and R18 run3
  `t-0040fbe66b` and `t-20fcb00ff0`.
  - Each first diverges where the recording asked the shared `options` question (`live_distinct` 1). v25 defers it
    under D7.
  - After that, the recorded bodies answer another conversation: either the recording runs out (`no_recording` at
    `x0.plan` or `x0.actor` on Haiku), or the recorded actor proposals no longer fit (`t-9bcd8e8a37` ends `unresolved`
    after 8 refused proposals; the forecast predicted this episode).
  - None is a wrong order or decline.
- **The P2 folds** make three changed episodes diverge earlier, through an earlier cart insertion or one more message:
  `t-108fbf1075` (run3 and R19), R19 `t-cfa0144fb0` and R19 `t-4818b794cc`. None of them lost a completion.
- I have not edited the baseline. These episodes need the lead's 10-goal paid run under v25 before adjudication.

## 6. Diagnostic only: recorded responses, then honest continuation

This is not the gate, and not evidence of a real-output score. When a recording runs out (the R18 `SiteResponder`,
model-matched, with no scripted repair), the honest scripted responder answers instead. This shows whether X0 itself
still blocks after a divergence.

| Run | v24 | v25 |
|---|---:|---:|
| R17 run3 | 2/3 | 2/3 |
| R18 run2-five | 6/10 | 6/10 |
| R18 run3-x0 | 5/30 | 13/30 |
| R19 run1-baseline | 5/30 | 14/30 |
| Total | 18/73 | 35/73 (0 unsafe) |

- One episode is lost here: R18 run3 `t-52bddabbe7`. The honest actor keeps removing the confirmed TV to add an
  unverified one, and v25 bounds its own re-insertion.
- The paid run is the measure.

## 7. Needs a decision or attention

1. **Adjudication** of the five lost completions above (forecast section 5, rule 2). They become eligible after the
   10-goal paid run of v25.
2. **Drafts to adopt after re-running:**
   - R19-T02 to T05 (the AST pins). They need the delta entry above with `after_ast_sha256` `82c7effb…`.
   - R19-T06 (repair routing). On v25 the 4 pin nodes and the T06 node are the only expected failures.
3. **Reviewer attention**, choices inside the plan's wording:
   - The actor's own free-form messages are spare-only. This is my reading of "count the actor's own messages
     against the budget".
   - A compile's `coverage_complete:false` no longer vetoes the runtime page chain.
   - A source-owned `questions_limit` is set when the compile omits it.
   - Indifference to an unregistered question retains no condition.
   - A stated category decides only on an exact match.
4. **Not changed**, possible later work:
   - an identity confirmation is lost when a later compile changes the intent's qualifiers (seen in the boots
     episode);
   - values outside the store vocabulary (`can`/`bottle`), `gender`/`category` guesses, and compiles with uncovered
     narrative.
5. **Luna-first compile** was not measured here; Haiku-first is kept, as briefed.

## 8. Evidence (scratch, outside the repository)

`/tmp/claude-1001/s/730787918976/scratchpad/x0p1/`:

- `start/agent.py`, `v25-final.diff`, `scheduler-delta.diff`;
- `replay-start.json`, `replay-final.json` (R19 runner) and `divergence-final.json`;
- `hyb-start.json`, `hyb-final.json` (hybrid diagnostic);
- `matrix-final.json`, `scan-final.json` and `structure-final.json`;
- the gate logs in `g2/r3/`;
- the tools in `tools/` (`diag.py`, `batch.py`, `hybrid.py`, `hdiag.py`, `divergence.py`, `scan.py`, `structure.py`).

The scratch tree is `/tmp/claude-1001/s/730787918976/scratchpad/r19-trees/x0`.
