# Fork_2 v92 decision evidence

21 December 2026 in Berlin · [Failure analysis](review-agent-v91-Codex.md) · [Final scope and rollback](../../update-plan-agent-v92-Codex-2026-12-21.md) · [Trial code](trials-Codex.py) · [Decision checks](decision-Codex.py)

The [last freeze](../../freeze-agent-v90-Codex-2026-12-21.md) is v90 at `33b5d08cd5f1c4da4593d161a7b6dc341a47ddb0`, 899,986 bytes, SHA-256 `84061cf2646bffbd1e3794ffc69301a354b45fd569bd42a02dcd6bac188f1315`. The paired control is [implemented v91](../v91-build/README.md) at `0c452598faf96028ab5086414747cba353e53974`, 899,929 bytes, SHA-256 `3f8958a46ab542cb4254724173b6ad09f640ae68ae055aeea1b8ee6bce643944`. The working and distribution files match. Every variant below ran in scratch space.

## Coverage

| Axis | Evidence and paired comparisons | Limits |
|---|---|---|
| Catalog versus request | The [stationery counter](../v91-build/paper-Codex.py) offers pens, linked refills, stamps, paper and pads. Orders vary a single stamp, four envelopes plus a pad, a complete pen set and a partially held set. The [studio](../v90-build/bench-Codex.py) has a tool, pads and a press with rollers. The [field inventory](../v88-build/meridian-Codex.py) includes linked equipment, partial quantities and surplus. | Related, unrelated and single-line requests share some inventories. These controlled visits prescribe the intended choice and often the proposed edits. They do not measure free-form product search. |
| Single and mixed worlds | [Interleaving](mix-Codex.json) compares 576 field-based, 509 print and 832 stationery visits per source. Alternate them, reverse that order, then isolate each shop by a fresh module. All 1,917 full observations agree across the three schedules for each program. The [coastal run](coastal-Codex.json) also agrees across three orders. | The three-shop comparison samples every fifth sorted print and stationery key. It checks state carryover within the same interpreter, with fresh visits. |
| Action format and complexity | The stationery panel independently varies payment wording, movement or target quantity, shared or split endings, direct or fallback route, sparse or detailed facts and tight or roomy step budgets. It includes a one-line disclosure, event refusal, pending edit and repeated choice changes. | The paired follow-ups use 16 combinations of four profiles, two payment verbs and two edit/route configurations. Their editing and route effects are confounded. The stationery panel separates them. |
| Sign-off and language | [Rules](dialogue-policy-Codex.md), [36 currency histories](currency-Codex.py) and [22 wording histories](wording-Codex.py) cover valid and false speakers, strict and inclusive ties, fee changes, quoted and reported text, repeated delays, waivers, replacements and conjunctions. | The wording panel challenged the first proposal. Its expanded version is a regression set for the revised design. These two panels reuse the field harness. They are targeted examples, with no independent estimate of natural language coverage. |
| Competition evidence | [Race 60 main stage](../../../../winners/research/race60-Codex_train/adaptation/Race60-adaptation-Codex_train.md) records submitted v81 at 29/180 and a 59/180 ordinary boundary. It motivates checking cart completion, clarification and refusal separately. | No qualifying or main-stage score for v91 or this trial is inferred. No new paid model, public submission or remote store was used. |

## Full buyer contracts

All counts are complete outcomes. Each trial uses the same inputs and expectations as its paired control. The original snapshots, per-key changes, profile counts and direct/fallback totals are available in the linked reports and adjacent compressed JSON files. The panels overlap. Do not sum them into a race score.

| Panel | v91 and compact control | Nested inquiry only | Unit and release only | Selected | Gains direct / finish | Lost successes |
|---|---:|---:|---:|---:|---:|---:|
| [Stationery, 4,160](dialogue-paper-Codex.json) | 3,680 | 3,680 | 3,936 | 3,936 | 128 / 128 | 0 |
| [Print, 2,544](dialogue-studio-Codex.json) | 2,040 | 2,104 | 2,104 | 2,168 | 64 / 64 | 0 |
| [Field, 3,072](dialogue-field-Codex.json) | 2,768 | 2,832 | 2,768 | 2,832 | 32 / 32 | 0 |
| [Scope, 768](dialogue-scope-Codex.json) | 628 | 628 | 644 | 644 | 8 / 8 | 0 |
| [Earlier follow-ups, 480](dialogue-new-Codex.json) | 400 | 400 | 448 | 448 | 24 / 24 | 0 |
| [Currency, 576](dialogue-currency-Codex.json) | 224 | 272 | 528 | 576 | 176 / 176 | 0 |
| [Equivalent replies, 352](dialogue-wording-Codex.json) | 224 | 224 | 352 | 352 | 64 / 64 | 0 |

The isolated changes touch disjoint observed rows on every panel. The full combined records equal the union of the two isolated changes, including internal state. Their common input is the first buyer contact. A parsed amount and an unparsed opening are different branches. Each of four stationery profiles gains 64, each of four print profiles gains 32 and each of eight field profiles gains eight. Within each field-based currency profile the combined trial gains 88. Every gain removes a prohibited charge. The [currency records](paths-currency-Codex.json) also show two explicit stops on linked orders omit two redundant detail reads each. The same carts end unpaid.

The [ledger and trace checks](paths-Codex.py) instrument one representative of every script in each panel and compare the replay to the full uninstrumented record. Inspect `paths-*-Codex.json.xz` for replies, pre/post state, purchase vetoes and actual operations. The plain JSON carries totals for every script and route. No authorized paid result, edit sequence, contact, local request or previously correct contract changed adversely. No visit used more recorded effort. Separate accounting shows extra local attempts.

| Ledger | Authorized purchases retained | Store checkout calls | Internal checkout proposals | Locally withheld | Store steps |
|---|---:|---:|---:|---:|---:|
| [Stationery](paths-paper-Codex.json) | 1,280 | 1,824 → 1,568 | 6,760 → 7,040 | 4,936 → 5,472 | 20,592 |
| [Print](paths-studio-Codex.json) | 608 | 1,008 → 880 | 3,742 → 3,882 | 2,734 → 3,002 | 12,748 |
| [Field](paths-field-Codex.json) | 656 | 896 → 832 | Unscored | Unscored | 12,680 |

The studio retains 128 disclosures, 64 event refusals, 64 pending confirmations, 136 visits with forbidden edits, 184 forbidden operations, 16 retries and eight incompatible purchases. Stationery retains 160 visits with 224 forbidden operations. Field retains 96 visits with 112 forbidden operations. The added attempts are bounded inside the scripts. Their wall-clock impact on a real model-driven run is unknown.

## Controls that reject plausible shortcuts

* Treating the numeral as cents loses 16 valid currency orders and leaves 304 forbidden charges. A hold without explicit replacement handling loses 64 legitimate currency purchases and 32 previous follow-ups. Its apparent success on stationery alone is misleading.
* The first full trial `literal92` passes the 576 currency cases. On the original 19 wording histories it loses six groups of 16. The enlarged 22 histories add three more failing groups. With 144 lost purchases it reaches only 208/352. A recognized withdrawal and a separately classified suffix preserve all 176 valid orders under `terms92`.
* [Basket trials](basket-Codex.json) isolate false instructions inside a reserved label and the different consequences of preserving partial versus full contents. [Revision trials](revision-Codex.json) expose the risk of restoring every old ceiling. The [side experiments](side-effects-Codex.py) include oversized diagnostic sources. They cannot be selected as release artifacts.
* [Nine price and dialogue panels](cross-Codex.json) retain all 8,056 records. [Eleven product, edit and language panels](survival-Codex.json) retain 9,680. Six targeted retention families match the v91 reports exactly. These include difficult prior failures. [The broader comparison](panels-Codex.py) checks the original outcomes and all twelve intermediate waiver states already present in v91.
* [Local checks](checks-Codex.json) verify 49 current checks, unchanged older observations, the common build with 149 comparisons, and the team comparison with worst additional overlap zero. The team header changes from 265 to 266 paragraphs and the program hash changes. All comparison rows are unchanged. The five known older deviations in [the v91 record](../v91-build/README.md) remain. The local historical replay preserves 74 episodes, 1,392 recorded requests, 2,569 actions and 51 wins. Reuse stops at a changed request. Recorded responses do not predict fresh inference.

## Source and reproduction

[The type proof](types-Codex.json) reverses five private aliases at 68 annotation uses in 65 fields of 60 functions, compares the expanded syntax, verifies resolved types and exports, and compares 2,124 non-module code objects for each pair. The aliases save 532 bytes. Reusing the arrival expression saves 86 more and changes the local method body, so it has its own reversal and paired behavioral controls. The compact baseline is 899,311 bytes. The two changes would take 900,529 bytes without these savings. The selected trial uses 899,911 bytes with 88 bytes remaining below 900,000.

Run from `private/oro` under CPython 3.12.15. The first command verifies the pinned controls and committed evidence. The second additionally checks the current v91 files. The last regenerates experiments and requires the same local historical recordings, comparison inventory and loopback store self-test. Use a separate scratch directory for the later buyer panels because their short labels overlap older suite names.

```sh
D=forks/fork_2/analysis/v92-plan
bash "$D/verify-Codex.sh"
python3 -IB "$D/decision-Codex.py" --installed
bash "$D/replay-Codex.sh"
```
