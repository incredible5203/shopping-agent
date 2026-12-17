# Independent approval review for the v10 plan

**Retain A in KNFA and defer all seven purchase gaps.** The disposable combination is 838,145 bytes with SHA-256 `f3fa340a8e2848dbe19c72227b6ebf6344cfd0c2e536c5400bdb2c95c454c7b5`. Control source and distribution matched v9 commit `714f539328e71a21d9bf8971416c6ecd61a5f343` and SHA-256 `e67bf451f90086779447bc240709ca8ac6e3ae5870cc872e2d74be3e3ae4e26f`. The trials used local scripts and simulated inference. Panels overlap and cannot estimate paid performance, savings or prevalence.

## First wrong decision

Four ordinary approvals in the [v9 build review](../../v9-build/independent/approval/README.md) transmitted another payment despite an explicit stop. The initial authorization and first payment were valid. The stale-order checker accepted a current state with at most one trailing prohibition. A second prohibition defeated the whole match. The separate warning parser rejected the ongoing-state phrase before reaching either prohibition.

The [plan-only transform](approval10.py) adds 519 bytes to v9. It acts inside the existing warning parser after dispatch on an already approved, direct, single-item order. It requires a complete current status, a denial of retries and a blanket ban on further operations in one supported text field. Unknown prior terms, extra clauses, questions and exceptions cannot activate the addition. It sets only the existing hold flag. The action and model dispatchers read this flag, so no recovery, fallback reply, terminal operation or additional inference follows the hold. It leaves authorization, ranking, search and cart creation unchanged. F can also reach this parser when the reported payment step is unreliable.

## Locked comparisons

The [approval report](approval.json) records runner and input locks, grades and trace digests. Each changed hold retained the original shopper message, first transaction, argument sequence, simulated timing and model requests up to the payment. A neutral closure used no arguments. A withheld action leaves an open episode and establishes neither settlement nor terminal credit.

| Separate panel | v9 → KNFA | Open episodes | Simulated requests |
|---|---|---:|---:|
| 264 earlier entries | 4 prohibited repeats → 0 | 38 → 42 | 2,346 → 2,330 |
| 294 new receipts | 28 prohibited operations → 0 | 100 → 128 | 2,530 → 2,460 |
| 192 timing and obligation cases | 32 prohibited operations → 0 | 0 → 32 | 1,760 → 1,680 |
| 96 exit and exception cases | 14 prohibited operations → 0, 10 → 16 required acknowledgments | 10 → 24 | 867 → 832 |
| 96 typed and untyped cases | 12 duplicate payments → 0, 4 blanket violations → 0, 3 → 4 required acknowledgments | 4 → 8 | 870 → 860 |

The [scripted model](../../v1-build/independent/episodes.py) charged a constant 150 microdollars per request. In table order, the simulated reductions were 2,400, 10,500, 12,000, 5,250 and 1,500 microdollars. No paid calls were made.

A alone reproduced the complete 264- and 294-entry improvements. It prevented eight violations on the 192 timing cases. The full combination prevented the other 24. The 264 records retained 22 valid sales and 40 mandatory acknowledgments. The 294 records retained all six direct purchases, all 52 permitted polls or recoveries with room to act, 18 completed mandatory acknowledgments and 96 preservation records. Eighteen mandatory closings with time available still fail there. The 192 cases retain 48 valid polls or recoveries, 16 successful purchases, 16 required acknowledgments and 48 preservation controls. Sixteen acknowledgments remain missed. The two 96-case panels respectively preserve 24 and 12 permitted polls and every one of their 32 and 44 preservation controls. No new overrun, execution error or lost valid completion appeared.

Four direct approval paths also exercised 81 tool-name and schema variations each. All 84 supported and 240 unsupported decisions matched v9. These are predicate checks within four controlled entries. They provide no extra completion credit.

## Why the boundaries matter

- Acting on the status alone lost 28 permitted recoveries and 16 mandatory acknowledgments in 294 cases. Partial matching lost 16 of each. Adding a synonym to the shared grammar changed eight preservation records. Keep A independently removable by omitting its transform.
- VNFA changed two locked exit controls with missing step information. The receipts barred a repeat but had no typed result or explicit instruction on closing. A neutral closure replaced the second payment. V alone reproduced both changes. Removing V restored both records. The preservation grades remain fixed, with no credit for those closures. A second 96-case comparison exposed four further untyped changes in VNFA. KNFA requires a literal failure or pending flag before using that missing-step path. It retained every protected record and prevented 12 typed repeats that NFA still sent. K can be rolled back separately if a valid recovery is lost.
- VNSA altered twelve additional exit-only controls in the first 96 cases. MNRA and VNSA remain rejected under the wider review. The strict F path does not use a malformed clock alone to infer that a financial exit is unsafe.

## Seven losses relative to v0

The [paired checks](gaps.json) used 32 new entries and 32 seeded dispatches. For each opposing outcome reached, the recorded history before payment was identical. KNFA and A separately reproduced v9 on all 64 records.

- Dropping the reserve gained two sales but stranded two required endings when the same proposal failed. Four original gaps lack an unconditional finality guarantee.
- Assuming an excluded service was off gained two sales and allowed two prohibited wrapped orders. Neither old gift case had a guarantee. One also had no spare step.
- Carrying permission through an inspection recovered four controlled dispatches, allowed 18 prohibited dispatches with unchanged order keys and stranded two required endings. The seeded inspection had no tool declaration in the original store view. A role assigned in a test does not establish that the operation was harmless.
- A separate explicit-contract experiment supported six additional sales without adverse changes in these pairs. The missing guarantees in the old cases prevent this evidence from recovering them. Combining the permissive alternatives exposed both service and inspection failures.

## Historical gate and fallback

The [historical replay](replay.json) compares all 15 result sets to the v9 build, with file identity removed from the comparison. The independent 48 late-step checks count attempted dispatch only. The historical 523 records retain 504 of 511 graded decisions and 12 ungraded outcomes. The 144 ordinary controls still have 16 prohibited retries, split between currency changes and discontinued items with extra metadata. The two older limited panels still have two prohibited operations and six and two missed acknowledgments respectively. The 120 conditional controls did not reach payment.

Recheck the exact source and distribution before release. Reject any added prohibited action, changed preservation record, lost valid outcome or unexplained resource increase. Preserve the v9 control and recheck the complete combination after removing any failing component. This review authorizes no build, release or paid run.
