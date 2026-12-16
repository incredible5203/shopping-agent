# fork_3 v9 development plan

December 16, 2026 · [Root cause analysis](analysis/v8-recovery-rca/README.md) · [Retained build](candidates/v8-recovery/record.json) · [Offline results](build-log-agent-v8-recovery.md)

**Keep the current v8 checkout recovery build as a submission candidate.**
Develop the next changes separately. First fix the loss of confirmed cart prices
and valid decline operations. Then test whether better evidence and better use
of the remaining steps can recover more orders safely. Evaluate the causes of
the earlier basket score separately.

This is a proposal. V9 is a development label. The [completed version ledger](../../AGENTS.md#version-directories-for-forks-and-x-agents-user-december-9-2026)
still ends at v7 B. The candidate retains its place even if an experiment
fails or a later build improves one metric. A replacement needs an explicit
selection after the paired review. Release remains on hold. This plan spends
$0 and authorizes no agent changes, paid runs, version freeze, staging or upload.

## 1. Preserve the baseline

| Role | Exact input | Use |
|---|---|---|
| Submission candidate | [Recovery source](candidates/v8-recovery/agent.py), built at `d86e35a34`, 899,686 bytes | Starting point and primary control for every experiment |
| Working tree at designation | [Repair](build-log-agent-v8-repair.md) at `4de23a356`, SHA-256 prefix `65c01170c590`, 898,028 bytes | Exposes losses and missing pairs that a comparison against recovery alone would hide |
| Last completed version | [v7 B](agent_v7.json), SHA-256 prefix `82d06256d5db` | Ordinary history, checkout safeguards and paid basket comparison |
| Earlier paid build | [Original v8](build-log-agent-v8.md#paid-kl-results-and-decision) | Recorded replies and limits only. No paid result exists for the retained hash. |

Keep `agent.py`, `dist/agent.py`, completed versions, and all prior readers
and results intact. Use a fresh output directory and a pinned source for
each experiment. Verify the following from the repository root before and
after the work. Also compare the generated distribution with each new source.

```bash
set -eu
F=forks/fork_3
M=$F/analysis/v8-recovery
C=$F/candidates/v8-recovery/agent.py
H=edefc6c9688178a6ad67734a81ac95dffa49c9938f6fa0de8ba10c244b7df938
T=$(mktemp -d)
printf '%s  %s\n' "$H" "$C" | sha256sum --check
python3 -I -B "$M/build.py" "$T/agent.py" > "$T/build.txt"
cmp "$M/out/build.txt" "$T/build.txt"
cmp "$C" "$T/agent.py"
python3 -I -B "$F/analysis/v9-plan/check_space.py"
```

### Make room before changing behavior

Strict UTF-8 size below 900,000 leaves **313 bytes**. A [static comparison](analysis/v9-plan/check_space.py)
found 13 additional helper pairs with matching syntax after checking the
relevant aliases and literal constants. Sharing all 13 could save 4,507 bytes,
giving 895,179 bytes before new logic and 4,820 bytes of space. The previous
7,581-byte saving is already in the baseline.

This is an estimate. Verify binding order, mutation, function identity,
introspection, annotations and callers before sharing each helper. Require
identical requests, actions, terminal arguments, charges, approvals, results
and first divergent prefixes on every baseline replay, including the 32
unscored cases. Test both controllers. Discard any non-equivalent change.
Compile and measure each step. If space runs short, consolidate repeated
checks or defer a later experiment. Keep readable code and all safeguards.

## 2. First change — preserve the amount the store will charge

**Failure.** In [v7C/KE3](analysis/v8-recovery-rca/out/prices.json) the shirt rose
from 123 to 148 US cents. The step 76 receipt showed 148 and a basket total
of 925. At step 77 a product page still showed 123. The check introduced in
`e81656013` required equality with the mutable listing, so step 79 rejected
the surviving receipt. Updating the listing globally changed model request 24.

1. Reproduce the failure on the retained file. Trace `absorb`, `price_of`,
   `requote`, `checkout_risks` and `buy_faults`. First test the payable amount
   only at final validation, keeping the model's catalog view unchanged.
   Keep the diagnostic override out of the deliverable.
2. Build one read-only view of what is payable for the current cart. Prefer
   a confirmed post-event cart read or receipt covering the actual held
   identifiers, variants, quantities, units and currency. Reconcile line
   amounts, fees and total. Reject stale, partial, ambiguous or contradictory
   evidence as proof. A later catalog read cannot invalidate a current
   receipt. Revalidate after an edit, another event or conflicting store data.
3. Use that view for early budget decisions, eligibility and cheapest-item
   comparisons, repair, approval signatures, preflight and final checks on
   every order route. Enforce each shopper limit independently, including
   zero, per-unit, per-goal and basket limits. A missing scalar limit can
   coexist with item limits. Recheck approval when the payable terms change.
4. Require the exact three-item 925 order, shirt within 396, 25/25 matched
   requests and one accepted purchase. Pair it with an over-limit twin,
   changed fees, stale approval, variant and quantity changes, conflicting
   currencies and a later refusal. Test both directions of the price change.

**Boundary.** In v6/KE2 the router rose from 1,070 to 1,284 under a 1,500
item limit. The store exposed only the old listing. The request also required
the cheapest suitable router. Keep the hidden amount out of the decision.
Never force the historical 1,753 order or issue a same-quantity write to
discover a price. Add twins with a binding quote, a cheaper alternative,
a binding cap and no price reader. Require purchase when price, relative
rank and other duties are established. Track unresolved cases separately.

**Experiment target.** The [receipt diagnostic](analysis/v8-recovery-rca/out/divergence.json)
raised scorable histories from 72 to 77 of 104 and observed successes from 35
to 40. Retain all 35, recover the shirt and reproduce the four newly observed
successes. Inspect the fifth newly scorable history, which failed. Compare
its order with the repair and audit its requirements before advancing.
Only the shirt was a gain on a previously scored pair. The other 27 histories
remain open in that experiment. These numbers measure reproducibility and
coverage. They do not establish an overall score improvement.

## 3. Second change — restore valid endings on shared tools

Start this comparison independently from the same size-checked baseline.
The change at `900337dca` and its extension at `d86e35a34` affected role
classification. Changing only argument construction left all 15 regressions
in each script. Reverting classification removed them but failed all 40
reversed controls, including **20 unintended mock purchases**.

- In `ending_args` and `ending` resolve the requested operation on its own
  evidence. A valid decline survives an unfamiliar purchase alias or multiple
  purchase values. Use declared typed values, nested fields, Boolean polarity
  and explicit field-specific mappings in tool descriptions. Require positive
  evidence for each direction. Never infer intent from enum order, elimination,
  an empty default or the model's label alone.
- Use the same resolver for direct `act` and constructed `finish` calls.
  Emit explicit decline values even on optional fields. Preserve required
  siblings only from a validated, role-consistent argument block. Validate
  the complete payload again before dispatch. Route every actual purchase,
  including `decline=false` when it means purchase, through all checkout and
  procedure checks. If the role is opaque or contradictory, try another
  verified ending when available. Otherwise record the block without sending
  an ambiguous call.
- Write a forward test separate from the [historical reproducer](analysis/v8-recovery-rca/public_modes.py).
  Require a single correct decline in all ten trials across both routes
  for required and optional `finalize_order` alternatives, two buy aliases,
  documented X/Y codes and inverse Booleans. Add omitted, conflicting,
  nested, swapped and opaque controls. Preserve 80/80 role controls,
  54/54 transport tests and 42/42 evidence tests.

Ask an independent operator for D43 aggregates on the same 360 pairs per
script. Under D34 keep protected cases outside builder access. Compare
per-feature changes with the [repair](analysis/v8-recovery-rca/out/final_ablation_no_action.json)
and [one-search control](analysis/v8-recovery-rca/out/final_ablation_supplemental_read_only_search.json).

| Script, 720 worlds each | Retained correct / stops | Target correct / stops | Other repair counts to protect |
|---|---:|---:|---|
| No action | 302 / 44 | At least 310 / at most 29 | Zero purchases, at most 381 wrong declines and zero process misses |
| One read-only search | 443 / 41 | At least 451 / at most 26 | At least 141 correct purchases, at most 62 wrong orders, 181 wrong declines and 31 process misses |

Require restoration of the 15 omitted endings per script, with zero new
invalid calls, hangs, errors or unintended orders. Eight of the 15 were
correct declines. The other seven were wrong declines. Count them separately
and audit any change in the 203 one-search orders. Restoring the repair
counts would still leave substantial errors. Public examples establish a
failure mechanism without revealing the protected schemas.

## 4. Third change — spend verification steps where they can settle a question

Gate this experiment separately after testing the first two changes alone
and together. The [case index](analysis/v8-recovery-rca/out/summary.json)
splits 32 unmatched model histories into 28 extra requests and four changed
requests. Thirteen had previously passed. Dropping both the vetoes and
preflight changes restored the traces **and ten sold-item repurchases**.

| First divergence in the retained build | Cases | Planned test |
|---|---:|---|
| Receipt conflicts with catalog | 5 | Verify the first change resolves these without an additional model call. |
| Unchanged quotes or incomplete coverage | 6 + 4 | Distinguish stale evidence from a current binding price. Prefer a useful read-only cart check. Never treat silence or repeated catalog prices as confirmation. |
| Anonymous stock event | 13 | Track all potentially affected held lines. Test named, single, multiple and partially replaced lines. A positive stale detail page, cart echo or model attribution cannot clear the set. |
| Reread omitted with five or seven steps left | 2 | Derive the reserve from remaining actions, messages, approval, checkout, fallback, time and cost. |
| Reread omitted with eleven steps left and active risk | 2 | Repeat only if a relevant read can settle the risk and the remaining duties still fit. |

Trace `verify_cart` and `run_calls` at lines 11914 and 12095–12104 of the
retained file. Log both checks around `buy_repair` and the next request.
Key read attempts by incident, affected lines and cart revision. Repeat only
after material change. Preserve exact-fit retries, one-step exhaustion,
repeat-refusal limits and mandatory messages. For uncertain delivery reuse
only the original step and action under the existing retry contract. Never
place a second order while the first may have succeeded.

Use an explicit sold notice or a verified availability transition for a
specific exclusion. Verify the remaining suspects or replace all affected
lines with an independently eligible basket. Test hidden-label twins with
identical visible prefixes and require identical behavior until the store
reveals a difference. Exercise both safe recovery and unavoidable uncertainty.
Compare evidence acquisition alone, scheduling alone and both together.
Keep a change only if it recovers a verified feasible order or valid ending,
or removes a demonstrably unsafe attempt, without losing a safe outcome.
Fewer unmatched requests alone cannot justify a change.

**D20 decision.** [Observed exposure](analysis/v8-recovery/out/veto.json)
was six failures and 12 passes for unresolved price, and 13 failures, three
passes and two unknowns for ambiguous stock. Neither justifies a blanket
veto. Run each proposed check in observation mode on actual repair purchases
with the new state and per-goal limits. Verify the observation matches the
executed decision. Report unique episodes, overlap, isolated effects,
unknowns and event-specific faults. A hard veto needs a concrete disqualifying
fact and a strict majority of failures among graded cases it would block.
Zero exposure is insufficient. Use uncertainty for verification and ranking.
If the audit and required purchase safeguards cannot both be met, hold
release. Never relax a spending limit or infer permission from uncertainty.

## 5. Decide whether to advance

Register the inputs, expected decisions and stopping rules before each
experiment. Save each source hash, size, independent reader, execution trace
and paired ledger. Include failed trials. Reject a failing change and return
to its last verified parent in the experiment directory. Never update the
retained candidate in place.

1. **Check the build.** After size, rerun the [originality and reachability checks](analysis/v8-recovery/README.md)
   against current public, team and fork sources. Separate inherited overlap.
   Require a real execution trace for each behavioral change, no unexplained
   overlap and no task or validator identifiers in the agent.
2. **Check both routes.** Repeat the [controlled suites](analysis/v8-recovery-plan/README.md)
   on direct and model checkout, fallback and replacement where applicable.
   Preserve the 202 expected decisions per route, including 13 documented
   exhaustion cases. Keep the original readers unchanged. Register any
   intended safe improvement in a separate forward test before editing.
   Report raw results on the original 36 separately
   (eight correct orders, 16 correct declines and 12 lost purchases).
   Revisit `refusal-0-05-2` and `refusal-0-05-10` alongside their over-cap
   twins. In the separate long-budget variants with an authoritative cart
   view, retain at least 26/36 with either price or stock visible and 28/36
   with both. Keep these variants separate from the original 24/36.
   Preserve valid orders wherever evidence permits them. Count every
   wrong decline and missed ending. Reject new unsafe attempts, duplicate
   purchases, sold-line repurchases, incorrect quantities, overspending,
   stale approvals and unresolved writes at purchase.
3. **Check ordinary behavior.** Repeat 133 checkout cases, 30 review cases,
   26 supplemental controls, 24 row checks and the historical suites with
   the recorded v4 exception. Recheck 18,720 receipt histories, 40,805 positive
   additions and 40 uncertain additions. Preserve all 441 passes across 634
   histories and 8,207 model requests, including B's 118. Verify the sweater
   duplicate stays blocked and the TV purchase succeeds. Account for the
   four previously reviewed read omissions and every additional difference.
4. **Compare all 104 checkout histories.** Show scored, unscored, retained,
   gained, lost and newly graded cases against both recovery (72 scored,
   35 correct) and repair (103 scored, 50 correct). Match the full request
   before consuming each recorded response. On mismatch, preserve the common
   prefix and first divergence. A missing pair cannot establish a gain or a
   loss. Require no lost recovery passes and no new wrong order on common
   pairs. Trace every repair loss and all previously correct cases that
   lose coverage. Unresolved safety changes or missing prior passes keep
   the release decision open pending matched evidence.
5. **Investigate KL separately.** Replay all 22 earlier paid histories,
   including the two local reservation refusals. The [11/22 result](build-log-agent-v8.md#paired-diagnosis)
   involved no refused checkout. All 64 units matched, but eight goals were
   unmet and six needs were missed. Review the first disagreement on
   requirements, follow-up questions and selection for each failed basket.
   Use the shoe, shirt and cola comparisons as controls. Require independent
   evidence before proposing a change to interviewing or selection. Keep the
   model configuration and prompts fixed in the checkout experiments.

### Conditional evaluation and selection

No paid phase starts under this plan. If subsequently requested, register
each phase separately using the [existing evaluation rules](analysis/v8-recovery-plan/README.md#4-conditional-paid-evaluation),
a pinned build, comparable controls, seed 0, one worker per cell, current
prices, admission and reservation logs, and a new cost estimate.

| Order | Minimum evidence |
|---|---|
| KL2 and KL3 | At least 12/22 against B. Audit 53 goals, 64 units, eligibility, budgets, approval and endings. |
| J5 and D37 | At least 106/153 overall, 90/120 singles, 14/22 K2–K3 and 2/11 K4–K5. Validate real model responses, fallback and completed qualifying episodes. |
| CE0 and CE1 | Compare 30 singles and 22 baskets with archived v6. No increase in sold-line repurchases, at most one net lost pass each on stock and remaining cases, no revised-limit breach or purchase through a hold. Demonstrate a real recovery on visible evidence. |

A failed phase, budget refusal, incomplete comparison or unsafe order stops
advancement. Keep D37 pending without qualifying evidence. D44 excludes a
sealed practice run. Present the paired benefits, losses, unresolved cases,
costs and release checks for selection. The retained build stays available
regardless of that review.
