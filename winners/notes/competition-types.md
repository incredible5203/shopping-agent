# Competition types and historical coverage

This inventory covers the public records retrieved on December 3, 2026. A competition is identified by its immutable `race_id`; a suite groups related qualifying evaluations and races. A suite number, benchmark number, task family, product domain, raw race winner, and emissions leader are different concepts. The archive retains these distinctions rather than treating every leaderboard row as a separate competition.

**Winner-identity correction:** the original history API's winner is the recorded/incumbent leader, which can reflect pooled standings. It is not automatically the single-race raw-score maximum. All **227 completed race details** are now preserved: the recorded leader matches a raw maximum in **113 races** and differs in **114**. There are **277 distinct tied raw-top versions**: 122 in the original archive, 152 additional downloads and 3 unreleased. Together with the original 181 sources, **333 source versions** are preserved. See the [corrected functional analysis](competition-strategy-taxonomy-ko.md), [every-race functional index](competition-functional-index-ko.md), [taxonomy JSON](../research/strategy-taxonomy.json), and [raw-leader source manifest](../research/raw-leader-source-manifest.json). Original snapshots remain unchanged.

## Inventory supported by the captured API

The three captured history pages contain **232 distinct race records: 227 completed races and 5 cancellations**. Those original rows name **170 distinct recorded-winner agent versions**, not 170 distinct raw-score champions. A recorded leader may appear in several competition records while sharing one downloaded source file. The separate top-history response preserves earlier leaders and emissions changes that cannot be reconstructed from those history rows alone.

| Type | Suite | Completed races | Cancelled races | Completed race numbers | First race start through last completion, interpreted as UTC |
| --- | ---: | ---: | ---: | --- | --- |
| ShoppingBench, fixed catalog and tools | 3 | 149 | 1 | 1–149 | April 14, 2026 19:00 through September 10, 2026 05:18 |
| ORO Bench, named task families | 140 | 1 | 1 | 1 | September 10, 2026 19:00 through September 11, 2026 00:08 |
| ORO Bench, named task families | 142 | 5 | 1 | 1–5 | September 16, 2026 19:00 through September 20, 2026 22:16 |
| ORO Bench, named task families | 144 | 10 | 1 | 1–10 | September 21, 2026 19:00 through October 1, 2026 00:03 |
| ORO Bench, composed situations (`TF8`) | 146 | 20 | 1 | 1–20 | October 2, 2026 19:00 through October 22, 2026 01:14 |
| ORO Bench, independent generated worlds | 160 | 42 | 0 | 1–42 | October 22, 2026 19:00 through December 3, 2026 03:56 |
| **Total** | | **227** | **5** | | |

Evidence: [history page 1](../raw/races-history.json), [page 2](../raw/races-history-100.json), [page 3](../raw/races-history-200.json), and [suite metadata](../raw/suites.json). Counts and intervals above are calculated from those records, not estimates from a chart. The history endpoint places cancelled records after completed records; consumers must sort by explicit timestamps instead of trusting response position.

The suite endpoint exposes fourteen suites. Their public metadata describes the following additional groupings:

| Exposed suite IDs | Public execution identity | Benchmark labels | Race coverage in captured history |
| --- | --- | --- | --- |
| 1, 2, 3 | `legacy_shoppingbench` | No benchmark name or number | Races only for suite 3; suites 1 and 2 have top-history events |
| 140 | `envpack`, `oro.env.v3`, runtime 0.3.2 | ORO-Bench 1 | 1 completed race |
| 142 | `envpack`, `oro.env.v3`, runtime 0.3.4 | ORO-Bench 2 | 5 completed races |
| 144 | `envpack`, `oro.env.v3`, runtime 0.3.4 | ORO-Bench 3 | 10 completed races |
| 146, 148 | `envpack`, `oro.env.v3`, runtime 0.3.6 / 0.3.4 | ORO-Bench 4 | 20 completed races associated with suite 146; none returned for 148 |
| 150, 152, 154, 156, 158 | `envpack`, `oro.env.v3`, runtime 0.3.4–0.3.6 | ORO-Bench 5 | No race records returned for these suite IDs |
| 160 | `envpack`, `oro.world.contract.8`, runtime 4.0.0 | ORO-Bench 6 | 42 completed races; active qualifying suite |

The absence of race rows for an exposed suite does not establish that no evaluation occurred. It establishes the narrower fact that the captured race-history endpoint returned none for that suite ID. Benchmark labels can span multiple suite IDs. Do not invent races for suites 148–158 or merge distinct `race_id` values because their display labels match.

The saved `GET /v1/public/suites/{id}/problems` projections add exact public qualifying distributions:

| Suite IDs | Public qualifying roster | Primary snapshot |
| --- | --- | --- |
| 1, 2, 3 | 30 legacy problems each: Product 10, Shop 10, Voucher 10; `qualifying_tasks` is empty for the legacy API shape | [1](../raw/suite-1-problems.json), [2](../raw/suite-2-problems.json), [3](../raw/suite-3-problems.json) |
| 140 | 35 generated tasks: five each of TF1 through TF7 | [140](../raw/suite-140-problems.json) |
| 142, 144 | 30 generated tasks each: five each of TF1, TF2, TF3, TF5, TF6, TF7; no TF4 rows | [142](../raw/suite-142-problems.json), [144](../raw/suite-144-problems.json) |
| 146, 148, 150, 152, 154, 156, 158 | 30 generated tasks each, all `family: composed`, with `TF8-composed-*` task IDs | [146](../raw/suite-146-problems.json), [148](../raw/suite-148-problems.json), [150](../raw/suite-150-problems.json), [152](../raw/suite-152-problems.json), [154](../raw/suite-154-problems.json), [156](../raw/suite-156-problems.json), [158](../raw/suite-158-problems.json) |
| 160 | 30 generated tasks, all `family: world`, with opaque `t-*` task IDs | [160](../raw/suite-160-problems.json) |

The completed-race type totals are therefore **149 legacy, 16 early named-family, 20 composed, and 42 independent-world competitions**, using suite metadata and its public roster as the observable classification. This is a label for each competition's exposed environment generation, not a reconstruction of its hidden task mix. The `qualifying_tasks` list is identical across the seven captured composed suite projections when sorted by task ID; identical public goals and identifiers do not establish that private packs, tools, graders, or race tasks were identical.

## ShoppingBench: three shopping problem types

The historical public qualifying suites contain three explicit categories:

| Category | Task being evaluated | Main reasoning requirement | Common weakness to investigate in winning code |
| --- | --- | --- | --- |
| Product | Find one suitable product/SKU under stated requirements | Match title, attributes, variant options, services, and price | Search-result text mistaken for verified SKU facts; wrong variant; incomplete attribute normalization |
| Shop | Find a seller offering all requested products | Join several product requirements on the same seller | Individually correct products from incompatible sellers; search truncation hides the only common shop |
| Voucher | Construct an affordable basket under voucher rules | Apply scope, minimum spend, fixed/percentage discounts, caps, and final budget | Discount applied to an ineligible subset; rounding/boundary mistakes; minimum-spend or same-shop rule missed |

The original repository exposes thirty qualifying examples in each static suite, with ten of each category. These distributions describe the public qualifying files; they do not prove the distribution of any hidden race bank.

| Historical public suite | Qualifying categories | Qualifying difficulty labels | Repository evidence |
| --- | --- | --- | --- |
| 1 | Product 10, Shop 10, Voucher 10 | easy 9, medium 9, hard 12 | [`18b8e68`, March 26 release](https://github.com/ORO-AI/oro/blob/18b8e68f66a8db67f829d7c1842e9cb97cde40d4/data/suites/problem_suite_v1.json) |
| 2 | Product 10, Shop 10, Voucher 10 | medium 12, hard 18 | [`e3cdc4b`, April 7 addition](https://github.com/ORO-AI/oro/blob/e3cdc4bcdbf4cb9c25706a6de0e76b1b56b6fb69/data/suites/problem_suite_v2.json) |
| 3 | Product 10, Shop 10, Voucher 10 | easy 21, medium 9 | [`6532d2e`, April 13 replacement](https://github.com/ORO-AI/oro/blob/6532d2ef9bd26000180ff65c58f65cecead0d875/data/suites/problem_suite_v3.json) |

These are retrieved reproducibly with `git -C public/oro show COMMIT:data/suites/problem_suite_vN.json`; no checkout or modification of `public/oro` is needed. The [April 13 official release note](https://oroagents.com/docs/resources/changelog/2026-04-13) documents the two-phase race system and refreshed Product/Shop/Voucher suite. Early top-history events predate that race system and remain leader events, not invented race wins.

## Early ORO Bench: seven capability families

The September public runtime introduced the following identifiers. The order and exact names are preserved in [`85e7bac:subnet/local_generated_validator.py`](https://github.com/ORO-AI/oro/blob/85e7bac8402c079c5b75c5d6a59d47a16ce9116e/subnet/local_generated_validator.py); the same commit's [miner guide](https://github.com/ORO-AI/oro/blob/85e7bac8402c079c5b75c5d6a59d47a16ce9116e/docs/miner-guide.md) describes the thirty-five-task practice roster. The capability descriptions below are analytical summaries, not additional API enum values.

| Identifier | Family | Capability and characteristic risk |
| --- | --- | --- |
| TF1 | `intent_decomposition` | Separate firm requirements from softer preferences; a preferred brand must not override a hard budget or required capability. |
| TF2 | `retrieval_recall` | Retrieve the relevant candidate set rather than stopping at one plausible hit; narrow queries and result caps can hide valid options. |
| TF3 | `constraint_satisfaction` | Check the conjunction of requested product facts, variant details, budget, and stock; satisfying most constraints is insufficient. |
| TF4 | `preference_reasoning` | Discover or resolve shopper preferences and trade-offs; guessing an unstated preference is weaker than asking and using the answer. |
| TF5 | `ranking` | Apply the requested priority order to acceptable candidates; cheapest, lexicographic best, and Pareto filtering require different comparisons. |
| TF6 | `recovery` | React to stock/price changes and revised requests; revalidate the final candidate and retire stale cart entries or assumptions. |
| TF7 | `justification` | Support a choice with facts observed through tools; unsupported claims and mismatched evidence can invalidate an otherwise reasonable selection. |

The historical [glossary](https://docs.oroagents.com/docs/glossary) also names the seven families. It is an older documentation snapshot: the current site's changelog retires glossary pages in November. The [official September 17 announcement](https://oroagents.com/docs/resources/changelog) records the switch from static ShoppingBench to immutable EnvPacks and family-specific rewards. The API already contains an EnvPack race beginning September 10, so the announcement date is not a reliable boundary for classifying individual race records.

Historical generated rewards were not uniformly binary: released examples and runtime tests include fractional retrieval reward and preference-reasoning reward handling. Do not reinterpret a historical score as a count of passed tasks under the later scoring contract. Use the saved execution metadata and original score fields when comparing historical winners.

## Composed ORO Bench: TF8 situations

The public [suite 146 projection](../raw/suite-146-problems.json) directly exposes `family: composed` and `TF8-composed-*` IDs. It therefore supplies a primary source for an eighth family that the older seven-family glossary does not describe. This phase accounts for twenty completed races associated with suite 146. Later exposed suites 148–158 also carry composed qualifying rosters, although no additional race rows for those IDs appear in this snapshot.

The thirty public composed goals span food, cosmetics, clothing, furniture, electronics, household goods, and vehicle parts. Each combines explicit product/attribute, stock and price requirements with contextual use: restocking a familiar item, replacing a broken item, matching a workplace item, honoring a recipient's requirements, or fitting a partner's plan. The wording asks the agent to consult the shopper if that context changes the specification. These are observable properties of the qualifying requests; they do not disclose the hidden answers or establish that a given question is always mandatory.

For source review, the main risk is handling the visible attribute match as a complete solution while missing a context-dependent requirement, or following a fixed question script that does not resolve the actual uncertainty. A capable implementation must carry requirements across retrieval, conversation, changed conditions, and final choice instead of ending after one historical family-specific action. The October 8 [research report](https://oroagents.com/benchmarks/oro-bench) describes layered shopping situations and changing markets; its report date predates the later world-contract transition, so its compiler details must not be assumed to describe every current world.

## Current ORO Bench: independent worlds and complete-task correctness

The October 22 transition is visible in both the [official changelog](https://oroagents.com/docs/resources/changelog) and repository commit [`83b0dbf`](https://github.com/ORO-AI/oro/commit/83b0dbf60e32261367b217a6e3e02157668acdcb). Suite 160 uses `oro.world.contract.8`. Its tasks run in worlds with their own catalog, tools, shopper interaction, and rules. The seven historical TF identifiers are useful capability labels, but they are not a guaranteed dispatch interface for current worlds.

The current [local miner guide](../../../../public/oro/docs/miner-guide.md) specifies that tools arrive in `problem_data["environment"]["policy_view"]["tools"]`. Each call consumes a step, including invalid calls and the final order or decline. Each fully correct finish receives 1; other finishes receive 0. The request can impose question budgets and procedures as well as product and price constraints. The [current ORO Bench documentation](https://oroagents.com/docs/oro-bench) describes the source catalogs and per-world renaming of brands and product IDs; memorizing the source catalog is therefore a poor routing signal.

For current development, classify observable demands in parallel rather than choosing a single old TF branch:

| Observable task property | Strategy it should activate |
| --- | --- |
| Ambiguous use case or shopper-held needs | Ask focused questions through the advertised tool, inside its budget; add answers to the hard/soft constraint ledger. |
| Similar listings, variants, or accessory decoys | Inspect representative product pages; distinguish the requested item from compatible parts, bundles, and accessory listings. |
| Minimum inspection/comparison requirement | Count distinct qualifying inspections and complete the named procedure before finishing. |
| Cheapest/best/Pareto or tie-break requirement | Expand the candidate set as the available search permits; compare normalized facts using the stated priority order. |
| Changing price, stock, budget, or intent | Recheck observations after events, invalidate stale choices, and preserve the shopper's updated requirements. |
| No acceptable product | Follow the world's actual decline interface and any stated evidence or closest-alternative procedure. |
| Required explanation or claims | Build the justification from observed listing/SKU facts, not generic product knowledge. |

The guide's current feedback categories are useful review labels: did not finish, request not met, needs not found, changes missed, process requirement missed, and not the best option. A feedback label is not a full disclosure of the hidden grader, and code inspection alone does not establish how often a weakness occurs.

## Product-domain profiling implications

**Development requirement:** before committing to a domain strategy, review a few representative products using only the world's supplied schemas and observations. Treat the store as the task's simulated shop/catalog; the public record does not grant access to another miner's private store.

An initial profile should record observed categories and product roles, variant structure, usable attribute names and units, price/currency patterns, stock representation, and search/filter behavior. For example, the saved current [suite 160 public roster](../raw/suite-160-problems.json) states budgets in US cents and includes explicit step and question limits; earlier composed goals use PHP. Parse the unit supplied by the actual world rather than carrying a currency or price scale across eras. Examples of useful provisional routes include electronics with model/accessory ambiguity; furniture with dimension/material/style constraints; appliances with capacity/energy/installation facts; apparel with size/fit/color variants; and mixed or unknown catalogs. These are engineering hypotheses, not official competition categories or reliable labels for the underlying source dataset.

Use a small bounded sample, retain the evidence and confidence, and leave the profile unknown when observations conflict or are sparse. Adapt querying, inspection depth, normalization, and comparison to that profile. Continue to revise it after new products or tool responses. A few products cannot prove catalog-wide completeness, and profile probes must never consume the steps needed to ask required questions or finish the task. Schema/contract handling comes first; observed store nature then steers the strategy inside that contract.

## Winner and date caveats

The captured [top-agent response](../raw/top.json) identifies **REIGN v2**, version `06b105ae-7172-74b7-8000-55560959112a`, as emissions leader, with Overall score `0.236`. Suite 160 race 42 names it as the recorded winner; the [released race standings](../research/race-details/39da7c12-ca80-48b6-a568-b171288f3f25.json) independently confirm it is also a raw-score leader at `0.4111`. Its [agent metadata](../raw/current-winner.json) gives qualifying score `0.85`. These are three different metrics.

The race completed at `2026-12-03T03:56:36.675845`, interpreted as UTC: **December 2, 2026 at 10:56 PM America/New_York**. Its code was released at the subsequent top-agent computation. “Winner as of December 3” in these notes means the leader visible in the December 3 collection, not a claim that the entire December 3 New York calendar day has completed.

Since the July 22 pooled-scoring change, raw race victory does not necessarily mean promotion to the emissions lead, and a recorded history winner need not lead that race's raw score. The original archive preserves recorded winners and top-history events; the corrected research separately identifies all tied raw-score maxima. Source availability is checked through the public artifact endpoint; a cancellation has no winner, and unavailable code remains explicitly unavailable. See [source methodology](source-methodology.md) for reproduction and limitations.
