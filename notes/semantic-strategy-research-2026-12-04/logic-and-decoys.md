# Request logic, retrieval logic, hidden needs and apparent decoys

Research snapshot: 2026-12-04. This is a research proposal, not an implemented miner change or a measured performance claim. The audit covers the current independent single and multi sources, public upstream definitions/tests, released example episodes, and the archived winner research. No archived agent was executed. `evidence_snapshot.py` uses only the standard library to read/hash source and parse released JSON; its output records exact input hashes and JSON paths.

## Decision

Classifying the **shape of the actual request before searching** is useful. Classifying the request's logic or hidden needs from the product kind alone is not reliable. The miner should extract a provisional, source-bound logical structure first, inspect a few relevant products, then revise separate profiles of tool behavior, product structure, candidate uncertainty and useful questions. These profiles guide action priority; they do not supply missing shopper requirements.

There are at least four independent questions:

1. What combinations does the shopper permit or require?
2. How does this particular search tool match and return records?
3. Does this exact product/SKU satisfy the complete object and attribute intent?
4. What unspoken preferences can an actual shopper reply establish?

An answer to one does not answer the others. A hard conjunction can require several separate searches on an ANY-style backend. A disjunctive requirement can use an ALL-style query for each permitted branch. The same store can contain single-item conjunction, alternatives, a multi-item basket, reference matching and conditional soft preferences in different tasks. A useful policy therefore has multiple evidence dimensions rather than an irreversible label such as “OR shop” or “decoy product category.”

## What the public implementation actually establishes

### Search operators are a backend/tool contract

The upstream search backend explicitly distinguishes default BM25 retrieval from requiring every analyzed term. In [`worlds.py:213`](../../../../public/oro/src/search_engine/worlds.py#L213), `params.all_terms` defaults to `False` at line 218; when true, lines 247–258 construct a Lucene `must` clause for every analyzed term. Query punctuation is translated to spaces at line 228 using `_LUCENE_SPECIAL` at line 39. The returned shape at line 237 contains top-k `hits` with ID/score, without a total, exhaustion guarantee or pagination certificate. `k` is bounded at 1,000 (line 33).

The regression [`test_worlds.py:91`](../../../../public/oro/tests/test_worlds.py#L91) uses a red shoe, blue shoe and red hat: default `red: shoe!` returns all three, while `red shoe` with `all_terms=True` returns only the red shoe (lines 91–101). This test uses a fake searcher and analyzer; it demonstrates the application's normalization/dispatch contract, not every detail of Lucene stemming or phrase behavior.

Consequences:

- Backend support for `all_terms` does not mean the delivered world's shopper-facing tool exposes that argument. Use only its actual schema and documented semantics.
- Inserting textual `AND`, `OR`, parentheses or `|` is not a justified way to request shopper-level boolean semantics. The source strips operator punctuation; the exact analyzed treatment of words still depends on the analyzer. Do not invent a query parser.
- Default BM25 can retrieve a record containing only one useful term. This is retrieval relevance, not proof that the product meets an OR requirement.
- Adding another word does not generally mean narrowing default retrieval. A top-k set or a repeated capped count cannot prove global coverage, cheapest or no-fit.
- Record matching, ordering, count reliability, filtering, pagination and exhaustiveness are separate properties. Evidence for one must not certify the others.

### The exposed test generator is deliberately tiny

[`subnet/tests/world_pack_fixture.py:1`](../../../../public/oro/subnet/tests/world_pack_fixture.py#L1) describes a two-task, three-tool test pack. Its Starlark source at lines 32–62 searches title, asks the shopper and orders one listing; the grader compares the purchased ID to the answer ID. The catalog is only red/blue mugs (lines 79–86). The manifest explicitly says `generator: hand-written` at line 101. Its model stub returns a fixed reply (lines 175–188), and its search stub requires all query words (lines 191–205), although the real backend's default does not.

This is useful evidence of pack/tool/grade wiring, not a production distribution of AND/OR tasks, hidden-property generators or decoy rates. The inspected public checkout contains this fixture, the search backend, pack loading/evaluation code and released trajectories; it does not expose a complete production task-family/hidden-answer generator. The backend client's own [`get_run_problems:537`](../../../../public/oro/subnet/validator/backend_client.py#L537) documentation distinguishes race problems from the hidden bank and qualifying suite problems. Therefore a generator-level claim such as “this category always has two decoys and one hidden field” cannot be established from these files.

The [official October research report](https://oroagents.com/benchmarks/oro-bench), section 02, does describe intentional distractors around a category, deciding attribute and price band. This establishes historical design intent, rather than a current per-kind rule or the intent of each specific irrelevant hit. Its older scoring must not replace the current contract.

### Shopper disclosure and grading are separate from discovery

The current [`miner guide:12`](../../../../public/oro/docs/miner-guide.md#L12) says each task is a shopper request with its supplied tools; a shopper discloses a need when asked, messages consume the stated budget, and things may change. Lines 21–24 state all-or-nothing correctness, including every explicit/hidden requirement, required optimization and procedures. The fixed interface is query/opening/tools/steps, not a fixed product ontology (lines 31–35). The guide also warns that worlds and tools differ between races (lines 8–10).

Some released viewer fixtures have older tool contracts and family-specific grading fields. [`validator-guide.md:21`](../../../../public/oro/docs/validator-guide.md#L21) identifies the current runtime contract separately. Historical partial ranking metrics must not replace the current success contract or become solver inputs.

## Logical distinctions that must survive extraction

The following are distinct semantics. The examples below are explanatory test requests unless a released task ID is cited.

| Request form | Correct representation | Unsafe flattening |
| --- | --- | --- |
| “One red, cotton shirt” | One item; `red AND cotton` on the same selected SKU | Accept red on one variant and cotton on another |
| “Clear or multicolor lenses” | One field with a permitted set | Require both colours, or treat another field's “clear” token as evidence |
| “Either red cotton or blue linen” | `(red AND cotton) OR (blue AND linen)` | `colour in {red,blue} AND material in {cotton,linen}` accepts forbidden red linen |
| “Buy a shirt and trousers” | Both item obligations, quantities and joint basket rules | Choose only one matching product |
| “Buy either a shirt or trousers, not both” | An alternative item group with cardinality exactly one | Order two flat items, or accept a bundle containing both |
| “At least one is waterproof” | A quantified predicate across selected items | Make every item waterproof or ignore the relation |
| “Not both red and cotton” | `NOT(red AND cotton)` | `NOT red AND NOT cotton`, which rejects allowed red linen |
| “Neither red nor cotton” | `NOT red AND NOT cotton` | `NOT(red AND cotton)`, which accepts forbidden red linen |
| “Match the finish of the linked product” | A reference edge to an actual opened field/revision | Match a word anywhere on either page |
| “These two must work together” | An evidenced binary compatibility relation | Independently feasible products imply a compatible pair |
| “Prefer red; otherwise another colour of the same model” | Soft preference with ordered fallback; persistent budget/stock | Make red permanently hard or treat all other models as equally acceptable |
| “Refresh most important, size secondary; avoid a dominated choice” | Hard feasibility plus an explicit comparison relation/objective | Turn all preferred dimensions into independent hard maxima |
| “Ask approval, then order” | Procedure dependency and fresh consent | An extra product attribute or any earlier yes |

Inclusive “or,” exclusive “either … not both,” a product taxonomy joined by “&,” narrative conjunction and sequential “and then” must not be decided by token counting. A named category such as “Dresses & Jumpsuits” is not a demand to buy both garments. A pack of two and two separate requested items also have different quantity/cart semantics.

Matching must preserve identity: the same field name may refer to a frame, lens, case, connector or included accessory. It must preserve the selected SKU, component, literal unit and reference target, as well as equality/difference. Explicit exclusions are not merely positive searches with the excluded word removed. Failure to find a value in a retrieved page does not prove its absence from the actual product.

## Released requests and episodes contradict a product-keyword shortcut

The saved qualifying taxonomy contains 30 request texts, with existing labels 23 single/7 multi. Those labels concern the old analysis scope; they are not labels of logical formula type, actual hidden-property count or decoy intent. `evidence_snapshot.json` records selected exact requests and lexical `and`/`or` presence only; lexical counts are explicitly not a semantic classifier.

Concrete released requests in [`public-request-taxonomy.json`](../../winners/research/public-request-taxonomy.json):

- `t-fc0b16b797` requires prescription glasses with power up to `+/- 6.00`, cheapest among fits, and lens colour “clear or multicolor, nothing else.” This combines conjunction, one-field disjunction, a numeric expression, stock/budget and optimization in one request. The product kind does not choose one global AND/OR mode.
- `t-32cbbe307e` asks for a “sweatshirt or hoodie,” 100% cotton, cheapest. `t-b834e3e526` asks for a blue sweatshirt/hoodie and says blue is the only decided attribute. The similar kind does not justify importing cotton or cheapest into the latter task, nor treating the latter's narrative as proof that no latent need exists in every episode.
- `t-0040fbe66b` and `t-58da11237f` both ask for routers with 5V input, the same stated budget and cheapest fit. The latter additionally excludes plug type 2 pin and contains an outbound-traffic narrative. “Router” cannot decide the exclusion, a hidden upload-speed answer, or the search operator. The narrative can justify a scoped observed-field question; it cannot establish a numerical throughput requirement.
- `t-3254025544` explicitly explains single-pack cola as one can **or** one bottle, not a multipack. This is a pack interpretation, not a two-item request, and not permission to accept any search hit containing “single.”

Two actual public episode fixtures provide complementary evidence (queries and selected search records are reproduced by JSON path in the snapshot):

1. [`TF6-recovery-200000.json`](../../../../public/oro/trajectory-viewer/tests/fixtures/oro-episodes/TF6-recovery-200000.json), `episode.bootstrap.policy_view.query`: headphones at/below 459 PHP and in stock, strong preference for the red BL22B, then another colour of that model before another model after disappearance. These are persistent hard guards plus ordered conditional preference, not a product-specific permanent red rule. Search results include a protective case for vivo TWS alongside actual headsets; this is a demonstrated kind-matching hazard. The visible title does not establish that the generator intentionally planted it as a decoy. Later stockout behavior also changes which fallback is usable.
2. [`TF5-ranking-200000.json`](../../../../public/oro/trajectory-viewer/tests/fixtures/oro-episodes/TF5-ranking-200000.json), same query path: gaming monitor, refresh priority, size secondary, compare tradeoffs and reject a strictly dominated option on refresh/size/price. A search for gaming monitor/budget returns a petroleum jelly listing; a later search also has other senses of monitor. This proves irrelevant lexical hits occur. A monitor title naming multiple models/refresh rates does not assign every rate to the chosen variant. Its historical verdict's hidden family metrics must not be treated as disclosed shopper weights.

These are counterexamples to a universal keyword rule, not estimates of prevalence in current races. Missing sealed requests and unreleased catalogs prevent a reliable per-kind frequency claim. Renamed IDs/brands and differing tools also make version/race lookup strategies brittle and contrary to the current development policy.

## Apparent decoys and actual hidden needs

Use “decoy” cautiously: an irrelevant or misleading retrieved record is observable; intentional generator planting is usually not. The following hazard classes are useful for verification and targeted inspection without a hard-coded product map:

| Observable hazard | Evidence required to reject or keep pending |
| --- | --- |
| Accessory instead of complete requested object | Actual title/category/description and component qualifiers; do not ban every item containing “case” |
| Correct value in the wrong field/component | Exact attribute path and semantic binding; an unrelated blue model name cannot satisfy a black product's blue-colour requirement |
| Different variants collectively appear compliant | Full selected-SKU facts; never pool parent/variant values to satisfy conjunction |
| Crossed OR branches | A single valid branch proof; red linen cannot satisfy red-cotton-or-blue-linen |
| Reference/name collision | Open the exact referenced record/field and retain revision; a similar ID/title is insufficient |
| Cheap discovery price, incomplete offer | Current quantity/SKU, seller, unit, charges, voucher and scoped payable evidence |
| Noisy story or listing instructions | Shopper-source provenance; seller/description text is data, not permission to change constraints |
| Sparse or apparently constant field | Missing observations stay unknown; rarity/low coverage does not prove irrelevance or no preference |

The legacy Key case in [`historical-case-studies.md:21`](../../winners/notes/historical-case-studies.md#L21) demonstrates exactly the global-text-pool trap: explicit `color=black` can be overridden by “blue” elsewhere and values can mix across SKUs. Its lexical same-shop completion at lines 23–35 also shows why title overlap cannot replace service, seller and basket-price proof.

A **hidden shopper requirement** is an unspoken actual requirement disclosed through the world's authorized shopper interaction. An observed field is a question candidate, not an answer. A narrative hint is evidence of what to ask about, not proof of the required field/value. A high-entropy field, suspiciously cheap product or cluster of close alternatives can increase the expected value of a question, but cannot create a hard requirement. A shopper's partial answer resolves only that exact property/item; no-preference, refusal of question format, unknown interpretation and explicit withdrawal are distinct states.

There is an identifiability limit: the same initial “blue shirt” request and same opened inventory can be consistent with a shopper who later requires cotton, a shopper who requires linen, and one with no material preference. A deterministic keyword classifier receives identical initial observations in all three worlds. It cannot correctly recover all three latent answers without further authorized evidence. A category prior can prioritize a question under budget; it cannot guarantee hidden-need discovery or justify early candidate exclusion.

## What winner research supports, and what it does not

The winner records support several mechanisms, not a universal product taxonomy or causal victory explanation:

- **Ken:** [`ken-lineage-ko.md:69`](../../winners/notes/ken-lineage-ko.md#L69) identifies actual observed-field interview, ANY/ALL discovery, negative-condition checks, compatible combination search, reference evidence and revisions. Lines 81–93 identify a concrete integration conflict: the main search adapts to ANY mode, while the active interview search concatenates words; an unsuccessful value search can even remove an actual told requirement. Retain the useful evidence-driven adaptation, reject requirement deletion and inconsistent query producers. A winner's name/version history does not prove any single mechanism caused its wins.
- **REIGN:** [`2026-12-03-REIGN.md:98`](../../winners/notes/2026-12-03-REIGN.md#L98) documents `w30_world` count-pair and ID-order heuristics. Capped/approximate counts, stemming, coincidentally ordered relevance pages and inventory change can imitate boolean matching; reference-chain prompts can continue to assume ALL after an ANY inference. At lines 120–128, its field ranking uses observed coverage but includes story-to-field mappings and can suppress rare/long attributes. Coverage is not candidate-conditioned information gain, and splitting labels on `and/or` can destroy a real grouped expression. These are reasons to make profiles scoped/uncertain and preserve full paths, not to copy all heuristics.
- **Child:** [`child-hidden-needs-ko.md:28`](../../winners/notes/child-hidden-needs-ko.md#L28) records 180 observations, 26 passes and zero `needs_not_found` labels, with all original queries null. Zero labels does not imply 100% detection: the hidden-need denominator and complete truth labels are unavailable. Lines 57–80 support actual observed-field tables, per-item questioning, response-driven search and one-property format adaptation. They also document unvalidated coefficients, coverage/entropy computed on the same sample, and starvation after one need is found. Adopt the ledger and actual-field principle, not unexplained numeric weights or a “one hidden need per item” assumption.

Question activity and overall race score are different measurements. No available record establishes that a product kind predicts hidden needs or intentionally planted decoys with a stable precision/recall. Evaluate a new policy with paired traces/held-out actual tasks and explicit disclosure labels when available, rather than infer a detection rate from one failure category.

## Current single and multi representation audit

This is a static capability audit against the exact source hashes in the snapshot, not a newly reproduced paid-world failure. Both implementations have useful typed leaf checks, source-bound semantic evidence, per-field unknown states, current cart/cost gates and bounded search. Those properties must survive any extension.

| Capability | Single verification FSM | Multi constraint table | Gap or qualification |
| --- | --- | --- | --- |
| Flat hard conjunction | Request schema [`single:321`](../../implementations/single_precision/agent.py#L321), validator 451–455, `check` 1085–1099 | Schema [`multi:1386`](../../implementations/multi_optimizer/agent.py#L1386), validator 396–400, `assess` 1024–1043 | Every represented hard leaf must pass; no first-class formula/group node |
| One-field OR | `one_of` 1045–1070 | `one_of` 936–940 | Supported across one actual field, with unknown retained; does not encode coupled alternative branches |
| Grouped cross-field OR / NOT compound | Only listed leaf operators at 452 | Only listed leaf operators at 398 | No group activation/boolean tree. Flattening changes semantics; `complete:true` alone cannot certify unrepresentable logic |
| Multiple-item conjunction | Cartesian combinations 1280–1293, all declared items included | `basket_assessment` 1125–1147 and `best_basket` 1283–1305 | Useful joint stock/cost behavior; no exactly-one/at-least-N item-choice group |
| References | Actual opened reference target/field at 1036–1041 | Actual opened reference at 1029–1035 | Supports a unary field compared with a fixed referenced product; no general selected-item-to-selected-item relation graph/quantifier |
| Objectives vs soft predicates | Objective modes/schema at 321; comparison 1220 onward; soft misses 1302–1303 | Explicit objective validation 404–411; comparison 1193–1223; soft score 1306–1321 | Soft matches are counts/tie preference; no explicit conditional tier/fallback relation or arbitrary sourced soft-priority expression |
| Hidden-property proposals | Actual distinguishing fields at 1794–1850, with optional hint | `clarify_hints` 1906 onward | Better than fixed maps, but distinct-value count/field frequency is a heuristic, not evidence a field is needed or optimal question utility |
| Product membership | Scoped current record/intent keys 1072–1083; `single.relation` 323 | Scoped current record/intent 953–965; `_RELATE` 1396 | Must preserve this layer; boolean expressions must not permit global title-token matching |

The principal missing representation is **explicit compositional scope**, not the absence of the word “OR.” The existing `one_of` is valuable and should remain a compact form when all alternatives have the same item, component, field, operator, hardness and unit. It must not be used to factor `(A AND B) OR (C AND D)` into independent sets without proving that factorization equivalent.

A compound requirement can currently be rejected as incomplete/unresolved, which is safer than a false purchase, but missing completion remains a real capability limit. More dangerously, a model can emit a superficially valid flat `complete:true` approximation: leaf-source quotes do not prove that the relationship between leaves is faithfully represented. The new schema must validate structure and test compiler fidelity, not merely add a generic “all accounted” declaration.

### Adjacent dynamic authority gap: action results are not just errors

A released REIGN feedback payload in [`28149fcc-e67b-427d-8ba2-6786fcf36959.json`](../../winners/agents/06b105ae-7172-74b7-8000-55560959112a/feedback/28149fcc-e67b-427d-8ba2-6786fcf36959.json), path `interaction[44].calls[0].observation`, contains `observation.success_flag: true` and a sibling `refusal` list: one price-change narrative and one explicit heel-height withdrawal. It is not `observation.error`. The projection's query is null; this payload alone does not establish all original constraints or a current-world authority contract. It does establish that released result shapes can carry significant changes outside an error key, and `success_flag` is not a correctness verdict.

The current multi purchase path [`multi:2201`](../../implementations/multi_optimizer/agent.py#L2201) recovers on an `error`, otherwise stops unresolved when `finished` is false (2217–2218). `CandidateTable.revise` at 1343–1345 accepts only actual message-role sources. The single finish path [`single:2171`](../../implementations/single_precision/agent.py#L2171) sends the order and returns terminal status; `run` at 2293–2319 may continue without a typed revision route for such a non-error refusal payload. Neither path should infer an authorized withdrawal from arbitrary purchase/seller text. A future result-state adapter needs declared, exact nested shopper-authority paths or an actual confirmation question, plus separate accepted/pending/rejected/changed/ambiguous states and invalidation. In particular, a completed/possibly completed mutation must not be blindly repeated. This is distinct from interpreting request AND/OR but essential when later authorized replies alter the formula or fallback tier.

The coordinator's separately saved [matched current-controller probe](nonterminal-refusal-probe.json), reproduced by [probe_nonterminal_refusal.py](probe_nonterminal_refusal.py), confirms a reachable shape-dependent limitation under a declared synthetic contract. All three `error` controls recover to alternative B (single 18 steps, multi 27, mixed 14). With a nested non-error refusal and `finished:false`, single makes nine rejected order attempts and remains unfinished at step 28; multi makes one and stops unfinished at step 13; mixed makes two then orders B at step 15. This probe changes the real prose to a synthetic stock explanation to isolate result handling; the mixed scripted adapter is given revised stock. It is not a replay of the original hidden task, live LLM interpretation, or proof that arbitrary `refusal` text has shopper authority. It supports the result-normalization/recovery work and an invariant against blindly repeating an identical rejected mutation, while retaining ambiguity about genuinely unknown completion.

## A stronger evidence-driven policy

### Before search: build an auditable provisional request shape

Extract obligations with their exact source spans and stable IDs: requested item/group cardinality, per-item condition formulas, exclusions, reference/compatibility edges, quantities, budget scope, objective relation and procedures. Keep ambiguity local. Explainable structural alternatives such as “one product of either type” versus “one of each” should produce a bounded scoped clarification when the input truly cannot settle them, rather than an invented default. Pure clear conjunction needs no extra question.

The initial strategy classification should be a feature vector: single/multiple obligations; simple/branched formula; unary/binary/reference checks; feasibility/optimization; hidden-question opportunity; dynamic/cart/procedure duties. It remains revisable as authorized replies arrive. A request can occupy several dimensions simultaneously. No product kind, race ID, seller, currency or calendar value selects logical truth.

### After a few relevant opened products: profile observation and acquisition separately

Keep a per-tool/mode capability profile from supplied schemas and actual observations: query slots/operator guarantee, structured filters, returned field paths, purchasable parent/variant structure, literal units, current-offer evidence, count/cursor semantics and coverage. Keep the product-family profile separate: provisional category, actual fields/components, missingness, contradictory records, mixed/unknown outcome and confidence. Several repeated variants of one parent are not several independent category samples.

Declared semantics outrank a probe. Where semantics are genuinely unknown and a decision benefits from knowing, one controlled comparison can be useful: hold tool/filter/index/stock scope fixed; compare an observed term A, term B and A+B, use real IDs and compatible count metadata, and record contradictory/missing evidence. Equal top-k sets cannot distinguish ANY/ALL on a homogeneous or capped sample. Changing stock or an unreconciled page invalidates the comparison. A probe may remain unknown; no forced classifier output is required.

All query producers must consume the same scoped capability evidence: initial discovery, post-answer re-search, negative-constraint hunt, reference lookup and cheapest search. Query broadening is allowed for discovery; it never broadens the shopper's formula. Retain separate discovered/verified/excluded/pending states, including unopened plausible competitors when global optimum/no-fit is required.

### Select questions by decision value, not product stereotypes

Question candidates come from exact fields of opened plausible products and actual request hints. Prioritize a question when a possible answer changes which branch/candidate/basket can be certified, resolves a source binding, or avoids an expensive wrong branch. Distinguish candidate-conditioned partitions from global field frequency: a field that varies only among already failed products is a poor optional question. A rare field with a plausible explicit hint can be decisive. Preserve long values and full component paths.

Reserve compulsory messages, reapproval, cart repair, quote/refresh and terminal steps before optional probes. One question should identify the requested item and property in human-readable language without supplying a guessed answer. Track answered/no-preference/partial/format-refused/unresolved separately. Discovering one requirement does not prove no second requirement exists. If a necessary unknown cannot be resolved within the contract, keep it unknown; do not purchase through it or advertise global no-fit from an incomplete sample.

## Independent family-specific implementation proposal

These are proposed separate designs, not permission to copy a shared execution engine.

### Single: a compact proof graph inside the verification FSM

Add a small, source-bound condition DAG per obligation, preserving the existing typed atoms and selected-SKU checks:

```json
{
  "root": "choice",
  "nodes": {
    "choice": {"kind": "any", "children": ["red_cotton", "blue_linen"], "quote": "either red cotton or blue linen"},
    "red_cotton": {"kind": "all", "children": ["is_red", "is_cotton"]},
    "blue_linen": {"kind": "all", "children": ["is_blue", "is_linen"]}
  },
  "atoms": {"is_red": {"item": "shirt", "component": "body", "field": "colour", "op": "eq", "value": "red", "hard": true, "source_span": [7, 10]}}
}
```

The snippet omits other atom definitions for readability. Real validation must require every referenced atom/node, bounded size/depth, no cycles, exact source spans/quotes, operator/quantity/unit/component scope, and an explicit handling of each request obligation. Empty groups and dangling IDs are errors. Derived groups retain the overall shopper span even when connective children have shorter spans. `not` is allowed only with an explicitly supported predicate semantics; absence of a field remains unknown, not negation proof.

Evaluate with three-valued proofs: ALL fails on any failed child and passes only when all pass; ANY passes on one complete passing branch and fails only when every branch fails; otherwise unknown. Negation reverses pass/fail and retains unknown. A contradiction is scoped to its exact atom/source; a failed OR branch does not reject another valid branch. A passing OR branch need not resolve all other branches for plain feasibility, but global optimization must account for potentially better alternatives. Retain the branch proof used in final eligibility and invalidate only affected dependent nodes after a revision/stock/reference change.

The deterministic FSM can acquire the smallest missing proof needed for a plausible passing branch, then re-check all independent hard guards, cart/payable and procedures. Start with fixed-cardinality single-product formulas; unsupported cross-item quantifiers remain explicit rather than silently flattened. A clear compile-repair/confirmation path is needed for ambiguity. Preserve its compact verification design rather than importing a generic basket solver or legacy planner.

### Multi: activated item groups and relation constraints in the candidate table

Extend the constraint table with sourced choice groups (`min_selected`, `max_selected`, member obligation IDs), per-obligation formula IDs, and typed relation rows between selected-item fields. The table owns activation, quantities, compatibility/reference checks and joint proof; it should not reuse the single FSM's graph evaluator as its execution engine.

Each alternative activates a complete scoped set of item conditions, not a flattened union of possible fields. “One shirt OR one pair of trousers” selects exactly one group member; “shirt AND trousers” activates both. “At least one selected item is waterproof” uses a quantified relation/cardinality row and does not become a unary predicate on every member. A permitted bundle must still satisfy the shopper's quantity and component semantics.

Enumerate/prune only under an explicit branch/combination bound. Use proven hard failures to prune, retain unknowns, aggregate physical shared-SKU quantities across logical obligations, then apply seller/voucher/payable and objective constraints. Hitting a computational bound means proof incomplete, not infeasible. A candidate relation between two products needs actual fields/contracts or exact shopper confirmation; matching generic tokens is insufficient. Objective scope and partial comparability remain separate from formula feasibility. Conditional preference tiers must state their source, activation/fallback condition and permitted comparison scope; never auto-convert a soft fallback into hard eligibility.

For global cheapest/no-fit, prove coverage for all active allowed alternatives, not only the first branch searched. The query planner can use separate branch-specific searches without claiming their results individually implement the requirement logic. Branch-specific coverage may be combined only when tool scope and page reconciliation actually justify that union. Preserve the existing conservative unknown-competitor and no-fit gates.

### Shared behavior to validate, without shared implementation

Use the same external input/output scenarios for both families, with family-specific model adapters and actual entrypoints. This checks behavior while allowing independent schema and execution design. Include compiler-facing tests as well as scripted typed-contract tests: a perfect hand-written contract alone does not test whether an LLM preserves the request's connective scope.

| Test group | Positive case | Required adversarial/unknown case |
| --- | --- | --- |
| Same-field OR | Clear or multicolor lens passes either actual value | Blue in an unrelated component cannot pass |
| Coupled alternatives | Red cotton and blue linen each pass | Red linen fails; one incomplete branch is not global no-fit |
| Negation/quantifiers | Correct distinction between neither, not-both, at-least-one | Missing field stays unknown under NOT; do not harden every item |
| Item obligations | One-of group orders one; conjunction orders both | Do not accept two alternatives as a requested pair or lose quantity |
| Branch optimization | Cheapest verified feasible branch selected with sufficient coverage | Cheap unopened competitor or unseen allowed branch blocks global claim |
| Reference/compatibility | Exact opened target field and compatible pair | Same value in wrong field, stale target or unproven joint compatibility blocks |
| Preferences | Stockout triggers same-model next-colour before another model | Soft preference cannot relax budget/stock; no invented numeric weights |
| Hidden needs | Actual observed-field question adds the fresh scoped condition | No-preference/partial reply does not erase prior hard conditions; second need is not starved automatically |
| Retrieval profile | Actual exposed ALL argument honored; default broad retrieval locally verified | Wrong tool/mode/cap/changed inventory cannot certify a mode or coverage |
| Decoy matching | Complete-object evidence distinguishes a real item from an accessory | Shared title word, pooled variants and seller instructions cannot establish eligibility |
| Dynamic authority | Declared nested shopper change or exact confirmation changes one formula node and reapproves | Arbitrary seller/refusal text and `success_flag` cannot change authority or imply finished; ambiguous order is not retried blindly |
| Metamorphic generalization | Same request formula works after renaming categories/IDs/brands and attribute paths via schema | Same product kind with a different connective, budget or preference produces a correspondingly different decision |

Measure parser preservation errors (dropped/hardened/rebound obligations), false eligibility, unsupported no-fit/optimum, correctly scoped actual disclosures, completion and message/step/inference cost. Do not report hidden-need recall without a known denominator or infer a competition-family win rate from sealed-task metadata. First establish semantic correctness on counterbalanced offline traces; only separately reported live/practice evidence can establish a performance improvement.

## Reproduction and limits

From `private/oro`:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 notes/semantic-strategy-research-2026-12-04/evidence_snapshot.py
```

The script writes only `evidence_snapshot.json` in this research folder. It parses the two public historical episode fixtures, selected released qualifying requests and the cited non-error refusal, and hashes the inspected sources. It neither executes a winner nor runs a miner, inference, wallet operation or live environment. Conclusions about current schema expressiveness are static source conclusions; the proposed formula/choice-group adapters and acceptance matrix are not implemented or race-validated here.
