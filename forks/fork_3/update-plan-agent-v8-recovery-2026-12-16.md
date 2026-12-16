# fork_3 v8 follow-up plan for checkout recovery

December 16, 2026 · [Review and acceptance cases](analysis/v8-recovery-plan/README.md) · [Failure analysis](analysis/v8-residuals/README.md) · [Current build](build-log-agent-v8-repair.md)

**Review complete.** The recommended next step is a separate offline checkout
recovery build. This revision covers planning only. The KL hold stays in force.
The last frozen version is [v7 B](agent_v7.json). This follow-up has no new
version file, paid run or release authorization.

Start from the 898,028-byte [working source](agent.py) at
`4de23a3565886f2b45963efbd74c24bc1f89555f`, SHA-256
`65c01170c590a3d70f2c04b8f8af3c7b9e4cb08eeee2930ab81e2cb586e937c2`.
Build in a separate directory. Keep the current source, distribution copy, frozen
versions, old readers and results intact through comparison.

## 1. Objective and scope

Recover a valid order after a store refusal whenever the shopper's terms, the
store's evidence and the remaining actions permit it. Use complete offline episodes
as a proxy for race success. Actual race impact remains unmeasured. Track safe
declines separately from recovered orders.
Qualifying at 0.55 and combined run cost within the cap remain release conditions.

[Race 55](analysis/race55/readout-race55-v5.md#L130-L145) provides a reason to
preserve retries. V5 retried all 14 refused checkouts, passed four and recovered
both stock events on one task. It saw no price increase. Those results give
little evidence about the effect size on this build. The [controlled trials](analysis/v8-residuals/out/cases.json)
found eight purchases of sold items, six over-budget purchases and nine missing
endings. All 14 wrong orders reused the original cart after an explicit refusal.
The same outcomes appear in v6, B, paid v8 and the repair.

Prioritize valid recovery after stock and price changes. Scheduling must support
both. In one scheduling experiment, skipping the initial read removed nine
missing endings but produced six wrong purchases. Preserve ordinary orders and valid retries after a relaxed constraint,
a verified affordable price change or a revised limit. Keep requirement discovery, model
selection, broad search, prompt tuning and the interview draft separate.
The [original KL run](build-log-agent-v8.md#paid-kl-results-and-decision)
had no checkout refusal. Its 11/22 result gives no basis for predicting a score
increase here. The 62 wrong orders in the separate interface study also need
their own attribution.

## 2. One decision before each purchase

### A. Keep the reason for the refusal until it is resolved

Before dispatch, snapshot the attempted purchase and pre-order state. At the
[environment response](agent.py#L5662-L5680), capture the outcome before any
short-step return. The record needs the attempted IDs and quantities, last confirmed quotes,
applicable caps, requirements, pending edits, approval state and the store step.
Associate new facts with the affected lines and their observation times.

- Distinguish accepted purchase, accepted decline, explicit refusal, exhaustion,
  failed cart write, refused decline, pre-execution rejection and unknown delivery.
  Under the [race-style contract](../fork_2/analysis/v21-instruments/fixture_store.py#L102-L125),
  a valid current-step nonterminal response with an explicit refusal list
  means refusal even when its nested status says ordered. A generic error or
  a nonterminal status alone cannot establish that the purchase failed.
  Stop at terminal exhaustion and record any missing ending separately.
- For a lost, wrong-step or malformed reply, retain the original session, step and action.
  The local public checkout at commit `6b63d70` documents step consumption in
  `docs/miner-guide.md` lines 42–47. Its cache in
  `subnet/validator/session_registry.py` lines 418–473 can return the prior
  result for the same operation. Resolve only on a validated matching result.
  While unresolved, allow only a bounded identical replay. Block all other
  actions including fallback decline, exception paths and interviewer calls.
  Never [renumber an uncertain order](agent.py#L5689-L5705) on a conflict.
  If recovery is impossible, stop and report unknown delivery. Never infer
  exactly-once processing from request equality.
- Record a refusal even when no action remains. Interpret each notice once.
  Apply every ground in a mixed notice. Keep older unresolved grounds across
  notices, partial reads, failed writes, unrelated substitutions and revisits to
  the same cart. Repeated text or a new step cannot replenish the retry budget.
  A new event invalidates earlier evidence only where relevant.
- Separate a known change in requirements from unresolved price or stock.
  A budget or preference update can be applied immediately and then checked.
  A model summary, an unexplained nonterminal reply or a successful tool call
  alone cannot certify that an item is available or affordable.
- Use one final dispatch check in [Cairn.act](agent.py#L5625-L5662). Classify
  the actual operation and arguments, including tools shared by buy and decline.
  [Empty fixed arguments](agent.py#L11428-L11438) can match both roles. Resolve
  the schema discriminator before dispatch. An ambiguous purchase must not
  bypass the guard or prevent a valid, unambiguous decline.

Trace [model calls](agent.py#L11912), [place_lines](agent.py#L11181-L11232),
[finish with and without another turn](agent.py#L12122-L12135) and
[exception fallback](agent.py#L16158-L16165). Exercise completion, review,
rescue and replanning after a refused decline through their actual callers.
Trace the [interviewer](agent.py#L13535-L13550) separately. Verify whether
it can change the cart or order and check any such route. Count its shopper
messages and store steps. Stop duplicate note handling in callers. After every repair and approval, recompute eligibility
immediately before sending. Avoid recursive repair inside the final check.

### B. Resolve stock against the affected items

1. Bind an explicit, supported notice to its line. For a single distinct line,
   a clear notice that a held item sold out identifies that line. A model guess
   in a multi-item cart provides a lead only. Distinguish an exhausted listing
   from an unavailable requested quantity or variant.
2. With no unique match, remember the plausible original lines. Seek fresh,
   attributable stock evidence. A negative stock field or a specific failed
   availability check can identify the culprit. A contradictory positive
   catalog page, an unrelated Boolean change in [absorb](agent.py#L6029-L6046)
   or a later timestamp cannot resolve the warning. Retain the issue when
   the affected line is removed and then restored.
3. For a uniquely resolved event, replace only the invalid item. Keep other
   valid items, quantities and approved constraints. Rank eligible replacements
   by the shopper's actual objective. Verify each removal and addition against
   the store. A failed removal or uncertain increment cannot justify the next
   checkout. Multiple simultaneous stock changes require separate evidence.
4. If ambiguity remains, prefer a fully verified alternative basket that covers
   the request and resolves every suspect. Preserve a safe ending when no
   supported purchase can be completed. Measure foregone valid orders and audit
   every proposed hard block. Never infer the affected line from hidden labels.

When no new evidence can be obtained, an unresolved warning may conflict
with an otherwise viable order. Record the decision and opportunity cost
under the [veto review](analysis/v8-recovery-plan/README.md#3-evidence-and-release-gates).
Test conservative declines explicitly before any release decision.

The [v7 C rule](build-log-agent-v7.md#L117-L125) let a changed cart clear an
unnamed warning. It could replace the boots while retaining the sold shirt.
It also lost three valid purchases in the controlled set and failed S2 and S3.
Do not restore that rule or its blanket cheapest replacement.

### C. Establish the payable amount after a price change

Invalidate the affected quotes. If the warning is nonspecific, include all
plausible held lines. [Interpreting the notice](agent.py#L2078-L2088) cannot
supply the new amount. Keep normal handling for changes unrelated to price.

Prefer a complete, post-event payable cart or a confirmed receipt for the
current contents. Use a current product page only when it establishes the
applicable charge. A stale catalog price cannot override a changed trolley
price. Require the exact item, quantity, unit, currency, scope and freshness.
Distinguish a unit price from a line subtotal. An aggregate can settle a total
cap only when it covers the complete cart and no per-item limit, price-sensitive
approval or other unresolved duty requires the line breakdown.

Use one current interpretation for [the earlier budget check](agent.py#L1525-L1557),
[the final check](agent.py#L9198-L9208) and [approval](agent.py#L1182-L1184).
Taking the minimum across old and new quotes can hide an increase. Missing,
partial, conflicting or stale data cannot restore a known stale price.
Handle increases, decreases, zero caps, mixed changes and a redistributed
price at equal total. Revalidate required approval against current terms and
contents, including after reverting a cart. Recheck a revised limit even
when quantity and price are unchanged.

If there is no read tool, distinguish a store that returns a binding current
receipt from one that reveals nothing. Test a same-quantity confirmation as
a separate, optional path only where the declared operation and observed
contract establish absolute, side-effect-free replacement of a confirmed
quantity. A zero minimum in [cart_sets](agent.py#L11504-L11511) is insufficient.
Never probe with an additive, ambiguous, pending, fee-bearing or order action.
Preserve the cart on uncertainty. A quote confirms no stock fact unless the
contract independently checks availability. Drop the path if it costs
ordinary purchases or cannot be justified from visible evidence.

### D. Schedule from the actions still required

Count from entry to the finishing path, including every page read, cart edit,
approval message, order attempt and permitted decline. Before any optional
preflight, reserve the first attempt and a legal fallback including its
mandatory duties when possible. Do not spend the last step on an optional
read or sacrifice a required precondition. Do not preempt a valid ordinary
last-step order solely because a hypothetical refusal might follow.

After a refusal, compute the shortest supported recovery and compare it with
remaining steps, time, messages and model allowance. Share one bounded
verification pass over distinct affected items and one repair plan across
all callers for the same unresolved state. Check confirmed progress before
each further action. Recheck the reserve after every response. Repeated
notices, view-only reads and failed writes cannot start a loop. Retain a legal fallback after a repeated refusal whenever feasible. Report externally exhausted or impossible endings separately.

Admit each attempt against the remaining wall clock, including gate calls,
the [outer loop](agent.py#L5660-L5663), proxy attempts, backoff and the reserve.
The local proxy at `6b63d70` can attempt a request three times
(`src/agent/proxy_client.py` lines 430–489). The environment client's
[95-second timeout](agent.py#L3663) makes the 300-second deadline relevant
even with spare steps. Log physical attempts, logical operations and charged
store steps separately. Test deadline exhaustion with a simulated clock.

**Exact fit.** At the [eight- versus nine-step boundary](analysis/v8-residuals/out/controls.json#L1454),
first save any redundant reads and retain a fallback when possible. If exactly
two confirmed edits and one final order fit, all required duties fit, and no
earlier avoidable work consumed the fallback, try the legal recovery. Recompute
after each reply. A failed edit leaves the order blocked. Test twins identical
until the final response. Require the same attempt in both, a purchase on
acceptance, and a separately recorded missing ending on last-step refusal.
Any avoidable exhaustion fails. Never waive a mandatory check to fit an order.

## 3. Build and decision sequence

1. Before editing the engine, pin the [review matrix](analysis/v8-recovery-plan/README.md)
   and independent store expectations. Run the current build first. Include
   positive recovery, ordinary pass, ambiguous evidence and boundary cases.
2. Measure strict UTF-8 bytes first. The ceiling is 899,999 bytes. The base has
   1,971 bytes free. The [static estimate](analysis/v8-recovery-plan/checks.json)
   identifies eight potential shared helpers worth 7,581 bytes, for up to 9,552
   bytes free. This estimate carries no behavioral or originality credit.
   Verify immutable constants, aliases, binding order, recursion, defaults,
   runtime lookup and exception behavior before sharing. Reject unsafe pairs.
   Never substitute across distinct time limits or argument-shaping behavior.
3. Run [binding originality checks](../../AGENTS.md#rules) second, including
   public inheritance, normalized functions and prompts across the current team
   and other forks, reachability, identity, security and explanatory text.
   Keep the original public source untouched. Record actual traces for changed
   logic. Repeat on the final hash and verify source and distribution equality.
   No packing, minification, copied fork logic or removal of existing guards.
4. Establish neutral parity before functional changes. Compare against repaired
   v8 on the same recorded inputs, including the sweater decline, the valid
   TV, the two local KL refusals and the preexisting unscored event prefix.
   Require identical requests, actions, results and observed stopping points.
   Stop if size or parity fails. Keep intermediate builds separate.
5. Introduce A with the shared step reserve, then B, C and the full D scheduler.
   Use separate, reversible commits for neutral sharing, the common dispatch
   and outcome handling, stock, price and the complete schedule. Compare each
   with its immediate parent and the pinned base. Revert a failed experiment
   by selecting the last verified separate artifact, leaving history intact.
   Measure size and route coverage after each. Isolate the optional receipt
   path. Drop that path first if needed and report its lost coverage. A partial
   build cannot advance by omitting required safety checks.
6. Apply the [offline and release gates](analysis/v8-recovery-plan/README.md).
   Keep a ledger of changes, lost correct orders, wrong declines, new vetoes,
   unscored cases, costs and unresolved risks. Advance only after review.
   A failed gate keeps the candidate on hold.

**Current disposition.** Planning and review cost $0. No implementation, new
inference, freeze, staging or submission is part of this decision.
