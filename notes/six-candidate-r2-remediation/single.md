# Single precision: second six-candidate remediation

Status: both independent source implementations are updated and their source
regression gates pass. Generated artifacts, registries and global delivery
validation belong to the root delivery record. This note does not claim a live
score, practice evaluation or server integrity clearance.

The implementation follows
[the independent family assessment](../wesley-six-candidate-r2-assessment/single.md)
and [the settled cross-family plan](../wesley-six-candidate-r2-assessment.md).
Wesley's review, published probes, prior assessment evidence, development bases
and controls were not edited by this family work.

## Source identities

| Source | Identity | UTF-8 bytes | SHA-256 |
|---|---|---:|---|
| `implementations/single_precision/agent.py` | `single_precision.verification_fsm.v5` | 244514 | `98a72407d0c2ca7557dfc2787183e03ccc639b3366c518a0ffc8cc60f23941c3` |
| `implementations/single_precision/alternate.py` | `single_precision.obligation_graph.v3` | 163154 | `283a36dd564e11c316196e5457653a553efc0ccbce47d3edb903ecfb1a4160ec` |

The FSM and obligation graph retain their separate engines, state and prompts.
No common runtime, archived implementation, compression, generated wrapper,
lookup table or padding was introduced. The requested final filenames remain
`agent.py` and `agent_v1.py` after the root rebuild.

## Implemented packages

| Package / findings | Concrete behavior |
|---|---|
| P0-A; S0-N1, S1-N1, previous conditional-approval gap | The existing reply extraction can return minimal `source_clauses` dispositions alongside answers and changes. Both implementations account independently for the union of actually committed source clauses. Punctuation, conjunctions and conditional tails have separate scope; one broad value quote cannot consume a neighboring delivery requirement. Neutral affirmative wording, exact offer refusal, no-preference and past explanations do not require withdrawal. Required actual clauses remain pending even if the extractor returns `conditions:[]`, falsely marks the whole reply neutral, or later produces generic Yes. The same accounting applies to actual observed-property answers, revisions and declared nested shopper statements. A typed neutral nested notice creates no artificial revision. |
| P0-A; retained predicates and current proof | A previously represented requirement accounts only for its own mandatory positive proposition. Leaves inside NOT or optional OR branches are not independent positive requirements; neither does one member of a multi-value `one_of` set independently become required. The FSM computes required positive sets; the graph separately propagates guaranteed predicates through its formula. New source-backed money bounds become retained gates, including strictness, rather than disappearing because the current price happens to fit. Stock reminders retain the existing fresh SKU/quantity gate. Implicit restatement credit is restricted to the actual question item/field or one unambiguous selected item; a predicate on an unselected item, another property or an ambiguous multi-item cart cannot consume a new pronoun-bound requirement. Negative tuples require actual negative source ownership; a positive “must be red” clause cannot justify `ne(red)`. If a proposed tuple fails validation, its unrepresented actual source clause remains pending independently of that proposal, so rejecting the wrong revision does not erase the real condition. A refusal to lower/raise/change the already retained budget is accounted as a prohibited operation, not a new numeric bound or duplicate unknown obligation. Exact scoped withdrawal remains a possible source of new authority; unrelated approval does not withdraw a condition. |
| P0-B; S0-N2, S1-N2 | Value questions ask plainly whether the observed value counts as the expected value. Their context identifies the atomic equality and actual/expected pair. The FSM stores equality and applies `ne`/NOT once; the graph converts the equality verdict to its predicate before evaluating the formula. An explicit actual-value explanation such as “crimson is a shade of red” cannot be inverted by a leading conversational No. Numeric and exact semantics remain separately verified. |
| P1-C; S0-N3, S1-N5c | Presentation comparison preserves signs, digits and suffixes. Letter/letter presentation separators and spaces can be handled without a product alias list. A number-word spelling requires an explicit source/observed-field `value_evidence` witness, whose literal exists in a live observation and whose complete value is checked. Exact or identity-bound fields cannot use that semantic presentation route. Signed numeric assignments require the actual signed number; a malicious presentation label cannot turn -6 into 6. |
| P1-D; S1-N4, scoped refusal progress | The graph retains an over-budget current-cart measurement as an exact scope/request/offer-context rejection, separately from current quote authority. Removing the cart line no longer makes the unchanged base-price candidate eligible for another identical measurement cycle. Another suitable basket can be tried; a relevant context change creates a different proof key. The FSM also excludes the already definitely rejected selection context while retaining its pre-existing dispatch guard. Neither engine treats generic order errors or missing delivery as definite no-order authority. |
| P1-E; H5, M6, S1-N3/N4b | Optional question ranking considers actual hints, request wording, objective-group leaders and title-supported field evidence before aggregate separation ties. It never uses a product-to-property map. The graph excludes observed schema-bound transaction metadata from optional preference fields while retaining exact property lookup for explicit requirements. These changes prioritize useful observed distinctions; they do not prove universal discovery of unspoken needs. Required approval, stock, price and ending reserves remain intact. |
| P2-F; S0-N4/N5, S1-N5 | Affirmative shared-field declarations match field names case-insensitively with whole-token boundaries. `Color` can establish `color`; `discoloration` cannot. Parent facts still require a real invariant declaration, and child conflicts remain blocking. Field displays replace underscores/hyphens with spaces while retaining the original bound `context.field` and proof key. S1 retains root follow-up attempts across replacement graph questions, so a sent receipt without an actual reply cannot create a long confirmation chain. Typed revalidation now includes the new source-disposition rows. S0 reports unbound clause row/known-target diagnostics instead of silently dropping a ledger obligation. |
| Initial strict money boundary | Both compilers derive a strict upper bound from actual `under`, `below` or `less than` wording for the matching literal monetary unit and numeric budget. Equality remains allowed for the tested inclusive `at most`/`within` controls. The model omitting a strict flag cannot permit equality at final payable validation. |

Source dispositions do not provide authority to change a tuple. The existing
atomic transaction checks still validate field, value, operator, strength, unit
and source. A property answer can install its actual requirement while its
unrepresented neighboring condition remains pending. Model claims alone cannot
turn that neighbor into either a fact or a withdrawn obligation.

## Validation and regression development

The first 40 new actual-entrypoint cases were added before source changes:
**32 failed and 8 passed** on the reviewed sources. They exposed ordinary
approval/refusal failure, omitted standalone required clauses, explained property
answers and atomic-question polarity. Those same cases pass after repair.

The final new file,
[test_single_r2_remediation.py](../../tests/test_single_r2_remediation.py), contains
**136 parametrized entrypoint cases**, 68 per independent implementation. Its
loader uses source paths normally and the exact final `agent.py`/`agent_v1.py`
when `ORO_PARITY_ARTIFACTS=1`. The tests use fake inference and actual environment
action envelopes, not direct calls to the new accounting helper.

Coverage includes:

- Five ordinary approval forms and three natural refusals under real message
  allowances, plus property answers with causal explanations.
- Required standalone statements after Yes, Sure and Absolutely; minimal versus
  broad change quotes with separate required delivery clauses; actual nested
  shopper notices; and lower money bounds surviving later price changes.
- Plain atomic questions, NOT(eq), flat `ne`, conflicting conversational prefixes
  and explicit explanations. Four additional optional/negated-leaf cases were
  demonstrated to buy incorrectly before the final entailment correction and
  then all passed after it. Six additional wrong-purchase cases demonstrated
  cross-item/field and unselected-item restatement leakage before the scope
  repair; they now pass, together with two positive selected-item controls.
  The final ten controls add wrong-`ne` approval/property proposals, four valid
  negative tuples and scalar narrowing of a `one_of` set. Before repair, all four
  wrong-`ne` paths and the FSM set narrowing bought incorrectly; the graph
  already rejected the set premise. All ten focused controls pass after repair.
  Two budget-refusal controls preserve the valid behavior of the old
  `test_explicitly_rejected_revision_is_retired_without_weakening_old_budget`: a
  prohibited lowering operation already prevented by retaining budget100 does
  not become a duplicate unknown condition. The original fixture was unchanged.
- Initial strict/inclusive budgets below, at and above their threshold; mandatory
  fee/cart-total progress; role-bound transaction fields; affirmative, negated
  and misleading-substring shared declarations.
- Observed presentation witnesses, wrong version/number negatives, exact opaque
  AB-12/AB12 negatives and both numeric sign inversions.
- One-shot and persistent malformed source-disposition rows, with bounded repair
  or safe unresolved behavior rather than a new TypeError.

The complete source-family command is:

```sh
PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q \
  tests/test_single_precision_v2.py tests/test_single_v2_remediation.py \
  tests/test_single_semantic_update.py tests/test_single_round4_remediation.py \
  tests/test_single_alternate_contracts.py tests/test_single_six_remediation.py \
  tests/test_single_r2_remediation.py tests/test_independent_family_contracts.py \
  tests/test_round4_cart_recovery.py -k single --tb=short
```

Final result: **748 passed, 116 deselected in 54.37 seconds** on the clean
post-freeze run. The eight-case owner-scope gate and ten-case polarity/set gate
also pass; the combined final focused gate including the original budget-refusal
fixture passes **13 cases**.
The root record will separately report the complete generated-artifact suite.

Read-only `prepare_miners.preflight_source` and `validate_model_contract` pass
for both final sources. They remain readable UTF-8 with one synchronous
entrypoint, far below 900,000 bytes. Only approved OpenRouter roles are present:
Haiku 5.5 for light work, Sonnet 5 for bounded specialist work and GPT-6 Luna for
fallback. Explicit pins, supported thinking-off controls, the two-attempt Sonnet
cap, missing-billing suppression and per-call deadlines remain unchanged.

The root owns the two minimal old-fixture display adjustments for “wifi standard”
and documents them separately. Their internal field identifiers and actual
quoted source remain unchanged. No old test was weakened by this family owner.

## Practical limits

Gate-scope clarification after the first complete build: the selected command
above includes shared primary fixtures whose former loader chose the previous
generated primary, not necessarily the new source. Its 748 passes remain the
actual prepackaging result; they are not 748 exclusively new-source assertions.
The 136 new cases do use the explicit source/artifact loader. The first complete
rebuilt-artifact suite passed every single-family case; its 14 failures were all
multi-family regressions. The root record preserves that failed run and requires
the final entire suite to pass. Future source gates explicitly select source
mode and include the shared specialist parity module.

Natural-language extraction is still model-dependent. Clause-local semantic
dispositions and independent source guards reduce the demonstrated errors;
they do not certify every paraphrase, implicit requirement or contradictory
answer. Ambiguous multi-item pronouns conservatively require clarification
instead of borrowing another item's predicate. Number-word normalization
without a valid observed-field witness can still require clarification rather than silently accepting a new value.

Exact unknown cart quantities, unavailable quote semantics, unresolved mandatory
charges, incomplete global search and ambiguous order effects can still prevent
completion. A cost rejection used to avoid unchanged cart cycles is comparison
and progress evidence, not a reusable checkout quote, reservation or price lock.
Fresh stock and payable gates still run before purchase. Current stock cannot
guarantee future availability without an actual API guarantee.

Optional field ranking cannot guarantee hidden-need recall within an arbitrary
question/time budget. No inference provider, live shopper, race or actual
submission was contacted. Frozen baselines are preserved development references,
not silently promoted winners; these remain experimental candidates.
