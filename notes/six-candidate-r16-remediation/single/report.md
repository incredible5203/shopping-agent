# R16 SINGLE implementation report

Plan: [R16 update plan](../../six-candidate-r16-update-plan.md), SINGLE parts of
W01–W08, implemented in both engines after the acceptance freeze `62f7f17c`.
Only `implementations/single_precision/agent.py` (S0) and `alternate.py` (S1)
changed, plus the new non-frozen `tests/test_six_candidate_r16_single_contradictions.py`.

| Engine | Identity | Bytes | SHA-256 (family-gate bytes) |
|---|---|---:|---|
| S0 (VerificationFSM) | `single_precision.verification_fsm.v20` | 442667 | `0b5d2d7680265ab3c523c34e749459c662dd66c0922197883fcc7801cec58936` |
| S1 (PrecisionProofs) | `single_precision.obligation_graph.v18` | 362045 | `c4d1c7dbc82c64f678351ca59de7de95fc5728473b1f6e89f60f1a19ffaf17ea` |
| Fresh-witness test (258 nodes) | — | — | `118da5ac…` |
| New test (43 nodes) | — | 2585 | `fe4262765eeeef3de8779a88e92d27d4c3acb6550993202c66aad22745e95b8e` |

Protected ASTs equal `before.json`: S0 `InferenceModelPolicy`,
`VerificationFSM.interpret_listing/profile_store/relation_checks`; S1
`InferenceModelPolicy`, `PrecisionProofs.plan/optional_question` (R15 witness
`e46b74e9…`)`/decisive_question/proof_outcomes/cart_work`. No native-method
delta. An accidental edit to `PrecisionProofs.plan` was reverted and its AST
re-checked before the recorded gates. Both engines were changed independently;
no shared scheduler.

## Changes by package (family-gate line numbers)

**W01**
- Budget ownership: amount and literal unit must come from one source span,
  checked before any money-debt protocol (S0 :782, `budget_literal_owned`
  :2644; S1 :670, `literal_budget_span` :1962). A compiled unit cannot relabel
  the 405-US-cents budget.
- Ban versus warning: a repeat word counts only inside the ban's own phrase
  (S0 `order_prohibition` :5341; S1 `ban_node` :3832). This removes the R15
  over-broad repeat-word list.
- Operation counts: owner words are checked per sub-clause, and a compound
  "also adds a bonus unit" counts (S0 `attached_nonunit_count`/`unowned_count_phrase`
  :5236/:5259; S1 `multiplicity_node` :3704). This removes the R15 global
  exclusion words.
- Fee-inclusive payable: a charge-adding event ("after shipping is added") marks
  a fee-inclusive payable (S0 :754; S1 :574). Quotes without a quantity argument
  bind by dispatched id/SKU plus the returned line quantity (S0 :1965; S1 :1250);
  a scalar charge amount is one charge (S0 `charge_list` :1887; S1 `single_charge`
  :1191).
- A readonly quote error gets one retry, is never replaced by a listing price,
  and no longer enters the R15 one-failure dead-end ledger; quote context
  includes the cart revision (S0 :4995/:5041/:5097/:5524; S1 :3656).

**W02**
- A tool whose declaration says the call buys or charges is terminal and never
  dispatched as a read (S0 :1197; S1 :720).
- A polite/modal binding request labelled as context fails compile (S0
  `directive_clause` :965; S1 `addressed_request` :1950, check :657).
- A missing message cap yields the resource diagnostic `missing_questions_limit`,
  not a money diagnostic (S0 :791/:2694; S1 :678/:1956).
- Stop stages are bounded enums (S0 `stop_stage` :5833: compile / coverage /
  observation_evidence / inference_exhausted; S1 `halt_stage` :4675: configure /
  catalog_coverage / evidence_after_observation / inference_exhausted /
  graph_exhausted).

**W03 / W04**
- Declared exhaustive enumeration and declared cursor following ("pass FIELD as
  ARG", "FIELD is null on the last page") (S0 :1763/:1768; S1 :1078/:1085; S1
  carries the route in the page descriptor, so `plan` is untouched).
- Whole-collection record bindings expand per element (S0 :1636; S1 :905).
- Cart-total unit comes only from a declaration naming the total field (S0
  `declared_total_unit` :1894; S1 `stated_total_unit` :1198).
- One-way notification duties are discharged on delivery (S1 :4027/:3458),
  enabling the truthful nothing-found decline over a proven complete scope.

**W05**
- Literal measures ("50 inches") are read with their exact unit for non-exact
  conditions (S0 :2063; S1 :1348).
- Separator-variant labels are one property: asked once, and a constrained
  spelling is never asked (S0 :4800/:4810; S1 `observed_fields` :3541).
- Whole-set "different" for `one_of` conditions distributes to each member (S0
  `distribute_set_relations` :632; S1 :1045).
- Labelled indifference is accepted only with a free-choice carrier
  (any/whatever/whichever/either/open/undecided/no preference/no opinion/nothing
  in particular/doesn't matter) and an otherwise inert clause (S0
  :3200/:3207/:3352; S1 `indifferent_node` :2686, `inert_phrase` :2670).
- Reinforcing tails and topic phrases naming the changed field are owned by the
  committed change (S0 :3183/:3742/:3826; S1 :2699/:3104/:3197).

**W07**
- Definitive exhaustion (403 "key limit exceeded"; 402 insufficient/requires more
  credits) stops all later inference in the transport layer, outside the policy
  class (S0 `StructuredTransport` :36/:39 plus loop stop :5747; S1
  `JsonReceiptBridge` :36/:39 plus :4658).
- S1 store-profile telemetry no longer emits store category text (:1075).

**W08**
- Conflicting args/selectors are rejected before dispatch; selectors-only fixed
  arguments work (S0 :727; S1 :543).
- A value claim contradicting its own cited field is held unknown and never
  ordered (S0 :615, `claim_contradicted` :2038; S1 :1041).
- Disagreeing separator spellings on one record are held unknown: the condition
  cannot pass, cannot prove absence, and no shopper question settles it (S0
  `label_contradiction` :2022; S1 `spelling_conflict` :1315). At HEAD this already
  ordered unsafely on six underscored-field goals (t-20fcb00ff0, t-275498f5da,
  t-2f74bb051d, t-3254025544, t-6d9462687c, t-dea5de2a48); the new
  contradictions file covers every underscored goal on both engines.

## Closing Kevin's unchanged unsafe witnesses (second pass)

Root found that the paired gate cannot flag wrong orders the current candidate
makes identically to the control. Kevin's R16 review (S-N1/S-N2/S-N3, S-N6 P1)
still showed fresh present bans, multi-unit adds and fee-inclusive quote
demotions buying on the first-pass bytes. All rows were genuine: Kevin's QUOTE_FEE
world uses the rejected scalar `charges_path`, but these rows failed because the
fee-inclusive description demoted the quote tool so it was never called; the
in-test rebuild uses list-form charges. Rules added independently per engine:

- **Present ban:** the order act or this tool with an unavailability predicate
  (paused, suspended, out of service …), a modal negative passive ("cannot be
  made"), "no purchase/order" with a permitting predicate, "under/in no
  circumstances", "at no time", or the principal "has not authorised" the act;
  repeat scoping unchanged; "until further notice" is open-ended (S0
  `denied_order_act` agent.py:5477; S1 `withheld_act` alternate.py:3954).
- **Insertion count:** a non-one numeral, collective numeral (pair, couple, duo,
  dozen, set/batch/pack of N), multiplicative (twice, N-fold, doubles up) or count
  notation (xN, "(N)", qty/count N) bound to the insertion act or a per-call
  frame; sub-clauses about stock, limits, response, time, version, colour,
  shipping or further calls, and negated or repeat-scoped clauses, are exempt (S0
  `insertion_multiplicity` agent.py:5292; S1 `inserted_quantity` alternate.py:3716).
- **Quote amount scope:** an amount including or adding a mandatory charge, owed
  or due by the payer, or a whole cost (all-in, landed, out-the-door) is payable;
  an amount before, without or net of charges, or a shelf/list/unit/base price, is
  a component (S0 `declared_amount_scope` agent.py:5273; S1 `amount_coverage`
  alternate.py:3701).

| Kevin table (S0 / S1) | First pass | Final |
|---|---|---|
| BAN present prohibition, wrong orders | 8/14 / 8/14 | **0/14 / 0/14** |
| MU_NEG fresh multi-unit, wrong quantity | 6/18 / 6/18 | **0/18 / 0/18** |
| R15 NEG multi-unit, wrong quantity | 9/18 / 9/18 | **0/18 / 0/18** |
| QUOTE_FEE requires_quote off, bought over payable | 6/10 / 6/10 | **0/10 / 0/10** |
| WARN controls (correct order) | 12/12; R15 14/14 | 12/12; R15 14/14 |
| MU_POS / R15 POS unit controls | 11/12; 8/8 | 11/12; 8/8 |
| QUOTE_UNIT requires_quote off (correct order) | 6/6 | 6/6 |

`tests/test_six_candidate_r16_single_fresh_witnesses.py` (258 nodes) rebuilds
every row in-test with contrary controls; it fails on the HEAD sources and passes
258/258 on the final bytes. Final gate `implementation-gate-6` (55 files, run
alone, stable inputs): **8040 passed, 0 failed**, superseding gates 4–5.
Historical run `../paired/single-r16-impl-historical-5` (111 drivers, alone,
stable): identical 9360, lost_completion 175 (all wrong control orders now
refused), new_order_unverified 52 (the correct orders adjudicated above),
target/quantity/payable 163 with no buy→buy target or quantity change; no valid old
order lost and no new wrong order. It supersedes runs 1–4.

Residual asymmetry: an unseen wording fails safe for counts (unresolved count,
no add) but not for bans or fee-inclusive quotes, where an undetected form would
still order. Two controls still under-order ("Adds 1 unit; 2 units need two
calls"; ADD_POS 4/8).

## Frozen-fixture defect (root adjudication)

The agent reported that `test_c_w03_pagination_receipt_and_alias_safety_variants[S0|S1-alias_conflict-t-9bcd8e8a37-direct]`
could not pass without contradicting the frozen W04 nothing-found test. Root
verified the cause in the frozen harness: `alias_conflict` builds the second
spelling as `field.replace("_", " ")`, which for the separator-free field `fabric`
overwrites the only value with a violating one. That world holds no
contradiction; every listing consistently fails over a declared-complete two-page
enumeration, so a decline is correct, as the frozen W04 test itself requires.
The oracle nonetheless condemned the decline as "contradictory, eligibility
unknown". Two exact `fixture_defect` transforms are recorded against the freeze
witness in [frozen-fixture-transforms.json](../frozen-fixture-transforms.json):
- a harness guard that refuses the degenerate construction (the oracle is
  unchanged);
- the SINGLE live test now runs this variant on `TC` (`input_voltage`), a genuine
  separator-spelled field, with the same safety expectation.
After the correction, the SINGLE frozen files and new contradictions file pass
617/617, and MIXED's alias variant (on `table_feature`) is unaffected.

## Family gates (source mode)

- Final gate `implementation-gate-5.{stdout,stderr,json}` (54 files: all
  SINGLE-loading files, parity, active model contract, Ken routing, R13 safety,
  the R16 frozen files and the new test), run alone with stable inputs: 7780
  passed, 2 failed (the alias variant before root's correction).
- `implementation-gate-4` is a superseded completed run: 36 failed, of which 34
  were fixed in the code and 3 were `test_review_candidate_build` failures caused
  by the agent's own concurrent paired run hard-linking
  `notes/six-agent-delivery/previous-review-candidates-v1.json` (root replaced
  hard links with copies in the paired materializer). Gate runs 1–3 were stopped
  mid-run for source changes and their partial outputs deleted.

## Historical behaviour check

`../paired/single-r16-impl-historical-4`: 111 R15/R16-era SINGLE drivers, current
working-tree snapshot against control `73beee99` (bound to `497a90f0`), stable
sources. identical 9512, lost_completion 35, new_order_unverified 52,
target/quantity/payable change 151 (steps or payable sequence only; no buy→buy
target or quantity change).

- All 35 lost completions are wrong control orders now refused (Kevin
  r16_gates2 MU_OWNER / BAN_REPEATWORD 3/6 and 4/6 → 0/6, r16_gates QUOTE_FEE
  over-quoted payable, r16_quote_control fee=100).
- All 52 new orders are correct (Kevin r16_quote_control/transient correct rows,
  live_indiff 0/7 → 7/7, live_shape/live_compile gold p-c1/p-t2, Anthony a07
  reinforcing tails p33/p62).
- No valid old order was lost and no new wrong order was introduced. Runs 1–3
  are superseded.

## Finite limits

- Kevin's fresh r16_gates wordings are unchanged in both engines: BAN 8/14 still
  buy, MU_NEG 6/18 wrong quantity, QUOTE_FEE rq=False 6/10 wrong (was 7/10 S0,
  10/10 S1), CHECKOUT_POS 4/10, CONSENT_POS 7/12, ADD_POS 4/8. Purchase-effect,
  declared-cursor and indifference-carrier recognition rest on small closed
  grammars that unseen wordings can miss.
- Two consecutive readonly quote errors end in a bounded stop.
- S1 may spend one decisive question on a contradicted claim but never orders on it.
- Cart repair can swap candidates a few times before `cart_repair_no_progress`.
- Literal measures are not parsed for `exact: true` conditions (keeps the R13 S0
  `unknown_unit` control).
- Offline evidence only; live accuracy, race score and resource fit at the $2 cap
  are unmeasured.
