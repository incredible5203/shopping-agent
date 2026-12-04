# Complete the current agents before family refinement branches

Plan date: December 4, 2026. Stage A is now implemented and its joint offline
gate has passed; see the [implementation record](semantic-recovery-update.md).
The starting identities below describe the pre-update reference, not the new
artifact hashes. Branch/checkpoint creation is recorded after that validation.
This document implements the user's requested order:

1. Update all three current latest agents with every settled required repair
   and capability.
2. Verify the complete three-agent set and record one completed checkpoint.
3. Only then create family refinement branches from that new checkpoint.
4. Evaluate and integrate useful refinements while retaining three miners.

The original planning commit `97325e8` changed no miner code or generated
submission and created no branch/tag. Subsequent implementation leaves frozen
baselines, original reviews and historical research evidence unchanged.
Completion statuses below distinguish implementation, checkpoint creation and
optional refinement.

This document determines execution order for the
[semantic routing and recovery decisions](semantic-routing-and-recovery-plan.md).
It does not reduce their functional scope. In particular, **all settled P0
and P1 packages belong before the branch gate**. P2 optimization experiments
follow the completed checkpoint. The earlier suggestion to branch directly
from `4a6d60f` is replaced by this order.

## Starting set and three different reference points

The current development line is `master`, inspected at `4a6d60f`. Its active
code is byte-identical to implementation commit `c1976b5`. Start from these
latest sources, not from an older winner, legacy root agent or frozen v1.

| Family | Implementation source | Generated submission | Current UTF-8 bytes | Current SHA-256 |
| --- | --- | --- | ---: | --- |
| Single precision | [source](../implementations/single_precision/agent.py) | [submission](../miners/01_single_precision/agent.py) | 148,763 | `c9578787b42d52694097b9fa3de674d423b978d26420fe689c54e6bb8d599666` |
| Multi optimizer | [source](../implementations/multi_optimizer/agent.py) | [submission](../miners/02_multi_optimizer/agent.py) | 144,577 | `80adeb10f5972d66e19bd73e92b3c7ebd2364d0d5152132a285f6eeb42c100ee` |
| Mixed adaptive | [source](../implementations/mixed_adaptive/agent.py) | [submission](../miners/03_mixed_adaptive/agent.py) | 322,754 | `2b7ae428f33c4336e57798baeffa952f254e82760b818508fa52f83dc1a0bfee` |

Keep these reference points distinct:

- **Designated development bases:** immutable `baselines/v1/agent.py` files
  and [baseline registry](../miners/baselines.json). Their identities and
  bytes remain unchanged throughout both stages.
- **Pre-update comparison:** the current sources at `4a6d60f`/`c1976b5`.
  Compare supported controls and the newly reproduced defects against them.
- **Post-update checkpoint, `C_ready`:** a future actual Git commit containing
  the completed three-agent set and its validation records. Stage B branches
  start here. It is not a replacement for the designated v1 bases.

Preserve the original mixed snapshot under
`miners/03_mixed_adaptive/controls/preserved_round3/`, its Git witnesses, winner
sources, Wesley's reviews/probes and historical evidence records. Existing
manifests describe historical active hashes; intended new active hashes are
recorded in new evidence, rather than rewriting the old manifests to match.

## Stage A: finish the three current agents together

Work on the current development line in reviewable functional commits. Family
implementations remain independent; sharing behavior specifications and test
data does not justify copying an engine or its full prompt between families.
Do not open optional family refinement branches while this stage is incomplete.

### Dependency order and concrete work

| Step | Required work | Dependencies and completion evidence |
| --- | --- | --- |
| A0: reference and contracts | Bind the starting sources, artifacts, frozen bases and original control. Define the shared acceptance matrix, outcome/authority records, source-scoped requirements and mandatory finishing/recovery reserves. | Before production edits. Identify actual supplied tools, message limits and step prerequisites in every fixture. The reserve policy applies throughout A1–A6, rather than being added last. |
| A1: action results | Separate delivery certainty, accepted/refused/unknown business effect, termination, store observations and delivered shopper statements. Handle non-error refusal wrappers and inner success markers correctly. Distinguish environment refusal from an inference model's refusal. | After A0. Standard-error recovery remains valid. Nonterminal definitive refusal enters reconciliation; `finished:true` stops calls. Unknown dispatch retains the exact outstanding envelope. Neither a success marker nor `finished:false` alone proves acceptance or rejection. |
| A2: authority and updates | Ground nested shopper statements in the actual tool/result contract. Add typed add/replace/withdraw/set-strength, quantity, objective and procedure updates, including atomic compound updates and event deduplication. | Uses A1 and A0's stable scoped IDs. Apply only a sufficiently grounded update; seek bounded confirmation for an ambiguous source or target. Invalidate affected eligibility, quote and consent evidence together. |
| A3: request semantics | Cover the whole initial request with quoted spans and item/component scope. Represent grouped AND/OR/NOT, item-choice cardinality, exact references, selected-item compatibility and ordered fallback tiers. | Uses A2's update/invalidation contract. Preserve hard rules, soft wishes, objectives and duties separately. Keep unknown atoms unknown; do not flatten compound alternatives or turn a preferred attribute into a hard rule. |
| A4: acquisition and questions | Use observed store/profile evidence to prioritize inspection and actual-field questions. Apply scoped capability evidence to every query producer; respect supplied search modes, caps and cursors. Separate story context, unverified need, wrong product/component/variant and seller instructions. | Uses A3's eligibility expression. Product recognition routes actions; it never supplies a hidden answer. Query adaptation must not change request logic. Use existing compilation/observation calls; extra interpretation is bounded and justified. |
| A5: complete recovery | Reconcile the actual cart, remove affected lines, preserve valid alternatives, reselect, quote, reapprove and refresh exact SKU quantities. Integrate price, stock, budget, seller, voucher, reference and quantity dependencies. | Uses A1–A4. Derive reserves from the remaining actual action sequence. Same-context rejected proposals cannot loop; a relevant verified revision may permit identical arguments after fresh checks. |
| A6: build and joint verification | Rebuild all current submissions, run the focused semantic/recovery checks and full private suite, check model/size/provenance, and bind actual results. | All family packages below complete. Supported positive cases must finish correctly, not merely avoid unsafe purchase. Verify immutable controls and rebuilt-artifact behavior before declaring `C_ready`. |

This is a dependency order, not a requirement for a single large patch. Pair
each changed behavior with its focused regression and rebuilt artifact. Run
the complete suite at the final joint gate, and repeat it only when subsequent
changes or failures require another integration check.

### Independent family implementation packages

All nine packages are required in Stage A. A family-specific package here is
not deferred merely because Stage B also uses family-specific branches.

| Family/package | Concrete implementation | Required positive and negative checks |
| --- | --- | --- |
| Single S-N1 | Extend the existing FSM compilation/proof state with a compact condition tree, explicit choice groups, reference relations and ordered fallback tiers. Retain the flat-AND fast path. | Grouped OR rejects cross-branch combinations; unknown branches stay pending; alternatives do not become multiple purchases; fallback order preserves hard budget/stock. |
| Single S-N2 | Update `send`, `finish` and `failed_action` to consume normalized outcomes and maintain context-scoped rejection memory. | Repair the nine-rejection nonterminal-wrapper case; preserve error recovery and identical-envelope ambiguous-delivery handling. No premature accepted-order state. |
| Single S-N3 | Extend `apply_change` with typed strength and compound changes, nested source authority, dependency invalidation and branch-impact question selection. | Correct scoped withdrawal/softening; unrelated hard rules survive; partial answers do not resolve other fields; new evidence cannot clear stale approval. |
| Multi O-N1 | Extend the constraint table with lazily evaluated predicate groups, activated choice domains, sourced fallback tiers and selected-to-selected relations. | Avoid exponential eager DNF expansion. Check compatible combinations, exact quantities, shared SKU, seller/voucher coupling and competitive unknowns. |
| Multi O-N2 | Give `revise`/`interpret` explicit add/replace/withdraw/set-strength operations with stable IDs and retired records. | A withdrawal is not `value:null`; bare refusal or seller text cannot delete a predicate. Compound revisions commit atomically and retain valid unrelated conditions. |
| Multi O-N3 | Handle definite nonterminal refusal in `run`/`call`, re-enter acquisition, reconcile real cart changes and adapt only supported query modes. | Repair early return after the first wrapper refusal. Complete a supported alternative order, including fresh cost/consent/stock; prevent unchanged retries without forbidding verified revised-context attempts. |
| Mixed M-N1 | Extend `LivePlan.observe`, source records, dependencies and `revision_allowed` with contract-grounded nested authority, grouped intent, fallback tiers and choice/compatibility relationships. | Separate store changes, actual shopper changes and model interpretations. Reject undelivered drafts, wrong target and untrusted product instructions. |
| Mixed M-N2 | Add explicit observe/reconcile/remove-or-reselect/quote/approve/refresh/commit stages around its planner and actor. | Do not rely on the scripted compiler's prior knowledge of a change. Exercise represented refusal and changed-request paths through the actual entrypoint with normalized evidence. |
| Mixed M-N3 | Complete integrated multi-item recovery across grouped alternatives, shared SKU, seller changes, voucher validity and final budget. | Complete a supported coupled recovery; reject incompatible or overallocated pairs; recalculate final totals and repeat required consent only when relevant evidence changes. |

Keep each family's observed profile and question ledger usable for sparse,
structured and mixed evidence. An initially unclear store must remain unknown
or mixed, rather than selecting a fixed product-to-rule map. Mandatory approval
messages and finishing reserve take priority over optional profile probes.

### Shared acceptance matrix before branching

Extend the existing independent-family and recovery fixtures, or add focused
shared behavioral modules where that improves coverage. Exercise both actual
implementation entrypoints and rebuilt standalone artifacts. The following
are required behaviors, not claims that tests already exist or have passed.

| Area | Required cases |
| --- | --- |
| Full initial reading | Late clauses/negations; same words scoped to different items; budgets, objectives and procedures; reminders that do not create a revision. |
| Boolean scope | Flat AND control; same-field OR; cross-field grouped OR; compound NOT; unknown atom; unresolved ambiguous connective. |
| Fallback | TF6-style preferred red BL22B, then another colour of that model, then another model. Activate a tier only on its sourced condition; incomplete search or deadline pressure is not proof of activation. Preserve hard stock/budget and distinguish an ordered preference from an inclusive OR. |
| Item obligations | Two required items versus exactly-one/at-least-N alternatives; quantities; no accidental purchase of every alternative. |
| References and relations | Exact opened target; wrong component; stale target; compatible selected pair; incompatible pair whose members independently pass unary checks. |
| Shopper authority | Explicit disclosure, true replacement, withdrawal, hard-to-soft, partial answer, no preference, nonanswer, bare No, nested trusted statement, seller injection and undelivered draft. |
| Search | Supplied ANY/ALL/filter support; unsupported mode argument; observationally identical top-k results; pagination/caps; inconsistent snapshots; incomplete search does not prove no-fit. |
| Hidden needs and decoys | Same product kind with different needs; rare decisive field; irrelevant narrative; accessory/variant mismatch; no invented hidden answer. |
| Outcomes and effects | Error control; non-error refusal; inner success plus refusal; terminal response; uncertain dispatch; repeated notice; unchanged rejection loop; identical arguments after a genuine revision. |
| Recovery | Insertion, postapproval and atomic purchase rejection; price/budget change; actual removal; fresh final cost, consent and exact stock quantity; shared SKU/seller/voucher interactions. |
| Limits | Tight but feasible action/message reserve; insufficient capability or remaining budget; no fabricated no-fit/optimality claim and no bypass of a required procedure. |
| Delivery | Three independent families, approved non-thinking inference, unsupported model rejection, billing uncertainty, source/artifact equality, immutable bases/control and UTF-8 source below 900,000 bytes. |

The old refusal research probe is a historical defect snapshot. Do not edit
its recorded outputs or source hashes to make the new implementation appear
equal. Add a new regression/probe bound to the new sources and assert the
intended outcomes. Likewise, keep Wesley's original scripts unchanged.

### Verification commands and comparison policy

From `private/oro`, first run focused source checks for the changed family,
including new desired-behavior cases. The existing suites alone do not prove
the proposed semantics; an example starting command for the family suites is:

```bash
env PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 \
  python3 -m pytest -q \
  tests/test_single_precision_v2.py tests/test_single_round4_remediation.py \
  tests/test_multi_optimizer_v2.py tests/test_multi_round4_remediation.py \
  tests/test_mixed_round4_remediation.py
```

After all sources are updated, rebuild and verify the complete set with the
established local test environment:

```bash
python3 prepare_miners.py
env PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 \
  python3 -m pytest -q tests \
  --basetemp /tmp/oro-semantic-update-tests \
  --junitxml notes/semantic-recovery-update/suite.xml -o junit_family=legacy
python3 verify_strategy_delivery.py
```

Create the new evidence directory first and record the actual dependency
versions; `/tmp/oro-private-test-deps` is the existing local environment, not a
portable installation requirement. A prepared project venv may be used instead
with its exact command recorded. These are future implementation checks,
not results of this planning commit. The historical 1,244-test pass is not
evidence that Stage A is complete, and the new suite need not contain exactly
that many tests.

Compare existing supported controls with the pre-update current sources and,
where the interface is applicable, the designated v1 files read-only. Report
non-applicable comparisons explicitly. Do not preserve a demonstrated defect
merely to obtain behavioral equality. Preserve valid behavior and document
every intentional change. Rebuild repeatedly only to establish deterministic
bytes or after actual source changes; check both default and selected-family
builds without changing frozen files.

Run archive verification if archive contents change; do not overwrite old
verification reports simply because active miner code changed. Record new
implementation results separately from historical archive/research evidence.

### Joint completion gate G-A

Do not create the Stage B branches until all of these are true:

1. All A0–A6 work and S-N1–M-N3 packages are implemented in the three latest
   agents. No settled P0/P1 requirement is left under an optional-refinement
   label. Unresolved contract authority remains explicit and safely handled.
2. New shared positive/adversarial tests and existing regressions pass.
   Supported positive examples finish correctly, with all conditions and
   procedures. Safe unfinished behavior alone is not feature completion.
3. The known single/multi nonterminal-refusal defects are repaired; all three
   preserve standard recovery, transport ambiguity and repeated-event safety.
4. Source and generated artifacts satisfy the same behavioral contract.
   Build/delivery/model/size checks pass. All frozen baseline/control witnesses
   and original evidence remain intact. Relevant code and evidence are committed.
5. A new implementation record and manifest under
   `notes/semantic-recovery-update/` bind source/artifact hashes and byte counts,
   actual source commit, commands, JUnit output, comparisons and limitations.
   Use actual hashes/commit identities; never publish placeholder identities as
   completed validation. Scripted success is not a measured live score gain.
6. Record the resulting completed Git revision as `C_ready`. A local annotated
   checkpoint tag may name it `semantic-recovery-ready-v1`; this name denotes
   an integration checkpoint and does not modify any `baselines/v1` identity.

Commit each functional unit with its source, tests, rebuilt output and relevant
record. Suggested English commit sequence, adjusted to actual final changes:

1. `Normalize miner outcomes and scoped shopper revisions`
2. `Add grouped requirements and ordered fallback semantics`
3. `Route acquisition and questions from observed evidence`
4. `Complete coupled recovery across miner families`
5. `Record the verified semantic recovery checkpoint`

Do not declare readiness while only one or two families pass. If a family
fails, repair it and rerun affected integration checks before recording the
checkpoint. Mandatory functionality is completed in Stage A, not removed to
make an agent small or fast enough.

## Stage B: refine from the completed checkpoint

Only after G-A, create these proposed local branches from the same actual
`C_ready`/checkpoint tag. Do not use the pre-update `4a6d60f` as their base.

| Proposed branch | Optional refinement | Evidence needed before integration |
| --- | --- | --- |
| `refine/single-precision` | Incremental proof recomputation, reduced duplicate extraction/inspection, simpler equivalent FSM state and better question order. | All Stage A semantics remain. Show reduced repeated work or resource use on declared matched cases without losing late clauses, fallback tiers or recovery completion. |
| `refine/multi-optimizer` | Lazy branch ordering, admissible budget/objective bounds, conditional seller domains, safe dominance and equivalent-state caching. | Preserve global objective, competitive unknowns, compatibility, shared SKU, voucher and quantity coupling. Bound validity is demonstrated for every discarded search branch. |
| `refine/mixed-adaptive` | Correctly scoped interpretation caches, less redundant planner/actor work and better scheduling of already required recovery/profile actions. | Cache invalidation follows source/request/offer/cart revisions. No compressed prompt or skipped call loses required duties, new evidence, consent or recovery. |
| `integrate/family-refinements` | Combine accepted family commits and regenerate shared delivery metadata. | Start from the same checkpoint; verify the complete three-family set after integration. This is an integration branch, not a fourth miner. |

Each family branch contains the completed three-agent repository, but changes
only its own implementation, generated artifact, relevant tests/notes and
builder-required metadata. Unrelated family artifacts must remain byte-identical.
Keep a clean committed checkout before switching branches. Shared contract or
builder fixes belong in integration, must be applied consistently to affected
branches, and require comparisons against the newly aligned reference.
If a new required correctness repair is discovered after branching, repair it
in integration, repeat the affected three-family gate, and record a successor
checkpoint before resuming optional comparisons. Keep the original checkpoint
tag unchanged. Legacy common modules remain preserved-control regression
inputs; being unused by an active family is not permission to delete them.

### Rules for pruning code and task search

Removing program functionality and excluding a candidate are different acts.
Both need evidence; neither is justified by a product label or rarity alone.

- **Code removal:** prove a path is unreachable under the supported contract
  or equivalently replaced. Retain the acceptance case for its behavior. Do
  not remove grouped logic, withdrawal, clarification, reference or recovery
  because it was uncommon in the selected sample.
- **Eligibility pruning:** retain the source, scope, revision and logical
  reason. A false conjunct excludes its conjunction; a false OR branch does
  not exclude the other branches. Missing attributes and unopened products
  remain unknown.
- **Combination pruning:** use a sound bound for the actual objective and all
  active constraints. Listing price alone is not final payable cost; seller,
  quantity, compatibility, charges and voucher effects can change dominance.
- **Unknown protection:** capped retrieval, exhausted steps or a search limit
  cannot prove global infeasibility or optimality. A first passing OR branch
  does not prove the cheapest option across other unresolved branches.
- **Revision-aware pruning:** verified changes can revive a candidate or an
  identical action. Same-context definitive rejection is different from
  uncertain dispatch, whose exact envelope/idempotency safeguards remain.

### Branch comparison and integration decisions

Compare one change at a time with the completed Stage A agent on identical
tasks/seeds, tool adapters and step/message budgets. Include coupled recovery,
renamed fields/products, reordered clauses and held-out domains; no runtime
selection by race IDs, validator identity, date or hidden answer is permitted.

Record correctness, omitted rules, false eligibility, unsupported no-fit or
optimality, unnecessary declines, repeated mutations, steps, latency and
actual/unknown inference usage separately. Scripted call counts are an offline
efficiency measure, not a bill or live model accuracy measurement. No paid
inference or practice/race action is implied by these offline checks.

Accept a refinement only when its focused checks and all affected regressions
pass, supported correctness is retained, no represented hard-safety violation
is introduced, and a declared benefit is demonstrated. An aggregate improvement
does not excuse a newly unsafe order. If benefit is unmeasured, keep it an
experiment; if it regresses behavior, fix or drop that change.

Integrate accepted commits one family at a time, regenerate required metadata,
resolve shared metadata against actual final sources, and run the complete
joint verification after the combined result. Keep the completed Stage A
checkpoint available as the rollback/comparison reference. Produce exactly
three final standalone artifacts, with English implementation records and
commit messages and Korean user-facing reports.

## Execution status

- [x] Research decisions and starting source identities recorded.
- [x] Two-stage order and gate defined in this plan.
- [x] Stage A implemented in all three families.
- [x] Joint G-A verification and actual `C_ready` recorded: `dd7884b`, tag `semantic-recovery-ready-v1`.
- [x] Stage B branches created from `C_ready`; see the [actual branch record](semantic-recovery-update/branches.json).
- [ ] Refinements compared, accepted changes integrated and jointly verified.

The unchecked items are future work. This document does not claim their
implementation, validation, branch creation or performance gain.
