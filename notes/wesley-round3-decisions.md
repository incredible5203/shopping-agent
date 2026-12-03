# Wesley round-three review: decisions and independent implementation plan

Decision date: December 3, 2026. Inspected Git HEAD: `d120379`.
Status: **review and implementation plan only**. All three current `agent.py`
files and all frozen v1 sources remain unchanged. No paid inference, practice
world, wallet action, submission or promotion was performed.

## Decision

Preserve **`03_mixed_adaptive/agent.py` exactly** as the control during the
replacement of the other two implementations. Independently implement:

- **Single precision:** an incremental verification state machine.
- **Multi optimizer:** a candidate-table constraint and optimization engine.

The preserved mixed candidate is not bug-free or approved for deployment.
Its functional repairs are specified below as a separate version update;
applying them would change its bytes and must not be described as leaving it
unchanged. Its current artifact, its frozen v1 development base and any future
repaired mixed version are three distinct identities.

## Reviewed evidence

Inputs are the three family-specific `REVIEW_Wesley_round3.md` files:
[single](../miners/01_single_precision/REVIEW_Wesley_round3.md),
[multi](../miners/02_multi_optimizer/REVIEW_Wesley_round3.md), and
[mixed](../miners/03_mixed_adaptive/REVIEW_Wesley_round3.md).
Their full hashes and the inspected source/artifact identities are recorded in
the [evidence manifest](review-evidence/wesley-round3-2026-12-03/manifest.json).
Wesley's input files were read without modification.

Independent checks:

- Source inspection confirms the reported model and integration paths.
- [Routing probes](review-evidence/wesley-round3-2026-12-03/routing-probes.py)
  reproduce M1, M2, strict pin behavior, M3 and M4 on all three actual bundles
  using an in-memory verbose proxy. Saved
  [results](review-evidence/wesley-round3-2026-12-03/routing-results.json)
  include exact artifact hashes.
- [Round-two recheck](review-evidence/wesley-round3-2026-12-03/recheck-round2.py)
  reuses the existing 13 plain-tool probe groups and ten optimizer scenarios
  per family, without overwriting the historical evidence. All current-defect
  assertions reproduce; [results](review-evidence/wesley-round3-2026-12-03/round2-recheck-results.json)
  retain the positive and negative controls.
- Targeted existing routing, engine, inventory and payable tests: **220 passed**.
  Those passing regressions do not contradict the newly demonstrated blocked
  completion paths. The review's 745-test total is Wesley's full-suite report,
  not a new full-suite result from this planning task.

## Findings and settled remediation

| Finding | Verdict | Decision and acceptance boundary |
| --- | --- | --- |
| M1: default local practice aborts | Verified; critical measurement blocker | The harness supplies `SANDBOX_MODEL` for its reference agent, while our policy treats it as an explicit pin. Adopt a miner-owned `ORO_MINER_MODEL_PIN`; ignore the reference variable for model selection, regardless of its value. Default local and network execution must use the approved role chain. Invalid explicit new pins and unsupported providers still stop before calls. |
| M2: non-OpenRouter configuration aborts | Verified intentional policy, with an operational qualification | Keep the rejection. Current ORO documentation supports only OpenRouter, so the Chutes probe describes legacy/misconfigured input, not a supported current deployment. The clear rejection stderr event already exists; test and retain it. Provider, credit and registration belong in deployment preflight. |
| M3: any missing-cost response removes Sonnet | Verified; repair with a billing qualification | Separate successful responses missing cost, explicit rejected requests and indeterminate dispatched transport failures. Accumulate every valid reported cost even on errors. Never turn a missing cost into zero or assume a timeout was free. A definite rejection must not disable Sonnet merely because no successful-response usage exists. A dispatched timeout can retain a separate conservative uncertainty block. Every Sonnet HTTP attempt still consumes its two-attempt allowance. |
| M4: actor 400 disables later planning | Verified | Track request incompatibility by model plus response mode and canonical tool-schema/capability signature. An actor-schema rejection must not disable tool-free planning. Preserve model-wide quarantine for observed wrong served models or thinking-contract violations. Account/model permission errors need evidence of their scope; HTTP status alone does not establish every error as globally permanent. |
| M5: heavy plans now use Haiku | Workload concern verified; model-quality regression unmeasured | Keep the approved models and thinking OFF. First reduce protocol sections by actual capability and emit compact typed finish deltas. Measure repairs, truncation, validity, latency, calls and finish rate before changing output budgets or specialist allocation. |
| M6: context cap reflects earlier assumptions | Fixed caps verified; proposed automatic enlargement rejected | Both the 420,000-byte context gate and 500,000-byte whole-request gate need coherent budgeting. Account for selected-model context, output reserve and conservative token estimates, while retaining absolute byte, time and call bounds. A nominal million-token window is not a cheap or safe operating budget. Preserve full source evidence locally; project only relevant material without deleting unresolved facts. |
| M7: no seed or variance record | Observation true; determinism claim qualified | Add content-free plan hashes and repeat-run measurements. Send a seed only when the actual endpoint supports it. Neither a seed nor a temperature setting guarantees deterministic output. Hashes are telemetry only and must never select a strategy. |

M1 requires an explicit documentation/test migration: update the old
`SANDBOX_MODEL` pin contract in AGENTS.md, model-policy documentation, builder
metadata and negative-configuration tests together. Do not ignore a bad
**miner-owned** pin or normalize a legacy model ID into an approved model.
Retain strict single-model behavior for an explicit approved pin: a pinned
Haiku failure must not silently call Luna. Without a pin, fallback remains
available.

The current upstream sandbox forwards only its documented inference variables;
it does not automatically forward a new miner-owned pin. Default role-chain
practice needs no new variable. Any optional pin launcher must demonstrate its
private sandbox forwarding path; do not promise that setting a host variable
alone pins a real validator run. Keep `public/oro` unchanged.

A provider rejection of a required non-thinking control is a compatibility
failure, not permission to remove that control. Retries must keep thinking OFF.

Primary source locations:

| Area | Inspected source |
| --- | --- |
| Configuration and model roles | `mining_runtime.py:84-136` |
| Cost accounting | `mining_runtime.py:147-180` |
| Rejection diagnostic | `mining_runtime.py:1586-1590` |
| Context/request caps | `mining_runtime.py:1620`, `1685-1686` |
| Quarantine and response validation | `mining_runtime.py:1727-1774` |
| Full finish refresh | `mining_runtime.py:1896-1918` |
| Local reference-model injection | `public/oro/docker-compose.yml:303`; `subnet/local_generated_validator.py:430-440,710` |
| Reference variable's intended meaning | `public/oro/docs/miner-guide.md:68-72` |
| Sandbox environment forwarding | `public/oro/subnet/sandbox.py:61-80,213-227` |

Paths beginning `public/oro` in this table are relative to the workspace root.
Current operational evidence: [ORO inference providers](https://oroagents.com/docs/miners/inference-providers).

## Round-two repairs remain required

The [round-two decisions](wesley-round2-decisions.md) still govern semantic,
coverage and optimization correctness. The model update did not deliver them.

| Work package | Required implementation |
| --- | --- |
| MO2: prune before demanding irrelevant membership | Establish the objective-specific competitive set before requiring membership clarification for every rival. A proven non-improving alternative can leave the optimum obligation without being marked eligible or authorizing its purchase. Better candidates, meaningful ties, unknown final totals and frontier obligations remain relevant. This pruning cannot establish no-fit decline. |
| X3/X6: ordinary replies and concise questions | Interpret actual answer fields and free-text replies against the precise asked proposition. Accept `Yes.` where appropriate; preserve conditions, contradictions and partial answers. Fit the actual message schema or expose a useful diagnostic. A leading `not` is not a refusal algorithm. |
| X2/SP3/MA3: membership and approval | Permit one deliberately combined question where procedural wording allows. Bind both propositions to the exact listing, SKU, quantity, payable total and request revision. Generic approval cannot turn a carrying case into the requested product; mandatory exact wording cannot be silently rewritten. |
| X4/MA1: revisions | Interpret fresh scoped changes and provide runtime confirmation for unresolved changes. Preserve units, operators, hardness and unrelated requirements. Invalidate affected cost, ranking, scope and approval. A proposed tightening cannot prove decline or authorize purchase. |
| SP1/SP4/X5: meaning and field uncertainty | Add grounded field/value interpretation and proposition-specific confirmation. Keep uncertainty local to the unresolved property; independently established hard failures remain usable. Do not install synonym/product/unit tables or equate matching values with matching fields. |
| X1/MO1/SP2: ordinary-tool completion | Discover actual enumeration capabilities and their documented completeness guarantees. Reconcile all pages, scopes, filters, caps and revisions. A BM25 top-k query, even with a wrapper's `has_more:false`, does not prove complete inventory. If no complete interface is available, global optimum/no-fit may remain unresolved. |
| X9/MO4/R2-J1: item scope and baskets | Track search origin separately from proven item relevance. Store a validated coverage proof for each item kind instead of reusing one proof for every basket line. Retain overlapping/unclassified hits and exact joint affordability, seller and voucher rules. |
| MO3/X7: bounded acquisition and prompts | Prune safely before asking/quoting. Batch only explicitly identified propositions with independently tracked replies. Build capability-selected prompts and compact finish deltas without omitting existing hard constraints or duties. |

Verified integration examples: `decision_support.py:412-423` checks pending
membership before ranking can prune; `:431-435` reuses one coverage proof for
every basket item, although `:354-372` requires the exact item's kind.
Free-text budget revisions can remain pending in `mining_runtime.py:802-826`
and block finish at `:1496-1499`.

Reserve the two existing Sonnet attempts for material revision/approval
interpretation as a **measured experiment**, not an established improvement.
Do not increase the allowance or enable thinking as part of this plan.

## Why preserve mixed adaptive

All three bundles contain the same five shared modules. After replacing only
the top-level `BUILD_FAMILY` value with `"<family>"`, Python 3.12
`ast.dump(..., include_attributes=False)` is identical across the three,
SHA-256 `b5e0529e4cdd5606d94d2500c1e79b7db5373c72d68ed0c7bef2fa43798adeea`.
Current behavioral differences are sampling targets, refresh intervals and
work ordering (`mining_runtime.py:23-27`, `strategy_engine.py:312-315`).
`prepare_miners.py:111-129` embeds the same full sources in every candidate.
The choice below concerns the easiest architecture to retain and specialize,
not an existing structural difference or a measured performance advantage.

| Candidate kept | Implementations to replace | Relative engineering burden |
| --- | --- | --- |
| Single precision | Multi optimization and mixed change/approval orchestration | Highest: reconstruct both optimization and the broadest orchestration needs |
| Multi optimizer | Single verification and mixed orchestration | Higher: reconstruct complex revision/procedure handling |
| **Mixed adaptive** | **Single verification and multi optimization** | **Lowest of these choices:** retain the broad orchestration design and build two more focused execution models |

This is an engineering judgment. There are no measured scores establishing
that mixed is the strongest candidate. All three currently embed the broad
machinery; preserving mixed avoids carrying its universal plan/refresh engine
into either replacement.

The exact unchanged control is:

```text
miners/03_mixed_adaptive/agent.py
bytes: 272012
sha256: 71e26ed46429e72c15c760314adb71fcd1c7466208fa5a94daa3edc67abd4394
```

Do not overwrite this file through an all-family rebuild during replacement.
Do not replace its frozen `mixed_adaptive.v1` identity with this newer control.
Its known M1/M3/M4 and round-two limitations remain visible until a separately
identified functional update is implemented.

## Independent designs, with functionality preserved

### Single precision: verification state machine

Use a dedicated source tree, provisionally `implementations/single_precision/`.
Its reachable control flow is:

1. Compile current shopper requirements and discover schema-valid tools.
2. Inspect a budgeted few products and build a provisional observed store
   profile with evidence, confidence and unknown/mixed states.
3. Stream discoveries into per-item requirement checklists. Track each
   predicate as pass/fail/unknown with source, SKU, quantity and revision.
4. Advance explicit stages: inspect, resolve missing evidence, clarify,
   check current cost, request required approval, revalidate, finish.
5. Use small typed extraction/classification calls for individual unresolved
   decisions. The state machine selects actions; do not reproduce the current
   universal full-plan plus free actor loop under new names.
6. On revisions, recompute affected checklists from retained observations and
   reset dependent stages. Preserve independent facts and exact approval
   invalidation; never discard the new condition to regain completion.

For requested ranking, maintain an incumbent and a scope ledger with an
independent comparator. For multiple items or coupled totals, use bounded
combination checks rather than assuming independent purchases. The word
single describes prioritization, not permission to ignore extra hard
requirements, quantities, objectives or procedures in the actual input.

### Multi optimizer: constraint table and competitive frontier

Use a separate source tree, provisionally `implementations/multi_optimizer/`.
Its reachable control flow is:

1. Compile per-item hard predicates, exact priorities/objectives, quantities,
   literal units and procedure dependencies from the current input.
2. Normalize current observations into candidate domains keyed by item,
   product and SKU; keep field provenance and explicit unknowns.
3. Maintain independent relevant-inventory scope ledgers per item. Derive
   complete scope only from actual interface guarantees.
4. Apply proven hard failures and calculate objective-specific optimistic
   bounds. Form feasible, excluded, unresolved and competitive sets before
   scheduling expensive membership questions or final quotes.
5. Choose the next acquisition by its effect on the unresolved competitive
   set. Use request-derived lexicographic comparison, nondominated-member
   selection and complete-frontier claims as distinct operations.
6. Search joint baskets with exact money arithmetic and bounded branch and
   bound. A pruning bound must include relevant quantity, stock, seller,
   discount and final-charge coupling. Unsupported bounds retain uncertainty;
   reaching a search cap does not prove optimality.
7. Produce a purchase proposal and exact decision fingerprint, obtain fresh
   required approval, then revalidate costs and duties before finishing.
8. Recalculate affected table columns and dependencies after changes instead
   of regenerating the current universal plan at fixed intervals.

A cheaper-looking unit price cannot replace a payable-total objective. A
candidate with unknown competitive cost stays relevant. Quote batching must
follow the actual tool contract rather than inventing a basket-quote API.

### Common behavioral contract, not a common large runtime

Both replacements must retain:

- Initial observed store profiling that steers work without creating facts.
- Every hard requirement, negative condition, quantity, stock and money unit.
- Scoped hidden-needs clarification, partial/no-preference/unknown states.
- Source-backed semantic interpretation and supported ordinary-tool paths.
- Current payable-cost eligibility and eligible/excluded/pending views.
- Supported objectives, per-item coverage and exact coupled basket checks.
- Fresh revision handling, required messages and approval/finish reserves.
- OpenRouter only, exactly the approved three models, thinking OFF,
  bounded attempts and response/served-model validation.

Reuse behavioral specifications and synthetic fixtures. Independently implement
the state, acquisition scheduling, interpretation protocol and finish checks.
Do not copy the full `LivePlan`, `StrategyEngine`, `DecisionEvidence` or planner
prompt into the replacements. New wrappers around those classes, removed
unused branches, model swaps, variable renaming, reordered functions or padding
do not establish independent strategies.

Official [ORO code requirements](https://oroagents.com/docs/miners/code-requirements)
require meaningfully different logic across miner hotkeys and restrict shared
unpublished work. Accordingly, shared specifications and standard SDK request
conventions are not a license to share a substantial private engine or prompt.
No verified safe shared-code percentage or public acceptance threshold exists.
Review provenance and reachable behavior; do not optimize toward a guessed
detector score or repeatedly submit variants to probe rejection rules.
Even genuine independent implementations do not guarantee server acceptance.

## Delivery order and release gates

| Phase | Deliverable | Exit condition |
| --- | --- | --- |
| 0. Preserve control | Exact mixed hash, input reviews, current routing/semantic evidence and existing v1 records | Current artifacts and frozen bases unchanged; existing defects explicitly recorded |
| 1. Separate build paths | Per-family source manifests and implementation IDs; selected-family build; effective inference-contract validation for each architecture | Building either replacement leaves mixed bytes and registry entry untouched; a failed selected build writes no artifacts |
| 2. Establish corrected contracts | M1, M3, M4 and round-two regression scenarios; MO2 first among semantic/optimizer repairs | Clear positive/negative outcomes; no false assertion that the unchanged mixed control now passes repaired behavior |
| 3. Implement single | Independent verification state machine with concise replies, meaning/revision recovery and current-cost checks | Existing applicable positive/negative behavior preserved; intended repaired paths complete with scripted inference |
| 4. Implement multi | Independent constraint/competitive-set engine; MO2, per-item coverage and joint totals | Inferior rivals need no needless membership questions; competitive unknowns and unsupported global claims remain blocked |
| 5. Separate mixed repair | A new mixed version applying confirmed model/semantic repairs while retaining its architecture | Explicit new identity; original control retained; no silent v1 promotion or claim of byte preservation |
| 6. Measure and assess deployment | Public practice evidence, per-family/model telemetry, independent originality review | Real measured evidence distinguished from synthetic tests; deployment decisions remain separate from this plan |

Phase 5 is not needed to keep the two replacements structurally independent;
it is needed before treating a repaired mixed candidate as ready for comparison
or deployment. The literal unchanged requirement applies throughout phases
1-4. Keep **three families**, with no extra registered miner or hotkey implied.

Builder and verifier changes must preserve strict UTF-8 **below 900,000 bytes**,
one synchronous `agent_main`, static safety checks, exact source manifests,
approved model roles/off controls, and all frozen v1 hashes. Do not weaken
model validation merely because it currently recognizes one class layout;
support each new implementation with equally strict static checks plus
request-boundary tests. Each bundle contains only its actual implementation;
no packing, encoding, dynamic execution or dead padding.

Test actual generated files through a common scripted-proxy contract. Do not
require identical internal classes, JSON plan shapes or dialogue sequences.
Keep pre-change control tests separate from acceptance tests for corrected
behavior. Matching the control's known defect is not parity success.

Required regression groups include:

1. Default local reference configuration uses the approved role chain;
   invalid miner pin/provider makes zero calls; explicit supported pin stays
   pinned; all emitted inference requests have thinking OFF.
2. Explicit rejected request versus successful missing-cost response versus
   ambiguous timeout accounting; specialist attempts never exceed two.
3. Actor schema rejection preserves later compatible planning; wrong served
   model or observed reasoning remains quarantined globally.
4. `Yes.`, answer wrappers, conditional approval, partial batches, fresh
   budget changes, negated changes, unrelated numbers and semantic overlap.
5. MO2 inferior/tied rivals versus better tie-breakers, unknown payable
   totals, coupled discounts and full Pareto-frontier requests.
6. Valid complete enumeration versus BM25 omission, capped pages, changed
   filters, two distinct item kinds and overlapping search results.
7. Price rises after cart addition, SKU/quantity changes, added declared
   charges, stale quotes, voucher/seller changes and mandatory reapproval.
8. Short message schemas, changed requirements after approval, tight finish
   reserves, oversized indispensable evidence and truncated finish plans.
9. Selected-family builds preserve the mixed control and every frozen v1;
   all bundles remain readable, self-contained and under the byte limit.

Measure valid-plan rate, interpretation errors, repair/truncation rates,
completion, model/purpose calls, latency, reported cost and unknown accounting
separately. Telemetry must not publish task inputs, shopper text or prompts.
Practice inference is paid work and was not performed for this review.
