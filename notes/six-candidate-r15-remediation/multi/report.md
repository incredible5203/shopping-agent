# R15 MULTI implementation report (M1–M8)

Scope: the authorized [R15 update plan](../../six-candidate-r15-update-plan.md),
MULTI section, applied to both native engines after the prospective acceptance
freeze at `5ccaad1`. Only `implementations/multi_optimizer/agent.py` (M0) and
`alternate.py` (M1) changed, plus one new non-frozen boundary file. No builder,
review, probe, baseline, control or winner byte was edited by the family agent.
Root separately adjudicated and recorded two test corrections (below). No paid
inference, network, archived winner or restorer was used.

| Slot | Identity | Bytes (before → after) | SHA-256 |
|---|---|---:|---|
| M0 | `multi_optimizer.constraint_table.v19` | 394201 → 418296 | `b84e1d7dc3e2613e4ce1ea392cf147c0aa4d0478d93f539e2178e80989419abc` |
| M1 | `multi_optimizer.basket_frontier.v17` | 311428 → 337348 | `3decf088c75b3d9be18d38662abc1e5a91cf3dc0c9d3079669d51ff073511bfd` |

These are the family-gate bytes; the root delivery record binds the final
committed bytes. Both are readable UTF-8 below 900000 bytes, with no encoding,
eval or padding. [static-check-final.json](static-check-final.json) verifies the
unchanged `InferenceModelPolicy` ASTs and all six protected native-method ASTs
(`CandidateTable.acquisition_priority/competitive/bounded_baskets`,
`OptimizerEpisode.ordered_proof_priority`, `FrontierLedger.support_domains/frontier`).
**There is no native-method delta.** Model roles, caps, pins, billing guards,
deadlines and M1's shared 20000-work bound are unchanged.

## Changes by work package

Each repair is implemented in each engine's own parser/control design; no helper
was copied between engines. M1's previously byte-identical `explanation_requested`
was rewritten in a different form. Local MULTI-pair similarity fell from
structural Jaccard 0.143486 / 31 identical normalized function pairs to 0.130130 /
28. This is a local metric only, not a server verdict.

**M1 retained reply arguments.** Value-bearing selection frames (parenthetical
apposition, `X it is`, `X for me`, `X is/would be my pick`, `X suits me`, a bare
value beside a beneficiary cell) own an exact argument scope, so they take the
exact-withdrawal route and a meaning-only Yes cannot discharge them. A confirmed
withdrawal also resolves the cell's closed shell. An explicit comment disposition
(`That was just a comment …`) resolves only the registered fragment, and only
when every other clause is a closed act; any new clause rejects it.
- M0: `frame_nominal`/`selection_value_frames` (agent.py:873–960), residual row
  (:3573), `withdraw_unowned_arguments` (:4664), `comment_disposition` (:1206) with
  its need-detail and coverage uses.
- M1: shell-subtraction `value_run`/`appositive_values` with the `SHELL_TAIL`
  grammar (alternate.py:1104–1180), residual row (:2823), emptied cells in
  `resolve_open_arguments` (:3186), `remark_only` (:1182).

**M2 whole declared tool effects.** A positive declared-purchase-effect scan runs
over every clause regardless of grammatical role (passive/automatic forms,
`places an order`, `check out`), excluding local negation, sort complements, and
a subordinate clause directly governed by `before/after/if …` plus a subject.
Nominal exemptions then cover noun subjects and compounds (`Checkout is a
separate tool`, `Buy buttons are not shown`, `Purchase approval questions`,
multi-word `results by …`). Message tools get the same treatment, so a message
tool that also places an order is terminal.
- M0: `PURCHASE_EFFECTS`/`declared_purchase_effect`/`declared_terminal_effect` (agent.py:1739–1800).
- M1: token-window `effect_window` and `interface_terminal_effect` (alternate.py:1570–1620).

**M8 explanation duty.** Additive and politeness preliminaries (`also`, `can you
also`, `kindly`) no longer hide an explicit explain/justify request; incidental
reasons and negated requests still add no duty. The existing grounded-claims
terminal path supplies nonempty claims. M0: regex request head (agent.py:94);
M1: token-stripping rewrite (alternate.py:76).

**M5 hidden-need scheduling.**
- M0 `clarify_hints` (agent.py:4954) reports progress when a question was actually
  dispatched, not when the shopper assented, so a valid `no_preference` labelled
  `unknown` continues bounded discovery.
- M0's question inventory uses all hard-feasible observed offers instead of only
  the objective-competitive subset. `competitive()` itself is unchanged and
  ordered explicit-coordinate priority remains.
- M1 `optional_preference` (alternate.py:3606) no longer asks about a ranking
  coordinate the objective already owns; it still asks when the field is mentioned
  outside the objective's own quote, which hints at an unresolved hard threshold.
- No sole-survivor stop or ask-all rule was added.

**M3 scoped conditionals.** A complete conditional whose only consequence is to
re-check before any change (`check it again before changing anything`) is a
re-verification procedure; the mandatory fresh read already performs it, so it no
longer kills normal work. Every other `If … before changing` clause keeps the R14
guard, and dormant loss debt is retained. M0 `reverification_conditional`
(agent.py:1654); M1 token-based `recheck_only` (alternate.py:1510).

**M4 money and objective ownership.**
- `cheapest`: each occurrence's governing clause is current, inactive (local
  negation, denied importance, past report) or unknown; only inactive occurrences
  create no debt, so a genuinely omitted objective still blocks. M0
  `superlative_governor` (:1809); M1 token-window `superlative_active` (:1642).
- Whole-basket qualifiers (`for both`, `for the pair`, `across both items`) are
  accepted only for real multi-line plans with basket scope. M0
  `basket_total_qualifier` (:1825); M1 token suffix `total_basis` (:1661).
- Elliptical and progressive openings (`Want`, `Need`, `Looking for`, `I'd like`,
  `Would like`) are accepted; negated openings still fail. M0 lead regex (:556);
  M1 token stripping in `cap_context_proved`.
- Registered natural answers to an unparsed single-operand source are accepted
  only with one upper comparator on the same literal operand and unit
  (case-sensitive), optionally a role statement and exact-boundary consequence,
  and nothing else. The source must positively state an upper direction and
  contain no lower, equality, range or approximate marker. A strict source word
  cannot be widened. Grouped amounts are normalized. M0 `registered_upper_answer`
  (:567) inside `clarify_money` (:3879); M1 subtractive `natural_ceiling` (:296)
  inside `settle_monetary_gap` (:3237).

**M6 logical answers, carts and confirmations.**
- Exclusion heads for `ne` (`anything but/except`, `other than` …) and OR lists for
  `one_of` are verified member by member; AND, both, neither, nor or negation never
  qualify, and a mislabelled positive claim is rejected. `anything but` is no
  longer split as a contrast. M0 `logical_value_literals` (:1295); M1
  `disjunction_tokens`/`exclusion_marker` (:260–295) plus a merge of a split
  `anything | but`.
- A budget revision is evaluated on its own quoted span, so an identical strict cap
  repeated after a refusal is idempotent instead of a pending dict confirmation.
- Confirmations render plain requirements with no dicts, JSON or target IDs and
  still name the literal unit. M0 `plain_obligation` (:1317); M1 `spoken_requirement` (:245).
- The exact-one cart certificate no longer depends on the noun (variant / product /
  item / SKU); any multiplicity or batch cue rejects it. M0 (:2211); M1
  `singular_cart_object` (:223).

**M7 ordered recovery.** A typed `selected_offer_loss` trigger is accepted when it
quotes the complete natural sentence (`If/Should that exact … disappears/sells
out, keep …; try another <F1> of the same <F2> before changing/switching <F2>s`)
and the tiers encode it (tier 0 has F1 and F2; tier 1 keeps F2 and drops F1).
Once the native owned-loss check fires, the tier-1 candidate's F1 value must
differ from the actually lost line; an unknown value stays unknown. Partial
quotes, `otherwise` tails, extra duties, untyped fallbacks and global fallback over
incomplete top-k still block. M0 `complete_loss_branch` (:1666) and
`fallback_tiers` (:2300); M1 token-based `natural_branch_shift` (:1478) and
`tier_states` (:2245).

## Conflicts reported by the family agent and root adjudication

Neither conflict was worked around in the miner. Root inspected both
independently and recorded exact transforms against their Git witnesses; the
R15 checkpoint verifies them.

1. **Old-test migration.** `tests/test_multi_specialization_policy.py::test_no_ordered_objective_keeps_the_existing_discovery_policy`
   asserted exact call identity with C-common `d90ceede` for an unordered
   objective. That control asks about `finish`, receives no-preference, falls
   through to `QuoteCart` mid-discovery and never asks the fourth differing field
   (3 questions, 11 steps): exactly the confirmed M0-A1 defect the plan requires
   fixing. Repaired M0 asks all four affordable fields before quoting (4 questions,
   12 steps) and buys the same `a`
   ([conflict-evidence-final.json](conflict-evidence-final.json)). The recorded
   migration in [approved-test-transforms.json](../approved-test-transforms.json)
   keeps identical pre-discovery reads, the control's question order as a prefix
   and the same purchase, and adds that no question follows the quote. Original
   Git witness: starting commit `48a70f1`.
2. **Frozen-fixture sourcing defect.**
   `test_represented_selected_loss_recovers_same_model_other_colour[*-query1]`
   reused `tf6_contract()`, whose `model` predicate quotes `try another color of
   the same model before changing models`; that text does not occur in the
   alternative query (`try a different color of the same model before switching
   models`). Both delivered `62b7640` and repaired engines correctly rejected the
   contract (`invalid sourced predicate` / `unbound predicate`). The correction in
   [frozen-fixture-transforms.json](../frozen-fixture-transforms.json) sources the
   same predicate from the query's own command, exactly as the boundary file does,
   and fires only when the original quote is absent. A first, broader guard
   (`query != TF6Q`) wrongly touched the `otherwise`/`independent_tail` adverse
   variants (which keep the original sourced quote) and raised `TypeError`; it was
   narrowed before recording. Every default and modified-default adverse case is
   unchanged.

After both corrections, the migrated test, the frozen file (382/382) and the
boundary file (60/60) pass: 443 passed in the working tree.

## Family source gate

- [final-acceptance.stdout](final-acceptance.stdout): frozen acceptance with the
  exact directive command before root's correction: **380 passed, 2 failed** (the
  two `query1` fixture cases), empty stderr.
- [final-gate/gate.json](final-gate/gate.json) via [run_family_gate.py](run_family_gate.py)
  over [final-gate-files.txt](final-gate-files.txt): 54 files (every `test_multi_*`,
  R13/R14/R15 MULTI files, parity, model contract, Ken routing, R11 inventory, R13
  safety audit and every other file referencing `multi_optimizer`). **7833
  collected = executed: 7830 passed, 3 failed** (the two conflicts above), 0
  errors, 0 skipped; exact JUnit identities, stable inputs. By group:
  `test_multi_*` 5383/1; R13/R14 MULTI 626/0; frozen R15 acceptance 380/2; new R15
  boundaries 60/0; parity/model/safety 563/0; other multi-loading files 818/0.
- [static-check-final.json](static-check-final.json) and
  [conflict-evidence-final.json](conflict-evidence-final.json).
  [conflict-evidence.json](conflict-evidence.json) is an earlier checkpoint whose
  source hashes are superseded.

The authoritative results are the root all-family source gate and the rebuilt
artifact suite in the [R15 remediation record](../../six-candidate-r15-remediation.md).

## Finite limits and unknowns

- All recognizers are finite grammars. Other value-bearing reply forms may still
  take the meaning-question route. `Works for me` is a conservative false positive
  in M0 (exact-withdrawal question instead of meaning question). New
  automatic-purchase or explanation-request wordings outside the patterns remain
  unrecognized.
- M0 discovery now spends affordable questions on every differing field, which can
  cost one more question than the old fall-through. Hidden needs on a uniform field
  remain undiscoverable, and a true one-question tie has no oracle.
- Natural money answers cover upper bounds on single-operand sources only; lower,
  range and equality answers still need `Replace …`.
- Selected-loss recovery covers only the `another X of the same Y` form with a
  two-field tier encoding; other natural branches stay unresolved.
- Title-only hidden needs (M-A2) and named-item local decline (M-A4) are
  conditional extensions and were not implemented.
- Live model accuracy, score and server acceptance are not measured.

## Round 2: historical-release repairs

The paired historical gate (immutable `62b7640` vs `1dbe47e`) exposed five MULTI
items. Each was reproduced, repaired in both engines in its own design, and
reconstructed with contrary controls in
`tests/test_six_candidate_r15_multi_historical_regressions.py` (102 cases; on
the round-1 sources 64 fail across all five items while every contrary control
passes).

1. **Whole-cart checkout (R15-introduced regression).** The exact-one cart
   certificate treated "every" in the checkout sentence as insertion
   multiplicity. A quantifier over the cart's lines ("every/all/each variant … in
   the cart") is now whole-cart checkout scope; unit/batch wording, partial or
   excepted scope, multi-unit adds and adds without an exact-one certificate stay
   blocked (M0 `agent.py:2246`; M1 `singular_cart_object`, `alternate.py:223`).
   Anthony `p04` returns to control's orders (C2 `sa+sc`, C5 `sc+sb`); `p03`
   T5b buys the correct `sa`.
2. **Non-preferred model (pre-existing wrong order, newly reached).** Before any
   loss, the retained source-order guard let a different model through while
   observed BL22B listings were unopened; both engines bought the cheaper V2S.
   An offer failing the preferred atoms now waits while an observed preferred
   rival is eligible or unknown; a rival is refuted only by a hard failure,
   including its own line failing the budget, so R14's strict-budget route stays
   open (M0 `assess`, `agent.py:3007–3035`; M1 `_unary`, `alternate.py:2320–2350`).
   Kevin `guard_check` changes 3 episodes per engine from V2S to the red BL22B.
3. **Loss wording (F1).** The loss-only conditional grammar now accepts actual
   selected-offer-loss antecedents (`is gone`, `runs out`, `goes out of stock`,
   `vanishes`, `no longer offered`, `discontinued`, `can't be found`, `In case …`)
   and pick/select/switch-to, `and`-joined and `a different X, same Y`
   consequences. `Otherwise …`, `and tell me …` and non-loss antecedents (price
   change, `gets cheaper`, `find it elsewhere`) still block (M0 `LOSS_*`/
   `loss_commands`, `agent.py:1631–1677`; M1 `LOSS_TAILS`/`loss_antecedent`/
   `tier_commands`, `alternate.py:1462–1516`). Kevin `p10` normal mode goes from
   6/11 to 11/11; `trigger_variants` antecedents from 5–6/14 to 14/14 and
   consequences from 1/7 to 5/7 (the remaining two are the blocked tails).
4. **No-fallback hard preferred atoms (Kevin's older M1 loss).** With no fallback
   at all, a hard equality on the preferred literal now represents that atom, so
   normal work proceeds and an actual loss still stops (M0 `agent.py:1738`; M1
   `alternate.py:1594`). `exp5` 0/9→6/9 and `exp5b` 0/9→9/9 `p3-red`; the three
   remaining `exp5` stops are 8-colour rows whose red listing lies outside top-10
   search results, which also stop with a fallback in control. M0's no-fallback
   rows now act (10 calls) but end on a membership question because that harness
   provides no per-variant witnesses.
5. **Wesley q12b (M7).** An untyped fallback whose own quote contains a sentence
   passing the identical complete-loss-branch validation, with tiers encoding it,
   is accepted as that trigger (M0 `agent.py:2166`; M1 `alternate.py:1897`).
   `q12b` stockout rows now buy `h2-b` in both engines (4/8 → 8/8).

**Adjudicated test changes (root).** Three existing assertions encoded the
opposite of these rulings; root recorded each as an exact transform with its Git
witness, verified by the checkpoint:
- `test_six_candidate_r14_multi_source_debt::test_omitted_same_model_before_model_change_keeps_actual_branch_order`
  `[exhaustive=False, stockout=True, compiled_fallback=True]`: no purchase → `h2-b`
  ([approved-test-transforms.json](../approved-test-transforms.json), kind
  `contract_ruling`, witness: starting commit);
- frozen `test_unrepresented_or_contradicted_loss_trigger_keeps_lower_work_blocked[*-untriggered]`:
  no purchase → `h2-b`, other modes unchanged
  ([frozen-fixture-transforms.json](../frozen-fixture-transforms.json), kind
  `contract_ruling`, witness: freeze commit);
- round-1 boundary `test_exact_one_cart_certificate_boundaries[descs2]`
  (`Order every item in your cart.` with a singular add): blocked → one-unit order
  ([post-freeze-test-revisions.json](../post-freeze-test-revisions.json),
  witness `14962e8`).
The selected-loss rulings rest on the plan's M3/M7 text and the feedback's
Wesley q12 decision: the grammar-validated complete selected-loss sentence in the
fallback's own quote is source authority, distinct from global preferred-tier
absence; untyped fallbacks without that sentence or tier encoding stay blocked.

**Round-2 family gate** ([round2-gate/](round2-gate/)): 55 files, 7935 collected =
executed, 7929 passed, 6 failed (exactly the three conflicts above, before root's
transforms), exact identities, stable inputs. After the transforms, the R14
source-debt file, frozen acceptance, boundaries and historical regressions pass
596/596. Final bytes: M0 422361,
`1f573ff65da4fbbc7b492f10c034cef3ba8324694af132c5f897689e392fadcc`; M1 342341,
`912acf5f5470f976e25e2091fad8d709724243e9b57001ac383e4ccef89cf707`. No
native-method or model-policy AST changes. Local M0/M1 structural Jaccard fell to
0.1278 with 27 identical normalized function pairs
([static-check-round2.json](static-check-round2.json)). Paired verification:
`../paired/dev-multi-r2/` (11 drivers, 10 changed, 1 identical).

Finite limits: the loss grammar is finite; branch fields must literally match the
sentence's coordinates (e.g. `color`, not `options`); the 8-colour `exp5` rows
stay blocked by top-k coverage in both control and current.
