# fork_4 v64 · Separate historical approval from numeric context

December 20, 2026 · [Decision](../../update-plan-agent-v64-2026-12-20.md) · [Plan records](../v64-plan/README.md) · [Reproduction](replay.md) · [Verification](out/verified.json)

The user supplied the [accepted v63 receipt](../../../../notes/submissions/fork4-v63-ridge-hot2-2026-12-20/README.md) for kite on ridge/hot2. Its qualifying result of 0.7334 belongs to that earlier version. There is no main-race score in that observation. No credential, provider, wallet, hosted inference or new submission operation was needed for this build.

## Identity and scope

The [v63 input](../../agent_v63.py) at `b0d79f1aa28c47c5192b0529ecfcdc14c8f0e38e` is 899,974 bytes, SHA-256 `b716d9ad16987907977b8345eb97aab0b99095819da6bda85ae7535e7fcc8284`. The [implementation](../../agent_v64.py) at source commit `762e1246b4525b61656742dcb3271c5dcdc2e5b8` (working path `agent.py`) reproduces DX exactly, 899,992 UTF-8 bytes, SHA-256 `df29334fcb7544bcddf1c2d719ce63aedc41d9a2a12c8ced3886b45f7b86a0b0`. Seven additional bytes fit under the strict limit. All 89 plan inputs and the preceding manifest were checked before installation. Of 1,241 class methods, two changed.

1. [Runtime.read_reply](../../agent_v64.py#L1942) verifies a dictionary and reuses the exact [wire_reply](../../agent_v64.py#L1939) check. Replayed and finished must both be false. Only the four expected fields are accepted. Each consumer still checks its own step, ledger, queues and item. This saves 98 bytes.
2. [CartGate.message_evidence](../../agent_v64.py#L9905) retains the only field in a singleton. For multiple fields it skips actual integers, floats and decimal-only strings solely when locating a potential answer. With one remaining explicitly historical key it pauses this step and prevents a grant. Booleans, nulls and structured values remain distinct. The change costs 116 bytes. It does not interpret money, change a requirement, add a positive synonym or clear a withdrawal.

[Execution traces](out/reachability.json) for each path start at agent_main. A previous response plus revision 99 at step 18 cannot grant the 4,290 quote. Under repricing the later question at 22 covers 4,690 and the shopper agrees. Only the purchase at 23 is transmitted, replacing the early attempt at 19 and another at 24. A conflicting unfamiliar live no beside the previous yes still permits the wrong first attempt. This isolates a field ownership defect even with a valid wire receipt.

## Coverage and measured tradeoffs

The [source and distribution comparison](out/verified.json) checks full normalized records against the planned DX trial before saving digests. Both physical files have 1,692 identical earlier cases and 1,185 additional diagnostic matches to DX. Of the original 700 diagnostics five change from v63. Another 195 prior probes cover new deliveries, endings and reordered tasks. The last 290 are the owner, follow-up and reader panels below. Task mixes overlap. The evaluator's product grade can still credit a purchase after a substituted refusal. This precludes combining the rows into a predicted score.

| Panel | Cases | Changed | Buy calls v63 → v64 | Raw passes | Additional model calls | Steps | Shopper messages | Modeled spend Δ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [First answer](out/matches-source-PANEL64.json) | 64 | 14 | 44 → 34 | 22 → 17 | 43 | 10 | 0 | 0.073943 |
| [Follow-up](out/matches-source-FOLLOW64.json) | 130 | 70 | 147 → 106 | 92 → 76 | 200 | 77 | 20 | 0.308875 |
| [Reader and actor](out/matches-source-READERS64.json) | 96 | 30 | 104 → 98 | 42 → 44 | 110 | 68 | 16 | 0.165247 |
| [Prior ambiguity](out/matches-source-PROBE.json) | 58 | 1 | 21 → 20 | 21 → 20 | 9 | 3 | 0 | 0.014040 |
| [Prior readers](out/matches-source-PROBE.json) | 48 | 4 | 44 → 43 | 20 → 20 | 18 | 11 | 3 | 0.027243 |
| [Earlier delivery](out/matches-source-SUPPLEMENT63.json) | 120 | 12 | 108 → 98 | 66 → 62 | 46 | 14 | 4 | 0.069824 |

The follow-up panel loses 20 credits tied to expired evidence. Four new correct purchases follow independent approval. All 28 orders in changed rows have two quotes and one purchase after a new yes. Of 96 reader cases two new valid outcomes appear. Incorrect product choices under a weak reader remain. The [original matrix](../v64-plan/out/matrix-DX.json) remains at 17/23 in its strongest scripted setting.

[Receipt classification](out/reads.json) agrees on all 2,319 dictionaries, including twelve accepted shapes. Both files reject seven unsupported types. The [180 instrumented episodes](out/callers-source.json) reproduce all 64 valid orders and ten pre-existing purchases against restrictions. The [198 joint baskets](out/basket-source.json) preserve every outcome. On [162 related direct actions](out/indmarket-source.json) approval violations fall from 36 to 18 while all 54 valid orders remain. No prior request, product detail, basket or price changes. These are action-boundary tests. A blocked purchase is not a completed refusal.

## Fresh verification

- [270 additional baskets](out/newmarket-source.json) versus [v63](out/newmarket-v63.json) and [distribution](out/newmarket-distribution.json) cover film supplies, linked equipment, alternative sellers, one to three required lines, repeating detail, a merchant swap, individual reads, grouping and 422 fallback. Numeric and localized decimal fields change 36 attempts. All 54 valid actions remain. The 108 remaining incorrect transmissions include opaque reference numbers, booleans, nulls, nested taxation, a current wait after old permission and multiple old speakers.
- [64 bounded episodes](out/boundary-source.json) versus [v63](out/boundary-v63.json) and [distribution](out/boundary-distribution.json) vary zero, three and four messages, both event schedules, two read modes, new and withdrawn approval and repeated equivalent wording. Eight reverse repetitions agree. Only six old-answer cases change, all finish without errors or limit overrun. In two a fresh yes at 17 permits one order at 18. Four transmit none. Two raw credits disappear. Net work increases by 22 calls, seven steps, two contacts and 0.033521 modeled spend. All zero-contact cases preserve silence.
- [27 terminal variants](out/endtest-source.json) preserve all previous results, including 21 unclosed cases under pending payment, indeterminate delivery or a late event. There is no second terminal transmission. This is a known weakness. No repair is asserted.

## Historical and operational checks

The [source](out/origin-source.json) and [distribution](out/origin-distribution.json) static checks pass across 191 team comparisons each and 175 distinct peer hashes, with zero unexplained function or prompt matches. The [first shared comparison](out/gate.json) covers 501 peers. The [freeze comparison](../../dist/gate-v64.json) checks current peers separately. These local screens do not determine hosted acceptance.

[Source jobs](out/jobs-source.json) and [distribution jobs](out/jobs-distribution.json) each include 146 groups with 18,328 historical observations, 34 retained matrices and 11 implementation checks. [Direct history](out/history-source.json) retains 366 correct purchases, 88 correct declines, 118 false declines and six open episodes. [Integrated history](out/integrated-source.json) retains 379, 88, 224 and twelve respectively. Grouped sets differ. The individually matched outcomes span 18 world families. [Fee](out/fee58-source.json), [seller](out/supported58-source.json), [role](out/roles58-source.json), [direct market](out/market58-source.json), [fresh](out/fresh-source.json) and [supplemental](out/panels-source.json) comparisons preserve their controls. Mixed task order and group repeat checks are separate from single-store results.

Two rounds of [implementation timings](out/timing.json) have no review flags. [First](out/clock-busy.json) and [second](out/clock-repeat.json) clocks rotate source, distribution and v63 across twelve rounds of eight decisions. Every decision identity agrees. Median differences per decision span −0.098 to +0.265 ms CPU and +2.181 to +9.241 ms elapsed. All are below the 20 ms review line. Host load and simulated calls limit interpretation. No paid run, submission or release of v64.
