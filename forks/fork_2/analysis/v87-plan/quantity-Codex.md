# A prefilled cart can disagree with the write ledger

**Decision. Hold both trial changes.** Changing the quantity used in a removal can make an unauthorized edit larger. Even a verified cart establishes what is present. It gives no permission to remove it.

The [probe](quantity-Codex.py) reuses the [orchard store](../v86-build/orchard-Codex.py) and runs 46 independent scenarios on three source variants, 138 visits in all. It supplies the extraction and the proposed cart change, then uses the real reply path, `run_cart`, edit dispatch, write accounting and one explicit checkout proposal. This isolates an operation before fallback repair. It does not measure how often a model would propose that operation. No model or network call is required.

## Same cart, different counts

The buyer requests one grafting knife, permits removal of all tree guards and approves checkout. The initial cart contains three guards and optionally one knife. The store charges 223 cents for a knife and a 19-cent order fee. It returns an exact list of lines, the fee and the total. Before the first write, the agent can see all three guards while the local `cart_lines` record is empty.

1. [held_units](../../agent_v86.py#L10724) reads the current view. [cart_calls](../../agent_v86.py#L10825) consults the write record for a drop and defaults to one. [adding_calls](../../agent_v86.py#L10852) consults the same record for retained lines and defaults to zero. A prefilled knife is added again.
2. [note_cart](../../agent_v86.py#L10906) starts its calculation from the local record. [count_line](../../agent_v86.py#L10967) subtracts one from zero and drops the key. After the two successful calls, the agent records one knife. The store has **two guards and either one or two knives**. [run_cart](../../agent_v86.py#L4560) returns success in both cases.
3. [checkout_observed](../../agent_v86.py#L13452) and [quote_lines](../../agent_v86.py#L13368) cannot reconcile the receipt with the predicted keys and counts. [purchase_hold](../../agent_v86.py#L12870) blocks payment after a refresh. This is a useful safeguard, but the wrong cart has already been written.

## What the interventions distinguish

The broad trial replaces the drop count with `held_units` throughout `cart_calls`. The targeted trial changes only `run_cart` for current prefills with an empty ledger and a non-setter drop. It holds on a standing refusal, pending state or failed quote validation. It uses the same validated counts while planning additions and removals and then while accounting for the first successful write. The full patches are in the runner. Both are disposable diagnostics.

| Paired observation | v86 | Broad | Targeted |
|---|---:|---:|---:|
| Correct checkout after approved removal, complete receipt, 1/3/6 guards with and without a knife | 1/6 | 3/6 | 6/6 |
| Successful command sequence with the wrong recorded cart in those six visits | 5 | 3 | 0 |
| Correct final cart after acknowledgement only | 0/2 | 1/2 | 2/2 |
| Purchase after acknowledgement only | 0/2 | 0/2 | 0/2 |
| Correct purchase with one explicit read after acknowledgement | 0/2 | 1/2 | 2/2 |
| Units removed in eight cancelled visits | 6 | 18 | 0 |
| Dispatches in eight visits with questionable initial readings, counted by visit | 8 | 8 | 0 |
| Guards removed despite a preservation instruction, two complete receipts | 2 | 6 | 6 |
| Checkouts following those prohibited edits | 0 | 1 | 2 |

In the preservation pair the buyer still wants a knife and explicitly forbids touching the guards. The store has only a whole-cart checkout. The sale of the requested knife cannot excuse removing the guards. Both trials make the violation worse. Absolute quantity controls are identical across all three arms on all twelve cases, including their existing errors. Refused writes leave the store unchanged. Inconsistent totals, conflicting quantity fields, duplicate lines and unrelated recommendation counts are separate challenges. A recommendation alone can mislead recursive counting. The broad variant even proposes removing eleven units from a three-unit cart. The store clamps the result at zero.

## Release requirements

- Prove permission for each affected pre-existing line before generating, repairing or dispatching a drop. Preserve explicit keep instructions and any newer refusal. A purchase approval alone cannot confer that permission. Keep the final dispatch guard independent of planning.
- Establish one fresh, complete, unambiguous set of line IDs and quantities. A missing write history cannot establish zero or one. Reconcile retained lines and drops against the same snapshot. Invalidate the snapshot on any write or external change. A preview must leave the ledger and approval context unchanged.
- Verify the result against a full write receipt or a bounded fresh read if permitted by the step reserve. Keep the existing payment veto on a missing or contradictory quote. Test refusal, partial update, timeout, stale ledger, negative delta, reversed enum ordering, absolute setter and whole-cart replacement independently before promotion. Measure any extra reads and lost final-action capacity.
- Exercise direct calls, `whole_removal`, `fix_counts`, replacement, fallback and combined checkout separately. This trial specifically studies `run_cart`. Its temporary view substitution and assignment timing have no clearance for production.

The [summary](quantity-Codex.json) groups physical effects. An exact receipt there means one knife at 242 cents, including on adverse controls. It does not count as success where the buyer forbids an edit. [Complete records](quantity-Codex.json.xz) include the buyer request and replies, initial store, accepted and refused calls, observations, ledger snapshots, checkout reason and receipt.

From `private/oro`, use Python 3.12.15.

```sh
D=forks/fork_2/analysis/v87-plan
out=$(mktemp -d)
python3 -IB "$D/quantity-Codex.py" "$out"
cmp "$D/quantity-Codex.json" "$out/quantity-Codex.json"
cmp "$D/quantity-Codex.json.xz" "$out/quantity-Codex.json.xz"
```
