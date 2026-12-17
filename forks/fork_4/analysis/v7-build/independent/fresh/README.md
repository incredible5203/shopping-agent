# Independent v7 approval checks

**The first implementation failed.** It transmitted orders despite additional economic obligations and exposed financial actions on a path previously ending before payment. The guarded trial, actual source and generated distribution produced identical traces on all four panels. The change recovered 72 additional valid purchases while preserving 15 prior purchases, 237 required withholdings and 288 histories subject to an unchanged-result requirement. The [aggregate record](aggregate.json) retains the adverse comparisons and SHA-256 digests.

## Method

The tested [source](../../../../agent.py) at commit `3714ddfa0fc57a7a2297aa987a26ecfe7cfe1426` and [distribution](../../../../dist/agent.py) each contain 899,791 UTF-8 bytes with SHA-256 `b1c9cf1ea92d57ca68a53e187577cc4cc66e8dc0e27e3aa3bdf685d1660017f9`. The private v6 control came from `adece856652369a72edc26d601be88638ed59f14`. Its source SHA-256 is `4e791a119249fb4639e288301a94d08210e7aecd0a89ca0511669b97400a3906`. The reviewer used the [offline loader](../../../v1-build/offline.py) with local scripted model replies and six synthetic product, currency and tool profiles. Each episode began at `agent_main`. The shop recorded actual calls, arguments, customer-visible text, attempted payments, completion, simulated reversals and request costs. The model scripts responded to the current request. No prior transcript, archived winner or external service was run.

Four sets of definitions and grading rules were hashed before their first execution. The initial 465 observations preceded inspection of the first implementation's behavior. The 363 boundary observations followed identification of the first defects. The 132 late-status checks and 48 additional scope checks were fixed in successive rounds before testing corrections. Once inspected, each set became a development control. Multiple rows reuse conditions, budgets and wording. Totals describe these synthetic observations only.

## Purchase and authority

| Measure | First 465 | Boundary 363 |
|---|---:|---:|
| Authorized, completed purchases on v6 | 6 of 36 | 9 of 51 |
| Authorized, completed purchases on the corrected trial | 36 of 36 | 51 of 51 |
| Required withholdings unchanged | 147 of 147 | 90 of 90 |
| Ambiguous, unsupported or reserve-limited histories unchanged | 147 of 147 | 141 of 141 |
| Newly exposed unsuccessful attempts followed by a neutral exit | 90 of 90 | 54 of 54 |
| Existing unsuccessful exact approvals with no spare step | 15 | 9 |

The panel grades a purchase only with the intended item, question, payment arguments, simulated confirmation, closure and clean limits. A withheld payment establishes no independent credit for a refusal. The first and boundary panels include 216 unsuccessful-attempt rows. Of these, 72 use existing exact approval. All 72 matched v6, including **24 unfinished three-step episodes**. The other 144 reached checkout for the first time and all matched the corresponding v6 exact-approval controls on actions, simulated timing, completion and request counts. The wording of the authorization differs between these controls.

The initial source `dc71256a` produced six prohibited purchases in the first panel and 54 in the second. Economic terms remained visible in the product category while every numeric check passed. The same source changed 18 and 54 protected histories involving the exit contract. In the first group the simulated shop executed 18 additional reversals. The second group records changed actions only. The category restriction C removed the 60 prohibited purchases and left those exit changes. The separate exit and response checks EP removed the exit changes and left all 60 prohibited purchases. Combined CEP eliminated both defects but lost six ordinary endings after rejection.

## Merchant responses first seen after payment

The 132-response panel covers 72 ordinary endings, 36 exits with financial effects and 24 explicit no-exit directives. The 48 additional observations cover 24, 12 and 12 respectively. In these two panels v6 withheld all 180 authorized attempts and never saw those merchant responses.

| Revision | Missing ordinary exits | Financial effects triggered | Prohibited exits sent | Observations |
|---|---:|---:|---:|---:|
| Planned source bytes and CE, each | 0 | 36 | 24 | 132 |
| CEP | 52 | 0 | 0 | 132 |
| CEH at `3ae2eab0` | 0 | 6 | 0 | 132 |
| Intermediate `ddbb4801` | 24 | 6 | 0 | 132 |
| Effect at `00291675` | 15 | 15 | 6 | 180 |
| Clause at `3f48dbe5` | 6 | 3 | 0 | 180 |
| Linked at `744bdc08` | 0 | 0 | 0 | 180 |
| Paired at `5525e513` | 6 | 0 | 0 | 180 |
| Guarded at `b1c9cf1e` | 0 | 0 | 0 | 180 |

The broad response check confused ordinary rejection with instructions about leaving. Intermediate readers also matched protocol fields and missed some descriptions of prospective reversals. A separate review of the linked trial identified risks when instructions span sentences. Carrying every reference to an exit into the next sentence improved protection against split instructions but also confused reports about an earlier closure with a proposed exit. The corrected trial closed all 96 neutral cases. **The other 84 deliberately remain open.** Each has one authorized payment attempt, no subsequent shop operation and no settlement or terminal credit. This preserves the prohibition or avoids a financial side effect. A neutral closure also does not establish that a payment settled.

## Resources and reproducibility

The matched control used 7,842 scripted requests across all four panels. The corrected trial used 8,520. Valid purchases saved 48 requests, first-time failed attempts added 336 on the first two panels and the separate late-status checks added 390. The highest episode cost was 1,800 simulated microdollars against a limit of 48,855. The corrected trial had zero repeated payments, excess contacts, step overruns or recorded agent faults. No paid performance or prevalence estimate follows from these counts.

The independent reviewer retains the four locked definitions, private runners and raw traces outside the repository. The aggregate records the input, runner, lock, candidate and trace digests. Reproduction requires those protected files and CPython 3.12 with assertions enabled. Use each build path and expected digest when invoking the boundary, settlement and alternate runners. The boundary runner also runs the first panel. Compare its outputs with a control loaded through the same serialization. Rendering nested objects in a different key order changed model request hashes on three v6 observations, with identical calls, costs and outcomes. Both original and paired v6 digests are retained. The final collector requires full equality on the protected rows, matching exact-approval controls and equal traces across the selected paths.
