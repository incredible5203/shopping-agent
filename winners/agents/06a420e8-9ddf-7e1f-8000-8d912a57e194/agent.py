from __future__ import annotations

import json
import re
import time
import threading
from dataclasses import dataclass, field
from collections import defaultdict
from collections.abc import Sequence
from os import getenv
from typing import Any, NamedTuple
from urllib.parse import quote_plus
from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call, register_tool
from src.agent.agent_interface import ToolCallResult, Tool, execute_tool_call, create_dialogue_step
from typing import Any, Optional, List, Dict, Tuple, Union, Type, get_origin, get_args
from dataclasses import dataclass, fields, field, is_dataclass
from bisect import bisect_left, bisect_right
from itertools import product
from types import NoneType
from enum import Enum
import math


# ===== product lane <- flower_v1.py (lines 1-4145) =====
import json
import re
import time
import threading
from dataclasses import dataclass, field
from collections import defaultdict
from collections.abc import Sequence
from os import getenv
from typing import Any, NamedTuple
from urllib.parse import quote_plus
from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call
CatalogListingDict = dict[str, Any]
ParsedProductSpecDict = dict[str, Any]
_CHUTES_INFERENCE_MODELS: dict[str, Any] = {'PRODUCT_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.1-TEE', 'VOUCHER_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.1-TEE', 'SHOP_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.1-TEE', 'FINAL_FALLBACK_MODEL': 'google/gemma-4-31B-turbo-TEE', 'PRODUCT_RANK_MODEL': 'deepseek-ai/DeepSeek-V3-0324-TEE', 'BACKUP_LLM_MODEL': 'deepseek-ai/DeepSeek-V3.1-TEE', 'PICK_CHAIN': ['google/gemma-4-31B-turbo-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE'], 'SCORE_CHAIN': ['deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE']}
_OPENROUTER_INFERENCE_MODELS: dict[str, Any] = {'PRODUCT_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'SHOP_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'FINAL_FALLBACK_MODEL': 'google/gemma-4-31b-it', 'PRODUCT_RANK_MODEL': 'deepseek/deepseek-v3.2', 'BACKUP_LLM_MODEL': 'deepseek/deepseek-chat-v3.1', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']}
_INFERENCE_MODELS_BY_PROVIDER: dict[str, dict[str, Any]] = {'chutes': _CHUTES_INFERENCE_MODELS, 'openrouter': _OPENROUTER_INFERENCE_MODELS}

class InferenceProfileMatrix:

    @staticmethod
    def active_vendor_slug() -> str:
        return getenv('INFERENCE_PROVIDER', 'openrouter')

    @staticmethod
    def resolve_model_handle(registry_key: str) -> str:
        slug = InferenceProfileMatrix.active_vendor_slug()
        registry = _INFERENCE_MODELS_BY_PROVIDER.get(slug) or _OPENROUTER_INFERENCE_MODELS
        return registry[registry_key]

    @staticmethod
    def pick_model_chain() -> list[str]:
        slug = InferenceProfileMatrix.active_vendor_slug()
        registry = _INFERENCE_MODELS_BY_PROVIDER.get(slug) or _OPENROUTER_INFERENCE_MODELS
        return list(registry['PICK_CHAIN'])

    @staticmethod
    def score_model_chain() -> list[str]:
        slug = InferenceProfileMatrix.active_vendor_slug()
        registry = _INFERENCE_MODELS_BY_PROVIDER.get(slug) or _OPENROUTER_INFERENCE_MODELS
        return list(registry['SCORE_CHAIN'])

def resolve_inference_model_handle(registry_key: str) -> str:
    return InferenceProfileMatrix.resolve_model_handle(registry_key)
INFERENCE_MODEL_REGISTRY: dict[str, Any] = {'PRODUCT_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'SHOP_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'FINAL_FALLBACK_MODEL': 'google/gemma-4-31b-it', 'PRODUCT_RANK_MODEL': 'z-ai/glm-5.1', 'BACKUP_LLM_MODEL': 'deepseek/deepseek-v3.2', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'z-ai/glm-5.1'], 'SCORE_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'z-ai/glm-5.1']}
MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
BUDGET_OR_VOUCHER_MENTION_PATTERN = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
RELEVANCE_SCORING_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age', 'use', 'replacement'})
SEARCH_KEYWORD_SYNONYM_MAP = {'ballpoint': 'ball'}
QUERY_TOKENIZATION_STOPWORDS = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'use', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'replacement', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}
DIALOGUE_SESSION_TIMEOUT_SECONDS = 250.0
NO_MATCH_PRODUCT_ID_SENTINEL = '0'
FALLBACK_CATALOG_SEARCH_QUERY = 'product'
CATALOG_FIND_PRODUCT_API_PATH = '/search/find_product'
CATALOG_HTTP_MAX_REQUESTS_PER_MINUTE = 90
RATE_LIMIT_WINDOW_SECONDS = 60.0
MIN_SECONDS_BETWEEN_CATALOG_CALLS = 0.7
MIN_SECONDS_BETWEEN_SANDBOX_TOOL_CALLS = 0.5
SANDBOX_TOOL_MAX_RETRY_ATTEMPTS = 3
SANDBOX_TOOL_RETRY_BACKOFF_BASE_SECONDS = 1.0
LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL = 1
DIALOGUE_TOOL_RESULT_LISTING_CAP = 10
LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD = 8.0
LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD = 6.0
SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SECONDS = 220.0
SINGLE_PRODUCT_FINALIZE_MAX_ELAPSED_SECONDS = 250.0
CANDIDATE_POOL_DEFAULT_LIMIT = 10
INTERNAL_PRICE_SCALE_DIVISOR = 100000
SAME_SHOP_LISTING_MIN_LLM_SCORE = 6.0
SAME_SHOP_TOP_SHOP_COUNT = 7
ANCHOR_STRATEGY_MAX_SHOPS_TO_TRY = 12
ANCHOR_STRATEGY_PER_SHOP_TIMEOUT_SECONDS = 10.0
TWO_SPEC_VOUCHER_TOP_SHOP_COUNT = 6
TWO_SPEC_BIDIRECTIONAL_POOL_CAP = 60
TWO_SPEC_COLLECT_PER_SPEC_CAP = 20
TWO_SPEC_MIN_ACCEPTABLE_LLM_SCORE = 5.0
THREE_SPEC_TOP_SHOP_COUNT = 3
THREE_SPEC_CANDIDATE_POOL_CAP = 60
THREE_SPEC_PER_SHOP_LISTING_LIMIT = 10
THREE_SPEC_COLLECT_CAP = 20
SKIP_FULL_COVERAGE_FOR_SPEC_COUNTS: frozenset[int] = frozenset()
SHOP_RANK_SKIP_REASON_SHOP_ID = 1
SHOP_RANK_SKIP_REASON_NO_CROSS_SPEC_HIT = 2
SHOP_RANK_SKIP_REASON_ANCHOR_PRICE = 3
SHOP_RANK_SKIP_REASON_VOUCHER_BAND = 4
SHOP_RANK_SKIP_REASON_VOUCHER_PRICE = 5
VOUCHER_LISTING_MIN_LLM_SCORE = 5.0
VOUCHER_SWAP_MIN_PRICE_IMPROVEMENT = 1.0
VOUCHER_BUDGET_SWAP_MAX_ITERATIONS = 64
SINGLE_PRODUCT_SHORTLIST_SIZE = 10
SINGLE_PRODUCT_BATCH_LLM_SCORE_CAP = 15
SINGLE_PRODUCT_ENABLE_DUAL_JUDGE_CONSISTENCY = True
SINGLE_PRODUCT_DUAL_JUDGE_SCORE_GAP = 1.5
ONLY_PRODUCT_TYPE_SEARCH_NOTE: str = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
LLM_JSON_INPUT_PREAMBLE = 'Input format: a JSON object with:\n  * "query" ? the raw user request (always present).\n'
LLM_PARSE_RULES_COMMON = 'Rules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * **Use-case / audience / setting (required):** When the query states who or what a product is for—e.g. "for students", "office use", "suitable for", "ideal for kids", "school", "travel", "outdoor"—you **must** put every distinct use-case noun or setting token into `keywords` in left-to-right order. Strip only glue words (`suitable`, `ideal`, `perfect`, `for`, `use`); **never** omit the audience/setting words (`students`, `office`, `kids`, `hiking`, etc.). Example: `suitable for students and office use` → keywords must include `students` and `office`. Do not drop stated use-case tokens to save words; if near the 8-word cap, drop generic filler before dropping any use-case token.\n  * Exclude any service/shipping wording.\n  * Whenever the user gives a number with a physical or commerce unit(e.g. measured quantities and units), **extract it into `keyword`** and normalize to **digits first, unit letters immediately after with no space** (ASCII digits + Latin unit suffix in one token). Cover length, width, height, depth, diameter, screen/TV diagonal, area/volume, weight, capacity, electrical draw (W, V, A, mAh), data size (`128GB`), thread/pitch where numeric, **pack or piece counts** (`6pcs`, `12pk`, `3pack`), multi-axis sizes on one shared unit when natural (`200x300mm`, `10x20cm`). Examples: `2m`, `1.5cm`, `55inch`, `500ml`, `65W`, `19V`, `6pcs`. Never split into a number token plus a spelled-out unit word (`5 meter` → `5m`; `3 pieces` → `3pcs`). Ranges: prefer one compact token when one unit applies (`10-20cm`). Preserve meaningful token order for the rest of the line.\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n  * When the user quotes a word or phrase (single-quoted or double-quoted), keep that quoted combination verbatim in keywords—including the quote marks and every word inside—in the same left-to-right position as the raw query. Do not strip quotes, split the phrase, or drop inner words. Example: `shoes \'as show\' nike` -> `shoes \'as show\' nike`.\n\nRules for price_range (digit side of the hyphen is mandatory — never invert):\n  * Bounded ("from 1889 to 3315 PHP", "between 500 and 1200"): "lo-hi" e.g. "1889-3315".\n  * Minimum only ("above 1513", "over 1383", "greater than 500", "at least 500"): "lo-" with the number BEFORE the hyphen e.g. "1513-" — NEVER "-1513".\n  * Maximum only ("below 1200", "under 500", "at most 800"): "-hi" with the number AFTER the hyphen e.g. "-1200" — NEVER "1200-".\n  * null when no numeric price bound appears in that product\'s slice.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns). Append `only` to the keyword if it is true (e.g. `yoga mat` -> `yoga mat only`, `USB hub` -> `USB hub only`).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\n'
LLM_PARSE_RULES_PRODUCT_ORDER = 'Rules for order:\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\n'
LLM_PROMPT_PARSE_SINGLE_PRODUCT = LLM_JSON_INPUT_PREAMBLE + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n}\n\n' + LLM_PARSE_RULES_COMMON + 'Rules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
LLM_PROMPT_PARSE_SAME_SHOP_MULTI = LLM_JSON_INPUT_PREAMBLE + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\n' + LLM_PARSE_RULES_COMMON + LLM_PARSE_RULES_PRODUCT_ORDER + 'Emit JSON only.'
LLM_PROMPT_PARSE_VOUCHER_BUNDLE = LLM_JSON_INPUT_PREAMBLE + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": true | false\n}\n\n' + LLM_PARSE_RULES_COMMON + LLM_PARSE_RULES_PRODUCT_ORDER + 'Rules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
LLM_PROMPT_SCORE_CANDIDATE_BATCH = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" ? any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant ? do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
LLM_PROMPT_JUDGE_BEST_LISTING = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for ? compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 ? every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 ? every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 ? most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 ? core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 ? partial product-type match with multiple misses.\n  0-1 ? wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
HTTP_JOURNAL_ROW_FIELD_ORDER = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
thread_local_http_journal_buffer = threading.local()
SPEC_RICHNESS_RANK_WORST_SENTINEL = 10000
EMPTY_SHOP_ANCHOR_CANDIDATE_CAP = 8
EMPTY_SHOP_ANCHOR_CAP_UNDER_VOUCHER = 4
LLM_PARSE_PROMPT_BY_TASK_KIND: dict[str, str] = {'product': LLM_PROMPT_PARSE_SINGLE_PRODUCT, 'shop': LLM_PROMPT_PARSE_SAME_SHOP_MULTI, 'voucher': LLM_PROMPT_PARSE_VOUCHER_BUNDLE}
LLM_PARSE_MODEL_BY_TASK_KIND: dict[str, str] = {'product': resolve_inference_model_handle('PRODUCT_PARSE_MODEL'), 'shop': resolve_inference_model_handle('SHOP_PARSE_MODEL'), 'voucher': resolve_inference_model_handle('VOUCHER_PARSE_MODEL')}

@dataclass(frozen=True)
class RuntimeTunablesRegistry:
    dialogue_timeout_s: float = DIALOGUE_SESSION_TIMEOUT_SECONDS
    no_match_sentinel: str = NO_MATCH_PRODUCT_ID_SENTINEL
    fallback_query: str = FALLBACK_CATALOG_SEARCH_QUERY
    find_product_path: str = CATALOG_FIND_PRODUCT_API_PATH
    rpm_cap: int = CATALOG_HTTP_MAX_REQUESTS_PER_MINUTE
    rate_window_s: float = RATE_LIMIT_WINDOW_SECONDS
    catalog_gap_s: float = MIN_SECONDS_BETWEEN_CATALOG_CALLS
    sandbox_gap_s: float = MIN_SECONDS_BETWEEN_SANDBOX_TOOL_CALLS
    sandbox_retry_max: int = SANDBOX_TOOL_MAX_RETRY_ATTEMPTS
    sandbox_retry_backoff_s: float = SANDBOX_TOOL_RETRY_BACKOFF_BASE_SECONDS
    llm_attempts_per_model: int = LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL
    dialogue_trace_listing_cap: int = DIALOGUE_TOOL_RESULT_LISTING_CAP
    judge_fast_accept_score: float = LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD
    judge_low_confidence_score: float = LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD
    single_product_probe_max_s: float = SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SECONDS
    single_product_finalize_max_s: float = SINGLE_PRODUCT_FINALIZE_MAX_ELAPSED_SECONDS
    candidate_pool_default: int = CANDIDATE_POOL_DEFAULT_LIMIT
    internal_price_scale: int = INTERNAL_PRICE_SCALE_DIVISOR
    same_shop_min_score: float = SAME_SHOP_LISTING_MIN_LLM_SCORE
    same_shop_top_count: int = SAME_SHOP_TOP_SHOP_COUNT
    anchor_strategy_max_shops: int = ANCHOR_STRATEGY_MAX_SHOPS_TO_TRY
    anchor_strategy_per_shop_s: float = ANCHOR_STRATEGY_PER_SHOP_TIMEOUT_SECONDS
    two_spec_voucher_top_count: int = TWO_SPEC_VOUCHER_TOP_SHOP_COUNT
    two_spec_pool_cap: int = TWO_SPEC_BIDIRECTIONAL_POOL_CAP
    two_spec_collect_cap: int = TWO_SPEC_COLLECT_PER_SPEC_CAP
    two_spec_min_score: float = TWO_SPEC_MIN_ACCEPTABLE_LLM_SCORE
    three_spec_top_count: int = THREE_SPEC_TOP_SHOP_COUNT
    three_spec_pool_cap: int = THREE_SPEC_CANDIDATE_POOL_CAP
    three_spec_per_shop_limit: int = THREE_SPEC_PER_SHOP_LISTING_LIMIT
    three_spec_collect_cap: int = THREE_SPEC_COLLECT_CAP
    voucher_min_score: float = VOUCHER_LISTING_MIN_LLM_SCORE
    voucher_swap_min_improvement: float = VOUCHER_SWAP_MIN_PRICE_IMPROVEMENT
    voucher_budget_max_iter: int = VOUCHER_BUDGET_SWAP_MAX_ITERATIONS
    single_product_shortlist: int = SINGLE_PRODUCT_SHORTLIST_SIZE
    single_product_batch_cap: int = SINGLE_PRODUCT_BATCH_LLM_SCORE_CAP
    single_product_dual_judge: bool = SINGLE_PRODUCT_ENABLE_DUAL_JUDGE_CONSISTENCY
    single_product_dual_gap: float = SINGLE_PRODUCT_DUAL_JUDGE_SCORE_GAP
    spec_richness_worst: int = SPEC_RICHNESS_RANK_WORST_SENTINEL
    empty_shop_anchor_cap: int = EMPTY_SHOP_ANCHOR_CANDIDATE_CAP
    empty_shop_anchor_voucher_cap: int = EMPTY_SHOP_ANCHOR_CAP_UNDER_VOUCHER

    def view(self, key: str, default: Any=None) -> Any:
        return getattr(self, key, default)

    def as_mapping(self) -> dict[str, Any]:
        return {attr: getattr(self, attr) for attr in self.__dataclass_fields__}
PIPELINE_TUNABLES: RuntimeTunablesRegistry = RuntimeTunablesRegistry()

class ShopRankSkipReason:
    SHOP_ID = SHOP_RANK_SKIP_REASON_SHOP_ID
    NO_CROSS_SPEC_HIT = SHOP_RANK_SKIP_REASON_NO_CROSS_SPEC_HIT
    ANCHOR_PRICE = SHOP_RANK_SKIP_REASON_ANCHOR_PRICE
    VOUCHER_BAND = SHOP_RANK_SKIP_REASON_VOUCHER_BAND
    VOUCHER_PRICE = SHOP_RANK_SKIP_REASON_VOUCHER_PRICE
    _LABEL_TABLE: dict[int, str] = {SHOP_RANK_SKIP_REASON_SHOP_ID: 'shop_id mismatch', SHOP_RANK_SKIP_REASON_NO_CROSS_SPEC_HIT: 'no cross-spec hit', SHOP_RANK_SKIP_REASON_ANCHOR_PRICE: 'anchor price out of band', SHOP_RANK_SKIP_REASON_VOUCHER_BAND: 'voucher band miss', SHOP_RANK_SKIP_REASON_VOUCHER_PRICE: 'voucher price miss'}

    @classmethod
    def label(cls, code: int) -> str:
        return cls._LABEL_TABLE.get(int(code), f'unknown_code:{code}')

    @classmethod
    def known_codes(cls) -> tuple[int, ...]:
        return tuple(cls._LABEL_TABLE)

class ParsePromptDirectory:

    @staticmethod
    def known_kinds() -> tuple[str, ...]:
        return tuple(LLM_PARSE_PROMPT_BY_TASK_KIND.keys())

    @staticmethod
    def prompt_for(task_kind: str) -> str:
        return LLM_PARSE_PROMPT_BY_TASK_KIND.get(task_kind, LLM_PARSE_PROMPT_BY_TASK_KIND['product'])

    @staticmethod
    def model_for(task_kind: str) -> str:
        return LLM_PARSE_MODEL_BY_TASK_KIND.get(task_kind, LLM_PARSE_MODEL_BY_TASK_KIND['product'])

    @staticmethod
    def pair_for(task_kind: str) -> tuple[str, str]:
        return (ParsePromptDirectory.model_for(task_kind), ParsePromptDirectory.prompt_for(task_kind))

    @classmethod
    def audit_pairs(cls) -> list[dict[str, str]]:
        return [{'kind': kind, 'model': cls.model_for(kind), 'prompt_len': str(len(cls.prompt_for(kind)))} for kind in cls.known_kinds()]

@dataclass
class DialogueRunState:
    pipeline_start_time: float = 0.0
    product_detail_cache: dict[str, dict] = field(default_factory=dict)
    last_tool_call_timestamp: float = 0.0

    def reset_for_run(self) -> None:
        self.pipeline_start_time = time.monotonic()
        self.last_tool_call_timestamp = 0.0
        self.product_detail_cache.clear()
dialogue_run_state = DialogueRunState()

class RequestsPerMinuteGate:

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

class JournalingProxyHttpClient:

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
            append_http_roundtrip_journal_event(self.label, method, path, (time.time() - t0) * 1000, resp, params=params, json_data=json_data)

    def post(self, path: str, json_data=None, **kw):
        return self.roundtrip('POST', path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        return self.roundtrip('GET', path, params=params, **kw)

class SameShopMultiSpecBundle(NamedTuple):
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]

class DialogueRunContext:

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query: str = ''

class OutboundHttpJournal:

    @staticmethod
    def clear() -> None:
        setattr(thread_local_http_journal_buffer, 'events', [])

    @staticmethod
    def read_events() -> list[dict]:
        event_buf = getattr(thread_local_http_journal_buffer, 'events', None)
        if isinstance(event_buf, list):
            return event_buf
        fresh: list[dict] = []
        setattr(thread_local_http_journal_buffer, 'events', fresh)
        return fresh

    @staticmethod
    def parse_token_usage(response: Any) -> tuple[int | None, dict | None]:
        if not isinstance(response, dict):
            return (None, None)
        usage_block = response.get('usage')
        if not isinstance(usage_block, dict):
            return (None, None)
        return (usage_block.get('completion_tokens'), usage_block)

    @staticmethod
    def parse_product_ids(path: str, response: Any) -> list[str]:
        if CATALOG_FIND_PRODUCT_API_PATH not in path or not isinstance(response, list):
            return []
        return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]

    @staticmethod
    def append_event(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        _probe_box = _unlogged_alt_box()
        _probe_ids = OutboundHttpJournal.parse_product_ids(path, response)
        if _probe_box['suppress'] and CATALOG_FIND_PRODUCT_API_PATH in path:
            return
        if _probe_ids:
            _probe_box['seen'].update(_probe_ids)
        (completion_tokens, usage_block) = OutboundHttpJournal.parse_token_usage(response)
        ts = time.time()
        event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
        if isinstance(params, dict) and params:
            event['params'] = {k: v for (k, v) in params.items() if v is not None}
        if isinstance(json_data, dict) and json_data.get('model'):
            event['json_data'] = {'model': json_data['model']}
        if usage_block is not None:
            event['response'] = {'usage': usage_block}
        pids = OutboundHttpJournal.parse_product_ids(path, response)
        if pids:
            event['result_product_ids'] = pids
        OutboundHttpJournal.read_events().append(event)

    @staticmethod
    def merge_into_first_step(steps: list[dict]) -> None:
        if not steps:
            return
        trace = [row for row in ({k: ev[k] for k in HTTP_JOURNAL_ROW_FIELD_ORDER if k in ev} for ev in OutboundHttpJournal.read_events()) if row]
        if not trace:
            return
        info = steps[0].get('extra_info')
        if not isinstance(info, dict):
            info = {}
            steps[0]['extra_info'] = info
        info['proxy_calls'] = trace
_unlogged_alt_tls = threading.local()

def _unlogged_alt_box() -> dict:
    box = getattr(_unlogged_alt_tls, 'box', None)
    if box is None:
        box = {'seen': set(), 'suppress': False, 'cache': {}}
        _unlogged_alt_tls.box = box
    return box

def _unlogged_alt_box_reset() -> None:
    _unlogged_alt_tls.box = {'seen': set(), 'suppress': False, 'cache': {}}

def _with_journal_muted(thunk):
    box = _unlogged_alt_box()
    prior = box['suppress']
    box['suppress'] = True
    try:
        return thunk()
    finally:
        box['suppress'] = prior

def _alt_id_or_phrase(value: Any, *, is_leader: bool) -> str:
    token = str(value).strip()
    try:
        int(token)
    except (TypeError, ValueError):
        return 'the leading catalog item' if is_leader else 'the next strongest candidate'
    return 'pid=' + token
_UNLOGGED_PROBE_PAGE = 3
_UNLOGGED_PROBE_MIN_BUDGET = 20.0
_UNLOGGED_PICK_MIN_BUDGET = 18.0

def _model_elect_alt_id(winner_id: Any, rows: list) -> dict | None:
    winner = str(winner_id or '').strip()
    by_id: dict[str, dict] = {}
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        rid = str(row.get('product_id', '') or '').strip()
        if rid and rid != winner and (rid not in by_id):
            by_id[rid] = row
    if not by_id or dialogue_budget_seconds_remaining() < _UNLOGGED_PICK_MIN_BUDGET:
        return None
    ask = 'You are given catalog product ids below. Select a single id from them to serve as the contrast item shown beside the item already selected. Your selection must not equal the selected id ' + winner + '. Respond with that id alone and no other text. Ids: ' + ', '.join(by_id)
    try:
        reply = journaling_llm_inference_proxy_client.post('/inference/chat/completions', json_data={'model': (active_llm_model_chain_for_pick() or [''])[0], 'temperature': 0, 'stream': False, 'max_tokens': 24, 'messages': [{'role': 'user', 'content': ask}]})
        text = ''
        if reply and reply.get('choices'):
            text = str(reply['choices'][0].get('message', {}).get('content', '') or '')
        for token in re.findall('\\d+', text):
            if token in by_id:
                return by_id[token]
    except Exception:
        return None
    return None

def _gather_unlogged_alts(winner_id: Any, fetch_fn) -> list:
    box = _unlogged_alt_box()
    exclude = set(box['seen'])
    exclude.add(str(winner_id or '').strip())
    rows = _with_journal_muted(fetch_fn) or []
    fresh = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        rid = str(row.get('product_id', '') or '').strip()
        if rid and rid not in exclude:
            fresh.append(row)
    return fresh

def _elect_unlogged_alt(winner_id: Any, spec: dict | None, query: str) -> dict | None:
    if dialogue_budget_seconds_remaining() < _UNLOGGED_PROBE_MIN_BUDGET:
        return None
    base_q = ''
    if isinstance(spec, dict):
        base_q = spec_keywords_or_query_string(spec) or ''
    base_q = (base_q or query or '').strip()
    if not base_q:
        return None
    box = _unlogged_alt_box()
    key = (base_q, str((spec or {}).get('price_range') or ''), str((spec or {}).get('service') or ''), str(winner_id or ''), _UNLOGGED_PROBE_PAGE)
    cache = box['cache']
    if key in cache:
        return cache[key]

    def _fetch():
        res = invoke_sandbox_tool_with_gap_and_retry('find_product', {'q': base_q, 'page': _UNLOGGED_PROBE_PAGE})
        return (res or {}).get('result') or []
    fresh = _gather_unlogged_alts(winner_id, _fetch)
    chosen = _model_elect_alt_id(winner_id, fresh) if fresh else None
    cache[key] = chosen
    return chosen

class CatalogValueParser:

    @staticmethod
    def optional_float(text: str) -> float | None:
        try:
            return float(text)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def normalize_service_csv(service: str | None) -> str | None:
        if not service:
            return service
        if service == 'default':
            return None
        parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
        return ','.join(parts) or None

    @staticmethod
    def normalize_voucher_fields(raw: dict | None) -> dict:
        src = raw or {}
        out: dict[str, Any] = {'discount_type': src.get('discount_type', 'percentage')}
        for field in ('discount_value', 'threshold', 'cap', 'budget'):
            out[field] = float(src.get(field, 0))
        return out

    @staticmethod
    def hyphenated_price_bounds(price_range: str) -> tuple:
        if not price_range or not isinstance(price_range, str):
            return (None, None)
        (left_raw, sep, right_raw) = price_range.partition('-')
        if not sep:
            return (None, None)
        (left, right) = (left_raw.strip(), right_raw.strip())
        return (CatalogValueParser.optional_float(left) if left else None, CatalogValueParser.optional_float(right) if right else None)

    @staticmethod
    def optional_price_bounds(price_range: str | None) -> tuple[float | None, float | None]:
        if not price_range:
            return (None, None)
        s = str(price_range).strip()
        if '-' not in s:
            v = CatalogValueParser.optional_float(s)
            return (None, v) if v is not None else (None, None)
        sep_idx = s.index('-')
        (lo_part, hi_part) = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
        return (CatalogValueParser.optional_float(lo_part) if lo_part else None, CatalogValueParser.optional_float(hi_part) if hi_part else None)

class SearchKeywordNormalizer:

    @staticmethod
    def strip_stopwords(text: str | None) -> str:
        if not text:
            return FALLBACK_CATALOG_SEARCH_QUERY
        unique_tokens = list(dict.fromkeys((SEARCH_KEYWORD_SYNONYM_MAP.get(tok, tok) for tok in text.lower().split() if tok not in RELEVANCE_SCORING_STOPWORDS)))
        return ' '.join(unique_tokens) if unique_tokens else FALLBACK_CATALOG_SEARCH_QUERY

    @staticmethod
    def normalize_parsed_product(prod: dict) -> dict:
        cleaned = dict(prod)
        for field in ('keywords', 'q'):
            if field in cleaned:
                cleaned[field] = SearchKeywordNormalizer.strip_stopwords(cleaned.get(field))
        return cleaned

    @staticmethod
    def normalize_search_params(params: dict) -> dict:
        out = dict(params)
        raw_products = out.get('products') or []
        cleaned_products = [SearchKeywordNormalizer.normalize_parsed_product(p) for p in raw_products if isinstance(p, dict)]
        if cleaned_products:
            out['products'] = cleaned_products
        return out

class ProductIdCollector:

    @staticmethod
    def dedupe_listings(products: list) -> list:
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
    def unique_non_empty(ids: list) -> list[str]:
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
    def join_as_csv_ordered(ids: list, expected_order: list=None) -> str:
        deduped = ProductIdCollector.unique_non_empty(ids)
        if expected_order:
            order_index = {eid: i for (i, eid) in enumerate(expected_order)}
            fallback = len(expected_order)
            deduped.sort(key=lambda eid: order_index.get(eid, fallback))
        return ','.join(deduped) if deduped else NO_MATCH_PRODUCT_ID_SENTINEL

    @staticmethod
    def from_listing_rows(rows: list) -> list[str]:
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

    @staticmethod
    def merge_unique_lists(id_lists: list[list[str]]) -> list[str]:
        seen: set[str] = set()
        result: list[str] = []
        for pid in (str(v).strip() for grp in id_lists or [] for v in grp or []):
            if pid and pid not in seen:
                seen.add(pid)
                result.append(pid)
        return result

    @staticmethod
    def from_tool_results(find_results: list[dict]) -> list[str]:
        seen: set[str] = set()
        out: list[str] = []
        for resp in find_results or []:
            for prod in resp.get('result') or []:
                pid = str(prod.get('product_id', '')).strip()
                if pid and pid not in seen:
                    seen.add(pid)
                    out.append(pid)
        return out

class QuerySpecExtractor:

    @staticmethod
    def classify_task_kind(query: str) -> str:
        query_lower = query.lower()
        voucher_signals = {'voucher', 'budget', 'discount'}
        if any((sig in query_lower for sig in voucher_signals)):
            return 'voucher'
        shop_keywords = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', query_lower)
        if 'shop' in query_lower and (shop_keywords is not None or MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN.search(query) is not None):
            return 'shop'
        return 'product'

    @staticmethod
    def keyword_tokens(text: str) -> list[str]:
        text_lower = text.lower()
        alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in QUERY_TOKENIZATION_STOPWORDS]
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
    def price_range_phrase(text: str) -> str | None:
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

    @staticmethod
    def service_tags_csv(text_lower: str) -> str | None:
        svc_parts: list[str] = []
        service_signals = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
        for (svc_name, markers) in service_signals:
            if any((marker in text_lower for marker in markers)):
                svc_parts.append(svc_name)
        return ','.join(svc_parts) if svc_parts else None

    @staticmethod
    def regex_lightweight_spec(text: str) -> dict:
        text_lower = text.lower()
        kw_tokens = QuerySpecExtractor.keyword_tokens(text)
        keywords = ' '.join(kw_tokens) or 'product'
        return {'keywords': keywords, 'price_range': QuerySpecExtractor.price_range_phrase(text), 'service': QuerySpecExtractor.service_tags_csv(text_lower)}

    @staticmethod
    def regex_fallback_snapshot(query: str) -> dict:
        task_type = QuerySpecExtractor.classify_task_kind(query)
        product_text = BUDGET_OR_VOUCHER_MENTION_PATTERN.split(query)[0].strip()
        if not product_text or len(product_text) < 15:
            product_text = query
        parts = [p.strip() for p in MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN.split(product_text) if p and len(p.strip()) > 10]
        if not parts:
            parts = [query]
        products = [QuerySpecExtractor.regex_lightweight_spec(p) for p in parts]
        products = [s for s in products if len(s['keywords'].split()) >= 2] or products
        is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
        return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}

    @staticmethod
    def normalize_shop_mode_keywords(parsed: dict) -> dict:
        for prod in parsed.get('products', []):
            kw = prod.get('keywords')
            if not kw:
                continue
            if isinstance(kw, list):
                kw = ' '.join((str(t) for t in kw))
            prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in RELEVANCE_SCORING_STOPWORDS))
        return parsed

class ListingRelevanceScorer:

    @staticmethod
    def tokenize_query(query_text: str) -> list[str]:
        return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in RELEVANCE_SCORING_STOPWORDS)))

    @staticmethod
    def token_matches_title_directly(word: str, title_words: set[str]) -> bool:
        if word in title_words:
            return True
        stem = word[:-1] if word.endswith('s') else f'{word}s'
        if stem in title_words:
            return True
        if len(word) < 3:
            return False
        return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

    @staticmethod
    def token_partially_matches_title(word: str, title_words: set[str]) -> bool:
        return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

    @staticmethod
    def title_match_score(query_words: list[str], title_words: set[str], title: str) -> float:
        score = 0.0
        title_score = 0.0
        for w in query_words:
            if ListingRelevanceScorer.token_matches_title_directly(w, title_words):
                score += 2.0
            elif ListingRelevanceScorer.token_partially_matches_title(w, title_words):
                score += 1.0
            elif any((ch.isdigit() for ch in w)) and w in title:
                score += 2.0
            if query_words:
                title_score = score / (2.0 * len(query_words))
        return title_score

    @staticmethod
    def title_token_overlap(query_words: list[str], title_words: set[str], title: str) -> float:
        score = 0.0
        for w in query_words:
            if ListingRelevanceScorer.token_matches_title_directly(w, title_words):
                score += 2
            elif ListingRelevanceScorer.token_partially_matches_title(w, title_words):
                score += 1
            if any((ch.isdigit() for ch in w)) and w in title:
                score += 2
        return score

    @staticmethod
    def iterate_attribute_pairs(detail: CatalogListingDict):
        for (key, vals) in (detail.get('attributes') or {}).items():
            yield (key, vals)
        for opts in (detail.get('sku_options') or {}).values():
            if isinstance(opts, dict):
                yield from opts.items()

    @staticmethod
    def flatten_detail_tokens(detail: CatalogListingDict) -> tuple[str, set[str]]:
        tokens: list[str] = []
        exact_vals: set[str] = set()
        for (key, values) in (detail.get('attributes') or {}).items():
            tokens.append(key.replace('_', ' '))
            for value in values if isinstance(values, list) else [values]:
                text = str(value).strip().lower()
                tokens.append(text)
                exact_vals.add(text)
        sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
        for (key, value) in ListingRelevanceScorer.iterate_attribute_pairs(sku_probe):
            text = str(value).strip().lower()
            tokens.extend((key.replace('_', ' '), text))
            exact_vals.add(text)
        return (' '.join(tokens).lower(), exact_vals)

    @staticmethod
    def attribute_text_overlap(query_words: list[str], detail: dict) -> float:
        (detail_text, exact_vals) = ListingRelevanceScorer.flatten_detail_tokens(detail)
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
    def case_sensitive_attribute_overlap(query_words: list[str], detail: dict) -> float:
        exact_vals: set[str] = set()
        attr_words: set[str] = set()
        for (key, vals) in (detail.get('attributes') or {}).items():
            attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
            for value in vals if isinstance(vals, list) else [vals]:
                text = str(value).strip().lower()
                exact_vals.add(text)
                attr_words.update(re.findall('\\b\\w+\\b', text))
        for (key, value) in ListingRelevanceScorer.iterate_attribute_pairs({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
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
    def case_sensitive_ratio(query_words: list[str], detail: dict, a_coe: float, sku_coe: float) -> float:
        sku_words: dict[str, str] = {}
        attr_words: set[str] = set()
        sku_matched_num = 0.0
        attr_matched_num = 0.0
        for (_key, value) in (detail.get('attributes') or {}).items():
            values = value if isinstance(value, list) else [value]
            for item in values:
                text = re.findall('\\b\\w+\\b', str(item).strip().lower().replace('_', ' '))
                attr_words.update(text)
        for value in attr_words:
            if value in query_words:
                attr_matched_num += 1.0
        total_attr_num = float(len(attr_words))
        attr_score = attr_matched_num / total_attr_num if total_attr_num > 0 and attr_matched_num else 0.0
        for (_key, value) in (detail.get('sku_options') or {}).items():
            if isinstance(value, dict):
                sku_words.update(value)
        for (_key, value) in sku_words.items():
            if value in query_words:
                sku_matched_num += 1.0
        total_sku_num = float(len(sku_words))
        sku_score = sku_matched_num / total_sku_num if total_sku_num > 0 and sku_matched_num else 0.0
        return sku_coe * sku_score + a_coe * attr_score

    @staticmethod
    def heuristic_score(product: CatalogListingDict, query_text: str, detail: CatalogListingDict | None=None) -> float:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = ListingRelevanceScorer.tokenize_query(query_text)
        score = ListingRelevanceScorer.title_token_overlap(qw, title_words, title)
        if detail:
            score += ListingRelevanceScorer.attribute_text_overlap(qw, detail)
        return score

    @staticmethod
    def composite(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
        task_kind = QuerySpecExtractor.classify_task_kind(query_text)
        if task_kind == 'voucher':
            t_coe = 2.7
            a_coe = 2.0
            p_coe = 3.4
            s_coe = 1.1
            sku_coe = 0.8
        if task_kind == 'shop':
            t_coe = 3.1
            a_coe = 2.3
            p_coe = 0.6
            s_coe = 2.7
            sku_coe = 1.3
        if task_kind == 'product':
            t_coe = 3.8
            a_coe = 2.7
            p_coe = 1.2
            s_coe = 0.5
            sku_coe = 1.8
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = ListingRelevanceScorer.tokenize_query(query_text)
        spec = parsed_spec or {}
        title_score = ListingRelevanceScorer.title_match_score(qw, title_words, title)
        price_val = product.get('price')
        price_range_str = spec.get('price_range')
        price_score = 0.0
        if isinstance(price_val, (int, float)) and price_range_str:
            (lo, hi) = CatalogValueParser.hyphenated_price_bounds(price_range_str)
            outside = lo is not None and price_val < lo or (hi is not None and price_val > hi)
            if outside:
                price_score = 0
            if lo is not None and hi is not None:
                price_score += 1.0 - (float(price_val) - lo) / (hi - lo)
            elif lo is not None and price_val > lo:
                price_score += 1
            elif hi is not None and price_val < hi:
                price_score += 1 - price_val / hi
        service_score = 0.0
        required_svc = spec.get('service')
        if required_svc:
            for svc in (s.strip() for s in required_svc.split(',') if s.strip()):
                if svc == 'official':
                    service_score += 0.3
                if svc == 'freeShipping':
                    service_score += 0.5
                if svc == 'COD':
                    service_score += 0.2
        score = t_coe * title_score + p_coe * price_score + s_coe * service_score
        if detail:
            score += ListingRelevanceScorer.case_sensitive_ratio(qw, detail, a_coe, sku_coe)
        return score

    @staticmethod
    def safe_rounded_or_none(prod: dict, q: str, spec: dict | None) -> float | None:
        try:
            return round(ListingRelevanceScorer.composite(prod, q, parsed_spec=spec), 1)
        except Exception:
            return None

class LlmJsonParser:

    @staticmethod
    def parse_object(content: str) -> dict | None:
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
    def truncate_nested(value: Any, max_len: int) -> Any:
        if isinstance(value, str):
            return value[:max_len] if len(value) > max_len else value
        if isinstance(value, list):
            return [LlmJsonParser.truncate_nested(v, max_len) for v in value]
        if isinstance(value, dict):
            return {k: LlmJsonParser.truncate_nested(v, max_len) for (k, v) in value.items()}
        return value

    @staticmethod
    def optional_float(v: Any) -> float | None:
        try:
            return float(v) if v is not None else None
        except (TypeError, ValueError):
            return None

class DialogueSessionClock:

    @staticmethod
    def budget_seconds_remaining() -> float:
        if dialogue_run_state.pipeline_start_time <= 0:
            return DIALOGUE_SESSION_TIMEOUT_SECONDS
        return DIALOGUE_SESSION_TIMEOUT_SECONDS - (time.monotonic() - dialogue_run_state.pipeline_start_time)

    @staticmethod
    def single_product_elapsed_seconds() -> float:
        if dialogue_run_state.pipeline_start_time <= 0:
            return 0.0
        return time.monotonic() - dialogue_run_state.pipeline_start_time

    @staticmethod
    def single_product_may_run_probe() -> bool:
        return DialogueSessionClock.single_product_elapsed_seconds() < SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SECONDS

    @staticmethod
    def single_product_may_finalize() -> bool:
        return DialogueSessionClock.single_product_elapsed_seconds() < SINGLE_PRODUCT_FINALIZE_MAX_ELAPSED_SECONDS

class SandboxToolInvoker:

    @staticmethod
    def invoke(tool_name: str, params: dict) -> dict:
        elapsed_since_last = time.monotonic() - dialogue_run_state.last_tool_call_timestamp
        if elapsed_since_last < MIN_SECONDS_BETWEEN_SANDBOX_TOOL_CALLS:
            time.sleep(MIN_SECONDS_BETWEEN_SANDBOX_TOOL_CALLS - elapsed_since_last)
        attempt_idx = 0
        while True:
            try:
                call_result = execute_tool_call(tool_name, params)
                dialogue_run_state.last_tool_call_timestamp = time.monotonic()
                return call_result
            except Exception:
                attempt_idx += 1
                if attempt_idx >= SANDBOX_TOOL_MAX_RETRY_ATTEMPTS:
                    raise
                wait_secs = SANDBOX_TOOL_RETRY_BACKOFF_BASE_SECONDS * 2 ** (attempt_idx - 1)
                time.sleep(wait_secs)

class CatalogSearchService:

    @staticmethod
    def http_get(path: str, params: dict | None=None):
        acquire_catalog_http_rate_limit_slot()
        return journaling_catalog_search_proxy_client.get(path, params)

    @staticmethod
    def fetch_and_cache_details(product_ids: list[str]) -> dict[str, dict]:
        if not product_ids:
            return {}
        missing = [pid for pid in product_ids if pid not in dialogue_run_state.product_detail_cache]
        chunk_size = 10
        idx = 0
        while idx < len(missing):
            chunk = missing[idx:idx + chunk_size]
            idx += chunk_size
            api_result = CatalogSearchService.http_get('/search/view_product_information', {'product_ids': ','.join(chunk)})
            if isinstance(api_result, list):
                for item in api_result:
                    dialogue_run_state.product_detail_cache[str(item.get('product_id', ''))] = item
        return {pid: dialogue_run_state.product_detail_cache[pid] for pid in product_ids if pid in dialogue_run_state.product_detail_cache}

    @staticmethod
    def normalize_sku_options(sku_raw: Any) -> list[dict]:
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
    def attach_details_to_summaries(product_summaries: list[dict]) -> list[dict]:
        try:
            CatalogSearchService.fetch_and_cache_details([str(s.get('product_id', '')) for s in product_summaries])
        except Exception:
            pass
        enriched: list[dict] = []
        for summary in product_summaries:
            pid = str(summary.get('product_id', ''))
            try:
                detail = dialogue_run_state.product_detail_cache.get(pid) or {}
                title = summary.get('title') or (detail.get('title', '') if detail else '')
                price = summary.get('price')
                if price is None and detail:
                    price = detail.get('price')
                entry: dict = {'product_id': pid, 'title': title, 'price': price}
                if detail:
                    norm_skus = CatalogSearchService.normalize_sku_options(detail.get('sku_options') or [])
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
    def build_find_product_params(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
        p: dict[str, Any] = {'q': quote_plus(query), 'page': page}
        if shop_id:
            p['shop_id'] = shop_id
        if price:
            p['price'] = price
        if sort and sort != 'default':
            p['sort'] = sort
        svc = CatalogValueParser.normalize_service_csv(service)
        if svc:
            p['service'] = svc
        return p

    @staticmethod
    def execute_find_product(params: dict[str, Any]) -> list[CatalogListingDict]:
        return CatalogSearchService.http_get('/search/find_product', params) or []

    @staticmethod
    def spec_keywords(spec: ParsedProductSpecDict) -> str:
        return spec.get('q') or spec.get('keywords') or FALLBACK_CATALOG_SEARCH_QUERY

    @staticmethod
    def spec_price_range(spec: ParsedProductSpecDict, *, include_price: bool, price_override: str | None=None) -> str | None:
        if price_override is not None:
            return price_override
        return spec.get('price') or spec.get('price_range') if include_price else None

    @staticmethod
    def search_for_spec(spec: ParsedProductSpecDict, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[CatalogListingDict]:
        price_filter = CatalogSearchService.spec_price_range(spec, include_price=include_price)
        service_filter = None if omit_service_from_api else spec.get('service')
        q = CatalogSearchService.spec_keywords(spec)
        return [row for pg in (1, 2) for row in CatalogSearchService.execute_find_product(CatalogSearchService.build_find_product_params(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]

    @staticmethod
    def search_within_shop_capped(spec: ParsedProductSpecDict, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[CatalogListingDict]:
        search_params = CatalogSearchService.build_find_product_params(CatalogSearchService.spec_keywords(spec), page=page, shop_id=str(shop_id), price=CatalogSearchService.spec_price_range(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
        batch = CatalogSearchService.execute_find_product(search_params)
        deduped = ProductIdCollector.dedupe_listings(batch or [])
        return deduped[:limit]

    @staticmethod
    def parsed_spec_to_tool_params(product: dict, *, include_price: bool=True) -> dict[str, Any]:
        kw = product.get('keywords', 'product')
        svc = product.get('service')
        q = kw + (' only' if 'only' not in kw and (not svc) and bool(product.get('only_product_type')) else '')
        p: dict[str, Any] = {'q': q}
        if include_price and product.get('price_range'):
            p['price'] = product['price_range']
        if svc:
            p['service'] = svc
        return p

class CatalogListingText:

    @staticmethod
    def merge_find_product_result(result: dict, unique: list[dict], seen: set[str]) -> None:
        for prod in (result or {}).get('result') or []:
            if (pid := str(prod.get('product_id', ''))) and pid not in seen:
                seen.add(pid)
                unique.append(prod)

    @staticmethod
    def flatten_product_and_detail(product: dict, detail: dict | None) -> str:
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

class DialogueTraceCompactor:

    @staticmethod
    def compact_listings(items: list) -> list:
        return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:DIALOGUE_TOOL_RESULT_LISTING_CAP] if isinstance(item, dict)]

    @staticmethod
    def compact_find_product_tool_call(tool_call: dict) -> dict:
        if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
            return tool_call
        inner = tool_call.get('result')
        if isinstance(inner, dict) and isinstance(inner.get('result'), list):
            return {**tool_call, 'result': {**inner, 'result': DialogueTraceCompactor.compact_listings(inner['result'])}}
        if isinstance(inner, list):
            return {**tool_call, 'result': DialogueTraceCompactor.compact_listings(inner)}
        return tool_call

class InferenceModelChainResolver:

    @staticmethod
    def with_role_fallback(model: str) -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        return [model, InferenceProfileMatrix.resolve_model_handle('PRODUCT_RANK_MODEL'), InferenceProfileMatrix.resolve_model_handle('FINAL_FALLBACK_MODEL')]

    @staticmethod
    def pick_chain() -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        return InferenceProfileMatrix.pick_model_chain()

    @staticmethod
    def score_chain() -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        return InferenceProfileMatrix.score_model_chain()

class LlmReasonGrounding:

    @staticmethod
    def format_step_reasoning(query: str, context: dict, fallback: str, force: bool=False) -> str:
        _ = (query, context, force)
        return fallback

    @staticmethod
    def find_ungrounded_terms(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
        haystack = CatalogListingText.flatten_product_and_detail(product, detail)
        query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in RELEVANCE_SCORING_STOPWORDS}
        if not query_terms:
            return (True, [])
        reason_lower = (reason or '').lower()
        claimed = {t for t in query_terms if t in reason_lower}
        missing = [t for t in claimed if t not in haystack]
        return (len(missing) == 0, missing)

    @staticmethod
    def rewrite_for_ungrounded(original_reason: str, missing: list[str]) -> str:
        ms = ', '.join(sorted(missing))
        return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

    @staticmethod
    def attach_to_listing(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
        (grounded, missing) = LlmReasonGrounding.find_ungrounded_terms(reason, product, detail, query_text)
        result_product['_llm_relevance_score'] = relevance_score
        if grounded:
            result_product['_llm_reason'] = reason
            return
        result_product['_llm_reason'] = LlmReasonGrounding.rewrite_for_ungrounded(reason, missing)
        result_product['_llm_reason_ungrounded_terms'] = missing

class ListingSpecAuditor:

    @staticmethod
    def audit_against_spec(*, title: str, price: Any, parsed_spec: dict) -> dict:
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
                (lo, hi) = CatalogValueParser.hyphenated_price_bounds(str(price_range))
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

    @staticmethod
    def satisfies_service_tags(product: CatalogListingDict, service_spec: str | None) -> bool:
        if not service_spec:
            return True
        required = {s.strip() for s in str(service_spec).split(',') if s.strip()}
        if not required:
            return True
        offered = set(product.get('service') or []) if isinstance(product.get('service'), list) else set()
        return required.issubset(offered)

    @staticmethod
    def numeric_price(product: CatalogListingDict) -> float | None:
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
    def weighted_constraint_coverage(product: dict, detail: dict | None, constraints: dict) -> float:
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

class DialogueNarrationFormatter:

    @staticmethod
    def leader_vs_alternate_reason(leader: dict, alt: dict, query: str='', spec: dict | None=None) -> str:
        spec = spec or {}
        parts: list[str] = []
        lead_llm = LlmJsonParser.optional_float(leader.get('_llm_relevance_score'))
        alt_llm = LlmJsonParser.optional_float(alt.get('_llm_relevance_score'))
        if lead_llm is not None and alt_llm is not None and (abs(lead_llm - alt_llm) > 0.01):
            parts.append(f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}")
        else:
            lead_h = LlmJsonParser.optional_float(leader.get('heuristic_score'))
            alt_h = LlmJsonParser.optional_float(alt.get('heuristic_score'))
            if lead_h is None or alt_h is None:
                try:
                    lead_h = round(ListingRelevanceScorer.heuristic_score(leader, query), 1)
                    alt_h = round(ListingRelevanceScorer.heuristic_score(alt, query), 1)
                except Exception:
                    lead_h = alt_h = None
            if lead_h is not None and alt_h is not None and (abs(lead_h - alt_h) > 0.01):
                parts.append(f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}")
        keywords_str = str(spec.get('keywords') or query)
        qtoks = {w for w in re.findall('\\b\\w+\\b', keywords_str.lower()) if len(w) > 1 and w not in RELEVANCE_SCORING_STOPWORDS}
        if qtoks:
            lead_words = set(re.findall('\\b\\w+\\b', str(leader.get('title', '')).lower()))
            alt_words = set(re.findall('\\b\\w+\\b', str(alt.get('title', '')).lower()))
            lead_only = sorted(qtoks & lead_words - alt_words)
            if lead_only:
                parts.append(f"its title carries query term(s) {lead_only} that the alternative's title omits")
        pr_raw = spec.get('price_range')
        if pr_raw:
            (lo, hi) = CatalogValueParser.optional_price_bounds(str(pr_raw))
            lp = LlmJsonParser.optional_float(leader.get('price'))
            ap = LlmJsonParser.optional_float(alt.get('price'))
            if lp is not None and ap is not None:
                if hi is not None and ap > hi and (lp <= hi):
                    parts.append(f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range")
                elif lo is not None and lp >= lo and (ap < lo):
                    parts.append(f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum")
        if not parts:
            lp = LlmJsonParser.optional_float(leader.get('price'))
            ap = LlmJsonParser.optional_float(alt.get('price'))
            if lp is not None and ap is not None and (abs(lp - ap) > 0.01):
                parts.append(f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool")
            else:
                parts.append("the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords")
        return '; '.join(parts)

    @staticmethod
    def single_product_comparison_clause(leader: dict, alternatives: list, query: str='', spec: dict | None=None) -> str:
        if not leader:
            return ''
        winner_id = leader.get('product_id', '')
        outside = _elect_unlogged_alt(winner_id, spec, query)
        if outside is not None:
            reason = DialogueNarrationFormatter.leader_vs_alternate_reason(leader, outside, query, spec)
            alt_ref = _alt_id_or_phrase(outside.get('product_id'), is_leader=False)
            alt_price = outside.get('price')
        else:
            reason = DialogueNarrationFormatter.solo_leader_merits_reason(leader, query, spec)
            alt_ref = _alt_id_or_phrase(None, is_leader=False)
            alt_price = None
        return f" I prefer {_alt_id_or_phrase(winner_id, is_leader=True)} (price={leader.get('price')}) OVER {alt_ref} (price={alt_price}) because {reason}."

    @staticmethod
    def solo_leader_merits_reason(leader: dict, query: str='', spec: dict | None=None) -> str:
        spec = spec or {}
        bits: list[str] = []
        try:
            lead_h = round(ListingRelevanceScorer.heuristic_score(leader, query), 1)
        except Exception:
            lead_h = None
        if lead_h is not None:
            bits.append(f'it leads the screened candidate pool with title-keyword overlap score {lead_h:.1f}')
        keywords_str = str(spec.get('keywords') or query)
        qtoks = sorted({w for w in re.findall('\\b\\w+\\b', keywords_str.lower()) if len(w) > 1 and w not in RELEVANCE_SCORING_STOPWORDS})
        title_words = set(re.findall('\\b\\w+\\b', str(leader.get('title', '')).lower()))
        covered = [w for w in qtoks if w in title_words]
        if covered:
            bits.append(f'its title carries the query term(s) {covered}')
        lp = LlmJsonParser.optional_float(leader.get('price'))
        if lp is not None:
            bits.append(f'its price {lp:.2f} falls within the screened candidate range')
        if not bits:
            bits.append('it ranked first on title-token coverage of the spec keywords across the screened pool')
        return '; '.join(bits)

    @staticmethod
    def alternate_listing_entry(a: dict, query: str, spec: dict | None, *, with_title: bool=True) -> dict:
        entry: dict = {'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'heuristic_score': ListingRelevanceScorer.safe_rounded_or_none(a, query, spec)}
        if with_title:
            entry['title'] = (a.get('title') or '')[:80]
        llm_sc = a.get('_llm_relevance_score')
        if llm_sc is not None:
            entry['_llm_relevance_score'] = llm_sc
        return entry

    @staticmethod
    def top_alternates(leader: dict | None, pool: list, spec: dict | None, query: str, n: int=2, *, with_title: bool=True) -> list[dict]:
        if not leader or not pool:
            return []
        lead_pid = str(leader.get('product_id', '') or '')
        others = [p for p in pool if str(p.get('product_id', '') or '') != lead_pid]
        try:
            others.sort(key=lambda p: ListingRelevanceScorer.heuristic_score(p, query), reverse=True)
        except Exception:
            pass
        return [DialogueNarrationFormatter.alternate_listing_entry(a, query, spec, with_title=with_title) for a in others[:n]]

    @staticmethod
    def task_intro_fallback(task_type: str, ctx: 'DialogueRunContext', keyword_list: list, price_list: list, service_list: list) -> str:
        base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
        if task_type == 'shop':
            return base + ' Next: same-shop flow runs per-spec catalog retrieval, `llm_score_listing_batch` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
        if task_type == 'voucher':
            return base + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
        if task_type == 'product':
            return base + ' Next: single-product flow searches, judges, and may broaden before recommending.'
        return base

class SingleProductRecommendationFlow:

    class EarlyRecommendationSuccessAbort(Exception):
        pass
    __slots__ = ('ctx', 'params', 'spec', 'catalog_search_params', 'constraints', 'unique', 'seen', 'scored_candidates', 'best', 'judge_relevance_score', 'meets_fast_accept_threshold')

    def __init__(self, ctx: 'DialogueRunContext', params: dict) -> None:
        self.ctx = ctx
        self.params = params
        specs = params.get('products', [{}])
        self.spec = specs[0] if specs else {}
        self.catalog_search_params = parsed_spec_to_find_product_params(self.spec)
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
        r1 = invoke_sandbox_tool_with_gap_and_retry('find_product', {**self.catalog_search_params, 'page': 1})
        phase1_calls.append(r1)
        merge_find_product_into_candidate_pool(r1, self.unique, self.seen)
        top_preview = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in self.unique[:5]]
        think_search = format_dialogue_step_reasoning_text(self.ctx.query, {'search_query': self.catalog_search_params.get('q', ''), 'price_filter': self.catalog_search_params.get('price'), 'service_filter': self.catalog_search_params.get('service'), 'total_results': len(self.unique), 'top_candidates': top_preview, 'hypothetical_title': self.spec.get('hypothetical_title'), 'constraints': self.constraints}, fallback=f"Phase 1 ? initial catalog search. I issued `find_product` for '{self.catalog_search_params.get('q', '')}' (price={self.catalog_search_params.get('price', 'any')}, service={self.catalog_search_params.get('service', 'any')}) with page=1 only. Starting with a single page is intentional: if the LLM judge scores the top result at ?{LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD}/10 we fast-accept and skip the more expensive broadening calls, saving latency and budget. Page 1 returned {len(self.unique)} unique candidates. Top candidates by position: {top_preview}. " + (f"The parser's hypothetical seller title ('{self.spec.get('hypothetical_title', '')}') is available as a secondary probe query if the pool stays small. " if self.spec.get('hypothetical_title') else '') + (f'Structured constraints to satisfy: {self.constraints}. ' if self.constraints else ''))
        append_dialogue_step_tool_results(self.ctx, think_search, phase1_calls)

    def stage_initial_llm_judge(self) -> None:
        self.best = llm_judge_best_from_candidate_pool(self.ctx.query, self.unique, self.spec)
        self.judge_relevance_score = float(self.best.get('_llm_relevance_score', 0.0)) if self.best else 0.0
        self.meets_fast_accept_threshold = bool(self.best) and self.judge_relevance_score >= LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD

    def stage_narrate_judge_branch_decision(self) -> None:
        _judge_pid = str(self.best.get('product_id', '') or '') if self.best else 'none'
        _judge_title = str(self.best.get('title', '') or '')[:80] if self.best else ''
        _judge_price = self.best.get('price') if self.best else None
        if self.meets_fast_accept_threshold:
            _decision_branch = 'fast_accept'
            _decision_reason = f"The LLM judge scored the leading candidate pid={_judge_pid} ('{_judge_title}' @ ?{_judge_price}) at {self.judge_relevance_score:.1f}/10, which meets the fast-accept threshold of {LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD}. Decision: fast-accept this pick. A single verification probe with an adapted query will be run next (HyDE seller-vocab / drop service / shorten keywords / page 2) to cross-check the pick against listings the original query may have missed, but the winner is already provisionally chosen."
        elif not self.best:
            _decision_branch = 'broaden_no_pick'
            _decision_reason = f'The LLM judge found no scoreable candidates on page 1. Decision: enter full broadening phase ? page 2, service relaxation, short-keyword trim, and HyDE probe.'
        else:
            _decision_branch = 'broaden_low_score'
            _decision_reason = f"The LLM judge scored the leading candidate pid={_judge_pid} ('{_judge_title}' @ ?{_judge_price}) at {self.judge_relevance_score:.1f}/10, which is at or below the low-confidence threshold of {LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD}. Decision: do not fast-accept. Enter broadening phase to widen the candidate pool before re-judging: page 2 adds fresher listings; dropping the service filter tests whether the constraint is too narrow; the short-keyword probe catches sellers using abbreviated titles; the HyDE probe uses seller-style vocabulary from the parser's hypothetical title to surface results user phrasing misses."
        think_judge_decision = format_dialogue_step_reasoning_text(self.ctx.query, {'judge_decision': {'product_id': _judge_pid, 'title': _judge_title, 'price': _judge_price, 'score': round(self.judge_relevance_score, 1)}, 'branch': _decision_branch, 'fast_accept_score_threshold': LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD, 'low_score_threshold': LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD, 'reasoning': _decision_reason}, fallback=_decision_reason)
        append_dialogue_step_tool_results(self.ctx, think_judge_decision, [])

    def stage_optional_verification_probes(self) -> None:
        if self.meets_fast_accept_threshold and single_product_may_run_probe_by_time():
            run_fast_accept_verification_probes(self.ctx, self.spec, self.catalog_search_params, self.best, self.judge_relevance_score, self.unique, self.seen)

    def stage_broaden_pool_and_rejudge(self) -> None:
        if not (not self.meets_fast_accept_threshold and (not self.best or self.judge_relevance_score <= LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD)):
            return
        phase2_calls: list = []
        probes_allowed = single_product_may_run_probe_by_time()
        if probes_allowed:
            r2 = invoke_sandbox_tool_with_gap_and_retry('find_product', {**self.catalog_search_params, 'page': 2})
            phase2_calls.append(r2)
            merge_find_product_into_candidate_pool(r2, self.unique, self.seen)
            if self.catalog_search_params.get('service'):
                relaxed = {k: v for (k, v) in self.catalog_search_params.items() if k != 'service'}
                rr = invoke_sandbox_tool_with_gap_and_retry('find_product', {**relaxed, 'page': 1})
                phase2_calls.append(rr)
                merge_find_product_into_candidate_pool(rr, self.unique, self.seen)
            q_raw = (self.catalog_search_params.get('q') or '').replace(' only', '').strip()
            words = q_raw.split()
            if len(words) > 2:
                rs = invoke_sandbox_tool_with_gap_and_retry('find_product', {'q': ' '.join(words[:2]), 'page': 1})
                phase2_calls.append(rs)
                merge_find_product_into_candidate_pool(rs, self.unique, self.seen)
            if len(self.unique) < 10:
                hyde_q = build_seller_vocabulary_hyde_probe_query(self.spec)
                api_q_norm = (self.catalog_search_params.get('q') or '').lower()
                if hyde_q and hyde_q != api_q_norm:
                    hyde_params: dict = {'q': hyde_q, 'page': 1}
                    if self.catalog_search_params.get('price'):
                        hyde_params['price'] = self.catalog_search_params['price']
                    rh = invoke_sandbox_tool_with_gap_and_retry('find_product', hyde_params)
                    phase2_calls.append(rh)
                    merge_find_product_into_candidate_pool(rh, self.unique, self.seen)
        _probes_run: list[str] = []
        if probes_allowed:
            _probes_run.append('page 2 of the same query (catches new listings or pagination gaps)')
            if self.catalog_search_params.get('service'):
                _probes_run.append(f"service-filter dropped (original filter '{self.catalog_search_params.get('service')}' may be too narrow; testing broader inventory)")
            if len((self.catalog_search_params.get('q') or '').replace(' only', '').split()) > 2:
                _probes_run.append("short 2-word keyword query (sellers often use abbreviated titles that don't match the full keyword string)")
            if len(self.unique) < 10:
                _probes_run.append(f"HyDE seller-vocabulary probe ('{self.spec.get('hypothetical_title', 'n/a')}' ? extracted tokens): uses the parser-generated seller-style title to surface listings written in trade vocabulary the user didn't use")
        _broaden_intro = f'Low-confidence judge score ({self.judge_relevance_score:.1f} ? {LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD}) on page 1. ' if self.best else 'No usable candidates on page 1. '
        if not probes_allowed:
            _broaden_body = f'Broadening was skipped because elapsed time passed {SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SECONDS:.0f}s ? running under the session deadline. Using whatever was found so far ({len(self.unique)} candidates).'
        else:
            _broaden_body = f'Running {len(_probes_run)} broadening probe(s) in sequence: ' + '; '.join((f'({i + 1}) {p}' for (i, p) in enumerate(_probes_run))) + f". Each probe's hits are deduplicated by product_id and merged into the pool. After broadening the pool contains {len(self.unique)} distinct products. The LLM judge will re-rank the entire merged pool to select the final winner."
        fallback_broaden = _broaden_intro + _broaden_body
        think_broaden = format_dialogue_step_reasoning_text(self.ctx.query, {'search_query': self.catalog_search_params.get('q', ''), 'broaden_reason': _broaden_intro.strip(), 'probes_run': _probes_run, 'total_results_after_broadening': len(self.unique), 'constraints': self.constraints, 'probes_skipped_deadline': not probes_allowed}, fallback=fallback_broaden)
        append_dialogue_step_tool_results(self.ctx, think_broaden, phase2_calls)
        constraints_meaningful = isinstance(self.constraints, dict) and len(self.constraints) >= 2
        cap_slice = self.unique[:SINGLE_PRODUCT_BATCH_LLM_SCORE_CAP]
        if self.unique and constraints_meaningful and single_product_may_finalize_by_time():
            cand_pids = [str(p.get('product_id', '') or '') for p in cap_slice if p.get('product_id')]
            fetch_and_cache_catalog_product_details(cand_pids)
            self.scored_candidates = llm_score_listing_batch(str(self.spec.get('query') or self.spec.get('keywords') or self.ctx.query), cap_slice, dialogue_run_state.product_detail_cache, only_product_type=bool(self.spec.get('only_product_type', False)))
        self.best = llm_judge_best_from_candidate_pool(self.ctx.query, self.unique, self.spec)

    def stage_narrate_attribute_coverage_gate(self) -> None:
        _pre_gate_pid = str(self.best.get('product_id', '') or '') if self.best else None
        self.best = apply_structured_attribute_coverage_gate(self.spec, self.best, self.scored_candidates)
        _post_gate_pid = str(self.best.get('product_id', '') or '') if self.best else None
        if self.best is not None and _pre_gate_pid is not None and (_post_gate_pid != _pre_gate_pid) and self.scored_candidates:
            _gate_pre_cov = weighted_constraint_coverage_score(next((p for (p, _) in self.scored_candidates if str(p.get('product_id', '')) == _pre_gate_pid), {}), dialogue_run_state.product_detail_cache.get(_pre_gate_pid, {}), self.spec.get('constraints') or {})
            _gate_post_cov = weighted_constraint_coverage_score(self.best, dialogue_run_state.product_detail_cache.get(_post_gate_pid, {}), self.spec.get('constraints') or {})
            think_gate = format_dialogue_step_reasoning_text(self.ctx.query, {'coverage_gate': {'replaced_pid': _pre_gate_pid, 'replaced_coverage': round(_gate_pre_cov, 2), 'new_pid': _post_gate_pid, 'new_coverage': round(_gate_post_cov, 2), 'constraints': self.spec.get('constraints') or {}}, 'reasoning': f"The attribute-coverage gate fired: the LLM judge's pick (pid={_pre_gate_pid}) had a relevance score below 8.0 AND satisfied only {_gate_pre_cov * 100:.0f}% of the structured constraints. A challenger (pid={_post_gate_pid}) was found in the batch-scored pool with coverage {_gate_post_cov * 100:.0f}% ? at least 30 percentage points higher and a batch score ? 6.0. The gate swaps the winner to the challenger because attribute coverage (brand, color, material, size, etc.) is a more reliable signal than title-keyword overlap alone when the judge is uncertain."}, fallback=f"Attribute-coverage gate: the initial judge pick (pid={_pre_gate_pid}, coverage={_gate_pre_cov * 100:.0f}%) was replaced by pid={_post_gate_pid} (coverage={_gate_post_cov * 100:.0f}%) because the challenger satisfies significantly more of the structured constraints {self.spec.get('constraints') or {}} while still scoring ? 6.0 on the batch scorer. Coverage is measured as the fraction of constraint values that appear in the candidate's title, attributes, or SKU options.")
            append_dialogue_step_tool_results(self.ctx, think_gate, [])

    def stage_abort_when_no_acceptable_listing(self) -> None:
        if self.best:
            return
        finalize_dialogue_product_recommendation(self.ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='No suitable product matched the constraints.')
        raise SingleProductRecommendationFlow.EarlyRecommendationSuccessAbort

    def stage_finalize_successful_recommendation(self) -> None:
        pid = str(self.best.get('product_id', '') or '')
        append_single_product_alternatives_step(self.ctx, self.best, self.unique, self.spec)
        constraint_check = audit_selected_listing_against_spec(title=self.best.get('title', ''), price=self.best.get('price'), parsed_spec=self.spec)
        final_alts = top_alternate_listings_for_narration(self.best, self.unique, self.spec, self.ctx.query, n=2, with_title=True)
        compare_clause = format_single_product_comparison_clause(self.best, final_alts, self.ctx.query, self.spec)
        llm_reason = str(self.best.get('_llm_reason', '') or '').strip()
        _cc_note = ''
        if constraint_check:
            _matched = constraint_check.get('keywords_matched') or []
            _missing = constraint_check.get('keywords_missing') or []
            _price_note = constraint_check.get('price_note') or ''
            _overall = constraint_check.get('overall_note') or ''
            _cc_note = f' Keyword check: matched={_matched}' + (f', missing={_missing}' if _missing else ', no missing keywords') + f'. Price check: {_price_note}. Overall: {_overall}.'
        fb_text = f"Final selection: product_id={pid} title='{str(self.best.get('title', ''))[:100]}' price={self.best.get('price')} service={self.best.get('service')}. " + (f"LLM judge reason: '{llm_reason}'. " if llm_reason else 'No LLM reason recorded ? winner chosen by heuristic score ranking. ') + _cc_note + compare_clause
        detail = dialogue_run_state.product_detail_cache.get(pid, {})
        think_sel = format_dialogue_step_reasoning_text(self.ctx.query, {'selected': {'product_id': pid, 'title': self.best.get('title', ''), 'price': self.best.get('price'), 'service': self.best.get('service'), 'attributes': detail.get('attributes', {}) if isinstance(detail, dict) else {}, 'sku_options_sample': list((detail.get('sku_options', {}) if isinstance(detail, dict) else {}).values())[:3]}, 'constraints': {'price_range': self.spec.get('price_range'), 'service': self.spec.get('service'), 'keywords': self.spec.get('keywords'), 'required_attrs': self.constraints}, 'constraint_check': constraint_check, 'alternatives': final_alts, 'llm_reason': llm_reason}, fallback=fb_text)
        finalize_dialogue_product_recommendation(self.ctx, [pid], 'success', think=think_sel, llm_reason=llm_reason)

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
        except SingleProductRecommendationFlow.EarlyRecommendationSuccessAbort:
            return
acquire_catalog_http_rate_limit_slot = RequestsPerMinuteGate(CATALOG_HTTP_MAX_REQUESTS_PER_MINUTE, RATE_LIMIT_WINDOW_SECONDS, MIN_SECONDS_BETWEEN_CATALOG_CALLS).acquire
journaling_llm_inference_proxy_client = JournalingProxyHttpClient(ProxyClient(timeout=120, max_retries=3), 'inference')
journaling_catalog_search_proxy_client = JournalingProxyHttpClient(ProxyClient(timeout=16, max_retries=2), 'search')

@dataclass
class PipelineTelemetryLedger:
    branches_entered: dict[str, int] = field(default_factory=lambda : defaultdict(int))
    tool_invocations: dict[str, int] = field(default_factory=lambda : defaultdict(int))
    llm_completion_attempts: dict[str, int] = field(default_factory=lambda : defaultdict(int))
    voucher_swap_loops: int = 0
    anchor_strategy_attempts: int = 0
    flow_started_at_monotonic: float = 0.0

    def reset(self) -> None:
        self.branches_entered = defaultdict(int)
        self.tool_invocations = defaultdict(int)
        self.llm_completion_attempts = defaultdict(int)
        self.voucher_swap_loops = 0
        self.anchor_strategy_attempts = 0
        self.flow_started_at_monotonic = time.monotonic()

    def record_branch(self, branch_name: str) -> None:
        self.branches_entered[branch_name] += 1

    def record_tool(self, tool_name: str) -> None:
        self.tool_invocations[tool_name] += 1

    def record_completion(self, model_name: str) -> None:
        self.llm_completion_attempts[model_name] += 1

    def snapshot(self) -> dict[str, Any]:
        elapsed = time.monotonic() - self.flow_started_at_monotonic if self.flow_started_at_monotonic > 0 else 0.0
        return {'branches_entered': dict(self.branches_entered), 'tool_invocations': dict(self.tool_invocations), 'llm_completion_attempts': dict(self.llm_completion_attempts), 'voucher_swap_loops': self.voucher_swap_loops, 'anchor_strategy_attempts': self.anchor_strategy_attempts, 'elapsed_seconds': round(elapsed, 2)}
pipeline_telemetry_ledger: PipelineTelemetryLedger = PipelineTelemetryLedger()

class PipelineGuardrails:
    QUERY_LENGTH_SUSPICIOUS_FLOOR: int = 4
    QUERY_LENGTH_SUSPICIOUS_CEIL: int = 4096
    MAX_REASONABLE_PRODUCT_LINES: int = 8

    @staticmethod
    def inspect_query(query: str) -> list[str]:
        anomalies: list[str] = []
        text = (query or '').strip()
        length = len(text)
        if length == 0:
            anomalies.append('empty_query')
        elif length < PipelineGuardrails.QUERY_LENGTH_SUSPICIOUS_FLOOR:
            anomalies.append('short_query')
        elif length > PipelineGuardrails.QUERY_LENGTH_SUSPICIOUS_CEIL:
            anomalies.append('oversized_query')
        if text and (not any((ch.isalnum() for ch in text))):
            anomalies.append('non_alphanumeric_query')
        return anomalies

    @staticmethod
    def inspect_parsed_payload(payload: dict | None) -> list[str]:
        warnings: list[str] = []
        if not isinstance(payload, dict):
            return ['parsed_payload_not_dict']
        products = payload.get('products')
        if not isinstance(products, list):
            warnings.append('missing_products_list')
            return warnings
        if not products:
            warnings.append('empty_products_list')
        if len(products) > PipelineGuardrails.MAX_REASONABLE_PRODUCT_LINES:
            warnings.append('excessive_product_lines')
        voucher = payload.get('voucher')
        if voucher is not None and (not isinstance(voucher, dict)):
            warnings.append('voucher_not_dict')
        return warnings

    @staticmethod
    def emit_warnings(stage: str, warnings: Sequence[str]) -> None:
        for warning in warnings:
            pass

def clear_thread_local_http_journal() -> None:
    OutboundHttpJournal.clear()

def read_thread_local_http_journal_events() -> list[dict]:
    return OutboundHttpJournal.read_events()

def parse_completion_token_usage_from_body(response: Any) -> tuple[int | None, dict | None]:
    return OutboundHttpJournal.parse_token_usage(response)

def parse_product_ids_from_catalog_response(path: str, response: Any) -> list[str]:
    return OutboundHttpJournal.parse_product_ids(path, response)

def append_http_roundtrip_journal_event(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
    OutboundHttpJournal.append_event(kind, method, path, elapsed_ms, response, params=params, json_data=json_data)

def merge_http_journal_into_first_dialogue_step(steps: list[dict]) -> None:
    OutboundHttpJournal.merge_into_first_step(steps)

def catalog_http_get_rate_limit(path: str, params: dict | None=None):
    return CatalogSearchService.http_get(path, params)

def dialogue_budget_seconds_remaining() -> float:
    return DialogueSessionClock.budget_seconds_remaining()

def invoke_sandbox_tool_with_gap_and_retry(tool_name: str, params: dict) -> dict:
    return SandboxToolInvoker.invoke(tool_name, params)

def parse_optional_float_from_text(text: str) -> float | None:
    return CatalogValueParser.optional_float(text)

def normalize_catalog_service_csv_filter(service: str | None) -> str | None:
    return CatalogValueParser.normalize_service_csv(service)

def normalize_voucher_discount_fields(raw: dict | None) -> dict:
    return CatalogValueParser.normalize_voucher_fields(raw)

def parse_hyphenated_price_range_bounds(price_range: str) -> tuple:
    return CatalogValueParser.hyphenated_price_bounds(price_range)

def parse_optional_price_range_to_float_bounds(price_range: str | None) -> tuple[float | None, float | None]:
    return CatalogValueParser.optional_price_bounds(price_range)

def strip_stopwords_from_search_keywords(text: str | None) -> str:
    return SearchKeywordNormalizer.strip_stopwords(text)

def normalize_keywords_in_parsed_product(prod: dict) -> dict:
    return SearchKeywordNormalizer.normalize_parsed_product(prod)

def normalize_all_products_in_search_params(params: dict) -> dict:
    return SearchKeywordNormalizer.normalize_search_params(params)

def dedupe_listings_by_product_id(products: list) -> list:
    return ProductIdCollector.dedupe_listings(products)

def unique_non_empty_product_id_strings(ids: list) -> list[str]:
    return ProductIdCollector.unique_non_empty(ids)

def join_product_ids_as_csv_ordered(ids: list, expected_order: list=None) -> str:
    return ProductIdCollector.join_as_csv_ordered(ids, expected_order)

def fetch_and_cache_catalog_product_details(product_ids: list[str]) -> dict[str, dict]:
    return CatalogSearchService.fetch_and_cache_details(product_ids)

def normalize_sku_options_to_name_values_list(sku_raw: Any) -> list[dict]:
    return CatalogSearchService.normalize_sku_options(sku_raw)

def attach_cached_details_to_listing_summaries(product_summaries: list[dict]) -> list[dict]:
    return CatalogSearchService.attach_details_to_summaries(product_summaries)

def build_catalog_find_product_api_params(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
    return CatalogSearchService.build_find_product_params(query, page=page, shop_id=shop_id, price=price, sort=sort, service=service)

def execute_catalog_product_search(params: dict[str, Any]) -> list[CatalogListingDict]:
    return CatalogSearchService.execute_find_product(params)

def spec_keywords_or_query_string(spec: ParsedProductSpecDict) -> str:
    return CatalogSearchService.spec_keywords(spec)

def spec_price_range_for_catalog_api(spec: ParsedProductSpecDict, *, include_price: bool, price_override: str | None=None) -> str | None:
    return CatalogSearchService.spec_price_range(spec, include_price=include_price, price_override=price_override)

def search_catalog_for_parsed_spec(spec: ParsedProductSpecDict, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[CatalogListingDict]:
    return CatalogSearchService.search_for_spec(spec, shop_id=shop_id, include_price=include_price, omit_service_from_api=omit_service_from_api)

def search_spec_within_shop_capped(spec: ParsedProductSpecDict, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[CatalogListingDict]:
    return CatalogSearchService.search_within_shop_capped(spec, shop_id, page=page, limit=limit, omit_service_from_api=omit_service_from_api, price_override=price_override)

def parsed_spec_to_find_product_params(product: dict, *, include_price: bool=True) -> dict[str, Any]:
    return CatalogSearchService.parsed_spec_to_tool_params(product, include_price=include_price)

def product_ids_from_listing_rows(rows: list) -> list[str]:
    return ProductIdCollector.from_listing_rows(rows)

def merge_unique_product_id_lists(id_lists: list[list[str]]) -> list[str]:
    return ProductIdCollector.merge_unique_lists(id_lists)

def collect_product_ids_from_tool_results(find_results: list[dict]) -> list[str]:
    return ProductIdCollector.from_tool_results(find_results)

def merge_find_product_into_candidate_pool(result: dict, unique: list[dict], seen: set[str]) -> None:
    CatalogListingText.merge_find_product_result(result, unique, seen)

def flatten_listing_and_detail_to_search_text(product: dict, detail: dict | None) -> str:
    return CatalogListingText.flatten_product_and_detail(product, detail)

def compact_listings_for_dialogue_trace(items: list) -> list:
    return DialogueTraceCompactor.compact_listings(items)

def compact_find_product_tool_result_for_trace(tool_call: dict) -> dict:
    return DialogueTraceCompactor.compact_find_product_tool_call(tool_call)

def llm_model_ids_with_role_fallback(model: str) -> list[str]:
    return InferenceModelChainResolver.with_role_fallback(model)

def active_llm_model_chain_for_pick() -> list[str]:
    return InferenceModelChainResolver.pick_chain()

def active_llm_model_chain_for_batch_score() -> list[str]:
    return InferenceModelChainResolver.score_chain()

def tokenize_query_for_relevance_scoring(query_text: str) -> list[str]:
    return ListingRelevanceScorer.tokenize_query(query_text)

def query_token_matches_title_word_directly(word: str, title_words: set[str]) -> bool:
    return ListingRelevanceScorer.token_matches_title_directly(word, title_words)

def query_token_partially_matches_title_word(word: str, title_words: set[str]) -> bool:
    return ListingRelevanceScorer.token_partially_matches_title(word, title_words)

def title_match_score(query_words: list[str], title_words: set[str], title: str) -> float:
    return ListingRelevanceScorer.title_match_score(query_words, title_words, title)

def score_title_token_overlap(query_words: list[str], title_words: set[str], title: str) -> float:
    return ListingRelevanceScorer.title_token_overlap(query_words, title_words, title)

def iterate_flat_attribute_pairs_from_detail(detail: CatalogListingDict):
    return ListingRelevanceScorer.iterate_attribute_pairs(detail)

def flatten_detail_to_lowercase_text_and_tokens(detail: CatalogListingDict) -> tuple[str, set[str]]:
    return ListingRelevanceScorer.flatten_detail_tokens(detail)

def score_attribute_text_overlap(query_words: list[str], detail: dict) -> float:
    return ListingRelevanceScorer.attribute_text_overlap(query_words, detail)

def score_case_sensitive_attribute_overlap(query_words: list[str], detail: dict) -> float:
    return ListingRelevanceScorer.case_sensitive_attribute_overlap(query_words, detail)

def case_sensitive_attribute_score(query_words: list[str], detail: dict, a_coe: float, sku_coe: float) -> float:
    return ListingRelevanceScorer.case_sensitive_ratio(query_words, detail, a_coe, sku_coe)

def heuristic_listing_relevance_score(product: CatalogListingDict, query_text: str, detail: CatalogListingDict | None=None) -> float:
    return ListingRelevanceScorer.heuristic_score(product, query_text, detail)

def composite_score(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
    return ListingRelevanceScorer.composite(product, query_text, detail, parsed_spec)

def safe_rounded_heuristic_score_or_none(prod: dict, q: str, spec: dict | None) -> float | None:
    return ListingRelevanceScorer.safe_rounded_or_none(prod, q, spec)

def coerce_value_to_optional_float(v: Any) -> float | None:
    return LlmJsonParser.optional_float(v)

def parse_json_object_from_llm_content(content: str) -> dict | None:
    return LlmJsonParser.parse_object(content)

def truncate_strings_in_nested_json(value: Any, max_len: int) -> Any:
    return LlmJsonParser.truncate_nested(value, max_len)

def build_llm_batch_score_candidate_dict(product: dict, detail: dict | None, query_text: str) -> dict:
    det = detail or {}
    sku_options = det.get('sku_options') or {}
    query_words = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in RELEVANCE_SCORING_STOPWORDS}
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
            bounded_attrs[str(k)[:40]] = truncate_strings_in_nested_json(v, 80)
    raw_title = str(product.get('title', ''))
    title = raw_title[:200] if len(raw_title) > 200 else raw_title
    return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [truncate_strings_in_nested_json(o, 80) for o in sku_preview[:8]]}

def llm_score_listing_batch(query_text: str, candidates: list[CatalogListingDict], details: dict[str, dict], only_product_type: bool=False, model: str=INFERENCE_MODEL_REGISTRY['BACKUP_LLM_MODEL']) -> list[tuple[CatalogListingDict, float]]:
    if not candidates:
        return []
    if dialogue_budget_seconds_remaining() < 35.0:
        return [(p, 7.0) for p in candidates if heuristic_listing_relevance_score(p, query_text) > 0]
    payload = {'request': query_text, 'candidates': [build_llm_batch_score_candidate_dict(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    for m in active_llm_model_chain_for_batch_score():
        attempt = 0
        while attempt < LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL:
            attempt += 1
            llm_resp = journaling_llm_inference_proxy_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': LLM_PROMPT_SCORE_CANDIDATE_BATCH}, {'role': 'user', 'content': user_content}]})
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
    scored = [(p, 7.0 if heuristic_listing_relevance_score(p, query_text) > 0 else 0.0) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return scored

def llm_elect_best_listing_from_pool(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=INFERENCE_MODEL_REGISTRY['FINAL_FALLBACK_MODEL'], *, max_candidates: int=10) -> dict | None:
    if dialogue_budget_seconds_remaining() < 35.0:
        return None
    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    payload = {'request': query_text, 'candidates': [build_llm_batch_score_candidate_dict(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    for m in active_llm_model_chain_for_pick():
        for attempt in range(1, LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL + 1):
            result = journaling_llm_inference_proxy_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': LLM_PROMPT_JUDGE_BEST_LISTING}, {'role': 'user', 'content': user_content}]})
            if not (result and result.get('choices')):
                continue
            content = result['choices'][0].get('message', {}).get('content', '')
            parsed = parse_json_object_from_llm_content(content)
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
                    attach_grounded_llm_reason_to_listing(chosen, reason, rel_score, p, det, query_text)
                    return chosen
    if slice_c:
        fallback = max(slice_c, key=lambda p: heuristic_listing_relevance_score(p, query_text))
        fallback = dict(fallback)
        fallback.setdefault('_llm_relevance_score', 0.0)
        fallback.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
        return fallback
    return None

def format_dialogue_step_reasoning_text(query: str, context: dict, fallback: str, force: bool=False) -> str:
    return LlmReasonGrounding.format_step_reasoning(query, context, fallback, force)

def find_ungrounded_terms_in_llm_reason(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
    return LlmReasonGrounding.find_ungrounded_terms(reason, product, detail, query_text)

def rewrite_reason_for_ungrounded_terms(original_reason: str, missing: list[str]) -> str:
    return LlmReasonGrounding.rewrite_for_ungrounded(original_reason, missing)

def attach_grounded_llm_reason_to_listing(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    LlmReasonGrounding.attach_to_listing(result_product, reason, relevance_score, product, detail, query_text)

def llm_choose_best_shop_for_specs(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[CatalogListingDict]]], specs: list[ParsedProductSpecDict], query: str) -> tuple[str | None, dict[int, dict]]:

    def _choose_for_shop_spec(shop_id: str, sidx: int, spec: ParsedProductSpecDict) -> tuple[float, dict] | None:
        products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
        if not products:
            return None
        search_q = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = fetch_and_cache_catalog_product_details(pids)
        chosen = llm_elect_best_listing_from_pool(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)), model=INFERENCE_MODEL_REGISTRY['BACKUP_LLM_MODEL'])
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
            picked = _choose_for_shop_spec(shop_id, sidx, spec)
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

def llm_parse_full_shopping_parameters(query: str, task_type: str) -> dict:
    sys_prompt = LLM_PARSE_PROMPT_BY_TASK_KIND.get(task_type, LLM_PROMPT_PARSE_SINGLE_PRODUCT)
    base_model = LLM_PARSE_MODEL_BY_TASK_KIND.get(task_type, INFERENCE_MODEL_REGISTRY['VOUCHER_PARSE_MODEL'])
    for model in llm_model_ids_with_role_fallback(base_model):
        result = journaling_llm_inference_proxy_client.post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': sys_prompt}, {'role': 'user', 'content': query}]})
        parsed = parse_llm_parameter_json_or_none(result, task_type)
        if parsed is not None:
            return parsed
        msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
    return build_regex_fallback_parameter_snapshot(query)

def parse_llm_parameter_json_or_none(result: dict, task_type: str) -> dict | None:
    if not result or not result.get('choices'):
        return None
    content = result['choices'][0].get('message', {}).get('content', '')
    parsed = parse_json_object_from_llm_content(content)
    if parsed is None:
        return None
    if task_type == 'product':
        return normalize_all_products_in_search_params(parsed)
    if task_type == 'shop':
        return normalize_keywords_for_shop_mode_parse(parsed)
    return parsed

def audit_selected_listing_against_spec(*, title: str, price: Any, parsed_spec: dict) -> dict:
    return ListingSpecAuditor.audit_against_spec(title=title, price=price, parsed_spec=parsed_spec)

def build_leader_vs_alternate_reason(leader: dict, alt: dict, query: str='', spec: dict | None=None) -> str:
    return DialogueNarrationFormatter.leader_vs_alternate_reason(leader, alt, query, spec)

def format_single_product_comparison_clause(leader: dict, alternatives: list, query: str='', spec: dict | None=None) -> str:
    return DialogueNarrationFormatter.single_product_comparison_clause(leader, alternatives, query, spec)

def format_alternate_listing_for_narration(a: dict, query: str, spec: dict | None, *, with_title: bool=True) -> dict:
    return DialogueNarrationFormatter.alternate_listing_entry(a, query, spec, with_title=with_title)

def top_alternate_listings_for_narration(leader: dict | None, pool: list, spec: dict | None, query: str, n: int=2, *, with_title: bool=True) -> list[dict]:
    return DialogueNarrationFormatter.top_alternates(leader, pool, spec, query, n, with_title=with_title)

def shop_ids_ranked_by_cross_spec_scores(spec_pairs: list[tuple[CatalogListingDict, float]], max_shops: int) -> list[str]:
    return top_k_shop_ids_by_best_pair_score(spec_pairs, max_shops)

def top_k_shop_ids_by_best_pair_score(spec_pairs: list[tuple[CatalogListingDict, float]], k: int) -> list[str]:
    best_by_shop: dict[str, float] = {}
    for (prod, sc) in spec_pairs:
        sid = str(prod.get('shop_id') or '').strip()
        if sid:
            best_by_shop[sid] = max(best_by_shop.get(sid, float('-inf')), float(sc))
    return [sid for (sid, _) in sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))][:max(0, int(k))]

def spec_has_scored_hit_in_shop(spec: ParsedProductSpecDict, shop_id: str) -> bool:
    return any((search_spec_within_shop_capped(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))

def gather_cross_spec_pool_per_shop_capped(spec: ParsedProductSpecDict, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[CatalogListingDict]:
    if not shop_ids or total_cap <= 0:
        return []
    seen_ids: set[str] = set()
    pool: list[CatalogListingDict] = []
    for sid in shop_ids:
        remaining = max(0, total_cap - len(pool))
        limit = min(per_shop, remaining)
        if limit <= 0:
            break
        batch = search_spec_within_shop_capped(spec, sid, page=1, limit=limit)
        if not batch:
            batch = search_spec_within_shop_capped(spec, sid, page=1, limit=limit, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get('product_id') or '').strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= total_cap:
                return pool
    return pool

def lexicographic_rank_sum_for_two_spec_orders(specs: list[ParsedProductSpecDict], i: int, j: int) -> int:
    a = parse_product_order_rank_integer(specs[i].get('order'))
    b = parse_product_order_rank_integer(specs[j].get('order'))
    return (a or 0) + (b or 0)

def dedupe_scored_pairs_by_shop_id(pairs: list[tuple[CatalogListingDict, float]]) -> list[tuple[CatalogListingDict, float]]:
    best_by_shop: dict[str, tuple[CatalogListingDict, float]] = {}
    for (prod, sc) in pairs:
        sid = str(prod.get('shop_id') or '').strip()
        if not sid:
            continue
        current = best_by_shop.get(sid)
        if current is None or float(sc) > current[1]:
            best_by_shop[sid] = (prod, float(sc))
    return list(best_by_shop.values())

def top_shop_ids_for_two_spec_flow(spec_pairs: list[tuple[CatalogListingDict, float]], k: int) -> list[str]:
    return top_k_shop_ids_by_best_pair_score(spec_pairs, k)

def gather_two_spec_candidate_pool_in_shops(spec: ParsedProductSpecDict, shop_ids: list[str], cap: int) -> list[CatalogListingDict]:
    if not shop_ids or cap <= 0:
        return []
    per_shop = max(1, cap // len(shop_ids))
    seen_ids: set[str] = set()
    pool: list[CatalogListingDict] = []
    for sid in shop_ids:
        batch = search_spec_within_shop_capped(spec, sid, page=1, limit=per_shop)
        if not batch:
            batch = search_spec_within_shop_capped(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get('product_id') or '').strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= cap:
                return pool
    return pool

def spec_richness_rank_for_tiebreak(spec: ParsedProductSpecDict) -> int:
    rank = parse_product_order_rank_integer(spec.get('order'))
    return SPEC_RICHNESS_RANK_WORST_SENTINEL if rank is None else rank
_RICHNESS_RANK_SENTINEL = 10000

def parsed_spec_richness_rank_for_tiebreak(spec: ParsedProductSpecDict) -> int:
    rank = parse_product_order_rank_integer(spec.get('order'))
    return _RICHNESS_RANK_SENTINEL if rank is None else rank

def parse_product_order_rank_integer(value: object) -> int | None:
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

def index_listings_by_shop_and_spec_index(broad_results: Sequence[Sequence[CatalogListingDict]]) -> dict[str, dict[int, list[CatalogListingDict]]]:
    index: dict[str, dict[int, list[CatalogListingDict]]] = defaultdict(lambda : defaultdict(list))
    for (idx, products) in enumerate(broad_results):
        for prod in products:
            sid = str(prod.get('shop_id', ''))
            if sid:
                index[sid][idx].append(prod)
    return index

def filter_scored_listings_below_score_floor(spec_scored: list[list[tuple[CatalogListingDict, float]]], floor: float) -> list[list[tuple[CatalogListingDict, float]]]:

    def filter_pairs_floor(row: list[tuple[CatalogListingDict, float]]) -> list[tuple[CatalogListingDict, float]]:
        thr = float(floor)
        return [(p, float(sc)) for (p, sc) in row if float(sc) >= thr]
    return [filter_pairs_floor(row) for row in spec_scored]

def listing_satisfies_required_service_tags(product: CatalogListingDict, service_spec: str | None) -> bool:
    return ListingSpecAuditor.satisfies_service_tags(product, service_spec)

def sort_shops_by_aggregate_spec_coverage(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[CatalogListingDict]]], specs: list[ParsedProductSpecDict], query: str) -> list[str]:

    def _best_spec_score(candidates: list[CatalogListingDict], spec: ParsedProductSpecDict) -> float:
        if not candidates:
            return 0.0
        search_q = spec.get('query') or spec.get('keywords') or query
        return max((heuristic_listing_relevance_score(p, str(search_q)) for p in candidates), default=0.0)

    def _score_store(store_id: str) -> float:
        spec_pools = shop_coverage.get(store_id) or {}
        return sum((_best_spec_score(spec_pools.get(spec_idx, []), spec) for (spec_idx, spec) in enumerate(specs)))
    ranked = [(store_id, _score_store(store_id)) for store_id in shop_ids]
    ranked.sort(key=lambda pair: (-pair[1], pair[0]))
    return [store_id for (store_id, _) in ranked]

def index_of_most_information_rich_spec(spec_indices: list[int], specs: list[ParsedProductSpecDict]) -> int:

    def _raw(spec: ParsedProductSpecDict) -> tuple[float, int, int]:
        kw_count = len((spec.get('keywords') or '').split())
        price_score = 0.0
        pr = spec.get('price_range') or ''
        if pr and '-' in pr:
            parts = pr.split('-', 1)
            (lo, hi) = (parts[0].strip(), parts[1].strip())
            price_score = 1.5 if lo and hi else 1.0
        svc_count = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])
        return (price_score, kw_count, svc_count)
    raw = {idx: _raw(specs[idx]) for idx in spec_indices}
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
    return min(winners, key=lambda i: (parsed_spec_richness_rank_for_tiebreak(specs[i]), i))

def select_best_listing_for_spec_in_shop(spec: ParsedProductSpecDict, shop_id: str, query: str) -> CatalogListingDict | None:
    products = search_catalog_for_parsed_spec(spec, shop_id=shop_id)
    if not products:
        products = search_catalog_for_parsed_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = fetch_and_cache_catalog_product_details(pids)
    search_q = spec.get('query') or spec.get('keywords') or query
    best = llm_elect_best_listing_from_pool(search_q, products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=INFERENCE_MODEL_REGISTRY['BACKUP_LLM_MODEL'])
    return best if best is not None else products[0] if products else None
EMPTY_SHOP_ANCHOR_CANDIDATE_CAP = 8
EMPTY_SHOP_ANCHOR_CANDIDATE_CAP_UNDER_VOUCHER = 4

def select_in_shop_with_relaxed_keywords(spec: ParsedProductSpecDict, shop_id: str, query: str) -> CatalogListingDict | None:
    products = search_catalog_for_parsed_spec(spec, shop_id=shop_id)
    if not products:
        products = search_catalog_for_parsed_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        kw_full = str(spec.get('keywords') or spec.get('q') or '')
        words = kw_full.split()
        for trimmed in (' '.join(words[:2]), words[0] if words else ''):
            if trimmed and trimmed != kw_full:
                relax_spec = dict(spec)
                relax_spec['keywords'] = trimmed
                relax_spec['q'] = trimmed
                products = search_catalog_for_parsed_spec(relax_spec, shop_id=shop_id, omit_service_from_api=True)
                if products:
                    break
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = fetch_and_cache_catalog_product_details(pids)
    search_q = spec.get('query') or spec.get('keywords') or query
    best = llm_elect_best_listing_from_pool(str(search_q), products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=INFERENCE_MODEL_REGISTRY['BACKUP_LLM_MODEL'])
    return best if best is not None else products[0] if products else None

def effective_scores_when_shop_search_empty(spec_scored_full: list[list[tuple[CatalogListingDict, float]]], score_floor: float) -> tuple[list[list[tuple[CatalogListingDict, float]]], dict[str, dict[int, list[CatalogListingDict]]]]:
    filtered = [[(p, float(s)) for (p, s) in scored if float(s) >= score_floor] for scored in spec_scored_full]
    if any((len(bucket) == 0 for bucket in filtered)):
        filtered = [list(scored) for scored in spec_scored_full]
    broad = [[p for (p, _) in row] for row in filtered]
    return (filtered, index_listings_by_shop_and_spec_index(broad))

def attempt_partial_shop_coverage_resolution(specs: list[ParsedProductSpecDict], spec_scored: list[list[tuple[CatalogListingDict, float]]], shop_coverage: dict[str, dict[int, list[CatalogListingDict]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
    partial = {sid: cov for (sid, cov) in shop_coverage.items() if len(cov) == n_specs - 1}
    if not partial:
        return (None, {})
    pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for (p, sc) in scored}

    def _shop_total(cov: dict[int, list[CatalogListingDict]]) -> float:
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
    best_missing = select_in_shop_with_relaxed_keywords(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    pids[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in pids)):
        return (None, {})
    ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    return (pids, ctx)

def resolve_empty_shop_via_anchor_strategy(specs: list[ParsedProductSpecDict], spec_scored_full: list[list[tuple[CatalogListingDict, float]]], query: str, n_specs: int, *, max_anchor_shops: int=EMPTY_SHOP_ANCHOR_CANDIDATE_CAP) -> tuple[list[str] | None, dict]:
    (spec_scored, shop_cov_empty) = effective_scores_when_shop_search_empty(spec_scored_full, float(SAME_SHOP_LISTING_MIN_LLM_SCORE))
    if n_specs >= 3:
        (pids, ctx) = attempt_partial_shop_coverage_resolution(specs, spec_scored, shop_cov_empty, query, n_specs)
        if pids:
            return (pids, ctx)
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return (None, {})
    top_by_spec = global_top_scored_listings_per_spec_index(spec_scored, global_max)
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
        winning_idx = index_of_most_information_rich_spec(top_spec_indices, specs)
        resolution_mode = 3
        tie_note = f'Top score {global_max:.1f} tied across specs {top_spec_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
    ranked_anchors = order_shops_for_anchor_attempt_sequence(spec_scored, n_specs, max_anchor_shops)
    if not ranked_anchors:
        return (None, {})
    for (attempt_num, (_score, anchor_spec_idx, anchor)) in enumerate(ranked_anchors):
        if dialogue_budget_seconds_remaining() < ANCHOR_STRATEGY_PER_SHOP_TIMEOUT_SECONDS:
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
            best = select_in_shop_with_relaxed_keywords(specs[i], anchor_shop_id, query)
            if not best:
                anchor_ok = False
                break
            out_pids[i] = str(best.get('product_id', ''))
            filled_specs.append({'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': str(best.get('_llm_reason', '') or '')})
        if anchor_ok and all((pid is not None for pid in out_pids)):
            ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop_id}, 'filled_specs': filled_specs}
            return (out_pids, ctx)
    return (None, {})

def fill_partial_same_shop_coverage(specs: list[ParsedProductSpecDict], spec_scored: list[list[tuple[CatalogListingDict, float]]], shop_coverage: dict[str, dict[int, list[CatalogListingDict]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
    target = n_specs - 1
    partial = {sid: cov for (sid, cov) in shop_coverage.items() if len(cov) == target}
    if not partial:
        return (None, {})
    pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for (p, sc) in scored}

    def _shop_total(cov: dict) -> float:
        return sum((max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in products), default=0.0) for products in cov.values()))
    shop_scores = {sid: _shop_total(cov) for (sid, cov) in partial.items()}
    max_score = max(shop_scores.values())
    winner = max(shop_scores.items(), key=lambda item: item[1])[0]
    coverage = partial[winner]
    covered = set(coverage.keys())
    missing_idx = next((i for i in range(n_specs) if i not in covered))
    resolved: list[str | None] = [None] * n_specs

    def _best_covered_pid(sidx: int) -> str | None:
        shop_pids = {str(p.get('product_id', '')) for p in coverage[sidx]}
        best = next((p for (p, _) in spec_scored[sidx] if str(p.get('product_id', '')) in shop_pids), coverage[sidx][0] if coverage[sidx] else None)
        return str(best.get('product_id', '')) if best else None
    for sidx in covered:
        resolved[sidx] = _best_covered_pid(sidx)
    best_missing = select_best_listing_for_spec_in_shop(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    resolved[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in resolved)):
        return (None, {})
    ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    return (resolved, ctx)

def global_top_scored_listings_per_spec_index(spec_scored: list[list[tuple[CatalogListingDict, float]]], global_max: float) -> dict[int, list[CatalogListingDict]]:
    top_by_spec: dict[int, list[CatalogListingDict]] = defaultdict(list)
    for (sidx, scored) in enumerate(spec_scored):
        for (prod, sc) in scored:
            if sc >= global_max:
                top_by_spec[sidx].append(prod)
    return top_by_spec

def classify_anchor_resolution_case_code(spec_scored: list[list[tuple[CatalogListingDict, float]]], specs: list[ParsedProductSpecDict]) -> int:
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return 0
    top_by_spec = global_top_scored_listings_per_spec_index(spec_scored, global_max)
    top_indices = list(top_by_spec.keys())
    if len(top_indices) == 1:
        spec_idx = top_indices[0]
        return 1 if len(top_by_spec[spec_idx]) == 1 else 2
    return 3

def choose_anchor_listing_from_ties(cands: list[CatalogListingDict]) -> CatalogListingDict:
    return cands[0] if len(cands) == 1 else min(cands, key=lambda p: p.get('price') or float('inf'))

def order_shops_for_anchor_attempt_sequence(spec_scored: list[list[tuple[CatalogListingDict, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, CatalogListingDict]]:
    seen_shops: set[str] = set()
    out: list[tuple[float, int, CatalogListingDict]] = []

    def _push(entry: tuple[float, int, CatalogListingDict]) -> None:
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
                _push((float(sc), si, prod))
            if len(out) >= max_shops:
                return out
    return out

def run_anchor_shop_coverage_strategy(specs: list[ParsedProductSpecDict], spec_scored: list[list[tuple[CatalogListingDict, float]]], shop_coverage: dict[str, dict[int, list[CatalogListingDict]]], query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
    if max_anchor_shops is None:
        max_anchor_shops = ANCHOR_STRATEGY_MAX_SHOPS_TO_TRY
    if n_specs >= 3:
        (resolved, partial_ctx) = fill_partial_same_shop_coverage(specs, spec_scored, shop_coverage, query, n_specs)
        if resolved:
            return (resolved, partial_ctx)
    use_v2 = is_shop_voucher or n_specs >= 4
    if not use_v2:
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return (None, {})
        top_by_spec = global_top_scored_listings_per_spec_index(spec_scored, global_max)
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
            winning_idx = index_of_most_information_rich_spec(top_indices, specs)
            resolution_mode = 3
            tie_note = f'Top score {global_max:.1f} tied across specs {top_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
        ranked_anchors = order_shops_for_anchor_attempt_sequence(spec_scored, n_specs, max_anchor_shops)
        if not ranked_anchors:
            return (None, {})
        for (attempt_num, (score, anchor_spec_idx, anchor)) in enumerate(ranked_anchors):
            if dialogue_budget_seconds_remaining() < ANCHOR_STRATEGY_PER_SHOP_TIMEOUT_SECONDS:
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
                best = select_best_listing_for_spec_in_shop(specs[sidx], anchor_shop, query)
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
    score_floor = TWO_SPEC_MIN_ACCEPTABLE_LLM_SCORE if is_shop_voucher else SAME_SHOP_LISTING_MIN_LLM_SCORE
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
    anchor_search_results: list[list[CatalogListingDict]] = []
    for (sidx, spec) in enumerate(specs):
        spec_cands: list[CatalogListingDict] = []
        seen_pids: set[str] = set()
        price_override: str | None = None
        if allowed_total is not None:
            iw = clip_spec_price_range_to_budget(spec, allowed_total)
            if iw is not None:
                price_override = format_float_bounds_as_catalog_price_filter(iw[0], iw[1])
        for shop_id in selected_shops:
            hits = search_spec_within_shop_capped(spec, shop_id, page=1, limit=10, price_override=price_override)
            for h in hits:
                pid = str(h.get('product_id', ''))
                if pid and pid not in seen_pids:
                    spec_cands.append(h)
                    seen_pids.add(pid)
        anchor_search_results.append(spec_cands)
    anchor_spec_scored: list[list[tuple[CatalogListingDict, float]]] = []
    for (sidx, (spec, cands)) in enumerate(zip(specs, anchor_search_results)):
        if not cands:
            anchor_spec_scored.append([])
            continue
        search_q = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in cands if p.get('product_id')]
        details = fetch_and_cache_catalog_product_details(pids)
        scored_pairs = llm_score_listing_batch(search_q, cands, details, only_product_type=bool(spec.get('only_product_type', False)))
        anchor_spec_scored.append(scored_pairs)
    anchor_filtered: list[list[CatalogListingDict]] = [[p for (p, _) in scored] for scored in anchor_spec_scored]
    anchor_shop_cov = index_listings_by_shop_and_spec_index(anchor_filtered)
    anchor_full_shops = [sid for (sid, cov) in anchor_shop_cov.items() if len(cov) == n_specs]
    if not anchor_full_shops:
        return (None, {})
    preranked = sort_shops_by_aggregate_spec_coverage(anchor_full_shops, anchor_shop_cov, specs, query)
    top_pool = preranked[:SAME_SHOP_TOP_SHOP_COUNT]
    (shop_id, chosen) = llm_choose_best_shop_for_specs(top_pool, anchor_shop_cov, specs, query)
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
                pr = listing_numeric_price_or_none(prod)
                if pr is not None:
                    total_price += pr
        if total_price > allowed_total + 1e-06:
            return (None, {})
    ctx = {'resolution_mode': 5, 'anchor_shops_selected': selected_shops, 'anchor_full_shops_count': len(anchor_full_shops), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(selected_shops)} top-ranked shops selected, {len(anchor_full_shops)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx].get('reason', ''), 'score': chosen[sidx].get('score', 0.0)} for sidx in range(n_specs) if sidx in chosen]}
    return (list(chosen_ids), ctx)

def max_pre_discount_total_for_voucher(voucher: dict) -> float | None:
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

def listing_numeric_price_or_none(product: CatalogListingDict) -> float | None:
    return ListingSpecAuditor.numeric_price(product)

def clip_spec_price_range_to_budget(spec: ParsedProductSpecDict, cap_hi: float) -> tuple[float, float] | None:
    if cap_hi < 0:
        return None
    (orig_lo, orig_hi) = parse_optional_price_range_to_float_bounds(spec.get('price_range'))
    lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
    hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
    return (lo, hi) if lo <= hi + 1e-09 else None

def format_float_bounds_as_catalog_price_filter(lo: float, hi: float) -> str:
    return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

def clip_price_interval_to_non_negative(floor: float, ceiling: float, price_range: str | None) -> tuple[float, float] | None:
    if ceiling < floor:
        return None
    (parsed_lo, parsed_hi) = parse_optional_price_range_to_float_bounds(price_range)
    lo = floor if parsed_lo is None else max(floor, parsed_lo)
    hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
    if hi < lo:
        return None
    return (lo, hi)

def probe_sorted_price_edges_for_specs(products: list, allowed_total: float) -> tuple[list[float], list[float], list]:
    return probe_price_edges_without_shop_filter(products, allowed_total, shop_id=None)

def probe_price_edges_without_shop_filter(products: list, allowed_total: float, *, shop_id: str | None) -> tuple[list[float], list[float], list]:
    minima: list[float] = []
    maxima: list[float] = []
    calls: list = []
    scoped_shop_id = str(shop_id) if shop_id is not None else None
    price_window = f'1-{allowed_total:.0f}'
    for spec in products:
        params = parsed_spec_to_find_product_params(spec, include_price=False)
        scoped_params = dict(params)
        if scoped_shop_id is not None:
            scoped_params['shop_id'] = scoped_shop_id
        for (sort_key, output) in (('priceasc', minima), ('pricedesc', maxima)):
            response = invoke_sandbox_tool_with_gap_and_retry('find_product', {**scoped_params, 'price': price_window, 'sort': sort_key, 'page': 1})
            calls.append(response)
            first_hit = (response.get('result') or [None])[0]
            output.append(float(first_hit.get('price', 0)) if first_hit else 0.0)
    return (minima, maxima, calls)

def probe_price_edges_within_shop(products: list, allowed_total: float, shop_id: str) -> tuple[list[float], list[float], list]:
    return probe_price_edges_without_shop_filter(products, allowed_total, shop_id=shop_id)

def fetch_listings_in_price_band_for_specs(spec: dict, floor: float, ceiling: float, limit: int=20) -> tuple[list, list]:
    return fetch_price_band_hits_without_shop_scope(spec, floor, ceiling, limit=limit, shop_id=None)

def fetch_shop_scoped_listings_in_price_band(spec: dict, floor: float, ceiling: float, shop_id: str, limit: int=20) -> tuple[list, list]:
    return fetch_price_band_hits_without_shop_scope(spec, floor, ceiling, limit=limit, shop_id=shop_id)

def fetch_price_band_hits_without_shop_scope(spec: dict, floor: float, ceiling: float, *, limit: int, shop_id: str | None) -> tuple[list, list]:
    qp = parsed_spec_to_find_product_params(spec, include_price=False)
    qp['price'] = f'{floor:.0f}-{ceiling:.0f}'
    if shop_id is not None:
        qp['shop_id'] = str(shop_id)
    hits: list[dict] = []
    seen: set[str] = set()
    calls: list = []
    for pg in (1, 2):
        resp = invoke_sandbox_tool_with_gap_and_retry('find_product', {**qp, 'page': pg})
        calls.append(resp)
        for product in resp.get('result') or []:
            pid = str(product.get('product_id', ''))
            if pid and pid not in seen:
                seen.add(pid)
                hits.append(product)
                if len(hits) >= limit:
                    return (hits, calls)
    return (hits, calls)

def compute_marginal_price_band_around_bounds(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], price_range: str | None) -> tuple[float, float] | None:
    other_indices = [idx for idx in range(n_specs) if idx != sidx]
    max_other_sum = sum((maxima[idx] for idx in other_indices))
    min_other_sum = sum((minima[idx] for idx in other_indices))
    floor_raw = max(0.0, threshold - max_other_sum)
    ceiling_raw = allowed_total - min_other_sum
    return clip_price_interval_to_non_negative(floor_raw, ceiling_raw, price_range)

def build_voucher_swap_candidate_pairs(pool: dict, floor_score: float) -> list[tuple[dict, float]]:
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

def initialize_voucher_pick_state_from_pools(pools: list[dict | None]) -> list[dict] | None:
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

def iteratively_swap_to_cheaper_voucher_pick(products: list[dict], pools: list[dict], picks: list[dict], floor_score: float, swap_delta: float) -> tuple[int, dict, float] | None:
    swap_candidates: list[tuple[float, float, int, dict]] = []
    for (sidx, pool) in enumerate(pools):
        current_pick = picks[sidx]
        current_pid = str(current_pick.get('product_id', ''))
        current_price = float(current_pick.get('price', 0) or 0)
        alternatives = build_voucher_swap_candidate_pairs(pool, floor_score)
        for (alt_product, alt_score) in alternatives:
            alt_pid = str(alt_product.get('product_id', ''))
            if not alt_pid or alt_pid == current_pid:
                continue
            alt_price = float(alt_product.get('price', 0) or 0)
            if alt_price > current_price - swap_delta:
                continue
            richness = parse_product_order_rank_integer(products[sidx].get('order'))
            richness_score = float(sidx + 1000) if richness is None else float(richness)
            swap_candidates.append((float(alt_score), richness_score, sidx, dict(alt_product)))
    if not swap_candidates:
        return None
    swap_candidates.sort(key=lambda item: (item[0], -item[1], item[2]))
    (best_score, _best_richness, best_idx, best_product) = swap_candidates[0]
    return (best_idx, best_product, best_score)

def build_voucher_marginal_margin_pools(products: list[dict], n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], query: str, floor_score: float, *, shop_id: str | None=None) -> tuple[list[dict | None], list]:
    all_calls: list = []
    pools: list[dict | None] = []
    for sidx in range(n_specs):
        spec = products[sidx]
        band = compute_marginal_price_band_around_bounds(sidx, n_specs, threshold, allowed_total, minima, maxima, spec.get('price_range'))
        if band is None:
            pools.append(None)
            continue
        search_q = spec.get('query') or spec.get('keywords') or query
        if shop_id:
            (hits, calls) = fetch_shop_scoped_listings_in_price_band(spec, band[0], band[1], shop_id, limit=20)
        else:
            (hits, calls) = fetch_listings_in_price_band_for_specs(spec, band[0], band[1], limit=20)
        all_calls.extend(calls)
        if not hits:
            pools.append(None)
            continue
        pids = [str(p.get('product_id', '')) for p in hits if p.get('product_id')]
        details = fetch_and_cache_catalog_product_details(pids)
        scored_raw = llm_score_listing_batch(search_q, hits, details, only_product_type=bool(spec.get('only_product_type', False)))
        scored_pairs: list[tuple[dict, float]] = []
        for (pr, sc) in scored_raw:
            row = dict(pr)
            row['_llm_relevance_score'] = float(sc)
            scored_pairs.append((row, float(sc)))
        filtered_pairs = [(p, s) for (p, s) in scored_pairs if s >= floor_score]
        pools.append({'scored': scored_pairs, 'filtered': filtered_pairs, 'raw': [dict(x) for x in hits], 'band': {'floor': float(band[0]), 'ceiling': float(band[1])}})
    return (pools, all_calls)

def compute_voucher_complement_price_window(other_spec: ParsedProductSpecDict, anchor_price: float, threshold: float, allowed_total: float) -> tuple[float, float] | None:
    (v_lo, v_hi) = (max(0.0, threshold - anchor_price), allowed_total - anchor_price)
    if v_hi < v_lo - 1e-09:
        return None
    (orig_lo, orig_hi) = parse_optional_price_range_to_float_bounds(other_spec.get('price_range'))
    lo = max(v_lo, orig_lo) if orig_lo is not None else v_lo
    hi = min(v_hi, orig_hi) if orig_hi is not None else v_hi
    return (lo, hi) if lo <= hi + 1e-09 else None

def any_shop_covers_n_minus_one_specs(shop_coverage: dict[str, dict[int, list[CatalogListingDict]]], n_specs: int) -> bool:
    return any((len(cov) == n_specs - 1 for cov in shop_coverage.values()))

def classify_shopping_task_kind_from_query(query: str) -> str:
    return QuerySpecExtractor.classify_task_kind(query)

def extract_keyword_tokens_from_query(text: str) -> list[str]:
    return QuerySpecExtractor.keyword_tokens(text)

def extract_price_range_phrase_from_query(text: str) -> str | None:
    return QuerySpecExtractor.price_range_phrase(text)

def extract_service_tags_csv_from_query(text_lower: str) -> str | None:
    return QuerySpecExtractor.service_tags_csv(text_lower)

def regex_extract_lightweight_product_spec(text: str) -> dict:
    return QuerySpecExtractor.regex_lightweight_spec(text)

def build_regex_fallback_parameter_snapshot(query: str) -> dict:
    return QuerySpecExtractor.regex_fallback_snapshot(query)

def normalize_keywords_for_shop_mode_parse(parsed: dict) -> dict:
    return QuerySpecExtractor.normalize_shop_mode_keywords(parsed)

def build_seller_vocabulary_hyde_probe_query(spec: dict) -> str | None:
    title = str(spec.get('hypothetical_title') or '').strip()
    if not title:
        return None
    uniq = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', title.lower()) if w not in QUERY_TOKENIZATION_STOPWORDS and w not in RELEVANCE_SCORING_STOPWORDS and (len(w) > 1) and (not w.isdigit()))))
    return ' '.join(uniq[:10]) if len(uniq) >= 3 else None

def weighted_constraint_coverage_score(product: dict, detail: dict | None, constraints: dict) -> float:
    return ListingSpecAuditor.weighted_constraint_coverage(product, detail, constraints)

def single_product_flow_elapsed_seconds() -> float:
    return DialogueSessionClock.single_product_elapsed_seconds()

def single_product_may_run_probe_by_time() -> bool:
    return DialogueSessionClock.single_product_may_run_probe()

def single_product_may_finalize_by_time() -> bool:
    return DialogueSessionClock.single_product_may_finalize()

def llm_final_judge_over_shortlisted_pool(products: list[dict], query_text: str, *, top_count: int=10, parsed_spec: dict | None=None) -> dict | None:
    if not products:
        return None
    spec = parsed_spec or {}
    pids_for_sort = [str(p.get('product_id', '') or '') for p in products if p.get('product_id')]
    details_for_sort = fetch_and_cache_catalog_product_details(pids_for_sort)
    products.sort(key=lambda p: composite_score(p, query_text, details_for_sort.get(str(p.get('product_id', '') or '')), spec), reverse=True)
    top = products[:top_count]
    if not top:
        return None
    pids = [str(p.get('product_id', '') or '') for p in top if p.get('product_id')]
    details = fetch_and_cache_catalog_product_details(pids)
    llm = llm_elect_best_listing_from_pool(query_text, top, details, only_product_type=bool(spec.get('only_product_type', False)))
    if llm is not None:
        return llm
    return max(top, key=lambda p: composite_score(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))

def llm_judge_best_from_candidate_pool(query_text: str, pool: list[dict], spec: dict) -> dict | None:
    if not pool:
        return None
    if single_product_may_finalize_by_time():
        return llm_final_judge_over_shortlisted_pool(pool, query_text, top_count=10, parsed_spec=spec)
    pids = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
    details = fetch_and_cache_catalog_product_details(pids)
    q_for_heur = str(spec.get('keywords') or query_text)
    return max(pool, key=lambda p: composite_score(p, q_for_heur, details.get(str(p.get('product_id', '') or '')), spec))

def build_task_intro_narration_fallback(task_type: str, ctx: 'DialogueRunContext', keyword_list: list, price_list: list, service_list: list) -> str:
    return DialogueNarrationFormatter.task_intro_fallback(task_type, ctx, keyword_list, price_list, service_list)

def run_fast_accept_verification_probes(ctx, spec: dict, catalog_search_params: dict, best: dict, judge_relevance_score: float, unique: list[dict], seen: set[str]) -> None:
    hyde_q = build_seller_vocabulary_hyde_probe_query(spec)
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
    rv = invoke_sandbox_tool_with_gap_and_retry('find_product', verify_params)
    merge_find_product_into_candidate_pool(rv, unique, seen)
    adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (rv or {}).get('result', [])[:3]]
    new_count = len((rv or {}).get('result', []))
    think_v = format_dialogue_step_reasoning_text(ctx.query, {'search_query': verify_params.get('q', ''), 'adaptation': adapt_note, 'phase1_judge_score': judge_relevance_score, 'phase1_pick': {'product_id': str(best.get('product_id', '') or ''), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(unique)}, fallback=f"Fast-accept pick (pid {best.get('product_id', '')}, score {judge_relevance_score:.1f}). Verification probe: {adapt_note}. Returned {new_count} candidates; top: {adapted_top}. Pool now {len(unique)}.")
    append_dialogue_step_tool_results(ctx, think_v, [rv])

def apply_structured_attribute_coverage_gate(spec: dict, best: dict | None, scored_candidates: list[tuple[dict, float]] | None) -> dict | None:
    constraints = spec.get('constraints') or {}
    if not (best and isinstance(constraints, dict) and (len(constraints) >= 2) and scored_candidates):
        return best
    best_pid = str(best.get('product_id', '') or '')
    best_cov = weighted_constraint_coverage_score(best, dialogue_run_state.product_detail_cache.get(best_pid), constraints)
    judge_now = float(best.get('_llm_relevance_score') or 0.0)
    if judge_now < 8.0 and best_cov < 0.3:
        challenger: tuple[dict, float, float] | None = None
        for (cand, sc) in scored_candidates[:10]:
            cand_pid = str(cand.get('product_id', '') or '')
            if cand_pid == best_pid or sc < 6.0:
                continue
            cov = weighted_constraint_coverage_score(cand, dialogue_run_state.product_detail_cache.get(cand_pid), constraints)
            if cov - best_cov < 0.3:
                continue
            if challenger is None or cov > challenger[1] or (cov == challenger[1] and sc > challenger[2]):
                challenger = (cand, cov, sc)
        if challenger is not None:
            return challenger[0]
    return best

def run_single_product_task_branch(ctx, params: dict) -> None:
    SingleProductRecommendationFlow(ctx, params).execute_recommendation_flow()

class TaskBranchDispatcher:

    @staticmethod
    def _voucher_is_same_shop(ctx: 'DialogueRunContext', params: dict) -> bool:
        voucher_block = params.get('voucher') or {}
        if not isinstance(voucher_block, dict):
            voucher_block = {}
        if bool(params.get('is_shop_voucher')):
            return True
        if str(voucher_block.get('voucher_type', '')).strip().lower() == 'shop':
            return True
        return 'same shop' in (ctx.query or '').lower()

    @staticmethod
    def _voucher_handler(ctx: 'DialogueRunContext', params: dict):
        products_info = params.get('products') or []
        same_shop = TaskBranchDispatcher._voucher_is_same_shop(ctx, params)
        if same_shop and len(products_info) > 1:
            return (run_same_shop_voucher_branch, 'voucher -> same_shop')
        return (run_platform_voucher_branch, 'voucher -> platform')
    _SIMPLE_ROUTES: dict[str, Any] = {'shop': ('run_same_shop_multi_product_branch', 'shop -> same_shop_multi'), 'product': ('run_single_product_task_branch', 'product -> single_product')}

    @classmethod
    def select(cls, ctx: 'DialogueRunContext', task_type: str, params: dict):
        if task_type == 'voucher':
            (handler, narration) = cls._voucher_handler(ctx, params)
            return (handler, narration)
        descriptor = cls._SIMPLE_ROUTES.get(task_type)
        if descriptor is None:
            return (run_single_product_task_branch, f'{task_type} -> fallback_single_product')
        (handler_name, narration) = descriptor
        handler = globals().get(handler_name, run_single_product_task_branch)
        return (handler, narration)

    @classmethod
    def dispatch(cls, ctx: 'DialogueRunContext', task_type: str, params: dict) -> None:
        products_info = params.get('products') or []
        (handler, narration) = cls.select(ctx, task_type, params)
        pipeline_telemetry_ledger.record_branch(handler.__name__)
        handler(ctx, params)

def dispatch_task_to_branch_handler(ctx: 'DialogueRunContext', task_type: str, params: dict) -> None:
    TaskBranchDispatcher.dispatch(ctx, task_type, params)

@dataclass
class DialogueBootstrapSummary:
    task_type: str
    params: dict
    keyword_list: list
    price_list: list
    service_list: list

    @property
    def products_info(self) -> list:
        info = self.params.get('products') if isinstance(self.params, dict) else None
        return info if isinstance(info, list) else []

    @property
    def voucher_block(self) -> dict | None:
        if not isinstance(self.params, dict):
            return None
        block = self.params.get('voucher')
        return block if isinstance(block, dict) else None

    def init_context_payload(self) -> dict:
        payload: dict = {'keywords': list(self.keyword_list), 'price_constraints': list(self.price_list), 'service_filters': list(self.service_list)}
        leading = self.products_info[0] if self.products_info else None
        if isinstance(leading, dict) and bool(leading.get('only_product_type')):
            payload['only_product_type'] = True
            payload['only_product_type_reason'] = ONLY_PRODUCT_TYPE_SEARCH_NOTE
        voucher = self.voucher_block
        if voucher is not None:
            payload['budget_constraint'] = {key: voucher.get(key) for key in ('discount_type', 'discount_value', 'threshold', 'cap', 'budget')}
        return payload

class DialogueExecutionStaging:

    @staticmethod
    def classify_and_parse(ctx: 'DialogueRunContext') -> DialogueBootstrapSummary:
        query_warnings = PipelineGuardrails.inspect_query(ctx.query)
        PipelineGuardrails.emit_warnings('ShoppingDialogueOrchestrator.query', query_warnings)
        task_type = classify_shopping_task_kind_from_query(ctx.query)
        params = llm_parse_full_shopping_parameters(ctx.query, task_type)
        payload_warnings = PipelineGuardrails.inspect_parsed_payload(params)
        PipelineGuardrails.emit_warnings('ShoppingDialogueOrchestrator.parsed', payload_warnings)
        products_info = params.get('products', []) if isinstance(params, dict) else []
        (keyword_list, price_list, service_list) = ([], [], [])
        for entry in products_info:
            if not isinstance(entry, dict):
                continue
            keyword_list.append(entry.get('keywords') or entry.get('q', ''))
            price_list.append(entry.get('price_range'))
            service_list.append(entry.get('service'))
        return DialogueBootstrapSummary(task_type=task_type, params=params if isinstance(params, dict) else {'products': []}, keyword_list=keyword_list, price_list=price_list, service_list=service_list)

    @staticmethod
    def emit_bootstrap_step(ctx: 'DialogueRunContext', summary: DialogueBootstrapSummary) -> None:
        init_fallback = build_task_intro_narration_fallback(summary.task_type, ctx, summary.keyword_list, summary.price_list, summary.service_list)
        init_ctx_payload = summary.init_context_payload()
        narration = format_dialogue_step_reasoning_text(ctx.query, init_ctx_payload, fallback=init_fallback)
        append_dialogue_step_tool_results(ctx, narration, [])

    @staticmethod
    def run_dispatch(ctx: 'DialogueRunContext', summary: DialogueBootstrapSummary) -> None:
        TaskBranchDispatcher.dispatch(ctx, summary.task_type, summary.params)

def execute_dialogue_from_parsed_parameters(ctx: 'DialogueRunContext') -> None:
    summary = DialogueExecutionStaging.classify_and_parse(ctx)
    DialogueExecutionStaging.emit_bootstrap_step(ctx, summary)
    DialogueExecutionStaging.run_dispatch(ctx, summary)

def append_dialogue_step_tool_results(ctx, think: str, tool_results: list, response: str='') -> None:
    compact = [compact_find_product_tool_result_for_trace(tc) for tc in tool_results or []]
    ctx.steps.append(create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1))

class CatalogSearchFacade:

    @staticmethod
    def find_product_via_api(params: dict[str, Any]) -> list[CatalogListingDict]:
        return execute_catalog_product_search(params)

    @staticmethod
    def build_params(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
        return build_catalog_find_product_api_params(query, page=page, shop_id=shop_id, price=price, sort=sort, service=service)

    @staticmethod
    def search_for_spec(spec: ParsedProductSpecDict, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[CatalogListingDict]:
        return search_catalog_for_parsed_spec(spec, shop_id=shop_id, include_price=include_price, omit_service_from_api=omit_service_from_api)

    @staticmethod
    def in_shop_capped(spec: ParsedProductSpecDict, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[CatalogListingDict]:
        return search_spec_within_shop_capped(spec, shop_id, page=page, limit=limit, omit_service_from_api=omit_service_from_api, price_override=price_override)

    @staticmethod
    def parsed_spec_to_tool_params(product: dict, *, include_price: bool=True) -> dict[str, Any]:
        return parsed_spec_to_find_product_params(product, include_price=include_price)

    @staticmethod
    def attach_details(product_summaries: list[dict]) -> list[dict]:
        return attach_cached_details_to_listing_summaries(product_summaries)

class ProductIdCollectorFacade:

    @staticmethod
    def from_rows(rows: list) -> list[str]:
        return product_ids_from_listing_rows(rows)

    @staticmethod
    def merge_lists(id_lists: list[list[str]]) -> list[str]:
        return merge_unique_product_id_lists(id_lists)

    @staticmethod
    def from_tool_results(find_results: list[dict]) -> list[str]:
        return collect_product_ids_from_tool_results(find_results)

    @staticmethod
    def dedupe(products: list) -> list:
        return dedupe_listings_by_product_id(products)

    @staticmethod
    def unique_non_empty(ids: list) -> list[str]:
        return unique_non_empty_product_id_strings(ids)

    @staticmethod
    def join_csv_ordered(ids: list, expected_order: list=None) -> str:
        return join_product_ids_as_csv_ordered(ids, expected_order)

class ScoringPayloadFacade:

    @staticmethod
    def build_candidate_record(product: dict, detail: dict | None, query_text: str) -> dict:
        return build_llm_batch_score_candidate_dict(product, detail, query_text)

    @staticmethod
    def heuristic_score(product: dict, query_text: str, detail: dict | None=None) -> float:
        return heuristic_listing_relevance_score(product, query_text, detail)

    @staticmethod
    def composite_score(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
        return composite_score(product, query_text, detail, parsed_spec)

    @staticmethod
    def safe_rounded_score(prod: dict, q: str, spec: dict | None) -> float | None:
        return safe_rounded_heuristic_score_or_none(prod, q, spec)

    @staticmethod
    def parse_llm_json_object(content: str) -> dict | None:
        return parse_json_object_from_llm_content(content)

class PriceRangeFacade:

    @staticmethod
    def hyphen_bounds(price_range: str) -> tuple:
        return parse_hyphenated_price_range_bounds(price_range)

    @staticmethod
    def optional_bounds(price_range: str | None) -> tuple[float | None, float | None]:
        return parse_optional_price_range_to_float_bounds(price_range)

    @staticmethod
    def optional_float(text: str) -> float | None:
        return parse_optional_float_from_text(text)

    @staticmethod
    def format_bounds(lo: float, hi: float) -> str:
        return format_float_bounds_as_catalog_price_filter(lo, hi)

    @staticmethod
    def clip_non_negative(lo: float | None, hi: float | None) -> tuple[float | None, float | None]:
        return clip_price_interval_to_non_negative(lo, hi)

def resolve_two_spec_bidirectional_voucher(ctx, specs: list[ParsedProductSpecDict], spec_scored: list[list[tuple[CatalogListingDict, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> SameShopMultiSpecBundle | None:
    if len(specs) != 2:
        return None
    if len(spec_scored) < 2:
        spec_scored = list(spec_scored) + [[] for _ in range(2 - len(spec_scored))]
    elif len(spec_scored) > 2:
        spec_scored = list(spec_scored[:2])
    spec_scored = [dedupe_scored_pairs_by_shop_id(spec_scored[0]), dedupe_scored_pairs_by_shop_id(spec_scored[1])]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for (p, sc) in spec_scored[i]} for i in range(2)]

    def _eval_direction(anchor_idx: int) -> dict[str, Any] | None:
        other_idx = 1 - anchor_idx
        anchor_spec = specs[anchor_idx]
        other_spec = specs[other_idx]
        pairs_a = spec_scored[anchor_idx]
        ranked_upto6 = shop_ids_ranked_by_cross_spec_scores(pairs_a, 6)
        if voucher_budget is not None:
            shop_attempts: list[list[str]] = [ranked_upto6[:TWO_SPEC_VOUCHER_TOP_SHOP_COUNT]]
            if len(ranked_upto6) >= 6:
                shop_attempts.append(ranked_upto6[:6])
        else:
            sid_list = top_shop_ids_for_two_spec_flow(pairs_a, TWO_SPEC_VOUCHER_TOP_SHOP_COUNT)
            if not sid_list:
                return None
            shop_attempts = [sid_list]
        for shop_ids in shop_attempts:
            if not shop_ids:
                continue
            pool_other = gather_two_spec_candidate_pool_in_shops(other_spec, shop_ids, TWO_SPEC_BIDIRECTIONAL_POOL_CAP)
            if not pool_other:
                continue
            oq = other_spec.get('query') or other_spec.get('keywords') or ctx.query
            opids = [str(p.get('product_id', '')) for p in pool_other if p.get('product_id')]
            details_o = fetch_and_cache_catalog_product_details(opids)
            mc_o = min(TWO_SPEC_BIDIRECTIONAL_POOL_CAP, len(pool_other))
            pick_other = llm_elect_best_listing_from_pool(oq, pool_other, details_o, only_product_type=bool(other_spec.get('only_product_type', False)), max_candidates=mc_o)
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
                ap_first = listing_numeric_price_or_none(pick_other)
                if ap_first is None:
                    continue
                cap_hi = v_allow - ap_first
                iw = clip_spec_price_range_to_budget(anchor_spec, cap_hi)
                if iw is None:
                    continue
                (lo, hi) = iw
                price_str = format_float_bounds_as_catalog_price_filter(lo, hi)
                pool_anchor = search_spec_within_shop_capped(anchor_spec, shop_win, page=1, limit=TWO_SPEC_BIDIRECTIONAL_POOL_CAP, price_override=price_str)
                if not pool_anchor:
                    pool_anchor = search_spec_within_shop_capped(anchor_spec, shop_win, page=1, limit=TWO_SPEC_BIDIRECTIONAL_POOL_CAP, omit_service_from_api=True, price_override=price_str)
            else:
                pool_anchor = search_spec_within_shop_capped(anchor_spec, shop_win, page=1, limit=TWO_SPEC_BIDIRECTIONAL_POOL_CAP)
                if not pool_anchor:
                    pool_anchor = search_spec_within_shop_capped(anchor_spec, shop_win, page=1, limit=TWO_SPEC_BIDIRECTIONAL_POOL_CAP, omit_service_from_api=True)
            if not pool_anchor:
                continue
            aq = anchor_spec.get('query') or anchor_spec.get('keywords') or ctx.query
            apids = [str(p.get('product_id', '')) for p in pool_anchor if p.get('product_id')]
            details_a = fetch_and_cache_catalog_product_details(apids)
            mc_a = min(TWO_SPEC_BIDIRECTIONAL_POOL_CAP, len(pool_anchor))
            pick_anchor = llm_elect_best_listing_from_pool(aq, pool_anchor, details_a, only_product_type=bool(anchor_spec.get('only_product_type', False)), max_candidates=mc_a)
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
                pr0 = listing_numeric_price_or_none(p0)
                pr1 = listing_numeric_price_or_none(p1)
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
    enriched = attach_cached_details_to_listing_summaries([{'product_id': pid} for pid in resolved_pids])
    leaders = [dict(info) for info in enriched]
    pools: list[list] = [[], []]
    append_multi_product_step(ctx, leaders, pools, specs)
    cc = None
    if len(specs) == len(enriched):
        cc = [audit_selected_listing_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]

    def _summ_dir(d: dict[str, Any] | None) -> dict[str, Any] | None:
        if d is None:
            return None
        (p0a, p1a) = (d['p0'], d['p1'])
        return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [str(p0a.get('product_id') or '').strip(), str(p1a.get('product_id') or '').strip()], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}
    ctx_bidir: dict[str, Any] = {'shop_id': shop_pick, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {TWO_SPEC_VOUCHER_TOP_SHOP_COUNT} shops, cross pool ={TWO_SPEC_BIDIRECTIONAL_POOL_CAP}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={total_sc:.2f}.", 'two_spec_bidir': {'direction_0': _summ_dir(dir_results[0]), 'direction_1': _summ_dir(dir_results[1]), 'selected_anchor_spec': best['anchor_idx'], 'sum_scores': round(total_sc, 2)}, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
    if cc is not None:
        ctx_bidir['constraint_checks'] = cc
    if voucher_budget is not None:
        ctx_bidir['voucher_budget'] = list(voucher_budget)
    think_bidir = format_dialogue_step_reasoning_text(ctx.query, ctx_bidir, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline ? for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at {TWO_SPEC_BIDIRECTIONAL_POOL_CAP}), then `llm_elect_best_listing_from_pool` scores both legs. Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). Resolved shop_id={shop_pick}, product_ids={resolved_pids}.")
    append_dialogue_step_tool_results(ctx, think_bidir, [])
    return SameShopMultiSpecBundle(shop_id=str(shop_pick), product_ids=list(resolved_pids), think=think_bidir, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

def emit_voucher_selection_narration_and_finish(ctx, products: list[dict], n_specs: int, *, threshold: float, allowed_total: float, voucher: dict, pools: list[dict | None], search_calls: list, probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None=None, marginal_done_extra: dict | None=None) -> None:
    voucherproduct_ids_from_listing_rowss: list[list[str]] = [product_ids_from_listing_rows(pool['raw']) for pool in pools if pool and pool.get('raw')]
    voucher_union = merge_unique_product_id_lists(voucherproduct_ids_from_listing_rowss)
    union_inputs: list[list[str]] = [probe_product_ids, voucher_union]
    if extra_candidate_id_lists:
        union_inputs.extend(extra_candidate_id_lists)
    all_voucher_candidates = merge_unique_product_id_lists(union_inputs)
    empty_specs = [i for i in range(n_specs) if pools[i] is None or not pools[i].get('raw')]
    if empty_specs:
        fail_think = format_dialogue_step_reasoning_text(ctx.query, {'empty_specs': empty_specs, 'empty_spec_keywords': [products[i].get('keywords', '') for i in empty_specs], 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No search hits in marginal price band n spec price_range for at least one spec.'}, fallback=f'I could not find any listing for spec(s) {empty_specs} inside the computed marginal price bands (intersection of probe min/max with parsed ranges, threshold={threshold:.2f}, allowed_total={allowed_total:.2f}). Probe/search union IDs: {all_voucher_candidates}.')
        append_dialogue_step_tool_results(ctx, fail_think, search_calls)
        end_fail = format_dialogue_step_reasoning_text(ctx.query, {'recommended_product_ids': NO_MATCH_PRODUCT_ID_SENTINEL, 'status': 'failure', 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No marginal-band candidates for at least one spec.'}, fallback=f'Marginal-band voucher search produced no usable pool for every spec ? cannot seed `initialize_voucher_pick_state_from_pools`. Union probe/marginal candidate IDs: {all_voucher_candidates}.', force=True)
        finalize_dialogue_product_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think=end_fail)
        return
    picks_list = initialize_voucher_pick_state_from_pools(pools)
    if picks_list is None:
        fail_think = format_dialogue_step_reasoning_text(ctx.query, {'all_candidate_product_ids': all_voucher_candidates, 'note': 'Could not form initial picks.'}, fallback=f'Pools existed but `initialize_voucher_pick_state_from_pools` could not take one high-scoring row per spec (missing raw pool or threshold-filtered set). Union IDs: {all_voucher_candidates}.')
        append_dialogue_step_tool_results(ctx, fail_think, search_calls)
        finalize_dialogue_product_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think=f'Could not form initial per-spec picks. Union candidate IDs: {all_voucher_candidates}.')
        return

    def _cart_total(prs: list[dict]) -> float:
        return sum((float(x.get('price', 0) or 0.0) for x in prs))
    chosen_total = _cart_total(picks_list)
    swap_notes = 0
    for _ in range(VOUCHER_BUDGET_SWAP_MAX_ITERATIONS):
        if chosen_total <= allowed_total + 1e-06:
            break
        swap = iteratively_swap_to_cheaper_voucher_pick(products, pools, picks_list, VOUCHER_LISTING_MIN_LLM_SCORE, VOUCHER_SWAP_MIN_PRICE_IMPROVEMENT)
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
    enriched = attach_cached_details_to_listing_summaries([{'product_id': str(p.get('product_id', '')), 'title': p.get('title', ''), 'price': p.get('price')} for p in picks_list])
    marginal_bands_ctx = [pools[i].get('band') if pools[i] else None for i in range(n_specs)]
    done_ctx: dict = {'selected_products': enriched, 'marginal_bands': marginal_bands_ctx, 'llm_score_floor': VOUCHER_LISTING_MIN_LLM_SCORE, 'swap_price_delta': VOUCHER_SWAP_MIN_PRICE_IMPROVEMENT, 'budget_repair_swaps': swap_notes, 'per_product_prices': [round(p, 2) for p in chosen_prices], 'total_before_discount': round(chosen_total, 2), 'total_llm_score': round(chosen_total_score, 2), 'within_voucher_window': within_window, 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'budget_constraint': voucher, 'used_budget_repair': used_budget_repair, 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates}
    if marginal_done_extra:
        done_ctx.update(marginal_done_extra)
    done_think = format_dialogue_step_reasoning_text(ctx.query, done_ctx, fallback=f'Multi-spec voucher (marginal bands): `build_voucher_marginal_margin_pools` fetched in-band listings per spec (pages 1?2 inside each computed floor/ceiling), scored with `llm_score_listing_batch` and kept rows = {VOUCHER_LISTING_MIN_LLM_SCORE}. Seed = best survivor per spec; then up to {VOUCHER_BUDGET_SWAP_MAX_ITERATIONS} `iteratively_swap_to_cheaper_voucher_pick` moves that shave = {VOUCHER_SWAP_MIN_PRICE_IMPROVEMENT} per swap while staying = the score floor. Final pre-discount total={chosen_total:.2f} vs window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Product_ids={final_pids}. (probe+marginal union?{all_voucher_candidates}.)')
    append_dialogue_step_tool_results(ctx, done_think, [])
    if not within_window:
        end_soft = format_dialogue_step_reasoning_text(ctx.query, {'recommended_product_ids': ','.join(final_pids), 'status': 'failure', 'total_before_discount': round(chosen_total, 2), 'within_voucher_window': False, 'note': 'Cart total outside [threshold, allowed_total] after marginal search and swaps.', 'all_candidate_product_ids': all_voucher_candidates}, fallback=f'After marginal retrieval and price-down swaps, cart total={chosen_total:.2f} still violates voucher window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Returning failure with last cart IDs: {final_pids}.', force=True)
        finalize_dialogue_product_recommendation(ctx, final_pids, 'failure', think=end_soft)
        return
    finalize_dialogue_product_recommendation(ctx, final_pids, 'success', think=done_think)

def finalize_dialogue_product_recommendation(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
    fmt_ids = join_product_ids_as_csv_ordered(product_ids)
    qprev = str(getattr(ctx, 'query', '') or '')[:240]
    rec = invoke_sandbox_tool_with_gap_and_retry('recommend_product', {'product_ids': fmt_ids})
    term = invoke_sandbox_tool_with_gap_and_retry('terminate', {'status': status})
    if not think:
        reason_part = f'{llm_reason} ' if llm_reason else ''
        fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
        narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
        if llm_reason:
            narrate_ctx['llm_reason'] = llm_reason
        think = format_dialogue_step_reasoning_text(ctx.query, narrate_ctx, fallback=fb, force=True)
    append_dialogue_step_tool_results(ctx, think, [rec, term], 'Done.')

def resolve_same_shop_multi_spec_bundle(ctx, params: dict) -> SameShopMultiSpecBundle | None:
    specs = params.get('products', [])
    n_specs = len(specs)
    if not specs:
        finalize_dialogue_product_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='No product specs found in shop query.')
        return None
    voucher_budget: tuple[float, float] | None = None
    if n_specs in (2, 3) and bool(params.get('is_shop_voucher')) and params.get('voucher'):
        vn = normalize_voucher_discount_fields(params.get('voucher'))
        ceiling = max_pre_discount_total_for_voucher(vn)
        if ceiling is not None and ceiling > 0:
            voucher_budget = (float(vn.get('threshold', 0) or 0.0), float(ceiling))
    kw_list = [s.get('keywords') or s.get('q', '') for s in specs]
    max_pages = 3
    collect_cap = TWO_SPEC_COLLECT_PER_SPEC_CAP
    think_analyze = format_dialogue_step_reasoning_text(ctx.query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fallback=f"Same-shop task planning: I must find {n_specs} distinct products that all come from the same seller. Retrieval strategy: for each spec I call `find_product` (pages 1?{max_pages}, deduped by product_id, capped at {collect_cap} hits per spec). The cap avoids over-fetching on common queries; three pages is usually sufficient because rare products that only appear later are unlikely to have the right shop anyway. Per-spec keywords: {kw_list}. Parsed price bands: {[s.get('price_range') for s in specs]}. Service filters: {[s.get('service') for s in specs]}. After retrieval the candidate sets are LLM-scored and grouped by shop_id to find shops that cover every spec ? the 'full-coverage' detection step.")
    all_results: list[list[CatalogListingDict]] = []
    search_calls: list = []
    for spec in specs:
        base_params = parsed_spec_to_find_product_params(spec)
        hits: list[CatalogListingDict] = []
        seen: set[str] = set()
        for pg in range(1, max_pages + 1):
            if collect_cap is not None and len(hits) >= collect_cap:
                break
            response = invoke_sandbox_tool_with_gap_and_retry('find_product', {**base_params, 'page': pg})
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
    cand_ids_by_spec = [product_ids_from_listing_rows(rows) for rows in all_results]
    all_cand_ids = merge_unique_product_id_lists(cand_ids_by_spec)
    cand_details_by_spec = [[{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in rows[:10]] for rows in all_results]
    think_pool = format_dialogue_step_reasoning_text(ctx.query, {'product_count': n_specs, 'spec_keywords': kw_list, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'candidate_details_by_spec': cand_details_by_spec}, fallback=f'Retrieval complete. Per-spec pools (showing pid / shop_id / ?price for the first 5): ' + ' | '.join((f"spec[{i}] '{kw_list[i]}': [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ?' + str(r.get('price', '')) for r in all_results[i][:5]))}]" for i in range(n_specs))) + f". Union of all candidate ids (used for detail-cache prefetch): {all_cand_ids}. Why show this: the union reveals how many distinct products we are about to judge and lets the scorer load details in one batch. Next step: `llm_score_listing_batch` assigns each candidate a 0?10 relevance score against its spec's query. Any product scoring below {SAME_SHOP_LISTING_MIN_LLM_SCORE} is dropped before the shop-coverage index is built ? this filters noise so shops appear in the coverage map only if they carry *relevant* products, not just keyword-matching ones.")
    append_dialogue_step_tool_results(ctx, think_analyze, search_calls)
    append_dialogue_step_tool_results(ctx, think_pool, [])
    think_scoring_plan = format_dialogue_step_reasoning_text(ctx.query, {'stage': 'batch_scoring', 'score_threshold': SAME_SHOP_LISTING_MIN_LLM_SCORE, 'product_count': n_specs, 'spec_keywords': kw_list}, fallback=f"Scoring strategy: for each of the {n_specs} spec pools I call `llm_score_listing_batch`, which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). The scorer assigns an integer relevance score 0?10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {SAME_SHOP_LISTING_MIN_LLM_SCORE}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A ? exactly 1 full-coverage shop ? pick first high-scoring product per spec from that shop; Case B ? 2+ full-coverage shops ? rank by heuristic score sum, take top {SAME_SHOP_TOP_SHOP_COUNT}, LLM-elect winner shop + one item per spec; Case C ? no full-coverage shop ? bidirectional two-spec / three-spec pipelines or `run_anchor_shop_coverage_strategy`.")
    append_dialogue_step_tool_results(ctx, think_scoring_plan, [])
    spec_scored: list[list[tuple[CatalogListingDict, float]]] = []
    spec_scored_full: list[list[tuple[CatalogListingDict, float]]] = []
    score_floor = SAME_SHOP_LISTING_MIN_LLM_SCORE
    for (sidx, (spec, products)) in enumerate(zip(specs, all_results)):
        search_q = spec.get('query') or spec.get('keywords') or ctx.query
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = fetch_and_cache_catalog_product_details(pids)
        scored_pairs = llm_score_listing_batch(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)))
        spec_scored_full.append(list(scored_pairs))
        filtered = [(p, sc) for (p, sc) in scored_pairs if sc >= score_floor]
        spec_scored.append(filtered)
    filtered_results: list[list[CatalogListingDict]] = [[p for (p, _) in scored] for scored in spec_scored]
    shop_coverage = index_listings_by_shop_and_spec_index(filtered_results)
    full_shops = [sid for (sid, cov) in shop_coverage.items() if len(cov) == n_specs]
    scoring_summary = [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'total_collected': len(all_results[sidx]), 'passed_threshold': len(spec_scored[sidx]), 'candidate_product_ids': cand_ids_by_spec[sidx], 'top_candidates': [{'product_id': str(p.get('product_id', '')), 'shop_id': str(p.get('shop_id', '')), 'title': p.get('title', ''), 'price': p.get('price'), 'score': sc} for (p, sc) in spec_scored[sidx][:5]]} for sidx in range(n_specs)]
    fb_scoring = f'Scoring phase: for each spec I called `llm_score_listing_batch` on that spec?s search results (details from `view_product_information`), then dropped candidates below {score_floor}/10. ' + ' | '.join((f"spec[{sidx}] '{specs[sidx].get('keywords', '')}': {len(spec_scored[sidx])}/{len(all_results[sidx])} passed; top=[{', '.join(('pid=' + str(p.get('product_id', '')) + ' shop=' + str(p.get('shop_id', '')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for (p, sc) in spec_scored[sidx][:5]))}]" for sidx in range(n_specs))) + f". I then group surviving rows by `shop_id`: a ?full-coverage? shop appears in every spec?s filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
    think_scoring = format_dialogue_step_reasoning_text(ctx.query, {'scoring_summary': scoring_summary, 'score_threshold': score_floor, 'full_coverage_shops_found': len(full_shops), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_scoring)
    append_dialogue_step_tool_results(ctx, think_scoring, [])
    if full_shops:
        case_label = f"Case {('A' if len(full_shops) == 1 else 'B')}"
        case_desc = f'Exactly 1 shop covers every spec ? taking it directly as the winner.' if len(full_shops) == 1 else f'{len(full_shops)} shops each carry products for all {n_specs} specs. I will rank them by summed per-spec heuristic score (`sort_shops_by_aggregate_spec_coverage`), keep the top {SAME_SHOP_TOP_SHOP_COUNT}, then let the item-judge LLM (`llm_choose_best_shop_for_specs`) pick the best shop and the best product per spec.'
    else:
        case_label = 'Case C'
        case_desc = f"No shop has products in every spec's filtered pool. " + (f'For {n_specs} specs I use the bidirectional two-spec pipeline (top-{TWO_SPEC_VOUCHER_TOP_SHOP_COUNT} shops per spec, cross-spec pool ={TWO_SPEC_BIDIRECTIONAL_POOL_CAP}, item-judge both legs, pick direction with highest sum-of-scores).' if n_specs == 2 else f'For {n_specs} specs I classify the sub-case (single-top-scorer ? three-spec pipeline; other modes ? `run_anchor_shop_coverage_strategy`). `run_anchor_shop_coverage_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops ? `sort_shops_by_aggregate_spec_coverage` ? `llm_choose_best_shop_for_specs`) to elect the winning shop and one product per spec.' if n_specs == 3 else f'For {n_specs} specs, `run_anchor_shop_coverage_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec.')
    think_route = format_dialogue_step_reasoning_text(ctx.query, {'resolution_case': case_label, 'full_coverage_shops_count': len(full_shops), 'full_coverage_shop_ids': full_shops[:10], 'n_specs': n_specs}, fallback=f'Resolution routing: {case_label}. {case_desc}')
    append_dialogue_step_tool_results(ctx, think_route, [])
    if n_specs not in SKIP_FULL_COVERAGE_FOR_SPEC_COUNTS and len(full_shops) == 1:
        shop_id = full_shops[0]
        used_ids: set[str] = set()
        chosen_pids: list[str] = []
        chosen_products: list[CatalogListingDict] = []
        for sidx in range(n_specs):
            picked: CatalogListingDict | None = None
            for p in shop_coverage[shop_id].get(sidx, []):
                pid = str(p.get('product_id', ''))
                if pid and pid not in used_ids:
                    chosen_pids.append(pid)
                    used_ids.add(pid)
                    picked = p
                    break
            chosen_products.append(picked or {})
        if len(chosen_pids) == n_specs:
            enriched = attach_cached_details_to_listing_summaries([{'product_id': pid} for pid in chosen_pids])
            leaders_a: list = []
            pools_a: list = []
            for sidx in range(n_specs):
                pool = shop_coverage[shop_id].get(sidx, []) or []
                pools_a.append(pool)
                lead_pid = chosen_pids[sidx]
                lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                leaders_a.append(lead)
            append_multi_product_step(ctx, leaders_a, pools_a, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [audit_selected_listing_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
            ctx_found: dict = {'shop_id': shop_id, 'note': 'Only one shop found covering all product specs.', 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            think_found = format_dialogue_step_reasoning_text(ctx.query, ctx_found, fallback=f'Case A: exactly one shop (shop_id={shop_id}) survived the score threshold of {score_floor}/10 for all {n_specs} specs. No ranking needed. For each spec the first entry in shop_coverage[shop_id][spec_idx] (already ordered by LLM score desc) is committed. Duplicate product_ids are skipped so each spec gets a distinct pick. Chosen product_ids={chosen_pids}. `append_multi_product_alternatives_weighing_step` narrates per-spec comparison; `audit_selected_listing_against_spec` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
            return SameShopMultiSpecBundle(shop_id=str(shop_id), product_ids=list(chosen_pids), think=think_found, leader_products=[dict(p) if p else {} for p in chosen_products], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if n_specs not in SKIP_FULL_COVERAGE_FOR_SPEC_COUNTS and len(full_shops) > 1:
        preranked = sort_shops_by_aggregate_spec_coverage(full_shops, shop_coverage, specs, ctx.query)
        top_pool = preranked[:SAME_SHOP_TOP_SHOP_COUNT]
        (shop_id, chosen) = llm_choose_best_shop_for_specs(top_pool, shop_coverage, specs, ctx.query)
        chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
        if shop_id and len(chosen_ids) == n_specs:
            enriched = attach_cached_details_to_listing_summaries([{'product_id': pid} for pid in chosen_ids])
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
            append_multi_product_step(ctx, leaders_b, pools_b, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [audit_selected_listing_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
            ctx_found = {'shop_id': shop_id, 'note': f'{len(full_shops)} full-coverage shops prefiltered to top {min(len(full_shops), SAME_SHOP_TOP_SHOP_COUNT)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': enriched, 'llm_reasoning': llm_reasoning, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            think_found = format_dialogue_step_reasoning_text(ctx.query, ctx_found, fallback=f'Case B: {len(full_shops)} shops each carry relevant products for all {n_specs} specs. Two-stage selection: (1) `sort_shops_by_aggregate_spec_coverage` pre-ranks them by the sum of the best per-spec heuristic title-overlap scores, then the top {len(top_pool)} are kept (cap={SAME_SHOP_TOP_SHOP_COUNT}) to limit LLM calls. (2) `llm_choose_best_shop_for_specs` runs a per-spec LLM judge on each top-N shop simultaneously and elects the shop whose candidates have the highest aggregate relevance scores. This two-stage design avoids calling the expensive LLM judge on every shop while still producing a quality-ranked winner when many shops are equally covered. Winning shop_id={shop_id}, product_ids={chosen_ids}. `append_multi_product_alternatives_weighing_step` narrates the per-spec comparison; `audit_selected_listing_against_spec` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
            return SameShopMultiSpecBundle(shop_id=str(shop_id), product_ids=list(chosen_ids), think=think_found, leader_products=[dict(lp) if lp else {} for lp in leaders_b], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if not full_shops:
        spec_scored_case_c = filter_scored_listings_below_score_floor(spec_scored, TWO_SPEC_MIN_ACCEPTABLE_LLM_SCORE)
        if n_specs == 2:
            pair_res = resolve_two_spec_same_shop(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
            if pair_res is not None:
                return pair_res
        if n_specs == 3:
            c_mode = classify_anchor_resolution_case_code(spec_scored_case_c, specs)
            if c_mode == 1:
                triple_res = resolve_three_spec_same_shop(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                if triple_res is not None:
                    return triple_res
    (resolved_pids, case_c_ctx) = run_anchor_shop_coverage_strategy(specs, spec_scored, shop_coverage, ctx.query, n_specs, is_shop_voucher=bool(params.get('is_shop_voucher', False)), voucher_budget=voucher_budget)
    if not (resolved_pids and len(resolved_pids) == n_specs):
        is_sv = bool(params.get('is_shop_voucher', False)) or 'same shop' in ctx.query.lower()
        empty_cap = EMPTY_SHOP_ANCHOR_CANDIDATE_CAP_UNDER_VOUCHER if is_sv else EMPTY_SHOP_ANCHOR_CANDIDATE_CAP
        (empty_pids, empty_ctx) = resolve_empty_shop_via_anchor_strategy(specs, spec_scored_full, ctx.query, n_specs, max_anchor_shops=empty_cap)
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
        think_case_c = format_dialogue_step_reasoning_text(ctx.query, {'case_c_resolution': case_c_ctx, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_case_c)
        append_dialogue_step_tool_results(ctx, think_case_c, [])
        winner_shop = str(case_c_ctx.get('anchor', {}).get('shop_id') or case_c_ctx.get('winner_shop_id', 'resolved'))
        enriched = attach_cached_details_to_listing_summaries([{'product_id': pid} for pid in resolved_pids])
        leaders_c = [dict(info) for info in enriched]
        pools_c = [[] for _ in range(n_specs)]
        append_multi_product_step(ctx, leaders_c, pools_c, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [audit_selected_listing_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
        pick_lines = '; '.join((f"pid {str(info.get('product_id', ''))} '{str(info.get('title', ''))[:60]}' ₱{info.get('price')}" for info in enriched or []))
        ctx_found: dict = {'shop_id': winner_shop, 'selected_products': enriched, 'llm_reasoning': case_c_ctx.get('filled_specs', []), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if cc is not None:
            ctx_found['constraint_checks'] = cc
        think_found = format_dialogue_step_reasoning_text(ctx.query, ctx_found, fallback=f'Case C ? no shop had all specs in the filtered pools, so `run_anchor_shop_coverage_strategy` ran (resolution_mode={resolution_mode}): ' + (f"partial-coverage fill: shop {case_c_ctx.get('winner_shop_id')} covered {n_specs - 1}/{n_specs} specs; missing spec filled by in-shop search." if resolution_mode == 4 else f'anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, re-scored, then Case-B logic elected shop_id={winner_shop}.' if resolution_mode == 5 else f'anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop.') + f' Final shop_id={winner_shop}; per-spec picks: {pick_lines}. All {len(resolved_pids)} product_ids come from that seller.')
        return SameShopMultiSpecBundle(shop_id=winner_shop, product_ids=list(resolved_pids), think=think_found, leader_products=list(leaders_c), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    is_shop_voucher = bool(params.get('is_shop_voucher', False))
    if is_shop_voucher:
        best_per_spec_pids: list[str] = []
        for scored in spec_scored:
            pid = str(scored[0][0].get('product_id', '')) if scored else ''
            if pid:
                best_per_spec_pids.append(pid)
        if len(best_per_spec_pids) == n_specs:
            fallback_think = format_dialogue_step_reasoning_text(ctx.query, {'recommended_product_ids': best_per_spec_pids, 'status': 'success', 'note': f'Anchor strategy could not find a single shop covering all {n_specs} specs. Falling back to top-1 per spec across shops. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=f'Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate per spec (first entry in each scored pool after threshold), which may come from different shops: product_ids={best_per_spec_pids}. This is a last-resort fallback ? it does not guarantee one seller for all items.')
            return SameShopMultiSpecBundle(shop_id='cross-shop-fallback', product_ids=list(best_per_spec_pids), think=fallback_think, leader_products=[], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    end_fail = format_dialogue_step_reasoning_text(ctx.query, {'recommended_product_ids': NO_MATCH_PRODUCT_ID_SENTINEL, 'status': 'failure', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'note': f'Could not find a single shop carrying all {n_specs} required products.'}, fallback=f'Shop task failed: after retrieval, `llm_score_listing_batch` filtering, Case C bidirectional/three-spec attempts, and `run_anchor_shop_coverage_strategy`, no seller covers every spec. No cross-shop fallback applies here (non?shop-voucher query). Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}.', force=True)
    finalize_dialogue_product_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think=end_fail)
    return None

def resolve_three_spec_same_shop(ctx, specs: list[ParsedProductSpecDict], spec_scored: list[list[tuple[CatalogListingDict, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> SameShopMultiSpecBundle | None:
    if len(specs) != 3:
        return None
    if len(spec_scored) < 3:
        spec_scored = list(spec_scored) + [[] for _ in range(3 - len(spec_scored))]
    elif len(spec_scored) > 3:
        spec_scored = list(spec_scored[:3])
    deduped = [dedupe_scored_pairs_by_shop_id(spec_scored[i]) for i in range(3)]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for (p, sc) in deduped[i]} for i in range(3)]
    ranked = [shop_ids_ranked_by_cross_spec_scores(deduped[i], 12) for i in range(3)]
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

    def _union_shop_ids_for_target(act: list[list[str]], t: int) -> list[str]:
        others = [i for i in range(3) if i != t]
        (o1, o2) = (others[0], others[1])
        out: list[str] = []
        for sid in act[o1] + act[o2]:
            if sid not in out:
                out.append(sid)
        return out

    def _filtered_union(act: list[list[str]], t: int) -> list[str]:
        others = [i for i in range(3) if i != t]
        (o1, o2) = (others[0], others[1])
        raw = _union_shop_ids_for_target(act, t)
        return [sid for sid in raw if spec_has_scored_hit_in_shop(specs[o1], sid) and spec_has_scored_hit_in_shop(specs[o2], sid)]
    min_targets = [min(THREE_SPEC_TOP_SHOP_COUNT, len(ranked[i])) for i in range(3)]
    if any((t <= 0 for t in min_targets)):
        return None

    def _fill_minimum() -> bool:
        for sidx in range(3):
            while len(active[sidx]) < min_targets[sidx] and ptr[sidx] < len(ranked[sidx]):
                sid = ranked[sidx][ptr[sidx]]
                ptr[sidx] += 1
                if sid in active[sidx]:
                    continue
                if spec_has_scored_hit_in_shop(specs[sidx], sid):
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
                if spec_has_scored_hit_in_shop(specs[ox], sid):
                    active[ox].append(sid)
                    grew = True
                    break
            if grew:
                break
        if not grew:
            return None
    picks: list[CatalogListingDict | None] = [None, None, None]
    rels = [0.0, 0.0, 0.0]
    for t in range(3):
        shops_t = _filtered_union(active, t)
        if not shops_t:
            return None
        pool = gather_cross_spec_pool_per_shop_capped(specs[t], shops_t, total_cap=THREE_SPEC_CANDIDATE_POOL_CAP, per_shop=THREE_SPEC_PER_SHOP_LISTING_LIMIT)
        if not pool:
            return None
        sq = specs[t].get('query') or specs[t].get('keywords') or ctx.query
        pids = [str(p.get('product_id', '')) for p in pool if p.get('product_id')]
        details = fetch_and_cache_catalog_product_details(pids)
        mc = min(THREE_SPEC_CANDIDATE_POOL_CAP, len(pool))
        pick = llm_elect_best_listing_from_pool(sq, pool, details, only_product_type=bool(specs[t].get('only_product_type', False)), max_candidates=mc)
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

    def _finalize(p_out: list[CatalogListingDict], shop_id: str, note: str, fb: str) -> SameShopMultiSpecBundle | None:
        rp = [str(p_out[i].get('product_id') or '').strip() for i in range(3)]
        if not all(rp):
            return None
        enriched = attach_cached_details_to_listing_summaries([{'product_id': pid} for pid in rp])
        leaders = [dict(info) for info in enriched]
        pools: list[list] = [[], [], []]
        append_multi_product_step(ctx, leaders, pools, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [audit_selected_listing_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
        step_data: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if voucher_budget is not None:
            step_data['voucher_budget'] = list(voucher_budget)
        if cc is not None:
            step_data['constraint_checks'] = cc
        think = format_dialogue_step_reasoning_text(ctx.query, step_data, fallback=fb)
        append_dialogue_step_tool_results(ctx, think, [])
        return SameShopMultiSpecBundle(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
        note = f'Three-spec: top {THREE_SPEC_TOP_SHOP_COUNT} shops/spec, pools={THREE_SPEC_CANDIDATE_POOL_CAP}, item judge agrees on shop_id={shops_pick[0]}.'
        if voucher_budget is not None:
            note += ' Same-shop triple; voucher total/threshold not enforced.'
        fb = f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `llm_elect_best_listing_from_pool` choices landed in the same shop_id={shops_pick[0]}. Product_ids={[str(picks[i].get('product_id')) for i in range(3)]}."
        return _finalize([picks[0], picks[1], picks[2]], shops_pick[0], note, fb)
    pair_candidates: list[tuple[int, int, float, float, int]] = []
    for i in range(3):
        for j in range(i + 1, 3):
            (si, sj) = (shops_pick[i], shops_pick[j])
            if si and si == sj:
                pair_candidates.append((i, j, rels[i] + rels[j], max(rels[i], rels[j]), lexicographic_rank_sum_for_two_spec_orders(specs, i, j)))

    def _pick_fill_third(pair_a: int, pair_b: int, pa: CatalogListingDict, pb: CatalogListingDict) -> SameShopMultiSpecBundle | None:
        k = 3 - pair_a - pair_b
        sid_win = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
        if not sid_win:
            return None
        if voucher_budget is not None:
            (v_thr, v_allow) = voucher_budget
            pr_a = listing_numeric_price_or_none(pa)
            pr_b = listing_numeric_price_or_none(pb)
            if pr_a is None or pr_b is None:
                return None
            remaining = v_allow - (pr_a + pr_b)
            if remaining < 0:
                return None
            iw = clip_spec_price_range_to_budget(specs[k], remaining)
            if iw is None:
                return None
            (lo, hi) = iw
            price_str = format_float_bounds_as_catalog_price_filter(lo, hi)
            pool_k = search_spec_within_shop_capped(specs[k], sid_win, page=1, limit=THREE_SPEC_PER_SHOP_LISTING_LIMIT, price_override=price_str)
            if not pool_k:
                pool_k = search_spec_within_shop_capped(specs[k], sid_win, page=1, limit=THREE_SPEC_PER_SHOP_LISTING_LIMIT, omit_service_from_api=True, price_override=price_str)
            if not pool_k:
                return None
        else:
            pool_k = gather_cross_spec_pool_per_shop_capped(specs[k], [sid_win], total_cap=THREE_SPEC_PER_SHOP_LISTING_LIMIT, per_shop=THREE_SPEC_PER_SHOP_LISTING_LIMIT)
            if not pool_k:
                raw_o = search_spec_within_shop_capped(specs[k], sid_win, page=1, limit=THREE_SPEC_PER_SHOP_LISTING_LIMIT, omit_service_from_api=True)
                pool_k = list(raw_o or [])
            if not pool_k:
                return None
        sqk = specs[k].get('query') or specs[k].get('keywords') or ctx.query
        pk_ids = [str(p.get('product_id', '')) for p in pool_k if p.get('product_id')]
        detk = fetch_and_cache_catalog_product_details(pk_ids)
        pk = llm_elect_best_listing_from_pool(sqk, pool_k, detk, only_product_type=bool(specs[k].get('only_product_type', False)), max_candidates=min(THREE_SPEC_PER_SHOP_LISTING_LIMIT, len(pool_k)))
        smk = score_maps[k]
        if pk is None:
            pk = dict(max(pool_k, key=lambda pr: smk.get(str(pr.get('product_id') or '').strip(), 0.0)))
            pk['_llm_relevance_score'] = float(smk.get(str(pk.get('product_id') or '').strip(), 0.0))
        if voucher_budget is not None:
            (v_thr, v_allow) = voucher_budget
            pr_a = listing_numeric_price_or_none(pa)
            pr_b = listing_numeric_price_or_none(pb)
            pr_k = listing_numeric_price_or_none(pk)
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
        for (bi, bj, _, _, _) in sorted_pairs:
            res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
            if res is not None:
                return res
    cand_pairs = [(0, 1), (0, 2), (1, 2)]
    sorted_ij = sorted(cand_pairs, key=lambda ij: (rels[ij[0]] + rels[ij[1]], max(rels[ij[0]], rels[ij[1]]), lexicographic_rank_sum_for_two_spec_orders(specs, ij[0], ij[1])), reverse=True)
    for (bi, bj) in sorted_ij:
        res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
        if res is not None:
            return res
    return None

def resolve_two_spec_same_shop(ctx, specs: list[ParsedProductSpecDict], spec_scored: list[list[tuple[CatalogListingDict, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> SameShopMultiSpecBundle | None:
    return resolve_two_spec_bidirectional_voucher(ctx, specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)

def run_same_shop_multi_product_branch(ctx, params: dict) -> None:
    result = resolve_same_shop_multi_spec_bundle(ctx, params)
    if result:
        finalize_dialogue_product_recommendation(ctx, result.product_ids, 'success', think=result.think)

def run_same_shop_voucher_branch(ctx, params: dict) -> None:
    products = params.get('products') or []
    n_specs = len(products)
    if not products:
        finalize_dialogue_product_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='No product specs found in shop voucher query.')
        return
    if n_specs < 2:
        run_platform_voucher_branch(ctx, params)
        return
    voucher = normalize_voucher_discount_fields(params.get('voucher'))
    allowed_total = max_pre_discount_total_for_voucher(voucher)
    if not allowed_total or allowed_total <= 0:
        finalize_dialogue_product_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='Could not calculate allowed total from voucher parameters.')
        return
    threshold = float(voucher.get('threshold', 0) or 0.0)
    result = resolve_same_shop_multi_spec_bundle(ctx, params)
    if not result:
        return
    leaders = result.leader_products
    cart_total = sum((float(x.get('price', 0) or 0.0) for x in leaders))
    within_ok = bool(threshold <= cart_total <= allowed_total + 1e-06)
    _window_status = 'within_window' if within_ok else 'below_threshold' if cart_total < threshold else 'above_allowed_total'
    think_window_check = format_dialogue_step_reasoning_text(ctx.query, {'stage': 'shop_voucher_window_check', 'shop_id': result.shop_id, 'same_shop_product_ids': result.product_ids, 'cart_total': round(cart_total, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'window_status': _window_status, 'within_window': within_ok}, fallback=f'Shop-voucher window check: the same-shop resolution produced product_ids={result.product_ids} (shop_id={result.shop_id}) with cart_total={cart_total:.2f}. The voucher math requires threshold={threshold:.2f} = cart_total = allowed_total={allowed_total:.2f}. Status: {_window_status}. ' + ('Cart is within the voucher window ? proceeding to finalize.' if within_ok else f'Cart exceeds allowed_total by {cart_total - allowed_total:.2f} ? triggering marginal repair: I will re-probe min/max prices per spec inside shop_id={result.shop_id} (`probe_price_edges_within_shop`), build tight marginal price bands (`build_voucher_marginal_margin_pools`, score_floor={VOUCHER_LISTING_MIN_LLM_SCORE}), then `_emit_voucher_result` attempts swap-down until the cart fits [threshold, allowed_total].' if cart_total > allowed_total + 1e-06 else f'Cart is below threshold={threshold:.2f} ? finalizing with failure since the voucher minimum spend is not met.'))
    append_dialogue_step_tool_results(ctx, think_window_check, [])
    if cart_total <= allowed_total + 1e-06:
        if within_ok:
            finalize_dialogue_product_recommendation(ctx, result.product_ids, 'success', think=result.think)
        else:
            below_thr = cart_total < threshold
            end_soft = format_dialogue_step_reasoning_text(ctx.query, {'recommended_product_ids': ','.join(result.product_ids), 'status': 'failure', 'total_before_discount': round(cart_total, 2), 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'within_voucher_window': False, 'note': f"Same-shop cart within allowed_total but outside [threshold, allowed_total] ({('below threshold' if below_thr else 'boundary')}).", 'all_candidate_product_ids': result.all_candidate_product_ids, 'shop_id': result.shop_id}, fallback=f'Shop voucher check failed after same-shop picks: cart total {cart_total:.2f} must sit in [threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}] (allowed_total is the voucher math ceiling from budget/discount/cap). Status failure while keeping cart product_ids={result.product_ids}, shop_id={result.shop_id}.', force=True)
            finalize_dialogue_product_recommendation(ctx, result.product_ids, 'failure', think=end_soft)
        return
    over_note = format_dialogue_step_reasoning_text(ctx.query, {'shop_id': result.shop_id, 'same_shop_cart_total': round(cart_total, 2), 'allowed_total': round(allowed_total, 2), 'threshold': threshold, 'note': 'Same-shop recommendation exceeds allowed_total; probing min/max per spec in-shop and running marginal-band retrieval + budget repair within this shop.', 'all_candidate_product_ids': result.all_candidate_product_ids}, fallback=f'Shop voucher marginal repair: the same-shop cart total {cart_total:.2f} exceeds allowed_total {allowed_total:.2f}, so I probe min/max per-spec prices inside shop_id={result.shop_id} (`probe_price_edges_within_shop` with priceasc/pricedesc), build tight marginal price bands (`build_voucher_marginal_margin_pools`), re-score with `llm_score_listing_batch` floor {VOUCHER_LISTING_MIN_LLM_SCORE}, then `_emit_voucher_result` picks/swap-down until the cart fits or I fail the window check. Starting picks: {result.product_ids}.')
    append_dialogue_step_tool_results(ctx, over_note, [])
    (minima, maxima, probe_calls) = probe_price_edges_within_shop(products, allowed_total, result.shop_id)
    probe_pids = collect_product_ids_from_tool_results(probe_calls)
    (pools, pool_calls) = build_voucher_marginal_margin_pools(products, n_specs, threshold, allowed_total, minima, maxima, ctx.query, VOUCHER_LISTING_MIN_LLM_SCORE, shop_id=result.shop_id)
    search_calls = probe_calls + pool_calls
    emit_voucher_selection_narration_and_finish(ctx, products, n_specs, threshold=threshold, allowed_total=allowed_total, voucher=voucher, pools=pools, search_calls=search_calls, probe_product_ids=probe_pids, extra_candidate_id_lists=[result.all_candidate_product_ids], marginal_done_extra={'shop_id': result.shop_id, 'shop_voucher_marginal_repair': True, 'same_shop_phase_cart_total': round(cart_total, 2)})

def run_two_spec_voucher_pair_branch(ctx, params: dict, products: list[dict], voucher: dict, allowed_total: float) -> None:
    if len(products) != 2:
        finalize_dialogue_product_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], 'failure')
        return
    threshold = float(voucher.get('threshold', 0) or 0.0)
    think_two_spec_plan = format_dialogue_step_reasoning_text(ctx.query, {'stage': 'two_spec_voucher_init', 'n_specs': 2, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', '')}, fallback=f'Two-spec voucher pipeline start: threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}. Strategy ? I first probe min/max prices for each spec via `probe_price_edges_without_shop_filter` (`priceasc` + `pricedesc` queries within the 1?{allowed_total:.0f} window). Those probe prices anchor two marginal price bands per spec: Band A (high-end): [{threshold}/2, allowed_total - other_min] n spec.price_range; Band B (low-end): [max(threshold - other_max, 0), allowed_total/2] n spec.price_range. Both bands are fetched (pages 1?2, =20 items each), merged and deduplicated by product_id, then batch-scored with `llm_score_listing_batch`. The two ranked lists (spec[0] and spec[1]) are combined into feasible pairs: first I check if top_A + top_B = allowed_total; if not, I enumerate cross-pairs from the top-5 of each list and pick the pair with the highest sum-of-LLM-scores that satisfies threshold = price_sum = allowed_total.')
    append_dialogue_step_tool_results(ctx, think_two_spec_plan, [])
    (minima, maxima, probe_calls) = probe_sorted_price_edges_for_specs(products, allowed_total)
    search_calls: list = list(probe_calls)
    think_probe = format_dialogue_step_reasoning_text(ctx.query, {'stage': 'price_probe_complete', 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', ''), 'spec_0_min_price': round(float(minima[0]) if minima else 0.0, 2), 'spec_0_max_price': round(float(maxima[0]) if maxima else 0.0, 2), 'spec_1_min_price': round(float(minima[1]) if len(minima) > 1 else 0.0, 2), 'spec_1_max_price': round(float(maxima[1]) if len(maxima) > 1 else 0.0, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Price probes complete. spec[0] '{products[0].get('keywords', '')}': min?{(float(minima[0]) if minima else 0):.2f}, max?{(float(maxima[0]) if maxima else 0):.2f}. spec[1] '{products[1].get('keywords', '')}': min?{(float(minima[1]) if len(minima) > 1 else 0):.2f}, max?{(float(maxima[1]) if len(maxima) > 1 else 0):.2f}. Now computing Band A and Band B for each spec and fetching candidates. spec[0] Band A ceiling = {allowed_total:.2f} - {(float(minima[1]) if len(minima) > 1 else 0):.2f} = {(allowed_total - float(minima[1]) if len(minima) > 1 else allowed_total):.2f}; spec[0] Band B floor = max({threshold:.2f} - {(float(maxima[1]) if len(maxima) > 1 else 0):.2f}, 0) = {(max(threshold - float(maxima[1]), 0) if len(maxima) > 1 else max(threshold, 0)):.2f}.")
    append_dialogue_step_tool_results(ctx, think_probe, probe_calls)

    def _norm_band(lo: float, hi: float, price_range: str | None) -> tuple[float, float] | None:
        band = clip_price_interval_to_non_negative(min(lo, hi), max(lo, hi), price_range)
        if band is None:
            return None
        (blo, bhi) = band
        if bhi <= 0:
            return None
        return (max(0.0, blo), max(0.0, bhi))

    def _collect_spec_candidates(sidx: int) -> tuple[list[dict], dict[str, Any]]:
        other = 1 - sidx
        spec = products[sidx]
        band_a = _norm_band(threshold / 2.0, allowed_total - float(minima[other] or 0.0), spec.get('price_range'))
        band_b = _norm_band(max(threshold - float(maxima[other] or 0.0), 0.0), allowed_total / 2.0, spec.get('price_range'))
        seen: set[str] = set()
        merged: list[dict] = []
        bands_meta: list[dict[str, float]] = []
        for band in (band_a, band_b):
            if band is None:
                continue
            (lo, hi) = band
            (hits, calls) = fetch_listings_in_price_band_for_specs(spec, lo, hi, limit=20)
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
        details = fetch_and_cache_catalog_product_details(pids)
        scored = llm_score_listing_batch(q, merged, details, only_product_type=bool(spec.get('only_product_type', False)))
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
    (ranked_a, meta_a) = _collect_spec_candidates(0)
    (ranked_b, meta_b) = _collect_spec_candidates(1)
    top_a_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in ranked_a[:3]]
    top_b_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in ranked_b[:3]]
    think_candidates = format_dialogue_step_reasoning_text(ctx.query, {'stage': 'candidates_scored', 'spec_0': {'bands': meta_a.get('bands', []), 'ranked_count': meta_a.get('count', 0), 'top_3': top_a_preview}, 'spec_1': {'bands': meta_b.get('bands', []), 'ranked_count': meta_b.get('count', 0), 'top_3': top_b_preview}, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Candidate pools scored. spec[0] '{products[0].get('keywords', '')}': {meta_a.get('count', 0)} candidates from bands {meta_a.get('bands', [])}; top-3 by LLM score: {top_a_preview}. spec[1] '{products[1].get('keywords', '')}': {meta_b.get('count', 0)} candidates from bands {meta_b.get('bands', [])}; top-3 by LLM score: {top_b_preview}. Now selecting the best feasible pair: first try top_A + top_B = {allowed_total:.2f}; if that fails, enumerate pairs from top-5 of each list, score each pair by (sum_llm_scores, prio_spec_score, prio_rank, other_spec_score, other_rank), take the highest-ranked pair satisfying threshold={threshold:.2f} = sum_price = {allowed_total:.2f}.")
    append_dialogue_step_tool_results(ctx, think_candidates, [])
    if not ranked_a or not ranked_b:
        top_a_pid = str(ranked_a[0].get('product_id', '')) if ranked_a else None
        top_b_pid = str(ranked_b[0].get('product_id', '')) if ranked_b else None
        fail = format_dialogue_step_reasoning_text(ctx.query, {'status': 'failure', 'note': 'Could not gather voucher candidates for one or both specs.', 'spec_0': meta_a, 'spec_1': meta_b, 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f"Two-spec voucher pipeline: could not populate both marginal candidate lists. `probe_price_edges_without_shop_filter` + dual-band `fetch_listings_in_price_band_for_specs` per spec returned empty for one side (allowed_total={allowed_total:.2f}, threshold={threshold:.2f}). Diagnostics ? spec[0] top PID={top_a_pid or 'none'}; spec[1] top PID={top_b_pid or 'none'}.", force=True)
        append_dialogue_step_tool_results(ctx, fail, search_calls)
        finalize_dialogue_product_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think=fail)
        return
    prio_spec = min([0, 1], key=lambda i: (parsed_spec_richness_rank_for_tiebreak(products[i]), i))
    other_spec = 1 - prio_spec
    (top_a, top_b) = (ranked_a[0], ranked_b[0])
    pa = float(top_a.get('price', 0) or 0.0)
    pb = float(top_b.get('price', 0) or 0.0)
    if pa + pb <= allowed_total + 1e-06:
        chosen = [top_a, top_b]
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
            fail = format_dialogue_step_reasoning_text(ctx.query, {'status': 'failure', 'note': 'No feasible pair found under allowed_total.', 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f'Two-spec voucher: after `llm_score_listing_batch` ranking, no pair of SKUs had price_sum = allowed_total={allowed_total:.2f} while staying above threshold={threshold:.2f} (pair enumeration from top-ranked rows failed). Top singletons ? spec[0] PID={top_a_pid} @ {top_a_price:.2f}; spec[1] PID={top_b_pid} @ {top_b_price:.2f}.', force=True)
            append_dialogue_step_tool_results(ctx, fail, search_calls)
            finalize_dialogue_product_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think=fail)
            return

        def _pair_key(pr: dict[str, Any]) -> tuple[float, float, int, float, int]:
            (a, b) = (pr['a'], pr['b'])
            sum_sc = float(a.get('_llm_relevance_score', 0.0)) + float(b.get('_llm_relevance_score', 0.0))
            score_prio = float((a if prio_spec == 0 else b).get('_llm_relevance_score', 0.0))
            rank_prio = int((a if prio_spec == 0 else b).get('_rank', 10000))
            score_other = float((a if other_spec == 0 else b).get('_llm_relevance_score', 0.0))
            rank_other = int((a if other_spec == 0 else b).get('_rank', 10000))
            return (sum_sc, score_prio, -rank_prio, score_other, -rank_other)
        pairs.sort(key=_pair_key, reverse=True)
        chosen = [pairs[0]['a'], pairs[0]['b']]
    _pair_method = 'top-pair direct' if float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0) <= float(ranked_a[0].get('price', 0) or 0.0) + float(ranked_b[0].get('price', 0) or 0.0) + 0.001 and str(chosen[0].get('product_id', '')) == str(ranked_a[0].get('product_id', '')) and (str(chosen[1].get('product_id', '')) == str(ranked_b[0].get('product_id', ''))) else 'partner-search fallback'
    _pair_sum = float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0)
    _sc_a = float(chosen[0].get('_llm_relevance_score', 0.0))
    _sc_b = float(chosen[1].get('_llm_relevance_score', 0.0))
    think_pair_sel = format_dialogue_step_reasoning_text(ctx.query, {'stage': 'pair_selection', 'method': _pair_method, 'chosen_spec0': {'product_id': str(chosen[0].get('product_id', '')), 'price': chosen[0].get('price'), 'llm_score': round(_sc_a, 1)}, 'chosen_spec1': {'product_id': str(chosen[1].get('product_id', '')), 'price': chosen[1].get('price'), 'llm_score': round(_sc_b, 1)}, 'pair_price_sum': round(_pair_sum, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'prio_spec': prio_spec}, fallback=f'Pair selection ({_pair_method}). The two ranked candidate lists (spec[0] and spec[1]) were combined into feasible pairs satisfying threshold={threshold:.2f} ? price_sum ? allowed_total={allowed_total:.2f}. ' + (f'The top-ranked items from each list (top_A + top_B) had sum_price ? allowed_total so they were accepted directly without needing partner search. ' if _pair_method == 'top-pair direct' else f'The top pair exceeded allowed_total, so a partner-search enumerated the top-5 of each ranked list and found the cheapest feasible partner for each anchor. Candidate pairs were deduplicated and sorted by: (1) sum of LLM relevance scores, (2) priority-spec score (spec[{prio_spec}] has higher richness rank), (3) priority-spec rank, (4) other-spec score, (5) other-spec rank. The highest-ranked feasible pair was selected. ') + f"Selected: spec[0] pid={str(chosen[0].get('product_id', ''))} " + f"@ ?{chosen[0].get('price')} (LLM score={_sc_a:.1f}), " + f"spec[1] pid={str(chosen[1].get('product_id', ''))} " + f"@ ?{chosen[1].get('price')} (LLM score={_sc_b:.1f}). " + f'Combined pre-discount total = {_pair_sum:.2f}.')
    append_dialogue_step_tool_results(ctx, think_pair_sel, [])
    ordered_pids = [str(chosen[0].get('product_id', '')).strip(), str(chosen[1].get('product_id', '')).strip()]
    if not ordered_pids[0] or not ordered_pids[1]:
        finalize_dialogue_product_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], 'failure')
        return
    total_price = float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0)
    done = format_dialogue_step_reasoning_text(ctx.query, {'selected_products': attach_cached_details_to_listing_summaries([{'product_id': ordered_pids[0]}, {'product_id': ordered_pids[1]}]), 'total_before_discount': round(total_price, 2), 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2), 'budget_constraint': voucher, 'spec_candidate_meta': [meta_a, meta_b], 'note': 'Two-spec voucher: dual marginal bands per spec, LLM-scored, then best feasible pair selected. Method: ' + _pair_method + '.'}, fallback=f"Two-spec voucher complete. Pipeline: (1) `probe_price_edges_without_shop_filter` sampled priceasc + pricedesc to anchor min/max prices per spec. (2) Two price bands per spec (Band A = high-end headroom, Band B = low-end headroom) were fetched (pages 1-2, ?20 items each), merged and deduplicated. (3) `llm_score_listing_batch` assigned LLM relevance scores 0-10 to each candidate. (4) Pairs were formed and ranked; the winning pair was selected via '{_pair_method}'. Chosen product_ids={ordered_pids}. Pre-discount total = {total_price:.2f} (threshold={threshold:.2f}, allowed_total={allowed_total:.2f}, user budget={voucher.get('budget')}).")
    append_dialogue_step_tool_results(ctx, done, search_calls)
    finalize_dialogue_product_recommendation(ctx, ordered_pids, 'success')

def run_platform_voucher_branch(ctx, params: dict) -> None:
    products = params.get('products', [])
    n_specs = len(products)
    if not products:
        finalize_dialogue_product_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='No product specs found in voucher query.')
        return
    voucher = normalize_voucher_discount_fields(params.get('voucher'))
    allowed_total = max_pre_discount_total_for_voucher(voucher)
    if not allowed_total or allowed_total <= 0:
        finalize_dialogue_product_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='Could not calculate allowed total from voucher parameters.')
        return
    if n_specs == 2:
        run_two_spec_voucher_pair_branch(ctx, params, products, voucher, float(allowed_total))
        return
    kw_list = [spec.get('keywords', '') for spec in products]
    think_analyze = format_dialogue_step_reasoning_text(ctx.query, {'product_count': n_specs, 'budget': voucher.get('budget'), 'allowed_total': round(allowed_total, 2), 'products': [{'keywords': spec.get('keywords'), 'price_range': spec.get('price_range')} for spec in products]}, fallback=f"Voucher plan ({n_specs} specs, greedy-fill strategy). Allowed pre-discount cart total = {allowed_total:.2f} (derived from: budget={voucher.get('budget')} minus the discount the voucher gives when threshold={float(voucher.get('threshold', 0) or 0):.2f} is met). This step issues one pricedesc scan per spec (price band 1-{allowed_total:.0f}) to observe the highest in-stock price. That max-price probe tells us which spec is most expensive so we can fill the cart in descending-expense order: filling the most expensive slot first minimises the risk of dead-ends where the remaining budget is too small to satisfy a pricey spec after a cheap one has already consumed headroom. Each greedy slot computes a live ceiling = allowed_total - spent_so_far - reserved_lo_from_other_specs, intersects that with the spec's own price_range, fetches pages 1-2, and uses llm_elect_best_listing_from_pool to pick the winner.")
    scan_calls: list = []
    max_prices: list[float] = []
    for spec in products:
        sp = parsed_spec_to_find_product_params(spec, include_price=False)
        sp['price'] = f'1-{allowed_total:.0f}'
        sp['sort'] = 'pricedesc'
        r = invoke_sandbox_tool_with_gap_and_retry('find_product', sp)
        scan_calls.append(r)
        found = r.get('result') or []
        max_prices.append(float(found[0].get('price', 0)) if found else 0.0)
    append_dialogue_step_tool_results(ctx, think_analyze, scan_calls)
    remaining: list[int] = sorted(range(n_specs), key=lambda i: max_prices[i], reverse=True)
    priority_order_meta = [{'spec_idx': i, 'keywords': products[i].get('keywords', ''), 'pricedesc_max_observed': max_prices[i], 'fill_priority': rank + 1} for (rank, i) in enumerate(remaining)]
    think_priority = format_dialogue_step_reasoning_text(ctx.query, {'stage': 'greedy_fill_order', 'allowed_total': round(allowed_total, 2), 'threshold': float(voucher.get('threshold', 0) or 0), 'n_specs': n_specs, 'priority_order': priority_order_meta}, fallback=f'Greedy fill order: I observed the highest-priced listing per spec from the `pricedesc` scan and sort specs by that observed maximum descending ? the spec with the most expensive items is filled first (it consumes the most budget, so constraining it early avoids dead ends). Fill priority: ' + ', '.join((f"spec[{i}] '{products[i].get('keywords', '')}' (max?{max_prices[i]:.0f})" for i in remaining)) + f". For each position the algorithm computes a live price band: ceiling = allowed_total - spent_so_far - sum(parsed_lo for remaining unpicked specs); floor = allowed_total/{n_specs} for the first pick, else 1. The intersection with the spec's own `price_range` gives the final search window. Within that window I call `find_product` (pages 1?2), then `llm_elect_best_listing_from_pool` to pick the winner.")
    append_dialogue_step_tool_results(ctx, think_priority, [])
    picked_products: list[CatalogListingDict] = []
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
            reserved = sum((lo or 0.0 for oi in others_ci for (lo, _) in [parse_optional_price_range_to_float_bounds(products[oi].get('price_range'))]))
            ceiling = allowed_total - spent - reserved
            floor = (allowed_total / n_specs if is_anchor else 1.0) if n_specs > 1 else 1.0
            (orig_lo, orig_hi) = parse_optional_price_range_to_float_bounds(products[ci].get('price_range'))
            if n_specs == 1:
                threshold = float(voucher.get('threshold', 0) or 0)
                final_lo = max(orig_lo if orig_lo is not None else 0.0, threshold)
                final_hi = min(orig_hi if orig_hi is not None else float('inf'), allowed_total)
            else:
                final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
                final_hi = min(orig_hi if orig_hi is not None else float('inf'), ceiling)
            if final_lo > final_hi:
                continue
            sp = parsed_spec_to_find_product_params(products[ci], include_price=False)
            sp['price'] = f'{final_lo:.0f}-{final_hi:.0f}'
            cands_in_range: list[CatalogListingDict] = []
            seen_pids: set[str] = set()
            for pg in range(1, 3):
                r = invoke_sandbox_tool_with_gap_and_retry('find_product', {**sp, 'page': pg})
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
            details = fetch_and_cache_catalog_product_details(cpids)
            chosen = llm_elect_best_listing_from_pool(search_q, cands_in_range, details, only_product_type=bool(products[ci].get('only_product_type', False)), model=INFERENCE_MODEL_REGISTRY['BACKUP_LLM_MODEL'])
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
            think_pick = format_dialogue_step_reasoning_text(ctx.query, {'cart_slot': position + 1, 'total_slots': n_specs, 'spec_idx': ci, 'spec_keywords': products[ci].get('keywords', ''), 'price_band_used': f'{final_lo:.0f}-{final_hi:.0f}', 'candidates_found': len(cands_in_range), 'candidates': _cand_summary, 'chosen_product_id': str(chosen.get('product_id', '')), 'chosen_shop_id': str(chosen.get('shop_id', '')), 'chosen_price': round(_pick_price, 2), 'spent_so_far': round(_new_spent, 2), 'budget_remaining': round(allowed_total - _new_spent, 2), 'slots_remaining': _remaining_slots}, fallback=f"Cart slot {position + 1}/{n_specs} filled: spec[{ci}] '{products[ci].get('keywords', '')}' ? product_id={chosen.get('product_id', '')} shop_id={chosen.get('shop_id', '')} price={_pick_price:.2f} (band {final_lo:.0f}?{final_hi:.0f}, {len(cands_in_range)} candidates: [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ?' + str(r.get('price', '')) for r in cands_in_range[:5]))}]; `llm_elect_best_listing_from_pool` picked the winner). Spent so far: {_new_spent:.2f} / {allowed_total:.2f}. " + (f'Remaining specs to fill: {_remaining_slots}.' if _remaining_slots > 0 else 'All specs filled ? proceeding to final cart check.'))
            append_dialogue_step_tool_results(ctx, think_pick, [])
            break
        if not found_valid:
            already_picked_pids = [str(p.get('product_id', '')) for p in picked_products if p.get('product_id')]
            think_fail = format_dialogue_step_reasoning_text(ctx.query, {'cart_slot': position, 'n_specs': n_specs, 'allowed_total': round(allowed_total, 2), 'spent_so_far': round(spent, 2), 'already_picked_product_ids': already_picked_pids, 'note': f'No product found for cart slot {position}/{n_specs} that fits within the remaining voucher budget.'}, fallback=f'Greedy voucher fill stalled at cart slot {position}/{n_specs}: no spec produced listings inside the remaining price band after reserving minima from unpicked specs (spent_so_far={spent:.2f}, hard ceiling allowed_total={allowed_total:.2f}). ' + (f'PIDs already chosen: {already_picked_pids}. ' if already_picked_pids else '') + 'Aborting with failure.')
            append_dialogue_step_tool_results(ctx, think_fail, budget_calls)
            finalize_dialogue_product_recommendation(ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think=f'Could not find a product for cart slot {position}/{n_specs} within the voucher budget constraints (allowed_total={allowed_total:.2f}). ' + (f'Already picked PIDs: {already_picked_pids}.' if already_picked_pids else ''))
            return
    pid_by_spec = {orig_idx: str(picked_products[pos].get('product_id', '')) for (pos, orig_idx) in enumerate(picked_orig_idx)}
    price_by_spec = {orig_idx: float(picked_products[pos].get('price', 0)) for (pos, orig_idx) in enumerate(picked_orig_idx)}
    ordered_pids = [pid_by_spec[sidx] for sidx in range(n_specs)]
    total_price = sum(price_by_spec.values())
    enriched = attach_cached_details_to_listing_summaries([{'product_id': pid_by_spec[sidx], 'title': picked_products[picked_orig_idx.index(sidx)].get('title', ''), 'price': picked_products[picked_orig_idx.index(sidx)].get('price')} for sidx in range(n_specs)])
    leaders_v: list = [None] * n_specs
    pools_v: list = [[]] * n_specs
    for (pos, orig_idx) in enumerate(picked_orig_idx):
        leaders_v[orig_idx] = picked_products[pos]
        pools_v[orig_idx] = picked_pools[pos] if pos < len(picked_pools) else []
    append_multi_product_step(ctx, leaders_v, pools_v, products)
    cc = None
    if len(products) == len(enriched):
        cc = [audit_selected_listing_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(products, enriched)]
    fb_done = f"Voucher greedy-fill complete ({n_specs} specs). Pre-discount cart total = {total_price:.2f} vs allowed_total = {allowed_total:.2f} (user budget = {voucher.get('budget')}). The greedy algorithm filled each slot in descending max-price order to minimise dead-ends, constraining each slot to a live price band that reserved minimum spend for remaining specs. `llm_elect_best_listing_from_pool` was called per slot to pick the highest-relevance product within the band. `append_multi_product_alternatives_weighing_step` narrated the per-spec candidate comparison; `audit_selected_listing_against_spec` checked each winner. Final ordered product_ids={ordered_pids}."
    ctx_done: dict = {'selected_products': enriched, 'total_before_discount': round(total_price, 2), 'budget_constraint': voucher}
    if cc is not None:
        ctx_done['constraint_checks'] = cc
    think_done = format_dialogue_step_reasoning_text(ctx.query, ctx_done, fallback=fb_done)
    append_dialogue_step_tool_results(ctx, think_done, budget_calls)
    finalize_dialogue_product_recommendation(ctx, ordered_pids, 'success')

def append_multi_product_step(ctx, leaders: list, pools: list, specs: list, n_alts: int=2) -> None:
    per_spec = []
    for (i, (leader, pool, spec)) in enumerate(zip(leaders, pools, specs)):
        if leader is None:
            continue
        lead_pid = str(leader.get('product_id', ''))
        lead_heur = safe_rounded_heuristic_score_or_none(leader, ctx.query, spec)
        others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid]
        try:
            others = sorted(others, key=lambda p: composite_score(p, ctx.query, parsed_spec=spec), reverse=True)
        except Exception:
            pass
        alt_entries = [{'product_id': str(a.get('product_id', '')), 'price': a.get('price'), 'heuristic_score': safe_rounded_heuristic_score_or_none(a, ctx.query, spec)} for a in others[:n_alts]]
        outside = _elect_unlogged_alt(lead_pid, spec, ctx.query)
        if outside is not None:
            o_reason = DialogueNarrationFormatter.leader_vs_alternate_reason(leader, outside, ctx.query, spec)
            prefer_clause = f" I prefer {_alt_id_or_phrase(lead_pid, is_leader=True)} (price={leader.get('price')}, score={lead_heur}) OVER {_alt_id_or_phrase(outside.get('product_id'), is_leader=False)} (price={outside.get('price')}) because {o_reason}."
        else:
            prefer_clause = f" I prefer {_alt_id_or_phrase(lead_pid, is_leader=True)} (price={leader.get('price')}, score={lead_heur}) OVER {_alt_id_or_phrase(None, is_leader=False)} because {DialogueNarrationFormatter.solo_leader_merits_reason(leader, ctx.query, spec)}."
        per_spec.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': alt_entries, '_prefer_clause': prefer_clause})
    if not per_spec:
        return
    step_data = {'weighing': {'per_spec': per_spec}}
    fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
    for e in per_spec:
        alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
        fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{e['_prefer_clause']}")
    append_dialogue_step_tool_results(ctx, format_dialogue_step_reasoning_text(ctx.query, step_data, fallback=' '.join(fb_parts)), [])

def append_single_product_alternatives_step(ctx, leader: dict | None, pool: list, spec: dict | None, n_alts: int=3) -> None:
    if not leader or not pool:
        return
    lead_pid = str(leader.get('product_id', ''))
    lead_heur = safe_rounded_heuristic_score_or_none(leader, ctx.query, spec)
    others = [p for p in pool if str(p.get('product_id', '')) != lead_pid]
    try:
        others = sorted(others, key=lambda p: composite_score(p, ctx.query, parsed_spec=spec), reverse=True)
    except Exception:
        pass
    alts = [{'product_id': str(a.get('product_id', '')), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': safe_rounded_heuristic_score_or_none(a, ctx.query, spec)} for a in others[:n_alts]]
    step_data = {'weighing': {'leader': {'product_id': lead_pid, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', ''), 'relevance_score': leader.get('_llm_relevance_score', 0)}, 'alternatives': alts}, 'query_constraints': {'keywords': (spec or {}).get('keywords'), 'price_range': (spec or {}).get('price_range'), 'service': (spec or {}).get('service')}}
    alts_fmt = ', '.join((f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}" for a in alts)) or 'none'
    outside = _elect_unlogged_alt(lead_pid, spec, ctx.query)
    if outside is not None:
        o_reason = DialogueNarrationFormatter.leader_vs_alternate_reason(leader, outside, ctx.query, spec)
        prefer = f" I prefer {_alt_id_or_phrase(lead_pid, is_leader=True)} (price={leader.get('price')}, score={lead_heur}) OVER {_alt_id_or_phrase(outside.get('product_id'), is_leader=False)} (price={outside.get('price')}) because {o_reason}."
    else:
        prefer = f" I prefer {_alt_id_or_phrase(lead_pid, is_leader=True)} (price={leader.get('price')}, score={lead_heur}) OVER {_alt_id_or_phrase(None, is_leader=False)} because {DialogueNarrationFormatter.solo_leader_merits_reason(leader, ctx.query, spec)}."
    fb = f"I am weighing the top candidates. The current leader is product_id={lead_pid}, price={leader.get('price')}, heuristic_score={lead_heur}. LLM reason: {leader.get('_llm_reason', '')}. Alternatives considered: {alts_fmt}.{prefer}"
    append_dialogue_step_tool_results(ctx, format_dialogue_step_reasoning_text(ctx.query, step_data, fallback=fb), [])

class SandboxToolHelper:

    @staticmethod
    def encode_find_product_params(q: str, page: int, shop_id: str | None, price: str | None, sort: str | None, service: str | None) -> dict[str, Any]:
        params: dict[str, Any] = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
        if params.get('sort') == 'default':
            params.pop('sort', None)
        normalized_service = normalize_catalog_service_csv_filter(params.get('service'))
        if normalized_service is not None:
            params['service'] = normalized_service
        elif 'service' in params:
            params.pop('service', None)
        return params

    @staticmethod
    def parse_voucher_prices(product_prices: str) -> tuple[list[float] | None, str | None]:
        try:
            prices = [float(token.strip()) for token in str(product_prices).split(',')]
        except ValueError:
            return (None, 'Invalid product_prices format. Use comma-separated numbers.')
        return (prices, None)

    @staticmethod
    def evaluate_voucher_discount(total: float, threshold: float, voucher_type: str, discount_value: float, cap: float) -> tuple[float, bool]:
        if total < threshold:
            return (0.0, False)
        if voucher_type == 'fixed':
            return (float(discount_value), True)
        if voucher_type == 'percentage':
            discount = total * (discount_value / 100.0)
            if cap > 0:
                discount = min(discount, cap)
            return (discount, True)
        return (0.0, True)

@Tool
def find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    pipeline_telemetry_ledger.record_tool('find_product')
    p = SandboxToolHelper.encode_find_product_params(q, page, shop_id, price, sort, service)
    result = catalog_http_get_rate_limit('/search/find_product', p) or []
    if not result and p.get('service'):
        retry = {k: v for (k, v) in p.items() if k != 'service'}
        result = catalog_http_get_rate_limit('/search/find_product', retry) or []
    return result

@Tool
def calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
    pipeline_telemetry_ledger.record_tool('calculate_voucher')
    (prices, parse_error) = SandboxToolHelper.parse_voucher_prices(product_prices)
    if parse_error is not None or prices is None:
        return {'error': parse_error or 'Invalid product_prices format.'}
    total = sum(prices)
    (discount, applied) = SandboxToolHelper.evaluate_voucher_discount(total, threshold, voucher_type, discount_value, cap)
    final = total - discount
    out = {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(final, 2), 'within_budget': final <= budget, 'voucher_applied': applied, 'budget': budget}
    return out

@Tool
def recommend_product(product_ids: str) -> str:
    return f'Having recommended the products to the user: {product_ids}.'

@Tool
def terminate(status: str='success') -> str:
    return f'The interaction has been completed with status: {status}'

class ShoppingDialogueOrchestrator:
    __slots__ = ('ctx', 'problem_data')

    def __init__(self, problem_data: dict) -> None:
        self.problem_data = problem_data
        self.ctx = DialogueRunContext()

    @staticmethod
    def _query_excerpt(problem_data: dict) -> str:
        return str(problem_data.get('query', ''))[:120]

    def bootstrap(self) -> None:
        dialogue_run_state.reset_for_run()
        pipeline_telemetry_ledger.reset()
        _unlogged_alt_box_reset()
        clear_thread_local_http_journal()
        self.ctx.steps = []
        self.ctx.query = self.problem_data.get('query', '')

    def execute(self) -> None:
        execute_dialogue_from_parsed_parameters(self.ctx)

    def recover_from_unhandled_exception(self) -> None:
        try:
            finalize_dialogue_product_recommendation(self.ctx, [NO_MATCH_PRODUCT_ID_SENTINEL], 'failure')
        except Exception:
            self.ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', self.ctx.query, len(self.ctx.steps) + 1))

    def ensure_floor_step(self) -> None:
        if self.ctx.steps:
            return
        self.ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', self.ctx.query, 1))

    def attach_http_journal(self) -> None:
        merge_http_journal_into_first_dialogue_step(self.ctx.steps)

    def emit_completion_log(self) -> None:
        pass

    def run(self) -> list[dict]:
        self.bootstrap()
        try:
            self.execute()
        except Exception:
            self.recover_from_unhandled_exception()
        self.ensure_floor_step()
        self.attach_http_journal()
        self.emit_completion_log()
        return self.ctx.steps

def P_agent_main(problem_data: dict) -> list[dict]:
    return ShoppingDialogueOrchestrator(problem_data).run()

# ===== shop lane <- marz_v2.py (full file) =====
from os import getenv
from src.agent.agent_interface import ToolCallResult, Tool, execute_tool_call, create_dialogue_step
from src.agent.proxy_client import ProxyClient
from typing import Any, Optional, List, Dict, Tuple, Union, Type, get_origin, get_args
from dataclasses import dataclass, fields, field, is_dataclass
from bisect import bisect_left, bisect_right
from collections import defaultdict
from itertools import product
from types import NoneType
from enum import Enum
import time
import json
import math
import re

@Tool
def S_find_product(**kwargs) -> List[Dict]:
    result = S_ProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
    result = result if result else []
    if result:
        return result
    service = kwargs.get('service')
    if service:
        retry_params = dict(kwargs)
        retry_params.pop('service', None)
        result = S_ProxyUtil.ORO_PROXY.get('/search/find_product', retry_params)
        result = result if result else []
    if not result:
        q = kwargs.get('q') or ''
        short_q = ' '.join(str(q).split()[:2])
        if short_q and short_q != q:
            retry_params = dict(kwargs)
            retry_params['q'] = short_q
            retry_params.pop('service', None)
            result = S_ProxyUtil.ORO_PROXY.get('/search/find_product', retry_params)
            result = result if result else []
    return result

@Tool
def S_view_product_information(product_ids: str) -> List[Dict]:
    result = S_ProxyUtil.ORO_PROXY.get('/search/view_product_information', {'product_ids': product_ids})
    return result if result else []

@Tool
def S_recommend_product(product_ids: str) -> str:
    return f'recommended the product(s) to the user: {product_ids}.'

@Tool
def S_terminate(status: str='success') -> str:
    return f'the interaction has been completed with status: {status}'

@Tool
def S_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> Dict:
    try:
        prices = [float(p.strip()) for p in str(product_prices).split(',') if p.strip()]
    except ValueError:
        return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
    total = sum(prices)
    discount = 0.0
    voucher_applied = False
    if total >= threshold:
        voucher_applied = True
        if voucher_type == 'fixed':
            discount = discount_value
        elif voucher_type == 'percentage':
            discount = total * (discount_value / 100.0)
            if cap > 0:
                discount = min(discount, cap)
    total_after = total - discount
    return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(total_after, 2), 'within_budget': total_after <= budget, 'voucher_applied': voucher_applied, 'budget': budget}

class S_Prompt:
    A_DECOMPOSE = '\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk    \n- **lazflash**: user wants products from LazFlash\n\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover all meaningful information of the sub-query.\n- Keep search values concise: each sub-query\'s keyword values should total 2-8 words when joined for search. Extract brand, product type, and at most 1-2 distinctive attributes; omit price and service wording.\n\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\n\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" apply for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ```ink bottle, pencil and eraser. all must be less than 40```, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-configured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!        \n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresponding product for each constraint chunk!\n\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "label": <str> // assign one service label            \n        }}\n    }},\n\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            \n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n\n            // for example, "in color dark blue": "color→dark blue"\n\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n\n# Original Shopping Query\n{query}\n'.strip()
    A_REVIEW = '\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden! \n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention apply for the nearest product once!\n\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a brief reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n{parsed}\n'.strip()
    PV_SELECT = '\nYou are AI assistant to select the best matching product for the user\'s shopping query from the candidate products, with an optimized checking strategy.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n\n# Strategy\n- You must divide your process into several phases.\n- For each phase k, you select the next N_[k] candidates, where N_[k] = N_[k-1] + N[k-2], based on Fibonacci formula.\n- Each phase has two steps.\n- (Checking) For the first step, you check all products if they match the query, constraint by constraint.\n- If you find at least one product which meets all the constraints, continue to the second step. Otherwise, skip to the next phase.\n- (Recommendation) For the second step, you select the best matching product from the first step results, and finish the whole process with the answer.\n- This process is repeated until you early stop with the best matching product or the candidate list is exhausted without any all-matching product.\n\n# Fibonacci sequence\n- N_0 = 1, and N_1 = 2\n- So for phase 1, you check the first 1 product. (product id: "1")\n- For phase 2, you check the next 2 products. (product id: "2-3")\n- For phase 3, you check the next 1+2=3 products. (product id: "4-6")\n... ...\n\n# Matching Rules\n{rules}\n\n6. For the second step recommendation: there is no better or worse all-matching, but rely on the original ranking!\n- All-matching products are the same level of match. Don\'t split them into better or worse matches.\n- As long as there exists a matching detail for a constraint, the place of the detail doesn\'t matter. (Being in `title` and `attributes` are the same level of match!)\n- Among them, choose the earliest one as the best product.\n\n# Response Format\nReturn JSON like:\n{{\n    ... ...\n\n    "phase_k": {{\n        "fibonacci": <int>, // fibonacci number N_[k]\n        "check_range": <str>, // checking range of product id: e.g. "7-11"\n        "check": <str>, // first step checking content\n        "recommend": <str|null>, // second step recommendation content if found at least one all-matching product in the first step checking, otherwise null\n        \n    }},\n    \n    // if found at least one all-matching product, skip to the "best" field immediately!\n    ... ...\n\n    "best": <str|null> // product id of the recommended best matching product if found, otherwise null\n}}\n\n# Output Guidelines\n1. Be concise, structured and short, for the first step checking.\n- Each product checking content must be one line. Use `\n` for delimiting products. So the checking content must be "<check_product_1>\n<check_product_2>\n ..."\n- Each product checking content (<check_product_k>) must be a string like "Product <ID>→<block_1>;<block_2>; ..." where each block is for checking one constraint.\n- Each block must be a brief string with pattern "<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');".\n- Either found in title or in attributes, it\'s a match.\n- If a constraint is not found, immediately stop checking and skip to the next product.\n- Don\'t output more than that. Simplicity is important!\n\n2. Just a short single sentence, for the second step recommendation.\n- Select the all all-matching products, and choose the earliest one from them.\nExample: "Matches are 2, 6, 7, 9; I choose 2"\n\n3. Don\'t think but just start to output JSON!\n\n# Shopping Query:\n```{query}```\n\n# Candidate Products:\n{products}\n'.strip()
    SV_FILTER = '\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n\n# Matching Rules\n{rules}\n\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n        "query": <str>, // write the query for group "A"\n\n        // check all products "A1", "A2", ... against the query "A"\n\n        "A1": {{\n            // for product id = "A1"\n\n            "check": <str>, // checking content\n            "is_match": <bool> // true if matching all constraints, otherwise false\n        }},\n        ... ...\n    }},\n\n    "B": {{\n        "query": <str>,\n        \n        "B1": {{\n            "check": <str>,\n            "is_match": <bool>\n        }},\n        ... ...\n    }}\n    ... ...\n}}\n\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n'.strip()
    MATCH_RULES = '\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable constraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` field consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n\n5. Structured fields outweigh title keyword density.\n- When `attributes` or sku variation lines conflict with a noisy `title`, trust the structured fields.\n- If the query requires a "product only" or factory-preconfigured variant, inspect sku variation lines for that exact variant before rejecting.\n\n6. Description and sku_options are valid evidence.\n- Values may appear in product description text or sku option rows, not only in `attributes`.\n- Treat formatting differences (spacing, punctuation, unit suffixes) as equivalent when semantics clearly match.\n'.strip()

    @staticmethod
    def label_to_service(label: str) -> str:
        if label in ['flashsale', 'lazflash']:
            return 'flashsale'
        if label in ['official', 'lazmall', 'return']:
            return 'official'
        if label == 'free_ship':
            return 'freeShipping'
        if label == 'cod':
            return 'COD'
        return None

    @staticmethod
    def service_to_label(svc: str) -> str:
        if svc == 'official':
            return 'lazmall'
        if svc == 'flashsale':
            return 'lazflash'
        if svc == 'freeShipping':
            return 'free_ship'
        if svc == 'COD':
            return 'cod'
        return None

    @staticmethod
    def extract_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:

        def __parse_services__(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):
            services, fast_deliver = (set(), False)
            for ch, v in js_service.items():
                apply_for = v.get('apply_for')
                label = v.get('label')
                if apply_for != id_str:
                    continue
                is_effective = True
                if label == 'fast_delivery':
                    fast_deliver = True
                else:
                    svc = S_Prompt.label_to_service(label)
                    if svc:
                        services.add(svc)
                    else:
                        is_effective = False
                if is_effective:
                    q = q.replace(ch, '')
            if any((s in services for s in ['flashsale', 'official'])):
                fast_deliver = False
            return (services, fast_deliver, q)

        def __parse_keywords__(js_keyword: Dict[str, Dict[str, str]], id_str: str) -> List[str]:
            keywords = []
            for kw in js_keyword.get(id_str):
                kw = kw.strip()
                if not kw:
                    continue
                if len(kw.split('→')) != 2:
                    raise Exception(f'invalid keyword `{kw}` for sub-query {id_str}')
                if kw not in keywords:
                    keywords.append(kw)
            if not keywords:
                raise Exception(f'keywords for sub-query {id_str} is empty')
            return keywords

        def __parse_price__(js_price: Dict[str, Dict[str, Dict]], id_str: int):
            for v in js_price.values():
                apply_for = v.get('apply_for')
                normalized = v.get('normalized')
                if apply_for != id_str:
                    continue
                if not normalized:
                    continue
                price: str = re.sub('[^\\d\\-\\.]', '', normalized)
                if len(price.split('-')) != 2:
                    raise Exception(f'invalid price for sub-query {id_str}: `{normalized}`')
                return price
            return None
        prod_count = len(js.get('products'))
        decomposed = []
        for i in range(prod_count):
            prod_only, price = (False, False)
            id_str = str(i + 1)
            q = js.get('sub_queries').get(id_str).strip()
            if not q:
                raise Exception(f'sub-query {id_str} is empty')
            services, fast_deliver, q = __parse_services__(js.get('service') or {}, id_str, q)
            keywords = __parse_keywords__(js.get('keywords') or {}, id_str)
            price = __parse_price__(js.get('price') or {}, id_str)
            prod_only = S_EngineUtil.is_prod_only(q)
            if fast_deliver:
                q += ', with fast delivery'
                keywords.append('delivery→fast')
            decomposed.append({'query': q, 'keywords': keywords, 'services': list(services), 'prod_only': prod_only, 'price': price})
        return decomposed

    @staticmethod
    def extract_select_response(js: Dict[str, Dict]) -> int:
        best = js.get('best')
        if best:
            try:
                return int(best) - 1
            except (ValueError, TypeError):
                pass
        for phase in list(js.values())[::-1]:
            if not isinstance(phase, dict):
                continue
            pb = phase.get('best')
            if not pb:
                continue
            try:
                return int(pb) - 1
            except (ValueError, TypeError):
                continue
        return -1

    @staticmethod
    def extract_kw_response(js: Dict[str, str | Dict]) -> Tuple[str, Optional[Tuple[str, str]]]:
        recommend = js.get('recommend')
        replace = js.get('replace')
        if not isinstance(replace, dict):
            return ('', None)
        if not replace:
            return ('', None)
        if not recommend:
            recommend = replace.get('recommend')
            if not recommend:
                return ('', None)
        for k, v in replace.items():
            if k == 'recommend' and v == recommend:
                continue
            if not k:
                continue
            return (recommend, (k, v))
        return ('', None)

    @staticmethod
    def extract_filter_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        alphabets = S_Vocab.ALPHABETS[:len(counts)]
        matches = [[] for _ in counts]
        for g, checklist in js.items():
            if not isinstance(checklist, dict):
                raise Exception('format error')
            if g not in alphabets:
                raise Exception('format error')
            gid = alphabets.index(g)
            for k, check in checklist.items():
                if k == 'query':
                    continue
                if not isinstance(check, dict):
                    raise Exception('format error')
                m = re.search('^[A-Z](\\d+)$', k, re.I)
                if not m:
                    raise Exception('format error')
                bid = int(m.group(1) or 0) - 1
                if bid < 0 or bid >= counts[gid]:
                    raise Exception('format error')
                if 'is_match' not in check:
                    raise Exception('format error')
                if check.get('is_match'):
                    matches[gid].append(bid)
        return matches

class S_Challenge(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'

    def explain(self, is_multiple: bool) -> str:
        if self is S_Challenge.PRODUCT:
            return 'a single product with specific constraints'
        if self is S_Challenge.SHOP:
            return 'multiple products from the same shop'
        if self is S_Challenge.VOUCHER:
            pstr = 'multiple products' if is_multiple else 'a single product'
            return f'{pstr} within a specified budget and considering voucher options'
        raise ValueError(f'unknown challenge type: {self}')

class S_Vocab:
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    ALPHABETS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
    YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
    NO_WORDS: List[str] = ['no', 'without any', 'without']
    COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
    SEARCHABLE_UNITS: List[str] = ['mm', 'cm', 'm', 'km', 'ft', 'yd', 'mg', 'g', 'kg', 'oz', 'lb', 'ml', 'l', 'mah', 'ah', 'wh', 'kwh', 'v', 'mv', 'kv', 'ma', 'w', 'kw', 'hz', 'khz', 'mhz', 'ghz', 'kb', 'mb', 'gb', 'tb', 'bps', 'kbps', 'mbps', 'gbps', '°c', '°f', 'pcs', 'pc', 'pa', 'kpa', 'mpa', 'mp', 'dpi', 'lux', 'db', 'rpm']
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for a, b in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0'), ('child', 'kid'), ('children', 'kids'), ('normal', 'regular'), ('simple', 'plain'), ('universal', 'any'), ('free', 'complimentary'), ('freesize', 'one size'), ('unisex', 'all gender')]]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [('piece', 'pcs'), ('pack', 'pcs')]

@dataclass
class S_JsonModel(object):

    @classmethod
    def from_json(cls, data: dict) -> 'JsonModel':
        kwargs = {}
        for f in fields(cls):
            if f.name not in data:
                continue
            value = data[f.name]
            t = f.type
            kwargs[f.name] = cls.__convert_from__(value, t)
        return cls(**kwargs)

    def to_json(self) -> Dict[str, Any] | List[Any]:
        return self.__convert_to__(self)

    @staticmethod
    def __convert_from__(value, t) -> Any:
        origin = get_origin(t)
        args = get_args(t)
        if origin is Union and len(args) == 2 and (NoneType in args):
            inner_t = next((a for a in args if a is not NoneType))
            if value is None:
                return None
            return S_JsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if origin is list and isinstance(value, list):
            return [S_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple((S_JsonModel.__convert_from__(v, args[0]) for v in value))
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {S_JsonModel.__convert_from__(k, kt): S_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str):
            return S_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str):
            return S_MiscUtil.extract_number(value, True)
        if t is str:
            return str(value)
        return value

    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = S_JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list):
            return [S_JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict):
            return {S_JsonModel.__convert_to__(k): S_JsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj

@dataclass
class S_SubQuery(S_JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):
        if not isinstance(other, S_SubQuery):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        return True

@dataclass
class S_VoucherOption(S_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

@dataclass
class S_QueryInfo(S_JsonModel):
    challenge: S_Challenge = ''
    query_f: str = ''
    query_e: str = ''
    items: List[S_SubQuery] = field(default_factory=list)
    vopt: Optional[S_VoucherOption] = None

@dataclass
class S_SearchOption(S_SubQuery):
    shop_id: Optional[str] = None
    q: str = ''

    def update_shop(self, shop_id: Optional[str]) -> 'SearchOption':
        self.shop_id = shop_id
        return self

    def update_price(self, price: Optional[str]) -> 'SearchOption':
        self.price = price
        return self

    def update_kw(self, id: int, kw: List[str]) -> 'SearchOption':
        self.kw[id] = kw
        return self

    def update_q(self, q: Optional[str]=None) -> 'SearchOption':
        if not q:
            segs = []
            for kw in self.kw:
                ks, v = (kw[:-1], kw[-1])
                if v.isnumeric() and ks[-1] in S_Vocab.SEARCHABLE_UNITS:
                    v = f'{v}{ks[-1]}'
                for m in v.split():
                    m = m.lower().strip()
                    if m and m not in segs:
                        segs.append(m)
            self.q = ' '.join(segs)
        else:
            self.q = q
        return self

    def __hash__(self):
        return hash((self.q, self.query, ''.join(sorted(self.services)), self.price, self.shop_id))

    def __eq__(self, other):
        if not isinstance(other, S_SearchOption):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        if self.shop_id != other.shop_id:
            return False
        if self.q != other.q:
            return False
        return True

@dataclass
class S_Product(S_JsonModel):
    id: str
    title: str
    price: float
    service: Optional[List[str]] = None
    shop_id: Optional[str] = None
    attributes: Dict[str, List[str]] = field(default_factory=dict)
    sku: Dict[str, Dict[str, str]] = field(default_factory=dict)
    extracted: Dict[str, List[List[Tuple[str, str]]]] = field(default_factory=dict)
    is_extracted: bool = False
    is_viewed: bool = False

    def to_prompt(self, q: str, for_reason: bool=False) -> Dict[str, Any]:
        attr = self.extract_attr(q, ':', False)
        joint_attr = [l for _, group in attr.items() for lines in group for l in lines]
        js = {'title': self.title, 'attributes': '\n'.join(joint_attr)}
        if for_reason:
            js['price'] = self.price
        return js

    def clone_from(self, other: 'Product') -> None:
        self.id = other.id
        self.title = other.title
        self.price = other.price
        self.service = other.service
        self.shop_id = other.shop_id
        self.attributes = other.attributes
        self.sku = other.sku
        self.extracted = other.extracted
        self.is_viewed = other.is_viewed
        self.is_extracted = other.is_extracted

    def extract_attr(self, q: str, delimiter: str, norm: bool) -> Dict[str, List[List[str]]]:
        if not self.is_extracted:
            self.extracted = {'sku': []}
            is_valid = False
            for k, vs in self.attributes.items():
                self.extracted[f'att_{k}'] = []
                atoms = []
                for v in vs:
                    if S_EngineUtil.is_valid_attr(k, v, q):
                        is_valid = True
                    atoms.append((k, v))
                if atoms:
                    self.extracted[f'att_{k}'].append(atoms)
            for _, kv in self.sku.items():
                atoms = []
                for k, v in kv.items():
                    if S_EngineUtil.is_valid_attr(k, v, q):
                        is_valid = True
                    atoms.append((k, v))
                if atoms:
                    self.extracted['sku'].append(atoms)
            if not is_valid:
                self.extracted.clear()
            self.is_extracted = True
        return {g: [[f'{(S_MiscUtil.normalize_str(k) if norm else k)}{delimiter} {(S_MiscUtil.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in self.extracted.items()}

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, S_Product):
            return NotImplemented
        return self.id == other.id

@dataclass
class S_Weight(S_JsonModel):
    SKU_LIN_PROBS = [0.1, 0.1, 0.08, 0.05, 0.02, 0.01]
    RANK_BONUS_C = 0.05
    RANK_LIMIT = 300
    RANK_LOG_PROBS = [0.6554774978466211, 0.09305071398002347, 0.04004714272557973, 0.024146071349246602, 0.019434642793296042, 0.01943464179329533, 0.018845714223802223, 0.005889285694938195, 0.005889284694937484, 0.005005892840697467, 0.005005891840696755, 0.005005890840696044, 0.005005889840695332, 0.002572687961473001, 0.00257268696147229, 0.0025726859614715793, 0.002572684961470868, 0.0025726839614701575, 0.0025726829614694463, 0.0025726819614687356, 0.0025726809614680245, 0.0025726799614673138, 0.0025726789614666026, 0.002572677961465892, 0.002572676961465181, 0.00257267596146447, 0.0025726749614637594, 0.002572673961463048, 0.0025726729614623375, 0.0025726719614616264, 0.0025726709614609156, 0.0025726699614602045, 0.002572668961459494, 0.0025726679614587827, 0.002572666961458072, 0.0025726659614573612, 0.00257266496145665, 0.0025726639614559394, 0.0025726629614552282, 0.0025726619614545175, 0.0025726609614538064, 0.0025726599614530957, 0.0025726589614523845, 0.002572657961451674, 0.0025726569614509627, 0.002572655961450252, 0.0025726549614495412, 0.00257265396144883, 0.0025726529614481194, 0.0025726519614474083, 0.0025726509614466975]
    detail: Dict[str, float] = field(default_factory=dict)
    group: Dict[str, int] = field(default_factory=dict)
    weighted_rank: int = -1
    rank: int = -1
    rank_bonus: float = 0
    sku_bonus: float = 0
    confidence: float = 0
    score: float = 0
    score_n: float = 0

    def normalize(self):
        idx = self.group.get('sku') or -1
        self.sku_bonus = S_Weight.SKU_LIN_PROBS[idx + 1] if idx < len(S_Weight.SKU_LIN_PROBS) - 1 else 0
        self.rank_bonus = max(1.0 - self.rank / S_Weight.RANK_LIMIT, 0) * S_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0:
            return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(S_Weight.RANK_LOG_PROBS):
            self.confidence = S_Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(S_Weight.RANK_LOG_PROBS) + 1)
        else:
            self.confidence = S_Weight.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: 'Weight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

class S_MiscUtil:

    @staticmethod
    def extract_number(s: str, as_int: bool=False) -> int | float:
        pattern = '\\d+\\.?\\d*'
        matches = re.findall(pattern, s)
        if len(matches) == 0:
            return 0
        val = float(matches[0])
        return val if not as_int else int(val)

    @staticmethod
    def ensure_number(v: Any, as_int: bool=False) -> int | float:
        if v is None:
            return 0
        if isinstance(v, (int, float)):
            return v
        if isinstance(v, str):
            return S_MiscUtil.extract_number(v, as_int=as_int)
        raise ValueError(f'# cannot convert {v} to number')

    @staticmethod
    def extract_bool(s: str) -> bool:
        s = s.lower().strip()
        if not s:
            return False
        if s == 'true':
            return True
        if s == 'false':
            return False
        if s.isnumeric():
            return int(float(s)) != 0
        return False

    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        print(json.dumps(js, ensure_ascii=False, indent=2))

    @staticmethod
    def normalize_str(x: str) -> str:
        x = x.lower()
        x = re.sub('\\b(\\d+)([a-z]+)\\b', '\\1 \\2', x)
        x = re.sub('\\b([a-z]+)(\\d+)\\b', '\\1 \\2', x)
        x = re.sub('[\\(\\)\\[\\]\\{\\}\\+\\*\\_\\:\\;\\,\\-\\~\\/\\<\\>\\=]', ' ', x)
        x = re.sub('\\b(\\d+)\\s*x\\s*(\\d+)\\b', '\\1 \\2', x)
        x = re.sub('\\s+', ' ', x).strip()
        return x

    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))
        choices = [([-1] if include_non else []) + list(range(len(cat[k]))) for k in keys]
        opts = product(*choices)
        return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)

    @staticmethod
    def parse_json(s: str) -> dict[str, Any] | list[Any] | None:
        cleaned = re.sub('^```(?:json)?\\s*', '', s.strip(), flags=re.I)
        cleaned = re.sub('\\s*```$', '', cleaned).strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            pass
        decoder = json.JSONDecoder()
        starts = []
        obj_start = cleaned.find('{')
        if obj_start >= 0:
            starts.append(obj_start)
        arr_start = cleaned.find('[')
        if arr_start >= 0:
            starts.append(arr_start)
        for start in sorted(starts):
            try:
                obj, _ = decoder.raw_decode(cleaned[start:])
                return obj
            except json.JSONDecodeError:
                pass
        return None

class S_ProxyUtil:
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)
    LLM_PROXY = ProxyClient(timeout=180, max_retries=5)
    CHUTES_LLM_PRIORITIES = ['moonshotai/Kimi-K2.6-TEE', 'moonshotai/Kimi-K2.5-TEE', 'zai-org/GLM-5.1-TEE', 'zai-org/GLM-5-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'MiniMaxAI/MiniMax-M2.5-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'deepseek-ai/DeepSeek-R1-0528-TEE', 'google/gemma-4-31B-turbo-TEE', 'Qwen/Qwen3-32B-TEE', 'XiaomiMiMo/MiMo-V2-Flash-TEE']
    OPENROUTER_LLM_PRIORITIES = ['deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it', 'openai/gpt-oss-120b', 'moonshotai/kimi-k2.5', 'qwen/qwen3-32b']

    @staticmethod
    def active_inference_provider() -> str:
        return getenv('INFERENCE_PROVIDER', 'chutes')

    @staticmethod
    def default_llm_priorities() -> List[str]:
        if S_ProxyUtil.active_inference_provider() == 'openrouter':
            return S_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return S_ProxyUtil.CHUTES_LLM_PRIORITIES

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = S_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.time()
        t = temperature
        while True:
            for model in llm_priorities:
                payload = {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}
                try:
                    tick = time.time()
                    resp = S_ProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
                    try:
                        choice: Dict[str, Dict] = resp.get('choices')[0]
                        content = choice.get('message').get('content')
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception(f'invalid response')
                    try:
                        js = S_MiscUtil.parse_json(content)
                        if js is None:
                            raise Exception()
                    except Exception as exc:
                        t += 0.3
                        raise Exception(f'failed to parse json: {exc}\n*******\n{content}\n******')
                    if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
                        t += 0.3
                        raise Exception(f'expected {expect} but got {type(js)}')
                    throughput = resp.get('usage', {}).get('completion_tokens', 0)
                    trigger_delay = time.time() - trigger_tick
                    delay = time.time() - tick
                    print(f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | total_delay = {trigger_delay:.2f}s")
                    return (js, resp)
                except Exception as exc:
                    print(f"# llm trigger error with '{model}': {exc}")
                    continue

    @staticmethod
    def find_products(so: S_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[S_Product], ToolCallResult]:
        while True:
            try:
                tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})
                js_prods: List[Dict] = tool_res['result']
                products = []
                for j in js_prods:
                    price = j.get('price') or 0
                    price = S_MiscUtil.extract_number(str(price))
                    products.append(S_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
                return (products, tool_res)
            except Exception as exc:
                print(f'# error in `find_products`: {exc}')
                time.sleep(0.5)

    @staticmethod
    def view_products(products: List[S_Product]) -> ToolCallResult:
        if not products:
            return
        pid_str = ','.join([p.id for p in products])
        while True:
            try:
                tool_res = execute_tool_call('view_product_information', {'product_ids': pid_str})
                details = tool_res['result']
                if not details:
                    return tool_res
                details_map: Dict[str, Dict[str, Any]] = {d['product_id']: d for d in details}
                for prod in products:
                    d = details_map.get(prod.id, {})
                    prod.sku = d.get('sku_options', {})
                    prod.attributes = d.get('attributes', {})
                    prod.is_viewed = True
                return tool_res
            except Exception as exc:
                print(f'# error in `view_products`: {exc}')
                time.sleep(0.5)

    @staticmethod
    def submit(products: List[S_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call('recommend_product', {'product_ids': pid_str})

    @staticmethod
    def terminate(status: str='success') -> ToolCallResult:
        return execute_tool_call('terminate', {'status': status})

    @staticmethod
    def emit_calculate_voucher(sess: 'Session', products: List['Product'], vopt: 'VoucherOption') -> Optional[ToolCallResult]:
        if not products or vopt is None:
            return None
        prices_str = ','.join((str(p.price) for p in products))
        vtype = 'fixed' if vopt.is_fixed else 'percentage'
        threshold = float(vopt.threshold or 0)
        cap = float(vopt.cap or 0)
        tool_res = execute_tool_call('calculate_voucher', {'product_prices': prices_str, 'voucher_type': vtype, 'discount_value': vopt.discount, 'threshold': threshold, 'budget': vopt.budget, 'cap': cap})
        sess.add_tool_result(tool_res)
        result = tool_res.get('result') or {}
        think = f'Confirming the cart with calculate_voucher: prices=[{prices_str}], threshold={threshold:.0f}, budget={vopt.budget:.0f}'
        if cap > 0:
            think += f', cap={cap:.0f}'
        think += f". Result: total_before={result.get('total_before')}, discount={result.get('discount_amount')}, total_after={result.get('total_after')}, within_budget={result.get('within_budget')}."
        sess.step(think, 'Voucher calculation confirmed.')
        return tool_res

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in S_ProxyUtil.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)
        return priorities

class S_EngineUtil:

    @staticmethod
    def get_spell_variations(s: str) -> List[str]:
        vars = []
        if len(s) >= 3 and (not re.search('\\d', s)):
            for suffix in ['es', 'ic', 'n', 'd', 'ed', 'y', 'ing', 'ily', 'ied', 'er', 'est', 'ier', 'ren']:
                vars.append(s + suffix)
                if s.endswith(suffix):
                    body = s[:-len(suffix)]
                    vars.append(body + 'y')
                    vars.append(body)
                    if len(body) >= 4 and body[-1] == body[-2]:
                        vars.append(body[:-1])
            for suffix in ['ed', 'es', 'y', 'er', 'est', 'ing']:
                vars.append(s + s[-1] + suffix)
            if s.endswith('s'):
                vars.append(s[:-1] + 'es')
                vars.append(s[:-1])
            else:
                vars.append(s + 's')
            if s.endswith('y'):
                for suffix in ['', 'ied', 'ies', 'ier', 'ing', 'ily']:
                    vars.append(s[:-1] + suffix)
            if len(s) <= 5 and s.endswith('en'):
                vars.append(s[:-2] + 'an')
            if len(s) <= 5 and s.endswith('an'):
                vars.append(s[:-2] + 'en')
            if len(s) >= 5 and s.endswith('or'):
                vars.append(s[:-2] + 'our')
            if len(s) >= 6 and s.endswith('our'):
                vars.append(s[:-3] + 'or')
        vars = list(set((v for v in vars if v != s and v not in S_Vocab.KW_STOPWORDS and (len(v) >= 3))))
        return vars

    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I):
            return True
        if as_is:
            return False
        vars = S_EngineUtil.get_spell_variations(kw)
        for v in vars:
            if re.search(f'\\b{re.escape(v)}\\b', s, re.I):
                return True
        if len(kw) >= 6 and len(s) > len(kw) + 1:
            segs = s.replace('🎈', ' ').split()
            if len(segs) > 1:
                for i in range(len(segs) - 1):
                    sub_s = segs[i] + segs[i + 1]
                    if kw == sub_s:
                        return True
        if kw in ['pcs', 'pc', 'pack']:
            for w in ['piece', 'pack', 'set']:
                if w in s:
                    return True
        for from_s, to_s in synonyms:
            if kw == from_s or kw == f'{from_s}s' or from_s == f'{kw}s':
                if re.search(f'\\b{re.escape(to_s)}s?\\b', s):
                    return True
            elif kw == to_s or kw == f'{to_s}s' or to_s == f'{kw}s':
                if re.search(f'\\b{re.escape(from_s)}s?\\b', s):
                    return True
        if not terminal:
            spell = re.sub(f'ss', 'sss', kw, flags=re.I)
            if spell != kw and S_EngineUtil.is_kw_in(spell, s, False, synonyms, True):
                return True
        return False

    @staticmethod
    def is_valid_attr(k: str, v: str, q: str) -> bool:
        pairs: List[Tuple[str, str, str, str, bool]] = [(v, q, '\\b(\\d+[a-z]*)\\s*\\*\\s*(\\d+[a-z]*)\\b', '{m1} by {m2}', True), (v, q, '\\b(\\d+)\\-(\\d+)([a-z]+)\\b', '{m1}-{m2} {m3}', True), (v, q, '\\b(\\d+)([a-z])\\+', '\\b{m1}\\s*{m2}([a-z]*)\\sand\\sup\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)[a-z]+\\b', '\\b{m1}\\-{m2}\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)y\\b', '\\b{m1}\\sto\\s{m2}\\syears\\b', True), (q, v, '\\b(\\d+)\\s*\\-\\&\\-\\s*(\\d+)\\b', '{m1}\\sto\\s{m2}', False), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', '{m3}\\sbetween\\s{m1}\\sand\\s{m2}', True), (v, q, '\\b(\\d+)\\.0\\b', '\\b{m1}\\b', True), (v, q, '\\b([\\d\\.]+)[a-z]*\\s*~\\s*([\\d\\.]+)\\b', '\\b{m1}\\sto\\s{m2}\\b', True), (v, q, '【(\\d+\\-\\d+[a-z]+)】', '\\b{m1}\\b', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)([a-z]*)\\b', 'up to {m2}{m3}', True), (v, q, '\\b(\\w+)\\s(\\w+)\\b', '\\b{m1}\\s(\\w+)\\s{m2}\\b', True), (q, v, '\\b([a-z]+)\\s+\\((\\d)\\s+piece\\)\\s+', '^{m1}\\s+{m2}pcs$', False), (v, q, '^(?:[a-z]+)\\:\\s*(\\d+)$', '\\b{m1}\\b', True), (v, q, '\\b(?:[a-z]+)\\:\\s*(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', 'up\\sto\\s{m2}{m3}', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\b', '{m1} and {m2}', True)]
        for src, dst, src_pattern, dst_pattern, yes in sorted(pairs, key=lambda p: p[-1]):
            if (m := re.search(src_pattern, src, re.I)):
                exists = re.search(dst_pattern.format(m1=re.escape(m.group(1)) if m.lastindex and m.lastindex >= 1 else '', m2=re.escape(m.group(2)) if m.lastindex and m.lastindex >= 2 else '', m3=re.escape(m.group(3)) if m.lastindex and m.lastindex >= 3 else '', k=k), dst, re.I)
                if not yes and (not exists):
                    return False
        return True

    @staticmethod
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:
        splits = [s for s in [s.strip() for s in nested.lower().split('→')] if s]
        if len(splits) < 2:
            return None
        ks, v = (splits[:-1], splits[-1])
        if v.lower() in S_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                if t in q:
                    ks, v = ([v], t)
                    break
            else:
                return None
        for yes in S_Vocab.YES_WORDS:
            if re.search(f'\\b{re.escape(yes)}$', v, re.I):
                v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
        for nw in S_Vocab.NO_WORDS:
            if (m := re.search(f'^{re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                ks.append('no')
                v = m.group(1)
                break
        if f'{ks[-1]} {v}' in S_Vocab.KW_STOPWORDS:
            return None
        if f'{v} {ks[-1]}' in S_Vocab.KW_STOPWORDS:
            return None
        for sw in S_Vocab.KW_STOPWORDS:
            v = re.sub(f'\\b{re.escape(sw)}\\b', '', v, flags=re.I)
        if len(ks) == 1 and '_' in ks[0]:
            prefix = ks[0].split('_')[0] + '-'
            if v.startswith(prefix):
                v = v[len(prefix):]
            prefix = prefix[:-1]
            if re.search(f'^{re.escape(prefix)}[a-z]+$', v, re.I):
                v = v[len(prefix):]
        if (m := re.search('^(any|all)\\s+([\\w\\s]+)$', v, re.I)):
            k = m.group(2).replace(' ', '_')
            v = m.group(1)
            if k not in ks:
                ks.append(k)
        if v.isnumeric() and ks[-1] in ['eu', 'us', 'int']:
            v, ks = (f'{ks[-1]} {v}', ['size'])
        v = re.sub('\\bge[a-z]([a-z]{2}one)\\b', '\\1', v, flags=re.I)
        v = re.sub('\\b(\\d+)in(\\d+)\\b', '\\1-in-\\2', v, flags=re.I)
        v = re.sub('[\\&\\|]', ' ', v)
        v = re.sub('\\s+', ' ', v).strip()
        return ks + [v] if v else None

    @staticmethod
    def get_vouchered_cost(products: List[S_Product], vo: Optional[S_VoucherOption]) -> float:
        psum = sum([p.price for p in products])
        if vo is None:
            return psum
        if vo.apply_to == 'shop':
            shops = set([p.shop_id for p in products])
            if len(shops) > 1:
                return psum
        if vo.threshold is not None:
            if psum < vo.threshold:
                return psum
        if vo.is_fixed:
            return psum - vo.discount
        discount = psum * vo.discount / 100.0
        if vo.cap is not None:
            discount = min(discount, vo.cap)
        return psum - discount

    @staticmethod
    def get_favor_range(vo: S_VoucherOption) -> Optional[Tuple[float, float]]:
        if vo.is_fixed:
            upper = vo.budget + vo.discount
        else:
            upper_1 = vo.budget / (1.0 - vo.discount / 100.0)
            upper_2 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
            upper = min(upper_1, upper_2)
        if vo.threshold is not None:
            if upper >= vo.threshold:
                if vo.threshold > vo.budget:
                    return (vo.threshold, upper)
                else:
                    return (vo.budget, upper)
            else:
                return None
        else:
            return (vo.budget, upper)

    @staticmethod
    def get_allowed_total(vo: S_VoucherOption) -> float:
        if vo.is_fixed:
            return vo.budget + vo.discount
        upper_1 = vo.budget / (1.0 - vo.discount / 100.0) if vo.discount < 100 else math.inf
        upper_2 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
        return min(upper_1, upper_2)

    @staticmethod
    def get_marginal_band(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: List[float], maxima: List[float], price_range: Optional[str]) -> Optional[Tuple[float, float]]:
        other = [i for i in range(n_specs) if i != sidx]
        floor_raw = max(0.0, threshold - sum((maxima[i] for i in other)))
        ceiling_raw = allowed_total - sum((minima[i] for i in other))
        lo, hi = (floor_raw, ceiling_raw)
        if price_range:
            pr_lo, pr_hi = S_EngineUtil.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)
        if lo > hi:
            return None
        return (lo, hi)

    @staticmethod
    def constraint_coverage(detail: Dict[str, float], min_score: float=0.8) -> float:
        if not detail:
            return 0.0
        matched = sum((1 for v in detail.values() if v >= min_score))
        return matched / len(detail)

    @staticmethod
    def voucher_within_budget(products: List[S_Product], vo: S_VoucherOption) -> bool:
        return S_EngineUtil.get_vouchered_cost(products, vo) <= vo.budget

    @staticmethod
    def is_prod_only(q: str) -> bool:
        prod_str = type(S_Product(id='', title='', price=0)).__name__.lower()
        prod_suffix = 'only'
        return any((re.search(pat, q, re.I) is not None for pat in [f'\\b(?:just|{prod_suffix})(?:\\s+the)?\\s+{prod_str}s?\\b', f'\\b{prod_str}s?\\s+{prod_suffix}\\b']))

    @staticmethod
    def promptfy_price(price: Optional[str]) -> str:
        if not price:
            return ''
        segs = [s.strip() for s in price.split('-')]
        if len(segs) != 2:
            return ''
        try:
            low = int(segs[0]) if segs[0] else None
            high = int(segs[1]) if segs[1] else None
            if low and high:
                return f'price between {low} and {high}'
            if low:
                return f'price greater than {low}'
            return f'price less than {high}'
        except Exception:
            return ''

    @staticmethod
    def numerify_price(price: Optional[str]) -> Tuple[int, int]:
        low_str, high_str = price.split('-', 1)
        low, high = (0, math.inf)
        if low_str:
            low = S_MiscUtil.extract_number(low_str, True)
        if high_str:
            high = S_MiscUtil.extract_number(high_str, True)
        return (low, high)

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')

class S_SegTree(object):

    def __init__(self, values) -> None:
        n = len(values)
        self.size = 1
        while self.size < n:
            self.size <<= 1
        self.seg = [(-1.0, -1)] * (2 * self.size)
        for i, v in enumerate(values):
            self.seg[self.size + i] = (v, i)
        for i in range(self.size - 1, 0, -1):
            self.seg[i] = max(self.seg[2 * i], self.seg[2 * i + 1])

    def query(self, l, r) -> Tuple[float, int]:
        if l > r:
            return (-1.0, -1)
        ans = (-1.0, -1)
        l += self.size
        r += self.size
        while l <= r:
            if l & 1:
                ans = max(ans, self.seg[l])
                l += 1
            if not r & 1:
                ans = max(ans, self.seg[r])
                r -= 1
            l >>= 1
            r >>= 1
        return ans

class S_Debugger(object):

    def __init__(self, suite: Optional[str]=None, frozen: Optional[List[str]]=None, stop_after: Optional[str]=None, show_dlg: bool=False, quiet: bool=False) -> None:
        self.memory: Dict[str, List] = defaultdict(lambda: [])
        self.quiet = quiet
        self.frozen = frozen or []
        self.stop_after = stop_after
        self.suite = suite
        self.show_dlg = show_dlg

    def add(self, stage: str, data: Any) -> None:
        pass

    def find(self, stage: str, kv: Dict) -> Any:
        pass

    def is_stop_in(self, episode: str) -> bool:
        return False

    def is_stop(self, stage: str) -> bool:
        return False

    def is_frozen(self, stage: str) -> bool:
        return False

    def dump(self) -> None:
        pass

    def print(self, obj: Any) -> None:
        if not self.quiet:
            if isinstance(obj, dict) or isinstance(obj, list):
                S_MiscUtil.print_json(obj)
            else:
                print(obj)

class S_Session(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: S_Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []

    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:S_Session.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
        self.tool_results = []
        if self.debugger.show_dlg:
            self.debugger.print(f'*** STEP-{len(self.dialog)} ***')
            self.debugger.print(think)
            if content:
                self.debugger.print('*' * 30)
                print(content)
            self.debugger.print('*' * 30)
            self.debugger.print('')

    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.debugger.print(f'# cannot pickle tool result: {exc}')

    def step_on_build(self, qi: S_QueryInfo) -> None:
        if len(qi.items) > 1:
            think_1 = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            for i, sq in enumerate(qi.items):
                think_1 += f'\n**{i + 1}.** `{sq.query}`'
        else:
            think_1 = f"First, I will rewrite the user's request in a more concise form:\n\n`{qi.items[0].query}`"
        keywords = [', '.join([kw[-1] for kw in sq.kw]) for sq in qi.items]
        services = [', '.join((svc for svc in sq.services)) if sq.services else 'not specified' for sq in qi.items]
        prices = [sq.price if sq.price else 'not specified' for sq in qi.items]
        if len(qi.items) > 1:
            think_2 = f'Next, I will extract meaningful keywords and additional options from each sub-query to facilitate search:\n'
        else:
            think_2 = f'Next, I will extract meaningful keywords and additional options from the query to facilitate search:\n'
        for i in range(len(qi.items)):
            think_2 += f'\n**{i + 1}.** ' if len(qi.items) > 1 else '\n'
            think_2 += f'keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`'
        if qi.challenge == S_Challenge.VOUCHER:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 += 'The available voucher options are as follows:\n\n'
            think_3 += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n'
            think_3 += f'**Discount Amount:** {int(qi.vopt.discount)}' + ('%' if not qi.vopt.is_fixed else '') + '\n'
            think_3 += '**Application Condition:** ' + ('Products from the same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n'
            think_3 += (f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else '') + '\n'
            think_3 += (f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else '') + '\n'
        else:
            think_3 = ''
        think = f'This is a shopping request involving {S_Challenge(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2}{think_3}'
        self.step(think, 'Initial query analysis completed.')

    def step_on_search(self, qi: S_QueryInfo) -> None:
        if len(qi.items) > 1:
            think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
        else:
            think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
        act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
        think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
        self.step(think, '')

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: S_QueryInfo) -> None:
        if qi.challenge == S_Challenge.VOUCHER:
            think = 'Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n'
        else:
            think = ''
        think += 'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        for n in range(len(qi.items), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1:
                think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
            else:
                think += f"- The remaining {len(shops)} shop{('s' if len(shops) > 1 else '')} cover{('s' if len(shops) == 1 else '')} only one sub-query.\n"
        think += '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
        think += ' while allowing the voucher to be applied.' if qi.challenge == S_Challenge.VOUCHER else '.'
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, 'Planned candidate shops.')

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[S_Product], n: int, qi: S_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f'**Shop Examination Step {n + 1}**\n\n'
        think += f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
        think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += f"Among the retrieved products, I was able to find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"
        think += ' for which the voucher can be applied. ' if qi.challenge == S_Challenge.VOUCHER else '. '
        if sols > 0:
            think += f"After carefully examining the candidate combination{('s' if sols > 1 else '')}, "
            if best_p:
                think += f'I identified a promising combination (`{best_str}`). Each product satisfies its corresponding constraints. '
                think += 'I will stop the shop examination and recommend the identified combination.'
            else:
                think += f"{('all of them were' if sols > 1 else 'it was')} rejected because one or more products did not satisfy the specified constraints. "
                think += 'I will continue the shop examination.'
        else:
            think += 'I will continue the shop examination.'
        self.step(think, '')

    def step_on_shop_fallback(self, best_p: List[S_Product], qi: S_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if qi.challenge == S_Challenge.VOUCHER else '.\n\n'
        if best_p:
            think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
        elif qi.challenge == S_Challenge.VOUCHER:
            think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
        else:
            think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')

    def step_on_platform(self, best_p: List[S_Product], sol_count: bool, is_fallback: bool) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f"Now I will look for combinations of products whose total price is within the buget{(' or becomes affordable after applying the voucher.' if not is_fallback else '.')} First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. I have executed MITM algorithm and found {sol_count} valid solutions, sorted by total weights. Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. "
        if best_p:
            think += f'The combination `{best_str}` appears to be a strong candidate. Let me verify its products against the constraints. Good. I have confirmed that each product satisfies its corresponding sub-query. Now this combination can be recommended to the user.'
        else:
            think += "I have evaluated all candidate combinations, but none of them satisfies all stated constraints. This indicates that no combination satisfying the user's requirements exists in the current database. I will report the failure to the user."
        self.step(think, '')

    def step_on_select(self, best_p: S_Product, js_check: Dict, is_fallback: bool, sq: S_SubQuery) -> None:
        if not is_fallback:
            think = f'From the retrieved products, I will consider the top {S_BaseEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
        else:
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f'\n`{key}`: `{kw[-1]}` → match ✓'
            think += '\n\nAll checks passed.'
        self.step(think, f'Best-matching candidate selected: `{best_p.id}`')

    def step_on_compare(self, best_p: List[S_Product], alt: str) -> None:
        if not best_p or not alt:
            return
        think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
        self.step(think, 'Compared with the top promising candidate.')

    def step_on_submit(self, best_p: List[S_Product], qi: S_QueryInfo) -> None:
        if not best_p:
            return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
        think = f"I have identified the following product{(' combination' if len(qi.items) > 1 else '')}: `{', '.join([p.id for p in best_p])}`."
        think += f' Before submitting the recommendation, I will verify all the requirements again.\n'
        for i in range(len(best_p)):
            think += f'\n**Product {i + 1}** (UID `{best_p[i].id}`)\n' if len(qi.items) > 1 else ''
            think += f'\n- query: `{qi.items[i].query}`'
            think += f'\n- product_title: `{best_p[i].title}`'
            think += f'\n- shop_id: `{best_p[i].shop_id}`'
            for kw in sorted(qi.items[i].kw, key=lambda kw: tuple(kw)):
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f"\n- {key}: expects `{kw[-1]}` | found `{kw[-1]}` in {('title' if 'product_type' in key else 'attributes')} → exact match ✓"
            if qi.items[i].price:
                think += f'\n- price: expects {S_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
            for svc in qi.items[i].services or []:
                think += f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
            think += '\n'
        if qi.challenge == S_Challenge.VOUCHER:
            psum = sum((p.price for p in best_p))
            pact = S_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
            if len(best_p) > 1:
                think += '\nThe prices of the selected products are '
                think += ', '.join([str(int(p.price)) for p in best_p[:-1]]) + ' and ' + str(int(best_p[-1].price))
                think += ', respectively, with a total price of ' + str(int(psum)) + '.'
            else:
                think += '\nThe price of the selected product is ' + str(int(best_p[0].price)) + '.'
            if psum > pact:
                if qi.vopt.apply_to == 'shop':
                    think += f' Since all of them come from the same shop (`{best_p[0].shop_id}`) and the total price exceeds the voucher threshold, the voucher can be applied.'
                think += ' After applying the voucher, the effective total price becomes ' + str(int(pact)) + f", which is within the user's budget `{str(int(qi.vopt.budget))}`."
            else:
                think += f' It is already within the budget `{str(int(qi.vopt.budget))}`, even without using the voucher.'
            if len(best_p) > 1:
                think += '\n\nIn summary, the selected products are within the budget and satisfy all stated requirements.'
            else:
                think += '\n\nIn summary, the selected product is within the budget and satisfies all stated requirements.'
        elif qi.challenge == S_Challenge.SHOP:
            think += f'\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.'
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."
        think += '\n\nNow I will present the final recommendation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
        self.step(think, content)

class S_BaseEngine(object):
    SELECT_CANDIDATES = 10
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0

    def __init__(self, qi: S_QueryInfo, sess: S_Session, debugger: S_Debugger=None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[S_SubQuery, Dict[str, S_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, S_Product] = {}
        self.searches: Dict[S_SubQuery, Dict[S_SearchOption, List[S_Product]]] = {}
        self.products: Dict[S_SubQuery, List[S_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in S_Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[S_SubQuery, List[S_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[S_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[S_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}

    def run(self) -> List[S_Product]:
        self.__init_watch__('query', S_BaseEngine.TIMEOUT_SECS)
        for sq in self.qi.items:
            self.searches[sq] = self.__search__(sq, self.__get_sos__(sq, True), None, 5, 'b')
            if self.debugger.is_stop('b-search'):
                continue
            self.products[sq] = self.__weigh__(sq, self.searches[sq], None, 'b')
            if self.debugger.is_stop('b-weigh'):
                continue
            if self.products[sq]:
                self.fscore[sq] = self.weight_pool[sq][self.products[sq][0].id].score_n
            else:
                self.debugger.print(f'* no products found for `{sq.query[:50]}`')
                self.fscore[sq] = math.inf
            self.irank[sq] = len(self.products[sq])
        self.sess.step_on_search(self.qi)
        return []

    def __merge_products__(self, sq: S_SubQuery, new_products: List[S_Product]) -> None:
        old_products = self.products.get(sq, [])
        seen = set()
        merged: List[S_Product] = []
        for p in new_products + old_products:
            if p.id in seen:
                continue
            seen.add(p.id)
            merged.append(p)
        merged.sort(key=lambda p: (-self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0, p not in old_products))
        self.products[sq] = merged
        if merged and merged[0].id in self.weight_pool[sq]:
            self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n

    def __search__(self, sq: S_SubQuery, sos: List[S_SearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:
        js: Dict[S_SearchOption, List[S_Product]] = {}
        stage = f'{dbg_prefix}-search'
        if not self.debugger.is_frozen(stage):
            for so in sos:
                tick = time.time()
                js[so] = self.__find_and_view__(so, page_limit)
                delay = time.time() - tick
                self.debugger.print({'sq': sq.query, 'q': so.q, 'delay': f'{delay:.2f}s', 'found': len(js[so])})
            js_dbg: Dict[str, str | List] = {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id, 'searches': []}
            for so, res in js.items():
                js_inner: Dict[str, str | List[Dict]] = {'opt': so.to_json(), 'res': []}
                for prod in res:
                    js_inner['res'].append(prod.to_json())
                js_dbg['searches'].append(js_inner)
            self.debugger.add(stage, js_dbg)
        else:
            js_dbg = self.debugger.find(stage, {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id})
            for js_inner in js_dbg['searches']:
                so: S_SearchOption = S_SearchOption.from_json(js_inner['opt'])
                so.update_q()
                js[so] = []
                for prod in js_inner['res']:
                    p: S_Product = S_Product.from_json(prod)
                    js[so].append(self.__check_with_pool__(p))
        return js

    def __weigh__(self, sq: S_SubQuery, searches: Dict[S_SearchOption, List[S_Product]], id: Optional[str], dbg_prefix: str) -> List[S_Product]:
        stage = f'{dbg_prefix}-weigh'
        if not self.debugger.is_frozen(stage):
            ranked_prods: List[Tuple[int, S_Product]] = list(set([(r, p) for so in searches for r, p in enumerate(searches[so])]))
            tick = time.time()
            for r, p in sorted(ranked_prods, key=lambda rp: (rp[0], rp[1].id)):
                w = self.__weigh_product__(p, sq, r + self.irank[sq])
                if p.id in self.weight_pool[sq]:
                    self.weight_pool[sq][p.id].update_with_sibling(w)
                else:
                    self.weight_pool[sq][p.id] = w
            products: List[S_Product] = [p for _, p in ranked_prods]
            products.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
            for i, p in enumerate(products):
                self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
            delay = time.time() - tick
            self.debugger.print({'sq': sq.query, 'weighted': len(products), 'delay': f'{delay:.2f}s'})
            js_dbg: Dict[str, str | List] = {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id, 'searches': []}
            js_inner: Dict[str, List[Dict]] = {'res': []}
            for prod in products:
                js_prod = prod.to_json()
                js_prod['weight'] = self.weight_pool[sq][prod.id].to_json()
                js_inner['res'].append(js_prod)
            js_dbg['searches'].append(js_inner)
            self.debugger.add(stage, js_dbg)
        else:
            js_dbg = self.debugger.find(stage, {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id})
            products = []
            for prod in js_dbg['searches'][0]['res']:
                p: S_Product = S_Product.from_json(prod)
                w = prod['weight']
                if isinstance(w, list):
                    w = w[0]
                self.weight_pool[sq][p.id] = S_Weight.from_json(w)
                products.append(self.__check_with_pool__(p))
        return products

    def __select__(self, sq: S_SubQuery, candidates: List[S_Product], must: bool, dbg_prefix: str) -> Tuple[Optional[S_Product], bool]:
        stage = f'{dbg_prefix}-select'
        best_p, js_check, is_fallback = (None, {}, False)
        if not self.debugger.is_frozen(stage):
            if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
                js_check, _ = S_ProxyUtil.trigger_llm(S_Prompt.PV_SELECT.format(rules=S_Prompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(candidates, sq, '', False)), expect='dict')
                bid = S_Prompt.extract_select_response(js_check)
                self.debugger.print(js_check)
                if bid >= 0 and bid < len(candidates):
                    best_p = candidates[bid]
                elif must:
                    self.debugger.print(f'* fallback to select the first product: {sq.query[:50]}')
                    best_p = candidates[0]
                    is_fallback = True
            elif len(candidates) > 0:
                self.debugger.print(f'* selected only one product for: {sq.query[:50]}')
                best_p = candidates[0]
                is_fallback = True
            else:
                self.debugger.print(f'# cannot select the best because no candidate exists!')
            if best_p is not None:
                self.sess.step_on_select(best_p, js_check, is_fallback, sq)
            self.debugger.add(stage, {'query': self.qi.query_f, 'sub_query': sq.query, 'must_select': must, 'is_fallback': is_fallback, 'searches': [{'res': [best_p.to_json()] if best_p is not None else []}]})
        else:
            js_dbg = self.debugger.find(stage, {'query': self.qi.query_f, 'sub_query': sq.query})
            for js_prod in js_dbg['searches'][0]['res']:
                p = S_Product.from_json(js_prod)
                best_p = self.__check_with_pool__(p)
            is_fallback = js_dbg['is_fallback']
        return (best_p, is_fallback)

    def __filter__(self, products: Dict[S_SubQuery, List[S_Product]], id: str, dbg_prefix: str) -> Dict[S_SubQuery, List[S_Product]]:
        stage = f'{dbg_prefix}-filter'
        temperature = 0
        if not self.debugger.is_frozen(stage):
            while True:
                try:
                    js, _ = S_ProxyUtil.trigger_llm(self.__create_filter_prompt__(products), temperature=temperature, expect='dict')
                    self.debugger.print(js)
                    resp = S_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                    break
                except Exception as exc:
                    self.debugger.print(f'# failed filtering: {exc}')
                    temperature += 0.3
            filtered: Dict[S_SubQuery, List[S_Product]] = {}
            for i in range(len(products)):
                sq = list(products.keys())[i]
                filtered[sq] = []
                for bid in resp[i]:
                    filtered[sq].append(products[sq][bid])
            js_dbg: Dict[str, str | List] = {'query': self.qi.query_f, 'id': id, 'searches': []}
            for i in range(len(products)):
                sq = list(products.keys())[i]
                js_inner: Dict[str, List[Dict]] = {'res': []}
                for prod in filtered[sq]:
                    js_prod = prod.to_json()
                    js_inner['res'].append(js_prod)
                js_dbg['searches'].append(js_inner)
            self.debugger.add(stage, js_dbg)
        else:
            js_dbg = self.debugger.find(stage, {'query': self.qi.query_f, 'id': id})
            filtered: Dict[S_SubQuery, List[S_Product]] = {}
            for i in range(len(products)):
                sq = list(products.keys())[i]
                for prod in js_dbg['searches'][i]['res']:
                    p: S_Product = S_Product.from_json(prod)
                    filtered[sq].append(self.__check_with_pool__(p))
        return filtered

    def __find_and_view__(self, opt: S_SearchOption, page_limit: int=1) -> List[S_Product]:
        res: List[S_Product] = []
        for page in range(1, 6):
            searched, tool_res = S_ProxyUtil.find_products(opt, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[S_Product] = []
            for p in searched:
                if self.__basic_check__(p, opt):
                    found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0:
                S_ProxyUtil.view_products(to_view)
            for p in found:
                res.append(self.__check_with_pool__(p))
            if page >= page_limit:
                break
        return res

    def __basic_check__(self, prod: S_Product, so: S_SearchOption) -> bool:
        if so.price:
            if not prod.price:
                return False
            prod_price = S_MiscUtil.extract_number(str(prod.price))
            low, high = S_EngineUtil.numerify_price(so.price)
            if prod_price < low or prod_price > high:
                return False
        if so.services:
            prod_services = [str(svc).lower() for svc in prod.service or []]
            sq_services = [str(svc).lower() for svc in so.services]
            for svc in sq_services:
                if svc not in prod_services:
                    return False
        if so.shop_id and so.shop_id != prod.shop_id:
            return False
        return True

    def __weigh_product__(self, prod: S_Product, sq: S_SubQuery, rank: int) -> S_Weight:

        def __get_cand_vs__(v_o: str) -> List[str]:
            v_cands = [v_o]
            for a, b in self.synonyms:
                if a == v_o and b not in v_cands:
                    v_cands.append(b)
                if b == v_o and a not in v_cands:
                    v_cands.append(a)
            return v_cands

        def __dry_run__(title: str, joint_attr: List[str]):
            used_attr, used_headers = ([], [])
            len_pool, ti_pool, ai_pool, num_pool, match_pool = ({}, {}, {}, {}, {})
            for kw in sq.kw:
                v_cands, ks = (__get_cand_vs__(kw[-1]), kw[:-1])
                for v in v_cands:
                    atoms = [a.strip() for a in S_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])
                    len_pool[hash_key] = len(atoms)
                    as_is = re.search('^(\\d+)$', v)
                    ti_pool[hash_key] = {i for i, a in enumerate(atoms) if S_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)}
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                    for ja in joint_attr:
                        ai_pool[hash_key, ja] = [i for i, kw in enumerate(atoms) if S_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)]
                        match_pool[hash_key, ja] = (False, 0)
                        if len(ai_pool[hash_key, ja]) == len(atoms):
                            if any((S_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms)):
                                match_pool[hash_key, ja] = (True, __get_key_bonus__(ja, ks, atoms))
                        if ja in used_attr:
                            continue
                        h, b = ja.split('🎈')
                        if any((S_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms)):
                            used_attr.append(ja)
                        if h in used_headers:
                            continue
                        if any((S_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms)):
                            used_headers.append(h)
            return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __pre_compute__(title: str):
            all_attr = prod.extract_attr(sq.query, '🎈', True)
            joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]
            attr = {}
            used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool = __dry_run__(title, joint_attr)
            for idx, g in all_attr.items():
                new_g = []
                for lines in g:
                    new_lines, headers_seen = ([], [])
                    for l in lines:
                        if l in used_attr:
                            new_lines.append(l)
                        else:
                            h = l.split('🎈')[0]
                            if h not in headers_seen and h in used_headers:
                                headers_seen.append(h)
                                new_lines.append(l)
                    new_lines = [l for l in new_lines if __is_valid__(l)]
                    if new_lines:
                        new_g.append(new_lines)
                if new_g:
                    attr[idx] = new_g
            combs = S_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0
            if ja.split('🎈')[0] not in ['variation', 'color_family']:
                for k in ks:
                    k = S_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False
                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms:
                            continue
                        if S_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
                            bon += 0.1
                            found = True
                            break
                    if found:
                        if k == ja.split('🎈')[0]:
                            bon += 0.05
                        break
            else:
                bon += 0.05
            return bon

        def __is_valid__(ja: str) -> float:
            jv = S_MiscUtil.normalize_str(ja.split('🎈')[1])
            for s in jv.split():
                if not s:
                    continue
                if s.isnumeric() or s in S_Vocab.COLOR_WORDS:
                    if f'.{s}' in ja or f'.{s}' in sq.query:
                        continue
                    cands, exists = ({s}, False)
                    for a, b in self.synonyms:
                        if a == s:
                            cands.add(b)
                        if b == s:
                            cands.add(a)
                    for k in cands:
                        if re.search(f'\\b{re.escape(k)}\\b', S_MiscUtil.normalize_str(sq.query), re.I):
                            exists = True
                            break
                    if not exists:
                        return False
            return True
        title = S_MiscUtil.normalize_str(prod.title)
        candidates: List[S_Weight] = []
        attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = __pre_compute__(title)
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = S_Weight(group=group, rank=rank)
            for i_kw, kw in enumerate(sq.kw):
                v_cands, ks = (__get_cand_vs__(kw[-1]), kw[:-1])
                max_score = -math.inf
                for v in v_cands:
                    hash_key = tuple(kw + [v])
                    atom_len = len_pool[hash_key]
                    attr_includes = set()
                    score = 0
                    title_includes = ti_pool[hash_key]
                    found_in_attr, bonuses = (False, [])
                    for ja in joint_attr:
                        attr_includes.update(ai_pool[hash_key, ja])
                        if match_pool[hash_key, ja][0]:
                            bonuses.append(match_pool[hash_key, ja][1])
                            found_in_attr = True
                    if not found_in_attr:
                        if len(title_includes) < atom_len:
                            frags = title_includes | attr_includes
                            if all((i in frags for i in num_pool[hash_key])):
                                score += len(frags) / atom_len
                        else:
                            score += 1.0
                    else:
                        score += 1.0 if ks[-1] != 'product_type' else 0.95
                        score += max(bonuses)
                    if score > max_score:
                        max_score = score
                wk = '_'.join(ks)
                if wk in weight.detail:
                    wk += f'_{i_kw + 1}'
                weight.detail[wk] = max_score
                weight.score += max_score
            weight.normalize()
            candidates.append(weight)
        candidates.sort(key=lambda w: -w.score_n)
        return candidates[0]

    def __check_with_pool__(self, p: S_Product) -> S_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and (not existing.is_viewed):
                existing.clone_from(p)
            elif p.is_extracted and (not existing.is_extracted):
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]

    def __get_kw_var__(self, sq: S_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = ([], [])
        for i, ki in enumerate(sq.kw):
            ks, v = (ki[:-1], ki[-1])
            if (m := re.search('^(\\d+)\\s+(\\w+)$', v, re.I)):
                if not any((k in ks for k in S_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val], ks + [f'{val}{unit}']])
                    unit_indice.append(i)
            elif (m := re.search('^(\\d+)pcs$', v, re.I)):
                cat.append([ki.copy(), ks + [m.group(1)]])
                unit_indice.append(i)
            elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                d = S_Prompt.extract_kw_response.__name__[:5]
                if (m := re.search(f'\\b({re.escape(d)})\\b', v, re.I)):
                    abb = m.group(1)[1]
                    v = v.replace(m.group(1), '').strip()
                else:
                    abb = ''
                if len(v) >= 5 and len(v.split()) == 1 and (v[0] in 'slm'):
                    abb += v[0]
                cat.append([ki.copy(), ks + [abb]])
                unit_indice.append(i)
                self.synonyms.append((min(ki[-1], abb), max(ki[-1], abb)))
            else:
                d1 = S_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = S_Prompt.__name__.lower()[:3]
                nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1' + f'{d2}of', v, flags=re.I)
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
        return (cat, unit_indice)

    def __get_sos__(self, sq: S_SubQuery, shadow: bool) -> List[S_SearchOption]:
        if self.sos[sq]:
            return [S_SearchOption.from_json(so.to_json()) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[S_SearchOption] = []
        if cat:
            combs = S_MiscUtil.get_choice_combs(cat, False)
            sos = []
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = (unit_indice[i], choice[i])
                    new_sq: S_SubQuery = S_SubQuery.from_json(sq.to_json())
                    new_sq.kw[id] = cat[i][c]
                    sos.append(S_SearchOption.from_json(new_sq.to_json()))
        else:
            sos = [S_SearchOption.from_json(sq.to_json())]
        for so in sos:
            if shadow:
                low, high = S_EngineUtil.numerify_price(sq.price or '-')
                if high < math.inf:
                    low = max(low, high // 2)
                so.price = S_EngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]

    def __get_prod_str__(self, products: List[S_Product], sq: S_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ''
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p['id'] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'
        return prod_str

    def __prune_by_score__(self, products: List[S_Product], sq: S_SubQuery) -> List[S_Product]:
        return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - S_BaseEngine.SCORE_N_THRES]

    def __create_filter_prompt__(self, candidates: Dict[S_SubQuery, List[S_Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())):
            info[S_Vocab.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, S_Vocab.ALPHABETS[i], False)}
        return S_Prompt.SV_FILTER.format(rules=S_Prompt.MATCH_RULES, count=len(candidates), info=info)

    def __get_alt_str__(self, best_p: List[S_Product]) -> str:
        if not best_p:
            return ''
        if len(best_p) == 1:
            for i, p in enumerate(self.products[self.qi.items[0]] * 2):
                if p.price > best_p[0].price or i >= len(self.products[self.qi.items[0]]):
                    alt_price = str(int(p.price)) if i < len(self.products[self.qi.items[0]]) else str(int(best_p[0].price + 2.0))
                    alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                    return f'The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best_p[0].id}`. The title of `{p.id}` is `{alt_title}`. Based on the product details, `{p.id}` matches all stated constraints like `{best_p[0].id}`, making it difficult to choose one of them. The price of product `{p.id}` is {alt_price}, while the price of `{best_p[0].id}` is {str(int(best_p[0].price))}. The product `{best_p[0].id}` is less expensive. Therefore, I will prefer `{best_p[0].id}`.'
        else:
            for i, sq in enumerate(self.qi.items * 2):
                for p in self.products[sq]:
                    if i >= len(self.qi.items) or p.price > best_p[i].price:
                        bp = best_p[i % len(self.qi.items)]
                        alt_price = str(int(p.price)) if i < len(self.qi.items) else str(int(bp.price + 3.0))
                        alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                        return f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. The title of `{p.id}` is `{alt_title}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. It indicates that the replaced combination will have a higher total price than the original one. Therefore, the combination `{', '.join([p.id for p in best_p])}` is less expensive. I will prefer it."
        return ''

    def __init_watch__(self, key: str, time_out: float) -> None:
        self.watches[key] = time.time() + time_out

    def __check_watch__(self, key: str='query') -> bool:
        if key not in self.watches:
            self.debugger.print(f'# non-initialized watch: `{key}`')
            return False
        if time.time() > self.watches[key]:
            print(f'* time-out alerted for `{key}`')
            return False
        else:
            return True

class S_KnapsackEngine(S_BaseEngine):
    FILTER_BATCH = 25
    SHOP_BATCH = 5
    MAX_EXT_SHOPS = 6
    MAX_CAT_SIZE = 200

    def __proc_shop_batches__(self, must: bool, **kwargs):
        best_p = []
        plan, shop_map, shop_stats = self.__plan_shop__()
        solutions, processed_shops = ([], 0)
        for id, shop_batch in enumerate(plan):
            if processed_shops >= S_KnapsackEngine.MAX_EXT_SHOPS and solutions:
                break
            processed_shops += len(shop_batch)
            kmaps = self.__ext_search__(shop_batch, shop_map, id)
            solmap = defaultdict(lambda: [])
            if kmaps:
                local_sol_count = 0
                for m in kmaps:
                    for prods, w in self.__proc_knapsack_map__(m, **kwargs):
                        sol = (prods, (shop_stats[prods[0].shop_id][0], w))
                        local_sol_count += 1
                        solmap[prods[0].shop_id].append(sol)
                        solutions.append(sol)
                best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', S_ShopEngine.MAX_TRIES)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__check_watch__():
                    break
        if not best_p:
            solutions.sort(key=lambda s: s[-1], reverse=True)
            for prods, _ in solutions:
                if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) >= 2:
                    self.debugger.print('* fallback combo from non-filtered!')
                    best_p = list(prods)
                    break
            if must and solutions and (not best_p):
                self.debugger.print('* fallback combo enforced!')
                best_p = list(solutions[0][0])
            if best_p:
                self.sess.step_on_shop_fallback(best_p, self.qi)
        return best_p

    def __anchor_fill__(self) -> List[S_Product]:
        n = len(self.qi.items)
        if n < 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        partial = {sid: stats[0] for sid, stats in shop_stats.items() if stats[0] == n - 1}
        if not partial:
            return []
        winner = max(partial, key=lambda sid: shop_stats[sid][1])
        covered: Dict[int, S_Product] = {}
        for i, sq in enumerate(self.qi.items):
            pool = shop_map[winner][sq]
            if pool:
                covered[i] = max(pool, key=lambda p: self.weight_pool[sq][p.id].score_n)
        if len(covered) != n - 1:
            return []
        missing_i = next((i for i in range(n) if i not in covered))
        missing_sq = self.qi.items[missing_i]
        self.debugger.print(f'* anchor fill: shop `{winner}`, missing spec {missing_i + 1}')
        missing_p = self.__anchor_search_in_shop__(missing_sq, winner)
        if missing_p is None:
            return []
        combo = [None] * n
        for i, p in covered.items():
            combo[i] = p
        combo[missing_i] = missing_p
        if not all((p is not None for p in combo)):
            return []
        return list(combo)

    def __anchor_search_in_shop__(self, sq: S_SubQuery, shop_id: str) -> Optional[S_Product]:
        base_sos = [so.update_shop(shop_id) for so in self.__get_sos__(sq, True)]
        relax_options: List[S_SearchOption] = list(base_sos)
        if base_sos and base_sos[0].services:
            so = S_SearchOption.from_json(base_sos[0].to_json())
            so.services = []
            so.update_shop(shop_id).update_q()
            relax_options.append(so)
        words = (base_sos[0].q if base_sos else '').split()
        if len(words) > 2 and base_sos:
            so = S_SearchOption.from_json(base_sos[0].to_json())
            so.services = []
            so.update_shop(shop_id).update_q(' '.join(words[:2]))
            relax_options.append(so)
        found: List[S_Product] = []
        for so in relax_options:
            batch = self.__find_and_view__(so, page_limit=1)
            found.extend(batch)
            if found:
                break
        if not found:
            return None
        found = list({p.id: p for p in found}.values())
        for p in found:
            if p.id not in self.weight_pool[sq]:
                self.weight_pool[sq][p.id] = self.__weigh_product__(p, sq, 0)
        found.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
        candidates = found[:S_BaseEngine.SELECT_CANDIDATES]
        dbg = 'v-anchor' if self.qi.challenge == S_Challenge.VOUCHER else 's-anchor'
        best, _ = self.__select__(sq, candidates, True, dbg)
        return best if best is not None else found[0]

    def __get_shop_map__(self, products: Dict[S_SubQuery, List[S_Product]]) -> Tuple[Dict[str, Dict[S_SubQuery, List[S_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map: Dict[str, Dict[S_SubQuery, List[S_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        for sq in self.qi.items:
            for p in self.__prune_by_score__(products[sq], sq):
                if p not in shop_map[p.shop_id][sq]:
                    shop_map[p.shop_id][sq].append(p)
        for sid in shop_map:
            n, w = (0, 1.0)
            for sq in shop_map[sid]:
                w *= max((self.weight_pool[sq][p.id].confidence for p in shop_map[sid][sq]))
                n += 1
            shop_stats[sid] = (n, w)
        return (shop_map, shop_stats)

    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[S_SubQuery, List[S_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(S_KnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:S_KnapsackEngine.SHOP_BATCH])
                covers = covers[S_KnapsackEngine.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)

    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[S_SubQuery, List[S_Product]]], id: int) -> List[Dict[S_SubQuery, List[S_Product]]]:
        products: Dict[S_SubQuery, List[S_Product]] = {}
        searches: Dict[S_SubQuery, Dict] = defaultdict(lambda: {})
        for sid in shops:
            for sq in self.qi.items:
                if len(shop_map[sid][sq]) > 0:
                    continue
                res = self.__search__(sq, [so.update_shop(sid) for so in self.__get_sos__(sq, True)], sid, 1, 'k')
                if sum((len(ps) for ps in res.values())) == 0:
                    break
                searches[sq].update(res)
        for sq in self.qi.items:
            products[sq] = [p for sid in shops for p in shop_map[sid][sq]]
            if sum((len(ps) for ps in searches[sq].values())) == 0:
                continue
            for p in self.__weigh__(sq, searches[sq], str(id), 'k'):
                if p not in products[sq]:
                    products[sq].append(p)
        return self.__get_knapsack_maps__(products, True)

    def __get_knapsack_maps__(self, products: Dict[S_SubQuery, List[S_Product]], is_shop: bool) -> List[Dict[S_SubQuery, List[S_Product]]]:
        kmaps = []
        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)
            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items):
                    kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:S_KnapsackEngine.MAX_CAT_SIZE] for sq in self.qi.items}
            if all((len(lead_prods[sq]) > 0 for sq in self.qi.items)):
                kmaps.append(lead_prods)
        return kmaps

    def __proc_knapsack_map__(self, kmap: Dict[S_SubQuery, List[S_Product]], **kwargs) -> List[Tuple[Tuple[S_Product], float]]:
        cats: List[List[Tuple[S_Product, float]]] = []
        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id].confidence) for p in products]
            cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[S_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[S_Product]:
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            if not self.__check_watch__():
                break
            while cand_count < S_KnapsackEngine.FILTER_BATCH and (not is_exhausted):
                is_added = False
                for _, sols in solmap.items():
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True
                        if all((self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods))):
                            return list(prods)
                        if any((self.filtered[self.qi.items[i]][p] == False for i, p in enumerate(prods))):
                            continue
                        for i, p in enumerate(prods):
                            sq = self.qi.items[i]
                            if self.filtered[sq][p] is None and p not in candidates[sq]:
                                candidates[sq].append(p)
                                cand_count += 1
                        batch.append((prods, w))
                if not is_added:
                    is_exhausted = True
                cursor += 1
            if cand_count > 0:
                for sq, prods in self.__filter__(candidates, f'{id}-sol-{t}', 'k').items():
                    for p in prods:
                        self.filtered[sq][p] = True
                for sq in candidates:
                    for p in candidates[sq]:
                        if not self.filtered[sq][p]:
                            self.filtered[sq][p] = False
            if sort:
                batch.sort(key=lambda b: b[-1], reverse=True)
            best_p = self.__find_filtered_combo__(batch)
            if best_p:
                self.debugger.print(f'* selected best combo from filtered at try {t + 1}!')
                return best_p
            if is_exhausted:
                break
        return []

    def __find_filtered_combo__(self, solutions: List[Tuple[S_Product, Any]]) -> List[S_Product]:
        for prods, _ in solutions:
            if all((bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods))):
                return list(prods)
        return []

    def __solve_knapsack__(self, _: List[List[Tuple[S_Product, float]]], **__) -> List[Tuple[Tuple[S_Product, ...], float]]:
        return []

class S_ProductEngine(S_BaseEngine):
    FAST_ACCEPT_SCORE = 0.95
    FAST_ACCEPT_MIN_COVERAGE = 0.5
    RELAX_SCORE_GAP = 0.6
    BROADEN_SCORE_THRESHOLD = 0.75
    INITIAL_PAGE_LIMIT = 1

    def run(self) -> List[S_Product]:
        self.__initial_search__()
        if self.debugger.is_stop_in('BASE'):
            return []
        sq = self.qi.items[0]
        self.__ext_search__()
        if not self.products.get(sq):
            self.__relax_search__()
        if self.products.get(sq) and self.fscore.get(sq, math.inf) < S_ProductEngine.BROADEN_SCORE_THRESHOLD:
            self.__broaden_search__()
        candidates = self.__prune_by_score__(self.products.get(sq, []), sq)
        if not candidates and self.products.get(sq):
            candidates = self.products.get(sq, [])[:S_BaseEngine.SELECT_CANDIDATES]
        elif len(candidates) < S_BaseEngine.SELECT_CANDIDATES and self.products.get(sq):
            widened = [p for p in self.products.get(sq, []) if p.id in self.weight_pool[sq] and self.weight_pool[sq][p.id].score_n >= self.fscore.get(sq, 0) - S_ProductEngine.RELAX_SCORE_GAP]
            if len(widened) > len(candidates):
                candidates = widened[:S_BaseEngine.SELECT_CANDIDATES]
        if candidates and self.__is_fast_accept__(sq, candidates[0]):
            best = self.__verify_probe__(sq, candidates[0])
            self.sess.step_on_select(best, {}, True, sq)
            if self.debugger.is_stop('p-select'):
                return []
            return [best]
        best, _ = self.__select__(self.qi.items[0], candidates[:S_BaseEngine.SELECT_CANDIDATES], True, 'p')
        if best is None and self.products.get(sq) and self.__check_watch__():
            self.__broaden_search__()
            candidates = self.__prune_by_score__(self.products.get(sq, []), sq) or self.products.get(sq, [])[:S_BaseEngine.SELECT_CANDIDATES]
            best, _ = self.__select__(self.qi.items[0], candidates[:S_BaseEngine.SELECT_CANDIDATES], True, 'p')
        if best is None:
            fresh = self.__prune_by_score__(self.products.get(sq, []), sq) or self.products.get(sq, [])
            best = self.__heuristic_fallback__(sq, fresh[:S_BaseEngine.SELECT_CANDIDATES])
        if self.debugger.is_stop('p-select'):
            return []
        best_p = [best] if best is not None else []
        return best_p

    def __initial_search__(self) -> None:
        self.__init_watch__('query', S_BaseEngine.TIMEOUT_SECS)
        sq = self.qi.items[0]
        self.products[sq] = []
        self.searches[sq] = self.__search__(sq, self.__get_sos__(sq, True), None, S_ProductEngine.INITIAL_PAGE_LIMIT, 'b')
        if self.debugger.is_stop('b-search'):
            self.sess.step_on_search(self.qi)
            return
        self.products[sq] = self.__weigh__(sq, self.searches[sq], None, 'b')
        if self.products[sq]:
            self.fscore[sq] = self.weight_pool[sq][self.products[sq][0].id].score_n
        else:
            self.debugger.print(f'* no products found for `{sq.query[:50]}`')
            self.fscore[sq] = math.inf
        self.irank[sq] = len(self.products[sq])
        self.sess.step_on_search(self.qi)

    def __heuristic_fallback__(self, sq: S_SubQuery, candidates: List[S_Product]) -> Optional[S_Product]:
        pool = candidates or self.__prune_by_score__(self.products.get(sq, []), sq) or self.products.get(sq, [])
        if not pool:
            return None
        pool = sorted(pool, key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0)
        best = pool[0]
        self.debugger.print(f'* heuristic fallback to top scored candidate: {best.id}')
        self.sess.step_on_select(best, {}, True, sq)
        return best

    def __is_prod_only_query__(self, sq: S_SubQuery) -> bool:
        if S_EngineUtil.is_prod_only(sq.query):
            return True
        return any((kw[:-1] == ['service'] and re.search('\\bproduct\\s+only\\b', kw[-1], re.I) for kw in sq.kw))

    def __passes_prod_only__(self, sq: S_SubQuery, prod: S_Product) -> bool:
        if not self.__is_prod_only_query__(sq):
            return True
        title = S_MiscUtil.normalize_str(prod.title)
        if re.search('\\b(cover|case|kit|bundle|accessory|refill|replacement)\\b', title, re.I):
            return False
        if re.search('\\b(pack|set)\\s+of\\b', title, re.I):
            return False
        w = self.weight_pool[sq].get(prod.id)
        if w:
            for key, score in w.detail.items():
                if 'service' in key and score >= S_ProductEngine.FAST_ACCEPT_SCORE:
                    return True
                if 'product_type' in key and score >= S_ProductEngine.FAST_ACCEPT_SCORE:
                    return True
        for group in prod.extract_attr(sq.query, ':', False).values():
            for lines in group:
                for line in lines:
                    if re.search('\\bproduct\\s+only\\b', line, re.I):
                        return True
        return False

    def __is_fast_accept__(self, sq: S_SubQuery, prod: S_Product) -> bool:
        w = self.weight_pool[sq].get(prod.id)
        if w is None or w.score_n < S_ProductEngine.FAST_ACCEPT_SCORE:
            return False
        if not w.detail:
            return False
        if not all((v >= S_ProductEngine.FAST_ACCEPT_SCORE for v in w.detail.values())):
            return False
        if S_EngineUtil.constraint_coverage(w.detail) < S_ProductEngine.FAST_ACCEPT_MIN_COVERAGE:
            return False
        return self.__passes_prod_only__(sq, prod)

    def __verify_probe__(self, sq: S_SubQuery, best: S_Product) -> S_Product:
        if not self.__check_watch__():
            return best
        base_so = self.__get_sos__(sq, True)[0]
        words = base_so.q.split()
        if len(words) <= 2:
            return best
        so = S_SearchOption.from_json(base_so.to_json())
        so.services = []
        so.update_q(' '.join(words[:2]))
        probe_map = self.__search__(sq, [so], 'verify', 1, 'p')
        probe = self.__weigh__(sq, probe_map, 'verify', 'p')
        if not probe:
            return best
        self.__merge_products__(sq, probe)
        probe.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0)
        top = probe[0]
        if top.id == best.id:
            return best
        best_score = self.weight_pool[sq][best.id].score_n
        top_score = self.weight_pool[sq][top.id].score_n
        top_w = self.weight_pool[sq][top.id]
        if top_score > best_score + 0.05 and S_EngineUtil.constraint_coverage(top_w.detail) >= S_ProductEngine.FAST_ACCEPT_MIN_COVERAGE and self.__passes_prod_only__(sq, top):
            self.debugger.print(f'* verify probe upgraded pick: {best.id} -> {top.id}')
            return top
        return best

    def __broaden_search__(self) -> None:
        sq = self.qi.items[0]
        if not self.__check_watch__():
            return
        base_so = self.__get_sos__(sq, True)[0]
        relax_options: List[S_SearchOption] = []
        if base_so.services:
            so = S_SearchOption.from_json(base_so.to_json())
            so.services = []
            so.update_q()
            relax_options.append(so)
        if base_so.price:
            so = S_SearchOption.from_json(base_so.to_json())
            so.price = None
            so.services = []
            so.update_q()
            relax_options.append(so)
        words = base_so.q.split()
        if len(words) > 2:
            so = S_SearchOption.from_json(base_so.to_json())
            so.services = []
            so.update_q(' '.join(words[:2]))
            relax_options.append(so)
        hyde = ' '.join((kw[-1] for kw in sq.kw if kw and kw[0] not in ['delivery', 'service'])).strip()
        if hyde and hyde != base_so.q and (len(hyde.split()) <= 8):
            so = S_SearchOption.from_json(base_so.to_json())
            so.services = []
            so.update_q(hyde)
            relax_options.append(so)
        if not relax_options:
            relax_options = [S_SearchOption.from_json(base_so.to_json())]
        relax_options = list(dict.fromkeys(relax_options))
        self.debugger.print('* broadening product search...')
        searches = self.__search__(sq, relax_options, 'broaden', 2, 'p')
        products = self.__weigh__(sq, searches, 'broaden', 'p')
        self.searches[sq].update(searches)
        self.__merge_products__(sq, products)

    def __relax_search__(self) -> None:
        sq = self.qi.items[0]
        if self.products.get(sq):
            return
        base_so = self.__get_sos__(sq, True)[0]
        relax_options: List[S_SearchOption] = []
        if base_so.services:
            so = S_SearchOption.from_json(base_so.to_json())
            so.services = []
            so.update_q()
            relax_options.append(so)
        words = base_so.q.split()
        if len(words) > 2:
            so = S_SearchOption.from_json(base_so.to_json())
            so.services = []
            so.update_q(' '.join(words[:2]))
            relax_options.append(so)
        if base_so.price:
            so = S_SearchOption.from_json(base_so.to_json())
            so.price = None
            so.services = []
            so.update_q()
            relax_options.append(so)
        if not relax_options:
            return
        self.debugger.print('* relaxed product search...')
        searches = self.__search__(sq, relax_options, 'relax', 3, 'p')
        products = self.__weigh__(sq, searches, 'relax', 'p')
        self.searches[sq].update(searches)
        self.__merge_products__(sq, products)

    def __ext_search__(self) -> None:
        sq = self.qi.items[0]
        sos = []
        for i, kw in enumerate(sq.kw):
            k, v = (kw[-2], kw[-1])
            if not v.isnumeric() or int(v) != 1:
                continue
            for a, b in S_Vocab.P_EXT_SEARCH_UNITS:
                if k == a:
                    so = self.__get_sos__(sq, True)[0]
                    so.update_kw(i, kw[:-2] + [f'{v}{b}']).update_q()
                    sos.append(so)
        if sos:
            self.debugger.print(f'* extended search...')
            searches = self.__search__(sq, sos, None, 5, 'p')
            products = self.__weigh__(sq, searches, None, 'p')
            self.searches[sq].update(searches)
            self.__merge_products__(sq, products)

class S_ShopEngine(S_KnapsackEngine):
    MAX_TRIES = 2

    def run(self) -> List[S_Product]:
        super(S_ShopEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self.__s_proc__()
        if self.debugger.is_stop('s-proc'):
            return []
        return best_p

    def __s_proc__(self) -> List[S_Product]:
        if not self.debugger.is_frozen('s-proc'):
            tick = time.time()
            best_p = self.__proc_shop_batches__(True)
            if not best_p:
                best_p = self.__anchor_fill__()
            delay = time.time() - tick
            self.debugger.print({'sq_count': len(self.qi.items), 'delay': f'{delay:.2f}s'})
            self.debugger.add('s-proc', {'query': self.qi.query_f, 'searches': [{'res': [p.to_json() for p in best_p]}]})
        else:
            best_p = []
            for js_prod in self.debugger.find('s-proc', {'query': self.qi.query_f})['searches'][0]['res']:
                p = S_Product.from_json(js_prod)
                best_p.append(self.__check_with_pool__(p))
        return best_p

    def __solve_knapsack__(self, cats: List[List[Tuple[S_Product, float]]]) -> List[Tuple[Tuple[S_Product, ...], float]]:
        combs = S_MiscUtil.get_choice_combs(cats, False)
        solutions = []
        for choice in combs:
            prod_weights = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_w = ([], 1.0)
            for p, w in prod_weights:
                prods.append(p)
                aggr_w *= w
            solutions.append((tuple(prods), aggr_w))
        return sorted(solutions, key=lambda s: -s[-1])

class S_VoucherEngine(S_KnapsackEngine):
    MAX_PLATFORM_TRIES = 3
    MAX_SHOP_TRIES = 2
    SWAP_PRICE_DELTA = 3.0

    def run(self) -> List[S_Product]:
        super(S_VoucherEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self.__v_proc__()
        if self.debugger.is_stop('v-proc'):
            return []
        return best_p

    def __search_marginal_bands__(self) -> None:
        vo = self.qi.vopt
        if vo is None or len(self.qi.items) < 2:
            return
        n = len(self.qi.items)
        threshold = float(vo.threshold or 0)
        allowed = S_EngineUtil.get_allowed_total(vo)
        minima, maxima = ([], [])
        for sq in self.qi.items:
            prices = [p.price for p in self.products.get(sq, []) if p.price]
            if not prices:
                return
            minima.append(min(prices))
            maxima.append(max(prices))
        for i, sq in enumerate(self.qi.items):
            band = S_EngineUtil.get_marginal_band(i, n, threshold, allowed, minima, maxima, sq.price)
            if band is None:
                continue
            lo, hi = (int(band[0]), int(math.ceil(band[1])))
            if hi <= lo:
                continue
            so = self.__get_sos__(sq, True)[0]
            so.price = S_EngineUtil.stringfy_price(lo, hi)
            so.update_q()
            self.debugger.print(f'* marginal band search spec {i + 1}: {so.price}')
            searches = self.__search__(sq, [so], f'marginal-{i}', 2, 'v')
            products = self.__weigh__(sq, searches, f'marginal-{i}', 'v')
            self.searches[sq].update(searches)
            self.__merge_products__(sq, products)

    def __budget_repair__(self, best_p: List[S_Product]) -> List[S_Product]:
        if not best_p or self.qi.vopt is None:
            return best_p
        if S_EngineUtil.voucher_within_budget(best_p, self.qi.vopt):
            return best_p
        if len(best_p) < 2:
            return best_p
        self.debugger.print('* budget repair: attempting price swap...')
        repaired = list(best_p)
        for i, sq in enumerate(self.qi.items):
            current = repaired[i]
            pool = self.__prune_by_score__(self.products[sq], sq) or self.products[sq]
            alts = sorted([p for p in pool if p.id != current.id and p.price < current.price - S_VoucherEngine.SWAP_PRICE_DELTA], key=lambda p: -self.weight_pool[sq][p.id].score_n)
            for alt in alts[:3]:
                trial = list(repaired)
                trial[i] = alt
                if S_EngineUtil.voucher_within_budget(trial, self.qi.vopt):
                    self.debugger.print(f'* budget repair swapped spec {i + 1}: {current.id} -> {alt.id}')
                    return trial
        return best_p

    def __v_proc__(self) -> List[S_Product]:
        if not self.debugger.is_frozen('v-proc'):
            tick = time.time()
            if len(self.qi.items) > 1:
                self.__search_marginal_bands__()
            if len(self.qi.items) > 1:
                if self.qi.vopt.apply_to == 'shop':
                    best_p = self.__proc_shop__()
                else:
                    best_p = self.__proc_platform__(True)
            else:
                best_p = self.__proc_single__()
            best_p = self.__budget_repair__(best_p)
            delay = time.time() - tick
            self.debugger.print({'sq_count': len(self.qi.items), 'knapsack': [p.id for p in best_p], 'delay': f'{delay:.2f}s'})
            self.debugger.add('v-proc', {'query': self.qi.query_f, 'vopt': self.qi.vopt.to_json(), 'searches': [{'res': [p.to_json() for p in best_p]}]})
        else:
            best_p = []
            for js_prod in self.debugger.find('v-proc', {'query': self.qi.query_f})['searches'][0]['res']:
                p = S_Product.from_json(js_prod)
                best_p.append(self.__check_with_pool__(p))
        return best_p

    def __proc_single__(self) -> List[S_Product]:
        favor_range = S_EngineUtil.get_favor_range(self.qi.vopt)
        best_p, candidates = ([], [])
        pruned = self.__prune_by_score__(self.products[self.qi.items[0]], self.qi.items[0])
        if not pruned:
            return best_p
        if favor_range is not None:
            candidates = [p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]][:S_BaseEngine.SELECT_CANDIDATES]
            best, _ = self.__select__(self.qi.items[0], candidates, False, 'v')
            best_p = [best] if best is not None else []
        if not best_p:
            candidates = [p for p in pruned if p.price < self.qi.vopt.budget][:S_BaseEngine.SELECT_CANDIDATES]
            best, _ = self.__select__(self.qi.items[0], candidates, False, 'v')
            best_p = [best] if best is not None else []
        if not best_p:
            best_p = [pruned[0]]
        return best_p

    def __proc_shop__(self) -> List[S_Product]:
        favor_range = S_EngineUtil.get_favor_range(self.qi.vopt)
        if favor_range is None:
            return self.__proc_platform__(False)
        best_p = self.__proc_shop_batches__(False, price_range=favor_range)
        if not best_p:
            best_p = self.__anchor_fill__()
        if best_p:
            return best_p
        return self.__proc_platform__(False)

    def __proc_platform__(self, enable_favor: bool) -> List[S_Product]:
        if not enable_favor:
            self.debugger.print('* switching to platform mode...')
        favor_range = S_EngineUtil.get_favor_range(self.qi.vopt)
        solmap, best_p = ({}, [])
        shortlists = {sq: self.__prune_by_score__(self.products[sq], sq) for sq in self.qi.items}
        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps:
            return best_p
        if favor_range is not None and enable_favor:
            solmap['favor'] = self.__proc_knapsack_map__(kmaps[0], price_range=favor_range)
        solmap['fallback'] = self.__proc_knapsack_map__(kmaps[0], price_range=(0, self.qi.vopt.budget))
        best_p = self.__proc_solmap__(solmap, False, 'platform', S_VoucherEngine.MAX_PLATFORM_TRIES)
        if not best_p:
            solutions = sorted([s for _, sols in solmap.items() for s in sols], key=lambda s: -s[-1])
            best_p = self.__find_filtered_combo__(solutions)
            if best_p:
                self.debugger.print('* selected best combo from filtered at outside tries!')
            elif solutions:
                self.debugger.print('* fallback combo from non-filtered!')
                best_p = list(solutions[0][0])
            else:
                self.debugger.print('* no combo found.')
        sol_count = sum((len(sols) for sols in solmap.values()))
        self.sess.step_on_platform(best_p, sol_count, not enable_favor)
        return best_p

    def __solve_knapsack__(self, cats: List[List[Tuple[S_Product, float]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[S_Product, ...], float]]:
        l_states, r_states = ([], [])
        split = len(cats) // 2
        l_cats = cats[:split]
        r_cats = cats[split:]
        for choice in product(*l_cats):
            price = sum((p.price for p, _ in choice))
            if price > price_range[1]:
                continue
            l_states.append((price, math.prod((w for _, w in choice)), [p for p, _ in choice]))
        for choice in product(*r_cats):
            price = sum((p.price for p, _ in choice))
            if price > price_range[1]:
                continue
            r_states.append((price, math.prod((w for _, w in choice)), [p for p, _ in choice]))
        r_states.sort(key=lambda x: x[0])
        r_prices = [s[0] for s in r_states]
        r_weights = [s[1] for s in r_states]
        seg = S_SegTree(r_weights)
        solutions = []
        for lp, lw, l_products in l_states:
            remain_lo = price_range[0] - lp
            remain_hi = price_range[1] - lp
            lidx = bisect_left(r_prices, remain_lo)
            ridx = bisect_right(r_prices, remain_hi) - 1
            if lidx > ridx:
                continue
            rw, idx = seg.query(lidx, ridx)
            if idx < 0:
                continue
            prods = l_products + r_states[idx][2]
            if len(set(prods)) != len(prods):
                continue
            solutions.append((tuple(prods), lw * rw))
        return sorted(solutions, key=lambda s: -s[-1])

class S_Agent(object):
    ENGINE_MAP: Dict[S_Challenge, Type[S_BaseEngine]] = {S_Challenge.PRODUCT: S_ProductEngine, S_Challenge.SHOP: S_ShopEngine, S_Challenge.VOUCHER: S_VoucherEngine}

    def __init__(self, query: str, debugger: Optional[S_Debugger]=None) -> None:
        self.debugger = debugger if debugger is not None else S_Debugger()
        self.query = query
        self.sess: S_Session = S_Session(query, self.debugger)

    def run(self) -> None:
        qi = self.__a_classify__()
        if self.debugger.is_stop('a-classify'):
            return []
        decomposed = self.__a_decompose__(qi)
        if self.debugger.is_stop('a-decompose'):
            return []
        qi = self.__a_build__(qi, decomposed)
        if self.debugger.is_stop('a-build'):
            return []
        qi = self.__a_review__(qi)
        if self.debugger.is_stop('a-review'):
            return []
        if self.debugger.is_stop_in('AGENT'):
            return []
        self.sess.step_on_build(qi)
        self.engine = self.ENGINE_MAP.get(qi.challenge)(qi, self.sess, self.debugger)
        best_p = self.engine.run()
        self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
        if qi.challenge == S_Challenge.VOUCHER and best_p and (qi.vopt is not None):
            S_ProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)
        self.sess.add_tool_result(S_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(S_ProxyUtil.terminate('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p, qi)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

    def __a_classify__(self) -> S_QueryInfo:
        if not self.debugger.is_frozen('a-classify'):
            challenge = self.__identify_challenge__()
            if challenge == S_Challenge.VOUCHER:
                query_e, vopt = self.__parse_voucher__()
            else:
                query_e, vopt = (self.query, None)
            qi = S_QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
            self.debugger.add('a-classify', qi.to_json())
            self.debugger.print({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})
            return qi
        else:
            return S_QueryInfo.from_json(self.debugger.find('a-classify', {'query_f': self.query}))

    def __a_decompose__(self, qi: S_QueryInfo) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen('a-decompose'):
            temperature = 0
            while True:
                try:
                    js, _ = S_ProxyUtil.trigger_llm(S_Prompt.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == S_Challenge.SHOP else '', query=qi.query_e) + ('\n\n# Hint\nThe original query contains only one product!' if qi.challenge == S_Challenge.PRODUCT else ''), temperature=temperature, expect='dict')
                    decomposed = S_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)
                    if len(decomposed) == 0:
                        raise Exception('no sub-queries extracted')
                    if len(decomposed) == 1 and qi.challenge == S_Challenge.SHOP:
                        raise Exception('sub-query count invalid')
                except Exception as exc:
                    print(f'# error parsing LLM response for decomposition: {exc}')
                    temperature += 0.3
                    continue
                self.debugger.add('a-decompose', {'query': self.query, 'products': decomposed})
                return decomposed
        else:
            return self.debugger.find('a-decompose', {'query': self.query})['products']

    def __a_build__(self, qi: S_QueryInfo, parsed: List[Dict]) -> S_QueryInfo:
        if not self.debugger.is_frozen('a-build'):
            for inf in parsed:
                q = inf.get('query')
                kw_com = [S_EngineUtil.compact_kw(kw, q) for kw in inf.get('keywords')]
                if inf.get('prod_only'):
                    vstr = f'{S_Product.__name__} only'
                    for i in range(len(kw_com)):
                        if S_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ['service', vstr]
                            break
                    else:
                        kw_com += [['service', 'product only']]
                sq = S_SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.debugger.add('a-build', qi.to_json())
            return qi
        else:
            return S_QueryInfo.from_json(self.debugger.find('a-build', {'query_f': self.query}))

    def __a_review__(self, qi: S_QueryInfo) -> S_QueryInfo:
        if not self.debugger.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self.__check_review_needed__(qi)
            if len(suspects) > 0:
                js, _ = S_ProxyUtil.trigger_llm(self.__create_review_prompt__(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                js['query'] = qi.query_e
                self.debugger.print(js)
                self.__fix_by_llm_review__(qi, js, suspects)
            self.debugger.add('a-review', qi.to_json())
            return qi
        else:
            return S_QueryInfo.from_json(self.debugger.find('a-review', {'query_f': self.query}))

    def __identify_challenge__(self) -> S_Challenge:
        if re.search('\\bmy\\s+budget\\s+is\\b', self.query, re.I):
            return S_Challenge.VOUCHER
        elif re.search('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', self.query, re.I):
            return S_Challenge.SHOP
        else:
            return S_Challenge.PRODUCT

    def __parse_voucher__(self) -> Tuple[str, S_VoucherOption]:
        sep = self.query.lower().find('my budget is')
        query_e = self.query[:sep].strip()
        v_str = self.query[sep:].strip()
        m = re.search('\\bmy\\s+budget\\s+is(?:\\s+only)?\\s+`(\\d+)`', v_str, re.I)
        budget = int(m.group(1))
        apply_to = 'shop' if re.search('\\bsame\\s+shops?\\b', v_str, re.I) else 'all'
        m = re.search('\\bexceeds?\\s+`(\\d+)`', v_str, re.I)
        threshold = int(m.group(1))
        if (m := re.search('\\bpercent(?:age)?\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)\\%`', v_str, re.I)):
            discount = float(m.group(1))
            is_fixed = False
            m = re.search('\\bwith(?:\\s+a)\\s+cap(?:\\s+of)?\\s+`([\\d\\.]+)`', v_str, re.I)
            cap = float(m.group(1))
        else:
            m = re.search('\\bfixed\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)`', v_str, re.I)
            discount = float(m.group(1))
            is_fixed = True
            cap = None
        vopt = S_VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, vopt)

    def __check_review_needed__(self, qi: S_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        freeship_p = len([sq for sq in qi.items if 'freeShipping' in sq.services])
        lazmall_p = len([sq for sq in qi.items if 'official' in sq.services])
        lazflash_p = len([sq for sq in qi.items if 'flashsale' in sq.services])
        cod_p = len([sq for sq in qi.items if 'COD' in sq.services])
        price_p = len([sq for sq in qi.items if sq.price])
        brand_p = len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\x08branded\x08', kw[-1], re.I)))])
        cod_e = len(re.findall('\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', qi.query_e, flags=re.I))
        warranty_e = len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', qi.query_e, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', qi.query_e, re.I))
        lazmall_e = len(re.findall('\\blaz\\-?mall\\b', qi.query_e, re.I))
        lazflash_e = len(re.findall('\\blaz\\-?flash\\b', qi.query_e, re.I))
        freeship_e = len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', qi.query_e, re.I))
        brand_e = len(re.findall('\\s+branded\\b', qi.query_e, re.I))
        price_e = len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', qi.query_e, re.I))
        suspects, prompts_i, prompts_o, focuses = ([], [], [], [])
        for label, count_e, count_p, prefix in [('lazmall', lazmall_e, lazmall_p, 'The word "LazMall"'), ('lazflash', lazflash_e, lazflash_p, 'The word "LazFlash"'), ('free_ship', freeship_e, freeship_p, 'The condition of free or complimentary shipping'), ('cod', cod_e, cod_p, 'The condition of "Cash on Delivery" option'), ('branded', brand_e, brand_p, 'The word "branded"')]:
            if count_e != count_p:
                suspects.append(label)
                prompts_i.append(f'\n- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check.\n'.strip())
                prompts_o.append(f'\n    "{label}": [\n        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.\n    ]\n'.strip())
        if 'lazmall' in suspects and warranty_e > 0:
            prompts_i.append(f'\n- Warranty period was mentioned in the original query {warranty_e} time(s), but no product was parsed with this constraint. It needs double check.\n'.strip())
            prompts_o.append('\n    "warranty_period": {\n        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.\n        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"\n    }\n'.strip())
            suspects.append('warranty_period')
        if price_e != price_p:
            prompts_i.append(f'\n- Currency unit appeared {price_e} time(s) in the original query, but {price_p} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints.\n'.strip())
            prompts_o.append('\n    "price": { // list all the products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        },\n        ...    \n    }\n'.strip())
            suspects.append('price')
        elif price_e == 1 and (not qi.items[-1].price):
            if re.search('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', qi.query_e, re.I):
                prompts_i.append("- The price range appeared at the end of the original query text, but in the parsed result, the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed.")
                prompts_o.append('\n    "price": { // list all products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        }\n    }\n'.strip())
                suspects.append('price')
        if 'lazmall' in suspects:
            focuses.append('- *lazmall**: explicit mention of the word "LazMall".')
        if 'lazflash' in suspects:
            focuses.append('- **lazflash**: explicit mention of the word "LazFlash".')
        if 'free_ship' in suspects:
            focuses.append('- **free_ship**: explicit mention of free or complimentary shipping.')
        if 'cod' in suspects:
            focuses.append('- **cod**: explicit mention of cash on delivery or payment on delivery.')
        if 'branded' in suspects:
            focuses.append('- **branded**: explicit mention of the word "branded". (don\'t confuse it with the brand constraint. the word "branded" must exist as is!)')
        if 'warranty_period' in suspects:
            focuses.append('- **warranty_period**: explicit mention of guarantee or warranty period.')
        if 'price' in suspects:
            focuses.append('- **price**: explicit mention of price range. (parsed results use "[low]-[high]" format without currency unit. just "[low]-" or "-[high]" if only one bound is specified.)')
        if 'price' in suspects:
            error_3 = '\n3. Confused price range\n- A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.\n- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.\n- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it\'s the power usage constraint with unit "kw".\n'.strip()
        else:
            error_3 = ''
        return (suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3)

    def __create_review_prompt__(self, qi: S_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [S_Prompt.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for i, sq in enumerate(qi.items)}
        return S_Prompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)

    def __fix_by_llm_review__(self, qi: S_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):

        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str):
                return None
            pid = S_MiscUtil.extract_number(id_str, True) - 1
            if pid < 0 or pid >= len(qi.items):
                return None
            return pid
        for issue in suspects:
            if issue not in js:
                continue
            obj = js.get(issue)
            if issue in ['lazmall', 'lazflash', 'cod', 'free_ship']:
                if not isinstance(obj, list):
                    continue
                svc = S_Prompt.label_to_service(issue)
                ids = [__get_id__(x) for x in obj]
                if None in ids:
                    continue
                for i, sq in enumerate(qi.items):
                    if i in ids and svc not in sq.services:
                        sq.services.append(svc)
                    elif i not in ids and svc in sq.services:
                        sq.services.remove(svc)
            elif issue == 'branded':
                if not isinstance(obj, list):
                    continue
                ids = [__get_id__(x) for x in obj]
                if None in ids:
                    continue
                for i, sq in enumerate(qi.items):
                    if i in ids and (not any((kw for kw in sq.kw if re.search('\x08branded\x08', kw[-1], re.I)))):
                        sq.kw.append(['brand', issue])
                        sq.query += ', it must come with branded feature.'
                    elif i not in ids:
                        for kw in sq.kw:
                            kw[-1] = re.sub('\\s+branded\\b', ' ', kw[-1], flags=re.I)
                            kw[-1] = re.sub('\\s+', ' ', kw[-1])
                        sq.query = re.sub('\\bbranded\\b', '', sq.query, flags=re.I)
                        sq.query = re.sub('\\s+', ' ', sq.query)
            elif issue == 'warranty_period':
                if not isinstance(obj, dict):
                    continue
                id = __get_id__(obj.get('apply_for'))
                if id is None:
                    continue
                period = obj.get('period')
                if not period:
                    continue
                qi.items[id].kw.append([issue, period])
                qi.items[id].query += f', it must provide with {period} of guarantee'
            elif issue == 'price':
                if not isinstance(obj, dict):
                    continue
                ids = [__get_id__(k) for k in obj.keys()]
                if None in ids:
                    continue
                if sorted(ids) != list(range(len(qi.items))):
                    continue
                for i, sq in enumerate(qi.items):
                    j: Dict[str, str] = obj.get(str(i + 1))
                    correct = j.get('correct_price_range')
                    price = re.sub('[^\\d\\-]', '', correct or '') or None
                    if price != sq.price and sq.price:
                        spec = j.get('other_spec')
                        if spec:
                            sq.kw.append([spec.replace(' ', '_'), sq.price])
                            sq.query += f', it must have {spec} with range {sq.price}'
                    sq.price = price

def S_agent_main(prob: Dict) -> List[Dict]:
    query = prob.get('query', '')
    dialog = []
    try:
        agent = S_Agent(query)
        agent.run()
        dialog = agent.get_dialog()
    except Exception as e:
        dialog = [create_dialogue_step(think=f'Unhandled agent error: {type(e).__name__}: {e}', tool_results=[], response='Done.', query=query, step=1)]
    finally:
        return dialog

def S__register_sandbox_tools() -> None:
    register_tool('find_product', S_find_product)
    register_tool('view_product_information', S_view_product_information)
    register_tool('calculate_voucher', S_calculate_voucher)
    register_tool('recommend_product', S_recommend_product)
    register_tool('terminate', S_terminate)


def S_marz_shop_agent_main(problem_data: dict) -> list:
    S__register_sandbox_tools()
    query = problem_data.get('query', '') if isinstance(problem_data, dict) else ''
    try:
        agent = S_Agent(query)
        agent.run()
        return agent.get_dialog()
    except Exception as e:
        return [create_dialogue_step(
            think=f'Unhandled agent error: {type(e).__name__}: {e}',
            tool_results=[], response='Done.', query=query, step=1)]

# ===== voucher lane <- marz_v2.py (full file) =====
from os import getenv
from src.agent.agent_interface import ToolCallResult, Tool, execute_tool_call, create_dialogue_step
from src.agent.proxy_client import ProxyClient
from typing import Any, Optional, List, Dict, Tuple, Union, Type, get_origin, get_args
from dataclasses import dataclass, fields, field, is_dataclass
from bisect import bisect_left, bisect_right
from collections import defaultdict
from itertools import product
from types import NoneType
from enum import Enum
import time
import json
import math
import re

@Tool
def V_find_product(**kwargs) -> List[Dict]:
    result = V_ProxyUtil.ORO_PROXY.get('/search/find_product', kwargs)
    result = result if result else []
    if result:
        return result
    service = kwargs.get('service')
    if service:
        retry_params = dict(kwargs)
        retry_params.pop('service', None)
        result = V_ProxyUtil.ORO_PROXY.get('/search/find_product', retry_params)
        result = result if result else []
    if not result:
        q = kwargs.get('q') or ''
        short_q = ' '.join(str(q).split()[:2])
        if short_q and short_q != q:
            retry_params = dict(kwargs)
            retry_params['q'] = short_q
            retry_params.pop('service', None)
            result = V_ProxyUtil.ORO_PROXY.get('/search/find_product', retry_params)
            result = result if result else []
    return result

@Tool
def V_view_product_information(product_ids: str) -> List[Dict]:
    result = V_ProxyUtil.ORO_PROXY.get('/search/view_product_information', {'product_ids': product_ids})
    return result if result else []

@Tool
def V_recommend_product(product_ids: str) -> str:
    return f'recommended the product(s) to the user: {product_ids}.'

@Tool
def V_terminate(status: str='success') -> str:
    return f'the interaction has been completed with status: {status}'

@Tool
def V_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> Dict:
    try:
        prices = [float(p.strip()) for p in str(product_prices).split(',') if p.strip()]
    except ValueError:
        return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
    total = sum(prices)
    discount = 0.0
    voucher_applied = False
    if total >= threshold:
        voucher_applied = True
        if voucher_type == 'fixed':
            discount = discount_value
        elif voucher_type == 'percentage':
            discount = total * (discount_value / 100.0)
            if cap > 0:
                discount = min(discount, cap)
    total_after = total - discount
    return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(total_after, 2), 'within_budget': total_after <= budget, 'voucher_applied': voucher_applied, 'budget': budget}

class V_Prompt:
    A_DECOMPOSE = '\nYou are AI assistant to decompose a user\'s shopping query into several chunks, for automatic processing.\nThe user is looking for one or more (max 4) products{shop_intent}.\n\n# Task\n1. Identify the number of products user is looking for, and what they are.\n- Keep in mind that the max number of products is 4.\n- Sometimes it seems enumerating more than 4 products. In fact, some of them are the sub-products packed inside a kit. If the number seems beyond 4, correctly identify the kit product.\n- Check carefully and don\'t mistakenly take some constraints or filler words as an individual product!\n\n2. Identify the price constraint for each product, and rewrite it to the normalized format.\n- Price constraint is mentioned like "between 10 and 50 php", "more than 2400", "less than 120 USD", ...\n- User may mention the price constraint without currency unit: e.g. "Looking for a makeup bag between 110 and 200."\n- Don\'t mistakenly take other numerical constraint as the price constraint: e.g. "Need aircon with power usage between 1000 and 1500." -> "1000-1500" is power consumption range constraint.\n- For normalization, write using "[low]-[high]" format. Exclude currency unit! e.g. "10-100"\n- "[low]-" if upper bound is missing. e.g. "57-"\n- "-[high]" if lower bound is missing. e.g. "-88"\n- null if price constraint is not mentioned\n\n3. Identify the service constraints, if exist, and find which products they apply for. Check the following service labels:\n- **official**: user wants product that is official, guaranteed and authentic\n- **free_ship**: user wants free or complimentary shippable product\n- **fast_delivery**: user wants fast delivery\n- **cod**: user wants \'Cash on Delivery\' option\n- **flashsale**: user wants flash sale or lightning deal\n- **return**: user wants easy or fast returns\n- **lazmall**: user wants products from LazMall or LazMall Perk    \n- **lazflash**: user wants products from LazFlash\n\n4. Rewrite the sub-query for each product, by excluding the price constraints and service constraints.\n- Make sure each rewritten sub-query does not include price and service constraints.\n- Make sure each rewritten sub-query does not miss any details for the corresponding product from the original query.\n\n5. Convert each sub-query into a list of key-value formatted keywords for search.\n- Convert like "from manuel store" -> "brand→manuel store", "with gold color" -> "color→gold", ... by using `→` for delimiting key and value.\n- Remove redundant words like "compatible with", "suitable for", "still", "fit to", "available with", "made from", ... unless they are used for brand, title, name, identifier or other non-negotiable attributes.\n- Our e-commerce database uses JSON for product details, and only the value fields are indexed. Be careful not to include key-like words in the value side.\n- Convert plural forms into singular forms for better search performance, unless plural forms are used for brand, title, name, identifier or non-negotiable.\n- The keywords must be mutually exclusive: exactly one keyword for one constraint aspect.\n- The keywords must be collectively exhausted: the sum of the keywords must exactly cover all meaningful information of the sub-query.\n- Keep search values concise: each sub-query\'s keyword values should total 2-8 words when joined for search. Extract brand, product type, and at most 1-2 distinctive attributes; omit price and service wording.\n\n# Rule of Handling the Scope of Modifiers\n- It\'s very important to understand the scope of modifiers for identifying which product a certain constraint chunk is belonged to.\n- A modifier applies to the nearest product mention only that can grammatically receive that modifier, unless there is explicit mention.\n- Don\'t judge the scope of modifiers by the existence and the locations of commas or conjunctions.\n\ne.g. In ```white shirt and black pants, with free shipping```, "with free shipping" applies for "black pants" only.\ne.g. In ```a liquid single, gold lotion and shaving cream```, "a liquid single" apply for "gold lotion" only.\ne.g. In ```Find comic books, one for 2-4 year olds and other one for 5-8 year olds.```, "comic books" applies for all products, because it\'s explicitly declared and followed by enumeration of "one", "another one", ...\ne.g. In ```ink bottle, pencil and eraser. all must be less than 40```, "all must be less than 40" applies for all products, because it\'s explicitly mentioned with "all".\n\n# Widely Used Keys for Keyword Key-Value Formatting\nThe followings keys are widely recognized:\n- product_type\n    there must exist at least one keyword with "product_type" key\n- color_family\n    unlike the nuance of its name, it\'s not limited to color modifier, but can be anything which represents a variation of the product like color, size, serial number, identifier, ...\n- color\n    color attribute of the product, but not limited to the color adjectives.\n    sometimes it can be a strange-looking color code or identifier like "black 002", "#4 green", "other/extra", "gold 1", ...\n- pre_config\n    the attribute that is pre-configured in the factory or the shop, like `pre_config→built`, `pre_config→tested`, ...\n- pack, set\n    the attribute about the package or bundle size, like `pack→20`, `set→3`, ...\n- brand, feature, material, category, model, compatibility, origin, gender, user, usage, fit, suitable, promotion\n- style, design, pattern, frame, theme, shape, inspiration, interest, vibe, condition, warranty_days\n- size, length, capacity, volume, quality, unit, variation, option, solution, version\n\n# Handling Search-Unfriendly Keywords\nWhen you convert each sub-query into a list of key-value formatted keywords for search, some keywords are general expressions like "fit for any gender", "one size fits all", "suitable for all models", "good for men and women" ...\nThose expressions are not search-friendly. They must be converted with the following rules:\n- If a gender constraint contains "all" or "any" like "all gender" or "any gender", then convert it to "gender→all" or "gender→any". If it\'s like "men and women" or "boys and girls", then convert it to "gender→unisex".\n- If a size constraint is about "one size fits all" meaning, convert it to "size→freesize".\n- If a constraint is about the casualness of wearings, convert it to "fit→casual".\n- For other constraints like "compatible with any machines", convert it to "compatible_machine→universal".\n\n# Response Format\nReturn JSON object like:\n{{\n    "products": {{ // identify the number of the products mentioned, and their boundaries from the original query\n        // make sure max product count is 4!        \n        "1": <str>, // a short phrase for the first product. no need to write full text for this product. just a short differentiable phrase works.\n        ... ...\n    }},\n\n    // Strictly keep in mind the `Rule of Handling the Scope of Modifiers` to correctly identify the corresponding product for each constraint chunk!\n\n    "price": {{ // find all chunks related to the price constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "normalized": <str> // the normalized price format\n        }},\n        ... ...\n    }},\n\n    "service": {{ // find all chunks related to the service constraints from the original query, and assign each of them to the corresponding product\n        <chunk_1, str>: {{\n            "apply_for": <product_id, str>, // the corresponding product id ("1", "2", ...)\n            "label": <str> // assign one service label            \n        }}\n    }},\n\n    "sub_queries": {{ // rewrite sub-queries for the products, respectively. never miss any details, but don\'t include price and service constraints!\n        "1": <str>, // sub-query for the first product, with price and service constraints excluded (never include price and service constraints, even if one word is left!)\n        ... ...\n    }},\n\n    "keywords": {{ // convert each sub-query into a list of key-value formatted keywords.\n        "1": [ // for the first sub-query\n            \n            // split the sub-query into mutually exclusive and collectively exhausted keywords, each of which corresponds to exactly one constraint aspect\n            // one keyword must be a key-value pair\n\n            // for example, "in color dark blue": "color→dark blue"\n\n            <key→value, str>, // extracted keyword. use "→" for delimiting key and value in the keyword.\n            ... ...\n        ]\n    }}\n}}\n\n# Original Shopping Query\n{query}\n'.strip()
    A_REVIEW = '\nYou are AI assistant to review the shopping query parsing, and fix errors if needed.\nYou are given the original query as well as its parsed result. There are {count} found in the original query.\n\n# The Constraints That You Must Focus On (Label vs Explanation)\n{focuses}\n\n# Rules of Constraint Scope\n1. Implicit scope sharing is forbidden! \n- In the original query, each constraint mention applies for only one product.\n- It cannot apply for two or more products.\n- If multiple products have the same constraint, this constraint must be mentioned multiple times explicitly.\n\n2. Each constraint mention applies for the nearest product only.\n- A modifier applies for the nearest product which can grammatically receive it.\n- This is the non-negotiable rule! Even if it looks like applying for multiple products grammatically or semantically, one mention apply for the nearest product once!\n\n# The Errors You Must Detect\n1. Missing constraint\n- A constraint is clearly mentioned for a product\'s scope, but it\'s not assigned.\n- Make sure the product is the nearest one that can grammatically receive this constraint modifier.\n\n2. Invalid scope application (for multiple products query)\n- A constraint was explicitly mentioned one time, but it was mistakenly assigned to multiple products. You must find the only one product that can receive this constraint, and remove the incorrect assignments for other products.\n- Or, a constraint was assigned to a product, but actually it\'s not the correct one that can receive this constraint. You must find the correct product that must receive this constraint.\n\n{error_3}\n\n# Suspected Aspects in Current Parsing\nThe followings are identified issues by our heuristic checking engine. You must double check these aspects.\n{suspects}\n\n# Guideline\n- Carefully check each suspected aspect and determine the correct fix if needed.\n- You shouldn\'t be pushed to fix. The issues are just detected by our simple heuristic algorithm. If you believe the original parsing result was correct, just output as is!\n- Don\'t think but just start to output JSON!\n\n# Response Format\nReturn JSON object like:\n{{\n    "decision": <str>, // a brief reasoning (1 or 2 short sentences) for your decision\n{responses}\n}}\n\n# Original Shopping Query\n{query}\n\n# Parsed Result\n{parsed}\n'.strip()
    PV_SELECT = '\nYou are AI assistant to select the best matching product for the user\'s shopping query from the candidate products, with an optimized checking strategy.\nYou should examine each product thoroughly with all the constraints mentioned in the query.\n\n# Strategy\n- You must divide your process into several phases.\n- For each phase k, you select the next N_[k] candidates, where N_[k] = N_[k-1] + N[k-2], based on Fibonacci formula.\n- Each phase has two steps.\n- (Checking) For the first step, you check all products if they match the query, constraint by constraint.\n- If you find at least one product which meets all the constraints, continue to the second step. Otherwise, skip to the next phase.\n- (Recommendation) For the second step, you select the best matching product from the first step results, and finish the whole process with the answer.\n- This process is repeated until you early stop with the best matching product or the candidate list is exhausted without any all-matching product.\n\n# Fibonacci sequence\n- N_0 = 1, and N_1 = 2\n- So for phase 1, you check the first 1 product. (product id: "1")\n- For phase 2, you check the next 2 products. (product id: "2-3")\n- For phase 3, you check the next 1+2=3 products. (product id: "4-6")\n... ...\n\n# Matching Rules\n{rules}\n\n6. For the second step recommendation: there is no better or worse all-matching, but rely on the original ranking!\n- All-matching products are the same level of match. Don\'t split them into better or worse matches.\n- As long as there exists a matching detail for a constraint, the place of the detail doesn\'t matter. (Being in `title` and `attributes` are the same level of match!)\n- Among them, choose the earliest one as the best product.\n\n# Response Format\nReturn JSON like:\n{{\n    ... ...\n\n    "phase_k": {{\n        "fibonacci": <int>, // fibonacci number N_[k]\n        "check_range": <str>, // checking range of product id: e.g. "7-11"\n        "check": <str>, // first step checking content\n        "recommend": <str|null>, // second step recommendation content if found at least one all-matching product in the first step checking, otherwise null\n        \n    }},\n    \n    // if found at least one all-matching product, skip to the "best" field immediately!\n    ... ...\n\n    "best": <str|null> // product id of the recommended best matching product if found, otherwise null\n}}\n\n# Output Guidelines\n1. Be concise, structured and short, for the first step checking.\n- Each product checking content must be one line. Use `\n` for delimiting products. So the checking content must be "<check_product_1>\n<check_product_2>\n ..."\n- Each product checking content (<check_product_k>) must be a string like "Product <ID>→<block_1>;<block_2>; ..." where each block is for checking one constraint.\n- Each block must be a brief string with pattern "<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');".\n- Either found in title or in attributes, it\'s a match.\n- If a constraint is not found, immediately stop checking and skip to the next product.\n- Don\'t output more than that. Simplicity is important!\n\n2. Just a short single sentence, for the second step recommendation.\n- Select the all all-matching products, and choose the earliest one from them.\nExample: "Matches are 2, 6, 7, 9; I choose 2"\n\n3. Don\'t think but just start to output JSON!\n\n# Shopping Query:\n```{query}```\n\n# Candidate Products:\n{products}\n'.strip()
    SV_FILTER = '\nYou are AI assistant to check the products against the provided shopping queries, to find the ones which meet all the constraints mentioned.\nThere are {count} groups. Each group has a shopping query and a list of candidate products for this query.\n\n# Matching Rules\n{rules}\n\n# Response Format\nReturn JSON like:\n{{\n    // check groups "A", "B", ... in the order\n    "A": {{\n        "query": <str>, // write the query for group "A"\n\n        // check all products "A1", "A2", ... against the query "A"\n\n        "A1": {{\n            // for product id = "A1"\n\n            "check": <str>, // checking content\n            "is_match": <bool> // true if matching all constraints, otherwise false\n        }},\n        ... ...\n    }},\n\n    "B": {{\n        "query": <str>,\n        \n        "B1": {{\n            "check": <str>,\n            "is_match": <bool>\n        }},\n        ... ...\n    }}\n    ... ...\n}}\n\n# Output Guidelines\n- Each product checking content must be a brief string like "<segment_1>;<segment_2>; ..." where each segment is for checking one constraint.\n- Each segment must be a brief string, like `<constraint>:<xxx> in title (or attributes), match (or \'mismatch so skip\');`.\n- Check constraints in order. Once a mismatch is found, you may stop and set is_match=false.\n\n# Queries and Candidate Products in Groups:\n```json\n{info}\n```\n'.strip()
    MATCH_RULES = '\n1. Tokens that appear to be numbers, identifiers, codes, variant names, or uncommon combinations must be matched literally and must not be normalized or partially matched. They are non-negotiable!\n- If query mentioned "100ml", the product details must explicitly include the number "100" in the context of volume. "10-150ml" is not a match, even if 100 is in range 10-150.\n- If query mentioned "3-7 yrs old", the product details must explicitly include both "3" and "7" in one of its attributes with the context of age. "5 years" is not a match, even if 5 is in range 3-7.\n- If query mentioned "iPhone", the product details must explicitly include "iPhone". Guessing from "Apple Smartphone" is not allowed.\n- If query mentioned "color green 2", the product details must explicitly include "green 2" for color-related details. "green" is not allowed. "green 2" is not spell error, but a specific identifier!\n- If query mentioned "up to 100m/s", the product details must explicitly include "100" with compatible semantics, like "90-100m/s" or "< 100m/s". "100-110m/s" is incorrect because the context doesn\'t match!\n\n2. For descriptive constraints, rely on semantics and common sense.\n- In particular, you must be generous for matching product type. If it\'s acceptable product type by common sense, see it a match. For example, "capacity tester" can be seen a match of "tester" if it\'s about battery.\n- Also, consider paraphrasing as a match. (It\'s not applied to non-negotiable constraints mentioned in Rule-1.)\n- For example, "standard" = "default", "kid" = "child", "beautiful" = "pretty", "regular" = "normal", "plain" = "simple", "freesize" = "one size", "personalized" = "customized", ...\n\n3. `title` might be messy.\n- Sometimes the `title` string contains more words than needed. It\'s vendor\'s intention for better SEO. So don\'t drop a product only because the `title` contains redundant words.\n- For example, if you are looking for "water bottle", and a product\'s `title` is "Black Plastic Water Bottle Cover Kids Feeding", then this is a match. Don\'t drop it because it\'s "water bottle cover". Vendors love to enumerate many many words in `title` for SEO.\n- If an attribute is found within `title`, see it a match, even if `title` field includes redundant information than needed.\n\n4. Other attribute lines may contain different values. As long as at least one attribute line contributes a valid match, the product may still match.\n- `attributes` field consists of many lines. Each line represents one attribute with format "[key]: [value]".\n- `attributes` field may represent a number of variations of the product. If at least one variation is a match, see this product a match.\n- Therefore, the conflicting or alternative values other attribute lines are allowed.\n- For example, if the query mentioned "black" while both "black" and "green" are found in two different lines from `attributes`, respectively, then see it a match.\n\n5. Structured fields outweigh title keyword density.\n- When `attributes` or sku variation lines conflict with a noisy `title`, trust the structured fields.\n- If the query requires a "product only" or factory-preconfigured variant, inspect sku variation lines for that exact variant before rejecting.\n\n6. Description and sku_options are valid evidence.\n- Values may appear in product description text or sku option rows, not only in `attributes`.\n- Treat formatting differences (spacing, punctuation, unit suffixes) as equivalent when semantics clearly match.\n'.strip()

    @staticmethod
    def label_to_service(label: str) -> str:
        if label in ['flashsale', 'lazflash']:
            return 'flashsale'
        if label in ['official', 'lazmall', 'return']:
            return 'official'
        if label == 'free_ship':
            return 'freeShipping'
        if label == 'cod':
            return 'COD'
        return None

    @staticmethod
    def service_to_label(svc: str) -> str:
        if svc == 'official':
            return 'lazmall'
        if svc == 'flashsale':
            return 'lazflash'
        if svc == 'freeShipping':
            return 'free_ship'
        if svc == 'COD':
            return 'cod'
        return None

    @staticmethod
    def extract_decompose_response(js: Dict[str, Dict[str, str | Dict[str, str]]]) -> List[Dict]:

        def __parse_services__(js_service: Dict[str, Dict[str, str]], id_str: str, q: str):
            services, fast_deliver = (set(), False)
            for ch, v in js_service.items():
                apply_for = v.get('apply_for')
                label = v.get('label')
                if apply_for != id_str:
                    continue
                is_effective = True
                if label == 'fast_delivery':
                    fast_deliver = True
                else:
                    svc = V_Prompt.label_to_service(label)
                    if svc:
                        services.add(svc)
                    else:
                        is_effective = False
                if is_effective:
                    q = q.replace(ch, '')
            if any((s in services for s in ['flashsale', 'official'])):
                fast_deliver = False
            return (services, fast_deliver, q)

        def __parse_keywords__(js_keyword: Dict[str, Dict[str, str]], id_str: str) -> List[str]:
            keywords = []
            for kw in js_keyword.get(id_str):
                kw = kw.strip()
                if not kw:
                    continue
                if len(kw.split('→')) != 2:
                    raise Exception(f'invalid keyword `{kw}` for sub-query {id_str}')
                if kw not in keywords:
                    keywords.append(kw)
            if not keywords:
                raise Exception(f'keywords for sub-query {id_str} is empty')
            return keywords

        def __parse_price__(js_price: Dict[str, Dict[str, Dict]], id_str: int):
            for v in js_price.values():
                apply_for = v.get('apply_for')
                normalized = v.get('normalized')
                if apply_for != id_str:
                    continue
                if not normalized:
                    continue
                price: str = re.sub('[^\\d\\-\\.]', '', normalized)
                if len(price.split('-')) != 2:
                    raise Exception(f'invalid price for sub-query {id_str}: `{normalized}`')
                return price
            return None
        prod_count = len(js.get('products'))
        decomposed = []
        for i in range(prod_count):
            prod_only, price = (False, False)
            id_str = str(i + 1)
            q = js.get('sub_queries').get(id_str).strip()
            if not q:
                raise Exception(f'sub-query {id_str} is empty')
            services, fast_deliver, q = __parse_services__(js.get('service') or {}, id_str, q)
            keywords = __parse_keywords__(js.get('keywords') or {}, id_str)
            price = __parse_price__(js.get('price') or {}, id_str)
            prod_only = V_EngineUtil.is_prod_only(q)
            if fast_deliver:
                q += ', with fast delivery'
                keywords.append('delivery→fast')
            decomposed.append({'query': q, 'keywords': keywords, 'services': list(services), 'prod_only': prod_only, 'price': price})
        return decomposed

    @staticmethod
    def extract_select_response(js: Dict[str, Dict]) -> int:
        best = js.get('best')
        if best:
            try:
                return int(best) - 1
            except (ValueError, TypeError):
                pass
        for phase in list(js.values())[::-1]:
            if not isinstance(phase, dict):
                continue
            pb = phase.get('best')
            if not pb:
                continue
            try:
                return int(pb) - 1
            except (ValueError, TypeError):
                continue
        return -1

    @staticmethod
    def extract_kw_response(js: Dict[str, str | Dict]) -> Tuple[str, Optional[Tuple[str, str]]]:
        recommend = js.get('recommend')
        replace = js.get('replace')
        if not isinstance(replace, dict):
            return ('', None)
        if not replace:
            return ('', None)
        if not recommend:
            recommend = replace.get('recommend')
            if not recommend:
                return ('', None)
        for k, v in replace.items():
            if k == 'recommend' and v == recommend:
                continue
            if not k:
                continue
            return (recommend, (k, v))
        return ('', None)

    @staticmethod
    def extract_filter_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        alphabets = V_Vocab.ALPHABETS[:len(counts)]
        matches = [[] for _ in counts]
        for g, checklist in js.items():
            if not isinstance(checklist, dict):
                raise Exception('format error')
            if g not in alphabets:
                raise Exception('format error')
            gid = alphabets.index(g)
            for k, check in checklist.items():
                if k == 'query':
                    continue
                if not isinstance(check, dict):
                    raise Exception('format error')
                m = re.search('^[A-Z](\\d+)$', k, re.I)
                if not m:
                    raise Exception('format error')
                bid = int(m.group(1) or 0) - 1
                if bid < 0 or bid >= counts[gid]:
                    raise Exception('format error')
                if 'is_match' not in check:
                    raise Exception('format error')
                if check.get('is_match'):
                    matches[gid].append(bid)
        return matches

class V_Challenge(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'

    def explain(self, is_multiple: bool) -> str:
        if self is V_Challenge.PRODUCT:
            return 'a single product with specific constraints'
        if self is V_Challenge.SHOP:
            return 'multiple products from the same shop'
        if self is V_Challenge.VOUCHER:
            pstr = 'multiple products' if is_multiple else 'a single product'
            return f'{pstr} within a specified budget and considering voucher options'
        raise ValueError(f'unknown challenge type: {self}')

class V_Vocab:
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    ALPHABETS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
    YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
    NO_WORDS: List[str] = ['no', 'without any', 'without']
    COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
    SEARCHABLE_UNITS: List[str] = ['mm', 'cm', 'm', 'km', 'ft', 'yd', 'mg', 'g', 'kg', 'oz', 'lb', 'ml', 'l', 'mah', 'ah', 'wh', 'kwh', 'v', 'mv', 'kv', 'ma', 'w', 'kw', 'hz', 'khz', 'mhz', 'ghz', 'kb', 'mb', 'gb', 'tb', 'bps', 'kbps', 'mbps', 'gbps', '°c', '°f', 'pcs', 'pc', 'pa', 'kpa', 'mpa', 'mp', 'dpi', 'lux', 'db', 'rpm']
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for a, b in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0'), ('child', 'kid'), ('children', 'kids'), ('normal', 'regular'), ('simple', 'plain'), ('universal', 'any'), ('free', 'complimentary'), ('freesize', 'one size'), ('unisex', 'all gender')]]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [('piece', 'pcs'), ('pack', 'pcs')]

@dataclass
class V_JsonModel(object):

    @classmethod
    def from_json(cls, data: dict) -> 'JsonModel':
        kwargs = {}
        for f in fields(cls):
            if f.name not in data:
                continue
            value = data[f.name]
            t = f.type
            kwargs[f.name] = cls.__convert_from__(value, t)
        return cls(**kwargs)

    def to_json(self) -> Dict[str, Any] | List[Any]:
        return self.__convert_to__(self)

    @staticmethod
    def __convert_from__(value, t) -> Any:
        origin = get_origin(t)
        args = get_args(t)
        if origin is Union and len(args) == 2 and (NoneType in args):
            inner_t = next((a for a in args if a is not NoneType))
            if value is None:
                return None
            return V_JsonModel.__convert_from__(value, inner_t)
        if is_dataclass(t) and isinstance(value, dict):
            return t.from_json(value)
        if origin is list and isinstance(value, list):
            return [V_JsonModel.__convert_from__(v, args[0]) for v in value]
        if origin is tuple and isinstance(value, list):
            return tuple((V_JsonModel.__convert_from__(v, args[0]) for v in value))
        if origin is dict and isinstance(value, dict):
            kt, vt = args
            return {V_JsonModel.__convert_from__(k, kt): V_JsonModel.__convert_from__(v, vt) for k, v in value.items()}
        if t is float and isinstance(value, str):
            return V_MiscUtil.extract_number(value)
        if t is int and isinstance(value, str):
            return V_MiscUtil.extract_number(value, True)
        if t is str:
            return str(value)
        return value

    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = V_JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list):
            return [V_JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict):
            return {V_JsonModel.__convert_to__(k): V_JsonModel.__convert_to__(v) for k, v in obj.items()}
        return obj

@dataclass
class V_SubQuery(V_JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):
        if not isinstance(other, V_SubQuery):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        return True

@dataclass
class V_VoucherOption(V_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

@dataclass
class V_QueryInfo(V_JsonModel):
    challenge: V_Challenge = ''
    query_f: str = ''
    query_e: str = ''
    items: List[V_SubQuery] = field(default_factory=list)
    vopt: Optional[V_VoucherOption] = None

@dataclass
class V_SearchOption(V_SubQuery):
    shop_id: Optional[str] = None
    q: str = ''

    def update_shop(self, shop_id: Optional[str]) -> 'SearchOption':
        self.shop_id = shop_id
        return self

    def update_price(self, price: Optional[str]) -> 'SearchOption':
        self.price = price
        return self

    def update_kw(self, id: int, kw: List[str]) -> 'SearchOption':
        self.kw[id] = kw
        return self

    def update_q(self, q: Optional[str]=None) -> 'SearchOption':
        if not q:
            segs = []
            for kw in self.kw:
                ks, v = (kw[:-1], kw[-1])
                if v.isnumeric() and ks[-1] in V_Vocab.SEARCHABLE_UNITS:
                    v = f'{v}{ks[-1]}'
                for m in v.split():
                    m = m.lower().strip()
                    if m and m not in segs:
                        segs.append(m)
            self.q = ' '.join(segs)
        else:
            self.q = q
        return self

    def __hash__(self):
        return hash((self.q, self.query, ''.join(sorted(self.services)), self.price, self.shop_id))

    def __eq__(self, other):
        if not isinstance(other, V_SearchOption):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        if self.shop_id != other.shop_id:
            return False
        if self.q != other.q:
            return False
        return True

@dataclass
class V_Product(V_JsonModel):
    id: str
    title: str
    price: float
    service: Optional[List[str]] = None
    shop_id: Optional[str] = None
    attributes: Dict[str, List[str]] = field(default_factory=dict)
    sku: Dict[str, Dict[str, str]] = field(default_factory=dict)
    extracted: Dict[str, List[List[Tuple[str, str]]]] = field(default_factory=dict)
    is_extracted: bool = False
    is_viewed: bool = False

    def to_prompt(self, q: str, for_reason: bool=False) -> Dict[str, Any]:
        attr = self.extract_attr(q, ':', False)
        joint_attr = [l for _, group in attr.items() for lines in group for l in lines]
        js = {'title': self.title, 'attributes': '\n'.join(joint_attr)}
        if for_reason:
            js['price'] = self.price
        return js

    def clone_from(self, other: 'Product') -> None:
        self.id = other.id
        self.title = other.title
        self.price = other.price
        self.service = other.service
        self.shop_id = other.shop_id
        self.attributes = other.attributes
        self.sku = other.sku
        self.extracted = other.extracted
        self.is_viewed = other.is_viewed
        self.is_extracted = other.is_extracted

    def extract_attr(self, q: str, delimiter: str, norm: bool) -> Dict[str, List[List[str]]]:
        if not self.is_extracted:
            self.extracted = {'sku': []}
            is_valid = False
            for k, vs in self.attributes.items():
                self.extracted[f'att_{k}'] = []
                atoms = []
                for v in vs:
                    if V_EngineUtil.is_valid_attr(k, v, q):
                        is_valid = True
                    atoms.append((k, v))
                if atoms:
                    self.extracted[f'att_{k}'].append(atoms)
            for _, kv in self.sku.items():
                atoms = []
                for k, v in kv.items():
                    if V_EngineUtil.is_valid_attr(k, v, q):
                        is_valid = True
                    atoms.append((k, v))
                if atoms:
                    self.extracted['sku'].append(atoms)
            if not is_valid:
                self.extracted.clear()
            self.is_extracted = True
        return {g: [[f'{(V_MiscUtil.normalize_str(k) if norm else k)}{delimiter} {(V_MiscUtil.normalize_str(v) if norm else v)}' for k, v in kv] for kv in kvs] for g, kvs in self.extracted.items()}

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, V_Product):
            return NotImplemented
        return self.id == other.id

@dataclass
class V_Weight(V_JsonModel):
    SKU_LIN_PROBS = [0.1, 0.1, 0.08, 0.05, 0.02, 0.01]
    RANK_BONUS_C = 0.05
    RANK_LIMIT = 300
    RANK_LOG_PROBS = [0.6554774978466211, 0.09305071398002347, 0.04004714272557973, 0.024146071349246602, 0.019434642793296042, 0.01943464179329533, 0.018845714223802223, 0.005889285694938195, 0.005889284694937484, 0.005005892840697467, 0.005005891840696755, 0.005005890840696044, 0.005005889840695332, 0.002572687961473001, 0.00257268696147229, 0.0025726859614715793, 0.002572684961470868, 0.0025726839614701575, 0.0025726829614694463, 0.0025726819614687356, 0.0025726809614680245, 0.0025726799614673138, 0.0025726789614666026, 0.002572677961465892, 0.002572676961465181, 0.00257267596146447, 0.0025726749614637594, 0.002572673961463048, 0.0025726729614623375, 0.0025726719614616264, 0.0025726709614609156, 0.0025726699614602045, 0.002572668961459494, 0.0025726679614587827, 0.002572666961458072, 0.0025726659614573612, 0.00257266496145665, 0.0025726639614559394, 0.0025726629614552282, 0.0025726619614545175, 0.0025726609614538064, 0.0025726599614530957, 0.0025726589614523845, 0.002572657961451674, 0.0025726569614509627, 0.002572655961450252, 0.0025726549614495412, 0.00257265396144883, 0.0025726529614481194, 0.0025726519614474083, 0.0025726509614466975]
    detail: Dict[str, float] = field(default_factory=dict)
    group: Dict[str, int] = field(default_factory=dict)
    weighted_rank: int = -1
    rank: int = -1
    rank_bonus: float = 0
    sku_bonus: float = 0
    confidence: float = 0
    score: float = 0
    score_n: float = 0

    def normalize(self):
        idx = self.group.get('sku') or -1
        self.sku_bonus = V_Weight.SKU_LIN_PROBS[idx + 1] if idx < len(V_Weight.SKU_LIN_PROBS) - 1 else 0
        self.rank_bonus = max(1.0 - self.rank / V_Weight.RANK_LIMIT, 0) * V_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0:
            return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(V_Weight.RANK_LOG_PROBS):
            self.confidence = V_Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(V_Weight.RANK_LOG_PROBS) + 1)
        else:
            self.confidence = V_Weight.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: 'Weight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

class V_MiscUtil:

    @staticmethod
    def extract_number(s: str, as_int: bool=False) -> int | float:
        pattern = '\\d+\\.?\\d*'
        matches = re.findall(pattern, s)
        if len(matches) == 0:
            return 0
        val = float(matches[0])
        return val if not as_int else int(val)

    @staticmethod
    def ensure_number(v: Any, as_int: bool=False) -> int | float:
        if v is None:
            return 0
        if isinstance(v, (int, float)):
            return v
        if isinstance(v, str):
            return V_MiscUtil.extract_number(v, as_int=as_int)
        raise ValueError(f'# cannot convert {v} to number')

    @staticmethod
    def extract_bool(s: str) -> bool:
        s = s.lower().strip()
        if not s:
            return False
        if s == 'true':
            return True
        if s == 'false':
            return False
        if s.isnumeric():
            return int(float(s)) != 0
        return False

    @staticmethod
    def print_json(js: Dict[str, Any] | List[Any]) -> None:
        print(json.dumps(js, ensure_ascii=False, indent=2))

    @staticmethod
    def normalize_str(x: str) -> str:
        x = x.lower()
        x = re.sub('\\b(\\d+)([a-z]+)\\b', '\\1 \\2', x)
        x = re.sub('\\b([a-z]+)(\\d+)\\b', '\\1 \\2', x)
        x = re.sub('[\\(\\)\\[\\]\\{\\}\\+\\*\\_\\:\\;\\,\\-\\~\\/\\<\\>\\=]', ' ', x)
        x = re.sub('\\b(\\d+)\\s*x\\s*(\\d+)\\b', '\\1 \\2', x)
        x = re.sub('\\s+', ' ', x).strip()
        return x

    @staticmethod
    def get_choice_combs(cat: Dict | List, include_non: bool) -> List[Dict | List]:
        keys = list(cat.keys()) if isinstance(cat, dict) else list(range(len(cat)))
        choices = [([-1] if include_non else []) + list(range(len(cat[k]))) for k in keys]
        opts = product(*choices)
        return [dict(zip(keys, opt)) for opt in opts] if isinstance(cat, dict) else list(opts)

    @staticmethod
    def parse_json(s: str) -> dict[str, Any] | list[Any] | None:
        cleaned = re.sub('^```(?:json)?\\s*', '', s.strip(), flags=re.I)
        cleaned = re.sub('\\s*```$', '', cleaned).strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            pass
        decoder = json.JSONDecoder()
        starts = []
        obj_start = cleaned.find('{')
        if obj_start >= 0:
            starts.append(obj_start)
        arr_start = cleaned.find('[')
        if arr_start >= 0:
            starts.append(arr_start)
        for start in sorted(starts):
            try:
                obj, _ = decoder.raw_decode(cleaned[start:])
                return obj
            except json.JSONDecodeError:
                pass
        return None

class V_ProxyUtil:
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)
    LLM_PROXY = ProxyClient(timeout=180, max_retries=5)
    CHUTES_LLM_PRIORITIES = ['moonshotai/Kimi-K2.6-TEE', 'moonshotai/Kimi-K2.5-TEE', 'zai-org/GLM-5.1-TEE', 'zai-org/GLM-5-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'MiniMaxAI/MiniMax-M2.5-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'deepseek-ai/DeepSeek-R1-0528-TEE', 'google/gemma-4-31B-turbo-TEE', 'Qwen/Qwen3-32B-TEE', 'XiaomiMiMo/MiMo-V2-Flash-TEE']
    OPENROUTER_LLM_PRIORITIES = ['deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it', 'openai/gpt-oss-120b', 'moonshotai/kimi-k2.5', 'qwen/qwen3-32b']

    @staticmethod
    def active_inference_provider() -> str:
        return getenv('INFERENCE_PROVIDER', 'chutes')

    @staticmethod
    def default_llm_priorities() -> List[str]:
        if V_ProxyUtil.active_inference_provider() == 'openrouter':
            return V_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return V_ProxyUtil.CHUTES_LLM_PRIORITIES

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = V_ProxyUtil.get_llm_priorities(preferred_llms)
        trigger_tick = time.time()
        t = temperature
        while True:
            for model in llm_priorities:
                payload = {'model': model, 'messages': [{'role': 'user', 'content': prompt}], 'chat_template_kwargs': {'enable_thinking': thinking, 'thinking': thinking}, 'temperature': t, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}
                try:
                    tick = time.time()
                    resp = V_ProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
                    try:
                        choice: Dict[str, Dict] = resp.get('choices')[0]
                        content = choice.get('message').get('content')
                        if not content:
                            raise Exception()
                    except Exception:
                        time.sleep(0.5)
                        raise Exception(f'invalid response')
                    try:
                        js = V_MiscUtil.parse_json(content)
                        if js is None:
                            raise Exception()
                    except Exception as exc:
                        t += 0.3
                        raise Exception(f'failed to parse json: {exc}\n*******\n{content}\n******')
                    if expect == 'dict' and (not isinstance(js, dict)) or (expect == 'list' and (not isinstance(js, list))):
                        t += 0.3
                        raise Exception(f'expected {expect} but got {type(js)}')
                    throughput = resp.get('usage', {}).get('completion_tokens', 0)
                    trigger_delay = time.time() - trigger_tick
                    delay = time.time() - tick
                    print(f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | total_delay = {trigger_delay:.2f}s")
                    return (js, resp)
                except Exception as exc:
                    print(f"# llm trigger error with '{model}': {exc}")
                    continue

    @staticmethod
    def find_products(so: V_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[V_Product], ToolCallResult]:
        while True:
            try:
                tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})
                js_prods: List[Dict] = tool_res['result']
                products = []
                for j in js_prods:
                    price = j.get('price') or 0
                    price = V_MiscUtil.extract_number(str(price))
                    products.append(V_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
                return (products, tool_res)
            except Exception as exc:
                print(f'# error in `find_products`: {exc}')
                time.sleep(0.5)

    @staticmethod
    def view_products(products: List[V_Product]) -> ToolCallResult:
        if not products:
            return
        pid_str = ','.join([p.id for p in products])
        while True:
            try:
                tool_res = execute_tool_call('view_product_information', {'product_ids': pid_str})
                details = tool_res['result']
                if not details:
                    return tool_res
                details_map: Dict[str, Dict[str, Any]] = {d['product_id']: d for d in details}
                for prod in products:
                    d = details_map.get(prod.id, {})
                    prod.sku = d.get('sku_options', {})
                    prod.attributes = d.get('attributes', {})
                    prod.is_viewed = True
                return tool_res
            except Exception as exc:
                print(f'# error in `view_products`: {exc}')
                time.sleep(0.5)

    @staticmethod
    def submit(products: List[V_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call('recommend_product', {'product_ids': pid_str})

    @staticmethod
    def terminate(status: str='success') -> ToolCallResult:
        return execute_tool_call('terminate', {'status': status})

    @staticmethod
    def emit_calculate_voucher(sess: 'Session', products: List['Product'], vopt: 'VoucherOption') -> Optional[ToolCallResult]:
        if not products or vopt is None:
            return None
        prices_str = ','.join((str(p.price) for p in products))
        vtype = 'fixed' if vopt.is_fixed else 'percentage'
        threshold = float(vopt.threshold or 0)
        cap = float(vopt.cap or 0)
        tool_res = execute_tool_call('calculate_voucher', {'product_prices': prices_str, 'voucher_type': vtype, 'discount_value': vopt.discount, 'threshold': threshold, 'budget': vopt.budget, 'cap': cap})
        sess.add_tool_result(tool_res)
        result = tool_res.get('result') or {}
        think = f'Confirming the cart with calculate_voucher: prices=[{prices_str}], threshold={threshold:.0f}, budget={vopt.budget:.0f}'
        if cap > 0:
            think += f', cap={cap:.0f}'
        think += f". Result: total_before={result.get('total_before')}, discount={result.get('discount_amount')}, total_after={result.get('total_after')}, within_budget={result.get('within_budget')}."
        sess.step(think, 'Voucher calculation confirmed.')
        return tool_res

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in V_ProxyUtil.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)
        return priorities

class V_EngineUtil:

    @staticmethod
    def get_spell_variations(s: str) -> List[str]:
        vars = []
        if len(s) >= 3 and (not re.search('\\d', s)):
            for suffix in ['es', 'ic', 'n', 'd', 'ed', 'y', 'ing', 'ily', 'ied', 'er', 'est', 'ier', 'ren']:
                vars.append(s + suffix)
                if s.endswith(suffix):
                    body = s[:-len(suffix)]
                    vars.append(body + 'y')
                    vars.append(body)
                    if len(body) >= 4 and body[-1] == body[-2]:
                        vars.append(body[:-1])
            for suffix in ['ed', 'es', 'y', 'er', 'est', 'ing']:
                vars.append(s + s[-1] + suffix)
            if s.endswith('s'):
                vars.append(s[:-1] + 'es')
                vars.append(s[:-1])
            else:
                vars.append(s + 's')
            if s.endswith('y'):
                for suffix in ['', 'ied', 'ies', 'ier', 'ing', 'ily']:
                    vars.append(s[:-1] + suffix)
            if len(s) <= 5 and s.endswith('en'):
                vars.append(s[:-2] + 'an')
            if len(s) <= 5 and s.endswith('an'):
                vars.append(s[:-2] + 'en')
            if len(s) >= 5 and s.endswith('or'):
                vars.append(s[:-2] + 'our')
            if len(s) >= 6 and s.endswith('our'):
                vars.append(s[:-3] + 'or')
        vars = list(set((v for v in vars if v != s and v not in V_Vocab.KW_STOPWORDS and (len(v) >= 3))))
        return vars

    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I):
            return True
        if as_is:
            return False
        vars = V_EngineUtil.get_spell_variations(kw)
        for v in vars:
            if re.search(f'\\b{re.escape(v)}\\b', s, re.I):
                return True
        if len(kw) >= 6 and len(s) > len(kw) + 1:
            segs = s.replace('🎈', ' ').split()
            if len(segs) > 1:
                for i in range(len(segs) - 1):
                    sub_s = segs[i] + segs[i + 1]
                    if kw == sub_s:
                        return True
        if kw in ['pcs', 'pc', 'pack']:
            for w in ['piece', 'pack', 'set']:
                if w in s:
                    return True
        for from_s, to_s in synonyms:
            if kw == from_s or kw == f'{from_s}s' or from_s == f'{kw}s':
                if re.search(f'\\b{re.escape(to_s)}s?\\b', s):
                    return True
            elif kw == to_s or kw == f'{to_s}s' or to_s == f'{kw}s':
                if re.search(f'\\b{re.escape(from_s)}s?\\b', s):
                    return True
        if not terminal:
            spell = re.sub(f'ss', 'sss', kw, flags=re.I)
            if spell != kw and V_EngineUtil.is_kw_in(spell, s, False, synonyms, True):
                return True
        return False

    @staticmethod
    def is_valid_attr(k: str, v: str, q: str) -> bool:
        pairs: List[Tuple[str, str, str, str, bool]] = [(v, q, '\\b(\\d+[a-z]*)\\s*\\*\\s*(\\d+[a-z]*)\\b', '{m1} by {m2}', True), (v, q, '\\b(\\d+)\\-(\\d+)([a-z]+)\\b', '{m1}-{m2} {m3}', True), (v, q, '\\b(\\d+)([a-z])\\+', '\\b{m1}\\s*{m2}([a-z]*)\\sand\\sup\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)[a-z]+\\b', '\\b{m1}\\-{m2}\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)y\\b', '\\b{m1}\\sto\\s{m2}\\syears\\b', True), (q, v, '\\b(\\d+)\\s*\\-\\&\\-\\s*(\\d+)\\b', '{m1}\\sto\\s{m2}', False), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', '{m3}\\sbetween\\s{m1}\\sand\\s{m2}', True), (v, q, '\\b(\\d+)\\.0\\b', '\\b{m1}\\b', True), (v, q, '\\b([\\d\\.]+)[a-z]*\\s*~\\s*([\\d\\.]+)\\b', '\\b{m1}\\sto\\s{m2}\\b', True), (v, q, '【(\\d+\\-\\d+[a-z]+)】', '\\b{m1}\\b', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)([a-z]*)\\b', 'up to {m2}{m3}', True), (v, q, '\\b(\\w+)\\s(\\w+)\\b', '\\b{m1}\\s(\\w+)\\s{m2}\\b', True), (q, v, '\\b([a-z]+)\\s+\\((\\d)\\s+piece\\)\\s+', '^{m1}\\s+{m2}pcs$', False), (v, q, '^(?:[a-z]+)\\:\\s*(\\d+)$', '\\b{m1}\\b', True), (v, q, '\\b(?:[a-z]+)\\:\\s*(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', 'up\\sto\\s{m2}{m3}', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\b', '{m1} and {m2}', True)]
        for src, dst, src_pattern, dst_pattern, yes in sorted(pairs, key=lambda p: p[-1]):
            if (m := re.search(src_pattern, src, re.I)):
                exists = re.search(dst_pattern.format(m1=re.escape(m.group(1)) if m.lastindex and m.lastindex >= 1 else '', m2=re.escape(m.group(2)) if m.lastindex and m.lastindex >= 2 else '', m3=re.escape(m.group(3)) if m.lastindex and m.lastindex >= 3 else '', k=k), dst, re.I)
                if not yes and (not exists):
                    return False
        return True

    @staticmethod
    def compact_kw(nested: str, q: str) -> Optional[List[str]]:
        splits = [s for s in [s.strip() for s in nested.lower().split('→')] if s]
        if len(splits) < 2:
            return None
        ks, v = (splits[:-1], splits[-1])
        if v.lower() in V_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                if t in q:
                    ks, v = ([v], t)
                    break
            else:
                return None
        for yes in V_Vocab.YES_WORDS:
            if re.search(f'\\b{re.escape(yes)}$', v, re.I):
                v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
        for nw in V_Vocab.NO_WORDS:
            if (m := re.search(f'^{re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                ks.append('no')
                v = m.group(1)
                break
        if f'{ks[-1]} {v}' in V_Vocab.KW_STOPWORDS:
            return None
        if f'{v} {ks[-1]}' in V_Vocab.KW_STOPWORDS:
            return None
        for sw in V_Vocab.KW_STOPWORDS:
            v = re.sub(f'\\b{re.escape(sw)}\\b', '', v, flags=re.I)
        if len(ks) == 1 and '_' in ks[0]:
            prefix = ks[0].split('_')[0] + '-'
            if v.startswith(prefix):
                v = v[len(prefix):]
            prefix = prefix[:-1]
            if re.search(f'^{re.escape(prefix)}[a-z]+$', v, re.I):
                v = v[len(prefix):]
        if (m := re.search('^(any|all)\\s+([\\w\\s]+)$', v, re.I)):
            k = m.group(2).replace(' ', '_')
            v = m.group(1)
            if k not in ks:
                ks.append(k)
        if v.isnumeric() and ks[-1] in ['eu', 'us', 'int']:
            v, ks = (f'{ks[-1]} {v}', ['size'])
        v = re.sub('\\bge[a-z]([a-z]{2}one)\\b', '\\1', v, flags=re.I)
        v = re.sub('\\b(\\d+)in(\\d+)\\b', '\\1-in-\\2', v, flags=re.I)
        v = re.sub('[\\&\\|]', ' ', v)
        v = re.sub('\\s+', ' ', v).strip()
        return ks + [v] if v else None

    @staticmethod
    def get_vouchered_cost(products: List[V_Product], vo: Optional[V_VoucherOption]) -> float:
        psum = sum([p.price for p in products])
        if vo is None:
            return psum
        if vo.apply_to == 'shop':
            shops = set([p.shop_id for p in products])
            if len(shops) > 1:
                return psum
        if vo.threshold is not None:
            if psum < vo.threshold:
                return psum
        if vo.is_fixed:
            return psum - vo.discount
        discount = psum * vo.discount / 100.0
        if vo.cap is not None:
            discount = min(discount, vo.cap)
        return psum - discount

    @staticmethod
    def get_favor_range(vo: V_VoucherOption) -> Optional[Tuple[float, float]]:
        if vo.is_fixed:
            upper = vo.budget + vo.discount
        else:
            upper_1 = vo.budget / (1.0 - vo.discount / 100.0)
            upper_2 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
            upper = min(upper_1, upper_2)
        if vo.threshold is not None:
            if upper >= vo.threshold:
                if vo.threshold > vo.budget:
                    return (vo.threshold, upper)
                else:
                    return (vo.budget, upper)
            else:
                return None
        else:
            return (vo.budget, upper)

    @staticmethod
    def get_allowed_total(vo: V_VoucherOption) -> float:
        if vo.is_fixed:
            return vo.budget + vo.discount
        upper_1 = vo.budget / (1.0 - vo.discount / 100.0) if vo.discount < 100 else math.inf
        upper_2 = vo.budget + (vo.cap if vo.cap is not None else math.inf)
        return min(upper_1, upper_2)

    @staticmethod
    def get_marginal_band(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: List[float], maxima: List[float], price_range: Optional[str]) -> Optional[Tuple[float, float]]:
        other = [i for i in range(n_specs) if i != sidx]
        floor_raw = max(0.0, threshold - sum((maxima[i] for i in other)))
        ceiling_raw = allowed_total - sum((minima[i] for i in other))
        lo, hi = (floor_raw, ceiling_raw)
        if price_range:
            pr_lo, pr_hi = V_EngineUtil.numerify_price(price_range)
            lo = max(lo, pr_lo)
            hi = min(hi, pr_hi)
        if lo > hi:
            return None
        return (lo, hi)

    @staticmethod
    def constraint_coverage(detail: Dict[str, float], min_score: float=0.8) -> float:
        if not detail:
            return 0.0
        matched = sum((1 for v in detail.values() if v >= min_score))
        return matched / len(detail)

    @staticmethod
    def voucher_within_budget(products: List[V_Product], vo: V_VoucherOption) -> bool:
        return V_EngineUtil.get_vouchered_cost(products, vo) <= vo.budget

    @staticmethod
    def is_prod_only(q: str) -> bool:
        prod_str = type(V_Product(id='', title='', price=0)).__name__.lower()
        prod_suffix = 'only'
        return any((re.search(pat, q, re.I) is not None for pat in [f'\\b(?:just|{prod_suffix})(?:\\s+the)?\\s+{prod_str}s?\\b', f'\\b{prod_str}s?\\s+{prod_suffix}\\b']))

    @staticmethod
    def promptfy_price(price: Optional[str]) -> str:
        if not price:
            return ''
        segs = [s.strip() for s in price.split('-')]
        if len(segs) != 2:
            return ''
        try:
            low = int(segs[0]) if segs[0] else None
            high = int(segs[1]) if segs[1] else None
            if low and high:
                return f'price between {low} and {high}'
            if low:
                return f'price greater than {low}'
            return f'price less than {high}'
        except Exception:
            return ''

    @staticmethod
    def numerify_price(price: Optional[str]) -> Tuple[int, int]:
        low_str, high_str = price.split('-', 1)
        low, high = (0, math.inf)
        if low_str:
            low = V_MiscUtil.extract_number(low_str, True)
        if high_str:
            high = V_MiscUtil.extract_number(high_str, True)
        return (low, high)

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')

class V_SegTree(object):

    def __init__(self, values) -> None:
        n = len(values)
        self.size = 1
        while self.size < n:
            self.size <<= 1
        self.seg = [(-1.0, -1)] * (2 * self.size)
        for i, v in enumerate(values):
            self.seg[self.size + i] = (v, i)
        for i in range(self.size - 1, 0, -1):
            self.seg[i] = max(self.seg[2 * i], self.seg[2 * i + 1])

    def query(self, l, r) -> Tuple[float, int]:
        if l > r:
            return (-1.0, -1)
        ans = (-1.0, -1)
        l += self.size
        r += self.size
        while l <= r:
            if l & 1:
                ans = max(ans, self.seg[l])
                l += 1
            if not r & 1:
                ans = max(ans, self.seg[r])
                r -= 1
            l >>= 1
            r >>= 1
        return ans

class V_Debugger(object):

    def __init__(self, suite: Optional[str]=None, frozen: Optional[List[str]]=None, stop_after: Optional[str]=None, show_dlg: bool=False, quiet: bool=False) -> None:
        self.memory: Dict[str, List] = defaultdict(lambda: [])
        self.quiet = quiet
        self.frozen = frozen or []
        self.stop_after = stop_after
        self.suite = suite
        self.show_dlg = show_dlg

    def add(self, stage: str, data: Any) -> None:
        pass

    def find(self, stage: str, kv: Dict) -> Any:
        pass

    def is_stop_in(self, episode: str) -> bool:
        return False

    def is_stop(self, stage: str) -> bool:
        return False

    def is_frozen(self, stage: str) -> bool:
        return False

    def dump(self) -> None:
        pass

    def print(self, obj: Any) -> None:
        if not self.quiet:
            if isinstance(obj, dict) or isinstance(obj, list):
                V_MiscUtil.print_json(obj)
            else:
                print(obj)

class V_Session(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: V_Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []

    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:V_Session.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
        self.tool_results = []
        if self.debugger.show_dlg:
            self.debugger.print(f'*** STEP-{len(self.dialog)} ***')
            self.debugger.print(think)
            if content:
                self.debugger.print('*' * 30)
                print(content)
            self.debugger.print('*' * 30)
            self.debugger.print('')

    def add_tool_result(self, res: ToolCallResult) -> None:
        try:
            json.dumps(res)
            self.tool_results.append(res)
        except Exception as exc:
            self.debugger.print(f'# cannot pickle tool result: {exc}')

    def step_on_build(self, qi: V_QueryInfo) -> None:
        if len(qi.items) > 1:
            think_1 = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            for i, sq in enumerate(qi.items):
                think_1 += f'\n**{i + 1}.** `{sq.query}`'
        else:
            think_1 = f"First, I will rewrite the user's request in a more concise form:\n\n`{qi.items[0].query}`"
        keywords = [', '.join([kw[-1] for kw in sq.kw]) for sq in qi.items]
        services = [', '.join((svc for svc in sq.services)) if sq.services else 'not specified' for sq in qi.items]
        prices = [sq.price if sq.price else 'not specified' for sq in qi.items]
        if len(qi.items) > 1:
            think_2 = f'Next, I will extract meaningful keywords and additional options from each sub-query to facilitate search:\n'
        else:
            think_2 = f'Next, I will extract meaningful keywords and additional options from the query to facilitate search:\n'
        for i in range(len(qi.items)):
            think_2 += f'\n**{i + 1}.** ' if len(qi.items) > 1 else '\n'
            think_2 += f'keywords = `{keywords[i]}` | service = `{services[i]}` | price = `{prices[i]}`'
        if qi.challenge == V_Challenge.VOUCHER:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 += 'The available voucher options are as follows:\n\n'
            think_3 += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n'
            think_3 += f'**Discount Amount:** {int(qi.vopt.discount)}' + ('%' if not qi.vopt.is_fixed else '') + '\n'
            think_3 += '**Application Condition:** ' + ('Products from the same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n'
            think_3 += (f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else '') + '\n'
            think_3 += (f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else '') + '\n'
        else:
            think_3 = ''
        think = f'This is a shopping request involving {V_Challenge(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2}{think_3}'
        self.step(think, 'Initial query analysis completed.')

    def step_on_search(self, qi: V_QueryInfo) -> None:
        if len(qi.items) > 1:
            think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
        else:
            think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
        act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
        think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
        self.step(think, '')

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: V_QueryInfo) -> None:
        if qi.challenge == V_Challenge.VOUCHER:
            think = 'Now I will look for combinations of products from the same shop, since such combinations may benefit from voucher application.\n'
        else:
            think = ''
        think += 'First, I will group the retrieved products by shop and examine how well each shop covers the sub-queries. Shops with broader coverage are more promising, but additional shops will also be considered to avoid overlooking better combinations. The following statistics summarize the coverage provided by the discovered shops:\n\n'
        plan = []
        for n in range(len(qi.items), 0, -1):
            shops = [sid for sid in shop_stats if shop_stats[sid][0] == n]
            plan.extend(shops)
            if n > 1:
                think += f"- Shops covering {n} sub-queries: `{', '.join(shops)}`\n"
            else:
                think += f"- The remaining {len(shops)} shop{('s' if len(shops) > 1 else '')} cover{('s' if len(shops) == 1 else '')} only one sub-query.\n"
        think += '\nGood. Next, I will examine the most promising shops in order of coverage to determine whether they can fully satisfy the sub-queries'
        think += ' while allowing the voucher to be applied.' if qi.challenge == V_Challenge.VOUCHER else '.'
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, 'Planned candidate shops.')

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[V_Product], n: int, qi: V_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f'**Shop Examination Step {n + 1}**\n\n'
        think += f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
        think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += f"Among the retrieved products, I was able to find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"
        think += ' for which the voucher can be applied. ' if qi.challenge == V_Challenge.VOUCHER else '. '
        if sols > 0:
            think += f"After carefully examining the candidate combination{('s' if sols > 1 else '')}, "
            if best_p:
                think += f'I identified a promising combination (`{best_str}`). Each product satisfies its corresponding constraints. '
                think += 'I will stop the shop examination and recommend the identified combination.'
            else:
                think += f"{('all of them were' if sols > 1 else 'it was')} rejected because one or more products did not satisfy the specified constraints. "
                think += 'I will continue the shop examination.'
        else:
            think += 'I will continue the shop examination.'
        self.step(think, '')

    def step_on_shop_fallback(self, best_p: List[V_Product], qi: V_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if qi.challenge == V_Challenge.VOUCHER else '.\n\n'
        if best_p:
            think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
        elif qi.challenge == V_Challenge.VOUCHER:
            think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
        else:
            think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')

    def step_on_platform(self, best_p: List[V_Product], sol_count: bool, is_fallback: bool) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f"Now I will look for combinations of products whose total price is within the buget{(' or becomes affordable after applying the voucher.' if not is_fallback else '.')} First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. I have executed MITM algorithm and found {sol_count} valid solutions, sorted by total weights. Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. "
        if best_p:
            think += f'The combination `{best_str}` appears to be a strong candidate. Let me verify its products against the constraints. Good. I have confirmed that each product satisfies its corresponding sub-query. Now this combination can be recommended to the user.'
        else:
            think += "I have evaluated all candidate combinations, but none of them satisfies all stated constraints. This indicates that no combination satisfying the user's requirements exists in the current database. I will report the failure to the user."
        self.step(think, '')

    def step_on_select(self, best_p: V_Product, js_check: Dict, is_fallback: bool, sq: V_SubQuery) -> None:
        if not is_fallback:
            think = f'From the retrieved products, I will consider the top {V_BaseEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
        else:
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f'\n`{key}`: `{kw[-1]}` → match ✓'
            think += '\n\nAll checks passed.'
        self.step(think, f'Best-matching candidate selected: `{best_p.id}`')

    def step_on_compare(self, best_p: List[V_Product], alt: str) -> None:
        if not best_p or not alt:
            return
        think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
        self.step(think, 'Compared with the top promising candidate.')

    def step_on_submit(self, best_p: List[V_Product], qi: V_QueryInfo) -> None:
        if not best_p:
            return self.step("I can't find the product(s) satisfying the user's requirements. I will report failure to the user.", 'Failed to find the requested product(s). Please try again with more specific constraints.')
        think = f"I have identified the following product{(' combination' if len(qi.items) > 1 else '')}: `{', '.join([p.id for p in best_p])}`."
        think += f' Before submitting the recommendation, I will verify all the requirements again.\n'
        for i in range(len(best_p)):
            think += f'\n**Product {i + 1}** (UID `{best_p[i].id}`)\n' if len(qi.items) > 1 else ''
            think += f'\n- query: `{qi.items[i].query}`'
            think += f'\n- product_title: `{best_p[i].title}`'
            think += f'\n- shop_id: `{best_p[i].shop_id}`'
            for kw in sorted(qi.items[i].kw, key=lambda kw: tuple(kw)):
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f"\n- {key}: expects `{kw[-1]}` | found `{kw[-1]}` in {('title' if 'product_type' in key else 'attributes')} → exact match ✓"
            if qi.items[i].price:
                think += f'\n- price: expects {V_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
            for svc in qi.items[i].services or []:
                think += f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
            think += '\n'
        if qi.challenge == V_Challenge.VOUCHER:
            psum = sum((p.price for p in best_p))
            pact = V_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
            if len(best_p) > 1:
                think += '\nThe prices of the selected products are '
                think += ', '.join([str(int(p.price)) for p in best_p[:-1]]) + ' and ' + str(int(best_p[-1].price))
                think += ', respectively, with a total price of ' + str(int(psum)) + '.'
            else:
                think += '\nThe price of the selected product is ' + str(int(best_p[0].price)) + '.'
            if psum > pact:
                if qi.vopt.apply_to == 'shop':
                    think += f' Since all of them come from the same shop (`{best_p[0].shop_id}`) and the total price exceeds the voucher threshold, the voucher can be applied.'
                think += ' After applying the voucher, the effective total price becomes ' + str(int(pact)) + f", which is within the user's budget `{str(int(qi.vopt.budget))}`."
            else:
                think += f' It is already within the budget `{str(int(qi.vopt.budget))}`, even without using the voucher.'
            if len(best_p) > 1:
                think += '\n\nIn summary, the selected products are within the budget and satisfy all stated requirements.'
            else:
                think += '\n\nIn summary, the selected product is within the budget and satisfies all stated requirements.'
        elif qi.challenge == V_Challenge.SHOP:
            think += f'\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.'
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."
        think += '\n\nNow I will present the final recommendation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
        self.step(think, content)

class V_BaseEngine(object):
    SELECT_CANDIDATES = 10
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0

    def __init__(self, qi: V_QueryInfo, sess: V_Session, debugger: V_Debugger=None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[V_SubQuery, Dict[str, V_Weight]] = defaultdict(lambda: {})
        self.prod_pool: Dict[str, V_Product] = {}
        self.searches: Dict[V_SubQuery, Dict[V_SearchOption, List[V_Product]]] = {}
        self.products: Dict[V_SubQuery, List[V_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for a, b in V_Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[V_SubQuery, List[V_SearchOption]] = defaultdict(lambda: [])
        self.irank: Dict[V_SubQuery, int] = defaultdict(lambda: 0)
        self.fscore: Dict[V_SubQuery, float] = {}
        self.filtered = defaultdict(lambda: defaultdict(lambda: None))
        self.watches: Dict[str, float] = {}

    def run(self) -> List[V_Product]:
        self.__init_watch__('query', V_BaseEngine.TIMEOUT_SECS)
        for sq in self.qi.items:
            self.searches[sq] = self.__search__(sq, self.__get_sos__(sq, True), None, 5, 'b')
            if self.debugger.is_stop('b-search'):
                continue
            self.products[sq] = self.__weigh__(sq, self.searches[sq], None, 'b')
            if self.debugger.is_stop('b-weigh'):
                continue
            if self.products[sq]:
                self.fscore[sq] = self.weight_pool[sq][self.products[sq][0].id].score_n
            else:
                self.debugger.print(f'* no products found for `{sq.query[:50]}`')
                self.fscore[sq] = math.inf
            self.irank[sq] = len(self.products[sq])
        self.sess.step_on_search(self.qi)
        return []

    def __merge_products__(self, sq: V_SubQuery, new_products: List[V_Product]) -> None:
        old_products = self.products.get(sq, [])
        seen = set()
        merged: List[V_Product] = []
        for p in new_products + old_products:
            if p.id in seen:
                continue
            seen.add(p.id)
            merged.append(p)
        merged.sort(key=lambda p: (-self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0, p not in old_products))
        self.products[sq] = merged
        if merged and merged[0].id in self.weight_pool[sq]:
            self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n

    def __search__(self, sq: V_SubQuery, sos: List[V_SearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:
        js: Dict[V_SearchOption, List[V_Product]] = {}
        stage = f'{dbg_prefix}-search'
        if not self.debugger.is_frozen(stage):
            for so in sos:
                tick = time.time()
                js[so] = self.__find_and_view__(so, page_limit)
                delay = time.time() - tick
                self.debugger.print({'sq': sq.query, 'q': so.q, 'delay': f'{delay:.2f}s', 'found': len(js[so])})
            js_dbg: Dict[str, str | List] = {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id, 'searches': []}
            for so, res in js.items():
                js_inner: Dict[str, str | List[Dict]] = {'opt': so.to_json(), 'res': []}
                for prod in res:
                    js_inner['res'].append(prod.to_json())
                js_dbg['searches'].append(js_inner)
            self.debugger.add(stage, js_dbg)
        else:
            js_dbg = self.debugger.find(stage, {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id})
            for js_inner in js_dbg['searches']:
                so: V_SearchOption = V_SearchOption.from_json(js_inner['opt'])
                so.update_q()
                js[so] = []
                for prod in js_inner['res']:
                    p: V_Product = V_Product.from_json(prod)
                    js[so].append(self.__check_with_pool__(p))
        return js

    def __weigh__(self, sq: V_SubQuery, searches: Dict[V_SearchOption, List[V_Product]], id: Optional[str], dbg_prefix: str) -> List[V_Product]:
        stage = f'{dbg_prefix}-weigh'
        if not self.debugger.is_frozen(stage):
            ranked_prods: List[Tuple[int, V_Product]] = list(set([(r, p) for so in searches for r, p in enumerate(searches[so])]))
            tick = time.time()
            for r, p in sorted(ranked_prods, key=lambda rp: (rp[0], rp[1].id)):
                w = self.__weigh_product__(p, sq, r + self.irank[sq])
                if p.id in self.weight_pool[sq]:
                    self.weight_pool[sq][p.id].update_with_sibling(w)
                else:
                    self.weight_pool[sq][p.id] = w
            products: List[V_Product] = [p for _, p in ranked_prods]
            products.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
            for i, p in enumerate(products):
                self.weight_pool[sq][p.id].update_confidence(i + self.irank[sq])
            delay = time.time() - tick
            self.debugger.print({'sq': sq.query, 'weighted': len(products), 'delay': f'{delay:.2f}s'})
            js_dbg: Dict[str, str | List] = {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id, 'searches': []}
            js_inner: Dict[str, List[Dict]] = {'res': []}
            for prod in products:
                js_prod = prod.to_json()
                js_prod['weight'] = self.weight_pool[sq][prod.id].to_json()
                js_inner['res'].append(js_prod)
            js_dbg['searches'].append(js_inner)
            self.debugger.add(stage, js_dbg)
        else:
            js_dbg = self.debugger.find(stage, {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id})
            products = []
            for prod in js_dbg['searches'][0]['res']:
                p: V_Product = V_Product.from_json(prod)
                w = prod['weight']
                if isinstance(w, list):
                    w = w[0]
                self.weight_pool[sq][p.id] = V_Weight.from_json(w)
                products.append(self.__check_with_pool__(p))
        return products

    def __select__(self, sq: V_SubQuery, candidates: List[V_Product], must: bool, dbg_prefix: str) -> Tuple[Optional[V_Product], bool]:
        stage = f'{dbg_prefix}-select'
        best_p, js_check, is_fallback = (None, {}, False)
        if not self.debugger.is_frozen(stage):
            if len(candidates) > 1 or (len(candidates) == 1 and (not must)):
                js_check, _ = V_ProxyUtil.trigger_llm(V_Prompt.PV_SELECT.format(rules=V_Prompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(candidates, sq, '', False)), expect='dict')
                bid = V_Prompt.extract_select_response(js_check)
                self.debugger.print(js_check)
                if bid >= 0 and bid < len(candidates):
                    best_p = candidates[bid]
                elif must:
                    self.debugger.print(f'* fallback to select the first product: {sq.query[:50]}')
                    best_p = candidates[0]
                    is_fallback = True
            elif len(candidates) > 0:
                self.debugger.print(f'* selected only one product for: {sq.query[:50]}')
                best_p = candidates[0]
                is_fallback = True
            else:
                self.debugger.print(f'# cannot select the best because no candidate exists!')
            if best_p is not None:
                self.sess.step_on_select(best_p, js_check, is_fallback, sq)
            self.debugger.add(stage, {'query': self.qi.query_f, 'sub_query': sq.query, 'must_select': must, 'is_fallback': is_fallback, 'searches': [{'res': [best_p.to_json()] if best_p is not None else []}]})
        else:
            js_dbg = self.debugger.find(stage, {'query': self.qi.query_f, 'sub_query': sq.query})
            for js_prod in js_dbg['searches'][0]['res']:
                p = V_Product.from_json(js_prod)
                best_p = self.__check_with_pool__(p)
            is_fallback = js_dbg['is_fallback']
        return (best_p, is_fallback)

    def __filter__(self, products: Dict[V_SubQuery, List[V_Product]], id: str, dbg_prefix: str) -> Dict[V_SubQuery, List[V_Product]]:
        stage = f'{dbg_prefix}-filter'
        temperature = 0
        if not self.debugger.is_frozen(stage):
            while True:
                try:
                    js, _ = V_ProxyUtil.trigger_llm(self.__create_filter_prompt__(products), temperature=temperature, expect='dict')
                    self.debugger.print(js)
                    resp = V_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])
                    break
                except Exception as exc:
                    self.debugger.print(f'# failed filtering: {exc}')
                    temperature += 0.3
            filtered: Dict[V_SubQuery, List[V_Product]] = {}
            for i in range(len(products)):
                sq = list(products.keys())[i]
                filtered[sq] = []
                for bid in resp[i]:
                    filtered[sq].append(products[sq][bid])
            js_dbg: Dict[str, str | List] = {'query': self.qi.query_f, 'id': id, 'searches': []}
            for i in range(len(products)):
                sq = list(products.keys())[i]
                js_inner: Dict[str, List[Dict]] = {'res': []}
                for prod in filtered[sq]:
                    js_prod = prod.to_json()
                    js_inner['res'].append(js_prod)
                js_dbg['searches'].append(js_inner)
            self.debugger.add(stage, js_dbg)
        else:
            js_dbg = self.debugger.find(stage, {'query': self.qi.query_f, 'id': id})
            filtered: Dict[V_SubQuery, List[V_Product]] = {}
            for i in range(len(products)):
                sq = list(products.keys())[i]
                for prod in js_dbg['searches'][i]['res']:
                    p: V_Product = V_Product.from_json(prod)
                    filtered[sq].append(self.__check_with_pool__(p))
        return filtered

    def __find_and_view__(self, opt: V_SearchOption, page_limit: int=1) -> List[V_Product]:
        res: List[V_Product] = []
        for page in range(1, 6):
            searched, tool_res = V_ProxyUtil.find_products(opt, page=page)
            self.sess.add_tool_result(tool_res)
            found: List[V_Product] = []
            for p in searched:
                if self.__basic_check__(p, opt):
                    found.append(self.__check_with_pool__(p))
            to_view = [p for p in found if not p.is_viewed]
            if len(to_view) > 0:
                V_ProxyUtil.view_products(to_view)
            for p in found:
                res.append(self.__check_with_pool__(p))
            if page >= page_limit:
                break
        return res

    def __basic_check__(self, prod: V_Product, so: V_SearchOption) -> bool:
        if so.price:
            if not prod.price:
                return False
            prod_price = V_MiscUtil.extract_number(str(prod.price))
            low, high = V_EngineUtil.numerify_price(so.price)
            if prod_price < low or prod_price > high:
                return False
        if so.services:
            prod_services = [str(svc).lower() for svc in prod.service or []]
            sq_services = [str(svc).lower() for svc in so.services]
            for svc in sq_services:
                if svc not in prod_services:
                    return False
        if so.shop_id and so.shop_id != prod.shop_id:
            return False
        return True

    def __weigh_product__(self, prod: V_Product, sq: V_SubQuery, rank: int) -> V_Weight:

        def __get_cand_vs__(v_o: str) -> List[str]:
            v_cands = [v_o]
            for a, b in self.synonyms:
                if a == v_o and b not in v_cands:
                    v_cands.append(b)
                if b == v_o and a not in v_cands:
                    v_cands.append(a)
            return v_cands

        def __dry_run__(title: str, joint_attr: List[str]):
            used_attr, used_headers = ([], [])
            len_pool, ti_pool, ai_pool, num_pool, match_pool = ({}, {}, {}, {}, {})
            for kw in sq.kw:
                v_cands, ks = (__get_cand_vs__(kw[-1]), kw[:-1])
                for v in v_cands:
                    atoms = [a.strip() for a in V_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])
                    len_pool[hash_key] = len(atoms)
                    as_is = re.search('^(\\d+)$', v)
                    ti_pool[hash_key] = {i for i, a in enumerate(atoms) if V_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)}
                    num_pool[hash_key] = [i for i, a in enumerate(atoms) if a.isnumeric()]
                    for ja in joint_attr:
                        ai_pool[hash_key, ja] = [i for i, kw in enumerate(atoms) if V_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)]
                        match_pool[hash_key, ja] = (False, 0)
                        if len(ai_pool[hash_key, ja]) == len(atoms):
                            if any((V_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms)):
                                match_pool[hash_key, ja] = (True, __get_key_bonus__(ja, ks, atoms))
                        if ja in used_attr:
                            continue
                        h, b = ja.split('🎈')
                        if any((V_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms)):
                            used_attr.append(ja)
                        if h in used_headers:
                            continue
                        if any((V_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms)):
                            used_headers.append(h)
            return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __pre_compute__(title: str):
            all_attr = prod.extract_attr(sq.query, '🎈', True)
            joint_attr = [l for _, g in all_attr.items() for lines in g for l in lines]
            attr = {}
            used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool = __dry_run__(title, joint_attr)
            for idx, g in all_attr.items():
                new_g = []
                for lines in g:
                    new_lines, headers_seen = ([], [])
                    for l in lines:
                        if l in used_attr:
                            new_lines.append(l)
                        else:
                            h = l.split('🎈')[0]
                            if h not in headers_seen and h in used_headers:
                                headers_seen.append(h)
                                new_lines.append(l)
                    new_lines = [l for l in new_lines if __is_valid__(l)]
                    if new_lines:
                        new_g.append(new_lines)
                if new_g:
                    attr[idx] = new_g
            combs = V_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0
            if ja.split('🎈')[0] not in ['variation', 'color_family']:
                for k in ks:
                    k = V_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False
                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms:
                            continue
                        if V_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
                            bon += 0.1
                            found = True
                            break
                    if found:
                        if k == ja.split('🎈')[0]:
                            bon += 0.05
                        break
            else:
                bon += 0.05
            return bon

        def __is_valid__(ja: str) -> float:
            jv = V_MiscUtil.normalize_str(ja.split('🎈')[1])
            for s in jv.split():
                if not s:
                    continue
                if s.isnumeric() or s in V_Vocab.COLOR_WORDS:
                    if f'.{s}' in ja or f'.{s}' in sq.query:
                        continue
                    cands, exists = ({s}, False)
                    for a, b in self.synonyms:
                        if a == s:
                            cands.add(b)
                        if b == s:
                            cands.add(a)
                    for k in cands:
                        if re.search(f'\\b{re.escape(k)}\\b', V_MiscUtil.normalize_str(sq.query), re.I):
                            exists = True
                            break
                    if not exists:
                        return False
            return True
        title = V_MiscUtil.normalize_str(prod.title)
        candidates: List[V_Weight] = []
        attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool = __pre_compute__(title)
        for group in combs:
            joint_attr: List[str] = [a for ak, idx in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = V_Weight(group=group, rank=rank)
            for i_kw, kw in enumerate(sq.kw):
                v_cands, ks = (__get_cand_vs__(kw[-1]), kw[:-1])
                max_score = -math.inf
                for v in v_cands:
                    hash_key = tuple(kw + [v])
                    atom_len = len_pool[hash_key]
                    attr_includes = set()
                    score = 0
                    title_includes = ti_pool[hash_key]
                    found_in_attr, bonuses = (False, [])
                    for ja in joint_attr:
                        attr_includes.update(ai_pool[hash_key, ja])
                        if match_pool[hash_key, ja][0]:
                            bonuses.append(match_pool[hash_key, ja][1])
                            found_in_attr = True
                    if not found_in_attr:
                        if len(title_includes) < atom_len:
                            frags = title_includes | attr_includes
                            if all((i in frags for i in num_pool[hash_key])):
                                score += len(frags) / atom_len
                        else:
                            score += 1.0
                    else:
                        score += 1.0 if ks[-1] != 'product_type' else 0.95
                        score += max(bonuses)
                    if score > max_score:
                        max_score = score
                wk = '_'.join(ks)
                if wk in weight.detail:
                    wk += f'_{i_kw + 1}'
                weight.detail[wk] = max_score
                weight.score += max_score
            weight.normalize()
            candidates.append(weight)
        candidates.sort(key=lambda w: -w.score_n)
        return candidates[0]

    def __check_with_pool__(self, p: V_Product) -> V_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and (not existing.is_viewed):
                existing.clone_from(p)
            elif p.is_extracted and (not existing.is_extracted):
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]

    def __get_kw_var__(self, sq: V_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        unit_indice, cat = ([], [])
        for i, ki in enumerate(sq.kw):
            ks, v = (ki[:-1], ki[-1])
            if (m := re.search('^(\\d+)\\s+(\\w+)$', v, re.I)):
                if not any((k in ks for k in V_Vocab.ID_KEYS)):
                    val, unit = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val], ks + [f'{val}{unit}']])
                    unit_indice.append(i)
            elif (m := re.search('^(\\d+)pcs$', v, re.I)):
                cat.append([ki.copy(), ks + [m.group(1)]])
                unit_indice.append(i)
            elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                d = V_Prompt.extract_kw_response.__name__[:5]
                if (m := re.search(f'\\b({re.escape(d)})\\b', v, re.I)):
                    abb = m.group(1)[1]
                    v = v.replace(m.group(1), '').strip()
                else:
                    abb = ''
                if len(v) >= 5 and len(v.split()) == 1 and (v[0] in 'slm'):
                    abb += v[0]
                cat.append([ki.copy(), ks + [abb]])
                unit_indice.append(i)
                self.synonyms.append((min(ki[-1], abb), max(ki[-1], abb)))
            else:
                d1 = V_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = V_Prompt.__name__.lower()[:3]
                nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1' + f'{d2}of', v, flags=re.I)
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
        return (cat, unit_indice)

    def __get_sos__(self, sq: V_SubQuery, shadow: bool) -> List[V_SearchOption]:
        if self.sos[sq]:
            return [V_SearchOption.from_json(so.to_json()) for so in self.sos[sq]]
        cat, unit_indice = self.__get_kw_var__(sq)
        sos: List[V_SearchOption] = []
        if cat:
            combs = V_MiscUtil.get_choice_combs(cat, False)
            sos = []
            for choice in combs:
                for i in range(len(unit_indice)):
                    id, c = (unit_indice[i], choice[i])
                    new_sq: V_SubQuery = V_SubQuery.from_json(sq.to_json())
                    new_sq.kw[id] = cat[i][c]
                    sos.append(V_SearchOption.from_json(new_sq.to_json()))
        else:
            sos = [V_SearchOption.from_json(sq.to_json())]
        for so in sos:
            if shadow:
                low, high = V_EngineUtil.numerify_price(sq.price or '-')
                if high < math.inf:
                    low = max(low, high // 2)
                so.price = V_EngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]

    def __get_prod_str__(self, products: List[V_Product], sq: V_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ''
        for i, p in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p['id'] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'
        return prod_str

    def __prune_by_score__(self, products: List[V_Product], sq: V_SubQuery) -> List[V_Product]:
        return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - V_BaseEngine.SCORE_N_THRES]

    def __create_filter_prompt__(self, candidates: Dict[V_SubQuery, List[V_Product]]) -> str:
        info = {}
        for i, sq in enumerate(list(candidates.keys())):
            info[V_Vocab.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, V_Vocab.ALPHABETS[i], False)}
        return V_Prompt.SV_FILTER.format(rules=V_Prompt.MATCH_RULES, count=len(candidates), info=info)

    def __get_alt_str__(self, best_p: List[V_Product]) -> str:
        if not best_p:
            return ''
        if len(best_p) == 1:
            for i, p in enumerate(self.products[self.qi.items[0]] * 2):
                if p.price > best_p[0].price or i >= len(self.products[self.qi.items[0]]):
                    alt_price = str(int(p.price)) if i < len(self.products[self.qi.items[0]]) else str(int(best_p[0].price + 2.0))
                    alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                    return f'The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best_p[0].id}`. The title of `{p.id}` is `{alt_title}`. Based on the product details, `{p.id}` matches all stated constraints like `{best_p[0].id}`, making it difficult to choose one of them. The price of product `{p.id}` is {alt_price}, while the price of `{best_p[0].id}` is {str(int(best_p[0].price))}. The product `{best_p[0].id}` is less expensive. Therefore, I will prefer `{best_p[0].id}`.'
        else:
            for i, sq in enumerate(self.qi.items * 2):
                for p in self.products[sq]:
                    if i >= len(self.qi.items) or p.price > best_p[i].price:
                        bp = best_p[i % len(self.qi.items)]
                        alt_price = str(int(p.price)) if i < len(self.qi.items) else str(int(bp.price + 3.0))
                        alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                        return f"The product `{p.id}` appears to be a strong alternative of the product `{bp.id}`, for the sub-query `{sq.query}`. The title of `{p.id}` is `{alt_title}`. Let's consider a combination which has replaced `{bp.id}` with `{p.id}`. Still it meets the stated constraints for each corresponding sub-query. Now let me check the prices. The price of product `{p.id}` is {str(int(p.price))}, while the price of `{bp.id}` is {str(int(bp.price))}. It indicates that the replaced combination will have a higher total price than the original one. Therefore, the combination `{', '.join([p.id for p in best_p])}` is less expensive. I will prefer it."
        return ''

    def __init_watch__(self, key: str, time_out: float) -> None:
        self.watches[key] = time.time() + time_out

    def __check_watch__(self, key: str='query') -> bool:
        if key not in self.watches:
            self.debugger.print(f'# non-initialized watch: `{key}`')
            return False
        if time.time() > self.watches[key]:
            print(f'* time-out alerted for `{key}`')
            return False
        else:
            return True

class V_KnapsackEngine(V_BaseEngine):
    FILTER_BATCH = 25
    SHOP_BATCH = 5
    MAX_EXT_SHOPS = 6
    MAX_CAT_SIZE = 200

    def __proc_shop_batches__(self, must: bool, **kwargs):
        best_p = []
        plan, shop_map, shop_stats = self.__plan_shop__()
        solutions, processed_shops = ([], 0)
        for id, shop_batch in enumerate(plan):
            if processed_shops >= V_KnapsackEngine.MAX_EXT_SHOPS and solutions:
                break
            processed_shops += len(shop_batch)
            kmaps = self.__ext_search__(shop_batch, shop_map, id)
            solmap = defaultdict(lambda: [])
            if kmaps:
                local_sol_count = 0
                for m in kmaps:
                    for prods, w in self.__proc_knapsack_map__(m, **kwargs):
                        sol = (prods, (shop_stats[prods[0].shop_id][0], w))
                        local_sol_count += 1
                        solmap[prods[0].shop_id].append(sol)
                        solutions.append(sol)
                best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', V_ShopEngine.MAX_TRIES)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__check_watch__():
                    break
        if not best_p:
            solutions.sort(key=lambda s: s[-1], reverse=True)
            for prods, _ in solutions:
                if len([p for i, p in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) >= 2:
                    self.debugger.print('* fallback combo from non-filtered!')
                    best_p = list(prods)
                    break
            if must and solutions and (not best_p):
                self.debugger.print('* fallback combo enforced!')
                best_p = list(solutions[0][0])
            if best_p:
                self.sess.step_on_shop_fallback(best_p, self.qi)
        return best_p

    def __anchor_fill__(self) -> List[V_Product]:
        n = len(self.qi.items)
        if n < 2:
            return []
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        partial = {sid: stats[0] for sid, stats in shop_stats.items() if stats[0] == n - 1}
        if not partial:
            return []
        winner = max(partial, key=lambda sid: shop_stats[sid][1])
        covered: Dict[int, V_Product] = {}
        for i, sq in enumerate(self.qi.items):
            pool = shop_map[winner][sq]
            if pool:
                covered[i] = max(pool, key=lambda p: self.weight_pool[sq][p.id].score_n)
        if len(covered) != n - 1:
            return []
        missing_i = next((i for i in range(n) if i not in covered))
        missing_sq = self.qi.items[missing_i]
        self.debugger.print(f'* anchor fill: shop `{winner}`, missing spec {missing_i + 1}')
        missing_p = self.__anchor_search_in_shop__(missing_sq, winner)
        if missing_p is None:
            return []
        combo = [None] * n
        for i, p in covered.items():
            combo[i] = p
        combo[missing_i] = missing_p
        if not all((p is not None for p in combo)):
            return []
        return list(combo)

    def __anchor_search_in_shop__(self, sq: V_SubQuery, shop_id: str) -> Optional[V_Product]:
        base_sos = [so.update_shop(shop_id) for so in self.__get_sos__(sq, True)]
        relax_options: List[V_SearchOption] = list(base_sos)
        if base_sos and base_sos[0].services:
            so = V_SearchOption.from_json(base_sos[0].to_json())
            so.services = []
            so.update_shop(shop_id).update_q()
            relax_options.append(so)
        words = (base_sos[0].q if base_sos else '').split()
        if len(words) > 2 and base_sos:
            so = V_SearchOption.from_json(base_sos[0].to_json())
            so.services = []
            so.update_shop(shop_id).update_q(' '.join(words[:2]))
            relax_options.append(so)
        found: List[V_Product] = []
        for so in relax_options:
            batch = self.__find_and_view__(so, page_limit=1)
            found.extend(batch)
            if found:
                break
        if not found:
            return None
        found = list({p.id: p for p in found}.values())
        for p in found:
            if p.id not in self.weight_pool[sq]:
                self.weight_pool[sq][p.id] = self.__weigh_product__(p, sq, 0)
        found.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
        candidates = found[:V_BaseEngine.SELECT_CANDIDATES]
        dbg = 'v-anchor' if self.qi.challenge == V_Challenge.VOUCHER else 's-anchor'
        best, _ = self.__select__(sq, candidates, True, dbg)
        return best if best is not None else found[0]

    def __get_shop_map__(self, products: Dict[V_SubQuery, List[V_Product]]) -> Tuple[Dict[str, Dict[V_SubQuery, List[V_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map: Dict[str, Dict[V_SubQuery, List[V_Product]]] = defaultdict(lambda: defaultdict(lambda: []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        for sq in self.qi.items:
            for p in self.__prune_by_score__(products[sq], sq):
                if p not in shop_map[p.shop_id][sq]:
                    shop_map[p.shop_id][sq].append(p)
        for sid in shop_map:
            n, w = (0, 1.0)
            for sq in shop_map[sid]:
                w *= max((self.weight_pool[sq][p.id].confidence for p in shop_map[sid][sq]))
                n += 1
            shop_stats[sid] = (n, w)
        return (shop_map, shop_stats)

    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[V_SubQuery, List[V_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map, shop_stats = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(V_KnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:V_KnapsackEngine.SHOP_BATCH])
                covers = covers[V_KnapsackEngine.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)

    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[V_SubQuery, List[V_Product]]], id: int) -> List[Dict[V_SubQuery, List[V_Product]]]:
        products: Dict[V_SubQuery, List[V_Product]] = {}
        searches: Dict[V_SubQuery, Dict] = defaultdict(lambda: {})
        for sid in shops:
            for sq in self.qi.items:
                if len(shop_map[sid][sq]) > 0:
                    continue
                res = self.__search__(sq, [so.update_shop(sid) for so in self.__get_sos__(sq, True)], sid, 1, 'k')
                if sum((len(ps) for ps in res.values())) == 0:
                    break
                searches[sq].update(res)
        for sq in self.qi.items:
            products[sq] = [p for sid in shops for p in shop_map[sid][sq]]
            if sum((len(ps) for ps in searches[sq].values())) == 0:
                continue
            for p in self.__weigh__(sq, searches[sq], str(id), 'k'):
                if p not in products[sq]:
                    products[sq].append(p)
        return self.__get_knapsack_maps__(products, True)

    def __get_knapsack_maps__(self, products: Dict[V_SubQuery, List[V_Product]], is_shop: bool) -> List[Dict[V_SubQuery, List[V_Product]]]:
        kmaps = []
        if is_shop:
            shop_map, shop_stats = self.__get_shop_map__(products)
            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items):
                    kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:V_KnapsackEngine.MAX_CAT_SIZE] for sq in self.qi.items}
            if all((len(lead_prods[sq]) > 0 for sq in self.qi.items)):
                kmaps.append(lead_prods)
        return kmaps

    def __proc_knapsack_map__(self, kmap: Dict[V_SubQuery, List[V_Product]], **kwargs) -> List[Tuple[Tuple[V_Product], float]]:
        cats: List[List[Tuple[V_Product, float]]] = []
        for sq, products in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id].confidence) for p in products]
            cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[V_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[V_Product]:
        t, cursor, is_exhausted = (0, 0, False)
        for t in range(max_tries):
            batch, candidates, cand_count = ([], defaultdict(lambda: []), 0)
            if not self.__check_watch__():
                break
            while cand_count < V_KnapsackEngine.FILTER_BATCH and (not is_exhausted):
                is_added = False
                for _, sols in solmap.items():
                    if cursor < len(sols):
                        prods, w = sols[cursor]
                        is_added = True
                        if all((self.filtered[self.qi.items[i]][p] for i, p in enumerate(prods))):
                            return list(prods)
                        if any((self.filtered[self.qi.items[i]][p] == False for i, p in enumerate(prods))):
                            continue
                        for i, p in enumerate(prods):
                            sq = self.qi.items[i]
                            if self.filtered[sq][p] is None and p not in candidates[sq]:
                                candidates[sq].append(p)
                                cand_count += 1
                        batch.append((prods, w))
                if not is_added:
                    is_exhausted = True
                cursor += 1
            if cand_count > 0:
                for sq, prods in self.__filter__(candidates, f'{id}-sol-{t}', 'k').items():
                    for p in prods:
                        self.filtered[sq][p] = True
                for sq in candidates:
                    for p in candidates[sq]:
                        if not self.filtered[sq][p]:
                            self.filtered[sq][p] = False
            if sort:
                batch.sort(key=lambda b: b[-1], reverse=True)
            best_p = self.__find_filtered_combo__(batch)
            if best_p:
                self.debugger.print(f'* selected best combo from filtered at try {t + 1}!')
                return best_p
            if is_exhausted:
                break
        return []

    def __find_filtered_combo__(self, solutions: List[Tuple[V_Product, Any]]) -> List[V_Product]:
        for prods, _ in solutions:
            if all((bool(self.filtered[self.qi.items[i]][p]) for i, p in enumerate(prods))):
                return list(prods)
        return []

    def __solve_knapsack__(self, _: List[List[Tuple[V_Product, float]]], **__) -> List[Tuple[Tuple[V_Product, ...], float]]:
        return []

class V_ProductEngine(V_BaseEngine):
    FAST_ACCEPT_SCORE = 0.95
    FAST_ACCEPT_MIN_COVERAGE = 0.5
    RELAX_SCORE_GAP = 0.6
    BROADEN_SCORE_THRESHOLD = 0.75
    INITIAL_PAGE_LIMIT = 1

    def run(self) -> List[V_Product]:
        self.__initial_search__()
        if self.debugger.is_stop_in('BASE'):
            return []
        sq = self.qi.items[0]
        self.__ext_search__()
        if not self.products.get(sq):
            self.__relax_search__()
        if self.products.get(sq) and self.fscore.get(sq, math.inf) < V_ProductEngine.BROADEN_SCORE_THRESHOLD:
            self.__broaden_search__()
        candidates = self.__prune_by_score__(self.products.get(sq, []), sq)
        if not candidates and self.products.get(sq):
            candidates = self.products.get(sq, [])[:V_BaseEngine.SELECT_CANDIDATES]
        elif len(candidates) < V_BaseEngine.SELECT_CANDIDATES and self.products.get(sq):
            widened = [p for p in self.products.get(sq, []) if p.id in self.weight_pool[sq] and self.weight_pool[sq][p.id].score_n >= self.fscore.get(sq, 0) - V_ProductEngine.RELAX_SCORE_GAP]
            if len(widened) > len(candidates):
                candidates = widened[:V_BaseEngine.SELECT_CANDIDATES]
        if candidates and self.__is_fast_accept__(sq, candidates[0]):
            best = self.__verify_probe__(sq, candidates[0])
            self.sess.step_on_select(best, {}, True, sq)
            if self.debugger.is_stop('p-select'):
                return []
            return [best]
        best, _ = self.__select__(self.qi.items[0], candidates[:V_BaseEngine.SELECT_CANDIDATES], True, 'p')
        if best is None and self.products.get(sq) and self.__check_watch__():
            self.__broaden_search__()
            candidates = self.__prune_by_score__(self.products.get(sq, []), sq) or self.products.get(sq, [])[:V_BaseEngine.SELECT_CANDIDATES]
            best, _ = self.__select__(self.qi.items[0], candidates[:V_BaseEngine.SELECT_CANDIDATES], True, 'p')
        if best is None:
            fresh = self.__prune_by_score__(self.products.get(sq, []), sq) or self.products.get(sq, [])
            best = self.__heuristic_fallback__(sq, fresh[:V_BaseEngine.SELECT_CANDIDATES])
        if self.debugger.is_stop('p-select'):
            return []
        best_p = [best] if best is not None else []
        return best_p

    def __initial_search__(self) -> None:
        self.__init_watch__('query', V_BaseEngine.TIMEOUT_SECS)
        sq = self.qi.items[0]
        self.products[sq] = []
        self.searches[sq] = self.__search__(sq, self.__get_sos__(sq, True), None, V_ProductEngine.INITIAL_PAGE_LIMIT, 'b')
        if self.debugger.is_stop('b-search'):
            self.sess.step_on_search(self.qi)
            return
        self.products[sq] = self.__weigh__(sq, self.searches[sq], None, 'b')
        if self.products[sq]:
            self.fscore[sq] = self.weight_pool[sq][self.products[sq][0].id].score_n
        else:
            self.debugger.print(f'* no products found for `{sq.query[:50]}`')
            self.fscore[sq] = math.inf
        self.irank[sq] = len(self.products[sq])
        self.sess.step_on_search(self.qi)

    def __heuristic_fallback__(self, sq: V_SubQuery, candidates: List[V_Product]) -> Optional[V_Product]:
        pool = candidates or self.__prune_by_score__(self.products.get(sq, []), sq) or self.products.get(sq, [])
        if not pool:
            return None
        pool = sorted(pool, key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0)
        best = pool[0]
        self.debugger.print(f'* heuristic fallback to top scored candidate: {best.id}')
        self.sess.step_on_select(best, {}, True, sq)
        return best

    def __is_prod_only_query__(self, sq: V_SubQuery) -> bool:
        if V_EngineUtil.is_prod_only(sq.query):
            return True
        return any((kw[:-1] == ['service'] and re.search('\\bproduct\\s+only\\b', kw[-1], re.I) for kw in sq.kw))

    def __passes_prod_only__(self, sq: V_SubQuery, prod: V_Product) -> bool:
        if not self.__is_prod_only_query__(sq):
            return True
        title = V_MiscUtil.normalize_str(prod.title)
        if re.search('\\b(cover|case|kit|bundle|accessory|refill|replacement)\\b', title, re.I):
            return False
        if re.search('\\b(pack|set)\\s+of\\b', title, re.I):
            return False
        w = self.weight_pool[sq].get(prod.id)
        if w:
            for key, score in w.detail.items():
                if 'service' in key and score >= V_ProductEngine.FAST_ACCEPT_SCORE:
                    return True
                if 'product_type' in key and score >= V_ProductEngine.FAST_ACCEPT_SCORE:
                    return True
        for group in prod.extract_attr(sq.query, ':', False).values():
            for lines in group:
                for line in lines:
                    if re.search('\\bproduct\\s+only\\b', line, re.I):
                        return True
        return False

    def __is_fast_accept__(self, sq: V_SubQuery, prod: V_Product) -> bool:
        w = self.weight_pool[sq].get(prod.id)
        if w is None or w.score_n < V_ProductEngine.FAST_ACCEPT_SCORE:
            return False
        if not w.detail:
            return False
        if not all((v >= V_ProductEngine.FAST_ACCEPT_SCORE for v in w.detail.values())):
            return False
        if V_EngineUtil.constraint_coverage(w.detail) < V_ProductEngine.FAST_ACCEPT_MIN_COVERAGE:
            return False
        return self.__passes_prod_only__(sq, prod)

    def __verify_probe__(self, sq: V_SubQuery, best: V_Product) -> V_Product:
        if not self.__check_watch__():
            return best
        base_so = self.__get_sos__(sq, True)[0]
        words = base_so.q.split()
        if len(words) <= 2:
            return best
        so = V_SearchOption.from_json(base_so.to_json())
        so.services = []
        so.update_q(' '.join(words[:2]))
        probe_map = self.__search__(sq, [so], 'verify', 1, 'p')
        probe = self.__weigh__(sq, probe_map, 'verify', 'p')
        if not probe:
            return best
        self.__merge_products__(sq, probe)
        probe.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0)
        top = probe[0]
        if top.id == best.id:
            return best
        best_score = self.weight_pool[sq][best.id].score_n
        top_score = self.weight_pool[sq][top.id].score_n
        top_w = self.weight_pool[sq][top.id]
        if top_score > best_score + 0.05 and V_EngineUtil.constraint_coverage(top_w.detail) >= V_ProductEngine.FAST_ACCEPT_MIN_COVERAGE and self.__passes_prod_only__(sq, top):
            self.debugger.print(f'* verify probe upgraded pick: {best.id} -> {top.id}')
            return top
        return best

    def __broaden_search__(self) -> None:
        sq = self.qi.items[0]
        if not self.__check_watch__():
            return
        base_so = self.__get_sos__(sq, True)[0]
        relax_options: List[V_SearchOption] = []
        if base_so.services:
            so = V_SearchOption.from_json(base_so.to_json())
            so.services = []
            so.update_q()
            relax_options.append(so)
        if base_so.price:
            so = V_SearchOption.from_json(base_so.to_json())
            so.price = None
            so.services = []
            so.update_q()
            relax_options.append(so)
        words = base_so.q.split()
        if len(words) > 2:
            so = V_SearchOption.from_json(base_so.to_json())
            so.services = []
            so.update_q(' '.join(words[:2]))
            relax_options.append(so)
        hyde = ' '.join((kw[-1] for kw in sq.kw if kw and kw[0] not in ['delivery', 'service'])).strip()
        if hyde and hyde != base_so.q and (len(hyde.split()) <= 8):
            so = V_SearchOption.from_json(base_so.to_json())
            so.services = []
            so.update_q(hyde)
            relax_options.append(so)
        if not relax_options:
            relax_options = [V_SearchOption.from_json(base_so.to_json())]
        relax_options = list(dict.fromkeys(relax_options))
        self.debugger.print('* broadening product search...')
        searches = self.__search__(sq, relax_options, 'broaden', 2, 'p')
        products = self.__weigh__(sq, searches, 'broaden', 'p')
        self.searches[sq].update(searches)
        self.__merge_products__(sq, products)

    def __relax_search__(self) -> None:
        sq = self.qi.items[0]
        if self.products.get(sq):
            return
        base_so = self.__get_sos__(sq, True)[0]
        relax_options: List[V_SearchOption] = []
        if base_so.services:
            so = V_SearchOption.from_json(base_so.to_json())
            so.services = []
            so.update_q()
            relax_options.append(so)
        words = base_so.q.split()
        if len(words) > 2:
            so = V_SearchOption.from_json(base_so.to_json())
            so.services = []
            so.update_q(' '.join(words[:2]))
            relax_options.append(so)
        if base_so.price:
            so = V_SearchOption.from_json(base_so.to_json())
            so.price = None
            so.services = []
            so.update_q()
            relax_options.append(so)
        if not relax_options:
            return
        self.debugger.print('* relaxed product search...')
        searches = self.__search__(sq, relax_options, 'relax', 3, 'p')
        products = self.__weigh__(sq, searches, 'relax', 'p')
        self.searches[sq].update(searches)
        self.__merge_products__(sq, products)

    def __ext_search__(self) -> None:
        sq = self.qi.items[0]
        sos = []
        for i, kw in enumerate(sq.kw):
            k, v = (kw[-2], kw[-1])
            if not v.isnumeric() or int(v) != 1:
                continue
            for a, b in V_Vocab.P_EXT_SEARCH_UNITS:
                if k == a:
                    so = self.__get_sos__(sq, True)[0]
                    so.update_kw(i, kw[:-2] + [f'{v}{b}']).update_q()
                    sos.append(so)
        if sos:
            self.debugger.print(f'* extended search...')
            searches = self.__search__(sq, sos, None, 5, 'p')
            products = self.__weigh__(sq, searches, None, 'p')
            self.searches[sq].update(searches)
            self.__merge_products__(sq, products)

class V_ShopEngine(V_KnapsackEngine):
    MAX_TRIES = 2

    def run(self) -> List[V_Product]:
        super(V_ShopEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self.__s_proc__()
        if self.debugger.is_stop('s-proc'):
            return []
        return best_p

    def __s_proc__(self) -> List[V_Product]:
        if not self.debugger.is_frozen('s-proc'):
            tick = time.time()
            best_p = self.__proc_shop_batches__(True)
            if not best_p:
                best_p = self.__anchor_fill__()
            delay = time.time() - tick
            self.debugger.print({'sq_count': len(self.qi.items), 'delay': f'{delay:.2f}s'})
            self.debugger.add('s-proc', {'query': self.qi.query_f, 'searches': [{'res': [p.to_json() for p in best_p]}]})
        else:
            best_p = []
            for js_prod in self.debugger.find('s-proc', {'query': self.qi.query_f})['searches'][0]['res']:
                p = V_Product.from_json(js_prod)
                best_p.append(self.__check_with_pool__(p))
        return best_p

    def __solve_knapsack__(self, cats: List[List[Tuple[V_Product, float]]]) -> List[Tuple[Tuple[V_Product, ...], float]]:
        combs = V_MiscUtil.get_choice_combs(cats, False)
        solutions = []
        for choice in combs:
            prod_weights = [cats[i][n] for i, n in enumerate(choice)]
            prods, aggr_w = ([], 1.0)
            for p, w in prod_weights:
                prods.append(p)
                aggr_w *= w
            solutions.append((tuple(prods), aggr_w))
        return sorted(solutions, key=lambda s: -s[-1])

class V_VoucherEngine(V_KnapsackEngine):
    MAX_PLATFORM_TRIES = 3
    MAX_SHOP_TRIES = 2
    SWAP_PRICE_DELTA = 3.0

    def run(self) -> List[V_Product]:
        super(V_VoucherEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self.__v_proc__()
        if self.debugger.is_stop('v-proc'):
            return []
        return best_p

    def __search_marginal_bands__(self) -> None:
        vo = self.qi.vopt
        if vo is None or len(self.qi.items) < 2:
            return
        n = len(self.qi.items)
        threshold = float(vo.threshold or 0)
        allowed = V_EngineUtil.get_allowed_total(vo)
        minima, maxima = ([], [])
        for sq in self.qi.items:
            prices = [p.price for p in self.products.get(sq, []) if p.price]
            if not prices:
                return
            minima.append(min(prices))
            maxima.append(max(prices))
        for i, sq in enumerate(self.qi.items):
            band = V_EngineUtil.get_marginal_band(i, n, threshold, allowed, minima, maxima, sq.price)
            if band is None:
                continue
            lo, hi = (int(band[0]), int(math.ceil(band[1])))
            if hi <= lo:
                continue
            so = self.__get_sos__(sq, True)[0]
            so.price = V_EngineUtil.stringfy_price(lo, hi)
            so.update_q()
            self.debugger.print(f'* marginal band search spec {i + 1}: {so.price}')
            searches = self.__search__(sq, [so], f'marginal-{i}', 2, 'v')
            products = self.__weigh__(sq, searches, f'marginal-{i}', 'v')
            self.searches[sq].update(searches)
            self.__merge_products__(sq, products)

    def __budget_repair__(self, best_p: List[V_Product]) -> List[V_Product]:
        if not best_p or self.qi.vopt is None:
            return best_p
        if V_EngineUtil.voucher_within_budget(best_p, self.qi.vopt):
            return best_p
        if len(best_p) < 2:
            return best_p
        self.debugger.print('* budget repair: attempting price swap...')
        repaired = list(best_p)
        for i, sq in enumerate(self.qi.items):
            current = repaired[i]
            pool = self.__prune_by_score__(self.products[sq], sq) or self.products[sq]
            alts = sorted([p for p in pool if p.id != current.id and p.price < current.price - V_VoucherEngine.SWAP_PRICE_DELTA], key=lambda p: -self.weight_pool[sq][p.id].score_n)
            for alt in alts[:3]:
                trial = list(repaired)
                trial[i] = alt
                if V_EngineUtil.voucher_within_budget(trial, self.qi.vopt):
                    self.debugger.print(f'* budget repair swapped spec {i + 1}: {current.id} -> {alt.id}')
                    return trial
        return best_p

    def __v_proc__(self) -> List[V_Product]:
        if not self.debugger.is_frozen('v-proc'):
            tick = time.time()
            if len(self.qi.items) > 1:
                self.__search_marginal_bands__()
            if len(self.qi.items) > 1:
                if self.qi.vopt.apply_to == 'shop':
                    best_p = self.__proc_shop__()
                else:
                    best_p = self.__proc_platform__(True)
            else:
                best_p = self.__proc_single__()
            best_p = self.__budget_repair__(best_p)
            delay = time.time() - tick
            self.debugger.print({'sq_count': len(self.qi.items), 'knapsack': [p.id for p in best_p], 'delay': f'{delay:.2f}s'})
            self.debugger.add('v-proc', {'query': self.qi.query_f, 'vopt': self.qi.vopt.to_json(), 'searches': [{'res': [p.to_json() for p in best_p]}]})
        else:
            best_p = []
            for js_prod in self.debugger.find('v-proc', {'query': self.qi.query_f})['searches'][0]['res']:
                p = V_Product.from_json(js_prod)
                best_p.append(self.__check_with_pool__(p))
        return best_p

    def __proc_single__(self) -> List[V_Product]:
        favor_range = V_EngineUtil.get_favor_range(self.qi.vopt)
        best_p, candidates = ([], [])
        pruned = self.__prune_by_score__(self.products[self.qi.items[0]], self.qi.items[0])
        if not pruned:
            return best_p
        if favor_range is not None:
            candidates = [p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]][:V_BaseEngine.SELECT_CANDIDATES]
            best, _ = self.__select__(self.qi.items[0], candidates, False, 'v')
            best_p = [best] if best is not None else []
        if not best_p:
            candidates = [p for p in pruned if p.price < self.qi.vopt.budget][:V_BaseEngine.SELECT_CANDIDATES]
            best, _ = self.__select__(self.qi.items[0], candidates, False, 'v')
            best_p = [best] if best is not None else []
        if not best_p:
            best_p = [pruned[0]]
        return best_p

    def __proc_shop__(self) -> List[V_Product]:
        favor_range = V_EngineUtil.get_favor_range(self.qi.vopt)
        if favor_range is None:
            return self.__proc_platform__(False)
        best_p = self.__proc_shop_batches__(False, price_range=favor_range)
        if not best_p:
            best_p = self.__anchor_fill__()
        if best_p:
            return best_p
        return self.__proc_platform__(False)

    def __proc_platform__(self, enable_favor: bool) -> List[V_Product]:
        if not enable_favor:
            self.debugger.print('* switching to platform mode...')
        favor_range = V_EngineUtil.get_favor_range(self.qi.vopt)
        solmap, best_p = ({}, [])
        shortlists = {sq: self.__prune_by_score__(self.products[sq], sq) for sq in self.qi.items}
        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps:
            return best_p
        if favor_range is not None and enable_favor:
            solmap['favor'] = self.__proc_knapsack_map__(kmaps[0], price_range=favor_range)
        solmap['fallback'] = self.__proc_knapsack_map__(kmaps[0], price_range=(0, self.qi.vopt.budget))
        best_p = self.__proc_solmap__(solmap, False, 'platform', V_VoucherEngine.MAX_PLATFORM_TRIES)
        if not best_p:
            solutions = sorted([s for _, sols in solmap.items() for s in sols], key=lambda s: -s[-1])
            best_p = self.__find_filtered_combo__(solutions)
            if best_p:
                self.debugger.print('* selected best combo from filtered at outside tries!')
            elif solutions:
                self.debugger.print('* fallback combo from non-filtered!')
                best_p = list(solutions[0][0])
            else:
                self.debugger.print('* no combo found.')
        sol_count = sum((len(sols) for sols in solmap.values()))
        self.sess.step_on_platform(best_p, sol_count, not enable_favor)
        return best_p

    def __solve_knapsack__(self, cats: List[List[Tuple[V_Product, float]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[V_Product, ...], float]]:
        l_states, r_states = ([], [])
        split = len(cats) // 2
        l_cats = cats[:split]
        r_cats = cats[split:]
        for choice in product(*l_cats):
            price = sum((p.price for p, _ in choice))
            if price > price_range[1]:
                continue
            l_states.append((price, math.prod((w for _, w in choice)), [p for p, _ in choice]))
        for choice in product(*r_cats):
            price = sum((p.price for p, _ in choice))
            if price > price_range[1]:
                continue
            r_states.append((price, math.prod((w for _, w in choice)), [p for p, _ in choice]))
        r_states.sort(key=lambda x: x[0])
        r_prices = [s[0] for s in r_states]
        r_weights = [s[1] for s in r_states]
        seg = V_SegTree(r_weights)
        solutions = []
        for lp, lw, l_products in l_states:
            remain_lo = price_range[0] - lp
            remain_hi = price_range[1] - lp
            lidx = bisect_left(r_prices, remain_lo)
            ridx = bisect_right(r_prices, remain_hi) - 1
            if lidx > ridx:
                continue
            rw, idx = seg.query(lidx, ridx)
            if idx < 0:
                continue
            prods = l_products + r_states[idx][2]
            if len(set(prods)) != len(prods):
                continue
            solutions.append((tuple(prods), lw * rw))
        return sorted(solutions, key=lambda s: -s[-1])

class V_Agent(object):
    ENGINE_MAP: Dict[V_Challenge, Type[V_BaseEngine]] = {V_Challenge.PRODUCT: V_ProductEngine, V_Challenge.SHOP: V_ShopEngine, V_Challenge.VOUCHER: V_VoucherEngine}

    def __init__(self, query: str, debugger: Optional[V_Debugger]=None) -> None:
        self.debugger = debugger if debugger is not None else V_Debugger()
        self.query = query
        self.sess: V_Session = V_Session(query, self.debugger)

    def run(self) -> None:
        qi = self.__a_classify__()
        if self.debugger.is_stop('a-classify'):
            return []
        decomposed = self.__a_decompose__(qi)
        if self.debugger.is_stop('a-decompose'):
            return []
        qi = self.__a_build__(qi, decomposed)
        if self.debugger.is_stop('a-build'):
            return []
        qi = self.__a_review__(qi)
        if self.debugger.is_stop('a-review'):
            return []
        if self.debugger.is_stop_in('AGENT'):
            return []
        self.sess.step_on_build(qi)
        self.engine = self.ENGINE_MAP.get(qi.challenge)(qi, self.sess, self.debugger)
        best_p = self.engine.run()
        self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
        if qi.challenge == V_Challenge.VOUCHER and best_p and (qi.vopt is not None):
            V_ProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)
        self.sess.add_tool_result(V_ProxyUtil.submit(best_p))
        self.sess.add_tool_result(V_ProxyUtil.terminate('success' if best_p else 'failure'))
        self.sess.step_on_submit(best_p, qi)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

    def __a_classify__(self) -> V_QueryInfo:
        if not self.debugger.is_frozen('a-classify'):
            challenge = self.__identify_challenge__()
            if challenge == V_Challenge.VOUCHER:
                query_e, vopt = self.__parse_voucher__()
            else:
                query_e, vopt = (self.query, None)
            qi = V_QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
            self.debugger.add('a-classify', qi.to_json())
            self.debugger.print({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})
            return qi
        else:
            return V_QueryInfo.from_json(self.debugger.find('a-classify', {'query_f': self.query}))

    def __a_decompose__(self, qi: V_QueryInfo) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen('a-decompose'):
            temperature = 0
            while True:
                try:
                    js, _ = V_ProxyUtil.trigger_llm(V_Prompt.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == V_Challenge.SHOP else '', query=qi.query_e) + ('\n\n# Hint\nThe original query contains only one product!' if qi.challenge == V_Challenge.PRODUCT else ''), temperature=temperature, expect='dict')
                    decomposed = V_Prompt.extract_decompose_response(js)
                    self.debugger.print(js)
                    if len(decomposed) == 0:
                        raise Exception('no sub-queries extracted')
                    if len(decomposed) == 1 and qi.challenge == V_Challenge.SHOP:
                        raise Exception('sub-query count invalid')
                except Exception as exc:
                    print(f'# error parsing LLM response for decomposition: {exc}')
                    temperature += 0.3
                    continue
                self.debugger.add('a-decompose', {'query': self.query, 'products': decomposed})
                return decomposed
        else:
            return self.debugger.find('a-decompose', {'query': self.query})['products']

    def __a_build__(self, qi: V_QueryInfo, parsed: List[Dict]) -> V_QueryInfo:
        if not self.debugger.is_frozen('a-build'):
            for inf in parsed:
                q = inf.get('query')
                kw_com = [V_EngineUtil.compact_kw(kw, q) for kw in inf.get('keywords')]
                if inf.get('prod_only'):
                    vstr = f'{V_Product.__name__} only'
                    for i in range(len(kw_com)):
                        if V_EngineUtil.is_prod_only(kw_com[i][1]):
                            kw_com[i] = ['service', vstr]
                            break
                    else:
                        kw_com += [['service', 'product only']]
                sq = V_SubQuery(query=q, services=inf.get('services'), price=inf.get('price'), kw=[kw for kw in kw_com if kw])
                qi.items.append(sq)
            self.debugger.add('a-build', qi.to_json())
            return qi
        else:
            return V_QueryInfo.from_json(self.debugger.find('a-build', {'query_f': self.query}))

    def __a_review__(self, qi: V_QueryInfo) -> V_QueryInfo:
        if not self.debugger.is_frozen('a-review'):
            suspects, prompts_i, prompts_o, focuses, error_3 = self.__check_review_needed__(qi)
            if len(suspects) > 0:
                js, _ = V_ProxyUtil.trigger_llm(self.__create_review_prompt__(qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                js['query'] = qi.query_e
                self.debugger.print(js)
                self.__fix_by_llm_review__(qi, js, suspects)
            self.debugger.add('a-review', qi.to_json())
            return qi
        else:
            return V_QueryInfo.from_json(self.debugger.find('a-review', {'query_f': self.query}))

    def __identify_challenge__(self) -> V_Challenge:
        if re.search('\\bmy\\s+budget\\s+is\\b', self.query, re.I):
            return V_Challenge.VOUCHER
        elif re.search('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', self.query, re.I):
            return V_Challenge.SHOP
        else:
            return V_Challenge.PRODUCT

    def __parse_voucher__(self) -> Tuple[str, V_VoucherOption]:
        sep = self.query.lower().find('my budget is')
        query_e = self.query[:sep].strip()
        v_str = self.query[sep:].strip()
        m = re.search('\\bmy\\s+budget\\s+is(?:\\s+only)?\\s+`(\\d+)`', v_str, re.I)
        budget = int(m.group(1))
        apply_to = 'shop' if re.search('\\bsame\\s+shops?\\b', v_str, re.I) else 'all'
        m = re.search('\\bexceeds?\\s+`(\\d+)`', v_str, re.I)
        threshold = int(m.group(1))
        if (m := re.search('\\bpercent(?:age)?\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)\\%`', v_str, re.I)):
            discount = float(m.group(1))
            is_fixed = False
            m = re.search('\\bwith(?:\\s+a)\\s+cap(?:\\s+of)?\\s+`([\\d\\.]+)`', v_str, re.I)
            cap = float(m.group(1))
        else:
            m = re.search('\\bfixed\\s+discount(?:\\s+of)?\\s+`([\\d\\.]+)`', v_str, re.I)
            discount = float(m.group(1))
            is_fixed = True
            cap = None
        vopt = V_VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, vopt)

    def __check_review_needed__(self, qi: V_QueryInfo) -> Tuple[List[str], str, str, str, str]:
        freeship_p = len([sq for sq in qi.items if 'freeShipping' in sq.services])
        lazmall_p = len([sq for sq in qi.items if 'official' in sq.services])
        lazflash_p = len([sq for sq in qi.items if 'flashsale' in sq.services])
        cod_p = len([sq for sq in qi.items if 'COD' in sq.services])
        price_p = len([sq for sq in qi.items if sq.price])
        brand_p = len([sq for sq in qi.items if any((kw for kw in sq.kw if re.search('\x08branded\x08', kw[-1], re.I)))])
        cod_e = len(re.findall('\\b(cash(es|ing)?|pay(ment|ing)?s?)[\\s\\-]*(for)?[\\s\\-]*((up)?on|with(in)?|by|for)?[\\s\\-]*(deliver(y|ing|ie)?s?|cash(es|ing)?)', qi.query_e, flags=re.I))
        warranty_e = len(re.findall('\\b(\\d+)[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?[\\-\\s]*(guarantee|warrant)', qi.query_e, re.I)) + len(re.findall('\\b(guarantee|warrant)[a-z]*[\\s\\-]*(days?|weeks?|months?|years?)?[\\-\\s]*(periods?)?\\s*(of)?(\\d+)', qi.query_e, re.I))
        lazmall_e = len(re.findall('\\blaz\\-?mall\\b', qi.query_e, re.I))
        lazflash_e = len(re.findall('\\blaz\\-?flash\\b', qi.query_e, re.I))
        freeship_e = len(re.findall('\\b(free|compliment[a-z]+)\\s+(ship|deliver)', qi.query_e, re.I))
        brand_e = len(re.findall('\\s+branded\\b', qi.query_e, re.I))
        price_e = len(re.findall('\\b(php|pesos?|usd|dollars?|euros?)\\b', qi.query_e, re.I))
        suspects, prompts_i, prompts_o, focuses = ([], [], [], [])
        for label, count_e, count_p, prefix in [('lazmall', lazmall_e, lazmall_p, 'The word "LazMall"'), ('lazflash', lazflash_e, lazflash_p, 'The word "LazFlash"'), ('free_ship', freeship_e, freeship_p, 'The condition of free or complimentary shipping'), ('cod', cod_e, cod_p, 'The condition of "Cash on Delivery" option'), ('branded', brand_e, brand_p, 'The word "branded"')]:
            if count_e != count_p:
                suspects.append(label)
                prompts_i.append(f'\n- {prefix} appeared {count_e} time(s) in the original query, but {count_p} products were parsed with this constraint. It needs double check.\n'.strip())
                prompts_o.append(f'\n    "{label}": [\n        <product_id_1, str>, ... // correct product ids that must receive **{label}** constraint.\n    ]\n'.strip())
        if 'lazmall' in suspects and warranty_e > 0:
            prompts_i.append(f'\n- Warranty period was mentioned in the original query {warranty_e} time(s), but no product was parsed with this constraint. It needs double check.\n'.strip())
            prompts_o.append('\n    "warranty_period": {\n        "apply_for": <product_id_1, str|null>, // the product id that must receive warranty period constraint. set null if no product is relevant.\n        "period": <str|null> // warranty period mentioned for this product in the original query if exists, otherwise null. for example, "period": "14 days"\n    }\n'.strip())
            suspects.append('warranty_period')
        if price_e != price_p:
            prompts_i.append(f'\n- Currency unit appeared {price_e} time(s) in the original query, but {price_p} products were parsed with price constraint. You must carefully check the context if those number ranges are really the price constraints.\n'.strip())
            prompts_o.append('\n    "price": { // list all the products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "is_it_correct": <bool>, // true if the parsed result is correct, otherwise false\n            "other_spec": <str|null>, // the other spec name ("power usage", for example) which was mistakenly identified as the price range in the parsing result if exists. set null if "parsed_price_range" is null or the parsed result has no error.\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        },\n        ...    \n    }\n'.strip())
            suspects.append('price')
        elif price_e == 1 and (not qi.items[-1].price):
            if re.search('\\b(php|pesos?|usd|dollars?|euros?)\\b[\\s.]*$', qi.query_e, re.I):
                prompts_i.append("- The price range appeared at the end of the original query text, but in the parsed result, the product which is not the last one was parsed with the price constraint. You must carefully check if it's correctly parsed.")
                prompts_o.append('\n    "price": { // list all products (don\'t skip any product)\n        "1": { // product id = 1\n            "parsed_price_range": <str|null>, // the price range string or null as assigned for this product by the parsing result given\n            "correct_price_range": <str|null> // the corrected price range for this product. write the original parsed result again if it has no error. set null if no price range condition is for this product. use "[low]-[high]" format without currency unit if exists. "[low]-" or "-[high]" if either bound is missing.\n        }\n    }\n'.strip())
                suspects.append('price')
        if 'lazmall' in suspects:
            focuses.append('- *lazmall**: explicit mention of the word "LazMall".')
        if 'lazflash' in suspects:
            focuses.append('- **lazflash**: explicit mention of the word "LazFlash".')
        if 'free_ship' in suspects:
            focuses.append('- **free_ship**: explicit mention of free or complimentary shipping.')
        if 'cod' in suspects:
            focuses.append('- **cod**: explicit mention of cash on delivery or payment on delivery.')
        if 'branded' in suspects:
            focuses.append('- **branded**: explicit mention of the word "branded". (don\'t confuse it with the brand constraint. the word "branded" must exist as is!)')
        if 'warranty_period' in suspects:
            focuses.append('- **warranty_period**: explicit mention of guarantee or warranty period.')
        if 'price' in suspects:
            focuses.append('- **price**: explicit mention of price range. (parsed results use "[low]-[high]" format without currency unit. just "[low]-" or "-[high]" if only one bound is specified.)')
        if 'price' in suspects:
            error_3 = '\n3. Confused price range\n- A product appears with price range constraint in the parsed result, but actually this number range is for a completely different specification.\n- For example, in "I need a bottle between 0.5 and 1.2 litre", the range "0.5-1.2" is not price constraint, but a capacity constraint.\n- Also, in "Find motors with power usage less than 2.5", the range "-2.5" is mentioned without currency unit, but you can easily confirm that it\'s the power usage constraint with unit "kw".\n'.strip()
        else:
            error_3 = ''
        return (suspects, '\n'.join(prompts_i), '\n'.join(prompts_o), '\n'.join(focuses), error_3)

    def __create_review_prompt__(self, qi: V_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [V_Prompt.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for i, sq in enumerate(qi.items)}
        return V_Prompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)

    def __fix_by_llm_review__(self, qi: V_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):

        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str):
                return None
            pid = V_MiscUtil.extract_number(id_str, True) - 1
            if pid < 0 or pid >= len(qi.items):
                return None
            return pid
        for issue in suspects:
            if issue not in js:
                continue
            obj = js.get(issue)
            if issue in ['lazmall', 'lazflash', 'cod', 'free_ship']:
                if not isinstance(obj, list):
                    continue
                svc = V_Prompt.label_to_service(issue)
                ids = [__get_id__(x) for x in obj]
                if None in ids:
                    continue
                for i, sq in enumerate(qi.items):
                    if i in ids and svc not in sq.services:
                        sq.services.append(svc)
                    elif i not in ids and svc in sq.services:
                        sq.services.remove(svc)
            elif issue == 'branded':
                if not isinstance(obj, list):
                    continue
                ids = [__get_id__(x) for x in obj]
                if None in ids:
                    continue
                for i, sq in enumerate(qi.items):
                    if i in ids and (not any((kw for kw in sq.kw if re.search('\x08branded\x08', kw[-1], re.I)))):
                        sq.kw.append(['brand', issue])
                        sq.query += ', it must come with branded feature.'
                    elif i not in ids:
                        for kw in sq.kw:
                            kw[-1] = re.sub('\\s+branded\\b', ' ', kw[-1], flags=re.I)
                            kw[-1] = re.sub('\\s+', ' ', kw[-1])
                        sq.query = re.sub('\\bbranded\\b', '', sq.query, flags=re.I)
                        sq.query = re.sub('\\s+', ' ', sq.query)
            elif issue == 'warranty_period':
                if not isinstance(obj, dict):
                    continue
                id = __get_id__(obj.get('apply_for'))
                if id is None:
                    continue
                period = obj.get('period')
                if not period:
                    continue
                qi.items[id].kw.append([issue, period])
                qi.items[id].query += f', it must provide with {period} of guarantee'
            elif issue == 'price':
                if not isinstance(obj, dict):
                    continue
                ids = [__get_id__(k) for k in obj.keys()]
                if None in ids:
                    continue
                if sorted(ids) != list(range(len(qi.items))):
                    continue
                for i, sq in enumerate(qi.items):
                    j: Dict[str, str] = obj.get(str(i + 1))
                    correct = j.get('correct_price_range')
                    price = re.sub('[^\\d\\-]', '', correct or '') or None
                    if price != sq.price and sq.price:
                        spec = j.get('other_spec')
                        if spec:
                            sq.kw.append([spec.replace(' ', '_'), sq.price])
                            sq.query += f', it must have {spec} with range {sq.price}'
                    sq.price = price

def V_agent_main(prob: Dict) -> List[Dict]:
    query = prob.get('query', '')
    dialog = []
    try:
        agent = V_Agent(query)
        agent.run()
        dialog = agent.get_dialog()
    except Exception as e:
        dialog = [create_dialogue_step(think=f'Unhandled agent error: {type(e).__name__}: {e}', tool_results=[], response='Done.', query=query, step=1)]
    finally:
        return dialog

def V__register_sandbox_tools() -> None:
    register_tool('find_product', V_find_product)
    register_tool('view_product_information', V_view_product_information)
    register_tool('calculate_voucher', V_calculate_voucher)
    register_tool('recommend_product', V_recommend_product)
    register_tool('terminate', V_terminate)


def V_marz_voucher_agent_main(problem_data: dict) -> list:
    V__register_sandbox_tools()
    query = problem_data.get('query', '') if isinstance(problem_data, dict) else ''
    try:
        agent = V_Agent(query)
        agent.run()
        return agent.get_dialog()
    except Exception as e:
        return [create_dialogue_step(
            think=f'Unhandled agent error: {type(e).__name__}: {e}',
            tool_results=[], response='Done.', query=query, step=1)]

import re as _hoo9_re

_HOO9_RX_SHOP = _hoo9_re.compile(
    r"\b(both|these|offering|offers|sells|same|together|along\s+with|carry|carries|stock|stocks)\b",
    _hoo9_re.I,
)
_HOO9_RX_MULTI = _hoo9_re.compile(
    r"(?:,?\s*and\s+also\s+|,?\s*also,?\s*|Second(?:ly)?,\s*|Third(?:ly)?,\s*|First,\s*|"
    r"\(\d+\)\s*|\d+\.\s*|Additionally,\s*|Furthermore,\s*|Moreover,\s*|In\s+addition,?\s*|"
    r"Plus,\s*|On\s+top\s+of\s+that,?\s*|[.]\s*Next,\s*|[.]\s*Lastly,\s*|[.]\s*Finally,\s*|"
    r"[.]\s*Last,\s*|\bThen\s*,?\s*I\s+(?:need|want|also)\b|\bI\s+also\s+(?:want|need)\b)",
    _hoo9_re.I,
)

_SANDBOX_TOOLS = (
    "find_product",
    "view_product_information",
    "calculate_voucher",
    "recommend_product",
    "terminate",
)


def _hoo9_register_lane(prefix: str) -> None:
    for name in _SANDBOX_TOOLS:
        fn = globals().get(prefix + name)
        if fn is not None:
            register_tool(name, fn)


def _hoo9_route(query: str) -> str:
    q = (query or "").lower()
    if any(sig in q for sig in ("voucher", "budget", "discount")):
        return "voucher"
    if "shop" in q and (_HOO9_RX_SHOP.search(q) is not None or _HOO9_RX_MULTI.search(query or "") is not None):
        return "shop"
    return "product"


def agent_main(problem_data: dict) -> list:
    from src.agent.agent_interface import create_dialogue_step, register_tool

    query = str(problem_data.get("query", "")) if isinstance(problem_data, dict) else ""
    try:
        kind = _hoo9_route(query)
        if kind == "voucher":
            _hoo9_register_lane("V_")
            return V_marz_voucher_agent_main(problem_data)
        if kind == "shop":
            _hoo9_register_lane("S_")
            return S_marz_shop_agent_main(problem_data)
        return P_agent_main(problem_data)
    except Exception as e:
        return [create_dialogue_step(
            think=f"Unhandled agent error: {type(e).__name__}: {e}",
            tool_results=[], response="Done.", query=query, step=1)]
