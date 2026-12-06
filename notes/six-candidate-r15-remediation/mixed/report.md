# R15 MIXED implementation record (X1–X6)

Scope: work packages X1–X6 of the [R15 update plan](../../six-candidate-r15-update-plan.md)
for both MIXED engines. Only `implementations/mixed_adaptive/agent.py` (X0) and
`alternate.py` (X1) changed, plus one new non-frozen boundary test file. The
frozen acceptance file and red run (committed at `5ccaad1`) are byte-identical;
its helper differs only by the one adjudicated correction recorded below. No
paid inference, network, archived winner or restorer was used.

| Slot | Identity | Bytes | SHA-256 |
|---|---|---:|---|
| X0 | `mixed_adaptive.orchestrator.v19` | 562631 | `d8087fdaff96f9fc23d2fde31adf13d05ca0db416edbb9fad4020d7383f3ccf7` |
| X1 | `mixed_adaptive.transaction_workflow.v17` | 290787 | `2e1c373373a775d92cf9e20631cc113bad27623ed147d7e5cdd3a2b8e4f01cee` |

These are the family-gate bytes; the root delivery record binds the final
committed bytes. Both are readable UTF-8 below 900000 bytes. Both
`InferenceModelPolicy` ASTs and the protected native-method ASTs
(`LivePlan.schedule_observed_question`, `TransactionWorkflow.progress`,
`TransactionWorkflow.choose_action`) equal the `before.json` witnesses: **no
native-method deltas.** Model roles, caps, pins, billing guards and deadlines
are untouched.

## Changes by work package

Line numbers refer to the family-gate sources above.

### X1. Same-receipt price authority

- **X1.** `cart_result_offers` (alternate.py:2608; `receipt_prices` 2631) collects
  every actual row/cart/added price per exact key in one receipt. A same-target
  event whose amount or literal unit disagrees, or whose price is unusable, calls
  the new `price_conflict` (2692) instead of overwriting the row price. The price
  becomes unknown, the listing stale against its cart-offer floor, approval and
  quotes are cleared, and the conflict step is recorded. The existing mandatory
  `recover_current_offer` then pays the debt with the bound exact inspect/offer
  read. Agreement, foreign targets and the existing row-conflict path are unchanged.
- **X0.** `observe_current_prices` (agent.py:4772) already turned contradictions
  into unknown price; it now records a scoped price-acquisition debt
  (`price_refresh_targets`, 4835) only for a genuine contradiction (two or more
  distinct amount/unit witnesses on an actual dispatched or cart line; a null
  `new_price` stockout notice is not one). `queue_stock_refresh` (4689) queues the
  bound detail/offer read, at most two attempts per conflict. The debt clears only
  when `price_evidence_step` (4759) shows a later actual price observation for
  that exact key.
- **Identity versus offer coordinates (both).** A price-only reread previously
  invalidated the shopper's earlier identity confirmation. The membership
  stamp/snapshot now excludes bound price/stock/currency/SKU coordinate names:
  X1 `offer_coordinate_names`/`membership_stamp` (alternate.py:786/797); X0
  `DecisionEvidence.offer_coordinate_names`/`membership_snapshot` (agent.py:1948/1960).
  Price and stock changes still invalidate eligibility, cost and consent through
  their own paths.

### X2. Conditional effects and changed coordinates

- Both engines carry parsed effects in every `selected_loss_contract` return,
  including unresolved ones. New `changed_coordinate`/`lost_selection` (X0
  agent.py:3221/3230; X1 alternate.py:1114/1123) enforce the parsed
  `another/a different <field>` edge against the actual lost selected reference
  (or the first-tier equality value when no selection exists).
- The coordinate maps to exactly one first-tier test field: the source word
  names the field, or it is the single field the permitted tier drops after
  source-retained fields are removed. Ambiguous mappings, `@` fields and unknown
  values yield unknown, never permission.
- X0 `fallback_assessment` (3284) applies the check to the permitted next tier
  and, after an actual selected loss, to same-tier alternatives; X1 `feasible()`
  (1045) does the same, however the tier became usable (including coverage proof).
  `try another model` still permits same-colour/different-model; a dormant
  contingency still allows the normal selected route.
- **MIXED-N6 (liveness target).** The continuation guards (X0 `conditional_effects`
  via `_detach_hedged_preferences`, agent.py:45/3175; X1 `transition_effects` via
  `detach_hedged_preferences`, alternate.py:422/1069) detach only a self-contained
  later sentence whose whole antecedent is a possibility hedge (`if possible`,
  `if it is possible`, `if you can`) and whose consequent is a preference
  (`I would like …`, `… would be nice`), containing no fallback anaphora, negation,
  purchase, messaging, sequencing, else/otherwise or digits. It remains a separate
  query sentence for the compiler. Every other later conditional and every
  else/otherwise, notify or dependent tail still rejects the plan.

### X3. Approval versus freshness (X0)

- `unchanged_offer_read` (agent.py:4734, called at 6383) still advances freshness
  floors on an offer read, but raises a semantic `note_event` only when a bound
  price or stock coordinate is missing, unparsed, previously unknown or different.
  An unchanged `inspect_stock` after approval no longer cancels consent.
- `sync_records` (6208) no longer copies bound offer coordinates into a SKU's
  attribute record, so a stale `price` from an earlier view cannot revise
  identity/consent after a pre-approval fall already quoted at the new price. The
  certified price still flows through the floor-checked overlay into the engine's
  price, so an actual post-approval change still invalidates consent and requires
  fresh approval (1700 and 1400 twins). The mandatory post-approval read is retained.

### X4. Refresh and no-progress ownership (X0)

A targetless notice on a parent read leaves a parent-level placeholder `(id, '')`.
`queue_stock_refresh` retires it only when a later complete current parent detail
lists every known SKU of that product, each reporting stock. Partial, stale or
omitted SKUs keep their exact debts. The price-reread debt is bounded at two
attempts per conflict; the existing per-context read-repetition guard still applies.

### X5. Question scope and procedure reserves

- **X0.** `question_inventory` (agent.py:5868) yields one record per exact opened
  SKU: parent facts plus that SKU's fresh grounded variant fields (options,
  attribute records under the bound attributes path, other variant keys). Bound
  offer coordinates and structured containers are excluded. The protected
  interacting-question scheduler is unchanged; it already estimated variation from
  live SKU evidence and now sees those fields. One genuine hidden-need question
  plus one approval still completes at two messages; no blanket two-approval reserve.
- **X1.** The `safety` ask gate (alternate.py:1479) classifies an ordinary
  `property` question by its actual role; a model `optional:false` flag can no
  longer spend approval/ending reserves. A duty-bound question keeps its required
  status. A genuinely source-required monetary clarification at q1 still stops
  rather than being skipped, and completes when clarification and approval fit.

### X6. Declared reply channels and natural explanations

- **Scalar consent.** X0 `declared_scalar_reply` (agent.py:5859, used at 5819) and
  X1 (alternate.py:3308): a bare non-text shopper scalar is an approval only under
  a declared `response_schema` of that JSON type. Text replies are unaffected;
  undeclared `True`, `False`, `1` and acknowledgements are not consent. The older
  undeclared-`True` membership control is intentionally kept; the finding concerns consent.
- **Comment explanation.** X0 `_comment_disposition` (agent.py:66, used at 6310);
  X1 `comment_disposition` (alternate.py:438, used at 3355). A reply to the
  registered withdrawal question resolves the named fragment only when every
  clause is the explicit classification of that fragment as a comment/remark, an
  explicit no-added-request clause, or an affirmative purchase act (X0
  `_bound_speech_act`, X1 `transaction_act`). Any other clause (value, seller,
  condition, question, negation) keeps the condition. Fresh purchase approval
  remains separate.
- **Property complements.** In both representation checks (X0 agent.py:4382, X1
  alternate.py:1855), a clause answering its own registered property question for
  the same item and field may use a small choice/necessity frame (`go for`, `one`,
  `needs`, `choose`, `pick`, `take`, `opt`). Extra objects, sellers, deadlines,
  numbers, OR, negation and conditionals stay unowned.

## Retained native policies

X0 keeps dependency-aware interacting observed-field questions; the scheduler AST
is unchanged and only its input inventory widened. X1 keeps compact transaction
progress, legacy fallback and at most four independently checked choices;
`progress`/`choose_action` are unchanged and X1 did not receive X0's scheduler or
copied engine code. The small parallel helpers (comment disposition, hedge
detachment) were written separately in each engine's idiom using each engine's
own act recogniser.

## Frozen fixture correction (independently adjudicated)

`tests/r15_mixed_worlds.py` `ScopedTF6World.handle` set
`self.conflict_step = len(self.calls) + 1`, but `RecordedTF6World.respond` appends
the call before `handle`, so `conflict_step` was the step *after* the conflicting
add and `reads_after_conflict()` ignored the read immediately after it. The four
`test_conflicting_receipt_clears_only_after_subsequent_scoped_evidence` cases
therefore rejected the contractually sufficient behaviour of both engines: one
scoped `view(h1)` reread (step 7) then an `h1-r` order at the true 430/452 (step 8).
No extra read was added to satisfy the defect.

Root adjudicated the defect independently and recorded the one-token correction
(`len(self.calls)`) in [frozen-fixture-transforms.json](../frozen-fixture-transforms.json)
against the frozen Git witness at `5ccaad1`; the checkpoint verifies the current
helper equals that witness plus only this transform. `conflict_step` is otherwise
used only as a truthy flag, and the corrected count is at least as strict against
the `<= 4` read bound. The agent's pre-adjudication scratch evidence is
[fixture-offbyone-check.diff](fixture-offbyone-check.diff) /
[.stdout](fixture-offbyone-check.stdout) (146 passed). After the recorded
correction, the frozen file passes 146/146 and the boundary file 30/30 in the
working tree.

## Family source gate

`run_mixed_gate.py` over the 49 files in `source-gate-files.txt`, 8 file-disjoint
shards, `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps
ORO_PARITY_ARTIFACTS=0`, HEAD `5ccaad1`, stable input hashes. Before the fixture
correction: **5270 passed, 4 failed, 20 errors.**

- Passing completely: `test_mixed_*`, `test_six_candidate_r13_mixed_*`,
  `test_six_candidate_r14_mixed_*`, the MIXED parametrizations of
  `test_specialist_candidate_parity.py`, `test_active_model_contract.py`,
  `test_ken_model_routing.py`, `test_r13_independent_safety_audit.py`, every other
  file loading mixed sources (including preservation/refactor-control tests), and
  the new boundary file (30/30).
- The 4 failures were the frozen fixture defect above.
- 4 errors in `test_wesley_delivery.py`: a pre-build check that generated artifacts
  equal their sources; expected until rebuild.
- 16 errors in `test_specialist_candidate_parity.py`, all on the
  `multi_optimizer/alternate.py` parametrization: a transient `SyntaxError` in the
  concurrently edited MULTI source, not MIXED.

The authoritative results are the root all-family source gate and the rebuilt
artifact suite, recorded in the [R15 remediation record](../../six-candidate-r15-remediation.md).

## Finite limits and remaining unknowns

- **Coordinate mapping.** Only a field name or single-field tier elimination is
  accepted. With a compiler tier dropping several first-tier fields (e.g.
  `[[model, red], []]` with `try another color`), the coordinate stays unknown and
  the contingency stops rather than buying a valid beige alternative. No model or
  product ontology is used.
- **Hedge grammar** is narrow. Other independent later sentences
  (`When you are done, …`, unhedged preferences) still reject the plan; a detached
  hedged preference is only as represented as the compiler makes it.
- **Comment explanations** need the explicit `was just a comment/remark` or
  `I was only commenting/remarking` classification; other paraphrases stay
  unresolved (safe direction).
- **Complement frame** is finite; other verbs (`I'd prefer …`, a soft strength)
  stay unresolved.
- **Price conflicts** are bounded at two rereads per conflict; a store that keeps
  returning contradictory rows ends safely without an order.
- Live model labelling accuracy, real-store frequency of self-contradictory
  receipts, official score and server duplicate acceptance are not measured.

## Evidence

- [preimplementation-run.stdout](preimplementation-run.stdout): frozen red run
  (68 failed, 78 passed), unchanged.
- [source-gate-files.txt](source-gate-files.txt), [run_mixed_gate.py](run_mixed_gate.py),
  [source-gate-final/](source-gate-final/): family gate file list, runner, per-shard
  logs and `gate.json` with before/after input hashes.
- [fixture-offbyone-check.diff](fixture-offbyone-check.diff),
  [.stdout](fixture-offbyone-check.stdout), [.stderr](fixture-offbyone-check.stderr):
  scratch copy with only `conflict_step` corrected (and the import renamed to bypass
  an older helper's `sys.path` prepend); 146 passed.
- `tests/test_six_candidate_r15_mixed_boundaries.py` (new, 30 cases): exact
  one-reread recovery; hedge detachment never releasing dependent/active duties;
  comment disposition requiring complete explicit classification; property frame
  never owning an extra sibling.

## Round 2: paired-gate regressions (X5)

The paired historical gate (immutable `62b7640` vs `1dbe47e`) found two MIXED
regressions introduced by R15 X5; both were reproduced and repaired.

1. **X1 reserve.** X1 counted role-classified property questions against
   `reserve()['messages']`, whose speculative membership re-ask for every
   non-generic item acted as a blanket spare reserve. Anthony's `p04` A rows (q=1,
   no approval) withheld the hidden-need question and bought hidden-ineligible
   `wa-a`; B q=2 refused it, approved `wa-a`, then dead-ended without an order
   because `finishing_alternative` lacked the post-approval exact read the purchase
   gate requires (the protected `progress` scores an exact `inspect_stock` read 0).
   Optional discovery, whether flagged or role-classified, now reserves only
   `mandatory_messages()` (alternate.py:1255, gate 1496–1501): unsatisfied required
   message duties plus one membership message only for an item with no listing
   already proven eligible. `finishing_alternative` (alternate.py:~2775–2788) also
   offers the bound exact read when the purchase gate requires it, validated on a
   clone; `progress` is unchanged. Control outcomes return (A and B q=2 buy `wb-a`,
   including `optional:true`, which deadlocked in control too); the sole approval
   message at q=1 stays protected (accepted X1-A1 trade) and the q=1
   required-clarification stop is retained.
2. **X0 uniform-field crowding.** The widened `question_inventory` added uniform
   variant-only fields; in `p02` episode 41 the all-"black" `options` field
   consumed the second message and the model's grounded free-form title question
   was never sent (`wa-a` bought). A variant-only field now joins the inventory only
   where it differs across the item's observed SKUs or the request names it
   (agent.py:5895–5904); parent facts are unchanged and `schedule_observed_question`
   is untouched. Episode 41 and the other affected rows match control again, while
   the options/attributes/renamed-key/same-parent discovery gains remain.

Evidence: `../paired/dev-mixed-r2-repro` (before), `../paired/dev-mixed-r2` and
`../paired/dev-mixed-r2b` (after, final bytes), [source-gate-r3](source-gate-r3/)
(50 files: 5307 passed, 0 failed; 4 pre-rebuild `test_wesley_delivery` errors), and
`tests/test_six_candidate_r15_mixed_historical_regressions.py` (17 cases; the 9
reproductions fail on the release-candidate artifacts and pass after repair, the 8
contrary controls pass on both). Final bytes: X0 563440,
`fcc3b46a32c39e586dc7520e441da2a0a057b7b45dcbe5e37a50c7a83ff2c08d`; X1 293297,
`18b354e91a89ee55294a6b176226a9b5d8c9846894b44c34b800453945d15eda`. Finite limit: a
uniform variant-level field that hides a need but is not named in the request is no
longer a runtime question candidate (as in control); the title-only `p04` A rows
remain unfinished in both control and current.
