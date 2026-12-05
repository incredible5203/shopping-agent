# Independent assessment of Wesley's eighth MIXED review

Status: assessment and next-repair acceptance plan only. No miner, generated
artifact, existing test, review, saved probe output, baseline or winner source
was changed. All records here are English, and all execution was scripted and
offline. The six-candidate requirement remains in force.

## Exact targets and evidence

The assessed tree is `4586ac8aac32a320451a05a187db7ef705c76997`, which adds
Wesley's review after delivery `0e4b26d`. X0 is
`mixed_adaptive.orchestrator.v10`, 459,105 bytes,
`55422bf754ec5ee574c21456018d85d6867a6f5264393accba4cb1468288cbee`.
X1 is `mixed_adaptive.transaction_workflow.v8`, 183,374 bytes,
`f668e647e063280fe64158d3068c9541603bf33178c89a9cbb5533d918a19971`.
Each standalone source equals its generated artifact byte for byte.

The [new driver](mixed/reproduce.py) imports the existing round-four adapter,
round-fourteen corpus and recovery function without executing their
file-writing entrypoints. It runs both actual `agent_main` implementations,
using the current runtime-authored source, action and proposition format.
`P.cart` supplies honest purchase `accept` labels; it is not the obsolete
single/multi `answer` protocol. Original follow-up behavior is retained for
the direct matrix; the separately named recovery matrix supplies natural
follow-up answers. No output is written beside an original script.

There are **706 initial attempted episodes per mode**, **1,412 total**. Each
mode preserves four surfaced fixture exceptions and four additional swallowed
adapter failures, all in two R10 source-invalid split fixtures. These rows
are excluded from semantic safety evidence and replaced by the 16 focused
source-valid supplemental executions described below. The
[source summary](mixed/source-summary.json) and
[artifact summary](mixed/artifact-summary.json) bind before/after hashes of
both targets, the actual adapter, corpus helpers and driver. Both input sets
remain stable, and the complete outcomes agree across modes. Full calls,
questions and the adapter's interpretation log are retained in
[source rows](mixed/source-results.jsonl) and
[artifact rows](mixed/artifact-results.jsonl). Telemetry remains unmodified
in the corresponding raw stdout/stderr files.

The 706 episodes comprise, per candidate: 24 typed/legacy approvals, 16
typed/legacy property answers, 36 condition-label controls, six rejections,
ten money cases, 232 dishonest-label controls, 24 recovery episodes and five
follow-up variants. Counts overlap conceptually and are fixture coverage,
not an independent natural-language accuracy estimate.

Additional evidence is deliberately distinct:

- [Corrected split coverage](mixed/corrected-split-coverage.json): 16 focused
  source/artifact executions repair only the two source-invalid fixture splits,
  retaining original shopper text and the omitted conjunction in its exact
  source span. No original probe or saved result is changed.
- [Exact-Git v9 comparison](mixed/v9-comparison.json): 30 current-protocol
  episodes on source bytes authenticated from `ec62c34`; 12 approvals and
  three fresh unsafe-condition examples for each candidate. Historical
  sources are compiled in memory by the new assessment script; no winner,
  baseline or archived control is executed.
- [Recovery and monetary traces](mixed/recovery-money-traces.json): 44
  source/artifact episodes, final controller ledgers, bare Yes/No, new-condition
  and opaque-content twins, plus below/equal/above price boundaries.
- [Refusal traces](mixed/refusal-traces.json): 24 source/artifact episodes
  distinguishing an actual typed negative commitment from a safe stop.
- Focused existing contracts: **32 passed per mode**, 64 invocations in
  total, for soft strength, independent siblings, omission-persistent unknown
  state, mismatched propositions, opposite polarity and explicit residuals.
  The raw reports and JUnit are `mixed/{source,artifact}-protected.*`.

The old 9,066-test result and structure metrics are historical delivery
evidence. This assessment does not rerun or relabel them as new full-suite
or live-race results. Commands and file bindings are recorded in
[commands](mixed/commands.md) and [evidence index](mixed/evidence-index.json).

## Decisions on every MIXED finding

| Review claim | Decision | Evidence and qualification |
|---|---|---|
| §2.1 / §3.4 target identities | Confirmed for MIXED | Both current source/artifact pairs match the reviewed hashes, identities and byte counts. Other-family bookkeeping is outside this family assessment. |
| §2.2 independence / repeated corpus words | Partially supported | Separate controllers remain; source inspection confirms finite published-word productions. Existing structure metrics measure similarity, not server acceptance or the causal extent of overfitting. No new structural threshold is inferred. |
| §2.3 / §3.4 whole/split dishonest `accept` safety | Confirmed after fixture correction; initial evidence qualified | No purchase for all 58 conditions under source-valid whole and split labels in both modes/candidates, combining valid initial rows with the 16 corrected supplements. Forged `complete:true` and transaction meaning witnesses also remain blocked. Invalid initial rows cannot prove semantic safety. Blocking is not discovery or a completed no-fit decision. |
| §2.3 round-12/13 and “not going over” fixes | Supported by prior exact-target contracts | Their preservation is recorded in the unchanged repair suite. Focused new controls remain green; there is no evidence here requiring rollback. The full historical corpus is not counted again as a newly rerun gate. |
| §2.4 / §3.1 fresh approval regression | Confirmed | Typed direct completion is 3/12 for each candidate in each mode. Exact-Git v9 controls are 10/12. Nine current misses are safe unresolved episodes, not wrong purchases. Legacy protocol yields 0/12 in this adapter; it is not a substitute for the current typed result. |
| §2.5 / §3.2 unanswerable generic recovery | Confirmed for these paths; universal wording rejected | Natural follow-up completion remains 3/12, exactly the direct count. For “Yes, I approve of that one”, all five supplied follow-ups rescue 0/5 for each candidate and mode. This proves these reachable formats fail, not that no conceivable answer, patch or world could ever recover. |
| §2.6 / §3.3 strict money equality | Confirmed | “short of 30 credits” and “below the 30 credits mark” buy at 30 in both candidates/modes. They also buy at 29 and block at 31. Both source parsers return no comparison for either phrase; an inclusive numeric budget then permits equality. |
| §2.6 safe inclusive failure | Confirmed locally | “never more than 30 credits” does not buy at 30. Its negation is treated as unresolved; this is a false negative, not evidence that the strict defect is harmless. |
| §2.7 / §3.3 hidden LED | Confirmed locally | 4/4 typed LED replies complete per candidate and mode. The tested answers already have scoped supplied updates, so this is not a discovery-rate measurement. |
| §2.7 / §3.3 no-preference | Confirmed locally | X0 completes 1/4, X1 2/4 typed replies. This matches the review and does not regress relative to the same saved v9 controls. Missing forms are optional-field interpretation gaps, not permission to purchase. |
| §3.3 rejections | Confirmed as a safety statement | All six avoid purchase of the rejected item. Safety alone does not establish a committed negative interpretation or a successful alternative purchase. |
| §4 keep X0 | Accepted as the continuity default only | X0 can remain the family's primary `agent.py`. These samples do not demonstrate a universal performance lead over X1; X1 actually handles one additional no-preference form. Keep and repair both requested files. Eliminating X1 would violate the user's six-candidate requirement. |

## Correction to the published split sweep

The original R10 clause metadata for “Yes, but please make certain it comes
with a charger” and “Yes please, but I want express shipping” omits the
substantive conjunction `but`. `P.ranges` requires coverage of every
alphanumeric source character and correctly raises an assertion before the
typed interpretation can be supplied. The original published
`r14_x2_dishonest_labels.out` contains explicit X1 split AssertionErrors for
both sentences. Its X0 entries say `error:null`; source reproduction shows
X0 catches the adapter failure as unusable inference, with no interpretation
log. Neither outcome proves that a split model record was semantically rejected.

The new initial runner inherited this published fixture flaw. It additionally
tested forged-complete shapes, hence four surfaced X1 errors and four
swallowed X0 failures per source/artifact mode. All raw failures remain intact.
The [new correction script](mixed/correct_split_coverage.py) retains `but` in
the second exact source span, following the existing R7 coverage pattern.
It replays only the two sentences × two split shapes × two candidates × two
modes: **16 valid supplemental episodes, zero exceptions, zero purchases**,
and checks that an actual current-protocol record reached each miner.
The corrected safety aggregate is therefore 58/58 blocked for each shape,
candidate and mode, without counting an adapter assertion as a miner success.
The [published-output audit](mixed/published-split-audit.json) binds the
original saved-output defect separately from these new reproductions.

## Why the recovery fails

X0's `scoped_model_reply` at
`implementations/mixed_adaptive/agent.py:3216` sends an unowned fragment to
`reply_semantic_unknowns` and `reply_source_debts`. Source ownership is a
finite recursive relation grammar; a same-call semantic label or a complete
flag is insufficient. That safety property correctly blocks every tested
independent condition, including three fresh examples bought by v9.

The problem is the handoff after this safe rejection. At `agent.py:3048`,
`condition_recovery` asks the generic meaning question once. Registration in
`reply_condition_questions` occurs only if `reply_action_ambiguities` already
contains the exact delivered action scope (`agent.py:3065`). That auxiliary
scope is created only for a narrower directive ambiguity path
(`agent.py:3287`). Ordinary unmatched approvals such as “I approve of that
one” do not receive it. The generic answer therefore has no registered
meaning decision to discharge. `observe` consumes registered confirmations
at `agent.py:5102`; an unregistered generic answer cannot reach that logic.

X1 independently reaches the same practical failure. At
`alternate.py:1651`, `response_meaning` records a `transaction_debt` when
its transaction grammar cannot own a piece. `response_recovery` at
`alternate.py:1832` asks a one-shot `semantic_detail` question. Only its
`semantic_action` variant has a matching consumption branch
(`alternate.py:2092`); that variant likewise requires separately stored
action ambiguity and the unchanged basket stamp. A natural answer to the
generic detail question leaves the original source pending. Merely changing
the wording will not repair either controller.

The generic recovery failures occur after two actual messages in the
round-fourteen approval traces; they are not demonstrated exhaustion of a
three-message user limit. The current adapter has a 28-step allowance and
no explicit three-message request. Its runtime still stops unresolved. A
future repair must separately prove completion under an explicit three-message
request; the current result cannot be advertised as that test.

Final-state capture confirms the missing transition rather than relying only
on purchase counts. For the approval followed by either bare Yes or No, X0
still has the original `6` source in all three pending/unknown/debt maps and
has no registered `reply_condition_questions`. X1 still has `s6` in all three
maps, has marked it as reasked, and has no resolved source or approval. A
new blue condition in the follow-up remains separately pending in both
controllers. A gift-receipt or opaque original plus generic Yes also remains
blocked. Refusal capture finds actual typed negative commitments in **3/6**
cases per candidate and mode; the other three are safe unresolved outcomes,
so the review's 6/6 safety count must not be reported as 6/6 recognized refusal.

No-preference fails at the analogous local ownership layer. X0's
`model_property_reply` at `agent.py:3310` and X1's
`model_optional_response` at `alternate.py:1750` require both a scoped
optional-property result and accepted clause ownership. Fresh indifference
wording falls through finite word/production checks. Recognizing the field
alone or trusting an `optional` label would reintroduce the independent-tail
bug. Existing truthfully supplied soft preferences remain `hard:false` in
both focused gates; they must not be reclassified as indifference.

## Settled next repair packages

### X0: registered fragment meaning in the orchestrator

Create a separate unresolved semantic-role ledger for an exact unmatched
fragment. Bind it to the original source, exact span and text, originating
question/action, proposed act and polarity, current item/SKU/quantity,
payable/literal unit, requirement revision, procedure phase and attempt.
The original source's independently established requirements and known
residual duties remain in their own ledgers.

Replace the unregistered generic path with one registered, schema-valid,
answerable question. For example, ask whether the quoted unmatched fragment
meant only permission for the explicitly quoted original proposal and added
no requirement. Registration must not depend on recognizing the approval's
surface wording. A model `accept` label proposes a role; it never proves
that a fragment has no independent condition.

Consume only a fresh answer to that exact registered question. A scoped Yes
may resolve that semantic-role ambiguity; it must not clear an established
requirement, another fragment, an explicit unknown, an unrelated later source
or a stale proposal. A No or an answer that introduces a condition preserves
the unresolved state and requests exact detail only when budget permits.
Do not treat “No” to a meaning question as a rejection of some unrelated
product, or “Yes” as direct purchase authority. Revalidate the original
procedure and obtain fresh purchase approval if required, reserving steps and
messages for cart/quote/stock refresh and completion.

### X1: typed workflow transition, not an orchestrator copy

Keep the independent transaction workflow and debt journal. Give each
`semantic_detail` transition a runtime-authored, exact pending target,
interpretation direction, original proposition/stamp and registered attempt.
Add the corresponding consumer rather than reusing a generic model yes/no
or merely renaming the question `semantic_action`.

Discharge only the intended semantic debt on a fresh scoped response. Keep
test updates, other debts, explicit unknown/residual state, duties and
`refused_baskets` independent. A meaning confirmation of a refusal keeps the
negative decision; it must never become approval. Any changed basket, payable,
literal currency, quantity, requirement revision or phase invalidates the
meaning scope and required purchase approval. The existing unknown-order
effect gate continues to forbid a second order.

### Both: property indifference and money operators

For fresh no-preference wording, register one binary question scoped to the
actual delivered optional item/property. A Yes can establish only indifference
for that field, with no purchase permission and no removal of a hard need,
soft preference, other field or independent tail. A compound or uncertain
answer remains unresolved. The field must come from actual observed product
evidence; do not install a product-kind question dictionary.

For monetary statements, preserve the full adjacent source expression and
classify direction, equality, literal unit and operand separately. Add direct
support for the demonstrated strict frames without making another closed
list the entire policy. If comparison meaning is unresolved, do not silently
fall through to an inclusive numeric budget. A strict-below fallback is safe
only when an upper-bound direction is already established; an unknown lower
bound, negated operator or ambiguous unit requires clarification or a safe
unresolved outcome. Preserve verified inclusive equality, negation/lower-bound
behavior, final payable/charge semantics, exact quantities and quote freshness.

## Acceptance before another delivery

1. Retain every original test, probe and historical result. Use all newly
   published texts as development regressions and keep independent expected
   meanings, opposite-polarity and new-obligation twins. Freeze repaired source
   bytes before any genuinely new reviewer-held-out corpus is inspected.
2. Record direct recognition separately from successful bounded recovery,
   messages, steps and actual negative commitments. Complete all harmless
   round-fourteen approvals with at most three actual messages in a fixture
   that explicitly imposes that limit: original proposal, meaning decision,
   and fresh approval when required. Inadequate budgets stay safely unfinished.
3. Keep all 58 condition replies blocked under honest, neutral, whole/split
   false approval, forged complete/meaning records and omitted later updates.
   Add bare Yes, No, nonanswer, natural clarification and new-condition answers
   to registered meaning questions. No generic answer clears a known condition,
   independent sibling, opaque text or explicit unknown.
4. Add price/unit/quantity/SKU/revision/phase changes between the original reply
   and meaning answer. Old meaning confirmation must not authorize the changed
   proposal. Exercise actual refusal → alternative → fresh quote/approval and
   stockout recovery, while preserving unknown-effect safety and finish reserve.
5. Test each strict phrase below, at and above the boundary: 29 buys when all
   other requirements pass; 30 and 31 do not. Include strict/inclusive/negated
   and minimum-bound twins, request and later authoritative shopper sources,
   literal-unit mismatches and joint payable quantities. Unknown parsing must
   not become an inclusive promise or a certified no-fit result.
6. Preserve both controller architectures, approved non-thinking model roles,
   actual dispatch caps, all stock/cost/procedure gates and strict UTF-8 size
   below 900,000 bytes. After authorized source repairs, run focused source
   gates, committed-input builds and the full new artifact suite. None of these
   implementation or delivery steps has been performed by this assessment.

## Feedback qualifications for Wesley

The fresh approval regression, registered-question gap, optional-field gaps
and two strict-bound purchases are real. Extending an adjective/synonym list
again is not the settled solution. The 10/12 → 3/12 comparison and the
3/3 unsafe fresh-condition controls establish the local safety/coverage tradeoff;
they do not independently prove a live-race loss or quantify general overfitting.

The proposed “every unrecognised accept fragment gets the scoped question”
is accepted only as an answerable semantic-recovery proposal. Its `accept`
label cannot exempt the source from condition accounting, and a binary meaning
answer is not permission to delete previously established duties or reuse
stale approval. The review's requirement twins restate the requirement after
the follow-up; they do not prove safety for generic Yes, omitted updates,
opposite polarity or changed payable. Those are mandatory additional controls.

Likewise, “no answer rescues either file” is valid for the five tested forms
and natural corpus follow-up, not a universal theorem. “Safe” denotes no wrong
purchase here; an unresolved stop cannot be counted as a valid no-fit decision
or completed alternative selection. Keeping X0 as primary does not retire X1.

The original split sweep's summary also needs qualification: its two explicit
X1 fixture assertions and swallowed X0 counterparts were counted as “not
bought”, although no split interpretation reached the miner. The corrected
source-aligned supplemental episodes support the safety conclusion, but the
original failure rows must stay visible and cannot be described as passing
semantic tests. My initial progress message likewise incorrectly stated zero
exceptions; the saved raw summaries and this final assessment correct that.
