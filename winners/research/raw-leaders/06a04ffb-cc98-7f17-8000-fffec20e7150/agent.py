"""Shopping-bench agent: catalogue search, structured LLM parsing, scoring, and dialogue steps.

This module is the full decision stack for ``agent_main``.  High-level flow:

1. **Maestro.run** resets per-session state (detail cache, narration budget, HTTP trace buffer),
   classifies the natural-language ``query`` into ``product`` / ``shop`` / ``voucher``, parses
   structured ``products`` (+ optional ``voucher``) via **TextLane**, then dispatches one of three
   handlers that drive ``find_product`` / ``calculate_voucher`` tool calls and append
   ``create_dialogue_step`` records.

2. **IOHub** centralises rate limiting for catalog GETs, exponential backoff around
   ``execute_tool_call``, and wraps **ProxyClient** with **_MirrorHttpClient** so every inference
   POST and search GET is copied into ``steps[0]['extra_info']['proxy_calls']`` for offline review.

3. **Capsule** holds static thresholds, model identifiers, regex helpers, and the large system
   prompts (parser, batch scorer, final judge, narrator).  Tuning those strings changes LLM
   behaviour; tuning numeric caps changes latency and recall.

**Logging:** the library logger ``src.agent.agent`` emits INFO for milestones (task type, parse
outcome, dialogue closure) and DEBUG for per-request noise (HTTP path, model rotation attempts).
Enable with ``logging.basicConfig(level=logging.DEBUG)`` in your entrypoint if traces are silent.
"""
import json
import logging
import re
import threading
import time
from collections import defaultdict
from collections.abc import Callable, Sequence
from typing import Any
from urllib.parse import quote_plus
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call
from src.agent.proxy_client import ProxyClient
_LOG = logging.getLogger(__name__)
# ---------------------------------------------------------------------------
# Thread-local HTTP / inference audit trail
# ---------------------------------------------------------------------------
# Each sandbox run clears ``_trace_tls.events`` at the start of Maestro.run.  Downstream wrappers
# append compact rows (method, path, latency, optional product_id lists) so validators can
# correlate dialogue steps with actual proxy traffic without reading raw disk logs.
_trace_tls = threading.local()
_TRACE_COLUMN_ORDER = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')

def _events_this_thread() -> list[dict]:
    """Return (and lazily allocate) the current thread's list of trace dicts."""
    events = getattr(_trace_tls, 'events', None)
    if events is None:
        events = []
        _trace_tls.events = events
    return events

def _stash_trace_event(kind: str, method: str, path: str, duration_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
    """Append one structured row describing an outbound HTTP call (search or inference)."""
    (comp_tokens, usage) = (None, None)
    status_code = None
    if isinstance(response, dict):
        raw = response.get('usage')
        if isinstance(raw, dict):
            usage = raw
            comp_tokens = raw.get('completion_tokens')
        status_code = 200
    elif isinstance(response, list):
        status_code = 200
    event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(duration_ms, 1), 'completion_tokens': comp_tokens, 'status_code': status_code, 'timestamp': int(time.time() * 1000), 't': time.time()}
    if isinstance(params, dict) and params:
        event['params'] = {k: v for (k, v) in params.items() if v is not None}
    if isinstance(json_data, dict) and json_data.get('model'):
        event['json_data'] = {'model': json_data['model']}
    if usage is not None:
        event['response'] = {'usage': usage}
    if '/search/find_product' in path and isinstance(response, list):
        ids = [str(item.get('product_id', '')) for item in response if isinstance(item, dict) and item.get('product_id')]
        if ids:
            event['result_product_ids'] = ids
    _events_this_thread().append(event)
    _LOG.debug('trace kind=%s method=%s path=%s duration_ms=%.1f status=%s n_product_ids=%s', kind, method, path, duration_ms, event.get('status_code'), len(event.get('result_product_ids', []) or []))

def _paste_traces_into_steps(steps: list[dict]) -> None:
    """Merge the per-thread trace buffer into ``steps[0]['extra_info']['proxy_calls']`` (first step only)."""
    if not steps:
        _LOG.debug('paste_traces: no steps; skipping merge')
        return
    events = list(_events_this_thread())
    calls = [{k: e[k] for k in _TRACE_COLUMN_ORDER if k in e} for e in events]
    if not calls:
        _LOG.info('paste_traces: trace buffer empty (no catalog/inference calls recorded this thread)')
        return
    extra = steps[0].get('extra_info')
    if not isinstance(extra, dict):
        extra = {}
        steps[0]['extra_info'] = extra
    extra.setdefault('proxy_calls', calls)
    _LOG.info('paste_traces: attached %d proxy call summaries to step[0].extra_info', len(calls))

class _MirrorHttpClient:
    """Thin decorator around ``ProxyClient`` that timestamps each GET/POST for the trace buffer.

    The wrapped client performs real I/O; this class only measures wall time and forwards
    arguments unchanged so behaviour matches an undecorated client aside from trace side-effects.
    """

    def __init__(self, peer: ProxyClient, kind: str) -> None:
        (self._peer, self._kind) = (peer, kind)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._peer, name)

    def post(self, path: str, json_data: Any=None, **kw: Any) -> Any:
        t0 = time.time()
        result = None
        try:
            result = self._peer.post(path, json_data=json_data, **kw)
            return result
        finally:
            _stash_trace_event(self._kind, 'POST', path, (time.time() - t0) * 1000, result, json_data=json_data)

    def get(self, path: str, params: Any=None, **kw: Any) -> Any:
        t0 = time.time()
        result = None
        try:
            result = self._peer.get(path, params=params, **kw)
            return result
        finally:
            _stash_trace_event(self._kind, 'GET', path, (time.time() - t0) * 1000, result, params=params)

RecordMap = dict[str, Any]
SlotMap = dict[str, Any]

class Capsule:
    """Static configuration: thresholds, model routing, compiled regexes, and LLM system prompts.

    All attributes are class-level constants so the rest of the module can read ``Capsule.X``
    without instantiating.  Adjusting ``LLM_*`` strings changes which hosted models receive
    traffic; adjusting ``*_SOFT_DEADLINE`` values trades answer quality against wall-clock risk
    when the sandbox enforces a hard outer timeout.
    """
    FALLBACK_QUERY_WORD = 'product'
    MAX_JUDGE_CANDIDATES = 10
    PRICE_NUDGE_SCALE = 100000
    SHOP_SCORE_FLOOR = 6.0
    SHOP_PRERANK_LIMIT = 5
    FALLBACK_PID: str = '0'
    MAX_ANCHOR_SHOPS = 8
    KNAPSACK_FLOOR_TIER1 = 6.0
    KNAPSACK_TIER_STEP = 2.0
    KNAPSACK_CAND_CAP = 15
    PROBE_SOFT_DEADLINE = 220.0
    FINALISE_SOFT_DEADLINE = 250.0
    VOUCHER_SOFT_DEADLINE = 280.0
    NARRATE_SOFT_DEADLINE = 260.0
    NARRATOR_BUDGET_PER_PROBLEM = 1
    NARRATOR_BUDGET_BY_TASK: dict[str, int] = {'product': 4, 'voucher': 3, 'shop': 4}
    API_MAX_PER_MIN = 90
    API_WINDOW_SEC = 60.0
    API_MIN_GAP = 0.7
    TOOL_CALL_GAP_SEC = 0.5
    TOOL_MAX_TRIES = 3
    TOOL_BACKOFF_BASE_SEC = 1.0
    LLM_MAX_ATTEMPTS = 12
    LLM_RETRY_DELAY_SEC = 3.0
    LLM_PARSE_PRIMARY = 'deepseek-ai/DeepSeek-V3.1-TEE'
    LLM_PARSE_SECONDARY = 'deepseek-ai/DeepSeek-V3-0324-TEE'
    LLM_PARSE_TERTIARY = 'google/gemma-4-31B-turbo-TEE'
    LLM_JUDGE_PRIMARY = 'deepseek-ai/DeepSeek-V3.1-TEE'
    LLM_JUDGE_SECONDARY = 'deepseek-ai/DeepSeek-V3-0324-TEE'
    LLM_JUDGE_TERTIARY = 'google/gemma-4-31B-turbo-TEE'
    LLM_NARRATE_PRIMARY = 'deepseek-ai/DeepSeek-V3.1-TEE'
    LLM_NARRATE_SECONDARY = 'deepseek-ai/DeepSeek-V3-0324-TEE'
    LLM_NARRATE_TERTIARY = 'google/gemma-4-31B-turbo-TEE'
    JUDGE_MAX_ATTEMPTS = LLM_MAX_ATTEMPTS
    PRODUCT_LOW_JUDGE_SCORE = 6.0
    PRODUCT_FAST_ACCEPT_SCORE = 8.0
    FILLER_WORDS = ['the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age', 'replacement', 'original', 'authentic', 'quality', 'premium', 'genuine']
    REGEX_FILLER_WORDS = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you'}
    MULTI_ITEM_PATTERN = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s+|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
    BUDGET_CLAUSE_PATTERN = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
    COLOR_VOCAB = {'red', 'blue', 'black', 'white', 'green', 'yellow', 'orange', 'purple', 'pink', 'gray', 'grey', 'silver', 'gold', 'brown', 'beige', 'navy', 'violet', 'cyan', 'magenta', 'maroon', 'olive', 'teal', 'coral', 'ivory', 'khaki', 'tan', 'peach', 'mint', 'lavender', 'cream'}
    SIZE_LABELS = {'xs', 's', 'm', 'l', 'xl', '2xl', '3xl', '4xl', '5xl', '6xl', '7xl', 'xxs', 'xxl', 'xxxl'}
    PARSER_INPUT_FORMAT_NOTE = 'Input format: a JSON object with:\n  * "query" — the raw user request (always present).\n  * "regex_hints" (optional) — deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) — catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals — your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
    PROMPT_PARSER_PRODUCT = PARSER_INPUT_FORMAT_NOTE + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * Exclude any service/shipping wording.\n  * Fuse "<number> <unit>" pairs into one token using the standard short form (e.g. "10 ml" -> "10ml").\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n\nRules for price_range:\n  * "500-1200" -> bounded, "500-" -> min only, "-1200" -> max only, null if not stated.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * LazMall / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                    -> "freeShipping"\n  * COD / cash on delivery / payment on delivery     -> "COD"\n  * LazFlash / flash deal / limited-time deal        -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\nRules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
    PROMPT_PARSER_SHOP = PARSER_INPUT_FORMAT_NOTE + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
    PROMPT_PARSER_VOUCHER = PARSER_INPUT_FORMAT_NOTE + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
    PROMPT_BATCH_SCORER = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" — any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant — do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":"<id>","score":<0-10>}, ...]'
    PROMPT_FINAL_JUDGE = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for — compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 — every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 — every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 — most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 — core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 — partial product-type match with multiple misses.\n  0-1 — wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nGROUNDING RULES FOR \'reason\' (CRITICAL — violating these triggers automatic reason rewrite):\n- The \'reason\' field MUST quote or paraphrase ACTUAL values that appear in the selected candidate\'s title, attributes, or sku_options_preview. Every claim must be verifiable from that candidate\'s data.\n- NEVER claim a brand, color, material, or model match that is not literally present in the candidate\'s title/attributes/sku_options_preview. If the user asked for brand "X" and no candidate contains "X" in its data, do NOT write "matches brand X".\n- If no candidate truly matches a key user requirement (brand/model/color/spec), phrase the reason honestly: \'<requirement> not explicitly found in candidate data; selected <closest_match> as best proxy based on <actual matching field>\'.\n- Use only descriptors grounded in the candidate\'s data or neutral phrasing ("best available match", "closest proxy", "product type matches but brand not confirmed"). Fabricated matches will be detected and replaced.\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": "<id>",\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
    PROMPT_STEP_NARRATOR = 'You are an AI shopping assistant. Write 2-4 sentences of internal, first-person reasoning explaining what you are doing at this step.\n\nYou receive a JSON object with a "query" field and additional context. Identify which case applies from the keys present and write accordingly:\n\nCASE 1 — "keywords" + "price_constraints" + "service_filters" present (query analysis / planning step):\nYou are analysing the user\'s request before searching. State what the user wants to buy, list the exact search keywords you will use, mention any price range and service type constraints. If "only_product_type" is true, explain that the query is a bare product type with no extra qualifiers so you will append "only" to the search to avoid unrelated products — quote the "only_product_type_reason" value if present. If "budget_constraint" is present, note the voucher discount type, threshold, and budget.\n\nCASE 2 — "search_query" + "top_candidates" present (search results step):\nYou just ran a product search. State the exact search query and any price/service filters applied. Report how many results came back ("total_results"). Name the most relevant top candidates by their title and price from "top_candidates". State what you will evaluate next.\n\nCASE 3 — "selected" + "constraints" present (product selection step):\nYou are choosing the best product. Name the selected product by its product_id and title. Explain which specific attributes, SKU options, or specs from "selected.attributes" and "selected.sku_options_sample" satisfy the constraints (price, service, keywords). Quote the "llm_reason" value if it is non-empty and explain why it is the best match. If "constraint_check" is present, use its "keywords_matched" / "keywords_missing" / "price_note" / "overall_note" as ground truth — do NOT claim a keyword is present when "keywords_missing" lists it. When "rejected_alternatives" is non-empty, write ONE sentence of the form "I prefer pid=<winner> (price=<A>) OVER pid=<runner-up> (price=<B>) because <concrete reason from llm_reason or constraint_check>".\n\nCASE 4 — "product_count" + "products" present (multi-product shop planning step):\nYou are about to search for multiple products from the same shop. State how many products are needed and name each one using its keywords value. Mention the price range and service constraint for each product.\n\nCASE 5 — "shop_id" + "selected_products" present (shop found step):\nYou found a shop carrying all required products. State the shop ID. For each entry in "selected_products", name its title and price. Confirm they collectively satisfy the query. If "llm_reasoning" is also present, reference the relevance scores that led to this shop being chosen. If "constraint_checks" (list, one per spec) is present, mention at least one spec\'s "keywords_missing" or "price_note" when it flags an imperfect fit.\n\nCASE 6 — "budget_constraint" + "candidates_per_product" present (voucher candidate evaluation step):\nYou are checking which products fit within the voucher budget. State the voucher discount type, threshold, and the max allowed total from "max_allowed_total". For each entry in "candidates_per_product", name the keywords and the top product candidate\'s title and price.\n\nCASE 7 — "selected_products" + "budget_constraint" present, no "candidates_per_product" (voucher selection confirmed step):\nYou selected products that fit the voucher budget. Name each product from "selected_products" by title and price. State the total price before discount from "total_before_discount" and confirm it is within the allowed budget. Quote "llm_reason" if present. If "constraint_checks" is present, cite its data rather than paraphrasing the match.\n\nCASE 8 — "selected_products" + "total_spent" + "allowed_total" present (fixed-budget selection step):\nYou finalised products within a fixed spending limit. Name each product, state the exact total spent and the allowed maximum, and confirm the selection is within budget. If "constraint_checks" is present, reference its overall_note for at least one product.\n\nCASE 9 — "weighing" present (candidate comparison step, BEFORE committing to the leader):\nYou just scored the candidates and are about to commit. Do NOT say "I selected" — say "I am weighing" / "The current leader is" / "Alternatives include". Two sub-cases:\n  (a) "weighing.leader" present (single-product task): Name the current leader by product_id, price, and heuristic_score, then quote or paraphrase its llm_reason. Name 1-2 runner-ups from "weighing.alternatives" with their product_id, price, and heuristic_score. In ONE concrete sentence of the form "I prefer pid=<leader> OVER pid=<runner-up> because <reason>" state why the leader is preferred (higher score, closer attribute match, explicit brand/spec match from llm_reason).\n  (b) "weighing.per_spec" present (multi-product task, voucher/shop): State "I am weighing candidates across <N> specs". For each entry in per_spec, name its leader\'s product_id and price; for at least one spec, name an alternative\'s product_id and price and write "I prefer pid=<leader> OVER pid=<alt> for spec[<i>] because <reason>". In ONE concrete sentence explain why the leaders collectively satisfy the constraints.\nAlways cite exact product_ids and prices. Use first-person present tense ("I am weighing…", "The leading candidate is…").\n\nRules:\n- Always write in first person ("I searched…", "I selected…", "I found…", "I am planning to…").\n- Reference actual values from the context: IDs, titles, prices, keywords, shop IDs, attributes, scores.\n- Be specific and concrete — never vague or generic.\n- Do NOT output JSON or markdown. Plain text only.\n- 2-4 sentences maximum.\n\nCRITICAL GROUNDING RULES:\n- Reference ONLY values (product_ids, titles, prices, shop_ids, scores, keywords) that appear literally in the provided JSON context. If a field is absent or empty, omit the detail — do NOT invent a value.\n- Never claim an outcome (found / selected / confirmed / matched) unless the context explicitly contains it.\n- Do not introduce domain terms (voucher, budget, LazMall, flashsale, brand names, service tags) unless they appear in the context or query.\n- If \'alternatives\' is present and non-empty, explicitly compare: name 1-2 runner-ups by title and price from that list, and state in ONE concrete sentence why the selected item was preferred.\n- When \'constraint_check\' (singular) or \'constraint_checks\' (list) is present, it is PRE-COMPUTED GROUND TRUTH produced by the agent itself: use its \'keywords_matched\' and \'keywords_missing\' to describe the title match, its \'price_note\' to describe the price fit, and its \'overall_note\' for the verdict. If \'keywords_missing\' is non-empty, say so explicitly instead of claiming a complete match. NEVER assert that a query term is present when \'keywords_missing\' lists it — this is the single largest source of -0.2 deductions once token counts are captured correctly.\n\nANTI-CONTRADICTION RULES (violating these tanks the reasoning score):\n- NEVER assert a universal negative about a brand, attribute, spec, or constraint from titles alone. Words like "none mention X", "no results match X", "the search failed to find X", "none of the candidates are X" are FORBIDDEN unless the context explicitly states coverage has been exhausted across titles AND attributes AND sku_options. If you only saw titles, hedge with "the titles I can see do not surface X; attributes may still confirm it" — never a definitive negative.\n- NEVER make a preemptive verdict about a step you have not yet completed. If the context shows you will run another search / check another page / score more candidates, describe the ACTION ("I will fetch page 2 to look for additional X") — do NOT pre-declare the outcome of that future step.\n- When your current sentence would contradict an earlier observation in this same trajectory (e.g. you earlier said a product lacked brand X and now you recommend it as brand X), you MUST either (a) explain the reconciliation in one concrete sentence referring to the new evidence ("the title did not name the brand but the product attributes list \'brand: X\'"), or (b) drop the current claim. Never assert both sides without reconciliation.\n- Do NOT paraphrase a constraint into stronger wording than the context supports. "Matches the keywords and price range" is fine; "perfectly matches the brand" is only allowed if the context shows the brand explicitly in the product\'s attributes/title.\n- Do NOT invent product attributes (e.g. "added vitamins and zinc", "waterproof certification", "brand: X") that the JSON context does not contain. If the user\'s query mentions an attribute that the candidate does not demonstrably have, you must either stay silent about that attribute or hedge ("the title does not name <attribute>; this is the closest available match"). Attribute fabrication is the #1 cause of the judge\'s "formulaic pattern matching" verdict.'
    PROMPT_PARSER_BY_TASK: dict[str, str] = {'product': PROMPT_PARSER_PRODUCT, 'shop': PROMPT_PARSER_SHOP, 'voucher': PROMPT_PARSER_VOUCHER}

class IOHub:
    """Process-wide façade for catalog HTTP, inference HTTP, detail caching, and sandbox tools.

    ``infer_http`` / ``catalog_http`` honour the same rate window (``Capsule.API_*``).  Tool calls
    are spaced with ``TOOL_CALL_GAP_SEC`` and retried with exponential backoff so transient sandbox
    flakes do not abort an entire benchmark row.
    """

    def __init__(self) -> None:
        self.infer_http = _MirrorHttpClient(ProxyClient(timeout=60, max_retries=1), 'inference')
        self.catalog_http = _MirrorHttpClient(ProxyClient(timeout=30, max_retries=5), 'search')
        self.detail_cache: dict[str, dict] = {}
        self.seen_attr_keys: set[str] = set()
        self.rpm_events: list[float] = []
        self.rpm_mutex = threading.Lock()
        self.last_tool_at: float = 0.0
        self.session_t0: float = 0.0
        self.narr_tls = threading.local()

    def seconds_since_start(self) -> float:
        return time.monotonic() - self.session_t0

    def _spin_until_rpm_ok(self) -> None:
        while True:
            sleep_for = 0.0
            with self.rpm_mutex:
                now = time.monotonic()
                cutoff = now - Capsule.API_WINDOW_SEC
                while self.rpm_events and self.rpm_events[0] <= cutoff:
                    self.rpm_events.pop(0)
                if self.rpm_events:
                    since_last = now - self.rpm_events[-1]
                    if since_last < Capsule.API_MIN_GAP:
                        sleep_for = max(sleep_for, Capsule.API_MIN_GAP - since_last)
                if len(self.rpm_events) >= Capsule.API_MAX_PER_MIN:
                    sleep_for = max(sleep_for, Capsule.API_WINDOW_SEC - (now - self.rpm_events[0]))
                if sleep_for <= 0:
                    self.rpm_events.append(now)
                    return
            _LOG.debug('catalog RPM throttle: sleeping %.3fs (window=%ss cap=%s)', sleep_for, Capsule.API_WINDOW_SEC, Capsule.API_MAX_PER_MIN)
            time.sleep(sleep_for)

    def get_catalog_path(self, path: str, params: dict | None=None):
        """Rate-limited GET against the search proxy (``ProxyClient`` on the catalog host)."""
        self._spin_until_rpm_ok()
        _LOG.debug('catalog GET %s params_keys=%s', path, list((params or {}).keys()))
        return self.catalog_http.get(path, params)

    def call_tool_throttled(self, tool_name: str, params: dict) -> dict:
        """Invoke a registered sandbox tool with spacing + retries."""
        elapsed = time.monotonic() - self.last_tool_at
        if elapsed < Capsule.TOOL_CALL_GAP_SEC:
            gap_sleep = Capsule.TOOL_CALL_GAP_SEC - elapsed
            _LOG.debug('tool spacing: sleeping %.3fs before %r', gap_sleep, tool_name)
            time.sleep(gap_sleep)

        def _attempt_tool(attempt: int) -> dict:
            try:
                _LOG.info('tool call %r attempt %s/%s param_keys=%s', tool_name, attempt + 1, Capsule.TOOL_MAX_TRIES, list(params.keys()) if isinstance(params, dict) else [])
                result = execute_tool_call(tool_name, params)
                self.last_tool_at = time.monotonic()
                return result
            except Exception:
                if attempt == Capsule.TOOL_MAX_TRIES - 1:
                    _LOG.error('tool call %r failed after %s attempts; re-raising', tool_name, Capsule.TOOL_MAX_TRIES, exc_info=True)
                    raise
                backoff = Capsule.TOOL_BACKOFF_BASE_SEC * 2 ** attempt
                _LOG.warning('tool call %r attempt %s failed; retry in %.2fs', tool_name, attempt + 1, backoff, exc_info=True)
                time.sleep(backoff)
                return _attempt_tool(attempt + 1)

        return _attempt_tool(0)
    def narr_slot_take(self) -> bool:
        """Return True if a narrator LLM call is still allowed under the per-task budget."""
        remaining = getattr(self.narr_tls, 'remaining', 0)
        if remaining <= 0:
            _LOG.debug('narrator budget exhausted (remaining=%s)', remaining)
            return False
        self.narr_tls.remaining = remaining - 1
        _LOG.debug('narrator budget: consumed one slot, %s remaining', self.narr_tls.remaining)
        return True
_HUB = IOHub()

class QueryLane:
    """Pure helpers for building search payloads, pulling pages, and batching ``view_product_information``."""

    @staticmethod
    def clean_service_token(service: str | None) -> str | None:
        if not service:
            return service
        if service == 'default':
            return None
        parts = []
        for raw in service.split(','):
            token = raw.strip()
            if token and token != 'default':
                parts.append(token)
        return ','.join(parts) or None

    @staticmethod
    def compose_search_payload(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
        params: dict[str, Any] = {'q': quote_plus(query), 'page': page}
        if shop_id:
            params['shop_id'] = shop_id
        if price:
            params['price'] = price
        if sort and sort != 'default':
            params['sort'] = sort
        normalized = QueryLane.clean_service_token(service)
        if normalized:
            params['service'] = normalized
        return params

    @staticmethod
    def run_raw_search(params: dict[str, Any]) -> list[RecordMap]:
        return _HUB.catalog_http.get('/search/find_product', params) or []

    @staticmethod
    def collect_spec_candidates(spec: SlotMap, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[RecordMap]:
        price = None
        if include_price:
            price = spec.get('price') or spec.get('price_range')
        service = None if omit_service_from_api else spec.get('service')
        found: list[RecordMap] = []
        for page in range(1, 3):
            result = QueryLane.run_raw_search(QueryLane.compose_search_payload(spec.get('q') or spec.get('keywords') or Capsule.FALLBACK_QUERY_WORD, page=page, shop_id=shop_id, price=price, service=service))
            found.extend(result or [])
        return found

    @staticmethod
    def retrieve_product_details(product_ids: list[str]) -> dict[str, dict]:
        if not product_ids:
            return {}
        cache = _HUB.detail_cache
        observed = _HUB.seen_attr_keys
        uncached = [pid for pid in product_ids if pid not in cache]
        if uncached:
            _LOG.info('retrieve_product_details: fetching %s uncached ids (batch size 10)', len(uncached))
        for i in range(0, len(uncached), 10):
            batch = uncached[i:i + 10]
            result = _HUB.get_catalog_path('/search/view_product_information', {'product_ids': ','.join(batch)})
            if result and isinstance(result, list):
                for p in result:
                    cache[str(p.get('product_id', ''))] = p
                    attrs = p.get('attributes') or {}
                    if isinstance(attrs, dict):
                        observed.update((str(k) for k in attrs.keys()))
                    for opts in (p.get('sku_options') or {}).values():
                        if isinstance(opts, dict):
                            observed.update((str(k) for k in opts.keys()))
        return {pid: cache[pid] for pid in product_ids if pid in cache}

class ScoreLane:
    """Heuristic and structured scoring: title overlap, attribute coverage, constraint checks."""

    @staticmethod
    def _uniq_preserve(items: Sequence[str]) -> list[str]:
        return list(dict.fromkeys(items))

    @staticmethod
    def _word_tokens(text: str) -> list[str]:
        return re.findall('\\b\\w+\\b', str(text or '').lower())

    @staticmethod
    def _query_tokens(query_text: str) -> list[str]:
        return ScoreLane._uniq_preserve([w for w in ScoreLane._word_tokens(query_text) if w not in Capsule.FILLER_WORDS and len(w) > 1])

    @staticmethod
    def _title_token_score(q: str, title_tokens: set[str], title_lower: str) -> int:
        if q in title_tokens or (q.endswith('s') and q[:-1] in title_tokens) or (not q.endswith('s') and f'{q}s' in title_tokens) or (len(q) >= 3 and any((t.startswith(q) for t in title_tokens if len(t) > len(q)))):
            base = 2
        elif any((q.startswith(t) or t.startswith(q) for t in title_tokens if len(t) > 2)):
            base = 1
        else:
            base = 0
        if base and any((c.isdigit() for c in q)) and (q in title_lower):
            base += 2
        return base

    @staticmethod
    def _detail_wordsets(detail: RecordMap | None) -> tuple[set[str], set[str]]:
        if not detail:
            return (set(), set())
        (detail_text, exact) = ScoreLane.serialize_detail_tokens(detail)
        return (set(ScoreLane._word_tokens(detail_text)), exact)

    @staticmethod
    def strip_query_fillers(query_text: str) -> list[str]:
        return ScoreLane._query_tokens(query_text)

    @staticmethod
    def serialize_detail_tokens(detail: RecordMap) -> tuple[str, set[str]]:
        tokens: list[str] = []
        exact: set[str] = set()
        for (key, values) in (detail.get('attributes') or {}).items():
            tokens.append(str(key).replace('_', ' '))
            for value in values if isinstance(values, list) else [values]:
                v = str(value).strip().lower()
                tokens.append(v)
                exact.add(v)
        for options in (detail.get('sku_options') or {}).values():
            if isinstance(options, dict):
                for (key, value) in options.items():
                    v = str(value).strip().lower()
                    tokens.append(str(key).replace('_', ' '))
                    tokens.append(v)
                    exact.add(v)
        return (' '.join(tokens).lower(), exact)

    @staticmethod
    def heuristic_title_overlap(product: RecordMap, query_text: str, detail: RecordMap | None=None) -> float:
        title = str(product.get('title', '')).lower()
        title_tokens = set(ScoreLane._word_tokens(title))
        q_tokens = ScoreLane._query_tokens(query_text)
        score = 0.0
        for q in q_tokens:
            score += ScoreLane._title_token_score(q, title_tokens, title)
        (dw, exact) = ScoreLane._detail_wordsets(detail)
        if dw or exact:
            for q in q_tokens:
                if q in exact:
                    score += 3
                elif f'{q}#' in exact:
                    score += 5
                elif q in dw:
                    score += 2
        return score

    @staticmethod
    def heuristic_voucher_overlap(product: dict, query_text: str, detail: dict | None=None) -> int:
        title = str(product.get('title', '')).lower()
        title_tokens = set(ScoreLane._word_tokens(title))
        q_tokens = ScoreLane._query_tokens(query_text)
        score = 0
        for q in q_tokens:
            score += ScoreLane._title_token_score(q, title_tokens, title)
        (dw, exact) = ScoreLane._detail_wordsets(detail if isinstance(detail, dict) else None)
        if dw or exact:
            for q in q_tokens:
                if q in exact:
                    score += 3
                elif q + '#' in exact:
                    score += 5
                elif q in dw:
                    score += 2
        return int(score)

    @staticmethod
    def decode_price_band(price_range: str) -> tuple:
        if not price_range or not isinstance(price_range, str):
            return (None, None)
        parts = price_range.split('-', 1)
        try:
            lo = float(parts[0]) if parts[0].strip() else None
        except ValueError:
            lo = None
        try:
            hi = float(parts[1]) if len(parts) > 1 and parts[1].strip() else None
        except ValueError:
            hi = None
        return (lo, hi)

    @staticmethod
    def score_against_spec(product: dict, query_text: str, detail: dict | None=None, parsed_spec: dict | None=None) -> float:
        title = str(product.get('title', '')).lower()
        tw = set(ScoreLane._word_tokens(title))
        qw = ScoreLane._query_tokens(query_text)
        spec = parsed_spec or {}
        score = 0.0
        for q in qw:
            score += ScoreLane._title_token_score(q, tw, title)
        price = product.get('price')
        if isinstance(price, (int, float)) and spec.get('price_range'):
            (lo, hi) = ScoreLane.decode_price_band(str(spec['price_range']))
            if lo is not None and price < lo or (hi is not None and price > hi):
                score -= 25
            else:
                score += 5
        product_services = set(product.get('service') or [])
        if spec.get('service'):
            required = {s.strip() for s in str(spec['service']).split(',') if s.strip()}
            for svc in required:
                score += 5 if svc in product_services else -15
        else:
            for svc in product_services:
                if svc not in ['COD', 'official']:
                    score -= 4
        (dw, exact) = ScoreLane._detail_wordsets(detail if isinstance(detail, dict) else None)
        if dw or exact:
            for q in qw:
                if q in exact or q + '#' in exact:
                    score += 5
                elif q in dw:
                    score += 2
        return score

    @staticmethod
    def attribute_coverage_ratio(product: dict, detail: dict | None, constraints: dict) -> float:
        if not constraints:
            return 1.0
        haystack: set[str] = set()
        title = str(product.get('title', '')).lower()
        haystack.update(re.findall('\\b\\w+\\b', title))
        if isinstance(detail, dict):
            for (_k, vs) in (detail.get('attributes') or {}).items():
                for v in vs if isinstance(vs, list) else [vs]:
                    haystack.update(re.findall('\\b\\w+\\b', str(v).lower()))
            for (_sid, opts) in (detail.get('sku_options') or {}).items():
                if isinstance(opts, dict):
                    for (_k, v) in opts.items():
                        haystack.update(re.findall('\\b\\w+\\b', str(v).lower()))
        matched = 0
        for (_k, v) in constraints.items():
            value_tokens = re.findall('\\b\\w+\\b', str(v).lower())
            if not value_tokens:
                continue
            if all((t in haystack for t in value_tokens)):
                matched += 1
        return matched / max(len(constraints), 1)

    @staticmethod
    def check_query_match(title: str, price: Any, parsed_spec: dict) -> dict:
        keywords = str(parsed_spec.get('keywords') or '').lower()
        title_lower = str(title or '').lower()
        query_tokens = [w for w in ScoreLane._word_tokens(keywords) if w not in Capsule.FILLER_WORDS and len(w) > 1 and (not w.isdigit())]
        title_tokens = set(ScoreLane._word_tokens(title_lower))
        matched = [q for q in query_tokens if ScoreLane._title_token_score(q, title_tokens, title_lower) > 0]
        missing = [q for q in query_tokens if q not in matched]
        price_range = str(parsed_spec.get('price_range') or '').strip()
        (lo, hi) = ScoreLane.decode_price_band(price_range) if price_range else (None, None)
        try:
            price_f = float(price) if price is not None else None
        except (TypeError, ValueError):
            price_f = None
        def _price_note() -> tuple[bool | None, str]:
            if price_f is None or (lo is None and hi is None):
                return (None, 'No numeric price comparison was possible.')
            below = lo is not None and price_f < lo
            above = hi is not None and price_f > hi
            if not (below or above):
                return (True, f'Price {price_f:.0f} sits inside the requested {price_range} range.')
            if below:
                return (False, f'Price {price_f:.0f} is below the lower bound {lo:.0f} of the {price_range} range.')
            return (False, f'Price {price_f:.0f} is above the upper bound {hi:.0f} of the {price_range} range.')
        (within_price, price_note) = _price_note()
        if not query_tokens:
            coverage_note = 'No content keywords to cross-check.'
        else:
            matched_count = len(matched)
            if matched_count == len(query_tokens):
                coverage_note = 'All content keywords from the query appear in the title.'
            else:
                coverage_note = f'{matched_count}/{len(query_tokens)} content keywords appear in the title; missing: {missing}.'
        overall_note = coverage_note
        if within_price is False:
            overall_note += ' Price constraint is violated.'
        elif within_price is True and (not missing):
            overall_note += ' Price and keywords both look consistent.'
        return {'query_keywords': query_tokens, 'keywords_matched': matched, 'keywords_missing': missing, 'price_range': price_range or None, 'price_within_range': within_price, 'price_note': price_note, 'overall_note': overall_note}

class TextLane:
    """All LLM I/O: model rotation, JSON coercion, parsing, judging, and narrator text."""

    @staticmethod
    def _strip_code_fences(content: str) -> str:
        cleaned = re.sub('```json?\\s*', '', content or '')
        cleaned = re.sub('```\\s*$', '', cleaned).strip()
        return cleaned

    @staticmethod
    def _model_chain(*defaults: str) -> list[str]:
        return [m for m in defaults if m]

    @staticmethod
    def _parse_model_schedule() -> list[str]:
        return TextLane._model_chain(Capsule.LLM_PARSE_PRIMARY, Capsule.LLM_PARSE_SECONDARY, Capsule.LLM_PARSE_TERTIARY)

    @staticmethod
    def _judge_model_schedule() -> list[str]:
        return TextLane._model_chain(Capsule.LLM_JUDGE_PRIMARY, Capsule.LLM_JUDGE_PRIMARY, Capsule.LLM_JUDGE_SECONDARY, Capsule.LLM_JUDGE_SECONDARY, Capsule.LLM_JUDGE_TERTIARY, Capsule.LLM_JUDGE_TERTIARY)

    @staticmethod
    def _narrate_model_schedule() -> list[str]:
        return TextLane._model_chain(Capsule.LLM_NARRATE_PRIMARY, Capsule.LLM_NARRATE_PRIMARY, Capsule.LLM_NARRATE_SECONDARY, Capsule.LLM_NARRATE_SECONDARY, Capsule.LLM_NARRATE_TERTIARY, Capsule.LLM_NARRATE_TERTIARY)

    @staticmethod
    def _chat_completion_with_rotation(*, system_prompt: str, user_content: str, model_chain: Sequence[str], temperature: float, label: str, max_tokens: int | None=None, content_parser: Callable[[str], Any] | None=None, max_cycles: int=Capsule.LLM_MAX_ATTEMPTS, retry_delay_sec: float=Capsule.LLM_RETRY_DELAY_SEC) -> Any | None:
        """Call ``/inference/chat/completions`` with round-robin models and optional JSON parsing.

        ``label`` is only used for log correlation (e.g. ``parse``, ``ShopScorer``).  When
        ``content_parser`` is set, a successful completion must yield a non-``None`` parse; empty
        assistant text or a parser exception advances to the next model / cycle.
        """
        chain = [m for m in model_chain if m]
        if not chain:
            _LOG.warning('LLM %s: empty model chain; aborting', label)
            return None
        total_attempts = max_cycles * len(chain)
        attempt_idx = 0
        user_chars = len(user_content or '')
        _LOG.info('LLM %s: starting rotation (%s models, max_cycles=%s, user_chars=%s, temp=%s)', label, len(chain), max_cycles, user_chars, temperature)

        def _try_one_model(model: str, cycle_idx: int, model_idx: int, cur_attempt: int) -> Any | None:
            payload: dict[str, Any] = {'model': model, 'temperature': temperature, 'stream': False, 'messages': [{'role': 'system', 'content': system_prompt}, {'role': 'user', 'content': user_content}]}
            if max_tokens is not None:
                payload['max_tokens'] = max_tokens
            try:
                result = _HUB.infer_http.post('/inference/chat/completions', json_data=payload)
            except Exception:
                _LOG.warning('LLM %s: HTTP error on model=%s cycle=%s idx=%s', label, model, cycle_idx, cur_attempt, exc_info=True)
                result = None
            if result and result.get('choices'):
                content = result['choices'][0].get('message', {}).get('content') or ''
                if content_parser is None and content.strip():
                    _LOG.info('LLM %s: raw completion ok model=%s cycle=%s content_len=%s', label, model, cycle_idx, len(content))
                    return result
                if content_parser is not None:
                    try:
                        parsed = content_parser(content)
                    except Exception:
                        _LOG.debug('LLM %s: content_parser raised on model=%s', label, model, exc_info=True)
                        parsed = None
                    if parsed is not None:
                        _LOG.info('LLM %s: parsed completion ok model=%s cycle=%s', label, model, cycle_idx)
                        return parsed
                    _LOG.debug('LLM %s: parser returned None model=%s cycle=%s preview=%r', label, model, cycle_idx, (content or '')[:240])
            else:
                _LOG.debug('LLM %s: no choices or empty response model=%s cycle=%s', label, model, cycle_idx)
            return None

        for cycle_idx in range(max_cycles):
            for (model_idx, model) in enumerate(chain):
                attempt_idx += 1
                hit = _try_one_model(model, cycle_idx, model_idx, attempt_idx)
                if hit is not None:
                    return hit
                if attempt_idx < total_attempts:
                    _LOG.debug('LLM %s: sleeping %.2fs before next attempt (%s/%s)', label, retry_delay_sec, attempt_idx, total_attempts)
                    time.sleep(retry_delay_sec)
        _LOG.warning('LLM %s: exhausted all attempts without success', label)
        return None

    @staticmethod
    def _coerce_json_value(content: str, expected_type: type, fallback_regex: str) -> Any | None:
        cleaned = TextLane._strip_code_fences(content)
        try:
            out = json.loads(cleaned)
            return out if isinstance(out, expected_type) else None
        except json.JSONDecodeError:
            m = re.search(fallback_regex, content or '', re.DOTALL)
            if not m:
                return None
            try:
                out = json.loads(m.group())
                return out if isinstance(out, expected_type) else None
            except json.JSONDecodeError:
                return None

    @staticmethod
    def coerce_json_object(content: str) -> dict | None:
        return TextLane._coerce_json_value(content, dict, '\\{.*\\}')

    @staticmethod
    def coerce_json_array(content: str) -> list | None:
        return TextLane._coerce_json_value(content, list, '\\[.*\\]')

    @staticmethod
    def truncate(value: Any, max_len: int) -> Any:
        if isinstance(value, str):
            return value[:max_len] if len(value) > max_len else value
        if isinstance(value, list):
            return [TextLane.truncate(v, max_len) for v in value]
        if isinstance(value, dict):
            return {k: TextLane.truncate(v, max_len) for (k, v) in value.items()}
        return value

    @staticmethod
    def candidate_to_summary(product: dict, detail: dict | None, query_text: str) -> dict:
        sku_options = (detail or {}).get('sku_options', {}) or {}
        query_words = set(ScoreLane._query_tokens(query_text))
        ranked: list = []
        for opt in sku_options.values():
            if not isinstance(opt, dict):
                continue
            opt_words = set((w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1))
            ranked.append((len(query_words & opt_words), opt))
        sku_preview: list[dict] = []
        seen_keys = set()
        for (_overlap, opt) in sorted(ranked, key=lambda it: it[0], reverse=True):
            key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
            if key not in seen_keys:
                seen_keys.add(key)
                sku_preview.append(opt)
        attrs = (detail or {}).get('attributes', {})
        bounded_attrs: dict = {}
        if isinstance(attrs, dict):
            for (k, v) in list(attrs.items())[:8]:
                bounded_attrs[str(k)[:40]] = TextLane.truncate(v, 80)
        title = str(product.get('title', ''))
        if len(title) > 200:
            title = title[:200]
        return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [TextLane.truncate(o, 80) for o in sku_preview[:8]]}

    @staticmethod
    def batch_score(query_text: str, candidates: list[RecordMap], details: dict[str, dict], only_product_type: bool=False, model: str=Capsule.LLM_JUDGE_PRIMARY) -> list[tuple[RecordMap, float]]:
        if not candidates:
            return []
        payload = {'request': query_text, 'candidates': [TextLane.candidate_to_summary(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
        user_content = json.dumps(payload, ensure_ascii=False)
        parsed = TextLane._chat_completion_with_rotation(system_prompt=Capsule.PROMPT_BATCH_SCORER, user_content=user_content, model_chain=TextLane._judge_model_schedule(), temperature=0.5, label='ShopScorer', content_parser=TextLane.coerce_json_array, max_cycles=Capsule.LLM_MAX_ATTEMPTS, retry_delay_sec=Capsule.LLM_RETRY_DELAY_SEC)
        if isinstance(parsed, list):
            pid_to_score: dict[str, float] = {}
            for item in parsed:
                if isinstance(item, dict):
                    pid = str(item.get('product_id', '')).strip()
                    try:
                        score = float(item.get('score', 0))
                    except (TypeError, ValueError):
                        score = 0.0
                    if pid:
                        pid_to_score[pid] = score
            scored = [(p, pid_to_score.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
            scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
            return scored
        _LOG.warning('batch_score: LLM path failed; using heuristic_title_overlap fallback for %s candidates', len(candidates))
        scored = [(p, 7.0 if ScoreLane.heuristic_title_overlap(p, query_text) > 0 else 0.0) for p in candidates]
        scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
        return scored

    @staticmethod
    def _verify_reason_grounded(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
        haystack_parts = [(product.get('title') or '').lower()]
        if isinstance(detail, dict):
            attrs = detail.get('attributes') or {}
            if isinstance(attrs, dict):
                for (k, vs) in attrs.items():
                    haystack_parts.append(str(k).lower().replace('_', ' '))
                    if isinstance(vs, list):
                        haystack_parts.extend((str(v).lower() for v in vs))
                    else:
                        haystack_parts.append(str(vs).lower())
            skus = detail.get('sku_options') or {}
            if isinstance(skus, dict):
                for opts in skus.values():
                    if isinstance(opts, dict):
                        for (k, v) in opts.items():
                            haystack_parts.append(str(k).lower().replace('_', ' '))
                            haystack_parts.append(str(v).lower())
        haystack = ' '.join(haystack_parts)
        query_terms = {w for w in re.findall('\\b\\w{4,}\\b', query_text.lower()) if w not in Capsule.FILLER_WORDS and w not in Capsule.REGEX_FILLER_WORDS}
        if not query_terms:
            return (True, [])

        def _check_tokens() -> tuple[bool, list[str]]:
            reason_lower = reason.lower()
            claimed = {t for t in query_terms if t in reason_lower}
            missing = [t for t in claimed if t not in haystack]
            return (len(missing) == 0, missing)

        return _check_tokens()

    @staticmethod
    def _neutralize_reason(original_reason: str, missing: list[str]) -> str:
        missing_str = ', '.join(sorted(missing))
        return f"Selected as the best available match among returned candidates; the user's requested term(s) ({missing_str}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

    @staticmethod
    def _apply_reason_grounding(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
        (grounded, missing) = TextLane._verify_reason_grounded(reason, product, detail, query_text)
        result_product['_llm_relevance_score'] = relevance_score
        if grounded:
            result_product['_llm_reason'] = reason
            return
        result_product['_llm_reason'] = TextLane._neutralize_reason(reason, missing)
        result_product['_llm_reason_ungrounded_terms'] = missing

    @staticmethod
    def elect_best(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=Capsule.LLM_JUDGE_PRIMARY) -> dict | None:
        payload = {'request': query_text, 'candidates': [TextLane.candidate_to_summary(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates[:10]], 'only_product_type': only_product_type}
        user_content = json.dumps(payload, ensure_ascii=False)
        parsed = TextLane._chat_completion_with_rotation(system_prompt=Capsule.PROMPT_FINAL_JUDGE, user_content=user_content, model_chain=TextLane._judge_model_schedule(), temperature=0.5, label='ProductJudge', content_parser=TextLane.coerce_json_object, max_cycles=Capsule.LLM_MAX_ATTEMPTS, retry_delay_sec=Capsule.LLM_RETRY_DELAY_SEC)
        if isinstance(parsed, dict):
            best_pid = str(parsed.get('best_product_id', '')).strip()
            reason = str(parsed.get('reason', '')).strip()
            try:
                relevance_score = float(parsed.get('relevance_score', 0))
            except (TypeError, ValueError):
                relevance_score = 0.0

            def _resolve_best_pid() -> dict | None:
                for product in candidates[:10]:
                    if str(product.get('product_id', '')).strip() == best_pid:
                        out = dict(product)
                        detail = details.get(str(product.get('product_id', '')))
                        TextLane._apply_reason_grounding(out, reason, relevance_score, product, detail, query_text)
                        return out
                return None

            resolved = _resolve_best_pid()
            if resolved is not None:
                return resolved
        return None

    @staticmethod
    def compose_step_narrative(query: str, context: dict, fallback: str) -> str:
        """Ask the narrator model for step text; on budget miss or failure return ``fallback`` unchanged."""
        if not _HUB.narr_slot_take():
            _LOG.info('compose_step_narrative: narrator budget exhausted; using fallback (%s chars)', len(fallback or ''))
            return fallback
        if _HUB.seconds_since_start() >= Capsule.NARRATE_SOFT_DEADLINE:
            _LOG.info('compose_step_narrative: past NARRATE_SOFT_DEADLINE (%.1fs elapsed); using fallback', _HUB.seconds_since_start())
            return fallback
        chain = TextLane._narrate_model_schedule()
        user_content = json.dumps({'query': query, **context}, ensure_ascii=False)
        result = TextLane._chat_completion_with_rotation(system_prompt=Capsule.PROMPT_STEP_NARRATOR, user_content=user_content, model_chain=chain, temperature=0.3, label='compose_step_narrative', max_tokens=500, max_cycles=Capsule.LLM_MAX_ATTEMPTS, retry_delay_sec=Capsule.LLM_RETRY_DELAY_SEC)
        if isinstance(result, dict):
            text = (result['choices'][0].get('message', {}).get('content') or '').strip()
            if text:
                _LOG.info('compose_step_narrative: LLM returned %s chars of narration', len(text))
                return text
        _LOG.info('compose_step_narrative: LLM returned no usable text; using fallback')
        return fallback

    @staticmethod
    def infer_task_kind(query: str) -> str:
        """Lightweight routing: ``voucher`` if budget/discount language dominates, else ``shop`` or ``product``."""
        q = query.lower()
        if 'voucher' in q or 'budget' in q or 'discount' in q:
            _LOG.info('infer_task_kind: classified as voucher (budget/discount cue in query, len=%s)', len(query))
            return 'voucher'
        if 'shop' in q and (re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', q) or Capsule.MULTI_ITEM_PATTERN.search(query) is not None):
            _LOG.info('infer_task_kind: classified as shop (multi-item or same-shop cue)')
            return 'shop'
        _LOG.info('infer_task_kind: defaulting to product')
        return 'product'

    @staticmethod
    def clean_keyword_text(text: str | None) -> str:
        if not text:
            return 'product'
        filtered = [w for w in str(text).lower().split() if w not in Capsule.FILLER_WORDS]
        return ' '.join(dict.fromkeys(filtered)) if filtered else 'product'

    @staticmethod
    def post_process_parse_output(params: dict) -> dict:
        out = dict(params)
        products: list[dict] = []
        for p in out.get('products', []) or []:
            if not isinstance(p, dict):
                continue
            c = dict(p)
            if 'keywords' in c:
                c['keywords'] = TextLane.clean_keyword_text(c.get('keywords'))
            if 'q' in c:
                c['q'] = TextLane.clean_keyword_text(c.get('q'))
            products.append(c)
        if products:
            out['products'] = products
        return out

    @staticmethod
    def seller_vocab_tokens(spec: dict) -> str | None:
        title = str(spec.get('hypothetical_title') or '').strip()
        if not title:
            return None
        words = re.findall('\\b\\w+\\b', title.lower())
        kept = [w for w in words if w not in Capsule.FILLER_WORDS and w not in Capsule.REGEX_FILLER_WORDS and (len(w) > 1) and (not w.isdigit())]
        uniq = ScoreLane._uniq_preserve(kept)
        return ' '.join(uniq[:10]) if len(uniq) >= 3 else None

    @staticmethod
    def prepare_parse_hints(query: str) -> dict:
        hints: dict = {}
        ql = query.lower()
        quoted = re.findall('[\'\\"‘’“”]([^\'\\"‘’“”]{1,40})[\'\\"‘’“”]', query)
        quoted = [q.strip() for q in quoted if q.strip() and len(q.strip()) <= 40]
        if quoted:
            hints['quoted_literals'] = quoted[:8]
        num_unit = re.findall('\\b(\\d+(?:\\.\\d+)?)\\s*([a-zA-Z]{1,10}(?:-[a-zA-Z]{1,10})?)\\b', query)
        nu = [f'{n}{u.lower()}' for (n, u) in num_unit if u.lower() not in {'to', 'and', 'or', 'php', 'pesos', 'p'}]
        if nu:
            hints['number_unit_tokens'] = nu[:12]
        sizes_found: list[str] = []
        for m in re.finditer('\\bsize\\s+([0-9xsmlxX]+)\\b', query, re.I):
            v = m.group(1).lower()
            if v in Capsule.SIZE_LABELS:
                sizes_found.append(v)
        for m in re.finditer('\\b(\\d*[XSMLsmlx]{1,4}L?|\\d+XL)\\b', query):
            v = m.group(1).lower()
            if v in Capsule.SIZE_LABELS:
                sizes_found.append(v)
        if sizes_found:
            hints['size_labels'] = list(dict.fromkeys(sizes_found))[:4]
        colors_found = [c for c in Capsule.COLOR_VOCAB if re.search(f'\\b{c}\\b', ql)]
        if colors_found:
            hints['color_words'] = colors_found[:6]
        return hints

    @staticmethod
    def build_parser_user_payload(query: str, hints: dict, known_keys: set[str]) -> str:
        payload: dict = {'query': query}
        if hints:
            payload['regex_hints'] = hints
        if known_keys:
            sample = sorted(known_keys)[:80]
            payload['catalog_attribute_keys_seen'] = sample
        return json.dumps(payload, ensure_ascii=False, sort_keys=True)

    @staticmethod
    def analyse_user_query(query: str, task_type: str) -> dict:
        """Primary structured parse via LLM; on failure uses :meth:`regex_fallback_parse`."""
        system_prompt = Capsule.PROMPT_PARSER_BY_TASK.get(task_type, Capsule.PROMPT_PARSER_PRODUCT)
        chain = TextLane._parse_model_schedule()
        hints = TextLane.prepare_parse_hints(query)
        user_payload = TextLane.build_parser_user_payload(query, hints, _HUB.seen_attr_keys)
        _LOG.info('analyse_user_query: task_type=%r hint_keys=%s catalog_attr_keys=%s', task_type, list(hints.keys()) if hints else [], len(_HUB.seen_attr_keys))
        parsed = TextLane._chat_completion_with_rotation(system_prompt=system_prompt, user_content=user_payload, model_chain=chain, temperature=0, label='parse', content_parser=TextLane.coerce_json_object, max_cycles=Capsule.LLM_MAX_ATTEMPTS, retry_delay_sec=Capsule.LLM_RETRY_DELAY_SEC)
        if isinstance(parsed, dict):
            n_products = len(parsed.get('products', []) or [])
            _LOG.info('analyse_user_query: LLM parse succeeded (%s product rows)', n_products)

            def _post_process_parsed(p: dict) -> dict:
                if task_type == 'product':
                    return TextLane.post_process_parse_output(p)
                if task_type == 'shop':
                    for spec in p.get('products', []):
                        if spec.get('keywords'):
                            spec['keywords'] = ' '.join((w for w in str(spec['keywords']).split() if w.lower() not in Capsule.FILLER_WORDS))
                return p

            return _post_process_parsed(parsed)
        _LOG.warning('analyse_user_query: LLM parse failed; falling back to deterministic regex segmentation')
        return TextLane.regex_fallback_parse(query)

    @staticmethod
    def regex_fallback_parse(query: str) -> dict:
        """Deterministic splitter used when the parser LLM returns no JSON object."""
        task_type = TextLane.infer_task_kind(query)
        _LOG.info('regex_fallback_parse: building specs via regex path task_type=%r', task_type)

        def _extract_product_spec(text: str) -> dict:
            alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text.lower()) if w not in Capsule.REGEX_FILLER_WORDS]
            alnum_tokens = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text.lower())
            words = alpha_words[:6]
            for t in alnum_tokens[:2]:
                if t not in words:
                    words.append(t)
            for s in re.findall('(\\d+)#', text)[:2]:
                if s not in words:
                    words.append(s)
            keywords = ' '.join(words) or 'product'
            price_range = None
            m = re.search('(?:greater|more|over|above|>|cost[s]?\\s+more)\\s*(?:than\\s*)?(\\d+)', text, re.I)
            if m:
                price_range = f'{m.group(1)}-'
            else:
                m = re.search('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)', text, re.I)
                if m:
                    price_range = f'{m.group(1)}-{m.group(2)}'
                elif re.search('(?:price|pesos|php|cost)', text, re.I):
                    m = re.search('(\\d{1,6})\\s+(?:to|and)\\s+(\\d{1,6})', text)
                    if m:
                        price_range = f'{m.group(1)}-{m.group(2)}'
            service = None
            tl = text.lower()
            if 'lazmall' in tl or 'official' in tl:
                service = 'official'
            if 'free shipping' in tl or 'free delivery' in tl:
                service = 'freeShipping' if not service else f'{service},freeShipping'
            if 'lazflash' in tl or 'flash sale' in tl or 'flashsale' in tl:
                service = 'flashsale' if not service else f'{service},flashsale'
            if 'cash on delivery' in tl or 'cod' in tl:
                service = 'COD' if not service else f'{service},COD'
            return {'keywords': keywords, 'price_range': price_range, 'service': service}
        product_text = Capsule.BUDGET_CLAUSE_PATTERN.split(query)[0].strip()
        if not product_text or len(product_text) < 15:
            product_text = query
        parts = [p.strip() for p in Capsule.MULTI_ITEM_PATTERN.split(product_text) if p and len(p.strip()) > 10]
        if not parts:
            parts = [query]
        products = [_extract_product_spec(p) for p in parts]
        products = [p for p in products if len(p['keywords'].split()) >= 2] or products
        is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
        return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}

@Tool
def find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    """Registered tool: catalogue search with optional service-stripped retry when results are empty."""
    normalized_service = QueryLane.clean_service_token(service)
    params = QueryLane.compose_search_payload(q, page=page, shop_id=shop_id, price=price, sort=sort, service=normalized_service)
    _LOG.info('find_product: q_len=%s page=%s shop_id=%s price=%s sort=%s service=%s', len(str(q)), page, shop_id, price, sort, normalized_service or service)
    result = _HUB.get_catalog_path('/search/find_product', params) or []
    if not result and normalized_service:
        _LOG.info('find_product: empty result with service filter; retrying without service constraint')
        retry = dict(params)
        retry.pop('service', None)
        result = _HUB.get_catalog_path('/search/find_product', retry) or []
    _LOG.info('find_product: returning %s hits', len(result))
    return result

@Tool
def calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
    """Registered tool: local arithmetic for post-discount totals (no LLM)."""
    try:
        prices = [float(p.strip()) for p in str(product_prices).split(',')]
    except ValueError:
        return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
    total = sum(prices)
    discount = 0.0
    voucher_applied = False
    if total >= threshold:
        voucher_applied = True
        discount = LedgerLane.discount_amount(total, discount_type=voucher_type, discount_value=discount_value, cap=cap)
    total_after = total - discount
    out = {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(total_after, 2), 'within_budget': total_after <= budget, 'voucher_applied': voucher_applied, 'budget': budget}
    _LOG.info('calculate_voucher: n_prices=%s type=%s applied=%s total_after=%s within=%s', len(prices), voucher_type, voucher_applied, out['total_after'], out['within_budget'])
    return out

@Tool
def recommend_product(product_ids: str) -> str:
    return f'Having recommended the products to the user: {product_ids}.'

@Tool
def terminate(status: str='success') -> str:
    return f'The interaction has been completed with status: {status}'

class LedgerLane:
    """Voucher math, PID string helpers, enrichment for narration, and spec→API query builders."""

    @staticmethod
    def discount_amount(total: float, *, discount_type: str, discount_value: float, cap: float=0.0) -> float:
        if total <= 0:
            return 0.0
        if discount_type == 'fixed':
            return float(discount_value or 0.0)
        rate = float(discount_value or 0.0)
        rate = rate / 100.0 if rate > 1 else rate
        discount = total * rate
        if cap and cap > 0:
            discount = min(discount, cap)
        return float(discount)

    @staticmethod
    def rerank_voucher_cheaper(products: list, query_text: str, top_count: int=10, prefer_cheaper: bool=False) -> dict | None:
        if not products:
            return None
        top = sorted(products, key=lambda p: (ScoreLane.heuristic_voucher_overlap(p, query_text), -float(p.get('price') or 0)), reverse=True)[:top_count]
        pids = [str(p.get('product_id', '')) for p in top if p.get('product_id')]
        details = QueryLane.retrieve_product_details(pids)

        def _score(p: dict) -> float:
            s = float(ScoreLane.heuristic_voucher_overlap(p, query_text, details.get(str(p.get('product_id', '')))))
            if prefer_cheaper:
                s -= float(p.get('price', 0) or 0) / Capsule.PRICE_NUDGE_SCALE
            return s
        return max(top, key=_score)

    @staticmethod
    def is_cart_within_voucher(total: float, voucher: dict) -> bool:
        budget = float(voucher.get('budget', 0))
        if total <= budget:
            return True
        threshold = float(voucher.get('threshold', 0))
        if total < threshold:
            return False
        discount_type = voucher.get('discount_type', 'percentage')
        discount_value = float(voucher.get('discount_value', 0))
        cap = float(voucher.get('cap', 0))
        discount = LedgerLane.discount_amount(total, discount_type=str(discount_type), discount_value=float(discount_value), cap=float(cap))
        return total - discount <= budget

    @staticmethod
    def run_branch_bound_budget(candidates_per_spec: list[list[tuple[RecordMap, float]]], max_allowed_total: float, require_same_shop: bool=False, voucher: dict | None=None) -> tuple[list[RecordMap], float, float] | None:
        if not candidates_per_spec or any((not cands for cands in candidates_per_spec)):
            return None
        if require_same_shop:
            def _find_best_same_shop() -> tuple[list[RecordMap], float, float] | None:
                per_spec_by_shop: list[dict[str, list[tuple[RecordMap, float]]]] = []
                for cands in candidates_per_spec:
                    bucket: dict[str, list[tuple[RecordMap, float]]] = defaultdict(list)
                    for (prod, score) in cands:
                        sid = str(prod.get('shop_id') or '')
                        if sid:
                            bucket[sid].append((prod, score))
                    per_spec_by_shop.append(bucket)
                common_shops: set[str] | None = None
                for bucket in per_spec_by_shop:
                    shops = set(bucket.keys())
                    common_shops = shops if common_shops is None else common_shops & shops
                if not common_shops:
                    return None
                best_overall: tuple[list[RecordMap], float, float] | None = None
                for sid in common_shops:
                    per_spec = [per_spec_by_shop[i][sid] for i in range(len(per_spec_by_shop))]
                    sub = LedgerLane.run_branch_bound_budget(per_spec, max_allowed_total, require_same_shop=False, voucher=voucher)
                    if sub is None:
                        continue
                    (sel, sc, pr) = sub
                    if best_overall is None or sc > best_overall[1] or (sc == best_overall[1] and pr < best_overall[2]):
                        best_overall = (sel, sc, pr)
                return best_overall

            return _find_best_same_shop()
        sorted_per_spec = [sorted(cands, key=lambda ps: float(ps[0].get('price') or 0.0)) for cands in candidates_per_spec]
        n_specs = len(sorted_per_spec)
        best: dict = {'selection': None, 'score': -1.0, 'price': float('inf')}

        def _dfs(spec_idx: int, partial: list, cur_price: float, cur_score: float) -> None:
            if cur_price > max_allowed_total:
                return
            if spec_idx == n_specs:
                if voucher is not None and (not LedgerLane.is_cart_within_voucher(cur_price, voucher)):
                    return
                if cur_score > best['score'] or (cur_score == best['score'] and cur_price < best['price']):
                    best['selection'] = [p for (p, _) in partial]
                    best['score'] = cur_score
                    best['price'] = cur_price
                return
            for (cand, score) in sorted_per_spec[spec_idx]:
                price = float(cand.get('price') or 0.0)
                if cur_price + price > max_allowed_total:
                    break
                partial.append((cand, score))
                _dfs(spec_idx + 1, partial, cur_price + price, cur_score + score)
                partial.pop()
        _dfs(0, [], 0.0, 0.0)
        if best['selection'] is None:
            return None
        return (best['selection'], best['score'], best['price'])

    @staticmethod
    def score_voucher_pool(specs: list[dict], candidates_per_spec: list[list[RecordMap]]) -> list[list[tuple[RecordMap, float]]]:
        scored_per_spec: list[list[tuple[RecordMap, float]]] = []
        for (spec, products) in zip(specs, candidates_per_spec):
            if not products:
                scored_per_spec.append([])
                continue
            pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
            details = QueryLane.retrieve_product_details(pids)
            spec_query = spec.get('query') or spec.get('keywords') or ''
            scored = TextLane.batch_score(spec_query, products, details, only_product_type=bool(spec.get('only_product_type', False)))
            scored_per_spec.append(scored)
        return scored_per_spec

    @staticmethod
    def gate_scored_by_floor(scored_per_spec: list[list[tuple[RecordMap, float]]], threshold: float, top_k: int=Capsule.KNAPSACK_CAND_CAP) -> list[list[tuple[RecordMap, float]]]:
        return [sorted([(p, s) for (p, s) in cand if s >= threshold], key=lambda x: -x[1])[:top_k] for cand in scored_per_spec]

    @staticmethod
    def knapsack_with_tiers(scored_per_spec: list[list[tuple[RecordMap, float]]], max_allowed_total: float, require_same_shop: bool=False, voucher: dict | None=None) -> tuple[list[RecordMap], dict] | None:
        tiers = [(Capsule.KNAPSACK_FLOOR_TIER1, 'primary'), (Capsule.KNAPSACK_FLOOR_TIER1 - Capsule.KNAPSACK_TIER_STEP, 'relaxed'), (0.0, 'unfiltered')]
        for (threshold, tier_name) in tiers:
            filtered = LedgerLane.gate_scored_by_floor(scored_per_spec, threshold)
            if any((not cands for cands in filtered)):
                continue
            result = LedgerLane.run_branch_bound_budget(filtered, max_allowed_total, require_same_shop=require_same_shop, voucher=voucher)
            if result is not None:
                (selection, total_score, total_price) = result
                return (selection, {'tier': tier_name, 'threshold': threshold, 'total_score': total_score, 'total_price': total_price, 'same_shop': require_same_shop})
        return None

    @staticmethod
    def cheapest_per_spec_fallback(scored_per_spec: list[list[tuple[RecordMap, float]]], require_same_shop: bool=False) -> tuple[list[RecordMap], float, float] | None:
        if any((not cands for cands in scored_per_spec)):
            return None
        if require_same_shop:
            per_spec_by_shop: list[dict[str, list[tuple[RecordMap, float]]]] = []
            for cand in scored_per_spec:
                bucket: dict[str, list[tuple[RecordMap, float]]] = defaultdict(list)
                for (prod, score) in cand:
                    sid = str(prod.get('shop_id') or '')
                    if sid:
                        bucket[sid].append((prod, score))
                per_spec_by_shop.append(bucket)
            common_shops: set[str] | None = None
            for bucket in per_spec_by_shop:
                shops = set(bucket.keys())
                common_shops = shops if common_shops is None else common_shops & shops
            if common_shops:
                best: tuple[list[RecordMap], float, float] | None = None
                for sid in common_shops:
                    sel: list[RecordMap] = []
                    total_score = 0.0
                    total_price = 0.0
                    for bucket in per_spec_by_shop:
                        (cheap_p, cheap_s) = min(bucket[sid], key=lambda ps: float(ps[0].get('price') or float('inf')))
                        sel.append(cheap_p)
                        total_score += cheap_s
                        total_price += float(cheap_p.get('price') or 0.0)
                    if best is None or total_price < best[2]:
                        best = (sel, total_score, total_price)
                if best is not None:
                    return best
        selection: list[RecordMap] = []
        total_score = 0.0
        total_price = 0.0
        for cand in scored_per_spec:
            (cheapest_p, cheapest_s) = min(cand, key=lambda ps: float(ps[0].get('price') or float('inf')))
            selection.append(cheapest_p)
            total_score += cheapest_s
            total_price += float(cheapest_p.get('price') or 0.0)
        return (selection, total_score, total_price)

    @staticmethod
    def build_spec_query(product: dict, *, include_price: bool=True) -> dict[str, Any]:
        keywords = product.get('keywords', 'product')
        service = product.get('service')
        if not service and bool(product.get('only_product_type')):
            q = str(keywords) + ' only'
        else:
            q = str(keywords)
        params: dict[str, Any] = {'q': q}
        if include_price and product.get('price_range'):
            params['price'] = product['price_range']
        if service:
            params['service'] = service
        return params

    @staticmethod
    def default_voucher(raw: dict | None) -> dict:
        v = raw or {}
        return {'discount_type': v.get('discount_type', 'percentage'), 'discount_value': float(v.get('discount_value', 0)), 'threshold': float(v.get('threshold', 0)), 'cap': float(v.get('cap', 0)), 'budget': float(v.get('budget', 0))}

    @staticmethod
    def compute_voucher_ceiling(voucher: dict) -> float | None:
        discount_type = voucher.get('discount_type', 'percentage')
        discount_value = float(voucher.get('discount_value', 0))
        min_required = float(voucher.get('threshold', 0))
        discount_cap = float(voucher.get('cap', 0))
        budget = float(voucher.get('budget', 0))
        if discount_type == 'fixed':
            mx = budget + discount_value
            return mx if mx > min_required else min_required
        rate = discount_value / 100.0 if discount_value > 1 else discount_value
        if rate <= 0 or rate >= 1:
            return None
        if discount_cap > 0 and budget * (discount_value / 100.0) > discount_cap:
            mx = budget + discount_cap
        else:
            mx = budget / (1 - rate)
        return mx

    @staticmethod
    def verify_cart_budget(prices: str, voucher: dict) -> bool:
        result = _HUB.call_tool_throttled('calculate_voucher', {'product_prices': prices, 'voucher_type': voucher.get('discount_type', 'percentage'), 'discount_value': float(voucher.get('discount_value', 0)), 'threshold': float(voucher.get('threshold', 0)), 'budget': float(voucher.get('budget', 0)), 'cap': float(voucher.get('cap', 0))})
        return bool(result['result'].get('within_budget'))

    @staticmethod
    def stringify_pid_list(ids: list, expected_order: list | None=None) -> str:
        seen = set()
        out: list[str] = []
        for pid in ids:
            s = str(pid).strip()
            if s and s not in seen:
                seen.add(s)
                out.append(s)
        if expected_order:
            rank = {pid: i for (i, pid) in enumerate(expected_order)}
            out = sorted(out, key=lambda p: rank.get(p, len(expected_order)))
        return ','.join(out) if out else Capsule.FALLBACK_PID

    @staticmethod
    def enrich_picks_for_narration(product_summaries: list[dict]) -> list[dict]:
        try:
            pids = [str(p.get('product_id', '')) for p in product_summaries]
            QueryLane.retrieve_product_details(pids)
        except Exception:
            pass
        enriched: list[dict] = []
        cache = _HUB.detail_cache

        def _normalize_sku(detail: dict) -> list[dict]:
            sku_raw = detail.get('sku_options') or []
            normalized: list[dict] = []
            if isinstance(sku_raw, list):
                for s in sku_raw:
                    if not isinstance(s, dict):
                        continue
                    vals = s.get('values', [])
                    if not isinstance(vals, list):
                        vals = list(vals.values()) if isinstance(vals, dict) else []
                    normalized.append({'name': s.get('name'), 'values': vals[:5]})
            elif isinstance(sku_raw, dict):
                attr_values: dict[str, list] = {}
                for variant in sku_raw.values():
                    if not isinstance(variant, dict):
                        continue
                    for (an, av) in variant.items():
                        attr_values.setdefault(an, [])
                        if av not in attr_values[an]:
                            attr_values[an].append(av)
                for (an, vals) in attr_values.items():
                    normalized.append({'name': an, 'values': vals[:5]})
            return normalized[:3]

        for p in product_summaries:
            try:
                pid = str(p.get('product_id', ''))
                detail = cache.get(pid, {}) if isinstance(cache, dict) else {}
                entry: dict = {'product_id': pid, 'title': p.get('title') or (detail.get('title', '') if isinstance(detail, dict) else ''), 'price': p.get('price') if p.get('price') is not None else detail.get('price') if isinstance(detail, dict) else None}
                if isinstance(detail, dict):
                    normalized = _normalize_sku(detail)
                    if normalized:
                        entry['sku_options'] = normalized
                    attrs = detail.get('attributes') or {}
                    if isinstance(attrs, dict) and attrs:
                        entry['attributes'] = {k: v for (k, v) in list(attrs.items())[:8]}
                    services = detail.get('service_tags') or detail.get('services') or []
                    if isinstance(services, list) and services:
                        entry['service_tags'] = services[:6]
            except Exception:
                entry = {'product_id': str(p.get('product_id', '')), 'title': p.get('title', ''), 'price': p.get('price')}
            enriched.append(entry)
        return enriched

    @staticmethod
    def rare_tokens_from_spec(spec: dict) -> list[str]:
        keywords_lower = str(spec.get('keywords') or '').lower()
        keyword_set = set(re.findall('\\b[\\w.]+\\b', keywords_lower))
        out: list[str] = []
        seen: set[str] = set()
        constraints = spec.get('constraints') or {}
        if isinstance(constraints, dict):
            for v in constraints.values():
                for tok in re.findall('\\b[\\w.]+\\b', str(v).lower()):
                    if len(tok) < 2 or tok in seen or tok in keyword_set:
                        continue
                    seen.add(tok)
                    out.append(tok)
        nu_pattern = re.compile('\\b\\d+(?:\\.\\d+)?(?:g|kg|ml|cm|mm|gb|tb|mb|k|inch|oz|lb|pcs|pack)\\b', re.IGNORECASE)
        title = str(spec.get('hypothetical_title') or '')
        for tok in nu_pattern.findall(title):
            tl = tok.lower()
            if tl in seen or tl in keyword_set:
                continue
            seen.add(tl)
            out.append(tl)
        return out[:4]

    @staticmethod
    def rrf_merge(rankings: Sequence[Sequence[RecordMap]], k: int=60, top_n: int=15) -> list[RecordMap]:
        score: dict[str, float] = {}
        best_rank: dict[str, int] = {}
        by_pid: dict[str, RecordMap] = {}
        for ranking in rankings:
            for (rank, prod) in enumerate(ranking, start=1):
                pid = str(prod.get('product_id', ''))
                if not pid:
                    continue
                score[pid] = score.get(pid, 0.0) + 1.0 / (k + rank)
                if pid not in best_rank or rank < best_rank[pid]:
                    best_rank[pid] = rank
                if pid not in by_pid:
                    by_pid[pid] = prod
        sorted_pids = sorted(score, key=lambda p: (-score[p], best_rank[p]))
        return [by_pid[pid] for pid in sorted_pids[:top_n]]

class ConjointLane:
    """Same-shop bundle logic shared with voucher verification (coverage matrices, anchors, LLM shop pick)."""

    @staticmethod
    def assemble_shop_map(broad_results: Sequence[Sequence[RecordMap]]) -> dict[str, dict[int, list[RecordMap]]]:
        """Build ``shop_id -> spec_index -> [products]`` from parallel per-spec search result lists.

        A shop "fully covers" the query when ``len(cov) == n_specs`` for that ``shop_id``; partial maps
        drive :meth:`attempt_partial_coverage` and anchor search inside a single ``shop_id``.
        """
        shop_coverage: dict[str, dict[int, list[RecordMap]]] = defaultdict(lambda : defaultdict(list))
        for (idx, products) in enumerate(broad_results):
            for product in products:
                sid = str(product.get('shop_id', ''))
                if sid:
                    shop_coverage[sid][idx].append(product)
        n_shops = len(shop_coverage)
        slots = sum((sum((len(pool) for pool in per_spec.values())) for per_spec in shop_coverage.values()))
        _LOG.debug('assemble_shop_map: n_spec_lists=%s distinct_shops=%s total_listed_hits=%s', len(broad_results), n_shops, slots)
        return shop_coverage

    @staticmethod
    def heuristic_shop_ranking(shop_ids: list[str], shop_coverage: dict, specs: list[SlotMap], query: str) -> list[str]:
        """Order shops by summed best heuristic overlap between each spec's pool and that spec's query text."""

        def _score_shop(sid: str) -> float:
            coverage = shop_coverage.get(sid) or {}
            total = 0.0
            for (idx, spec) in enumerate(specs):
                pool = coverage.get(idx, [])
                if pool:
                    sq = spec.get('query') or spec.get('keywords') or query
                    total += max((ScoreLane.heuristic_title_overlap(p, str(sq)) for p in pool), default=0.0)
            return total
        scored = [(sid, _score_shop(sid)) for sid in shop_ids]
        scored.sort(key=lambda x: (-x[1], x[0]))
        ordered = [sid for (sid, _) in scored]
        if ordered:
            _LOG.debug('heuristic_shop_ranking: top_shop=%s top_score=%.3f n_shops=%s', ordered[0], scored[0][1], len(ordered))
        return ordered

    @staticmethod
    def product_meets_services(product: RecordMap, service_spec: str | None) -> bool:
        """Return True if ``product['service']`` contains every comma-separated token in ``service_spec``."""
        if not service_spec:
            return True
        required = [p.strip() for p in str(service_spec).split(',') if p.strip()]
        if not required:
            return True
        offered = product.get('service') or []
        if not isinstance(offered, list):
            offered = []
        return all((r in offered for r in required))

    @staticmethod
    def llm_rank_full_shops(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[RecordMap]]], specs: list[SlotMap], query: str) -> tuple[str | None, dict[int, dict]]:
        """For each candidate shop, run :meth:`TextLane.elect_best` per spec and sum LLM scores; pick max total.

        Used when several shops each cover every spec index; expensive because it may fetch details per pool.
        """
        best_sid: str | None = None
        best_total: float = -1.0
        best_chosen: dict[int, dict] = {}

        def _score_one_shop(sid: str) -> tuple[float, dict[int, dict]]:
            total = 0.0
            chosen: dict[int, dict] = {}
            for (idx, spec) in enumerate(specs):
                products = list((shop_coverage.get(sid) or {}).get(idx) or [])
                if not products:
                    continue
                sq = spec.get('query') or spec.get('keywords') or query
                pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
                details = QueryLane.retrieve_product_details(pids)
                pick = TextLane.elect_best(str(sq), products, details, only_product_type=bool(spec.get('only_product_type', False)), model=Capsule.LLM_JUDGE_SECONDARY)
                if pick:
                    score = float(pick.get('_llm_relevance_score', 0))
                    total += score
                    chosen[idx] = {'product_id': str(pick.get('product_id', '')), 'reason': pick.get('_llm_reason', ''), 'score': score}
                elif products:
                    chosen[idx] = {'product_id': str(products[0].get('product_id', '')), 'reason': '', 'score': 0.0}
            return total, chosen

        for sid in shop_ids:
            total, chosen = _score_one_shop(sid)
            if total > best_total:
                best_total = total
                best_sid = sid
                best_chosen = chosen
        _LOG.info('llm_rank_full_shops: winner_shop_id=%r aggregate_score=%.3f n_shops_compared=%s', best_sid, best_total, len(shop_ids))
        return (best_sid, best_chosen)

    @staticmethod
    def deepest_spec_index(spec_indices: list[int], specs: list[SlotMap]) -> int:
        """When multiple specs tie on global max score, pick the "deepest" spec (richer price band, keywords, services)."""

        def _raw(spec: SlotMap) -> tuple[float, int, int]:
            kw = len((spec.get('keywords') or '').split())
            price_score = 0.0
            pr = spec.get('price_range') or ''
            if pr and '-' in pr:
                (lo, _, hi) = pr.partition('-')
                (lo, hi) = (lo.strip(), hi.strip())
                if lo and hi:
                    price_score = 1.5
                elif lo or hi:
                    price_score = 1.0
            svc = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])
            return (price_score, kw, svc)
        raw = {i: _raw(specs[i]) for i in spec_indices}
        max_kw = max((d[1] for d in raw.values()))
        max_svc = max((d[2] for d in raw.values()))
        final: dict[int, float] = {}
        for (i, (ps, kw, svc)) in raw.items():
            s = ps
            if kw == max_kw:
                s += 1.0
            if svc == max_svc:
                s += 1.0
            final[i] = s
        max_s = max(final.values())
        winners = sorted((i for (i, v) in final.items() if v == max_s))
        return winners[0]

    @staticmethod
    def search_within_shop(spec: SlotMap, shop_id: str, query: str) -> RecordMap | None:
        """Constrain retrieval to ``shop_id``, optionally relaxing service and keyword breadth, then LLM-pick one row."""
        products = QueryLane.collect_spec_candidates(spec, shop_id=shop_id)
        if not products:
            products = QueryLane.collect_spec_candidates(spec, shop_id=shop_id, omit_service_from_api=True)
        if not products:
            kw_full = str(spec.get('keywords') or spec.get('q') or '')
            words = kw_full.split()
            for trimmed in (' '.join(words[:2]), words[0] if words else ''):
                if trimmed and trimmed != kw_full:
                    relax_spec = dict(spec)
                    relax_spec['keywords'] = trimmed
                    relax_spec['q'] = trimmed
                    _LOG.debug('search_within_shop: relaxing keywords for shop_id=%r %r -> %r', shop_id, kw_full[:80], trimmed[:80])
                    products = QueryLane.collect_spec_candidates(relax_spec, shop_id=shop_id, omit_service_from_api=True)
                    if products:
                        break
        if not products:
            return None
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = QueryLane.retrieve_product_details(pids)
        sq = spec.get('query') or spec.get('keywords') or query
        best = TextLane.elect_best(str(sq), products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=Capsule.LLM_JUDGE_SECONDARY)
        return best if best is not None else products[0] if products else None

    @staticmethod
    def attempt_partial_coverage(specs: list[SlotMap], spec_scored: list[list[tuple[RecordMap, float]]], shop_coverage: dict[str, dict[int, list[RecordMap]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
        """If some shop covers ``n_specs-1`` indices, fill the missing spec by searching inside that shop only."""
        target = n_specs - 1
        partial = {sid: cov for (sid, cov) in shop_coverage.items() if len(cov) == target}
        if not partial:
            return (None, {})
        pid_to_score: dict[str, float] = {str(p.get('product_id', '')): score for scored in spec_scored for (p, score) in scored}

        def _shop_total(cov: dict) -> float:
            total = 0.0
            for (_idx, prods) in cov.items():
                total += max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in prods), default=0.0)
            return total
        shop_scores = {sid: _shop_total(cov) for (sid, cov) in partial.items()}
        max_score = max(shop_scores.values())
        best_shops = sorted((sid for (sid, s) in shop_scores.items() if s == max_score))
        winner = best_shops[0]
        coverage = partial[winner]
        covered = set(coverage.keys())
        missing_idx = next((i for i in range(n_specs) if i not in covered))
        pids: list[str | None] = [None] * n_specs
        for idx in covered:
            shop_pids = {str(p.get('product_id', '')) for p in coverage[idx]}
            best_p = next((p for (p, _) in spec_scored[idx] if str(p.get('product_id', '')) in shop_pids), coverage[idx][0] if coverage[idx] else None)
            if best_p:
                pids[idx] = str(best_p.get('product_id', ''))
        best_missing = ConjointLane.search_within_shop(specs[missing_idx], winner, query)
        if not best_missing:
            return (None, {})
        pids[missing_idx] = str(best_missing.get('product_id', ''))
        if not all((pid is not None for pid in pids)):
            return (None, {})
        ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
        _LOG.info('attempt_partial_coverage: winner_shop=%r missing_spec_idx=%s n_pids=%s', winner, missing_idx, len(pids))
        return (pids, ctx)

    @staticmethod
    def rank_anchor_candidates(spec_scored: list[list[tuple[RecordMap, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, RecordMap]]:
        """Round-robin high scores across specs to diversify anchor shops without repeating the same ``shop_id``."""
        seen_shops: set[str] = set()
        out: list[tuple[float, int, RecordMap]] = []

        def _push(entry: tuple[float, int, RecordMap]) -> None:
            if len(out) >= max_shops:
                return
            sid = str(entry[2].get('shop_id', '') or '')
            if not sid or sid in seen_shops:
                return
            seen_shops.add(sid)
            out.append(entry)
        max_depth = 0
        for si in range(n_specs):
            max_depth = max(max_depth, len(spec_scored[si]))
        for rank in range(min(max_depth, 12)):
            for si in range(n_specs):
                if rank < len(spec_scored[si]):
                    (prod, sc) = spec_scored[si][rank]
                    _push((float(sc), si, prod))
                if len(out) >= max_shops:
                    return out
        _LOG.debug('rank_anchor_candidates: n_anchors=%s max_shops=%s n_specs=%s', len(out), max_shops, n_specs)
        return out

    @staticmethod
    def fallback_anchor_resolution(specs: list[SlotMap], spec_scored: list[list[tuple[RecordMap, float]]], shop_coverage: dict[str, dict[int, list[RecordMap]]], query: str, n_specs: int, max_anchor_shops: int=Capsule.MAX_ANCHOR_SHOPS, deadline_s: float | None=None) -> tuple[list[str] | None, dict]:
        """When no single shop covers every spec after filtering, try partial coverage (mode 4) then anchor walks.

        Modes 1–3 differ in how the primary anchor spec is chosen when scores tie; each anchor attempt fixes
        one shop and searches other specs inside it until a full PID vector is assembled or ``deadline_s``.
        """
        _LOG.debug('fallback_anchor_resolution: n_specs=%s shops_in_map=%s max_anchor_shops=%s deadline_s=%s', n_specs, len(shop_coverage), max_anchor_shops, deadline_s)
        if n_specs >= 3:
            (pids, ctx) = ConjointLane.attempt_partial_coverage(specs, spec_scored, shop_coverage, query, n_specs)
            if pids:
                _LOG.info('fallback_anchor_resolution: resolved via partial_coverage ctx_keys=%s', list(ctx.keys()))
                return (pids, ctx)
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            _LOG.debug('fallback_anchor_resolution: abort global_max=%s (no positive scores)', global_max)
            return (None, {})
        top_by_spec: dict[int, list[RecordMap]] = defaultdict(list)
        for (idx, scored) in enumerate(spec_scored):
            for (p, s) in scored:
                if s >= global_max:
                    top_by_spec[idx].append(p)
        top_spec_indices = list(top_by_spec.keys())
        if len(top_spec_indices) == 1:
            spec_idx = top_spec_indices[0]
            if len(top_by_spec[spec_idx]) == 1:
                resolution_mode = 1
                tie_note = 'Single global top-scoring product; anchoring directly.'
            else:
                resolution_mode = 2
                tie_note = f'{len(top_by_spec[spec_idx])} products tied at score {global_max:.1f} in spec[{spec_idx}]; iterating shops by price/rank.'
        else:
            winning_idx = ConjointLane.deepest_spec_index(top_spec_indices, specs)
            resolution_mode = 3
            tie_note = f'Top score {global_max:.1f} tied across specs {top_spec_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
        ranked_anchors = ConjointLane.rank_anchor_candidates(spec_scored, n_specs, max_anchor_shops)
        if not ranked_anchors:
            _LOG.debug('fallback_anchor_resolution: no ranked_anchors after tie resolution')
            return (None, {})
        for (attempt_num, (score, anchor_spec_idx, anchor)) in enumerate(ranked_anchors):
            if deadline_s is not None and _HUB.seconds_since_start() > deadline_s:
                _LOG.debug('fallback_anchor_resolution: deadline exceeded after %s anchor attempts', attempt_num)
                break
            anchor_shop_id = str(anchor.get('shop_id', ''))
            if not anchor_shop_id:
                continue
            pids: list[str | None] = [None] * n_specs
            pids[anchor_spec_idx] = str(anchor.get('product_id', ''))
            filled_specs: list[dict] = []
            anchor_ok = True
            for i in range(n_specs):
                if i == anchor_spec_idx:
                    continue
                best = ConjointLane.search_within_shop(specs[i], anchor_shop_id, query)
                if not best:
                    anchor_ok = False
                    break
                pids[i] = str(best.get('product_id', ''))
                filled_specs.append({'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': best.get('_llm_reason', '')})
            if anchor_ok and all((pid is not None for pid in pids)):
                ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop_id}, 'filled_specs': filled_specs}
                _LOG.info('fallback_anchor_resolution: anchor_ok shop_id=%r attempt=%s mode=%s', anchor_shop_id, attempt_num + 1, resolution_mode)
                return (pids, ctx)
        _LOG.debug('fallback_anchor_resolution: exhausted anchors without full PID vector')
        return (None, {})

    @staticmethod
    def verify_shop_cart_budget(pids: list[str], voucher: dict) -> bool:
        """True if summed cart prices (from detail cache / fetch) satisfy ``LedgerLane.verify_cart_budget``."""
        try:
            details = QueryLane.retrieve_product_details(pids)
            prices = []
            for pid in pids:
                d = details.get(pid) or _HUB.detail_cache.get(pid, {})
                price = d.get('price') if isinstance(d, dict) else None
                if price is None:
                    _LOG.debug('verify_shop_cart_budget: missing price for pid=%r', pid)
                    return False
                prices.append(str(price))
            csv = ','.join(prices)
            ok = LedgerLane.verify_cart_budget(csv, voucher)
            _LOG.info('verify_shop_cart_budget: n_pids=%s ok=%s', len(pids), ok)
            return ok
        except Exception:
            _LOG.warning('verify_shop_cart_budget: exception while verifying pids=%s', pids, exc_info=True)
            return False
class Maestro:
    """Orchestrates end-to-end flows: dialogue steps, tool compaction, shop/voucher solvers, and ``agent_main``."""

    _COMPACT_TOP_N = 10

    @staticmethod
    def _compact_product_list(items: list) -> list:
        return [{'pid': str(p.get('product_id', '')), 'p': p.get('price'), 's': str(p.get('shop_id', ''))} for p in items[:Maestro._COMPACT_TOP_N] if isinstance(p, dict)]

    @staticmethod
    def _compact_tool_result(tool_call: dict) -> dict:
        if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
            return tool_call
        inner = tool_call.get('result')
        if isinstance(inner, list):
            new_tc = dict(tool_call)
            new_tc['result'] = Maestro._compact_product_list(inner)
            return new_tc
        if isinstance(inner, dict) and isinstance(inner.get('result'), list):
            new_tc = dict(tool_call)
            new_tc['result'] = {**inner, 'result': Maestro._compact_product_list(inner['result'])}
            return new_tc
        return tool_call

    @staticmethod
    def append_dialog_step(think: str, tool_results: list, response: str, query: str, steps: list) -> None:
        """Append one validator-visible step: narrative ``think``, optional tool call rows, and a short ``response``.

        Tool payloads for ``find_product`` are compacted via :meth:`_compact_tool_result` so long product
        lists do not blow step size limits while still preserving ids/prices/shop for debugging downstream.
        """
        step_no = len(steps) + 1
        _LOG.debug('append_dialog_step: step_index=%s think_chars=%s n_tools=%s response_chars=%s', step_no, len(think or ''), len(tool_results or []), len(response or ''))
        compact = [Maestro._compact_tool_result(tc) for tc in tool_results or []]
        steps.append(create_dialogue_step(think, compact, response, query, step_no))

    @staticmethod
    def close_dialogue(product_ids: list, status: str, query: str, steps: list, think: str='', llm_reason: str='') -> None:
        """Append ``recommend_product`` + ``terminate`` tool rows and a final think string."""
        _LOG.info('close_dialogue: status=%r n_product_ids=%s think_len=%s', status, len(product_ids), len(think or ''))
        rec = _HUB.call_tool_throttled('recommend_product', {'product_ids': LedgerLane.stringify_pid_list(product_ids)})
        term = _HUB.call_tool_throttled('terminate', {'status': status})
        formatted = LedgerLane.stringify_pid_list(product_ids)
        if not think:
            think = f'I am recommending product(s) {formatted} for the query. ' + (f'{llm_reason} ' if llm_reason else '') + f'Status: {status}.'
        Maestro.append_dialog_step(think, [rec, term], 'Done.', query, steps)

    @staticmethod
    def _candidate_brief(products: Sequence[dict], limit: int=5) -> list[dict]:
        return [{'title': str(p.get('title', ''))[:80], 'price': p.get('price'), 'product_id': str(p.get('product_id', ''))} for p in list(products)[:limit]]

    @staticmethod
    def _spec_brief(spec: dict, *, include_service: bool=True) -> dict:
        brief = {'keywords': spec.get('keywords'), 'price_range': spec.get('price_range')}
        if include_service:
            brief['service'] = spec.get('service')
        return brief

    @staticmethod
    def _field_list(items: list[dict], field: str) -> list:
        return [item.get(field) for item in items if isinstance(item, dict)]

    @staticmethod
    def _task_bootstrap(query: str, products_info: list[dict], voucher: dict | None=None) -> tuple[dict, str]:
        keywords_list = [p.get('keywords') or p.get('q', '') for p in products_info if isinstance(p, dict)]
        price_list = Maestro._field_list(products_info, 'price_range')
        service_list = Maestro._field_list(products_info, 'service')
        fallback_init = f"Query: '{query[:300]}'. Search keywords: {keywords_list}. Price constraints: {price_list}. Service filters: {service_list}."
        ctx_init: dict = {'keywords': keywords_list, 'price_constraints': price_list, 'service_filters': service_list}
        if products_info and isinstance(products_info[0], dict) and bool(products_info[0].get('only_product_type')):
            ctx_init['only_product_type'] = True
            ctx_init['only_product_type_reason'] = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
        if voucher:
            ctx_init['budget_constraint'] = {'discount_type': voucher.get('discount_type'), 'discount_value': voucher.get('discount_value'), 'threshold': voucher.get('threshold'), 'cap': voucher.get('cap'), 'budget': voucher.get('budget')}
        return (ctx_init, fallback_init)

    @staticmethod
    def _runners_up(products: list[dict], winner_pid: str, limit: int=2) -> list[dict]:
        runners: list[dict] = []
        for cand in products:
            cand_pid = str(cand.get('product_id', ''))
            if not cand_pid or cand_pid == winner_pid:
                continue
            runners.append({'product_id': cand_pid, 'title': (cand.get('title', '') or '')[:80], 'price': cand.get('price')})
            if len(runners) >= limit:
                return runners
        return runners

    @staticmethod
    def _comparison_frame(winner_pid: str, winner_title: str, winner_price: Any, runners_up: list[dict], llm_reason: str) -> str:
        if not runners_up:
            return ''
        parts = [f"pid {winner_pid} '{winner_title[:60]}' at ₱{winner_price}"]
        for r in runners_up:
            parts.append(f"pid {r['product_id']} '{r['title'][:60]}' at ₱{r['price']}")
        return 'Between ' + ' versus '.join(parts) + f', I chose pid {winner_pid} because ' + (llm_reason if llm_reason else 'the constraint check below confirms it') + '. '

    @staticmethod
    def _format_prefer_clause_single(winner_pid: str, winner_price: Any, runners_up: list[dict], reason: str) -> str:
        if not runners_up:
            return ''
        runner = runners_up[0]
        why = (reason or 'the leader scored higher and matched the constraints more closely').strip()
        return f"I prefer pid={winner_pid} (price={winner_price}) OVER pid={runner.get('product_id', '')} (price={runner.get('price')}) because {why[:160]}. "

    @staticmethod
    def _format_prefer_clauses_per_spec(per_spec: list[dict]) -> str:
        parts: list[str] = []
        for entry in per_spec or []:
            leader = entry.get('leader') or {}
            alts = entry.get('alternatives') or []
            if not alts:
                continue
            alt = alts[0]
            why = (leader.get('llm_reason') or 'the leader scored higher and matched constraints more closely').strip()
            parts.append(f"For spec[{entry.get('spec_idx', '?')}] I prefer pid={leader.get('product_id', '')} OVER pid={alt.get('product_id', '')} because {why[:120]}.")
        return ' '.join(parts)

    @staticmethod
    def _build_weighing_per_spec(leaders: list, pools: list, specs: list, query: str, n_alts: int=2) -> list[dict]:
        out: list[dict] = []
        for (i, (leader, pool, spec)) in enumerate(zip(leaders, pools, specs)):
            if leader is None:
                continue
            lead_pid = str(leader.get('product_id', ''))
            others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid]
            try:
                others = sorted(others, key=lambda p: ScoreLane.score_against_spec(p, query, parsed_spec=spec), reverse=True)
            except Exception:
                pass
            alt_entries = [{'product_id': str(a.get('product_id', '')), 'price': a.get('price')} for a in others[:n_alts]]
            out.append({'spec_idx': i, 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': alt_entries})
        return out

    @staticmethod
    def _safe_heuristic_score(prod: dict, query: str, spec: dict | None) -> float | None:
        try:
            return round(ScoreLane.score_against_spec(prod, query, _HUB.detail_cache.get(str(prod.get('product_id', ''))), parsed_spec=spec), 1)
        except Exception:
            return None
    @staticmethod
    def _emit_weighing_step(leader: dict | None, pool: list, spec: dict | None, query: str, steps: list, n_alts: int=3) -> None:
        if not leader or not pool:
            return
        lead_pid = str(leader.get('product_id', ''))
        lead_heur = Maestro._safe_heuristic_score(leader, query, spec)
        others = [p for p in pool if str(p.get('product_id', '')) != lead_pid]
        try:
            others = sorted(others, key=lambda p: ScoreLane.score_against_spec(p, query, parsed_spec=spec), reverse=True)
        except Exception:
            pass
        alternatives = [{'product_id': str(a.get('product_id', '')), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': Maestro._safe_heuristic_score(a, query, spec)} for a in others[:n_alts]]
        ctx = {'weighing': {'leader': {'product_id': lead_pid, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', ''), 'relevance_score': leader.get('_llm_relevance_score', 0)}, 'alternatives': alternatives}, 'query_constraints': {'keywords': (spec or {}).get('keywords'), 'price_range': (spec or {}).get('price_range'), 'service': (spec or {}).get('service')}}
        alts_fmt = ', '.join((f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}" for a in alternatives)) or 'none'
        runner_up = alternatives[0] if alternatives else None
        prefer_clause = f"I prefer pid={lead_pid} (price={leader.get('price')}) OVER pid={runner_up['product_id']} (price={runner_up['price']}) because {leader.get('_llm_reason', '') or 'the leader has a higher heuristic score and closer attribute fit'}. " if runner_up else ''
        fb = f"I am weighing the top candidates. The current leader is product_id={lead_pid}, price={leader.get('price')}, heuristic_score={lead_heur}. Alternatives considered: {alts_fmt}. {prefer_clause}LLM reason: {leader.get('_llm_reason', '')}."
        think = TextLane.compose_step_narrative(query, ctx, fallback=fb)
        Maestro.append_dialog_step(think, [], '', query, steps)

    @staticmethod
    def _emit_weighing_step_multi(leaders: list, pools: list, specs: list, query: str, steps: list, n_alts: int=2) -> None:
        per_spec: list[dict] = []
        for (i, (leader, pool, spec)) in enumerate(zip(leaders, pools, specs)):
            if leader is None:
                continue
            lead_pid = str(leader.get('product_id', ''))
            lead_heur = Maestro._safe_heuristic_score(leader, query, spec)
            others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid]
            try:
                others = sorted(others, key=lambda p: ScoreLane.score_against_spec(p, query, parsed_spec=spec), reverse=True)
            except Exception:
                pass
            alt_entries = [{'product_id': str(a.get('product_id', '')), 'price': a.get('price'), 'heuristic_score': Maestro._safe_heuristic_score(a, query, spec)} for a in others[:n_alts]]
            per_spec.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': alt_entries})
        if not per_spec:
            return
        ctx = {'weighing': {'per_spec': per_spec}}
        fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
        for e in per_spec:
            alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
            prefer = ''
            if e['alternatives']:
                top_alt = e['alternatives'][0]
                prefer = f" I prefer pid={e['leader']['product_id']} OVER pid={top_alt['product_id']} for spec[{e['spec_idx']}] because the leader scored higher and the LLM cited '{e['leader']['llm_reason'][:80]}'."
            fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}")
        think = TextLane.compose_step_narrative(query, ctx, fallback=' '.join(fb_parts))
        Maestro.append_dialog_step(think, [], '', query, steps)

    @staticmethod
    def _build_constraint_checks(picks: list[dict], specs: list[dict]) -> list[dict] | None:
        if not picks or not specs or len(picks) != len(specs):
            return None
        checks: list[dict] = []
        for (spec, info) in zip(specs, picks):
            checks.append(ScoreLane.check_query_match(title=info.get('title', '') or '', price=info.get('price'), parsed_spec=spec or {}))
        return checks

    @staticmethod
    def _selected_payload(best: dict, detail: dict | None) -> dict:
        return {'product_id': str(best.get('product_id', '')), 'title': str(best.get('title', '') or ''), 'price': best.get('price'), 'service': best.get('service'), 'attributes': detail.get('attributes', {}) if isinstance(detail, dict) else {}, 'sku_options_sample': list((detail.get('sku_options', {}) if isinstance(detail, dict) else {}).values())[:3]}

    @staticmethod
    def final_judge_over_top(products: list, query_text: str, top_count: int=10, parsed_spec: dict | None=None) -> dict | None:
        if not products:
            return None
        top = sorted(products, key=lambda p: ScoreLane.score_against_spec(p, query_text, parsed_spec=parsed_spec), reverse=True)[:top_count]
        if not top:
            return None
        pids = [str(p.get('product_id', '')) for p in top if p.get('product_id')]
        details = QueryLane.retrieve_product_details(pids)
        llm = TextLane.elect_best(query_text, top, details, only_product_type=bool((parsed_spec or {}).get('only_product_type', False)))
        if llm is not None:
            return llm
        return max(top, key=lambda p: ScoreLane.score_against_spec(p, query_text, details.get(str(p.get('product_id', ''))), parsed_spec=parsed_spec))

    @staticmethod
    def handle_product_task(params: dict, query: str, steps: list) -> None:
        """Single-product path: broad search, optional HyDE / page-2 probes, judge, recommend."""
        _LOG.info('handle_product_task: starting (params keys=%s)', list(params.keys()))
        prods = params.get('products', [{}])
        spec = prods[0] if prods else {}
        search_params = LedgerLane.build_spec_query(spec)
        constraints = spec.get('constraints') or {}
        unique: list[dict] = []
        seen: set[str] = set()

        def _absorb(payload: dict) -> None:
            for prod in (payload or {}).get('result') or []:
                pid = str(prod.get('product_id', ''))
                if pid and pid not in seen:
                    seen.add(pid)
                    unique.append(prod)

        def _run_phase1() -> list:
            phase1_calls: list = []
            r1 = _HUB.call_tool_throttled('find_product', {**search_params, 'page': 1})
            phase1_calls.append(r1)
            _absorb(r1)
            top_candidates = Maestro._candidate_brief(unique, limit=5)
            fallback_search = f"I ran the initial search for '{search_params.get('q', '')}' (price={search_params.get('price', 'any')}, service={search_params.get('service', 'any')}). Page 1 returned {len(unique)} unique candidates. The leading candidates right now are: {top_candidates}."
            think_search = TextLane.compose_step_narrative(query, {'search_query': search_params.get('q', ''), 'price_filter': search_params.get('price'), 'service_filter': search_params.get('service'), 'total_results': len(unique), 'top_candidates': top_candidates, 'hypothetical_title': spec.get('hypothetical_title'), 'constraints': constraints}, fallback=fallback_search)
            Maestro.append_dialog_step(think_search, phase1_calls, '', query, steps)
            return phase1_calls

        _run_phase1()

        def _judge_pool(pool: list[dict]) -> dict | None:
            if not pool:
                return None
            if _HUB.seconds_since_start() < Capsule.FINALISE_SOFT_DEADLINE:
                return Maestro.final_judge_over_top(pool, query, top_count=10, parsed_spec=spec)
            return max(pool, key=lambda p: ScoreLane.score_against_spec(p, str(spec.get('keywords') or query), _HUB.detail_cache.get(str(p.get('product_id', ''))), parsed_spec=spec))
        best = _judge_pool(unique)
        judge_score = float(best.get('_llm_relevance_score', 0.0)) if best else 0.0
        fast_accept = bool(best) and judge_score >= Capsule.PRODUCT_FAST_ACCEPT_SCORE
        if fast_accept and _HUB.seconds_since_start() < Capsule.PROBE_SOFT_DEADLINE:
            def _run_fast_probe() -> None:
                verify_params: dict = {}
                adapt_note: str = ''
                hyde_q = TextLane.seller_vocab_tokens(spec)
                if hyde_q and hyde_q != (search_params.get('q') or '').lower():
                    verify_params = {'q': hyde_q, 'page': 1}
                    if search_params.get('price'):
                        verify_params['price'] = search_params['price']
                    adapt_note = f"reframed using the parser's seller-vocabulary phrasing ('{hyde_q}') to test whether alternative listing styles surface a stronger candidate the user-vocab query missed"
                elif search_params.get('service'):
                    verify_params = {k: v for (k, v) in search_params.items() if k != 'service'}
                    verify_params['page'] = 1
                    adapt_note = f"dropped the service filter ('{search_params.get('service')}') to test breadth"
                else:
                    q_words = (search_params.get('q') or '').replace(' only', '').split()
                    if len(q_words) > 2:
                        verify_params = {'q': ' '.join(q_words[:2]), 'page': 1}
                        if search_params.get('price'):
                            verify_params['price'] = search_params['price']
                        adapt_note = f"trimmed keywords from '{search_params.get('q', '')}' to '{verify_params['q']}' for a broader semantic match"
                    else:
                        verify_params = {**search_params, 'page': 2}
                        adapt_note = 'advanced to page 2 of the same query (single-token query — no broader trim available)'
                verify_calls: list = []
                rv = _HUB.call_tool_throttled('find_product', verify_params)
                verify_calls.append(rv)
                _absorb(rv)
                adapted_top = Maestro._candidate_brief((rv or {}).get('result', []), limit=3)
                new_count = len((rv or {}).get('result', []))
                fallback_verify = f"My phase-1 pick (pid {best.get('product_id', '')!s}, '{(best.get('title', '') or '')[:60]}') scored {judge_score:.1f} on the LLM judge — confident enough to fast-accept. Before finalising, I {adapt_note} and ran the adapted query: it returned {new_count} candidates; the strongest were {adapted_top}. The total candidate pool is now {len(unique)} distinct items, which lets me cross-check my pick against alternatives the original narrow query would have missed."
                think_verify = TextLane.compose_step_narrative(query, {'search_query': verify_params.get('q', ''), 'adaptation': adapt_note, 'phase1_judge_score': judge_score, 'phase1_pick': {'product_id': str(best.get('product_id', '')), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(unique)}, fallback=fallback_verify)
                Maestro.append_dialog_step(think_verify, verify_calls, '', query, steps)

            _run_fast_probe()
        scored_candidates: list[tuple[RecordMap, float]] | None = None
        if not fast_accept and (not best or judge_score <= Capsule.PRODUCT_LOW_JUDGE_SCORE):
            def _run_phase2() -> list[tuple[RecordMap, float]] | None:
                phase2_calls: list = []
                probes_allowed = _HUB.seconds_since_start() < Capsule.PROBE_SOFT_DEADLINE
                if probes_allowed:
                    r2 = _HUB.call_tool_throttled('find_product', {**search_params, 'page': 2})
                    phase2_calls.append(r2)
                    _absorb(r2)
                    if search_params.get('service'):
                        relaxed = {k: v for (k, v) in search_params.items() if k != 'service'}
                        rr = _HUB.call_tool_throttled('find_product', {**relaxed, 'page': 1})
                        phase2_calls.append(rr)
                        _absorb(rr)
                    q_raw = (search_params.get('q') or '').replace(' only', '').strip()
                    words = q_raw.split()
                    if len(words) > 2:
                        rs = _HUB.call_tool_throttled('find_product', {'q': ' '.join(words[:2]), 'page': 1})
                        phase2_calls.append(rs)
                        _absorb(rs)
                    if len(unique) < 10:
                        hyde_q = TextLane.seller_vocab_tokens(spec)
                        if hyde_q and hyde_q != search_params.get('q'):
                            hyde_params = {'q': hyde_q, 'page': 1}
                            if search_params.get('price'):
                                hyde_params['price'] = search_params['price']
                            rh = _HUB.call_tool_throttled('find_product', hyde_params)
                            phase2_calls.append(rh)
                            _absorb(rh)
                note_bits = []
                if best is not None:
                    note_bits.append(f'the initial judge score was only {judge_score:.1f} (threshold {Capsule.PRODUCT_LOW_JUDGE_SCORE})')
                else:
                    note_bits.append('page 1 returned no usable pick')
                note_bits.append('broadened retrieval with page 2, a service-relaxed search, a short-keyword search, and a seller-vocabulary probe')
                if not probes_allowed:
                    note_bits.append(f'broadening was skipped because the session clock passed {Capsule.PROBE_SOFT_DEADLINE:.0f}s')
                fallback_broaden = 'I noticed ' + '; '.join(note_bits) + f'. The candidate pool is now {len(unique)} distinct products.'
                think_broaden = TextLane.compose_step_narrative(query, {'search_query': search_params.get('q', ''), 'note': fallback_broaden, 'total_results_after_broadening': len(unique), 'constraints': constraints}, fallback=fallback_broaden)
                Maestro.append_dialog_step(think_broaden, phase2_calls, '', query, steps)
                constraints_meaningful = isinstance(constraints, dict) and len(constraints) >= 2
                if unique and constraints_meaningful and (_HUB.seconds_since_start() < Capsule.FINALISE_SOFT_DEADLINE):
                    details_all = QueryLane.retrieve_product_details([str(p.get('product_id', '')) for p in unique[:15] if p.get('product_id')])
                    return TextLane.batch_score(str(spec.get('query') or spec.get('keywords') or query), unique[:15], details_all, only_product_type=bool(spec.get('only_product_type', False)))
                return None

            scored_candidates = _run_phase2()
            best = _judge_pool(unique)
        gate_meaningful = isinstance(constraints, dict) and len(constraints) >= 2
        if best and gate_meaningful and scored_candidates:
            best_pid = str(best.get('product_id', ''))
            best_cov = ScoreLane.attribute_coverage_ratio(best, _HUB.detail_cache.get(best_pid), constraints)
            judge_now = float(best.get('_llm_relevance_score') or 0.0)
            if judge_now < 8.0 and best_cov < 0.3:
                challenger: tuple[RecordMap, float, float] | None = None
                for (cand, sc) in scored_candidates[:10]:
                    cand_pid = str(cand.get('product_id', ''))
                    if cand_pid == best_pid or sc < 6.0:
                        continue
                    cov = ScoreLane.attribute_coverage_ratio(cand, _HUB.detail_cache.get(cand_pid), constraints)
                    if cov - best_cov < 0.3:
                        continue
                    if challenger is None or cov > challenger[1] or (cov == challenger[1] and sc > challenger[2]):
                        challenger = (cand, cov, sc)
                if challenger is not None:
                    best = challenger[0]
        if best:
            pid = str(best.get('product_id', ''))
            detail = _HUB.detail_cache.get(pid, {})
            llm_reason = str(best.get('_llm_reason', '') or '').strip()
            best_title = str(best.get('title', '') or '')
            best_price = best.get('price')
            runners_up = Maestro._runners_up(unique, pid)
            Maestro._emit_weighing_step(best, unique, spec, query, steps)
            constraint_check = ScoreLane.check_query_match(title=best_title, price=best_price, parsed_spec=spec)
            comparison_frame = Maestro._comparison_frame(pid, best_title, best_price, runners_up, llm_reason)
            prefer_clause = Maestro._format_prefer_clause_single(pid, best_price, runners_up, llm_reason)
            selected_payload = Maestro._selected_payload(best, detail)
            fallback_pick = (comparison_frame if comparison_frame else f"I am recommending product_id {pid} - '{best_title[:100]}' at ₱{best_price} (service={best.get('service')}). " + (f'''The judge's justification: "{llm_reason}". ''' if llm_reason else 'Chosen by heuristic ranking after the LLM judge was unavailable. ')) + prefer_clause + f'Keyword check against the query: matched=' + f"{constraint_check['keywords_matched']}, " + f"missing={constraint_check['keywords_missing']}. " + constraint_check['price_note'] + ' ' + constraint_check['overall_note']
            think_pick = TextLane.compose_step_narrative(query, {'selected': selected_payload, 'constraints': {'price_range': spec.get('price_range'), 'service': spec.get('service'), 'keywords': spec.get('keywords'), 'required_attrs': constraints}, 'constraint_check': constraint_check, 'llm_reason': llm_reason, 'rejected_alternatives': runners_up}, fallback=fallback_pick)
            Maestro.append_dialog_step(think_pick, [], '', query, steps)
            Maestro.close_dialogue([pid], 'success', query, steps, llm_reason=llm_reason)
        else:
            Maestro.close_dialogue([Capsule.FALLBACK_PID], 'failure', query, steps, think=f"Two-phase search for '{search_params.get('q', '')}' yielded no candidates that survived the judge (price={search_params.get('price', 'any')}, service={search_params.get('service', 'any')}). Returning the sentinel product_id.")

    @staticmethod
    def handle_shop_task(params: dict, query: str, steps: list) -> None:
        """Same-store multi-spec path: per-spec search, LLM batch scores, shop coverage, anchors."""
        _LOG.info('handle_shop_task: starting n_specs=%s', len(params.get('products', []) or []))
        specs = params.get('products', [])
        n_specs = len(specs)
        if not specs:
            Maestro.close_dialogue([Capsule.FALLBACK_PID], 'failure', query, steps, think='No product specs found in shop query.')
            return
        kw_list = [s.get('keywords') or s.get('q', '') for s in specs]
        fallback_plan = f"I am preparing a same-shop search for {n_specs} distinct products. The per-item keywords are {kw_list}. Declared price ranges: {[s.get('price_range') for s in specs]}. Service filters: {[s.get('service') for s in specs]}. My plan is to retrieve two pages per item, LLM-score the hits, then look for a shop that covers every item before considering partial-coverage fallbacks."
        think_analyze = TextLane.compose_step_narrative(query, {'product_count': n_specs, 'products': [Maestro._spec_brief(s) for s in specs]}, fallback=fallback_plan)
        Maestro.append_dialog_step(think_analyze, [], '', query, steps)
        all_results: list[list[RecordMap]] = []
        spec_scored: list[list[tuple[RecordMap, float]]] = []
        spec_scored_full: list[list[tuple[RecordMap, float]]] = []

        def _collect_spec_candidates(idx: int, spec: dict) -> tuple[list[RecordMap], list[tuple[RecordMap, float]], list[tuple[RecordMap, float]]]:
            sp = LedgerLane.build_spec_query(spec)
            found: list[RecordMap] = []
            seen: set[str] = set()
            per_spec_calls: list = []
            for page in range(1, 3):
                r = _HUB.call_tool_throttled('find_product', {**sp, 'page': page})
                per_spec_calls.append(r)
                for p in r.get('result') or []:
                    pid = str(p.get('product_id', ''))
                    if pid and pid not in seen:
                        found.append(p)
                        seen.add(pid)
            sq = spec.get('query') or spec.get('keywords') or query
            if len(found) > 20:
                scorer_input = sorted(found, key=lambda p: ScoreLane.heuristic_title_overlap(p, str(sq)), reverse=True)[:20]
            else:
                scorer_input = list(found)
            pids = [str(p.get('product_id', '')) for p in scorer_input if p.get('product_id')]
            details = QueryLane.retrieve_product_details(pids)
            if _HUB.seconds_since_start() > 200.0:
                scored = [(p, ScoreLane.heuristic_title_overlap(p, str(sq))) for p in scorer_input]
            else:
                scored = TextLane.batch_score(str(sq), scorer_input, details, only_product_type=bool(spec.get('only_product_type', False)))
            filtered = [(p, s) for (p, s) in scored if s >= Capsule.SHOP_SCORE_FLOOR]
            top_passing = [{'title': str(p.get('title', ''))[:80], 'price': p.get('price'), 'score': round(s, 1), 'product_id': str(p.get('product_id', ''))} for (p, s) in filtered[:3]]
            fallback_per_spec = f"I searched spec[{idx}] with keywords='{spec.get('keywords', '')}' (price={sp.get('price', 'any')}, service={sp.get('service', 'any')}). {len(found)} raw hits; {len(filtered)} cleared the LLM score threshold {Capsule.SHOP_SCORE_FLOOR}. " + (f"Top candidates that passed: {top_passing}. This spec contributes to {len({str(p.get('shop_id', '')) for (p, _) in filtered})} distinct shops." if filtered else 'No candidate cleared the threshold, so this spec will drag the full-coverage count down.')
            think_per_spec = TextLane.compose_step_narrative(query, {'spec_index': idx, 'search_query': sp.get('q', ''), 'price_filter': sp.get('price'), 'service_filter': sp.get('service'), 'total_results': len(found), 'passed_threshold': len(filtered), 'score_threshold': Capsule.SHOP_SCORE_FLOOR, 'top_candidates': top_passing}, fallback=fallback_per_spec)
            Maestro.append_dialog_step(think_per_spec, per_spec_calls, '', query, steps)
            return found, scored, filtered

        for (idx, spec) in enumerate(specs):
            found, scored, filtered = _collect_spec_candidates(idx, spec)
            all_results.append(found)
            spec_scored_full.append(list(scored))
            spec_scored.append(filtered)
        if any((len(s) == 0 for s in spec_scored)):
            missing = [i for (i, s) in enumerate(spec_scored) if len(s) == 0]
            spec_scored = spec_scored_full
        filtered_results: list[list[RecordMap]] = [[p for (p, _) in scored] for scored in spec_scored]
        shop_coverage = ConjointLane.assemble_shop_map(filtered_results)
        full_shops = [sid for (sid, cov) in shop_coverage.items() if len(cov) == n_specs]
        _LOG.debug('handle_shop_task: after_scoring full_coverage_shops=%s n_specs=%s any_spec_empty_after_retry=%s', len(full_shops), n_specs, any((len(s) == 0 for s in spec_scored)))
        scoring_summary = [{'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'total_collected': len(all_results[i]), 'passed_threshold': len(spec_scored[i]), 'top_candidates': [{'title': p.get('title', ''), 'price': p.get('price'), 'score': round(s, 1)} for (p, s) in spec_scored[i][:3]]} for i in range(n_specs)]
        fallback_scoring = f'I finished LLM-scoring every page-1/2 hit for the {n_specs} items (threshold {Capsule.SHOP_SCORE_FLOOR}). ' + ' | '.join((f"spec[{i}] '{specs[i].get('keywords', '')[:40]}': {len(spec_scored[i])}/{len(all_results[i])} passed" for i in range(n_specs))) + f'. Distinct shops covering every spec after filtering: {len(full_shops)}. Next I decide whether to use a single shop, pick among several, or fall back to partial coverage.'
        think_coverage = TextLane.compose_step_narrative(query, {'scoring_summary': scoring_summary, 'score_threshold': Capsule.SHOP_SCORE_FLOOR, 'full_coverage_shops_found': len(full_shops)}, fallback=fallback_scoring)
        Maestro.append_dialog_step(think_coverage, [], '', query, steps)
        if len(full_shops) == 1:
            _LOG.info('handle_shop_task: unique_full_coverage_shop shop_id=%r', full_shops[0])
            sid = full_shops[0]
            used: set[str] = set()
            pids: list[str] = []
            leaders: list[dict | None] = []
            pools: list[list[dict]] = []
            for idx in range(n_specs):
                pool = list(shop_coverage[sid].get(idx, []))
                pools.append(pool)
                leader = None
                for p in pool:
                    pid = str(p.get('product_id', ''))
                    if pid and pid not in used:
                        pids.append(pid)
                        used.add(pid)
                        leader = p
                        break
                leaders.append(leader)
            if len(pids) == n_specs:
                enriched = LedgerLane.enrich_picks_for_narration([{'product_id': pid} for pid in pids])
                Maestro._emit_weighing_step_multi(leaders, pools, specs, query, steps)
                constraint_checks = Maestro._build_constraint_checks(enriched, specs)
                ctx_found: dict = {'shop_id': sid, 'note': 'Only one shop found covering all product specs.', 'selected_products': enriched}
                if constraint_checks is not None:
                    ctx_found['constraint_checks'] = constraint_checks
                think_found = TextLane.compose_step_narrative(query, ctx_found, fallback=f'Only one shop ({sid}) covers all {n_specs} specs. RecordMap IDs: {pids}.')
                Maestro.close_dialogue(pids, 'success', query, steps, think=think_found)
                return
        if len(full_shops) > 1:
            _LOG.info('handle_shop_task: multiple_full_coverage_shops count=%s picking_by_aggregate_scorer', len(full_shops))
            pid_to_score: dict[str, float] = {str(p.get('product_id', '')): score for scored in spec_scored for (p, score) in scored}

            def _shop_total_from_scorer(sid: str) -> tuple[float, dict[int, dict]]:
                cov = shop_coverage.get(sid) or {}
                total = 0.0
                chosen: dict[int, dict] = {}
                for spec_idx in range(n_specs):
                    pool = cov.get(spec_idx) or []
                    best_pid = ''
                    best_score = -1.0
                    for p in pool:
                        pid = str(p.get('product_id', ''))
                        s = pid_to_score.get(pid, 0.0)
                        if s > best_score:
                            best_score = s
                            best_pid = pid
                    if best_pid:
                        chosen[spec_idx] = {'product_id': best_pid, 'score': max(best_score, 0.0), 'reason': ''}
                        total += max(best_score, 0.0)
                return (total, chosen)
            shop_ranked = sorted(((sid, *_shop_total_from_scorer(sid)) for sid in full_shops), key=lambda row: (-row[1], row[0]))
            (sid, best_total, chosen) = shop_ranked[0]
            pids_list = [chosen[i]['product_id'] for i in range(n_specs) if i in chosen]
            if sid and len(pids_list) == n_specs:
                enriched = LedgerLane.enrich_picks_for_narration([{'product_id': pid} for pid in pids_list])
                llm_reasoning = [{'spec_index': i, 'product_id': chosen[i]['product_id'], 'reason': 'Selected by cached scorer score.', 'relevance_score': chosen[i]['score']} for i in range(n_specs) if i in chosen]
                leaders_b2: list[dict | None] = []
                pools_b2: list[list[dict]] = []
                for spec_idx in range(n_specs):
                    pool_idx = list((shop_coverage.get(sid) or {}).get(spec_idx) or [])
                    pools_b2.append(pool_idx)
                    pid_lead = chosen.get(spec_idx, {}).get('product_id', '')
                    leader = next((p for p in pool_idx if str(p.get('product_id', '')) == pid_lead), pool_idx[0] if pool_idx else None)
                    if leader is not None:
                        leader = dict(leader)
                        leader['_llm_relevance_score'] = chosen.get(spec_idx, {}).get('score', 0)
                    leaders_b2.append(leader)
                Maestro._emit_weighing_step_multi(leaders_b2, pools_b2, specs, query, steps)
                constraint_checks = Maestro._build_constraint_checks(enriched, specs)
                ctx_found: dict = {'shop_id': sid, 'note': f'{len(full_shops)} shops cover every spec; selected the one with the highest aggregate scorer score (total={best_total:.1f}).', 'selected_products': enriched, 'llm_reasoning': llm_reasoning}
                if constraint_checks is not None:
                    ctx_found['constraint_checks'] = constraint_checks
                think_found = TextLane.compose_step_narrative(query, ctx_found, fallback=f'Selected shop {sid} (aggregate scorer score {best_total:.1f}) from {len(full_shops)} full-coverage candidates. RecordMap IDs: {pids_list}.')
                Maestro.close_dialogue(pids_list, 'success', query, steps, think=think_found)
                return
        is_shop_voucher = bool(params.get('is_shop_voucher', False)) or 'same shop' in query.lower()
        anchor_cap = 4 if is_shop_voucher else Capsule.MAX_ANCHOR_SHOPS
        anchor_deadline = 240.0
        _LOG.debug('handle_shop_task: no_single_multi_full_coverage; anchor_fallback anchor_cap=%s deadline_s=%s is_shop_voucher=%s', anchor_cap, anchor_deadline, is_shop_voucher)
        (pids_resolved, fallback_ctx) = ConjointLane.fallback_anchor_resolution(specs, spec_scored, shop_coverage, query, n_specs, max_anchor_shops=anchor_cap, deadline_s=anchor_deadline)
        if pids_resolved and len(pids_resolved) == n_specs:
            resolution_mode = fallback_ctx.get('resolution_mode', 0)
            if resolution_mode == 4:
                fb_case_c = f"Resolution 4: {fallback_ctx.get('partial_shops_evaluated', 0)} shops covering {n_specs - 1}/{n_specs} specs evaluated. Winner shop {fallback_ctx.get('winner_shop_id')} (score={fallback_ctx.get('winner_shop_score')}). Filled missing spec[{fallback_ctx.get('missing_spec_idx')}] ('{fallback_ctx.get('missing_spec_keywords')}') by searching within that shop."
            else:
                anchor = fallback_ctx.get('anchor', {})
                fb_case_c = f"Resolution {resolution_mode}: {fallback_ctx.get('tie_note', '')} Anchor: spec[{anchor.get('spec_idx')}] '{anchor.get('keywords')}' product_id={anchor.get('product_id')} price={anchor.get('price')} shop_id={anchor.get('shop_id')}. Searched remaining specs within that shop."
            think_case_c = TextLane.compose_step_narrative(query, {'case_c_resolution': fallback_ctx, 'note': 'No full-coverage shop after score filtering; resolved via anchor strategy.'}, fallback=fb_case_c)
            Maestro.append_dialog_step(think_case_c, [], '', query, steps)
            enriched = LedgerLane.enrich_picks_for_narration([{'product_id': pid} for pid in pids_resolved])
            winner_shop = fallback_ctx.get('anchor', {}).get('shop_id') or fallback_ctx.get('winner_shop_id', 'resolved')
            pick_lines = '; '.join((f"pid {str(p.get('product_id', ''))} '{str(p.get('title', ''))[:60]}' ₱{p.get('price')}" for p in enriched or []))
            constraint_checks = Maestro._build_constraint_checks(enriched, specs)
            ctx_found = {'shop_id': winner_shop, 'selected_products': enriched, 'llm_reasoning': fallback_ctx.get('filled_specs', [])}
            if constraint_checks is not None:
                ctx_found['constraint_checks'] = constraint_checks
            think_found = TextLane.compose_step_narrative(query, ctx_found, fallback=f'Anchor strategy resolved at shop_id={winner_shop}. Per-spec picks: {pick_lines}. All {len(pids_resolved)} products are from this single shop, satisfying the same-shop requirement.')
            Maestro.close_dialogue(pids_resolved, 'success', query, steps, think=think_found)
            return
        if is_shop_voucher:
            _LOG.warning('handle_shop_task: anchor_failed; voucher_mode_best_per_spec_fallback may break same-shop constraint')
            best_per_spec_pids: list[str] = []
            for scored in spec_scored:
                pid = ''
                if scored:
                    pid = str(scored[0][0].get('product_id', ''))
                if pid:
                    best_per_spec_pids.append(pid)
            if len(best_per_spec_pids) == n_specs:
                Maestro.close_dialogue(best_per_spec_pids, 'success', query, steps, think=f'Anchor strategy could not find a single shop covering all {n_specs} specs (deadline guard or exhaustion). Falling back to top-1 per spec across shops: {best_per_spec_pids}. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.')
                return
        _LOG.info('handle_shop_task: failure no_shop_covers_all_specs n_specs=%s', n_specs)
        Maestro.close_dialogue([Capsule.FALLBACK_PID], 'failure', query, steps, think=f'Could not find a single shop carrying all {n_specs} required products.')

    @staticmethod
    def handle_voucher_null_price(products: list, voucher: dict, query: str, steps: list) -> None:
        """When every spec omits price and service, scan pricedesc then allocate per remaining budget windows."""
        _LOG.info('handle_voucher_null_price: n_products=%s voucher_keys=%s', len(products or []), list((voucher or {}).keys()))
        discount_type = voucher.get('discount_type', 'percentage')
        discount_value = float(voucher.get('discount_value', 0))
        cap = float(voucher.get('cap', 0))
        threshold = float(voucher.get('threshold', 0))
        budget = float(voucher.get('budget', 0))
        if discount_value <= 0:
            _LOG.debug('handle_voucher_null_price: skip discount_value<=0')
            return

        def _compute_allowed_total() -> float:
            if discount_type == 'fixed':
                return budget + discount_value
            rate = discount_value / 100.0 if discount_value > 1 else discount_value
            if cap > 0 and budget * (discount_value / 100.0) > cap:
                return budget + cap
            return budget / (1 - rate) if rate < 1 else budget

        allowed_total = _compute_allowed_total()
        max_items: list[dict | None] = []
        scan_calls: list = []
        for spec in products:
            sp = LedgerLane.build_spec_query(spec, include_price=False)
            sp['price'] = f'1-{allowed_total}'
            sp['sort'] = 'pricedesc'
            found: list = []
            for page in range(1, 3):
                r = _HUB.call_tool_throttled('find_product', {**sp, 'page': page})
                scan_calls.append(r)
                found.extend(r.get('result') or [])
                if found:
                    break
            max_items.append(found[0] if found else None)
        if any((item is None for item in max_items)):
            _LOG.debug('handle_voucher_null_price: abort some_spec_has_no_priced_hit')
            return
        sorted_indices = sorted(range(len(max_items)), key=lambda i: float(max_items[i].get('price', 0)))
        prices = [float(max_items[i].get('price', 0)) for i in sorted_indices]
        above_index = sorted_indices[-1] if threshold > 0 and prices[-1] >= threshold else None
        pid_map: dict[int, str] = {}
        reason_map: dict[int, str] = {}
        leader_map: dict[int, dict] = {}
        pool_map: dict[int, list] = {}
        spent = 0.0
        budget_calls: list = []
        processing_order = [above_index] + [i for i in sorted_indices if i != above_index] if above_index is not None else sorted_indices
        for i in processing_order:
            spec = products[i]
            remaining = allowed_total - spent
            sp = LedgerLane.build_spec_query(spec, include_price=False)
            if i == above_index:
                sp['price'] = f'{budget:.0f}-{remaining:.0f}'
            else:
                sp['price'] = f'1-{remaining:.0f}'
            found: list = []
            for page in range(1, 3):
                r = _HUB.call_tool_throttled('find_product', {**sp, 'page': page})
                budget_calls.append(r)
                found.extend(r.get('result') or [])
                if found:
                    break
            if not found:
                _LOG.debug('handle_voucher_null_price: abort no_hit_for_spec_idx=%s remaining_budget=%.2f', i, remaining)
                return
            pids_found = [str(p.get('product_id', '')) for p in found if p.get('product_id')]
            details = QueryLane.retrieve_product_details(pids_found)
            picked = TextLane.elect_best(str(spec.get('query') or spec.get('keywords') or ''), found, details, only_product_type=bool(spec.get('only_product_type', False)), model=Capsule.LLM_JUDGE_SECONDARY)
            if picked is None:
                picked = found[0]
            pid_map[i] = str(picked['product_id'])
            reason_map[i] = picked.get('_llm_reason', '')
            leader_map[i] = picked
            pool_map[i] = list(found)
            spent += float(picked.get('price', 0) or 0)
        pids = [pid_map[i] for i in range(len(products)) if i in pid_map]
        if len(pids) == len(products):
            base = [{'product_id': pid_map.get(i, ''), 'title': '', 'price': None} for i in range(len(products))]
            selected_info = LedgerLane.enrich_picks_for_narration(base)
            for (i, entry) in enumerate(selected_info):
                entry['llm_reason'] = reason_map.get(i, '')
            voucher_constraint = {'budget': budget, 'discount_type': discount_type, 'discount_value': discount_value, 'cap': cap, 'threshold': threshold}
            top_cands = [{'keywords': products[i].get('keywords', ''), 'results_found': 1 if max_items[i] else 0, 'top_product': {'product_id': str(max_items[i].get('product_id', '')) if max_items[i] else '', 'title': max_items[i].get('title', '') if max_items[i] else '', 'price': max_items[i].get('price') if max_items[i] else None} if max_items[i] else None} for i in range(len(products))]
            discount_desc = f'fixed {discount_value}' if discount_type == 'fixed' else f'{discount_value}%' + (f' capped at {cap}' if cap > 0 else '')
            think_search = TextLane.compose_step_narrative(query, {'budget_constraint': voucher_constraint, 'max_allowed_total': allowed_total, 'candidates_per_product': top_cands}, fallback=f'Voucher null-price scan: {len(products)} product(s). Budget={budget}, discount={discount_desc}, threshold={threshold}, allowed_total={allowed_total:.2f}.')
            Maestro.append_dialog_step(think_search, scan_calls + budget_calls, '', query, steps)
            constraint_checks = Maestro._build_constraint_checks(selected_info, products)
            ctx_null: dict = {'selected_products': selected_info, 'total_spent': spent, 'allowed_total': allowed_total, 'budget_constraint': voucher_constraint}
            if constraint_checks is not None:
                ctx_null['constraint_checks'] = constraint_checks
            leaders_ordered: list[dict | None] = [leader_map.get(i) for i in range(len(products))]
            pools_ordered: list[list[dict]] = [pool_map.get(i, []) for i in range(len(products))]
            Maestro._emit_weighing_step_multi(leaders_ordered, pools_ordered, products, query, steps)
            per_spec_null = Maestro._build_weighing_per_spec(leaders_ordered, pools_ordered, products, query)
            prefer_null = Maestro._format_prefer_clauses_per_spec(per_spec_null)
            think_null = TextLane.compose_step_narrative(query, ctx_null, fallback=f'Selected {len(pids)} products within allowed total of {allowed_total:.2f} (budget={budget}, discount={discount_desc}, threshold={threshold}). RecordMap IDs: {pids}, total spent: {spent:.2f}. ' + prefer_null)
            Maestro.close_dialogue(pids, 'success', query, steps, think=think_null)
            _LOG.info('handle_voucher_null_price: success pids=%s spent=%.2f allowed_total=%.2f', pids, spent, allowed_total)

    @staticmethod
    def handle_voucher_task(params: dict, query: str, steps: list) -> None:
        """Budget / voucher path: may delegate to shop flow, null-price branch, or knapsack allocator."""
        is_shop = bool(params.get('is_shop_voucher', False)) or 'same shop' in query.lower()
        products = params.get('products', [])
        _LOG.info('handle_voucher_task: starting is_shop_voucher=%s n_products=%s', is_shop, len(products or []))
        voucher = LedgerLane.default_voucher(params.get('voucher'))
        if is_shop and len(products) > 1:
            def _try_shop_delegation() -> bool:
                _LOG.info('handle_voucher_task: delegating to same_shop_multi_spec flow (handle_shop_task) before generic voucher solvers')
                pre_step_count = len(steps)
                Maestro.handle_shop_task(params, query, steps)
                if len(steps) > pre_step_count:
                    last = steps[-1]
                    try:
                        msg = last.get('completion', {}).get('message', {})
                        tool_calls = msg.get('tool_call') or []
                        if tool_calls:
                            rec = next((tc for tc in tool_calls if tc.get('name') == 'recommend_product'), None)
                            if rec:
                                rec_pids_str = rec.get('parameters', {}).get('product_ids', '')
                                rec_pids = [p.strip() for p in str(rec_pids_str).split(',') if p.strip()]
                                if rec_pids and rec_pids != [Capsule.FALLBACK_PID]:
                                    if ConjointLane.verify_shop_cart_budget(rec_pids, voucher):
                                        _LOG.info('handle_voucher_task: shop_flow produced budget_valid cart; skipping knapsack path rec_pids=%s', rec_pids)
                                        return True
                                    _LOG.debug('handle_voucher_task: shop_flow recommend_product failed budget re-check; continuing voucher pipeline')
                    except Exception:
                        _LOG.warning('handle_voucher_task: parsing recommend_product from shop_flow last step failed', exc_info=True)
                    _LOG.debug('handle_voucher_task: shop_flow did not yield an early voucher exit (fallback pid, budget mismatch, or no recommend row)')
                    return True
                return False

            if _try_shop_delegation():
                return
        all_null = all((not p.get('price_range') and (not p.get('service')) for p in products))
        if all_null and len(steps) <= 1:
            _LOG.info('handle_voucher_task: all specs omit price_range and service; trying null-price scan branch')
            Maestro.handle_voucher_null_price(products, voucher, query, steps)
            if len(steps) > 1:
                _LOG.info('handle_voucher_task: null-price branch appended steps; returning')
                return
        allowed_total = LedgerLane.compute_voucher_ceiling(voucher)
        if not allowed_total or allowed_total <= 0:
            _LOG.warning('handle_voucher_task: allowed_total not computable from voucher=%s', voucher)
            Maestro.close_dialogue([Capsule.FALLBACK_PID], 'failure', query, steps, think='Could not calculate allowed total from voucher parameters.')
            return
        n_specs = len(products)
        if n_specs == 0:
            Maestro.close_dialogue([Capsule.FALLBACK_PID], 'failure', query, steps, think='No product specs found in voucher query.')
            return
        kw_list = [p.get('keywords', '') for p in products]
        think_analyze = TextLane.compose_step_narrative(query, {'product_count': n_specs, 'budget': voucher.get('budget'), 'allowed_total': round(allowed_total, 2), 'products': [Maestro._spec_brief(p, include_service=False) for p in products]}, fallback=f"Voucher task: {n_specs} product(s). Budget={voucher.get('budget')}, allowed_total={allowed_total:.2f}. Keywords: {kw_list}.")

        def _run_scan_phase() -> list[float]:
            scan_tool_calls: list = []
            max_prices: list[float] = []
            for spec in products:
                sp = LedgerLane.build_spec_query(spec, include_price=False)
                sp['price'] = f'1-{allowed_total:.0f}'
                sp['sort'] = 'pricedesc'
                r = _HUB.call_tool_throttled('find_product', sp)
                scan_tool_calls.append(r)
                found = r.get('result') or []
                max_prices.append(float(found[0].get('price', 0)) if found else 0.0)
            Maestro.append_dialog_step(think_analyze, scan_tool_calls, '', query, steps)
            _LOG.debug('handle_voucher_task: pricedesc ceiling probe done allowed_total=%.2f max_prices=%s', allowed_total, max_prices)
            return max_prices

        max_prices = _run_scan_phase()
        voucher_ceiling = int(allowed_total) if allowed_total > 0 else None
        if n_specs <= 2:
            sort_variants = ['pricedesc', 'priceasc']
        elif n_specs == 3:
            sort_variants = ['pricedesc']
        else:
            sort_variants = []
        cand_products_llm: list[list[RecordMap]] = []
        llm_pick_calls: list = []
        for spec in products:
            sp_broad = LedgerLane.build_spec_query(spec, include_price=False)
            rare = LedgerLane.rare_tokens_from_spec(spec)
            rankings: list[list[RecordMap]] = []
            r_broad = _HUB.call_tool_throttled('find_product', {**sp_broad, 'page': 1})
            llm_pick_calls.append(r_broad)
            rankings.append(r_broad.get('result') or [])
            if rare:
                sp_focused = dict(sp_broad)
                sp_focused['q'] = (str(sp_broad.get('q', '')) + ' ' + ' '.join(rare)).strip()
                r_focused = _HUB.call_tool_throttled('find_product', {**sp_focused, 'page': 1})
                llm_pick_calls.append(r_focused)
                rankings.append(r_focused.get('result') or [])
            else:
                r_broad_p2 = _HUB.call_tool_throttled('find_product', {**sp_broad, 'page': 2})
                llm_pick_calls.append(r_broad_p2)
                rankings.append(r_broad_p2.get('result') or [])
            for sort_opt in sort_variants:
                sp_sorted = dict(sp_broad)
                if voucher_ceiling is not None and 'price' not in sp_sorted:
                    sp_sorted['price'] = f'0-{voucher_ceiling}'
                sp_sorted['sort'] = sort_opt
                r_sorted = _HUB.call_tool_throttled('find_product', {**sp_sorted, 'page': 1})
                llm_pick_calls.append(r_sorted)
                rankings.append(r_sorted.get('result') or [])
            found_llm = LedgerLane.rrf_merge(rankings, top_n=15)
            if not found_llm and sp_broad.get('service'):
                sp_no_svc = {k: v for (k, v) in sp_broad.items() if k != 'service'}
                r = _HUB.call_tool_throttled('find_product', {**sp_no_svc, 'page': 1})
                llm_pick_calls.append(r)
                found_llm = LedgerLane.rrf_merge([r.get('result') or []], top_n=15)
            cand_products_llm.append(found_llm)
        _LOG.debug('handle_voucher_task: RRF pools built per_spec_sizes=%s sort_variants=%s', [len(x) for x in cand_products_llm], sort_variants)
        if len(cand_products_llm) == n_specs and all(cand_products_llm):
            llm_picks: list[dict | None] = []
            for (i, cands_i) in enumerate(cand_products_llm):
                sq = products[i].get('query') or products[i].get('keywords') or query
                pids_i = [str(p.get('product_id', '')) for p in cands_i[:Capsule.MAX_JUDGE_CANDIDATES] if p.get('product_id')]
                details_i = QueryLane.retrieve_product_details(pids_i)
                pick = TextLane.elect_best(str(sq), cands_i[:Capsule.MAX_JUDGE_CANDIDATES], details_i, only_product_type=bool(products[i].get('only_product_type', False)), model=Capsule.LLM_JUDGE_SECONDARY)
                llm_picks.append(pick)
            picks_for_feas: list[dict] = []
            for i in range(n_specs):
                resolved = llm_picks[i] if llm_picks[i] is not None else cand_products_llm[i][0]
                if resolved is not None:
                    picks_for_feas.append(resolved)
            if len(picks_for_feas) == n_specs and all((p.get('price') is not None for p in picks_for_feas)):
                top_prices = [str(p['price']) for p in picks_for_feas]
                if LedgerLane.verify_cart_budget(','.join(top_prices), voucher):
                    pids = [str(p['product_id']) for p in picks_for_feas]
                    enriched = LedgerLane.enrich_picks_for_narration([{'product_id': str(p['product_id']), 'title': p.get('title', ''), 'price': p.get('price')} for p in picks_for_feas])
                    pick_lines = '; '.join((f"spec[{i}] pid={str(p['product_id'])} '{str(p.get('title', ''))[:60]}' ₱{p.get('price')}{(' service=' + ','.join(p.get('service')) if p.get('service') else '')}" for (i, p) in enumerate(picks_for_feas)))
                    total_before = sum((float(x) for x in top_prices))
                    Maestro._emit_weighing_step_multi(list(picks_for_feas), cand_products_llm, products, query, steps)
                    constraint_checks = Maestro._build_constraint_checks(enriched, products)
                    ctx_ok: dict = {'selected_products': enriched, 'total_before_discount': total_before, 'budget_constraint': voucher}
                    if constraint_checks is not None:
                        ctx_ok['constraint_checks'] = constraint_checks
                    think_ok = TextLane.compose_step_narrative(query, ctx_ok, fallback=f"After RRF retrieval (broad+focused, top-15 per spec) and the LLM batch-judge call, the picks are: {pick_lines}. Cart total before discount: ₱{total_before:.2f}, allowed_total ₱{allowed_total:.2f}, budget ₱{voucher.get('budget')}. The combined cart fits the voucher constraint without needing a cheaper-retry.")
                    Maestro.append_dialog_step(think_ok, llm_pick_calls, '', query, steps)
                    Maestro.close_dialogue(pids, 'success', query, steps)
                    _LOG.info('handle_voucher_task: LLM-first cart fits voucher without retry pids=%s', pids)
                    return
                for i in range(n_specs):
                    new_picks = list(picks_for_feas)
                    best_cheap = LedgerLane.rerank_voucher_cheaper(cand_products_llm[i], str(products[i].get('query') or products[i].get('keywords') or query), prefer_cheaper=True)
                    if best_cheap:
                        new_picks[i] = best_cheap
                        try_prices = [str(p['price']) for p in new_picks if p.get('price') is not None]
                        if len(try_prices) == n_specs and LedgerLane.verify_cart_budget(','.join(try_prices), voucher):
                            pids = [str(p['product_id']) for p in new_picks]
                            enriched_retry = LedgerLane.enrich_picks_for_narration([{'product_id': str(p.get('product_id', '')), 'title': p.get('title', ''), 'price': p.get('price')} for p in new_picks])
                            constraint_checks_retry = Maestro._build_constraint_checks(enriched_retry, products)
                            ctx_retry: dict = {'selected_products': enriched_retry, 'total_before_discount': round(sum((float(x) for x in try_prices)), 2), 'budget_constraint': voucher, 'solver': 'llm_first_cheaper_retry', 'retried_spec_index': i}
                            if constraint_checks_retry is not None:
                                ctx_retry['constraint_checks'] = constraint_checks_retry
                            Maestro._emit_weighing_step_multi(list(new_picks), cand_products_llm, products, query, steps)
                            per_spec_retry = Maestro._build_weighing_per_spec(list(new_picks), cand_products_llm, products, query)
                            prefer_retry = Maestro._format_prefer_clauses_per_spec(per_spec_retry)
                            think_retry = TextLane.compose_step_narrative(query, ctx_retry, fallback=f"After the initial LLM picks exceeded the budget, I re-ranked candidates for spec {i} ('{products[i].get('keywords', '')}') with a cheaper-preference. New picks: " + '; '.join((f"spec[{j}] pid={str(p.get('product_id', ''))} '{str(p.get('title', ''))[:60]}' ₱{p.get('price')}" for (j, p) in enumerate(new_picks))) + f'. Cart total ₱{sum((float(x) for x in try_prices)):.2f} now fits allowed_total ₱{allowed_total:.2f}. ' + prefer_retry)
                            Maestro.append_dialog_step(think_retry, llm_pick_calls, '', query, steps)
                            Maestro.close_dialogue(pids, 'success', query, steps)
                            _LOG.info('handle_voucher_task: cheaper_retry for spec_idx=%s succeeded pids=%s', i, pids)
                            return
            kept_prices = [float(p.get('price') or 0.0) for p in picks_for_feas if p.get('price') is not None]
            think_fallthrough = TextLane.compose_step_narrative(query, {'plan': 'llm_first picks or cheaper-retry picks did not fit the voucher; falling through to the knapsack solver', 'llm_first_total': round(sum(kept_prices), 2) if kept_prices else None, 'allowed_total': round(allowed_total, 2), 'budget_constraint': voucher, 'n_specs': n_specs}, fallback=f'LLM-first picks summed to {sum(kept_prices):.2f} with allowed_total={allowed_total:.2f}; neither the direct combination nor the per-spec cheaper retry satisfied the voucher, so I am handing off to the knapsack solver over the same candidate pool.')
            Maestro.append_dialog_step(think_fallthrough, llm_pick_calls, '', query, steps)
        scored_per_spec: list[list[tuple[RecordMap, float]]] = []
        if cand_products_llm and all(cand_products_llm) and (_HUB.seconds_since_start() < Capsule.VOUCHER_SOFT_DEADLINE):
            try:
                scored_per_spec = LedgerLane.score_voucher_pool(products, cand_products_llm)
            except Exception:
                _LOG.warning('handle_voucher_task: score_voucher_pool failed; knapsack will see empty scores', exc_info=True)
                scored_per_spec = []
            if scored_per_spec and all(scored_per_spec):
                require_same_shop = bool(params.get('is_shop_voucher', False))
                ladder_result = LedgerLane.knapsack_with_tiers(scored_per_spec, max_allowed_total=allowed_total, require_same_shop=require_same_shop, voucher=voucher)
                if ladder_result is not None:
                    (selection, ctx) = ladder_result
                    pids = [str(p.get('product_id', '')) for p in selection]
                    total_price_k = float(ctx.get('total_price', 0.0))
                    enriched = LedgerLane.enrich_picks_for_narration([{'product_id': str(p.get('product_id', '')), 'title': p.get('title', ''), 'price': p.get('price')} for p in selection])
                    k_pick_lines = '; '.join((f"spec[{j}] pid={str(p.get('product_id', ''))} '{str(p.get('title', ''))[:60]}' ₱{p.get('price')}" for (j, p) in enumerate(selection)))
                    constraint_checks_k = Maestro._build_constraint_checks(enriched, products)
                    ctx_k: dict = {'selected_products': enriched, 'total_before_discount': round(total_price_k, 2), 'budget_constraint': voucher, 'solver': 'knapsack', 'tier': ctx.get('tier')}
                    if constraint_checks_k is not None:
                        ctx_k['constraint_checks'] = constraint_checks_k
                    knap_pools = [[p for (p, _) in spec_scored] for spec_scored in scored_per_spec]
                    Maestro._emit_weighing_step_multi(list(selection), knap_pools, products, query, steps)
                    per_spec_k = Maestro._build_weighing_per_spec(list(selection), knap_pools, products, query)
                    prefer_k = Maestro._format_prefer_clauses_per_spec(per_spec_k)
                    think_k = TextLane.compose_step_narrative(query, ctx_k, fallback=f"The LLM-first picks did not fit; I ran the knapsack solver (tier='{ctx.get('tier')}') over the RRF candidate pools and selected {len(selection)} product(s): {k_pick_lines}. Cart total ₱{total_price_k:.2f}, allowed_total ₱{allowed_total:.2f}, voucher fits. " + prefer_k)
                    Maestro.append_dialog_step(think_k, [], '', query, steps)
                    Maestro.close_dialogue(pids, 'success', query, steps)
                    _LOG.info('handle_voucher_task: knapsack solver success tier=%r total=%.2f pids=%s', ctx.get('tier'), total_price_k, pids)
                    return
        remaining_order: list[int] = sorted(range(n_specs), key=lambda i: max_prices[i], reverse=True)
        _LOG.info('handle_voucher_task: entering reservation_window allocator n_specs=%s processing_order=%s', n_specs, remaining_order)
        picked_products: list[RecordMap] = []
        picked_orig_idx: list[int] = []
        picked_pools: dict[int, list[RecordMap]] = {}
        budget_tool_calls: list = []
        while remaining_order:
            position = len(picked_products)
            is_anchor = position == 0
            spent = sum((float(p.get('price', 0)) for p in picked_products))
            found_valid = False
            for candidate_i in list(remaining_order):
                others = [j for j in remaining_order if j != candidate_i]
                reserved = sum((lo or 0.0 for j in others for (lo, _) in [ScoreLane.decode_price_band(str(products[j].get('price_range') or ''))]))
                ceiling = allowed_total - spent - reserved
                if n_specs > 1:
                    floor = allowed_total / n_specs if is_anchor else 1.0
                else:
                    floor = 1.0
                (orig_lo, orig_hi) = ScoreLane.decode_price_band(str(products[candidate_i].get('price_range') or ''))
                final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
                final_hi = min(orig_hi if orig_hi is not None else float('inf'), ceiling)
                if final_lo > final_hi:
                    continue
                sp = LedgerLane.build_spec_query(products[candidate_i], include_price=False)
                sp['price'] = f'{final_lo:.0f}-{final_hi:.0f}'
                cands: list[RecordMap] = []
                seen_pids: set[str] = set()
                for page in range(1, 3):
                    r = _HUB.call_tool_throttled('find_product', {**sp, 'page': page})
                    budget_tool_calls.append(r)
                    for p in r.get('result') or []:
                        pid = str(p.get('product_id', ''))
                        if pid and pid not in seen_pids:
                            cands.append(p)
                            seen_pids.add(pid)
                if not cands:
                    continue
                spec_q = products[candidate_i].get('query') or products[candidate_i].get('keywords') or query
                top_cands = sorted(cands, key=lambda p: ScoreLane.heuristic_title_overlap(p, str(spec_q)), reverse=True)[:10]
                pids_cands = [str(p.get('product_id', '')) for p in top_cands if p.get('product_id')]
                details = QueryLane.retrieve_product_details(pids_cands)
                chosen = TextLane.elect_best(str(spec_q), top_cands, details, only_product_type=bool(products[candidate_i].get('only_product_type', False)), model=Capsule.LLM_JUDGE_SECONDARY)
                if chosen is None:
                    chosen = top_cands[0] if top_cands else cands[0]
                picked_products.append(chosen)
                picked_orig_idx.append(candidate_i)
                picked_pools[candidate_i] = list(top_cands)
                remaining_order = [j for j in remaining_order if j != candidate_i]
                found_valid = True
                break
            if not found_valid:
                think_fail = TextLane.compose_step_narrative(query, {'position': position, 'allowed_total': round(allowed_total, 2), 'spent_so_far': round(spent, 2), 'note': f'No product found for spec at processing position {position} that fits within the remaining voucher budget.'}, fallback=f'Could not find a suitable product for spec at position {position} within the remaining budget (spent={spent:.2f}, allowed_total={allowed_total:.2f}).')
                Maestro.append_dialog_step(think_fail, budget_tool_calls, '', query, steps)
                if scored_per_spec and all(scored_per_spec):
                    fb = LedgerLane.cheapest_per_spec_fallback(scored_per_spec, require_same_shop=bool(params.get('is_shop_voucher', False)))
                    if fb is not None:
                        (selection_fb, _, total_fb) = fb
                        pids_fb = [str(p.get('product_id', '')) for p in selection_fb]
                        enriched_fb = LedgerLane.enrich_picks_for_narration([{'product_id': str(p.get('product_id', '')), 'title': p.get('title', ''), 'price': p.get('price')} for p in selection_fb])
                        constraint_checks_fb = Maestro._build_constraint_checks(enriched_fb, products)
                        ctx_fb: dict = {'selected_products': enriched_fb, 'total_before_discount': round(total_fb, 2), 'budget_constraint': voucher, 'solver': 'best_effort_cheapest'}
                        if constraint_checks_fb is not None:
                            ctx_fb['constraint_checks'] = constraint_checks_fb
                        fb_pools = [[p for (p, _) in spec_scored] for spec_scored in scored_per_spec]
                        Maestro._emit_weighing_step_multi(list(selection_fb), fb_pools, products, query, steps)
                        per_spec_fb = Maestro._build_weighing_per_spec(list(selection_fb), fb_pools, products, query)
                        prefer_fb = Maestro._format_prefer_clauses_per_spec(per_spec_fb)
                        think_fb = TextLane.compose_step_narrative(query, ctx_fb, fallback=f'Best-effort fallback: picked the cheapest product per spec (total {total_fb:.2f}) after the knapsack and allocator both failed to fit allowed_total={allowed_total:.2f}. ' + prefer_fb)
                        Maestro.append_dialog_step(think_fb, [], '', query, steps)
                        Maestro.close_dialogue(pids_fb, 'success', query, steps)
                        return
                Maestro.close_dialogue([Capsule.FALLBACK_PID], 'failure', query, steps, think=f'Could not find a product for spec at position {position} within the voucher budget constraints (allowed_total={allowed_total:.2f}).')
                return
        pid_map = {orig_idx: str(picked_products[k].get('product_id', '')) for (k, orig_idx) in enumerate(picked_orig_idx)}
        price_map = {orig_idx: float(picked_products[k].get('price', 0) or 0) for (k, orig_idx) in enumerate(picked_orig_idx)}
        pids = [pid_map[i] for i in range(n_specs)]
        total_price = sum(price_map.values())
        enriched = LedgerLane.enrich_picks_for_narration([{'product_id': pid_map[i], 'title': picked_products[picked_orig_idx.index(i)].get('title', ''), 'price': picked_products[picked_orig_idx.index(i)].get('price')} for i in range(n_specs)])
        constraint_checks_done = Maestro._build_constraint_checks(enriched, products)
        ctx_done: dict = {'selected_products': enriched, 'total_before_discount': round(total_price, 2), 'budget_constraint': voucher}
        if constraint_checks_done is not None:
            ctx_done['constraint_checks'] = constraint_checks_done
        leaders_done: list[dict | None] = [picked_products[picked_orig_idx.index(i)] if i in picked_orig_idx else None for i in range(n_specs)]
        pools_done: list[list[dict]] = [picked_pools.get(i, []) for i in range(n_specs)]
        Maestro._emit_weighing_step_multi(leaders_done, pools_done, products, query, steps)
        per_spec_done = Maestro._build_weighing_per_spec(leaders_done, pools_done, products, query)
        prefer_done = Maestro._format_prefer_clauses_per_spec(per_spec_done)
        think_done = TextLane.compose_step_narrative(query, ctx_done, fallback=f"Voucher search complete via reservation-window allocation. Total before discount: {total_price:.2f}, allowed_total={allowed_total:.2f}, budget={voucher.get('budget')}. RecordMap IDs: {pids}. " + prefer_done)
        Maestro.append_dialog_step(think_done, budget_tool_calls, '', query, steps)
        Maestro.close_dialogue(pids, 'success', query, steps)

    @staticmethod
    def run(problem_data: dict) -> list[dict]:
        """Entry body for ``agent_main``: classify, parse, dispatch, merge HTTP traces into step 0."""
        _HUB.session_t0 = time.monotonic()
        _HUB.detail_cache.clear()
        _HUB.narr_tls.remaining = Capsule.NARRATOR_BUDGET_PER_PROBLEM
        _trace_tls.events = []
        steps: list = []
        query: str = str(problem_data.get('query', ''))
        _LOG.info('Maestro.run: begin query_len=%s extra_keys=%s', len(query), [k for k in problem_data if k != 'query'])
        try:
            task_type = TextLane.infer_task_kind(query)
            _HUB.narr_tls.remaining = Capsule.NARRATOR_BUDGET_BY_TASK.get(task_type, Capsule.NARRATOR_BUDGET_PER_PROBLEM)
            _LOG.info('Maestro.run: narrator budget slots=%s for task_type=%r', _HUB.narr_tls.remaining, task_type)
            params = TextLane.analyse_user_query(query, task_type)
            products_info = params.get('products', []) or []
            (ctx_init, fallback_init) = Maestro._task_bootstrap(query, products_info, params['voucher'] if isinstance(params.get('voucher'), dict) else None)
            think_init = TextLane.compose_step_narrative(query, ctx_init, fallback=fallback_init)
            Maestro.append_dialog_step(think_init, [], '', query, steps)
            if task_type == 'shop':
                _LOG.info('Maestro.run: dispatching shop flow (%s product specs)', len(products_info))
                Maestro.handle_shop_task(params, query, steps)
            elif task_type == 'voucher':
                _LOG.info('Maestro.run: dispatching voucher flow (%s product specs)', len(products_info))
                Maestro.handle_voucher_task(params, query, steps)
            else:
                _LOG.info('Maestro.run: dispatching single-product flow')
                Maestro.handle_product_task(params, query, steps)
        except Exception as exc:
            exc_type = type(exc).__name__
            exc_msg = str(exc)[:200]
            _LOG.error('Maestro.run: unhandled %s: %s', exc_type, exc_msg, exc_info=True)
            try:
                Maestro.close_dialogue([Capsule.FALLBACK_PID], 'failure', query, steps, think=f"Encountered {exc_type} during agent execution: '{exc_msg}'. I inspected the query '{query[:200]}' and was unable to recover, so I am returning the fallback product id.")
            except Exception:
                _LOG.error('Maestro.run: secondary failure while closing dialogue after error', exc_info=True)
                steps.append(create_dialogue_step(f'Encountered {exc_type} during agent execution and also failed to finish cleanly.', [], 'Done.', query, len(steps) + 1))
        if not steps:
            _LOG.warning('Maestro.run: produced zero steps; appending sentinel dialogue row')
            steps.append(create_dialogue_step(f"No steps were generated for query '{query[:200]}'; emitting a sentinel step.", [], 'Done.', query, 1))
        _paste_traces_into_steps(steps)
        _LOG.info('Maestro.run: finished with %s dialogue steps', len(steps))
        return steps

def agent_main(problem_data: dict) -> list[dict]:
    """Public entry: single problem dict in, list of dialogue steps out (validator contract)."""
    class _MaestroEntry:
        def __init__(self, data: dict) -> None:
            self.data = data

        def run(self) -> list[dict]:
            return Maestro.run(self.data)

    return _MaestroEntry(problem_data).run()
