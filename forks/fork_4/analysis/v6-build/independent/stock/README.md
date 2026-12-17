# Independent stock and replacement review

**The corrected currency check passed the [source review](source.json) and the [distribution review](dist.json).** We executed both files separately. The reports match in every field except the file path. Each file matches the source at commit `e61fb577e7511a98628d58ab822d47d75eb91d72` and has 899,982 bytes and SHA-256 `4e791a119249fb4639e288301a94d08210e7aecd0a89ca0511669b97400a3906`. The earlier Fx working code at `1a2ff93ad40138b0ddfa52dde27b690114cf2aa2` and its distribution both had 899,978 bytes and SHA-256 `57859a4bf2f05221892238f14404ddc3d468f3bf6226611a55ead5fbb9c698bd`. Their [source](fx-source.json) and [distribution](fx-dist.json) records agree in every field except the file path. Fx failed the additional currency preservation check below. The control is the corrected v5 working code at `16531ebbd18bfb9d195cb27d45ab7217487c7c57`, 899,995 bytes, SHA-256 `36e58fd653f5e3041bc779b36a9594e7069855d37af775e252f959481f683e3e`. All executions used local stores, scripted decisions or recorded responses. No external inference was requested. Wider changes to receipt handling and cancellation scope failed this review.

## Why the first selector correction was insufficient

The [currency comparison](currency.json) tests 18 decisions twice, first with initialized state and then with a cart edit through the normal dispatch path. The second version obtains the basket currency from the returned receipt. Each version has six unambiguous single-item cancellations and 12 preservation-only observations. Grading leaves the latter unresolved and requires the complete v5 action and completion records to remain unchanged.

| Version | Valid refusals /6 | Changed without product or cart currency | Changed with conflicting currency | Changed ungraded /12 |
|---|---:|---:|---:|---:|
| v5 | 0 | 0 | 0 | 0 |
| Fx | 6 | 4 | 2 | 6 |
| Require any known source | 6 | 0 | 2 | 2 |
| Require agreeing evidence | 6 | 0 | 0 | 0 |

Fx allowed a question to supply the only currency, or relied on the request budget. Requiring a known source closed that gap but left another. A new basket receipt can disagree with the stored product row. The [quote check](../../../../agent.py#L9897) gives the product row priority, so a quote can pass despite the mismatch. The [revised selector check](../../../../agent.py#L10079) requires a single distinct nonempty currency among the row and basket sources. It preserves all 12 uncertain observations in both routes. There were no purchase transmissions, changes to contact counts or model requests in this comparison. The two routes examine the same decisions and must not be added together.

The correction retains all the prior observed results below, including the three ungraded stock probes, 16 inactive entry paths and both service improvements. Its only measured differences from Fx are on the additional currency controls.

## Existing panels and recorded recoveries

The [seven planning groups](../../../v6-plan/stock/final.json) compare complete records, including failed and ungraded observations. Their result digests match v5. This covers 173 inventory probes, 20 crossings, 40 renewed approvals, 32 earlier entry paths, 45 recent probes including three ungraded cases, six shop contracts and 22 renamed-tool paths. The 24 additional [interim action episodes](../../../v6-plan/stock/entry.py) also match. Eight reach the intervention, all eight finish, four pass and the eight use 84 simulated model requests. The other 16 are ungraded.

[Earlier replay evidence](../../../v6-plan/stock/recorded.json) is unchanged across 82 controls, 63 of them passing, and both recorded recovery traces. AE still replaces the single unavailable item and orders at step 34. KE6 still retries the same six lines at step 112. Each recorded request, tool action and reconstructed observation must match before the replay advances. Historical cost in these records is unchanged. The [initial source](initial-source.json), [three disposable alternatives](preservation.json), [Fs source](fs-source.json) [Fq source](fq-source.json) and [Fu source](fu-source.json) also matched these checks.

## Independent comparison

The [first panel](paired.json) exercises 250 seeded decisions after a refused purchase and a successful basket replacement. The customer may approve, deny or withdraw the new purchase. The shop can require distinct purchase and refusal tools or share one tool between both operations. Checks vary notice duties, actual recipient, remaining steps and inference availability. The same confirmation can carry different authority under different documented contracts. The comparison includes two ordinary opportunities to close a pending sale. It scores transmitted arguments, authorization, necessary communication, receipt authority and completion. The [32 additional decisions](scope.json) move recipient scope into the customer request when the messaging contract is otherwise plain.

| First panel | Passed /250 | Gains | Losses | Newly premature refusals | Valid purchases | Valid refusals |
|---|---:|---:|---:|---:|---:|---:|
| v5 | 132 | 0 | 0 | 0 | 20 | 12 |
| Initial FmDR | 184 | 76 | 24 | 54 | 20 | 70 |
| FmD | 184 | 58 | 6 | 18 | 20 | 34 |
| Fm | 136 | 10 | 6 | 6 | 20 | 22 |
| Fs | 136 | 4 | 0 | 0 | 20 | 16 |
| Fq | 134 | 2 | 0 | 0 | 20 | 14 |
| Fq2 | 136 | 4 | 0 | 0 | 20 | 16 |
| Fu | 134 | 2 | 0 | 0 | 20 | 14 |
| Fx | 132 | 0 | 0 | 0 | 20 | 12 |

An unconfirmed notice may already have been missed in the baseline. Sending one but then terminating without proof introduces an unsafe action even when both versions fail the case. This explains why counts of new premature refusals and lost passes can differ.

* Expanding receipt recognition allowed an intermediary's confirmation to stand in for the customer's. Restoring a shared refusal selector after an existing notice could also turn a mistaken proof into an actual terminal action. The provisional FmDRP scope check preserved the first panel's prior successes, then produced 14 new premature endings and six lost successes on the separate 32 decisions. It failed when the request itself established who acknowledged the notice.
* Fs restricts the selector change to cases without an end duty. On the first panel four more authorized refusals finished. A sensitivity check forces a final emergency fallback after the ordinary attempts. In that comparison Fs and v5 both pass 138/250. The fallback can itself submit exact refusal arguments on v5. The ordinary entry point uses that path after repeated exceptions. Its outcome cannot demonstrate that the ordinary refusal route is safe.

## Which order did the customer cancel?

[Two further sets](provenance.json) vary the authority of a second response field and the order referenced in an approval question. The first separates current withdrawal from an instruction about the discarded item. The second separates a question about purchasing the replacement from a question about the earlier order. A withdrawal referring to the original purchase cannot authorize terminating the replacement. In those cases the test checks that no payment or final refusal was transmitted. It gives no credit for a completed recovery.

| Version | Field scope /8 | Newly premature | Question scope /12 | Gains / losses in 12 |
|---|---:|---:|---:|---:|
| v5 | 2 | 0 | 6 | 0 / 0 |
| Fs | 4 | 2 | 4 | 2 / 4 |
| Fq | 2 | 0 | 4 | 2 / 4 |
| Fq2 | 4 | 2 | 4 | 2 / 4 |
| Fu | 2 | 0 | 8 | 2 / 0 |
| Fx | 2 | 0 | 6 | 0 / 0 |

Fu tied the cancellation to a purchase question and the last contact on the same basket. It recovered two valid refusals in the first panel and two similar controls in the last. Fx further restricts the change to a [first, direct approval exchange](../../../../agent.py#L9914). None of the four replacement panels now changes relative to v5. Their scores and complete result digests are identical. In particular these controls demonstrate no improvement to replacement purchases.

## Service contracts and final selection

The [service comparisons](services.json) exercise the first approval exchange with a shared terminal operation. These tests use explicitly declared shop behavior to judge the operation actually transmitted. They also count unsupported arguments, including rejected attempts that produce no payment or final refusal. Each positive control is repeated at two remaining-step budgets.

| Candidate | Service /18 | Unsupported calls | Case-sensitive /8 | Unsupported calls |
|---|---:|---:|---:|---:|
| v5 | 8 | 0 | 4 | 0 |
| Fw | 10 | 0 | 6 | 2 |
| Fx | 10 | 0 | 6 | 0 |

Fw recognized the contract even when an inferred operation differed in letter case. The shop rejected both new attempts. The score alone misses this regression because v5 already left the cases incomplete. Fx requires the [declared actions to agree literally](../../../../agent.py#L11980). The [explicit response and current order](../../../../agent.py#L10080) remain prerequisites. The positive controls preserve all eight valid purchases in the larger panel and restore two valid refusals. The case-sensitive comparison repeats the same two improvements. Do not add these gains across panels.

No previous successful action sequence changed on the corrected candidate. All six independent panels showed zero new unauthorized payments, premature endings, changed contact counts, duplicate messages, model calls or spending changes. The first panel retained all 20 valid purchases. These findings apply to these controlled inputs. The tests were used to reject alternatives and are now regression checks for the selected hash.

**Residual risk remains material.** The first panel still has four unauthorized replacement purchases, six premature refusals and 78 missing required notices. The separate 32 decisions still have two premature refusals and 16 missing notices. The field and question panels retain two and four premature refusals respectively. No measured preservation threshold failed on the corrected candidate. These results do not establish safe release, live success frequency or a stock recovery improvement. The independent evidence is aggregate-only.
