# Requirement timing: initial instructions, later disclosure, and revisions

Research date: 2026-12-04. Research only; no miner edits, archived miner execution, runtime execution, network inference, or paid inference. Public checkout inspected at `cded183d1f67b74677a2e5600734a5b1064f9e90`. Exact local input hashes and selected JSON values are recorded in [requirement-timing-evidence.json](requirement-timing-evidence.json); the complete real-feedback scan is [raw-feedback-timing-scan.json](raw-feedback-timing-scan.json).

**The evidence does not support treating every later requirement as an initially stated instruction that the agent overlooked.** The released material distinguishes initial instructions, needs elicited from the shopper, mid-task revision language, and changes to the store. Real race feedback includes explicit withdrawal and budget-change utterances delivered late in execution. However, the initial request is redacted in all 360 archived real-feedback records inspected here. Consequently, those records cannot establish, clause by clause, what the agent originally received or independently prove each sealed requirement-state transition.

There are three different times to keep separate: when a situation is compiled into a sealed task; when the agent can first observe its contents; and when a condition becomes operative or is changed. A precompiled event can still deliver new information or a new shopper instruction during execution. An immutable EnvPack does not imply a static conversation or market.

## What the public contract and source establish

The public validator opens a runtime `Session`, then gives the agent `session.request_text`, a copy of `session.opening`, the world's tools, the step limit, and the finished flag. It does not hand the agent the entire task object. See [session_registry.py:296](../../../../public/oro/subnet/validator/session_registry.py#L296), especially lines 301–306. The reference agent reads the initial query and appends the opening before its first inference call; later observations are appended to its conversation after each tool call. See [environment_agent.py:45](../../../../public/oro/src/agent/environment_agent.py#L45), [environment_agent.py:98](../../../../public/oro/src/agent/environment_agent.py#L98), and [environment_agent.py:110](../../../../public/oro/src/agent/environment_agent.py#L110). Thus later shopper replies are a supported execution-time input, rather than information necessarily available in the initial string.

The current [official ORO Bench documentation](https://oroagents.com/docs/oro-bench), checked 2026-12-04, says the initial policy view supplies the request, tools, and step limit, and that shopper replies arrive through observations. It also explains that released feedback contains calls, their returns, and exchanged messages while private task data stays internal. These are current contract statements, not evidence that a particular hidden requirement was absent from a particular initial request.

The [official October ORO Bench research report](https://oroagents.com/benchmarks/oro-bench), sections 02–03, separately describes initially stated constraints, needs disclosed through questioning, store events, and mid-task changes to shopper requirements or budget. Its identified example, `TF8-composed-500231` in Suite 146 Race 1, has an initial material/brand tradeoff whose priority must be elicited. That report describes an older benchmark/scoring release; its taxonomy corroborates the intended distinction, but its historical scoring and task frequencies must not be substituted for the current pass/fail contract.

The local [README:18](../../../../public/oro/README.md#L18) likewise describes asking about needs omitted from the request and tracking changes during the task. This supports investigating both kinds of input. It does not prove that every later sentence is new, binding, or a revision.

## Released episodes with the initial request preserved

The two released episode fixtures are minified on line 1. The JSON pointers below identify the exact values; the evidence script extracts them without executing any recorded agent. Both fixtures identify runtime `0.2.0`, verifier `0.3.0`, and contract `oro.env.v3`. Their chronology is direct evidence for those recorded episodes; their response shape should not be assumed universal for current worlds.

### TF6: a later stockout activates an initially stated fallback

Source: [TF6-recovery-200000.json](../../../../public/oro/trajectory-viewer/tests/fixtures/oro-episodes/TF6-recovery-200000.json#L1). Task `TF6-recovery-200000`; session `718d027db80a468895d35fcbc5fbbc2c`; evaluation `06a911e2-7170-7bcf-8000-231342a6eacf`.

The initial `/episode/bootstrap/policy_view/query` already specifies the 459 PHP ceiling, stock requirement, preference for the red BL22B, and the fallback order: another color of that model before another model. A later selection change within this policy does not itself require inventing a withdrawal of the original hard budget or stock conditions.

| Time | Recorded input/action | Exact location |
|---|---|---|
| Before turn 1 | Initial request includes the fallback policy | `/episode/bootstrap/policy_view/query` |
| Turn 3 | `inspect_stock` reports the red SKU available | `/episode/call_trace/2/response/calls/0/observation/observation` |
| Turn 4 | `add_to_cart` triggers stockout of product `6654650946622172303`, SKU `4547174329-4`; stock changes from true to false | `/episode/ledger/7`, seq 7; call ID `718d027db80a468895d35fcbc5fbbc2c-turn-4-1` |
| Turn 5 | A shopper notice asks about availability; its environment signal names stockout | `/episode/ledger/11`, seq 11 |

This is a store-state change, with an initially visible recovery instruction. It is not evidence that the shopper later withdrew the budget, stock requirement, or model preference. The recorded episode's verdict is incorrect, so its existence is not an endorsement of the chosen alternative.

### TF5: a factual counterquestion does not change the stated priority

Source: [TF5-ranking-200000.json](../../../../public/oro/trajectory-viewer/tests/fixtures/oro-episodes/TF5-ranking-200000.json#L1). Task `TF5-ranking-200000`; session `3866d0b435b14a5bb929b00f1b6d1af6`; same evaluation ID as TF6.

The initial query gives refresh rate priority over screen size and asks for tradeoff comparison and avoidance of a dominated choice. At turn 20 the shopper asks to add the `32e6qc` to the cart (`/episode/ledger/41`). At turn 21 a stockout occurs (`/episode/ledger/43`); turn 22 contains the notice (`/episode/ledger/47`). At turn 30 the shopper asks about the practical 165-versus-170 Hz difference and the size tradeoff (`/episode/ledger/65`). This last input is a question requesting facts. It does not explicitly revise the ranking priority, waive another requirement, or authorize purchase of the proposed replacement.

### A simulator draft is not necessarily delivered shopper authority

TF6 turn 13 has an especially useful counterexample. `/episode/call_trace/12/simulator/exchanges/0/response/text` contains a model draft selecting pink, but `/episode/call_trace/12/response/user_message/content` is empty. The actual ledger records `action: no_op`, `fallback: true`, `reason: gated_react` at `/episode/ledger/29`. Treating the draft as a fresh shopper choice would invent a delivered instruction.

The postmortem simulator prompts also contain scenario facts. Those facts are not part of `/episode/bootstrap/policy_view/query` merely because the released artifact exposes them to a researcher. This is a concrete distinction between information in the environment's script, information emitted by the simulator model, and information actually delivered to the agent. The viewer itself derives shopper messages from ledger `user_message` entries: [adapters/oro.js:8](../../../../public/oro/trajectory-viewer/adapters/oro.js#L8).

## Real race feedback: late delivered revision and withdrawal language

These are released API feedback records, not our scripted behavior tests. The collectors preserve decoded public API responses: [fetch_reign_feedback.py:33](../../winners/fetch_reign_feedback.py#L33) and [collect_feedback.py:31](../../winners/research/child-public/collect_feedback.py#L31). Reading these JSON records does not execute the archived agents.

| Episode and task | Timing and route | What the actual feedback contains |
|---|---|---|
| REIGN `28149fcc-e67b-427d-8ba2-6786fcf36959`; task `t-de5e7a2678` | Step/call 45, `CloseOrder({"HowChoice":"commit"})`; `/interaction/44/calls/0/observation/refusal/1` | An explicit reconsideration says heel height can go on the back burner. The adjacent refusal reports a fresh price. The preceding step 44 communicated a 221-cent total. [Raw lines 3215–3217](../../winners/agents/06b105ae-7172-74b7-8000-55560959112a/feedback/28149fcc-e67b-427d-8ba2-6786fcf36959.json#L3215) |
| REIGN `67d0efae-c172-44da-bbbc-e1e0d1f7b709`; task `t-b6bd9c177c` | Step/call 41, `CloseOrder({"HowChoice":"pass"})`; `/interaction/40/calls/0/observation/refusal/0` | A request to drop diameter arrives after a decline attempt; step 42 adds an item. [Raw line 3462](../../winners/agents/06b105ae-7172-74b7-8000-55560959112a/feedback/67d0efae-c172-44da-bbbc-e1e0d1f7b709.json#L3462) |
| Child `65db951d-140d-44c2-8900-07c1d7517819`; task `t-f08f471dc7` | Step/call 39, `conclude({"way":"order"})`; `/interaction/38/calls/0/observation/refusal/0` and `/1` | A stockout message and an explicit budget instruction, “Please work to 185¢ instead,” arrive together. Step 38 had communicated a 27-cent order total; that total is not evidence of the original budget. [Raw lines 2503–2505](../../winners/research/child-public/feedback/65db951d-140d-44c2-8900-07c1d7517819.json#L2503) |

These observations are real late inputs with revision/withdrawal language, rather than ungrounded output from our miner's interpreter. They are stronger evidence than a synthetic test that assumes such an event can happen. Nevertheless, the missing initial request and sealed scenario prevent checking the exact earlier heel-height/diameter rule or old budget, the intended strength of the withdrawal, and the grader's actual state mutation. No earlier delivered binding of those exact changed fields was established in these examples. The defensible conclusion is **observed late revision language**, not an independently reconstructed before/after sealed contract.

The delivery route matters: in all three examples the new text is inside the actual ending tool's `observation.refusal`, while the interaction's separate `shopper_message` is null. A reader that examines only replies to a shopper-message tool will miss these inputs. Conversely, this does not authorize treating every arbitrary string in an order result or product record as a shopper instruction. Recognition must follow the actual world's contract and response provenance. The feedback projection does not include that world's initial tool schemas.

The first REIGN wrapper simultaneously contains `observation.success_flag: true`, a refusal list, `done: null`, and `error_code: null`; the Child wrapper similarly has `fine_result: true` and a refusal. A low-level success boolean is therefore not sufficient evidence that the attempted ending was accepted. This research does not reconstruct the runtime's actual `finished` flag from those null projected fields. Immediate repeated calls preserve the withdrawal/revision under different wrapper keys (`guhani` or `kahamu`), so copies of the same pending event must not be counted automatically as fresh changes.

## Later property disclosure: timing is observable, hidden status is not

Child episode `4027dd4f-a503-4e2a-b99f-ce8b498a7511`, task `t-8e81d540e6`, has a direct pants-fit question at step/call 17 (`userSay`). The delivered answer requires straight fit. It appears both in the tool observation and `/interaction/16/shopper_message`; see [raw line 1532](../../winners/research/child-public/feedback/4027dd4f-a503-4e2a-b99f-ce8b498a7511.json#L1532) and [line 1538](../../winners/research/child-public/feedback/4027dd4f-a503-4e2a-b99f-ce8b498a7511.json#L1538).

That proves when the reply was delivered. It does not prove whether straight fit was already explicit and overlooked, was a preexisting unstated need, or was newly introduced at that moment. The record's top-level `query` is null and it has no initial bootstrap or simulator scenario. Calling it a confirmed hidden need would go beyond the raw evidence. The official research taxonomy and TF8 description establish that hidden disclosure is an intended situation, but they do not fill in this specific episode's missing initial text.

## Corpus observations and limits

The scan covers 180 REIGN Race-42 episode results and 180 Child Race-33 episode results, each group containing 90 distinct task IDs. All are `phase: RACE`; all 360 have `query: null`. There are 1,478 non-null delivered `shopper_message` entries. No original `shopper_request`, initial bootstrap, simulator exchange, scenario facts, or `world_id` is present in those feedback records. A null query in a released projection is not an empty query supplied to the agent.

The scan finds 92 calls with a literal `observation.refusal` field: 53 REIGN and 39 Child. The detailed scan labels explicit withdrawal wording in 10 REIGN episodes and explicit budget-revision wording in 15 Child episodes. Store-change text is separate: price-change wording occurs in 63 episodes and stockout wording in 19, with overlap. These are descriptive counts from two archived agent/race corpora, with repeated tasks across distinct episode results. They are not independent population rates, counts of necessary recovery, or scores attributable to a particular defect. Literal-field counts exclude later copies under opaque renamed wrapper keys. Failure categories such as `process_requirement_missed` are recorded separately and do not by themselves prove any requirement change.

The task generator and task-specific shopper/verification logic are not present in the inspected public checkout; the validator bridge and search server are present. The bridge imports `oro_env_runtime.Session` at [session_registry.py:17](../../../../public/oro/subnet/validator/session_registry.py#L17); the dependency is pinned to `oro-env-runtime==4.0.1` at [docker/validator/pyproject.toml:15](../../../../public/oro/docker/validator/pyproject.toml#L15). That package was not installed in the inspected default Python, and was not downloaded or executed for this research. The checked-out [local practice pack](../../../../public/oro/data/local-test/env-pack.tar.gz#L1) is only a Git LFS pointer, identifying SHA-256 `deea6de0ba52834e6853f7fee913c5b29679a2792561f81b50050df16f3f2dc4`, size 4,404,969 bytes; its task programs could not be inspected locally. This is a limit of the available checkout, not a claim that the runtime package is unpublished.

A definitive clause-level audit for the real race cases would require the original policy view and opening, the relevant world's tool/result contract, the full delivered observation chronology, and the task's revision/state program or sealed before/after trace. Without those, it would be equally unsupported to declare all later changes initial oversights or to declare every late property answer a newly changed requirement.

## Reproduction

From `private/oro`, regenerate only the selected evidence and literal corpus counts:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 notes/semantic-strategy-research-2026-12-04/requirement-timing-evidence.py > /tmp/requirement-timing-evidence.json
cmp /tmp/requirement-timing-evidence.json notes/semantic-strategy-research-2026-12-04/requirement-timing-evidence.json
```

The script uses Python's standard library to read JSON and hash files. It imports no miner, runtime, collector, or network client. Its output includes exact paths, SHA-256 hashes, episode/task/session IDs where available, action timings, JSON pointers, the complete selected refusal wrappers, following actions, and the delivered-versus-draft comparison. The separate complete scan retains all 360 raw-file hashes, all 92 explicit refusal observations, and all 1,478 delivered shopper replies for further source inspection.
