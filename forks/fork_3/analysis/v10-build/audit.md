# D20 checkout observation

December 16, 2026 · [Registration](../v10-plan/README.md) · [Reader](audit.py) · [Ledger](out/audit.json)

**Open.** The offline histories do not validate a general exclusion for an uncertain price or an unidentified sold line. These checks cannot clear selection.

## What was measured

The pinned [repair](../../agent.py) determined the historical actions. A separate instance of the proposed policy evaluated each visible prefix using a detached copy of the repair's controller state. It retained its own receipts, incidents and interpreted shopper revisions. It never chose a repair action. The actual proposed agent then ran on the same recordings. Both agents also ran with only the input and output recorder. Within each agent all 104 checkout histories and all 22 earlier basket histories matched their controls, including model requests, mismatch positions, store actions and observations, charges, endings and verdicts.

The [archived player](../v8-recovery/archived.py) uses the recorded answer only when the complete model request matches. The observer checks JSON types and hashes each request, response and store envelope in chronological order. This includes the session binding, the step and the typed action. A repeated transmission with the same envelope and a replayed response are separate observations. Neither creates a second purchase. An actual retry follows a definite refusal or rejection and uses a new step. There were no transport replays or unresolved deliveries here. The two recorded KL model reservation refusals are separate from store refusals.

The reader decodes dedicated and shared order operations from the public replica contract and checks each against the replica's canonical stream after playback. It tracks model proposals, direct calls, separately reviewed orders, preflight reasons, suppressed calls, visible refusals, accepted items and charges. A model decline can lead to a separate review before a new order decision. Count the resulting order once. Proposal, call and preflight counts overlap. A repeated check at the same prefix earns no extra exposure.

Each entry in `episodes_audited` contains both chronologies, the first divergent exchange and comparisons by step. A `state` key indexes `states` for line quantities, prices, receipt terms and revision, active limits and their comparators, evidence for stock and price warnings, approval and duty status, pending writes and reserves. A positive goal number identifies the controller's item, zero covers the basket or all units, and a negative number records ambiguous ownership. The observer preserves the original parsed limits alongside the effective scopes. They show what the controller inferred. They cannot establish that it read the shopper correctly.

For a comparable purchase the candidate must reach a preflight at the same step after the same typed exchanges. The reader compares the intended and decoded action, all recorded state fields and the observed block and reasons. A missing preflight remains incomparable. `preflight_parity` covers realized orders only, while `by_phase` includes earlier refused and rejected purchases. The denominator for a graded D20 exposure is a realized repair order with an independent, known replica verdict. Only the accepted order can receive its grade. Unjudged orders and incomplete histories remain unknown. Ground, sold line and fault attribution enter only after playback. The shopping agent sees only the ordinary playback inputs.

## Interpretation

Require a specific disqualifying fact and more graded failures than passes among orders exposed to that check alone. `signals` separates every condition into all exposures, overlaps and isolated cases. `failure_majority` is arithmetic only. An unidentified stock warning does not identify a sold line. A goal-budget warning can come from an unresolved owner. Check the actual scope and amount before attributing an overrun. Zero observations provide no validation. The repair histories include no due approval or consent exchange at the order gate, so they cannot establish consent safety. Retain the independent message and transport tests.

The graded reference has 87 accepted checkout orders across 104 histories, with 46 passes, 38 failures and three unknowns. Separately, the 22 older basket orders have 11 passes and 11 failures. The 98 checkout refusals and two empty-cart rejections in repair playback carry no order verdict. Store calls from unmatched histories remain in the chronology. The paired comparison of exposed orders can have a smaller denominator than the repair verdicts.

## Reproduction

Run in `private/oro` with assertions enabled. Use the exact staged candidate and its independently registered digest. Choose a new output file. The reader fails on a source mismatch, playback error, changed control, disagreement on a common prefix or a discrepancy between the proposed and observed candidate checks. A successful exit still permits incomplete comparisons and failed D20 conditions.

```bash
set -eu
D=forks/fork_3/analysis/v10-build
T=$(mktemp -d)
python3 -I -B "$D/audit.py" "$CANDIDATE" "$SHA256" "$T/audit.json"
cmp "$D/out/audit.json" "$T/audit.json"
```
