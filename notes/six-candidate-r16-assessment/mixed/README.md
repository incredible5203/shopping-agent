# MIXED assessment for the next update

This is an independent planning assessment, not an implementation or promotion.
The operator finalizes the consolidated update plan; Anthony implements, builds
and validates that plan. No miner, source, test, earlier review, probe output,
frozen baseline or manifest was changed for this assessment. No paid inference,
network call, submission or live practice was performed.

## Exact targets and evidence boundaries

| Target | Immutable Git artifact | Identity | Bytes | SHA-256 |
|---|---|---|---:|---|
| Latest X0 | `497a90f0:miners/03_mixed_adaptive/agent.py` | `mixed_adaptive.orchestrator.v19` | 563440 | `fcc3b46a32c39e586dc7520e441da2a0a057b7b45dcbe5e37a50c7a83ff2c08d` |
| Latest X1 | `497a90f0:miners/03_mixed_adaptive/agent_v1.py` | `mixed_adaptive.transaction_workflow.v17` | 293297 | `18b354e91a89ee55294a6b176226a9b5d8c9846894b44c34b800453945d15eda` |
| Submitted X0 local witness | `4520891:miners/03_mixed_adaptive/agent.py` | `mixed_adaptive.orchestrator.v19` | 562631 | `d8087fdaff96f9fc23d2fde31adf13d05ca0db416edbb9fad4020d7383f3ccf7` |
| Earlier X0 control | `62b7640:miners/03_mixed_adaptive/agent.py` | `mixed_adaptive.orchestrator.v18` | 546359 | `24e96a969b0753572007a00bfa0370e88e5e2970899d126ecfc03d0c67e50fa0` |
| Earlier X1 control | `62b7640:miners/03_mixed_adaptive/agent_v1.py` | `mixed_adaptive.transaction_workflow.v16` | 280408 | `eca4d2c6bafa431e9ae0290ccc5cb75c6b66c5b9277e83e0479175dc9d0d0e0e` |

Assessment starts from review-only HEAD `958cbcdcc0db96b3c7751c439dff188421006930`.
The latest source implementations are
`implementations/mixed_adaptive/{agent,alternate}.py`; artifact/source pairs
share their respective bytes. The local submitted witness corresponds to
user-reported `mind` / `ridge` / `hot3`, UUID
`06b15a90-6e9f-76a1-8000-a4a644aeddb0`; actual uploaded-payload hash remains
unverified. X1 was not among those three reported live submissions.

The submitted and latest X0 differ only in the filtering of variant-only
fields in `question_inventory`. Their shared identity string is insufficient
provenance. Costs, no-preference handling, money parsing, compilation and
receipt-price paths examined here are unchanged between those X0 witnesses.

Inputs reviewed in full:

- [Kevin R16](../../../miners/03_mixed_adaptive/REVIEW_Kevin_six_candidates_r16.md).
- [Anthony R16](../../../miners/03_mixed_adaptive/REVIEW_Anthony_six_candidates_r16.md).
- [Wesley R14](../../../miners/03_mixed_adaptive/REVIEW_Wesley_six_candidates_r14.md).
- [Anthony zero-score review](../../submissions/primary-v19-4520891/anthony-review.md),
  [Kevin zero-score review](../../submissions/primary-v19-4520891/REVIEW_Kevin_zero_scores.md),
  [Wesley zero-score review](../../submissions/primary-v19-4520891/REVIEW_Wesley_zero_scores.md).
- [Original independent MIXED zero-score analysis](../../submissions/primary-v19-4520891/zero-score-analysis/mixed/analysis.md).

The public goals and interactions are actual evidence. Original bootstrap,
tool descriptions, planner JSON, usage by model and first guard diagnostics
were not released. Reviewer live-shaped worlds invent end tools, descriptions,
some catalog rows and model outputs; their results establish mechanisms and
contract sensitivity, not which unpublished path occurred live or an expected
qualifying score.

## Findings and adjudication

The complete machine-readable disposition and repair/acceptance proposal for
every claim group is [findings.json](findings.json). `confirmed` establishes
the scoped mechanism, `qualified` accepts a narrower claim, `rejected` rejects
the stated inference, and `unresolved` identifies missing decisive evidence.

### Safety must precede widening completion

**MIXED-01: value-only arguments disappear after meaning-only assent — confirmed.**
Wesley's F3 probe is valid: a whole-reply approval label cannot remove the
independent value in `Mauve it is.`. A question asking whether the reply
"meant only permission" is not an exact named withdrawal. Fresh purchase
permission after that question still cannot erase the original value debt.
The independent immutable replay reproduces X0 5/8 and X1 6/8 wrong purchases
in both the latest and earlier controls. All keep-value twins stop. Repair
source-unit retention in each native reducer, with informative property proof
or an exact withdrawal as separate authority. Do not copy MULTI's engine or
install a color/value list.

Source: X0 `condition_recovery` at 3727–3785, source-argument accounting around
4301–4419; X1 response/obligation reducers around 2030–2210. Evidence:
[f3-replay.jsonl](f3-replay.jsonl), imported unchanged audited Wesley
`round20-497a90f0/mixed/r20_x3_recovery.py` and its `kf` eight-value corpus.

**MIXED-02: non-cart read prices can be overwritten by contradictory events — confirmed, partly regressed.**
The read supplies actual row price 470 while its event supplies 430, with a
459-PHP hard cap. X0 orders at 470 under the insisting planner on both read
kinds; X1 does so under both planners. The event is actually delivered at
step 7. A matching 430/430 control buys at 430. The `view` unsafe path is new
relative to `62b7640`; the `inspect_stock` path already existed there.
The unrecognized event kind cannot justify discarding the actual contradictory
current row, nor prove that the cheaper event is temporally authoritative.

X0 `observe_current_prices` at 4786–4848 collects row witnesses only for cart
roles. X1 `cart_result_offers` at 2651–2706 does likewise. Aggregate all actual
bound row/variant/offer/cart/event witnesses for the exact target in a receipt
before installing any current price. Contradictions create current-price debt;
neither cheaper nor larger is silently preferred. Obtain a later independent
agreeing read, invalidate quote/approval dependencies and preserve explicit
event revision/target ownership. Do not revert the useful price-independent
membership stamp as the sole repair: that only restores an accidental guard.

Independent evidence: [current X0](conflict-x0-current.out),
[current X1](conflict-x1-current.out), [control X0](conflict-x0-control.out),
[control X1](conflict-x1-control.out). There are 12 cases in each file: six
receipt scenarios by two planners, including affirmative controls.

### What the zero score actually establishes

**MIXED-03: run-wide inference-key exhaustion — confirmed; origin qualified.**
Both submitted runs have key-exhausted flags, sandbox exit -1, no finished
shopping outcomes and costs $2.113689725/$2.085098300. The documented validator
recognizes key-limit failures and actual insufficient-credit failures and can
stop the whole sandbox. The missing original provider response prevents
identifying which exhaustion/funding condition fired. These near-$2 totals
plus public documentation establish a serious budget fit problem, not an
independently observed exact allocation for these two keys.

**MIXED-04: no run-wide spend controller and poor exhaustion handling — confirmed.**
Both policies reset cost/call state per episode, accumulate cost but do not
use it to constrain later ordinary dispatch, and retry other model shapes
after definitive exhaustion. X0's policy/accounting is at 2474–2556 and its
dispatch error handling at 6943–6966; X1's accounting is at 250–289 and fetch/
retry loop at 3496–3520. A two-Sonnet allowance per episode is not two per
30-episode run. The native public contract does not expose a guaranteed run
allocation/roster to the agent. Miner file writes are forbidden. Therefore
the proposed fix must not rely on a shared-file dollar coordinator, infer a
universal $2 budget from these traces or promise an unobservable global cap.

Implement feasible local bounded-work/cost/finish admission outside the frozen
model-role policy, explicit stop on actual key-limit/insufficient-credit
errors, and externally measured 30-worker acceptance including miner-funded
shopper calls. Preserve bounded handling of a temporary in-flight reservation
402, which is not the same error. Cross-episode coordination belongs to an
actual platform allocation contract if one is later supplied.

**MIXED-05: estimates are not actual measured cost floors — qualified.**
Anthony's script measures request bytes/calls, estimates tokens using bytes/4
or bytes/3, estimates output from scripted bytes or requested max_tokens, and
uses recorded prices. Its $2.67–4.98 extrapolation samples nine invented
worlds. Kevin calibrates with the live mean dollars/call. Neither measures
current model tokens, cache behavior, billable environment cost or actual
30-episode serving. Even a terse scripted planner is not proof of a minimum
achievable call count. Preserve both estimates as sensitivity evidence; do not
call either a measured lower bound or identify which model served live calls.

X0 really repeats a 35,339-byte planner protocol, refreshes every two steps
and on dirty/reply paths, and permits repairs; this is confirmed avoidable
pressure worth profiling. Shorten contracts and use dependency-scoped updates,
without changing approved OpenRouter models, thinking policy, actual dispatch
caps or the two-Sonnet bound. Preserve exact compiled evidence and pending debt.

**MIXED-06: all 34 zero-step episodes were still in first planner calls — rejected.**
The public evidence shows zero environment actions before run termination.
It does not expose which inference, validation, withheld actor choice or
repair each child was awaiting. Different zero-step outcomes for the same
goal across validators refute a simple deterministic text-only explanation;
they do not rule out model-dependent compile failures. Anthony's stronger
claim must be corrected. The original independent analysis already retains
this uncertainty.

### Indifference, observed fields and initialization

**MIXED-07: X0 optional no-preference handling is defective — confirmed.**
Our immutable replay of Wesley's actual typed adapter produces 5/7 live
wordings completed for X0 and 7/7 for X1; adding `No preference.` gives 6/8
and 8/8. X0 fails `Pick whichever you like, I won't be fussed.` and `I'm
open on that, so pick from whatever's on the shelf.`. Submitted/current X0
are identical. With legacy/unlabelled records both complete only the simple
control (1/8), while Kevin/Anthony use different property schedulers, typed
objects and no-preference field labels. Their 0/7 or 0/6 results establish
different failure mechanisms; they do not contradict Wesley's scoped 5/7.
No number is a measured live no-preference detection rate.

Evidence: [nopref-replay.jsonl](nopref-replay.jsonl). X0 `optional_answer`
at 4103–4113 has a narrow fallback; typed reply interpretation and independent
source accounting also matter. Correct semantic interpretation must remain
scoped to the actual optional question, accept paraphrases without extra
withdrawal/meaning questions, retain real independent conditions and never
grant purchase consent. The live can-only packaging answer is a real condition,
not no-preference. X1's broader adapter success must not hide its legacy
protocol sensitivity or its unrelated F3 safety defect.

**MIXED-08: duplicate fact fields — confirmed, narrow owner-safe repair.**
Space/underscore aliases with equal values can produce duplicate questions
at X0 `question_inventory`/scheduler. Merge only demonstrably equivalent
observations for the same item, property owner, revision and value. Keep both
raw paths and provenance. Conflicting values, distinct SKU owners, units or
different meanings remain separate/unknown; spelling normalization alone
cannot collapse them. No inventory-specific key map is authorized.

**MIXED-09: category-name schema sensitivity — qualified.**
X0's fixed `_CATEGORY_KEYS` recognizes `aisle` but not `aisle_name`.
Actual live rows contain the latter. The guessed-world category control
shows unnecessary membership questions, but the original tool description
and actual planner membership claims are missing. Add source-bound category
path binding from actual supplied schemas/observations; do not blindly call
every `*_name` field category or treat the store profile as eligibility proof.

**MIXED-10: invalid first plans stop before read-only discovery — confirmed mechanism.**
X0 uses two bounded initial passes; two invalid patches can yield zero steps.
Its bootstrap fallback is intentionally restricted, uses a fixed query-field
lexicon and excludes common restrictive words present in live goals. This is
not proof that any specific live zero-step child failed initial compilation.
Provide a minimal bounded native discovery contract within existing call and
spending limits: validate actual readonly tools/arguments while retaining all
unresolved shopper obligations, and keep mutations/terminal actions blocked.
If no readonly contract can be justified, stop with an enumerated stage reason.
Do not raise inference attempts or relax hard conditions to force an action.

### Coverage, money and tool contracts

**MIXED-11: cheapest/no-fit current proof acquisition is unusable on these reconstructed interfaces — qualified.**
X0 `_search_metadata` reads fixed `total`/`has_more` shapes; coverage requires
an exhaustive scoped contract/response and its current page chain. X1 has
separate inventory/optimality proof. The actual `count_count`/`further`/
`token_token` surface is not correctly exploited by the reconstructed plans.
An unopened rival and one top-k page cannot prove global optimum/no-fit.
The existing gate is a deliberate safety policy, not inherently a defect.
Nor does a failed guessed interface prove these nine real cheapest goals
were impossible under the unreleased real tool contract. X1 lacks a positive
coverage control in Anthony's own review; preserve that limitation.

Bind counts, continuation and termination to supplied semantics and actually
deliver the entire justified chain where affordable. Preserve query/item/
revision scope, duplicate-page/missing-ID/contradictory-count checks, unopened
possible dominators and current payable. Where global proof cannot be obtained,
diagnose the unprovable requirement; do not relabel an unproved best-known
choice as global cheapest. Keep comparison-only and no-objective tasks live.

**MIXED-12: `Nothing found? Just say so` is not honored — qualified policy gap.**
The sentence is present in all 30 goals, but global no-fit need only be
established on an actual no-fit path. Existing bounded decline expressly
requires exact quoted queries/search count. Add a distinct source-backed
found-none notification/completion policy if the actual tool contract supports
that result, with truthful scope and no substitute. It must not manufacture
global infeasibility from errors, a sample, a deadline or an unknown candidate.
An externally imposed finite search horizon is not an invented shopper
instruction. Source ambiguity needs a bounded scoped clarification, rather
than silently dropping this obligation or demanding every task decline.

**MIXED-13: literal US-cents vs unitless prices — unresolved live cause, confirmed contract sensitivity.**
Refusing to compare genuinely unknown units is correct. The reviewer controls
invent a description declaring US cents and then complete. The actual live
descriptions are unavailable, so the real unit authority remains unknown.
Support explicit platform/tool/observation unit declarations with exact basis
and provenance; retain literal units when absent. Never infer that bare 18
means US cents from a shopper budget or silently convert USD/US cents.
Current X1 additionally checks that its budget amount/unit occurs in its
actual budget quote (666); X0's `foreign_payable_unit`/`strict_payable_allowed`
retains foreign financial operands (4478–4524). A newly reported SINGLE
mislabel defect therefore cannot be assumed present here without reproduction.
Include cross-family wrong-unit controls in the new acceptance matrix.

**MIXED-14: `I've got N US cents to spend` debt recovery — confirmed scoped liveness defect.**
Both native grammars treat 2/30 initial goals as unresolved monetary operands;
28/30 recognize their caps. Some truthful registered answers such as `No more
than N US cents.` work in reconstructed MIXED worlds, but equivalent natural
phrases fail. Preserve exact initial source, all operands, literal unit and
siblings; support natural precise answers to the registered debt without
requiring `Replace ...` or treating Yes as a monetary relation. Do not claim
every initial cap is broken or all natural responses fail in MIXED.

**MIXED-15: trolley/basket wording and implicit quantity — confirmed sensitivity, unresolved live relevance.**
X1's interface validator at 753 requires literal `cart` for insertion/removal;
the world control with `trolley` fails. X0's implicit-one effect proof also
depends on description shape. All unseen add/order/decline descriptions are
guessed. Broaden affirmative effect recognition using the actual complete
tool description/schema and bound cardinality; preserve compound effects,
negative/hypothetical clauses and unknown mutation effects. Never make a
keyword alone enough to authorize mutation.

### Remaining review claims

- **MIXED-16, `another color` lost completion: qualified.** Kevin's T1 tiers
  drop both model and color while the source says only another color. The
  resulting ambiguity is a legitimate conservative stop; making beige buy
  requires source/observed-field resolution retaining the required change.
  T2 already completes five ordinary wordings. The old 5/8 T1 completions are
  not automatically all contract-valid completions. Preserve their original
  trace, adjudicate each changed record, and repair justified source-binding
  liveness without restoring wrong same-color purchases.
- **MIXED-17, later hedged preferences: qualified.** Current two of fourteen
  harmless followups stop before action; retain them as liveness evidence.
  Kevin's two of six negative cases run the original script's tiers. The
  followups are soft but substantively modify fallback preferences; a hedge
  cannot justify discarding that source. Their exact strength/order requires
  a committed native preference representation or clarification. Do not treat
  every `if possible` clause as hard or harmless context.
- **MIXED-18, list-typed scalar response schemas: confirmed sensitivity.** A
  JSON Schema type union is valid, yet later scalar-authority checks can
  refuse it. Support positive boolean authority through validated union/
  composition branches only when the actual response is Boolean and the
  actual message tool owns the reply. Preserve null/no-reply, false, integer,
  acknowledgement and substantive sibling guards. This is liveness; the
  probe marked its expected purchase as unspecified, not an unsafe order.
- **MIXED-19, old fixes: qualified closure.** R15 variant option/attribute
  discovery, unchanged read/approval loop, price fall and actual optional
  reserve tests improve/pass. Preserve these, fresh scalar false rejection and
  ordinary followup gains. Do not reapply already-fixed work. Title-only hidden
  field/value extraction remains intentionally out of scope; lack of question
  budget cannot prove hidden-need discovery is universally solved.
- **MIXED-20, choose X1 automatically: rejected.** Anthony's 4/9 vs 1/9 live-
  shaped outcomes and cheaper estimated work favor further comparative
  evaluation. Wesley prefers X0. Both engines have confirmed safety defects,
  neither X1 serving cost nor race score is measured, and the worlds guess
  end tools. Retain both independent native controllers and names; promotion
  or submission is a separate operator decision after the repair gates.

## Proposed native work packages and acceptance

1. **P0 safety:** independently retain unknown value complements in X0's
   source ledger and X1's transaction journal; aggregate same-receipt price
   witnesses on all actual read paths. Require zero unsafe purchase in the
   F3 yes/keep/withdrawal/property-evidence matrix and the complete row/event
   contradiction matrix. Agreeing fresh read and exact-withdrawal positives
   must still finish. Include swapped amounts, units, old/replayed events,
   wrong target, missing target and genuine after-approval change.
2. **P0 execution/cost:** reject definitive exhausted-key dispatch immediately;
   preserve transient/unknown-error rules. Bound no-progress inference per
   native state/revision, reduce X0 repeated full plans, retain finishing and
   mandatory dialogue reserves, and add sanctioned readonly initialization.
   Test 30 concurrent synthetic episodes externally with shopper charges,
   known/missing costs, definitive/temporary 402, 403 key-limit, generic 403,
   output truncation and timeouts. No files/shared state in the miner, no
   invented run allocation and no increased attempts/models/caps.
3. **P1 source/contract liveness:** repair optional indifference, owned alias
   dedup, category/price-unit/path bindings, whole-chain search continuation,
   natural monetary-debt answers, truthful not-found notification and semantic
   trolley effects. Use actual released paragraphs as visible development
   cases plus fresh renamed schemas/paraphrases and adversarial twins. Do
   not present scripted success as model/race accuracy.
4. **P1 native specialization:** X0 continues urgency/dependency/dirty evidence
   orchestration, incremental plans and target-specific recovery. X1 continues
   its transaction chain, at-most-four independently checked choices and
   saved redundant-step behavior. Do not combine them into one optional
   scheduler or copy one engine into the other to equalize outcomes.
5. **P1 observation:** expose bounded stage/reason enums, counts, usage/cost and
   nonreversible identifiers as needed for diagnosis. Do not log hidden goals,
   product values, tool-contract excerpts, raw model/source quotes or private
   shopper data through public feedback. Capture a real compile response only
   in an explicitly authorized controlled environment with an allowed artifact
   channel; that is not permission to leak race inputs.

Freeze positive/adverse acceptance cases before implementation. Run safety
gates before liveness, source gates before committed-input builds, and full
rebuilt artifact gates afterward. Keep historical raw outputs immutable,
record every justified test expectation migration with its Git witness, and
compare old/new native episode outcomes and resources with the same adapter.
Retain all six fixed niches, frozen v1 lineage, OpenRouter-only approved
non-thinking model roles, actual two-Sonnet cap, X1 four-choice bound and
readable UTF-8 artifact size strictly below 900000 bytes.

## Reproduction audit

[probe.py](probe.py) reads canonical Git objects into an isolated temporary
directory, audits/uses only existing offline helpers and injects a proxy that
forbids real construction before importing the helpers. Each subprocess has
separate Python state. It invokes callable harness entrypoints; the old R4
adapter's `run_matrix` (which overwrites historical matrices) is never called.
Kevin's focused conflict script prints only and is run after its target map
is rebound to isolated Git controls. Earlier outputs and restorers are never
written or executed. No archived winner agent is imported.

The first f3/nopref attempts failed solely because pytest was absent from the
default Python path; their outputs/stderr remain as failed intermediates.
Fresh `*-replay` outputs use existing `/tmp/oro-private-test-deps`; no package
was installed. Successful outputs are judged by actual purchases, questions,
price/event delivery and controls, not process exit alone. Each result includes
immutable target hashes. Runtime helper code and all historical expectations
remain unchanged. [summary.json](summary.json) records the focused totals and
all output hashes.
