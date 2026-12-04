# Second six-candidate review: assessment and update plan

Status: assessment complete; implementation is pending. This is a review and
update plan, not a completed repair. The six miner sources and generated
candidates remain unchanged.

## Reviewed checkpoint and evidence

Wesley's review commit is `77844117512407fcfa671abd730d967c71f15c8b`.
It reviews delivery `5447b8e`, built from source/input checkpoint `85eba17`.
The current identities are the three primary v4 implementations and their three
independent v2 alternatives, still named `agent.py` and `agent_v1.py` per family.
[targets.json](wesley-six-candidate-r2-assessment/targets.json) binds all six
source/artifact hashes, the 145-file review payload and the reviewed Git tree.

| Family | Primary / alternative | Detailed findings and plan |
| --- | --- | --- |
| Single precision | S0 verification FSM / S1 obligation graph | [Single assessment](wesley-six-candidate-r2-assessment/single.md) |
| Multi optimizer | M0 constraint table / M1 basket frontier | [Multi assessment](wesley-six-candidate-r2-assessment/multi.md) |
| Mixed adaptive | X0 broad orchestrator / X1 transaction workflow | [Mixed assessment](wesley-six-candidate-r2-assessment/mixed.md) |

The original reviews, published probe scripts and their saved results remain
unchanged. Replays and independent controls are saved only in the new assessment
directory. A diagnostic process exiting successfully can demonstrate a wrong
purchase or a bounded unresolved episode; it is not a passing repair test.

The unchanged full artifact suite was rerun: **2669 passed in 166.94 seconds**,
zero failures, errors or skipped cases. See
[baseline-suite.xml](wesley-six-candidate-r2-assessment/baseline-suite.xml).
The new counterexamples expose gaps in those tests. Neither that count nor the
scripted natural-shopper corpus measures live extraction accuracy or race scores.

| Family | Published probe processes replayed | Additional source/artifact execution records |
| --- | ---: | ---: |
| Single | 44, covering 22 scripts at both targets | 68 |
| Multi | 32, plus 2 oracle processes using 120 seeds each | 84 |
| Mixed | 14 main probes plus 1 price debug probe | 40 |

The 192 additional records include paired source/artifact executions, not 192
distinct worlds or newly passing repair tests. Most probes call the real
`run_episode` controller directly under a scripted proxy; some mixed probes also
exercise state methods. They do not establish sandbox stdio, provider or live
shopper behavior merely because a review calls them `agent_main` tests.
The multi oracle's `OK-NONE` means no feasible basket, not an objective-free
successful purchase. Source/artifact behavior agrees within every paired corpus.

## Decisions that change the update plan

| Review claim or proposal | Independent decision |
| --- | --- |
| The last repair over-blocks ordinary replies in all six agents | **Confirmed in scope.** Politeness, represented property answers and ordinary rejection can become unrelated pending conditions. Fix the response lifecycle in every architecture. A refusal must reject its actual proposal, not cause that proposal to be offered again after an irrelevant withdrawal question. |
| The same backstop still misses actual conditions | **Confirmed.** Conditions omitted by the scripted interpreter can still be lost, including bare required clauses and conditional paraphrases. The response repair must address over-blocking and unsafe omission together. |
| Only approval/revision replies and a list of explicit cue words should create obligations | **Rejected as a general rule.** A property answer or declared nested shopper event can contain a new requirement. Independent mixed controls buy after `LED. Delivery this week is required.` when the model represents LED only. Keep source accounting on every authoritative shopper channel. |
| Every verbose example is harmless and its previous purchase proves correctness | **Partially supported.** `It must be LED.` can be a represented answer. `LED, but nothing too bright.` adds an unrepresented brightness condition; durability, urgency and an unspecified best option can also be substantive. A previous version buying does not establish that it should buy. |
| A currently satisfied condition need not remain an obligation | **Accept its current proof, reject deletion.** A new strict under-40 bound at a current total of 30 must still exclude a later total of 45. Stock proof binds the exact SKU, aggregate quantity and freshness. Represent the condition and retain its dependencies. |
| An empty decoded condition list or later fresh approval can clear a real condition | **Rejected in that scope.** Model flags are not shopper authority. A later generic Yes cannot withdraw an independent condition; actual scoped relaxation, source-backed representation or explicit withdrawal can settle only its own requirement. |
| Single NOT questions can produce the wrong purchase | **Confirmed with a qualification.** S0 can ask about the whole condition and store its answer on an atom. S1 already separates atom truth and NOT; its demonstrated failure concerns difficult wording and a conflicting full reply reduced to the wrong Boolean, not a broken NOT evaluator. Some scripts force an intent-level answer onto an explicitly atomic question, so the claim of an ideal truthful interpreter is too broad. Repair wording, proposition scope and contradictory-reply handling. |
| Initial under-N budgets allow equality in both multi implementations | **Confirmed.** Preserve strictness from the actual initial source as well as revisions, and distinguish `<` from `<=` at the final payable gate. |
| X1 applies negated withdrawals and contrastive replacements | **Confirmed safety blocker.** The independently reproduced paths buy the white lamp after instructions retaining black. Validate authority and polarity for every operation, not just equality replacement. |
| Product-level facts should automatically fill missing SKU fields | **Rejected without an actual shared-field guarantee.** A property being commonly shared is not evidence that it is invariant here. Accept affirmative grounded declarations, including unambiguous case-insensitive field binding; preserve variant overrides and missing-evidence uncertainty. |
| Cart-cost measurements should survive every cart change | **Partially supported.** Retain scoped measurement history and bounded progress, but distinguish comparison evidence from a current actionable quote. Reuse requires the actual validity contract and unchanged dependencies; cart removal cannot manufacture a price lock. |
| Sonnet pins stopping after two calls are defects | **Rejected.** Two actual Sonnet attempts is the standing cost policy. An explicit pin must not silently switch models or bypass that cap or unknown-billing suppression. |
| A decoded approval quote missing from the reply proves invented consent | **Rejected for the published literal-Yes case.** A fresh actual Yes to the exact approval action is independent authority. Independent actual-No and unsupported nonliteral replies remain blocked. Require source evidence for interpretations that depend on the model, not an unused quote when deterministic literal authority already suffices. |
| Capitalized single search queries or multi duty quotes should be accepted by weakening quote checks | **Rejected as demonstrated.** The single fixture also changes verbatim source quotes; corrected actual quotes allow a lowercase search. The multi duty quote is absent from the source with the claimed spelling. Preserve source quotes; repair extraction diagnostics instead. |
| X1 lacks a pre-call deadline check | **Rejected cause.** Its ninth simulated inference already receives a 22-second timeout at t=240. The published fake consumes 30 regardless; a timeout-respecting control stops at t=262. Reduce unnecessary calls, but do not promise completion of nine 30-second calls within a 270-second episode and finishing reserve. |
| The compound-message 25-message failure is fully reproduced | **Unresolved for the exact unavailable P22.B fixture.** Published independent declared-envelope controls finish, while undeclared compound controls stop boundedly. Preserve the actual envelope/metadata contract and add no-progress guards; do not strip arbitrary siblings by key guess. |

The family notes classify every numbered finding and previous-status row, with
replay links, exact source references, fixture corrections and remaining unknowns.
Uncommitted round-six scripts and unmeasured live failure frequencies remain
unresolved; this assessment does not invent their results.

## Planned implementation order

### 1. Add paired response and safety contracts before changing code

Extend the external world fixtures with terse, polite, explanatory and compound
replies under identical real message/step allowances. Run each case on both
versions in its family. Keep intended successful completion separate from a
deliberate model-error control whose correct result is unresolved or confirmation.

Include approval, rejection, membership, atomic facts, preference/no-preference,
requirement changes and declared shopper events. Pair every harmless example
with an added real condition, a negated instruction, an opposite answer and an
unknown fact. The new corpus must preserve all existing omitted-condition and
stockout controls rather than weaken them to make natural replies finish.

### 2. Repair source accounting and the wrong-purchase paths

For all six implementations, interpret the whole actual reply in its question
and source context. Keep the answer/approval attempt, change transaction and
independent conditions separate. Account for the union of **actually validated
and committed** clause spans, including scoped no-change/no-preference and
neutral explanation. A broad quote attached to one value is not proof that every
sentence in that quote was represented.

An already active condition or a newly represented condition needs a current
witness, not a withdrawal question. An ordinary rejection records the exact
rejected proposal. Neutral uncertainty invalidates only its approval attempt.
An unrepresented substantive clause needs one clear bounded detail or scope
question. Do not automatically ask the shopper to withdraw their entire reply.
Unknown or stale material conditions still block the affected terminal action.

Reuse the existing scoped interpretation call for clause accounting. Add a
bounded repair only when its typed output or source scope is inconsistent;
do not add an extra specialist call for every polite reply. Retain the approved
OpenRouter roles, explicit non-thinking controls, known-billing requirements,
two-attempt Sonnet cap and per-dispatch deadline checks.

| Source | Concrete independent implementation change |
| --- | --- |
| S0 FSM | Reconcile `residual_conditions`, answer application, rejection and pending recovery after the complete reply transaction; make atomic versus whole-clause value-question scope explicit. |
| S1 graph | Represent answers, exact proposal rejection, live conditions and their proofs as separate obligation nodes; preserve them across graph rebuilds and refreshed approvals. |
| M0 table | Reconcile `retain_source_conditions` with committed rows and exact question scope; carry strict initial budget semantics through all cost and terminal checks. |
| M1 frontier | Repair its own `retain_instruction` and consent/proposal lifecycle, with the same external behavior and strict bound, without importing M0's engine. |
| X0 orchestrator | Reconcile `pending_reply_conditions` after semantic plan updates; unify the target-aware revision answer used by observation and authority validation. |
| X1 workflow | Stage all source updates/dispositions before residual-span accounting; validate add/replace/withdraw/strength/budget operations against the full source's target and polarity. |

For S0/S1, ask a plain question about a single proposition, such as whether the
observed value counts as the requested value. Store that proposition's verdict
and apply its operator/NOT exactly once. A contrary explanation cannot become an
affirmative exclusion through its first token. Test both flat `ne` and grouped
`not(eq)` forms, with truthful atomic answers and contradictory interpretations.

For M0/M1, initial and revised money bounds must retain source-backed strictness.
Test a price below, equal to and above the threshold, inclusive alternatives,
mandatory charges, quantity and later price changes. For X1, positive, negative
and contrastive authority checks apply to every revision kind; preserve legitimate
negative predicates and actual scoped confirmation instead of banning `not`.

### 3. Repair cart/cost progress and recovery

- **S1:** record a budget-disqualifying current cart measurement against its
  exact basket and relevant request/offer context, advance to another candidate,
  and reopen only after a material change. Preserve fresh stock and quote gates.
- **M0/M1:** separate measurement history from current checkout proof. Measure
  the next needed candidate rather than rebuilding the first basket forever.
  Retain only contractually valid reusable evidence, and reacquire a current
  quote for the final basket. Detect repeated identical reads and unchanged
  add/remove cycles as no progress independently of model-call count. Preserve
  every required before-cart permission on exploratory cost acquisition.
- **X0:** reuse still-valid membership after a price-only change, but schedule
  approval independently for the new exact payable. A membership snapshot must
  not suppress needed reapproval. Obtain fresh stock/cost before purchase.
- **X1:** reserve membership, current-cart quote, reapproval and recovery messages
  using actual duty dependencies. Combine membership and purchase approval only
  when the specific contract allows that exact combined proposition at that
  phase. Membership-before-insertion and approval-after-current-cart duties
  cannot be collapsed into a premature approval.

If the store supplies no reusable cross-cart quote semantics, a global final-cost
comparison can remain unproved. Stop with that concrete reason instead of
looping or treating an old cart measurement as an unconditional guarantee.

### 4. Improve bounded interpretation, messages and evidence acquisition

- Add typed, bounded repair for malformed reply/relation output where missing
  repair is demonstrated, especially M1. Normalize null only where it truly
  means an absent optional container. Null cannot erase a sourced hard condition,
  approval duty, coverage obligation or unknown monetary unit.
- Use actual declared shopper-envelope paths and transport metadata. Treat a
  delivered informational acknowledgement without a reply as no answer, not Yes.
  Bound repeat questions by unchanged source/proposal context.
- Render concise titled questions with exact identity, quantity, relevant
  required properties and payable amount. Omit internal keys such as `@stock`,
  preserve prescribed fixed wording, and test actual `maxLength` boundaries.
  Insufficient space must not silently remove consent scope.
- Handle natural value spelling with source-backed meaning evidence or scoped
  confirmation. Preserve opaque identities, units, signs and operators. Do not
  install a Wi-Fi-specific alias table or unconditional number-word/hyphen folding.
- Rank optional observed-field questions by request hints, likely effect on the
  feasible/objective frontier and unresolved evidence. Preserve revisable store
  profiling, actual call-cost/time estimates and finishing reserves. Avoid
  asking about SKU/price/stock as if they were hidden tastes; a shopper budget
  or genuine choice preference is a different question.
- Do not label an unasked latent need as a dropped explicit instruction. Measure
  discovery on the declared synthetic corpus separately, with reordered fields
  and decoys. No finite question budget guarantees every unspoken need.
- For partial Pareto vectors, ignore an unknown competitor only after proving
  from commensurate known coordinates that it cannot dominate the selected
  candidate. Unknown coordinates that could change the result remain blocking;
  complete-frontier output is still a separate capability.

### 5. Build and verify the same six candidates

Keep three families with two independent implementations each; no additional
miner or renamed duplicate is needed. Retain S0/M0/X0 as primary development
lines and S1/M1/X1 as alternatives for comparative review. This is an engineering
continuity decision, not a measured live ranking or permission to leave a primary
unchanged when it shares a defect.

When repairs are implemented, update the architecture revision IDs and builder
mappings, rebuild primaries, commit exact inputs, and then build the six-file
inventory from that checkpoint. Preserve every frozen baseline, original review,
published probe and existing historical manifest. Keep the requested filenames.

The completion gate requires the new natural-response and safety corpus plus
the entire existing suite on generated paths, source/artifact parity, cost/stock
recovery and exhaustive small optimization controls. Verify all six readable
UTF-8 sources below 900000 bytes, one synchronous entrypoint, model policy,
preservation, exact build hashes and all 15 local structural pairs. Record the
result as a new repair, not as a rewritten historical passing report.

## Static checks and limits

The six-file build check, reviewed-history check and
[delivery validation](wesley-six-candidate-r2-assessment/delivery-validation.json)
pass. The new [structure report](wesley-six-candidate-r2-assessment/structure.json)
matches the prior delivery report byte for byte. Wesley's three inspected static
audit scripts were also replayed into the
[independence record](wesley-six-candidate-r2-assessment/independence/replay.json).
They reproduce the 15-pair figures and inspect 333 archived source paths using
AST only; the maximum reported containment is 4.4% under that script's rounded
metric. Winner code was never imported or executed. These measurements do not
reproduce or certify the server's integrity decision.

Replay stdout retains the scripts' original formatting, including trailing
spaces in printed tables. These captured bytes are not silently normalized.
Whitespace checks cover authored Markdown, Python and JSON separately from raw
stdout evidence.

The [preservation check](wesley-six-candidate-r2-assessment/preservation.json)
compares all 3137 original tracked files against their review-commit Git blobs;
all are unchanged. The [assessment manifest](wesley-six-candidate-r2-assessment/manifest.json)
binds the targets, family records, new scripts, results and validation evidence.
In particular,
the probe catalog README already changed in Wesley's commit; this assessment
preserves that committed version rather than rewriting the older snapshot's
historical witness. No live inference, wallet action, practice run, registration,
submission or push was performed. The next implementation must establish its
own passing repair evidence; the source defects described here still exist.
