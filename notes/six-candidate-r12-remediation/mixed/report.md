# R12 MIXED remediation

Status: corrected focused and complete source-family validation have passed on
frozen source bytes. Final generated-artifact acceptance belongs to the
coordinating delivery gates. The failed first complete family run and all of
its raw output remain preserved.

## Scope and implementation

The reviewed input is commit `690fe2a`, whose MIXED delivery is the unchanged
v15/v13 reviewed at `4ff492d`. Exact initial hashes and model-policy ASTs are in
[before.json](before.json). Only the two native implementation inputs, a new
R12 test file and this new evidence directory are owned here. Root owns the
four disclosed range-expectation migrations, identity selectors, builders,
generated artifacts and commits.

The candidate identities are X0 `mixed_adaptive.orchestrator.v16` and X1
`mixed_adaptive.transaction_workflow.v14`. Neither is a promoted baseline.

- X1 floors current offer evidence on dispatched mutation lines even when the
  result omits cart rows. Correctly bound `added` facts can update their actual
  stock and price; wrong targets cannot. Historical `price_at_add` never pays
  the current-price debt. Numeric stock is compared with exact required shared
  quantity. Current cart/payable and postapproval freshness remain separate
  final gates, including tasks without a consent duty.
- X1 projects malformed inference structure into a non-executable validation
  view before the unchanged policy runs. Original usage, served model and
  choice status survive. Malformed messages and missing/empty/invalid choices
  therefore cannot skip receipt accounting or usage-based thinking quarantine.
  No executable content is fabricated; invalid originals still reject.
- X1 computes pending cart/quote/process/consent/refresh costs from native state.
  If a redundant read is declined by the reserve guard, bounded runtime
  recovery can choose a grounded finishing prerequisite. At most four isolated
  recovery choices are validated; the existing optional four-choice controller
  and its ordinary live recheck remain unchanged. A feasible basket prevents
  spending remaining messages on another candidate's membership.
- Membership/meaning recovery is rooted in the original proposition, revision
  and relevant evidence rather than replaceable reply source IDs. Unknown or
  repeated responses remain pending; this is a resource bound, not consent.
- Both engines stage source-owned approximate targets before approval even
  without special decoder metadata. A complete registered same-unit cap/range
  may specify another amount. Its decoded center is not source authority for a
  hard upper limit. Independently sourced hard upper/lower/equality/range
  relations remain checked, and fresh required permission is obtained after a
  real clarification. Nominal known caps retain their conservative restriction.
- Monetary restatements account for an explicit complete financial frame and
  harmless existing discourse productions. An unowned seller, delivery,
  quantity or extra-product tail cannot disappear. Literal unit and fresh
  question scope remain binding.
- Both controllers separate typed delivery metadata from a unique actual
  shopper reply. Null error, delivery status and nonnegative question counters
  are metadata only in the validated envelope. Conflicting replies, real
  errors, acknowledgements alone and substantive unowned siblings never grant
  permission. A supported nested reply is handled through the actual message
  result channel, rather than inventing a product instruction channel.
- Registered withdrawal questions use short natural text while keeping the
  exact source units/proposition internal. A complete no-added-condition
  explanation can answer that actual question; generic meaning Yes cannot
  erase an independent argument. A genuine refusal supplying one uniquely
  observed nominal property can retain it as a new hard condition. Other
  requirements remain and a later independent approval is still necessary.
- X0 normalizes omission-equivalent optional no-op records, retaining previous
  commitments and rejecting mandatory missing/invalid proof. Singular add-tool
  semantics use the complete declaration and parameter shape; contradictory
  multi-unit clauses defeat implied-one inference. Quantity absence alone is
  insufficient. Already grounded named-kind evidence avoids a redundant
  membership question. The existing automatic observed-field policy already
  excludes explicit fields; explicit sourced revision questions remain valid.
- Both controllers have an optional typed selected-offer-loss trigger distinct
  from global preferred-tier absence. It requires the exact source conditional,
  affirmative alternative permission, actual selected SKU/quantity, current
  revision and later actual stock loss. It licenses only tier 0 to tier 1,
  preserves source-retained same-field conditions and all hard rules, and does
  not prove global cheapest/no-fit or hide a visible preferred rival.

The accumulated native prompt fragments are consolidated into one protocol
block per controller. The monetary clarification exception and typed fallback
contract agree with the new runtime behavior. Shopper questions contain no
ledger/action JSON. All existing model roles, approved pins, attempts, billing
and non-thinking policy ASTs remain frozen. No paid token saving is claimed.

## Native comparisons and focused evidence

[compare_native.py](compare_native.py) exports exact own-miner Git controls
from `690fe2a`; [controls.json](controls.json) records their original bytes.
These are our own reviewed implementations, not archived winners. The decoder,
world, arguments and scoring remain the same for each old/current pair.
[The initial comparison](native-comparison.stdout) is development evidence
bound to the provisional hashes in [freeze.json](freeze.json). The same helper
was rerun after the finite contract corrections below; the authoritative native
comparison for the current source checkpoint is
[native-comparison-2.stdout](native-comparison-2.stdout), with 26 individually
source-hash-bound rows and empty stderr.

| Actual native scenario | Reviewed behavior | Corrected candidate behavior |
| --- | --- | --- |
| Ordinary task, 7/8 steps | Stops after 2/3 actions | Eligible order in 7 actions, one question |
| Late alternative discovery, 11/12 steps | Stops after 7 actions | Eligible alternative in 11 actions, two questions |
| Ample ordinary/recovery budgets | Eligible orders in 7/11 actions | Same 7/11 actions and 1/2 questions |
| Added-only stock loss | Unsafe old selected-SKU order | Alternative order; no stale purchase |
| Added-only price rise | Unsafe old selected-SKU order | Conservative stop; no stale purchase |
| Repeated uninformative membership reply | 26 questions in 30 actions | Three questions, no order |
| Two precise approximate-budget answers, both engines | Stops without order | Exact eligible order after clarification and separate approval |

These are controller comparisons using scripted interpretations. They are not
an official strategy leaderboard, paid-model quality measurement, frequency
estimate or measured token/cost saving. X0's interacting observed-field
scheduler and X1's `choose_action`/`progress` method ASTs remain unchanged.

The earlier stable focused gate [focused-final.json](focused-final.json) has
245 passes and zero skips, but predates the complete-family corrections below.
The corrected stable gate [corrected-focused.json](corrected-focused.json)
has **513 passes, zero failures and zero skips**. It includes the entire old
R10 contract file, the prior direct-buy finishing controls, replacement-member
reserve controls, the new R12 cases, native specialization and source parity.
Before/after hashes and the exact command, environment, raw-output hashes and
exit status are retained by the create-once [run_gate.py](run_gate.py) records.

Current native implementation anchors are X0 `effective_budget`/approximate
staging at lines 2650/2664, `selected_loss_contract` at 3057, informative argument
retention at 3323, stable dialogue roots at 3490, optional cleanup at 4601 and
whole-description cardinality at 5932. X1 receipt projection is at line 421,
selected-loss validation at 992, actual completion reserve at 1076, informative
retention at 2216, dispatched mutation ingestion at 2405, bounded finishing
recovery at 2477, stable dialogue roots at 2543 and approximate staging at 2759.
These are references to the frozen sources, not generated bundle line numbers.

## Development failures and acceptance boundary

All preliminary outputs are retained under their distinct names. In particular:

- The first 91-case new gate passed; later resource coverage exposed a genuine
  7-step liveness regression in the draft recovery selector. It asked another
  candidate's membership after a fully feasible basket already existed. The
  bounded selector now prioritizes a feasible finishing chain instead.
- A 725-case intermediate run had 724 passes and that one new resource failure.
  Sources changed during that developmental run; it is not final stable evidence.
- Full-source recovery initially used a current-row step for a partial stock
  event. Coordinate-specific stock freshness now distinguishes actual loss
  from an unreported price/stock coordinate.
- A no-loss negative fixture originally demanded no order at all. The correct
  invariant is no unauthorized lower-tier order; purchasing the still-eligible
  original preferred item is legitimate. Only the new fixture was corrected.
- An early blanket skip for explicit already-bound-field questions broke four
  old scoped-revision cases. It was removed. Existing automatic optional-field
  filtering remains; no old assertion changed.
- The first complete family gate identified a direct-buy reserve regression:
  the draft counts one final step when an exact approved direct-buy scope still
  needs its mandatory postapproval read. The seven old positive/negative scope
  controls retain their original two-step guard semantics after correction.
  The reserve now owns an actual cart or an exact current approved direct-buy
  scope; unapproved, wrong-ID, wrong-SKU, quantity, epoch and optional-read
  negatives still cannot borrow that scope.
- It also identified two old regular whole-source withdrawal wording controls.
  Exact argument registration must coexist with the old legitimate regular
  withdrawal path. The correction retains exact internal registration while
  preserving regular nonintroductory wording. No old expectation was migrated.
- The tenth failure was an unconfirmed replacement candidate's potential
  approval message. Required read steps follow the active eligible frontier,
  while the message reserve still retains that actual replacement possibility.
  The original contract passes unchanged.
- Initial `procedures:null` must not become an empty duty list. No-op null
  cleanup is restricted to an already compiled request; the new native initial
  null control stops before a purchase, and a later no-op null preserves its
  previously committed approval duty.

The first full-family record [full-family-final.json](full-family-final.json)
is stable but failed: **3505 passed, 10 failed, zero skipped**. It is prior
checkpoint evidence, not acceptance. Every failed node is included in the
513-case corrected passing gate. The separate corrected full-family gate
[full-family-corrected.json](full-family-corrected.json) passed **all 3517
cases, with zero failures, errors or skips**. It covers every current
`tests/test_mixed*.py` file, including the complete prior R3 matched-payable
controls, all old behavioral contracts, source parity, native specialization
and the new R12 tests. Its recorded before/after inputs are identical, its
stderr is empty, and pytest took 542.46 seconds (549.71 seconds including
runner overhead). It used `ORO_PARITY_ARTIFACTS=0`,
`PYTHONDONTWRITEBYTECODE=1` and
`PYTHONPATH=/tmp/oro-private-test-deps`; no node was deselected to obtain this
result. Root-owned authorized expectation migrations remain separately bound
by the global specification-migration inventory.

The read-only equivalent cross-family audit
[read-only-cross-family-audit.stdout](read-only-cross-family-audit.stdout)
contains twelve actual-entrypoint traces on these same frozen sources. Both
controllers reject financial-only `at most 30 credits` at purchase approval
despite a dishonest typed accept record, preserve valid exact-payable
`Yes, 30 credits is fine.`, and block a second omitted `10 USD`/`10 tokens`
financial bound in the original request. A valid financial answer to the
registered money question remains distinct from purchase permission.

## Frozen source contract

[freeze-corrected.json](freeze-corrected.json) binds all owned Python inputs:

| Input | SHA-256 | UTF-8 bytes |
| --- | --- | ---: |
| X0 v16 | `7f0e7995d71d915c9a2632d65cfc63c060d1ef6231fa1762ce0bc0cef5802286` | 519124 |
| X1 v14 | `3f86bfe10693b07455723d0c65fcaf640d2e6e6706a2db5271fcf6df0ef07ffe` | 268524 |

Both `InferenceModelPolicy` class ASTs are exactly equal to the reviewed Git
control. X0 `schedule_observed_question` and X1 `choose_action`/`progress` method
ASTs are also exactly equal. Both sources are below 900000 bytes without
compression, encoded execution or padding. The native policy distinction is
retained; the observed gains above are mandatory workflow/interpretation
repairs, not evidence that either optional niche has improved overall.

## Finite limits

The selected-offer trigger accepts a finite source grammar and the immediately
permitted first transition. Unsupported/global/ambiguous contingencies remain
unknown; event labels alone prove no catalog exhaustion. A named retained field
must be represented by its actual native condition, not a title ontology.
Informative automatic argument retention currently requires one uniquely
observed nominal value and one source item; numeric-unit ambiguity, multiple
possible fields or independent tails remain pending. Transport schemas are
validated, not universally guessed. Questions are shorter and omit internal
JSON; arbitrary short message limits are not guaranteed to fit an exact source
withdrawal, and a schema mismatch remains a conservative stop. The added-price
comparison still stops if the scripted planner retains the unaffordable old
cart line instead of supplying a valid replacement chain. A fresh read does not reserve external
stock or lock future prices. Unknown business effects retain the existing
barrier against repeating a possibly executed purchase.

No network, paid inference, live practice, registration, submission, push,
winner execution, build or baseline promotion was performed by this worker.
