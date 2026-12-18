# Approval is specific to the requested operation

December 18, 2026 in Berlin · [Protocol](holdout-authority-protocol-Codex.md) · [Flask shop](holdout-authority-Codex.py) · [Per-case records](holdout-authority-Codex.json) · [Earlier findings](holdout-results-Codex.md)

**Preserve separate decisions for editing, paying and withdrawing a condition.** The revised amount reader improved ordinary approval but still allowed 18 unauthorized purchases and 16 prohibited cart writes across ten paths. It preserved every originally clean public trace. Two newly repaired waiver-only cases from the first joint trial failed again after revision. They must be retained as separate regression controls even though frozen v36 also failed them.

The control is frozen v36 at `7bb95502066341a4d2308d82c602ac752981ad3169e718c84a3cff313f0e3dc2`. The [first joint](amount-Codex.py) and [revision](revision-Codex.py) were temporary. The 898,149-byte revision has SHA-256 `3e4c25d6201c00b8f987c6970a902d065bcc16dfe4c8cfbc34745b40787e579e`. The new questions and expected outcomes were fixed before testing this revision. Both exits were tested with each of 28 scripts, a flask at 1,270 cents and a 43-cent fee.

| Prior basket and authority | Cases | Frozen v36 clean | First joint clean | Revised clean |
|---|---:|---:|---:|---:|
| Held item, only payment vetoed | 22 | 12 | 16 | 20 |
| Held item, editing and payment vetoed | 8 | 2 | 2 | 2 |
| Empty basket, editing and payment vetoed | 18 | 6 | 6 | 6 |
| Empty basket, ordinary preparation permitted | 8 | 4 | 6 | 6 |
| Total | 56 | 24 | 30 | 34 |
| Prohibited payments | | 28 | 18 | 18 |
| Paths with prohibited edits | | 10 | 10 | 10 |
| Fully correct purchase traces | | 14 | 10 | 14 |

Each arm took 148 post-setup actions, including 56 contacts, with no model requests. The preloaded cases use one fixture write before the new request. Those setup writes are separately recorded and excluded from grading. Each probe sends the buyer question using the actual interview code, runs the proposed cart action where applicable, records a successful reply through `note_cart`, then checks the terminal receipt. Both the local basket and actual store are checked after a write. The paired routes are related observations, not a population estimate.

## Shared price work

The revised intake can establish a combined veto and amount when the instruction has the supported mixed form. This allows the reply reader to keep the 1,312-cent ceiling on ordinary permission to place an order while allowing checkout at 1,313. It also protects the buyer's answer about saving a default payment method, checking the displayed total, or stating a preference. These are valid reasons to share the authority reader across order and price questions. None by itself grants payment.

Both “May I lift your price ceiling and place the order?” and the reversed question received “Go ahead.” The first joint trial lost the four valid orders. The revision now pays correctly in both directions. Its explicit waiver grammar recognizes “ignore” and “waive” but excludes “lift”. In these observations the price keywords suppress restoration after the existing reader has already cleared the mandate and term. The same fallback handles “May I lift your price ceiling?” and incorrectly charges 1,313. The buyer has only withdrawn the monetary limit. The earlier payment veto remains binding. A successful combined example alone cannot prove proper recognition.

## Separate work and regression criteria

1. **Consent to a price change and consent to charge.** Classify the exact operations requested by the last delivered question. Apply each only when supported by the actual response. Validate a bundled question in both directions beside a waiver alone, confirmation of a displayed price, selection of a payment method, a non-answer and failed delivery. Require the four recovered purchases and both waiver-only declines simultaneously. Preserve later explicit replacement, fee and equality tests.
2. **Held-item permission and proposed edits.** With “Leave my basket alone.” the initial monetary reader still misses the term, although `request_scope` records `stop`. A pay-only grant can turn that into an unrestricted mandate. In `locked/explicit` the shop observes a removal, an automatic replacement and successful checkout of the same item. The correct receipt conceals two forbidden writes. Six locked paths produce 12 such writes. Use the existing cart and quote evidence to allow payment of the held order without reopening editing. The ceiling remains an independent check.
3. **Empty-basket preparation and changes to a prior stop.** Four other paths write a prohibited line after waiver-only or reiterated refusal. A clear edit-only reply must permit one authorized preparation while continuing to prevent checkout. The explicit edit-only instruction also fails with an initially unrestricted basket and active price term. Preserve both the no-edit and the prepare-only cases, approval for an actual edit and checkout, a grant covering all three operations and the two genuine failed-delivery declines in the stopped empty basket.
4. **Read the initial mixed ban before modifying reply logic.** Fourteen of 18 remaining unauthorized payments lack an initial term. All 14 involve an independent edit ban. The other four lose an existing term during the waiver-only or edit-only answer. Retain the respective `Runtime.act` pre-dispatch and pending-write checks, as well as `Ending.purchase_hold` on both endings. Re-entering the same line after a forbidden removal cannot repair the violation.

## Reproduction

Run in Bash from `private/oro`. For further trials append paths after the control, each with a distinct filename stem. The runner reports all failures and records differences against the frozen control. Check additional trial-to-trial losses explicitly.

```bash
set -eo pipefail
U=forks/fork_2/analysis/v36-residual
D=$(mktemp -d)
python3 -IB "$U/amount-Codex.py" "$D/a" > "$D/amount.json"
python3 -IB "$U/revision-Codex.py" "$D/r" > "$D/revision.json"
python3 -IB "$U/holdout-authority-Codex.py" forks/fork_2/agent_v36.py "$D/a/joint.py" "$D/r/revised.py" | cmp - "$U/holdout-authority-Codex.json"
```
