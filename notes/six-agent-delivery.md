# Six independent family candidates for Wesley review

Status: implementation and integration in progress. Final identities, validation
and remaining limits will be recorded here before delivery.

## Version decision

The requested final names are **`agent.py` and `agent_v1.py` in each existing
family directory**. There are three families and two current candidates per
family, for six review targets. The filename suffix is a candidate slot; it
does not identify the immutable development base or the older reviewed snapshot.

The earlier `agent.py` and `agent_v1.py` were byte-identical within each family.
That delivery offered three distinct implementations plus three review copies.
Fixing a few defects or changing names/configuration in those copies would not
create six independent architectures. This update changes the second slot
substantially and fixes the first slot's verified defects.

| Family | `agent.py`: retained architecture, repaired | `agent_v1.py`: independent implementation | Why retain the primary architecture? |
| --- | --- | --- | --- |
| Single precision | Verification state machine; `single_precision.verification_fsm.v3` | Demand-driven obligation graph; `single_precision.obligation_graph.v1` | Preserve the established single-item verification paths and regression coverage while independently expressing evidence dependencies. |
| Multi optimizer | Candidate-table solver; `multi_optimizer.constraint_table.v3` | Per-intent domains and basket frontier; `multi_optimizer.basket_frontier.v1` | Keep the established joint arithmetic/constraint engine while exploring a different acquisition and combination-search design. |
| Mixed adaptive | Broad evidence/procedure orchestrator; `mixed_adaptive.orchestrator.v3` | Transaction workflow interpreter; `mixed_adaptive.transaction_workflow.v1` | Keep the mature cart/revision/recovery paths while independently representing effects and gated workflow transitions. |

Both slots must retain hard conditions, soft objectives, procedures, current
cost/stock/quantity, source authority and exact consent as separate facts.
Their acquisition/scheduling/representation designs may differ. Neither file
loads, imports, embeds or selects the other implementation at runtime.

## Runtime differences within each family

### Single precision

The repaired primary retains its verification-state controller. The alternative
uses a journal, fact store and demand graph: evidence dependencies determine
which unmet obligation should be resolved next. A candidate's membership,
attribute truth, quantity, payable cost, cart state and consent are separate
obligations. Missing evidence remains unknown. Observing an attractive summary
does not discharge a purchase obligation. The graph is the live decision
structure, rather than a wrapper that dispatches the primary state machine.

### Multi optimizer

The primary keeps its constraint-table solver. The alternative maintains
per-intent domains, a source/event ledger and a best-first partial-basket
frontier. It expands constrained domains and propagates joint stock, seller,
money and choice conditions while constructing a basket. This differs from
renaming the primary table and combination generator. Unknown or incomplete
catalogue scope cannot be pruned into a claim of global optimality or no fit.

JSON path/schema wiring and exact mathematical invariants can still have the
same normalized structure. In particular, summing physical quantities by SKU
and componentwise Pareto dominance must preserve their meaning. Such overlap
is reported in the function audit; it is not concealed by cosmetic changes.

### Mixed adaptive

The primary retains its broad planner/actor orchestration. The alternative
interprets a transaction workflow with goals, source-bound interfaces and a
proposed next action. Deterministic effect and evidence gates check that action
before dispatch. It does not import the primary's live plan or strategy engine.
Cart mutation, current total, approval, purchase and explicit refusal are
distinct transitions. Changed evidence invalidates dependent consent; an
unknown purchase effect is not permission to order again.

All three alternatives keep the corresponding family's purpose. A few actual
product observations may change investigation priority, but cannot infer AND/OR
semantics, hidden requirements or eligibility without source support. The
shared approved model roles do not establish or undermine algorithmic
independence; the running decision procedures must be inspected separately.

## Which versions change and how

All three primary implementations need the independently accepted repairs in
the [review assessment](wesley-agent-v1-assessment.md). Their architectures
remain; the source revision becomes version three. All three former review-copy
slots are replaced by independently written alternatives. Updating only one
family, or only renaming its copied second slot, would leave duplicate pairs.

Implementation sources are:

| Family | Repaired source | Alternative source |
| --- | --- | --- |
| Single | `implementations/single_precision/agent.py` | `implementations/single_precision/alternate.py` |
| Multi | `implementations/multi_optimizer/agent.py` | `implementations/multi_optimizer/alternate.py` |
| Mixed | `implementations/mixed_adaptive/agent.py` | `implementations/mixed_adaptive/alternate.py` |

The existing versioned review files are historical evidence. Before reusing
their names, [review_history.py](../review_history.py) preserves **16 files**
from Git commit `e66d4db3dd354f1db56e6cfc01be130d0de422b5`. Each family keeps
the old `agent.py`, `agent_v1.py`, registry, README and Wesley review under
`controls/reviewed_agent_v1/`. The old aggregate review manifest is copied to
`six-agent-delivery/previous-review-candidates-v1.json`. The
[preservation manifest](../miners/reviewed-v1-preservation.json) binds paths,
bytes, hashes and the exact original Git objects. Replacing an expected hash
cannot bless changed archive bytes.

The original review documents and historical manifests remain unchanged.
Their old paths are resolved through this preservation map or through their
recorded Git checkpoint. An old review's `agent_v1.py` link must not be used
to infer the identity of the newly built alternative. The current six targets
are identified by `miners/six-candidates.json`. The old
`miners/review-candidates-v1.json` is a historical record.

## Independence and the actual ORO rule

ORO requires meaningful logic differences; cosmetic edits and unused padding
do not establish originality. Separate hotkeys are distinct miners, including
those sharing a coldkey. Prior versions on the same hotkey are excluded from
that comparison. Local measurements do not certify the server's integrity
decision. These statements were checked against the
[official code requirements](https://oroagents.com/docs/miners/code-requirements)
on December 4, 2026.

The six files are prepared as independent review options whether they are later
used as alternatives on three hotkeys or separately considered for additional
hotkeys. This build performs no registration/submission and does not change the
previous wallet mapping. Each file has one fixed functional policy, with choices
driven by the actual shopper/store/tools and their limits.

Independence is implemented through different live state representations,
controllers, acquisition plans, proof/combination algorithms and concise model
protocols. Required approved model literals, public SDK interfaces and compatible
external JSON boundary vocabulary may overlap. No alternative is created by
bulk-renaming, reordering, dead padding or changing only model configuration.

The local audit compares **all 15 pairs** among the six candidates, including
the three same-family pairs. It records exact bytes, normalized AST hashes,
structural shingle containment, identical normalized functions and prompt-word
shingles. It ignores identifier/literal choices for code structure. The builder
rejects identical normalized whole-file architectures. There is no invented
numeric server threshold: the detailed scores are evidence for Wesley to inspect,
alongside the actual execution paths. The local whole-file comparison includes
unreachable code and is not the server's reachability-aware detector.

## Accepted repair boundaries

- Repair uniquely placed quote spans and schema diagnostics; do not delete
  explicit missing/unresolved clauses or manufacture coverage.
- Distinguish an atom question from a whole negated condition, and preserve
  each actual condition in a qualified approval/revision.
- Normalize only genuinely optional empty containers; preserve required
  constraints, objectives and duties when model output is malformed.
- Support actual quantity-less variant/cart interfaces through grounded
  operation scope and observed cart membership; do not assume arbitrary
  quantities from an absent argument.
- Reconcile proven no-order outcomes before retrying; retain unknown-effect
  protection and exact idempotent redelivery for transport uncertainty.
- Keep parent invariant facts separate from variant offers and resolve reference
  variants only with exact scope or agreeing evidence.
- Improve role recognition, scoped confirmations, field questions, compact
  messages, event freshness and finishing reserves without weakening hard gates.
- Keep global optimum/no-fit proof separate from incomplete top-k observations.
  A source-supported limited-search instruction is a different scope.

All six use only approved OpenRouter roles and explicit non-thinking controls.
There is no phase/race/validator routing, fixed product-property table or
automatic thinking escalation. Observation-based store profiles prioritize
actions; they never create requirements or prove eligibility.

Family-level implementation notes record the accepted review fixes and their
tests. The alternatives have separate protocol and boundary descriptions:

| Family | Primary repairs | Alternative design and limits |
| --- | --- | --- |
| Single | [Implementation README](../implementations/single_precision/README.md) | [Obligation graph](../implementations/single_precision/ALTERNATE.md) |
| Multi | [Implementation README](../implementations/multi_optimizer/README.md) | [Basket frontier](../implementations/multi_optimizer/ALTERNATE.md) |
| Mixed | [Implementation README](../implementations/mixed_adaptive/README.md) | [Transaction workflow](../implementations/mixed_adaptive/ALTERNATE.md) |

## Build and verification workflow

1. Edit each source, not a generated output. Run its repair and alternate
   entrypoint contracts with scripted inference. Confirm negatives and recovery,
   rather than merely parsing six files.
2. Verify the historical archive with `python3 review_history.py --check`.
3. Run `python3 prepare_miners.py` for the three repaired primary artifacts.
   Review/commit source, packaging and active artifact inputs on `master`.
4. Run `python3 prepare_six_miners.py --source-commit HEAD`. It verifies committed
   provenance, active output consistency, all six static/model/size checks and
   every destination before writing the three alternatives and six-target
   manifest. Unrecognized local edits and filesystem aliases are rejected.
5. Run `python3 prepare_six_miners.py --check`, the full offline suite, the
   read-only delivery verifier and the 15-pair structural audit. Record outputs,
   limits and final hashes, then commit the six-candidate delivery.

Repeated checks reuse the manifest's pinned source commit even after the delivery
commit advances HEAD. A later source update needs an explicit new committed
checkpoint. The legacy `prepare_review_miners.py --version v1 --check` now verifies
the old preserved review, and its v1 write command refuses to overwrite the new
alternative. Use the six-candidate builder for current files.

The primary registry keeps three family entries. The six-target manifest is the
authoritative candidate inventory; two variants do not create six new family
directories. Frozen `baselines/v1` and the original mixed round-three control
remain separately preserved. Source files remain readable UTF-8, strictly below
900,000 bytes each, with one synchronous `agent_main` and no private imports.

## Review handoff and evidence limits

Wesley should review both files in every family against the hashes in the
six-target manifest. Inspect same-family independence and behavior together:
an algorithmic difference that silently loses an obligation is not acceptable.
Check positive and negative consent, grouped conditions, revisions, incomplete
evidence, shared quantities, actual cart/current total, stockout/price recovery,
and the three profile-driven strategies. Retain the original reviewed snapshot
as historical evidence, not as one of the six current candidates.

Write new findings separately from the preserved original review. Cite exact
file/hash, tool contract, reachable path and reproduction. Existing failures
must be assessed independently, including whether the proposed remedy changes
the shopper's requirements or assumes unsupported evidence.

Final evidence must distinguish current offline behavior from unavailable live
model accuracy, latency/billing, hidden-need recall, race scores and server
acceptance. The alternatives are experimental implementations until their
actual coverage and comparative behavior are recorded; a new architecture is
not itself proof of equivalent performance.
