# Ordinary payment and exit review for v12

**Select U, B and W together for implementation review.** W is called R in PDHUBR. Apply [exit12.py](exit12.py) to disposable text after the receipt timing changes. Its default is `UBW`. The [paired counts and digests](comparison.json) include the failed alternatives. The three changes prevent certain prohibited actions. They do not establish another successful purchase.

The frozen [v11 source](../../../agent_v11.py) at commit `84e4b08b0f274b71e7f84118694fc8c52f64e9ee` matches the 841,425-byte working source at `9d7825549c6f119b48d1af4eb922d79c1977d7fa`. Its SHA-256 is `d53a7c1b7f58701092aa531f069dc9bb329605899100d03cc7732c315710f7d4`. All 24 protected output files reproduced the [v11 build review](../../v11-build/independent/receipt/README.md). UBW alone adds 2,033 bytes. The 844,626-byte integrated trial has SHA-256 `6c32d4382c228ea1ad51bf885e5086a98fa653c0af54a4724aeea4f61ed74c01`.

## Where the first decision fails

One fault occurs before the shop returns the payment result. The ordinary sale proof requires a canonical cart and reply index. An irregular early index can leave `retry_at` unset even after a valid first order. In 126 irregular early histories v11 sent the first payment every time and never invoked the warning parser. After UBW the parser ran in all 126. Enrollment and payment confirmation checks remained at zero. Only the 28 explicit bans on all further activity changed external behavior.

A separate fault occurs when only the payment index is unreliable. The restricted fallback recognizes blanket stops but does not combine a retry prohibition with an exit consequence. Conversely, an exit consequence alone cannot settle whether another call is a status inquiry. The initial customer question, item, cart and first payment were identical in every changed comparison. Altering shopping, messaging or consent would address a different decision.

| Component | New authority and lifetime | Boundary and rollback |
|---|---|---|
| U | For an ordinary approved one-line order with complete early observations and an unreliable early index, invoke the existing warning grammar in a restricted mode. Require a literal failed or pending flag and exclude receipt terms. An explicit ban on all further operations can activate the existing full stop. | Unknown prior evidence, nonstandard procedures and exceptions cannot activate this path. No new enrollment, approval, stock recovery, positive settlement or mandatory-ending interpretation. Remove U to disable the new blanket stops. |
| B | For a typed pending payment with recognized state, explicit retry ban and exit prohibition, place the existing local terminal veto after order, basket and duty checks. | A locally rejected proposal cannot consume protection. The existing exact cart check can carry it over an unchanged edit. A corrective response remains reachable. Remove B if a correction, poll or required exit is lost. |
| W or R | Remember a pending response with a separate status and a complete reversal statement. At the immediately following payment, require the same observation, a canonical fourth response and no additional fields. Block only a decline at that position. | The second payment remains available. A changed response, an intervening operation or altered authority leaves this rule inactive. Remove W if any unsupported ending changes. |

The restricted entry is shared across these components. It checks the observed cart and contact sequence, matched consent, ordinary tools, the opening item and the absence of unknown terms. The fallback with an existing enrollment retains the prior checks. Canonical full stops are unchanged. The new rules create no permission to pay. B reuses the pending-cart path, so retest it with the separate cart change. The repeated-declaration exception there requires earlier terms, which these new direct warning guards exclude.

## Paired outcomes

| Cohort | Observations | Supported purchases or polls | Relevant endings | Harmful exits | Fewer payment calls | Open histories | Fewer requests |
|---|---:|---:|---:|---:|---:|---:|---:|
| Prior, v11 to UBW | 3,735 | 1,213 to 1,213 | 340 to 340 | 130 to 61 | 68 | 904 to 1,001 | 190 |
| Prior, v11 to PDHUBR | 3,735 | 1,213 to 1,213 | 340 to 340 | 130 to 61 | 74 | 904 to 1,001 | 190 |
| New service checks, v11 to PDHUBR | 288 | 90 to 90 | 42 to 42 | 28 to 6 | 16 | 46 to 68 | 16 |
| New continuation checks, v11 to PDHUBR | 228 | 48 to 48 | 18 to 18 | 33 to 0 | 30 | 11 to 44 | 0 |

PDHUBR changed 109 prior action histories. The 97 additional open histories comprise 69 avoided harmful exits and 28 explicit stops from the timing panel, which did not grade financial harm. Six tight histories suppressed a repeat without changing completion. The other six reductions came from the separate receipt timing changes on the previous build challenge. The 190 avoided requests saved 28,500 simulated microdollars. No first-payment prefix, contact, previously supported result or required ending regressed. None of the newly open histories receives success credit.

The first new panel separated U, B and W. They prevented 4, 12 and 6 harmful exits respectively. W suppressed no payment. The second panel tested alternative second responses. All 12 settlement or retrieval controls and 108 other variants preserved their full records, including missing or changed indices, metadata, cancellation authority and altered content. The checks retained 30 service responses and 12 corrected outcomes across that panel. Six exact repeated warnings prevented a decline.

**Prescribed continuations.** The original private drivers reissued the scripted cart intervention when the policy rejected a second local proposal and the shop still had only one payment. This caused six additional injected edits in the first panel and 54 in the second. In the latter panel B withstood all 114 transmitted edits across 30 histories without a second payment. These edit counts depend on the driver. A separate one-shot replay of the 140 affected and neighboring cases issued the intervention once. Both arms sent exactly 180 edits and used 1,442 requests. PDHUBR preserved 60 supported results and 18 relevant exits while preventing 36 payment calls and 33 harmful exits. These 140 overlap the other panels and must not be added to them.

## Counterexamples and remaining risks

- S, the original early-stop rule, accepted untyped or terms-only messages. SBW changed four protected continuation histories. U removed all four changes. The final choice uses this second panel as development evidence.
- F applied the local veto to exit warnings without an explicit retry ban. It lost six supported status inquiries and six required endings and changed twelve preserved histories among the 288 new observations.
- L replaced ordinary canonical financial holds with a local terminal veto on a fresh v11 copy. Across 408 previously recorded service controls this changed 62 open histories. It recovered 35 supported results and two relevant endings but introduced three harmful exits and 276 additional requests across the 62 histories. Retain the canonical holds. The existing open cases cannot be recovered as a group without collateral loss.
- The 61 remaining prior harmful exits comprise 22 wider or conflicting contracts, two incomplete early responses, four approvals outside the prior-declaration wording, 18 after an intervening edit and 15 financial messages with intervening operations or changed follow-up evidence. Six additional exits in the first new panel also followed an edit. W deliberately has no authority across an intervening edit. A stronger carry needs independent evidence distinguishing a continuing prohibition from a changed right to cancel or retrieve status.

## Recheck before promotion

Run the protected cases with assertions enabled and a responsive offline shop. Match the 24 prior source result digests, then compare the isolated guards, the combined source and the actual distribution. Compare wire order and arguments, questions, relevant duties, request counts, simulated costs and terminal state per history. Reject any newly transmitted unauthorized action, new harm, lost supported outcome, changed preservation history or unexplained resource increase. Revert the affected guard first, then repeat the interaction checks. Reserve independent cases for the actual implementation.

These related, scripted stress tests include direct continuations and bounded state checks. They do not estimate task prevalence, actual debits, paid-model success or main-race score. The synthetic inputs and individual traces remain outside Git. No live or paid service was used.
