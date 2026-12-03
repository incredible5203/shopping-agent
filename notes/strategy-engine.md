# Deterministic strategy engine and winner provenance

`../strategy_engine.py` implements the shared evidence, requirement, ranking,
basket, procedure and review-cache invariants used by the submission variants.
It is a readable independent implementation of reviewed algorithmic ideas,
not a pasted winner, an import of winner code, or a claim of equivalent scores.
The immutable winner sources and their exact SHA-256 values remain in
`../winners/agents/*/metadata.json`; the additional raw leader Destroyer is
preserved separately in `../winners/research/raw-leaders/` and the
[raw-leader source manifest](../winners/research/raw-leader-source-manifest.json).
The [development baseline registry](../miners/baselines.json) pins the three
unchanged frozen v1 artifacts. The [packaging registry](../miners/registry.json)
supplies the current experimental candidates' parent identities, historical
donors, feature sources, hashes and byte counts. Historical source relevance
remains a hypothesis until evaluated under the same authorized task distribution.
Shared code now includes `profile_support.py`, `strategy_engine.py`,
`clarification.py` and `mining_runtime.py`; none imports an archived competitor.

## Selected artifact associations

| Artifact family | Selected source provenance | Reviewed mechanism reflected in the independent design |
| --- | --- | --- |
| [single_precision](../miners/01_single_precision/agent.py) | [C.RONALDO v1](../winners/agents/06ab8109-0710-7746-8000-ecd14be745d1/metadata.json) + [hioro v4](../winners/agents/06aa2d6f-df02-7958-8000-680be7bc9809/metadata.json) | Observation-based retrieval expansion and property/variant verification; verification precedes optional exploration. |
| [multi_optimizer](../miners/02_multi_optimizer/agent.py) | [Destroyer v1](../winners/research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/metadata.json) + C.RONALDO v1 | Separate feasibility, ordered ranking and supporting evidence; preserve candidate coverage rather than relax hard constraints. |
| [mixed_adaptive](../miners/03_mixed_adaptive/agent.py) | [REIGN v2](../winners/agents/06b105ae-7172-74b7-8000-55560959112a/metadata.json) + [Ken v8](../winners/agents/06b09b00-4a6a-7ea4-8000-24cdb7213321/metadata.json) | Revisit changing evidence and question priorities while preserving requirements, process dependencies and finishing reserves. |

These are historical source-review associations, not the current development
starting points, literal forks or measured performance descendants. Updates
derive from each family's designated v1 and do not rewrite or automatically
promote it. The detailed table below also lists
auxiliary sources reviewed for common invariants; those entries do not add
selected baselines to the registry or prove that every source-specific routine
was implemented. In particular, proposed cross-family additions in the
[candidate audit](../winners/notes/baseline-candidates-ko.md) remain proposals
unless implemented and separately validated.

Destroyer's released family results support its historical candidacy: suite
144 race 10 has effective mean 1.0 in constraint satisfaction, ranking,
justification and recovery. Those results belong to that source and old task
contract. Ken's three official winner events in races 39–41 use the same v8
source, whose daily raw ranks were 5, 30 and 99; weighted winner status is not
daily raw supremacy. The [family evidence](../winners/research/family-performance.json)
and [Ken audit](../winners/notes/ken-lineage-ko.md) preserve those distinctions.
The new artifacts have no measured practice or race score in the registry.

The additional [child v4 audit](../winners/notes/child-hidden-needs-ko.md)
supports an independent experimental clarification module. Its race-33 raw
lead and released questions do not establish superiority on tasks with hidden
needs: the necessary labels and denominator are unavailable. Its unvalidated
31-feature coefficients and unrelated request/quantity assumptions are not
transferred. [Requirements and consolidation](competition-requirements-and-variants-ko.md)
retain three families and propose zero extra miners; shared additions are
candidate updates rather than new family directories.

## Source ideas and deliberate changes

| Source evidence | Portable idea retained | Reimplementation and correction |
| --- | --- | --- |
| C.RONALDO, version `06ab8109-0710-7746-8000-ecd14be745d1`, [first_look:1038](../winners/agents/06ab8109-0710-7746-8000-ecd14be745d1/agent.py#L1038), [shortlist:1161](../winners/agents/06ab8109-0710-7746-8000-ecd14be745d1/agent.py#L1161), [feedback_queries:1254](../winners/agents/06ab8109-0710-7746-8000-ecd14be745d1/agent.py#L1254) | Expand queries with observed product vocabulary and retain relevant candidate coverage | Retrieval is adapter-supplied work, and ranking never treats a good sampled item as global coverage. Exact phrase, category scope and search behavior come from the live request and observations; fixed legacy endpoints and title-only completeness assumptions are not transferred. |
| hioro, version `06aa2d6f-df02-7958-8000-680be7bc9809`, [property reading:764](../winners/agents/06aa2d6f-df02-7958-8000-680be7bc9809/agent.py#L764), [variant value:800](../winners/agents/06aa2d6f-df02-7958-8000-680be7bc9809/agent.py#L800), [assessment:900](../winners/agents/06aa2d6f-df02-7958-8000-680be7bc9809/agent.py#L900) | Check the requested property and selected variant against live price/stock evidence | `Constraint` and `evaluate` preserve hard feasibility with pass/fail/unknown. The original property/unit tables and requirement-relaxation heuristics are not copied; runtime bindings supply exact fields and units. |
| Destroyer, version `06abd4ae-ccb0-7c12-8000-e2827802cc51`, [read_spec:459](../winners/research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/agent.py#L459), [axis_value:1395](../winners/research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/agent.py#L1395), [ranked:1417](../winners/research/raw-leaders/06abd4ae-ccb0-7c12-8000-e2827802cc51/agent.py#L1417) | Separate property evidence from lexicographic objective ordering | `evaluate` establishes feasibility before `rank` compares request-supplied criteria. Unknown evidence remains unresolved. Fixed colour exclusions, PHP price cutoffs, unconditional replacement/order behavior and unstated price tie-breaks are not transferred. |
| Ken, version `06b09b00-4a6a-7ea4-8000-24cdb7213321`, `needs_now:4181` and `KmAsk.key_verdict:10392` | Item-scoped requirements; verify under the actual property rather than generic title overlap | `Constraint` binds an observed field and selected SKU; `evaluate` uses pass/fail/unknown. Missing, ambiguous and mismatched units stay unresolved. No fixed product, property or unit tables are transferred. |
| Ken, `KmAsk.price_fits:10464`, `Cairn.held_units:4233` | Quantity-aware affordability and item-specific shopping | `assess_cart` computes exact Decimal totals, requires explicit stock evidence, checks item quantities and scopes, and never bypasses budget because prices appear on a different scale. Unit conversions must be supplied by the actual world adapter. |
| REIGN, version `06b105ae-7172-74b7-8000-55560959112a`, active cart reviewer around `9867` | Review a cart against current requirements and competing options | Review keys include quantities, requirement revision, procedure revision and evidence revisions. `cache_review` accepts only typed `True`; a missing response or missing `ok` cannot become a pass. Review caching does not replace deterministic cart validation. |
| REIGN, reference-chain and changing-world behavior described in the [manual audit](../winners/notes/2026-12-03-REIGN.md) | Resolve constraints against another observed product, and reconsider after events | A constraint can bind a particular reference product/SKU and reference field. Reference updates invalidate derived approval state; stale reference facts cannot prove compatibility. |
| cartwright, version `06aa9788-055e-7f2a-8000-4f790eec8886`, `_order_args:463`, `_fallback_order:519` and `run:575` | Finish with a verified candidate under remaining budgets | The library exposes one assessment and procedure gate for every normal, deadline and repair path. An optional schema argument does not erase a shopper procedure. Integration must call the same gates on all terminal paths. |
| giyu, version `06aaad47-43f6-7bc0-8000-f1d3c5659719`, `run:667` | Stop checkout on observed stock failure | Stock remains false through every repeated evaluation until newer positive evidence arrives; there is no one-warning exception. |
| Legacy share/first/sharp, detailed [case studies](../winners/notes/historical-case-studies.md) | Distinguish item feasibility, seller joins and voucher/basket reasoning | Runtime `VoucherRule` and explicit seller/quantity checks are separate from item relevance. Fractional bounds and totals are not truncated, and a failed common-shop requirement cannot become independent cross-seller purchases. Legacy endpoints are not reused in current worlds. |
| child v4, version `06b04862-d027-72e3-8000-e940138627b3`, [question audit](../winners/notes/child-hidden-needs-ko.md) | Build questions from observed properties and retain item-scoped responses | `ClarificationLedger` uses exact observed fields, scoped partial responses, explicit no-preference/unhelpful states and actual response provenance. No learned winner coefficients, fixed property inventory or inferred hidden answer is copied. |

Ken's `km_engine:3279` shares its main and interviewer `__dict__`; the new engine
keeps its own namespaced state. No inherited shape, category, price or review
cache is copied. The functional basis is evidence-driven algorithms, not an
assumption that a weighted emissions winner also won every raw race.

## Three functional policies, shared correctness

The `single_precision` policy prioritizes verification and relevant retrieval.
`multi_optimizer` prioritizes comparison and candidate coverage after applying
all hard constraints; lexicographic and Pareto routines operate only on proven
feasible candidates. `mixed_adaptive` prioritizes refresh and useful clarification
under one dependency and budget scheduler. `prioritize_work` applies these
different orders to live, adapter-supplied work items. Required work is always
ahead of optional work, regardless of family. A policy never disables a hard
constraint, stock check, required procedure or quantity check.

These are functional planning groups, not fixed product-domain classifications.
The engine contains no table mapping products to attributes, units, questions or
answers. `unit_scales`, categorical ranking order, requirements, objective
criteria, sellers, voucher eligibility and procedure dependencies are runtime
inputs. An unknown input is not a successful check. Generic units with different
spellings remain incomparable unless the world supplies their relationship.

## Experimental clarification and current-cost views

`clarification.py` ranks optional, one-property proposals using actual opened
records and grounded shopper hints. Item balance, observed coverage and value
distinctions guide proposals; they never create requirements. A partial reply
resolves only the identified item/property, and an answer about a different
property must be recorded separately. No preference preserves earlier hard
constraints. Unhelpful or ambiguous replies remain unresolved rather than
being counted as discoveries. Registration does not by itself prove the model
recognized every relevant hidden need.

`CostEvidence` binds observed mandatory charges/final totals to exact item,
product, SKU and quantity lines, literal money unit, candidate revisions and
requirement revision. Reusing an old quote for changed lines or facts is
unknown. The live adapter accepts evidence only from the actual response and
its supplied paths and scope; a supplied local-step validity limit is checked.
Unresolved declared costs remain unknown. A price-only world does not acquire
imagined fees. The engine does not grant an unexplained discount merely because
an observed total is lower than the amount otherwise established.

`preview_cart` and `candidate_visibility` assess alternatives without mutating
the real cart, approvals or review cache. Their eligible/excluded/pending sets
are internal planning views for a specific item/quantity and current facts,
not an external storefront or a permanent product blacklist. Item-level
eligibility cannot prove affordability of a coupled multi-item basket. Final
purchase still checks the exact whole basket, current cost evidence and duties.
Opened products' search summaries cannot restore stale offers; fresh SKU offer
evidence stays separate from product-wide or other-variant values.

These additions are implemented candidate mechanisms, not a complete generic
quote protocol. Automatic discovery of every quote interface, arbitrary server
time expiry, atomic price locks/checkout ceilings, full compatibility graphs
and globally optimal basket search remain separate work. Deterministic Decimal
arithmetic does not make model extraction of units, fields or tool semantics
infallible, and a local guard cannot prevent unobservable future price changes.

## Integration contract

An adapter first calls `set_requirements` with item-scoped `Constraint` objects
and a `complete` flag. An unresolved plan keeps evaluation unknown. It adds
actual product/SKU evidence with `upsert_candidate` and registers request-derived
procedures with `set_procedures`. Reserved canonical fields `@price`, `@stock`
and `@seller` are explicit adapter roles, not guesses about raw tool field names.

After a real cart mutation, call `observe_cart`; a quantity-only change revokes
repeatable approval and dependent completions. Call `note_event` for known
changed evidence, using canonical fields or the exact observed property names.
A product detail refresh replaces supplied fields; unrefreshed stock/price stay
stale. Reading an unrelated product does not revoke a current cart approval.
Required approvals should use `repeat_on_change=True`; unrelated permanent
process duties such as reading a policy normally should not.

The live adapter also binds each declared procedure to its exact planned tool
and arguments in `procedure_actions`, including approval message text. A
blanket shopper-message role cannot establish the purpose of every call. A
property question cannot complete purchase approval, and completion requires
the fresh response to the actual bound action after the relevant change.
Bindings are refreshed after cart, requirement or cost changes. Preserve
messages and steps for renewed approval when an optional answer can change an
already approved request; optional clarification must not consume that reserve.

After actual cart observations, call `observe_cart`. Before a terminal action,
combine nonmutating `preview_cart` with `schedule` and the exact approved
cart/requirement/cost fingerprint. A rejected proposal preserves the original
cart's approval. `assess_cart` remains a mutating convenience API and is not
the live guard's preview. The scheduler
alone proves only the procedure and budget preconditions; it does not prove a
cart is suitable. The cart assessment alone does not prove a required approval
occurred. Before cart additions, inspect exact item/SKU/quantity feasibility;
before buying, obtain/recheck the current offer and any contract-required
charges/final quote. A supported quote ID, price lock or maximum-payable
argument can be used only under its actual supplied schema and semantics.
`rank(..., coverage_complete=False)` never claims global optimality
from a sampled catalog. A caller may set coverage complete only on actual,
compatible evidence of exhausted or bounded candidate coverage.

The engine makes no network calls. It does not interpret arbitrary English as
verified constraints, infer hidden grading rules, call a private pack, or execute
the archived winners. The planner/updater and single-file packaging are separate
integration responsibilities.

## Verification

`tests/test_strategy_engine.py` uses only synthetic runtime records and exercises
conditional failure mechanisms from the reviews: field/SKU mixing, quantity-only
changes, stock rejection repeated several times, stale reference facts, unknown
verdicts, incompatible units, infeasible high-scoring candidates, lexicographic
and Pareto trade-offs, fractional totals, seller joins, voucher eligibility,
required dependencies, question reservations and finishing budgets. Tests do
not use paid inference or run downloaded agent files. Passing these fixtures
establishes local invariant behavior, not a race-performance advantage.

The historical 156-test result belongs to frozen v1 registration. Current
candidate counts, sizes and validation evidence must be read from the current
registry and recorded validation outputs; no current total is inferred here.
