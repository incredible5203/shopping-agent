# Why the three submitted primaries scored zero

## Finding

The immediate cause is **no scoring terminal completion**, not 180 incorrect
purchases. SINGLE and MULTI mostly stopped before their first recorded world
action. MIXED did more shopping work, but both runs lost their inference key
before any episode produced a valid terminal outcome. The exact internal
first failure in each zero-step SINGLE/MULTI episode remains unresolved.

This analysis covers only the three primary v19 submissions associated with
Git build `452089163f19fa14ab5908fdff54bccdbc550e28`, using the qualified
UUID-to-local-artifact provenance in the [submission ledger](../ledger.json).
No live performance is attributed to the three unsubmitted alternatives.
Historical-first claims are outside the requested analysis scope.

## Complete observed evidence

All six included **QUALIFYING** runs and all 180 released episode feedback
responses were collected. This is 30 distinct tasks, each evaluated by two
validators for each of three miners; it is not 180 different tasks. Every
feedback response had `diagnostics_state=available`, `passed=false` and
`paid_reward=0.0`. Every expected episode was persisted.

| Primary | Episodes | Zero recorded steps | Actual world calls | Reported inference calls / failures | Reported cost, both runs | Episode end reason |
|---|---:|---:|---:|---:|---:|---|
| SINGLE / free | 60 | 58 | 3, all searches | 127 / 0 | $1.775869100 | agent_stopped, 60 |
| MULTI / win | 60 | 58 | 6, all searches | 120 / 0 | $0.100260810 | agent_stopped, 60 |
| MIXED / mind | 60 | 34 | 200 | 363 / 20 | $4.198788025 | budget_exhausted, 60 |
| Total | 180 | 150 | 209 | 610 / 20 | $6.074917935 | all did_not_finish |

Neither a cart addition, purchase nor explicit decline/finish action appears
in any of the 180 feedback traces. A Python return with explanatory text is
not automatically a world terminal action. The SINGLE/MULTI zero-step
episodes have `termination_code=unknown`; their four action-taking episodes
and MIXED's 26 action-taking episodes have `no_final_order`.

Evidence and reproducible aggregations:

- [summary.json](summary.json), [runs.csv](runs.csv), [episodes.csv](episodes.csv).
- [collection manifest](collection.json) and [collector](collect_evidence.py).
- [aggregation script](summarize_evidence.py), which reads the saved public
  records and verifies all 180 zero-reward outcomes and frozen artifact hashes.
- Original public responses under [raw](raw/), including the exact run,
  episode, submitted version, validator and observation time.

`SUCCESS` is the evaluator-run status, and `outcome=completed` is episode
finalization; neither means the shopper's task succeeded. SINGLE/MULTI's
process exit codes are zero despite no terminal outcomes. Also,
`inference_failure_count=0` does not prove a usable JSON/semantic answer:
the reference proxy can count a non-null body as inference success before
the miner checks it. We do not assume the deployed service's private details
are identical to the pinned reference.

Finally, `search_call_count` is zero even where the interaction contains the
randomized search tool `find_goods`. The table counts actual interaction
calls, not that unreliable summary field.

## SINGLE: the specialist decision stage was barely reached

The two positive traces contain only three searches. The glasses task returned
four listings with a reported total of 653; the dining-room task returned four
with a total of 377. Neither opened a product, asked a question or reached a
cart. Thus stockout recovery, final-price handling and precise product ranking
are not demonstrated causes of these failures, nor are their merits measured.

The frozen controller requires a large semantically validated initial
compilation before any world action. It can return an empty dialogue after
an initial contract and one repaired contract fail, while keeping process
exit zero. Other reachable zero-step paths include model-envelope rejection,
missing tool roles/arguments, unresolved required clarification, no safe next
action, locally rejected dispatch and caught native exceptions. The roughly
two-call-per-task aggregate is consistent with early compilation trouble;
it does not identify a unique path or assign calls to individual tasks.

There is a concrete observation-decoding dependency: actual search results
arrive under `listings_set`, while the technical fallback recognizes only a
small set of other collection names. Correct explicit paths from the model
can handle the actual structure. An offline probe using the real glasses
observation discovers zero products without those paths and four with them.
That is a demonstrated fragility, not proof the live model returned the bad
paths. A repair must use actual schema/structural evidence, not hardcode this
one randomized collection name.

See [SINGLE analysis and exact source references](single/README.md) and its
[offline controls](single/offline-probe-results.json).

## MULTI: successful transport can still produce no executable plan

The two positive traces show six searches and no product detail. One retrieves
four cola listings, then changes to a phrase returning zero. The other moves
between dining-room and generic queries without inspecting returned products.
Available results do not prove an eligible product exists, but they do prove
that retrieval alone was not a completed shopping strategy.

The frozen controller similarly catches failed compilation and returns its
current dialogue. Offline controls reproduce two normal-return failure shapes:

1. Two scripted model responses with `complete=false` produce zero world
   actions, even though transport telemetry labels both responses successful.
2. A `complete=true` contract with available detail/message actions omitted
   passes native validation, performs two searches and stops with
   `no verified feasible basket`.

A valid scripted control instead searches, inspects and purchases in three
steps. These controls demonstrate mechanisms and a specific acquisition-tool
coverage defect. They do not reconstruct the unexposed live compiler JSON.
The 58 zero-step episodes therefore cannot all be labelled proven compiler
failures, and the two search-only traces cannot yet be attributed conclusively
to the omitted-tool mechanism.

See [MULTI analysis and exact source references](multi/analysis.md) and
[offline results](multi/offline-results.json).

## MIXED: funded work stopped before completion, with additional liveness defects

Both run records contain `_miner_inference_key_exhausted=true`, exit code -1,
reported costs of approximately $2.114 and $2.085, and durations around 66
seconds. Every episode ends `budget_exhausted`. The 200 actual world actions
are 88 searches, 94 product details, 15 shopper messages and three cart reads.
There is no cart addition or terminal action.

The current [official provider contract](https://oroagents.com/docs/miners/inference-providers)
documents a $2 qualifying cap per run and permits already in-flight calls to
finish after the cap is reached. The observed costs and exhaustion flag are
consistent with this mechanism. However, the reference runtime also recognizes
actual insufficient-credit errors as key exhaustion. The original provider
error body is unavailable; a configured-cap event and an account-funding
failure cannot be distinguished conclusively here. A top-up is not an
established fix for a per-run cap or the algorithmic defects.

The frozen source records known dollar cost but does not use it as a dispatch
limit or finishing trigger. Its limits and two-Sonnet allowance reset for each
episode; they are not a combined bound over 30 concurrently evaluated episodes.
Miner-funded environment models can also consume the run key. The 270-second
local deadline and 60-second remaining-time finishing trigger do not react to
the actual key exhaustion around 66 seconds. This is not evidence of a
66-second validator timeout.

The planner protocol alone is 35,339 bytes before schemas/evidence, with
refreshes normally every two world steps and nested bounded retries. Those
are source-confirmed sources of expense. Per-model token usage, cache behavior
and exact retry allocation are unavailable, so their dollar contributions
must not be invented. Nothing here establishes a need to enable thinking or
replace all selected models.

A second, directly reproduced problem wastes progress and dialogue:

- The router goal explicitly requests 5V input, stock availability, a price
  ceiling and cheapest fit. After search/detail work, the miner asks an
  optional power-consumption question. The shopper says, “Pick whichever you
  like, I won't be fussed.” The miner treats this as a new unresolved condition
  and asks whether the shopper withdraws it.
- The same pattern occurs with optional packaging and frame-shape questions.
- A frozen-code method probe reproduces the pending condition, exact recovery
  question and terminal guard block from the live wording. The control
  `No preference.` is recognized correctly.

This is a demonstrated scoped no-preference interpretation defect. It does
not explain every exhausted episode. Repairs must preserve real new shopper
conditions and must not treat preference indifference as purchase consent.

The cola task shows a different case: after a combined can/bottle search gives
zero, the miner tries separate searches. A blanket claim that it never splits
OR alternatives is false. It later asks a redundant single-pack question
already specified by the public goal, receives a real cans-only refinement,
then asks to withdraw that condition. The refinement must be retained and
bound, not erased as courtesy language. The exact live planner omission
behind this latter recovery question remains unresolved.

See [MIXED analysis and exact source references](mixed/analysis.md) and
[frozen-source probe results](mixed/probe-results.json).

## What remains unknown

All six requests for `EVAL_LOGS_BUNDLE` returned HTTP 404,
`ARTIFACT_NOT_FOUND`, `Evaluation logs not found`; the exact responses are
saved in each agent's `raw/<name>/log-downloads/` directory. No raw model
response, request log or detailed miner stderr was obtained. We must not
pretend that an unknown internal gate has been identified.

All 30 public initial goals are available through
`qualifying_tasks[].goal_text`, despite feedback `query=null`. The unavailable
inputs are the exact bootstrap/tool schemas and actual model/guard records,
not every shopper request. Visible observations are enough for scoped
reproductions, but do not reveal private grading checks or all viable products.

The evidence does not establish duplicate rejection, thinking usage, universal
credential failure, unavailable models, 180 wrong purchases, or a particular
AND/OR classifier as the common cause. No per-model live performance comparison
is possible from the aggregate costs alone.

## Inputs to the next consolidated update plan

The family reports compare the submitted artifacts with Anthony's working
sources at recorded hashes. The relevant early control/decoding paths in
SINGLE/MULTI and the cost/reply mechanisms in MIXED are unchanged at those
snapshots; unrelated current R15 fixes do not close these issues. This is not
a claim about later builds. Preserve the current three-review, user-plan,
Anthony-build workflow and deduplicate against the latest state at planning.

Anthony committed a newer six-candidate build while this investigation was
running: `07fe508201c03d8f00d3162ba2e6c7514b16045d`. A fresh
[committed comparison](latest-committed-comparison.json) confirms that all
three primary artifact hashes changed, but the selected early compilation,
acquisition, reply-ownership and resource-policy ASTs checked here remained
identical. The current filesystem `agent.py` files therefore must not be used
as an unqualified witness for the submitted bytes. These live zero results
belong to `4520891`; no live score for `07fe5082` was measured here.

| Priority | Work | Acceptance evidence |
|---|---|---|
| P0, all three | Expose first-failure stage and bounded reason: response receipt, parsing, semantic compilation, usable capability binding, action dispatch, observation acceptance and terminal readiness. | A zero-step episode has a specific diagnostic, not just normal process exit or generic exception class. Preserve actual schema/model witnesses when available, without keys. |
| P0, SINGLE | Repair actual-schema role/path acquisition and permit safe read-only progress on validated partial evidence. | Real-shaped renamed search collections are discovered; ambiguity stays unknown. Incomplete semantic evidence cannot authorize a purchase or a false no-fit decline. |
| P0, MULTI | Check acquisition capability coverage against supplied tools, and repair missing usable detail/message/quote bindings. | The omitted-action control is diagnosed/repaired within budget; valid native joint-constraint tasks reach a legitimate terminal action. |
| P0, MIXED | Bound spending and reserve finishing work against the declared run resource contract, including concurrent episodes and miner-funded environment calls. Reduce repeated full-plan work. | Completion and cost are demonstrated across the actual run-shaped concurrency, with declared/observed limits and honest unknown-cost handling. Per-episode call counts alone do not pass. |
| P0, MIXED | Resolve ordinary scoped no-preference answers while retaining independent real conditions and fresh purchase consent. | The observed indifference patterns progress; real added conditions, mixed replies and refusal negative controls remain protected. |
| P1, all three | Retain each native specialist policy while adding actual-schema initial-goal-to-terminal acceptance. | Both normal niche completions and adversarial safety cases pass; downstream fixtures alone do not certify real-model compilation. |

No global permissive fallback, fixed product ontology, live-key replacement,
hard-condition relaxation or blanket model change is justified by this result.
Keep the six independent architectures. Validate the alternatives separately
rather than assuming their live performance matches a primary's zero.

The usable positive finding is localization: SINGLE/MULTI mostly failed before
their specialist decisions could be measured, while MIXED exposes concrete
resource and reply-ownership barriers. The result therefore does not yet test
whether the three-family specialization idea wins or loses on its intended
tasks. A positive claim needs completed, correct native episodes and a measured
comparison. Zero alone is not evidence of strategic novelty or quality.

This investigation changed no miner sources, generated artifacts, provider
configuration, submissions or Anthony's ongoing work. It performed no paid
inference. Three offline frozen-source probes were independently rerun and
passed; they demonstrate the labelled mechanisms, not recovered live outputs
or a measured performance improvement. The next code changes belong in the
user's consolidated plan for Anthony's implementation.
