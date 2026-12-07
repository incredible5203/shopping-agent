# R16 MULTI implementation report

Plan: [R16 update plan](../../six-candidate-r16-update-plan.md), MULTI parts of
W01–W08, implemented in both engines after the acceptance freeze `62f7f17c`.
Only `implementations/multi_optimizer/agent.py` (M0) and `alternate.py` (M1)
changed; frozen fixtures, the shared harness, builders and old tests are
untouched by the family agent.

| Engine | Identity | Bytes | SHA-256 (family-gate bytes) |
|---|---|---:|---|
| M0 | `multi_optimizer.constraint_table.v20` | 443669 | `404aa9e2485e0b27d5c3b6910788d06d1c9402568518f48846fd9c7401264688` |
| M1 | `multi_optimizer.basket_frontier.v18` | 362522 | `8bfb7402aaecf48510a91081bb6f9d852aa4b6ec717c034ce6bc9070ae360dba` |

Protected ASTs are unchanged: `InferenceModelPolicy` in both engines; M0
`acquisition_priority`, `competitive`, `bounded_baskets`,
`ordered_proof_priority`; M1 `support_domains`, `frontier`. Model roles, caps,
pins, deadlines and M1's shared 20000-work bound are unchanged. Each repair is
implemented in its own engine's parser/control design; no helper was copied.

## Changes by package (file:line in the family-gate bytes)

| Package | M0 `agent.py` | M1 `alternate.py` |
|---|---|---|
| W01 ordered branch by model+SKU | `reverification_conditional` :1692 (a loss head is never a re-check), `ordered_loss_reorder` :1708; soft-preference miss requires a known failure :3617 | `loss_headed` :1572, `inspection_branch` :1578, `recheck_only` :1590 |
| W01 cheapest scope | negator/descriptive scope :1936 | contrastive :1751, descriptive/denied :1761, closed request tails :1769 |
| W01 value retention | "X is the one for me" frame :949 | shell tails :1128, whole-tail rule :1170 |
| W01 whole tool effects | finite purchase verbs :1805, `automatic_result_operation` :1813, explicit separate-locus nominal reading :1854 | :1678, :1681, `result_side_operation` :1688, :1707, unknown effect refused :3337 |
| W01 source guards | exclusion :1885/:2116, relation :1914/:2321, binding context :1912/:2339, before-search :2314 | `source_obligations` :2035, context guard :2022 |
| W02 step target | `max_steps`/`decline_scope` targets :2329, step count :2347, runtime reconciliation :5488 | step count :2028, reconciliation :4022 |
| W03 paging | declared keyword scope :2879, token-derived continuation :2889, duplicate page :2927, deferred continuation :4106 | keyword scope :2258, token-derived :2260, duplicate :2266, continuation :2278, `page_waits` :3858, catalogue revision :2235 |
| W03 nested/literal facts | variant binding :3168, unit literal :3083, closed-list vocabulary :2450 | `variants()` :2329, unit literal :2420, vocabulary :2430, plausible sampling :4075 |
| W04 money | "I've got N" :685, "+/- 6.00" label owner :484 | :733, :559 |
| W05/W06 replies | indifference :700/:704, alias merge :5261, precision answers :599/:4164 | `scoped_indifference` :2885, alias merge :3882, :322/:3515 |
| W07 | `definitive_key_exhaustion` :1888, :4342, `stop_stage` :1897 | `spent_key` :3207, :3245, `stop_stage` :3199, `STOP_STAGES` :24, sanitized store profile :4081, no raw error text :4160 |

W07 stops further inference and model fallback after a definitive key-limit or
insufficient-credit error, keeps temporary/scope-specific errors distinct,
emits a bounded `stage` diagnostic, and removes product titles, aisle names and
raw error text from M1 telemetry. It is implemented outside the protected
policy class.

## Family gates (source mode, family-gate bytes)

- Frozen files: `test_six_candidate_r16_multi_acceptance.py` 314/314 and
  `test_six_candidate_r16_multi_live_acceptance.py` 590/590, empty stderr
  (`phase2-frozen-*-3`).
- 56-file MULTI gate (every MULTI-loading file, both parity files, model
  contract, Ken routing, R11 inventory, R13 safety): 7956 passed, 3 failed
  (`phase2-gate-final/`). The three failures were
  `test_review_candidate_build.py::test_delivered_review_filename_runs_actual_entrypoint_offline[*]`
  in all three families: `prepare_miners.py` refused its output because another
  agent's concurrent paired tree held hard links to it. Root traced this to the
  R16 paired materializer and replaced hard links with copies (see the root
  record); the nodes pass once no tree links exist.
- Regressions the gate caught and the agent fixed: an R14 sort-direct-object
  case (`order the search results by price` is a sort, not an order operation;
  M0 had the same latent hole) and an R14 source-debt case (an M1 change that
  adopted an extraction-omitted objective was reverted).

## Historical behaviour check

R16 paired tool, `--select` over 89 R15/R16-era MULTI invocations, final bytes
against v19/v17 (`../paired/dev-multi-r16-3`; earlier `-1`, `-2` retained).
identical 11708; lost_completion 7; new_order_unverified 119;
target_quantity_payable_change 283; resource_only_change 128
([adjudication](phase2-historical-adjudication.json)).

- Lost completions: four were wrong orders now stopped (M1 wrong-model K2pro red
  after the preferred BL22B sold out, and M1 purchases after a meaning-only
  Yes); three are contract-mandated stops where the extraction omitted the
  cheapest objective (the R14 source-debt test requires no purchase).
- New orders target products the control already orders in sibling
  configurations; Kevin's 30-goal sweep `right_order` rises 18→21 per engine with
  no wrong order; Wesley's budget probes 28→30 of 30.
- Driver verdicts only improve (g1 WRONG-model 12→4, g2 WRONG 3→0, g3 WRONG and
  UNSAFE-DISPATCH 16→12 each, p05 RIGHT 92→96); remaining bad verdicts come from
  older pinned engines run identically on both sides.
- Regressions found by this check and fixed before the final run: M0 opened an
  extra listing (TF6 completion lost at a 14-step limit); a message tool
  declaring "Purchase happens when the shopper replies yes" was dispatched.

## Similarity and limits

Local M0/M1 structural Jaccard 0.127834 → 0.121056, identical normalized
function pairs 27 → 26, prompt shingle Jaccard 0.070674 → 0.068125
(`static-check-final-2.json`); local metrics are not a server verdict.

- With an omitted cheapest objective both engines stop with honest debt.
- Keyword completeness is certified only for the exact unqualified kind query
  when the tool description states it.
- Closed-list/exclusion meaning is decided literally only when the catalogue's
  same field uses the requested literal; `eq` label meaning (navy vs blue) still
  goes to the shopper.
- M1 can still read a factual restatement ("its style is not X") as an
  instruction when it asks a comparison; the live worlds no longer elicit it but
  the general case is unresolved.
- Offline evidence only: no paid, practice or race result; resource fit at the
  $2 cap is unmeasured.
