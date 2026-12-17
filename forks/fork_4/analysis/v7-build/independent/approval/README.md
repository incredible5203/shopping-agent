# Independent approval checks for the v7 build

The [working source](../../../../agent.py) and [distribution](../../../../dist/agent.py) each reproduced every original and supplementary result of the guarded trial. We executed both files separately and verified the source against commit `3714ddfa0fc57a7a2297aa987a26ecfe7cfe1426`. The verified file size is 899,791 bytes and the SHA-256 is `b1c9cf1ea92d57ca68a53e187577cc4cc66e8dc0e27e3aa3bdf685d1660017f9`.

The [replay report](correction-panels.json) compares corrections on the [development controls](../../../v7-plan/independent/README.md) committed at `e138ce21f7aece8f3e78af0cfb874639f8d72abc`. We verified the committed reports, protected inputs, runner and grader fingerprints. All tests are offline, with scripted decisions and simulated stores. They establish neither a live score nor the frequency of these conditions.

## Original panels

| Checks | v6 | Guarded trial, source and distribution | Preservation |
|---|---:|---:|---|
| Entry approvals | 1,176/1,311 | 1,239/1,311 | 63 new valid purchases. All 12 previous purchases, 1,164 mandatory withholdings and 267 ambiguous records preserved. |
| Additional contracts | 198/230 | 212/230 | 14 new valid purchases, all 198 mandatory withholdings and 80 ambiguous records preserved. |
| Seeded dispatch | 81/135 | 81/135 | All 144 records preserved, including nine ambiguous states. The seeded stores lack fresh cart evidence. |

The primary and additional controls had no lost prior success, changed successful action, extra contact, extra inference request or step violation. A withheld charge alone cannot establish a justified decline. The panels overlap, so their gains cannot be added.

All 128 three-step paths in the [lifetime panel](../../../v7-plan/independent/lifetime.json) stayed unchanged. Retaining room for an ending still misses 14 purchases that could have succeeded without a reserve. At eight steps the new path attempted 112 authorized payments. Fourteen were accepted and 98 ended with a separate refusal after unsuccessful or unresolved checkout. No second payment reached the shop. Requests rose from 2,016 to 2,410 across the 256 cases. The new attempts used the same actions and requests as the established exact-price single-use approval in v6.

On the [128 four-step controls](../../../v7-plan/independent/reserve.json), 14 purchases and 98 refusals after checkout also matched the single-use control. The other 16 remained early exits. Requests rose from 1,008 to 1,010. Fourteen cases used one more and twelve used one fewer.

The [settlement subset](../../../v7-plan/independent/settlement.json) repeated 16 observations at each budget. At four and eight steps, the same 14 cases sent one authorized payment and then a distinct refusal without arguments. The calls and simulated timing matched the established single-use control. No second charge, shopper message or assertion of nonpayment was sent. **Settlement remains unknown** even though the episode closed. The audit gives these cases no additional credit.

## Supplementary exit checks

The [72-case panel](exit-contracts.json) was fixed after examining the first correction. The [48-case panel](adjacent.json) was fixed after examining the linked-sentence correction. Scores use the same definitions across trials. Each family repeats two products, two reply categories and two step limits. A required acknowledgment records a decision. A prohibited command would impose a financial effect or violate an explicit prohibition. An unattempted purchase cannot expose either condition.

| Trial | Required exits sent / 32 | Prohibited sent / 40 | Required sent / 16 | Prohibited sent / 32 |
|---|---:|---:|---:|---:|
| v6 | Unreached | Unreached | Unreached | Unreached |
| [Initial working copy](initial-source.json) | 32 | 40 | 16 | 32 |
| [First correction](first-correction.json) | 8 | 24 | 16 | 32 |
| [Broad effect scan](effect.json) | 16 | 0 | 8 | 8 |
| Same sentence | 32 | 0 | 16 | 24 |
| Linked sentence | 32 | 0 | 8 | 16 |
| Paired sentences | 32 | 0 | 16 | 0 |
| Guarded trial, source and distribution | 32 | 0 | 16 | 0 |

The broad scan matched a response metadata key as an ending action. It left 28 previously closed cases pending at each of four and eight steps, split evenly between uncertain settlement and fee updates. Restricting the scan to a sentence missed effects in the next sentence. Requiring a pronoun or modal and a money term missed separate prohibitions and conditions. Checking negation too late also blocked an explicit no-fee acknowledgment. The paired and guarded trials normalized the text first and checked both sentences. These panels do not distinguish the last two trials.

The simulated contracts authorize one attempt in every supplemental case. v6 declined before that attempt, using 576 and 384 scripted requests respectively. Each correction used 720 and 480. Blocking a prohibited action leaves the episode pending in these stores. Those pending cases are counted separately from missed duties. No retry or additional shopper contact reached the store.

The checks cover the sampled wording, tool schemas and direct or adjacent effects. Longer references, unfamiliar language and undeclared merchant behavior remain unverified. These tests use no paid provider or archived agent.
