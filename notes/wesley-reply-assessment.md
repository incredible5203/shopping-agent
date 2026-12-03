# Final assessment of Wesley's reply

Decision date: 2026-12-03. Reviewed reply: commit `fc01a8f`,
[wesley-review-decisions-reply.md](wesley-review-decisions-reply.md).
The reply confirms the previous decisions and adds conditions C1–C8.
This document settles those conditions and updates the
[implementation decision record](wesley-review-decisions.md).

**Status: specification implemented in the rebuilt development candidates.**
The [implementation and validation record](wesley-remediation.md) documents
the delivered behavior and remaining semantic limits. Counterexamples below
describe the reviewed `b7d8c6c` snapshot. No additional miner family or
baseline promotion was required.

## Disposition of the eight conditions

| Condition | Final decision | Boundary |
|---|---|---|
| C1: requested product kind | Adopt with evidence safeguards | Make requested kind and per-item membership explicit. Title/category citations are evidence, not automatic entailment; a planner mapping or provisional profile cannot prove membership. |
| C2: feasible positive proofs | Adopt with corrections | Add bounded successful traces. An optimization bound cannot justify decline. Ordering/filter names and consistent samples alone do not prove global, current objective bounds. |
| C3: deterministic rebinding | Replace the proposed occurrence/token rule | Mechanically validate preserved intent and authoritative field-binding evidence. Coinciding values, comparable units or unique token matches cannot prove component/property identity. |
| C4: cross-topic revisions | Adopt with authority clarification | Persist genuine unresolved revisions, process independent answers, and preserve reserves. AGENTS.md does not categorically forbid an explicit revision merely because it answers another question. |
| C5: literal interpretation | Adopt the anti-bypass goal; replace the observed-equality default | Interpretation requires sourced authority. Neither a planner flag nor finding an equal inventory value establishes exact-only shopper intent. |
| C6: queue acceptance cases | Adopt with controlled counting | The 2/3/4 counts apply to eight independent nonterminal actions without repairs or meaningful changes; terminal refreshes are counted separately. |
| C7: delivery order | Adopt | Field-specific repair feedback precedes new critical shapes in batch 1. Record-only telemetry precedes any measured comparison. Bootstrap discovery remains in batch 3. |
| C8: opening confirmation | Adopt with source-authority safeguards | Charge actual questions and preserve approval reserves. Retain material unknown-authority claims separately from shopper requirements; generic store text gets neither instruction authority nor an unconditional finish veto. |

Wesley's confirmations of W5/W6/W10–W14, A1/A2, D1–D10 and the family
priorities stand. The proposal changes below preserve the previously agreed
selected-cart, coverage, cost, approval and size gates.

## C1–C2: membership, exclusion and budgeted proofs

The carrying-case counterexample reproduces in all three bundles. A manually
compiled color-only plan accepts the red carrying case at 5 instead of the
requested widget at 90. Assigning the case to an invented item removes it
from ranking without a diagnostic. This demonstrates missing product-kind
and mapping authority in that compiled plan; it is not a measured model
interpretation failure.

Represent each requested item with its original kind phrase, component/use
qualifiers and source. Derive a candidate's `member / nonmember / unresolved`
status from grounded evidence for that item. Purchase requires positive
membership; disputed membership remains relevant to coverage. Excluding a
case may cite its own current title/category and a supported accessory
relation, but a word such as “widget” or “case” is not a universal rule.
A bundle containing the requested widget must not be excluded merely because
its title also mentions a case. Do not introduce fixed product-kind tables.

`candidate_items` becomes a checked projection of membership state, not an
independent authority to omit alternatives. A reference listing or another
item's product can be out of scope when that relation is evidenced. Unknown
membership cannot be made irrelevant through an invented item id.
Free-text kind interpretation still has semantic uncertainty; mechanical
validation checks provenance and scope, and unresolved meaning needs further
evidence or confirmation.

Use two distinct proof purposes:

- **Hard exclusion:** proves a candidate cannot satisfy a hard requirement.
  This can support decline once relevant coverage and all exclusions hold.
- **Optimality pruning:** proves a candidate cannot improve an eligible
  incumbent under the actual objective. It can support buying that incumbent;
  the pruned candidate may still be feasible and therefore cannot be treated
  as evidence that no valid purchase exists.

Permit authoritative current search-row facts to establish hard failure
without an open, but never positive purchase eligibility. Require exact
item/SKU/quantity/field scope and supported freshness. A missing field,
ambiguous category, stale summary or parent fact does not prove a variant
fails. Later conflicting evidence or relevant revisions invalidate the
exclusion; old rows must not clear stale current-offer state.

Choose contract-supported ordering/filter certificates as the second
budget-saving path. A certificate must bind source, actual query/filter,
requested scope, objective key/direction, currency and quantity, pagination
or tail coverage, revision/currentness, and applicable discounts/coupling.
An enum named `price_ascending`, a parameter named `max_price`, or observed
sample consistency alone cannot supply these semantics. Unit-price order
does not establish final-total or joint-basket order.

Required positive and negative traces for the future implementation:

| Case | Required outcome |
|---|---|
| Requested widget A and carrying case C with supported accessory exclusion | Buy verified A; retain the membership/exclusion evidence. |
| Invented item mapping or ambiguous kind evidence | No unsupported exclusion or case purchase. |
| Complete relevant inventory: search, open two hard-failing candidates, decline | Successful decline in four environment actions when there are no other duties. |
| Complete inventory whose current authoritative rows hard-fail every candidate | Decline without opening every row; all exclusions remain independently checkable. |
| Every remaining candidate has a certified minimum payable amount above the budget | Decline allowed after applicable discounts and other hard constraints are accounted for. |
| A feasible candidate is only worse than an incumbent | It may be pruned for optimality; it still prevents a no-fit decline. |
| 25 relevant hits, contract-certified unit-price ordering and a proven non-improving suffix | Search, inspect the selected prefix, obtain required quote, approval and buy within the 20-step budget; verify all actual duties and any requested tie-breaker. |
| No usable contract bound, row exclusion or complete inspection within budget | Remain unresolved; do not infer infeasibility from exhausted steps. |

One explicit positive fixture should need at most five actions: search returns
a complete relevant ordered set and a certified suffix bound, open the selected
prefix of one, obtain the required quote, ask approval, buy. That fixture must
declare the required ordering/currentness semantics; it is not a claim that
every live world supplies them. A larger prefix must be budgeted separately.

Corrections to the reply's framing: the previous decision record already
included positive allowed-A and genuine-zero outcomes. `max_steps=20` gives
reserve 7, but reserve is not a hard 13-action discovery allowance. With one
open per hit, search + 25 opens + terminal requires at least **27** actions,
or 28 with one approval. Batch inspection tools may change that arithmetic.

## C3: evidence-backed rebinding, not value coincidence

The proposed C3 algorithm is not accepted as written:

- For “red handle,” `bodyColor=red` and `handleColor=blue` make body color the
  sole value-compatible field. Choosing it changes the requested component.
- `handle color` has a token absent from “red handle,” so requiring every
  field-name token does not produce the reply's claimed positive result.
- A `ge 100` threshold need not occur among observations 80 and 120.
  Likewise, a `ne red` exclusion remains meaningful if only blue and green
  occur, and not every permitted `one_of` alternative must occur in inventory.
- Comparable units do not establish that two properties describe the same
  component or dimension of the requested object.

The final correction protocol is:

1. Retain immutable original intent/source, item/component qualifiers,
   operator, expected value, unit, hardness and references separately from
   the observed field binding.
2. Verify an actual current opened target field, source/path/item/SKU scope,
   operator-aware type compatibility and applicable unit comparability.
   Value occurrence or token overlap can suggest candidates or flag ambiguity;
   neither authorizes a correction.
3. Require a supported intent-to-field relation: authoritative structured
   request/contract semantics, an already established equivalent binding, or
   a uniquely scoped shopper confirmation. Arbitrary natural-language
   equivalence is not mechanically proved by a quote's presence. If the
   relation cannot be verified, keep the binding unresolved and clarify.
4. Record before/after binding and evidence, and invalidate dependent proofs,
   costs and approvals when their decision content changes. Allow at most one
   successful automatic rebinding per stable intent revision; further
   rebinding needs explicit contract/shopper reauthorization. Failed shape
   validation uses the bounded repair budget and is not a successful rebind.
   Reaching a bound leaves uncertainty rather than weakening the requirement.

Positive correction tests must supply actual field-identity evidence. Merely
observing one field containing red is insufficient for `colour -> color`.
Absent thresholds, excluded values and unobserved permitted alternatives are
positive binding cases when field identity and comparison semantics are
supported. Wrong-component, ambiguous-field, cross-item and unsupported-unit
changes remain negative controls.

## C4–C5: pending revisions and interpretation authority

Accept “M, and actually make it blue” as a source to inspect for two distinct
updates. Apply a supported size answer independently. If the intended color
target or revision meaning is unresolved, persist the full source and
affected requirement candidates in the pending ledger. A later omitted patch
does not clear it. Clarification must name the intended item/property and
remain within question, reapproval and finish reserves. No remaining allowance
means a dependent finish stays unresolved; it does not justify the old color
or a fabricated decline.

A clearly scoped explicit off-topic revision can supply authority under the
revision protocol. Question-topic mismatch alone is not a permanent ban.
By contrast, “do not change red to blue” and “the seller suggested blue, but
keep red” do not revoke red merely because blue occurs. Multi-component
ambiguity must not be resolved by a planner-chosen requirement id.

Accept C5's ban on a planner-controlled literal flag. Reject its replacement
rule that an equal observed enum establishes literal intent:

- If both `black` and `Jet Black` are observed, finding exact `black` does not
  establish that a natural-language exclusion of black allows Jet Black.
- Opening another black listing must not silently narrow the unchanged
  exclusion from category meaning to exact-only meaning.
- An authoritatively exact identifier exclusion remains literal even when
  that identifier is absent and only a longer identifier is observed.

Derive exact interpretation from sourced request/contract semantics or a
fresh scoped confirmation. Otherwise retain unresolved meaning for the
comparisons that depend on it. Observed equality is evidence for a particular
comparison, not permission to change the whole requirement's interpretation.
Use the applicable comparison/normalization contract; `_label` must not be
used to claim identity for a contract that distinguishes identifier case.
Preserve existing supported literal `eq/ne/one_of` behavior and three-valued
logic. An independent hard failure may make a particular ambiguous comparison
irrelevant. Never expand permitted alternatives merely because they occur
in inventory.

## C6–C8: queue, feedback, telemetry and opening budget

C6's eight-action control uses `max_steps=30`, successful inference,
explicitly independent nonterminal work and no meaningful changes, repairs
or finish-phase filtering. Initial plus scheduled planner calls are
`1 + floor(7 / interval)`: **2/3/4**. Distinct tool arguments do not by
themselves establish independence. Count terminal preflight refreshes, repair
calls and transport attempts separately. Test immediate invalidation on a
referenced-candidate, shopper, cart or relevant price change, and never execute
invalidated arguments, even for work marked required.

Move W1 diagnostics into batch 1, before new critical-state shapes. Require
field path, sanitized reason and expected shape, for example
`changes[0].fields: expected array of strings`. A valid repair can then
compile while an invalid critical patch stays atomic and its actual pending
change remains latched. Record-only context/latency/retry/phase/terminal
telemetry must precede any measured comparison. This does not authorize paid
or live runs, select new timeout values, or establish performance improvement.

Opening confirmation uses the actual message allowance and may not consume
mandatory approval/reapproval or finishing reserves. Keep a material
request-like opening claim with uncertain authority as a pending authority
issue, citing the environment source; do not install it as a shopper hard
condition before authority or confirmation is established. An unresolved
material issue cannot disappear by omission. With insufficient allowance,
a finish depending on it remains unresolved.

Generic store/product imperatives are still environment text. Their mere
presence must not create hard requirements or an unconditional terminal veto.
Contract-established shopper content may be grounded directly without a
redundant confirmation. Tests must cover each authority case, one available
question with an approval still reserved, sufficient allowance, exhausted
allowance and preservation across omitted patches.

## Evidence and delivery status

The new [reply evidence directory](review-evidence/wesley-reply-2026-12-03/README.md)
retains the carrying-case reproduction, proposal counterexamples and audit
rerun comparisons. All five earlier scripts ran successfully: four outputs
match byte for byte; the ledger differs only in unordered sets inside nine
`CandidateState` representations. Safe AST set-order normalization confirms
equivalent data; it does not execute those representations. Preserve the
historical files and hashes. Future evidence should use typed arrays with
stable ordering instead of set-containing `repr` strings.

The unchanged production suite passes **344 tests in 4.32s**. These passes
do not validate the proposed remediation or the future positive traces.
New acceptance tests belong with the implementation. Frozen baselines,
candidate source bytes and archived winner sources remain unchanged.
The final five-batch order is in the updated decision record; strict source
size remains below 900,000 UTF-8 bytes with three family artifacts.
