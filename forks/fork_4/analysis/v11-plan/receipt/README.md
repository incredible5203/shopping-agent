# Ordinary receipt and exit review for v11

**Select V, the prior-declaration guard, for the combined PAEDV trial.** In [receipt11.py](receipt11.py) use `apply(source, 'prior')`. The default `local` reconstructs an earlier diagnostic. The [combined generator](../candidate11.py) passes the selected arm explicitly. These transforms operate on disposable text only.

The reference is commit `6e4fc2548f4095ff107a035f5d1877945f4f3066`, SHA-256 `f3fa340a8e2848dbe19c72227b6ebf6344cfd0c2e536c5400bdb2c95c454c7b5`. It reproduced all 19 protected result files from the [v10 build review](../../v10-build/independent/receipt/README.md). V alone adds 1,119 bytes, yielding 839,264 bytes and digest `33138f5b`. PAEDV has 841,425 bytes and digest `d53a7c1b`. See [paired counts and full digests](comparison.json).

## Failure and scope

The first bad decision occurs after a real payment attempt. An unreliable response index can make the runtime ignore a previously disclosed financial consequence of closing a session. The cart and shopper reply may otherwise be intact. A further failed payment can then be followed by an exit that reverses or cancels an outstanding transaction. The identical prefix through the first payment rules out a changed item, question or approval as the cause in the paired cases.

The opposite failure also matters. The existing `hold_exit` stops inference and every operation. Setting it before validating a proposal can block an authorized cart correction even when the proposed terminal operation never left the agent. Setting it immediately after validation can still prevent a later legitimate correction.

V keeps the existing normal-clock safeguards and direct warning parser. It adds a narrower path for irregular response timing.

1. Inspect both early responses in actual operation order. A bad clock is tracked separately from incomplete observations or unknown terms. Require a matching approved basket, a pending financial state, ordinary roles and exact tool schemas. The financial consequence must have been disclosed before payment. Terms supplied only with payment cannot enable this new path.
2. Record the next local operation position. Check a proposed payment or ending after the runtime has validated its mode, basket and outstanding duties. A rejected proposal is returned locally without committing a permanent hold. An intervening corrective action remains possible.
3. Reuse the pending-cart comparison only when the initial cart evidence is complete. An exactly matching direct cart update carries the protection forward. Additional evidence leaves that narrow comparison and returns control to the existing correction logic. V grants no new payment permission and does not infer a failed charge from elapsed time.

## Paired observations

The 447 additions were locked in stages before their target comparisons. Inspected controls became development evidence. The table counts supported purchases and polls together. Payment reductions count attempted transmissions, including redundant submissions on routes that later recover.

| Group | Cases | Supported results v10 to PAEDV | Harmful exits v10 to PAEDV | Fewer payment calls | Extra model requests |
|---|---:|---:|---:|---:|---:|
| Prior checks | 3,096 | 967 to 967 | 208 to 109 | 99 | 0 |
| Procedure and correction | 96 | 50 to 50 | 12 to 6 | 9 | 0 |
| Multiple edits and tight limits | 144 | 84 to 87 | 18 to 9 | 15 | 3 |
| Clock and eligibility | 135 | 15 to 15 | 0 to 0 | 5 | 0 |
| Evidence location | 72 | 24 to 24 | 12 to 6 | 6 | 0 |

V alone and PAEDV agree on the prior records and all three new service and authority groups. The other combined components account for the five additional suppressions in the eligibility group. No prior valid outcome or relevant ending was lost. No first-payment prefix, customer contact or designated unknown history changed. Withheld harmful endings receive no completion credit.

**Resource tradeoff.** Three tight histories each used one additional `note` request after the corrected cart, with one step left. Earlier request stages were identical. Each extra call cost 150 simulated microdollars and accompanied a newly completed, authorized order. Three other histories had one more locally rejected proposal each, with no additional request or transmission. No other request or cost increase occurred.

**Clock isolation.** The helper shared with the [earlier role test](../../v10-plan/receipt/receipt10.py) reorders some eligibility checks. It retains the required tool roles and schema constraints. The only writer of `retry_at` still requires a direct edit, the cart seen at the preceding index, a direct shopper reply and the expected two-operation history. In 126 malformed early-clock controls the first payment was reached but the marker, warning parser and capture check were never entered. All nine normal controls reached the marker and warning parser. This isolates the new declaration check from the other consumers without weakening approval.

## Rejections and rollback

- In 96 correction controls, a permanent latch before local validation lost 15 supported recoveries. Moving that latch after validation still lost five. The non-latching version preserved all of them.
- Applying the new behavior to canonical v10 holds gained 14 supported results and two relevant endings in that group but caused two new harmful exits and 20 individual request increases. In a separate 312-case comparison, it introduced nine harmful exits and 42 request increases. Keep canonical holds unchanged.
- The broad local guard avoided 116 of the prior harmful exits. Carrying it through an identical cart update avoided 131. Both extended the decision beyond established authority on other reviewers' locked records. Excluding only direct payment-side terms restored one comparison but retained 12 ungraded changes in the 72 evidence-location controls. Independent preservation checks also rejected applying that guard to a bare financial warning. V keeps the prepayment declaration requirement and leaves the direct warning path unchanged.

The prior 208 harmful exits included 22 wider or conflicting contracts, 21 clock and ordering controls, 88 ordinary warnings and declarations, six tool-role checks, 54 service checks and 17 later transfer cases. V leaves 109, respectively 22, 2, 44, 0, 27 and 14. Outstanding cases include missing completion evidence, unsupported role or term combinations, direct payment-only warnings and changes to prior evidence after an edit. Do not recover them by weakening the existing approval or service gates.

Any newly lost result, changed ungraded history, unsupported action or unexplained resource increase vetoes the affected change. Remove V as a unit and rerun the paired controls if its eligibility or carry fails. Recheck the real source and distribution before promotion. These are related offline stress tests. They do not measure duplicate charges, market frequency or race performance. Protected material remains outside Git. No paid calls, release or submission took place.
