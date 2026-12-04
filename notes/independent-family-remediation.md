# Independent specialist miners: implementation and validation

Date: December 3, 2026. This implements the
[round-three decisions](wesley-round3-decisions.md) for the single and multi
families. It does not promote a development baseline or deploy a miner.

Historical record: the sizes, hashes and results below describe the December 3
delivery. The [round-four remediation record](round4-remediation.md) supersedes
its active-version status. Its original mixed control is now preserved under
`miners/03_mixed_adaptive/controls/preserved_round3/`; the active mixed path is a
separately versioned candidate. Current source links may contain later repairs.

## Result and identities

The two replacements preserve the intended behavioral obligations through
independent execution designs. They do not import or embed the old universal
planner, `LivePlan`, `StrategyEngine` or `DecisionEvidence`.

| Family | Implementation | Source and submitted artifact |
| --- | --- | --- |
| Single precision | `single_precision.verification_fsm.v2` | [Standalone source](../implementations/single_precision/agent.py), [generated submission](../miners/01_single_precision/agent.py) |
| Multi optimizer | `multi_optimizer.constraint_table.v2` | [Standalone source](../implementations/multi_optimizer/agent.py), [generated submission](../miners/02_multi_optimizer/agent.py) |
| Mixed adaptive | `mixed_adaptive.preserved_round3` | [Unchanged control](../miners/03_mixed_adaptive/controls/preserved_round3/agent.py) |

The source and generated artifact of each replacement are byte-identical.
[The registry](../miners/registry.json) records their exact current SHA-256,
byte count, implementation identity, approved model contract and unchanged v1
development identity. [The control manifest](../miners/refactor-control.json)
binds mixed's artifact, child registry and README to Git commit
`9fff25e0219c7db1ff44e797fbb75566fc32046c`. Its artifact remains 272,012 bytes,
SHA-256 `71e26ed46429e72c15c760314adb71fcd1c7466208fa5a94daa3edc67abd4394`.
The final single artifact is **119,033 bytes** (780,967 bytes below the ceiling),
SHA-256 `d4c6b2e66f922a80a68a66a89c6039067e6c19d868ad89083d1c203ed528e4be`.
The final multi artifact is **116,147 bytes** (783,853 bytes below the ceiling),
SHA-256 `787bf830b87d9d5567b54cfbe87a00073b32c0a3a75e71ff6f3f44299210dcdf`.
All three `baselines/v1/agent.py` files and `miners/baselines.json` retain their
original bytes. Winner archives and the public checkout are unchanged.

## Architectural changes

**Single precision** uses `VerificationFSM`: compile, discover, sample,
verify, resolve, quote, approve and commit. Per-item checklists retain every
hard predicate's pass/fail/unknown result. The FSM selects executable actions;
models provide scoped request, observation, relation or reply extraction.
An incumbent comparator and bounded joint combinations retain optimization
and multiple-item obligations instead of assuming every input has one field.

**Multi optimizer** uses `CandidateTable` and `OptimizerEpisode`. A typed
initial contract builds per-item candidate domains and independent evidence
columns. Objective-specific competitive pruning precedes expensive membership
questions. Recursive joint basket search prunes established stock, seller and
supported price-only budget failures. A 4,096 search bound cannot become an
optimality or infeasibility proof when it truncates the search.

Both derive tool names, argument paths, field names, units and priorities from
the actual input. There is no fixed product/property/unit mapping, winner-code
execution, calendar strategy switch, encoded source, runtime decompression,
`exec`, or size padding. The separate
[single](../implementations/single_precision/README.md) and
[multi](../implementations/multi_optimizer/README.md) contracts describe their
distinct state, extraction protocols and scheduling.

## Behavioral checks and review repairs

| Obligation | Implemented behavior and checked boundaries |
| --- | --- |
| Initial store assessment | Open a budgeted few products; retain observed category/field evidence, confidence and unknown/mixed state. Actual observations change inspection and question priority. IDs and seller names do not establish a product domain or shopper requirement. |
| Hard requirements | Check all hard predicates independently; preserve proven failure beside missing evidence. Quantity, current stock, literal money unit, negative conditions and aggregate shared-SKU allocation remain gates. |
| Membership and meaning | Bind interpreted kind/value evidence to the exact opened source and request pair. A field-binding proposal requires fresh proposition-specific confirmation; matching values alone cannot replace field identity. |
| Hidden requirements | Use exact observed distinguishing fields, with or without an initial hint. Partial answers and no-preference stay field-scoped and preserve earlier hard conditions. Optional questions reserve required messages and ending steps. |
| Ordinary replies | Recognize a narrow unambiguous yes/no fast path; interpret other replies against the exact question. Preserve compound reply wrappers, conditions, contradictions and additional changes. A property answer is not purchase consent. |
| Revisions | Apply supported fresh budget, quantity and predicate changes with source provenance. Invalidate affected cost/ranking/approval. Ambiguous changes get a bounded old/new confirmation; unsupported changes stay pending. |
| Opening authority | Confirm or reject material opening claims separately. Catalog metadata and tool-read output do not automatically become shopper instructions. |
| Competitive alternatives | Do not demand membership of proven non-improving rivals before purchasing a supported optimum. Better alternatives, relevant ties, unknown competitive cost and frontier obligations remain relevant. Pruning never proves no-fit. |
| Scope and ranking | Keep coverage item-scoped. Require an actual enumeration guarantee and reconcile returned scope/count/continuation. BM25 or top-k search is not complete inventory. Do not invent an ordering between different items' objectives to resolve a coupled tradeoff. |
| Joint baskets | Check all item quantities, seller coupling, shared stock and exact Decimal costs together. Keep lexicographic objectives, Pareto-member selection, payable-total objectives and full-frontier output distinct. |
| Final cost | Bind actual quoted lines/SKUs/quantities and literal unit. Reject incomplete, mismatched, negative or unresolved declared charges and unexplained reductions below supported discounted listed cost. No invented fee or percentage headroom. |
| Discount terms | Preserve fixed/fraction/percent semantics, threshold strictness, cap, eligible subset, seller coupling and must-apply. Invalid terms cannot silently become an authorized discount. |
| Actual cart | For contracts requiring a cart, perform actual cart operations/readback and check current lines/total. Refresh relevant selected offers and cost before commitment; invalidate dependent approval after changes. |
| Procedure authority | Bind duties to actual tools and exact arguments, including fixed message text and dependency order. Require fresh responses, correct environment binding/step and repeatable approval of the current selection. Terminal/cart effects cannot bypass gates through a different model-proposed role. |
| Environment delivery | Retry uncertain delivery with the identical action envelope and step. Reject stale steps, mismatched episode bindings and error envelopes even if plausible data accompanies them. |

## Model, billing and request limits

| Round-three finding | Delivery decision |
| --- | --- |
| M1 | Miner-owned pin implemented; reference model selection no longer aborts the replacements. The optional sandbox forwarding limit remains explicit. |
| M2 | Keep the supported-provider rejection and metadata-only diagnostic. |
| M3 | Distinguish rejected requests, successful missing receipts and uncertain dispatch; preserve reported cost and actual attempt counts. |
| M4 | Scope generic status-only rejection to the request shape; retain model/account-wide quarantine only with explicit matching scope evidence, wrong served models or observed thinking. |
| M5 | Replace the universal planner with scoped extraction and deterministic execution. Real model quality, finish rate and latency remain unmeasured. |
| M6 | Check conservative estimated prompt size, actual requested output reserve, margin and selected-model context separately from absolute byte/time/call caps. Do not silently truncate indispensable evidence. |
| M7 | Record compiled-content hashes and per-call metadata. Scripted repeats do not measure real model variance; no unsupported seed is sent. |

OpenRouter is the sole supported provider. Roles remain exactly
`anthropic/claude-haiku-5.5`, `anthropic/claude-sonnet-5` and
`openai/gpt-6-luna`, with explicit model-specific thinking-OFF controls on
every request/retry. Unsupported provider/model configuration stops before
inference. Served-model mismatch, returned reasoning, provider errors,
refusals and truncated content cannot supply accepted extraction data.

The replacements ignore the reference agent's `SANDBOX_MODEL` for model
selection. `ORO_MINER_MODEL_PIN` is the optional approved-only strict pin.
Default role routing works without that variable; the upstream sandbox does
not automatically forward a new miner-owned pin, so a host export alone is
not proof of a pinned validator run. Mixed's older configuration defect is
preserved and is not reported as repaired by these replacements.

Successful missing receipts, explicit rejection and indeterminate dispatched
failures have separate accounting. Every valid reported cost is retained,
including error receipts. Missing cost is never reported as zero. Each Sonnet
HTTP attempt consumes the two-attempt allowance; unknown successful cost or
dispatch uncertainty conservatively suppresses escalation. Request-shape
incompatibility does not disable unrelated extraction shapes. Wrong served
models and observed reasoning retain model-wide quarantine.

Both replacements cap inference at 80 attempts and 270 seconds per episode,
with at most two attempts per operation and two specialist HTTP attempts.
Single's request ceiling is 360,000 bytes; multi's is 500,000 bytes, with
model/output budgeting checked separately. No bound implies model accuracy or
cheap execution. Bounded metadata telemetry retains actual token/cost/timing
fields, explicit unknowns and content hashes without logging shopper text.

## Packaging and preservation

`python3 prepare_miners.py` builds only the two independent implementations.
`--families single_precision` and `--families multi_optimizer` permit selected
rebuilds. Every build checks all frozen development bases and the committed
mixed control before preparing outputs. It preflights every selected source
before writing and rejects a stale unselected source/provenance record.
Explicit rebuilding of mixed is refused.

The strict source ceiling remains **less than 900,000 UTF-8 bytes**. Generated
artifacts are readable standalone Python. The delivery verifier records
implementation-source hashes and normalized AST hashes, with only
`BUILD_FAMILY` normalized. Distinct local structures establish that the former
one-engine/three-flags packaging is gone; they do not reproduce the server's
detector or guarantee multi-hotkey acceptance. No hotkey was registered or
submitted during this work.

## Validation and performance boundary

The [external entrypoint evidence](validation/independent-families-2026-12-03/README.md)
records scripted inference, ordinary dynamic tool schemas, model-call counts,
environment steps, finish outcomes and exact tested artifact hashes. The
fixtures share behavior specifications while adapting only each independent
typed extraction protocol. They exercise actual `agent_main` paths, rather
than merely calling replacement helper functions.

The full private suite also retains the legacy engine's regression coverage,
the preserved mixed entrypoint control, independent algorithm tests, source
preflight and isolated build/preservation tests. Legacy tests coupled to
`LivePlan` now exercise the preserved mixed implementation; replacement
behavior is checked through its own tests and the external contract suite.
Historical validation JSON is preserved under
`validation/independent-pre-update-2026-12-03/`.

The final generated-artifact full suite passed **1,070 tests in 26.69 seconds**.
It includes **211 external entrypoint contracts**, **54 single implementation
tests**, **60 multi implementation tests**, selected-build preservation checks
and the retained legacy regressions. The 211 contracts are part of the full
count, not additional tests. A separately recorded entrypoint run passed the
same 211 cases. Limited paired controls compare pre-refactor own-family
behavior with each replacement on one purchase and one stock failure; these
are four paired checks, not a race-performance benchmark.
In that out-of-stock trace, both the previous control and single stop
unfinished; multi explicitly declines. Equal purchase/non-purchase outcomes
must not be mistaken for equal completion behavior or equal scoring.

Final counts and source identities are recorded in
[offline-validation.json](offline-validation.json) and
[strategy-delivery-validation.json](strategy-delivery-validation.json).
The [raw full-suite report](validation/independent-delivery-2026-12-03/full-suite.xml)
and [selected rebuild preservation record](validation/independent-delivery-2026-12-03/rebuild-preservation.json)
retain reproducible evidence. Both selected rebuilds reproduce all current
miner files byte-for-byte, including the unselected family's files and the
mixed control.
The archive and research validators check preserved winner bytes and evidence
joins without executing those sources.

These are synthetic offline checks. The extraction model still must correctly
interpret unseen shopper language and tool schemas; a cited substring does
not mathematically certify its meaning. No paid inference, real provider
experiment, practice world or race evaluation was run. There was no measured
original race baseline against which to establish equal score, latency, cost
or completion rate. Local traces may use more inference calls for one family;
smaller source is not proof of cheaper inference. Functional preservation in
the tested matrix must not be described as measured performance equivalence.

Unsupported contracts, indispensable evidence beyond request/search limits,
incomplete inventory and unresolved revisions remain unresolved. Arbitrary
dynamic voucher, seller-policy, objective or money-unit changes are not
silently guessed. Full-frontier delivery requires an actual supported output
interface; buying one member does not satisfy it. No local check guarantees
an external price will remain unchanged after the final observation. Mixed
retains its documented M1/M3/M4 and round-two limitations until a separate
versioned repair.
