# Fork 2 v27 update plan

December 17, 2026 · [Standing instructions](../../AGENTS.md#test-for-regressions-before-finalizing-every-update-plan-user-december-17-2026) · [Frozen control](agent_v26.py) · [Paid report](paid-eval-agent-v26-Codex-2026-12-17.md) · [Reproduction and evidence](analysis/v27-plan/README.md)

**Decision for the next build.** Consolidate three repeated numeric checks, then isolate the temporary product comparison from the live field cache and decision log. The tested combination is **898,853 bytes**, a net saving of 1,135. It prevents two opposite errors in the subsequent selection of existing products. It preserves the current comparison's starting information and the existing purchase rules. The evidence supports a correctness repair. It gives no estimate of a race-score gain.

**Keep the release decision open.** Customer instructions can still disappear when the model summarizes a request. Experiments on approval, question order, signed ranges and attribute matching each lost legitimate decisions or admitted incorrect ones. None is in the build. No v27 miner was built, frozen, submitted or evaluated with paid calls during planning.

## 1. Baseline and priorities

At `16233fb9c463e4c6be17ac0f15eac98fefe116b2` the working agent, distribution and frozen v26 match at 899,988 UTF-8 bytes, SHA-256 `11dd9b19c0b06ebb5de83baff9fe1bcd2d4bcbc4818a196cdbebe90dd969e221`. The development source came from `db1c05075`. The [immutable record](agent_v26.json) names the later repository head at freeze. Source identity was verified at both commits. Use the original controls for every trial.

| Recorded measure | v18 | v24 | v25 | v26 |
|---|---:|---:|---:|---:|
| Full task credit | 46/74 | 52/74 | 47/74 | 50/74 |
| Ordinary single | 27/30 | 28/30 | 26/30 | 25/30 |
| Single with checkout events enabled | 16/30 | 20/30 | 18/30 | 20/30 |
| Complete baskets | 3/14 | 4/14 | 3/14 | 5/14 |
| Credited basket positions | 52/72 | 41/72 | 29/72 | 48/72 |
| Over-budget orders / sold-out purchases | 2 / 2 | 0 / 0 | 0 / 0 | 0 / 0 |

The [per-task comparison](analysis/v27-plan/outcomes-Codex.json) lists all 24 misses and every full-credit change. In these independent runs the first difference was a model reply on an identical request in all 74 pairs. When given v26 replies, v25 [reproduced 73 histories](analysis/v26-paid/impact-Codex.json), including all 50 wins and all nine changed grades. The five groups share 30 underlying tasks. These observations neither isolate model variability nor estimate the frequency of a mechanism in a future race.

| Change from v25 to v26 | Full gains | Full losses | Basket positions gained / lost |
|---|---|---|---:|
| Ordinary | `t-32cbbe307e`, `t-a9bf915ffc` | `t-0040fbe66b`, `t-3254025544`, `t-fc0b16b797` | — |
| Events enabled | `t-3553587b35`, `t-6fd2a792df` | None | — |
| Four items | Basket starting `t-56b3551396` | None | 7 / 3 |
| Six items | None | None | 5 / 0 |
| Six with events | Basket starting `t-56b3551396` | None | 10 / 0 |

**Priority by impact.** Customer authority is a safety requirement across every task. For score, prioritize discovering and verifying decisive needs before commitment because a missed requirement can invalidate a single order or an entire basket. Next address replacement quality after a stock or budget change. A late comparison affects a much narrower path. It is the only behavior change ready for implementation because its state error can be reproduced and repaired independently. The larger score opportunities still require evidence.

## 2. Code size and duplication

The internal limit is strictly below 900,000 bytes. Only 11 more bytes fit. The [source inventory](analysis/v27-plan/space-Codex.json) found 1,270 function definitions, no pair with an identical complete syntax-tree body and no non-special function name occurring just once. These are screening results. They cannot prove all paths are live. No method is approved for deletion based on a missing trace.

| Disposable change | Sites | Saving or cost | Resulting bytes | Decision |
|---|---:|---:|---:|---|
| Share numeric checks excluding booleans | 18 | −748 | 899,240 | Select |
| Also share integer checks excluding booleans | 10 | −288 | 898,952 | Select |
| Also share scalar text and numeric checks excluding booleans | 6 | −199 | 898,753 | Select |
| Copy existing bindings and trace in the comparison | 1 | +100 | **898,853** | Select together |
| Separately share simple dictionary, text and list tests on v26 | 361 | −2,595 | 897,393 | Reserve |
| Both cleanup groups before behavior changes | 395 | −3,830 | 896,158 | Measured reserve |

The selected order leaves **1,146 bytes**. The first three rows use additive savings including each helper definition. Replace only adjacent checks on the same plain local variable. Repeated lookups can have observable effects. Preserve subclasses, explicit boolean exclusions, evaluation order, all existing signatures and formatted prompt expressions. Exact reversal restored every source byte. Out of 126 type comparisons, accepting booleans changed six and requiring exact runtime types changed nine. All three new helpers executed in the [preview suite](analysis/v27-plan/boundaries-Codex.json).

The reserve would touch 361 more places in parsing, tools and output handling. The full replay supports its use as a separate experiment. It is unnecessary for this change and requires its own gates if activated. Do not remove signatures, pack the source, compress prompts or shorten names in bulk.

Two similar loops illustrate the risk of deleting apparent duplicates. [run_cart](agent_v26.py#L5184) accepts an empty edit plan with sufficient reserve. [set_cart](agent_v26.py#L11909) rejects it. The difference appeared in five of 40 paired cases. Preserve the different preconditions and exception handling. Likewise `plan_affordable` checks a proposed plan, whereas `cart_sound` also checks the held lines against each requested item. A shared arithmetic suffix cannot replace those obligations.

## 3. Selected correction and counterexamples

[think](agent_v26.py#L2246) can schedule one [comparison](agent_v26.py#L15303) before an existing model decision. [gap_state](agent_v26.py#L15269) checks authority, stock, price, remaining resources, section ownership and the single gap. After the read, the agent makes a shallow copy and gives it an expanded product table. The copy can still share two mutable objects with the active agent.

1. `line_proven → need_holds → need_stated → bound_pairs → bound_key` can infer an attribute name from the aisle. [bound_key](agent_v26.py#L12541) indexes its cache by aisle, property, value and two revision numbers. The extra rows change the evidence without changing those numbers. With a pre-existing dictionary, the temporary assessor can insert a match or a miss into the live cache. A cold dictionary is created on the copy, which explains why tests starting cold missed this problem.
2. A successful inferred binding also appends a diagnostic to the shared trace. Other code reads the last entry or scans prior changes. Temporary deductions must not become live evidence. Genuine transport, billing and store-step records belong to the live agent.

In [fresh synthetic stores](analysis/v27-plan/challenge-Codex.json), the same existing listing changed from unproved to proved and from proved to unproved with no change to its details. After stock revalidation, membership in [proven_candidates](agent_v26.py#L14632) also flipped twice. Restoring a fresh live calculation reversed both flips. These tests establish a selection error. They did not dispatch an order. In the **one real v26 comparison** both containers were shared, but the live dictionary already had two keys and neither container grew during assessment. This mechanism cannot explain the recorded decline from that evidence.

| [Isolation experiment](analysis/v27-plan/isolation-Codex.json) | Live proof flips | Live diagnostic leaks | Existing cache disagreements with fresh lookup | New misleading example |
|---|---:|---:|---:|---:|
| Frozen v26 | 2 | 2 | 2 | 0 |
| Copy trace alone | 2 | 0 | 2 | 0 |
| Copy existing cache alone | 0 | 2 | 2 | 0 |
| Empty cache and private trace | 0 | 0 | 0 | 1 |
| Copy existing cache and trace, with numeric cleanup | **0** | **0** | **2** | **0** |

**Why the smaller empty-cache treatment was rejected.** It passed the historical checks and 61 initial independent cases. A separate example then showed that discarding a cached miss let `closure_example` satisfy a closure requirement. The existing matcher accepts some keys with one additional word. Recalculation alone therefore cannot establish field meaning. This counterexample excludes the 898,821-byte treatment. The selected treatment retains two known inbound disagreements, one suppressed suggestion and one stale suggestion. Resolving those requires evidence about field meaning before invalidation can be widened.

**Implementation boundary.** After validating the response and assigning the temporary full table, give only that copy a shallow copy of the current bindings, defaulting to an empty mapping, and a shallow copy of the current trace. Existing value lists and log entries must remain read-only. Only new map entries and appended diagnostics are private. Do not copy the whole agent, reset live state, absorb the rows, alter the trigger, increase the comparison allowance or bypass a decline.

## 4. Broader weaknesses and the next experiments

These are research directions outside the selected build. All counts below come from either recorded outcomes or explicitly controlled local branches. A changed question, blocked order or new note earns no inferred credit.

### Customer instructions and repeated holds

The [authority controls](analysis/v27-plan/authority-Codex.json) separate choosing a product from approving payment. When the brief retains only an optional invitation, [choice_steps](agent_v26.py#L3047) can drop the last generic step. With an empty process list, [read_process](agent_v26.py#L3084) never visits it. In either case a separate stop or review instruction can go unrepresented before [act](agent_v26.py#L2405). In the five earlier zero-contact cases the fixture edited the cart and bought. A missing reply alone does not explain it. With an explicit ban still in force, a color selection also led to purchase in three controls.

| Treatment on the same 51 synthetic cases | Unauthorized checkouts | Previously correct outcomes lost | Previously incorrect outcomes corrected |
|---|---:|---:|---:|
| Frozen | 26 | 0 | 0 |
| Remove generic questions | 34 | 8 | 3 |
| Keep every generic question | 8 | 6 | 18 |
| Keep on restriction words | 12 | 3 | 14 |
| Block edits and purchases on restriction words | 2 | 4 | 24 |

The cases deliberately stress omissions. The 26 are not a paid failure rate. The selected source reproduced all 51 outcomes, including the defects. Blocking on keywords lost both a valid approval and a selected, approved order. **Before a release, resolve the outstanding authority failures.** Test an independent representation of the customer's current stop, approval and revision terms from the original message and later replies. Bind approval to the basket and price it covers. Recheck before each edit, automatic recovery and payment, including shared ending tools. A color answer cannot serve as purchase authorization. Compare against revoked permission, a product-only exclusion, earlier quotations, changed totals and later explicit approval. Require zero unauthorized writes or charges and preserve valid purchases.

The paid ordinary declines `t-fa3dff6e42` and `t-6fd2a792df` still had a pending choice. Seven plus one edits were blocked locally. One had no delivered question and the other had one. On the latter task the successful event variant disclosed pack type. Incomplete scope, no eligible display and an unanswered choice remain distinct possibilities. Test a retry rule only when the duty, eligible products, cart revision and latest reply are identical. A changed field, fresh stock or valid delegation must reopen the decision. Keep internal holds separate from provider retries.

### Missing needs and unsupported commitments

The [single-item study](analysis/v27-plan/singles-Codex.json) traced 60 histories and 73 purchase attempts through [interview](agent_v26.py#L8428), [question ordering](agent_v26.py#L8648), [review](agent_v26.py#L12832) and [purchase_hold](agent_v26.py#L14314).

- **Undisclosed preference.** The router order satisfied all captured requirements. The network preference was never disclosed. Its field sat behind a different field in the last compound question. The v24 and v25 successes obtained both network and maximum download speed. Moving the second field first across 164 question slots gained two disclosures and lost six, including speed. Promoting the last field gained two and lost five. The direction held on shopper seeds 0, 11 and 17. These were isolated replies. Test choosing one unresolved attribute that separates feasible listings before forming a compound question. Preserve the message reserve for mandatory choice and approval. Compare total useful disclosures, correct owner, completed purchases and displaced questions on unrelated shops.
- **Unverified requirement.** The cola and glasses purchases both reached checkout with a positive review and an acknowledged `proof_required` gap. In `active_review` initial unknowns are tracked separately from veto reasons. The unambiguous-owner shortcut in [assignments_fit](agent_v26.py#L14282) does not independently establish each requirement. Missing packaging disclosure is a competing issue in the cola order. Its event variant recovered after stock loss. A blanket hold on `proof_required` affects seven attempts including three previously successful histories. A hold on every strict miss affects ten attempts including four successes. No later outcome can be assigned to these blocked branches.
- **Signed ranges.** A narrow signed-range hold reached only the incorrect glasses attempt in the archive. On [24 independent fixtures](analysis/v27-plan/ranges-Codex.json), it reduced false releases from eight to six while increasing false holds from two to three. [_reach_state](agent_v26.py#L944) can join numbers across sizes, stale descriptions and unavailable options. It also accepts ±8 mV against ±6 V. Magnitude alone accepted ten bad examples. Test evidence tied to a single available variant, quantity, unit, current revision and both required directions. A missing alias needs a separate resolution path. Preserve the observed pass, fail, pass sequence after three revisions.

For the next proof experiment, first separate a contradiction, an unavailable field and an unresolved but potentially equivalent description. Use locally verified facts first. Test a single existing read opportunity only within the current allowance. Reject a design that forces the wrong purchase, turns a valid recovery into a decline, spends an approval contact or sends a second write on uncertain state.

### Replacement quality and incomplete baskets

In [event-enabled singles](analysis/v27-plan/outcomes-Codex.json), stock changes produced eight successes, three inferior alternatives and three declines across 14 cases. Only one of five reduced-budget cases succeeded. All eight price, drop and raised-budget cases succeeded. The three inferior stock replacements recur across the four versions. The local labels do not establish that a better in-stock alternative remained feasible after the event. First test feasibility under the revised budget and stock, then compare the replacement ranking among eligible products. Keep the original customer objectives and count rule. Test impossible cases, mixed units, a surviving equivalent option, a later reprice and a pending write. Do not rank with evaluator labels.

There were 18 pending-refresh holds and nine cart-review vetoes. Eight refresh holds on `t-4c419a2ae3` preceded success. Eight review vetoes on `t-a9bf915ffc` ended in decline. Eighteen of 23 orders with repeated checkouts earned credit. A retry limit based on count alone would threaten recovery. Require a trace of what changed in [refresh_checkout](agent_v26.py#L15020) and [checkout_observed](agent_v26.py#L14957) before considering suppression.

All 12 basket purchases filled every position. Seven received partial credit. Across 72 requested positions the [audit](analysis/v26-paid/details-Codex.json) found 48 credited, ten declined, eight undiscovered needs, three unmet requests, one inferior selection and two unjudged purchases. The two unjudged positions used the same jam listing reached through fallback search, with a recorded detail and no applicable label. Keep these unmatched labels separate. Do not change the miner to favor known labels or count the purchases as successes.

The [advisory experiment](analysis/v27-plan/evidence-Codex.json) tested field inference and the trailing exclusivity qualifier separately and together. On the only live comparison neither alone changed the request. Together they exposed a closure fact after 25 matching model calls and 116 matching shop actions. Reuse stopped **before reply 26**. Estimated input cost rose from $0.005588226 to $0.005606064. The eventual cart, score and cost are unknown. In the original run the model filled the gap without a note, then encountered a checkout veto and declined.

A larger cleanup allowed the combined treatment to fit at 898,866 bytes. On [independent stores](analysis/v27-plan/isolation-Codex.json) it surfaced six of seven opportunities and violated 12 of 49 vetoes. Even the direct-field qualifier treatment violated ten. A global value-only match violated 26 and changed 45 strict judgments. Reject all three. Test future equivalence only with evidence linking the correct clause, item, field and variant. Preserve exclusivity, conflicting and negative statements and later corrections. Require no new misleading suggestion, unchanged strict purchase checks and a real continuation before claiming improvement.

## 5. Build order, acceptance and rollback

1. **Pin and factor.** Verify the three v26 copies, then implement the numeric, integer and scalar helpers in that order. Compare exact signatures, prompt expressions and the inverse after each extraction. A boolean accepted as a number, changed pagination, stock interpretation or a differently coerced budget disqualifies that group. Reverse only the affected extraction, remeasure and retest the new combination before proceeding. No reserve cleanup is automatically authorized by a size shortfall.
2. **Isolate the two containers.** Stage the cache and trace separately in disposable controls, then combine them after the numeric cleanup. The expected source is **898,853 bytes**, SHA-256 `0d6f502669f7b49bbed291b54c1e9c38c103161f96548209523dc01169958a91`. An unexpected hash requires an explained diff and new evidence. Neither half alone fixes the complete bug. Remove both assignments together if live evidence changes, a new unsupported note appears or a current success is lost. Keep the numeric-only control for diagnosis. Do not release cleanup alone as a behavior improvement.
3. **Check reachability and cost.** Trace from `agent_main` through the normal loop to the admitted comparison and all three helpers. The inner assessment may append only private entries. Preserve the genuine dispatch log and previously recorded authority evidence. A shallow copy shares old entry objects. Reject any in-place modification of those values. The [stress case](analysis/v27-plan/boundaries-Codex.json) copied 4,096 map entries and 8,192 trace references in two containers totaling 213,136 bytes on CPython 3.12. Peak memory and latency remain unmeasured for this stress case. All three size cases used one existing comparison and zero new calls, contacts or purchases. Check actual time headroom on build. Abort if the evidence step displaces an admitted call, decline or required customer contact.
4. **Preserve execution.** Reproduce the [eight full replay arms](analysis/v27-plan/replay-Codex.json) and three component controls on all 42 basket histories. A changed body, observation or prior action ends reuse. Record the first difference and obtain a fresh continuation before judging it. Any unexplained lost success, added unauthorized action, missed cancellation, excess charge, unavailable purchase, changed ownership, extra write, overrun or unsafe termination blocks that change.

| Archived wave | Native reproduced | Same end as archive under v26 and selected | All credited retained | Successful repeat checkouts retained |
|---|---:|---:|---:|---:|
| v24 | 74 | 68 | 52/52 | 18 |
| v25 | 74 | 72 | 47/47 | 15 |
| v26 | 74 | 74 | 50/50 | 18 |

All eight full arms matched v26 on all 222 measured prefixes. This includes the same stopping points in six older v24 failures and two older v25 failures. **214 histories reached the recorded end and eight continuations remain unknown.** All 149 recorded successes were retained. No new win or loss was measured. On v26 the full 1,352 requests, 2,587 store actions and 211 customer contacts matched. Reused responses carry their historical costs. Planning spent no inference budget.

### Gates to rerun on actual build bytes

- [Existing tests](analysis/v27-plan/verification-Codex.json) must preserve 49 current checks, 67 duty cases, 56 local holds, 672 recovery states, 21 paging cases and nine resource scenarios. Require no new, lost or switched recovery orders. Preserve the five historical diagnostic results separately, including their failures. Keep both endpoint forms and real transport retries covered.
- [Branch checks](analysis/v27-plan/preservation-Codex.json) must retain 184 comparison guards, 38 admission decisions, 60 raw restriction probes, six refusal branches and eight scripted action cases. Two clean branches ordered once at 7,630 and 6,782 cents. Six cancellation, budget and stock branches stopped before checkout without a charge. Their later continuations are unknown. Both sources agreed on all 528 paired store variations across 24 seeds. Existing invitation and subject tests still pass only 34/36 and 15/19.
- Repeat all 61 new preview cases, both cache directions, the unrelated example, all 51 authority cases and 24 range cases. Preserve the five valid preview decisions and zero new veto violations. Confirm no live binding insertion, trace append or changed post-restock candidate from temporary facts. Report inherited failures separately. Never silently redefine their expectations.
- Enforce strict UTF-8 below 900,000, exact source and distribution equality, entrypoint, no explanatory strings, static security and identity checks, and a trace for every new reachable path. The [planning scan](analysis/v27-plan/team-Codex.txt) found zero additional identical normalized functions or long paragraphs in 46 comparisons after accounting for 353 public sources. Repeat with the current source pool and record structural metrics on the actual build. Local checks do not establish service acceptance.

### Separate release decision

Resolve the known authority defects before deployment. For any separately authorized paid comparison use contemporary controls, the 74 matched assignments, new shopper seeds, unfamiliar stores and a held-out set. Repeat uncertain changes. Keep the previous minimum of 52/74 overall, 28/30 ordinary singles and 20/30 event-enabled singles. Protect v26's stronger 5/14 complete baskets and 48/72 credited positions, and report the gap to v18's 52/72. Require evidence of a real benefit and explain every displaced success. Keep the 0.55 qualification threshold as a separate live check. Local rates do not establish qualification.

Keep the agent ceiling at $5/90 less $0.0067 per task, with all stricter internal checks. Include estimated validator share when projecting against $2/30 and $5/90. The previous ledger leaves $3.919433675, below the $4.39 reservation for one identical wave. This plan launches no paid work. Restore the exact frozen v26 working and distribution bytes if the integrated change fails its gates.
