# Claims-informed follow-on plan for the six ORO candidates

Status: proposed follow-on work, deferred to the post-submission stage at the
user's instruction. Anthony completes the current R17 build and acceptance for
the approaching submission cutoff. Kevin, Wesley and Anthony review that
delivery. If no material issue remains, the user submits one reviewed R17 file
for qualifying. The Claims-informed implementation starts after this first
R17 submission is accepted and its version UUID is recorded. Keep the final
R17 source commit and six generated SHA-256 values as the controls. Use the
actual R17 sizes, fixes and outcome deltas to scope the follow-on work. Use a
fresh implementation identity for each changed accepted artifact.
[Current R17 plan](six-candidate-r17-update-plan.md) · [Operator workflow](submission-review-workflow.md)

The objective is to complete more supported shopping tasks with the existing
six specialized controllers. Introduce a change only where the final R17
baseline has a reproduced completion, effort or proof-acquisition gap. Share
acceptance scenarios and evidence definitions across engines. Implement the
decisions within each existing controller and preserve the original filenames.

## Evidence and transfer decisions

The released Claims v1 artifact is version
`06b12b77-d7aa-7c42-8000-2aeac2977882`, 774136 bytes, SHA-256
`7d5364268d2e65347193226576e51aae17d9ba9bfc5e6d948787706441d92a71`.
It scored 27/30 on each of two qualifying runs on the same public task roster as
the three earlier primary submissions. Suite 160 race 46 records Overall rank
1 and 0.2807, with a single-race score of 0.2945, tied raw rank 3. All 180 released
race observations reached an ending. There were 53 correct outcomes, 87 labelled
procedure failures, 28 request failures and 12 non-optimal choices. All 87
procedure failures ended in an order. The public feedback gives one category
per observation and leaves the exact failed grading clause private.
[Supplemental winner evidence](../winners/research/claims-suite160-race46/evidence.json) · [Official result](https://api.oroagents.com/v1/public/races/38f18d18-27ad-4b48-94a1-92a052141b8f)

| Observed strength | Adopt into our design | Keep outside the implementation scope |
|---|---|---|
| Claims binds result shape after real search responses and uses the returned token with the same search. | Learn missing bindings from actual records and the supplied contract. Let grounded, bounded reads inform the next safe action. | Inferring an authoritative cursor from a similar name, choosing the first of several incompatible interpretations, or caching an empty result as permanent proof. |
| It uses observations to adjust query length and advances cheaper unread rows into some existing comparisons. | Reorder already permitted searches and reads by evidence value, and use spare declared comparison capacity for one relevant contender. | Treating observed counts, ID order, top-k or a cheap display price as an exhaustive catalogue or a lower bound on fees and final payable. |
| Its interviewer uses observed fields and adjusts to actual shopper pacing. | Use unambiguous product, variant and option evidence to prioritize a decisive question, while keeping substantive reply clauses separate. | Title-only property invention, a list of likely hidden needs, dropping a requirement on an ambiguous reply, or grouping optional discovery with required approval. |
| It can use the last few steps to complete a feasible basket, and spends observable resources differently by task. | Reserve a legal finish early. Reuse scoped unchanged read evidence. Use the candidate's existing transaction controller when current proof is complete. | Buying a best-known cart after the required proof or consent expires, defaulting an unclear answer to yes, assuming units, or copying Claims' model routing, thinking settings, cost constants or runtime. |

The work uses independently written logic based on public behavior and our
existing native algorithms. Preserve Claims' released bytes as static research
material. Review preparation may read its source and released results without
importing or executing it. No Claims source, prompt, task identifier, grader
rule or store-key table belongs in a generated miner.
[Released Claims source](../winners/research/claims-suite160-race46/agent.py) · [ORO code requirements](https://oroagents.com/docs/miners/code-requirements)

## A. Learn only the missing observation and search bindings

1. Establish the baseline with the final R17 acceptance tests. R17 already
   targets partial-plan readonly progress, effect and prerequisite validation,
   schema/row binding, explicit continuation, separate coverage proof, and
   feasible traversal. Mark each accepted behavior `retained`. Add only the
   incremental observations below. A missing R17 prerequisite remains an R17
   defect until it has a specific repair and acceptance witness.
2. Reuse the first useful results, generally two or three relevant records when
   already available. Record exact response path, owner, record/schema type,
   item or SKU as applicable, query/filter, revision and uncertainty. Distinguish
   a single conclusive structural record from a single ambiguous row. Keep the
   option to learn after an empty or ambiguous first page. Cache weak or failed
   binding by scope and revision. Reconsider it only after relevant new evidence.
3. If R17 still needs an extra binding interpretation, reuse an existing bounded
   interpretation opportunity with the actual field paths and schemas. Accept a
   proposal only after validating exact types, ownership and effect. Preserve
   scope when forwarding a declared continuation unchanged. With two plausible
   token fields, unowned arguments, an unknown call effect or an unmet before-read
   duty, keep the affected action blocked. A newly identified field by itself
   conveys neither its unit nor its continuation authority.
4. Refine the per-item store profile from observed fields/sparsity, variants,
   duplicate facts, page sizes, actual result overlap and supported search
   capabilities. Compare query behavior only among actual compatible responses
   with one deliberate change and equivalent filters/revision. Existing reads can
   provide the comparison. A deliberate optional probe is permitted only with
   known read effects, all prior duties met and enough reserve for the legal
   ending. Start with at most one optional probe per episode across tasks, and
   measure whether it replaces more work than it costs. Preserve mixed and unknown
   profiles. The profile prioritizes actions and candidate reads.
5. Keep page traversal and coverage as separate facts. Continue searching for a
   normal eligible candidate if continuation is valid; make a global cheapest,
   frontier or no-fit claim only with the relevant scoped certificate. Use a
   remaining-page upper/lower estimate only with the actual count/cap semantics.
   If a narrow scope or declared lower bound can settle the request, use it
   within its proof. If proof is unavailable within reserves, retain uncertainty.

Required new cases where R17 evidence shows a gap: renamed and reordered nested
or flat results, empty-then-nonempty, sparse one-row first read, two cursor
candidates, query-scoped reused values, stale tokens, count drift, actual opaque
and page-number contracts, and close-to-limit discovery. Include declared
exhaustive and non-exhaustive twins with equal apparent counts and a relevant
second-page candidate. Check the first **legal** action, actual page calls and
terminal result independently. Add strong, weak and contradictory search-mode
observations and a matched no-probe case.

## B. Read a better candidate with existing work

When a legal comparison or grouped detail action is already scheduled, use a
spare place for at most one unopened candidate if it answers the same native
proof need. Derive capacity and batch semantics from the supplied contract.
The extra row must belong to the same requested item and relevant scope, and
known exclusion, stock and ownership evidence remain binding. Preserve selected
offers, mandatory references, preferred tiers and relation witnesses already
assigned to the call. If no safe place exists, use the existing single-read or
no-read path. Validate the returned records before releasing any condition.

A lower price is a useful priority only on a comparable proven unit and price
basis. A display price can guide inspection when its meaning is understood. It
cannot stand in for the final payable including fees or become a global lower
bound without authority. For joint baskets prioritize uncertainty that could
change the correct combination. Preserve compatible choices, quantities and
shared availability. A typed compare effect that can mutate or purchase remains
ineligible for this read path.

Acceptance includes a useful cheaper second candidate in an existing compare,
a higher-fee apparent bargain, an unknown currency, wrong variant or item,
limited comparison capacity, and a reference or preferred rival that cannot
be displaced. Require an actual saved read or evidenced improvement in valid
completion in the target cohort, with no increase in invalid ordering. A
candidate can leave this package out when its native path shows no net benefit.

## C. Use the shopper evidence and preserve a proven ending

1. Use observed item/SKU property variation and the exact still-open decision
   to prioritize questions. For an actual instruction about pacing, keep the
   shopper's requested grouping or split and count each real message. Group
   only compatible questions permitted by the contract and reply schema, with
   independently owned answers. An optional question must leave enough budget
   for mandatory clarifications, consent and the ending. A genuine mandatory
   requirement remains due regardless of how a model labels it.
2. Tie each separately meaningful reply to the actual question and owner. Keep
   a value next to `any` or `yes` until evidence establishes it or the shopper
   explicitly withdraws it. A preference revision changes the propositions it
   actually owns. A price/stock event or qualifying reply invalidates affected
   facts and consent only at the relevant identity and revision. Unchanged
   evidence can advance freshness when the actual contract permits it.
3. Reserve enough steps/messages for the candidate's native ending before
   optional searching. Cache unchanged reusable read evidence by scope and
   revision. A required live reread, final payable, SKU, quantity, procedure and
   current consent still have to pass the normal gate. Route a fully proved
   candidate through the existing ending without a redundant whole replan.
   When a remaining obligation is unknown, prefer the existing lawful bounded
   stop. Never turn a deadline into permission to buy or proof of absence.

Acceptance includes explicit one-at-a-time pacing, equivalent genuine
indifference, indifference plus a need, return to a previous question, new
requirements and exact withdrawals, the same words as consent to a different
question, and a conflict that repeats before a later independent resolving read.
Include order-prohibited, no-contact and notification-before-ending cases,
complete valid basket at the finishing boundary, wrong amount/qty, true
after-consent change, no available reapproval and legitimate unchanged-read
completion. Test both unnecessary repeated-planner calls and that a real
revision still triggers reevaluation. Measure the actual message and action
trace. A finish with a mandatory procedure missing is a failure.

## Independent implementation in each candidate

| File and existing policy | Narrow addition in the native controller | Distinct behavioral witness |
|---|---|---|
| SINGLE `agent.py`, verification state machine | Feed one newly grounded row/binding into the existing decisive-condition verification and search refinement. Choose a cheaper read when the actual objective makes it decisive and preserve direct verified ending. | A short one-condition proof completes with fewer unneeded reads. Adding an unrelated field or a timing limit does not switch the proof into a general planner. |
| SINGLE `agent_v1.py`, obligation graph | Introduce typed observation evidence as a prerequisite to the actual missing node. Resolve only the prerequisite which releases the required proof, using its current owner and revision. | Two potential paths differ in prerequisite dependencies. The graph settles the shared prerequisite first without redundant reads or early consent. |
| MULTI `agent.py`, constraint table | Apply same-scope discovery and comparator scheduling to the first unresolved constraint or preferred tier. Include relation evidence and observed loss where actually relevant. | A preferred exact model/SKU remains first even when an easier or cheaper alternative is already visible. The observed selected loss activates only the authorized replacement. |
| MULTI `agent_v1.py`, joint basket frontier | Direct a targeted read to an unresolved competitive combination or support domain with exact stock/seller/relation ownership. Respect sound lower bounds and the shared 20,000-work cap. | Individually cheapest components form a wrong basket. The frontier finds the eligible joint choice or retains unknown under exhaustion. |
| MIXED `agent.py`, dialogue and evidence orchestration | Prioritize a question or read where current evidence changes an actual dependency. Apply pacing within this dialogue scheduler and update only affected parts of the plan. | Changed shopper evidence triggers a targeted replan, while unchanged evidence and genuine indifference skip redundant work. A material condition survives a misleading label. |
| MIXED `agent_v1.py`, compact transaction | Feed scoped known current rows into its transaction steps and reserve a short finalization path through its existing safety gate. Check at most four independently verified choices. | A proven short transaction completes without speculative cart changes. A stale price, missing consent or unverified fourth choice still blocks purchase. |

Prefer passing newly proved observations into the existing protected native
methods. A necessary protected-method change needs the exact behavioral reason,
minimal diff and retained-cohort witness. Keep both all-family common correctness
tests and separate native behavior evidence. Confirm differences in reachable
action and evidence scheduling, rather than expecting each candidate to win
every cohort.

## Size, resource use and originality review

Measure the actual input and generated files as strict UTF-8 bytes after each
accepted change and at the committed build. The current R16 byte counts below
are references for planning. Recompute the ledger against final R17 before
making changes. The allocations are starting estimates for **net** growth,
including source and embedded prompts. Reallocate across packages with evidence
when needed. Optional work with the weakest measured value is the first work
to defer. The strict repository release limit is `0 < bytes < 900000` per file.
An 800000-byte planning warning leaves space for later repairs. The official
documentation separately describes its under-1-MB submission limit.
[ORO size rules](https://oroagents.com/docs/miners/code-requirements#pre-submission-checklist)

| Candidate | Verified R16 bytes | R18 initial net growth allocation vs final R17 |
|---|---:|---:|
| S0 | 443226 | 24 KiB |
| S1 | 362651 | 24 KiB |
| M0 | 443669 | 32 KiB |
| M1 | 362522 | 32 KiB |
| X0 | 604719 | 40 KiB |
| X1 | 313133 | 24 KiB |

The size ledger records path, baseline bytes, per-package delta, largest changed
prompt/helper, final bytes, headroom and artifact SHA-256. Prefer a small change
to an existing owning parser or state transition. Consolidate demonstrably
redundant instructions inside one candidate after parity checks. Keep test data,
research notes, recorded opponents and acceptance fixtures out of generated
sources. Retain readable code and useful names. Measure runtime prompt bytes,
calls and elapsed time separately from static file size.

Review originality against the six final files and the known public donor.
Run `candidate_structure.py` on all 15 candidate pairs and compare to R17.
Inspect meaningful new overlaps in reachable functions, control decisions and
long prompt text, including a static comparison to the released Claims source.
Record explicit provenance for the reused **idea**, the existing native entry
point, and the newly authored behavior. A numerical similarity metric is a
diagnostic and has no published acceptance boundary for this use. Reject copied
controllers or prompts, one common engine with six configurations, cosmetic
rewrites, unreachable padding, compression/encoding, and swapping the same
policy across hotkeys. Resolve an overlap by restoring substantively distinct
logic and showing its reachable niche in the trace.
[Official structural and one-strategy rules](https://oroagents.com/docs/miners/code-requirements#no-plagiarism)

Keep OpenRouter, existing approved model roles, non-thinking controls, caps,
pins, deadlines and exhaustion handling. A short binding question, clarification
or mode probe must replace work or fit the current envelope. Use matched resource
records for complete valid runs, including optional vs required messages, read
steps, inference calls by role, request bytes and stalls. Where possible exercise
concurrent run-shaped workloads with shopper charges in the offline harness.
The official current caps of $2 and $5 are per run. Simulated spend is an estimate;
there is no assumed equal episode allocation or platform-wide ledger.
[ORO inference budget](https://oroagents.com/docs/miners/inference-providers)

## Current R17 submission

1. **Finish and review the current build.** Anthony seals the completed R17
   sources, generated files and acceptance evidence. Kevin, Wesley and Anthony
   review those exact bytes. Resolve any material issue before selecting a
   candidate. The submission decision uses the R17 artifacts available for the
   current cutoff. The Claims-informed changes are scheduled beyond that upload.
2. **Select and submit just one for qualifying.** Compare one eligible reviewed
   representative per family on a frozen common cohort with a consistent scorer
   and native checks. Order the evidence by lack of known critical defects,
   correct qualifying-shaped outcomes across ordinary and changed interfaces,
   then reliable starting/finishing, resource margin and diagnostic clarity.
   Use SINGLE as the provisional first family, primary S0 under the existing
   deployment mapping if evidence is close. An independently reviewed alternate
   or another family is preferred if it clearly wins those checks. R16/R17
   offline counts and the prior 0-score spend are context for that decision.
   Preserve the user's `ridge` mapping, SINGLE/hot1, MULTI/hot2, MIXED/hot3,
   unless the user changes it. The user submits the chosen exact reviewed R17
   file. Record file hash, bytes, commit, hotkey, returned UUID, suite/race
   references, reported cutoff and next allowed submission. Verify the current
   official threshold and cooldown at that time.
3. **Wait for qualifying evidence before the other two.** Track the exact UUID
   until required included qualifying runs have completed. Save the aggregate,
   task/action outcomes, reported costs and any exhaustion or environment issue.
   If the score meets the applicable official qualifying threshold and no
   material procedure, safety or resource regression appears, the user submits
   the chosen file from each remaining family using the reviewed R17 build.
   Keep each on its own hotkey. Upload acceptance and `ELIGIBLE` alone do not
   establish a passing score. Pinning, when used, is a separate operator selection.
4. **Hold the other two if the pilot fails or remains inconclusive.** Diagnose
   the blocker from released results for the exact submitted version. Separate
   admission, infrastructure/credentials, compile or observation, unproved
   price/coverage, missed procedure, resource exhaustion and wrong selection.
   Review material repairs and rebuild before another user submission. Preserve
   official cooldowns. A similarity rejection calls for a provenance and
   reachable behavior review of the architecture.

## Post-submission Claims-informed build and review

The recorded first R17 submission opens the follow-on work. Anthony can start
from the sealed R17 control while the first qualifying result is pending. Keep
the remaining R17 candidates bound to their reviewed bytes. When released
feedback arrives, compare it with the proposed work and incorporate relevant
findings before freezing the follow-on artifacts.

1. **Start from Anthony's accepted R17 bytes.** Bind all six, their native
   behaviors, manifests, tests and provenance. Run identical-data controls for
   each proposed addition and retain R17 fixes. Prioritize A and the finishing
   parts of C, then B or extra dialogue work only where matched evidence supports
   them. Use a separate development case for each change and keep the independent
   reviewer corpus unread until final candidate freeze.
2. **Build and verify once the source is stable.** Anthony runs the full source
   gate, commits accepted inputs, builds primaries with `prepare_miners.py`, then
   builds all six with `prepare_six_miners.py --source-commit <primary-build>`.
   Run the artifact-mode full suite, `prepare_six_miners.py --check`,
   `verify_strategy_delivery.py`, `candidate_structure.py` and `review_history.py`
   with new output paths where applicable. Keep old evidence and frozen tests.
   Replay both current and control native entrypoints in isolated copied trees.
   Verify scenario IDs, inputs, event reachability and actual tool effects. Scan
   changed and unchanged current results for unsupported dispatch, wrong order,
   unproved decline or skipped required procedure. Resolve or repair important
   losses of previously correct behavior. Keep the unchanged 36-cell matrix and
   the native tests as separate evidence. Seal exact UTF-8 bytes and SHA-256.
3. **Kevin, Wesley and Anthony review the same six frozen artifacts.** Kevin
   focuses on output/role and adversarial behavior, Wesley on source/reply and
   native specialty preservation, Anthony on end-to-end, resource and build
   fidelity. Each reviews the target release as well as that focus. Record
   independent findings and explicit adjudications. A material correctness,
   resource, originality or build issue blocks the affected release. Repairs
   require new build evidence and review of the affected bytes. The user decides
   whether and when to submit a follow-on artifact in its own release.

[Lifecycle and threshold](https://oroagents.com/docs/miners/evaluation-lifecycle) · [Submission and cooldown](https://oroagents.com/docs/miners/submitting) · [Monitoring](https://oroagents.com/docs/miners/monitoring)
