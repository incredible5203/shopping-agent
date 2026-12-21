# fork_4 v88 · Reported instructions and live approval

December 21, 2026 · [Decision](../../update-plan-agent-v88-2026-12-21.md) · [Recipe](replay.md) · [Physical checks](properties.md) · [Fresh merchant checks](challenge.md) · [Manifest](out/verified.json)

This is a local freeze. Release remains on hold. The comparisons use offline merchants, deterministic inference doubles and historical inputs. They do not measure main-race or qualifying performance. There was no paid evaluation or submission.

| Control | Identity |
| --- | --- |
| [v87](../../agent_v87.py) | 0b102aa7437e7dcfa9aa908140e263ca155799bd · 899,995 bytes · ca00f47b65944771af36715f35eb35d633943d5f2d0a22a670c5770bcb2dc8ca |
| [Selection](../v88-plan/out/verified.json) | c95ffb8271986d18cd710d1cd2ac4b1b00b3b2e0 · ABUOKZY |
| Working source | 0ee7c24e05e681ce36f7388a399761bfbc7e356e |
| Source and distribution | 899,989 bytes · bcfbd3d0d97e4c927a19e2e50fe6cfc3ab19eec9c790b1d7c08c9c1b4ca482bd · ten usable bytes |

## What changed

[CartGate.grants](../../agent.py#L9679) recognizes a possessive speaker followed by a reporting verb, a bounded time phrase after the verb or recipient, and singular or plural descriptions of a written response. The speaker and its punctuation must cover the prefix of the command. A separate live sentence can still authorize a purchase. The special historical path, exact payment branch, refusal scan, prior holds and order scope remain unchanged. No persistent field or new model operation was introduced.

The [line map](out/line-map.csv) and class-method comparison isolate the change to one of 1,242 methods. The six [local bindings](out/grant-alias.csv) replace 27 uses, including five calls to quote matching, seven reads of the item list and three reads of the basket. [AST expansion](../v88-plan/out/aliases.json) and [instrumented identities](../v88-plan/out/flow.json) check the compaction separately. No call may rebind the item or cart containers during the check. The [older step alias](out/step-alias.csv) includes one append and must remain live.

## What the actual files did

The [physical comparison](out/properties.json) checks 54 jobs per path, including nine independent repeats. Each path must reproduce 67 deterministic outputs byte for byte. The two remaining reports measure local CPU time and current peers. Both timing sets pass the 20 ms median increase limit. The [source](out/origin-source.json) and [distribution](out/origin-distribution.json) pass 221 comparisons across 205 distinct hashes each. Both archive scans independently compared 531 entries. [First scan](out/gate.json).

| Panel | Matching decisions, v87 → v88 | Supported orders retained | Wrong orders left | Simulated calls |
| --- | ---: | ---: | ---: | ---: |
| [Attributed commands](../v88-plan/out/dialogue.json) | 252 → 360 / 396 | 234 | 36 | 2,307 → 2,739 |
| [Old and live fields](../v88-plan/out/handover.json) | 360 → 504 / 576 | 216 | 0 | 3,984 → 4,416 |
| [Conflicting voices](../v88-plan/out/conflicts.json) | 272 → 288 / 448 | 96 | 112 | 3,168 → 3,232 |
| [Constrained responses](../v88-plan/out/pressure.json) | 96 → 192 / 192 | 96 | 0 | 1,056 → 1,464 |
| [Earlier choice tests](../v88-plan/out/novel.json) | 280 → 280 / 432 | 168 | 152 | 4,196 → 4,196 |
| [New merchants](out/reported.json) | 160 → 320 / 480 | 80 | 96 | 3,192 → 3,816 |

The [22 earlier panels](../v88-plan/out/visits.csv) overlap. Their 637 improved decisions in 5,734 comparisons cannot be converted into a race score. The new panel covers a tea strainer, clamp jaw, reed mat and drill bushing in four currencies and four task formats. Each format gains 40 decisions. The two files agree under reversed order and repeated inputs. All 160 corrections keep the same cart action, customer question, reply and inference prefix. The exit takes three extra calls in 16 cases and four in 144. Each visit uses one contact and reaches a terminal action.

There are **64 missed valid orders** in the new panel. Historical cancellation or a historical wait blocks a later current order. An earlier clause containing “wait” or “myself” can also mask a valid order in a later sentence. Six kinds of reports still lead to 96 wrong orders, including nested speech, an uncertain source, an extra recipient and other languages.

The first distribution run of a [retained stock check](out/endings-repeat.json) passed the base and OT comparisons and raised a local mock KeyError in the historical PR comparison, before reaching the v88 arm. The [original runner](../v22-plan/repeat22.py#L12) enumerates these in order. The identical command then completed three times in distribution, source and distribution order. All four arms completed the 44 scenarios with 409 inference requests each, zero action changes, zero prohibited purchases and zero extra contacts. The failing key was not retained by the old mock. Its intermittent cause remains unconfirmed. No threshold or fixture was changed.

## Coverage and remaining risks

* [The paired inventory](out/paired.json) agrees on 16,699 lines, 20,705 bindings, 1,441 functions, 695 fields, 5,325 direct access sites, 5,851 dispatch entries and 6,067 receiver records. Field membership, read and write sets and function dependencies agree with v87 after removing source positions. Direct access counts move when several reads become one local reference. [Observed uses](out/observed.csv) cover 1,865 distinct sites and [1,325 caller pairs](out/observed_calls.csv) across [72 matched visits](out/timeline.json) per path.
* [Source history](out/jobs-source.json) and [distribution history](out/jobs-distribution.json) cover 191 records per file. Of 180 retained checks, 146 directly counted checks contain 18,328 observations and 34 rebuild earlier comparisons. Eleven additional records complete the suite. [Integrated replay](out/integrated-source.json) retains 331 orders, 88 justified refusals, 115 misses and six unfinished visits on 540 individual inputs. The 163 grouped inputs retain 48 orders, 109 misses and six unfinished visits. Transcript comparison ends when requests diverge.
* [The 68 new boundary visits](out/boundary.json) include 20 prevented purchases and four changes in internal processing on already terminal replies. Twelve prevented purchases reach an exit. Eight remain open without a legal exit. In the [earlier 160-visit exit study](../v88-plan/out/edge.json), 24 of 48 prevented orders remain open. No missing exit is counted as a valid refusal.
* In four fresh stores a changed amount or quantity blocks checkout. A change in the seller or pack can still pass. A displayed conversion and an explicit contradictory settlement can lead to the same purchase. Four delayed receipts follow a pending payment and still precede a second request. The [larger recovery study](../v88-plan/out/active-payment.json) retains 153 unsupported repeat requests, 90 acknowledgments and 30 justified retries. A second request alone cannot establish that two charges occurred.

Keep the v87 archive intact. To roll back, restore its matching source and distribution in a new revision and repeat both local checks. Never edit a frozen artifact.
