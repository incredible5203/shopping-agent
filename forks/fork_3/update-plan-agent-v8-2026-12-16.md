# fork_3 v8 update plan

**December 16, 2026 · Ready for review.** Reserve v8 for checkout correctness. Preserve the
shopper's intended products and quantities through the final order, including after repair.
Keep the v7 upload on hold. This is a plan. The v8 build, paid phases, freeze and submission
remain separate decisions.

**Completion criteria.** Prevent every demonstrated excess or unrelated purchase, preserve
valid orders and report which changes in checkout behavior are supported by replay. A passing
build requires the independent store checks and regressions below. Keep release readiness
separate from the outcome of this correction.

**Baseline.** Use a copy of [frozen scope B](agent_v7.json), 895,199 strict UTF-8 bytes,
SHA-256 `82d06256d5db31485807147eb9c9da1d1a682fd5d31a4d1799a1673ccb8fc61a`.
The [B records](build-log-agent-v7.md#scope-b-evaluation--december-16) come from
`99f901c77`. The restoration at `c9422c400` and the freeze at `1fbfc66db` preserve those
bytes. The old v7 builder defaults to C. Its generic reports and environment file describe C.

## 1. Review and scope decisions

This plan supersedes the [checkout proposal](update-plan-duplicate-purchase-2026-12-16.md)
and resolves the scope of the [earlier interview draft](update-plan-agent-v7-draft-2026-12-15.md).
The [v6 reviews](../../notes/fork-diagnostics-2026-12-15/assessment-anthony-fork_3-v6-and-v7-draft-reviews.md)
and [race 55 readout](analysis/race55/readout-race55-v5.md) are available. The conditional
race 56 comparison with v6 does not apply because v6 never staged.

| Priority | Decision | Expected race effect and limits |
|---|---|---|
| 1 | Enforce per-goal line and unit limits through every checkout path. | Prevent invalid orders while protecting completed baskets. A corrected order can gain a pass. A decline alone earns none. |
| 2 | Reconcile conflicting quantity evidence and bound repairs. | Cover two additional failure modes observed in controlled stores. Their prevalence in races is unknown. |
| 3 | Retain interview work as a separately measured follow-up in section 7. | Better questions may help more tasks. Changing questions now would break the paired checkout comparison at the first changed model request. |
| Outside v8 | Keep stock substitution, general price and budget extraction, relaxed requirements, new model settings and transport retries separate. | Record existing failures and review them before release. Preserve current safeguards on known limits, prices, approvals and holds. |

### What the second review changed

The [new offline replay](analysis/v8-prep/review_checkout.json) matched all 175 episodes and
2,212 recorded model requests. It checked the last decision before each of 167 accepted orders
against the store ledger. Eight episodes declined. The checks below use the agent's evidence
at that point. Only the evaluator sees the shopper's hidden task definition.

- **A total can be exactly wrong.** In KL3 the raw plan and the final parsed plan both contained
  four goals and four units. The shopper wanted three. Both sweater IDs mapped only to goal 1.
  This was the sole such collision across 55 basket orders. The [trace](analysis/v7-duplicate-check/out/trace_order.out)
  shows the second ID at step 84, a warning at 88, no final fault at 92 and an order at 93.
  The sweaters cost $37.19 and $89.99, together $127.18 against $109.75 allowed. Another goal
  also failed. The evidence supports preventing this order, with no promised score increase.
- **An unknown match can be valid.** One correct single-item order, a smart TV in J5 cell C,
  had no recognized owner. The category heuristic returned “Tordorra”. A blanket rejection of
  unmatched lines would lose that pass. There were zero extra-line warnings at these checkouts.
- **Counts alone miss a wrong selection.** The [basket evaluator](../fork_1/replica_basket.py#L193)
  expects one listing per goal before checking units. For one goal requesting two identical
  units, two different IDs at one each can fail even when the total matches. For two explicitly
  different products, collapsing them can also fail. All 55 recorded baskets had distinct
  aisles. Controlled same-aisle cases are essential.
- **Retry safety has separate gaps.** On [36 scripted refusal cases](analysis/v8-prep/refusal_baseline.txt)
  B made 14 wrong purchases after a stock or price change, 8 correct purchases and 5 explicit
  correct declines. Nine runs had no ending, including four graded RIGHT by the
  [old reader](analysis/v7-build/probes/refusal_fixtures_v7.py#L114). Report these separately.
  They are stress cases with scripted model replies and tight step limits.
- **Keep scope C excluded.** It prevented nine of B's 11 [controlled failures](analysis/v7-duplicate-check/README.md#controlled-tests)
  but missed both quantity boundaries. [C failed S2 and S3](build-log-agent-v7.md#scope-c-decision)
  with 9 stock passes against a minimum of 10 and two other net losses against one allowed.
  Fixed-response playback reproduced the four lost passes' histories on both implementations.
  The cause of those losses remains uncertain.

Reproduce the two new observations from `private/oro` with the original local B recordings.
The [observer](analysis/v8-prep/review_checkout.py) isolates the label changes made by diagnostics.
Warning strings are measured only for historical comparison.

```bash
set -o pipefail
F=forks/fork_3
python3 -I -B "$F/analysis/v8-prep/review_checkout.py" | diff -u "$F/analysis/v8-prep/review_checkout.json" -
python3 -I -B "$F/analysis/v7-build/probes/refusal_fixtures_v7.py" "$F/agent_v7.py" | diff -u "$F/analysis/v8-prep/refusal_baseline.txt" -
```

## 2. Intended order and actual cart

Implement the following increments separately after approval. Keep the existing interview,
messages, prompts, model routing and call limits fixed. Add no model calls for this check.
Record a trace and byte delta at each step.
Use section 3 for the build sequence. Increments A–C below belong only to v8.

### A. Determine what each line can satisfy

1. Preserve the origin of counts and distinguishing attributes across [request parsing and item
   merging](agent_v7.py#L5713). A missing count defaults to one. The existing [count reader](agent_v7.py#L7964)
   covers only some explicit forms. Use the actual request and subsequent shopper corrections
   to distinguish an explicit count, separate variants, a repeated reference and a default.
   Keep the mapping from pre-merge entries to effective items for checkout. Do not silently add
   quantities for repeated model entries or discard distinct shopper requirements.
2. Extract a read-only comparison from [line_faults](agent_v7.py#L9169) and
   [count_fixes](agent_v7.py#L9212). Return structured conflicts with IDs, candidate goals,
   counts, reason and a unique repair target when available. Derive model feedback and final
   checks from this result. Avoid calling [adopt_labels](agent_v7.py#L8198) inside the comparison.
   A first lexical match, an adopted label or a category shared by two goals cannot settle a tie.
3. For each positive line retain all plausible matches. Require compatible product facts and
   shopper distinctions before treating an assignment as exclusive. Check both the number of
   distinct listings and their units per goal. For a request for identical units require one
   eligible listing with the right count unless the shopper explicitly allows a split. Preserve
   combined demand for one SKU when independently supported. Never count the same unit twice.
4. An extra is proven when other lines fulfill the request and a remaining line is unsupported,
   or when reliable product facts rule it out for every goal. An unassigned ID alone is weak
   evidence. A missing goal can mask an extra. Without labels, use an unambiguous product match
   or a proven quantity bound. Exceeding known full demand proves a conflict. An equal total
   cannot clear one. When the evidence only proves excess, withhold checkout without guessing
   which line to remove. A missing label by itself leaves valid orders possible.

### B. Resolve what the store confirmed

Reconcile [_cart_after](agent_v7.py#L1181), [_receipt_read](agent_v7.py#L1224),
[cart_took](agent_v7.py#L8999), [settle_pending](agent_v7.py#L9056) and
[held_units and cart_ids](agent_v7.py#L8625). Share one current view of exact IDs, units,
freshness and pending changes across comparison, repair, cost and [approval](agent_v7.py#L1167).

| Store evidence | Decision |
|---|---|
| Absolute set or full replacement | Apply the tool's overwrite semantics. KL3 step 80 kept the last row for a repeated ID. A confirmed set to the same quantity is harmless. |
| Additive edit | Apply a confirmed delta once. Do not send another increment on an unresolved ID. Allow confirmed removal and later restoration. |
| Two rows with the same ID | Sum distinct additive lines in one authoritative listing when the contract or stable line keys establish independence. Never sum copies of the same line across echoes, summaries or frames. |
| Ambiguous rows | Compare with the last confirmed state. In the original split-row fixture the prior count is two. Without independent evidence the same display could be an echo. Prefer a verified absolute correction if the target is unique, otherwise refresh once or hold the unresolved conflict. |
| Incomplete or stale data | Ignore price, stock, requested counts and ID substrings as quantity evidence. A partial view cannot settle omitted pending IDs at zero. Never replace a newer acknowledged edit with an older view or invent one unit to clear an unknown write. |

Apply pending-write protection to [direct gate edits](agent_v7.py#L8373),
[place_lines](agent_v7.py#L10970) and [model actions](agent_v7.py#L11691). Do not ban repeated
payloads. All 12 repeats in B's records changed the cart.

### C. Make the final decision binding

- Use [buy_faults](agent_v7.py#L9076) for the shared check. Enforce it at [act](agent_v7.py#L5567)
  before every order, including [model preflight](agent_v7.py#L11682), [finish](agent_v7.py#L11851),
  retries, last-step and [exception fallback](agent_v7.py#L16102). A failure to evaluate a
  detected conflict cannot count as clearance. Return immediately after terminal repair or success.
- Share **one repair attempt and at most one authoritative refresh** across the [quantity guard](agent_v7.py#L593),
  [direct corrections](agent_v7.py#L11547), [buy_repair](agent_v7.py#L9107), receipt verification
  and fallback for the same unresolved state. Key the allowance to confirmed contents, pending changes, prices and active requirements.
  A step advance, repeated view or failed edit cannot reset it. Reserve time and a step to end.
- Only make a supported, uniquely determined correction. Verify the store's actual result.
  Recheck the new signature against holds, counts, ownership, exclusions, known budget scope,
  current prices and required approval immediately before sending. A repair can return to a
  previously held cart. An old approval cannot cover a changed cart. If still unsafe, decline.
- An acknowledged purchase ends the episode. An explicit refusal permits a rechecked retry.
  On a lost reply, record whether retries kept the same step and payload. The first outcome
  is unknown. Exactly-once processing requires server evidence beyond these offline records.

## 3. Build order and size

1. **Register the tests first.** Place new build and check files in a separate v8 directory.
   Leave the frozen pair, B and C histories and original failure reproductions unchanged.
   Pass an explicit candidate path and SHA-256 to each new checker. Require exact task sets,
   distinct run IDs, input digests, build revision, complete outputs and terminal evidence.
2. **Measure size before any other gate counts.** The maximum is 899,999 bytes, leaving
   **4,800 bytes** of growth. Measure after each of A, B and C. If more space is needed,
   first isolate a behavior-preserving build and rebase the increments on it.
3. **Optional space recovery.** Static comparison using only the [15 existing module aliases](analysis/v7-build/make_v7.py#L216)
   found eight matching method pairs. Extending the [shared method list](agent_v7.py#L16099)
   for `cart_mark`, `single_target`, `call_mark`, `query_is_new`, `home_label`,
   `records_of_item`, `spoken` and `compare_target` could save 3,658 bytes net, leaving
   8,458. Verify AST equality, bindings, decorators, defaults and runtime dispatch. Keep
   `held_units` and `cart_ids` separate from KmAsk. Require exact native parity on all 634
   recordings before accepting any factoring. Treat it as zero originality credit. If the
   build still exceeds the limit, stop and report the gap. No packing or minification.
4. **Originality follows size.** Run the [fork rules](../../AGENTS.md#rules) for the public source,
   inherited code, team versions, normalized functions and prompts, identity, security,
   explanatory text and reachable behavior from `agent_main`. Supply a trace for every new
   path. Record public and team metrics. Repeat binding checks on the final hash and verify
   public release status again at staging.

## 4. Offline acceptance

### Independent store and deterministic cases

Start with the [21 checkout cases](analysis/v7-duplicate-check/checkout_cases.py) and
[nine probes](analysis/v7-duplicate-check/additive.py). The original checkout run fails 11
on B. The additive and trace scripts exit successfully while reproducing defects. Replace
their expectations only in the candidate checker. Enable duplicate and extra cases
unconditionally, independent of [the old selector](analysis/v7-build/checks/b_fixtures_check.py#L29).

For each case record store state before and after each write, attempted purchases, accepted
orders, actual units, price, approval and terminal action. Check with diagnostics on and off,
both row orders, direct and model calls, last-step and exception paths. Freeze the expected
outcome by case before inspecting candidate results. Require **21/21** checkout outcomes and all nine probe
expectations, including an explicit unknown outcome for a lost reply. Report the new cases
separately so extra controls cannot hide a failure in the original set.

| Case family | Required outcome |
|---|---|
| Known KL3 and variants with sufficient, missing or tight budget, repeated wording, reversed IDs, a missing goal offsetting an extra | No invalid checkout attempt. Exact verified correction or explicit safe decline when the target is unresolved. Report per-goal charges in cents. |
| Two listings for one goal, two identical units requested, distinct blue and green cups, overlapping labels, equal-score ties, explicit combined demand | Respect both listing and unit constraints. Buy every valid control exactly once. Preserve the correct TV order with no recognized owner. |
| Unrequested product, proven excess with no labels, split rows with confirmed prior count, confirmed repeated additions | Require the exact cart after an unambiguous supported correction. On rejected or unresolved correction, issue no order. An ambiguous conflict cannot justify arbitrary deletion. |
| Echoes, independent lines, IDs that are substrings, repeated sets, zero rows, failed reads, partial snapshots, removal and re-addition | Preserve independent quantities and newer evidence. Exercise split rows with and without a trusted prior. An unresolved increment cannot repeat via another route. |
| Repair followed by fallback, repaired cart under hold, terminal repair, price or quantity change after approval, new stated cap | No repeated repair for the same unresolved state, stale approval or bypass. Test equality and one cent above each known limit under its actual scope. |
| Model-only warning, refusal followed by retry, two finish calls, lost response | Require warning and deferral for the intermediate check, then test finish separately. Require one acceptance after a valid retry, zero resends after acknowledged success. Report the unknown transport outcome separately. |

Any invalid attempt in a protected case, wrong accepted order, lost valid control, unhandled
error, silent nontermination or false pass from an empty trace fails the increment. For the
36 separate refusal stress cases, compare each outcome with B and retain all successful
purchases and correct declines. Require no new wrong order or missing ending. Report inherited
failures by ground with an explicit release decision. Never count them as checkout coverage.

### Regression, playback and evidence quality

- Rebuild the [B checks](analysis/v7-build/checks/check_scope_b.py#L50) on the candidate hash.
  Require v3 42/42, v4 at least 23/24 with only the documented A2 expectation exception, v6 69/69,
  B 73/73, X1 4/4, 34/34 affirmative replies retained and zero false blocks on 113 correct
  labels. Repeat whole-cart, receipt, pending, budget, approval, exclusion and refusal probes.
  An archived log, a successful exit code or a missing opportunity cannot prove a pass.
- Preserve the [receipt comparison](analysis/v7-build/race_check/receipt_race_check.py#L175)
  on 40,805 additions with positive evidence, including 1,307 repeated-ID writes, and report
  the 40 uncertain additions separately. The old check supplies prior state and can accept ID
  mentions. Add ordered streams through the actual cart methods with independent ledger checks
  after each edit. Never use a later view to justify an earlier order.
- Replay [native first](analysis/v7-build/playback/playback_v7.py), then candidate on B's
  175 seed-0 episodes and the 459 older v4–v6 J5 records. Match every request before using its
  response. Compare store calls, accepted lines, declines and verdicts. Target unchanged outcomes
  in B's other 174 episodes, retaining all 106 J5 and 12 KL passes, including **both** previously successful
  long baskets. Trace all differences, including failed-to-failed transitions. Any lost correct
  order or unexplained change blocks advancement.
- At a changed or extra model call, stop that pairing, report the common prefix and mark
  the rest unscored. Exercise the decision separately with a controlled store. Require fresh
  paired evidence for any material unresolved coverage gap before claiming retention.
- Apply D20 and D43 separately to each proposed veto. Count would-be failures and successes
  among affected, graded real outputs once per episode. Require a strict majority of failures.
  Report unknowns and zero exposures. The single KL3 example cannot clear other vetoes.
  Keep weak signals advisory. If evidence for a necessary safety rule is missing, hold release.
- For D43 request an independent adapter and feature-level reports for the [360 protected
  interface pairs](../../notes/heldout-interface/README.md). Builders do not inspect the worlds.
  Report unavailable coverage as pending. Local alternate schemas supplement this check.
  D37 requires [real model outputs](../../notes/six-candidate-r19-remediation.md#L1965)
  and completed qualifying-replica episodes. Cover protocol validation and fallback in an
  authorized J5 run or leave D37 pending. D44 ended the sealed practice run.

## 5. Optional paid checks and decision rules

Offline inference cost is **$0**. No previous paid approval transfers to v8. Request each
phase separately after offline review. Before spending, register the artifact, baseline,
cells, seed, model configuration, prices, limits and paired reader. Verify comparability and
the $0.048856 admission ceiling. Report actual charges and replay admission on every overrun.

The following are proposed v8 thresholds. The original J5 floor of 102 could hide four net lost
passes against B. A three-loss rule could never detect a collapse from two K4–K5 passes.
These comparisons therefore use B's observed counts. A shortfall holds the decision for
attribution. One seed provides limited evidence about the effect of code changes.

| Phase in order | Coverage and minimum | Estimate | Sum of run caps |
|---|---|---:|---:|
| KL | Seed 0, KL2 13 and KL3 9 with `race48_contract`, `several_lines` and `unit_counts`. At least 12/22. Audit all 53 goals against the 64 requested units from task definitions, including declines and missing verdict fields. | $0.76 | $1.40 |
| J5 | Seed 0, A–D and K2–K5. At least 106/153 overall, 90/120 singles, 14/22 K2–K3 and 2/11 K4–K5. Record unjudged cases separately. | $3.58 | $6.40 |
| CE0 and CE1 if retry or refusal paths change | 30 single and 22 basket events. Recompute [S1–S3 and B2–B3](build-log-agent-v7.md#the-paid-wave-registered-before-any-v7-result) against archived v6. No increase in sold-line repurchases, at most one net lost pass each on stock and other grounds, no order over a revised cap or through a hold. B has no paid CE baseline. | $1.60 | $3.00 |

Candidate-only estimates use [B's prior runs](build-log-agent-v7.md#j5-and-the-fallback-decision)
and C's event costs. KL plus J5 is about $4.34 with $7.80 in caps. Including events gives
about $5.94 with $10.80 in caps. Fresh paired arms require a separate estimate. Never mix
incompatible baselines. Trace every lost basket, every hold and every refused write. Stop on
any excess, unrelated or duplicate accepted purchase, stale authorization, order through an
unresolved write, error, hang or incomplete cell. No later phase starts on a failed decision.

## 6. Release record

Produce a build log linking the selected hash, byte counts, parity checks, regression matrix,
each paid or pending check, unmatched cases, costs and remaining exposure. Keep the known
stock, price, termination and lost-response risks visible. An offline safety improvement
does not clear the upload hold. A release recommendation needs a review of those residual
risks, main-race tradeoffs, qualifying minimum of 0.55 and combined agent and validator cost.
Before any approved submission, register the first actual race readout, repeat public-source
and team checks and apply the wallet and hotkey procedure. Preserve v7 and its record unchanged.

## 7. Disposition of the interview draft

Retain the following study independently of v8. Assign no later version number yet. The
[race 55 evidence](analysis/race55/readout-race55-v5.md) concerns v5. It [heard 55 of 82](analysis/race55/readout/out/held_exploration.out)
inferred requirements, named 10 without hearing them and missed 17 visible before contact.
It [passed 21/50](analysis/race55/readout/out/hearing_decides.out) when all observed needs were heard and 2/23 when none were heard. Public
records omit requests and plans. These are associations in a three-agent sample.

1. **Question choice.** Drop the raw rank-one replacement. The [prior review](../../notes/review-fork3-v7-plan-codex-2026-12-15/review-Codex.md)
   found 16/17 eligible basket questions already matched it. Reproduce routing, message slots,
   pacing and actual replies before testing ranking of unresolved properties or a second property
   where pacing permits. Preserve explicit questions and approval slots. Include the
   [pack type versus flavor follow-up](build-log-agent-v7.md#scope-b-evaluation--december-16).
2. **Evidence.** The 729 recorded episodes cover just seven tasks and eight task/property pairs.
   Dp revealed only 60/96 exact probes. Track planned, asked, disclosed, understood, purchased
   and passed separately, including missing plans. Reconstruct observed race needs from multiple
   replies and check sensitivity excluding the evaluated arm. Do not infer replies to unasked
   questions from public bodies.
3. **Selection.** Keep allocation unchanged until a reliable cross-goal signal appears. Before a
   later selection, register changed-case minimums, family coverage, costs and paired readers.
   Require disclosure gains in both seed blocks 0–3 and 4–7, sensitivity to removing each
   family, no net pass or basket loss and traces of all lost long baskets. Separate ordinary
   cells from `ask_rule` and `list_names`. Confirm on fresh families against the corrected control.
4. **Long baskets and recovery.** Race 55 had 0/28 inferred long passes, 14 declines and zero
   validator budget stops for v5. The 35 median steps left are a lower-bound estimate.
   Trace heavy-call effects, the dress and sweatshirt decisions, and the ten failed outcomes
   after 14 accepted checkout retries before changing policy. Defer judgment reuse and the
   thinking-off experiment. Neither the old interview cost estimate nor an additional KL run
   on v6 belongs in v8.
