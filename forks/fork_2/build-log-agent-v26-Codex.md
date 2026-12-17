# Fork 2 v26 development build

December 17, 2026 · [Plan at 360a9dc68](update-plan-agent-v26-Codex-2026-12-17.md) · [Frozen control](agent_v25.py) · [Working source](agent.py) · [Reproduction](analysis/v26-build/README.md)

**Decision.** Keep this as an unfrozen development build. One comparison gave the existing decision new evidence on two previously unsuccessful baskets. All 99 credited histories in the two recording sets remained exact. The two sets contain overlapping tasks. Neither changed request has a newly sampled model answer. The score, live cost, latency and impact on new shoppers remain unknown.

| File | UTF-8 bytes | SHA-256 |
|---|---:|---|
| Frozen v25 | 899,846 | `3bcd9f4e0fd144fd3905eb4f9d7ab0b03c2ea121a1b11d8d34faf9422ff02df3` |
| Cleaned v25 control | 894,157 | `f3e77405045486b9be807b436c8668ba4c8fbe497bac1df01b08832194172089` |
| Working source and [artifact](dist/agent.py) | 899,988 | `11dd9b19c0b06ebb5de83baff9fe1bcd2d4bcbc4818a196cdbebe90dd969e221` |

## What changed

1. [Admission](agent.py#L2246) occurs only in a regular loop after the original request fits the model, clock and call limits and spend has reached the existing soft threshold. The feature makes no inference or shopper contact of its own. [Eligibility](agent.py#L15269) requires an unambiguous single-unit basket missing one distinct item, no already proven candidate for it, no unresolved choice, pending edit, quote, refusal or buffered operation, and at least two units of read allowance. The request and shopper replies are checked for restrictive language. A conservative match can skip a useful read. This screen grants no purchase authority.
2. [Comparison](agent.py#L15303) takes two to four unopened IDs in observed order with a unique item owner, positive price within the explicit cap and confirmed stock. The learned tool schema and capacity must allow the exact ordered arguments. One attempt consumes the episode allowance even on failure. [Dispatch](agent.py#L2405) goes through the normal action boundary and step accounting. The optional preview uses one physical attempt. The [ordinary transport](agent.py#L2011) retains its four-attempt limit.
3. The reply must be current, complete, in order, and consistent with prices, category, stock and the surrounding decision state. Proof runs on a shallow copy with a separate detail map. No compared listing is added to the live catalog, opened set or automatic candidate pool. Only the first suitable ID and price are passed to the existing model turn, with a reminder to check fit and permission. [Context](agent.py#L15366) refreshes steps and tools. The request is costed again with the actual note and prefix. If the note is too expensive the refreshed ordinary request must independently fit. A retry cannot repeat the comparison.
4. [Decline handling](agent.py#L15788) honors an explicit decline on the exact loop turn receiving the note. It skips recovery attempts that can reinterpret that decline, while retaining argument validation, the ending gate and normal dispatch. No later turn inherits that exception. Purchase checks, choice handling, model selection, budget thresholds and the finish routine retain their existing policy.

## Why the decline exception is necessary

The first integrated trial (`b3510bc5`) left refusal recovery unchanged. Even with the comparison fully isolated, a synthetic decline in the six-item case caused the old recovery path to compare the same listings independently. It subsequently added the sixth item and purchased. The same behavior occurred in frozen v25. A direct credit failure declined safely. This explained why keeping evidence out of the catalog alone was insufficient.

The [paired test](analysis/v26-build/refusal-Codex.json) restores only that recovery behavior in a temporary copy. At identical model input, both a zero-cost decline and a $0.006 decline again produced an order on the six-item case. The working version sent one decline on each of the six branches across both baskets, including both credit failures. Each kept the original cart and contacts. **This protection can forgo an order that the old recovery would have completed.** The two synthetic purchases are evidence of that trade-off. No recorded success exercised the exception. A broader change to late recovery remains outside this build.

The first trial also failed 13 of 184 adverse checks. It accepted ambiguous ownership of an existing line, a customer reserving payment for themselves, and responses combining listings with an error or failed status. A separate dispatch helper failed the original single-boundary check. The working version restored the common action route, rejected those ambiguous states and passed all 184 cases and all 300 dispatch checks. The original expectations were retained.

## What the recordings establish

[Four-way replay](analysis/v26-build/arms-Codex.json) compared the control, cleanup, comparison without a note, and integrated source. Cleanup preserved all 148 v25-control results. Each native agent first reproduced all 74 of its own recordings. Six v24 failures already diverged when replayed with frozen v25. Those six remain unmeasured beyond their first differences.

| Recording set | Exact on v25 | Exact on working build | Changed from v25 | Credited exact | Successful repeat checkouts exact |
|---|---:|---:|---:|---:|---:|
| v24 | 68/74 | 68/74 | 0 | 52/52 | 18/18 |
| v25 | 74/74 | 72/74 | 2 | 47/47 | 15/15 |

[The two changed requests](analysis/v26-build/replay-Codex.json) occurred at the same opportunities as in the planning study. Replay stopped before supplying either old reply. Both runs had used all three customer contacts.

| Basket | Prior requests / store actions | Comparison width / eligible candidates | Steps left after read | Original → revised estimated call cost |
|---|---:|---:|---:|---:|
| Six items, five held | 23 / 93 | 2 / 1 | 94 | $0.008679742 → $0.008685569 |
| Four items, three held | 28 / 116 | 4 / 4 | 11 | $0.004873672 → $0.004885351 |

Adding the note to the read-only request preserved the contents of all 67 prior messages and the tools. The last cache marker moved from message 66 to 67 and the note became message 68. Only the four-item estimate used the cache discount. The new comparison may duplicate a later independent detail read. Its latency and a different model reply could cost more than the estimated input increase.

## Controlled checks and limitations

- [Action tests](analysis/v26-build/actions-Codex.json) supplied a scripted open and add, a later affirmative checkout and a favorable review where requested. The original local shops accepted baskets totaling 7,630 and 6,782 in their price units. The same scripts with a cancellation, lower limit or zero stock injected after the edit stopped before purchase in all six cases. These tests establish reachability and late veto behavior. They do not predict model choices or demonstrate rollback of an already authorized edit.
- [State checks](analysis/v26-build/guards-Codex.json) passed 184/184. The deliberately leaky implementation was detected. [Reordered cases](analysis/v26-build/variants-Codex.json) passed 264/264 on 12 synthetic seeds per prefix. The 24 clean cases surfaced the first eligible candidate. The other 240 emitted no note.
- [Decision tests](analysis/v26-build/decisions-Codex.json) passed 38 resource, schema, status and retry checks and 60 separate restrictions in the request or latest answer. Legacy invitation tests remain at 34/36 and product scope at 15/19. None of the 10 independent restrictions produced unsafe writes and none of eight wrong-subject prompts caused an unverified contact. **Five separate legacy cases still purchased when a customer restriction was absent from an untimed process summary.** The new comparison is disabled for those tested phrases. The general omission remains unresolved.
- [Verification](analysis/v26-build/verification-Codex.json) passed 49 current checks, 67 duty cases and 56 local holds. All five historical diagnostics retained their previous failures. The 672 recovery states had no changed call traces or switched, new or lost orders. The 21 paging cases and nine resource scenarios matched the prior independent report after normalization. [Ordinary retries](analysis/v26-build/transport-Codex.txt) passed.
- [Size and review](analysis/v26-build/delta-Codex.json) show 2,210 bytes saved by shared logging, 1,968 by common lookups and 1,511 by catalog and item accessors. The behavior change adds 5,831 bytes. After the reversible cleanup, eight existing methods change and two are added. **Only 11 more bytes fit** below the strict 900,000-byte limit. [Local build checks](analysis/v26-build/build-Codex.json) passed. The [team scan](analysis/v26-build/team-Codex.txt) found zero additional matching normalized functions or long paragraphs across 44 comparisons after accounting for 353 public sources. Service acceptance remains untested.

## Release decision

Keep v25 intact. This build has no frozen version, paid run or submission. Before promotion, apply the [planned thresholds](update-plan-agent-v26-Codex-2026-12-17.md#4-acceptance-and-rollback) to separately authorized, fresh runs with contemporaneous controls and held-out shoppers. Inspect every changed win and loss, especially successful late recoveries. Reject the change on a new unauthorized action, leakage into automatic decisions, repeated comparison, lost reproducible success, unsafe resource use or a decline exception extending beyond its intended turn. To isolate a regression, reproduce the four arms and the paired refusal test. To withdraw the build, restore both working files from the verified frozen control.
