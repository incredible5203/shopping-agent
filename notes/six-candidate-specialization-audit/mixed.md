# MIXED competition-specialization audit

Audited at master `5599202`. This is a read-only assessment of the current
primary and independent alternative; no existing source, artifact, test,
review or evidence bytes were changed. Evidence is scripted and offline.

## Decision

**MIXED retains some real family priorities, but its two files are not yet two
demonstrated competition specialists.** X0 has an executable mixed-family work
order, observed-field questions and staged recovery. X1 has an independently
authored transaction controller covering substantially the same broad goals.
Controller independence is established much more strongly than competitive
policy differentiation. Neither a large regression suite nor structural
separation establishes dominant race scores in its intended niche.

The original documents deliberately required all three families to retain
source semantics, hard conditions, hidden-need discovery, revisions, prices,
stock, approval and recovery. Their presence in MIXED is appropriate. The drift
is that the repeated repair gates mostly demonstrate broad correctness, while
the proposed family refinements and different versions have no matched,
budget-constrained specialization acceptance gate. Removing valid safety
checks would not correct that gap.

## Intended policy versus current implementation

The historical [family rationale](../strategy-families-ko.md) assigned MIXED
hidden preferences, interaction duties, requirement changes, cost/stock changes
and evidence refresh. The [requirements and variant decision](../competition-requirements-and-variants-ko.md)
described its priority as refresh, useful questions, verification and mandatory
procedure. The [branch-count record](../miner-branch-counts.md) explicitly kept
**three functional families**, with two independent review options per family;
its earlier optional MIXED refinement was scoped interpretation reuse, fewer
redundant planner/actor calls and improved recovery scheduling. The later six
file inventory did not demonstrate six different competitive niches.

| Area | X0 `agent.py`: orchestrator.v11 | X1 `agent_v1.py`: transaction_workflow.v9 | Assessment |
|---|---|---|---|
| Explicit strategy priority | `POLICIES`, `prioritize_work`: required work first, then refresh → question → verify → compare → retrieve; old questions can advance | One model-selected effect per turn; safety validates that proposal, with no corresponding task-kind scheduler | Actual X0 policy distinction exists. X1 architecture alone does not establish a different contest objective. |
| Store adaptation | `StoreProfile` tracks evidence, confidence, mixed/unknown state and reprofile debt; context carries summary, actual search capabilities and question inventory | Model sees opened listing fields and provisional labels; no aggregate confidence/mixed/reprofile record | X1 misses part of the standing provisional-profile requirement, independently reproduced below. |
| Initial sampling | Family settings expose sample target 5 and refresh interval 2, bounded by steps | No corresponding explicit sample target or guaranteed initial sample stage | X0 sample target is guidance, not an unconditional five-read mandate: ordinary two-product fixture finishes after observing two. Do not equate settings with enforced sampling. |
| Hidden needs | X0 automatically proposes one exact observed-field question, ranking relation impact, request hint, profile evidence and observed value variation | Model proposes questions from snapshot; no deterministic observed-field priority queue | X0 has a reachable specialization mechanism, but its value under realistic question limits is not measured. |
| Changes and recovery | Explicit reconcile/reselect/quote/approve/refresh state and dependency reserves; source graph and planner/actor repair | Source-document reducer, atomic typed updates, exact proposal stamps and budgeted safety gates | Both preserve recovery. Their algorithms differ; distinct target episode distributions and measured resource trade-offs are still absent. |
| Broad optimization | Grouped logic, choices, selected relations, fallback, joint basket and objective proof | Same categories of goals with bounded joint proof | Broad coverage is intentional mandatory compatibility. It must not be presented as evidence of niche superiority. |
| Inference economy | Planner refresh plus queued tools and fallback actor; same approved nonthinking model policy | One compact transaction response per selected action; same approved nonthinking model policy | The different call structure is real; saved billed-cost or race-score advantages remain unmeasured. |

Source anchors in the exact current implementation:

- [X0 policy configuration](../../implementations/mixed_adaptive/agent.py:1022),
  [work ordering](../../implementations/mixed_adaptive/agent.py:1548),
  [family sampling settings](../../implementations/mixed_adaptive/agent.py:2284),
  [initial sample guidance](../../implementations/mixed_adaptive/agent.py:5711),
  [reachable work dispatch](../../implementations/mixed_adaptive/agent.py:6077).
- [X0 profile updates](../../implementations/mixed_adaptive/agent.py:437),
  [summary](../../implementations/mixed_adaptive/agent.py:562),
  [automatic observed-field selection](../../implementations/mixed_adaptive/agent.py:3830),
  [question scheduling invocation](../../implementations/mixed_adaptive/agent.py:4851),
  [recovery reserve](../../implementations/mixed_adaptive/agent.py:2606),
  [actual search-mode routing](../../implementations/mixed_adaptive/agent.py:2637).
- [X1 broad transaction instruction](../../implementations/mixed_adaptive/alternate.py:316),
  [provisional labels](../../implementations/mixed_adaptive/alternate.py:470),
  [reserve](../../implementations/mixed_adaptive/alternate.py:944),
  [action safety](../../implementations/mixed_adaptive/alternate.py:1102),
  [snapshot](../../implementations/mixed_adaptive/alternate.py:2280),
  [actual transaction loop](../../implementations/mixed_adaptive/alternate.py:2288).

These are current source paths; source/artifact equality and exact hashes were
checked in the current review record and reconfirmed by the fresh probes.

## Fresh discriminating evidence

[Probe source](mixed/probe.py), [final results](mixed/probe-v2.json),
[stderr](mixed/probe-v2.err). The earlier run [probe.json](mixed/probe.json)
contains the same eight episode fixtures before adding the separate direct
profile control. It is not eight additional independent cases. All current
candidate hashes match the eighth delivery and ninth review:

| Target | UTF-8 bytes | SHA-256 |
|---|---:|---|
| X0 | 473651 | `d8b0b15975dbbe3f91432a6036a2ff5f63a258ec85d1c02b964cfe10498b16f5` |
| X1 | 194229 | `0d9982ccccd3dbaaf6dc3848366b068cc87f5915b0082d557932f846a5981c72` |

All eight actual `run_episode`/`agent_main`-equivalent runtime executions finish
the correct order, retain nonthinking controls and fit their supplied step
budgets. The probe calls `run_episode` directly to retain telemetry; the
separate parity suite below calls actual `agent_main`.

| Synthetic fixture | X0 steps / inference requests | X1 steps / inference requests | Outcome |
|---|---:|---:|---|
| Ordinary cart | 8 / 9 | 8 / 8 | Both buy `a` |
| Insertion stockout | 10 / 11 | 10 / 10 | Both remove failed line and buy `b` |
| Postapproval stockout | 13 / 14 | 13 / 13 | Both obtain replacement and fresh permission, buy `b` |
| Coupled shared SKU / seller / voucher | 17 / 18 | 17 / 17 | Both buy the two required `c` lines |

The fixture chooses the tool proposal for both protocols. Consequently the
equal step counts do **not** show equally good live strategy, and X1's one
fewer inference request does **not** establish lower billed cost or score
superiority. They demonstrate an architectural overhead difference in these
specific scripted paths. Both receive the same store and task; the adapter
translates the compiler protocol. These tests are primarily common-contract
checks, not a contest between independently selected question/search policies.

The unchanged exact-artifact [parity suite](../../tests/test_mixed_candidate_parity.py)
also passed **24 tests in 3.34 seconds**; raw [stdout](mixed/parity.out) and
[stderr](mixed/parity.err) are retained. The suite deliberately shares scripted
choices, recovery conditions and outcomes, so it cannot certify specialization.

### Confirmed X1 profile freshness gap

A separate direct runtime control opens a listing with observed `surface=A`,
installs the provisional label `observed_A` supported by that exact field, then
delivers a fresh detail observation `surface=B`.

- X0 invalidates the old label, exposes `unknown`, and requests two reprofile
  samples. Its stored evidence and latest field remain consistent.
- X1 continues exposing `observed_A` under latest source `s2`, while its saved
  label evidence still says `surface=A` and latest listing says `surface=B`.
  `profile_labels` is only assigned during proposal installation; its saved
  evidence is not checked by the later snapshot. The model receives current
  raw attributes too, but that does not make the stale label fresh.

The synthetic label deliberately names the observed A evidence. This does not
prove that a real product-domain label must become semantically false whenever
any field changes: a product can retain its domain after an attribute change.
What is demonstrated is that X1 carries the old label forward without checking
whether its **saved supporting evidence** still matches, and presents the latest
listing source without exposing the old label witness. A new model-supplied
profile can explicitly replace that label, so X1 has a revision mechanism;
the missing part is evidence-aware invalidation/revalidation and an explicit
confidence/mixed/unknown aggregate/resampling record. It is an advisory-profile
freshness gap, not an unsafe purchase demonstration. X1 still applies independent
eligibility/approval gates. Repair this within its own transaction design; do
not copy X0's engine or add product-specific label mappings.

## Proposed distinct mixed niches and concrete acceptance gates

The two candidates should retain a common safe behavior floor while allocating
optional effort differently. These are **proposed next policies**, not features
already implemented or performance claims.

| Candidate | Proposed competition niche | Concrete policy and acceptance criterion |
|---|---|---|
| X0 | Change-dense, coupled basket and procedural recovery | Prioritize the affected dependency chain: reconcile → remove/reselect → current quote → fresh required approval → SKU refresh → commit. Reuse unchanged source interpretations and unaffected proofs instead of unconditionally doing a whole planner refresh. Under identical genuine cart/price/stock/request changes and strict step/message budgets, preserve every hard condition and demonstrate fewer redundant inference/read actions or higher correct completion than its unchanged checkpoint. Include multiple items, shared SKU/seller/voucher and accepted/unknown effects. |
| X1 | Dialogue-dense, hidden-preference discovery under small question budgets | Add a provisional, evidence-revisable observed-store profile and a compact branch-impact question ledger. Spend optional questions on an observed field whose possible answers change the live candidate branch or stated objective; preserve mandatory approval separately and combine propositions only when actual fixed wording permits. Keep one-effect transaction dispatch. Under matched sparse/heterogeneous stores, hidden-preference answers, decoys and 1/2/3-message limits, demonstrate more correctly resolved relevant hidden fields and correct task completion per allowed question than its unchanged checkpoint. Never infer the hidden answer from item keywords. |

For X0, unconditional five-product sampling, two-step planner cadence or generic
optional questions must lose to actual dependency reserves. For X1, an ordinary
explicit request with no unresolved branch must not trigger obligatory hidden
questions merely to appear different. Both should follow the actual request
and observations; do not route by race ID, competition calendar or evaluator.

For each niche compare both mixed candidates, the frozen completed checkpoint
and relevant specialist controls on the same fixtures, query/tool contracts,
question/step limits and declared objective. Report safe completion, exact
objective value where provable, hidden-field resolution, recovery completion,
messages, reads, actual inference requests, reported cost with unknown receipts
kept unknown, and latency when measured. Source/structure metrics are separate.
Require correctness preservation on common controls, a declared measured gain
in the target stratum, and an explicit resource/coverage trade-off record.
An average across easy generic cases must not hide a target-stratum regression.

The already confirmed [round-nine limits](../wesley-six-candidate-r9-assessment/mixed.md)
remain: unresolved money relations safely block without bounded clarification,
some natural approvals never reach the right meaning question, some meaning
answers fail to clear only the registered role, and X1 misreads a genuinely
owned property complement. Those block a claim of dominant dialogue performance.
They should be fixed once within each independent controller while adding
niche-specific scheduling and evaluating its benefit. Do not hide them by
reporting only safety success or by waiving source ownership or consent.

Model/provider roles, approved pins, explicit supported thinking-OFF controls,
actual two-dispatch Sonnet cap and unknown-billing suppression remain unchanged.
No additional model calls or reasoning mode should be the default remedy.
Both files remain strictly below 900000 UTF-8 bytes; future size growth must be
measured separately from actual strategic value.

## Reproduction

From `private/oro`, with no network or paid inference:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps python3 notes/six-candidate-specialization-audit/mixed/probe.py
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/tmp/oro-private-test-deps ORO_PARITY_ARTIFACTS=1 python3 -m pytest -q -p no:cacheprovider tests/test_mixed_candidate_parity.py
```

The probe prints only to stdout; save any rerun under a new destination so the
recorded outputs remain unchanged. No live race/practice score, natural-model
extraction quality, billed savings or server acceptance is established.
