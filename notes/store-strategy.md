# Store-aware miner implementation

This document describes the earlier `agent.py` regression baseline. Current
submission candidates and their runtime-derived labels are documented in
[strategy-families-ko.md](strategy-families-ko.md). The fixed domain names,
routes and `ORO_*` runtime configuration described below are historical and
are not bundled into those candidates.

Implemented in `../agent.py`, with offline regressions in `../tests/test_agent.py`. This is independently written private miner code. The downloaded winner is a research input and is never imported or executed by this implementation or its tests.

## Research basis and deliberate changes

The December 3 research snapshot of REIGN (`../winners/agents/06b105ae-7172-74b7-8000-55560959112a/agent.py`) already opens candidates early and supplies per-item attribute-key counts to its interviewer. See `umber_opening` around line 8457, `amber_table_key` around 2958 and `willow_plan` around 5060. Its `w30_world` around 2326 and `w30_after_search` around 2643 adapt search behavior using observed query/result relationships. These are useful principles: read actual products, learn which properties are common, and adapt search instead of assuming every shop behaves alike.

The same winner has brittle shortcuts that this implementation avoids:

| Winner behavior | Consequence | Private implementation |
| --- | --- | --- |
| `birch_key_cat` around 2914 ranks short string columns using enum overlap and low cardinality | A constant currency, vendor or availability column can be mistaken for category | Recognize semantic category keys only; otherwise preserve `<category unobserved>`. No category is inferred from low cardinality or IDs. |
| Implicit product-type reasoning without an explicit revisable store-domain profile | Common questions can transfer poorly between store types or categories | Build a product-evidence profile with domain, heterogeneous-catalog detection, category-local attribute prevalence and explicit uncertainty. |
| Shape parser around 7955 caches failure before parsing succeeds and needs at least two rows | First failure or sparse results can permanently disable shape learning | Re-examine every observation; a single opened product can supply evidence, while confidence stays low for a sparse sample. |
| Some prompts assume all search terms must match despite learned ANY-word behavior | Search guidance can contradict observed store behavior | A single current profile supplies the search guidance each turn; conflicting evidence returns semantics to unknown. |
| Global first-learned field names and stale derived assumptions | Changes across categories or responses can inherit the wrong interpretation | Store current per-product evidence, recompute group prevalence, replace stale opened attributes and request a bounded review when new domains or changed shapes appear. |

The separate winner audit contains the detailed weaknesses and line references. This note describes the implemented replacement and its limits, rather than claiming a benchmark improvement.

## Initial review and confidence

The default initial target is four distinct fully opened products. `ORO_PROFILE_SAMPLES` configures three through five. Search summaries and the opening display supply candidate IDs but do not count as complete reads. A supplied single-product attribute/page tool or comparison tool provides the full-read evidence; the miner never invents an endpoint or argument shape to obtain it.

The review is budget-aware. It reserves at least three environment steps, or 35% of the episode budget if greater, and allows one initial search when calculating the sample target. A short episode can therefore review fewer than three products or skip optional profiling entirely. All supplied tools remain available during profiling so a useful question, required approval, policy read or other arbitrary process duty can happen at its required stage. The initial sampling priority is model guidance rather than a hard tool filter: a lexical parser cannot reliably recognize every user-mandated process or tool name.

The profiling phase is bounded by both step reserve and a maximum number of exploratory calls. If the schema descriptions do not identify a trustworthy full-record read tool, the model receives an uncertainty instruction; it is not forced into invented calls or a search loop. An explicit attribute-bearing record is required to count a full read. Attribute-entry, seller and variant objects are excluded from distinct product samples; related summary rows do not inflate the sample. Full comparisons of independent attribute-bearing records can sample several products in one step.

Domain classification uses product title nouns and specialized attribute keys. Category labels supply only a small supporting signal and cannot establish a domain alone. IDs, shop names, vendor, currency, price and stock are excluded from domain scoring. Supported broad domains are apparel, electronics, home, food, tools, beauty, outdoor/sport, automotive, books/media and toys/hobby. Unsupported or tied evidence remains unknown. These domains route investigation; they are never acceptance filters or new shopper requirements.

Three opened products are needed before the profile declares a dominant catalog type. Small samples remain low or moderate confidence. Multiple observed domains can produce a mixed catalog. For mixed shops, questions and searches remain specific to the requested item's category, rather than inheriting the majority shop's schema or assumptions.

## How the strategy changes

- **Questions:** count each actual attribute key once per opened product, separately for every observed category. Common keys become question candidates only with at least three category samples and at least 50% coverage. Rare and sparse keys stay uncertain. Attribute prevalence never implies the shopper wants a particular value. Explicit shopper hints and decision relevance take priority over a mechanical frequency ranking.
- **Apparel:** inspect the actual variant's size, fit, fabric and color. A list of variants offered by a seller is not proof of the selected listing's variant.
- **Electronics:** prioritize exact model/connector compatibility, component versus main-device identity, capacities and units. A matching brand alone does not prove compatibility. Computer memory and other components can classify through their specialized attribute keys even when their titles omit “computer.”
- **Home:** inspect the requested component's dimensions and materials and distinguish in-use measurements from packaging. Food, tools, automotive and the other domains receive similarly concrete evidence priorities in `_DOMAIN_ROUTES`.
- **Search:** compare useful observed queries with the same tool and fixed filters. A strict subset/superset relationship between complete result sets can support ANY-word or ALL-word matching. Count-only relationships are tentative until additional corroboration. Equal counts, different filters, later pages and conflicting directions do not establish semantics. Observed ANY-word behavior steers toward one rare term; observed ALL-word behavior steers toward short combinations of useful values. Unknown behavior uses short searches and exact observed filters without pretending coverage is complete.
- **Optimization:** an explicit cheapest/lowest-price objective triggers pagination and cheaper-candidate coverage instructions. A good sampled candidate remains provisional. The model can use a price cap only when the supplied schema provides one.
- **Evidence and process:** opened attributes, reference-product chains, quantities, stock, price, budget, approvals, required reads and cart changes remain separate concerns. Every action sees the preceding environment result. The sample never substitutes for candidate-specific suitability or for completing required process duties.

New opened observations replace stale evidence for that product. Search rows cannot overwrite an already opened record. If a previously complete detail view loses its attribute block, the record's old attributes remain historical evidence but are marked stale and excluded from current domain, prevalence and sampling confidence; the changed title/category is retained and a review is requested. A newly observed domain after the baseline or a substantial change in an opened record's attribute keys requests up to two additional review samples when the remaining budget allows. The agent updates its guidance immediately and does not restart the session or keep a failed parser permanently disabled.

## Environment and runtime contract

The entry point is the official synchronous `agent_main(problem_data)` interface. It uses `src.agent.proxy_client.ProxyClient`, `environment.binding`, `environment.policy_view.tools`, monotonically increasing steps starting at one, and `/environment/call` as in the public reference agent. Only supplied tool names are eligible. Arguments must parse to an object and satisfy the supported JSON Schema constraints before an environment step is spent. The local validator supports types, required/properties/additionalProperties, enums/const, local references, composition/conditionals, array and string constraints and numeric bounds. Unknown annotation/extension keywords are ignored; non-local references are rejected locally.

Only the first model tool call is executed, even if a model returns a batch. Later actions must wait for the preceding result. Invalid model actions receive at most two local correction opportunities; three consecutive invalid actions fail without an environment call. The agent stops immediately on `finished=true` and never exceeds `max_steps`. An absent or ambiguous environment response is not replayed because the action may already have changed the cart or consumed its step.

The official proxy's `max_retries=1` means one total attempt. This setting applies to inference and environment calls, preventing hidden transport retries of environment mutations. The local monotonic budget defaults to 270 seconds, below the public sandbox's 300-second default, and is configurable through `ORO_WALL_BUDGET_SECONDS` with a 285-second cap. Inference timeouts are at most 45 seconds and environment timeouts at most 20 seconds, reduced to the available local time. No new inference starts with ten seconds or less remaining; optional profiling stops with a minute remaining. The local deadline is soft: the proxy exposes Requests inactivity timeouts rather than a hard process deadline, so the validator's sandbox remains the final wall-clock boundary. A deadline or step-budget exit may return an unfinished dialogue; the code never claims a successful checkout in that situation.

`SANDBOX_MODEL` and `INFERENCE_PROVIDER` preserve the public agent's model-selection conventions. No credentials, external service endpoints, winner imports or paid-inference calls are added by the tests.

Requests retain the full transcript rather than summarize or clip potentially decisive requirements and product evidence. Three explicit guards bound further inference: `ORO_MAX_REQUEST_BYTES` defaults to 262,144 bytes for the complete serialized request (configurable from 32,768 to 1,048,576); `ORO_MAX_INFERENCE_CALLS` defaults to 80 per episode (configurable from 1 to 160); and `ORO_MAX_COMPLETION_TOKENS` defaults to 2,048 (configurable from 256 to 4,096). Exhausting a request/call guard raises a clear error before the next inference request. These are size/call/token limits, not a measured dollar budget. There is no transcript compaction, deterministic checkout fallback or model-provider fallback in this baseline. A long episode may therefore fail explicitly rather than finish; evaluation should measure how often these limits are reached before adding a reliable evidence ledger/compaction policy.

## Validation and current limits

Validation on December 3, 2026:

```text
PYTHONPATH=/tmp/oro-private-test-deps python -m pytest -q private/oro/tests/test_agent.py
37 passed
python -m py_compile private/oro/agent.py private/oro/tests/test_agent.py
```

The test dependency directory is a temporary installation of `pytest` and `requests`, not part of the miner or an external inference service. Tests mock every proxy call. They cover heterogeneous shops; misleading category/store metadata; unknown and sparse samples; duplicate products; replacement and staleness of changed evidence; semantic search uncertainty and contradiction; conflicting nested result counts; unfamiliar tool names; schema violations, exact numeric divisibility and JSON numeric equality; initial review and step reserves; arbitrary process sequencing and shopper questions during review; attribute/variant/related-row sample inflation; wrapped records without their own IDs; summary-versus-full comparisons; one action per step; finish/step/deadline/context/call guards; and non-replay of ambiguous environment responses. Three minimal product extracts from the winner's released race-42 feedback exercise its `facts`, `shelf`, `id` and `title` observation shape without executing its code.

No live paid evaluation or comparative scoring has been run. This is a tested implementation of the requested profiling architecture, not evidence that it outperforms REIGN. Product extraction is deliberately conservative and uses semantic field aliases; unfamiliar record encodings can leave the local profile unknown while the model still receives the complete raw observations. For example, the released `num_hits_number`/`continue_with` search fields remain unrecognized locally, so the code does not falsely assert total coverage or search semantics. The model must still reason correctly about such raw fields and the supplied tool schema. Before submission, evaluate on a representative authorized environment pack, including early process duties, mixed shops, hidden preferences, reference chains, stock changes and cheapest-item objectives.
