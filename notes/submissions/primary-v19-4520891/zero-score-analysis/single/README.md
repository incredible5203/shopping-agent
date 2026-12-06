# Submitted SINGLE / free: zero-score source audit

## Exact target and evidence boundary

This audit uses `452089163f19fa14ab5908fdff54bccdbc550e28:miners/01_single_precision/agent.py`, identity `single_precision.verification_fsm.v19`, SHA-256 `05d0da80be7d67033d30c30a3202892c755c4b1fdcd7cf53f0aa818a7bcea3b5`. Line numbers below refer to that immutable Git artifact. The ledger associates this local artifact with submitted version `06b15a8d-a3e6-7b9b-8000-30a38726712f` from the operator's receipt; no uploaded-code hash witness is available.

The public [run receipts](../raw/free/runs.json), [problem/task records](../raw/free/problems.json) and 60 public feedback receipts were inspected. Although individual feedback has `query:null`, `qualifying_tasks[].task_id` maps all 30 tasks to their public initial `goal_text`; the probe uses that actual goal. Raw model responses, full initial policy/tool schemas and miner stderr are unavailable: the public evaluation-log bundle requests returned `ARTIFACT_NOT_FOUND`. A source-level reachable stop is not proof that the live model took that particular branch.

## Demonstrated live behavior

- Both qualifying validators returned score 0 for 30 episodes each, with sandbox exit code 0, inference failure count 0, and 63 / 64 inference calls costing approximately $0.889114 / $0.886755.
- All 60 episodes have `did_not_finish` / `agent_stopped`; 58 have no recorded environment step. Two episodes made three `find_goods` calls in total. No detail, shopper message, cart mutation or purchase is visible.
- Episode [`08713c8c-3761-4894-8fd8-f390eb8925d0`](../raw/free/feedback/08713c8c-3761-4894-8fd8-f390eb8925d0.json), task `t-fc0b16b797`, searched for `prescription glasses` once. The result contains four actual listings, `count_count:653` and `further:"vuvepa4"`, and then the miner stops.
- Episode [`97e5cd26-e492-43e8-8c6d-d6a8035478ad`](../raw/free/feedback/97e5cd26-e492-43e8-8c6d-d6a8035478ad.json), task `t-38edeb49f9`, searched for `dining room sets` and then `dining room set`. Both results contain the same four listing IDs, `count_count:377` and the same continuation value. The miner stops without opening any listing.
- The public `search_call_count` field is zero even for these three visible `find_goods` actions. Count semantic search actions from the interaction, not that field alone.

This establishes a failure to enter or sustain actual shopping. It does not measure product eligibility, hidden-need discovery, final-price protection, recovery or the intended specialist ranking advantage: none reaches its normal product-detail/purchase workflow in the visible SINGLE traces.

## Reachable explanations for zero recorded environment steps

| Source boundary | Frozen lines | What can produce an empty interaction | Evidence classification |
|---|---:|---|---|
| Prefinished/configuration/setup | 5436–5458; 435–443 | A prefinished policy, unsupported inference provider/model pin, malformed policy/tool schema/max_steps, or a caught constructor exception returns an empty dialogue. | Reachable source paths. A universal setup/configuration failure cannot explain the positive inference totals and three successful environment calls; subsets remain unresolved without per-episode logs. |
| Initial semantic compilation | 622–782; 785–865; 5335–5342 | The initial contract and one repaired contract remain incomplete or fail strict item, argument-path, monetary, objective, procedure, source-span or graph validation. The miner returns before a tool action. | Strong architectural hypothesis for many zero-step stops, not an observed per-episode reason. The synthetic offline probe demonstrates this exact two-extraction/zero-action branch. |
| Inference output acceptance | 258–370; 537–583 | Invalid/truncated JSON, unusable receipt/message, model-identity mismatch, reported thinking, local context/deadline limits or model quarantine prevents an accepted compiler object, even when the proxy counted the HTTP response as an inference success. | Reachable; individual live trigger unresolved. Two successful search episodes disprove blanket claims that the provider or environment endpoint never worked. |
| Loop does not start | 5358 | Valid compilation followed by zero max_steps or exhausted miner deadline produces no action. | Reachable. Approximately 28-second whole-run durations do not support claiming that every episode consumed its 270-second miner deadline. |
| Monetary debt cannot be clarified | 2631–2650; 5359–5363 | A valid partial-money contract still has no safe registered clarification, usable message tool, message budget or completion reserve. The first loop exits. | Reachable; live occurrence unresolved. Hard monetary uncertainty must remain protected rather than being bypassed. |
| Valid compile but no dispatchable plan | 2281–2297; 4569–4629; 5369–5431 | Required procedure, unresolved dependency, missing/incompatible role binding, argument binding, absent usable search/detail route, opening-only candidates, reserved steps or exhausted bounded search leaves no action. No-fit is unproved, decline is unavailable, and the no-progress check exits. | Reachable; distinguishes valid compilation followed by inaction from compilation failure. Roughly two model calls per episode do not distinguish these cases. |
| Local/transport action rejection | 1287–1353; 5453–5458 | A locally blocked action or rejected/ambiguous `/environment/call` returns or raises before a successful world step; caught exceptions return the current empty dialogue. | Reachable; public zero world steps do not prove zero attempted HTTP requests. |
| Other caught native error | 5453–5458 | A listed native exception after construction returns the current dialogue, with only `error_class` in the terminal telemetry event. | Reachable; exact caught error unavailable. Exit code 0 does not establish semantic success. |

In particular, **58 zero-step episodes must not be reported as 58 proven compiler failures**. The aggregate call counts are consistent with early compilation/acceptance trouble, but also with successful compilation followed by bounded action-planning failure.

The local upstream `ProxyClient._record_inference_result` (workspace `public/oro/src/agent/proxy_client.py`, lines 566–597 in the pinned reference) records non-null response bodies as inference success. It does not run the miner's JSON/type/model/semantic checks. Therefore `inference_failure_count:0` cannot rule out rejection of all meaningful model outputs by the miner.

## Concrete observation-decoding fragility

The actual positive traces use the randomized result collection `listings_set` and title/stock/category fields `name`, `stock_ok`, `aisle_name`. Frozen `observe` performs a technical fallback walk only through `products`, `items`, `results` and `records` (1507–1519). For another collection name, discovery depends on the model returning correct explicit record paths (1520–1534).

The [offline probe](offline_probe.py) loads and verifies the immutable artifact, disables network, and applies the actual glasses search observation under an explicitly synthetic policy wrapper. With a synthetic missing model record extraction, it discovers zero products. With grounded paths to the same four actual records, it discovers all four. [Results](offline-probe-results.json) retain both controls. This proves an observation-decoding fragility for the actual payload shape; it does **not** prove which records paths the live model returned, or that this alone caused either live stop. It is unsafe to solve the issue by adding the observed randomized key to a fixed lookup list.

## Development status and update priorities

The current implementation source was inspected without modification. [The recorded AST comparison](source-and-feedback-summary.json) finds its transport, model policy, extraction, compilation, observation, search, send, run and run_episode functions unchanged from the submitted artifact. Anthony's concurrent downstream refused-offer/approval repairs therefore do not address these upstream failure boundaries. This is a snapshot observation, bound to the latest source SHA recorded in that JSON, not a claim about future builds.

1. Establish per-episode first-failure evidence: distinguish valid response, accepted extraction, compiled request, selected next action, dispatched environment call, accepted observation and terminal decision. Preserve the actual failed validator/source paths and exception reason, rather than only hashes or an exception class.
2. Obtain a real initial policy/schema and actual model response witness for the submitted version or a separately authorized controlled run. Use offline replays of captured responses before selecting the narrow repair. This analysis did not authorize or perform paid inference or another submission.
3. Give actual-schema role/path compilation and read-only search/observation decoding explicit native completion acceptance gates. Preserve hard obligations and exact quoted authority while allowing validated partial information to support safe read-only progress; do not make a purchase permissive merely to raise activity counts.
4. Validate randomized collection/field names from declared schema and observed structural evidence, with ambiguous paths remaining unknown. Keep the actual `listings_set` payload as a visible regression witness, plus independent renamed controls; avoid an observed-key exception list.
5. After entry/decoding works, validate bounded pagination/coverage and the exact cheapest-fit objective under the actual tool semantics. The returned counts and cursor show that four opened or unopened rows alone would not prove global cheapest fit; no global infeasibility should be inferred from these stopped traces.
6. Only then judge SINGLE's intended verification/precision advantage with native specialist completion and resource evidence. Current zero live reward does not establish that the strategic idea is novel, historically unique, successful or intrinsically unsound.
