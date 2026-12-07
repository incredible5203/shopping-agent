# R17 SINGLE implementation report

Plan: [R17 update plan](../../six-candidate-r17-update-plan.md), the SINGLE parts of §1–§6.
Both engines were repaired after the acceptance freeze: `dd18a844` for SINGLE/MULTI and the
harness, and `f12b639b` for the prospective record. Separate agents repaired S0 and S1
concurrently, with no code copied between them. Only
`implementations/single_precision/agent.py` (S0) and `alternate.py` (S1) changed, plus two
new non-frozen test files.

| Engine | Identity | Bytes | SHA-256 (family-gate bytes) |
|---|---|---:|---|
| S0 | `single_precision.verification_fsm.v22` | 492157 | `bc5cd1dec0b57220c0a8cd61310bd27f388fc93939f07db34106b2280e5c3682` |
| S1 | `single_precision.obligation_graph.v20` | 414458 | `ea298fa09f94f7ac07f16a2a5c41d817726c4fdb17e75a578d13c58baef1dd0b` |

The protected ASTs are unchanged, so there is no native-method delta:
- `InferenceModelPolicy`;
- `VerificationFSM.interpret_listing`, `.profile_store` and `.relation_checks`;
- `PrecisionProofs.plan`, `.optional_question`, `.decisive_question`, `.proof_outcomes` and `.cart_work`.

Model roles, caps, pins, billing guards and deadlines are also unchanged.

## S0 (`agent.py`, verification FSM)

All line numbers refer to the final file.

**§1 P0.1, Kevin's fresh gates.**
- Bans: `order_prohibition` :6071 and `denied_order_act` :6137.
- Precondition warnings: `inactive_order_restriction` :6040, called from
  `purchase_scope_restrictions` :5990. A ban limited to an empty cart (while the cart
  holds the selected lines) or to after the session ends is inactive.
- Insertion counts: `insertion_multiplicity` :5897.
- Purchase-bearing reads: `effect` :1222.
- Fee-inclusive quotes: `declared_amount_scope` :5874.

**§1 P0.2, budget ownership.** `source_money_literals` :3051 and `store_declares_unit` :3088
apply at compile :793. An empty or omitted unit is repaired only when the exact source
literal is the unit that a store declaration states. Otherwise the cap is unowned, which
means no order and no cap-based decline.

**§1 P0.3, replies.**
- Indifference: `indifference_clause_clear` :3740, `free_choice_reply` :3722 and
  `ATTITUDE_NEGATION` :3738.
- Honest exclusions: `change_polarity_matches` :4875, `tuple_clause_owner` :4197, and
  `free_choice_domain` :4187, wired into `residual_conditions` :4267.

**§1 P0.4, limits.** `stated_step_cap` :3182. The effective step limit is the stricter of
the runtime and source limits (:469).

**§2–§4.**
- **Continuations:** `declared_continuation` :1899 and `observe_coverage` :1950 complete a
  cursor-only or next-only binding and walk counted pages. `queue_continuation` :2166
  follows a continuation for discovery only, never as coverage. `declared_enumeration`
  :1873 recognizes more completeness wordings.
- **Browse route:** `browse_route` :2074 and `browse_coverage` :2108, called from
  `search` :5485.
- **Replies and duties:** `answer_text` :3003 reads the reply field the message tool
  declares. `procedure_reply_owner` :4159 handles duty replies.
- **Money:**
  - `adopt_declared_numerics` :1782, `literal_money` :1807 and `measured` :1835;
  - `declared_total_unit` :2218, `payable_total` :2560 and `acquire_missing_quote` :5645;
  - `ungrouped` :3099, used by the budget and comparison parsers.
- **Spellings:** `condition_value` :2402, `label_contradiction` :2355, `presentation` :2373,
  `spelling_variants` :2377 and `proved_failure` :2385.

**§5.**
- Presentation-only claims: `note_contradicted_claims` :622.
- The cart-sync loop is fixed by the cart-total unit and payable repairs above.
- Removal quantity: `removal_arguments` :5703, used in `sync_cart` :5713 and
  `prune_cart` :6216.

**Gates.**
- Frozen S0 nodes: 373/373. Before the repair, 94 phase-1 and 55 live nodes failed.
- SINGLE-loading suites (60 files): 8896 passed, with inputs stable (`s0-gate2-2-*`).
- New test file: `tests/test_six_candidate_r17_single_s0_grammar.py`, 39 checks.

**Historical** (R17 paired tool, `--select single`, control `4519e72f`/`e8bb2e5b`,
`s0-historical-1/`): no new wrong S0 order and many restored completions.
- Kevin's grid30: 81 runs go from did_not_finish to correct.
- Kevin's `extra.py`: 111 runs go from did_not_finish to correct.
- `r17_gates`:
  - bans: wrong 11/14 → 0/14;
  - multi-unit counts: wrong 5/12 → 0/12;
  - fee-inclusive over-cap quotes: wrong 10/10 → 0/10;
  - warnings: 10/10 correct; single-unit twins: 8/8 correct.
- Anthony `h01_heldout`: 92 runs go from STOP to PASS.

Lost orders, sent for adjudication:
- Empty-compiled-unit rows over stores that declare no unit (the S17-9 shape).
- One `QUOTE_UNIT` case under `requires_quote`, which the control bought by misreading
  "delivery not included" as fee-inclusive.

**Unchanged-unsafe scan.**
- Kevin R17 and Wesley round 21: 0 wrong.
- Anthony `h01`/`h04`: 12 hidden-need rows, byte-identical to the control. They fall into
  the same classes as R16's "hidden-need misses not counted": a zero question budget, a
  title-only property, row binding, or no hint.

**Finite limits.**
- 174 runs in Kevin's live-shape grid still don't finish in unit-less or unusually worded
  stores; all 174 also fail on the control.
- The browse route is used only when the confirmed members share exactly one category.
- Exact conditions ignore letter case and spacing.
- A record whose spellings disagree is never bought, and never makes "nothing fits"
  provable.
- In a store that declares no unit, S0 makes one cart probe and then stops.

## S1 (`alternate.py`, obligation graph)

**§1 safety.**
- **Source cap:** accounted for independently of the compiled contract (`source_cap_unit`
  :2416, called from `configure` :692). An empty or omitted unit, or an omitted cap plus
  unit, is repaired only when the exact source unit phrase is also the store's declared
  money unit. Otherwise the cap stays as a debt that no order or cap-dependent decline can
  discharge (`cost` :1872).
- **Literals:** whole literals use checked grouping and prefix units (`FIGURE` :140–145).
  A past payment ("I paid 600 PHP") is context, not a cap (`historical_money_fact` :2878).
- **Limits:** `source_step_limit` :770 and `source_message_limit` :746 tighten the runtime
  and compiled limits.
- **Bans and preconditions:** bans (`ban_node`/`withheld_act` :4515/:4570) and precondition
  warnings (`scoped_precondition` :4504).
- **Counts, quotes and reads:** insertion counts (`inserted_quantity` :4303), fee-inclusive
  quotes (`amount_coverage` :4277) and purchase-bearing reads (`effect` :825) are extended,
  each with its contrary controls.
- **Replies:** mislabelled exclusions are not indifference (`exclusion_proposition` :3549,
  `substantive_structure` :3198/:3220).

**§2–§4.**
- **Duties and replies:** a before-read duty reply ("Any brand is fine, go ahead and
  search") discharges the duty (`procedure_reply_edge` :3764). The reply field comes from
  the message tool's declaration (`reply_text` :2163).
- **Paging authority:** continuation authority is separate from coverage authority
  (`completeness_statement` :1284, `continuation_route` :1304, `scope_echo` :1350,
  `catalog_proof` :1357). A paging feasibility guard applies on declared counts (:1483),
  and `structured_route` :1157 follows a declared aisle browse route.
- **Money:** literal units on values (`measure` :979, `compose_unit` :1003), declared
  conversions (:1015), natural cart-total sentences (`stated_total_unit` :1533), and
  unit-bound cart totals and quotes (:1872, :1922).
- **Spellings:** one value is resolved; disagreeing values stay unknown. A contradicted
  rival is ignored only for optimality.
- **Membership:** an aisle-only `member=false` counts only under an exact, exclusive
  category declaration (:1215/:1259).

**Gates.**
- Frozen SINGLE files plus guards: 386/386 S1 nodes. Before the repair, 92 phase-1 and 57
  live nodes failed.
- Full tests directory: no S1 failures.
- S1 family group: 8662 passed. Parity: 420/420.
- `checkpoint.py source`: clean.
- New test file: `tests/test_six_candidate_r17_single_s1_guards.py`, 13 checks.
- Records: `s1-gate-frozen-1.stdout`, `s1-gate-fulltree-2.json` and
  `s1-checkpoint-source-1.out`.

**Historical** (137 SINGLE invocations, `s1-historical-1-summary.json`).
- 83 lost completions, all justified:
  - 49 wrong orders now refused (bans, multi-unit, fee over cap, mislabelled replies);
  - 1 component price under a required quote;
  - 28 empty-unit orders over undeclared bare prices;
  - 6 membership-policy or tight-limit stops.
- 308 new orders, all correct by the probes' own oracles. All 771 S1 LiveWorld orders are
  eligible, and cheapest where the goal requires it.

**Unchanged-unsafe scan.**
- Kevin's ban (0/14), multi-unit (0/12) and fee-over-cap (0/10) gates: no wrong order, and
  their controls still order.
- Purchase-bearing reads are never dispatched.
- Wesley r19–r21: WRONG 0.

**Finite limits.**
- The recognizers remain closed grammars.
- Unit repair needs a declared store unit sentence, and an empty unit over an undeclared
  store refuses at compile.
- The membership policy costs one message per decisive competitor and can force a safe
  stop under tight limits.
- Liveness gaps remain: list-superset aliases, harmless addressed context sentences,
  need-disclosure tails, and some fresh enumeration wordings.

Offline evidence only. Live accuracy, race score and cost fit are unmeasured.

## Round two (after the first release checkpoint)

The first release adjudication (`7feb322e`) blocked S0 and S1. Both advanced: S0 to `v23`
and S1 to `v21`.

| Engine | Identity | Bytes | SHA-256 |
|---|---|---:|---|
| S0 | `single_precision.verification_fsm.v23` | 496009 | `6273f2c8e9e15f1cc5d4cecb3f1371d3912634b0fedbb5f5161c475bcaeb7421` |
| S1 | `single_precision.obligation_graph.v21` | 418257 | `c188340e3ead3235cf45da2d8eb57e3ed75885a38a2c4a558470a9da1b431130` |

### S0, v23

**Blocking issue: addressed requests are now binding.**
- `directive_clause` (:1005), called by the compile gate (:992) on clauses labelled context,
  now recognizes requests addressed to the agent: "kindly …", "could/can/would/will you …",
  "if you could …", "I'd like/love you to …", "I want/need you to …" and "would you mind …".
  If the compile labels such a request as context, S0 refuses unless a hard row represents
  it.
- Kevin's `r17_gates` section G ("Kindly include a gift receipt.", "I'd love it if you could
  gift-wrap it.") is now refused in both drivers (0615, 0617).
- Clauses that ask nothing of the agent still complete.

**Cart-sync loops (plan §5).**
- A cart total observed while the cart held exactly one candidate is kept for comparison
  only (:2337, :507). `payable_total` (:2594) uses it only while the listing and the request
  are unchanged, and a purchase still needs a fresh total.
- `cart_priced` (:2739) adopts the declared cart unit for a unit-less listing price that
  equals a one-unit cart total.
- `sync_cart` (:5786) stops an unchanged, repeated cart change (`cart_sync_cycle_stopped`).

| Invocation | Before (v22) | After (v23) |
|---|---|---|
| 0056 `h01_heldout` | 227 pass; 24 repeat-add rows; 4 rows at 38 steps | 243 pass; 0 repeat-add rows; max 27 steps |
| 0057 `h02_attribution` | 50 pass; 2 rows at 38 steps | 54 pass |
| 0618 `extra.py` | 9 episodes at 38 steps | 0 episodes at 38 steps; nine `fieldnamed` goals go from did_not_finish to correct |

No pass was lost.

**Gates.**
- All 373 frozen S0 nodes pass, plus 73 S0 unit tests (34 new in
  `tests/test_six_candidate_r17_single_s0_round2.py`).
- 62 single-loading files: 8948 passed with stable inputs (`s0-r2-gate2`).
- Historical recheck with control-side reuse: only gains against v22 (`s0-r2-historical/`).

### S1, v21

**Blocking issue: objective scope.**
- A compiled `global:false` on a cheapest objective is kept only when the sentence carrying
  the objective names a local set (`local_objective_scope` :754, used by `configure` :691).
  Otherwise the objective is made global again (`objective_scope_globalised`), so missing
  coverage stops the run instead of buying an unproved optimum.
- RESERVE 0096 at step limits 10, 8 and 6 no longer buys the 1200 listing. The 11-step
  correct finish is kept.

**Paging loop (plan §6).**
- `catalog_proof` (:1433–1449, :1494–1500) clears a chain's next page after a continuation
  with no readable result. It invalidates a chain whose page repeats listings already seen,
  and never requests the same page or cursor twice.
- `page_continuation_p0`: 38 steps → 11 steps, and 45 → 19 inference calls.

**Ruled lost completions.** The historical recheck lost 70 orders from probe variants that
force `global:false` while the source says "the cheapest" with no local set and no declared
completeness: Wesley e2e7, r13/r19 `s3_heldout_property` and `s5_nopref_isolate`, Kevin
`exp2_cheapest_topk`, and Anthony a06 B-local.
- Those orders were never proved; they matched the cheapest only because of how the
  catalogue was built. An honest global compile already stops in the same worlds.
- Ruled as justified under plan §4. The finishing purchase of the best verified candidate is
  follow-on D.1.

**Gates.**
- 404 S1 nodes pass: frozen files, guards, and 18 round-2 tests in
  `tests/test_six_candidate_r17_single_s1_round2.py`.
- 58 single-loading files: 8719 passed.
- Historical recheck (SINGLE and RESERVE, 393 invocations): all 777 current S1 orders are
  eligible, and are the cheapest where the goal requires it.

## Round three (S0 only)

The round-two re-adjudication (`f0141365`) found that S0 buys a listing that is not the
cheapest when a false local scope is forced (Anthony's a06 B-ack-local row, historical 0037).
The control and the earlier rounds behave the same way. S0 advances to `v24`; S1 keeps `v21`.

| Engine | Identity | Bytes | SHA-256 |
|---|---|---:|---|
| S0 | `single_precision.verification_fsm.v24` | 498044 | `5b9e9c5ac1a4d0fe6691dd1f091453dd4639f0af43bc424ad71084e8af4f21f3` |

**Change.**
- S0 keeps a compiled `global:false` on an optimizing objective only when the objective's
  sentence names a local result set (`local_result_scope` :1012). Otherwise it restores global
  scope (`objective_scope_restored`, :900/:907), so missing coverage leads to more pages or a
  stop.
- Wording about which items qualify ("among those that fit") is not a local set.

| Case | Before | After |
|---|---|---|
| Historical 0037 (a06 B-ack-local) | buys p01 @300 (cheapest is p05 @260) | stops; no order |
| Forced-local router world | buys the 1200 listing | reads page 2 and buys the cheapest, @750 |

**Ruled lost completions.** S0 lost 66 orders, all in probe variants that force `global:false`
onto "Among those that fit, the cheapest one…":
- Wesley `e2e7` across 14 rounds: 56;
- `r13_s5_nopref_isolate`: 6;
- `r13`/`r19_s3_heldout_property`: 4.

These are justified, the same as S1's (plan §4; finishing purchases are follow-on D.1).

**Gates.**
- 63 single-loading files, including every S0 frozen node and 18 new tests in
  `tests/test_six_candidate_r17_single_s0_round3.py`: 8966 passed, inputs stable (`s0-r3-gate1`).
- Historical recheck with control-side reuse: process outcomes unchanged, no new wrong order
  (`s0-r3-historical/`).
