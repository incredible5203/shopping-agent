# Pre-branch semantic and recovery update

Implementation started from `97325e84d42b6440cdab4017a66abbcf9a140d31`.
The [starting record](semantic-recovery-update/start.json) binds the three
current sources, generated artifacts, designated v1 bases and original mixed
control before integration. The [execution plan](staged-agent-update-and-branch-plan.md)
defines Stage A and the joint gate. The [branch-count decision](miner-branch-counts.md)
distinguishes candidate slots from active miners.

Status: Stage A implemented in all three families; the joint offline gate
passed. Refinement branches must start from the recorded completed checkpoint,
not the pre-update commit. Optional refinement code has not been implemented.

Implementation commit: `bc9b6d4ddd8d925ad10637d1e0c212ac2c6cafd3`.
The [source and evidence manifest](semantic-recovery-update/manifest.json)
binds the tested inputs. The completed checkpoint is named by the local tag
`semantic-recovery-ready-v1`; its branch-creation record is added separately.
Completed checkpoint: `dd7884b61fcd1b4645cd0b403dd517d8702b8115`.
The [actual branch record](semantic-recovery-update/branches.json) confirms
three refinement branches and one integration branch created from it; optional
refinement code remains future work.

| Family | Current submission | UTF-8 bytes | Source and artifact SHA-256 |
| --- | --- | ---: | --- |
| Single precision | [agent.py](../miners/01_single_precision/agent.py) | 197,752 | `4cfa75d88b2cea95643ab422e504ca1837ab8e45bd1c60af9d6427f5126a7b9b` |
| Multi optimizer | [agent.py](../miners/02_multi_optimizer/agent.py) | 180,792 | `012e17c8fa5d22ce8f978a4a2e7525d41c40156d316868a804aeb4771bd93044` |
| Mixed adaptive | [agent.py](../miners/03_mixed_adaptive/agent.py) | 371,771 | `1c6ca9c726a69693eb8665c37b52e8194709dcdbdf49566669e42144b2fa4e3b` |

## Functional scope

The three agents retain their independent FSM, candidate-table and broad
orchestration designs. They share semantic obligations, not one copied engine.
The update covers whole-request evidence, grouped Boolean conditions,
item-choice cardinalities, ordered fallback, selected/reference relationships,
typed requirement changes, grounded nested shopper statements, action outcome
normalization and current-cart recovery. Product observations guide query and
question priority without supplying hidden answers or changing hard rules.

The implementation preserves literal money units, mandatory procedures,
fresh stock/quote/consent, bounded non-thinking OpenRouter calls and uncertain
dispatch idempotency. Optional refinement remains separate from these required
capabilities.

Each family implements the settled semantic contract in its own execution
mechanism. The family records explain the precise extraction fields and
supported paths: [single](../implementations/single_precision/README.md),
[multi](../implementations/multi_optimizer/README.md), and
[mixed](../implementations/mixed_adaptive/README.md).

### Requirements and search

- Explicit clause ledgers validate quoted offsets, targets and coverage;
  explicit incompleteness cannot be hidden behind a legacy complete flag.
  Absent ledgers preserve legacy compatibility. Spans check representation
  structure and cannot certify arbitrary natural-language entailment.
- Scoped trees preserve grouped AND/OR/NOT and unknown values; ungrouped hard
  conditions remain binding. Choice groups select the declared cardinality,
  rather than requiring every alternative. Soft/retired atoms cannot create a
  passing hard-eligibility branch.
- Ordered soft fallback remains distinct from additive preferences and hard
  constraints. Moving to a lower tier needs supported earlier unavailability,
  with quantity, stock, budget and competing possibilities retained.
- Relations bind exact observed selected items or opened references. Missing
  endpoints, wrong components and incompatible units remain unresolved.
- Observed profiles steer inspection/questions; actual tool capabilities
  govern queries. Capped results do not prove exhaustion or global optimality.
  No product-keyword-to-answer/property/operator map was added.

### Updates, effects and recovery

Typed changes validate their target, source and direction before committing
compound updates. Retirement preserves provenance and unaffected conditions;
stale plans cannot silently restore a withdrawn mixed requirement. Contradictory
strength changes require repair/confirmation. Confirmations name the changed
target and scope, and do not double as consent to purchase an outdated proposal.

Business acceptance/refusal, termination and delivery certainty remain separate.
A nested success flag alone is insufficient. Actual result declarations bind
definite no-order effects and separately attributed shopper statements; seller
text and negated declarations cannot grant these authorities. A known refusal
is keyed to relevant current context, while an ambiguous dispatch retains its
exact envelope. Irrelevant or no-op revisions do not unlock rejected orders.
A verified relevant revision can permit the same arguments after fresh checks.

The mixed controller additionally records an accepted terminal business effect
even when `finished:false`; a repeated actor suggestion cannot place another
order or mutate that cart. Reads and remaining nonmutating duties may continue,
and only the actual environment can report episode termination.

Recovery reconciles actual lines and quantities, removes affected lines,
reselects eligible alternatives, obtains current payable cost and fresh consent,
then checks selected stock. Optional work respects actual remaining action and
message reserves. The mixed integrated positive case demonstrates two logical
items sharing one SKU: postapproval shortage, both lines removed, same-seller
replacement, fixed voucher, total 60 within budget 65, fresh quote/second
approval and postapproval stock checks before successful completion.

## Validation and limitations

The complete current suite passed **1,393 tests**, including 149 new semantic
cases: single 56, multi 60, mixed 33. The actual command, per-module counts and
raw output are retained in [summary.json](semantic-recovery-update/summary.json)
and [suite.xml](semantic-recovery-update/suite.xml). Tests execute current
source entrypoints and rebuilt artifacts using scripted inference and stores.

The first full integration had 1 failure and 1,391 passes: multi's pending
budget confirmation gave the amount but omitted the word/target budget. The
source now names the operation, target/item scope and old/new values. The
original regression was retained and a new desired-behavior case added. The
[initial summary](semantic-recovery-update/initial-summary.json) and
[initial JUnit](semantic-recovery-update/initial-suite.xml) preserve that result.

Independent integration review also reproduced and corrected contradictory
hard-to-soft changes, negated no-order guarantees, soft-atom hard-OR bypass and
accepted-but-unfinished purchase repetition. These have explicit regressions;
an unsafe source change was not justified by changing an expected result.

The [delivery report](semantic-recovery-update/delivery-validation.json)
validates three independent current artifacts, model controls, source equality,
provenance and the strict per-file 900,000-byte limit. Their combined size is
750,315 bytes. The [build record](semantic-recovery-update/reproducibility.json)
reproduces all 35 tracked miner files under default and all three selected
builds, including frozen bases and the original control.

The [legacy-adapter comparison](semantic-recovery-update/refusal-comparison.json)
retains a narrower distinction. All three standard-error controls recover;
single also recovers the historical unchanged non-error wrapper after exactly
one rejection and two approvals. The preserved scripted multi/mixed compiler
adapters omit new declared result bindings, so their raw wrapper remains
effect-unknown and cannot authorize another purchase. Their new grounded-wrapper
entrypoint tests do complete recovery. This difference is recorded rather than
calling every historical adapter a successful replay. Original research
scripts/results and Wesley's probes remain unchanged.

Arbitrary language extraction, hidden-need recall and real-world benefit remain
unmeasured. Unsupported semantic structures, ambiguous source/effect meaning,
incomparable money units, incomplete search or inadequate capabilities/reserves
can prevent completion. An OR/NOT retirement that needs a new topology requires
an explicitly valid scoped replacement, rather than treating an inactive leaf
as true. Whole-frontier delivery cannot be invented from a single-order tool.
No live provider compliance, cost improvement, practice/race score or server
acceptance is established by these offline results.

No paid inference, wallet operation, registration, submission or remote push
is part of this update. The immutable development bases and original mixed
control retain their original bytes and identities.
