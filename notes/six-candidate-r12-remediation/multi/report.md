# MULTI round-twelve implementation and verification

Status: implementation and the final owned affected source gate are complete:
**3533 passed, zero failed/errors/skips/deselections**, 291.05s pytest time,
with every bound input unchanged (`affected-source-final-3.json`). This includes
398 new MULTI R12 tests, all 25 native specialization cases and 420 specialist
source-parity cases. These cohorts overlap the full gate and are not added as
independent coverage. All owned Python remains frozen. The coordinator's
committed-input build and entire rebuilt-artifact suite remain required.
No generated miner, builder, old test, review, probe or earlier evidence file is
owned or edited by this family worker.

## Scope and retained architecture

The starting checkpoint is `690fe2a672c80fa364fd0fd97019280bd6bc96be`.
[before.json](before.json) binds the reviewed v15/v13 bytes and approved model
policy ASTs. M0 becomes `multi_optimizer.constraint_table.v16`; M1 becomes
`multi_optimizer.basket_frontier.v14`. They retain their separate table and
frontier controllers. M0's ordered competitive-coordinate policy and bounded
basket enumeration ASTs are unchanged. M1's forced-support propagation and
frontier wrapper ASTs are unchanged; the native basket validation and fallback
coverage condition consume the new constraints. Support and heap retain the
original shared 20000-work limit. No runtime ablation flags, race identifiers,
product/colour ontology, paid calls or additional inference attempts are added.
The prior [MULTI policy evidence](../../six-candidate-specialization-update/multi-policy.md)
remains applicable: M0's tight unhinted hidden-need adverse tradeoff is retained
and explicitly tested; this repair does not turn its ordered niche into a
universal discovery policy. M1 retains its separate forced-support work bound.

## Implemented repairs

1. Both legacy upper-budget source verifiers own the enclosing negative
   proposition. The six documented lower-denial sources cannot certify an upper
   spending cap. Independently verified native intervals represent lower,
   upper, equality and inclusive ranges without inventing a ceiling.
2. Both source ledgers retain unowned siblings of actual closed selection acts,
   including verbless demonstratives and `go ahead with` continuations. False
   complete/neutral/answer labels and meaning-only Yes do not withdraw them.
   Actual exact withdrawal and independent fresh purchase consent remain separate.
3. Fence projection no longer parses JSON before the unchanged policy class.
   Raw receipts remain available for accounting. Malformed-message projections
   supply rejectable empty content; they never manufacture a usable contract.
   Empty/malformed choices receive a nonexecutable validation view before the
   same policy check. A billed reasoning token on that receipt stops a pinned
   route; the healthy no-reasoning counterpart can use an existing repair call.
4. M0 effect parsing supports declarative and tool-infinitive message actions;
   M1's native recognizer also accepts the independently failing Post/User form.
   Existing read-before-order and effect-relabel controls remain protected.
5. Registered withdrawal questions show exact source arguments and the original
   reply, without serializing items/rules/predicates. Existing recognition stems
   remain. M0 reserves a fresh approval message before dispatch; M1 keeps its own
   reserve. A schema maxLength failure stops rather than truncating authority.
6. No to withdrawal is not an immediate return: the same actual informative
   answer may separately commit a valid observed-field condition. `No, I need it
   in green` can retain green, acquire the new green offer and obtain fresh
   consent. A bare No still does not clear the original argument.
7. Genuine approximate-source questions may receive a precise same-unit upper,
   lower or range at a new amount. Existing independent hard intervals survive.
   Ordinary unresolved monetary nominals use source-owned closed nominal-slot
   syntax with arbitrary nominal words, not the three published R18 head names.
   Exact actual answers establish their missing comparison. Known lower,
   equality, range, denial, opaque relational residuals and extra duties are not
   silently replaced by an upper answer; exact whole-object correction remains
   a separate authority.
8. Failed local observed-path repair does not terminate merely because the
   approved model is pinned. True pinned-model quarantine and other policy
   stops remain terminal. Present false stock, contradictory repairs, missing
   mandatory facts and affected competitive uncertainty remain blocking.
9. Both controllers can reuse only the demonstrated consecutive, current
   pre-approval physical certificate. Post-approval and post-cart physical
   refreshes remain required. An argument-only withdrawal clears consent and
   repeatable duties without pretending the product request changed and forcing
   an unnecessary new catalog search.
10. M1 caps unchanged cart reads separately from legitimate required detail
    reads. The cap resets on relevant request/store/cart mutation ownership.
    Failed interpretation/read keys can reopen on a changed relevant evidence or
    request revision; unknown support remains unknown.
11. A narrowly typed selected-offer-loss contingency is distinct from global
    preferred-tier infeasibility. It needs a complete supported actual source,
    adjacent tier transition, active selected exact ID/SKU/quantity/request
    revision and a later current physical loss observation. Existing visible
    preferred rivals, unknown higher rivals, hard constraints and global
    objective coverage checks remain active. A trigger label or stockout name
    alone is insufficient. Unsupported/ambiguous public wording remains unknown.
12. A request-dependent actual structured justification interface is filled from
    current viewed facts and literal source evidence, checked against its real
    schema. Missing facts are not invented. Declared typed guaranteed
    invalid-argument/unknown-tool/budget nonexecution outcomes are distinct from
    arbitrary business errors and unknown order effects. Transport acknowledgments
    and `error:null` do not become shopper instructions or purchase permission.

## Native monetary representation

`money_bounds` is a list of independently verified source rows:

```json
{
  "scope": "basket",
  "basis": "basket_payable",
  "unit": "PHP",
  "quote": "total between 600 PHP and 800 PHP",
  "lower": {"value": "600", "strict": false},
  "upper": {"value": "800", "strict": false}
}
```

An item row names its exact `item` key. Its default basis is actual
`unit_price`; `line_payable` needs an explicit line-total source. Basket scope
for multiple items or quantity needs an explicit total/spend/pay source.
A kind word alone cannot choose between two same-kind request items. Supported literal
source comparison operands must belong to verified bounds, a matching existing
financial owner, or a truthful native nonmoney predicate/count owner. The
source-local inventory does not guess currency names: it recognizes actual
comparison operators and literal operands, including `10TOKENS`, prefix units
and inherited-unit ranges. A typed dimension must name its actual field locally
and preserve the actual value/unit/direction; an encompassing predicate quote
or a distant field mention grants no coverage. Exact native item quantities
and question/message limits have separate count ownership. This covers both
headless foreign comparisons and same-unit siblings. The constructor runs the
same comparison inventory even without native `money_bounds`, so a legacy
scalar budget, explicit monetary debt or a completely omitted compiler money
field cannot bypass it. Genuine source-owned nonmoney-only tasks remain live.
The preposition `from` is treated as a range only with two endpoints and an
actual range connective; a numbered warehouse is not a monetary operand. A partial source quote
cannot omit its outer negation or independent sibling bound. This prevents quantity two at
unit price 300 from satisfying a per-unit floor 500 merely because the line
cost is 600.

The legacy scalar budget remains an upper limit for compatibility. A lower
or range is not disguised as that scalar or an arbitrary per-item predicate.
Registered clarification can move only its staged unresolved monetary object;
independent bound rows are retained and final payable/consent evidence invalidates.

## Verification and disclosed limits

[commands.md](commands.md) retains exact commands and development failures.
The initial stable whole-family draft run is retained honestly as 5570 passed,
44 failed and 2 skipped (`family-source.json`), not a passing final result. The
skips were replaced in the new tests by meaningful M0 known/missing-price
controls. The subsequent affected overlay has 2689 passed and two independently
adjudicated old hypothetical-future-tail expectation conflicts. The original
fixtures remain; the coordinator's exact two-case migration now expects direct
closed current deictic consent to complete with one actual question. Eight full
actual-delivery traces separately prove whole quoted withdrawal, fresh consent,
and independently delivered cable retention in [deictic-traces.json](deictic-traces.json).
The six around-only and two future-tail MULTI migrations are coordinator-owned;
this worker changes no existing assertions or historical fixture bytes.

The first proposed final family gate was explicitly interrupted before the
confirmed foreign-unit repair. Its raw output and
[family-source-final-interrupted.json](family-source-final-interrupted.json)
retain 2455 progress symbols, zero observed failure symbols and unchanged input
hashes; this is not a completed or passing suite. The coordinator likewise
preserves its interrupted coordinated source gate.

The final affected source command runs all new MULTI R12 tests, the affected
old alternate/R2/R3/R6/R8/common and full R11/interface contracts, specialist source
parity, and all 25 native specialization cases, with no deselection or skip in
that final command. Its exact invocation, before/after hashes, JUnit counts and
raw output are retained by [run_affected_gate_final3.py](run_affected_gate_final3.py)
and `affected-source-final-3.*`. It is deliberately an affected source gate;
the coordinator's complete rebuilt-artifact run must execute every old and new
node on final generated bytes.

The first completed final affected attempt retained 3261 passed and eight
failed old R8 cases with exact input stability (`affected-source-final-2.*`).
The new literal lexer had misread an article in `below the 30 credits mark` or
`under the 30 credits limit` as a prefix unit. The same issue explained the
coordinator's four old R11 `no more than a 30 credits outlay` failures. The
finite correction extracts the operand after grammatical determiners; it never
changes the complete money operator or trusts a decoded inclusive flag. Native
article/real-unit and compact foreign-unit adverse controls were added. The
final article focus has 390 passed. Its first attempt's two failures were new
positive fixtures that omitted the truthful debt/registered answer required by
the existing nominal protocol; the new fixtures now provide that actual
protocol, without broadening the runtime or editing old expectations.

The native-interval comparison-coverage focused development replay has
434 passed and 352 explicitly deselected. The subsequent all-entry-route
focus has 480 passed and 332 explicitly deselected. These are overlapping
development results, not summed coverage. The earlier failed replay's two compact `10USD`
wrong purchases are preserved in `comparison-coverage-repair.stdout`; literal
spacing normalization repairs that actual defect without a unit dictionary.
The original explicit foreign-total wrong-purchase traces remain in
`foreign-money-operand-audit.stdout`. A bounded legacy-route counterpart showed
the same omission through ordinary and compact foreign units; all four actual
traces with frozen hashes remain in `legacy-foreign-comparison-audit.stdout`.
The first affected attempt was stopped before this authorized same-P0 repair,
retaining `affected-source-final-interrupted.json` and its raw outputs.
The first all-route focus exposed six actual pending-range recovery failures:
its `money_uncertainty` owner has no separate unit key. The correction binds
that owner only to the actual staged budget unit, preserving whole-range debt
and exact correction without granting coverage to a foreign-unit sibling. Typed same/foreign dimension, exact item
quantity and message-count positive controls protect their independent source
ownership.

These are finite source grammars and native mock trajectories. They do not
prove arbitrary natural-language completeness. An opaque comparison, ambiguous
multi-item scope, unknown property/model distinction, unresolved cost or a
source quote too long for the actual message schema still stops. Direct bare
No is not withdrawal; an informative property instruction cannot erase an
unrelated model/delivery obligation. Selected-offer fallback supports only the
verified adjacent transition; it does not certify global absence or optimality.
A repeated-read fingerprint includes the actual observed readback; continually
changing opaque metadata is not claimed to be a universally solved nonprogress
class. Existing step/deadline and inference bounds remain authoritative.

The immutable policy retains an inherited status precedence: a provider error,
truncated finish status or explicit refusal may be rejected before the policy's
reasoning quarantine. This repair preserves those original statuses instead of
masking them or introducing a second validation pass. Such unusable content is
never executed and raw usage is still accounted; universal model quarantine
for every bad-status receipt is not claimed. A receipt without known usage
suppresses specialist escalation, including after a malformed empty choice.

[final-article-source-freeze.json](final-article-source-freeze.json) is the authoritative
current source/test/helper freeze. The older `source-freeze.json`,
`final-source-freeze.json` and `repaired-source-freeze.json` remain historical
pre-repair or native-interval-only snapshots;
`repaired-financial-routes-freeze.json` is the pre-article snapshot. Final source
identities are:

| Candidate | UTF-8 bytes | SHA-256 |
| --- | ---: | --- |
| M0 `multi_optimizer.constraint_table.v16` | 352877 | `4d9102a135ebe38e7ec0738e6c40748d3c4c49da2cf39901e1c049b5b8590a41` |
| M1 `multi_optimizer.basket_frontier.v14` | 268606 | `557240416f25c5e5a39b53e4713faacffb096cd3e9d4c3d132d4017b1da76bec` |

The two approved `InferenceModelPolicy` class AST hashes remain exactly equal
to the starting checkpoint (`1ada900f...` / `357dea69...`).
[native-architecture-preservation.json](native-architecture-preservation.json)
binds unchanged M0 acquisition priority/competitive filtering/bounded basket
search/ordered proof policy and unchanged M1 support propagation/frontier
wrapper ASTs. Sources remain below 900000 UTF-8 bytes. Final committed-input builds, generated-artifact validation,
all-pairs checks, archive preservation and the complete generated test suite
belong to the coordinator after source acceptance; none is claimed by this
family source record.

## Current source references

These line references name the frozen runtime bytes above:

| Contract | M0 | M1 |
| --- | --- | --- |
| Nonthrowing receipt projection | `agent.py:94` | `alternate.py:76` |
| Full money relation and native intervals | `agent.py:215`, `agent.py:251` | `alternate.py:176`, `alternate.py:212` |
| Comparison-unit inventory and source ownership | `agent.py:277`, `agent.py:298` | `alternate.py:238`, `alternate.py:259` |
| Independent local selection arguments | `agent.py:579` | `alternate.py:746` |
| General source-owned monetary nominal | `agent.py:482` | `alternate.py:399` |
| Source-authorized selected-offer loss | `agent.py:1222`, `agent.py:1608` | `alternate.py:1024`, `alternate.py:1705` |
| Grounded structured justification | `agent.py:1718` | `alternate.py:1264` |
| Scoped registered questions and fresh reply | `agent.py:3494`, `agent.py:3864` | `alternate.py:2480` |
| Preserved specialization policy | `agent.py:4191` | `alternate.py:1724`, `alternate.py:1735` |

All paths in this table are under `implementations/multi_optimizer/`.
