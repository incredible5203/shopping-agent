# Multi six-candidate remediation

Implemented on 2026-12-04 from the unchanged reviewed primary/alternate sources.
The decisions and original reproductions remain in
[`wesley-six-candidate-assessment/multi.md`](../wesley-six-candidate-assessment/multi.md).
Original reviews, assessment probes/results, frozen development bases and
reviewed historical artifacts were not rewritten.

## Current sources

| Source | Identity | UTF-8 bytes | SHA-256 |
| --- | --- | ---: | --- |
| `implementations/multi_optimizer/agent.py` | `multi_optimizer.constraint_table.v4` | 211001 | `7c7a08ad53f722dfff33d8271b1f41198cc57763a82de1f76d8fbb00541351fb` |
| `implementations/multi_optimizer/alternate.py` | `multi_optimizer.basket_frontier.v2` | 128487 | `4182afe18b3f81f1669978a2b1e37430b76505fcf950bb839c860bc9564439bd` |

Each source remains readable, standalone, below 900000 bytes and has exactly one
`agent_main`. The primary retains its independent CandidateTable, recursive
joint search and controller. The alternative retains its own observation ledger,
heap/MRV frontier, constraint propagation and execution controller. No engine or
prompt was copied between the pair. Both preserve the compatible external JSON
boundary so identical scripted worlds exercise their behavior.

The family README/ALTERNATE documents describe the previous v3/v1 checkpoint;
this note records the new v4/v2 changes. Root owns generated names, build
registries, all-six manifests, global delivery documentation and integration.
No generated artifact, builder or other-family implementation was edited here.

## Implemented packages

| Settled scope | Implementation and acceptance evidence |
| --- | --- |
| **M1-A1 / M1-2 every-path cart authorization** | Alternate reconciliation obtains each applicable exact before-cart duty before even cost-acquisition cart mutations. The low-level cart dispatcher independently checks the current logical proposal's permission. Before-cart approval asks to add the exact selection and remains separate from purchase consent. Positive and No controls cover a payable cart view and a quantity-only cart; additions never precede authorization. A matching declared permission cannot be fabricated by a generic tool role. |
| **M1-2 duty lifecycle/progress** | Missing purchase consent reopens the applicable purchase-approval duty and its exact proposal question. A delivered message error supplies no shopper authority. Required postapproval reports can retry boundedly, with fresh purchase consent after invalidation; repeat errors stop. A no-progress guard reports a blocked reason rather than spending the deadline on a completed-duty/absent-consent loop. The primary retains its existing safe bounded stop on an unresolved report error. |
| **Both obsolete consent conditions** | A fresh atomic budget revision can carry an explicitly stated old-proposal price condition into the new budget rather than appending a permanent obsolete pending row. Literal under/below/less-than strictness is preserved at the threshold. New selection is evaluated against the new hard request and requires fresh consent: red60 can become blue40 under50, blue50 cannot pass, and a final No cannot buy. Actual conditional tails and separate required clauses are checked centrally in each authoritative source ledger and transaction flow, independently of model revisions/unresolved output. This includes grounded nested shopper events from a declared definite refusal, not only approval-message replies. A valid budget 90 patch cannot erase an omitted arrival condition, and later generic Yes cannot clear it. A conditional reply is never itself fresh order approval. Exact explicit withdrawal of the unresolved quoted condition changes the request and still requires fresh order consent. Fully represented strict-budget conditions remain usable. |
| **Both full-source revision polarity** | Positive equality/one-of values must be affirmative in their actual source clauses, including source outside a narrowed extractor quote. A desired-value question or suffix/contrast negation stays unasserted. Both `blue? No, red.` and `blue is not what I want; keep red.` cannot authorize blue. Affirmative red-to-blue, true negative-predicate additions, and a fresh Yes to an exact scoped change remain supported. Model `explicit:true` alone supplies no authority. |
| **Both unresolved detail workflow** | A pending row without a proposed value asks for the exact required property/value or explicit withdrawal of its quoted requirement. It does not render invented `None`/`null` replacements or clear a hard unknown on bare Yes/No. Unrepresented conditional/required clauses use the same persistent detail path; their scoped withdrawal invalidates prior consent and repeatable procedure state. |
| **Both natural factual/scope replies** | Questions use ordinary comparison wording with exact observed/expected values and units. A natural answer must quote the whole actual reply, refer to the actual value, and preserve the atomic proposition and factual polarity. Contrary explanations, conditions, uncertainty and counterquestions cannot become a first-token vote under NOT. A clear natural reminder clarification is accepted only as scope clarification; a separate fresh purchase approval follows. Missing/unsupported meanings remain unknown. |
| **Both sourced withdrawal/softening** | Explicit does-not-matter-anymore withdrawal and not-essential softening can update the named old condition. Positive targets are distinct from negated alternatives: keep red/not blue cannot authorize blue, while an actual negative predicate `ne blue` remains valid. Whole-word scope guards prevent the substring red in unrelated Preferred text from softening red. Ambiguous changes require bounded exact confirmation. Alternative branches still require a supplied revised Boolean tree, and other hard obligations remain. |
| **M0 H8 text-stock revision scope** | Every stock consumer now uses a shared physical-offer reading. An interpretation of the exact full raw stock label survives an unrelated shopper-need revision while the actual offer revision/label is unchanged. Changed raw stock invalidates it. Quantity and shared-SKU use the current aggregate demand independently. Actual sugar disclosure with textual stock chooses the qualifying alternative; a later negative stock observation blocks purchase. No missing/uncertain stock becomes availability. |
| **M1-3 / primary Pareto negative** | Fully known Pareto-incomparable choices can be selected when the request permits any nondominated member. Unknown relevant vectors, incompatible units, strict dominators and incomplete scope remain blocking. The primary now also checks unknown vectors among otherwise eligible ready baskets. Entire-frontier output remains unsupported without an output capability; one purchase cannot replace the requested set. |
| **M1-4 finite heap work** | A frontier-local unary cache avoids repeated interpretation of the same stable constraints within one proof and is discarded before later observations. Pure feasibility can return its first fully verified basket only without remaining fallback/soft-selection obligations. Feasibility expansion prioritizes lower uncertainty; unopened candidates remain in the domains. Query provenance prioritizes acquisition for logical items still lacking evidence, but is never membership proof. Joint coupling remains decisive: an unopened same-seller alternative is still acquired when unary-ready choices cannot form a valid basket. |
| **M0 M4 / M1 admissible bounds** | Both architectures use their own admissible listed-price bound for the supported sole minimizing-price/payable criterion. Quote/payable declarations, required quotes, vouchers, ordered fallback and soft priorities disable this shortcut. Logical quantities, stock and sellers still constrain the joint basket. A separate small exhaustive oracle validates selected payable totals under seller and shared-stock coupling. A current mandatory-charge quote example chooses the higher-listed-price but cheaper-final-total product, proving the shortcut is not used there. Proof exhaustion remains unknown. |
| **M1-1 prompt/boundary completeness** | The alternate's independently worded compiler now describes line slots/arguments, reserved objective names, Pareto versus full frontier, cart membership semantics, opening claims, numeric formats/conversions, literal units, event bindings, bounded decline and duty phases. Actual noncanonical outgoing row keys are exercised through the entrypoint. Quantity-less membership still needs matching actual quantity-less variant add/order contracts; a model declaration alone cannot convert a quantified cart. |
| **M1-5 local listing exhaustion** | Exhausting bounded listing interpretation quarantines that unresolved listing and allows other evidence to continue. A verified alternative can satisfy a feasibility request. A potentially competitive unresolved candidate still prevents a global optimum claim; no false member, price, cost or free failure is created. The existing per-call fallback remains bounded. |
| **M1-8 routing and rejection billing** | Optional preference interpretation uses the light role. Purchase/factual interpretation can use the specialist only under the approved cap and known-billing policy. Missing rejection cost is counted separately from transport uncertainty; HTTP status is not a zero-cost receipt. Known0 rejection retains eligibility. Both engines recheck before each actual dispatch, including explicit Sonnet pins, so an unpriced first rejection prevents a pinned retry and the specialist never exceeds two attempts. Pins do not silently fall back to another model. |
| **Both H7 / M1-8/9 robustness** | Genuinely optional null collections are treated as absent; required or explicitly incomplete evidence still blocks. Kind labels can preserve case-normalized spelling while source quotes stay exact. Only harmless nonnumeric separator gaps can be ignored; operators, signs and leading/interior decimal punctuation remain substantive. Unsupported schema regexes fail closed instead of escaping the entrypoint. The alternate now emits a configuration event before stopping an unsupported provider/pin. |
| **M0 H4 acquisition** | Removing the undeclared two-question stopping effect lets actual observed distinguishing fields continue while concrete step/message/procedure reserves permit. Explicit user limits remain enforced. The four-field cola case can disclose sugar before approval and then select the correct product; preference calls use the light role. No category-to-property table or universal hidden-need recall claim is introduced. |

Known literal money units, source-backed product conversions, exact SKU/quantity,
current payable quotes, actual cart contents, fresh consent, seller/voucher
coupling, procedure dependencies, stockout recovery and effect/idempotency gates
remain separate. Arbitrary business error JSON or `finished:false` alone still
does not authorize an alternative order. Definite no-order recovery requires
the existing actual result contract or supported explicit recoverable path.
Negated guarantees and untrusted nested seller text remain rejected.

## Validation

The new source-aware suite has 166 cases in
`tests/test_multi_six_remediation.py`. Its loader reads the two owned source files
during implementation. With `ORO_PARITY_ARTIFACTS=1`, it instead reads the exact
generated `miners/02_multi_optimizer/agent.py` and `agent_v1.py` delivery files,
without changing assertions or worlds. Both sources receive identical cases.

Coverage includes every new package above, positive/No before-cart ordering,
failed-report bounded recovery, natural fact/polarity and withdrawal controls,
new negative predicates, fresh final No, strict threshold equality, text-stock
revelation/change, shared quantity unknown/shortage, Pareto known/unknown/scope,
full-frontier output, local inference failure versus competitive unknown, nulls,
source casing, uncovered operators/decimals, regex/configuration telemetry,
preference routing, rejected billing/pinned dispatch caps, noncanonical line
schemas, and quantity-less cart declaration negatives. Two independent small
exhaustive oracle parameter cases are compared against each engine. A 4×10
joint-feasibility entrypoint fixture declares 64 steps; it does not demonstrate
the same task can finish under a 28-step limit.

The complete focused source gate runs:

```bash
env PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 \
  python3 -m pytest -q \
  tests/test_multi_six_remediation.py \
  tests/test_multi_v2_remediation.py \
  tests/test_multi_alternate_contracts.py \
  tests/test_multi_optimizer_v2.py \
  tests/test_multi_round4_remediation.py \
  tests/test_multi_semantic_update.py \
  tests/test_specialist_candidate_parity.py \
  -k 'multi_optimizer or not test_specialist_candidate_parity'
```

Final complete focused run: **651 passed, 210 deselected in 42.90 seconds**.
This includes all 166 current new cases, prior multi focused regressions and
the identical-task shared primary/alternate behavioral contracts. The frozen
source bytes above include the final event-channel centralization.
The added priority coverage includes full versus narrowed source quotes for
both contradictory blue replies, affirmative and freshly confirmed changes,
four conditional introducers, budget change plus omitted arrival condition,
a separate required delivery sentence, exact scoped withdrawal/reapproval,
and missing-proposal Yes/No controls. Eight final event-channel cases compare
definite refusal plus partial/absent revisions and omitted actual conditions
against clean budget-only recovery. The negative cases make no second order;
the positive uses the available alternative and fresh shopper consent.

Root corrected the old unpriced 429 expectation in its owned existing fixture to separate unknown
billing from explicitly zero-billed rejection. No historical defect assertion
or prior probe was weakened or rewritten here.

All inference and stores in these checks are scripted. No archived agent,
network service, paid inference, wallet, registration or submission is used.
The module-local fake-clock tests assert that no-action loops terminate early;
they do not measure real latency. Root owns the all-six build, provenance,
preservation, approved-model checks, whole artifact suite and 15-pair structural
comparison. Shared formal operators, schema helpers and mathematical invariants
do not establish server originality clearance or measured race performance.

## Remaining limits and deliberately preserved uncertainty

Natural-language support remains bounded and source dependent. Unsupported long
explanations, unspecified new fields/units, unrepresented conditions and
incomplete clause semantics remain unknown rather than being reinterpreted as
literal yes/no. Syntactic coverage is not proof that arbitrary language was
understood. Hidden-need discovery uses observed fields and available budgets;
an unasked latent requirement is not an already disclosed hard instruction.
Untyped pending rows now receive a factual detail question. Arbitrary natural
language still needs a source-backed typed representation or explicit scoped
withdrawal; the detail workflow never invents a replacement. A generic Yes/No
cannot resolve an unrepresented condition. The deterministic condition checks
cover tested conditional forms and explicit required clauses, not a proof of
complete interpretation of every paraphrase or compound sentence.

No unsupported monetary-total conversion, arbitrary missing-stock default,
global-optimum certificate from BM25, full-frontier output without a capability,
or blanket no-effect business-error assumption is introduced. Primary order
lines may still retain logical duplicates where the actual schema permits
them; physical cart/stock quantities are aggregated. A truly terminal view tool
is still terminal. More complex schema patterns can remain unsupported safely.

The primary 4096-node and alternate 20000-node work limits remain finite. Cost
bounds apply only to their proved subset. Large coupled inventories, unknown
membership, unavailable required tools, missing removal/quote capabilities,
retrospective procedures or insufficient steps/messages can still prevent a
sound finish. An external price or stock change after the last observation is
not controlled by a local check. These are development candidates with retained
baseline identities, not measured performance improvements or promoted bases.
