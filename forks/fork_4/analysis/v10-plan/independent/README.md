# Independent v10 planning review

**Proceed to implementation checks with the disposable KNFA trial. Keep release on hold.** The 838,145-byte trial has SHA-256 `f3fa340a8e2848dbe19c72227b6ebf6344cfd0c2e536c5400bdb2c95c454c7b5`. The control is the private v9 source extracted from commit `714f539328e71a21d9bf8971416c6ecd61a5f343`. This trial does not resolve the principal earlier repeat-payment groups.

## Paired observations

On the 1,451 new checks, KNFA prevented 79 prohibited second transmissions. Of those, 31 reached a neutral exit and 48 withheld the next payment without exiting. Fifteen additional end-to-end episodes remained open. Each had previously closed on an invalid second payment. The trial preserved all 280 graded recoveries, all 17 earlier required acknowledgments and all 436 histories designated for preservation. No shopper contact, first payment, valid completion or resource limit regressed. Neither a hold nor a neutral exit establishes settlement.

| New checks | Observations | What changed from v9 |
|---|---:|---|
| Entry and controlled continuations | 554 | Fourteen prohibited repeats became neutral exits. These included eight cases with constrained or varied step budgets and six missing-clock cases. |
| Initialized action gate | 195 | All histories matched, including 22 permitted recoveries and 18 outstanding adverse repeats. |
| Cart refresh, changed quote and exception | 296 | Thirty prohibited repeats were withheld and two became neutral exits. This includes 24 repeat vetoes after unchanged cart updates. |
| Clause scope, clocks and duties | 160 | Nine prohibited repeats became required neutral closures. Fifteen became holds, including twelve complete warnings and three unconditional stops. |
| Exit effects and procedures | 126 | Six new neutral endings and three withheld repeats. No new exit appeared with a declared financial effect, additional duty or prior restriction. |
| Conventional tool names and required polls | 120 | All histories matched, including 48 successful polls. Sixteen risky repeats persisted where closing could reverse payment. |

The tests included 904 complete entry episodes, 352 prescribed continuations after an actual payment response and 195 initialized action-gate sequences. Controlled sequences grade actions without assigning an episode score. The new panels still show 317 graded prohibited repeats and two forbidden exits. Scripted requests fell from 11,320 to 11,272. No individual observation incurred more requests.

On the [4,070 prior observations](../../v9-build/independent/transfer/README.md), KNFA prevented six prohibited repeats. Four followed a missing receipt step and two followed an unchanged cart update after an explicit prohibition. Completion, shopper messages and 32,892 scripted requests were unchanged. All twelve v9 control digests matched the independent implementation record. Counts repeat stores, wording and budgets and give no estimate of real-world frequency or live task score.

A separate 60-observation comparison tested the type requirement after the broader V trial changed protected histories in a companion review. With the same wording, VNFA changed four protected text-only histories here. KNFA preserved all four and changed only nine direct adverse results with exact Boolean evidence. The 51 unchanged histories included qualifications and non-Boolean values. These 60 checks are separate from the totals above.

## Where the protections interact

- K blocks a repeat for the same basket when the receipt omits the step, the adverse response is recognized and the merchant supplies a literal pending or failure flag. It leaves the path to a fresh merchant rejection available. Its six new exits on the exposure panel were confined to ordinary contracts. Four earlier text-only failures remain across the prior timing panels.
- N retained 24 explicit no-retry protections over one or two unchanged cart updates in its targeted trial. A new customer assent and a new settlement result convey different facts. A bank rejection with no debit and an explicit invitation can justify a retry.
- F admitted nine required neutral endings and three blanket holds on irregular clocks. A alone recognized three complete multi-clause warnings. Combined with F, the same protection covered nine additional malformed or missing clocks. The panel preserved retracted warnings, questions, contradictory histories and required status checks.
- Blocking every action on any missing receipt step (`J`) lost 66 graded recoveries. Restricting that hold to recognized adverse receipts (`M`) still blocked two valid later recoveries. In both, a prescribed refresh would have confirmed rejection without charge and invited a retry. Eight other previously withheld payments lost their intervening edit. These are action-level counterexamples.
- Y changed 18 protected abbreviated unit labels and four earlier alternate-currency comparisons. Apparent payment protection cannot justify reclassifying those controls after inspection. Broader financial holds in R and S also failed separate service-duty checks reported by the companion reviewers. The 48 losses reported for S are outside these totals. Preserve the financial checks already supported by v9 and defer broader action holds.

## Remaining high-risk groups

The earlier public-entry set still transmitted 156 of 174 prohibited repeats. Of the 156, 72 followed uncertain or unsupported status, 40 followed conflicting evidence, 36 followed changed terms or revoked authority and eight involved mixed envelopes. In a separate 24 cases, exiting also posed a financial risk. A direct, current, unqualified rejection or restriction is better evidence for a targeted change than a generic error. The 36 invited retries show why a blanket rule is unsafe. A retrospective screen for a direct indication of capture or a confirmed charge matched 12 of these 156. Without limiting the approval and procedural scope it also matched four no-contact and four required-procedure histories. Those matches support further study only.

The older initialized action gate still allowed 51 of 258 prohibited repeats. Of these, 29 involved pending payment, 14 stock, six renewed permission and two option mismatches. Every one reached dispatch with matching local consent, as did all 42 permitted recoveries. Changed order keys appeared in 16 of each group. One planned withdrawal never reached the agent because only the reserved final step remained. Consent and order-key equality cannot separate the groups. Further work needs independent evidence of prior settlement, availability of the exact item and fresh authorization for changed terms.

## Reproduction and limits

The reviewer fixed the initial 749 observations before seeing trial output, then separately locked 296 quote and refresh checks, 160 clause and procedure checks, 126 exit exposures and 120 conventional-tool checks before testing their target boundaries. The 60 type checks were separately locked before their own execution. These follow-ups are development checks. The [aggregate evidence](aggregate.json) retains the protected locks, harness and trace hashes, paired counts, adverse variants and partial coverage of isolated stages.

Reproduction requires the private definitions and traces outside Git. Verify the pinned hashes under CPython 3.12 with assertions enabled, run each panel against the isolated files, then check every prior control against the v9 aggregate. The simulated model and shop answered current requests. No archived agent, live store, paid service or release was used.
