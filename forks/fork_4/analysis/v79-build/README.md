# fork_4 v79 · Local build and verification

December 21, 2026 · [Decision](../../update-plan-agent-v79-2026-12-21.md) · [Build and read-only verification](replay.md) · [Physical checks](physical.md) · [Merchant replay](challenge.md) · [Approval and state checks](properties.md) · [Manifest](out/verified.json)

The working file and distribution reproduce KDL. In a separate set of 240 visits they prevent 60 purchases after a conflicting product update while preserving all 84 supported purchases. The 48 remaining wrong purchases and 300 extra scripted inference calls limit this result. The decision concerns a local archive only.

## Identity and change boundary

| Input | Commit | SHA-256 | Bytes |
| --- | --- | --- | ---: |
| [Frozen v78](../../agent_v78.py) | `22adbd4bd4aee1d8be3612b6e66c9581e745a539` | `9966430086529a7fd4ed426a0f907d987c15a1efc85a9a124f39e0f8d1abf01b` | 899,593 |
| [KDL trial](../v79-plan/out/verified.json) | `dfce0e70a9f593357c2eed95701978cb7a40c763` | `87043a814db4bc9ded83f346ecdb9b57b72a794500cb7ad0fe7d9036e96df192` | 899,992 |
| [v79](../../agent_v79.py) | Working file `5b887cc2e829d7a67d5c0ac237b1b419e19ebe04`. The [archive](../../agent_v79.json) identifies the distribution commit. | `87043a814db4bc9ded83f346ecdb9b57b72a794500cb7ad0fe7d9036e96df192` | 899,992 |

The change adds 399 bytes, leaving seven usable bytes. [Source](out/origin-source.json) and [distribution](out/origin-distribution.json) each compared 214 entries with zero unexplained matches. The [first build](out/gate.json) compared 524 peers. The [archive gate](../../dist/gate-v79.json) rebuilds the peer inventory independently and rechecks the committed bytes. The verifier reconstructs KDL, compares all 1,242 class methods and locates every unchanged line.

[Shared vocabulary](../../agent_v79.py#L1605) and a pure comparison join the existing [claim check](../../agent_v79.py#L16582) to [basket validation](../../agent_v79.py#L10535). The latter needs consent, one requested item, one cart ID and no selected options. Bare compatible values, missing data and ambiguous alternatives do not trigger this check. For explicit disjoint values, the recorded consent must match the order key. All earlier stock, total, ownership, revision, option, allocation and permission tests remain in force. No new state field, prompt, external read, payment or retry policy.

## Performance and regressions

| Evidence | Observed outcome | Limit |
| --- | --- | --- |
| [New stores before](out/fresh-stores-V.json), [source](out/fresh-stores-source.json), [distribution](out/fresh-stores-distribution.json) | Correct 132 → 192. Wrong purchases 108 → 48. Each of five changed forms contributes 12. All 240 visits close with one buyer contact. Baseline, shuffled and reverse orders agree. | Calls 1,552 → 1,852. Each block adds three calls with a three-step limit or six otherwise. The fallback can repeat a proposal. A blocked purchase alone cannot establish a justified refusal. |
| [Twelve suites per file](out/properties.json) and [approved reference rows](../v79-plan/out/verified.json) | Wrong purchases on the 90 injected states 72 → 0, 234 other states 72 → 18, 144 merchant refreshes 36 → 18, 216 variants 54 → 0 and 90 joint checks 36 → 0. No supported losses. | Added calls respectively 360, 270, 90, 270 and 180. These panels share inputs. Do not sum the counts. |
| [State transitions](out/state-transitions.json) | Four of 30 captured-state decisions change. Single conflicts, genuine restoration, 50 additional requirements and wide records block as intended. All two-owner controls agree. | Duplicate drops followed by one add still leave a tombstone. A grey versus blue conflict also passes. The wide-state probes exercise the predicate after installation. |
| [Earlier merchants](out/merchants-source.json), [contract comparisons](out/challenge.json) and [paired records](out/paired.json) | v78 and v79 both retain 132 correct, 57 wrong and 45 valid purchases on 192 visits. The 9,072 syntax combinations, 1,582 nested cases, 480 edit-role cases, 390 payment contracts and the old decision controls agree. | The embedded V arm here is v77. The 390 include 153 unsupported second requests and 72 unclosed cases. Actual charging is unknown. [48 authority cases](out/pay-fresh.json) still include 15 unauthorized actions. |
| [Integrated histories](out/integrated-source.json) and [second path](out/integrated-distribution.json) | 331 correct orders, 88 justified refusals, 115 missed purchases and six unfinished in 540 fixed tasks across 18 worlds. All 163 grouped results unchanged. All [eight budget wins](out/rank-fresh.json) retained. | The [direct entry](out/history-source.json) retains 329 orders. Historical proposals are fixed. |
| [Source jobs](out/jobs-source.json) and [distribution jobs](out/jobs-distribution.json) | 191 jobs on each path. 146 direct jobs with 18,328 counted observations, 34 records rebuilt from pinned evidence and 11 additional jobs. 68 [earlier panels](out/panels-source.json), 1,692 matched and 1,185 supplemental records per file. | [Call locations](out/reachability.json) account for 736 moved observations across 13 traces. All [2,319 formula cases](out/formula.json) agree. |
| [Busy](out/clock-busy.json), [repeat](out/clock-repeat.json) and [predicate samples](out/cpu-source.json) | No 20 ms review trigger in either set of 12 rotating pairs. Largest median basket CPU increase was 0.167 ms rounded up, with 50 extra facts. | Local process samples do not price model calls. Shared load affects wall time. |

## State coverage and audit trail

The [graph](out/dependencies.csv) covers [1,441 function definitions](out/functions.csv), [694 fields](out/fields.csv), [20,668 bindings](out/bindings.csv), [5,379 access sites](out/access.csv) and [5,851 possible calls](out/dispatch.csv). See [other receivers](out/receivers.csv), [observed field sites](out/observed.csv) and [observed calls](out/observed_calls.csv). The changed field is Heron.consent. Its new reader is basket_ok. The affected call relationships involve order_key, basket_ok, check_duties, _requested and the new _opposed. Static links can include unexecuted branches.

The original allocation check used only the shift of the function start. Four additional lines inside the function also move the traced return. The replay verifies both statements at v42 line 11533 and v79 line 10590 and maps the coordinates before comparing every field. The independent merchant comparison serializes store tuples to JSON arrays before comparing them. Both affected controls were rerun on each file. The grades and expected actions are unchanged. The manifest binds all 286 evidence files and four executable documents.

Paid evaluation, registration, submission, live qualification and main-race release remain on hold.
