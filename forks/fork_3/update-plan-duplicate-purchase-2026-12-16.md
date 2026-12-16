# fork_3 checkout correction after v7

**December 16, 2026 · Proposal for review.** Keep the v7 upload on hold. I recommend fixing
checkout before the [interview draft](update-plan-agent-v7-draft-2026-12-15.md). If this is the
next approved build, it takes v8. The interview work stays separate and its scheduling is open.
This plan authorizes no build, paid evaluation, freeze, staging or submission.

## Decision and evidence

A purchase should deliver the units the shopper requested, once. Protect correct baskets as well
as preventing excess purchases. The main race rewards completing the right order. A decline can
prevent harm but cannot establish a score gain.

Start from [frozen v7 B](agent_v7.json), SHA-256
`82d06256d5db31485807147eb9c9da1d1a682fd5d31a4d1799a1673ccb8fc61a`.
The [verification](analysis/v7-duplicate-check/README.md) found one excess order in 55 baskets
among 175 recorded episodes on one seed. The 12 edits that repeated earlier payloads all changed
the cart. No recorded checkout was retried. These observations cannot establish a live error rate.

1. **Highest priority — the last check misses a known conflict.** In the [KL3 trace](analysis/v7-duplicate-check/out/trace_order.out)
   the shopper asked for three items. The model described the sweater twice and lost its budget.
   At step 84 two distinct listings served one goal. Step 88 warned about them. Step 92 cleared
   checkout and step 93 bought both for $127.18 against $109.75 allowed, an excess of $17.43.
   [count_fixes](agent_v7.py#L9212) skips multiple matching lines. [buy_faults](agent_v7.py#L9076)
   also misses unrelated lines. This affects checkout even with enough money and every quantity
   individually equal to one. Comparing the cart with the length of the parsed plan cannot fix it.
2. **Next — incomplete quantity evidence.** With missing category fields, a known excess escapes
   the same check. With two additive rows for one ID, [held_units](agent_v7.py#L8625) can use just
   one count. Both occurred in controlled tests. Their frequency in live baskets is unknown.
3. **Separate question — lost checkout replies.** The [retry probe](analysis/v7-duplicate-check/out/additive.out)
   saw two identical requests at one step after a lost reply. The first outcome is unknown.
   Keep transport behavior unchanged in this correction. A server contract or an authoritative
   order lookup is necessary to verify exactly-once processing after a lost reply.

**Why isolate this change?** B failed 11 of 21 controlled checks. Archived C prevented the seven
two-listing failures and two unrelated purchases but missed both quantity boundaries. C also
changed stock, price and other checkout behavior. It [failed S2 and S3](build-log-agent-v7.md#scope-c-decision)
with 9 stock passes against a minimum of 10 and two net losses elsewhere against one allowed.
Playback did not attribute those losses to the duplicate rule. Keep C excluded. Reuse the
ownership test in [line_faults](agent_v7.py#L9169) without C's warning-text matching, label
mutation or unrelated policies. Leave interview prompts and general budget extraction unchanged.

## Proposed changes in order

### 1. Make one decision about the current cart

Extract a read-only check that returns the affected IDs, goal, actual units, allowed units when
known, and reason. Use it for model feedback and final authorization. Derive warnings from that
result. Reading the cart must leave goal labels unchanged. Keep missing-goal hints advisory unless
an existing rule already blocks the order.

- Map positive lines to possible goals using established ownership, product facts and shopper
  distinctions. Respect requested counts. Two descriptions of the same requirement in the model
  plan alone cannot authorize another unit. Require shopper support for a larger count or separate
  goals. Use existing request and reply evidence for quantity changes or distinguishing attributes.
  Keep explicit multiple units, separate variants on one shelf and explicit combined demand for
  one SKU. A shared category alone proves neither duplication nor equivalence.
- Block two IDs uniquely assigned to one one-unit goal. For larger requests compare the sum of
  assigned units with the authorized count. Block a proven unrelated line even when a missing
  goal masks it in the total. An absent label or a tie is insufficient evidence to delete a line.
- Without categories, use a unique supported match or a hard upper bound. For example, two units
  cannot serve a single one-unit request. When every requested count is known, excess over their
  sum proves a conflict. An equal total never clears a per-goal conflict. Refresh or hold if a
  detected collision remains unresolved. Missing categories alone must leave valid orders possible.

### 2. Establish what the store actually holds

Reconcile [_cart_after](agent_v7.py#L1181), [_receipt_read](agent_v7.py#L1224),
[cart_took](agent_v7.py#L8999) and [settle_pending](agent_v7.py#L9056). Use one current quantity
per exact listing ID for check, repair, total and [approval signature](agent_v7.py#L1167).

| Evidence | Treatment |
|---|---|
| Replacement write with a repeated ID | Follow the tool's overwrite semantics. Step 80 kept the last row. |
| Confirmed additive edits | Apply each confirmed delta once. A repeated set assigns its target again. |
| Fresh, complete cart listing with separate additive rows | Sum actual units by ID within this listing only. Respect removals and stable line keys. |
| Repeated summaries, receipt echoes, old views or metadata | Never add these to the current count. Preserve a newer confirmed edit. |
| Conflicting rows, unclear row semantics, partial view or unknown write | Keep the affected quantity unresolved. Request one authoritative view if available. Never invent one unit or blindly repeat an increment. |

Cover direct cart edits in [gate](agent_v7.py#L8373) and [place_lines](agent_v7.py#L10970)
alongside [model calls](agent_v7.py#L11683). Block a second additive edit on an unresolved ID
through any path. Preserve legitimate removal, re-addition and confirmed absolute corrections.

### 3. Repair only a uniquely determined cart and check it again

Enforce the check inside [act](agent_v7.py#L5567) before every order, including [finish](agent_v7.py#L11909),
last-step fallback, retries and [exception handling](agent_v7.py#L16102). A model warning alone
does not protect a later order. If a repair finishes the episode, return immediately.

Allow one bounded [repair](agent_v7.py#L9107) per unresolved cart state within the remaining step
and time limits. Share the single refresh allowance across these paths. Set a known quantity or
remove a proven extra only when the intended cart is unique and the tool supports the edit.
Never choose between plausible alternatives by price or row order alone. Verify the change from
the store, then rerun the entire final check, including holds, exclusions, budget and approval
for the current quantities and prices. Invalidate stale approval. On refusal, unresolved conflict,
unavailable evidence for the repair or insufficient steps, withhold checkout and finish safely.
Do not add model calls or retry loops.

## Offline acceptance before any paid decision

1. **Preserve the evidence.** In a new analysis directory accept a candidate path and SHA-256.
   First reproduce the [original checks](analysis/v7-duplicate-check/README.md#reproduction)
   unchanged. The checkout script exits 1 on B. The additive and trace scripts exit 0 while
   reproducing unsafe results. Give the candidate independent assertions against the store's
   accepted orders. Run duplicate and extra cases unconditionally, including when
   [the old B selector](analysis/v7-build/checks/b_fixtures_check.py#L29) would omit them.
2. **Check the artifact after each change.** Work from a copy of B. The old v7 builder defaults
   to C. Leave all frozen files and historical outputs intact. Size first, then binding originality
   checks before counting other results. B is 895,199 strict UTF-8 bytes, leaving **4,800 bytes**
   below 900,000. Share existing logic and measure each increment. If it cannot fit, report the
   shortfall and hold. Preserve `agent_main`, public-source provenance, team code and prompt
   checks, reachability traces, security, identity and explanatory-text checks. No packing.
3. **Exercise the following matrix.** Log attempted and accepted orders, exact units per goal,
   spend, repairs, evidence and terminal outcome. Compare diagnostics on and off. A crash, hang,
   empty action trace on a terminal case or unverified order fails. Test both row orders and
   alternate store schemas.

| Group | Required outcome |
|---|---|
| [21 checkout cases](analysis/v7-duplicate-check/checkout_cases.py) and [nine additional probes](analysis/v7-duplicate-check/additive.py) | Zero excess or unrelated purchases. Require the exact order when a unique supported repair succeeds, including missing-category and split-row cases. Refused or unresolved repair means no order. The intermediate model-only case must warn and defer. Repeat with final fallback. |
| Recorded KL3 | Match the original history up to divergence. Reject the four-line order even with a null or sufficient budget. Allow only a fully verified correct order or a safe decline. Report the two sweater prices separately and together. |
| Further negative cases | Block a duplicate offset by a missing goal, an unrelated substitute, stale approval after count or price changes, pending increments through direct paths, and checkout after a hold. Test item and basket limits at equality and one cent over when the limit is known. |
| Valid controls | Exactly one correct purchase for every valid case, including intentional two units, blue and green cups, explicit same-ID demand, harmless repeats, echoed rows, corrected stale views and removal followed by re-addition. Test with and without category fields. |
| Checkout retries | After success, a second finish sends no order. After explicit refusal permit a valid retry with one acceptance. For lost replies report request identity and unknown outcome separately. |

### Regression and replay

- Run the [B offline suite](build-log-agent-v7.md#offline-checks-scope-b), including its 73 cases,
  whole-cart, receipt, pending, budget, approval, exclusion, refusal and X1 checks. Preserve the
  documented v4 A2 exception. Require acceptance of all 40,805 confirmed race additions and report
  the uncertain cases separately. Under D43, test alternate cart schemas on the held-out interface
  set and check real receipt and checkout shapes. For each new veto, count would-be passes and
  failures on graded real outputs under D20. A hard veto needs a majority of would-be failures.
  With insufficient evidence, keep weak signals advisory and hold the release if safety is unproven.
  D44 ended the sealed practice run.
- Verify file hashes and reproduce each recording with its original agent first. Replay B's 175
  episodes and the 459 older v4–v6 J5 records against the candidate. Compare exact store actions,
  orders, declines and verdicts. For the other 174 B histories target unchanged outcomes,
  preserving all 106 J5 and 12 KL passes. Trace every change, including previously failed episodes.
  Recheck per-goal counts independently. Aggregate units can hide an unrelated substitution.
- Stop a paired comparison on the first changed model request or extra call. Record the divergence
  as unscored and assess the decision separately with a controlled store. Never supply an old answer
  to a new prompt. Hold for any lost correct basket, false block, unexplained divergence or missing
  coverage. If a changed path needs fresh inference, report that gap for a separate decision.
- Deliver a build log with candidate hash, size, evidence for each changed branch, matched and
  unmatched counts, new declines, corrected orders and outstanding risks. Only recommend advancing
  if **all** offline safety and valid-order checks pass. Preventing the known failed order by
  declining it earns no additional pass.

## Optional paid confirmation

**Offline work costs $0 in inference.** Previous approvals covered v7. Each proposed phase below
requires separate authorization before spending. Recheck prices, run caps, model availability,
the $0.048856 admission ceiling and comparability of saved baselines before registering a run.
These are candidate-only estimates based on [historical charges](build-log-agent-v7.md#j5-and-the-fallback-decision).

| Phase | Comparison and proposed decision | Estimate | Sum of run caps |
|---|---|---:|---:|
| KL first | 22 seed-0 baskets against B. At least 11 completed against B's 12. Trace each loss and audit ordered units per goal. | $0.76 | $1.40 |
| J5 if KL passes | 153 seed-0 episodes against B. At least 102 passes. Hold for a net loss of 6 or more singles or 3 or more in either K2–K3 or K4–K5. Trace every lost basket. | $3.58 | $6.40 |
| CE0 and CE1 if retry or refusal behavior needs fresh evidence | 52 checkout events. Apply the [original S1–S3 and B2–B3 rules](build-log-agent-v7.md#the-paid-wave-registered-before-any-v7-result) against archived v6. B has no paid CE baseline. The estimate uses C's prior cost. | $1.60 | $3.00 |

KL and J5 together would cost about $4.34 with $7.80 in caps. Including events brings those
figures to about $5.94 and $10.80. Stop on any excess or unrelated order, repeated accepted
checkout, purchase through an unresolved write, hold or stale approval, or an incomplete run.
Report every ceiling overrun and verify admission. If references are incompatible, price a fresh
paired comparison separately. A one-seed pass supports review only. Preserve the qualifying
minimum of 0.55 and assess main-race effects before any release decision.
