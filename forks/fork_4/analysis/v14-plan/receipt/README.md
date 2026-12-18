# Independent v14 review of payment warnings and endings

**Select T, V and R for implementation checks. Reject B.** The [planning transform](exit14.py) accepts `apply(text, 'TVR')` after the delivery and approval changes in the [composer](../candidate14.py). R requires V. The [aggregate evidence](comparison.json) compares [frozen v13](../../../agent_v13.py) at commit `c1376095a243d3b2492145590bbf4e4775344099` with isolated changes, alternatives and the 857,045-byte DKATVRHL trial. The trial SHA-256 is `7c24ce08f72cc7987f66f6e6f1fd25d51233b44658a041c6b98790b25e200654`. TVR alone adds 2,491 bytes.

## First wrong decisions and proposed limits

The [v13 review](../../v13-build/independent/receipt/README.md) found 27 harmful endings in 126 standard first deliveries. The older warning handlers require a response without replay metadata. Under the standard first-delivery envelope v13 recognizes a positive payment receipt, then leaves warnings to handlers that reject that envelope. Removing the metadata across the board previously lost 20 supported results and four necessary endings.

- **T** handles four histories in which the first wrong action is another terminal call after a complete instruction to stop. Require the existing verified three-action sequence, original consent, matching currencies and integer quantity. Reuse the warning vocabulary only for a complete state and stop instruction or a complete progress, retry ban and blanket prohibition. Mark the current position. Both payment and decline are blocked there. A veto proposal leaves the position unchanged. An actual intervening action ends this protection. Keeping it separate from the earlier terminal marker prevents automatic propagation to cart updates.
- **V** handles seven histories in which a repeated warning makes the final decline harmful. A second call can also return valid payment status or new closing instructions. Retain the call. Require identical pending evidence and a live, unchanged order key on the next verified delivery. Allow only consecutive, complete updates of the same typed cart, amount and currency. Block only a decline at that position.
- **R** handles six more histories with a complete retry ban alongside the exit consequence. Require both clauses and the same repeated observation. Share V's order, delivery, edit and final-decline checks. R neither grants authority nor prevents the preceding repeat. Some shops return a useful result or mandatory ending only on the next response. Their earlier observations can be indistinguishable from an unsafe retry.

## Paired observations

The 309 earlier controls retain the [v13](../../v13-build/independent/receipt/comparison.json) membership and first-delivery classification. The 183 outside the standard group stayed unchanged. Additional service, intervention and reserve groups were locked separately. The reserve covers altered prices, quantities, currencies, statuses, invitations, rescues, exceptions and changed permissions. Groups are related stress tests and should be read separately.

| Panel | Supported results retained | Required endings retained | Harmful exits, v13 / TV / TVR / integrated | Open, v13 to integrated | Integrated model requests |
|---|---:|---:|---:|---:|---:|
| Standard deliveries, 126 | 38 | 10 | 27 / 16 / 10 / 10 | 0 to 17 | 1,328 |
| Service, 312 | 81 | 36 | 37 / 17 / 0 / 0 | 2 to 39 | 3,336 |
| Continuation, 180 | 51 | 9 | 15 / 6 / 0 / 0 | 0 to 15 | 1,953 |
| Reserve, 216 | 48 | 24 | 22 / 11 / 0 / 0 | 2 to 24 | 2,322 |

Each avoided harmful decline left an additional history open without earning completion credit. All customer contacts, first-payment prefixes, protected records, edit counts, prior successes, request counts and costs were preserved per history. No new payment, blocked proposal or unauthorized action was sent. The three new panels exactly matched TVR on the integrated trial. Standard payment or status calls fell from 222 to 218 with TVR and to 214 with the full trial. The four additional differences reproduce the separate stock and mandatory-ending changes.

## Negative controls and remaining risks

- A full hold B initially looked equivalent to T on standard deliveries, even saving 16 model requests. On 180 continuations it prevented 45 edits, lost 12 supported results and three relevant endings, and changed 21 protected histories. A stop substring check lost nine required endings on the service panel.
- Holding at the first financial warning lost 15 results and three relevant endings. Immediately blocking both terminal actions on a dual warning lost three results and three relevant endings. Carrying the warning across arbitrary edits changed three protected service histories and nine protected continuations. Refusing all edit continuity left eight more harmful service endings.
- The ten remaining standard harms concern prior declarations outside direct warning evidence. Earlier retries in the dual-warning cases persisted in 6 standard, 18 service, 6 continuation and 12 reserve histories. Six forced continuations after blanket prohibitions also remained exposed. T preserves the possibility of a corrective edit. It does not enforce a permanent prohibition. These unresolved cases preclude a general safety or completion claim.

Roll back R alone if mixed warnings hide an exception, V and R together if continuity fails, or T alone if it blocks a required call. Recheck the composition on both physical files with fresh independent controls. All observations are offline simulations. Cases, drivers, grading and traces remain outside Git. No external service, paid evaluation, release or submission occurred.

## Retained v13 controls

The [retained comparison](retained.json) verified all 3,735 earlier histories. All 24 protected outputs matched v13 byte for byte after substituting only the embedded source digest. The original 49 harmful exits and 1,013 open histories remain. On the separate 328 and 84 build checks, the integrated trial removed all eight and four repeated submissions after an update. It retained 72 and 24 supported results and 36 and 12 required endings. Requests and costs stayed fixed.

In one of the 84 histories, the last available action became a neutral exit instead of another payment. Open histories fell from 14 to 13 without a new purchase. A separate 52-case check reproduced four such neutral exits. All 40 explicit cancellation-risk variants stayed unchanged and all eight required retrievals or corrections succeeded. Unobserved cancellation terms remain a limitation.
