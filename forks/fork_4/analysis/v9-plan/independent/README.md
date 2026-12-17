# Independent v9 planning review

**Proceed with the corrected disposable UPWCGH for implementation checks. Keep release on hold.** The 837,091-byte file has SHA-256 `e67bf451f90086779447bc240709ca8ac6e3ae5870cc872e2d74be3e3ae4e26f`. The control comes from v8 commit `d5f63d8919983198191370a284746f9736676d64`. In 3,486 paired observations UPWCGH prevented 82 prohibited second payments and ten forbidden exits. No permitted retry, confirmation, required acknowledgment or valid ending was lost. All shopper messages and payment arguments through the first attempt were preserved.

**Reject TPWCGH** (`1c03725b`). A separate late-step check found that an edit before payment followed by a stale merchant step number defeated a v8 veto. UPWCGH preserves the existing direct-result check alongside the new local action-count check. The two candidates produced identical full trace digests on all eleven panels here. The separate late-step check is essential because these panels cannot distinguish that regression. Its counts are excluded from the 3,486.

## Outcomes and limits

| Panel | Observations | Change from v8 and remaining failures |
|---|---:|---|
| New primary | 578 | Prohibited repeats fell from 290 to 242. All 74 invited retries and 12 confirmation-only calls succeeded. All 140 ambiguous comparisons matched. |
| New late responses | 200 | Fourteen prohibited repeats disappeared, including four replaced with required neutral acknowledgments. Four forbidden exits became holds. Remaining failures include 38 repeats, four forbidden exits, two missed acknowledgments and 18 missed valid purchases. |
| New qualifications | 40 | Six of ten forbidden exits became holds. Four forbidden exits and two missed acknowledgments remain. All 28 previously valid acknowledgments were preserved. |
| [Prior planning checks](../../v8-plan/independent/README.md) | 2,240 | All 1,008 inherited checks, 662 entry and 336 dispatch histories matched. In 234 transfer checks, 18 additional ordinary assents received repeat protection. All 36 remaining prohibited repeats had unsupported receipt wording. |
| [Prior implementation checks](../../v8-build/independent/transfer/README.md) | 428 | Two of six delayed repeats after cart refresh were prevented. Four persist, alongside 12 other unchanged repeats where exiting would also be risky. |

Of the 92 changed action histories, 52 ended open after the candidate withheld an invalid action. The primary panel originally flagged 28 lost completions. In all 28 the previous terminal action was a prohibited second payment following unreliable step data. Four more primary cases explicitly required withholding further operations. The two smaller panels added 14 and six open episodes respectively. The [aggregate evidence](aggregate.json) retains the original flags. An open episode costs a completion opportunity and leaves settlement unknown.

Scripted calls fell from 28,254 to 28,070 with no per-observation increase or execution fault. Each simulated request cost 150 microdollars. These repeated store, wording and budget variations give no estimate of production frequency or paid task performance.

## What distinguishes recovery from an unsafe repeat

The 102 clock checks included 34 invited retries and 68 adverse receipts. V8 withheld four adverse repeats. A direct integer step mismatch alone caught 16 more. Including mistyped direct steps raised that gain to 28. The remaining 36 include 12 earlier cart mismatches, 16 earlier contact mismatches and eight missing steps or additional response fields. A step number alone cannot establish settlement or identify the transaction.

The other 206 remaining primary repeats span directives (60), refreshes (36), unclear statuses (32), consequential endings (28), required neutral acknowledgments (20), changed orders or renewed authority (18) and approval wording (12). A repeated cart or fresh permission can leave an earlier transaction unresolved. A clear merchant rejection and invitation can justify a retry. The guard preserved eight valid recoveries after a later rejection and eight after renewed authorization with evidence of nonpayment. The flag-only refresh change prevented two repeats. Adding direct pending language prevented four in total.

Prior entry still exposed 156 repeats across uncertain statuses (72), conflicts (40), changed or revoked terms (36) and mixed envelopes (8), plus 24 with a separate exit risk. Prior dispatch still exposed 51 across pending status (29), stock (14), required renewal (6) and option differences (2). These require evidence about settlement and the scope of any renewal before broadening protection.

## Rejected alternatives and interaction checks

- The ceiling expansion recorded as `capsA` recovered 18 purchases. It also exposed 36 previously unreachable merchant responses, resulting in eight new forbidden exits and two newly missed acknowledgments. The selected candidate leaves those 36 unattempted.
- The initial ordinary receipt trial `first` lost four valid confirmation calls and misplaced four required acknowledgments. An earlier combined `TPWCR` also failed a separate 126-observation clock review with 16 lost permitted polls and 16 missed mandatory endings. That external review is excluded from the totals.
- The initial limited-order hold `H` blocked 18 forbidden exits across the two smaller panels but lost 18 valid neutral acknowledgments on questions and later exceptions. Narrowing to complete declarations in `H2` preserved all 18 acknowledgments while blocking ten forbidden exits.
- Across all 818 new checks the effects of `TPWC`, the corrected ordinary receipt guard `safe` and `H2` were disjoint. Each combined record matched the applicable isolated change or the original control. The corrected final variant retained these records.

## Reproduction

The reviewer fixed the primary inputs and expectations before candidate outputs, then separately locked the two follow-up panels before testing their target changes. Of the 578 primary checks, 430 ran end to end and 148 took control after an actual first checkout response. Controlled continuations and earlier dispatch checks grade transmitted actions without assigning completion. The simulated model and shop answered current requests locally. No archive, paid evaluation or live service ran.

Reproduction requires the protected definitions, harnesses and traces outside Git. Use CPython 3.12 with assertions enabled, verify the input locks and pinned source hashes, rerun all eleven panels on each disposable copy and check the eight prior control digests against the v8 implementation review. The aggregate records only counts, version and digests. Missing panels for isolated variants were outside their comparison scope.
