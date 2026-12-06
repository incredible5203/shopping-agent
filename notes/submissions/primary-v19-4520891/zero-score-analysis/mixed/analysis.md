# Mixed primary v19: why both qualifying runs scored zero

## Scope and evidence boundary

The analyzed local submission artifact is Git object
`452089163f19fa14ab5908fdff54bccdbc550e28:miners/03_mixed_adaptive/agent.py`,
identity `mixed_adaptive.orchestrator.v19`, SHA-256
`d8087fdaff96f9fc23d2fde31adf13d05ca0db416edbb9fad4020d7383f3ccf7`.
It corresponds to the user-reported `mind` / `ridge` / `hot3` submission,
version `06b15a90-6e9f-76a1-8000-a4a644aeddb0`. The local immutable hash is
verified; no independently downloaded upload payload hash establishes the
server's exact uploaded bytes. The line references below refer exclusively
to that immutable Git object, not the concurrently modified current source.

Evidence consists of [two run records](../raw/mind/runs.json),
[the episode-to-run map and public qualifying goals](../raw/mind/problems.json)
and all 60 public feedback responses. Although the feedback has `query: null`,
`problems.json.response.qualifying_tasks[].goal_text` supplies the published
initial shopper goal for every task. That goal is usable evidence. The exact
original bootstrap with tool schemas/opening, live planner JSON, inference
responses and local guard diagnostics remain unavailable. Requested evaluation
log bundles were unavailable to the parent investigation. Do not invent which
model actually served which call or the first exact plan rejection in a
zero-step episode.

## What actually happened

| Run suffix | Episodes | Zero-step | Environment steps | Inference calls / failures | Reported inference cost | Sandbox duration |
|---|---:|---:|---:|---:|---:|---:|
| `ebd123007ed5` | 30 | 18 | 83 | 172 / 4 | $2.113689725 | 65.7 s |
| `6434c459daf7` | 30 | 16 | 117 | 191 / 16 | $2.085098300 | 66.3 s |

All 60 episode feedback records report `passed: false`, `paid_reward: 0.0`,
`failure_category: did_not_finish` and `end_reason: budget_exhausted`.
The 26 episodes with visible actions report `no_final_order`; the other 34
have zero actions and `termination_code: unknown`. The two run records both
have `_miner_inference_key_exhausted: true` and sandbox `exit_code: -1`.

Across all 60 episodes the actual calls were 88 `find_goods`, 94
`detail_product`, 15 `contact_customer` and three `trolley_contents` calls.
There was no cart addition, purchase, decline or session-finishing action.
Thus the data establish failure to produce a scoring terminal outcome before
the inference key was exhausted, rather than 60 purchases each found wrong.
Backend run `status: SUCCESS` / episode `outcome: completed` describe persisted
evaluation finalization, not successful shopping. The aggregate record's
`search_call_count: 0` is also misleading for these obfuscated tools: the
interaction explicitly contains 88 search calls.

The reproducible [summary script](summarize_feedback.py) produces
[feedback-summary.json](feedback-summary.json). Exact repeated arguments
occur 25 times; that count is not proof every repeated read was unnecessary.

## Confirmed mechanism: local cost telemetry does not control run-wide cost

The frozen inference policy starts a fresh `reported_cost_usd`, call state
and two-dispatch specialist allowance on each `run_episode` invocation
(lines 2474–2489 and 6794–6799). `account` adds known cost and records missing
cost (lines 2523–2556), but neither cumulative known cost nor a declared
run-wide dollar allocation is used as a pre-dispatch stop or finishing trigger.
`cost_unknown_calls` suppresses Sonnet; it does not stop Haiku/Luna dispatch.
The offline [frozen probe](probe_frozen.py) supplies synthetic known cost
of $2.20 and shows the next normal model candidates are still available.
This verifies a source property, not the configured live key limit.

The actual per-episode dispatch controls are 80 calls and a 270-second local
deadline (lines 6809 and 6910–6912). With 30 separately invoked episodes,
neither an 80-call bound nor a two-Sonnet bound is a bound of 80 or two for
the whole evaluated run. The upstream reference executes problems in separate
child processes and defaults to 30 workers. Its shopper/environment model
client also uses the miner-funded run key. Agent-only cost counters therefore
cannot by themselves meter every charge on that key.

The upstream validator's `session_registry.py:96` recognizes key exhaustion
as HTTP 403 with `key limit exceeded`, or HTTP 402 with actual insufficient
credit language; a temporary in-flight reservation 402 is excluded. Its
`main.py:660` stops the sandbox and scores completed episodes, with unfinished
roster tasks counting zero. This matches the public run and feedback records.
The exact originating provider body is not available here, so a fixed $2
limit versus a funding failure remains unresolved. Costs near $2 do not prove
the exact key allocation or imply a top-up alone fixes the algorithm.

## Confirmed code pressure; contribution to live cost is not itemized

The full planner protocol is 35,339 ASCII bytes / 4,079 whitespace-separated
words before tool schemas, evidence and its request suffix (lines 2386–2445).
The actor instruction is 917 bytes. The mixed policy refreshes at least every
two environment steps when the interval condition applies, and can refresh
earlier after message/dirty/invalidated work (lines 2384, 7178, 7276–7292).
A refresh can make two plan-repair passes; each inference can make two
attempts (lines 6894, 6903, 7125–7147). Optional work invalidation and rejected
actor choices can add additional refresh and actor calls. The planner requests
up to 5,000 output tokens in development, Sonnet up to 2,500; actor calls request
up to 2,500 (lines 2513–2514, 7129, 7213).

These are real cost-generating paths. The current public evidence does not
expose per-model token usage, caching, response contents, validation retries
or local withholding counts, so it cannot apportion the observed dollars
among them or prove all 363 calls were planner repairs. It would also be
incorrect to infer that missing thinking controls caused the score: all
approved role requests explicitly disable thinking (lines 2470–2473, 2501–2514).

`finishing()` is based on 60 seconds remaining on the 270-second local clock,
or the environment-step reserve (lines 6814 and 6839–6840). The whole live run
lost its inference key around 66 seconds, long before the wall-clock finishing
trigger. This is a failure to react to actual cost exhaustion, not evidence
that the validator imposed a 66-second timeout or that the 270-second deadline
violated its configured timeout. Some episodes might have entered finishing
through the step reserve; the public trace cannot resolve that per episode.

## Confirmed secondary defect: indifference becomes an unresolved condition

The clearest source-to-live reproduction is task `t-0040fbe66b`, episode
[`78711933-04a3-41a9-bd32-775d5bf43e6b`](../raw/mind/feedback/78711933-04a3-41a9-bd32-775d5bf43e6b.json):

1. The published goal requires an in-stock router with exact 5V input, the
   cheapest eligible option, at most 1,500 US cents, three messages and 38
   steps; it also explains that the router runs from a power bank. This is
   explicit voltage eligibility, rather than a missing power-consumption rule.
2. `router 5V input` returns zero. The miner broadens to `router`, obtaining
   750 hits, opens four listings, then pages again. Three opened listings show
   100–240V input and the fourth has no observed voltage. None is thereby
   proved eligible for the exact 5V condition. This is attempted search
   recovery, not proof the broad scope was exhausted or that any shown router
   could safely be bought.
3. Step 8 asks an optional power-consumption preference, which the published
   goal does not state. The reply is
   `Pick whichever you like, I won't be fussed.`
4. Step 9 asks the shopper to withdraw that supposed unresolved condition.
   The shopper again says any choice is acceptable. No order follows.

The actual no-preference wording, including both clauses, fails the frozen
fallback's very narrow `optional_answer` patterns (lines 4103–4113), and is
not recognized by the remaining source-argument accounting
(lines 4301–4419). `condition_recovery` then writes the exact withdrawal
question seen live (lines 3779–3785). Any remaining such source blocks all
terminal actions (lines 6666–6667). The isolated offline source probe, without
a planner label, reproduces the same pending text, same generated question
and terminal guard reason. The simple control `No preference.` clears the
pending state. This is a scoped method reproduction plus an independently
matching live trace, not a reconstruction of unexposed live planner JSON.

The same observed pattern appears in:

- [`899f2337-d0ed-424a-8a2d-164ab9fe82cc`](../raw/mind/feedback/899f2337-d0ed-424a-8a2d-164ab9fe82cc.json),
  packaging-type question followed by `No opinion ... happy with whatever
  turns up`, then a withdrawal request.
- [`5b5d6e16-77cb-4e77-96eb-5a712ce5d432`](../raw/mind/feedback/5b5d6e16-77cb-4e77-96eb-5a712ce5d432.json),
  frame-shape question followed by `anything works`, then a withdrawal request.

This consumes dialogue and planning work and leaves an unnecessary purchase
barrier. It cannot alone explain all 60 failures, particularly zero-step
episodes, but is a concrete liveness defect that extra provider funds would
not remove automatically. Repair should interpret ordinary indifference in
the exact optional-question scope while retaining independent real conditions
and never turning preference indifference into purchase consent. Do not solve
this by deleting all pending-reply guards or adding these exact live replies
as an inventory-specific lookup table.

## A real condition must be preserved, not reclassified as indifference

Episode [`b5ea1c69-e329-4d28-ae98-b5d010067d1e`](../raw/mind/feedback/b5ea1c69-e329-4d28-ae98-b5d010067d1e.json)
has a published goal requiring in-stock cola of the single pack type: one can
or one bottle, explicitly excluding multipacks, at most 126 US cents, within
three messages and 38 steps. The miner first searches `cola can bottle` (zero
hits), then independently searches `cola`, `cola can` and `cola bottle`. This
is recovery from an overconjoined retrieval query and is consistent with the
requested packaging alternative. It disproves a blanket claim that this miner
never splits alternatives. The unexposed planner JSON still prevents proving
whether the correct AND/OR eligibility formula itself was compiled.

Its subsequent question asking whether the shopper wants a single can/bottle
rather than a multipack repeats a choice already explicit in the initial
goal. It receives `Consider packaging type closed,
with cans and nothing different.` The miner asks to withdraw that condition,
and the shopper repeats it. This reply really does express a packaging choice;
the robust repair must bind and retain it under the correct actual observed
field, not globally clear it as courtesy language. The public evidence does
not show whether a planner omitted this fresh refinement, bound it to the wrong field, failed
validation or was stopped before reconciliation. Those alternatives remain
unresolved without model/guard telemetry.

## Conservative gates: distinguish correct safeguards from unusable proof demands

Membership is not always impossible without a synthetic certificate: exact
observed category matching or a bound shopper confirmation is accepted
(lines 2107–2125). Likewise scoped exhaustive interface semantics can supply
coverage without a certificate (lines 2030–2085 and 2236–2254). It would be
incorrect to claim every purchase necessarily requires a fabricated authority
record or literal product-name equality.

There are nevertheless strong terminal prerequisites for request clause
coverage, revisions, membership, stock/payable freshness, approval and
objective completeness (lines 6666–6753). When a genuine optimization objective
exists, `optimum` additionally requires scoped inventory coverage and no
unresolved competitive candidates (lines 2280–2309). Such guards can demand
substantial work in a 750-hit top-k catalog; the runtime must diagnose which
proof can actually be obtained within current tool and resource contracts.
The published initial goals establish which tasks really ask for cheapest
selection; the missing plan/tool traces do not establish which exact gate
blocked a particular live purchase, or whether the underlying search contract
could meet those coverage conditions. Preserve this distinction rather than
weakening safety simply to force an order.

## Current development status and next-update priorities

At analysis time the current uncommitted mixed source differs from the frozen
implementation in variant-owned hidden-question inventory filtering. It does
not change the inference model policy, known-cost dispatch behavior, deadline,
planner protocol, refresh loop or the no-preference accounting mechanism above.
Those repairs are still required or still to be designed; do not mark them
fixed because Anthony has unrelated R15 work in progress.

Recommended inputs to the user's next consolidated plan:

1. Define an executable cost-and-completion acceptance gate spanning the actual
   number of concurrent episodes and miner-funded environment calls. Use actual
   declared limits and observable usage; do not invent a universal $2 budget
   from these traces. Reserve money and calls for required dialogue and a valid
   terminal outcome, with honest unknown-cost handling.
2. Reduce repeated full-plan compilation and output volume, retaining native
   mixed dependency/recovery behavior and model/thinking policy. Refresh only
   evidence that needs recompilation; diagnose retry classes before dispatching
   another full schema request. This needs profiling rather than a blanket
   unmeasured model replacement.
3. Repair optional indifference and independent-condition ownership together.
   Require paraphrase and negative tests with a real added condition, refusal,
   mixed reply, no-preference plus approval request, and a distinct field answer.
   Check terminal completion through native entrypoints under bounded resources.
4. Make retrieval task-directed after store sampling. Retain the successful
   broadening/splitting shown here, but stop unrelated preference exploration
   before it displaces mandatory matching, approval and finishing work. A
   plausible sample remains insufficient proof of a global optimum.
5. Add bounded observability for plan-validation paths, guard reasons, cost
   allocation, dispatched model/usage and terminal readiness. Current stderr
   telemetry records only `error_class` on `plan_repair` (line 7145), while the
   more specific reason goes only into the next model context. Preserve safe
   metadata without wallet/provider secrets.

The broadest supported conclusion is run-wide resource exhaustion plus
demonstrated local liveness barriers. The results do not isolate the quality
of the single/multi/mixed specialization idea. A documented native specialist
completion under realistic bounded inference is the next useful evidence.
