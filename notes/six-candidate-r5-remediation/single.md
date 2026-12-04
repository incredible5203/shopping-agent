# Fifth SINGLE repair: verified source ownership and recovery roots

Status: implementation and final source-family validation complete. The root
delivery owns committed-input builds and the separate full generated-artifact
acceptance gate. This record does not claim a live race result or server
submission acceptance.

The decisions are in the immutable
[fifth-review assessment](../wesley-six-candidate-r5-assessment/single.md).
Both requested SINGLE candidates remain independently implemented; neither is
replaced by the other or by an archived winner.

| Source | Current identity | UTF-8 bytes | SHA-256 |
|---|---|---:|---|
| `implementations/single_precision/agent.py` | `single_precision.verification_fsm.v8` | 277677 | `f10b5e01ebb8ceae870d544c04fc72c98035d1c3205ed0f523bb7ddfd18437e3` |
| `implementations/single_precision/alternate.py` | `single_precision.obligation_graph.v6` | 199116 | `667cd0e54bec69ec22410663a1aec654581409112b2abd32aa601a81871de356` |

## Ownership changes

The FSM still owns state transitions, and the alternative still schedules its
own proof graph. Their actual reply extraction call can now return an optional
source-clause relation:

```json
{"quote":"an exact minimal clause","kind":"neutral","owner":{
  "question_id":"the delivered question ID","role":"explanation",
  "target":"the actual committed change target"
}}
```

The roles are `response`, `explanation` and `change`. The relation must match
the actual delivered question; a changed-property explanation also references
an actual committed target. Each controller derives its committed-change proof
from the successful transaction, rather than trusting a proposed decoder update.
A contradictory owner/question/target cannot fall back to a generic speech
recognizer. Existing callers without this optional metadata retain their prior
safe paths.

This is a scoped positive ownership path, not automatic acceptance of a neutral
label. A minimal explanation about an explicitly previous item can discharge
its own context node when its past predicate and pronoun/adverb arguments are
consistent with that role. The verb is compositional rather than a list of
complete review sentences: new inflected verbs such as `faltered`, `rattled`
and `disappointed` are covered by the same relation. A future predicate, a
replacement-item assertion, an extra noun object, another predicate or an
independent neighboring condition remains unowned. The rationale never becomes
a product fact, field alias or purchase approval.

Both controllers also parse bounded proposal acts with their deictic objects,
discourse particles, stance and refusal polarity. They handle an instruction to
buy the actual proposed item separately from requesting a new object or action.
Ordinary current-proposal assessment and prior-item context no longer require a
whole-sentence inventory. An arbitrary adjective, an unknown substantive stance
or a dishonest positive vote over a negative stance is not credited. Scalar
ownership does not erase arbitrary words ending in `ly`.

Purchase intent can be accounted for as speech in an actual factual question,
as supported before this update; doing so never satisfies an approval duty.
Optional property replies remain separate. The original exact proposal stamps,
fresh payable evidence and mandatory procedure gates still decide permission.
Explicit budget revision discourse is owned only after its complete monetary
scalar is retained; the strict/inclusive comparison parser was not relaxed.

## Recovery changes

The FSM now retains a recovery root and root kind when a reply creates pending
work. Its counter is keyed by that inherited root, rather than the generated
`condition:<step>` key. Successor conditions created by an unchanged recovery
answer inherit the original condition root. Compound/scalar revisions and
independent conditions use separate roots, so confirming a scalar cannot
consume the one clarification allowed for a separate note requirement.

The graph implementation propagates its existing root through every new
condition node. A generated successor key therefore cannot defeat its existing
root counter. The root remains separate from an independent revision node.
Both agents retain unresolved duties after recovery exhaustion; they do not
infer permission or no-fit from the repetition limit. A genuinely valid update
received during recovery is still committed and invalidates affected evidence,
while unrelated unresolved conditions remain blocking.

For the graph's pending mandatory duty, unlocking a fresh proposal is a local
state transition that sends no question. It now checks the actual mandatory
completion steps and remaining messages instead of requiring an additional
optional-probe slot. This narrow change permits the last legal approval
message. Optional `can_probe` behavior, fresh-approval requirements and global
budgets remain intact.

The contradictory NOT/equality correction is preserved: a leading `No` cannot
silently establish false equality when an explicit explanation says otherwise.
An unresolved relation remains safe after at most one recovery question rather
than restoring the previous forbidden crimson purchase or asking repeatedly.
The Boolean requirement evaluator and its NOT/OR rules were not rewritten.

## Validation and review feedback

The final source family gate passed **2347 tests**, with **329 other-family
cases deselected**, zero failures, errors or skips, in **150.07 seconds**.
It includes **298 new actual-entrypoint R5 cases**, all historical SINGLE
regressions, independent-family/specialist parity and the six SINGLE cases for
the full recorded public TF6 request with synthetic catalog observations.
Other-family TF6 cases and generated artifacts belong to the root delivery.

- All twelve published approvals buy directly after one message in both
  controllers, under omitted and scoped metadata: 48 direct-completion cases.
  The earlier S0 eventual 12/12 after withdrawal detours is not used as the new
  success criterion.
- All twelve new requirement sentences remain blocking under accurate, omitted
  and dishonest-neutral labels: 72 cases. Additional opaque nominal/imperative
  siblings, both source orders and later generic assent remain guarded.
- All six pure refusals select the eligible alternative with its own fresh
  approval, in two messages, in each implementation.
- Changed-property explanations are tested against minimal committed ownership,
  wrong question/target/role, new-item/future predicates and extra objects.
  Optional-property speech cannot become purchase permission.
- Negative or unresolved stance with a dishonest positive model vote remains
  blocking, including `unhappy`, `displeased` and conditional assessment.
  Unowned `wirelessly`/`weekly` scalar modifiers remain blocking.
- At 30 and 45 steps, unchanged recovery descendants may issue at most one
  withdrawal per root. NOT(eq) contradiction controls never buy the forbidden
  candidate. Actual new update information is processed without dropping an
  unrelated note condition; the existing independent note-withdrawal positive
  controls also continue to pass.
- Legitimate affordable budget changes still require fresh approval, and
  changed requests reacquire current payable evidence. Full-search records
  still work when no detail tool exists. All inherited monetary, stockout,
  quantity, shared-stock, exact procedure, objective, deadline and terminal
  gates remain in the passing family coverage.

[source-inventory.json](single/source-inventory.json) binds exact inputs before
the final gate. [final-source-result.json](single/final-source-result.json)
authenticates unchanged input bytes, final stdout and JUnit XML hashes.
[commands.md](single/commands.md) lists the commands and intermediate reports.
The final inference-policy class ASTs are unchanged against `142e6c7`; both
files remain strictly below 900000 bytes without encoding, compression or
dynamic execution.

Intermediate failures are retained. The initial gate caught missing deictic
continuation and overmerged scalar/note roots. The first new test run exposed
an unsafe conditional-assessment acceptance as well as liveness gaps; that
unsafe outcome is explicitly preserved in `new-source-initial.out`. A later
broad gate exposed legitimate budget/discourse and factual-intent regressions.
Those reports are development evidence for earlier bytes, not final results.
No old assertion, review sentence, probe, saved output, frozen base or preserved
control was changed to obtain the final passing result.

The source-aligned/no-known-veto rule remains rejected as a complete acceptance
policy. The new relation has to prove an actual local owner; bare nominal
requirements and dishonest labels still retain uncertainty. The grammar is
productive but incomplete: unsupported contextual syntax or ambiguous source
meaning can still stop safely after bounded clarification. A finite offline
corpus does not establish universal language safety, live model accuracy,
competition score or server detector acceptance.

No extra inference call, provider, model role, thinking control, Sonnet dispatch
allowance, pin fallback or unknown-billing exception was added. This workstream
performed no build, commit, registration, submission, external message, paid
inference, network access or historical winner execution.
