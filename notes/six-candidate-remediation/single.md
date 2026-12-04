# Single precision: six-candidate remediation

Status: implemented in the two independent source files; integration packaging and the complete generated-artifact gate belong to the parent integration task. No generated miner, reviewed snapshot, original review/assessment, historical probe, frozen baseline or preserved control was edited by this work.

## Source identities

| Source | Architecture / identity | UTF-8 bytes | SHA-256 |
|---|---|---:|---|
| `implementations/single_precision/agent.py` | Verification FSM, `single_precision.verification_fsm.v4` | 230201 | `e7d09ebccf56f9dbf6d5d2d63a5f649d42d78a39676584bb5b017fbb400f0f40` |
| `implementations/single_precision/alternate.py` | Proof-obligation dependency graph, `single_precision.obligation_graph.v2` | 150560 | `4c3c69a62611312446a22ce8e4ec6336dc325259f667e3a4e5c917af668179a6` |

The primary remains an explicit observation/verification/procedure/commit state machine. The alternate rebuilds its own `DemandGraph` of witnessed obligations. It was not replaced by a wrapper, imported engine or renamed FSM. Both remain standalone, import only the approved proxy beyond the standard library, and expose one synchronous `agent_main`.

`tests/test_single_six_remediation.py` is the new behavioral regression file. Its loader normally imports the owned sources and, with `ORO_PARITY_ARTIFACTS=1`, instead imports `miners/01_single_precision/agent.py` and `agent_v1.py`. Thus integration can rerun the same assertions against the actual delivery filenames.

## Implemented packages and finding mapping

| Settled package / findings | Implemented behavior |
|---|---|
| Stage 1.1; shared parent-field defect; S1-5 | Parent raw records remain available as membership/title context, but each offer has a separate actual property record. A SKU property no longer falls back to the parent's top-level field. An inherited property needs an affirmative source-quoted invariant declaration; negated declarations and a variant's own field prevent inheritance. Conflicting attribute/top-level values in the actual variant are unknown. Missing or contradictory facts cannot prove eligibility. |
| Stage 1.2; shared positive replacement from negation; S1-10a | Both independent transaction validators reject positive assignments to an absent, explicitly rejected or contradicted source value. Tests cover “Not blue”, “I said red, not blue”, “Blue? No, red” and “Keep red” with an inconsistent model-supplied blue replacement. A tuple operator change also needs replacement intent or fresh scoped confirmation. Valid direct `ne blue` additions and actual red-to-blue instructions still complete. A later fresh Yes to the exact change proposal can legitimately authorize that change; ordinary approval alone cannot. |
| Stage 1.2; S0 nonexact NOT | Different natural-language spellings no longer automatically prove atom inequality in the primary. Exact opaque values retain literal comparison; otherwise semantic evidence or a scoped answer is required. Both implementations retain the atom's true/false/unknown state through NOT and alternatives. |
| Stage 1.3; S1-10d, promoted safety blocker | Alternate conditional obligations have separate persistent nodes from a duty's approval retry. Both implementations now reconcile actual source clauses independently from an extractor's empty `conditions` or claimed `conditions_accounted`: a valid budget/value transaction does not consume an unrepresented conditional tail or a separate source sentence. Bare later Yes cannot delete it; bounded explicit withdrawal can resolve only the quoted condition. An actual installed hard predicate or literal monetary bound can witness its own clause; a strict “under” bound remains strict. Existing-budget reminders remain current gates. Exact generic notification wording still requires the separate whole-reply recheck, and unknown content after a consent prefix stays unresolved. This same residual guard applies to actual contract-declared nested shopper strings, including explicitly declared `notice.statement` / `notice.text` paths and definite no-order refusal observations. Arbitrary object envelopes and seller text are not shopper authority. |
| Stage 2 S1 cart/quote DAG; S1-1; S0 H2 | Cart identity/quantity reconciliation is independent of monetary-total proof. Actual observed row paths support `cart` and `lines`. An empty current cart can be known without a total; quantity-less rows require actual single-unit insertion evidence. Cart work becomes reachable before a current-cart quote exists. A declared argumentless quote is called only with the known exact current basket. A cart-view result can itself establish the required current total without a separate quote action. A cart-view capability alone does not invent a final-total requirement. |
| Stage 2 / cart cost boundaries | Required quotes, exact item/SKU/quantity scope, charges, units, budget and final stock/approval checks remain mandatory. Unknown, negative, wrong-unit or unresolved no-total charges cannot silently fall back to pre-cart prices. An insertion-price field does not replace fresh actual offer price. Current-cart reads and failed quote acquisition have unchanged-context bounds. |
| Stage 2 S1 negative evidence; S1-2, S1-9 | Fresh No answers now record exact false membership and false atom evidence, including request/fact scope. A known eligible alternative is not starved by an unknown first candidate. The value question identifies the atom before NOT/alternatives; No to an entire grouped formula is not spread to its child predicates. |
| Stage 2 semantic refresh; S1-3 | A committed request transaction schedules live offer interpretation as a graph obligation. Physical facts are retained, but meanings for the changed conditions are refreshed before optimum/commit proof. The primary also processes its interpretation queue before asking a redundant question after a revision. A potentially better unresolved competitor still blocks an unproved optimum. |
| Stage 2 bounded acquisition; S1-6a/b/c | Only unsuccessful unbindable reads consume the new acquisition bound; successful required final refreshes remain allowed. The scheduler advances to other candidates after exhaustion while preserving incomplete inventory. Property follow-up counters live outside replaceable pending rows. A delivered failed read can be retried once in a new environment step; unknown delivery remains a separate identical-envelope problem and no mutation retry permission was added. New grounded query refinement is still distinct from retrying a failed query. |
| Stage 2 human questions; S1-6d / S1-10c | Membership questions have schema-fitting concise alternatives with sufficient exact item/SKU identity. Long titles no longer force an otherwise legal question to disappear. Value questions spell out the actual field/operator/value proposition and retain raw field binding internally. Fixed approval wording is not rewritten. |
| Stage 2 unit/schema recovery; S1-4 / S1-8 | An absent budget no longer requires conversion to an empty currency. Known same-unit prices can support purchase/comparison; incompatible currencies without actual conversion remain unknown. Inactive `mode:none` objective metadata may normalize its irrelevant null scope, while active objectives retain strict validation. The compile prompt lists its legal clause kinds; repair diagnostics include actual invalid row/source/known targets or uncovered text. |
| Stage 3 S0 C2; shared null cases | Both extraction boundaries validate repaired outputs again, including later relation values/bindings, observation events/conversions/number formats, clarifications and monetary-unit type. Correct typed repairs complete. Persistent malformed source-bearing output becomes explicit unresolved evidence instead of a contained `TypeError` or an erased condition. Null is not universally converted to an empty list. |
| Stage 3 S0 H4 / wording | Retired tuple confirmation uses the retained condition scope and actual fresh confirmation source. “I do need it red after all” can restore the requirement. The rendered proposal identifies the field and old quote, distinguishes restoration from a normal change, and avoids an empty trailing unit. |
| Shared required decline reason | After the actual existing no-fit proof succeeds, a declared required plain-string `reason` can be populated with a truthful explanation of the required inventory/candidate checks. Arguments still pass the real schema; incompatible reason contracts remain unresolved. No dummy argument, weakened coverage or deadline-based decline was introduced. |
| S1-7; shared inference accounting | Actual receipt rejection status is read before absent response data. Known-cost malformed JSON is `invalid_json`, not uncertain dispatch. A rejected request with missing billed usage remains explicitly unpriced, separately from transport uncertainty; HTTP status is not a zero-cost certificate. Automatic specialist use remains suppressed by unknown billing/delivery. Each dispatch, including a pinned Sonnet retry, rechecks uncertainty, deadline and the two-attempt episode cap. Known-zero rejection can retain a legal bounded retry. |
| Stage 3 observed questions; S0 H5/M6 / S1 key-order dependence | Both schedulers use actual source hints, request field mentions, observed candidate partitions and evidence coverage, with deterministic field-name tie handling independent of dictionary insertion order. Required approval/ending and measured-call-latency reserves remain. A learned property is rechecked rather than discarded to make a task finish. No product-kind-to-property table or hidden oracle was added. |

Earlier accepted fixes, global-objective proof, scoped enumeration/page coverage, ordered-tier unavailability, selected references/compatibility, quantity stock allocation, exact approval snapshots and declared no-order recovery remain in place. The rejected blanket proposals were not adopted: unknown business effect is not “no order”; missing model billing is not free; silence does not withdraw a condition; incomplete BM25 is not global no-fit; a sampled store profile is not shopper authority.

## Behavioral evidence

The new file contains **226 paired entrypoint cases**, run against both independent implementations with the same worlds and budgets. It covers:

- Parent versus SKU provenance, real/negated invariant declarations and actual variant conflicts.
- Contradictory extraction versus fresh scoped authority, affirmative changes and valid direct negative additions.
- Live conditional consent, explicit withdrawal, model-omitted conditions with and without a valid separate budget change, `as long as` / `on condition that` / `only when` source tails, unrepresented second sentences, strict versus inclusive price conditions, installed actual arrival predicates, and both answer polarities under NOT. Nested-source controls exercise three actual declared string paths, both detail and definite no-order refusal actions, and clean-budget recovery versus omitted arrival obligations.
- Quantity-less and quantity-bearing insertion; `cart`/`lines`; no-total price-only carts; current totals; argumentless quotes; required totals through cart view; unknown/negative/wrong-unit fees; stale insertion price.
- Membership rejection, long-title questions, bounded unbindable reads/property follow-ups and definite failed-read retries.
- Persistent malformed nulls versus correct typed repair; no budget; inactive objective null scope; required decline reason; restored retired condition.
- Current shopper-derived new semantic condition under a cheapest objective, stable hinted question selection despite reordered fields, provider rejection versus malformed known-cost output, and pinned specialist billing/deadline guards.
- Full insertion, numeric-shortage, postapproval and atomic-rejection stockout recovery, requiring removal and a valid alternative; postapproval/rejection cases obtain fresh approval.

Final targeted command:

```sh
env PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 \
python3 -m pytest -q \
  tests/test_single_six_remediation.py \
  tests/test_single_precision_v2.py \
  tests/test_single_v2_remediation.py \
  tests/test_single_alternate_contracts.py \
  tests/test_single_semantic_update.py \
  tests/test_single_round4_remediation.py \
  tests/test_specialist_candidate_parity.py \
  -k 'not multi_optimizer' --maxfail=4
```

Result: **707 passed, 210 deselected**. This includes the identical specialist behavioral parity worlds for both single sources and all five existing single test files. Root separately corrected the old inference test's unsupported “429 means free” premise by testing missing versus known-zero billing; that shared test change is outside this source ownership.

Both final source bytes pass the builder's read-only `preflight_source` and `validate_model_contract`: valid UTF-8/Python, one synchronous entrypoint, no forbidden private imports/dynamic execution, below 900000 bytes, and exactly the three approved OpenRouter roles with thinking disabled. The root integration task performs rebuild, artifact-level full suite, preservation checks and pairwise structural audit.

## Remaining limits

- No real inference, network, practice run, wallet action, submission or live race was performed. Scripted offline controls establish reachable behavior, not model extraction accuracy, hidden-need recall, latency/cost improvement or server originality acceptance.
- Optional question ranking cannot guarantee discovery of every unspoken need under insufficient messages/time. Equally evidenced fields still need a deterministic tie; no latent preference is inferred from that choice. Unasked latent recall risk remains distinct from dropping a known shopper condition.
- Malformed source-bearing outputs, unsupported argument schemas, unresolved charges/units, missing cart removal or required message allowance can still end safely unresolved. A persistent malformed extraction is not silently treated as absence, and no dummy reason/currency/quantity is invented to complete it.
- Tool/result paths and authoritative nested shopper/no-order declarations must be grounded in the actual supplied contract. Historical outer `user_message` transport is not automatically replayed as a current shopper channel.
- Bounded inspection/search cannot establish a global objective or no-fit from incomplete inventory. Required unknown competitors, reference ambiguity and earlier fallback tiers remain proof obligations.
- A final fresh read cannot reserve external stock or lock future prices. Atomic/reservation guarantees are used only when actually declared; effect-unknown purchase results continue to block replacement orders.

The original assessment runner and its 82 intentional defect demonstrations remain unchanged historical evidence; they were not relabeled as passing tests or rewritten to target the repaired outcomes.
