# Independent assessment of Wesley's agent_v1 reviews

## Decision and inspected versions

Wesley's three reviews identify useful compatibility, interpretation and
execution-progress gaps. They do not justify weakening hard conditions,
omission detection, order-effect safety or the existing global-search policy.
Accept targeted repairs only with the qualifications below and in the family
assessments. Correctness and reachable completion take priority over optional
efficiency refinements.

The reviews were added in `fdb05b34de70965d0fa6c49cde55b45ad9ef4f54`.
The reviewed files are the unchanged delivery from `16a1062`:

| Family | Implementation | SHA-256 |
| --- | --- | --- |
| Single precision | `single_precision.verification_fsm.v2` | `4cfa75d88b2cea95643ab422e504ca1837ab8e45bd1c60af9d6427f5126a7b9b` |
| Multi optimizer | `multi_optimizer.constraint_table.v2` | `012e17c8fa5d22ce8f978a4a2e7525d41c40156d316868a804aeb4771bd93044` |
| Mixed adaptive | `mixed_adaptive.orchestrator.v2` | `1c6ca9c726a69693eb8665c37b52e8194709dcdbdf49566669e42144b2fa4e3b` |

For all three, `agent_v1.py`, the active `agent.py`, the implementation source
and the review manifest agree. Original reviews and miner files are preserved.
This task records assessment and repair decisions; it does not apply miner
code changes or certify any candidate for submission.

The individual decisions and source/probe evidence are in:

- [Single assessment](wesley-agent-v1-assessment/single.md).
- [Multi assessment](wesley-agent-v1-assessment/multi.md).
- [Mixed assessment](wesley-agent-v1-assessment/mixed.md).

Each finding is classified as confirmed, partially supported, rejected or
unresolved. A reproduced synthetic failure establishes that bounded path;
its frequency in live worlds and its impact on race score remain unmeasured.

## Important family-specific outcomes

**Single:** exact offsets and null-container handling have independently
reproduced zero-action or interrupted paths. The no-substitution/no-fit sentence
can pass ledger validation with an existing item ID, so the claim that only
`context` can pass is too broad. That structural acceptance alone does not
prove the natural-language obligation was interpreted correctly. No-flag
declared refusal recovery already works. A separate
defect remains when a declared no-order `error` field is recognized only after
the generic error path has latched purchase uncertainty. Fix the ordering of
effect classification, rather than treating every error as refused. Retain the
family note's distinctions between direct helper, entrypoint and unresolved
original-fixture claims.

**Multi:** an actual-entrypoint negative-condition case buys the excluded
material after a shopper's rejection of the whole condition is stored as a
negative answer to its positive atom. Neutral atom-question and flat `ne`
controls choose the correct alternative; Boolean NOT evaluation itself is
sound. Separate the question's proposition from its condition verdict. The
same independent evidence also confirms harmless qualified approvals are
overblocked while an omitted `as long as` condition can be missed, and numeric
meaning/parent-membership questions can repeat 24 times. These correctness and
interaction gaps precede optional combination-search optimization.

**Mixed:** ordinary reply polarity, revision-confirmation reserves/latching,
inventory-versus-clause coverage and message/tool compatibility need repair.
The alleged negated-confirmation wrong purchase is only partially supported:
before confirmation red remains required, No retains red, and `Yes, keep red`
does not install blue. A fresh Yes to the exact explicit red-to-blue question
is new authorization, so that control does not establish an unauthorized
flip. Improve the verbose, confusing proposition without ignoring later
shopper authority. A missing final period is accepted by the mixed ledger,
and its coverage flag can be repaired; the corresponding universal/permanent
claims are rejected.

## Shared decisions and corrections to proposed fixes

| Review subject | Assessment and accepted repair boundary |
| --- | --- |
| Exact clause offsets and weak repair diagnostics | An exact quoted clause should not fail solely because its offsets are wrong when the quote has a unique occurrence. Resolve that occurrence deterministically, publish the valid targets and return field-specific diagnostics. Ambiguous repeated quotes, omitted binding clauses and explicitly incomplete interpretation must remain unresolved. |
| Dropping a malformed optional clause ledger | Reject as a general fix. Once the model supplies an omission ledger, silently deleting it would remove evidence that the interpretation is incomplete. Repair representational errors without silently discarding obligations. Distinguish inventory coverage from request-clause coverage. |
| Null optional fields | Normalize null only where the declared schema defines it as an absent/empty optional container. Do not turn a missing hard condition, unresolved revision or unknown factual value into a satisfied requirement. |
| Recorded cart tools without a quantity parameter | The compatibility concern is grounded: both public TF5/TF6 recordings have these schemas and cart rows without quantities. Support a grounded single-unit capability and exact cart/SKU scope; a missing quantity parameter alone must not authorize arbitrary multi-unit or multi-line orders. |
| An order error without `recoverable:true` | The claim that the flag is the only supported recovery mechanism is too broad. All three already support declared no-order refusal outcomes without that flag. Add support for proven runtime pre-execution failures or actual tool-declared no-effect results; do not infer no effect from every delivered error object. |
| `finished:false` means no order was placed | Rejected. It establishes that the session remains open. It does not establish whether a business effect was accepted. Reconcile an unknown delivered effect before another purchase. For transport uncertainty, use identical-envelope redelivery only under the actual protocol's idempotency guarantee; replaying an already delivered ambiguous result does not itself resolve that ambiguity. |
| Reply and tool keywords | Broader wording support is useful, but a word such as `if`, `but` or `no` is not a complete interpretation. Bind polarity and conditions to the exact question, scoped clause and current evidence. Tool roles require actual schema/effect semantics; an unqualified read-prefix rule can misclassify a mutating tool. |
| Pending revisions and questions | Add resolvable, plain-language confirmations and bounded recovery. Never equate unanswered or ambiguous clarification with no preference, and never restore a withdrawn condition solely because a model reused an old ID. A new shopper instruction can legitimately reintroduce it. |
| Hidden-need field order and grouped questions | Improve evidence-based question priority and retain a separate answer/unknown/no-preference state for each field. Grouping a bounded set of observed fields is a proposal to validate, not permission to treat a partial answer as resolving all of them. A product keyword or store profile does not reveal the shopper's hidden answer. |
| Top-k search, no-fit and global cheapest | Preserve the settled scope policy. Unfinished runs caused by incomplete global evidence are real limitations, but are not automatically code defects. A local sample winner is not a proved global winner. The visible request count does not establish a live failure rate. |

The upstream miner guide's don't-run guarantee names calls to unknown tools,
invalid arguments and budget rejection
([source](../../../public/oro/docs/miner-guide.md)). Its pronoun "those" refers
to these pre-execution failures. It does not extend to every arbitrary business
error returned by a tool. `SessionRegistry.call` forwards `session.step`'s
observation and `session.finished` separately
([source](../../../public/oro/subnet/validator/session_registry.py)).
The current result-contract tests independently demonstrate no-flag refusal
handling; see the family assessments for the exact counterexamples.

Historical TF5/TF6 recordings are evidence of observed contracts. They use
`oro_task_tools_v2` and record their runtime/contract provenance. They do not
prove that every current world has the same schema, nor that the recorded
agent's behavior was correct. New miners must infer capabilities from the
current world's tools and observations, without fixture-ID routing.

## Repair order and delivery plan

1. Repair confirmed wrong-selection or consent-interpretation paths, together
   with precise condition polarity and revision confirmation semantics. Keep
   clear new shopper authorization distinct from a misinterpreted earlier
   instruction.
2. Repair clause representation/diagnostics and optional-container boundaries.
   Preserve whole-request coverage and explicit unresolved state.
3. Repair observed cart/order schema compatibility, source/parent/variant
   evidence binding and proven no-effect recovery. Preserve current price,
   stock, quantity, exact cart scope and fresh approval.
4. Repair interaction progress: unresolved confirmations, repeated questions,
   supported message roles and compact message fallbacks. Reserve the actual
   steps/messages needed for confirmation, reapproval and finishing.
5. Improve hidden-need question priority and investigate remaining reported
   edge cases with the family-specific acceptance criteria. These changes do
   not establish hidden-need recall until measured.
6. Only then compare the optional single proof-reuse, multi combination-search
   and mixed prompt/caching refinements with the corrected checkpoint.

The first repair pass belongs on the common development line, with each
behavior implemented inside its existing independent architecture. Shared
defect classes do not justify copying substantial engines or prompts between
families. The existing refinement branches have no functional refinements yet;
retain their history and base later refinement on the corrected checkpoint.
Do not reset or silently replace existing control identities.

Keep one candidate per family and three active families. After an approved
repair, update `implementations/<family>/agent.py`, rebuild the active files,
commit the build inputs and prepare `agent_v2.py` for the next review. Preserve
the exact reviewed `agent_v1.py`, frozen development bases, mixed control and
original reviews. The current task creates no new miner variant.

## Evidence and limits

The full existing offline suite passed again: **1,409 tests**, zero failures or
errors. This reproduces Wesley's bookkeeping claim. Passing existing tests
does not refute defects in paths those tests do not represent. The
[raw test report](wesley-agent-v1-assessment/suite.xml) and the independently
written family probes retain the actual evidence for this assessment.
The saved probes contain 69 single, 48 multi and 87 mixed cases: **204 recorded
scenarios/control checks** in total. These mix actual entrypoints and direct
helper checks; they are not 204 additional pytest tests or 204 live tasks.

The [shared audit](wesley-agent-v1-assessment/shared.json), produced by
[probe_shared.py](wesley-agent-v1-assessment/probe_shared.py), verifies the three
source identities, model policy, delivery consistency and all **56** original
semantic/recovery checkpoint file bindings. It also binds the public contract
files and records the relevant TF5/TF6 schema/observation facts. The existing
delivery report is checked read-only and remains unchanged.
The [assessment manifest](wesley-agent-v1-assessment/manifest.json) binds the
original reviewed inputs, these new notes/probes and the raw test report.

Wesley's `review5/*` and `v1-regression` scratch scripts are described in the
reviews but are not included in review commit `fdb05b3`; they were not available
in the targeted ORO scratch location. Our new probes are independent
reproductions and counterexamples, not a byte-for-byte replay of those absent
scripts. Their exact counts, fixtures and limits belong in the family notes.
Unreproduced numerical, fuzzing and regression-matrix claims remain attributed
to Wesley rather than asserted as newly verified.
The full pairwise structural utility was stopped before producing output;
its numeric similarity matrix is not independently reproduced here. The
read-only delivery verifier does confirm distinct normalized AST identities
for the three unchanged implementations.

All execution here is offline with scripted inference. No live model call,
paid practice run, wallet action, registration, submission or remote push was
performed. Actual model interpretation accuracy, latency, billing, hidden-need
recall and race improvement remain unmeasured.
