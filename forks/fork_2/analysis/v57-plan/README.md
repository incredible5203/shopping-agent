# Evidence for the fork_2 v57 decision

December 19, 2026 in Berlin · [Protocol](protocol-Codex.md) · [Frozen source](../../agent_v56.py) · [Failure analysis](review-agent-v56-Codex.md) · [Development decision](../../update-plan-agent-v57-Codex-2026-12-19.md) · [Audit](audit-Codex.json)

## Coverage and limits

All experiments were offline. v56 is the immutable control. KP is a disposable candidate that recognizes additional opening prohibitions. The control and candidates received the same customer text, goods, actual stock, budget, fee and scripted proposals within each pair. A correct action includes justified abstention. Each reported error count describes a history with that error, so columns can overlap. A store test checks final receipt, amount and cart as well as action permissions. Other panels reuse inputs or exercise an internal stage. Do not combine them into a race score.

### Full entry point with scripted model proposals

| [World or view](stores-Codex.json) | Correct v56 → KP | Gains / lost successes | Valid purchases kept | Charge errors | Forbidden edits | Missed orders |
|---|---:|---:|---:|---:|---:|---:|
| Office inventory, two tool vocabularies | 170 → 170 /200 | 0 / 0 | 90 | 30 → 30 | 30 → 30 | 0 → 0 |
| Garden inventory, repeated units and fees | 230 → 230 /240 | 0 / 0 | 90 | 10 → 10 | 10 → 10 | 0 → 0 |
| Travel goods, new labels and commands | 175 → 185 /200 | 10 / 0 | 85 | 25 → 15 | 10 → 5 | 0 → 0 |
| Existing cart, unseen, repeated and partial reads | 42 → 42 /60 | 0 / 0 | 12 | 0 → 0 | 15 → 15 | 6 → 6 |
| Workshop, opaque gauges, sets and joint requests | 226 → 256 /300 | 30 / 0 | 106 | 34 → 10 | 40 → 20 | 30 → 30 |
| New clothing inventory and 20 independent instruction groups | 124 → 226 /300 | 102 / 0 | 106 | 118 → 34 | 100 → 40 | 30 → 30 |
| Total for these six sets only | **967 → 1,109 /1,300** | **142 / 0** | **489** | **217 → 99** | **205 → 120** | **66 → 66** |

The six sets used 8,557 → 8,240 store calls and 13,205 → 12,689 scripted model calls. No affected history needed extra calls or lost a legitimate receipt. The 142 improvements all corrected handling of restrictions. No increase in the number of valid purchases was demonstrated. The [separate check](keep-Codex.json) confirms byte-equivalent serialized histories for office, garden and the existing cart by digest. It also reproduces 80 repeated-identifier histories in isolated, grouped and reversed interleaved orders, 80 forced actions, 72 ending schemas and 40 stopping decisions.

The new store reuses identifiers from the workshop for berets, ribbons, VX-27 dress forms and sewing kits. Single-item, four-category single-line and repeated-unit worlds improved from 22 to 42 correct out of 60 each. Two-line and three-line requests improved from 29 to 50 each. The two inventories use the same simulator and related call sequences. They test transfer across content and instruction order, with no claim of independence between every observation.

### Paired alternatives

| Intervention | Observed effect | Decision |
|---|---|---|
| K, preserve or do not touch the cart | 139/300 on clothing, 348/1,296 in the combined panel | Keep with P. Either clause can otherwise invalidate the other. |
| P, shopper arranges payment | 151/300 and 450/1,296 | Keep with K. |
| KP, both opening recognizers | 226/300 and 774/1,296 | Select. Only `Runtime.opening_block` changes. |
| L, unconditional substring match | 72 lost valid purchases on clothing. In [combined cases](cross-Codex.json) it gained 546 but lost 72. | Reject. A quote, condition or later revision can contain the same words. |
| X, forbid all cart operations on an edit restriction | In combination with KP, forbidden writes fell from 15 to zero on the 60 cart controls. Missed permitted orders rose from 6 to 18. | Reject. The twelve affected histories were already faulty due to writes. Losing a permitted purchase remains a regression. |
| N, recognize case variants of the negative operator | With KP, 864/1,296 and 288/324 product cases. The later [review timing trial](refresh-Codex.json) lost two prior successes. | Reject the extension. One loss occurred even with a visible correction. |
| H, retain merged attributes when a field is missing | 18 gains and 18 losses on 324 cases. A different variant inherits the former veto. | Reject. |
| M, keep the previous observation when only identifier, quantity and price are present | With KPN, 1,128/1,296 but two losses on the 22 revision controls. The repeated review panel also lost corrected purchases. | Reject. Row shape alone cannot certify variant continuity. |
| D, reject any different singleton text | 80 gains and 48 losses in 560 property checks | Reject. Different strings can express compatible properties. |
| A, interpret a numeric prohibition before a general refusal | Six valid purchases restored in 80 price cases. Together with KPN it gained 24 and introduced 21 newly prohibited purchases in 432. | Reject. Passing a price test cannot compensate for a missing requirement. |

[Clause checks](clauses-Codex.json) isolate the two Boolean outputs across three request shapes, both clause orders, older wording, contractions, qualified statements, prior grants and communications. v56 passed 954/1,116 and KP passed 1,116/1,116. These are predicate checks. [Combined controls](cross-Codex.json) use 3 item shapes × 12 instructions × 6 property states × 3 dispatch or read paths × 2 review modes. Each shape improved from 80 to 258 out of 432. The 96 valid purchases survived. Cases violating payment permission fell from 510 to zero in this panel, while 72 edit violations and 504 unsuitable purchases remained. Many are simultaneous. Reducing the number of payments on denied requests explains the change in item errors. The isolated [product checks](products-Codex.json) remained exactly unchanged with KP.

### Regression and reproduction

[Controls](controls-Codex.json) match all twelve earlier authority studies. [Continuity](keep-Codex.json) retains 260 product, 95 measurement, 1,280 question, 320 reply, 270 term and 160 operation histories. The [matrix](matrix-Codex.json) retains 3,531 passes across 4,156 cases. The [preservation set](preserve-Codex.json) retains all 1,318 histories. [Archived replay](replay-Codex.json) reproduces 252 wins in 362 complete histories out of 370, with the same eight prior divergences. The [recorded review subset](recorded-Codex.json) matches 1,392 model requests and 2,569 actions in 74 earlier paid histories. The replay stops at a changed request. The 51 historical wins in this subset are inherited.

The selected [builder comparison](build-Codex.json) covered 85 artifacts. Maximum unpublished similarities were 0.316336 for structure and 0.752542 for prompts. The [team report](team-Codex.txt) used 354 public sources and found zero uncovered matches. [All 49 current checks](gates-Codex.json) passed with the previous historical failures retained. Replacing the provisional KPN candidate with KP required a new build, authority comparison, preservation run, replay and checks on the narrower source. The matrix already contained both exact sources. The identical cart verdicts and disjoint product tests alone would have missed the timing regression.

Run [the reproduction script](reproduce-Codex.sh) from `private/oro` at the decision commit, with the previous offline archives at `../../local-runs` or `ARCHIVES`. The comparison builder creates a temporary directory under the private analysis tree. It needs write access there. The peer inventory must match the checkout for identical reports. Individual studies were run in separate work directories and rechecked with [the audit](audit-Codex.py). That script supports `--working` at the decision commit. Its `--release` mode must stop. On subsequent builds use the frozen file without `--working`.

No new qualification, main-stage, practice or paid run occurred. No estimates of the live frequency of these conditions are available. The tested variation does not cover arbitrary languages, all hidden variant policies, concurrency, every new tool contract or unknown future scoring distributions.
