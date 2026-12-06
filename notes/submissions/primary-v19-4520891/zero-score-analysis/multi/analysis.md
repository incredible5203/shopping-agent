# MULTI / win: zero-score investigation

## Exact target and evidence

This analysis concerns submitted version
`06b15a8f-5d86-7c97-8000-1191fc298807`, agent `win`, ridge/hot2,
`multi_optimizer.constraint_table.v19`. The locally witnessed control is
`452089163f19fa14ab5908fdff54bccdbc550e28:miners/02_multi_optimizer/agent.py`,
418296 bytes, SHA-256
`b84e1d7dc3e2613e4ce1ea392cf147c0aa4d0478d93f539e2178e80989419abc`.
The submission ledger qualifies the UUID-to-local-byte correspondence; no
server-uploaded source/hash witness was obtained.

Primary public evidence is preserved in [runs](../raw/win/runs.json),
[problems](../raw/win/problems.json) and the [feedback directory](../raw/win/feedback/).
The reproducible aggregate is [feedback-summary.json](feedback-summary.json).
Line numbers below refer to that immutable Git artifact, not a future working file.

## What actually happened

Two included qualifying runs, each covering 30 generated episodes, scored
0.0. Both run statuses are `SUCCESS`, sandbox exit codes are zero, inference
failure counts are zero, and each reports 60 inference calls. Their reported
costs are USD 0.04674139 and USD 0.05351942. Those counters certify neither
valid decoded plans nor completed shopping tasks.
The upstream reference SDK's `_record_inference_result` records failure for
a missing body, but records any non-null response body through its success
counter, including some error/refusal envelopes. Therefore a zero inference
failure count alone does not establish usable model content or a successful
semantic response. The deployed service version is recorded in the raw run;
its exact private internals are not inferred from that reference implementation.

All 60 episode feedback records report `did_not_finish`, `agent_stopped`,
`passed:false` and zero paid reward. Fifty-eight have zero environment steps
and `termination_code:unknown`; only the two positive-step records report
`termination_code:no_final_order`. Two have actual actions, so the claim that every episode
failed initial compilation is false:

| Episode | Actual trace |
|---|---|
| `e826b74d-1504-449e-a8d0-8f7c89dc9023` | `find_goods("cola")` returns 192 reported matches and four visible listings; `find_goods("I want a cola")` returns zero; then stop. |
| `cbaf276a-c578-4358-b06b-1f145a0bdf35` | `find_goods` with a long dining-room phrase returns zero; `"dining room set"` returns 377 matches and four visible listings; another long phrase returns zero; `"solid"` returns 750 matches and four visible listings; then stop. |

No product-detail, shopper-message, cart or final-order action is visible in
either trace. The observations show products were available to investigate;
they do not establish that an eligible purchasable variant existed. No tool
error is reported in those six calls.

Although each feedback object's `query` is null, `problems.json` exposes all
30 public initial `qualifying_tasks[].goal_text` values. The cola task asks
for one can or one bottle, not a multipack, in-stock stock only, a maximum of
126 US cents, at most three messages, completion inside 38 steps, and no
substitute when nothing fits. The dining-room task requires in-stock goods,
a solid table base, at most 2200 US cents, the same message/step bounds and
the same no-substitute instruction. Both include considerable narrative
context. Their original goals are available for compiler-source testing;
the actual environment tool schemas, bootstrap payload and model replies
are still unavailable. These two source requests contain concrete ordinary
shopping obligations; their public text alone does not establish an
unsatisfiable task or a successful hidden-need inference.

The feedback's `search_call_count` is zero even for both positive traces.
Counting actual `interaction[].calls[].tool_name` yields six `find_goods`
calls. This is a telemetry classification discrepancy; treating that summary
field as evidence of no searches would be incorrect.

## Proven executable mechanisms

The following are demonstrated properties of the frozen implementation,
not an attribution of an unavailable live model response.

1. **Compilation precedes every environment action.** `OptimizerEpisode.run`
   calls `infer('compile', ..., validator=self.validate_compilation)` at
   line 5203, then constructs `CandidateTable` at 5204. The prompt requires
   a single large contract containing requirements, procedures, interface
   roles, result paths and related semantic evidence (3799–3832).
2. **There are normally two initial inference attempts.** `infer` chooses
   Haiku then Luna for compile, loops through at most two choices
   (4023–4040), catches response/semantic validation exceptions, and adds a
   bounded repair diagnostic (4096–4106). Exhaustion raises `ValueError`
   (4112). Two successful HTTP/model transports can therefore yield no
   accepted shopping contract.
3. **Transport success is recorded before semantic acceptance.** The local
   `outcome` becomes `successful` at 4095. Subsequent JSON/model or contract
   rejection reaches the exception handler, but does not change that
   outcome before the finally telemetry event at 4111. The episode-level
   catch later records only a generic error class/reason code, not the
   exact failed semantic obligation (5427–5434). This makes successful
   transport and usable inference easy to confuse in diagnostics.
4. **Contract rejection becomes a normal empty return.** `run_episode`
   catches `ValueError`, `KeyError`, `TypeError`, `IndexError` and
   `AttributeError`, emits `contract_or_evidence_unresolved`, and returns
   the dialogue accumulated so far (5427–5434). Before the first action
   that dialogue is empty. The Python process can exit zero while the
   evaluator sees no final order.
5. **A `complete` contract need not contain usable acquisition capabilities.**
   Native action validation checks represented role/name/basic args and
   requires a purchase action (2057–2064). It does not generally require
   that an actually available product-detail or shopper-message tool was
   represented. `available_detail` returns false when no detail/offer or
   declared current-record search can be instantiated (4634–4640).
   With no further acquisition/refinement, the main loop stops with
   `no verified feasible basket` (5412–5415). This is an independently
   demonstrated capability-coverage blind spot in the LLM-to-runtime
   contract; its occurrence in the actual two search-only traces is unresolved.

[reproduce.py](reproduce.py) reads the immutable artifact and its existing
scripted fixture adapter from Git, replaces SDK access with fakes, and checks
three cases. [offline-results.json](offline-results.json) preserves the output:

| Synthetic case | Model replies | Environment calls | Result |
|---|---:|---:|---|
| Valid scripted contract | 2 | 3 | Search, detail, purchase. |
| Same contract, `complete:false` | 2 | 0 | Both transport events successful; semantic repair says `request compilation is incomplete`; normal empty return. |
| Same complete contract, omitted detail/message actions | 1 | 2 | Both calls search; stop with no verified feasible basket. |

The second case recreates the zero-step shape. The third recreates a
search-only stop while listings exist. They do not reconstruct the actual
full bootstrap payload, model output, current EnvPack tool schema or exact
internal exception. No paid inference or live environment call is made.

## Every entrypoint-level route to zero accepted environment steps

Zero steps alone cannot identify a unique cause. The frozen control has these
reachable classes of zero-step exit, with many subordinate validation causes:

| Route | Relevant source | Evidence boundary |
|---|---|---|
| Input already marked finished | 5421–5422 | Returns before constructing the controller; no inference required. |
| Setup/configuration/input failure caught by entrypoint | 3835–3851, 5424–5434 | Missing/malformed policy/binding, unsupported provider/pin or SDK setup can return empty. Some failures before the `try` are uncaught instead. |
| Compile inference cannot start or pass | 4023–4112, 5171–5204 | Payload/context/routing/deadline guards, envelope/model/non-thinking/JSON rejection, incomplete source coverage or any CandidateTable contract rejection can stop before action. |
| Compile succeeds but loop never starts | 5214 main while condition | Nonpositive max steps or an already exhausted episode deadline produces an empty return. The observed short whole-run durations do not themselves identify a per-episode deadline path. |
| Source-required before-search procedure cannot be instantiated/approved | 5215–5225, 5095 onward | A message duty can fail its argument, reserve or consent gate before dispatch; invalid native action raises into the entrypoint catch. |
| Monetary debt or opening authority has no usable clarification route | 5238–5248; 3879–3889, 4283–4318 | Missing message capability, question/step reserve, invalid arguments or unresolved authority can stop before a first accepted call. |
| No usable initial search/read/clarification/refinement exists | 5249–5279, 4728 onward, 5030 onward, 5412–5415 | Compiled omission or invalid concrete slots can leave a well-formed but operationally stuck plan; a small remaining step limit can also suppress search/refinement. |
| An environment dispatch is attempted but never accepted | 4188–4233 | Invalid arguments/preconditions can fail locally; missing/malformed/mismatched responses can exhaust identical retries. Zero accepted steps does not prove zero attempted network calls. |
| Another caught native error before first accepted call | 5427–5434 | Source/semantic helper exceptions can return empty without exposing their detailed cause in public feedback. |

The two positive traces establish that setup and some tool adaptation worked
for those episodes. They do not prove that the other 58 had the same
internal failure. Aggregate 120 inference calls over 60 episodes cannot be
assigned as exactly two calls to each episode without a per-episode log.

## Strong hypotheses, unresolved details and unsupported explanations

**Strongly supported localization:** failure is concentrated before meaningful
shopping progress: 58/60 have no accepted action; the other two never proceed
past search. The initial LLM-to-native-contract boundary and available-tool
coverage deserve priority over product-ranking optimization.

**Unresolved exact cause:** public initial goals are available in
`qualifying_tasks`, but actual bootstrap/tool schemas and evaluation log
bundles are unavailable. Served-model mismatch, JSON truncation, false
`complete`, unsupported semantic output, strict source-proof rejection,
missing/misbound tool roles and later no-progress gates remain distinguishable
possibilities. None is proved for a particular zero-step live episode.

**Unsupported as an explanation of these zeros:** bad cart prices, stockout
recovery, wrong final purchase, a difficult AND/OR choice, excessive optional
questions, duplicate-submission rejection, or a weak ranking strategy. There
is no corresponding visible action or diagnosis. These can be valid future
engineering concerns, but this evidence does not establish them as causes.

The two run statuses `SUCCESS`, zero process exit codes and zero reported
inference failures do not establish that the agent succeeded. Conversely,
no scoring-cheating or novel successful strategy follows from a zero score.

## Relation to Anthony's later working tree and proposed next evidence

At the snapshot recorded in `feedback-summary.json`, working MULTI source
SHA-256 was
`1f573ff65da4fbbc7b492f10c034cef3ba8324694af132c5f897689e392fadcc`.
The relevant ASTs were identical to the frozen v19: model policy, response
envelope decoder, `infer`, `run`, `validate_compilation`, `available_detail`,
`run_episode`, and `agent_main`. Current loss-contingency/cart-source repairs
therefore do not independently close the contract-coverage or diagnostic
blind spots identified here. The working tree may subsequently change;
this comparison is a timestamped observation, not a permanent status.

Proposed inputs for the user's next consolidated plan:

1. Retain the already-public initial goal and obtain the actual per-episode
   bootstrap/schema, both model response envelopes,
   compiler repair diagnostic, terminal telemetry and request log for a
   zero-step episode and each search-only episode. Preserve submitted UUID,
   task, validator run and exact code hash. Do not invent missing payloads.
2. Separate transport outcome from response parsing, native compilation,
   capability coverage and action progress in telemetry. Include the exact
   bounded failure class/detail and stage. Preserve non-thinking controls,
   actual dispatch caps, billing guards and safety gates.
3. Add a contract-coverage check that compares available supplied tools with
   represented usable actions and required next evidence. Repair the precise
   missing binding within the bounded budget, rather than globally weakening
   hard requirements or declaring purchase-ready on an incomplete plan.
   Derive names, arguments, enums, nested paths and return structures from
   each actual schema; the visible `find_goods` alias must not become a
   fixed universal lookup.
4. Add ordinary real-schema end-to-end admission tests and missing/wrong-role
   negative controls, separately from adversarial semantic safety fixtures.
   The valid scripted control here proves that the engine can purchase under
   its ideal adapter; it says nothing about real-model extraction success.
5. Preserve MULTI's joint-constraint/ranking niche while fixing admission and
   acquisition liveness. Do not infer a better specialist policy until the
   agent actually reaches its decision stage and its behavior can be measured.

No miner source, generated artifact, historical review, validator result or
Anthony working change was modified for this investigation.
