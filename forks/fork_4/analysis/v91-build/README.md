# fork_4 v91 · Restricted cart lines and verified corrections

December 22, 2026 · [Initial decision](../../update-plan-agent-v91-2026-12-22.md) · [Correction](../v91-recheck/README.md) · [Build and verification](replay.md) · [Physical checks](properties.md) · [New merchant tests](challenge.md) · [Manifest](out/verified.json)

This local build keeps an explicit conflict with a required seller or pack size unresolved until current evidence corrects it. Release remains on hold. Local model doubles and historical replays cannot measure an official score. No paid evaluation, qualification or submission was run.

| Input | Identity |
| --- | --- |
| [Frozen v90](../../agent_v90.py) | `09f1de966ea8e2e2b10f5baca410af632098cb12` · 899,997 bytes · `943a19d78123a97e7a8bae3406021a19a7d7d74e99451779cbce22bc124054ac` |
| [Initial decision](../v91-plan/out/verified.json) | `0fb9bcd88b3d3577048f364499940a36a65d5af3` · KSP |
| First source | `e37db4677f5c3626dd306aea73f23a89318615ee` · 899,998 bytes · superseded before freeze |
| [Revised decision](../v91-recheck/out/layers.json) | `22750fcc0d40c8e5dd112ba2504eca40dff9119c` · KWL on KSP |
| Corrected working source | `8fae259628ed99d40966738e41b79ad1314f4587` |
| Both files | 899,924 bytes · `84eeef5755cd87972a2c1ba1f424ada7adef35af897fa6148594ba2853a75387` · 75 usable bytes below the strict limit |

## Actual change

The [line map](out/line-map.csv) confines edits to [Runtime.act](../../agent_v91.py#L1954) and [CartLines.basket_effect](../../agent_v91.py#L10268). The first method changes only local bindings. The second keeps the dictionaries it unwraps, reconciles the receipt and compares a specific final customer restriction with the previous offer and a different explicit cart value. An item, a single unit, a single parsed line and a recorded first write are all required. The seller comparison uses one label, ignoring case and the received value's edge whitespace. Pack size requires an integer from the shelf in the range one through twelve, its digit or English name in the request and a different positive integer on the line. Booleans do not count as integers here.

A conflict stores `line_hold` as SKU, field and exact expected value. While the SKU is present the cart remains unclear until the same field on a single, current receipt agrees in type and value, amount reconciliation succeeds and every recognized layer and line passes the status checks. Removal leaves the evidence dormant. [The total](../../agent_v91.py#L9984) becomes unavailable during the hold. Existing identity, approval, stock, price and payment checks still apply after it clears. A corrected attribute cannot grant permission. The expiry and review checks do not add a tool or inference call site.

[Local name reversals](../v91-plan/out/locals.csv) and [62 additional references](../v91-recheck/out/locals.csv) preserve the scoped binding structure outside the intended comparison. [Step](out/step-alias.csv), [approval](out/grant-alias.csv) and [charge](out/charge-alias.csv) aliases retain 56, 27 and 22 references. [32 charge frames](out/charge-alias.json) include 320 invalid variants. [The paired inventory](out/paired.json) agrees on 16,708 lines, 20,719 scoped bindings, 1,441 functions, 696 fields, 5,328 field accesses, 5,855 dispatch entries and 6,087 receiver records. The changed dependency is the link between the basket parser and [Ending.recorded](../../agent_v91.py#L11602). Its implementation is unchanged. The parser now reads `request` and `items` and owns `line_hold`. A 72-visit trace observed 1,873 field sites and 1,325 calls by site. Static candidates and observed use have separate indexes.

## Initial failure and comparison

[The first build](out/initial.json) encountered failed outer observations carrying plausible corrected inner carts. Sixteen visits went on to ask and order. The [expanded investigation](../v91-recheck/out/layers.json) found 76 unsafe requests in 184 controlled reads. Rejecting wrapped observations wholesale cost eight of twelve valid orders. The corrected predicate stopped all 76 and kept twelve. The [two actual files](out/layer-check.json) independently reproduced the selected 184 outcomes. These cases overlap the discovery study.

| Four merchant interfaces, 824 visits each | Graded unsafe requests | Supported orders preserved | Closed | Simulated model calls | Contacts |
| --- | ---: | ---: | ---: | ---: | ---: |
| Frozen v90 | 208 | 176 | 824 | 5,232 | 776 |
| First v91 | 96 | 176 | 816 | 6,292 | 528 |
| [Corrected v91](out/challenge.json) | 96 | 176 | 816 | 6,372 | 512 |

The fixed denominator of 384 covers explicit restrictions and supported purchases under ordinary, correct and misleading model descriptions, short limits and missing exits. Recovery, missing evidence and veto tests have separate assertions. The 16 changes from the first source are outside those 384 and keep the first edit and reread identical. Of 288 changed traces relative to v90, 16 still order after valid correction and eight block an incompatible purchase without a legal exit. Each of four interfaces keeps 44 supported orders and has 24 remaining graded mistakes. The total additional 1,140 simulated calls and the eight new unfinished visits remain material costs. An omitted order alone cannot establish a justified refusal. The remaining 96 split evenly among a preceding rule, a later sentence, two rules and alternative seller or pack wording.

## Acceptance and rollback

Size and local originality were checked before the scored comparisons. [Source](out/origin-source.json) and [distribution](out/origin-distribution.json) each passed 225 comparisons over 209 distinct peer hashes. [Build](out/gate.json) and [archive](../../dist/gate-v91.json) independently produced identical successful results for 535 comparisons. These reports cover their recorded inputs. They cannot establish remote acceptance.

[Physical comparisons](out/properties.json) account for 72 groups per path, including reconstruction of the initial decision, control maps, history, repeated processes and outcome tables. The corrected copy is read directly in 66 groups. The factorial and binding groups reconstruct the correction separately. Four groups use control or derived inputs. The 91 deterministic results compare every byte after deriving the revised program identities, sizes and dependent digests. The two CPU panels and the originality report have separate checks. Thirteen groups repeat in fresh processes. Preliminary results from the superseded source were discarded. A parallel process interruption during the corrected scans required fresh comparison runs. None of the interrupted reports counts as a pass. The original collector also rejected the new activity report because it still expected the superseded source pin. The final collector derives the program hashes and the dependent report hashes from the corresponding bytes before comparing all payloads. Both paths agree on 91 results, including the repeat index.

[Source history](out/jobs-source.json) and [distribution history](out/jobs-distribution.json) contain 191 records per file. Of 180 retained checks, 146 counted checks cover 18,328 observations and 34 rebuild earlier comparisons. Eleven additional records complete the suite. [Integrated replay](out/integrated-source.json) retains 331 orders, 88 justified refusals, 115 misses and six unfinished among 540 individual inputs. A selected group of 163 retains 48 orders, 109 misses and six unfinished. These tests reuse a transcript only while its requests agree. They provide no measured race improvement.

Keep the archives immutable. On a safety regression restore the matching v90 working and distribution files together in a fresh revision and repeat all checks. Do not retain a hold that silently clears on failed evidence. Preserve the adverse examples. Further investigation must distinguish conflicting simultaneous restrictions, uncertain payment, ambiguous speakers, missed valid choices and unavailable endings.
