from __future__ import annotations



import json
import logging
import re
import time
import threading
import dataclasses
from dataclasses import dataclass
from collections import defaultdict
from collections.abc import Sequence
from os import getenv
from typing import Any
from typing import NamedTuple as _NamedTuple
from urllib.parse import quote_plus
from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call
logging.basicConfig(level=logging.INFO)
P_logger = logging.getLogger(__name__)
P_ListingRow = dict[str, Any]
P_SpecEntry = dict[str, Any]
P__CHUTES_MODELS: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'VOUCHER_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'PRODUCT_RANK_': 'deepseek-ai/DeepSeek-V3-0324-TEE', 'FINAL_FALLBAC_': 'google/gemma-4-31B-turbo-TEE', 'BACKUP_LLM_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'SHOP_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'PICK_CHAIN': ['google/gemma-4-31B-turbo-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE'], 'SCORE_CHAIN': ['deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE']}
P__OPENROUTER_MODELS: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_': 'deepseek/deepseek-v3.2', 'FINAL_FALLBAC_': 'google/gemma-4-31b-it', 'PRODUCT_RANK_': 'deepseek/deepseek-v3.2', 'BACKUP_LLM_': 'deepseek/deepseek-chat-v3.1', 'SHOP_PARSE_': 'deepseek/deepseek-v3.2', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']}
P__MODEL_REGISTRY: dict[str, dict] = {'chutes': P__CHUTES_MODELS, 'openrouter': P__OPENROUTER_MODELS}

class P__ModelRegistry:
    """Resolve LLM model IDs from ``INFERENCE_PROVIDER`` and the provider tables."""
    _default_provider = 'openrouter'

    @classmethod
    def active_provider(cls) -> str:
        return getenv('INFERENCE_PROVIDER', cls._default_provider)

    @classmethod
    def lookup(cls, key: str) -> str:
        provider = cls.active_provider()
        registry = P__MODEL_REGISTRY.get(provider) or P__OPENROUTER_MODELS
        return registry[key]

def P__active_provider() -> str:
    return P__ModelRegistry.active_provider()

def P__lookup_model(key: str) -> str:
    return P__ModelRegistry.lookup(key)
P__RX_MULTI_SPLIT = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
P__RX_BUDGET_ANCHOR = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
P_RANK_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
P_PARSE_STOPWORDS = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}
P_SESSION_TIMEOUT_SEC: float = 250.0
P_SENTINEL_PID: str = '0'
P_DEFAULT_QUERY: str = 'product'
P_SEARCH_API_PATH: str = '/search/find_product'
P_MAX_RPM: int = 90
P_RATE_WINDOW_SECS: float = 60.0
P_MIN_CALL_INTERVAL_SECS: float = 0.7
P_API_GAP_SECS: float = 0.5
P_API_MAX_RETRIES: int = 3
P_API_BACKOFF_SECS: float = 1.0
P_LLM_RETRY_MAX: int = 1
P_RESULT_TRIM_MAX: int = 10
P_FAST_ACCEPT_SCORE: float = 8.0
P_LOW_JUDGE_SCORE: float = 6.0
P_PRODUCT_PROBE_ELAPSED_MAX: float = 220.0
P_PRODUCT_FINALISE_ELAPSED_MAX: float = 250.0
P_POOL_LIMIT: int = 10
P_PRICE_DIVISOR: int = 100000
P_SHOP_SCORE_MIN: float = 6.0
P_SHOP_TOP_N: int = 7
P_ANCHOR_SHOP_LIMIT: int = 12
P_ANCHOR_TIMEOUT_SEC: float = 10.0
P_TWO_SPEC_TOP_SHOPS: int = 6
P_TWO_SPEC_BIDIR_POOL_CAP: int = 60
P_TWO_SPEC_COLLECT_CAP: int = 20
P_TWO_SPEC_SCORE_FLOOR: float = 5.0
P_THREE_SPEC_TOP_SHOPS: int = 3
P_THREE_SPEC_POOL_CAP: int = 60
P_THREE_SPEC_PER_SHOP_LIMIT: int = 10
P_THREE_SPEC_COLLECT_CAP: int = 20
P_SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS: frozenset[int] = frozenset()
P_RANK_SKIP_SHOP_ID: int = 1
P_RANK_SKIP_NO_OTHER_SPEC_HIT: int = 2
P_RANK_SKIP_ANCHOR_PRICE: int = 3
P_RANK_SKIP_VOUCHER_BAND: int = 4
P_RANK_SKIP_VOUCHER_PRICE_HIT: int = 5
P_VOUCHER_SCORE_FLOOR: float = 5.0
P_MIN_SWAP_DELTA: float = 1.0
P_BUDGET_SWAP_LIMIT: int = 64
P_PRODUCT_TASK_SHORTLIST: int = 10
P_PRODUCT_BATCH_SCORE_CAP: int = 15
P_PRODUCT_ENABLE_SELF_CONSISTENCY: bool = True
P_PRODUCT_SELF_CONSISTENCY_GAP: float = 1.5
P_ONLY_TYPE_NOTE: str = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
P__PROMPT_PREAMBLE = 'Input format: a JSON object with:\n  * "query" — the raw user request (always present).\n  * "regex_hints" (optional) — deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) — catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals — your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
P_PROMPT_PARSE_PRODUCT = P__PROMPT_PREAMBLE + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * Exclude any service/shipping wording.\n  * Fuse "<number> <unit>" pairs into one token using the standard short form (e.g. "10 ml" -> "10ml").\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n\nRules for price_range:\n  * "500-1200" -> bounded, "500-" -> min only, "-1200" -> max only, null if not stated.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\nRules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
P_PROMPT_PARSE_SHOP = P__PROMPT_PREAMBLE + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nRules for order (metadata for downstream tie-breaking only — never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking — do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
P_PROMPT_PARSE_VOUCHER = P__PROMPT_PREAMBLE + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for order (metadata for downstream tie-breaking only — never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking — do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
P_PROMPT_BATCH_SCORER = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" — any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant — do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
P_PROMPT_ITEM_JUDGE = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for — compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 — every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 — every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 — most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 — core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 — partial product-type match with multiple misses.\n  0-1 — wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
P_PRODUCT_PARSE_ = P__lookup_model('PRODUCT_PARSE_')
P_VOUCHER_PARSE_ = P__lookup_model('VOUCHER_PARSE_')
P_PRODUCT_RANK_ = P__lookup_model('PRODUCT_RANK_')
P_FINAL_FALLBAC_ = P__lookup_model('FINAL_FALLBAC_')
P_BACKUP_LLM_ = P__lookup_model('BACKUP_LLM_')
P_SHOP_PARSE_ = P__lookup_model('SHOP_PARSE_')
P__ACL_EVENT_FIELDS = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
P__acl_local = threading.local()

class P__AclTrace:
    """Thread-local HTTP / inference trace buffer for dialogue ``extra_info``."""

    @staticmethod
    def reset() -> None:
        setattr(P__acl_local, 'events', [])

    @staticmethod
    def get_events() -> list[dict]:
        event_buf = getattr(P__acl_local, 'events', None)
        if isinstance(event_buf, list):
            return event_buf
        fresh: list[dict] = []
        setattr(P__acl_local, 'events', fresh)
        return fresh

    @staticmethod
    def extract_usage(response: Any) -> tuple[int | None, dict | None]:
        if not isinstance(response, dict):
            return (None, None)
        usage_block = response.get('usage')
        if not isinstance(usage_block, dict):
            return (None, None)
        return (usage_block.get('completion_tokens'), usage_block)

    @staticmethod
    def extract_pids(path: str, response: Any) -> list[str]:
        if P_SEARCH_API_PATH not in path or not isinstance(response, list):
            return []
        return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]

    @classmethod
    def stamp_event_shell(cls, kind: str, method: str, path: str, elapsed_ms: float, response: Any) -> tuple[dict, dict | None]:
        completion_tokens, usage_block = cls.extract_usage(response)
        ts = time.time()
        event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
        return (event, usage_block)

    @classmethod
    def merge_request_metadata(cls, event: dict, params: Any, json_data: Any, usage_block: dict | None, path: str, response: Any) -> None:
        if isinstance(params, dict) and params:
            event['params'] = {k: v for k, v in params.items() if v is not None}
        if isinstance(json_data, dict) and json_data.get('model'):
            event['json_data'] = {'model': json_data['model']}
        if usage_block is not None:
            event['response'] = {'usage': usage_block}
        pids = cls.extract_pids(path, response)
        if pids:
            event['result_product_ids'] = pids

    @classmethod
    def record(cls, kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        event, usage_block = cls.stamp_event_shell(kind, method, path, elapsed_ms, response)
        cls.merge_request_metadata(event, params, json_data, usage_block, path, response)
        cls.get_events().append(event)

    @classmethod
    def attach_to_steps(cls, steps: list[dict]) -> None:
        if not steps:
            return
        trace = [row for row in ({k: ev[k] for k in P__ACL_EVENT_FIELDS if k in ev} for ev in cls.get_events()) if row]
        if not trace:
            return
        info = steps[0].get('extra_info')
        if not isinstance(info, dict):
            info = {}
            steps[0]['extra_info'] = info
        info['proxy_calls'] = trace

def P__trace_reset() -> None:
    P__AclTrace.reset()

def P__acl_get_events() -> list[dict]:
    return P__AclTrace.get_events()

def P__acl_extract_usage(response: Any) -> tuple[int | None, dict | None]:
    return P__AclTrace.extract_usage(response)

def P__acl_extract_pids(path: str, response: Any) -> list[str]:
    return P__AclTrace.extract_pids(path, response)

def P__acl_stamp_event_shell(kind: str, method: str, path: str, elapsed_ms: float, response: Any) -> tuple[dict, dict | None]:
    return P__AclTrace.stamp_event_shell(kind, method, path, elapsed_ms, response)

def P__acl_merge_request_metadata(event: dict, params: Any, json_data: Any, usage_block: dict | None, path: str, response: Any) -> None:
    P__AclTrace.merge_request_metadata(event, params, json_data, usage_block, path, response)

def P__acl_record(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
    P__AclTrace.record(kind, method, path, elapsed_ms, response, params=params, json_data=json_data)

def P__trace_attach(steps: list[dict]) -> None:
    P__AclTrace.attach_to_steps(steps)

class P__RateLimiter:
    """Token-bucket style rate limiter (RPM cap + minimum inter-call gap)."""

    def __init__(self, max_rpm: int, window: float, min_gap: float) -> None:
        self._max_rpm = max_rpm
        self._window = window
        self._min_gap = min_gap
        self._history: list[float] = []
        self._lock = threading.Lock()

    @staticmethod
    def _prune_expired(history: list[float], window: float, now: float) -> None:
        expiry = now - window
        while history and history[0] <= expiry:
            history.pop(0)

    @staticmethod
    def _min_gap_delay(history: list[float], min_gap: float, now: float) -> float:
        delay = 0.0
        if history:
            gap = now - history[-1]
            if gap < min_gap:
                delay = min_gap - gap
        return delay

    @staticmethod
    def _window_backlog_delay(history: list[float], max_rpm: int, window: float, now: float) -> float:
        if len(history) >= max_rpm:
            return window - (now - history[0])
        return 0.0

    def _compute_delay(self, now: float) -> float:
        self._prune_expired(self._history, self._window, now)
        delay = self._min_gap_delay(self._history, self._min_gap, now)
        delay = max(delay, self._window_backlog_delay(self._history, self._max_rpm, self._window, now))
        return delay

    def acquire(self) -> None:
        while True:
            with self._lock:
                now = time.monotonic()
                wait = self._compute_delay(now)
                if wait <= 0:
                    self._history.append(now)
                    return
            time.sleep(wait)
P__rpm_acquire = P__RateLimiter(P_MAX_RPM, P_RATE_WINDOW_SECS, P_MIN_CALL_INTERVAL_SECS).acquire

class P__TracedProxy:
    """Wraps a ProxyClient to record every HTTP round-trip in the trace buffer."""

    def __init__(self, upstream: ProxyClient, label: str) -> None:
        self._upstream = upstream
        self._label = label

    def __getattr__(self, name: str):
        return getattr(self._upstream, name)

    @staticmethod
    def _upstream_request(upstream: ProxyClient, method: str, path: str, *, params: Any, json_data: Any, kw: dict[str, Any]):
        if method == 'POST':
            return upstream.post(path, json_data=json_data, **kw)
        return upstream.get(path, params=params, **kw)

    @staticmethod
    def _finalize_record(label: str, method: str, path: str, started_wallclock: float, response: Any, *, params: Any, json_data: Any) -> None:
        P__AclTrace.record(label, method, path, (time.time() - started_wallclock) * 1000, response, params=params, json_data=json_data)

    def _roundtrip(self, method: str, path: str, params: Any=None, json_data: Any=None, **kw):
        t0 = time.time()
        resp = None
        try:
            resp = self._upstream_request(self._upstream, method, path, params=params, json_data=json_data, kw=kw)
            return resp
        finally:
            self._finalize_record(self._label, method, path, t0, resp, params=params, json_data=json_data)

    def post(self, path: str, json_data=None, **kw):
        return self._roundtrip('POST', path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        return self._roundtrip('GET', path, params=params, **kw)
P__llm_transport = P__TracedProxy(ProxyClient(timeout=120, max_retries=5), 'inference')
P__search_transport = P__TracedProxy(ProxyClient(timeout=30, max_retries=3), 'search')
P__LLM_CHAT_COMPLETIONS_PATH: str = '/inference/chat/completions'
P__LLM_NONSTREAM_TEMPERATURE: float = 0.5
P__CANDIDATE_ELECTOR_NULL_PIDS: frozenset[str] = frozenset({'', 'none', 'null', '0', 'undefined', 'n/a'})

class P__LlmPayloadBuilder:
    """Build non-streaming chat completion request payloads."""

    @staticmethod
    def messages(system_text: str, user_text: str) -> list[dict[str, Any]]:
        return [{'role': 'system', 'content': system_text}, {'role': 'user', 'content': user_text}]

    @staticmethod
    def request_body(model: str, messages: list[dict[str, Any]]) -> dict[str, Any]:
        return {'model': model, 'temperature': P__LLM_NONSTREAM_TEMPERATURE, 'stream': False, 'messages': messages}

def P__llm_nonstream_messages(system_text: str, user_text: str) -> list[dict[str, Any]]:
    return P__LlmPayloadBuilder.messages(system_text, user_text)

def P__llm_nonstream_request_body(model: str, messages: list[dict[str, Any]]) -> dict[str, Any]:
    return P__LlmPayloadBuilder.request_body(model, messages)

def P__rate_limited_search_get(path: str, params: dict | None=None):
    P__rpm_acquire()
    return P__search_transport.get(path, params)
P__pipeline_start: float = 0.0
P__detail_cache: dict[str, dict] = {}
P__last_tool_call_ts: float = 0.0

def P__budget_sec_left() -> float:
    if P__pipeline_start <= 0:
        return P_SESSION_TIMEOUT_SEC
    return P_SESSION_TIMEOUT_SEC - (time.monotonic() - P__pipeline_start)

class P__ToolApiGateway:
    """Rate-spaced, retried wrapper around ``execute_tool_call``."""

    @staticmethod
    def _enforce_spacing() -> None:
        global P__last_tool_call_ts
        elapsed_since_last = time.monotonic() - P__last_tool_call_ts
        if elapsed_since_last < P_API_GAP_SECS:
            time.sleep(P_API_GAP_SECS - elapsed_since_last)

    @staticmethod
    def _execute_once(tool_name: str, params: dict) -> dict:
        global P__last_tool_call_ts
        call_result = P__exec_tool(tool_name, params)
        P__last_tool_call_ts = time.monotonic()
        return call_result

    @classmethod
    def call(cls, tool_name: str, params: dict) -> dict:
        cls._enforce_spacing()
        attempt_idx = 0
        while True:
            try:
                return cls._execute_once(tool_name, params)
            except Exception:
                attempt_idx += 1
                if attempt_idx >= P_API_MAX_RETRIES:
                    raise
                wait_secs = P_API_BACKOFF_SECS * 2 ** (attempt_idx - 1)
                P_logger.warning('Tool call %s failed (attempt %d/%d), retrying in %.1fs', tool_name, attempt_idx, P_API_MAX_RETRIES, wait_secs)
                time.sleep(wait_secs)

def P__tool_api_enforce_spacing() -> None:
    P__ToolApiGateway._enforce_spacing()

def P__tool_api_execute_once(tool_name: str, params: dict) -> dict:
    return P__ToolApiGateway._execute_once(tool_name, params)

def P__call_api(tool_name: str, params: dict) -> dict:
    return P__ToolApiGateway.call(tool_name, params)

class P__DataNormalizer:
    """Parse, clean, and dedupe listing / search payloads."""

    @staticmethod
    def float_or_none(text: str) -> float | None:
        try:
            return float(text)
        except (ValueError, TypeError):
            return None

    @classmethod
    def normalise_service(cls, service: str | None) -> str | None:
        if not service:
            return service
        if service == 'default':
            return None
        parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
        return ','.join(parts) or None

    @staticmethod
    def norm_voucher(raw: dict | None) -> dict:
        src = raw or {}
        out: dict[str, Any] = {'discount_type': src.get('discount_type', 'percentage')}
        for field in ('discount_value', 'threshold', 'cap', 'budget'):
            out[field] = float(src.get(field, 0))
        return out

    @classmethod
    def parse_price_str(cls, price_range: str) -> tuple:
        if not price_range or not isinstance(price_range, str):
            return (None, None)
        left_raw, sep, right_raw = price_range.partition('-')
        if not sep:
            return (None, None)
        left, right = (left_raw.strip(), right_raw.strip())
        return (cls.float_or_none(left) if left else None, cls.float_or_none(right) if right else None)

    @classmethod
    def parse_price_opt(cls, price_range: str | None) -> tuple[float | None, float | None]:
        if not price_range:
            return (None, None)
        s = str(price_range).strip()
        if '-' not in s:
            v = cls.float_or_none(s)
            return (None, v) if v is not None else (None, None)
        sep_idx = s.index('-')
        lo_part, hi_part = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
        return (cls.float_or_none(lo_part) if lo_part else None, cls.float_or_none(hi_part) if hi_part else None)

    @staticmethod
    def clean_keywords(text: str | None) -> str:
        if not text:
            return P_DEFAULT_QUERY
        unique_tokens = list(dict.fromkeys((tok for tok in text.lower().split() if tok not in P_RANK_STOPWORDS)))
        return ' '.join(unique_tokens) if unique_tokens else P_DEFAULT_QUERY

    @classmethod
    def clean_product_entry(cls, prod: dict) -> dict:
        cleaned = dict(prod)
        for field in ('keywords', 'q'):
            if field in cleaned:
                cleaned[field] = cls.clean_keywords(cleaned.get(field))
        return cleaned

    @classmethod
    def clean_search_params(cls, params: dict) -> dict:
        out = dict(params)
        raw_products = out.get('products') or []
        cleaned_products = [cls.clean_product_entry(p) for p in raw_products if isinstance(p, dict)]
        if cleaned_products:
            out['products'] = cleaned_products
        return out

    @staticmethod
    def deduplicate(products: list) -> list:
        seen: set[str] = set()
        result: list = []
        for entry in products:
            pid = str(entry.get('product_id', ''))
            if not pid or pid in seen:
                continue
            seen.add(pid)
            result.append(entry)
        return result

    @staticmethod
    def unique_nonempty_ids(ids: list) -> list[str]:
        seen: set[str] = set()
        out: list[str] = []
        for raw in ids:
            val = str(raw).strip()
            if not val or val in seen:
                continue
            seen.add(val)
            out.append(val)
        return out

    @classmethod
    def join_ids(cls, ids: list, expected_order: list=None) -> str:
        deduped = cls.unique_nonempty_ids(ids)
        if expected_order:
            order_index = {eid: i for i, eid in enumerate(expected_order)}
            fallback = len(expected_order)
            deduped.sort(key=lambda eid: order_index.get(eid, fallback))
        return ','.join(deduped) if deduped else P_SENTINEL_PID

def P__float_or_none(text: str) -> float | None:
    return P__DataNormalizer.float_or_none(text)

def P__normalise_service(service: str | None) -> str | None:
    return P__DataNormalizer.normalise_service(service)

def P__norm_voucher(raw: dict | None) -> dict:
    return P__DataNormalizer.norm_voucher(raw)

def P__parse_price_str(price_range: str) -> tuple:
    return P__DataNormalizer.parse_price_str(price_range)

def P__parse_price_opt(price_range: str | None) -> tuple[float | None, float | None]:
    return P__DataNormalizer.parse_price_opt(price_range)

def P__clean_keywords(text: str | None) -> str:
    return P__DataNormalizer.clean_keywords(text)

def P__clean_product_entry(prod: dict) -> dict:
    return P__DataNormalizer.clean_product_entry(prod)

def P__clean_search_params(params: dict) -> dict:
    return P__DataNormalizer.clean_search_params(params)

def P__deduplicate(products: list) -> list:
    return P__DataNormalizer.deduplicate(products)

def P__unique_nonempty_ids(ids: list) -> list[str]:
    return P__DataNormalizer.unique_nonempty_ids(ids)

def P__join_ids(ids: list, expected_order: list=None) -> str:
    return P__DataNormalizer.join_ids(ids, expected_order)

def P__find_product_build_request(q: str, page: int, shop_id: str | None, price: str | None, sort: str | None, service: str | None) -> dict[str, Any]:
    payload = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
    if payload.get('sort') == 'default':
        payload.pop('sort')
    norm_svc = P__normalise_service(payload.get('service'))
    if norm_svc is not None:
        payload['service'] = norm_svc
    elif 'service' in payload:
        payload.pop('service')
    return payload

def P__find_product_fetch_with_service_fallback(params: dict[str, Any]) -> list[dict]:
    primary = P__rate_limited_search_get('/search/find_product', params) or []
    if not primary and params.get('service'):
        retry = dict(params)
        retry.pop('service', None)
        return P__rate_limited_search_get('/search/find_product', retry) or []
    return primary

@Tool
def P_find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    req = P__find_product_build_request(q, page, shop_id, price, sort, service)
    return P__find_product_fetch_with_service_fallback(req)

def P__voucher_price_list_from_csv(product_prices: str) -> list[float] | None:
    try:
        return [float(x.strip()) for x in str(product_prices).split(',')]
    except ValueError:
        return None

def P__voucher_totals_from_rules(prices: list[float], voucher_type: str, discount_value: float, threshold: float, cap: float) -> tuple[float, float, float, bool]:
    total = sum(prices)
    discount = 0.0
    applied = False
    if total >= threshold:
        applied = True
        if voucher_type == 'fixed':
            discount = discount_value
        elif voucher_type == 'percentage':
            discount = total * (discount_value / 100.0)
            if cap > 0:
                discount = min(discount, cap)
    final = total - discount
    return (total, discount, final, applied)

@Tool
def P_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
    prices = P__voucher_price_list_from_csv(product_prices)
    if prices is None:
        return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
    total, discount, final, applied = P__voucher_totals_from_rules(prices, voucher_type, discount_value, threshold, cap)
    return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(final, 2), 'within_budget': final <= budget, 'voucher_applied': applied, 'budget': budget}

@Tool
def P_recommend_product(product_ids: str) -> str:
    return f'Having recommended the products to the user: {product_ids}.'

@Tool
def P_terminate(status: str='success') -> str:
    return f'The interaction has been completed with status: {status}'

def P__load_details(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}
    missing = [pid for pid in product_ids if pid not in P__detail_cache]
    chunk_size = 10
    idx = 0
    while idx < len(missing):
        chunk = missing[idx:idx + chunk_size]
        idx += chunk_size
        api_result = P__rate_limited_search_get('/search/view_product_information', {'product_ids': ','.join(chunk)})
        if isinstance(api_result, list):
            for item in api_result:
                P__detail_cache[str(item.get('product_id', ''))] = item
    return {pid: P__detail_cache[pid] for pid in product_ids if pid in P__detail_cache}

def P__normalise_sku_options(sku_raw: Any) -> list[dict]:
    """Normalise sku_options to a list of {name, values} dicts regardless of source shape."""
    result: list[dict] = []
    if isinstance(sku_raw, list):
        for row in sku_raw:
            if not isinstance(row, dict):
                continue
            vals = row.get('values', [])
            if not isinstance(vals, list):
                vals = list(vals.values()) if isinstance(vals, dict) else []
            result.append({'name': row.get('name'), 'values': vals[:5]})
    elif isinstance(sku_raw, dict):
        attr_map: dict[str, list] = {}
        for variant in sku_raw.values():
            if not isinstance(variant, dict):
                continue
            for attr_name, attr_val in variant.items():
                bucket = attr_map.setdefault(attr_name, [])
                if attr_val not in bucket:
                    bucket.append(attr_val)
        for attr_name, values in attr_map.items():
            result.append({'name': attr_name, 'values': values[:5]})
    return result

def P__enrich_listings(product_summaries: list[dict]) -> list[dict]:
    try:
        P__load_details([str(s.get('product_id', '')) for s in product_summaries])
    except Exception:
        P_logger.warning('_enrich_listings: detail fetch failed', exc_info=True)
    enriched: list[dict] = []
    for summary in product_summaries:
        pid = str(summary.get('product_id', ''))
        try:
            detail = P__detail_cache.get(pid) or {}
            title = summary.get('title') or (detail.get('title', '') if detail else '')
            price = summary.get('price')
            if price is None and detail:
                price = detail.get('price')
            entry: dict = {'product_id': pid, 'title': title, 'price': price}
            if detail:
                norm_skus = P__normalise_sku_options(detail.get('sku_options') or [])
                if norm_skus:
                    entry['sku_options'] = norm_skus[:3]
                attrs = detail.get('attributes') or {}
                if isinstance(attrs, dict) and attrs:
                    entry['attributes'] = dict(list(attrs.items())[:8])
                svcs = detail.get('service_tags') or detail.get('services') or []
                if isinstance(svcs, list) and svcs:
                    entry['service_tags'] = svcs[:6]
        except Exception:
            P_logger.warning('_enrich_listings: failed for product_id=%s', pid, exc_info=True)
            entry = {'product_id': pid, 'title': summary.get('title', ''), 'price': summary.get('price')}
        enriched.append(entry)
    return enriched

def P__fallback_chain(model: str) -> list[str]:
    """Return [env_override] when set, otherwise [model, PRODUCT_RANK_]."""
    sandbox = getenv('SANDBOX_MODEL')
    return [sandbox] if sandbox else [model, P_PRODUCT_RANK_, P_FINAL_FALLBAC_]

def P__elect_model_seq() -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    provider_models = P__MODEL_REGISTRY.get(P__active_provider()) or P__OPENROUTER_MODELS
    return provider_models['PICK_CHAIN']

def P__score_model_seq() -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    provider_models = P__MODEL_REGISTRY.get(P__active_provider()) or P__OPENROUTER_MODELS
    return provider_models['SCORE_CHAIN']

def P__tokenize_query(query_text: str) -> list[str]:
    return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in P_RANK_STOPWORDS)))

def P__is_title_direct_match(word: str, title_words: set[str]) -> bool:
    if word in title_words:
        return True
    stem = word[:-1] if word.endswith('s') else f'{word}s'
    if stem in title_words:
        return True
    if len(word) < 3:
        return False
    return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

def P__is_title_partial_match(word: str, title_words: set[str]) -> bool:
    return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

def P__title_hit_score(query_words: list[str], title_words: set[str], title: str) -> float:
    """Shared title-overlap scoring loop used by all heuristic scorers."""
    score = 0.0
    for w in query_words:
        if P__is_title_direct_match(w, title_words):
            score += 2
        elif P__is_title_partial_match(w, title_words):
            score += 1
        if any((ch.isdigit() for ch in w)) and w in title:
            score += 2
    return score

def P__iter_detail_key_values(detail: P_ListingRow):
    for key, vals in (detail.get('attributes') or {}).items():
        yield (key, vals)
    for opts in (detail.get('sku_options') or {}).values():
        if isinstance(opts, dict):
            yield from opts.items()

def P__flatten_detail(detail: P_ListingRow) -> tuple[str, set[str]]:
    tokens: list[str] = []
    exact_vals: set[str] = set()
    for key, values in (detail.get('attributes') or {}).items():
        tokens.append(key.replace('_', ' '))
        for value in values if isinstance(values, list) else [values]:
            text = str(value).strip().lower()
            tokens.append(text)
            exact_vals.add(text)
    sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
    for key, value in P__iter_detail_key_values(sku_probe):
        text = str(value).strip().lower()
        tokens.extend((key.replace('_', ' '), text))
        exact_vals.add(text)
    return (' '.join(tokens).lower(), exact_vals)

def P__attr_score(query_words: list[str], detail: dict) -> float:
    """Attribute overlap scoring for the standard relevance scorer."""
    detail_text, exact_vals = P__flatten_detail(detail)
    detail_words = set(re.findall('\\b\\w+\\b', detail_text))
    total = 0.0
    for w in query_words:
        if f'{w}#' in exact_vals:
            total += 5
        elif w in exact_vals:
            total += 3
        elif w in detail_words:
            total += 2
    return total

def P__case_attr_score(query_words: list[str], detail: dict) -> float:
    """Attribute overlap scoring for the product-case scorer (higher base bonus)."""
    exact_vals: set[str] = set()
    attr_words: set[str] = set()
    for key, vals in (detail.get('attributes') or {}).items():
        attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
        for value in vals if isinstance(vals, list) else [vals]:
            text = str(value).strip().lower()
            exact_vals.add(text)
            attr_words.update(re.findall('\\b\\w+\\b', text))
    for key, value in P__iter_detail_key_values({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
        text = str(value).strip().lower()
        exact_vals.add(text)
        attr_words.update(re.findall('\\b\\w+\\b', text))
        attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
    score = 0.0
    for w in query_words:
        if w in exact_vals or f'{w}#' in exact_vals:
            score += 5
        elif w in attr_words:
            score += 2
    return score

def P__heuristic_score(product: P_ListingRow, query_text: str, detail: P_ListingRow | None=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = P__tokenize_query(query_text)
    score = P__title_hit_score(qw, title_words, title)
    if detail:
        score += P__attr_score(qw, detail)
    return score

def P__composite_score(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = P__tokenize_query(query_text)
    spec = parsed_spec or {}
    score = P__title_hit_score(qw, title_words, title)
    price_val = product.get('price')
    price_range_str = spec.get('price_range')
    if isinstance(price_val, (int, float)) and price_range_str:
        lo, hi = P__parse_price_str(price_range_str)
        outside = lo is not None and price_val < lo or (hi is not None and price_val > hi)
        score += -25 if outside else 5
    prod_svcs = set(product.get('service') or [])
    required_svc = spec.get('service')
    if required_svc:
        for svc in (s.strip() for s in required_svc.split(',') if s.strip()):
            score += 5 if svc in prod_svcs else -15
    elif prod_svcs:
        score -= 4 * sum((1 for svc in prod_svcs if svc not in {'COD', 'official'}))
    if detail:
        score += P__case_attr_score(qw, detail)
    return score

def P__parse_json_str(content: str) -> dict | None:
    cleaned = re.sub('<think(?:ing)?>.*?</think(?:ing)?>', '', content, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub('<reasoning>.*?</reasoning>', '', cleaned, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub('```json?\\s*|```\\s*', '', cleaned).strip()
    try:
        out = json.loads(cleaned)
        if isinstance(out, dict):
            return out
    except json.JSONDecodeError:
        pass
    start = cleaned.find('{')
    if start != -1:
        depth = 0
        in_str = False
        escape_next = False
        for i, ch in enumerate(cleaned[start:], start):
            if escape_next:
                escape_next = False
                continue
            if ch == '\\' and in_str:
                escape_next = True
                continue
            if ch == '"':
                in_str = not in_str
                continue
            if in_str:
                continue
            if ch == '{':
                depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0:
                    candidate = cleaned[start:i + 1]
                    try:
                        out = json.loads(candidate)
                        if isinstance(out, dict):
                            return out
                    except json.JSONDecodeError:
                        break
    brace_match = re.search('\\{.*\\}', content, re.DOTALL)
    if brace_match:
        try:
            out = json.loads(brace_match.group())
            if isinstance(out, dict):
                return out
        except json.JSONDecodeError:
            pass
    return None

def P__clip_strings(value: Any, max_len: int) -> Any:
    """Recursively trim strings in JSON-like values for bounded judge payloads."""
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [P__clip_strings(v, max_len) for v in value]
    if isinstance(value, dict):
        return {k: P__clip_strings(v, max_len) for k, v in value.items()}
    return value

def P__candidate_query_lexicon(query_text: str) -> set[str]:
    return {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in P_RANK_STOPWORDS}

def P__candidate_ranked_sku_overlap_rows(sku_options: Any, query_words: set[str]) -> list[tuple[int, dict]]:
    ranked_opts: list[tuple[int, dict]] = []
    for opt in sku_options.values():
        if isinstance(opt, dict):
            opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
            ranked_opts.append((len(query_words & opt_words), opt))
    return ranked_opts

def P__candidate_unique_sku_preview_sorted(ranked_opts: list[tuple[int, dict]]) -> list[dict]:
    seen_keys: set[str] = set()
    sku_preview: list[dict] = []
    for _, opt in sorted(ranked_opts, key=lambda t: t[0], reverse=True):
        key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
        if key not in seen_keys:
            seen_keys.add(key)
            sku_preview.append(opt)
    return sku_preview

def P__candidate_clip_attributes(raw_attrs: Any) -> dict:
    bounded_attrs: dict = {}
    if isinstance(raw_attrs, dict):
        for k, v in list(raw_attrs.items())[:8]:
            bounded_attrs[str(k)[:40]] = P__clip_strings(v, 80)
    return bounded_attrs

def P__candidate_short_title(product: dict) -> str:
    raw_title = str(product.get('title', ''))
    title = raw_title[:200] if len(raw_title) > 200 else raw_title
    return title

def P__build_candidate(product: dict, detail: dict | None, query_text: str) -> dict:
    """Bounded per-candidate record for shop scorer / product judge LLMs."""
    det = detail or {}
    sku_options = det.get('sku_options') or {}
    query_words = P__candidate_query_lexicon(query_text)
    ranked_opts = P__candidate_ranked_sku_overlap_rows(sku_options, query_words)
    sku_preview = P__candidate_unique_sku_preview_sorted(ranked_opts)
    bounded_attrs = P__candidate_clip_attributes(det.get('attributes') or {})
    title = P__candidate_short_title(product)
    return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [P__clip_strings(o, 80) for o in sku_preview[:8]]}

def P__score_listings_budget_lane(query_text: str, candidates: list[P_ListingRow]) -> list[tuple[P_ListingRow, float]]:
    return [(p, 7.0) for p in candidates if P__heuristic_score(p, query_text) > 0]

def P__score_listings_decode_score_array(raw_content: str) -> list | None:
    stripped = re.sub('```json?\\s*', '', raw_content)
    stripped = re.sub('```\\s*$', '', stripped).strip()
    score_list = None
    try:
        score_list = json.loads(stripped)
    except json.JSONDecodeError:
        array_match = re.search('\\[.*\\]', raw_content, re.DOTALL)
        if array_match:
            try:
                score_list = json.loads(array_match.group())
            except json.JSONDecodeError:
                pass
    if not isinstance(score_list, list):
        return None
    return score_list

def P__score_listings_collect_pid_scores(score_list: list) -> dict[str, float]:
    pid_to_score: dict[str, float] = {}
    for entry in score_list:
        if not isinstance(entry, dict):
            continue
        pid = str(entry.get('product_id', '')).strip()
        if not pid:
            continue
        try:
            pid_to_score[pid] = float(entry.get('score', 0))
        except (TypeError, ValueError):
            pid_to_score[pid] = 0.0
    return pid_to_score

def P__score_listings_zip_candidates(candidates: list[P_ListingRow], pid_to_score: dict[str, float]) -> list[tuple[P_ListingRow, float]]:
    scored = [(p, pid_to_score.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return scored

def P__score_listings_invoke_batch_scorer(model: str, user_content: str) -> Any:
    messages = P__llm_nonstream_messages(P_PROMPT_BATCH_SCORER, user_content)
    return P__llm_transport.post(P__LLM_CHAT_COMPLETIONS_PATH, json_data=P__llm_nonstream_request_body(model, messages))

def P__score_listings_fallback_heuristic(query_text: str, candidates: list[P_ListingRow]) -> list[tuple[P_ListingRow, float]]:
    scored = [(p, 7.0 if P__heuristic_score(p, query_text) > 0 else 0.0) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return scored

def P__score_listings(query_text: str, candidates: list[P_ListingRow], details: dict[str, dict], only_product_type: bool=False, model: str=P_BACKUP_LLM_) -> list[tuple[P_ListingRow, float]]:
    if not candidates:
        return []
    if P__budget_sec_left() < 35.0:
        return P__score_listings_budget_lane(query_text, candidates)
    payload = {'request': query_text, 'candidates': [P__build_candidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    for m in P__score_model_seq():
        attempt = 0
        while attempt < P_LLM_RETRY_MAX:
            attempt += 1
            llm_resp = P__score_listings_invoke_batch_scorer(m, user_content)
            if not (llm_resp and llm_resp.get('choices')):
                P_logger.warning('CandidateScorer: %s no response (attempt %d/%d)', m, attempt, P_LLM_RETRY_MAX)
                continue
            raw_content = llm_resp['choices'][0].get('message', {}).get('content', '')
            score_list = P__score_listings_decode_score_array(raw_content)
            if score_list is None:
                P_logger.warning('CandidateScorer: %s invalid JSON array (attempt %d/%d)', m, attempt, P_LLM_RETRY_MAX)
                continue
            pid_to_score = P__score_listings_collect_pid_scores(score_list)
            scored = P__score_listings_zip_candidates(candidates, pid_to_score)
            P_logger.info('CandidateScorer: %s scored %d products', m, len(scored))
            return scored
    P_logger.warning('CandidateScorer: all models exhausted, falling back to heuristic scoring')
    return P__score_listings_fallback_heuristic(query_text, candidates)

def P__elect_best_invoke_item_judge(model: str, user_content: str) -> Any:
    messages = P__llm_nonstream_messages(P_PROMPT_ITEM_JUDGE, user_content)
    return P__llm_transport.post(P__LLM_CHAT_COMPLETIONS_PATH, json_data=P__llm_nonstream_request_body(model, messages))

def P__elect_best_encode_payload(query_text: str, slice_c: list, details: dict[str, dict], only_product_type: bool) -> str:
    payload = {'request': query_text, 'candidates': [P__build_candidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
    return json.dumps(payload, ensure_ascii=False)

def P__elect_best_hydrate_choice(slice_c: list, best_pid: str, reason: str, rel_score: float, details: dict[str, dict], query_text: str) -> dict | None:
    for p in slice_c:
        if str(p.get('product_id', '')).strip() == best_pid:
            chosen = dict(p)
            det = details.get(str(p.get('product_id', '')))
            P__ground_reason(chosen, reason, rel_score, p, det, query_text)
            return chosen
    return None

def P__elect_best(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=P_FINAL_FALLBAC_, *, max_candidates: int=10) -> dict | None:
    if P__budget_sec_left() < 35.0:
        return None
    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    user_content = P__elect_best_encode_payload(query_text, slice_c, details, only_product_type)
    for m in P__elect_model_seq():
        for attempt in range(1, P_LLM_RETRY_MAX + 1):
            result = P__elect_best_invoke_item_judge(m, user_content)
            if not (result and result.get('choices')):
                P_logger.warning('CandidateElector: %s no response (attempt %d/%d)', m, attempt, P_LLM_RETRY_MAX)
                continue
            content = result['choices'][0].get('message', {}).get('content', '')
            parsed = P__parse_json_str(content)
            if not isinstance(parsed, dict):
                P_logger.warning('CandidateElector: %s invalid JSON (attempt %d/%d)', m, attempt, P_LLM_RETRY_MAX)
                continue
            best_pid = str(parsed.get('best_product_id', '') or '').strip()
            reason = str(parsed.get('reason', '')).strip()
            try:
                rel_score = float(parsed.get('relevance_score', 0))
            except (TypeError, ValueError):
                rel_score = 0.0
            P_logger.info('---------------llm-----product_id:  %s ----- reason: %s  score: %.1f', best_pid, reason, rel_score)
            if best_pid.lower() in P__CANDIDATE_ELECTOR_NULL_PIDS:
                P_logger.warning('CandidateElector: %s returned null/sentinel product_id (attempt %d/%d)', m, attempt, P_LLM_RETRY_MAX)
                continue
            chosen = P__elect_best_hydrate_choice(slice_c, best_pid, reason, rel_score, details, query_text)
            if chosen is not None:
                return chosen
            P_logger.warning('CandidateElector: %s returned unknown product_id=%s (attempt %d/%d)', m, best_pid, attempt, P_LLM_RETRY_MAX)
        P_logger.warning('CandidateElector: %s exhausted %d retries, trying next model', m, P_LLM_RETRY_MAX)
    P_logger.warning('CandidateElector: all models exhausted, falling back to heuristic top pick')
    if slice_c:
        return P__elect_best_heuristic_slice_pick(slice_c, query_text)
    return None

def P__elect_best_heuristic_slice_pick(slice_c: list, query_text: str) -> dict:
    fallback = max(slice_c, key=lambda p: P__heuristic_score(p, query_text))
    fallback = dict(fallback)
    fallback.setdefault('_llm_relevance_score', 0.0)
    fallback.setdefault('_llm_reason', 'heuristic fallback — LLM did not return a valid product_id')
    return fallback

def P__narrate_step(query: str, context: dict, fallback: str, force: bool=False) -> str:
    """Return fixed dialogue reasoning text (``fallback``). No narrator LLM."""
    _ = (query, context, force)
    return fallback

def P__product_detail_text(product: dict, detail: dict | None) -> str:
    """Flatten product title + attributes + sku_options into a single lowercase string."""
    fragments = [(product.get('title') or '').lower()]
    if isinstance(detail, dict):
        attrs = detail.get('attributes') or {}
        if isinstance(attrs, dict):
            for k, vs in attrs.items():
                fragments.append(str(k).lower().replace('_', ' '))
                if isinstance(vs, list):
                    fragments.extend((str(v).lower() for v in vs))
                else:
                    fragments.append(str(vs).lower())
        skus = detail.get('sku_options') or {}
        if isinstance(skus, dict):
            for opts in skus.values():
                if isinstance(opts, dict):
                    for k, v in opts.items():
                        fragments.append(str(k).lower().replace('_', ' '))
                        fragments.append(str(v).lower())
    return ' '.join(fragments)

def P__check_reason_refs(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
    haystack = P__product_detail_text(product, detail)
    query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in P_RANK_STOPWORDS}
    if not query_terms:
        return (True, [])
    reason_lower = (reason or '').lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return (len(missing) == 0, missing)

def P__sanitise_reason(original_reason: str, missing: list[str]) -> str:
    ms = ', '.join(sorted(missing))
    return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

def P__ground_reason(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    grounded, missing = P__check_reason_refs(reason, product, detail, query_text)
    result_product['_llm_relevance_score'] = relevance_score
    if grounded:
        result_product['_llm_reason'] = reason
        return
    result_product['_llm_reason'] = P__sanitise_reason(reason, missing)
    result_product['_llm_reason_ungrounded_terms'] = missing

def P__shrink_items(items: list) -> list:
    return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:P_RESULT_TRIM_MAX] if isinstance(item, dict)]

def P__compact_result(tool_call: dict) -> dict:
    if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
        return tool_call
    inner = tool_call.get('result')
    if isinstance(inner, dict) and isinstance(inner.get('result'), list):
        return {**tool_call, 'result': {**inner, 'result': P__shrink_items(inner['result'])}}
    if isinstance(inner, list):
        return {**tool_call, 'result': P__shrink_items(inner)}
    return tool_call

def P__verify_pick(*, title: str, price: Any, parsed_spec: dict) -> dict:
    title_lower = (title or '').lower()
    spec = parsed_spec or {}
    kw = [w for w in str(spec.get('keywords', '') or '').lower().split() if w]
    matched = [w for w in kw if w in title_lower]
    missing = [w for w in kw if w not in title_lower]
    price_ok: bool | None = None
    price_note = 'no price range was parsed from the query'
    price_range = spec.get('price_range')
    if price_range:
        try:
            lo, hi = P__parse_price_str(str(price_range))
            if price is None:
                price_note = f'no price available to compare against range {price_range}'
            else:
                pv = float(price)
                if lo is not None and pv < lo:
                    price_ok, price_note = (False, f'price {pv} is BELOW lower bound {lo} of range {price_range}')
                elif hi is not None and pv > hi:
                    price_ok, price_note = (False, f'price {pv} is ABOVE upper bound {hi} of range {price_range}')
                else:
                    price_ok, price_note = (True, f'price {pv} fits inside range {price_range}')
        except (TypeError, ValueError):
            price_note = f'price {price!r} is not numeric; could not check range {price_range}'
    has_missing = bool(missing)
    price_bad = price_ok is False
    if not has_missing and (not price_bad):
        note = 'The selected product looks like a genuine match for the parsed query.'
    elif has_missing and price_bad:
        note = f'HONEST MISMATCH: title is missing query terms {missing} and price is outside the requested range. This is the best available candidate, not a clean fit.'
    elif has_missing:
        note = f'HONEST MISMATCH: the selected title is missing query terms {missing}; attributes may still confirm the fit, but the title alone is imperfect.'
    else:
        note = 'HONEST MISMATCH: title matches the keywords but the price does not fit the requested range. Taking it as the closest available option.'
    return {'query_keywords': kw, 'keywords_matched': matched, 'keywords_missing': missing, 'title_contains_all_keywords': not has_missing, 'price_ok': price_ok, 'price_note': price_note, 'overall_note': note}

def P__safe_score(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        return round(P__composite_score(prod, q, parsed_spec=spec), 1)
    except Exception:
        return None

def P__coerce_optional_float(v: Any) -> float | None:
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None

def P__m_meets_spec(product: dict, spec: dict) -> bool:
    price_val = product.get('price')
    price_range = spec.get('price_range')
    if isinstance(price_val, (int, float)) and price_range:
        lo, hi = P__parse_price_opt(str(price_range))
        pv = float(price_val)
        if lo is not None and pv < lo - 1e-09 or (hi is not None and pv > hi + 1e-09):
            return False
    spec_svc = spec.get('service')
    if spec_svc:
        required = {s.strip() for s in str(spec_svc).split(',') if s.strip()}
        offered = set(product.get('service') or []) if isinstance(product.get('service'), list) else set()
        if not required.issubset(offered):
            return False
    return True

def P__m_alt_query_slug(spec: dict, max_words: int=10) -> str | None:
    text = str(spec.get('query') or '').strip()
    if not text:
        return None
    words = [w for w in re.findall('\\b\\w+\\b', text.lower()) if len(w) > 1 and w not in P_PARSE_STOPWORDS]
    if not words:
        return None
    slug = ' '.join(words[:max_words])
    kw = (spec.get('keywords') or '').strip()
    if not kw:
        return slug
    kw_toks = set(re.findall('\\b\\w+\\b', kw.lower()))
    sl_toks = set(re.findall('\\b\\w+\\b', slug.lower()))
    if not kw_toks or not sl_toks:
        return slug
    if len(kw_toks & sl_toks) >= min(len(kw_toks), len(sl_toks), 3):
        return None
    return slug

def P__m_build_concrete_comparison_reason(leader: dict, alt: dict, query: str='', spec: dict | None=None) -> str:
    spec = spec or {}
    parts: list[str] = []
    lead_llm = P__coerce_optional_float(leader.get('_llm_relevance_score'))
    alt_llm = P__coerce_optional_float(alt.get('_llm_relevance_score'))
    if lead_llm is not None and alt_llm is not None and (abs(lead_llm - alt_llm) > 0.01):
        parts.append(f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}")
    else:
        lead_h = P__coerce_optional_float(leader.get('heuristic_score'))
        alt_h = P__coerce_optional_float(alt.get('heuristic_score'))
        if lead_h is None or alt_h is None:
            try:
                lead_h = round(P__heuristic_score(leader, query), 1)
                alt_h = round(P__heuristic_score(alt, query), 1)
            except Exception:
                lead_h = alt_h = None
        if lead_h is not None and alt_h is not None and (abs(lead_h - alt_h) > 0.01):
            parts.append(f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}")
    keywords_str = str(spec.get('keywords') or query)
    qtoks = {w for w in re.findall('\\b\\w+\\b', keywords_str.lower()) if len(w) > 1 and w not in P_RANK_STOPWORDS}
    if qtoks:
        lead_words = set(re.findall('\\b\\w+\\b', str(leader.get('title', '')).lower()))
        alt_words = set(re.findall('\\b\\w+\\b', str(alt.get('title', '')).lower()))
        lead_only = sorted(qtoks & lead_words - alt_words)
        if lead_only:
            parts.append(f"its title carries query term(s) {lead_only} that the alternative's title omits")
    pr_raw = spec.get('price_range')
    if pr_raw:
        lo, hi = P__parse_price_opt(str(pr_raw))
        lp = P__coerce_optional_float(leader.get('price'))
        ap = P__coerce_optional_float(alt.get('price'))
        if lp is not None and ap is not None:
            if hi is not None and ap > hi and (lp <= hi):
                parts.append(f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range")
            elif lo is not None and lp >= lo and (ap < lo):
                parts.append(f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum")
    if not parts:
        lp = P__coerce_optional_float(leader.get('price'))
        ap = P__coerce_optional_float(alt.get('price'))
        if lp is not None and ap is not None and (abs(lp - ap) > 0.01):
            parts.append(f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool")
        else:
            parts.append("the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords")
    return '; '.join(parts)

def P__m_clause_compare_single(leader: dict, alternatives: list, query: str='', spec: dict | None=None) -> str:
    if not leader or not alternatives:
        return ''
    alt = alternatives[0]
    reason = P__m_build_concrete_comparison_reason(leader, alt, query, spec)
    return f" I prefer pid={leader.get('product_id', '')} (price={leader.get('price')}) OVER pid={alt.get('product_id', '')} (price={alt.get('price')}) because {reason}."

def P__m_alt_entry_for_narration(a: dict, query: str, spec: dict | None, *, with_title: bool=True) -> dict:
    entry: dict = {'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'heuristic_score': P__safe_score(a, query, spec)}
    if with_title:
        entry['title'] = (a.get('title') or '')[:80]
    llm_sc = a.get('_llm_relevance_score')
    if llm_sc is not None:
        entry['_llm_relevance_score'] = llm_sc
    return entry

def P__m_top_alternatives_for_narration(leader: dict | None, pool: list, spec: dict | None, query: str, n: int=2, *, with_title: bool=True) -> list[dict]:
    if not leader or not pool:
        return []
    lead_pid = str(leader.get('product_id', '') or '')
    others = [p for p in pool if str(p.get('product_id', '') or '') != lead_pid]
    try:
        others.sort(key=lambda p: P__heuristic_score(p, query), reverse=True)
    except Exception:
        pass
    return [P__m_alt_entry_for_narration(a, query, spec, with_title=with_title) for a in others[:n]]

def P__elect_best_with_self_consistency(query_text: str, candidates: list, details: dict[str, dict], *, only_product_type: bool) -> dict | None:
    if not candidates:
        return None
    cap_slice = candidates[:P_PRODUCT_TASK_SHORTLIST]
    first_pick = P__elect_best(query_text, cap_slice, details, only_product_type=only_product_type, max_candidates=P_PRODUCT_TASK_SHORTLIST)
    if not first_pick or not P_PRODUCT_ENABLE_SELF_CONSISTENCY:
        return first_pick
    first_pid = str(first_pick.get('product_id', '') or '').strip()
    heur = sorted([(str(c.get('product_id', '') or '').strip(), P__composite_score(c, query_text, details.get(str(c.get('product_id', '') or '').strip()), None)) for c in cap_slice], key=lambda t: t[1], reverse=True)
    top_gap = heur[0][1] - heur[1][1] if len(heur) > 1 else 10.0
    if top_gap >= P_PRODUCT_SELF_CONSISTENCY_GAP:
        return first_pick
    second_pick = P__elect_best(query_text, list(reversed(cap_slice)), details, only_product_type=only_product_type, max_candidates=P_PRODUCT_TASK_SHORTLIST)
    if not second_pick:
        return first_pick
    if str(second_pick.get('product_id', '') or '').strip() == first_pid:
        s1 = float(first_pick.get('_llm_relevance_score', 0))
        s2 = float(second_pick.get('_llm_relevance_score', 0))
        first_pick['_llm_relevance_score'] = min(10.0, s1 + 0.5 * s2 / 10.0)
        return first_pick
    sc1 = float(first_pick.get('_llm_relevance_score', 0))
    sc2 = float(second_pick.get('_llm_relevance_score', 0))
    return first_pick if sc1 >= sc2 else second_pick

def P__m_product_pick_best(query_text: str, pool: list[dict], spec: dict) -> dict | None:
    if not pool:
        return None
    ranked = sorted(pool, key=lambda p: P__composite_score(p, query_text, None, spec), reverse=True)[:P_PRODUCT_TASK_SHORTLIST]
    pids = [str(p.get('product_id', '') or '') for p in ranked if p.get('product_id')]
    details = P__load_details(pids)
    heur_best = max(ranked, key=lambda p: P__composite_score(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))
    chosen = P__elect_best_with_self_consistency(query_text, ranked, details, only_product_type=bool(spec.get('only_product_type', False)))
    if chosen is None:
        return heur_best
    try:
        jscore = float(chosen.get('_llm_relevance_score', 0) or 0.0)
    except (TypeError, ValueError):
        jscore = 0.0
    if jscore < P_LOW_JUDGE_SCORE:
        return heur_best
    return chosen

def P__build_find_params(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
    p: dict[str, Any] = {'q': quote_plus(query), 'page': page}
    if shop_id:
        p['shop_id'] = shop_id
    if price:
        p['price'] = price
    if sort and sort != 'default':
        p['sort'] = sort
    svc = P__normalise_service(service)
    if svc:
        p['service'] = svc
    return p

def P__do_search(params: dict[str, Any]) -> list[P_ListingRow]:
    return P__search_transport.get('/search/find_product', params) or []

def P__spec_query_term(spec: P_SpecEntry) -> str:
    return spec.get('q') or spec.get('keywords') or P_DEFAULT_QUERY

def P__spec_price(spec: P_SpecEntry, *, include_price: bool, price_override: str | None=None) -> str | None:
    if price_override is not None:
        return price_override
    return spec.get('price') or spec.get('price_range') if include_price else None

def P__search_spec(spec: P_SpecEntry, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[P_ListingRow]:
    price_filter = P__spec_price(spec, include_price=include_price)
    service_filter = None if omit_service_from_api else spec.get('service')
    q = P__spec_query_term(spec)
    return [row for pg in (1, 2) for row in P__do_search(P__build_find_params(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]

def P__search_spec_in_shop_limited(spec: P_SpecEntry, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[P_ListingRow]:
    """In-shop search for one catalog page (default page 1), capped to ``limit`` rows."""
    search_params = P__build_find_params(P__spec_query_term(spec), page=page, shop_id=str(shop_id), price=P__spec_price(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
    batch = P__do_search(search_params)
    deduped = P__deduplicate(batch or [])
    return deduped[:limit]

def P__ranked_shop_ids_from_pairs(spec_pairs: list[tuple[P_ListingRow, float]], max_shops: int) -> list[str]:
    """Shop ids sorted by best per-shop LLM score (desc), deduped, length up to ``max_shops``."""
    return P__top_shop_ids_by_score(spec_pairs, max_shops)

def P__top_shop_ids_by_score(spec_pairs: list[tuple[P_ListingRow, float]], k: int) -> list[str]:
    best_by_shop: dict[str, float] = {}
    for prod, sc in spec_pairs:
        sid = str(prod.get('shop_id') or '').strip()
        if sid:
            best_by_shop[sid] = max(best_by_shop.get(sid, float('-inf')), float(sc))
    return [sid for sid, _ in sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))][:max(0, int(k))]

def P__spec_has_shop_hit(spec: P_SpecEntry, shop_id: str) -> bool:
    return any((P__search_spec_in_shop_limited(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))

def P__gather_cross_pool_per_shop_cap(spec: P_SpecEntry, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[P_ListingRow]:
    """Page 1 per shop, up to ``per_shop`` rows each; dedupe by product_id until ``total_cap``."""
    if not shop_ids or total_cap <= 0:
        return []
    seen_ids: set[str] = set()
    pool: list[P_ListingRow] = []
    for sid in shop_ids:
        remaining = max(0, total_cap - len(pool))
        limit = min(per_shop, remaining)
        if limit <= 0:
            break
        batch = P__search_spec_in_shop_limited(spec, sid, page=1, limit=limit)
        if not batch:
            batch = P__search_spec_in_shop_limited(spec, sid, page=1, limit=limit, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get('product_id') or '').strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= total_cap:
                return pool
    return pool

def P__order_rank_sum_two(specs: list[P_SpecEntry], i: int, j: int) -> int:
    a = P__to_rank_int(specs[i].get('order'))
    b = P__to_rank_int(specs[j].get('order'))
    return (a or 0) + (b or 0)

def P__dedupe_spec_pairs_by_shop(pairs: list[tuple[P_ListingRow, float]]) -> list[tuple[P_ListingRow, float]]:
    """One row per shop_id: keep the product with the highest LLM score in this spec."""
    best_by_shop: dict[str, tuple[P_ListingRow, float]] = {}
    for prod, sc in pairs:
        sid = str(prod.get('shop_id') or '').strip()
        if not sid:
            continue
        current = best_by_shop.get(sid)
        if current is None or float(sc) > current[1]:
            best_by_shop[sid] = (prod, float(sc))
    return list(best_by_shop.values())

def P__two_spec_top_shop_ids(spec_pairs: list[tuple[P_ListingRow, float]], k: int) -> list[str]:
    """Dedupe by shop_id; each shop's rank score is the max LLM score among its products."""
    return P__top_shop_ids_by_score(spec_pairs, k)

def P__gather_cross_spec_pool_in_shops(spec: P_SpecEntry, shop_ids: list[str], cap: int) -> list[P_ListingRow]:
    """Page 1 per shop; merge and dedupe by product_id until ``cap`` items."""
    if not shop_ids or cap <= 0:
        return []
    per_shop = max(1, cap // len(shop_ids))
    seen_ids: set[str] = set()
    pool: list[P_ListingRow] = []
    for sid in shop_ids:
        batch = P__search_spec_in_shop_limited(spec, sid, page=1, limit=per_shop)
        if not batch:
            batch = P__search_spec_in_shop_limited(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get('product_id') or '').strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= cap:
                return pool
    return pool

def P__spec_to_query(product: dict, *, include_price: bool=True) -> dict[str, Any]:
    kw = product.get('keywords', 'product')
    svc = product.get('service')
    q = kw + (' only' if not svc and bool(product.get('only_product_type')) else '')
    p: dict[str, Any] = {'q': q}
    if include_price and product.get('price_range'):
        p['price'] = product['price_range']
    if svc:
        p['service'] = svc
    return p

def P__voucher_ceiling(voucher: dict) -> float | None:
    dtype = voucher.get('discount_type', 'percentage')
    dval = float(voucher.get('discount_value', 0))
    min_req = float(voucher.get('threshold', 0))
    dcap = float(voucher.get('cap', 0))
    budget = float(voucher.get('budget', 0))
    if dtype == 'fixed':
        ceiling = budget + dval
        return min_req if ceiling <= min_req else ceiling
    rate = dval / 100.0 if dval > 1 else dval
    if rate <= 0 or rate >= 1:
        return None
    if dcap > 0 and budget / (1 - rate) > budget + dcap:
        ceiling = budget + dcap
    else:
        ceiling = budget / (1 - rate)
    return min_req if ceiling <= min_req else ceiling

def P__numeric_product_price(product: P_ListingRow) -> float | None:
    try:
        v = product.get('price')
        if v is None:
            return None
        x = float(v)
        if x != x or x < 0:
            return None
        return x
    except (TypeError, ValueError):
        return None

def P__complement_voucher_price_window(other_spec: P_SpecEntry, anchor_price: float, threshold: float, allowed_total: float) -> tuple[float, float] | None:
    """In-shop complement price (alone) so anchor_price + p in [threshold, allowed_total], intersected
    with ``other_spec``'s parsed ``price_range``. Returns ``None`` if the intersection is empty.
    """
    v_lo, v_hi = (max(0.0, threshold - anchor_price), allowed_total - anchor_price)
    if v_hi < v_lo - 1e-09:
        return None
    orig_lo, orig_hi = P__parse_price_opt(other_spec.get('price_range'))
    lo = max(v_lo, orig_lo) if orig_lo is not None else v_lo
    hi = min(v_hi, orig_hi) if orig_hi is not None else v_hi
    return (lo, hi) if lo <= hi + 1e-09 else None

def P__intersect_spec_price_with_budget_cap(spec: P_SpecEntry, cap_hi: float) -> tuple[float, float] | None:
    """Intersect ``spec``'s ``price_range`` with ``[0, cap_hi]`` (same-shop voucher complement leg)."""
    if cap_hi < 0:
        return None
    orig_lo, orig_hi = P__parse_price_opt(spec.get('price_range'))
    lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
    hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
    return (lo, hi) if lo <= hi + 1e-09 else None

def P__price_lo_hi_to_find_str(lo: float, hi: float) -> str:
    return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

def P__hits_in_price_window(hits: list[P_ListingRow], lo: float, hi: float) -> list[P_ListingRow]:
    return [p for p in hits if (pr := P__numeric_product_price(p)) is not None and lo - 1e-09 <= pr <= hi + 1e-09]

def P__pid_list(rows: list) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for rec in rows or []:
        if not isinstance(rec, dict):
            continue
        pid = str(rec.get('product_id', '')).strip()
        if pid and pid not in seen:
            seen.add(pid)
            out.append(pid)
    return out

def P__merged_pids(id_lists: list[list[str]]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for pid in (str(v).strip() for grp in id_lists or [] for v in grp or []):
        if pid and pid not in seen:
            seen.add(pid)
            result.append(pid)
    return result

def P__to_rank_int(value: object) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        n = int(value)
        return n if n >= 1 else None
    text = str(value).strip().lower()
    if not text:
        return None
    m = re.match('^(\\d+)', text)
    return int(m.group(1)) if m else None
P__RICHNESS_SENTINEL = 10000

def P__richness_rank(spec: P_SpecEntry) -> int:
    """Lower is better (``1st`` → 1 wins ties). Missing ``order`` → large sentinel."""
    rank = P__to_rank_int(spec.get('order'))
    return P__RICHNESS_SENTINEL if rank is None else rank

def P__gather_result_ids(find_results: list[dict]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for resp in find_results or []:
        for prod in resp.get('result') or []:
            pid = str(prod.get('product_id', '')).strip()
            if pid and pid not in seen:
                seen.add(pid)
                out.append(pid)
    return out

def P__clip_band(floor: float, ceiling: float, price_range: str | None) -> tuple[float, float] | None:
    if ceiling < floor:
        return None
    parsed_lo, parsed_hi = P__parse_price_opt(price_range)
    lo = floor if parsed_lo is None else max(floor, parsed_lo)
    hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
    if hi < lo:
        return None
    return (lo, hi)

def P__probe_edges(products: list, allowed_total: float) -> tuple[list[float], list[float], list]:
    return P__probe_edges_base(products, allowed_total, shop_id=None)

def P__probe_edges_base(products: list, allowed_total: float, *, shop_id: str | None) -> tuple[list[float], list[float], list]:
    minima: list[float] = []
    maxima: list[float] = []
    calls: list = []
    scoped_shop_id = str(shop_id) if shop_id is not None else None
    price_window = f'1-{allowed_total:.0f}'
    for spec in products:
        params = P__spec_to_query(spec, include_price=False)
        scoped_params = dict(params)
        if scoped_shop_id is not None:
            scoped_params['shop_id'] = scoped_shop_id
        for sort_key, output in (('priceasc', minima), ('pricedesc', maxima)):
            response = P__call_api('find_product', {**scoped_params, 'price': price_window, 'sort': sort_key, 'page': 1})
            calls.append(response)
            first_hit = (response.get('result') or [None])[0]
            output.append(float(first_hit.get('price', 0)) if first_hit else 0.0)
    return (minima, maxima, calls)

def P__probe_edges_shop(products: list, allowed_total: float, shop_id: str) -> tuple[list[float], list[float], list]:
    return P__probe_edges_base(products, allowed_total, shop_id=shop_id)
P__PRODUCT_TASK_PROBE_CAP = 99999999.0

def P__product_task_floor_ceiling(primary: dict) -> tuple[tuple[float, float] | None, list]:
    """Cheapest + priciest page-1 hits (``priceasc`` / ``pricedesc``) within a wide cap, intersected
    with the parsed ``price_range`` when present — same intersection idea as ``_clip_band`` for vouchers.
    """
    minima, maxima, probe_calls = P__probe_edges_base([primary], P__PRODUCT_TASK_PROBE_CAP, shop_id=None)
    mn = float(minima[0]) if minima else 0.0
    mx = float(maxima[0]) if maxima else mn
    if mx < mn:
        mn, mx = (mx, mn)
    band = P__clip_band(mn, mx, primary.get('price_range'))
    if band is not None:
        fl, ci = band
        P_logger.info('_product_task_floor_ceiling: floor=%.4f ceiling=%.4f (probe_min=%.4f probe_max=%.4f, parsed_price_range=%r, source=_clip_band)', fl, ci, mn, mx, primary.get('price_range'))
        return (band, probe_calls)
    if mx > mn:
        P_logger.info('_product_task_floor_ceiling: floor=%.4f ceiling=%.4f (probe_min=%.4f probe_max=%.4f, source=probe_span_no_clip)', mn, mx, mn, mx)
        return ((mn, mx), probe_calls)
    po_lo, po_hi = P__parse_price_opt(primary.get('price_range'))
    if po_lo is not None or po_hi is not None:
        lo = float(po_lo or 0.0)
        hi = float(po_hi or max(lo, P__PRODUCT_TASK_PROBE_CAP))
        if hi >= lo - 1e-09:
            P_logger.info('_product_task_floor_ceiling: floor=%.4f ceiling=%.4f (source=parsed_price_range_only)', lo, hi)
            return ((lo, hi), probe_calls)
    P_logger.info('_product_task_floor_ceiling: no usable floor/ceiling (probe_min=%.4f probe_max=%.4f)', mn, mx)

def P__find_product_page1_in_price_band(primary: dict, lo: float, hi: float, *, limit: int=10) -> tuple[list[P_ListingRow], dict]:
    """Page-1 ``find_product`` within ``[lo, hi]`` (deduped, capped)."""
    if hi < lo:
        lo, hi = (hi, lo)
    search_params = P__spec_to_query(primary, include_price=False)
    search_params['price'] = P__price_lo_hi_to_find_str(lo, hi)
    response = P__call_api('find_product', {**search_params, 'page': 1})
    seen_ids: set[str] = set()
    picked: list[P_ListingRow] = []
    for row in response.get('result') or []:
        pid = str(row.get('product_id', '')).strip()
        if not pid or pid in seen_ids:
            continue
        seen_ids.add(pid)
        picked.append(row)
        if len(picked) >= limit:
            break
    return (picked, response)

def P__fetch_band_hits(spec: dict, floor: float, ceiling: float, limit: int=20) -> tuple[list, list]:
    return P__fetch_band_hits_base(spec, floor, ceiling, limit=limit, shop_id=None)

def P__fetch_shop_band_hits(spec: dict, floor: float, ceiling: float, shop_id: str, limit: int=20) -> tuple[list, list]:
    return P__fetch_band_hits_base(spec, floor, ceiling, limit=limit, shop_id=shop_id)

def P__fetch_band_merge_page_results(qp: dict[str, Any], page_no: int, hits: list[dict], seen: set[str], limit: int, calls: list) -> bool:
    resp = P__call_api('find_product', {**qp, 'page': page_no})
    calls.append(resp)
    for product in resp.get('result') or []:
        pid = str(product.get('product_id', ''))
        if pid and pid not in seen:
            seen.add(pid)
            hits.append(product)
            if len(hits) >= limit:
                return True
    return False

def P__fetch_band_hits_base(spec: dict, floor: float, ceiling: float, *, limit: int, shop_id: str | None) -> tuple[list, list]:
    qp = P__spec_to_query(spec, include_price=False)
    qp['price'] = f'{floor:.0f}-{ceiling:.0f}'
    if shop_id is not None:
        qp['shop_id'] = str(shop_id)
    hits: list[dict] = []
    seen: set[str] = set()
    calls: list = []
    for pg in (1, 2):
        if P__fetch_band_merge_page_results(qp, pg, hits, seen, limit, calls):
            return (hits, calls)
    return (hits, calls)

def P__marginal_band(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], price_range: str | None) -> tuple[float, float] | None:
    other_indices = [idx for idx in range(n_specs) if idx != sidx]
    max_other_sum = sum((maxima[idx] for idx in other_indices))
    min_other_sum = sum((minima[idx] for idx in other_indices))
    floor_raw = max(0.0, threshold - max_other_sum)
    ceiling_raw = allowed_total - min_other_sum
    return P__clip_band(floor_raw, ceiling_raw, price_range)

def P__swap_pair_list(pool: dict, floor_score: float) -> list[tuple[dict, float]]:
    filtered = pool.get('filtered')
    if filtered:
        return list(filtered)
    scored = pool.get('scored')
    if scored:
        eligible = []
        for prod, score in scored:
            if score >= floor_score:
                eligible.append((prod, score))
        return eligible if eligible else list(scored)
    raw_rows = pool.get('raw') or []
    return [(dict(row), 0.0) for row in raw_rows]

def P__init_pick_take_from_filtered(pool: dict) -> dict:
    filtered = pool.get('filtered')
    best_product, best_score = max(filtered, key=lambda pair: pair[1])
    chosen = dict(best_product)
    chosen['_llm_relevance_score'] = float(best_score)
    return chosen

def P__init_pick_take_from_raw_head(pool: dict) -> dict:
    raw_pool = pool.get('raw')
    first = dict(raw_pool[0])
    first_pid = str(first.get('product_id', '')).strip()
    scored_rows = pool.get('scored') or []
    matching_score = next((float(score) for prod, score in scored_rows if str(prod.get('product_id', '')).strip() == first_pid), 0.0)
    first['_llm_relevance_score'] = matching_score
    return first

def P__init_picks(pools: list[dict | None]) -> list[dict] | None:
    picks: list[dict] = []
    for pool in pools:
        if pool is None:
            return None
        raw_pool = pool.get('raw')
        if not raw_pool:
            return None
        filtered = pool.get('filtered')
        if filtered:
            picks.append(P__init_pick_take_from_filtered(pool))
            continue
        picks.append(P__init_pick_take_from_raw_head(pool))
    return picks

def P__swap_cheaper(products: list[dict], pools: list[dict], picks: list[dict], floor_score: float, swap_delta: float) -> tuple[int, dict, float] | None:
    swap_candidates: list[tuple[float, float, int, dict]] = []
    for sidx, pool in enumerate(pools):
        current_pick = picks[sidx]
        current_pid = str(current_pick.get('product_id', ''))
        current_price = float(current_pick.get('price', 0) or 0)
        alternatives = P__swap_pair_list(pool, floor_score)
        for alt_product, alt_score in alternatives:
            alt_pid = str(alt_product.get('product_id', ''))
            if not alt_pid or alt_pid == current_pid:
                continue
            alt_price = float(alt_product.get('price', 0) or 0)
            if alt_price > current_price - swap_delta:
                continue
            richness = P__to_rank_int(products[sidx].get('order'))
            richness_score = float(sidx + 1000) if richness is None else float(richness)
            swap_candidates.append((float(alt_score), richness_score, sidx, dict(alt_product)))
    if not swap_candidates:
        return None
    swap_candidates.sort(key=lambda item: (item[0], -item[1], item[2]))
    best_score, _best_richness, best_idx, best_product = swap_candidates[0]
    return (best_idx, best_product, best_score)

def P__margin_pool_package_scored_rows(search_q: str, hits: list, spec: dict, band: tuple[float, float], floor_score: float) -> dict:
    pids = [str(p.get('product_id', '')) for p in hits if p.get('product_id')]
    details = P__load_details(pids)
    scored_raw = P__score_listings(search_q, hits, details, only_product_type=bool(spec.get('only_product_type', False)))
    scored_pairs: list[tuple[dict, float]] = []
    for pr, sc in scored_raw:
        row = dict(pr)
        row['_llm_relevance_score'] = float(sc)
        scored_pairs.append((row, float(sc)))
    filtered_pairs = [(p, s) for p, s in scored_pairs if s >= floor_score]
    return {'scored': scored_pairs, 'filtered': filtered_pairs, 'raw': [dict(x) for x in hits], 'band': {'floor': float(band[0]), 'ceiling': float(band[1])}}

def P__margin_pool_for_spec_index(sidx: int, products: list[dict], n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], query: str, floor_score: float, shop_id: str | None) -> tuple[dict | None, list]:
    spec = products[sidx]
    band = P__marginal_band(sidx, n_specs, threshold, allowed_total, minima, maxima, spec.get('price_range'))
    if band is None:
        return (None, [])
    search_q = spec.get('query') or spec.get('keywords') or query
    if shop_id:
        hits, calls = P__fetch_shop_band_hits(spec, band[0], band[1], shop_id, limit=20)
    else:
        hits, calls = P__fetch_band_hits(spec, band[0], band[1], limit=20)
    if not hits:
        return (None, calls)
    bundle = P__margin_pool_package_scored_rows(search_q, hits, spec, band, floor_score)
    return (bundle, calls)

def P__build_margin_pools(products: list[dict], n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], query: str, floor_score: float, *, shop_id: str | None=None) -> tuple[list[dict | None], list]:
    all_calls: list = []
    pools: list[dict | None] = []
    for sidx in range(n_specs):
        entry, calls = P__margin_pool_for_spec_index(sidx, products, n_specs, threshold, allowed_total, minima, maxima, query, floor_score, shop_id)
        all_calls.extend(calls)
        pools.append(entry)
    return (pools, all_calls)

def P__pick_by_relevance_detail_weight(p: P_ListingRow, query_text: str, details: dict[str, dict], prefer_cheaper: bool) -> float:
    s = P__heuristic_score(p, query_text, details.get(str(p.get('product_id', ''))))
    if prefer_cheaper:
        s -= (p.get('price', 0) or 0) / P_PRICE_DIVISOR
    return s

def P__pick_by_relevance_select_among_scored(scored_rows: list[tuple[P_ListingRow, float]]) -> P_ListingRow:
    best_score = max((s for _, s in scored_rows))
    tied = [p for p, s in scored_rows if s == best_score]
    if len(tied) >= 2:
        return max(tied, key=lambda p: p.get('sold_count', 0) or 0)
    return tied[0]

def P__pick_by_relevance(products: Sequence[P_ListingRow], query_text: str, *, prefer_cheaper: bool=False, exclude_ids: set[str] | None=None) -> P_ListingRow | None:
    if not products:
        return None
    if exclude_ids:
        products = [p for p in products if str(p.get('product_id', '')) not in exclude_ids]
    if not products:
        return None
    by_score = sorted(products, key=lambda p: P__heuristic_score(p, query_text), reverse=True)
    top = by_score[:P_POOL_LIMIT]
    P_logger.info('===================Top Candidates: %s=======================', top)
    details = P__load_details([str(p.get('product_id', '')) for p in top if p.get('product_id')])
    scored = [(p, P__pick_by_relevance_detail_weight(p, query_text, details, prefer_cheaper)) for p in top]
    if not scored:
        return None
    return P__pick_by_relevance_select_among_scored(scored)

def P__heuristic_top(products: list, query_text: str, top_count: int=10, prefer_cheaper: bool=False, parsed_spec: dict=None) -> dict | None:
    if not products:
        return None
    parsed = parsed_spec or {}
    top = sorted(products, key=lambda item: P__composite_score(item, query_text, parsed_spec=parsed), reverse=True)[:top_count]
    pids = [str(item.get('product_id', '')) for item in top if item.get('product_id')]
    details = P__load_details(pids)
    if not top:
        return None
    llm_choice = P__elect_best(query_text, top, details, only_product_type=bool(parsed.get('only_product_type', False)))
    P_logger.info('llm_choice: %s', llm_choice)
    if llm_choice is not None:
        return llm_choice
    return max(top, key=lambda item: P__composite_score(item, query_text, details.get(str(item.get('product_id', ''))), parsed_spec=parsed))

def P__index_by_shop(broad_results: Sequence[Sequence[P_ListingRow]]) -> dict[str, dict[int, list[P_ListingRow]]]:
    index: dict[str, dict[int, list[P_ListingRow]]] = defaultdict(lambda: defaultdict(list))
    for idx, products in enumerate(broad_results):
        for prod in products:
            sid = str(prod.get('shop_id', ''))
            if sid:
                index[sid][idx].append(prod)
    return index

def P__filter_spec_floor(spec_scored: list[list[tuple[P_ListingRow, float]]], floor: float) -> list[list[tuple[P_ListingRow, float]]]:
    """Keep only (product, llm_batch_score) pairs at/above *floor* (Case C tightened view)."""

    def _flt(row: list[tuple[P_ListingRow, float]]) -> list[tuple[P_ListingRow, float]]:
        thr = float(floor)
        return [(p, float(sc)) for p, sc in row if float(sc) >= thr]
    return [_flt(row) for row in spec_scored]

def P__any_shop_covers_n_minus_one_specs(shop_coverage: dict[str, dict[int, list[P_ListingRow]]], n_specs: int) -> bool:
    return any((len(cov) == n_specs - 1 for cov in shop_coverage.values()))

def P__svc_ok(product: P_ListingRow, service_spec: str | None) -> bool:
    if not service_spec:
        return True
    required = {s.strip() for s in str(service_spec).split(',') if s.strip()}
    if not required:
        return True
    offered = set(product.get('service') or []) if isinstance(product.get('service'), list) else set()
    return required.issubset(offered)

def P__filter_by_svc(products: Sequence[P_ListingRow], spec: P_SpecEntry) -> list[P_ListingRow]:
    svc = spec.get('service')
    return [p for p in products if P__svc_ok(p, svc)] if svc else list(products)

def P__sort_shops(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[P_ListingRow]]], specs: list[P_SpecEntry], query: str) -> list[str]:
    """Rank shops by summed best per-spec title heuristic (for Case-B prerank)."""

    def _best_spec_score(candidates: list[P_ListingRow], spec: P_SpecEntry) -> float:
        if not candidates:
            return 0.0
        search_q = spec.get('query') or spec.get('keywords') or query
        return max((P__heuristic_score(p, str(search_q)) for p in candidates), default=0.0)

    def _score_store(store_id: str) -> float:
        spec_pools = shop_coverage.get(store_id) or {}
        return sum((_best_spec_score(spec_pools.get(spec_idx, []), spec) for spec_idx, spec in enumerate(specs)))
    ranked = [(store_id, _score_store(store_id)) for store_id in shop_ids]
    ranked.sort(key=lambda pair: (-pair[1], pair[0]))
    return [store_id for store_id, _ in ranked]

def P__choose_shop_llm(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[P_ListingRow]]], specs: list[P_SpecEntry], query: str) -> tuple[str | None, dict[int, dict]]:

    def _choose_for_shop_spec(shop_id: str, sidx: int, spec: P_SpecEntry) -> tuple[float, dict] | None:
        products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
        if not products:
            return None
        search_q = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = P__load_details(pids)
        chosen = P__elect_best(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)), model=P_BACKUP_LLM_)
        if chosen:
            sc = float(chosen.get('_llm_relevance_score', 0))
            return (sc, {'product_id': str(chosen.get('product_id', '')), 'reason': chosen.get('_llm_reason', ''), 'score': sc})
        return (0.0, {'product_id': str(products[0].get('product_id', '')), 'reason': '', 'score': 0.0})
    best_shop: str | None = None
    best_total: float = -1.0
    best_chosen: dict[int, dict] = {}
    for shop_id in shop_ids:
        total_score = 0.0
        chosen_for_shop: dict[int, dict] = {}
        for sidx, spec in enumerate(specs):
            picked = _choose_for_shop_spec(shop_id, sidx, spec)
            if picked is None:
                continue
            sc, payload = picked
            total_score += sc
            chosen_for_shop[sidx] = payload
        if total_score > best_total:
            best_total = total_score
            best_shop = shop_id
            best_chosen = chosen_for_shop
    P_logger.info('_choose_shop_llm: winner=%s total_score=%.1f chosen=%s', best_shop, best_total, best_chosen)
    return (best_shop, best_chosen)

def P__deepest_spec(spec_indices: list[int], specs: list[P_SpecEntry]) -> int:

    def _raw(spec: P_SpecEntry) -> tuple[float, int, int]:
        kw_count = len((spec.get('keywords') or '').split())
        price_score = 0.0
        pr = spec.get('price_range') or ''
        if pr and '-' in pr:
            parts = pr.split('-', 1)
            lo, hi = (parts[0].strip(), parts[1].strip())
            price_score = 1.5 if lo and hi else 1.0
        svc_count = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])
        return (price_score, kw_count, svc_count)
    raw = {idx: _raw(specs[idx]) for idx in spec_indices}
    max_kw = max((v[1] for v in raw.values()))
    max_svc = max((v[2] for v in raw.values()))
    final: dict[int, float] = {}
    for idx, (ps, kc, sc) in raw.items():
        score = ps
        if kc == max_kw:
            score += 1.0
        if sc == max_svc:
            score += 1.0
        final[idx] = score
    max_score = max(final.values())
    winners = [idx for idx, sv in final.items() if sv == max_score]
    return min(winners, key=lambda i: (P__richness_rank(specs[i]), i))

def P__select_in_shop(spec: P_SpecEntry, shop_id: str, query: str) -> P_ListingRow | None:
    products = P__search_spec(spec, shop_id=shop_id)
    if not products:
        products = P__search_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = P__load_details(pids)
    search_q = spec.get('query') or spec.get('keywords') or query
    best = P__elect_best(search_q, products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=P_BACKUP_LLM_)
    return best if best is not None else products[0] if products else None

def P__partial_coverage_resolve(specs: list[P_SpecEntry], spec_scored: list[list[tuple[P_ListingRow, float]]], shop_coverage: dict[str, dict[int, list[P_ListingRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
    target = n_specs - 1
    partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == target}
    if not partial:
        return (None, {})
    pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for p, sc in scored}

    def _shop_total(cov: dict) -> float:
        return sum((max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in products), default=0.0) for products in cov.values()))
    shop_scores = {sid: _shop_total(cov) for sid, cov in partial.items()}
    max_score = max(shop_scores.values())
    winner = max(shop_scores.items(), key=lambda item: item[1])[0]
    coverage = partial[winner]
    covered = set(coverage.keys())
    missing_idx = next((i for i in range(n_specs) if i not in covered))
    resolved: list[str | None] = [None] * n_specs

    def _best_covered_pid(sidx: int) -> str | None:
        shop_pids = {str(p.get('product_id', '')) for p in coverage[sidx]}
        best = next((p for p, _ in spec_scored[sidx] if str(p.get('product_id', '')) in shop_pids), coverage[sidx][0] if coverage[sidx] else None)
        return str(best.get('product_id', '')) if best else None
    for sidx in covered:
        resolved[sidx] = _best_covered_pid(sidx)
    best_missing = P__select_in_shop(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    resolved[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in resolved)):
        return (None, {})
    ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    return (resolved, ctx)

def P__global_top_products(spec_scored: list[list[tuple[P_ListingRow, float]]], global_max: float) -> dict[int, list[P_ListingRow]]:
    top_by_spec: dict[int, list[P_ListingRow]] = defaultdict(list)
    for sidx, scored in enumerate(spec_scored):
        for prod, sc in scored:
            if sc >= global_max:
                top_by_spec[sidx].append(prod)
    return top_by_spec

def P__classify_case_c(spec_scored: list[list[tuple[P_ListingRow, float]]], specs: list[P_SpecEntry]) -> int:
    """Classify the Case C anchor sub-case without resolving.

    Returns:
        1 — single unique global top-scorer (clear anchor)
        2 — multiple products tied at global_max within one spec
        3 — global_max tied across multiple specs
        0 — no signal (all scored lists empty or zero score)
    """
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return 0
    top_by_spec = P__global_top_products(spec_scored, global_max)
    top_indices = list(top_by_spec.keys())
    if len(top_indices) == 1:
        spec_idx = top_indices[0]
        return 1 if len(top_by_spec[spec_idx]) == 1 else 2
    return 3

def P__anchor_from_candidates(cands: list[P_ListingRow]) -> P_ListingRow:
    return cands[0] if len(cands) == 1 else min(cands, key=lambda p: p.get('price') or float('inf'))

def P__order_anchor_pool(spec_scored: list[list[tuple[P_ListingRow, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, P_ListingRow]]:
    """Round-robin through scored lists to build a diverse, shop-deduplicated anchor candidate list."""
    seen_shops: set[str] = set()
    out: list[tuple[float, int, P_ListingRow]] = []

    def _push(entry: tuple[float, int, P_ListingRow]) -> None:
        if len(out) >= max_shops:
            return
        sid = str(entry[2].get('shop_id', '') or '')
        if not sid or sid in seen_shops:
            return
        seen_shops.add(sid)
        out.append(entry)
    max_depth = max((len(spec_scored[si]) for si in range(n_specs)), default=0)
    for rank in range(min(max_depth, 12)):
        for si in range(n_specs):
            if rank < len(spec_scored[si]):
                prod, sc = spec_scored[si][rank]
                _push((float(sc), si, prod))
            if len(out) >= max_shops:
                return out
    return out

def P__anchor_strategy(specs: list[P_SpecEntry], spec_scored: list[list[tuple[P_ListingRow, float]]], shop_coverage: dict[str, dict[int, list[P_ListingRow]]], query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
    """Anchor-product strategy for Case C (no full-coverage shop).

    Routing after partial coverage (n-1 specs) fails:
    • shop_voucher (any n_specs) OR shop with n_specs ≥ 4 → anchor v2:
        rank shops by best LLM score, pick top 5 + ties, fetch 10 candidates
        per spec per shop, re-score, apply Case-B logic to elect winner.
        shop_voucher adds price cap on fetch and cart-total guard after elect.
    • shop with n_specs < 4 → original anchor loop:
        iterate ranked anchor candidates (one per shop), lock the anchor's
        shop, search each remaining spec inside that shop via _select_in_shop.
    Returns (resolved_pids, context_dict) or (None, {}) on failure.
    """
    if max_anchor_shops is None:
        max_anchor_shops = P_ANCHOR_SHOP_LIMIT
    if n_specs >= 3:
        resolved, partial_ctx = P__partial_coverage_resolve(specs, spec_scored, shop_coverage, query, n_specs)
        if resolved:
            return (resolved, partial_ctx)
    use_v2 = is_shop_voucher or n_specs >= 4
    if not use_v2:
        P_logger.info('================== Failed n-1 specs coverage, trying original anchor loop ==================')
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return (None, {})
        top_by_spec = P__global_top_products(spec_scored, global_max)
        top_indices = list(top_by_spec.keys())
        if len(top_indices) == 1:
            spec_idx = top_indices[0]
            if len(top_by_spec[spec_idx]) == 1:
                resolution_mode = 1
                tie_note = 'Single global top-scoring product; anchoring directly.'
            else:
                resolution_mode = 2
                tie_note = f'{len(top_by_spec[spec_idx])} products tied at score {global_max:.1f} in spec[{spec_idx}]; iterating shops by price/rank.'
        else:
            winning_idx = P__deepest_spec(top_indices, specs)
            resolution_mode = 3
            tie_note = f'Top score {global_max:.1f} tied across specs {top_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
        ranked_anchors = P__order_anchor_pool(spec_scored, n_specs, max_anchor_shops)
        if not ranked_anchors:
            return (None, {})
        for attempt_num, (score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
            if P__budget_sec_left() < P_ANCHOR_TIMEOUT_SEC:
                P_logger.info('_anchor_strategy: deadline guard triggered at attempt %d (remaining=%.1fs)', attempt_num + 1, P__budget_sec_left())
                break
            anchor_shop = str(anchor.get('shop_id', ''))
            if not anchor_shop:
                continue
            P_logger.info('_anchor_strategy: attempt=%d resolution_mode=%d anchor spec_idx=%d product_id=%s shop_id=%s score=%.1f', attempt_num + 1, resolution_mode, anchor_spec_idx, anchor.get('product_id'), anchor_shop, score)
            resolved_loop: list[str | None] = [None] * n_specs
            resolved_loop[anchor_spec_idx] = str(anchor.get('product_id', ''))
            filled: list[dict] = []
            anchor_ok = True
            for sidx in range(n_specs):
                if sidx == anchor_spec_idx:
                    continue
                best = P__select_in_shop(specs[sidx], anchor_shop, query)
                if not best:
                    P_logger.info('_anchor_strategy: no product for spec[%d] in shop %s (attempt %d)', sidx, anchor_shop, attempt_num + 1)
                    anchor_ok = False
                    break
                resolved_loop[sidx] = str(best.get('product_id', ''))
                filled.append({'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': best.get('_llm_reason', '')})
            if anchor_ok and all((pid is not None for pid in resolved_loop)):
                ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop}, 'filled_specs': filled}
                return (resolved_loop, ctx)
        return (None, {})
    P_logger.info('================== Failed n-1 specs coverage, trying anchor v2 (re-score top shops) ==================')
    _ANCHOR_V2_TOP_N = 5
    score_floor = P_TWO_SPEC_SCORE_FLOOR if is_shop_voucher else P_SHOP_SCORE_MIN
    best_by_shop: dict[str, float] = {}
    for scored in spec_scored:
        for prod, sc in scored:
            sid = str(prod.get('shop_id') or '').strip()
            if not sid:
                continue
            if sc > best_by_shop.get(sid, -1.0):
                best_by_shop[sid] = sc
    if not best_by_shop:
        return (None, {})
    ranked_shop_scores = sorted(best_by_shop.items(), key=lambda x: -x[1])
    selected_shops: list[str] = []
    cutoff_score: float | None = None
    for i, (sid, sc) in enumerate(ranked_shop_scores):
        if i < _ANCHOR_V2_TOP_N:
            selected_shops.append(sid)
            cutoff_score = sc
        elif cutoff_score is not None and sc == cutoff_score:
            selected_shops.append(sid)
        else:
            break
    P_logger.info('_anchor_strategy v2: selected %d anchor shops (top %d + ties at %.1f): %s', len(selected_shops), _ANCHOR_V2_TOP_N, cutoff_score or 0.0, selected_shops)
    if not selected_shops:
        return (None, {})
    allowed_total: float | None = None
    if voucher_budget is not None:
        _, allowed_total = voucher_budget
    anchor_search_results: list[list[P_ListingRow]] = []
    for sidx, spec in enumerate(specs):
        spec_cands: list[P_ListingRow] = []
        seen_pids: set[str] = set()
        price_override: str | None = None
        if allowed_total is not None:
            iw = P__intersect_spec_price_with_budget_cap(spec, allowed_total)
            if iw is not None:
                price_override = P__price_lo_hi_to_find_str(iw[0], iw[1])
        for shop_id in selected_shops:
            hits = P__search_spec_in_shop_limited(spec, shop_id, page=1, limit=10, price_override=price_override)
            for h in hits:
                pid = str(h.get('product_id', ''))
                if pid and pid not in seen_pids:
                    spec_cands.append(h)
                    seen_pids.add(pid)
        anchor_search_results.append(spec_cands)
        P_logger.info('_anchor_strategy v2: spec[%d] fetched %d candidates across %d shops', sidx, len(spec_cands), len(selected_shops))
    anchor_spec_scored: list[list[tuple[P_ListingRow, float]]] = []
    for sidx, (spec, cands) in enumerate(zip(specs, anchor_search_results)):
        if not cands:
            anchor_spec_scored.append([])
            continue
        search_q = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in cands if p.get('product_id')]
        details = P__load_details(pids)
        scored_pairs = P__score_listings(search_q, cands, details, only_product_type=bool(spec.get('only_product_type', False)))
        anchor_spec_scored.append(scored_pairs)
        P_logger.info('_anchor_strategy v2: spec[%d] re-scored %d candidates (no post-score filter)', sidx, len(scored_pairs))
    anchor_filtered: list[list[P_ListingRow]] = [[p for p, _ in scored] for scored in anchor_spec_scored]
    anchor_shop_cov = P__index_by_shop(anchor_filtered)
    anchor_full_shops = [sid for sid, cov in anchor_shop_cov.items() if len(cov) == n_specs]
    P_logger.info('_anchor_strategy v2: %d full-coverage shops after re-scoring: %s', len(anchor_full_shops), anchor_full_shops)
    if not anchor_full_shops:
        return (None, {})
    preranked = P__sort_shops(anchor_full_shops, anchor_shop_cov, specs, query)
    top_pool = preranked[:P_SHOP_TOP_N]
    shop_id, chosen = P__choose_shop_llm(top_pool, anchor_shop_cov, specs, query)
    chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
    if not (shop_id and len(chosen_ids) == n_specs):
        return (None, {})
    if voucher_budget is not None and allowed_total is not None:
        total_price = 0.0
        for sidx in range(n_specs):
            chosen_pid = chosen[sidx]['product_id']
            pool = (anchor_shop_cov.get(shop_id) or {}).get(sidx, [])
            prod = next((p for p in pool if str(p.get('product_id', '')) == chosen_pid), None)
            if prod is not None:
                pr = P__numeric_product_price(prod)
                if pr is not None:
                    total_price += pr
        if total_price > allowed_total + 1e-06:
            P_logger.info('_anchor_strategy v2: voucher total %.2f > allowed_total %.2f; rejecting shop %s', total_price, allowed_total, shop_id)
            return (None, {})
    ctx = {'resolution_mode': 5, 'anchor_shops_selected': selected_shops, 'anchor_full_shops_count': len(anchor_full_shops), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(selected_shops)} top-ranked shops selected, {len(anchor_full_shops)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx].get('reason', ''), 'score': chosen[sidx].get('score', 0.0)} for sidx in range(n_specs) if sidx in chosen]}
    return (list(chosen_ids), ctx)

def P__route_task_kind(query: str) -> str:
    query_lower = query.lower()
    voucher_signals = {'voucher', 'budget', 'discount'}
    if any((sig in query_lower for sig in voucher_signals)):
        return 'voucher'
    shop_keywords = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', query_lower)
    if 'shop' in query_lower and (shop_keywords is not None or P__RX_MULTI_SPLIT.search(query) is not None):
        return 'shop'
    return 'product'

def P__extract_keywords_tokens(text: str) -> list[str]:
    text_lower = text.lower()
    alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in P_PARSE_STOPWORDS]
    mixed_tokens = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text_lower)
    kw_tokens = alpha_words[:6]
    for tok in mixed_tokens[:2]:
        if tok not in kw_tokens:
            kw_tokens.append(tok)
    for num_token in re.findall('(\\d+)#', text)[:2]:
        if num_token not in kw_tokens:
            kw_tokens.append(num_token)
    return kw_tokens

def P__extract_price_range(text: str) -> str | None:
    price_match = re.search('(?:greater|more|over|above|>|cost[s]?\\s+more)\\s*(?:than\\s*)?(\\d+)', text, re.I)
    if price_match:
        return f'{price_match.group(1)}-'
    range_match = re.search('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)', text, re.I)
    if range_match:
        return f'{range_match.group(1)}-{range_match.group(2)}'
    if re.search('(?:price|pesos|php|cost)', text, re.I):
        range_match2 = re.search('(\\d{1,6})\\s+(?:to|and)\\s+(\\d{1,6})', text)
        if range_match2:
            return f'{range_match2.group(1)}-{range_match2.group(2)}'
    return None

def P__extract_service_flags(text_lower: str) -> str | None:
    svc_parts: list[str] = []
    service_signals = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
    for svc_name, markers in service_signals:
        if any((marker in text_lower for marker in markers)):
            svc_parts.append(svc_name)
    return ','.join(svc_parts) if svc_parts else None

def P__re_spec(text: str) -> dict:
    """Extract keywords, price_range, and service from a single product text fragment."""
    text_lower = text.lower()
    kw_tokens = P__extract_keywords_tokens(text)
    keywords = ' '.join(kw_tokens) or 'product'
    return {'keywords': keywords, 'price_range': P__extract_price_range(text), 'service': P__extract_service_flags(text_lower)}

def P__regex_param_snapshot(query: str) -> dict:
    task_type = P__route_task_kind(query)
    product_text = P__RX_BUDGET_ANCHOR.split(query)[0].strip()
    if not product_text or len(product_text) < 15:
        product_text = query
    parts = [p.strip() for p in P__RX_MULTI_SPLIT.split(product_text) if p and len(p.strip()) > 10]
    if not parts:
        parts = [query]
    products = [P__re_spec(p) for p in parts]
    products = [s for s in products if len(s['keywords'].split()) >= 2] or products
    is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
    return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}

def P__clean_shop_keywords(parsed: dict) -> dict:
    for prod in parsed.get('products', []):
        kw = prod.get('keywords')
        if not kw:
            continue
        if isinstance(kw, list):
            kw = ' '.join((str(t) for t in kw))
        prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in P_RANK_STOPWORDS))
    return parsed

def P__parse_llm_params_response(result: dict, task_type: str) -> dict | None:
    if not result or not result.get('choices'):
        return None
    content = result['choices'][0].get('message', {}).get('content', '')
    parsed = P__parse_json_str(content)
    if parsed is None:
        return None
    if task_type == 'product':
        return P__clean_search_params(parsed)
    if task_type == 'shop':
        return P__clean_shop_keywords(parsed)
    return parsed
P__PARSE_PROMPT_MAP: dict[str, str] = {'product': P_PROMPT_PARSE_PRODUCT, 'shop': P_PROMPT_PARSE_SHOP, 'voucher': P_PROMPT_PARSE_VOUCHER}
P__PARSE_MODEL_MAP: dict[str, str] = {'product': P_PRODUCT_PARSE_, 'shop': P_SHOP_PARSE_, 'voucher': P_VOUCHER_PARSE_}

def P__llm_param_snapshot(query: str, task_type: str) -> dict:
    sys_prompt = P__PARSE_PROMPT_MAP.get(task_type, P_PROMPT_PARSE_PRODUCT)
    base_model = P__PARSE_MODEL_MAP.get(task_type, P_VOUCHER_PARSE_)
    for model in P__fallback_chain(base_model):
        result = P__llm_transport.post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': sys_prompt}, {'role': 'user', 'content': query}]})
        parsed = P__parse_llm_params_response(result, task_type)
        if parsed is not None:
            return parsed
        msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
        P_logger.warning('LLM extraction: %s %s, trying next', model, msg)
    P_logger.warning('LLM extraction failed on all models; falling back to regex')
    return P__regex_param_snapshot(query)

def P__absorb_hit(result: dict, unique: list[dict], seen: set[str]) -> None:
    """Absorb find_product result rows into unique/seen, deduplicating by product_id."""
    for prod in (result or {}).get('result') or []:
        if (pid := str(prod.get('product_id', ''))) and pid not in seen:
            seen.add(pid)
            unique.append(prod)

def P__seller_hyde_query(spec: dict) -> str | None:
    """Extract seller-vocabulary tokens from the hypothetical_title field of a parsed spec."""
    title = str(spec.get('hypothetical_title') or '').strip()
    if not title:
        return None
    uniq = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', title.lower()) if w not in P_PARSE_STOPWORDS and w not in P_RANK_STOPWORDS and (len(w) > 1) and (not w.isdigit()))))
    return ' '.join(uniq[:10]) if len(uniq) >= 3 else None

def P__attr_coverage(product: dict, detail: dict | None, constraints: dict) -> float:
    """Return the fraction of constraint values that appear in product title/attributes/sku_options."""
    if not constraints:
        return 1.0
    haystack: set[str] = set()
    title = str(product.get('title', '')).lower()
    haystack.update(re.findall('\\b\\w+\\b', title))
    if isinstance(detail, dict):
        for _k, vs in (detail.get('attributes') or {}).items():
            for v in vs if isinstance(vs, list) else [vs]:
                haystack.update(re.findall('\\b\\w+\\b', str(v).lower()))
        for _sid, opts in (detail.get('sku_options') or {}).items():
            if isinstance(opts, dict):
                for _k, v in opts.items():
                    haystack.update(re.findall('\\b\\w+\\b', str(v).lower()))
    matched = 0
    for _k, v in constraints.items():
        value_tokens = re.findall('\\b\\w+\\b', str(v).lower())
        if not value_tokens:
            continue
        if all((t in haystack for t in value_tokens)):
            matched += 1
    return matched / max(len(constraints), 1)

def P__product_elapsed_sec() -> float:
    if P__pipeline_start <= 0:
        return 0.0
    return time.monotonic() - P__pipeline_start

def P__product_probe_time_ok() -> bool:
    return P__product_elapsed_sec() < P_PRODUCT_PROBE_ELAPSED_MAX

def P__product_finalise_time_ok() -> bool:
    return P__product_elapsed_sec() < P_PRODUCT_FINALISE_ELAPSED_MAX

def P__product_final_judge_over_top(products: list[dict], query_text: str, *, top_count: int=10, parsed_spec: dict | None=None) -> dict | None:
    """Heuristic-rank slice then LLM elect_best (agent_3 ``final_judge_over_top``)."""
    if not products:
        return None
    spec = parsed_spec or {}
    top = sorted(products, key=lambda p: P__composite_score(p, query_text, None, spec), reverse=True)[:top_count]
    if not top:
        return None
    pids = [str(p.get('product_id', '') or '') for p in top if p.get('product_id')]
    details = P__load_details(pids)
    llm = P__elect_best(query_text, top, details, only_product_type=bool(spec.get('only_product_type', False)))
    if llm is not None:
        return llm
    return max(top, key=lambda p: P__composite_score(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))

def P__product_judge_pool(query_text: str, pool: list[dict], spec: dict) -> dict | None:
    """Under finalise deadline: LLM judge on top heuristic slice; else pure heuristic."""
    if not pool:
        return None
    if P__product_finalise_time_ok():
        return P__product_final_judge_over_top(pool, query_text, top_count=10, parsed_spec=spec)
    pids = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
    details = P__load_details(pids)
    q_for_heur = str(spec.get('keywords') or query_text)
    return max(pool, key=lambda p: P__composite_score(p, q_for_heur, details.get(str(p.get('product_id', '') or '')), spec))

class P__ShopResult(_NamedTuple):
    """Resolved same-shop multi-spec result (shop phase only - no final emit)."""
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]

class P__PipeCtx:
    """Mutable state threaded through all pipeline functions for a single agent run."""

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query: str = ''

def P__build_init_fallback(task_type: str, ctx: '_PipeCtx', keyword_list: list, price_list: list, service_list: list) -> str:
    base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
    if task_type == 'shop':
        return base + ' Next: same-shop flow runs per-spec catalog retrieval, `_score_listings` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
    if task_type == 'voucher':
        return base + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
    if task_type == 'product':
        return base + ' Next: single-product flow searches, judges, and may broaden before recommending.'
    return base

def P__dispatch_task(ctx: '_PipeCtx', task_type: str, params: dict) -> None:
    products_info = params.get('products', [])
    if task_type == 'shop':
        P__pipe_run_shop(ctx, params)
    elif task_type == 'product':
        P__pipe_run_product(ctx, params)
    elif task_type == 'voucher':
        voucher_block = params.get('voucher') or {}
        is_shop_type = str(voucher_block.get('voucher_type', '')).lower() == 'shop'
        is_same_shop = bool(params.get('is_shop_voucher')) or is_shop_type or 'same shop' in ctx.query.lower()
        if is_same_shop and len(products_info) > 1:
            P__pipe_run_shop_voucher(ctx, params)
        else:
            P__pipe_run_voucher(ctx, params)
    else:
        P__pipe_run_product(ctx, params)

def P__run_bootstrap_session(ctx: '_PipeCtx', problem_data: dict) -> None:
    global P__pipeline_start, P__detail_cache, P__last_tool_call_ts
    P__pipeline_start = time.monotonic()
    P__last_tool_call_ts = 0.0
    P__detail_cache = {}
    P__trace_reset()
    ctx.steps = []
    ctx.query = problem_data.get('query', '')

def P__run_initial_step_context(task_type: str, ctx: '_PipeCtx', params: dict) -> tuple[str, dict]:
    products_info = params.get('products', [])
    keyword_list = [e.get('keywords') or e.get('q', '') for e in products_info]
    price_list = [e.get('price_range') for e in products_info]
    service_list = [e.get('service') for e in products_info]
    init_fallback = P__build_init_fallback(task_type, ctx, keyword_list, price_list, service_list)
    init_ctx: dict = {'keywords': keyword_list, 'price_constraints': price_list, 'service_filters': service_list}
    if products_info and bool(products_info[0].get('only_product_type')):
        init_ctx['only_product_type'] = True
        init_ctx['only_product_type_reason'] = P_ONLY_TYPE_NOTE
    if params.get('voucher'):
        voucher_info = params['voucher']
        init_ctx['budget_constraint'] = {'discount_type': voucher_info.get('discount_type'), 'discount_value': voucher_info.get('discount_value'), 'threshold': voucher_info.get('threshold'), 'cap': voucher_info.get('cap'), 'budget': voucher_info.get('budget')}
    return (init_fallback, init_ctx)

def P__run_recover_from_pipeline_crash(ctx: '_PipeCtx') -> None:
    P_logger.error('run_pipeline: unhandled exception', exc_info=True)
    try:
        P__pipe_finalize(ctx, [P_SENTINEL_PID], 'failure')
    except Exception:
        ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, len(ctx.steps) + 1))

def P_run(ctx: '_PipeCtx', problem_data: dict) -> list[dict]:
    P__run_bootstrap_session(ctx, problem_data)
    try:
        task_type = P__route_task_kind(ctx.query)
        params = P__llm_param_snapshot(ctx.query, task_type)
        P_logger.info('run_pipeline -> params: %s', params)
        init_fallback, init_ctx = P__run_initial_step_context(task_type, ctx, params)
        P__pipe_append_step(ctx, P__narrate_step(ctx.query, init_ctx, fallback=init_fallback), [])
        P__dispatch_task(ctx, task_type, params)
    except Exception:
        P__run_recover_from_pipeline_crash(ctx)
    if not ctx.steps:
        ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, 1))
    P__trace_attach(ctx.steps)
    P_logger.info('run_pipeline: completed with %d steps', len(ctx.steps))
    return ctx.steps

def P__pipe_append_step(ctx, think: str, tool_results: list, response: str='') -> None:
    compact = [P__compact_result(tc) for tc in tool_results or []]
    ctx.steps.append(create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1))

def P__pipe_finalize(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
    fmt_ids = P__join_ids(product_ids)
    rec = P__call_api('recommend_product', {'product_ids': fmt_ids})
    term = P__call_api('terminate', {'status': status})
    if not think:
        reason_part = f'{llm_reason} ' if llm_reason else ''
        fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
        narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
        if llm_reason:
            narrate_ctx['llm_reason'] = llm_reason
        think = P__narrate_step(ctx.query, narrate_ctx, fallback=fb, force=True)
    P__pipe_append_step(ctx, think, [rec, term], 'Done.')

def P__pipe_weigh_single(ctx, leader: dict | None, pool: list, spec: dict | None, n_alts: int=3) -> None:
    if not leader or not pool:
        return
    lead_pid = str(leader.get('product_id', ''))
    lead_heur = P__safe_score(leader, ctx.query, spec)
    others = [p for p in pool if str(p.get('product_id', '')) != lead_pid]
    try:
        others = sorted(others, key=lambda p: P__composite_score(p, ctx.query, parsed_spec=spec), reverse=True)
    except Exception:
        pass
    alts = [{'product_id': str(a.get('product_id', '')), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': P__safe_score(a, ctx.query, spec)} for a in others[:n_alts]]
    step_data = {'weighing': {'leader': {'product_id': lead_pid, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', ''), 'relevance_score': leader.get('_llm_relevance_score', 0)}, 'alternatives': alts}, 'query_constraints': {'keywords': (spec or {}).get('keywords'), 'price_range': (spec or {}).get('price_range'), 'service': (spec or {}).get('service')}}
    alts_fmt = ', '.join((f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}" for a in alts)) or 'none'
    top_alt = alts[0] if alts else None
    prefer = ''
    if top_alt:
        prefer = f" I prefer pid={lead_pid} (price={leader.get('price')}, score={lead_heur}) OVER pid={top_alt['product_id']} (price={top_alt['price']}, score={top_alt['heuristic_score']}) because the leader has higher heuristic score and tighter alignment with the parsed query."
    fb = f"I am weighing the top candidates. The current leader is product_id={lead_pid}, price={leader.get('price')}, heuristic_score={lead_heur}. LLM reason: {leader.get('_llm_reason', '')}. Alternatives considered: {alts_fmt}.{prefer}"
    P__pipe_append_step(ctx, P__narrate_step(ctx.query, step_data, fallback=fb), [])

def P__pipe_weigh_multi(ctx, leaders: list, pools: list, specs: list, n_alts: int=2) -> None:
    per_spec = []
    for i, (leader, pool, spec) in enumerate(zip(leaders, pools, specs)):
        if leader is None:
            continue
        lead_pid = str(leader.get('product_id', ''))
        lead_heur = P__safe_score(leader, ctx.query, spec)
        others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid]
        try:
            others = sorted(others, key=lambda p: P__composite_score(p, ctx.query, parsed_spec=spec), reverse=True)
        except Exception:
            pass
        alt_entries = [{'product_id': str(a.get('product_id', '')), 'price': a.get('price'), 'heuristic_score': P__safe_score(a, ctx.query, spec)} for a in others[:n_alts]]
        per_spec.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': alt_entries})
    if not per_spec:
        return
    step_data = {'weighing': {'per_spec': per_spec}}
    fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
    for e in per_spec:
        alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
        prefer = ''
        if e['alternatives']:
            top = e['alternatives'][0]
            prefer = f" I prefer pid={e['leader']['product_id']} (price={e['leader']['price']}, score={e['leader']['heuristic_score']}) OVER pid={top['product_id']} (price={top['price']}, score={top['heuristic_score']}) because the leader scores higher and matches the spec keywords more closely."
        fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}")
    P__pipe_append_step(ctx, P__narrate_step(ctx.query, step_data, fallback=' '.join(fb_parts)), [])

def P__pipe_two_spec_resolve(ctx, specs: list[P_SpecEntry], spec_scored: list[list[tuple[P_ListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> P__ShopResult | None:
    """Two-spec, no full-coverage shop: bidirectional top shops + item judge (no merged-anchor rank)."""
    return P__pipe_bidir_two_spec_resolve(ctx, specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)

def P__pipe_bidir_two_spec_resolve(ctx, specs: list[P_SpecEntry], spec_scored: list[list[tuple[P_ListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> P__ShopResult | None:
    """Per spec: dedupe-by-shop scoring rows, top shops → cross-spec pool (page 1, ≤50) → judge → in-shop judge.

    Direction A/B symmetric; winner by max sum of two item-judge scores. Optional ``voucher_budget``
    narrows the second-leg pool and requires pair total in-band.
    """
    if len(specs) != 2:
        return None
    if len(spec_scored) < 2:
        spec_scored = list(spec_scored) + [[] for _ in range(2 - len(spec_scored))]
    elif len(spec_scored) > 2:
        spec_scored = list(spec_scored[:2])
    spec_scored = [P__dedupe_spec_pairs_by_shop(spec_scored[0]), P__dedupe_spec_pairs_by_shop(spec_scored[1])]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in spec_scored[i]} for i in range(2)]

    def _eval_direction(anchor_idx: int) -> dict[str, Any] | None:
        other_idx = 1 - anchor_idx
        anchor_spec = specs[anchor_idx]
        other_spec = specs[other_idx]
        pairs_a = spec_scored[anchor_idx]
        ranked_upto6 = P__ranked_shop_ids_from_pairs(pairs_a, 6)
        if voucher_budget is not None:
            shop_attempts: list[list[str]] = [ranked_upto6[:P_TWO_SPEC_TOP_SHOPS]]
            if len(ranked_upto6) >= 6:
                shop_attempts.append(ranked_upto6[:6])
        else:
            sid_list = P__two_spec_top_shop_ids(pairs_a, P_TWO_SPEC_TOP_SHOPS)
            if not sid_list:
                return None
            shop_attempts = [sid_list]
        for shop_ids in shop_attempts:
            if not shop_ids:
                continue
            pool_other = P__gather_cross_spec_pool_in_shops(other_spec, shop_ids, P_TWO_SPEC_BIDIR_POOL_CAP)
            if not pool_other:
                continue
            oq = other_spec.get('query') or other_spec.get('keywords') or ctx.query
            opids = [str(p.get('product_id', '')) for p in pool_other if p.get('product_id')]
            details_o = P__load_details(opids)
            mc_o = min(P_TWO_SPEC_BIDIR_POOL_CAP, len(pool_other))
            pick_other = P__elect_best(oq, pool_other, details_o, only_product_type=bool(other_spec.get('only_product_type', False)), max_candidates=mc_o)
            sm_other = score_maps[other_idx]
            if pick_other is None:
                pick_other = dict(max(pool_other, key=lambda pr: sm_other.get(str(pr.get('product_id') or '').strip(), 0.0)))
                opid = str(pick_other.get('product_id') or '').strip()
                pick_other['_llm_relevance_score'] = float(sm_other.get(opid, 0.0))
            shop_win = str(pick_other.get('shop_id') or '').strip()
            if not shop_win:
                continue
            if voucher_budget is not None:
                _, v_allow = voucher_budget
                ap_first = P__numeric_product_price(pick_other)
                if ap_first is None:
                    continue
                cap_hi = v_allow - ap_first
                iw = P__intersect_spec_price_with_budget_cap(anchor_spec, cap_hi)
                if iw is None:
                    continue
                lo, hi = iw
                price_str = P__price_lo_hi_to_find_str(lo, hi)
                pool_anchor = P__search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=P_TWO_SPEC_BIDIR_POOL_CAP, price_override=price_str)
                if not pool_anchor:
                    pool_anchor = P__search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=P_TWO_SPEC_BIDIR_POOL_CAP, omit_service_from_api=True, price_override=price_str)
            else:
                pool_anchor = P__search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=P_TWO_SPEC_BIDIR_POOL_CAP)
                if not pool_anchor:
                    pool_anchor = P__search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=P_TWO_SPEC_BIDIR_POOL_CAP, omit_service_from_api=True)
            if not pool_anchor:
                continue
            aq = anchor_spec.get('query') or anchor_spec.get('keywords') or ctx.query
            apids = [str(p.get('product_id', '')) for p in pool_anchor if p.get('product_id')]
            details_a = P__load_details(apids)
            mc_a = min(P_TWO_SPEC_BIDIR_POOL_CAP, len(pool_anchor))
            pick_anchor = P__elect_best(aq, pool_anchor, details_a, only_product_type=bool(anchor_spec.get('only_product_type', False)), max_candidates=mc_a)
            sm_anchor = score_maps[anchor_idx]
            if pick_anchor is None:
                pick_anchor = dict(max(pool_anchor, key=lambda pr: sm_anchor.get(str(pr.get('product_id') or '').strip(), 0.0)))
                apid = str(pick_anchor.get('product_id') or '').strip()
                pick_anchor['_llm_relevance_score'] = float(sm_anchor.get(apid, 0.0))
            if anchor_idx == 0:
                p0, p1 = (pick_anchor, pick_other)
            else:
                p0, p1 = (pick_other, pick_anchor)
            if voucher_budget is not None:
                v_thr, v_allow = voucher_budget
                pr0 = P__numeric_product_price(p0)
                pr1 = P__numeric_product_price(p1)
                if pr0 is None or pr1 is None:
                    continue
                if not v_thr - 1e-06 <= pr0 + pr1 <= v_allow + 1e-06:
                    continue
            s0 = float(p0.get('_llm_relevance_score', 0) or 0)
            s1 = float(p1.get('_llm_relevance_score', 0) or 0)
            shop_id = str(p0.get('shop_id') or shop_win or p1.get('shop_id') or '').strip()
            return {'anchor_idx': anchor_idx, 'p0': p0, 'p1': p1, 'sum_scores': s0 + s1, 'shop_id': shop_id, 'pool_cross_n': len(pool_other), 'pool_anchor_n': len(pool_anchor)}
        return None
    scored_dirs = [i for i in range(2) if spec_scored[i]]
    if not scored_dirs:
        return None
    dir_results: list[dict[str, Any] | None] = [None, None]
    for anchor_idx in scored_dirs:
        dir_results[anchor_idx] = _eval_direction(anchor_idx)
    candidates_dir = [d for d in dir_results if d is not None]
    if not candidates_dir:
        return None
    best = min(candidates_dir, key=lambda d: (-float(d['sum_scores']), int(d['anchor_idx'])))
    p0 = dict(best['p0'])
    p1 = dict(best['p1'])
    pid0 = str(p0.get('product_id', '')).strip()
    pid1 = str(p1.get('product_id', '')).strip()
    if not pid0 or not pid1:
        return None
    resolved_pids = [pid0, pid1]
    shop_pick = str(best.get('shop_id') or p0.get('shop_id') or p1.get('shop_id') or '').strip()
    total_sc = float(best['sum_scores'])
    P_logger.info('_shop_two_spec_bidir: picked anchor_spec=%s sum=%.2f shop=%s pids=%s', best['anchor_idx'], total_sc, shop_pick, resolved_pids)
    enriched = P__enrich_listings([{'product_id': pid} for pid in resolved_pids])
    leaders = [dict(info) for info in enriched]
    pools: list[list] = [[], []]
    P__pipe_weigh_multi(ctx, leaders, pools, specs)
    cc = None
    if len(specs) == len(enriched):
        cc = [P__verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]

    def _summ_dir(d: dict[str, Any] | None) -> dict[str, Any] | None:
        if d is None:
            return None
        p0a, p1a = (d['p0'], d['p1'])
        return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [str(p0a.get('product_id') or '').strip(), str(p1a.get('product_id') or '').strip()], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}
    ctx_bidir: dict[str, Any] = {'shop_id': shop_pick, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {P_TWO_SPEC_TOP_SHOPS} shops, cross pool ≤{P_TWO_SPEC_BIDIR_POOL_CAP}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={total_sc:.2f}.", 'two_spec_bidir': {'direction_0': _summ_dir(dir_results[0]), 'direction_1': _summ_dir(dir_results[1]), 'selected_anchor_spec': best['anchor_idx'], 'sum_scores': round(total_sc, 2)}, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
    if cc is not None:
        ctx_bidir['constraint_checks'] = cc
    if voucher_budget is not None:
        ctx_bidir['voucher_budget'] = list(voucher_budget)
    think_bidir = P__narrate_step(ctx.query, ctx_bidir, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline — for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at {P_TWO_SPEC_BIDIR_POOL_CAP}), then `_elect_best` scores both legs. Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). Resolved shop_id={shop_pick}, product_ids={resolved_pids}.")
    P__pipe_append_step(ctx, think_bidir, [])
    return P__ShopResult(shop_id=str(shop_pick), product_ids=list(resolved_pids), think=think_bidir, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

def P__pipe_three_spec_resolve(ctx, specs: list[P_SpecEntry], spec_scored: list[list[tuple[P_ListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> P__ShopResult | None:
    """Top 3 shops/spec (after dedupe-by-shop, score ≥6); pools ≤60; item judge per spec; pair tie-break.

    With ``voucher_budget``, same-shop triple must satisfy threshold≤sum≤ceiling; otherwise pair-fill uses
    intersect(third spec ``price_range``, (0, allowed_total − pair_sum)) for the in-shop third-leg search,
    trying pairs in descending (pair relevance) order until one succeeds.
    """
    if len(specs) != 3:
        return None
    if len(spec_scored) < 3:
        spec_scored = list(spec_scored) + [[] for _ in range(3 - len(spec_scored))]
    elif len(spec_scored) > 3:
        spec_scored = list(spec_scored[:3])
    deduped = [P__dedupe_spec_pairs_by_shop(spec_scored[i]) for i in range(3)]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in deduped[i]} for i in range(3)]
    ranked = [P__ranked_shop_ids_from_pairs(deduped[i], 12) for i in range(3)]
    scored_idxs = [i for i in range(3) if ranked[i]]
    if not scored_idxs:
        return None
    if len(scored_idxs) == 1:
        seed = list(ranked[scored_idxs[0]])
        for i in range(3):
            if not ranked[i]:
                ranked[i] = list(seed)
    elif len(scored_idxs) == 2:
        a, b = (scored_idxs[0], scored_idxs[1])
        union_ab: list[str] = []
        for sid in ranked[a] + ranked[b]:
            if sid not in union_ab:
                union_ab.append(sid)
        for i in range(3):
            if not ranked[i]:
                ranked[i] = list(union_ab)
    if any((not r for r in ranked)):
        return None
    active: list[list[str]] = [[], [], []]
    ptr = [0, 0, 0]

    def _union_shop_ids_for_target(act: list[list[str]], t: int) -> list[str]:
        others = [i for i in range(3) if i != t]
        o1, o2 = (others[0], others[1])
        out: list[str] = []
        for sid in act[o1] + act[o2]:
            if sid not in out:
                out.append(sid)
        return out

    def _filtered_union(act: list[list[str]], t: int) -> list[str]:
        others = [i for i in range(3) if i != t]
        o1, o2 = (others[0], others[1])
        raw = _union_shop_ids_for_target(act, t)
        return [sid for sid in raw if P__spec_has_shop_hit(specs[o1], sid) and P__spec_has_shop_hit(specs[o2], sid)]
    min_targets = [min(P_THREE_SPEC_TOP_SHOPS, len(ranked[i])) for i in range(3)]
    if any((t <= 0 for t in min_targets)):
        return None

    def _fill_minimum() -> bool:
        for sidx in range(3):
            while len(active[sidx]) < min_targets[sidx] and ptr[sidx] < len(ranked[sidx]):
                sid = ranked[sidx][ptr[sidx]]
                ptr[sidx] += 1
                if sid in active[sidx]:
                    continue
                if P__spec_has_shop_hit(specs[sidx], sid):
                    active[sidx].append(sid)
        return all((len(active[s]) >= min_targets[s] for s in range(3)))
    if not _fill_minimum():
        return None
    for _grow in range(48):
        all_ok = True
        for t in range(3):
            if not _filtered_union(active, t):
                all_ok = False
                break
        if all_ok:
            break
        grew = False
        for ox in range(3):
            while ptr[ox] < len(ranked[ox]) and len(active[ox]) < 8:
                sid = ranked[ox][ptr[ox]]
                ptr[ox] += 1
                if sid in active[ox]:
                    continue
                if P__spec_has_shop_hit(specs[ox], sid):
                    active[ox].append(sid)
                    grew = True
                    break
            if grew:
                break
        if not grew:
            return None
    picks: list[P_ListingRow | None] = [None, None, None]
    rels = [0.0, 0.0, 0.0]
    for t in range(3):
        shops_t = _filtered_union(active, t)
        if not shops_t:
            return None
        pool = P__gather_cross_pool_per_shop_cap(specs[t], shops_t, total_cap=P_THREE_SPEC_POOL_CAP, per_shop=P_THREE_SPEC_PER_SHOP_LIMIT)
        if not pool:
            return None
        sq = specs[t].get('query') or specs[t].get('keywords') or ctx.query
        pids = [str(p.get('product_id', '')) for p in pool if p.get('product_id')]
        details = P__load_details(pids)
        mc = min(P_THREE_SPEC_POOL_CAP, len(pool))
        pick = P__elect_best(sq, pool, details, only_product_type=bool(specs[t].get('only_product_type', False)), max_candidates=mc)
        sm = score_maps[t]
        if pick is None:
            pick = dict(max(pool, key=lambda pr: sm.get(str(pr.get('product_id') or '').strip(), 0.0)))
            pid = str(pick.get('product_id') or '').strip()
            pick['_llm_relevance_score'] = float(sm.get(pid, 0.0))
        picks[t] = pick
        rels[t] = float(pick.get('_llm_relevance_score', 0) or 0)
    if picks[0] is None or picks[1] is None or picks[2] is None:
        return None
    shops_pick = [str(picks[i].get('shop_id') or '').strip() for i in range(3)]

    def _finalize(p_out: list[P_ListingRow], shop_id: str, note: str, fb: str) -> P__ShopResult | None:
        rp = [str(p_out[i].get('product_id') or '').strip() for i in range(3)]
        if not all(rp):
            return None
        enriched = P__enrich_listings([{'product_id': pid} for pid in rp])
        leaders = [dict(info) for info in enriched]
        pools: list[list] = [[], [], []]
        P__pipe_weigh_multi(ctx, leaders, pools, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [P__verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
        step_data: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if voucher_budget is not None:
            step_data['voucher_budget'] = list(voucher_budget)
        if cc is not None:
            step_data['constraint_checks'] = cc
        think = P__narrate_step(ctx.query, step_data, fallback=fb)
        P__pipe_append_step(ctx, think, [])
        return P__ShopResult(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
        note = f'Three-spec: top {P_THREE_SPEC_TOP_SHOPS} shops/spec, pools≤{P_THREE_SPEC_POOL_CAP}, item judge agrees on shop_id={shops_pick[0]}.'
        if voucher_budget is not None:
            note += ' Same-shop triple; voucher total/threshold not enforced.'
        fb = f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `_elect_best` choices landed in the same shop_id={shops_pick[0]}. Product_ids={[str(picks[i].get('product_id')) for i in range(3)]}."
        return _finalize([picks[0], picks[1], picks[2]], shops_pick[0], note, fb)
    pair_candidates: list[tuple[int, int, float, float, int]] = []
    for i in range(3):
        for j in range(i + 1, 3):
            si, sj = (shops_pick[i], shops_pick[j])
            if si and si == sj:
                pair_candidates.append((i, j, rels[i] + rels[j], max(rels[i], rels[j]), P__order_rank_sum_two(specs, i, j)))

    def _pick_fill_third(pair_a: int, pair_b: int, pa: P_ListingRow, pb: P_ListingRow) -> P__ShopResult | None:
        k = 3 - pair_a - pair_b
        sid_win = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
        if not sid_win:
            return None
        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = P__numeric_product_price(pa)
            pr_b = P__numeric_product_price(pb)
            if pr_a is None or pr_b is None:
                return None
            remaining = v_allow - (pr_a + pr_b)
            if remaining < 0:
                return None
            iw = P__intersect_spec_price_with_budget_cap(specs[k], remaining)
            if iw is None:
                return None
            lo, hi = iw
            price_str = P__price_lo_hi_to_find_str(lo, hi)
            pool_k = P__search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=P_THREE_SPEC_PER_SHOP_LIMIT, price_override=price_str)
            if not pool_k:
                pool_k = P__search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=P_THREE_SPEC_PER_SHOP_LIMIT, omit_service_from_api=True, price_override=price_str)
            if not pool_k:
                return None
        else:
            pool_k = P__gather_cross_pool_per_shop_cap(specs[k], [sid_win], total_cap=P_THREE_SPEC_PER_SHOP_LIMIT, per_shop=P_THREE_SPEC_PER_SHOP_LIMIT)
            if not pool_k:
                raw_o = P__search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=P_THREE_SPEC_PER_SHOP_LIMIT, omit_service_from_api=True)
                pool_k = list(raw_o or [])
            if not pool_k:
                return None
        sqk = specs[k].get('query') or specs[k].get('keywords') or ctx.query
        pk_ids = [str(p.get('product_id', '')) for p in pool_k if p.get('product_id')]
        detk = P__load_details(pk_ids)
        pk = P__elect_best(sqk, pool_k, detk, only_product_type=bool(specs[k].get('only_product_type', False)), max_candidates=min(P_THREE_SPEC_PER_SHOP_LIMIT, len(pool_k)))
        smk = score_maps[k]
        if pk is None:
            pk = dict(max(pool_k, key=lambda pr: smk.get(str(pr.get('product_id') or '').strip(), 0.0)))
            pk['_llm_relevance_score'] = float(smk.get(str(pk.get('product_id') or '').strip(), 0.0))
        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = P__numeric_product_price(pa)
            pr_b = P__numeric_product_price(pb)
            pr_k = P__numeric_product_price(pk)
            if pr_a is None or pr_b is None or pr_k is None:
                return None
            tot = pr_a + pr_b + pr_k
            if not v_thr - 1e-06 <= tot <= v_allow + 1e-06:
                return None
        out = [None, None, None]
        out[pair_a] = pa
        out[pair_b] = pb
        out[k] = pk
        note = f'Three-spec: pair spec[{pair_a}]&spec[{pair_b}] share shop {sid_win}; filled spec[{k}] in-shop; tie-break sum/max/order_rank_sum.'
        fb = f"Three-spec: two specs share one shop; I searched the third spec inside that shop (with voucher price bounds when applicable). shop_id={sid_win}, product_ids={[str(out[x].get('product_id')) for x in range(3)]}."
        return _finalize([out[0], out[1], out[2]], sid_win, note, fb)
    if pair_candidates:
        sorted_pairs = sorted(pair_candidates, key=lambda t: (t[2], t[3], t[4]), reverse=True)
        for bi, bj, _, _, _ in sorted_pairs:
            res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
            if res is not None:
                return res
    cand_pairs = [(0, 1), (0, 2), (1, 2)]
    sorted_ij = sorted(cand_pairs, key=lambda ij: (rels[ij[0]] + rels[ij[1]], max(rels[ij[0]], rels[ij[1]]), P__order_rank_sum_two(specs, ij[0], ij[1])), reverse=True)
    for bi, bj in sorted_ij:
        res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
        if res is not None:
            return res
    return None

def P__pipe_emit_voucher_result(ctx, products: list[dict], n_specs: int, *, threshold: float, allowed_total: float, voucher: dict, pools: list[dict | None], search_calls: list, probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None=None, marginal_done_extra: dict | None=None) -> None:
    voucher_pid_lists: list[list[str]] = [P__pid_list(pool['raw']) for pool in pools if pool and pool.get('raw')]
    voucher_union = P__merged_pids(voucher_pid_lists)
    union_inputs: list[list[str]] = [probe_product_ids, voucher_union]
    if extra_candidate_id_lists:
        union_inputs.extend(extra_candidate_id_lists)
    all_voucher_candidates = P__merged_pids(union_inputs)
    empty_specs = [i for i in range(n_specs) if pools[i] is None or not pools[i].get('raw')]
    if empty_specs:
        fail_think = P__narrate_step(ctx.query, {'empty_specs': empty_specs, 'empty_spec_keywords': [products[i].get('keywords', '') for i in empty_specs], 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No search hits in marginal price band n spec price_range for at least one spec.'}, fallback=f'I could not find any listing for spec(s) {empty_specs} inside the computed marginal price bands (intersection of probe min/max with parsed ranges, threshold={threshold:.2f}, allowed_total={allowed_total:.2f}). Probe/search union IDs: {all_voucher_candidates}.')
        P__pipe_append_step(ctx, fail_think, search_calls)
        end_fail = P__narrate_step(ctx.query, {'recommended_product_ids': P_SENTINEL_PID, 'status': 'failure', 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No marginal-band candidates for at least one spec.'}, fallback=f'Marginal-band voucher search produced no usable pool for every spec — cannot seed `_init_picks`. Union probe/marginal candidate IDs: {all_voucher_candidates}.', force=True)
        P__pipe_finalize(ctx, [P_SENTINEL_PID], 'failure', think=end_fail)
        return
    picks_list = P__init_picks(pools)
    if picks_list is None:
        fail_think = P__narrate_step(ctx.query, {'all_candidate_product_ids': all_voucher_candidates, 'note': 'Could not form initial picks.'}, fallback=f'Pools existed but `_init_picks` could not take one high-scoring row per spec (missing raw pool or threshold-filtered set). Union IDs: {all_voucher_candidates}.')
        P__pipe_append_step(ctx, fail_think, search_calls)
        P__pipe_finalize(ctx, [P_SENTINEL_PID], 'failure', think=f'Could not form initial per-spec picks. Union candidate IDs: {all_voucher_candidates}.')
        return

    def _cart_total(prs: list[dict]) -> float:
        return sum((float(x.get('price', 0) or 0.0) for x in prs))
    chosen_total = _cart_total(picks_list)
    swap_notes = 0
    for _ in range(P_BUDGET_SWAP_LIMIT):
        if chosen_total <= allowed_total + 1e-06:
            break
        swap = P__swap_cheaper(products, pools, picks_list, P_VOUCHER_SCORE_FLOOR, P_MIN_SWAP_DELTA)
        if swap is None:
            break
        sidx, new_p, new_s = swap
        new_p = dict(new_p)
        new_p['_llm_relevance_score'] = float(new_s)
        old_price = float(picks_list[sidx].get('price', 0) or 0.0)
        new_price = float(new_p.get('price', 0) or 0.0)
        picks_list[sidx] = new_p
        chosen_total += new_price - old_price
        swap_notes += 1
    chosen_prices = [float(p.get('price', 0) or 0.0) for p in picks_list]
    chosen_total_score = sum((float(p.get('_llm_relevance_score', 0) or 0.0) for p in picks_list))
    within_window = bool(threshold <= chosen_total <= allowed_total)
    used_budget_repair = swap_notes > 0
    final_pids = [str(p.get('product_id', '')) for p in picks_list]
    enriched = P__enrich_listings([{'product_id': str(p.get('product_id', '')), 'title': p.get('title', ''), 'price': p.get('price')} for p in picks_list])
    marginal_bands_ctx = [pools[i].get('band') if pools[i] else None for i in range(n_specs)]
    done_ctx: dict = {'selected_products': enriched, 'marginal_bands': marginal_bands_ctx, 'llm_score_floor': P_VOUCHER_SCORE_FLOOR, 'swap_price_delta': P_MIN_SWAP_DELTA, 'budget_repair_swaps': swap_notes, 'per_product_prices': [round(p, 2) for p in chosen_prices], 'total_before_discount': round(chosen_total, 2), 'total_llm_score': round(chosen_total_score, 2), 'within_voucher_window': within_window, 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'budget_constraint': voucher, 'used_budget_repair': used_budget_repair, 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates}
    if marginal_done_extra:
        done_ctx.update(marginal_done_extra)
    done_think = P__narrate_step(ctx.query, done_ctx, fallback=f'Multi-spec voucher (marginal bands): `_build_margin_pools` fetched in-band listings per spec (pages 1–2 inside each computed floor/ceiling), scored with `_score_listings` and kept rows ≥ {P_VOUCHER_SCORE_FLOOR}. Seed = best survivor per spec; then up to {P_BUDGET_SWAP_LIMIT} `_swap_cheaper` moves that shave ≥ {P_MIN_SWAP_DELTA} per swap while staying ≥ the score floor. Final pre-discount total={chosen_total:.2f} vs window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Product_ids={final_pids}. (probe+marginal union≈{all_voucher_candidates}.)')
    P__pipe_append_step(ctx, done_think, [])
    if not within_window:
        end_soft = P__narrate_step(ctx.query, {'recommended_product_ids': ','.join(final_pids), 'status': 'failure', 'total_before_discount': round(chosen_total, 2), 'within_voucher_window': False, 'note': 'Cart total outside [threshold, allowed_total] after marginal search and swaps.', 'all_candidate_product_ids': all_voucher_candidates}, fallback=f'After marginal retrieval and price-down swaps, cart total={chosen_total:.2f} still violates voucher window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Returning failure with last cart IDs: {final_pids}.', force=True)
        P__pipe_finalize(ctx, final_pids, 'failure', think=end_soft)
        return
    P__pipe_finalize(ctx, final_pids, 'success', think=done_think)

def P__product_verification_probe(ctx, spec: dict, api_p: dict, best: dict, jscore: float, unique: list[dict], seen: set[str]) -> None:
    """Fast-accept sanity probe.

    Runs one extra find_product with an adapted query to test whether the
    fast-accepted pick holds up against alternatives the original query missed.
    Priority: (1) seller-vocab HyDE query, (2) drop service filter,
    (3) shorten keywords, (4) advance to page 2.
    """
    hyde_q = P__seller_hyde_query(spec)
    if hyde_q and hyde_q != (api_p.get('q') or '').lower():
        verify_params: dict = {'q': hyde_q, 'page': 1}
        if api_p.get('price'):
            verify_params['price'] = api_p['price']
        adapt_note = f"reframed using seller-vocabulary phrasing ('{hyde_q}') to test whether alternative listing styles surface a stronger candidate the user-vocab query missed"
    elif api_p.get('service'):
        verify_params = {k: v for k, v in api_p.items() if k != 'service'}
        verify_params['page'] = 1
        adapt_note = f"dropped the service filter ('{api_p.get('service')}') to test breadth"
    else:
        q_words = (api_p.get('q') or '').replace(' only', '').split()
        if len(q_words) > 2:
            verify_params = {'q': ' '.join(q_words[:2]), 'page': 1}
            if api_p.get('price'):
                verify_params['price'] = api_p['price']
            adapt_note = f"trimmed keywords from '{api_p.get('q', '')}' to '{verify_params['q']}' for a broader semantic match"
        else:
            verify_params = {**api_p, 'page': 2}
            adapt_note = 'advanced to page 2 of the same query (single-token query — no broader trim available)'
    rv = P__call_api('find_product', verify_params)
    P__absorb_hit(rv, unique, seen)
    adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (rv or {}).get('result', [])[:3]]
    new_count = len((rv or {}).get('result', []))
    think_v = P__narrate_step(ctx.query, {'search_query': verify_params.get('q', ''), 'adaptation': adapt_note, 'phase1_judge_score': jscore, 'phase1_pick': {'product_id': str(best.get('product_id', '') or ''), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(unique)}, fallback=f"Fast-accept pick (pid {best.get('product_id', '')}, score {jscore:.1f}). Verification probe: {adapt_note}. Returned {new_count} candidates; top: {adapted_top}. Pool now {len(unique)}.")
    P__pipe_append_step(ctx, think_v, [rv])
    P_logger.info('_product_verification_probe: adapt=%r new_count=%d pool=%d', adapt_note, new_count, len(unique))

def P__product_apply_coverage_gate(spec: dict, best: dict | None, scored_candidates: list[tuple[dict, float]] | None) -> dict | None:
    """Swap winner when attribute coverage is poor and a better-covered challenger exists.

    Only fires when:
      * ≥2 structured constraints are present,
      * the current best has judge score < 8 AND attribute coverage < 0.3,
      * a challenger exists with coverage ≥ 0.3 higher and batch score ≥ 6.
    """
    constraints = spec.get('constraints') or {}
    if not (best and isinstance(constraints, dict) and (len(constraints) >= 2) and scored_candidates):
        return best
    best_pid = str(best.get('product_id', '') or '')
    best_cov = P__attr_coverage(best, P__detail_cache.get(best_pid), constraints)
    judge_now = float(best.get('_llm_relevance_score') or 0.0)
    if judge_now < 8.0 and best_cov < 0.3:
        challenger: tuple[dict, float, float] | None = None
        for cand, sc in scored_candidates[:10]:
            cand_pid = str(cand.get('product_id', '') or '')
            if cand_pid == best_pid or sc < 6.0:
                continue
            cov = P__attr_coverage(cand, P__detail_cache.get(cand_pid), constraints)
            if cov - best_cov < 0.3:
                continue
            if challenger is None or cov > challenger[1] or (cov == challenger[1] and sc > challenger[2]):
                challenger = (cand, cov, sc)
        if challenger is not None:
            P_logger.info('_coverage_gate: swapping pid=%s (cov=%.2f jscore=%.1f) -> pid=%s (cov=%.2f sc=%.1f)', best_pid, best_cov, judge_now, str(challenger[0].get('product_id', '') or ''), challenger[1], challenger[2])
            return challenger[0]
    return best

def P__pipe_run_product(ctx, params: dict) -> None:
    """Single-product path aligned with agent_3 ``handle_product_task`` (phased search, judge, broaden)."""
    specs = params.get('products', [{}])
    spec = specs[0] if specs else {}
    api_p = P__spec_to_query(spec)
    constraints = spec.get('constraints') or {}
    unique: list[dict] = []
    seen: set[str] = set()
    scored_candidates: list[tuple[dict, float]] | None = None
    P_logger.info('_run_product: start (agent_3-style) query=%r api_p=%r constraints=%r', ctx.query, api_p, constraints)
    phase1_calls: list = []
    r1 = P__call_api('find_product', {**api_p, 'page': 1})
    phase1_calls.append(r1)
    P__absorb_hit(r1, unique, seen)
    top_preview = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in unique[:5]]
    think_search = P__narrate_step(ctx.query, {'search_query': api_p.get('q', ''), 'price_filter': api_p.get('price'), 'service_filter': api_p.get('service'), 'total_results': len(unique), 'top_candidates': top_preview, 'hypothetical_title': spec.get('hypothetical_title'), 'constraints': constraints}, fallback=f"I ran the initial search for '{api_p.get('q', '')}' (price={api_p.get('price', 'any')}, service={api_p.get('service', 'any')}). Page 1 returned {len(unique)} unique candidates. The leading candidates right now are: {top_preview}.")
    P__pipe_append_step(ctx, think_search, phase1_calls)
    best = P__product_judge_pool(ctx.query, unique, spec)
    jscore = float(best.get('_llm_relevance_score', 0.0)) if best else 0.0
    fast_accept = bool(best) and jscore >= P_FAST_ACCEPT_SCORE
    P_logger.debug('_run_product: initial_pick pid=%s jscore=%.2f fast_accept=%s', str(best.get('product_id', '') or '') if best else None, float(jscore), bool(fast_accept))
    if fast_accept and P__product_probe_time_ok():
        P__product_verification_probe(ctx, spec, api_p, best, jscore, unique, seen)
    if not fast_accept and (not best or jscore <= P_LOW_JUDGE_SCORE):
        phase2_calls: list = []
        probes_allowed = P__product_probe_time_ok()
        if probes_allowed:
            r2 = P__call_api('find_product', {**api_p, 'page': 2})
            phase2_calls.append(r2)
            P__absorb_hit(r2, unique, seen)
            if api_p.get('service'):
                relaxed = {k: v for k, v in api_p.items() if k != 'service'}
                rr = P__call_api('find_product', {**relaxed, 'page': 1})
                phase2_calls.append(rr)
                P__absorb_hit(rr, unique, seen)
            q_raw = (api_p.get('q') or '').replace(' only', '').strip()
            words = q_raw.split()
            if len(words) > 2:
                rs = P__call_api('find_product', {'q': ' '.join(words[:2]), 'page': 1})
                phase2_calls.append(rs)
                P__absorb_hit(rs, unique, seen)
            if len(unique) < 10:
                hyde_q = P__seller_hyde_query(spec)
                api_q_norm = (api_p.get('q') or '').lower()
                if hyde_q and hyde_q != api_q_norm:
                    hyde_params: dict = {'q': hyde_q, 'page': 1}
                    if api_p.get('price'):
                        hyde_params['price'] = api_p['price']
                    rh = P__call_api('find_product', hyde_params)
                    phase2_calls.append(rh)
                    P__absorb_hit(rh, unique, seen)
        note_bits: list[str] = []
        if best is not None:
            note_bits.append(f'the initial judge score was only {jscore:.1f} (threshold {P_LOW_JUDGE_SCORE})')
        else:
            note_bits.append('page 1 returned no usable pick')
        note_bits.append('broadened retrieval with page 2, a service-relaxed search, a short-keyword search, and a seller-vocabulary probe when the pool stayed small')
        if not probes_allowed:
            note_bits.append(f'broadening was skipped because the session clock passed {P_PRODUCT_PROBE_ELAPSED_MAX:.0f}s elapsed')
        fallback_broaden = 'I noticed ' + '; '.join(note_bits) + f'. The candidate pool is now {len(unique)} distinct products.'
        think_broaden = P__narrate_step(ctx.query, {'search_query': api_p.get('q', ''), 'note': fallback_broaden, 'total_results_after_broadening': len(unique), 'constraints': constraints}, fallback=fallback_broaden)
        P__pipe_append_step(ctx, think_broaden, phase2_calls)
        constraints_meaningful = isinstance(constraints, dict) and len(constraints) >= 2
        cap_slice = unique[:P_PRODUCT_BATCH_SCORE_CAP]
        if unique and constraints_meaningful and P__product_finalise_time_ok():
            cand_pids = [str(p.get('product_id', '') or '') for p in cap_slice if p.get('product_id')]
            P__load_details(cand_pids)
            scored_candidates = P__score_listings(str(spec.get('query') or spec.get('keywords') or ctx.query), cap_slice, P__detail_cache, only_product_type=bool(spec.get('only_product_type', False)))
            P_logger.info('_run_product: batch_scored %d candidates', len(scored_candidates or []))
        best = P__product_judge_pool(ctx.query, unique, spec)
    best = P__product_apply_coverage_gate(spec, best, scored_candidates)
    if not best:
        P_logger.info('_run_product: no_selection')
        P__pipe_finalize(ctx, [P_SENTINEL_PID], 'failure', think='No suitable product matched the constraints.')
        return
    pid = str(best.get('product_id', '') or '')
    P_logger.info('_run_product: selected pid=%s price=%r title_prefix=%r', pid, best.get('price'), str(best.get('title', '') or '')[:120])
    P__pipe_weigh_single(ctx, best, unique, spec)
    constraint_check = P__verify_pick(title=best.get('title', ''), price=best.get('price'), parsed_spec=spec)
    final_alts = P__m_top_alternatives_for_narration(best, unique, spec, ctx.query, n=2, with_title=True)
    compare_clause = P__m_clause_compare_single(best, final_alts, ctx.query, spec)
    llm_reason = str(best.get('_llm_reason', '') or '').strip()
    fb_text = f"Selected product_id={pid} title='{str(best.get('title', ''))[:100]}' price={best.get('price')} service={best.get('service')}. " + (f'LLM reason: {llm_reason}' if llm_reason else 'Chosen by heuristic ranking.') + compare_clause
    detail = P__detail_cache.get(pid, {})
    think_sel = P__narrate_step(ctx.query, {'selected': {'product_id': pid, 'title': best.get('title', ''), 'price': best.get('price'), 'service': best.get('service'), 'attributes': detail.get('attributes', {}) if isinstance(detail, dict) else {}, 'sku_options_sample': list((detail.get('sku_options', {}) if isinstance(detail, dict) else {}).values())[:3]}, 'constraints': {'price_range': spec.get('price_range'), 'service': spec.get('service'), 'keywords': spec.get('keywords'), 'required_attrs': constraints}, 'constraint_check': constraint_check, 'alternatives': final_alts, 'llm_reason': llm_reason}, fallback=fb_text)
    P__pipe_finalize(ctx, [pid], 'success', think=think_sel, llm_reason=llm_reason)

def P__pipe_process_shop_query(ctx, params: dict) -> P__ShopResult | None:
    specs = params.get('products', [])
    n_specs = len(specs)
    if not specs:
        P__pipe_finalize(ctx, [P_SENTINEL_PID], 'failure', think='No product specs found in shop query.')
        return None
    voucher_budget: tuple[float, float] | None = None
    if n_specs in (2, 3) and bool(params.get('is_shop_voucher')) and params.get('voucher'):
        vn = P__norm_voucher(params.get('voucher'))
        ceiling = P__voucher_ceiling(vn)
        if ceiling is not None and ceiling > 0:
            voucher_budget = (float(vn.get('threshold', 0) or 0.0), float(ceiling))
    kw_list = [s.get('keywords') or s.get('q', '') for s in specs]
    think_analyze = P__narrate_step(ctx.query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fallback=f"Same-shop task: I must find all {n_specs} product line-items in one seller. For each spec I run catalog search (`find_product`) for up to 3 pages, deduping by `product_id` and stopping after at most {P_TWO_SPEC_COLLECT_CAP} listings per spec. Per-spec keywords: {kw_list}. Parsed price bands: {[s.get('price_range') for s in specs]}. Service filters: {[s.get('service') for s in specs]}.")
    all_results: list[list[P_ListingRow]] = []
    search_calls: list = []
    max_pages = 3
    collect_cap = P_TWO_SPEC_COLLECT_CAP
    for spec in specs:
        base_params = P__spec_to_query(spec)
        hits: list[P_ListingRow] = []
        seen: set[str] = set()
        for pg in range(1, max_pages + 1):
            if collect_cap is not None and len(hits) >= collect_cap:
                break
            response = P__call_api('find_product', {**base_params, 'page': pg})
            search_calls.append(response)
            rows = response.get('result') or []
            for row in rows:
                if collect_cap is not None and len(hits) >= collect_cap:
                    break
                product_id = str(row.get('product_id', ''))
                if not product_id or product_id in seen:
                    continue
                hits.append(row)
                seen.add(product_id)
        all_results.append(hits)
    cand_ids_by_spec = [P__pid_list(rows) for rows in all_results]
    all_cand_ids = P__merged_pids(cand_ids_by_spec)
    cand_details_by_spec = [[{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in rows[:10]] for rows in all_results]
    think_pool = P__narrate_step(ctx.query, {'product_count': n_specs, 'spec_keywords': kw_list, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'candidate_details_by_spec': cand_details_by_spec}, fallback=f'Retrieval done. Per-spec candidate pools (pid/shop/price): ' + ' | '.join((f"spec[{i}] '{kw_list[i]}': [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ₱' + str(r.get('price', '')) for r in all_results[i][:5]))}]" for i in range(n_specs))) + f'. Union ids={all_cand_ids}. Next I batch-score every row with `_score_listings` (relevance 0–10) and keep only items with score ≥ {P_SHOP_SCORE_MIN} for same-shop coverage analysis.')
    P__pipe_append_step(ctx, think_analyze, search_calls)
    P__pipe_append_step(ctx, think_pool, [])
    think_scoring_plan = P__narrate_step(ctx.query, {'stage': 'batch_scoring', 'score_threshold': P_SHOP_SCORE_MIN, 'product_count': n_specs, 'spec_keywords': kw_list}, fallback=f"Scoring strategy: for each of the {n_specs} spec pools I call `_score_listings`, which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). The scorer assigns an integer relevance score 0–10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {P_SHOP_SCORE_MIN}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A — exactly 1 full-coverage shop → pick first high-scoring product per spec from that shop; Case B — 2+ full-coverage shops → rank by heuristic score sum, take top {P_SHOP_TOP_N}, LLM-elect winner shop + one item per spec; Case C — no full-coverage shop → bidirectional two-spec / three-spec pipelines or `_anchor_strategy`.")
    P__pipe_append_step(ctx, think_scoring_plan, [])
    spec_scored: list[list[tuple[P_ListingRow, float]]] = []
    score_floor = P_SHOP_SCORE_MIN
    for sidx, (spec, products) in enumerate(zip(specs, all_results)):
        search_q = spec.get('query') or spec.get('keywords') or ctx.query
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = P__load_details(pids)
        scored_pairs = P__score_listings(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)))
        filtered = [(p, sc) for p, sc in scored_pairs if sc >= score_floor]
        spec_scored.append(filtered)
        P_logger.info('_process_shop_query: spec[%d] %d products ? %d passed score >= %.1f', sidx, len(scored_pairs), len(filtered), score_floor)
    filtered_results: list[list[P_ListingRow]] = [[p for p, _ in scored] for scored in spec_scored]
    shop_coverage = P__index_by_shop(filtered_results)
    full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == n_specs]
    scoring_summary = [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'total_collected': len(all_results[sidx]), 'passed_threshold': len(spec_scored[sidx]), 'candidate_product_ids': cand_ids_by_spec[sidx], 'top_candidates': [{'product_id': str(p.get('product_id', '')), 'shop_id': str(p.get('shop_id', '')), 'title': p.get('title', ''), 'price': p.get('price'), 'score': sc} for p, sc in spec_scored[sidx][:5]]} for sidx in range(n_specs)]
    fb_scoring = f'Scoring phase: for each spec I called `_score_listings` on that spec’s search results (details from `view_product_information`), then dropped candidates below {score_floor}/10. ' + ' | '.join((f"spec[{sidx}] '{specs[sidx].get('keywords', '')}': {len(spec_scored[sidx])}/{len(all_results[sidx])} passed; top=[{', '.join(('pid=' + str(p.get('product_id', '')) + ' shop=' + str(p.get('shop_id', '')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for p, sc in spec_scored[sidx][:5]))}]" for sidx in range(n_specs))) + f". I then group surviving rows by `shop_id`: a “full-coverage” shop appears in every spec’s filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
    think_scoring = P__narrate_step(ctx.query, {'scoring_summary': scoring_summary, 'score_threshold': score_floor, 'full_coverage_shops_found': len(full_shops), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_scoring)
    P__pipe_append_step(ctx, think_scoring, [])
    if full_shops:
        case_label = f"Case {('A' if len(full_shops) == 1 else 'B')}"
        case_desc = f'Exactly 1 shop covers every spec — taking it directly as the winner.' if len(full_shops) == 1 else f'{len(full_shops)} shops each carry products for all {n_specs} specs. I will rank them by summed per-spec heuristic score (`_sort_shops`), keep the top {P_SHOP_TOP_N}, then let the item-judge LLM (`_choose_shop_llm`) pick the best shop and the best product per spec.'
    else:
        case_label = 'Case C'
        case_desc = f"No shop has products in every spec's filtered pool. " + (f'For {n_specs} specs I use the bidirectional two-spec pipeline (top-{P_TWO_SPEC_TOP_SHOPS} shops per spec, cross-spec pool ≤{P_TWO_SPEC_BIDIR_POOL_CAP}, item-judge both legs, pick direction with highest sum-of-scores).' if n_specs == 2 else f'For {n_specs} specs I classify the sub-case (single-top-scorer → three-spec pipeline; other modes → `_anchor_strategy`). `_anchor_strategy` first tries partial-coverage fill (n−1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops → `_sort_shops` → `_choose_shop_llm`) to elect the winning shop and one product per spec.' if n_specs == 3 else f'For {n_specs} specs, `_anchor_strategy` first tries partial-coverage fill (n−1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec.')
    think_route = P__narrate_step(ctx.query, {'resolution_case': case_label, 'full_coverage_shops_count': len(full_shops), 'full_coverage_shop_ids': full_shops[:10], 'n_specs': n_specs}, fallback=f'Resolution routing: {case_label}. {case_desc}')
    P__pipe_append_step(ctx, think_route, [])
    if n_specs not in P_SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS and len(full_shops) == 1:
        shop_id = full_shops[0]
        used_ids: set[str] = set()
        chosen_pids: list[str] = []
        chosen_products: list[P_ListingRow] = []
        for sidx in range(n_specs):
            picked: P_ListingRow | None = None
            for p in shop_coverage[shop_id].get(sidx, []):
                pid = str(p.get('product_id', ''))
                if pid and pid not in used_ids:
                    chosen_pids.append(pid)
                    used_ids.add(pid)
                    picked = p
                    break
            chosen_products.append(picked or {})
        if len(chosen_pids) == n_specs:
            enriched = P__enrich_listings([{'product_id': pid} for pid in chosen_pids])
            leaders_a: list = []
            pools_a: list = []
            for sidx in range(n_specs):
                pool = shop_coverage[shop_id].get(sidx, []) or []
                pools_a.append(pool)
                lead_pid = chosen_pids[sidx]
                lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                leaders_a.append(lead)
            P__pipe_weigh_multi(ctx, leaders_a, pools_a, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [P__verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            ctx_found: dict = {'shop_id': shop_id, 'note': 'Only one shop found covering all product specs.', 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            think_found = P__narrate_step(ctx.query, ctx_found, fallback=f'Exactly one shop satisfies all specs after scoring: shop_id={shop_id}. For each spec I take the first high-scoring product from that shop’s `shop_coverage` slice (unique product_ids, one per spec). Chosen product_ids={chosen_pids}. I then ran multi-spec weighing and keyword/price `_verify_pick` against each parsed spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
            return P__ShopResult(shop_id=str(shop_id), product_ids=list(chosen_pids), think=think_found, leader_products=[dict(p) if p else {} for p in chosen_products], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if n_specs not in P_SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS and len(full_shops) > 1:
        preranked = P__sort_shops(full_shops, shop_coverage, specs, ctx.query)
        top_pool = preranked[:P_SHOP_TOP_N]
        shop_id, chosen = P__choose_shop_llm(top_pool, shop_coverage, specs, ctx.query)
        chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
        if shop_id and len(chosen_ids) == n_specs:
            enriched = P__enrich_listings([{'product_id': pid} for pid in chosen_ids])
            llm_reasoning = [{'spec_index': sidx, 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx]['reason'], 'relevance_score': chosen[sidx]['score']} for sidx in range(n_specs) if sidx in chosen]
            leaders_b: list = []
            pools_b: list = []
            for sidx in range(n_specs):
                pool = (shop_coverage.get(shop_id) or {}).get(sidx, []) or []
                pools_b.append(pool)
                lead_pid = chosen.get(sidx, {}).get('product_id', '')
                lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                if lead is not None:
                    lead = dict(lead)
                    lead['_llm_reason'] = chosen.get(sidx, {}).get('reason', '')
                    lead['_llm_relevance_score'] = chosen.get(sidx, {}).get('score', 0)
                leaders_b.append(lead)
            P__pipe_weigh_multi(ctx, leaders_b, pools_b, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [P__verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            ctx_found = {'shop_id': shop_id, 'note': f'{len(full_shops)} full-coverage shops prefiltered to top {min(len(full_shops), P_SHOP_TOP_N)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': enriched, 'llm_reasoning': llm_reasoning, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            think_found = P__narrate_step(ctx.query, ctx_found, fallback=f'Multiple shops ({len(full_shops)}) had full coverage after filtering. I rank them with `_sort_shops` (sum of best per-spec title heuristics), keep the top {len(top_pool)} candidate shops (cap {P_SHOP_TOP_N}), then `_choose_shop_llm` picks one winner and a product per spec with per-spec judge reasons/scores. Winning shop_id={shop_id}, product_ids={chosen_ids}. Finally: `_weigh_multi` + `_verify_pick` per spec. (Pools by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
            return P__ShopResult(shop_id=str(shop_id), product_ids=list(chosen_ids), think=think_found, leader_products=[dict(lp) if lp else {} for lp in leaders_b], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if not full_shops:
        spec_scored_case_c = P__filter_spec_floor(spec_scored, P_TWO_SPEC_SCORE_FLOOR)
        if n_specs == 2:
            pair_res = P__pipe_two_spec_resolve(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
            if pair_res is not None:
                return pair_res
        if n_specs == 3:
            c_mode = P__classify_case_c(spec_scored_case_c, specs)
            P_logger.info('_process_shop_query: Case C n_specs=3 resolution_mode=%d (three-spec pipeline fires only for mode=1)', c_mode)
            if c_mode == 1:
                triple_res = P__pipe_three_spec_resolve(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                if triple_res is not None:
                    return triple_res
    P_logger.info('_process_shop_query: Case C - no full-coverage shop (%d specs, %d shops after score filtering). Applying anchor-product strategy.', n_specs, len(shop_coverage))
    resolved_pids, case_c_ctx = P__anchor_strategy(specs, spec_scored, shop_coverage, ctx.query, n_specs, is_shop_voucher=bool(params.get('is_shop_voucher', False)), voucher_budget=voucher_budget)
    if resolved_pids and len(resolved_pids) == n_specs:
        resolution_mode = case_c_ctx.get('resolution_mode', 0)
        if resolution_mode == 4:
            fb_case_c = f"Resolution 4: {case_c_ctx.get('partial_shops_evaluated', 0)} shops covering {n_specs - 1}/{n_specs} specs evaluated. Winner shop {case_c_ctx.get('winner_shop_id')} (score={case_c_ctx.get('winner_shop_score')}). Filled missing spec[{case_c_ctx.get('missing_spec_idx')}] ('{case_c_ctx.get('missing_spec_keywords')}') by searching within that shop. Resolved PIDs: {list(resolved_pids)}."
        elif resolution_mode == 5:
            anchor = case_c_ctx.get('anchor', {})
            fb_case_c = f"Resolution 5 (anchor v2 — re-score top shops): {case_c_ctx.get('tie_note', '')} {case_c_ctx.get('anchor_full_shops_count', 0)} full-coverage shop(s) after re-scoring {len(case_c_ctx.get('anchor_shops_selected', []))} selected shops. Winning shop_id={anchor.get('shop_id')}. Resolved PIDs: {list(resolved_pids)}."
        else:
            anchor = case_c_ctx.get('anchor', {})
            fb_case_c = f"Resolution {resolution_mode} (attempt {case_c_ctx.get('anchor_attempt', 1)}): {case_c_ctx.get('tie_note', '')} Anchor: spec[{anchor.get('spec_idx')}] '{anchor.get('keywords')}' product_id={anchor.get('product_id')} price={anchor.get('price')} shop_id={anchor.get('shop_id')}. Searched remaining specs within that shop. Resolved PIDs: {list(resolved_pids)}."
        think_case_c = P__narrate_step(ctx.query, {'case_c_resolution': case_c_ctx, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_case_c)
        P__pipe_append_step(ctx, think_case_c, [])
        winner_shop = str(case_c_ctx.get('anchor', {}).get('shop_id') or case_c_ctx.get('winner_shop_id', 'resolved'))
        enriched = P__enrich_listings([{'product_id': pid} for pid in resolved_pids])
        leaders_c = [dict(info) for info in enriched]
        pools_c = [[] for _ in range(n_specs)]
        P__pipe_weigh_multi(ctx, leaders_c, pools_c, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [P__verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
        pick_lines = '; '.join((f"pid {str(info.get('product_id', ''))} '{str(info.get('title', ''))[:60]}' ₱{info.get('price')}" for info in enriched or []))
        ctx_found: dict = {'shop_id': winner_shop, 'selected_products': enriched, 'llm_reasoning': case_c_ctx.get('filled_specs', []), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if cc is not None:
            ctx_found['constraint_checks'] = cc
        think_found = P__narrate_step(ctx.query, ctx_found, fallback=f'Case C — no shop had all specs in the filtered pools, so `_anchor_strategy` ran (resolution_mode={resolution_mode}): ' + (f"partial-coverage fill: shop {case_c_ctx.get('winner_shop_id')} covered {n_specs - 1}/{n_specs} specs; missing spec filled by in-shop search." if resolution_mode == 4 else f'anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, re-scored, then Case-B logic elected shop_id={winner_shop}.' if resolution_mode == 5 else f'anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop.') + f' Final shop_id={winner_shop}; per-spec picks: {pick_lines}. All {len(resolved_pids)} product_ids come from that seller.')
        return P__ShopResult(shop_id=winner_shop, product_ids=list(resolved_pids), think=think_found, leader_products=list(leaders_c), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    is_shop_voucher = bool(params.get('is_shop_voucher', False))
    if is_shop_voucher:
        best_per_spec_pids: list[str] = []
        for scored in spec_scored:
            pid = str(scored[0][0].get('product_id', '')) if scored else ''
            if pid:
                best_per_spec_pids.append(pid)
        if len(best_per_spec_pids) == n_specs:
            P_logger.info('_process_shop_query: anchor exhausted under shop-voucher mode; returning cross-shop top-1 fallback pids=%s', best_per_spec_pids)
            fallback_think = P__narrate_step(ctx.query, {'recommended_product_ids': best_per_spec_pids, 'status': 'success', 'note': f'Anchor strategy could not find a single shop covering all {n_specs} specs. Falling back to top-1 per spec across shops. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=f'Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate per spec (first entry in each scored pool after threshold), which may come from different shops: product_ids={best_per_spec_pids}. This is a last-resort fallback — it does not guarantee one seller for all items.')
            return P__ShopResult(shop_id='cross-shop-fallback', product_ids=list(best_per_spec_pids), think=fallback_think, leader_products=[], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    end_fail = P__narrate_step(ctx.query, {'recommended_product_ids': P_SENTINEL_PID, 'status': 'failure', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'note': f'Could not find a single shop carrying all {n_specs} required products.'}, fallback=f'Shop task failed: after retrieval, `_score_listings` filtering, Case C bidirectional/three-spec attempts, and `_anchor_strategy`, no seller covers every spec. No cross-shop fallback applies here (non–shop-voucher query). Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}.', force=True)
    P__pipe_finalize(ctx, [P_SENTINEL_PID], 'failure', think=end_fail)
    return None

def P__pipe_run_shop(ctx, params: dict) -> None:
    """Same-shop multi-product (non-voucher): resolve then emit."""
    result = P__pipe_process_shop_query(ctx, params)
    if result:
        P__pipe_finalize(ctx, result.product_ids, 'success', think=result.think)

def P__pipe_run_shop_voucher(ctx, params: dict) -> None:
    """Multi-spec same-shop voucher: same-shop resolution; then budget check / marginal repair."""
    products = params.get('products') or []
    n_specs = len(products)
    if not products:
        P__pipe_finalize(ctx, [P_SENTINEL_PID], 'failure', think='No product specs found in shop voucher query.')
        return
    if n_specs < 2:
        P__pipe_run_voucher(ctx, params)
        return
    voucher = P__norm_voucher(params.get('voucher'))
    allowed_total = P__voucher_ceiling(voucher)
    if not allowed_total or allowed_total <= 0:
        P__pipe_finalize(ctx, [P_SENTINEL_PID], 'failure', think='Could not calculate allowed total from voucher parameters.')
        return
    threshold = float(voucher.get('threshold', 0) or 0.0)
    result = P__pipe_process_shop_query(ctx, params)
    if not result:
        return
    leaders = result.leader_products
    cart_total = sum((float(x.get('price', 0) or 0.0) for x in leaders))
    within_ok = bool(threshold <= cart_total <= allowed_total + 1e-06)
    _window_status = 'within_window' if within_ok else 'below_threshold' if cart_total < threshold else 'above_allowed_total'
    think_window_check = P__narrate_step(ctx.query, {'stage': 'shop_voucher_window_check', 'shop_id': result.shop_id, 'same_shop_product_ids': result.product_ids, 'cart_total': round(cart_total, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'window_status': _window_status, 'within_window': within_ok}, fallback=f'Shop-voucher window check: the same-shop resolution produced product_ids={result.product_ids} (shop_id={result.shop_id}) with cart_total={cart_total:.2f}. The voucher math requires threshold={threshold:.2f} ≤ cart_total ≤ allowed_total={allowed_total:.2f}. Status: {_window_status}. ' + ('Cart is within the voucher window — proceeding to finalize.' if within_ok else f'Cart exceeds allowed_total by {cart_total - allowed_total:.2f} — triggering marginal repair: I will re-probe min/max prices per spec inside shop_id={result.shop_id} (`_probe_edges_shop`), build tight marginal price bands (`_build_margin_pools`, score_floor={P_VOUCHER_SCORE_FLOOR}), then `_emit_voucher_result` attempts swap-down until the cart fits [threshold, allowed_total].' if cart_total > allowed_total + 1e-06 else f'Cart is below threshold={threshold:.2f} — finalizing with failure since the voucher minimum spend is not met.'))
    P__pipe_append_step(ctx, think_window_check, [])
    if cart_total <= allowed_total + 1e-06:
        if within_ok:
            P__pipe_finalize(ctx, result.product_ids, 'success', think=result.think)
        else:
            below_thr = cart_total < threshold
            end_soft = P__narrate_step(ctx.query, {'recommended_product_ids': ','.join(result.product_ids), 'status': 'failure', 'total_before_discount': round(cart_total, 2), 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'within_voucher_window': False, 'note': f"Same-shop cart within allowed_total but outside [threshold, allowed_total] ({('below threshold' if below_thr else 'boundary')}).", 'all_candidate_product_ids': result.all_candidate_product_ids, 'shop_id': result.shop_id}, fallback=f'Shop voucher check failed after same-shop picks: cart total {cart_total:.2f} must sit in [threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}] (allowed_total is the voucher math ceiling from budget/discount/cap). Status failure while keeping cart product_ids={result.product_ids}, shop_id={result.shop_id}.', force=True)
            P__pipe_finalize(ctx, result.product_ids, 'failure', think=end_soft)
        return
    over_note = P__narrate_step(ctx.query, {'shop_id': result.shop_id, 'same_shop_cart_total': round(cart_total, 2), 'allowed_total': round(allowed_total, 2), 'threshold': threshold, 'note': 'Same-shop recommendation exceeds allowed_total; probing min/max per spec in-shop and running marginal-band retrieval + budget repair within this shop.', 'all_candidate_product_ids': result.all_candidate_product_ids}, fallback=f'Shop voucher marginal repair: the same-shop cart total {cart_total:.2f} exceeds allowed_total {allowed_total:.2f}, so I probe min/max per-spec prices inside shop_id={result.shop_id} (`_probe_edges_shop` with priceasc/pricedesc), build tight marginal price bands (`_build_margin_pools`), re-score with `_score_listings` floor {P_VOUCHER_SCORE_FLOOR}, then `_emit_voucher_result` picks/swap-down until the cart fits or I fail the window check. Starting picks: {result.product_ids}.')
    P__pipe_append_step(ctx, over_note, [])
    minima, maxima, probe_calls = P__probe_edges_shop(products, allowed_total, result.shop_id)
    probe_pids = P__gather_result_ids(probe_calls)
    P_logger.info('_run_shop_voucher marginal repair: shop_id=%s allowed_total=%.2f threshold=%.2f n_specs=%d min_prices=%s max_prices=%s', result.shop_id, allowed_total, threshold, n_specs, minima, maxima)
    pools, pool_calls = P__build_margin_pools(products, n_specs, threshold, allowed_total, minima, maxima, ctx.query, P_VOUCHER_SCORE_FLOOR, shop_id=result.shop_id)
    search_calls = probe_calls + pool_calls
    P__pipe_emit_voucher_result(ctx, products, n_specs, threshold=threshold, allowed_total=allowed_total, voucher=voucher, pools=pools, search_calls=search_calls, probe_product_ids=probe_pids, extra_candidate_id_lists=[result.all_candidate_product_ids], marginal_done_extra={'shop_id': result.shop_id, 'shop_voucher_marginal_repair': True, 'same_shop_phase_cart_total': round(cart_total, 2)})

def P__pipe_run_voucher(ctx, params: dict) -> None:
    products = params.get('products', [])
    n_specs = len(products)
    if not products:
        P__pipe_finalize(ctx, [P_SENTINEL_PID], 'failure', think='No product specs found in voucher query.')
        return
    voucher = P__norm_voucher(params.get('voucher'))
    allowed_total = P__voucher_ceiling(voucher)
    if not allowed_total or allowed_total <= 0:
        P__pipe_finalize(ctx, [P_SENTINEL_PID], 'failure', think='Could not calculate allowed total from voucher parameters.')
        return
    if n_specs == 2:
        P__pipe_run_two_spec_voucher(ctx, params, products, voucher, float(allowed_total))
        return
    kw_list = [spec.get('keywords', '') for spec in products]
    think_analyze = P__narrate_step(ctx.query, {'product_count': n_specs, 'budget': voucher.get('budget'), 'allowed_total': round(allowed_total, 2), 'products': [{'keywords': spec.get('keywords'), 'price_range': spec.get('price_range')} for spec in products]}, fallback=f"Platform/voucher ({n_specs} specs): computed allowed_pre_discount_total={allowed_total:.2f} (from budget/discount rules), threshold={float(voucher.get('threshold', 0) or 0):.2f}. Issued a quick `find_product` pricedesc scan to `1-{allowed_total:.0f}` per spec to estimate which line-items are expensive, then greedily fill the cart in that heavy-first order — each pick intersects the live budget headroom with the spec’s parsed price_range, searches pages 1–2, and uses `_elect_best`/`_load_details` before moving on.")
    scan_calls: list = []
    max_prices: list[float] = []
    for spec in products:
        sp = P__spec_to_query(spec, include_price=False)
        sp['price'] = f'1-{allowed_total:.0f}'
        sp['sort'] = 'pricedesc'
        r = P__call_api('find_product', sp)
        scan_calls.append(r)
        found = r.get('result') or []
        max_prices.append(float(found[0].get('price', 0)) if found else 0.0)
    P__pipe_append_step(ctx, think_analyze, scan_calls)
    P_logger.info('_run_voucher: allowed_total=%.2f n_specs=%d max_prices=%s', allowed_total, n_specs, max_prices)
    remaining: list[int] = sorted(range(n_specs), key=lambda i: max_prices[i], reverse=True)
    P_logger.info('_run_voucher: initial processing order=%s', remaining)
    priority_order_meta = [{'spec_idx': i, 'keywords': products[i].get('keywords', ''), 'pricedesc_max_observed': max_prices[i], 'fill_priority': rank + 1} for rank, i in enumerate(remaining)]
    think_priority = P__narrate_step(ctx.query, {'stage': 'greedy_fill_order', 'allowed_total': round(allowed_total, 2), 'threshold': float(voucher.get('threshold', 0) or 0), 'n_specs': n_specs, 'priority_order': priority_order_meta}, fallback=f'Greedy fill order: I observed the highest-priced listing per spec from the `pricedesc` scan and sort specs by that observed maximum descending — the spec with the most expensive items is filled first (it consumes the most budget, so constraining it early avoids dead ends). Fill priority: ' + ', '.join((f"spec[{i}] '{products[i].get('keywords', '')}' (max≈{max_prices[i]:.0f})" for i in remaining)) + f". For each position the algorithm computes a live price band: ceiling = allowed_total − spent_so_far − sum(parsed_lo for remaining unpicked specs); floor = allowed_total/{n_specs} for the first pick, else 1. The intersection with the spec's own `price_range` gives the final search window. Within that window I call `find_product` (pages 1–2), then `_elect_best` to pick the winner.")
    P__pipe_append_step(ctx, think_priority, [])
    picked_products: list[P_ListingRow] = []
    picked_orig_idx: list[int] = []
    picked_pools: list[list] = []
    budget_calls: list = []
    while remaining:
        position = len(picked_products)
        is_anchor = position == 0
        spent = sum((float(p.get('price', 0)) for p in picked_products))
        found_valid = False
        for ci in list(remaining):
            others_ci = [j for j in remaining if j != ci]
            reserved = sum((lo or 0.0 for oi in others_ci for lo, _ in [P__parse_price_opt(products[oi].get('price_range'))]))
            ceiling = allowed_total - spent - reserved
            floor = (allowed_total / n_specs if is_anchor else 1.0) if n_specs > 1 else 1.0
            orig_lo, orig_hi = P__parse_price_opt(products[ci].get('price_range'))
            if n_specs == 1:
                threshold = float(voucher.get('threshold', 0) or 0)
                final_lo = max(orig_lo if orig_lo is not None else 0.0, threshold)
                final_hi = min(orig_hi if orig_hi is not None else float('inf'), allowed_total)
            else:
                final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
                final_hi = min(orig_hi if orig_hi is not None else float('inf'), ceiling)
            P_logger.info(f'final_lo: {final_lo}, final_hi: {final_hi}')
            if final_lo > final_hi:
                P_logger.info('_run_voucher: spec[%d] at position %d: empty intersection (%.2f > %.2f), trying next candidate', ci, position, final_lo, final_hi)
                continue
            sp = P__spec_to_query(products[ci], include_price=False)
            sp['price'] = f'{final_lo:.0f}-{final_hi:.0f}'
            cands_in_range: list[P_ListingRow] = []
            seen_pids: set[str] = set()
            for pg in range(1, 3):
                r = P__call_api('find_product', {**sp, 'page': pg})
                budget_calls.append(r)
                for row in r.get('result') or []:
                    rpid = str(row.get('product_id', ''))
                    if rpid and rpid not in seen_pids:
                        cands_in_range.append(row)
                        seen_pids.add(rpid)
            if not cands_in_range:
                P_logger.info('_run_voucher: spec[%d] no results in range %.0f-%.0f, trying next', ci, final_lo, final_hi)
                continue
            search_q = products[ci].get('query') or products[ci].get('keywords') or ctx.query
            cpids = [str(row.get('product_id', '')) for row in cands_in_range if row.get('product_id')]
            details = P__load_details(cpids)
            chosen = P__elect_best(search_q, cands_in_range, details, only_product_type=bool(products[ci].get('only_product_type', False)), model=P_BACKUP_LLM_)
            if chosen is None:
                chosen = cands_in_range[0]
            picked_products.append(chosen)
            picked_orig_idx.append(ci)
            picked_pools.append(cands_in_range)
            remaining = [j for j in remaining if j != ci]
            found_valid = True
            P_logger.info('_run_voucher: position %d ? spec[%d] picked product_id=%s price=%.2f range=%.0f-%.0f', position, ci, chosen.get('product_id'), float(chosen.get('price', 0)), final_lo, final_hi)
            _pick_price = float(chosen.get('price', 0) or 0.0)
            _new_spent = sum((float(p.get('price', 0) or 0.0) for p in picked_products))
            _remaining_slots = len(remaining)
            _cand_summary = [{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in cands_in_range[:10]]
            think_pick = P__narrate_step(ctx.query, {'cart_slot': position + 1, 'total_slots': n_specs, 'spec_idx': ci, 'spec_keywords': products[ci].get('keywords', ''), 'price_band_used': f'{final_lo:.0f}-{final_hi:.0f}', 'candidates_found': len(cands_in_range), 'candidates': _cand_summary, 'chosen_product_id': str(chosen.get('product_id', '')), 'chosen_shop_id': str(chosen.get('shop_id', '')), 'chosen_price': round(_pick_price, 2), 'spent_so_far': round(_new_spent, 2), 'budget_remaining': round(allowed_total - _new_spent, 2), 'slots_remaining': _remaining_slots}, fallback=f"Cart slot {position + 1}/{n_specs} filled: spec[{ci}] '{products[ci].get('keywords', '')}' → product_id={chosen.get('product_id', '')} shop_id={chosen.get('shop_id', '')} price={_pick_price:.2f} (band {final_lo:.0f}–{final_hi:.0f}, {len(cands_in_range)} candidates: [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ₱' + str(r.get('price', '')) for r in cands_in_range[:5]))}]; `_elect_best` picked the winner). Spent so far: {_new_spent:.2f} / {allowed_total:.2f}. " + (f'Remaining specs to fill: {_remaining_slots}.' if _remaining_slots > 0 else 'All specs filled — proceeding to final cart check.'))
            P__pipe_append_step(ctx, think_pick, [])
            break
        if not found_valid:
            P_logger.warning('_run_voucher: no valid candidate at position %d, failing', position)
            already_picked_pids = [str(p.get('product_id', '')) for p in picked_products if p.get('product_id')]
            think_fail = P__narrate_step(ctx.query, {'cart_slot': position, 'n_specs': n_specs, 'allowed_total': round(allowed_total, 2), 'spent_so_far': round(spent, 2), 'already_picked_product_ids': already_picked_pids, 'note': f'No product found for cart slot {position}/{n_specs} that fits within the remaining voucher budget.'}, fallback=f'Greedy voucher fill stalled at cart slot {position}/{n_specs}: no spec produced listings inside the remaining price band after reserving minima from unpicked specs (spent_so_far={spent:.2f}, hard ceiling allowed_total={allowed_total:.2f}). ' + (f'PIDs already chosen: {already_picked_pids}. ' if already_picked_pids else '') + 'Aborting with failure.')
            P__pipe_append_step(ctx, think_fail, budget_calls)
            P__pipe_finalize(ctx, [P_SENTINEL_PID], 'failure', think=f'Could not find a product for cart slot {position}/{n_specs} within the voucher budget constraints (allowed_total={allowed_total:.2f}). ' + (f'Already picked PIDs: {already_picked_pids}.' if already_picked_pids else ''))
            return
    pid_by_spec = {orig_idx: str(picked_products[pos].get('product_id', '')) for pos, orig_idx in enumerate(picked_orig_idx)}
    price_by_spec = {orig_idx: float(picked_products[pos].get('price', 0)) for pos, orig_idx in enumerate(picked_orig_idx)}
    ordered_pids = [pid_by_spec[sidx] for sidx in range(n_specs)]
    total_price = sum(price_by_spec.values())
    enriched = P__enrich_listings([{'product_id': pid_by_spec[sidx], 'title': picked_products[picked_orig_idx.index(sidx)].get('title', ''), 'price': picked_products[picked_orig_idx.index(sidx)].get('price')} for sidx in range(n_specs)])
    leaders_v: list = [None] * n_specs
    pools_v: list = [[]] * n_specs
    for pos, orig_idx in enumerate(picked_orig_idx):
        leaders_v[orig_idx] = picked_products[pos]
        pools_v[orig_idx] = picked_pools[pos] if pos < len(picked_pools) else []
    P__pipe_weigh_multi(ctx, leaders_v, pools_v, products)
    cc = None
    if len(products) == len(enriched):
        cc = [P__verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(products, enriched)]
    fb_done = f"Voucher (≥3 specs) greedy cart complete: pre-discount total={total_price:.2f} should be ≤ allowed_total={allowed_total:.2f} (parsed user budget={voucher.get('budget')}). I ran `_weigh_multi` on the per-spec pools I had searched and `_verify_pick` on each winner. Final ordered product_ids={ordered_pids}."
    ctx_done: dict = {'selected_products': enriched, 'total_before_discount': round(total_price, 2), 'budget_constraint': voucher}
    if cc is not None:
        ctx_done['constraint_checks'] = cc
    think_done = P__narrate_step(ctx.query, ctx_done, fallback=fb_done)
    P__pipe_append_step(ctx, think_done, budget_calls)
    P__pipe_finalize(ctx, ordered_pids, 'success')

def P__pipe_run_two_spec_voucher(ctx, params: dict, products: list[dict], voucher: dict, allowed_total: float) -> None:
    """Two-spec non-shop voucher flow using dual marginal bands + pair ranking."""
    if len(products) != 2:
        P__pipe_finalize(ctx, [P_SENTINEL_PID], 'failure')
        return
    threshold = float(voucher.get('threshold', 0) or 0.0)
    P_logger.info('_run_two_spec_voucher: start threshold=%.2f allowed_total=%.2f', threshold, allowed_total)
    think_two_spec_plan = P__narrate_step(ctx.query, {'stage': 'two_spec_voucher_init', 'n_specs': 2, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', '')}, fallback=f'Two-spec voucher pipeline start: threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}. Strategy — I first probe min/max prices for each spec via `_probe_edges` (`priceasc` + `pricedesc` queries within the 1–{allowed_total:.0f} window). Those probe prices anchor two marginal price bands per spec: Band A (high-end): [{threshold}/2, allowed_total − other_min] ∩ spec.price_range; Band B (low-end): [max(threshold − other_max, 0), allowed_total/2] ∩ spec.price_range. Both bands are fetched (pages 1–2, ≤20 items each), merged and deduplicated by product_id, then batch-scored with `_score_listings`. The two ranked lists (spec[0] and spec[1]) are combined into feasible pairs: first I check if top_A + top_B ≤ allowed_total; if not, I enumerate cross-pairs from the top-5 of each list and pick the pair with the highest sum-of-LLM-scores that satisfies threshold ≤ price_sum ≤ allowed_total.')
    P__pipe_append_step(ctx, think_two_spec_plan, [])
    minima, maxima, probe_calls = P__probe_edges(products, allowed_total)
    P_logger.info('_run_two_spec_voucher: probe edges minima=%s maxima=%s', minima, maxima)
    search_calls: list = list(probe_calls)
    think_probe = P__narrate_step(ctx.query, {'stage': 'price_probe_complete', 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', ''), 'spec_0_min_price': round(float(minima[0]) if minima else 0.0, 2), 'spec_0_max_price': round(float(maxima[0]) if maxima else 0.0, 2), 'spec_1_min_price': round(float(minima[1]) if len(minima) > 1 else 0.0, 2), 'spec_1_max_price': round(float(maxima[1]) if len(maxima) > 1 else 0.0, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Price probes complete. spec[0] '{products[0].get('keywords', '')}': min≈{(float(minima[0]) if minima else 0):.2f}, max≈{(float(maxima[0]) if maxima else 0):.2f}. spec[1] '{products[1].get('keywords', '')}': min≈{(float(minima[1]) if len(minima) > 1 else 0):.2f}, max≈{(float(maxima[1]) if len(maxima) > 1 else 0):.2f}. Now computing Band A and Band B for each spec and fetching candidates. spec[0] Band A ceiling = {allowed_total:.2f} − {(float(minima[1]) if len(minima) > 1 else 0):.2f} = {(allowed_total - float(minima[1]) if len(minima) > 1 else allowed_total):.2f}; spec[0] Band B floor = max({threshold:.2f} − {(float(maxima[1]) if len(maxima) > 1 else 0):.2f}, 0) = {(max(threshold - float(maxima[1]), 0) if len(maxima) > 1 else max(threshold, 0)):.2f}.")
    P__pipe_append_step(ctx, think_probe, probe_calls)

    def _norm_band(lo: float, hi: float, price_range: str | None) -> tuple[float, float] | None:
        band = P__clip_band(min(lo, hi), max(lo, hi), price_range)
        if band is None:
            return None
        blo, bhi = band
        if bhi <= 0:
            return None
        return (max(0.0, blo), max(0.0, bhi))

    def _collect_spec_candidates(sidx: int) -> tuple[list[dict], dict[str, Any]]:
        other = 1 - sidx
        spec = products[sidx]
        band_a = _norm_band(threshold / 2.0, allowed_total - float(minima[other] or 0.0), spec.get('price_range'))
        band_b = _norm_band(max(threshold - float(maxima[other] or 0.0), 0.0), allowed_total / 2.0, spec.get('price_range'))
        P_logger.info('_run_two_spec_voucher: spec[%d] computed bands A=%s B=%s (other=%d)', sidx, band_a, band_b, other)
        seen: set[str] = set()
        merged: list[dict] = []
        bands_meta: list[dict[str, float]] = []
        for band in (band_a, band_b):
            if band is None:
                continue
            lo, hi = band
            hits, calls = P__fetch_band_hits(spec, lo, hi, limit=20)
            search_calls.extend(calls)
            P_logger.info('_run_two_spec_voucher: spec[%d] band %.2f-%.2f fetched=%d', sidx, lo, hi, len(hits))
            bands_meta.append({'floor': round(lo, 2), 'ceiling': round(hi, 2)})
            for row in hits:
                pid = str(row.get('product_id', '')).strip()
                if not pid or pid in seen:
                    continue
                seen.add(pid)
                merged.append(dict(row))
        P_logger.info('_run_two_spec_voucher: spec[%d] merged unique candidates=%d', sidx, len(merged))
        P_logger.info('_run_two_spec_voucher: spec[%d] merged candidate ids=%s', sidx, [str(x.get('product_id', '')).strip() for x in merged])
        q = spec.get('query') or spec.get('keywords') or ctx.query
        pids = [str(x.get('product_id', '')) for x in merged if x.get('product_id')]
        details = P__load_details(pids)
        scored = P__score_listings(q, merged, details, only_product_type=bool(spec.get('only_product_type', False)))
        P_logger.info('_run_two_spec_voucher: spec[%d] llm scored candidates=%d', sidx, len(scored))
        ranked_rows: list[dict[str, Any]] = []
        for ridx, (prod, sc) in enumerate(scored, start=1):
            row = dict(prod)
            row['_llm_relevance_score'] = float(sc)
            row['_rank'] = ridx
            ranked_rows.append(row)
        ranked_rows.sort(key=lambda r: (-float(r.get('_llm_relevance_score', 0.0)), int(r.get('_rank', 10000))))
        for ridx, row in enumerate(ranked_rows, start=1):
            row['_rank'] = ridx
        top_pid = str(ranked_rows[0].get('product_id', '')).strip() if ranked_rows else ''
        top_sc = float(ranked_rows[0].get('_llm_relevance_score', 0.0)) if ranked_rows else 0.0
        P_logger.info('_run_two_spec_voucher: spec[%d] ranked=%d top_pid=%s top_score=%.2f', sidx, len(ranked_rows), top_pid, top_sc)
        P_logger.info('_run_two_spec_voucher: spec[%d] top ranked values=%s', sidx, [{'pid': str(r.get('product_id', '')).strip(), 'price': float(r.get('price', 0) or 0.0), 'score': float(r.get('_llm_relevance_score', 0.0)), 'rank': int(r.get('_rank', 10000))} for r in ranked_rows[:10]])
        return (ranked_rows, {'bands': bands_meta, 'count': len(ranked_rows)})
    ranked_a, meta_a = _collect_spec_candidates(0)
    ranked_b, meta_b = _collect_spec_candidates(1)
    P_logger.info('_run_two_spec_voucher: candidate meta spec0=%s spec1=%s', meta_a, meta_b)
    top_a_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in ranked_a[:3]]
    top_b_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in ranked_b[:3]]
    think_candidates = P__narrate_step(ctx.query, {'stage': 'candidates_scored', 'spec_0': {'bands': meta_a.get('bands', []), 'ranked_count': meta_a.get('count', 0), 'top_3': top_a_preview}, 'spec_1': {'bands': meta_b.get('bands', []), 'ranked_count': meta_b.get('count', 0), 'top_3': top_b_preview}, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Candidate pools scored. spec[0] '{products[0].get('keywords', '')}': {meta_a.get('count', 0)} candidates from bands {meta_a.get('bands', [])}; top-3 by LLM score: {top_a_preview}. spec[1] '{products[1].get('keywords', '')}': {meta_b.get('count', 0)} candidates from bands {meta_b.get('bands', [])}; top-3 by LLM score: {top_b_preview}. Now selecting the best feasible pair: first try top_A + top_B ≤ {allowed_total:.2f}; if that fails, enumerate pairs from top-5 of each list, score each pair by (sum_llm_scores, prio_spec_score, prio_rank, other_spec_score, other_rank), take the highest-ranked pair satisfying threshold={threshold:.2f} ≤ sum_price ≤ {allowed_total:.2f}.")
    P__pipe_append_step(ctx, think_candidates, [])
    if not ranked_a or not ranked_b:
        top_a_pid = str(ranked_a[0].get('product_id', '')) if ranked_a else None
        top_b_pid = str(ranked_b[0].get('product_id', '')) if ranked_b else None
        fail = P__narrate_step(ctx.query, {'status': 'failure', 'note': 'Could not gather voucher candidates for one or both specs.', 'spec_0': meta_a, 'spec_1': meta_b, 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f"Two-spec voucher pipeline: could not populate both marginal candidate lists. `_probe_edges` + dual-band `_fetch_band_hits` per spec returned empty for one side (allowed_total={allowed_total:.2f}, threshold={threshold:.2f}). Diagnostics — spec[0] top PID={top_a_pid or 'none'}; spec[1] top PID={top_b_pid or 'none'}.", force=True)
        P__pipe_append_step(ctx, fail, search_calls)
        P__pipe_finalize(ctx, [P_SENTINEL_PID], 'failure', think=fail)
        return
    top_a, top_b = (ranked_a[0], ranked_b[0])
    pa = float(top_a.get('price', 0) or 0.0)
    pb = float(top_b.get('price', 0) or 0.0)
    P_logger.info('_run_two_spec_voucher: top pair check pidA=%s pidB=%s sum=%.2f allowed_total=%.2f', str(top_a.get('product_id', '')), str(top_b.get('product_id', '')), pa + pb, allowed_total)
    if pa + pb <= allowed_total + 1e-06:
        chosen = [top_a, top_b]
        P_logger.info('_run_two_spec_voucher: accepted top pair directly')
    else:

        def _best_feasible_partner(anchor: dict, partner_rows: list[dict]) -> dict[str, Any] | None:
            ap = float(anchor.get('price', 0) or 0.0)
            for p in partner_rows:
                if ap + float(p.get('price', 0) or 0.0) <= allowed_total + 1e-06:
                    return p
            return None
        pair_rows: list[dict[str, Any]] = []
        for a in ranked_a[:5]:
            b = _best_feasible_partner(a, ranked_b)
            if b is not None:
                pair_rows.append({'a': a, 'b': b})
        for b in ranked_b[:5]:
            a = _best_feasible_partner(b, ranked_a)
            if a is not None:
                pair_rows.append({'a': a, 'b': b})
        P_logger.info('_run_two_spec_voucher: generated candidate pairs before dedup=%d', len(pair_rows))
        P_logger.info('_run_two_spec_voucher: candidate pair values before dedup=%s', [{'a_pid': str(pr['a'].get('product_id', '')).strip(), 'a_price': float(pr['a'].get('price', 0) or 0.0), 'a_score': float(pr['a'].get('_llm_relevance_score', 0.0)), 'a_rank': int(pr['a'].get('_rank', 10000)), 'b_pid': str(pr['b'].get('product_id', '')).strip(), 'b_price': float(pr['b'].get('price', 0) or 0.0), 'b_score': float(pr['b'].get('_llm_relevance_score', 0.0)), 'b_rank': int(pr['b'].get('_rank', 10000)), 'sum_price': float(pr['a'].get('price', 0) or 0.0) + float(pr['b'].get('price', 0) or 0.0), 'sum_score': float(pr['a'].get('_llm_relevance_score', 0.0)) + float(pr['b'].get('_llm_relevance_score', 0.0))} for pr in pair_rows])
        dedup: dict[tuple[str, str], dict[str, Any]] = {}
        for pr in pair_rows:
            apid = str(pr['a'].get('product_id') or '').strip()
            bpid = str(pr['b'].get('product_id') or '').strip()
            if not apid or not bpid:
                continue
            dedup[apid, bpid] = pr
        pairs = list(dedup.values())
        P_logger.info('_run_two_spec_voucher: candidate pairs after dedup=%d', len(pairs))
        P_logger.info('_run_two_spec_voucher: candidate pair values after dedup=%s', [{'a_pid': str(pr['a'].get('product_id', '')).strip(), 'a_price': float(pr['a'].get('price', 0) or 0.0), 'a_score': float(pr['a'].get('_llm_relevance_score', 0.0)), 'a_rank': int(pr['a'].get('_rank', 10000)), 'b_pid': str(pr['b'].get('product_id', '')).strip(), 'b_price': float(pr['b'].get('price', 0) or 0.0), 'b_score': float(pr['b'].get('_llm_relevance_score', 0.0)), 'b_rank': int(pr['b'].get('_rank', 10000)), 'sum_price': float(pr['a'].get('price', 0) or 0.0) + float(pr['b'].get('price', 0) or 0.0), 'sum_score': float(pr['a'].get('_llm_relevance_score', 0.0)) + float(pr['b'].get('_llm_relevance_score', 0.0))} for pr in pairs])
        if not pairs:
            top_a_pid = str(ranked_a[0].get('product_id', '')) if ranked_a else 'none'
            top_b_pid = str(ranked_b[0].get('product_id', '')) if ranked_b else 'none'
            top_a_price = float(ranked_a[0].get('price', 0) or 0.0) if ranked_a else 0.0
            top_b_price = float(ranked_b[0].get('price', 0) or 0.0) if ranked_b else 0.0
            fail = P__narrate_step(ctx.query, {'status': 'failure', 'note': 'No feasible pair found under allowed_total.', 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f'Two-spec voucher: after `_score_listings` ranking, no pair of SKUs had price_sum ≤ allowed_total={allowed_total:.2f} while staying above threshold={threshold:.2f} (pair enumeration from top-ranked rows failed). Top singletons — spec[0] PID={top_a_pid} @ {top_a_price:.2f}; spec[1] PID={top_b_pid} @ {top_b_price:.2f}.', force=True)
            P__pipe_append_step(ctx, fail, search_calls)
            P__pipe_finalize(ctx, [P_SENTINEL_PID], 'failure', think=fail)
            return
        prio_spec = min([0, 1], key=lambda i: (P__richness_rank(products[i]), i))
        other_spec = 1 - prio_spec
        P_logger.info('_run_two_spec_voucher: tie-break priority spec=%d other=%d', prio_spec, other_spec)

        def _pair_key(pr: dict[str, Any]) -> tuple[float, float, int, float, int]:
            a, b = (pr['a'], pr['b'])
            sum_sc = float(a.get('_llm_relevance_score', 0.0)) + float(b.get('_llm_relevance_score', 0.0))
            score_prio = float((a if prio_spec == 0 else b).get('_llm_relevance_score', 0.0))
            rank_prio = int((a if prio_spec == 0 else b).get('_rank', 10000))
            score_other = float((a if other_spec == 0 else b).get('_llm_relevance_score', 0.0))
            rank_other = int((a if other_spec == 0 else b).get('_rank', 10000))
            return (sum_sc, score_prio, -rank_prio, score_other, -rank_other)
        pairs.sort(key=_pair_key, reverse=True)
        P_logger.info('_run_two_spec_voucher: sorted pair values=%s', [{'a_pid': str(pr['a'].get('product_id', '')).strip(), 'b_pid': str(pr['b'].get('product_id', '')).strip(), 'sum_score': float(pr['a'].get('_llm_relevance_score', 0.0)) + float(pr['b'].get('_llm_relevance_score', 0.0)), 'prio_score': float((pr['a'] if prio_spec == 0 else pr['b']).get('_llm_relevance_score', 0.0)), 'prio_rank': int((pr['a'] if prio_spec == 0 else pr['b']).get('_rank', 10000)), 'sum_price': float(pr['a'].get('price', 0) or 0.0) + float(pr['b'].get('price', 0) or 0.0)} for pr in pairs])
        chosen = [pairs[0]['a'], pairs[0]['b']]
        P_logger.info('_run_two_spec_voucher: selected best pair pidA=%s pidB=%s', str(chosen[0].get('product_id', '')), str(chosen[1].get('product_id', '')))
    ordered_pids = [str(chosen[0].get('product_id', '')).strip(), str(chosen[1].get('product_id', '')).strip()]
    if not ordered_pids[0] or not ordered_pids[1]:
        P__pipe_finalize(ctx, [P_SENTINEL_PID], 'failure')
        return
    total_price = float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0)
    P_logger.info('_run_two_spec_voucher: final product_ids=%s total=%.2f threshold=%.2f allowed_total=%.2f', ordered_pids, total_price, threshold, allowed_total)
    done = P__narrate_step(ctx.query, {'selected_products': P__enrich_listings([{'product_id': ordered_pids[0]}, {'product_id': ordered_pids[1]}]), 'total_before_discount': round(total_price, 2), 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2), 'budget_constraint': voucher, 'spec_candidate_meta': [meta_a, meta_b], 'note': 'Two-spec voucher logic: dual 20-candidate bands/spec, scored+ranked, then top-pair fallback.'}, fallback=f'Two-spec voucher success: `_probe_edges` found min/maxi per spec, each spec used two overlapping marginal bands fused to ≤20 candidates, `_score_listings` ranked them, then I accepted the top pair if sum_price≤allowed_total or searched compatible partner SKUs among highly ranked rows. Chosen product_ids={ordered_pids}, pre-discount total={total_price:.2f} (threshold={threshold:.2f}, allowed_total={allowed_total:.2f}).')
    P__pipe_append_step(ctx, done, search_calls)
    P__pipe_finalize(ctx, ordered_pids, 'success')

def P_agent_main(problem_data: dict) -> list[dict]:
    ctx = P__PipeCtx()
    return P_run(ctx, problem_data)

def P__exec_tool(name, params):
    reg = name if name.startswith('P_') else 'P_' + name
    return {**execute_tool_call(reg, params), 'name': name}


import json
import logging
import re
import threading
import time
import types
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field, fields
from functools import wraps
from os import getenv
from typing import Any, Callable, ClassVar, NamedTuple as _NamedTuple, TypeVar
from urllib.parse import quote_plus
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call
from src.agent.proxy_client import ProxyClient
logging.basicConfig(level=logging.INFO)
S_logger = logging.getLogger(__name__)
S_ListingRow = dict[str, Any]
S_SpecEntry = dict[str, Any]

def S__yes_active_inference_provider() -> str:
    raw = (getenv('INFERENCE_PROVIDER') or 'openrouter').strip().lower()
    return raw if raw in ('chutes', 'openrouter') else 'openrouter'

def S__bibi_inference_api_key() -> str | None:
    provider = S__yes_active_inference_provider()
    shared = getenv('INFERENCE_ACCESS_TOKEN')
    if provider == 'openrouter':
        return shared or getenv('OPENROUTER_API_KEY')
    return shared or getenv('CHUTES_ACCESS_TOKEN')

@dataclass(frozen=True, slots=True)
class S_BibiModelCatalog:
    product_parse: str
    voucher_parse: str
    shop_parse: str
    product_rank: str
    final_fallback: str
    backup_llm: str
    pick_chain: tuple[str, ...]
    score_chain: tuple[str, ...]
    OR_DEEPSEEK_V32: ClassVar[str] = 'deepseek/deepseek-v3.2'
    OR_DEEPSEEK_V31: ClassVar[str] = 'deepseek/deepseek-chat-v3.1'
    OR_GEMMA: ClassVar[str] = 'google/gemma-4-31b-it'
    OR_GPT_OSS: ClassVar[str] = 'openai/gpt-oss-120b'
    CH_DEEPSEEK_V31: ClassVar[str] = 'deepseek-ai/DeepSeek-V3.1-TEE'
    CH_DEEPSEEK_V3024: ClassVar[str] = 'deepseek-ai/DeepSeek-V3-0324-TEE'
    CH_GEMMA: ClassVar[str] = 'google/gemma-4-31B-turbo-TEE'

    @classmethod
    def for_openrouter(cls) -> 'BibiModelCatalog':
        return cls(product_parse=cls.OR_DEEPSEEK_V32, voucher_parse=cls.OR_DEEPSEEK_V32, shop_parse=cls.OR_DEEPSEEK_V32, product_rank=cls.OR_DEEPSEEK_V32, final_fallback=cls.OR_GEMMA, backup_llm=cls.OR_DEEPSEEK_V31, pick_chain=(cls.OR_GPT_OSS, cls.OR_DEEPSEEK_V32, cls.OR_DEEPSEEK_V31), score_chain=(cls.OR_GPT_OSS, cls.OR_DEEPSEEK_V32, cls.OR_GEMMA))

    @classmethod
    def for_chutes(cls) -> 'BibiModelCatalog':
        return cls(product_parse=cls.CH_DEEPSEEK_V31, voucher_parse=cls.CH_DEEPSEEK_V31, shop_parse=cls.CH_DEEPSEEK_V31, product_rank=cls.CH_DEEPSEEK_V3024, final_fallback=cls.CH_GEMMA, backup_llm=cls.CH_DEEPSEEK_V31, pick_chain=(cls.CH_GEMMA, cls.CH_DEEPSEEK_V31, cls.CH_DEEPSEEK_V3024), score_chain=(cls.CH_DEEPSEEK_V31, cls.CH_DEEPSEEK_V3024, cls.CH_GEMMA))

    @classmethod
    def for_provider(cls, provider: str) -> 'BibiModelCatalog':
        return cls.for_chutes() if provider == 'chutes' else cls.for_openrouter()

    def as_registry(self) -> dict[str, Any]:
        return {'PRODUCT_PARSE_': self.product_parse, 'VOUCHER_PARSE_': self.voucher_parse, 'SHOP_PARSE_': self.shop_parse, 'PRODUCT_RANK_': self.product_rank, 'FINAL_FALLBAC_': self.final_fallback, 'BACKUP_LLM_': self.backup_llm, 'PICK_CHAIN': list(self.pick_chain), 'SCORE_CHAIN': list(self.score_chain)}

def S__bibi_current_catalog() -> 'BibiModelCatalog':
    return S_BibiModelCatalog.for_provider(S__yes_active_inference_provider())

class S_PrismModelLattice:
    __slots__ = ('_catalog',)

    def __init__(self, catalog: S_BibiModelCatalog) -> None:
        self._catalog = catalog

    @classmethod
    def for_vendor(cls, vendor: str) -> 'PrismModelLattice':
        return cls(S_BibiModelCatalog.for_provider(vendor))

    @classmethod
    def active(cls) -> 'PrismModelLattice':
        return cls.for_vendor(S__yes_active_inference_provider())

    def resolve(self, handle: str) -> str:
        return self._catalog.as_registry()[handle]

    def registry(self) -> dict[str, Any]:
        return self._catalog.as_registry()

    @property
    def catalog(self) -> S_BibiModelCatalog:
        return self._catalog

    def describe(self) -> dict[str, Any]:
        return {'provider': S__yes_active_inference_provider(), 'product_parse': self._catalog.product_parse, 'pick_chain_len': len(self._catalog.pick_chain), 'score_chain_len': len(self._catalog.score_chain), 'bearer_present': bool(S__bibi_inference_api_key())}

    @staticmethod
    def registered_vendors() -> frozenset[str]:
        return frozenset({'openrouter', 'chutes'})

@dataclass(frozen=True, slots=True)
class S_PrismInferenceProfileSnapshot:
    provider: str
    lattice: S_PrismModelLattice
    bearer_present: bool

    @classmethod
    def capture(cls) -> 'PrismInferenceProfileSnapshot':
        lattice = S_PrismModelLattice.active()
        return cls(provider=S__yes_active_inference_provider(), lattice=lattice, bearer_present=bool(S__bibi_inference_api_key()))

    def describe(self) -> dict[str, Any]:
        return self.lattice.describe()

class S_PrismChatRelay:
    __slots__ = ('_profile', '_min_gap', '_last_model_call', '_transport')

    def __init__(self, profile: S_PrismInferenceProfileSnapshot | None=None, *, min_gap: float=0.35, transport: Any=None) -> None:
        self._profile = profile or S_PrismInferenceProfileSnapshot.capture()
        self._min_gap = max(0.0, float(min_gap))
        self._last_model_call: dict[str, float] = {}
        self._transport = transport if transport is not None else S__llm_transport

    def _throttle(self, model: str) -> None:
        if self._min_gap <= 0.0:
            return
        now = time.monotonic()
        last = self._last_model_call.get(model, 0.0)
        wait = last + self._min_gap - now
        if wait > 0.0:
            time.sleep(wait)
        self._last_model_call[model] = time.monotonic()

    def complete(self, *, model: str, system: str, user: str, temperature: float=0.0) -> dict | None:
        self._throttle(model)
        try:
            return self._transport.post('/inference/chat/completions', json_data={'model': model, 'temperature': temperature, 'stream': False, 'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}]})
        except Exception:
            S_logger.warning('PrismChatRelay failed model=%s provider=%s', model, self._profile.provider, exc_info=True)
            return None
S_BibiInferenceMatrix = type('BibiInferenceMatrix', (), {'active_vendor_slug': staticmethod(lambda: S__yes_active_inference_provider()), 'bearer_token': staticmethod(S__bibi_inference_api_key), 'resolve_model_handle': staticmethod(lambda handle: S_PrismModelLattice.active().resolve(handle)), 'registered_slugs': staticmethod(S_PrismModelLattice.registered_vendors), 'describe_active': staticmethod(lambda: S_PrismModelLattice.active().describe())})
S__BIBI_F = TypeVar('_BIBI_F', bound=Callable[..., Any])

@dataclass(frozen=True, slots=True)
class S_LotusIngressProbe:
    query_chars: int
    query_tokens: int
    wall_hint_ms: float

class S_LotusTelemetryLattice:
    __slots__ = ()

    @staticmethod
    def probe_payload(problem_data: dict) -> S_LotusIngressProbe:
        raw = str((problem_data or {}).get('query') or '')
        stripped = raw.strip()
        tokens = [t for t in re.findall('\\b\\w+\\b', stripped.lower()) if len(t) > 1]
        return S_LotusIngressProbe(query_chars=len(raw), query_tokens=len(tokens), wall_hint_ms=round(time.monotonic() * 1000.0, 3))

    @staticmethod
    def relay_stage(stage_id: str, detail: str='') -> None:
        if detail:
            S_logger.debug('stage=%s %s', stage_id, detail)
        else:
            S_logger.debug('stage=%s', stage_id)

    @staticmethod
    def assert_payload_shape(problem_data: dict, required: tuple[str, ...]=('query',)) -> bool:
        ok = isinstance(problem_data, dict) and all((k in problem_data for k in required))
        if __debug__ and (not ok):
            S_logger.debug('payload_shape_watch missing=%s', [k for k in required if k not in (problem_data or {})])
        return ok

def S__lotus_stage_instrument(stage_id: str) -> Callable[[S__BIBI_F], S__BIBI_F]:

    def _wrap(fn: S__BIBI_F) -> S__BIBI_F:

        @wraps(fn)
        def _inner(*args: Any, **kwargs: Any) -> Any:
            S_LotusTelemetryLattice.relay_stage(f'{stage_id}.enter')
            try:
                return fn(*args, **kwargs)
            finally:
                S_LotusTelemetryLattice.relay_stage(f'{stage_id}.exit')
        return _inner
    return _wrap

def S__lookup_model(key: str) -> str:
    return S_BibiInferenceMatrix.resolve_model_handle(key)
S__OPENROUTER_MODELS: dict[str, Any] = S_BibiModelCatalog.for_openrouter().as_registry()
S__RX_MULTI_SPLIT = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
S__RX_BUDGET_ANCHOR = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)

class S_HelixLexiconRegistry:
    __slots__ = ()
    _RANK_TERMS: ClassVar[tuple[str, ...]] = ('the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'in', 'is', 'it', 'am', 'im', 'both', 'these', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'item', 'items', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age')
    _PARSE_TERMS: ClassVar[tuple[str, ...]] = ('the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits')

    @classmethod
    def rank_stopwords(cls) -> frozenset[str]:
        return frozenset((w for w in cls._RANK_TERMS))

    @classmethod
    def parse_stopwords(cls) -> set[str]:
        return {w for w in cls._PARSE_TERMS}
S_RANK_STOPWORDS: frozenset[str] = S_HelixLexiconRegistry.rank_stopwords()
S_PARSE_STOPWORDS: set[str] = S_HelixLexiconRegistry.parse_stopwords()

@dataclass(frozen=True, slots=True)
class S_HelixRuntimeManifest:
    session_timeout_sec: float = 250.0
    sentinel_pid: str = '0'
    default_query: str = 'product'
    search_api_path: str = '/search/find_product'
    max_rpm: int = 90
    rate_window_secs: float = 60.0
    min_call_interval_secs: float = 0.7
    api_gap_secs: float = 0.5
    api_max_retries: int = 3
    api_backoff_secs: float = 1.0
    llm_retry_max: int = 1
    result_trim_max: int = 10
    fast_accept_score: float = 8.0
    low_judge_score: float = 6.0
    product_probe_elapsed_max: float = 220.0
    product_finalise_elapsed_max: float = 250.0
    pool_limit: int = 10
    price_divisor: int = 100000
    shop_score_min: float = 6.0
    shop_top_n: int = 7
    anchor_shop_limit: int = 12
    anchor_timeout_sec: float = 10.0
    two_spec_top_shops: int = 6
    two_spec_bidir_pool_cap: int = 60
    two_spec_collect_cap: int = 20
    two_spec_score_floor: float = 5.0
    three_spec_top_shops: int = 3
    three_spec_pool_cap: int = 60
    three_spec_per_shop_limit: int = 10
    three_spec_collect_cap: int = 20
    rank_skip_shop_id: int = 1
    rank_skip_no_other_spec_hit: int = 2
    rank_skip_anchor_price: int = 3
    rank_skip_voucher_band: int = 4
    rank_skip_voucher_price_hit: int = 5
    voucher_score_floor: float = 5.0
    min_swap_delta: float = 1.0
    budget_swap_limit: int = 64
    product_task_shortlist: int = 10
    product_batch_score_cap: int = 15
    product_enable_self_consistency: bool = True
    product_self_consistency_gap: float = 1.5

    @classmethod
    def default(cls) -> 'HelixRuntimeManifest':
        return cls()

    def validate(self) -> bool:
        checks = (self.session_timeout_sec > 0.0, self.max_rpm > 0, self.pool_limit > 0, self.shop_score_min >= 0.0)
        return all(checks)

class S_HelixConstantBridge:
    __slots__ = ('_manifest',)

    def __init__(self, manifest: S_HelixRuntimeManifest) -> None:
        self._manifest = manifest

    @classmethod
    def from_manifest(cls, manifest: S_HelixRuntimeManifest | None=None) -> 'HelixConstantBridge':
        return cls(manifest or S_HelixRuntimeManifest.default())

    def publish(self, target: dict[str, Any]) -> None:
        m = self._manifest
        target.update({'SESSION_TIMEOUT_SEC': m.session_timeout_sec, 'SENTINEL_PID': m.sentinel_pid, 'DEFAULT_QUERY': m.default_query, 'SEARCH_API_PATH': m.search_api_path, 'MAX_RPM': m.max_rpm, 'RATE_WINDOW_SECS': m.rate_window_secs, 'MIN_CALL_INTERVAL_SECS': m.min_call_interval_secs, 'API_GAP_SECS': m.api_gap_secs, 'API_MAX_RETRIES': m.api_max_retries, 'API_BACKOFF_SECS': m.api_backoff_secs, 'LLM_RETRY_MAX': m.llm_retry_max, 'RESULT_TRIM_MAX': m.result_trim_max, 'FAST_ACCEPT_SCORE': m.fast_accept_score, 'LOW_JUDGE_SCORE': m.low_judge_score, 'PRODUCT_PROBE_ELAPSED_MAX': m.product_probe_elapsed_max, 'PRODUCT_FINALISE_ELAPSED_MAX': m.product_finalise_elapsed_max, 'POOL_LIMIT': m.pool_limit, 'PRICE_DIVISOR': m.price_divisor, 'SHOP_SCORE_MIN': m.shop_score_min, 'SHOP_TOP_N': m.shop_top_n, 'ANCHOR_SHOP_LIMIT': m.anchor_shop_limit, 'ANCHOR_TIMEOUT_SEC': m.anchor_timeout_sec, 'TWO_SPEC_TOP_SHOPS': m.two_spec_top_shops, 'TWO_SPEC_BIDIR_POOL_CAP': m.two_spec_bidir_pool_cap, 'TWO_SPEC_COLLECT_CAP': m.two_spec_collect_cap, 'TWO_SPEC_SCORE_FLOOR': m.two_spec_score_floor, 'THREE_SPEC_TOP_SHOPS': m.three_spec_top_shops, 'THREE_SPEC_POOL_CAP': m.three_spec_pool_cap, 'THREE_SPEC_PER_SHOP_LIMIT': m.three_spec_per_shop_limit, 'THREE_SPEC_COLLECT_CAP': m.three_spec_collect_cap, 'RANK_SKIP_SHOP_ID': m.rank_skip_shop_id, 'RANK_SKIP_NO_OTHER_SPEC_HIT': m.rank_skip_no_other_spec_hit, 'RANK_SKIP_ANCHOR_PRICE': m.rank_skip_anchor_price, 'RANK_SKIP_VOUCHER_BAND': m.rank_skip_voucher_band, 'RANK_SKIP_VOUCHER_PRICE_HIT': m.rank_skip_voucher_price_hit, 'VOUCHER_SCORE_FLOOR': m.voucher_score_floor, 'MIN_SWAP_DELTA': m.min_swap_delta, 'BUDGET_SWAP_LIMIT': m.budget_swap_limit, 'PRODUCT_TASK_SHORTLIST': m.product_task_shortlist, 'PRODUCT_BATCH_SCORE_CAP': m.product_batch_score_cap, 'PRODUCT_ENABLE_SELF_CONSISTENCY': m.product_enable_self_consistency, 'PRODUCT_SELF_CONSISTENCY_GAP': m.product_self_consistency_gap})
S__HELIX_MANIFEST = S_HelixRuntimeManifest.default()
S__HELIX_BRIDGE = S_HelixConstantBridge.from_manifest(S__HELIX_MANIFEST)
S__CFG = types.SimpleNamespace(**{f.name: getattr(S__HELIX_MANIFEST, f.name) for f in fields(S__HELIX_MANIFEST)})
S_SESSION_TIMEOUT_SEC = S__CFG.session_timeout_sec
S_SENTINEL_PID = S__CFG.sentinel_pid
S_DEFAULT_QUERY = S__CFG.default_query
S_SEARCH_API_PATH = S__CFG.search_api_path
S_MAX_RPM = S__CFG.max_rpm
S_RATE_WINDOW_SECS = S__CFG.rate_window_secs
S_MIN_CALL_INTERVAL_SECS = S__CFG.min_call_interval_secs
S_API_GAP_SECS = S__CFG.api_gap_secs
S_API_MAX_RETRIES = S__CFG.api_max_retries
S_API_BACKOFF_SECS = S__CFG.api_backoff_secs
S_LLM_RETRY_MAX = S__CFG.llm_retry_max
S_RESULT_TRIM_MAX = S__CFG.result_trim_max
S_FAST_ACCEPT_SCORE = S__CFG.fast_accept_score
S_LOW_JUDGE_SCORE = S__CFG.low_judge_score
S_PRODUCT_PROBE_ELAPSED_MAX = S__CFG.product_probe_elapsed_max
S_PRODUCT_FINALISE_ELAPSED_MAX = S__CFG.product_finalise_elapsed_max
S_POOL_LIMIT = S__CFG.pool_limit
S_PRICE_DIVISOR = S__CFG.price_divisor
S_SHOP_SCORE_MIN = S__CFG.shop_score_min
S_SHOP_TOP_N = S__CFG.shop_top_n
S_ANCHOR_SHOP_LIMIT = S__CFG.anchor_shop_limit
S_ANCHOR_TIMEOUT_SEC = S__CFG.anchor_timeout_sec
S_TWO_SPEC_TOP_SHOPS = S__CFG.two_spec_top_shops
S_TWO_SPEC_BIDIR_POOL_CAP = S__CFG.two_spec_bidir_pool_cap
S_TWO_SPEC_COLLECT_CAP = S__CFG.two_spec_collect_cap
S_TWO_SPEC_SCORE_FLOOR = S__CFG.two_spec_score_floor
S_THREE_SPEC_TOP_SHOPS = S__CFG.three_spec_top_shops
S_THREE_SPEC_POOL_CAP = S__CFG.three_spec_pool_cap
S_THREE_SPEC_PER_SHOP_LIMIT = S__CFG.three_spec_per_shop_limit
S_THREE_SPEC_COLLECT_CAP = S__CFG.three_spec_collect_cap
S_SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS: frozenset[int] = frozenset()
S_RANK_SKIP_SHOP_ID = S__CFG.rank_skip_shop_id
S_RANK_SKIP_NO_OTHER_SPEC_HIT = S__CFG.rank_skip_no_other_spec_hit
S_RANK_SKIP_ANCHOR_PRICE = S__CFG.rank_skip_anchor_price
S_RANK_SKIP_VOUCHER_BAND = S__CFG.rank_skip_voucher_band
S_RANK_SKIP_VOUCHER_PRICE_HIT = S__CFG.rank_skip_voucher_price_hit
S_VOUCHER_SCORE_FLOOR = S__CFG.voucher_score_floor
S_MIN_SWAP_DELTA = S__CFG.min_swap_delta
S_BUDGET_SWAP_LIMIT = S__CFG.budget_swap_limit
S_PRODUCT_TASK_SHORTLIST = S__CFG.product_task_shortlist
S_PRODUCT_BATCH_SCORE_CAP = S__CFG.product_batch_score_cap
S_PRODUCT_ENABLE_SELF_CONSISTENCY = S__CFG.product_enable_self_consistency
S_PRODUCT_SELF_CONSISTENCY_GAP = S__CFG.product_self_consistency_gap
S_ONLY_TYPE_NOTE: str = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
S__PROMPT_PREAMBLE = 'Input format: a JSON object with:\n  * "query" ? the raw user request (always present).\n  * "regex_hints" (optional) ? deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) ? catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals ? your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
S__RULES_FOR_COMMON = 'Rules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * **Use-case / audience / setting (required):** When the query states who or what a product is for—e.g. "for students", "office use", "suitable for", "ideal for kids", "school", "travel", "outdoor"—you **must** put every distinct use-case noun or setting token into `keywords` in left-to-right order. Strip only glue words (`suitable`, `ideal`, `perfect`, `for`, `use`); **never** omit the audience/setting words (`students`, `office`, `kids`, `hiking`, etc.). Example: `suitable for students and office use` → keywords must include `students` and `office`. Do not drop stated use-case tokens to save words; if near the 8-word cap, drop generic filler before dropping any use-case token.\n  * Exclude any service/shipping wording.\n  * Whenever the user gives a number with a physical or commerce unit(e.g. measured quantities and units), **extract it into `keyword`** and normalize to **digits first, unit letters immediately after with no space** (ASCII digits + Latin unit suffix in one token). Cover length, width, height, depth, diameter, screen/TV diagonal, area/volume, weight, capacity, electrical draw (W, V, A, mAh), data size (`128GB`), thread/pitch where numeric, **pack or piece counts** (`6pcs`, `12pk`, `3pack`), multi-axis sizes on one shared unit when natural (`200x300mm`, `10x20cm`). Examples: `2m`, `1.5cm`, `55inch`, `500ml`, `65W`, `19V`, `6pcs`. Never split into a number token plus a spelled-out unit word (`5 meter` → `5m`; `3 pieces` → `3pcs`). Ranges: prefer one compact token when one unit applies (`10-20cm`). Preserve meaningful token order for the rest of the line.\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n  * When the user quotes a word or phrase (single-quoted or double-quoted), keep that quoted combination verbatim in keywords—including the quote marks and every word inside—in the same left-to-right position as the raw query. Do not strip quotes, split the phrase, or drop inner words. Example: `shoes \'as show\' nike` -> `shoes \'as show\' nike`.\n\nRules for price_range (digit side of the hyphen is mandatory — never invert):\n  * Bounded ("from 1889 to 3315 PHP", "between 500 and 1200"): "lo-hi" e.g. "1889-3315".\n  * Minimum only ("above 1513", "over 1383", "greater than 500", "at least 500"): "lo-" with the number BEFORE the hyphen e.g. "1513-" — NEVER "-1513".\n  * Maximum only ("below 1200", "under 500", "at most 800"): "-hi" with the number AFTER the hyphen e.g. "-1200" — NEVER "1200-".\n  * null when no numeric price bound appears in that product\'s slice.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns). Append `only` to the keyword if it is true (e.g. `yoga mat` -> `yoga mat only`, `USB hub` -> `USB hub only`).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\n'
S__RULES_FOR_ORDER = 'Rules for order:\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking — do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\n'
S_PROMPT_PARSE_PRODUCT = S__PROMPT_PREAMBLE + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n}\n\n' + S__RULES_FOR_COMMON + 'Rules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
S_PROMPT_PARSE_SHOP = S__PROMPT_PREAMBLE + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\n' + S__RULES_FOR_COMMON + S__RULES_FOR_ORDER + 'Emit JSON only.'
S_PROMPT_PARSE_VOUCHER = S__PROMPT_PREAMBLE + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": true | false\n}\n\n' + S__RULES_FOR_COMMON + S__RULES_FOR_ORDER + 'Rules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
S_PROMPT_BATCH_SCORER = 'You are scoring product candidates for a shopping benchmark.\n\nScore EVERY candidate against the user request. Return a score for ALL of them.\n\nPriorities:\n1. Prefer explicit structured evidence in attributes and sku_options. In the user_content.request, "any" means "all."\n2. Compatibility/model, material, function, theme, brand, quantity/units, weight/volume, dimensions, packaging/logistics, sharp, fit, style, length, use, service, and price constraints all matter.\n3. Do not prefer a candidate just because its title is broader, more generic, or contains more common keywords.\n4. Treat semantically equivalent value strings as the same match even if formatting differs slightly.\n5. if "only_product_type" is true, account for the product_type + "only" option in the sku_option and attributes but not in title.\n    Minor wording, spacing, punctuation, tokenization, or formatting differences should not change the decision by themselves.\n6. Do not over-weight one appealing field when both candidates already satisfy it.\n   If multiple candidates match the same color/model/service, prefer the candidate whose title + attributes + sku_options are more consistently aligned overall.\n7. Prefer stronger overall agreement across independent constraints over a single more literal-looking phrase.\n- score: integer from 0 (no match) to 10 (perfect match) per candidate.\n\nReturn JSON array only, one object per candidate in the same order received:\n[{"product_id":"...","score":8},{"product_id":"...","score":3},...]'
S_PROMPT_ITEM_JUDGE = 'You are choosing the best final product candidate for a shopping benchmark.\n\nPick the ONE candidate that most exactly satisfies the user request.\n\nPriorities:\n1. Prefer explicit structured evidence in attributes and sku_options. In the user_content.request (it is the requirement query), “any” does not refer to special terms or items; it means the same as “all.”\n2. Compatibility/model, material, function, theme, brand,  quantity/units, weight/volume, dimensions, packaging/logistics, product/misc, sharp, fit, style, length, use, service, and price constraints all matter.\n3. Do not prefer a candidate just because its title is broader, more generic, or contains more common keywords.\n4. If one candidate better matches the requested attributes, choose it even if another candidate has the same heuristic score.\n5. Treat semantically equivalent value strings as the same match even if formatting differs slightly.\n   Minor wording, spacing, punctuation, tokenization, or formatting differences should not change the decision by themselves.\n6. Do not over-weight one appealing field when both candidates already satisfy it.\n   If multiple candidates match the same color/model/service, prefer the candidate whose title + attributes + sku_options are more consistently aligned overall.\n7. Prefer stronger overall agreement across independent constraints over a single more literal-looking phrase.\n8. Prefer cheaper product.\n9. if "only_product_type" is true, Must account for the product_type + "only" option in the sku_option and attributes but not in title.\n\n- relevance_score: integer from 0 (no match) to 10 (perfect match) reflecting how well the best candidate satisfies the request.\n\nReturn JSON only:\n{"best_product_id":"...","reason":"short reason","relevance_score":8}'
S_PRODUCT_PARSE_ = S__lookup_model('PRODUCT_PARSE_')
S_VOUCHER_PARSE_ = S__lookup_model('VOUCHER_PARSE_')
S_PRODUCT_RANK_ = S__lookup_model('PRODUCT_RANK_')
S_FINAL_FALLBAC_ = S__lookup_model('FINAL_FALLBAC_')
S_BACKUP_LLM_ = S__lookup_model('BACKUP_LLM_')
S_SHOP_PARSE_ = S__lookup_model('SHOP_PARSE_')

class S_PrismAuditTape:
    _KEPT_FIELDS: ClassVar[tuple[str, ...]] = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
    __slots__ = ('_tls',)

    def __init__(self) -> None:
        self._tls = threading.local()

    def _buffer(self) -> list[dict]:
        buf = getattr(self._tls, 'events', None)
        if isinstance(buf, list):
            return buf
        fresh: list[dict] = []
        self._tls.events = fresh
        return fresh

    @staticmethod
    def _usage_of(response: Any) -> tuple[int | None, dict | None]:
        if not isinstance(response, dict):
            return (None, None)
        blk = response.get('usage')
        if not isinstance(blk, dict):
            return (None, None)
        return (blk.get('completion_tokens'), blk)

    @staticmethod
    def _pids_of(path: str, response: Any) -> list[str]:
        if S_SEARCH_API_PATH not in path or not isinstance(response, list):
            return []
        return [str(r['product_id']) for r in response if isinstance(r, dict) and r.get('product_id')]

    def reset(self) -> None:
        self._tls.events = []

    def append(self, kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        tokens, usage_blk = self._usage_of(response)
        ts = time.time()
        ev: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
        if isinstance(params, dict) and params:
            ev['params'] = {k: v for k, v in params.items() if v is not None}
        if isinstance(json_data, dict) and json_data.get('model'):
            ev['json_data'] = {'model': json_data['model']}
        if usage_blk is not None:
            ev['response'] = {'usage': usage_blk}
        pids = self._pids_of(path, response)
        if pids:
            ev['result_product_ids'] = pids
        self._buffer().append(ev)

    def record_kind(self, kind: str, method: str, path: str, elapsed_ms: float, response: Any, **kw: Any) -> None:
        self.append(kind, method, path, elapsed_ms, response, params=kw.get('params'), json_data=kw.get('json_data'))

    def flush_to_steps(self, steps: list[dict]) -> None:
        if not steps:
            return
        trace = [{k: ev[k] for k in self._KEPT_FIELDS if k in ev} for ev in self._buffer() if any((k in ev for k in self._KEPT_FIELDS))]
        if not trace:
            return
        info = steps[0].get('extra_info')
        if not isinstance(info, dict):
            info = {}
            steps[0]['extra_info'] = info
        info['proxy_calls'] = trace

    def snapshot_events(self) -> list[dict]:
        return list(self._buffer())
S__PRISM_AUDIT_TAPE = S_PrismAuditTape()

def S__prism_acl_record(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
    S__PRISM_AUDIT_TAPE.append(kind, method, path, elapsed_ms, response, params=params, json_data=json_data)

class S__EventStore:
    _KEPT_FIELDS = S_PrismAuditTape._KEPT_FIELDS

    @classmethod
    def _slot(cls) -> list[dict]:
        return S__PRISM_AUDIT_TAPE._buffer()

    @staticmethod
    def _usage_of(response: Any) -> tuple[int | None, dict | None]:
        return S_PrismAuditTape._usage_of(response)

    @staticmethod
    def _pids_of(path: str, response: Any) -> list[str]:
        return S_PrismAuditTape._pids_of(path, response)

    @classmethod
    def reset(cls) -> None:
        S__PRISM_AUDIT_TAPE.reset()

    @classmethod
    def record(cls, kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        S__prism_acl_record(kind, method, path, elapsed_ms, response, params=params, json_data=json_data)

    @classmethod
    def attach_to_steps(cls, steps: list[dict]) -> None:
        S__PRISM_AUDIT_TAPE.flush_to_steps(steps)

class S_PrismThrottleCoordinator:
    __slots__ = ('_max_rpm', '_window', '_min_gap', '_hist', '_lock')

    def __init__(self, max_rpm: int, window: float, min_gap: float) -> None:
        self._max_rpm = max_rpm
        self._window = window
        self._min_gap = min_gap
        self._hist: list[float] = []
        self._lock = threading.Lock()

    def _needed_wait(self, now: float) -> float:
        cutoff = now - self._window
        while self._hist and self._hist[0] <= cutoff:
            self._hist.pop(0)
        wait = 0.0
        if self._hist:
            since_last = now - self._hist[-1]
            if since_last < self._min_gap:
                wait = self._min_gap - since_last
        if len(self._hist) >= self._max_rpm:
            wait = max(wait, self._window - (now - self._hist[0]))
        return wait

    def snapshot_load(self) -> dict[str, Any]:
        return {'pending': len(self._hist), 'max_rpm': self._max_rpm, 'window_secs': self._window}

    def acquire(self) -> None:
        while True:
            with self._lock:
                ts = time.monotonic()
                needed = self._needed_wait(ts)
                if needed <= 0:
                    self._hist.append(ts)
                    return
            time.sleep(needed)
S__PRISM_THROTTLE = S_PrismThrottleCoordinator(S_MAX_RPM, S_RATE_WINDOW_SECS, S_MIN_CALL_INTERVAL_SECS)
S__rpm_acquire = S__PRISM_THROTTLE.acquire

class S_PrismTransportEnvelope:
    __slots__ = ('_upstream', '_label', '_recorder')

    def __init__(self, upstream: ProxyClient, label: str, recorder: Callable[..., None] | None=None) -> None:
        self._upstream = upstream
        self._label = label
        self._recorder = recorder or S__prism_acl_record

    def _dispatch(self, method: str, path: str, *, params=None, json_data=None, **kw: Any) -> Any:
        handlers = {'POST': lambda: self._upstream.post(path, json_data=json_data, **kw), 'GET': lambda: self._upstream.get(path, params=params, **kw)}
        t_start = time.time()
        result = None
        try:
            result = handlers[method]()
            return result
        finally:
            self._recorder(self._label, method, path, (time.time() - t_start) * 1000, result, params=params, json_data=json_data)

    def wrap(self) -> Any:
        envelope = self

        class _Proxy:

            def post(self, path: str, json_data=None, **kw):
                return envelope._dispatch('POST', path, json_data=json_data, **kw)

            def get(self, path: str, params=None, **kw):
                return envelope._dispatch('GET', path, params=params, **kw)

            def __getattr__(self, name: str):
                return getattr(envelope._upstream, name)
        return _Proxy()

def S__wrap_traced_client(upstream: ProxyClient, label: str):
    return S_PrismTransportEnvelope(upstream, label).wrap()
S__llm_transport = S__wrap_traced_client(ProxyClient(timeout=60, max_retries=5, api_key=S__bibi_inference_api_key()), 'inference')
S__search_transport = S__wrap_traced_client(ProxyClient(timeout=30, max_retries=3), 'search')

@dataclass(frozen=True, slots=True)
class S_BibiOpenRouterProfile:
    provider: str
    catalog: S_BibiModelCatalog
    bearer_present: bool

    @classmethod
    def capture(cls) -> 'BibiOpenRouterProfile':
        snap = S_PrismInferenceProfileSnapshot.capture()
        return cls(provider=snap.provider, catalog=snap.lattice.catalog, bearer_present=snap.bearer_present)

    def describe(self) -> dict[str, Any]:
        return S_BibiInferenceMatrix.describe_active()

class S_BibiInferenceSession:
    __slots__ = ('_relay', '_profile')

    def __init__(self, profile: S_BibiOpenRouterProfile | None=None, *, min_gap: float=0.35) -> None:
        self._profile = profile or S_BibiOpenRouterProfile.capture()
        prism_snap = S_PrismInferenceProfileSnapshot(provider=self._profile.provider, lattice=S_PrismModelLattice(self._profile.catalog), bearer_present=self._profile.bearer_present)
        self._relay = S_PrismChatRelay(profile=prism_snap, min_gap=min_gap)

    def chat_completion(self, *, model: str, system: str, user: str, temperature: float=0.0) -> dict | None:
        return self._relay.complete(model=model, system=system, user=user, temperature=temperature)

class S_BibiToolGateway:
    __slots__ = ()

    @staticmethod
    def invoke(tool_name: str, params: dict) -> dict:
        return S__AgentCore._call_api(tool_name, params)

class S_BibiSearchTransport:
    __slots__ = ()

    @staticmethod
    def fetch(path: str, params: dict | None=None) -> Any:
        return S__AgentCore._rate_limited_search_get(path, params)

class S_BibiCatalogProbe:
    __slots__ = ()

    @staticmethod
    def build_params(*, q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
        payload: dict[str, Any] = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
        if payload.get('sort') == 'default':
            payload.pop('sort')
        norm_svc = S__AgentCore._normalise_service(payload.get('service'))
        if norm_svc is not None:
            payload['service'] = norm_svc
        elif 'service' in payload:
            payload.pop('service')
        return payload

    @staticmethod
    def execute(params: dict[str, Any]) -> list[dict]:
        primary = S__AgentCore._rate_limited_search_get('/search/find_product', params) or []
        if not primary and params.get('service'):
            retry = dict(params)
            retry.pop('service', None)
            return S__AgentCore._rate_limited_search_get('/search/find_product', retry) or []
        return primary

class S_BibiListingSanitizer:
    __slots__ = ()

    @staticmethod
    def scrub_search_bundle(parsed: dict) -> dict:
        return S__AgentCore._clean_search_params(parsed)

    @staticmethod
    def scrub_shop_bundle(parsed: dict) -> dict:
        return S__AgentCore._clean_shop_keywords(parsed)
S__BIBI_LISTING_SANITIZER = S_BibiListingSanitizer()
S__pipeline_start: float = 0.0
S__detail_cache: dict[str, dict] = {}
S__last_tool_call_ts: float = 0.0
S__BIBI_CATALOG_PROBE = S_BibiCatalogProbe()

@dataclass
class S_HelixCandidateAccumulator:
    rows: list[dict] = field(default_factory=list)
    seen_ids: set[str] = field(default_factory=set)

    def ingest_api_payload(self, payload: dict | None) -> int:
        added = 0
        for prod in (payload or {}).get('result') or []:
            pid = str(prod.get('product_id', ''))
            if pid and pid not in self.seen_ids:
                self.seen_ids.add(pid)
                self.rows.append(prod)
                added += 1
        return added

    def ingest_rows(self, rows: list[dict]) -> int:
        added = 0
        for prod in rows:
            pid = str(prod.get('product_id', ''))
            if pid and pid not in self.seen_ids:
                self.seen_ids.add(pid)
                self.rows.append(prod)
                added += 1
        return added

    def top_n(self, n: int) -> list[dict]:
        return self.rows[:max(0, n)]

    def as_legacy(self) -> tuple[list[dict], set[str]]:
        return (self.rows, self.seen_ids)

class S_HelixListingVault:
    __slots__ = ()

    @staticmethod
    def absorb_hit(result: dict, unique: list[dict], seen: set[str]) -> None:
        acc = S_HelixCandidateAccumulator(rows=unique, seen_ids=seen)
        acc.ingest_api_payload(result)

    @staticmethod
    def absorb_into(accumulator: S_HelixCandidateAccumulator, result: dict) -> int:
        return accumulator.ingest_api_payload(result)

    @staticmethod
    def unique_nonempty_ids(ids: list) -> list[str]:
        return [val for val in dict.fromkeys((str(raw).strip() for raw in ids if str(raw).strip()))]

    @staticmethod
    def join_ids(ids: list, expected_order: list | None=None) -> str:
        deduped = S_HelixListingVault.unique_nonempty_ids(ids)
        if expected_order:
            order_index = {eid: i for i, eid in enumerate(expected_order)}
            fallback = len(expected_order)
            deduped = sorted(deduped, key=lambda eid: order_index.get(eid, fallback))
        return ','.join(deduped) if deduped else S_SENTINEL_PID

    @staticmethod
    def deduplicate(products: list) -> list:
        visited: set[str] = set()
        return [entry for entry in products if (pid := str(entry.get('product_id', ''))) and pid not in visited and (not visited.add(pid))]

    @staticmethod
    def clean_keywords(text: str | None) -> str:
        if not text:
            return S_DEFAULT_QUERY
        filtered = [tok for tok in text.lower().split() if tok not in S_RANK_STOPWORDS]
        unique = list(dict.fromkeys(filtered))
        return ' '.join(unique) if unique else S_DEFAULT_QUERY

    @staticmethod
    def clean_search_params(params: dict) -> dict:
        result = dict(params)
        raw = result.get('products') or []
        cleaned = [{**p, **{field: S_HelixListingVault.clean_keywords(p[field]) for field in ('keywords', 'q') if field in p}} for p in raw if isinstance(p, dict)]
        if cleaned:
            result['products'] = cleaned
        return result

class S_HelixVoucherLedger:
    __slots__ = ()

    @staticmethod
    def compute_cart(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
        try:
            prices = [float(x.strip()) for x in str(product_prices).split(',')]
        except ValueError:
            return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
        total = sum(prices)
        discount = 0.0
        applied = False
        if total >= threshold:
            applied = True
            match voucher_type:
                case 'fixed':
                    discount = discount_value
                case 'percentage':
                    discount = total * (discount_value / 100.0)
                    if cap > 0:
                        discount = min(discount, cap)
                case _:
                    discount = 0.0
        final = total - discount
        return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(final, 2), 'within_budget': final <= budget, 'voucher_applied': applied, 'budget': budget}

    @staticmethod
    def normalize_block(raw: dict | None) -> dict:
        return S__AgentCore._norm_voucher(raw)

class S_AxiomDialogueEmitter:
    __slots__ = ()

    @staticmethod
    def append_step(ctx: '_PipeCtx', think: str, tool_results: list, response: str='') -> None:
        S__AgentCore._pipe_append_step(ctx, think, tool_results, response)

    @staticmethod
    def finalize(ctx: '_PipeCtx', product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
        S__AgentCore._pipe_finalize(ctx, product_ids, status, think=think, llm_reason=llm_reason)

    @staticmethod
    def narrate(query: str, ctx_payload: dict, *, fallback: str='', force: bool=False) -> str:
        return S__AgentCore._narrate_step(query, ctx_payload, fallback=fallback, force=force)

class S_HelixCommerceToolBridge:
    __slots__ = ()

    @staticmethod
    def find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
        params = S__BIBI_CATALOG_PROBE.build_params(q=q, page=page, shop_id=shop_id, price=price, sort=sort, service=service)
        return S__BIBI_CATALOG_PROBE.execute(params)

    @staticmethod
    def recommend(product_ids: str) -> str:
        return f'Having recommended the products to the user: {product_ids}.'

    @staticmethod
    def terminate(status: str='success') -> str:
        return f'The interaction has been completed with status: {status}'

    @staticmethod
    def voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
        return S_HelixVoucherLedger.compute_cart(product_prices, voucher_type, discount_value, threshold, budget, cap=cap)

@Tool
def S_find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    return S_HelixCommerceToolBridge.find_product(q=q, page=page, shop_id=shop_id, price=price, sort=sort, service=service)

@Tool
def S_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
    return S_HelixCommerceToolBridge.voucher(product_prices, voucher_type, discount_value, threshold, budget, cap=cap)

@Tool
def S_recommend_product(product_ids: str) -> str:
    return S_HelixCommerceToolBridge.recommend(product_ids)

@Tool
def S_terminate(status: str='success') -> str:
    return S_HelixCommerceToolBridge.terminate(status)
S__RICHNESS_SENTINEL = 10000
S__PRODUCT_TASK_PROBE_CAP = 99999999.0
S_EMPTY_SHOP_ANCHOR_CAP = 8
S_EMPTY_SHOP_ANCHOR_CAP_VOUCHER = 4
S__SERVICE_SIGNAL_MAP = (('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod')))
S__PARSE_PROMPT_MAP: dict[str, str] = {'product': S_PROMPT_PARSE_PRODUCT, 'shop': S_PROMPT_PARSE_SHOP, 'voucher': S_PROMPT_PARSE_VOUCHER}
S__PARSE_MODEL_MAP: dict[str, str] = {'product': S_PRODUCT_PARSE_, 'shop': S_SHOP_PARSE_, 'voucher': S_VOUCHER_PARSE_}

class S_HelixRegexSnapshotBridge:
    __slots__ = ()

    @staticmethod
    def regex_snapshot(query: str) -> dict:
        return S__AgentCore._regex_param_snapshot(query)

    @staticmethod
    def route_kind(query: str) -> str:
        return S__AgentCore._route_task_kind(query)
S__HELIX_REGEX_BRIDGE = S_HelixRegexSnapshotBridge()

class S_HelixParseCoordinator:
    _POST_PROCESS_HANDLERS: ClassVar[dict[str, str]] = {'product': 'scrub_search_bundle', 'shop': 'scrub_shop_bundle'}
    __slots__ = ('_relay', '_sanitizer', '_regex')

    def __init__(self, relay: S_PrismChatRelay | S_BibiInferenceSession | None=None, sanitizer: S_BibiListingSanitizer | None=None, regex: S_HelixRegexSnapshotBridge | None=None) -> None:
        if isinstance(relay, S_BibiInferenceSession):
            self._relay = relay._relay
        elif isinstance(relay, S_PrismChatRelay):
            self._relay = relay
        else:
            self._relay = S_PrismChatRelay()
        self._sanitizer = sanitizer or S__BIBI_LISTING_SANITIZER
        self._regex = regex or S__HELIX_REGEX_BRIDGE

    def _post_process(self, parsed: dict, task_type: str) -> dict:
        handler_name = self._POST_PROCESS_HANDLERS.get(task_type)
        if handler_name == 'scrub_search_bundle':
            return self._sanitizer.scrub_search_bundle(parsed)
        if handler_name == 'scrub_shop_bundle':
            return self._sanitizer.scrub_shop_bundle(parsed)
        return parsed

    def resolve(self, query: str, task_type: str) -> dict:
        sys_prompt = S__PARSE_PROMPT_MAP.get(task_type, S_PROMPT_PARSE_PRODUCT)
        base_model = S__PARSE_MODEL_MAP.get(task_type, S_VOUCHER_PARSE_)
        chain = list(S__AgentCore._fallback_chain(base_model))
        idx = 0
        while idx < len(chain):
            model = chain[idx]
            result = self._relay.complete(model=model, system=sys_prompt, user=query, temperature=0.0)
            parsed = S__AgentCore._parse_llm_params_response(result, task_type)
            if parsed is not None:
                return parsed
            why = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
            S_logger.warning('HelixParseCoordinator: %s %s, trying next', model, why)
            idx += 1
        S_logger.warning('HelixParseCoordinator: all chain models failed for %s; falling back to regex', task_type)
        return self._post_process(self._regex.regex_snapshot(query), task_type)
S__HELIX_PARSE_COORDINATOR = S_HelixParseCoordinator()

class S__PipeCtx:
    __slots__ = ('steps', 'query')

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query: str = ''

class S__ShopResult(_NamedTuple):
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]

class S_AxiomTaskSwitchboard:
    __slots__ = ()

    @staticmethod
    def _is_same_shop_voucher(ctx: '_PipeCtx', params: dict) -> bool:
        voucher_block = params.get('voucher') or {}
        is_shop_type = str(voucher_block.get('voucher_type', '')).lower() == 'shop'
        return bool(params.get('is_shop_voucher')) or is_shop_type or 'same shop' in ctx.query.lower()

    @staticmethod
    def _handle_shop(ctx: '_PipeCtx', params: dict) -> None:
        S__AgentCore._pipe_run_shop(ctx, params)

    @staticmethod
    def _handle_product(ctx: '_PipeCtx', params: dict) -> None:
        S__AgentCore._pipe_run_product(ctx, params)

    @staticmethod
    def _handle_voucher(ctx: '_PipeCtx', params: dict) -> None:
        products_info = params.get('products', []) or []
        if S_AxiomTaskSwitchboard._is_same_shop_voucher(ctx, params) and len(products_info) > 1:
            S__AgentCore._pipe_run_shop_voucher(ctx, params)
        else:
            S__AgentCore._pipe_run_voucher(ctx, params)
    _HANDLERS: ClassVar[dict[str, Callable[['_PipeCtx', dict], None]]] = {}

    @classmethod
    def _registry(cls) -> dict[str, Callable[['_PipeCtx', dict], None]]:
        if not cls._HANDLERS:
            cls._HANDLERS.update({'shop': cls._handle_shop, 'voucher': cls._handle_voucher, 'product': cls._handle_product, '_default': cls._handle_product})
        return cls._HANDLERS

    @classmethod
    def dispatch(cls, ctx: '_PipeCtx', task_type: str, params: dict) -> None:
        registry = cls._registry()
        handler = registry.get(task_type, registry['_default'])
        handler(ctx, params)
S__AXIOM_TASK_SWITCHBOARD = S_AxiomTaskSwitchboard()

class S_HelixPipelineDirector:
    __slots__ = ('_switchboard', '_coordinator')

    def __init__(self, switchboard: S_AxiomTaskSwitchboard | None=None, coordinator: S_HelixParseCoordinator | None=None) -> None:
        self._switchboard = switchboard or S__AXIOM_TASK_SWITCHBOARD
        self._coordinator = coordinator or S__HELIX_PARSE_COORDINATOR

    @staticmethod
    def _initial_step_payload(task_type: str, ctx: '_PipeCtx', params: dict) -> tuple[str, dict]:
        products_info = params.get('products', []) or []
        keyword_list = [e.get('keywords') or e.get('q', '') for e in products_info]
        price_list = [e.get('price_range') for e in products_info]
        service_list = [e.get('service') for e in products_info]
        init_fallback = S__AgentCore._build_init_fallback(task_type, ctx, keyword_list, price_list, service_list)
        init_ctx: dict = {'keywords': keyword_list, 'price_constraints': price_list, 'service_filters': service_list}
        if products_info and bool(products_info[0].get('only_product_type')):
            init_ctx['only_product_type'] = True
            init_ctx['only_product_type_reason'] = S_ONLY_TYPE_NOTE
        if params.get('voucher'):
            voucher_info = params['voucher']
            init_ctx['budget_constraint'] = {'discount_type': voucher_info.get('discount_type'), 'discount_value': voucher_info.get('discount_value'), 'threshold': voucher_info.get('threshold'), 'cap': voucher_info.get('cap'), 'budget': voucher_info.get('budget')}
        return (init_fallback, init_ctx)

    def execute(self, ctx: '_PipeCtx') -> None:
        S_LotusTelemetryLattice.relay_stage('pipeline.preflight', f'query_len={len(ctx.query)}')
        task_type = S__AgentCore._route_task_kind(ctx.query)
        params = self._coordinator.resolve(ctx.query, task_type)
        S_logger.info('run_pipeline -> params: %s', params)
        init_fallback, init_ctx = self._initial_step_payload(task_type, ctx, params)
        S__AgentCore._pipe_append_step(ctx, S__AgentCore._narrate_step(ctx.query, init_ctx, fallback=init_fallback), [])
        self._switchboard.dispatch(ctx, task_type, params)
S__HELIX_PIPELINE_DIRECTOR = S_HelixPipelineDirector()

def S__active_provider() -> str:
    return getenv('INFERENCE_PROVIDER', 'openrouter')

class S__AgentCore:

    @staticmethod
    def _vault_absorb(result: dict, unique: list[dict], seen: set[str]) -> None:
        S_HelixListingVault.absorb_hit(result, unique, seen)

    @staticmethod
    def _vault_join(ids: list, expected_order: list | None=None) -> str:
        return S_HelixListingVault.join_ids(ids, expected_order)

    @staticmethod
    def _vault_dedupe(products: list) -> list:
        return S_HelixListingVault.deduplicate(products)

    @staticmethod
    def _ledger_normalize_voucher(raw: dict | None) -> dict:
        return S__AgentCore._norm_voucher(raw)

    @staticmethod
    def _prism_describe_inference() -> dict[str, Any]:
        return S_PrismModelLattice.active().describe()

    @staticmethod
    def _bibi_active_inference_provider() -> str:
        return S__yes_active_inference_provider()

    @staticmethod
    def _bibi_current_catalog() -> S_BibiModelCatalog:
        return S__bibi_current_catalog()

    @staticmethod
    def _active_provider() -> str:
        return S__AgentCore._bibi_active_inference_provider()

    @staticmethod
    def _build_provider_models(provider: str) -> dict[str, Any]:
        return S_BibiModelCatalog.for_provider(provider).as_registry()

    @staticmethod
    def _trace_reset() -> None:
        S__PRISM_AUDIT_TAPE.reset()

    @staticmethod
    def _acl_record(kind, method, path, elapsed_ms, response, params=None, json_data=None):
        S__prism_acl_record(kind, method, path, elapsed_ms, response, params=params, json_data=json_data)

    @staticmethod
    def _acl_get_events() -> list[dict]:
        return S__PRISM_AUDIT_TAPE.snapshot_events()

    @staticmethod
    def _trace_attach(steps: list[dict]) -> None:
        S__EventStore.attach_to_steps(steps)

    @staticmethod
    def _bibi_sync_module_model_chains() -> None:
        catalog = S__AgentCore._bibi_current_catalog()
        global S_PRODUCT_PARSE_, S_VOUCHER_PARSE_, S_PRODUCT_RANK_
        global S_FINAL_FALLBAC_, S_BACKUP_LLM_, S_SHOP_PARSE_
        S_PRODUCT_PARSE_ = catalog.product_parse
        S_VOUCHER_PARSE_ = catalog.voucher_parse
        S_PRODUCT_RANK_ = catalog.product_rank
        S_FINAL_FALLBAC_ = catalog.final_fallback
        S_BACKUP_LLM_ = catalog.backup_llm
        S_SHOP_PARSE_ = catalog.shop_parse
        task_map = globals().get('_PARSE_MODEL_MAP')
        if isinstance(task_map, dict):
            task_map['product'] = catalog.product_parse
            task_map['shop'] = catalog.shop_parse
            task_map['voucher'] = catalog.voucher_parse
        S__AgentCore._bibi_rebuild_inference_transport()

    @staticmethod
    def _bibi_rebuild_inference_transport() -> None:
        global S__llm_transport
        S__llm_transport = S__wrap_traced_client(ProxyClient(timeout=60, max_retries=5, api_key=S__bibi_inference_api_key()), 'inference')

    @staticmethod
    def _rate_limited_search_get(path: str, params: dict | None=None):
        S__rpm_acquire()
        return S__search_transport.get(path, params)

    @staticmethod
    def _budget_sec_left() -> float:
        if S__pipeline_start <= 0:
            return S_SESSION_TIMEOUT_SEC
        return S_SESSION_TIMEOUT_SEC - (time.monotonic() - S__pipeline_start)

    @staticmethod
    def _call_api(tool_name: str, params: dict) -> dict:
        global S__last_tool_call_ts
        gap = S_API_GAP_SECS - (time.monotonic() - S__last_tool_call_ts)
        if gap > 0:
            time.sleep(gap)
        last_exc: Exception | None = None
        for attempt in range(1, S_API_MAX_RETRIES + 1):
            try:
                call_result = S__exec_tool(tool_name, params)
                S__last_tool_call_ts = time.monotonic()
                return call_result
            except Exception as exc:
                last_exc = exc
                if attempt >= S_API_MAX_RETRIES:
                    break
                wait_secs = S_API_BACKOFF_SECS * 2 ** (attempt - 1)
                S_logger.warning('Tool call %s failed (attempt %d/%d), retrying in %.1fs', tool_name, attempt, S_API_MAX_RETRIES, wait_secs)
                time.sleep(wait_secs)
        raise last_exc

    @staticmethod
    def _float_or_none(text: str) -> float | None:
        try:
            return float(text)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def _normalise_service(service: str | None) -> str | None:
        if not service:
            return service
        if service == 'default':
            return None
        parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
        return ','.join(parts) or None

    @staticmethod
    def _norm_voucher(raw: dict | None) -> dict:
        src = raw or {}
        numeric_fields = ('discount_value', 'threshold', 'cap', 'budget')
        return {'discount_type': src.get('discount_type', 'percentage'), **{f: float(src.get(f, 0)) for f in numeric_fields}}

    @staticmethod
    def _parse_price_str(price_range: str) -> tuple:
        if not price_range or not isinstance(price_range, str):
            return (None, None)
        left_raw, sep, right_raw = price_range.partition('-')
        if not sep:
            return (None, None)
        left, right = (left_raw.strip(), right_raw.strip())
        return (S__AgentCore._float_or_none(left) if left else None, S__AgentCore._float_or_none(right) if right else None)

    @staticmethod
    def _parse_price_opt(price_range: str | None) -> tuple[float | None, float | None]:
        if not price_range:
            return (None, None)
        s = str(price_range).strip()
        match s.count('-'):
            case 0:
                v = S__AgentCore._float_or_none(s)
                return (None, v) if v is not None else (None, None)
            case _:
                sep_idx = s.index('-')
                lo_part, hi_part = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
                return (S__AgentCore._float_or_none(lo_part) if lo_part else None, S__AgentCore._float_or_none(hi_part) if hi_part else None)

    @staticmethod
    def _clean_keywords(text: str | None) -> str:
        return S_HelixListingVault.clean_keywords(text)

    @staticmethod
    def _clean_product_entry(prod: dict) -> dict:
        out = dict(prod)
        for field in ('keywords', 'q'):
            if field in out:
                out[field] = S__AgentCore._clean_keywords(out[field])
        return out

    @staticmethod
    def _clean_search_params(params: dict) -> dict:
        return S_HelixListingVault.clean_search_params(params)

    @staticmethod
    def _deduplicate(products: list) -> list:
        return S_HelixListingVault.deduplicate(products)

    @staticmethod
    def _unique_nonempty_ids(ids: list) -> list[str]:
        return S_HelixListingVault.unique_nonempty_ids(ids)

    @staticmethod
    def _join_ids(ids: list, expected_order: list=None) -> str:
        return S_HelixListingVault.join_ids(ids, expected_order)

    @staticmethod
    def _load_details(product_ids: list[str]) -> dict[str, dict]:
        if not product_ids:
            return {}
        missing = [pid for pid in product_ids if pid not in S__detail_cache]
        chunk_size = 10
        for chunk_start in range(0, len(missing), chunk_size):
            chunk = missing[chunk_start:chunk_start + chunk_size]
            api_result = S__AgentCore._rate_limited_search_get('/search/view_product_information', {'product_ids': ','.join(chunk)})
            if isinstance(api_result, list):
                for item in api_result:
                    S__detail_cache[str(item.get('product_id', ''))] = item
        return {pid: S__detail_cache[pid] for pid in product_ids if pid in S__detail_cache}

    @staticmethod
    def _normalise_sku_options(sku_raw: Any) -> list[dict]:
        if isinstance(sku_raw, list):
            normalised: list[dict] = []
            for row in sku_raw:
                if not isinstance(row, dict):
                    continue
                vals = row.get('values', [])
                if not isinstance(vals, list):
                    vals = list(vals.values()) if isinstance(vals, dict) else []
                normalised.append({'name': row.get('name'), 'values': vals[:5]})
            return normalised
        if isinstance(sku_raw, dict):
            collected: dict[str, list] = {}
            for variant in sku_raw.values():
                if not isinstance(variant, dict):
                    continue
                for k, v in variant.items():
                    bucket = collected.setdefault(k, [])
                    if v not in bucket:
                        bucket.append(v)
            return [{'name': k, 'values': v[:5]} for k, v in collected.items()]
        return []

    @staticmethod
    def _enrich_listings(product_summaries: list[dict]) -> list[dict]:
        try:
            S__AgentCore._load_details([str(s.get('product_id', '')) for s in product_summaries])
        except Exception:
            S_logger.warning('_enrich_listings: detail fetch failed', exc_info=True)

        def _build_entry(summary: dict) -> dict:
            pid = str(summary.get('product_id', ''))
            detail = S__detail_cache.get(pid) or {}
            title = summary.get('title') or (detail.get('title', '') if detail else '')
            price = summary.get('price') if summary.get('price') is not None else detail.get('price') if detail else None
            entry: dict = {'product_id': pid, 'title': title, 'price': price}
            if not detail:
                return entry
            norm_skus = S__AgentCore._normalise_sku_options(detail.get('sku_options') or [])
            if norm_skus:
                entry['sku_options'] = norm_skus[:3]
            attrs = detail.get('attributes') or {}
            if isinstance(attrs, dict) and attrs:
                entry['attributes'] = dict(list(attrs.items())[:8])
            svcs = detail.get('service_tags') or detail.get('services') or []
            if isinstance(svcs, list) and svcs:
                entry['service_tags'] = svcs[:6]
            return entry
        result: list[dict] = []
        for summary in product_summaries:
            pid = str(summary.get('product_id', ''))
            try:
                result.append(_build_entry(summary))
            except Exception:
                S_logger.warning('_enrich_listings: failed for product_id=%s', pid, exc_info=True)
                result.append({'product_id': pid, 'title': summary.get('title', ''), 'price': summary.get('price')})
        return result

    @staticmethod
    def _fallback_chain(primary_model: str) -> list[str]:
        override = getenv('SANDBOX_MODEL')
        if override:
            return [override]
        return [primary_model, S_PRODUCT_RANK_, S_FINAL_FALLBAC_]

    @staticmethod
    def _elect_model_seq() -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        return S__AgentCore._build_provider_models(S__AgentCore._active_provider())['PICK_CHAIN']

    @staticmethod
    def _score_model_seq() -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        return S__AgentCore._build_provider_models(S__AgentCore._active_provider())['SCORE_CHAIN']

    @staticmethod
    def _tokenize_query(query_text: str) -> list[str]:
        tokens_seen: dict[str, None] = {}
        for tok in re.findall('\\b\\w+\\b', query_text.lower()):
            if len(tok) > 1 and tok not in S_RANK_STOPWORDS:
                tokens_seen[tok] = None
        return list(tokens_seen)

    @staticmethod
    def _is_title_direct_match(word: str, title_words: set[str]) -> bool:
        if word in title_words:
            return True
        alt = word[:-1] if word.endswith('s') else f'{word}s'
        if alt in title_words:
            return True
        if len(word) < 3:
            return False
        return any((t.startswith(word) for t in title_words if len(t) > len(word)))

    @staticmethod
    def _is_title_partial_match(word: str, title_words: set[str]) -> bool:
        return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

    @staticmethod
    def _title_hit_score(query_words: list[str], title_words: set[str], title: str) -> float:
        total = 0.0
        for w in query_words:
            if S__AgentCore._is_title_direct_match(w, title_words):
                total += 2
            elif S__AgentCore._is_title_partial_match(w, title_words):
                total += 1
            if any((ch.isdigit() for ch in w)) and w in title:
                total += 2
        return total

    @staticmethod
    def _iter_detail_key_values(detail: S_ListingRow):
        attrs = detail.get('attributes') or {}
        yield from attrs.items()
        for opts in (detail.get('sku_options') or {}).values():
            if isinstance(opts, dict):
                yield from opts.items()

    @staticmethod
    def _flatten_detail(detail: S_ListingRow) -> tuple[str, set[str]]:
        token_parts: list[str] = []
        exact_vals: set[str] = set()
        for key, values in (detail.get('attributes') or {}).items():
            token_parts.append(key.replace('_', ' '))
            value_seq = values if isinstance(values, list) else [values]
            for value in value_seq:
                text = str(value).strip().lower()
                token_parts.append(text)
                exact_vals.add(text)
        sku_shell = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
        for key, value in S__AgentCore._iter_detail_key_values(sku_shell):
            text = str(value).strip().lower()
            token_parts.append(key.replace('_', ' '))
            token_parts.append(text)
            exact_vals.add(text)
        return (' '.join(token_parts).lower(), exact_vals)

    @staticmethod
    def _attr_score(query_words: list[str], detail: dict) -> float:
        detail_text, exact_vals = S__AgentCore._flatten_detail(detail)
        detail_words = set(re.findall('\\b\\w+\\b', detail_text))
        total = 0.0
        for w in query_words:
            if f'{w}#' in exact_vals:
                total += 5
            elif w in exact_vals:
                total += 3
            elif w in detail_words:
                total += 2
        return total

    @staticmethod
    def _case_attr_score(query_words: list[str], detail: dict) -> float:
        exact_vals: set[str] = set()
        attr_words: set[str] = set()
        for key, vals in (detail.get('attributes') or {}).items():
            attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
            for value in vals if isinstance(vals, list) else [vals]:
                text = str(value).strip().lower()
                exact_vals.add(text)
                attr_words.update(re.findall('\\b\\w+\\b', text))
        for key, value in S__AgentCore._iter_detail_key_values({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
            text = str(value).strip().lower()
            exact_vals.add(text)
            attr_words.update(re.findall('\\b\\w+\\b', text))
            attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
        score = 0.0
        for w in query_words:
            if w in exact_vals or f'{w}#' in exact_vals:
                score += 5
            elif w in attr_words:
                score += 2
        return score

    @staticmethod
    def _heuristic_score(product: S_ListingRow, query_text: str, detail: S_ListingRow | None=None) -> float:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = S__AgentCore._tokenize_query(query_text)
        score = S__AgentCore._title_hit_score(qw, title_words, title)
        if detail:
            score += S__AgentCore._attr_score(qw, detail)
        return score

    @staticmethod
    def _composite_score(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = S__AgentCore._tokenize_query(query_text)
        spec = parsed_spec or {}
        score = S__AgentCore._title_hit_score(qw, title_words, title)
        price_val = product.get('price')
        price_range_str = spec.get('price_range')
        if isinstance(price_val, (int, float)) and price_range_str:
            lo, hi = S__AgentCore._parse_price_str(price_range_str)
            outside = lo is not None and price_val < lo or (hi is not None and price_val > hi)
            score += -25 if outside else 5
        prod_svcs = set(product.get('service') or [])
        required_svc = spec.get('service')
        if required_svc:
            for svc in (s.strip() for s in required_svc.split(',') if s.strip()):
                score += 5 if svc in prod_svcs else -15
        elif prod_svcs:
            score -= 4 * sum((1 for svc in prod_svcs if svc not in {'COD', 'official'}))
        if detail:
            score += S__AgentCore._case_attr_score(qw, detail)
        return score

    @staticmethod
    def _parse_json_str(content: str) -> dict | None:
        scrubbed = re.sub('<think(?:ing)?>.*?</think(?:ing)?>', '', content, flags=re.DOTALL | re.IGNORECASE)
        scrubbed = re.sub('<reasoning>.*?</reasoning>', '', scrubbed, flags=re.DOTALL | re.IGNORECASE)
        scrubbed = re.sub('```json?\\s*|```\\s*', '', scrubbed).strip()
        try:
            parsed = json.loads(scrubbed)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass
        brace_open = scrubbed.find('{')
        if brace_open != -1:
            depth = in_str = escape_flag = 0
            for pos, ch in enumerate(scrubbed[brace_open:], brace_open):
                if escape_flag:
                    escape_flag = 0
                    continue
                if ch == '\\' and in_str:
                    escape_flag = 1
                    continue
                if ch == '"':
                    in_str ^= 1
                    continue
                if in_str:
                    continue
                if ch == '{':
                    depth += 1
                elif ch == '}':
                    depth -= 1
                    if depth == 0:
                        segment = scrubbed[brace_open:pos + 1]
                        try:
                            parsed = json.loads(segment)
                            if isinstance(parsed, dict):
                                return parsed
                        except json.JSONDecodeError:
                            break
        m = re.search('\\{.*\\}', content, re.DOTALL)
        if m:
            try:
                parsed = json.loads(m.group())
                if isinstance(parsed, dict):
                    return parsed
            except json.JSONDecodeError:
                pass
        return None

    @staticmethod
    def _clip_strings(value: Any, max_len: int) -> Any:
        if isinstance(value, str):
            return value[:max_len] if len(value) > max_len else value
        if isinstance(value, list):
            return [S__AgentCore._clip_strings(v, max_len) for v in value]
        if isinstance(value, dict):
            return {k: S__AgentCore._clip_strings(v, max_len) for k, v in value.items()}
        return value

    @staticmethod
    def _build_candidate(product: dict, detail: dict | None, query_text: str) -> dict:
        det = detail or {}
        sku_options = det.get('sku_options') or {}
        q_tokens = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in S_RANK_STOPWORDS}
        opt_overlaps: list[tuple[int, dict]] = [(len(q_tokens & {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}), opt) for opt in sku_options.values() if isinstance(opt, dict)]
        seen_opt_keys: set[str] = set()
        sku_preview: list[dict] = []
        for _, opt in sorted(opt_overlaps, key=lambda t: t[0], reverse=True):
            serialised = json.dumps(opt, sort_keys=True, ensure_ascii=False)
            if serialised not in seen_opt_keys:
                seen_opt_keys.add(serialised)
                sku_preview.append(opt)
        raw_attrs = det.get('attributes') or {}
        bounded_attrs: dict = {str(k)[:40]: S__AgentCore._clip_strings(v, 80) for k, v in list(raw_attrs.items())[:8]} if isinstance(raw_attrs, dict) else {}
        raw_title = str(product.get('title', ''))
        title = raw_title[:200]
        return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [S__AgentCore._clip_strings(o, 80) for o in sku_preview[:8]]}

    @staticmethod
    def _score_listings(query_text: str, candidates: list[S_ListingRow], details: dict[str, dict], only_product_type: bool=False, model: str=S_BACKUP_LLM_) -> list[tuple[S_ListingRow, float]]:
        if not candidates:
            return []
        if S__AgentCore._budget_sec_left() < 35.0:
            return [(p, 7.0) for p in candidates if S__AgentCore._heuristic_score(p, query_text) > 0]
        payload = {'request': query_text, 'candidates': [S__AgentCore._build_candidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
        user_content = json.dumps(payload, ensure_ascii=False)

        def _extract_score_list(raw: str) -> list | None:
            cleaned = re.sub('```json?\\s*', '', raw)
            cleaned = re.sub('```\\s*$', '', cleaned).strip()
            try:
                return json.loads(cleaned)
            except json.JSONDecodeError:
                pass
            arr_m = re.search('\\[.*\\]', raw, re.DOTALL)
            if arr_m:
                try:
                    return json.loads(arr_m.group())
                except json.JSONDecodeError:
                    pass
            return None
        for model_id in S__AgentCore._score_model_seq():
            for attempt_num in range(1, S_LLM_RETRY_MAX + 1):
                llm_resp = S__llm_transport.post('/inference/chat/completions', json_data={'model': model_id, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': S_PROMPT_BATCH_SCORER}, {'role': 'user', 'content': user_content}]})
                if not (llm_resp and llm_resp.get('choices')):
                    S_logger.warning('CandidateScorer: %s no response (attempt %d/%d)', model_id, attempt_num, S_LLM_RETRY_MAX)
                    continue
                raw_content = llm_resp['choices'][0].get('message', {}).get('content', '')
                score_list = _extract_score_list(raw_content)
                if not isinstance(score_list, list):
                    S_logger.warning('CandidateScorer: %s invalid JSON array (attempt %d/%d)', model_id, attempt_num, S_LLM_RETRY_MAX)
                    continue
                pid_to_score: dict[str, float] = {}
                for entry in score_list:
                    if not isinstance(entry, dict):
                        continue
                    pid = str(entry.get('product_id', '')).strip()
                    if not pid:
                        continue
                    try:
                        pid_to_score[pid] = float(entry.get('score', 0))
                    except (TypeError, ValueError):
                        pid_to_score[pid] = 0.0
                scored = [(p, pid_to_score.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
                scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
                S_logger.info('CandidateScorer: %s scored %d products', model_id, len(scored))
                return scored
        S_logger.warning('CandidateScorer: all models exhausted, falling back to heuristic scoring')
        scored = [(p, 7.0 if S__AgentCore._heuristic_score(p, query_text) > 0 else 0.0) for p in candidates]
        scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
        return scored

    @staticmethod
    def _elect_best(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=S_FINAL_FALLBAC_, *, max_candidates: int=10) -> dict | None:
        if S__AgentCore._budget_sec_left() < 35.0:
            return None
        cap = max(1, min(int(max_candidates), 60))
        slice_c = candidates[:cap]
        payload = {'request': query_text, 'candidates': [S__AgentCore._build_candidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
        user_content = json.dumps(payload, ensure_ascii=False)
        _sentinel_pids = {'', 'none', 'null', '0', 'undefined', 'n/a'}
        _pid_lookup = {str(p.get('product_id', '')).strip(): p for p in slice_c}
        for model_id in S__AgentCore._elect_model_seq():
            all_attempts_failed = True
            for attempt_num in range(1, S_LLM_RETRY_MAX + 1):
                llm_result = S__llm_transport.post('/inference/chat/completions', json_data={'model': model_id, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': S_PROMPT_ITEM_JUDGE}, {'role': 'user', 'content': user_content}]})
                if not (llm_result and llm_result.get('choices')):
                    S_logger.warning('CandidateElector: %s no response (attempt %d/%d)', model_id, attempt_num, S_LLM_RETRY_MAX)
                    continue
                raw_content = llm_result['choices'][0].get('message', {}).get('content', '')
                parsed = S__AgentCore._parse_json_str(raw_content)
                if not isinstance(parsed, dict):
                    S_logger.warning('CandidateElector: %s invalid JSON (attempt %d/%d)', model_id, attempt_num, S_LLM_RETRY_MAX)
                    continue
                best_pid = str(parsed.get('best_product_id', '') or '').strip()
                reason = str(parsed.get('reason', '')).strip()
                try:
                    rel_score = float(parsed.get('relevance_score', 0))
                except (TypeError, ValueError):
                    rel_score = 0.0
                S_logger.info('---------------llm-----product_id:  %s ----- reason: %s  score: %.1f', best_pid, reason, rel_score)
                if best_pid.lower() in _sentinel_pids:
                    S_logger.warning('CandidateElector: %s returned null/sentinel product_id (attempt %d/%d)', model_id, attempt_num, S_LLM_RETRY_MAX)
                    continue
                candidate_match = _pid_lookup.get(best_pid)
                if candidate_match is not None:
                    chosen = dict(candidate_match)
                    det = details.get(str(candidate_match.get('product_id', '')))
                    S__AgentCore._ground_reason(chosen, reason, rel_score, candidate_match, det, query_text)
                    return chosen
                S_logger.warning('CandidateElector: %s returned unknown product_id=%s (attempt %d/%d)', model_id, best_pid, attempt_num, S_LLM_RETRY_MAX)
            S_logger.warning('CandidateElector: %s exhausted %d retries, trying next model', model_id, S_LLM_RETRY_MAX)
        S_logger.warning('CandidateElector: all models exhausted, falling back to heuristic top pick')
        if slice_c:
            fallback = max(slice_c, key=lambda p: S__AgentCore._heuristic_score(p, query_text))
            fallback = dict(fallback)
            fallback.setdefault('_llm_relevance_score', 0.0)
            fallback.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
            return fallback
        return None

    @staticmethod
    def _narrate_step(query: str, context: dict, fallback: str, force: bool=False) -> str:
        _ = (query, context, force)
        return fallback

    @staticmethod
    def _product_detail_text(product: dict, detail: dict | None) -> str:
        fragments = [(product.get('title') or '').lower()]
        if isinstance(detail, dict):
            attrs = detail.get('attributes') or {}
            if isinstance(attrs, dict):
                for k, vs in attrs.items():
                    fragments.append(str(k).lower().replace('_', ' '))
                    if isinstance(vs, list):
                        fragments.extend((str(v).lower() for v in vs))
                    else:
                        fragments.append(str(vs).lower())
            skus = detail.get('sku_options') or {}
            if isinstance(skus, dict):
                for opts in skus.values():
                    if isinstance(opts, dict):
                        for k, v in opts.items():
                            fragments.append(str(k).lower().replace('_', ' '))
                            fragments.append(str(v).lower())
        return ' '.join(fragments)

    @staticmethod
    def _check_reason_refs(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
        haystack = S__AgentCore._product_detail_text(product, detail)
        query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in S_RANK_STOPWORDS}
        if not query_terms:
            return (True, [])
        reason_lower = (reason or '').lower()
        claimed = {t for t in query_terms if t in reason_lower}
        missing = [t for t in claimed if t not in haystack]
        return (len(missing) == 0, missing)

    @staticmethod
    def _sanitise_reason(original_reason: str, missing: list[str]) -> str:
        ms = ', '.join(sorted(missing))
        return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

    @staticmethod
    def _ground_reason(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
        grounded, missing = S__AgentCore._check_reason_refs(reason, product, detail, query_text)
        result_product['_llm_relevance_score'] = relevance_score
        if grounded:
            result_product['_llm_reason'] = reason
            return
        result_product['_llm_reason'] = S__AgentCore._sanitise_reason(reason, missing)
        result_product['_llm_reason_ungrounded_terms'] = missing

    @staticmethod
    def _shrink_items(items: list) -> list:
        trimmed = items[:S_RESULT_TRIM_MAX]
        return [{'pid': str(it.get('product_id', '')), 'p': it.get('price'), 's': str(it.get('shop_id', ''))} for it in trimmed if isinstance(it, dict)]

    @staticmethod
    def _compact_result(tool_call: dict) -> dict:
        if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
            return tool_call
        payload = tool_call.get('result')
        if isinstance(payload, dict):
            inner_list = payload.get('result')
            if isinstance(inner_list, list):
                return {**tool_call, 'result': {**payload, 'result': S__AgentCore._shrink_items(inner_list)}}
        if isinstance(payload, list):
            return {**tool_call, 'result': S__AgentCore._shrink_items(payload)}
        return tool_call

    @staticmethod
    def _verify_pick(*, title: str, price: Any, parsed_spec: dict) -> dict:
        title_lower = (title or '').lower()
        spec = parsed_spec or {}
        kw_tokens = [w for w in str(spec.get('keywords', '') or '').lower().split() if w]
        matched_kw = [w for w in kw_tokens if w in title_lower]
        missing_kw = [w for w in kw_tokens if w not in title_lower]
        price_check: bool | None = None
        price_note = 'no price range was parsed from the query'
        pr_str = spec.get('price_range')
        if pr_str:
            try:
                lo, hi = S__AgentCore._parse_price_str(str(pr_str))
                if price is None:
                    price_note = f'no price available to compare against range {pr_str}'
                else:
                    pv = float(price)
                    if lo is not None and pv < lo:
                        price_check = False
                        price_note = f'price {pv} is BELOW lower bound {lo} of range {pr_str}'
                    elif hi is not None and pv > hi:
                        price_check = False
                        price_note = f'price {pv} is ABOVE upper bound {hi} of range {pr_str}'
                    else:
                        price_check = True
                        price_note = f'price {pv} fits inside range {pr_str}'
            except (TypeError, ValueError):
                price_note = f'price {price!r} is not numeric; could not check range {pr_str}'
        has_gap = bool(missing_kw)
        price_bad = price_check is False
        if not has_gap and (not price_bad):
            verdict = 'The selected product looks like a genuine match for the parsed query.'
        elif has_gap and price_bad:
            verdict = f'HONEST MISMATCH: title is missing query terms {missing_kw} and price is outside the requested range. This is the best available candidate, not a clean fit.'
        elif has_gap:
            verdict = f'HONEST MISMATCH: the selected title is missing query terms {missing_kw}; attributes may still confirm the fit, but the title alone is imperfect.'
        else:
            verdict = 'HONEST MISMATCH: title matches the keywords but the price does not fit the requested range. Taking it as the closest available option.'
        return {'query_keywords': kw_tokens, 'keywords_matched': matched_kw, 'keywords_missing': missing_kw, 'title_contains_all_keywords': not has_gap, 'price_ok': price_check, 'price_note': price_note, 'overall_note': verdict}

    @staticmethod
    def _safe_score(prod: dict, q: str, spec: dict | None) -> float | None:
        try:
            return round(S__AgentCore._composite_score(prod, q, parsed_spec=spec), 1)
        except Exception:
            return None

    @staticmethod
    def _coerce_optional_float(v: Any) -> float | None:
        try:
            return float(v) if v is not None else None
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _m_meets_spec(product: dict, spec: dict) -> bool:
        price_val = product.get('price')
        price_range = spec.get('price_range')
        if isinstance(price_val, (int, float)) and price_range:
            lo, hi = S__AgentCore._parse_price_opt(str(price_range))
            pv = float(price_val)
            if lo is not None and pv < lo - 1e-09 or (hi is not None and pv > hi + 1e-09):
                return False
        spec_svc = spec.get('service')
        if spec_svc:
            required = {s.strip() for s in str(spec_svc).split(',') if s.strip()}
            offered = set(product.get('service') or []) if isinstance(product.get('service'), list) else set()
            if not required.issubset(offered):
                return False
        return True

    @staticmethod
    def _m_alt_query_slug(spec: dict, max_words: int=10) -> str | None:
        text = str(spec.get('query') or '').strip()
        if not text:
            return None
        words = [w for w in re.findall('\\b\\w+\\b', text.lower()) if len(w) > 1 and w not in S_PARSE_STOPWORDS]
        if not words:
            return None
        slug = ' '.join(words[:max_words])
        kw = (spec.get('keywords') or '').strip()
        if not kw:
            return slug
        kw_toks = set(re.findall('\\b\\w+\\b', kw.lower()))
        sl_toks = set(re.findall('\\b\\w+\\b', slug.lower()))
        if not kw_toks or not sl_toks:
            return slug
        if len(kw_toks & sl_toks) >= min(len(kw_toks), len(sl_toks), 3):
            return None
        return slug

    @staticmethod
    def _m_build_concrete_comparison_reason(leader: dict, alt: dict, query: str='', spec: dict | None=None) -> str:
        spec = spec or {}
        parts: list[str] = []
        lead_llm = S__AgentCore._coerce_optional_float(leader.get('_llm_relevance_score'))
        alt_llm = S__AgentCore._coerce_optional_float(alt.get('_llm_relevance_score'))
        if lead_llm is not None and alt_llm is not None and (abs(lead_llm - alt_llm) > 0.01):
            parts.append(f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}")
        else:
            lead_h = S__AgentCore._coerce_optional_float(leader.get('heuristic_score'))
            alt_h = S__AgentCore._coerce_optional_float(alt.get('heuristic_score'))
            if lead_h is None or alt_h is None:
                try:
                    lead_h = round(S__AgentCore._heuristic_score(leader, query), 1)
                    alt_h = round(S__AgentCore._heuristic_score(alt, query), 1)
                except Exception:
                    lead_h = alt_h = None
            if lead_h is not None and alt_h is not None and (abs(lead_h - alt_h) > 0.01):
                parts.append(f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}")
        keywords_str = str(spec.get('keywords') or query)
        qtoks = {w for w in re.findall('\\b\\w+\\b', keywords_str.lower()) if len(w) > 1 and w not in S_RANK_STOPWORDS}
        if qtoks:
            lead_words = set(re.findall('\\b\\w+\\b', str(leader.get('title', '')).lower()))
            alt_words = set(re.findall('\\b\\w+\\b', str(alt.get('title', '')).lower()))
            lead_only = sorted(qtoks & lead_words - alt_words)
            if lead_only:
                parts.append(f"its title carries query term(s) {lead_only} that the alternative's title omits")
        pr_raw = spec.get('price_range')
        if pr_raw:
            lo, hi = S__AgentCore._parse_price_opt(str(pr_raw))
            lp = S__AgentCore._coerce_optional_float(leader.get('price'))
            ap = S__AgentCore._coerce_optional_float(alt.get('price'))
            if lp is not None and ap is not None:
                if hi is not None and ap > hi and (lp <= hi):
                    parts.append(f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range")
                elif lo is not None and lp >= lo and (ap < lo):
                    parts.append(f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum")
        if not parts:
            lp = S__AgentCore._coerce_optional_float(leader.get('price'))
            ap = S__AgentCore._coerce_optional_float(alt.get('price'))
            if lp is not None and ap is not None and (abs(lp - ap) > 0.01):
                parts.append(f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool")
            else:
                parts.append("the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords")
        return '; '.join(parts)

    @staticmethod
    def _m_clause_compare_single(leader: dict, alternatives: list, query: str='', spec: dict | None=None) -> str:
        if not leader or not alternatives:
            return ''
        alt = alternatives[0]
        reason = S__AgentCore._m_build_concrete_comparison_reason(leader, alt, query, spec)
        return f" I prefer pid={leader.get('product_id', '')} (price={leader.get('price')}) OVER pid={alt.get('product_id', '')} (price={alt.get('price')}) because {reason}."

    @staticmethod
    def _m_alt_entry_for_narration(a: dict, query: str, spec: dict | None, *, with_title: bool=True) -> dict:
        entry: dict = {'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'heuristic_score': S__AgentCore._safe_score(a, query, spec)}
        if with_title:
            entry['title'] = (a.get('title') or '')[:80]
        llm_sc = a.get('_llm_relevance_score')
        if llm_sc is not None:
            entry['_llm_relevance_score'] = llm_sc
        return entry

    @staticmethod
    def _m_top_alternatives_for_narration(leader: dict | None, pool: list, spec: dict | None, query: str, n: int=2, *, with_title: bool=True) -> list[dict]:
        if not leader or not pool:
            return []
        lead_pid = str(leader.get('product_id', '') or '')
        others = [p for p in pool if str(p.get('product_id', '') or '') != lead_pid]
        try:
            others.sort(key=lambda p: S__AgentCore._heuristic_score(p, query), reverse=True)
        except Exception:
            pass
        return [S__AgentCore._m_alt_entry_for_narration(a, query, spec, with_title=with_title) for a in others[:n]]

    @staticmethod
    def _elect_best_with_self_consistency(query_text: str, candidates: list, details: dict[str, dict], *, only_product_type: bool) -> dict | None:
        if not candidates:
            return None
        cap_slice = candidates[:S_PRODUCT_TASK_SHORTLIST]
        first_pick = S__AgentCore._elect_best(query_text, cap_slice, details, only_product_type=only_product_type, max_candidates=S_PRODUCT_TASK_SHORTLIST)
        if not first_pick or not S_PRODUCT_ENABLE_SELF_CONSISTENCY:
            return first_pick
        first_pid = str(first_pick.get('product_id', '') or '').strip()
        heur = sorted([(str(c.get('product_id', '') or '').strip(), S__AgentCore._composite_score(c, query_text, details.get(str(c.get('product_id', '') or '').strip()), None)) for c in cap_slice], key=lambda t: t[1], reverse=True)
        top_gap = heur[0][1] - heur[1][1] if len(heur) > 1 else 10.0
        if top_gap >= S_PRODUCT_SELF_CONSISTENCY_GAP:
            return first_pick
        second_pick = S__AgentCore._elect_best(query_text, list(reversed(cap_slice)), details, only_product_type=only_product_type, max_candidates=S_PRODUCT_TASK_SHORTLIST)
        if not second_pick:
            return first_pick
        if str(second_pick.get('product_id', '') or '').strip() == first_pid:
            s1 = float(first_pick.get('_llm_relevance_score', 0))
            s2 = float(second_pick.get('_llm_relevance_score', 0))
            first_pick['_llm_relevance_score'] = min(10.0, s1 + 0.5 * s2 / 10.0)
            return first_pick
        sc1 = float(first_pick.get('_llm_relevance_score', 0))
        sc2 = float(second_pick.get('_llm_relevance_score', 0))
        return first_pick if sc1 >= sc2 else second_pick

    @staticmethod
    def _m_product_pick_best(query_text: str, pool: list[dict], spec: dict) -> dict | None:
        if not pool:
            return None
        ranked = sorted(pool, key=lambda p: S__AgentCore._composite_score(p, query_text, None, spec), reverse=True)[:S_PRODUCT_TASK_SHORTLIST]
        pids = [str(p.get('product_id', '') or '') for p in ranked if p.get('product_id')]
        details = S__AgentCore._load_details(pids)
        heur_best = max(ranked, key=lambda p: S__AgentCore._composite_score(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))
        chosen = S__AgentCore._elect_best_with_self_consistency(query_text, ranked, details, only_product_type=bool(spec.get('only_product_type', False)))
        if chosen is None:
            return heur_best
        try:
            jscore = float(chosen.get('_llm_relevance_score', 0) or 0.0)
        except (TypeError, ValueError):
            jscore = 0.0
        if jscore < S_LOW_JUDGE_SCORE:
            return heur_best
        return chosen

    @staticmethod
    def _build_find_params(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
        p: dict[str, Any] = {'q': quote_plus(query), 'page': page}
        if shop_id:
            p['shop_id'] = shop_id
        if price:
            p['price'] = price
        if sort and sort != 'default':
            p['sort'] = sort
        svc = S__AgentCore._normalise_service(service)
        if svc:
            p['service'] = svc
        return p

    @staticmethod
    def _do_search(params: dict[str, Any]) -> list[S_ListingRow]:
        return S__search_transport.get('/search/find_product', params) or []

    @staticmethod
    def _spec_query_term(spec: S_SpecEntry) -> str:
        return spec.get('q') or spec.get('keywords') or S_DEFAULT_QUERY

    @staticmethod
    def _spec_price(spec: S_SpecEntry, *, include_price: bool, price_override: str | None=None) -> str | None:
        if price_override is not None:
            return price_override
        return spec.get('price') or spec.get('price_range') if include_price else None

    @staticmethod
    def _search_spec(spec: S_SpecEntry, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[S_ListingRow]:
        price_filter = S__AgentCore._spec_price(spec, include_price=include_price)
        service_filter = None if omit_service_from_api else spec.get('service')
        q = S__AgentCore._spec_query_term(spec)
        return [row for pg in (1, 2) for row in S__AgentCore._do_search(S__AgentCore._build_find_params(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]

    @staticmethod
    def _search_spec_in_shop_limited(spec: S_SpecEntry, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[S_ListingRow]:
        search_params = S__AgentCore._build_find_params(S__AgentCore._spec_query_term(spec), page=page, shop_id=str(shop_id), price=S__AgentCore._spec_price(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
        batch = S__AgentCore._do_search(search_params)
        deduped = S__AgentCore._deduplicate(batch or [])
        return deduped[:limit]

    @staticmethod
    def _ranked_shop_ids_from_pairs(spec_pairs: list[tuple[S_ListingRow, float]], max_shops: int) -> list[str]:
        return S__AgentCore._top_shop_ids_by_score(spec_pairs, max_shops)

    @staticmethod
    def _top_shop_ids_by_score(spec_pairs: list[tuple[S_ListingRow, float]], k: int) -> list[str]:
        shop_best: dict[str, float] = {}
        for prod, sc in spec_pairs:
            sid = str(prod.get('shop_id') or '').strip()
            if sid:
                prev = shop_best.get(sid, float('-inf'))
                if float(sc) > prev:
                    shop_best[sid] = float(sc)
        ordered = sorted(shop_best.items(), key=lambda kv: (-kv[1], kv[0]))
        return [sid for sid, _ in ordered[:max(0, int(k))]]

    @staticmethod
    def _spec_has_shop_hit(spec: S_SpecEntry, shop_id: str) -> bool:
        return any((S__AgentCore._search_spec_in_shop_limited(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))

    @staticmethod
    def _gather_cross_pool_per_shop_cap(spec: S_SpecEntry, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[S_ListingRow]:
        if not shop_ids or total_cap <= 0:
            return []
        seen_ids: set[str] = set()
        pool: list[S_ListingRow] = []
        for sid in shop_ids:
            remaining = max(0, total_cap - len(pool))
            limit = min(per_shop, remaining)
            if limit <= 0:
                break
            batch = S__AgentCore._search_spec_in_shop_limited(spec, sid, page=1, limit=limit)
            if not batch:
                batch = S__AgentCore._search_spec_in_shop_limited(spec, sid, page=1, limit=limit, omit_service_from_api=True)
            for row in batch or []:
                pid = str(row.get('product_id') or '').strip()
                if not pid or pid in seen_ids:
                    continue
                seen_ids.add(pid)
                pool.append(row)
                if len(pool) >= total_cap:
                    return pool
        return pool

    @staticmethod
    def _order_rank_sum_two(specs: list[S_SpecEntry], i: int, j: int) -> int:
        a = S__AgentCore._to_rank_int(specs[i].get('order'))
        b = S__AgentCore._to_rank_int(specs[j].get('order'))
        return (a or 0) + (b or 0)

    @staticmethod
    def _dedupe_spec_pairs_by_shop(pairs: list[tuple[S_ListingRow, float]]) -> list[tuple[S_ListingRow, float]]:
        best_by_shop: dict[str, tuple[S_ListingRow, float]] = {}
        for prod, sc in pairs:
            sid = str(prod.get('shop_id') or '').strip()
            if not sid:
                continue
            current = best_by_shop.get(sid)
            if current is None or float(sc) > current[1]:
                best_by_shop[sid] = (prod, float(sc))
        return list(best_by_shop.values())

    @staticmethod
    def _two_spec_top_shop_ids(spec_pairs: list[tuple[S_ListingRow, float]], k: int) -> list[str]:
        return S__AgentCore._top_shop_ids_by_score(spec_pairs, k)

    @staticmethod
    def _gather_cross_spec_pool_in_shops(spec: S_SpecEntry, shop_ids: list[str], cap: int) -> list[S_ListingRow]:
        if not shop_ids or cap <= 0:
            return []
        per_shop = max(1, cap // len(shop_ids))
        seen_ids: set[str] = set()
        pool: list[S_ListingRow] = []
        for sid in shop_ids:
            batch = S__AgentCore._search_spec_in_shop_limited(spec, sid, page=1, limit=per_shop)
            if not batch:
                batch = S__AgentCore._search_spec_in_shop_limited(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
            for row in batch or []:
                pid = str(row.get('product_id') or '').strip()
                if not pid or pid in seen_ids:
                    continue
                seen_ids.add(pid)
                pool.append(row)
                if len(pool) >= cap:
                    return pool
        return pool

    @staticmethod
    def _spec_to_query(product: dict, *, include_price: bool=True) -> dict[str, Any]:
        kw = product.get('keywords', 'product')
        svc = product.get('service')
        q = kw + (' only' if not svc and bool(product.get('only_product_type')) else '')
        p: dict[str, Any] = {'q': q}
        if include_price and product.get('price_range'):
            p['price'] = product['price_range']
        if svc:
            p['service'] = svc
        return p

    @staticmethod
    def _voucher_ceiling(voucher: dict) -> float | None:
        dtype = voucher.get('discount_type', 'percentage')
        dval = float(voucher.get('discount_value', 0))
        min_req = float(voucher.get('threshold', 0))
        dcap = float(voucher.get('cap', 0))
        budget = float(voucher.get('budget', 0))
        if dtype == 'fixed':
            raw = budget + dval
            return min_req if raw <= min_req else raw
        rate = dval / 100.0 if dval > 1 else dval
        if not 0 < rate < 1:
            return None
        raw_gross = budget / (1 - rate)
        capped_gross = budget + dcap
        ceiling = capped_gross if dcap > 0 and raw_gross > capped_gross else raw_gross
        return min_req if ceiling <= min_req else ceiling

    @staticmethod
    def _numeric_product_price(product: S_ListingRow) -> float | None:
        try:
            v = product.get('price')
            if v is None:
                return None
            x = float(v)
            if x != x or x < 0:
                return None
            return x
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _complement_voucher_price_window(other_spec: S_SpecEntry, anchor_price: float, threshold: float, allowed_total: float) -> tuple[float, float] | None:
        v_lo, v_hi = (max(0.0, threshold - anchor_price), allowed_total - anchor_price)
        if v_hi < v_lo - 1e-09:
            return None
        orig_lo, orig_hi = S__AgentCore._parse_price_opt(other_spec.get('price_range'))
        lo = max(v_lo, orig_lo) if orig_lo is not None else v_lo
        hi = min(v_hi, orig_hi) if orig_hi is not None else v_hi
        return (lo, hi) if lo <= hi + 1e-09 else None

    @staticmethod
    def _intersect_spec_price_with_budget_cap(spec: S_SpecEntry, cap_hi: float) -> tuple[float, float] | None:
        if cap_hi < 0:
            return None
        orig_lo, orig_hi = S__AgentCore._parse_price_opt(spec.get('price_range'))
        lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
        hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
        return (lo, hi) if lo <= hi + 1e-09 else None

    @staticmethod
    def _price_lo_hi_to_find_str(lo: float, hi: float) -> str:
        return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

    @staticmethod
    def _hits_in_price_window(hits: list[S_ListingRow], lo: float, hi: float) -> list[S_ListingRow]:
        return [p for p in hits if (pr := S__AgentCore._numeric_product_price(p)) is not None and lo - 1e-09 <= pr <= hi + 1e-09]

    @staticmethod
    def _pid_list(rows: list) -> list[str]:
        return S__AgentCore._unique_nonempty_ids([str(rec.get('product_id', '')) for rec in rows or [] if isinstance(rec, dict)])

    @staticmethod
    def _merged_pids(id_lists: list[list[str]]) -> list[str]:
        flat = (str(v).strip() for grp in id_lists or [] for v in grp or [])
        return S__AgentCore._unique_nonempty_ids(list(flat))

    @staticmethod
    def _to_rank_int(value: object) -> int | None:
        if value is None or isinstance(value, bool):
            return None
        if isinstance(value, (int, float)):
            n = int(value)
            return n if n >= 1 else None
        text = str(value).strip().lower()
        if not text:
            return None
        m = re.match('^(\\d+)', text)
        return int(m.group(1)) if m else None

    @staticmethod
    def _richness_rank(spec: S_SpecEntry) -> int:
        rank = S__AgentCore._to_rank_int(spec.get('order'))
        return S__RICHNESS_SENTINEL if rank is None else rank

    @staticmethod
    def _gather_result_ids(find_results: list[dict]) -> list[str]:
        all_pids = [str(prod.get('product_id', '')).strip() for resp in find_results or [] for prod in resp.get('result') or []]
        return S__AgentCore._unique_nonempty_ids(all_pids)

    @staticmethod
    def _clip_band(floor: float, ceiling: float, price_range: str | None) -> tuple[float, float] | None:
        if ceiling < floor:
            return None
        parsed_lo, parsed_hi = S__AgentCore._parse_price_opt(price_range)
        lo = floor if parsed_lo is None else max(floor, parsed_lo)
        hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
        if hi < lo:
            return None
        return (lo, hi)

    @staticmethod
    def _probe_edges(products: list, allowed_total: float) -> tuple[list[float], list[float], list]:
        return S__AgentCore._probe_edges_base(products, allowed_total, shop_id=None)

    @staticmethod
    def _probe_edges_base(products: list, allowed_total: float, *, shop_id: str | None) -> tuple[list[float], list[float], list]:
        minima: list[float] = []
        maxima: list[float] = []
        calls: list = []
        scoped_shop_id = str(shop_id) if shop_id is not None else None
        price_window = f'1-{allowed_total:.0f}'
        for spec in products:
            params = S__AgentCore._spec_to_query(spec, include_price=False)
            scoped_params = dict(params)
            if scoped_shop_id is not None:
                scoped_params['shop_id'] = scoped_shop_id
            for sort_key, output in (('priceasc', minima), ('pricedesc', maxima)):
                response = S__AgentCore._call_api('find_product', {**scoped_params, 'price': price_window, 'sort': sort_key, 'page': 1})
                calls.append(response)
                first_hit = (response.get('result') or [None])[0]
                output.append(float(first_hit.get('price', 0)) if first_hit else 0.0)
        return (minima, maxima, calls)

    @staticmethod
    def _probe_edges_shop(products: list, allowed_total: float, shop_id: str) -> tuple[list[float], list[float], list]:
        return S__AgentCore._probe_edges_base(products, allowed_total, shop_id=shop_id)

    @staticmethod
    def _product_task_floor_ceiling(primary: dict) -> tuple[tuple[float, float] | None, list]:
        minima, maxima, probe_calls = S__AgentCore._probe_edges_base([primary], S__PRODUCT_TASK_PROBE_CAP, shop_id=None)
        mn = float(minima[0]) if minima else 0.0
        mx = float(maxima[0]) if maxima else mn
        if mx < mn:
            mn, mx = (mx, mn)
        band = S__AgentCore._clip_band(mn, mx, primary.get('price_range'))
        if band is not None:
            fl, ci = band
            S_logger.info('_product_task_floor_ceiling: floor=%.4f ceiling=%.4f (probe_min=%.4f probe_max=%.4f, parsed_price_range=%r, source=_clip_band)', fl, ci, mn, mx, primary.get('price_range'))
            return (band, probe_calls)
        if mx > mn:
            S_logger.info('_product_task_floor_ceiling: floor=%.4f ceiling=%.4f (probe_min=%.4f probe_max=%.4f, source=probe_span_no_clip)', mn, mx, mn, mx)
            return ((mn, mx), probe_calls)
        po_lo, po_hi = S__AgentCore._parse_price_opt(primary.get('price_range'))
        if po_lo is not None or po_hi is not None:
            lo = float(po_lo or 0.0)
            hi = float(po_hi or max(lo, S__PRODUCT_TASK_PROBE_CAP))
            if hi >= lo - 1e-09:
                S_logger.info('_product_task_floor_ceiling: floor=%.4f ceiling=%.4f (source=parsed_price_range_only)', lo, hi)
                return ((lo, hi), probe_calls)
        S_logger.info('_product_task_floor_ceiling: no usable floor/ceiling (probe_min=%.4f probe_max=%.4f)', mn, mx)

    @staticmethod
    def _find_product_page1_in_price_band(primary: dict, lo: float, hi: float, *, limit: int=10) -> tuple[list[S_ListingRow], dict]:
        if hi < lo:
            lo, hi = (hi, lo)
        search_params = S__AgentCore._spec_to_query(primary, include_price=False)
        search_params['price'] = S__AgentCore._price_lo_hi_to_find_str(lo, hi)
        response = S__AgentCore._call_api('find_product', {**search_params, 'page': 1})
        seen_ids: set[str] = set()
        picked: list[S_ListingRow] = []
        for row in response.get('result') or []:
            pid = str(row.get('product_id', '')).strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            picked.append(row)
            if len(picked) >= limit:
                break
        return (picked, response)

    @staticmethod
    def _fetch_band_hits(spec: dict, floor: float, ceiling: float, limit: int=20) -> tuple[list, list]:
        return S__AgentCore._fetch_band_hits_base(spec, floor, ceiling, limit=limit, shop_id=None)

    @staticmethod
    def _fetch_shop_band_hits(spec: dict, floor: float, ceiling: float, shop_id: str, limit: int=20) -> tuple[list, list]:
        return S__AgentCore._fetch_band_hits_base(spec, floor, ceiling, limit=limit, shop_id=shop_id)

    @staticmethod
    def _fetch_band_hits_base(spec: dict, floor: float, ceiling: float, *, limit: int, shop_id: str | None) -> tuple[list, list]:
        qp = S__AgentCore._spec_to_query(spec, include_price=False)
        qp['price'] = f'{floor:.0f}-{ceiling:.0f}'
        if shop_id is not None:
            qp['shop_id'] = str(shop_id)
        hits: list[dict] = []
        seen: set[str] = set()
        calls: list = []
        for pg in (1, 2):
            resp = S__AgentCore._call_api('find_product', {**qp, 'page': pg})
            calls.append(resp)
            for product in resp.get('result') or []:
                pid = str(product.get('product_id', ''))
                if pid and pid not in seen:
                    seen.add(pid)
                    hits.append(product)
                    if len(hits) >= limit:
                        return (hits, calls)
        return (hits, calls)

    @staticmethod
    def _marginal_band(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], price_range: str | None) -> tuple[float, float] | None:
        other_indices = [idx for idx in range(n_specs) if idx != sidx]
        max_other_sum = sum((maxima[idx] for idx in other_indices))
        min_other_sum = sum((minima[idx] for idx in other_indices))
        floor_raw = max(0.0, threshold - max_other_sum)
        ceiling_raw = allowed_total - min_other_sum
        return S__AgentCore._clip_band(floor_raw, ceiling_raw, price_range)

    @staticmethod
    def _swap_pair_list(pool: dict, floor_score: float) -> list[tuple[dict, float]]:
        filtered = pool.get('filtered')
        if filtered:
            return list(filtered)
        scored = pool.get('scored')
        if scored:
            eligible = []
            for prod, score in scored:
                if score >= floor_score:
                    eligible.append((prod, score))
            return eligible if eligible else list(scored)
        raw_rows = pool.get('raw') or []
        return [(dict(row), 0.0) for row in raw_rows]

    @staticmethod
    def _init_picks(pools: list[dict | None]) -> list[dict] | None:
        picks: list[dict] = []
        for pool in pools:
            if pool is None:
                return None
            raw_pool = pool.get('raw')
            if not raw_pool:
                return None
            filtered = pool.get('filtered')
            if filtered:
                best_product, best_score = max(filtered, key=lambda pair: pair[1])
                chosen = dict(best_product)
                chosen['_llm_relevance_score'] = float(best_score)
                picks.append(chosen)
                continue
            first = dict(raw_pool[0])
            first_pid = str(first.get('product_id', '')).strip()
            scored_rows = pool.get('scored') or []
            matching_score = next((float(score) for prod, score in scored_rows if str(prod.get('product_id', '')).strip() == first_pid), 0.0)
            first['_llm_relevance_score'] = matching_score
            picks.append(first)
        return picks

    @staticmethod
    def _swap_cheaper(products: list[dict], pools: list[dict], picks: list[dict], floor_score: float, swap_delta: float) -> tuple[int, dict, float] | None:
        swap_candidates: list[tuple[float, float, int, dict]] = []
        for sidx, pool in enumerate(pools):
            current_pick = picks[sidx]
            current_pid = str(current_pick.get('product_id', ''))
            current_price = float(current_pick.get('price', 0) or 0)
            alternatives = S__AgentCore._swap_pair_list(pool, floor_score)
            for alt_product, alt_score in alternatives:
                alt_pid = str(alt_product.get('product_id', ''))
                if not alt_pid or alt_pid == current_pid:
                    continue
                alt_price = float(alt_product.get('price', 0) or 0)
                if alt_price > current_price - swap_delta:
                    continue
                richness = S__AgentCore._to_rank_int(products[sidx].get('order'))
                richness_score = float(sidx + 1000) if richness is None else float(richness)
                swap_candidates.append((float(alt_score), richness_score, sidx, dict(alt_product)))
        if not swap_candidates:
            return None
        swap_candidates.sort(key=lambda item: (item[0], -item[1], item[2]))
        best_score, _best_richness, best_idx, best_product = swap_candidates[0]
        return (best_idx, best_product, best_score)

    @staticmethod
    def _build_margin_pools(products: list[dict], n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], query: str, floor_score: float, *, shop_id: str | None=None) -> tuple[list[dict | None], list]:
        all_calls: list = []
        pools: list[dict | None] = []
        for sidx in range(n_specs):
            spec = products[sidx]
            band = S__AgentCore._marginal_band(sidx, n_specs, threshold, allowed_total, minima, maxima, spec.get('price_range'))
            if band is None:
                pools.append(None)
                continue
            search_q = spec.get('query') or spec.get('keywords') or query
            if shop_id:
                hits, calls = S__AgentCore._fetch_shop_band_hits(spec, band[0], band[1], shop_id, limit=20)
            else:
                hits, calls = S__AgentCore._fetch_band_hits(spec, band[0], band[1], limit=20)
            all_calls.extend(calls)
            if not hits:
                pools.append(None)
                continue
            pids = [str(p.get('product_id', '')) for p in hits if p.get('product_id')]
            details = S__AgentCore._load_details(pids)
            scored_raw = S__AgentCore._score_listings(search_q, hits, details, only_product_type=bool(spec.get('only_product_type', False)))
            scored_pairs: list[tuple[dict, float]] = []
            for pr, sc in scored_raw:
                row = dict(pr)
                row['_llm_relevance_score'] = float(sc)
                scored_pairs.append((row, float(sc)))
            filtered_pairs = [(p, s) for p, s in scored_pairs if s >= floor_score]
            pools.append({'scored': scored_pairs, 'filtered': filtered_pairs, 'raw': [dict(x) for x in hits], 'band': {'floor': float(band[0]), 'ceiling': float(band[1])}})
        return (pools, all_calls)

    @staticmethod
    def _pick_by_relevance(products: Sequence[S_ListingRow], query_text: str, *, prefer_cheaper: bool=False, exclude_ids: set[str] | None=None) -> S_ListingRow | None:
        if not products:
            return None
        if exclude_ids:
            products = [p for p in products if str(p.get('product_id', '')) not in exclude_ids]
        if not products:
            return None
        by_score = sorted(products, key=lambda p: S__AgentCore._heuristic_score(p, query_text), reverse=True)
        top = by_score[:S_POOL_LIMIT]
        S_logger.info('===================Top Candidates: %s=======================', top)
        details = S__AgentCore._load_details([str(p.get('product_id', '')) for p in top if p.get('product_id')])

        def _score_one(p: S_ListingRow) -> float:
            s = S__AgentCore._heuristic_score(p, query_text, details.get(str(p.get('product_id', ''))))
            if prefer_cheaper:
                s -= (p.get('price', 0) or 0) / S_PRICE_DIVISOR
            return s
        scored = [(p, _score_one(p)) for p in top]
        if not scored:
            return None
        best_score = max((s for _, s in scored))
        tied = [p for p, s in scored if s == best_score]
        if len(tied) >= 2:
            return max(tied, key=lambda p: p.get('sold_count', 0) or 0)
        return tied[0]

    @staticmethod
    def _heuristic_top(products: list, query_text: str, top_count: int=10, prefer_cheaper: bool=False, parsed_spec: dict=None) -> dict | None:
        if not products:
            return None
        parsed = parsed_spec or {}
        top = sorted(products, key=lambda item: S__AgentCore._composite_score(item, query_text, parsed_spec=parsed), reverse=True)[:top_count]
        pids = [str(item.get('product_id', '')) for item in top if item.get('product_id')]
        details = S__AgentCore._load_details(pids)
        if not top:
            return None
        llm_choice = S__AgentCore._elect_best(query_text, top, details, only_product_type=bool(parsed.get('only_product_type', False)))
        S_logger.info('llm_choice: %s', llm_choice)
        if llm_choice is not None:
            return llm_choice
        return max(top, key=lambda item: S__AgentCore._composite_score(item, query_text, details.get(str(item.get('product_id', ''))), parsed_spec=parsed))

    @staticmethod
    def _index_by_shop(broad_results: Sequence[Sequence[S_ListingRow]]) -> dict[str, dict[int, list[S_ListingRow]]]:
        index: dict[str, dict[int, list[S_ListingRow]]] = defaultdict(lambda: defaultdict(list))
        for idx, products in enumerate(broad_results):
            for prod in products:
                sid = str(prod.get('shop_id', ''))
                if sid:
                    index[sid][idx].append(prod)
        return index

    @staticmethod
    def _filter_spec_floor(spec_scored: list[list[tuple[S_ListingRow, float]]], floor: float) -> list[list[tuple[S_ListingRow, float]]]:

        def _flt(row: list[tuple[S_ListingRow, float]]) -> list[tuple[S_ListingRow, float]]:
            thr = float(floor)
            return [(p, float(sc)) for p, sc in row if float(sc) >= thr]
        return [_flt(row) for row in spec_scored]

    @staticmethod
    def _any_shop_covers_n_minus_one_specs(shop_coverage: dict[str, dict[int, list[S_ListingRow]]], n_specs: int) -> bool:
        return any((len(cov) == n_specs - 1 for cov in shop_coverage.values()))

    @staticmethod
    def _svc_ok(product: S_ListingRow, service_spec: str | None) -> bool:
        if not service_spec:
            return True
        required = {s.strip() for s in str(service_spec).split(',') if s.strip()}
        if not required:
            return True
        offered = set(product.get('service') or []) if isinstance(product.get('service'), list) else set()
        return required.issubset(offered)

    @staticmethod
    def _filter_by_svc(products: Sequence[S_ListingRow], spec: S_SpecEntry) -> list[S_ListingRow]:
        svc = spec.get('service')
        return [p for p in products if S__AgentCore._svc_ok(p, svc)] if svc else list(products)

    @staticmethod
    def _sort_shops(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[S_ListingRow]]], specs: list[S_SpecEntry], query: str) -> list[str]:

        def _best_spec_score(candidates: list[S_ListingRow], spec: S_SpecEntry) -> float:
            if not candidates:
                return 0.0
            search_q = spec.get('query') or spec.get('keywords') or query
            return max((S__AgentCore._heuristic_score(p, str(search_q)) for p in candidates), default=0.0)

        def _score_store(store_id: str) -> float:
            spec_pools = shop_coverage.get(store_id) or {}
            return sum((_best_spec_score(spec_pools.get(spec_idx, []), spec) for spec_idx, spec in enumerate(specs)))
        ranked = [(store_id, _score_store(store_id)) for store_id in shop_ids]
        ranked.sort(key=lambda pair: (-pair[1], pair[0]))
        return [store_id for store_id, _ in ranked]

    @staticmethod
    def _choose_shop_llm(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[S_ListingRow]]], specs: list[S_SpecEntry], query: str) -> tuple[str | None, dict[int, dict]]:

        def _choose_for_shop_spec(shop_id: str, sidx: int, spec: S_SpecEntry) -> tuple[float, dict] | None:
            products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
            if not products:
                return None
            search_q = spec.get('query') or spec.get('keywords') or query
            pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
            details = S__AgentCore._load_details(pids)
            chosen = S__AgentCore._elect_best(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)), model=S_BACKUP_LLM_)
            if chosen:
                sc = float(chosen.get('_llm_relevance_score', 0))
                return (sc, {'product_id': str(chosen.get('product_id', '')), 'reason': chosen.get('_llm_reason', ''), 'score': sc})
            return (0.0, {'product_id': str(products[0].get('product_id', '')), 'reason': '', 'score': 0.0})
        best_shop: str | None = None
        best_total: float = -1.0
        best_chosen: dict[int, dict] = {}
        for shop_id in shop_ids:
            total_score = 0.0
            chosen_for_shop: dict[int, dict] = {}
            for sidx, spec in enumerate(specs):
                picked = _choose_for_shop_spec(shop_id, sidx, spec)
                if picked is None:
                    continue
                sc, payload = picked
                total_score += sc
                chosen_for_shop[sidx] = payload
            if total_score > best_total:
                best_total = total_score
                best_shop = shop_id
                best_chosen = chosen_for_shop
        S_logger.info('_choose_shop_llm: winner=%s total_score=%.1f chosen=%s', best_shop, best_total, best_chosen)
        return (best_shop, best_chosen)

    @staticmethod
    def _deepest_spec(spec_indices: list[int], specs: list[S_SpecEntry]) -> int:

        def _raw(spec: S_SpecEntry) -> tuple[float, int, int]:
            kw_count = len((spec.get('keywords') or '').split())
            price_score = 0.0
            pr = spec.get('price_range') or ''
            if pr and '-' in pr:
                parts = pr.split('-', 1)
                lo, hi = (parts[0].strip(), parts[1].strip())
                price_score = 1.5 if lo and hi else 1.0
            svc_count = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])
            return (price_score, kw_count, svc_count)
        raw = {idx: _raw(specs[idx]) for idx in spec_indices}
        max_kw = max((v[1] for v in raw.values()))
        max_svc = max((v[2] for v in raw.values()))
        final: dict[int, float] = {}
        for idx, (ps, kc, sc) in raw.items():
            score = ps
            if kc == max_kw:
                score += 1.0
            if sc == max_svc:
                score += 1.0
            final[idx] = score
        max_score = max(final.values())
        winners = [idx for idx, sv in final.items() if sv == max_score]
        return min(winners, key=lambda i: (S__AgentCore._richness_rank(specs[i]), i))

    @staticmethod
    def _select_in_shop(spec: S_SpecEntry, shop_id: str, query: str) -> S_ListingRow | None:
        products = S__AgentCore._search_spec(spec, shop_id=shop_id)
        if not products:
            products = S__AgentCore._search_spec(spec, shop_id=shop_id, omit_service_from_api=True)
        if not products:
            return None
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = S__AgentCore._load_details(pids)
        search_q = spec.get('query') or spec.get('keywords') or query
        best = S__AgentCore._elect_best(search_q, products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=S_BACKUP_LLM_)
        return best if best is not None else products[0] if products else None

    @staticmethod
    def _select_in_shop_empty_relaxed(spec: S_SpecEntry, shop_id: str, query: str) -> S_ListingRow | None:
        products = S__AgentCore._search_spec(spec, shop_id=shop_id)
        if not products:
            products = S__AgentCore._search_spec(spec, shop_id=shop_id, omit_service_from_api=True)
        if not products:
            kw_full = str(spec.get('keywords') or spec.get('q') or '')
            words = kw_full.split()
            for trimmed in (' '.join(words[:2]), words[0] if words else ''):
                if trimmed and trimmed != kw_full:
                    relax_spec = dict(spec)
                    relax_spec['keywords'] = trimmed
                    relax_spec['q'] = trimmed
                    products = S__AgentCore._search_spec(relax_spec, shop_id=shop_id, omit_service_from_api=True)
                    if products:
                        break
        if not products:
            return None
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = S__AgentCore._load_details(pids)
        search_q = spec.get('query') or spec.get('keywords') or query
        best = S__AgentCore._elect_best(str(search_q), products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=S_BACKUP_LLM_)
        return best if best is not None else products[0] if products else None

    @staticmethod
    def _shop_empty_effective_scored_and_coverage(spec_scored_full: list[list[tuple[S_ListingRow, float]]], score_floor: float) -> tuple[list[list[tuple[S_ListingRow, float]]], dict[str, dict[int, list[S_ListingRow]]]]:
        filtered = [[(p, float(s)) for p, s in scored if float(s) >= score_floor] for scored in spec_scored_full]
        if any((len(bucket) == 0 for bucket in filtered)):
            filtered = [list(scored) for scored in spec_scored_full]
        broad = [[p for p, _ in row] for row in filtered]
        return (filtered, S__AgentCore._index_by_shop(broad))

    @staticmethod
    def _shop_empty_attempt_partial_coverage(specs: list[S_SpecEntry], spec_scored: list[list[tuple[S_ListingRow, float]]], shop_coverage: dict[str, dict[int, list[S_ListingRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
        partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == n_specs - 1}
        if not partial:
            return (None, {})
        pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for p, sc in scored}

        def _shop_total(cov: dict[int, list[S_ListingRow]]) -> float:
            total = 0.0
            for _idx, prods in cov.items():
                total += max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in prods), default=0.0)
            return total
        shop_scores = {sid: _shop_total(cov) for sid, cov in partial.items()}
        max_score = max(shop_scores.values())
        best_shops = sorted((sid for sid, s in shop_scores.items() if s == max_score))
        winner = best_shops[0]
        coverage = partial[winner]
        covered = set(coverage.keys())
        missing_idx = next((i for i in range(n_specs) if i not in covered))
        pids: list[str | None] = [None] * n_specs
        for idx in covered:
            shop_pids = {str(p.get('product_id', '')) for p in coverage[idx]}
            best_p = next((p for p, _ in spec_scored[idx] if str(p.get('product_id', '')) in shop_pids), coverage[idx][0] if coverage[idx] else None)
            if best_p:
                pids[idx] = str(best_p.get('product_id', ''))
        best_missing = S__AgentCore._select_in_shop_empty_relaxed(specs[missing_idx], winner, query)
        if not best_missing:
            return (None, {})
        pids[missing_idx] = str(best_missing.get('product_id', ''))
        if not all((pid is not None for pid in pids)):
            return (None, {})
        ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
        return (pids, ctx)

    @staticmethod
    def _shop_empty_fallback_anchor_resolution(specs: list[S_SpecEntry], spec_scored_full: list[list[tuple[S_ListingRow, float]]], query: str, n_specs: int, *, max_anchor_shops: int=S_EMPTY_SHOP_ANCHOR_CAP) -> tuple[list[str] | None, dict]:
        spec_scored, shop_cov_empty = S__AgentCore._shop_empty_effective_scored_and_coverage(spec_scored_full, float(S_SHOP_SCORE_MIN))
        if n_specs >= 3:
            pids, ctx = S__AgentCore._shop_empty_attempt_partial_coverage(specs, spec_scored, shop_cov_empty, query, n_specs)
            if pids:
                return (pids, ctx)
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return (None, {})
        top_by_spec = S__AgentCore._global_top_products(spec_scored, global_max)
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
            winning_idx = S__AgentCore._deepest_spec(top_spec_indices, specs)
            resolution_mode = 3
            tie_note = f'Top score {global_max:.1f} tied across specs {top_spec_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
        ranked_anchors = S__AgentCore._order_anchor_pool(spec_scored, n_specs, max_anchor_shops)
        if not ranked_anchors:
            return (None, {})
        for attempt_num, (_score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
            if S__AgentCore._budget_sec_left() < S_ANCHOR_TIMEOUT_SEC:
                break
            anchor_shop_id = str(anchor.get('shop_id', ''))
            if not anchor_shop_id:
                continue
            out_pids: list[str | None] = [None] * n_specs
            out_pids[anchor_spec_idx] = str(anchor.get('product_id', ''))
            filled_specs: list[dict] = []
            anchor_ok = True
            for i in range(n_specs):
                if i == anchor_spec_idx:
                    continue
                best = S__AgentCore._select_in_shop_empty_relaxed(specs[i], anchor_shop_id, query)
                if not best:
                    anchor_ok = False
                    break
                out_pids[i] = str(best.get('product_id', ''))
                filled_specs.append({'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': str(best.get('_llm_reason', '') or '')})
            if anchor_ok and all((pid is not None for pid in out_pids)):
                ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop_id}, 'filled_specs': filled_specs}
                return (out_pids, ctx)
        return (None, {})

    @staticmethod
    def _partial_coverage_resolve(specs: list[S_SpecEntry], spec_scored: list[list[tuple[S_ListingRow, float]]], shop_coverage: dict[str, dict[int, list[S_ListingRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
        target = n_specs - 1
        partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == target}
        if not partial:
            return (None, {})
        pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for p, sc in scored}

        def _shop_total(cov: dict) -> float:
            return sum((max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in products), default=0.0) for products in cov.values()))
        shop_scores = {sid: _shop_total(cov) for sid, cov in partial.items()}
        max_score = max(shop_scores.values())
        winner = max(shop_scores.items(), key=lambda item: item[1])[0]
        coverage = partial[winner]
        covered = set(coverage.keys())
        missing_idx = next((i for i in range(n_specs) if i not in covered))
        resolved: list[str | None] = [None] * n_specs

        def _best_covered_pid(sidx: int) -> str | None:
            shop_pids = {str(p.get('product_id', '')) for p in coverage[sidx]}
            best = next((p for p, _ in spec_scored[sidx] if str(p.get('product_id', '')) in shop_pids), coverage[sidx][0] if coverage[sidx] else None)
            return str(best.get('product_id', '')) if best else None
        for sidx in covered:
            resolved[sidx] = _best_covered_pid(sidx)
        best_missing = S__AgentCore._select_in_shop(specs[missing_idx], winner, query)
        if not best_missing:
            return (None, {})
        resolved[missing_idx] = str(best_missing.get('product_id', ''))
        if not all((pid is not None for pid in resolved)):
            return (None, {})
        ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
        return (resolved, ctx)

    @staticmethod
    def _global_top_products(spec_scored: list[list[tuple[S_ListingRow, float]]], global_max: float) -> dict[int, list[S_ListingRow]]:
        top_by_spec: dict[int, list[S_ListingRow]] = defaultdict(list)
        for sidx, scored in enumerate(spec_scored):
            for prod, sc in scored:
                if sc >= global_max:
                    top_by_spec[sidx].append(prod)
        return top_by_spec

    @staticmethod
    def _classify_case_c(spec_scored: list[list[tuple[S_ListingRow, float]]], specs: list[S_SpecEntry]) -> int:
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return 0
        top_by_spec = S__AgentCore._global_top_products(spec_scored, global_max)
        top_indices = list(top_by_spec.keys())
        if len(top_indices) == 1:
            spec_idx = top_indices[0]
            return 1 if len(top_by_spec[spec_idx]) == 1 else 2
        return 3

    @staticmethod
    def _anchor_from_candidates(cands: list[S_ListingRow]) -> S_ListingRow:
        return cands[0] if len(cands) == 1 else min(cands, key=lambda p: p.get('price') or float('inf'))

    @staticmethod
    def _order_anchor_pool(spec_scored: list[list[tuple[S_ListingRow, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, S_ListingRow]]:
        seen_shops: set[str] = set()
        out: list[tuple[float, int, S_ListingRow]] = []

        def _push(entry: tuple[float, int, S_ListingRow]) -> None:
            if len(out) >= max_shops:
                return
            sid = str(entry[2].get('shop_id', '') or '')
            if not sid or sid in seen_shops:
                return
            seen_shops.add(sid)
            out.append(entry)
        max_depth = max((len(spec_scored[si]) for si in range(n_specs)), default=0)
        for rank in range(min(max_depth, 12)):
            for si in range(n_specs):
                if rank < len(spec_scored[si]):
                    prod, sc = spec_scored[si][rank]
                    _push((float(sc), si, prod))
                if len(out) >= max_shops:
                    return out
        return out

    @staticmethod
    def _anchor_strategy(specs: list[S_SpecEntry], spec_scored: list[list[tuple[S_ListingRow, float]]], shop_coverage: dict[str, dict[int, list[S_ListingRow]]], query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
        if max_anchor_shops is None:
            max_anchor_shops = S_ANCHOR_SHOP_LIMIT
        if n_specs >= 3:
            resolved, partial_ctx = S__AgentCore._partial_coverage_resolve(specs, spec_scored, shop_coverage, query, n_specs)
            if resolved:
                return (resolved, partial_ctx)
        use_v2 = is_shop_voucher or n_specs >= 4
        if not use_v2:
            S_logger.info('================== Failed n-1 specs coverage, trying original anchor loop ==================')
            global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
            if global_max <= 0:
                return (None, {})
            top_by_spec = S__AgentCore._global_top_products(spec_scored, global_max)
            top_indices = list(top_by_spec.keys())
            if len(top_indices) == 1:
                spec_idx = top_indices[0]
                if len(top_by_spec[spec_idx]) == 1:
                    resolution_mode = 1
                    tie_note = 'Single global top-scoring product; anchoring directly.'
                else:
                    resolution_mode = 2
                    tie_note = f'{len(top_by_spec[spec_idx])} products tied at score {global_max:.1f} in spec[{spec_idx}]; iterating shops by price/rank.'
            else:
                winning_idx = S__AgentCore._deepest_spec(top_indices, specs)
                resolution_mode = 3
                tie_note = f'Top score {global_max:.1f} tied across specs {top_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
            ranked_anchors = S__AgentCore._order_anchor_pool(spec_scored, n_specs, max_anchor_shops)
            if not ranked_anchors:
                return (None, {})
            for attempt_num, (score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
                if S__AgentCore._budget_sec_left() < S_ANCHOR_TIMEOUT_SEC:
                    S_logger.info('_anchor_strategy: deadline guard triggered at attempt %d (remaining=%.1fs)', attempt_num + 1, S__AgentCore._budget_sec_left())
                    break
                anchor_shop = str(anchor.get('shop_id', ''))
                if not anchor_shop:
                    continue
                S_logger.info('_anchor_strategy: attempt=%d resolution_mode=%d anchor spec_idx=%d product_id=%s shop_id=%s score=%.1f', attempt_num + 1, resolution_mode, anchor_spec_idx, anchor.get('product_id'), anchor_shop, score)
                resolved_loop: list[str | None] = [None] * n_specs
                resolved_loop[anchor_spec_idx] = str(anchor.get('product_id', ''))
                filled: list[dict] = []
                anchor_ok = True
                for sidx in range(n_specs):
                    if sidx == anchor_spec_idx:
                        continue
                    best = S__AgentCore._select_in_shop(specs[sidx], anchor_shop, query)
                    if not best:
                        S_logger.info('_anchor_strategy: no product for spec[%d] in shop %s (attempt %d)', sidx, anchor_shop, attempt_num + 1)
                        anchor_ok = False
                        break
                    resolved_loop[sidx] = str(best.get('product_id', ''))
                    filled.append({'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': best.get('_llm_reason', '')})
                if anchor_ok and all((pid is not None for pid in resolved_loop)):
                    ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop}, 'filled_specs': filled}
                    return (resolved_loop, ctx)
            return (None, {})
        S_logger.info('================== Failed n-1 specs coverage, trying anchor v2 (re-score top shops) ==================')
        _ANCHOR_V2_TOP_N = 5
        score_floor = S_TWO_SPEC_SCORE_FLOOR if is_shop_voucher else S_SHOP_SCORE_MIN
        best_by_shop: dict[str, float] = {}
        for scored in spec_scored:
            for prod, sc in scored:
                sid = str(prod.get('shop_id') or '').strip()
                if not sid:
                    continue
                if sc > best_by_shop.get(sid, -1.0):
                    best_by_shop[sid] = sc
        if not best_by_shop:
            return (None, {})
        ranked_shop_scores = sorted(best_by_shop.items(), key=lambda x: -x[1])
        selected_shops: list[str] = []
        cutoff_score: float | None = None
        for i, (sid, sc) in enumerate(ranked_shop_scores):
            if i < _ANCHOR_V2_TOP_N:
                selected_shops.append(sid)
                cutoff_score = sc
            elif cutoff_score is not None and sc == cutoff_score:
                selected_shops.append(sid)
            else:
                break
        S_logger.info('_anchor_strategy v2: selected %d anchor shops (top %d + ties at %.1f): %s', len(selected_shops), _ANCHOR_V2_TOP_N, cutoff_score or 0.0, selected_shops)
        if not selected_shops:
            return (None, {})
        allowed_total: float | None = None
        if voucher_budget is not None:
            _, allowed_total = voucher_budget
        anchor_search_results: list[list[S_ListingRow]] = []
        for sidx, spec in enumerate(specs):
            spec_cands: list[S_ListingRow] = []
            seen_pids: set[str] = set()
            price_override: str | None = None
            if allowed_total is not None:
                iw = S__AgentCore._intersect_spec_price_with_budget_cap(spec, allowed_total)
                if iw is not None:
                    price_override = S__AgentCore._price_lo_hi_to_find_str(iw[0], iw[1])
            for shop_id in selected_shops:
                hits = S__AgentCore._search_spec_in_shop_limited(spec, shop_id, page=1, limit=10, price_override=price_override)
                for h in hits:
                    pid = str(h.get('product_id', ''))
                    if pid and pid not in seen_pids:
                        spec_cands.append(h)
                        seen_pids.add(pid)
            anchor_search_results.append(spec_cands)
            S_logger.info('_anchor_strategy v2: spec[%d] fetched %d candidates across %d shops', sidx, len(spec_cands), len(selected_shops))
        anchor_spec_scored: list[list[tuple[S_ListingRow, float]]] = []
        for sidx, (spec, cands) in enumerate(zip(specs, anchor_search_results)):
            if not cands:
                anchor_spec_scored.append([])
                continue
            search_q = spec.get('query') or spec.get('keywords') or query
            pids = [str(p.get('product_id', '')) for p in cands if p.get('product_id')]
            details = S__AgentCore._load_details(pids)
            scored_pairs = S__AgentCore._score_listings(search_q, cands, details, only_product_type=bool(spec.get('only_product_type', False)))
            anchor_spec_scored.append(scored_pairs)
            S_logger.info('_anchor_strategy v2: spec[%d] re-scored %d candidates (no post-score filter)', sidx, len(scored_pairs))
        anchor_filtered: list[list[S_ListingRow]] = [[p for p, _ in scored] for scored in anchor_spec_scored]
        anchor_shop_cov = S__AgentCore._index_by_shop(anchor_filtered)
        anchor_full_shops = [sid for sid, cov in anchor_shop_cov.items() if len(cov) == n_specs]
        S_logger.info('_anchor_strategy v2: %d full-coverage shops after re-scoring: %s', len(anchor_full_shops), anchor_full_shops)
        if not anchor_full_shops:
            return (None, {})
        preranked = S__AgentCore._sort_shops(anchor_full_shops, anchor_shop_cov, specs, query)
        top_pool = preranked[:S_SHOP_TOP_N]
        shop_id, chosen = S__AgentCore._choose_shop_llm(top_pool, anchor_shop_cov, specs, query)
        chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
        if not (shop_id and len(chosen_ids) == n_specs):
            return (None, {})
        if voucher_budget is not None and allowed_total is not None:
            total_price = 0.0
            for sidx in range(n_specs):
                chosen_pid = chosen[sidx]['product_id']
                pool = (anchor_shop_cov.get(shop_id) or {}).get(sidx, [])
                prod = next((p for p in pool if str(p.get('product_id', '')) == chosen_pid), None)
                if prod is not None:
                    pr = S__AgentCore._numeric_product_price(prod)
                    if pr is not None:
                        total_price += pr
            if total_price > allowed_total + 1e-06:
                S_logger.info('_anchor_strategy v2: voucher total %.2f > allowed_total %.2f; rejecting shop %s', total_price, allowed_total, shop_id)
                return (None, {})
        ctx = {'resolution_mode': 5, 'anchor_shops_selected': selected_shops, 'anchor_full_shops_count': len(anchor_full_shops), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(selected_shops)} top-ranked shops selected, {len(anchor_full_shops)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx].get('reason', ''), 'score': chosen[sidx].get('score', 0.0)} for sidx in range(n_specs) if sidx in chosen]}
        return (list(chosen_ids), ctx)

    @staticmethod
    def _route_task_kind(query: str) -> str:
        q = query.lower()
        if any((sig in q for sig in ('voucher', 'budget', 'discount'))):
            return 'voucher'
        has_shop_word = 'shop' in q
        has_shop_keyword = bool(re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', q))
        if has_shop_word and (has_shop_keyword or S__RX_MULTI_SPLIT.search(query)):
            return 'shop'
        return 'product'

    @staticmethod
    def _extract_keywords_tokens(text: str) -> list[str]:
        text_lower = text.lower()
        alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in S_PARSE_STOPWORDS]
        mixed_tokens = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text_lower)
        kw_tokens = alpha_words[:6]
        for tok in mixed_tokens[:2]:
            if tok not in kw_tokens:
                kw_tokens.append(tok)
        for num_token in re.findall('(\\d+)#', text)[:2]:
            if num_token not in kw_tokens:
                kw_tokens.append(num_token)
        return kw_tokens

    @staticmethod
    def _extract_price_range(text: str) -> str | None:
        price_match = re.search('(?:greater|more|over|above|>|cost[s]?\\s+more)\\s*(?:than\\s*)?(\\d+)', text, re.I)
        if price_match:
            return f'{price_match.group(1)}-'
        range_match = re.search('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)', text, re.I)
        if range_match:
            return f'{range_match.group(1)}-{range_match.group(2)}'
        if re.search('(?:price|pesos|php|cost)', text, re.I):
            range_match2 = re.search('(\\d{1,6})\\s+(?:to|and)\\s+(\\d{1,6})', text)
            if range_match2:
                return f'{range_match2.group(1)}-{range_match2.group(2)}'
        return None

    @staticmethod
    def _extract_service_flags(text_lower: str) -> str | None:
        hits = [svc for svc, markers in S__SERVICE_SIGNAL_MAP if any((m in text_lower for m in markers))]
        return ','.join(hits) if hits else None

    @staticmethod
    def _re_spec(text: str) -> dict:
        text_lower = text.lower()
        kw_tokens = S__AgentCore._extract_keywords_tokens(text)
        keywords = ' '.join(kw_tokens) or 'product'
        return {'keywords': keywords, 'price_range': S__AgentCore._extract_price_range(text), 'service': S__AgentCore._extract_service_flags(text_lower)}

    @staticmethod
    def _regex_param_snapshot(query: str) -> dict:
        task_type = S__AgentCore._route_task_kind(query)
        product_text = S__RX_BUDGET_ANCHOR.split(query)[0].strip()
        if not product_text or len(product_text) < 15:
            product_text = query
        parts = [p.strip() for p in S__RX_MULTI_SPLIT.split(product_text) if p and len(p.strip()) > 10]
        if not parts:
            parts = [query]
        products = [S__AgentCore._re_spec(p) for p in parts]
        products = [s for s in products if len(s['keywords'].split()) >= 2] or products
        is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
        return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}

    @staticmethod
    def _clean_shop_keywords(parsed: dict) -> dict:
        for prod in parsed.get('products', []):
            kw = prod.get('keywords')
            if not kw:
                continue
            if isinstance(kw, list):
                kw = ' '.join((str(t) for t in kw))
            prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in S_RANK_STOPWORDS))
        return parsed

    @staticmethod
    def _parse_llm_params_response(result: dict, task_type: str) -> dict | None:
        if not result or not result.get('choices'):
            return None
        content = result['choices'][0].get('message', {}).get('content', '')
        parsed = S__AgentCore._parse_json_str(content)
        if parsed is None:
            return None
        if task_type == 'product':
            return S__AgentCore._clean_search_params(parsed)
        if task_type == 'shop':
            return S__AgentCore._clean_shop_keywords(parsed)
        return parsed

    @staticmethod
    def _llm_param_snapshot(query: str, task_type: str) -> dict:
        sys_prompt = S__PARSE_PROMPT_MAP.get(task_type, S_PROMPT_PARSE_PRODUCT)
        base_model = S__PARSE_MODEL_MAP.get(task_type, S_VOUCHER_PARSE_)
        for model in S__AgentCore._fallback_chain(base_model):
            result = S__llm_transport.post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': sys_prompt}, {'role': 'user', 'content': query}]})
            parsed = S__AgentCore._parse_llm_params_response(result, task_type)
            if parsed is not None:
                return parsed
            msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
            S_logger.warning('LLM extraction: %s %s, trying next', model, msg)
        S_logger.warning('LLM extraction failed on all models; falling back to regex')
        return S__AgentCore._regex_param_snapshot(query)

    @staticmethod
    def _absorb_hit(result: dict, unique: list[dict], seen: set[str]) -> None:
        S_HelixListingVault.absorb_hit(result, unique, seen)

    @staticmethod
    def _seller_hyde_query(spec: dict) -> str | None:
        title = str(spec.get('hypothetical_title') or '').strip()
        if not title:
            return None
        uniq = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', title.lower()) if w not in S_PARSE_STOPWORDS and w not in S_RANK_STOPWORDS and (len(w) > 1) and (not w.isdigit()))))
        return ' '.join(uniq[:10]) if len(uniq) >= 3 else None

    @staticmethod
    def _attr_coverage(product: dict, detail: dict | None, constraints: dict) -> float:
        if not constraints:
            return 1.0
        haystack: set[str] = set()
        title = str(product.get('title', '')).lower()
        haystack.update(re.findall('\\b\\w+\\b', title))
        if isinstance(detail, dict):
            for _k, vs in (detail.get('attributes') or {}).items():
                for v in vs if isinstance(vs, list) else [vs]:
                    haystack.update(re.findall('\\b\\w+\\b', str(v).lower()))
            for _sid, opts in (detail.get('sku_options') or {}).items():
                if isinstance(opts, dict):
                    for _k, v in opts.items():
                        haystack.update(re.findall('\\b\\w+\\b', str(v).lower()))
        matched = 0
        for _k, v in constraints.items():
            value_tokens = re.findall('\\b\\w+\\b', str(v).lower())
            if not value_tokens:
                continue
            if all((t in haystack for t in value_tokens)):
                matched += 1
        return matched / max(len(constraints), 1)

    @staticmethod
    def _product_elapsed_sec() -> float:
        if S__pipeline_start <= 0:
            return 0.0
        return time.monotonic() - S__pipeline_start

    @staticmethod
    def _product_probe_time_ok() -> bool:
        return S__AgentCore._product_elapsed_sec() < S_PRODUCT_PROBE_ELAPSED_MAX

    @staticmethod
    def _product_finalise_time_ok() -> bool:
        return S__AgentCore._product_elapsed_sec() < S_PRODUCT_FINALISE_ELAPSED_MAX

    @staticmethod
    def _extract_hard_tokens(spec: dict) -> list[str]:
        query = str(spec.get('query') or '') or ''
        keywords = str(spec.get('keywords') or '') or ''
        constraints = spec.get('constraints') or {}
        combined = f'{query} {keywords}'
        tokens: list[str] = []
        for match in re.finditer('[A-Z][A-Za-z0-9]+', query):
            tok = match.group(0).lower()
            if tok not in S_RANK_STOPWORDS and len(tok) > 2:
                tokens.append(tok)
        for match in re.finditer('\\b[a-zA-Z]*\\d[a-zA-Z0-9]*\\b', combined):
            tok = match.group(0).lower()
            if tok not in S_RANK_STOPWORDS and len(tok) > 1:
                tokens.append(tok)
        for match in re.finditer('[\'\\"]([^\'\\"]+)[\'\\"]', query):
            for part in re.findall('\\b\\w+\\b', match.group(1).lower()):
                if part not in S_RANK_STOPWORDS and len(part) > 1:
                    tokens.append(part)
        if isinstance(constraints, dict):
            for v in constraints.values():
                for part in re.findall('\\b\\w+\\b', str(v).lower()):
                    if part not in S_RANK_STOPWORDS and len(part) > 1:
                        tokens.append(part)
        seen: set[str] = set()
        out: list[str] = []
        for tok in tokens:
            if tok not in seen:
                seen.add(tok)
                out.append(tok)
        return out

    @staticmethod
    def _candidate_matches_hard_tokens(product: dict, detail: dict | None, hard_tokens: list[str]) -> int:
        if not hard_tokens:
            return 0
        title = (product.get('title', '') or '').lower()
        haystack_parts = [title]
        if isinstance(detail, dict):
            _, exact_vals = S__AgentCore._flatten_detail(detail)
            haystack_parts.extend(exact_vals)
        haystack = ' '.join(haystack_parts)
        return sum((1 for t in hard_tokens if t in haystack))

    @staticmethod
    def _rank_candidates(pool: list[dict], query_text: str, spec: dict, *, top_count: int=S_PRODUCT_TASK_SHORTLIST) -> tuple[list[dict], dict[str, dict], list[str]]:
        if not pool:
            return ([], {}, [])
        prelim_cap = max(top_count * 2, 24)
        prelim = sorted(pool, key=lambda p: S__AgentCore._composite_score(p, query_text, None, spec), reverse=True)[:prelim_cap]
        pids = [str(p.get('product_id', '') or '') for p in prelim if p.get('product_id')]
        details = S__AgentCore._load_details(pids) or {}
        hard_tokens = S__AgentCore._extract_hard_tokens(spec)

        def rerank_score(row: dict) -> float:
            pid = str(row.get('product_id', '') or '')
            detail = details.get(pid)
            score = S__AgentCore._composite_score(row, query_text, detail, spec)
            if hard_tokens:
                matched = S__AgentCore._candidate_matches_hard_tokens(row, detail, hard_tokens)
                score += 7.0 * matched
                if matched == 0:
                    score -= 24.0
                elif matched < len(hard_tokens):
                    score -= 5.0 * (len(hard_tokens) - matched)
            if spec.get('only_product_type'):
                title = str(row.get('title', '') or '').lower()
                if any((x in title for x in ('case', 'cover', 'holder', 'accessory', 'replacement'))):
                    score -= 3.0
            return score - float(row.get('price', 0) or 0) / S_PRICE_DIVISOR
        ranked = sorted(prelim, key=rerank_score, reverse=True)[:top_count]
        return (ranked, details, hard_tokens)

    @staticmethod
    def _product_final_judge_over_top(products: list[dict], query_text: str, *, top_count: int=S_PRODUCT_TASK_SHORTLIST, parsed_spec: dict | None=None) -> dict | None:
        spec = parsed_spec or {}
        ranked, details, _ = S__AgentCore._rank_candidates(products, query_text, spec, top_count=top_count)
        if not ranked:
            return None
        llm = S__AgentCore._elect_best(query_text, ranked, details, only_product_type=bool(spec.get('only_product_type', False)))

        def _heur_top() -> dict:
            return max(ranked, key=lambda p: S__AgentCore._composite_score(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))
        if llm is None:
            return _heur_top()
        judge_score = float(llm.get('_llm_relevance_score') or 0.0)
        constraints = spec.get('constraints') or {}
        if judge_score < S_FAST_ACCEPT_SCORE and isinstance(constraints, dict) and constraints:
            heur = _heur_top()
            llm_pid = str(llm.get('product_id', '') or '')
            heur_pid = str(heur.get('product_id', '') or '')
            if heur_pid and heur_pid != llm_pid:
                llm_cov = S__AgentCore._attr_coverage(llm, details.get(llm_pid), constraints)
                heur_cov = S__AgentCore._attr_coverage(heur, details.get(heur_pid), constraints)
                if heur_cov > llm_cov + 0.2:
                    return heur
        return llm

    @staticmethod
    def _product_judge_pool(query_text: str, pool: list[dict], spec: dict) -> dict | None:
        if not pool:
            return None
        if S__AgentCore._product_finalise_time_ok():
            return S__AgentCore._product_final_judge_over_top(pool, query_text, top_count=S_PRODUCT_TASK_SHORTLIST, parsed_spec=spec)
        pids = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
        details = S__AgentCore._load_details(pids)
        q_for_heur = str(spec.get('keywords') or query_text)
        return max(pool, key=lambda p: S__AgentCore._composite_score(p, q_for_heur, details.get(str(p.get('product_id', '') or '')), spec))

    @staticmethod
    def _build_init_fallback(task_type: str, ctx: '_PipeCtx', keyword_list: list, price_list: list, service_list: list) -> str:
        base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
        if task_type == 'shop':
            return base + ' Next: same-shop flow runs per-spec catalog retrieval, `_score_listings` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
        if task_type == 'voucher':
            return base + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
        if task_type == 'product':
            return base + ' Next: single-product flow searches, judges, and may broaden before recommending.'
        return base

    @staticmethod
    def _dispatch_task(ctx: '_PipeCtx', task_type: str, params: dict) -> None:
        S__AXIOM_TASK_SWITCHBOARD.dispatch(ctx, task_type, params)

    @staticmethod
    def _execute_session_core(ctx: '_PipeCtx') -> None:
        S__HELIX_PIPELINE_DIRECTOR.execute(ctx)

    @staticmethod
    def run(ctx: '_PipeCtx', problem_data: dict) -> list[dict]:
        global S__pipeline_start, S__detail_cache, S__last_tool_call_ts
        S__AgentCore._bibi_sync_module_model_chains()
        S_logger.info('run_pipeline: inference profile %s', S__AgentCore._prism_describe_inference())
        ctx.query = problem_data.get('query', '')
        ctx.steps = []
        S__pipeline_start = time.monotonic()
        S__last_tool_call_ts = 0.0
        S__detail_cache = {}
        S__AgentCore._trace_reset()
        try:
            S__AgentCore._execute_session_core(ctx)
        except Exception:
            S_logger.error('run_pipeline: unhandled exception', exc_info=True)
            try:
                S__AgentCore._pipe_finalize(ctx, [S_SENTINEL_PID], 'failure')
            except Exception:
                ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, len(ctx.steps) + 1))
        if not ctx.steps:
            ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, 1))
        S__AgentCore._trace_attach(ctx.steps)
        S_logger.info('run_pipeline: completed with %d steps', len(ctx.steps))
        return ctx.steps

    @staticmethod
    def _pipe_append_step(ctx, think: str, tool_results: list, response: str='') -> None:
        compact = [S__AgentCore._compact_result(tc) for tc in tool_results or []]
        ctx.steps.append(create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1))

    @staticmethod
    def _pipe_finalize(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
        fmt_ids = S__AgentCore._join_ids(product_ids)
        qprev = str(getattr(ctx, 'query', '') or '')[:240]
        S_logger.info('_pipe_finalize: recommend_product ids=%s status=%s query_preview=%r', fmt_ids, status, qprev)
        rec = S__AgentCore._call_api('recommend_product', {'product_ids': fmt_ids})
        term = S__AgentCore._call_api('terminate', {'status': status})
        if not think:
            reason_part = f'{llm_reason} ' if llm_reason else ''
            fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
            narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
            if llm_reason:
                narrate_ctx['llm_reason'] = llm_reason
            think = S__AgentCore._narrate_step(ctx.query, narrate_ctx, fallback=fb, force=True)
        S__AgentCore._pipe_append_step(ctx, think, [rec, term], 'Done.')

    @staticmethod
    def _pipe_weigh_single(ctx, leader: dict | None, pool: list, spec: dict | None, n_alts: int=3) -> None:
        if not leader or not pool:
            return
        lead_pid = str(leader.get('product_id', ''))
        lead_heur = S__AgentCore._safe_score(leader, ctx.query, spec)
        others = [p for p in pool if str(p.get('product_id', '')) != lead_pid]
        try:
            others = sorted(others, key=lambda p: S__AgentCore._composite_score(p, ctx.query, parsed_spec=spec), reverse=True)
        except Exception:
            pass
        alts = [{'product_id': str(a.get('product_id', '')), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': S__AgentCore._safe_score(a, ctx.query, spec)} for a in others[:n_alts]]
        step_data = {'weighing': {'leader': {'product_id': lead_pid, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', ''), 'relevance_score': leader.get('_llm_relevance_score', 0)}, 'alternatives': alts}, 'query_constraints': {'keywords': (spec or {}).get('keywords'), 'price_range': (spec or {}).get('price_range'), 'service': (spec or {}).get('service')}}
        alts_fmt = ', '.join((f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}" for a in alts)) or 'none'
        top_alt = alts[0] if alts else None
        prefer = ''
        if top_alt:
            prefer = f" I prefer pid={lead_pid} (price={leader.get('price')}, score={lead_heur}) OVER pid={top_alt['product_id']} (price={top_alt['price']}, score={top_alt['heuristic_score']}) because the leader has higher heuristic score and tighter alignment with the parsed query."
        fb = f"I am weighing the top candidates. The current leader is product_id={lead_pid}, price={leader.get('price')}, heuristic_score={lead_heur}. LLM reason: {leader.get('_llm_reason', '')}. Alternatives considered: {alts_fmt}.{prefer}"
        S__AgentCore._pipe_append_step(ctx, S__AgentCore._narrate_step(ctx.query, step_data, fallback=fb), [])

    @staticmethod
    def _pipe_weigh_multi(ctx, leaders: list, pools: list, specs: list, n_alts: int=2) -> None:
        per_spec = []
        for i, (leader, pool, spec) in enumerate(zip(leaders, pools, specs)):
            if leader is None:
                continue
            lead_pid = str(leader.get('product_id', ''))
            lead_heur = S__AgentCore._safe_score(leader, ctx.query, spec)
            others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid]
            try:
                others = sorted(others, key=lambda p: S__AgentCore._composite_score(p, ctx.query, parsed_spec=spec), reverse=True)
            except Exception:
                pass
            alt_entries = [{'product_id': str(a.get('product_id', '')), 'price': a.get('price'), 'heuristic_score': S__AgentCore._safe_score(a, ctx.query, spec)} for a in others[:n_alts]]
            per_spec.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': alt_entries})
        if not per_spec:
            return
        step_data = {'weighing': {'per_spec': per_spec}}
        fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
        for e in per_spec:
            alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
            prefer = ''
            if e['alternatives']:
                top = e['alternatives'][0]
                prefer = f" I prefer pid={e['leader']['product_id']} (price={e['leader']['price']}, score={e['leader']['heuristic_score']}) OVER pid={top['product_id']} (price={top['price']}, score={top['heuristic_score']}) because the leader scores higher and matches the spec keywords more closely."
            fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}")
        S__AgentCore._pipe_append_step(ctx, S__AgentCore._narrate_step(ctx.query, step_data, fallback=' '.join(fb_parts)), [])

    @staticmethod
    def _pipe_two_spec_resolve(ctx, specs: list[S_SpecEntry], spec_scored: list[list[tuple[S_ListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> S__ShopResult | None:
        return S__AgentCore._pipe_bidir_two_spec_resolve(ctx, specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)

    @staticmethod
    def _pipe_bidir_two_spec_resolve(ctx, specs: list[S_SpecEntry], spec_scored: list[list[tuple[S_ListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> S__ShopResult | None:
        if len(specs) != 2:
            return None
        if len(spec_scored) < 2:
            spec_scored = list(spec_scored) + [[] for _ in range(2 - len(spec_scored))]
        elif len(spec_scored) > 2:
            spec_scored = list(spec_scored[:2])
        spec_scored = [S__AgentCore._dedupe_spec_pairs_by_shop(spec_scored[0]), S__AgentCore._dedupe_spec_pairs_by_shop(spec_scored[1])]
        score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in spec_scored[i]} for i in range(2)]

        def _eval_direction(anchor_idx: int) -> dict[str, Any] | None:
            other_idx = 1 - anchor_idx
            anchor_spec = specs[anchor_idx]
            other_spec = specs[other_idx]
            pairs_a = spec_scored[anchor_idx]
            ranked_upto6 = S__AgentCore._ranked_shop_ids_from_pairs(pairs_a, 6)
            if voucher_budget is not None:
                shop_attempts: list[list[str]] = [ranked_upto6[:S_TWO_SPEC_TOP_SHOPS]]
                if len(ranked_upto6) >= 6:
                    shop_attempts.append(ranked_upto6[:6])
            else:
                sid_list = S__AgentCore._two_spec_top_shop_ids(pairs_a, S_TWO_SPEC_TOP_SHOPS)
                if not sid_list:
                    return None
                shop_attempts = [sid_list]
            for shop_ids in shop_attempts:
                if not shop_ids:
                    continue
                pool_other = S__AgentCore._gather_cross_spec_pool_in_shops(other_spec, shop_ids, S_TWO_SPEC_BIDIR_POOL_CAP)
                if not pool_other:
                    continue
                oq = other_spec.get('query') or other_spec.get('keywords') or ctx.query
                opids = [str(p.get('product_id', '')) for p in pool_other if p.get('product_id')]
                details_o = S__AgentCore._load_details(opids)
                mc_o = min(S_TWO_SPEC_BIDIR_POOL_CAP, len(pool_other))
                pick_other = S__AgentCore._elect_best(oq, pool_other, details_o, only_product_type=bool(other_spec.get('only_product_type', False)), max_candidates=mc_o)
                sm_other = score_maps[other_idx]
                if pick_other is None:
                    pick_other = dict(max(pool_other, key=lambda pr: sm_other.get(str(pr.get('product_id') or '').strip(), 0.0)))
                    opid = str(pick_other.get('product_id') or '').strip()
                    pick_other['_llm_relevance_score'] = float(sm_other.get(opid, 0.0))
                shop_win = str(pick_other.get('shop_id') or '').strip()
                if not shop_win:
                    continue
                if voucher_budget is not None:
                    _, v_allow = voucher_budget
                    ap_first = S__AgentCore._numeric_product_price(pick_other)
                    if ap_first is None:
                        continue
                    cap_hi = v_allow - ap_first
                    iw = S__AgentCore._intersect_spec_price_with_budget_cap(anchor_spec, cap_hi)
                    if iw is None:
                        continue
                    lo, hi = iw
                    price_str = S__AgentCore._price_lo_hi_to_find_str(lo, hi)
                    pool_anchor = S__AgentCore._search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=S_TWO_SPEC_BIDIR_POOL_CAP, price_override=price_str)
                    if not pool_anchor:
                        pool_anchor = S__AgentCore._search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=S_TWO_SPEC_BIDIR_POOL_CAP, omit_service_from_api=True, price_override=price_str)
                else:
                    pool_anchor = S__AgentCore._search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=S_TWO_SPEC_BIDIR_POOL_CAP)
                    if not pool_anchor:
                        pool_anchor = S__AgentCore._search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=S_TWO_SPEC_BIDIR_POOL_CAP, omit_service_from_api=True)
                if not pool_anchor:
                    continue
                aq = anchor_spec.get('query') or anchor_spec.get('keywords') or ctx.query
                apids = [str(p.get('product_id', '')) for p in pool_anchor if p.get('product_id')]
                details_a = S__AgentCore._load_details(apids)
                mc_a = min(S_TWO_SPEC_BIDIR_POOL_CAP, len(pool_anchor))
                pick_anchor = S__AgentCore._elect_best(aq, pool_anchor, details_a, only_product_type=bool(anchor_spec.get('only_product_type', False)), max_candidates=mc_a)
                sm_anchor = score_maps[anchor_idx]
                if pick_anchor is None:
                    pick_anchor = dict(max(pool_anchor, key=lambda pr: sm_anchor.get(str(pr.get('product_id') or '').strip(), 0.0)))
                    apid = str(pick_anchor.get('product_id') or '').strip()
                    pick_anchor['_llm_relevance_score'] = float(sm_anchor.get(apid, 0.0))
                if anchor_idx == 0:
                    p0, p1 = (pick_anchor, pick_other)
                else:
                    p0, p1 = (pick_other, pick_anchor)
                if voucher_budget is not None:
                    v_thr, v_allow = voucher_budget
                    pr0 = S__AgentCore._numeric_product_price(p0)
                    pr1 = S__AgentCore._numeric_product_price(p1)
                    if pr0 is None or pr1 is None:
                        continue
                    if not v_thr - 1e-06 <= pr0 + pr1 <= v_allow + 1e-06:
                        continue
                s0 = float(p0.get('_llm_relevance_score', 0) or 0)
                s1 = float(p1.get('_llm_relevance_score', 0) or 0)
                shop_id = str(p0.get('shop_id') or shop_win or p1.get('shop_id') or '').strip()
                return {'anchor_idx': anchor_idx, 'p0': p0, 'p1': p1, 'sum_scores': s0 + s1, 'shop_id': shop_id, 'pool_cross_n': len(pool_other), 'pool_anchor_n': len(pool_anchor)}
            return None
        scored_dirs = [i for i in range(2) if spec_scored[i]]
        if not scored_dirs:
            return None
        dir_results: list[dict[str, Any] | None] = [None, None]
        for anchor_idx in scored_dirs:
            dir_results[anchor_idx] = _eval_direction(anchor_idx)
        candidates_dir = [d for d in dir_results if d is not None]
        if not candidates_dir:
            return None
        best = min(candidates_dir, key=lambda d: (-float(d['sum_scores']), int(d['anchor_idx'])))
        p0 = dict(best['p0'])
        p1 = dict(best['p1'])
        pid0 = str(p0.get('product_id', '')).strip()
        pid1 = str(p1.get('product_id', '')).strip()
        if not pid0 or not pid1:
            return None
        resolved_pids = [pid0, pid1]
        shop_pick = str(best.get('shop_id') or p0.get('shop_id') or p1.get('shop_id') or '').strip()
        total_sc = float(best['sum_scores'])
        S_logger.info('_shop_two_spec_bidir: picked anchor_spec=%s sum=%.2f shop=%s pids=%s', best['anchor_idx'], total_sc, shop_pick, resolved_pids)
        enriched = S__AgentCore._enrich_listings([{'product_id': pid} for pid in resolved_pids])
        leaders = [dict(info) for info in enriched]
        pools: list[list] = [[], []]
        S__AgentCore._pipe_weigh_multi(ctx, leaders, pools, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [S__AgentCore._verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]

        def _summ_dir(d: dict[str, Any] | None) -> dict[str, Any] | None:
            if d is None:
                return None
            p0a, p1a = (d['p0'], d['p1'])
            return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [str(p0a.get('product_id') or '').strip(), str(p1a.get('product_id') or '').strip()], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}
        ctx_bidir: dict[str, Any] = {'shop_id': shop_pick, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {S_TWO_SPEC_TOP_SHOPS} shops, cross pool ={S_TWO_SPEC_BIDIR_POOL_CAP}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={total_sc:.2f}.", 'two_spec_bidir': {'direction_0': _summ_dir(dir_results[0]), 'direction_1': _summ_dir(dir_results[1]), 'selected_anchor_spec': best['anchor_idx'], 'sum_scores': round(total_sc, 2)}, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if cc is not None:
            ctx_bidir['constraint_checks'] = cc
        if voucher_budget is not None:
            ctx_bidir['voucher_budget'] = list(voucher_budget)
        think_bidir = S__AgentCore._narrate_step(ctx.query, ctx_bidir, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline ? for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at {S_TWO_SPEC_BIDIR_POOL_CAP}), then `_elect_best` scores both legs. Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). Resolved shop_id={shop_pick}, product_ids={resolved_pids}.")
        S__AgentCore._pipe_append_step(ctx, think_bidir, [])
        return S__ShopResult(shop_id=str(shop_pick), product_ids=list(resolved_pids), think=think_bidir, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

    @staticmethod
    def _pipe_three_spec_resolve(ctx, specs: list[S_SpecEntry], spec_scored: list[list[tuple[S_ListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> S__ShopResult | None:
        if len(specs) != 3:
            return None
        if len(spec_scored) < 3:
            spec_scored = list(spec_scored) + [[] for _ in range(3 - len(spec_scored))]
        elif len(spec_scored) > 3:
            spec_scored = list(spec_scored[:3])
        deduped = [S__AgentCore._dedupe_spec_pairs_by_shop(spec_scored[i]) for i in range(3)]
        score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in deduped[i]} for i in range(3)]
        ranked = [S__AgentCore._ranked_shop_ids_from_pairs(deduped[i], 12) for i in range(3)]
        scored_idxs = [i for i in range(3) if ranked[i]]
        if not scored_idxs:
            return None
        if len(scored_idxs) == 1:
            seed = list(ranked[scored_idxs[0]])
            for i in range(3):
                if not ranked[i]:
                    ranked[i] = list(seed)
        elif len(scored_idxs) == 2:
            a, b = (scored_idxs[0], scored_idxs[1])
            union_ab: list[str] = []
            for sid in ranked[a] + ranked[b]:
                if sid not in union_ab:
                    union_ab.append(sid)
            for i in range(3):
                if not ranked[i]:
                    ranked[i] = list(union_ab)
        if any((not r for r in ranked)):
            return None
        active: list[list[str]] = [[], [], []]
        ptr = [0, 0, 0]

        def _union_shop_ids_for_target(act: list[list[str]], t: int) -> list[str]:
            others = [i for i in range(3) if i != t]
            o1, o2 = (others[0], others[1])
            out: list[str] = []
            for sid in act[o1] + act[o2]:
                if sid not in out:
                    out.append(sid)
            return out

        def _filtered_union(act: list[list[str]], t: int) -> list[str]:
            others = [i for i in range(3) if i != t]
            o1, o2 = (others[0], others[1])
            raw = _union_shop_ids_for_target(act, t)
            return [sid for sid in raw if S__AgentCore._spec_has_shop_hit(specs[o1], sid) and S__AgentCore._spec_has_shop_hit(specs[o2], sid)]
        min_targets = [min(S_THREE_SPEC_TOP_SHOPS, len(ranked[i])) for i in range(3)]
        if any((t <= 0 for t in min_targets)):
            return None

        def _fill_minimum() -> bool:
            for sidx in range(3):
                while len(active[sidx]) < min_targets[sidx] and ptr[sidx] < len(ranked[sidx]):
                    sid = ranked[sidx][ptr[sidx]]
                    ptr[sidx] += 1
                    if sid in active[sidx]:
                        continue
                    if S__AgentCore._spec_has_shop_hit(specs[sidx], sid):
                        active[sidx].append(sid)
            return all((len(active[s]) >= min_targets[s] for s in range(3)))
        if not _fill_minimum():
            return None
        for _grow in range(48):
            all_ok = True
            for t in range(3):
                if not _filtered_union(active, t):
                    all_ok = False
                    break
            if all_ok:
                break
            grew = False
            for ox in range(3):
                while ptr[ox] < len(ranked[ox]) and len(active[ox]) < 8:
                    sid = ranked[ox][ptr[ox]]
                    ptr[ox] += 1
                    if sid in active[ox]:
                        continue
                    if S__AgentCore._spec_has_shop_hit(specs[ox], sid):
                        active[ox].append(sid)
                        grew = True
                        break
                if grew:
                    break
            if not grew:
                return None
        picks: list[S_ListingRow | None] = [None, None, None]
        rels = [0.0, 0.0, 0.0]
        for t in range(3):
            shops_t = _filtered_union(active, t)
            if not shops_t:
                return None
            pool = S__AgentCore._gather_cross_pool_per_shop_cap(specs[t], shops_t, total_cap=S_THREE_SPEC_POOL_CAP, per_shop=S_THREE_SPEC_PER_SHOP_LIMIT)
            if not pool:
                return None
            sq = specs[t].get('query') or specs[t].get('keywords') or ctx.query
            pids = [str(p.get('product_id', '')) for p in pool if p.get('product_id')]
            details = S__AgentCore._load_details(pids)
            mc = min(S_THREE_SPEC_POOL_CAP, len(pool))
            pick = S__AgentCore._elect_best(sq, pool, details, only_product_type=bool(specs[t].get('only_product_type', False)), max_candidates=mc)
            sm = score_maps[t]
            if pick is None:
                pick = dict(max(pool, key=lambda pr: sm.get(str(pr.get('product_id') or '').strip(), 0.0)))
                pid = str(pick.get('product_id') or '').strip()
                pick['_llm_relevance_score'] = float(sm.get(pid, 0.0))
            picks[t] = pick
            rels[t] = float(pick.get('_llm_relevance_score', 0) or 0)
        if picks[0] is None or picks[1] is None or picks[2] is None:
            return None
        shops_pick = [str(picks[i].get('shop_id') or '').strip() for i in range(3)]

        def _finalize(p_out: list[S_ListingRow], shop_id: str, note: str, fb: str) -> S__ShopResult | None:
            rp = [str(p_out[i].get('product_id') or '').strip() for i in range(3)]
            if not all(rp):
                return None
            enriched = S__AgentCore._enrich_listings([{'product_id': pid} for pid in rp])
            leaders = [dict(info) for info in enriched]
            pools: list[list] = [[], [], []]
            S__AgentCore._pipe_weigh_multi(ctx, leaders, pools, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [S__AgentCore._verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            step_data: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if voucher_budget is not None:
                step_data['voucher_budget'] = list(voucher_budget)
            if cc is not None:
                step_data['constraint_checks'] = cc
            think = S__AgentCore._narrate_step(ctx.query, step_data, fallback=fb)
            S__AgentCore._pipe_append_step(ctx, think, [])
            return S__ShopResult(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
            note = f'Three-spec: top {S_THREE_SPEC_TOP_SHOPS} shops/spec, pools={S_THREE_SPEC_POOL_CAP}, item judge agrees on shop_id={shops_pick[0]}.'
            if voucher_budget is not None:
                note += ' Same-shop triple; voucher total/threshold not enforced.'
            fb = f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `_elect_best` choices landed in the same shop_id={shops_pick[0]}. Product_ids={[str(picks[i].get('product_id')) for i in range(3)]}."
            return _finalize([picks[0], picks[1], picks[2]], shops_pick[0], note, fb)
        pair_candidates: list[tuple[int, int, float, float, int]] = []
        for i in range(3):
            for j in range(i + 1, 3):
                si, sj = (shops_pick[i], shops_pick[j])
                if si and si == sj:
                    pair_candidates.append((i, j, rels[i] + rels[j], max(rels[i], rels[j]), S__AgentCore._order_rank_sum_two(specs, i, j)))

        def _pick_fill_third(pair_a: int, pair_b: int, pa: S_ListingRow, pb: S_ListingRow) -> S__ShopResult | None:
            k = 3 - pair_a - pair_b
            sid_win = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
            if not sid_win:
                return None
            if voucher_budget is not None:
                v_thr, v_allow = voucher_budget
                pr_a = S__AgentCore._numeric_product_price(pa)
                pr_b = S__AgentCore._numeric_product_price(pb)
                if pr_a is None or pr_b is None:
                    return None
                remaining = v_allow - (pr_a + pr_b)
                if remaining < 0:
                    return None
                iw = S__AgentCore._intersect_spec_price_with_budget_cap(specs[k], remaining)
                if iw is None:
                    return None
                lo, hi = iw
                price_str = S__AgentCore._price_lo_hi_to_find_str(lo, hi)
                pool_k = S__AgentCore._search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=S_THREE_SPEC_PER_SHOP_LIMIT, price_override=price_str)
                if not pool_k:
                    pool_k = S__AgentCore._search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=S_THREE_SPEC_PER_SHOP_LIMIT, omit_service_from_api=True, price_override=price_str)
                if not pool_k:
                    return None
            else:
                pool_k = S__AgentCore._gather_cross_pool_per_shop_cap(specs[k], [sid_win], total_cap=S_THREE_SPEC_PER_SHOP_LIMIT, per_shop=S_THREE_SPEC_PER_SHOP_LIMIT)
                if not pool_k:
                    raw_o = S__AgentCore._search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=S_THREE_SPEC_PER_SHOP_LIMIT, omit_service_from_api=True)
                    pool_k = list(raw_o or [])
                if not pool_k:
                    return None
            sqk = specs[k].get('query') or specs[k].get('keywords') or ctx.query
            pk_ids = [str(p.get('product_id', '')) for p in pool_k if p.get('product_id')]
            detk = S__AgentCore._load_details(pk_ids)
            pk = S__AgentCore._elect_best(sqk, pool_k, detk, only_product_type=bool(specs[k].get('only_product_type', False)), max_candidates=min(S_THREE_SPEC_PER_SHOP_LIMIT, len(pool_k)))
            smk = score_maps[k]
            if pk is None:
                pk = dict(max(pool_k, key=lambda pr: smk.get(str(pr.get('product_id') or '').strip(), 0.0)))
                pk['_llm_relevance_score'] = float(smk.get(str(pk.get('product_id') or '').strip(), 0.0))
            if voucher_budget is not None:
                v_thr, v_allow = voucher_budget
                pr_a = S__AgentCore._numeric_product_price(pa)
                pr_b = S__AgentCore._numeric_product_price(pb)
                pr_k = S__AgentCore._numeric_product_price(pk)
                if pr_a is None or pr_b is None or pr_k is None:
                    return None
                tot = pr_a + pr_b + pr_k
                if not v_thr - 1e-06 <= tot <= v_allow + 1e-06:
                    return None
            out = [None, None, None]
            out[pair_a] = pa
            out[pair_b] = pb
            out[k] = pk
            note = f'Three-spec: pair spec[{pair_a}]&spec[{pair_b}] share shop {sid_win}; filled spec[{k}] in-shop; tie-break sum/max/order_rank_sum.'
            fb = f"Three-spec: two specs share one shop; I searched the third spec inside that shop (with voucher price bounds when applicable). shop_id={sid_win}, product_ids={[str(out[x].get('product_id')) for x in range(3)]}."
            return _finalize([out[0], out[1], out[2]], sid_win, note, fb)
        if pair_candidates:
            sorted_pairs = sorted(pair_candidates, key=lambda t: (t[2], t[3], t[4]), reverse=True)
            for bi, bj, _, _, _ in sorted_pairs:
                res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
                if res is not None:
                    return res
        cand_pairs = [(0, 1), (0, 2), (1, 2)]
        sorted_ij = sorted(cand_pairs, key=lambda ij: (rels[ij[0]] + rels[ij[1]], max(rels[ij[0]], rels[ij[1]]), S__AgentCore._order_rank_sum_two(specs, ij[0], ij[1])), reverse=True)
        for bi, bj in sorted_ij:
            res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
            if res is not None:
                return res
        return None

    @staticmethod
    def _pipe_emit_voucher_result(ctx, products: list[dict], n_specs: int, *, threshold: float, allowed_total: float, voucher: dict, pools: list[dict | None], search_calls: list, probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None=None, marginal_done_extra: dict | None=None) -> None:
        voucher_pid_lists: list[list[str]] = [S__AgentCore._pid_list(pool['raw']) for pool in pools if pool and pool.get('raw')]
        voucher_union = S__AgentCore._merged_pids(voucher_pid_lists)
        union_inputs: list[list[str]] = [probe_product_ids, voucher_union]
        if extra_candidate_id_lists:
            union_inputs.extend(extra_candidate_id_lists)
        all_voucher_candidates = S__AgentCore._merged_pids(union_inputs)
        empty_specs = [i for i in range(n_specs) if pools[i] is None or not pools[i].get('raw')]
        if empty_specs:
            fail_think = S__AgentCore._narrate_step(ctx.query, {'empty_specs': empty_specs, 'empty_spec_keywords': [products[i].get('keywords', '') for i in empty_specs], 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No search hits in marginal price band n spec price_range for at least one spec.'}, fallback=f'I could not find any listing for spec(s) {empty_specs} inside the computed marginal price bands (intersection of probe min/max with parsed ranges, threshold={threshold:.2f}, allowed_total={allowed_total:.2f}). Probe/search union IDs: {all_voucher_candidates}.')
            S__AgentCore._pipe_append_step(ctx, fail_think, search_calls)
            end_fail = S__AgentCore._narrate_step(ctx.query, {'recommended_product_ids': S_SENTINEL_PID, 'status': 'failure', 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No marginal-band candidates for at least one spec.'}, fallback=f'Marginal-band voucher search produced no usable pool for every spec ? cannot seed `_init_picks`. Union probe/marginal candidate IDs: {all_voucher_candidates}.', force=True)
            S__AgentCore._pipe_finalize(ctx, [S_SENTINEL_PID], 'failure', think=end_fail)
            return
        picks_list = S__AgentCore._init_picks(pools)
        if picks_list is None:
            fail_think = S__AgentCore._narrate_step(ctx.query, {'all_candidate_product_ids': all_voucher_candidates, 'note': 'Could not form initial picks.'}, fallback=f'Pools existed but `_init_picks` could not take one high-scoring row per spec (missing raw pool or threshold-filtered set). Union IDs: {all_voucher_candidates}.')
            S__AgentCore._pipe_append_step(ctx, fail_think, search_calls)
            S__AgentCore._pipe_finalize(ctx, [S_SENTINEL_PID], 'failure', think=f'Could not form initial per-spec picks. Union candidate IDs: {all_voucher_candidates}.')
            return

        def _cart_total(prs: list[dict]) -> float:
            return sum((float(x.get('price', 0) or 0.0) for x in prs))
        chosen_total = _cart_total(picks_list)
        swap_notes = 0
        for _ in range(S_BUDGET_SWAP_LIMIT):
            if chosen_total <= allowed_total + 1e-06:
                break
            swap = S__AgentCore._swap_cheaper(products, pools, picks_list, S_VOUCHER_SCORE_FLOOR, S_MIN_SWAP_DELTA)
            if swap is None:
                break
            sidx, new_p, new_s = swap
            new_p = dict(new_p)
            new_p['_llm_relevance_score'] = float(new_s)
            old_price = float(picks_list[sidx].get('price', 0) or 0.0)
            new_price = float(new_p.get('price', 0) or 0.0)
            picks_list[sidx] = new_p
            chosen_total += new_price - old_price
            swap_notes += 1
        chosen_prices = [float(p.get('price', 0) or 0.0) for p in picks_list]
        chosen_total_score = sum((float(p.get('_llm_relevance_score', 0) or 0.0) for p in picks_list))
        within_window = bool(threshold <= chosen_total <= allowed_total)
        used_budget_repair = swap_notes > 0
        final_pids = [str(p.get('product_id', '')) for p in picks_list]
        enriched = S__AgentCore._enrich_listings([{'product_id': str(p.get('product_id', '')), 'title': p.get('title', ''), 'price': p.get('price')} for p in picks_list])
        marginal_bands_ctx = [pools[i].get('band') if pools[i] else None for i in range(n_specs)]
        done_ctx: dict = {'selected_products': enriched, 'marginal_bands': marginal_bands_ctx, 'llm_score_floor': S_VOUCHER_SCORE_FLOOR, 'swap_price_delta': S_MIN_SWAP_DELTA, 'budget_repair_swaps': swap_notes, 'per_product_prices': [round(p, 2) for p in chosen_prices], 'total_before_discount': round(chosen_total, 2), 'total_llm_score': round(chosen_total_score, 2), 'within_voucher_window': within_window, 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'budget_constraint': voucher, 'used_budget_repair': used_budget_repair, 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates}
        if marginal_done_extra:
            done_ctx.update(marginal_done_extra)
        done_think = S__AgentCore._narrate_step(ctx.query, done_ctx, fallback=f'Multi-spec voucher (marginal bands): `_build_margin_pools` fetched in-band listings per spec (pages 1?2 inside each computed floor/ceiling), scored with `_score_listings` and kept rows = {S_VOUCHER_SCORE_FLOOR}. Seed = best survivor per spec; then up to {S_BUDGET_SWAP_LIMIT} `_swap_cheaper` moves that shave = {S_MIN_SWAP_DELTA} per swap while staying = the score floor. Final pre-discount total={chosen_total:.2f} vs window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Product_ids={final_pids}. (probe+marginal union?{all_voucher_candidates}.)')
        S__AgentCore._pipe_append_step(ctx, done_think, [])
        if not within_window:
            end_soft = S__AgentCore._narrate_step(ctx.query, {'recommended_product_ids': ','.join(final_pids), 'status': 'failure', 'total_before_discount': round(chosen_total, 2), 'within_voucher_window': False, 'note': 'Cart total outside [threshold, allowed_total] after marginal search and swaps.', 'all_candidate_product_ids': all_voucher_candidates}, fallback=f'After marginal retrieval and price-down swaps, cart total={chosen_total:.2f} still violates voucher window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Returning failure with last cart IDs: {final_pids}.', force=True)
            S__AgentCore._pipe_finalize(ctx, final_pids, 'failure', think=end_soft)
            return
        S__AgentCore._pipe_finalize(ctx, final_pids, 'success', think=done_think)

    @staticmethod
    def _product_verification_probe(ctx, spec: dict, api_p: dict, best: dict, jscore: float, unique: list[dict], seen: set[str]) -> None:
        hyde_q = S__AgentCore._seller_hyde_query(spec)
        if hyde_q and hyde_q != (api_p.get('q') or '').lower():
            verify_params: dict = {'q': hyde_q, 'page': 1}
            if api_p.get('price'):
                verify_params['price'] = api_p['price']
            adapt_note = f"reframed using seller-vocabulary phrasing ('{hyde_q}') to test whether alternative listing styles surface a stronger candidate the user-vocab query missed"
        elif api_p.get('service'):
            verify_params = {k: v for k, v in api_p.items() if k != 'service'}
            verify_params['page'] = 1
            adapt_note = f"dropped the service filter ('{api_p.get('service')}') to test breadth"
        else:
            q_words = (api_p.get('q') or '').replace(' only', '').split()
            if len(q_words) > 2:
                verify_params = {'q': ' '.join(q_words[:2]), 'page': 1}
                if api_p.get('price'):
                    verify_params['price'] = api_p['price']
                adapt_note = f"trimmed keywords from '{api_p.get('q', '')}' to '{verify_params['q']}' for a broader semantic match"
            else:
                verify_params = {**api_p, 'page': 2}
                adapt_note = 'advanced to page 2 of the same query (single-token query ? no broader trim available)'
        rv = S__AgentCore._call_api('find_product', verify_params)
        S__AgentCore._absorb_hit(rv, unique, seen)
        adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (rv or {}).get('result', [])[:3]]
        new_count = len((rv or {}).get('result', []))
        think_v = S__AgentCore._narrate_step(ctx.query, {'search_query': verify_params.get('q', ''), 'adaptation': adapt_note, 'phase1_judge_score': jscore, 'phase1_pick': {'product_id': str(best.get('product_id', '') or ''), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(unique)}, fallback=f"Fast-accept pick (pid {best.get('product_id', '')}, score {jscore:.1f}). Verification probe: {adapt_note}. Returned {new_count} candidates; top: {adapted_top}. Pool now {len(unique)}.")
        S__AgentCore._pipe_append_step(ctx, think_v, [rv])
        S_logger.info('_product_verification_probe: adapt=%r new_count=%d pool=%d', adapt_note, new_count, len(unique))

    @staticmethod
    def _product_apply_coverage_gate(spec: dict, best: dict | None, scored_candidates: list[tuple[dict, float]] | None) -> dict | None:
        constraints = spec.get('constraints') or {}
        if not (best and isinstance(constraints, dict) and (len(constraints) >= 1) and scored_candidates):
            return best
        best_pid = str(best.get('product_id', '') or '')
        best_cov = S__AgentCore._attr_coverage(best, S__detail_cache.get(best_pid), constraints)
        judge_now = float(best.get('_llm_relevance_score') or 0.0)
        if judge_now < 8.0 and best_cov < 0.3:
            challenger: tuple[dict, float, float] | None = None
            for cand, sc in scored_candidates[:10]:
                cand_pid = str(cand.get('product_id', '') or '')
                if cand_pid == best_pid or sc < 6.0:
                    continue
                cov = S__AgentCore._attr_coverage(cand, S__detail_cache.get(cand_pid), constraints)
                if cov - best_cov < 0.3:
                    continue
                if challenger is None or cov > challenger[1] or (cov == challenger[1] and sc > challenger[2]):
                    challenger = (cand, cov, sc)
            if challenger is not None:
                S_logger.info('_coverage_gate: swapping pid=%s (cov=%.2f jscore=%.1f) -> pid=%s (cov=%.2f sc=%.1f)', best_pid, best_cov, judge_now, str(challenger[0].get('product_id', '') or ''), challenger[1], challenger[2])
                return challenger[0]
        return best

    @staticmethod
    def _pipe_run_product(ctx, params: dict) -> None:
        S_HelixProductStageGraph(ctx, params).run()

    @staticmethod
    def _pipe_process_shop_query(ctx, params: dict) -> S__ShopResult | None:
        specs = params.get('products', [])
        n_specs = len(specs)
        if not specs:
            S__AgentCore._pipe_finalize(ctx, [S_SENTINEL_PID], 'failure', think='No product specs found in shop query.')
            return None
        voucher_budget: tuple[float, float] | None = None
        if n_specs in (2, 3) and bool(params.get('is_shop_voucher')) and params.get('voucher'):
            vn = S__AgentCore._norm_voucher(params.get('voucher'))
            ceiling = S__AgentCore._voucher_ceiling(vn)
            if ceiling is not None and ceiling > 0:
                voucher_budget = (float(vn.get('threshold', 0) or 0.0), float(ceiling))
        kw_list = [s.get('keywords') or s.get('q', '') for s in specs]
        max_pages = 3
        collect_cap = S_TWO_SPEC_COLLECT_CAP
        think_analyze = S__AgentCore._narrate_step(ctx.query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fallback=f"Same-shop task planning: I must find {n_specs} distinct products that all come from the same seller. Retrieval strategy: for each spec I call `find_product` (pages 1?{max_pages}, deduped by product_id, capped at {collect_cap} hits per spec). The cap avoids over-fetching on common queries; three pages is usually sufficient because rare products that only appear later are unlikely to have the right shop anyway. Per-spec keywords: {kw_list}. Parsed price bands: {[s.get('price_range') for s in specs]}. Service filters: {[s.get('service') for s in specs]}. After retrieval the candidate sets are LLM-scored and grouped by shop_id to find shops that cover every spec ? the 'full-coverage' detection step.")
        all_results: list[list[S_ListingRow]] = []
        search_calls: list = []
        for spec in specs:
            base_params = S__AgentCore._spec_to_query(spec)
            hits: list[S_ListingRow] = []
            seen: set[str] = set()
            for pg in range(1, max_pages + 1):
                if collect_cap is not None and len(hits) >= collect_cap:
                    break
                response = S__AgentCore._call_api('find_product', {**base_params, 'page': pg})
                search_calls.append(response)
                rows = response.get('result') or []
                for row in rows:
                    if collect_cap is not None and len(hits) >= collect_cap:
                        break
                    product_id = str(row.get('product_id', ''))
                    if not product_id or product_id in seen:
                        continue
                    hits.append(row)
                    seen.add(product_id)
            all_results.append(hits)
        cand_ids_by_spec = [S__AgentCore._pid_list(rows) for rows in all_results]
        all_cand_ids = S__AgentCore._merged_pids(cand_ids_by_spec)
        cand_details_by_spec = [[{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in rows[:10]] for rows in all_results]
        think_pool = S__AgentCore._narrate_step(ctx.query, {'product_count': n_specs, 'spec_keywords': kw_list, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'candidate_details_by_spec': cand_details_by_spec}, fallback=f'Retrieval complete. Per-spec pools (showing pid / shop_id / ?price for the first 5): ' + ' | '.join((f"spec[{i}] '{kw_list[i]}': [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ?' + str(r.get('price', '')) for r in all_results[i][:5]))}]" for i in range(n_specs))) + f". Union of all candidate ids (used for detail-cache prefetch): {all_cand_ids}. Why show this: the union reveals how many distinct products we are about to judge and lets the scorer load details in one batch. Next step: `_score_listings` assigns each candidate a 0?10 relevance score against its spec's query. Any product scoring below {S_SHOP_SCORE_MIN} is dropped before the shop-coverage index is built ? this filters noise so shops appear in the coverage map only if they carry *relevant* products, not just keyword-matching ones.")
        S__AgentCore._pipe_append_step(ctx, think_analyze, search_calls)
        S__AgentCore._pipe_append_step(ctx, think_pool, [])
        think_scoring_plan = S__AgentCore._narrate_step(ctx.query, {'stage': 'batch_scoring', 'score_threshold': S_SHOP_SCORE_MIN, 'product_count': n_specs, 'spec_keywords': kw_list}, fallback=f"Scoring strategy: for each of the {n_specs} spec pools I call `_score_listings`, which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). The scorer assigns an integer relevance score 0?10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {S_SHOP_SCORE_MIN}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A ? exactly 1 full-coverage shop ? pick first high-scoring product per spec from that shop; Case B ? 2+ full-coverage shops ? rank by heuristic score sum, take top {S_SHOP_TOP_N}, LLM-elect winner shop + one item per spec; Case C ? no full-coverage shop ? bidirectional two-spec / three-spec pipelines or `_anchor_strategy`.")
        S__AgentCore._pipe_append_step(ctx, think_scoring_plan, [])
        spec_scored: list[list[tuple[S_ListingRow, float]]] = []
        spec_scored_full: list[list[tuple[S_ListingRow, float]]] = []
        score_floor = S_SHOP_SCORE_MIN
        for sidx, (spec, products) in enumerate(zip(specs, all_results)):
            search_q = spec.get('query') or spec.get('keywords') or ctx.query
            pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
            details = S__AgentCore._load_details(pids)
            scored_pairs = S__AgentCore._score_listings(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)))
            spec_scored_full.append(list(scored_pairs))
            filtered = [(p, sc) for p, sc in scored_pairs if sc >= score_floor]
            spec_scored.append(filtered)
            S_logger.info('_process_shop_query: spec[%d] %d products ? %d passed score >= %.1f', sidx, len(scored_pairs), len(filtered), score_floor)
        filtered_results: list[list[S_ListingRow]] = [[p for p, _ in scored] for scored in spec_scored]
        shop_coverage = S__AgentCore._index_by_shop(filtered_results)
        full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == n_specs]
        scoring_summary = [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'total_collected': len(all_results[sidx]), 'passed_threshold': len(spec_scored[sidx]), 'candidate_product_ids': cand_ids_by_spec[sidx], 'top_candidates': [{'product_id': str(p.get('product_id', '')), 'shop_id': str(p.get('shop_id', '')), 'title': p.get('title', ''), 'price': p.get('price'), 'score': sc} for p, sc in spec_scored[sidx][:5]]} for sidx in range(n_specs)]
        fb_scoring = f'Scoring phase: for each spec I called `_score_listings` on that spec?s search results (details from `view_product_information`), then dropped candidates below {score_floor}/10. ' + ' | '.join((f"spec[{sidx}] '{specs[sidx].get('keywords', '')}': {len(spec_scored[sidx])}/{len(all_results[sidx])} passed; top=[{', '.join(('pid=' + str(p.get('product_id', '')) + ' shop=' + str(p.get('shop_id', '')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for p, sc in spec_scored[sidx][:5]))}]" for sidx in range(n_specs))) + f". I then group surviving rows by `shop_id`: a ?full-coverage? shop appears in every spec?s filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
        think_scoring = S__AgentCore._narrate_step(ctx.query, {'scoring_summary': scoring_summary, 'score_threshold': score_floor, 'full_coverage_shops_found': len(full_shops), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_scoring)
        S__AgentCore._pipe_append_step(ctx, think_scoring, [])
        if full_shops:
            case_label = f"Case {('A' if len(full_shops) == 1 else 'B')}"
            case_desc = f'Exactly 1 shop covers every spec ? taking it directly as the winner.' if len(full_shops) == 1 else f'{len(full_shops)} shops each carry products for all {n_specs} specs. I will rank them by summed per-spec heuristic score (`_sort_shops`), keep the top {S_SHOP_TOP_N}, then let the item-judge LLM (`_choose_shop_llm`) pick the best shop and the best product per spec.'
        else:
            case_label = 'Case C'
            case_desc = f"No shop has products in every spec's filtered pool. " + (f'For {n_specs} specs I use the bidirectional two-spec pipeline (top-{S_TWO_SPEC_TOP_SHOPS} shops per spec, cross-spec pool ={S_TWO_SPEC_BIDIR_POOL_CAP}, item-judge both legs, pick direction with highest sum-of-scores).' if n_specs == 2 else f'For {n_specs} specs I classify the sub-case (single-top-scorer ? three-spec pipeline; other modes ? `_anchor_strategy`). `_anchor_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops ? `_sort_shops` ? `_choose_shop_llm`) to elect the winning shop and one product per spec.' if n_specs == 3 else f'For {n_specs} specs, `_anchor_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec.')
        think_route = S__AgentCore._narrate_step(ctx.query, {'resolution_case': case_label, 'full_coverage_shops_count': len(full_shops), 'full_coverage_shop_ids': full_shops[:10], 'n_specs': n_specs}, fallback=f'Resolution routing: {case_label}. {case_desc}')
        S__AgentCore._pipe_append_step(ctx, think_route, [])
        if n_specs not in S_SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS and len(full_shops) == 1:
            shop_id = full_shops[0]
            used_ids: set[str] = set()
            chosen_pids: list[str] = []
            chosen_products: list[S_ListingRow] = []
            for sidx in range(n_specs):
                picked: S_ListingRow | None = None
                for p in shop_coverage[shop_id].get(sidx, []):
                    pid = str(p.get('product_id', ''))
                    if pid and pid not in used_ids:
                        chosen_pids.append(pid)
                        used_ids.add(pid)
                        picked = p
                        break
                chosen_products.append(picked or {})
            if len(chosen_pids) == n_specs:
                enriched = S__AgentCore._enrich_listings([{'product_id': pid} for pid in chosen_pids])
                leaders_a: list = []
                pools_a: list = []
                for sidx in range(n_specs):
                    pool = shop_coverage[shop_id].get(sidx, []) or []
                    pools_a.append(pool)
                    lead_pid = chosen_pids[sidx]
                    lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                    leaders_a.append(lead)
                S__AgentCore._pipe_weigh_multi(ctx, leaders_a, pools_a, specs)
                cc = None
                if len(specs) == len(enriched):
                    cc = [S__AgentCore._verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
                ctx_found: dict = {'shop_id': shop_id, 'note': 'Only one shop found covering all product specs.', 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
                if cc is not None:
                    ctx_found['constraint_checks'] = cc
                think_found = S__AgentCore._narrate_step(ctx.query, ctx_found, fallback=f'Case A: exactly one shop (shop_id={shop_id}) survived the score threshold of {score_floor}/10 for all {n_specs} specs. No ranking needed. For each spec the first entry in shop_coverage[shop_id][spec_idx] (already ordered by LLM score desc) is committed. Duplicate product_ids are skipped so each spec gets a distinct pick. Chosen product_ids={chosen_pids}. `_pipe_weigh_multi` narrates per-spec comparison; `_verify_pick` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
                return S__ShopResult(shop_id=str(shop_id), product_ids=list(chosen_pids), think=think_found, leader_products=[dict(p) if p else {} for p in chosen_products], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        if n_specs not in S_SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS and len(full_shops) > 1:
            preranked = S__AgentCore._sort_shops(full_shops, shop_coverage, specs, ctx.query)
            top_pool = preranked[:S_SHOP_TOP_N]
            shop_id, chosen = S__AgentCore._choose_shop_llm(top_pool, shop_coverage, specs, ctx.query)
            chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
            if shop_id and len(chosen_ids) == n_specs:
                enriched = S__AgentCore._enrich_listings([{'product_id': pid} for pid in chosen_ids])
                llm_reasoning = [{'spec_index': sidx, 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx]['reason'], 'relevance_score': chosen[sidx]['score']} for sidx in range(n_specs) if sidx in chosen]
                leaders_b: list = []
                pools_b: list = []
                for sidx in range(n_specs):
                    pool = (shop_coverage.get(shop_id) or {}).get(sidx, []) or []
                    pools_b.append(pool)
                    lead_pid = chosen.get(sidx, {}).get('product_id', '')
                    lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                    if lead is not None:
                        lead = dict(lead)
                        lead['_llm_reason'] = chosen.get(sidx, {}).get('reason', '')
                        lead['_llm_relevance_score'] = chosen.get(sidx, {}).get('score', 0)
                    leaders_b.append(lead)
                S__AgentCore._pipe_weigh_multi(ctx, leaders_b, pools_b, specs)
                cc = None
                if len(specs) == len(enriched):
                    cc = [S__AgentCore._verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
                ctx_found = {'shop_id': shop_id, 'note': f'{len(full_shops)} full-coverage shops prefiltered to top {min(len(full_shops), S_SHOP_TOP_N)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': enriched, 'llm_reasoning': llm_reasoning, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
                if cc is not None:
                    ctx_found['constraint_checks'] = cc
                think_found = S__AgentCore._narrate_step(ctx.query, ctx_found, fallback=f'Case B: {len(full_shops)} shops each carry relevant products for all {n_specs} specs. Two-stage selection: (1) `_sort_shops` pre-ranks them by the sum of the best per-spec heuristic title-overlap scores, then the top {len(top_pool)} are kept (cap={S_SHOP_TOP_N}) to limit LLM calls. (2) `_choose_shop_llm` runs a per-spec LLM judge on each top-N shop simultaneously and elects the shop whose candidates have the highest aggregate relevance scores. This two-stage design avoids calling the expensive LLM judge on every shop while still producing a quality-ranked winner when many shops are equally covered. Winning shop_id={shop_id}, product_ids={chosen_ids}. `_pipe_weigh_multi` narrates the per-spec comparison; `_verify_pick` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
                return S__ShopResult(shop_id=str(shop_id), product_ids=list(chosen_ids), think=think_found, leader_products=[dict(lp) if lp else {} for lp in leaders_b], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        if not full_shops:
            spec_scored_case_c = S__AgentCore._filter_spec_floor(spec_scored, S_TWO_SPEC_SCORE_FLOOR)
            if n_specs == 2:
                pair_res = S__AgentCore._pipe_two_spec_resolve(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                if pair_res is not None:
                    return pair_res
            if n_specs == 3:
                c_mode = S__AgentCore._classify_case_c(spec_scored_case_c, specs)
                S_logger.info('_process_shop_query: Case C n_specs=3 resolution_mode=%d (three-spec pipeline fires only for mode=1)', c_mode)
                if c_mode == 1:
                    triple_res = S__AgentCore._pipe_three_spec_resolve(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                    if triple_res is not None:
                        return triple_res
        S_logger.info('_process_shop_query: Case C - no full-coverage shop (%d specs, %d shops after score filtering). Applying anchor-product strategy.', n_specs, len(shop_coverage))
        resolved_pids, case_c_ctx = S__AgentCore._anchor_strategy(specs, spec_scored, shop_coverage, ctx.query, n_specs, is_shop_voucher=bool(params.get('is_shop_voucher', False)), voucher_budget=voucher_budget)
        if not (resolved_pids and len(resolved_pids) == n_specs):
            is_sv = bool(params.get('is_shop_voucher', False)) or 'same shop' in ctx.query.lower()
            empty_cap = S_EMPTY_SHOP_ANCHOR_CAP_VOUCHER if is_sv else S_EMPTY_SHOP_ANCHOR_CAP
            empty_pids, empty_ctx = S__AgentCore._shop_empty_fallback_anchor_resolution(specs, spec_scored_full, ctx.query, n_specs, max_anchor_shops=empty_cap)
            if empty_pids and len(empty_pids) == n_specs:
                resolved_pids, case_c_ctx = (empty_pids, empty_ctx)
                S_logger.info('_process_shop_query: empty-style anchor fallback succeeded (resolution_mode=%s)', case_c_ctx.get('resolution_mode'))
        if resolved_pids and len(resolved_pids) == n_specs:
            resolution_mode = case_c_ctx.get('resolution_mode', 0)
            if resolution_mode == 4:
                fb_case_c = f"Resolution 4: {case_c_ctx.get('partial_shops_evaluated', 0)} shops covering {n_specs - 1}/{n_specs} specs evaluated. Winner shop {case_c_ctx.get('winner_shop_id')} (score={case_c_ctx.get('winner_shop_score')}). Filled missing spec[{case_c_ctx.get('missing_spec_idx')}] ('{case_c_ctx.get('missing_spec_keywords')}') by searching within that shop. Resolved PIDs: {list(resolved_pids)}."
            elif resolution_mode == 5:
                anchor = case_c_ctx.get('anchor', {})
                fb_case_c = f"Resolution 5 (anchor v2 ? re-score top shops): {case_c_ctx.get('tie_note', '')} {case_c_ctx.get('anchor_full_shops_count', 0)} full-coverage shop(s) after re-scoring {len(case_c_ctx.get('anchor_shops_selected', []))} selected shops. Winning shop_id={anchor.get('shop_id')}. Resolved PIDs: {list(resolved_pids)}."
            else:
                anchor = case_c_ctx.get('anchor', {})
                fb_case_c = f"Resolution {resolution_mode} (attempt {case_c_ctx.get('anchor_attempt', 1)}): {case_c_ctx.get('tie_note', '')} Anchor: spec[{anchor.get('spec_idx')}] '{anchor.get('keywords')}' product_id={anchor.get('product_id')} price={anchor.get('price')} shop_id={anchor.get('shop_id')}. Searched remaining specs within that shop. Resolved PIDs: {list(resolved_pids)}."
            think_case_c = S__AgentCore._narrate_step(ctx.query, {'case_c_resolution': case_c_ctx, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_case_c)
            S__AgentCore._pipe_append_step(ctx, think_case_c, [])
            winner_shop = str(case_c_ctx.get('anchor', {}).get('shop_id') or case_c_ctx.get('winner_shop_id', 'resolved'))
            enriched = S__AgentCore._enrich_listings([{'product_id': pid} for pid in resolved_pids])
            leaders_c = [dict(info) for info in enriched]
            pools_c = [[] for _ in range(n_specs)]
            S__AgentCore._pipe_weigh_multi(ctx, leaders_c, pools_c, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [S__AgentCore._verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            pick_lines = '; '.join((f"pid {str(info.get('product_id', ''))} '{str(info.get('title', ''))[:60]}' ₱{info.get('price')}" for info in enriched or []))
            ctx_found: dict = {'shop_id': winner_shop, 'selected_products': enriched, 'llm_reasoning': case_c_ctx.get('filled_specs', []), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            think_found = S__AgentCore._narrate_step(ctx.query, ctx_found, fallback=f'Case C ? no shop had all specs in the filtered pools, so `_anchor_strategy` ran (resolution_mode={resolution_mode}): ' + (f"partial-coverage fill: shop {case_c_ctx.get('winner_shop_id')} covered {n_specs - 1}/{n_specs} specs; missing spec filled by in-shop search." if resolution_mode == 4 else f'anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, re-scored, then Case-B logic elected shop_id={winner_shop}.' if resolution_mode == 5 else f'anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop.') + f' Final shop_id={winner_shop}; per-spec picks: {pick_lines}. All {len(resolved_pids)} product_ids come from that seller.')
            return S__ShopResult(shop_id=winner_shop, product_ids=list(resolved_pids), think=think_found, leader_products=list(leaders_c), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        is_shop_voucher = bool(params.get('is_shop_voucher', False))
        if is_shop_voucher:
            best_per_spec_pids: list[str] = []
            for scored in spec_scored:
                pid = str(scored[0][0].get('product_id', '')) if scored else ''
                if pid:
                    best_per_spec_pids.append(pid)
            if len(best_per_spec_pids) == n_specs:
                S_logger.info('_process_shop_query: anchor exhausted under shop-voucher mode; returning cross-shop top-1 fallback pids=%s', best_per_spec_pids)
                fallback_think = S__AgentCore._narrate_step(ctx.query, {'recommended_product_ids': best_per_spec_pids, 'status': 'success', 'note': f'Anchor strategy could not find a single shop covering all {n_specs} specs. Falling back to top-1 per spec across shops. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=f'Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate per spec (first entry in each scored pool after threshold), which may come from different shops: product_ids={best_per_spec_pids}. This is a last-resort fallback ? it does not guarantee one seller for all items.')
                return S__ShopResult(shop_id='cross-shop-fallback', product_ids=list(best_per_spec_pids), think=fallback_think, leader_products=[], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        end_fail = S__AgentCore._narrate_step(ctx.query, {'recommended_product_ids': S_SENTINEL_PID, 'status': 'failure', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'note': f'Could not find a single shop carrying all {n_specs} required products.'}, fallback=f'Shop task failed: after retrieval, `_score_listings` filtering, Case C bidirectional/three-spec attempts, and `_anchor_strategy`, no seller covers every spec. No cross-shop fallback applies here (non?shop-voucher query). Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}.', force=True)
        S__AgentCore._pipe_finalize(ctx, [S_SENTINEL_PID], 'failure', think=end_fail)
        return None

    @staticmethod
    def _pipe_run_shop(ctx, params: dict) -> None:
        result = S__AgentCore._pipe_process_shop_query(ctx, params)
        if result:
            S__AgentCore._pipe_finalize(ctx, result.product_ids, 'success', think=result.think)

    @staticmethod
    def _pipe_run_shop_voucher(ctx, params: dict) -> None:
        products = params.get('products') or []
        n_specs = len(products)
        if not products:
            S__AgentCore._pipe_finalize(ctx, [S_SENTINEL_PID], 'failure', think='No product specs found in shop voucher query.')
            return
        if n_specs < 2:
            S__AgentCore._pipe_run_voucher(ctx, params)
            return
        voucher = S__AgentCore._norm_voucher(params.get('voucher'))
        allowed_total = S__AgentCore._voucher_ceiling(voucher)
        if not allowed_total or allowed_total <= 0:
            S__AgentCore._pipe_finalize(ctx, [S_SENTINEL_PID], 'failure', think='Could not calculate allowed total from voucher parameters.')
            return
        threshold = float(voucher.get('threshold', 0) or 0.0)
        result = S__AgentCore._pipe_process_shop_query(ctx, params)
        if not result:
            return
        leaders = result.leader_products
        cart_total = sum((float(x.get('price', 0) or 0.0) for x in leaders))
        within_ok = bool(threshold <= cart_total <= allowed_total + 1e-06)
        _window_status = 'within_window' if within_ok else 'below_threshold' if cart_total < threshold else 'above_allowed_total'
        think_window_check = S__AgentCore._narrate_step(ctx.query, {'stage': 'shop_voucher_window_check', 'shop_id': result.shop_id, 'same_shop_product_ids': result.product_ids, 'cart_total': round(cart_total, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'window_status': _window_status, 'within_window': within_ok}, fallback=f'Shop-voucher window check: the same-shop resolution produced product_ids={result.product_ids} (shop_id={result.shop_id}) with cart_total={cart_total:.2f}. The voucher math requires threshold={threshold:.2f} = cart_total = allowed_total={allowed_total:.2f}. Status: {_window_status}. ' + ('Cart is within the voucher window ? proceeding to finalize.' if within_ok else f'Cart exceeds allowed_total by {cart_total - allowed_total:.2f} ? triggering marginal repair: I will re-probe min/max prices per spec inside shop_id={result.shop_id} (`_probe_edges_shop`), build tight marginal price bands (`_build_margin_pools`, score_floor={S_VOUCHER_SCORE_FLOOR}), then `_emit_voucher_result` attempts swap-down until the cart fits [threshold, allowed_total].' if cart_total > allowed_total + 1e-06 else f'Cart is below threshold={threshold:.2f} ? finalizing with failure since the voucher minimum spend is not met.'))
        S__AgentCore._pipe_append_step(ctx, think_window_check, [])
        if cart_total <= allowed_total + 1e-06:
            if within_ok:
                S__AgentCore._pipe_finalize(ctx, result.product_ids, 'success', think=result.think)
            else:
                below_thr = cart_total < threshold
                end_soft = S__AgentCore._narrate_step(ctx.query, {'recommended_product_ids': ','.join(result.product_ids), 'status': 'failure', 'total_before_discount': round(cart_total, 2), 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'within_voucher_window': False, 'note': f"Same-shop cart within allowed_total but outside [threshold, allowed_total] ({('below threshold' if below_thr else 'boundary')}).", 'all_candidate_product_ids': result.all_candidate_product_ids, 'shop_id': result.shop_id}, fallback=f'Shop voucher check failed after same-shop picks: cart total {cart_total:.2f} must sit in [threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}] (allowed_total is the voucher math ceiling from budget/discount/cap). Status failure while keeping cart product_ids={result.product_ids}, shop_id={result.shop_id}.', force=True)
                S__AgentCore._pipe_finalize(ctx, result.product_ids, 'failure', think=end_soft)
            return
        over_note = S__AgentCore._narrate_step(ctx.query, {'shop_id': result.shop_id, 'same_shop_cart_total': round(cart_total, 2), 'allowed_total': round(allowed_total, 2), 'threshold': threshold, 'note': 'Same-shop recommendation exceeds allowed_total; probing min/max per spec in-shop and running marginal-band retrieval + budget repair within this shop.', 'all_candidate_product_ids': result.all_candidate_product_ids}, fallback=f'Shop voucher marginal repair: the same-shop cart total {cart_total:.2f} exceeds allowed_total {allowed_total:.2f}, so I probe min/max per-spec prices inside shop_id={result.shop_id} (`_probe_edges_shop` with priceasc/pricedesc), build tight marginal price bands (`_build_margin_pools`), re-score with `_score_listings` floor {S_VOUCHER_SCORE_FLOOR}, then `_emit_voucher_result` picks/swap-down until the cart fits or I fail the window check. Starting picks: {result.product_ids}.')
        S__AgentCore._pipe_append_step(ctx, over_note, [])
        minima, maxima, probe_calls = S__AgentCore._probe_edges_shop(products, allowed_total, result.shop_id)
        probe_pids = S__AgentCore._gather_result_ids(probe_calls)
        S_logger.info('_run_shop_voucher marginal repair: shop_id=%s allowed_total=%.2f threshold=%.2f n_specs=%d min_prices=%s max_prices=%s', result.shop_id, allowed_total, threshold, n_specs, minima, maxima)
        pools, pool_calls = S__AgentCore._build_margin_pools(products, n_specs, threshold, allowed_total, minima, maxima, ctx.query, S_VOUCHER_SCORE_FLOOR, shop_id=result.shop_id)
        search_calls = probe_calls + pool_calls
        S__AgentCore._pipe_emit_voucher_result(ctx, products, n_specs, threshold=threshold, allowed_total=allowed_total, voucher=voucher, pools=pools, search_calls=search_calls, probe_product_ids=probe_pids, extra_candidate_id_lists=[result.all_candidate_product_ids], marginal_done_extra={'shop_id': result.shop_id, 'shop_voucher_marginal_repair': True, 'same_shop_phase_cart_total': round(cart_total, 2)})

    @staticmethod
    def _pipe_run_voucher(ctx, params: dict) -> None:
        products = params.get('products', [])
        n_specs = len(products)
        if not products:
            S__AgentCore._pipe_finalize(ctx, [S_SENTINEL_PID], 'failure', think='No product specs found in voucher query.')
            return
        voucher = S__AgentCore._norm_voucher(params.get('voucher'))
        allowed_total = S__AgentCore._voucher_ceiling(voucher)
        if not allowed_total or allowed_total <= 0:
            S__AgentCore._pipe_finalize(ctx, [S_SENTINEL_PID], 'failure', think='Could not calculate allowed total from voucher parameters.')
            return
        if n_specs == 2:
            S__AgentCore._pipe_run_two_spec_voucher(ctx, params, products, voucher, float(allowed_total))
            return
        kw_list = [spec.get('keywords', '') for spec in products]
        think_analyze = S__AgentCore._narrate_step(ctx.query, {'product_count': n_specs, 'budget': voucher.get('budget'), 'allowed_total': round(allowed_total, 2), 'products': [{'keywords': spec.get('keywords'), 'price_range': spec.get('price_range')} for spec in products]}, fallback=f"Voucher plan ({n_specs} specs, greedy-fill strategy). Allowed pre-discount cart total = {allowed_total:.2f} (derived from: budget={voucher.get('budget')} minus the discount the voucher gives when threshold={float(voucher.get('threshold', 0) or 0):.2f} is met). This step issues one pricedesc scan per spec (price band 1-{allowed_total:.0f}) to observe the highest in-stock price. That max-price probe tells us which spec is most expensive so we can fill the cart in descending-expense order: filling the most expensive slot first minimises the risk of dead-ends where the remaining budget is too small to satisfy a pricey spec after a cheap one has already consumed headroom. Each greedy slot computes a live ceiling = allowed_total - spent_so_far - reserved_lo_from_other_specs, intersects that with the spec's own price_range, fetches pages 1-2, and uses _elect_best to pick the winner.")
        scan_calls: list = []
        max_prices: list[float] = []
        for spec in products:
            sp = S__AgentCore._spec_to_query(spec, include_price=False)
            sp['price'] = f'1-{allowed_total:.0f}'
            sp['sort'] = 'pricedesc'
            r = S__AgentCore._call_api('find_product', sp)
            scan_calls.append(r)
            found = r.get('result') or []
            max_prices.append(float(found[0].get('price', 0)) if found else 0.0)
        S__AgentCore._pipe_append_step(ctx, think_analyze, scan_calls)
        S_logger.info('_run_voucher: allowed_total=%.2f n_specs=%d max_prices=%s', allowed_total, n_specs, max_prices)
        remaining: list[int] = sorted(range(n_specs), key=lambda i: max_prices[i], reverse=True)
        S_logger.info('_run_voucher: initial processing order=%s', remaining)
        priority_order_meta = [{'spec_idx': i, 'keywords': products[i].get('keywords', ''), 'pricedesc_max_observed': max_prices[i], 'fill_priority': rank + 1} for rank, i in enumerate(remaining)]
        think_priority = S__AgentCore._narrate_step(ctx.query, {'stage': 'greedy_fill_order', 'allowed_total': round(allowed_total, 2), 'threshold': float(voucher.get('threshold', 0) or 0), 'n_specs': n_specs, 'priority_order': priority_order_meta}, fallback=f'Greedy fill order: I observed the highest-priced listing per spec from the `pricedesc` scan and sort specs by that observed maximum descending ? the spec with the most expensive items is filled first (it consumes the most budget, so constraining it early avoids dead ends). Fill priority: ' + ', '.join((f"spec[{i}] '{products[i].get('keywords', '')}' (max?{max_prices[i]:.0f})" for i in remaining)) + f". For each position the algorithm computes a live price band: ceiling = allowed_total - spent_so_far - sum(parsed_lo for remaining unpicked specs); floor = allowed_total/{n_specs} for the first pick, else 1. The intersection with the spec's own `price_range` gives the final search window. Within that window I call `find_product` (pages 1?2), then `_elect_best` to pick the winner.")
        S__AgentCore._pipe_append_step(ctx, think_priority, [])
        picked_products: list[S_ListingRow] = []
        picked_orig_idx: list[int] = []
        picked_pools: list[list] = []
        budget_calls: list = []
        while remaining:
            position = len(picked_products)
            is_anchor = position == 0
            spent = sum((float(p.get('price', 0)) for p in picked_products))
            found_valid = False
            for ci in list(remaining):
                others_ci = [j for j in remaining if j != ci]
                reserved = sum((lo or 0.0 for oi in others_ci for lo, _ in [S__AgentCore._parse_price_opt(products[oi].get('price_range'))]))
                ceiling = allowed_total - spent - reserved
                floor = (allowed_total / n_specs if is_anchor else 1.0) if n_specs > 1 else 1.0
                orig_lo, orig_hi = S__AgentCore._parse_price_opt(products[ci].get('price_range'))
                if n_specs == 1:
                    threshold = float(voucher.get('threshold', 0) or 0)
                    final_lo = max(orig_lo if orig_lo is not None else 0.0, threshold)
                    final_hi = min(orig_hi if orig_hi is not None else float('inf'), allowed_total)
                else:
                    final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
                    final_hi = min(orig_hi if orig_hi is not None else float('inf'), ceiling)
                S_logger.info(f'final_lo: {final_lo}, final_hi: {final_hi}')
                if final_lo > final_hi:
                    S_logger.info('_run_voucher: spec[%d] at position %d: empty intersection (%.2f > %.2f), trying next candidate', ci, position, final_lo, final_hi)
                    continue
                sp = S__AgentCore._spec_to_query(products[ci], include_price=False)
                sp['price'] = f'{final_lo:.0f}-{final_hi:.0f}'
                cands_in_range: list[S_ListingRow] = []
                seen_pids: set[str] = set()
                for pg in range(1, 3):
                    r = S__AgentCore._call_api('find_product', {**sp, 'page': pg})
                    budget_calls.append(r)
                    for row in r.get('result') or []:
                        rpid = str(row.get('product_id', ''))
                        if rpid and rpid not in seen_pids:
                            cands_in_range.append(row)
                            seen_pids.add(rpid)
                if not cands_in_range:
                    S_logger.info('_run_voucher: spec[%d] no results in range %.0f-%.0f, trying next', ci, final_lo, final_hi)
                    continue
                search_q = products[ci].get('query') or products[ci].get('keywords') or ctx.query
                cpids = [str(row.get('product_id', '')) for row in cands_in_range if row.get('product_id')]
                details = S__AgentCore._load_details(cpids)
                chosen = S__AgentCore._elect_best(search_q, cands_in_range, details, only_product_type=bool(products[ci].get('only_product_type', False)), model=S_BACKUP_LLM_)
                if chosen is None:
                    chosen = cands_in_range[0]
                picked_products.append(chosen)
                picked_orig_idx.append(ci)
                picked_pools.append(cands_in_range)
                remaining = [j for j in remaining if j != ci]
                found_valid = True
                S_logger.info('_run_voucher: position %d ? spec[%d] picked product_id=%s price=%.2f range=%.0f-%.0f', position, ci, chosen.get('product_id'), float(chosen.get('price', 0)), final_lo, final_hi)
                _pick_price = float(chosen.get('price', 0) or 0.0)
                _new_spent = sum((float(p.get('price', 0) or 0.0) for p in picked_products))
                _remaining_slots = len(remaining)
                _cand_summary = [{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in cands_in_range[:10]]
                think_pick = S__AgentCore._narrate_step(ctx.query, {'cart_slot': position + 1, 'total_slots': n_specs, 'spec_idx': ci, 'spec_keywords': products[ci].get('keywords', ''), 'price_band_used': f'{final_lo:.0f}-{final_hi:.0f}', 'candidates_found': len(cands_in_range), 'candidates': _cand_summary, 'chosen_product_id': str(chosen.get('product_id', '')), 'chosen_shop_id': str(chosen.get('shop_id', '')), 'chosen_price': round(_pick_price, 2), 'spent_so_far': round(_new_spent, 2), 'budget_remaining': round(allowed_total - _new_spent, 2), 'slots_remaining': _remaining_slots}, fallback=f"Cart slot {position + 1}/{n_specs} filled: spec[{ci}] '{products[ci].get('keywords', '')}' ? product_id={chosen.get('product_id', '')} shop_id={chosen.get('shop_id', '')} price={_pick_price:.2f} (band {final_lo:.0f}?{final_hi:.0f}, {len(cands_in_range)} candidates: [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ?' + str(r.get('price', '')) for r in cands_in_range[:5]))}]; `_elect_best` picked the winner). Spent so far: {_new_spent:.2f} / {allowed_total:.2f}. " + (f'Remaining specs to fill: {_remaining_slots}.' if _remaining_slots > 0 else 'All specs filled ? proceeding to final cart check.'))
                S__AgentCore._pipe_append_step(ctx, think_pick, [])
                break
            if not found_valid:
                S_logger.warning('_run_voucher: no valid candidate at position %d, failing', position)
                already_picked_pids = [str(p.get('product_id', '')) for p in picked_products if p.get('product_id')]
                think_fail = S__AgentCore._narrate_step(ctx.query, {'cart_slot': position, 'n_specs': n_specs, 'allowed_total': round(allowed_total, 2), 'spent_so_far': round(spent, 2), 'already_picked_product_ids': already_picked_pids, 'note': f'No product found for cart slot {position}/{n_specs} that fits within the remaining voucher budget.'}, fallback=f'Greedy voucher fill stalled at cart slot {position}/{n_specs}: no spec produced listings inside the remaining price band after reserving minima from unpicked specs (spent_so_far={spent:.2f}, hard ceiling allowed_total={allowed_total:.2f}). ' + (f'PIDs already chosen: {already_picked_pids}. ' if already_picked_pids else '') + 'Aborting with failure.')
                S__AgentCore._pipe_append_step(ctx, think_fail, budget_calls)
                S__AgentCore._pipe_finalize(ctx, [S_SENTINEL_PID], 'failure', think=f'Could not find a product for cart slot {position}/{n_specs} within the voucher budget constraints (allowed_total={allowed_total:.2f}). ' + (f'Already picked PIDs: {already_picked_pids}.' if already_picked_pids else ''))
                return
        pid_by_spec = {orig_idx: str(picked_products[pos].get('product_id', '')) for pos, orig_idx in enumerate(picked_orig_idx)}
        price_by_spec = {orig_idx: float(picked_products[pos].get('price', 0)) for pos, orig_idx in enumerate(picked_orig_idx)}
        ordered_pids = [pid_by_spec[sidx] for sidx in range(n_specs)]
        total_price = sum(price_by_spec.values())
        enriched = S__AgentCore._enrich_listings([{'product_id': pid_by_spec[sidx], 'title': picked_products[picked_orig_idx.index(sidx)].get('title', ''), 'price': picked_products[picked_orig_idx.index(sidx)].get('price')} for sidx in range(n_specs)])
        leaders_v: list = [None] * n_specs
        pools_v: list = [[]] * n_specs
        for pos, orig_idx in enumerate(picked_orig_idx):
            leaders_v[orig_idx] = picked_products[pos]
            pools_v[orig_idx] = picked_pools[pos] if pos < len(picked_pools) else []
        S__AgentCore._pipe_weigh_multi(ctx, leaders_v, pools_v, products)
        cc = None
        if len(products) == len(enriched):
            cc = [S__AgentCore._verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(products, enriched)]
        fb_done = f"Voucher greedy-fill complete ({n_specs} specs). Pre-discount cart total = {total_price:.2f} vs allowed_total = {allowed_total:.2f} (user budget = {voucher.get('budget')}). The greedy algorithm filled each slot in descending max-price order to minimise dead-ends, constraining each slot to a live price band that reserved minimum spend for remaining specs. `_elect_best` was called per slot to pick the highest-relevance product within the band. `_pipe_weigh_multi` narrated the per-spec candidate comparison; `_verify_pick` checked each winner. Final ordered product_ids={ordered_pids}."
        ctx_done: dict = {'selected_products': enriched, 'total_before_discount': round(total_price, 2), 'budget_constraint': voucher}
        if cc is not None:
            ctx_done['constraint_checks'] = cc
        think_done = S__AgentCore._narrate_step(ctx.query, ctx_done, fallback=fb_done)
        S__AgentCore._pipe_append_step(ctx, think_done, budget_calls)
        S__AgentCore._pipe_finalize(ctx, ordered_pids, 'success')

    @staticmethod
    def _pipe_run_two_spec_voucher(ctx, params: dict, products: list[dict], voucher: dict, allowed_total: float) -> None:
        if len(products) != 2:
            S__AgentCore._pipe_finalize(ctx, [S_SENTINEL_PID], 'failure')
            return
        threshold = float(voucher.get('threshold', 0) or 0.0)
        S_logger.info('_run_two_spec_voucher: start threshold=%.2f allowed_total=%.2f', threshold, allowed_total)
        think_two_spec_plan = S__AgentCore._narrate_step(ctx.query, {'stage': 'two_spec_voucher_init', 'n_specs': 2, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', '')}, fallback=f'Two-spec voucher pipeline start: threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}. Strategy ? I first probe min/max prices for each spec via `_probe_edges` (`priceasc` + `pricedesc` queries within the 1?{allowed_total:.0f} window). Those probe prices anchor two marginal price bands per spec: Band A (high-end): [{threshold}/2, allowed_total - other_min] n spec.price_range; Band B (low-end): [max(threshold - other_max, 0), allowed_total/2] n spec.price_range. Both bands are fetched (pages 1?2, =20 items each), merged and deduplicated by product_id, then batch-scored with `_score_listings`. The two ranked lists (spec[0] and spec[1]) are combined into feasible pairs: first I check if top_A + top_B = allowed_total; if not, I enumerate cross-pairs from the top-5 of each list and pick the pair with the highest sum-of-LLM-scores that satisfies threshold = price_sum = allowed_total.')
        S__AgentCore._pipe_append_step(ctx, think_two_spec_plan, [])
        minima, maxima, probe_calls = S__AgentCore._probe_edges(products, allowed_total)
        S_logger.info('_run_two_spec_voucher: probe edges minima=%s maxima=%s', minima, maxima)
        search_calls: list = list(probe_calls)
        think_probe = S__AgentCore._narrate_step(ctx.query, {'stage': 'price_probe_complete', 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', ''), 'spec_0_min_price': round(float(minima[0]) if minima else 0.0, 2), 'spec_0_max_price': round(float(maxima[0]) if maxima else 0.0, 2), 'spec_1_min_price': round(float(minima[1]) if len(minima) > 1 else 0.0, 2), 'spec_1_max_price': round(float(maxima[1]) if len(maxima) > 1 else 0.0, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Price probes complete. spec[0] '{products[0].get('keywords', '')}': min?{(float(minima[0]) if minima else 0):.2f}, max?{(float(maxima[0]) if maxima else 0):.2f}. spec[1] '{products[1].get('keywords', '')}': min?{(float(minima[1]) if len(minima) > 1 else 0):.2f}, max?{(float(maxima[1]) if len(maxima) > 1 else 0):.2f}. Now computing Band A and Band B for each spec and fetching candidates. spec[0] Band A ceiling = {allowed_total:.2f} - {(float(minima[1]) if len(minima) > 1 else 0):.2f} = {(allowed_total - float(minima[1]) if len(minima) > 1 else allowed_total):.2f}; spec[0] Band B floor = max({threshold:.2f} - {(float(maxima[1]) if len(maxima) > 1 else 0):.2f}, 0) = {(max(threshold - float(maxima[1]), 0) if len(maxima) > 1 else max(threshold, 0)):.2f}.")
        S__AgentCore._pipe_append_step(ctx, think_probe, probe_calls)

        def _norm_band(lo: float, hi: float, price_range: str | None) -> tuple[float, float] | None:
            band = S__AgentCore._clip_band(min(lo, hi), max(lo, hi), price_range)
            if band is None:
                return None
            blo, bhi = band
            if bhi <= 0:
                return None
            return (max(0.0, blo), max(0.0, bhi))

        def _collect_spec_candidates(sidx: int) -> tuple[list[dict], dict[str, Any]]:
            other = 1 - sidx
            spec = products[sidx]
            band_a = _norm_band(threshold / 2.0, allowed_total - float(minima[other] or 0.0), spec.get('price_range'))
            band_b = _norm_band(max(threshold - float(maxima[other] or 0.0), 0.0), allowed_total / 2.0, spec.get('price_range'))
            S_logger.info('_run_two_spec_voucher: spec[%d] computed bands A=%s B=%s (other=%d)', sidx, band_a, band_b, other)
            seen: set[str] = set()
            merged: list[dict] = []
            bands_meta: list[dict[str, float]] = []
            for band in (band_a, band_b):
                if band is None:
                    continue
                lo, hi = band
                hits, calls = S__AgentCore._fetch_band_hits(spec, lo, hi, limit=20)
                search_calls.extend(calls)
                S_logger.info('_run_two_spec_voucher: spec[%d] band %.2f-%.2f fetched=%d', sidx, lo, hi, len(hits))
                bands_meta.append({'floor': round(lo, 2), 'ceiling': round(hi, 2)})
                for row in hits:
                    pid = str(row.get('product_id', '')).strip()
                    if not pid or pid in seen:
                        continue
                    seen.add(pid)
                    merged.append(dict(row))
            S_logger.info('_run_two_spec_voucher: spec[%d] merged unique candidates=%d', sidx, len(merged))
            S_logger.info('_run_two_spec_voucher: spec[%d] merged candidate ids=%s', sidx, [str(x.get('product_id', '')).strip() for x in merged])
            q = spec.get('query') or spec.get('keywords') or ctx.query
            pids = [str(x.get('product_id', '')) for x in merged if x.get('product_id')]
            details = S__AgentCore._load_details(pids)
            scored = S__AgentCore._score_listings(q, merged, details, only_product_type=bool(spec.get('only_product_type', False)))
            S_logger.info('_run_two_spec_voucher: spec[%d] llm scored candidates=%d', sidx, len(scored))
            ranked_rows: list[dict[str, Any]] = []
            for ridx, (prod, sc) in enumerate(scored, start=1):
                row = dict(prod)
                row['_llm_relevance_score'] = float(sc)
                row['_rank'] = ridx
                ranked_rows.append(row)
            ranked_rows.sort(key=lambda r: (-float(r.get('_llm_relevance_score', 0.0)), int(r.get('_rank', 10000))))
            for ridx, row in enumerate(ranked_rows, start=1):
                row['_rank'] = ridx
            top_pid = str(ranked_rows[0].get('product_id', '')).strip() if ranked_rows else ''
            top_sc = float(ranked_rows[0].get('_llm_relevance_score', 0.0)) if ranked_rows else 0.0
            S_logger.info('_run_two_spec_voucher: spec[%d] ranked=%d top_pid=%s top_score=%.2f', sidx, len(ranked_rows), top_pid, top_sc)
            S_logger.info('_run_two_spec_voucher: spec[%d] top ranked values=%s', sidx, [{'pid': str(r.get('product_id', '')).strip(), 'price': float(r.get('price', 0) or 0.0), 'score': float(r.get('_llm_relevance_score', 0.0)), 'rank': int(r.get('_rank', 10000))} for r in ranked_rows[:10]])
            return (ranked_rows, {'bands': bands_meta, 'count': len(ranked_rows)})
        ranked_a, meta_a = _collect_spec_candidates(0)
        ranked_b, meta_b = _collect_spec_candidates(1)
        S_logger.info('_run_two_spec_voucher: candidate meta spec0=%s spec1=%s', meta_a, meta_b)
        top_a_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in ranked_a[:3]]
        top_b_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in ranked_b[:3]]
        think_candidates = S__AgentCore._narrate_step(ctx.query, {'stage': 'candidates_scored', 'spec_0': {'bands': meta_a.get('bands', []), 'ranked_count': meta_a.get('count', 0), 'top_3': top_a_preview}, 'spec_1': {'bands': meta_b.get('bands', []), 'ranked_count': meta_b.get('count', 0), 'top_3': top_b_preview}, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Candidate pools scored. spec[0] '{products[0].get('keywords', '')}': {meta_a.get('count', 0)} candidates from bands {meta_a.get('bands', [])}; top-3 by LLM score: {top_a_preview}. spec[1] '{products[1].get('keywords', '')}': {meta_b.get('count', 0)} candidates from bands {meta_b.get('bands', [])}; top-3 by LLM score: {top_b_preview}. Now selecting the best feasible pair: first try top_A + top_B = {allowed_total:.2f}; if that fails, enumerate pairs from top-5 of each list, score each pair by (sum_llm_scores, prio_spec_score, prio_rank, other_spec_score, other_rank), take the highest-ranked pair satisfying threshold={threshold:.2f} = sum_price = {allowed_total:.2f}.")
        S__AgentCore._pipe_append_step(ctx, think_candidates, [])
        if not ranked_a or not ranked_b:
            top_a_pid = str(ranked_a[0].get('product_id', '')) if ranked_a else None
            top_b_pid = str(ranked_b[0].get('product_id', '')) if ranked_b else None
            fail = S__AgentCore._narrate_step(ctx.query, {'status': 'failure', 'note': 'Could not gather voucher candidates for one or both specs.', 'spec_0': meta_a, 'spec_1': meta_b, 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f"Two-spec voucher pipeline: could not populate both marginal candidate lists. `_probe_edges` + dual-band `_fetch_band_hits` per spec returned empty for one side (allowed_total={allowed_total:.2f}, threshold={threshold:.2f}). Diagnostics ? spec[0] top PID={top_a_pid or 'none'}; spec[1] top PID={top_b_pid or 'none'}.", force=True)
            S__AgentCore._pipe_append_step(ctx, fail, search_calls)
            S__AgentCore._pipe_finalize(ctx, [S_SENTINEL_PID], 'failure', think=fail)
            return
        prio_spec = min([0, 1], key=lambda i: (S__AgentCore._richness_rank(products[i]), i))
        other_spec = 1 - prio_spec
        top_a, top_b = (ranked_a[0], ranked_b[0])
        pa = float(top_a.get('price', 0) or 0.0)
        pb = float(top_b.get('price', 0) or 0.0)
        S_logger.info('_run_two_spec_voucher: top pair check pidA=%s pidB=%s sum=%.2f allowed_total=%.2f', str(top_a.get('product_id', '')), str(top_b.get('product_id', '')), pa + pb, allowed_total)
        if pa + pb <= allowed_total + 1e-06:
            chosen = [top_a, top_b]
            S_logger.info('_run_two_spec_voucher: accepted top pair directly')
        else:

            def _best_feasible_partner(anchor: dict, partner_rows: list[dict]) -> dict[str, Any] | None:
                ap = float(anchor.get('price', 0) or 0.0)
                for p in partner_rows:
                    if ap + float(p.get('price', 0) or 0.0) <= allowed_total + 1e-06:
                        return p
                return None
            pair_rows: list[dict[str, Any]] = []
            for a in ranked_a[:5]:
                b = _best_feasible_partner(a, ranked_b)
                if b is not None:
                    pair_rows.append({'a': a, 'b': b})
            for b in ranked_b[:5]:
                a = _best_feasible_partner(b, ranked_a)
                if a is not None:
                    pair_rows.append({'a': a, 'b': b})
            S_logger.info('_run_two_spec_voucher: generated candidate pairs before dedup=%d', len(pair_rows))
            S_logger.info('_run_two_spec_voucher: candidate pair values before dedup=%s', [{'a_pid': str(pr['a'].get('product_id', '')).strip(), 'a_price': float(pr['a'].get('price', 0) or 0.0), 'a_score': float(pr['a'].get('_llm_relevance_score', 0.0)), 'a_rank': int(pr['a'].get('_rank', 10000)), 'b_pid': str(pr['b'].get('product_id', '')).strip(), 'b_price': float(pr['b'].get('price', 0) or 0.0), 'b_score': float(pr['b'].get('_llm_relevance_score', 0.0)), 'b_rank': int(pr['b'].get('_rank', 10000)), 'sum_price': float(pr['a'].get('price', 0) or 0.0) + float(pr['b'].get('price', 0) or 0.0), 'sum_score': float(pr['a'].get('_llm_relevance_score', 0.0)) + float(pr['b'].get('_llm_relevance_score', 0.0))} for pr in pair_rows])
            dedup: dict[tuple[str, str], dict[str, Any]] = {}
            for pr in pair_rows:
                apid = str(pr['a'].get('product_id') or '').strip()
                bpid = str(pr['b'].get('product_id') or '').strip()
                if not apid or not bpid:
                    continue
                dedup[apid, bpid] = pr
            pairs = list(dedup.values())
            S_logger.info('_run_two_spec_voucher: candidate pairs after dedup=%d', len(pairs))
            S_logger.info('_run_two_spec_voucher: candidate pair values after dedup=%s', [{'a_pid': str(pr['a'].get('product_id', '')).strip(), 'a_price': float(pr['a'].get('price', 0) or 0.0), 'a_score': float(pr['a'].get('_llm_relevance_score', 0.0)), 'a_rank': int(pr['a'].get('_rank', 10000)), 'b_pid': str(pr['b'].get('product_id', '')).strip(), 'b_price': float(pr['b'].get('price', 0) or 0.0), 'b_score': float(pr['b'].get('_llm_relevance_score', 0.0)), 'b_rank': int(pr['b'].get('_rank', 10000)), 'sum_price': float(pr['a'].get('price', 0) or 0.0) + float(pr['b'].get('price', 0) or 0.0), 'sum_score': float(pr['a'].get('_llm_relevance_score', 0.0)) + float(pr['b'].get('_llm_relevance_score', 0.0))} for pr in pairs])
            if not pairs:
                top_a_pid = str(ranked_a[0].get('product_id', '')) if ranked_a else 'none'
                top_b_pid = str(ranked_b[0].get('product_id', '')) if ranked_b else 'none'
                top_a_price = float(ranked_a[0].get('price', 0) or 0.0) if ranked_a else 0.0
                top_b_price = float(ranked_b[0].get('price', 0) or 0.0) if ranked_b else 0.0
                fail = S__AgentCore._narrate_step(ctx.query, {'status': 'failure', 'note': 'No feasible pair found under allowed_total.', 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f'Two-spec voucher: after `_score_listings` ranking, no pair of SKUs had price_sum = allowed_total={allowed_total:.2f} while staying above threshold={threshold:.2f} (pair enumeration from top-ranked rows failed). Top singletons ? spec[0] PID={top_a_pid} @ {top_a_price:.2f}; spec[1] PID={top_b_pid} @ {top_b_price:.2f}.', force=True)
                S__AgentCore._pipe_append_step(ctx, fail, search_calls)
                S__AgentCore._pipe_finalize(ctx, [S_SENTINEL_PID], 'failure', think=fail)
                return
            S_logger.info('_run_two_spec_voucher: tie-break priority spec=%d other=%d', prio_spec, other_spec)

            def _pair_key(pr: dict[str, Any]) -> tuple[float, float, int, float, int]:
                a, b = (pr['a'], pr['b'])
                sum_sc = float(a.get('_llm_relevance_score', 0.0)) + float(b.get('_llm_relevance_score', 0.0))
                score_prio = float((a if prio_spec == 0 else b).get('_llm_relevance_score', 0.0))
                rank_prio = int((a if prio_spec == 0 else b).get('_rank', 10000))
                score_other = float((a if other_spec == 0 else b).get('_llm_relevance_score', 0.0))
                rank_other = int((a if other_spec == 0 else b).get('_rank', 10000))
                return (sum_sc, score_prio, -rank_prio, score_other, -rank_other)
            pairs.sort(key=_pair_key, reverse=True)
            S_logger.info('_run_two_spec_voucher: sorted pair values=%s', [{'a_pid': str(pr['a'].get('product_id', '')).strip(), 'b_pid': str(pr['b'].get('product_id', '')).strip(), 'sum_score': float(pr['a'].get('_llm_relevance_score', 0.0)) + float(pr['b'].get('_llm_relevance_score', 0.0)), 'prio_score': float((pr['a'] if prio_spec == 0 else pr['b']).get('_llm_relevance_score', 0.0)), 'prio_rank': int((pr['a'] if prio_spec == 0 else pr['b']).get('_rank', 10000)), 'sum_price': float(pr['a'].get('price', 0) or 0.0) + float(pr['b'].get('price', 0) or 0.0)} for pr in pairs])
            chosen = [pairs[0]['a'], pairs[0]['b']]
            S_logger.info('_run_two_spec_voucher: selected best pair pidA=%s pidB=%s', str(chosen[0].get('product_id', '')), str(chosen[1].get('product_id', '')))
        _pair_method = 'top-pair direct' if float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0) <= float(ranked_a[0].get('price', 0) or 0.0) + float(ranked_b[0].get('price', 0) or 0.0) + 0.001 and str(chosen[0].get('product_id', '')) == str(ranked_a[0].get('product_id', '')) and (str(chosen[1].get('product_id', '')) == str(ranked_b[0].get('product_id', ''))) else 'partner-search fallback'
        _pair_sum = float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0)
        _sc_a = float(chosen[0].get('_llm_relevance_score', 0.0))
        _sc_b = float(chosen[1].get('_llm_relevance_score', 0.0))
        think_pair_sel = S__AgentCore._narrate_step(ctx.query, {'stage': 'pair_selection', 'method': _pair_method, 'chosen_spec0': {'product_id': str(chosen[0].get('product_id', '')), 'price': chosen[0].get('price'), 'llm_score': round(_sc_a, 1)}, 'chosen_spec1': {'product_id': str(chosen[1].get('product_id', '')), 'price': chosen[1].get('price'), 'llm_score': round(_sc_b, 1)}, 'pair_price_sum': round(_pair_sum, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'prio_spec': prio_spec}, fallback=f'Pair selection ({_pair_method}). The two ranked candidate lists (spec[0] and spec[1]) were combined into feasible pairs satisfying threshold={threshold:.2f} ? price_sum ? allowed_total={allowed_total:.2f}. ' + (f'The top-ranked items from each list (top_A + top_B) had sum_price ? allowed_total so they were accepted directly without needing partner search. ' if _pair_method == 'top-pair direct' else f'The top pair exceeded allowed_total, so a partner-search enumerated the top-5 of each ranked list and found the cheapest feasible partner for each anchor. Candidate pairs were deduplicated and sorted by: (1) sum of LLM relevance scores, (2) priority-spec score (spec[{prio_spec}] has higher richness rank), (3) priority-spec rank, (4) other-spec score, (5) other-spec rank. The highest-ranked feasible pair was selected. ') + f"Selected: spec[0] pid={str(chosen[0].get('product_id', ''))} " + f"@ ?{chosen[0].get('price')} (LLM score={_sc_a:.1f}), " + f"spec[1] pid={str(chosen[1].get('product_id', ''))} " + f"@ ?{chosen[1].get('price')} (LLM score={_sc_b:.1f}). " + f'Combined pre-discount total = {_pair_sum:.2f}.')
        S__AgentCore._pipe_append_step(ctx, think_pair_sel, [])
        ordered_pids = [str(chosen[0].get('product_id', '')).strip(), str(chosen[1].get('product_id', '')).strip()]
        if not ordered_pids[0] or not ordered_pids[1]:
            S__AgentCore._pipe_finalize(ctx, [S_SENTINEL_PID], 'failure')
            return
        total_price = float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0)
        S_logger.info('_run_two_spec_voucher: final product_ids=%s total=%.2f threshold=%.2f allowed_total=%.2f', ordered_pids, total_price, threshold, allowed_total)
        done = S__AgentCore._narrate_step(ctx.query, {'selected_products': S__AgentCore._enrich_listings([{'product_id': ordered_pids[0]}, {'product_id': ordered_pids[1]}]), 'total_before_discount': round(total_price, 2), 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2), 'budget_constraint': voucher, 'spec_candidate_meta': [meta_a, meta_b], 'note': 'Two-spec voucher: dual marginal bands per spec, LLM-scored, then best feasible pair selected. Method: ' + _pair_method + '.'}, fallback=f"Two-spec voucher complete. Pipeline: (1) `_probe_edges` sampled priceasc + pricedesc to anchor min/max prices per spec. (2) Two price bands per spec (Band A = high-end headroom, Band B = low-end headroom) were fetched (pages 1-2, ?20 items each), merged and deduplicated. (3) `_score_listings` assigned LLM relevance scores 0-10 to each candidate. (4) Pairs were formed and ranked; the winning pair was selected via '{_pair_method}'. Chosen product_ids={ordered_pids}. Pre-discount total = {total_price:.2f} (threshold={threshold:.2f}, allowed_total={allowed_total:.2f}, user budget={voucher.get('budget')}).")
        S__AgentCore._pipe_append_step(ctx, done, search_calls)
        S__AgentCore._pipe_finalize(ctx, ordered_pids, 'success')

class S_HelixProductStageGraph:

    class _AbortPipeline(Exception):
        pass
    _STAGE_SEQUENCE: ClassVar[tuple[tuple[str, str], ...]] = (('start', '_log_start'), ('catalog', '_stage_catalog_phase_one'), ('judge', '_stage_initial_judge'), ('judge_branch', '_stage_judge_branch_narration'), ('verify', '_stage_optional_verification_probe'), ('broaden', '_stage_optional_broaden_and_rejudge'), ('coverage', '_stage_coverage_gate_narration'), ('fail_gate', '_stage_fail_if_no_winner'), ('finalize', '_stage_finalize_success'))
    __slots__ = ('ctx', 'params', 'spec', 'api_p', 'constraints', '_pool', 'scored_candidates', 'best', 'jscore', 'fast_accept')

    def __init__(self, ctx: '_PipeCtx', params: dict) -> None:
        self.ctx = ctx
        self.params = params
        specs = params.get('products', [{}])
        self.spec = specs[0] if specs else {}
        self.api_p = S__AgentCore._spec_to_query(self.spec)
        self.constraints = self.spec.get('constraints') or {}
        self._pool = S_HelixCandidateAccumulator()
        self.scored_candidates: list[tuple[dict, float]] | None = None
        self.best: dict | None = None
        self.jscore = 0.0
        self.fast_accept = False

    @property
    def unique(self) -> list[dict]:
        return self._pool.rows

    @property
    def seen(self) -> set[str]:
        return self._pool.seen_ids

    def _sync_pool_legacy(self, unique: list[dict], seen: set[str]) -> None:
        unique[:] = self._pool.rows
        seen.clear()
        seen.update(self._pool.seen_ids)

    @S__lotus_stage_instrument('product.log_start')
    def _log_start(self) -> None:
        S_logger.info('_run_product: start query=%r api_p=%r constraints=%r', self.ctx.query, self.api_p, self.constraints)

    @S__lotus_stage_instrument('product.catalog')
    def _stage_catalog_phase_one(self) -> None:
        phase1_calls: list = []
        r1 = S__AgentCore._call_api('find_product', {**self.api_p, 'page': 1})
        phase1_calls.append(r1)
        S_HelixListingVault.absorb_into(self._pool, r1)
        top_preview = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in self._pool.top_n(5)]
        think_search = S__AgentCore._narrate_step(self.ctx.query, {'search_query': self.api_p.get('q', ''), 'price_filter': self.api_p.get('price'), 'service_filter': self.api_p.get('service'), 'total_results': len(self._pool.rows), 'top_candidates': top_preview, 'hypothetical_title': self.spec.get('hypothetical_title'), 'constraints': self.constraints}, fallback=f"Phase 1 ? initial catalog search. I issued `find_product` for '{self.api_p.get('q', '')}' (price={self.api_p.get('price', 'any')}, service={self.api_p.get('service', 'any')}) with page=1 only. Starting with a single page is intentional: if the LLM judge scores the top result at ?{S_FAST_ACCEPT_SCORE}/10 we fast-accept and skip the more expensive broadening calls, saving latency and budget. Page 1 returned {len(self._pool.rows)} unique candidates. Top candidates by position: {top_preview}. " + (f"The parser's hypothetical seller title ('{self.spec.get('hypothetical_title', '')}') is available as a secondary probe query if the pool stays small. " if self.spec.get('hypothetical_title') else '') + (f'Structured constraints to satisfy: {self.constraints}. ' if self.constraints else ''))
        S__AgentCore._pipe_append_step(self.ctx, think_search, phase1_calls)

    @S__lotus_stage_instrument('product.judge')
    def _stage_initial_judge(self) -> None:
        self.best = S__AgentCore._product_judge_pool(self.ctx.query, self._pool.rows, self.spec)
        self.jscore = float(self.best.get('_llm_relevance_score', 0.0)) if self.best else 0.0
        self.fast_accept = bool(self.best) and self.jscore >= S_FAST_ACCEPT_SCORE
        S_logger.debug('_run_product: initial_pick pid=%s jscore=%.2f fast_accept=%s', str(self.best.get('product_id', '') or '') if self.best else None, float(self.jscore), bool(self.fast_accept))

    @S__lotus_stage_instrument('product.judge_branch')
    def _stage_judge_branch_narration(self) -> None:
        _judge_pid = str(self.best.get('product_id', '') or '') if self.best else 'none'
        _judge_title = str(self.best.get('title', '') or '')[:80] if self.best else ''
        _judge_price = self.best.get('price') if self.best else None
        if self.fast_accept:
            _decision_branch = 'fast_accept'
            _decision_reason = f"The LLM judge scored the leading candidate pid={_judge_pid} ('{_judge_title}' @ ?{_judge_price}) at {self.jscore:.1f}/10, which meets the fast-accept threshold of {S_FAST_ACCEPT_SCORE}. Decision: fast-accept this pick. A single verification probe with an adapted query will be run next (HyDE seller-vocab / drop service / shorten keywords / page 2) to cross-check the pick against listings the original query may have missed, but the winner is already provisionally chosen."
        elif not self.best:
            _decision_branch = 'broaden_no_pick'
            _decision_reason = f'The LLM judge found no scoreable candidates on page 1. Decision: enter full broadening phase ? page 2, service relaxation, short-keyword trim, and HyDE probe.'
        else:
            _decision_branch = 'broaden_low_score'
            _decision_reason = f"The LLM judge scored the leading candidate pid={_judge_pid} ('{_judge_title}' @ ?{_judge_price}) at {self.jscore:.1f}/10, which is at or below the low-confidence threshold of {S_LOW_JUDGE_SCORE}. Decision: do not fast-accept. Enter broadening phase to widen the candidate pool before re-judging: page 2 adds fresher listings; dropping the service filter tests whether the constraint is too narrow; the short-keyword probe catches sellers using abbreviated titles; the HyDE probe uses seller-style vocabulary from the parser's hypothetical title to surface results user phrasing misses."
        think_judge_decision = S__AgentCore._narrate_step(self.ctx.query, {'judge_decision': {'product_id': _judge_pid, 'title': _judge_title, 'price': _judge_price, 'score': round(self.jscore, 1)}, 'branch': _decision_branch, 'fast_accept_threshold': S_FAST_ACCEPT_SCORE, 'low_score_threshold': S_LOW_JUDGE_SCORE, 'reasoning': _decision_reason}, fallback=_decision_reason)
        S__AgentCore._pipe_append_step(self.ctx, think_judge_decision, [])

    @S__lotus_stage_instrument('product.verify')
    def _stage_optional_verification_probe(self) -> None:
        if self.fast_accept and S__AgentCore._product_probe_time_ok():
            legacy_unique, legacy_seen = self._pool.as_legacy()
            S__AgentCore._product_verification_probe(self.ctx, self.spec, self.api_p, self.best, self.jscore, legacy_unique, legacy_seen)

    @S__lotus_stage_instrument('product.broaden')
    def _stage_optional_broaden_and_rejudge(self) -> None:
        if not (not self.fast_accept and (not self.best or self.jscore <= S_LOW_JUDGE_SCORE)):
            return
        phase2_calls: list = []
        probes_allowed = S__AgentCore._product_probe_time_ok()
        if probes_allowed:
            r2 = S__AgentCore._call_api('find_product', {**self.api_p, 'page': 2})
            phase2_calls.append(r2)
            S_HelixListingVault.absorb_into(self._pool, r2)
            if self.api_p.get('service'):
                relaxed = {k: v for k, v in self.api_p.items() if k != 'service'}
                rr = S__AgentCore._call_api('find_product', {**relaxed, 'page': 1})
                phase2_calls.append(rr)
                S_HelixListingVault.absorb_into(self._pool, rr)
            q_raw = (self.api_p.get('q') or '').replace(' only', '').strip()
            words = q_raw.split()
            if len(words) > 2:
                rs = S__AgentCore._call_api('find_product', {'q': ' '.join(words[:2]), 'page': 1})
                phase2_calls.append(rs)
                S_HelixListingVault.absorb_into(self._pool, rs)
            if len(self._pool.rows) < 10:
                hyde_q = S__AgentCore._seller_hyde_query(self.spec)
                api_q_norm = (self.api_p.get('q') or '').lower()
                if hyde_q and hyde_q != api_q_norm:
                    hyde_params: dict = {'q': hyde_q, 'page': 1}
                    if self.api_p.get('price'):
                        hyde_params['price'] = self.api_p['price']
                    rh = S__AgentCore._call_api('find_product', hyde_params)
                    phase2_calls.append(rh)
                    S_HelixListingVault.absorb_into(self._pool, rh)
        _probes_run: list[str] = []
        if probes_allowed:
            _probes_run.append('page 2 of the same query (catches new listings or pagination gaps)')
            if self.api_p.get('service'):
                _probes_run.append(f"service-filter dropped (original filter '{self.api_p.get('service')}' may be too narrow; testing broader inventory)")
            if len((self.api_p.get('q') or '').replace(' only', '').split()) > 2:
                _probes_run.append("short 2-word keyword query (sellers often use abbreviated titles that don't match the full keyword string)")
            if len(self._pool.rows) < 10:
                _probes_run.append(f"HyDE seller-vocabulary probe ('{self.spec.get('hypothetical_title', 'n/a')}' ? extracted tokens): uses the parser-generated seller-style title to surface listings written in trade vocabulary the user didn't use")
        _broaden_intro = f'Low-confidence judge score ({self.jscore:.1f} ? {S_LOW_JUDGE_SCORE}) on page 1. ' if self.best else 'No usable candidates on page 1. '
        if not probes_allowed:
            _broaden_body = f'Broadening was skipped because elapsed time passed {S_PRODUCT_PROBE_ELAPSED_MAX:.0f}s ? running under the session deadline. Using whatever was found so far ({len(self._pool.rows)} candidates).'
        else:
            _broaden_body = f'Running {len(_probes_run)} broadening probe(s) in sequence: ' + '; '.join((f'({i + 1}) {p}' for i, p in enumerate(_probes_run))) + f". Each probe's hits are deduplicated by product_id and merged into the pool. After broadening the pool contains {len(self._pool.rows)} distinct products. The LLM judge will re-rank the entire merged pool to select the final winner."
        fallback_broaden = _broaden_intro + _broaden_body
        think_broaden = S__AgentCore._narrate_step(self.ctx.query, {'search_query': self.api_p.get('q', ''), 'broaden_reason': _broaden_intro.strip(), 'probes_run': _probes_run, 'total_results_after_broadening': len(self._pool.rows), 'constraints': self.constraints, 'probes_skipped_deadline': not probes_allowed}, fallback=fallback_broaden)
        S__AgentCore._pipe_append_step(self.ctx, think_broaden, phase2_calls)
        constraints_meaningful = isinstance(self.constraints, dict) and len(self.constraints) >= 1
        cap_slice = self._pool.rows[:S_PRODUCT_BATCH_SCORE_CAP]
        if self._pool.rows and constraints_meaningful and S__AgentCore._product_finalise_time_ok():
            cand_pids = [str(p.get('product_id', '') or '') for p in cap_slice if p.get('product_id')]
            S__AgentCore._load_details(cand_pids)
            self.scored_candidates = S__AgentCore._score_listings(str(self.spec.get('query') or self.spec.get('keywords') or self.ctx.query), cap_slice, S__detail_cache, only_product_type=bool(self.spec.get('only_product_type', False)))
            S_logger.info('_run_product: batch_scored %d candidates', len(self.scored_candidates or []))
        self.best = S__AgentCore._product_judge_pool(self.ctx.query, self._pool.rows, self.spec)

    @S__lotus_stage_instrument('product.coverage')
    def _stage_coverage_gate_narration(self) -> None:
        _pre_gate_pid = str(self.best.get('product_id', '') or '') if self.best else None
        self.best = S__AgentCore._product_apply_coverage_gate(self.spec, self.best, self.scored_candidates)
        _post_gate_pid = str(self.best.get('product_id', '') or '') if self.best else None
        if self.best is not None and _pre_gate_pid is not None and (_post_gate_pid != _pre_gate_pid) and self.scored_candidates:
            _gate_pre_cov = S__AgentCore._attr_coverage(next((p for p, _ in self.scored_candidates if str(p.get('product_id', '')) == _pre_gate_pid), {}), S__detail_cache.get(_pre_gate_pid, {}), self.spec.get('constraints') or {})
            _gate_post_cov = S__AgentCore._attr_coverage(self.best, S__detail_cache.get(_post_gate_pid, {}), self.spec.get('constraints') or {})
            think_gate = S__AgentCore._narrate_step(self.ctx.query, {'coverage_gate': {'replaced_pid': _pre_gate_pid, 'replaced_coverage': round(_gate_pre_cov, 2), 'new_pid': _post_gate_pid, 'new_coverage': round(_gate_post_cov, 2), 'constraints': self.spec.get('constraints') or {}}, 'reasoning': f"The attribute-coverage gate fired: the LLM judge's pick (pid={_pre_gate_pid}) had a relevance score below 8.0 AND satisfied only {_gate_pre_cov * 100:.0f}% of the structured constraints. A challenger (pid={_post_gate_pid}) was found in the batch-scored pool with coverage {_gate_post_cov * 100:.0f}% ? at least 30 percentage points higher and a batch score ? 6.0. The gate swaps the winner to the challenger because attribute coverage (brand, color, material, size, etc.) is a more reliable signal than title-keyword overlap alone when the judge is uncertain."}, fallback=f"Attribute-coverage gate: the initial judge pick (pid={_pre_gate_pid}, coverage={_gate_pre_cov * 100:.0f}%) was replaced by pid={_post_gate_pid} (coverage={_gate_post_cov * 100:.0f}%) because the challenger satisfies significantly more of the structured constraints {self.spec.get('constraints') or {}} while still scoring ? 6.0 on the batch scorer. Coverage is measured as the fraction of constraint values that appear in the candidate's title, attributes, or SKU options.")
            S__AgentCore._pipe_append_step(self.ctx, think_gate, [])

    @S__lotus_stage_instrument('product.fail_gate')
    def _stage_fail_if_no_winner(self) -> None:
        if self.best:
            return
        S_logger.info('_run_product: no_selection')
        S__AgentCore._pipe_finalize(self.ctx, [S_SENTINEL_PID], 'failure', think='No suitable product matched the constraints.')
        raise S_HelixProductStageGraph._AbortPipeline

    @S__lotus_stage_instrument('product.finalize')
    def _stage_finalize_success(self) -> None:
        pid = str(self.best.get('product_id', '') or '')
        S_logger.info('_run_product: selected pid=%s price=%r title_prefix=%r', pid, self.best.get('price'), str(self.best.get('title', '') or '')[:120])
        S__AgentCore._pipe_weigh_single(self.ctx, self.best, self._pool.rows, self.spec)
        constraint_check = S__AgentCore._verify_pick(title=self.best.get('title', ''), price=self.best.get('price'), parsed_spec=self.spec)
        final_alts = S__AgentCore._m_top_alternatives_for_narration(self.best, self._pool.rows, self.spec, self.ctx.query, n=2, with_title=True)
        compare_clause = S__AgentCore._m_clause_compare_single(self.best, final_alts, self.ctx.query, self.spec)
        llm_reason = str(self.best.get('_llm_reason', '') or '').strip()
        _cc_note = ''
        if constraint_check:
            _matched = constraint_check.get('keywords_matched') or []
            _missing = constraint_check.get('keywords_missing') or []
            _price_note = constraint_check.get('price_note') or ''
            _overall = constraint_check.get('overall_note') or ''
            _cc_note = f' Keyword check: matched={_matched}' + (f', missing={_missing}' if _missing else ', no missing keywords') + f'. Price check: {_price_note}. Overall: {_overall}.'
        fb_text = f"Final selection: product_id={pid} title='{str(self.best.get('title', ''))[:100]}' price={self.best.get('price')} service={self.best.get('service')}. " + (f"LLM judge reason: '{llm_reason}'. " if llm_reason else 'No LLM reason recorded ? winner chosen by heuristic score ranking. ') + _cc_note + compare_clause
        detail = S__detail_cache.get(pid, {})
        think_sel = S__AgentCore._narrate_step(self.ctx.query, {'selected': {'product_id': pid, 'title': self.best.get('title', ''), 'price': self.best.get('price'), 'service': self.best.get('service'), 'attributes': detail.get('attributes', {}) if isinstance(detail, dict) else {}, 'sku_options_sample': list((detail.get('sku_options', {}) if isinstance(detail, dict) else {}).values())[:3]}, 'constraints': {'price_range': self.spec.get('price_range'), 'service': self.spec.get('service'), 'keywords': self.spec.get('keywords'), 'required_attrs': self.constraints}, 'constraint_check': constraint_check, 'alternatives': final_alts, 'llm_reason': llm_reason}, fallback=fb_text)
        S__AgentCore._pipe_finalize(self.ctx, [pid], 'success', think=think_sel, llm_reason=llm_reason)

    def run(self) -> None:
        try:
            stage_idx = 0
            while stage_idx < len(self._STAGE_SEQUENCE):
                _stage_id, method_name = self._STAGE_SEQUENCE[stage_idx]
                S_LotusTelemetryLattice.relay_stage(f'product.stage.{_stage_id}')
                getattr(self, method_name)()
                stage_idx += 1
        except S_HelixProductStageGraph._AbortPipeline:
            return

class S_AxiomBenchmarkGate:
    __slots__ = ('_probe',)

    def __init__(self) -> None:
        self._probe: S_LotusIngressProbe | None = None

    def receive(self, problem_data: dict) -> dict:
        if not S_LotusTelemetryLattice.assert_payload_shape(problem_data):
            S_logger.warning('AxiomBenchmarkGate: payload missing required keys')
        self._probe = S_LotusTelemetryLattice.probe_payload(problem_data)
        S_LotusTelemetryLattice.relay_stage('ingress.accept', f'chars={self._probe.query_chars} tokens={self._probe.query_tokens}')
        return problem_data

    @property
    def probe(self) -> S_LotusIngressProbe | None:
        return self._probe

class S_AxiomSessionLauncher:
    __slots__ = ('_ingress', '_director')

    def __init__(self, ingress: S_AxiomBenchmarkGate | None=None, director: S_HelixPipelineDirector | None=None) -> None:
        self._ingress = ingress or S_AxiomBenchmarkGate()
        self._director = director or S__HELIX_PIPELINE_DIRECTOR

    def _prepare_runtime(self) -> None:
        if not S__HELIX_MANIFEST.validate():
            S_logger.warning('AxiomSessionLauncher: runtime manifest validation failed')
        S__AgentCore._bibi_sync_module_model_chains()
        profile = S_PrismInferenceProfileSnapshot.capture()
        S_logger.info('AxiomSessionLauncher launch provider=%s bearer_present=%s', profile.provider, profile.bearer_present)

    @S__lotus_stage_instrument('runtime.launch')
    def launch(self, problem_data: dict) -> list[dict]:
        self._prepare_runtime()
        accepted = self._ingress.receive(problem_data or {})
        ctx = S__PipeCtx()
        return S__AgentCore.run(ctx, accepted)

def S_agent_main(problem_data: dict) -> list[dict]:
    return S_AxiomSessionLauncher().launch(problem_data)

def S__exec_tool(name, params):
    reg = name if name.startswith('S_') else 'S_' + name
    return {**execute_tool_call(reg, params), 'name': name}


import json
import logging
import re
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import defaultdict
from collections.abc import Callable, Sequence
from os import getenv
from typing import Any, NamedTuple, TypeVar
from urllib.parse import quote_plus
from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call
logging.basicConfig(level=logging.INFO)
V_logger = logging.getLogger(__name__)
V_ListingRow = dict[str, Any]
V_SpecEntry = dict[str, Any]
V_CHUTES_MODEL_TABLE = {'PRODUCT_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.2-TEE', 'VOUCHER_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.2-TEE', 'PRODUCT_RANK_MODEL': 'deepseek-ai/DeepSeek-V3.2-TEE', 'FINAL_FALLBACK_MODEL': 'google/gemma-4-31B-turbo-TEE', 'BACKUP_LLM_MODEL': 'deepseek-ai/DeepSeek-V3.2-TEE', 'SHOP_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.2-TEE', 'PICK_CHAIN': ['google/gemma-4-31B-turbo-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE'], 'SCORE_CHAIN': ['deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'google/gemma-4-31B-turbo-TEE']}
V_OPENROUTER_MODEL_TABLE = {'PRODUCT_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'PRODUCT_RANK_MODEL': 'deepseek/deepseek-chat-v3.1', 'FINAL_FALLBACK_MODEL': 'google/gemma-4-31b-it', 'BACKUP_LLM_MODEL': 'deepseek/deepseek-chat-v3.1', 'SHOP_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']}
V_MULTI_PRODUCT_SPLIT_REGEX = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
V_BUDGET_VOUCHER_REGEX = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
V__LLM_JSON_FENCE_RE = re.compile('```json?\\s*|```\\s*')
V__LLM_THINK_RE = re.compile('<think(?:ing)?>.*?</think(?:ing)?>', re.DOTALL | re.IGNORECASE)
V__LLM_REASONING_RE = re.compile('<reasoning>.*?</reasoning>', re.DOTALL | re.IGNORECASE)
V__JSON_ARRAY_IN_TEXT_RE = re.compile('\\[.*\\]', re.DOTALL)
V__JSON_OBJECT_IN_TEXT_RE = re.compile('\\{.*\\}', re.DOTALL)
V_RANK_STOPWORDS = frozenset({'its', 'by', 'my', 'me', 'over', 'find', 'or', 'get', 'have', 'is', 'made', 'more', 'looking', 'need', 'age', 'to', 'should', 'above', 'third', 'finish', 'less', 'on', 'would', 'in', 'buy', 'at', 'am', 'price', 'from', 'under', 'second', 'below', 'shop', 'than', 'use', 'has', 'with', 'brand', 'im', 'available', 'it', 'budget', 'for', 'will', 'sells', 'supports', 'replacement', 'and', 'offering', 'want', 'also', 'that', 'first', 'please', 'item', 'voucher', 'support', 'between', 'of', 'be', 'can', 'using', 'the', 'i', 'show', 'a', 'both', 'pesos', 'this', 'these', 'an', 'priced', 'discount', 'php', 'compatible', 'items'})
V_PARSE_STOPWORDS = {'its', 'by', 'my', 'me', 'lazmall', 'option', 'or', 'get', 'those', 'just', 'focus', 'more', 'shipping', 'type', 'purchase', 'five', 'need', 'to', 'should', 'sized', 'cash', 'returns', 'delivery', 'quick', 'offers', 'lastly', 'in', 'family', 'greater', 'at', 'from', 'price', 'under', 'use', 'shop', 'second', 'than', 'costs', 'another', 'product', 'belongs', 'lazflash', 'stores', 'available', 'capacity', 'budget', 'two', 'it', 'deals', 'will', 'replacement', 'benefits', 'want', 'official', 'called', 'help', 'store', 'do', 'please', 'like', 'between', 'be', 'can', 'them', 'using', 'themed', 'show', 'via', 'these', 'search', 'size', 'such', 'same', 'priced', 'you', 'an', 'fits', 'items', 'named', 'one', 'four', 'over', 'find', 'have', 'was', 'within', 'products', 'are', 'made', 'been', 'looking', 'all', 'each', 'above', 'finish', 'three', 'less', 'on', 'specifically', 'buy', 'eu', 'has', 'with', 'pay', 'im', 'comes', 'for', 'sells', 'supports', 'and', 'offering', 'also', 'that', 'first', 'cost', 'item', 'voucher', 'support', 'of', 'weighing', 'category', 'the', 'guaranteed', 'both', 'pesos', 'about', 'this', 'options', 'authenticity', 'perks', 'discount', 'payment', 'php', 'compatible', 'is'}
V_RANK_REPLACEWORDS = {'ballpoint': 'ball'}
V_SESSION_TIMEOUT_SEC = 250.0
V_SENTINEL_PID = '0'
V_DEFAULT_QUERY = 'product'
V_SEARCH_API_PATH = '/search/find_product'
V_MAX_RPM = 90
V_RATE_WINDOW_SECS = 60.0
V_MIN_CALL_INTERVAL_SECS = 0.7
V_API_GAP_SECS = 0.5
V_API_MAX_RETRIES = 3
V_API_BACKOFF_SECS = 1.0
V_LLM_RETRY_MAX = 1
V_RESULT_TRIM_MAX = 10
V_FAST_ACCEPT_SCORE = 8.0
V_LOW_JUDGE_SCORE = 6.0
V_LLM_NULL_PRODUCT_IDS = frozenset({'', 'none', 'undefined', 'n/a', 'null', '0'})
V_PRODUCT_PROBE_ELAPSED_MAX = 220.0
V_PRODUCT_FINALISE_ELAPSED_MAX = 250.0
V_ANCHOR_TIMEOUT_SEC = 10.0
V_POOL_LIMIT = 10
V_PRICE_DIVISOR = 100000
V_SHOP_SCORE_MIN = 6.0
V_SHOP_TOP_N = 7
V_ANCHOR_SHOP_LIMIT = 12
V_SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS = frozenset()
V_RICHNESS_RANK_SENTINEL = 10000
V_EMPTY_SHOP_ANCHOR_CAP = 8
V_EMPTY_SHOP_ANCHOR_CAP_VOUCHER = 4
V_TWO_SPEC_TOP_SHOPS = 6
V_TWO_SPEC_BIDIR_POOL_CAP = 60
V_TWO_SPEC_COLLECT_CAP = 30
V_TWO_SPEC_SCORE_FLOOR = 5.0
V_SPEC_SCORE_PARALLEL_MAX = 3
V_CHOOSE_SHOP_PARALLEL_MAX = 8
V_THREE_SPEC_TOP_SHOPS = 3
V_THREE_SPEC_POOL_CAP = 60
V_THREE_SPEC_PER_SHOP_LIMIT = 10
V_THREE_SPEC_COLLECT_CAP = 20
V_RANK_SKIP_SHOP_ID = 1
V_RANK_SKIP_NO_OTHER_SPEC_HIT = 2
V_RANK_SKIP_ANCHOR_PRICE = 3
V_RANK_SKIP_VOUCHER_BAND = 4
V_RANK_SKIP_VOUCHER_PRICE_HIT = 5
V_VOUCHER_SCORE_FLOOR = 5.0
V_VOUCHER_GREEDY_PICK_BY_SELF_CONSISTENCY = True
V_VOUCHER_SELF_CONSISTENCY_GAP = 1.5
V_MIN_SWAP_DELTA = 1.0
V_BUDGET_SWAP_LIMIT = 64
V_PRODUCT_TASK_SHORTLIST = 10
V_PRODUCT_BATCH_SCORE_CAP = 15
V_PRODUCT_ENABLE_SELF_CONSISTENCY = True
V_PRODUCT_SELF_CONSISTENCY_GAP = 1.5
V_ONLY_TYPE_NOTE: str = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
V_PROMPT_PREAMBLE = 'Input format: a JSON object with:\n  * "query" ? the raw user request (always present).\n  * "regex_hints" (optional) ? deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) ? catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals ? your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
V_SYSTEM_PROMPT_PARSE_PRODUCT = V_PROMPT_PREAMBLE + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * Exclude any service/shipping wording.\n  * Fuse "<number> <unit>" pairs into one token using the standard short form (e.g. "10 ml" -> "10ml").\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n\nRules for price_range:\n  * "500-1200" -> bounded, "500-" -> min only, "-1200" -> max only, null if not stated.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\nRules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
V_SYSTEM_PROMPT_PARSE_SHOP = V_PROMPT_PREAMBLE + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
V_SYSTEM_PROMPT_PARSE_VOUCHER = V_PROMPT_PREAMBLE + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
V_SYSTEM_PROMPT_BATCH_SCORER = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" ? any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant ? do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
V_SYSTEM_PROMPT_ITEM_JUDGE = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for ? compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 ? every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 ? every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 ? most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 ? core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 ? partial product-type match with multiple misses.\n  0-1 ? wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
V_SYSTEM_PROMPT_VOUCHER_ITEM_JUDGE = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for - compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 - every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 - every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 - most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 - core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 - partial product-type match with multiple misses.\n  0-1 - wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nGROUNDING RULES FOR \'reason\' (CRITICAL - violating these triggers automatic reason rewrite):\n- The \'reason\' field MUST quote or paraphrase ACTUAL values that appear in the selected candidate\'s title, attributes, or sku_options_preview. Every claim must be verifiable from that candidate\'s data.\n- NEVER claim a brand, color, material, or model match that is not literally present in the candidate\'s title/attributes/sku_options_preview. If the user asked for brand "X" and no candidate contains "X" in its data, do NOT write "matches brand X".\n- If no candidate truly matches a key user requirement (brand/model/color/spec), phrase the reason honestly: \'<requirement> not explicitly found in candidate data; selected <closest_match> as best proxy based on <actual matching field>\'.\n- Use only descriptors grounded in the candidate\'s data or neutral phrasing ("best available match", "closest proxy", "product type matches but brand not confirmed"). Fabricated matches will be detected and replaced.\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
V_TRACE_EVENT_FIELD_NAMES = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
V_PARSE_PROMPT_BY_TASK = {'product': V_SYSTEM_PROMPT_PARSE_PRODUCT, 'shop': V_SYSTEM_PROMPT_PARSE_SHOP, 'voucher': V_SYSTEM_PROMPT_PARSE_VOUCHER}
V_PARSE_MODEL_BY_TASK = {'product': V_OPENROUTER_MODEL_TABLE['PRODUCT_PARSE_MODEL'], 'shop': V_OPENROUTER_MODEL_TABLE['SHOP_PARSE_MODEL'], 'voucher': V_OPENROUTER_MODEL_TABLE['VOUCHER_PARSE_MODEL']}
V_trace_thread_local = threading.local()
V_pipeline_start_time: float = 0.0
V_product_detail_cache: dict[str, dict] = {}
V_product_detail_cache_lock = threading.Lock()
V_PRODUCT_DETAIL_CHUNK_SIZE = 10
V_last_tool_call_timestamp: float = 0.0

class V_RateLimiter:
    """Token-bucket style rate limiter (RPM cap + minimum inter-call gap)."""

    def __init__(self, max_rpm: int, window: float, min_gap: float) -> None:
        self.max_rpm = max_rpm
        self.window = window
        self.min_gap = min_gap
        self.history: list[float] = []
        self.lock = threading.Lock()

    def compute_delay(self, now: float) -> float:
        expiry = now - self.window
        while self.history and self.history[0] <= expiry:
            self.history.pop(0)
        delay = 0.0
        if self.history:
            gap = now - self.history[-1]
            if gap < self.min_gap:
                delay = self.min_gap - gap
        if len(self.history) >= self.max_rpm:
            delay = max(delay, self.window - (now - self.history[0]))
        return delay

    def acquire(self) -> None:
        while True:
            with self.lock:
                now = time.monotonic()
                wait = self.compute_delay(now)
                if wait <= 0:
                    self.history.append(now)
                    return
            time.sleep(wait)
V__K = TypeVar('_K')

def V_parallel_execute(keyed_tasks: dict[V__K, Callable[[], Any]], *, max_workers: int) -> dict[V__K, Any]:
    """Run callables concurrently; return results keyed like *keyed_tasks*."""
    if not keyed_tasks:
        return {}
    workers = min(max_workers, max(1, len(keyed_tasks)))
    results: dict[V__K, Any] = {}
    with ThreadPoolExecutor(max_workers=workers) as executor:
        future_to_key = {executor.submit(fn): key for key, fn in keyed_tasks.items()}
        for future in as_completed(future_to_key):
            results[future_to_key[future]] = future.result()
    return results

class V_TracedHttpProxy:
    """Wraps a ProxyClient to record every HTTP round-trip in the trace buffer."""

    def __init__(self, upstream: ProxyClient, label: str) -> None:
        self.upstream = upstream
        self.label = label

    def __getattr__(self, name: str):
        return getattr(self.upstream, name)

    def roundtrip(self, method: str, path: str, params: Any=None, json_data: Any=None, **kw):
        t0 = time.time()
        resp = None
        try:
            if method == 'POST':
                resp = self.upstream.post(path, json_data=json_data, **kw)
            else:
                resp = self.upstream.get(path, params=params, **kw)
            return resp
        finally:
            V_record_http_trace_event(self.label, method, path, (time.time() - t0) * 1000, resp, params=params, json_data=json_data)

    def post(self, path: str, json_data=None, **kw):
        return self.roundtrip('POST', path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        return self.roundtrip('GET', path, params=params, **kw)

class V_ShopResolutionResult(NamedTuple):
    """Resolved same-shop multi-spec result (shop phase only - no final emit)."""
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]

class V_PipelineCtxMgr:
    """Mutable state threaded through all pipeline functions for a single agent run."""

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query: str = ''

class V_SingleProductOrchestrator:
    """Stages the single-product pipeline (structure only; behaviour matches prior ``pipeline_run_single_product``)."""

    class AbortPipeline(Exception):
        """Control-flow sentinel: successful early exit after failure finalise (not an error)."""
    __slots__ = ('ctx', 'params', 'spec', 'api_p', 'constraints', 'unique', 'seen', 'scored_candidates', 'best', 'jscore', 'fast_accept')

    def __init__(self, ctx: 'PipelineCtxMgr', params: dict) -> None:
        self.ctx = ctx
        self.params = params
        specs = params.get('products', [{}])
        self.spec = specs[0] if specs else {}
        self.api_p = V_spec_to_find_product_query(self.spec)
        self.constraints = self.spec.get('constraints') or {}
        self.unique: list[dict] = []
        self.seen: set[str] = set()
        self.scored_candidates: list[tuple[dict, float]] | None = None
        self.best: dict | None = None
        self.jscore = 0.0
        self.fast_accept = False

    def log_run_start(self) -> None:
        V_logger.info('_run_product: start (agent_3-style) query=%r api_p=%r constraints=%r', self.ctx.query, self.api_p, self.constraints)

    def stage_catalog_phase_one(self) -> None:
        phase1_calls: list = []
        r1 = V_execute_registered_tool_call('find_product', {**self.api_p, 'page': 1})
        phase1_calls.append(r1)
        V_absorb_search_hits_into_pool(r1, self.unique, self.seen)
        top_preview = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in self.unique[:5]]
        think_search = V_build_narration_step_text(self.ctx.query, {'search_query': self.api_p.get('q', ''), 'price_filter': self.api_p.get('price'), 'service_filter': self.api_p.get('service'), 'total_results': len(self.unique), 'top_candidates': top_preview, 'hypothetical_title': self.spec.get('hypothetical_title'), 'constraints': self.constraints}, fallback=f"Phase 1 ? initial catalog search. I issued `find_product` for '{self.api_p.get('q', '')}' (price={self.api_p.get('price', 'any')}, service={self.api_p.get('service', 'any')}) with page=1 only. Starting with a single page is intentional: if the LLM judge scores the top result at ?{V_FAST_ACCEPT_SCORE}/10 we fast-accept and skip the more expensive broadening calls, saving latency and budget. Page 1 returned {len(self.unique)} unique candidates. Top candidates by position: {top_preview}. " + (f"The parser's hypothetical seller title ('{self.spec.get('hypothetical_title', '')}') is available as a secondary probe query if the pool stays small. " if self.spec.get('hypothetical_title') else '') + (f'Structured constraints to satisfy: {self.constraints}. ' if self.constraints else ''))
        V_pipeline_append_dialogue_step(self.ctx, think_search, phase1_calls)

    def stage_initial_judge(self) -> None:
        self.best = V_product_judge_from_pool(self.ctx.query, self.unique, self.spec)
        self.jscore = float(self.best.get('_llm_relevance_score', 0.0)) if self.best else 0.0
        self.fast_accept = bool(self.best) and self.jscore >= V_FAST_ACCEPT_SCORE
        V_logger.debug('_run_product: initial_pick pid=%s jscore=%.2f fast_accept=%s', str(self.best.get('product_id', '') or '') if self.best else None, float(self.jscore), bool(self.fast_accept))

    def stage_judge_branch_narration(self) -> None:
        _judge_pid = str(self.best.get('product_id', '') or '') if self.best else 'none'
        _judge_title = str(self.best.get('title', '') or '')[:80] if self.best else ''
        _judge_price = self.best.get('price') if self.best else None
        if self.fast_accept:
            _decision_branch = 'fast_accept'
            _decision_reason = f"The LLM judge scored the leading candidate pid={_judge_pid} ('{_judge_title}' @ ?{_judge_price}) at {self.jscore:.1f}/10, which meets the fast-accept threshold of {V_FAST_ACCEPT_SCORE}. Decision: fast-accept this pick. A single verification probe with an adapted query will be run next (HyDE seller-vocab / drop service / shorten keywords / page 2) to cross-check the pick against listings the original query may have missed, but the winner is already provisionally chosen."
        elif not self.best:
            _decision_branch = 'broaden_no_pick'
            _decision_reason = f'The LLM judge found no scoreable candidates on page 1. Decision: enter full broadening phase ? page 2, service relaxation, short-keyword trim, and HyDE probe.'
        else:
            _decision_branch = 'broaden_low_score'
            _decision_reason = f"The LLM judge scored the leading candidate pid={_judge_pid} ('{_judge_title}' @ ?{_judge_price}) at {self.jscore:.1f}/10, which is at or below the low-confidence threshold of {V_LOW_JUDGE_SCORE}. Decision: do not fast-accept. Enter broadening phase to widen the candidate pool before re-judging: page 2 adds fresher listings; dropping the service filter tests whether the constraint is too narrow; the short-keyword probe catches sellers using abbreviated titles; the HyDE probe uses seller-style vocabulary from the parser's hypothetical title to surface results user phrasing misses."
        think_judge_decision = V_build_narration_step_text(self.ctx.query, {'judge_decision': {'product_id': _judge_pid, 'title': _judge_title, 'price': _judge_price, 'score': round(self.jscore, 1)}, 'branch': _decision_branch, 'fast_accept_threshold': V_FAST_ACCEPT_SCORE, 'low_score_threshold': V_LOW_JUDGE_SCORE, 'reasoning': _decision_reason}, fallback=_decision_reason)
        V_pipeline_append_dialogue_step(self.ctx, think_judge_decision, [])

    def stage_optional_verification_probe(self) -> None:
        if self.fast_accept and V_product_probe_within_time_budget():
            V_product_verification_probe_search(self.ctx, self.spec, self.api_p, self.best, self.jscore, self.unique, self.seen)

    def stage_optional_broaden_and_rejudge(self) -> None:
        if not (not self.fast_accept and (not self.best or self.jscore <= V_LOW_JUDGE_SCORE)):
            return
        phase2_calls: list = []
        probes_allowed = V_product_probe_within_time_budget()
        if probes_allowed:
            r2 = V_execute_registered_tool_call('find_product', {**self.api_p, 'page': 2})
            phase2_calls.append(r2)
            V_absorb_search_hits_into_pool(r2, self.unique, self.seen)
            if self.api_p.get('service'):
                relaxed = {k: v for k, v in self.api_p.items() if k != 'service'}
                rr = V_execute_registered_tool_call('find_product', {**relaxed, 'page': 1})
                phase2_calls.append(rr)
                V_absorb_search_hits_into_pool(rr, self.unique, self.seen)
            q_raw = (self.api_p.get('q') or '').replace(' only', '').strip()
            words = q_raw.split()
            if len(words) > 2:
                rs = V_execute_registered_tool_call('find_product', {'q': ' '.join(words[:2]), 'page': 1})
                phase2_calls.append(rs)
                V_absorb_search_hits_into_pool(rs, self.unique, self.seen)
            if len(self.unique) < 10:
                hyde_q = V_build_seller_hyde_query(self.spec)
                api_q_norm = (self.api_p.get('q') or '').lower()
                if hyde_q and hyde_q != api_q_norm:
                    hyde_params: dict = {'q': hyde_q, 'page': 1}
                    if self.api_p.get('price'):
                        hyde_params['price'] = self.api_p['price']
                    rh = V_execute_registered_tool_call('find_product', hyde_params)
                    phase2_calls.append(rh)
                    V_absorb_search_hits_into_pool(rh, self.unique, self.seen)
        _probes_run: list[str] = []
        if probes_allowed:
            _probes_run.append('page 2 of the same query (catches new listings or pagination gaps)')
            if self.api_p.get('service'):
                _probes_run.append(f"service-filter dropped (original filter '{self.api_p.get('service')}' may be too narrow; testing broader inventory)")
            if len((self.api_p.get('q') or '').replace(' only', '').split()) > 2:
                _probes_run.append("short 2-word keyword query (sellers often use abbreviated titles that don't match the full keyword string)")
            if len(self.unique) < 10:
                _probes_run.append(f"HyDE seller-vocabulary probe ('{self.spec.get('hypothetical_title', 'n/a')}' ? extracted tokens): uses the parser-generated seller-style title to surface listings written in trade vocabulary the user didn't use")
        _broaden_intro = f'Low-confidence judge score ({self.jscore:.1f} ? {V_LOW_JUDGE_SCORE}) on page 1. ' if self.best else 'No usable candidates on page 1. '
        if not probes_allowed:
            _broaden_body = f'Broadening was skipped because elapsed time passed {V_PRODUCT_PROBE_ELAPSED_MAX:.0f}s ? running under the session deadline. Using whatever was found so far ({len(self.unique)} candidates).'
        else:
            _broaden_body = f'Running {len(_probes_run)} broadening probe(s) in sequence: ' + '; '.join((f'({i + 1}) {p}' for i, p in enumerate(_probes_run))) + f". Each probe's hits are deduplicated by product_id and merged into the pool. After broadening the pool contains {len(self.unique)} distinct products. The LLM judge will re-rank the entire merged pool to select the final winner."
        fallback_broaden = _broaden_intro + _broaden_body
        think_broaden = V_build_narration_step_text(self.ctx.query, {'search_query': self.api_p.get('q', ''), 'broaden_reason': _broaden_intro.strip(), 'probes_run': _probes_run, 'total_results_after_broadening': len(self.unique), 'constraints': self.constraints, 'probes_skipped_deadline': not probes_allowed}, fallback=fallback_broaden)
        V_pipeline_append_dialogue_step(self.ctx, think_broaden, phase2_calls)
        constraints_meaningful = isinstance(self.constraints, dict) and len(self.constraints) >= 2
        cap_slice = self.unique[:V_PRODUCT_BATCH_SCORE_CAP]
        if self.unique and constraints_meaningful and V_product_finalise_within_time_budget():
            cand_pids = [str(p.get('product_id', '') or '') for p in cap_slice if p.get('product_id')]
            V_load_product_details(cand_pids)
            self.scored_candidates = V_score_product_listings_with_llm(V_spec_llm_query_text(self.spec, self.ctx.query), cap_slice, V_product_detail_cache, only_product_type=bool(self.spec.get('only_product_type', False)))
            V_logger.info('_run_product: batch_scored %d candidates', len(self.scored_candidates or []))
        self.best = V_product_judge_from_pool(self.ctx.query, self.unique, self.spec)

    def stage_coverage_gate_narration(self) -> None:
        _pre_gate_pid = str(self.best.get('product_id', '') or '') if self.best else None
        self.best = V_product_apply_attribute_coverage_gate(self.spec, self.best, self.scored_candidates)
        _post_gate_pid = str(self.best.get('product_id', '') or '') if self.best else None
        if self.best is not None and _pre_gate_pid is not None and (_post_gate_pid != _pre_gate_pid) and self.scored_candidates:
            _gate_pre_cov = V_attribute_constraint_coverage(next((p for p, _ in self.scored_candidates if str(p.get('product_id', '')) == _pre_gate_pid), {}), V_product_detail_cache.get(_pre_gate_pid, {}), self.spec.get('constraints') or {})
            _gate_post_cov = V_attribute_constraint_coverage(self.best, V_product_detail_cache.get(_post_gate_pid, {}), self.spec.get('constraints') or {})
            think_gate = V_build_narration_step_text(self.ctx.query, {'coverage_gate': {'replaced_pid': _pre_gate_pid, 'replaced_coverage': round(_gate_pre_cov, 2), 'new_pid': _post_gate_pid, 'new_coverage': round(_gate_post_cov, 2), 'constraints': self.spec.get('constraints') or {}}, 'reasoning': f"The attribute-coverage gate fired: the LLM judge's pick (pid={_pre_gate_pid}) had a relevance score below 8.0 AND satisfied only {_gate_pre_cov * 100:.0f}% of the structured constraints. A challenger (pid={_post_gate_pid}) was found in the batch-scored pool with coverage {_gate_post_cov * 100:.0f}% ? at least 30 percentage points higher and a batch score ? 6.0. The gate swaps the winner to the challenger because attribute coverage (brand, color, material, size, etc.) is a more reliable signal than title-keyword overlap alone when the judge is uncertain."}, fallback=f"Attribute-coverage gate: the initial judge pick (pid={_pre_gate_pid}, coverage={_gate_pre_cov * 100:.0f}%) was replaced by pid={_post_gate_pid} (coverage={_gate_post_cov * 100:.0f}%) because the challenger satisfies significantly more of the structured constraints {self.spec.get('constraints') or {}} while still scoring ? 6.0 on the batch scorer. Coverage is measured as the fraction of constraint values that appear in the candidate's title, attributes, or SKU options.")
            V_pipeline_append_dialogue_step(self.ctx, think_gate, [])

    def stage_fail_if_no_winner(self) -> None:
        if self.best:
            return
        V_logger.info('_run_product: no_selection')
        V_pipeline_finalize_with_recommendation(self.ctx, [V_SENTINEL_PID], 'failure', think='No suitable product matched the constraints.')
        raise V_SingleProductOrchestrator.AbortPipeline

    def stage_finalize_success(self) -> None:
        pid = str(self.best.get('product_id', '') or '')
        V_logger.info('_run_product: selected pid=%s price=%r title_prefix=%r', pid, self.best.get('price'), str(self.best.get('title', '') or '')[:120])
        V_pipeline_weigh_single_product(self.ctx, self.best, self.unique, self.spec)
        constraint_check = V_verify_chosen_product_against_spec(title=self.best.get('title', ''), price=self.best.get('price'), parsed_spec=self.spec)
        final_alts = V_top_alternatives_for_narration(self.best, self.unique, self.spec, self.ctx.query, n=2, with_title=True)
        compare_clause = V_format_single_clause_comparison(self.best, final_alts, self.ctx.query, self.spec)
        llm_reason = str(self.best.get('_llm_reason', '') or '').strip()
        _cc_note = ''
        if constraint_check:
            _matched = constraint_check.get('keywords_matched') or []
            _missing = constraint_check.get('keywords_missing') or []
            _price_note = constraint_check.get('price_note') or ''
            _overall = constraint_check.get('overall_note') or ''
            _cc_note = f' Keyword check: matched={_matched}' + (f', missing={_missing}' if _missing else ', no missing keywords') + f'. Price check: {_price_note}. Overall: {_overall}.'
        fb_text = f"Final selection: product_id={pid} title='{str(self.best.get('title', ''))[:100]}' price={self.best.get('price')} service={self.best.get('service')}. " + (f"LLM judge reason: '{llm_reason}'. " if llm_reason else 'No LLM reason recorded ? winner chosen by heuristic score ranking. ') + _cc_note + compare_clause
        detail = V_product_detail_cache.get(pid, {})
        think_sel = V_build_narration_step_text(self.ctx.query, {'selected': {'product_id': pid, 'title': self.best.get('title', ''), 'price': self.best.get('price'), 'service': self.best.get('service'), 'attributes': detail.get('attributes', {}) if isinstance(detail, dict) else {}, 'sku_options_sample': list((detail.get('sku_options', {}) if isinstance(detail, dict) else {}).values())[:3]}, 'constraints': {'price_range': self.spec.get('price_range'), 'service': self.spec.get('service'), 'keywords': self.spec.get('keywords'), 'required_attrs': self.constraints}, 'constraint_check': constraint_check, 'alternatives': final_alts, 'llm_reason': llm_reason}, fallback=fb_text)
        V_pipeline_finalize_with_recommendation(self.ctx, [pid], 'success', think=think_sel, llm_reason=llm_reason)

    def run(self) -> None:
        try:
            self.log_run_start()
            self.stage_catalog_phase_one()
            self.stage_initial_judge()
            self.stage_judge_branch_narration()
            self.stage_optional_verification_probe()
            self.stage_optional_broaden_and_rejudge()
            self.stage_coverage_gate_narration()
            self.stage_fail_if_no_winner()
            self.stage_finalize_success()
        except V_SingleProductOrchestrator.AbortPipeline:
            return
V_rate_limit_acquire = V_RateLimiter(V_MAX_RPM, V_RATE_WINDOW_SECS, V_MIN_CALL_INTERVAL_SECS).acquire
V_llm_http_client = V_TracedHttpProxy(ProxyClient(timeout=120, max_retries=5), 'inference')
V_search_http_client = V_TracedHttpProxy(ProxyClient(timeout=30, max_retries=3), 'search')

def V_reset_http_trace() -> None:
    setattr(V_trace_thread_local, 'events', [])

def V_get_http_trace_events() -> list[dict]:
    event_buf = getattr(V_trace_thread_local, 'events', None)
    if isinstance(event_buf, list):
        return event_buf
    fresh: list[dict] = []
    setattr(V_trace_thread_local, 'events', fresh)
    return fresh

def V_extract_token_usage_from_response(response: Any) -> tuple[int | None, dict | None]:
    if not isinstance(response, dict):
        return (None, None)
    usage_block = response.get('usage')
    if not isinstance(usage_block, dict):
        return (None, None)
    return (usage_block.get('completion_tokens'), usage_block)

def V_extract_product_ids_from_response(path: str, response: Any) -> list[str]:
    if V_SEARCH_API_PATH not in path or not isinstance(response, list):
        return []
    return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]

def V_record_http_trace_event(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
    completion_tokens, usage_block = V_extract_token_usage_from_response(response)
    ts = time.time()
    event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
    if isinstance(params, dict) and params:
        event['params'] = {k: v for k, v in params.items() if v is not None}
    if isinstance(json_data, dict) and json_data.get('model'):
        event['json_data'] = {'model': json_data['model']}
    if usage_block is not None:
        event['response'] = {'usage': usage_block}
    pids = V_extract_product_ids_from_response(path, response)
    if pids:
        event['result_product_ids'] = pids
    V_get_http_trace_events().append(event)

def V_attach_trace_to_dialogue_steps(steps: list[dict]) -> None:
    if not steps:
        return
    trace = [row for row in ({k: ev[k] for k in V_TRACE_EVENT_FIELD_NAMES if k in ev} for ev in V_get_http_trace_events()) if row]
    if not trace:
        return
    info = steps[0].get('extra_info')
    if not isinstance(info, dict):
        info = {}
        steps[0]['extra_info'] = info
    info['proxy_calls'] = trace

def V_search_get_with_rate_limit(path: str, params: dict | None=None):
    V_rate_limit_acquire()
    return V_search_http_client.get(path, params)

def V_seconds_remaining_in_session() -> float:
    if V_pipeline_start_time <= 0:
        return V_SESSION_TIMEOUT_SEC
    return V_SESSION_TIMEOUT_SEC - (time.monotonic() - V_pipeline_start_time)

def V_collect_find_product_rows(base_params: dict, pages: Sequence[int]=(1, 2), *, limit: int | None=None, track_calls: list | None=None) -> list[V_ListingRow]:
    hits: list[V_ListingRow] = []
    seen: set[str] = set()
    V_logger.info(f'{pages}')
    for pg in pages:
        V_logger.info(f'page & base_params: {pg}, {base_params}')
        resp = V_execute_registered_tool_call('find_product', {**base_params, 'page': pg})
        if track_calls is not None:
            track_calls.append(resp)
        for row in resp.get('result') or []:
            pid = str(row.get('product_id', ''))
            if pid and pid not in seen:
                seen.add(pid)
                hits.append(row)
                if limit is not None and len(hits) >= limit:
                    return hits
    return hits

def V_execute_registered_tool_call(tool_name: str, params: dict) -> dict:
    global V_last_tool_call_timestamp
    elapsed_since_last = time.monotonic() - V_last_tool_call_timestamp
    if elapsed_since_last < V_API_GAP_SECS:
        time.sleep(V_API_GAP_SECS - elapsed_since_last)
    attempt_idx = 0
    while True:
        try:
            call_result = V__exec_tool(tool_name, params)
            V_last_tool_call_timestamp = time.monotonic()
            return call_result
        except Exception:
            attempt_idx += 1
            if attempt_idx >= V_API_MAX_RETRIES:
                raise
            wait_secs = V_API_BACKOFF_SECS * 2 ** (attempt_idx - 1)
            V_logger.warning('Tool call %s failed (attempt %d/%d), retrying in %.1fs', tool_name, attempt_idx, V_API_MAX_RETRIES, wait_secs)
            time.sleep(wait_secs)

def V_parse_float_or_none(text: str) -> float | None:
    try:
        return float(text)
    except (ValueError, TypeError):
        return None

def V_normalize_service_filter(service: str | None) -> str | None:
    if not service:
        return service
    if service == 'default':
        return None
    parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
    return ','.join(parts) or None

def V_normalize_voucher_dict(raw: dict | None) -> dict:
    src = raw or {}
    out: dict[str, Any] = {'discount_type': src.get('discount_type', 'percentage')}
    for field in ('discount_value', 'threshold', 'cap', 'budget'):
        out[field] = float(src.get(field, 0))
    return out

def V_parse_price_range_string(price_range: str) -> tuple:
    if not price_range or not isinstance(price_range, str):
        return (None, None)
    left_raw, sep, right_raw = price_range.partition('-')
    if not sep:
        return (None, None)
    left, right = (left_raw.strip(), right_raw.strip())
    return (V_parse_float_or_none(left) if left else None, V_parse_float_or_none(right) if right else None)

def V_parse_optional_price_range(price_range: str | None) -> tuple[float | None, float | None]:
    if not price_range:
        return (None, None)
    s = str(price_range).strip()
    if '-' not in s:
        v = V_parse_float_or_none(s)
        return (None, v) if v is not None else (None, None)
    sep_idx = s.index('-')
    lo_part, hi_part = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
    return (V_parse_float_or_none(lo_part) if lo_part else None, V_parse_float_or_none(hi_part) if hi_part else None)

def V_clean_search_keywords(text: str | None) -> str:
    if not text:
        return V_DEFAULT_QUERY
    unique_tokens = list(dict.fromkeys((V_RANK_REPLACEWORDS.get(tok, tok) for tok in text.lower().split() if tok not in V_RANK_STOPWORDS)))
    return ' '.join(unique_tokens) if unique_tokens else V_DEFAULT_QUERY

def V_clean_parsed_product_entry(prod: dict) -> dict:
    cleaned = dict(prod)
    for field in ('keywords', 'q'):
        if field in cleaned:
            cleaned[field] = V_clean_search_keywords(cleaned.get(field))
    return cleaned

def V_clean_search_parameters(params: dict) -> dict:
    out = dict(params)
    raw_products = out.get('products') or []
    cleaned_products = [V_clean_parsed_product_entry(p) for p in raw_products if isinstance(p, dict)]
    if cleaned_products:
        out['products'] = cleaned_products
    return out

def V_deduplicate_products_by_id(products: list) -> list:
    seen: set[str] = set()
    result: list = []
    for entry in products:
        pid = str(entry.get('product_id', ''))
        if not pid or pid in seen:
            continue
        seen.add(pid)
        result.append(entry)
    return result

def V_unique_nonempty_product_ids(ids: list) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for raw in ids:
        val = str(raw).strip()
        if not val or val in seen:
            continue
        seen.add(val)
        out.append(val)
    return out

def V_join_product_ids_csv(ids: list, expected_order: list=None) -> str:
    deduped = V_unique_nonempty_product_ids(ids)
    if expected_order:
        order_index = {eid: i for i, eid in enumerate(expected_order)}
        fallback = len(expected_order)
        deduped.sort(key=lambda eid: order_index.get(eid, fallback))
    return ','.join(deduped) if deduped else V_SENTINEL_PID

def V_load_product_details(product_ids: list[str]) -> dict[str, dict]:
    """Fetch and cache product details; safe under parallel LLM workers."""
    unique_ids = V_unique_nonempty_product_ids(product_ids)
    if not unique_ids:
        return {}
    with V_product_detail_cache_lock:
        missing = [pid for pid in unique_ids if pid not in V_product_detail_cache]
        if not missing:
            return {pid: V_product_detail_cache[pid] for pid in unique_ids if pid in V_product_detail_cache}
        V_logger.info('load_product_details: fetching %d/%d product ids', len(missing), len(unique_ids))
        idx = 0
        while idx < len(missing):
            chunk = missing[idx:idx + V_PRODUCT_DETAIL_CHUNK_SIZE]
            idx += V_PRODUCT_DETAIL_CHUNK_SIZE
            api_result = V_search_get_with_rate_limit('/search/view_product_information', {'product_ids': ','.join(chunk)})
            if isinstance(api_result, list):
                for item in api_result:
                    V_product_detail_cache[str(item.get('product_id', ''))] = item
    return {pid: V_product_detail_cache[pid] for pid in unique_ids if pid in V_product_detail_cache}

def V_normalize_sku_options(sku_raw: Any) -> list[dict]:
    """Normalise sku_options to a list of {name, values} dicts regardless of source shape."""
    result: list[dict] = []
    if isinstance(sku_raw, list):
        for row in sku_raw:
            if not isinstance(row, dict):
                continue
            vals = row.get('values', [])
            if not isinstance(vals, list):
                vals = list(vals.values()) if isinstance(vals, dict) else []
            result.append({'name': row.get('name'), 'values': vals[:5]})
    elif isinstance(sku_raw, dict):
        attr_map: dict[str, list] = {}
        for variant in sku_raw.values():
            if not isinstance(variant, dict):
                continue
            for attr_name, attr_val in variant.items():
                bucket = attr_map.setdefault(attr_name, [])
                if attr_val not in bucket:
                    bucket.append(attr_val)
        for attr_name, values in attr_map.items():
            result.append({'name': attr_name, 'values': values[:5]})
    return result

def V_enrich_product_listings(product_summaries: list[dict]) -> list[dict]:
    try:
        V_load_product_details([str(s.get('product_id', '')) for s in product_summaries])
    except Exception:
        V_logger.warning('enrich_product_listings: detail fetch failed', exc_info=True)
    enriched: list[dict] = []
    for summary in product_summaries:
        pid = str(summary.get('product_id', ''))
        try:
            detail = V_product_detail_cache.get(pid) or {}
            title = summary.get('title') or (detail.get('title', '') if detail else '')
            price = summary.get('price')
            if price is None and detail:
                price = detail.get('price')
            entry: dict = {'product_id': pid, 'title': title, 'price': price}
            if detail:
                norm_skus = V_normalize_sku_options(detail.get('sku_options') or [])
                if norm_skus:
                    entry['sku_options'] = norm_skus[:3]
                attrs = detail.get('attributes') or {}
                if isinstance(attrs, dict) and attrs:
                    entry['attributes'] = dict(list(attrs.items())[:8])
                svcs = detail.get('service_tags') or detail.get('services') or []
                if isinstance(svcs, list) and svcs:
                    entry['service_tags'] = svcs[:6]
        except Exception:
            V_logger.warning('enrich_product_listings: failed for product_id=%s', pid, exc_info=True)
            entry = {'product_id': pid, 'title': summary.get('title', ''), 'price': summary.get('price')}
        enriched.append(entry)
    return enriched

def V_model_fallback_chain(model: str) -> list[str]:
    """Return [env_override] when set, otherwise [model, OPENROUTER_MODEL_TABLE["PRODUCT_RANK_MODEL"]]."""
    sandbox = getenv('SANDBOX_MODEL')
    return [sandbox] if sandbox else [model, V_OPENROUTER_MODEL_TABLE['PRODUCT_RANK_MODEL'], V_OPENROUTER_MODEL_TABLE['FINAL_FALLBACK_MODEL']]

def V_pick_model_sequence() -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    return V_OPENROUTER_MODEL_TABLE['PICK_CHAIN']

def V_score_model_sequence() -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    return V_OPENROUTER_MODEL_TABLE['SCORE_CHAIN']

def V_tokenize_search_query(query_text: str) -> list[str]:
    return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in V_RANK_STOPWORDS)))

def V_is_direct_title_word_match(word: str, title_words: set[str]) -> bool:
    if word in title_words:
        return True
    stem = word[:-1] if word.endswith('s') else f'{word}s'
    if stem in title_words:
        return True
    if len(word) < 3:
        return False
    return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

def V_is_partial_title_word_match(word: str, title_words: set[str]) -> bool:
    return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

def V_title_match_score(query_words: list[str], title_words: set[str], title: str) -> float:
    """Shared title-overlap scoring loop used by all heuristic scorers."""
    score = 0.0
    for w in query_words:
        if V_is_direct_title_word_match(w, title_words):
            score += 2
        elif V_is_partial_title_word_match(w, title_words):
            score += 1
        if any((ch.isdigit() for ch in w)) and w in title:
            score += 2
    return score

def V_iterate_detail_attribute_pairs(detail: V_ListingRow):
    for key, vals in (detail.get('attributes') or {}).items():
        yield (key, vals)
    for opts in (detail.get('sku_options') or {}).values():
        if isinstance(opts, dict):
            yield from opts.items()

def V_flatten_product_detail_text(detail: V_ListingRow) -> tuple[str, set[str]]:
    tokens: list[str] = []
    exact_vals: set[str] = set()
    for key, values in (detail.get('attributes') or {}).items():
        tokens.append(key.replace('_', ' '))
        for value in values if isinstance(values, list) else [values]:
            text = str(value).strip().lower()
            tokens.append(text)
            exact_vals.add(text)
    sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
    for key, value in V_iterate_detail_attribute_pairs(sku_probe):
        text = str(value).strip().lower()
        tokens.extend((key.replace('_', ' '), text))
        exact_vals.add(text)
    return (' '.join(tokens).lower(), exact_vals)

def V_attribute_relevance_score(query_words: list[str], detail: dict) -> float:
    """Attribute overlap scoring for the standard relevance scorer."""
    detail_text, exact_vals = V_flatten_product_detail_text(detail)
    detail_words = set(re.findall('\\b\\w+\\b', detail_text))
    total = 0.0
    for w in query_words:
        if f'{w}#' in exact_vals:
            total += 5
        elif w in exact_vals:
            total += 3
        elif w in detail_words:
            total += 2
    return total

def V_case_sensitive_attribute_score(query_words: list[str], detail: dict) -> float:
    """Attribute overlap scoring for the product-case scorer (higher base bonus)."""
    exact_vals: set[str] = set()
    attr_words: set[str] = set()
    for key, vals in (detail.get('attributes') or {}).items():
        attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
        for value in vals if isinstance(vals, list) else [vals]:
            text = str(value).strip().lower()
            exact_vals.add(text)
            attr_words.update(re.findall('\\b\\w+\\b', text))
    for key, value in V_iterate_detail_attribute_pairs({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
        text = str(value).strip().lower()
        exact_vals.add(text)
        attr_words.update(re.findall('\\b\\w+\\b', text))
        attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
    score = 0.0
    for w in query_words:
        if w in exact_vals or f'{w}#' in exact_vals:
            score += 5
        elif w in attr_words:
            score += 2
    return score

def V_heuristic_relevance_score(product: V_ListingRow, query_text: str, detail: V_ListingRow | None=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = V_tokenize_search_query(query_text)
    score = V_title_match_score(qw, title_words, title)
    if detail:
        score += V_attribute_relevance_score(qw, detail)
    return score

def V_composite_relevance_score(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = V_tokenize_search_query(query_text)
    spec = parsed_spec or {}
    score = V_title_match_score(qw, title_words, title)
    price_val = product.get('price')
    price_range_str = spec.get('price_range')
    if isinstance(price_val, (int, float)) and price_range_str:
        lo, hi = V_parse_price_range_string(price_range_str)
        outside = lo is not None and price_val < lo or (hi is not None and price_val > hi)
        score += -25 if outside else 5
    prod_svcs = set(product.get('service') or [])
    required_svc = spec.get('service')
    if required_svc:
        for svc in (s.strip() for s in required_svc.split(',') if s.strip()):
            score += 5 if svc in prod_svcs else -15
    elif prod_svcs:
        score -= 4 * sum((1 for svc in prod_svcs if svc not in {'COD', 'official'}))
    if detail:
        score += V_case_sensitive_attribute_score(qw, detail)
    return score

def V_coerce_llm_text(content: Any) -> str:
    if content is None:
        return ''
    if isinstance(content, str):
        return content
    return str(content)

def V_llm_choice_text(result: dict | None) -> str:
    if not result or not result.get('choices'):
        return ''
    return V_coerce_llm_text(result['choices'][0].get('message', {}).get('content'))

def V_spec_llm_query_text(spec: V_SpecEntry | dict, query_fallback: str='') -> str:
    return str(spec.get('query') or spec.get('keywords') or query_fallback)

def V_is_sentinel_llm_product_id(product_id: str) -> bool:
    return product_id.lower() in V_LLM_NULL_PRODUCT_IDS

def V_parse_json_score_array(raw_content: str) -> list | None:
    stripped = V__LLM_JSON_FENCE_RE.sub('', raw_content).strip()
    try:
        score_list = json.loads(stripped)
        if isinstance(score_list, list):
            return score_list
    except json.JSONDecodeError:
        pass
    array_match = V__JSON_ARRAY_IN_TEXT_RE.search(raw_content)
    if array_match:
        try:
            score_list = json.loads(array_match.group())
            if isinstance(score_list, list):
                return score_list
        except json.JSONDecodeError:
            pass
    return None

def V_scored_pairs_from_score_array(score_list: list, candidates: list[V_ListingRow]) -> list[tuple[V_ListingRow, float]]:
    pid_to_score: dict[str, float] = {}
    for entry in score_list:
        if not isinstance(entry, dict):
            continue
        pid = str(entry.get('product_id', '')).strip()
        if not pid:
            continue
        try:
            pid_to_score[pid] = float(entry.get('score', 0))
        except (TypeError, ValueError):
            pid_to_score[pid] = 0.0
    scored = [(p, pid_to_score.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return scored

def V_build_listing_judge_payload_json(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool) -> str:
    payload = {'request': query_text, 'candidates': [V_build_scoring_candidate_payload(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
    return json.dumps(payload, ensure_ascii=False)

def V_parse_json_from_llm_text(content: str | None) -> dict | None:
    content = V_coerce_llm_text(content)
    if not content:
        return None
    cleaned = V__LLM_THINK_RE.sub('', content)
    cleaned = V__LLM_REASONING_RE.sub('', cleaned)
    cleaned = V__LLM_JSON_FENCE_RE.sub('', cleaned).strip()
    try:
        out = json.loads(cleaned)
        if isinstance(out, dict):
            return out
    except json.JSONDecodeError:
        pass
    start = cleaned.find('{')
    if start != -1:
        depth = 0
        in_str = False
        escape_next = False
        for i, ch in enumerate(cleaned[start:], start):
            if escape_next:
                escape_next = False
                continue
            if ch == '\\' and in_str:
                escape_next = True
                continue
            if ch == '"':
                in_str = not in_str
                continue
            if in_str:
                continue
            if ch == '{':
                depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0:
                    candidate = cleaned[start:i + 1]
                    try:
                        out = json.loads(candidate)
                        if isinstance(out, dict):
                            return out
                    except json.JSONDecodeError:
                        break
    brace_match = V__JSON_OBJECT_IN_TEXT_RE.search(content)
    if brace_match:
        try:
            out = json.loads(brace_match.group())
            if isinstance(out, dict):
                return out
        except json.JSONDecodeError:
            pass
    return None

def V_clip_string_values(value: Any, max_len: int) -> Any:
    """Recursively trim strings in JSON-like values for bounded judge payloads."""
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [V_clip_string_values(v, max_len) for v in value]
    if isinstance(value, dict):
        return {k: V_clip_string_values(v, max_len) for k, v in value.items()}
    return value

def V_build_scoring_candidate_payload(product: dict, detail: dict | None, query_text: str) -> dict:
    """Bounded per-candidate record for shop scorer / product judge LLMs."""
    det = detail or {}
    sku_options = det.get('sku_options') or {}
    query_words = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in V_RANK_STOPWORDS}
    ranked_opts: list[tuple[int, dict]] = []
    for opt in sku_options.values():
        if isinstance(opt, dict):
            opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
            ranked_opts.append((len(query_words & opt_words), opt))
    seen_keys: set[str] = set()
    sku_preview: list[dict] = []
    for _, opt in sorted(ranked_opts, key=lambda t: t[0], reverse=True):
        key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
        if key not in seen_keys:
            seen_keys.add(key)
            sku_preview.append(opt)
    raw_attrs = det.get('attributes') or {}
    bounded_attrs: dict = {}
    if isinstance(raw_attrs, dict):
        for k, v in list(raw_attrs.items())[:8]:
            bounded_attrs[str(k)[:40]] = V_clip_string_values(v, 80)
    raw_title = str(product.get('title', ''))
    title = raw_title[:200] if len(raw_title) > 200 else raw_title
    return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [V_clip_string_values(o, 80) for o in sku_preview[:8]]}

def V_score_product_listings_with_llm(query_text: str, candidates: list[V_ListingRow], details: dict[str, dict], only_product_type: bool=False, model: str=V_OPENROUTER_MODEL_TABLE['BACKUP_LLM_MODEL']) -> list[tuple[V_ListingRow, float]]:
    if not candidates:
        return []
    if V_seconds_remaining_in_session() < 35.0:
        return [(p, 7.0) for p in candidates if V_heuristic_relevance_score(p, query_text) > 0]
    user_content = V_build_listing_judge_payload_json(query_text, candidates, details, only_product_type)
    for m in V_score_model_sequence():
        attempt = 0
        while attempt < V_LLM_RETRY_MAX:
            attempt += 1
            llm_resp = V_llm_post_chat(m, V_SYSTEM_PROMPT_BATCH_SCORER, user_content)
            if not llm_resp:
                V_logger.warning('CandidateScorer: %s no response (attempt %d/%d)', m, attempt, V_LLM_RETRY_MAX)
                continue
            score_list = V_parse_json_score_array(V_llm_choice_text(llm_resp))
            if score_list is None:
                V_logger.warning('CandidateScorer: %s invalid JSON array (attempt %d/%d)', m, attempt, V_LLM_RETRY_MAX)
                continue
            scored = V_scored_pairs_from_score_array(score_list, candidates)
            V_logger.info('CandidateScorer: %s scored %d products', m, len(scored))
            return scored
    V_logger.warning('CandidateScorer: all models exhausted, falling back to heuristic scoring')
    scored = [(p, 7.0 if V_heuristic_relevance_score(p, query_text) > 0 else 0.0) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return scored

def V_elect_best_product_with_llm(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=V_OPENROUTER_MODEL_TABLE['FINAL_FALLBACK_MODEL'], *, max_candidates: int=10) -> dict | None:
    if V_seconds_remaining_in_session() < 35.0:
        V_logger.info(f'In elect_best_product_with_llm, seconds_remaining_in_session < 35.0, returning None')
        return None
    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    chosen = V_run_item_judge_once(query_text, slice_c, details, only_product_type, V_SYSTEM_PROMPT_ITEM_JUDGE)
    V_logger.info(f'In elect_best_product_with_llm, chosen: {chosen} \n')
    if chosen is not None:
        return chosen
    V_logger.warning('CandidateElector: all models exhausted, falling back to heuristic top pick')
    return V_heuristic_item_judge_fallback(slice_c, query_text)

def V_build_narration_step_text(query: str, context: dict, fallback: str, force: bool=False) -> str:
    """Return fixed dialogue reasoning text (``fallback``). No narrator LLM."""
    _ = (query, context, force)
    return fallback

def V_build_product_detail_search_text(product: dict, detail: dict | None) -> str:
    """Flatten product title + attributes + sku_options into a single lowercase string."""
    fragments = [(product.get('title') or '').lower()]
    if isinstance(detail, dict):
        attrs = detail.get('attributes') or {}
        if isinstance(attrs, dict):
            for k, vs in attrs.items():
                fragments.append(str(k).lower().replace('_', ' '))
                if isinstance(vs, list):
                    fragments.extend((str(v).lower() for v in vs))
                else:
                    fragments.append(str(vs).lower())
        skus = detail.get('sku_options') or {}
        if isinstance(skus, dict):
            for opts in skus.values():
                if isinstance(opts, dict):
                    for k, v in opts.items():
                        fragments.append(str(k).lower().replace('_', ' '))
                        fragments.append(str(v).lower())
    return ' '.join(fragments)

def V_check_reasoning_token_references(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
    haystack = V_build_product_detail_search_text(product, detail)
    query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in V_RANK_STOPWORDS}
    if not query_terms:
        return (True, [])
    reason_lower = (reason or '').lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return (len(missing) == 0, missing)

def V_sanitize_llm_reason_text(original_reason: str, missing: list[str]) -> str:
    ms = ', '.join(sorted(missing))
    return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

def V_ground_llm_reason_in_product(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    grounded, missing = V_check_reasoning_token_references(reason, product, detail, query_text)
    result_product['_llm_relevance_score'] = relevance_score
    if grounded:
        result_product['_llm_reason'] = reason
        return
    result_product['_llm_reason'] = V_sanitize_llm_reason_text(reason, missing)
    result_product['_llm_reason_ungrounded_terms'] = missing

def V_resolve_item_judge_pick(parsed: dict, candidates: list, details: dict[str, dict], query_text: str, *, model: str='', attempt: int=0) -> dict | None:
    best_pid = str(parsed.get('best_product_id', '') or '').strip()
    reason = str(parsed.get('reason', '')).strip()
    try:
        rel_score = float(parsed.get('relevance_score', 0))
    except (TypeError, ValueError):
        rel_score = 0.0
    V_logger.info('---------------llm-----product_id:  %s ----- reason: %s  score: %.1f', best_pid, reason, rel_score)
    if V_is_sentinel_llm_product_id(best_pid):
        V_logger.warning('CandidateElector: %s returned null/sentinel product_id (attempt %d/%d)', model, attempt, V_LLM_RETRY_MAX)
        return None
    for p in candidates:
        if str(p.get('product_id', '')).strip() == best_pid:
            chosen = dict(p)
            det = details.get(str(p.get('product_id', '')))
            V_ground_llm_reason_in_product(chosen, reason, rel_score, p, det, query_text)
            return chosen
    V_logger.warning('CandidateElector: %s returned unknown product_id=%s (attempt %d/%d)', model, best_pid, attempt, V_LLM_RETRY_MAX)
    return None

def V__safe_inference_post(json_data: dict) -> dict | None:
    """POST to inference proxy; treat non-JSON HTTP bodies as failure (no crash)."""
    try:
        return V_llm_http_client.post('/inference/chat/completions', json_data=json_data)
    except Exception as exc:
        if type(exc).__name__ != 'JSONDecodeError':
            raise
        V_logger.warning('inference POST returned non-JSON body (model=%s): %s', json_data.get('model', '?'), exc)
        return None

def V_llm_post_chat(model: str, system_prompt: str, user_content: str, *, temperature: float=0.5) -> dict | None:
    result = V__safe_inference_post({'model': model, 'temperature': temperature, 'stream': False, 'messages': [{'role': 'system', 'content': system_prompt}, {'role': 'user', 'content': user_content}]})
    return result if result and result.get('choices') else None

def V_heuristic_item_judge_fallback(slice_c: list, query_text: str, *, reason: str | None=None) -> dict | None:
    if not slice_c:
        return None
    fallback = max(slice_c, key=lambda p: V_heuristic_relevance_score(p, query_text))
    fallback = dict(fallback)
    fallback.setdefault('_llm_relevance_score', 0.0)
    fallback.setdefault('_llm_reason', reason or 'heuristic fallback ? LLM did not return a valid product_id')
    return fallback

def V_run_item_judge_once(query_text: str, slice_c: list, details: dict[str, dict], only_product_type: bool, system_prompt: str, *, log_label: str='CandidateElector', time_budget_ok: Callable[[], bool] | None=None) -> dict | None:
    """One item-judge LLM pass over a fixed candidate slice."""
    if not slice_c:
        return None
    if time_budget_ok is not None and (not time_budget_ok()):
        return None
    user_content = V_build_listing_judge_payload_json(query_text, slice_c, details, only_product_type)
    for m in V_pick_model_sequence():
        for attempt in range(1, V_LLM_RETRY_MAX + 1):
            result = V_llm_post_chat(m, system_prompt, user_content)
            if not result:
                V_logger.warning('%s: %s no response (attempt %d/%d)', log_label, m, attempt, V_LLM_RETRY_MAX)
                continue
            parsed = V_parse_json_from_llm_text(V_llm_choice_text(result))
            if not isinstance(parsed, dict):
                V_logger.warning('%s: %s invalid JSON (attempt %d/%d)', log_label, m, attempt, V_LLM_RETRY_MAX)
                continue
            chosen = V_resolve_item_judge_pick(parsed, slice_c, details, query_text, model=m, attempt=attempt)
            if chosen is not None:
                return chosen
        V_logger.warning('%s: %s exhausted %d retries, trying next model', log_label, m, V_LLM_RETRY_MAX)
    return None

def V_run_voucher_judge_once(query_text: str, slice_c: list, details: dict[str, dict], only_product_type: bool) -> dict | None:
    """One LLM judge pass using PROMPT_VOUCHER_ITEM_JUDGE (run_judge_once parity)."""
    return V_run_item_judge_once(query_text, slice_c, details, only_product_type, V_SYSTEM_PROMPT_VOUCHER_ITEM_JUDGE, log_label='VoucherElector', time_budget_ok=lambda: V_product_pipeline_elapsed_seconds() < V_PRODUCT_FINALISE_ELAPSED_MAX - 5)

def V_heuristic_top_gap_among_candidates(slice_c: list, query_text: str, details: dict[str, dict]) -> float:
    heur_scored = sorted((V_composite_relevance_score(c, query_text, details.get(str(c.get('product_id', '') or '').strip()), None) for c in slice_c), reverse=True)
    return heur_scored[0] - heur_scored[1] if len(heur_scored) > 1 else 10.0

def V_elect_best_product_with_self_consistency(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, *, max_candidates: int=10, self_consistency_gap: float=V_VOUCHER_SELF_CONSISTENCY_GAP) -> dict | None:
    """dual judge pass when heuristic top-gap is narrow."""
    if V_product_pipeline_elapsed_seconds() >= V_PRODUCT_FINALISE_ELAPSED_MAX - 5:
        return None
    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    first_pick = V_run_voucher_judge_once(query_text, slice_c, details, only_product_type)
    if first_pick is None:
        elected = None
    else:
        top_gap = V_heuristic_top_gap_among_candidates(slice_c, query_text, details)
        first_pid = str(first_pick.get('product_id', '') or '').strip()
        if top_gap >= self_consistency_gap:
            elected = first_pick
        else:
            second_pick = V_run_voucher_judge_once(query_text, list(reversed(slice_c)), details, only_product_type)
            if second_pick is None:
                elected = first_pick
            elif str(second_pick.get('product_id', '') or '').strip() == first_pid:
                s1 = float(first_pick.get('_llm_relevance_score', 0))
                s2 = float(second_pick.get('_llm_relevance_score', 0))
                first_pick['_llm_relevance_score'] = min(10.0, s1 + 0.5 * s2 / 10.0)
                elected = first_pick
            else:
                s1 = float(first_pick.get('_llm_relevance_score', 0))
                s2 = float(second_pick.get('_llm_relevance_score', 0))
                elected = first_pick if s1 >= s2 else second_pick
    if elected is not None:
        return elected
    return V_heuristic_item_judge_fallback(slice_c, query_text, reason='heuristic fallback - LLM judge did not return a valid product_id')

def V_elect_best_product_for_voucher_greedy(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, *, max_candidates: int=10, pick_by_self_consistency: bool=V_VOUCHER_GREEDY_PICK_BY_SELF_CONSISTENCY) -> dict | None:
    """Voucher greedy-fill elect only. Toggle self-consistency via pick_by_self_consistency."""
    if pick_by_self_consistency:
        return V_elect_best_product_with_self_consistency(query_text, candidates, details, only_product_type, max_candidates=max_candidates)
    return V_elect_best_product_with_llm(query_text, candidates, details, only_product_type=only_product_type, model=V_OPENROUTER_MODEL_TABLE['BACKUP_LLM_MODEL'], max_candidates=max_candidates)

def V_shrink_result_items_for_trace(items: list) -> list:
    return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:V_RESULT_TRIM_MAX] if isinstance(item, dict)]

def V_compact_tool_result_for_trace(tool_call: dict) -> dict:
    if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
        return tool_call
    inner = tool_call.get('result')
    if isinstance(inner, dict) and isinstance(inner.get('result'), list):
        return {**tool_call, 'result': {**inner, 'result': V_shrink_result_items_for_trace(inner['result'])}}
    if isinstance(inner, list):
        return {**tool_call, 'result': V_shrink_result_items_for_trace(inner)}
    return tool_call

def V_verify_chosen_product_against_spec(*, title: str, price: Any, parsed_spec: dict) -> dict:
    title_lower = (title or '').lower()
    spec = parsed_spec or {}
    kw = [w for w in str(spec.get('keywords', '') or '').lower().split() if w]
    matched = [w for w in kw if w in title_lower]
    missing = [w for w in kw if w not in title_lower]
    price_ok: bool | None = None
    price_note = 'no price range was parsed from the query'
    price_range = spec.get('price_range')
    if price_range:
        try:
            lo, hi = V_parse_price_range_string(str(price_range))
            if price is None:
                price_note = f'no price available to compare against range {price_range}'
            else:
                pv = float(price)
                if lo is not None and pv < lo:
                    price_ok, price_note = (False, f'price {pv} is BELOW lower bound {lo} of range {price_range}')
                elif hi is not None and pv > hi:
                    price_ok, price_note = (False, f'price {pv} is ABOVE upper bound {hi} of range {price_range}')
                else:
                    price_ok, price_note = (True, f'price {pv} fits inside range {price_range}')
        except (TypeError, ValueError):
            price_note = f'price {price!r} is not numeric; could not check range {price_range}'
    has_missing = bool(missing)
    price_bad = price_ok is False
    if not has_missing and (not price_bad):
        note = 'The selected product looks like a genuine match for the parsed query.'
    elif has_missing and price_bad:
        note = f'HONEST MISMATCH: title is missing query terms {missing} and price is outside the requested range. This is the best available candidate, not a clean fit.'
    elif has_missing:
        note = f'HONEST MISMATCH: the selected title is missing query terms {missing}; attributes may still confirm the fit, but the title alone is imperfect.'
    else:
        note = 'HONEST MISMATCH: title matches the keywords but the price does not fit the requested range. Taking it as the closest available option.'
    return {'query_keywords': kw, 'keywords_matched': matched, 'keywords_missing': missing, 'title_contains_all_keywords': not has_missing, 'price_ok': price_ok, 'price_note': price_note, 'overall_note': note}

def V_safe_heuristic_score(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        return round(V_composite_relevance_score(prod, q, parsed_spec=spec), 1)
    except Exception:
        return None

def V_coerce_to_optional_float(v: Any) -> float | None:
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None

def V_build_comparison_reason_text(leader: dict, alt: dict, query: str='', spec: dict | None=None) -> str:
    spec = spec or {}
    parts: list[str] = []
    lead_llm = V_coerce_to_optional_float(leader.get('_llm_relevance_score'))
    alt_llm = V_coerce_to_optional_float(alt.get('_llm_relevance_score'))
    if lead_llm is not None and alt_llm is not None and (abs(lead_llm - alt_llm) > 0.01):
        parts.append(f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}")
    else:
        lead_h = V_coerce_to_optional_float(leader.get('heuristic_score'))
        alt_h = V_coerce_to_optional_float(alt.get('heuristic_score'))
        if lead_h is None or alt_h is None:
            try:
                lead_h = round(V_heuristic_relevance_score(leader, query), 1)
                alt_h = round(V_heuristic_relevance_score(alt, query), 1)
            except Exception:
                lead_h = alt_h = None
        if lead_h is not None and alt_h is not None and (abs(lead_h - alt_h) > 0.01):
            parts.append(f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}")
    keywords_str = str(spec.get('keywords') or query)
    qtoks = {w for w in re.findall('\\b\\w+\\b', keywords_str.lower()) if len(w) > 1 and w not in V_RANK_STOPWORDS}
    if qtoks:
        lead_words = set(re.findall('\\b\\w+\\b', str(leader.get('title', '')).lower()))
        alt_words = set(re.findall('\\b\\w+\\b', str(alt.get('title', '')).lower()))
        lead_only = sorted(qtoks & lead_words - alt_words)
        if lead_only:
            parts.append(f"its title carries query term(s) {lead_only} that the alternative's title omits")
    pr_raw = spec.get('price_range')
    if pr_raw:
        lo, hi = V_parse_optional_price_range(str(pr_raw))
        lp = V_coerce_to_optional_float(leader.get('price'))
        ap = V_coerce_to_optional_float(alt.get('price'))
        if lp is not None and ap is not None:
            if hi is not None and ap > hi and (lp <= hi):
                parts.append(f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range")
            elif lo is not None and lp >= lo and (ap < lo):
                parts.append(f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum")
    if not parts:
        lp = V_coerce_to_optional_float(leader.get('price'))
        ap = V_coerce_to_optional_float(alt.get('price'))
        if lp is not None and ap is not None and (abs(lp - ap) > 0.01):
            parts.append(f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool")
        else:
            parts.append("the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords")
    return '; '.join(parts)

def V_format_single_clause_comparison(leader: dict, alternatives: list, query: str='', spec: dict | None=None) -> str:
    if not leader or not alternatives:
        return ''
    alt = alternatives[0]
    reason = V_build_comparison_reason_text(leader, alt, query, spec)
    return f" I prefer pid={leader.get('product_id', '')} (price={leader.get('price')}) OVER pid={alt.get('product_id', '')} (price={alt.get('price')}) because {reason}."

def V_format_alternate_for_narration(a: dict, query: str, spec: dict | None, *, with_title: bool=True) -> dict:
    entry: dict = {'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'heuristic_score': V_safe_heuristic_score(a, query, spec)}
    if with_title:
        entry['title'] = (a.get('title') or '')[:80]
    llm_sc = a.get('_llm_relevance_score')
    if llm_sc is not None:
        entry['_llm_relevance_score'] = llm_sc
    return entry

def V_top_alternatives_for_narration(leader: dict | None, pool: list, spec: dict | None, query: str, n: int=2, *, with_title: bool=True) -> list[dict]:
    if not leader or not pool:
        return []
    lead_pid = str(leader.get('product_id', '') or '')
    others = [p for p in pool if str(p.get('product_id', '') or '') != lead_pid]
    try:
        others.sort(key=lambda p: V_heuristic_relevance_score(p, query), reverse=True)
    except Exception:
        pass
    return [V_format_alternate_for_narration(a, query, spec, with_title=with_title) for a in others[:n]]

def V_build_find_product_params(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
    p: dict[str, Any] = {'q': quote_plus(query), 'page': page}
    if shop_id:
        p['shop_id'] = shop_id
    if price:
        p['price'] = price
    if sort and sort != 'default':
        p['sort'] = sort
    svc = V_normalize_service_filter(service)
    if svc:
        p['service'] = svc
    return p

def V_search_products(params: dict[str, Any]) -> list[V_ListingRow]:
    return V_search_http_client.get('/search/find_product', params) or []

def V_spec_search_query_term(spec: V_SpecEntry) -> str:
    return spec.get('q') or spec.get('keywords') or V_DEFAULT_QUERY

def V_spec_price_filter_string(spec: V_SpecEntry, *, include_price: bool, price_override: str | None=None) -> str | None:
    if price_override is not None:
        return price_override
    return spec.get('price') or spec.get('price_range') if include_price else None

def V_search_products_for_spec(spec: V_SpecEntry, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[V_ListingRow]:
    price_filter = V_spec_price_filter_string(spec, include_price=include_price)
    service_filter = None if omit_service_from_api else spec.get('service')
    q = V_spec_search_query_term(spec)
    return [row for pg in (1, 2) for row in V_search_products(V_build_find_product_params(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]

def V_search_spec_in_shop_limited(spec: V_SpecEntry, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[V_ListingRow]:
    """In-shop search for one catalog page (default page 1), capped to ``limit`` rows."""
    search_params = V_build_find_product_params(V_spec_search_query_term(spec), page=page, shop_id=str(shop_id), price=V_spec_price_filter_string(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
    batch = V_search_products(search_params)
    deduped = V_deduplicate_products_by_id(batch or [])
    return deduped[:limit]

def V_ranked_shop_ids_from_scored_pairs(spec_pairs: list[tuple[V_ListingRow, float]], max_shops: int) -> list[str]:
    """Shop ids sorted by best per-shop LLM score (desc), deduped, length up to ``max_shops``."""
    return V_top_shop_ids_by_best_score(spec_pairs, max_shops)

def V_top_shop_ids_by_best_score(spec_pairs: list[tuple[V_ListingRow, float]], k: int) -> list[str]:
    best_by_shop: dict[str, float] = {}
    for prod, sc in spec_pairs:
        sid = str(prod.get('shop_id') or '').strip()
        if sid:
            best_by_shop[sid] = max(best_by_shop.get(sid, float('-inf')), float(sc))
    return [sid for sid, _ in sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))][:max(0, int(k))]

def V_spec_has_product_in_shop(spec: V_SpecEntry, shop_id: str) -> bool:
    return any((V_search_spec_in_shop_limited(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))

def V_gather_cross_shop_pool_capped(spec: V_SpecEntry, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[V_ListingRow]:
    """Page 1 per shop, up to ``per_shop`` rows each; dedupe by product_id until ``total_cap``."""
    if not shop_ids or total_cap <= 0:
        return []
    seen_ids: set[str] = set()
    pool: list[V_ListingRow] = []
    for sid in shop_ids:
        remaining = max(0, total_cap - len(pool))
        limit = min(per_shop, remaining)
        if limit <= 0:
            break
        batch = V_search_spec_in_shop_limited(spec, sid, page=1, limit=limit)
        if not batch:
            batch = V_search_spec_in_shop_limited(spec, sid, page=1, limit=limit, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get('product_id') or '').strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= total_cap:
                return pool
    return pool

def V_order_rank_sum_for_two_specs(specs: list[V_SpecEntry], i: int, j: int) -> int:
    a = V_parse_rank_order_integer(specs[i].get('order'))
    b = V_parse_rank_order_integer(specs[j].get('order'))
    return (a or 0) + (b or 0)

def V_deduplicate_spec_pairs_by_shop(pairs: list[tuple[V_ListingRow, float]]) -> list[tuple[V_ListingRow, float]]:
    """One row per shop_id: keep the product with the highest LLM score in this spec."""
    best_by_shop: dict[str, tuple[V_ListingRow, float]] = {}
    for prod, sc in pairs:
        sid = str(prod.get('shop_id') or '').strip()
        if not sid:
            continue
        current = best_by_shop.get(sid)
        if current is None or float(sc) > current[1]:
            best_by_shop[sid] = (prod, float(sc))
    return list(best_by_shop.values())

def V_two_spec_top_shop_ids(spec_pairs: list[tuple[V_ListingRow, float]], k: int) -> list[str]:
    """Dedupe by shop_id; each shop's rank score is the max LLM score among its products."""
    return V_top_shop_ids_by_best_score(spec_pairs, k)

def V_gather_cross_spec_pool_in_shops(spec: V_SpecEntry, shop_ids: list[str], cap: int) -> list[V_ListingRow]:
    """Page 1 per shop; merge and dedupe by product_id until ``cap`` items."""
    if not shop_ids or cap <= 0:
        return []
    per_shop = max(1, cap // len(shop_ids))
    seen_ids: set[str] = set()
    pool: list[V_ListingRow] = []
    for sid in shop_ids:
        batch = V_search_spec_in_shop_limited(spec, sid, page=1, limit=per_shop)
        if not batch:
            batch = V_search_spec_in_shop_limited(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get('product_id') or '').strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= cap:
                return pool
    return pool

def V_spec_to_find_product_query(product: dict, *, include_price: bool=True) -> dict[str, Any]:
    kw = product.get('keywords', 'product')
    svc = product.get('service')
    q = kw + (' only' if 'only' not in kw and (not svc) and bool(product.get('only_product_type')) else '')
    p: dict[str, Any] = {'q': q}
    if include_price and product.get('price_range'):
        p['price'] = product['price_range']
    if svc:
        p['service'] = svc
    return p

def V_compute_voucher_spending_ceiling(voucher: dict) -> float | None:
    dtype = voucher.get('discount_type', 'percentage')
    dval = float(voucher.get('discount_value', 0))
    min_req = float(voucher.get('threshold', 0))
    dcap = float(voucher.get('cap', 0))
    budget = float(voucher.get('budget', 0))
    if dtype == 'fixed':
        ceiling = budget + dval
        return min_req if ceiling <= min_req else ceiling
    rate = dval / 100.0 if dval > 1 else dval
    if rate <= 0 or rate >= 1:
        return None
    if dcap > 0 and budget / (1 - rate) > budget + dcap:
        ceiling = budget + dcap
    else:
        ceiling = budget / (1 - rate)
    return min_req if ceiling <= min_req else ceiling

def V_voucher_percent_pre_discount_ceiling(value: float, gate: float, cap: float, budget: float) -> float | None:
    _ = gate
    rate = value / 100.0 if value > 1 else value
    if budget <= 0 or rate <= 0 or rate >= 1:
        return None
    uncapped_ceiling = budget / (1.0 - rate)
    if cap > 0:
        capped_ceiling = budget + cap
        return min(uncapped_ceiling, capped_ceiling)
    return uncapped_ceiling

def V_voucher_pre_discount_ceiling(voucher: dict) -> float | None:
    """Pre-discount cart total cap (banana ``_orion_voucher_pre_discount_ceiling``)."""
    kind = voucher.get('discount_type', 'percentage')
    value = float(voucher.get('discount_value', 0) or 0)
    gate = float(voucher.get('threshold', 0) or 0)
    cap = float(voucher.get('cap', 0) or 0)
    budget = float(voucher.get('budget', 0) or 0)
    if budget <= 0:
        return None
    if kind == 'fixed':
        if value <= 0:
            return None
        ceiling = budget + value
    else:
        ceiling = V_voucher_percent_pre_discount_ceiling(value, gate, cap, budget)
    if ceiling is None or ceiling <= 0:
        return None
    if gate > ceiling:
        return None
    return ceiling

def V_intersect_price_ranges(a: str | None, b: str | None) -> str | None:
    """Intersect hyphenated price ranges (banana ``_orion_intersect_price_ranges``)."""
    lo_a, hi_a = V_parse_optional_price_range(a) if a else (None, None)
    lo_b, hi_b = V_parse_optional_price_range(b) if b else (None, None)
    lows = [x for x in (lo_a, lo_b) if x is not None]
    highs = [x for x in (hi_a, hi_b) if x is not None]
    lo = max(lows) if lows else None
    hi = min(highs) if highs else None
    if lo is not None and hi is not None and (lo > hi):
        return None
    if lo is None and hi is None:
        return None
    lo_s = f'{lo:.0f}' if lo is not None else '0'
    hi_s = f'{hi:.0f}' if hi is not None else ''
    return f'{lo_s}-{hi_s}'

def V_apply_voucher_ceiling_to_search_spec(spec: V_SpecEntry, ceiling: float | None) -> V_SpecEntry:
    """Merge parsed ``price_range`` with voucher ceiling (banana same-shop collect)."""
    search_spec = dict(spec)
    ceiling_range = f'0-{int(ceiling)}' if ceiling and ceiling > 0 else None
    clipped = V_intersect_price_ranges(spec.get('price_range'), ceiling_range)
    if clipped:
        search_spec['price_range'] = clipped
    elif ceiling_range and (not spec.get('price_range')):
        search_spec['price_range'] = ceiling_range
    return search_spec

def V_numeric_product_price(product: V_ListingRow) -> float | None:
    try:
        v = product.get('price')
        if v is None:
            return None
        x = float(v)
        if x != x or x < 0:
            return None
        return x
    except (TypeError, ValueError):
        return None

def V_intersect_spec_price_with_budget(spec: V_SpecEntry, cap_hi: float) -> tuple[float, float] | None:
    """Intersect ``spec``'s ``price_range`` with ``[0, cap_hi]`` (same-shop voucher complement leg)."""
    if cap_hi < 0:
        return None
    orig_lo, orig_hi = V_parse_optional_price_range(spec.get('price_range'))
    lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
    hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
    return (lo, hi) if lo <= hi + 1e-09 else None

def V_format_price_range_for_api(lo: float, hi: float) -> str:
    return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

def V_product_id_list_from_rows(rows: list) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for rec in rows or []:
        if not isinstance(rec, dict):
            continue
        pid = str(rec.get('product_id', '')).strip()
        if pid and pid not in seen:
            seen.add(pid)
            out.append(pid)
    return out

def V_merge_product_id_lists(id_lists: list[list[str]]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for pid in (str(v).strip() for grp in id_lists or [] for v in grp or []):
        if pid and pid not in seen:
            seen.add(pid)
            result.append(pid)
    return result

def V_parse_rank_order_integer(value: object) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        n = int(value)
        return n if n >= 1 else None
    text = str(value).strip().lower()
    if not text:
        return None
    m = re.match('^(\\d+)', text)
    return int(m.group(1)) if m else None

def V_spec_information_richness_rank(spec: V_SpecEntry) -> int:
    """Lower is better (``1st`` ? 1 wins ties). Missing ``order`` ? large sentinel."""
    rank = V_parse_rank_order_integer(spec.get('order'))
    return V_RICHNESS_RANK_SENTINEL if rank is None else rank

def V_gather_product_ids_from_results(find_results: list[dict]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for resp in find_results or []:
        for prod in resp.get('result') or []:
            pid = str(prod.get('product_id', '')).strip()
        if pid and pid not in seen:
            seen.add(pid)
            out.append(pid)
    return out

def V_clip_price_band_to_spec(floor: float, ceiling: float, price_range: str | None) -> tuple[float, float] | None:
    if ceiling < floor:
        return None
    parsed_lo, parsed_hi = V_parse_optional_price_range(price_range)
    lo = floor if parsed_lo is None else max(floor, parsed_lo)
    hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
    if hi < lo:
        return None
    return (lo, hi)

def V_probe_price_edges(products: list, allowed_total: float) -> tuple[list[float], list[float], list]:
    return V_probe_price_edges_base(products, allowed_total, shop_id=None)

def V_probe_price_edges_base(products: list, allowed_total: float, *, shop_id: str | None) -> tuple[list[float], list[float], list]:
    minima: list[float] = []
    maxima: list[float] = []
    calls: list = []
    scoped_shop_id = str(shop_id) if shop_id is not None else None
    price_window = f'1-{allowed_total:.0f}'
    for spec in products:
        params = V_spec_to_find_product_query(spec, include_price=False)
        scoped_params = dict(params)
        if scoped_shop_id is not None:
            scoped_params['shop_id'] = scoped_shop_id
        for sort_key, output in (('priceasc', minima), ('pricedesc', maxima)):
            response = V_execute_registered_tool_call('find_product', {**scoped_params, 'price': price_window, 'sort': sort_key, 'page': 1})
            calls.append(response)
            first_hit = (response.get('result') or [None])[0]
            output.append(float(first_hit.get('price', 0)) if first_hit else 0.0)
    return (minima, maxima, calls)

def V_probe_price_edges_in_shop(products: list, allowed_total: float, shop_id: str) -> tuple[list[float], list[float], list]:
    return V_probe_price_edges_base(products, allowed_total, shop_id=shop_id)

def V_fetch_products_in_price_band(spec: dict, floor: float, ceiling: float, limit: int=20) -> tuple[list, list]:
    return V_fetch_price_band_hits_base(spec, floor, ceiling, limit=limit, shop_id=None)

def V_fetch_shop_products_in_price_band(spec: dict, floor: float, ceiling: float, shop_id: str, limit: int=20) -> tuple[list, list]:
    return V_fetch_price_band_hits_base(spec, floor, ceiling, limit=limit, shop_id=shop_id)

def V_fetch_price_band_hits_base(spec: dict, floor: float, ceiling: float, *, limit: int, shop_id: str | None) -> tuple[list, list]:
    qp = V_spec_to_find_product_query(spec, include_price=False)
    qp['price'] = f'{floor:.0f}-{ceiling:.0f}'
    if shop_id is not None:
        qp['shop_id'] = str(shop_id)
    calls: list = []
    hits = V_collect_find_product_rows(qp, limit=limit, track_calls=calls)
    return (hits, calls)

def V_compute_marginal_price_band(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], price_range: str | None) -> tuple[float, float] | None:
    other_indices = [idx for idx in range(n_specs) if idx != sidx]
    max_other_sum = sum((maxima[idx] for idx in other_indices))
    min_other_sum = sum((minima[idx] for idx in other_indices))
    floor_raw = max(0.0, threshold - max_other_sum)
    ceiling_raw = allowed_total - min_other_sum
    return V_clip_price_band_to_spec(floor_raw, ceiling_raw, price_range)

def V_swap_candidate_pair_list(pool: dict, floor_score: float) -> list[tuple[dict, float]]:
    filtered = pool.get('filtered')
    if filtered:
        return list(filtered)
    scored = pool.get('scored')
    if scored:
        eligible = []
        for prod, score in scored:
            if score >= floor_score:
                eligible.append((prod, score))
        return eligible if eligible else list(scored)
    raw_rows = pool.get('raw') or []
    return [(dict(row), 0.0) for row in raw_rows]

def V_initialize_voucher_picks(pools: list[dict | None]) -> list[dict] | None:
    picks: list[dict] = []
    for pool in pools:
        if pool is None:
            return None
        raw_pool = pool.get('raw')
        if not raw_pool:
            return None
        filtered = pool.get('filtered')
        if filtered:
            best_product, best_score = max(filtered, key=lambda pair: pair[1])
            chosen = dict(best_product)
            chosen['_llm_relevance_score'] = float(best_score)
            picks.append(chosen)
            continue
        first = dict(raw_pool[0])
        first_pid = str(first.get('product_id', '')).strip()
        scored_rows = pool.get('scored') or []
        matching_score = next((float(score) for prod, score in scored_rows if str(prod.get('product_id', '')).strip() == first_pid), 0.0)
        first['_llm_relevance_score'] = matching_score
        picks.append(first)
    return picks

def V_swap_to_cheaper_alternative(products: list[dict], pools: list[dict], picks: list[dict], floor_score: float, swap_delta: float) -> tuple[int, dict, float] | None:
    swap_candidates: list[tuple[float, float, int, dict]] = []
    for sidx, pool in enumerate(pools):
        current_pick = picks[sidx]
        current_pid = str(current_pick.get('product_id', ''))
        current_price = float(current_pick.get('price', 0) or 0)
        alternatives = V_swap_candidate_pair_list(pool, floor_score)
        for alt_product, alt_score in alternatives:
            alt_pid = str(alt_product.get('product_id', ''))
            if not alt_pid or alt_pid == current_pid:
                continue
            alt_price = float(alt_product.get('price', 0) or 0)
            if alt_price > current_price - swap_delta:
                continue
            richness = V_parse_rank_order_integer(products[sidx].get('order'))
            richness_score = float(sidx + 1000) if richness is None else float(richness)
            swap_candidates.append((float(alt_score), richness_score, sidx, dict(alt_product)))
    if not swap_candidates:
        return None
    swap_candidates.sort(key=lambda item: (item[0], -item[1], item[2]))
    best_score, _best_richness, best_idx, best_product = swap_candidates[0]
    return (best_idx, best_product, best_score)

def V_build_marginal_margin_pools(products: list[dict], n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], query: str, floor_score: float, *, shop_id: str | None=None) -> tuple[list[dict | None], list]:
    all_calls: list = []
    pools: list[dict | None] = []
    for sidx in range(n_specs):
        spec = products[sidx]
        band = V_compute_marginal_price_band(sidx, n_specs, threshold, allowed_total, minima, maxima, spec.get('price_range'))
        if band is None:
            pools.append(None)
            continue
        search_q = V_spec_llm_query_text(spec, query)
        if shop_id:
            hits, calls = V_fetch_shop_products_in_price_band(spec, band[0], band[1], shop_id, limit=20)
        else:
            hits, calls = V_fetch_products_in_price_band(spec, band[0], band[1], limit=20)
        all_calls.extend(calls)
        if not hits:
            pools.append(None)
            continue
        pids = [str(p.get('product_id', '')) for p in hits if p.get('product_id')]
        details = V_load_product_details(pids)
        scored_raw = V_score_product_listings_with_llm(search_q, hits, details, only_product_type=bool(spec.get('only_product_type', False)))
        scored_pairs: list[tuple[dict, float]] = []
        for pr, sc in scored_raw:
            row = dict(pr)
            row['_llm_relevance_score'] = float(sc)
            scored_pairs.append((row, float(sc)))
        filtered_pairs = [(p, s) for p, s in scored_pairs if s >= floor_score]
        pools.append({'scored': scored_pairs, 'filtered': filtered_pairs, 'raw': [dict(x) for x in hits], 'band': {'floor': float(band[0]), 'ceiling': float(band[1])}})
    return (pools, all_calls)

def V_index_products_by_shop(broad_results: Sequence[Sequence[V_ListingRow]]) -> dict[str, dict[int, list[V_ListingRow]]]:
    index: dict[str, dict[int, list[V_ListingRow]]] = defaultdict(lambda: defaultdict(list))
    for idx, products in enumerate(broad_results):
        for prod in products:
            sid = str(prod.get('shop_id', ''))
            if sid:
                index[sid][idx].append(prod)
    return index

def V_filter_pairs_by_score_floor(spec_scored: list[list[tuple[V_ListingRow, float]]], floor: float) -> list[list[tuple[V_ListingRow, float]]]:
    """Keep only (product, llm_batch_score) pairs at/above *floor* (Case C tightened view)."""

    def filter_pairs_floor(row: list[tuple[V_ListingRow, float]]) -> list[tuple[V_ListingRow, float]]:
        thr = float(floor)
        return [(p, float(sc)) for p, sc in row if float(sc) >= thr]
    return [filter_pairs_floor(row) for row in spec_scored]

def V_product_satisfies_service_filter(product: V_ListingRow, service_spec: str | None) -> bool:
    if not service_spec:
        return True
    required = {s.strip() for s in str(service_spec).split(',') if s.strip()}
    if not required:
        return True
    offered = set(product.get('service') or []) if isinstance(product.get('service'), list) else set()
    return required.issubset(offered)

def V_sort_shops_by_coverage_score(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[V_ListingRow]]], specs: list[V_SpecEntry], query: str) -> list[str]:
    """Rank shops by summed best per-spec title heuristic (for Case-B prerank)."""
    spec_queries = [V_spec_llm_query_text(spec, query) for spec in specs]

    def best_spec_score(candidates: list[V_ListingRow], search_q: str) -> float:
        if not candidates:
            return 0.0
        return max((V_heuristic_relevance_score(p, search_q) for p in candidates), default=0.0)

    def score_store(store_id: str) -> float:
        spec_pools = shop_coverage.get(store_id) or {}
        return sum((best_spec_score(spec_pools.get(spec_idx, []), spec_queries[spec_idx]) for spec_idx in range(len(specs))))
    ranked = [(store_id, score_store(store_id)) for store_id in shop_ids]
    ranked.sort(key=lambda pair: (-pair[1], pair[0]))
    V_logger.info(f'ranked: {ranked}')
    return [store_id for store_id, _ in ranked]

def V_collect_specs_search_pages(specs: list[V_SpecEntry], *, max_pages: int, collect_cap: int | None, voucher_ceiling: float | None=None) -> tuple[list[list[V_ListingRow]], list]:
    all_results: list[list[V_ListingRow]] = []
    search_calls: list = []
    pages = tuple(range(1, max_pages + 1))
    V_logger.info(f'Started Search by specs')
    for spec in specs:
        search_spec = V_apply_voucher_ceiling_to_search_spec(spec, voucher_ceiling) if voucher_ceiling is not None else spec
        hits = V_collect_find_product_rows(V_spec_to_find_product_query(search_spec), pages=pages, limit=collect_cap, track_calls=search_calls)
        all_results.append(hits)
    V_logger.info('Finished search by spec')
    return (all_results, search_calls)

def V_load_product_details_and_elect(spec: V_SpecEntry, products: list[V_ListingRow], query: str, *, model: str) -> dict | None:
    """Load listing details for *products*, then run the item-judge elector."""
    search_q = V_spec_llm_query_text(spec, query)
    details = V_load_product_details(V_product_id_list_from_rows(products))
    return V_elect_best_product_with_llm(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)), model=model)

def V_score_spec_product_pool(spec: V_SpecEntry, products: list[V_ListingRow], query_fallback: str, *, score_floor: float | None=None) -> tuple[list[tuple[V_ListingRow, float]], list[tuple[V_ListingRow, float]]]:
    search_q = V_spec_llm_query_text(spec, query_fallback)
    details = V_load_product_details(V_product_id_list_from_rows(products))
    scored_pairs = V_score_product_listings_with_llm(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)))
    full = list(scored_pairs)
    if score_floor is None:
        return (full, full)
    filtered = [(p, sc) for p, sc in scored_pairs if sc >= score_floor]
    return (full, filtered)

def V_score_all_specs_product_pools(specs: list[V_SpecEntry], all_results: list[list[V_ListingRow]], query_fallback: str, score_floor: float, *, prefetch_details: bool=True) -> tuple[list[list[tuple[V_ListingRow, float]]], list[list[tuple[V_ListingRow, float]]]]:
    n_specs = min(len(specs), len(all_results))
    if n_specs == 0:
        return ([], [])
    if prefetch_details:
        union_pids = V_merge_product_id_lists([V_product_id_list_from_rows(all_results[i]) for i in range(n_specs)])
        if union_pids:
            V_load_product_details(union_pids)
    V_logger.info('Started scoring candidates by per spec')
    scored_by_idx = V_parallel_execute({sidx: lambda spec=spec, products=products: V_score_spec_product_pool(spec, products, query_fallback, score_floor=score_floor) for sidx, (spec, products) in enumerate(zip(specs, all_results))}, max_workers=min(V_SPEC_SCORE_PARALLEL_MAX, max(1, n_specs)))
    spec_scored_full: list[list[tuple[V_ListingRow, float]]] = []
    spec_scored: list[list[tuple[V_ListingRow, float]]] = []
    for sidx in range(n_specs):
        full, filtered = scored_by_idx[sidx]
        spec_scored_full.append(full)
        spec_scored.append(filtered)
        V_logger.info('_process_shop_query: spec[%d] %d products ? %d passed score >= %.1f', sidx, len(full), len(filtered), score_floor)
    V_logger.info('Finished scoring by per spec')
    return (spec_scored_full, spec_scored)

def V_elect_product_for_shop_spec(shop_id: str, sidx: int, spec: V_SpecEntry, shop_coverage: dict[str, dict[int, list[V_ListingRow]]], query: str, *, model: str) -> tuple[float, dict] | None:
    products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
    if not products:
        return None
    chosen = V_load_product_details_and_elect(spec, products, query, model=model)
    if chosen:
        sc = float(chosen.get('_llm_relevance_score', 0))
        return (sc, {'product_id': str(chosen.get('product_id', '')), 'reason': chosen.get('_llm_reason', ''), 'score': sc})
    return (0.0, {'product_id': str(products[0].get('product_id', '')), 'reason': '', 'score': 0.0})

def V__product_ids_in_shop_coverage(shop_coverage: dict[str, dict[int, list[V_ListingRow]]], shop_ids: Sequence[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for shop_id in shop_ids:
        for rows in (shop_coverage.get(shop_id) or {}).values():
            for row in rows:
                pid = str(row.get('product_id', ''))
                if pid and pid not in seen:
                    seen.add(pid)
                    ordered.append(pid)
    return ordered

def V_choose_shop_with_llm(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[V_ListingRow]]], specs: list[V_SpecEntry], query: str) -> tuple[str | None, dict[int, dict]]:
    best_shop: str | None = None
    best_total: float = -1.0
    best_chosen: dict[int, dict] = {}
    judge_model = V_OPENROUTER_MODEL_TABLE['BACKUP_LLM_MODEL']
    if not shop_ids or not specs:
        V_logger.info('choose_shop_with_llm: winner=%s total_score=%.1f chosen=%s', best_shop, best_total, best_chosen)
        return (best_shop, best_chosen)
    prefetch_pids = V__product_ids_in_shop_coverage(shop_coverage, shop_ids)
    if prefetch_pids:
        V_load_product_details(prefetch_pids)
    n_specs = len(specs)
    pick_by_shop_spec = V_parallel_execute({(shop_id, sidx): lambda sid=shop_id, ix=sidx: V_elect_product_for_shop_spec(sid, ix, specs[ix], shop_coverage, query, model=judge_model) for shop_id in shop_ids for sidx in range(n_specs)}, max_workers=min(V_CHOOSE_SHOP_PARALLEL_MAX, max(1, len(shop_ids) * n_specs)))
    for shop_id in shop_ids:
        total_score = 0.0
        chosen_for_shop: dict[int, dict] = {}
        for sidx in range(n_specs):
            picked = pick_by_shop_spec.get((shop_id, sidx))
            if picked is None:
                continue
            sc, payload = picked
            V_logger.info(f'sc: {sc}')
            V_logger.info(f'payload: {payload}')
            total_score += sc
            chosen_for_shop[sidx] = payload
            V_logger.info(f'chosen_for_shop: {chosen_for_shop}')
        if total_score > best_total:
            V_logger.info(f'shop_id: {shop_id}')
            V_logger.info(f'total_score: {total_score}')
            V_logger.info(f'best_total: {best_total}')
            best_total = total_score
            best_shop = shop_id
            best_chosen = chosen_for_shop
    V_logger.info('choose_shop_with_llm: winner=%s total_score=%.1f chosen=%s', best_shop, best_total, best_chosen)
    return (best_shop, best_chosen)

def V_deepest_spec_index_by_richness(spec_indices: list[int], specs: list[V_SpecEntry]) -> int:

    def raw_richness_tuple(spec: V_SpecEntry) -> tuple[float, int, int]:
        kw_count = len((spec.get('keywords') or '').split())
        price_score = 0.0
        pr = spec.get('price_range') or ''
        if pr and '-' in pr:
            parts = pr.split('-', 1)
            lo, hi = (parts[0].strip(), parts[1].strip())
            price_score = 1.5 if lo and hi else 1.0
        svc_count = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])
        return (price_score, kw_count, svc_count)
    raw = {idx: raw_richness_tuple(specs[idx]) for idx in spec_indices}
    max_kw = max((v[1] for v in raw.values()))
    max_svc = max((v[2] for v in raw.values()))
    final: dict[int, float] = {}
    for idx, (ps, kc, sc) in raw.items():
        score = ps
        if kc == max_kw:
            score += 1.0
        if sc == max_svc:
            score += 1.0
        final[idx] = score
    max_score = max(final.values())
    winners = [idx for idx, sv in final.items() if sv == max_score]
    return min(winners, key=lambda i: (V_spec_information_richness_rank(specs[i]), i))

def V_search_products_in_shop_with_fallback(spec: V_SpecEntry, shop_id: str, *, allow_keyword_trim: bool=False) -> list[V_ListingRow]:
    products = V_search_products_for_spec(spec, shop_id=shop_id)
    if not products:
        products = V_search_products_for_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if products or not allow_keyword_trim:
        return products
    kw_full = str(spec.get('keywords') or spec.get('q') or '')
    words = kw_full.split()
    for trimmed in (' '.join(words[:2]), words[0] if words else ''):
        if trimmed and trimmed != kw_full:
            relax_spec = dict(spec)
            relax_spec['keywords'] = trimmed
            relax_spec['q'] = trimmed
            products = V_search_products_for_spec(relax_spec, shop_id=shop_id, omit_service_from_api=True)
            if products:
                return products
    return []

def V_pick_best_product_for_spec_in_shop(spec: V_SpecEntry, shop_id: str, query: str, products: list[V_ListingRow]) -> V_ListingRow | None:
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = V_load_product_details(pids)
    best = V_elect_best_product_with_llm(V_spec_llm_query_text(spec, query), products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=V_OPENROUTER_MODEL_TABLE['BACKUP_LLM_MODEL'])
    return best if best is not None else products[0]

def V_select_best_product_in_shop(spec: V_SpecEntry, shop_id: str, query: str) -> V_ListingRow | None:
    products = V_search_products_in_shop_with_fallback(spec, shop_id)
    return V_pick_best_product_for_spec_in_shop(spec, shop_id, query, products)

def V_select_in_shop_with_relaxed_query(spec: V_SpecEntry, shop_id: str, query: str) -> V_ListingRow | None:
    """Match ``race_31/agent_empty.py`` ``_search_within_shop``: service drop, then keyword trim."""
    products = V_search_products_in_shop_with_fallback(spec, shop_id, allow_keyword_trim=True)
    return V_pick_best_product_for_spec_in_shop(spec, shop_id, query, products)

def V_shop_empty_scored_and_coverage(spec_scored_full: list[list[tuple[V_ListingRow, float]]], score_floor: float) -> tuple[list[list[tuple[V_ListingRow, float]]], dict[str, dict[int, list[V_ListingRow]]]]:
    """Mirror agent_empty: thresholded pools for shop index; if any spec is empty, use full scores."""
    filtered = [[(p, float(s)) for p, s in scored if float(s) >= score_floor] for scored in spec_scored_full]
    if any((len(bucket) == 0 for bucket in filtered)):
        filtered = [list(scored) for scored in spec_scored_full]
    broad = [[p for p, _ in row] for row in filtered]
    return (filtered, V_index_products_by_shop(broad))

def V_shop_empty_attempt_partial_coverage(specs: list[V_SpecEntry], spec_scored: list[list[tuple[V_ListingRow, float]]], shop_coverage: dict[str, dict[int, list[V_ListingRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
    """``_attempt_partial_coverage`` (sorted shop-id tie-break)."""
    partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == n_specs - 1}
    if not partial:
        return (None, {})
    pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for p, sc in scored}

    def shop_total(cov: dict[int, list[V_ListingRow]]) -> float:
        total = 0.0
        for _idx, prods in cov.items():
            total += max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in prods), default=0.0)
        return total
    shop_scores = {sid: shop_total(cov) for sid, cov in partial.items()}
    max_score = max(shop_scores.values())
    best_shops = sorted((sid for sid, s in shop_scores.items() if s == max_score))
    winner = best_shops[0]
    coverage = partial[winner]
    covered = set(coverage.keys())
    missing_idx = next((i for i in range(n_specs) if i not in covered))
    pids: list[str | None] = [None] * n_specs
    for idx in covered:
        shop_pids = {str(p.get('product_id', '')) for p in coverage[idx]}
        best_p = next((p for p, _ in spec_scored[idx] if str(p.get('product_id', '')) in shop_pids), coverage[idx][0] if coverage[idx] else None)
        if best_p:
            pids[idx] = str(best_p.get('product_id', ''))
    best_missing = V_select_in_shop_with_relaxed_query(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    pids[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in pids)):
        return (None, {})
    ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    return (pids, ctx)

def V_shop_empty_anchor_fallback_resolution(specs: list[V_SpecEntry], spec_scored_full: list[list[tuple[V_ListingRow, float]]], query: str, n_specs: int, *, max_anchor_shops: int=V_EMPTY_SHOP_ANCHOR_CAP) -> tuple[list[str] | None, dict]:
    """Port of ``race_31/agent_empty.py`` ``_fallback_anchor_resolution`` (uses relaxed in-shop search)."""
    spec_scored, shop_cov_empty = V_shop_empty_scored_and_coverage(spec_scored_full, float(V_SHOP_SCORE_MIN))
    if n_specs >= 3:
        pids, ctx = V_shop_empty_attempt_partial_coverage(specs, spec_scored, shop_cov_empty, query, n_specs)
        if pids:
            return (pids, ctx)
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return (None, {})
    top_by_spec = V_global_top_products_by_score(spec_scored, global_max)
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
        winning_idx = V_deepest_spec_index_by_richness(top_spec_indices, specs)
        resolution_mode = 3
        tie_note = f'Top score {global_max:.1f} tied across specs {top_spec_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
    ranked_anchors = V_order_anchor_candidate_pool(spec_scored, n_specs, max_anchor_shops)
    if not ranked_anchors:
        return (None, {})
    for attempt_num, (_score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
        if V_seconds_remaining_in_session() < V_ANCHOR_TIMEOUT_SEC:
            break
        anchor_shop_id = str(anchor.get('shop_id', ''))
        if not anchor_shop_id:
            continue
        out_pids: list[str | None] = [None] * n_specs
        out_pids[anchor_spec_idx] = str(anchor.get('product_id', ''))
        filled_specs: list[dict] = []
        anchor_ok = True
        for i in range(n_specs):
            if i == anchor_spec_idx:
                continue
            best = V_select_in_shop_with_relaxed_query(specs[i], anchor_shop_id, query)
            if not best:
                anchor_ok = False
                break
            out_pids[i] = str(best.get('product_id', ''))
            filled_specs.append({'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': str(best.get('_llm_reason', '') or '')})
        if anchor_ok and all((pid is not None for pid in out_pids)):
            ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop_id}, 'filled_specs': filled_specs}
            return (out_pids, ctx)
    return (None, {})

def V_resolve_partial_shop_coverage(specs: list[V_SpecEntry], spec_scored: list[list[tuple[V_ListingRow, float]]], shop_coverage: dict[str, dict[int, list[V_ListingRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
    V_logger.info(f'Running resolve_partial_shop_coverage')
    target = n_specs - 1
    partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == target}
    if not partial:
        return (None, {})
    pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for p, sc in scored}

    def shop_total(cov: dict) -> float:
        return sum((max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in products), default=0.0) for products in cov.values()))
    shop_scores = {sid: shop_total(cov) for sid, cov in partial.items()}
    max_score = max(shop_scores.values())
    winner = max(shop_scores.items(), key=lambda item: item[1])[0]
    coverage = partial[winner]
    covered = set(coverage.keys())
    missing_idx = next((i for i in range(n_specs) if i not in covered))
    resolved: list[str | None] = [None] * n_specs

    def best_covered_pid(sidx: int) -> str | None:
        shop_pids = {str(p.get('product_id', '')) for p in coverage[sidx]}
        best = next((p for p, _ in spec_scored[sidx] if str(p.get('product_id', '')) in shop_pids), coverage[sidx][0] if coverage[sidx] else None)
        return str(best.get('product_id', '')) if best else None
    for sidx in covered:
        resolved[sidx] = best_covered_pid(sidx)
    best_missing = V_select_best_product_in_shop(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    resolved[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in resolved)):
        return (None, {})
    ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    return (resolved, ctx)

def V_global_top_products_by_score(spec_scored: list[list[tuple[V_ListingRow, float]]], global_max: float) -> dict[int, list[V_ListingRow]]:
    top_by_spec: dict[int, list[V_ListingRow]] = defaultdict(list)
    for sidx, scored in enumerate(spec_scored):
        for prod, sc in scored:
            if sc >= global_max:
                top_by_spec[sidx].append(prod)
    return top_by_spec

def V_classify_case_c_scenario(spec_scored: list[list[tuple[V_ListingRow, float]]], specs: list[V_SpecEntry]) -> int:
    """Classify the Case C anchor sub-case without resolving.

    Returns:
        1 ? single unique global top-scorer (clear anchor)
        2 ? multiple products tied at global_max within one spec
        3 ? global_max tied across multiple specs
        0 ? no signal (all scored lists empty or zero score)
    """
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return 0
    top_by_spec = V_global_top_products_by_score(spec_scored, global_max)
    top_indices = list(top_by_spec.keys())
    if len(top_indices) == 1:
        spec_idx = top_indices[0]
        return 1 if len(top_by_spec[spec_idx]) == 1 else 2
    return 3

def V_pick_anchor_from_candidates(cands: list[V_ListingRow]) -> V_ListingRow:
    return cands[0] if len(cands) == 1 else min(cands, key=lambda p: p.get('price') or float('inf'))

def V_order_anchor_candidate_pool(spec_scored: list[list[tuple[V_ListingRow, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, V_ListingRow]]:
    """Round-robin through scored lists to build a diverse, shop-deduplicated anchor candidate list."""
    seen_shops: set[str] = set()
    out: list[tuple[float, int, V_ListingRow]] = []

    def push_anchor_entry(entry: tuple[float, int, V_ListingRow]) -> None:
        if len(out) >= max_shops:
            return
        sid = str(entry[2].get('shop_id', '') or '')
        if not sid or sid in seen_shops:
            return
        seen_shops.add(sid)
        out.append(entry)
    max_depth = max((len(spec_scored[si]) for si in range(n_specs)), default=0)
    for rank in range(min(max_depth, 12)):
        for si in range(n_specs):
            if rank < len(spec_scored[si]):
                prod, sc = spec_scored[si][rank]
                push_anchor_entry((float(sc), si, prod))
            if len(out) >= max_shops:
                return out
    return out

def V_run_anchor_shop_strategy(specs: list[V_SpecEntry], spec_scored: list[list[tuple[V_ListingRow, float]]], shop_coverage: dict[str, dict[int, list[V_ListingRow]]], query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
    """Anchor-product strategy for Case C (no full-coverage shop).

    Routing after partial coverage (n-1 specs) fails:
    ? shop_voucher (any n_specs) OR shop with n_specs = 4 ? anchor v2:
        rank shops by best LLM score, pick top 5 + ties, fetch 10 candidates
        per spec per shop, re-score, apply Case-B logic to elect winner.
        shop_voucher adds price cap on fetch and cart-total guard after elect.
    ? shop with n_specs < 4 ? original anchor loop:
        iterate ranked anchor candidates (one per shop), lock the anchor's
        shop, search each remaining spec inside that shop via select_best_product_in_shop.
    Returns (resolved_pids, context_dict) or (None, {}) on failure.
    """
    if max_anchor_shops is None:
        max_anchor_shops = V_ANCHOR_SHOP_LIMIT
    if n_specs >= 3:
        resolved, partial_ctx = V_resolve_partial_shop_coverage(specs, spec_scored, shop_coverage, query, n_specs)
        if resolved:
            return (resolved, partial_ctx)
    use_v2 = is_shop_voucher or n_specs >= 4
    V_logger.info(f'In run_anchor_shop_strategy, use_v2: {use_v2} \n')
    if not use_v2:
        V_logger.info('================== Failed n-1 specs coverage, trying original anchor loop ==================')
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return (None, {})
        top_by_spec = V_global_top_products_by_score(spec_scored, global_max)
        top_indices = list(top_by_spec.keys())
        if len(top_indices) == 1:
            spec_idx = top_indices[0]
            if len(top_by_spec[spec_idx]) == 1:
                resolution_mode = 1
                tie_note = 'Single global top-scoring product; anchoring directly.'
            else:
                resolution_mode = 2
                tie_note = f'{len(top_by_spec[spec_idx])} products tied at score {global_max:.1f} in spec[{spec_idx}]; iterating shops by price/rank.'
        else:
            winning_idx = V_deepest_spec_index_by_richness(top_indices, specs)
            resolution_mode = 3
            tie_note = f'Top score {global_max:.1f} tied across specs {top_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
        ranked_anchors = V_order_anchor_candidate_pool(spec_scored, n_specs, max_anchor_shops)
        if not ranked_anchors:
            return (None, {})
        for attempt_num, (score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
            if V_seconds_remaining_in_session() < V_ANCHOR_TIMEOUT_SEC:
                V_logger.info('run_anchor_shop_strategy: deadline guard triggered at attempt %d (remaining=%.1fs)', attempt_num + 1, V_seconds_remaining_in_session())
                break
            anchor_shop = str(anchor.get('shop_id', ''))
            if not anchor_shop:
                continue
            V_logger.info('run_anchor_shop_strategy: attempt=%d resolution_mode=%d anchor spec_idx=%d product_id=%s shop_id=%s score=%.1f', attempt_num + 1, resolution_mode, anchor_spec_idx, anchor.get('product_id'), anchor_shop, score)
            resolved_loop: list[str | None] = [None] * n_specs
            resolved_loop[anchor_spec_idx] = str(anchor.get('product_id', ''))
            filled: list[dict] = []
            anchor_ok = True
            for sidx in range(n_specs):
                if sidx == anchor_spec_idx:
                    continue
                best = V_select_best_product_in_shop(specs[sidx], anchor_shop, query)
                if not best:
                    V_logger.info('run_anchor_shop_strategy: no product for spec[%d] in shop %s (attempt %d)', sidx, anchor_shop, attempt_num + 1)
                    anchor_ok = False
                    break
                resolved_loop[sidx] = str(best.get('product_id', ''))
                filled.append({'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': best.get('_llm_reason', '')})
            if anchor_ok and all((pid is not None for pid in resolved_loop)):
                ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop}, 'filled_specs': filled}
                return (resolved_loop, ctx)
        return (None, {})
    V_logger.info('================== Failed n-1 specs coverage, trying anchor v2 (re-score top shops) ==================')
    _ANCHOR_V2_TOP_N = 5
    best_by_shop: dict[str, float] = {}
    for scored in spec_scored:
        for prod, sc in scored:
            sid = str(prod.get('shop_id') or '').strip()
            if not sid:
                continue
            if sc > best_by_shop.get(sid, -1.0):
                best_by_shop[sid] = sc
    if not best_by_shop:
        return (None, {})
    ranked_shop_scores = sorted(best_by_shop.items(), key=lambda x: -x[1])
    selected_shops: list[str] = []
    cutoff_score: float | None = None
    for i, (sid, sc) in enumerate(ranked_shop_scores):
        if i < _ANCHOR_V2_TOP_N:
            selected_shops.append(sid)
            cutoff_score = sc
        elif cutoff_score is not None and sc == cutoff_score:
            selected_shops.append(sid)
        else:
            break
    V_logger.info('run_anchor_shop_strategy v2: selected %d anchor shops (top %d + ties at %.1f): %s', len(selected_shops), _ANCHOR_V2_TOP_N, cutoff_score or 0.0, selected_shops)
    if not selected_shops:
        return (None, {})
    allowed_total: float | None = None
    if voucher_budget is not None:
        _, allowed_total = voucher_budget
    anchor_search_results: list[list[V_ListingRow]] = []
    for sidx, spec in enumerate(specs):
        spec_cands: list[V_ListingRow] = []
        seen_pids: set[str] = set()
        price_override: str | None = None
        if allowed_total is not None:
            iw = V_intersect_spec_price_with_budget(spec, allowed_total)
            if iw is not None:
                price_override = V_format_price_range_for_api(iw[0], iw[1])
        for shop_id in selected_shops:
            hits = V_search_spec_in_shop_limited(spec, shop_id, page=1, limit=10, price_override=price_override)
            for h in hits:
                pid = str(h.get('product_id', ''))
                if pid and pid not in seen_pids:
                    spec_cands.append(h)
                    seen_pids.add(pid)
        anchor_search_results.append(spec_cands)
        V_logger.info('run_anchor_shop_strategy v2: spec[%d] fetched %d candidates across %d shops', sidx, len(spec_cands), len(selected_shops))
    anchor_spec_scored: list[list[tuple[V_ListingRow, float]]] = []
    for sidx, (spec, cands) in enumerate(zip(specs, anchor_search_results)):
        if not cands:
            anchor_spec_scored.append([])
            continue
        full, _ = V_score_spec_product_pool(spec, cands, query, score_floor=None)
        anchor_spec_scored.append(full)
        V_logger.info('run_anchor_shop_strategy v2: spec[%d] re-scored %d candidates (no post-score filter)', sidx, len(full))
    anchor_filtered: list[list[V_ListingRow]] = [[p for p, _ in scored] for scored in anchor_spec_scored]
    anchor_shop_cov = V_index_products_by_shop(anchor_filtered)
    anchor_full_shops = [sid for sid, cov in anchor_shop_cov.items() if len(cov) == n_specs]
    V_logger.info('run_anchor_shop_strategy v2: %d full-coverage shops after re-scoring: %s', len(anchor_full_shops), anchor_full_shops)
    if not anchor_full_shops:
        return (None, {})
    preranked = V_sort_shops_by_coverage_score(anchor_full_shops, anchor_shop_cov, specs, query)
    top_pool = preranked[:V_SHOP_TOP_N]
    shop_id, chosen = V_choose_shop_with_llm(top_pool, anchor_shop_cov, specs, query)
    chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
    if not (shop_id and len(chosen_ids) == n_specs):
        return (None, {})
    if voucher_budget is not None and allowed_total is not None:
        total_price = 0.0
        for sidx in range(n_specs):
            chosen_pid = chosen[sidx]['product_id']
            pool = (anchor_shop_cov.get(shop_id) or {}).get(sidx, [])
            prod = next((p for p in pool if str(p.get('product_id', '')) == chosen_pid), None)
            if prod is not None:
                pr = V_numeric_product_price(prod)
                if pr is not None:
                    total_price += pr
        if total_price > allowed_total + 1e-06:
            V_logger.info('run_anchor_shop_strategy v2: voucher total %.2f > allowed_total %.2f; rejecting shop %s', total_price, allowed_total, shop_id)
            return (None, {})
    ctx = {'resolution_mode': 5, 'anchor_shops_selected': selected_shops, 'anchor_full_shops_count': len(anchor_full_shops), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(selected_shops)} top-ranked shops selected, {len(anchor_full_shops)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx].get('reason', ''), 'score': chosen[sidx].get('score', 0.0)} for sidx in range(n_specs) if sidx in chosen]}
    return (list(chosen_ids), ctx)

def V_route_query_task_kind(query: str) -> str:
    query_lower = query.lower()
    voucher_signals = {'voucher', 'budget', 'discount'}
    if any((sig in query_lower for sig in voucher_signals)):
        return 'voucher'
    shop_keywords = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', query_lower)
    if 'shop' in query_lower and (shop_keywords is not None or V_MULTI_PRODUCT_SPLIT_REGEX.search(query) is not None):
        return 'shop'
    return 'product'

def V_extract_keyword_tokens(text: str) -> list[str]:
    text_lower = text.lower()
    alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in V_PARSE_STOPWORDS]
    mixed_tokens = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text_lower)
    kw_tokens = alpha_words[:6]
    for tok in mixed_tokens[:2]:
        if tok not in kw_tokens:
            kw_tokens.append(tok)
    for num_token in re.findall('(\\d+)#', text)[:2]:
        if num_token not in kw_tokens:
            kw_tokens.append(num_token)
    return kw_tokens

def V_extract_price_range_from_text(text: str) -> str | None:
    """Derive canonical price_range from natural language in a product slice."""
    if not text or not isinstance(text, str):
        return None
    from_to = re.search('(?:priced\\s+)?from\\s+(\\d{1,6})\\s+to\\s+(\\d{1,6})', text, re.I)
    if from_to:
        return f'{from_to.group(1)}-{from_to.group(2)}'
    between_match = re.search('between\\s+(\\d{1,6})\\s+and\\s+(\\d{1,6})', text, re.I)
    if between_match:
        return f'{between_match.group(1)}-{between_match.group(2)}'
    range_match = re.search('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)', text, re.I)
    if range_match:
        return f'{range_match.group(1)}-{range_match.group(2)}'
    min_match = re.search('(?:greater|more|over|above|at\\s+least|minimum|min\\.?|>)\\s*(?:than\\s*)?(\\d{1,6})', text, re.I)
    if min_match:
        return f'{min_match.group(1)}-'
    max_match = re.search('(?:less|under|below|at\\s+most|maximum|max\\.?|<)\\s*(?:than\\s*)?(\\d{1,6})', text, re.I)
    if max_match:
        return f'-{max_match.group(1)}'
    if re.search('(?:price|pesos|php|cost)', text, re.I):
        range_match2 = re.search('(\\d{1,6})\\s+(?:to|and)\\s+(\\d{1,6})', text)
        if range_match2:
            return f'{range_match2.group(1)}-{range_match2.group(2)}'
    return None

def V_extract_service_flags_from_text(text_lower: str) -> str | None:
    svc_parts: list[str] = []
    service_signals = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
    for svc_name, markers in service_signals:
        if any((marker in text_lower for marker in markers)):
            svc_parts.append(svc_name)
    return ','.join(svc_parts) if svc_parts else None

def V_regex_parse_single_product_spec(text: str) -> dict:
    """Extract keywords, price_range, and service from a single product text fragment."""
    text_lower = text.lower()
    kw_tokens = V_extract_keyword_tokens(text)
    keywords = ' '.join(kw_tokens) or 'product'
    return {'keywords': keywords, 'price_range': V_extract_price_range_from_text(text), 'service': V_extract_service_flags_from_text(text_lower)}

def V_regex_parameter_snapshot(query: str) -> dict:
    task_type = V_route_query_task_kind(query)
    product_text = V_BUDGET_VOUCHER_REGEX.split(query)[0].strip()
    if not product_text or len(product_text) < 15:
        product_text = query
    parts = [p.strip() for p in V_MULTI_PRODUCT_SPLIT_REGEX.split(product_text) if p and len(p.strip()) > 10]
    if not parts:
        parts = [query]
    products = [V_regex_parse_single_product_spec(p) for p in parts]
    products = [s for s in products if len(s['keywords'].split()) >= 2] or products
    is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
    return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}

def V_clean_shop_product_keywords(parsed: dict) -> dict:
    for prod in parsed.get('products', []):
        kw = prod.get('keywords')
        if not kw:
            continue
        if isinstance(kw, list):
            kw = ' '.join((str(t) for t in kw))
        prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in V_RANK_STOPWORDS))
    return parsed

def V_parse_llm_parameter_response(result: dict, task_type: str) -> dict | None:
    if not result or not result.get('choices'):
        return None
    content = V_llm_choice_text(result)
    parsed = V_parse_json_from_llm_text(content)
    if parsed is None:
        return None
    if task_type == 'product':
        return V_clean_search_parameters(parsed)
    if task_type == 'shop':
        return V_clean_shop_product_keywords(parsed)
    return parsed

def V_llm_parameter_snapshot(query: str, task_type: str) -> dict:
    sys_prompt = V_PARSE_PROMPT_BY_TASK.get(task_type, V_SYSTEM_PROMPT_PARSE_PRODUCT)
    base_model = V_PARSE_MODEL_BY_TASK.get(task_type, V_OPENROUTER_MODEL_TABLE['VOUCHER_PARSE_MODEL'])
    for model in V_model_fallback_chain(base_model):
        result = V__safe_inference_post({'model': model, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': sys_prompt}, {'role': 'user', 'content': query}]})
        parsed = V_parse_llm_parameter_response(result, task_type)
        if parsed is not None:
            return parsed
        msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
        V_logger.warning('LLM extraction: %s %s, trying next', model, msg)
    V_logger.warning('LLM extraction failed on all models; falling back to regex')
    return V_regex_parameter_snapshot(query)

def V_absorb_search_hits_into_pool(result: dict, unique: list[dict], seen: set[str]) -> None:
    """Absorb find_product result rows into unique/seen, deduplicating by product_id."""
    for prod in (result or {}).get('result') or []:
        if (pid := str(prod.get('product_id', ''))) and pid not in seen:
            seen.add(pid)
            unique.append(prod)

def V_build_seller_hyde_query(spec: dict) -> str | None:
    """Extract seller-vocabulary tokens from the hypothetical_title field of a parsed spec."""
    title = str(spec.get('hypothetical_title') or '').strip()
    if not title:
        return None
    uniq = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', title.lower()) if w not in V_PARSE_STOPWORDS and w not in V_RANK_STOPWORDS and (len(w) > 1) and (not w.isdigit()))))
    return ' '.join(uniq[:10]) if len(uniq) >= 3 else None

def V_attribute_constraint_coverage(product: dict, detail: dict | None, constraints: dict) -> float:
    """Return the fraction of constraint values that appear in product title/attributes/sku_options."""
    if not constraints:
        return 1.0
    haystack: set[str] = set()
    title = str(product.get('title', '')).lower()
    haystack.update(re.findall('\\b\\w+\\b', title))
    if isinstance(detail, dict):
        for _k, vs in (detail.get('attributes') or {}).items():
            for v in vs if isinstance(vs, list) else [vs]:
                haystack.update(re.findall('\\b\\w+\\b', str(v).lower()))
        for _sid, opts in (detail.get('sku_options') or {}).items():
            if isinstance(opts, dict):
                for _k, v in opts.items():
                    haystack.update(re.findall('\\b\\w+\\b', str(v).lower()))
    matched = 0
    for _k, v in constraints.items():
        value_tokens = re.findall('\\b\\w+\\b', str(v).lower())
        if not value_tokens:
            continue
        if all((t in haystack for t in value_tokens)):
            matched += 1
    return matched / max(len(constraints), 1)

def V_product_pipeline_elapsed_seconds() -> float:
    if V_pipeline_start_time <= 0:
        return 0.0
    return time.monotonic() - V_pipeline_start_time

def V_product_probe_within_time_budget() -> bool:
    return V_product_pipeline_elapsed_seconds() < V_PRODUCT_PROBE_ELAPSED_MAX

def V_product_finalise_within_time_budget() -> bool:
    return V_product_pipeline_elapsed_seconds() < V_PRODUCT_FINALISE_ELAPSED_MAX

def V_product_final_judge_over_top_candidates(products: list[dict], query_text: str, *, top_count: int=10, parsed_spec: dict | None=None) -> dict | None:
    """Heuristic-rank slice then LLM elect_best (agent_3 ``final_judge_over_top``)."""
    if not products:
        return None
    spec = parsed_spec or {}
    top = sorted(products, key=lambda p: V_composite_relevance_score(p, query_text, None, spec), reverse=True)[:top_count]
    if not top:
        return None
    pids = [str(p.get('product_id', '') or '') for p in top if p.get('product_id')]
    details = V_load_product_details(pids)
    llm = V_elect_best_product_with_llm(query_text, top, details, only_product_type=bool(spec.get('only_product_type', False)))
    if llm is not None:
        return llm
    return max(top, key=lambda p: V_composite_relevance_score(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))

def V_product_judge_from_pool(query_text: str, pool: list[dict], spec: dict) -> dict | None:
    """Under finalise deadline: LLM judge on top heuristic slice; else pure heuristic."""
    if not pool:
        return None
    if V_product_finalise_within_time_budget():
        return V_product_final_judge_over_top_candidates(pool, query_text, top_count=10, parsed_spec=spec)
    pids = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
    details = V_load_product_details(pids)
    q_for_heur = str(spec.get('keywords') or query_text)
    return max(pool, key=lambda p: V_composite_relevance_score(p, q_for_heur, details.get(str(p.get('product_id', '') or '')), spec))

def V_build_initial_narration_fallback(task_type: str, ctx: 'PipelineCtxMgr', keyword_list: list, price_list: list, service_list: list) -> str:
    base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
    if task_type == 'shop':
        return base + ' Next: same-shop flow runs per-spec catalog retrieval, `score_product_listings_with_llm` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
    if task_type == 'voucher':
        return base + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
    if task_type == 'product':
        return base + ' Next: single-product flow searches, judges, and may broaden before recommending.'
    return base

def V_dispatch_pipeline_task(ctx: 'PipelineCtxMgr', task_type: str, params: dict) -> None:
    """Route by task kind. Voucher branch keeps special same-shop handling; others use a table."""

    def voucher_branch() -> None:
        products_info = params.get('products', [])
        voucher_block = params.get('voucher') or {}
        is_shop_type = str(voucher_block.get('voucher_type', '')).lower() == 'shop'
        is_same_shop = bool(params.get('is_shop_voucher')) or is_shop_type or 'same shop' in ctx.query.lower()
        V_logger.info(f'is_same_shop: {is_same_shop}')
        if is_same_shop and len(products_info) > 1:
            V_pipeline_run_shop_voucher_task(ctx, params)
        else:
            V_pipeline_run_voucher_task(ctx, params)
    _simple_routes = {'shop': V_pipeline_run_shop_task, 'product': V_pipeline_run_single_product}
    if task_type == 'voucher':
        voucher_branch()
        return
    _simple_routes.get(task_type, V_pipeline_run_single_product)(ctx, params)

def V_execute_agent_session_core(ctx: 'PipelineCtxMgr') -> None:
    """Parse query, emit bootstrap step, dispatch to task pipeline (extracted for layout)."""
    task_type = V_route_query_task_kind(ctx.query)
    params = V_llm_parameter_snapshot(ctx.query, task_type)
    V_logger.info('run_pipeline -> params: %s', params)
    products_info = params.get('products', [])
    keyword_list = [e.get('keywords') or e.get('q', '') for e in products_info]
    price_list = [e.get('price_range') for e in products_info]
    service_list = [e.get('service') for e in products_info]
    init_fallback = V_build_initial_narration_fallback(task_type, ctx, keyword_list, price_list, service_list)
    init_ctx: dict = {'keywords': keyword_list, 'price_constraints': price_list, 'service_filters': service_list}
    if products_info and bool(products_info[0].get('only_product_type')):
        init_ctx['only_product_type'] = True
        init_ctx['only_product_type_reason'] = V_ONLY_TYPE_NOTE
    if params.get('voucher'):
        voucher_info = params['voucher']
        init_ctx['budget_constraint'] = {'discount_type': voucher_info.get('discount_type'), 'discount_value': voucher_info.get('discount_value'), 'threshold': voucher_info.get('threshold'), 'cap': voucher_info.get('cap'), 'budget': voucher_info.get('budget')}
    V_pipeline_append_dialogue_step(ctx, V_build_narration_step_text(ctx.query, init_ctx, fallback=init_fallback), [])
    V_dispatch_pipeline_task(ctx, task_type, params)

def V_run_pipeline(ctx: 'PipelineCtxMgr', problem_data: dict) -> list[dict]:
    global V_pipeline_start_time, V_product_detail_cache, V_last_tool_call_timestamp
    V_pipeline_start_time = time.monotonic()
    V_last_tool_call_timestamp = 0.0
    V_product_detail_cache = {}
    V_reset_http_trace()
    ctx.steps = []
    ctx.query = problem_data.get('query', '')
    try:
        V_execute_agent_session_core(ctx)
    except Exception:
        V_logger.error('run_pipeline: unhandled exception', exc_info=True)
        try:
            V_pipeline_finalize_with_recommendation(ctx, [V_SENTINEL_PID], 'failure')
        except Exception:
            ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, len(ctx.steps) + 1))
    if not ctx.steps:
        ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, 1))
    V_attach_trace_to_dialogue_steps(ctx.steps)
    V_logger.info('run_pipeline: completed with %d steps', len(ctx.steps))
    return ctx.steps

def V_pipeline_append_dialogue_step(ctx, think: str, tool_results: list, response: str='') -> None:
    compact = [V_compact_tool_result_for_trace(tc) for tc in tool_results or []]
    ctx.steps.append(create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1))

def V_pipeline_finalize_with_recommendation(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
    fmt_ids = V_join_product_ids_csv(product_ids)
    qprev = str(getattr(ctx, 'query', '') or '')[:240]
    V_logger.info('pipeline_finalize_with_recommendation: recommend_product ids=%s status=%s query_preview=%r', fmt_ids, status, qprev)
    rec = V_execute_registered_tool_call('recommend_product', {'product_ids': fmt_ids})
    term = V_execute_registered_tool_call('terminate', {'status': status})
    if not think:
        reason_part = f'{llm_reason} ' if llm_reason else ''
        fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
        narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
        if llm_reason:
            narrate_ctx['llm_reason'] = llm_reason
        think = V_build_narration_step_text(ctx.query, narrate_ctx, fallback=fb, force=True)
    V_pipeline_append_dialogue_step(ctx, think, [rec, term], 'Done.')

def V_pipeline_weigh_single_product(ctx, leader: dict | None, pool: list, spec: dict | None, n_alts: int=3) -> None:
    if not leader or not pool:
        return
    lead_pid = str(leader.get('product_id', ''))
    lead_heur = V_safe_heuristic_score(leader, ctx.query, spec)
    others = [p for p in pool if str(p.get('product_id', '')) != lead_pid]
    try:
        others = sorted(others, key=lambda p: V_composite_relevance_score(p, ctx.query, parsed_spec=spec), reverse=True)
    except Exception:
        pass
    alts = [{'product_id': str(a.get('product_id', '')), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': V_safe_heuristic_score(a, ctx.query, spec)} for a in others[:n_alts]]
    step_data = {'weighing': {'leader': {'product_id': lead_pid, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', ''), 'relevance_score': leader.get('_llm_relevance_score', 0)}, 'alternatives': alts}, 'query_constraints': {'keywords': (spec or {}).get('keywords'), 'price_range': (spec or {}).get('price_range'), 'service': (spec or {}).get('service')}}
    alts_fmt = ', '.join((f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}" for a in alts)) or 'none'
    top_alt = alts[0] if alts else None
    prefer = ''
    if top_alt:
        prefer = f" I prefer pid={lead_pid} (price={leader.get('price')}, score={lead_heur}) OVER pid={top_alt['product_id']} (price={top_alt['price']}, score={top_alt['heuristic_score']}) because the leader has higher heuristic score and tighter alignment with the parsed query."
    fb = f"I am weighing the top candidates. The current leader is product_id={lead_pid}, price={leader.get('price')}, heuristic_score={lead_heur}. LLM reason: {leader.get('_llm_reason', '')}. Alternatives considered: {alts_fmt}.{prefer}"
    V_pipeline_append_dialogue_step(ctx, V_build_narration_step_text(ctx.query, step_data, fallback=fb), [])

def V_pipeline_weigh_multi_product(ctx, leaders: list, pools: list, specs: list, n_alts: int=2) -> None:
    per_spec = []
    for i, (leader, pool, spec) in enumerate(zip(leaders, pools, specs)):
        if leader is None:
            continue
        lead_pid = str(leader.get('product_id', ''))
        lead_heur = V_safe_heuristic_score(leader, ctx.query, spec)
        others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid]
        try:
            others = sorted(others, key=lambda p: V_composite_relevance_score(p, ctx.query, parsed_spec=spec), reverse=True)
        except Exception:
            pass
        alt_entries = [{'product_id': str(a.get('product_id', '')), 'price': a.get('price'), 'heuristic_score': V_safe_heuristic_score(a, ctx.query, spec)} for a in others[:n_alts]]
        per_spec.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': alt_entries})
    if not per_spec:
        return
    step_data = {'weighing': {'per_spec': per_spec}}
    fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
    for e in per_spec:
        alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
        prefer = ''
        if e['alternatives']:
            top = e['alternatives'][0]
            prefer = f" I prefer pid={e['leader']['product_id']} (price={e['leader']['price']}, score={e['leader']['heuristic_score']}) OVER pid={top['product_id']} (price={top['price']}, score={top['heuristic_score']}) because the leader scores higher and matches the spec keywords more closely."
        fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}")
    V_pipeline_append_dialogue_step(ctx, V_build_narration_step_text(ctx.query, step_data, fallback=' '.join(fb_parts)), [])

def V_pipeline_resolve_two_spec_shop(ctx, specs: list[V_SpecEntry], spec_scored: list[list[tuple[V_ListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> V_ShopResolutionResult | None:
    """Two-spec, no full-coverage shop: bidirectional top shops + item judge (no merged-anchor rank)."""
    return V_pipeline_bidirectional_two_spec_resolve(ctx, specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)

def V_pipeline_bidirectional_two_spec_resolve(ctx, specs: list[V_SpecEntry], spec_scored: list[list[tuple[V_ListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> V_ShopResolutionResult | None:
    """Per spec: dedupe-by-shop scoring rows, top shops ? cross-spec pool (page 1, =50) ? judge ? in-shop judge.

    Direction A/B symmetric; winner by max sum of two item-judge scores. Optional ``voucher_budget``
    narrows the second-leg pool and requires pair total in-band.
    """
    if len(specs) != 2:
        return None
    if len(spec_scored) < 2:
        spec_scored = list(spec_scored) + [[] for _ in range(2 - len(spec_scored))]
    elif len(spec_scored) > 2:
        spec_scored = list(spec_scored[:2])
    spec_scored = [V_deduplicate_spec_pairs_by_shop(spec_scored[0]), V_deduplicate_spec_pairs_by_shop(spec_scored[1])]
    V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, spec_scored: {spec_scored} \n')
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in spec_scored[i]} for i in range(2)]
    V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, score_maps: {score_maps} \n')

    def eval_direction(anchor_idx: int) -> dict[str, Any] | None:
        other_idx = 1 - anchor_idx
        V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, anchor_idx: {anchor_idx} \n')
        V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, other_idx: {other_idx} \n')
        anchor_spec = specs[anchor_idx]
        V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, anchor_spec: {anchor_spec} \n')
        other_spec = specs[other_idx]
        V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, other_spec: {other_spec} \n')
        pairs_a = spec_scored[anchor_idx]
        V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, pairs_a: {pairs_a} \n')
        ranked_upto6 = V_ranked_shop_ids_from_scored_pairs(pairs_a, 6)
        V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, ranked_upto6: {ranked_upto6} \n')
        if voucher_budget is not None:
            shop_attempts: list[list[str]] = [ranked_upto6[:V_TWO_SPEC_TOP_SHOPS]]
            if len(ranked_upto6) >= 6:
                shop_attempts.append(ranked_upto6[:6])
        else:
            sid_list = V_two_spec_top_shop_ids(pairs_a, V_TWO_SPEC_TOP_SHOPS)
            V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, sid_list: {sid_list} \n')
            if not sid_list:
                return None
            shop_attempts = [sid_list]
        V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, shop_attempts: {shop_attempts} \n')
        for shop_ids in shop_attempts:
            if not shop_ids:
                continue
            pool_other = V_gather_cross_spec_pool_in_shops(other_spec, shop_ids, V_TWO_SPEC_BIDIR_POOL_CAP)
            V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, pool_other: {pool_other} \n')
            if not pool_other:
                continue
            oq = V_spec_llm_query_text(other_spec, ctx.query)
            V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, oq: {oq} \n')
            opids = [str(p.get('product_id', '')) for p in pool_other if p.get('product_id')]
            V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, opids: {opids} \n')
            details_o = V_load_product_details(opids)
            V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, details_o: {details_o} \n')
            mc_o = min(V_TWO_SPEC_BIDIR_POOL_CAP, len(pool_other))
            pick_other = V_elect_best_product_with_llm(oq, pool_other, details_o, only_product_type=bool(other_spec.get('only_product_type', False)), max_candidates=mc_o)
            V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, pick_other: {pick_other} \n')
            sm_other = score_maps[other_idx]
            V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, sm_other: {sm_other} \n')
            if pick_other is None:
                pick_other = dict(max(pool_other, key=lambda pr: sm_other.get(str(pr.get('product_id') or '').strip(), 0.0)))
                opid = str(pick_other.get('product_id') or '').strip()
                pick_other['_llm_relevance_score'] = float(sm_other.get(opid, 0.0))
            shop_win = str(pick_other.get('shop_id') or '').strip()
            if not shop_win:
                continue
            if voucher_budget is not None:
                V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, voucher_budget is not None: {voucher_budget} \n')
                _, v_allow = voucher_budget
                ap_first = V_numeric_product_price(pick_other)
                if ap_first is None:
                    V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, ap_first is None: {ap_first} \n')
                    continue
                cap_hi = v_allow - ap_first
                iw = V_intersect_spec_price_with_budget(anchor_spec, cap_hi)
                if iw is None:
                    continue
                lo, hi = iw
                V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, lo: {lo} \n')
                V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, hi: {hi} \n')
                price_str = V_format_price_range_for_api(lo, hi)
                V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, price_str: {price_str} \n')
                pool_anchor = V_search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=V_TWO_SPEC_BIDIR_POOL_CAP, price_override=price_str)
                V_logger.info(f"In pipeline_bidirectional_two_spec_resolve, eval_direction, pool_anchor: {[row.get('product_id') for row in pool_anchor]} \n")
                if not pool_anchor:
                    pool_anchor = V_search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=V_TWO_SPEC_BIDIR_POOL_CAP, omit_service_from_api=True, price_override=price_str)
                    V_logger.info(f"In pipeline_bidirectional_two_spec_resolve, eval_direction, pool_anchor: {[row.get('product_id') for row in pool_anchor]} \n")
            else:
                pool_anchor = V_search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=V_TWO_SPEC_BIDIR_POOL_CAP)
                V_logger.info(f"In pipeline_bidirectional_two_spec_resolve, eval_direction, pool_anchor: {[row.get('product_id') for row in pool_anchor]} \n")
                if not pool_anchor:
                    pool_anchor = V_search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=V_TWO_SPEC_BIDIR_POOL_CAP, omit_service_from_api=True)
                    V_logger.info(f"In pipeline_bidirectional_two_spec_resolve, eval_direction, pool_anchor: {[row.get('product_id') for row in pool_anchor]} \n")
            if not pool_anchor:
                continue
            aq = V_spec_llm_query_text(anchor_spec, ctx.query)
            V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, aq: {aq} \n')
            apids = [str(p.get('product_id', '')) for p in pool_anchor if p.get('product_id')]
            V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, apids: {apids} \n')
            details_a = V_load_product_details(apids)
            V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, details_a: {details_a} \n')
            mc_a = min(V_TWO_SPEC_BIDIR_POOL_CAP, len(pool_anchor))
            pick_anchor = V_elect_best_product_with_llm(aq, pool_anchor, details_a, only_product_type=bool(anchor_spec.get('only_product_type', False)), max_candidates=mc_a)
            V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, pick_anchor: {pick_anchor} \n')
            sm_anchor = score_maps[anchor_idx]
            V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, sm_anchor: {sm_anchor} \n')
            if pick_anchor is None:
                V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, pick_anchor is None: {pick_anchor} \n')
                pick_anchor = dict(max(pool_anchor, key=lambda pr: sm_anchor.get(str(pr.get('product_id') or '').strip(), 0.0)))
                V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, pick_anchor: {pick_anchor} \n')
                apid = str(pick_anchor.get('product_id') or '').strip()
                pick_anchor['_llm_relevance_score'] = float(sm_anchor.get(apid, 0.0))
            if anchor_idx == 0:
                p0, p1 = (pick_anchor, pick_other)
            else:
                p0, p1 = (pick_other, pick_anchor)
            V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, p0: {p0} \n')
            V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, p1: {p1} \n')
            if voucher_budget is not None:
                V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, voucher_budget is not None: {voucher_budget} \n')
                v_thr, v_allow = voucher_budget
                pr0 = V_numeric_product_price(p0)
                pr1 = V_numeric_product_price(p1)
                V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, pr0: {pr0} \n')
                V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, pr1: {pr1} \n')
                if pr0 is None or pr1 is None:
                    continue
                V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, v_thr: {v_thr} \n')
                V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, v_allow: {v_allow} \n')
                if not v_thr - 1e-06 <= pr0 + pr1 <= v_allow + 1e-06:
                    continue
            s0 = float(p0.get('_llm_relevance_score', 0) or 0)
            s1 = float(p1.get('_llm_relevance_score', 0) or 0)
            V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, s0: {s0} \n')
            V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, s1: {s1} \n')
            shop_id = str(p0.get('shop_id') or shop_win or p1.get('shop_id') or '').strip()
            V_logger.info(f'In pipeline_bidirectional_two_spec_resolve, eval_direction, shop_id: {shop_id} \n')
            return {'anchor_idx': anchor_idx, 'p0': p0, 'p1': p1, 'sum_scores': s0 + s1, 'shop_id': shop_id, 'pool_cross_n': len(pool_other), 'pool_anchor_n': len(pool_anchor)}
        return None
    scored_dirs = [i for i in range(2) if spec_scored[i]]
    if not scored_dirs:
        return None
    dir_results: list[dict[str, Any] | None] = [None, None]
    for anchor_idx in scored_dirs:
        dir_results[anchor_idx] = eval_direction(anchor_idx)
    candidates_dir = [d for d in dir_results if d is not None]
    if not candidates_dir:
        return None
    best = min(candidates_dir, key=lambda d: (-float(d['sum_scores']), int(d['anchor_idx'])))
    p0 = dict(best['p0'])
    p1 = dict(best['p1'])
    pid0 = str(p0.get('product_id', '')).strip()
    pid1 = str(p1.get('product_id', '')).strip()
    if not pid0 or not pid1:
        return None
    resolved_pids = [pid0, pid1]
    shop_pick = str(best.get('shop_id') or p0.get('shop_id') or p1.get('shop_id') or '').strip()
    total_sc = float(best['sum_scores'])
    V_logger.info('_shop_two_spec_bidir: picked anchor_spec=%s sum=%.2f shop=%s pids=%s', best['anchor_idx'], total_sc, shop_pick, resolved_pids)
    enriched = V_enrich_product_listings([{'product_id': pid} for pid in resolved_pids])
    leaders = [dict(info) for info in enriched]
    pools: list[list] = [[], []]
    V_pipeline_weigh_multi_product(ctx, leaders, pools, specs)
    cc = None
    if len(specs) == len(enriched):
        cc = [V_verify_chosen_product_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]

    def summ_dir(d: dict[str, Any] | None) -> dict[str, Any] | None:
        if d is None:
            return None
        p0a, p1a = (d['p0'], d['p1'])
        return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [str(p0a.get('product_id') or '').strip(), str(p1a.get('product_id') or '').strip()], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}
    ctx_bidir: dict[str, Any] = {'shop_id': shop_pick, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {V_TWO_SPEC_TOP_SHOPS} shops, cross pool ={V_TWO_SPEC_BIDIR_POOL_CAP}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={total_sc:.2f}.", 'two_spec_bidir': {'direction_0': summ_dir(dir_results[0]), 'direction_1': summ_dir(dir_results[1]), 'selected_anchor_spec': best['anchor_idx'], 'sum_scores': round(total_sc, 2)}, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
    if cc is not None:
        ctx_bidir['constraint_checks'] = cc
    if voucher_budget is not None:
        ctx_bidir['voucher_budget'] = list(voucher_budget)
    think_bidir = V_build_narration_step_text(ctx.query, ctx_bidir, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline ? for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at {V_TWO_SPEC_BIDIR_POOL_CAP}), then `elect_best_product_with_llm` scores both legs. Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). Resolved shop_id={shop_pick}, product_ids={resolved_pids}.")
    V_pipeline_append_dialogue_step(ctx, think_bidir, [])
    return V_ShopResolutionResult(shop_id=str(shop_pick), product_ids=list(resolved_pids), think=think_bidir, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

def V_pipeline_resolve_three_spec_shop(ctx, specs: list[V_SpecEntry], spec_scored: list[list[tuple[V_ListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> V_ShopResolutionResult | None:
    """Top 3 shops/spec (after dedupe-by-shop, score =6); pools =60; item judge per spec; pair tie-break.

    With ``voucher_budget``, same-shop triple must satisfy threshold=sum=ceiling; otherwise pair-fill uses
    intersect(third spec ``price_range``, (0, allowed_total - pair_sum)) for the in-shop third-leg search,
    trying pairs in descending (pair relevance) order until one succeeds.
    """
    if len(specs) != 3:
        return None
    if len(spec_scored) < 3:
        spec_scored = list(spec_scored) + [[] for _ in range(3 - len(spec_scored))]
    elif len(spec_scored) > 3:
        spec_scored = list(spec_scored[:3])
    deduped = [V_deduplicate_spec_pairs_by_shop(spec_scored[i]) for i in range(3)]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in deduped[i]} for i in range(3)]
    ranked = [V_ranked_shop_ids_from_scored_pairs(deduped[i], 12) for i in range(3)]
    V_logger.info(f'In pipeline_resolve_three_spec_shop, ranked: {ranked} \n')
    scored_idxs = [i for i in range(3) if ranked[i]]
    V_logger.info(f'In pipeline_resolve_three_spec_shop, scored_idxs: {scored_idxs} \n')
    if not scored_idxs:
        return None
    if len(scored_idxs) == 1:
        seed = list(ranked[scored_idxs[0]])
        V_logger.info(f'In pipeline_resolve_three_spec_shop, seed: {seed} \n')
        for i in range(3):
            if not ranked[i]:
                ranked[i] = list(seed)
                V_logger.info(f'In pipeline_resolve_three_spec_shop, ranked[i]: {ranked[i]} \n')
    elif len(scored_idxs) == 2:
        a, b = (scored_idxs[0], scored_idxs[1])
        union_ab: list[str] = []
        for sid in ranked[a] + ranked[b]:
            if sid not in union_ab:
                union_ab.append(sid)
        V_logger.info(f'In pipeline_resolve_three_spec_shop, union_ab: {union_ab} \n')
        for i in range(3):
            if not ranked[i]:
                ranked[i] = list(union_ab)
    if any((not r for r in ranked)):
        return None
    V_logger.info(f'In pipeline_resolve_three_spec_shop, ranked: {ranked} \n')
    active: list[list[str]] = [[], [], []]
    ptr = [0, 0, 0]

    def union_shop_ids_for_target(act: list[list[str]], t: int) -> list[str]:
        others = [i for i in range(3) if i != t]
        o1, o2 = (others[0], others[1])
        out: list[str] = []
        for sid in act[o1] + act[o2]:
            if sid not in out:
                out.append(sid)
        return out

    def filtered_union(act: list[list[str]], t: int) -> list[str]:
        others = [i for i in range(3) if i != t]
        o1, o2 = (others[0], others[1])
        raw = union_shop_ids_for_target(act, t)
        return [sid for sid in raw if V_spec_has_product_in_shop(specs[o1], sid) and V_spec_has_product_in_shop(specs[o2], sid)]
    min_targets = [min(V_THREE_SPEC_TOP_SHOPS, len(ranked[i])) for i in range(3)]
    if any((t <= 0 for t in min_targets)):
        return None

    def fill_minimum() -> bool:
        for sidx in range(3):
            while len(active[sidx]) < min_targets[sidx] and ptr[sidx] < len(ranked[sidx]):
                sid = ranked[sidx][ptr[sidx]]
                ptr[sidx] += 1
                if sid in active[sidx]:
                    continue
                if V_spec_has_product_in_shop(specs[sidx], sid):
                    active[sidx].append(sid)
        return all((len(active[s]) >= min_targets[s] for s in range(3)))
    if not fill_minimum():
        return None
    V_logger.info(f'Running _grow to fill minimum')
    for _grow in range(48):
        all_ok = True
        for t in range(3):
            if not filtered_union(active, t):
                all_ok = False
                break
        if all_ok:
            break
        grew = False
        for ox in range(3):
            while ptr[ox] < len(ranked[ox]) and len(active[ox]) < 8:
                sid = ranked[ox][ptr[ox]]
                ptr[ox] += 1
                if sid in active[ox]:
                    continue
                if V_spec_has_product_in_shop(specs[ox], sid):
                    active[ox].append(sid)
                    grew = True
                    break
            if grew:
                break
        if not grew:
            return None
    V_logger.info(f'Finished _grow to fill minimum')
    picks: list[V_ListingRow | None] = [None, None, None]
    rels = [0.0, 0.0, 0.0]
    V_logger.info(f'==== Running LLM picks for each spec')
    for t in range(3):
        shops_t = filtered_union(active, t)
        V_logger.info(f'In pipeline_resolve_three_spec_shop, shops_t: {shops_t} \n')
        if not shops_t:
            return None
        pool = V_gather_cross_shop_pool_capped(specs[t], shops_t, total_cap=V_THREE_SPEC_POOL_CAP, per_shop=V_THREE_SPEC_PER_SHOP_LIMIT)
        if not pool:
            return None
        sq = V_spec_llm_query_text(specs[t], ctx.query)
        V_logger.info(f'In pipeline_resolve_three_spec_shop, sq: {sq} \n')
        pids = [str(p.get('product_id', '')) for p in pool if p.get('product_id')]
        V_logger.info(f'In pipeline_resolve_three_spec_shop, pids: {pids} \n')
        details = V_load_product_details(pids)
        mc = min(V_THREE_SPEC_POOL_CAP, len(pool))
        V_logger.info(f'Running elect_best_product_with_llm')
        pick = V_elect_best_product_with_llm(sq, pool, details, only_product_type=bool(specs[t].get('only_product_type', False)), max_candidates=mc)
        sm = score_maps[t]
        V_logger.info(f'In pipeline_resolve_three_spec_shop, LLM pick: {pick} \n')
        V_logger.info(f'In pipeline_resolve_three_spec_shop, sm: {sm} \n')
        if pick is None:
            V_logger.info(f'Pick is None from LLM')
            pick = dict(max(pool, key=lambda pr: sm.get(str(pr.get('product_id') or '').strip(), 0.0)))
            pid = str(pick.get('product_id') or '').strip()
            pick['_llm_relevance_score'] = float(sm.get(pid, 0.0))
            V_logger.info(f'In pipeline_resolve_three_spec_shop, LLM fallback pick: {pick} \n')
        picks[t] = pick
        rels[t] = float(pick.get('_llm_relevance_score', 0) or 0)
    V_logger.info(f'==== Finished LLM picks for each spec')
    if picks[0] is None or picks[1] is None or picks[2] is None:
        return None
    V_logger.info(f'In pipeline_resolve_three_spec_shop, picks: {picks} \n')
    shops_pick = [str(picks[i].get('shop_id') or '').strip() for i in range(3)]
    V_logger.info(f'In pipeline_resolve_three_spec_shop, shops_pick: {shops_pick} \n')

    def finalize_shop_pick(p_out: list[V_ListingRow], shop_id: str, note: str, fb: str) -> V_ShopResolutionResult | None:
        V_logger.info(f'Running finalize_shop_pick')
        rp = [str(p_out[i].get('product_id') or '').strip() for i in range(3)]
        V_logger.info(f'In pipeline_resolve_three_spec_shop, rp: {rp} \n')
        if not all(rp):
            return None
        enriched = V_enrich_product_listings([{'product_id': pid} for pid in rp])
        leaders = [dict(info) for info in enriched]
        V_logger.info(f'In pipeline_resolve_three_spec_shop, leaders: {leaders} \n')
        pools: list[list] = [[], [], []]
        V_pipeline_weigh_multi_product(ctx, leaders, pools, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [V_verify_chosen_product_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
        step_data: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if voucher_budget is not None:
            step_data['voucher_budget'] = list(voucher_budget)
        if cc is not None:
            step_data['constraint_checks'] = cc
        think = V_build_narration_step_text(ctx.query, step_data, fallback=fb)
        V_pipeline_append_dialogue_step(ctx, think, [])
        return V_ShopResolutionResult(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
        note = f'Three-spec: top {V_THREE_SPEC_TOP_SHOPS} shops/spec, pools={V_THREE_SPEC_POOL_CAP}, item judge agrees on shop_id={shops_pick[0]}.'
        if voucher_budget is not None:
            note += ' Same-shop triple; voucher total/threshold not enforced.'
        fb = f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `elect_best_product_with_llm` choices landed in the same shop_id={shops_pick[0]}. Product_ids={[str(picks[i].get('product_id')) for i in range(3)]}."
        return finalize_shop_pick([picks[0], picks[1], picks[2]], shops_pick[0], note, fb)
    pair_candidates: list[tuple[int, int, float, float, int]] = []
    for i in range(3):
        for j in range(i + 1, 3):
            si, sj = (shops_pick[i], shops_pick[j])
            if si and si == sj:
                pair_candidates.append((i, j, rels[i] + rels[j], max(rels[i], rels[j]), V_order_rank_sum_for_two_specs(specs, i, j)))

    def pick_fill_third(pair_a: int, pair_b: int, pa: V_ListingRow, pb: V_ListingRow) -> V_ShopResolutionResult | None:
        k = 3 - pair_a - pair_b
        sid_win = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
        if not sid_win:
            return None
        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = V_numeric_product_price(pa)
            pr_b = V_numeric_product_price(pb)
            if pr_a is None or pr_b is None:
                return None
            remaining = v_allow - (pr_a + pr_b)
            if remaining < 0:
                return None
            iw = V_intersect_spec_price_with_budget(specs[k], remaining)
            if iw is None:
                return None
            lo, hi = iw
            price_str = V_format_price_range_for_api(lo, hi)
            pool_k = V_search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=V_THREE_SPEC_PER_SHOP_LIMIT, price_override=price_str)
            if not pool_k:
                pool_k = V_search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=V_THREE_SPEC_PER_SHOP_LIMIT, omit_service_from_api=True, price_override=price_str)
            if not pool_k:
                return None
        else:
            pool_k = V_gather_cross_shop_pool_capped(specs[k], [sid_win], total_cap=V_THREE_SPEC_PER_SHOP_LIMIT, per_shop=V_THREE_SPEC_PER_SHOP_LIMIT)
            if not pool_k:
                raw_o = V_search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=V_THREE_SPEC_PER_SHOP_LIMIT, omit_service_from_api=True)
                pool_k = list(raw_o or [])
            if not pool_k:
                return None
        sqk = V_spec_llm_query_text(specs[k], ctx.query)
        pk_ids = [str(p.get('product_id', '')) for p in pool_k if p.get('product_id')]
        detk = V_load_product_details(pk_ids)
        pk = V_elect_best_product_with_llm(sqk, pool_k, detk, only_product_type=bool(specs[k].get('only_product_type', False)), max_candidates=min(V_THREE_SPEC_PER_SHOP_LIMIT, len(pool_k)))
        smk = score_maps[k]
        if pk is None:
            pk = dict(max(pool_k, key=lambda pr: smk.get(str(pr.get('product_id') or '').strip(), 0.0)))
            pk['_llm_relevance_score'] = float(smk.get(str(pk.get('product_id') or '').strip(), 0.0))
        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = V_numeric_product_price(pa)
            pr_b = V_numeric_product_price(pb)
            pr_k = V_numeric_product_price(pk)
            if pr_a is None or pr_b is None or pr_k is None:
                return None
            tot = pr_a + pr_b + pr_k
            if not v_thr - 1e-06 <= tot <= v_allow + 1e-06:
                return None
        out = [None, None, None]
        out[pair_a] = pa
        out[pair_b] = pb
        out[k] = pk
        note = f'Three-spec: pair spec[{pair_a}]&spec[{pair_b}] share shop {sid_win}; filled spec[{k}] in-shop; tie-break sum/max/order_rank_sum.'
        fb = f"Three-spec: two specs share one shop; I searched the third spec inside that shop (with voucher price bounds when applicable). shop_id={sid_win}, product_ids={[str(out[x].get('product_id')) for x in range(3)]}."
        return finalize_shop_pick([out[0], out[1], out[2]], sid_win, note, fb)
    if pair_candidates:
        sorted_pairs = sorted(pair_candidates, key=lambda t: (t[2], t[3], t[4]), reverse=True)
        for bi, bj, _, _, _ in sorted_pairs:
            res = pick_fill_third(bi, bj, picks[bi], picks[bj])
            if res is not None:
                return res
    cand_pairs = [(0, 1), (0, 2), (1, 2)]
    sorted_ij = sorted(cand_pairs, key=lambda ij: (rels[ij[0]] + rels[ij[1]], max(rels[ij[0]], rels[ij[1]]), V_order_rank_sum_for_two_specs(specs, ij[0], ij[1])), reverse=True)
    for bi, bj in sorted_ij:
        res = pick_fill_third(bi, bj, picks[bi], picks[bj])
        if res is not None:
            return res
        return None

def V_pipeline_emit_voucher_result(ctx, products: list[dict], n_specs: int, *, threshold: float, allowed_total: float, voucher: dict, pools: list[dict | None], search_calls: list, probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None=None, marginal_done_extra: dict | None=None) -> None:
    voucher_pid_lists: list[list[str]] = [V_product_id_list_from_rows(pool['raw']) for pool in pools if pool and pool.get('raw')]
    voucher_union = V_merge_product_id_lists(voucher_pid_lists)
    union_inputs: list[list[str]] = [probe_product_ids, voucher_union]
    if extra_candidate_id_lists:
        union_inputs.extend(extra_candidate_id_lists)
    all_voucher_candidates = V_merge_product_id_lists(union_inputs)
    empty_specs = [i for i in range(n_specs) if pools[i] is None or not pools[i].get('raw')]
    if empty_specs:
        fail_think = V_build_narration_step_text(ctx.query, {'empty_specs': empty_specs, 'empty_spec_keywords': [products[i].get('keywords', '') for i in empty_specs], 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No search hits in marginal price band n spec price_range for at least one spec.'}, fallback=f'I could not find any listing for spec(s) {empty_specs} inside the computed marginal price bands (intersection of probe min/max with parsed ranges, threshold={threshold:.2f}, allowed_total={allowed_total:.2f}). Probe/search union IDs: {all_voucher_candidates}.')
        V_pipeline_append_dialogue_step(ctx, fail_think, search_calls)
        end_fail = V_build_narration_step_text(ctx.query, {'recommended_product_ids': V_SENTINEL_PID, 'status': 'failure', 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No marginal-band candidates for at least one spec.'}, fallback=f'Marginal-band voucher search produced no usable pool for every spec ? cannot seed `initialize_voucher_picks`. Union probe/marginal candidate IDs: {all_voucher_candidates}.', force=True)
        V_pipeline_finalize_with_recommendation(ctx, [V_SENTINEL_PID], 'failure', think=end_fail)
        return
    picks_list = V_initialize_voucher_picks(pools)
    if picks_list is None:
        fail_think = V_build_narration_step_text(ctx.query, {'all_candidate_product_ids': all_voucher_candidates, 'note': 'Could not form initial picks.'}, fallback=f'Pools existed but `initialize_voucher_picks` could not take one high-scoring row per spec (missing raw pool or threshold-filtered set). Union IDs: {all_voucher_candidates}.')
        V_pipeline_append_dialogue_step(ctx, fail_think, search_calls)
        V_pipeline_finalize_with_recommendation(ctx, [V_SENTINEL_PID], 'failure', think=f'Could not form initial per-spec picks. Union candidate IDs: {all_voucher_candidates}.')
        return

    def cart_total(prs: list[dict]) -> float:
        return sum((float(x.get('price', 0) or 0.0) for x in prs))
    chosen_total = cart_total(picks_list)
    swap_notes = 0
    for _ in range(V_BUDGET_SWAP_LIMIT):
        if chosen_total <= allowed_total + 1e-06:
            break
        swap = V_swap_to_cheaper_alternative(products, pools, picks_list, V_VOUCHER_SCORE_FLOOR, V_MIN_SWAP_DELTA)
        if swap is None:
            break
        sidx, new_p, new_s = swap
        new_p = dict(new_p)
        new_p['_llm_relevance_score'] = float(new_s)
        old_price = float(picks_list[sidx].get('price', 0) or 0.0)
        new_price = float(new_p.get('price', 0) or 0.0)
        picks_list[sidx] = new_p
        chosen_total += new_price - old_price
        swap_notes += 1
    chosen_prices = [float(p.get('price', 0) or 0.0) for p in picks_list]
    chosen_total_score = sum((float(p.get('_llm_relevance_score', 0) or 0.0) for p in picks_list))
    within_window = bool(threshold <= chosen_total <= allowed_total)
    used_budget_repair = swap_notes > 0
    final_pids = [str(p.get('product_id', '')) for p in picks_list]
    enriched = V_enrich_product_listings([{'product_id': str(p.get('product_id', '')), 'title': p.get('title', ''), 'price': p.get('price')} for p in picks_list])
    marginal_bands_ctx = [pools[i].get('band') if pools[i] else None for i in range(n_specs)]
    done_ctx: dict = {'selected_products': enriched, 'marginal_bands': marginal_bands_ctx, 'llm_score_floor': V_VOUCHER_SCORE_FLOOR, 'swap_price_delta': V_MIN_SWAP_DELTA, 'budget_repair_swaps': swap_notes, 'per_product_prices': [round(p, 2) for p in chosen_prices], 'total_before_discount': round(chosen_total, 2), 'total_llm_score': round(chosen_total_score, 2), 'within_voucher_window': within_window, 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'budget_constraint': voucher, 'used_budget_repair': used_budget_repair, 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates}
    if marginal_done_extra:
        done_ctx.update(marginal_done_extra)
    done_think = V_build_narration_step_text(ctx.query, done_ctx, fallback=f'Multi-spec voucher (marginal bands): `build_marginal_margin_pools` fetched in-band listings per spec (pages 1?2 inside each computed floor/ceiling), scored with `score_product_listings_with_llm` and kept rows = {V_VOUCHER_SCORE_FLOOR}. Seed = best survivor per spec; then up to {V_BUDGET_SWAP_LIMIT} `swap_to_cheaper_alternative` moves that shave = {V_MIN_SWAP_DELTA} per swap while staying = the score floor. Final pre-discount total={chosen_total:.2f} vs window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Product_ids={final_pids}. (probe+marginal union?{all_voucher_candidates}.)')
    V_pipeline_append_dialogue_step(ctx, done_think, [])
    if not within_window:
        end_soft = V_build_narration_step_text(ctx.query, {'recommended_product_ids': ','.join(final_pids), 'status': 'failure', 'total_before_discount': round(chosen_total, 2), 'within_voucher_window': False, 'note': 'Cart total outside [threshold, allowed_total] after marginal search and swaps.', 'all_candidate_product_ids': all_voucher_candidates}, fallback=f'After marginal retrieval and price-down swaps, cart total={chosen_total:.2f} still violates voucher window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Returning failure with last cart IDs: {final_pids}.', force=True)
        V_pipeline_finalize_with_recommendation(ctx, final_pids, 'failure', think=end_soft)
        return
    V_pipeline_finalize_with_recommendation(ctx, final_pids, 'success', think=done_think)

def V_product_verification_probe_search(ctx, spec: dict, api_p: dict, best: dict, jscore: float, unique: list[dict], seen: set[str]) -> None:
    """Fast-accept sanity probe.

    Runs one extra find_product with an adapted query to test whether the
    fast-accepted pick holds up against alternatives the original query missed.
    Priority: (1) seller-vocab HyDE query, (2) drop service filter,
    (3) shorten keywords, (4) advance to page 2.
    """
    hyde_q = V_build_seller_hyde_query(spec)
    if hyde_q and hyde_q != (api_p.get('q') or '').lower():
        verify_params: dict = {'q': hyde_q, 'page': 1}
        if api_p.get('price'):
            verify_params['price'] = api_p['price']
        adapt_note = f"reframed using seller-vocabulary phrasing ('{hyde_q}') to test whether alternative listing styles surface a stronger candidate the user-vocab query missed"
    elif api_p.get('service'):
        verify_params = {k: v for k, v in api_p.items() if k != 'service'}
        verify_params['page'] = 1
        adapt_note = f"dropped the service filter ('{api_p.get('service')}') to test breadth"
    else:
        q_words = (api_p.get('q') or '').replace(' only', '').split()
        if len(q_words) > 2:
            verify_params = {'q': ' '.join(q_words[:2]), 'page': 1}
            if api_p.get('price'):
                verify_params['price'] = api_p['price']
            adapt_note = f"trimmed keywords from '{api_p.get('q', '')}' to '{verify_params['q']}' for a broader semantic match"
        else:
            verify_params = {**api_p, 'page': 2}
            adapt_note = 'advanced to page 2 of the same query (single-token query ? no broader trim available)'
    rv = V_execute_registered_tool_call('find_product', verify_params)
    V_absorb_search_hits_into_pool(rv, unique, seen)
    adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (rv or {}).get('result', [])[:3]]
    new_count = len((rv or {}).get('result', []))
    think_v = V_build_narration_step_text(ctx.query, {'search_query': verify_params.get('q', ''), 'adaptation': adapt_note, 'phase1_judge_score': jscore, 'phase1_pick': {'product_id': str(best.get('product_id', '') or ''), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(unique)}, fallback=f"Fast-accept pick (pid {best.get('product_id', '')}, score {jscore:.1f}). Verification probe: {adapt_note}. Returned {new_count} candidates; top: {adapted_top}. Pool now {len(unique)}.")
    V_pipeline_append_dialogue_step(ctx, think_v, [rv])
    V_logger.info('product_verification_probe_search: adapt=%r new_count=%d pool=%d', adapt_note, new_count, len(unique))

def V_product_apply_attribute_coverage_gate(spec: dict, best: dict | None, scored_candidates: list[tuple[dict, float]] | None) -> dict | None:
    """Swap winner when attribute coverage is poor and a better-covered challenger exists.

    Only fires when:
      * =2 structured constraints are present,
      * the current best has judge score < 8 AND attribute coverage < 0.3,
      * a challenger exists with coverage = 0.3 higher and batch score = 6.
    """
    constraints = spec.get('constraints') or {}
    if not (best and isinstance(constraints, dict) and (len(constraints) >= 2) and scored_candidates):
        return best
    best_pid = str(best.get('product_id', '') or '')
    best_cov = V_attribute_constraint_coverage(best, V_product_detail_cache.get(best_pid), constraints)
    judge_now = float(best.get('_llm_relevance_score') or 0.0)
    if judge_now < 8.0 and best_cov < 0.3:
        challenger: tuple[dict, float, float] | None = None
        for cand, sc in scored_candidates[:10]:
            cand_pid = str(cand.get('product_id', '') or '')
            if cand_pid == best_pid or sc < 6.0:
                continue
            cov = V_attribute_constraint_coverage(cand, V_product_detail_cache.get(cand_pid), constraints)
            if cov - best_cov < 0.3:
                continue
            if challenger is None or cov > challenger[1] or (cov == challenger[1] and sc > challenger[2]):
                challenger = (cand, cov, sc)
        if challenger is not None:
            V_logger.info('_coverage_gate: swapping pid=%s (cov=%.2f jscore=%.1f) -> pid=%s (cov=%.2f sc=%.1f)', best_pid, best_cov, judge_now, str(challenger[0].get('product_id', '') or ''), challenger[1], challenger[2])
            return challenger[0]
    return best

def V_pipeline_run_single_product(ctx, params: dict) -> None:
    """Single-product path (delegates to staged orchestrator)."""
    V_SingleProductOrchestrator(ctx, params).run()

def V_shop_query_voucher_limits(params: dict, n_specs: int) -> tuple[float | None, tuple[float, float] | None]:
    """Return (pre-discount ceiling, (threshold, ceiling)) for shop voucher Case C paths."""
    if not params.get('voucher'):
        return (None, None)
    vn = V_normalize_voucher_dict(params.get('voucher'))
    ceiling = V_voucher_pre_discount_ceiling(vn)
    budget: tuple[float, float] | None = None
    if n_specs in (2, 3) and bool(params.get('is_shop_voucher')) and (ceiling is not None) and (ceiling > 0):
        budget = (float(vn.get('threshold', 0) or 0.0), float(ceiling))
    return (ceiling, budget)

def V_shop_query_batch_score_and_coverage(specs: list[V_SpecEntry], all_results: list[list[V_ListingRow]], query: str, cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], *, score_floor: float) -> tuple[list[list[tuple[V_ListingRow, float]]], list[list[tuple[V_ListingRow, float]]], dict[str, dict[int, list[V_ListingRow]]], list[str], list[dict], str]:
    """Prefetch details, LLM-score each spec pool, build shop_coverage index."""
    if all_cand_ids:
        V_load_product_details(all_cand_ids)
    spec_scored_full, spec_scored = V_score_all_specs_product_pools(specs, all_results, query, score_floor, prefetch_details=False)
    shop_coverage = V_index_products_by_shop([[p for p, _ in scored] for scored in spec_scored])
    full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == len(specs)]
    n_specs = len(specs)
    scoring_summary = [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'total_collected': len(all_results[sidx]), 'passed_threshold': len(spec_scored[sidx]), 'candidate_product_ids': cand_ids_by_spec[sidx], 'top_candidates': [{'product_id': str(p.get('product_id', '')), 'shop_id': str(p.get('shop_id', '')), 'title': p.get('title', ''), 'price': p.get('price'), 'score': sc} for p, sc in spec_scored[sidx][:5]]} for sidx in range(n_specs)]
    fb_scoring = f'Scoring phase: for each spec I called `score_product_listings_with_llm` on that spec?s search results (details from `view_product_information`), then dropped candidates below {score_floor}/10. ' + ' | '.join((f"spec[{sidx}] '{specs[sidx].get('keywords', '')}': {len(spec_scored[sidx])}/{len(all_results[sidx])} passed; top=[{', '.join(('pid=' + str(p.get('product_id', '')) + ' shop=' + str(p.get('shop_id', '')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for p, sc in spec_scored[sidx][:5]))}]" for sidx in range(n_specs))) + f". I then group surviving rows by `shop_id`: a ?full-coverage? shop appears in every spec?s filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
    return (spec_scored_full, spec_scored, shop_coverage, full_shops, scoring_summary, fb_scoring)

def V_shop_resolution_case_narration(n_specs: int, full_shops: list[str]) -> tuple[str, str]:
    """Case A/B/C label and description for resolution routing narration."""
    if full_shops:
        case_label = f"Case {('A' if len(full_shops) == 1 else 'B')}"
        case_desc = 'Exactly 1 shop covers every spec ? taking it directly as the winner.' if len(full_shops) == 1 else f'{len(full_shops)} shops each carry products for all {n_specs} specs. I will rank them by summed per-spec heuristic score (`sort_shops_by_coverage_score`), keep the top {V_SHOP_TOP_N}, then let the item-judge LLM (`choose_shop_with_llm`) pick the best shop and the best product per spec.'
        return (case_label, case_desc)
    case_desc = f"No shop has products in every spec's filtered pool. " + (f'For {n_specs} specs I use the bidirectional two-spec pipeline (top-{V_TWO_SPEC_TOP_SHOPS} shops per spec, cross-spec pool ={V_TWO_SPEC_BIDIR_POOL_CAP}, item-judge both legs, pick direction with highest sum-of-scores).' if n_specs == 2 else f'For {n_specs} specs I classify the sub-case (single-top-scorer ? three-spec pipeline; other modes ? `run_anchor_shop_strategy`). `run_anchor_shop_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops ? `sort_shops_by_coverage_score` ? `choose_shop_with_llm`) to elect the winning shop and one product per spec.' if n_specs == 3 else f'For {n_specs} specs, `run_anchor_shop_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec.')
    return ('Case C', case_desc)

def V_pipeline_process_shop_query(ctx, params: dict) -> V_ShopResolutionResult | None:
    specs = params.get('products', [])
    n_specs = len(specs)
    if not specs:
        V_pipeline_finalize_with_recommendation(ctx, [V_SENTINEL_PID], 'failure', think='No product specs found in shop query.')
        return None
    voucher_ceiling, voucher_budget = V_shop_query_voucher_limits(params, n_specs)
    kw_list = [s.get('keywords') or s.get('q', '') for s in specs]
    max_pages = 3
    collect_cap = V_TWO_SPEC_COLLECT_CAP
    think_analyze = V_build_narration_step_text(ctx.query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fallback=f"Same-shop task planning: I must find {n_specs} distinct products that all come from the same seller. Retrieval strategy: for each spec I call `find_product` (pages 1?{max_pages}, deduped by product_id, capped at {collect_cap} hits per spec). The cap avoids over-fetching on common queries; three pages is usually sufficient because rare products that only appear later are unlikely to have the right shop anyway. Per-spec keywords: {kw_list}. Parsed price bands: {[s.get('price_range') for s in specs]}. Service filters: {[s.get('service') for s in specs]}. After retrieval the candidate sets are LLM-scored and grouped by shop_id to find shops that cover every spec ? the 'full-coverage' detection step.")
    all_results, search_calls = V_collect_specs_search_pages(specs, max_pages=max_pages, collect_cap=collect_cap, voucher_ceiling=voucher_ceiling)
    cand_ids_by_spec = [V_product_id_list_from_rows(rows) for rows in all_results]
    V_logger.info(f'cand_ids_by_spec: {cand_ids_by_spec}')
    all_cand_ids = V_merge_product_id_lists(cand_ids_by_spec)
    V_logger.info(f'all_cand_ids: {all_cand_ids}')
    cand_details_by_spec = [[{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in rows[:10]] for rows in all_results]
    think_pool = V_build_narration_step_text(ctx.query, {'product_count': n_specs, 'spec_keywords': kw_list, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'candidate_details_by_spec': cand_details_by_spec}, fallback=f'Retrieval complete. Per-spec pools (showing pid / shop_id / ?price for the first 5): ' + ' | '.join((f"spec[{i}] '{kw_list[i]}': [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ?' + str(r.get('price', '')) for r in all_results[i][:5]))}]" for i in range(n_specs))) + f". Union of all candidate ids (used for detail-cache prefetch): {all_cand_ids}. Why show this: the union reveals how many distinct products we are about to judge and lets the scorer load details in one batch. Next step: `score_product_listings_with_llm` assigns each candidate a 0?10 relevance score against its spec's query. Any product scoring below {V_SHOP_SCORE_MIN} is dropped before the shop-coverage index is built ? this filters noise so shops appear in the coverage map only if they carry *relevant* products, not just keyword-matching ones.")
    V_pipeline_append_dialogue_step(ctx, think_analyze, search_calls)
    V_pipeline_append_dialogue_step(ctx, think_pool, [])
    think_scoring_plan = V_build_narration_step_text(ctx.query, {'stage': 'batch_scoring', 'score_threshold': V_SHOP_SCORE_MIN, 'product_count': n_specs, 'spec_keywords': kw_list}, fallback=f"Scoring strategy: for each of the {n_specs} spec pools I call `score_product_listings_with_llm`, which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). The scorer assigns an integer relevance score 0?10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {V_SHOP_SCORE_MIN}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A ? exactly 1 full-coverage shop ? pick first high-scoring product per spec from that shop; Case B ? 2+ full-coverage shops ? rank by heuristic score sum, take top {V_SHOP_TOP_N}, LLM-elect winner shop + one item per spec; Case C ? no full-coverage shop ? bidirectional two-spec / three-spec pipelines or `run_anchor_shop_strategy`.")
    V_pipeline_append_dialogue_step(ctx, think_scoring_plan, [])
    score_floor = V_SHOP_SCORE_MIN
    spec_scored_full, spec_scored, shop_coverage, full_shops, scoring_summary, fb_scoring = V_shop_query_batch_score_and_coverage(specs, all_results, ctx.query, cand_ids_by_spec, all_cand_ids, score_floor=score_floor)
    V_logger.info(f'full_shops: {full_shops}')
    think_scoring = V_build_narration_step_text(ctx.query, {'scoring_summary': scoring_summary, 'score_threshold': score_floor, 'full_coverage_shops_found': len(full_shops), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_scoring)
    V_pipeline_append_dialogue_step(ctx, think_scoring, [])
    case_label, case_desc = V_shop_resolution_case_narration(n_specs, full_shops)
    if full_shops:
        V_logger.info(f'full_shops: {full_shops}')
        V_logger.info(f'case_label: {case_label}')
    else:
        V_logger.info('Case C')
    think_route = V_build_narration_step_text(ctx.query, {'resolution_case': case_label, 'full_coverage_shops_count': len(full_shops), 'full_coverage_shop_ids': full_shops[:10], 'n_specs': n_specs}, fallback=f'Resolution routing: {case_label}. {case_desc}')
    V_pipeline_append_dialogue_step(ctx, think_route, [])
    if n_specs not in V_SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS and len(full_shops) == 1:
        V_logger.info(f'n_specs not in SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS and len(full_shops) == 1: {n_specs} {full_shops}')
        V_logger.info(f'shop_coverage: {shop_coverage}')
        V_logger.info(f'full_shops: {full_shops}')
        shop_id = full_shops[0]
        V_logger.info(f'shop_id: {shop_id}')
        used_ids: set[str] = set()
        chosen_pids: list[str] = []
        chosen_products: list[V_ListingRow] = []
        for sidx in range(n_specs):
            picked: V_ListingRow | None = None
            for p in shop_coverage[shop_id].get(sidx, []):
                pid = str(p.get('product_id', ''))
                if pid and pid not in used_ids:
                    chosen_pids.append(pid)
                    used_ids.add(pid)
                    picked = p
                    break
            chosen_products.append(picked or {})
        if len(chosen_pids) == n_specs:
            enriched = V_enrich_product_listings([{'product_id': pid} for pid in chosen_pids])
            leaders_a: list = []
            pools_a: list = []
            for sidx in range(n_specs):
                pool = shop_coverage[shop_id].get(sidx, []) or []
                pools_a.append(pool)
                lead_pid = chosen_pids[sidx]
                lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                leaders_a.append(lead)
            V_pipeline_weigh_multi_product(ctx, leaders_a, pools_a, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [V_verify_chosen_product_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            ctx_found: dict = {'shop_id': shop_id, 'note': 'Only one shop found covering all product specs.', 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            think_found = V_build_narration_step_text(ctx.query, ctx_found, fallback=f'Case A: exactly one shop (shop_id={shop_id}) survived the score threshold of {score_floor}/10 for all {n_specs} specs. No ranking needed. For each spec the first entry in shop_coverage[shop_id][spec_idx] (already ordered by LLM score desc) is committed. Duplicate product_ids are skipped so each spec gets a distinct pick. Chosen product_ids={chosen_pids}. `pipeline_weigh_multi_product` narrates per-spec comparison; `verify_chosen_product_against_spec` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
            return V_ShopResolutionResult(shop_id=str(shop_id), product_ids=list(chosen_pids), think=think_found, leader_products=[dict(p) if p else {} for p in chosen_products], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if n_specs not in V_SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS and len(full_shops) > 1:
        V_logger.info(f'Case B')
        preranked = V_sort_shops_by_coverage_score(full_shops, shop_coverage, specs, ctx.query)
        V_logger.info(f'preranked: {preranked}')
        top_pool = preranked[:V_SHOP_TOP_N]
        shop_id, chosen = V_choose_shop_with_llm(top_pool, shop_coverage, specs, ctx.query)
        V_logger.info(f'shop_id: {shop_id}')
        V_logger.info(f'chosen: {chosen}')
        chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
        if shop_id and len(chosen_ids) == n_specs:
            enriched = V_enrich_product_listings([{'product_id': pid} for pid in chosen_ids])
            llm_reasoning = [{'spec_index': sidx, 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx]['reason'], 'relevance_score': chosen[sidx]['score']} for sidx in range(n_specs) if sidx in chosen]
            leaders_b: list = []
            pools_b: list = []
            for sidx in range(n_specs):
                pool = (shop_coverage.get(shop_id) or {}).get(sidx, []) or []
                pools_b.append(pool)
                lead_pid = chosen.get(sidx, {}).get('product_id', '')
                lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                if lead is not None:
                    lead = dict(lead)
                    lead['_llm_reason'] = chosen.get(sidx, {}).get('reason', '')
                    lead['_llm_relevance_score'] = chosen.get(sidx, {}).get('score', 0)
                leaders_b.append(lead)
            V_pipeline_weigh_multi_product(ctx, leaders_b, pools_b, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [V_verify_chosen_product_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            ctx_found = {'shop_id': shop_id, 'note': f'{len(full_shops)} full-coverage shops prefiltered to top {min(len(full_shops), V_SHOP_TOP_N)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': enriched, 'llm_reasoning': llm_reasoning, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            think_found = V_build_narration_step_text(ctx.query, ctx_found, fallback=f'Case B: {len(full_shops)} shops each carry relevant products for all {n_specs} specs. Two-stage selection: (1) `sort_shops_by_coverage_score` pre-ranks them by the sum of the best per-spec heuristic title-overlap scores, then the top {len(top_pool)} are kept (cap={V_SHOP_TOP_N}) to limit LLM calls. (2) `choose_shop_with_llm` runs a per-spec LLM judge on each top-N shop simultaneously and elects the shop whose candidates have the highest aggregate relevance scores. This two-stage design avoids calling the expensive LLM judge on every shop while still producing a quality-ranked winner when many shops are equally covered. Winning shop_id={shop_id}, product_ids={chosen_ids}. `pipeline_weigh_multi_product` narrates the per-spec comparison; `verify_chosen_product_against_spec` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
            return V_ShopResolutionResult(shop_id=str(shop_id), product_ids=list(chosen_ids), think=think_found, leader_products=[dict(lp) if lp else {} for lp in leaders_b], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if not full_shops:
        spec_scored_case_c = V_filter_pairs_by_score_floor(spec_scored, V_TWO_SPEC_SCORE_FLOOR)
        if n_specs == 2:
            V_logger.info(f'Case C n_specs == 2')
            pair_res = V_pipeline_resolve_two_spec_shop(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
            if pair_res is not None:
                return pair_res
        if n_specs == 3:
            V_logger.info(f'Case C n_specs == 3')
            c_mode = V_classify_case_c_scenario(spec_scored_case_c, specs)
            V_logger.info('_process_shop_query: Case C n_specs=3 resolution_mode=%d (three-spec pipeline fires only for mode=1)', c_mode)
            if c_mode == 1:
                triple_res = V_pipeline_resolve_three_spec_shop(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                if triple_res is not None:
                    return triple_res
    V_logger.info('_process_shop_query: Case C - no full-coverage shop (%d specs, %d shops after score filtering). Applying anchor-product strategy.', n_specs, len(shop_coverage))
    resolved_pids, case_c_ctx = V_run_anchor_shop_strategy(specs, spec_scored, shop_coverage, ctx.query, n_specs, is_shop_voucher=bool(params.get('is_shop_voucher', False)), voucher_budget=voucher_budget)
    if not (resolved_pids and len(resolved_pids) == n_specs):
        is_sv = bool(params.get('is_shop_voucher', False)) or 'same shop' in ctx.query.lower()
        empty_cap = V_EMPTY_SHOP_ANCHOR_CAP_VOUCHER if is_sv else V_EMPTY_SHOP_ANCHOR_CAP
        empty_pids, empty_ctx = V_shop_empty_anchor_fallback_resolution(specs, spec_scored_full, ctx.query, n_specs, max_anchor_shops=empty_cap)
        if empty_pids and len(empty_pids) == n_specs:
            resolved_pids, case_c_ctx = (empty_pids, empty_ctx)
            V_logger.info('_process_shop_query: agent_empty-style anchor fallback succeeded (resolution_mode=%s)', case_c_ctx.get('resolution_mode'))
    if resolved_pids and len(resolved_pids) == n_specs:
        resolution_mode = case_c_ctx.get('resolution_mode', 0)
        if resolution_mode == 4:
            fb_case_c = f"Resolution 4: {case_c_ctx.get('partial_shops_evaluated', 0)} shops covering {n_specs - 1}/{n_specs} specs evaluated. Winner shop {case_c_ctx.get('winner_shop_id')} (score={case_c_ctx.get('winner_shop_score')}). Filled missing spec[{case_c_ctx.get('missing_spec_idx')}] ('{case_c_ctx.get('missing_spec_keywords')}') by searching within that shop. Resolved PIDs: {list(resolved_pids)}."
        elif resolution_mode == 5:
            anchor = case_c_ctx.get('anchor', {})
            fb_case_c = f"Resolution 5 (anchor v2 ? re-score top shops): {case_c_ctx.get('tie_note', '')} {case_c_ctx.get('anchor_full_shops_count', 0)} full-coverage shop(s) after re-scoring {len(case_c_ctx.get('anchor_shops_selected', []))} selected shops. Winning shop_id={anchor.get('shop_id')}. Resolved PIDs: {list(resolved_pids)}."
        else:
            anchor = case_c_ctx.get('anchor', {})
            fb_case_c = f"Resolution {resolution_mode} (attempt {case_c_ctx.get('anchor_attempt', 1)}): {case_c_ctx.get('tie_note', '')} Anchor: spec[{anchor.get('spec_idx')}] '{anchor.get('keywords')}' product_id={anchor.get('product_id')} price={anchor.get('price')} shop_id={anchor.get('shop_id')}. Searched remaining specs within that shop. Resolved PIDs: {list(resolved_pids)}."
        think_case_c = V_build_narration_step_text(ctx.query, {'case_c_resolution': case_c_ctx, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_case_c)
        V_pipeline_append_dialogue_step(ctx, think_case_c, [])
        winner_shop = str(case_c_ctx.get('anchor', {}).get('shop_id') or case_c_ctx.get('winner_shop_id', 'resolved'))
        enriched = V_enrich_product_listings([{'product_id': pid} for pid in resolved_pids])
        leaders_c = [dict(info) for info in enriched]
        pools_c = [[] for _ in range(n_specs)]
        V_pipeline_weigh_multi_product(ctx, leaders_c, pools_c, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [V_verify_chosen_product_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
        pick_lines = '; '.join((f"pid {str(info.get('product_id', ''))} '{str(info.get('title', ''))[:60]}' ₱{info.get('price')}" for info in enriched or []))
        ctx_found: dict = {'shop_id': winner_shop, 'selected_products': enriched, 'llm_reasoning': case_c_ctx.get('filled_specs', []), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if cc is not None:
            ctx_found['constraint_checks'] = cc
        think_found = V_build_narration_step_text(ctx.query, ctx_found, fallback=f'Case C ? no shop had all specs in the filtered pools, so `run_anchor_shop_strategy` ran (resolution_mode={resolution_mode}): ' + (f"partial-coverage fill: shop {case_c_ctx.get('winner_shop_id')} covered {n_specs - 1}/{n_specs} specs; missing spec filled by in-shop search." if resolution_mode == 4 else f'anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, re-scored, then Case-B logic elected shop_id={winner_shop}.' if resolution_mode == 5 else f'anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop.') + f' Final shop_id={winner_shop}; per-spec picks: {pick_lines}. All {len(resolved_pids)} product_ids come from that seller.')
        return V_ShopResolutionResult(shop_id=winner_shop, product_ids=list(resolved_pids), think=think_found, leader_products=list(leaders_c), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    is_shop_voucher = bool(params.get('is_shop_voucher', False))
    if is_shop_voucher:
        best_per_spec_pids: list[str] = []
        for scored in spec_scored:
            pid = str(scored[0][0].get('product_id', '')) if scored else ''
            if pid:
                best_per_spec_pids.append(pid)
        if len(best_per_spec_pids) == n_specs:
            V_logger.info('_process_shop_query: anchor exhausted under shop-voucher mode; returning cross-shop top-1 fallback pids=%s', best_per_spec_pids)
            fallback_think = V_build_narration_step_text(ctx.query, {'recommended_product_ids': best_per_spec_pids, 'status': 'success', 'note': f'Anchor strategy could not find a single shop covering all {n_specs} specs. Falling back to top-1 per spec across shops. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=f'Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate per spec (first entry in each scored pool after threshold), which may come from different shops: product_ids={best_per_spec_pids}. This is a last-resort fallback ? it does not guarantee one seller for all items.')
            return V_ShopResolutionResult(shop_id='cross-shop-fallback', product_ids=list(best_per_spec_pids), think=fallback_think, leader_products=[], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    end_fail = V_build_narration_step_text(ctx.query, {'recommended_product_ids': V_SENTINEL_PID, 'status': 'failure', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'note': f'Could not find a single shop carrying all {n_specs} required products.'}, fallback=f'Shop task failed: after retrieval, `score_product_listings_with_llm` filtering, Case C bidirectional/three-spec attempts, and `run_anchor_shop_strategy`, no seller covers every spec. No cross-shop fallback applies here (non?shop-voucher query). Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}.', force=True)
    V_pipeline_finalize_with_recommendation(ctx, [V_SENTINEL_PID], 'failure', think=end_fail)
    return None

def V_pipeline_run_shop_task(ctx, params: dict) -> None:
    """Same-shop multi-product (non-voucher): resolve then emit."""
    result = V_pipeline_process_shop_query(ctx, params)
    if result:
        V_pipeline_finalize_with_recommendation(ctx, result.product_ids, 'success', think=result.think)

def V_pipeline_run_shop_voucher_task(ctx, params: dict) -> None:
    """Multi-spec same-shop voucher: same-shop resolution; then budget check / marginal repair."""
    products = params.get('products') or []
    n_specs = len(products)
    if not products:
        V_pipeline_finalize_with_recommendation(ctx, [V_SENTINEL_PID], 'failure', think='No product specs found in shop voucher query.')
        return
    if n_specs < 2:
        V_pipeline_run_voucher_task(ctx, params)
        return
    voucher = V_normalize_voucher_dict(params.get('voucher'))
    allowed_total = V_voucher_pre_discount_ceiling(voucher)
    if not allowed_total or allowed_total <= 0:
        V_pipeline_finalize_with_recommendation(ctx, [V_SENTINEL_PID], 'failure', think='Could not calculate allowed total from voucher parameters.')
        return
    threshold = float(voucher.get('threshold', 0) or 0.0)
    result = V_pipeline_process_shop_query(ctx, params)
    if not result:
        return
    leaders = result.leader_products
    cart_total = sum((float(x.get('price', 0) or 0.0) for x in leaders))
    within_ok = bool(threshold <= cart_total <= allowed_total + 1e-06)
    _window_status = 'within_window' if within_ok else 'below_threshold' if cart_total < threshold else 'above_allowed_total'
    think_window_check = V_build_narration_step_text(ctx.query, {'stage': 'shop_voucher_window_check', 'shop_id': result.shop_id, 'same_shop_product_ids': result.product_ids, 'cart_total': round(cart_total, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'window_status': _window_status, 'within_window': within_ok}, fallback=f'Shop-voucher window check: the same-shop resolution produced product_ids={result.product_ids} (shop_id={result.shop_id}) with cart_total={cart_total:.2f}. The voucher math requires threshold={threshold:.2f} = cart_total = allowed_total={allowed_total:.2f}. Status: {_window_status}. ' + ('Cart is within the voucher window ? proceeding to finalize.' if within_ok else f'Cart exceeds allowed_total by {cart_total - allowed_total:.2f} ? triggering marginal repair: I will re-probe min/max prices per spec inside shop_id={result.shop_id} (`probe_price_edges_in_shop`), build tight marginal price bands (`build_marginal_margin_pools`, score_floor={V_VOUCHER_SCORE_FLOOR}), then `_emit_voucher_result` attempts swap-down until the cart fits [threshold, allowed_total].' if cart_total > allowed_total + 1e-06 else f'Cart is below threshold={threshold:.2f} ? finalizing with failure since the voucher minimum spend is not met.'))
    V_pipeline_append_dialogue_step(ctx, think_window_check, [])
    if cart_total <= allowed_total + 1e-06:
        if within_ok:
            V_pipeline_finalize_with_recommendation(ctx, result.product_ids, 'success', think=result.think)
        else:
            below_thr = cart_total < threshold
            end_soft = V_build_narration_step_text(ctx.query, {'recommended_product_ids': ','.join(result.product_ids), 'status': 'failure', 'total_before_discount': round(cart_total, 2), 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'within_voucher_window': False, 'note': f"Same-shop cart within allowed_total but outside [threshold, allowed_total] ({('below threshold' if below_thr else 'boundary')}).", 'all_candidate_product_ids': result.all_candidate_product_ids, 'shop_id': result.shop_id}, fallback=f'Shop voucher check failed after same-shop picks: cart total {cart_total:.2f} must sit in [threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}] (allowed_total is the voucher math ceiling from budget/discount/cap). Status failure while keeping cart product_ids={result.product_ids}, shop_id={result.shop_id}.', force=True)
            V_pipeline_finalize_with_recommendation(ctx, result.product_ids, 'failure', think=end_soft)
        return
    over_note = V_build_narration_step_text(ctx.query, {'shop_id': result.shop_id, 'same_shop_cart_total': round(cart_total, 2), 'allowed_total': round(allowed_total, 2), 'threshold': threshold, 'note': 'Same-shop recommendation exceeds allowed_total; probing min/max per spec in-shop and running marginal-band retrieval + budget repair within this shop.', 'all_candidate_product_ids': result.all_candidate_product_ids}, fallback=f'Shop voucher marginal repair: the same-shop cart total {cart_total:.2f} exceeds allowed_total {allowed_total:.2f}, so I probe min/max per-spec prices inside shop_id={result.shop_id} (`probe_price_edges_in_shop` with priceasc/pricedesc), build tight marginal price bands (`build_marginal_margin_pools`), re-score with `score_product_listings_with_llm` floor {V_VOUCHER_SCORE_FLOOR}, then `_emit_voucher_result` picks/swap-down until the cart fits or I fail the window check. Starting picks: {result.product_ids}.')
    V_pipeline_append_dialogue_step(ctx, over_note, [])
    minima, maxima, probe_calls = V_probe_price_edges_in_shop(products, allowed_total, result.shop_id)
    probe_pids = V_gather_product_ids_from_results(probe_calls)
    V_logger.info('_run_shop_voucher marginal repair: shop_id=%s allowed_total=%.2f threshold=%.2f n_specs=%d min_prices=%s max_prices=%s', result.shop_id, allowed_total, threshold, n_specs, minima, maxima)
    pools, pool_calls = V_build_marginal_margin_pools(products, n_specs, threshold, allowed_total, minima, maxima, ctx.query, V_VOUCHER_SCORE_FLOOR, shop_id=result.shop_id)
    search_calls = probe_calls + pool_calls
    V_pipeline_emit_voucher_result(ctx, products, n_specs, threshold=threshold, allowed_total=allowed_total, voucher=voucher, pools=pools, search_calls=search_calls, probe_product_ids=probe_pids, extra_candidate_id_lists=[result.all_candidate_product_ids], marginal_done_extra={'shop_id': result.shop_id, 'shop_voucher_marginal_repair': True, 'same_shop_phase_cart_total': round(cart_total, 2)})

def V_pipeline_run_voucher_task(ctx, params: dict) -> None:
    products = params.get('products', [])
    n_specs = len(products)
    if not products:
        V_pipeline_finalize_with_recommendation(ctx, [V_SENTINEL_PID], 'failure', think='No product specs found in voucher query.')
        return
    voucher = V_normalize_voucher_dict(params.get('voucher'))
    allowed_total = V_compute_voucher_spending_ceiling(voucher)
    if not allowed_total or allowed_total <= 0:
        V_pipeline_finalize_with_recommendation(ctx, [V_SENTINEL_PID], 'failure', think='Could not calculate allowed total from voucher parameters.')
        return
    if n_specs == 2:
        V_pipeline_run_two_spec_voucher(ctx, params, products, voucher, float(allowed_total))
        return
    think_analyze = V_build_narration_step_text(ctx.query, {'product_count': n_specs, 'budget': voucher.get('budget'), 'allowed_total': round(allowed_total, 2), 'products': [{'keywords': spec.get('keywords'), 'price_range': spec.get('price_range')} for spec in products]}, fallback=f"Voucher plan ({n_specs} specs, greedy-fill strategy). Allowed pre-discount cart total = {allowed_total:.2f} (derived from: budget={voucher.get('budget')} minus the discount the voucher gives when threshold={float(voucher.get('threshold', 0) or 0):.2f} is met). This step issues one pricedesc scan per spec (price band 1-{allowed_total:.0f}) to observe the highest in-stock price. That max-price probe tells us which spec is most expensive so we can fill the cart in descending-expense order: filling the most expensive slot first minimises the risk of dead-ends where the remaining budget is too small to satisfy a pricey spec after a cheap one has already consumed headroom. Each greedy slot computes a live ceiling = allowed_total - spent_so_far - reserved_lo_from_other_specs, intersects that with the spec's own price_range, fetches pages 1-2, and uses elect_best_product_with_llm to pick the winner.")
    scan_calls: list = []
    max_prices: list[float] = []
    for spec in products:
        sp = V_spec_to_find_product_query(spec, include_price=False)
        sp['price'] = f'1-{allowed_total:.0f}'
        sp['sort'] = 'pricedesc'
        r = V_execute_registered_tool_call('find_product', sp)
        scan_calls.append(r)
        found = r.get('result') or []
        max_prices.append(float(found[0].get('price', 0)) if found else 0.0)
    V_pipeline_append_dialogue_step(ctx, think_analyze, scan_calls)
    V_logger.info('_run_voucher: allowed_total=%.2f n_specs=%d max_prices=%s', allowed_total, n_specs, max_prices)
    remaining: list[int] = sorted(range(n_specs), key=lambda i: max_prices[i], reverse=True)
    V_logger.info('_run_voucher: initial processing order=%s', remaining)
    priority_order_meta = [{'spec_idx': i, 'keywords': products[i].get('keywords', ''), 'pricedesc_max_observed': max_prices[i], 'fill_priority': rank + 1} for rank, i in enumerate(remaining)]
    think_priority = V_build_narration_step_text(ctx.query, {'stage': 'greedy_fill_order', 'allowed_total': round(allowed_total, 2), 'threshold': float(voucher.get('threshold', 0) or 0), 'n_specs': n_specs, 'priority_order': priority_order_meta}, fallback=f'Greedy fill order: I observed the highest-priced listing per spec from the `pricedesc` scan and sort specs by that observed maximum descending ? the spec with the most expensive items is filled first (it consumes the most budget, so constraining it early avoids dead ends). Fill priority: ' + ', '.join((f"spec[{i}] '{products[i].get('keywords', '')}' (max?{max_prices[i]:.0f})" for i in remaining)) + f". For each position the algorithm computes a live price band: ceiling = allowed_total - spent_so_far - sum(parsed_lo for remaining unpicked specs); floor = allowed_total/{n_specs} for the first pick, else 1. The intersection with the spec's own `price_range` gives the final search window. Within that window I call `find_product` (pages 1?2), then `elect_best_product_with_llm` to pick the winner.")
    V_pipeline_append_dialogue_step(ctx, think_priority, [])
    picked_products: list[V_ListingRow] = []
    picked_orig_idx: list[int] = []
    picked_pools: list[list] = []
    budget_calls: list = []
    while remaining:
        position = len(picked_products)
        is_anchor = position == 0
        spent = sum((float(p.get('price', 0)) for p in picked_products))
        found_valid = False
        for ci in list(remaining):
            others_ci = [j for j in remaining if j != ci]
            reserved = sum((lo or 0.0 for oi in others_ci for lo, _ in [V_parse_optional_price_range(products[oi].get('price_range'))]))
            ceiling = allowed_total - spent - reserved
            floor = (allowed_total / n_specs if is_anchor else 1.0) if n_specs > 1 else 1.0
            orig_lo, orig_hi = V_parse_optional_price_range(products[ci].get('price_range'))
            if n_specs == 1:
                threshold = float(voucher.get('threshold', 0) or 0)
                final_lo = max(orig_lo if orig_lo is not None else 0.0, threshold)
                final_hi = min(orig_hi if orig_hi is not None else float('inf'), allowed_total)
            else:
                final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
                final_hi = min(orig_hi if orig_hi is not None else float('inf'), ceiling)
            V_logger.info(f'final_lo: {final_lo}, final_hi: {final_hi}')
            if final_lo > final_hi:
                V_logger.info('_run_voucher: spec[%d] at position %d: empty intersection (%.2f > %.2f), trying next candidate', ci, position, final_lo, final_hi)
                continue
            sp = V_spec_to_find_product_query(products[ci], include_price=False)
            sp['price'] = f'{final_lo:.0f}-{final_hi:.0f}'
            cands_in_range = V_collect_find_product_rows(sp, pages=(1, 2), track_calls=budget_calls)
            if not cands_in_range:
                V_logger.info('_run_voucher: spec[%d] no results in range %.0f-%.0f, trying next', ci, final_lo, final_hi)
                continue
            search_q = V_spec_llm_query_text(products[ci], ctx.query)
            cpids = [str(row.get('product_id', '')) for row in cands_in_range if row.get('product_id')]
            details = V_load_product_details(cpids)
            chosen = V_elect_best_product_for_voucher_greedy(search_q, cands_in_range, details, only_product_type=bool(products[ci].get('only_product_type', False)))
            if chosen is None:
                chosen = cands_in_range[0]
            picked_products.append(chosen)
            picked_orig_idx.append(ci)
            picked_pools.append(cands_in_range)
            remaining = [j for j in remaining if j != ci]
            found_valid = True
            V_logger.info('_run_voucher: position %d ? spec[%d] picked product_id=%s price=%.2f range=%.0f-%.0f', position, ci, chosen.get('product_id'), float(chosen.get('price', 0)), final_lo, final_hi)
            _pick_price = float(chosen.get('price', 0) or 0.0)
            _new_spent = sum((float(p.get('price', 0) or 0.0) for p in picked_products))
            _remaining_slots = len(remaining)
            _cand_summary = [{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in cands_in_range[:10]]
            think_pick = V_build_narration_step_text(ctx.query, {'cart_slot': position + 1, 'total_slots': n_specs, 'spec_idx': ci, 'spec_keywords': products[ci].get('keywords', ''), 'price_band_used': f'{final_lo:.0f}-{final_hi:.0f}', 'candidates_found': len(cands_in_range), 'candidates': _cand_summary, 'chosen_product_id': str(chosen.get('product_id', '')), 'chosen_shop_id': str(chosen.get('shop_id', '')), 'chosen_price': round(_pick_price, 2), 'spent_so_far': round(_new_spent, 2), 'budget_remaining': round(allowed_total - _new_spent, 2), 'slots_remaining': _remaining_slots}, fallback=f"Cart slot {position + 1}/{n_specs} filled: spec[{ci}] '{products[ci].get('keywords', '')}' ? product_id={chosen.get('product_id', '')} shop_id={chosen.get('shop_id', '')} price={_pick_price:.2f} (band {final_lo:.0f}?{final_hi:.0f}, {len(cands_in_range)} candidates: [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ?' + str(r.get('price', '')) for r in cands_in_range[:5]))}]; `elect_best_product_with_llm` picked the winner). Spent so far: {_new_spent:.2f} / {allowed_total:.2f}. " + (f'Remaining specs to fill: {_remaining_slots}.' if _remaining_slots > 0 else 'All specs filled ? proceeding to final cart check.'))
            V_pipeline_append_dialogue_step(ctx, think_pick, [])
            break
        if not found_valid:
            V_logger.warning('_run_voucher: no valid candidate at position %d, failing', position)
            already_picked_pids = [str(p.get('product_id', '')) for p in picked_products if p.get('product_id')]
            think_fail = V_build_narration_step_text(ctx.query, {'cart_slot': position, 'n_specs': n_specs, 'allowed_total': round(allowed_total, 2), 'spent_so_far': round(spent, 2), 'already_picked_product_ids': already_picked_pids, 'note': f'No product found for cart slot {position}/{n_specs} that fits within the remaining voucher budget.'}, fallback=f'Greedy voucher fill stalled at cart slot {position}/{n_specs}: no spec produced listings inside the remaining price band after reserving minima from unpicked specs (spent_so_far={spent:.2f}, hard ceiling allowed_total={allowed_total:.2f}). ' + (f'PIDs already chosen: {already_picked_pids}. ' if already_picked_pids else '') + 'Aborting with failure.')
            V_pipeline_append_dialogue_step(ctx, think_fail, budget_calls)
            V_pipeline_finalize_with_recommendation(ctx, [V_SENTINEL_PID], 'failure', think=f'Could not find a product for cart slot {position}/{n_specs} within the voucher budget constraints (allowed_total={allowed_total:.2f}). ' + (f'Already picked PIDs: {already_picked_pids}.' if already_picked_pids else ''))
            return
    pid_by_spec = {orig_idx: str(picked_products[pos].get('product_id', '')) for pos, orig_idx in enumerate(picked_orig_idx)}
    price_by_spec = {orig_idx: float(picked_products[pos].get('price', 0)) for pos, orig_idx in enumerate(picked_orig_idx)}
    ordered_pids = [pid_by_spec[sidx] for sidx in range(n_specs)]
    total_price = sum(price_by_spec.values())
    enriched = V_enrich_product_listings([{'product_id': pid_by_spec[sidx], 'title': picked_products[picked_orig_idx.index(sidx)].get('title', ''), 'price': picked_products[picked_orig_idx.index(sidx)].get('price')} for sidx in range(n_specs)])
    leaders_v: list = [None] * n_specs
    pools_v: list = [[]] * n_specs
    for pos, orig_idx in enumerate(picked_orig_idx):
        leaders_v[orig_idx] = picked_products[pos]
        pools_v[orig_idx] = picked_pools[pos] if pos < len(picked_pools) else []
    V_pipeline_weigh_multi_product(ctx, leaders_v, pools_v, products)
    cc = None
    if len(products) == len(enriched):
        cc = [V_verify_chosen_product_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(products, enriched)]
    fb_done = f"Voucher greedy-fill complete ({n_specs} specs). Pre-discount cart total = {total_price:.2f} vs allowed_total = {allowed_total:.2f} (user budget = {voucher.get('budget')}). The greedy algorithm filled each slot in descending max-price order to minimise dead-ends, constraining each slot to a live price band that reserved minimum spend for remaining specs. `elect_best_product_with_llm` was called per slot to pick the highest-relevance product within the band. `pipeline_weigh_multi_product` narrated the per-spec candidate comparison; `verify_chosen_product_against_spec` checked each winner. Final ordered product_ids={ordered_pids}."
    ctx_done: dict = {'selected_products': enriched, 'total_before_discount': round(total_price, 2), 'budget_constraint': voucher}
    if cc is not None:
        ctx_done['constraint_checks'] = cc
    think_done = V_build_narration_step_text(ctx.query, ctx_done, fallback=fb_done)
    V_pipeline_append_dialogue_step(ctx, think_done, budget_calls)
    V_pipeline_finalize_with_recommendation(ctx, ordered_pids, 'success')

def V_pipeline_run_two_spec_voucher(ctx, params: dict, products: list[dict], voucher: dict, allowed_total: float) -> None:
    """Two-spec non-shop voucher flow using dual marginal bands + pair ranking."""
    if len(products) != 2:
        V_pipeline_finalize_with_recommendation(ctx, [V_SENTINEL_PID], 'failure')
        return
    threshold = float(voucher.get('threshold', 0) or 0.0)
    V_logger.info('_run_two_spec_voucher: start threshold=%.2f allowed_total=%.2f', threshold, allowed_total)
    think_two_spec_plan = V_build_narration_step_text(ctx.query, {'stage': 'two_spec_voucher_init', 'n_specs': 2, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', '')}, fallback=f'Two-spec voucher pipeline start: threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}. Strategy ? I first probe min/max prices for each spec via `probe_price_edges` (`priceasc` + `pricedesc` queries within the 1?{allowed_total:.0f} window). Those probe prices anchor two marginal price bands per spec: Band A (high-end): [{threshold}/2, allowed_total - other_min] n spec.price_range; Band B (low-end): [max(threshold - other_max, 0), allowed_total/2] n spec.price_range. Both bands are fetched (pages 1?2, =20 items each), merged and deduplicated by product_id, then batch-scored with `score_product_listings_with_llm`. The two ranked lists (spec[0] and spec[1]) are combined into feasible pairs: first I check if top_A + top_B = allowed_total; if not, I enumerate cross-pairs from the top-5 of each list and pick the pair with the highest sum-of-LLM-scores that satisfies threshold = price_sum = allowed_total.')
    V_pipeline_append_dialogue_step(ctx, think_two_spec_plan, [])
    minima, maxima, probe_calls = V_probe_price_edges(products, allowed_total)
    V_logger.info('_run_two_spec_voucher: probe edges minima=%s maxima=%s', minima, maxima)
    search_calls: list = list(probe_calls)
    think_probe = V_build_narration_step_text(ctx.query, {'stage': 'price_probe_complete', 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', ''), 'spec_0_min_price': round(float(minima[0]) if minima else 0.0, 2), 'spec_0_max_price': round(float(maxima[0]) if maxima else 0.0, 2), 'spec_1_min_price': round(float(minima[1]) if len(minima) > 1 else 0.0, 2), 'spec_1_max_price': round(float(maxima[1]) if len(maxima) > 1 else 0.0, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Price probes complete. spec[0] '{products[0].get('keywords', '')}': min?{(float(minima[0]) if minima else 0):.2f}, max?{(float(maxima[0]) if maxima else 0):.2f}. spec[1] '{products[1].get('keywords', '')}': min?{(float(minima[1]) if len(minima) > 1 else 0):.2f}, max?{(float(maxima[1]) if len(maxima) > 1 else 0):.2f}. Now computing Band A and Band B for each spec and fetching candidates. spec[0] Band A ceiling = {allowed_total:.2f} - {(float(minima[1]) if len(minima) > 1 else 0):.2f} = {(allowed_total - float(minima[1]) if len(minima) > 1 else allowed_total):.2f}; spec[0] Band B floor = max({threshold:.2f} - {(float(maxima[1]) if len(maxima) > 1 else 0):.2f}, 0) = {(max(threshold - float(maxima[1]), 0) if len(maxima) > 1 else max(threshold, 0)):.2f}.")
    V_pipeline_append_dialogue_step(ctx, think_probe, probe_calls)

    def norm_band(lo: float, hi: float, price_range: str | None) -> tuple[float, float] | None:
        band = V_clip_price_band_to_spec(min(lo, hi), max(lo, hi), price_range)
        if band is None:
            return None
        blo, bhi = band
        if bhi <= 0:
            return None
        return (max(0.0, blo), max(0.0, bhi))

    def collect_spec_candidates(sidx: int) -> tuple[list[dict], dict[str, Any]]:
        other = 1 - sidx
        spec = products[sidx]
        band_a = norm_band(threshold / 2.0, allowed_total - float(minima[other] or 0.0), spec.get('price_range'))
        band_b = norm_band(max(threshold - float(maxima[other] or 0.0), 0.0), allowed_total / 2.0, spec.get('price_range'))
        V_logger.info('_run_two_spec_voucher: spec[%d] computed bands A=%s B=%s (other=%d)', sidx, band_a, band_b, other)
        seen: set[str] = set()
        merged: list[dict] = []
        bands_meta: list[dict[str, float]] = []
        for band in (band_a, band_b):
            if band is None:
                continue
            lo, hi = band
            hits, calls = V_fetch_products_in_price_band(spec, lo, hi, limit=20)
            search_calls.extend(calls)
            V_logger.info('_run_two_spec_voucher: spec[%d] band %.2f-%.2f fetched=%d', sidx, lo, hi, len(hits))
            bands_meta.append({'floor': round(lo, 2), 'ceiling': round(hi, 2)})
            for row in hits:
                pid = str(row.get('product_id', '')).strip()
                if not pid or pid in seen:
                    continue
                seen.add(pid)
                merged.append(dict(row))
        V_logger.info('_run_two_spec_voucher: spec[%d] merged unique candidates=%d', sidx, len(merged))
        V_logger.info('_run_two_spec_voucher: spec[%d] merged candidate ids=%s', sidx, [str(x.get('product_id', '')).strip() for x in merged])
        q = V_spec_llm_query_text(spec, ctx.query)
        pids = [str(x.get('product_id', '')) for x in merged if x.get('product_id')]
        details = V_load_product_details(pids)
        scored = V_score_product_listings_with_llm(q, merged, details, only_product_type=bool(spec.get('only_product_type', False)))
        V_logger.info('_run_two_spec_voucher: spec[%d] llm scored candidates=%d', sidx, len(scored))
        ranked_rows: list[dict[str, Any]] = []
        for ridx, (prod, sc) in enumerate(scored, start=1):
            row = dict(prod)
            row['_llm_relevance_score'] = float(sc)
            row['_rank'] = ridx
            ranked_rows.append(row)
        ranked_rows.sort(key=lambda r: (-float(r.get('_llm_relevance_score', 0.0)), int(r.get('_rank', 10000))))
        for ridx, row in enumerate(ranked_rows, start=1):
            row['_rank'] = ridx
        top_pid = str(ranked_rows[0].get('product_id', '')).strip() if ranked_rows else ''
        top_sc = float(ranked_rows[0].get('_llm_relevance_score', 0.0)) if ranked_rows else 0.0
        V_logger.info('_run_two_spec_voucher: spec[%d] ranked=%d top_pid=%s top_score=%.2f', sidx, len(ranked_rows), top_pid, top_sc)
        V_logger.info('_run_two_spec_voucher: spec[%d] top ranked values=%s', sidx, [{'pid': str(r.get('product_id', '')).strip(), 'price': float(r.get('price', 0) or 0.0), 'score': float(r.get('_llm_relevance_score', 0.0)), 'rank': int(r.get('_rank', 10000))} for r in ranked_rows[:10]])
        return (ranked_rows, {'bands': bands_meta, 'count': len(ranked_rows)})
    ranked_a, meta_a = collect_spec_candidates(0)
    ranked_b, meta_b = collect_spec_candidates(1)
    V_logger.info('_run_two_spec_voucher: candidate meta spec0=%s spec1=%s', meta_a, meta_b)
    top_a_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in ranked_a[:3]]
    top_b_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in ranked_b[:3]]
    think_candidates = V_build_narration_step_text(ctx.query, {'stage': 'candidates_scored', 'spec_0': {'bands': meta_a.get('bands', []), 'ranked_count': meta_a.get('count', 0), 'top_3': top_a_preview}, 'spec_1': {'bands': meta_b.get('bands', []), 'ranked_count': meta_b.get('count', 0), 'top_3': top_b_preview}, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Candidate pools scored. spec[0] '{products[0].get('keywords', '')}': {meta_a.get('count', 0)} candidates from bands {meta_a.get('bands', [])}; top-3 by LLM score: {top_a_preview}. spec[1] '{products[1].get('keywords', '')}': {meta_b.get('count', 0)} candidates from bands {meta_b.get('bands', [])}; top-3 by LLM score: {top_b_preview}. Now selecting the best feasible pair: first try top_A + top_B = {allowed_total:.2f}; if that fails, enumerate pairs from top-5 of each list, score each pair by (sum_llm_scores, prio_spec_score, prio_rank, other_spec_score, other_rank), take the highest-ranked pair satisfying threshold={threshold:.2f} = sum_price = {allowed_total:.2f}.")
    V_pipeline_append_dialogue_step(ctx, think_candidates, [])
    if not ranked_a or not ranked_b:
        top_a_pid = str(ranked_a[0].get('product_id', '')) if ranked_a else None
        top_b_pid = str(ranked_b[0].get('product_id', '')) if ranked_b else None
        fail = V_build_narration_step_text(ctx.query, {'status': 'failure', 'note': 'Could not gather voucher candidates for one or both specs.', 'spec_0': meta_a, 'spec_1': meta_b, 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f"Two-spec voucher pipeline: could not populate both marginal candidate lists. `probe_price_edges` + dual-band `fetch_products_in_price_band` per spec returned empty for one side (allowed_total={allowed_total:.2f}, threshold={threshold:.2f}). Diagnostics ? spec[0] top PID={top_a_pid or 'none'}; spec[1] top PID={top_b_pid or 'none'}.", force=True)
        V_pipeline_append_dialogue_step(ctx, fail, search_calls)
        V_pipeline_finalize_with_recommendation(ctx, [V_SENTINEL_PID], 'failure', think=fail)
        return
    prio_spec = min([0, 1], key=lambda i: (V_spec_information_richness_rank(products[i]), i))
    other_spec = 1 - prio_spec
    top_a, top_b = (ranked_a[0], ranked_b[0])
    pa = float(top_a.get('price', 0) or 0.0)
    pb = float(top_b.get('price', 0) or 0.0)
    V_logger.info('_run_two_spec_voucher: top pair check pidA=%s pidB=%s sum=%.2f allowed_total=%.2f', str(top_a.get('product_id', '')), str(top_b.get('product_id', '')), pa + pb, allowed_total)
    if pa + pb <= allowed_total + 1e-06:
        chosen = [top_a, top_b]
        V_logger.info('_run_two_spec_voucher: accepted top pair directly')
    else:

        def best_feasible_partner(anchor: dict, partner_rows: list[dict]) -> dict[str, Any] | None:
            ap = float(anchor.get('price', 0) or 0.0)
            for p in partner_rows:
                if ap + float(p.get('price', 0) or 0.0) <= allowed_total + 1e-06:
                    return p
            return None
        pair_rows: list[dict[str, Any]] = []
        for a in ranked_a[:5]:
            b = best_feasible_partner(a, ranked_b)
            if b is not None:
                pair_rows.append({'a': a, 'b': b})
        for b in ranked_b[:5]:
            a = best_feasible_partner(b, ranked_a)
            if a is not None:
                pair_rows.append({'a': a, 'b': b})
        V_logger.info('_run_two_spec_voucher: generated candidate pairs before dedup=%d', len(pair_rows))
        V_logger.info('_run_two_spec_voucher: candidate pair values before dedup=%s', [{'a_pid': str(pr['a'].get('product_id', '')).strip(), 'a_price': float(pr['a'].get('price', 0) or 0.0), 'a_score': float(pr['a'].get('_llm_relevance_score', 0.0)), 'a_rank': int(pr['a'].get('_rank', 10000)), 'b_pid': str(pr['b'].get('product_id', '')).strip(), 'b_price': float(pr['b'].get('price', 0) or 0.0), 'b_score': float(pr['b'].get('_llm_relevance_score', 0.0)), 'b_rank': int(pr['b'].get('_rank', 10000)), 'sum_price': float(pr['a'].get('price', 0) or 0.0) + float(pr['b'].get('price', 0) or 0.0), 'sum_score': float(pr['a'].get('_llm_relevance_score', 0.0)) + float(pr['b'].get('_llm_relevance_score', 0.0))} for pr in pair_rows])
        dedup: dict[tuple[str, str], dict[str, Any]] = {}
        for pr in pair_rows:
            apid = str(pr['a'].get('product_id') or '').strip()
            bpid = str(pr['b'].get('product_id') or '').strip()
            if not apid or not bpid:
                continue
            dedup[apid, bpid] = pr
        pairs = list(dedup.values())
        V_logger.info('_run_two_spec_voucher: candidate pairs after dedup=%d', len(pairs))
        V_logger.info('_run_two_spec_voucher: candidate pair values after dedup=%s', [{'a_pid': str(pr['a'].get('product_id', '')).strip(), 'a_price': float(pr['a'].get('price', 0) or 0.0), 'a_score': float(pr['a'].get('_llm_relevance_score', 0.0)), 'a_rank': int(pr['a'].get('_rank', 10000)), 'b_pid': str(pr['b'].get('product_id', '')).strip(), 'b_price': float(pr['b'].get('price', 0) or 0.0), 'b_score': float(pr['b'].get('_llm_relevance_score', 0.0)), 'b_rank': int(pr['b'].get('_rank', 10000)), 'sum_price': float(pr['a'].get('price', 0) or 0.0) + float(pr['b'].get('price', 0) or 0.0), 'sum_score': float(pr['a'].get('_llm_relevance_score', 0.0)) + float(pr['b'].get('_llm_relevance_score', 0.0))} for pr in pairs])
        if not pairs:
            top_a_pid = str(ranked_a[0].get('product_id', '')) if ranked_a else 'none'
            top_b_pid = str(ranked_b[0].get('product_id', '')) if ranked_b else 'none'
            top_a_price = float(ranked_a[0].get('price', 0) or 0.0) if ranked_a else 0.0
            top_b_price = float(ranked_b[0].get('price', 0) or 0.0) if ranked_b else 0.0
            fail = V_build_narration_step_text(ctx.query, {'status': 'failure', 'note': 'No feasible pair found under allowed_total.', 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f'Two-spec voucher: after `score_product_listings_with_llm` ranking, no pair of SKUs had price_sum = allowed_total={allowed_total:.2f} while staying above threshold={threshold:.2f} (pair enumeration from top-ranked rows failed). Top singletons ? spec[0] PID={top_a_pid} @ {top_a_price:.2f}; spec[1] PID={top_b_pid} @ {top_b_price:.2f}.', force=True)
            V_pipeline_append_dialogue_step(ctx, fail, search_calls)
            V_pipeline_finalize_with_recommendation(ctx, [V_SENTINEL_PID], 'failure', think=fail)
            return
        V_logger.info('_run_two_spec_voucher: tie-break priority spec=%d other=%d', prio_spec, other_spec)

        def pair_key(pr: dict[str, Any]) -> tuple[float, float, int, float, int]:
            a, b = (pr['a'], pr['b'])
            sum_sc = float(a.get('_llm_relevance_score', 0.0)) + float(b.get('_llm_relevance_score', 0.0))
            score_prio = float((a if prio_spec == 0 else b).get('_llm_relevance_score', 0.0))
            rank_prio = int((a if prio_spec == 0 else b).get('_rank', 10000))
            score_other = float((a if other_spec == 0 else b).get('_llm_relevance_score', 0.0))
            rank_other = int((a if other_spec == 0 else b).get('_rank', 10000))
            return (sum_sc, score_prio, -rank_prio, score_other, -rank_other)
        pairs.sort(key=pair_key, reverse=True)
        V_logger.info('_run_two_spec_voucher: sorted pair values=%s', [{'a_pid': str(pr['a'].get('product_id', '')).strip(), 'b_pid': str(pr['b'].get('product_id', '')).strip(), 'sum_score': float(pr['a'].get('_llm_relevance_score', 0.0)) + float(pr['b'].get('_llm_relevance_score', 0.0)), 'prio_score': float((pr['a'] if prio_spec == 0 else pr['b']).get('_llm_relevance_score', 0.0)), 'prio_rank': int((pr['a'] if prio_spec == 0 else pr['b']).get('_rank', 10000)), 'sum_price': float(pr['a'].get('price', 0) or 0.0) + float(pr['b'].get('price', 0) or 0.0)} for pr in pairs])
        chosen = [pairs[0]['a'], pairs[0]['b']]
        V_logger.info('_run_two_spec_voucher: selected best pair pidA=%s pidB=%s', str(chosen[0].get('product_id', '')), str(chosen[1].get('product_id', '')))
    _pair_method = 'top-pair direct' if float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0) <= float(ranked_a[0].get('price', 0) or 0.0) + float(ranked_b[0].get('price', 0) or 0.0) + 0.001 and str(chosen[0].get('product_id', '')) == str(ranked_a[0].get('product_id', '')) and (str(chosen[1].get('product_id', '')) == str(ranked_b[0].get('product_id', ''))) else 'partner-search fallback'
    _pair_sum = float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0)
    _sc_a = float(chosen[0].get('_llm_relevance_score', 0.0))
    _sc_b = float(chosen[1].get('_llm_relevance_score', 0.0))
    think_pair_sel = V_build_narration_step_text(ctx.query, {'stage': 'pair_selection', 'method': _pair_method, 'chosen_spec0': {'product_id': str(chosen[0].get('product_id', '')), 'price': chosen[0].get('price'), 'llm_score': round(_sc_a, 1)}, 'chosen_spec1': {'product_id': str(chosen[1].get('product_id', '')), 'price': chosen[1].get('price'), 'llm_score': round(_sc_b, 1)}, 'pair_price_sum': round(_pair_sum, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'prio_spec': prio_spec}, fallback=f'Pair selection ({_pair_method}). The two ranked candidate lists (spec[0] and spec[1]) were combined into feasible pairs satisfying threshold={threshold:.2f} ? price_sum ? allowed_total={allowed_total:.2f}. ' + (f'The top-ranked items from each list (top_A + top_B) had sum_price ? allowed_total so they were accepted directly without needing partner search. ' if _pair_method == 'top-pair direct' else f'The top pair exceeded allowed_total, so a partner-search enumerated the top-5 of each ranked list and found the cheapest feasible partner for each anchor. Candidate pairs were deduplicated and sorted by: (1) sum of LLM relevance scores, (2) priority-spec score (spec[{prio_spec}] has higher richness rank), (3) priority-spec rank, (4) other-spec score, (5) other-spec rank. The highest-ranked feasible pair was selected. ') + f"Selected: spec[0] pid={str(chosen[0].get('product_id', ''))} " + f"@ ?{chosen[0].get('price')} (LLM score={_sc_a:.1f}), " + f"spec[1] pid={str(chosen[1].get('product_id', ''))} " + f"@ ?{chosen[1].get('price')} (LLM score={_sc_b:.1f}). " + f'Combined pre-discount total = {_pair_sum:.2f}.')
    V_pipeline_append_dialogue_step(ctx, think_pair_sel, [])
    ordered_pids = [str(chosen[0].get('product_id', '')).strip(), str(chosen[1].get('product_id', '')).strip()]
    if not ordered_pids[0] or not ordered_pids[1]:
        V_pipeline_finalize_with_recommendation(ctx, [V_SENTINEL_PID], 'failure')
        return
    total_price = float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0)
    V_logger.info('_run_two_spec_voucher: final product_ids=%s total=%.2f threshold=%.2f allowed_total=%.2f', ordered_pids, total_price, threshold, allowed_total)
    done = V_build_narration_step_text(ctx.query, {'selected_products': V_enrich_product_listings([{'product_id': ordered_pids[0]}, {'product_id': ordered_pids[1]}]), 'total_before_discount': round(total_price, 2), 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2), 'budget_constraint': voucher, 'spec_candidate_meta': [meta_a, meta_b], 'note': 'Two-spec voucher: dual marginal bands per spec, LLM-scored, then best feasible pair selected. Method: ' + _pair_method + '.'}, fallback=f"Two-spec voucher complete. Pipeline: (1) `probe_price_edges` sampled priceasc + pricedesc to anchor min/max prices per spec. (2) Two price bands per spec (Band A = high-end headroom, Band B = low-end headroom) were fetched (pages 1-2, ?20 items each), merged and deduplicated. (3) `score_product_listings_with_llm` assigned LLM relevance scores 0-10 to each candidate. (4) Pairs were formed and ranked; the winning pair was selected via '{_pair_method}'. Chosen product_ids={ordered_pids}. Pre-discount total = {total_price:.2f} (threshold={threshold:.2f}, allowed_total={allowed_total:.2f}, user budget={voucher.get('budget')}).")
    V_pipeline_append_dialogue_step(ctx, done, search_calls)
    V_pipeline_finalize_with_recommendation(ctx, ordered_pids, 'success')

@Tool
def V_find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    p = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
    if p.get('sort') == 'default':
        p.pop('sort')
    norm_svc = V_normalize_service_filter(p.get('service'))
    if norm_svc is not None:
        p['service'] = norm_svc
    elif 'service' in p:
        p.pop('service')
    result = V_search_get_with_rate_limit('/search/find_product', p) or []
    if not result and p.get('service'):
        retry = dict(p)
        retry.pop('service', None)
        result = V_search_get_with_rate_limit('/search/find_product', retry) or []
    return result

@Tool
def V_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
    try:
        prices = [float(x.strip()) for x in str(product_prices).split(',')]
    except ValueError:
        return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
    total = sum(prices)
    discount = 0.0
    applied = False
    if total >= threshold:
        applied = True
        if voucher_type == 'fixed':
            discount = discount_value
        elif voucher_type == 'percentage':
            discount = total * (discount_value / 100.0)
            if cap > 0:
                discount = min(discount, cap)
    final = total - discount
    return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(final, 2), 'within_budget': final <= budget, 'voucher_applied': applied, 'budget': budget}

@Tool
def V_recommend_product(product_ids: str) -> str:
    return f'Having recommended the products to the user: {product_ids}.'

@Tool
def V_terminate(status: str='success') -> str:
    return f'The interaction has been completed with status: {status}'

def V_agent_main(problem_data: dict) -> list[dict]:
    ctx = V_PipelineCtxMgr()
    return V_run_pipeline(ctx, problem_data)

def V__exec_tool(name, params):
    reg = name if name.startswith('V_') else 'V_' + name
    return {**execute_tool_call(reg, params), 'name': name}


def _combined_classify_task(query):
    ql = (query or '').lower()
    if any((s in ql for s in ('voucher', 'budget', 'discount'))):
        return 'voucher'
    import re as _re
    if 'shop' in ql and _re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', ql):
        return 'shop'
    return 'product'

def agent_main(problem_data):
    query = problem_data.get('query', '') if isinstance(problem_data, dict) else ''
    task = _combined_classify_task(query)
    if task == 'product':
        return P_agent_main(problem_data)
    if task == 'voucher':
        return V_agent_main(problem_data)
    return S_agent_main(problem_data)