# MIXED common correctness checkpoint

This is Phase 1 correctness work for the two existing independent MIXED
controllers. Optional dialogue scheduling and compact transaction policy tuning
have not been implemented here. The original orchestrator and atomic reducer
remain separate; neither imports or wraps the other.

## Changes

X0 is `mixed_adaptive.orchestrator.v12`; X1 is
`mixed_adaptive.transaction_workflow.v10`. Exact final input hashes and byte
counts are in [source-freeze-v2.json](mixed-common/source-freeze-v2.json).
Both `InferenceModelPolicy` ASTs are unchanged from `60a8794`. The only old test
edit is the explicitly permitted current X1 identity selector in
`tests/test_mixed_alternate_contracts.py`, v9 to v10.

### R2: monetary uncertainty is explicit, scoped and recoverable

The protocols retain a separately validated uncertain spending clause:

* X0 `money_uncertainties:[{source_id,quote,value,unit}]`.
* X1 `financial_unknown:[{source,quote,amount,currency}]`.

Every record must cite an actual shopper source, its unique exact clause,
literal current money unit, numeric operand and genuinely unresolved relation.
All ordinary request/goals validation still runs. This is not a general
`complete:false` escape. Direction-unknown input such as `around 30 credits`
uses a null scalar budget; no artificial upper cap or tolerance is introduced.
An independent foreign financial operand cannot be hidden behind the record.

Each controller authors and registers one schema-valid relation question before
dispatch. It preserves required earlier procedures, message allowances and
finishing/reapproval reserves. Unknown registered relations block purchase
approval, including when a legal clarification cannot fit. A fresh complete
upper, lower, exact or two-sided bound in the literal unit resolves only that
source operand. Generic Yes, approximate restatements, foreign-unit replies,
unowned additions and stale scope remain unresolved. The answer does not grant
purchase authority; affected approval and cost records are invalidated.

Source span offsets also remain correct for a later conditional money clause
stored in the independent reply ledger. This additional R2 path initially
reproduced four failed positive completions out of eight later-money controls.
Rebasing the retained clause's local offsets to the original source fixed the
match without erasing sibling bounds. X1's later fixture additionally needed
an honest model action to obtain a new actual cart quote after invalidation;
its previous repeated approval proposal did not supply that evidence.
The first failure, offset-only rerun and corrected fixture rerun are retained
separately as `later-debt-first`, `later-debt-second` and `later-debt-third`.

Known complete comparison productions also recover `capped at`, a postposed
`at the very most`, `not reaching` and `lower in price than`, retaining their
inclusive/strict direction rather than defaulting unknown operators to `<=`.

### R6: meaning is a registered proposition, separate from permission

Both scoped and generic meaning questions now carry a runtime-authored
proposition with the exact original source/fragment, proposed role/direction
where known, original scope, delivered question action and registration step.
The fresh reply exposes that proposition through the existing native
`reply_scope`/`response_proposition` channel. The existing interpreter call
consumes typed, fully source-covered answers to that exact proposition.

Natural answers do not need to match a new closed list of answer sentences.
The original reply can reach a question without first matching a closed
evaluative/deictic production. Independent material clauses, quantity changes,
conditionals, actual refusals, explicit unknowns, omitted residuals and committed
requirements still retain their own authority. A same-call complete flag or
false acceptance label cannot settle those duties. Early unsafe intermediate
attempts to broaden question access are preserved in `first-regression` and
`focused-regression-v2`/`v3`; they were corrected before the final freeze.

For a generic question whose candidate role is genuinely unknown, a fresh
explicit explanation can supply
`meaning_resolution:{origin_source,fragment,role:permission|refusal,direction}`.
The runtime checks that exact original target and reruns the original source's
independent-material boundary before deriving a role. A bare Yes cannot invent
that role. Confirming a meaning can never complete a purchase procedure; a
separate later approval to the current exact proposal is still required.

### R7 and R8: X1 property ownership and provisional profile

The X1 property reducer now owns the preposition of a selection imperative
within an already represented question/value complement. It accepts a generic
`go with` selection without treating that preposition itself as an extra
object. Independent cable, quantity, delivery or conditional duties still do
not become property answers. There is no LED/product dictionary or domain
route in the change.

X1 provisional labels now retain exact opened-listing support fields and their
values, source, SKU key and confidence. Changed support retires the label and
creates bounded resampling debt; an unrelated observed price/attribute change
does not retire unchanged support. A price-only offer cannot become a fresh
attribute-label witness. The snapshot exposes per-category, mixed/unknown,
confidence and resampling state. These remain advisory and never create tests,
membership or eligibility. The working X0 profile machinery is unchanged.

## Evidence and limits

New tests in `tests/test_mixed_specialization_common.py` cover actual entrypoints
for twelve published approval surfaces under three natural meaning answers,
generic registered explanations and independent tails, money boundaries,
lower/exact/range/unit/reserve/changed-scope controls, later conditional money
and separately fresh purchase consent, plus property and actual profile
observation controls. The published material is development evidence, not
an unseen accuracy estimate or a measured race score.

`source-freeze.json` is the earlier checkpoint. The two broad family runs
(`family-gate-first`, 2817 passed; `family-gate-final`, 2821 passed) began before
the later-money repair. They preserve useful regression observations but do
not certify the final source bytes. The stable affected gate is separately
recorded as `final-affected-source-gate`: **1016 passed in 163.98 seconds**
against the unchanged final four source/test hashes. It includes all current
R8 safety/meaning/cost tests, the 140 new common tests, alternate contracts and
the complete original cart/recovery entrypoint fixture file. The root delivery's complete rebuilt
artifact run is the final packaging gate. No old failure/report was overwritten.

The all-six development matrix uses a scripted semantic/action oracle for
MIXED. Its completions and action counts must not be reported as native strategy
advantages. See [the adapter record](matrix-mixed-adapter.md). Numeric `ge`
property answers beyond the existing scoped reader remain a disclosed
pre-existing limitation, not a feature claimed by this checkpoint. The money
answer reader is bounded to explicit complete relations; arbitrary further
paraphrases can still stay pending. Offline correctness cannot guarantee a
future price, stock level, server acceptance or dominant competition score.

All execution is offline with scripted proxies. No paid inference, race,
registration, wallet operation, submission or external message was performed.
