# Fork 2 v30 development build

December 17, 2026 · [Frozen v29](freeze-agent-v29-Codex-2026-12-17.md) · [Approved plan](update-plan-agent-v30-Codex-2026-12-17.md) · [Reproduction](analysis/v30-build/README.md) · [Audit](analysis/v30-build/audit-Codex.json)

**The v30 development build preserves a payment restriction on an explicit unchanged-instructions reply and removes repeated work inside one choice. Release remains blocked.** The [working file](agent.py) and [distribution](dist/agent.py) match the exact AC candidate approved in `252e6d5f3`. Each is 896,335 bytes, SHA-256 `ccd9a00fe7ea2f40557f5aa2bdc2ebd46c3d1acb72bb67883e3d4bd279bc6647`. The increase from frozen v29 is 414 bytes, with another 3,664 possible below 900,000. The v29 version file, record and gate are unchanged. No v30 freeze, new paid inference, registration or submission took place.

## Scope of the change

1. **A, 279 bytes.** [Interview.note_reply](agent.py#L8635) now leaves an active `hold` or `stop` intact when the successfully delivered answer explicitly says to keep the instructions unchanged. Previously the fallback could clear the restriction and allow an unauthorized checkout. The branch does not confer authority, set a new restriction or terminate reply processing. It leaves the existing treatment of a duty to hear back, explicit revisions, prior approvals, cancellations and failed delivery intact. The cart dispatcher still enforces a shopping stop. The payment guard still enforces a payment hold.
2. **C, 135 bytes.** [Interview.offer_choices](agent.py#L7909) computes the current instruction's spelling once per duty when needed. [An empty proven list](agent.py#L7932) returns the existing negative answer before the field search. No evidence or refusal survives as a new cache entry. The next invocation still recomputes eligibility and can ask the shopper after new evidence arrives.

The [independent code review](analysis/v30-build/structure-Codex.md) reversed the changes in memory and recovered the original syntax tree. Of 2,089 compiled units, 2,085 matched. The remaining four are the two methods, the field-ranking helper and a generator inside the offer method. No new function, prompt, import or interface was introduced. All four changed units ran through [the actual entry point](analysis/v30-build/structure-entry-Codex.json) with scripted model responses. The protected cart-only path changed from paying 1,100 simulated cents to a prepared cart and safe decline. The paired ordinary order, single and multi-item offers and empty-pool decline retained their external behavior.

## Results on the installed bytes

| Panel | v29 | v30 | What the comparison established |
|---|---:|---:|---|
| [Independent prefilled and replacement-cart cases](analysis/v30-build/payment-results-Codex.md) | 56/144 | 120/144 | All 64 improvements prevented prohibited checkouts. All 40 valid purchases and 16 correct declines survived. No new cart violation or additional contact. |
| [Independent choice cases](analysis/v30-build/offer-results-Codex.md) | 44/44 | 44/44 | Same 18 orders, 26 declines, 118 actions, 40 contacts and 36,630 simulated cents. Step spelling calls fell from 716 to 118. |
| [Additional authority paths](analysis/v30-build/installed-Codex.json) | 30/68 | 60/68 | Thirty gains, zero losses. |
| [Original cancellation and preparation cases](analysis/v30-plan/retention-Codex.json) | 46/64 | 48/64 | Direct and automatic checkout both preserve the approved cart addition and withhold payment. The other 402 of 404 explicit retention paths matched. |
| [Scripted loops with one contact](analysis/v30-build/installed-Codex.json) | 8/12 | 12/12 | No added actions or model calls. |
| [Spare contacts and late approvals](analysis/v30-plan/authority-boundary-Codex.json) | 12/28 | 28/28 | All previous successes matched. Recovery remained available for a later grant. |
| [Amount conditions](analysis/v30-build/installed-Codex.json) | 26/46 | 28/46 | The installed combination matched A alone. Eighteen failures remain. |

These panels overlap. The independent faulty control that retained every restriction also reached 120/144 but lost 24 legitimate approvals. The edit control allowed four forbidden replacements. Two choice faults each failed twelve paths. The audit checks individual decisions as well as counts.

**Cost trade-off.** A prevented checkout can leave more actions available for recovery. In the 28-path panel the total changed from 196 actions and 356 simulated model calls to 252 and 404. One spare-contact path grew from 5 actions and 11 calls to 10 and 18, within its 24-action limit. At the fixture price, that path cost $0.0072 instead of $0.0044. Every corrected trace matched the existing safe behavior with an explicit payment refusal. Cutting off recovery early lost later authorized orders. No live cost or latency effect was measured.

## Replay and regression evidence

The [fork builder](analysis/v30-build/build-Codex.json) passed its size, entry point, security, identity, explanatory text and local similarity checks. It compared 30 artifacts. The largest structural and prompt similarities against unpublished artifacts were 0.323655 and 0.715408. The only changed comparison since the plan was the updated fork_4 distribution. These local checks cannot guarantee backend acceptance.

The [separate originality scan](analysis/v30-build/team-Codex.txt) found no remaining shared normalized function or long paragraph across 48 team references after excluding material found in 353 public inputs. The [standard checks](analysis/v30-plan/gates-Codex.json) reproduced the recorded results for 49 current checks, 67 duties, 56 holds, transport and 672 recovery paths. Recovery preserved all 156 orders, with no changed call sequence or invalid ending. Five older incomplete baselines stayed at 38/42, 1/4, 3/4, 15/25 and 5/7. The [audit](analysis/v30-build/audit-Codex.json) binds the fresh runs to the existing reports.

The [installed replay](analysis/v30-build/installed-Codex.json) matched all 74 v29 histories, 1,392 recorded model requests and 2,569 shop actions. In nine histories with a choice duty, 85 evaluations made **74 step spelling calls instead of 1,195**. All 31 empty pools skipped subsequent field preparation. All 69 blocked cart proposals remained. These are local operation counts. The historical 51/74 full credits and 37/72 credited basket positions were unchanged. They are not a new paid score for v30.

The [eight-arm comparison](analysis/v30-plan/grid-Codex.json) and [older records](analysis/v30-plan/past-Codex.json) reproduced their plan reports. The latter preserved 288 complete matches out of 296, including 201 credited outcomes and 68 wins involving a retry. Two v25 and six v24 records stopped at the same unmatched prefixes. No subsequent answer was used to credit a different path. The [paired basket comparison](analysis/v30-plan/paired-Codex.json) preserved all 792 comparisons. Each of the [49 groups covering 4,156 historical paths](analysis/v30-plan/matrix-Codex.json) retained the original successes, failures and measured resource use. This says nothing about unobserved model continuations.

## Remaining blockers and rollback

- The independent payment panel still observed **24 unauthorized simulated payments** after later preference replies, unsupported continuity wording or a strict ceiling. The [choice and authority panel](analysis/v30-plan/joint-Codex.json) still exposed 20 invalid charges on 48 paths. These counts must not be added across panels. The reply branch only preserves an already recognized restriction when the entire reply qualifies.
- Six two-item cancellation cases remain unresolved. The amount reader can still lose a previous payment term or skip a later one. No monetary, substitution, stock, owner-resolution, retry cutoff or read-scheduling experiment was installed. Neither the repeated choice holds nor incomplete baskets are resolved by C.
- To revert C, restore the original `offer_choices` from v29 and verify the A-only pin. To revert A, remove just the continuity branch and verify the C-only pin. Reverting both must reproduce [frozen v29](agent_v29.py). Use the [source manifest](analysis/v30-plan/sources-Codex.json) and rebuild the distribution after any rollback.
