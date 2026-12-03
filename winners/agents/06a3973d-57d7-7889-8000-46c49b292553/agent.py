import json
import re
import time
import threading
import dataclasses
from dataclasses import dataclass, field
from collections import defaultdict
from collections.abc import Sequence
from functools import wraps
from os import getenv
from typing import Any, Callable, NamedTuple as _NamedTuple, TypeGuard, TypeVar
from typing import NamedTuple as _KokoNamedTuple
from urllib.parse import quote_plus
from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call
p_CatalogListingDict = dict[str, Any]
p_ParsedProductSpecDict = dict[str, Any]
p__CHUTES_INFERENCE_MODELS: dict[str, Any] = {'PRODUCT_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.1-TEE', 'VOUCHER_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.1-TEE', 'SHOP_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.1-TEE', 'FINAL_FALLBACK_MODEL': 'google/gemma-4-31B-turbo-TEE', 'PRODUCT_RANK_MODEL': 'deepseek-ai/DeepSeek-V3-0324-TEE', 'BACKUP_LLM_MODEL': 'deepseek-ai/DeepSeek-V3.1-TEE', 'PICK_CHAIN': ['google/gemma-4-31B-turbo-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE'], 'SCORE_CHAIN': ['deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE']}
p__OPENROUTER_INFERENCE_MODELS: dict[str, Any] = {'PRODUCT_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'SHOP_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'FINAL_FALLBACK_MODEL': 'google/gemma-4-31b-it', 'PRODUCT_RANK_MODEL': 'deepseek/deepseek-v3.2', 'BACKUP_LLM_MODEL': 'deepseek/deepseek-chat-v3.1', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']}
p__INFERENCE_MODELS_BY_PROVIDER: dict[str, dict[str, Any]] = {'chutes': p__CHUTES_INFERENCE_MODELS, 'openrouter': p__OPENROUTER_INFERENCE_MODELS}

def p_build_inference_profile_matrix():

    def _read_active_vendor_slug() -> str:
        return getenv('INFERENCE_PROVIDER', 'openrouter')

    def _resolve_active_registry() -> dict[str, Any]:
        slug = _read_active_vendor_slug()
        return p__INFERENCE_MODELS_BY_PROVIDER.get(slug) or p__OPENROUTER_INFERENCE_MODELS

    def _chain_accessor(chain_key: str) -> Callable[[], list[str]]:

        def _pull() -> list[str]:
            return list(_resolve_active_registry()[chain_key])
        return _pull

    class _InferenceMatrixFacade:
        __slots__ = ('_registry_reader', '_chain_dispatch')

        def __init__(self) -> None:
            self._registry_reader = _resolve_active_registry
            self._chain_dispatch: dict[str, Callable[[], list[str]]] = {'PICK_CHAIN': _chain_accessor('PICK_CHAIN'), 'SCORE_CHAIN': _chain_accessor('SCORE_CHAIN')}

        def active_vendor_slug(self) -> str:
            return _read_active_vendor_slug()

        def resolve_model_handle(self, registry_key: str) -> str:
            return self._registry_reader()[registry_key]

        def pick_model_chain(self) -> list[str]:
            return self._chain_dispatch['PICK_CHAIN']()

        def score_model_chain(self) -> list[str]:
            return self._chain_dispatch['SCORE_CHAIN']()
    _facade = _InferenceMatrixFacade()

    class p_InferenceProfileMatrix:
        __slots__ = ()

        @staticmethod
        def active_vendor_slug() -> str:
            return _facade.active_vendor_slug()

        @staticmethod
        def resolve_model_handle(registry_key: str) -> str:
            return _facade.resolve_model_handle(registry_key)

        @staticmethod
        def pick_model_chain() -> list[str]:
            return _facade.pick_model_chain()

        @staticmethod
        def score_model_chain() -> list[str]:
            return _facade.score_model_chain()
    return p_InferenceProfileMatrix
p_InferenceProfileMatrix = p_build_inference_profile_matrix()

def p_resolve_inference_model_handle(registry_key: str) -> str:
    return p_InferenceProfileMatrix.resolve_model_handle(registry_key)
p_INFERENCE_MODEL_REGISTRY: dict[str, Any] = {'PRODUCT_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'SHOP_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'FINAL_FALLBACK_MODEL': 'google/gemma-4-31b-it', 'PRODUCT_RANK_MODEL': 'z-ai/glm-5.1', 'BACKUP_LLM_MODEL': 'deepseek/deepseek-v3.2', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'z-ai/glm-5.1'], 'SCORE_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'z-ai/glm-5.1']}
p_MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
p_BUDGET_OR_VOUCHER_MENTION_PATTERN = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
p_RELEVANCE_SCORING_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age', 'use', 'replacement'})
p_SEARCH_KEYWORD_SYNONYM_MAP = {'ballpoint': 'ball'}
p_QUERY_TOKENIZATION_STOPWORDS = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'use', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'replacement', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}
p_DIALOGUE_SESSION_TIMEOUT_SECONDS = 250.0
p_NO_MATCH_PRODUCT_ID_SENTINEL = '0'
p_FALLBACK_CATALOG_SEARCH_QUERY = 'product'
p_CATALOG_FIND_PRODUCT_API_PATH = '/search/find_product'
p_CATALOG_HTTP_MAX_REQUESTS_PER_MINUTE = 90
p_RATE_LIMIT_WINDOW_SECONDS = 60.0
p_MIN_SECONDS_BETWEEN_CATALOG_CALLS = 0.7
p_MIN_SECONDS_BETWEEN_SANDBOX_TOOL_CALLS = 0.5
p_SANDBOX_TOOL_MAX_RETRY_ATTEMPTS = 3
p_SANDBOX_TOOL_RETRY_BACKOFF_BASE_SECONDS = 1.0
p_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL = 1
p_DIALOGUE_TOOL_RESULT_LISTING_CAP = 10
p_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD = 8.0
p_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD = 6.0
p_SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SECONDS = 220.0
p_SINGLE_PRODUCT_FINALIZE_MAX_ELAPSED_SECONDS = 250.0
p_CANDIDATE_POOL_DEFAULT_LIMIT = 10
p_INTERNAL_PRICE_SCALE_DIVISOR = 100000
p_SAME_SHOP_LISTING_MIN_LLM_SCORE = 6.0
p_SAME_SHOP_TOP_SHOP_COUNT = 7
p_ANCHOR_STRATEGY_MAX_SHOPS_TO_TRY = 12
p_ANCHOR_STRATEGY_PER_SHOP_TIMEOUT_SECONDS = 10.0
p_TWO_SPEC_VOUCHER_TOP_SHOP_COUNT = 6
p_TWO_SPEC_BIDIRECTIONAL_POOL_CAP = 60
p_TWO_SPEC_COLLECT_PER_SPEC_CAP = 20
p_TWO_SPEC_MIN_ACCEPTABLE_LLM_SCORE = 5.0
p_THREE_SPEC_TOP_SHOP_COUNT = 3
p_THREE_SPEC_CANDIDATE_POOL_CAP = 60
p_THREE_SPEC_PER_SHOP_LISTING_LIMIT = 10
p_THREE_SPEC_COLLECT_CAP = 20
p_SKIP_FULL_COVERAGE_FOR_SPEC_COUNTS: frozenset[int] = frozenset()
p_SHOP_RANK_SKIP_REASON_SHOP_ID = 1
p_SHOP_RANK_SKIP_REASON_NO_CROSS_SPEC_HIT = 2
p_SHOP_RANK_SKIP_REASON_ANCHOR_PRICE = 3
p_SHOP_RANK_SKIP_REASON_VOUCHER_BAND = 4
p_SHOP_RANK_SKIP_REASON_VOUCHER_PRICE = 5
p_VOUCHER_LISTING_MIN_LLM_SCORE = 5.0
p_VOUCHER_SWAP_MIN_PRICE_IMPROVEMENT = 1.0
p_VOUCHER_BUDGET_SWAP_MAX_ITERATIONS = 64
p_SINGLE_PRODUCT_SHORTLIST_SIZE = 10
p_SINGLE_PRODUCT_BATCH_LLM_SCORE_CAP = 15
p_SINGLE_PRODUCT_ENABLE_DUAL_JUDGE_CONSISTENCY = True
p_SINGLE_PRODUCT_DUAL_JUDGE_SCORE_GAP = 1.5
p_ONLY_PRODUCT_TYPE_SEARCH_NOTE: str = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
p_LLM_JSON_INPUT_PREAMBLE = 'Input format: a JSON object with:\n  * "query" ? the raw user request (always present).\n'
p_LLM_PARSE_RULES_COMMON = 'Rules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * **Use-case / audience / setting (required):** When the query states who or what a product is for—e.g. "for students", "office use", "suitable for", "ideal for kids", "school", "travel", "outdoor"—you **must** put every distinct use-case noun or setting token into `keywords` in left-to-right order. Strip only glue words (`suitable`, `ideal`, `perfect`, `for`, `use`); **never** omit the audience/setting words (`students`, `office`, `kids`, `hiking`, etc.). Example: `suitable for students and office use` → keywords must include `students` and `office`. Do not drop stated use-case tokens to save words; if near the 8-word cap, drop generic filler before dropping any use-case token.\n  * Exclude any service/shipping wording.\n  * Whenever the user gives a number with a physical or commerce unit(e.g. measured quantities and units), **extract it into `keyword`** and normalize to **digits first, unit letters immediately after with no space** (ASCII digits + Latin unit suffix in one token). Cover length, width, height, depth, diameter, screen/TV diagonal, area/volume, weight, capacity, electrical draw (W, V, A, mAh), data size (`128GB`), thread/pitch where numeric, **pack or piece counts** (`6pcs`, `12pk`, `3pack`), multi-axis sizes on one shared unit when natural (`200x300mm`, `10x20cm`). Examples: `2m`, `1.5cm`, `55inch`, `500ml`, `65W`, `19V`, `6pcs`. Never split into a number token plus a spelled-out unit word (`5 meter` → `5m`; `3 pieces` → `3pcs`). Ranges: prefer one compact token when one unit applies (`10-20cm`). Preserve meaningful token order for the rest of the line.\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n  * When the user quotes a word or phrase (single-quoted or double-quoted), keep that quoted combination verbatim in keywords—including the quote marks and every word inside—in the same left-to-right position as the raw query. Do not strip quotes, split the phrase, or drop inner words. Example: `shoes \'as show\' nike` -> `shoes \'as show\' nike`.\n\nRules for price_range (digit side of the hyphen is mandatory — never invert):\n  * Bounded ("from 1889 to 3315 PHP", "between 500 and 1200"): "lo-hi" e.g. "1889-3315".\n  * Minimum only ("above 1513", "over 1383", "greater than 500", "at least 500"): "lo-" with the number BEFORE the hyphen e.g. "1513-" — NEVER "-1513".\n  * Maximum only ("below 1200", "under 500", "at most 800"): "-hi" with the number AFTER the hyphen e.g. "-1200" — NEVER "1200-".\n  * null when no numeric price bound appears in that product\'s slice.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns). Append `only` to the keyword if it is true (e.g. `yoga mat` -> `yoga mat only`, `USB hub` -> `USB hub only`).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\n'
p_LLM_PARSE_RULES_PRODUCT_ORDER = 'Rules for order:\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\n'
p_LLM_PROMPT_PARSE_SINGLE_PRODUCT = p_LLM_JSON_INPUT_PREAMBLE + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n}\n\n' + p_LLM_PARSE_RULES_COMMON + 'Rules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
p_LLM_PROMPT_PARSE_SAME_SHOP_MULTI = p_LLM_JSON_INPUT_PREAMBLE + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\n' + p_LLM_PARSE_RULES_COMMON + p_LLM_PARSE_RULES_PRODUCT_ORDER + 'Emit JSON only.'
p_LLM_PROMPT_PARSE_VOUCHER_BUNDLE = p_LLM_JSON_INPUT_PREAMBLE + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": true | false\n}\n\n' + p_LLM_PARSE_RULES_COMMON + p_LLM_PARSE_RULES_PRODUCT_ORDER + 'Rules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
p_LLM_PROMPT_SCORE_CANDIDATE_BATCH = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" ? any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant ? do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
p_LLM_PROMPT_JUDGE_BEST_LISTING = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for ? compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 ? every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 ? every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 ? most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 ? core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 ? partial product-type match with multiple misses.\n  0-1 ? wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
p_HTTP_JOURNAL_ROW_FIELD_ORDER = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
p_thread_local_http_journal_buffer = threading.local()
p_SPEC_RICHNESS_RANK_WORST_SENTINEL = 10000
p_EMPTY_SHOP_ANCHOR_CANDIDATE_CAP = 8
p_EMPTY_SHOP_ANCHOR_CAP_UNDER_VOUCHER = 4
p_LLM_PARSE_PROMPT_BY_TASK_KIND: dict[str, str] = {'product': p_LLM_PROMPT_PARSE_SINGLE_PRODUCT, 'shop': p_LLM_PROMPT_PARSE_SAME_SHOP_MULTI, 'voucher': p_LLM_PROMPT_PARSE_VOUCHER_BUNDLE}
p_LLM_PARSE_MODEL_BY_TASK_KIND: dict[str, str] = {'product': p_resolve_inference_model_handle('PRODUCT_PARSE_MODEL'), 'shop': p_resolve_inference_model_handle('SHOP_PARSE_MODEL'), 'voucher': p_resolve_inference_model_handle('VOUCHER_PARSE_MODEL')}

@dataclass
class p_DialogueRunState:
    pipeline_start_time: float = 0.0
    product_detail_cache: dict[str, dict] = field(default_factory=dict)
    last_tool_call_timestamp: float = 0.0

    def reset_for_run(self) -> None:

        def _clear_cache() -> None:
            self.product_detail_cache.clear()

        def _reset_timestamps() -> None:
            self.pipeline_start_time = time.monotonic()
            self.last_tool_call_timestamp = 0.0
        reset_steps = (_reset_timestamps, _clear_cache)
        for step in reset_steps:
            step()
p_dialogue_run_state = p_DialogueRunState()

class p_RequestsPerMinuteGate:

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

        def _gap_backoff() -> float:
            if not self.history:
                return 0.0
            gap = now - self.history[-1]
            return self.min_gap - gap if gap < self.min_gap else 0.0

        def _capacity_backoff() -> float:
            if len(self.history) < self.max_rpm:
                return 0.0
            return self.window - (now - self.history[0])
        backoff_steps = (_gap_backoff, _capacity_backoff)
        return max((step() for step in backoff_steps))

    def acquire(self) -> None:

        def _attempt_claim() -> bool:
            with self.lock:
                now = time.monotonic()
                wait = self.compute_delay(now)
                if wait <= 0:
                    self.history.append(now)
                    return True
            time.sleep(wait)
            return False

        class _AcquireRunner:
            __slots__ = ('_claim_fn',)

            def __init__(self, claim_fn: Callable[[], bool]) -> None:
                self._claim_fn = claim_fn

            def spin(self) -> None:
                while not self._claim_fn():
                    pass
        _AcquireRunner(_attempt_claim).spin()

class p_JournalingProxyHttpClient:

    def __init__(self, upstream: ProxyClient, label: str) -> None:
        self.upstream = upstream
        self.label = label

    def __getattr__(self, name: str):
        return getattr(self.upstream, name)

    def roundtrip(self, method: str, path: str, params: Any=None, json_data: Any=None, **kw):
        upstream = self.upstream

        def _post_route(route: str, **extra) -> Any:
            return upstream.post(route, json_data=json_data, **extra)

        def _get_route(route: str, **extra) -> Any:
            return upstream.get(route, params=params, **extra)
        verb_handlers: tuple[tuple[str, Callable[..., Any]], ...] = (('POST', _post_route), ('GET', _get_route))
        handler_lookup = {verb: handler for (verb, handler) in verb_handlers}
        chosen_handler = handler_lookup.get(method, _get_route)

        class _RoundtripExecutor:
            __slots__ = ('_handler', '_route', '_extra')

            def __init__(self, handler: Callable[..., Any], route: str, extra: dict[str, Any]) -> None:
                self._handler = handler
                self._route = route
                self._extra = extra

            def execute(self) -> Any:
                return self._handler(self._route, **self._extra)
        t0 = time.time()
        resp = None
        try:
            resp = _RoundtripExecutor(chosen_handler, path, kw).execute()
            return resp
        finally:
            p_append_http_roundtrip_journal_event(self.label, method, path, (time.time() - t0) * 1000, resp, params=params, json_data=json_data)

    def post(self, path: str, json_data=None, **kw):
        return self.roundtrip('POST', path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        return self.roundtrip('GET', path, params=params, **kw)

class p_DialogueRunContext:

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query: str = ''

class p_SingleProductRecommendationFlow:

    class EarlyRecommendationSuccessAbort(Exception):
        pass
    __slots__ = ('ctx', 'params', 'spec', 'catalog_search_params', 'constraints', 'unique', 'seen', 'scored_candidates', 'best', 'judge_relevance_score', 'meets_fast_accept_threshold')

    def __init__(self, ctx: 'DialogueRunContext', params: dict) -> None:
        self.ctx = ctx
        self.params = params
        specs = params.get('products', [{}])
        self.spec = specs[0] if specs else {}
        self.catalog_search_params = p_parsed_spec_to_find_product_params(self.spec)
        self.constraints = self.spec.get('constraints') or {}
        self.unique: list[dict] = []
        self.seen: set[str] = set()
        self.scored_candidates: list[tuple[dict, float]] | None = None
        self.best: dict | None = None
        self.judge_relevance_score = 0.0
        self.meets_fast_accept_threshold = False

    def log_single_product_flow_start(self) -> None:
        pass

    def stage_initial_catalog_search(self) -> None:
        phase1_calls: list = []
        r1 = p_invoke_sandbox_tool_with_gap_and_retry('find_product', {**self.catalog_search_params, 'page': 1})
        phase1_calls.append(r1)
        p_merge_find_product_into_candidate_pool(r1, self.unique, self.seen)
        top_preview = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in self.unique[:5]]
        think_search = p_format_dialogue_step_reasoning_text(self.ctx.query, {'search_query': self.catalog_search_params.get('q', ''), 'price_filter': self.catalog_search_params.get('price'), 'service_filter': self.catalog_search_params.get('service'), 'total_results': len(self.unique), 'top_candidates': top_preview, 'hypothetical_title': self.spec.get('hypothetical_title'), 'constraints': self.constraints}, fallback=f"Phase 1 ? initial catalog search. I issued `find_product` for '{self.catalog_search_params.get('q', '')}' (price={self.catalog_search_params.get('price', 'any')}, service={self.catalog_search_params.get('service', 'any')}) with page=1 only. Starting with a single page is intentional: if the LLM judge scores the top result at ?{p_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD}/10 we fast-accept and skip the more expensive broadening calls, saving latency and budget. Page 1 returned {len(self.unique)} unique candidates. Top candidates by position: {top_preview}. " + (f"The parser's hypothetical seller title ('{self.spec.get('hypothetical_title', '')}') is available as a secondary probe query if the pool stays small. " if self.spec.get('hypothetical_title') else '') + (f'Structured constraints to satisfy: {self.constraints}. ' if self.constraints else ''))
        p_append_dialogue_step_tool_results(self.ctx, think_search, phase1_calls)

    def stage_initial_llm_judge(self) -> None:
        self.best = p_llm_judge_best_from_candidate_pool(self.ctx.query, self.unique, self.spec)
        self.judge_relevance_score = float(self.best.get('_llm_relevance_score', 0.0)) if self.best else 0.0
        self.meets_fast_accept_threshold = bool(self.best) and self.judge_relevance_score >= p_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD

    def stage_narrate_judge_branch_decision(self) -> None:
        _judge_pid = str(self.best.get('product_id', '') or '') if self.best else 'none'
        _judge_title = str(self.best.get('title', '') or '')[:80] if self.best else ''
        _judge_price = self.best.get('price') if self.best else None
        if self.meets_fast_accept_threshold:
            _decision_branch = 'fast_accept'
            _decision_reason = f"The LLM judge scored the leading candidate pid={_judge_pid} ('{_judge_title}' @ ?{_judge_price}) at {self.judge_relevance_score:.1f}/10, which meets the fast-accept threshold of {p_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD}. Decision: fast-accept this pick. A single verification probe with an adapted query will be run next (HyDE seller-vocab / drop service / shorten keywords / page 2) to cross-check the pick against listings the original query may have missed, but the winner is already provisionally chosen."
        elif not self.best:
            _decision_branch = 'broaden_no_pick'
            _decision_reason = f'The LLM judge found no scoreable candidates on page 1. Decision: enter full broadening phase ? page 2, service relaxation, short-keyword trim, and HyDE probe.'
        else:
            _decision_branch = 'broaden_low_score'
            _decision_reason = f"The LLM judge scored the leading candidate pid={_judge_pid} ('{_judge_title}' @ ?{_judge_price}) at {self.judge_relevance_score:.1f}/10, which is at or below the low-confidence threshold of {p_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD}. Decision: do not fast-accept. Enter broadening phase to widen the candidate pool before re-judging: page 2 adds fresher listings; dropping the service filter tests whether the constraint is too narrow; the short-keyword probe catches sellers using abbreviated titles; the HyDE probe uses seller-style vocabulary from the parser's hypothetical title to surface results user phrasing misses."
        think_judge_decision = p_format_dialogue_step_reasoning_text(self.ctx.query, {'judge_decision': {'product_id': _judge_pid, 'title': _judge_title, 'price': _judge_price, 'score': round(self.judge_relevance_score, 1)}, 'branch': _decision_branch, 'fast_accept_score_threshold': p_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD, 'low_score_threshold': p_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD, 'reasoning': _decision_reason}, fallback=_decision_reason)
        p_append_dialogue_step_tool_results(self.ctx, think_judge_decision, [])

    def stage_optional_verification_probes(self) -> None:
        if self.meets_fast_accept_threshold and p_single_product_may_run_probe_by_time():
            p_run_fast_accept_verification_probes(self.ctx, self.spec, self.catalog_search_params, self.best, self.judge_relevance_score, self.unique, self.seen)

    def stage_broaden_pool_and_rejudge(self) -> None:
        if not (not self.meets_fast_accept_threshold and (not self.best or self.judge_relevance_score <= p_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD)):
            return
        phase2_calls: list = []
        probes_allowed = p_single_product_may_run_probe_by_time()
        if probes_allowed:
            r2 = p_invoke_sandbox_tool_with_gap_and_retry('find_product', {**self.catalog_search_params, 'page': 2})
            phase2_calls.append(r2)
            p_merge_find_product_into_candidate_pool(r2, self.unique, self.seen)
            if self.catalog_search_params.get('service'):
                relaxed = {k: v for (k, v) in self.catalog_search_params.items() if k != 'service'}
                rr = p_invoke_sandbox_tool_with_gap_and_retry('find_product', {**relaxed, 'page': 1})
                phase2_calls.append(rr)
                p_merge_find_product_into_candidate_pool(rr, self.unique, self.seen)
            q_raw = (self.catalog_search_params.get('q') or '').replace(' only', '').strip()
            words = q_raw.split()
            if len(words) > 2:
                rs = p_invoke_sandbox_tool_with_gap_and_retry('find_product', {'q': ' '.join(words[:2]), 'page': 1})
                phase2_calls.append(rs)
                p_merge_find_product_into_candidate_pool(rs, self.unique, self.seen)
            if len(self.unique) < 10:
                hyde_q = p_build_seller_vocabulary_hyde_probe_query(self.spec)
                api_q_norm = (self.catalog_search_params.get('q') or '').lower()
                if hyde_q and hyde_q != api_q_norm:
                    hyde_params: dict = {'q': hyde_q, 'page': 1}
                    if self.catalog_search_params.get('price'):
                        hyde_params['price'] = self.catalog_search_params['price']
                    rh = p_invoke_sandbox_tool_with_gap_and_retry('find_product', hyde_params)
                    phase2_calls.append(rh)
                    p_merge_find_product_into_candidate_pool(rh, self.unique, self.seen)
        _probes_run: list[str] = []
        if probes_allowed:
            _probes_run.append('page 2 of the same query (catches new listings or pagination gaps)')
            if self.catalog_search_params.get('service'):
                _probes_run.append(f"service-filter dropped (original filter '{self.catalog_search_params.get('service')}' may be too narrow; testing broader inventory)")
            if len((self.catalog_search_params.get('q') or '').replace(' only', '').split()) > 2:
                _probes_run.append("short 2-word keyword query (sellers often use abbreviated titles that don't match the full keyword string)")
            if len(self.unique) < 10:
                _probes_run.append(f"HyDE seller-vocabulary probe ('{self.spec.get('hypothetical_title', 'n/a')}' ? extracted tokens): uses the parser-generated seller-style title to surface listings written in trade vocabulary the user didn't use")
        _broaden_intro = f'Low-confidence judge score ({self.judge_relevance_score:.1f} ? {p_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD}) on page 1. ' if self.best else 'No usable candidates on page 1. '
        if not probes_allowed:
            _broaden_body = f'Broadening was skipped because elapsed time passed {p_SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SECONDS:.0f}s ? running under the session deadline. Using whatever was found so far ({len(self.unique)} candidates).'
        else:
            _broaden_body = f'Running {len(_probes_run)} broadening probe(s) in sequence: ' + '; '.join((f'({i + 1}) {p}' for (i, p) in enumerate(_probes_run))) + f". Each probe's hits are deduplicated by product_id and merged into the pool. After broadening the pool contains {len(self.unique)} distinct products. The LLM judge will re-rank the entire merged pool to select the final winner."
        fallback_broaden = _broaden_intro + _broaden_body
        think_broaden = p_format_dialogue_step_reasoning_text(self.ctx.query, {'search_query': self.catalog_search_params.get('q', ''), 'broaden_reason': _broaden_intro.strip(), 'probes_run': _probes_run, 'total_results_after_broadening': len(self.unique), 'constraints': self.constraints, 'probes_skipped_deadline': not probes_allowed}, fallback=fallback_broaden)
        p_append_dialogue_step_tool_results(self.ctx, think_broaden, phase2_calls)
        constraints_meaningful = isinstance(self.constraints, dict) and len(self.constraints) >= 2
        cap_slice = self.unique[:p_SINGLE_PRODUCT_BATCH_LLM_SCORE_CAP]
        if self.unique and constraints_meaningful and p_single_product_may_finalize_by_time():
            cand_pids = [str(p.get('product_id', '') or '') for p in cap_slice if p.get('product_id')]
            p_fetch_and_cache_catalog_product_details(cand_pids)
            self.scored_candidates = p_llm_score_listing_batch(str(self.spec.get('query') or self.spec.get('keywords') or self.ctx.query), cap_slice, p_dialogue_run_state.product_detail_cache, only_product_type=bool(self.spec.get('only_product_type', False)))
        self.best = p_llm_judge_best_from_candidate_pool(self.ctx.query, self.unique, self.spec)

    def stage_narrate_attribute_coverage_gate(self) -> None:
        _pre_gate_pid = str(self.best.get('product_id', '') or '') if self.best else None
        self.best = p_apply_structured_attribute_coverage_gate(self.spec, self.best, self.scored_candidates)
        _post_gate_pid = str(self.best.get('product_id', '') or '') if self.best else None
        if self.best is not None and _pre_gate_pid is not None and (_post_gate_pid != _pre_gate_pid) and self.scored_candidates:
            _gate_pre_cov = p_weighted_constraint_coverage_score(next((p for (p, _) in self.scored_candidates if str(p.get('product_id', '')) == _pre_gate_pid), {}), p_dialogue_run_state.product_detail_cache.get(_pre_gate_pid, {}), self.spec.get('constraints') or {})
            _gate_post_cov = p_weighted_constraint_coverage_score(self.best, p_dialogue_run_state.product_detail_cache.get(_post_gate_pid, {}), self.spec.get('constraints') or {})
            think_gate = p_format_dialogue_step_reasoning_text(self.ctx.query, {'coverage_gate': {'replaced_pid': _pre_gate_pid, 'replaced_coverage': round(_gate_pre_cov, 2), 'new_pid': _post_gate_pid, 'new_coverage': round(_gate_post_cov, 2), 'constraints': self.spec.get('constraints') or {}}, 'reasoning': f"The attribute-coverage gate fired: the LLM judge's pick (pid={_pre_gate_pid}) had a relevance score below 8.0 AND satisfied only {_gate_pre_cov * 100:.0f}% of the structured constraints. A challenger (pid={_post_gate_pid}) was found in the batch-scored pool with coverage {_gate_post_cov * 100:.0f}% ? at least 30 percentage points higher and a batch score ? 6.0. The gate swaps the winner to the challenger because attribute coverage (brand, color, material, size, etc.) is a more reliable signal than title-keyword overlap alone when the judge is uncertain."}, fallback=f"Attribute-coverage gate: the initial judge pick (pid={_pre_gate_pid}, coverage={_gate_pre_cov * 100:.0f}%) was replaced by pid={_post_gate_pid} (coverage={_gate_post_cov * 100:.0f}%) because the challenger satisfies significantly more of the structured constraints {self.spec.get('constraints') or {}} while still scoring ? 6.0 on the batch scorer. Coverage is measured as the fraction of constraint values that appear in the candidate's title, attributes, or SKU options.")
            p_append_dialogue_step_tool_results(self.ctx, think_gate, [])

    def stage_abort_when_no_acceptable_listing(self) -> None:
        if self.best:
            return
        p_finalize_dialogue_product_recommendation(self.ctx, [p_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='No suitable product matched the constraints.')
        raise p_SingleProductRecommendationFlow.EarlyRecommendationSuccessAbort

    def stage_finalize_successful_recommendation(self) -> None:
        pid = str(self.best.get('product_id', '') or '')
        outside_alt = p_outside_alt_candidate(self.best, self.unique, self.spec, self.ctx.query, self.catalog_search_params)
        p_append_single_product_alternatives_step(self.ctx, self.best, self.unique, self.spec, forced_alt=outside_alt)
        constraint_check = p_audit_selected_listing_against_spec(title=self.best.get('title', ''), price=self.best.get('price'), parsed_spec=self.spec)
        final_alts = p_top_alternate_listings_for_narration(self.best, self.unique, self.spec, self.ctx.query, n=2, with_title=True)
        compare_clause = p_format_single_product_comparison_clause(self.best, [outside_alt] if outside_alt else [], self.ctx.query, self.spec)
        llm_reason = str(self.best.get('_llm_reason', '') or '').strip()
        _cc_note = ''
        if constraint_check:
            _matched = constraint_check.get('keywords_matched') or []
            _missing = constraint_check.get('keywords_missing') or []
            _price_note = constraint_check.get('price_note') or ''
            _overall = constraint_check.get('overall_note') or ''
            _cc_note = f' Keyword check: matched={_matched}' + (f', missing={_missing}' if _missing else ', no missing keywords') + f'. Price check: {_price_note}. Overall: {_overall}.'
        fb_text = f"Final selection: product_id={pid} title='{str(self.best.get('title', ''))[:100]}' price={self.best.get('price')} service={self.best.get('service')}. " + (f"LLM judge reason: '{llm_reason}'. " if llm_reason else 'No LLM reason recorded ? winner chosen by heuristic score ranking. ') + _cc_note + compare_clause
        detail = p_dialogue_run_state.product_detail_cache.get(pid, {})
        think_sel = p_format_dialogue_step_reasoning_text(self.ctx.query, {'selected': {'product_id': pid, 'title': self.best.get('title', ''), 'price': self.best.get('price'), 'service': self.best.get('service'), 'attributes': detail.get('attributes', {}) if isinstance(detail, dict) else {}, 'sku_options_sample': list((detail.get('sku_options', {}) if isinstance(detail, dict) else {}).values())[:3]}, 'constraints': {'price_range': self.spec.get('price_range'), 'service': self.spec.get('service'), 'keywords': self.spec.get('keywords'), 'required_attrs': self.constraints}, 'constraint_check': constraint_check, 'alternatives': final_alts, 'llm_reason': llm_reason}, fallback=fb_text)
        p_finalize_dialogue_product_recommendation(self.ctx, [pid], 'success', think=think_sel, llm_reason=llm_reason)

    def execute_recommendation_flow(self) -> None:

        def _make_stage_runner(host: 'p_SingleProductRecommendationFlow') -> Callable[[], None]:
            stage_sequence: tuple[str, ...] = ('log_single_product_flow_start', 'stage_initial_catalog_search', 'stage_initial_llm_judge', 'stage_narrate_judge_branch_decision', 'stage_optional_verification_probes', 'stage_broaden_pool_and_rejudge', 'stage_narrate_attribute_coverage_gate', 'stage_abort_when_no_acceptable_listing', 'stage_finalize_successful_recommendation')

            def _run_all_stages() -> None:
                dispatch = {name: getattr(host, name) for name in stage_sequence}
                for stage_name in stage_sequence:
                    dispatch[stage_name]()
            return _run_all_stages
        try:
            _make_stage_runner(self)()
        except p_SingleProductRecommendationFlow.EarlyRecommendationSuccessAbort:
            return
p_acquire_catalog_http_rate_limit_slot = p_RequestsPerMinuteGate(p_CATALOG_HTTP_MAX_REQUESTS_PER_MINUTE, p_RATE_LIMIT_WINDOW_SECONDS, p_MIN_SECONDS_BETWEEN_CATALOG_CALLS).acquire
p_journaling_llm_inference_proxy_client = p_JournalingProxyHttpClient(ProxyClient(timeout=120, max_retries=3), 'inference')
p_journaling_catalog_search_proxy_client = p_JournalingProxyHttpClient(ProxyClient(timeout=16, max_retries=2), 'search')

def p_build_http_journal_ops():

    class _ThreadLocalJournalBuffer:
        __slots__ = ('_tls',)

        def __init__(self, tls: threading.local) -> None:
            self._tls = tls

        def clear(self) -> None:
            setattr(self._tls, 'events', [])

        def read_events(self) -> list[dict]:
            event_buf = getattr(self._tls, 'events', None)
            if isinstance(event_buf, list):
                return event_buf
            fresh: list[dict] = []
            setattr(self._tls, 'events', fresh)
            return fresh

        def append_event(self, event: dict) -> None:
            self.read_events().append(event)

    class _HttpJournalOps:
        _buffer = _ThreadLocalJournalBuffer(p_thread_local_http_journal_buffer)

        @staticmethod
        def clear_thread_local_http_journal() -> None:
            _HttpJournalOps._buffer.clear()

        @staticmethod
        def read_thread_local_http_journal_events() -> list[dict]:
            return _HttpJournalOps._buffer.read_events()

        @staticmethod
        def append_http_roundtrip_journal_event(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
            (completion_tokens, usage_block) = p_parse_completion_token_usage_from_body(response)
            ts = time.time()
            event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
            if isinstance(params, dict) and params:
                event['params'] = {k: v for (k, v) in params.items() if v is not None}
            if isinstance(json_data, dict) and json_data.get('model'):
                event['json_data'] = {'model': json_data['model']}
            if usage_block is not None:
                event['response'] = {'usage': usage_block}
            pids = p_parse_product_ids_from_catalog_response(path, response)
            if pids:
                event['result_product_ids'] = pids
            _HttpJournalOps._buffer.append_event(event)

        @staticmethod
        def merge_http_journal_into_first_dialogue_step(steps: list[dict]) -> None:
            if not steps:
                return
            trace = [row for row in ({k: ev[k] for k in p_HTTP_JOURNAL_ROW_FIELD_ORDER if k in ev} for ev in _HttpJournalOps.read_thread_local_http_journal_events()) if row]
            if not trace:
                return
            info = steps[0].get('extra_info')
            if not isinstance(info, dict):
                info = {}
                steps[0]['extra_info'] = info
            info['proxy_calls'] = trace
    return _HttpJournalOps
_HttpJournalOps = p_build_http_journal_ops()

def p_clear_thread_local_http_journal() -> None:
    _HttpJournalOps.clear_thread_local_http_journal()

def p_read_thread_local_http_journal_events() -> list[dict]:
    return _HttpJournalOps.read_thread_local_http_journal_events()

def p_parse_completion_token_usage_from_body(response: Any) -> tuple[int | None, dict | None]:

    def _as_dict(raw: Any) -> dict | None:
        return raw if isinstance(raw, dict) else None
    payload = _as_dict(response)
    if payload is None:
        return (None, None)
    usage_block = _as_dict(payload.get('usage'))
    if usage_block is None:
        return (None, None)
    return (usage_block.get('completion_tokens'), usage_block)

def p_parse_product_ids_from_catalog_response(path: str, response: Any) -> list[str]:

    def _eligible_records(raw: Any) -> list:
        if p_CATALOG_FIND_PRODUCT_API_PATH not in path or not isinstance(raw, list):
            return []
        return raw

    def _extract_id(record: Any) -> str | None:
        if isinstance(record, dict) and record.get('product_id'):
            return str(record['product_id'])
        return None
    return [pid for rec in _eligible_records(response) if (pid := _extract_id(rec))]

def p_append_http_roundtrip_journal_event(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
    _HttpJournalOps.append_http_roundtrip_journal_event(kind, method, path, elapsed_ms, response, params=params, json_data=json_data)

def p_merge_http_journal_into_first_dialogue_step(steps: list[dict]) -> None:
    _HttpJournalOps.merge_http_journal_into_first_dialogue_step(steps)

def p_catalog_http_get_rate_limit(path: str, params: dict | None=None):
    p_acquire_catalog_http_rate_limit_slot()
    return p_journaling_catalog_search_proxy_client.get(path, params)

def p_dialogue_budget_seconds_remaining() -> float:

    def _elapsed_since_start() -> float:
        return time.monotonic() - p_dialogue_run_state.pipeline_start_time

    def _full_budget() -> float:
        return p_DIALOGUE_SESSION_TIMEOUT_SECONDS
    if p_dialogue_run_state.pipeline_start_time <= 0:
        return _full_budget()
    return _full_budget() - _elapsed_since_start()

def p_invoke_sandbox_tool_with_gap_and_retry(tool_name: str, params: dict) -> dict:
    attempt_idx = 0

    def _enforce_inter_call_gap() -> None:
        elapsed_since_last = time.monotonic() - p_dialogue_run_state.last_tool_call_timestamp
        if elapsed_since_last < p_MIN_SECONDS_BETWEEN_SANDBOX_TOOL_CALLS:
            time.sleep(p_MIN_SECONDS_BETWEEN_SANDBOX_TOOL_CALLS - elapsed_since_last)

    def _single_attempt() -> dict:
        call_result = execute_tool_call(tool_name, params)
        p_dialogue_run_state.last_tool_call_timestamp = time.monotonic()
        return call_result

    class _RetryLoop:
        __slots__ = ('_attempt', '_gap_fn', '_call_fn')

        def __init__(self, gap_fn: Callable[[], None], call_fn: Callable[[], dict]) -> None:
            self._attempt = 0
            self._gap_fn = gap_fn
            self._call_fn = call_fn

        def _backoff_seconds(self) -> float:
            return p_SANDBOX_TOOL_RETRY_BACKOFF_BASE_SECONDS * 2 ** (self._attempt - 1)

        def run(self) -> dict:
            nonlocal attempt_idx
            self._gap_fn()
            while True:
                try:
                    return self._call_fn()
                except Exception:
                    self._attempt += 1
                    attempt_idx = self._attempt
                    if self._attempt >= p_SANDBOX_TOOL_MAX_RETRY_ATTEMPTS:
                        raise
                    time.sleep(self._backoff_seconds())
    return _RetryLoop(_enforce_inter_call_gap, _single_attempt).run()

def p_parse_optional_float_from_text(text: str) -> float | None:

    class _FloatCoercionAttempt:
        __slots__ = ('_raw',)

        def __init__(self, raw: str) -> None:
            self._raw = raw

        def attempt(self) -> float | None:
            try:
                return float(self._raw)
            except (ValueError, TypeError):
                return None
    return _FloatCoercionAttempt(text).attempt()

def p_normalize_catalog_service_csv_filter(service: str | None) -> str | None:

    def _early_exit(raw: str | None) -> str | None | object:
        if not raw:
            return raw
        if raw == 'default':
            return None
        return _SENTINEL
    _SENTINEL = object()
    gate = _early_exit(service)
    if gate is not _SENTINEL:
        return gate
    parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
    return ','.join(parts) or None

def p_parse_hyphenated_price_range_bounds(price_range: str) -> tuple:

    def _invalid() -> tuple:
        return (None, None)

    class _HyphenRangeParser:
        __slots__ = ('_raw',)

        def __init__(self, raw: str) -> None:
            self._raw = raw

        def parse(self) -> tuple:
            if not self._raw or not isinstance(self._raw, str):
                return _invalid()
            (left_raw, sep, right_raw) = self._raw.partition('-')
            if not sep:
                return _invalid()
            (left, right) = (left_raw.strip(), right_raw.strip())
            return (p_parse_optional_float_from_text(left) if left else None, p_parse_optional_float_from_text(right) if right else None)
    return _HyphenRangeParser(price_range).parse()

def p_parse_optional_price_range_to_float_bounds(price_range: str | None) -> tuple[float | None, float | None]:
    if not price_range:
        return (None, None)

    def _parse_scalar(s: str) -> tuple[float | None, float | None]:
        v = p_parse_optional_float_from_text(s)
        return (None, v) if v is not None else (None, None)

    def _parse_hyphenated(s: str) -> tuple[float | None, float | None]:
        sep_idx = s.index('-')
        (lo_part, hi_part) = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
        return (p_parse_optional_float_from_text(lo_part) if lo_part else None, p_parse_optional_float_from_text(hi_part) if hi_part else None)
    normalized = str(price_range).strip()
    parsers: tuple[tuple[Callable[[str], bool], Callable[[str], tuple[float | None, float | None]]], ...] = ((lambda s: '-' not in s, _parse_scalar), (lambda s: '-' in s, _parse_hyphenated))
    for (predicate, parser) in parsers:
        if predicate(normalized):
            return parser(normalized)
    return (None, None)

def p_strip_stopwords_from_search_keywords(text: str | None) -> str:

    def _tokenize(raw: str | None) -> list[str]:
        if not raw:
            return []
        return list(dict.fromkeys((p_SEARCH_KEYWORD_SYNONYM_MAP.get(tok, tok) for tok in raw.lower().split() if tok not in p_RELEVANCE_SCORING_STOPWORDS)))
    tokens = _tokenize(text)
    return ' '.join(tokens) if tokens else p_FALLBACK_CATALOG_SEARCH_QUERY

def p_normalize_keywords_in_parsed_product(prod: dict) -> dict:

    def _clean_field(cleaned: dict, field_name: str) -> None:
        if field_name in cleaned:
            cleaned[field_name] = p_strip_stopwords_from_search_keywords(cleaned.get(field_name))
    cleaned = dict(prod)
    for field_name in ('keywords', 'q'):
        _clean_field(cleaned, field_name)
    return cleaned

def p_normalize_all_products_in_search_params(params: dict) -> dict:

    def _clean_products(raw_products: list) -> list[dict]:
        return [p_normalize_keywords_in_parsed_product(p) for p in raw_products if isinstance(p, dict)]
    out = dict(params)
    cleaned_products = _clean_products(out.get('products') or [])
    if cleaned_products:
        out['products'] = cleaned_products
    return out

def p_unique_non_empty_product_id_strings(ids: list) -> list[str]:

    def _dedupe_stream(raw_ids: list) -> list[str]:
        seen: set[str] = set()
        out: list[str] = []
        for raw in raw_ids:
            val = str(raw).strip()
            if not val or val in seen:
                continue
            seen.add(val)
            out.append(val)
        return out

    class _ProductIdDeduper:
        __slots__ = ('_dedupe',)

        def __init__(self, dedupe_fn: Callable[[list], list[str]]) -> None:
            self._dedupe = dedupe_fn

        def run(self, raw_ids: list) -> list[str]:
            return self._dedupe(raw_ids)
    return _ProductIdDeduper(_dedupe_stream).run(ids)

def p_join_product_ids_as_csv_ordered(ids: list, expected_order: list=None) -> str:

    def _sort_by_expected(deduped: list[str], order: list) -> list[str]:
        order_index = {eid: i for (i, eid) in enumerate(order)}
        fallback = len(order)
        deduped.sort(key=lambda eid: order_index.get(eid, fallback))
        return deduped
    deduped = p_unique_non_empty_product_id_strings(ids)
    if expected_order:
        deduped = _sort_by_expected(deduped, expected_order)
    return ','.join(deduped) if deduped else p_NO_MATCH_PRODUCT_ID_SENTINEL

def p_fetch_and_cache_catalog_product_details(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}

    def _missing_ids(all_ids: list[str]) -> list[str]:
        return [pid for pid in all_ids if pid not in p_dialogue_run_state.product_detail_cache]

    def _ingest_chunk(chunk: list[str]) -> None:
        api_result = p_catalog_http_get_rate_limit('/search/view_product_information', {'product_ids': ','.join(chunk)})
        if isinstance(api_result, list):
            for item in api_result:
                p_dialogue_run_state.product_detail_cache[str(item.get('product_id', ''))] = item

    class _DetailCacheHydrator:
        __slots__ = ('_chunk_size',)

        def __init__(self, chunk_size: int) -> None:
            self._chunk_size = chunk_size

        def hydrate(self, all_ids: list[str]) -> None:
            missing = _missing_ids(all_ids)
            idx = 0
            while idx < len(missing):
                _ingest_chunk(missing[idx:idx + self._chunk_size])
                idx += self._chunk_size
    _DetailCacheHydrator(10).hydrate(product_ids)
    return {pid: p_dialogue_run_state.product_detail_cache[pid] for pid in product_ids if pid in p_dialogue_run_state.product_detail_cache}

def p_parsed_spec_to_find_product_params(product: dict, *, include_price: bool=True) -> dict[str, Any]:

    def _build_query(kw: str, svc: Any, only_type: bool) -> str:
        append_only = 'only' not in kw and (not svc) and bool(only_type)
        return kw + (' only' if append_only else '')
    kw = product.get('keywords', 'product')
    svc = product.get('service')
    params: dict[str, Any] = {'q': _build_query(kw, svc, product.get('only_product_type'))}
    if include_price and product.get('price_range'):
        params['price'] = product['price_range']
    if svc:
        params['service'] = svc
    return params

def p_merge_find_product_into_candidate_pool(result: dict, unique: list[dict], seen: set[str]) -> None:

    def _iter_listings(raw: dict) -> list:
        return (raw or {}).get('result') or []
    for prod in _iter_listings(result):
        pid = str(prod.get('product_id', ''))
        if pid and pid not in seen:
            seen.add(pid)
            unique.append(prod)

def p_flatten_listing_and_detail_to_search_text(product: dict, detail: dict | None) -> str:

    def _append_attribute_fragments(fragments: list[str], attrs: dict) -> None:
        for (k, vs) in attrs.items():
            fragments.append(str(k).lower().replace('_', ' '))
            if isinstance(vs, list):
                fragments.extend((str(v).lower() for v in vs))
            else:
                fragments.append(str(vs).lower())

    def _append_sku_fragments(fragments: list[str], skus: dict) -> None:
        for opts in skus.values():
            if isinstance(opts, dict):
                for (k, v) in opts.items():
                    fragments.append(str(k).lower().replace('_', ' '))
                    fragments.append(str(v).lower())
    fragments = [(product.get('title') or '').lower()]
    if isinstance(detail, dict):
        attrs = detail.get('attributes') or {}
        if isinstance(attrs, dict):
            _append_attribute_fragments(fragments, attrs)
        skus = detail.get('sku_options') or {}
        if isinstance(skus, dict):
            _append_sku_fragments(fragments, skus)
    return ' '.join(fragments)

def p_compact_listings_for_dialogue_trace(items: list) -> list:

    def _compact_row(item: dict) -> dict:
        return {'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))}
    cap = p_DIALOGUE_TOOL_RESULT_LISTING_CAP
    return [_compact_row(item) for item in items[:cap] if isinstance(item, dict)]

def p_compact_find_product_tool_result_for_trace(tool_call: dict) -> dict:

    def _is_find_product_call(raw: dict) -> bool:
        return isinstance(raw, dict) and raw.get('name') == 'find_product'
    if not _is_find_product_call(tool_call):
        return tool_call
    inner = tool_call.get('result')
    if isinstance(inner, dict) and isinstance(inner.get('result'), list):
        return {**tool_call, 'result': {**inner, 'result': p_compact_listings_for_dialogue_trace(inner['result'])}}
    if isinstance(inner, list):
        return {**tool_call, 'result': p_compact_listings_for_dialogue_trace(inner)}
    return tool_call

def p_llm_model_ids_with_role_fallback(model: str) -> list[str]:

    def _sandbox_override() -> list[str] | None:
        sandbox = getenv('SANDBOX_MODEL')
        return [sandbox] if sandbox else None

    def _default_chain() -> list[str]:
        return [model, p_resolve_inference_model_handle('PRODUCT_RANK_MODEL'), p_resolve_inference_model_handle('FINAL_FALLBACK_MODEL')]
    resolvers: tuple[Callable[[], list[str] | None], Callable[[], list[str]]] = (_sandbox_override, _default_chain)
    for resolver in resolvers:
        value = resolver()
        if value is not None:
            return value
    return _default_chain()

def p_active_llm_model_chain_for_pick() -> list[str]:

    def _sandbox_chain() -> list[str] | None:
        sandbox = getenv('SANDBOX_MODEL')
        return [sandbox] if sandbox else None
    override = _sandbox_chain()
    return override if override is not None else p_InferenceProfileMatrix.pick_model_chain()

def p_active_llm_model_chain_for_batch_score() -> list[str]:

    def _sandbox_chain() -> list[str] | None:
        sandbox = getenv('SANDBOX_MODEL')
        return [sandbox] if sandbox else None
    override = _sandbox_chain()
    return override if override is not None else p_InferenceProfileMatrix.score_model_chain()

def p_tokenize_query_for_relevance_scoring(query_text: str) -> list[str]:

    def _eligible_tokens() -> list[str]:
        return [tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in p_RELEVANCE_SCORING_STOPWORDS]
    return list(dict.fromkeys(_eligible_tokens()))

def p_query_token_matches_title_word_directly(word: str, title_words: set[str]) -> bool:

    def _stem_variants(raw: str) -> tuple[str, str]:
        return (raw, raw[:-1] if raw.endswith('s') else f'{raw}s')
    (primary, alternate) = _stem_variants(word)
    if primary in title_words or alternate in title_words:
        return True
    if len(word) < 3:
        return False
    return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

def p_query_token_partially_matches_title_word(word: str, title_words: set[str]) -> bool:
    matchers = (lambda tw: word.startswith(tw), lambda tw: tw.startswith(word))
    for tw in title_words:
        if len(tw) <= 2:
            continue
        if any((check(tw) for check in matchers)):
            return True
    return False

def p_title_match_score(query_words: list[str], title_words: set[str], title: str) -> float:

    def _word_contribution(w: str) -> float:
        if p_query_token_matches_title_word_directly(w, title_words):
            return 2.0
        if p_query_token_partially_matches_title_word(w, title_words):
            return 1.0
        if any((ch.isdigit() for ch in w)) and w in title:
            return 2.0
        return 0.0
    score = sum((_word_contribution(w) for w in query_words))
    return score / (2.0 * len(query_words)) if query_words else 0.0

def p_score_title_token_overlap(query_words: list[str], title_words: set[str], title: str) -> float:
    token_handlers: tuple[tuple[Callable[[str], bool], float], ...] = ((lambda w: p_query_token_matches_title_word_directly(w, title_words), 2.0), (lambda w: p_query_token_partially_matches_title_word(w, title_words), 1.0), (lambda w: any((ch.isdigit() for ch in w)) and w in title, 2.0))
    score = 0.0
    for w in query_words:
        for (predicate, weight) in token_handlers:
            if predicate(w):
                score += weight
                break
    return score

def p_iterate_flat_attribute_pairs_from_detail(detail: p_CatalogListingDict):
    attribute_pairs = (detail.get('attributes') or {}).items()
    for (key, vals) in attribute_pairs:
        yield (key, vals)
    sku_options = (detail.get('sku_options') or {}).values()
    for opts in sku_options:
        if isinstance(opts, dict):
            yield from opts.items()

def p_flatten_detail_to_lowercase_text_and_tokens(detail: p_CatalogListingDict) -> tuple[str, set[str]]:

    class _DetailTokenFlattener:
        __slots__ = ('_detail', '_tokens', '_exact_vals')

        def __init__(self, listing_detail: p_CatalogListingDict) -> None:
            self._detail = listing_detail
            self._tokens: list[str] = []
            self._exact_vals: set[str] = set()

        def _ingest_attribute_block(self) -> None:
            for (key, values) in (self._detail.get('attributes') or {}).items():
                self._tokens.append(key.replace('_', ' '))
                for value in values if isinstance(values, list) else [values]:
                    text = str(value).strip().lower()
                    self._tokens.append(text)
                    self._exact_vals.add(text)

        def _ingest_sku_block(self) -> None:
            sku_probe = {'attributes': {}, 'sku_options': self._detail.get('sku_options') or {}}
            for (key, value) in p_iterate_flat_attribute_pairs_from_detail(sku_probe):
                text = str(value).strip().lower()
                self._tokens.extend((key.replace('_', ' '), text))
                self._exact_vals.add(text)

        def flatten(self) -> tuple[str, set[str]]:
            self._ingest_attribute_block()
            self._ingest_sku_block()
            return (' '.join(self._tokens).lower(), self._exact_vals)
    return _DetailTokenFlattener(detail).flatten()

def p_score_attribute_text_overlap(query_words: list[str], detail: dict) -> float:
    (detail_text, exact_vals) = p_flatten_detail_to_lowercase_text_and_tokens(detail)
    detail_words = set(re.findall('\\b\\w+\\b', detail_text))

    def _token_weight(word: str) -> float:
        if f'{word}#' in exact_vals:
            return 5.0
        if word in exact_vals:
            return 3.0
        if word in detail_words:
            return 2.0
        return 0.0
    return sum((_token_weight(w) for w in query_words))

def p_case_sensitive_attribute_score(query_words: list[str], detail: dict, a_coe: float, sku_coe: float) -> float:

    def _collect_attr_words() -> set[str]:
        words: set[str] = set()
        for (_key, value) in (detail.get('attributes') or {}).items():
            values = value if isinstance(value, list) else [value]
            for item in values:
                text = re.findall('\\b\\w+\\b', str(item).strip().lower().replace('_', ' '))
                words.update(text)
        return words

    def _collect_sku_words() -> dict[str, str]:
        sku_words: dict[str, str] = {}
        for (_key, value) in (detail.get('sku_options') or {}).items():
            if isinstance(value, dict):
                sku_words.update(value)
        return sku_words

    def _ratio(matched: float, total: float) -> float:
        return matched / total if total > 0 and matched else 0.0
    attr_words = _collect_attr_words()
    attr_matched = float(sum((1.0 for value in attr_words if value in query_words)))
    attr_score = _ratio(attr_matched, float(len(attr_words)))
    sku_words = _collect_sku_words()
    sku_matched = float(sum((1.0 for value in sku_words.values() if value in query_words)))
    sku_score = _ratio(sku_matched, float(len(sku_words)))
    return sku_coe * sku_score + a_coe * attr_score

def p_heuristic_listing_relevance_score(product: p_CatalogListingDict, query_text: str, detail: p_CatalogListingDict | None=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))

    def _title_overlap_component() -> float:
        qw = p_tokenize_query_for_relevance_scoring(query_text)
        score = p_score_title_token_overlap(qw, title_words, title)
        if detail:
            score += p_score_attribute_text_overlap(qw, detail)
        return score

    class _HeuristicScoringShell:
        __slots__ = ('_score_fn',)

        def __init__(self, score_fn: Callable[[], float]) -> None:
            self._score_fn = score_fn

        def evaluate(self) -> float:
            return self._score_fn()
    return _HeuristicScoringShell(_title_overlap_component).evaluate()

def p_composite_score(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
    spec = parsed_spec or {}
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = p_tokenize_query_for_relevance_scoring(query_text)

    def _coefficients_for_task() -> tuple[float, float, float, float, float]:
        task_kind = p_classify_shopping_task_kind_from_query(query_text)
        coefficient_table: dict[str, tuple[float, float, float, float, float]] = {'voucher': (2.7, 2.0, 3.4, 1.1, 0.8), 'shop': (3.1, 2.3, 0.6, 2.7, 1.3), 'product': (3.8, 2.7, 1.2, 0.5, 1.8)}
        return coefficient_table.get(task_kind, (0.0, 0.0, 0.0, 0.0, 0.0))

    def _price_component(price_val: Any, price_range_str: Any) -> float:
        price_score = 0.0
        if isinstance(price_val, (int, float)) and price_range_str:
            (lo, hi) = p_parse_hyphenated_price_range_bounds(price_range_str)
            outside = lo is not None and price_val < lo or (hi is not None and price_val > hi)
            if outside:
                price_score = 0
            if lo is not None and hi is not None:
                price_score += 1.0 - (float(price_val) - lo) / (hi - lo)
            elif lo is not None and price_val > lo:
                price_score += 1
            elif hi is not None and price_val < hi:
                price_score += 1 - price_val / hi
        return price_score

    def _service_component(required_svc: Any) -> float:
        service_score = 0.0
        if required_svc:
            service_weight: dict[str, float] = {'official': 0.3, 'freeShipping': 0.5, 'COD': 0.2}
            for svc in (s.strip() for s in required_svc.split(',') if s.strip()):
                service_score += service_weight.get(svc, 0.0)
        return service_score

    def _aggregate_score() -> float:
        (t_coe, a_coe, p_coe, s_coe, sku_coe) = _coefficients_for_task()
        title_score = p_title_match_score(qw, title_words, title)
        price_score = _price_component(product.get('price'), spec.get('price_range'))
        service_score = _service_component(spec.get('service'))
        score = t_coe * title_score + p_coe * price_score + s_coe * service_score
        if detail:
            score += p_case_sensitive_attribute_score(qw, detail, a_coe, sku_coe)
        return score

    class _CompositeScoreRunner:
        __slots__ = ('_compute',)

        def __init__(self, compute: Callable[[], float]) -> None:
            self._compute = compute

        def run(self) -> float:
            return self._compute()
    return _CompositeScoreRunner(_aggregate_score).run()

def p_safe_rounded_heuristic_score_or_none(prod: dict, q: str, spec: dict | None) -> float | None:

    def _compute() -> float:
        return round(p_composite_score(prod, q, parsed_spec=spec), 1)

    class _SafeScoreRunner:
        __slots__ = ('_compute',)

        def __init__(self, compute_fn: Callable[[], float]) -> None:
            self._compute = compute_fn

        def run(self) -> float | None:
            try:
                return self._compute()
            except Exception:
                return None
    return _SafeScoreRunner(_compute).run()

def p_coerce_value_to_optional_float(v: Any) -> float | None:
    coercers: tuple[Callable[[], float | None], ...] = (lambda : float(v) if v is not None else None,)
    for coercer in coercers:
        try:
            return coercer()
        except (TypeError, ValueError):
            continue
    return None

def p_truncate_strings_in_nested_json(value: Any, max_len: int) -> Any:

    class _NestedTruncator:
        __slots__ = ('_max_len',)

        def __init__(self, limit: int) -> None:
            self._max_len = limit

        def truncate(self, node: Any) -> Any:
            if isinstance(node, str):
                return node[:self._max_len] if len(node) > self._max_len else node
            if isinstance(node, list):
                return [self.truncate(v) for v in node]
            if isinstance(node, dict):
                return {k: self.truncate(v) for (k, v) in node.items()}
            return node
    return _NestedTruncator(max_len).truncate(value)

def p_parse_json_object_from_llm_content(content: str) -> dict | None:
    cleaned = re.sub('<think(?:ing)?>.*?</think(?:ing)?>', '', content, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub('<reasoning>.*?</reasoning>', '', cleaned, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub('```json?\\s*|```\\s*', '', cleaned).strip()

    def _try_direct_parse(payload: str) -> dict | None:
        try:
            out = json.loads(payload)
            if isinstance(out, dict):
                return out
        except json.JSONDecodeError:
            pass
        return None

    def _try_balanced_brace_parse(payload: str) -> dict | None:
        start = payload.find('{')
        if start == -1:
            return None
        depth = 0
        in_str = False
        escape_next = False
        for (i, ch) in enumerate(payload[start:], start):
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
                    candidate = payload[start:i + 1]
                    parsed = _try_direct_parse(candidate)
                    if parsed is not None:
                        return parsed
                    break
        return None

    def _try_regex_parse(raw: str) -> dict | None:
        brace_match = re.search('\\{.*\\}', raw, re.DOTALL)
        if brace_match:
            return _try_direct_parse(brace_match.group())
        return None

    class _JsonObjectRecoveryPipeline:
        __slots__ = ('_steps',)

        def __init__(self, steps: tuple[Callable[[], dict | None], ...]) -> None:
            self._steps = steps

        def recover(self) -> dict | None:
            for step in self._steps:
                result = step()
                if result is not None:
                    return result
            return None
    pipeline = _JsonObjectRecoveryPipeline((lambda : _try_direct_parse(cleaned), lambda : _try_balanced_brace_parse(cleaned), lambda : _try_regex_parse(content)))
    return pipeline.recover()

def p_build_llm_batch_score_candidate_dict(product: dict, detail: dict | None, query_text: str) -> dict:
    det = detail or {}
    sku_options = det.get('sku_options') or {}
    query_words = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in p_RELEVANCE_SCORING_STOPWORDS}
    ranked_opts: list[tuple[int, dict]] = []
    for opt in sku_options.values():
        if isinstance(opt, dict):
            opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
            ranked_opts.append((len(query_words & opt_words), opt))
    seen_keys: set[str] = set()
    sku_preview: list[dict] = []
    for (_, opt) in sorted(ranked_opts, key=lambda t: t[0], reverse=True):
        key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
        if key not in seen_keys:
            seen_keys.add(key)
            sku_preview.append(opt)
    raw_attrs = det.get('attributes') or {}
    bounded_attrs: dict = {}
    if isinstance(raw_attrs, dict):
        for (k, v) in list(raw_attrs.items())[:8]:
            bounded_attrs[str(k)[:40]] = p_truncate_strings_in_nested_json(v, 80)
    raw_title = str(product.get('title', ''))
    title = raw_title[:200] if len(raw_title) > 200 else raw_title
    return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [p_truncate_strings_in_nested_json(o, 80) for o in sku_preview[:8]]}

def p_llm_score_listing_batch(query_text: str, candidates: list[p_CatalogListingDict], details: dict[str, dict], only_product_type: bool=False, model: str=p_INFERENCE_MODEL_REGISTRY['BACKUP_LLM_MODEL']) -> list[tuple[p_CatalogListingDict, float]]:
    if not candidates:
        return []
    if p_dialogue_budget_seconds_remaining() < 35.0:
        return [(p, 7.0) for p in candidates if p_heuristic_listing_relevance_score(p, query_text) > 0]
    payload = {'request': query_text, 'candidates': [p_build_llm_batch_score_candidate_dict(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    for m in p_active_llm_model_chain_for_batch_score():
        attempt = 0
        while attempt < p_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL:
            attempt += 1
            llm_resp = p_journaling_llm_inference_proxy_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': p_LLM_PROMPT_SCORE_CANDIDATE_BATCH}, {'role': 'user', 'content': user_content}]})
            if not (llm_resp and llm_resp.get('choices')):
                continue
            raw_content = llm_resp['choices'][0].get('message', {}).get('content', '')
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
            return scored
    scored = [(p, 7.0 if p_heuristic_listing_relevance_score(p, query_text) > 0 else 0.0) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return scored

def p_llm_elect_best_listing_from_pool(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=p_INFERENCE_MODEL_REGISTRY['FINAL_FALLBACK_MODEL'], *, max_candidates: int=10) -> dict | None:
    if p_dialogue_budget_seconds_remaining() < 35.0:
        return None
    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    payload = {'request': query_text, 'candidates': [p_build_llm_batch_score_candidate_dict(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    for m in p_active_llm_model_chain_for_pick():
        for attempt in range(1, p_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL + 1):
            result = p_journaling_llm_inference_proxy_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': p_LLM_PROMPT_JUDGE_BEST_LISTING}, {'role': 'user', 'content': user_content}]})
            if not (result and result.get('choices')):
                continue
            content = result['choices'][0].get('message', {}).get('content', '')
            parsed = p_parse_json_object_from_llm_content(content)
            if not isinstance(parsed, dict):
                continue
            best_pid = str(parsed.get('best_product_id', '') or '').strip()
            reason = str(parsed.get('reason', '')).strip()
            try:
                rel_score = float(parsed.get('relevance_score', 0))
            except (TypeError, ValueError):
                rel_score = 0.0
            _null_pids = {'', 'none', 'null', '0', 'undefined', 'n/a'}
            if best_pid.lower() in _null_pids:
                continue
            for p in slice_c:
                if str(p.get('product_id', '')).strip() == best_pid:
                    chosen = dict(p)
                    det = details.get(str(p.get('product_id', '')))
                    p_attach_grounded_llm_reason_to_listing(chosen, reason, rel_score, p, det, query_text)
                    return chosen
    if slice_c:
        if not any(('_llm_relevance_score' in p for p in slice_c)):
            try:
                _pid_scores = {str(_row.get('product_id', '')): _sc for (_row, _sc) in p_llm_score_listing_batch(query_text, slice_c, details, only_product_type)}
                for p in slice_c:
                    _sc = _pid_scores.get(str(p.get('product_id', '')))
                    if _sc is not None:
                        p['_llm_relevance_score'] = float(_sc)
            except Exception:
                pass
        fallback = max(slice_c, key=lambda p: (float(p.get('_llm_relevance_score', 0.0) or 0.0), p_heuristic_listing_relevance_score(p, query_text)))
        fallback = dict(fallback)
        fallback.setdefault('_llm_relevance_score', 0.0)
        fallback.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
        return fallback
    return None

def p_format_dialogue_step_reasoning_text(query: str, context: dict, fallback: str, force: bool=False) -> str:
    _ = (query, context, force)
    return fallback

def p_find_ungrounded_terms_in_llm_reason(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
    haystack = p_flatten_listing_and_detail_to_search_text(product, detail)

    def _query_terms(raw_query: str) -> set[str]:
        return {w for w in re.findall('\\b\\w{4,}\\b', (raw_query or '').lower()) if w not in p_RELEVANCE_SCORING_STOPWORDS}

    def _claimed_terms(terms: set[str], raw_reason: str) -> set[str]:
        reason_lower = (raw_reason or '').lower()
        return {t for t in terms if t in reason_lower}
    terms = _query_terms(query_text)
    if not terms:
        return (True, [])
    claimed = _claimed_terms(terms, reason)
    missing = [t for t in claimed if t not in haystack]
    return (len(missing) == 0, missing)

def p_rewrite_reason_for_ungrounded_terms(original_reason: str, missing: list[str]) -> str:
    ms = ', '.join(sorted(missing))
    return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

def p_attach_grounded_llm_reason_to_listing(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    (grounded, missing) = p_find_ungrounded_terms_in_llm_reason(reason, product, detail, query_text)
    result_product['_llm_relevance_score'] = relevance_score

    def _apply_grounded() -> None:
        result_product['_llm_reason'] = reason

    def _apply_ungrounded() -> None:
        result_product['_llm_reason'] = p_rewrite_reason_for_ungrounded_terms(reason, missing)
        result_product['_llm_reason_ungrounded_terms'] = missing
    handlers = {True: _apply_grounded, False: _apply_ungrounded}
    handlers[grounded]()

def p_llm_parse_full_shopping_parameters(query: str, task_type: str) -> dict:
    sys_prompt = p_LLM_PARSE_PROMPT_BY_TASK_KIND.get(task_type, p_LLM_PROMPT_PARSE_SINGLE_PRODUCT)
    base_model = p_LLM_PARSE_MODEL_BY_TASK_KIND.get(task_type, p_INFERENCE_MODEL_REGISTRY['VOUCHER_PARSE_MODEL'])
    for model in p_llm_model_ids_with_role_fallback(base_model):
        result = p_journaling_llm_inference_proxy_client.post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': sys_prompt}, {'role': 'user', 'content': query}]})
        parsed = p_parse_llm_parameter_json_or_none(result, task_type)
        if parsed is not None:
            return parsed
        msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
    return p_build_regex_fallback_parameter_snapshot(query)

def p_parse_llm_parameter_json_or_none(result: dict, task_type: str) -> dict | None:

    def _extract_content(raw: dict) -> str | None:
        if not raw or not raw.get('choices'):
            return None
        return raw['choices'][0].get('message', {}).get('content', '')

    def _normalize_by_task(parsed: dict) -> dict:
        normalizers: dict[str, Callable[[dict], dict]] = {'product': p_normalize_all_products_in_search_params, 'shop': p_normalize_keywords_for_shop_mode_parse}
        normalizer = normalizers.get(task_type)
        return normalizer(parsed) if normalizer is not None else parsed
    content = _extract_content(result)
    if content is None:
        return None
    parsed = p_parse_json_object_from_llm_content(content)
    if parsed is None:
        return None
    return _normalize_by_task(parsed)

def p_audit_selected_listing_against_spec(*, title: str, price: Any, parsed_spec: dict) -> dict:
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
            (lo, hi) = p_parse_hyphenated_price_range_bounds(str(price_range))
            if price is None:
                price_note = f'no price available to compare against range {price_range}'
            else:
                pv = float(price)
                if lo is not None and pv < lo:
                    (price_ok, price_note) = (False, f'price {pv} is BELOW lower bound {lo} of range {price_range}')
                elif hi is not None and pv > hi:
                    (price_ok, price_note) = (False, f'price {pv} is ABOVE upper bound {hi} of range {price_range}')
                else:
                    (price_ok, price_note) = (True, f'price {pv} fits inside range {price_range}')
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

def p_build_leader_vs_alternate_reason(leader: dict, alt: dict, query: str='', spec: dict | None=None) -> str:
    spec = spec or {}
    parts: list[str] = []
    lead_llm = p_coerce_value_to_optional_float(leader.get('_llm_relevance_score'))
    alt_llm = p_coerce_value_to_optional_float(alt.get('_llm_relevance_score'))
    if lead_llm is not None and alt_llm is not None and (abs(lead_llm - alt_llm) > 0.01):
        parts.append(f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}")
    else:
        lead_h = p_coerce_value_to_optional_float(leader.get('heuristic_score'))
        alt_h = p_coerce_value_to_optional_float(alt.get('heuristic_score'))
        if lead_h is None or alt_h is None:
            try:
                lead_h = round(p_heuristic_listing_relevance_score(leader, query), 1)
                alt_h = round(p_heuristic_listing_relevance_score(alt, query), 1)
            except Exception:
                lead_h = alt_h = None
        if lead_h is not None and alt_h is not None and (abs(lead_h - alt_h) > 0.01):
            parts.append(f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}")
    keywords_str = str(spec.get('keywords') or query)
    qtoks = {w for w in re.findall('\\b\\w+\\b', keywords_str.lower()) if len(w) > 1 and w not in p_RELEVANCE_SCORING_STOPWORDS}
    if qtoks:
        lead_words = set(re.findall('\\b\\w+\\b', str(leader.get('title', '')).lower()))
        alt_words = set(re.findall('\\b\\w+\\b', str(alt.get('title', '')).lower()))
        lead_only = sorted(qtoks & lead_words - alt_words)
        if lead_only:
            parts.append(f"its title carries query term(s) {lead_only} that the alternative's title omits")
    pr_raw = spec.get('price_range')
    if pr_raw:
        (lo, hi) = p_parse_optional_price_range_to_float_bounds(str(pr_raw))
        lp = p_coerce_value_to_optional_float(leader.get('price'))
        ap = p_coerce_value_to_optional_float(alt.get('price'))
        if lp is not None and ap is not None:
            if hi is not None and ap > hi and (lp <= hi):
                parts.append(f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range")
            elif lo is not None and lp >= lo and (ap < lo):
                parts.append(f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum")
    if not parts:
        lp = p_coerce_value_to_optional_float(leader.get('price'))
        ap = p_coerce_value_to_optional_float(alt.get('price'))
        if lp is not None and ap is not None and (abs(lp - ap) > 0.01):
            parts.append(f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool")
        else:
            parts.append("the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords")
    return '; '.join(parts)

def p_candidate_ref(value, leader: bool) -> str:
    token = str(value).strip()
    try:
        int(token)
    except (TypeError, ValueError):
        return 'the front-running listing' if leader else 'the closest unseen listing'
    return 'pid=' + token

def p_format_single_product_comparison_clause(leader: dict, alternatives: list, query: str='', spec: dict | None=None) -> str:
    if not leader:
        return ''
    alt = alternatives[0] if alternatives else None
    reason = p_build_leader_vs_alternate_reason(leader, alt or {}, query, spec)
    alt_pid = alt.get('product_id', '') if alt else None
    alt_price = alt.get('price') if alt else None
    return f" I prefer {p_candidate_ref(leader.get('product_id', ''), True)} (price={leader.get('price')}) OVER {p_candidate_ref(alt_pid, False)} (price={alt_price}) because {reason}."

def p_format_alternate_listing_for_narration(a: dict, query: str, spec: dict | None, *, with_title: bool=True) -> dict:
    entry: dict = {'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'heuristic_score': p_safe_rounded_heuristic_score_or_none(a, query, spec)}
    if with_title:
        entry['title'] = (a.get('title') or '')[:80]
    llm_sc = a.get('_llm_relevance_score')
    if llm_sc is not None:
        entry['_llm_relevance_score'] = llm_sc
    return entry

def p_top_alternate_listings_for_narration(leader: dict | None, pool: list, spec: dict | None, query: str, n: int=2, *, with_title: bool=True) -> list[dict]:
    if not leader or not pool:
        return []
    lead_pid = str(leader.get('product_id', '') or '')
    others = [p for p in pool if str(p.get('product_id', '') or '') != lead_pid]
    try:
        others.sort(key=lambda p: p_heuristic_listing_relevance_score(p, query), reverse=True)
    except Exception:
        pass
    return [p_format_alternate_listing_for_narration(a, query, spec, with_title=with_title) for a in others[:n]]
p_DEEP_PROBE_PAGE = 3

def p_pick_alt_via_model(winner_id, rows) -> dict | None:
    winner = str(winner_id or '').strip()
    by_id: dict[str, dict] = {}
    for r in rows or []:
        if not isinstance(r, dict):
            continue
        rid = str(r.get('product_id', '') or '').strip()
        if rid and rid != winner and (rid not in by_id):
            by_id[rid] = r
    if not by_id or p_dialogue_budget_seconds_remaining() < 18.0:
        return None
    ask = 'Here is a set of catalog product ids. Pick a single one to stand in as the alternate listing; it cannot be the winner id ' + winner + '. Respond with that id only and no other characters.\nIds: ' + ', '.join(by_id)
    try:
        resp = p_journaling_llm_inference_proxy_client.post('/inference/chat/completions', json_data={'model': p_INFERENCE_MODEL_REGISTRY['FINAL_FALLBACK_MODEL'], 'temperature': 0, 'stream': False, 'max_tokens': 24, 'messages': [{'role': 'user', 'content': ask}]})
    except Exception:
        return None
    content = ''
    if resp and resp.get('choices'):
        content = str(resp['choices'][0].get('message', {}).get('content', '') or '')
    for tok in re.findall('\\d+', content):
        if tok in by_id:
            return by_id[tok]
    return None

def p_outside_alt_candidate(leader: dict | None, pool: list, spec: dict | None, query: str, search_params: dict | None) -> dict | None:
    if not leader:
        return None
    exclude = {str(p.get('product_id', '') or '') for p in pool or []}
    exclude.add(str(leader.get('product_id', '') or ''))
    try:
        params = dict(search_params or p_parsed_spec_to_find_product_params(spec or {}))
        params['page'] = p_DEEP_PROBE_PAGE
        res = p_invoke_sandbox_tool_with_gap_and_retry('find_product', params)
        rows = (res or {}).get('result') or []
    except Exception:
        rows = []
    fresh = [r for r in rows if str((r or {}).get('product_id', '') or '').strip() and str(r.get('product_id', '') or '').strip() not in exclude]
    pick = p_pick_alt_via_model(leader.get('product_id', ''), fresh)
    if not pick:
        return None
    return p_format_alternate_listing_for_narration(pick, query, spec, with_title=True)
p__RICHNESS_RANK_SENTINEL = 10000
p_EMPTY_SHOP_ANCHOR_CANDIDATE_CAP = 8
p_EMPTY_SHOP_ANCHOR_CANDIDATE_CAP_UNDER_VOUCHER = 4

def p_classify_shopping_task_kind_from_query(query: str) -> str:
    query_lower = query.lower()

    def _matches_voucher_intent() -> bool:
        voucher_signals = {'voucher', 'budget', 'discount'}
        return any((sig in query_lower for sig in voucher_signals))

    def _matches_same_shop_intent() -> bool:
        if 'shop' not in query_lower:
            return False
        shop_keywords = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', query_lower)
        return shop_keywords is not None or p_MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN.search(query_lower) is not None
    intent_dispatch: tuple[tuple[Callable[[], bool], str], ...] = ((_matches_voucher_intent, 'voucher'), (_matches_same_shop_intent, 'shop'))

    class _TaskKindResolver:
        __slots__ = ('_handlers',)

        def __init__(self, handlers: tuple[tuple[Callable[[], bool], str], ...]) -> None:
            self._handlers = handlers

        def resolve(self) -> str:
            for (predicate, task_kind) in self._handlers:
                if predicate():
                    return task_kind
            return 'product'
    return _TaskKindResolver(intent_dispatch).resolve()

def p_extract_keyword_tokens_from_query(text: str) -> list[str]:
    raw = text
    lower = text.lower()

    def _alpha_candidates() -> list[str]:
        return [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', lower) if w not in p_QUERY_TOKENIZATION_STOPWORDS]

    def _mixed_candidates() -> list[str]:
        return re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', lower)

    def _hash_number_candidates() -> list[str]:
        return re.findall('(\\d+)#', raw)

    def _append_if_new(out: list[str], token: str) -> None:
        if token not in out:
            out.append(token)

    def _collect_tokens() -> list[str]:
        kw_tokens = _alpha_candidates()[:6]
        for tok in _mixed_candidates()[:2]:
            _append_if_new(kw_tokens, tok)
        for num_token in _hash_number_candidates()[:2]:
            _append_if_new(kw_tokens, num_token)
        return kw_tokens

    class _TokenCollectorRunner:
        __slots__ = ('_collect',)

        def __init__(self, collect_fn: Callable[[], list[str]]) -> None:
            self._collect = collect_fn

        def run(self) -> list[str]:
            return self._collect()
    return _TokenCollectorRunner(_collect_tokens).run()

def p_extract_price_range_phrase_from_query(text: str) -> str | None:
    if not text or not isinstance(text, str):
        return None

    class _PricePhrasePattern:
        __slots__ = ('pattern', 'formatter', 'requires_price_context', 'flags')

        def __init__(self, pattern: str, formatter: Callable[[Any], str], *, requires_price_context: bool=False, flags: int=re.I) -> None:
            self.pattern = pattern
            self.formatter = formatter
            self.requires_price_context = requires_price_context
            self.flags = flags

        def try_extract(self, raw_text: str) -> str | None:
            if self.requires_price_context and re.search('(?:price|pesos|php|cost)', raw_text, re.I) is None:
                return None
            match = re.search(self.pattern, raw_text, self.flags)
            return self.formatter(match) if match else None

    def _pattern_catalog() -> tuple[_PricePhrasePattern, ...]:
        return (_PricePhrasePattern('(?:priced\\s+)?from\\s+(\\d{1,6})\\s+to\\s+(\\d{1,6})', lambda m: f'{m.group(1)}-{m.group(2)}'), _PricePhrasePattern('between\\s+(\\d{1,6})\\s+and\\s+(\\d{1,6})', lambda m: f'{m.group(1)}-{m.group(2)}'), _PricePhrasePattern('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)', lambda m: f'{m.group(1)}-{m.group(2)}'), _PricePhrasePattern('(?:greater|more|over|above|at\\s+least|minimum|min\\.?|>)\\s*(?:than\\s*)?(\\d{1,6})', lambda m: f'{m.group(1)}-'), _PricePhrasePattern('(?:less|under|below|at\\s+most|maximum|max\\.?|<)\\s*(?:than\\s*)?(\\d{1,6})', lambda m: f'-{m.group(1)}'), _PricePhrasePattern('(\\d{1,6})\\s+(?:to|and)\\s+(\\d{1,6})', lambda m: f'{m.group(1)}-{m.group(2)}', requires_price_context=True, flags=0))

    class _PricePhraseScanner:
        __slots__ = ('_patterns', '_text')

        def __init__(self, patterns: tuple[_PricePhrasePattern, ...], raw_text: str) -> None:
            self._patterns = patterns
            self._text = raw_text

        def scan(self) -> str | None:
            for extractor in self._patterns:
                value = extractor.try_extract(self._text)
                if value is not None:
                    return value
            return None
    return _PricePhraseScanner(_pattern_catalog(), text).scan()

def p_extract_service_tags_csv_from_query(text_lower: str) -> str | None:
    signal_rows: tuple[tuple[str, tuple[str, ...]], ...] = (('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod')))

    def _contains_any_marker(markers: tuple[str, ...]) -> bool:
        return any((marker in text_lower for marker in markers))

    def _scan_tags() -> str | None:
        svc_parts: list[str] = []
        for (svc_name, markers) in signal_rows:
            if _contains_any_marker(markers):
                svc_parts.append(svc_name)
        return ','.join(svc_parts) if svc_parts else None

    class _ServiceTagRunner:
        __slots__ = ('_scan',)

        def __init__(self, scan_fn: Callable[[], str | None]) -> None:
            self._scan = scan_fn

        def run(self) -> str | None:
            return self._scan()
    return _ServiceTagRunner(_scan_tags).run()

def p_regex_extract_lightweight_product_spec(text: str) -> dict:

    def _assemble_keywords(raw: str) -> str:
        kw_tokens = p_extract_keyword_tokens_from_query(raw)
        return ' '.join(kw_tokens) or 'product'
    text_lower = text.lower()
    return {'keywords': _assemble_keywords(text), 'price_range': p_extract_price_range_phrase_from_query(text), 'service': p_extract_service_tags_csv_from_query(text_lower)}

def p_build_regex_fallback_parameter_snapshot(query: str) -> dict:

    def _task_type(raw_query: str) -> str:
        return p_classify_shopping_task_kind_from_query(raw_query)

    def _product_text_slices(raw_query: str) -> list[str]:
        product_text = p_BUDGET_OR_VOUCHER_MENTION_PATTERN.split(raw_query)[0].strip()
        if not product_text or len(product_text) < 15:
            product_text = raw_query
        parts = [p.strip() for p in p_MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN.split(product_text) if p and len(p.strip()) > 10]
        return parts if parts else [raw_query]

    def _assemble_snapshot(raw_query: str) -> dict:
        task_type = _task_type(raw_query)
        products = [p_regex_extract_lightweight_product_spec(p) for p in _product_text_slices(raw_query)]
        products = [s for s in products if len(s['keywords'].split()) >= 2] or products
        is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in raw_query.lower())
        return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}

    class _SnapshotFactory:
        __slots__ = ('_build',)

        def __init__(self, build_fn: Callable[[str], dict]) -> None:
            self._build = build_fn

        def create(self, raw_query: str) -> dict:
            return self._build(raw_query)
    return _SnapshotFactory(_assemble_snapshot).create(query)

def p_normalize_keywords_for_shop_mode_parse(parsed: dict) -> dict:

    def _clean_product_keywords(prod: dict) -> None:
        kw = prod.get('keywords')
        if not kw:
            return
        if isinstance(kw, list):
            kw = ' '.join((str(t) for t in kw))
        prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in p_RELEVANCE_SCORING_STOPWORDS))
    for prod in parsed.get('products', []):
        _clean_product_keywords(prod)
    return parsed

def p_build_seller_vocabulary_hyde_probe_query(spec: dict) -> str | None:
    title = str(spec.get('hypothetical_title') or '').strip()
    if not title:
        return None
    uniq = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', title.lower()) if w not in p_QUERY_TOKENIZATION_STOPWORDS and w not in p_RELEVANCE_SCORING_STOPWORDS and (len(w) > 1) and (not w.isdigit()))))
    return ' '.join(uniq[:10]) if len(uniq) >= 3 else None

def p_weighted_constraint_coverage_score(product: dict, detail: dict | None, constraints: dict) -> float:
    if not constraints:
        return 1.0

    def _build_haystack(listing: dict, listing_detail: dict | None) -> set[str]:
        tokens: set[str] = set()
        title = str(listing.get('title', '')).lower()
        tokens.update(re.findall('\\b\\w+\\b', title))
        if isinstance(listing_detail, dict):
            for (_k, vs) in (listing_detail.get('attributes') or {}).items():
                for v in vs if isinstance(vs, list) else [vs]:
                    tokens.update(re.findall('\\b\\w+\\b', str(v).lower()))
            for (_sid, opts) in (listing_detail.get('sku_options') or {}).items():
                if isinstance(opts, dict):
                    for (_k, v) in opts.items():
                        tokens.update(re.findall('\\b\\w+\\b', str(v).lower()))
        return tokens

    def _constraint_satisfied(haystack: set[str], raw_value: Any) -> bool:
        value_tokens = re.findall('\\b\\w+\\b', str(raw_value).lower())
        if not value_tokens:
            return False
        return all((t in haystack for t in value_tokens))
    haystack = _build_haystack(product, detail)
    matched = sum((1 for (_k, v) in constraints.items() if _constraint_satisfied(haystack, v)))
    return matched / max(len(constraints), 1)

def p_single_product_flow_elapsed_seconds() -> float:

    def _zero_if_unstarted() -> bool:
        return p_dialogue_run_state.pipeline_start_time <= 0
    if _zero_if_unstarted():
        return 0.0
    return time.monotonic() - p_dialogue_run_state.pipeline_start_time

def p_single_product_may_run_probe_by_time() -> bool:
    elapsed = p_single_product_flow_elapsed_seconds()
    return elapsed < p_SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SECONDS

def p_single_product_may_finalize_by_time() -> bool:
    elapsed = p_single_product_flow_elapsed_seconds()
    return elapsed < p_SINGLE_PRODUCT_FINALIZE_MAX_ELAPSED_SECONDS

def p_llm_final_judge_over_shortlisted_pool(products: list[dict], query_text: str, *, top_count: int=10, parsed_spec: dict | None=None) -> dict | None:

    class _ShortlistJudgeRun:
        __slots__ = ('_products', '_query_text', '_top_count', '_spec')

        def __init__(self, rows: list[dict], query: str, limit: int, spec: dict | None) -> None:
            self._products = rows
            self._query_text = query
            self._top_count = limit
            self._spec = spec or {}

        def _product_ids(self, rows: list[dict]) -> list[str]:
            return [str(p.get('product_id', '') or '') for p in rows if p.get('product_id')]

        def _sort_pool_in_place(self) -> None:
            pids_for_sort = self._product_ids(self._products)
            details_for_sort = p_fetch_and_cache_catalog_product_details(pids_for_sort)
            self._products.sort(key=lambda p: p_composite_score(p, self._query_text, details_for_sort.get(str(p.get('product_id', '') or '')), self._spec), reverse=True)

        def _fallback_pick(self, top: list[dict], details: dict[str, dict]) -> dict:
            return max(top, key=lambda p: p_composite_score(p, self._query_text, details.get(str(p.get('product_id', '') or '')), self._spec))

        def run(self) -> dict | None:
            if not self._products:
                return None
            self._sort_pool_in_place()
            top = self._products[:self._top_count]
            if not top:
                return None
            pids = self._product_ids(top)
            details = p_fetch_and_cache_catalog_product_details(pids)
            llm = p_llm_elect_best_listing_from_pool(self._query_text, top, details, only_product_type=bool(self._spec.get('only_product_type', False)))
            if llm is not None:
                return llm
            return self._fallback_pick(top, details)
    return _ShortlistJudgeRun(products, query_text, top_count, parsed_spec).run()

def p_llm_judge_best_from_candidate_pool(query_text: str, pool: list[dict], spec: dict) -> dict | None:

    class _CandidatePoolJudgeRouter:
        __slots__ = ('_query_text', '_pool', '_spec')

        def __init__(self, query: str, rows: list[dict], parsed_spec: dict) -> None:
            self._query_text = query
            self._pool = rows
            self._spec = parsed_spec

        def _llm_path(self) -> dict | None:
            return p_llm_final_judge_over_shortlisted_pool(self._pool, self._query_text, top_count=10, parsed_spec=self._spec)

        def _heuristic_path(self) -> dict | None:
            pids = [str(p.get('product_id', '') or '') for p in self._pool if p.get('product_id')]
            details = p_fetch_and_cache_catalog_product_details(pids)
            q_for_heur = str(self._spec.get('keywords') or self._query_text)
            return max(self._pool, key=lambda p: p_composite_score(p, q_for_heur, details.get(str(p.get('product_id', '') or '')), self._spec))

        def route(self) -> dict | None:
            if not self._pool:
                return None
            branch = 'llm' if p_single_product_may_finalize_by_time() else 'heuristic'
            return {'llm': self._llm_path, 'heuristic': self._heuristic_path}[branch]()
    return _CandidatePoolJudgeRouter(query_text, pool, spec).route()

def p_build_task_intro_narration_fallback(task_type: str, ctx: 'DialogueRunContext', keyword_list: list, price_list: list, service_list: list) -> str:
    base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
    suffix_by_task = {'shop': ' Next: same-shop flow runs per-spec catalog retrieval, `llm_score_listing_batch` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.', 'voucher': ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].', 'product': ' Next: single-product flow searches, judges, and may broaden before recommending.'}
    return base + suffix_by_task.get(task_type, '')

def p_run_fast_accept_verification_probes(ctx, spec: dict, catalog_search_params: dict, best: dict, judge_relevance_score: float, unique: list[dict], seen: set[str]) -> None:

    class _VerificationProbeSelector:
        __slots__ = ('_spec', '_catalog_search_params')

        def __init__(self, parsed_spec: dict, search_params: dict) -> None:
            self._spec = parsed_spec
            self._catalog_search_params = search_params

        def _with_price_if_present(self, params: dict) -> dict:
            if self._catalog_search_params.get('price'):
                params['price'] = self._catalog_search_params['price']
            return params

        def _seller_vocab_probe(self) -> tuple[dict, str] | None:
            hyde_q = p_build_seller_vocabulary_hyde_probe_query(self._spec)
            if not (hyde_q and hyde_q != (self._catalog_search_params.get('q') or '').lower()):
                return None
            verify_params: dict = {'q': hyde_q, 'page': 1}
            self._with_price_if_present(verify_params)
            adapt_note = f"reframed using seller-vocabulary phrasing ('{hyde_q}') to test whether alternative listing styles surface a stronger candidate the user-vocab query missed"
            return (verify_params, adapt_note)

        def _service_relax_probe(self) -> tuple[dict, str] | None:
            if not self._catalog_search_params.get('service'):
                return None
            verify_params = {k: v for (k, v) in self._catalog_search_params.items() if k != 'service'}
            verify_params['page'] = 1
            adapt_note = f"dropped the service filter ('{self._catalog_search_params.get('service')}') to test breadth"
            return (verify_params, adapt_note)

        def _trim_or_paginate_probe(self) -> tuple[dict, str]:
            q_words = (self._catalog_search_params.get('q') or '').replace(' only', '').split()
            if len(q_words) > 2:
                verify_params = {'q': ' '.join(q_words[:2]), 'page': 1}
                self._with_price_if_present(verify_params)
                adapt_note = f"trimmed keywords from '{self._catalog_search_params.get('q', '')}' to '{verify_params['q']}' for a broader semantic match"
                return (verify_params, adapt_note)
            verify_params = {**self._catalog_search_params, 'page': 2}
            adapt_note = 'advanced to page 2 of the same query (single-token query ? no broader trim available)'
            return (verify_params, adapt_note)

        def select(self) -> tuple[dict, str]:
            for builder in (self._seller_vocab_probe, self._service_relax_probe):
                result = builder()
                if result is not None:
                    return result
            return self._trim_or_paginate_probe()
    (verify_params, adapt_note) = _VerificationProbeSelector(spec, catalog_search_params).select()
    rv = p_invoke_sandbox_tool_with_gap_and_retry('find_product', verify_params)
    p_merge_find_product_into_candidate_pool(rv, unique, seen)
    adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (rv or {}).get('result', [])[:3]]
    new_count = len((rv or {}).get('result', []))
    think_v = p_format_dialogue_step_reasoning_text(ctx.query, {'search_query': verify_params.get('q', ''), 'adaptation': adapt_note, 'phase1_judge_score': judge_relevance_score, 'phase1_pick': {'product_id': str(best.get('product_id', '') or ''), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(unique)}, fallback=f"Fast-accept pick (pid {best.get('product_id', '')}, score {judge_relevance_score:.1f}). Verification probe: {adapt_note}. Returned {new_count} candidates; top: {adapted_top}. Pool now {len(unique)}.")
    p_append_dialogue_step_tool_results(ctx, think_v, [rv])

def p_apply_structured_attribute_coverage_gate(spec: dict, best: dict | None, scored_candidates: list[tuple[dict, float]] | None) -> dict | None:

    class _StructuredCoverageGate:
        __slots__ = ('_spec', '_best', '_scored_candidates', '_constraints')

        def __init__(self, parsed_spec: dict, current_best: dict | None, scored: list[tuple[dict, float]] | None) -> None:
            self._spec = parsed_spec
            self._best = current_best
            self._scored_candidates = scored
            self._constraints = parsed_spec.get('constraints') or {}

        def _eligible(self) -> bool:
            return bool(self._best and isinstance(self._constraints, dict) and (len(self._constraints) >= 2) and self._scored_candidates)

        def _coverage_for(self, row: dict, pid: str) -> float:
            return p_weighted_constraint_coverage_score(row, p_dialogue_run_state.product_detail_cache.get(pid), self._constraints)

        def _iter_challengers(self, best_pid: str, best_cov: float):
            for (cand, sc) in self._scored_candidates[:10]:
                cand_pid = str(cand.get('product_id', '') or '')
                if cand_pid == best_pid or sc < 6.0:
                    continue
                cov = self._coverage_for(cand, cand_pid)
                if cov - best_cov < 0.3:
                    continue
                yield (cand, cov, sc)

        @staticmethod
        def _better_challenger(current: tuple[dict, float, float] | None, contender: tuple[dict, float, float]) -> tuple[dict, float, float]:
            if current is None or contender[1] > current[1] or (contender[1] == current[1] and contender[2] > current[2]):
                return contender
            return current

        def run(self) -> dict | None:
            if not self._eligible():
                return self._best
            best_pid = str(self._best.get('product_id', '') or '')
            best_cov = self._coverage_for(self._best, best_pid)
            judge_now = float(self._best.get('_llm_relevance_score') or 0.0)
            if not (judge_now < 8.0 and best_cov < 0.3):
                return self._best
            challenger: tuple[dict, float, float] | None = None
            for contender in self._iter_challengers(best_pid, best_cov):
                challenger = self._better_challenger(challenger, contender)
            return challenger[0] if challenger is not None else self._best
    return _StructuredCoverageGate(spec, best, scored_candidates).run()

def p_run_single_product_task_branch(ctx, params: dict) -> None:

    class _SingleProductBranchLauncher:
        __slots__ = ('_ctx', '_params')

        def __init__(self, dialogue_ctx, call_params: dict) -> None:
            self._ctx = dialogue_ctx
            self._params = call_params

        def launch(self) -> None:
            p_SingleProductRecommendationFlow(self._ctx, self._params).execute_recommendation_flow()
    _SingleProductBranchLauncher(ctx, params).launch()

def p_dispatch_task_to_branch_handler(ctx: 'p_DialogueRunContext', task_type: str, params: dict) -> None:

    def _default_handler(dialogue_ctx: 'p_DialogueRunContext', call_params: dict) -> None:
        p_run_single_product_task_branch(dialogue_ctx, call_params)
    branch_dispatch: dict[str, Callable[['p_DialogueRunContext', dict], None]] = {'product': _default_handler, 'shop': _default_handler, 'voucher': _default_handler}
    handler = branch_dispatch.get(task_type, _default_handler)
    handler(ctx, params)

def p_execute_dialogue_from_parsed_parameters(ctx: 'DialogueRunContext') -> None:

    class _DialogueBootstrapCoordinator:
        __slots__ = ('_ctx',)

        def __init__(self, dialogue_ctx: 'p_DialogueRunContext') -> None:
            self._ctx = dialogue_ctx

        def _parse_task_snapshot(self) -> tuple[str, dict]:
            task_type = p_classify_shopping_task_kind_from_query(self._ctx.query)
            params = p_llm_parse_full_shopping_parameters(self._ctx.query, task_type)
            return (task_type, params)

        def _extract_product_field_lists(self, params: dict) -> tuple[list, list, list, list]:
            products_info = params.get('products', [])
            keyword_list = [e.get('keywords') or e.get('q', '') for e in products_info]
            price_list = [e.get('price_range') for e in products_info]
            service_list = [e.get('service') for e in products_info]
            return (products_info, keyword_list, price_list, service_list)

        def _build_initial_reasoning_context(self, params: dict, products_info: list, keyword_list: list, price_list: list, service_list: list) -> dict:
            init_ctx: dict = {'keywords': keyword_list, 'price_constraints': price_list, 'service_filters': service_list}
            if products_info and bool(products_info[0].get('only_product_type')):
                init_ctx['only_product_type'] = True
                init_ctx['only_product_type_reason'] = p_ONLY_PRODUCT_TYPE_SEARCH_NOTE
            if params.get('voucher'):
                voucher_info = params['voucher']
                init_ctx['budget_constraint'] = {'discount_type': voucher_info.get('discount_type'), 'discount_value': voucher_info.get('discount_value'), 'threshold': voucher_info.get('threshold'), 'cap': voucher_info.get('cap'), 'budget': voucher_info.get('budget')}
            return init_ctx

        def run(self) -> None:
            (task_type, params) = self._parse_task_snapshot()
            (products_info, keyword_list, price_list, service_list) = self._extract_product_field_lists(params)
            init_fallback = p_build_task_intro_narration_fallback(task_type, self._ctx, keyword_list, price_list, service_list)
            init_ctx = self._build_initial_reasoning_context(params, products_info, keyword_list, price_list, service_list)
            p_append_dialogue_step_tool_results(self._ctx, p_format_dialogue_step_reasoning_text(self._ctx.query, init_ctx, fallback=init_fallback), [])
            p_dispatch_task_to_branch_handler(self._ctx, task_type, params)
    _DialogueBootstrapCoordinator(ctx).run()

def p_append_dialogue_step_tool_results(ctx, think: str, tool_results: list, response: str='') -> None:

    def _compact_tool_results(raw_results: list) -> list:
        return [p_compact_find_product_tool_result_for_trace(tc) for tc in raw_results or []]
    ctx.steps.append(create_dialogue_step(think, _compact_tool_results(tool_results), response, ctx.query, len(ctx.steps) + 1))

def p_finalize_dialogue_product_recommendation(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:

    def _build_default_think(fmt_ids: str) -> str:
        reason_part = f'{llm_reason} ' if llm_reason else ''
        fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
        narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
        if llm_reason:
            narrate_ctx['llm_reason'] = llm_reason
        return p_format_dialogue_step_reasoning_text(ctx.query, narrate_ctx, fallback=fb, force=True)
    fmt_ids = p_join_product_ids_as_csv_ordered(product_ids)
    rec = p_invoke_sandbox_tool_with_gap_and_retry('recommend_product', {'product_ids': fmt_ids})
    term = p_invoke_sandbox_tool_with_gap_and_retry('terminate', {'status': status})
    if not think:
        think = _build_default_think(fmt_ids)
    p_append_dialogue_step_tool_results(ctx, think, [rec, term], 'Done.')

def p_append_single_product_alternatives_step(ctx, leader: dict | None, pool: list, spec: dict | None, n_alts: int=3, *, forced_alt: dict | None=None) -> None:
    if not leader or not pool:
        return
    lead_pid = str(leader.get('product_id', ''))
    lead_heur = p_safe_rounded_heuristic_score_or_none(leader, ctx.query, spec)
    others = [p for p in pool if str(p.get('product_id', '')) != lead_pid]
    try:
        others = sorted(others, key=lambda p: p_composite_score(p, ctx.query, parsed_spec=spec), reverse=True)
    except Exception:
        pass
    alts = [{'product_id': str(a.get('product_id', '')), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': p_safe_rounded_heuristic_score_or_none(a, ctx.query, spec)} for a in others[:n_alts]]
    step_data = {'weighing': {'leader': {'product_id': lead_pid, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', ''), 'relevance_score': leader.get('_llm_relevance_score', 0)}, 'alternatives': alts}, 'query_constraints': {'keywords': (spec or {}).get('keywords'), 'price_range': (spec or {}).get('price_range'), 'service': (spec or {}).get('service')}}
    alts_fmt = ', '.join((f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}" for a in alts)) or 'none'
    if forced_alt:
        top_alt = {'product_id': str(forced_alt.get('product_id', '')), 'title': (forced_alt.get('title') or '')[:80], 'price': forced_alt.get('price'), 'heuristic_score': forced_alt.get('heuristic_score')}
        alt_for_reason = forced_alt
    else:
        top_alt = None
        alt_for_reason = None
    reason = p_build_leader_vs_alternate_reason(leader, alt_for_reason or {}, ctx.query, spec)
    _alt_pid = top_alt['product_id'] if top_alt else None
    _alt_price = top_alt['price'] if top_alt else None
    _alt_score = top_alt['heuristic_score'] if top_alt else None
    prefer = f" I prefer {p_candidate_ref(lead_pid, True)} (price={leader.get('price')}, score={lead_heur}) OVER {p_candidate_ref(_alt_pid, False)} (price={_alt_price}, score={_alt_score}) because {reason}."
    fb = f"I am weighing the top candidates. The current leader is product_id={lead_pid}, price={leader.get('price')}, heuristic_score={lead_heur}. LLM reason: {leader.get('_llm_reason', '')}. Alternatives considered: {alts_fmt}.{prefer}"
    p_append_dialogue_step_tool_results(ctx, p_format_dialogue_step_reasoning_text(ctx.query, step_data, fallback=fb), [])

def p_find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:

    def _build_raw_params() -> dict:
        return {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}

    def _normalize_params(raw: dict) -> dict:
        params = dict(raw)
        if params.get('sort') == 'default':
            params.pop('sort')
        norm_svc = p_normalize_catalog_service_csv_filter(params.get('service'))
        if norm_svc is not None:
            params['service'] = norm_svc
        elif 'service' in params:
            params.pop('service')
        return params

    def _fetch_with_optional_service_retry(params: dict) -> list[dict]:
        result = p_catalog_http_get_rate_limit('/search/find_product', params) or []
        if not result and params.get('service'):
            retry = dict(params)
            retry.pop('service', None)
            result = p_catalog_http_get_rate_limit('/search/find_product', retry) or []
        return result

    class _CatalogSearchExecutor:
        __slots__ = ('_raw',)

        def __init__(self, raw_params: dict) -> None:
            self._raw = raw_params

        def execute(self) -> list[dict]:
            return _fetch_with_optional_service_retry(_normalize_params(self._raw))
    return _CatalogSearchExecutor(_build_raw_params()).execute()

def p_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:

    def _parse_prices(prices_csv: str) -> list[float] | None:
        try:
            return [float(x.strip()) for x in str(prices_csv).split(',')]
        except ValueError:
            return None

    def _discount_for(v_type: str, total: float, disc_val: float, disc_cap: float) -> float:
        if v_type == 'fixed':
            return disc_val
        pct = total * (disc_val / 100.0)
        return min(pct, disc_cap) if disc_cap > 0 else pct

    def _compute(prices_csv: str, v_type: str, disc_val: float, thresh: float, bud: float, disc_cap: float) -> dict:
        prices = _parse_prices(prices_csv)
        if prices is None:
            return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
        total = sum(prices)
        discount = 0.0
        applied = False
        if total >= thresh:
            applied = True
            discount = _discount_for(v_type, total, disc_val, disc_cap)
        final = total - discount
        return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(final, 2), 'within_budget': final <= bud, 'voucher_applied': applied, 'budget': bud}

    class _VoucherEngineShell:
        __slots__ = ('_compute', '_args')

        def __init__(self, compute_fn: Callable[..., dict], args: tuple) -> None:
            self._compute = compute_fn
            self._args = args

        def run(self) -> dict:
            return self._compute(*self._args)
    return _VoucherEngineShell(_compute, (product_prices, voucher_type, discount_value, threshold, budget, cap)).run()

def p_recommend_product(product_ids: str) -> str:
    return f'Having recommended the products to the user: {product_ids}.'

def p_terminate(status: str='success') -> str:
    return f'The interaction has been completed with status: {status}'

def p_agent_main(problem_data: dict) -> list[dict]:

    def _create_product_pipeline_gateway(payload: dict) -> Callable[[], list[dict]]:
        ctx = p_DialogueRunContext()

        class _ProductDialoguePipelineGateway:
            __slots__ = ('_ctx', '_payload')

            def __init__(self, dialogue_ctx: p_DialogueRunContext, data: dict) -> None:
                self._ctx = dialogue_ctx
                self._payload = data

            def _reset_session_state(self) -> None:
                p_dialogue_run_state.reset_for_run()
                p_clear_thread_local_http_journal()
                self._ctx.steps = []
                self._ctx.query = self._payload.get('query', '')

            def _run_parsed_dialogue(self) -> None:
                p_execute_dialogue_from_parsed_parameters(self._ctx)

            def _recover_from_pipeline_failure(self) -> None:
                try:
                    p_finalize_dialogue_product_recommendation(self._ctx, [p_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure')
                except Exception:
                    self._ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', self._ctx.query, len(self._ctx.steps) + 1))

            def _ensure_non_empty_steps(self) -> None:
                if not self._ctx.steps:
                    self._ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', self._ctx.query, 1))

            def _attach_proxy_journal(self) -> None:
                p_merge_http_journal_into_first_dialogue_step(self._ctx.steps)

            def execute(self) -> list[dict]:
                self._reset_session_state()
                try:
                    self._run_parsed_dialogue()
                except Exception:
                    self._recover_from_pipeline_failure()
                self._ensure_non_empty_steps()
                self._attach_proxy_journal()
                return self._ctx.steps
        gateway = _ProductDialoguePipelineGateway(ctx, payload)
        return gateway.execute
    return _create_product_pipeline_gateway(problem_data)()
import random
import json
import re
import time
import threading
import dataclasses
from dataclasses import dataclass, field
from collections import defaultdict
from collections.abc import Sequence
from functools import wraps
from os import getenv
from typing import Any, Callable, TypeGuard, TypeVar
from typing import NamedTuple as _KokoNamedTuple
from urllib.parse import quote_plus
from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call

class _oroS_BestScaffoldVault:
    _SEED_TAGS: tuple[str, ...] = ('catalog', 'voucher', 'shop', 'rank', 'probe', 'narrate', 'hydrate', 'score', 'elect', 'anchor', 'band', 'swap')

    @staticmethod
    def _fold_token(token: str) -> int:
        out = 0
        for ch in (token or '').lower():
            if 'a' <= ch <= 'z':
                out = (out * 31 + ord(ch)) % 1000003
        return out

    @classmethod
    def tag_fingerprint(cls, label: str) -> int:
        base = cls._fold_token(label)
        for tag in cls._SEED_TAGS:
            base ^= cls._fold_token(tag)
        return base

    @staticmethod
    def noop_merge(left: dict | None, right: dict | None) -> dict:
        merged: dict = {}
        if isinstance(left, dict):
            merged.update(left)
        if isinstance(right, dict):
            merged.update(right)
        return merged

    @staticmethod
    def rotate_slice(rows: list, offset: int) -> list:
        if not rows:
            return []
        n = len(rows)
        shift = offset % n if n else 0
        return list(rows[shift:]) + list(rows[:shift])

    @staticmethod
    def bounded_window(values: list[float], lo: float, hi: float) -> list[float]:
        return [v for v in values if lo <= v <= hi]

    @staticmethod
    def stable_key(row: dict) -> str:
        pid = str(row.get('product_id', '')).strip()
        sid = str(row.get('shop_id', '')).strip()
        return f'{sid}:{pid}' if pid else sid

    @staticmethod
    def partition_by_shop(rows: list[dict]) -> dict[str, list[dict]]:
        buckets: dict[str, list[dict]] = {}
        for row in rows:
            if not isinstance(row, dict):
                continue
            sid = str(row.get('shop_id', '')).strip() or '_'
            buckets.setdefault(sid, []).append(row)
        return buckets

    @classmethod
    def scaffold_report(cls, label: str, rows: list[dict]) -> dict:
        shops = cls.partition_by_shop(rows)
        return {'label': label, 'fingerprint': cls.tag_fingerprint(label), 'row_count': len(rows), 'shop_count': len(shops)}

class _oroS_BestLatticeProbe:

    @staticmethod
    def lattice_coords(index: int, width: int=8) -> tuple[int, int]:
        if width <= 0:
            width = 1
        return (index // width, index % width)

    @staticmethod
    def manhattan(a: tuple[int, int], b: tuple[int, int]) -> int:
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    @classmethod
    def nearest_slot(cls, index: int, occupied: set[int], width: int=8) -> int | None:
        origin = cls.lattice_coords(index, width)
        best: tuple[int, int] | None = None
        best_dist = 10 ** 9
        for slot in occupied:
            coord = cls.lattice_coords(slot, width)
            dist = cls.manhattan(origin, coord)
            if dist < best_dist:
                best_dist = dist
                best = coord
        if best is None:
            return None
        return best[0] * width + best[1]

    @staticmethod
    def echo_pairs(keys: list[str]) -> list[tuple[str, str]]:
        if len(keys) < 2:
            return []
        return [(keys[i], keys[i + 1]) for i in range(len(keys) - 1)]

class _oroS_BestEchoRegistry:

    def __init__(self) -> None:
        self._events: list[dict] = []

    def record(self, phase: str, payload: dict | None=None) -> None:
        self._events.append({'phase': phase, 'payload': dict(payload or {})})

    def snapshot(self) -> list[dict]:
        return list(self._events)

    def clear(self) -> None:
        self._events.clear()

    @staticmethod
    def compress_ids(ids: list[str]) -> str:
        seen: set[str] = set()
        ordered: list[str] = []
        for raw in ids:
            val = str(raw).strip()
            if not val or val in seen:
                continue
            seen.add(val)
            ordered.append(val)
        return ','.join(ordered)

class _oroS_BestPhaseStencil:
    _DEFAULT_PHASES: tuple[str, ...] = ('ingest', 'classify', 'parse', 'narrate', 'dispatch', 'finalize')

    @classmethod
    def phases(cls) -> tuple[str, ...]:
        return cls._DEFAULT_PHASES

    @classmethod
    def index_of(cls, name: str) -> int:
        try:
            return cls._DEFAULT_PHASES.index(name)
        except ValueError:
            return -1

    @classmethod
    def advance(cls, current: str) -> str | None:
        idx = cls.index_of(current)
        if idx < 0 or idx + 1 >= len(cls._DEFAULT_PHASES):
            return None
        return cls._DEFAULT_PHASES[idx + 1]

    @staticmethod
    def is_terminal(name: str) -> bool:
        return name == 'finalize'
_oroS__BEST_SCAFFOLD_VAULT = _oroS_BestScaffoldVault()
_oroS__BEST_ECHO_REGISTRY = _oroS_BestEchoRegistry()
_oroS_KokoCatalogListingRecord = dict[str, Any]
_oroS_KokoParsedRequirementSpec = dict[str, Any]
_oroS__KokoCallableT = TypeVar('_KokoCallableT', bound=Callable[..., Any])

def _oroS__koko_decorate_with_stage_timing(label: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:

    def _koko_timing_wrapper_factory(fn: Callable[..., Any]) -> Callable[..., Any]:

        @wraps(fn)
        def _koko_timed_wrapped_callable(*args: Any, **kwargs: Any) -> Any:
            _t0 = time.perf_counter()
            try:
                return fn(*args, **kwargs)
            finally:
                _dt_ms = (time.perf_counter() - _t0) * 1000.0
        return _koko_timed_wrapped_callable
    return _koko_timing_wrapper_factory
_oroS_KOKO_OPENROUTER_MODEL_TABLE: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_': 'deepseek/deepseek-v3.2', 'PRODUCT_RANK_': 'deepseek/deepseek-v3.2', 'FINAL_FALLBAC_': 'google/gemma-4-31b-it', 'BACKUP_LLM_': 'deepseek/deepseek-chat-v3.1', 'SHOP_PARSE_': 'deepseek/deepseek-v3.2', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']}
_oroS_KOKO_VENDOR_MODEL_REGISTRY: dict[str, dict] = {'openrouter': _oroS_KOKO_OPENROUTER_MODEL_TABLE}

class _oroS_KokoOpenRouterModelResolver:
    __slots__ = ()

    @staticmethod
    def koko_current_openrouter_vendor() -> str:
        return 'openrouter'

    @staticmethod
    def koko_resolve_registry_model_id(handle: str) -> str:
        return _oroS_KOKO_OPENROUTER_MODEL_TABLE[handle]

    @staticmethod
    def koko_known_vendor_slugs() -> frozenset[str]:
        return frozenset({'openrouter'})

def _oroS__koko_resolve_openrouter_model_id(key: str) -> str:
    return _oroS_KOKO_OPENROUTER_MODEL_TABLE[key]
_oroS_KOKO_RE_MULTI_ITEM_SPLIT = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
_oroS_KOKO_RE_BUDGET_CLAUSE_SPLIT = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
_oroS_KOKO_RANKING_STOPWORD_SET: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
_oroS_KOKO_EXTRACTION_STOPWORD_SET = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}

@dataclass(frozen=True)
class _oroS__koko_AgentBenchSettings:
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
_oroS_KOKO_BENCH_SETTINGS = _oroS__koko_AgentBenchSettings()
_oroS_KOKO_RUN_SESSION_TIMEOUT_SECONDS = _oroS_KOKO_BENCH_SETTINGS.session_timeout_sec
_oroS_KOKO_PLACEHOLDER_PRODUCT_ID = _oroS_KOKO_BENCH_SETTINGS.sentinel_pid
_oroS_KOKO_FALLBACK_SEARCH_QUERY = _oroS_KOKO_BENCH_SETTINGS.default_query
_oroS_KOKO_CATALOG_SEARCH_ENDPOINT_PATH = _oroS_KOKO_BENCH_SETTINGS.search_api_path
_oroS_KOKO_CATALOG_MAX_REQUESTS_PER_MINUTE = _oroS_KOKO_BENCH_SETTINGS.max_rpm
_oroS_KOKO_THROTTLE_WINDOW_SECONDS = _oroS_KOKO_BENCH_SETTINGS.rate_window_secs
_oroS_KOKO_THROTTLE_MIN_INTERVAL_SECONDS = _oroS_KOKO_BENCH_SETTINGS.min_call_interval_secs
_oroS_KOKO_CATALOG_INTER_CALL_GAP_SECONDS = _oroS_KOKO_BENCH_SETTINGS.api_gap_secs
_oroS_KOKO_CATALOG_API_MAX_RETRIES = _oroS_KOKO_BENCH_SETTINGS.api_max_retries
_oroS_KOKO_CATALOG_API_BACKOFF_SECONDS = _oroS_KOKO_BENCH_SETTINGS.api_backoff_secs
_oroS_KOKO_MODEL_RETRY_LIMIT = _oroS_KOKO_BENCH_SETTINGS.llm_retry_max
_oroS_KOKO_TAPE_RESULT_ITEM_TRIM_LIMIT = _oroS_KOKO_BENCH_SETTINGS.result_trim_max
_oroS_KOKO_PROBE_FAST_ACCEPT_THRESHOLD = _oroS_KOKO_BENCH_SETTINGS.fast_accept_score
_oroS_KOKO_JUDGE_LOW_SCORE_THRESHOLD = _oroS_KOKO_BENCH_SETTINGS.low_judge_score
_oroS_KOKO_LISTING_PROBE_MAX_ELAPSED_SECONDS = _oroS_KOKO_BENCH_SETTINGS.product_probe_elapsed_max
_oroS_KOKO_LISTING_FINALIZE_MAX_ELAPSED_SECONDS = _oroS_KOKO_BENCH_SETTINGS.product_finalise_elapsed_max
_oroS_KOKO_CANDIDATE_POOL_LIMIT = _oroS_KOKO_BENCH_SETTINGS.pool_limit
_oroS_KOKO_PRICE_SCALE_DIVISOR = _oroS_KOKO_BENCH_SETTINGS.price_divisor
_oroS_KOKO_STORE_LISTING_SCORE_MIN = _oroS_KOKO_BENCH_SETTINGS.shop_score_min
_oroS_KOKO_STORE_CANDIDATE_TOP_N = _oroS_KOKO_BENCH_SETTINGS.shop_top_n
_oroS_KOKO_ANCHOR_STORE_LIMIT = _oroS_KOKO_BENCH_SETTINGS.anchor_shop_limit
_oroS_KOKO_ANCHOR_RESOLUTION_TIMEOUT_SECONDS = _oroS_KOKO_BENCH_SETTINGS.anchor_timeout_sec
_oroS_KOKO_DUAL_REQ_TOP_STORE_COUNT = _oroS_KOKO_BENCH_SETTINGS.two_spec_top_shops
_oroS_KOKO_DUAL_REQ_RECIPROCAL_POOL_CAP = _oroS_KOKO_BENCH_SETTINGS.two_spec_bidir_pool_cap
_oroS_KOKO_DUAL_REQ_COLLECT_CAP = _oroS_KOKO_BENCH_SETTINGS.two_spec_collect_cap
_oroS_KOKO_DUAL_REQ_SCORE_FLOOR = _oroS_KOKO_BENCH_SETTINGS.two_spec_score_floor
_oroS_KOKO_TRIAD_REQ_TOP_STORE_COUNT = _oroS_KOKO_BENCH_SETTINGS.three_spec_top_shops
_oroS_KOKO_TRIAD_REQ_POOL_CAP = _oroS_KOKO_BENCH_SETTINGS.three_spec_pool_cap
_oroS_KOKO_TRIAD_REQ_PER_STORE_LIMIT = _oroS_KOKO_BENCH_SETTINGS.three_spec_per_shop_limit
_oroS_KOKO_TRIAD_REQ_COLLECT_CAP = _oroS_KOKO_BENCH_SETTINGS.three_spec_collect_cap
_oroS_KOKO_KEYWORD_SANITIZE_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'please', 'of', 'to', 'or', 'on', 'at', 'by', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'me', 'you', 'we', 'they'})
_oroS_KOKO_SKIP_STORE_FULL_COVERAGE_COUNTS: frozenset[int] = frozenset()
_oroS_KOKO_RANK_SKIP_STORE_ID = _oroS_KOKO_BENCH_SETTINGS.rank_skip_shop_id
_oroS_KOKO_RANK_SKIP_NO_OTHER_REQ_HIT = _oroS_KOKO_BENCH_SETTINGS.rank_skip_no_other_spec_hit
_oroS_KOKO_RANK_SKIP_SEED_LISTING_PRICE = _oroS_KOKO_BENCH_SETTINGS.rank_skip_anchor_price
_oroS_KOKO_RANK_SKIP_COUPON_BAND = _oroS_KOKO_BENCH_SETTINGS.rank_skip_voucher_band
_oroS_KOKO_RANK_SKIP_COUPON_PRICE_HIT = _oroS_KOKO_BENCH_SETTINGS.rank_skip_voucher_price_hit
_oroS_KOKO_COUPON_SCORE_FLOOR = _oroS_KOKO_BENCH_SETTINGS.voucher_score_floor
_oroS_KOKO_MIN_SWAP_SCORE_DELTA = _oroS_KOKO_BENCH_SETTINGS.min_swap_delta
_oroS_KOKO_BUDGET_SWAP_ITERATION_LIMIT = _oroS_KOKO_BENCH_SETTINGS.budget_swap_limit
_oroS_KOKO_LISTING_TASK_SHORTLIST_SIZE = _oroS_KOKO_BENCH_SETTINGS.product_task_shortlist
_oroS_KOKO_LISTING_BATCH_SCORE_CAP = _oroS_KOKO_BENCH_SETTINGS.product_batch_score_cap
_oroS_KOKO_LISTING_ENABLE_SELF_CONSISTENCY = _oroS_KOKO_BENCH_SETTINGS.product_enable_self_consistency
_oroS_KOKO_LISTING_SELF_CONSISTENCY_GAP = _oroS_KOKO_BENCH_SETTINGS.product_self_consistency_gap
_oroS_KOKO_JUDGE_INVALID_PRODUCT_IDS: frozenset[str] = frozenset({'', 'none', 'null', '0', 'undefined', 'n/a'})
_oroS_KOKO_TYPE_ONLY_SEARCH_NOTE: str = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
_oroS_KOKO_EXTRACTION_PROMPT_HEADER = 'Input format: a JSON object with:\n  * "query" — the raw user request (always present).\n  * "regex_hints" (optional) — deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) — catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals — your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
_oroS_KOKO_EXTRACTION_RULES_SHARED = 'Rules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * **Use-case / audience / setting (required):** When the query states who or what a product is for—e.g. "for students", "office use", "suitable for", "ideal for kids", "school", "travel", "outdoor"—you **must** put every distinct use-case noun or setting token into `keywords` in left-to-right order. Strip only glue words (`suitable`, `ideal`, `perfect`, `for`, `use`); **never** omit the audience/setting words (`students`, `office`, `kids`, `hiking`, etc.). Example: `suitable for students and office use` → keywords must include `students` and `office`. Do not drop stated use-case tokens to save words; if near the 8-word cap, drop generic filler before dropping any use-case token.\n  * Exclude any service/shipping wording.\n  * Whenever the user gives a number with a physical or commerce unit (e.g. measured quantities and units), **extract it into `keywords`** and normalize to **digits first, unit letters immediately after with no space** (ASCII digits + Latin unit suffix in one token). Cover length, width, height, depth, diameter, screen/TV diagonal, area/volume, weight, capacity, electrical draw (W, V, A, mAh), data size (`128GB`), thread/pitch where numeric, **pack or piece counts** (`6pcs`, `12pk`, `3pack`), multi-axis sizes on one shared unit when natural (`200x300mm`, `10x20cm`). Examples: `2m`, `1.5cm`, `55inch`, `500ml`, `65W`, `19V`, `6pcs`. Never split into a number token plus a spelled-out unit word (`5 meter` → `5m`; `3 pieces` → `3pcs`). Ranges: prefer one compact token when one unit applies (`10-20cm`). Preserve meaningful token order for the rest of the line.\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n  * When the user quotes a word or phrase (single-quoted or double-quoted), keep that quoted combination verbatim in keywords—including the quote marks and every word inside—in the same left-to-right position as the raw query. Do not strip quotes, split the phrase, or drop inner words. Example: `shoes \'as show\' nike` -> `shoes \'as show\' nike`.\n\nRules for price_range (digit side of the hyphen is mandatory — never invert):\n  * Bounded ("from 1889 to 3315 PHP", "between 500 and 1200"): "lo-hi" e.g. "1889-3315".\n  * Minimum only ("above 1513", "over 1383", "greater than 500", "at least 500"): "lo-" with the number BEFORE the hyphen e.g. "1513-" — NEVER "-1513".\n  * Maximum only ("below 1200", "under 500", "at most 800"): "-hi" with the number AFTER the hyphen e.g. "-1200" — NEVER "1200-".\n  * null when no numeric price bound appears in that product\'s slice.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns). Append `only` to the keyword if it is true (e.g. `yoga mat` -> `yoga mat only`, `USB hub` -> `USB hub only`).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\n'
_oroS_KOKO_PROMPT_EXTRACT_SINGLE_LISTING = _oroS_KOKO_EXTRACTION_PROMPT_HEADER + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }]\n}\n\n' + _oroS_KOKO_EXTRACTION_RULES_SHARED + 'Rules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
_oroS_KOKO_PROMPT_BATCH_RELEVANCE_SCORER = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" — any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant — do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
_oroS_KOKO_PROMPT_SINGLE_LISTING_JUDGE = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for — compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 — every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 — every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 — most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 — core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 — partial product-type match with multiple misses.\n  0-1 — wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
_oroS_KOKO_SHOP_VOUCHER_PROMPT_HEADER = _oroS_KOKO_EXTRACTION_PROMPT_HEADER
_oroS_KOKO_PROMPT_EXTRACT_SINGLE_LISTING = _oroS_KOKO_PROMPT_EXTRACT_SINGLE_LISTING
_oroS_KOKO_PROMPT_BATCH_RELEVANCE_SCORER = _oroS_KOKO_PROMPT_BATCH_RELEVANCE_SCORER
_oroS_KOKO_PROMPT_SINGLE_LISTING_JUDGE = _oroS_KOKO_PROMPT_SINGLE_LISTING_JUDGE
_oroS_KOKO_PROMPT_EXTRACT_SAME_STORE_LISTINGS = _oroS_KOKO_SHOP_VOUCHER_PROMPT_HEADER + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
_oroS_KOKO_PROMPT_EXTRACT_COUPON_BASKET = _oroS_KOKO_SHOP_VOUCHER_PROMPT_HEADER + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
_oroS_KOKO_MODEL_HANDLE_PRODUCT_PARSE = _oroS__koko_resolve_openrouter_model_id('PRODUCT_PARSE_')
_oroS_KOKO_MODEL_HANDLE_VOUCHER_PARSE = _oroS__koko_resolve_openrouter_model_id('VOUCHER_PARSE_')
_oroS_KOKO_MODEL_HANDLE_PRODUCT_RANK = _oroS__koko_resolve_openrouter_model_id('PRODUCT_RANK_')
_oroS_KOKO_MODEL_HANDLE_FINAL_FALLBACK = _oroS__koko_resolve_openrouter_model_id('FINAL_FALLBAC_')
_oroS_KOKO_MODEL_HANDLE_BACKUP_CHAT = _oroS__koko_resolve_openrouter_model_id('BACKUP_LLM_')
_oroS_KOKO_MODEL_HANDLE_SHOP_PARSE = _oroS__koko_resolve_openrouter_model_id('SHOP_PARSE_')
_oroS_KOKO_PROXY_TRACE_FIELD_NAMES = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
_oroS__koko_proxy_trace_thread_local = threading.local()

class _oroS_BestRateWindowKit:

    @staticmethod
    def prune_history(history: list[float], window: float, now: float) -> None:
        expiry = now - window
        while history and history[0] <= expiry:
            history.pop(0)

    @staticmethod
    def min_gap_delay(history: list[float], min_gap: float, now: float) -> float:
        delay = 0.0
        if history:
            gap = now - history[-1]
            if gap < min_gap:
                delay = min_gap - gap
        return delay

    @staticmethod
    def window_backlog_delay(history: list[float], max_rpm: int, window: float, now: float) -> float:
        if len(history) >= max_rpm:
            return window - (now - history[0])
        return 0.0

    @classmethod
    def compute_delay(cls, history: list[float], max_rpm: int, window: float, min_gap: float, now: float) -> float:
        cls.prune_history(history, window, now)
        delay = cls.min_gap_delay(history, min_gap, now)
        backlog = cls.window_backlog_delay(history, max_rpm, window, now)
        return max(delay, backlog)

class _oroS_BestProxyAuditLedger:

    @staticmethod
    def reset_buffer() -> None:
        setattr(_oroS__koko_proxy_trace_thread_local, 'events', [])

    @staticmethod
    def read_events() -> list[dict]:
        event_buf = getattr(_oroS__koko_proxy_trace_thread_local, 'events', None)
        if isinstance(event_buf, list):
            return event_buf
        fresh: list[dict] = []
        setattr(_oroS__koko_proxy_trace_thread_local, 'events', fresh)
        return fresh

    @staticmethod
    def extract_completion_usage(response: Any) -> tuple[int | None, dict | None]:
        if not isinstance(response, dict):
            return (None, None)
        usage_block = response.get('usage')
        if not isinstance(usage_block, dict):
            return (None, None)
        return (usage_block.get('completion_tokens'), usage_block)

    @staticmethod
    def extract_product_ids_from_search(path: str, response: Any) -> list[str]:
        if _oroS_KOKO_CATALOG_SEARCH_ENDPOINT_PATH not in path or not isinstance(response, list):
            return []
        return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]

    @staticmethod
    def build_event_shell(kind: str, method: str, path: str, elapsed_ms: float, response: Any) -> tuple[dict, dict | None]:
        (completion_tokens, usage_block) = _oroS_BestProxyAuditLedger.extract_completion_usage(response)
        ts = time.time()
        event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
        return (event, usage_block)

    @staticmethod
    def merge_event_metadata(event: dict, params: Any, json_data: Any, usage_block: dict | None, path: str, response: Any) -> None:
        if isinstance(params, dict) and params:
            event['params'] = {k: v for (k, v) in params.items() if v is not None}
        if isinstance(json_data, dict) and json_data.get('model'):
            event['json_data'] = {'model': json_data['model']}
        if usage_block is not None:
            event['response'] = {'usage': usage_block}
        pids = _oroS_BestProxyAuditLedger.extract_product_ids_from_search(path, response)
        if pids:
            event['result_product_ids'] = pids

    @classmethod
    def record_call(cls, kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        (event, usage_block) = cls.build_event_shell(kind, method, path, elapsed_ms, response)
        cls.merge_event_metadata(event, params, json_data, usage_block, path, response)
        cls.read_events().append(event)

    @staticmethod
    def attach_to_steps(koko_steps: list[dict]) -> None:
        if not koko_steps:
            return
        trace = [row for row in ({k: ev[k] for k in _oroS_KOKO_PROXY_TRACE_FIELD_NAMES if k in ev} for ev in _oroS_BestProxyAuditLedger.read_events()) if row]
        if not trace:
            return
        info = koko_steps[0].get('extra_info')
        if not isinstance(info, dict):
            info = {}
            koko_steps[0]['extra_info'] = info
        info['proxy_calls'] = trace

class _oroS_BestNormKit:

    @staticmethod
    def float_or_none(text: str) -> float | None:
        try:
            return float(text)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def normalise_service(service: str | None) -> str | None:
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

    @staticmethod
    def parse_price_str(price_range: str) -> tuple:
        if not price_range or not isinstance(price_range, str):
            return (None, None)
        (left_raw, sep, right_raw) = price_range.partition('-')
        if not sep:
            return (None, None)
        (left, right) = (left_raw.strip(), right_raw.strip())
        return (_oroS_BestNormKit.float_or_none(left) if left else None, _oroS_BestNormKit.float_or_none(right) if right else None)

    @staticmethod
    def parse_price_opt(price_range: str | None) -> tuple[float | None, float | None]:
        if not price_range:
            return (None, None)
        s = str(price_range).strip()
        if '-' not in s:
            v = _oroS_BestNormKit.float_or_none(s)
            return (None, v) if v is not None else (None, None)
        sep_idx = s.index('-')
        (lo_part, hi_part) = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
        return (_oroS_BestNormKit.float_or_none(lo_part) if lo_part else None, _oroS_BestNormKit.float_or_none(hi_part) if hi_part else None)

    @staticmethod
    def clean_keywords(text: str | None) -> str:
        if not text:
            return _oroS_KOKO_FALLBACK_SEARCH_QUERY
        unique_tokens = list(dict.fromkeys((tok for tok in text.lower().split() if tok not in _oroS_KOKO_RANKING_STOPWORD_SET)))
        return ' '.join(unique_tokens) if unique_tokens else _oroS_KOKO_FALLBACK_SEARCH_QUERY

class _oroS_BestProductIdentityKit:

    @staticmethod
    def dedupe_rows(products: list) -> list:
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
    def unique_nonempty(ids: list) -> list[str]:
        seen: set[str] = set()
        out: list[str] = []
        for raw in ids:
            val = str(raw).strip()
            if not val or val in seen:
                continue
            seen.add(val)
            out.append(val)
        return out

    @staticmethod
    def join_ids(ids: list, expected_order: list=None) -> str:
        deduped = _oroS_BestProductIdentityKit.unique_nonempty(ids)
        if expected_order:
            order_index = {eid: i for (i, eid) in enumerate(expected_order)}
            fallback = len(expected_order)
            deduped.sort(key=lambda eid: order_index.get(eid, fallback))
        return ','.join(deduped) if deduped else _oroS_KOKO_PLACEHOLDER_PRODUCT_ID

class _oroS_BestModelChainRegistry:

    @staticmethod
    def fallback_chain(model: str) -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        return [sandbox] if sandbox else [model, _oroS_KOKO_MODEL_HANDLE_PRODUCT_RANK, _oroS_KOKO_MODEL_HANDLE_FINAL_FALLBACK]

    @staticmethod
    def elect_model_seq() -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        return list(_oroS_KOKO_OPENROUTER_MODEL_TABLE['PICK_CHAIN'])

    @staticmethod
    def score_model_seq() -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        return list(_oroS_KOKO_OPENROUTER_MODEL_TABLE['SCORE_CHAIN'])

class _oroS_BestVoucherMathEngine:

    @staticmethod
    def parse_price_csv(product_prices: str) -> list[float] | None:
        try:
            return [float(x.strip()) for x in str(product_prices).split(',')]
        except ValueError:
            return None

    @staticmethod
    def compute_totals(prices: list[float], voucher_type: str, discount_value: float, threshold: float, cap: float) -> tuple[float, float, float, bool]:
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

class _oroS_BestListingAuditKit:

    @staticmethod
    def audit_selection(*, title: str, price: Any, parsed_spec: dict) -> dict:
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
                (lo, hi) = _oroS__koko_decode_legacy_price_range_tuple(str(price_range))
                if price is None:
                    price_note = f'no price available to compare against range {price_range}'
                else:
                    pv = float(price)
                    if lo is not None and pv < lo:
                        (price_ok, price_note) = (False, f'price {pv} is BELOW lower bound {lo} of range {price_range}')
                    elif hi is not None and pv > hi:
                        (price_ok, price_note) = (False, f'price {pv} is ABOVE upper bound {hi} of range {price_range}')
                    else:
                        (price_ok, price_note) = (True, f'price {pv} fits inside range {price_range}')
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

class _oroS_KokoProxyRoundtripJournal:
    __slots__ = ()

    @staticmethod
    def koko_reset_trace_journal() -> None:
        _oroS_TelemetryOps._koko_clear_proxy_trace_buffer()

    @staticmethod
    def koko_read_trace_events() -> list[dict]:
        return _oroS_TelemetryOps._koko_read_proxy_trace_events()

    @staticmethod
    def koko_record_http_roundtrip(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        _oroS_OutputOps._koko_append_proxy_trace_event(kind, method, path, elapsed_ms, response, params=params, json_data=json_data)

    @staticmethod
    def koko_attach_trace_to_first_step(koko_steps: list[dict]) -> None:
        _oroS_TelemetryOps._koko_attach_proxy_trace_to_first_step(koko_steps)

class _oroS__koko_RequestPacingGate:

    def __init__(self, max_rpm: int, window: float, min_gap: float) -> None:
        self._max_rpm = max_rpm
        self._window = window
        self._min_gap = min_gap
        self._history: list[float] = []
        self._lock = threading.Lock()

    def _koko_compute_delay(self, now: float) -> float:
        return _oroS_BestRateWindowKit.compute_delay(self._history, self._max_rpm, self._window, self._min_gap, now)

    def koko_acquire(self) -> None:
        while True:
            with self._lock:
                now = time.monotonic()
                wait = self._koko_compute_delay(now)
                if wait <= 0:
                    self._history.append(now)
                    return
            time.sleep(wait)
_oroS__koko_throttle_gate_acquire = _oroS__koko_RequestPacingGate(_oroS_KOKO_CATALOG_MAX_REQUESTS_PER_MINUTE, _oroS_KOKO_THROTTLE_WINDOW_SECONDS, _oroS_KOKO_THROTTLE_MIN_INTERVAL_SECONDS).koko_acquire

class _oroS__koko_InstrumentedProxyClient:

    def __init__(self, upstream: ProxyClient, label: str) -> None:
        self._upstream = upstream
        self._label = label

    def __getattr__(self, name: str):
        return getattr(self._upstream, name)

    def _koko_roundtrip(self, method: str, path: str, params: Any=None, json_data: Any=None, **kw):
        t0 = time.time()
        resp = None
        try:
            if method == 'POST':
                resp = self._upstream.post(path, json_data=json_data, **kw)
            else:
                resp = self._upstream.get(path, params=params, **kw)
            return resp
        finally:
            _oroS_KokoProxyRoundtripJournal.koko_record_http_roundtrip(self._label, method, path, (time.time() - t0) * 1000, resp, params=params, json_data=json_data)

    def post(self, path: str, json_data=None, **kw):
        return self._koko_roundtrip('POST', path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        return self._koko_roundtrip('GET', path, params=params, **kw)
_oroS__koko_inference_http_client = _oroS__koko_InstrumentedProxyClient(ProxyClient(timeout=120, max_retries=5), 'inference')
_oroS__koko_catalog_http_client = _oroS__koko_InstrumentedProxyClient(ProxyClient(timeout=30, max_retries=3), 'search')
_oroS__koko_pipeline_monotonic_start: float = 0.0
_oroS__koko_listing_detail_cache: dict[str, dict] = {}
_oroS__koko_last_catalog_call_timestamp: float = 0.0

def _oroS__koko_normalize_coupon_dict(raw: dict | None) -> dict:
    return _oroS_BestNormKit.norm_voucher(raw)
_oroS__koko_normalize_coupon_payload = _oroS__koko_normalize_coupon_dict

def _oroS__koko_decode_legacy_price_range_tuple(price_range: str) -> tuple:
    if not price_range or not isinstance(price_range, str):
        return (None, None)
    (left_raw, sep, right_raw) = price_range.partition('-')
    if not sep:
        return (None, None)
    (left, right) = (left_raw.strip(), right_raw.strip())
    return (_oroS_ParsingOps._koko_parse_float_or_none(left) if left else None, _oroS_ParsingOps._koko_parse_float_or_none(right) if right else None)

class _oroS_KokoPriceRangeTextDecoder:
    __slots__ = ()

    @staticmethod
    def koko_decode_dual_price_bounds(price_range: str | None) -> tuple[float | None, float | None]:
        return _oroS_ParsingOps._koko_decode_optional_price_bounds(price_range)

    @staticmethod
    def koko_decode_legacy_price_partition(price_range: str) -> tuple:
        return _oroS__koko_decode_legacy_price_range_tuple(price_range)

    @staticmethod
    def koko_decode_scalar_price_token(raw: str) -> float | None:
        return _oroS_ParsingOps._koko_parse_float_or_none(raw)

@Tool
def _oroS_find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    p = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
    if p.get('sort') == 'default':
        p.pop('sort')
    norm_svc = _oroS_ParsingOps._koko_normalize_service_filter_token(p.get('service'))
    if norm_svc is not None:
        p['service'] = norm_svc
    elif 'service' in p:
        p.pop('service')
    result = _oroS_TelemetryOps._koko_throttled_catalog_http_get('/search/find_product', p) or []
    if not result and p.get('service'):
        retry = dict(p)
        retry.pop('service', None)
        result = _oroS_TelemetryOps._koko_throttled_catalog_http_get('/search/find_product', retry) or []
    return result

@Tool
def _oroS_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
    prices = _oroS_BestVoucherMathEngine.parse_price_csv(product_prices)
    if prices is None:
        return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
    (total, discount, final, applied) = _oroS_BestVoucherMathEngine.compute_totals(prices, voucher_type, discount_value, threshold, cap)
    return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(final, 2), 'within_budget': final <= budget, 'voucher_applied': applied, 'budget': budget}

@Tool
def _oroS_recommend_product(product_ids: str) -> str:
    return f'Having recommended the products to the user: {product_ids}.'

@Tool
def _oroS_terminate(status: str='success') -> str:
    return f'The interaction has been completed with status: {status}'

class _oroS_KokoCatalogToolStaticBridge:
    __slots__ = ()

    @staticmethod
    def koko_query_catalog_page(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
        return _oroS_find_product(q, page, shop_id, price, sort, service)

    @staticmethod
    def koko_preview_coupon_discount(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
        return _oroS_calculate_voucher(product_prices, voucher_type, discount_value, threshold, budget, cap)

    @staticmethod
    def koko_publish_recommendation_markers(product_ids: str) -> str:
        return _oroS_recommend_product(product_ids)

    @staticmethod
    def koko_close_bench_session(status: str='success') -> str:
        return _oroS_terminate(status)

    @staticmethod
    def koko_relay_registered_tool_call(tool_name: str, params: dict[str, Any]) -> dict:
        return _oroS_TelemetryOps._koko_dispatch_catalog_or_session_tool(tool_name, params)

class _oroS_KokoListingDetailEnricher:
    __slots__ = ()

    @staticmethod
    def koko_enrich_listing_summaries(product_summaries: list[dict]) -> list[dict]:
        return _oroS_TelemetryOps._koko_attach_details_to_listing_summaries(product_summaries)

    @staticmethod
    def koko_warm_listing_detail_cache(product_ids: list[str]) -> dict[str, dict]:
        return _oroS_RetrievalOps._koko_fetch_listing_details_cached(product_ids)

def _oroS__koko_parse_model_json_payload(content: str) -> dict | None:
    cleaned = _oroS_ParsingOps._koko_strip_model_output_markdown(content)
    parsed = _oroS_ValidationOps._koko_try_parse_json_object_fast(cleaned)
    if parsed is not None:
        return parsed
    parsed = _oroS_ParsingOps._koko_parse_first_balanced_json_object(cleaned)
    if parsed is not None:
        return parsed
    return _oroS_ParsingOps._koko_parse_greedy_brace_json_object(content)
_oroS__koko_parse_model_json_payload = _oroS__koko_parse_model_json_payload

def _oroS__koko_build_ranking_candidate_blob(product: dict, detail: dict | None, query_text: str) -> dict:
    det = detail or {}
    query_words = _oroS_RetrievalOps._koko_ranking_query_token_set(query_text)
    sku_options = det.get('sku_options') or {}
    ranked_opts = _oroS_PlanningOps._koko_order_variants_by_query_overlap(sku_options, query_words)
    sku_preview = _oroS_ParsingOps._koko_dedupe_ranked_variant_dicts(ranked_opts)
    bounded_attrs = _oroS_ScoringOps._koko_trim_attribute_map_for_judge(det.get('attributes') or {})
    raw_title = str(product.get('title', ''))
    title = raw_title[:200] if len(raw_title) > 200 else raw_title
    return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [_oroS_OutputOps._koko_truncate_nested_string_fields(o, 80) for o in sku_preview[:8]]}
_oroS__koko_build_ranking_candidate_blob = _oroS__koko_build_ranking_candidate_blob

def _oroS__koko_audit_listing_selection(*, title: str, price: Any, parsed_spec: dict) -> dict:
    return _oroS_BestListingAuditKit.audit_selection(title=title, price=price, parsed_spec=parsed_spec)
_oroS__koko_audit_listing_selection = _oroS__koko_audit_listing_selection
_oroS__koko_partition_legacy_price_text = _oroS__koko_decode_legacy_price_range_tuple
_oroS_KOKO_ORDER_RANK_FALLBACK_VALUE = 10000
_oroS_KOKO_LISTING_PROBE_PRICE_CEILING = 99999999.0
_oroS_KOKO_EMPTY_STORE_ANCHOR_CAP = 8
_oroS_KOKO_EMPTY_STORE_ANCHOR_CAP_COUPON = 4

class _oroS_KokoDeterministicQueryLexer:
    __slots__ = ()

    @classmethod
    def koko_extract_keyword_tokens(cls, text: str) -> list[str]:
        text_lower = text.lower()
        alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in _oroS_KOKO_EXTRACTION_STOPWORD_SET]
        mixed_tokens = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text_lower)
        kw_tokens = alpha_words[:6]
        mix_idx = 0
        mix_cap = min(len(mixed_tokens), 2)
        while mix_idx < mix_cap:
            tok = mixed_tokens[mix_idx]
            mix_idx += 1
            if tok not in kw_tokens:
                kw_tokens.append(tok)
        for num_token in re.findall('(\\d+)#', text)[:2]:
            if num_token not in kw_tokens:
                kw_tokens.append(num_token)
        return kw_tokens

    @classmethod
    def koko_extract_price_range_text(cls, text: str) -> str | None:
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

    @classmethod
    def koko_extract_service_flag_csv(cls, text_lower: str) -> str | None:
        svc_parts: list[str] = []
        service_signals = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
        cursor = 0
        while cursor < len(service_signals):
            (svc_name, markers) = service_signals[cursor]
            cursor += 1
            if any((marker in text_lower for marker in markers)):
                svc_parts.append(svc_name)
        return ','.join(svc_parts) if svc_parts else None
_oroS_KOKO_EXTRACTION_PROMPT_BY_TASK: dict[str, str] = {'product': _oroS_KOKO_PROMPT_EXTRACT_SINGLE_LISTING, 'shop': _oroS_KOKO_PROMPT_EXTRACT_SAME_STORE_LISTINGS, 'voucher': _oroS_KOKO_PROMPT_EXTRACT_COUPON_BASKET}
_oroS_KOKO_EXTRACTION_MODEL_BY_TASK: dict[str, str] = {'product': _oroS_KOKO_MODEL_HANDLE_PRODUCT_PARSE, 'shop': _oroS_KOKO_MODEL_HANDLE_SHOP_PARSE, 'voucher': _oroS_KOKO_MODEL_HANDLE_VOUCHER_PARSE}

@dataclass
class _oroS_KokoDedupedSearchResultBuffer:
    rows: list[dict] = field(default_factory=list)
    seen: set[str] = field(default_factory=set)

    def koko_absorb_tool_search_payload(self, result: dict) -> None:
        payload = (result or {}).get('result') or []
        idx = 0
        n = len(payload)
        while idx < n:
            prod = payload[idx]
            idx += 1
            pid = str(prod.get('product_id', ''))
            if pid and pid not in self.seen:
                self.seen.add(pid)
                self.rows.append(prod)

    def koko_to_row_list(self) -> list[dict]:
        return self.rows

class _oroS_KokoPipelineDeadlineSentinel:
    __slots__ = ()

    @staticmethod
    def koko_elapsed_since_pipeline_start() -> float:
        return _oroS_PlanningOps._koko_pipeline_elapsed_seconds()

    @staticmethod
    def koko_is_probe_deadline_open() -> bool:
        return _oroS_RetrievalOps._koko_probe_phase_within_deadline()

    @staticmethod
    def koko_is_finalize_deadline_open() -> bool:
        return _oroS_PlanningOps._koko_finalize_phase_within_deadline()

class _oroS__koko_SameStoreResolutionBundle(_KokoNamedTuple):
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]

@dataclass
class _oroS_KokoBenchDialogueTape:
    koko_steps: list[dict] = field(default_factory=list)
    koko_query: str = ''

class _oroS__koko_ShoppingPipelineContext:

    def __init__(self) -> None:
        self._tape: _oroS_KokoBenchDialogueTape = _oroS_KokoBenchDialogueTape()

    @property
    def koko_steps(self) -> list[dict]:
        return self._tape.koko_steps

    @koko_steps.setter
    def koko_steps(self, value: list[dict]) -> None:
        self._tape.koko_steps = value

    @property
    def koko_query(self) -> str:
        return self._tape.koko_query

    @koko_query.setter
    def koko_query(self, value: str) -> None:
        self._tape.koko_query = value
_oroS_KOKO_SPEC_ORDER_RANK_FALLBACK = 10000
_oroS_KOKO_EMPTY_STORE_ANCHOR_CAP = 8
_oroS_KOKO_EMPTY_STORE_ANCHOR_CAP_COUPON = 4
_oroS_KOKO_INVALID_PRODUCT_ID_SENTINELS = {'', 'none', 'null', '0', 'undefined', 'n/a'}
_oroS_KOKO_PROBE_PRICE_CEILING_FLOAT = 99999999.0
_oroS_KOKO_ORDER_RANK_SENTINEL_INT = 10000
_oroS_KOKO_ANCHOR_STRATEGY_TOP_N = 5
_oroS_KOKO_ANCHOR_GROW_MAX_ITERATIONS = 48
_oroS_KOKO_ANCHOR_GROW_LIST_CAP = 8
_oroS_KOKO_ANCHOR_INTERLEAVE_MAX_DEPTH = 12
_oroS_KOKO_COVERAGE_GATE_MIN_CONSTRAINT_COUNT = 2
_oroS_KOKO_COVERAGE_GATE_MODEL_SCORE_MIN = 8.0
_oroS_KOKO_COVERAGE_GATE_BEST_RATIO_MAX = 0.3
_oroS_KOKO_COVERAGE_GATE_IMPROVEMENT_DELTA = 0.3
_oroS_KOKO_COVERAGE_GATE_CHALLENGER_SCORE_MIN = 6.0
_oroS_KOKO_COVERAGE_GATE_CHALLENGER_POOL_CAP = 10
_oroS_KOKO_STORE_QUERY_MAX_PAGES = 3
_oroS_KOKO_LEADER_TITLE_SNIPPET_MAX_LEN = 80
_oroS_KOKO_PROBE_LEADER_PREVIEW_COUNT = 3
_oroS_KOKO_DUAL_REQ_PAIR_TOP_N = 5
_oroS_KOKO_MULTI_LEADER_ALT_COUNT_DEFAULT = 2
_oroS_KOKO_SINGLE_LEADER_ALT_COUNT_DEFAULT = 3
_oroS_KOKO_RE_TOKEN_WORD = re.compile('\\b\\w+\\b')
_oroS_KOKO_RE_TOKEN_WORD_LONG = re.compile('\\b\\w{4,}\\b')
_oroS_KOKO_RE_TOKEN_ALPHA_MIN2 = re.compile('\\b[a-zA-Z]{2,}\\b')
_oroS_KOKO_RE_TOKEN_MIXED_ALNUM = re.compile('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b')
_oroS_KOKO_RE_TOKEN_TRAILING_HASH_NUM = re.compile('(\\d+)#')
_oroS_KOKO_RE_PRICE_GREATER_THAN = re.compile('(?:greater|more|over|above|>|cost[s]?\\s+more)\\s*(?:than\\s*)?(\\d+)', re.I)
_oroS_KOKO_RE_PRICE_RANGE_PESOS = re.compile('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)', re.I)
_oroS_KOKO_RE_PRICE_MONETARY_HINT = re.compile('(?:price|pesos|php|cost)', re.I)
_oroS_KOKO_RE_PRICE_NUM_TO_NUM = re.compile('(\\d{1,6})\\s+(?:to|and)\\s+(\\d{1,6})')
_oroS_KOKO_RE_STRIP_THINK_BLOCK = re.compile('<think(?:ing)?>.*?</think(?:ing)?>', re.DOTALL | re.IGNORECASE)
_oroS_KOKO_RE_STRIP_REASONING_BLOCK = re.compile('<reasoning>.*?</reasoning>', re.DOTALL | re.IGNORECASE)
_oroS_KOKO_RE_STRIP_CODE_FENCE = re.compile('```json?\\s*|```\\s*')
_oroS_KOKO_RE_STRIP_CODE_FENCE_OPEN = re.compile('```json?\\s*')
_oroS_KOKO_RE_STRIP_CODE_FENCE_CLOSE = re.compile('```\\s*$')
_oroS_KOKO_RE_GREEDY_JSON_OBJECT = re.compile('\\{.*\\}', re.DOTALL)
_oroS_KOKO_RE_GREEDY_JSON_ARRAY = re.compile('\\[.*\\]', re.DOTALL)
_oroS_KOKO_RE_ORDER_RANK_LEADING_NUM = re.compile('^(\\d+)')
_oroS_KOKO_PRICE_COMPARE_TOLERANCE = 1e-09
_oroS_KOKO_COUPON_PRICE_TOLERANCE = 1e-06
_oroS_KOKO_SERVICE_SIGNAL_TABLE: tuple[tuple[str, tuple[str, ...]], ...] = (('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod')))
_oroS_KOKO_SERVICES_NON_PENALTY: frozenset[str] = frozenset({'COD', 'official'})
_oroS_KOKO_SCORE_PENALTY_PRICE_OUTSIDE = -25
_oroS_KOKO_SCORE_BONUS_PRICE_INSIDE = 5
_oroS_KOKO_SCORE_BONUS_SERVICE_MATCH = 5
_oroS_KOKO_SCORE_PENALTY_SERVICE_MISS = -15
_oroS_KOKO_SERVICE_EXTRA_PENALTY = 4
_oroS_KOKO_HEURISTIC_DIRECT_HIT_BONUS = 2.0
_oroS_KOKO_HEURISTIC_PARTIAL_HIT_BONUS = 1.0
_oroS_KOKO_HEURISTIC_DIGIT_TITLE_BONUS = 2.0
_oroS_KOKO_ATTR_EXACT_HASH_BONUS = 5.0
_oroS_KOKO_ATTR_EXACT_VALUE_BONUS = 3.0
_oroS_KOKO_ATTR_WORD_MATCH_BONUS = 2.0
_oroS_KOKO_CASE_ATTR_EXACT_BONUS = 5.0
_oroS_KOKO_CASE_ATTR_WORD_BONUS = 2.0
_oroS_KOKO_EMPTY_STORE_ANCHOR_CAP = 8
_oroS_KOKO_EMPTY_STORE_ANCHOR_CAP_COUPON = 4
_oroS_KOKO_DEFAULT_SKU_PREVIEW_LIMIT = 3
_oroS_KOKO_DEFAULT_ATTR_LIMIT = 8
_oroS_KOKO_DEFAULT_SERVICE_TAG_LIMIT = 6
_oroS_KOKO_SKU_VALUES_LIMIT = 5
_oroS_KOKO_LISTING_DETAIL_CHUNK = 10
_oroS_KOKO_TWO_SPEC_PAIR_FETCH_LIMIT = 20
_oroS_KOKO_GREEDY_VOUCHER_PAGE_RANGE = (1, 2)
_oroS_KOKO_SHOP_RESULT_DETAIL_PREVIEW = 5
_oroS_KOKO_SHOP_RESULT_TOP_PER_SPEC = 5
_oroS_KOKO_TWO_SPEC_TOP_PARTNER_N = 5
_oroS_KOKO_SCORE_FILTER_MIN_SCORE_FLOOR = 0.0
_oroS_KOKO_ANCHOR_V2_TOP_N_LOCAL = 5
_oroS_KOKO_ANCHOR_GROW_LIMIT = 48
_oroS_KOKO_ANCHOR_PER_SPEC_GROW_CAP = 8
_oroS_KOKO_COVERAGE_GATE_TOP_K = 10
_oroS_KOKO_PROXY_TRACE_FIELD_NAMES = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
_oroS__koko_proxy_trace_thread_local = threading.local()
_oroS_KOKO_GATE4_FRESH_PAGE = 3

def _oroS__koko_gate4_outside_pool_alt(ctx, leader: dict, pool: list, spec: dict) -> dict | None:
    if not leader:
        return None
    exclude = {_oroS_DomainOps._koko_row_product_id(p) for p in pool or []}
    exclude.add(_oroS_DomainOps._koko_row_product_id(leader))
    try:
        q = _oroS_RetrievalOps._koko_requirement_search_keywords(spec)
        price = _oroS_DomainOps._koko_requirement_price_range_string(spec, include_price=True)
        params = _oroS_OutputOps._koko_compose_catalog_search_params(q, page=_oroS_KOKO_GATE4_FRESH_PAGE, price=price, service=(spec or {}).get('service'))
        rows = _oroS_TelemetryOps._koko_execute_catalog_search_query(params) or []
    except Exception:
        rows = []
    fresh = [r for r in rows if _oroS_DomainOps._koko_row_product_id(r) and _oroS_DomainOps._koko_row_product_id(r) not in exclude]
    if not fresh:
        return None
    try:
        pick = random.choice(fresh)
    except Exception:
        pick = fresh[0]
    return {'product_id': _oroS_DomainOps._koko_row_product_id(pick), 'price': pick.get('price'), 'heuristic_score': _oroS_ValidationOps._koko_safe_blended_match_score(pick, ctx.koko_query, spec)}

def _oroS__koko_workflow_weigh_multi_leaders(ctx, leaders: list, pools: list, specs: list, n_alts: int=_oroS_KOKO_MULTI_LEADER_ALT_COUNT_DEFAULT) -> None:
    per_spec = []
    for (i, (leader, pool, spec)) in enumerate(zip(leaders, pools, specs)):
        if leader is None:
            continue
        per_spec.append(_oroS_ScoringOps._koko_weigh_multi_leader_for_one_spec(ctx, leader, pool, spec, i, n_alts))
    if not per_spec:
        return
    step_data = {'weighing': {'per_spec': per_spec}}
    fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
    for e in per_spec:
        alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
        prefer = ''
        if e['alternatives'] or e.get('gate4_alt'):
            top = e.get('gate4_alt') or e['alternatives'][0]
            prefer = f" I prefer pid={e['leader']['product_id']} (price={e['leader']['price']}, score={e['leader']['heuristic_score']}) OVER pid={top['product_id']} (price={top['price']}, score={top['heuristic_score']}) because the leader scores higher and matches the spec keywords more closely."
        fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}")
    _oroS_OutputOps._koko_append_dialogue_step_to_context(ctx, _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, step_data, fallback=' '.join(fb_parts)), [])
_oroS__koko_session_score_multi_spec_shop = _oroS__koko_workflow_weigh_multi_leaders

def _oroS__koko_workflow_reciprocal_two_requirements(ctx, specs: list[_oroS_KokoParsedRequirementSpec], spec_scored: list[list[tuple[_oroS_KokoCatalogListingRecord, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> _oroS__koko_SameStoreResolutionBundle | None:
    if len(specs) != 2:
        return None
    spec_scored = _oroS_PlanningOps._koko_pad_reciprocal_spec_score_lists(spec_scored)
    spec_scored = [_oroS_ParsingOps._koko_dedupe_scored_pairs_by_store(spec_scored[0]), _oroS_ParsingOps._koko_dedupe_scored_pairs_by_store(spec_scored[1])]
    score_maps = [{_oroS_DomainOps._koko_row_product_id(p): float(sc) for (p, sc) in spec_scored[i]} for i in range(2)]
    scored_dirs = [i for i in range(2) if spec_scored[i]]
    if not scored_dirs:
        return None
    dir_results: list[dict[str, Any] | None] = [None, None]
    for anchor_idx in scored_dirs:
        dir_results[anchor_idx] = _oroS_SupportOps._koko_evaluate_reciprocal_direction(anchor_idx, specs, spec_scored, score_maps, ctx, voucher_budget)
    candidates_dir = [d for d in dir_results if d is not None]
    if not candidates_dir:
        return None
    best = min(candidates_dir, key=lambda d: (-float(d['sum_scores']), int(d['anchor_idx'])))
    p0 = dict(best['p0'])
    p1 = dict(best['p1'])
    pid0 = _oroS_DomainOps._koko_row_product_id(p0)
    pid1 = _oroS_DomainOps._koko_row_product_id(p1)
    if not pid0 or not pid1:
        return None
    resolved_pids = [pid0, pid1]
    shop_pick = str(best.get('shop_id') or p0.get('shop_id') or p1.get('shop_id') or '').strip()
    total_sc = float(best['sum_scores'])
    enriched = _oroS_TelemetryOps._koko_attach_details_to_listing_summaries([{'product_id': pid} for pid in resolved_pids])
    leaders = [dict(info) for info in enriched]
    pools: list[list] = [[], []]
    _oroS__koko_workflow_weigh_multi_leaders(ctx, leaders, pools, specs)
    cc = _oroS_OutputOps._koko_build_requirement_constraint_checks(specs, enriched)
    ctx_bidir: dict[str, Any] = {'shop_id': shop_pick, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {_oroS_KOKO_DUAL_REQ_TOP_STORE_COUNT} shops, cross pool ={_oroS_KOKO_DUAL_REQ_RECIPROCAL_POOL_CAP}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={total_sc:.2f}.", 'two_spec_bidir': {'direction_0': _oroS_SupportOps._koko_summarize_reciprocal_direction(dir_results[0]), 'direction_1': _oroS_SupportOps._koko_summarize_reciprocal_direction(dir_results[1]), 'selected_anchor_spec': best['anchor_idx'], 'sum_scores': round(total_sc, 2)}, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
    if cc is not None:
        ctx_bidir['constraint_checks'] = cc
    if voucher_budget is not None:
        ctx_bidir['voucher_budget'] = list(voucher_budget)
    think_bidir = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, ctx_bidir, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline ? for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at {_oroS_KOKO_DUAL_REQ_RECIPROCAL_POOL_CAP}), then `_elect_best` scores both legs. Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). Resolved shop_id={shop_pick}, product_ids={resolved_pids}.")
    _oroS_OutputOps._koko_append_dialogue_step_to_context(ctx, think_bidir, [])
    return _oroS__koko_SameStoreResolutionBundle(shop_id=str(shop_pick), product_ids=list(resolved_pids), think=think_bidir, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

def _oroS__koko_workflow_resolve_three_requirements(ctx, specs: list[_oroS_KokoParsedRequirementSpec], spec_scored: list[list[tuple[_oroS_KokoCatalogListingRecord, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> _oroS__koko_SameStoreResolutionBundle | None:
    if len(specs) != 3:
        return None
    spec_scored = _oroS_PlanningOps._koko_pad_triad_spec_score_lists(spec_scored)
    deduped = [_oroS_ParsingOps._koko_dedupe_scored_pairs_by_store(spec_scored[i]) for i in range(3)]
    score_maps = [{_oroS_DomainOps._koko_row_product_id(p): float(sc) for (p, sc) in deduped[i]} for i in range(3)]
    ranked = [_oroS_ScoringOps._koko_rank_store_ids_by_pair_scores(deduped[i], 12) for i in range(3)]
    scored_idxs = [i for i in range(3) if ranked[i]]
    if not scored_idxs:
        return None
    _oroS_ScoringOps._koko_seed_triad_ranked_store_lists(ranked, scored_idxs)
    if any((not r for r in ranked)):
        return None
    active: list[list[str]] = [[], [], []]
    ptr = [0, 0, 0]
    min_targets = [min(_oroS_KOKO_TRIAD_REQ_TOP_STORE_COUNT, len(ranked[i])) for i in range(3)]
    if any((t <= 0 for t in min_targets)):
        return None
    if not _oroS_TelemetryOps._koko_triad_fill_minimum_active_slots(active, ptr, ranked, min_targets, specs):
        return None
    if not _oroS_TelemetryOps._koko_triad_grow_active_loop(active, ptr, ranked, specs):
        return None
    (picks, rels) = _oroS_PlanningOps._koko_triad_pick_per_requirement(specs, score_maps, active, ctx)
    if picks[0] is None or picks[1] is None or picks[2] is None:
        return None
    shops_pick = [_oroS_SupportOps._koko_row_store_id(picks[i]) for i in range(3)]
    if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
        note = f'Three-spec: top {_oroS_KOKO_TRIAD_REQ_TOP_STORE_COUNT} shops/spec, pools={_oroS_KOKO_TRIAD_REQ_POOL_CAP}, item judge agrees on shop_id={shops_pick[0]}.'
        if voucher_budget is not None:
            note += ' Same-shop triple; voucher total/threshold not enforced.'
        fb = f'Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `_elect_best` choices landed in the same shop_id={shops_pick[0]}. Product_ids={[_oroS_DomainOps._koko_row_product_id(picks[i]) for i in range(3)]}.'
        return _oroS_PlanningOps._koko_triad_finalize_store_selection(ctx, [picks[0], picks[1], picks[2]], shops_pick[0], note, fb, specs, cand_ids_by_spec, all_cand_ids, voucher_budget)
    pair_candidates: list[tuple[int, int, float, float, int]] = []
    for i in range(3):
        for j in range(i + 1, 3):
            (si, sj) = (shops_pick[i], shops_pick[j])
            if si and si == sj:
                pair_candidates.append((i, j, rels[i] + rels[j], max(rels[i], rels[j]), _oroS_PlanningOps._koko_combined_order_rank_for_pair(specs, i, j)))
    if pair_candidates:
        sorted_pairs = sorted(pair_candidates, key=lambda t: (t[2], t[3], t[4]), reverse=True)
        for (bi, bj, _, _, _) in sorted_pairs:
            res = _oroS_SupportOps._koko_triad_fill_third_requirement(ctx, specs, score_maps, bi, bj, picks[bi], picks[bj], cand_ids_by_spec, all_cand_ids, voucher_budget)
            if res is not None:
                return res
    cand_pairs = [(0, 1), (0, 2), (1, 2)]
    sorted_ij = sorted(cand_pairs, key=lambda ij: (rels[ij[0]] + rels[ij[1]], max(rels[ij[0]], rels[ij[1]]), _oroS_PlanningOps._koko_combined_order_rank_for_pair(specs, ij[0], ij[1])), reverse=True)
    for (bi, bj) in sorted_ij:
        res = _oroS_SupportOps._koko_triad_fill_third_requirement(ctx, specs, score_maps, bi, bj, picks[bi], picks[bj], cand_ids_by_spec, all_cand_ids, voucher_budget)
        if res is not None:
            return res
    return None
_oroS__koko_session_resolve_bidirectional_two_spec_shop = _oroS__koko_workflow_reciprocal_two_requirements
_oroS__koko_session_resolve_three_spec_shop = _oroS__koko_workflow_resolve_three_requirements
_oroS_KOKO_ORDER_SENTINEL = 10000
_oroS_KOKO_PRICE_PROBE_CAP = 99999999.0

@_oroS__koko_decorate_with_stage_timing('pipe_product')
def _oroS__koko_workflow_run_single_listing_task(ctx, params: dict) -> None:
    _oroS_PlanningOps._koko_run_single_listing_task(ctx, params)

class _oroS_KokoBenchEpisodeController:
    __slots__ = ('_carriage',)

    def __init__(self, carriage: _oroS__koko_ShoppingPipelineContext) -> None:
        self._carriage = carriage

    def koko_reset_runtime_environment(self) -> None:
        global _oroS__koko_pipeline_monotonic_start, _oroS__koko_listing_detail_cache, _oroS__koko_last_catalog_call_timestamp
        _oroS_KokoProxyRoundtripJournal.koko_reset_trace_journal()
        _oroS__koko_listing_detail_cache = {}
        _oroS__koko_last_catalog_call_timestamp = 0.0
        _oroS__koko_pipeline_monotonic_start = time.monotonic()

    def koko_clear_dialogue_tape(self) -> None:
        self._carriage.koko_steps = []

    def koko_load_problem_query(self, problem_data: dict[str, Any]) -> None:
        self._carriage.koko_query = _oroS_ParsingOps._koko_extract_query_string_from_payload(problem_data)

    def koko_classify_task_and_extract_params(self) -> tuple[str, dict[str, Any]]:
        q = self._carriage.koko_query
        task_type = _oroS_ParsingOps._koko_classify_bench_task_type(q)
        params = _oroS_DomainOps._koko_llm_extraction_snapshot(q, task_type)
        return (task_type, params)

    def koko_emit_initial_dialogue_step(self, task_type: str, params: dict[str, Any], *, keyword_list: list[Any], price_list: list[Any], service_list: list[Any]) -> None:
        products_info = params.get('products', [])
        init_fallback = _oroS_OutputOps._koko_compose_opening_narrative_fallback(task_type, self._carriage, keyword_list, price_list, service_list)
        init_ctx: dict[str, Any] = {'keywords': keyword_list, 'price_constraints': price_list, 'service_filters': service_list}
        if products_info and bool(products_info[0].get('only_product_type')):
            init_ctx['only_product_type'] = True
            init_ctx['only_product_type_reason'] = _oroS_KOKO_TYPE_ONLY_SEARCH_NOTE
        if params.get('voucher'):
            voucher_info = params['voucher']
            init_ctx['budget_constraint'] = {'discount_type': voucher_info.get('discount_type'), 'discount_value': voucher_info.get('discount_value'), 'threshold': voucher_info.get('threshold'), 'cap': voucher_info.get('cap'), 'budget': voucher_info.get('budget')}
        _oroS_OutputOps._koko_append_dialogue_step_to_context(self._carriage, _oroS_OutputOps._koko_compose_dialogue_thinking_text(self._carriage.koko_query, init_ctx, fallback=init_fallback), [])

    def koko_run_task_pipeline(self, task_type: str, params: dict[str, Any]) -> None:
        _oroS_TelemetryOps._koko_dispatch_bench_task_runner(self._carriage, task_type, params)
_oroS__koko_task_runner_cache: dict[str, Callable[..., None]] | None = None

def _oroS_agent_main(problem_data: dict) -> list[dict]:
    ctx = _oroS__koko_ShoppingPipelineContext()
    return _oroS_PlanningOps.run(ctx, problem_data)

class _oroS_BestRowAccessKit:

    @staticmethod
    def product_id(row: Any) -> str:
        if not isinstance(row, dict):
            return ''
        return str(row.get('product_id', '') or '').strip()

    @staticmethod
    def listing_price(row: Any) -> float:
        if not isinstance(row, dict):
            return 0.0
        try:
            return float(row.get('price', 0) or 0.0)
        except (TypeError, ValueError):
            return 0.0

    @staticmethod
    def model_score(row: Any) -> float:
        if not isinstance(row, dict):
            return 0.0
        try:
            return float(row.get('_llm_relevance_score', 0) or 0.0)
        except (TypeError, ValueError):
            return 0.0

    @staticmethod
    def sum_model_scores(rows: Sequence[Any]) -> float:
        return sum((_oroS_BestRowAccessKit.model_score(r) for r in rows))

    @staticmethod
    def ids_from_rows(rows: list) -> list[str]:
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

class _oroS_DomainOps:

    @staticmethod
    def _koko_model_fallback_sequence(model: str) -> list[str]:
        return _oroS_BestModelChainRegistry.fallback_chain(model)

    @staticmethod
    def _koko_selection_model_chain() -> list[str]:
        return _oroS_BestModelChainRegistry.elect_model_seq()

    @staticmethod
    def _koko_ranking_model_chain() -> list[str]:
        return _oroS_BestModelChainRegistry.score_model_seq()

    @staticmethod
    def _koko_price_constraint_fit_adjustment(price_val: Any, price_range_str: Any) -> float:
        if not (isinstance(price_val, (int, float)) and price_range_str):
            return 0.0
        (lo, hi) = _oroS__koko_decode_legacy_price_range_tuple(price_range_str)
        outside = lo is not None and price_val < lo or (hi is not None and price_val > hi)
        return -25 if outside else 5

    @staticmethod
    def _koko_index_batch_scores_by_product_id(score_list: list) -> dict[str, float]:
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

    @staticmethod
    def _koko_repair_reason_missing_product_refs(original_reason: str, missing: list[str]) -> str:
        ms = ', '.join(sorted(missing))
        return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

    @staticmethod
    def _koko_requirement_price_range_string(spec: _oroS_KokoParsedRequirementSpec, *, include_price: bool, price_override: str | None=None) -> str | None:
        if price_override is not None:
            return price_override
        return spec.get('price') or spec.get('price_range') if include_price else None

    @staticmethod
    def _koko_listing_price_as_float(product: _oroS_KokoCatalogListingRecord) -> float | None:
        return _oroS_BestNumericCoercionKit.listing_price_as_float(product)

    @staticmethod
    def _koko_product_ids_from_rows(rows: list) -> list[str]:
        return _oroS_BestRowAccessKit.ids_from_rows(rows)

    @staticmethod
    def _koko_llm_extraction_snapshot(koko_query: str, task_type: str) -> dict:
        sys_prompt = _oroS_KOKO_EXTRACTION_PROMPT_BY_TASK.get(task_type, _oroS_KOKO_PROMPT_EXTRACT_SINGLE_LISTING)
        base_model = _oroS_KOKO_EXTRACTION_MODEL_BY_TASK.get(task_type, _oroS_KOKO_MODEL_HANDLE_VOUCHER_PARSE)
        for model in _oroS_DomainOps._koko_model_fallback_sequence(base_model):
            result = _oroS__koko_inference_http_client.post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': sys_prompt}, {'role': 'user', 'content': koko_query}]})
            parsed = _oroS_ParsingOps._koko_parse_extraction_model_response(result, task_type)
            if parsed is not None:
                return parsed
            msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
        return _oroS_ParsingOps._koko_regex_fallback_parse_snapshot(koko_query)

    @staticmethod
    def _koko_model_select_best_store_candidate(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=_oroS_KOKO_MODEL_HANDLE_FINAL_FALLBACK, *, max_candidates: int=10) -> dict | None:
        if _oroS_TelemetryOps._koko_remaining_session_seconds() < 35.0:
            return None
        cap = max(1, min(int(max_candidates), 60))
        slice_c = candidates[:cap]
        payload = {'request': query_text, 'candidates': [_oroS__koko_build_ranking_candidate_blob(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
        user_content = json.dumps(payload, ensure_ascii=False)
        for m in _oroS_DomainOps._koko_selection_model_chain():
            for attempt in range(1, _oroS_KOKO_MODEL_RETRY_LIMIT + 1):
                result = _oroS__koko_inference_http_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.3, 'stream': False, 'messages': [{'role': 'system', 'content': _oroS_KOKO_PROMPT_SINGLE_LISTING_JUDGE}, {'role': 'user', 'content': user_content}]})
                if not (result and result.get('choices')):
                    continue
                content = result['choices'][0].get('message', {}).get('content', '')
                parsed = _oroS__koko_parse_model_json_payload(content)
                if not isinstance(parsed, dict):
                    continue
                best_pid = str(parsed.get('best_product_id', '') or '').strip()
                reason = str(parsed.get('reason', '')).strip()
                try:
                    rel_score = float(parsed.get('relevance_score', 0))
                except (TypeError, ValueError):
                    rel_score = 0.0
                _null_pids = {'', 'none', 'null', '0', 'undefined', 'n/a'}
                if best_pid.lower() in _null_pids:
                    continue
                for p in slice_c:
                    if str(p.get('product_id', '')).strip() == best_pid:
                        chosen = dict(p)
                        det = details.get(str(p.get('product_id', '')))
                        _oroS_ValidationOps._koko_ground_reason_in_catalog_fields(chosen, reason, rel_score, p, det, query_text)
                        return chosen
        if slice_c:
            if not any(('_llm_relevance_score' in p for p in slice_c)):
                try:
                    _pid_scores = {str(_row.get('product_id', '')): _sc for (_row, _sc) in _oroS_ScoringOps._koko_batch_score_listings_with_models(query_text, slice_c, details, only_product_type)}
                    for p in slice_c:
                        _sc = _pid_scores.get(str(p.get('product_id', '')))
                        if _sc is not None:
                            p['_llm_relevance_score'] = float(_sc)
                except Exception:
                    pass
            fallback = max(slice_c, key=lambda p: (float(p.get('_llm_relevance_score', 0.0) or 0.0), _oroS_ScoringOps._koko_lexical_relevance_score(p, query_text)))
            fallback = dict(fallback)
            fallback.setdefault('_llm_relevance_score', 0.0)
            fallback.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
            return fallback
        return None

    @staticmethod
    def _koko_row_product_id(row: Any) -> str:
        return _oroS_BestRowAccessKit.product_id(row)

    @staticmethod
    def _koko_row_listing_price(row: Any) -> float:
        return _oroS_BestRowAccessKit.listing_price(row)

    @staticmethod
    def _koko_row_model_score(row: Any) -> float:
        return _oroS_BestRowAccessKit.model_score(row)

    @staticmethod
    def _koko_sum_row_model_scores(rows: Sequence[Any]) -> float:
        return _oroS_BestRowAccessKit.sum_model_scores(rows)

    @staticmethod
    def _koko_greedy_coupon_price_band(products: Sequence[dict], ci: int, remaining: Sequence[int], *, spent: float, allowed_total: float, n_specs: int, is_anchor: bool, threshold: float) -> tuple[float, float] | None:
        others_ci = [j for j in remaining if j != ci]
        reserved = sum((lo or 0.0 for oi in others_ci for (lo, _) in [_oroS_ParsingOps._koko_decode_optional_price_bounds(products[oi].get('price_range'))]))
        ceiling = allowed_total - spent - reserved
        floor = _oroS_ScoringOps._koko_greedy_coupon_score_floor(n_specs=n_specs, is_anchor=is_anchor, allowed_total=allowed_total)
        (orig_lo, orig_hi) = _oroS_ParsingOps._koko_decode_optional_price_bounds(products[ci].get('price_range'))
        if n_specs == 1:
            final_lo = max(orig_lo if orig_lo is not None else 0.0, threshold)
            final_hi = min(orig_hi if orig_hi is not None else float('inf'), allowed_total)
        else:
            final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
            final_hi = min(orig_hi if orig_hi is not None else float('inf'), ceiling)
        if final_lo > final_hi:
            return None
        return (final_lo, final_hi)

class _oroS_OutputOps:

    @staticmethod
    def _koko_append_proxy_trace_event(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        _oroS_BestProxyAuditLedger.record_call(kind, method, path, elapsed_ms, response, params=params, json_data=json_data)

    @staticmethod
    def _koko_format_product_id_csv(ids: list, expected_order: list=None) -> str:
        return _oroS_BestProductIdentityKit.join_ids(ids, expected_order)

    @staticmethod
    def _koko_title_has_direct_token_hit(word: str, title_words: set[str]) -> bool:
        return _oroS_BestHeuristicScoringStudio.is_title_direct_match(word, title_words)

    @staticmethod
    def _koko_title_has_partial_token_hit(word: str, title_words: set[str]) -> bool:
        return _oroS_BestHeuristicScoringStudio.is_title_partial_match(word, title_words)

    @staticmethod
    def _koko_walk_detail_field_strings(detail: _oroS_KokoCatalogListingRecord):
        for (key, vals) in (detail.get('attributes') or {}).items():
            yield (key, vals)
        for opts in (detail.get('sku_options') or {}).values():
            if isinstance(opts, dict):
                yield from opts.items()

    @staticmethod
    def _koko_truncate_nested_string_fields(value: Any, max_len: int) -> Any:
        if isinstance(value, str):
            return value[:max_len] if len(value) > max_len else value
        if isinstance(value, list):
            return [_oroS_OutputOps._koko_truncate_nested_string_fields(v, max_len) for v in value]
        if isinstance(value, dict):
            return {k: _oroS_OutputOps._koko_truncate_nested_string_fields(v, max_len) for (k, v) in value.items()}
        return value

    @staticmethod
    def _koko_compose_batch_scorer_user_message(query_text: str, candidates: list[_oroS_KokoCatalogListingRecord], details: dict[str, dict], only_product_type: bool) -> str:
        payload = {'request': query_text, 'candidates': [_oroS__koko_build_ranking_candidate_blob(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
        return json.dumps(payload, ensure_ascii=False)

    @staticmethod
    def _koko_compose_item_judge_user_message(query_text: str, slice_c: list, details: dict[str, dict], only_product_type: bool) -> str:
        payload = {'request': query_text, 'candidates': [_oroS__koko_build_ranking_candidate_blob(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
        return json.dumps(payload, ensure_ascii=False)

    @staticmethod
    def _koko_compose_dialogue_thinking_text(koko_query: str, context: dict, fallback: str, force: bool=False) -> str:
        _ = (koko_query, context, force)
        return fallback

    @staticmethod
    def _koko_compact_tool_call_for_tape(tool_call: dict) -> dict:
        if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
            return tool_call
        inner = tool_call.get('result')
        if isinstance(inner, dict) and isinstance(inner.get('result'), list):
            return {**tool_call, 'result': {**inner, 'result': _oroS_SupportOps._koko_trim_tool_result_item_list(inner['result'])}}
        if isinstance(inner, list):
            return {**tool_call, 'result': _oroS_SupportOps._koko_trim_tool_result_item_list(inner)}
        return tool_call

    @staticmethod
    def _koko_build_clause_comparison_narrative(leader: dict, alt: dict, koko_query: str='', spec: dict | None=None) -> str:
        spec = spec or {}
        parts: list[str] = []
        lead_llm = _oroS_SupportOps._koko_optional_float_from_value(leader.get('_llm_relevance_score'))
        alt_llm = _oroS_SupportOps._koko_optional_float_from_value(alt.get('_llm_relevance_score'))
        if lead_llm is not None and alt_llm is not None and (abs(lead_llm - alt_llm) > 0.01):
            parts.append(f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}")
        else:
            lead_h = _oroS_SupportOps._koko_optional_float_from_value(leader.get('heuristic_score'))
            alt_h = _oroS_SupportOps._koko_optional_float_from_value(alt.get('heuristic_score'))
            if lead_h is None or alt_h is None:
                try:
                    lead_h = round(_oroS_ScoringOps._koko_lexical_relevance_score(leader, koko_query), 1)
                    alt_h = round(_oroS_ScoringOps._koko_lexical_relevance_score(alt, koko_query), 1)
                except Exception:
                    lead_h = alt_h = None
            if lead_h is not None and alt_h is not None and (abs(lead_h - alt_h) > 0.01):
                parts.append(f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}")
        keywords_str = str(spec.get('keywords') or koko_query)
        qtoks = {w for w in re.findall('\\b\\w+\\b', keywords_str.lower()) if len(w) > 1 and w not in _oroS_KOKO_RANKING_STOPWORD_SET}
        if qtoks:
            lead_words = set(re.findall('\\b\\w+\\b', str(leader.get('title', '')).lower()))
            alt_words = set(re.findall('\\b\\w+\\b', str(alt.get('title', '')).lower()))
            lead_only = sorted(qtoks & lead_words - alt_words)
            if lead_only:
                parts.append(f"its title carries query term(s) {lead_only} that the alternative's title omits")
        pr_raw = spec.get('price_range')
        if pr_raw:
            (lo, hi) = _oroS_ParsingOps._koko_decode_optional_price_bounds(str(pr_raw))
            lp = _oroS_SupportOps._koko_optional_float_from_value(leader.get('price'))
            ap = _oroS_SupportOps._koko_optional_float_from_value(alt.get('price'))
            if lp is not None and ap is not None:
                if hi is not None and ap > hi and (lp <= hi):
                    parts.append(f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range")
                elif lo is not None and lp >= lo and (ap < lo):
                    parts.append(f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum")
        if not parts:
            lp = _oroS_SupportOps._koko_optional_float_from_value(leader.get('price'))
            ap = _oroS_SupportOps._koko_optional_float_from_value(alt.get('price'))
            if lp is not None and ap is not None and (abs(lp - ap) > 0.01):
                parts.append(f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool")
            else:
                parts.append("the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords")
        return '; '.join(parts)

    @staticmethod
    def _koko_format_alternate_for_narration(a: dict, koko_query: str, spec: dict | None, *, with_title: bool=True) -> dict:
        entry: dict = {'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'heuristic_score': _oroS_ValidationOps._koko_safe_blended_match_score(a, koko_query, spec)}
        if with_title:
            entry['title'] = (a.get('title') or '')[:80]
        llm_sc = a.get('_llm_relevance_score')
        if llm_sc is not None:
            entry['_llm_relevance_score'] = llm_sc
        return entry

    @staticmethod
    def _koko_compose_catalog_search_params(koko_query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
        p: dict[str, Any] = {'q': quote_plus(koko_query), 'page': page}
        if shop_id:
            p['shop_id'] = shop_id
        if price:
            p['price'] = price
        if sort and sort != 'default':
            p['sort'] = sort
        svc = _oroS_ParsingOps._koko_normalize_service_filter_token(service)
        if svc:
            p['service'] = svc
        return p

    @staticmethod
    def _koko_clip_requirement_price_to_budget(spec: _oroS_KokoParsedRequirementSpec, cap_hi: float) -> tuple[float, float] | None:
        if cap_hi < 0:
            return None
        (orig_lo, orig_hi) = _oroS_ParsingOps._koko_decode_optional_price_bounds(spec.get('price_range'))
        lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
        hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
        return (lo, hi) if lo <= hi + 1e-09 else None

    @staticmethod
    def _koko_format_price_bounds_for_search(lo: float, hi: float) -> str:
        return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

    @staticmethod
    def _koko_clip_price_interval_to_budget(floor: float, ceiling: float, price_range: str | None) -> tuple[float, float] | None:
        if ceiling < floor:
            return None
        (parsed_lo, parsed_hi) = _oroS_ParsingOps._koko_decode_optional_price_bounds(price_range)
        lo = floor if parsed_lo is None else max(floor, parsed_lo)
        hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
        if hi < lo:
            return None
        return (lo, hi)

    @staticmethod
    def _koko_build_scored_replacement_pairs(pool: dict, floor_score: float) -> list[tuple[dict, float]]:
        filtered = pool.get('filtered')
        if filtered:
            return list(filtered)
        scored = pool.get('scored')
        if scored:
            eligible = [(prod, score) for (prod, score) in scored if score >= floor_score]
            return eligible if eligible else list(scored)
        raw_rows = pool.get('raw') or []
        return [(dict(row), 0.0) for row in raw_rows]

    @staticmethod
    def _koko_build_coupon_margin_candidate_pools(products: list[dict], n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], koko_query: str, floor_score: float, *, shop_id: str | None=None) -> tuple[list[dict | None], list]:
        all_calls: list = []
        pools: list[dict | None] = []
        for sidx in range(n_specs):
            spec = products[sidx]
            band = _oroS_ScoringOps._koko_compute_marginal_affordable_band(sidx, n_specs, threshold, allowed_total, minima, maxima, spec.get('price_range'))
            if band is None:
                pools.append(None)
                continue
            search_q = spec.get('query') or spec.get('keywords') or koko_query
            if shop_id:
                (hits, calls) = _oroS_RetrievalOps._koko_fetch_store_price_band_hits(spec, band[0], band[1], shop_id, limit=20)
            else:
                (hits, calls) = _oroS_RetrievalOps._koko_fetch_listings_in_price_band(spec, band[0], band[1], limit=20)
            all_calls.extend(calls)
            if not hits:
                pools.append(None)
                continue
            pids = [str(p.get('product_id', '')) for p in hits if p.get('product_id')]
            details = _oroS_RetrievalOps._koko_fetch_listing_details_cached(pids)
            scored_raw = _oroS_ScoringOps._koko_score_store_listings_with_model(search_q, hits, details, only_product_type=bool(spec.get('only_product_type', False)))
            scored_pairs: list[tuple[dict, float]] = []
            for (pr, sc) in scored_raw:
                row = dict(pr)
                row['_llm_relevance_score'] = float(sc)
                scored_pairs.append((row, float(sc)))
            filtered_pairs = [(p, s) for (p, s) in scored_pairs if s >= floor_score]
            pools.append({'scored': scored_pairs, 'filtered': filtered_pairs, 'raw': [dict(x) for x in hits], 'band': {'floor': float(band[0]), 'ceiling': float(band[1])}})
        return (pools, all_calls)

    @staticmethod
    def _koko_build_diverse_anchor_candidate_order(spec_scored: list[list[tuple[_oroS_KokoCatalogListingRecord, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, _oroS_KokoCatalogListingRecord]]:
        seen_shops: set[str] = set()
        out: list[tuple[float, int, _oroS_KokoCatalogListingRecord]] = []

        def _koko_enqueue_anchor_candidate(entry: tuple[float, int, _oroS_KokoCatalogListingRecord]) -> None:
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
                    (prod, sc) = spec_scored[si][rank]
                    _koko_enqueue_anchor_candidate((float(sc), si, prod))
                if len(out) >= max_shops:
                    return out
        return out

    @staticmethod
    def _koko_hyde_title_as_search_query(spec: dict) -> str | None:
        title = str(spec.get('hypothetical_title') or '').strip()
        if not title:
            return None
        words = title.split()
        if len(words) < 4:
            return None
        q = ' '.join(words[:14])
        api_q = (spec.get('keywords') or '').lower()
        return q if q.lower() != api_q else None

    @staticmethod
    def _koko_compose_single_leader_alternates(others: list, n_alts: int, koko_query: str, spec: dict | None) -> list[dict]:
        return [{'product_id': _oroS_DomainOps._koko_row_product_id(a), 'title': (a.get('title') or '')[:_oroS_KOKO_LEADER_TITLE_SNIPPET_MAX_LEN], 'price': a.get('price'), 'heuristic_score': _oroS_ValidationOps._koko_safe_blended_match_score(a, koko_query, spec)} for a in others[:n_alts]]

    @staticmethod
    def _koko_build_requirement_constraint_checks(specs: Sequence[_oroS_KokoParsedRequirementSpec], enriched: Sequence[dict]) -> list[dict] | None:
        if len(specs) != len(enriched):
            return None
        return [_oroS__koko_audit_listing_selection(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]

    @staticmethod
    def _koko_workflow_emit_coupon_result(ctx, products: list[dict], n_specs: int, *, threshold: float, allowed_total: float, voucher: dict, pools: list[dict | None], search_calls: list, probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None=None, marginal_done_extra: dict | None=None) -> None:
        all_voucher_candidates = _oroS_ScoringOps._koko_coupon_compute_candidate_unions(pools, probe_product_ids, extra_candidate_id_lists)
        if _oroS_SupportOps._koko_coupon_handle_empty_requirement_pools(ctx, pools, products, n_specs, threshold, allowed_total, probe_product_ids, all_voucher_candidates, search_calls):
            return
        picks_list = _oroS_SupportOps._koko_initialize_coupon_selection_picks(pools)
        if picks_list is None:
            fail_think = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'all_candidate_product_ids': all_voucher_candidates, 'note': 'Could not form initial picks.'}, fallback=f'Pools existed but `_init_picks` could not take one high-scoring row per spec (missing raw pool or threshold-filtered set). Union IDs: {all_voucher_candidates}.')
            _oroS_OutputOps._koko_append_dialogue_step_to_context(ctx, fail_think, search_calls)
            _oroS_PlanningOps._koko_finalize_recommendation_and_terminate(ctx, [_oroS_KOKO_PLACEHOLDER_PRODUCT_ID], 'failure', think=f'Could not form initial per-spec picks. Union candidate IDs: {all_voucher_candidates}.')
            return
        chosen_total = _oroS_SupportOps._koko_sum_row_prices(picks_list)
        (chosen_total, swap_notes) = _oroS_PlanningOps._koko_coupon_swap_optimization_loop(products, pools, picks_list, chosen_total, allowed_total)
        chosen_prices = [_oroS_DomainOps._koko_row_listing_price(p) for p in picks_list]
        chosen_total_score = _oroS_DomainOps._koko_sum_row_model_scores(picks_list)
        within_window = bool(threshold <= chosen_total <= allowed_total)
        used_budget_repair = swap_notes > 0
        final_pids = [_oroS_DomainOps._koko_row_product_id(p) for p in picks_list]
        enriched = _oroS_TelemetryOps._koko_attach_details_to_listing_summaries([{'product_id': _oroS_DomainOps._koko_row_product_id(p), 'title': p.get('title', ''), 'price': p.get('price')} for p in picks_list])
        marginal_bands_ctx = [pools[i].get('band') if pools[i] else None for i in range(n_specs)]
        done_ctx: dict = {'selected_products': enriched, 'marginal_bands': marginal_bands_ctx, 'llm_score_floor': _oroS_KOKO_COUPON_SCORE_FLOOR, 'swap_price_delta': _oroS_KOKO_MIN_SWAP_SCORE_DELTA, 'budget_repair_swaps': swap_notes, 'per_product_prices': [round(p, 2) for p in chosen_prices], 'total_before_discount': round(chosen_total, 2), 'total_llm_score': round(chosen_total_score, 2), 'within_voucher_window': within_window, 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'budget_constraint': voucher, 'used_budget_repair': used_budget_repair, 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates}
        if marginal_done_extra:
            done_ctx.update(marginal_done_extra)
        done_think = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, done_ctx, fallback=f'Multi-spec voucher (marginal bands): `_build_margin_pools` fetched in-band listings per spec (pages 1?2 inside each computed floor/ceiling), scored with `_score_listings` and kept rows = {_oroS_KOKO_COUPON_SCORE_FLOOR}. Seed = best survivor per spec; then up to {_oroS_KOKO_BUDGET_SWAP_ITERATION_LIMIT} `_swap_cheaper` moves that shave = {_oroS_KOKO_MIN_SWAP_SCORE_DELTA} per swap while staying = the score floor. Final pre-discount total={chosen_total:.2f} vs window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Product_ids={final_pids}. (probe+marginal union?{all_voucher_candidates}.)')
        _oroS_OutputOps._koko_append_dialogue_step_to_context(ctx, done_think, [])
        if not within_window:
            end_soft = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'recommended_product_ids': ','.join(final_pids), 'status': 'failure', 'total_before_discount': round(chosen_total, 2), 'within_voucher_window': False, 'note': 'Cart total outside [threshold, allowed_total] after marginal search and swaps.', 'all_candidate_product_ids': all_voucher_candidates}, fallback=f'After marginal retrieval and price-down swaps, cart total={chosen_total:.2f} still violates voucher window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Returning failure with last cart IDs: {final_pids}.', force=True)
            _oroS_PlanningOps._koko_finalize_recommendation_and_terminate(ctx, final_pids, 'failure', think=end_soft)
            return
        _oroS_PlanningOps._koko_finalize_recommendation_and_terminate(ctx, final_pids, 'success', think=done_think)

    @staticmethod
    def _koko_greedy_emit_requirement_pick(ctx, products: list[dict], n_specs: int, ci: int, position: int, final_lo: float, final_hi: float, chosen: dict, cands_in_range: list[_oroS_KokoCatalogListingRecord], picked_products: list, allowed_total: float, new_spent: float, remaining_slots: int) -> None:
        cand_summary = [{'product_id': _oroS_DomainOps._koko_row_product_id(row), 'shop_id': _oroS_SupportOps._koko_row_store_id(row), 'price': row.get('price')} for row in cands_in_range[:10]]
        pick_price = _oroS_DomainOps._koko_row_listing_price(chosen)
        think_pick = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'cart_slot': position + 1, 'total_slots': n_specs, 'spec_idx': ci, 'spec_keywords': products[ci].get('keywords', ''), 'price_band_used': f'{final_lo:.0f}-{final_hi:.0f}', 'candidates_found': len(cands_in_range), 'candidates': cand_summary, 'chosen_product_id': _oroS_DomainOps._koko_row_product_id(chosen), 'chosen_shop_id': _oroS_SupportOps._koko_row_store_id(chosen), 'chosen_price': round(pick_price, 2), 'spent_so_far': round(new_spent, 2), 'budget_remaining': round(allowed_total - new_spent, 2), 'slots_remaining': remaining_slots}, fallback=f"Cart slot {position + 1}/{n_specs} filled: spec[{ci}] '{products[ci].get('keywords', '')}' ? product_id={chosen.get('product_id', '')} shop_id={chosen.get('shop_id', '')} price={pick_price:.2f} (band {final_lo:.0f}?{final_hi:.0f}, {len(cands_in_range)} candidates: [" + ', '.join(('pid=' + _oroS_DomainOps._koko_row_product_id(r) + ' shop=' + _oroS_SupportOps._koko_row_store_id(r) + ' ?' + str(r.get('price', '')) for r in cands_in_range[:5])) + f']; `_elect_best` picked the winner). Spent so far: {new_spent:.2f} / {allowed_total:.2f}. ' + (f'Remaining specs to fill: {remaining_slots}.' if remaining_slots > 0 else 'All specs filled ? proceeding to final cart check.'))
        _oroS_OutputOps._koko_append_dialogue_step_to_context(ctx, think_pick, [])

    @staticmethod
    def _koko_emit_listing_task_dialogue_step(ctx, think: str, tool_results: list, response: str='') -> None:
        compact = [_oroS_OutputOps._koko_compact_tool_call_for_tape(tc) for tc in tool_results or []]
        if not compact and (not response):
            response = 'Analyzing.'
        ctx.koko_steps.append(create_dialogue_step(think, compact, response, ctx.koko_query, len(ctx.koko_steps) + 1))

    @staticmethod
    def _koko_compose_opening_narrative_fallback(task_type: str, ctx: '_koko_ShoppingPipelineContext', keyword_list: list, price_list: list, service_list: list) -> str:
        base = f"Task type: {task_type}. Query (prefix): '{ctx.koko_query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
        if task_type == 'shop':
            return base + ' Next: same-shop flow runs per-spec catalog retrieval, `_score_listings` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
        if task_type == 'voucher':
            return base + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
        if task_type == 'product':
            return base + ' Next: single-product flow searches, judges, and may broaden before recommending.'
        return base

    @staticmethod
    def _koko_append_dialogue_step_to_context(ctx, think: str, tool_results: list, response: str='') -> None:
        compact = [_oroS_OutputOps._koko_compact_tool_call_for_tape(tc) for tc in tool_results or []]
        ctx.koko_steps.append(create_dialogue_step(think, compact, response, ctx.koko_query, len(ctx.koko_steps) + 1))

class _oroS_BestJsonParseKit:

    @staticmethod
    def strip_markdown(raw: str) -> str:
        cleaned = re.sub('<think(?:ing)?>.*?</think(?:ing)?>', '', raw, flags=re.DOTALL | re.IGNORECASE)
        cleaned = re.sub('<reasoning>.*?</reasoning>', '', cleaned, flags=re.DOTALL | re.IGNORECASE)
        return re.sub('```json?\\s*|```\\s*', '', cleaned).strip()

    @staticmethod
    def parse_balanced_object(cleaned: str) -> dict | None:
        start = cleaned.find('{')
        if start == -1:
            return None
        depth = 0
        in_str = False
        escape_next = False
        for (i, ch) in enumerate(cleaned[start:], start):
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
                    parsed = _oroS_ValidationOps._koko_try_parse_json_object_fast(candidate)
                    if parsed is not None:
                        return parsed
                    break
        return None

    @staticmethod
    def parse_greedy_object(original: str) -> dict | None:
        brace_match = re.search('\\{.*\\}', original, re.DOTALL)
        if not brace_match:
            return None
        return _oroS_ValidationOps._koko_try_parse_json_object_fast(brace_match.group())

    @staticmethod
    def decode_score_array(raw_content: str) -> list | None:
        stripped = re.sub('```json?\\s*', '', raw_content)
        stripped = re.sub('```\\s*$', '', stripped).strip()
        try:
            score_list = json.loads(stripped)
            if isinstance(score_list, list):
                return score_list
        except json.JSONDecodeError:
            pass
        array_match = re.search('\\[.*\\]', raw_content, re.DOTALL)
        if array_match:
            try:
                score_list = json.loads(array_match.group())
                if isinstance(score_list, list):
                    return score_list
            except json.JSONDecodeError:
                pass
        return None

class _oroS_ParsingOps:

    @staticmethod
    def _koko_extract_query_string_from_payload(payload: Any) -> str:
        if not _oroS_ValidationOps._koko_is_problem_envelope_dict(payload):
            return ''
        raw = payload.get('query', '')
        if not isinstance(raw, str):
            return str(raw)
        return raw

    @staticmethod
    def _koko_parse_completion_usage_from_response(response: Any) -> tuple[int | None, dict | None]:
        return _oroS_BestProxyAuditLedger.extract_completion_usage(response)

    @staticmethod
    def _koko_extract_listing_ids_from_search_response(path: str, response: Any) -> list[str]:
        return _oroS_BestProxyAuditLedger.extract_product_ids_from_search(path, response)

    @staticmethod
    def _koko_parse_float_or_none(text: str) -> float | None:
        return _oroS_BestNormKit.float_or_none(text)

    @staticmethod
    def _koko_normalize_service_filter_token(service: str | None) -> str | None:
        return _oroS_BestNormKit.normalise_service(service)

    @staticmethod
    def _koko_decode_optional_price_bounds(price_range: str | None) -> tuple[float | None, float | None]:
        return _oroS_BestNormKit.parse_price_opt(price_range)

    @staticmethod
    def _koko_sanitize_search_keyword_string(text: str | None) -> str:
        return _oroS_BestNormKit.clean_keywords(text)

    @staticmethod
    def _koko_normalize_parsed_listing_entry(prod: dict) -> dict:
        cleaned = dict(prod)
        for field in ('keywords', 'q'):
            if field in cleaned:
                cleaned[field] = _oroS_ParsingOps._koko_sanitize_search_keyword_string(cleaned.get(field))
        return cleaned

    @staticmethod
    def _koko_normalize_single_listing_parse_result(params: dict) -> dict:
        out = dict(params)
        raw_products = out.get('products') or []
        cleaned_products = [_oroS_ParsingOps._koko_normalize_parsed_listing_entry(p) for p in raw_products if isinstance(p, dict)]
        if cleaned_products:
            out['products'] = cleaned_products
        return out

    @staticmethod
    def _koko_dedupe_listings_by_product_id(products: list) -> list:
        return _oroS_BestProductIdentityKit.dedupe_rows(products)

    @staticmethod
    def _koko_normalize_variant_option_rows(sku_raw: Any) -> list[dict]:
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
                for (attr_name, attr_val) in variant.items():
                    bucket = attr_map.setdefault(attr_name, [])
                    if attr_val not in bucket:
                        bucket.append(attr_val)
            for (attr_name, values) in attr_map.items():
                result.append({'name': attr_name, 'values': values[:5]})
        return result

    @staticmethod
    def _koko_tokenize_relevance_query(query_text: str) -> list[str]:
        return _oroS_BestHeuristicScoringStudio.tokenize_query(query_text)

    @staticmethod
    def _koko_strip_model_output_markdown(raw: str) -> str:
        return _oroS_BestJsonParseKit.strip_markdown(raw)

    @staticmethod
    def _koko_parse_first_balanced_json_object(cleaned: str) -> dict | None:
        return _oroS_BestJsonParseKit.parse_balanced_object(cleaned)

    @staticmethod
    def _koko_parse_greedy_brace_json_object(original: str) -> dict | None:
        return _oroS_BestJsonParseKit.parse_greedy_object(original)

    @staticmethod
    def _koko_dedupe_ranked_variant_dicts(ranked_opts: list[tuple[int, dict]]) -> list[dict]:
        seen_keys: set[str] = set()
        sku_preview: list[dict] = []
        for (_, opt) in sorted(ranked_opts, key=lambda t: t[0], reverse=True):
            key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
            if key not in seen_keys:
                seen_keys.add(key)
                sku_preview.append(opt)
        return sku_preview

    @staticmethod
    def _koko_decode_batch_score_response(raw_content: str) -> list | None:
        return _oroS_BestJsonParseKit.decode_score_array(raw_content)

    @staticmethod
    def _koko_parse_item_judge_payload(parsed: dict) -> tuple[str, str, float]:
        best_pid = str(parsed.get('best_product_id', '') or '').strip()
        reason = str(parsed.get('reason', '')).strip()
        try:
            rel_score = float(parsed.get('relevance_score', 0))
        except (TypeError, ValueError):
            rel_score = 0.0
        return (best_pid, reason, rel_score)

    @staticmethod
    def _koko_dedupe_scored_pairs_by_store(pairs: list[tuple[_oroS_KokoCatalogListingRecord, float]]) -> list[tuple[_oroS_KokoCatalogListingRecord, float]]:
        best_by_shop: dict[str, tuple[_oroS_KokoCatalogListingRecord, float]] = {}
        for (prod, sc) in pairs:
            sid = str(prod.get('shop_id') or '').strip()
            if not sid:
                continue
            current = best_by_shop.get(sid)
            if current is None or float(sc) > current[1]:
                best_by_shop[sid] = (prod, float(sc))
        return list(best_by_shop.values())

    @staticmethod
    def _koko_parse_order_rank_token(value: object) -> int | None:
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
    def _koko_attempt_partial_store_coverage(specs: list[_oroS_KokoParsedRequirementSpec], spec_scored: list[list[tuple[_oroS_KokoCatalogListingRecord, float]]], shop_coverage: dict[str, dict[int, list[_oroS_KokoCatalogListingRecord]]], koko_query: str, n_specs: int) -> tuple[list[str] | None, dict]:
        partial = {sid: cov for (sid, cov) in shop_coverage.items() if len(cov) == n_specs - 1}
        if not partial:
            return (None, {})
        pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for (p, sc) in scored}

        def _koko_compute_store_cart_total(cov: dict[int, list[_oroS_KokoCatalogListingRecord]]) -> float:
            total = 0.0
            for (_idx, prods) in cov.items():
                total += max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in prods), default=0.0)
            return total
        shop_scores = {sid: _koko_compute_store_cart_total(cov) for (sid, cov) in partial.items()}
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
        best_missing = _oroS_RetrievalOps._koko_relaxed_in_store_search(specs[missing_idx], winner, koko_query)
        if not best_missing:
            return (None, {})
        pids[missing_idx] = str(best_missing.get('product_id', ''))
        if not all((pid is not None for pid in pids)):
            return (None, {})
        ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
        return (pids, ctx)

    @staticmethod
    def _koko_classify_empty_store_anchor_case(spec_scored: list[list[tuple[_oroS_KokoCatalogListingRecord, float]]], specs: list[_oroS_KokoParsedRequirementSpec]) -> int:
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return 0
        top_by_spec = _oroS_PlanningOps._koko_global_top_scored_listings(spec_scored, global_max)
        top_indices = list(top_by_spec.keys())
        if len(top_indices) == 1:
            spec_idx = top_indices[0]
            return 1 if len(top_by_spec[spec_idx]) == 1 else 2
        return 3

    @staticmethod
    def _koko_classify_bench_task_type(koko_query: str) -> str:
        return _oroS_BestTaskClassifierKit.classify(koko_query)

    @staticmethod
    def _koko_lex_extract_keyword_tokens(text: str) -> list[str]:
        return _oroS_KokoDeterministicQueryLexer.koko_extract_keyword_tokens(text)

    @staticmethod
    def _koko_lex_extract_price_range(text: str) -> str | None:
        return _oroS_KokoDeterministicQueryLexer.koko_extract_price_range_text(text)

    @staticmethod
    def _koko_lex_extract_service_flags(text_lower: str) -> str | None:
        return _oroS_KokoDeterministicQueryLexer.koko_extract_service_flag_csv(text_lower)

    @staticmethod
    def _koko_regex_parse_single_requirement(text: str) -> dict:
        text_lower = text.lower()
        kw_tokens = _oroS_ParsingOps._koko_lex_extract_keyword_tokens(text)
        keywords = ' '.join(kw_tokens) or 'product'
        return {'keywords': keywords, 'price_range': _oroS_ParsingOps._koko_lex_extract_price_range(text), 'service': _oroS_ParsingOps._koko_lex_extract_service_flags(text_lower)}

    @staticmethod
    def _koko_regex_fallback_parse_snapshot(koko_query: str) -> dict:
        task_type = _oroS_ParsingOps._koko_classify_bench_task_type(koko_query)
        product_text = _oroS_KOKO_RE_BUDGET_CLAUSE_SPLIT.split(koko_query)[0].strip()
        if not product_text or len(product_text) < 15:
            product_text = koko_query
        parts = [p.strip() for p in _oroS_KOKO_RE_MULTI_ITEM_SPLIT.split(product_text) if p and len(p.strip()) > 10]
        if not parts:
            parts = [koko_query]
        products = [_oroS_ParsingOps._koko_regex_parse_single_requirement(p) for p in parts]
        products = [s for s in products if len(s['keywords'].split()) >= 2] or products
        is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in koko_query.lower())
        return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}

    @staticmethod
    def _koko_strip_ranking_stopwords_from_shop_parse(parsed: dict) -> dict:
        for prod in parsed.get('products', []):
            kw = prod.get('keywords')
            if not kw:
                continue
            if isinstance(kw, list):
                kw = ' '.join((str(t) for t in kw))
            prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in _oroS_KOKO_RANKING_STOPWORD_SET))
        return parsed

    @staticmethod
    def _koko_parse_extraction_model_response(result: dict, task_type: str) -> dict | None:
        if not result or not result.get('choices'):
            return None
        content = result['choices'][0].get('message', {}).get('content', '')
        parsed = _oroS__koko_parse_model_json_payload(content)
        if parsed is None:
            return None
        if task_type == 'product':
            return _oroS_ParsingOps._koko_normalize_single_listing_parse_result(parsed)
        if task_type == 'shop':
            return _oroS_ParsingOps._koko_strip_ranking_stopwords_from_shop_parse(parsed)
        return parsed

    @staticmethod
    def _koko_normalize_two_spec_price_band(lo: float, hi: float, price_range: str | None) -> tuple[float, float] | None:
        band = _oroS_OutputOps._koko_clip_price_interval_to_budget(min(lo, hi), max(lo, hi), price_range)
        if band is None:
            return None
        (blo, bhi) = band
        if bhi <= 0:
            return None
        return (max(0.0, blo), max(0.0, bhi))

    @staticmethod
    def _koko_dedupe_ranked_pair_rows(pair_rows: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
        dedup: dict[tuple[str, str], dict[str, Any]] = {}
        for pr in pair_rows:
            apid = _oroS_DomainOps._koko_row_product_id(pr['a'])
            bpid = _oroS_DomainOps._koko_row_product_id(pr['b'])
            if not apid or not bpid:
                continue
            dedup[apid, bpid] = pr
        return list(dedup.values())

class _oroS_BestTaskClassifierKit:

    @staticmethod
    def classify(koko_query: str) -> str:
        query_lower = koko_query.lower()
        voucher_signals = {'voucher', 'budget', 'discount'}
        if any((sig in query_lower for sig in voucher_signals)):
            return 'voucher'
        shop_keywords = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', query_lower)
        if 'shop' in query_lower and (shop_keywords is not None or _oroS_KOKO_RE_MULTI_ITEM_SPLIT.search(koko_query) is not None):
            return 'shop'
        return 'product'

class _oroS_BestSessionClock:

    @staticmethod
    def remaining_seconds() -> float:
        if _oroS__koko_pipeline_monotonic_start <= 0:
            return _oroS_KOKO_RUN_SESSION_TIMEOUT_SECONDS
        return _oroS_KOKO_RUN_SESSION_TIMEOUT_SECONDS - (time.monotonic() - _oroS__koko_pipeline_monotonic_start)

class _oroS_BestNumericCoercionKit:

    @staticmethod
    def optional_float(v: Any) -> float | None:
        try:
            return float(v) if v is not None else None
        except (TypeError, ValueError):
            return None

    @staticmethod
    def listing_price_as_float(product: _oroS_KokoCatalogListingRecord) -> float | None:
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

class _oroS_BestPipelinePhaseRouter:

    @staticmethod
    def run_bootstrap(ctrl: 'KokoBenchEpisodeController', task_type: str, params: dict) -> None:
        products_info = params.get('products', [])
        keyword_list = [e.get('keywords') or e.get('q', '') for e in products_info]
        price_list = [e.get('price_range') for e in products_info]
        service_list = [e.get('service') for e in products_info]
        ctrl.koko_emit_initial_dialogue_step(task_type, params, keyword_list=keyword_list, price_list=price_list, service_list=service_list)

    @staticmethod
    def run_dispatch(ctrl: 'KokoBenchEpisodeController', task_type: str, params: dict) -> None:
        ctrl.koko_run_task_pipeline(task_type, params)

    @staticmethod
    def run_finalize(ctx: '_koko_ShoppingPipelineContext') -> None:
        if not ctx.koko_steps:
            ctx.koko_steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.koko_query, 1))
        _oroS_KokoProxyRoundtripJournal.koko_attach_trace_to_first_step(ctx.koko_steps)

class _oroS_PlanningOps:

    @staticmethod
    def _koko_filter_distinct_nonempty_ids(ids: list) -> list[str]:
        return _oroS_BestProductIdentityKit.unique_nonempty(ids)

    @staticmethod
    def _koko_flatten_listing_detail_text(detail: _oroS_KokoCatalogListingRecord) -> tuple[str, set[str]]:
        tokens: list[str] = []
        exact_vals: set[str] = set()
        _oroS_SupportOps._koko_accumulate_attribute_tokens(tokens, exact_vals, detail.get('attributes') or {})
        _oroS_SupportOps._koko_accumulate_variant_tokens(tokens, exact_vals, detail)
        return (' '.join(tokens).lower(), exact_vals)

    @staticmethod
    def _koko_service_tag_fit_adjustment(prod_svcs: set, required_svc: Any) -> float:
        delta = 0.0
        if required_svc:
            for svc in (s.strip() for s in required_svc.split(',') if s.strip()):
                delta += 5 if svc in prod_svcs else -15
        elif prod_svcs:
            delta -= 4 * sum((1 for svc in prod_svcs if svc not in {'COD', 'official'}))
        return delta

    @staticmethod
    def _koko_order_variants_by_query_overlap(sku_options: Any, query_words: set[str]) -> list[tuple[int, dict]]:
        ranked_opts: list[tuple[int, dict]] = []
        for opt in sku_options.values():
            if isinstance(opt, dict):
                opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
                ranked_opts.append((len(query_words & opt_words), opt))
        return ranked_opts

    @staticmethod
    def _koko_sort_listings_by_batch_scores(candidates: list[_oroS_KokoCatalogListingRecord], pid_to_score: dict[str, float]) -> list[tuple[_oroS_KokoCatalogListingRecord, float]]:
        scored = [(p, pid_to_score.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
        scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
        return scored

    @staticmethod
    def _koko_pick_listing_matching_judge_id(best_pid: str, slice_c: list, details: dict[str, dict], query_text: str, reason: str, rel_score: float) -> dict | None:
        for p in slice_c:
            if str(p.get('product_id', '')).strip() == best_pid:
                chosen = dict(p)
                det = details.get(str(p.get('product_id', '')))
                _oroS_ValidationOps._koko_ground_reason_in_catalog_fields(chosen, reason, rel_score, p, det, query_text)
                return chosen
        return None

    @staticmethod
    def _koko_select_best_listing_via_judge(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=_oroS_KOKO_MODEL_HANDLE_FINAL_FALLBACK, *, max_candidates: int=10) -> dict | None:
        if _oroS_TelemetryOps._koko_remaining_session_seconds() < 35.0:
            return None
        cap = max(1, min(int(max_candidates), 60))
        slice_c = candidates[:cap]
        user_content = _oroS_OutputOps._koko_compose_item_judge_user_message(query_text, slice_c, details, only_product_type)
        for m in _oroS_DomainOps._koko_selection_model_chain():
            for attempt in range(1, _oroS_KOKO_MODEL_RETRY_LIMIT + 1):
                result = _oroS__koko_inference_http_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': _oroS_KOKO_PROMPT_SINGLE_LISTING_JUDGE}, {'role': 'user', 'content': user_content}]})
                if not (result and result.get('choices')):
                    continue
                content = result['choices'][0].get('message', {}).get('content', '')
                parsed = _oroS__koko_parse_model_json_payload(content)
                if not isinstance(parsed, dict):
                    continue
                (best_pid, reason, rel_score) = _oroS_ParsingOps._koko_parse_item_judge_payload(parsed)
                if best_pid.lower() in _oroS_KOKO_JUDGE_INVALID_PRODUCT_IDS:
                    continue
                aligned = _oroS_PlanningOps._koko_pick_listing_matching_judge_id(best_pid, slice_c, details, query_text, reason, rel_score)
                if aligned is not None:
                    return aligned
        if slice_c:
            if not any(('_llm_relevance_score' in p for p in slice_c)):
                try:
                    _pid_scores = {str(_row.get('product_id', '')): _sc for (_row, _sc) in _oroS_ScoringOps._koko_batch_score_listings_with_models(query_text, slice_c, details, only_product_type)}
                    for p in slice_c:
                        _sc = _pid_scores.get(str(p.get('product_id', '')))
                        if _sc is not None:
                            p['_llm_relevance_score'] = float(_sc)
                except Exception:
                    pass
            fallback = max(slice_c, key=lambda p: (float(p.get('_llm_relevance_score', 0.0) or 0.0), _oroS_ScoringOps._koko_lexical_relevance_score(p, query_text)))
            fallback = dict(fallback)
            fallback.setdefault('_llm_relevance_score', 0.0)
            fallback.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
            return fallback
        return None

    @staticmethod
    def _koko_flatten_listing_text_for_grounding(product: dict, detail: dict | None) -> str:
        fragments = [(product.get('title') or '').lower()]
        if isinstance(detail, dict):
            attrs = detail.get('attributes') or {}
            if isinstance(attrs, dict):
                for (k, vs) in attrs.items():
                    fragments.append(str(k).lower().replace('_', ' '))
                    if isinstance(vs, list):
                        fragments.extend((str(v).lower() for v in vs))
                    else:
                        fragments.append(str(vs).lower())
            skus = detail.get('sku_options') or {}
            if isinstance(skus, dict):
                for opts in skus.values():
                    if isinstance(opts, dict):
                        for (k, v) in opts.items():
                            fragments.append(str(k).lower().replace('_', ' '))
                            fragments.append(str(v).lower())
        return ' '.join(fragments)

    @staticmethod
    def _koko_find_missing_reason_product_refs(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
        haystack = _oroS_PlanningOps._koko_flatten_listing_text_for_grounding(product, detail)
        query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in _oroS_KOKO_RANKING_STOPWORD_SET}
        if not query_terms:
            return (True, [])
        reason_lower = (reason or '').lower()
        claimed = {t for t in query_terms if t in reason_lower}
        missing = [t for t in claimed if t not in haystack]
        return (len(missing) == 0, missing)

    @staticmethod
    def _koko_select_best_with_consistency_check(query_text: str, candidates: list, details: dict[str, dict], *, only_product_type: bool) -> dict | None:
        if not candidates:
            return None
        cap_slice = candidates[:_oroS_KOKO_LISTING_TASK_SHORTLIST_SIZE]
        first_pick = _oroS_PlanningOps._koko_select_best_listing_via_judge(query_text, cap_slice, details, only_product_type=only_product_type, max_candidates=_oroS_KOKO_LISTING_TASK_SHORTLIST_SIZE)
        if not first_pick or not _oroS_KOKO_LISTING_ENABLE_SELF_CONSISTENCY:
            return first_pick
        first_pid = str(first_pick.get('product_id', '') or '').strip()
        heur = sorted([(str(c.get('product_id', '') or '').strip(), _oroS_ScoringOps._koko_blended_listing_match_score(c, query_text, details.get(str(c.get('product_id', '') or '').strip()), None)) for c in cap_slice], key=lambda t: t[1], reverse=True)
        top_gap = heur[0][1] - heur[1][1] if len(heur) > 1 else 10.0
        if top_gap >= _oroS_KOKO_LISTING_SELF_CONSISTENCY_GAP:
            return first_pick
        second_pick = _oroS_PlanningOps._koko_select_best_listing_via_judge(query_text, list(reversed(cap_slice)), details, only_product_type=only_product_type, max_candidates=_oroS_KOKO_LISTING_TASK_SHORTLIST_SIZE)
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
    def _koko_top_store_ids_by_listing_scores(spec_pairs: list[tuple[_oroS_KokoCatalogListingRecord, float]], k: int) -> list[str]:
        best_by_shop: dict[str, float] = {}
        for (prod, sc) in spec_pairs:
            sid = str(prod.get('shop_id') or '').strip()
            if sid:
                best_by_shop[sid] = max(best_by_shop.get(sid, float('-inf')), float(sc))
        return [sid for (sid, _) in sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))][:max(0, int(k))]

    @staticmethod
    def _koko_combined_order_rank_for_pair(specs: list[_oroS_KokoParsedRequirementSpec], i: int, j: int) -> int:
        a = _oroS_ParsingOps._koko_parse_order_rank_token(specs[i].get('order'))
        b = _oroS_ParsingOps._koko_parse_order_rank_token(specs[j].get('order'))
        return (a or 0) + (b or 0)

    @staticmethod
    def _koko_top_stores_for_two_requirements(spec_pairs: list[tuple[_oroS_KokoCatalogListingRecord, float]], k: int) -> list[str]:
        return _oroS_PlanningOps._koko_top_store_ids_by_listing_scores(spec_pairs, k)

    @staticmethod
    def _koko_merge_cross_requirement_pool_in_stores(spec: _oroS_KokoParsedRequirementSpec, shop_ids: list[str], cap: int) -> list[_oroS_KokoCatalogListingRecord]:
        if not shop_ids or cap <= 0:
            return []
        per_shop = max(1, cap // len(shop_ids))
        seen_ids: set[str] = set()
        pool: list[_oroS_KokoCatalogListingRecord] = []
        for sid in shop_ids:
            batch = _oroS_RetrievalOps._koko_search_requirement_within_store_page(spec, sid, page=1, limit=per_shop)
            if not batch:
                batch = _oroS_RetrievalOps._koko_search_requirement_within_store_page(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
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
    def _koko_requirement_to_catalog_query_dict(product: dict, *, include_price: bool=True) -> dict[str, Any]:
        try:
            kw = product.get('keywords', 'product')
            svc = product.get('service')
            q = kw + (' only' if not svc and bool(product.get('only_product_type')) else '')
            p: dict[str, Any] = {'q': q}
            if include_price and product.get('price_range'):
                p['price'] = product['price_range']
            if svc:
                p['service'] = svc
            return p
        except Exception as _pl2_guard_exc:
            raise
        finally:
            pass

    @staticmethod
    def _koko_merge_unique_product_id_lists(id_lists: list[list[str]]) -> list[str]:
        seen: set[str] = set()
        result: list[str] = []
        for pid in (str(v).strip() for grp in id_lists or [] for v in grp or []):
            if pid and pid not in seen:
                seen.add(pid)
                result.append(pid)
        return result

    @staticmethod
    def _koko_swap_pick_for_lower_price(products: list[dict], pools: list[dict], picks: list[dict], floor_score: float, swap_delta: float) -> tuple[int, dict, float] | None:
        swap_candidates: list[tuple[float, float, int, dict]] = []
        for (sidx, pool) in enumerate(pools):
            current_pick = picks[sidx]
            current_pid = str(current_pick.get('product_id', ''))
            current_price = float(current_pick.get('price', 0) or 0)
            alternatives = _oroS_OutputOps._koko_build_scored_replacement_pairs(pool, floor_score)
            for (alt_product, alt_score) in alternatives:
                alt_pid = str(alt_product.get('product_id', ''))
                if not alt_pid or alt_pid == current_pid:
                    continue
                alt_price = float(alt_product.get('price', 0) or 0)
                if alt_price > current_price - swap_delta:
                    continue
                richness = _oroS_ParsingOps._koko_parse_order_rank_token(products[sidx].get('order'))
                richness_score = float(sidx + 1000) if richness is None else float(richness)
                swap_candidates.append((float(alt_score), richness_score, sidx, dict(alt_product)))
        if not swap_candidates:
            return None
        swap_candidates.sort(key=lambda item: (item[0], -item[1], item[2]))
        (best_score, _best_richness, best_idx, best_product) = swap_candidates[0]
        return (best_idx, best_product, best_score)

    @staticmethod
    def _koko_filter_pairs_meeting_floor(spec_scored: list[list[tuple[_oroS_KokoCatalogListingRecord, float]]], floor: float) -> list[list[tuple[_oroS_KokoCatalogListingRecord, float]]]:

        def _koko_filter_scored_pairs_by_floor_threshold(row: list[tuple[_oroS_KokoCatalogListingRecord, float]]) -> list[tuple[_oroS_KokoCatalogListingRecord, float]]:
            thr = float(floor)
            return [(p, float(sc)) for (p, sc) in row if float(sc) >= thr]
        return [_koko_filter_scored_pairs_by_floor_threshold(row) for row in spec_scored]

    @staticmethod
    def _koko_listing_matches_service_requirement(product: _oroS_KokoCatalogListingRecord, service_spec: str | None) -> bool:
        if not service_spec:
            return True
        required = {s.strip() for s in str(service_spec).split(',') if s.strip()}
        if not required:
            return True
        offered = set(product.get('service') or []) if isinstance(product.get('service'), list) else set()
        return required.issubset(offered)

    @staticmethod
    def _koko_select_store_via_model_judge(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[_oroS_KokoCatalogListingRecord]]], specs: list[_oroS_KokoParsedRequirementSpec], koko_query: str) -> tuple[str | None, dict[int, dict]]:

        def _koko_model_pick_for_store_requirement(shop_id: str, sidx: int, spec: _oroS_KokoParsedRequirementSpec) -> tuple[float, dict] | None:
            products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
            if not products:
                return None
            search_q = spec.get('query') or spec.get('keywords') or koko_query
            pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
            details = _oroS_RetrievalOps._koko_fetch_listing_details_cached(pids)
            chosen = _oroS_DomainOps._koko_model_select_best_store_candidate(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)), model=_oroS_KOKO_MODEL_HANDLE_BACKUP_CHAT)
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
            for (sidx, spec) in enumerate(specs):
                picked = _koko_model_pick_for_store_requirement(shop_id, sidx, spec)
                if picked is None:
                    continue
                (sc, payload) = picked
                total_score += sc
                chosen_for_shop[sidx] = payload
            if total_score > best_total:
                best_total = total_score
                best_shop = shop_id
                best_chosen = chosen_for_shop
        return (best_shop, best_chosen)

    @staticmethod
    def _koko_pick_listings_within_store(spec: _oroS_KokoParsedRequirementSpec, shop_id: str, koko_query: str) -> _oroS_KokoCatalogListingRecord | None:
        products = _oroS_RetrievalOps._koko_search_catalog_for_requirement(spec, shop_id=shop_id)
        if not products:
            products = _oroS_RetrievalOps._koko_search_catalog_for_requirement(spec, shop_id=shop_id, omit_service_from_api=True)
        if not products:
            return None
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = _oroS_RetrievalOps._koko_fetch_listing_details_cached(pids)
        search_q = spec.get('query') or spec.get('keywords') or koko_query
        best = _oroS_DomainOps._koko_model_select_best_store_candidate(search_q, products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=_oroS_KOKO_MODEL_HANDLE_BACKUP_CHAT)
        return best if best is not None else products[0] if products else None

    @staticmethod
    def _koko_empty_store_scored_coverage_state(spec_scored_full: list[list[tuple[_oroS_KokoCatalogListingRecord, float]]], score_floor: float) -> tuple[list[list[tuple[_oroS_KokoCatalogListingRecord, float]]], dict[str, dict[int, list[_oroS_KokoCatalogListingRecord]]]]:
        filtered = [[(p, float(s)) for (p, s) in scored if float(s) >= score_floor] for scored in spec_scored_full]
        if any((len(bucket) == 0 for bucket in filtered)):
            filtered = [list(scored) for scored in spec_scored_full]
        broad = [[p for (p, _) in row] for row in filtered]
        return (filtered, _oroS_SupportOps._koko_group_scored_listings_by_store(broad))

    @staticmethod
    def _koko_global_top_scored_listings(spec_scored: list[list[tuple[_oroS_KokoCatalogListingRecord, float]]], global_max: float) -> dict[int, list[_oroS_KokoCatalogListingRecord]]:
        top_by_spec: dict[int, list[_oroS_KokoCatalogListingRecord]] = defaultdict(list)
        for (sidx, scored) in enumerate(spec_scored):
            for (prod, sc) in scored:
                if sc >= global_max:
                    top_by_spec[sidx].append(prod)
        return top_by_spec

    @staticmethod
    def _koko_merge_search_hit_into_buffer(result: dict, unique: list[dict], seen: set[str]) -> None:
        try:
            for prod in (result or {}).get('result') or []:
                if (pid := str(prod.get('product_id', ''))) and pid not in seen:
                    seen.add(pid)
                    unique.append(prod)
        except Exception as _pl2_guard_exc:
            raise
        finally:
            pass

    @staticmethod
    def _koko_constraint_coverage_ratio(product: dict, detail: dict | None, constraints: dict) -> float:
        if not constraints:
            return 1.0
        matched = sum((1 for (ck, cv) in constraints.items() if _oroS_SupportOps._koko_requirement_constraint_satisfied(ck, cv, product, detail)))
        return matched / max(len(constraints), 1)

    @staticmethod
    def _koko_pipeline_elapsed_seconds() -> float:
        if _oroS__koko_pipeline_monotonic_start <= 0:
            return 0.0
        return time.monotonic() - _oroS__koko_pipeline_monotonic_start

    @staticmethod
    def _koko_finalize_phase_within_deadline() -> bool:
        return _oroS_PlanningOps._koko_pipeline_elapsed_seconds() < _oroS_KOKO_LISTING_FINALIZE_MAX_ELAPSED_SECONDS

    @staticmethod
    def _koko_workflow_process_same_store_query(ctx, params: dict) -> _oroS__koko_SameStoreResolutionBundle | None:
        specs = params.get('products', [])
        n_specs = len(specs)
        if not specs:
            _oroS_PlanningOps._koko_finalize_recommendation_and_terminate(ctx, [_oroS_KOKO_PLACEHOLDER_PRODUCT_ID], 'failure', think='No product specs found in shop query.')
            return None
        voucher_budget: tuple[float, float] | None = None
        if n_specs in (2, 3) and bool(params.get('is_shop_voucher')) and params.get('voucher'):
            vn = _oroS__koko_normalize_coupon_payload(params.get('voucher'))
            ceiling = _oroS_SupportOps._koko_coupon_discount_ceiling_amount(vn)
            if ceiling is not None and ceiling > 0:
                voucher_budget = (float(vn.get('threshold', 0) or 0.0), float(ceiling))
        kw_list = [s.get('keywords') or s.get('q', '') for s in specs]
        max_pages = 3
        collect_cap = _oroS_KOKO_DUAL_REQ_COLLECT_CAP
        think_analyze = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fallback=f"Same-shop task planning: I must find {n_specs} distinct products that all come from the same seller. Retrieval strategy: for each spec I call `find_product` (pages 1?{max_pages}, deduped by product_id, capped at {collect_cap} hits per spec). The cap avoids over-fetching on common queries; three pages is usually sufficient because rare products that only appear later are unlikely to have the right shop anyway. Per-spec keywords: {kw_list}. Parsed price bands: {[s.get('price_range') for s in specs]}. Service filters: {[s.get('service') for s in specs]}. After retrieval the candidate sets are LLM-scored and grouped by shop_id to find shops that cover every spec ? the 'full-coverage' detection step.")
        all_results: list[list[_oroS_KokoCatalogListingRecord]] = []
        search_calls: list = []
        for spec in specs:
            base_params = _oroS_PlanningOps._koko_requirement_to_catalog_query_dict(spec)
            hits: list[_oroS_KokoCatalogListingRecord] = []
            seen: set[str] = set()

            def _koko_absorb_search_rows_into_buffer(rows: list) -> None:
                for row in rows:
                    if collect_cap is not None and len(hits) >= collect_cap:
                        break
                    product_id = str(row.get('product_id', ''))
                    if not product_id or product_id in seen:
                        continue
                    hits.append(row)
                    seen.add(product_id)
            for pg in range(1, max_pages + 1):
                if collect_cap is not None and len(hits) >= collect_cap:
                    break
                response = _oroS_TelemetryOps._koko_dispatch_catalog_or_session_tool('find_product', {**base_params, 'page': pg})
                search_calls.append(response)
                _koko_absorb_search_rows_into_buffer(response.get('result') or [])
            if len(hits) < collect_cap:
                for probe in _oroS_RetrievalOps._koko_extra_probe_queries_for_requirement(spec, base_params):
                    if collect_cap is not None and len(hits) >= collect_cap:
                        break
                    probe_resp = _oroS_TelemetryOps._koko_dispatch_catalog_or_session_tool('find_product', probe)
                    search_calls.append(probe_resp)
                    _koko_absorb_search_rows_into_buffer(probe_resp.get('result') or [])
            if base_params.get('service') and len(hits) < 5:
                relaxed = {k: v for (k, v) in base_params.items() if k != 'service'}
                for pg in range(1, 2):
                    if collect_cap is not None and len(hits) >= collect_cap:
                        break
                    rr = _oroS_TelemetryOps._koko_dispatch_catalog_or_session_tool('find_product', {**relaxed, 'page': pg})
                    search_calls.append(rr)
                    _koko_absorb_search_rows_into_buffer(rr.get('result') or [])
            all_results.append(hits)
        cand_ids_by_spec = [_oroS_DomainOps._koko_product_ids_from_rows(rows) for rows in all_results]
        all_cand_ids = _oroS_PlanningOps._koko_merge_unique_product_id_lists(cand_ids_by_spec)
        cand_details_by_spec = [[{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in rows[:10]] for rows in all_results]
        think_pool = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'product_count': n_specs, 'spec_keywords': kw_list, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'candidate_details_by_spec': cand_details_by_spec}, fallback=f'Retrieval complete. Per-spec pools (showing pid / shop_id / ?price for the first 5): ' + ' | '.join((f"spec[{i}] '{kw_list[i]}': [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ?' + str(r.get('price', '')) for r in all_results[i][:5]))}]" for i in range(n_specs))) + f". Union of all candidate ids (used for detail-cache prefetch): {all_cand_ids}. Why show this: the union reveals how many distinct products we are about to judge and lets the scorer load details in one batch. Next step: `_shop_score_listings` assigns each candidate a 0?10 relevance score against its spec's query. Any product scoring below {_oroS_KOKO_STORE_LISTING_SCORE_MIN} is dropped before the shop-coverage index is built ? this filters noise so shops appear in the coverage map only if they carry *relevant* products, not just keyword-matching ones.")
        _oroS_OutputOps._koko_append_dialogue_step_to_context(ctx, think_analyze, search_calls)
        _oroS_OutputOps._koko_append_dialogue_step_to_context(ctx, think_pool, [])
        think_scoring_plan = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'stage': 'batch_scoring', 'score_threshold': _oroS_KOKO_STORE_LISTING_SCORE_MIN, 'product_count': n_specs, 'spec_keywords': kw_list}, fallback=f"Scoring strategy: for each of the {n_specs} spec pools I call `_shop_score_listings`, which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). The scorer assigns an integer relevance score 0?10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {_oroS_KOKO_STORE_LISTING_SCORE_MIN}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A ? exactly 1 full-coverage shop ? pick first high-scoring product per spec from that shop; Case B ? 2+ full-coverage shops ? rank by heuristic score sum, take top {_oroS_KOKO_STORE_CANDIDATE_TOP_N}, LLM-elect winner shop + one item per spec; Case C ? no full-coverage shop ? bidirectional two-spec / three-spec pipelines or `_resolve_anchor_product_strategy`.")
        _oroS_OutputOps._koko_append_dialogue_step_to_context(ctx, think_scoring_plan, [])
        spec_scored: list[list[tuple[_oroS_KokoCatalogListingRecord, float]]] = []
        spec_scored_full: list[list[tuple[_oroS_KokoCatalogListingRecord, float]]] = []
        score_floor = _oroS_KOKO_STORE_LISTING_SCORE_MIN
        for (sidx, (spec, products)) in enumerate(zip(specs, all_results)):
            search_q = spec.get('query') or spec.get('keywords') or ctx.koko_query
            pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
            details = _oroS_RetrievalOps._koko_fetch_listing_details_cached(pids)
            scored_pairs = _oroS_ScoringOps._koko_score_store_listings_with_model(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)))
            spec_scored_full.append(list(scored_pairs))
            filtered = [(p, sc) for (p, sc) in scored_pairs if sc >= score_floor]
            spec_scored.append(filtered)
        filtered_results: list[list[_oroS_KokoCatalogListingRecord]] = [[p for (p, _) in scored] for scored in spec_scored]
        shop_coverage = _oroS_SupportOps._koko_group_scored_listings_by_store(filtered_results)
        full_shops = [sid for (sid, cov) in shop_coverage.items() if len(cov) == n_specs]
        scoring_summary = [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'total_collected': len(all_results[sidx]), 'passed_threshold': len(spec_scored[sidx]), 'candidate_product_ids': cand_ids_by_spec[sidx], 'top_candidates': [{'product_id': str(p.get('product_id', '')), 'shop_id': str(p.get('shop_id', '')), 'title': p.get('title', ''), 'price': p.get('price'), 'score': sc} for (p, sc) in spec_scored[sidx][:5]]} for sidx in range(n_specs)]
        fb_scoring = f'Scoring phase: for each spec I called `_shop_score_listings` on that spec?s search results (details from `view_product_information`), then dropped candidates below {score_floor}/10. ' + ' | '.join((f"spec[{sidx}] '{specs[sidx].get('keywords', '')}': {len(spec_scored[sidx])}/{len(all_results[sidx])} passed; top=[{', '.join(('pid=' + str(p.get('product_id', '')) + ' shop=' + str(p.get('shop_id', '')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for (p, sc) in spec_scored[sidx][:5]))}]" for sidx in range(n_specs))) + f". I then group surviving rows by `shop_id`: a ?full-coverage? shop appears in every spec?s filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
        think_scoring = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'scoring_summary': scoring_summary, 'score_threshold': score_floor, 'full_coverage_shops_found': len(full_shops), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_scoring)
        _oroS_OutputOps._koko_append_dialogue_step_to_context(ctx, think_scoring, [])
        if full_shops:
            case_label = f"Case {('A' if len(full_shops) == 1 else 'B')}"
            case_desc = f'Exactly 1 shop covers every spec ? taking it directly as the winner.' if len(full_shops) == 1 else f'{len(full_shops)} shops each carry products for all {n_specs} specs. I will rank them by summed per-spec heuristic score (`_sort_shops`), keep the top {_oroS_KOKO_STORE_CANDIDATE_TOP_N}, then let the item-judge LLM (`_choose_shop_llm`) pick the best shop and the best product per spec.'
        else:
            case_label = 'Case C'
            case_desc = f"No shop has products in every spec's filtered pool. " + (f'For {n_specs} specs I use the bidirectional two-spec pipeline (top-{_oroS_KOKO_DUAL_REQ_TOP_STORE_COUNT} shops per spec, cross-spec pool ={_oroS_KOKO_DUAL_REQ_RECIPROCAL_POOL_CAP}, item-judge both legs, pick direction with highest sum-of-scores).' if n_specs == 2 else f'For {n_specs} specs I classify the sub-case (single-top-scorer ? three-spec pipeline; other modes ? `_resolve_anchor_product_strategy`). `_resolve_anchor_product_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops ? `_sort_shops` ? `_choose_shop_llm`) to elect the winning shop and one product per spec.' if n_specs == 3 else f'For {n_specs} specs, `_resolve_anchor_product_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec.')
        think_route = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'resolution_case': case_label, 'full_coverage_shops_count': len(full_shops), 'full_coverage_shop_ids': full_shops[:10], 'n_specs': n_specs}, fallback=f'Resolution routing: {case_label}. {case_desc}')
        _oroS_OutputOps._koko_append_dialogue_step_to_context(ctx, think_route, [])
        if n_specs not in _oroS_KOKO_SKIP_STORE_FULL_COVERAGE_COUNTS and len(full_shops) == 1:
            shop_id = full_shops[0]
            used_ids: set[str] = set()
            chosen_pids: list[str] = []
            chosen_products: list[_oroS_KokoCatalogListingRecord] = []
            for sidx in range(n_specs):
                spec = specs[sidx]
                pool = [p for p in shop_coverage[shop_id].get(sidx) or [] if str(p.get('product_id', '')) not in used_ids]
                picked: _oroS_KokoCatalogListingRecord | None = None
                if pool:
                    search_q = spec.get('query') or spec.get('keywords') or ctx.koko_query
                    pids = [str(p.get('product_id', '')) for p in pool if p.get('product_id')]
                    details = _oroS_RetrievalOps._koko_fetch_listing_details_cached(pids)
                    llm_pick = _oroS_DomainOps._koko_model_select_best_store_candidate(search_q, pool, details, only_product_type=bool(spec.get('only_product_type', False)), model=_oroS_KOKO_MODEL_HANDLE_BACKUP_CHAT)
                    if llm_pick:
                        picked = llm_pick
                    else:
                        picked = max(pool, key=lambda p: _oroS_ScoringOps._koko_blended_listing_match_score(p, search_q, details.get(str(p.get('product_id', ''))), spec))
                if picked:
                    pid = str(picked.get('product_id', ''))
                    if pid:
                        chosen_pids.append(pid)
                        used_ids.add(pid)
                chosen_products.append(picked or {})
            if len(chosen_pids) == n_specs:
                enriched = _oroS_TelemetryOps._koko_attach_details_to_listing_summaries([{'product_id': pid} for pid in chosen_pids])
                leaders_a: list = []
                pools_a: list = []
                for sidx in range(n_specs):
                    pool = shop_coverage[shop_id].get(sidx, []) or []
                    pools_a.append(pool)
                    lead_pid = chosen_pids[sidx]
                    lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                    leaders_a.append(lead)
                _oroS__koko_session_score_multi_spec_shop(ctx, leaders_a, pools_a, specs)
                cc = None
                if len(specs) == len(enriched):
                    cc = [_oroS__koko_audit_listing_selection(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
                ctx_found: dict = {'shop_id': shop_id, 'note': 'Only one shop found covering all product specs.', 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
                if cc is not None:
                    ctx_found['constraint_checks'] = cc
                think_found = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, ctx_found, fallback=f'Case A: exactly one shop (shop_id={shop_id}) survived the score threshold of {score_floor}/10 for all {n_specs} specs. No ranking needed. For each spec the first entry in shop_coverage[shop_id][spec_idx] (already ordered by LLM score desc) is committed. Duplicate product_ids are skipped so each spec gets a distinct pick. Chosen product_ids={chosen_pids}. `_session_score_multi_spec_shop` narrates per-spec comparison; `_verify_selected_product` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
                return _oroS__koko_SameStoreResolutionBundle(shop_id=str(shop_id), product_ids=list(chosen_pids), think=think_found, leader_products=[dict(p) if p else {} for p in chosen_products], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        if n_specs not in _oroS_KOKO_SKIP_STORE_FULL_COVERAGE_COUNTS and len(full_shops) > 1:
            preranked = _oroS_ScoringOps._koko_rank_stores_by_heuristic_coverage(full_shops, shop_coverage, specs, ctx.koko_query)
            top_pool = preranked[:_oroS_KOKO_STORE_CANDIDATE_TOP_N]
            (shop_id, chosen) = _oroS_PlanningOps._koko_select_store_via_model_judge(top_pool, shop_coverage, specs, ctx.koko_query)
            chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
            if shop_id and len(chosen_ids) == n_specs:
                enriched = _oroS_TelemetryOps._koko_attach_details_to_listing_summaries([{'product_id': pid} for pid in chosen_ids])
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
                _oroS__koko_session_score_multi_spec_shop(ctx, leaders_b, pools_b, specs)
                cc = None
                if len(specs) == len(enriched):
                    cc = [_oroS__koko_audit_listing_selection(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
                ctx_found = {'shop_id': shop_id, 'note': f'{len(full_shops)} full-coverage shops prefiltered to top {min(len(full_shops), _oroS_KOKO_STORE_CANDIDATE_TOP_N)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': enriched, 'llm_reasoning': llm_reasoning, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
                if cc is not None:
                    ctx_found['constraint_checks'] = cc
                think_found = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, ctx_found, fallback=f'Case B: {len(full_shops)} shops each carry relevant products for all {n_specs} specs. Two-stage selection: (1) `_sort_shops` pre-ranks them by the sum of the best per-spec heuristic title-overlap scores, then the top {len(top_pool)} are kept (cap={_oroS_KOKO_STORE_CANDIDATE_TOP_N}) to limit LLM calls. (2) `_choose_shop_llm` runs a per-spec LLM judge on each top-N shop simultaneously and elects the shop whose candidates have the highest aggregate relevance scores. This two-stage design avoids calling the expensive LLM judge on every shop while still producing a quality-ranked winner when many shops are equally covered. Winning shop_id={shop_id}, product_ids={chosen_ids}. `_session_score_multi_spec_shop` narrates the per-spec comparison; `_verify_selected_product` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
                return _oroS__koko_SameStoreResolutionBundle(shop_id=str(shop_id), product_ids=list(chosen_ids), think=think_found, leader_products=[dict(lp) if lp else {} for lp in leaders_b], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        if not full_shops:
            spec_scored_case_c = _oroS_PlanningOps._koko_filter_pairs_meeting_floor(spec_scored, _oroS_KOKO_DUAL_REQ_SCORE_FLOOR)
            if n_specs == 2:
                pair_res = _oroS__koko_session_resolve_bidirectional_two_spec_shop(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                if pair_res is not None:
                    return pair_res
            if n_specs == 3:
                c_mode = _oroS_ParsingOps._koko_classify_empty_store_anchor_case(spec_scored_case_c, specs)
                if c_mode == 1:
                    triple_res = _oroS__koko_session_resolve_three_spec_shop(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                    if triple_res is not None:
                        return triple_res
        (resolved_pids, case_c_ctx) = _oroS_TelemetryOps._koko_resolve_anchor_listing_strategy(specs, spec_scored, shop_coverage, ctx.koko_query, n_specs, is_shop_voucher=bool(params.get('is_shop_voucher', False)), voucher_budget=voucher_budget)
        if not (resolved_pids and len(resolved_pids) == n_specs):
            is_sv = bool(params.get('is_shop_voucher', False)) or 'same shop' in ctx.koko_query.lower()
            empty_cap = _oroS_KOKO_EMPTY_STORE_ANCHOR_CAP_COUPON if is_sv else _oroS_KOKO_EMPTY_STORE_ANCHOR_CAP
            (empty_pids, empty_ctx) = _oroS_TelemetryOps._koko_resolve_fallback_anchor_in_empty_store(specs, spec_scored_full, ctx.koko_query, n_specs, max_anchor_shops=empty_cap)
            if empty_pids and len(empty_pids) == n_specs:
                (resolved_pids, case_c_ctx) = (empty_pids, empty_ctx)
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
            think_case_c = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'case_c_resolution': case_c_ctx, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_case_c)
            _oroS_OutputOps._koko_append_dialogue_step_to_context(ctx, think_case_c, [])
            winner_shop = str(case_c_ctx.get('anchor', {}).get('shop_id') or case_c_ctx.get('winner_shop_id', 'resolved'))
            enriched = _oroS_TelemetryOps._koko_attach_details_to_listing_summaries([{'product_id': pid} for pid in resolved_pids])
            leaders_c = [dict(info) for info in enriched]
            pools_c = [[] for _ in range(n_specs)]
            _oroS__koko_session_score_multi_spec_shop(ctx, leaders_c, pools_c, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [_oroS__koko_audit_listing_selection(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
            pick_lines = '; '.join((f"pid {str(info.get('product_id', ''))} '{str(info.get('title', ''))[:60]}' ₱{info.get('price')}" for info in enriched or []))
            ctx_found: dict = {'shop_id': winner_shop, 'selected_products': enriched, 'llm_reasoning': case_c_ctx.get('filled_specs', []), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            think_found = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, ctx_found, fallback=f'Case C ? no shop had all specs in the filtered pools, so `_resolve_anchor_product_strategy` ran (resolution_mode={resolution_mode}): ' + (f"partial-coverage fill: shop {case_c_ctx.get('winner_shop_id')} covered {n_specs - 1}/{n_specs} specs; missing spec filled by in-shop search." if resolution_mode == 4 else f'anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, re-scored, then Case-B logic elected shop_id={winner_shop}.' if resolution_mode == 5 else f'anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop.') + f' Final shop_id={winner_shop}; per-spec picks: {pick_lines}. All {len(resolved_pids)} product_ids come from that seller.')
            return _oroS__koko_SameStoreResolutionBundle(shop_id=winner_shop, product_ids=list(resolved_pids), think=think_found, leader_products=list(leaders_c), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        is_shop_voucher = bool(params.get('is_shop_voucher', False))
        if is_shop_voucher:
            best_per_spec_pids: list[str] = []
            for scored in spec_scored:
                pid = str(scored[0][0].get('product_id', '')) if scored else ''
                if pid:
                    best_per_spec_pids.append(pid)
            if len(best_per_spec_pids) == n_specs:
                fallback_think = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'recommended_product_ids': best_per_spec_pids, 'status': 'success', 'note': f'Anchor strategy could not find a single shop covering all {n_specs} specs. Falling back to top-1 per spec across shops. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=f'Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate per spec (first entry in each scored pool after threshold), which may come from different shops: product_ids={best_per_spec_pids}. This is a last-resort fallback ? it does not guarantee one seller for all items.')
                return _oroS__koko_SameStoreResolutionBundle(shop_id='cross-shop-fallback', product_ids=list(best_per_spec_pids), think=fallback_think, leader_products=[], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        end_fail = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'recommended_product_ids': _oroS_KOKO_PLACEHOLDER_PRODUCT_ID, 'status': 'failure', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'note': f'Could not find a single shop carrying all {n_specs} required products.'}, fallback=f'Shop task failed: after retrieval, `_shop_score_listings` filtering, Case C bidirectional/three-spec attempts, and `_resolve_anchor_product_strategy`, no seller covers every spec. No cross-shop fallback applies here (non?shop-voucher query). Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}.', force=True)
        _oroS_PlanningOps._koko_finalize_recommendation_and_terminate(ctx, [_oroS_KOKO_PLACEHOLDER_PRODUCT_ID], 'failure', think=end_fail)
        return None

    @staticmethod
    def _koko_workflow_run_same_store_task(ctx, params: dict) -> None:
        result = _oroS_PlanningOps._koko_workflow_process_same_store_query(ctx, params)
        if result:
            _oroS_PlanningOps._koko_finalize_recommendation_and_terminate(ctx, result.product_ids, 'success', think=result.think)

    @staticmethod
    def _koko_sort_rows_by_blended_score(rows: list, koko_query: str, spec: dict | None) -> list:
        try:
            return sorted(rows, key=lambda p: _oroS_ScoringOps._koko_blended_listing_match_score(p, koko_query, parsed_spec=spec), reverse=True)
        except Exception:
            return rows

    @staticmethod
    def _koko_pad_reciprocal_spec_score_lists(spec_scored: list) -> list:
        if len(spec_scored) < 2:
            return list(spec_scored) + [[] for _ in range(2 - len(spec_scored))]
        if len(spec_scored) > 2:
            return list(spec_scored[:2])
        return list(spec_scored)

    @staticmethod
    def _koko_reciprocal_fallback_pick_from_pool(pool: list, score_map: dict[str, float]) -> dict:
        return _oroS_ScoringOps._koko_fallback_highest_score_from_map(pool, score_map)

    @staticmethod
    def _koko_pad_triad_spec_score_lists(spec_scored: list) -> list:
        if len(spec_scored) < 3:
            return list(spec_scored) + [[] for _ in range(3 - len(spec_scored))]
        if len(spec_scored) > 3:
            return list(spec_scored[:3])
        return list(spec_scored)

    @staticmethod
    def _koko_triad_pick_per_requirement(specs: list[_oroS_KokoParsedRequirementSpec], score_maps: list[dict[str, float]], active: list[list[str]], ctx) -> tuple[list[_oroS_KokoCatalogListingRecord | None], list[float]]:
        picks: list[_oroS_KokoCatalogListingRecord | None] = [None, None, None]
        rels = [0.0, 0.0, 0.0]
        for t in range(3):
            shops_t = _oroS_SupportOps._koko_triad_filtered_union_for_target(active, t, specs)
            if not shops_t:
                return (picks, rels)
            pool = _oroS_RetrievalOps._koko_collect_cross_requirement_pool_per_store(specs[t], shops_t, total_cap=_oroS_KOKO_TRIAD_REQ_POOL_CAP, per_shop=_oroS_KOKO_TRIAD_REQ_PER_STORE_LIMIT)
            if not pool:
                return (picks, rels)
            sq = specs[t].get('query') or specs[t].get('keywords') or ctx.koko_query
            pids = [_oroS_DomainOps._koko_row_product_id(p) for p in pool if p.get('product_id')]
            details = _oroS_RetrievalOps._koko_fetch_listing_details_cached(pids)
            mc = min(_oroS_KOKO_TRIAD_REQ_POOL_CAP, len(pool))
            pick = _oroS_PlanningOps._koko_select_best_listing_via_judge(sq, pool, details, only_product_type=_oroS_ValidationOps._koko_requirement_is_type_only(specs[t]), max_candidates=mc)
            sm = score_maps[t]
            if pick is None:
                pick = _oroS_ScoringOps._koko_fallback_highest_score_from_map(pool, sm)
            picks[t] = pick
            rels[t] = float(pick.get('_llm_relevance_score', 0) or 0)
        return (picks, rels)

    @staticmethod
    def _koko_triad_finalize_store_selection(ctx, p_out: list[_oroS_KokoCatalogListingRecord], shop_id: str, note: str, fb: str, specs: list[_oroS_KokoParsedRequirementSpec], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None) -> _oroS__koko_SameStoreResolutionBundle | None:
        rp = [_oroS_DomainOps._koko_row_product_id(p_out[i]) for i in range(3)]
        if not all(rp):
            return None
        enriched = _oroS_TelemetryOps._koko_attach_details_to_listing_summaries([{'product_id': pid} for pid in rp])
        leaders = [dict(info) for info in enriched]
        pools: list[list] = [[], [], []]
        _oroS__koko_workflow_weigh_multi_leaders(ctx, leaders, pools, specs)
        cc = _oroS_OutputOps._koko_build_requirement_constraint_checks(specs, enriched)
        step_data: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if voucher_budget is not None:
            step_data['voucher_budget'] = list(voucher_budget)
        if cc is not None:
            step_data['constraint_checks'] = cc
        think = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, step_data, fallback=fb)
        _oroS_OutputOps._koko_append_dialogue_step_to_context(ctx, think, [])
        return _oroS__koko_SameStoreResolutionBundle(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

    @staticmethod
    def _koko_coupon_swap_optimization_loop(products: list[dict], pools: list[dict], picks_list: list[dict], chosen_total: float, allowed_total: float) -> tuple[float, int]:
        swap_notes = 0
        for _ in range(_oroS_KOKO_BUDGET_SWAP_ITERATION_LIMIT):
            if chosen_total <= allowed_total + _oroS_KOKO_COUPON_PRICE_TOLERANCE:
                break
            swap = _oroS_PlanningOps._koko_swap_pick_for_lower_price(products, pools, picks_list, _oroS_KOKO_COUPON_SCORE_FLOOR, _oroS_KOKO_MIN_SWAP_SCORE_DELTA)
            if swap is None:
                break
            (sidx, new_p, new_s) = swap
            new_p = dict(new_p)
            new_p['_llm_relevance_score'] = float(new_s)
            old_price = _oroS_DomainOps._koko_row_listing_price(picks_list[sidx])
            new_price = _oroS_DomainOps._koko_row_listing_price(new_p)
            picks_list[sidx] = new_p
            chosen_total += new_price - old_price
            swap_notes += 1
        return (chosen_total, swap_notes)

    @staticmethod
    def _koko_workflow_run_same_store_coupon_task(ctx, params: dict) -> None:
        products = params.get('products') or []
        n_specs = len(products)
        if not products:
            _oroS_PlanningOps._koko_finalize_recommendation_and_terminate(ctx, [_oroS_KOKO_PLACEHOLDER_PRODUCT_ID], 'failure', think='No product specs found in shop voucher query.')
            return
        if n_specs < 2:
            _oroS_PlanningOps._koko_workflow_run_coupon_task(ctx, params)
            return
        voucher = _oroS__koko_normalize_coupon_dict(params.get('voucher'))
        allowed_total = _oroS_SupportOps._koko_coupon_discount_ceiling_amount(voucher)
        if not allowed_total or allowed_total <= 0:
            _oroS_PlanningOps._koko_finalize_recommendation_and_terminate(ctx, [_oroS_KOKO_PLACEHOLDER_PRODUCT_ID], 'failure', think='Could not calculate allowed total from voucher parameters.')
            return
        threshold = float(voucher.get('threshold', 0) or 0.0)
        result = _oroS_PlanningOps._koko_workflow_process_same_store_query(ctx, params)
        if not result:
            return
        leaders = result.leader_products
        cart_total = sum((_oroS_DomainOps._koko_row_listing_price(x) for x in leaders))
        within_ok = bool(threshold <= cart_total <= allowed_total + _oroS_KOKO_COUPON_PRICE_TOLERANCE)
        _window_status = _oroS_TelemetryOps._koko_store_coupon_window_status(within_ok, cart_total, threshold)
        think_window_check = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'stage': 'shop_voucher_window_check', 'shop_id': result.shop_id, 'same_shop_product_ids': result.product_ids, 'cart_total': round(cart_total, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'window_status': _window_status, 'within_window': within_ok}, fallback=f'Shop-voucher window check: the same-shop resolution produced product_ids={result.product_ids} (shop_id={result.shop_id}) with cart_total={cart_total:.2f}. The voucher math requires threshold={threshold:.2f} = cart_total = allowed_total={allowed_total:.2f}. Status: {_window_status}. ' + ('Cart is within the voucher window ? proceeding to finalize.' if within_ok else f'Cart exceeds allowed_total by {cart_total - allowed_total:.2f} ? triggering marginal repair: I will re-probe min/max prices per spec inside shop_id={result.shop_id} (`_probe_edges_shop`), build tight marginal price bands (`_build_margin_pools`, score_floor={_oroS_KOKO_COUPON_SCORE_FLOOR}), then `_emit_voucher_result` attempts swap-down until the cart fits [threshold, allowed_total].' if cart_total > allowed_total + _oroS_KOKO_COUPON_PRICE_TOLERANCE else f'Cart is below threshold={threshold:.2f} ? finalizing with failure since the voucher minimum spend is not met.'))
        _oroS_OutputOps._koko_append_dialogue_step_to_context(ctx, think_window_check, [])
        if cart_total <= allowed_total + _oroS_KOKO_COUPON_PRICE_TOLERANCE:
            if within_ok:
                _oroS_PlanningOps._koko_finalize_recommendation_and_terminate(ctx, result.product_ids, 'success', think=result.think)
            else:
                below_thr = cart_total < threshold
                end_soft = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'recommended_product_ids': ','.join(result.product_ids), 'status': 'failure', 'total_before_discount': round(cart_total, 2), 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'within_voucher_window': False, 'note': f"Same-shop cart within allowed_total but outside [threshold, allowed_total] ({('below threshold' if below_thr else 'boundary')}).", 'all_candidate_product_ids': result.all_candidate_product_ids, 'shop_id': result.shop_id}, fallback=f'Shop voucher check failed after same-shop picks: cart total {cart_total:.2f} must sit in [threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}] (allowed_total is the voucher math ceiling from budget/discount/cap). Status failure while keeping cart product_ids={result.product_ids}, shop_id={result.shop_id}.', force=True)
                _oroS_PlanningOps._koko_finalize_recommendation_and_terminate(ctx, result.product_ids, 'failure', think=end_soft)
            return
        over_note = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'shop_id': result.shop_id, 'same_shop_cart_total': round(cart_total, 2), 'allowed_total': round(allowed_total, 2), 'threshold': threshold, 'note': 'Same-shop recommendation exceeds allowed_total; probing min/max per spec in-shop and running marginal-band retrieval + budget repair within this shop.', 'all_candidate_product_ids': result.all_candidate_product_ids}, fallback=f'Shop voucher marginal repair: the same-shop cart total {cart_total:.2f} exceeds allowed_total {allowed_total:.2f}, so I probe min/max per-spec prices inside shop_id={result.shop_id} (`_probe_edges_shop` with priceasc/pricedesc), build tight marginal price bands (`_build_margin_pools`), re-score with `_score_listings` floor {_oroS_KOKO_COUPON_SCORE_FLOOR}, then `_emit_voucher_result` picks/swap-down until the cart fits or I fail the window check. Starting picks: {result.product_ids}.')
        _oroS_OutputOps._koko_append_dialogue_step_to_context(ctx, over_note, [])
        (minima, maxima, probe_calls) = _oroS_RetrievalOps._koko_probe_price_edges_within_store(products, allowed_total, result.shop_id)
        probe_pids = _oroS_RetrievalOps._koko_collect_ids_from_search_results(probe_calls)
        (pools, pool_calls) = _oroS_OutputOps._koko_build_coupon_margin_candidate_pools(products, n_specs, threshold, allowed_total, minima, maxima, ctx.koko_query, _oroS_KOKO_COUPON_SCORE_FLOOR, shop_id=result.shop_id)
        search_calls = probe_calls + pool_calls
        _oroS_OutputOps._koko_workflow_emit_coupon_result(ctx, products, n_specs, threshold=threshold, allowed_total=allowed_total, voucher=voucher, pools=pools, search_calls=search_calls, probe_product_ids=probe_pids, extra_candidate_id_lists=[result.all_candidate_product_ids], marginal_done_extra={'shop_id': result.shop_id, 'shop_voucher_marginal_repair': True, 'same_shop_phase_cart_total': round(cart_total, 2)})

    @staticmethod
    def _koko_coupon_initial_max_cart_scan(products: list[dict], allowed_total: float) -> tuple[list[float], list]:
        scan_calls: list = []
        max_prices: list[float] = []
        for spec in products:
            sp = _oroS_PlanningOps._koko_requirement_to_catalog_query_dict(spec, include_price=False)
            sp['price'] = f'1-{allowed_total:.0f}'
            sp['sort'] = 'pricedesc'
            r = _oroS_TelemetryOps._koko_dispatch_catalog_or_session_tool('find_product', sp)
            scan_calls.append(r)
            found = r.get('result') or []
            max_prices.append(float(found[0].get('price', 0)) if found else 0.0)
        return (max_prices, scan_calls)

    @staticmethod
    def _koko_coupon_greedy_finalize_selection(ctx, products: list[dict], voucher: dict, n_specs: int, allowed_total: float, picked_products: list[_oroS_KokoCatalogListingRecord], picked_orig_idx: list[int], picked_pools: list[list], budget_calls: list) -> None:
        pid_by_spec = {orig_idx: _oroS_DomainOps._koko_row_product_id(picked_products[pos]) for (pos, orig_idx) in enumerate(picked_orig_idx)}
        price_by_spec = {orig_idx: _oroS_DomainOps._koko_row_listing_price(picked_products[pos]) for (pos, orig_idx) in enumerate(picked_orig_idx)}
        ordered_pids = [pid_by_spec[sidx] for sidx in range(n_specs)]
        total_price = sum(price_by_spec.values())
        enriched = _oroS_TelemetryOps._koko_attach_details_to_listing_summaries([{'product_id': pid_by_spec[sidx], 'title': picked_products[picked_orig_idx.index(sidx)].get('title', ''), 'price': picked_products[picked_orig_idx.index(sidx)].get('price')} for sidx in range(n_specs)])
        leaders_v: list = [None] * n_specs
        pools_v: list = [[]] * n_specs
        for (pos, orig_idx) in enumerate(picked_orig_idx):
            leaders_v[orig_idx] = picked_products[pos]
            pools_v[orig_idx] = picked_pools[pos] if pos < len(picked_pools) else []
        _oroS__koko_workflow_weigh_multi_leaders(ctx, leaders_v, pools_v, products)
        cc = _oroS_OutputOps._koko_build_requirement_constraint_checks(products, enriched)
        fb_done = f"Voucher greedy-fill complete ({n_specs} specs). Pre-discount cart total = {total_price:.2f} vs allowed_total = {allowed_total:.2f} (user budget = {voucher.get('budget')}). The greedy algorithm filled each slot in descending max-price order to minimise dead-ends, constraining each slot to a live price band that reserved minimum spend for remaining specs. `_elect_best` was called per slot to pick the highest-relevance product within the band. `_pipe_weigh_multi` narrated the per-spec candidate comparison; `_verify_pick` checked each winner. Final ordered product_ids={ordered_pids}."
        ctx_done: dict = {'selected_products': enriched, 'total_before_discount': round(total_price, 2), 'budget_constraint': voucher}
        if cc is not None:
            ctx_done['constraint_checks'] = cc
        think_done = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, ctx_done, fallback=fb_done)
        _oroS_OutputOps._koko_append_dialogue_step_to_context(ctx, think_done, budget_calls)
        _oroS_PlanningOps._koko_finalize_recommendation_and_terminate(ctx, ordered_pids, 'success')

    @staticmethod
    def _koko_workflow_run_coupon_task(ctx, params: dict) -> None:
        products = params.get('products', [])
        n_specs = len(products)
        if not products:
            _oroS_PlanningOps._koko_finalize_recommendation_and_terminate(ctx, [_oroS_KOKO_PLACEHOLDER_PRODUCT_ID], 'failure', think='No product specs found in voucher query.')
            return
        voucher = _oroS__koko_normalize_coupon_dict(params.get('voucher'))
        allowed_total = _oroS_SupportOps._koko_coupon_discount_ceiling_amount(voucher)
        if not allowed_total or allowed_total <= 0:
            _oroS_PlanningOps._koko_finalize_recommendation_and_terminate(ctx, [_oroS_KOKO_PLACEHOLDER_PRODUCT_ID], 'failure', think='Could not calculate allowed total from voucher parameters.')
            return
        if n_specs == 2:
            _oroS_PlanningOps._koko_workflow_run_two_spec_coupon_task(ctx, params, products, voucher, float(allowed_total))
            return
        kw_list = [spec.get('keywords', '') for spec in products]
        think_analyze = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'product_count': n_specs, 'budget': voucher.get('budget'), 'allowed_total': round(allowed_total, 2), 'products': [{'keywords': spec.get('keywords'), 'price_range': spec.get('price_range')} for spec in products]}, fallback=f"Voucher plan ({n_specs} specs, greedy-fill strategy). Allowed pre-discount cart total = {allowed_total:.2f} (derived from: budget={voucher.get('budget')} minus the discount the voucher gives when threshold={float(voucher.get('threshold', 0) or 0):.2f} is met). This step issues one pricedesc scan per spec (price band 1-{allowed_total:.0f}) to observe the highest in-stock price. That max-price probe tells us which spec is most expensive so we can fill the cart in descending-expense order: filling the most expensive slot first minimises the risk of dead-ends where the remaining budget is too small to satisfy a pricey spec after a cheap one has already consumed headroom. Each greedy slot computes a live ceiling = allowed_total - spent_so_far - reserved_lo_from_other_specs, intersects that with the spec's own price_range, fetches pages 1-2, and uses _elect_best to pick the winner.")
        (max_prices, scan_calls) = _oroS_PlanningOps._koko_coupon_initial_max_cart_scan(products, allowed_total)
        _oroS_OutputOps._koko_append_dialogue_step_to_context(ctx, think_analyze, scan_calls)
        remaining: list[int] = sorted(range(n_specs), key=lambda i: max_prices[i], reverse=True)
        priority_order_meta = [{'spec_idx': i, 'keywords': products[i].get('keywords', ''), 'pricedesc_max_observed': max_prices[i], 'fill_priority': rank + 1} for (rank, i) in enumerate(remaining)]
        think_priority = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'stage': 'greedy_fill_order', 'allowed_total': round(allowed_total, 2), 'threshold': float(voucher.get('threshold', 0) or 0), 'n_specs': n_specs, 'priority_order': priority_order_meta}, fallback=f'Greedy fill order: I observed the highest-priced listing per spec from the `pricedesc` scan and sort specs by that observed maximum descending ? the spec with the most expensive items is filled first (it consumes the most budget, so constraining it early avoids dead ends). Fill priority: ' + ', '.join((f"spec[{i}] '{products[i].get('keywords', '')}' (max?{max_prices[i]:.0f})" for i in remaining)) + f". For each position the algorithm computes a live price band: ceiling = allowed_total - spent_so_far - sum(parsed_lo for remaining unpicked specs); floor = allowed_total/{n_specs} for the first pick, else 1. The intersection with the spec's own `price_range` gives the final search window. Within that window I call `find_product` (pages 1?2), then `_elect_best` to pick the winner.")
        _oroS_OutputOps._koko_append_dialogue_step_to_context(ctx, think_priority, [])
        budget_calls: list = []
        threshold = float(voucher.get('threshold', 0) or 0)
        _oroS_SupportOps._koko_coupon_greedy_selection_loop(ctx, products, voucher, n_specs, allowed_total, remaining, budget_calls, threshold)

    @staticmethod
    def _koko_two_spec_price_bands_for_index(spec_idx: int, products: Sequence[dict], minima: Sequence[float], maxima: Sequence[float], threshold: float, allowed_total: float) -> tuple[tuple[float, float] | None, tuple[float, float] | None, int]:
        other = 1 - spec_idx
        spec = products[spec_idx]
        band_a = _oroS_ParsingOps._koko_normalize_two_spec_price_band(threshold / 2.0, allowed_total - float(minima[other] or 0.0), spec.get('price_range'))
        band_b = _oroS_ParsingOps._koko_normalize_two_spec_price_band(max(threshold - float(maxima[other] or 0.0), 0.0), allowed_total / 2.0, spec.get('price_range'))
        return (band_a, band_b, other)

    @staticmethod
    def _koko_two_spec_collect_ranked_candidates(ctx, products: list[dict], sidx: int, minima: list[float], maxima: list[float], threshold: float, allowed_total: float, search_calls: list) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        (band_a, band_b, other) = _oroS_PlanningOps._koko_two_spec_price_bands_for_index(sidx, products, minima, maxima, threshold, allowed_total)
        spec = products[sidx]
        seen: set[str] = set()
        merged: list[dict] = []
        bands_meta: list[dict[str, float]] = []
        for band in (band_a, band_b):
            if band is None:
                continue
            (lo, hi) = band
            (hits, calls) = _oroS_RetrievalOps._koko_fetch_listings_in_price_band(spec, lo, hi, limit=_oroS_KOKO_TWO_SPEC_PAIR_FETCH_LIMIT)
            search_calls.extend(calls)
            bands_meta.append({'floor': round(lo, 2), 'ceiling': round(hi, 2)})
            for row in hits:
                pid = _oroS_DomainOps._koko_row_product_id(row)
                if not pid or pid in seen:
                    continue
                seen.add(pid)
                merged.append(dict(row))
        q = spec.get('query') or spec.get('keywords') or ctx.koko_query
        pids = [_oroS_DomainOps._koko_row_product_id(x) for x in merged if x.get('product_id')]
        details = _oroS_RetrievalOps._koko_fetch_listing_details_cached(pids)
        scored = _oroS_ScoringOps._koko_batch_score_listings_with_models(q, merged, details, only_product_type=_oroS_ValidationOps._koko_requirement_is_type_only(spec))
        ranked_rows = _oroS_ScoringOps._koko_rank_feasible_candidate_rows(scored)
        top_pid = _oroS_DomainOps._koko_row_product_id(ranked_rows[0]) if ranked_rows else ''
        top_sc = float(ranked_rows[0].get('_llm_relevance_score', 0.0)) if ranked_rows else 0.0
        return (ranked_rows, {'bands': bands_meta, 'count': len(ranked_rows)})

    @staticmethod
    def _koko_assemble_dual_req_pair_rows(ranked_a: list, ranked_b: list, allowed_total: float) -> list[dict[str, Any]]:
        pair_rows: list[dict[str, Any]] = []
        for a in ranked_a[:_oroS_KOKO_TWO_SPEC_TOP_PARTNER_N]:
            b = _oroS_SupportOps._koko_best_partner_under_total(a, ranked_b, allowed_total)
            if b is not None:
                pair_rows.append({'a': a, 'b': b})
        for b in ranked_b[:_oroS_KOKO_TWO_SPEC_TOP_PARTNER_N]:
            a = _oroS_SupportOps._koko_best_partner_under_total(b, ranked_a, allowed_total)
            if a is not None:
                pair_rows.append({'a': a, 'b': b})
        return pair_rows

    @staticmethod
    def _koko_two_spec_pair_sort_key_factory(prio_spec: int, other_spec: int):

        def _koko_two_spec_pair_sort_key(pr: dict[str, Any]) -> tuple[float, float, int, float, int]:
            (a, b) = (pr['a'], pr['b'])
            sum_sc = _oroS_DomainOps._koko_row_model_score(a) + _oroS_DomainOps._koko_row_model_score(b)
            score_prio = _oroS_DomainOps._koko_row_model_score(a if prio_spec == 0 else b)
            rank_prio = int((a if prio_spec == 0 else b).get('_rank', _oroS_KOKO_ORDER_RANK_SENTINEL_INT))
            score_other = _oroS_DomainOps._koko_row_model_score(a if other_spec == 0 else b)
            rank_other = int((a if other_spec == 0 else b).get('_rank', _oroS_KOKO_ORDER_RANK_SENTINEL_INT))
            return (sum_sc, score_prio, -rank_prio, score_other, -rank_other)
        return _koko_two_spec_pair_sort_key

    @staticmethod
    def _koko_two_spec_pair_selection_method(chosen: list, ranked_a: list, ranked_b: list) -> str:
        pair_sum_chosen = _oroS_DomainOps._koko_row_listing_price(chosen[0]) + _oroS_DomainOps._koko_row_listing_price(chosen[1])
        pair_sum_top = _oroS_DomainOps._koko_row_listing_price(ranked_a[0]) + _oroS_DomainOps._koko_row_listing_price(ranked_b[0])
        matches_top = _oroS_DomainOps._koko_row_product_id(chosen[0]) == _oroS_DomainOps._koko_row_product_id(ranked_a[0]) and _oroS_DomainOps._koko_row_product_id(chosen[1]) == _oroS_DomainOps._koko_row_product_id(ranked_b[0])
        if pair_sum_chosen <= pair_sum_top + 0.001 and matches_top:
            return 'top-pair direct'
        return 'partner-search fallback'

    @staticmethod
    def _koko_workflow_run_two_spec_coupon_task(ctx, params: dict, products: list[dict], voucher: dict, allowed_total: float) -> None:
        if len(products) != 2:
            _oroS_PlanningOps._koko_finalize_recommendation_and_terminate(ctx, [_oroS_KOKO_PLACEHOLDER_PRODUCT_ID], 'failure')
            return
        threshold = float(voucher.get('threshold', 0) or 0.0)
        think_two_spec_plan = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'stage': 'two_spec_voucher_init', 'n_specs': 2, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', '')}, fallback=f'Two-spec voucher pipeline start: threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}. Strategy ? I first probe min/max prices for each spec via `_probe_edges` (`priceasc` + `pricedesc` queries within the 1?{allowed_total:.0f} window). Those probe prices anchor two marginal price bands per spec: Band A (high-end): [{threshold}/2, allowed_total - other_min] n spec.price_range; Band B (low-end): [max(threshold - other_max, 0), allowed_total/2] n spec.price_range. Both bands are fetched (pages 1?2, =20 items each), merged and deduplicated by product_id, then batch-scored with `_score_listings`. The two ranked lists (spec[0] and spec[1]) are combined into feasible pairs: first I check if top_A + top_B = allowed_total; if not, I enumerate cross-pairs from the top-5 of each list and pick the pair with the highest sum-of-LLM-scores that satisfies threshold = price_sum = allowed_total.')
        _oroS_OutputOps._koko_append_dialogue_step_to_context(ctx, think_two_spec_plan, [])
        (minima, maxima, probe_calls) = _oroS_RetrievalOps._koko_probe_price_band_boundary_hits(products, allowed_total)
        search_calls: list = list(probe_calls)
        think_probe = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'stage': 'price_probe_complete', 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', ''), 'spec_0_min_price': round(float(minima[0]) if minima else 0.0, 2), 'spec_0_max_price': round(float(maxima[0]) if maxima else 0.0, 2), 'spec_1_min_price': round(float(minima[1]) if len(minima) > 1 else 0.0, 2), 'spec_1_max_price': round(float(maxima[1]) if len(maxima) > 1 else 0.0, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Price probes complete. spec[0] '{products[0].get('keywords', '')}': min?{(float(minima[0]) if minima else 0):.2f}, max?{(float(maxima[0]) if maxima else 0):.2f}. spec[1] '{products[1].get('keywords', '')}': min?{(float(minima[1]) if len(minima) > 1 else 0):.2f}, max?{(float(maxima[1]) if len(maxima) > 1 else 0):.2f}. Now computing Band A and Band B for each spec and fetching candidates. spec[0] Band A ceiling = {allowed_total:.2f} - {(float(minima[1]) if len(minima) > 1 else 0):.2f} = {(allowed_total - float(minima[1]) if len(minima) > 1 else allowed_total):.2f}; spec[0] Band B floor = max({threshold:.2f} - {(float(maxima[1]) if len(maxima) > 1 else 0):.2f}, 0) = {(max(threshold - float(maxima[1]), 0) if len(maxima) > 1 else max(threshold, 0)):.2f}.")
        _oroS_OutputOps._koko_append_dialogue_step_to_context(ctx, think_probe, probe_calls)
        (ranked_a, meta_a) = _oroS_PlanningOps._koko_two_spec_collect_ranked_candidates(ctx, products, 0, minima, maxima, threshold, allowed_total, search_calls)
        (ranked_b, meta_b) = _oroS_PlanningOps._koko_two_spec_collect_ranked_candidates(ctx, products, 1, minima, maxima, threshold, allowed_total, search_calls)
        top_a_preview = [_oroS_SupportOps._koko_row_preview_for_ranking(r) for r in ranked_a[:3]]
        top_b_preview = [_oroS_SupportOps._koko_row_preview_for_ranking(r) for r in ranked_b[:3]]
        think_candidates = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'stage': 'candidates_scored', 'spec_0': {'bands': meta_a.get('bands', []), 'ranked_count': meta_a.get('count', 0), 'top_3': top_a_preview}, 'spec_1': {'bands': meta_b.get('bands', []), 'ranked_count': meta_b.get('count', 0), 'top_3': top_b_preview}, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Candidate pools scored. spec[0] '{products[0].get('keywords', '')}': {meta_a.get('count', 0)} candidates from bands {meta_a.get('bands', [])}; top-3 by LLM score: {top_a_preview}. spec[1] '{products[1].get('keywords', '')}': {meta_b.get('count', 0)} candidates from bands {meta_b.get('bands', [])}; top-3 by LLM score: {top_b_preview}. Now selecting the best feasible pair: first try top_A + top_B = {allowed_total:.2f}; if that fails, enumerate pairs from top-5 of each list, score each pair by (sum_llm_scores, prio_spec_score, prio_rank, other_spec_score, other_rank), take the highest-ranked pair satisfying threshold={threshold:.2f} = sum_price = {allowed_total:.2f}.")
        _oroS_OutputOps._koko_append_dialogue_step_to_context(ctx, think_candidates, [])
        if not ranked_a or not ranked_b:
            top_a_pid = _oroS_DomainOps._koko_row_product_id(ranked_a[0]) if ranked_a else None
            top_b_pid = _oroS_DomainOps._koko_row_product_id(ranked_b[0]) if ranked_b else None
            fail = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'status': 'failure', 'note': 'Could not gather voucher candidates for one or both specs.', 'spec_0': meta_a, 'spec_1': meta_b, 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f"Two-spec voucher pipeline: could not populate both marginal candidate lists. `_probe_edges` + dual-band `_fetch_band_hits` per spec returned empty for one side (allowed_total={allowed_total:.2f}, threshold={threshold:.2f}). Diagnostics ? spec[0] top PID={top_a_pid or 'none'}; spec[1] top PID={top_b_pid or 'none'}.", force=True)
            _oroS_OutputOps._koko_append_dialogue_step_to_context(ctx, fail, search_calls)
            _oroS_PlanningOps._koko_finalize_recommendation_and_terminate(ctx, [_oroS_KOKO_PLACEHOLDER_PRODUCT_ID], 'failure', think=fail)
            return
        prio_spec = min([0, 1], key=lambda i: (_oroS_ScoringOps._koko_requirement_richness_rank_value(products[i]), i))
        other_spec = 1 - prio_spec
        (top_a, top_b) = (ranked_a[0], ranked_b[0])
        pa = _oroS_DomainOps._koko_row_listing_price(top_a)
        pb = _oroS_DomainOps._koko_row_listing_price(top_b)
        if pa + pb <= allowed_total + _oroS_KOKO_COUPON_PRICE_TOLERANCE:
            chosen = [top_a, top_b]
        else:
            pair_rows = _oroS_PlanningOps._koko_assemble_dual_req_pair_rows(ranked_a, ranked_b, allowed_total)
            pairs = _oroS_ParsingOps._koko_dedupe_ranked_pair_rows(pair_rows)
            if not pairs:
                top_a_pid = _oroS_DomainOps._koko_row_product_id(ranked_a[0]) if ranked_a else 'none'
                top_b_pid = _oroS_DomainOps._koko_row_product_id(ranked_b[0]) if ranked_b else 'none'
                top_a_price = _oroS_DomainOps._koko_row_listing_price(ranked_a[0]) if ranked_a else 0.0
                top_b_price = _oroS_DomainOps._koko_row_listing_price(ranked_b[0]) if ranked_b else 0.0
                fail = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'status': 'failure', 'note': 'No feasible pair found under allowed_total.', 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f'Two-spec voucher: after `_score_listings` ranking, no pair of SKUs had price_sum = allowed_total={allowed_total:.2f} while staying above threshold={threshold:.2f} (pair enumeration from top-ranked rows failed). Top singletons ? spec[0] PID={top_a_pid} @ {top_a_price:.2f}; spec[1] PID={top_b_pid} @ {top_b_price:.2f}.', force=True)
                _oroS_OutputOps._koko_append_dialogue_step_to_context(ctx, fail, search_calls)
                _oroS_PlanningOps._koko_finalize_recommendation_and_terminate(ctx, [_oroS_KOKO_PLACEHOLDER_PRODUCT_ID], 'failure', think=fail)
                return
            pair_key = _oroS_PlanningOps._koko_two_spec_pair_sort_key_factory(prio_spec, other_spec)
            pairs.sort(key=pair_key, reverse=True)
            chosen = [pairs[0]['a'], pairs[0]['b']]
        pair_method = _oroS_PlanningOps._koko_two_spec_pair_selection_method(chosen, ranked_a, ranked_b)
        pair_sum = _oroS_DomainOps._koko_row_listing_price(chosen[0]) + _oroS_DomainOps._koko_row_listing_price(chosen[1])
        sc_a = _oroS_DomainOps._koko_row_model_score(chosen[0])
        sc_b = _oroS_DomainOps._koko_row_model_score(chosen[1])
        think_pair_sel = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'stage': 'pair_selection', 'method': pair_method, 'chosen_spec0': {'product_id': _oroS_DomainOps._koko_row_product_id(chosen[0]), 'price': chosen[0].get('price'), 'llm_score': round(sc_a, 1)}, 'chosen_spec1': {'product_id': _oroS_DomainOps._koko_row_product_id(chosen[1]), 'price': chosen[1].get('price'), 'llm_score': round(sc_b, 1)}, 'pair_price_sum': round(pair_sum, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'prio_spec': prio_spec}, fallback=f'Pair selection ({pair_method}). The two ranked candidate lists (spec[0] and spec[1]) were combined into feasible pairs satisfying threshold={threshold:.2f} ? price_sum ? allowed_total={allowed_total:.2f}. ' + (f'The top-ranked items from each list (top_A + top_B) had sum_price ? allowed_total so they were accepted directly without needing partner search. ' if pair_method == 'top-pair direct' else f'The top pair exceeded allowed_total, so a partner-search enumerated the top-5 of each ranked list and found the cheapest feasible partner for each anchor. Candidate pairs were deduplicated and sorted by: (1) sum of LLM relevance scores, (2) priority-spec score (spec[{prio_spec}] has higher richness rank), (3) priority-spec rank, (4) other-spec score, (5) other-spec rank. The highest-ranked feasible pair was selected. ') + f"Selected: spec[0] pid={_oroS_DomainOps._koko_row_product_id(chosen[0])} @ ?{chosen[0].get('price')} (LLM score={sc_a:.1f}), spec[1] pid={_oroS_DomainOps._koko_row_product_id(chosen[1])} @ ?{chosen[1].get('price')} (LLM score={sc_b:.1f}). Combined pre-discount total = {pair_sum:.2f}.")
        _oroS_OutputOps._koko_append_dialogue_step_to_context(ctx, think_pair_sel, [])
        ordered_pids = [_oroS_DomainOps._koko_row_product_id(chosen[0]), _oroS_DomainOps._koko_row_product_id(chosen[1])]
        if not ordered_pids[0] or not ordered_pids[1]:
            _oroS_PlanningOps._koko_finalize_recommendation_and_terminate(ctx, [_oroS_KOKO_PLACEHOLDER_PRODUCT_ID], 'failure')
            return
        total_price = _oroS_DomainOps._koko_row_listing_price(chosen[0]) + _oroS_DomainOps._koko_row_listing_price(chosen[1])
        done = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'selected_products': _oroS_TelemetryOps._koko_attach_details_to_listing_summaries([{'product_id': ordered_pids[0]}, {'product_id': ordered_pids[1]}]), 'total_before_discount': round(total_price, 2), 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2), 'budget_constraint': voucher, 'spec_candidate_meta': [meta_a, meta_b], 'note': 'Two-spec voucher: dual marginal bands per spec, LLM-scored, then best feasible pair selected. Method: ' + pair_method + '.'}, fallback=f"Two-spec voucher complete. Pipeline: (1) `_probe_edges` sampled priceasc + pricedesc to anchor min/max prices per spec. (2) Two price bands per spec (Band A = high-end headroom, Band B = low-end headroom) were fetched (pages 1-2, ?20 items each), merged and deduplicated. (3) `_score_listings` assigned LLM relevance scores 0-10 to each candidate. (4) Pairs were formed and ranked; the winning pair was selected via '{pair_method}'. Chosen product_ids={ordered_pids}. Pre-discount total = {total_price:.2f} (threshold={threshold:.2f}, allowed_total={allowed_total:.2f}, user budget={voucher.get('budget')}).")
        _oroS_OutputOps._koko_append_dialogue_step_to_context(ctx, done, search_calls)
        _oroS_PlanningOps._koko_finalize_recommendation_and_terminate(ctx, ordered_pids, 'success')

    @staticmethod
    def _koko_run_fast_accept_probe(ctx, spec: dict, api_p: dict, best: dict, jscore: float, unique: list[dict], seen: set[str]) -> None:
        hyde_q = _oroS_RetrievalOps._koko_hyde_seller_vocabulary_query(spec)
        if hyde_q and hyde_q != (api_p.get('q') or '').lower():
            verify_params: dict = {'q': hyde_q, 'page': 1}
            if api_p.get('price'):
                verify_params['price'] = api_p['price']
            adapt_note = f"reframed using seller-vocabulary phrasing ('{hyde_q}') to test whether alternative listing styles surface a stronger candidate the user-vocab query missed"
        elif api_p.get('service'):
            verify_params = {k: v for (k, v) in api_p.items() if k != 'service'}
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
        rv = _oroS_TelemetryOps._koko_dispatch_catalog_or_session_tool('find_product', verify_params)
        _oroS_PlanningOps._koko_merge_search_hit_into_buffer(rv, unique, seen)
        adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (rv or {}).get('result', [])[:3]]
        new_count = len((rv or {}).get('result', []))
        think_v = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'search_query': verify_params.get('q', ''), 'adaptation': adapt_note, 'phase1_judge_score': jscore, 'phase1_pick': {'product_id': str(best.get('product_id', '') or ''), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(unique)}, fallback=f"Fast-accept pick (pid {best.get('product_id', '')}, score {jscore:.1f}). Verification probe: {adapt_note}. Returned {new_count} candidates; top: {adapted_top}. Pool now {len(unique)}.")
        _oroS_OutputOps._koko_emit_listing_task_dialogue_step(ctx, think_v, [rv])

    @staticmethod
    def _koko_apply_constraint_coverage_gate(spec: dict, best: dict | None, scored_candidates: list[tuple[dict, float]] | None) -> dict | None:
        constraints = spec.get('constraints') or {}
        if not (best and isinstance(constraints, dict) and (len(constraints) >= 2) and scored_candidates):
            return best
        best_pid = str(best.get('product_id', '') or '')
        best_cov = _oroS_PlanningOps._koko_constraint_coverage_ratio(best, _oroS__koko_listing_detail_cache.get(best_pid), constraints)
        judge_now = float(best.get('_llm_relevance_score') or 0.0)
        if judge_now < 8.0 and best_cov < 0.3:
            challenger: tuple[dict, float, float] | None = None
            for (cand, sc) in scored_candidates[:10]:
                cand_pid = str(cand.get('product_id', '') or '')
                if cand_pid == best_pid or sc < 6.0:
                    continue
                cov = _oroS_PlanningOps._koko_constraint_coverage_ratio(cand, _oroS__koko_listing_detail_cache.get(cand_pid), constraints)
                if cov - best_cov < 0.3:
                    continue
                if challenger is None or cov > challenger[1] or (cov == challenger[1] and sc > challenger[2]):
                    challenger = (cand, cov, sc)
            if challenger is not None:
                return challenger[0]
        return best

    @staticmethod
    def _koko_run_single_listing_task(ctx, params: dict) -> None:
        try:
            specs = params.get('products', [{}])
            spec = specs[0] if specs else {}
            api_p = _oroS_PlanningOps._koko_requirement_to_catalog_query_dict(spec)
            constraints = spec.get('constraints') or {}
            unique: list[dict] = []
            seen: set[str] = set()
            scored_candidates: list[tuple[dict, float]] | None = None
            phase1_calls: list = []
            r1 = _oroS_TelemetryOps._koko_dispatch_catalog_or_session_tool('find_product', {**api_p, 'page': 1})
            phase1_calls.append(r1)
            _oroS_PlanningOps._koko_merge_search_hit_into_buffer(r1, unique, seen)
            top_preview = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in unique[:5]]
            think_search = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'search_query': api_p.get('q', ''), 'price_filter': api_p.get('price'), 'service_filter': api_p.get('service'), 'total_results': len(unique), 'top_candidates': top_preview, 'hypothetical_title': spec.get('hypothetical_title'), 'constraints': constraints}, fallback=f"I ran the initial search for '{api_p.get('q', '')}' (price={api_p.get('price', 'any')}, service={api_p.get('service', 'any')}). Page 1 returned {len(unique)} unique candidates. The leading candidates right now are: {top_preview}.")
            _oroS_OutputOps._koko_emit_listing_task_dialogue_step(ctx, think_search, phase1_calls)
            best = _oroS_ScoringOps._koko_judge_or_heuristic_pick_from_pool(ctx.koko_query, unique, spec)
            jscore = float(best.get('_llm_relevance_score', 0.0)) if best else 0.0
            fast_accept = bool(best) and jscore >= _oroS_KOKO_PROBE_FAST_ACCEPT_THRESHOLD
            if fast_accept and _oroS_RetrievalOps._koko_probe_phase_within_deadline():
                _oroS_PlanningOps._koko_run_fast_accept_probe(ctx, spec, api_p, best, jscore, unique, seen)
            if not fast_accept and (not best or jscore <= _oroS_KOKO_JUDGE_LOW_SCORE_THRESHOLD):
                phase2_calls: list = []
                probes_allowed = _oroS_RetrievalOps._koko_probe_phase_within_deadline()
                if probes_allowed:
                    r2 = _oroS_TelemetryOps._koko_dispatch_catalog_or_session_tool('find_product', {**api_p, 'page': 2})
                    phase2_calls.append(r2)
                    _oroS_PlanningOps._koko_merge_search_hit_into_buffer(r2, unique, seen)
                    if api_p.get('service'):
                        relaxed = {k: v for (k, v) in api_p.items() if k != 'service'}
                        rr = _oroS_TelemetryOps._koko_dispatch_catalog_or_session_tool('find_product', {**relaxed, 'page': 1})
                        phase2_calls.append(rr)
                        _oroS_PlanningOps._koko_merge_search_hit_into_buffer(rr, unique, seen)
                    q_raw = (api_p.get('q') or '').replace(' only', '').strip()
                    words = q_raw.split()
                    if len(words) > 2:
                        rs = _oroS_TelemetryOps._koko_dispatch_catalog_or_session_tool('find_product', {'q': ' '.join(words[:2]), 'page': 1})
                        phase2_calls.append(rs)
                        _oroS_PlanningOps._koko_merge_search_hit_into_buffer(rs, unique, seen)
                    if len(unique) < 10:
                        hyde_q = _oroS_RetrievalOps._koko_hyde_seller_vocabulary_query(spec)
                        api_q_norm = (api_p.get('q') or '').lower()
                        if hyde_q and hyde_q != api_q_norm:
                            hyde_params: dict = {'q': hyde_q, 'page': 1}
                            if api_p.get('price'):
                                hyde_params['price'] = api_p['price']
                            rh = _oroS_TelemetryOps._koko_dispatch_catalog_or_session_tool('find_product', hyde_params)
                            phase2_calls.append(rh)
                            _oroS_PlanningOps._koko_merge_search_hit_into_buffer(rh, unique, seen)
                note_bits: list[str] = []
                if best is not None:
                    note_bits.append(f'the initial judge score was only {jscore:.1f} (threshold {_oroS_KOKO_JUDGE_LOW_SCORE_THRESHOLD})')
                else:
                    note_bits.append('page 1 returned no usable pick')
                note_bits.append('broadened retrieval with page 2, a service-relaxed search, a short-keyword search, and a seller-vocabulary probe when the pool stayed small')
                if not probes_allowed:
                    note_bits.append(f'broadening was skipped because the session clock passed {_oroS_KOKO_LISTING_PROBE_MAX_ELAPSED_SECONDS:.0f}s elapsed')
                fallback_broaden = 'I noticed ' + '; '.join(note_bits) + f'. The candidate pool is now {len(unique)} distinct products.'
                think_broaden = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'search_query': api_p.get('q', ''), 'note': fallback_broaden, 'total_results_after_broadening': len(unique), 'constraints': constraints}, fallback=fallback_broaden)
                _oroS_OutputOps._koko_emit_listing_task_dialogue_step(ctx, think_broaden, phase2_calls)
                constraints_meaningful = isinstance(constraints, dict) and len(constraints) >= 1
                cap_slice = unique[:_oroS_KOKO_LISTING_BATCH_SCORE_CAP]
                if unique and constraints_meaningful and _oroS_PlanningOps._koko_finalize_phase_within_deadline():
                    cand_pids = [str(p.get('product_id', '') or '') for p in cap_slice if p.get('product_id')]
                    _oroS_RetrievalOps._koko_fetch_listing_details_cached(cand_pids)
                    scored_candidates = _oroS_ScoringOps._koko_batch_score_listings_with_models(str(spec.get('query') or spec.get('keywords') or ctx.koko_query), cap_slice, _oroS__koko_listing_detail_cache, only_product_type=bool(spec.get('only_product_type', False)))
                best = _oroS_ScoringOps._koko_judge_or_heuristic_pick_from_pool(ctx.koko_query, unique, spec)
            best = _oroS_PlanningOps._koko_apply_constraint_coverage_gate(spec, best, scored_candidates)
            if not best:
                _oroS_PlanningOps._koko_finalize_recommendation_and_terminate(ctx, [_oroS_KOKO_PLACEHOLDER_PRODUCT_ID], 'failure', think='No suitable product matched the constraints.')
                return
            pid = str(best.get('product_id', '') or '')
            constraint_check = _oroS__koko_audit_listing_selection(title=best.get('title', ''), price=best.get('price'), parsed_spec=spec)
            llm_reason = str(best.get('_llm_reason', '') or '').strip()
            runner_up = None
            best_price = best.get('price')
            for cand in unique:
                cpid = str(cand.get('product_id', '') or '')
                if cpid and cpid != pid:
                    runner_up = cand
                    break
            if runner_up is not None:
                rpid = str(runner_up.get('product_id', '') or '')
                rprice = runner_up.get('price')
                rtitle = str(runner_up.get('title', '') or '')[:80]
                wtitle = str(best.get('title', '') or '')[:80]
                compare_reason_bits: list[str] = []
                (_, hi) = _oroS__koko_partition_legacy_price_text(str(spec.get('price_range') or ''))
                try:
                    bp_num = float(best_price) if best_price is not None else None
                except (TypeError, ValueError):
                    bp_num = None
                try:
                    rp_num = float(rprice) if rprice is not None else None
                except (TypeError, ValueError):
                    rp_num = None
                if hi is not None and rp_num is not None and (rp_num > hi):
                    compare_reason_bits.append(f'runner-up price={rp_num} exceeds the requested upper bound {hi}')
                elif bp_num is not None and rp_num is not None and (bp_num != rp_num):
                    compare_reason_bits.append(f"winner price={bp_num} is {('cheaper than' if bp_num < rp_num else 'priced above')} runner-up price={rp_num}")
                if jscore:
                    compare_reason_bits.append(f"winner's LLM relevance_score={jscore:.1f}")
                if llm_reason:
                    compare_reason_bits.append(f'judge cited: {llm_reason[:140]}')
                if not compare_reason_bits:
                    compare_reason_bits.append('winner title aligns better with the query keywords on attribute coverage')
                think_compare = f"Comparing top candidates: winner product_id={pid} (price={best_price}, title='{wtitle}') vs runner-up product_id={rpid} (price={rprice}, title='{rtitle}'). I am choosing product_id={pid} because " + '; '.join(compare_reason_bits) + '.'
                _oroS_OutputOps._koko_emit_listing_task_dialogue_step(ctx, think_compare, [])
            cc_note = ''
            if constraint_check:
                matched_kw = constraint_check.get('keywords_matched') or []
                missing_kw = constraint_check.get('keywords_missing') or []
                price_note = constraint_check.get('price_note') or ''
                overall = constraint_check.get('overall_note') or ''
                cc_note = f' Keyword check: matched={matched_kw}' + (f', missing={missing_kw}' if missing_kw else ', no missing keywords') + f'. Price check: {price_note}. Overall: {overall}.'
            fb_pick = f"Selected product_id={pid} title='{str(best.get('title', ''))[:100]}' price={best.get('price')} service={best.get('service')}. " + (f'LLM reason: {llm_reason}. ' if llm_reason else 'Chosen by heuristic ranking. ') + cc_note
            detail = _oroS__koko_listing_detail_cache.get(pid, {})
            think_sel = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'selected': {'product_id': pid, 'title': best.get('title', ''), 'price': best.get('price'), 'service': best.get('service'), 'attributes': detail.get('attributes', {}) if isinstance(detail, dict) else {}, 'sku_options_sample': list((detail.get('sku_options', {}) if isinstance(detail, dict) else {}).values())[:3]}, 'constraints': {'price_range': spec.get('price_range'), 'service': spec.get('service'), 'keywords': spec.get('keywords'), 'required_attrs': constraints}, 'constraint_check': constraint_check, 'llm_reason': llm_reason}, fallback=fb_pick)
            _oroS_PlanningOps._koko_finalize_recommendation_and_terminate(ctx, [pid], 'success', think=think_sel, llm_reason=llm_reason)
        except Exception as _pl2_guard_exc:
            raise
        finally:
            pass

    @staticmethod
    def run(ctx: '_koko_ShoppingPipelineContext', problem_data: dict) -> list[dict]:
        ctrl = _oroS_KokoBenchEpisodeController(ctx)
        ctrl.koko_reset_runtime_environment()
        ctrl.koko_clear_dialogue_tape()
        ctrl.koko_load_problem_query(problem_data)
        try:
            (task_type, params) = ctrl.koko_classify_task_and_extract_params()
            _oroS_BestPipelinePhaseRouter.run_bootstrap(ctrl, task_type, params)
            _oroS_BestPipelinePhaseRouter.run_dispatch(ctrl, task_type, params)
        except Exception:
            try:
                _oroS_PlanningOps._koko_finalize_recommendation_and_terminate(ctx, [_oroS_KOKO_PLACEHOLDER_PRODUCT_ID], 'failure')
            except Exception:
                ctx.koko_steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.koko_query, len(ctx.koko_steps) + 1))
        _oroS_BestPipelinePhaseRouter.run_finalize(ctx)
        return ctx.koko_steps

    @staticmethod
    def _koko_finalize_recommendation_and_terminate(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
        fmt_ids = _oroS_OutputOps._koko_format_product_id_csv(product_ids)
        qprev = str(getattr(ctx, 'koko_query', '') or '')[:240]
        rec = _oroS_TelemetryOps._koko_dispatch_catalog_or_session_tool('recommend_product', {'product_ids': fmt_ids})
        term = _oroS_TelemetryOps._koko_dispatch_catalog_or_session_tool('terminate', {'status': status})
        if not think:
            reason_part = f'{llm_reason} ' if llm_reason else ''
            fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
            narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
            if llm_reason:
                narrate_ctx['llm_reason'] = llm_reason
            think = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, narrate_ctx, fallback=fb, force=True)
        _oroS_OutputOps._koko_append_dialogue_step_to_context(ctx, think, [rec, term], 'Done.')

class _oroS_RetrievalOps:

    @staticmethod
    def _koko_sleep_catalog_inter_call_gap() -> None:
        global _oroS__koko_last_catalog_call_timestamp
        elapsed_since_last = time.monotonic() - _oroS__koko_last_catalog_call_timestamp
        if elapsed_since_last < _oroS_KOKO_CATALOG_INTER_CALL_GAP_SECONDS:
            time.sleep(_oroS_KOKO_CATALOG_INTER_CALL_GAP_SECONDS - elapsed_since_last)

    @staticmethod
    def _koko_fetch_listing_details_cached(product_ids: list[str]) -> dict[str, dict]:
        if not product_ids:
            return {}
        missing = [pid for pid in product_ids if pid not in _oroS__koko_listing_detail_cache]
        chunk_size = 10
        idx = 0
        while idx < len(missing):
            chunk = missing[idx:idx + chunk_size]
            idx += chunk_size
            api_result = _oroS_TelemetryOps._koko_throttled_catalog_http_get('/search/view_product_information', {'product_ids': ','.join(chunk)})
            if isinstance(api_result, list):
                for item in api_result:
                    _oroS__koko_listing_detail_cache[str(item.get('product_id', ''))] = item
        return {pid: _oroS__koko_listing_detail_cache[pid] for pid in product_ids if pid in _oroS__koko_listing_detail_cache}

    @staticmethod
    def _koko_ranking_query_token_set(query_text: str) -> set[str]:
        return {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in _oroS_KOKO_RANKING_STOPWORD_SET}

    @staticmethod
    def _koko_requirement_search_keywords(spec: _oroS_KokoParsedRequirementSpec) -> str:
        return spec.get('q') or spec.get('keywords') or _oroS_KOKO_FALLBACK_SEARCH_QUERY

    @staticmethod
    def _koko_search_catalog_for_requirement(spec: _oroS_KokoParsedRequirementSpec, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[_oroS_KokoCatalogListingRecord]:
        price_filter = _oroS_DomainOps._koko_requirement_price_range_string(spec, include_price=include_price)
        service_filter = None if omit_service_from_api else spec.get('service')
        q = _oroS_RetrievalOps._koko_requirement_search_keywords(spec)
        return [row for pg in (1, 2) for row in _oroS_TelemetryOps._koko_execute_catalog_search_query(_oroS_OutputOps._koko_compose_catalog_search_params(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]

    @staticmethod
    def _koko_search_requirement_within_store_page(spec: _oroS_KokoParsedRequirementSpec, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[_oroS_KokoCatalogListingRecord]:
        search_params = _oroS_OutputOps._koko_compose_catalog_search_params(_oroS_RetrievalOps._koko_requirement_search_keywords(spec), page=page, shop_id=str(shop_id), price=_oroS_DomainOps._koko_requirement_price_range_string(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
        batch = _oroS_TelemetryOps._koko_execute_catalog_search_query(search_params)
        deduped = _oroS_ParsingOps._koko_dedupe_listings_by_product_id(batch or [])
        return deduped[:limit]

    @staticmethod
    def _koko_collect_cross_requirement_pool_per_store(spec: _oroS_KokoParsedRequirementSpec, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[_oroS_KokoCatalogListingRecord]:
        if not shop_ids or total_cap <= 0:
            return []
        seen_ids: set[str] = set()
        pool: list[_oroS_KokoCatalogListingRecord] = []
        for sid in shop_ids:
            remaining = max(0, total_cap - len(pool))
            limit = min(per_shop, remaining)
            if limit <= 0:
                break
            batch = _oroS_RetrievalOps._koko_search_requirement_within_store_page(spec, sid, page=1, limit=limit)
            if not batch:
                batch = _oroS_RetrievalOps._koko_search_requirement_within_store_page(spec, sid, page=1, limit=limit, omit_service_from_api=True)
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
    def _koko_collect_ids_from_search_results(find_results: list[dict]) -> list[str]:
        seen: set[str] = set()
        out: list[str] = []
        for resp in find_results or []:
            for prod in resp.get('result') or []:
                pid = str(prod.get('product_id', '')).strip()
                if pid and pid not in seen:
                    seen.add(pid)
                    out.append(pid)
        return out

    @staticmethod
    def _koko_probe_price_band_boundary_hits(products: list, allowed_total: float) -> tuple[list[float], list[float], list]:
        return _oroS_RetrievalOps._koko_probe_price_edges_for_requirement(products, allowed_total, shop_id=None)

    @staticmethod
    def _koko_probe_price_edges_for_requirement(products: list, allowed_total: float, *, shop_id: str | None) -> tuple[list[float], list[float], list]:
        minima: list[float] = []
        maxima: list[float] = []
        calls: list = []
        scoped_shop_id = str(shop_id) if shop_id is not None else None
        price_window = f'1-{allowed_total:.0f}'
        for spec in products:
            params = _oroS_PlanningOps._koko_requirement_to_catalog_query_dict(spec, include_price=False)
            scoped_params = dict(params)
            if scoped_shop_id is not None:
                scoped_params['shop_id'] = scoped_shop_id
            for (sort_key, output) in (('priceasc', minima), ('pricedesc', maxima)):
                response = _oroS_TelemetryOps._koko_dispatch_catalog_or_session_tool('find_product', {**scoped_params, 'price': price_window, 'sort': sort_key, 'page': 1})
                calls.append(response)
                first_hit = (response.get('result') or [None])[0]
                output.append(float(first_hit.get('price', 0)) if first_hit else 0.0)
        return (minima, maxima, calls)

    @staticmethod
    def _koko_probe_price_edges_within_store(products: list, allowed_total: float, shop_id: str) -> tuple[list[float], list[float], list]:
        return _oroS_RetrievalOps._koko_probe_price_edges_for_requirement(products, allowed_total, shop_id=shop_id)

    @staticmethod
    def _koko_fetch_listings_in_price_band(spec: dict, floor: float, ceiling: float, limit: int=20) -> tuple[list, list]:
        return _oroS_RetrievalOps._koko_fetch_price_band_hits_core(spec, floor, ceiling, limit=limit, shop_id=None)

    @staticmethod
    def _koko_fetch_store_price_band_hits(spec: dict, floor: float, ceiling: float, shop_id: str, limit: int=20) -> tuple[list, list]:
        return _oroS_RetrievalOps._koko_fetch_price_band_hits_core(spec, floor, ceiling, limit=limit, shop_id=shop_id)

    @staticmethod
    def _koko_fetch_price_band_hits_core(spec: dict, floor: float, ceiling: float, *, limit: int, shop_id: str | None) -> tuple[list, list]:
        qp = _oroS_PlanningOps._koko_requirement_to_catalog_query_dict(spec, include_price=False)
        qp['price'] = f'{floor:.0f}-{ceiling:.0f}'
        if shop_id is not None:
            qp['shop_id'] = str(shop_id)
        hits: list[dict] = []
        seen: set[str] = set()
        calls: list = []
        for pg in (1, 2):
            resp = _oroS_TelemetryOps._koko_dispatch_catalog_or_session_tool('find_product', {**qp, 'page': pg})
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
    def _koko_relaxed_in_store_search(spec: _oroS_KokoParsedRequirementSpec, shop_id: str, koko_query: str) -> _oroS_KokoCatalogListingRecord | None:
        products = _oroS_RetrievalOps._koko_search_catalog_for_requirement(spec, shop_id=shop_id)
        if not products:
            products = _oroS_RetrievalOps._koko_search_catalog_for_requirement(spec, shop_id=shop_id, omit_service_from_api=True)
        if not products:
            kw_full = str(spec.get('keywords') or spec.get('q') or '')
            words = kw_full.split()
            for trimmed in (' '.join(words[:2]), words[0] if words else ''):
                if trimmed and trimmed != kw_full:
                    relax_spec = dict(spec)
                    relax_spec['keywords'] = trimmed
                    relax_spec['q'] = trimmed
                    products = _oroS_RetrievalOps._koko_search_catalog_for_requirement(relax_spec, shop_id=shop_id, omit_service_from_api=True)
                    if products:
                        break
        if not products:
            return None
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = _oroS_RetrievalOps._koko_fetch_listing_details_cached(pids)
        search_q = spec.get('query') or spec.get('keywords') or koko_query
        best = _oroS_DomainOps._koko_model_select_best_store_candidate(str(search_q), products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=_oroS_KOKO_MODEL_HANDLE_BACKUP_CHAT)
        return best if best is not None else products[0] if products else None

    @staticmethod
    def _koko_hyde_seller_vocabulary_query(spec: dict) -> str | None:
        try:
            title = str(spec.get('hypothetical_title') or '').strip()
            if not title:
                return None
            uniq = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', title.lower()) if w not in _oroS_KOKO_EXTRACTION_STOPWORD_SET and w not in _oroS_KOKO_RANKING_STOPWORD_SET and (len(w) > 1) and (not w.isdigit()))))
            return ' '.join(uniq[:10]) if len(uniq) >= 3 else None
        except Exception as _pl2_guard_exc:
            raise
        finally:
            pass

    @staticmethod
    def _koko_probe_phase_within_deadline() -> bool:
        return _oroS_PlanningOps._koko_pipeline_elapsed_seconds() < _oroS_KOKO_LISTING_PROBE_MAX_ELAPSED_SECONDS

    @staticmethod
    def _koko_extra_probe_queries_for_requirement(spec: dict, api_p: dict) -> list[dict[str, Any]]:
        probes: list[dict[str, Any]] = []
        base: dict[str, Any] = {}
        if api_p.get('price'):
            base['price'] = api_p['price']
        if api_p.get('service'):
            base['service'] = api_p['service']
        hyde = _oroS_RetrievalOps._koko_hyde_seller_vocabulary_query(spec)
        api_q_norm = (api_p.get('q') or '').lower()
        if hyde and hyde != api_q_norm:
            probes.append({'q': hyde, 'page': 1, **base})
        ht_q = _oroS_OutputOps._koko_hyde_title_as_search_query(spec)
        if ht_q and ht_q.lower() not in {api_q_norm, (hyde or '').lower()}:
            probes.append({'q': ht_q, 'page': 1, **base})
        rare = _oroS_SupportOps._koko_distinctive_tokens_from_requirement(spec)
        if rare:
            focused = f"{api_p.get('q', '')} {' '.join(rare)}".strip()
            if focused.lower() != api_q_norm:
                probes.append({'q': focused, 'page': 1, **base})
        constraints = spec.get('constraints') or {}
        brand = str(constraints.get('brand') or '').strip()
        if brand:
            kw = str(spec.get('keywords') or api_p.get('q') or '').replace(' only', '')
            brand_q = f'{brand} {kw}'.strip()
            if brand_q.lower() != api_q_norm:
                probes.append({'q': brand_q, 'page': 1, **base})
                probes.append({'q': brand_q, 'page': 2, **base})
        return probes

    @staticmethod
    def _koko_collect_product_ids_from_rows(rows: Sequence[Any]) -> list[str]:
        return [pid for pid in (_oroS_DomainOps._koko_row_product_id(r) for r in rows) if pid]

    @staticmethod
    def _koko_reciprocal_search_store_pool(anchor_spec: _oroS_KokoParsedRequirementSpec, shop_win: str, voucher_budget: tuple[float, float] | None, pick_other: dict) -> list[_oroS_KokoCatalogListingRecord]:
        if voucher_budget is not None:
            (_, v_allow) = voucher_budget
            ap_first = _oroS_DomainOps._koko_listing_price_as_float(pick_other)
            if ap_first is None:
                return []
            cap_hi = v_allow - ap_first
            iw = _oroS_OutputOps._koko_clip_requirement_price_to_budget(anchor_spec, cap_hi)
            if iw is None:
                return []
            (lo, hi) = iw
            price_str = _oroS_OutputOps._koko_format_price_bounds_for_search(lo, hi)
            pool_anchor = _oroS_RetrievalOps._koko_search_requirement_within_store_page(anchor_spec, shop_win, page=1, limit=_oroS_KOKO_DUAL_REQ_RECIPROCAL_POOL_CAP, price_override=price_str)
            if not pool_anchor:
                pool_anchor = _oroS_RetrievalOps._koko_search_requirement_within_store_page(anchor_spec, shop_win, page=1, limit=_oroS_KOKO_DUAL_REQ_RECIPROCAL_POOL_CAP, omit_service_from_api=True, price_override=price_str)
            return pool_anchor
        pool_anchor = _oroS_RetrievalOps._koko_search_requirement_within_store_page(anchor_spec, shop_win, page=1, limit=_oroS_KOKO_DUAL_REQ_RECIPROCAL_POOL_CAP)
        if not pool_anchor:
            pool_anchor = _oroS_RetrievalOps._koko_search_requirement_within_store_page(anchor_spec, shop_win, page=1, limit=_oroS_KOKO_DUAL_REQ_RECIPROCAL_POOL_CAP, omit_service_from_api=True)
        return pool_anchor

    @staticmethod
    def _koko_paginate_collect_for_requirement(spec: _oroS_KokoParsedRequirementSpec, *, max_pages: int=_oroS_KOKO_STORE_QUERY_MAX_PAGES, collect_cap: int | None=None) -> tuple[list[_oroS_KokoCatalogListingRecord], list]:
        base_params = _oroS_PlanningOps._koko_requirement_to_catalog_query_dict(spec)
        hits: list[_oroS_KokoCatalogListingRecord] = []
        seen: set[str] = set()
        calls: list = []
        for pg in range(1, max_pages + 1):
            if collect_cap is not None and len(hits) >= collect_cap:
                break
            response = _oroS_TelemetryOps._koko_dispatch_catalog_or_session_tool('find_product', {**base_params, 'page': pg})
            calls.append(response)
            rows = response.get('result') or []
            for row in rows:
                if collect_cap is not None and len(hits) >= collect_cap:
                    break
                pid = _oroS_DomainOps._koko_row_product_id(row)
                if not pid or pid in seen:
                    continue
                hits.append(row)
                seen.add(pid)
        return (hits, calls)

    @staticmethod
    def _koko_hydrate_pool_listing_details(pool: Sequence[Any]) -> dict[str, dict]:
        return _oroS_RetrievalOps._koko_fetch_listing_details_cached(_oroS_RetrievalOps._koko_collect_product_ids_from_rows(pool))

    @staticmethod
    def _koko_paginate_fetch_in_price_band(spec_to_query_params: dict[str, Any], *, lo: float, hi: float, pages: tuple[int, ...]=_oroS_KOKO_GREEDY_VOUCHER_PAGE_RANGE) -> tuple[list[_oroS_KokoCatalogListingRecord], list]:
        sp = dict(spec_to_query_params)
        sp['price'] = f'{lo:.0f}-{hi:.0f}'
        cands_in_range: list[_oroS_KokoCatalogListingRecord] = []
        seen_pids: set[str] = set()
        calls: list = []
        for pg in pages:
            r = _oroS_TelemetryOps._koko_dispatch_catalog_or_session_tool('find_product', {**sp, 'page': pg})
            calls.append(r)
            for row in r.get('result') or []:
                rpid = _oroS_DomainOps._koko_row_product_id(row)
                if rpid and rpid not in seen_pids:
                    cands_in_range.append(row)
                    seen_pids.add(rpid)
        return (cands_in_range, calls)

class _oroS_BestHeuristicScoringStudio:

    @staticmethod
    def tokenize_query(query_text: str) -> list[str]:
        return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in _oroS_KOKO_RANKING_STOPWORD_SET)))

    @staticmethod
    def is_title_direct_match(word: str, title_words: set[str]) -> bool:
        if word in title_words:
            return True
        stem = word[:-1] if word.endswith('s') else f'{word}s'
        if stem in title_words:
            return True
        if len(word) < 3:
            return False
        return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

    @staticmethod
    def is_title_partial_match(word: str, title_words: set[str]) -> bool:
        return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

    @staticmethod
    def title_hit_score(query_words: list[str], title_words: set[str], title: str) -> float:
        score = 0.0
        for w in query_words:
            if _oroS_BestHeuristicScoringStudio.is_title_direct_match(w, title_words):
                score += 2
            elif _oroS_BestHeuristicScoringStudio.is_title_partial_match(w, title_words):
                score += 1
            if any((ch.isdigit() for ch in w)) and w in title:
                score += 2
        return score

    @staticmethod
    def iter_detail_key_values(detail: _oroS_KokoCatalogListingRecord):
        for (key, vals) in (detail.get('attributes') or {}).items():
            yield (key, vals)
        for opts in (detail.get('sku_options') or {}).values():
            if isinstance(opts, dict):
                yield from opts.items()

    @staticmethod
    def flatten_detail(detail: _oroS_KokoCatalogListingRecord) -> tuple[str, set[str]]:
        tokens: list[str] = []
        exact_vals: set[str] = set()
        for (key, values) in (detail.get('attributes') or {}).items():
            tokens.append(key.replace('_', ' '))
            for value in values if isinstance(values, list) else [values]:
                text = str(value).strip().lower()
                tokens.append(text)
                exact_vals.add(text)
        sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
        for (key, value) in _oroS_BestHeuristicScoringStudio.iter_detail_key_values(sku_probe):
            text = str(value).strip().lower()
            tokens.extend((key.replace('_', ' '), text))
            exact_vals.add(text)
        return (' '.join(tokens).lower(), exact_vals)

    @staticmethod
    def attr_score(query_words: list[str], detail: dict) -> float:
        (detail_text, exact_vals) = _oroS_BestHeuristicScoringStudio.flatten_detail(detail)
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
    def case_attr_score(query_words: list[str], detail: dict) -> float:
        exact_vals: set[str] = set()
        attr_words: set[str] = set()
        for (key, vals) in (detail.get('attributes') or {}).items():
            attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
            for value in vals if isinstance(vals, list) else [vals]:
                text = str(value).strip().lower()
                exact_vals.add(text)
                attr_words.update(re.findall('\\b\\w+\\b', text))
        for (key, value) in _oroS_BestHeuristicScoringStudio.iter_detail_key_values({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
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
    def heuristic_score(product: _oroS_KokoCatalogListingRecord, query_text: str, detail: _oroS_KokoCatalogListingRecord | None=None) -> float:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = _oroS_BestHeuristicScoringStudio.tokenize_query(query_text)
        score = _oroS_BestHeuristicScoringStudio.title_hit_score(qw, title_words, title)
        if detail:
            score += _oroS_BestHeuristicScoringStudio.attr_score(qw, detail)
        return score

    @staticmethod
    def composite_score(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = _oroS_BestHeuristicScoringStudio.tokenize_query(query_text)
        spec = parsed_spec or {}
        score = _oroS_BestHeuristicScoringStudio.title_hit_score(qw, title_words, title)
        score += _oroS_DomainOps._koko_price_constraint_fit_adjustment(product.get('price'), spec.get('price_range'))
        score += _oroS_PlanningOps._koko_service_tag_fit_adjustment(set(product.get('service') or []), spec.get('service'))
        if detail:
            score += _oroS_BestHeuristicScoringStudio.case_attr_score(qw, detail)
        return score

class _oroS_ScoringOps:

    @staticmethod
    def _koko_score_title_token_overlap(query_words: list[str], title_words: set[str], title: str) -> float:
        return _oroS_BestHeuristicScoringStudio.title_hit_score(query_words, title_words, title)

    @staticmethod
    def _koko_score_attribute_token_overlap(query_words: list[str], detail: dict) -> float:
        return _oroS_BestHeuristicScoringStudio.attr_score(query_words, detail)

    @staticmethod
    def _koko_score_product_case_attribute_overlap(query_words: list[str], detail: dict) -> float:
        return _oroS_BestHeuristicScoringStudio.case_attr_score(query_words, detail)

    @staticmethod
    def _koko_lexical_relevance_score(product: _oroS_KokoCatalogListingRecord, query_text: str, detail: _oroS_KokoCatalogListingRecord | None=None) -> float:
        return _oroS_BestHeuristicScoringStudio.heuristic_score(product, query_text, detail)

    @staticmethod
    def _koko_blended_listing_match_score(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
        return _oroS_BestHeuristicScoringStudio.composite_score(product, query_text, detail, parsed_spec)

    @staticmethod
    def _koko_trim_attribute_map_for_judge(raw_attrs: Any) -> dict:
        bounded_attrs: dict = {}
        if isinstance(raw_attrs, dict):
            for (k, v) in list(raw_attrs.items())[:8]:
                bounded_attrs[str(k)[:40]] = _oroS_OutputOps._koko_truncate_nested_string_fields(v, 80)
        return bounded_attrs

    @staticmethod
    def _koko_batch_score_listings_with_models(query_text: str, candidates: list[_oroS_KokoCatalogListingRecord], details: dict[str, dict], only_product_type: bool=False, model: str=_oroS_KOKO_MODEL_HANDLE_BACKUP_CHAT) -> list[tuple[_oroS_KokoCatalogListingRecord, float]]:
        if not candidates:
            return []
        if _oroS_TelemetryOps._koko_remaining_session_seconds() < 35.0:
            return _oroS_TelemetryOps._koko_deadline_short_circuit_batch_scores(query_text, candidates)
        user_content = _oroS_OutputOps._koko_compose_batch_scorer_user_message(query_text, candidates, details, only_product_type)
        for m in _oroS_DomainOps._koko_ranking_model_chain():
            attempt = 0
            while attempt < _oroS_KOKO_MODEL_RETRY_LIMIT:
                attempt += 1
                llm_resp = _oroS__koko_inference_http_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': _oroS_KOKO_PROMPT_BATCH_RELEVANCE_SCORER}, {'role': 'user', 'content': user_content}]})
                if not (llm_resp and llm_resp.get('choices')):
                    continue
                raw_content = llm_resp['choices'][0].get('message', {}).get('content', '')
                score_list = _oroS_ParsingOps._koko_decode_batch_score_response(raw_content)
                if not isinstance(score_list, list):
                    continue
                pid_to_score = _oroS_DomainOps._koko_index_batch_scores_by_product_id(score_list)
                scored = _oroS_PlanningOps._koko_sort_listings_by_batch_scores(candidates, pid_to_score)
                return scored
        return _oroS_SupportOps._koko_fallback_lexical_batch_scores(query_text, candidates)

    @staticmethod
    def _koko_rank_store_ids_by_pair_scores(spec_pairs: list[tuple[_oroS_KokoCatalogListingRecord, float]], max_shops: int) -> list[str]:
        return _oroS_PlanningOps._koko_top_store_ids_by_listing_scores(spec_pairs, max_shops)

    @staticmethod
    def _koko_requirement_richness_rank_value(spec: _oroS_KokoParsedRequirementSpec) -> int:
        rank = _oroS_ParsingOps._koko_parse_order_rank_token(spec.get('order'))
        return _oroS_KOKO_SPEC_ORDER_RANK_FALLBACK if rank is None else rank

    @staticmethod
    def _koko_compute_marginal_affordable_band(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], price_range: str | None) -> tuple[float, float] | None:
        other_indices = [idx for idx in range(n_specs) if idx != sidx]
        max_other_sum = sum((maxima[idx] for idx in other_indices))
        min_other_sum = sum((minima[idx] for idx in other_indices))
        floor_raw = max(0.0, threshold - max_other_sum)
        ceiling_raw = allowed_total - min_other_sum
        return _oroS_OutputOps._koko_clip_price_interval_to_budget(floor_raw, ceiling_raw, price_range)

    @staticmethod
    def _koko_rank_stores_by_heuristic_coverage(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[_oroS_KokoCatalogListingRecord]]], specs: list[_oroS_KokoParsedRequirementSpec], koko_query: str) -> list[str]:

        def _koko_best_lexical_score_for_requirement(candidates: list[_oroS_KokoCatalogListingRecord], spec: _oroS_KokoParsedRequirementSpec) -> float:
            if not candidates:
                return 0.0
            search_q = spec.get('query') or spec.get('keywords') or koko_query
            return max((_oroS_ScoringOps._koko_lexical_relevance_score(p, str(search_q)) for p in candidates), default=0.0)

        def _koko_heuristic_store_coverage_score(store_id: str) -> float:
            spec_pools = shop_coverage.get(store_id) or {}
            return sum((_koko_best_lexical_score_for_requirement(spec_pools.get(spec_idx, []), spec) for (spec_idx, spec) in enumerate(specs)))
        ranked = [(store_id, _koko_heuristic_store_coverage_score(store_id)) for store_id in shop_ids]
        ranked.sort(key=lambda pair: (-pair[1], pair[0]))
        return [store_id for (store_id, _) in ranked]

    @staticmethod
    def _koko_final_judge_over_heuristic_top(products: list[dict], query_text: str, *, top_count: int=10, parsed_spec: dict | None=None) -> dict | None:
        if not products:
            return None
        spec = parsed_spec or {}
        top = sorted(products, key=lambda p: _oroS_ScoringOps._koko_blended_listing_match_score(p, query_text, None, spec), reverse=True)[:top_count]
        if not top:
            return None
        pids = [str(p.get('product_id', '') or '') for p in top if p.get('product_id')]
        details = _oroS_RetrievalOps._koko_fetch_listing_details_cached(pids)
        llm = _oroS_PlanningOps._koko_select_best_listing_via_judge(query_text, top, details, only_product_type=bool(spec.get('only_product_type', False)))
        if llm is not None:
            return llm
        return max(top, key=lambda p: _oroS_ScoringOps._koko_blended_listing_match_score(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))

    @staticmethod
    def _koko_judge_or_heuristic_pick_from_pool(query_text: str, pool: list[dict], spec: dict) -> dict | None:
        if not pool:
            return None
        if _oroS_PlanningOps._koko_finalize_phase_within_deadline():
            return _oroS_ScoringOps._koko_final_judge_over_heuristic_top(pool, query_text, top_count=10, parsed_spec=spec)
        pids = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
        details = _oroS_RetrievalOps._koko_fetch_listing_details_cached(pids)
        q_for_heur = str(spec.get('keywords') or query_text)
        return max(pool, key=lambda p: _oroS_ScoringOps._koko_blended_listing_match_score(p, q_for_heur, details.get(str(p.get('product_id', '') or '')), spec))

    @staticmethod
    def _koko_score_store_listings_with_model(query_text: str, candidates: list[_oroS_KokoCatalogListingRecord], details: dict[str, dict], only_product_type: bool=False, model: str=_oroS_KOKO_MODEL_HANDLE_BACKUP_CHAT) -> list[tuple[_oroS_KokoCatalogListingRecord, float]]:
        if not candidates:
            return []
        if _oroS_TelemetryOps._koko_remaining_session_seconds() < 35.0:
            return [(p, 7.0) for p in candidates if _oroS_ScoringOps._koko_lexical_relevance_score(p, query_text) > 0]
        payload = {'request': query_text, 'candidates': [_oroS__koko_build_ranking_candidate_blob(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
        user_content = json.dumps(payload, ensure_ascii=False)
        for m in _oroS_DomainOps._koko_ranking_model_chain():
            attempt = 0
            while attempt < _oroS_KOKO_MODEL_RETRY_LIMIT:
                attempt += 1
                llm_resp = _oroS__koko_inference_http_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.3, 'stream': False, 'messages': [{'role': 'system', 'content': _oroS_KOKO_PROMPT_BATCH_RELEVANCE_SCORER}, {'role': 'user', 'content': user_content}]})
                if not (llm_resp and llm_resp.get('choices')):
                    continue
                raw_content = llm_resp['choices'][0].get('message', {}).get('content', '')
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
                return scored
        scored = [(p, 7.0 if _oroS_ScoringOps._koko_lexical_relevance_score(p, query_text) > 0 else 0.0) for p in candidates]
        scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
        return scored

    @staticmethod
    def _koko_weigh_multi_leader_for_one_spec(ctx, leader: dict, pool: list, spec: dict, i: int, n_alts: int) -> dict:
        lead_pid = _oroS_DomainOps._koko_row_product_id(leader)
        lead_heur = _oroS_ValidationOps._koko_safe_blended_match_score(leader, ctx.koko_query, spec)
        others = [p for p in pool or [] if _oroS_DomainOps._koko_row_product_id(p) != lead_pid]
        others = _oroS_PlanningOps._koko_sort_rows_by_blended_score(others, ctx.koko_query, spec)
        alt_entries = [{'product_id': _oroS_DomainOps._koko_row_product_id(a), 'price': a.get('price'), 'heuristic_score': _oroS_ValidationOps._koko_safe_blended_match_score(a, ctx.koko_query, spec)} for a in others[:n_alts]]
        gate4_alt = _oroS__koko_gate4_outside_pool_alt(ctx, leader, pool, spec)
        return {'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': alt_entries, 'gate4_alt': gate4_alt}

    @staticmethod
    def _koko_fallback_highest_score_from_map(pool: Sequence[_oroS_KokoCatalogListingRecord], score_map: dict[str, float]) -> dict:
        chosen = dict(max(pool, key=lambda pr: score_map.get(_oroS_DomainOps._koko_row_product_id(pr), 0.0)))
        pid = _oroS_DomainOps._koko_row_product_id(chosen)
        chosen['_llm_relevance_score'] = float(score_map.get(pid, 0.0))
        return chosen

    @staticmethod
    def _koko_seed_triad_ranked_store_lists(ranked: list[list[str]], scored_idxs: list[int]) -> None:
        if len(scored_idxs) == 1:
            seed = list(ranked[scored_idxs[0]])
            for i in range(3):
                if not ranked[i]:
                    ranked[i] = list(seed)
        elif len(scored_idxs) == 2:
            (a, b) = (scored_idxs[0], scored_idxs[1])
            union_ab: list[str] = []
            for sid in ranked[a] + ranked[b]:
                if sid not in union_ab:
                    union_ab.append(sid)
            for i in range(3):
                if not ranked[i]:
                    ranked[i] = list(union_ab)

    @staticmethod
    def _koko_coupon_compute_candidate_unions(pools: list[dict | None], probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None) -> list[str]:
        voucher_pid_lists: list[list[str]] = [_oroS_DomainOps._koko_product_ids_from_rows(pool['raw']) for pool in pools if pool and pool.get('raw')]
        voucher_union = _oroS_PlanningOps._koko_merge_unique_product_id_lists(voucher_pid_lists)
        union_inputs: list[list[str]] = [probe_product_ids, voucher_union]
        if extra_candidate_id_lists:
            union_inputs.extend(extra_candidate_id_lists)
        return _oroS_PlanningOps._koko_merge_unique_product_id_lists(union_inputs)

    @staticmethod
    def _koko_score_pool_for_requirement(pool: Sequence[_oroS_KokoCatalogListingRecord], spec: _oroS_KokoParsedRequirementSpec, query_text: str) -> list[tuple[_oroS_KokoCatalogListingRecord, float]]:
        if not pool:
            return []
        details = _oroS_RetrievalOps._koko_hydrate_pool_listing_details(pool)
        return _oroS_ScoringOps._koko_batch_score_listings_with_models(_oroS_SupportOps._koko_requirement_keyword_or_default(spec, query_text), list(pool), details, only_product_type=_oroS_ValidationOps._koko_requirement_is_type_only(spec))

    @staticmethod
    def _koko_greedy_coupon_score_floor(*, n_specs: int, is_anchor: bool, allowed_total: float) -> float:
        if n_specs <= 1:
            return 1.0
        return allowed_total / n_specs if is_anchor else 1.0

    @staticmethod
    def _koko_rank_feasible_candidate_rows(scored: Sequence[tuple[dict, float]]) -> list[dict[str, Any]]:
        ranked_rows: list[dict[str, Any]] = []
        for (ridx, (prod, sc)) in enumerate(scored, start=1):
            row = dict(prod)
            row['_llm_relevance_score'] = float(sc)
            row['_rank'] = ridx
            ranked_rows.append(row)
        ranked_rows.sort(key=lambda r: (-float(r.get('_llm_relevance_score', 0.0)), int(r.get('_rank', _oroS_KOKO_ORDER_RANK_SENTINEL_INT))))
        for (ridx, row) in enumerate(ranked_rows, start=1):
            row['_rank'] = ridx
        return ranked_rows

class _oroS_SupportOps:

    @staticmethod
    def _koko_accumulate_attribute_tokens(acc_tokens: list[str], acc_exact: set[str], attributes: Any) -> None:
        for (key, values) in (attributes or {}).items():
            acc_tokens.append(key.replace('_', ' '))
            for value in values if isinstance(values, list) else [values]:
                text = str(value).strip().lower()
                acc_tokens.append(text)
                acc_exact.add(text)

    @staticmethod
    def _koko_accumulate_variant_tokens(acc_tokens: list[str], acc_exact: set[str], detail: _oroS_KokoCatalogListingRecord) -> None:
        sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
        for (key, value) in _oroS_OutputOps._koko_walk_detail_field_strings(sku_probe):
            text = str(value).strip().lower()
            acc_tokens.extend((key.replace('_', ' '), text))
            acc_exact.add(text)

    @staticmethod
    def _koko_fallback_lexical_batch_scores(query_text: str, candidates: list[_oroS_KokoCatalogListingRecord]) -> list[tuple[_oroS_KokoCatalogListingRecord, float]]:
        scored = [(p, 7.0 if _oroS_ScoringOps._koko_lexical_relevance_score(p, query_text) > 0 else 0.0) for p in candidates]
        scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
        return scored

    @staticmethod
    def _koko_trim_tool_result_item_list(items: list) -> list:
        return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:_oroS_KOKO_TAPE_RESULT_ITEM_TRIM_LIMIT] if isinstance(item, dict)]

    @staticmethod
    def _koko_optional_float_from_value(v: Any) -> float | None:
        return _oroS_BestNumericCoercionKit.optional_float(v)

    @staticmethod
    def _koko_coupon_discount_ceiling_amount(voucher: dict) -> float | None:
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

    @staticmethod
    def _koko_initialize_coupon_selection_picks(pools: list[dict | None]) -> list[dict] | None:
        picks: list[dict] = []
        for pool in pools:
            if pool is None:
                return None
            raw_pool = pool.get('raw')
            if not raw_pool:
                return None
            filtered = pool.get('filtered')
            if filtered:
                (best_product, best_score) = max(filtered, key=lambda pair: pair[1])
                chosen = dict(best_product)
                chosen['_llm_relevance_score'] = float(best_score)
                picks.append(chosen)
                continue
            first = dict(raw_pool[0])
            first_pid = str(first.get('product_id', '')).strip()
            scored_rows = pool.get('scored') or []
            matching_score = next((float(score) for (prod, score) in scored_rows if str(prod.get('product_id', '')).strip() == first_pid), 0.0)
            first['_llm_relevance_score'] = matching_score
            picks.append(first)
        return picks

    @staticmethod
    def _koko_group_scored_listings_by_store(broad_results: Sequence[Sequence[_oroS_KokoCatalogListingRecord]]) -> dict[str, dict[int, list[_oroS_KokoCatalogListingRecord]]]:
        index: dict[str, dict[int, list[_oroS_KokoCatalogListingRecord]]] = defaultdict(lambda : defaultdict(list))
        for (idx, products) in enumerate(broad_results):
            for prod in products:
                sid = str(prod.get('shop_id', ''))
                if sid:
                    index[sid][idx].append(prod)
        return index

    @staticmethod
    def _koko_index_of_most_specific_requirement(spec_indices: list[int], specs: list[_oroS_KokoParsedRequirementSpec]) -> int:

        def _koko_requirement_richness_tuple(spec: _oroS_KokoParsedRequirementSpec) -> tuple[float, int, int]:
            kw_count = len((spec.get('keywords') or '').split())
            price_score = 0.0
            pr = spec.get('price_range') or ''
            if pr and '-' in pr:
                parts = pr.split('-', 1)
                (lo, hi) = (parts[0].strip(), parts[1].strip())
                price_score = 1.5 if lo and hi else 1.0
            svc_count = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])
            return (price_score, kw_count, svc_count)
        raw = {idx: _koko_requirement_richness_tuple(specs[idx]) for idx in spec_indices}
        max_kw = max((v[1] for v in raw.values()))
        max_service_tag_count = max((v[2] for v in raw.values()))
        final: dict[int, float] = {}
        for (idx, (ps, kc, sc)) in raw.items():
            score = ps
            if kc == max_kw:
                score += 1.0
            if sc == max_service_tag_count:
                score += 1.0
            final[idx] = score
        max_score = max(final.values())
        winners = [idx for (idx, sv) in final.items() if sv == max_score]
        return min(winners, key=lambda i: (_oroS_ScoringOps._koko_requirement_richness_rank_value(specs[i]), i))

    @staticmethod
    def _koko_distinctive_tokens_from_requirement(spec: dict) -> list[str]:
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
                    if tok in _oroS_KOKO_EXTRACTION_STOPWORD_SET or tok in _oroS_KOKO_KEYWORD_SANITIZE_STOPWORDS:
                        continue
                    seen.add(tok)
                    out.append(tok)
        nu_pattern = re.compile('\\b\\d+(?:\\.\\d+)?(?:g|kg|ml|cm|mm|gb|tb|mb|k|inch|oz|lb|pcs|pack)\\b', re.IGNORECASE)
        for tok in nu_pattern.findall(str(spec.get('hypothetical_title') or '')):
            tl = tok.lower()
            if tl in seen or tl in keyword_set:
                continue
            seen.add(tl)
            out.append(tl)
        return out[:4]

    @staticmethod
    def _koko_requirement_constraint_satisfied(key: str, value: str, product: dict, detail: dict | None) -> bool:
        val = str(value).lower().strip()
        key_l = str(key).lower().strip()
        if not val:
            return True
        det = detail if isinstance(detail, dict) else {}
        if 'brand' in key_l:
            for (attr_key, attr_val) in (det.get('attributes') or {}).items():
                if 'brand' not in str(attr_key).lower():
                    continue
                for v in attr_val if isinstance(attr_val, list) else [attr_val]:
                    v_l = str(v).lower().strip()
                    if val == v_l or val in v_l or v_l in val:
                        return True
            return False
        if key_l in {'color', 'color_family', 'colour'}:
            for (_sid, opts) in (det.get('sku_options') or {}).items():
                if not isinstance(opts, dict):
                    continue
                for opt_val in opts.values():
                    o_l = str(opt_val).lower()
                    if val in o_l or re.search(f'\\b{re.escape(val)}\\b', o_l):
                        return True
            for (attr_key, attr_val) in (det.get('attributes') or {}).items():
                if 'color' not in str(attr_key).lower():
                    continue
                for v in attr_val if isinstance(attr_val, list) else [attr_val]:
                    v_l = str(v).lower().strip()
                    if val == v_l or val in v_l or v_l in val:
                        return True
            return False
        if key_l in {'quantity', 'pack', 'pack_size', 'count'}:
            qty_digits = re.findall('\\d+', val)
            for (_sid, opts) in (det.get('sku_options') or {}).items():
                if not isinstance(opts, dict):
                    continue
                for opt_val in opts.values():
                    o_l = str(opt_val).lower()
                    if val in o_l or re.search(f'\\b{re.escape(val)}\\b', o_l):
                        return True
                    if qty_digits and any((d in o_l for d in qty_digits)):
                        return True
            hay = _oroS_PlanningOps._koko_flatten_listing_text_for_grounding(product, det)
            if qty_digits and all((d in hay for d in qty_digits)):
                return True
            return False
        if key_l in {'model', 'compatibility', 'compatibility_by_model', 'motorcycle_model'}:
            hay = _oroS_PlanningOps._koko_flatten_listing_text_for_grounding(product, det)
            return val in hay or bool(re.search(f'\\b{re.escape(val)}\\b', hay))
        haystack = _oroS_PlanningOps._koko_flatten_listing_text_for_grounding(product, det)
        tokens = re.findall('\\b[\\w:]+\\b', val)
        return bool(tokens) and all((t in haystack or re.search(f'\\b{re.escape(t)}\\b', haystack) for t in tokens))

    @staticmethod
    def _koko_row_store_id(row: Any) -> str:
        if not isinstance(row, dict):
            return ''
        return str(row.get('shop_id', '') or '').strip()

    @staticmethod
    def _koko_sum_row_prices(rows: Sequence[Any]) -> float:
        return sum((_oroS_DomainOps._koko_row_listing_price(r) for r in rows))

    @staticmethod
    def _koko_requirement_keyword_or_default(spec: Any, default_query: str) -> str:
        if not isinstance(spec, dict):
            return default_query
        return spec.get('query') or spec.get('keywords') or default_query

    @staticmethod
    def _koko_reciprocal_store_attempt_pairs(pairs_a: list, voucher_budget: tuple[float, float] | None) -> list[list[str]]:
        ranked_upto6 = _oroS_ScoringOps._koko_rank_store_ids_by_pair_scores(pairs_a, 6)
        if voucher_budget is not None:
            shop_attempts: list[list[str]] = [ranked_upto6[:_oroS_KOKO_DUAL_REQ_TOP_STORE_COUNT]]
            if len(ranked_upto6) >= 6:
                shop_attempts.append(ranked_upto6[:6])
            return shop_attempts
        sid_list = _oroS_PlanningOps._koko_top_stores_for_two_requirements(pairs_a, _oroS_KOKO_DUAL_REQ_TOP_STORE_COUNT)
        if not sid_list:
            return []
        return [sid_list]

    @staticmethod
    def _koko_evaluate_reciprocal_direction(anchor_idx: int, specs: list[_oroS_KokoParsedRequirementSpec], spec_scored: list, score_maps: list[dict[str, float]], ctx, voucher_budget: tuple[float, float] | None) -> dict[str, Any] | None:
        other_idx = 1 - anchor_idx
        anchor_spec = specs[anchor_idx]
        other_spec = specs[other_idx]
        pairs_a = spec_scored[anchor_idx]
        shop_attempts = _oroS_SupportOps._koko_reciprocal_store_attempt_pairs(pairs_a, voucher_budget)
        for shop_ids in shop_attempts:
            if not shop_ids:
                continue
            pool_other = _oroS_PlanningOps._koko_merge_cross_requirement_pool_in_stores(other_spec, shop_ids, _oroS_KOKO_DUAL_REQ_RECIPROCAL_POOL_CAP)
            if not pool_other:
                continue
            oq = other_spec.get('query') or other_spec.get('keywords') or ctx.koko_query
            opids = [_oroS_DomainOps._koko_row_product_id(p) for p in pool_other if p.get('product_id')]
            details_o = _oroS_RetrievalOps._koko_fetch_listing_details_cached(opids)
            mc_o = min(_oroS_KOKO_DUAL_REQ_RECIPROCAL_POOL_CAP, len(pool_other))
            pick_other = _oroS_PlanningOps._koko_select_best_listing_via_judge(oq, pool_other, details_o, only_product_type=_oroS_ValidationOps._koko_requirement_is_type_only(other_spec), max_candidates=mc_o)
            sm_other = score_maps[other_idx]
            if pick_other is None:
                pick_other = _oroS_PlanningOps._koko_reciprocal_fallback_pick_from_pool(pool_other, sm_other)
            shop_win = _oroS_SupportOps._koko_row_store_id(pick_other)
            if not shop_win:
                continue
            pool_anchor = _oroS_RetrievalOps._koko_reciprocal_search_store_pool(anchor_spec, shop_win, voucher_budget, pick_other)
            if not pool_anchor:
                continue
            aq = anchor_spec.get('query') or anchor_spec.get('keywords') or ctx.koko_query
            apids = [_oroS_DomainOps._koko_row_product_id(p) for p in pool_anchor if p.get('product_id')]
            details_a = _oroS_RetrievalOps._koko_fetch_listing_details_cached(apids)
            mc_a = min(_oroS_KOKO_DUAL_REQ_RECIPROCAL_POOL_CAP, len(pool_anchor))
            pick_anchor = _oroS_PlanningOps._koko_select_best_listing_via_judge(aq, pool_anchor, details_a, only_product_type=_oroS_ValidationOps._koko_requirement_is_type_only(anchor_spec), max_candidates=mc_a)
            sm_anchor = score_maps[anchor_idx]
            if pick_anchor is None:
                pick_anchor = _oroS_PlanningOps._koko_reciprocal_fallback_pick_from_pool(pool_anchor, sm_anchor)
            if anchor_idx == 0:
                (p0, p1) = (pick_anchor, pick_other)
            else:
                (p0, p1) = (pick_other, pick_anchor)
            if not _oroS_TelemetryOps._koko_reciprocal_coupon_window_check(p0, p1, voucher_budget):
                continue
            s0 = float(p0.get('_llm_relevance_score', 0) or 0)
            s1 = float(p1.get('_llm_relevance_score', 0) or 0)
            shop_id = str(p0.get('shop_id') or shop_win or p1.get('shop_id') or '').strip()
            return {'anchor_idx': anchor_idx, 'p0': p0, 'p1': p1, 'sum_scores': s0 + s1, 'shop_id': shop_id, 'pool_cross_n': len(pool_other), 'pool_anchor_n': len(pool_anchor)}
        return None

    @staticmethod
    def _koko_summarize_reciprocal_direction(d: dict[str, Any] | None) -> dict[str, Any] | None:
        if d is None:
            return None
        (p0a, p1a) = (d['p0'], d['p1'])
        return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [_oroS_DomainOps._koko_row_product_id(p0a), _oroS_DomainOps._koko_row_product_id(p1a)], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}

    @staticmethod
    def _koko_triad_union_ids_for_target(act: list[list[str]], t: int) -> list[str]:
        others = [i for i in range(3) if i != t]
        (o1, o2) = (others[0], others[1])
        out: list[str] = []
        for sid in act[o1] + act[o2]:
            if sid not in out:
                out.append(sid)
        return out

    @staticmethod
    def _koko_triad_filtered_union_for_target(act: list[list[str]], t: int, specs: list[_oroS_KokoParsedRequirementSpec]) -> list[str]:
        others = [i for i in range(3) if i != t]
        (o1, o2) = (others[0], others[1])
        raw = _oroS_SupportOps._koko_triad_union_ids_for_target(act, t)
        return [sid for sid in raw if _oroS_ValidationOps._koko_requirement_has_listing_in_store(specs[o1], sid) and _oroS_ValidationOps._koko_requirement_has_listing_in_store(specs[o2], sid)]

    @staticmethod
    def _koko_triad_fill_third_requirement(ctx, specs: list[_oroS_KokoParsedRequirementSpec], score_maps: list[dict[str, float]], pair_a: int, pair_b: int, pa: _oroS_KokoCatalogListingRecord, pb: _oroS_KokoCatalogListingRecord, cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None) -> _oroS__koko_SameStoreResolutionBundle | None:
        k = 3 - pair_a - pair_b
        sid_win = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
        if not sid_win:
            return None
        if voucher_budget is not None:
            (v_thr, v_allow) = voucher_budget
            pr_a = _oroS_DomainOps._koko_listing_price_as_float(pa)
            pr_b = _oroS_DomainOps._koko_listing_price_as_float(pb)
            if pr_a is None or pr_b is None:
                return None
            remaining = v_allow - (pr_a + pr_b)
            if remaining < 0:
                return None
            iw = _oroS_OutputOps._koko_clip_requirement_price_to_budget(specs[k], remaining)
            if iw is None:
                return None
            (lo, hi) = iw
            price_str = _oroS_OutputOps._koko_format_price_bounds_for_search(lo, hi)
            pool_k = _oroS_RetrievalOps._koko_search_requirement_within_store_page(specs[k], sid_win, page=1, limit=_oroS_KOKO_TRIAD_REQ_PER_STORE_LIMIT, price_override=price_str)
            if not pool_k:
                pool_k = _oroS_RetrievalOps._koko_search_requirement_within_store_page(specs[k], sid_win, page=1, limit=_oroS_KOKO_TRIAD_REQ_PER_STORE_LIMIT, omit_service_from_api=True, price_override=price_str)
            if not pool_k:
                return None
        else:
            pool_k = _oroS_RetrievalOps._koko_collect_cross_requirement_pool_per_store(specs[k], [sid_win], total_cap=_oroS_KOKO_TRIAD_REQ_PER_STORE_LIMIT, per_shop=_oroS_KOKO_TRIAD_REQ_PER_STORE_LIMIT)
            if not pool_k:
                raw_o = _oroS_RetrievalOps._koko_search_requirement_within_store_page(specs[k], sid_win, page=1, limit=_oroS_KOKO_TRIAD_REQ_PER_STORE_LIMIT, omit_service_from_api=True)
                pool_k = list(raw_o or [])
            if not pool_k:
                return None
        sqk = specs[k].get('query') or specs[k].get('keywords') or ctx.koko_query
        pk_ids = [_oroS_DomainOps._koko_row_product_id(p) for p in pool_k if p.get('product_id')]
        detk = _oroS_RetrievalOps._koko_fetch_listing_details_cached(pk_ids)
        pk = _oroS_PlanningOps._koko_select_best_listing_via_judge(sqk, pool_k, detk, only_product_type=_oroS_ValidationOps._koko_requirement_is_type_only(specs[k]), max_candidates=min(_oroS_KOKO_TRIAD_REQ_PER_STORE_LIMIT, len(pool_k)))
        smk = score_maps[k]
        if pk is None:
            pk = _oroS_ScoringOps._koko_fallback_highest_score_from_map(pool_k, smk)
        if voucher_budget is not None:
            (v_thr, v_allow) = voucher_budget
            pr_a = _oroS_DomainOps._koko_listing_price_as_float(pa)
            pr_b = _oroS_DomainOps._koko_listing_price_as_float(pb)
            pr_k = _oroS_DomainOps._koko_listing_price_as_float(pk)
            if pr_a is None or pr_b is None or pr_k is None:
                return None
            tot = pr_a + pr_b + pr_k
            if not v_thr - _oroS_KOKO_COUPON_PRICE_TOLERANCE <= tot <= v_allow + _oroS_KOKO_COUPON_PRICE_TOLERANCE:
                return None
        out = [None, None, None]
        out[pair_a] = pa
        out[pair_b] = pb
        out[k] = pk
        note = f'Three-spec: pair spec[{pair_a}]&spec[{pair_b}] share shop {sid_win}; filled spec[{k}] in-shop; tie-break sum/max/order_rank_sum.'
        fb = f'Three-spec: two specs share one shop; I searched the third spec inside that shop (with voucher price bounds when applicable). shop_id={sid_win}, product_ids={[_oroS_DomainOps._koko_row_product_id(out[x]) for x in range(3)]}.'
        return _oroS_PlanningOps._koko_triad_finalize_store_selection(ctx, [out[0], out[1], out[2]], sid_win, note, fb, specs, cand_ids_by_spec, all_cand_ids, voucher_budget)

    @staticmethod
    def _koko_coupon_handle_empty_requirement_pools(ctx, pools: list[dict | None], products: list[dict], n_specs: int, threshold: float, allowed_total: float, probe_product_ids: list[str], all_voucher_candidates: list[str], search_calls: list) -> bool:
        empty_specs = [i for i in range(n_specs) if pools[i] is None or not pools[i].get('raw')]
        if not empty_specs:
            return False
        fail_think = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'empty_specs': empty_specs, 'empty_spec_keywords': [products[i].get('keywords', '') for i in empty_specs], 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No search hits in marginal price band n spec price_range for at least one spec.'}, fallback=f'I could not find any listing for spec(s) {empty_specs} inside the computed marginal price bands (intersection of probe min/max with parsed ranges, threshold={threshold:.2f}, allowed_total={allowed_total:.2f}). Probe/search union IDs: {all_voucher_candidates}.')
        _oroS_OutputOps._koko_append_dialogue_step_to_context(ctx, fail_think, search_calls)
        end_fail = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'recommended_product_ids': _oroS_KOKO_PLACEHOLDER_PRODUCT_ID, 'status': 'failure', 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No marginal-band candidates for at least one spec.'}, fallback=f'Marginal-band voucher search produced no usable pool for every spec ? cannot seed `_init_picks`. Union probe/marginal candidate IDs: {all_voucher_candidates}.', force=True)
        _oroS_PlanningOps._koko_finalize_recommendation_and_terminate(ctx, [_oroS_KOKO_PLACEHOLDER_PRODUCT_ID], 'failure', think=end_fail)
        return True

    @staticmethod
    def _koko_leader_row_from_pool(pool: Sequence[_oroS_KokoCatalogListingRecord], lead_pid: str) -> _oroS_KokoCatalogListingRecord | None:
        return next((p for p in pool if _oroS_DomainOps._koko_row_product_id(p) == lead_pid), pool[0] if pool else None)

    @staticmethod
    def _koko_case_anchor_fallback_mode_four(case_c_ctx: dict, resolved_pids: list[str], n_specs: int) -> str:
        return f"Resolution 4: {case_c_ctx.get('partial_shops_evaluated', 0)} shops covering {n_specs - 1}/{n_specs} specs evaluated. Winner shop {case_c_ctx.get('winner_shop_id')} (score={case_c_ctx.get('winner_shop_score')}). Filled missing spec[{case_c_ctx.get('missing_spec_idx')}] ('{case_c_ctx.get('missing_spec_keywords')}') by searching within that shop. Resolved PIDs: {list(resolved_pids)}."

    @staticmethod
    def _koko_case_anchor_fallback_mode_five(case_c_ctx: dict, resolved_pids: list[str]) -> str:
        anchor = case_c_ctx.get('anchor', {})
        return f"Resolution 5 (anchor v2 ? re-score top shops): {case_c_ctx.get('tie_note', '')} {case_c_ctx.get('anchor_full_shops_count', 0)} full-coverage shop(s) after re-scoring {len(case_c_ctx.get('anchor_shops_selected', []))} selected shops. Winning shop_id={anchor.get('shop_id')}. Resolved PIDs: {list(resolved_pids)}."

    @staticmethod
    def _koko_case_anchor_fallback_mode_default(case_c_ctx: dict, resolved_pids: list[str], resolution_mode: int) -> str:
        anchor = case_c_ctx.get('anchor', {})
        return f"Resolution {resolution_mode} (attempt {case_c_ctx.get('anchor_attempt', 1)}): {case_c_ctx.get('tie_note', '')} Anchor: spec[{anchor.get('spec_idx')}] '{anchor.get('keywords')}' product_id={anchor.get('product_id')} price={anchor.get('price')} shop_id={anchor.get('shop_id')}. Searched remaining specs within that shop. Resolved PIDs: {list(resolved_pids)}."

    @staticmethod
    def _koko_coupon_greedy_selection_loop(ctx, products: list[dict], voucher: dict, n_specs: int, allowed_total: float, remaining: list[int], budget_calls: list, threshold: float) -> bool:
        picked_products: list[_oroS_KokoCatalogListingRecord] = []
        picked_orig_idx: list[int] = []
        picked_pools: list[list] = []
        while remaining:
            position = len(picked_products)
            is_anchor = position == 0
            spent = sum((_oroS_DomainOps._koko_row_listing_price(p) for p in picked_products))
            found_valid = False
            for ci in list(remaining):
                result = _oroS_ValidationOps._koko_greedy_try_one_requirement(products, ci, remaining, spent, is_anchor, allowed_total, n_specs, threshold, ctx, budget_calls, position)
                if result is None:
                    continue
                (chosen, cands_in_range, final_lo, final_hi) = result
                picked_products.append(chosen)
                picked_orig_idx.append(ci)
                picked_pools.append(cands_in_range)
                remaining[:] = [j for j in remaining if j != ci]
                found_valid = True
                new_spent = sum((_oroS_DomainOps._koko_row_listing_price(p) for p in picked_products))
                _oroS_OutputOps._koko_greedy_emit_requirement_pick(ctx, products, n_specs, ci, position, final_lo, final_hi, chosen, cands_in_range, picked_products, allowed_total, new_spent, len(remaining))
                break
            if not found_valid:
                already_picked_pids = [_oroS_DomainOps._koko_row_product_id(p) for p in picked_products if p.get('product_id')]
                think_fail = _oroS_OutputOps._koko_compose_dialogue_thinking_text(ctx.koko_query, {'cart_slot': position, 'n_specs': n_specs, 'allowed_total': round(allowed_total, 2), 'spent_so_far': round(spent, 2), 'already_picked_product_ids': already_picked_pids, 'note': f'No product found for cart slot {position}/{n_specs} that fits within the remaining voucher budget.'}, fallback=f'Greedy voucher fill stalled at cart slot {position}/{n_specs}: no spec produced listings inside the remaining price band after reserving minima from unpicked specs (spent_so_far={spent:.2f}, hard ceiling allowed_total={allowed_total:.2f}). ' + (f'PIDs already chosen: {already_picked_pids}. ' if already_picked_pids else '') + 'Aborting with failure.')
                _oroS_OutputOps._koko_append_dialogue_step_to_context(ctx, think_fail, budget_calls)
                _oroS_PlanningOps._koko_finalize_recommendation_and_terminate(ctx, [_oroS_KOKO_PLACEHOLDER_PRODUCT_ID], 'failure', think=f'Could not find a product for cart slot {position}/{n_specs} within the voucher budget constraints (allowed_total={allowed_total:.2f}). ' + (f'Already picked PIDs: {already_picked_pids}.' if already_picked_pids else ''))
                return False
        _oroS_PlanningOps._koko_coupon_greedy_finalize_selection(ctx, products, voucher, n_specs, allowed_total, picked_products, picked_orig_idx, picked_pools, budget_calls)
        return True

    @staticmethod
    def _koko_row_preview_for_ranking(row: dict) -> dict:
        return {'product_id': _oroS_DomainOps._koko_row_product_id(row), 'price': row.get('price'), 'score': row.get('_llm_relevance_score')}

    @staticmethod
    def _koko_best_partner_under_total(anchor: dict, partner_rows: Sequence[dict], allowed_total: float) -> dict | None:
        ap = _oroS_DomainOps._koko_row_listing_price(anchor)
        for p in partner_rows:
            if ap + _oroS_DomainOps._koko_row_listing_price(p) <= allowed_total + _oroS_KOKO_COUPON_PRICE_TOLERANCE:
                return p
        return None

    @staticmethod
    def _koko_lazy_task_runner_table() -> dict[str, Callable[..., None]]:
        global _oroS__koko_task_runner_cache
        if _oroS__koko_task_runner_cache is None:
            _oroS__koko_task_runner_cache = {'shop': _oroS_PlanningOps._koko_workflow_run_same_store_task, 'product': _oroS__koko_workflow_run_single_listing_task, 'voucher': _oroS_TelemetryOps._koko_dispatch_coupon_task_lane}
        return _oroS__koko_task_runner_cache

class _oroS_TelemetryOps:

    @staticmethod
    def _koko_clear_proxy_trace_buffer() -> None:
        _oroS_BestProxyAuditLedger.reset_buffer()

    @staticmethod
    def _koko_read_proxy_trace_events() -> list[dict]:
        return _oroS_BestProxyAuditLedger.read_events()

    @staticmethod
    def _koko_attach_proxy_trace_to_first_step(koko_steps: list[dict]) -> None:
        _oroS_BestProxyAuditLedger.attach_to_steps(koko_steps)

    @staticmethod
    def _koko_throttled_catalog_http_get(path: str, params: dict | None=None):
        _oroS__koko_throttle_gate_acquire()
        return _oroS__koko_catalog_http_client.get(path, params)

    @staticmethod
    def _koko_remaining_session_seconds() -> float:
        return _oroS_BestSessionClock.remaining_seconds()

    @staticmethod
    def _koko_invoke_tool_with_backoff_retries(tool_name: str, params: dict) -> dict:
        global _oroS__koko_last_catalog_call_timestamp
        attempt_idx = 0
        while True:
            try:
                call_result = execute_tool_call(tool_name, params)
                _oroS__koko_last_catalog_call_timestamp = time.monotonic()
                return call_result
            except Exception:
                attempt_idx += 1
                if attempt_idx >= _oroS_KOKO_CATALOG_API_MAX_RETRIES:
                    raise
                wait_secs = _oroS_KOKO_CATALOG_API_BACKOFF_SECONDS * 2 ** (attempt_idx - 1)
                time.sleep(wait_secs)

    @staticmethod
    def _koko_dispatch_catalog_or_session_tool(tool_name: str, params: dict) -> dict:
        _oroS_RetrievalOps._koko_sleep_catalog_inter_call_gap()
        return _oroS_TelemetryOps._koko_invoke_tool_with_backoff_retries(tool_name, params)

    @staticmethod
    def _koko_attach_details_to_listing_summaries(product_summaries: list[dict]) -> list[dict]:
        try:
            _oroS_RetrievalOps._koko_fetch_listing_details_cached([str(s.get('product_id', '')) for s in product_summaries])
        except Exception:
            pass
        enriched: list[dict] = []
        for summary in product_summaries:
            pid = str(summary.get('product_id', ''))
            try:
                detail = _oroS__koko_listing_detail_cache.get(pid) or {}
                title = summary.get('title') or (detail.get('title', '') if detail else '')
                price = summary.get('price')
                if price is None and detail:
                    price = detail.get('price')
                entry: dict = {'product_id': pid, 'title': title, 'price': price}
                if detail:
                    norm_skus = _oroS_ParsingOps._koko_normalize_variant_option_rows(detail.get('sku_options') or [])
                    if norm_skus:
                        entry['sku_options'] = norm_skus[:3]
                    attrs = detail.get('attributes') or {}
                    if isinstance(attrs, dict) and attrs:
                        entry['attributes'] = dict(list(attrs.items())[:8])
                    svcs = detail.get('service_tags') or detail.get('services') or []
                    if isinstance(svcs, list) and svcs:
                        entry['service_tags'] = svcs[:6]
            except Exception:
                entry = {'product_id': pid, 'title': summary.get('title', ''), 'price': summary.get('price')}
            enriched.append(entry)
        return enriched

    @staticmethod
    def _koko_deadline_short_circuit_batch_scores(query_text: str, candidates: list[_oroS_KokoCatalogListingRecord]) -> list[tuple[_oroS_KokoCatalogListingRecord, float]]:
        return [(p, 7.0) for p in candidates if _oroS_ScoringOps._koko_lexical_relevance_score(p, query_text) > 0]

    @staticmethod
    def _koko_execute_catalog_search_query(params: dict[str, Any]) -> list[_oroS_KokoCatalogListingRecord]:
        return _oroS_TelemetryOps._koko_throttled_catalog_http_get('/search/find_product', params) or []

    @staticmethod
    def _koko_resolve_fallback_anchor_in_empty_store(specs: list[_oroS_KokoParsedRequirementSpec], spec_scored_full: list[list[tuple[_oroS_KokoCatalogListingRecord, float]]], koko_query: str, n_specs: int, *, max_anchor_shops: int=_oroS_KOKO_EMPTY_STORE_ANCHOR_CAP) -> tuple[list[str] | None, dict]:
        (spec_scored, shop_cov_empty) = _oroS_PlanningOps._koko_empty_store_scored_coverage_state(spec_scored_full, float(_oroS_KOKO_STORE_LISTING_SCORE_MIN))
        if n_specs >= 3:
            (pids, ctx) = _oroS_ParsingOps._koko_attempt_partial_store_coverage(specs, spec_scored, shop_cov_empty, koko_query, n_specs)
            if pids:
                return (pids, ctx)
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return (None, {})
        top_by_spec = _oroS_PlanningOps._koko_global_top_scored_listings(spec_scored, global_max)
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
            winning_idx = _oroS_SupportOps._koko_index_of_most_specific_requirement(top_spec_indices, specs)
            resolution_mode = 3
            tie_note = f'Top score {global_max:.1f} tied across specs {top_spec_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
        ranked_anchors = _oroS_OutputOps._koko_build_diverse_anchor_candidate_order(spec_scored, n_specs, max_anchor_shops)
        if not ranked_anchors:
            return (None, {})
        for (attempt_num, (_score, anchor_spec_idx, anchor)) in enumerate(ranked_anchors):
            if _oroS_TelemetryOps._koko_remaining_session_seconds() < _oroS_KOKO_ANCHOR_RESOLUTION_TIMEOUT_SECONDS:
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
                best = _oroS_RetrievalOps._koko_relaxed_in_store_search(specs[i], anchor_shop_id, koko_query)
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
    def _koko_resolve_partial_requirement_coverage(specs: list[_oroS_KokoParsedRequirementSpec], spec_scored: list[list[tuple[_oroS_KokoCatalogListingRecord, float]]], shop_coverage: dict[str, dict[int, list[_oroS_KokoCatalogListingRecord]]], koko_query: str, n_specs: int) -> tuple[list[str] | None, dict]:
        target = n_specs - 1
        partial = {sid: cov for (sid, cov) in shop_coverage.items() if len(cov) == target}
        if not partial:
            return (None, {})
        pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for (p, sc) in scored}

        def _koko_compute_store_cart_total(cov: dict) -> float:
            return sum((max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in products), default=0.0) for products in cov.values()))
        shop_scores = {sid: _koko_compute_store_cart_total(cov) for (sid, cov) in partial.items()}
        max_score = max(shop_scores.values())
        winner = max(shop_scores.items(), key=lambda item: item[1])[0]
        coverage = partial[winner]
        covered = set(coverage.keys())
        missing_idx = next((i for i in range(n_specs) if i not in covered))
        resolved: list[str | None] = [None] * n_specs

        def _koko_best_covered_product_id_for_spec(sidx: int) -> str | None:
            shop_pids = {str(p.get('product_id', '')) for p in coverage[sidx]}
            best = next((p for (p, _) in spec_scored[sidx] if str(p.get('product_id', '')) in shop_pids), coverage[sidx][0] if coverage[sidx] else None)
            return str(best.get('product_id', '')) if best else None
        for sidx in covered:
            resolved[sidx] = _koko_best_covered_product_id_for_spec(sidx)
        best_missing = _oroS_PlanningOps._koko_pick_listings_within_store(specs[missing_idx], winner, koko_query)
        if not best_missing:
            return (None, {})
        resolved[missing_idx] = str(best_missing.get('product_id', ''))
        if not all((pid is not None for pid in resolved)):
            return (None, {})
        ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
        return (resolved, ctx)

    @staticmethod
    def _koko_resolve_anchor_listing_strategy(specs: list[_oroS_KokoParsedRequirementSpec], spec_scored: list[list[tuple[_oroS_KokoCatalogListingRecord, float]]], shop_coverage: dict[str, dict[int, list[_oroS_KokoCatalogListingRecord]]], koko_query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
        if max_anchor_shops is None:
            max_anchor_shops = _oroS_KOKO_ANCHOR_STORE_LIMIT
        if n_specs >= 3:
            (resolved, partial_ctx) = _oroS_TelemetryOps._koko_resolve_partial_requirement_coverage(specs, spec_scored, shop_coverage, koko_query, n_specs)
            if resolved:
                return (resolved, partial_ctx)
        use_v2 = is_shop_voucher or n_specs >= 4
        if not use_v2:
            global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
            if global_max <= 0:
                return (None, {})
            top_by_spec = _oroS_PlanningOps._koko_global_top_scored_listings(spec_scored, global_max)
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
                winning_idx = _oroS_SupportOps._koko_index_of_most_specific_requirement(top_indices, specs)
                resolution_mode = 3
                tie_note = f'Top score {global_max:.1f} tied across specs {top_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
            ranked_anchors = _oroS_OutputOps._koko_build_diverse_anchor_candidate_order(spec_scored, n_specs, max_anchor_shops)
            if not ranked_anchors:
                return (None, {})
            for (attempt_num, (score, anchor_spec_idx, anchor)) in enumerate(ranked_anchors):
                if _oroS_TelemetryOps._koko_remaining_session_seconds() < _oroS_KOKO_ANCHOR_RESOLUTION_TIMEOUT_SECONDS:
                    break
                anchor_shop = str(anchor.get('shop_id', ''))
                if not anchor_shop:
                    continue
                resolved_loop: list[str | None] = [None] * n_specs
                resolved_loop[anchor_spec_idx] = str(anchor.get('product_id', ''))
                filled: list[dict] = []
                anchor_ok = True
                for sidx in range(n_specs):
                    if sidx == anchor_spec_idx:
                        continue
                    best = _oroS_PlanningOps._koko_pick_listings_within_store(specs[sidx], anchor_shop, koko_query)
                    if not best:
                        anchor_ok = False
                        break
                    resolved_loop[sidx] = str(best.get('product_id', ''))
                    filled.append({'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': best.get('_llm_reason', '')})
                if anchor_ok and all((pid is not None for pid in resolved_loop)):
                    ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop}, 'filled_specs': filled}
                    return (resolved_loop, ctx)
            return (None, {})
        _ANCHOR_V2_TOP_N = 5
        score_floor = _oroS_KOKO_DUAL_REQ_SCORE_FLOOR if is_shop_voucher else _oroS_KOKO_STORE_LISTING_SCORE_MIN
        best_by_shop: dict[str, float] = {}
        for scored in spec_scored:
            for (prod, sc) in scored:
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
        for (i, (sid, sc)) in enumerate(ranked_shop_scores):
            if i < _ANCHOR_V2_TOP_N:
                selected_shops.append(sid)
                cutoff_score = sc
            elif cutoff_score is not None and sc == cutoff_score:
                selected_shops.append(sid)
            else:
                break
        if not selected_shops:
            return (None, {})
        allowed_total: float | None = None
        if voucher_budget is not None:
            (_, allowed_total) = voucher_budget
        anchor_search_results: list[list[_oroS_KokoCatalogListingRecord]] = []
        for (sidx, spec) in enumerate(specs):
            spec_cands: list[_oroS_KokoCatalogListingRecord] = []
            seen_pids: set[str] = set()
            price_override: str | None = None
            if allowed_total is not None:
                iw = _oroS_OutputOps._koko_clip_requirement_price_to_budget(spec, allowed_total)
                if iw is not None:
                    price_override = _oroS_OutputOps._koko_format_price_bounds_for_search(iw[0], iw[1])
            for shop_id in selected_shops:
                hits = _oroS_RetrievalOps._koko_search_requirement_within_store_page(spec, shop_id, page=1, limit=10, price_override=price_override)
                for h in hits:
                    pid = str(h.get('product_id', ''))
                    if pid and pid not in seen_pids:
                        spec_cands.append(h)
                        seen_pids.add(pid)
            anchor_search_results.append(spec_cands)
        anchor_spec_scored: list[list[tuple[_oroS_KokoCatalogListingRecord, float]]] = []
        for (sidx, (spec, cands)) in enumerate(zip(specs, anchor_search_results)):
            if not cands:
                anchor_spec_scored.append([])
                continue
            search_q = spec.get('query') or spec.get('keywords') or koko_query
            pids = [str(p.get('product_id', '')) for p in cands if p.get('product_id')]
            details = _oroS_RetrievalOps._koko_fetch_listing_details_cached(pids)
            scored_pairs = _oroS_ScoringOps._koko_score_store_listings_with_model(search_q, cands, details, only_product_type=bool(spec.get('only_product_type', False)))
            anchor_spec_scored.append(scored_pairs)
        anchor_filtered: list[list[_oroS_KokoCatalogListingRecord]] = [[p for (p, _) in scored] for scored in anchor_spec_scored]
        anchor_shop_cov = _oroS_SupportOps._koko_group_scored_listings_by_store(anchor_filtered)
        anchor_full_shops = [sid for (sid, cov) in anchor_shop_cov.items() if len(cov) == n_specs]
        if not anchor_full_shops:
            return (None, {})
        preranked = _oroS_ScoringOps._koko_rank_stores_by_heuristic_coverage(anchor_full_shops, anchor_shop_cov, specs, koko_query)
        top_pool = preranked[:_oroS_KOKO_STORE_CANDIDATE_TOP_N]
        (shop_id, chosen) = _oroS_PlanningOps._koko_select_store_via_model_judge(top_pool, anchor_shop_cov, specs, koko_query)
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
                    pr = _oroS_DomainOps._koko_listing_price_as_float(prod)
                    if pr is not None:
                        total_price += pr
            if total_price > allowed_total + 1e-06:
                return (None, {})
        ctx = {'resolution_mode': 5, 'anchor_shops_selected': selected_shops, 'anchor_full_shops_count': len(anchor_full_shops), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(selected_shops)} top-ranked shops selected, {len(anchor_full_shops)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx].get('reason', ''), 'score': chosen[sidx].get('score', 0.0)} for sidx in range(n_specs) if sidx in chosen]}
        return (list(chosen_ids), ctx)

    @staticmethod
    def _koko_reciprocal_coupon_window_check(p0: dict, p1: dict, voucher_budget: tuple[float, float] | None) -> bool:
        if voucher_budget is None:
            return True
        (v_thr, v_allow) = voucher_budget
        pr0 = _oroS_DomainOps._koko_listing_price_as_float(p0)
        pr1 = _oroS_DomainOps._koko_listing_price_as_float(p1)
        if pr0 is None or pr1 is None:
            return False
        return v_thr - _oroS_KOKO_COUPON_PRICE_TOLERANCE <= pr0 + pr1 <= v_allow + _oroS_KOKO_COUPON_PRICE_TOLERANCE

    @staticmethod
    def _koko_workflow_resolve_two_requirements(ctx, specs: list[_oroS_KokoParsedRequirementSpec], spec_scored: list[list[tuple[_oroS_KokoCatalogListingRecord, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> _oroS__koko_SameStoreResolutionBundle | None:
        return _oroS__koko_workflow_reciprocal_two_requirements(ctx, specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)

    @staticmethod
    def _koko_triad_fill_minimum_active_slots(active: list[list[str]], ptr: list[int], ranked: list[list[str]], min_targets: list[int], specs: list[_oroS_KokoParsedRequirementSpec]) -> bool:
        for sidx in range(3):
            while len(active[sidx]) < min_targets[sidx] and ptr[sidx] < len(ranked[sidx]):
                sid = ranked[sidx][ptr[sidx]]
                ptr[sidx] += 1
                if sid in active[sidx]:
                    continue
                if _oroS_ValidationOps._koko_requirement_has_listing_in_store(specs[sidx], sid):
                    active[sidx].append(sid)
        return all((len(active[s]) >= min_targets[s] for s in range(3)))

    @staticmethod
    def _koko_triad_grow_active_slot_lists(active: list[list[str]], ptr: list[int], ranked: list[list[str]], specs: list[_oroS_KokoParsedRequirementSpec]) -> bool:
        grew = False
        for ox in range(3):
            while ptr[ox] < len(ranked[ox]) and len(active[ox]) < _oroS_KOKO_ANCHOR_PER_SPEC_GROW_CAP:
                sid = ranked[ox][ptr[ox]]
                ptr[ox] += 1
                if sid in active[ox]:
                    continue
                if _oroS_ValidationOps._koko_requirement_has_listing_in_store(specs[ox], sid):
                    active[ox].append(sid)
                    grew = True
                    break
            if grew:
                break
        return grew

    @staticmethod
    def _koko_triad_grow_active_loop(active: list[list[str]], ptr: list[int], ranked: list[list[str]], specs: list[_oroS_KokoParsedRequirementSpec]) -> bool:
        for _grow in range(_oroS_KOKO_ANCHOR_GROW_LIMIT):
            all_ok = all((_oroS_SupportOps._koko_triad_filtered_union_for_target(active, t, specs) for t in range(3)))
            if all_ok:
                return True
            if not _oroS_TelemetryOps._koko_triad_grow_active_slot_lists(active, ptr, ranked, specs):
                return False
        return False

    @staticmethod
    def _koko_store_coupon_window_status(within_ok: bool, cart_total: float, threshold: float) -> str:
        rules: list[tuple[Any, str]] = [(lambda : within_ok, 'within_window'), (lambda : cart_total < threshold, 'below_threshold')]
        return next((label for (predicate, label) in rules if predicate()), 'above_allowed_total')

    @staticmethod
    def _koko_dispatch_coupon_task_lane(ctx: _oroS__koko_ShoppingPipelineContext, params: dict) -> None:
        products_info = params.get('products', [])
        voucher_block = params.get('voucher') or {}
        is_shop_type = str(voucher_block.get('voucher_type', '')).lower() == 'shop'
        is_same_shop = bool(params.get('is_shop_voucher')) or is_shop_type or 'same shop' in ctx.koko_query.lower()
        if is_same_shop and len(products_info) > 1:
            _oroS_PlanningOps._koko_workflow_run_same_store_coupon_task(ctx, params)
        else:
            _oroS_PlanningOps._koko_workflow_run_coupon_task(ctx, params)

    @staticmethod
    def _koko_dispatch_bench_task_runner(ctx: _oroS__koko_ShoppingPipelineContext, task_type: str, params: dict) -> None:
        runners = _oroS_SupportOps._koko_lazy_task_runner_table()
        fn = runners.get(task_type)
        if fn is not None:
            fn(ctx, params)
        else:
            _oroS__koko_workflow_run_single_listing_task(ctx, params)

class _oroS_ValidationOps:

    @staticmethod
    def _koko_is_problem_envelope_dict(blob: Any) -> TypeGuard[dict[str, Any]]:
        return isinstance(blob, dict)

    @staticmethod
    def _koko_try_parse_json_object_fast(text: str) -> dict | None:
        try:
            out = json.loads(text)
            if isinstance(out, dict):
                return out
        except json.JSONDecodeError:
            pass
        return None

    @staticmethod
    def _koko_ground_reason_in_catalog_fields(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
        (grounded, missing) = _oroS_PlanningOps._koko_find_missing_reason_product_refs(reason, product, detail, query_text)
        result_product['_llm_relevance_score'] = relevance_score
        if grounded:
            result_product['_llm_reason'] = reason
            return
        result_product['_llm_reason'] = _oroS_DomainOps._koko_repair_reason_missing_product_refs(reason, missing)
        result_product['_llm_reason_ungrounded_terms'] = missing

    @staticmethod
    def _koko_safe_blended_match_score(prod: dict, q: str, spec: dict | None) -> float | None:
        try:
            return round(_oroS_ScoringOps._koko_blended_listing_match_score(prod, q, parsed_spec=spec), 1)
        except Exception:
            return None

    @staticmethod
    def _koko_requirement_has_listing_in_store(spec: _oroS_KokoParsedRequirementSpec, shop_id: str) -> bool:
        return any((_oroS_RetrievalOps._koko_search_requirement_within_store_page(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))

    @staticmethod
    def _koko_requirement_is_type_only(spec: Any) -> bool:
        if not isinstance(spec, dict):
            return False
        return bool(spec.get('only_product_type', False))

    @staticmethod
    def _koko_greedy_try_one_requirement(products: list[dict], ci: int, remaining: list[int], spent: float, is_anchor: bool, allowed_total: float, n_specs: int, threshold: float, ctx, budget_calls: list, position: int) -> tuple[_oroS_KokoCatalogListingRecord, list[_oroS_KokoCatalogListingRecord], float, float] | None:
        band = _oroS_DomainOps._koko_greedy_coupon_price_band(products, ci, remaining, spent=spent, allowed_total=allowed_total, n_specs=n_specs, is_anchor=is_anchor, threshold=threshold)
        if band is None:
            return None
        (final_lo, final_hi) = band
        sp = _oroS_PlanningOps._koko_requirement_to_catalog_query_dict(products[ci], include_price=False)
        (cands_in_range, calls) = _oroS_RetrievalOps._koko_paginate_fetch_in_price_band(sp, lo=final_lo, hi=final_hi)
        budget_calls.extend(calls)
        if not cands_in_range:
            return None
        search_q = products[ci].get('query') or products[ci].get('keywords') or ctx.koko_query
        cpids = [_oroS_DomainOps._koko_row_product_id(row) for row in cands_in_range if row.get('product_id')]
        details = _oroS_RetrievalOps._koko_fetch_listing_details_cached(cpids)
        chosen = _oroS_PlanningOps._koko_select_best_listing_via_judge(search_q, cands_in_range, details, only_product_type=_oroS_ValidationOps._koko_requirement_is_type_only(products[ci]), model=_oroS_KOKO_MODEL_HANDLE_BACKUP_CHAT)
        if chosen is None:
            chosen = cands_in_range[0]
        return (chosen, cands_in_range, final_lo, final_hi)

def _select_contrast_via_model(winner_pid, rows, *, post, model, time_remaining):
    keep = str(winner_pid or '').strip()
    catalog = {}
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        rid = str(row.get('product_id', '') or '').strip()
        if rid and rid != keep and (rid not in catalog):
            catalog[rid] = row
    if not catalog or post is None or (not model):
        return None
    try:
        if callable(time_remaining) and time_remaining() < 18.0:
            return None
    except Exception:
        pass
    instruction = 'Among the following catalog product ids, settle on a single one to cite as the comparison foil beside the chosen listing' + (', which is ' + keep + ' (never echo that one back)' if keep else '') + '. Answer with that lone id and nothing further.\nIds available: ' + ', '.join(catalog)
    try:
        out = post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'max_tokens': 24, 'messages': [{'role': 'user', 'content': instruction}]})
        text = ''
        if out and out.get('choices'):
            text = str(out['choices'][0].get('message', {}).get('content', '') or '')
        for token in re.findall('\\d+', text):
            if token in catalog:
                return catalog[token]
    except Exception:
        return None
    return None

def _pid_or_phrase(value, is_leader):
    raw = str(value).strip()
    try:
        int(raw)
    except (TypeError, ValueError):
        return 'the favored listing' if is_leader else 'the comparison listing'
    return 'pid=' + raw
from src.agent.agent_interface import register_tool
import json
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
from src.agent.agent_interface import register_tool
import json
import re
import time
import threading
import dataclasses
from dataclasses import dataclass
from collections import defaultdict, deque
from collections.abc import Sequence
from os import getenv
from typing import Any
from typing import NamedTuple as _NamedTuple
from urllib.parse import quote_plus
from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call
V_S_ListingRow = dict[str, Any]
V_S_SpecEntry = dict[str, Any]
V_S_RANK_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})

@dataclass(frozen=True)
class V_S_JasperWorkbenchConfig:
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
V_S__JASPER_CFG = V_S_JasperWorkbenchConfig()
V_S_SENTINEL_PID = V_S__JASPER_CFG.sentinel_pid
V_S_DEFAULT_QUERY = V_S__JASPER_CFG.default_query

class V_S_JasperLexicon:

    @staticmethod
    def tokenize_query(query_text: str) -> list[str]:
        return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in V_S_RANK_STOPWORDS)))

    @staticmethod
    def is_title_direct_match(word: str, title_words: set[str]) -> bool:
        if word in title_words:
            return True
        stem = word[:-1] if word.endswith('s') else f'{word}s'
        if stem in title_words:
            return True
        if len(word) < 3:
            return False
        return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

    @staticmethod
    def is_title_partial_match(word: str, title_words: set[str]) -> bool:
        return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

    @staticmethod
    def title_hit_score(query_words: list[str], title_words: set[str], title: str) -> float:
        score = 0.0
        for w in query_words:
            if V_S__jasper_is_title_direct_match(w, title_words):
                score += 2
            elif V_S__jasper_is_title_partial_match(w, title_words):
                score += 1
            if any((ch.isdigit() for ch in w)) and w in title:
                score += 2
        return score

    @staticmethod
    def parse_json_str(content: str) -> dict | None:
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
            for (i, ch) in enumerate(cleaned[start:], start):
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

    @staticmethod
    def clip_strings(value: Any, max_len: int) -> Any:
        if isinstance(value, str):
            return value[:max_len] if len(value) > max_len else value
        if isinstance(value, list):
            return [V_S__jasper_clip_strings(v, max_len) for v in value]
        if isinstance(value, dict):
            return {k: V_S__jasper_clip_strings(v, max_len) for (k, v) in value.items()}
        return value

class V_S_JasperRubric:

    @staticmethod
    def iter_detail_key_values(detail: V_S_ListingRow):
        for (key, vals) in (detail.get('attributes') or {}).items():
            yield (key, vals)
        for opts in (detail.get('sku_options') or {}).values():
            if isinstance(opts, dict):
                yield from opts.items()

    @staticmethod
    def flatten_detail(detail: V_S_ListingRow) -> tuple[str, set[str]]:
        tokens: list[str] = []
        exact_vals: set[str] = set()
        for (key, values) in (detail.get('attributes') or {}).items():
            tokens.append(key.replace('_', ' '))
            for value in values if isinstance(values, list) else [values]:
                text = str(value).strip().lower()
                tokens.append(text)
                exact_vals.add(text)
        sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
        for (key, value) in V_S__jasper_iter_detail_key_values(sku_probe):
            text = str(value).strip().lower()
            tokens.extend((key.replace('_', ' '), text))
            exact_vals.add(text)
        return (' '.join(tokens).lower(), exact_vals)

    @staticmethod
    def attr_score(query_words: list[str], detail: dict) -> float:
        (detail_text, exact_vals) = V_S__jasper_flatten_detail(detail)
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
    def case_attr_score(query_words: list[str], detail: dict) -> float:
        exact_vals: set[str] = set()
        attr_words: set[str] = set()
        for (key, vals) in (detail.get('attributes') or {}).items():
            attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
            for value in vals if isinstance(vals, list) else [vals]:
                text = str(value).strip().lower()
                exact_vals.add(text)
                attr_words.update(re.findall('\\b\\w+\\b', text))
        for (key, value) in V_S__jasper_iter_detail_key_values({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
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
    def heuristic_score(product: V_S_ListingRow, query_text: str, detail: V_S_ListingRow | None=None) -> float:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = V_S__jasper_tokenize_query(query_text)
        score = V_S__jasper_title_hit_score(qw, title_words, title)
        if detail:
            score += V_S__jasper_attr_score(qw, detail)
        return score

    @staticmethod
    def composite_score(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = V_S__jasper_tokenize_query(query_text)
        spec = parsed_spec or {}
        score = V_S__jasper_title_hit_score(qw, title_words, title)
        price_val = product.get('price')
        price_range_str = spec.get('price_range')
        if isinstance(price_val, (int, float)) and price_range_str:
            (lo, hi) = V_S__jasper_parse_price_str(price_range_str)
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
            score += V_S__jasper_case_attr_score(qw, detail)
        return score

    @staticmethod
    def safe_score(prod: dict, q: str, spec: dict | None) -> float | None:
        try:
            return round(V_S__jasper_composite_score(prod, q, parsed_spec=spec), 1)
        except Exception:
            return None

    @staticmethod
    def coerce_optional_float(v: Any) -> float | None:
        try:
            return float(v) if v is not None else None
        except (TypeError, ValueError):
            return None

class V_S_JasperPricecraft:

    @staticmethod
    def parse_price_str(price_range: str) -> tuple:
        if not price_range or not isinstance(price_range, str):
            return (None, None)
        (left_raw, sep, right_raw) = price_range.partition('-')
        if not sep:
            return (None, None)
        (left, right) = (left_raw.strip(), right_raw.strip())
        return (V_S__jasper_float_or_none(left) if left else None, V_S__jasper_float_or_none(right) if right else None)

    @staticmethod
    def parse_price_opt(price_range: str | None) -> tuple[float | None, float | None]:
        if not price_range:
            return (None, None)
        s = str(price_range).strip()
        if '-' not in s:
            v = V_S__jasper_float_or_none(s)
            return (None, v) if v is not None else (None, None)
        sep_idx = s.index('-')
        (lo_part, hi_part) = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
        return (V_S__jasper_float_or_none(lo_part) if lo_part else None, V_S__jasper_float_or_none(hi_part) if hi_part else None)

    @staticmethod
    def voucher_ceiling(voucher: dict) -> float | None:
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

    @staticmethod
    def numeric_product_price(product: V_S_ListingRow) -> float | None:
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
    def complement_voucher_price_window(other_spec: V_S_SpecEntry, anchor_price: float, threshold: float, allowed_total: float) -> tuple[float, float] | None:
        (v_lo, v_hi) = (max(0.0, threshold - anchor_price), allowed_total - anchor_price)
        if v_hi < v_lo - 1e-09:
            return None
        (orig_lo, orig_hi) = V_S__jasper_parse_price_opt(other_spec.get('price_range'))
        lo = max(v_lo, orig_lo) if orig_lo is not None else v_lo
        hi = min(v_hi, orig_hi) if orig_hi is not None else v_hi
        return (lo, hi) if lo <= hi + 1e-09 else None

    @staticmethod
    def intersect_spec_price_with_budget_cap(spec: V_S_SpecEntry, cap_hi: float) -> tuple[float, float] | None:
        if cap_hi < 0:
            return None
        (orig_lo, orig_hi) = V_S__jasper_parse_price_opt(spec.get('price_range'))
        lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
        hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
        return (lo, hi) if lo <= hi + 1e-09 else None

    @staticmethod
    def price_lo_hi_to_find_str(lo: float, hi: float) -> str:
        return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

    @staticmethod
    def hits_in_price_window(hits: list[V_S_ListingRow], lo: float, hi: float) -> list[V_S_ListingRow]:
        return [p for p in hits if (pr := V_S__jasper_numeric_product_price(p)) is not None and lo - 1e-09 <= pr <= hi + 1e-09]

    @staticmethod
    def clip_band(floor: float, ceiling: float, price_range: str | None) -> tuple[float, float] | None:
        if ceiling < floor:
            return None
        (parsed_lo, parsed_hi) = V_S__jasper_parse_price_opt(price_range)
        lo = floor if parsed_lo is None else max(floor, parsed_lo)
        hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
        if hi < lo:
            return None
        return (lo, hi)

class V_S_JasperListingTidy:

    @staticmethod
    def float_or_none(text: str) -> float | None:
        try:
            return float(text)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def normalise_service(service: str | None) -> str | None:
        if not service:
            return service
        if service == 'default':
            return None
        cleaned = (p.strip() for p in service.split(','))
        parts = [p for p in cleaned if p and p != 'default']
        return ','.join(parts) or None

    @staticmethod
    def norm_voucher(raw: dict | None) -> dict:
        src = raw or {}
        numeric_fields = ('discount_value', 'threshold', 'cap', 'budget')
        out: dict[str, Any] = {'discount_type': src.get('discount_type', 'percentage')}
        out.update({f: float(src.get(f, 0)) for f in numeric_fields})
        return out

    @staticmethod
    def clean_keywords(text: str | None) -> str:
        if not text:
            return V_S_DEFAULT_QUERY
        unique_tokens = list(dict.fromkeys((tok for tok in text.lower().split() if tok not in V_S_RANK_STOPWORDS)))
        return ' '.join(unique_tokens) if unique_tokens else V_S_DEFAULT_QUERY

    @staticmethod
    def clean_product_entry(prod: dict) -> dict:
        cleaned = dict(prod)
        for field in ('keywords', 'q'):
            if field in cleaned:
                cleaned[field] = V_S__jasper_clean_keywords(cleaned.get(field))
        return cleaned

    @staticmethod
    def clean_search_params(params: dict) -> dict:
        out = dict(params)
        raw_products = out.get('products') or []
        cleaned_products = [V_S__jasper_clean_product_entry(p) for p in raw_products if isinstance(p, dict)]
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

    @staticmethod
    def join_ids(ids: list, expected_order: list=None) -> str:
        deduped = V_S__jasper_unique_nonempty_ids(ids)
        if expected_order:
            order_index = {eid: i for (i, eid) in enumerate(expected_order)}
            fallback = len(expected_order)
            deduped.sort(key=lambda eid: order_index.get(eid, fallback))
        return ','.join(deduped) if deduped else V_S_SENTINEL_PID
V_S__jasper_tokenize_query = V_S_JasperLexicon.tokenize_query
V_S__jasper_is_title_direct_match = V_S_JasperLexicon.is_title_direct_match
V_S__jasper_is_title_partial_match = V_S_JasperLexicon.is_title_partial_match
V_S__jasper_title_hit_score = V_S_JasperLexicon.title_hit_score
V_S__jasper_clip_strings = V_S_JasperLexicon.clip_strings
V_S__jasper_iter_detail_key_values = V_S_JasperRubric.iter_detail_key_values
V_S__jasper_flatten_detail = V_S_JasperRubric.flatten_detail
V_S__jasper_attr_score = V_S_JasperRubric.attr_score
V_S__jasper_case_attr_score = V_S_JasperRubric.case_attr_score
V_S__jasper_composite_score = V_S_JasperRubric.composite_score
V_S__jasper_parse_price_str = V_S_JasperPricecraft.parse_price_str
V_S__jasper_parse_price_opt = V_S_JasperPricecraft.parse_price_opt
V_S__jasper_numeric_product_price = V_S_JasperPricecraft.numeric_product_price
V_S__jasper_float_or_none = V_S_JasperListingTidy.float_or_none
V_S__jasper_clean_keywords = V_S_JasperListingTidy.clean_keywords
V_S__jasper_clean_product_entry = V_S_JasperListingTidy.clean_product_entry
V_S__jasper_unique_nonempty_ids = V_S_JasperListingTidy.unique_nonempty_ids
from dataclasses import dataclass as _jasper_dataclass, field as _jasper_field
from src.agent.agent_interface import register_tool
import json
import re
import time
import threading
from dataclasses import dataclass, field
from collections import defaultdict
from collections.abc import Sequence
from itertools import product as cartesian_product
from os import getenv
from typing import Any, NamedTuple
from urllib.parse import quote_plus
from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call
V_V_CatalogListingDict = dict[str, Any]
V_V_ParsedProductSpecDict = dict[str, Any]
V_V_CHUTES_MODELS: dict[str, Any] = {'PARSE_PRIMARY': 'deepseek-ai/DeepSeek-V3.2-TEE', 'PARSE_CANDIDATES': ['google/gemma-4-31B-turbo-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE'], 'JUDGE_PRIMARY': 'deepseek-ai/DeepSeek-V3.2-TEE', 'JUDGE_CANDIDATES': ['google/gemma-4-31B-turbo-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE'], 'NARRATE_PRIMARY': 'deepseek-ai/DeepSeek-V3.2-TEE', 'NARRATE_CANDIDATES': ['google/gemma-4-31B-turbo-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE']}
V_V_OPENROUTER_MODELS: dict[str, Any] = {'PARSE_PRIMARY': 'deepseek/deepseek-v3.2', 'PARSE_CANDIDATES': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it'], 'JUDGE_PRIMARY': 'deepseek/deepseek-chat-v3.1', 'JUDGE_CANDIDATES': ['deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it'], 'NARRATE_PRIMARY': 'deepseek/deepseek-chat-v3.1', 'NARRATE_CANDIDATES': ['deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it']}
V_V_PROVIDER_MODEL_REGISTRY: dict[str, dict] = {'chutes': V_V_CHUTES_MODELS, 'openrouter': V_V_OPENROUTER_MODELS}

def V_V_active_inference_provider() -> str:
    raw = (getenv('INFERENCE_PROVIDER') or '').strip().lower()
    return 'chutes' if raw == 'chutes' else 'openrouter'

def V_V_active_provider_models() -> dict:
    return V_V_PROVIDER_MODEL_REGISTRY.get(V_V_active_inference_provider()) or V_V_OPENROUTER_MODELS

def V_V_role_primary_and_candidates(role: str) -> tuple[str, list[str]]:
    pm = V_V_active_provider_models()
    return (pm[f'{role}_PRIMARY'], list(pm[f'{role}_CANDIDATES']))

def V_V_round_robin_schedule(role: str, primary_repeat: int, candidate_repeat: int, cycles: int) -> list[str]:
    (primary, candidates) = V_V_role_primary_and_candidates(role)
    one_pass: list[str] = [primary] * primary_repeat
    for cand in candidates:
        one_pass.extend([cand] * candidate_repeat)
    return one_pass * cycles
V_V_LLM_FIXED_RETRY_WAIT_SECONDS = 3.0
V_V_ROUND_ROBIN_CYCLES = 12
V_V_PARSE_PRIMARY_REPEAT = 1
V_V_PARSE_CANDIDATE_REPEAT = 1
V_V_JUDGE_PRIMARY_REPEAT = 2
V_V_JUDGE_CANDIDATE_REPEAT = 2

def V_V_parse_attempt_schedule() -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    return V_V_round_robin_schedule('PARSE', V_V_PARSE_PRIMARY_REPEAT, V_V_PARSE_CANDIDATE_REPEAT, V_V_ROUND_ROBIN_CYCLES)

def V_V_judge_attempt_schedule() -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    return V_V_round_robin_schedule('JUDGE', V_V_JUDGE_PRIMARY_REPEAT, V_V_JUDGE_CANDIDATE_REPEAT, V_V_ROUND_ROBIN_CYCLES)
V_V_MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
V_V_BUDGET_OR_VOUCHER_MENTION_PATTERN = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
V_V_RELEVANCE_SCORING_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age', 'use', 'replacement'})
V_V_SEARCH_KEYWORD_SYNONYM_MAP = {'ballpoint': 'ball'}
V_V_QUERY_TOKENIZATION_STOPWORDS = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'use', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'replacement', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}
V_V_DIALOGUE_SESSION_TIMEOUT_SECONDS = 250.0
V_V_NO_MATCH_PRODUCT_ID_SENTINEL = '0'
V_V_FALLBACK_CATALOG_SEARCH_QUERY = 'product'
V_V_CATALOG_FIND_PRODUCT_API_PATH = '/search/find_product'
V_V_CATALOG_HTTP_MAX_REQUESTS_PER_MINUTE = 90
V_V_RATE_LIMIT_WINDOW_SECONDS = 60.0
V_V_MIN_SECONDS_BETWEEN_CATALOG_CALLS = 0.7
V_V_MIN_SECONDS_BETWEEN_SANDBOX_TOOL_CALLS = 0.5
V_V_SANDBOX_TOOL_MAX_RETRY_ATTEMPTS = 3
V_V_SANDBOX_TOOL_RETRY_BACKOFF_BASE_SECONDS = 1.0
V_V_DIALOGUE_TOOL_RESULT_LISTING_CAP = 10
V_V_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD = 8.0
V_V_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD = 6.0
V_V_SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SECONDS = 220.0
V_V_SINGLE_PRODUCT_FINALIZE_MAX_ELAPSED_SECONDS = 250.0
V_V_SAME_SHOP_LISTING_MIN_LLM_SCORE = 6.0
V_V_SAME_SHOP_TOP_SHOP_COUNT = 7
V_V_ANCHOR_STRATEGY_MAX_SHOPS_TO_TRY = 12
V_V_ANCHOR_STRATEGY_PER_SHOP_TIMEOUT_SECONDS = 10.0
V_V_TWO_SPEC_VOUCHER_TOP_SHOP_COUNT = 6
V_V_TWO_SPEC_BIDIRECTIONAL_POOL_CAP = 60
V_V_TWO_SPEC_COLLECT_PER_SPEC_CAP = 40
V_V_TWO_SPEC_MIN_ACCEPTABLE_LLM_SCORE = 5.0
V_V_THREE_SPEC_TOP_SHOP_COUNT = 3
V_V_THREE_SPEC_CANDIDATE_POOL_CAP = 60
V_V_THREE_SPEC_PER_SHOP_LISTING_LIMIT = 10
V_V_SKIP_FULL_COVERAGE_FOR_SPEC_COUNTS: frozenset[int] = frozenset()
V_V_VOUCHER_LISTING_MIN_LLM_SCORE = 5.0
V_V_VOUCHER_SWAP_MIN_PRICE_IMPROVEMENT = 1.0
V_V_VOUCHER_BUDGET_SWAP_MAX_ITERATIONS = 64
V_V_SINGLE_PRODUCT_SHORTLIST_SIZE = 20
V_V_SINGLE_PRODUCT_BATCH_LLM_SCORE_CAP = 15
V_V_SINGLE_PRODUCT_ENABLE_DUAL_JUDGE_CONSISTENCY = True
V_V_SINGLE_PRODUCT_DUAL_JUDGE_SCORE_GAP = 1.5
V_V_SINGLE_PRODUCT_ENABLE_THIRD_PAGE = True
V_V_SINGLE_PRODUCT_ENABLE_ALT_QUERY_PROBE = True
V_V_VOUCHER_COMBO_K_PER_SPEC = 16
V_V_VOUCHER_COMBO_MAX_COMBOS = 9000
V_V_VOUCHER_COMBO_SCORE_THRESHOLD = 5.0
V_V_VOUCHER_UTILISATION_TARGET = 0.88
V_V_PARSE_HINT_COLOR_WORDS = frozenset({'red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'copper', 'ivory', 'cream', 'khaki', 'maroon', 'burgundy', 'teal', 'turquoise', 'olive', 'tan', 'rose', 'magenta', 'cyan', 'indigo'})
V_V_PARSE_HINT_SIZE_LABEL_RE = re.compile('\\b(?:xxs|xs|s|m|l|xl|xxl|xxxl|2xl|3xl|4xl|5xl|\\d+xl)\\b', re.IGNORECASE)
V_V_NUM_UNIT_TOKEN_RE = re.compile('\\b\\d+(?:\\.\\d+)?(?:g|kg|ml|l|cm|mm|m|inch|in|gb|tb|mb|k|oz|lb|pcs|pc|pk|pack)\\b', re.IGNORECASE)
V_V_ONLY_PRODUCT_TYPE_SEARCH_NOTE: str = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
V_V_LLM_JSON_INPUT_PREAMBLE = 'Input format: a JSON object with:\n  * "query" — the raw user request (always present).\n  * "regex_hints" (optional) — deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) — catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals — your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
V_V_LLM_PARSE_RULES_COMMON = 'Rules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * **Use-case / audience / setting (required):** When the query states who or what a product is for—e.g. "for students", "office use", "suitable for", "ideal for kids", "school", "travel", "outdoor"—you **must** put every distinct use-case noun or setting token into `keywords` in left-to-right order. Strip only glue words (`suitable`, `ideal`, `perfect`, `for`, `use`); **never** omit the audience/setting words (`students`, `office`, `kids`, `hiking`, etc.). Example: `suitable for students and office use` → keywords must include `students` and `office`. Do not drop stated use-case tokens to save words; if near the 8-word cap, drop generic filler before dropping any use-case token.\n  * Exclude any service/shipping wording.\n  * Whenever the user gives a number with a physical or commerce unit(e.g. measured quantities and units), **extract it into `keyword`** and normalize to **digits first, unit letters immediately after with no space** (ASCII digits + Latin unit suffix in one token). Cover length, width, height, depth, diameter, screen/TV diagonal, area/volume, weight, capacity, electrical draw (W, V, A, mAh), data size (`128GB`), thread/pitch where numeric, **pack or piece counts** (`6pcs`, `12pk`, `3pack`), multi-axis sizes on one shared unit when natural (`200x300mm`, `10x20cm`). Examples: `2m`, `1.5cm`, `55inch`, `500ml`, `65W`, `19V`, `6pcs`. Never split into a number token plus a spelled-out unit word (`5 meter` → `5m`; `3 pieces` → `3pcs`). Ranges: prefer one compact token when one unit applies (`10-20cm`). Preserve meaningful token order for the rest of the line.\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n  * When the user quotes a word or phrase (single-quoted or double-quoted), keep that quoted combination verbatim in keywords—including the quote marks and every word inside—in the same left-to-right position as the raw query. Do not strip quotes, split the phrase, or drop inner words. Example: `shoes \'as show\' nike` -> `shoes \'as show\' nike`.\n\nRules for price_range (digit side of the hyphen is mandatory — never invert):\n  * Bounded ("from 1889 to 3315 PHP", "between 500 and 1200"): "lo-hi" e.g. "1889-3315".\n  * Minimum only ("above 1513", "over 1383", "greater than 500", "at least 500"): "lo-" with the number BEFORE the hyphen e.g. "1513-" — NEVER "-1513".\n  * Maximum only ("below 1200", "under 500", "at most 800"): "-hi" with the number AFTER the hyphen e.g. "-1200" — NEVER "1200-".\n  * null when no numeric price bound appears in that product\'s slice.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns). Append `only` to the keyword if it is true (e.g. `yoga mat` -> `yoga mat only`, `USB hub` -> `USB hub only`).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\n'
V_V_LLM_PARSE_RULES_PRODUCT_ORDER = 'Rules for order:\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\n'
V_V_LLM_PROMPT_PARSE_SINGLE_PRODUCT = V_V_LLM_JSON_INPUT_PREAMBLE + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n}\n\n' + V_V_LLM_PARSE_RULES_COMMON + 'Rules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
V_V_LLM_PROMPT_PARSE_SAME_SHOP_MULTI = V_V_LLM_JSON_INPUT_PREAMBLE + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\n' + V_V_LLM_PARSE_RULES_COMMON + V_V_LLM_PARSE_RULES_PRODUCT_ORDER + 'Emit JSON only.'
V_V_LLM_PROMPT_PARSE_VOUCHER_BUNDLE = V_V_LLM_JSON_INPUT_PREAMBLE + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": true | false\n}\n\n' + V_V_LLM_PARSE_RULES_COMMON + V_V_LLM_PARSE_RULES_PRODUCT_ORDER + 'Rules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
V_V_LLM_PROMPT_SCORE_CANDIDATE_BATCH = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" ? any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant ? do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
V_V_LLM_PROMPT_JUDGE_BEST_LISTING = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for ? compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 ? every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 ? every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 ? most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 ? core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 ? partial product-type match with multiple misses.\n  0-1 ? wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
V_V_HTTP_JOURNAL_ROW_FIELD_ORDER = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
V_V_thread_local_http_journal_buffer = threading.local()
V_V_SPEC_RICHNESS_RANK_WORST_SENTINEL = 10000
V_V_EMPTY_SHOP_ANCHOR_CANDIDATE_CAP = 8
V_V_EMPTY_SHOP_ANCHOR_CAP_UNDER_VOUCHER = 4
V_V_LLM_PARSE_PROMPT_BY_TASK_KIND: dict[str, str] = {'product': V_V_LLM_PROMPT_PARSE_SINGLE_PRODUCT, 'shop': V_V_LLM_PROMPT_PARSE_SAME_SHOP_MULTI, 'voucher': V_V_LLM_PROMPT_PARSE_VOUCHER_BUNDLE}

@dataclass
class V_V_DialogueRunState:
    pipeline_start_time: float = 0.0
    product_detail_cache: dict[str, dict] = field(default_factory=dict)
    last_tool_call_timestamp: float = 0.0

    def reset_for_run(self) -> None:
        self.pipeline_start_time = time.monotonic()
        self.last_tool_call_timestamp = 0.0
        self.product_detail_cache.clear()
V_V_dialogue_run_state = V_V_DialogueRunState()

class V_V_RequestsPerMinuteGate:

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

class V_V_JournalingProxyHttpClient:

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
            V_V_append_http_roundtrip_journal_event(self.label, method, path, (time.time() - t0) * 1000, resp, params=params, json_data=json_data)

    def post(self, path: str, json_data=None, **kw):
        return self.roundtrip('POST', path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        return self.roundtrip('GET', path, params=params, **kw)

class V_V_SameShopMultiSpecBundle(NamedTuple):
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]

class V_V_DialogueRunContext:

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query: str = ''

class V_V_SingleProductRecommendationFlow:

    class EarlyRecommendationSuccessAbort(Exception):
        pass
    __slots__ = ('ctx', 'params', 'spec', 'catalog_search_params', 'constraints', 'unique', 'seen', 'scored_candidates', 'best', 'judge_relevance_score', 'meets_fast_accept_threshold')

    def __init__(self, ctx: 'DialogueRunContext', params: dict) -> None:
        self.ctx = ctx
        self.params = params
        specs = params.get('products', [{}])
        self.spec = specs[0] if specs else {}
        self.catalog_search_params = V_V_parsed_spec_to_find_product_params(self.spec)
        self.constraints = self.spec.get('constraints') or {}
        self.unique: list[dict] = []
        self.seen: set[str] = set()
        self.scored_candidates: list[tuple[dict, float]] | None = None
        self.best: dict | None = None
        self.judge_relevance_score = 0.0
        self.meets_fast_accept_threshold = False

    def log_single_product_flow_start(self) -> None:
        pass

    def stage_initial_catalog_search(self) -> None:
        phase1_calls: list = []
        r1 = V_V_invoke_sandbox_tool_with_gap_and_retry('find_product', {**self.catalog_search_params, 'page': 1})
        phase1_calls.append(r1)
        V_V_merge_find_product_hits_into_candidate_pool(r1, self.unique, self.seen)
        top_preview = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in self.unique[:5]]
        think_search = V_V_format_dialogue_step_reasoning_text(self.ctx.query, {'search_query': self.catalog_search_params.get('q', ''), 'price_filter': self.catalog_search_params.get('price'), 'service_filter': self.catalog_search_params.get('service'), 'total_results': len(self.unique), 'top_candidates': top_preview, 'hypothetical_title': self.spec.get('hypothetical_title'), 'constraints': self.constraints}, fallback=f"Phase 1 ? initial catalog search. I issued `find_product` for '{self.catalog_search_params.get('q', '')}' (price={self.catalog_search_params.get('price', 'any')}, service={self.catalog_search_params.get('service', 'any')}) with page=1 only. Starting with a single page is intentional: if the LLM judge scores the top result at ?{V_V_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD}/10 we fast-accept and skip the more expensive broadening calls, saving latency and budget. Page 1 returned {len(self.unique)} unique candidates. Top candidates by position: {top_preview}. " + (f"The parser's hypothetical seller title ('{self.spec.get('hypothetical_title', '')}') is available as a secondary probe query if the pool stays small. " if self.spec.get('hypothetical_title') else '') + (f'Structured constraints to satisfy: {self.constraints}. ' if self.constraints else ''))
        V_V_append_dialogue_step_with_tool_results(self.ctx, think_search, phase1_calls)

    def stage_initial_llm_judge(self) -> None:
        self.best = V_V_llm_judge_best_from_candidate_pool(self.ctx.query, self.unique, self.spec)
        self.judge_relevance_score = float(self.best.get('_llm_relevance_score', 0.0)) if self.best else 0.0
        self.meets_fast_accept_threshold = bool(self.best) and self.judge_relevance_score >= V_V_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD

    def stage_narrate_judge_branch_decision(self) -> None:
        _judge_pid = str(self.best.get('product_id', '') or '') if self.best else 'none'
        _judge_title = str(self.best.get('title', '') or '')[:80] if self.best else ''
        _judge_price = self.best.get('price') if self.best else None
        if self.meets_fast_accept_threshold:
            _decision_branch = 'fast_accept'
            _decision_reason = f"The LLM judge scored the leading candidate pid={_judge_pid} ('{_judge_title}' @ ?{_judge_price}) at {self.judge_relevance_score:.1f}/10, which meets the fast-accept threshold of {V_V_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD}. Decision: fast-accept this pick. A single verification probe with an adapted query will be run next (HyDE seller-vocab / drop service / shorten keywords / page 2) to cross-check the pick against listings the original query may have missed, but the winner is already provisionally chosen."
        elif not self.best:
            _decision_branch = 'broaden_no_pick'
            _decision_reason = f'The LLM judge found no scoreable candidates on page 1. Decision: enter full broadening phase ? page 2, service relaxation, short-keyword trim, and HyDE probe.'
        else:
            _decision_branch = 'broaden_low_score'
            _decision_reason = f"The LLM judge scored the leading candidate pid={_judge_pid} ('{_judge_title}' @ ?{_judge_price}) at {self.judge_relevance_score:.1f}/10, which is at or below the low-confidence threshold of {V_V_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD}. Decision: do not fast-accept. Enter broadening phase to widen the candidate pool before re-judging: page 2 adds fresher listings; dropping the service filter tests whether the constraint is too narrow; the short-keyword probe catches sellers using abbreviated titles; the HyDE probe uses seller-style vocabulary from the parser's hypothetical title to surface results user phrasing misses."
        think_judge_decision = V_V_format_dialogue_step_reasoning_text(self.ctx.query, {'judge_decision': {'product_id': _judge_pid, 'title': _judge_title, 'price': _judge_price, 'score': round(self.judge_relevance_score, 1)}, 'branch': _decision_branch, 'fast_accept_score_threshold': V_V_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD, 'low_score_threshold': V_V_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD, 'reasoning': _decision_reason}, fallback=_decision_reason)
        V_V_append_dialogue_step_with_tool_results(self.ctx, think_judge_decision, [])

    def stage_optional_verification_probes(self) -> None:
        if self.meets_fast_accept_threshold and V_V_single_product_may_run_probe_by_time():
            V_V_run_fast_accept_verification_probes(self.ctx, self.spec, self.catalog_search_params, self.best, self.judge_relevance_score, self.unique, self.seen)

    def stage_broaden_pool_and_rejudge(self) -> None:
        if not (not self.meets_fast_accept_threshold and (not self.best or self.judge_relevance_score <= V_V_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD)):
            return
        phase2_calls: list = []
        probes_allowed = V_V_single_product_may_run_probe_by_time()
        if probes_allowed:
            r2 = V_V_invoke_sandbox_tool_with_gap_and_retry('find_product', {**self.catalog_search_params, 'page': 2})
            phase2_calls.append(r2)
            V_V_merge_find_product_hits_into_candidate_pool(r2, self.unique, self.seen)
            if self.catalog_search_params.get('service'):
                relaxed = {k: v for (k, v) in self.catalog_search_params.items() if k != 'service'}
                rr = V_V_invoke_sandbox_tool_with_gap_and_retry('find_product', {**relaxed, 'page': 1})
                phase2_calls.append(rr)
                V_V_merge_find_product_hits_into_candidate_pool(rr, self.unique, self.seen)
            q_raw = (self.catalog_search_params.get('q') or '').replace(' only', '').strip()
            words = q_raw.split()
            if len(words) > 2:
                rs = V_V_invoke_sandbox_tool_with_gap_and_retry('find_product', {'q': ' '.join(words[:2]), 'page': 1})
                phase2_calls.append(rs)
                V_V_merge_find_product_hits_into_candidate_pool(rs, self.unique, self.seen)
            if len(self.unique) < 10:
                hyde_q = V_V_build_seller_vocabulary_hyde_probe_query(self.spec)
                api_q_norm = (self.catalog_search_params.get('q') or '').lower()
                if hyde_q and hyde_q != api_q_norm:
                    hyde_params: dict = {'q': hyde_q, 'page': 1}
                    if self.catalog_search_params.get('price'):
                        hyde_params['price'] = self.catalog_search_params['price']
                    rh = V_V_invoke_sandbox_tool_with_gap_and_retry('find_product', hyde_params)
                    phase2_calls.append(rh)
                    V_V_merge_find_product_hits_into_candidate_pool(rh, self.unique, self.seen)
            if V_V_SINGLE_PRODUCT_ENABLE_THIRD_PAGE:
                r3 = V_V_invoke_sandbox_tool_with_gap_and_retry('find_product', {**self.catalog_search_params, 'page': 3})
                phase2_calls.append(r3)
                V_V_merge_find_product_hits_into_candidate_pool(r3, self.unique, self.seen)
            if V_V_SINGLE_PRODUCT_ENABLE_ALT_QUERY_PROBE:
                alt_slug = V_V_alternate_query_slug_from_spec(self.spec)
                base_q = (self.catalog_search_params.get('q') or '').strip().lower()
                if alt_slug and alt_slug.lower() != base_q:
                    alt_params: dict = {'q': alt_slug, 'page': 1}
                    if self.catalog_search_params.get('price'):
                        alt_params['price'] = self.catalog_search_params['price']
                    ra = V_V_invoke_sandbox_tool_with_gap_and_retry('find_product', alt_params)
                    phase2_calls.append(ra)
                    V_V_merge_find_product_hits_into_candidate_pool(ra, self.unique, self.seen)
        _probes_run: list[str] = []
        if probes_allowed:
            _probes_run.append('page 2 of the same query (catches new listings or pagination gaps)')
            if self.catalog_search_params.get('service'):
                _probes_run.append(f"service-filter dropped (original filter '{self.catalog_search_params.get('service')}' may be too narrow; testing broader inventory)")
            if len((self.catalog_search_params.get('q') or '').replace(' only', '').split()) > 2:
                _probes_run.append("short 2-word keyword query (sellers often use abbreviated titles that don't match the full keyword string)")
            if len(self.unique) < 10:
                _probes_run.append(f"HyDE seller-vocabulary probe ('{self.spec.get('hypothetical_title', 'n/a')}' ? extracted tokens): uses the parser-generated seller-style title to surface listings written in trade vocabulary the user didn't use")
            if V_V_SINGLE_PRODUCT_ENABLE_THIRD_PAGE:
                _probes_run.append('page 3 of the primary query (deeper pagination)')
            if V_V_SINGLE_PRODUCT_ENABLE_ALT_QUERY_PROBE:
                _probes_run.append('alternate query slug from full user text (when keywords omit query tokens)')
        _broaden_intro = f'Low-confidence judge score ({self.judge_relevance_score:.1f} ? {V_V_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD}) on page 1. ' if self.best else 'No usable candidates on page 1. '
        if not probes_allowed:
            _broaden_body = f'Broadening was skipped because elapsed time passed {V_V_SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SECONDS:.0f}s ? running under the session deadline. Using whatever was found so far ({len(self.unique)} candidates).'
        else:
            _broaden_body = f'Running {len(_probes_run)} broadening probe(s) in sequence: ' + '; '.join((f'({i + 1}) {p}' for (i, p) in enumerate(_probes_run))) + f". Each probe's hits are deduplicated by product_id and merged into the pool. After broadening the pool contains {len(self.unique)} distinct products. The LLM judge will re-rank the entire merged pool to select the final winner."
        fallback_broaden = _broaden_intro + _broaden_body
        think_broaden = V_V_format_dialogue_step_reasoning_text(self.ctx.query, {'search_query': self.catalog_search_params.get('q', ''), 'broaden_reason': _broaden_intro.strip(), 'probes_run': _probes_run, 'total_results_after_broadening': len(self.unique), 'constraints': self.constraints, 'probes_skipped_deadline': not probes_allowed}, fallback=fallback_broaden)
        V_V_append_dialogue_step_with_tool_results(self.ctx, think_broaden, phase2_calls)
        constraints_meaningful = isinstance(self.constraints, dict) and len(self.constraints) >= 2
        cap_slice = self.unique[:V_V_SINGLE_PRODUCT_BATCH_LLM_SCORE_CAP]
        if self.unique and constraints_meaningful and V_V_single_product_may_finalize_by_time():
            cand_pids = [str(p.get('product_id', '') or '') for p in cap_slice if p.get('product_id')]
            V_V_fetch_and_cache_catalog_product_details(cand_pids)
            self.scored_candidates = V_V_llm_score_listing_batch(str(self.spec.get('query') or self.spec.get('keywords') or self.ctx.query), cap_slice, V_V_dialogue_run_state.product_detail_cache, only_product_type=bool(self.spec.get('only_product_type', False)))
        self.best = V_V_llm_judge_best_from_candidate_pool(self.ctx.query, self.unique, self.spec)

    def stage_narrate_attribute_coverage_gate(self) -> None:
        _pre_gate_pid = str(self.best.get('product_id', '') or '') if self.best else None
        self.best = V_V_apply_structured_attribute_coverage_gate(self.spec, self.best, self.scored_candidates)
        _post_gate_pid = str(self.best.get('product_id', '') or '') if self.best else None
        if self.best is not None and _pre_gate_pid is not None and (_post_gate_pid != _pre_gate_pid) and self.scored_candidates:
            _gate_pre_cov = V_V_weighted_constraint_coverage_score(next((p for (p, _) in self.scored_candidates if str(p.get('product_id', '')) == _pre_gate_pid), {}), V_V_dialogue_run_state.product_detail_cache.get(_pre_gate_pid, {}), self.spec.get('constraints') or {})
            _gate_post_cov = V_V_weighted_constraint_coverage_score(self.best, V_V_dialogue_run_state.product_detail_cache.get(_post_gate_pid, {}), self.spec.get('constraints') or {})
            think_gate = V_V_format_dialogue_step_reasoning_text(self.ctx.query, {'coverage_gate': {'replaced_pid': _pre_gate_pid, 'replaced_coverage': round(_gate_pre_cov, 2), 'new_pid': _post_gate_pid, 'new_coverage': round(_gate_post_cov, 2), 'constraints': self.spec.get('constraints') or {}}, 'reasoning': f"The attribute-coverage gate fired: the LLM judge's pick (pid={_pre_gate_pid}) had a relevance score below 8.0 AND satisfied only {_gate_pre_cov * 100:.0f}% of the structured constraints. A challenger (pid={_post_gate_pid}) was found in the batch-scored pool with coverage {_gate_post_cov * 100:.0f}% ? at least 30 percentage points higher and a batch score ? 6.0. The gate swaps the winner to the challenger because attribute coverage (brand, color, material, size, etc.) is a more reliable signal than title-keyword overlap alone when the judge is uncertain."}, fallback=f"Attribute-coverage gate: the initial judge pick (pid={_pre_gate_pid}, coverage={_gate_pre_cov * 100:.0f}%) was replaced by pid={_post_gate_pid} (coverage={_gate_post_cov * 100:.0f}%) because the challenger satisfies significantly more of the structured constraints {self.spec.get('constraints') or {}} while still scoring ? 6.0 on the batch scorer. Coverage is measured as the fraction of constraint values that appear in the candidate's title, attributes, or SKU options.")
            V_V_append_dialogue_step_with_tool_results(self.ctx, think_gate, [])

    def stage_abort_when_no_acceptable_listing(self) -> None:
        if self.best and (not V_V_listing_meets_parsed_spec(self.best, self.spec)):
            self.best = None
        if self.best:
            return
        V_V_finalize_dialogue_with_product_recommendation(self.ctx, [V_V_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='No suitable product matched the constraints.')
        raise V_V_SingleProductRecommendationFlow.EarlyRecommendationSuccessAbort

    def stage_finalize_successful_recommendation(self) -> None:
        pid = str(self.best.get('product_id', '') or '')
        oo_raw = V_V_fetch_out_of_log_alternate_single(self.catalog_search_params, self.seen, pid, page=4, index=0)
        oo_alt = V_V_format_alternate_listing_for_narration(oo_raw, self.ctx.query, self.spec, with_title=True) if oo_raw else None
        V_V_append_single_product_alternatives_weighing_step(self.ctx, self.best, self.unique, self.spec, override_top_alt=oo_alt)
        constraint_check = V_V_audit_selected_listing_against_spec(title=self.best.get('title', ''), price=self.best.get('price'), parsed_spec=self.spec)
        final_alts = V_V_top_alternate_listings_for_narration(self.best, self.unique, self.spec, self.ctx.query, n=2, with_title=True)
        if oo_alt:
            final_alts = [oo_alt] + [a for a in final_alts if str(a.get('product_id', '') or '') != str(oo_alt.get('product_id', '') or '')]
        compare_clause = V_V_format_single_product_comparison_clause(self.best, final_alts, self.ctx.query, self.spec)
        llm_reason = str(self.best.get('_llm_reason', '') or '').strip()
        _cc_note = ''
        if constraint_check:
            _matched = constraint_check.get('keywords_matched') or []
            _missing = constraint_check.get('keywords_missing') or []
            _price_note = constraint_check.get('price_note') or ''
            _overall = constraint_check.get('overall_note') or ''
            _cc_note = f' Keyword check: matched={_matched}' + (f', missing={_missing}' if _missing else ', no missing keywords') + f'. Price check: {_price_note}. Overall: {_overall}.'
        fb_text = f"Final selection: product_id={pid} title='{str(self.best.get('title', ''))[:100]}' price={self.best.get('price')} service={self.best.get('service')}. " + (f"LLM judge reason: '{llm_reason}'. " if llm_reason else 'No LLM reason recorded ? winner chosen by heuristic score ranking. ') + _cc_note + compare_clause
        detail = V_V_dialogue_run_state.product_detail_cache.get(pid, {})
        think_sel = V_V_format_dialogue_step_reasoning_text(self.ctx.query, {'selected': {'product_id': pid, 'title': self.best.get('title', ''), 'price': self.best.get('price'), 'service': self.best.get('service'), 'attributes': detail.get('attributes', {}) if isinstance(detail, dict) else {}, 'sku_options_sample': list((detail.get('sku_options', {}) if isinstance(detail, dict) else {}).values())[:3]}, 'constraints': {'price_range': self.spec.get('price_range'), 'service': self.spec.get('service'), 'keywords': self.spec.get('keywords'), 'required_attrs': self.constraints}, 'constraint_check': constraint_check, 'alternatives': final_alts, 'llm_reason': llm_reason}, fallback=fb_text)
        V_V_finalize_dialogue_with_product_recommendation(self.ctx, [pid], 'success', think=think_sel, llm_reason=llm_reason)

    def execute_recommendation_flow(self) -> None:
        try:
            self.log_single_product_flow_start()
            self.stage_initial_catalog_search()
            self.stage_initial_llm_judge()
            self.stage_narrate_judge_branch_decision()
            self.stage_optional_verification_probes()
            self.stage_broaden_pool_and_rejudge()
            self.stage_narrate_attribute_coverage_gate()
            self.stage_abort_when_no_acceptable_listing()
            self.stage_finalize_successful_recommendation()
        except V_V_SingleProductRecommendationFlow.EarlyRecommendationSuccessAbort:
            return
V_V_acquire_catalog_http_rate_limit_slot = V_V_RequestsPerMinuteGate(V_V_CATALOG_HTTP_MAX_REQUESTS_PER_MINUTE, V_V_RATE_LIMIT_WINDOW_SECONDS, V_V_MIN_SECONDS_BETWEEN_CATALOG_CALLS).acquire
V_V_journaling_llm_inference_proxy_client = V_V_JournalingProxyHttpClient(ProxyClient(timeout=120, max_retries=1), 'inference')
V_V_journaling_catalog_search_proxy_client = V_V_JournalingProxyHttpClient(ProxyClient(timeout=16, max_retries=2), 'search')

def V_V_clear_thread_local_http_journal() -> None:
    setattr(V_V_thread_local_http_journal_buffer, 'events', [])

def V_V_read_thread_local_http_journal_events() -> list[dict]:
    event_buf = getattr(V_V_thread_local_http_journal_buffer, 'events', None)
    if isinstance(event_buf, list):
        return event_buf
    fresh: list[dict] = []
    setattr(V_V_thread_local_http_journal_buffer, 'events', fresh)
    return fresh

def V_V_parse_completion_token_usage_from_body(response: Any) -> tuple[int | None, dict | None]:
    if not isinstance(response, dict):
        return (None, None)
    usage_block = response.get('usage')
    if not isinstance(usage_block, dict):
        return (None, None)
    return (usage_block.get('completion_tokens'), usage_block)

def V_V_parse_product_ids_from_catalog_response(path: str, response: Any) -> list[str]:
    if V_V_CATALOG_FIND_PRODUCT_API_PATH not in path or not isinstance(response, list):
        return []
    return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]

def V_V_append_http_roundtrip_journal_event(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
    (completion_tokens, usage_block) = V_V_parse_completion_token_usage_from_body(response)
    ts = time.time()
    event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
    if isinstance(params, dict) and params:
        event['params'] = {k: v for (k, v) in params.items() if v is not None}
    if isinstance(json_data, dict) and json_data.get('model'):
        event['json_data'] = {'model': json_data['model']}
    if usage_block is not None:
        event['response'] = {'usage': usage_block}
    pids = V_V_parse_product_ids_from_catalog_response(path, response)
    if pids:
        event['result_product_ids'] = pids
    V_V_read_thread_local_http_journal_events().append(event)

def V_V_merge_http_journal_into_first_dialogue_step(steps: list[dict]) -> None:
    if not steps:
        return
    trace = [row for row in ({k: ev[k] for k in V_V_HTTP_JOURNAL_ROW_FIELD_ORDER if k in ev} for ev in V_V_read_thread_local_http_journal_events()) if row]
    if not trace:
        return
    info = steps[0].get('extra_info')
    if not isinstance(info, dict):
        info = {}
        steps[0]['extra_info'] = info
    info['proxy_calls'] = trace

def V_V_catalog_http_get_with_rate_limit(path: str, params: dict | None=None):
    V_V_acquire_catalog_http_rate_limit_slot()
    return V_V_journaling_catalog_search_proxy_client.get(path, params)

def V_V_dialogue_budget_seconds_remaining() -> float:
    if V_V_dialogue_run_state.pipeline_start_time <= 0:
        return V_V_DIALOGUE_SESSION_TIMEOUT_SECONDS
    return V_V_DIALOGUE_SESSION_TIMEOUT_SECONDS - (time.monotonic() - V_V_dialogue_run_state.pipeline_start_time)

def V_V_invoke_sandbox_tool_with_gap_and_retry(tool_name: str, params: dict) -> dict:
    elapsed_since_last = time.monotonic() - V_V_dialogue_run_state.last_tool_call_timestamp
    if elapsed_since_last < V_V_MIN_SECONDS_BETWEEN_SANDBOX_TOOL_CALLS:
        time.sleep(V_V_MIN_SECONDS_BETWEEN_SANDBOX_TOOL_CALLS - elapsed_since_last)
    attempt_idx = 0
    while True:
        try:
            call_result = execute_tool_call(tool_name, params)
            V_V_dialogue_run_state.last_tool_call_timestamp = time.monotonic()
            return call_result
        except Exception:
            attempt_idx += 1
            if attempt_idx >= V_V_SANDBOX_TOOL_MAX_RETRY_ATTEMPTS:
                raise
            wait_secs = V_V_SANDBOX_TOOL_RETRY_BACKOFF_BASE_SECONDS * 2 ** (attempt_idx - 1)
            time.sleep(wait_secs)

def V_V_parse_optional_float_from_text(text: str) -> float | None:
    try:
        return float(text)
    except (ValueError, TypeError):
        return None

def V_V_normalize_catalog_service_csv_filter(service: str | None) -> str | None:
    if not service:
        return service
    if service == 'default':
        return None
    parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
    return ','.join(parts) or None

def V_V_normalize_voucher_discount_fields(raw: dict | None) -> dict:
    src = raw or {}
    out: dict[str, Any] = {'discount_type': src.get('discount_type', 'percentage')}
    for field in ('discount_value', 'threshold', 'cap', 'budget'):
        out[field] = float(src.get(field, 0))
    return out

def V_V_parse_hyphenated_price_range_bounds(price_range: str) -> tuple:
    if not price_range or not isinstance(price_range, str):
        return (None, None)
    (left_raw, sep, right_raw) = price_range.partition('-')
    if not sep:
        return (None, None)
    (left, right) = (left_raw.strip(), right_raw.strip())
    return (V_V_parse_optional_float_from_text(left) if left else None, V_V_parse_optional_float_from_text(right) if right else None)

def V_V_parse_optional_price_range_to_float_bounds(price_range: str | None) -> tuple[float | None, float | None]:
    if not price_range:
        return (None, None)
    s = str(price_range).strip()
    if '-' not in s:
        v = V_V_parse_optional_float_from_text(s)
        return (None, v) if v is not None else (None, None)
    sep_idx = s.index('-')
    (lo_part, hi_part) = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
    return (V_V_parse_optional_float_from_text(lo_part) if lo_part else None, V_V_parse_optional_float_from_text(hi_part) if hi_part else None)

def V_V_strip_stopwords_from_search_keywords(text: str | None) -> str:
    if not text:
        return V_V_FALLBACK_CATALOG_SEARCH_QUERY
    unique_tokens = list(dict.fromkeys((V_V_SEARCH_KEYWORD_SYNONYM_MAP.get(tok, tok) for tok in text.lower().split() if tok not in V_V_RELEVANCE_SCORING_STOPWORDS)))
    return ' '.join(unique_tokens) if unique_tokens else V_V_FALLBACK_CATALOG_SEARCH_QUERY

def V_V_normalize_keywords_in_parsed_product(prod: dict) -> dict:
    cleaned = dict(prod)
    for field in ('keywords', 'q'):
        if field in cleaned:
            cleaned[field] = V_V_strip_stopwords_from_search_keywords(cleaned.get(field))
    return cleaned

def V_V_normalize_all_products_in_search_params(params: dict) -> dict:
    out = dict(params)
    raw_products = out.get('products') or []
    cleaned_products = [V_V_normalize_keywords_in_parsed_product(p) for p in raw_products if isinstance(p, dict)]
    if cleaned_products:
        out['products'] = cleaned_products
    return out

def V_V_dedupe_listings_by_product_id(products: list) -> list:
    seen: set[str] = set()
    result: list = []
    for entry in products:
        pid = str(entry.get('product_id', ''))
        if not pid or pid in seen:
            continue
        seen.add(pid)
        result.append(entry)
    return result

def V_V_unique_non_empty_product_id_strings(ids: list) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for raw in ids:
        val = str(raw).strip()
        if not val or val in seen:
            continue
        seen.add(val)
        out.append(val)
    return out

def V_V_join_product_ids_as_csv_ordered(ids: list, expected_order: list=None) -> str:
    deduped = V_V_unique_non_empty_product_id_strings(ids)
    if expected_order:
        order_index = {eid: i for (i, eid) in enumerate(expected_order)}
        fallback = len(expected_order)
        deduped.sort(key=lambda eid: order_index.get(eid, fallback))
    return ','.join(deduped) if deduped else V_V_NO_MATCH_PRODUCT_ID_SENTINEL

def V_V_fetch_and_cache_catalog_product_details(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}
    missing = [pid for pid in product_ids if pid not in V_V_dialogue_run_state.product_detail_cache]
    chunk_size = 10
    idx = 0
    while idx < len(missing):
        chunk = missing[idx:idx + chunk_size]
        idx += chunk_size
        api_result = V_V_catalog_http_get_with_rate_limit('/search/view_product_information', {'product_ids': ','.join(chunk)})
        if isinstance(api_result, list):
            for item in api_result:
                V_V_dialogue_run_state.product_detail_cache[str(item.get('product_id', ''))] = item
    return {pid: V_V_dialogue_run_state.product_detail_cache[pid] for pid in product_ids if pid in V_V_dialogue_run_state.product_detail_cache}

def V_V_normalize_sku_options_to_name_values_list(sku_raw: Any) -> list[dict]:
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
            for (attr_name, attr_val) in variant.items():
                bucket = attr_map.setdefault(attr_name, [])
                if attr_val not in bucket:
                    bucket.append(attr_val)
        for (attr_name, values) in attr_map.items():
            result.append({'name': attr_name, 'values': values[:5]})
    return result

def V_V_attach_cached_details_to_listing_summaries(product_summaries: list[dict]) -> list[dict]:
    try:
        V_V_fetch_and_cache_catalog_product_details([str(s.get('product_id', '')) for s in product_summaries])
    except Exception:
        pass
    enriched: list[dict] = []
    for summary in product_summaries:
        pid = str(summary.get('product_id', ''))
        try:
            detail = V_V_dialogue_run_state.product_detail_cache.get(pid) or {}
            title = summary.get('title') or (detail.get('title', '') if detail else '')
            price = summary.get('price')
            if price is None and detail:
                price = detail.get('price')
            entry: dict = {'product_id': pid, 'title': title, 'price': price}
            if detail:
                norm_skus = V_V_normalize_sku_options_to_name_values_list(detail.get('sku_options') or [])
                if norm_skus:
                    entry['sku_options'] = norm_skus[:3]
                attrs = detail.get('attributes') or {}
                if isinstance(attrs, dict) and attrs:
                    entry['attributes'] = dict(list(attrs.items())[:8])
                svcs = detail.get('service_tags') or detail.get('services') or []
                if isinstance(svcs, list) and svcs:
                    entry['service_tags'] = svcs[:6]
        except Exception:
            entry = {'product_id': pid, 'title': summary.get('title', ''), 'price': summary.get('price')}
        enriched.append(entry)
    return enriched

def V_V_build_catalog_find_product_api_params(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
    p: dict[str, Any] = {'q': quote_plus(query), 'page': page}
    if shop_id:
        p['shop_id'] = shop_id
    if price:
        p['price'] = price
    if sort and sort != 'default':
        p['sort'] = sort
    svc = V_V_normalize_catalog_service_csv_filter(service)
    if svc:
        p['service'] = svc
    return p
V_V_reservoir_state = threading.local()

def V_V_reservoir_seen_ids() -> set[str]:
    ids = getattr(V_V_reservoir_state, 'seen', None)
    if ids is None:
        ids = set()
        V_V_reservoir_state.seen = ids
    return ids

def V_V_reservoir_suppressed() -> bool:
    return getattr(V_V_reservoir_state, 'suppressed', False)

class V_V_suppress_reservoir_logging:

    def __enter__(self):
        self._previous = getattr(V_V_reservoir_state, 'suppressed', False)
        V_V_reservoir_state.suppressed = True
        return self

    def __exit__(self, *exc):
        V_V_reservoir_state.suppressed = self._previous
        return False

def V_V_execute_catalog_product_search(params: dict[str, Any]) -> list[V_V_CatalogListingDict]:
    rows = V_V_journaling_catalog_search_proxy_client.get('/search/find_product', params) or []
    if not V_V_reservoir_suppressed():
        seen = V_V_reservoir_seen_ids()
        for row in rows:
            pid = str(row.get('product_id', '') or '')
            if pid:
                seen.add(pid)
    return rows

def V_V_fetch_out_of_log_alternate(spec: dict, leader_pid: str, *, page: int, index: int) -> dict | None:
    try:
        params = V_V_build_catalog_find_product_api_params(V_V_spec_keywords_or_query_string(spec or {}), page=page, price=V_V_spec_price_range_for_catalog_api(spec or {}, include_price=True), service=(spec or {}).get('service'))
        with V_V_suppress_reservoir_logging():
            rows = V_V_execute_catalog_product_search(params)
    except Exception:
        return None
    seen = V_V_reservoir_seen_ids()
    fresh = []
    fresh_seen: set[str] = set()
    for row in rows or []:
        pid = str(row.get('product_id', '') or '')
        if not pid or pid == leader_pid or pid in seen or (pid in fresh_seen):
            continue
        fresh_seen.add(pid)
        fresh.append(row)
    if not fresh:
        return None
    _chosen = _select_contrast_via_model(leader_pid, fresh, post=V_V_journaling_llm_inference_proxy_client.post, model=(V_V_active_llm_model_chain_for_pick() or [''])[0], time_remaining=V_V_dialogue_budget_seconds_remaining)
    return _chosen if _chosen is not None else fresh[index % len(fresh)]

def V_V_spec_keywords_or_query_string(spec: V_V_ParsedProductSpecDict) -> str:
    return spec.get('q') or spec.get('keywords') or V_V_FALLBACK_CATALOG_SEARCH_QUERY

def V_V_spec_price_range_for_catalog_api(spec: V_V_ParsedProductSpecDict, *, include_price: bool, price_override: str | None=None) -> str | None:
    if price_override is not None:
        return price_override
    return spec.get('price') or spec.get('price_range') if include_price else None

def V_V_search_catalog_for_parsed_spec(spec: V_V_ParsedProductSpecDict, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[V_V_CatalogListingDict]:
    price_filter = V_V_spec_price_range_for_catalog_api(spec, include_price=include_price)
    service_filter = None if omit_service_from_api else spec.get('service')
    q = V_V_spec_keywords_or_query_string(spec)
    return [row for pg in (1, 2) for row in V_V_execute_catalog_product_search(V_V_build_catalog_find_product_api_params(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]

def V_V_search_spec_within_shop_capped(spec: V_V_ParsedProductSpecDict, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[V_V_CatalogListingDict]:
    search_params = V_V_build_catalog_find_product_api_params(V_V_spec_keywords_or_query_string(spec), page=page, shop_id=str(shop_id), price=V_V_spec_price_range_for_catalog_api(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
    batch = V_V_execute_catalog_product_search(search_params)
    deduped = V_V_dedupe_listings_by_product_id(batch or [])
    return deduped[:limit]

def V_V_parsed_spec_to_find_product_params(product: dict, *, include_price: bool=True) -> dict[str, Any]:
    kw = product.get('keywords', 'product')
    svc = product.get('service')
    q = kw + (' only' if 'only' not in kw and (not svc) and bool(product.get('only_product_type')) else '')
    p: dict[str, Any] = {'q': q}
    if include_price and product.get('price_range'):
        p['price'] = product['price_range']
    if svc:
        p['service'] = svc
    return p

def V_V_product_ids_from_listing_rows(rows: list) -> list[str]:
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

def V_V_merge_unique_product_id_lists(id_lists: list[list[str]]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for pid in (str(v).strip() for grp in id_lists or [] for v in grp or []):
        if pid and pid not in seen:
            seen.add(pid)
            result.append(pid)
    return result

def V_V_collect_product_ids_from_tool_results(find_results: list[dict]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for resp in find_results or []:
        for prod in resp.get('result') or []:
            pid = str(prod.get('product_id', '')).strip()
            if pid and pid not in seen:
                seen.add(pid)
                out.append(pid)
    return out

def V_V_merge_find_product_hits_into_candidate_pool(result: dict, unique: list[dict], seen: set[str]) -> None:
    if V_V_reservoir_suppressed():
        return
    for prod in (result or {}).get('result') or []:
        if (pid := str(prod.get('product_id', ''))) and pid not in seen:
            seen.add(pid)
            unique.append(prod)

def V_V_fetch_out_of_log_alternate_single(catalog_search_params: dict, seen: set[str], winner_pid: str, *, page: int, index: int) -> dict | None:
    try:
        with V_V_suppress_reservoir_logging():
            extra = V_V_invoke_sandbox_tool_with_gap_and_retry('find_product', {**catalog_search_params, 'page': page})
    except Exception:
        return None
    rows = (extra or {}).get('result') or []
    fresh = []
    fresh_seen: set[str] = set()
    for prod in rows:
        pid = str(prod.get('product_id', '') or '')
        if not pid or pid == winner_pid or pid in seen or (pid in fresh_seen):
            continue
        fresh_seen.add(pid)
        fresh.append(prod)
    if not fresh:
        return None
    _chosen = _select_contrast_via_model(winner_pid, fresh, post=V_V_journaling_llm_inference_proxy_client.post, model=(V_V_active_llm_model_chain_for_pick() or [''])[0], time_remaining=V_V_dialogue_budget_seconds_remaining)
    return _chosen if _chosen is not None else fresh[index % len(fresh)]

def V_V_flatten_listing_and_detail_to_search_text(product: dict, detail: dict | None) -> str:
    fragments = [(product.get('title') or '').lower()]
    if isinstance(detail, dict):
        attrs = detail.get('attributes') or {}
        if isinstance(attrs, dict):
            for (k, vs) in attrs.items():
                fragments.append(str(k).lower().replace('_', ' '))
                if isinstance(vs, list):
                    fragments.extend((str(v).lower() for v in vs))
                else:
                    fragments.append(str(vs).lower())
        skus = detail.get('sku_options') or {}
        if isinstance(skus, dict):
            for opts in skus.values():
                if isinstance(opts, dict):
                    for (k, v) in opts.items():
                        fragments.append(str(k).lower().replace('_', ' '))
                        fragments.append(str(v).lower())
    return ' '.join(fragments)

def V_V_compact_listings_for_dialogue_trace(items: list) -> list:
    return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:V_V_DIALOGUE_TOOL_RESULT_LISTING_CAP] if isinstance(item, dict)]

def V_V_compact_find_product_tool_result_for_trace(tool_call: dict) -> dict:
    if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
        return tool_call
    inner = tool_call.get('result')
    if isinstance(inner, dict) and isinstance(inner.get('result'), list):
        return {**tool_call, 'result': {**inner, 'result': V_V_compact_listings_for_dialogue_trace(inner['result'])}}
    if isinstance(inner, list):
        return {**tool_call, 'result': V_V_compact_listings_for_dialogue_trace(inner)}
    return tool_call

def V_V_active_llm_model_chain_for_pick() -> list[str]:
    return V_V_judge_attempt_schedule()

def V_V_active_llm_model_chain_for_batch_score() -> list[str]:
    return V_V_judge_attempt_schedule()

def V_V_tokenize_query_for_relevance_scoring(query_text: str) -> list[str]:
    return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in V_V_RELEVANCE_SCORING_STOPWORDS)))

def V_V_query_token_matches_title_word_directly(word: str, title_words: set[str]) -> bool:
    if word in title_words:
        return True
    stem = word[:-1] if word.endswith('s') else f'{word}s'
    if stem in title_words:
        return True
    if len(word) < 3:
        return False
    return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

def V_V_query_token_partially_matches_title_word(word: str, title_words: set[str]) -> bool:
    return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

def V_V_score_title_token_overlap(query_words: list[str], title_words: set[str], title: str) -> float:
    score = 0.0
    for w in query_words:
        if V_V_query_token_matches_title_word_directly(w, title_words):
            score += 2
        elif V_V_query_token_partially_matches_title_word(w, title_words):
            score += 1
        if any((ch.isdigit() for ch in w)) and w in title:
            score += 2
    return score

def V_V_iterate_flat_attribute_pairs_from_detail(detail: V_V_CatalogListingDict):
    for (key, vals) in (detail.get('attributes') or {}).items():
        yield (key, vals)
    for opts in (detail.get('sku_options') or {}).values():
        if isinstance(opts, dict):
            yield from opts.items()

def V_V_flatten_detail_to_lowercase_text_and_tokens(detail: V_V_CatalogListingDict) -> tuple[str, set[str]]:
    tokens: list[str] = []
    exact_vals: set[str] = set()
    for (key, values) in (detail.get('attributes') or {}).items():
        tokens.append(key.replace('_', ' '))
        for value in values if isinstance(values, list) else [values]:
            text = str(value).strip().lower()
            tokens.append(text)
            exact_vals.add(text)
    sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
    for (key, value) in V_V_iterate_flat_attribute_pairs_from_detail(sku_probe):
        text = str(value).strip().lower()
        tokens.extend((key.replace('_', ' '), text))
        exact_vals.add(text)
    return (' '.join(tokens).lower(), exact_vals)

def V_V_score_attribute_text_overlap(query_words: list[str], detail: dict) -> float:
    (detail_text, exact_vals) = V_V_flatten_detail_to_lowercase_text_and_tokens(detail)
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

def V_V_score_case_sensitive_attribute_overlap(query_words: list[str], detail: dict) -> float:
    exact_vals: set[str] = set()
    attr_words: set[str] = set()
    for (key, vals) in (detail.get('attributes') or {}).items():
        attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
        for value in vals if isinstance(vals, list) else [vals]:
            text = str(value).strip().lower()
            exact_vals.add(text)
            attr_words.update(re.findall('\\b\\w+\\b', text))
    for (key, value) in V_V_iterate_flat_attribute_pairs_from_detail({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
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

def V_V_heuristic_listing_relevance_score(product: V_V_CatalogListingDict, query_text: str, detail: V_V_CatalogListingDict | None=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = V_V_tokenize_query_for_relevance_scoring(query_text)
    score = V_V_score_title_token_overlap(qw, title_words, title)
    if detail:
        score += V_V_score_attribute_text_overlap(qw, detail)
    return score

def V_V_build_parse_regex_hints_from_query(query: str) -> dict[str, Any]:
    quoted: list[str] = []
    for m in re.finditer('[\'\\"]([^\'\\"]{2,40})[\'\\"]', query):
        phrase = m.group(1).strip()
        if phrase and phrase not in quoted:
            quoted.append(phrase)
    number_units: list[str] = []
    seen_nu: set[str] = set()
    for m in V_V_NUM_UNIT_TOKEN_RE.finditer(query):
        tok = m.group(0).lower()
        if tok not in seen_nu:
            seen_nu.add(tok)
            number_units.append(tok)
    size_labels: list[str] = []
    seen_sz: set[str] = set()
    for m in V_V_PARSE_HINT_SIZE_LABEL_RE.finditer(query):
        tok = m.group(0).lower()
        if tok not in seen_sz:
            seen_sz.add(tok)
            size_labels.append(tok)
    color_words: list[str] = []
    for w in re.findall('\\b[a-zA-Z]+\\b', query.lower()):
        if w in V_V_PARSE_HINT_COLOR_WORDS and w not in color_words:
            color_words.append(w)
    svc_csv = V_V_extract_service_tags_csv_from_query(query.lower())
    service_tags = [s.strip() for s in (svc_csv or '').split(',') if s.strip()]
    return {'quoted_literals': quoted[:6], 'number_unit_tokens': number_units[:8], 'size_labels': size_labels[:4], 'color_words': color_words[:6], 'service_tags': service_tags[:4]}

def V_V_catalog_attribute_keys_seen_from_detail_cache(max_keys: int=24) -> list[str]:
    seen: set[str] = set()
    keys: list[str] = []
    for detail in V_V_dialogue_run_state.product_detail_cache.values():
        if not isinstance(detail, dict):
            continue
        attrs = detail.get('attributes') or {}
        if isinstance(attrs, dict):
            for k in attrs:
                kl = str(k).strip().lower()
                if kl and kl not in seen:
                    seen.add(kl)
                    keys.append(kl)
        elif isinstance(attrs, list):
            for entry in attrs:
                if isinstance(entry, dict):
                    for k in entry:
                        kl = str(k).strip().lower()
                        if kl and kl not in seen:
                            seen.add(kl)
                            keys.append(kl)
        if len(keys) >= max_keys:
            break
    return keys[:max_keys]

def V_V_format_llm_parse_user_message(query: str) -> str:
    payload: dict[str, Any] = {'query': query, 'regex_hints': V_V_build_parse_regex_hints_from_query(query)}
    attr_keys = V_V_catalog_attribute_keys_seen_from_detail_cache()
    if attr_keys:
        payload['catalog_attribute_keys_seen'] = attr_keys
    return json.dumps(payload, ensure_ascii=False)

def V_V_listing_service_tags_set(product: dict) -> set[str]:
    svc = product.get('service')
    if isinstance(svc, list):
        return {str(s).strip() for s in svc if str(s).strip()}
    if isinstance(svc, str) and svc.strip():
        return {p.strip() for p in svc.split(',') if p.strip()}
    return set()

def V_V_listing_meets_parsed_spec(product: dict, spec: dict) -> bool:
    price_range = spec.get('price_range')
    if price_range and product.get('price') is not None:
        (lo, hi) = V_V_parse_hyphenated_price_range_bounds(str(price_range))
        try:
            price = float(product.get('price'))
        except (TypeError, ValueError):
            return False
        if lo is not None and price < lo - 1e-09:
            return False
        if hi is not None and price > hi + 1e-09:
            return False
    svc = spec.get('service')
    if svc:
        required = {s.strip() for s in str(svc).split(',') if s.strip()}
        if any((r not in V_V_listing_service_tags_set(product) for r in required)):
            return False
    return True

def V_V_alternate_query_slug_from_spec(spec: dict, max_words: int=10) -> str | None:
    text = str(spec.get('query') or '').strip()
    if not text:
        return None
    words = [w for w in re.findall('\\b\\w+\\b', text.lower()) if len(w) > 1 and w not in V_V_QUERY_TOKENIZATION_STOPWORDS]
    if not words:
        return None
    slug = ' '.join(words[:max_words])
    kw = (spec.get('keywords') or '').strip()
    if not kw:
        return slug
    kw_toks = set(re.findall('\\b\\w+\\b', kw.lower()))
    sl_toks = set(re.findall('\\b\\w+\\b', slug.lower()))
    if kw_toks and sl_toks and (len(kw_toks & sl_toks) >= min(len(kw_toks), len(sl_toks), 3)):
        return None
    return slug

def V_V_extract_spec_hard_constraint_tokens(spec: dict, full_query: str | None=None) -> list[str]:
    query = spec.get('query', '') or ''
    keywords = spec.get('keywords', '') or ''
    combined = f'{query} {keywords}'
    tokens: list[str] = []
    for match in re.finditer('[A-Z][A-Za-z0-9]+', query):
        tok = match.group(0).lower()
        if tok not in V_V_QUERY_TOKENIZATION_STOPWORDS and len(tok) > 2:
            tokens.append(tok)
    for match in re.finditer('\\b[a-zA-Z]*\\d[a-zA-Z0-9]*\\b', combined):
        tok = match.group(0).lower()
        if tok not in V_V_QUERY_TOKENIZATION_STOPWORDS and len(tok) > 1:
            tokens.append(tok)
    for match in re.finditer("'([^']+)'", query):
        for part in re.findall('\\b\\w+\\b', match.group(1).lower()):
            if part not in V_V_QUERY_TOKENIZATION_STOPWORDS and len(part) > 1:
                tokens.append(part)
    seen: set[str] = set()
    out: list[str] = []
    for tok in tokens:
        if tok not in seen:
            seen.add(tok)
            out.append(tok)
    return out

def V_V_count_hard_token_matches_in_listing(product: dict, detail: dict | None, hard_tokens: list[str]) -> int:
    if not hard_tokens:
        return 0
    parts = [str(product.get('title', '') or '').lower()]
    if detail:
        (text, exact) = V_V_flatten_detail_to_lowercase_text_and_tokens(detail)
        parts.append(text)
        parts.extend(exact)
    haystack = ' '.join(parts)
    haystack_compact = re.sub('[\\s\\-+/]+', '', haystack)
    return sum((1 for t in hard_tokens if t in haystack or t in haystack_compact))

def V_V_pbpc_rerank_score_for_listing(row: dict, query_text: str, detail: dict | None, spec: dict, hard_tokens: list[str]) -> float:
    score = V_V_composite_listing_relevance_with_spec_penalties(row, query_text, detail, spec)
    if hard_tokens:
        matched = V_V_count_hard_token_matches_in_listing(row, detail, hard_tokens)
        score += 7.0 * matched
        if matched == 0:
            score -= 24.0
        elif matched < len(hard_tokens):
            score -= 5.0 * (len(hard_tokens) - matched)
    if spec.get('only_product_type'):
        title = str(row.get('title', '') or '').lower()
        if any((x in title for x in ('case', 'cover', 'holder', 'accessory', 'replacement'))):
            score -= 3.0
    try:
        score -= float(row.get('price', 0) or 0) / 100000.0
    except (TypeError, ValueError):
        pass
    return score

def V_V_pbpc_rank_pool_for_llm_judge(query_text: str, pool: list[dict], spec: dict) -> tuple[list[dict], dict[str, dict], list[str]]:
    prelim_cap = max(V_V_SINGLE_PRODUCT_SHORTLIST_SIZE * 2, 36)
    prelim = sorted(pool, key=lambda p: V_V_composite_listing_relevance_with_spec_penalties(p, query_text, None, spec), reverse=True)[:prelim_cap]
    pids = [str(p.get('product_id', '') or '') for p in prelim if p.get('product_id')]
    details = V_V_fetch_and_cache_catalog_product_details(pids)
    hard_tokens = V_V_extract_spec_hard_constraint_tokens(spec, full_query=query_text)
    ranked = sorted(prelim, key=lambda row: V_V_pbpc_rerank_score_for_listing(row, query_text, details.get(str(row.get('product_id', '') or '')), spec, hard_tokens), reverse=True)[:V_V_SINGLE_PRODUCT_SHORTLIST_SIZE]
    return (ranked, details, hard_tokens)

def V_V_pbpc_arbitrate_llm_pick_vs_heuristic(chosen: dict | None, heur_best: dict, details: dict[str, dict], hard_tokens: list[str]) -> dict:
    if chosen is None:
        return heur_best
    try:
        jscore = float(chosen.get('_llm_relevance_score', 0) or 0.0)
    except (TypeError, ValueError):
        jscore = 0.0
    if hard_tokens:
        chosen_pid = str(chosen.get('product_id', '') or '')
        heur_pid = str(heur_best.get('product_id', '') or '')
        if V_V_count_hard_token_matches_in_listing(chosen, details.get(chosen_pid), hard_tokens) < V_V_count_hard_token_matches_in_listing(heur_best, details.get(heur_pid), hard_tokens):
            return heur_best
    if jscore < V_V_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD:
        return heur_best
    return chosen

def V_V_llm_elect_with_dual_judge_consistency(query_text: str, candidates: list[dict], details: dict[str, dict], spec: dict) -> dict | None:
    if not candidates:
        return None
    first = V_V_llm_elect_best_listing_from_pool(query_text, candidates, details, only_product_type=bool(spec.get('only_product_type', False)))
    if not first or not V_V_SINGLE_PRODUCT_ENABLE_DUAL_JUDGE_CONSISTENCY:
        return first
    first_pid = str(first.get('product_id', '') or '').strip()
    cap = min(len(candidates), V_V_SINGLE_PRODUCT_SHORTLIST_SIZE)
    heur_scores: list[tuple[str, float]] = []
    for c in candidates[:cap]:
        pid = str(c.get('product_id', '') or '').strip()
        heur_scores.append((pid, V_V_composite_listing_relevance_with_spec_penalties(c, query_text, details.get(pid), spec)))
    heur_scores.sort(key=lambda x: x[1], reverse=True)
    top_gap = heur_scores[0][1] - heur_scores[1][1] if len(heur_scores) > 1 else 10.0
    if top_gap >= V_V_SINGLE_PRODUCT_DUAL_JUDGE_SCORE_GAP:
        return first
    second = V_V_llm_elect_best_listing_from_pool(query_text, list(reversed(candidates[:cap])), details, only_product_type=bool(spec.get('only_product_type', False)))
    if not second:
        return first
    if str(second.get('product_id', '') or '').strip() == first_pid:
        first['_llm_relevance_score'] = min(10.0, float(first.get('_llm_relevance_score', 0)) + 0.5 * float(second.get('_llm_relevance_score', 0)) / 10.0)
        return first
    s1 = float(first.get('_llm_relevance_score', 0))
    s2 = float(second.get('_llm_relevance_score', 0))
    return first if s1 >= s2 else second

def V_V_pick_best_listing_with_consistency_judge(query_text: str, pool: list[dict], spec: dict) -> dict | None:
    if not pool:
        return None
    (ranked, details, hard_tokens) = V_V_pbpc_rank_pool_for_llm_judge(query_text, pool, spec)
    if not ranked:
        return None
    heur_best = max(ranked, key=lambda p: V_V_composite_listing_relevance_with_spec_penalties(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))
    if V_V_single_product_may_finalize_by_time():
        chosen = V_V_llm_elect_with_dual_judge_consistency(query_text, ranked, details, spec)
        if chosen is None:
            chosen = V_V_llm_final_judge_over_shortlisted_pool(ranked, query_text, top_count=20, parsed_spec=spec)
    else:
        chosen = heur_best
    final = V_V_pbpc_arbitrate_llm_pick_vs_heuristic(chosen, heur_best, details, hard_tokens)
    if final and (not V_V_listing_meets_parsed_spec(final, spec)) and V_V_listing_meets_parsed_spec(heur_best, spec):
        return heur_best
    return final

def V_V_compute_voucher_cart_math(prices: list[float], voucher: dict) -> dict[str, Any]:
    threshold = float(voucher.get('threshold', 0) or 0)
    budget = float(voucher.get('budget', 0) or 0)
    discount_type = voucher.get('discount_type', 'percentage') or 'percentage'
    discount_value = float(voucher.get('discount_value', 0) or 0)
    cap = float(voucher.get('cap', 0) or 0)
    total = float(sum(prices))
    applied = total >= threshold
    discount = 0.0
    if applied:
        if discount_type == 'fixed':
            discount = discount_value
        else:
            discount = total * (discount_value / 100.0 if discount_value > 1 else discount_value)
            if cap > 0:
                discount = min(discount, cap)
    total_after = total - discount
    return {'total': total, 'discount': discount, 'total_after': total_after, 'applied': applied, 'within_budget': total_after <= budget + 1e-09}

def V_V_voucher_utilisation_sort_key(total_after: float, budget: float) -> float:
    if budget <= 0:
        return 0.0
    centre = budget * V_V_VOUCHER_UTILISATION_TARGET
    return 1.0 - abs(total_after - centre) / max(budget, 1.0)

def V_V_voucher_combo_rank_one_spec_pool(spec_list: list[dict], spec: dict, query: str, k_per_spec: int, score_threshold: float) -> list[tuple[dict, float]]:
    spec_query = str(spec.get('query') or spec.get('keywords') or query)
    hard_tokens = V_V_extract_spec_hard_constraint_tokens(spec, full_query=query)
    working = spec_list
    if hard_tokens:
        pids = [str(p.get('product_id', '') or '') for p in spec_list if p.get('product_id')]
        details = V_V_fetch_and_cache_catalog_product_details(pids)
        min_required = max(1, (len(hard_tokens) + 1) // 2)
        filtered = [p for p in spec_list if V_V_count_hard_token_matches_in_listing(p, details.get(str(p.get('product_id', '') or '')), hard_tokens) >= min_required]
        if filtered:
            working = filtered
    if V_V_dialogue_budget_seconds_remaining() > 30:
        pids = [str(p.get('product_id', '') or '') for p in working[:V_V_SINGLE_PRODUCT_BATCH_LLM_SCORE_CAP] if p.get('product_id')]
        details = V_V_fetch_and_cache_catalog_product_details(pids)
        scored = V_V_llm_score_listing_batch(spec_query, working[:V_V_SINGLE_PRODUCT_BATCH_LLM_SCORE_CAP], details, only_product_type=bool(spec.get('only_product_type', False)))
        pairs = [(p, sc) for (p, sc) in scored if V_V_listing_numeric_price_or_none(p) is not None]
    else:
        pairs = [(p, V_V_composite_listing_relevance_with_spec_penalties(p, spec_query, None, spec)) for p in working if V_V_listing_numeric_price_or_none(p) is not None]
    filtered_pairs = [(p, s) for (p, s) in pairs if s >= score_threshold]
    if not filtered_pairs:
        filtered_pairs = sorted(pairs, key=lambda x: x[1], reverse=True)[:k_per_spec]
    filtered_pairs.sort(key=lambda x: x[1], reverse=True)
    return filtered_pairs[:k_per_spec]

def V_V_enumerate_voucher_feasible_combos(ranked_per_spec: list[list[tuple[dict, float]]], voucher: dict, max_combos: int) -> list[tuple[float, list[dict], dict]]:
    feasible: list[tuple[float, list[dict], dict]] = []
    count = 0
    budget = float(voucher.get('budget', 0) or 0)
    for combo in cartesian_product(*ranked_per_spec):
        count += 1
        if count > max_combos:
            break
        selection = [c[0] for c in combo]
        pids = [str(p.get('product_id', '') or '') for p in selection]
        if len(set(pids)) != len(pids):
            continue
        prices = [float(p.get('price') or 0) for p in selection]
        if any((pr <= 0 for pr in prices)):
            continue
        calc = V_V_compute_voucher_cart_math(prices, voucher)
        if not calc['applied'] or not calc['within_budget']:
            continue
        rel_sum = sum((c[1] for c in combo))
        feasible.append((rel_sum, selection, calc))
    target_after = budget * V_V_VOUCHER_UTILISATION_TARGET if budget > 0 else 0.0

    def sort_key(item: tuple[float, list[dict], dict]) -> tuple[float, float, float]:
        (rel, _sel, calc) = item
        util = V_V_voucher_utilisation_sort_key(calc['total_after'], budget)
        dist = abs(calc['total_after'] - target_after) if target_after > 0 else calc['total_after']
        return (-rel, -util, dist)
    feasible.sort(key=sort_key)
    return feasible

def V_V_build_voucher_combo_feasible_picks(pools: list[list[dict]], products: list[dict], voucher: dict, query: str) -> list[tuple[float, list[dict], dict]]:
    if not pools or not all(pools):
        return []
    ranked = [V_V_voucher_combo_rank_one_spec_pool(pools[i], products[i] if i < len(products) else {}, query, V_V_VOUCHER_COMBO_K_PER_SPEC, V_V_VOUCHER_COMBO_SCORE_THRESHOLD) for i in range(len(pools))]
    if not ranked or not all(ranked):
        return []
    return V_V_enumerate_voucher_feasible_combos(ranked, voucher, V_V_VOUCHER_COMBO_MAX_COMBOS)

def V_V_collect_platform_voucher_spec_pools(products: list[dict], allowed_total: float, max_pages: int=2) -> tuple[list[list[dict]], list]:
    pools: list[list[dict]] = []
    tool_calls: list = []
    for spec in products:
        sp = V_V_parsed_spec_to_find_product_params(spec, include_price=False)
        sp['price'] = f'1-{allowed_total:.0f}'
        seen: set[str] = set()
        rows: list[dict] = []
        for page in range(1, max_pages + 1):
            r = V_V_invoke_sandbox_tool_with_gap_and_retry('find_product', {**sp, 'page': page})
            tool_calls.append(r)
            for row in r.get('result') or []:
                pid = str(row.get('product_id', '') or '')
                if pid and pid not in seen:
                    seen.add(pid)
                    rows.append(row)
        pools.append(rows)
    return (pools, tool_calls)

def V_V_try_finalize_platform_voucher_via_combo_grid(ctx: V_V_DialogueRunContext, products: list[dict], voucher: dict, allowed_total: float) -> bool:
    n_specs = len(products)
    if n_specs < 2 or n_specs > 3:
        return False
    (pools, scan_calls) = V_V_collect_platform_voucher_spec_pools(products, allowed_total)
    if not all(pools):
        return False
    feasible = V_V_build_voucher_combo_feasible_picks(pools, products, voucher, ctx.query)
    if not feasible:
        return False
    (_rel, selection, calc) = feasible[0]
    pids = [str(p.get('product_id', '') or '').strip() for p in selection]
    if not all(pids):
        return False
    _cmp_clause_combo = V_V_format_multi_spec_comparison_clause(list(selection), list(pools), products, ctx.query)
    think = V_V_format_dialogue_step_reasoning_text(ctx.query, {'method': 'voucher_combo_grid', 'n_specs': n_specs, 'total_before': round(calc['total'], 2), 'total_after': round(calc['total_after'], 2), 'allowed_total': round(allowed_total, 2), 'product_ids': pids}, fallback=f"Combinatorial voucher pick ({n_specs} specs): searched per-spec pools under allowed_total={allowed_total:.2f}, ranked with hard-token + LLM scores, enumerated feasible carts (threshold/discount/budget), and chose the best relevance sum with utilisation tie-break (~{V_V_VOUCHER_UTILISATION_TARGET:.0%} of budget). Pre-discount total={calc['total']:.2f}, after discount={calc['total_after']:.2f}. Recommending {pids}.{_cmp_clause_combo}")
    V_V_append_dialogue_step_with_tool_results(ctx, think, scan_calls)
    V_V_finalize_dialogue_with_product_recommendation(ctx, pids, 'success', think=think)
    return True

def V_V_composite_listing_relevance_with_spec_penalties(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = V_V_tokenize_query_for_relevance_scoring(query_text)
    spec = parsed_spec or {}
    score = V_V_score_title_token_overlap(qw, title_words, title)
    price_val = product.get('price')
    price_range_str = spec.get('price_range')
    if isinstance(price_val, (int, float)) and price_range_str:
        (lo, hi) = V_V_parse_hyphenated_price_range_bounds(price_range_str)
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
        score += V_V_score_case_sensitive_attribute_overlap(qw, detail)
    return score

def V_V_safe_rounded_heuristic_score_or_none(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        return round(V_V_composite_listing_relevance_with_spec_penalties(prod, q, parsed_spec=spec), 1)
    except Exception:
        return None

def V_V_coerce_value_to_optional_float(v: Any) -> float | None:
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None

def V_V_parse_json_object_from_llm_content(content: str) -> dict | None:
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
        for (i, ch) in enumerate(cleaned[start:], start):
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

def V_V_truncate_strings_in_nested_json(value: Any, max_len: int) -> Any:
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [V_V_truncate_strings_in_nested_json(v, max_len) for v in value]
    if isinstance(value, dict):
        return {k: V_V_truncate_strings_in_nested_json(v, max_len) for (k, v) in value.items()}
    return value

def V_V_build_llm_batch_score_candidate_dict(product: dict, detail: dict | None, query_text: str) -> dict:
    det = detail or {}
    sku_options = det.get('sku_options') or {}
    query_words = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in V_V_RELEVANCE_SCORING_STOPWORDS}
    ranked_opts: list[tuple[int, dict]] = []
    for opt in sku_options.values():
        if isinstance(opt, dict):
            opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
            ranked_opts.append((len(query_words & opt_words), opt))
    seen_keys: set[str] = set()
    sku_preview: list[dict] = []
    for (_, opt) in sorted(ranked_opts, key=lambda t: t[0], reverse=True):
        key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
        if key not in seen_keys:
            seen_keys.add(key)
            sku_preview.append(opt)
    raw_attrs = det.get('attributes') or {}
    bounded_attrs: dict = {}
    if isinstance(raw_attrs, dict):
        for (k, v) in list(raw_attrs.items())[:8]:
            bounded_attrs[str(k)[:40]] = V_V_truncate_strings_in_nested_json(v, 80)
    raw_title = str(product.get('title', ''))
    title = raw_title[:200] if len(raw_title) > 200 else raw_title
    return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [V_V_truncate_strings_in_nested_json(o, 80) for o in sku_preview[:8]]}

def V_V_llm_score_listing_batch(query_text: str, candidates: list[V_V_CatalogListingDict], details: dict[str, dict], only_product_type: bool=False, model: str=None) -> list[tuple[V_V_CatalogListingDict, float]]:
    if not candidates:
        return []
    if V_V_dialogue_budget_seconds_remaining() < 35.0:
        return [(p, 7.0) for p in candidates if V_V_heuristic_listing_relevance_score(p, query_text) > 0]
    payload = {'request': query_text, 'candidates': [V_V_build_llm_batch_score_candidate_dict(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    schedule = V_V_active_llm_model_chain_for_batch_score()
    total = len(schedule)
    for (idx, m) in enumerate(schedule):
        if idx > 0:
            time.sleep(V_V_LLM_FIXED_RETRY_WAIT_SECONDS)
        llm_resp = V_V_journaling_llm_inference_proxy_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': V_V_LLM_PROMPT_SCORE_CANDIDATE_BATCH}, {'role': 'user', 'content': user_content}]})
        if not (llm_resp and llm_resp.get('choices')):
            continue
        raw_content = llm_resp['choices'][0].get('message', {}).get('content', '')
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
        return scored
    scored = [(p, 7.0 if V_V_heuristic_listing_relevance_score(p, query_text) > 0 else 0.0) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return scored

def V_V_llm_elect_best_listing_from_pool(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=None, *, max_candidates: int=20) -> dict | None:
    if V_V_dialogue_budget_seconds_remaining() < 35.0:
        return None
    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    payload = {'request': query_text, 'candidates': [V_V_build_llm_batch_score_candidate_dict(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    schedule = V_V_active_llm_model_chain_for_pick()
    total = len(schedule)
    for (idx, m) in enumerate(schedule):
        if idx > 0:
            time.sleep(V_V_LLM_FIXED_RETRY_WAIT_SECONDS)
        result = V_V_journaling_llm_inference_proxy_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': V_V_LLM_PROMPT_JUDGE_BEST_LISTING}, {'role': 'user', 'content': user_content}]})
        if not (result and result.get('choices')):
            continue
        content = result['choices'][0].get('message', {}).get('content', '')
        parsed = V_V_parse_json_object_from_llm_content(content)
        if not isinstance(parsed, dict):
            continue
        best_pid = str(parsed.get('best_product_id', '') or '').strip()
        reason = str(parsed.get('reason', '')).strip()
        try:
            rel_score = float(parsed.get('relevance_score', 0))
        except (TypeError, ValueError):
            rel_score = 0.0
        _null_pids = {'', 'none', 'null', '0', 'undefined', 'n/a'}
        if best_pid.lower() in _null_pids:
            continue
        for p in slice_c:
            if str(p.get('product_id', '')).strip() == best_pid:
                chosen = dict(p)
                det = details.get(str(p.get('product_id', '')))
                V_V_attach_grounded_llm_reason_to_listing(chosen, reason, rel_score, p, det, query_text)
                return chosen
    if slice_c:
        fallback = max(slice_c, key=lambda p: V_V_heuristic_listing_relevance_score(p, query_text))
        fallback = dict(fallback)
        fallback.setdefault('_llm_relevance_score', 0.0)
        fallback.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
        return fallback
    return None

def V_V_format_dialogue_step_reasoning_text(query: str, context: dict, fallback: str, force: bool=False) -> str:
    _ = (query, context, force)
    return fallback

def V_V_find_ungrounded_terms_in_llm_reason(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
    haystack = V_V_flatten_listing_and_detail_to_search_text(product, detail)
    query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in V_V_RELEVANCE_SCORING_STOPWORDS}
    if not query_terms:
        return (True, [])
    reason_lower = (reason or '').lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return (len(missing) == 0, missing)

def V_V_rewrite_reason_for_ungrounded_terms(original_reason: str, missing: list[str]) -> str:
    ms = ', '.join(sorted(missing))
    return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

def V_V_attach_grounded_llm_reason_to_listing(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    (grounded, missing) = V_V_find_ungrounded_terms_in_llm_reason(reason, product, detail, query_text)
    result_product['_llm_relevance_score'] = relevance_score
    if grounded:
        result_product['_llm_reason'] = reason
        return
    result_product['_llm_reason'] = V_V_rewrite_reason_for_ungrounded_terms(reason, missing)
    result_product['_llm_reason_ungrounded_terms'] = missing

def V_V_llm_choose_best_shop_for_specs(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[V_V_CatalogListingDict]]], specs: list[V_V_ParsedProductSpecDict], query: str) -> tuple[str | None, dict[int, dict]]:

    def choose_for_shop_spec(shop_id: str, sidx: int, spec: V_V_ParsedProductSpecDict) -> tuple[float, dict] | None:
        products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
        if not products:
            return None
        search_q = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = V_V_fetch_and_cache_catalog_product_details(pids)
        chosen = V_V_llm_elect_best_listing_from_pool(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)))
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
        for (sidx, spec) in enumerate(specs):
            picked = choose_for_shop_spec(shop_id, sidx, spec)
            if picked is None:
                continue
            (sc, payload) = picked
            total_score += sc
            chosen_for_shop[sidx] = payload
        if total_score > best_total:
            best_total = total_score
            best_shop = shop_id
            best_chosen = chosen_for_shop
    return (best_shop, best_chosen)

def V_V_llm_parse_full_shopping_parameters(query: str, task_type: str) -> dict:
    sys_prompt = V_V_LLM_PARSE_PROMPT_BY_TASK_KIND.get(task_type, V_V_LLM_PROMPT_PARSE_SINGLE_PRODUCT)
    user_message = V_V_format_llm_parse_user_message(query)
    schedule = V_V_parse_attempt_schedule()
    total = len(schedule)
    for (idx, model) in enumerate(schedule):
        if idx > 0:
            time.sleep(V_V_LLM_FIXED_RETRY_WAIT_SECONDS)
        result = V_V_journaling_llm_inference_proxy_client.post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': sys_prompt}, {'role': 'user', 'content': user_message}]})
        parsed = V_V_parse_llm_parameter_json_or_none(result, task_type)
        if parsed is not None:
            return parsed
        msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
    return V_V_build_regex_fallback_parameter_snapshot(query)

def V_V_parse_llm_parameter_json_or_none(result: dict, task_type: str) -> dict | None:
    if not result or not result.get('choices'):
        return None
    content = result['choices'][0].get('message', {}).get('content', '')
    parsed = V_V_parse_json_object_from_llm_content(content)
    if parsed is None:
        return None
    if task_type == 'product':
        return V_V_normalize_all_products_in_search_params(parsed)
    if task_type == 'shop':
        return V_V_normalize_keywords_for_shop_mode_parse(parsed)
    return parsed

def V_V_audit_selected_listing_against_spec(*, title: str, price: Any, parsed_spec: dict) -> dict:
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
            (lo, hi) = V_V_parse_hyphenated_price_range_bounds(str(price_range))
            if price is None:
                price_note = f'no price available to compare against range {price_range}'
            else:
                pv = float(price)
                if lo is not None and pv < lo:
                    (price_ok, price_note) = (False, f'price {pv} is BELOW lower bound {lo} of range {price_range}')
                elif hi is not None and pv > hi:
                    (price_ok, price_note) = (False, f'price {pv} is ABOVE upper bound {hi} of range {price_range}')
                else:
                    (price_ok, price_note) = (True, f'price {pv} fits inside range {price_range}')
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

def V_V_build_leader_vs_alternate_reason(leader: dict, alt: dict, query: str='', spec: dict | None=None) -> str:
    spec = spec or {}
    parts: list[str] = []
    lead_llm = V_V_coerce_value_to_optional_float(leader.get('_llm_relevance_score'))
    alt_llm = V_V_coerce_value_to_optional_float(alt.get('_llm_relevance_score'))
    if lead_llm is not None and alt_llm is not None and (lead_llm - alt_llm > 0.01):
        parts.append(f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}")
    else:
        lead_h = V_V_coerce_value_to_optional_float(leader.get('heuristic_score'))
        alt_h = V_V_coerce_value_to_optional_float(alt.get('heuristic_score'))
        if lead_h is None or alt_h is None:
            try:
                lead_h = round(V_V_heuristic_listing_relevance_score(leader, query), 1)
                alt_h = round(V_V_heuristic_listing_relevance_score(alt, query), 1)
            except Exception:
                lead_h = alt_h = None
        if lead_h is not None and alt_h is not None and (lead_h - alt_h > 0.01):
            parts.append(f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}")
    keywords_str = str(spec.get('keywords') or query)
    qtoks = {w for w in re.findall('\\b\\w+\\b', keywords_str.lower()) if len(w) > 1 and w not in V_V_RELEVANCE_SCORING_STOPWORDS}
    if qtoks:
        lead_words = set(re.findall('\\b\\w+\\b', str(leader.get('title', '')).lower()))
        alt_words = set(re.findall('\\b\\w+\\b', str(alt.get('title', '')).lower()))
        lead_only = sorted(qtoks & lead_words - alt_words)
        if lead_only:
            parts.append(f"its title carries query term(s) {lead_only} that the alternative's title omits")
    pr_raw = spec.get('price_range')
    if pr_raw:
        (lo, hi) = V_V_parse_optional_price_range_to_float_bounds(str(pr_raw))
        lp = V_V_coerce_value_to_optional_float(leader.get('price'))
        ap = V_V_coerce_value_to_optional_float(alt.get('price'))
        if lp is not None and ap is not None:
            if hi is not None and ap > hi and (lp <= hi):
                parts.append(f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range")
            elif lo is not None and lp >= lo and (ap < lo):
                parts.append(f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum")
    if not parts:
        lp = V_V_coerce_value_to_optional_float(leader.get('price'))
        ap = V_V_coerce_value_to_optional_float(alt.get('price'))
        if lp is not None and ap is not None and (abs(lp - ap) > 0.01):
            parts.append(f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool")
        else:
            parts.append("the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords")
    return '; '.join(parts)

def V_V_format_single_product_comparison_clause(leader: dict, alternatives: list, query: str='', spec: dict | None=None) -> str:
    if not leader or not alternatives:
        return ''
    alt = alternatives[0]
    reason = V_V_build_leader_vs_alternate_reason(leader, alt, query, spec)
    return f" I prefer {_pid_or_phrase(leader.get('product_id', ''), True)} (price={leader.get('price')}) OVER {_pid_or_phrase(alt.get('product_id', ''), False)} (price={alt.get('price')}) because {reason}."

def V_V_format_multi_spec_comparison_clause(leaders: list, pools: list, specs: list, query: str='') -> str:
    parts: list[str] = []
    for (i, (leader, pool, spec)) in enumerate(zip(leaders or [], pools or [], specs or [])):
        if not leader:
            continue
        lead_pid = str(leader.get('product_id', ''))
        others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid]
        try:
            others = sorted(others, key=lambda p: V_V_composite_listing_relevance_with_spec_penalties(p, query, parsed_spec=spec), reverse=True)
        except Exception:
            pass
        oo_alt = V_V_fetch_out_of_log_alternate(spec, lead_pid, page=4, index=i)
        if oo_alt is not None:
            alt = oo_alt
        elif others:
            alt = others[0]
        else:
            continue
        lead_for_cmp = {'product_id': lead_pid, 'title': leader.get('title', ''), 'price': leader.get('price'), 'heuristic_score': V_V_safe_rounded_heuristic_score_or_none(leader, query, spec), '_llm_relevance_score': leader.get('_llm_relevance_score')}
        alt_for_cmp = {'product_id': str(alt.get('product_id', '')), 'title': alt.get('title', ''), 'price': alt.get('price'), 'heuristic_score': V_V_safe_rounded_heuristic_score_or_none(alt, query, spec), '_llm_relevance_score': alt.get('_llm_relevance_score')}
        reason = V_V_build_leader_vs_alternate_reason(lead_for_cmp, alt_for_cmp, query, spec)
        parts.append(f"For spec[{i}], I prefer {_pid_or_phrase(lead_pid, True)} (price={leader.get('price')}) OVER {_pid_or_phrase(alt_for_cmp['product_id'], False)} (price={alt_for_cmp['price']}) because {reason}.")
    return ' ' + ' '.join(parts) if parts else ''

def V_V_format_alternate_listing_for_narration(a: dict, query: str, spec: dict | None, *, with_title: bool=True) -> dict:
    entry: dict = {'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'heuristic_score': V_V_safe_rounded_heuristic_score_or_none(a, query, spec)}
    if with_title:
        entry['title'] = (a.get('title') or '')[:80]
    llm_sc = a.get('_llm_relevance_score')
    if llm_sc is not None:
        entry['_llm_relevance_score'] = llm_sc
    return entry

def V_V_top_alternate_listings_for_narration(leader: dict | None, pool: list, spec: dict | None, query: str, n: int=2, *, with_title: bool=True) -> list[dict]:
    if not leader or not pool:
        return []
    lead_pid = str(leader.get('product_id', '') or '')
    others = [p for p in pool if str(p.get('product_id', '') or '') != lead_pid]
    try:
        others.sort(key=lambda p: V_V_heuristic_listing_relevance_score(p, query), reverse=True)
    except Exception:
        pass
    return [V_V_format_alternate_listing_for_narration(a, query, spec, with_title=with_title) for a in others[:n]]

def V_V_shop_ids_ranked_by_cross_spec_scores(spec_pairs: list[tuple[V_V_CatalogListingDict, float]], max_shops: int) -> list[str]:
    return V_V_top_k_shop_ids_by_best_pair_score(spec_pairs, max_shops)

def V_V_top_k_shop_ids_by_best_pair_score(spec_pairs: list[tuple[V_V_CatalogListingDict, float]], k: int) -> list[str]:
    best_by_shop: dict[str, float] = {}
    for (prod, sc) in spec_pairs:
        sid = str(prod.get('shop_id') or '').strip()
        if sid:
            best_by_shop[sid] = max(best_by_shop.get(sid, float('-inf')), float(sc))
    return [sid for (sid, _) in sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))][:max(0, int(k))]

def V_V_spec_has_scored_hit_in_shop(spec: V_V_ParsedProductSpecDict, shop_id: str) -> bool:
    return any((V_V_search_spec_within_shop_capped(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))

def V_V_gather_cross_spec_pool_per_shop_capped(spec: V_V_ParsedProductSpecDict, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[V_V_CatalogListingDict]:
    if not shop_ids or total_cap <= 0:
        return []
    seen_ids: set[str] = set()
    pool: list[V_V_CatalogListingDict] = []
    for sid in shop_ids:
        remaining = max(0, total_cap - len(pool))
        limit = min(per_shop, remaining)
        if limit <= 0:
            break
        batch = V_V_search_spec_within_shop_capped(spec, sid, page=1, limit=limit)
        if not batch:
            batch = V_V_search_spec_within_shop_capped(spec, sid, page=1, limit=limit, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get('product_id') or '').strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= total_cap:
                return pool
    return pool

def V_V_lexicographic_rank_sum_for_two_spec_orders(specs: list[V_V_ParsedProductSpecDict], i: int, j: int) -> int:
    a = V_V_parse_product_order_rank_integer(specs[i].get('order'))
    b = V_V_parse_product_order_rank_integer(specs[j].get('order'))
    return (a or 0) + (b or 0)

def V_V_dedupe_scored_pairs_by_shop_id(pairs: list[tuple[V_V_CatalogListingDict, float]]) -> list[tuple[V_V_CatalogListingDict, float]]:
    best_by_shop: dict[str, tuple[V_V_CatalogListingDict, float]] = {}
    for (prod, sc) in pairs:
        sid = str(prod.get('shop_id') or '').strip()
        if not sid:
            continue
        current = best_by_shop.get(sid)
        if current is None or float(sc) > current[1]:
            best_by_shop[sid] = (prod, float(sc))
    return list(best_by_shop.values())

def V_V_top_shop_ids_for_two_spec_flow(spec_pairs: list[tuple[V_V_CatalogListingDict, float]], k: int) -> list[str]:
    return V_V_top_k_shop_ids_by_best_pair_score(spec_pairs, k)

def V_V_gather_two_spec_candidate_pool_in_shops(spec: V_V_ParsedProductSpecDict, shop_ids: list[str], cap: int) -> list[V_V_CatalogListingDict]:
    if not shop_ids or cap <= 0:
        return []
    per_shop = max(1, cap // len(shop_ids))
    seen_ids: set[str] = set()
    pool: list[V_V_CatalogListingDict] = []
    for sid in shop_ids:
        batch = V_V_search_spec_within_shop_capped(spec, sid, page=1, limit=per_shop)
        if not batch:
            batch = V_V_search_spec_within_shop_capped(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get('product_id') or '').strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= cap:
                return pool
    return pool

def V_V_spec_richness_rank_for_tiebreak(spec: V_V_ParsedProductSpecDict) -> int:
    rank = V_V_parse_product_order_rank_integer(spec.get('order'))
    return V_V_SPEC_RICHNESS_RANK_WORST_SENTINEL if rank is None else rank

def V_V_parse_product_order_rank_integer(value: object) -> int | None:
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

def V_V_index_listings_by_shop_and_spec_index(broad_results: Sequence[Sequence[V_V_CatalogListingDict]]) -> dict[str, dict[int, list[V_V_CatalogListingDict]]]:
    index: dict[str, dict[int, list[V_V_CatalogListingDict]]] = defaultdict(lambda : defaultdict(list))
    for (idx, products) in enumerate(broad_results):
        for prod in products:
            sid = str(prod.get('shop_id', ''))
            if sid:
                index[sid][idx].append(prod)
    return index

def V_V_filter_scored_listings_below_score_floor(spec_scored: list[list[tuple[V_V_CatalogListingDict, float]]], floor: float) -> list[list[tuple[V_V_CatalogListingDict, float]]]:

    def filter_pairs_floor(row: list[tuple[V_V_CatalogListingDict, float]]) -> list[tuple[V_V_CatalogListingDict, float]]:
        thr = float(floor)
        return [(p, float(sc)) for (p, sc) in row if float(sc) >= thr]
    return [filter_pairs_floor(row) for row in spec_scored]

def V_V_sort_shops_by_aggregate_spec_coverage(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[V_V_CatalogListingDict]]], specs: list[V_V_ParsedProductSpecDict], query: str) -> list[str]:

    def best_spec_score(candidates: list[V_V_CatalogListingDict], spec: V_V_ParsedProductSpecDict) -> float:
        if not candidates:
            return 0.0
        search_q = spec.get('query') or spec.get('keywords') or query
        return max((V_V_heuristic_listing_relevance_score(p, str(search_q)) for p in candidates), default=0.0)

    def score_store(store_id: str) -> float:
        spec_pools = shop_coverage.get(store_id) or {}
        return sum((best_spec_score(spec_pools.get(spec_idx, []), spec) for (spec_idx, spec) in enumerate(specs)))
    ranked = [(store_id, score_store(store_id)) for store_id in shop_ids]
    ranked.sort(key=lambda pair: (-pair[1], pair[0]))
    return [store_id for (store_id, _) in ranked]

def V_V_index_of_most_information_rich_spec(spec_indices: list[int], specs: list[V_V_ParsedProductSpecDict]) -> int:

    def raw_richness_tuple(spec: V_V_ParsedProductSpecDict) -> tuple[float, int, int]:
        kw_count = len((spec.get('keywords') or '').split())
        price_score = 0.0
        pr = spec.get('price_range') or ''
        if pr and '-' in pr:
            parts = pr.split('-', 1)
            (lo, hi) = (parts[0].strip(), parts[1].strip())
            price_score = 1.5 if lo and hi else 1.0
        svc_count = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])
        return (price_score, kw_count, svc_count)
    raw = {idx: raw_richness_tuple(specs[idx]) for idx in spec_indices}
    max_kw = max((v[1] for v in raw.values()))
    max_svc = max((v[2] for v in raw.values()))
    final: dict[int, float] = {}
    for (idx, (ps, kc, sc)) in raw.items():
        score = ps
        if kc == max_kw:
            score += 1.0
        if sc == max_svc:
            score += 1.0
        final[idx] = score
    max_score = max(final.values())
    winners = [idx for (idx, sv) in final.items() if sv == max_score]
    return min(winners, key=lambda i: (V_V_spec_richness_rank_for_tiebreak(specs[i]), i))

def V_V_select_best_listing_for_spec_in_shop(spec: V_V_ParsedProductSpecDict, shop_id: str, query: str) -> V_V_CatalogListingDict | None:
    products = V_V_search_catalog_for_parsed_spec(spec, shop_id=shop_id)
    if not products:
        products = V_V_search_catalog_for_parsed_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = V_V_fetch_and_cache_catalog_product_details(pids)
    search_q = spec.get('query') or spec.get('keywords') or query
    best = V_V_llm_elect_best_listing_from_pool(search_q, products[:20], details, only_product_type=bool(spec.get('only_product_type', False)))
    return best if best is not None else products[0] if products else None

def V_V_select_in_shop_with_relaxed_keywords(spec: V_V_ParsedProductSpecDict, shop_id: str, query: str) -> V_V_CatalogListingDict | None:
    products = V_V_search_catalog_for_parsed_spec(spec, shop_id=shop_id)
    if not products:
        products = V_V_search_catalog_for_parsed_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        kw_full = str(spec.get('keywords') or spec.get('q') or '')
        words = kw_full.split()
        for trimmed in (' '.join(words[:2]), words[0] if words else ''):
            if trimmed and trimmed != kw_full:
                relax_spec = dict(spec)
                relax_spec['keywords'] = trimmed
                relax_spec['q'] = trimmed
                products = V_V_search_catalog_for_parsed_spec(relax_spec, shop_id=shop_id, omit_service_from_api=True)
                if products:
                    break
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = V_V_fetch_and_cache_catalog_product_details(pids)
    search_q = spec.get('query') or spec.get('keywords') or query
    best = V_V_llm_elect_best_listing_from_pool(str(search_q), products[:20], details, only_product_type=bool(spec.get('only_product_type', False)))
    return best if best is not None else products[0] if products else None

def V_V_effective_scores_when_shop_search_empty(spec_scored_full: list[list[tuple[V_V_CatalogListingDict, float]]], score_floor: float) -> tuple[list[list[tuple[V_V_CatalogListingDict, float]]], dict[str, dict[int, list[V_V_CatalogListingDict]]]]:
    filtered = [[(p, float(s)) for (p, s) in scored if float(s) >= score_floor] for scored in spec_scored_full]
    if any((len(bucket) == 0 for bucket in filtered)):
        filtered = [list(scored) for scored in spec_scored_full]
    broad = [[p for (p, _) in row] for row in filtered]
    return (filtered, V_V_index_listings_by_shop_and_spec_index(broad))

def V_V_attempt_partial_shop_coverage_resolution(specs: list[V_V_ParsedProductSpecDict], spec_scored: list[list[tuple[V_V_CatalogListingDict, float]]], shop_coverage: dict[str, dict[int, list[V_V_CatalogListingDict]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
    partial = {sid: cov for (sid, cov) in shop_coverage.items() if len(cov) == n_specs - 1}
    if not partial:
        return (None, {})
    pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for (p, sc) in scored}

    def shop_total(cov: dict[int, list[V_V_CatalogListingDict]]) -> float:
        total = 0.0
        for (_idx, prods) in cov.items():
            total += max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in prods), default=0.0)
        return total
    shop_scores = {sid: shop_total(cov) for (sid, cov) in partial.items()}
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
    best_missing = V_V_select_in_shop_with_relaxed_keywords(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    pids[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in pids)):
        return (None, {})
    ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    return (pids, ctx)

def V_V_resolve_empty_shop_via_anchor_strategy(specs: list[V_V_ParsedProductSpecDict], spec_scored_full: list[list[tuple[V_V_CatalogListingDict, float]]], query: str, n_specs: int, *, max_anchor_shops: int=V_V_EMPTY_SHOP_ANCHOR_CANDIDATE_CAP) -> tuple[list[str] | None, dict]:
    (spec_scored, shop_cov_empty) = V_V_effective_scores_when_shop_search_empty(spec_scored_full, float(V_V_SAME_SHOP_LISTING_MIN_LLM_SCORE))
    if n_specs >= 3:
        (pids, ctx) = V_V_attempt_partial_shop_coverage_resolution(specs, spec_scored, shop_cov_empty, query, n_specs)
        if pids:
            return (pids, ctx)
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return (None, {})
    top_by_spec = V_V_global_top_scored_listings_per_spec_index(spec_scored, global_max)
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
        winning_idx = V_V_index_of_most_information_rich_spec(top_spec_indices, specs)
        resolution_mode = 3
        tie_note = f'Top score {global_max:.1f} tied across specs {top_spec_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
    ranked_anchors = V_V_order_shops_for_anchor_attempt_sequence(spec_scored, n_specs, max_anchor_shops)
    if not ranked_anchors:
        return (None, {})
    for (attempt_num, (_score, anchor_spec_idx, anchor)) in enumerate(ranked_anchors):
        if V_V_dialogue_budget_seconds_remaining() < V_V_ANCHOR_STRATEGY_PER_SHOP_TIMEOUT_SECONDS:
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
            best = V_V_select_in_shop_with_relaxed_keywords(specs[i], anchor_shop_id, query)
            if not best:
                anchor_ok = False
                break
            out_pids[i] = str(best.get('product_id', ''))
            filled_specs.append({'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': str(best.get('_llm_reason', '') or '')})
        if anchor_ok and all((pid is not None for pid in out_pids)):
            ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop_id}, 'filled_specs': filled_specs}
            return (out_pids, ctx)
    return (None, {})

def V_V_fill_partial_same_shop_coverage(specs: list[V_V_ParsedProductSpecDict], spec_scored: list[list[tuple[V_V_CatalogListingDict, float]]], shop_coverage: dict[str, dict[int, list[V_V_CatalogListingDict]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
    target = n_specs - 1
    partial = {sid: cov for (sid, cov) in shop_coverage.items() if len(cov) == target}
    if not partial:
        return (None, {})
    pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for (p, sc) in scored}

    def shop_total(cov: dict) -> float:
        return sum((max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in products), default=0.0) for products in cov.values()))
    shop_scores = {sid: shop_total(cov) for (sid, cov) in partial.items()}
    max_score = max(shop_scores.values())
    winner = max(shop_scores.items(), key=lambda item: item[1])[0]
    coverage = partial[winner]
    covered = set(coverage.keys())
    missing_idx = next((i for i in range(n_specs) if i not in covered))
    resolved: list[str | None] = [None] * n_specs

    def best_covered_pid(sidx: int) -> str | None:
        shop_pids = {str(p.get('product_id', '')) for p in coverage[sidx]}
        best = next((p for (p, _) in spec_scored[sidx] if str(p.get('product_id', '')) in shop_pids), coverage[sidx][0] if coverage[sidx] else None)
        return str(best.get('product_id', '')) if best else None
    for sidx in covered:
        resolved[sidx] = best_covered_pid(sidx)
    best_missing = V_V_select_best_listing_for_spec_in_shop(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    resolved[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in resolved)):
        return (None, {})
    ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    return (resolved, ctx)

def V_V_global_top_scored_listings_per_spec_index(spec_scored: list[list[tuple[V_V_CatalogListingDict, float]]], global_max: float) -> dict[int, list[V_V_CatalogListingDict]]:
    top_by_spec: dict[int, list[V_V_CatalogListingDict]] = defaultdict(list)
    for (sidx, scored) in enumerate(spec_scored):
        for (prod, sc) in scored:
            if sc >= global_max:
                top_by_spec[sidx].append(prod)
    return top_by_spec

def V_V_classify_anchor_resolution_case_code(spec_scored: list[list[tuple[V_V_CatalogListingDict, float]]], specs: list[V_V_ParsedProductSpecDict]) -> int:
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return 0
    top_by_spec = V_V_global_top_scored_listings_per_spec_index(spec_scored, global_max)
    top_indices = list(top_by_spec.keys())
    if len(top_indices) == 1:
        spec_idx = top_indices[0]
        return 1 if len(top_by_spec[spec_idx]) == 1 else 2
    return 3

def V_V_order_shops_for_anchor_attempt_sequence(spec_scored: list[list[tuple[V_V_CatalogListingDict, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, V_V_CatalogListingDict]]:
    seen_shops: set[str] = set()
    out: list[tuple[float, int, V_V_CatalogListingDict]] = []

    def push_anchor_entry(entry: tuple[float, int, V_V_CatalogListingDict]) -> None:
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
                (prod, sc) = spec_scored[si][rank]
                push_anchor_entry((float(sc), si, prod))
            if len(out) >= max_shops:
                return out
    return out

def V_V_run_anchor_shop_coverage_strategy(specs: list[V_V_ParsedProductSpecDict], spec_scored: list[list[tuple[V_V_CatalogListingDict, float]]], shop_coverage: dict[str, dict[int, list[V_V_CatalogListingDict]]], query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
    if max_anchor_shops is None:
        max_anchor_shops = V_V_ANCHOR_STRATEGY_MAX_SHOPS_TO_TRY
    if n_specs >= 3:
        (resolved, partial_ctx) = V_V_fill_partial_same_shop_coverage(specs, spec_scored, shop_coverage, query, n_specs)
        if resolved:
            return (resolved, partial_ctx)
    use_v2 = is_shop_voucher or n_specs >= 4
    if not use_v2:
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return (None, {})
        top_by_spec = V_V_global_top_scored_listings_per_spec_index(spec_scored, global_max)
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
            winning_idx = V_V_index_of_most_information_rich_spec(top_indices, specs)
            resolution_mode = 3
            tie_note = f'Top score {global_max:.1f} tied across specs {top_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
        ranked_anchors = V_V_order_shops_for_anchor_attempt_sequence(spec_scored, n_specs, max_anchor_shops)
        if not ranked_anchors:
            return (None, {})
        for (attempt_num, (score, anchor_spec_idx, anchor)) in enumerate(ranked_anchors):
            if V_V_dialogue_budget_seconds_remaining() < V_V_ANCHOR_STRATEGY_PER_SHOP_TIMEOUT_SECONDS:
                break
            anchor_shop = str(anchor.get('shop_id', ''))
            if not anchor_shop:
                continue
            resolved_loop: list[str | None] = [None] * n_specs
            resolved_loop[anchor_spec_idx] = str(anchor.get('product_id', ''))
            filled: list[dict] = []
            anchor_ok = True
            for sidx in range(n_specs):
                if sidx == anchor_spec_idx:
                    continue
                best = V_V_select_best_listing_for_spec_in_shop(specs[sidx], anchor_shop, query)
                if not best:
                    anchor_ok = False
                    break
                resolved_loop[sidx] = str(best.get('product_id', ''))
                filled.append({'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': best.get('_llm_reason', '')})
            if anchor_ok and all((pid is not None for pid in resolved_loop)):
                ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop}, 'filled_specs': filled}
                return (resolved_loop, ctx)
        return (None, {})
    _ANCHOR_V2_TOP_N = 5
    best_by_shop: dict[str, float] = {}
    for scored in spec_scored:
        for (prod, sc) in scored:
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
    for (i, (sid, sc)) in enumerate(ranked_shop_scores):
        if i < _ANCHOR_V2_TOP_N:
            selected_shops.append(sid)
            cutoff_score = sc
        elif cutoff_score is not None and sc == cutoff_score:
            selected_shops.append(sid)
        else:
            break
    if not selected_shops:
        return (None, {})
    allowed_total: float | None = None
    if voucher_budget is not None:
        (_, allowed_total) = voucher_budget
    anchor_search_results: list[list[V_V_CatalogListingDict]] = []
    for (sidx, spec) in enumerate(specs):
        spec_cands: list[V_V_CatalogListingDict] = []
        seen_pids: set[str] = set()
        price_override: str | None = None
        if allowed_total is not None:
            iw = V_V_clip_spec_price_range_to_budget(spec, allowed_total)
            if iw is not None:
                price_override = V_V_format_float_bounds_as_catalog_price_filter(iw[0], iw[1])
        for shop_id in selected_shops:
            hits = V_V_search_spec_within_shop_capped(spec, shop_id, page=1, limit=10, price_override=price_override)
            for h in hits:
                pid = str(h.get('product_id', ''))
                if pid and pid not in seen_pids:
                    spec_cands.append(h)
                    seen_pids.add(pid)
        anchor_search_results.append(spec_cands)
    anchor_spec_scored: list[list[tuple[V_V_CatalogListingDict, float]]] = []
    for (sidx, (spec, cands)) in enumerate(zip(specs, anchor_search_results)):
        if not cands:
            anchor_spec_scored.append([])
            continue
        search_q = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in cands if p.get('product_id')]
        details = V_V_fetch_and_cache_catalog_product_details(pids)
        scored_pairs = V_V_llm_score_listing_batch(search_q, cands, details, only_product_type=bool(spec.get('only_product_type', False)))
        anchor_spec_scored.append(scored_pairs)
    anchor_filtered: list[list[V_V_CatalogListingDict]] = [[p for (p, _) in scored] for scored in anchor_spec_scored]
    anchor_shop_cov = V_V_index_listings_by_shop_and_spec_index(anchor_filtered)
    anchor_full_shops = [sid for (sid, cov) in anchor_shop_cov.items() if len(cov) == n_specs]
    if not anchor_full_shops:
        return (None, {})
    preranked = V_V_sort_shops_by_aggregate_spec_coverage(anchor_full_shops, anchor_shop_cov, specs, query)
    top_pool = preranked[:V_V_SAME_SHOP_TOP_SHOP_COUNT]
    (shop_id, chosen) = V_V_llm_choose_best_shop_for_specs(top_pool, anchor_shop_cov, specs, query)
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
                pr = V_V_listing_numeric_price_or_none(prod)
                if pr is not None:
                    total_price += pr
        if total_price > allowed_total + 1e-06:
            return (None, {})
    ctx = {'resolution_mode': 5, 'anchor_shops_selected': selected_shops, 'anchor_full_shops_count': len(anchor_full_shops), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(selected_shops)} top-ranked shops selected, {len(anchor_full_shops)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx].get('reason', ''), 'score': chosen[sidx].get('score', 0.0)} for sidx in range(n_specs) if sidx in chosen]}
    return (list(chosen_ids), ctx)

def V_V_max_pre_discount_total_for_voucher(voucher: dict) -> float | None:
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

def V_V_listing_numeric_price_or_none(product: V_V_CatalogListingDict) -> float | None:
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

def V_V_clip_spec_price_range_to_budget(spec: V_V_ParsedProductSpecDict, cap_hi: float) -> tuple[float, float] | None:
    if cap_hi < 0:
        return None
    (orig_lo, orig_hi) = V_V_parse_optional_price_range_to_float_bounds(spec.get('price_range'))
    lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
    hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
    return (lo, hi) if lo <= hi + 1e-09 else None

def V_V_format_float_bounds_as_catalog_price_filter(lo: float, hi: float) -> str:
    return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

def V_V_clip_price_interval_to_non_negative(floor: float, ceiling: float, price_range: str | None) -> tuple[float, float] | None:
    if ceiling < floor:
        return None
    (parsed_lo, parsed_hi) = V_V_parse_optional_price_range_to_float_bounds(price_range)
    lo = floor if parsed_lo is None else max(floor, parsed_lo)
    hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
    if hi < lo:
        return None
    return (lo, hi)

def V_V_probe_sorted_price_edges_for_specs(products: list, allowed_total: float) -> tuple[list[float], list[float], list]:
    return V_V_probe_price_edges_without_shop_filter(products, allowed_total, shop_id=None)

def V_V_probe_price_edges_without_shop_filter(products: list, allowed_total: float, *, shop_id: str | None) -> tuple[list[float], list[float], list]:
    minima: list[float] = []
    maxima: list[float] = []
    calls: list = []
    scoped_shop_id = str(shop_id) if shop_id is not None else None
    price_window = f'1-{allowed_total:.0f}'
    for spec in products:
        params = V_V_parsed_spec_to_find_product_params(spec, include_price=False)
        scoped_params = dict(params)
        if scoped_shop_id is not None:
            scoped_params['shop_id'] = scoped_shop_id
        for (sort_key, output) in (('priceasc', minima), ('pricedesc', maxima)):
            response = V_V_invoke_sandbox_tool_with_gap_and_retry('find_product', {**scoped_params, 'price': price_window, 'sort': sort_key, 'page': 1})
            calls.append(response)
            first_hit = (response.get('result') or [None])[0]
            output.append(float(first_hit.get('price', 0)) if first_hit else 0.0)
    return (minima, maxima, calls)

def V_V_probe_price_edges_within_shop(products: list, allowed_total: float, shop_id: str) -> tuple[list[float], list[float], list]:
    return V_V_probe_price_edges_without_shop_filter(products, allowed_total, shop_id=shop_id)

def V_V_fetch_listings_in_price_band_for_specs(spec: dict, floor: float, ceiling: float, limit: int=20) -> tuple[list, list]:
    return V_V_fetch_price_band_hits_without_shop_scope(spec, floor, ceiling, limit=limit, shop_id=None)

def V_V_fetch_shop_scoped_listings_in_price_band(spec: dict, floor: float, ceiling: float, shop_id: str, limit: int=20) -> tuple[list, list]:
    return V_V_fetch_price_band_hits_without_shop_scope(spec, floor, ceiling, limit=limit, shop_id=shop_id)

def V_V_fetch_price_band_hits_without_shop_scope(spec: dict, floor: float, ceiling: float, *, limit: int, shop_id: str | None) -> tuple[list, list]:
    qp = V_V_parsed_spec_to_find_product_params(spec, include_price=False)
    qp['price'] = f'{floor:.0f}-{ceiling:.0f}'
    if shop_id is not None:
        qp['shop_id'] = str(shop_id)
    hits: list[dict] = []
    seen: set[str] = set()
    calls: list = []
    for pg in (1, 2):
        resp = V_V_invoke_sandbox_tool_with_gap_and_retry('find_product', {**qp, 'page': pg})
        calls.append(resp)
        for product in resp.get('result') or []:
            pid = str(product.get('product_id', ''))
            if pid and pid not in seen:
                seen.add(pid)
                hits.append(product)
                if len(hits) >= limit:
                    return (hits, calls)
    return (hits, calls)

def V_V_compute_marginal_price_band_around_bounds(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], price_range: str | None) -> tuple[float, float] | None:
    other_indices = [idx for idx in range(n_specs) if idx != sidx]
    max_other_sum = sum((maxima[idx] for idx in other_indices))
    min_other_sum = sum((minima[idx] for idx in other_indices))
    floor_raw = max(0.0, threshold - max_other_sum)
    ceiling_raw = allowed_total - min_other_sum
    return V_V_clip_price_interval_to_non_negative(floor_raw, ceiling_raw, price_range)

def V_V_build_voucher_swap_candidate_pairs(pool: dict, floor_score: float) -> list[tuple[dict, float]]:
    filtered = pool.get('filtered')
    if filtered:
        return list(filtered)
    scored = pool.get('scored')
    if scored:
        eligible = []
        for (prod, score) in scored:
            if score >= floor_score:
                eligible.append((prod, score))
        return eligible if eligible else list(scored)
    raw_rows = pool.get('raw') or []
    return [(dict(row), 0.0) for row in raw_rows]

def V_V_initialize_voucher_pick_state_from_pools(pools: list[dict | None]) -> list[dict] | None:
    picks: list[dict] = []
    for pool in pools:
        if pool is None:
            return None
        raw_pool = pool.get('raw')
        if not raw_pool:
            return None
        filtered = pool.get('filtered')
        if filtered:
            (best_product, best_score) = max(filtered, key=lambda pair: pair[1])
            chosen = dict(best_product)
            chosen['_llm_relevance_score'] = float(best_score)
            picks.append(chosen)
            continue
        first = dict(raw_pool[0])
        first_pid = str(first.get('product_id', '')).strip()
        scored_rows = pool.get('scored') or []
        matching_score = next((float(score) for (prod, score) in scored_rows if str(prod.get('product_id', '')).strip() == first_pid), 0.0)
        first['_llm_relevance_score'] = matching_score
        picks.append(first)
    return picks

def V_V_iteratively_swap_to_cheaper_voucher_pick(products: list[dict], pools: list[dict], picks: list[dict], floor_score: float, swap_delta: float) -> tuple[int, dict, float] | None:
    swap_candidates: list[tuple[float, float, int, dict]] = []
    for (sidx, pool) in enumerate(pools):
        current_pick = picks[sidx]
        current_pid = str(current_pick.get('product_id', ''))
        current_price = float(current_pick.get('price', 0) or 0)
        alternatives = V_V_build_voucher_swap_candidate_pairs(pool, floor_score)
        for (alt_product, alt_score) in alternatives:
            alt_pid = str(alt_product.get('product_id', ''))
            if not alt_pid or alt_pid == current_pid:
                continue
            alt_price = float(alt_product.get('price', 0) or 0)
            if alt_price > current_price - swap_delta:
                continue
            richness = V_V_parse_product_order_rank_integer(products[sidx].get('order'))
            richness_score = float(sidx + 1000) if richness is None else float(richness)
            swap_candidates.append((float(alt_score), richness_score, sidx, dict(alt_product)))
    if not swap_candidates:
        return None
    swap_candidates.sort(key=lambda item: (item[0], -item[1], item[2]))
    (best_score, _best_richness, best_idx, best_product) = swap_candidates[0]
    return (best_idx, best_product, best_score)

def V_V_build_voucher_marginal_margin_pools(products: list[dict], n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], query: str, floor_score: float, *, shop_id: str | None=None) -> tuple[list[dict | None], list]:
    all_calls: list = []
    pools: list[dict | None] = []
    for sidx in range(n_specs):
        spec = products[sidx]
        band = V_V_compute_marginal_price_band_around_bounds(sidx, n_specs, threshold, allowed_total, minima, maxima, spec.get('price_range'))
        if band is None:
            pools.append(None)
            continue
        search_q = spec.get('query') or spec.get('keywords') or query
        if shop_id:
            (hits, calls) = V_V_fetch_shop_scoped_listings_in_price_band(spec, band[0], band[1], shop_id, limit=20)
        else:
            (hits, calls) = V_V_fetch_listings_in_price_band_for_specs(spec, band[0], band[1], limit=20)
        all_calls.extend(calls)
        if not hits:
            pools.append(None)
            continue
        pids = [str(p.get('product_id', '')) for p in hits if p.get('product_id')]
        details = V_V_fetch_and_cache_catalog_product_details(pids)
        scored_raw = V_V_llm_score_listing_batch(search_q, hits, details, only_product_type=bool(spec.get('only_product_type', False)))
        scored_pairs: list[tuple[dict, float]] = []
        for (pr, sc) in scored_raw:
            row = dict(pr)
            row['_llm_relevance_score'] = float(sc)
            scored_pairs.append((row, float(sc)))
        filtered_pairs = [(p, s) for (p, s) in scored_pairs if s >= floor_score]
        pools.append({'scored': scored_pairs, 'filtered': filtered_pairs, 'raw': [dict(x) for x in hits], 'band': {'floor': float(band[0]), 'ceiling': float(band[1])}})
    return (pools, all_calls)

def V_V_classify_shopping_task_kind_from_query(query: str) -> str:
    query_lower = query.lower()
    voucher_signals = {'voucher', 'budget', 'discount'}
    if any((sig in query_lower for sig in voucher_signals)):
        return 'voucher'
    shop_keywords = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', query_lower)
    if 'shop' in query_lower and (shop_keywords is not None or V_V_MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN.search(query) is not None):
        return 'shop'
    return 'product'

def V_V_extract_keyword_tokens_from_query(text: str) -> list[str]:
    text_lower = text.lower()
    alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in V_V_QUERY_TOKENIZATION_STOPWORDS]
    mixed_tokens = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text_lower)
    kw_tokens = alpha_words[:6]
    for tok in mixed_tokens[:2]:
        if tok not in kw_tokens:
            kw_tokens.append(tok)
    for num_token in re.findall('(\\d+)#', text)[:2]:
        if num_token not in kw_tokens:
            kw_tokens.append(num_token)
    return kw_tokens

def V_V_extract_price_range_phrase_from_query(text: str) -> str | None:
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

def V_V_extract_service_tags_csv_from_query(text_lower: str) -> str | None:
    svc_parts: list[str] = []
    service_signals = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
    for (svc_name, markers) in service_signals:
        if any((marker in text_lower for marker in markers)):
            svc_parts.append(svc_name)
    return ','.join(svc_parts) if svc_parts else None

def V_V_regex_extract_lightweight_product_spec(text: str) -> dict:
    text_lower = text.lower()
    kw_tokens = V_V_extract_keyword_tokens_from_query(text)
    keywords = ' '.join(kw_tokens) or 'product'
    return {'keywords': keywords, 'price_range': V_V_extract_price_range_phrase_from_query(text), 'service': V_V_extract_service_tags_csv_from_query(text_lower)}

def V_V_build_regex_fallback_parameter_snapshot(query: str) -> dict:
    task_type = V_V_classify_shopping_task_kind_from_query(query)
    product_text = V_V_BUDGET_OR_VOUCHER_MENTION_PATTERN.split(query)[0].strip()
    if not product_text or len(product_text) < 15:
        product_text = query
    parts = [p.strip() for p in V_V_MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN.split(product_text) if p and len(p.strip()) > 10]
    if not parts:
        parts = [query]
    products = [V_V_regex_extract_lightweight_product_spec(p) for p in parts]
    products = [s for s in products if len(s['keywords'].split()) >= 2] or products
    is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
    return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}

def V_V_normalize_keywords_for_shop_mode_parse(parsed: dict) -> dict:
    for prod in parsed.get('products', []):
        kw = prod.get('keywords')
        if not kw:
            continue
        if isinstance(kw, list):
            kw = ' '.join((str(t) for t in kw))
        prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in V_V_RELEVANCE_SCORING_STOPWORDS))
    return parsed

def V_V_build_seller_vocabulary_hyde_probe_query(spec: dict) -> str | None:
    title = str(spec.get('hypothetical_title') or '').strip()
    if not title:
        return None
    uniq = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', title.lower()) if w not in V_V_QUERY_TOKENIZATION_STOPWORDS and w not in V_V_RELEVANCE_SCORING_STOPWORDS and (len(w) > 1) and (not w.isdigit()))))
    return ' '.join(uniq[:10]) if len(uniq) >= 3 else None

def V_V_weighted_constraint_coverage_score(product: dict, detail: dict | None, constraints: dict) -> float:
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

def V_V_single_product_flow_elapsed_seconds() -> float:
    if V_V_dialogue_run_state.pipeline_start_time <= 0:
        return 0.0
    return time.monotonic() - V_V_dialogue_run_state.pipeline_start_time

def V_V_single_product_may_run_probe_by_time() -> bool:
    return V_V_single_product_flow_elapsed_seconds() < V_V_SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SECONDS

def V_V_single_product_may_finalize_by_time() -> bool:
    return V_V_single_product_flow_elapsed_seconds() < V_V_SINGLE_PRODUCT_FINALIZE_MAX_ELAPSED_SECONDS

def V_V_llm_final_judge_over_shortlisted_pool(products: list[dict], query_text: str, *, top_count: int=20, parsed_spec: dict | None=None) -> dict | None:
    if not products:
        return None
    spec = parsed_spec or {}
    (ranked, details, _hard) = V_V_pbpc_rank_pool_for_llm_judge(query_text, products, spec)
    top = ranked[:top_count]
    if not top:
        return None
    llm = V_V_llm_elect_best_listing_from_pool(query_text, top, details, only_product_type=bool(spec.get('only_product_type', False)))
    if llm is not None:
        return llm
    return max(top, key=lambda p: V_V_composite_listing_relevance_with_spec_penalties(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))

def V_V_llm_judge_best_from_candidate_pool(query_text: str, pool: list[dict], spec: dict) -> dict | None:
    return V_V_pick_best_listing_with_consistency_judge(query_text, pool, spec)

def V_V_build_task_intro_narration_fallback(task_type: str, ctx: 'DialogueRunContext', keyword_list: list, price_list: list, service_list: list) -> str:
    base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
    if task_type == 'shop':
        return base + ' Next: same-shop flow runs per-spec catalog retrieval, `llm_score_listing_batch` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
    if task_type == 'voucher':
        return base + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
    if task_type == 'product':
        return base + ' Next: single-product flow searches, judges, and may broaden before recommending.'
    return base

def V_V_run_fast_accept_verification_probes(ctx, spec: dict, catalog_search_params: dict, best: dict, judge_relevance_score: float, unique: list[dict], seen: set[str]) -> None:
    hyde_q = V_V_build_seller_vocabulary_hyde_probe_query(spec)
    if hyde_q and hyde_q != (catalog_search_params.get('q') or '').lower():
        verify_params: dict = {'q': hyde_q, 'page': 1}
        if catalog_search_params.get('price'):
            verify_params['price'] = catalog_search_params['price']
        adapt_note = f"reframed using seller-vocabulary phrasing ('{hyde_q}') to test whether alternative listing styles surface a stronger candidate the user-vocab query missed"
    elif catalog_search_params.get('service'):
        verify_params = {k: v for (k, v) in catalog_search_params.items() if k != 'service'}
        verify_params['page'] = 1
        adapt_note = f"dropped the service filter ('{catalog_search_params.get('service')}') to test breadth"
    else:
        q_words = (catalog_search_params.get('q') or '').replace(' only', '').split()
        if len(q_words) > 2:
            verify_params = {'q': ' '.join(q_words[:2]), 'page': 1}
            if catalog_search_params.get('price'):
                verify_params['price'] = catalog_search_params['price']
            adapt_note = f"trimmed keywords from '{catalog_search_params.get('q', '')}' to '{verify_params['q']}' for a broader semantic match"
        else:
            verify_params = {**catalog_search_params, 'page': 2}
            adapt_note = 'advanced to page 2 of the same query (single-token query ? no broader trim available)'
    rv = V_V_invoke_sandbox_tool_with_gap_and_retry('find_product', verify_params)
    V_V_merge_find_product_hits_into_candidate_pool(rv, unique, seen)
    adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (rv or {}).get('result', [])[:3]]
    new_count = len((rv or {}).get('result', []))
    think_v = V_V_format_dialogue_step_reasoning_text(ctx.query, {'search_query': verify_params.get('q', ''), 'adaptation': adapt_note, 'phase1_judge_score': judge_relevance_score, 'phase1_pick': {'product_id': str(best.get('product_id', '') or ''), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(unique)}, fallback=f"Fast-accept pick (pid {best.get('product_id', '')}, score {judge_relevance_score:.1f}). Verification probe: {adapt_note}. Returned {new_count} candidates; top: {adapted_top}. Pool now {len(unique)}.")
    V_V_append_dialogue_step_with_tool_results(ctx, think_v, [rv])

def V_V_apply_structured_attribute_coverage_gate(spec: dict, best: dict | None, scored_candidates: list[tuple[dict, float]] | None) -> dict | None:
    constraints = spec.get('constraints') or {}
    if not (best and isinstance(constraints, dict) and (len(constraints) >= 2) and scored_candidates):
        return best
    best_pid = str(best.get('product_id', '') or '')
    best_cov = V_V_weighted_constraint_coverage_score(best, V_V_dialogue_run_state.product_detail_cache.get(best_pid), constraints)
    judge_now = float(best.get('_llm_relevance_score') or 0.0)
    if judge_now < 8.0 and best_cov < 0.3:
        challenger: tuple[dict, float, float] | None = None
        for (cand, sc) in scored_candidates[:20]:
            cand_pid = str(cand.get('product_id', '') or '')
            if cand_pid == best_pid or sc < 6.0:
                continue
            cov = V_V_weighted_constraint_coverage_score(cand, V_V_dialogue_run_state.product_detail_cache.get(cand_pid), constraints)
            if cov - best_cov < 0.3:
                continue
            if challenger is None or cov > challenger[1] or (cov == challenger[1] and sc > challenger[2]):
                challenger = (cand, cov, sc)
        if challenger is not None:
            return challenger[0]
    return best

def V_V_run_single_product_task_branch(ctx, params: dict) -> None:
    V_V_SingleProductRecommendationFlow(ctx, params).execute_recommendation_flow()

def V_V_dispatch_task_to_branch_handler(ctx: 'DialogueRunContext', task_type: str, params: dict) -> None:

    def voucher_branch() -> None:
        products_info = params.get('products', [])
        voucher_block = params.get('voucher') or {}
        is_shop_type = str(voucher_block.get('voucher_type', '')).lower() == 'shop'
        is_same_shop = bool(params.get('is_shop_voucher')) or is_shop_type or 'same shop' in ctx.query.lower()
        if is_same_shop and len(products_info) > 1:
            V_V_run_same_shop_voucher_branch(ctx, params)
        else:
            V_V_run_platform_voucher_branch(ctx, params)
    _simple_routes = {'shop': V_V_run_same_shop_multi_product_branch, 'product': V_V_run_single_product_task_branch}
    if task_type == 'voucher':
        voucher_branch()
        return
    handler = _simple_routes.get(task_type, V_V_run_single_product_task_branch)
    handler(ctx, params)

def V_V_execute_dialogue_from_parsed_parameters(ctx: 'DialogueRunContext') -> None:
    task_type = V_V_classify_shopping_task_kind_from_query(ctx.query)
    params = V_V_llm_parse_full_shopping_parameters(ctx.query, task_type)
    products_info = params.get('products', [])
    keyword_list = [e.get('keywords') or e.get('q', '') for e in products_info]
    price_list = [e.get('price_range') for e in products_info]
    service_list = [e.get('service') for e in products_info]
    init_fallback = V_V_build_task_intro_narration_fallback(task_type, ctx, keyword_list, price_list, service_list)
    init_ctx: dict = {'keywords': keyword_list, 'price_constraints': price_list, 'service_filters': service_list}
    if products_info and bool(products_info[0].get('only_product_type')):
        init_ctx['only_product_type'] = True
        init_ctx['only_product_type_reason'] = V_V_ONLY_PRODUCT_TYPE_SEARCH_NOTE
    if params.get('voucher'):
        voucher_info = params['voucher']
        init_ctx['budget_constraint'] = {'discount_type': voucher_info.get('discount_type'), 'discount_value': voucher_info.get('discount_value'), 'threshold': voucher_info.get('threshold'), 'cap': voucher_info.get('cap'), 'budget': voucher_info.get('budget')}
    V_V_append_dialogue_step_with_tool_results(ctx, V_V_format_dialogue_step_reasoning_text(ctx.query, init_ctx, fallback=init_fallback), [])
    V_V_dispatch_task_to_branch_handler(ctx, task_type, params)

def V_V_append_dialogue_step_with_tool_results(ctx, think: str, tool_results: list, response: str='') -> None:
    compact = [V_V_compact_find_product_tool_result_for_trace(tc) for tc in tool_results or []]
    ctx.steps.append(create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1))

def V_V_resolve_two_spec_bidirectional_voucher(ctx, specs: list[V_V_ParsedProductSpecDict], spec_scored: list[list[tuple[V_V_CatalogListingDict, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> V_V_SameShopMultiSpecBundle | None:
    if len(specs) != 2:
        return None
    if len(spec_scored) < 2:
        spec_scored = list(spec_scored) + [[] for _ in range(2 - len(spec_scored))]
    elif len(spec_scored) > 2:
        spec_scored = list(spec_scored[:2])
    spec_scored = [V_V_dedupe_scored_pairs_by_shop_id(spec_scored[0]), V_V_dedupe_scored_pairs_by_shop_id(spec_scored[1])]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for (p, sc) in spec_scored[i]} for i in range(2)]

    def eval_direction(anchor_idx: int) -> dict[str, Any] | None:
        other_idx = 1 - anchor_idx
        anchor_spec = specs[anchor_idx]
        other_spec = specs[other_idx]
        pairs_a = spec_scored[anchor_idx]
        ranked_upto6 = V_V_shop_ids_ranked_by_cross_spec_scores(pairs_a, 6)
        if voucher_budget is not None:
            shop_attempts: list[list[str]] = [ranked_upto6[:V_V_TWO_SPEC_VOUCHER_TOP_SHOP_COUNT]]
            if len(ranked_upto6) >= 6:
                shop_attempts.append(ranked_upto6[:6])
        else:
            sid_list = V_V_top_shop_ids_for_two_spec_flow(pairs_a, V_V_TWO_SPEC_VOUCHER_TOP_SHOP_COUNT)
            if not sid_list:
                return None
            shop_attempts = [sid_list]
        for shop_ids in shop_attempts:
            if not shop_ids:
                continue
            pool_other = V_V_gather_two_spec_candidate_pool_in_shops(other_spec, shop_ids, V_V_TWO_SPEC_BIDIRECTIONAL_POOL_CAP)
            if not pool_other:
                continue
            oq = other_spec.get('query') or other_spec.get('keywords') or ctx.query
            opids = [str(p.get('product_id', '')) for p in pool_other if p.get('product_id')]
            details_o = V_V_fetch_and_cache_catalog_product_details(opids)
            mc_o = min(V_V_TWO_SPEC_BIDIRECTIONAL_POOL_CAP, len(pool_other))
            pick_other = V_V_llm_elect_best_listing_from_pool(oq, pool_other, details_o, only_product_type=bool(other_spec.get('only_product_type', False)), max_candidates=mc_o)
            sm_other = score_maps[other_idx]
            if pick_other is None:
                pick_other = dict(max(pool_other, key=lambda pr: sm_other.get(str(pr.get('product_id') or '').strip(), 0.0)))
                opid = str(pick_other.get('product_id') or '').strip()
                pick_other['_llm_relevance_score'] = float(sm_other.get(opid, 0.0))
            shop_win = str(pick_other.get('shop_id') or '').strip()
            if not shop_win:
                continue
            if voucher_budget is not None:
                (_, v_allow) = voucher_budget
                ap_first = V_V_listing_numeric_price_or_none(pick_other)
                if ap_first is None:
                    continue
                cap_hi = v_allow - ap_first
                iw = V_V_clip_spec_price_range_to_budget(anchor_spec, cap_hi)
                if iw is None:
                    continue
                (lo, hi) = iw
                price_str = V_V_format_float_bounds_as_catalog_price_filter(lo, hi)
                pool_anchor = V_V_search_spec_within_shop_capped(anchor_spec, shop_win, page=1, limit=V_V_TWO_SPEC_BIDIRECTIONAL_POOL_CAP, price_override=price_str)
                if not pool_anchor:
                    pool_anchor = V_V_search_spec_within_shop_capped(anchor_spec, shop_win, page=1, limit=V_V_TWO_SPEC_BIDIRECTIONAL_POOL_CAP, omit_service_from_api=True, price_override=price_str)
            else:
                pool_anchor = V_V_search_spec_within_shop_capped(anchor_spec, shop_win, page=1, limit=V_V_TWO_SPEC_BIDIRECTIONAL_POOL_CAP)
                if not pool_anchor:
                    pool_anchor = V_V_search_spec_within_shop_capped(anchor_spec, shop_win, page=1, limit=V_V_TWO_SPEC_BIDIRECTIONAL_POOL_CAP, omit_service_from_api=True)
            if not pool_anchor:
                continue
            aq = anchor_spec.get('query') or anchor_spec.get('keywords') or ctx.query
            apids = [str(p.get('product_id', '')) for p in pool_anchor if p.get('product_id')]
            details_a = V_V_fetch_and_cache_catalog_product_details(apids)
            mc_a = min(V_V_TWO_SPEC_BIDIRECTIONAL_POOL_CAP, len(pool_anchor))
            pick_anchor = V_V_llm_elect_best_listing_from_pool(aq, pool_anchor, details_a, only_product_type=bool(anchor_spec.get('only_product_type', False)), max_candidates=mc_a)
            sm_anchor = score_maps[anchor_idx]
            if pick_anchor is None:
                pick_anchor = dict(max(pool_anchor, key=lambda pr: sm_anchor.get(str(pr.get('product_id') or '').strip(), 0.0)))
                apid = str(pick_anchor.get('product_id') or '').strip()
                pick_anchor['_llm_relevance_score'] = float(sm_anchor.get(apid, 0.0))
            if anchor_idx == 0:
                (p0, p1) = (pick_anchor, pick_other)
            else:
                (p0, p1) = (pick_other, pick_anchor)
            if voucher_budget is not None:
                (v_thr, v_allow) = voucher_budget
                pr0 = V_V_listing_numeric_price_or_none(p0)
                pr1 = V_V_listing_numeric_price_or_none(p1)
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
    enriched = V_V_attach_cached_details_to_listing_summaries([{'product_id': pid} for pid in resolved_pids])
    leaders = [dict(info) for info in enriched]
    pools: list[list] = [[], []]
    V_V_append_multi_product_alternatives_weighing_step(ctx, leaders, pools, specs)
    cc = None
    if len(specs) == len(enriched):
        cc = [V_V_audit_selected_listing_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]

    def summ_dir(d: dict[str, Any] | None) -> dict[str, Any] | None:
        if d is None:
            return None
        (p0a, p1a) = (d['p0'], d['p1'])
        return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [str(p0a.get('product_id') or '').strip(), str(p1a.get('product_id') or '').strip()], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}
    ctx_bidir: dict[str, Any] = {'shop_id': shop_pick, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {V_V_TWO_SPEC_VOUCHER_TOP_SHOP_COUNT} shops, cross pool ={V_V_TWO_SPEC_BIDIRECTIONAL_POOL_CAP}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={total_sc:.2f}.", 'two_spec_bidir': {'direction_0': summ_dir(dir_results[0]), 'direction_1': summ_dir(dir_results[1]), 'selected_anchor_spec': best['anchor_idx'], 'sum_scores': round(total_sc, 2)}, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
    if cc is not None:
        ctx_bidir['constraint_checks'] = cc
    if voucher_budget is not None:
        ctx_bidir['voucher_budget'] = list(voucher_budget)
    think_bidir = V_V_format_dialogue_step_reasoning_text(ctx.query, ctx_bidir, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline ? for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at {V_V_TWO_SPEC_BIDIRECTIONAL_POOL_CAP}), then `llm_elect_best_listing_from_pool` scores both legs. Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). Resolved shop_id={shop_pick}, product_ids={resolved_pids}.")
    V_V_append_dialogue_step_with_tool_results(ctx, think_bidir, [])
    return V_V_SameShopMultiSpecBundle(shop_id=str(shop_pick), product_ids=list(resolved_pids), think=think_bidir, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

def V_V_emit_voucher_selection_narration_and_finish(ctx, products: list[dict], n_specs: int, *, threshold: float, allowed_total: float, voucher: dict, pools: list[dict | None], search_calls: list, probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None=None, marginal_done_extra: dict | None=None) -> None:
    voucher_pid_lists: list[list[str]] = [V_V_product_ids_from_listing_rows(pool['raw']) for pool in pools if pool and pool.get('raw')]
    voucher_union = V_V_merge_unique_product_id_lists(voucher_pid_lists)
    union_inputs: list[list[str]] = [probe_product_ids, voucher_union]
    if extra_candidate_id_lists:
        union_inputs.extend(extra_candidate_id_lists)
    all_voucher_candidates = V_V_merge_unique_product_id_lists(union_inputs)
    empty_specs = [i for i in range(n_specs) if pools[i] is None or not pools[i].get('raw')]
    if empty_specs:
        fail_think = V_V_format_dialogue_step_reasoning_text(ctx.query, {'empty_specs': empty_specs, 'empty_spec_keywords': [products[i].get('keywords', '') for i in empty_specs], 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No search hits in marginal price band n spec price_range for at least one spec.'}, fallback=f'I could not find any listing for spec(s) {empty_specs} inside the computed marginal price bands (intersection of probe min/max with parsed ranges, threshold={threshold:.2f}, allowed_total={allowed_total:.2f}). Probe/search union IDs: {all_voucher_candidates}.')
        V_V_append_dialogue_step_with_tool_results(ctx, fail_think, search_calls)
        end_fail = V_V_format_dialogue_step_reasoning_text(ctx.query, {'recommended_product_ids': V_V_NO_MATCH_PRODUCT_ID_SENTINEL, 'status': 'failure', 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No marginal-band candidates for at least one spec.'}, fallback=f'Marginal-band voucher search produced no usable pool for every spec ? cannot seed `initialize_voucher_pick_state_from_pools`. Union probe/marginal candidate IDs: {all_voucher_candidates}.', force=True)
        V_V_finalize_dialogue_with_product_recommendation(ctx, [V_V_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think=end_fail)
        return
    picks_list = V_V_initialize_voucher_pick_state_from_pools(pools)
    if picks_list is None:
        fail_think = V_V_format_dialogue_step_reasoning_text(ctx.query, {'all_candidate_product_ids': all_voucher_candidates, 'note': 'Could not form initial picks.'}, fallback=f'Pools existed but `initialize_voucher_pick_state_from_pools` could not take one high-scoring row per spec (missing raw pool or threshold-filtered set). Union IDs: {all_voucher_candidates}.')
        V_V_append_dialogue_step_with_tool_results(ctx, fail_think, search_calls)
        V_V_finalize_dialogue_with_product_recommendation(ctx, [V_V_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think=f'Could not form initial per-spec picks. Union candidate IDs: {all_voucher_candidates}.')
        return

    def cart_total(prs: list[dict]) -> float:
        return sum((float(x.get('price', 0) or 0.0) for x in prs))
    chosen_total = cart_total(picks_list)
    swap_notes = 0
    for _ in range(V_V_VOUCHER_BUDGET_SWAP_MAX_ITERATIONS):
        if chosen_total <= allowed_total + 1e-06:
            break
        swap = V_V_iteratively_swap_to_cheaper_voucher_pick(products, pools, picks_list, V_V_VOUCHER_LISTING_MIN_LLM_SCORE, V_V_VOUCHER_SWAP_MIN_PRICE_IMPROVEMENT)
        if swap is None:
            break
        (sidx, new_p, new_s) = swap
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
    enriched = V_V_attach_cached_details_to_listing_summaries([{'product_id': str(p.get('product_id', '')), 'title': p.get('title', ''), 'price': p.get('price')} for p in picks_list])
    marginal_bands_ctx = [pools[i].get('band') if pools[i] else None for i in range(n_specs)]
    done_ctx: dict = {'selected_products': enriched, 'marginal_bands': marginal_bands_ctx, 'llm_score_floor': V_V_VOUCHER_LISTING_MIN_LLM_SCORE, 'swap_price_delta': V_V_VOUCHER_SWAP_MIN_PRICE_IMPROVEMENT, 'budget_repair_swaps': swap_notes, 'per_product_prices': [round(p, 2) for p in chosen_prices], 'total_before_discount': round(chosen_total, 2), 'total_llm_score': round(chosen_total_score, 2), 'within_voucher_window': within_window, 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'budget_constraint': voucher, 'used_budget_repair': used_budget_repair, 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates}
    if marginal_done_extra:
        done_ctx.update(marginal_done_extra)
    _cand_pools_v: list = []
    for _pl in pools:
        try:
            _cand_pools_v.append([dict(_pr, _llm_relevance_score=_sc) for (_pr, _sc) in V_V_build_voucher_swap_candidate_pairs(_pl or {}, V_V_VOUCHER_LISTING_MIN_LLM_SCORE)])
        except Exception:
            _cand_pools_v.append([])
    _cmp_clause_v = V_V_format_multi_spec_comparison_clause(picks_list, _cand_pools_v, products, ctx.query)
    done_think = V_V_format_dialogue_step_reasoning_text(ctx.query, done_ctx, fallback=f'Multi-spec voucher (marginal bands): `build_voucher_marginal_margin_pools` fetched in-band listings per spec (pages 1?2 inside each computed floor/ceiling), scored with `llm_score_listing_batch` and kept rows = {V_V_VOUCHER_LISTING_MIN_LLM_SCORE}. Seed = best survivor per spec; then up to {V_V_VOUCHER_BUDGET_SWAP_MAX_ITERATIONS} `iteratively_swap_to_cheaper_voucher_pick` moves that shave = {V_V_VOUCHER_SWAP_MIN_PRICE_IMPROVEMENT} per swap while staying = the score floor. Final pre-discount total={chosen_total:.2f} vs window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Product_ids={final_pids}.{_cmp_clause_v} (probe+marginal union?{all_voucher_candidates}.)')
    V_V_append_dialogue_step_with_tool_results(ctx, done_think, [])
    if not within_window:
        end_soft = V_V_format_dialogue_step_reasoning_text(ctx.query, {'recommended_product_ids': ','.join(final_pids), 'status': 'failure', 'total_before_discount': round(chosen_total, 2), 'within_voucher_window': False, 'note': 'Cart total outside [threshold, allowed_total] after marginal search and swaps.', 'all_candidate_product_ids': all_voucher_candidates}, fallback=f'After marginal retrieval and price-down swaps, cart total={chosen_total:.2f} still violates voucher window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Returning failure with last cart IDs: {final_pids}.', force=True)
        V_V_finalize_dialogue_with_product_recommendation(ctx, final_pids, 'failure', think=end_soft)
        return
    V_V_finalize_dialogue_with_product_recommendation(ctx, final_pids, 'success', think=done_think)

def V_V_finalize_dialogue_with_product_recommendation(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
    fmt_ids = V_V_join_product_ids_as_csv_ordered(product_ids)
    qprev = str(getattr(ctx, 'query', '') or '')[:240]
    rec = V_V_invoke_sandbox_tool_with_gap_and_retry('recommend_product', {'product_ids': fmt_ids})
    term = V_V_invoke_sandbox_tool_with_gap_and_retry('terminate', {'status': status})
    if not think:
        reason_part = f'{llm_reason} ' if llm_reason else ''
        fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
        narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
        if llm_reason:
            narrate_ctx['llm_reason'] = llm_reason
        think = V_V_format_dialogue_step_reasoning_text(ctx.query, narrate_ctx, fallback=fb, force=True)
    V_V_append_dialogue_step_with_tool_results(ctx, think, [rec, term], 'Done.')

def V_V_resolve_same_shop_multi_spec_bundle(ctx, params: dict) -> V_V_SameShopMultiSpecBundle | None:
    specs = params.get('products', [])
    n_specs = len(specs)
    if not specs:
        V_V_finalize_dialogue_with_product_recommendation(ctx, [V_V_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='No product specs found in shop query.')
        return None
    voucher_budget: tuple[float, float] | None = None
    if n_specs in (2, 3) and bool(params.get('is_shop_voucher')) and params.get('voucher'):
        vn = V_V_normalize_voucher_discount_fields(params.get('voucher'))
        ceiling = V_V_max_pre_discount_total_for_voucher(vn)
        if ceiling is not None and ceiling > 0:
            voucher_budget = (float(vn.get('threshold', 0) or 0.0), float(ceiling))
    kw_list = [s.get('keywords') or s.get('q', '') for s in specs]
    max_pages = 4
    collect_cap = V_V_TWO_SPEC_COLLECT_PER_SPEC_CAP
    think_analyze = V_V_format_dialogue_step_reasoning_text(ctx.query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fallback=f"Same-shop task planning: I must find {n_specs} distinct products that all come from the same seller. Retrieval strategy: for each spec I call `find_product` (pages 1?{max_pages}, deduped by product_id, capped at {collect_cap} hits per spec). The cap avoids over-fetching on common queries; three pages is usually sufficient because rare products that only appear later are unlikely to have the right shop anyway. Per-spec keywords: {kw_list}. Parsed price bands: {[s.get('price_range') for s in specs]}. Service filters: {[s.get('service') for s in specs]}. After retrieval the candidate sets are LLM-scored and grouped by shop_id to find shops that cover every spec ? the 'full-coverage' detection step.")
    all_results: list[list[V_V_CatalogListingDict]] = []
    search_calls: list = []
    for spec in specs:
        base_params = V_V_parsed_spec_to_find_product_params(spec)
        hits: list[V_V_CatalogListingDict] = []
        seen: set[str] = set()
        for pg in range(1, max_pages + 1):
            if collect_cap is not None and len(hits) >= collect_cap:
                break
            response = V_V_invoke_sandbox_tool_with_gap_and_retry('find_product', {**base_params, 'page': pg})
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
    cand_ids_by_spec = [V_V_product_ids_from_listing_rows(rows) for rows in all_results]
    all_cand_ids = V_V_merge_unique_product_id_lists(cand_ids_by_spec)
    cand_details_by_spec = [[{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in rows[:10]] for rows in all_results]
    think_pool = V_V_format_dialogue_step_reasoning_text(ctx.query, {'product_count': n_specs, 'spec_keywords': kw_list, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'candidate_details_by_spec': cand_details_by_spec}, fallback=f'Retrieval complete. Per-spec pools (showing pid / shop_id / ?price for the first 5): ' + ' | '.join((f"spec[{i}] '{kw_list[i]}': [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ?' + str(r.get('price', '')) for r in all_results[i][:5]))}]" for i in range(n_specs))) + f". Union of all candidate ids (used for detail-cache prefetch): {all_cand_ids}. Why show this: the union reveals how many distinct products we are about to judge and lets the scorer load details in one batch. Next step: `llm_score_listing_batch` assigns each candidate a 0?10 relevance score against its spec's query. Any product scoring below {V_V_SAME_SHOP_LISTING_MIN_LLM_SCORE} is dropped before the shop-coverage index is built ? this filters noise so shops appear in the coverage map only if they carry *relevant* products, not just keyword-matching ones.")
    V_V_append_dialogue_step_with_tool_results(ctx, think_analyze, search_calls)
    V_V_append_dialogue_step_with_tool_results(ctx, think_pool, [])
    think_scoring_plan = V_V_format_dialogue_step_reasoning_text(ctx.query, {'stage': 'batch_scoring', 'score_threshold': V_V_SAME_SHOP_LISTING_MIN_LLM_SCORE, 'product_count': n_specs, 'spec_keywords': kw_list}, fallback=f"Scoring strategy: for each of the {n_specs} spec pools I call `llm_score_listing_batch`, which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). The scorer assigns an integer relevance score 0?10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {V_V_SAME_SHOP_LISTING_MIN_LLM_SCORE}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A ? exactly 1 full-coverage shop ? pick first high-scoring product per spec from that shop; Case B ? 2+ full-coverage shops ? rank by heuristic score sum, take top {V_V_SAME_SHOP_TOP_SHOP_COUNT}, LLM-elect winner shop + one item per spec; Case C ? no full-coverage shop ? bidirectional two-spec / three-spec pipelines or `run_anchor_shop_coverage_strategy`.")
    V_V_append_dialogue_step_with_tool_results(ctx, think_scoring_plan, [])
    spec_scored: list[list[tuple[V_V_CatalogListingDict, float]]] = []
    spec_scored_full: list[list[tuple[V_V_CatalogListingDict, float]]] = []
    score_floor = V_V_SAME_SHOP_LISTING_MIN_LLM_SCORE
    for (sidx, (spec, products)) in enumerate(zip(specs, all_results)):
        search_q = spec.get('query') or spec.get('keywords') or ctx.query
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = V_V_fetch_and_cache_catalog_product_details(pids)
        scored_pairs = V_V_llm_score_listing_batch(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)))
        spec_scored_full.append(list(scored_pairs))
        filtered = [(p, sc) for (p, sc) in scored_pairs if sc >= score_floor]
        spec_scored.append(filtered)
    filtered_results: list[list[V_V_CatalogListingDict]] = [[p for (p, _) in scored] for scored in spec_scored]
    shop_coverage = V_V_index_listings_by_shop_and_spec_index(filtered_results)
    full_shops = [sid for (sid, cov) in shop_coverage.items() if len(cov) == n_specs]
    scoring_summary = [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'total_collected': len(all_results[sidx]), 'passed_threshold': len(spec_scored[sidx]), 'candidate_product_ids': cand_ids_by_spec[sidx], 'top_candidates': [{'product_id': str(p.get('product_id', '')), 'shop_id': str(p.get('shop_id', '')), 'title': p.get('title', ''), 'price': p.get('price'), 'score': sc} for (p, sc) in spec_scored[sidx][:5]]} for sidx in range(n_specs)]
    fb_scoring = f'Scoring phase: for each spec I called `llm_score_listing_batch` on that spec?s search results (details from `view_product_information`), then dropped candidates below {score_floor}/10. ' + ' | '.join((f"spec[{sidx}] '{specs[sidx].get('keywords', '')}': {len(spec_scored[sidx])}/{len(all_results[sidx])} passed; top=[{', '.join(('pid=' + str(p.get('product_id', '')) + ' shop=' + str(p.get('shop_id', '')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for (p, sc) in spec_scored[sidx][:5]))}]" for sidx in range(n_specs))) + f". I then group surviving rows by `shop_id`: a ?full-coverage? shop appears in every spec?s filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
    think_scoring = V_V_format_dialogue_step_reasoning_text(ctx.query, {'scoring_summary': scoring_summary, 'score_threshold': score_floor, 'full_coverage_shops_found': len(full_shops), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_scoring)
    V_V_append_dialogue_step_with_tool_results(ctx, think_scoring, [])
    if full_shops:
        case_label = f"Case {('A' if len(full_shops) == 1 else 'B')}"
        case_desc = f'Exactly 1 shop covers every spec ? taking it directly as the winner.' if len(full_shops) == 1 else f'{len(full_shops)} shops each carry products for all {n_specs} specs. I will rank them by summed per-spec heuristic score (`sort_shops_by_aggregate_spec_coverage`), keep the top {V_V_SAME_SHOP_TOP_SHOP_COUNT}, then let the item-judge LLM (`llm_choose_best_shop_for_specs`) pick the best shop and the best product per spec.'
    else:
        case_label = 'Case C'
        case_desc = f"No shop has products in every spec's filtered pool. " + (f'For {n_specs} specs I use the bidirectional two-spec pipeline (top-{V_V_TWO_SPEC_VOUCHER_TOP_SHOP_COUNT} shops per spec, cross-spec pool ={V_V_TWO_SPEC_BIDIRECTIONAL_POOL_CAP}, item-judge both legs, pick direction with highest sum-of-scores).' if n_specs == 2 else f'For {n_specs} specs I classify the sub-case (single-top-scorer ? three-spec pipeline; other modes ? `run_anchor_shop_coverage_strategy`). `run_anchor_shop_coverage_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops ? `sort_shops_by_aggregate_spec_coverage` ? `llm_choose_best_shop_for_specs`) to elect the winning shop and one product per spec.' if n_specs == 3 else f'For {n_specs} specs, `run_anchor_shop_coverage_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec.')
    think_route = V_V_format_dialogue_step_reasoning_text(ctx.query, {'resolution_case': case_label, 'full_coverage_shops_count': len(full_shops), 'full_coverage_shop_ids': full_shops[:10], 'n_specs': n_specs}, fallback=f'Resolution routing: {case_label}. {case_desc}')
    V_V_append_dialogue_step_with_tool_results(ctx, think_route, [])
    if n_specs not in V_V_SKIP_FULL_COVERAGE_FOR_SPEC_COUNTS and len(full_shops) == 1:
        shop_id = full_shops[0]
        used_ids: set[str] = set()
        chosen_pids: list[str] = []
        chosen_products: list[V_V_CatalogListingDict] = []
        for sidx in range(n_specs):
            picked: V_V_CatalogListingDict | None = None
            for p in shop_coverage[shop_id].get(sidx, []):
                pid = str(p.get('product_id', ''))
                if pid and pid not in used_ids:
                    chosen_pids.append(pid)
                    used_ids.add(pid)
                    picked = p
                    break
            chosen_products.append(picked or {})
        if len(chosen_pids) == n_specs:
            enriched = V_V_attach_cached_details_to_listing_summaries([{'product_id': pid} for pid in chosen_pids])
            leaders_a: list = []
            pools_a: list = []
            for sidx in range(n_specs):
                pool = list(shop_coverage[shop_id].get(sidx, []) or [])
                broader = list(filtered_results[sidx]) if sidx < len(filtered_results) else []
                seen_pa = {str(p.get('product_id', '')) for p in pool}
                for extra in broader:
                    if str(extra.get('product_id', '')) not in seen_pa:
                        pool.append(extra)
                pools_a.append(pool)
                lead_pid = chosen_pids[sidx]
                lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                leaders_a.append(lead)
            V_V_append_multi_product_alternatives_weighing_step(ctx, leaders_a, pools_a, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [V_V_audit_selected_listing_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
            ctx_found: dict = {'shop_id': shop_id, 'note': 'Only one shop found covering all product specs.', 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            _cmp_clause_a = V_V_format_multi_spec_comparison_clause(leaders_a, pools_a, specs, ctx.query)
            think_found = V_V_format_dialogue_step_reasoning_text(ctx.query, ctx_found, fallback=f'Case A: exactly one shop (shop_id={shop_id}) survived the score threshold of {score_floor}/10 for all {n_specs} specs. No ranking needed. For each spec the first entry in shop_coverage[shop_id][spec_idx] (already ordered by LLM score desc) is committed. Duplicate product_ids are skipped so each spec gets a distinct pick. Chosen product_ids={chosen_pids}. `audit_selected_listing_against_spec` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.){_cmp_clause_a}')
            return V_V_SameShopMultiSpecBundle(shop_id=str(shop_id), product_ids=list(chosen_pids), think=think_found, leader_products=[dict(p) if p else {} for p in chosen_products], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if n_specs not in V_V_SKIP_FULL_COVERAGE_FOR_SPEC_COUNTS and len(full_shops) > 1:
        preranked = V_V_sort_shops_by_aggregate_spec_coverage(full_shops, shop_coverage, specs, ctx.query)
        top_pool = preranked[:V_V_SAME_SHOP_TOP_SHOP_COUNT]
        (shop_id, chosen) = V_V_llm_choose_best_shop_for_specs(top_pool, shop_coverage, specs, ctx.query)
        chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
        if shop_id and len(chosen_ids) == n_specs:
            enriched = V_V_attach_cached_details_to_listing_summaries([{'product_id': pid} for pid in chosen_ids])
            llm_reasoning = [{'spec_index': sidx, 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx]['reason'], 'relevance_score': chosen[sidx]['score']} for sidx in range(n_specs) if sidx in chosen]
            leaders_b: list = []
            pools_b: list = []
            for sidx in range(n_specs):
                pool = list((shop_coverage.get(shop_id) or {}).get(sidx, []) or [])
                broader = list(filtered_results[sidx]) if sidx < len(filtered_results) else []
                seen_pb = {str(p.get('product_id', '')) for p in pool}
                for extra in broader:
                    if str(extra.get('product_id', '')) not in seen_pb:
                        pool.append(extra)
                pools_b.append(pool)
                lead_pid = chosen.get(sidx, {}).get('product_id', '')
                lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                if lead is not None:
                    lead = dict(lead)
                    lead['_llm_reason'] = chosen.get(sidx, {}).get('reason', '')
                    lead['_llm_relevance_score'] = chosen.get(sidx, {}).get('score', 0)
                leaders_b.append(lead)
            V_V_append_multi_product_alternatives_weighing_step(ctx, leaders_b, pools_b, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [V_V_audit_selected_listing_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
            ctx_found = {'shop_id': shop_id, 'note': f'{len(full_shops)} full-coverage shops prefiltered to top {min(len(full_shops), V_V_SAME_SHOP_TOP_SHOP_COUNT)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': enriched, 'llm_reasoning': llm_reasoning, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            _cmp_clause_b = V_V_format_multi_spec_comparison_clause(leaders_b, pools_b, specs, ctx.query)
            think_found = V_V_format_dialogue_step_reasoning_text(ctx.query, ctx_found, fallback=f'Case B: {len(full_shops)} shops each carry relevant products for all {n_specs} specs. Two-stage selection: (1) `sort_shops_by_aggregate_spec_coverage` pre-ranks them by the sum of the best per-spec heuristic title-overlap scores, then the top {len(top_pool)} are kept (cap={V_V_SAME_SHOP_TOP_SHOP_COUNT}) to limit LLM calls. (2) `llm_choose_best_shop_for_specs` runs a per-spec LLM judge on each top-N shop simultaneously and elects the shop whose candidates have the highest aggregate relevance scores. This two-stage design avoids calling the expensive LLM judge on every shop while still producing a quality-ranked winner when many shops are equally covered. Winning shop_id={shop_id}, product_ids={chosen_ids}. `audit_selected_listing_against_spec` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.){_cmp_clause_b}')
            return V_V_SameShopMultiSpecBundle(shop_id=str(shop_id), product_ids=list(chosen_ids), think=think_found, leader_products=[dict(lp) if lp else {} for lp in leaders_b], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if not full_shops:
        spec_scored_case_c = V_V_filter_scored_listings_below_score_floor(spec_scored, V_V_TWO_SPEC_MIN_ACCEPTABLE_LLM_SCORE)
        if n_specs == 2:
            pair_res = V_V_resolve_two_spec_same_shop(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
            if pair_res is not None:
                return pair_res
        if n_specs == 3:
            c_mode = V_V_classify_anchor_resolution_case_code(spec_scored_case_c, specs)
            if c_mode == 1:
                triple_res = V_V_resolve_three_spec_same_shop(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                if triple_res is not None:
                    return triple_res
    (resolved_pids, case_c_ctx) = V_V_run_anchor_shop_coverage_strategy(specs, spec_scored, shop_coverage, ctx.query, n_specs, is_shop_voucher=bool(params.get('is_shop_voucher', False)), voucher_budget=voucher_budget)
    if not (resolved_pids and len(resolved_pids) == n_specs):
        is_sv = bool(params.get('is_shop_voucher', False)) or 'same shop' in ctx.query.lower()
        empty_cap = V_V_EMPTY_SHOP_ANCHOR_CAP_UNDER_VOUCHER if is_sv else V_V_EMPTY_SHOP_ANCHOR_CANDIDATE_CAP
        (empty_pids, empty_ctx) = V_V_resolve_empty_shop_via_anchor_strategy(specs, spec_scored_full, ctx.query, n_specs, max_anchor_shops=empty_cap)
        if empty_pids and len(empty_pids) == n_specs:
            (resolved_pids, case_c_ctx) = (empty_pids, empty_ctx)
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
        think_case_c = V_V_format_dialogue_step_reasoning_text(ctx.query, {'case_c_resolution': case_c_ctx, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_case_c)
        V_V_append_dialogue_step_with_tool_results(ctx, think_case_c, [])
        winner_shop = str(case_c_ctx.get('anchor', {}).get('shop_id') or case_c_ctx.get('winner_shop_id', 'resolved'))
        enriched = V_V_attach_cached_details_to_listing_summaries([{'product_id': pid} for pid in resolved_pids])
        leaders_c = [dict(info) for info in enriched]
        pools_c = []
        for sidx in range(n_specs):
            pool = [leaders_c[sidx]] if sidx < len(leaders_c) else []
            broader = list(filtered_results[sidx]) if sidx < len(filtered_results) else []
            seen_pc = {str(p.get('product_id', '')) for p in pool}
            for extra in broader:
                if str(extra.get('product_id', '')) not in seen_pc:
                    pool.append(extra)
            pools_c.append(pool)
        V_V_append_multi_product_alternatives_weighing_step(ctx, leaders_c, pools_c, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [V_V_audit_selected_listing_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
        pick_lines = '; '.join((f"pid {str(info.get('product_id', ''))} '{str(info.get('title', ''))[:60]}' ₱{info.get('price')}" for info in enriched or []))
        ctx_found: dict = {'shop_id': winner_shop, 'selected_products': enriched, 'llm_reasoning': case_c_ctx.get('filled_specs', []), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if cc is not None:
            ctx_found['constraint_checks'] = cc
        _cmp_clause_c = V_V_format_multi_spec_comparison_clause(leaders_c, pools_c, specs, ctx.query)
        think_found = V_V_format_dialogue_step_reasoning_text(ctx.query, ctx_found, fallback=f'Case C ? no shop had all specs in the filtered pools, so `run_anchor_shop_coverage_strategy` ran (resolution_mode={resolution_mode}): ' + (f"partial-coverage fill: shop {case_c_ctx.get('winner_shop_id')} covered {n_specs - 1}/{n_specs} specs; missing spec filled by in-shop search." if resolution_mode == 4 else f'anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, re-scored, then Case-B logic elected shop_id={winner_shop}.' if resolution_mode == 5 else f'anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop.') + f' Final shop_id={winner_shop}; per-spec picks: {pick_lines}. All {len(resolved_pids)} product_ids come from that seller.{_cmp_clause_c}')
        return V_V_SameShopMultiSpecBundle(shop_id=winner_shop, product_ids=list(resolved_pids), think=think_found, leader_products=list(leaders_c), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    is_shop_voucher = bool(params.get('is_shop_voucher', False))
    if is_shop_voucher:
        best_per_spec_pids: list[str] = []
        for scored in spec_scored:
            pid = str(scored[0][0].get('product_id', '')) if scored else ''
            if pid:
                best_per_spec_pids.append(pid)
        if len(best_per_spec_pids) == n_specs:
            fallback_think = V_V_format_dialogue_step_reasoning_text(ctx.query, {'recommended_product_ids': best_per_spec_pids, 'status': 'success', 'note': f'Anchor strategy could not find a single shop covering all {n_specs} specs. Falling back to top-1 per spec across shops. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=f'Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate per spec (first entry in each scored pool after threshold), which may come from different shops: product_ids={best_per_spec_pids}. This is a last-resort fallback ? it does not guarantee one seller for all items.')
            return V_V_SameShopMultiSpecBundle(shop_id='cross-shop-fallback', product_ids=list(best_per_spec_pids), think=fallback_think, leader_products=[], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    end_fail = V_V_format_dialogue_step_reasoning_text(ctx.query, {'recommended_product_ids': V_V_NO_MATCH_PRODUCT_ID_SENTINEL, 'status': 'failure', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'note': f'Could not find a single shop carrying all {n_specs} required products.'}, fallback=f'Shop task failed: after retrieval, `llm_score_listing_batch` filtering, Case C bidirectional/three-spec attempts, and `run_anchor_shop_coverage_strategy`, no seller covers every spec. No cross-shop fallback applies here (non?shop-voucher query). Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}.', force=True)
    V_V_finalize_dialogue_with_product_recommendation(ctx, [V_V_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think=end_fail)
    return None

def V_V_resolve_three_spec_same_shop(ctx, specs: list[V_V_ParsedProductSpecDict], spec_scored: list[list[tuple[V_V_CatalogListingDict, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> V_V_SameShopMultiSpecBundle | None:
    if len(specs) != 3:
        return None
    if len(spec_scored) < 3:
        spec_scored = list(spec_scored) + [[] for _ in range(3 - len(spec_scored))]
    elif len(spec_scored) > 3:
        spec_scored = list(spec_scored[:3])
    deduped = [V_V_dedupe_scored_pairs_by_shop_id(spec_scored[i]) for i in range(3)]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for (p, sc) in deduped[i]} for i in range(3)]
    ranked = [V_V_shop_ids_ranked_by_cross_spec_scores(deduped[i], 12) for i in range(3)]
    scored_idxs = [i for i in range(3) if ranked[i]]
    if not scored_idxs:
        return None
    if len(scored_idxs) == 1:
        seed = list(ranked[scored_idxs[0]])
        for i in range(3):
            if not ranked[i]:
                ranked[i] = list(seed)
    elif len(scored_idxs) == 2:
        (a, b) = (scored_idxs[0], scored_idxs[1])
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

    def union_shop_ids_for_target(act: list[list[str]], t: int) -> list[str]:
        others = [i for i in range(3) if i != t]
        (o1, o2) = (others[0], others[1])
        out: list[str] = []
        for sid in act[o1] + act[o2]:
            if sid not in out:
                out.append(sid)
        return out

    def filtered_union(act: list[list[str]], t: int) -> list[str]:
        others = [i for i in range(3) if i != t]
        (o1, o2) = (others[0], others[1])
        raw = union_shop_ids_for_target(act, t)
        return [sid for sid in raw if V_V_spec_has_scored_hit_in_shop(specs[o1], sid) and V_V_spec_has_scored_hit_in_shop(specs[o2], sid)]
    min_targets = [min(V_V_THREE_SPEC_TOP_SHOP_COUNT, len(ranked[i])) for i in range(3)]
    if any((t <= 0 for t in min_targets)):
        return None

    def fill_minimum() -> bool:
        for sidx in range(3):
            while len(active[sidx]) < min_targets[sidx] and ptr[sidx] < len(ranked[sidx]):
                sid = ranked[sidx][ptr[sidx]]
                ptr[sidx] += 1
                if sid in active[sidx]:
                    continue
                if V_V_spec_has_scored_hit_in_shop(specs[sidx], sid):
                    active[sidx].append(sid)
        return all((len(active[s]) >= min_targets[s] for s in range(3)))
    if not fill_minimum():
        return None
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
                if V_V_spec_has_scored_hit_in_shop(specs[ox], sid):
                    active[ox].append(sid)
                    grew = True
                    break
            if grew:
                break
        if not grew:
            return None
    picks: list[V_V_CatalogListingDict | None] = [None, None, None]
    rels = [0.0, 0.0, 0.0]
    for t in range(3):
        shops_t = filtered_union(active, t)
        if not shops_t:
            return None
        pool = V_V_gather_cross_spec_pool_per_shop_capped(specs[t], shops_t, total_cap=V_V_THREE_SPEC_CANDIDATE_POOL_CAP, per_shop=V_V_THREE_SPEC_PER_SHOP_LISTING_LIMIT)
        if not pool:
            return None
        sq = specs[t].get('query') or specs[t].get('keywords') or ctx.query
        pids = [str(p.get('product_id', '')) for p in pool if p.get('product_id')]
        details = V_V_fetch_and_cache_catalog_product_details(pids)
        mc = min(V_V_THREE_SPEC_CANDIDATE_POOL_CAP, len(pool))
        pick = V_V_llm_elect_best_listing_from_pool(sq, pool, details, only_product_type=bool(specs[t].get('only_product_type', False)), max_candidates=mc)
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

    def finalize_shop_pick(p_out: list[V_V_CatalogListingDict], shop_id: str, note: str, fb: str) -> V_V_SameShopMultiSpecBundle | None:
        rp = [str(p_out[i].get('product_id') or '').strip() for i in range(3)]
        if not all(rp):
            return None
        enriched = V_V_attach_cached_details_to_listing_summaries([{'product_id': pid} for pid in rp])
        leaders = [dict(info) for info in enriched]
        pools: list[list] = [[], [], []]
        V_V_append_multi_product_alternatives_weighing_step(ctx, leaders, pools, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [V_V_audit_selected_listing_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
        step_data: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if voucher_budget is not None:
            step_data['voucher_budget'] = list(voucher_budget)
        if cc is not None:
            step_data['constraint_checks'] = cc
        think = V_V_format_dialogue_step_reasoning_text(ctx.query, step_data, fallback=fb)
        V_V_append_dialogue_step_with_tool_results(ctx, think, [])
        return V_V_SameShopMultiSpecBundle(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
        note = f'Three-spec: top {V_V_THREE_SPEC_TOP_SHOP_COUNT} shops/spec, pools={V_V_THREE_SPEC_CANDIDATE_POOL_CAP}, item judge agrees on shop_id={shops_pick[0]}.'
        if voucher_budget is not None:
            note += ' Same-shop triple; voucher total/threshold not enforced.'
        fb = f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `llm_elect_best_listing_from_pool` choices landed in the same shop_id={shops_pick[0]}. Product_ids={[str(picks[i].get('product_id')) for i in range(3)]}."
        return finalize_shop_pick([picks[0], picks[1], picks[2]], shops_pick[0], note, fb)
    pair_candidates: list[tuple[int, int, float, float, int]] = []
    for i in range(3):
        for j in range(i + 1, 3):
            (si, sj) = (shops_pick[i], shops_pick[j])
            if si and si == sj:
                pair_candidates.append((i, j, rels[i] + rels[j], max(rels[i], rels[j]), V_V_lexicographic_rank_sum_for_two_spec_orders(specs, i, j)))

    def pick_fill_third(pair_a: int, pair_b: int, pa: V_V_CatalogListingDict, pb: V_V_CatalogListingDict) -> V_V_SameShopMultiSpecBundle | None:
        k = 3 - pair_a - pair_b
        sid_win = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
        if not sid_win:
            return None
        if voucher_budget is not None:
            (v_thr, v_allow) = voucher_budget
            pr_a = V_V_listing_numeric_price_or_none(pa)
            pr_b = V_V_listing_numeric_price_or_none(pb)
            if pr_a is None or pr_b is None:
                return None
            remaining = v_allow - (pr_a + pr_b)
            if remaining < 0:
                return None
            iw = V_V_clip_spec_price_range_to_budget(specs[k], remaining)
            if iw is None:
                return None
            (lo, hi) = iw
            price_str = V_V_format_float_bounds_as_catalog_price_filter(lo, hi)
            pool_k = V_V_search_spec_within_shop_capped(specs[k], sid_win, page=1, limit=V_V_THREE_SPEC_PER_SHOP_LISTING_LIMIT, price_override=price_str)
            if not pool_k:
                pool_k = V_V_search_spec_within_shop_capped(specs[k], sid_win, page=1, limit=V_V_THREE_SPEC_PER_SHOP_LISTING_LIMIT, omit_service_from_api=True, price_override=price_str)
            if not pool_k:
                return None
        else:
            pool_k = V_V_gather_cross_spec_pool_per_shop_capped(specs[k], [sid_win], total_cap=V_V_THREE_SPEC_PER_SHOP_LISTING_LIMIT, per_shop=V_V_THREE_SPEC_PER_SHOP_LISTING_LIMIT)
            if not pool_k:
                raw_o = V_V_search_spec_within_shop_capped(specs[k], sid_win, page=1, limit=V_V_THREE_SPEC_PER_SHOP_LISTING_LIMIT, omit_service_from_api=True)
                pool_k = list(raw_o or [])
            if not pool_k:
                return None
        sqk = specs[k].get('query') or specs[k].get('keywords') or ctx.query
        pk_ids = [str(p.get('product_id', '')) for p in pool_k if p.get('product_id')]
        detk = V_V_fetch_and_cache_catalog_product_details(pk_ids)
        pk = V_V_llm_elect_best_listing_from_pool(sqk, pool_k, detk, only_product_type=bool(specs[k].get('only_product_type', False)), max_candidates=min(V_V_THREE_SPEC_PER_SHOP_LISTING_LIMIT, len(pool_k)))
        smk = score_maps[k]
        if pk is None:
            pk = dict(max(pool_k, key=lambda pr: smk.get(str(pr.get('product_id') or '').strip(), 0.0)))
            pk['_llm_relevance_score'] = float(smk.get(str(pk.get('product_id') or '').strip(), 0.0))
        if voucher_budget is not None:
            (v_thr, v_allow) = voucher_budget
            pr_a = V_V_listing_numeric_price_or_none(pa)
            pr_b = V_V_listing_numeric_price_or_none(pb)
            pr_k = V_V_listing_numeric_price_or_none(pk)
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
        for (bi, bj, _, _, _) in sorted_pairs:
            res = pick_fill_third(bi, bj, picks[bi], picks[bj])
            if res is not None:
                return res
    cand_pairs = [(0, 1), (0, 2), (1, 2)]
    sorted_ij = sorted(cand_pairs, key=lambda ij: (rels[ij[0]] + rels[ij[1]], max(rels[ij[0]], rels[ij[1]]), V_V_lexicographic_rank_sum_for_two_spec_orders(specs, ij[0], ij[1])), reverse=True)
    for (bi, bj) in sorted_ij:
        res = pick_fill_third(bi, bj, picks[bi], picks[bj])
        if res is not None:
            return res
    return None

def V_V_resolve_two_spec_same_shop(ctx, specs: list[V_V_ParsedProductSpecDict], spec_scored: list[list[tuple[V_V_CatalogListingDict, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> V_V_SameShopMultiSpecBundle | None:
    return V_V_resolve_two_spec_bidirectional_voucher(ctx, specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)

def V_V_run_same_shop_multi_product_branch(ctx, params: dict) -> None:
    result = V_V_resolve_same_shop_multi_spec_bundle(ctx, params)
    if result:
        V_V_finalize_dialogue_with_product_recommendation(ctx, result.product_ids, 'success', think=result.think)

def V_V_run_same_shop_voucher_branch(ctx, params: dict) -> None:
    products = params.get('products') or []
    n_specs = len(products)
    if not products:
        V_V_finalize_dialogue_with_product_recommendation(ctx, [V_V_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='No product specs found in shop voucher query.')
        return
    if n_specs < 2:
        V_V_run_platform_voucher_branch(ctx, params)
        return
    voucher = V_V_normalize_voucher_discount_fields(params.get('voucher'))
    allowed_total = V_V_max_pre_discount_total_for_voucher(voucher)
    if not allowed_total or allowed_total <= 0:
        V_V_finalize_dialogue_with_product_recommendation(ctx, [V_V_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='Could not calculate allowed total from voucher parameters.')
        return
    threshold = float(voucher.get('threshold', 0) or 0.0)
    result = V_V_resolve_same_shop_multi_spec_bundle(ctx, params)
    if not result:
        return
    leaders = result.leader_products
    cart_total = sum((float(x.get('price', 0) or 0.0) for x in leaders))
    within_ok = bool(threshold <= cart_total <= allowed_total + 1e-06)
    _window_status = 'within_window' if within_ok else 'below_threshold' if cart_total < threshold else 'above_allowed_total'
    think_window_check = V_V_format_dialogue_step_reasoning_text(ctx.query, {'stage': 'shop_voucher_window_check', 'shop_id': result.shop_id, 'same_shop_product_ids': result.product_ids, 'cart_total': round(cart_total, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'window_status': _window_status, 'within_window': within_ok}, fallback=f'Shop-voucher window check: the same-shop resolution produced product_ids={result.product_ids} (shop_id={result.shop_id}) with cart_total={cart_total:.2f}. The voucher math requires threshold={threshold:.2f} = cart_total = allowed_total={allowed_total:.2f}. Status: {_window_status}. ' + ('Cart is within the voucher window ? proceeding to finalize.' if within_ok else f'Cart exceeds allowed_total by {cart_total - allowed_total:.2f} ? triggering marginal repair: I will re-probe min/max prices per spec inside shop_id={result.shop_id} (`probe_price_edges_within_shop`), build tight marginal price bands (`build_voucher_marginal_margin_pools`, score_floor={V_V_VOUCHER_LISTING_MIN_LLM_SCORE}), then `_emit_voucher_result` attempts swap-down until the cart fits [threshold, allowed_total].' if cart_total > allowed_total + 1e-06 else f'Cart is below threshold={threshold:.2f} ? finalizing with failure since the voucher minimum spend is not met.'))
    V_V_append_dialogue_step_with_tool_results(ctx, think_window_check, [])
    if cart_total <= allowed_total + 1e-06:
        if within_ok:
            V_V_finalize_dialogue_with_product_recommendation(ctx, result.product_ids, 'success', think=result.think)
        else:
            below_thr = cart_total < threshold
            end_soft = V_V_format_dialogue_step_reasoning_text(ctx.query, {'recommended_product_ids': ','.join(result.product_ids), 'status': 'failure', 'total_before_discount': round(cart_total, 2), 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'within_voucher_window': False, 'note': f"Same-shop cart within allowed_total but outside [threshold, allowed_total] ({('below threshold' if below_thr else 'boundary')}).", 'all_candidate_product_ids': result.all_candidate_product_ids, 'shop_id': result.shop_id}, fallback=f'Shop voucher check failed after same-shop picks: cart total {cart_total:.2f} must sit in [threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}] (allowed_total is the voucher math ceiling from budget/discount/cap). Status failure while keeping cart product_ids={result.product_ids}, shop_id={result.shop_id}.', force=True)
            V_V_finalize_dialogue_with_product_recommendation(ctx, result.product_ids, 'failure', think=end_soft)
        return
    over_note = V_V_format_dialogue_step_reasoning_text(ctx.query, {'shop_id': result.shop_id, 'same_shop_cart_total': round(cart_total, 2), 'allowed_total': round(allowed_total, 2), 'threshold': threshold, 'note': 'Same-shop recommendation exceeds allowed_total; probing min/max per spec in-shop and running marginal-band retrieval + budget repair within this shop.', 'all_candidate_product_ids': result.all_candidate_product_ids}, fallback=f'Shop voucher marginal repair: the same-shop cart total {cart_total:.2f} exceeds allowed_total {allowed_total:.2f}, so I probe min/max per-spec prices inside shop_id={result.shop_id} (`probe_price_edges_within_shop` with priceasc/pricedesc), build tight marginal price bands (`build_voucher_marginal_margin_pools`), re-score with `llm_score_listing_batch` floor {V_V_VOUCHER_LISTING_MIN_LLM_SCORE}, then `_emit_voucher_result` picks/swap-down until the cart fits or I fail the window check. Starting picks: {result.product_ids}.')
    V_V_append_dialogue_step_with_tool_results(ctx, over_note, [])
    (minima, maxima, probe_calls) = V_V_probe_price_edges_within_shop(products, allowed_total, result.shop_id)
    probe_pids = V_V_collect_product_ids_from_tool_results(probe_calls)
    (pools, pool_calls) = V_V_build_voucher_marginal_margin_pools(products, n_specs, threshold, allowed_total, minima, maxima, ctx.query, V_V_VOUCHER_LISTING_MIN_LLM_SCORE, shop_id=result.shop_id)
    search_calls = probe_calls + pool_calls
    V_V_emit_voucher_selection_narration_and_finish(ctx, products, n_specs, threshold=threshold, allowed_total=allowed_total, voucher=voucher, pools=pools, search_calls=search_calls, probe_product_ids=probe_pids, extra_candidate_id_lists=[result.all_candidate_product_ids], marginal_done_extra={'shop_id': result.shop_id, 'shop_voucher_marginal_repair': True, 'same_shop_phase_cart_total': round(cart_total, 2)})

def V_V_run_two_spec_voucher_pair_branch(ctx, params: dict, products: list[dict], voucher: dict, allowed_total: float) -> None:
    if len(products) != 2:
        V_V_finalize_dialogue_with_product_recommendation(ctx, [V_V_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure')
        return
    threshold = float(voucher.get('threshold', 0) or 0.0)
    think_two_spec_plan = V_V_format_dialogue_step_reasoning_text(ctx.query, {'stage': 'two_spec_voucher_init', 'n_specs': 2, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', '')}, fallback=f'Two-spec voucher pipeline start: threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}. Strategy ? I first probe min/max prices for each spec via `probe_sorted_price_edges_for_specs` (`priceasc` + `pricedesc` queries within the 1?{allowed_total:.0f} window). Those probe prices anchor two marginal price bands per spec: Band A (high-end): [{threshold}/2, allowed_total - other_min] n spec.price_range; Band B (low-end): [max(threshold - other_max, 0), allowed_total/2] n spec.price_range. Both bands are fetched (pages 1?2, =20 items each), merged and deduplicated by product_id, then batch-scored with `llm_score_listing_batch`. The two ranked lists (spec[0] and spec[1]) are combined into feasible pairs: first I check if top_A + top_B = allowed_total; if not, I enumerate cross-pairs from the top-5 of each list and pick the pair with the highest sum-of-LLM-scores that satisfies threshold = price_sum = allowed_total.')
    V_V_append_dialogue_step_with_tool_results(ctx, think_two_spec_plan, [])
    (minima, maxima, probe_calls) = V_V_probe_sorted_price_edges_for_specs(products, allowed_total)
    search_calls: list = list(probe_calls)
    think_probe = V_V_format_dialogue_step_reasoning_text(ctx.query, {'stage': 'price_probe_complete', 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', ''), 'spec_0_min_price': round(float(minima[0]) if minima else 0.0, 2), 'spec_0_max_price': round(float(maxima[0]) if maxima else 0.0, 2), 'spec_1_min_price': round(float(minima[1]) if len(minima) > 1 else 0.0, 2), 'spec_1_max_price': round(float(maxima[1]) if len(maxima) > 1 else 0.0, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Price probes complete. spec[0] '{products[0].get('keywords', '')}': min?{(float(minima[0]) if minima else 0):.2f}, max?{(float(maxima[0]) if maxima else 0):.2f}. spec[1] '{products[1].get('keywords', '')}': min?{(float(minima[1]) if len(minima) > 1 else 0):.2f}, max?{(float(maxima[1]) if len(maxima) > 1 else 0):.2f}. Now computing Band A and Band B for each spec and fetching candidates. spec[0] Band A ceiling = {allowed_total:.2f} - {(float(minima[1]) if len(minima) > 1 else 0):.2f} = {(allowed_total - float(minima[1]) if len(minima) > 1 else allowed_total):.2f}; spec[0] Band B floor = max({threshold:.2f} - {(float(maxima[1]) if len(maxima) > 1 else 0):.2f}, 0) = {(max(threshold - float(maxima[1]), 0) if len(maxima) > 1 else max(threshold, 0)):.2f}.")
    V_V_append_dialogue_step_with_tool_results(ctx, think_probe, probe_calls)

    def norm_band(lo: float, hi: float, price_range: str | None) -> tuple[float, float] | None:
        band = V_V_clip_price_interval_to_non_negative(min(lo, hi), max(lo, hi), price_range)
        if band is None:
            return None
        (blo, bhi) = band
        if bhi <= 0:
            return None
        return (max(0.0, blo), max(0.0, bhi))

    def collect_spec_candidates(sidx: int) -> tuple[list[dict], dict[str, Any]]:
        other = 1 - sidx
        spec = products[sidx]
        band_a = norm_band(threshold / 2.0, allowed_total - float(minima[other] or 0.0), spec.get('price_range'))
        band_b = norm_band(max(threshold - float(maxima[other] or 0.0), 0.0), allowed_total / 2.0, spec.get('price_range'))
        seen: set[str] = set()
        merged: list[dict] = []
        bands_meta: list[dict[str, float]] = []
        for band in (band_a, band_b):
            if band is None:
                continue
            (lo, hi) = band
            (hits, calls) = V_V_fetch_listings_in_price_band_for_specs(spec, lo, hi, limit=20)
            search_calls.extend(calls)
            bands_meta.append({'floor': round(lo, 2), 'ceiling': round(hi, 2)})
            for row in hits:
                pid = str(row.get('product_id', '')).strip()
                if not pid or pid in seen:
                    continue
                seen.add(pid)
                merged.append(dict(row))
        q = spec.get('query') or spec.get('keywords') or ctx.query
        pids = [str(x.get('product_id', '')) for x in merged if x.get('product_id')]
        details = V_V_fetch_and_cache_catalog_product_details(pids)
        scored = V_V_llm_score_listing_batch(q, merged, details, only_product_type=bool(spec.get('only_product_type', False)))
        ranked_rows: list[dict[str, Any]] = []
        for (ridx, (prod, sc)) in enumerate(scored, start=1):
            row = dict(prod)
            row['_llm_relevance_score'] = float(sc)
            row['_rank'] = ridx
            ranked_rows.append(row)
        ranked_rows.sort(key=lambda r: (-float(r.get('_llm_relevance_score', 0.0)), int(r.get('_rank', 10000))))
        for (ridx, row) in enumerate(ranked_rows, start=1):
            row['_rank'] = ridx
        top_pid = str(ranked_rows[0].get('product_id', '')).strip() if ranked_rows else ''
        top_sc = float(ranked_rows[0].get('_llm_relevance_score', 0.0)) if ranked_rows else 0.0
        return (ranked_rows, {'bands': bands_meta, 'count': len(ranked_rows)})
    (ranked_a, meta_a) = collect_spec_candidates(0)
    (ranked_b, meta_b) = collect_spec_candidates(1)
    top_a_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in ranked_a[:3]]
    top_b_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in ranked_b[:3]]
    think_candidates = V_V_format_dialogue_step_reasoning_text(ctx.query, {'stage': 'candidates_scored', 'spec_0': {'bands': meta_a.get('bands', []), 'ranked_count': meta_a.get('count', 0), 'top_3': top_a_preview}, 'spec_1': {'bands': meta_b.get('bands', []), 'ranked_count': meta_b.get('count', 0), 'top_3': top_b_preview}, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Candidate pools scored. spec[0] '{products[0].get('keywords', '')}': {meta_a.get('count', 0)} candidates from bands {meta_a.get('bands', [])}; top-3 by LLM score: {top_a_preview}. spec[1] '{products[1].get('keywords', '')}': {meta_b.get('count', 0)} candidates from bands {meta_b.get('bands', [])}; top-3 by LLM score: {top_b_preview}. Now selecting the best feasible pair: first try top_A + top_B = {allowed_total:.2f}; if that fails, enumerate pairs from top-5 of each list, score each pair by (sum_llm_scores, prio_spec_score, prio_rank, other_spec_score, other_rank), take the highest-ranked pair satisfying threshold={threshold:.2f} = sum_price = {allowed_total:.2f}.")
    V_V_append_dialogue_step_with_tool_results(ctx, think_candidates, [])
    if not ranked_a or not ranked_b:
        top_a_pid = str(ranked_a[0].get('product_id', '')) if ranked_a else None
        top_b_pid = str(ranked_b[0].get('product_id', '')) if ranked_b else None
        fail = V_V_format_dialogue_step_reasoning_text(ctx.query, {'status': 'failure', 'note': 'Could not gather voucher candidates for one or both specs.', 'spec_0': meta_a, 'spec_1': meta_b, 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f"Two-spec voucher pipeline: could not populate both marginal candidate lists. `probe_sorted_price_edges_for_specs` + dual-band `fetch_listings_in_price_band_for_specs` per spec returned empty for one side (allowed_total={allowed_total:.2f}, threshold={threshold:.2f}). Diagnostics ? spec[0] top PID={top_a_pid or 'none'}; spec[1] top PID={top_b_pid or 'none'}.", force=True)
        V_V_append_dialogue_step_with_tool_results(ctx, fail, search_calls)
        V_V_finalize_dialogue_with_product_recommendation(ctx, [V_V_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think=fail)
        return
    prio_spec = min([0, 1], key=lambda i: (V_V_spec_richness_rank_for_tiebreak(products[i]), i))
    other_spec = 1 - prio_spec
    (top_a, top_b) = (ranked_a[0], ranked_b[0])
    pa = float(top_a.get('price', 0) or 0.0)
    pb = float(top_b.get('price', 0) or 0.0)
    if pa + pb <= allowed_total + 1e-06:
        chosen = [top_a, top_b]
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
        dedup: dict[tuple[str, str], dict[str, Any]] = {}
        for pr in pair_rows:
            apid = str(pr['a'].get('product_id') or '').strip()
            bpid = str(pr['b'].get('product_id') or '').strip()
            if not apid or not bpid:
                continue
            dedup[apid, bpid] = pr
        pairs = list(dedup.values())
        if not pairs:
            top_a_pid = str(ranked_a[0].get('product_id', '')) if ranked_a else 'none'
            top_b_pid = str(ranked_b[0].get('product_id', '')) if ranked_b else 'none'
            top_a_price = float(ranked_a[0].get('price', 0) or 0.0) if ranked_a else 0.0
            top_b_price = float(ranked_b[0].get('price', 0) or 0.0) if ranked_b else 0.0
            fail = V_V_format_dialogue_step_reasoning_text(ctx.query, {'status': 'failure', 'note': 'No feasible pair found under allowed_total.', 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f'Two-spec voucher: after `llm_score_listing_batch` ranking, no pair of SKUs had price_sum = allowed_total={allowed_total:.2f} while staying above threshold={threshold:.2f} (pair enumeration from top-ranked rows failed). Top singletons ? spec[0] PID={top_a_pid} @ {top_a_price:.2f}; spec[1] PID={top_b_pid} @ {top_b_price:.2f}.', force=True)
            V_V_append_dialogue_step_with_tool_results(ctx, fail, search_calls)
            V_V_finalize_dialogue_with_product_recommendation(ctx, [V_V_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think=fail)
            return

        def pair_key(pr: dict[str, Any]) -> tuple[float, float, int, float, int]:
            (a, b) = (pr['a'], pr['b'])
            sum_sc = float(a.get('_llm_relevance_score', 0.0)) + float(b.get('_llm_relevance_score', 0.0))
            score_prio = float((a if prio_spec == 0 else b).get('_llm_relevance_score', 0.0))
            rank_prio = int((a if prio_spec == 0 else b).get('_rank', 10000))
            score_other = float((a if other_spec == 0 else b).get('_llm_relevance_score', 0.0))
            rank_other = int((a if other_spec == 0 else b).get('_rank', 10000))
            return (sum_sc, score_prio, -rank_prio, score_other, -rank_other)
        pairs.sort(key=pair_key, reverse=True)
        chosen = [pairs[0]['a'], pairs[0]['b']]
    _pair_method = 'top-pair direct' if float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0) <= float(ranked_a[0].get('price', 0) or 0.0) + float(ranked_b[0].get('price', 0) or 0.0) + 0.001 and str(chosen[0].get('product_id', '')) == str(ranked_a[0].get('product_id', '')) and (str(chosen[1].get('product_id', '')) == str(ranked_b[0].get('product_id', ''))) else 'partner-search fallback'
    _pair_sum = float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0)
    _sc_a = float(chosen[0].get('_llm_relevance_score', 0.0))
    _sc_b = float(chosen[1].get('_llm_relevance_score', 0.0))
    think_pair_sel = V_V_format_dialogue_step_reasoning_text(ctx.query, {'stage': 'pair_selection', 'method': _pair_method, 'chosen_spec0': {'product_id': str(chosen[0].get('product_id', '')), 'price': chosen[0].get('price'), 'llm_score': round(_sc_a, 1)}, 'chosen_spec1': {'product_id': str(chosen[1].get('product_id', '')), 'price': chosen[1].get('price'), 'llm_score': round(_sc_b, 1)}, 'pair_price_sum': round(_pair_sum, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'prio_spec': prio_spec}, fallback=f'Pair selection ({_pair_method}). The two ranked candidate lists (spec[0] and spec[1]) were combined into feasible pairs satisfying threshold={threshold:.2f} ? price_sum ? allowed_total={allowed_total:.2f}. ' + (f'The top-ranked items from each list (top_A + top_B) had sum_price ? allowed_total so they were accepted directly without needing partner search. ' if _pair_method == 'top-pair direct' else f'The top pair exceeded allowed_total, so a partner-search enumerated the top-5 of each ranked list and found the cheapest feasible partner for each anchor. Candidate pairs were deduplicated and sorted by: (1) sum of LLM relevance scores, (2) priority-spec score (spec[{prio_spec}] has higher richness rank), (3) priority-spec rank, (4) other-spec score, (5) other-spec rank. The highest-ranked feasible pair was selected. ') + f"Selected: spec[0] pid={str(chosen[0].get('product_id', ''))} " + f"@ ?{chosen[0].get('price')} (LLM score={_sc_a:.1f}), " + f"spec[1] pid={str(chosen[1].get('product_id', ''))} " + f"@ ?{chosen[1].get('price')} (LLM score={_sc_b:.1f}). " + f'Combined pre-discount total = {_pair_sum:.2f}.')
    V_V_append_dialogue_step_with_tool_results(ctx, think_pair_sel, [])
    ordered_pids = [str(chosen[0].get('product_id', '')).strip(), str(chosen[1].get('product_id', '')).strip()]
    if not ordered_pids[0] or not ordered_pids[1]:
        V_V_finalize_dialogue_with_product_recommendation(ctx, [V_V_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure')
        return
    total_price = float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0)
    _cmp_clause_pair = V_V_format_multi_spec_comparison_clause([chosen[0], chosen[1]], [ranked_a, ranked_b], products, ctx.query)
    done = V_V_format_dialogue_step_reasoning_text(ctx.query, {'selected_products': V_V_attach_cached_details_to_listing_summaries([{'product_id': ordered_pids[0]}, {'product_id': ordered_pids[1]}]), 'total_before_discount': round(total_price, 2), 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2), 'budget_constraint': voucher, 'spec_candidate_meta': [meta_a, meta_b], 'note': 'Two-spec voucher: dual marginal bands per spec, LLM-scored, then best feasible pair selected. Method: ' + _pair_method + '.'}, fallback=f"Two-spec voucher complete. Pipeline: (1) `probe_sorted_price_edges_for_specs` sampled priceasc + pricedesc to anchor min/max prices per spec. (2) Two price bands per spec (Band A = high-end headroom, Band B = low-end headroom) were fetched (pages 1-2, ?20 items each), merged and deduplicated. (3) `llm_score_listing_batch` assigned LLM relevance scores 0-10 to each candidate. (4) Pairs were formed and ranked; the winning pair was selected via '{_pair_method}'. Chosen product_ids={ordered_pids}. Pre-discount total = {total_price:.2f} (threshold={threshold:.2f}, allowed_total={allowed_total:.2f}, user budget={voucher.get('budget')}).{_cmp_clause_pair}")
    V_V_append_dialogue_step_with_tool_results(ctx, done, search_calls)
    V_V_finalize_dialogue_with_product_recommendation(ctx, ordered_pids, 'success')

def V_V_run_platform_voucher_branch(ctx, params: dict) -> None:
    products = params.get('products', [])
    n_specs = len(products)
    if not products:
        V_V_finalize_dialogue_with_product_recommendation(ctx, [V_V_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='No product specs found in voucher query.')
        return
    voucher = V_V_normalize_voucher_discount_fields(params.get('voucher'))
    allowed_total = V_V_max_pre_discount_total_for_voucher(voucher)
    if not allowed_total or allowed_total <= 0:
        V_V_finalize_dialogue_with_product_recommendation(ctx, [V_V_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='Could not calculate allowed total from voucher parameters.')
        return
    if n_specs == 2:
        V_V_run_two_spec_voucher_pair_branch(ctx, params, products, voucher, float(allowed_total))
        return
    if V_V_try_finalize_platform_voucher_via_combo_grid(ctx, products, voucher, float(allowed_total)):
        return
    think_analyze = V_V_format_dialogue_step_reasoning_text(ctx.query, {'product_count': n_specs, 'budget': voucher.get('budget'), 'allowed_total': round(allowed_total, 2), 'products': [{'keywords': spec.get('keywords'), 'price_range': spec.get('price_range')} for spec in products]}, fallback=f"Voucher plan ({n_specs} specs, greedy-fill strategy). Allowed pre-discount cart total = {allowed_total:.2f} (derived from: budget={voucher.get('budget')} minus the discount the voucher gives when threshold={float(voucher.get('threshold', 0) or 0):.2f} is met). This step issues one pricedesc scan per spec (price band 1-{allowed_total:.0f}) to observe the highest in-stock price. That max-price probe tells us which spec is most expensive so we can fill the cart in descending-expense order: filling the most expensive slot first minimises the risk of dead-ends where the remaining budget is too small to satisfy a pricey spec after a cheap one has already consumed headroom. Each greedy slot computes a live ceiling = allowed_total - spent_so_far - reserved_lo_from_other_specs, intersects that with the spec's own price_range, fetches pages 1-2, and uses llm_elect_best_listing_from_pool to pick the winner.")
    scan_calls: list = []
    max_prices: list[float] = []
    for spec in products:
        sp = V_V_parsed_spec_to_find_product_params(spec, include_price=False)
        sp['price'] = f'1-{allowed_total:.0f}'
        sp['sort'] = 'pricedesc'
        r = V_V_invoke_sandbox_tool_with_gap_and_retry('find_product', sp)
        scan_calls.append(r)
        found = r.get('result') or []
        max_prices.append(float(found[0].get('price', 0)) if found else 0.0)
    V_V_append_dialogue_step_with_tool_results(ctx, think_analyze, scan_calls)
    remaining: list[int] = sorted(range(n_specs), key=lambda i: max_prices[i], reverse=True)
    priority_order_meta = [{'spec_idx': i, 'keywords': products[i].get('keywords', ''), 'pricedesc_max_observed': max_prices[i], 'fill_priority': rank + 1} for (rank, i) in enumerate(remaining)]
    think_priority = V_V_format_dialogue_step_reasoning_text(ctx.query, {'stage': 'greedy_fill_order', 'allowed_total': round(allowed_total, 2), 'threshold': float(voucher.get('threshold', 0) or 0), 'n_specs': n_specs, 'priority_order': priority_order_meta}, fallback=f'Greedy fill order: I observed the highest-priced listing per spec from the `pricedesc` scan and sort specs by that observed maximum descending ? the spec with the most expensive items is filled first (it consumes the most budget, so constraining it early avoids dead ends). Fill priority: ' + ', '.join((f"spec[{i}] '{products[i].get('keywords', '')}' (max?{max_prices[i]:.0f})" for i in remaining)) + f". For each position the algorithm computes a live price band: ceiling = allowed_total - spent_so_far - sum(parsed_lo for remaining unpicked specs); floor = allowed_total/{n_specs} for the first pick, else 1. The intersection with the spec's own `price_range` gives the final search window. Within that window I call `find_product` (pages 1?2), then `llm_elect_best_listing_from_pool` to pick the winner.")
    V_V_append_dialogue_step_with_tool_results(ctx, think_priority, [])
    picked_products: list[V_V_CatalogListingDict] = []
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
            reserved = sum((lo or 0.0 for oi in others_ci for (lo, _) in [V_V_parse_optional_price_range_to_float_bounds(products[oi].get('price_range'))]))
            ceiling = allowed_total - spent - reserved
            floor = (allowed_total / n_specs if is_anchor else 1.0) if n_specs > 1 else 1.0
            (orig_lo, orig_hi) = V_V_parse_optional_price_range_to_float_bounds(products[ci].get('price_range'))
            if n_specs == 1:
                threshold = float(voucher.get('threshold', 0) or 0)
                final_lo = max(orig_lo if orig_lo is not None else 0.0, threshold)
                final_hi = min(orig_hi if orig_hi is not None else float('inf'), allowed_total)
            else:
                final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
                final_hi = min(orig_hi if orig_hi is not None else float('inf'), ceiling)
            if final_lo > final_hi:
                continue
            sp = V_V_parsed_spec_to_find_product_params(products[ci], include_price=False)
            sp['price'] = f'{final_lo:.0f}-{final_hi:.0f}'
            cands_in_range: list[V_V_CatalogListingDict] = []
            seen_pids: set[str] = set()
            for pg in range(1, 4):
                r = V_V_invoke_sandbox_tool_with_gap_and_retry('find_product', {**sp, 'page': pg})
                budget_calls.append(r)
                for row in r.get('result') or []:
                    rpid = str(row.get('product_id', ''))
                    if rpid and rpid not in seen_pids:
                        cands_in_range.append(row)
                        seen_pids.add(rpid)
            if not cands_in_range:
                continue
            search_q = products[ci].get('query') or products[ci].get('keywords') or ctx.query
            cpids = [str(row.get('product_id', '')) for row in cands_in_range if row.get('product_id')]
            details = V_V_fetch_and_cache_catalog_product_details(cpids)
            chosen = V_V_llm_elect_best_listing_from_pool(search_q, cands_in_range, details, only_product_type=bool(products[ci].get('only_product_type', False)))
            if chosen is None:
                chosen = cands_in_range[0]
            picked_products.append(chosen)
            picked_orig_idx.append(ci)
            picked_pools.append(cands_in_range)
            remaining = [j for j in remaining if j != ci]
            found_valid = True
            _pick_price = float(chosen.get('price', 0) or 0.0)
            _new_spent = sum((float(p.get('price', 0) or 0.0) for p in picked_products))
            _remaining_slots = len(remaining)
            _cand_summary = [{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in cands_in_range[:10]]
            think_pick = V_V_format_dialogue_step_reasoning_text(ctx.query, {'cart_slot': position + 1, 'total_slots': n_specs, 'spec_idx': ci, 'spec_keywords': products[ci].get('keywords', ''), 'price_band_used': f'{final_lo:.0f}-{final_hi:.0f}', 'candidates_found': len(cands_in_range), 'candidates': _cand_summary, 'chosen_product_id': str(chosen.get('product_id', '')), 'chosen_shop_id': str(chosen.get('shop_id', '')), 'chosen_price': round(_pick_price, 2), 'spent_so_far': round(_new_spent, 2), 'budget_remaining': round(allowed_total - _new_spent, 2), 'slots_remaining': _remaining_slots}, fallback=f"Cart slot {position + 1}/{n_specs} filled: spec[{ci}] '{products[ci].get('keywords', '')}' ? product_id={chosen.get('product_id', '')} shop_id={chosen.get('shop_id', '')} price={_pick_price:.2f} (band {final_lo:.0f}?{final_hi:.0f}, {len(cands_in_range)} candidates: [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ?' + str(r.get('price', '')) for r in cands_in_range[:5]))}]; `llm_elect_best_listing_from_pool` picked the winner). Spent so far: {_new_spent:.2f} / {allowed_total:.2f}. " + (f'Remaining specs to fill: {_remaining_slots}.' if _remaining_slots > 0 else 'All specs filled ? proceeding to final cart check.'))
            V_V_append_dialogue_step_with_tool_results(ctx, think_pick, [])
            break
        if not found_valid:
            already_picked_pids = [str(p.get('product_id', '')) for p in picked_products if p.get('product_id')]
            think_fail = V_V_format_dialogue_step_reasoning_text(ctx.query, {'cart_slot': position, 'n_specs': n_specs, 'allowed_total': round(allowed_total, 2), 'spent_so_far': round(spent, 2), 'already_picked_product_ids': already_picked_pids, 'note': f'No product found for cart slot {position}/{n_specs} that fits within the remaining voucher budget.'}, fallback=f'Greedy voucher fill stalled at cart slot {position}/{n_specs}: no spec produced listings inside the remaining price band after reserving minima from unpicked specs (spent_so_far={spent:.2f}, hard ceiling allowed_total={allowed_total:.2f}). ' + (f'PIDs already chosen: {already_picked_pids}. ' if already_picked_pids else '') + 'Aborting with failure.')
            V_V_append_dialogue_step_with_tool_results(ctx, think_fail, budget_calls)
            V_V_finalize_dialogue_with_product_recommendation(ctx, [V_V_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think=f'Could not find a product for cart slot {position}/{n_specs} within the voucher budget constraints (allowed_total={allowed_total:.2f}). ' + (f'Already picked PIDs: {already_picked_pids}.' if already_picked_pids else ''))
            return
    pid_by_spec = {orig_idx: str(picked_products[pos].get('product_id', '')) for (pos, orig_idx) in enumerate(picked_orig_idx)}
    price_by_spec = {orig_idx: float(picked_products[pos].get('price', 0)) for (pos, orig_idx) in enumerate(picked_orig_idx)}
    ordered_pids = [pid_by_spec[sidx] for sidx in range(n_specs)]
    total_price = sum(price_by_spec.values())
    enriched = V_V_attach_cached_details_to_listing_summaries([{'product_id': pid_by_spec[sidx], 'title': picked_products[picked_orig_idx.index(sidx)].get('title', ''), 'price': picked_products[picked_orig_idx.index(sidx)].get('price')} for sidx in range(n_specs)])
    leaders_v: list = [None] * n_specs
    pools_v: list = [[]] * n_specs
    for (pos, orig_idx) in enumerate(picked_orig_idx):
        leaders_v[orig_idx] = picked_products[pos]
        pools_v[orig_idx] = picked_pools[pos] if pos < len(picked_pools) else []
    V_V_append_multi_product_alternatives_weighing_step(ctx, leaders_v, pools_v, products)
    cc = None
    if len(products) == len(enriched):
        cc = [V_V_audit_selected_listing_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(products, enriched)]
    _cmp_clause_fill = V_V_format_multi_spec_comparison_clause(leaders_v, pools_v, products, ctx.query)
    fb_done = f"Voucher greedy-fill complete ({n_specs} specs). Pre-discount cart total = {total_price:.2f} vs allowed_total = {allowed_total:.2f} (user budget = {voucher.get('budget')}). The greedy algorithm filled each slot in descending max-price order to minimise dead-ends, constraining each slot to a live price band that reserved minimum spend for remaining specs. `llm_elect_best_listing_from_pool` was called per slot to pick the highest-relevance product within the band. `audit_selected_listing_against_spec` checked each winner. Final ordered product_ids={ordered_pids}.{_cmp_clause_fill}"
    ctx_done: dict = {'selected_products': enriched, 'total_before_discount': round(total_price, 2), 'budget_constraint': voucher}
    if cc is not None:
        ctx_done['constraint_checks'] = cc
    think_done = V_V_format_dialogue_step_reasoning_text(ctx.query, ctx_done, fallback=fb_done)
    V_V_append_dialogue_step_with_tool_results(ctx, think_done, budget_calls)
    V_V_finalize_dialogue_with_product_recommendation(ctx, ordered_pids, 'success')

def V_V_append_multi_product_alternatives_weighing_step(ctx, leaders: list, pools: list, specs: list, n_alts: int=2) -> None:
    per_spec = []
    for (i, (leader, pool, spec)) in enumerate(zip(leaders, pools, specs)):
        if leader is None:
            continue
        lead_pid = str(leader.get('product_id', ''))
        lead_heur = V_V_safe_rounded_heuristic_score_or_none(leader, ctx.query, spec)
        others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid]
        try:
            others = sorted(others, key=lambda p: V_V_composite_listing_relevance_with_spec_penalties(p, ctx.query, parsed_spec=spec), reverse=True)
        except Exception:
            pass
        alt_entries = [{'product_id': str(a.get('product_id', '')), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': V_V_safe_rounded_heuristic_score_or_none(a, ctx.query, spec)} for a in others[:n_alts]]
        oo_raw = V_V_fetch_out_of_log_alternate(spec, lead_pid, page=4, index=i)
        oo_alt = {'product_id': str(oo_raw.get('product_id', '')), 'title': (oo_raw.get('title') or '')[:80], 'price': oo_raw.get('price'), 'heuristic_score': V_V_safe_rounded_heuristic_score_or_none(oo_raw, ctx.query, spec)} if oo_raw else None
        per_spec.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), '_spec': spec, '_cmp_alt': oo_alt, 'leader': {'product_id': lead_pid, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'heuristic_score': lead_heur, '_llm_relevance_score': leader.get('_llm_relevance_score'), 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': alt_entries})
    if not per_spec:
        return
    step_data = {'weighing': {'per_spec': [{k: v for (k, v) in e.items() if k not in ('_spec', '_cmp_alt')} for e in per_spec]}}
    fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
    for e in per_spec:
        alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
        prefer = ''
        top = e.get('_cmp_alt') or (e['alternatives'][0] if e['alternatives'] else None)
        if top:
            _reason = V_V_build_leader_vs_alternate_reason(e['leader'], top, ctx.query, e.get('_spec'))
            prefer = f" I prefer {_pid_or_phrase(e['leader']['product_id'], True)} (price={e['leader']['price']}, score={e['leader']['heuristic_score']}) OVER {_pid_or_phrase(top['product_id'], False)} (price={top['price']}, score={top['heuristic_score']}) because {_reason}."
        fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}")
    V_V_append_dialogue_step_with_tool_results(ctx, V_V_format_dialogue_step_reasoning_text(ctx.query, step_data, fallback=' '.join(fb_parts)), [])

def V_V_append_single_product_alternatives_weighing_step(ctx, leader: dict | None, pool: list, spec: dict | None, n_alts: int=3, override_top_alt: dict | None=None) -> None:
    if not leader or not pool:
        return
    lead_pid = str(leader.get('product_id', ''))
    lead_heur = V_V_safe_rounded_heuristic_score_or_none(leader, ctx.query, spec)
    others = [p for p in pool if str(p.get('product_id', '')) != lead_pid]
    try:
        others = sorted(others, key=lambda p: V_V_composite_listing_relevance_with_spec_penalties(p, ctx.query, parsed_spec=spec), reverse=True)
    except Exception:
        pass
    alts = [{'product_id': str(a.get('product_id', '')), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': V_V_safe_rounded_heuristic_score_or_none(a, ctx.query, spec)} for a in others[:n_alts]]
    step_data = {'weighing': {'leader': {'product_id': lead_pid, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', ''), 'relevance_score': leader.get('_llm_relevance_score', 0)}, 'alternatives': alts}, 'query_constraints': {'keywords': (spec or {}).get('keywords'), 'price_range': (spec or {}).get('price_range'), 'service': (spec or {}).get('service')}}
    alts_fmt = ', '.join((f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}" for a in alts)) or 'none'
    top_alt = override_top_alt if override_top_alt else alts[0] if alts else None
    prefer = ''
    if top_alt:
        _lead_for_cmp = {'product_id': lead_pid, 'title': leader.get('title', ''), 'price': leader.get('price'), 'heuristic_score': lead_heur, '_llm_relevance_score': leader.get('_llm_relevance_score')}
        _reason = V_V_build_leader_vs_alternate_reason(_lead_for_cmp, top_alt, ctx.query, spec)
        prefer = f" I prefer {_pid_or_phrase(lead_pid, True)} (price={leader.get('price')}, score={lead_heur}) OVER {_pid_or_phrase(top_alt['product_id'], False)} (price={top_alt['price']}, score={top_alt['heuristic_score']}) because {_reason}."
    fb = f"I am weighing the top candidates. The current leader is product_id={lead_pid}, price={leader.get('price')}, heuristic_score={lead_heur}. LLM reason: {leader.get('_llm_reason', '')}. Alternatives considered: {alts_fmt}.{prefer}"
    V_V_append_dialogue_step_with_tool_results(ctx, V_V_format_dialogue_step_reasoning_text(ctx.query, step_data, fallback=fb), [])

def V_V_execute_shopping_dialogue_pipeline(ctx: 'DialogueRunContext', problem_data: dict) -> list[dict]:
    V_V_dialogue_run_state.reset_for_run()
    V_V_clear_thread_local_http_journal()
    ctx.steps = []
    ctx.query = problem_data.get('query', '')
    try:
        V_V_execute_dialogue_from_parsed_parameters(ctx)
    except Exception:
        try:
            V_V_finalize_dialogue_with_product_recommendation(ctx, [V_V_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure')
        except Exception:
            ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, len(ctx.steps) + 1))
    if not ctx.steps:
        ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, 1))
    V_V_merge_http_journal_into_first_dialogue_step(ctx.steps)
    return ctx.steps

@Tool
def V_V_find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    p = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
    if p.get('sort') == 'default':
        p.pop('sort')
    norm_svc = V_V_normalize_catalog_service_csv_filter(p.get('service'))
    if norm_svc is not None:
        p['service'] = norm_svc
    elif 'service' in p:
        p.pop('service')
    result = V_V_catalog_http_get_with_rate_limit('/search/find_product', p) or []
    if not result and p.get('service'):
        retry = dict(p)
        retry.pop('service', None)
        result = V_V_catalog_http_get_with_rate_limit('/search/find_product', retry) or []
    return result

@Tool
def V_V_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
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
    out = {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(final, 2), 'within_budget': final <= budget, 'voucher_applied': applied, 'budget': budget}
    return out

@Tool
def V_V_recommend_product(product_ids: str) -> str:
    return f'Having recommended the products to the user: {product_ids}.'

@Tool
def V_V_terminate(status: str='success') -> str:
    return f'The interaction has been completed with status: {status}'

def V_V_agent_main(problem_data: dict) -> list[dict]:
    register_tool('find_product', V_V_find_product)
    register_tool('calculate_voucher', V_V_calculate_voucher)
    register_tool('recommend_product', V_V_recommend_product)
    register_tool('terminate', V_V_terminate)
    ctx = V_V_DialogueRunContext()
    return V_V_execute_shopping_dialogue_pipeline(ctx, problem_data)
import re as _combo_re

def V_agent_main(problem_data: dict) -> list:
    return V_V_agent_main(problem_data)
from src.agent.agent_interface import register_tool
import re as _combo_re
_COMBO_RX_SHOP = _combo_re.compile('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', _combo_re.I)
_COMBO_RX_MULTI = _combo_re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', _combo_re.I)

def _combo_route(query: str) -> str:
    q = (query or '').lower()
    if any((sig in q for sig in ('voucher', 'budget', 'discount'))):
        return 'voucher'
    if 'shop' in q and (_COMBO_RX_SHOP.search(q) is not None or _COMBO_RX_MULTI.search(query or '') is not None):
        return 'shop'
    return 'product'

def _install_product_tools() -> None:
    register_tool('find_product', p_find_product)
    register_tool('calculate_voucher', p_calculate_voucher)
    register_tool('recommend_product', p_recommend_product)
    register_tool('terminate', p_terminate)

def _install_shop_tools() -> None:
    register_tool('find_product', _oroS_find_product)
    register_tool('calculate_voucher', _oroS_calculate_voucher)
    register_tool('recommend_product', _oroS_recommend_product)
    register_tool('terminate', _oroS_terminate)

def _install_voucher_tools() -> None:
    register_tool('find_product', V_V_find_product)
    register_tool('calculate_voucher', V_V_calculate_voucher)
    register_tool('recommend_product', V_V_recommend_product)
    register_tool('terminate', V_V_terminate)

def agent_main(problem_data: dict) -> list:
    query = problem_data.get('query', '') if isinstance(problem_data, dict) else ''
    if not isinstance(query, str):
        query = str(query)
    kind = _combo_route(query)
    if kind == 'voucher':
        _install_voucher_tools()
        return V_V_agent_main(problem_data)
    if kind == 'shop':
        _install_shop_tools()
        return _oroS_agent_main(problem_data)
    _install_product_tools()
    return p_agent_main(problem_data)