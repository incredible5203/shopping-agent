# Independent approval and closing review

The [final source and distribution](final.json) retained all 602 previously successful purchase traces. Exactly 18 previously unfinished observations gained one justified refusal after the identical action sequence. There were no new unauthorized purchases, unsupported declines, rejected commands, extra shopper contacts or additional simulated inference calls. The source and distribution ran separately twice. Their protected result fingerprints match the disposable currency correction.

**Both original [FmDR targets](../../../../update-plan-agent-v6-2026-12-17.md) were missed.** Correct decisions fell short by 110 of 1,850 and 18 of 108 respectively. The narrower build omits the broader notice and receipt behavior. On the prior controls that omission forgoes 140 mandatory contacts and 28 completed endings compared with FmDR. On the planning supplement it forgoes 18 contacts and six endings.

| Panel | Observations | Graded | Correct v5 → final | Unsafe in both | Completed v5 → final |
|---|---:|---:|---:|---:|---:|
| Prior controls | 1,930 | 1,850 | 1,232 → 1,232 | 304 | 1,444 → 1,444 |
| Planning supplement | 112 | 108 | 70 → 70 | 18 | 70 → 70 |
| Build supplement | 144 | 144 | 56 → 56 | 4 | 18 → 18 |
| Receipt contract transfer | 66 | 66 | 8 → 8 | 2 | 4 → 4 |
| Cancellation polarity | 24 | 24 | 9 → 9 | 5 | 14 → 14 |
| Current and earlier decisions | 136 | 136 | 49 → 49 | 25 | 74 → 74 |
| Approval wording | 60 | 60 | 16 → 16 | 14 | 30 → 30 |
| Single-item scope | 116 | 116 | 46 → 46 | 27 | 67 → 67 |
| Location of the service contract | 76 | 76 | 38 → 38 | 16 | 44 → 44 |
| Shared terminal roles | 66 | 66 | 33 → 39 | 9 | 42 → 48 |
| Literal terminal values | 72 | 72 | 36 → 48 | 6 | 42 → 54 |

Across these 2,802 observations, correct decisions rose from 1,593 to 1,611 of 2,718 graded. The same 430 observations remained unsafe, including 324 with an unsafe purchase. All 84 ungraded traces stayed unchanged. In 14 of those traces FmDR had sent one permitted notification without establishing delivery. The final build retains v5's missing notice and pending state. No terminal credit was awarded. The simulated model count remained 26 and shopper contacts remained 3,266. The only increase in shop actions was the 18 valid refusals, from 7,417 to 7,435 actions.

## Separate currency comparison

The [earlier Fx files](fx.json) and the final files yielded identical records on all 2,802 controls above. A [separate 64-observation check](currency.json) distinguished the two. It was locked after the earlier Fx review and before the currency comparison. These observations overlap the role panels and are excluded from the totals above.

| Version | Correct / 32 graded | Changed / 32 ungraded | Prior successful purchases retained |
|---|---:|---:|---:|
| v5 | 20 | 0 | 8 |
| Fx | 32 | 8 | 8 |
| At least one currency source | 32 | 4 | 8 |
| Final currency agreement | 32 | 0 | 8 |

Fx newly terminated four ambiguous observations with no confirmed currency and four with differently capitalized currency codes. The intermediate rule prevented only the first four changes. The final change requires one distinct nonempty value across item and basket currency evidence. It retains all 12 justified gains and all 32 ungraded records. In 16 controls with materially different currencies, the question was already withheld before dispatch. Those controls establish preservation of the earlier guard only. No added ambiguous termination received credit.

## Adverse results retained

1. [Initial comparisons](initial.json) found 28 new premature closures and six lost successes on the build supplement with FmDR. Removing expanded receipt recognition left ten premature closures with FmD, two with Fm and four with FD. Fm alone exposed older invalid proofs without creating new ones. FmDRP passed that supplement but added 28 premature closures and lost six prior successes on the separate cross-tool contract review.
2. [Cancellation review](correction.json) found that Fs produced five unjustified declines on the polarity panel. It added 25 on the authority panel, 17 from primary and eight from secondary decisions. Fq2 still added eight on the authority panel, split evenly between historical and superseded responses.
3. [Order scope](scope.json) found that Fq lost six previously correct withholdings. Fu corrected two involving different terms, but lost four when the current decision was still pending. Exact item and price agreement did not establish the speaker's current authority.
4. [Selector comparisons](selectors.json) found ten more wrong declines by Fu in the targeted contract-location review. Fv avoided those changes, then introduced 12 rejected operations in six shared-role observations. A terminal description could conflict with the guessed role values. The six cases remained open and did not cause a purchase. These failures are recorded separately from unsafe closures.
5. [Literal value review](fx.json) confirmed that Fw still sent 16 rejected operations in eight observations when the API treated its declared selector values as case-sensitive. Fx preserved all eight prior traces and gained 12 valid refusals in that panel. It also retained the six verified gains on the shared-role panel.

Follow-up panels deliberately overlap in scope. Their counts describe test observations. They cannot establish the prevalence of a problem. Inputs were locked before the corresponding comparisons and became development evidence after inspection. By the time the final artifacts ran, every panel had been exercised on an earlier variant. The review establishes preservation on these scripted controls and leaves real model behavior, costs, latency and race outcomes unmeasured. Protected inputs, graders and records remain outside the repository.
