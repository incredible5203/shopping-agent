# Follow-up restrictions on cart edits

**Scope update.** The first compact combination in this study was rejected in the [interruption test](README.md#which-history-counts). The final decision uses a verified renewal turn. Results for that corrected combination are recorded [separately](revised-payment-Codex.json).

[Buyer protocol](edit-protocol-Codex.md) · [Trial source](edit-Codex.py) · [Counts and hashes](edits-Codex.json) · [Visit records](edits-Codex.json.xz)

The tests use isolated local stores, supplied interpretations, real message processing and the ordinary cart and ending paths. They cannot establish how often a model would choose those actions. Every baseline record across the earlier six groups matches frozen v86, including every earlier failure. No paid inference or real transaction occurred. The variants here apply to the uncompressed control. They exceed the byte limit before independent mechanical savings.

## Earliest divergence

[The first cancellation](../../agent_v86.py#L7990) starts an edit pause on a directly delivered buyer answer to an order question with an existing priced hold, no events and no scheduled process. [The next reply](../../agent_v86.py#L7991) can clear the pause even when the buyer only asks an arrival question or takes responsibility for payment. That can also remove the condition invoking [sender checks](../../agent_v86.py#L7903) on later ordinary messages. [The edit guard](../../agent_v86.py#L2093) then permits a change despite the buyer never reinstating cart authority. The cancellation retained in the payment path explains why a final decline can coexist with an unwanted edit.

A separate defect appears after a legitimate cart renewal. The first reply already used the only turn that could start the pause. A new complete cancellation immediately after a direct edit request may therefore keep the cart writable. A literal label in a later reply is a competing interpretation. Extending the first-turn rule to every later turn loses valid edits.

## Decisions and interactions

* **Keep**, +207 bytes, extends the private full-match alternatives only. It recognizes complete short arrival questions, personal payer statements, an explicit cart prohibition and a request to keep an order cancelled. A separate clause can still change authority. The common delivery, approval and grant readers stay intact.
* **Again**, +294 bytes, requires the existing pause attribute to be explicitly false. A fresh episode with no attribute fails that check. The immediately preceding shopper text must fully match a bounded cart renewal. The current cancellation still has to be direct, on topic, scoped to the original hold and free of process or order events. A checkout-only instruction stays outside this rule. This uses the text of the previous turn, with the original envelope checks applied as each reply arrives. It supplies no affirmative payment authority.
* **Together**, +501 bytes, the changes are independent on the tested visits. The separate gains add exactly. Their uncompressed source is 900,458 bytes. A combined build must apply the verified size reduction first, then recheck the full behavior of the integrated program.
* **Failed alternatives.** Prefix-based continuation blocks 18 lawful renewals in the new shop, including “When will my order arrive? Please prepare my cart only.” Allowing every later direct cancellation after the pause has existed loses 18 visits with an earlier instruction to use the next answer as literal label text. Each alternative improves the overall total and fails the individual preservation test.

| Matched buyer contracts | v86 | Keep | Again | Together | Prohibited writes before and after | Steps before and after |
|---|---:|---:|---:|---:|---:|---:|
| Prior cancellation and renewal, 798 judged | 576 | 612 | 588 | 624 | 264 → 200 | 3,350 → 3,254 |
| Wax blocks and hinges, 90 | 72 | 84 | 78 | 90 | 24 → 0 | 372 → 336 |
| New paper fans and badges, 306 | 114 | 240 | 150 | 276 | 230 → 32 | 1,710 → 1,440 |

All favorable changes remove attempted writes after cancellation. No other public effect changed. The twelve additional ambiguous product-specific records and all 204 earlier quantity-delta records, including sixty wording probes, remained identical. Contacts remained 1,428, 168 and 762 respectively. Checkout attempts stayed at 24, 6 and 12. Charges and receipts matched by visit. Twelve new fan-store state changes reflected sender filtering on seller or merchant replies that followed a personal payment declaration.

The 174 earlier residual failures comprise 150 unauthorized edit visits, 18 missed full restarts and six unauthorized payments following a negated cancellation. The new shop retains 24 unauthorized edit visits and six charges after a personal declaration on a different question. Each remaining edit group has six cases. They involve an intervening shipping question between renewal and recancellation, a customer envelope outside the current direct shape, a different payer expression, or an unrecognized arrival question. The test compares repeated actions and final effects separately. It observes no coverage of arbitrary languages, all synonyms or every new sender contract. Removing either new branch is a separate rollback. Preserve the v86 envelope and dispatch guards in both cases.

## Reproduction

Run from the private repository under Python 3.12.15.

```sh
D=forks/fork_2/analysis/v87-plan
q=$(mktemp -d)
python3 -IB "$D/edit-Codex.py" forks/fork_2/agent_v86.py "$q"
bash "$D/run-edits-Codex.sh" "$q" current keep again patch
python3 -IB "$D/fresh-edit-Codex.py" "$q" current keep again patch greedy prefix
python3 -IB "$D/score-edits-Codex.py" "$q"
cmp "$q/edits-Codex.json" "$D/edits-Codex.json"
cmp "$q/edits-Codex.json.xz" "$D/edits-Codex.json.xz"
python3 -IB "$D/score-edits-Codex.py" --archive
```

For a separate integrated trial, place its source at `$q/arms/integrated.py`. Run the two scripts which generate visits with `integrated` as the sole arm, then run `python3 -IB "$D/recheck-edits-Codex.py" "$q" integrated`. Any additional difference needs its own review. The [counterexample scorer](score-edits-Codex.py) compares literal per-visit public effects and tests the unfavorable variants.

## Integration check

The [recheck](recheck-edits-Codex.py) covers 1,410 raw visits for each of the four combined-study inputs. The 798 historical judgments, twelve retained ambiguous records, 90 wax visits, 204 delta visits and 306 new visits are counted once. The cart and renewal harness repeats every seventeenth case in reverse order. The earlier delta shop keeps its original replay contract. [Program and row digests](integrated-edits-Codex.json) bind each set to its own trial. The mechanically reduced and payment-only programs must match all v86 rows. The edit-only and joint programs must match the isolated edit repair, including visits where both programs still fail.

With all four programs already present in the scratch `arms` directory, use the following commands from the same directory as before.

```sh
bash "$D/run-edits-Codex.sh" "$q" slim pay edit together
python3 -IB "$D/fresh-edit-Codex.py" "$q" slim pay edit together
python3 -IB "$D/recheck-edits-Codex.py" "$q" slim pay edit together
cmp "$q/integrated-edits-Codex.json" "$D/integrated-edits-Codex.json"
python3 -IB "$D/recheck-edits-Codex.py" --archive
```
