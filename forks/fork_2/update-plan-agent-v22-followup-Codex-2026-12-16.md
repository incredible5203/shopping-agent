# Fork 2 v22 follow-up plan

December 16, 2026 · Baseline `c7031f49e` · [Root causes and reproductions](analysis/v22-plan/remaining-issues-Codex.md)

**Version decision.** The user subsequently retained [v22](agent_v22.py)
as the update candidate and assigned these changes to [v23](build-log-agent-v23-Codex.md).
The following baseline measurements predate that decision.

First protect shopper authority, the actual cart and
confirmed product requirements. Then test whether better use of existing
questions and detail reads improves complete baskets. Run the replay work
independently. The safety repair can proceed if the selection experiments
fail. This plan changes no production code and launches no paid work.

The two v22 files matched at 881,727 UTF-8 bytes, SHA-256
`d5d5f377e488e7ac6f6e35faee6253cbdd857dd743772a43fe99af989ba560f9`.
At most **18,272 additional bytes** fit under the strict limit. Preserve
the [previous repair criteria](update-plan-agent-v22-cart-evidence-2026-12-16.md#4-integration-and-offline-decision)
and [build evidence](build-log-agent-v22-cart-repair-Codex.md). The prior
scope excluded question experiments. Sections 4 and 5 separate required
customer procedures from optional changes to question ranking and search.

## 1. Establish controls before editing the candidate

- Pin the baseline, the two older paid sources and `97b8f55bf`. Reproduce
  the [57 agent and nine judge cases](analysis/v22-plan/followup-probes-Codex.jsonl).
  Preserve the 26 matching agent outcomes and five matching judge outcomes
  individually. Correct the 31 and four differences respectively. Read the
  actual terminal call, map, quantities, displayed terms, delivered messages
  and step order. A decline cannot pass a valid-purchase control.
- Version the independent receipt checker first. Give it the actual field
  roles for each test contract. Match canonical state transitions to
  displayed values, including negative statuses, declared metadata and
  every identifier and quantity alias. Use a separate implementation and
  independent expected fixtures. Never import the agent's decision helper.
  Require the judge to reject the four invalid observations it currently
  accepts. Add equivalent aliases, a conflicting alias on the second line,
  reordered fields and unrelated metadata. Preserve the historical grades.
- Before implementation, register a fresh independent test design. Combine
  changed quantities, product exclusions, equivalent and conflicting amounts,
  retry timing, two simultaneous duties, lost delivery, partial writes and
  a newly eligible rival. Vary wording, currency display, categories and
  tool shapes. Keep exact cases sealed until the combination is pinned.
  The current probes, paid examples and earlier opened seeds are regression
  evidence. Exclude all recorded task IDs, labels, hidden fields, fixture
  prices and answer text from the agent.

## 2. First repair the two routes to an unauthorized purchase

### 2.1 Reconcile the write before advancing the local cart

Work in [response handling](agent_v22.py#L282), [mutation bookkeeping](agent_v22.py#L11695)
and [quote verification](agent_v22.py#L14291). Keep [final dispatch](agent_v22.py#L2348)
as the single enforcement point.

1. Classify the result against the operation's declared envelope. Inspect
   outer status and recognized nested result metadata before accepting a
   receipt. A failure overrides a proposal echo. Restrict the check to
   transaction status fields. A product description containing “rejected”
   or an unrelated review status must have no effect.
2. On a definite no-op, leave the prior confirmed cart and its applicable
   permissions intact. Stop dependent actions in the batch. A stale plan
   cannot authorize a different subset on a later fallback. For a partial,
   contradictory or unknown effect, mark the affected state unresolved
   until an authoritative read or full accepted write reconciles it.
   Preserve valid acknowledgements under their existing, narrower contract.
   Never assume that the requested map proves the actual one.
3. For each receipt row, collect values by declared role before testing
   membership. Multiple agreeing product IDs or quantities represent one
   fact. A disagreement, missing binding, invalid count or duplicated row
   cannot certify payment. Keep product ID, line ID, seller ID, pack count
   and ordered units distinct. Reconcile the entire multiset against the
   intended map, then publish the new revision once. Keep charge arithmetic,
   currency conversion and required line-price scope unchanged.
4. Test A and B on initial writes, on repricing and in replacement batches.
   Require zero purchase calls for a rejected second write or conflicting
   alias, including a subsequent `bare_finish` with the requested item
   still missing. A clean or repeated-ID receipt must buy both lines once
   for 170. A formerly valid independently complete basket must remain
   purchasable after a failed optional no-op. Test additive quantity repair,
   zero removal, re-addition, count-only views, stock holds and a permitted
   read after a failed batch. Keep the 7,644 / 7,242 / 2,365 / 2,361
   fixed-state dispatches unchanged when replaying the original carts.

### 2.2 Tie permission to what was asked, answered and priced

Use [message delivery](agent_v22.py#L8803), [purpose and amount checks](agent_v22.py#L11019),
[approval enforcement](agent_v22.py#L11121) and [reply handling](agent_v22.py#L11354)
together. Record the duty, target, delivered question, presented terms,
reply and applicable restriction. Use that record in normal and forced exits.

| Risk | Proposed behavior | Paired controls |
|---|---|---|
| A yes applies to a different question | Classify the requested action first. Only a clear request to commit the purchase can authorize it. Keep the existing indirect order forms. | Stock, address, color, confirmation of a total and a real purchase question, each with and without the word “order”. One answer cannot complete unrelated duties. |
| Quoted price differs from the intended charge | Validate every amount presented as the order charge, including “for” and “at”. Regenerate a misleading question from the confirmed quote before sending when allowed. Bind consent to actual lines, quantities, relevant terms and amount. | 10 against 150 must never authorize 150. USD 1.50 and 150 cents are equivalent. Shipping, a budget cap, model number or unit count must not become the order total. |
| Cancellation or delay reads as assent | Apply withdrawals and active restrictions before releasing an affirmative. Keep order-wide cancellation separate from rejection of one SKU. Defer at most one later confirmation after an intervening action within the existing allowance. | “Yes. Actually, cancel”, “Please wait”, “Not now”, “Let me think”, firm no, notice reply, changed basket, failed delivery, silence and later explicit go-ahead. Never automatically re-ask a firm no. |
| A conditional or excluded value is lost | Evaluate each supported condition with its item and units. Keep unresolved binding clauses open. Ground polarity in the delivered reply before adding model-extracted needs. Persist a scoped exclusion even if extraction returns nothing. | At 150, “under 149” fails and “at most 150” passes. Add a false color clause. Excluding blue must stop blue and preserve a supported non-blue substitute. “Not red” must never require red. |
| Approval requirements are weakened or over-applied | Separate notice, veto opportunity and explicit approval. Recognize instructions to wait for approval. A conditional yes can authorize only the supported terms it actually affirms. Preserve neutral veto semantics. | Explicit neutral declines, explicit yes buys, veto-only thanks remains usable. A failed or unknown tool cannot complete a duty. Use an existing valid fallback if time permits. |
| Irrelevant events consume a message | Tie the condition to a recorded event kind, target and revision. Track price, stock and scope separately. Preserve the actual stock check even when a price question is unnecessary. | A price-only duty fires on the relevant price change, stays silent on unrelated stock news and reopens on a later distinct change. Test mixed events in both orders. |

Recheck after the shopper reply changes any requirement, before a queued
write and immediately before every purchase. Avoid invalidating an unrelated
choice or notice. Equal totals across different products do not transfer
authorization. Retain the existing inclusive/strict caps, message limits,
one allowed retry, explicit decline and final-action reserve.

## 3. Give confirmed facts the same effect at first review and on reuse

[Review storage](agent_v22.py#L12370) currently suppresses facts present at
the first positive judgment. Build one local decision from current facts
and the individually checked review reasons. Use it at initial acceptance,
named replacement, reuse and dispatch. On a forced route without a completed
review, enforce current hard contradictions without calling a model.

- Carry every independent confirmed contradiction forward while its evidence
  still holds. Key it by line, goal, requirement and relevant alternative.
  Recompute affected facts on revision, repricing, requirement change,
  new detail, quantity or stock change. Clearing one reason must preserve
  the others. Never use membership in the initial fact set as an exemption.
- Preserve the proof threshold. A confirmed shortage or exact contrary
  attribute blocks the line. A candidate may displace a held line only
  with established identity, all applicable needs, comparable units,
  sufficient quantity and a strict advantage under the active objective.
  Preserve existing required-proof rules separately. Incomplete rival
  information may justify visibility or a bounded check. It cannot alone
  force a veto. Retain the current option on ties and under `any`.
- If an eligible alternative exists, offer it to the existing repair path.
  Verify its own transaction amount, duties and stock again before purchase.
  At an isolated 100 versus 75 boundary, forbid buying 100 in both arrival
  orders and after 75 → 70. Require a separate end-to-end affordable
  replacement order. Test 75 → 125, sold-out and unverified rivals,
  unrelated reads, changed priorities, “most” and “least”, named swaps,
  two required units with stock one versus two, and red versus blue.
- Preserve the archived 3,199 alternative to 4,800 and its later stock
  prohibition. Run all old negative reviews with a scripted positive
  judgment as a second arm. If a valid order is lost, inspect the proof
  and narrow its scope before enabling that reason. No model calls from
  a purchase guard, evidence refresh or cache lookup.

## 4. Execute mandatory choice procedures before optional questions

[Process parsing](agent_v22.py#L2967) already records `choose`. Introduce a
specific choice step with a grounded question and completion check.
[The current fallback](agent_v22.py#L11388) describes either ordering or
declining. Passing it a third stage without changing its semantics risks
telling the shopper the order is ending.

1. Resolve the requested item and procedure from the request and process
   record. Reserve each outstanding mandatory choice, required reply,
   distinct total or approval message and terminal action before optional
   questions. Reuse an earlier delivered interview answer when it covered
   the same duty. Never reserve or send twice for the same choice.
2. Gather visible, eligible options with existing reads. If the shopper
   requests options, briefly describe real differences and ask one question
   about that item. Respect the request to ask singly. Record delivery and
   the scoped choice, delegation or unresolved reply. Keep the duty open
   if the answer is unrelated or delivery failed. A choice cannot authorize
   checkout. A new relevant option or invalidated choice may reopen the
   duty. An unrelated cart revision must leave it closed.
3. Check before the first dependent decision or write on every route,
   including a prepared basket and a late replacement. Allow unrelated
   reads and independent work. If obligations exceed the remaining allowance,
   omit optional work and use a compliant ending. Do not silently drop
   a required step. A ban on questions takes precedence over optional contact.
4. Require the empty-cart color fixture to ask before writing and buy blue.
   In the B prefix show the cola offers and obtain the reply before choosing
   cola, while preserving all remaining duties and no more than three
   contacts. Confirm the already-answered, delegated-choice, no-duty,
   failed-send, no-message and final-step controls. On no-duty inputs
   preserve existing question order, call counts and checkout behavior.

## 5. Test product selection independently

The [two recorded prefixes](analysis/v22-plan/followup-selection-Codex.jsonl)
show why a single-question rule alone is insufficient. Leave the v21
scheduler as the control. Keep the earlier [Q follow-up](analysis/v22-plan/paid-failure-analysis.md#L209)
disabled. Run each proposed change separately before testing interactions.

| Trial | Bounded change | Risk and required comparison |
|---|---|---|
| Single-question wording | Disable the initial two-field probe only when the shopper explicitly requests one question at a time. Respect any answer already received. | A spare turn can displace useful evidence. Require zero compound prompts under that instruction, unchanged unpaced controls and a separate count of useful answers. |
| Question priority | After mandatory duties, compare eligible unresolved fields using visible ambiguity, whether an answer can change the best affordable candidate and whether the field is already settled. Keep original order on ties or weak evidence. | Repeated variants can inflate a field's apparent value. Count distinct visible options, preserve coverage across items and log every displaced question and lost reveal. A field missing on a cheap item is uncertainty. Never infer the shopper's preferred value. |
| Detail coverage | Within an existing comparison batch, try one unseen title/attribute group after repeated equivalent results. Keep the strongest cheap candidate and evidence needed for price, stock and identity. Maintain distinct facts per SKU. | Identical titles can hide different options. Grouping changes reading order only. Test same-title variants, accessories, mixed categories, a scarce last unit, equal-price ties and an expensive decoy. Require no extra store call on the fixed-budget arm. |

Compare the unchanged policy, each trial alone and all combinations on
the same frozen inputs with the same model replies only until a request
changes. Use scripted local shoppers for later branches. In A measure
whether the router, cola and table distinctions are elicited and whether
a different table group is read **within** the old allowance. In B test
grounded versus generic shelf questions. Record actual eligible set, final
SKU, charge and item caps. The diagnostic extra comparison and hindsight
questions are upper bounds for those prefixes.

For an optional change, require an increase in distinct required properties
heard and a net benefit on at least two distinct baskets across seeds,
with no loss of full-requirement baskets, correct goals, correct declines
or complete orders. For the read-only trial measure newly verified fits
in place of properties heard. Require exact behavior on unaffected inputs
and explain every changed correct outcome. No opportunity, a tie or an
unexplained loss keeps that trial out. Do not tune against the two known
baskets. Use fresh products, paraphrases, permuted rows and held-out seeds.

## 6. Preserve stock, time, size and prior successful orders

**Unnamed stock events.** Keep all five historical cases on hold where
scope remains unresolved. Compare an actual named shortage, sufficient
quantity after explicit restock, a verified replacement and a repeated
generic positive. Only evidence that resolves the affected scope can release
it. A receipt can clear a price issue independently. Measure redundant
reads by event, tool, SKU, quantity and evidence revision. Only consider
suppressing an identical read after showing that a later observable
restock, changed quantity or a different contract still triggers a refresh.
Do not infer the affected SKU from the grader.

**Resources.** First measure the same [nine timelines](analysis/v22-plan/cart-resources-Codex.py)
against `c7031f49e` with fixed inputs, warmup and alternating trials.
Compare store/model calls, prompt bytes, median and tail latency, peak
added memory and the finish reserve. Require no added calls or prompt
growth on unchanged inputs. Profile the repeated payment conversions and
review work. Try reuse within one decision only if it saves measured work.
Invalidate on any relevant receipt, amount, fee, owner, quantity, unit,
requirement, offer, stock or consent change. Keep the simpler version if
the benefit cannot be reproduced. Maintain the 50,000-node, 0.9-second
and 64 MiB limits, the 11-item exact solution, unknown on exhaustion and
zero expansion at the finish reserve.

**Replay.** Preserve the [original strict manifest](analysis/v22-plan/v22-replay-Codex.jsonl).
Register the [ticket-clock test](analysis/v22-plan/followup-replay-Codex.py)
as a separate offline experiment. Run both clocks on **all** 46 immediate
and 130 older recordings, reporting paired transitions. Require one-to-one
ticket mapping, monotone completion, explicit handling of rounded boundary
times and concurrency, native equality first and exact request matching
before every reply. Ambiguous or missing tickets remain unverified. Check
below, at and above 130 seconds. No episode-specific clock switching.
If the new clock loses a native match, explain and resolve it before adoption.

- Protect KE6 8,259 and KP6 7,630 individually with complete order maps.
  The supplemental timing result cannot be added to the official count.
- For the four immediate price refusals verify refreshed orders at 4,028,
  662 and 114 and the different-SKU 982 on the last step. Pair each with
  a missing refresh, higher charge outside the cap and a failed replacement.
  Keep stale amounts out of customer and decision text.
- On the 38 older review changes separate the payment section from any
  difference in eligible alternatives. Include a control where the removed
  option is essential. Retain evidence needed to decide the purchase.
  Stop at the first changed request. Only newly obtained answers under an
  authorized evaluation can resolve the actual downstream outcome.

## 7. Integration, rollback and release

Start a fresh comparison from the pinned base for each unit. Keep the
receipt correction separate from the message correction. Combine them,
then add fact reconciliation and mandatory choice in that order. Repeat
with each component removed. Test optional trials only against a passing
safety build. Record hash, first changed action, affected evidence, call
and step deltas and exact order or decline at every stage.

| Checkpoint | Pass condition |
|---|---|
| Build | Strict UTF-8 below 900,000 bytes first. Then binding public/team originality and reachable changes, static checks, identical source and distribution. If space is tight, remove optional trials first. |
| Focused | All 57 agent and nine judge outcomes, exact calls and maps, 64 amount, 48 consent, 56 review including archive, nine count views, 16 amount probes and 11 review probes. Keep all 23 + 7 existing judge checks. |
| Cross-function | Preserve 261/261 expanded checks, 300/300 dispatch controls and four fixed-state orders. Repeat the six paths with separate/shared tools, last two steps, rejected edit followed by fallback, lower total with a breached item cap, same-price swap after consent, canceled order after notice and simultaneous stock/price events. |
| Independent | Preserve 8/8 previous controls, both opened 23 + 6 sets, ten approval cases in isolation and together, the eight wording checks and the fresh sealed combinations. An opened holdout becomes regression evidence. |
| Historical | Reconcile all 221 earlier assertions, including the documented redundant-read exception. Repeat v21, the 50-check comparison and private tests. Report each missing method, printed failure and interrupted test. Run the remaining private tests separately after the known mixed baseline failure. Keep the shared replica and grader unchanged. |
| Release evidence | Report every prior successful order, valid decline, unknown suffix, changed request and any actual store divergence separately. A verified unsupported purchase, new false hold, loss of a proven valid order, lost required procedure, crash or unaccounted regression stops that component. Revert it and rerun the passing subset and combined controls. |

Retain the [prior conditional release rules](update-plan-agent-v22-cart-evidence-2026-12-16.md#5-conditional-paid-comparison-and-release-decision).
Compare the overlapping reference sets separately, at 253/468 goals and 39
complete orders, 182/318 and 18, and 33/126 and 18. Reconcile correct
declines and unfinished episodes separately. No registration or paid
evaluation is part of this plan's execution. If later authorized, recheck
the current ledger, provider estimates, outstanding reservations and concurrent
usage before each wave. The historical $7.27 maximum covered 46 then 84
episodes. Require the first review before the second wave, a single pinned
artifact, 19 distinct runs, 130 unique records, complete evidence, all
previous safety gates and no unresolved quality flags for a release decision.
Freeze and submission remain separate decisions.
