# Six-candidate round-fifteen remediation

Status: all six candidates are repaired, rebuilt from accepted committed sources
and verified. The final all-family source gate passed 9143 cases and the entire
rebuilt-artifact suite passed 17905 cases, with zero failures, errors or skips
and stable executable inputs. A new paired behavioral gate compares the final
sources with immutable `62b7640` controls over the source selection, the
assessment replays and the complete historical driver corpus. Its first release
checkpoint exposed regressions the test suites missed; they were repaired in a
second round, and every flagged change in the final comparison has an
independent verdict with no genuine lost completion, wrong order or unresolved
item. Earlier interrupted, failed and superseded checkpoints are preserved.

## Authority, inputs and retained specializations

The authorized [R15 plan](six-candidate-r15-update-plan.md) and
[feedback](kevin-wesley-anthony-r15-feedback.md) consolidate Kevin R15, Anthony
R15 and Wesley R13 on delivery `62b7640`. The starting commit is
`48a70f10f152f7cd0da564a1cb2a50a3d385e87e`.
[The immutable inventory](six-candidate-r15-remediation/before.json) binds all
19373 original tracked files, the six reviewed source/artifact pairs, six model
policy ASTs and seventeen protected native optional-method ASTs.

[1072 prospective acceptance cases](six-candidate-r15-remediation/preimplementation-acceptance.json)
(SINGLE 544, MULTI 382, MIXED 146) and their test-local worlds were committed at
`5ccaad15df910a6e006df2e72d16581b270497c5` before any source changed. The
unchanged v18/v16 sources failed 258, 198 and 68 of them respectively, all
confirmed or plan-scoped defects, while every must-keep control passed; an
independent rerun reproduced identical failing node sets. These are visible
development fixtures, not unseen race or model evaluation.

| Slot | Native purpose preserved |
|---|---|
| S0 | Direct decisive-proof economy |
| S1 | Live obligation graph and proof/question bottlenecks |
| M0 | Ordered explicit-coordinate acquisition and constraint-table proof |
| M1 | Joint support and bounded frontier, original shared 20000-work limit |
| X0 | Interacting observed-field questions and dialogue dependencies |
| X1 | Compact transaction progress and scoped recovery, at most four checked choices |

All six model-policy ASTs are unchanged. Sixteen of the seventeen protected
native-method ASTs are unchanged. The one recorded delta is the plan-named S1
`PrecisionProofs.optional_question` input exception: four input expressions read
the owner-aware `observed_fields(row)` view so product-owned facts can be asked
about; its scoring, ordering, question text, schema fitting, payload and `plan`'s
bottleneck ordering are unchanged
([native-method-deltas.json](six-candidate-r15-remediation/native-method-deltas.json)).
OpenRouter-only non-thinking roles, real dispatch caps, pins, accounting,
deadlines and billing guards are unchanged. No engine was copied into another
and no shared scheduler was introduced.

## Changes by family

**SINGLE (S1–S6).** Operation-attached multiplicity makes the add count unknown
without a number-anywhere veto. Fee-inclusive final totals stay required cost
sources even for one variant; S1 binds id/SKU/quantity quotes; S0 retires an
unusable or over-budget quote scope until its listing or request changes.
Present purchase prohibitions are separated from repeat warnings, coordinated
clauses separately. Raw `No/Nah/Nope` refusal polarity overrides dishonest Yes
labels and monetary siblings. Product-owned facts enter both question
inventories with owner, path and SKU-conflict handling, and a refusal keeps its
exact refused proposal even when its added condition is unresolved. S1 replaces
a refused staged offer and asks fresh approval; S0 keys refusals without cart
counters, never re-proposes a refused offer, and stops before cart churn when no
approval message remains. Monetary, comment-explanation and whole-cart checkout
wording widened within source scope, and compile diagnostics name each unbound
required argument. [SINGLE report](six-candidate-r15-remediation/single/report.md).

**MULTI (M1–M8).** Value-bearing nominal, parenthetical and deictic replies own
an exact argument that meaning-only Yes cannot discharge. Declared
passive/automatic purchase effects on read or message tools block dispatch while
nominal checkout/sorting/button nouns stay read-only. Explicit explain/justify
requests keep a grounded-claims duty. M0 treats a dispatched no-preference answer
as discovery progress and draws question inputs from all hard-feasible offers;
M1 no longer re-asks an owned ranking coordinate but still asks a hinted hard
threshold. Re-verification conditionals, inactive `cheapest`, basket-total
qualifiers, elliptical openings and registered natural strict-money answers no
longer stop normal work; omitted objectives still block. Logical answers are
verified member by member and confirmations are plain. The exact-one cart
certificate is noun-independent while whole-cart checkout scope stays distinct
from insertion multiplicity. Before any loss, a different model waits while an
observed preferred rival is eligible or unknown. Actual selected-offer-loss
antecedents are dormant dependencies; hard equalities represent preferred atoms
without a fallback; and a typed trigger or an untyped fallback quoting the
complete grammar-validated loss sentence encoded by its tiers recovers the
same-model changed coordinate after actual selected loss. Each engine uses its
own parser design; the local MULTI pair fell from structural Jaccard 0.143486 and
31 identical normalized functions to 0.127834 and 27.
[MULTI report](six-candidate-r15-remediation/multi/report.md).

**MIXED (X1–X6).** X1 aggregates same-receipt row/cart/event prices, makes
contradictions unknown and uses its mandatory recovery read; X0 adds a bounded
scoped price-reread debt. `another/a different <field>` is enforced against the
actual lost selection, with unknown mapping or value never granting permission.
X0 unchanged offer reads advance freshness without a semantic change, a
pre-approval fall already quoted no longer double-invalidates consent, and a
parent refresh placeholder retires only on complete owned variant evidence. X0
asks about grounded variant fields that vary across SKUs or are requested; X1
optional discovery reserves only actual unsatisfied mandatory messages, reaches
the required post-approval exact read, and keeps genuinely required clarification
mandatory. Bare scalars are consent only under a declared reply schema of that
type; explicit comment explanations and property complements are accepted only
within their registered question scope.
[MIXED report](six-candidate-r15-remediation/mixed/report.md).

## Adjudicated test changes

Every change to an existing, frozen or earlier-committed R15 test has an exact
transform and Git witness, verified by the
[checkpoint](six-candidate-r15-remediation/checkpoint.py):

- The routine MIXED alternate identity selector advances v16 to v17.
- `test_no_ordered_objective_keeps_the_existing_discovery_policy` encoded exact
  call identity with C-common, whose trace is the confirmed M0-A1 fall-through.
  The migration keeps identical pre-discovery reads, the control's question order
  as a prefix and the same purchase, and adds that no question follows the quote.
- Two frozen-fixture defects (round 1): a MIXED world recorded the conflict step
  one call late, ignoring a sufficient immediate reread; a MULTI case reused a
  predicate quote absent from its query, so every engine correctly rejected it.
- Three round-2 contract rulings: the R14 source-debt case and the frozen R15
  `untriggered` case now expect `h2-b` because the fallback's own quote holds the
  complete grammar-validated selected-loss sentence (plan M3/M7 and the feedback's
  q12 decision; a source-authorized selected-loss contingency is distinct from
  global preferred-tier absence), and a round-1 boundary case now treats
  `Order every item in your cart.` with a singular add as whole-cart checkout
  scope. Untyped fallbacks without the complete sentence or tier encoding, and
  plural/batch/partial/unknown-quantity cart cases, stay blocked in new tests.

Records: [approved-test-transforms.json](six-candidate-r15-remediation/approved-test-transforms.json),
[frozen-fixture-transforms.json](six-candidate-r15-remediation/frozen-fixture-transforms.json)
(each entry labelled `fixture_defect` or `contract_ruling`) and
[post-freeze-test-revisions.json](six-candidate-r15-remediation/post-freeze-test-revisions.json).
No other expectation changed, no case is hidden, skipped or routed to an old
artifact, and `preimplementation-acceptance.json` was not rewritten.

## First release checkpoint (preserved, not accepted)

Round-1 sources (`14962e8`, builds `499c50b`/`4520891`, tooling `1dbe47e`) passed
the [source gate](six-candidate-r15-remediation/source-final-2.json) 9016/9016,
the [artifact suite](six-candidate-r15-remediation/artifact-suite-final.json)
17778/17778 and the delivery, structure, history, build and matrix checks. The
[paired test/replay comparison](six-candidate-r15-remediation/adjudication/release-tests-2.md)
had no blocking item. The
[paired historical comparison](six-candidate-r15-remediation/adjudication/historical-release.md)
did: three R15-introduced regressions (MULTI whole-cart checkout certificate, X1
reserve withholding discovery and dead-ending after approval, X0 uniform-field
crowding), a newly reached MULTI non-preferred-model order, an S0 re-proposed
refused offer, and the plan-targeted older F1 loss-wording, `exp5` and q12b
losses. This checkpoint was committed as evidence (`c55c561`) and superseded.
The earlier [source-final](six-candidate-r15-remediation/source-final.json) record
passed 9016/9016 but reported unstable inputs only because the concurrently
developed paired tooling changed; [paired-final](six-candidate-r15-remediation/paired-final.json)
is an operator command error that failed before execution; and
[archive-final](six-candidate-r15-remediation/archive-final.json) failed only on
this record's not-yet-written link.

## Final source acceptance, builds and exact files

Round-2 repairs were reproduced, fixed and reconstructed with contrary controls in
three new historical-regression test files (127 cases). The
[final source gate](six-candidate-r15-remediation/source-final-3.json) passed
**9143/9143** in six authenticated file-disjoint shards with stable inputs
([suite](six-candidate-r15-remediation/source-suite-final-3/suite.json),
[checkpoint](six-candidate-r15-remediation/source-final-3-checkpoint.json)).

Accepted source commit: `73beee9963a367b0ffc55cb0de64e9221fb033b2`. The primary
build was committed at `1745670de9c43cd9063519e1ff386eb9df2d5b37` and the six-file
build from that exact committed input at `07fe508201c03d8f00d3162ba2e6c7514b16045d`
([primary](six-candidate-r15-remediation/primary-build-2.json),
[six-file](six-candidate-r15-remediation/six-build-2.json); only the expected
generated outputs changed).

| Slot | Filename relative to miners | Identity | Bytes | SHA-256 |
|---|---|---|---:|---|
| S0 | `01_single_precision/agent.py` | `single_precision.verification_fsm.v19` | 403697 | `13ac3680eda8c1baca14a4652720c029565ac162b0b46fabae9e3156f027f6b7` |
| S1 | `01_single_precision/agent_v1.py` | `single_precision.obligation_graph.v17` | 329240 | `1bd6938830b7a89149b432b7994430a3aabc1538fbeeeb0eb4ac8014b1a0059d` |
| M0 | `02_multi_optimizer/agent.py` | `multi_optimizer.constraint_table.v19` | 422361 | `1f573ff65da4fbbc7b492f10c034cef3ba8324694af132c5f897689e392fadcc` |
| M1 | `02_multi_optimizer/agent_v1.py` | `multi_optimizer.basket_frontier.v17` | 342341 | `912acf5f5470f976e25e2091fad8d709724243e9b57001ac383e4ccef89cf707` |
| X0 | `03_mixed_adaptive/agent.py` | `mixed_adaptive.orchestrator.v19` | 563440 | `fcc3b46a32c39e586dc7520e441da2a0a057b7b45dcbe5e37a50c7a83ff2c08d` |
| X1 | `03_mixed_adaptive/agent_v1.py` | `mixed_adaptive.transaction_workflow.v17` | 293297 | `18b354e91a89ee55294a6b176226a9b5d8c9846894b44c34b800453945d15eda` |

All are readable UTF-8 below 900000 bytes without encoding, compression, eval
or padding; the largest is 563440 bytes. The primaries differ from the round-1
v19 bytes that another operator separately submitted (see limits below). Frozen
development bases, preserved controls and winner records are unchanged; nothing
is promoted. The public reference remains clean at
`cded183d1f67b74677a2e5600734a5b1064f9e90`.

## Rebuilt-artifact, delivery and structural gates

The [artifact-mode whole suite](six-candidate-r15-remediation/artifact-suite-final-2.json)
passed **17905/17905** (R14's 16596 plus 1072 frozen, 110 boundary and 127
historical-regression cases) with zero failures, errors or skips, exact collected
and executed JUnit identities with multiplicity, and stable inputs
([shards](six-candidate-r15-remediation/artifact-suite-final-2/suite.json)).
The [delivery check](six-candidate-r15-remediation/delivery-report-2.json),
[fifteen structural pairs](six-candidate-r15-remediation/structure-report-2.json),
[review history](six-candidate-r15-remediation/history-final-2.json) and
[build check](six-candidate-r15-remediation/build-final-2.json) pass with stable
inputs. There are six distinct normalized architectures. The server duplicate
threshold remains unknown and local metrics do not certify server acceptance.

## Frozen matrix

The unchanged adapter/scorer executed all 576 attempts in 36 cells:
**537/576 before and after**, zero gained or lost completions, per slot S0=88,
S1=88, M0=92, M1=93, X0=88, X1=88 of 96
([comparison](six-candidate-r15-remediation/matrix-comparison-final-2.json),
[CSV](six-candidate-r15-remediation/matrix-comparison-final-2.csv)). Jointly
correct resources are identical except M0 in its own cohorts C3/C4: 14 cases per
cohort now ask one discovery question (for example `finish`, which differs among
hard-feasible offers) before buying the same item, raising mean questions from
0.2 to 1.07 and steps/inference calls by 0.87. This is the disclosed M0-A2
hidden-need tradeoff within the stated question budget, not a measured race gain.
The matrix remains a protocol diagnostic, not a native leaderboard.

## Paired native behavioral gate

The [paired gate](six-candidate-r15-remediation/paired/README.md) builds isolated
control trees from immutable `62b7640` and current trees from committed sources,
with canonical filenames, and records normalized per-episode targets, charged
quantity/payable where observable, dialogue, calls by tool and inference counts.
Null validation (both trees at `62b7640`) was identical and deterministic, and a
`5963aa9` sensitivity run detected the known two-unit order. Eighteen recorded,
diff-bound current-slot pin relaxations bring 130 previously pinned historical
drivers into the comparison; historical and old-slot pins stay asserted.

**Source selection and assessment replays.**
[paired-final-3](six-candidate-r15-remediation/paired-final-3.json) compared 9321
records (9143 test nodes, 178 replay cases) against commit `07fe508`: control
passed 8503 and failed 640 tests, current passed all 9143. All 504 flagged
episodes (346 nodes) have
[independent verdicts](six-candidate-r15-remediation/adjudication/release-tests-3.md):
336 intended R15 fixes, 118 justified safety stops, 25 accepted documented
tradeoffs and 25 contract-valid changes; **no genuine lost completion, wrong order
or unresolved item**, and no pre-R15 test changed an order target or quantity.
The replay "lost completions" are previously unsafe orders: two-unit orders for
one-unit requests, purchases under present bans, raw refusals accepted as consent,
fee-inclusive 559 PHP orders against a 459 cap, automatic-purchase reads,
unresolved value-bearing replies, the same-colour fallback after loss, undeclared
scalar consent and X1's 470 PHP order against the cap.

**Historical driver corpus.** [historical-final-2](six-candidate-r15-remediation/historical-final-2.json)
ran all 785 catalogued invocations (951 archive entries; restorers and aggregate
writers never executed) in both trees with stable sources and a 300-second bound.
Every invocation has the same process outcome on both sides (730 completed, 21
needing unsupplied arguments, 18 obsolete-interface errors, 11 quarantine-blocked
effects, four historical diagnostic assertions, one missing fixture); exit status
is never treated as success. 562 invocations are identical, 107 console-only with
the same outcome, and 116 changed. The
[independent adjudication](six-candidate-r15-remediation/adjudication/historical-release-2.md)
covers all 116 (1363 changed episodes): 513 intended R15 fixes, 484 contract-valid
changes, 196 accepted documented tradeoffs and 170 justified safety stops; **no
wrong order, genuine lost completion or unresolved item**. All six round-1
blockers are resolved, every one of the 451 new orders was checked against the
world data (target, coordinate, quantity, budget, fresh approval where required),
and Wesley q12b, Kevin's older `exp5` loss (15/18 rows, the three remaining rows
also stop in control and v15) and the F1 loss wordings (`p10` normal mode 11/11)
now complete. `q12_end_to_end` still stops because its compile omits the branch,
as the q12 ruling requires. Kevin's `guard_check` also runs archived v17/v15
versions loaded from outside the trees; their 26 non-preferred V2S orders are
identical on both sides and are not candidates under test, while the current
v19/v17 primaries and alternatives place no V2S order (control v18/v16: two each).

## Remaining limits and action boundary

Supported count, prohibition, payable, money, checkout, comment, complement,
hedge and selected-loss grammars are finite; unseen honest wordings can still
stop safely. MIXED maps a changed fallback coordinate only by name or single-field
tier elimination; MULTI branch fields must literally match the sentence's
coordinates. Natural MULTI money answers cover single-operand upper bounds only.
S0 does not retry a retired quote scope without new listing/request evidence.
Mixed per-SKU/parent property recording can leave per-SKU-only products unknown,
and X0 no longer asks about a uniform variant-only field that the request does
not name. X1 can still alternate cart work to its step bound under an adversarial
planner insisting on a conflicting over-cap selection, without ordering it.
MIXED-N5 stops cost more inference before stopping (X0 10→22, X1 10→17 calls in
Kevin's probe). M0 can spend one more discovery question than before. Title-only
hidden needs, named-item local decline and compound questions remain conditional
extensions outside this repair. A stock read is not a reservation and a quote is
not a price lock; limited question budgets cannot guarantee discovery of every
unobserved hidden need.

Another operator separately submitted the **round-1** v19 primaries (`4520891`)
and recorded zero qualifying scores
([observations](submissions/primary-v19-4520891/observations/README.md)). Their
analysis attributes the failure to entry/decoding before shopping (randomized live
tool, collection and field names; zero environment steps in most S0/M0 episodes;
X0 inference-key exhaustion). R15's planned packages are downstream of that
boundary and do not address it; it is an input to the next consolidated plan, not
a claim of this record. Live model extraction accuracy, provider latency, billed
tokens, official race quality and server duplicate acceptance need separate
evidence. This repair performed no paid call, live practice, registration,
submission, push, external feedback message or automatic baseline promotion.
