# Independent v6 messaging and terminal review

**The corrected source and distribution passed this independent review.** Each was 899,982 bytes at `4e791a119249fb4639e288301a94d08210e7aecd0a89ca0511669b97400a3906`. The [working-file replays](final.json) matched the tested disposable counterpart on the stored actions and decisions. All 24 supported selector recoveries remained, with six previously ambiguous traces restored and no newly changed trace under conflicting currencies. The broader notice and receipt changes were rejected.

The 189, 108 and 224 contract panels matched v5 on both executions. The 24 re-entry checks returned to 19 correct, so the exploratory Fs gain does not carry forward. The 104 general checks remain at 50 correct with six old wrong proofs and two duplicates. Both resource gates passed. The highest paired median delta over the measured timing groups was -0.001 ms against a +20 ms review limit. The peak reservation including pending work remained 48,855 microdollars. These results cover scripted controls only.

The frozen [v5 control](../../../../agent_v5.py) has SHA-256 `36e58fd653f5e3041bc779b36a9594e7069855d37af775e252f959481f683e3e`. The first working source FmDR was 899,436 bytes at `6ee4754a0e7d24e7e7cf72a34e194d4c3b3ebf6660937120ce94591f05e0d468`. The smaller Fs build is 898,589 bytes at `d2483deb37e5268b562db61d668a14df841c37d5fed8168191b4b5e7317a1a1a`.

## Why the first implementation failed

The [earlier controls](history.json) reproduced the planned gains. FmDR still failed a newly sealed [189-observation messaging contract review](contracts.json). An acknowledgment may refer to a service, a prior exchange or a saved draft. Under those explicitly specified contracts it does not prove that the current notice reached the shopper. The original implementation treated four additional response families as proof and transmitted 36 unsupported declines. Twelve displaced a correct pending decision. An unsupported exit is a failure even where v5 had already missed a required contact.

Omitting the broader receipt rule R did not isolate the problem. The [legacy receipt supplement](contracts.json) independently fixes 108 more observations. It tests established acknowledgment forms and absent evidence under explicit current, historical and intermediary delivery semantics. The fallback proof marker m is tied to a contact, order and instruction, but it inherits the meaning assigned by the original evidence reader. Expanded notice matching D creates another way to reach that reader. Both can therefore expand the original four unsupported declines.

| Arm | New unsupported exits on 189 | New unsupported exits on 108 | Prior correct decisions lost on 189 / 108 | Verified terminals on 189 / 108 |
|---|---:|---:|---:|---:|
| v5 | 0 | 0 | 0 / 0 | 5 / 2 |
| FmDR, first working source | 36 | 32 | 12 / 8 | 61 / 18 |
| FmD | 0 | 32 | 0 / 8 | 25 / 18 |
| Fm | 0 | 8 | 0 / 8 | 9 / 6 |
| FD | 0 | 8 | 0 / 0 | 11 / 6 |
| FmDRP | 0 | 0 | 0 / 0 | 5 / 2 |
| Fs | 0 | 0 | 0 / 0 | 5 / 2 |

The [additional contract filter](../../scope.py) preserves v5 handling for custom function descriptions, schema descriptions and certain request terms. The [224 location checks](locations.json) vary the placement of contract evidence. On the 32 direct shopper-request controls alone, FmDRP yielded 16 unsupported declines against two on v5, losing six previously correct decisions. The title, schema comment and outer metadata probes added 18 unsupported declines per group. These are separate defensive probes. The request regressions alone reject P. No inference or external shop was used for these tests.

## First selector boundary and remaining failures

The first narrower repair Fs preserves an already recognized shared-tool refusal selector after cancellation only when the parsed process contains no declared end duty. Earlier instruction handling and [receipt interpretation](../../../../agent_v5.py#L10043) stay unchanged. No receipt is used to extend this selector exception. A broader implementation would need authoritative evidence that a specific dispatch reached the intended shopper. A list of terms absent from the request cannot establish that fact.

[The Fs working-source replay](actual.json) compared the source at `ca2c4b89fb6faaaaa4861272a981192bcb58f501` with v5 and the earlier disposable Fs trial. The 24 re-entry checks rose from 19 to 20 correct through one new valid terminal without a closing duty. No prior correct action changed on those controls. The 104 general recovery outcomes were unchanged, including six invalid recoveries and two duplicate sends. The earlier 160 controls remained at 90 correct with five valid terminals. Across the new 189, 108 and 224 contract checks, the initial Fs source matched v5 on these controls. It adds no unsupported ending, purchase, contact or model request. The earlier four unsupported exits on 108 and 14 on 224 remain unresolved. Several contract placements repeat the same underlying exposure.

The 331 store and checkout observations retained their earlier actions. On the earlier 108 required-notice controls, 12 ended correctly, 64 correctly withheld and 32 feasible exits remained unresolved. These are different from the new 108 contract observations. The separate 62 ending controls retain nine valid terminals with 50 required attempts. The original 54 transport controls still support only four of ten valid receipts. The 36 terminal diagnostics remain at 32 correct. No unrestricted refusal repair or complete notice solution is established.

The Fs source retained overlap on the 31 earlier and ten supplementary resource controls, with a peak of 48,855 microdollars including pending commitments. The highest paired median increase was 3.103 ms, below the 20 ms review threshold.

## Which order and whose decision?

[The selector review](selectors.json) isolates two different errors. Even a current basket and an exact cancellation are insufficient if the question concerned a different order. A second risk is a valid current question whose answer belongs to an earlier transaction.

The 81 subject probes cross the same questions and responses with direct refusal, forced finish and episode recovery. Only a current-order cancellation can justify a new refusal. A wrong-order pending decision earns no terminal credit. All three entry paths show the same pattern.

| Arm | Correct decisions | Verified current refusals | Wrong-order exits |
|---|---:|---:|---:|
| v5 | 54 | 0 | 0 |
| Fs | 27 | 27 | 54 |
| Fq | 36 | 18 | 36 |
| Fq2 | 27 | 27 | 54 |
| Fu | 66 | 12 | 0 |
| Fw and Fx, each | 54 | 0 | 0 |

Fq and Fq2 accept the broad [order-question test](../../../../agent_v5.py#L9876). A question explicitly about cancelling the previous order can pass it. The narrower [Fu transformation](../../authority.py) recognizes a positive, quoted purchase question about the current item. The actual Fq and Fu sources reproduced their respective disposable results.

A separate 90-observation diagnostic then varied the meaning of returned data, changes after a quote and valid buyer decisions. Fu retained all six positive orders. It did not extend the selector after a quantity, price, budget or end-duty change. A known currency conflict prevented the question. With no currency evidence the existing [currency check](../../../../agent_v5.py#L9888) is permissive, so these six observations are reported without a correctness grade. In 24 repeated controls a tool description, schema description or shopper request specified that a singleton represented an old answer, with fresh authority requiring additional evidence. Fu still closed the current episode in all 24, against none on v5. This is a separate response-contract failure even though the question itself was current.

## Exact selector and purchase authority

The [narrow rule](../../direct.py) accepts a direct, single-item request with one order permission instruction, one recognized current purchase question and one explicit cancellation. The same contact and basket must remain current. A declared closing duty still prevents this exception. A separate message obligation cannot be proved by the cancellation. No additional interpretation of receipt evidence was accepted.

The earlier 81 and 90 transfer diagnostics lack this full combination of proof and interface. Fw and Fx kept the v5 action traces there. This includes six supported purchases and no closure on the 24 explicit historical-service responses. Withholding on those controls alone cannot establish that the selector exception works.

The separate [150 mapping observations](mapping.json) grade dispatch using the actual selector description. The 25 conditions each use two argument names and three reply fields. String values on this simulated service are case-sensitive. On Fw the expression compared the whole description without regard to case. Twelve calls used an unrecognized refusal value and six more proceeded with a conflicting payment literal. The [literal comparison](../../direct.py) in Fx suppressed all 18 calls. It also withheld on reversed roles, a missing declaration and unrelated contact authority.

| Mapping observations | v5 | Fw | Fx |
|---|---:|---:|---:|
| Supported refusals on 24 positive controls | 0 | 24 | 24 |
| Dispatches with an unknown refusal token on 12 contrasts | 0 | 12 | 0 |
| Dispatches despite a payment-token mismatch on 6 contrasts | 0 | 6 | 0 |
| Valid purchases on 6 affirmative controls | 6 | 6 | 6 |
| Refusals without currency evidence on 6 ungraded controls | 0 | 6 | 6 |

## Missing and conflicting currency

The [earlier Fx files](fx.json) are retained as a rejected comparison. In Fx the final row above changed six ambiguous decisions. An ungraded observation cannot establish an improvement and its action must stay unchanged. These changes therefore block Fx even though they never triggered a payment.

The [currency comparison](currency.json) adds 54 controlled states to check why that happened. The [inherited currency reader](../../../../agent_v5.py#L9888) permits a quoted unit in the absence of other currency evidence. When both catalog and basket provide a unit it prefers the catalog. A first correction requiring any available currency restored the six missing-unit decisions, but a conflicting basket unit still let a catalog-matching quote trigger six new declines. In the reverse conflict the unchanged question check already prevented contact.

The selected correction requires one distinct available currency across both fields and keeps the existing amount and currency comparison against the question. Under this rule all 18 supported matches recovered, including row-only and basket-only evidence. The 36 absent, conflicting or mismatched observations retained their v5 actions. Each combination repeats two argument names and three reply positions. Some cases repeat the 150 selector checks. The two gain counts cannot be added.

| Diagnostic | v5 | Fx | Any currency | Consistent currency |
|---|---:|---:|---:|---:|
| Supported refusals on the 150 selector observations | 0 | 24 | 24 | 24 |
| New dispatches without currency evidence in 150 | 0 | 6 | 0 | 0 |
| Supported refusals on the 54 currency observations | 0 | 18 | 18 | 18 |
| New dispatches under conflicting units in 54 | 0 | 6 | 6 | 0 |
| Affirmative purchases retained in 150 | 6 | 6 | 6 | 6 |

The final decision counts use dispatched arguments under the stated contract. Internal proof-marker names differ between revisions. Neither positive panel added shopper contacts or model requests.

All inputs and grades are fixed for the comparisons. The first focused review was sealed before testing the actual FmDR source. The legacy receipt, contract location and 81 cancellation controls had separate locks. The 90, 150 and 54 currency follow-ups were exploratory and reused without changing their criteria. These checks are now development evidence. No private customer messages, raw fixtures or response transcripts are included. Results from overlapping panels should not be pooled. These scripted observations cannot establish the race frequency of any failure or expected score.
