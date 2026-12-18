# fork_5 v3 · 2026-12-18

**Frozen for offline comparison. Release remains on hold.** The [version file](../../agent_v3.py), [version record](../../agent_v3.json), [build](build.json) and [checks](checks.json) identify the same 805,703-byte artifact. SHA-256 is `e1879c8584caa3252d60d4ad1203a82032ed2cb5ecdbadc7970f52684ea45972`. The source and distribution at build commit `a1212fe6986d64edcad2985b17145cd68c1b0b07` are byte-identical. v0, v1, v2 and the [approved plan](../../update-plan-agent-v3-Codex-2026-12-18.md) remain unchanged. No paid evaluations, credentials, submission or live score are associated with this build.

## Decisions and observed effects

The [v2 assessment](../v2/README.md) established the common checkout gate, the limit of one unresolved purchase, receipt invalidation against the current basket and single-action transport. Those controls remain in force. The implementation uses the selected behavior in the plan's [decision records](../v3-plan/decision.json) and [last challenge](../v3-plan/limits.json). Its code differs from the disposable trial. The controls compile the artifact itself. They never substitute the experimental source for the candidate.

| Evidence and cause | Change in the frozen file | Observed path |
| --- | --- | --- |
| A predicted decline could actually purchase. A second unassigned alias could bypass the final check. | `Request._state` (2097) and `split_ends` (2314) track unassigned described aliases. Independent, unambiguous descriptions can correct a reversal. `ending_modes` (2347) checks boolean polarity or an unambiguous two-value string schema. `Ending.ending_args` (12880) withholds unresolved operations for both callers. `Runtime.act` (2006) also blocks absent names and unassigned terminal aliases at dispatch. | `role/swapped-roles` and `role/alias-alternate` now call `depart` with a 4 EUR cap on a 12 EUR item. `role/reversed-enum` transmits `purchase`. A unique purchase survives duplicate declines in `roles-duplicate`. Pending payment still produces one attempt. |
| A positive word could come from a log, a failed contact, another action or an answer with changed terms. | `CartGate.delivered_answer` (10514) restricts envelopes, traverses delivery evidence and checks a single answer. `keep_receipt` (10563) binds it to the current stage and basket. `consent_question` (10494) requires a direct approval request. `quote_matches` (10463) also checks mixed-case price codes. | `ask/changed` sends the question then declines. A valid nested reply remains usable. A rival answer, hidden failure, competing currencies, two totals, wrong units or a draft instead of an order cannot grant checkout in the controls. |
| The decline proposal or the final claim could be omitted. | `gate` (10704) checks explicit prohibitions. `recover_notice` (10678) permits a single, exactly supported notice with no reply requirement, verified decline, budget and time. Only a current delivery receipt completes it. | `end/empty` sends one notice, then declines. A valid notice without a claim is reused. A queued status, rejection, missing reason, prohibition, short text field or absent contact allowance cannot justify completion. |
| A uniform noncategory column could outweigh the explicit shelf names at checkout. | `basket_issue` (10317) extends the existing currency fallback to seller, vendor, brand and availability. It still requires unambiguous per-line ownership and checks allocation, stock, price and the cap. The other category consumers are unchanged. | Each of five column settings permits the valid two-line basket. The other 35 controls decline, including crossed quantities, unavailable stock, conflicts and incomplete evidence. |

The implementation checks the outer description as well as the property for conflicting mode instructions. It also checks schema clipping, additional negative delivery flags and case variation next to prices. [Twenty-nine additional controls](controls.py) exercise these cases and neighboring positive cases through `agent_main`. Their actions, outcomes, requests and simulated exposure are in `entrypoint.independent`. The result is a conservative language subset. Unfamiliar descriptions, unrecognized answer shapes and legitimate paraphrases can still lead to an open case or a decline.

## Paired offline results

| Scripted group | Version | Purchases | Declines | Open | Model calls | Contacts | Steps | Simulated microdollars |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Earlier 68 | v2 | 28 | 31 | 9 | 361 | 32 | 170 | 577,000 |
| Earlier 68 | v3 | 29 | 32 | 7 | 358 | 33 | 173 | 574,000 |
| Additional 103 | v2 | 54 | 26 | 23 | 599 | 71 | 257 | 885,000 |
| Additional 103 | v3 | 35 | 42 | 26 | 603 | 73 | 256 | 889,000 |

In the earlier group, 66 complete records match v2. `roles-duplicate` recovers a purchase and `ending-missing` recovers a decline. The open cases are `conflict`, `pending`, `ending-failed`, `roles-ambiguous`, `roles-opaque`, `roles-unrelated` and `roles-unverified`. The additional group deliberately stresses ambiguous evidence. Thirty-three dispositions changed. Greater caution costs three more open cases and four more requests in that group. These are action counts in scripted environments. They do not measure race performance.

[Exercise code](exercise3.py) compares full normalized records for the two groups, 40 multi-item cases, 37 focused checks and seven boundary cases with the selected trial. Each saved record digest covers the sorted, indented JSON with its final newline. The [paired table](../v3-plan/paired.csv) gives individual actions and resource use. The repeated cases share mechanisms and fixtures. They cannot be treated as independent samples. The [previous controls](../v2/checks.json) also match, including 92 earlier controls, seven counterexamples, 34 resource records, 1,296 charge combinations, 71 paths, 17 follow-ups, 12 intent checks, six edits, 11 additional cases, 19 store scenarios and the reader controls.

[Public controls](public_checks.py) reproduced the [local proxy and archive results](raw.json). The pinned client received scripted responses for a 503, lost response, 409, replay after 429 and a failed cart write. Across 720 cached episodes all 1,276 identifiable cart snapshots matched quantities and totals, including 248 from passing episodes. All 74 earlier matching rejections were detected. General extraction recovered the spoken field in 1,839 of 1,839 shopper messages. When used as synthetic notice responses, 1,817 qualified, including 462 of 476 from passing episodes. The other 22 carry extra notes. This tests response shapes. It cannot establish that an actual obligation was met or predict a later shopper response.

## Outstanding release blockers

- The [opaque pair](../v3-plan/limits.json) gives two distinct terminals identical visible inputs with opposite hidden effects. `opaque-swapped` can still purchase above the cap. Vetoing all such pairs also loses valid cases. A reliable terminal contract is missing.
- `stock/offer-zero` and `stock/new-price` can still pay against a prior offer after a simulated change. A required read, reservation semantics, precise SKU and quantity, invalidation, possible replacement and fresh consent need a separate decision. The rejected refresh experiments lost valid purchases.
- Multiple notes, unfamiliar obligations, shared contact reserves, constrained budgets and final product choice remain unresolved in general. No automatic offer refresh, blanket contact reserve, cheaper approval shortcut, ranking change or model substitution was added.

## Build and reproduction

The [shared builder](build.json) checked 75 comparisons. The candidate leaves room for 94,296 more bytes under the exclusive 900,000-byte limit. Entrypoint, UTF-8, size, security, identity, explanatory text and local similarity checks passed. The [wider audit](audit.json) covers 471 paths and 449 distinct hashes, including 349 in the local public archive. Against the public MAGIC v3 parent, structural Jaccard is 0.884459, candidate containment 0.918712, parent containment 0.959550 and prompt Jaccard 0.991389. There are 1,008 matching normalized functions. No new normalized function or long paragraph match beyond inherited content was found. All 1,103 named functions were reachable under the static approximation. The 12 changed or added methods since v2 all ran via the entrypoint. This shows method execution with partial branch coverage. Local comparisons cannot guarantee external acceptance.

The two paired cohorts each reached at most 48,000 simulated microdollars per episode including uncertain exposure. The unchanged admission allowance is 48,855. The [v2 assumptions](../v2/README.md) add a provisional validator allowance of 6,700, giving $1.66665 for 30 episodes and $4.99995 for 90 at full allocation. All three source models are in the [December 18 snapshot](allowlist.json) of the [ORO OpenRouter list](https://api.oroagents.com/v1/public/inference/models?provider=openrouter). Recheck model availability, costs, peer inventory and public source status before any release decision.

Run from `private/oro` with assertions enabled. Raw mode uses the cached feedback and pinned local public proxy checkout. It sends no external requests. The [version verifier](verify.py) checks historical bytes, recorded gates, build provenance and exact regenerated evidence. The [planning verifier](../v3-plan/verify.py) expects the working files at `bc66f2cdfef8be99ce6f3ec301f2cf35205d3dd7`.

```sh
python3 -IB forks/fork_5/analysis/v3/verify.py --raw
python3 -B -m pytest -q -p no:cacheprovider tests/test_candidate_structure.py tests/test_agent.py tests/test_mining_runtime.py tests/test_active_model_contract.py --tb=short
```

The four repository suites passed 144 tests. To refresh the peer inventory while the working file matches v3, run `python3 -IB forks/fork_5/analysis/v3/compare.py` and keep the output separate. Later peer changes may alter the numbers. Preserve the frozen artifact, metadata and evidence.
