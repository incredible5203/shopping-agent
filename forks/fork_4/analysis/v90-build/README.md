# fork_4 v90 · Charge amount and free shipping

December 22, 2026 · [Confirmed scope](../../update-plan-agent-v90-2026-12-22.md) · [Recipe and verification](replay.md) · [Physical checks](properties.md) · [New merchant tests](challenge.md) · [Manifest](out/verified.json)

This is a local freeze. Release remains on hold. The comparisons use deterministic model doubles, merchant simulations and historical replay. No paid evaluation, qualification, live competition or submission was run.

| Control | Identity |
| --- | --- |
| [Frozen v89](../../agent_v89.py) | `952c8be9e2fd53fb3006e7bc02767440fde451f3` · 899,998 bytes · `8dde66f20659ed0e2f7cf11d9950a2aaad40a2c3b7a06ebec22cfd93c4fc1cf4` |
| [Decision](../v90-plan/out/verified.json) | `5b81262d90e15301cfe8ff2755083a1619c58cc7` · KAZ |
| Working source | `c3054725249809ceacac5ee1f4dbaa36e8966f5d` |
| Source and distribution | 899,997 bytes · `943a19d78123a97e7a8bae3406021a19a7d7d74e99451779cbce22bc124054ac` · two usable bytes under the strict limit |

## Actual change

The [line map](out/line-map.csv) and normalized method comparison isolate [CartGate.charge_conflict](../../agent.py#L9853) among 1,242 methods. The method is one line shorter. K unpacks the sole basket entry after the cardinality check, shortens three local names and preserves the exact full-match expression. The intervening [question parser](../../agent.py#L9463) only matches the question and item name. It cannot change the basket. The listing variable and a comprehension variable called `r` have separate scopes.

The approved number, shelf price, cart total and payable amount must still agree. On the existing delivered path a second positive number in the explicit foreign settlement sentence no longer invalidates a proved currency conflict. An additional shipping field can match only as numeric zero. A Boolean, string, null, new field or positive fee cannot use this extension. The [caller](../../agent.py#L9947) can clear authority for the current purchase. A missed contradiction supplies no new evidence of approval. Direct results keep the original rules.

[The 22 charge references](out/charge-alias.csv) resolve the timestamp, cart, unit, product and shelf code. [32 instrumented frames per path](out/charge-alias.json) reached the shelf code 28 times and each other alias 32 times. Ten invalid variants per frame, including empty and multiple carts, rejected the proof without changing the state fingerprint. The [step list](out/step-alias.csv) and [approval aliases](out/grant-alias.csv) retain 56 and 27 uses.

[Paired inventories](out/paired.json) agree across files. The [inventory](out/inventory.json) contains 16,698 lines, 20,704 scoped bindings, 1,441 functions, 695 fields, 5,318 direct accesses, 5,851 dispatch entries and 6,071 receiver records. Field membership and function dependencies agree with v89 after removing positions. [Observed fields](out/observed.csv) cover 1,869 sites and [observed calls](out/observed_calls.csv) cover 1,323 pairs over 72 visits per file. Static possibilities and observed paths have different coverage.

## Outcomes and costs

| Panel | v89 to v90 | Preserved outcomes and residuals |
| --- | --- | --- |
| [Four-store billing study](../v90-plan/out/settlement.json) | 500 to 560 correct of 680 graded, 140 to 80 wrong purchases | 120 valid purchases, 40 missed orders and 800 contacts unchanged. 220 observational visits. All 900 close. Calls increase from 7,574 to 7,754. |
| [Second merchant panel](../v90-plan/out/merchant.json) | 236 to 260 correct of 360 graded, 124 to 100 wrong | 84 valid purchases and zero misses retained. 132 observational visits. 476 closures and 456 contacts unchanged. Calls increase from 3,922 to 3,994. |
| [Fee contrast](../v90-plan/out/fees.json) | 39 more purchases prevented among 441 visits | All close with 240 contacts. Recorded calls increase from 4,065 to 4,182. This contrast has no aggregate grade. |
| [New merchants](out/merchant.json) | 156 to 300 correct of 384 graded, 228 to 84 wrong | 72 valid orders retained and no new misses. 216 additional visits ungraded. 592 to 580 closures across 600 visits. |
| [Channel controls](../v90-plan/out/channels.json) | 24 unsupported purchases stopped | 18 end legally and six newly remain open without an exit. The separate [192 ending controls](../v90-plan/out/exits.json) retain 184 closures. |
| [Early terms](../v90-plan/out/legacy.json), [earlier boundaries](out/boundary.json) | 176 and 68 visits unchanged | Four late receipts still precede repeat requests. The earlier unresolved no-exit cases persist. |
| [Product identity](out/products.json) | All 48 compatible purchases retained | All 16 restricted seller or pack changes still produce orders, including eight where the model preserves the demand. |

The new sample combines a cork trivet in BRL, a hose union in ILS, darning yarn in TWD and a culture dish in CZK with AUD settlement evidence. Each store gains 36 graded decisions. Across all four, 156 action paths change. 144 were labelled unsafe. Twelve use the non-currency token NOW and earn no improvement credit. The question, cart and preceding inference requests are identical. Contacts stay at 528. Simulated model calls increase from 4,452 to 4,956. Of the changed actions 144 end through an available exit at three extra calls each. Twelve have no legal exit and consume six extra calls each. Record these as unfinished. A completed refusal cannot be inferred from a missing purchase.

The remaining 84 graded wrong purchases include five groups of twelve involving broader approval wording, additional sender metadata, stale replies, a third currency and omitted prices. Another 24 remain for differing tool counts across three charge forms. The [6,374 earlier comparisons](../v90-plan/out/visits.csv) cover 24 overlapping panels and show no changed outcome. Never add these denominators or estimate live performance from them.

## Reproducibility and independent review

[Physical comparisons](out/properties.json) cover 66 jobs per path. 84 deterministic outputs on each side match the pinned decision. CPU timings and the local peer inventory have separate checks. Thirteen groups repeat in fresh processes. [Source](out/origin-source.json) and [distribution](out/origin-distribution.json) pass 224 comparisons against 208 distinct hashes each. The [first archive scan](out/gate.json) and a second run with independent fingerprints returned identical successful reports for 534 comparisons each.

[Source history](out/jobs-source.json) and [distribution history](out/jobs-distribution.json) each cover 191 records. Of 180 retained checks, 146 counted checks contain 18,328 observations and 34 rebuild earlier comparisons. Eleven additional records complete the suite. [Integrated replay](out/integrated-source.json) retains 331 orders, 88 justified refusals, 115 misses and six unfinished among 540 individual inputs. A selected group of 163 retains 48 orders, 109 misses and six unfinished. End transcript reuse at the first changed model request.

In an exploratory parallel run the dependency map attempted to read the search output before the file was ready. The ordered rerun on each side succeeded. [The recorded command](properties.md) runs the prerequisite first and compares the resulting bytes.

Keep both archives immutable. Roll back by restoring matching v89 source and distribution in a new revision and repeating the checks. Open risks include repeat requests, weak attribution, missing or stale product evidence, inappropriate seller and pack changes, missed valid purchases and stores with no permitted exit.
