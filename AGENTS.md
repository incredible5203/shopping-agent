# Private ORO miner development

All miner development for this workspace belongs in `private/oro`. Keep
`public/oro` as the upstream reference checkout. Winner records, unmodified
downloaded source, metadata, checksums and competition analyses belong in
`private/oro/winners`.

After each Codex task that changes this repository, verify and commit the
task's changes. Leave unrelated work from other sessions untouched.

Every miner family must investigate weaknesses and dependencies across
single, mixed and complex worlds and different product, request and race
formats. Follow the [world and task coverage rules](#plan-every-update-across-worlds-and-task-formats)
and the [function and variable review](#trace-functions-and-variables-for-every-update).
Verify regressions by format before finalizing each update plan.

The miner must initially inspect a few relevant products and infer the nature
of the simulated store from those observations. Use that provisional profile
to steer search, product inspection, question selection and comparison. Keep
per-category evidence, a mixed/unknown outcome, confidence and a way to revise
the profile. Product IDs, seller names, world IDs and common metadata are not
domain evidence. A profile prioritizes actions; it never creates shopper
requirements or proves product eligibility.

Profiling must respect each world's supplied tool schemas, explicit shopper
requirements, question budget, step limit, procedural duties and finishing
reserve. Do not spend required approval messages or ending steps on optional
probes. Search behavior must come from compatible observed queries/results,
with pagination and uncertainty retained.

Use the December 3 REIGN audit in `winners/notes/2026-12-03-REIGN.md` and the
implementation rationale in `notes/store-strategy.md` as development inputs.
Do not execute the archived agents to inspect them. Preserve their original
bytes so recorded SHA-256 checksums remain meaningful.

Validate miner changes with the private offline tests and archive changes with
`python3 winners/verify_archive.py`. A passing offline test is not a measured
race score; record live/practice evaluation evidence separately.

## Review assessment

Assess every Wesley review independently against the exact reviewed agent
version, current requirements, actual tool contracts and reachable execution
paths. A review finding is a claim to investigate, not an established defect.
Use focused reproduction, source evidence and counterexamples where useful;
check that the review's fixture and expected outcome match the real contract.

Record each finding as confirmed, partially supported, rejected or unresolved.
Separate demonstrated defects from intended behavior, unsupported assumptions,
feature proposals and unmeasured performance concerns. Missing evidence alone
does not prove either that a finding is correct or that it is wrong.

For an incorrect finding, explicitly identify the mistaken premise, explain
why the alleged failure does not follow, and cite the relevant code or
reproduction evidence and the contractually correct behavior. Give sufficiently
concrete reasons for Wesley to reassess the finding. For a partially supported
finding, state the valid scope and reject the unsupported extension. Preserve
uncertainty when the available evidence cannot settle the claim.

Keep Wesley's original review unchanged and document the assessment separately.
Report the decisions and reasons to the user in Korean; write repository
records and any prepared feedback to Wesley in English. Apply justified fixes
within the authorized scope, preserve valid existing behavior, and verify the
result. Do not change working code merely to satisfy an incorrect review claim.
Use this process for future reviews of all three agents.

### Cart stockout recovery

This user-requested follow-up is part of the independently assessed round-four
repairs. The implementation and validation record, rather than this standing
requirement, establishes which recovery paths have been demonstrated.

The upstream fixture
`../../public/oro/trajectory-viewer/tests/fixtures/oro-episodes/TF6-recovery-200000.json`
shows an available variant becoming unavailable on cart addition, with a
`stockout` event, while remaining in the cart. This proves the scenario exists,
not its frequency or a universal reservation policy.

Inspect each agent's existing stock checks before identifying a missing fix.
Verify the complete recovery path through actual entrypoints: refresh the
exact SKU and required quantity after cart changes and before purchase;
invalidate affected selection, cost and approval evidence; remove unavailable
cart lines through actual tools; select a suitable alternative with all hard
conditions, objectives and joint basket rules preserved; obtain fresh payable
cost and required reapproval. Check stockout on insertion, after approval,
numeric quantity shortages and shared-SKU allocation. Preserve procedure,
message and step budgets. If recovery cannot be established, do not purchase
using stale stock or infer no-fit from incomplete inventory. Use reservation
or atomic purchase guarantees only when the actual tool contract provides
them; a last stock read cannot guarantee future availability.

The current assessment and settled work packages are recorded in
`notes/wesley-round4-decisions.md`, with the published-probe replay and explicit
decline/procedure decisions in `notes/wesley-round4-reply-assessment.md`.
Preserve the stockout paths already shown
to work; implement the confirmed missing paths together with the verified
review repairs. The assessments record decisions; implementation status and
validation belong in `notes/round4-remediation.md`.

## Inference cost policy

Use OpenRouter exclusively for current miner inference. Do not retain other
provider branches or normalize legacy provider-specific model IDs into a new
selection. Unsupported provider/model configuration must stop before calls.
Use only `anthropic/claude-haiku-5.5`, `anthropic/claude-sonnet-5` and
`openai/gpt-6-luna` for their assigned roles or explicit single-model pins.
Do not retain other model overrides, compatibility aliases or special cases.
Validate the model contract on every generated submission before delivery.

All three active implementations use `ORO_MINER_MODEL_PIN` for an explicit
approved-model pin. The upstream reference agent's `SANDBOX_MODEL` does not
select their models. Unsupported explicit miner pins/providers stop before
calls. The immutable historical mixed control retains its older contract and
defects; it is separate from the repaired active mixed version.

Use non-thinking inference for miner planning, action selection, reply
interpretation and recovery. The user selected this default to control cost.
Do not automatically enable thinking or switch to a reasoning-only model for
difficult inputs, retries or deadline pressure. A thinking-enabled exception
requires an explicit user instruction. Keep structured outputs concise and
retain deterministic verification and bounded retries.

Implement disabling through the selected provider/model's supported request
contract; do not invent a universal flag or treat an omitted flag as proof
that provider-side thinking is disabled. See `notes/inference-cost-policy.md`
for the implemented controls and acceptance criteria.

## Current submission families

The user designated the three prepared agents as the development baselines
for their corresponding families. `miners/baselines.json` fixes each v1 ID,
SHA-256, byte count and original Git commit. Frozen copies are stored under
each family's `baselines/v1/agent.py`. Preserve those bytes and the selection
commit; do not overwrite or silently promote a baseline during a rebuild.
All subsequent family updates start from these miners. Historical winners
remain research donors and do not replace the designated development bases.
See `notes/development-baselines-ko.md` for the update workflow.

Build all three active candidates with `python3 prepare_miners.py`, or select
one or more names with `--families`.
Their exact source provenance, implementation identities, hashes and byte
counts are in `miners/registry.json`. Each independent implementation lives
under `implementations/<family>/agent.py`; its standalone source is the
reproducible build input. Single and multi remain independent replacements;
do not copy the large legacy engine or its full planner prompt into either.
Shared behavioral fixtures are allowed.

The original mixed artifact, registry, README and v1 control manifest are
preserved under `miners/03_mixed_adaptive/controls/preserved_round3/`.
`miners/refactor-control.json` version two binds the snapshot to its original
Git paths and an original-manifest witness. The builder verifies these before
any output changes; replacing expected snapshot hashes cannot bless edits.
Never rebuild or alter the snapshot or frozen mixed_adaptive.v1. The repaired
active mixed source is `implementations/mixed_adaptive/agent.py`, identified as
`mixed_adaptive.orchestrator.v11`. It retains its own broad orchestration design;
do not copy substantial specialist engines or prompts into it. Legacy
common modules `profile_support.py`, `strategy_engine.py`, `clarification.py`,
`decision_support.py` and `mining_runtime.py` remain regression inputs for the
preserved control. Functional basis and historical conflict analysis remain
in `notes/strategy-families-ko.md`; current changes and limits are recorded in
`notes/independent-family-remediation.md`, superseded for the current repairs
by `notes/round4-remediation.md`. Current outputs are experimental development candidates
derived from the unchanged frozen v1 files, not automatically promoted bases.
The repository-root `agent.py` is the earlier regression baseline, not a current
submission file. Its fixed domain routes must not enter the new candidates.

Never install a fixed lookup mapping product kinds to properties, units,
questions or answers. Infer provisional labels from observed products and
retain the evidence fields and unknown/mixed states. Derive field names,
constraints, priorities, conversions and procedures from the current input
and actual observations. Do not select strategies using race IDs, validator
identity, competition phases or calendar time. Each artifact has one fixed
functional policy; branches use current shopper and store evidence.

Hard requirements, optimization objectives and procedural duties must remain
separate. No warning count, deadline fallback or sampled store profile may
relax a hard constraint. Every terminal path must use its implementation's
cart and procedure gates under the same behavioral contract. Quantity, requirement or relevant evidence changes invalidate
repeatable approval; older observations must not clear stale state.

Use the child audit at `winners/notes/child-hidden-needs-ko.md` as scoped
research evidence. A raw-score lead or zero `needs_not_found` labels does not
prove a hidden-needs detection rate. Clarification proposals must use exact
fields actually observed for the requested item. Keep each property's answer,
no-preference and unresolved status separate; a partial reply must not resolve
other properties or delete an earlier hard condition. Do not copy unvalidated
winner coefficients or product-specific question lists.

Bind a procedure to its exact planned tool and arguments, including purchase
approval message text, and require the fresh response to that action. A generic
message-tool role or a yes to a property question cannot establish approval.
Reserve the steps and messages for reapproval when an optional answer changes
the request or the selected cart/cost changes.

Keep current cost evidence scoped to exact item/SKU/quantity, literal money
unit and relevant revisions. Separate internal eligible, excluded and pending
views without mutating cart or approval merely to preview alternatives. Search
summaries must not restore stale offers. Use actual declared charges/final
totals and supported quote validity; unresolved declared costs remain unknown.
Do not invent fees in a price-only contract, arbitrary percentage headroom,
price locks or checkout-cap arguments. No local check controls future external
price changes. Detailed scope and the three-family/zero-extra recommendation
are in `notes/competition-requirements-and-variants-ko.md`.

Enforce a strict UTF-8 source size below 900,000 bytes before packaging. Do not
use compression, encoding, exec/eval or dead padding to fit. Rebuild the changed
active families, then run `python3 verify_strategy_delivery.py`. Its
local checks do not certify server acceptance or race performance.

For each update, retain its `development_baseline` identity and compare the
candidate with that family's frozen v1. Develop the family source,
then rebuild the current family artifacts; never edit a generated bundle as
the sole source change. Run behavioral contracts against the active sources
and preservation checks against mixed. Record functional changes, conflicts, validation and source
size. A changed artifact is a development candidate, not an automatically
promoted or measured improvement over its baseline.

The pre-branch semantic update and its actual completion evidence are recorded
in `notes/semantic-recovery-update.md`. Follow the joint completion gate in
`notes/staged-agent-update-and-branch-plan.md` before family refinement. Keep
the completed checkpoint distinct from frozen v1 bases. The initial refinement
round has one candidate slot per family, as recorded in
`notes/miner-branch-counts.md`; neither integration branches nor preserved
controls add active submission families.

## Six current review candidates

The user explicitly requested six current candidates, named `agent.py` and
`agent_v1.py` in each family, with independent implementations within each pair.
The repaired primary source remains `implementations/<family>/agent.py`;
`implementations/<family>/alternate.py` is the independently authored alternative.
Do not implement it by copying, renaming or wrapping another engine/prompt.
Keep all required behavior and approved non-thinking inference controls.

The earlier reviewed v1 snapshots are preserved under each family's
`controls/reviewed_agent_v1/`; `miners/reviewed-v1-preservation.json` binds those
bytes to their original Git objects. The user authorized reusing the generated
filename after preservation. Original reviews and old manifests are historical
records and must not be rewritten. Frozen development bases and the original
mixed round-three control retain their prior protection.

Build primary outputs with `prepare_miners.py`, then build/check the six current
candidates with `prepare_six_miners.py` from committed source inputs on master.
The primary registry still has three families; `miners/six-candidates.json`
identifies all six current review targets. Check all 15 candidate pairs with
`candidate_structure.py`; local metrics are not a server acceptance guarantee.
Keep the original probe/evidence bytes: their old file targets can be resolved
from the preservation map or their recorded Git checkpoint. The current decision
and final coverage for the original delivery belong in `notes/six-agent-delivery.md`.

The subsequent independent assessment is recorded in
`notes/wesley-six-candidate-assessment.md`. Its reviewed targets and evidence are
historical bytes; do not rewrite them when repairing the current candidates.
The six-candidate repair and validation record belongs in
`notes/six-candidate-remediation.md`, with new family records and validation
evidence under `notes/six-candidate-remediation/`. That repair used primary
revisions v4 and independent alternate revisions v2. Current filenames remain
`agent.py` and `agent_v1.py` in each family. Preserve their independent algorithms and all
frozen baseline/control identities; approved inference policy remains unchanged.


## Second six-candidate repair

The second review and settled decisions are historical records in
`notes/wesley-six-candidate-r2-assessment.md`. The implementation and validation
record for the authorized follow-up is `notes/six-candidate-r2-remediation.md`,
with family records and new evidence in `notes/six-candidate-r2-remediation/`.
Prepared feedback explaining rejected or qualified Wesley proposals belongs in
`notes/wesley-six-candidate-r2-feedback.md`; do not rewrite his original reviews.

That repair used primary source revisions v5 and independent alternate revisions v3.
Keep all six requested filenames, original frozen base identities and separate
algorithms. Interpret shopper clauses in their actual source/question scope;
neutral wording and represented requirements must not create spurious conditions,
and real unrepresented conditions must survive every authoritative shopper
channel. Restatement credit must match the actual question/item scope and the
eligibility formula; a leaf under NOT or an optional OR/item is not a mandatory
positive requirement merely because it appears in a flat table. A currently
proven condition remains a dependency, and generic later approval does not
withdraw it. Comparison measurements and current payable
quotes have different scope; never infer a price lock from retaining a cache.

Save every new validation report under the current repair's evidence directory.
Preserve all earlier assessment, probe and validation bytes, including raw stdout
formatting. Only justified current behavioral fixtures may change; document the
contractual reason and retain their prior Git witnesses. Approved model roles,
non-thinking inference, the two-dispatch Sonnet cap, fixed-pin behavior and
unknown-billing suppression remain unchanged.

For source-only family gates, explicitly set `ORO_PARITY_ARTIFACTS=0` and include
the corresponding `test_specialist_candidate_parity.py` or mixed source fixtures.
The shared primary loader must honor that mode rather than silently reading a
previous generated artifact. After committed-input builds, run the entire suite
with `ORO_PARITY_ARTIFACTS=1`. Keep failed intermediate build inventories and
reports separately; the final complete rebuilt-artifact run is authoritative.

## Third six-candidate repair

The settled scope is in `notes/wesley-six-candidate-r3-assessment.md`, refined by
`notes/wesley-six-candidate-r3-reply-assessment.md`. Record implementation and
new validation in `notes/six-candidate-r3-remediation.md` and its evidence
directory. That repair used primaries v6 and independent alternatives v4; retain the
six requested filenames and each separate algorithm.

Resolve the complete source monetary operator, not a strict substring of an
inclusive expression. Account for question-bound responses, actual committed
changes, factual explanations and independent conditions separately. An aligned
span proves provenance, not its semantic label. An empty or dishonest model
label and later generic assent cannot erase an independent condition. A short
fact referent must be unambiguous in the actual question and retain polarity;
it must not create a product ontology or permanent alias registry. Bind consent
to the actual proposal, payable, unit, quantity and phase, preserving optional
no-preference separately from mandatory permission.

Keep definite no-order recovery distinct from effect-unknown errors. Bound
unusable-quote acquisition per basket; retained measurements do not create a
current quote or price lock. Evaluate justified frontier alternatives without
relaxing possible-dominator, unknown-unit, stock, approval or finishing gates.

Test the full public TF6 request at its recorded 459-PHP boundary for all six
candidates, preserving ordered fallback and stockout recovery. Document any new
synthetic catalog as such rather than calling it the historical trajectory.
Keep fixture identities and scripted product facts outside miner sources.
Published review probes are development evidence. Do not inspect a future
reviewer-held-out corpus until all repaired source bytes are frozen. Preserve
every old review, note, probe, saved output, frozen base and control; new repair
records supplement that history. Source-focused gates must precede committed
builds, and a new whole generated-artifact suite must substantiate delivery.


## Fourth six-candidate repair

The settled scope is in `notes/wesley-six-candidate-r4-assessment.md`; prepared
feedback is in `notes/wesley-six-candidate-r4-feedback.md`. Implementation and
new validation belong in `notes/six-candidate-r4-remediation.md` and its evidence
directory. That repair used primary v7 and independent alternate v5.
Keep all six filenames, separate algorithms and original development bases.

Account for each independent shopper clause in its actual question/proposal
scope across consent, facts, optional properties and committed changes. A
source-aligned neutral label and absence of known veto words are not proof that
a sibling obligation is harmless. Preserve polarity, NOT/OR, independent tails,
wrong-scope guards and required permission while avoiding unnecessary withdrawal
of harmless discourse. Property no-preference is separate from purchase consent.

Recover complete monetary comparisons, including strict and inclusive forms
with negation in scope; validate supplied strictness flags as actual booleans.
Retain literal money units, exact quantities, current charges, approval epochs
and ordered objectives. A decoded objective omission is not proof of an
optimizer defect; new fixtures must reflect the actual shopper request.

All earlier review, assessment, probe, saved output, validation manifest, frozen
base and control bytes remain protected. Save new evidence separately. The
source gates precede committed-input builds and a complete generated-artifact
suite. Published review corpora are development evidence; do not inspect a
future unseen corpus until the repaired source bytes are frozen. Approved model
roles, non-thinking controls, actual dispatch caps, budgets, deadlines, stock,
cost and procedure gates remain unchanged.


## Fifth six-candidate repair

The settled scope is in `notes/wesley-six-candidate-r5-assessment.md`, with
prepared feedback in `notes/wesley-six-candidate-r5-feedback.md`. Implementation
and new evidence belong in `notes/six-candidate-r5-remediation.md` and its
evidence directory. That repair used primary v8 and independent
alternate v6; preserve the six requested filenames and separate algorithms.

Broaden actual question/proposition-bound response and explanation ownership
without enumerating published sentences or treating absence of known vetoes as
complete semantic proof. Preserve unowned independent clauses under omitted or
dishonest labels, optional-property strength, atomic fact polarity and NOT/OR.
Retain a refusal's original act and exact proposal through scope confirmation;
meta-question assent is not purchase consent. Bound SINGLE recovery by stable
semantic root across replacement IDs, with at most one recovery question for an
unchanged root and actual completion reserves. Do not waive mandatory approval
or globally relax optional-probe budgets.

All historical reviews, assessments, probes, saved outputs, manifests, tests
(except the current mixed alternate identity selector), frozen bases and
controls retain their original bytes. Source-focused gates precede committed
input builds and a new whole generated-artifact suite. Record direct recognition
and recovered completion separately. Approved model roles, non-thinking policy,
actual dispatch caps, budgets, deadlines, stock/cost/procedure gates and strict
sub-900000-byte source size remain unchanged.


## Sixth six-candidate repair

The settled assessment is `notes/wesley-six-candidate-r6-assessment.md`, with
prepared feedback in `notes/wesley-six-candidate-r6-feedback.md`. Implementation
and new evidence belong in `notes/six-candidate-r6-remediation.md` and its
evidence directory. Current primary identities are v9 and independent
alternatives v7. Preserve the six requested filenames and separate controllers.

Use the existing non-thinking interpretation call for question/proposition-bound
semantic roles without a second closed courtesy/synonym grammar prerequisite.
Validate exact source spans, runtime-authored targets, role/direction/value,
committed dependencies and substantive residuals. Same-call fields are fallible
model claims, not independent semantic proof. Preserve unknown content,
independent nominal/imperative/opaque clauses, negative polarity and fabricated
complete-record controls; no absence-of-known-veto rule can clear a source.
Optional indifference, prior-item rationale, atomic facts and purchase authority
remain distinct. Repair deictic facts and source/value case handling locally;
do not rewrite Boolean NOT, optimizers or proposal freshness. Preserve saved
refusal payable/unit guards and root-level clarification/message reserves.

Use contextual meaning-preserving metamorphic tests with independent expected
outcomes and opposite-polarity/new-obligation twins. Record direct recognition,
recovered completion, messages and actual refusal commitment separately.
Preserve all old tests except the current MIXED alternate identity selector,
and every historical review, assessment, probe, saved output, manifest, frozen
base, control and winner record. Source gates precede committed-input builds
and a fresh whole generated-artifact suite. Approved model roles, non-thinking
controls, actual dispatch caps, budgets, deadlines, stock/cost/procedure gates
and strict UTF-8 size below 900000 bytes remain unchanged.


## Seventh six-candidate repair

The independently settled scope is `notes/wesley-six-candidate-r7-assessment.md`,
with the fixture and causal qualifications in
`notes/wesley-six-candidate-r7-feedback.md`. Implementation and fresh evidence
belong in `notes/six-candidate-r7-remediation.md` and its evidence directory.
The repaired primaries use v10 and the independent alternatives v8. Keep the
six filenames, separate controllers and frozen development-base identities.

Validate local source/act ownership before discharging a requirement. An
accepted outer reply, split false role, complete flag or same-call meaning
witness cannot consume independent product, delivery, quantity or other duties.
Keep residuals through omitted updates. Preserve valid typed handoff, scoped
indifference, soft preferences, actual refusal and later fresh approval. Handle
complete monetary operator and negation scope before inner comparisons.
Do not replace an old veto list with another closed courtesy prerequisite or
claim that source alignment proves arbitrary natural-language meaning.

Use all published R10-R13 conditions as development regressions with applicable
protocol roles, whole/split false labels, honest/unknown/residual and opposite
polarity controls. Preserve existing behavioral assertions; only the current
MIXED alternate identity selector changes v7 to v8. Source gates must bind
stable source/test bytes before committed-input builds and the complete new
artifact suite. All old review/probe/output/manifest/baseline/control/winner
bytes remain unchanged. Preserve approved non-thinking model roles, actual
dispatch caps, budgets, deadlines, stock/cost/procedure gates and strict UTF-8
source size below 900000 bytes. Do not inspect a future reviewer corpus before
the next repaired source freeze.


## Eighth six-candidate repair

The settled scope is `notes/wesley-six-candidate-r8-assessment.md`; fixture and
causal qualifications are in `notes/wesley-six-candidate-r8-feedback.md`.
Implementation and new evidence belong in `notes/six-candidate-r8-remediation.md`
and its evidence directory. Repaired primaries use v11 and independent
alternatives v9, retaining all six filenames and separate controllers.

Resolve complete monetary relations before authorizing a boundary value.
Missing strictness or an unrecognized operator cannot become inclusive by
default. Preserve direction, negation, literal unit, quantity, ordered fallback,
objectives and payable/approval revisions in initial requests and later changes.
An unresolved upper equality does not prove a preferred item infeasible.

Keep semantic-role uncertainty separate from established requirements. Register
an exact-fragment meaning question before dispatch, bound to the real prior
question, act/direction, field or proposal, current payable/unit/quantity and
applicable revision. Consume only its fresh scoped answer; resolving meaning
does not withdraw independent duties or grant purchase permission. Preserve
refusal direction, property-specific indifference, soft/hard strength, atomic
facts under NOT/OR, explicit unknowns, omitted residuals and fresh reapproval.
Do not impose another closed courtesy vocabulary or product ontology. Reserve
the existing root-level clarification allowance and actual finishing budget.

Use published R10-R14 material as development regressions with valid source
coverage, including the corrected R10 `but` splits. Preserve all old tests
except the current MIXED alternate identity selector v8 to v9, and every prior
review, assessment, probe, saved output, manifest, frozen base, control and winner
byte. Source gates precede committed-input builds and a new whole generated
artifact suite. Preserve approved non-thinking model roles, actual dispatch
caps, stock/cost/procedure gates, deadlines and strict UTF-8 size below 900000
bytes. Do not inspect a future reviewer corpus before the next repaired freeze.


## Six fixed specialization policies

The authorized specialization update is recorded in
`notes/six-candidate-specialization-update.md`, supplementing the immutable
plan `notes/six-candidate-specialization-update-plan.md`. It follows accepted
C-common sources at `d90ceede6513bab0a37c72b6f77636b3f3343eef` and the complete
common artifact checkpoint at `3bdb471`. Current specialization primaries use
v13 and independent alternatives v11. Keep exactly `agent.py` and `agent_v1.py`
in each existing family; frozen v1 bases and historical controls remain unchanged.

Preserve six distinct optional priorities: S0 direct decisive-proof economy;
S1 live proof/question bottlenecks; M0 explicit multi-coordinate ordered
acquisition; M1 forced joint-domain support; X0 interacting observed-field
questions and dialogue dependencies; X1 compact transaction progress and
scoped recovery. Do not turn them into one general scheduler or copy one
family's engine into another. All hard, source, quantity, stock, payable,
freshness, procedure and actual finishing/message protections remain required.

Read the native positive and adverse evidence before changing priorities.
M0 and X0 have disclosed scarce-resource unelicited-hidden-need losses;
observed variation cannot establish a hidden answer or prove uniform fields
irrelevant. X1's native menu choice requires useful grounded alternatives from
the existing non-thinking interpretation response, checked independently on
clones and again live. Model labels cannot establish required reserve ownership.
M1 propagation and heap share the original work bound; unknown support stays
unknown. S1 atomic semantic answers cannot replace numerical/unit proof.

Keep common functional acceptance separate from native specialization evidence.
The frozen six-way development matrix conditions MIXED actions; it is not a
native strategy leaderboard. Preserve its adapter and scorer when comparing
checkpoints. Scripted offline gains do not establish paid-cost savings, model
accuracy, official scores, server acceptance or automatic baseline promotion.
New reviews and future updates must preserve earlier evidence bytes and repeat
source gates, committed-input builds and the entire rebuilt-artifact suite.

## Tenth-review mandatory repairs

The next mandatory repair uses primary identities v14 and independent
alternative identities v12, retaining the same six fixed niches and filenames.
Its implementation, corrections to earlier assessments, native reproductions
and final delivery gates are recorded in
`notes/six-candidate-r10-remediation.md`. Keep the original Wesley reviews,
assessment and probe outputs immutable; a later correction belongs in a new
record with the actual fresh-state inputs and contrary evidence.

Retain an independently sourced selection or condition separately from act
interpretation. Neither a false complete/approval label nor Yes to a
meaning-only question withdraws an independently retained source obligation.
Exact condition withdrawal and a real source correction have separate scoped
authority. Preserve already-entailed source facts, honest refusal direction,
ordinary identity, hard/soft distinctions, NOT/OR and independent siblings.
Do not install product, colour or courtesy exception lists to fit a probe.

Monetary verification failure can enter the existing bounded compilation
repair only after other native request gates validate. A truthful repaired
source-debt object still needs native validation and actual bounded shopper
clarification; a repeated unsupported complete cap still fails. MIXED's native
source-bound debt staging likewise does not establish an inclusive bound.
Preserve literal units, every operand and original lower/equality conditions,
actual reserves, separate purchase permission and conservative plan limits.
Do not add inference attempts, automatic bound relaxation or thinking.

Source-role evidence and test instances must each own fresh state. Do not
credit an explanation-handling result when a preceding case overwrote the
fixture's actual reply. Keep corrected metrics and finite liveness limits
separate from official score, paid-model quality and server acceptance.

MIXED still has a documented unsafe ambiguity for an unobserved preposed value
such as `Green, get that one.` under false act-only interpretation and a later
meaning Yes. Preserve the final boundary witnesses. A future conservative
protocol needs informative property evidence or actual exact withdrawal;
passing the finite suite does not establish that this safety defect is closed.

## Eleventh-review implementation

The user authorized the detailed `notes/six-candidate-r11-update-plan.md` on
the unchanged `bad55bb` assessment checkpoint. Implementation and fresh evidence
belong in `notes/six-candidate-r11-remediation.md` and its new evidence directory.
Keep the six fixed niches and filenames, using primary identities v15 and
independent alternative identities v13. The original 8651 tracked files are
bound by the new starting inventory; preserve all earlier reviews, probes,
raw outputs, notes, controls, frozen bases and winner bytes.

The authorized specification migration is narrow: the old SINGLE R10 response
`At most 100 credits.` and the MIXED R10 response `at most 30 credits` now
validly answer their registered same-source monetary questions and require
separate fresh purchase approval. Their original Git witnesses are retained.
The accepted plan located only the SINGLE conflict; implementation inspection
found the identical MIXED conflict, documented in the new remediation record.
Only those cases' purchase/consent expectations change in the two R10 test
files. Whole-family validation subsequently located fourteen MIXED positive
appraisal cases conflicting with the same authorized retained-argument
invariant: their actual shopper refuses exact withdrawal, so they now require
no purchase and that actual refusal. The exact inventory and lost original
completion are recorded in the new specification-migration note. Six MULTI
Ah/nice cases retain purchase and fresh-approval expectations but now require
the actual exact-withdrawal question their real Yes/readback answers, replacing
their old blanket no-withdrawal assertion. All other
old assertions remain protected; no tests may be hidden by historical-artifact
routing/deselection. Bare Yes, wrong amount/unit and extra-duty protections
remain. The current MIXED alternate identity selector may advance v12 to v13.

Retain unknown source arguments independently of model act labels. Meaning-only
Yes cannot withdraw them; informative property evidence and an actual exact
withdrawal have separate registered authority. Preserve the remaining source
conditions and fresh approval. Apply mandatory post-cart exact-SKU/quantity
stock/cost freshness even without an approval duty. Errors/acknowledgements are
not shopper conditions or consent. Null optional structure must never become
missing mandatory proof. Stage selected cart work without preview oscillation,
and reserve actual completion actions before optional exploration.

Top-k exhaustion, empty queries and deadlines do not prove global optimality,
preferred-tier infeasibility or no-fit. Keep the actual source comparison scope
and explicit unknowns. Preserve each native optional policy and the approved
model-policy AST, non-thinking roles, real dispatch caps, pins and billing
guards. Source gates precede committed-input builds and the entire rebuilt
artifact suite. All new records and commit messages are English.

## Twelfth-review implementation

The user authorized `notes/six-candidate-r12-update-plan.md` on assessment
commit `690fe2a`. New implementation records belong in
`notes/six-candidate-r12-remediation.md` and its evidence directory. Keep the
six native specialized controllers and exact requested filenames, using
primary identities v16 and independent alternative identities v14. The new
starting inventory binds all 9740 original tracked files from immutable Git
objects; preserve all historical reviews, probes, raw outputs, notes, frozen
bases, controls and winner bytes.

The plan explicitly authorizes twelve narrow approximate-target test-case
migrations: two SINGLE reply-count cases, six MULTI clarification cases and
four MIXED complete-range cases. Their exact original/current transforms and
contractual reasons belong in `approved-test-transforms.json` and a new
specification-migration note. The current MIXED alternate identity selector
may advance v13 to v14. Preserve all remaining assertions and original
fixtures; do not hide cases. Any additional discovered expectation conflict
needs an independent contract decision and an explicit new recorded transform.

Correct full monetary polarity and retained source arguments before trusting
compiler labels. A registered precise answer may resolve a genuinely
approximate target at another amount; it cannot erase a known hard bound,
equality, unit or sibling duty. Keep source interpretation, exact withdrawal,
informative property evidence and fresh purchase approval distinct.

Repair framing/accounting/quarantine outside the unchanged model-policy ASTs.
Retain raw receipt metadata, actual dispatch caps, non-thinking model roles,
pins, billing guards and deadline ownership. Floor post-mutation freshness on
the actual dispatched lines, preserve unknown transaction effects, and replan
around declined redundant work within actual completion reserves.

An explicitly source-authorized selected-offer-loss contingency is distinct
from global preferred-tier infeasibility. Bind its trigger to the actual
selected target, current event/evidence and revision; retain global objective,
no-fit and coverage protections where required. No fixed product/color/courtesy
catalogues or general shared optional scheduler are permitted.

Source gates precede committed-input builds and the complete generated-artifact
suite. Compare the frozen matrix with unchanged adapter/scorer and preserve
native niche and adverse-resource evidence. Strict UTF-8 size below 900000
bytes, independent architectures, historical preservation and English records
and commits remain required. No live practice, paid calls, registration,
submission, push or automatic baseline promotion is authorized by this repair.

The R12 implementation independently adjudicated two additional SINGLE
ordinary-unrelated-read observation expectations. Only a fully bound readonly
record without shopper/event/conversion/unowned sidebands may become irrelevant
after fresh complete selected proof. Selected/reference/objective dependencies
and raw timeouts remain conservative. The exact two-case transform and new
18-case boundary controls are recorded in the R12 specification migration.

R12 also independently adjudicated two MULTI hypothetical-future-tail
expectations: complete current deictic purchase consent does not require an
extra question merely to deliver a later scripted condition. Require exactly
one actual question there, retain the original fixtures, and preserve the new
eight native actual-delivery traces proving exact withdrawal, fresh consent
and independently delivered sibling retention. No delivered requirement may
be erased. The exact transform is recorded in the R12 migration inventory.

## Thirteenth-review implementation

The user authorized `notes/six-candidate-r13-update-plan.md` on assessment
commit `3f9d8a3c4e6be17ba72be983693a7e9d01fe3b66`. Implementation and fresh
evidence belong in `notes/six-candidate-r13-remediation.md` and its evidence
directory. The immutable starting inventory binds all 10944 original tracked
files. New prospective development acceptance fixtures were committed at
`cd2bd37` before any of the six implementation sources changed. They are not
unseen race/model evaluation. Preserve their original committed witnesses.

Keep exactly each family's `agent.py` and `agent_v1.py`, using primary v17 and
independent alternative v15 identities. Preserve the six native specialist
controllers, approved policy ASTs, OpenRouter-only non-thinking roles, actual
dispatch caps, pins, accounting, deadlines, M1's shared 20000-work bound and
X1's at-most-four independently checked choices. No model or resource-policy
change, live practice, paid inference, registration, submission, push or
automatic baseline promotion is authorized.

Financial proof owns the full proposition and enclosing negation, all operands,
literal units, source/item/property and basket basis. A false budget/nonmoney
label cannot erase a floor, equality, comparison or independent source argument.
Meaning-only Yes is distinct from informative property proof, exact withdrawal
and fresh purchase consent. Natural registered precision may resolve a genuine
approximation; existing hard bounds and siblings remain. Merge only duplicate
staging of the same monetary proposition, never all duties from one sentence.

Bind event loss to the actual nested target/SKU/quantity and revision. Unknown
targets cannot fabricate selected loss. Preserve visible unopened preferred
rivals as unknown unless actual evidence refutes eligibility. Unsupported
contingency permission cannot authorize fallback or delete its source duty;
independently valid normal work may continue only with that scope retained.
Top-k and deadlines do not prove global absence or optimality.

Verify whole declared effects and actual arguments before mutation. A cart
without quantity may use a validated exact-one effect certificate plus fresh
current cart identity; a product row or a dispatched add alone proves no count.
Batch/unknown effects, missing stock/payable and unknown purchase execution
remain conservative. Tool errors and transport acknowledgments are not shopper
requirements or permission. Normalize only omission-equivalent optional nulls;
retain substantive/conflicting sidebands and real explanation duties.

Bound unchanged no-progress work using native dependency/revision ownership.
Keep required freshness and actual ending/message reserves. Existing behavioral
tests remain protected; any independently justified contract migration needs
its exact original-to-current transform and a reason in the new migration note.
Source gates precede committed-input builds and the entire current artifact
suite. Compare the frozen matrix with unchanged adapter/scorer and preserve
native niche/adverse-resource evidence, historical outputs, baselines, controls
and winner bytes. Strict readable UTF-8 size below 900000 bytes remains required.

## Fourteenth-review implementation

The user authorized `notes/six-candidate-r14-update-plan.md` on assessment
commit `a6615faeb0064ff777da0ff440d153a0c362e417`. Implementation and fresh
evidence belong in `notes/six-candidate-r14-remediation.md` and its directory.
The new immutable inventory binds all 12198 original tracked files. Three
prospective native positive/adverse acceptance fixtures, totaling 271 cases,
were committed at `4dc046055e2bfb3cc3dafcfe2116d1935b0a4b3c` before any of the
six implementation sources changed. Preserve those exact committed fixtures.
They and all published review probes are visible development evidence, not
unseen race/model evaluation.

Use primary v18 and independent alternate v16 identities, retaining exactly
each family's `agent.py` and `agent_v1.py`. Preserve the six native specialist
policies, model-policy ASTs, OpenRouter-only non-thinking roles, actual dispatch
caps, pins, accounting, deadlines, M1's original shared 20000-work bound and
X1's at-most-four independently checked choices. No model/resource-policy
change, paid call, live practice, registration, submission, push, external
message or automatic baseline promotion is authorized.

Close complete-effect/cardinality, actual purchase-prohibition, independent
source-argument, current-price and objective-ownership failures before widening
liveness. A singular first clause cannot override an explicit later nonunit
effect. Warnings about a previous/future order are not first-order prohibitions.
Result-order nouns are not terminal actions; actual compound mutations retain
all their effects and preconditions. Unknown execution still forbids blind retry.

Current add/cart/payable observations need exact target/SKU/quantity, literal
unit, path and revision ownership; historical measurements are not price locks.
Missing event targets cannot be filled from acted arguments without an actual
declared binding guarantee. Unknown targets do not certify selected loss.
Unknown fallback consequences and else/notification duties cannot be deleted
to restore ordinary or lower-tier purchases. Preserve visible preferred rivals
and actual local-versus-global source semantics.

Retain source arguments regardless of punctuation or false whole/split labels.
Meaning-only Yes cannot withdraw a requirement or prove a property. A named
nonmoney total cannot become a monetary objective, even when a sibling budget
is monetary or the compiler omitted the actual objective. Natural registered
answers may restate a precise bound or resolve genuine approximation while
preserving every independent hard bound, source duty and fresh purchase act.

Validate declared conditional explanation duties separately from JSON-schema
validity; an optional array does not waive required actual grounded claims.
Normalize only omission-equivalent optional nulls and contract-valid reply
types/channels; substantive sidebands and null mandatory proof remain unknown.

Keep all original reviews, probes, raw outputs, notes, frozen bases, controls
and winners unchanged. The routine current MIXED alternate identity selector
may advance v15 to v16; behavioral expectation changes require independently
justified exact transforms and original Git witnesses in the new migration
inventory. Never weaken a test merely to make a run green. Source gates with
stable bytes precede committed-input builds and the entire current rebuilt
artifact suite. Preserve failed intermediate runs. Audit historical replay
scripts before execution, use isolated canonical Git controls and exclusive
new outputs, and distinguish semantic results from exit codes. Compare all
36 unchanged matrix cells against the 537/576 R13 control separately from six
native niche and adverse-resource suites. Keep readable UTF-8 sources strictly
below 900000 bytes and record all work and commits in English.

R14 implementation independently adjudicated two X1 native cart-stockout menu
resource expectations. A generic receipt `id` no longer proves physical stock
loss; an actual post-add selected read is mandatory. The exact two-case
migration retains the original fixture, actual purchase, native verified-commit,
saved duplicate selected read and every other one-call saving assertion.
The original Git witness and 30-row immutable-control ruling belong in the new
R14 specification migration; no other old behavioral expectations are waived.

## Fifteenth-review implementation

The user authorized `notes/six-candidate-r15-update-plan.md`, which consolidates
Kevin R15, Anthony R15 and Wesley R13 on delivery `62b7640`, at planning commit
`48a70f10f152f7cd0da564a1cb2a50a3d385e87e`. Implementation and fresh evidence
belong in `notes/six-candidate-r15-remediation.md` and its evidence directory.
The immutable inventory binds all 19373 original tracked files. Prospective
native positive/adverse acceptance fixtures (1072 cases) were committed at
`5ccaad15df910a6e006df2e72d16581b270497c5` before any source changed; they and
all published review probes are visible development evidence, not unseen
race/model evaluation.

Use primary v19 and independent alternative v17 identities, retaining exactly
each family's `agent.py` and `agent_v1.py`. Preserve the six native specialist
policies, model-policy ASTs, OpenRouter-only non-thinking roles, actual dispatch
caps, pins, accounting, deadlines, M1's shared 20000-work bound and X1's
at-most-four independently checked choices. The protected native optional-method
ASTs remain the controls; a change requires a demonstrated defect, an exact
entry in the R15 `native-method-deltas.json` and retained-cohort evidence. The
only R15 delta is S1 `optional_question`'s owner-aware input inventory.

Complete declared effects, payable authority, real prohibitions, raw refusal,
retained shopper arguments, explanation duties, same-receipt price conflicts,
changed fallback coordinates and declared scalar reply authority before widening
liveness. Hidden-need discovery uses actual observed product-, variant- and
option-owned fields with owner/path/revision; it never invents a product
ontology, property list, title inference or answer, and limited budgets cannot
guarantee every hidden need. A model `optional` flag cannot spend mandatory
approval/ending reserves, while a genuinely source-required question stays
mandatory. Fresh unchanged reads advance freshness without manufacturing a
semantic change; actual post-approval changes still require fresh consent.

Behavioral test changes need independent adjudication and exact recorded
transforms with their Git witness: `approved-test-transforms.json` for original
tests and `frozen-fixture-transforms.json` for defects in the frozen R15
fixtures. Never weaken a test to make a run green. Source gates with stable
bytes precede committed-input builds and the entire rebuilt-artifact suite.

R15 adds a paired native behavioral gate under the remediation `paired/`
directory: isolated control trees from immutable `62b7640` and current trees from
the committed sources, normalized per-episode order/quantity/payable, dialogue
and resource records, and the historical driver corpus with recorded,
diff-bound current-slot pin relaxations only. Exit status and console text are
never success. Every changed record needs adjudication; a previously unsafe
order becoming a justified stop is not a lost completion, while a valid lost
completion needs a contract explanation or repair. In R15 the first release
checkpoint passed every test suite, but the paired historical gate exposed
R15-introduced regressions and a non-preferred-model order; run and adjudicate it
before accepting a delivery, then repeat the full gate chain after any repair.
Compare the frozen matrix with the unchanged adapter/scorer separately from
native niche evidence. No
paid call, live practice, registration, submission, push, external message or
automatic baseline promotion is authorized. Keep readable UTF-8 sources strictly
below 900000 bytes and record all work and commits in English.

## Sixteenth-review implementation

The user authorized Kevin's `notes/six-candidate-r16-update-plan.md`, which joins
Kevin R16, Anthony R16, Wesley R14 and the zero-score investigation of the
submitted `4520891` primaries, at planning commit
`08d5702eb12b85d1a0f2f3c8d0696c1800d77ceb`. Implementation and evidence belong in
`notes/six-candidate-r16-remediation.md` and its directory. The immutable
inventory binds 42809 tracked files. 2146 prospective acceptance cases and the
shared live-world harness `tests/r16_live_worlds.py` were committed at
`62f7f17c7850921ce74c7aa4ee48f5294932c488` before any source changed.

Use primary v20 and independent alternative v18 identities, retaining exactly
each family's `agent.py` and `agent_v1.py`. The controls are the reviewed
`497a90f0` artifacts (sources `73beee99`); the submitted `4520891` primaries are
a separate immutable control. A new accepted byte set always gets a new
identity. Preserve the six native specialist designs, model-policy ASTs,
OpenRouter-only non-thinking roles, dispatch caps, pins, accounting, deadlines,
M1's shared 20000-work bound and X1's four checked choices. R16 needed no
protected native-method change.

Keep the live-shaped acceptance layers distinct: faithful released traces with
unknown terminal contracts labelled, contract-complete counterfactual worlds
where correct completion is expected, and safety/unknown-scope worlds where an
honest stop may be correct. Never hardcode this run's randomized tool or key
names; derive roles, collections, units and continuation from declared schemas,
descriptions and observed structure. Top-k, a deadline or unknown/contradictory
evidence never proves global optimality or absence. Stop inference after a
definitive key-limit or insufficient-credit error; diagnostics are bounded
enums and counts without private task values.

The R16 source gate runs the entire tests directory in source mode; only nodes
recorded in `source-gate-exclusions.json` with evidence may be excluded, and
they run in the post-build artifact gate. The paired gate compares only changed
behaviour, so also scan every current-candidate episode for unchanged wrong or
unsafe orders and close reviewer-published adverse witnesses before widening
completion. Paired trees must be independent copies, never hard links into the
checkout. Frozen-fixture corrections need the freeze witness and an independent
adjudication; post-freeze test revisions are recorded separately. No paid call,
practice, submission, pin, push or external message is authorized by an update.

## Seventeenth-review implementation

The user authorized Kevin's `notes/six-candidate-r17-update-plan.md` (planning
commit `dd33ababdfcf11f4ca8da1a7f104acbe7865da93`). Implementation and evidence
belong in `notes/six-candidate-r17-remediation.md` and its directory. The
immutable inventory binds 75185 files. 2604 prospective acceptance cases and the
shared live-world harness extension `tests/r17_live_worlds.py` were frozen in two
commits before the affected sources changed: `dd18a844` (SINGLE, MULTI and the
harness) and `f12b639b` (MIXED and the prospective record). Each family's
acceptance was committed before any edit to that family's sources. The frozen R16
harness and data stay byte-identical.

The delivered identities are S0 v24, S1 v21, M0 v21, M1 v22, X0 v21 and X1 v20,
with exactly `agent.py` and `agent_v1.py` per family. Three release checkpoints
passed every mechanical gate, but their adjudications blocked acceptance. All
three are preserved, not accepted:
- the first, at `7feb322e`: artifacts `b393eeb4`, with SINGLE v22/v20, MULTI
  v21/v19 and MIXED v21/v19;
- the second, at `f0141365`: artifacts `cf1bee0a`, with S0 v23 and M1 v20;
- the third, at `bbd7a3bd`: artifacts `b77471f0`, with M1 v21.

Every engine whose bytes changed after a checkpoint advanced its identity. M0 v21 is also a submitted payload ([record](notes/submissions/r17-m0-hot2-2026-12-07/)).
The controls are the reviewed `e8bb2e5b` artifacts, built from sources
`4519e72f`. Retain everything the R16 section
requires, unchanged: model-policy and native-method ASTs, OpenRouter-only
non-thinking roles, caps, pins, accounting, deadlines, M1's 20000-work bound and
X1's four checked choices. R17 needed no protected native-method change.

**Category membership.** An aisle or category mismatch is evidence of
non-membership only when the store declares that category as its exact,
exclusive shelving category. Similar aisle wording never proves membership. When
membership is unresolved and decisive, spend one affordable identity question.
Stop with scoped uncertainty only when the proof cannot fit the remaining
resources.

**Budget units and limits.**
- An empty, omitted, relabelled or unaliased budget unit stays a debt until the
  exact source and a supplied store contract ground it. "dollars" is not "USD",
  and ungrounded "cents" is not "US cents".
- Source step and message limits bind independently of the runtime limits.
- Continuation authority is never coverage authority.

**Gate procedure.**
- Paired release gates may reuse control-side results only through the
  per-invocation read bindings recorded in `paired/README.md`.
- Every gate binds all `*.py` under the remediation directory. Never edit those
  files while gates run. A post-gate replay adaptation must be recorded, with the
  affected gate rerun.

Reviewer-raised defect claims are reproduced before they are routed: a
confirmed local repair enters the round with a post-freeze acceptance addition,
and a design change goes to the follow-on plan.

No paid call, practice, submission, pin, push or external message is authorized
by an update.

## Standing build instructions (user, December 8, 2026)

These bind every update plan and every build from R19 on, whoever drafts the
plan or builds; only the user can change them. Details:
[workflow](notes/submission-review-workflow.md#standing-instruction-earlier-detection-in-every-build).

- **Real output first.** Completion on real model output, measured by a paid
  evaluation of public goals (and by offline replay of recorded real
  responses with no scripted repair), is the primary acceptance of a build.
  A passing offline suite is not evidence of a real-output score. The
  qualifying round requires a score of at least 0.55.
- **Keep the current strengths.** No change may trade them for completion:
  zero wrong orders, source-owned backstops, the per-episode spend guard and
  run-cost bound, safe stops on adversarial input, and distinct native
  mechanisms with low cross-engine similarity. The list and the evidence are
  in [six-candidate-r19-proposal.md](notes/six-candidate-r19-proposal.md).
- **Earlier detection.** A conflict forecast when the plan is confirmed, a
  fixture feasibility check before the freeze, the fast pre-check after every
  engine change, early paired runs per family, isolated parallel work and
  detached long runs, and similarity managed for every pair of active
  candidates, within-family pairs included. Since December 8, 2026 these are
  the active X-family candidates and the fork; see "X-family focus and child
  agents".

## Public-winner fork submissions (user, December 8, 2026)

The user allows a separate submission track: fork a public winning agent,
strengthen it, and submit it. The source may be **any** public winning agent,
not only Claims. The track runs **independently of the six-agent updates**. It
does not change the six candidates, their baselines, plans, review/build cycle,
standing build instructions or originality rules. Where this section conflicts
with an earlier line of this file, this section governs, but only for the fork
track.

Official basis
([code requirements](https://oroagents.com/docs/miners/code-requirements),
read December 8, 2026):

- "You may build on any agent whose code is public."
- "Forking an open-source agent and adding substantial new functionality (new
  search strategies, different scoring logic, novel tool usage patterns)" is
  original work.
- Renaming, reordering, model or configuration changes, and added functions
  that never run are flagged.
- Code and prompts are checked separately for structural similarity against
  other miners. Each hotkey counts as a separate miner.
- A rejection takes the full 18-hour cooldown.
- A hard-coded task identifier bans the hotkey automatically.
- The file must be under 1 MB.

### Roles (decided by the user)

| Role | Who |
|---|---|
| Source selection | One team member (Kevin, Wesley or Anthony) chooses the agent to fork, after analysing the competition records, and records the reasons. |
| Development | A dedicated Wesley session, until the handover. **The handover** happens when the user tells Kevin's session, after a Wesley commit, that the fork lines pass to it. fork_1 may still be unfinished at that point, and Kevin's session continues its work from that commit. From then on, Kevin's session builds and updates every fork line (user, December 10, 2026). Every update follows the standing development guidelines' root-cause method without exception. |
| Submission decision | The fork's author decides whether and when to submit. This delegates the user's submission decision for this track only. After the handover above, the author is Kevin. |
| fork_2 v19 build (user, December 15, 2026) | **Anthony's builder session builds fork_2 v19** from Wesley's build brief (`notes/fork2-v19-wesley-2026-12-14/v19-build-brief.md`, revision `52aaabb70`). The instruction (translated): "You take charge of the fork_2 v19 build. Wesley has written a concrete document for the v19 build. Build by following the document closely, and when the build is done, review yourself whether all the logic was implemented correctly." Kevin's session does not build fork_2 v19. Other fork lines and later fork_2 versions are unchanged by this row. The instruction says nothing about the submission decision, so it stays as in the row above. |
| fork_3 update build (user, December 15, 2026) | **Anthony's builder session plans and builds the next fork_3 update** (v4 and the versions its plan names), starting from v3's working source (`58bf45d2…`). The instruction (translated): "Make the fork_3 update plan and tell me its contents. You take charge of the build and carry it out." Kevin's session does not build these versions. Later fork_3 work is unchanged by this row unless the user extends it. The instruction says nothing about the submission decision, so it stays as in the "Submission decision" row. Paid runs still need the user's instruction (fork rule 8). **Version number (the user, December 15):** this build is frozen as `forks/fork_3/agent_v4.py`, matching its build name; fork_3's builds v1-v3 were judged but never frozen, so the numbers 1-3 are not used for fork_3 version files. This is an exception to "numbers are never skipped", for this line only. **v5 (the user, December 15):** the same session builds v5 from its approved plan (`forks/fork_3/update-plan-agent-v5-2026-12-15.md`); the user approved the plan's paid tests with it. **v6 (the user, December 15):** the same session builds v6 from its revised plan (`forks/fork_3/update-plan-agent-v6-2026-12-15.md`, after Kevin's and Wesley's plan reviews). The user approved the plan with its paid judges J5 and CE1 and the recommended O1 (JC3) (translated): "I approve the revised v6 plan and the paid judges J5 (about $3.7) and CE1 (about $1). Include the recommended O1 (JC3, about $4)." **v7, the correction of v6 (the user, December 15):** after the reviews of the frozen v6, the same session builds v7 from v6 with X1 fixed (the user's decision recorded in `notes/fork-diagnostics-2026-12-15/decision-fork3-v6-x1-fix-wesley.md`) and scope B of the assessment `notes/fork-diagnostics-2026-12-15/assessment-anthony-fork_3-v6-and-v7-draft-reviews.md` (section 5.2); the interview plan drafted as v7 becomes the v8 draft. The instruction (translated): "Proceed with scope B; I approve the J5 and KL runs. When this work is done, consider whether the scope can be widened to C; if possible, widen it to C, and I approve the paid runs it needs." After scope B's offline suite, scope C was measured, found feasible and built (`forks/fork_3/build-log-agent-v7.md`); the paid wave registered there (J5, KL, CE1 and CE0) runs on scope C's bytes after race 55's runs, with scope B as the fallback. |
| fork_2 v20 build (user, December 15, 2026) | **Anthony's builder session builds fork_2 v20** under its approved plan (`forks/fork_2/update-plan-agent-v20-2026-12-15.md`). The instruction (translated): "This session takes the v20 build as well, and carries it out." Kevin's session does not build fork_2 v20. Other fork lines and later fork_2 versions are unchanged by this row; the submission decision stays as in the row above. |
| fork_2 v21 phase I (user, December 15, 2026) | **Anthony's builder session carries out phase I (the instrument repairs) of the approved fork_2 v21 plan** (`forks/fork_2/update-plan-agent-v21-2026-12-15.md`), with the notice to the fork_3 session that the plan's section 2 requires. The instruction (translated): "I approve the plan. Leave the notice and carry out phase I." The v21 build itself is not assigned by this row. Changes to the shared replica follow the plan's section 2: new opt-in names only, a notice first, and the fork_3 session's check before any paid use. The submission decision stays as in the row above. |
| fork_2 v21 build (user, December 15, 2026) | **Anthony's builder session builds fork_2 v21** under its approved plan (`forks/fork_2/update-plan-agent-v21-2026-12-15.md`), with C2's reader `veto2` as the user approved after R2. The instruction (translated): "I approve the change to veto2. This session carries out the v21 build too." Kevin's session does not build fork_2 v21. Paid steps still need the user's word, and the replica variant `checkout_events` the fork_3 session's check. The submission decision stays as in the row above. |
| Line change (user, December 17, 2026) | **Retire fork_3 completely.** All its versions and candidates are historical. Stop development, builds, evaluations and submissions. Preserve the files for provenance and comparisons. The user selected **Hero v1 for fork_4** and requested an exact v0 copy and prioritized analysis. Keep that copy unchanged, including its original size. It is a reference baseline with no release clearance. |
| Number of forks | **Up to three active fork agents.** Retired fork_3 keeps its number. No wallet or hotkey is assigned by rule: each submission's wallet and hotkey are chosen after the checks of "Submission wallet and hotkey: check, then recommend". |

### Rules

**Acceptance order.** A fork build must pass these two checks, in this
order, before any other check counts:

- **First, size:** strict UTF-8 below 900,000 bytes (the official limit is
  1 MB).
- **Second, originality:** the binding originality checks of rule 3.

1. **Source.** Only an agent whose code is public. Confirm `code_available_at`
   or the release state on the public status API before forking.
   - Record the version UUID, bytes, SHA-256, the release observation and the
     selector's analysis.
   - Keep the downloaded original byte-for-byte under `winners/`, unexecuted.
   - The fork works on a copy, and an unmodified copy may be executed for
     comparison.
2. **Strength and weakness analysis first.** Once a source is selected, the
   author records its strengths and weaknesses from the competition records
   and the source itself, for example:
   - per-category outcomes and procedure misses;
   - wrong declines and non-best choices;
   - cost and stalls.

   For each weakness, the author either turns it into a strength with new
   logic that runs, or removes it when no such route exists, for example by
   deleting a harmful feature or path. Removal must leave the agent working
   and must not leave unreachable code. Keep the source's strengths unless a
   measured reason says otherwise. Record every decision and its evidence in
   the fork README.
3. **Originality checks aligned with ORO's rules.** The user replaced the
   numeric similarity ceiling with these checks on December 8, 2026. The
   earlier ceilings were 0.98, 0.90 and a structural Jaccard of 0.60.

   Public cross-miner forks passed ORO at structural Jaccard 0.912-0.962,
   including identical prompts and 1,605 identical functions, so a structural
   ceiling does not model ORO's decision
   ([calibration](notes/fork-similarity-calibration/README.md)). ORO's
   documented rules are:
   - public code is not counted against a miner;
   - unpublished code or prompts of another miner may not be copied, and code
     and prompts are checked separately;
   - renaming, reordering, model or configuration changes, and unreachable
     additions are flagged;
   - reachable code alone is compared.

   **Binding checks** (each blocks submission when it fails):
   1. **Source public first.** The source version's `code_available_at` is
      earlier than the submission, checked on the public status API at
      staging time.
   2. **No unpublished code or prompts.** The fork must contain no code
      function and no prompt paragraph taken from any agent whose code is not
      yet public that the team can see. Test for identical normalised
      functions and shared long prompt paragraphs, beyond what both inherit
      from public code. That covers:
      - the team's versions on other hotkeys until their release;
      - the X-family and frozen S/M development sources;
      - the team's other forks.
   3. **Substantive reachable change.** Classify every change against the
      source, as in rule 4:
      - renames, reordering, formatting, model and configuration changes do
        not count;
      - new or changed logic reachable from `agent_main` counts, and each
        such change needs an execution trace;
      - added code that never runs fails the check.
   4. **Static anti-cheating checks.** These cover task, race and validator
      identity (rule 6), hard-coded answers or task-specific data, and the
      security rules of the official code requirements: no network, file or
      process access outside the agent contract, no `exec`/`eval`/builtin
      `compile`, and no encoding or packing.

   **Measured and recorded** (not binding):
   - **Reachable-only measurement.** Extend the build check so that
     similarity is computed on code reachable from `agent_main`, as ORO
     compares. This is work for the fork session.
   - **Structural metrics.** Structural Jaccard, containment in both
     directions, prompt word-shingle Jaccard and identical functions, against
     the source, every other public agent the team can obtain and every team
     agent.
   - **Calibration table.** Keep it in `notes/fork-similarity-calibration/`
     and add every new public pair and every team attempt with its outcome.

   Passing these checks does not guarantee acceptance, because ORO does not
   publish its detector.
4. **What counts as strengthening.**
   - **Counts:** new or changed decision logic that runs in real episodes, for
     example order-time procedure handling, decline discipline, source-owned
     backstops, search strategy or scoring. Record each change with a trace
     that shows it executing.
   - **Never counts:** renaming, reordering, comment or formatting churn,
     model-only or configuration-only changes, unreachable or padding code,
     encoding or compression.
5. **Size and form.** The size limit comes first, and every change is planned
   against it: strict UTF-8 below 900,000 bytes, under the official 1 MB.
   Measure after each change. Removing weak paths is the preferred way to make
   room. Keep the `agent_main` entrypoint, with no `exec`/`eval` packing and no
   compression or encoding.
6. **No task, race or validator identity.** Scan the fork for task ids, goal
   texts used as keys, race or suite numbers and validator identities, and
   remove any before submission (ban risk).
7. **Inference.** The fork may keep its **source's own model configuration**,
   including its models and reasoning settings. The team's "Inference cost
   policy" does not apply to forks. Requests still go through ORO's inference
   proxy, so every model must be on ORO's current allowlist, and the projected
   run cost must stay within the official per-run caps.
8. **No paid evaluation required.** The user does not require a paid
   evaluation for this track. The author may test offline. A paid run happens
   only on the user's instruction.
9. **Our agents' strengths may be used, re-implemented in the fork.** The
   fork may take any strength of the six candidates, for example order-time
   procedure handling, source-owned budget and requirement backstops, decline
   discipline, payable and stock checks, and real-output shape handling.
   - Re-implement each strength in the fork's own structure and wording.
     Never copy code, functions or prompt paragraphs from the six. ORO treats
     each hotkey, even on one coldkey, as a separate miner. It rejects
     unpublished code or prompts taken from another miner, and it compares
     submissions across hotkeys, so a copy could reject the fork or a later
     submission of our own agents.
   - Before submission, check the fork against every current and submitted
     version of the six. There must be no identical normalised function and
     no shared long text or prompt paragraph. Record the structural values.
10. **Isolation.**
    - Develop each fork in its own numbered directory, `forks/fork_1/`,
      `forks/fork_2/` and so on, with a README for provenance, the selection
      analysis, the strength and weakness decisions, changes, measurements
      and test results. Versions are kept there as `agent_v0.py`,
      `agent_v1.py`, ...; see "Version directories for forks and X agents".
    - Never copy fork code or prompts into the six candidates.
    - The wallet and hotkey of each fork submission are chosen after the
      checks of "Submission wallet and hotkey: check, then recommend".
    - **The forks must differ from each other.** Prefer different public
      sources. A fork's own code is unpublished until its release, so
      binding check 2 of rule 3 applies between forks. Code the team adds to
      one fork is never copied into another fork or into an X agent;
      re-implement it instead. Record the forks' structural metrics as
      well. ORO compares every hotkey as a separate
      miner, so the official "meaningfully different logic" condition
      applies between forks too.
11. **Submission.** When the author decides to submit, these steps follow in
   order:
   1. The author proposes a wallet and hotkey. The submitting session runs
      the checks of "Submission wallet and hotkey: check, then recommend" and
      records its recommendation. The author decides.
   2. A new hotkey is first created and registered on subnet 15 by the user,
      with OpenRouter connected (`oro inference connect`, `set-default`). For
      every hotkey, check that OpenRouter is still connected and set as the
      default provider (`oro inference status`). The CLI refuses to submit
      without a connected provider.
   3. Check that the hotkey can submit: its cooldown has ended and the
      authenticated agent listing reports `can_submit`.
   4. The exact bytes are staged with asserting hash, size and identity checks.
   5. The fork is submitted on the chosen hotkey, under its own agent name.
   6. The receipt is recorded in a new ledger under `notes/submissions/`.

   Never store keys or wallet secrets.

## X-family focus and child agents (user, December 8, 2026)

**Ended by D39 and D40 (December 10, 2026):** the X lines stop; see "Decisions D39-D43".
This section stays as history.

The user chose to concentrate the team's own development on the X family.

**Basis.** Every agent runs every task of a race. No race in the 232 indexed
races was made of one task type, and races may now mix several worlds. The
S/M split by task type therefore had no scoring basis. In real-output paid
runs, X0 was the only engine that completed tasks.

1. **S and M are frozen.** S0, S1, M0 and M1 receive no further development,
   builds, reviews or gates. Their sources, artifacts, baselines and records
   stay unchanged as history. Their strengths may be carried into X agents,
   re-implemented in each X agent's own structure, never copied.
2. **Update the X family.**
   - X0, the dialogue and evidence orchestrator, keeps its observed-field
     dialogue direction.
   - X1, the compact transaction engine, takes the S strengths (decisive-proof
     economy and literal source precision). They fit its fixed policy and its
     size headroom.
3. **Child agents when strengths conflict.** When adding a strength to an X
   agent would cause any of these conflicts, create a child agent of the X
   family instead:
   - a control conflict (two mechanisms deciding the next action);
   - a fixed-policy conflict (a protected invariant or an opposite optional
     priority);
   - a size conflict (strict UTF-8 below 900,000 bytes).

   A child is a general agent that runs every task.

   To pass the duplicate checks, redesign the structural parts it shares with
   its parent and siblings. There must be no identical normalised function new
   in any pair, and no shared long text or prompt paragraph. Each child takes
   the next number (X2, X3, ...) and a new identity.
4. **R19 creates one child: X2.** It carries the M strengths: multi-item joint
   basket optimisation (a frontier with its own work bound), ordered fallback
   tiers, and seller and voucher joint constraints.
   - **Not X0:** its headroom is about 149 KB, against the re-implemented
     frontier and the R19 packages, and the frontier would compete with the
     planner over basket selection.
   - **Not X1:** it would break X1's protected invariant of at most four
     independently checked choices.

   More children may be added when a later strength meets the same
   conflicts.

   D15 (December 9, 2026) stopped X2 for this cycle, and D25 the same day
   resumed it with the distinctness design; see "Decisions D18-D36".
5. **Hotkeys.** Withdrawn on December 9, 2026: the rules assign no wallet or
   hotkey to an X agent. See "Submission wallet and hotkey: check, then
   recommend".
6. **Similarity scope.** The early-detection pre-check and the similarity gate
   cover all pairs among the active X-family candidates: X0-X1, X0-X2 and
   X1-X2 in R19, and more as children are added. They also cover each active
   candidate against every fork. Before any submission, the checks of
   "Submission wallet and hotkey: check, then recommend" also compare the
   candidate with every version on the other hotkeys of the chosen coldkey. The frozen S and M files leave the pair set. This replaces
   "all 15 pairs" in the standing instruction, as the user decided.

## Standing build instructions narrowed for X0 (user, December 9, 2026)

R19 decision D8, after the
[over-restriction analysis](notes/r19-overrestriction-analysis/README.md):
for **X0 only**, "Keep the current strengths" no longer forbids relaxing the
shape-level checks of the analysis's class B (a value inside its own quote,
the clause-ledger refusal and latch, overriding `requirements_complete:false`,
prose around the JSON object, an unknown attribute blocking). Zero wrong
orders and declines, the membership proof, the engine's attribute judgement
against the model, the repeated-read refusal, the message reserves and every
other source-owned backstop stay. Decision D10: the paid judgement runs on
the 30 public goals, once, when nothing before it still has to be repeated.
D13 narrows "zero wrong orders" further for X0; see "Decisions D13-D17".
D20 then replaces X0's decision rule; see "Decisions D18-D36".

## Final objective (user, December 9, 2026)

The objective is a **high score in the main race**. Qualifying (0.55) must be passed in every case, but it is a
gate, not the goal. Plans, acceptance criteria, analyses and paid evaluations rank work by its expected race score,
with qualifying as a must-pass condition. A change that helps qualifying but costs race performance is flagged as
such. Race performance covers process requirements, hidden needs, the best option and message limits.

## Standing development guidelines (user, December 9, 2026)

These bind every miner from December 9, 2026 on: the X family, the forks and
any later agent. Only the user can change them. Wesley relayed them in
[guideline-proposals-2026-12-09.md](notes/guideline-proposals-2026-12-09.md).

### Updates come from root causes, not from failed cases

- Failed episodes, paid-run failures, released feedback and traces are
  evidence. Use them to locate where in the agent's decision process each
  failure arose (reading the request, searching, judging evidence, choosing,
  dialogue, finishing) and to find the shared mechanism behind them. Check
  passed episodes for the same latent weakness.
- State the root cause and the general design change that removes it before
  any code changes. Never frame a plan, package, commit or report as "make
  these N tasks pass".
- Judge a change on the full task set and on store variants. Show that it does
  more than turn the analysed cases green.
- Rank root causes by their expected effect on the main-race score, the final
  objective, not by how many analysed cases they explain.
- Regression tests built from analysed cases may stay, as guards against the
  fault returning. They are never the acceptance target of a change.

### Plan every update across worlds and task formats

The user's December 19, 2026 instruction applies to every existing and future
miner family and fork, including corrective and follow-up updates. Each agent
must handle different worlds and formats within the same race. Start with
this requirement when looking for weaknesses and tracing dependencies.

1. **Map coverage before diagnosing failures.** Record the relevant variations
   on separate axes. Include single-world and mixed-world races, simple and
   complex worlds, homogeneous and mixed inventories, and changes in the mix
   or order of tasks. Distinguish what the store offers from what the shopper
   requests. Vary product types, units, packs, variants, attributes, linked
   items, request lines and quantities. Include different tool schemas,
   hidden or revised requirements, approvals, fees, budgets and ending duties.
   A single item can still require a complex procedure.
2. **Trace each weakness across those variations.** Compare failures with
   successes that use the same path. Where possible vary one factor at a
   time, then combine factors to expose interactions. Identify the first
   wrong decision, its evidence, the functions that produce and consume it,
   shared state, and downstream effects through recovery and termination.
   Distinguish a shared cause from similar symptoms with different causes.
   Record confounded factors and competing explanations.
3. **Choose scope by mechanism.** Explain which problems can be fixed together,
   which need independent trials and why. For each proposal identify the
   capabilities and formats at risk, the behavior to preserve and the
   smallest rollback. Base adaptation on observed evidence and the supplied
   contract. Keep mixed and unknown cases viable. Never key a fix to a race,
   world, task or product identifier.
4. **Show the evidence in every plan.** Link a coverage table or equivalent
   record of the tested combinations, baseline and trial outcomes, gains,
   losses and remaining gaps. Include representative single, mixed and
   complex cases, unfamiliar products or interfaces, and combinations that
   stress shared paths. When state can persist, compare isolated and
   interleaved runs for carryover. Report qualifying and main-race evidence
   separately. Identify untested formats, their risks and the next checks.
   Limit conclusions to the tested scope. An aggregate improvement cannot
   excuse a regression in an individual world or format.

### Trace functions and variables for every update

The user's December 22, 2026 instruction applies to every current and future
miner family and fork, including corrective, size-only and refactoring changes.
Do this review when diagnosing and planning, check it against the implementation
and repeat it on the actual build before freezing. Keep the evidence with the
version and link it from the plan and the build review.

1. Inventory the entire pinned source by module, class, base class, override,
   method, function and nested scope. Account for **every variable**, including
   constants, parameters and defaults, locals, temporaries, loop and exception
   targets, comprehension and closure bindings, global and nonlocal names,
   object fields, configuration, mapping keys and values crossing tool or model
   boundaries. Record source locations and binding scope. Distinguish identical
   names on different owners. Reuse an inventory only after verifying its source
   identity and covering all changes since it was produced.
2. For each variable record its origin, initial and missing values, type and
   meaning, owner, lifetime, readers, writers, transformations and final uses.
   Include aliases, shared mutable defaults, copies, indexed and in-place edits,
   deletions, resets and invalidation. Identify which paths can leave a value
   unset, stale, overwritten, misattributed or inconsistent with a related value.
   Follow indirect writes through helpers, callbacks and returned objects.
3. Join the variable records to callers, callees, actual method resolution,
   shared helpers and affected capabilities in both directions. Follow each
   changed or suspect value from input through decisions, retries, exceptions,
   rollback and termination, including every other consumer of shared state.
   Check reads before writes, updates within one step, same-size replacements,
   reordered events, repeated actions and carryover between tasks and stores.
   Check authorization before each external effect, verify product suitability
   before cart edits and checkout, and reconcile each result before proceeding.
4. Compare the inventory and affected paths on the baseline, isolated changes,
   combinations and final artifact. Confirm static hypotheses with controlled
   traces of intermediate values, actual arguments, effects, costs and outcomes.
   Include an adverse control, known successes and fresh cases across the world
   and task coverage matrix. Check caches against a fresh computation. Preserve
   disagreements and separate unobserved, ambiguous and dynamic paths from
   verified behavior. Counts of functions, tests or references alone do not
   establish coverage.
5. Record the first incorrect state transition, causal evidence, alternative
   explanations, coupled and independent repairs, preservation tests and the
   smallest rollback. List unresolved dependencies and untested formats. Do
   not declare the review complete with unaccounted variables or promote a
   change with an unresolved safety dependency, lost valid outcome or
   unexplained regression. Reopen the review whenever the candidate changes.
6. Reconcile the source inventory with the review records before approving
   the plan and again on the final build. Match old and new definitions and
   uses by scope and location, including renamed, moved and removed bindings
   after compaction. Account for nested fields and computed keys. Check units,
   valid ranges and revision boundaries where relevant, and distinguish missing,
   unknown, empty, zero and false. Link each affected path to the test that
   checks its intermediate values and effects. Resolve every unmatched entry.
   Absence from a trace cannot establish that a variable is unused.

### Test for regressions before finalizing every update plan (user, December 17, 2026)

Apply these checks to the [coverage and dependencies](#plan-every-update-across-worlds-and-task-formats)
identified in each plan, including follow-up plans.

1. Pin the working and frozen controls. Record the observed failure, its
   earliest demonstrated cause and a competing explanation. Trace the same
   path on successful cases. Identify the existing behavior to preserve.
2. Before choosing a design, map its callers and shared state. Include how
   it could weaken other functions, consume their time, contacts, steps or
   spend, or change the data they rely on. For each risk name a test and a
   condition that would rule the change out.
3. Use disposable trials to compare the unchanged control, each proposed
   change alone and interacting changes together on identical inputs.
   Include adverse cases, known wins and fresh cases designed independently
   of the fix. Check that the tests can detect an unsafe alternative. Keep
   the original test expectations and record failed experiments as well.
4. Report gains and losses separately by capability and by task. Check actual
   actions, customer instructions, item coverage, charges, resource limits
   and safe termination. Stop transcript reuse at the first changed model
   request. Separate observations, controlled branch results, end-to-end
   outcomes and unknowns. Follow the existing authorization rules for paid
   runs.
5. Finalize only the scope supported by those tests. Specify change order,
   size and originality checks, measurable acceptance gates and the smallest
   rollback for each change. An unexplained lost success, a new unauthorized
   action or a safety regression blocks that change even if the total score
   rises. Keep untested or failed ideas out of the selected build scope.
   Link the plan and reproducible evidence from the affected line's README.

### Submitted source explains nothing

- ORO publishes every agent's code a few days after submission. A submitted
  miner carries no text that tells competitors our design or our update
  direction:
  - no module header;
  - no class or function docstrings;
  - no comments that name lineage or sources, strengths or weaknesses, fixes,
    or what an update changed.
- Keep those explanations in the repository: READMEs, notes and commit
  messages.
- Prompt text sent to models is functional and stays. Word it as instructions
  to the model, never as a description of our strategy.
- Every build gate checks the artifact for docstrings and comments and fails on
  any. A bare string statement anywhere in the code counts as a docstring.
  Strip them mechanically and confirm that the AST is otherwise unchanged.
  The fork's `build_fork.py` (`explanatory_text`) is one implementation.
- Stripping removes text only. It never renames identifiers, minifies, encodes
  or packs code: ORO's code requirements reject lookalike or bulk-renamed
  meaningless identifiers and encoded code as integrity violations, with the
  full 18-hour cooldown. Under the fork rules, stripping is not a
  strengthening change (rule 4).
- **No identity strings.** The submitted artifact carries no identifier value
  or string that names our families, engines, versions, sources or forks.
  The X files on December 9, 2026 carry, for example,
  `BUILD_FAMILY = 'mixed_adaptive'`,
  `IMPLEMENTATION_ID = 'mixed_adaptive.orchestrator.v33'` (X1
  `...transaction_workflow.v22`, X2 `...joint_frontier.v5`) and family keys
  such as `'single_precision'` and `'multi_optimizer'` in X0's settings
  table. The user added this rule on December 9, 2026.
  - A label the code never uses is removed. A value the code uses is replaced
    by the plain value or a neutral name, changed in that place only; this is
    not a bulk rename.
  - The rule covers every string in the artifact: prompt text and the log,
    error and diagnostic text the agent emits included. Prompt text also
    follows the prompt rule above.
  - Identity lives outside the artifact: in `miners/registry.json`, the
    submission ledger and the README, bound by SHA-256. A source may keep its
    identity constants when the build strips them. Then every check that
    compares a source with its artifact compares after the same strip, and
    every check that reads an identity reads the build record.
  - Each build keeps a list of the team's identity strings: family names,
    implementation ids, version tags, engine names, and source, fork and
    agent names. The gate matches the list against the artifact's string
    values and identifiers, as whole strings, and fails on any match that
    is not a declared collision.
  - **Declared collisions (decision D17).**
    - Some identity strings are also ordinary words that the code uses for
      their meaning: `free`, `mind`, `child`, `mixed` and `single`.
    - Each such word is declared in the build's identity list
      (`release/identity-list.json`, `collisions`), with its reason and the
      kind of match it covers.
    - The gate accepts only declared collisions. It reports every accepted
      match per build and fails on any undeclared match.
    - A declared collision is never renamed: that would change behaviour,
      and bulk renaming is forbidden anyway.
    - A declaration covers the word only where it carries its ordinary
      meaning. A use as a family, agent or source name, such as the prompt
      heading "Mixed v2 runtime protocol", is an identity string and must
      not be submitted. The release record lists every accepted match so
      that this can be checked.
- Code already submitted with such text cannot be withdrawn. Later versions
  must not carry it. Two such versions become public on 2026-12-14:
  - fork R4.6 `cruz` v1 has a design header and docstrings;
  - X0 v33 `find_goods` has a module header, 182 docstrings and 407
    comments.
- State on December 9, 2026: the fork gate applies the check. The X-family
  build gates do not yet. The X files still carry docstrings and comments:
  - X0 `miners/03_mixed_adaptive/agent.py`: 182 docstrings, 407 comments;
  - X1 `implementations/mixed_adaptive/alternate.py`: 93 docstrings, 232
    comments;
  - X2 `implementations/mixed_adaptive/x2.py`: 127 docstrings, 91 comments.

  The next X-family build adds the check to its gate before any further
  submission.

## Submission wallet and hotkey: check, then recommend (user, December 9, 2026)

The rules assign no wallet or hotkey to any agent. The hotkey maps of
December 8 and 9, 2026 are withdrawn: forks on `hot0`-`hot2` and emerald
`hot1`, X agents from `hot3`. They remain in the dated workflow entries as
history. Whoever decides a submission also decides its wallet and hotkey:
the user, or the fork's author on the fork track.

Once a wallet and hotkey are proposed, the submitting session runs the checks
below and gives a recommendation before the upload. The recommendation is
advice; the decision stays with whoever decides the submission. A **line** is
one agent and its successive versions: an X agent, an X child, or one fork.

**Basis.**
- ORO's [code requirements](https://oroagents.com/docs/miners/code-requirements):
  - every hotkey is a separate miner, including hotkeys on the same coldkey;
  - submitting the same agent from multiple hotkeys is flagged;
  - a hotkey's own earlier versions are never compared;
  - a discarded agent counts for nothing;
  - unpublished code shared by several miners is still unpublished.
- ORO publishes no threshold. It returns no violation detail on an
  anti-cheating rejection.
- The user's understanding (December 9, 2026): ORO applies an especially
  strict duplicate check within one coldkey, to stop one owner from running
  several miners of the same line. The checks therefore start with the
  proposed coldkey.

**Checks, in order.** Run them on the exact bytes to be uploaded, the release
artifact.
1. **Coldkey inventory.** List every hotkey of the proposed wallet's coldkey,
   from the local wallet names and public addresses and the authenticated
   agent listing. For each hotkey record:
   - its submitted versions: agent name, version, line and source, state,
     `code_available_at`, and the SHA-256 where the team holds the bytes;
   - its rejected attempts, which created no version and count for nothing;
   - registration, cooldown, `can_submit` and the inference provider state.

   Never read or record keys or wallet secrets.
2. **Submission form per hotkey.** Compare the candidate with what each other
   hotkey of the same coldkey carries:
   - line and source: the same fork source, or the same X agent, its parent
     or its child;
   - agent name;
   - reachable code structure, prompts and model configuration.
3. **Duplicate measurements within the coldkey.** Measure the candidate
   against every version on the other hotkeys of the same coldkey, beyond
   what both inherit from public code, on reachable code where the tool
   supports it, and record the values:
   - structural Jaccard, and containment in both directions;
   - identical normalised functions;
   - prompt word-shingle Jaccard and shared long prompt paragraphs.
4. **The proposed hotkey's own history.** Record which line its earlier
   versions belong to. A new version of the same line on the same hotkey is
   never compared with them.
5. **Outside the coldkey.** The checks that already bind still apply. ORO
   compares every miner, so they do not depend on the wallet:
   - the fork track's binding originality checks;
   - the X-family similarity scope;
   - comparison with the team's other coldkeys and with public agents.

**Recommendation.** Record one of these, with the evidence each judgement
rests on. ORO's thresholds are unknown, so no measurement guarantees
acceptance.
- **Recommended.** The line is not active on another hotkey of the coldkey.
  The candidate shares no identical normalised function and no long prompt
  paragraph with another hotkey's version, beyond public code.
- **Recommended with cautions.** List the cautions, for example high
  structural values without identical functions.
- **Not recommended.** The same line or a near copy is on another hotkey of
  the coldkey, or functions or prompt paragraphs are shared. Name the remedy:
  - submit the candidate as the next version on the hotkey that already
    carries its line; or
  - change the code until it is genuinely different.

**Boundary.** A wallet, coldkey or hotkey is never recommended as a way
around a duplicate check. A candidate that is too close to an agent on another
hotkey is fixed in code, or submitted on that agent's own hotkey. Moving it to
another coldkey does not make it original, because ORO compares every miner.

**Records.** The submission ledger under `notes/submissions/` records:
- the proposed and the final wallet and hotkey;
- the coldkey inventory and the measurements;
- the recommendation, and whether it was followed.

The existing submission steps still apply: registration, the provider
connected and set as default, cooldown and `can_submit`, and staging with
asserted hash, size and identity.

## Decisions D13-D17 (user, December 9, 2026)

The user decided these after the R20 relaxation analysis and the release-gate
work. Wesley relayed them in
[guideline-proposals-2026-12-09-d13.md](notes/guideline-proposals-2026-12-09-d13.md)
and the [R19 remediation record](notes/six-candidate-r19-remediation.md).
D17 is recorded in the identity-string rule above.

Later decisions change part of this section; see "Decisions D18-D36":
- D20 replaces X0's decision rule and keeps D13's strength gate;
- D28 scopes that gate to normal operation;
- D14's variant-list clause becomes a ranking signal under D20's audit;
- D25 reverses D15.

- **D13, X0 only: zero wrong orders narrowed.**
  - "Keep the current strengths: zero wrong orders", in the standing build
    instructions and in "Standing build instructions narrowed for X0",
    narrows for X0 to two conditions:
    - zero orders that violate a stated or revealed requirement (attribute,
      membership, budget, stock or procedure);
    - zero wrong declines.
  - At the budget boundary, when complete evidence such as a full cheapest
    certificate is still missing, X0 buys the best code-verified candidate.
  - A "not the best option" outcome is measured, not forbidden.
  - **Reason:** ORO's scoring. A stop and a non-best order both score 0, and
    live qualifying showed that X0's requirement for complete evidence ended
    every episode in a stop.
- **D14, X0: attribute evidence decided by meaning.**
  - A value under a key named for the property counts.
  - A list of properties the product holds at once counts.
  - A list of selectable variants counts only when that variant is chosen.
  - A clause that no listing can evidence is asked once if the message budget
    allows. Otherwise it does not block.
  - Key spellings of one property merge.
- **Withdrawn as world-fitting:** a cheapest certificate based on the observed
  price order of search pages. The tool contract does not declare that order,
  and race search is unsorted.
- **D15: X2 stops for this cycle.** Reversed by D25 on December 9, 2026:
  X2 resumed with the distinctness design.
  - X1 already stopped for this cycle under R19 decision D9, recorded in the
    remediation record.
  - With X2 resumed, the X0-X2 pair is back in the similarity scope, under
    D25's distinctness gates. X1's pairs wait until X1 resumes. Every active
    X agent is still compared with every fork and with the versions on other
    hotkeys of the chosen coldkey.
- **D16, X family: only the real size limit binds.**
  - R19's allocations, such as X0's 60 KB of growth, were planning aids and
    must not over-restrict a change. The checkpoint's allocation check stays
    report-only.
  - Binding:
    - the submitted release artifact stays under ORO's 1,000,000 bytes;
    - the source stays under the builder's 900,000-byte preflight and the
      checkpoint's hard cap, so the internal build runs.
  - The fork track's own size rule (rule 5, below 900,000 bytes) is
    unchanged.
- **D17: declared collisions in the identity list.** See the "No identity
  strings" bullet of the standing development guidelines.

## Version directories for forks and X agents (user, December 9, 2026)

Every fork and every X agent keeps its versions in one directory of its own,
so that later updates and development never confuse lines or versions. A
**line** is one agent and its successive versions.

**Directories.**
- **Forks:** `forks/fork_1/`, `forks/fork_2/`, ..., numbered in the order
  the forks are created.
  - `forks/fork_1/` is the VENUS fork, until now `forks/venus/`.
  - A new fork takes the next number.
  - A fork directory also holds its working source, build tool, analysis and
    evaluations.
- **X agents:** `xfamily/X0/`, `xfamily/X2/`, ..., one per X agent.
  - X1 gets its directory when it resumes.
  - A later child gets its own directory, under its own number.
- Directory names and version numbers are repository names only. They never
  enter an artifact (see "No identity strings").

**README.md in every directory.** It names, at the top:
- **For a fork:** which miner it forks:
  - the source agent's name and version UUID;
  - the source's SHA-256 and byte count;
  - the release observation;
  - the path of the unmodified original under `winners/`.
- **For an X agent:** which X agent it is, its role, and its parent where it
  is a child.
- **The working source:** where the line's working source lives.
- **Former paths:** any former directory, such as `forks/venus/`.

It then keeps a version table, one row per version:
- the version number and the completion date;
- the build commit and the line's internal identity, where it has one;
- the bytes and the SHA-256;
- the gate record and the paid evaluations;
- every submission: the wallet and hotkey chosen at the time, agent name,
  version UUID, outcome and ledger;
- the status: submitted, accepted, rejected, not submitted or superseded.

Earlier builds that have no version file are listed in a history section,
with their commits and records.

**Version files.**
- **Naming.** `agent_v0.py`, `agent_v1.py`, ... Each file holds the
  deliverable of one completed version: the exact bytes that were submitted,
  or, for a version not yet submitted, the artifact that passed its gates. For
  an X agent that is the release artifact.
- **Record.** Each version file has a record `agent_vN.json` with:
  - the build commit;
  - the source path and SHA-256 where the source differs;
  - the artifact's bytes and SHA-256;
  - the gate results;
  - the submissions and paid evaluations, by path.
- **When a version is complete.** Its build has passed its gates and its
  bytes are frozen as a candidate, for submission or for a paid evaluation.
  Each completed version takes the next number. Numbers are never skipped or
  reused.
- **Version 0.**
  - It is the line's latest submitted version when the directory is created.
  - For a line never submitted, it is the line's latest completed version.
  - Earlier versions stay in Git and in the README's history section.
- **Immutability.** A version file and its record are never edited after
  they are created. A fix makes the next version.

**Use.**
- A submission stages a version file by hash. The ledger names the file and
  the version number.
- Paid evaluations, similarity checks and the wallet and hotkey checks
  measure version files.
- The X agents' working sources and build pipeline stay where the gates and
  tests read them: `implementations/`, `miners/`, `release_x.py` and the R19
  checkpoint. Moving them would break the protected gates. Any move is a
  separate, planned change.
- **Confirmed by the user (December 9, 2026).** The user confirmed these
  points, all proposed in the briefing:
  - the `xfamily/` parent directory;
  - the version-0 rule;
  - the X working sources staying in place;
  - the version mapping.

  Staging a submission from the version file settles release-gate decision
  5: an X submission stages `xfamily/<agent>/agent_vN.py`, not
  `release/<slot>/agent.py` and not the `miners/` file.

**Reorganisation.** Wesley moves the existing lines into this layout one
line at a time. Each line moves when the version he is building for it
completes. Nothing moves under a running build. The order and the per-line
steps are in the
[version-directory briefing](notes/wesley-version-directories-briefing-2026-12-09.md).

## Run cost and key refusals (user, December 10, 2026)

These bind every line: the X agents, the forks and any later agent. They
follow Kevin's
[analysis of public validator 77916de](notes/public-validator-77916de-impact-2026-12-10.md)
and decision D33.

**Basis.**
- **The caps.** The official per-run caps are $2 for qualifying and $5 for
  the race, enforced on a scoped run key.
- **What counts.** Since validator `77916de`, the validator sums the run
  key's spend, the agent's calls and its own simulated-shopper calls alike,
  against the key's remaining limit.
- **The cutoff.** With `COST_CUTOFF_MODE=on`, the run stops at the cap and
  every episode still running scores 0. The default is `shadow`, which only
  logs when the cutoff would have fired.
- **"Can only afford".** The validator does not treat a 402 "can only
  afford" refusal as a spent key: it refuses only that call's `max_tokens`.

**Rules.**
1. **Run cost at most 80% of the cap (D33).** A run's key total, the agent's
   calls and the validator's calls together, stays at or below 80% of the
   cap: $1.60 for 30 qualifying tasks, and 80% of $5 over the race's tasks.
   - **Forks (the user, December 14, 2026):** a fork's run total stays at or
     below the cap itself, not 80% of it. The user allowed "a ceiling up to
     what the validator's actual evaluation permits" (translated). The
     projection before a submission is still recorded.
   - **X agents:** the sealed practice-world run measures the key total
     (`key_usage_delta_usd`). A line is proposed for submission only when it
     meets this as well as D30.
   - **Forks:** fork rule 8 requires no paid evaluation. Before a submission
     the author checks a projection instead: the agent's cost from the fork's
     own evaluations, plus the validator's share. A paid run happens only on
     the user's instruction.
2. **Projections include the validator's share.** Our paid harness bills
   only the agent's calls. Every cost projection compared with the cap adds
   the validator's share.
   - Until a sealed run measures that share, use a conservative estimate. The
     X agents use $0.0067 per task.
   - Calibrate it from the first sealed run, which reports the agent's part
     separately from the key total.
3. **Spend guards: one ceiling per episode that holds for any task mix.**
   The user confirmed this reading on December 10, 2026, after the fork
   session's question in
   [kevin-rule3-spend-guard-briefing-2026-12-10.md](forks/kevin-rule3-spend-guard-briefing-2026-12-10.md).
   - **The ceiling.** Every episode gets the same ceiling, computed as
     `(0.8 × cap − share × n) / n` for a run of `n` tasks.
     - An agent cannot tell qualifying from the race, so it takes the smaller
       of the two: qualifying is $2 over 30 tasks, the race $5 over 90.
     - With the conservative share of $0.0067 per task, the ceiling is
       **$0.0377**.
     - When a sealed run calibrates the share, the ceiling moves with it.
   - **Forks (the user, December 14, 2026):** the ceiling is
     `(1.0 × cap − share × n) / n`, **$0.0489** with the share of $0.0067.
     - The other clauses of this rule stand: every episode gets the same
       ceiling, nothing is borrowed between episodes, and each call is
       checked before it is made.
     - An episode may hold its heavy-model calls to a lower line, such as
       fork_2's $0.0377. That is an allocation inside the episode.
     - With no 80% margin left, the worst case of a run equals the cap. The
       guard's check before each call is the only bound, and the last call
       may carry an episode over the ceiling by no more than that call's own
       estimate.
     - The X agents keep 0.8 until the user extends this.
   - **Any task mix.** The ceiling keeps rule 1 for every task mix, including
     the worst case in which every task spends its full ceiling.
     - A guard that gives some tasks more than others is not allowed, whether
       by size, item count or step count. Episodes cannot see each other, so
       what one task gets more cannot be taken from another, and the run
       total would then depend on the task mix.
     - A guard bounded only by the hard cap does not meet rule 1 for every
       mix, so it does not meet this rule either.
   - **No borrowing.** An episode that spends less leaves nothing to others.
     Within its own episode the agent allocates the ceiling as it chooses,
     for example across the items of a basket. Large tasks fit by spending
     less per step, not by taking a larger share.
   - **Checks.** Before each model call the guard adds that call's expected
     cost, or its `max_tokens` bound, so the last call cannot carry the
     episode over the ceiling. Where a response reports `usage.cost`, the
     guard also checks actual cost.
   - **Transition.** A line whose guard does not meet this applies it in its
     next version.
4. **Key refusals are read as the validator reads them.**
   - Only these are definitive:
     - 403 "key limit exceeded";
     - 402 "insufficient credits" or "requires more credits" without "can
       only afford".
   - A "can only afford" refusal gets one retry with a smaller `max_tokens`,
     or the call is skipped if it is optional.
   - Any other 402, such as the in-flight reservation 402, is transient.
   - A line that does not yet follow this rule applies it in its next
     version.

## Decisions D18-D36 (user, December 9-10, 2026)

The user decided these during the R20 work. Wesley recorded them in the
[R19 remediation record](notes/six-candidate-r19-remediation.md), sections
29-62, and proposed wording for several of them in
[guideline-proposals-2026-12-09-d13.md](notes/guideline-proposals-2026-12-09-d13.md).
D33 is recorded in "Run cost and key refusals" above.

**Evidence and data.**
- **D18, X0: membership by the store category.**
  - Membership is decided by the store's category, with the category field
    located generically in each world.
  - It was adopted on December 9 after the three category checks agreed on
    two independent worlds: released race 47 and ORO's practice world.
  - The practice answers were read once for this check, so the practice world
    is not independent evidence for category membership. It stays
    independent for everything else.
- **D19: harvesting.**
  - Broad qualifying harvesting stops. Only listings that our engines order
    and that are still unjudged are harvested.
  - Released race episodes (race 48, then race 49) are harvested across the
    ranking for root-cause analysis.
  - ORO's practice world is set up as an independent second world.
- **D23: acceptance on sealed data.** Acceptance uses sealed data that the
  team did not write, with a target of at least 0.70. The data are ORO's
  practice world, at about $2 per engine, and released race episodes.
- **D31: a shared held-out structural corpus.**
  - An agent that neither builds nor reviews builds and freezes it, along the
    axes the reviews exposed: contracts and roles, record shapes, category
    labelling, money sentences, request logic and wording, procedures,
    baskets.
  - It is stored outside the repository, with its hashes committed.
  - X0 and X2 use it as a common no-regression gate. Builders see per-axis
    counts, never the worlds.
- **D34: D31 kept strict.**
  - Builders receive per-axis and per-feature counts and verdicts, never
    worlds or their mechanisms.
  - A corpus regression that the builder's own held-out set does not
    reproduce goes to the independent verification review (D30). The
    reviewer builds its own probes in those feature areas, and its confirmed
    findings go to the builder.

**X0's decision rule.** This replaces the X0 strength wording of D8 and D13.
- **D20: the expected-score rule under audited hard vetoes, with a
  guaranteed finish.**
  - **Hard vetoes** are only conditions that make an order score 0 and that
    the listing itself evidences:
    - out of category;
    - a stated requirement contradicted by the listing's own key and value;
    - over budget;
    - wrong quantity or out of stock;
    - a due procedure duty not done.
  - **The veto audit.** A veto stays hard only if, on graded real output,
    the finishes it blocks are mostly ones that would have scored 0. Every
    other check ranks candidates and blocks none.
    - Under this audit, D14's clause "a list of selectable variants counts
      only when that variant is chosen" is a ranking signal, not a veto. On
      real labelled data it blocked 191 correct orders against 3 wrong ones.
    - D14's other clauses stand.
  - **The finish.** Never stop while a candidate that no veto excludes
    exists. Decline only when the vetoes exclude every candidate of the
    category, read to its end.
  - **The strength gate.** Zero requirement-violating orders and zero wrong
    declines.
- **D21: one controller.** X0 is rebuilt as a single plan-and-execute
  controller, with a code-only finish for baskets of any size.
- **D22: declared result order.** A result order that the world's contract
  declares is used only as a search stopping signal, never as a purchase
  condition. No global-optimality claim is made.
- **D24: the decline extension**, subject to sealed confirmation. At the
  reserve point X0 declines when all three hold:
  - the request allows "nothing found";
  - no read candidate fits on evidence;
  - no live candidate states every verifiable requested value.
- **D26: open clauses rank.**
  - An unowned request or reply clause ranks candidates; it never holds the
    purchase.
  - One targeted question is asked for an unowned reply condition when a
    message remains.
- **D27 and D36: conflicting money units.**
  - A price converts only on a basis stated within one currency.
  - **D36** adds: explicitly grounded denominations of one currency, such as
    "USD" and "US cents", convert by their defined factor without a stated
    basis. "$", "dollars" and bare "cents" stay ungrounded, as in the
    seventeenth-review rule.
  - Otherwise a listing priced in the conflicting unit is not bought.
  - A budget that cannot be verified never supports a decline or the D20
    finish, so the episode stops with no order and no decline.
  - X0 and X2 each implement this in their own code.
- **D28: total model outage.**
  - The strength gate applies to normal operation.
  - When every model call fails, the expected score governs, and the agent
    may finish on its code-only reading. A stop and a violating order both
    score 0.

**The X lines.**
- **D25: X2 resumes (reverses D15), with the distinctness design.**
  - X2 shares only the scoring policy with X0: the hard vetoes and D24.
  - It decides by its own decision-theoretic frontier with value-of-
    information stopping. It finds the category from the search contract and
    the result structure, and learns record grammars per tool shape.
  - No code is shared, and separate builders build the two lines.
  - **Distinctness gates:**
    - a duplicate check against X0's latest bytes in both directions;
    - structural Jaccard at most 0.02;
    - a logic-diversity report.
  - The decision named `hot5` for X2. Under "Submission wallet and hotkey:
    check, then recommend", that is a proposal for the checks.
- **D29: size.** Per-slot planning limits are report-only (D16). The
  binding source limit is the 900,000-byte preflight.
- **D32: test migration.**
  - After X0's sealed acceptance, a dedicated agent migrates the roughly
    2,600 expectation conflicts with the replaced controller, as recorded
    transforms.
  - Until then, detection compares each pre-check's failing set with the
    previous one.

**Acceptance and submission.**
- **D30: sealed acceptance and the submission criterion.**
  - After a line's build, a short verification review checks only the fixes
    and the no-regression gates on held-out worlds.
  - Then each engine gets one sealed run in ORO's practice world (D23).
  - A line is proposed for submission when its sealed score is at least 0.70
    and it shows no requirement-violating order of class (a) or (b), that is
    from reading or evidence errors. D33 adds the cost condition.
  - The decision named X0 on `hot3` and X2 on `hot5`, after the wallet and
    hotkey checks. Under the hotkey rule, these are proposals for those
    checks. The user decides each submission.
- **D35: converge to the sealed run.** After a line's verification review,
  and for X0 v38 the veto audit of its new category vetoes:
  - only findings of class (a) or (b) are fixed before the sealed run:
    requirement-violating orders from reading or evidence errors, and wrong
    declines;
  - stops and other lost finishes go to the next round, with their causes
    recorded;
  - the sealed run follows at once, once per engine, and D30 with D33
    decides whether the line is proposed for submission.

  The same rule applies to X2.

## Decisions D39-D43 (user, December 10, 2026)

- **Sources.**
  - D39 came from the user's instruction "Stop the X2 updates" (translated) (R19 remediation record, section 79).
  - D40-D43 came from the user's decision on Kevin's
    [update-ceiling evaluation](notes/x-family-and-fork1-update-ceiling-2026-12-10.md): "Decided as recommended" (translated)
    (U1-U4).
- **Records.** Both are in the [R19 remediation record](notes/six-candidate-r19-remediation.md), sections 79
  and 80.

- **D39: X2 development stops.**
  - The v14 builder was stopped before it wrote anything.
  - X2's last version file is `xfamily/X2/agent_v2.py`, and D38's further sealed run is not used.
- **D40: X0 is retired, and the X-family focus of December 8 ends.**
  - **No further builds of X0.**
  - **The terminal test was decided at its first stage, the D37 real-output check** (R19 record, section 78).
    - X0 v2 (v40) had 2 correct out of 10, with 4 wrong declines and 2 wrong orders. That fails D30's zero target on
      development data.
    - The exact 95% upper bound for 2 of 10 is 0.56. A true rate of 0.70 gives 2 or fewer correct out of 10 with
      probability 0.0016.
    - So the sealed run cannot plausibly reach the 0.70 acceptance level, and the further sealed run that D37 granted
      is not spent.
  - **What stays.**
    - The sources, version files, records and gates stay as history.
    - The submitted X0 v0 (`find_goods`, ridge/`hot3`) stays as it is.
  - Resuming either X line needs a new user decision.
- **D41: fork_1 v8 races before any further fork_1 development.**
  - `forks/fork_1/agent_v8.py` (`165c112e…`) is proposed as the next `cruz` version on emerald/`hot1`. This is
    subject to "Submission wallet and hotkey: check, then recommend", and the user decides the upload.
  - No v9 is built before v8's first race score. Then:

    | v8's race raw score | Action |
    |---|---|
    | at least 0.17 | Continue on the open causes, re-implementing what fork_2 solves first. |
    | 0.12 to 0.17 | At most one more cycle, only on a cause already solved and measured in fork_2. |
    | below 0.12 | fork_1 freezes, and its hotkey goes to the next best candidate. |
- **D42: development effort concentrates on fork_2.**
- **D43: the X lines' assets become shared gates for the forks.**
  - The assets:
    - the veto audit (D20's method);
    - the sealed practice-world run (D23, with its runner and sealed policy), ended by D44;
    - the held-out interface set;
    - the real-output check (D37).
  - Each fork line states in its plan how it applies them.
  - Paid runs still need the user's instruction.

## Decision D44 (user, December 11, 2026)

- **Source.** Kevin's session asked whether ORO's practice-world tasks may be opened to explain the race's
  process-miss root cause (fork_2, [agent_v2 plan](forks/fork_2/update-plan-agent-v2-2026-12-11.md)). The user chose
  "Open all" (translated) at about 01:25 UTC.
- **Why it was asked.** Race request texts are not public. The practice world, made by the same generator, is the
  only data that holds request texts together with each task's held-back requirements and accepted listings. It is
  needed to explain why a property is held back and how a request signals it.
- **D44: the practice world's 30 tasks become analysis data.**
  - All 30 tasks may be read: request texts, held-back requirements, situations and answer sets.
  - The practice world's world code may be read as text. It is never executed.
  - D43's sealed practice-world gate ends. No sealed practice-world run measures any line from now on, and D23's
    sealed policy no longer applies to it.
- **Limits that stay.**
  - Nothing from the world code or the tasks is copied into an agent, and the grader is not reimplemented.
  - Changes built from what it shows must be general, judged on the whole task set and on store variants.
  - The pack is fetched only from ORO's public repository, checked against its LFS pointer, and kept outside the
    repository.
