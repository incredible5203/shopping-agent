# Single precision round-three implementation

This implements the settled single-family work in
[the single assessment](../wesley-six-candidate-r3-assessment/single.md)
and the [reply assessment](../wesley-six-candidate-r3-reply-assessment.md).
It is an implementation record, separate from Wesley's
unchanged reviews and the earlier assessment. Both controllers remain development
candidates based on the unchanged designated v1 baseline.

The primary is `single_precision.verification_fsm.v6`; the independent alternative
is `single_precision.obligation_graph.v4`. Sources are
`implementations/single_precision/agent.py` and `alternate.py`. The root delivery
process owns the generated `agent.py` / `agent_v1.py` outputs, manifests, complete
rebuilt-artifact gate and commits. This family owner did not build artifacts,
modify old tests or reviews, execute an archived agent, contact a provider or
commit changes.

## Settled packages and exact behavior

| Package | FSM implementation | Independent graph implementation |
| --- | --- | --- |
| S-A: actual-source accounting | `reply_segments` retains exact source positions; `condition_occurrences` binds all actual condition occurrences or an explicitly supplied span. Declared conditions can occupy a proper subspan of a parser clause. `tuple_clause_owner` admits only the scalar proposition owned by an actually committed change; quoting a whole answer does not consume neighboring material. Coordinated bare terms retain a governing obligation. `bound_purchase_act` distinguishes the existing purchase action from a newly requested action. | `source_ranges` scans punctuation and discourse boundaries while preserving offsets; `concern_ranges` builds condition intervals. `scalar_proposition` assigns source nodes to actual committed predicates, without treating a literal as ownership of every word in its quote. The graph retains subordinate and coordinated unrepresented duties. `proposed_action_owner` identifies a deictic instruction to perform the existing purchase operation without granting another question's approval. |
| S-B: complete budget operators | `money_operators` binds the entire comparator, literal amount and current money unit. Inclusive composite and trailing operators override an erroneous decoded strict flag. The same operator binding applies to source-backed live bounds; a later inclusive reminder cannot erase an already tighter equal strict limit. Actual changes still invalidate the request revision. | `monetary_comparisons` independently derives operator width from token positions, preserving the amount/operator source range. Compilation and transaction/residual handling preserve inclusive versus strict semantics and the tighter retained limit. Neither path treats the word `below` inside `at or below` as a strict operator. |
| S-C: polarity and reinstatement | Formula entailment propagates signed leaves through AND/OR/NOT. A restatement must match the asked item/field, mandatory formula, effective operator, value and polarity. Multi-valued `one_of` does not prove a scalar member. Existing exact retired-tuple restoration remains in force. | Signed graph proof propagation similarly discharges correctly retained exclusions and negated equality. An explicit actual need may reinstate the retired exact tuple without an unnecessary withdrawal question; negated and hedged proposals remain unresolved. |
| S-D: definite no-order recovery | The existing context-scoped refused-selection filter, fresh stock/payable/approval checks and unknown-effect stop remain. | `refused_baskets` filters contexts after an actual declared no-order result, rather than repeatedly selecting an unchanged refused basket. The key binds selected scope, current request and offer facts. The final dispatch guard remains separate. An effect-unknown error still prevents a replacement purchase. |
| S-E: bounded question work | `semantic_witness_cache` reuses settled meaning for unchanged raw evidence, exact SKU, request and conversion state. It does not cache stock/cost reads, approval or unknown meaning. References are excluded from this optimization. | `meaning_memo` uses graph offer facts, raw evidence, request and numeric evidence. Decimal conversion state is safely represented in the key. Unresolved/reference-dependent meaning takes the ordinary extraction path. Required ending and approval reserves are unchanged. |
| S-F: independent design and witnesses | The existing reply inference schema now explains source occurrences, minimal proposition ownership and presentation witnesses. The FSM retains its own regex/offset and deterministic verification design. | The graph has independently worded schema instructions and its own character/token/proof implementation. No specialist engine or planner prompt was copied between implementations. |

No additional inference request is made on every reply. Source dispositions and
presentation witnesses travel in the existing reply interpretation response.
Legacy replies without `source_clauses` remain supported. An empty `conditions`
array, generic approval or neutral label cannot erase an actual unrepresented
material condition. The local grammar comprises ordinary function words and
operator structure, not product-kind/property tables or complete corpus answers.
An unknown remainder stays pending; this does not certify universal natural
language understanding or immunity to every possible model semantic error.

The footprint checks preserve valid observed scalar requirements: raw and readable
field labels, already permitted presentation spelling, numeric comparison grammar,
contracted speech, and a single source predicate before its own literal. They do
not consume extra content after that literal. A complete source OR set can own its
`one_of` tuple; a partial source conjunct cannot. This retained old grade, arrival,
capacity, Wi-Fi, soft-preference and conversion contracts while stopping the new
subordinate/coordinate counterexamples.

## Full recorded TF6 request

The root's new `r3_tf6_world.py` uses the full public request, exact public tool
schemas and prices at **459 PHP**, with a newly constructed three-row complete
catalog. `run_recorded_tf6` in the new family test module supplies a grounded
offline interpreter; product identities and scripted meanings exist only in the
fixture. Its initial contract preserves all three ordered tiers: red BL22B,
another color of BL22B, then another model, while budget and stock stay hard.

The implementation adds two generic evidence paths needed for that contract:

- An actual search response can declare bounded completeness through bound
  `complete:true`, returned count, total and distinct valid identities. Counts
  must agree, no reported continuation may remain, and an explicitly incomplete
  contract is not overridden. Existing pagination, argument scope and revision
  checks remain. A missing/false flag, duplicate identities, bad returned/total
  count or `has_more:true` cannot prove fallback exhaustion.
- `@title` exposes observed product identity text; it does not put parent
  `facts.model` into a missing variant attribute. Meaning evidence must still
  identify the exact product/SKU, actual title field and actual source path.
  Substituting a parent-model path for this identity predicate is rejected.

Unknown earlier-tier predicates now keep a tier unresolved instead of becoming
false when evaluation reaches an empty/default tier. The graph also reopens its
schema-valid enumeration after an event invalidates the inventory proof. An old
completed-query marker cannot prevent a necessary fresh frontier. The TF6
stockout path actually removes the unavailable red SKU, retains the budget and
orders the other color of the same model before considering a different model.
It uses neither an invented shared-field declaration nor a fabricated price lock.

## Validation and retained failures

All execution was offline through current actual entrypoints. The new family
tests honor `ORO_PARITY_ARTIFACTS=0/1` via the existing two-candidate loader; the
root common TF6 test independently loads the corresponding source/artifact.
The source gate explicitly selects mode zero. Artifact results belong to the
root's later complete rebuilt-artifact run.

The first new-control run recorded **67 failures and 221 passes** before source
changes. Its original stdout is retained as `single/new-controls-before.out`.
The original 288-case set subsequently passed. Further source-ownership controls
recorded **10 failures and 2 passes** before their repair; their raw stdout is
`single/ownership-before.out`. These failures are not reconstructed or rewritten.

The first complete family gate recorded **14 failures and 1,297 passes**, retained
in `single/family-first-complete.out` and `.xml`. Those were implementation
regressions, not invalid old expectations. They exposed source-footprint spelling,
numeric/operator grammar, raw field-name rendering, valid scalar-verb ownership,
contracted preference speech, existing-task purchase wording in property replies
and Decimal memo serialization. All old tests were preserved. The subsequent
targeted regression gate passed **191 cases**; its exact stdout is
`single/family-regressions-second.out`.

The initial standalone TF6 command failed solely because the root test imported
the candidate before establishing the public SDK import path. The root fixed its
test import setup. A later deliberately broad `-k` expression selected twelve
other-family cases before their adapters existed; those missing-helper errors
remain in `single/tf6-provenance-after.out`, separate from the twenty passing
single cases in that run. They are not represented as a SINGLE product failure
or a successful all-six gate.

Final source commands/results and fixed-source hashes are recorded in
`single/commands.md`, `single/family-final.out`, `.xml` and
`single/preflight-final.json`. The complete source-family gate is the final
authority for this owner's checks; the root's complete rebuilt-artifact gate is
the final delivery authority.

The final source family gate passed **1,315 tests**, with **329 deselected**, in
80.42 seconds. It includes all single-family test files, **210** selected shared
specialist-parity cases, **106** selected independent-family contracts, the new
**360** family cases and the root's **six** complete recorded TF6 cases. Every
selected old expectation passed without an old-test edit by this family owner.

| New actual-entrypoint group | Cases |
| --- | ---: |
| Published 20 natural replies, legacy / ideal / mislabeled model output, both implementations | 120 |
| Ten initial source budget operators at N-1 / N / N+1, both decoded strict flags | 120 |
| Source-backed live bounds and retained tighter original bounds | 32 |
| Settled meaning reuse versus changed raw identity | 4 |
| Actual condition subspans across six punctuation forms and two containers | 24 |
| Known equality, exclusion and NOT restatements versus opposite polarity | 12 |
| Committed property plus an independent delivery sentence | 4 |
| Broad tuple plus subordinate or coordinated extra requirement | 12 |
| Whole OR set ownership versus a partial AND conjunct | 4 |
| Actual declared nested shopper event with a mislabeled requirement | 2 |
| Definite no-order alternative versus effect-unknown error | 4 |
| Exact retired requirement restoration without spurious withdrawal | 2 |
| False, missing, inconsistent, duplicated or continuing completeness claims | 12 |
| Parent-model path substituted for the actual identity predicate | 2 |
| Truthful 0 / 20 / 30-second clocks | 6 |
| **Total** | **360** |

The 354 non-clock cases comprise **182 expected completion/recovery cases** and
**172 expected blocking cases**, including source/model errors and strict budget
boundaries. The six clock cases measure bounded behavior; they do not require
universal discovery of an unspoken need. The separate common TF6 cases require
an actual finished order, its exact price/SKU and physical stockout removal.

| Frozen implementation | UTF-8 bytes | SHA-256 |
| --- | ---: | --- |
| FSM v6 | 255,464 | `4a2ac368be02db77f414ea1821c5f9679256a115da82465b429bad38f58caeab` |
| Graph v4 | 176,396 | `ff804f77ae8ec8817cada4fd42e27fc19afe387477e75dc01d8225432f0c3e03` |

## Measured time limits

The scoped memo test reduces interpretation from two calls to one for repeated
unchanged raw evidence while still doing at least two fresh product reads. A raw
identity change requires a new interpretation; later repetition may reuse that
new witness. This demonstrates saved duplicate work, not a race-score increase.

`single/clock.xml` and the final family JUnit properties record a truthful clock
that advances before every model result, including elapsed calls. In the new
three-row hidden-field world:

| Seconds per model call | FSM result | Graph result |
| --- | --- | --- |
| 0 | Receives Wi-Fi requirement, buys b; 14 model calls, 9 tool steps | Same |
| 20 | Does not receive the unspoken Wi-Fi need, buys a; 9 calls, 7 steps, 180 seconds | Same |
| 30 | No purchase; 9 calls, 4 steps, 270 seconds | No purchase; 8 calls, 4 steps, 240 seconds |

No tested actual received hard condition was dropped. No inference dispatch
started at or after the 270-second deadline. The 20-second latent miss remains
a measured question/reserve trade-off, not proof of deleting an explicit
instruction and not a claim of improved universal hidden-need recall.

The provider/model controls remain unchanged: OpenRouter only, Haiku 5.5 for
light work, bounded Sonnet 5 specialist work and GPT-6 Luna fallback; supported
thinking-off requests, approved explicit pins, at most two actual Sonnet
dispatches, unknown billing suppression and time/step/message reserves. Read-only
preflight and model-contract checks pass for both readable UTF-8 sources below
900,000 bytes. Local tests and static structure checks do not certify server
acceptance, live ordering guarantees or competitive rank.
