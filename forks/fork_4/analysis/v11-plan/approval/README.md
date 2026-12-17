# Approval and required closures in the v11 plan

**Select AED within PAEDV. Defer C and all seven historical purchase gaps.** The disposable [combined candidate](../candidate11.py) is 841,425 bytes with SHA-256 `d53a7c1b7f58701092aa531f069dc9bb329605899100d03cc7732c315710f7d4`. Source and distribution matched v10 commit `6e4fc2548f4095ff107a035f5d1877945f4f3066` and SHA-256 `f3fa340a8e2848dbe19c72227b6ebf6344cfd0c2e536c5400bdb2c95c454c7b5`. All results are offline with scripted responses. The panels overlap. Counts are separate observations and do not estimate paid performance.

## The first wrong decision

The shopper had authorized the original order. After the first payment, v10 recognized an ongoing transaction with a retry prohibition and a blanket ban. That path correctly withheld all actions. Two other instructions fell through. The narrow parser required the blanket ban as the last clause, while the general parser rejected the ongoing-state phrase. A second payment could therefore replace a required acknowledgment. A separate exact-field check rejected a discontinued item when a corroborating detail was present.

[The trial transform](approval11.py) adds 1,389 bytes for AED alone. Use the explicit selection `apply(source, "AED")` for the isolated approval test. The default includes the rejected currency experiment for reproducibility. The three selected checks run in the existing payment warning parser. Each marks the current cart stale for the existing repeat-payment guard. None authorizes a purchase, orders an exit, declares a payment outcome or adds a new persistent hold.

- A requires a current ongoing state, an explicit ban on retries and a direct instruction to close. Mere permission or a statement about consequences does not qualify.
- E requires the same start, a ban on further actions and an explicit mandatory refusal exception. Removing the exception retains v10's hold.
- D requires the direct financial path, a literal failed status, an independently recognized discontinued product and a separate, unqualified statement of permanent unavailability. Unknown or additional fields cannot qualify.

A and E use one complete text field, a literal failure, no pending field and no earlier or uncertain terms. They retain the existing checks on irregular receipt steps. D also excludes earlier and uncertain terms. These additions leave the original authorization, step reserve, service constraints, cart reads and ranking untouched. A stale cart suppresses the payment repeat, which leaves the existing neutral response available. Its use still depends on the later action selection and tool contract.

## Findings on the selected hash

The [approval report](approval.json) includes the two fresh prelocks and separate component results. The 402 cases vary the order, wording, type, scope and three, four or eight available steps. A separate 104-case holdout varies items, units, field shapes and four or eight steps. The [earlier controls](../../v10-build/independent/approval/README.md) keep their original grades.

| Panel | v10 to PAEDV | Retained | Simulated requests in each arm |
|---|---|---|---:|
| 144 ordinary purchases | 16 prohibited repeats to 8 | 28 sales including 16 permitted recoveries | 1,192 |
| 294 receipts | 18 required acknowledgments to 24 | 52 polls and 6 purchases | 2,460 |
| 192 timing and duty records | 16 required acknowledgments to 32 | 48 polls and 16 purchases | 1,680 |
| 402 fresh cases | 10 more acknowledgments and 8 fewer prohibited repeats | 84 polls and 6 purchases | 3,468 |
| 104 additional cases | 4 more acknowledgments and 4 fewer prohibited repeats | 24 polls and 4 purchases | 946 |

Each changed record retained its first three actions through the first payment. An empty-argument neutral closure replaced a repeat. The original contact count, requests and step count held. In the duty panels the model request fingerprints and decision gates also matched. A stopped repeat has no inferred purchase or settlement credit. The isolated AED and PAEDV traces agree on these panels. On 402, A recovered four duties, E recovered six and D stopped eight repeats, with no overlapping changes.

Among failures with an attempted payment and a spare step, the 294 panel still misses 12 of the previous 18 acknowledgments. These include scoped or retracted prohibitions, questions and instructions that distinguish a historical state from the active one. The 192 panel misses zero of the previous 16. The 402 panel still misses two. A closure requiring an unavailable fourth step cannot establish a parser failure.

## Boundaries and rejected alternatives

The [negative controls](alternatives.json) demonstrate why each boundary matters.

- Accepting the ongoing-state phrase throughout the parser changed 8 preservation cases on 294 and 16 on 402. Keyword matching lost 20 permitted polls on 294 and 32 on 192.
- Discarding arbitrary detail lost 12 permitted polls and changed 24 preservation cases on 402. A detail can restore the item, allow a status query or change the scope of the previous statement.
- Accepting any changed unit disturbed 24 preservation cases on 402. Allowing a zero-valued foreign total disturbed four. C required a positive explicit increased total in a different supported currency and made no numeric comparison across currencies. It stopped eight additional prohibited repeats on 144 and eight on 402. A separate [independent review](../independent/README.md) found four changes to legacy controls requiring parity for the same semantics. Keep those grades and omit C. The eight ordinary currency failures remain open.
- X, R and L in PAECD variants each changed 12 and 4 records in the two 96-case preservation checks. Exit-only restrictions under unreliable step reporting had no explicit retry ruling. Withholding the second attempt left the case open with no new success and no observed loss of a completed duty. That still violates preservation. Both the prior-terms-only alternative and PAEDV match v10 on all 192.

## Seven legitimate purchases still missing

The [paired trials](gaps.json) port five prior alternatives onto v10 and check their complete result digests. The 32 full episodes and 32 seeded cases expose the tradeoffs before any change to consent.

- Four missing purchases lack a spare step. Removing the reserve gained two controlled sales and stranded two required closures after matching prepayment histories.
- Two involve excluded gift wrapping. Assuming exclusion was enforced gained two valid sales and permitted two forbidden wrapped orders. One of the historical cases also lacks a spare step.
- One intervening inspection interrupted approval. Carrying permission through a read yielded four permitted seeded dispatches, 18 prohibited dispatches with unchanged order keys and two missed closures. The relevant operation was absent from the store's declaration. A seeded dispatch alone does not establish a sale.
- Combining the relaxations produced four service violations, two stranded full episodes, 18 prohibited seeded dispatches and two more missed closures. An explicit merchant guarantee supported six additional sales in separate controlled conditions. The historical records lack those guarantees.

The [historical replay](replay.json) verifies 20 unchanged result objects after removing the file identity, including 504 correct decisions among 511 graded records, 12 ungraded outcomes and the same seven gaps. The separate 48 late-step checks compare attempted dispatches. Before implementation, preserve the v10 control and recheck both actual files against the exact selected digest and complete combination. Reject a lost permitted recovery, added unauthorized action, changed preservation record or unexplained resource increase. This review changes no production code and makes no live calls.
