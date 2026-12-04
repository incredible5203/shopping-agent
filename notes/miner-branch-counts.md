# Family branch and miner variant counts

This record distinguishes development branches, experimental code versions
and active submission families. The user requested completion of all required
updates first, followed by family refinement from that completed checkpoint.
See the [execution plan](staged-agent-update-and-branch-plan.md) and the
[implementation record](semantic-recovery-update.md).

## Decision

Prepare **one refinement candidate per family**. The first refinement round
therefore has three candidate slots: one single, one multi and one mixed.
Retain the completed pre-branch version as each candidate's comparison control.
Do not split AND, OR, hidden-need discovery, requirement revision, price change
and stock recovery into separate miners: each can occur in the same task and
the required behaviors must already coexist before branching.

| Family | Completed checkpoint control | Planned refinement candidates | Maximum control + refined versions for comparison | Active submission slots |
| --- | ---: | ---: | ---: | ---: |
| Single precision | 1 | 1 | 2 | 1 |
| Multi optimizer | 1 | 1 | 2 | 1 |
| Mixed adaptive | 1 | 1 | 2 | 1 |
| Total | 3 | 3 | 6 | 3 |

Six is a maximum count of comparison versions after all three candidates have
actual changes; it is not six registered miners. Immediately after branches
are created, their agent bytes equal the completed checkpoint. There are then
three distinct current implementations, not six distinct new implementations.
The immutable development v1 files and original mixed control are older
preservation references and are not additional branch candidates or active
submission slots.

## Scope of the three refinement candidates

| Branch | Candidate focus | Features that remain mandatory |
| --- | --- | --- |
| `refine/single-precision` | Incremental condition proof, fewer duplicate inspections/extractions and improved question order. | Complete Boolean and fallback semantics, source authority, clarification, current price/stock, approval and refusal recovery. |
| `refine/multi-optimizer` | Lazy combination order, admissible bounds, equivalent-state reuse and sound dominance. | Choice cardinality, selected-item compatibility, competitive unknowns, quantities, shared SKU, seller/voucher/budget and recovery. |
| `refine/mixed-adaptive` | Scoped interpretation caching, fewer redundant planner/actor calls and improved recovery scheduling. | Complete source/revision graph, joint conditions and procedures, actual-cart reconciliation, current quote/stock and consent. |

`integrate/family-refinements` combines accepted changes and represents zero
additional miners. A branch contains the whole three-agent repository; only
its owning family's implementation and relevant tests/metadata are refined.
This does not multiply the family count by the number of repository copies.

Each refinement is compared with the completed checkpoint under identical
tasks/seeds, tool adapters and budgets. Accept only represented correctness
preservation and a declared measured benefit. Pruning must retain a valid
source/scope/revision proof; missing data, capped retrieval and exhausted steps
remain unknown. Product category, keyword frequency or a cheap listing alone
cannot justify discarding a requirement or a competitive candidate.

Multiple experimental commits may be tested within one branch. Do not retain
a new standalone variant for every feature combination. If later evidence
establishes an irreconcilable benefit trade-off, document it and reassess the
count explicitly rather than automatically creating a cross-product of miners.

## Creation and delivery status

The joint gate passed 1,393 offline tests and delivery/preservation/build checks.
Implementation commit: `bc9b6d4`; completed checkpoint: `dd7884b`, named by the
local annotated tag `semantic-recovery-ready-v1`.

All three refinement branches and the integration branch were created from
that checkpoint. The [actual branch record](semantic-recovery-update/branches.json)
contains full Git identities and candidate counts. Every branch initially
contains the same completed three-agent set. Optional refinement code has not
yet changed any candidate, so there are currently three distinct current
implementations and zero additional distinct refinement implementations.

The active registry still contains exactly three families and one standalone
submission file per family. No additional miner is created by the integration
branch. Branch creation is not evidence that optional improvements have been
implemented, evaluated, registered or submitted.
