# Historical winner case studies

These are manual static reviews of exact downloaded submissions. They explain effective code paths, not just the presence of keywords or functions. The scenarios below are conditional counterexamples constructed from those paths; they are **not claims of observed hidden-race failures**. Competitor code was neither imported nor executed. The source hash in each `manual-findings.json` binds the review to its archived bytes.

| Winner | Public result | Reviewed source and supplement | Main capabilities reviewed |
| --- | --- | --- | --- |
| Key v1 | Suite 3, race 1, raw score 0.5500 | [source](../agents/069de7e9-5022-7c49-8000-01324237f12d/agent.py), [manual findings](../agents/069de7e9-5022-7c49-8000-01324237f12d/manual-findings.json) | Legacy Product verification, Shop discovery, emergency recommendations |
| share v1 | Suite 3, race 2, raw score 0.5330 | [source](../agents/069de80c-b656-7fad-8000-6a4972751f6b/agent.py), [manual findings](../agents/069de80c-b656-7fad-8000-6a4972751f6b/manual-findings.json) | Legacy Shop joining and Voucher feasibility |
| giyu v1 | Suite 142, race 1, raw score 0.6807 | [source](../agents/06aaad47-43f6-7bc0-8000-f1d3c5659719/agent.py), [manual findings](../agents/06aaad47-43f6-7bc0-8000-f1d3c5659719/manual-findings.json) | Dynamic tools, recovery, clarification, evidence |
| cartwright v1 | Suite 142, race 2, raw score 0.7285 | [source](../agents/06aa9788-055e-7f2a-8000-4f790eec8886/agent.py), [manual findings](../agents/06aa9788-055e-7f2a-8000-4f790eec8886/manual-findings.json) | Budget tracking, requested justification, timeout fallback |
| K.YOUTUBE v2 | Suite 146, race 1, raw score 0.2850 | [source](../agents/06abf83a-e4b3-76e0-8000-cd9c842d9dbf/agent.py), [manual findings](../agents/06abf83a-e4b3-76e0-8000-cd9c842d9dbf/manual-findings.json) | TF8 composed requirements, model verification, checkout |

Four earlier leaderboard champions also have manual supplements: [base v4](../agents/069c5ae8-2509-70dd-8000-cd0cc017cf0c/manual-findings.json), [shop v1](../agents/069c63fe-0385-7d36-8000-d9243127403c/manual-findings.json), [first v1](../agents/069cd647-e051-7a2e-8000-6fba7f394157/manual-findings.json), and [sharp v2](../agents/069cfb8f-e41a-7719-8000-e90eaa1611e4/manual-findings.json). They predate race records and are identified as top-history champions, not assigned invented race victories. Their twelve additional findings cover actual voucher arithmetic omissions, incomplete and cross-seller shop fallbacks, dropped service/price filters, misleading match checks, and discovery cutoffs.

These agents won complete shopping competitions, not separate Product-only or Voucher-only tournaments. The capability column identifies the reviewed path inside each winning implementation. The scores are historical raw race scores and must not be compared directly across the different scoring contracts.

## Key: retrieval success becomes apparent eligibility

Key's structure is efficient: parse the request, choose Product/Shop/Voucher strategy, seed discovery, then let a model recommend through the legacy toolkit. Its custom verification and same-shop tools can reduce model work. Three implementation choices weaken the guarantees those tools appear to provide.

**An explicit attribute conflict can become a successful match.** `check_product_match` gathers every attribute value, all SKU options, and descriptions into a shared text pool at lines 188–196. It first checks the requested attribute, but after a failed match it searches that shared pool at lines 202–207. If the requirement is `color=blue`, the listing explicitly says `color=black`, and an unrelated model name contains “blue,” the function can report `matched: true`. It can also combine facts across variants. A stronger checker must retain the field, selected SKU, and source observation for each value; an explicit contradiction should end that constraint check.

**Broader discovery silently removes firm requirements.** `_find_product_rows_for_same_shop_spec` retries without service filters at line 247; shortened queries at line 257 no longer carry the price filter. The partial-shop completion in `find_products_in_same_shop._attempt` also omits the service argument at line 324. The join then chooses by title overlap and returns `found: true` once it has enough rows at line 329. For example, a requested COD-eligible item can disappear in the constrained search, reappear in the service-free retry, and be returned as a successful same-shop solution. Query relaxation is useful for discovering candidates, but original requirements must be independently rechecked before accepting the join.

**Emergency completion recommends discovery results as though they form a basket.** `_note_pids` at line 660 accumulates search IDs. `_finalise` at line 960 uses the first one for Product tasks, or joins every seen ID for Shop/Voucher tasks if the model never recommended. With two searches returning ten alternatives each, a timeout can produce twenty IDs from incompatible sellers rather than one item per requested requirement. The improvement is a separate verified-selection object with item-to-requirement bindings, seller identity, and voucher-adjusted totals; finalization must use only that object.

## share: better voucher discovery still loses constraints

share adds title-overlap shop ranking and voucher-aware price expansion. That is a useful advance over applying a raw budget filter before discount, but three details remain significant.

**Fractional voucher headroom is truncated.** `_max_total_price` computes the raw affordable total, but `_run_first_action` converts its bounds to `int` at lines 961–965. With a budget of 100, a fixed discount of 5.75 and a threshold of 100, an item at 105.50 is valid at a final cost of 99.75. The generated search range `100-105` excludes it. A later model search might recover it; the initial search itself is incomplete. Keep money in exact minor units or decimal values and construct bounds that preserve every feasible price.

**The same-shop tool solves a lexical selection problem before a basket problem.** `_shop_total_score` at line 210 and the nested `_rank_key` at line 298 rank sellers by title tokens. `_resolve` at line 307 returns one highest-overlap item per requirement from the first successful seller. It does not choose the combination that fits the voucher-adjusted budget. If each of two requested items has fully compliant alternatives costing 100 and 120, but the 120 titles have more matching words, the tool can expose only a 240 basket. A 20 discount leaves 220, while the 100+100 basket would cost 180 and fit a 200 budget. Retain several verified options per item and seller, then evaluate the small combination space using the actual voucher rules.

**Basket-level widening overwrites item-level price requirements.** `_run_first_action` replaces each copied spec's price with the voucher search range at lines 970–975; the platform branch prioritizes the same widened range at lines 989–994. A basket voucher permitting total spend up to 200 does not cancel a shopper's explicit requirement that one item cost at most 50. The widened search can nevertheless admit a 90 alternative. Preserve item limits and basket arithmetic separately, intersecting bounds rather than overwriting them.

Both legacy examples show why store profiling should affect search and candidate expansion while constraint verification remains independent. A shop with sparse titles or inconsistent service metadata particularly exposes the weakness of equating search relevance with compliance.

## giyu: useful guards weaken after the first rejection

giyu sends runtime tool schemas to the model, groups read-only work, separates state-changing actions, and checks cart changes before ordering. Its code also inserts warnings intended to prevent known mistakes. Several warnings are limited by retry counters rather than permanent eligibility conditions.

**Known stock failure is blocked only once per variant.** `_Episode.run` at lines 667–677 holds an order when `stock[target] is False` only if the target has not already entered `stock_holds`. The first rejection adds it; the next identical request can pass while stock is still false. A model repeating its failed decision can therefore bypass the wrapper's stock protection. An invariant should require a newer positive stock observation on every order attempt, instead of treating a previous warning as permission.

**Evidence matching is not a typed fact check.** `_unsupported_claims` at lines 533–558 checks whether a claim's value appears as a substring in accumulated product evidence. A value may belong to another field, another SKU, or an earlier stock state. A generic `true`, for example, is insufficient support for the final variant's current stock. Index facts by semantic field, product, SKU and sequence; replace superseded live-state facts and require the claim to match that precise record.

**A useful clarification can be withheld.** After a prior search or view, `_Episode.run` at lines 650–666 suppresses the first `message` when the shopper has no open question. The rule cannot distinguish a progress report from the agent's own essential question. If inspection reveals that the requested part's compatibility is still unknown, the first clarification is withheld and must be repeated. Message policy should follow unresolved information and actual question limits, allowing useful clarification immediately.

## cartwright: normal and fallback paths have different guarantees

cartwright combines a model loop with context trimming, event tracking, live-stock memory and deadline-driven checkout. The most direct defect is an initialization overwrite.

**The original budget is parsed and then discarded.** `Agent.__init__` sets `budget_cap` from the shopper's query at line 250, then assigns `None` at line 266. `_fallback_candidates` at line 515 permits any price when that value is `None`. With initial budget 100, an uncorrected 120 cart item, no later budget message, and a fallback deadline, the price check admits 120. Preserve the initial typed budget and update it only on an explicit shopper revision.

**Tool optionality overrides the shopper's requested explanation.** `_order_args` at lines 463–470 removes the complete `justification` argument if it is absent from the tool schema's `required` list. A schema can make an argument optional while a particular shopper requests it. Even a model's correct prepared explanation is dropped when `_act` applies this transformation. Explanation obligations should combine the request and schema; optional valid arguments should remain when needed by the task.

**Fallback bypasses event-aware verification.** The ordinary path in `run` sends model orders through `_needs_recheck` at line 584. The earlier deadline path at lines 575–578 invokes `_fallback_order`, which sends directly through `_act`. After a market event, it can attempt checkout without the normal fresh inspection; candidates with unknown stock or price can also pass the fallback candidate test. All terminal paths should share one validation gate, with steps reserved for rechecking and the final action.

These mechanisms matter even if a model usually behaves well: fallback is precisely the point where model context, time, or budget may already be degraded.

## K.YOUTUBE: verification reports do not enforce rejection

K.YOUTUBE separates requirement extraction, store state, scouting, evidence reading, judging, and checkout. It explicitly looks for missing shopper requirements and reacts to changed conditions, fitting the TF8 composed phase. Its principal weakness is allowing recovery paths to override verification results.

**A detected contradiction can still be selected.** `Judge.verify` returns both a candidate key and a problem description for an unsupported quote or SKU mismatch at lines 1635–1642. `Judge.decide` at lines 1662–1669 retries only when time allows; if there is a second answer, it discards the second problem value. A 2 L request with a 1 L selected SKU can therefore remain the selected key after a repeated model error or a late verification. Deterministic contradictions should remove eligibility; another model attempt can propose a different choice but must pass the same checks.

**No-fit can turn into an arbitrary first purchase.** `Reader.candidates` at lines 1529–1550 filters live stock, budget and shortlist, while numeric evidence changes ordering rather than enforcing all requirements. If `Judge.choose` exhausts its bounded research with no winner, lines 1710–1711 call `fallback_key`, which returns the first candidate on the requested shelf. If every in-stock listing has the wrong required capacity, an explicit `none_fit` model answer does not prevent that purchase. Keep discovery candidates separate from proven feasible choices, preserve an explicit no-fit outcome, and follow the world's supported terminal procedure.

**Exception recovery weakens checkout further.** `Checkout.bare_order` at lines 1805–1813 appends every cart item after the orderable ones, then submits only product ID and SKU. The `agent_main` exception handler invokes this route at line 1954 if normal closing fails. If the only cart item has sold out, the last-resort path can retry it and omit requested explanation evidence. Exception handling should retain known constraints and procedural obligations through the same validated terminal routine.

## Lessons for the private miner

1. Infer store structure from observed products and advertised tools; use the profile to choose queries, inspection depth, normalization and comparison methods.
2. Keep hard requirements, soft preferences, current facts, evidence provenance and candidate relevance as separate state. A search result or lexical score never establishes eligibility by itself.
3. Use a single terminal-action gate for ordinary, timeout and exception paths. It must enforce current constraints, stock, price units, shopper revisions and required procedures every time.
4. Treat model judgments as proposals. A deterministic contradiction, unresolved hard requirement or no-fit conclusion must survive retries and deadlines.
5. Evaluate these failure mechanisms with independent fixtures before estimating real-world frequency. These static reviews establish the code paths; released trajectory evidence or controlled tests are needed for measured failure rates.
