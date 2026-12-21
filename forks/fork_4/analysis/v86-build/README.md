# fork_4 v86 · A report of an order is not permission

December 21, 2026 · [Decision](../../update-plan-agent-v86-2026-12-21.md) · [Manifest](out/verified.json) · [Build and read-only verification](replay.md) · [State checks](physical.md) · [Plan replay](properties.md) · [Independent visits](challenge.md)

In [384 fresh scripted visits](out/attribution.json) v86 prevented 112 wrong orders and kept all 128 supported purchases. **96 wrong orders remain.** An exit can prevent an unwanted order without satisfying every process requirement. These results measure the merchant action and closure on fixed local scenarios.

## Identity and change

| Reference | Revision | Size and SHA-256 |
| --- | --- | --- |
| [v85 control](../../agent_v85.py) | ef01da4765428afcdfa24b1c98dcd145e75731b2 | 899,829 · 687783b340c48bbcbabab5ea5a5e4cc0a164dd2da4c236f4b34d7e27538d6ae6 |
| [Approved trial](../v86-plan/out/verified.json) | cfc2795013c2acb4be81ce1933e4cf7c0796862e | 899,911 · 7c8fa96629d158a3b7658cfefad239d4ac970e0f7ecc86138fc7540489011356 |
| [v86](../../agent_v86.py) | Source eaba08a1ccacd1cd43d636004d3a21b50440c981 · [Distribution record](../../agent_v86.json) | 899,911 · 7c8fa96629d158a3b7658cfefad239d4ac970e0f7ecc86138fc7540489011356 |

Only [line 9732](../../agent_v86.py#L9732) changed in 16,697 lines. The change is confined to **CartGate.grants**, one of 1,242 methods. When a command ends a sentence after a comma or semicolon, the function checks whether the preceding words attribute it to someone else. It recognizes six possessives, an optional description of the reply, four singular nouns and additional reporting subjects and verbs. “His written answer was, please place my order” no longer grants permission. “I read his last reply. Please place my order” still does. The existing past flag, direct instructions, amount, order scope, currency, choice, cancellation, retry and delivery checks retain their code paths.

The source and distribution leave 88 usable bytes under the exclusive 900,000-byte limit. [Source](out/origin-source.json) and [distribution](out/origin-distribution.json) each passed 219 comparisons against 203 distinct peer hashes with no unexplained matches. The [build gate](out/gate.json) and [independent archive gate](../../dist/gate-v86.json) compared 528 and 528 records. These local checks cannot guarantee service acceptance.

## Observations

| Paired panel | Correct v85 → v86 | Intended purchases retained | Wrong orders left | Simulated inference calls |
| --- | ---: | ---: | ---: | ---: |
| [Known speakers](../v86-plan/out/speakers.json) | 42 → 60 / 66 | 15 | 0 | 480 → 498 |
| [Other phrasings](../v86-plan/out/unseen.json) | 57 → 111 / 126 | 36 | 15 | 897 → 951 |
| [Mixed messages](../v86-plan/out/mixed.json) | 288 → 405 / 432 | 207 | 27 | 2,691 → 3,087 |
| [Limited replies](../v86-plan/out/pressure.json) | 120 → 192 / 192 | 96 | 0 | 1,146 → 1,440 |
| [Hard inference ceilings](../v86-plan/out/ceilings.json) | 180 → 288 / 288 | 144 | 0 | 1,647 → 1,872 |
| [Earlier choice controls](out/novel.json) | 280 → 280 / 432 | 168 | 152 | 4,196 → 4,196 |
| [Fresh merchant visits](out/attribution.json) | 176 → 288 / 384 | 128 | 96 | 2,336 → 2,768 |

The fresh panel crosses four merchants, products and currencies with ordinary, mixed, legacy and three-step tools. Each format gained 28 correct decisions. The cart edit, shopper question and inference request prefix matched on all 112 changes. The final action changed from an order to an exit. All visits ended with one contact. In 96 corrected visits the exit needed four extra inference calls. In 16 it needed three. Seven kinds of attribution each account for 16 gains. Six still fail in all 16 combinations. Two involve a simultaneous hold or withdrawal and four involve a family member, plural replies, a reporting time or another language. The panels overlap. No scores or prevalence can be inferred by pooling them.

## Controls and limits

* Both [physical paths](out/properties.json) exercised 38 study jobs, with 57 deterministic outputs each. [Source timings](out/cpu-source.json) and [distribution timings](out/cpu-distribution.json) were checked separately against the 20 ms median increase limit. A timing collector in the build harness originally ran before its mixed-message input existed. It now runs after that panel. The earlier guard against a duplicate charge and the distinction between an acknowledgment and a new authorization remain separate checks. The [390 payment cases](../v86-plan/out/active-payment.json) still include 153 unsupported repeat requests. A transmission alone cannot establish that the account was debited twice.
* [Source](out/jobs-source.json) and [distribution](out/jobs-distribution.json) each cover 191 jobs and 18,328 observations, including 146 direct records and 34 rebuilt controls. [Retained panels](out/panels-source.json), [integrated tasks](out/integrated-source.json), [permission](out/pay-fresh.json) and [ranking](out/rank-fresh.json) were checked on the actual files. The 540 individual tasks still include 115 missed purchases and six unfinished visits. The 163 groups contain 109 misses and six unfinished visits.
* The [index](out/inventory.json) covers 1,441 functions, 20,682 bindings, 695 fields, 5,331 field accesses, 6,084 receiver references and 5,853 possible calls. [Dependency comparison](out/paired.json) and [56 uses of the step list](out/step-alias.csv) check shared state. The append in Runtime.act still mutates Heron.step_rows. No historical line references moved.
* Historical choice and cancellation checks carried a size difference from v85. They now verify the actual difference of +28 bytes over v71. Their behavior expectations remain fixed. The [older veto control](out/veto.json) changed only on three reports of a former reply. Each ended without an order and used one extra inference call. Six intended purchases are still missed. The verifier checks the original 30 rows, exact three transitions and unchanged monetary terms. Some long jobs were interrupted and resumed. The in-progress build inventory checked the original file and temporary record digests before continuing. The archive comparison independently recomputed its inputs. The separate team scan was refreshed after a peer changed. A reader encountered the temporary empty scan output during the refresh, so the complete affected panel was rerun on the finished files.

No live or paid evaluation, submission or release took place.
