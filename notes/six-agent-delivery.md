# Six independent family candidates for Wesley review

Status: **ready for Wesley review**. Six generated candidates are prepared on
`master`; the final whole offline suite passed 2,177 tests, including 440
comparative cases executed from the generated candidate filenames.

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
acceptance. The alternatives remain development candidates; a new architecture
and passing scripted contracts do not establish equivalent live performance.

## Built files and pinned provenance

The six files are built from source checkpoint
`f85f1bc03d4b6a4bc97c2ea86907539f907003b3` on `master`. The
[six-target manifest](../miners/six-candidates.json) binds exact source/artifact
bytes, SHA-256, implementation identity, static/model preflight and committed
inputs. Each generated source equals its own implementation input byte for byte.
The separate final delivery commit adds publication artifacts and evidence; it
does not change these pinned source bytes.

| Audit ID | Current review file | UTF-8 bytes | Gap to 900,000-byte limit |
| --- | --- | ---: | ---: |
| S0 | [Single primary](../miners/01_single_precision/agent.py) | 212,740 | 687,260 |
| S1 | [Single alternative](../miners/01_single_precision/agent_v1.py) | 128,688 | 771,312 |
| M0 | [Multi primary](../miners/02_multi_optimizer/agent.py) | 198,850 | 701,150 |
| M1 | [Multi alternative](../miners/02_multi_optimizer/agent_v1.py) | 110,402 | 789,598 |
| X0 | [Mixed primary](../miners/03_mixed_adaptive/agent.py) | 382,512 | 517,488 |
| X1 | [Mixed alternative](../miners/03_mixed_adaptive/agent_v1.py) | 83,876 | 816,124 |

These are six separate standalone files, each strictly below the local limit.
There is no combined six-file submission or runtime import between candidates.
All six fixed architecture IDs are listed in the version-decision table above.

## All-pair local structure evidence

The [raw structure report](six-agent-delivery/structure.json) records six
distinct normalized architectures and all 15 pairs. The figures below are
set-Jaccard ratios from this local utility, **not server similarity percentages
or acceptance thresholds**. Structural shingles contain 12 AST node types;
prompt shingles contain seven words from long string literals. Function counts
use normalized subtrees of at least 25 nodes and do not mean verbatim copies.
Containment in each direction and exact function names remain in the JSON.

| Pair | Structural Jaccard | Matching normalized function pairs | Prompt-shingle Jaccard |
| --- | ---: | ---: | ---: |
| S0 / S1 | 0.0250 | 0 | 0.0248 |
| S0 / M0 | 0.0150 | 0 | 0.0053 |
| S0 / M1 | 0.0119 | 0 | 0.0065 |
| S0 / X0 | 0.0113 | 0 | 0.0011 |
| S0 / X1 | 0.0089 | 0 | 0.0013 |
| S1 / M0 | 0.0121 | 0 | 0.0062 |
| S1 / M1 | 0.0110 | 0 | 0.0111 |
| S1 / X0 | 0.0093 | 0 | 0.0015 |
| S1 / X1 | 0.0097 | 0 | 0.0047 |
| M0 / M1 | 0.0341 | 6 | 0.0436 |
| M0 / X0 | 0.0131 | 1 | 0.0012 |
| M0 / X1 | 0.0127 | 0 | 0.0025 |
| M1 / X0 | 0.0101 | 0 | 0.0015 |
| M1 / X1 | 0.0100 | 0 | 0.0055 |
| X0 / X1 | 0.0092 | 0 | 0.0019 |

The M0/M1 matches are path assignment, schema validation, normalization,
physical-quantity addition, componentwise fallback dominance and source-quote
lookup. M0/X0 matches the token-count wrapper. These are reported openly;
renaming them to alter the score would not improve independence. The substantial
controllers, state/evidence stores, search algorithms and model protocols are
reviewed separately in the family design notes. The utility normalizes import
aliases, exception bindings, global/nonlocal and pattern bindings as well as
ordinary names; regression controls prevent an alias-only copy from becoming a
new architecture identity. It still does not reproduce ORO's integrity system.

## Final validation

The [validation manifest](six-agent-delivery/validation.json) binds the current
candidate manifest, structural/historical reports, raw XML results and committed
test sources. Exact input provenance, all six source/artifact equalities, approved
nonthinking model contracts and size checks passed with
`python3 prepare_six_miners.py --check`.

| Gate | Result | Raw evidence |
| --- | --- | --- |
| Final entire suite, generated-path parity enabled | **2,177 passed; zero failed, errored or skipped** | [artifact-suite.xml](six-agent-delivery/artifact-suite.xml) |
| Earlier full source gate | 2,169 passed | [suite.xml](six-agent-delivery/suite.xml) |
| Final packaging/structure guard recheck | 53 passed | [packaging.xml](six-agent-delivery/packaging.xml) |
| All current normalized architectures/pairs | Six distinct / 15 pairs recorded | [structure.json](six-agent-delivery/structure.json) |
| Original reviewed-file preservation | 16 exact Git witnesses verified | [Preservation manifest](../miners/reviewed-v1-preservation.json) |
| Historical evidence bindings | 56 Stage A, 15 reviewed inputs and 13 assessment records verified at the prior Git witness | [historical-bindings.json](six-agent-delivery/historical-bindings.json) |
| Primary artifacts, frozen bases/control and winner research | Offline delivery verification passed | [Primary/research report](strategy-delivery-validation.json) |

The final count **includes** 416 specialist comparative cases (104 per version
in each of two families) and 24 mixed comparative cases (12 per version).
The same worlds, requests, replies, assertions and budgets are used within
each comparison; only the appropriate scripted extraction protocol differs.
The earlier/focused reports overlap the final suite and are not additive new
tasks or live benchmarks. The final gate also includes the alias-binding
regressions added after peer review of the local structure tool.

The final reproduction command from this private repository is:

```bash
env ORO_PARITY_ARTIFACTS=1 PYTHONPATH=/tmp/oro-private-test-deps \
  PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q tests \
  --basetemp /tmp/oro-six-candidates-review \
  --junitxml /tmp/oro-six-candidates-review.xml -o junit_family=legacy
python3 prepare_six_miners.py --check
python3 review_history.py --check
```

Use the development environment's installed dependencies in place of the local
`PYTHONPATH` when appropriate. Keep new review results separate from the bound
delivery XML. Historical manifests were not rewritten to claim that changed
current sources still match old hashes: their original bindings are checked
against `e66d4db3dd354f1db56e6cfc01be130d0de422b5`. Frozen bases, original mixed
control, original reviews, winner sources and prior assessment records retain
their recorded bytes. No registration, submission, live inference or push was
performed.

## Remaining limits for review

- Scripted outcomes establish the asserted contracts. Real-model extraction
  accuracy, hidden-need recall, race performance, latency and billed cost remain
  unmeasured; the smaller alternatives are not proven live score equivalents.
- Unsupported schemas, money conversion, reference identity, source authority,
  payable charges or incomplete competitive inventory remain unknown. Unknown
  cannot satisfy a hard condition or establish optimum/no-fit.
- The mixed alternative has no generic external order-status reconciliation.
  It recognizes supported refusal/acceptance declarations on the business action
  and guards an unknown effect rather than dispatching another order.
- Bounded combination/frontier work, inference, time, step and question limits
  can leave an episode unresolved. An unstated full-frontier output interface
  cannot be replaced with a guessed purchase. Fresh stock/price checks do not
  reserve an item or control later external changes.
- The local 15-pair report supports structural review. It does not disclose or
  reproduce the server's detector and cannot guarantee its integrity decision.

The current decision is to hand all six pinned candidates to Wesley for review.
Further repairs must identify a reachable failure, preserve unrelated hard
requirements and pass the same external positive/negative cases before a new
source checkpoint is built.
