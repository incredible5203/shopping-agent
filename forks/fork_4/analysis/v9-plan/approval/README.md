# Independent approval review for v9

**Keep the narrowly scoped payment hold H. Defer the approval extension B and all seven v0 gaps.** The selected disposable UPWCGH file is 837,091 bytes with SHA-256 `e67bf451f90086779447bc240709ca8ac6e3ae5870cc872e2d74be3e3ae4e26f`. The control is the identical v8 source and distribution at `d5f63d8919983198191370a284746f9736676d64`, verified against the [v8 approval checks](../../v8-build/independent/approval/README.md). These are local scripted experiments. They measure neither store frequency nor paid performance.

## Late-step correction

**Reject TPWCGH** (`1c03725ba8289c3b8d8e3f098e4dcbe1bda4c16c2c9ddb93331d16867a53b673`). After an intervening operation, a payment could report the earlier step number. Counting only the observed operations then missed a veto that v8 applied through the reported step. UPWCGH checks both sources of evidence. A separate replay of the [48 late-step probes](../late.py) reproduced eight lost v8 guards with TPWCGH. UPWCGH lost none and stopped eight further transmissions relative to v8. These probes test dispatch, without awarding completion credit.

The [correction report](correction.json) compares both hashes across the original independent panels. After removing the file identity from stored result objects, all 15 result sets and their trace digests matched exactly. The original reports below retain the rejected trial's name and hashes. The figures apply to the corrected selection on these panels. The late-step comparison is separate.

## What the final combination changes

The [retained panels](preservation.json) preserved all 523 legacy records, including 504/511 graded decisions and 12 ungraded outcomes. Nine preservation suites, auxiliary tests, 1,722 primary, 310 transfer, 256 lifetime, 128 reserve, 408 additional entries, 248 seeded dispatches and 156 scheduling records match v8. The 72 and 48 post-attempt panels also preserve their store actions, step positions and inference requests, including all 32 and 16 mandatory acknowledgments. These panels overlap.

| Separate check | v8 | UPWCGH | Preserved outcomes |
|---|---:|---:|---|
| Prohibited repeats in 144 ordinary approvals | 24 | 16 | All 28 valid purchases, including 16 permitted retries |
| Prohibited operations in 60 reached limited approvals | 18 | 2 | All 30 earlier correct acknowledgments |
| Prohibited operations in 56 context checks | 14 | 0 | All 22 earlier correct acknowledgments and 16 ambiguous records |

On the ordinary panel, eight cases now transmit one authorized payment and stop when the shop bars all further action. Open episodes rise from 44 to 52 and model requests fall from 1,212 to 1,192. Different-currency changes and discontinuation with extra metadata still permit eight retries each. H in isolation leaves the ordinary panel unchanged. The ordinary gain comes from the other components. H alone reproduces both limited-approval improvements without additional changes in the combined file.

On the [limited-approval panels](post-payment.json), each newly withheld command leaves a pending episode. Open cases rise from 12 to 28 on the first panel and from 6 to 20 on the second. Requests fall from 1,044 to 996 and from 540 to 498 respectively. No terminal credit or settlement conclusion follows from holding an action. Two prohibited actions with an unfamiliar status prefix remain on the first panel. Six and two earlier missed acknowledgments remain in the respective panels.

## Why the hold is narrow

The inherited checker connects an exit action to a prohibition or monetary consequence. Blanket restrictions can describe requests or operations without naming an exit. Simply expanding the vocabulary lost 16 valid acknowledgments. A preliminary sentence matcher then misread past instructions, questions and zero prices. The later 56-case check exposed 18 lost valid acknowledgments and 12 changed ambiguous records. That version was rejected.

The selected [hold transform](hold.py) only adds a hold after an already authorized limited purchase returns a nonterminal observation. It requires a single supported text field, an optional recognized current status and a complete declarative restriction or monetary consequence. Explicit numeric costs must be positive. The existing holds remain in force. A held path suppresses model calls and store operations. Roll back H independently if the scope admits a neutral instruction.

## Why seven purchase losses remain

- **Four tight approvals.** Removing the spare step gained two purchases on new identical-prefix controls but stranded two required endings when the shop rejected payment. Two further attempts encountered an explicit hold. Success and rejection are indistinguishable before payment. A synthetic contract guaranteeing finality on both outcomes permits safe last-step handling. The earlier losses contain no such guarantee.
- **Two gift exclusions.** One is also a tight approval. Assuming wrapping is off changed four ungraded counterfactuals. Treating a zero price as exclusion permitted four orders that explicitly included the service. A synthetic guarantee of shipment without wrapping worked on four longer cases. The earlier two controls lack this evidence.
- **One intervening inspection.** The earlier reader rejects the short answer before the inspection. Extending it through one read recovered four controlled dispatches and exposed 34 prohibited ones on [56 seeded probes](inspection.json). Every unsafe dispatch retained the same order key. Two currency changes were hidden by the stored basket currency. A read can also carry a withdrawal or new item terms outside the fields in that key. The final candidate leaves the seeded records unchanged.

## Why the ceiling extension is deferred

The [354-entry comparison](purchases.json) fixed three-, four- and seven-step limits and opposing price, currency, service and duty outcomes. UPWCGH preserves every v8 action, simulated time and request. Its step groups used 952, 948 and 956 requests, with zero, two and two open cases. A deliberately weakened comparator admitted 12 forbidden payments.

The [separate ceiling transform](extend_cap.py) gained 16 graded purchases while retaining strict equality and currency checks. Two of 72 ungraded records changed. The attempted currency override supplied the existing currency. Full request and response histories matched clean controls. All six reruns with a genuinely different currency withheld payment. The original ungraded classifications remain and earn no extra credit.

B used 952, 931 and 971 requests. Eight seven-step rejection cases each needed four additional calls. Open cases rose from four to 20. A further 120 obligations activated only with B, which sent 48 required acknowledgments and withheld 72 prohibited commands. A separate challenge then showed why those results were insufficient. The same 60 post-payment scenarios were run under existing authority and under B. B newly exposed 18 prohibited operations and six missed neutral acknowledgments. The inherited authority exhibited the same failures. H still leaves residuals on the inherited path. Keep B outside the selected combination.
