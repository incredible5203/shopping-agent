# SINGLE fourth-review remediation

The settled S-A and S-B changes are implemented in the independent primary
verification FSM (`single_precision.verification_fsm.v7`) and alternate obligation
graph (`single_precision.obligation_graph.v5`). This supplements the unchanged
[fourth assessment](../wesley-six-candidate-r4-assessment/single.md) and its original
probe/evidence bytes. The new source inventory is
[single/source-inventory.json](single/source-inventory.json).

## Source ownership

Both engines now require a local owner for a shopper clause. A committed scalar
owns its actual item, field, value and polarity; an aligned `neutral` label, an
answer elsewhere in the reply and a no-preference result no longer supply a
blanket owner for other clauses. Open lexical action heads with requested objects,
nominal obligations and unowned source fragments retain pending conditions.
Personal subject words and first position alone do not establish ownership.

The FSM retains its own tuple/clause ledger and finishing state. The graph retains
its independent proof and selection policy and now forwards the actual question
identity and text into its source gate. Both retain narrowly scoped speech acts:
consent to the proposed action, evaluation or prior context, property indifference,
property-existence answers and epistemic nonanswers. A nonanswer does not prove a
fact or membership. An actual atomic fact answer retains its literal referent and
polarity, independent of conversational yes/no.

An ambiguous or contradictory scalar may be owned by its exact pending target
confirmation, rather than a duplicate blanket withdrawal. A fresh affirmative
confirmation can reconcile that scalar only. Rejection retains the original
source condition. An independent note or other action remains a separate pending
obligation through either confirmation outcome; only an actual scoped withdrawal
can release it. Cropped literal quotes can own a complete scalar clause only after
full clause grammar, target and polarity checks.

## Monetary scope

The primary parses complete monetary operators and operand spans. The alternate
builds its monetary relations from the longest complete operator-token suffix.
Both resolve strict and inclusive forms, including comparator negation, against
the exact amount and literal unit. An inclusive expression cannot donate an inner
strict substring. Unsupported lower or negated relations remain unresolved rather
than becoming default upper ceilings.

Initial and revision protocols now explicitly request typed boolean
`budget_strict`. Invalid strings, numbers and nulls do not acquire boolean meaning.
The complete supported source operator takes precedence over a contradictory
valid boolean. Revision ownership recovers the full actual source clause when a
decoder quotes only an amount, then checks the exact operand/unit and the complete
relation. A supported comparator's own negation is distinguished from refusal to
change a budget.

An explicit same-amount inclusive replacement can replace an earlier strict bound.
An added conditional cap intersects the retained bound and cannot relax it.
Budget confirmation wording binds the current literal currency and the proposed
strict/inclusive relation to the actual question; generic assent elsewhere cannot
supply that authority. A revised amount, strictness or payable context still
invalidates required cost and approval evidence through the existing gates.

## Validation and limits

The new [test module](../../tests/test_single_r4_remediation.py) adds 734 actual
`run_episode` cases across both sources. These include the now-published approval,
condition and refusal corpus; omission and dishonest-neutral variants across
approval, property, no-preference and atomic-fact channels; independent nominal
and imperative objects; reversed clause order; benign consent/explanation and
retained predicates; explicit scalar confirmation with an independent note;
strict/inclusive equality and below-bound twins; source revisions and conditional
approvals; comparator negation, cropped quotes, literal units, operand mismatch
and boolean typing. The fixture corpus stays outside the miner sources.

All new reports are under [single/](single/). Failed intermediate runs remain
separate evidence; they exposed overly broad or overly narrow ownership and were
not overwritten. The final source-focused family gate includes all historical
SINGLE tests, recorded TF6 recovery, common primary SINGLE contracts and both
SINGLE entries in specialist parity, with `ORO_PARITY_ARTIFACTS=0`,
`PYTHONPATH=/tmp/oro-private-test-deps` and `PYTHONDONTWRITEBYTECODE=1`.
The exact final command and result are recorded in
[single/commands.md](single/commands.md).

No archived agent entrypoint, network service or paid inference was executed.
No inference provider/model role, non-thinking control, Sonnet dispatch cap,
unknown-billing suppression, deadline or finishing reserve was changed. The
independent algorithms, frozen development bases and historical controls remain
separate. Source tests are finite offline behavior evidence, not live model
accuracy, measured race performance, universal natural-language safety or an
unseen-corpus result. Committed-input builds and the complete generated-artifact
suite belong to the shared fourth-remediation record.

Final source family result: **2,056 passed, 322 deselected**, zero failures/errors,
124.27 seconds. The 323 warnings are existing pytest/JUnit metadata warnings.
[Final stdout](single/final-family-source.out),
[JUnit XML](single/final-family-source.xml) and
[report witnesses](single/final-source-result.json) are preserved. Source/test
hashes were checked again at completion and match the frozen inventory.
