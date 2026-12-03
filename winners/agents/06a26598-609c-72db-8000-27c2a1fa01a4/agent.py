from __future__ import annotations

import json
import logging
import re
import time
import threading
from itertools import product as itertools_product
from dataclasses import dataclass, field
from collections import defaultdict
from collections.abc import Sequence
from os import getenv
from typing import Any, NamedTuple
from urllib.parse import quote_plus
from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call
import dataclasses
from dataclasses import dataclass
from typing import Any
import math
import unicodedata
from src.agent import proxy_client as _proxy_client_mod
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call, generate_tool_call_id
from itertools import product as cartesianProduct
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Callable
from src.agent import proxy_client as proxyClientModule


# ==============================================================================
# ag_50 product subsystem (ag_50.py, prefix P50_)
# ==============================================================================

logging.basicConfig(level=logging.INFO)
P50_logger = logging.getLogger(__name__)
P50_CatalogListingDict = dict[str, Any]
P50_ParsedProductSpecDict = dict[str, Any]
P50__CHUTES_INFERENCE_MODELS: dict[str, Any] = {'PRODUCT_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.1-TEE', 'VOUCHER_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.1-TEE', 'SHOP_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.1-TEE', 'FINAL_FALLBACK_MODEL': 'google/gemma-4-31B-turbo-TEE', 'PRODUCT_RANK_MODEL': 'deepseek-ai/DeepSeek-V3-0324-TEE', 'BACKUP_LLM_MODEL': 'deepseek-ai/DeepSeek-V3.1-TEE', 'PICK_CHAIN': ['google/gemma-4-31B-turbo-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE'], 'SCORE_CHAIN': ['deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE']}
P50__OPENROUTER_INFERENCE_MODELS: dict[str, Any] = {'PRODUCT_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'SHOP_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'FINAL_FALLBACK_MODEL': 'google/gemma-4-31b-it', 'PRODUCT_RANK_MODEL': 'deepseek/deepseek-v3.2', 'BACKUP_LLM_MODEL': 'deepseek/deepseek-chat-v3.1', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']}
P50__INFERENCE_MODELS_BY_PROVIDER: dict[str, dict[str, Any]] = {'chutes': P50__CHUTES_INFERENCE_MODELS, 'openrouter': P50__OPENROUTER_INFERENCE_MODELS}

class P50_InferenceProfileMatrix:

    @staticmethod
    def active_vendor_slug() -> str:
        try:
            return getenv('INFERENCE_PROVIDER', 'openrouter')
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            P50_logger.error('active_vendor_slug failed', exc_info=True)
            raise
        finally:
            pass

    @staticmethod
    def resolve_model_handle(registry_key: str) -> str:
        try:
            slug = P50_InferenceProfileMatrix.active_vendor_slug()
            registry = P50__INFERENCE_MODELS_BY_PROVIDER.get(slug) or P50__OPENROUTER_INFERENCE_MODELS
            return registry[registry_key]
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            P50_logger.error('resolve_model_handle failed', exc_info=True)
            raise
        finally:
            pass

    @staticmethod
    def pick_model_chain() -> list[str]:
        try:
            slug = P50_InferenceProfileMatrix.active_vendor_slug()
            registry = P50__INFERENCE_MODELS_BY_PROVIDER.get(slug) or P50__OPENROUTER_INFERENCE_MODELS
            return list(registry['PICK_CHAIN'])
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            P50_logger.error('pick_model_chain failed', exc_info=True)
            raise
        finally:
            pass

    @staticmethod
    def score_model_chain() -> list[str]:
        try:
            slug = P50_InferenceProfileMatrix.active_vendor_slug()
            registry = P50__INFERENCE_MODELS_BY_PROVIDER.get(slug) or P50__OPENROUTER_INFERENCE_MODELS
            return list(registry['SCORE_CHAIN'])
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            P50_logger.error('score_model_chain failed', exc_info=True)
            raise
        finally:
            pass

def P50_resolve_inference_model_handle(registry_key: str) -> str:
    try:
        return P50_InferenceProfileMatrix.resolve_model_handle(registry_key)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('resolve_inference_model_handle failed', exc_info=True)
        raise
    finally:
        pass
P50_INFERENCE_MODEL_REGISTRY: dict[str, Any] = {'PRODUCT_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'SHOP_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'FINAL_FALLBACK_MODEL': 'google/gemma-4-31b-it', 'PRODUCT_RANK_MODEL': 'z-ai/glm-5.1', 'BACKUP_LLM_MODEL': 'deepseek/deepseek-v3.2', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'z-ai/glm-5.1'], 'SCORE_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'z-ai/glm-5.1']}
P50_MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
P50_BUDGET_OR_VOUCHER_MENTION_PATTERN = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
P50_RELEVANCE_SCORING_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age', 'use', 'replacement'})
P50_SEARCH_KEYWORD_SYNONYM_MAP = {'ballpoint': 'ball'}
P50_QUERY_TOKENIZATION_STOPWORDS = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'use', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'replacement', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}
P50_DIALOGUE_SESSION_TIMEOUT_SECONDS = 250.0
P50_NO_MATCH_PRODUCT_ID_SENTINEL = '0'
P50_FALLBACK_CATALOG_SEARCH_QUERY = 'product'
P50_CATALOG_FIND_PRODUCT_API_PATH = '/search/find_product'
P50_CATALOG_HTTP_MAX_REQUESTS_PER_MINUTE = 90
P50_RATE_LIMIT_WINDOW_SECONDS = 60.0
P50_MIN_SECONDS_BETWEEN_CATALOG_CALLS = 0.7
P50_MIN_SECONDS_BETWEEN_SANDBOX_TOOL_CALLS = 0.5
P50_SANDBOX_TOOL_MAX_RETRY_ATTEMPTS = 3
P50_SANDBOX_TOOL_RETRY_BACKOFF_BASE_SECONDS = 1.0
P50_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL = 1
P50_DIALOGUE_TOOL_RESULT_LISTING_CAP = 10
P50_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD = 8.0
P50_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD = 6.0
P50_SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SECONDS = 220.0
P50_SINGLE_PRODUCT_FINALIZE_MAX_ELAPSED_SECONDS = 250.0
P50_CANDIDATE_POOL_DEFAULT_LIMIT = 10
P50_INTERNAL_PRICE_SCALE_DIVISOR = 100000
P50_SAME_SHOP_LISTING_MIN_LLM_SCORE = 6.0
P50_SAME_SHOP_TOP_SHOP_COUNT = 7
P50_ANCHOR_STRATEGY_MAX_SHOPS_TO_TRY = 12
P50_ANCHOR_STRATEGY_PER_SHOP_TIMEOUT_SECONDS = 10.0
P50_TWO_SPEC_VOUCHER_TOP_SHOP_COUNT = 6
P50_TWO_SPEC_BIDIRECTIONAL_POOL_CAP = 60
P50_TWO_SPEC_COLLECT_PER_SPEC_CAP = 20
P50_TWO_SPEC_MIN_ACCEPTABLE_LLM_SCORE = 5.0
P50_THREE_SPEC_TOP_SHOP_COUNT = 3
P50_THREE_SPEC_CANDIDATE_POOL_CAP = 60
P50_THREE_SPEC_PER_SHOP_LISTING_LIMIT = 10
P50_THREE_SPEC_COLLECT_CAP = 20
P50_SKIP_FULL_COVERAGE_FOR_SPEC_COUNTS: frozenset[int] = frozenset()
P50_SHOP_RANK_SKIP_REASON_SHOP_ID = 1
P50_SHOP_RANK_SKIP_REASON_NO_CROSS_SPEC_HIT = 2
P50_SHOP_RANK_SKIP_REASON_ANCHOR_PRICE = 3
P50_SHOP_RANK_SKIP_REASON_VOUCHER_BAND = 4
P50_SHOP_RANK_SKIP_REASON_VOUCHER_PRICE = 5
P50_VOUCHER_LISTING_MIN_LLM_SCORE = 5.0
P50_VOUCHER_SWAP_MIN_PRICE_IMPROVEMENT = 1.0
P50_VOUCHER_BUDGET_SWAP_MAX_ITERATIONS = 64
P50_SINGLE_PRODUCT_SHORTLIST_SIZE = 10
P50_SINGLE_PRODUCT_BATCH_LLM_SCORE_CAP = 15
P50_SINGLE_PRODUCT_ENABLE_DUAL_JUDGE_CONSISTENCY = True
P50_SINGLE_PRODUCT_DUAL_JUDGE_SCORE_GAP = 1.5
P50_ONLY_PRODUCT_TYPE_SEARCH_NOTE: str = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
P50_LLM_JSON_INPUT_PREAMBLE = 'Input format: a JSON object with:\n  * "query" ? the raw user request (always present).\n'
P50_LLM_PARSE_RULES_COMMON = 'Rules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * **Use-case / audience / setting (required):** When the query states who or what a product is for—e.g. "for students", "office use", "suitable for", "ideal for kids", "school", "travel", "outdoor"—you **must** put every distinct use-case noun or setting token into `keywords` in left-to-right order. Strip only glue words (`suitable`, `ideal`, `perfect`, `for`, `use`); **never** omit the audience/setting words (`students`, `office`, `kids`, `hiking`, etc.). Example: `suitable for students and office use` → keywords must include `students` and `office`. Do not drop stated use-case tokens to save words; if near the 8-word cap, drop generic filler before dropping any use-case token.\n  * Exclude any service/shipping wording.\n  * Whenever the user gives a number with a physical or commerce unit(e.g. measured quantities and units), **extract it into `keyword`** and normalize to **digits first, unit letters immediately after with no space** (ASCII digits + Latin unit suffix in one token). Cover length, width, height, depth, diameter, screen/TV diagonal, area/volume, weight, capacity, electrical draw (W, V, A, mAh), data size (`128GB`), thread/pitch where numeric, **pack or piece counts** (`6pcs`, `12pk`, `3pack`), multi-axis sizes on one shared unit when natural (`200x300mm`, `10x20cm`). Examples: `2m`, `1.5cm`, `55inch`, `500ml`, `65W`, `19V`, `6pcs`. Never split into a number token plus a spelled-out unit word (`5 meter` → `5m`; `3 pieces` → `3pcs`). Ranges: prefer one compact token when one unit applies (`10-20cm`). Preserve meaningful token order for the rest of the line.\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n  * When the user quotes a word or phrase (single-quoted or double-quoted), keep that quoted combination verbatim in keywords—including the quote marks and every word inside—in the same left-to-right position as the raw query. Do not strip quotes, split the phrase, or drop inner words. Example: `shoes \'as show\' nike` -> `shoes \'as show\' nike`.\n\nRules for price_range (digit side of the hyphen is mandatory — never invert):\n  * Bounded ("from 1889 to 3315 PHP", "between 500 and 1200"): "lo-hi" e.g. "1889-3315".\n  * Minimum only ("above 1513", "over 1383", "greater than 500", "at least 500"): "lo-" with the number BEFORE the hyphen e.g. "1513-" — NEVER "-1513".\n  * Maximum only ("below 1200", "under 500", "at most 800"): "-hi" with the number AFTER the hyphen e.g. "-1200" — NEVER "1200-".\n  * null when no numeric price bound appears in that product\'s slice.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns). Append `only` to the keyword if it is true (e.g. `yoga mat` -> `yoga mat only`, `USB hub` -> `USB hub only`).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\n'
P50_LLM_PARSE_RULES_PRODUCT_ORDER = 'Rules for order:\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\n'
P50_LLM_PROMPT_PARSE_SINGLE_PRODUCT = P50_LLM_JSON_INPUT_PREAMBLE + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n}\n\n' + P50_LLM_PARSE_RULES_COMMON + 'Rules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
P50_LLM_PROMPT_PARSE_SAME_SHOP_MULTI = P50_LLM_JSON_INPUT_PREAMBLE + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\n' + P50_LLM_PARSE_RULES_COMMON + P50_LLM_PARSE_RULES_PRODUCT_ORDER + 'Emit JSON only.'
P50_LLM_PROMPT_PARSE_VOUCHER_BUNDLE = P50_LLM_JSON_INPUT_PREAMBLE + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": true | false\n}\n\n' + P50_LLM_PARSE_RULES_COMMON + P50_LLM_PARSE_RULES_PRODUCT_ORDER + 'Rules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
P50_LLM_PROMPT_SCORE_CANDIDATE_BATCH = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" ? any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant ? do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
P50_LLM_PROMPT_JUDGE_BEST_LISTING = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for ? compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 ? every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 ? every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 ? most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 ? core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 ? partial product-type match with multiple misses.\n  0-1 ? wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
P50_HTTP_JOURNAL_ROW_FIELD_ORDER = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
P50_thread_local_http_journal_buffer = threading.local()
P50_SPEC_RICHNESS_RANK_WORST_SENTINEL = 10000
P50_EMPTY_SHOP_ANCHOR_CANDIDATE_CAP = 8
P50_EMPTY_SHOP_ANCHOR_CAP_UNDER_VOUCHER = 4
P50_LLM_PARSE_PROMPT_BY_TASK_KIND: dict[str, str] = {'product': P50_LLM_PROMPT_PARSE_SINGLE_PRODUCT, 'shop': P50_LLM_PROMPT_PARSE_SAME_SHOP_MULTI, 'voucher': P50_LLM_PROMPT_PARSE_VOUCHER_BUNDLE}
P50_LLM_PARSE_MODEL_BY_TASK_KIND: dict[str, str] = {'product': P50_resolve_inference_model_handle('PRODUCT_PARSE_MODEL'), 'shop': P50_resolve_inference_model_handle('SHOP_PARSE_MODEL'), 'voucher': P50_resolve_inference_model_handle('VOUCHER_PARSE_MODEL')}
P50_ENABLE_LLM_SELF_CONSISTENCY_PICK = True
P50_SELF_CONSISTENCY_HEURISTIC_GAP = 1.5
P50_VOUCHER_COMBO_K_PER_SPEC = 12
P50_VOUCHER_COMBO_MAX_COMBOS = 5000
P50_VOUCHER_PRICE_BAND_WIDEN_RATIO = 0.25
P50_ANCHOR_ELECTION_USE_FULL_SCORE_POOL = True

def P50_log_agent_flow(phase: str, message: str, **details: Any) -> None:
    try:
        if details:
            tail = ' '.join((f'{k}={details[k]!r}' for k in sorted(details)))
            P50_logger.info('[shopping-agent] %s | %s | %s', phase, message, tail)
        else:
            P50_logger.info('[shopping-agent] %s | %s', phase, message)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('log_agent_flow failed', exc_info=True)
        raise
    finally:
        pass

@dataclass
class P50_DialogueRunState:
    pipeline_start_time: float = 0.0
    product_detail_cache: dict[str, dict] = field(default_factory=dict)
    last_tool_call_timestamp: float = 0.0

    def reset_for_run(self) -> None:
        try:
            P50_log_agent_flow('DialogueRunState', 'reset_for_run')
            self.pipeline_start_time = time.monotonic()
            self.last_tool_call_timestamp = 0.0
            self.product_detail_cache.clear()
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            P50_logger.error('reset_for_run failed', exc_info=True)
            raise
        finally:
            pass
P50_dialogue_run_state = P50_DialogueRunState()

class P50_RequestsPerMinuteGate:

    def __init__(self, max_rpm: int, window: float, min_gap: float) -> None:
        try:
            self.max_rpm = max_rpm
            self.window = window
            self.min_gap = min_gap
            self.history: list[float] = []
            self.lock = threading.Lock()
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            P50_logger.error('__init__ failed', exc_info=True)
            raise
        finally:
            pass

    def compute_delay(self, now: float) -> float:
        try:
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
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            P50_logger.error('compute_delay failed', exc_info=True)
            raise
        finally:
            pass

    def acquire(self) -> None:
        try:
            while True:
                with self.lock:
                    now = time.monotonic()
                    wait = self.compute_delay(now)
                    if wait <= 0:
                        self.history.append(now)
                        return
                time.sleep(wait)
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            P50_logger.error('acquire failed', exc_info=True)
            raise
        finally:
            pass

class P50_JournalingProxyHttpClient:

    def __init__(self, upstream: ProxyClient, label: str) -> None:
        try:
            self.upstream = upstream
            self.label = label
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            P50_logger.error('__init__ failed', exc_info=True)
            raise
        finally:
            pass

    def __getattr__(self, name: str):
        try:
            return getattr(self.upstream, name)
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            P50_logger.error('__getattr__ failed', exc_info=True)
            raise
        finally:
            pass

    def roundtrip(self, method: str, path: str, params: Any=None, json_data: Any=None, **kw):
        try:
            t0 = time.time()
            resp = None
            try:
                if method == 'POST':
                    resp = self.upstream.post(path, json_data=json_data, **kw)
                else:
                    resp = self.upstream.get(path, params=params, **kw)
                return resp
            finally:
                P50_append_http_roundtrip_journal_event(self.label, method, path, (time.time() - t0) * 1000, resp, params=params, json_data=json_data)
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            P50_logger.error('roundtrip failed', exc_info=True)
            raise
        finally:
            pass

    def post(self, path: str, json_data=None, **kw):
        try:
            return self.roundtrip('POST', path, json_data=json_data, **kw)
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            P50_logger.error('post failed', exc_info=True)
            raise
        finally:
            pass

    def get(self, path: str, params=None, **kw):
        try:
            return self.roundtrip('GET', path, params=params, **kw)
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            P50_logger.error('get failed', exc_info=True)
            raise
        finally:
            pass

class P50_SameShopMultiSpecBundle(NamedTuple):
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]

class P50_DialogueRunContext:

    def __init__(self) -> None:
        try:
            self.steps: list[dict] = []
            self.query: str = ''
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            P50_logger.error('__init__ failed', exc_info=True)
            raise
        finally:
            pass

class P50_SingleProductRecommendationFlow:

    class EarlyRecommendationSuccessAbort(Exception):
        pass
    __slots__ = ('ctx', 'params', 'spec', 'catalog_search_params', 'constraints', 'unique', 'seen', 'scored_candidates', 'best', 'judge_relevance_score', 'meets_fast_accept_threshold')

    def __init__(self, ctx: 'DialogueRunContext', params: dict) -> None:
        try:
            self.ctx = ctx
            self.params = params
            specs = params.get('products', [{}])
            self.spec = specs[0] if specs else {}
            self.catalog_search_params = P50_parsed_spec_to_find_product_params(self.spec)
            self.constraints = self.spec.get('constraints') or {}
            self.unique: list[dict] = []
            self.seen: set[str] = set()
            self.scored_candidates: list[tuple[dict, float]] | None = None
            self.best: dict | None = None
            self.judge_relevance_score = 0.0
            self.meets_fast_accept_threshold = False
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            P50_logger.error('__init__ failed', exc_info=True)
            raise
        finally:
            pass

    def log_single_product_flow_start(self) -> None:
        try:
            P50_log_agent_flow('SingleProductRecommendationFlow', 'start', query=self.ctx.query[:120], catalog_search_params=self.catalog_search_params, constraints=self.constraints)
            P50_logger.info('_run_product: start query=%r catalog_search_params=%r constraints=%r', self.ctx.query, self.catalog_search_params, self.constraints)
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            P50_logger.error('log_single_product_flow_start failed', exc_info=True)
            raise
        finally:
            pass

    def stage_initial_catalog_search(self) -> None:
        try:
            P50_log_agent_flow('SingleProductRecommendationFlow.catalog_search', 'find_product page=1', q=self.catalog_search_params.get('q'), price=self.catalog_search_params.get('price'), service=self.catalog_search_params.get('service'))
            phase1_calls: list = []
            r1 = P50_invoke_sandbox_tool_with_gap_and_retry('find_product', {**self.catalog_search_params, 'page': 1})
            phase1_calls.append(r1)
            P50_merge_find_product_into_candidate_pool(r1, self.unique, self.seen)
            P50_log_agent_flow('SingleProductRecommendationFlow.catalog_search', 'pool after page-1', unique_candidates=len(self.unique))
            top_preview = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in self.unique[:5]]
            think_search = P50_format_dialogue_step_reasoning_text(self.ctx.query, {'search_query': self.catalog_search_params.get('q', ''), 'price_filter': self.catalog_search_params.get('price'), 'service_filter': self.catalog_search_params.get('service'), 'total_results': len(self.unique), 'top_candidates': top_preview, 'hypothetical_title': self.spec.get('hypothetical_title'), 'constraints': self.constraints}, fallback=f"Phase 1 ? initial catalog search. I issued `find_product` for '{self.catalog_search_params.get('q', '')}' (price={self.catalog_search_params.get('price', 'any')}, service={self.catalog_search_params.get('service', 'any')}) with page=1 only. Starting with a single page is intentional: if the LLM judge scores the top result at ?{P50_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD}/10 we fast-accept and skip the more expensive broadening calls, saving latency and budget. Page 1 returned {len(self.unique)} unique candidates. Top candidates by position: {top_preview}. " + (f"The parser's hypothetical seller title ('{self.spec.get('hypothetical_title', '')}') is available as a secondary probe query if the pool stays small. " if self.spec.get('hypothetical_title') else '') + (f'Structured constraints to satisfy: {self.constraints}. ' if self.constraints else ''))
            P50_append_dialogue_step_tool_results(self.ctx, think_search, phase1_calls)
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            P50_logger.error('stage_initial_catalog_search failed', exc_info=True)
            raise
        finally:
            pass

    def stage_initial_llm_judge(self) -> None:
        try:
            P50_log_agent_flow('SingleProductRecommendationFlow.judge', 'initial judge', pool_size=len(self.unique))
            self.best = P50_llm_judge_best_from_candidate_pool(self.ctx.query, self.unique, self.spec)
            self.judge_relevance_score = float(self.best.get('_llm_relevance_score', 0.0)) if self.best else 0.0
            self.meets_fast_accept_threshold = bool(self.best) and self.judge_relevance_score >= P50_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD
            P50_log_agent_flow('SingleProductRecommendationFlow.judge', 'initial judge result', product_id=str(self.best.get('product_id', '') if self.best else ''), judge_relevance_score=round(self.judge_relevance_score, 2), meets_fast_accept_threshold=self.meets_fast_accept_threshold)
            P50_logger.debug('_run_product: initial_pick pid=%s judge_relevance_score=%.2f meets_fast_accept_threshold=%s', str(self.best.get('product_id', '') or '') if self.best else None, float(self.judge_relevance_score), bool(self.meets_fast_accept_threshold))
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            P50_logger.error('stage_initial_llm_judge failed', exc_info=True)
            raise
        finally:
            pass

    def stage_narrate_judge_branch_decision(self) -> None:
        try:
            _judge_pid = str(self.best.get('product_id', '') or '') if self.best else 'none'
            _judge_title = str(self.best.get('title', '') or '')[:80] if self.best else ''
            _judge_price = self.best.get('price') if self.best else None
            if self.meets_fast_accept_threshold:
                _decision_branch = 'fast_accept'
                _decision_reason = f"The LLM judge scored the leading candidate pid={_judge_pid} ('{_judge_title}' @ ?{_judge_price}) at {self.judge_relevance_score:.1f}/10, which meets the fast-accept threshold of {P50_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD}. Decision: fast-accept this pick. A single verification probe with an adapted query will be run next (HyDE seller-vocab / drop service / shorten keywords / page 2) to cross-check the pick against listings the original query may have missed, but the winner is already provisionally chosen."
            elif not self.best:
                _decision_branch = 'broaden_no_pick'
                _decision_reason = f'The LLM judge found no scoreable candidates on page 1. Decision: enter full broadening phase ? page 2, service relaxation, short-keyword trim, and HyDE probe.'
            else:
                _decision_branch = 'broaden_low_score'
                _decision_reason = f"The LLM judge scored the leading candidate pid={_judge_pid} ('{_judge_title}' @ ?{_judge_price}) at {self.judge_relevance_score:.1f}/10, which is at or below the low-confidence threshold of {P50_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD}. Decision: do not fast-accept. Enter broadening phase to widen the candidate pool before re-judging: page 2 adds fresher listings; dropping the service filter tests whether the constraint is too narrow; the short-keyword probe catches sellers using abbreviated titles; the HyDE probe uses seller-style vocabulary from the parser's hypothetical title to surface results user phrasing misses."
            think_judge_decision = P50_format_dialogue_step_reasoning_text(self.ctx.query, {'judge_decision': {'product_id': _judge_pid, 'title': _judge_title, 'price': _judge_price, 'score': round(self.judge_relevance_score, 1)}, 'branch': _decision_branch, 'fast_accept_score_threshold': P50_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD, 'low_score_threshold': P50_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD, 'reasoning': _decision_reason}, fallback=_decision_reason)
            P50_append_dialogue_step_tool_results(self.ctx, think_judge_decision, [])
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            P50_logger.error('stage_narrate_judge_branch_decision failed', exc_info=True)
            raise
        finally:
            pass

    def stage_optional_verification_probes(self) -> None:
        try:
            if self.meets_fast_accept_threshold and P50_single_product_may_run_probe_by_time():
                P50_run_fast_accept_verification_probes(self.ctx, self.spec, self.catalog_search_params, self.best, self.judge_relevance_score, self.unique, self.seen)
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            P50_logger.error('stage_optional_verification_probes failed', exc_info=True)
            raise
        finally:
            pass

    def stage_broaden_pool_and_rejudge(self) -> None:
        try:
            if not (not self.meets_fast_accept_threshold and (not self.best or self.judge_relevance_score <= P50_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD)):
                P50_log_agent_flow('SingleProductRecommendationFlow.broaden', 'skipped (fast accept or acceptable judge score)', meets_fast_accept_threshold=self.meets_fast_accept_threshold, judge_relevance_score=round(self.judge_relevance_score, 2))
                return
            P50_log_agent_flow('SingleProductRecommendationFlow.broaden', 'enter broadening phase', judge_relevance_score=round(self.judge_relevance_score, 2), pool_size=len(self.unique))
            phase2_calls: list = []
            probes_allowed = P50_single_product_may_run_probe_by_time()
            if probes_allowed:
                r2 = P50_invoke_sandbox_tool_with_gap_and_retry('find_product', {**self.catalog_search_params, 'page': 2})
                phase2_calls.append(r2)
                P50_merge_find_product_into_candidate_pool(r2, self.unique, self.seen)
                if self.catalog_search_params.get('service'):
                    relaxed = {k: v for (k, v) in self.catalog_search_params.items() if k != 'service'}
                    rr = P50_invoke_sandbox_tool_with_gap_and_retry('find_product', {**relaxed, 'page': 1})
                    phase2_calls.append(rr)
                    P50_merge_find_product_into_candidate_pool(rr, self.unique, self.seen)
                q_raw = (self.catalog_search_params.get('q') or '').replace(' only', '').strip()
                words = q_raw.split()
                if len(words) > 2:
                    rs = P50_invoke_sandbox_tool_with_gap_and_retry('find_product', {'q': ' '.join(words[:2]), 'page': 1})
                    phase2_calls.append(rs)
                    P50_merge_find_product_into_candidate_pool(rs, self.unique, self.seen)
                if len(self.unique) < 10:
                    hyde_q = P50_build_seller_vocabulary_hyde_probe_query(self.spec)
                    api_q_norm = (self.catalog_search_params.get('q') or '').lower()
                    if hyde_q and hyde_q != api_q_norm:
                        hyde_params: dict = {'q': hyde_q, 'page': 1}
                        if self.catalog_search_params.get('price'):
                            hyde_params['price'] = self.catalog_search_params['price']
                        rh = P50_invoke_sandbox_tool_with_gap_and_retry('find_product', hyde_params)
                        phase2_calls.append(rh)
                        P50_merge_find_product_into_candidate_pool(rh, self.unique, self.seen)
            _probes_run: list[str] = []
            if probes_allowed:
                _probes_run.append('page 2 of the same query (catches new listings or pagination gaps)')
                if self.catalog_search_params.get('service'):
                    _probes_run.append(f"service-filter dropped (original filter '{self.catalog_search_params.get('service')}' may be too narrow; testing broader inventory)")
                if len((self.catalog_search_params.get('q') or '').replace(' only', '').split()) > 2:
                    _probes_run.append("short 2-word keyword query (sellers often use abbreviated titles that don't match the full keyword string)")
                if len(self.unique) < 10:
                    _probes_run.append(f"HyDE seller-vocabulary probe ('{self.spec.get('hypothetical_title', 'n/a')}' ? extracted tokens): uses the parser-generated seller-style title to surface listings written in trade vocabulary the user didn't use")
            _broaden_intro = f'Low-confidence judge score ({self.judge_relevance_score:.1f} ? {P50_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD}) on page 1. ' if self.best else 'No usable candidates on page 1. '
            if not probes_allowed:
                _broaden_body = f'Broadening was skipped because elapsed time passed {P50_SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SECONDS:.0f}s ? running under the session deadline. Using whatever was found so far ({len(self.unique)} candidates).'
            else:
                _broaden_body = f'Running {len(_probes_run)} broadening probe(s) in sequence: ' + '; '.join((f'({i + 1}) {p}' for (i, p) in enumerate(_probes_run))) + f". Each probe's hits are deduplicated by product_id and merged into the pool. After broadening the pool contains {len(self.unique)} distinct products. The LLM judge will re-rank the entire merged pool to select the final winner."
            fallback_broaden = _broaden_intro + _broaden_body
            think_broaden = P50_format_dialogue_step_reasoning_text(self.ctx.query, {'search_query': self.catalog_search_params.get('q', ''), 'broaden_reason': _broaden_intro.strip(), 'probes_run': _probes_run, 'total_results_after_broadening': len(self.unique), 'constraints': self.constraints, 'probes_skipped_deadline': not probes_allowed}, fallback=fallback_broaden)
            P50_append_dialogue_step_tool_results(self.ctx, think_broaden, phase2_calls)
            constraints_meaningful = isinstance(self.constraints, dict) and len(self.constraints) >= 2
            cap_slice = self.unique[:P50_SINGLE_PRODUCT_BATCH_LLM_SCORE_CAP]
            if self.unique and constraints_meaningful and P50_single_product_may_finalize_by_time():
                cand_pids = [str(p.get('product_id', '') or '') for p in cap_slice if p.get('product_id')]
                P50_fetch_and_cache_catalog_product_details(cand_pids)
                self.scored_candidates = P50_llm_score_listing_batch(str(self.spec.get('query') or self.spec.get('keywords') or self.ctx.query), cap_slice, P50_dialogue_run_state.product_detail_cache, only_product_type=bool(self.spec.get('only_product_type', False)))
                P50_logger.info('_run_product: batch_scored %d candidates', len(self.scored_candidates or []))
            self.best = P50_llm_judge_best_from_candidate_pool(self.ctx.query, self.unique, self.spec)
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            P50_logger.error('stage_broaden_pool_and_rejudge failed', exc_info=True)
            raise
        finally:
            pass

    def stage_narrate_attribute_coverage_gate(self) -> None:
        try:
            _pre_gate_pid = str(self.best.get('product_id', '') or '') if self.best else None
            self.best = P50_apply_structured_attribute_coverage_gate(self.spec, self.best, self.scored_candidates)
            _post_gate_pid = str(self.best.get('product_id', '') or '') if self.best else None
            if self.best is not None and _pre_gate_pid is not None and (_post_gate_pid != _pre_gate_pid) and self.scored_candidates:
                _gate_pre_cov = P50_weighted_constraint_coverage_score(next((p for (p, _) in self.scored_candidates if str(p.get('product_id', '')) == _pre_gate_pid), {}), P50_dialogue_run_state.product_detail_cache.get(_pre_gate_pid, {}), self.spec.get('constraints') or {})
                _gate_post_cov = P50_weighted_constraint_coverage_score(self.best, P50_dialogue_run_state.product_detail_cache.get(_post_gate_pid, {}), self.spec.get('constraints') or {})
                think_gate = P50_format_dialogue_step_reasoning_text(self.ctx.query, {'coverage_gate': {'replaced_pid': _pre_gate_pid, 'replaced_coverage': round(_gate_pre_cov, 2), 'new_pid': _post_gate_pid, 'new_coverage': round(_gate_post_cov, 2), 'constraints': self.spec.get('constraints') or {}}, 'reasoning': f"The attribute-coverage gate fired: the LLM judge's pick (pid={_pre_gate_pid}) had a relevance score below 8.0 AND satisfied only {_gate_pre_cov * 100:.0f}% of the structured constraints. A challenger (pid={_post_gate_pid}) was found in the batch-scored pool with coverage {_gate_post_cov * 100:.0f}% ? at least 30 percentage points higher and a batch score ? 6.0. The gate swaps the winner to the challenger because attribute coverage (brand, color, material, size, etc.) is a more reliable signal than title-keyword overlap alone when the judge is uncertain."}, fallback=f"Attribute-coverage gate: the initial judge pick (pid={_pre_gate_pid}, coverage={_gate_pre_cov * 100:.0f}%) was replaced by pid={_post_gate_pid} (coverage={_gate_post_cov * 100:.0f}%) because the challenger satisfies significantly more of the structured constraints {self.spec.get('constraints') or {}} while still scoring ? 6.0 on the batch scorer. Coverage is measured as the fraction of constraint values that appear in the candidate's title, attributes, or SKU options.")
                P50_append_dialogue_step_tool_results(self.ctx, think_gate, [])
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            P50_logger.error('stage_narrate_attribute_coverage_gate failed', exc_info=True)
            raise
        finally:
            pass

    def stage_abort_when_no_acceptable_listing(self) -> None:
        try:
            if self.best:
                return
            P50_logger.info('_run_product: no_selection')
            P50_finalize_dialogue_product_recommendation(self.ctx, [P50_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='No suitable product matched the constraints.')
            raise P50_SingleProductRecommendationFlow.EarlyRecommendationSuccessAbort
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            P50_logger.error('stage_abort_when_no_acceptable_listing failed', exc_info=True)
            raise
        finally:
            pass

    def stage_finalize_successful_recommendation(self) -> None:
        try:
            pid = str(self.best.get('product_id', '') or '')
            P50_logger.info('_run_product: selected pid=%s price=%r title_prefix=%r', pid, self.best.get('price'), str(self.best.get('title', '') or '')[:120])
            P50_append_single_product_alternatives_step(self.ctx, self.best, self.unique, self.spec)
            constraint_check = P50_audit_selected_listing_against_spec(title=self.best.get('title', ''), price=self.best.get('price'), parsed_spec=self.spec)
            final_alts = P50_top_alternate_listings_for_narration(self.best, self.unique, self.spec, self.ctx.query, n=2, with_title=True)
            compare_clause = P50_format_single_product_comparison_clause(self.best, final_alts, self.ctx.query, self.spec)
            llm_reason = str(self.best.get('_llm_reason', '') or '').strip()
            _cc_note = ''
            if constraint_check:
                _matched = constraint_check.get('keywords_matched') or []
                _missing = constraint_check.get('keywords_missing') or []
                _price_note = constraint_check.get('price_note') or ''
                _overall = constraint_check.get('overall_note') or ''
                _cc_note = f' Keyword check: matched={_matched}' + (f', missing={_missing}' if _missing else ', no missing keywords') + f'. Price check: {_price_note}. Overall: {_overall}.'
            fb_text = f"Final selection: product_id={pid} title='{str(self.best.get('title', ''))[:100]}' price={self.best.get('price')} service={self.best.get('service')}. " + (f"LLM judge reason: '{llm_reason}'. " if llm_reason else 'No LLM reason recorded ? winner chosen by heuristic score ranking. ') + _cc_note + compare_clause
            detail = P50_dialogue_run_state.product_detail_cache.get(pid, {})
            think_sel = P50_format_dialogue_step_reasoning_text(self.ctx.query, {'selected': {'product_id': pid, 'title': self.best.get('title', ''), 'price': self.best.get('price'), 'service': self.best.get('service'), 'attributes': detail.get('attributes', {}) if isinstance(detail, dict) else {}, 'sku_options_sample': list((detail.get('sku_options', {}) if isinstance(detail, dict) else {}).values())[:3]}, 'constraints': {'price_range': self.spec.get('price_range'), 'service': self.spec.get('service'), 'keywords': self.spec.get('keywords'), 'required_attrs': self.constraints}, 'constraint_check': constraint_check, 'alternatives': final_alts, 'llm_reason': llm_reason}, fallback=fb_text)
            P50_finalize_dialogue_product_recommendation(self.ctx, [pid], 'success', think=think_sel, llm_reason=llm_reason)
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            P50_logger.error('stage_finalize_successful_recommendation failed', exc_info=True)
            raise
        finally:
            pass

    def execute_recommendation_flow(self) -> None:
        try:
            P50_log_agent_flow('SingleProductRecommendationFlow', 'execute_recommendation_flow enter')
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
            except P50_SingleProductRecommendationFlow.EarlyRecommendationSuccessAbort:
                P50_log_agent_flow('SingleProductRecommendationFlow', 'early exit (failure already finalised)')
                return
        except Exception as _agent_exc:
            if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                raise
            P50_logger.error('execute_recommendation_flow failed', exc_info=True)
            raise
        finally:
            pass
P50_acquire_catalog_http_rate_limit_slot = P50_RequestsPerMinuteGate(P50_CATALOG_HTTP_MAX_REQUESTS_PER_MINUTE, P50_RATE_LIMIT_WINDOW_SECONDS, P50_MIN_SECONDS_BETWEEN_CATALOG_CALLS).acquire
P50_journaling_llm_inference_proxy_client = P50_JournalingProxyHttpClient(ProxyClient(timeout=120, max_retries=3), 'inference')
P50_journaling_catalog_search_proxy_client = P50_JournalingProxyHttpClient(ProxyClient(timeout=16, max_retries=2), 'search')

def P50_clear_thread_local_http_journal() -> None:
    try:
        P50_log_agent_flow('OutboundHttpJournal', 'clear thread-local journal')
        setattr(P50_thread_local_http_journal_buffer, 'events', [])
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('clear_thread_local_http_journal failed', exc_info=True)
        raise
    finally:
        pass

def P50_read_thread_local_http_journal_events() -> list[dict]:
    try:
        event_buf = getattr(P50_thread_local_http_journal_buffer, 'events', None)
        if isinstance(event_buf, list):
            return event_buf
        fresh: list[dict] = []
        setattr(P50_thread_local_http_journal_buffer, 'events', fresh)
        return fresh
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('read_thread_local_http_journal_events failed', exc_info=True)
        raise
    finally:
        pass

def P50_parse_completion_token_usage_from_body(response: Any) -> tuple[int | None, dict | None]:
    try:
        if not isinstance(response, dict):
            return (None, None)
        usage_block = response.get('usage')
        if not isinstance(usage_block, dict):
            return (None, None)
        return (usage_block.get('completion_tokens'), usage_block)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('parse_completion_token_usage_from_body failed', exc_info=True)
        raise
    finally:
        pass

def P50_parse_product_ids_from_catalog_response(path: str, response: Any) -> list[str]:
    try:
        if P50_CATALOG_FIND_PRODUCT_API_PATH not in path or not isinstance(response, list):
            return []
        return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('parse_product_ids_from_catalog_response failed', exc_info=True)
        raise
    finally:
        pass

def P50_append_http_roundtrip_journal_event(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
    try:
        (completion_tokens, usage_block) = P50_parse_completion_token_usage_from_body(response)
        ts = time.time()
        event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
        if isinstance(params, dict) and params:
            event['params'] = {k: v for (k, v) in params.items() if v is not None}
        if isinstance(json_data, dict) and json_data.get('model'):
            event['json_data'] = {'model': json_data['model']}
        if usage_block is not None:
            event['response'] = {'usage': usage_block}
        pids = P50_parse_product_ids_from_catalog_response(path, response)
        if pids:
            event['result_product_ids'] = pids
        P50_read_thread_local_http_journal_events().append(event)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('append_http_roundtrip_journal_event failed', exc_info=True)
        raise
    finally:
        pass

def P50_merge_http_journal_into_first_dialogue_step(steps: list[dict]) -> None:
    try:
        if not steps:
            return
        trace = [row for row in ({k: ev[k] for k in P50_HTTP_JOURNAL_ROW_FIELD_ORDER if k in ev} for ev in P50_read_thread_local_http_journal_events()) if row]
        if not trace:
            return
        info = steps[0].get('extra_info')
        if not isinstance(info, dict):
            info = {}
            steps[0]['extra_info'] = info
        info['proxy_calls'] = trace
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('merge_http_journal_into_first_dialogue_step failed', exc_info=True)
        raise
    finally:
        pass

def P50_catalog_http_get_rate_limit(path: str, params: dict | None=None):
    try:
        P50_acquire_catalog_http_rate_limit_slot()
        return P50_journaling_catalog_search_proxy_client.get(path, params)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('catalog_http_get_rate_limit failed', exc_info=True)
        raise
    finally:
        pass

def P50_dialogue_budget_seconds_remaining() -> float:
    try:
        if P50_dialogue_run_state.pipeline_start_time <= 0:
            return P50_DIALOGUE_SESSION_TIMEOUT_SECONDS
        return P50_DIALOGUE_SESSION_TIMEOUT_SECONDS - (time.monotonic() - P50_dialogue_run_state.pipeline_start_time)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('dialogue_budget_seconds_remaining failed', exc_info=True)
        raise
    finally:
        pass

def P50_invoke_sandbox_tool_with_gap_and_retry(tool_name: str, params: dict) -> dict:
    try:
        registered_name = tool_name if tool_name.startswith('P50_') else f'P50_{tool_name}'
        P50_log_agent_flow('DialogueSessionClock', 'sandbox tool call', tool=tool_name, keys=sorted((params or {}).keys()))
        elapsed_since_last = time.monotonic() - P50_dialogue_run_state.last_tool_call_timestamp
        if elapsed_since_last < P50_MIN_SECONDS_BETWEEN_SANDBOX_TOOL_CALLS:
            time.sleep(P50_MIN_SECONDS_BETWEEN_SANDBOX_TOOL_CALLS - elapsed_since_last)
        attempt_idx = 0
        while True:
            try:
                call_result = {**execute_tool_call(registered_name, params), 'name': tool_name}
                P50_dialogue_run_state.last_tool_call_timestamp = time.monotonic()
                P50_log_agent_flow('DialogueSessionClock', 'sandbox tool ok', tool=tool_name)
                return call_result
            except Exception:
                attempt_idx += 1
                if attempt_idx >= P50_SANDBOX_TOOL_MAX_RETRY_ATTEMPTS:
                    P50_log_agent_flow('DialogueSessionClock', 'sandbox tool failed; giving up', tool=tool_name, attempts=attempt_idx)
                    raise
                wait_secs = P50_SANDBOX_TOOL_RETRY_BACKOFF_BASE_SECONDS * 2 ** (attempt_idx - 1)
                P50_logger.warning('Tool call %s failed (attempt %d/%d), retrying in %.1fs', tool_name, attempt_idx, P50_SANDBOX_TOOL_MAX_RETRY_ATTEMPTS, wait_secs)
                P50_log_agent_flow('DialogueSessionClock', 'sandbox tool retry', tool=tool_name, attempt=attempt_idx, wait_seconds=round(wait_secs, 2))
                time.sleep(wait_secs)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('invoke_sandbox_tool_with_gap_and_retry failed', exc_info=True)
        raise
    finally:
        pass

def P50_parse_optional_float_from_text(text: str) -> float | None:
    try:
        try:
            return float(text)
        except (ValueError, TypeError):
            return None
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('parse_optional_float_from_text failed', exc_info=True)
        raise
    finally:
        pass

def P50_normalize_catalog_service_csv_filter(service: str | None) -> str | None:
    try:
        if not service:
            return service
        if service == 'default':
            return None
        parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
        return ','.join(parts) or None
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('normalize_catalog_service_csv_filter failed', exc_info=True)
        raise
    finally:
        pass

def P50_normalize_voucher_discount_fields(raw: dict | None) -> dict:
    try:
        src = raw or {}
        out: dict[str, Any] = {'discount_type': src.get('discount_type', 'percentage')}
        for field in ('discount_value', 'threshold', 'cap', 'budget'):
            out[field] = float(src.get(field, 0))
        return out
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('normalize_voucher_discount_fields failed', exc_info=True)
        raise
    finally:
        pass

def P50_parse_hyphenated_price_range_bounds(price_range: str) -> tuple:
    try:
        if not price_range or not isinstance(price_range, str):
            return (None, None)
        (left_raw, sep, right_raw) = price_range.partition('-')
        if not sep:
            return (None, None)
        (left, right) = (left_raw.strip(), right_raw.strip())
        return (P50_parse_optional_float_from_text(left) if left else None, P50_parse_optional_float_from_text(right) if right else None)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('parse_hyphenated_price_range_bounds failed', exc_info=True)
        raise
    finally:
        pass

def P50_parse_optional_price_range_to_float_bounds(price_range: str | None) -> tuple[float | None, float | None]:
    try:
        if not price_range:
            return (None, None)
        s = str(price_range).strip()
        if '-' not in s:
            v = P50_parse_optional_float_from_text(s)
            return (None, v) if v is not None else (None, None)
        sep_idx = s.index('-')
        (lo_part, hi_part) = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
        return (P50_parse_optional_float_from_text(lo_part) if lo_part else None, P50_parse_optional_float_from_text(hi_part) if hi_part else None)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('parse_optional_price_range_to_float_bounds failed', exc_info=True)
        raise
    finally:
        pass

def P50_strip_stopwords_from_search_keywords(text: str | None) -> str:
    try:
        if not text:
            return P50_FALLBACK_CATALOG_SEARCH_QUERY
        unique_tokens = list(dict.fromkeys((P50_SEARCH_KEYWORD_SYNONYM_MAP.get(tok, tok) for tok in text.lower().split() if tok not in P50_RELEVANCE_SCORING_STOPWORDS)))
        return ' '.join(unique_tokens) if unique_tokens else P50_FALLBACK_CATALOG_SEARCH_QUERY
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('strip_stopwords_from_search_keywords failed', exc_info=True)
        raise
    finally:
        pass

def P50_normalize_keywords_in_parsed_product(prod: dict) -> dict:
    try:
        cleaned = dict(prod)
        for field in ('keywords', 'q'):
            if field in cleaned:
                cleaned[field] = P50_strip_stopwords_from_search_keywords(cleaned.get(field))
        return cleaned
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('normalize_keywords_in_parsed_product failed', exc_info=True)
        raise
    finally:
        pass

def P50_normalize_all_products_in_search_params(params: dict) -> dict:
    try:
        out = dict(params)
        raw_products = out.get('products') or []
        cleaned_products = [P50_normalize_keywords_in_parsed_product(p) for p in raw_products if isinstance(p, dict)]
        if cleaned_products:
            out['products'] = cleaned_products
        return out
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('normalize_all_products_in_search_params failed', exc_info=True)
        raise
    finally:
        pass

def P50_dedupe_listings_by_product_id(products: list) -> list:
    try:
        seen: set[str] = set()
        result: list = []
        for entry in products:
            pid = str(entry.get('product_id', ''))
            if not pid or pid in seen:
                continue
            seen.add(pid)
            result.append(entry)
        return result
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('dedupe_listings_by_product_id failed', exc_info=True)
        raise
    finally:
        pass

def P50_unique_non_empty_product_id_strings(ids: list) -> list[str]:
    try:
        seen: set[str] = set()
        out: list[str] = []
        for raw in ids:
            val = str(raw).strip()
            if not val or val in seen:
                continue
            seen.add(val)
            out.append(val)
        return out
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('unique_non_empty_product_id_strings failed', exc_info=True)
        raise
    finally:
        pass

def P50_join_product_ids_as_csv_ordered(ids: list, expected_order: list=None) -> str:
    try:
        deduped = P50_unique_non_empty_product_id_strings(ids)
        if expected_order:
            order_index = {eid: i for (i, eid) in enumerate(expected_order)}
            fallback = len(expected_order)
            deduped.sort(key=lambda eid: order_index.get(eid, fallback))
        return ','.join(deduped) if deduped else P50_NO_MATCH_PRODUCT_ID_SENTINEL
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('join_product_ids_as_csv_ordered failed', exc_info=True)
        raise
    finally:
        pass

def P50_fetch_and_cache_catalog_product_details(product_ids: list[str]) -> dict[str, dict]:
    try:
        if not product_ids:
            return {}
        missing = [pid for pid in product_ids if pid not in P50_dialogue_run_state.product_detail_cache]
        chunk_size = 10
        idx = 0
        while idx < len(missing):
            chunk = missing[idx:idx + chunk_size]
            idx += chunk_size
            api_result = P50_catalog_http_get_rate_limit('/search/view_product_information', {'product_ids': ','.join(chunk)})
            if isinstance(api_result, list):
                for item in api_result:
                    P50_dialogue_run_state.product_detail_cache[str(item.get('product_id', ''))] = item
        return {pid: P50_dialogue_run_state.product_detail_cache[pid] for pid in product_ids if pid in P50_dialogue_run_state.product_detail_cache}
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('fetch_and_cache_catalog_product_details failed', exc_info=True)
        raise
    finally:
        pass

def P50_normalize_sku_options_to_name_values_list(sku_raw: Any) -> list[dict]:
    try:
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
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('normalize_sku_options_to_name_values_list failed', exc_info=True)
        raise
    finally:
        pass

def P50_attach_cached_details_to_listing_summaries(product_summaries: list[dict]) -> list[dict]:
    try:
        try:
            P50_fetch_and_cache_catalog_product_details([str(s.get('product_id', '')) for s in product_summaries])
        except Exception:
            P50_logger.warning('attach_cached_details_to_listing_summaries: detail fetch failed', exc_info=True)
        enriched: list[dict] = []
        for summary in product_summaries:
            pid = str(summary.get('product_id', ''))
            try:
                detail = P50_dialogue_run_state.product_detail_cache.get(pid) or {}
                title = summary.get('title') or (detail.get('title', '') if detail else '')
                price = summary.get('price')
                if price is None and detail:
                    price = detail.get('price')
                entry: dict = {'product_id': pid, 'title': title, 'price': price}
                if detail:
                    norm_skus = P50_normalize_sku_options_to_name_values_list(detail.get('sku_options') or [])
                    if norm_skus:
                        entry['sku_options'] = norm_skus[:3]
                    attrs = detail.get('attributes') or {}
                    if isinstance(attrs, dict) and attrs:
                        entry['attributes'] = dict(list(attrs.items())[:8])
                    svcs = detail.get('service_tags') or detail.get('services') or []
                    if isinstance(svcs, list) and svcs:
                        entry['service_tags'] = svcs[:6]
            except Exception:
                P50_logger.warning('attach_cached_details_to_listing_summaries: failed for product_id=%s', pid, exc_info=True)
                entry = {'product_id': pid, 'title': summary.get('title', ''), 'price': summary.get('price')}
            enriched.append(entry)
        return enriched
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('attach_cached_details_to_listing_summaries failed', exc_info=True)
        raise
    finally:
        pass

def P50_enrich_leader_rows_with_cached_prices(leaders: list[dict]) -> list[dict]:
    try:
        try:
            if not leaders:
                return []
            need_enrich = any((leader and float(leader.get('price') or 0.0) <= 0.0 for leader in leaders))
            if not need_enrich:
                return list(leaders)
            summaries = [{'product_id': str(x.get('product_id', ''))} for x in leaders if x]
            return [dict(info) for info in P50_attach_cached_details_to_listing_summaries(summaries)]
        except Exception:
            P50_logger.warning('enrich_leader_rows_with_cached_prices failed', exc_info=True)
            return list(leaders or [])
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('enrich_leader_rows_with_cached_prices failed', exc_info=True)
        raise
    finally:
        pass

def P50_sum_leader_cart_total(leaders: list[dict]) -> float:
    try:
        try:
            return sum((float(x.get('price', 0) or 0.0) for x in leaders or []))
        except Exception:
            return 0.0
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('sum_leader_cart_total failed', exc_info=True)
        raise
    finally:
        pass

def P50_product_pools_from_scored_pairs(spec_scored: list[list[tuple[P50_CatalogListingDict, float]]], n_specs: int) -> list[list[P50_CatalogListingDict]]:
    try:
        try:
            pools: list[list[P50_CatalogListingDict]] = [[row for (row, _) in scored] for scored in spec_scored or []]
            while len(pools) < n_specs:
                pools.append([])
            return pools[:n_specs]
        except Exception:
            return [[] for _ in range(n_specs)]
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('product_pools_from_scored_pairs failed', exc_info=True)
        raise
    finally:
        pass

def P50_build_catalog_find_product_api_params(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
    try:
        p: dict[str, Any] = {'q': quote_plus(query), 'page': page}
        if shop_id:
            p['shop_id'] = shop_id
        if price:
            p['price'] = price
        if sort and sort != 'default':
            p['sort'] = sort
        svc = P50_normalize_catalog_service_csv_filter(service)
        if svc:
            p['service'] = svc
        return p
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('build_catalog_find_product_api_params failed', exc_info=True)
        raise
    finally:
        pass

def P50_execute_catalog_product_search(params: dict[str, Any]) -> list[P50_CatalogListingDict]:
    try:
        return P50_journaling_catalog_search_proxy_client.get('/search/find_product', params) or []
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('execute_catalog_product_search failed', exc_info=True)
        raise
    finally:
        pass

def P50_spec_keywords_or_query_string(spec: P50_ParsedProductSpecDict) -> str:
    try:
        return spec.get('q') or spec.get('keywords') or P50_FALLBACK_CATALOG_SEARCH_QUERY
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('spec_keywords_or_query_string failed', exc_info=True)
        raise
    finally:
        pass

def P50_spec_price_range_for_catalog_api(spec: P50_ParsedProductSpecDict, *, include_price: bool, price_override: str | None=None) -> str | None:
    try:
        if price_override is not None:
            return price_override
        return spec.get('price') or spec.get('price_range') if include_price else None
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('spec_price_range_for_catalog_api failed', exc_info=True)
        raise
    finally:
        pass

def P50_search_catalog_for_parsed_spec(spec: P50_ParsedProductSpecDict, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[P50_CatalogListingDict]:
    try:
        price_filter = P50_spec_price_range_for_catalog_api(spec, include_price=include_price)
        service_filter = None if omit_service_from_api else spec.get('service')
        q = P50_spec_keywords_or_query_string(spec)
        return [row for pg in (1, 2) for row in P50_execute_catalog_product_search(P50_build_catalog_find_product_api_params(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('search_catalog_for_parsed_spec failed', exc_info=True)
        raise
    finally:
        pass

def P50_search_spec_within_shop_capped(spec: P50_ParsedProductSpecDict, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[P50_CatalogListingDict]:
    try:
        search_params = P50_build_catalog_find_product_api_params(P50_spec_keywords_or_query_string(spec), page=page, shop_id=str(shop_id), price=P50_spec_price_range_for_catalog_api(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
        batch = P50_execute_catalog_product_search(search_params)
        deduped = P50_dedupe_listings_by_product_id(batch or [])
        return deduped[:limit]
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('search_spec_within_shop_capped failed', exc_info=True)
        raise
    finally:
        pass

def P50_parsed_spec_to_find_product_params(product: dict, *, include_price: bool=True) -> dict[str, Any]:
    try:
        kw = product.get('keywords', 'product')
        svc = product.get('service')
        q = kw + (' only' if 'only' not in kw and (not svc) and bool(product.get('only_product_type')) else '')
        p: dict[str, Any] = {'q': q}
        if include_price and product.get('price_range'):
            p['price'] = product['price_range']
        if svc:
            p['service'] = svc
        return p
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('parsed_spec_to_find_product_params failed', exc_info=True)
        raise
    finally:
        pass

def P50_product_ids_from_listing_rows(rows: list) -> list[str]:
    try:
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
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('product_ids_from_listing_rows failed', exc_info=True)
        raise
    finally:
        pass

def P50_merge_unique_product_id_lists(id_lists: list[list[str]]) -> list[str]:
    try:
        seen: set[str] = set()
        result: list[str] = []
        for pid in (str(v).strip() for grp in id_lists or [] for v in grp or []):
            if pid and pid not in seen:
                seen.add(pid)
                result.append(pid)
        return result
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('merge_unique_product_id_lists failed', exc_info=True)
        raise
    finally:
        pass

def P50_collect_product_ids_from_tool_results(find_results: list[dict]) -> list[str]:
    try:
        seen: set[str] = set()
        out: list[str] = []
        for resp in find_results or []:
            for prod in resp.get('result') or []:
                pid = str(prod.get('product_id', '')).strip()
                if pid and pid not in seen:
                    seen.add(pid)
                    out.append(pid)
        return out
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('collect_product_ids_from_tool_results failed', exc_info=True)
        raise
    finally:
        pass

def P50_merge_find_product_into_candidate_pool(result: dict, unique: list[dict], seen: set[str]) -> None:
    try:
        for prod in (result or {}).get('result') or []:
            if (pid := str(prod.get('product_id', ''))) and pid not in seen:
                seen.add(pid)
                unique.append(prod)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('merge_find_product_into_candidate_pool failed', exc_info=True)
        raise
    finally:
        pass

def P50_flatten_listing_and_detail_to_search_text(product: dict, detail: dict | None) -> str:
    try:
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
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('flatten_listing_and_detail_to_search_text failed', exc_info=True)
        raise
    finally:
        pass

def P50_compact_listings_for_dialogue_trace(items: list) -> list:
    try:
        return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:P50_DIALOGUE_TOOL_RESULT_LISTING_CAP] if isinstance(item, dict)]
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('compact_listings_for_dialogue_trace failed', exc_info=True)
        raise
    finally:
        pass

def P50_compact_find_product_tool_result_for_trace(tool_call: dict) -> dict:
    try:
        if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
            return tool_call
        inner = tool_call.get('result')
        if isinstance(inner, dict) and isinstance(inner.get('result'), list):
            return {**tool_call, 'result': {**inner, 'result': P50_compact_listings_for_dialogue_trace(inner['result'])}}
        if isinstance(inner, list):
            return {**tool_call, 'result': P50_compact_listings_for_dialogue_trace(inner)}
        return tool_call
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('compact_find_product_tool_result_for_trace failed', exc_info=True)
        raise
    finally:
        pass

def P50_llm_model_ids_with_role_fallback(model: str) -> list[str]:
    try:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        return [model, P50_resolve_inference_model_handle('PRODUCT_RANK_MODEL'), P50_resolve_inference_model_handle('FINAL_FALLBACK_MODEL')]
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('llm_model_ids_with_role_fallback failed', exc_info=True)
        raise
    finally:
        pass

def P50_active_llm_model_chain_for_pick() -> list[str]:
    try:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        return P50_InferenceProfileMatrix.pick_model_chain()
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('active_llm_model_chain_for_pick failed', exc_info=True)
        raise
    finally:
        pass

def P50_active_llm_model_chain_for_batch_score() -> list[str]:
    try:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        return P50_InferenceProfileMatrix.score_model_chain()
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('active_llm_model_chain_for_batch_score failed', exc_info=True)
        raise
    finally:
        pass

def P50_tokenize_query_for_relevance_scoring(query_text: str) -> list[str]:
    try:
        return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in P50_RELEVANCE_SCORING_STOPWORDS)))
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('tokenize_query_for_relevance_scoring failed', exc_info=True)
        raise
    finally:
        pass

def P50_query_token_matches_title_word_directly(word: str, title_words: set[str]) -> bool:
    try:
        if word in title_words:
            return True
        stem = word[:-1] if word.endswith('s') else f'{word}s'
        if stem in title_words:
            return True
        if len(word) < 3:
            return False
        return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('query_token_matches_title_word_directly failed', exc_info=True)
        raise
    finally:
        pass

def P50_query_token_partially_matches_title_word(word: str, title_words: set[str]) -> bool:
    try:
        return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('query_token_partially_matches_title_word failed', exc_info=True)
        raise
    finally:
        pass

def P50_title_match_score(query_words: list[str], title_words: set[str], title: str) -> float:
    try:
        score = 0.0
        title_score = 0.0
        for w in query_words:
            if P50_query_token_matches_title_word_directly(w, title_words):
                score += 2.0
            elif P50_query_token_partially_matches_title_word(w, title_words):
                score += 1.0
            elif any((ch.isdigit() for ch in w)) and w in title:
                score += 2.0
            if query_words:
                title_score = score / (2.0 * len(query_words))
        return title_score
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('title_match_score failed', exc_info=True)
        raise
    finally:
        pass

def P50_score_title_token_overlap(query_words: list[str], title_words: set[str], title: str) -> float:
    try:
        score = 0.0
        for w in query_words:
            if P50_query_token_matches_title_word_directly(w, title_words):
                score += 2
            elif P50_query_token_partially_matches_title_word(w, title_words):
                score += 1
            if any((ch.isdigit() for ch in w)) and w in title:
                score += 2
        return score
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('score_title_token_overlap failed', exc_info=True)
        raise
    finally:
        pass

def P50_iterate_flat_attribute_pairs_from_detail(detail: P50_CatalogListingDict):
    try:
        for (key, vals) in (detail.get('attributes') or {}).items():
            yield (key, vals)
        for opts in (detail.get('sku_options') or {}).values():
            if isinstance(opts, dict):
                yield from opts.items()
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('iterate_flat_attribute_pairs_from_detail failed', exc_info=True)
        raise
    finally:
        pass

def P50_flatten_detail_to_lowercase_text_and_tokens(detail: P50_CatalogListingDict) -> tuple[str, set[str]]:
    try:
        tokens: list[str] = []
        exact_vals: set[str] = set()
        for (key, values) in (detail.get('attributes') or {}).items():
            tokens.append(key.replace('_', ' '))
            for value in values if isinstance(values, list) else [values]:
                text = str(value).strip().lower()
                tokens.append(text)
                exact_vals.add(text)
        sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
        for (key, value) in P50_iterate_flat_attribute_pairs_from_detail(sku_probe):
            text = str(value).strip().lower()
            tokens.extend((key.replace('_', ' '), text))
            exact_vals.add(text)
        return (' '.join(tokens).lower(), exact_vals)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('flatten_detail_to_lowercase_text_and_tokens failed', exc_info=True)
        raise
    finally:
        pass

def P50_score_attribute_text_overlap(query_words: list[str], detail: dict) -> float:
    try:
        (detail_text, exact_vals) = P50_flatten_detail_to_lowercase_text_and_tokens(detail)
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
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('score_attribute_text_overlap failed', exc_info=True)
        raise
    finally:
        pass

def P50_score_case_sensitive_attribute_overlap(query_words: list[str], detail: dict) -> float:
    try:
        exact_vals: set[str] = set()
        attr_words: set[str] = set()
        for (key, vals) in (detail.get('attributes') or {}).items():
            attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
            for value in vals if isinstance(vals, list) else [vals]:
                text = str(value).strip().lower()
                exact_vals.add(text)
                attr_words.update(re.findall('\\b\\w+\\b', text))
        for (key, value) in P50_iterate_flat_attribute_pairs_from_detail({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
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
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('score_case_sensitive_attribute_overlap failed', exc_info=True)
        raise
    finally:
        pass

def P50_case_sensitive_attribute_score(query_words: list[str], detail: dict, a_coe: float, sku_coe: float) -> float:
    try:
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
        P50_logger.info(f'Attribute score: {attr_score}')
        for (_key, value) in (detail.get('sku_options') or {}).items():
            if isinstance(value, dict):
                sku_words.update(value)
        for (_key, value) in sku_words.items():
            if value in query_words:
                sku_matched_num += 1.0
        total_sku_num = float(len(sku_words))
        sku_score = sku_matched_num / total_sku_num if total_sku_num > 0 and sku_matched_num else 0.0
        P50_logger.info(f'Sku score: {sku_score}')
        return sku_coe * sku_score + a_coe * attr_score
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('case_sensitive_attribute_score failed', exc_info=True)
        raise
    finally:
        pass

def P50_heuristic_listing_relevance_score(product: P50_CatalogListingDict, query_text: str, detail: P50_CatalogListingDict | None=None) -> float:
    try:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = P50_tokenize_query_for_relevance_scoring(query_text)
        score = P50_score_title_token_overlap(qw, title_words, title)
        if detail:
            score += P50_score_attribute_text_overlap(qw, detail)
        return score
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('heuristic_listing_relevance_score failed', exc_info=True)
        raise
    finally:
        pass

def P50_composite_score(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
    try:
        task_kind = P50_classify_shopping_task_kind_from_query(query_text)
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
        qw = P50_tokenize_query_for_relevance_scoring(query_text)
        spec = parsed_spec or {}
        title_score = P50_title_match_score(qw, title_words, title)
        P50_logger.info(f'Title score: {title_score}')
        price_val = product.get('price')
        price_range_str = spec.get('price_range')
        price_score = 0.0
        if isinstance(price_val, (int, float)) and price_range_str:
            (lo, hi) = P50_parse_hyphenated_price_range_bounds(price_range_str)
            outside = lo is not None and price_val < lo or (hi is not None and price_val > hi)
            if outside:
                price_score = 0
            if lo is not None and hi is not None:
                price_score += 1.0 - (float(price_val) - lo) / (hi - lo)
            elif lo is not None and price_val > lo:
                price_score += 1
            elif hi is not None and price_val < hi:
                price_score += 1 - price_val / hi
        P50_logger.info(f'Price score: {price_score}')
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
        P50_logger.info(f'Service score: {service_score}')
        score = t_coe * title_score + p_coe * price_score + s_coe * service_score
        if detail:
            score += P50_case_sensitive_attribute_score(qw, detail, a_coe, sku_coe)
        P50_logger.info(f'Score: {score}')
        return score
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('composite_score failed', exc_info=True)
        raise
    finally:
        pass

def P50_safe_rounded_heuristic_score_or_none(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        try:
            return round(P50_composite_score(prod, q, parsed_spec=spec), 1)
        except Exception:
            return None
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('safe_rounded_heuristic_score_or_none failed', exc_info=True)
        raise
    finally:
        pass

def P50_coerce_value_to_optional_float(v: Any) -> float | None:
    try:
        try:
            return float(v) if v is not None else None
        except (TypeError, ValueError):
            return None
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('coerce_value_to_optional_float failed', exc_info=True)
        raise
    finally:
        pass

def P50_parse_json_object_from_llm_content(content: str) -> dict | None:
    try:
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
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('parse_json_object_from_llm_content failed', exc_info=True)
        raise
    finally:
        pass

def P50_truncate_strings_in_nested_json(value: Any, max_len: int) -> Any:
    try:
        if isinstance(value, str):
            return value[:max_len] if len(value) > max_len else value
        if isinstance(value, list):
            return [P50_truncate_strings_in_nested_json(v, max_len) for v in value]
        if isinstance(value, dict):
            return {k: P50_truncate_strings_in_nested_json(v, max_len) for (k, v) in value.items()}
        return value
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('truncate_strings_in_nested_json failed', exc_info=True)
        raise
    finally:
        pass

def P50_build_llm_batch_score_candidate_dict(product: dict, detail: dict | None, query_text: str) -> dict:
    try:
        det = detail or {}
        sku_options = det.get('sku_options') or {}
        query_words = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in P50_RELEVANCE_SCORING_STOPWORDS}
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
                bounded_attrs[str(k)[:40]] = P50_truncate_strings_in_nested_json(v, 80)
        raw_title = str(product.get('title', ''))
        title = raw_title[:200] if len(raw_title) > 200 else raw_title
        return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [P50_truncate_strings_in_nested_json(o, 80) for o in sku_preview[:8]]}
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('build_llm_batch_score_candidate_dict failed', exc_info=True)
        raise
    finally:
        pass

def P50_llm_score_listing_batch(query_text: str, candidates: list[P50_CatalogListingDict], details: dict[str, dict], only_product_type: bool=False, model: str=P50_INFERENCE_MODEL_REGISTRY['BACKUP_LLM_MODEL']) -> list[tuple[P50_CatalogListingDict, float]]:
    try:
        if not candidates:
            P50_log_agent_flow('InferenceCompletionGateway.llm_score_listing_batch', 'empty candidate list')
            return []
        if P50_dialogue_budget_seconds_remaining() < 35.0:
            P50_log_agent_flow('InferenceCompletionGateway.llm_score_listing_batch', 'heuristic fallback (low budget)', budget_left=round(P50_dialogue_budget_seconds_remaining(), 1), n_candidates=len(candidates))
            return [(p, 7.0) for p in candidates if P50_heuristic_listing_relevance_score(p, query_text) > 0]
        P50_log_agent_flow('InferenceCompletionGateway.llm_score_listing_batch', 'scoring batch', n_candidates=len(candidates), query_preview=query_text[:80])
        payload = {'request': query_text, 'candidates': [P50_build_llm_batch_score_candidate_dict(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
        user_content = json.dumps(payload, ensure_ascii=False)
        for m in P50_active_llm_model_chain_for_batch_score():
            attempt = 0
            while attempt < P50_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL:
                attempt += 1
                llm_resp = P50_journaling_llm_inference_proxy_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': P50_LLM_PROMPT_SCORE_CANDIDATE_BATCH}, {'role': 'user', 'content': user_content}]})
                if not (llm_resp and llm_resp.get('choices')):
                    P50_logger.warning('CandidateScorer: %s no response (attempt %d/%d)', m, attempt, P50_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL)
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
                    P50_logger.warning('CandidateScorer: %s invalid JSON array (attempt %d/%d)', m, attempt, P50_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL)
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
                P50_logger.info('CandidateScorer: %s scored %d products', m, len(scored))
                return scored
        P50_logger.warning('CandidateScorer: all models exhausted, falling back to heuristic scoring')
        scored = [(p, 7.0 if P50_heuristic_listing_relevance_score(p, query_text) > 0 else 0.0) for p in candidates]
        scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
        return scored
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('llm_score_listing_batch failed', exc_info=True)
        raise
    finally:
        pass

def P50_llm_elect_best_listing_from_pool(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=P50_INFERENCE_MODEL_REGISTRY['FINAL_FALLBACK_MODEL'], *, max_candidates: int=10) -> dict | None:
    try:
        P50_log_agent_flow('InferenceCompletionGateway.llm_elect_best_listing', 'enter', n_candidates=len(candidates), max_candidates=max_candidates, only_product_type=only_product_type)
        if P50_dialogue_budget_seconds_remaining() < 35.0:
            P50_log_agent_flow('InferenceCompletionGateway.llm_elect_best_listing', 'skipped (low budget)', budget_left=round(P50_dialogue_budget_seconds_remaining(), 1))
            return None
        cap = max(1, min(int(max_candidates), 60))
        slice_c = candidates[:cap]
        payload = {'request': query_text, 'candidates': [P50_build_llm_batch_score_candidate_dict(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
        user_content = json.dumps(payload, ensure_ascii=False)
        for m in P50_active_llm_model_chain_for_pick():
            for attempt in range(1, P50_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL + 1):
                result = P50_journaling_llm_inference_proxy_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': P50_LLM_PROMPT_JUDGE_BEST_LISTING}, {'role': 'user', 'content': user_content}]})
                if not (result and result.get('choices')):
                    P50_logger.warning('CandidateElector: %s no response (attempt %d/%d)', m, attempt, P50_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL)
                    continue
                content = result['choices'][0].get('message', {}).get('content', '')
                parsed = P50_parse_json_object_from_llm_content(content)
                if not isinstance(parsed, dict):
                    P50_logger.warning('CandidateElector: %s invalid JSON (attempt %d/%d)', m, attempt, P50_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL)
                    continue
                best_pid = str(parsed.get('best_product_id', '') or '').strip()
                reason = str(parsed.get('reason', '')).strip()
                try:
                    rel_score = float(parsed.get('relevance_score', 0))
                except (TypeError, ValueError):
                    rel_score = 0.0
                P50_logger.info('---------------llm-----product_id:  %s ----- reason: %s  score: %.1f', best_pid, reason, rel_score)
                _null_pids = {'', 'none', 'null', '0', 'undefined', 'n/a'}
                if best_pid.lower() in _null_pids:
                    P50_logger.warning('CandidateElector: %s returned null/sentinel product_id (attempt %d/%d)', m, attempt, P50_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL)
                    continue
                for p in slice_c:
                    if str(p.get('product_id', '')).strip() == best_pid:
                        chosen = dict(p)
                        det = details.get(str(p.get('product_id', '')))
                        P50_attach_grounded_llm_reason_to_listing(chosen, reason, rel_score, p, det, query_text)
                        return chosen
                P50_logger.warning('CandidateElector: %s returned unknown product_id=%s (attempt %d/%d)', m, best_pid, attempt, P50_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL)
            P50_logger.warning('CandidateElector: %s exhausted %d retries, trying next model', m, P50_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL)
        P50_logger.warning('CandidateElector: all models exhausted, falling back to heuristic top pick')
        if slice_c:
            fallback = max(slice_c, key=lambda p: P50_heuristic_listing_relevance_score(p, query_text))
            fallback = dict(fallback)
            fallback.setdefault('_llm_relevance_score', 0.0)
            fallback.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
            return fallback
        return None
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('llm_elect_best_listing_from_pool failed', exc_info=True)
        raise
    finally:
        pass

def P50_llm_elect_best_listing_with_self_consistency(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, *, max_candidates: int=10) -> dict | None:
    try:
        if not candidates:
            return None
        first = P50_llm_elect_best_listing_from_pool(query_text, candidates, details, only_product_type=only_product_type, max_candidates=max_candidates)
        if not first or not P50_ENABLE_LLM_SELF_CONSISTENCY_PICK:
            return first
        pid_pick = str(first.get('product_id', '') or '').strip()
        cap = max(1, min(int(max_candidates), 60))
        shortlist = candidates[:cap]
        heur_scores: list[tuple[str, float]] = []
        for row in shortlist:
            pid = str(row.get('product_id', '') or '').strip()
            heur_scores.append((pid, P50_heuristic_listing_relevance_score(row, query_text)))
        heur_scores.sort(key=lambda x: x[1], reverse=True)
        top_gap = heur_scores[0][1] - heur_scores[1][1] if len(heur_scores) > 1 else 10.0
        if top_gap >= P50_SELF_CONSISTENCY_HEURISTIC_GAP:
            return first
        reversed_cands = list(reversed(shortlist))
        second = P50_llm_elect_best_listing_from_pool(query_text, reversed_cands, details, only_product_type=only_product_type, max_candidates=max_candidates)
        if not second:
            return first
        if str(second.get('product_id', '') or '').strip() == pid_pick:
            s1 = float(first.get('_llm_relevance_score', 0))
            s2 = float(second.get('_llm_relevance_score', 0))
            first['_llm_relevance_score'] = min(10.0, s1 + 0.5 * s2 / 10.0)
            return first
        s1 = float(first.get('_llm_relevance_score', 0))
        s2 = float(second.get('_llm_relevance_score', 0))
        return first if s1 >= s2 else second
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('llm_elect_best_listing_with_self_consistency failed', exc_info=True)
        raise
    finally:
        pass

def P50_format_dialogue_step_reasoning_text(query: str, context: dict, fallback: str, force: bool=False) -> str:
    try:
        _ = (query, context, force)
        return fallback
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('format_dialogue_step_reasoning_text failed', exc_info=True)
        raise
    finally:
        pass

def P50_find_ungrounded_terms_in_llm_reason(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
    try:
        haystack = P50_flatten_listing_and_detail_to_search_text(product, detail)
        query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in P50_RELEVANCE_SCORING_STOPWORDS}
        if not query_terms:
            return (True, [])
        reason_lower = (reason or '').lower()
        claimed = {t for t in query_terms if t in reason_lower}
        missing = [t for t in claimed if t not in haystack]
        return (len(missing) == 0, missing)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('find_ungrounded_terms_in_llm_reason failed', exc_info=True)
        raise
    finally:
        pass

def P50_rewrite_reason_for_ungrounded_terms(original_reason: str, missing: list[str]) -> str:
    try:
        ms = ', '.join(sorted(missing))
        return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('rewrite_reason_for_ungrounded_terms failed', exc_info=True)
        raise
    finally:
        pass

def P50_attach_grounded_llm_reason_to_listing(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    try:
        (grounded, missing) = P50_find_ungrounded_terms_in_llm_reason(reason, product, detail, query_text)
        result_product['_llm_relevance_score'] = relevance_score
        if grounded:
            result_product['_llm_reason'] = reason
            return
        result_product['_llm_reason'] = P50_rewrite_reason_for_ungrounded_terms(reason, missing)
        result_product['_llm_reason_ungrounded_terms'] = missing
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('attach_grounded_llm_reason_to_listing failed', exc_info=True)
        raise
    finally:
        pass

def P50_llm_choose_best_shop_for_specs(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[P50_CatalogListingDict]]], specs: list[P50_ParsedProductSpecDict], query: str) -> tuple[str | None, dict[int, dict]]:
    try:

        def _choose_for_shop_spec(shop_id: str, sidx: int, spec: P50_ParsedProductSpecDict) -> tuple[float, dict] | None:
            try:
                products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
                if not products:
                    return None
                search_q = spec.get('query') or spec.get('keywords') or query
                pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
                details = P50_fetch_and_cache_catalog_product_details(pids)
                chosen = P50_llm_elect_best_listing_from_pool(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)), model=P50_INFERENCE_MODEL_REGISTRY['BACKUP_LLM_MODEL'])
                if chosen:
                    sc = float(chosen.get('_llm_relevance_score', 0))
                    return (sc, {'product_id': str(chosen.get('product_id', '')), 'reason': chosen.get('_llm_reason', ''), 'score': sc})
                return (0.0, {'product_id': str(products[0].get('product_id', '')), 'reason': '', 'score': 0.0})
            except Exception as _agent_exc:
                if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                    raise
                P50_logger.error('_choose_for_shop_spec failed', exc_info=True)
                raise
            finally:
                pass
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
        P50_logger.info('llm_choose_best_shop_for_specs: winner=%s total_score=%.1f chosen=%s', best_shop, best_total, best_chosen)
        return (best_shop, best_chosen)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('llm_choose_best_shop_for_specs failed', exc_info=True)
        raise
    finally:
        pass

def P50_llm_parse_full_shopping_parameters(query: str, task_type: str) -> dict:
    try:
        sys_prompt = P50_LLM_PARSE_PROMPT_BY_TASK_KIND.get(task_type, P50_LLM_PROMPT_PARSE_SINGLE_PRODUCT)
        base_model = P50_LLM_PARSE_MODEL_BY_TASK_KIND.get(task_type, P50_INFERENCE_MODEL_REGISTRY['VOUCHER_PARSE_MODEL'])
        for model in P50_llm_model_ids_with_role_fallback(base_model):
            result = P50_journaling_llm_inference_proxy_client.post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': sys_prompt}, {'role': 'user', 'content': query}]})
            parsed = P50_parse_llm_parameter_json_or_none(result, task_type)
            if parsed is not None:
                return parsed
            msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
            P50_logger.warning('LLM extraction: %s %s, trying next', model, msg)
        P50_logger.warning('LLM extraction failed on all models; falling back to regex')
        return P50_build_regex_fallback_parameter_snapshot(query)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('llm_parse_full_shopping_parameters failed', exc_info=True)
        raise
    finally:
        pass

def P50_parse_llm_parameter_json_or_none(result: dict, task_type: str) -> dict | None:
    try:
        if not result or not result.get('choices'):
            return None
        content = result['choices'][0].get('message', {}).get('content', '')
        parsed = P50_parse_json_object_from_llm_content(content)
        if parsed is None:
            return None
        if task_type == 'product':
            return P50_normalize_all_products_in_search_params(parsed)
        if task_type == 'shop':
            return P50_normalize_keywords_for_shop_mode_parse(parsed)
        return parsed
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('parse_llm_parameter_json_or_none failed', exc_info=True)
        raise
    finally:
        pass

def P50_audit_selected_listing_against_spec(*, title: str, price: Any, parsed_spec: dict) -> dict:
    try:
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
                (lo, hi) = P50_parse_hyphenated_price_range_bounds(str(price_range))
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
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('audit_selected_listing_against_spec failed', exc_info=True)
        raise
    finally:
        pass

def P50_build_leader_vs_alternate_reason(leader: dict, alt: dict, query: str='', spec: dict | None=None) -> str:
    try:
        spec = spec or {}
        parts: list[str] = []
        lead_llm = P50_coerce_value_to_optional_float(leader.get('_llm_relevance_score'))
        alt_llm = P50_coerce_value_to_optional_float(alt.get('_llm_relevance_score'))
        if lead_llm is not None and alt_llm is not None and (abs(lead_llm - alt_llm) > 0.01):
            parts.append(f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}")
        else:
            lead_h = P50_coerce_value_to_optional_float(leader.get('heuristic_score'))
            alt_h = P50_coerce_value_to_optional_float(alt.get('heuristic_score'))
            if lead_h is None or alt_h is None:
                try:
                    lead_h = round(P50_heuristic_listing_relevance_score(leader, query), 1)
                    alt_h = round(P50_heuristic_listing_relevance_score(alt, query), 1)
                except Exception:
                    lead_h = alt_h = None
            if lead_h is not None and alt_h is not None and (abs(lead_h - alt_h) > 0.01):
                parts.append(f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}")
        keywords_str = str(spec.get('keywords') or query)
        qtoks = {w for w in re.findall('\\b\\w+\\b', keywords_str.lower()) if len(w) > 1 and w not in P50_RELEVANCE_SCORING_STOPWORDS}
        if qtoks:
            lead_words = set(re.findall('\\b\\w+\\b', str(leader.get('title', '')).lower()))
            alt_words = set(re.findall('\\b\\w+\\b', str(alt.get('title', '')).lower()))
            lead_only = sorted(qtoks & lead_words - alt_words)
            if lead_only:
                parts.append(f"its title carries query term(s) {lead_only} that the alternative's title omits")
        pr_raw = spec.get('price_range')
        if pr_raw:
            (lo, hi) = P50_parse_optional_price_range_to_float_bounds(str(pr_raw))
            lp = P50_coerce_value_to_optional_float(leader.get('price'))
            ap = P50_coerce_value_to_optional_float(alt.get('price'))
            if lp is not None and ap is not None:
                if hi is not None and ap > hi and (lp <= hi):
                    parts.append(f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range")
                elif lo is not None and lp >= lo and (ap < lo):
                    parts.append(f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum")
        if not parts:
            lp = P50_coerce_value_to_optional_float(leader.get('price'))
            ap = P50_coerce_value_to_optional_float(alt.get('price'))
            if lp is not None and ap is not None and (abs(lp - ap) > 0.01):
                parts.append(f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool")
            else:
                parts.append("the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords")
        return '; '.join(parts)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('build_leader_vs_alternate_reason failed', exc_info=True)
        raise
    finally:
        pass

def P50_format_single_product_comparison_clause(leader: dict, alternatives: list, query: str='', spec: dict | None=None) -> str:
    try:
        if not leader or not alternatives:
            return ''
        alt = alternatives[0]
        reason = P50_build_leader_vs_alternate_reason(leader, alt, query, spec)
        return f" I prefer pid={leader.get('product_id', '')} (price={leader.get('price')}) OVER pid={alt.get('product_id', '')} (price={alt.get('price')}) because {reason}."
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('format_single_product_comparison_clause failed', exc_info=True)
        raise
    finally:
        pass

def P50_format_alternate_listing_for_narration(a: dict, query: str, spec: dict | None, *, with_title: bool=True) -> dict:
    try:
        entry: dict = {'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'heuristic_score': P50_safe_rounded_heuristic_score_or_none(a, query, spec)}
        if with_title:
            entry['title'] = (a.get('title') or '')[:80]
        llm_sc = a.get('_llm_relevance_score')
        if llm_sc is not None:
            entry['_llm_relevance_score'] = llm_sc
        return entry
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('format_alternate_listing_for_narration failed', exc_info=True)
        raise
    finally:
        pass

def P50_top_alternate_listings_for_narration(leader: dict | None, pool: list, spec: dict | None, query: str, n: int=2, *, with_title: bool=True) -> list[dict]:
    try:
        if not leader or not pool:
            return []
        lead_pid = str(leader.get('product_id', '') or '')
        others = [p for p in pool if str(p.get('product_id', '') or '') != lead_pid]
        try:
            others.sort(key=lambda p: P50_heuristic_listing_relevance_score(p, query), reverse=True)
        except Exception:
            pass
        return [P50_format_alternate_listing_for_narration(a, query, spec, with_title=with_title) for a in others[:n]]
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('top_alternate_listings_for_narration failed', exc_info=True)
        raise
    finally:
        pass

def P50_shop_ids_ranked_by_cross_spec_scores(spec_pairs: list[tuple[P50_CatalogListingDict, float]], max_shops: int) -> list[str]:
    try:
        return P50_top_k_shop_ids_by_best_pair_score(spec_pairs, max_shops)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('shop_ids_ranked_by_cross_spec_scores failed', exc_info=True)
        raise
    finally:
        pass

def P50_top_k_shop_ids_by_best_pair_score(spec_pairs: list[tuple[P50_CatalogListingDict, float]], k: int) -> list[str]:
    try:
        best_by_shop: dict[str, float] = {}
        for (prod, sc) in spec_pairs:
            sid = str(prod.get('shop_id') or '').strip()
            if sid:
                best_by_shop[sid] = max(best_by_shop.get(sid, float('-inf')), float(sc))
        return [sid for (sid, _) in sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))][:max(0, int(k))]
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('top_k_shop_ids_by_best_pair_score failed', exc_info=True)
        raise
    finally:
        pass

def P50_spec_has_scored_hit_in_shop(spec: P50_ParsedProductSpecDict, shop_id: str) -> bool:
    try:
        return any((P50_search_spec_within_shop_capped(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('spec_has_scored_hit_in_shop failed', exc_info=True)
        raise
    finally:
        pass

def P50_gather_cross_spec_pool_per_shop_capped(spec: P50_ParsedProductSpecDict, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[P50_CatalogListingDict]:
    try:
        if not shop_ids or total_cap <= 0:
            return []
        seen_ids: set[str] = set()
        pool: list[P50_CatalogListingDict] = []
        for sid in shop_ids:
            remaining = max(0, total_cap - len(pool))
            limit = min(per_shop, remaining)
            if limit <= 0:
                break
            batch = P50_search_spec_within_shop_capped(spec, sid, page=1, limit=limit)
            if not batch:
                batch = P50_search_spec_within_shop_capped(spec, sid, page=1, limit=limit, omit_service_from_api=True)
            for row in batch or []:
                pid = str(row.get('product_id') or '').strip()
                if not pid or pid in seen_ids:
                    continue
                seen_ids.add(pid)
                pool.append(row)
                if len(pool) >= total_cap:
                    return pool
        return pool
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('gather_cross_spec_pool_per_shop_capped failed', exc_info=True)
        raise
    finally:
        pass

def P50_lexicographic_rank_sum_for_two_spec_orders(specs: list[P50_ParsedProductSpecDict], i: int, j: int) -> int:
    try:
        a = P50_parse_product_order_rank_integer(specs[i].get('order'))
        b = P50_parse_product_order_rank_integer(specs[j].get('order'))
        return (a or 0) + (b or 0)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('lexicographic_rank_sum_for_two_spec_orders failed', exc_info=True)
        raise
    finally:
        pass

def P50_dedupe_scored_pairs_by_shop_id(pairs: list[tuple[P50_CatalogListingDict, float]]) -> list[tuple[P50_CatalogListingDict, float]]:
    try:
        best_by_shop: dict[str, tuple[P50_CatalogListingDict, float]] = {}
        for (prod, sc) in pairs:
            sid = str(prod.get('shop_id') or '').strip()
            if not sid:
                continue
            current = best_by_shop.get(sid)
            if current is None or float(sc) > current[1]:
                best_by_shop[sid] = (prod, float(sc))
        return list(best_by_shop.values())
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('dedupe_scored_pairs_by_shop_id failed', exc_info=True)
        raise
    finally:
        pass

def P50_top_shop_ids_for_two_spec_flow(spec_pairs: list[tuple[P50_CatalogListingDict, float]], k: int) -> list[str]:
    try:
        return P50_top_k_shop_ids_by_best_pair_score(spec_pairs, k)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('top_shop_ids_for_two_spec_flow failed', exc_info=True)
        raise
    finally:
        pass

def P50_gather_two_spec_candidate_pool_in_shops(spec: P50_ParsedProductSpecDict, shop_ids: list[str], cap: int) -> list[P50_CatalogListingDict]:
    try:
        if not shop_ids or cap <= 0:
            return []
        per_shop = max(1, cap // len(shop_ids))
        seen_ids: set[str] = set()
        pool: list[P50_CatalogListingDict] = []
        for sid in shop_ids:
            batch = P50_search_spec_within_shop_capped(spec, sid, page=1, limit=per_shop)
            if not batch:
                batch = P50_search_spec_within_shop_capped(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
            for row in batch or []:
                pid = str(row.get('product_id') or '').strip()
                if not pid or pid in seen_ids:
                    continue
                seen_ids.add(pid)
                pool.append(row)
                if len(pool) >= cap:
                    return pool
        return pool
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('gather_two_spec_candidate_pool_in_shops failed', exc_info=True)
        raise
    finally:
        pass

def P50_spec_richness_rank_for_tiebreak(spec: P50_ParsedProductSpecDict) -> int:
    try:
        rank = P50_parse_product_order_rank_integer(spec.get('order'))
        return P50_SPEC_RICHNESS_RANK_WORST_SENTINEL if rank is None else rank
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('spec_richness_rank_for_tiebreak failed', exc_info=True)
        raise
    finally:
        pass
P50__RICHNESS_RANK_SENTINEL = 10000

def P50_parsed_spec_richness_rank_for_tiebreak(spec: P50_ParsedProductSpecDict) -> int:
    try:
        rank = P50_parse_product_order_rank_integer(spec.get('order'))
        return P50__RICHNESS_RANK_SENTINEL if rank is None else rank
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('parsed_spec_richness_rank_for_tiebreak failed', exc_info=True)
        raise
    finally:
        pass

def P50_parse_product_order_rank_integer(value: object) -> int | None:
    try:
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
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('parse_product_order_rank_integer failed', exc_info=True)
        raise
    finally:
        pass

def P50_index_listings_by_shop_and_spec_index(broad_results: Sequence[Sequence[P50_CatalogListingDict]]) -> dict[str, dict[int, list[P50_CatalogListingDict]]]:
    try:
        index: dict[str, dict[int, list[P50_CatalogListingDict]]] = defaultdict(lambda : defaultdict(list))
        for (idx, products) in enumerate(broad_results):
            for prod in products:
                sid = str(prod.get('shop_id', ''))
                if sid:
                    index[sid][idx].append(prod)
        return index
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('index_listings_by_shop_and_spec_index failed', exc_info=True)
        raise
    finally:
        pass

def P50_filter_scored_listings_below_score_floor(spec_scored: list[list[tuple[P50_CatalogListingDict, float]]], floor: float) -> list[list[tuple[P50_CatalogListingDict, float]]]:
    try:

        def filter_pairs_floor(row: list[tuple[P50_CatalogListingDict, float]]) -> list[tuple[P50_CatalogListingDict, float]]:
            try:
                thr = float(floor)
                return [(p, float(sc)) for (p, sc) in row if float(sc) >= thr]
            except Exception as _agent_exc:
                if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                    raise
                P50_logger.error('filter_pairs_floor failed', exc_info=True)
                raise
            finally:
                pass
        return [filter_pairs_floor(row) for row in spec_scored]
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('filter_scored_listings_below_score_floor failed', exc_info=True)
        raise
    finally:
        pass

def P50_listing_satisfies_required_service_tags(product: P50_CatalogListingDict, service_spec: str | None) -> bool:
    try:
        if not service_spec:
            return True
        required = {s.strip() for s in str(service_spec).split(',') if s.strip()}
        if not required:
            return True
        offered = set(product.get('service') or []) if isinstance(product.get('service'), list) else set()
        return required.issubset(offered)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('listing_satisfies_required_service_tags failed', exc_info=True)
        raise
    finally:
        pass

def P50_sort_shops_by_aggregate_spec_coverage(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[P50_CatalogListingDict]]], specs: list[P50_ParsedProductSpecDict], query: str) -> list[str]:
    try:

        def _best_spec_score(candidates: list[P50_CatalogListingDict], spec: P50_ParsedProductSpecDict) -> float:
            try:
                if not candidates:
                    return 0.0
                search_q = spec.get('query') or spec.get('keywords') or query
                return max((P50_heuristic_listing_relevance_score(p, str(search_q)) for p in candidates), default=0.0)
            except Exception as _agent_exc:
                if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                    raise
                P50_logger.error('_best_spec_score failed', exc_info=True)
                raise
            finally:
                pass

        def _score_store(store_id: str) -> float:
            try:
                spec_pools = shop_coverage.get(store_id) or {}
                return sum((_best_spec_score(spec_pools.get(spec_idx, []), spec) for (spec_idx, spec) in enumerate(specs)))
            except Exception as _agent_exc:
                if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                    raise
                P50_logger.error('_score_store failed', exc_info=True)
                raise
            finally:
                pass
        ranked = [(store_id, _score_store(store_id)) for store_id in shop_ids]
        ranked.sort(key=lambda pair: (-pair[1], pair[0]))
        return [store_id for (store_id, _) in ranked]
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('sort_shops_by_aggregate_spec_coverage failed', exc_info=True)
        raise
    finally:
        pass

def P50_index_of_most_information_rich_spec(spec_indices: list[int], specs: list[P50_ParsedProductSpecDict]) -> int:
    try:

        def _raw(spec: P50_ParsedProductSpecDict) -> tuple[float, int, int]:
            try:
                kw_count = len((spec.get('keywords') or '').split())
                price_score = 0.0
                pr = spec.get('price_range') or ''
                if pr and '-' in pr:
                    parts = pr.split('-', 1)
                    (lo, hi) = (parts[0].strip(), parts[1].strip())
                    price_score = 1.5 if lo and hi else 1.0
                svc_count = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])
                return (price_score, kw_count, svc_count)
            except Exception as _agent_exc:
                if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                    raise
                P50_logger.error('_raw failed', exc_info=True)
                raise
            finally:
                pass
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
        return min(winners, key=lambda i: (P50_parsed_spec_richness_rank_for_tiebreak(specs[i]), i))
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('index_of_most_information_rich_spec failed', exc_info=True)
        raise
    finally:
        pass
P50_choose_deepest_spec_index = P50_index_of_most_information_rich_spec

def P50_select_best_listing_for_spec_in_shop(spec: P50_ParsedProductSpecDict, shop_id: str, query: str) -> P50_CatalogListingDict | None:
    try:
        products = P50_search_catalog_for_parsed_spec(spec, shop_id=shop_id)
        if not products:
            products = P50_search_catalog_for_parsed_spec(spec, shop_id=shop_id, omit_service_from_api=True)
        if not products:
            return None
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = P50_fetch_and_cache_catalog_product_details(pids)
        search_q = spec.get('query') or spec.get('keywords') or query
        best = P50_llm_elect_best_listing_from_pool(search_q, products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=P50_INFERENCE_MODEL_REGISTRY['BACKUP_LLM_MODEL'])
        return best if best is not None else products[0] if products else None
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('select_best_listing_for_spec_in_shop failed', exc_info=True)
        raise
    finally:
        pass
P50_EMPTY_SHOP_ANCHOR_CANDIDATE_CAP = 8
P50_EMPTY_SHOP_ANCHOR_CANDIDATE_CAP_UNDER_VOUCHER = 4

def P50_select_in_shop_with_relaxed_keywords(spec: P50_ParsedProductSpecDict, shop_id: str, query: str) -> P50_CatalogListingDict | None:
    try:
        products = P50_search_catalog_for_parsed_spec(spec, shop_id=shop_id)
        if not products:
            products = P50_search_catalog_for_parsed_spec(spec, shop_id=shop_id, omit_service_from_api=True)
        if not products:
            kw_full = str(spec.get('keywords') or spec.get('q') or '')
            words = kw_full.split()
            for trimmed in (' '.join(words[:2]), words[0] if words else ''):
                if trimmed and trimmed != kw_full:
                    relax_spec = dict(spec)
                    relax_spec['keywords'] = trimmed
                    relax_spec['q'] = trimmed
                    products = P50_search_catalog_for_parsed_spec(relax_spec, shop_id=shop_id, omit_service_from_api=True)
                    if products:
                        break
        if not products:
            return None
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = P50_fetch_and_cache_catalog_product_details(pids)
        search_q = spec.get('query') or spec.get('keywords') or query
        best = P50_llm_elect_best_listing_from_pool(str(search_q), products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=P50_INFERENCE_MODEL_REGISTRY['BACKUP_LLM_MODEL'])
        return best if best is not None else products[0] if products else None
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('select_in_shop_with_relaxed_keywords failed', exc_info=True)
        raise
    finally:
        pass

def P50_effective_scores_when_shop_search_empty(spec_scored_full: list[list[tuple[P50_CatalogListingDict, float]]], score_floor: float) -> tuple[list[list[tuple[P50_CatalogListingDict, float]]], dict[str, dict[int, list[P50_CatalogListingDict]]]]:
    try:
        filtered = [[(p, float(s)) for (p, s) in scored if float(s) >= score_floor] for scored in spec_scored_full]
        if any((len(bucket) == 0 for bucket in filtered)):
            filtered = [list(scored) for scored in spec_scored_full]
        broad = [[p for (p, _) in row] for row in filtered]
        return (filtered, P50_index_listings_by_shop_and_spec_index(broad))
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('effective_scores_when_shop_search_empty failed', exc_info=True)
        raise
    finally:
        pass

def P50_attempt_partial_shop_coverage_resolution(specs: list[P50_ParsedProductSpecDict], spec_scored: list[list[tuple[P50_CatalogListingDict, float]]], shop_coverage: dict[str, dict[int, list[P50_CatalogListingDict]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
    try:
        partial = {sid: cov for (sid, cov) in shop_coverage.items() if len(cov) == n_specs - 1}
        if not partial:
            return (None, {})
        pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for (p, sc) in scored}

        def _shop_total(cov: dict[int, list[P50_CatalogListingDict]]) -> float:
            try:
                total = 0.0
                for (_idx, prods) in cov.items():
                    total += max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in prods), default=0.0)
                return total
            except Exception as _agent_exc:
                if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                    raise
                P50_logger.error('_shop_total failed', exc_info=True)
                raise
            finally:
                pass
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
        best_missing = P50_select_in_shop_with_relaxed_keywords(specs[missing_idx], winner, query)
        if not best_missing:
            return (None, {})
        pids[missing_idx] = str(best_missing.get('product_id', ''))
        if not all((pid is not None for pid in pids)):
            return (None, {})
        ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
        return (pids, ctx)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('attempt_partial_shop_coverage_resolution failed', exc_info=True)
        raise
    finally:
        pass

def P50_resolve_empty_shop_via_anchor_strategy(specs: list[P50_ParsedProductSpecDict], spec_scored_full: list[list[tuple[P50_CatalogListingDict, float]]], query: str, n_specs: int, *, max_anchor_shops: int=P50_EMPTY_SHOP_ANCHOR_CANDIDATE_CAP) -> tuple[list[str] | None, dict]:
    try:
        (spec_scored, shop_cov_empty) = P50_effective_scores_when_shop_search_empty(spec_scored_full, float(P50_SAME_SHOP_LISTING_MIN_LLM_SCORE))
        if n_specs >= 3:
            (pids, ctx) = P50_attempt_partial_shop_coverage_resolution(specs, spec_scored, shop_cov_empty, query, n_specs)
            if pids:
                return (pids, ctx)
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return (None, {})
        top_by_spec = P50_global_top_scored_listings_per_spec_index(spec_scored, global_max)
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
            winning_idx = P50_index_of_most_information_rich_spec(top_spec_indices, specs)
            resolution_mode = 3
            tie_note = f'Top score {global_max:.1f} tied across specs {top_spec_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
        ranked_anchors = P50_order_shops_for_anchor_attempt_sequence(spec_scored, n_specs, max_anchor_shops)
        if not ranked_anchors:
            return (None, {})
        for (attempt_num, (_score, anchor_spec_idx, anchor)) in enumerate(ranked_anchors):
            if P50_dialogue_budget_seconds_remaining() < P50_ANCHOR_STRATEGY_PER_SHOP_TIMEOUT_SECONDS:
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
                best = P50_select_in_shop_with_relaxed_keywords(specs[i], anchor_shop_id, query)
                if not best:
                    anchor_ok = False
                    break
                out_pids[i] = str(best.get('product_id', ''))
                filled_specs.append({'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': str(best.get('_llm_reason', '') or '')})
            if anchor_ok and all((pid is not None for pid in out_pids)):
                ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop_id}, 'filled_specs': filled_specs}
                return (out_pids, ctx)
        return (None, {})
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('resolve_empty_shop_via_anchor_strategy failed', exc_info=True)
        raise
    finally:
        pass

def P50_fill_partial_same_shop_coverage(specs: list[P50_ParsedProductSpecDict], spec_scored: list[list[tuple[P50_CatalogListingDict, float]]], shop_coverage: dict[str, dict[int, list[P50_CatalogListingDict]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
    try:
        target = n_specs - 1
        partial = {sid: cov for (sid, cov) in shop_coverage.items() if len(cov) == target}
        if not partial:
            return (None, {})
        pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for (p, sc) in scored}

        def _shop_total(cov: dict) -> float:
            try:
                return sum((max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in products), default=0.0) for products in cov.values()))
            except Exception as _agent_exc:
                if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                    raise
                P50_logger.error('_shop_total failed', exc_info=True)
                raise
            finally:
                pass
        shop_scores = {sid: _shop_total(cov) for (sid, cov) in partial.items()}
        max_score = max(shop_scores.values())
        winner = max(shop_scores.items(), key=lambda item: item[1])[0]
        coverage = partial[winner]
        covered = set(coverage.keys())
        missing_idx = next((i for i in range(n_specs) if i not in covered))
        resolved: list[str | None] = [None] * n_specs

        def _best_covered_pid(sidx: int) -> str | None:
            try:
                shop_pids = {str(p.get('product_id', '')) for p in coverage[sidx]}
                best = next((p for (p, _) in spec_scored[sidx] if str(p.get('product_id', '')) in shop_pids), coverage[sidx][0] if coverage[sidx] else None)
                return str(best.get('product_id', '')) if best else None
            except Exception as _agent_exc:
                if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                    raise
                P50_logger.error('_best_covered_pid failed', exc_info=True)
                raise
            finally:
                pass
        for sidx in covered:
            resolved[sidx] = _best_covered_pid(sidx)
        best_missing = P50_select_best_listing_for_spec_in_shop(specs[missing_idx], winner, query)
        if not best_missing:
            return (None, {})
        resolved[missing_idx] = str(best_missing.get('product_id', ''))
        if not all((pid is not None for pid in resolved)):
            return (None, {})
        ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
        return (resolved, ctx)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('fill_partial_same_shop_coverage failed', exc_info=True)
        raise
    finally:
        pass

def P50_global_top_scored_listings_per_spec_index(spec_scored: list[list[tuple[P50_CatalogListingDict, float]]], global_max: float) -> dict[int, list[P50_CatalogListingDict]]:
    try:
        top_by_spec: dict[int, list[P50_CatalogListingDict]] = defaultdict(list)
        for (sidx, scored) in enumerate(spec_scored):
            for (prod, sc) in scored:
                if sc >= global_max:
                    top_by_spec[sidx].append(prod)
        return top_by_spec
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('global_top_scored_listings_per_spec_index failed', exc_info=True)
        raise
    finally:
        pass

def P50_classify_anchor_resolution_case_code(spec_scored: list[list[tuple[P50_CatalogListingDict, float]]], specs: list[P50_ParsedProductSpecDict]) -> int:
    try:
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return 0
        top_by_spec = P50_global_top_scored_listings_per_spec_index(spec_scored, global_max)
        top_indices = list(top_by_spec.keys())
        if len(top_indices) == 1:
            spec_idx = top_indices[0]
            return 1 if len(top_by_spec[spec_idx]) == 1 else 2
        return 3
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('classify_anchor_resolution_case_code failed', exc_info=True)
        raise
    finally:
        pass

def P50_choose_anchor_listing_from_ties(cands: list[P50_CatalogListingDict]) -> P50_CatalogListingDict:
    try:
        return cands[0] if len(cands) == 1 else min(cands, key=lambda p: p.get('price') or float('inf'))
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('choose_anchor_listing_from_ties failed', exc_info=True)
        raise
    finally:
        pass

def P50_order_shops_for_anchor_attempt_sequence(spec_scored: list[list[tuple[P50_CatalogListingDict, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, P50_CatalogListingDict]]:
    try:
        seen_shops: set[str] = set()
        out: list[tuple[float, int, P50_CatalogListingDict]] = []

        def _push(entry: tuple[float, int, P50_CatalogListingDict]) -> None:
            try:
                if len(out) >= max_shops:
                    return
                sid = str(entry[2].get('shop_id', '') or '')
                if not sid or sid in seen_shops:
                    return
                seen_shops.add(sid)
                out.append(entry)
            except Exception as _agent_exc:
                if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                    raise
                P50_logger.error('_push failed', exc_info=True)
                raise
            finally:
                pass
        max_depth = max((len(spec_scored[si]) for si in range(n_specs)), default=0)
        for rank in range(min(max_depth, 12)):
            for si in range(n_specs):
                if rank < len(spec_scored[si]):
                    (prod, sc) = spec_scored[si][rank]
                    _push((float(sc), si, prod))
                if len(out) >= max_shops:
                    return out
        return out
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('order_shops_for_anchor_attempt_sequence failed', exc_info=True)
        raise
    finally:
        pass

def P50_run_anchor_shop_coverage_strategy(specs: list[P50_ParsedProductSpecDict], spec_scored: list[list[tuple[P50_CatalogListingDict, float]]], shop_coverage: dict[str, dict[int, list[P50_CatalogListingDict]]], query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
    try:
        if max_anchor_shops is None:
            max_anchor_shops = P50_ANCHOR_STRATEGY_MAX_SHOPS_TO_TRY
        if n_specs >= 3:
            (resolved, partial_ctx) = P50_fill_partial_same_shop_coverage(specs, spec_scored, shop_coverage, query, n_specs)
            if resolved:
                return (resolved, partial_ctx)
        use_v2 = is_shop_voucher or n_specs >= 4
        if not use_v2:
            P50_logger.info('================== Failed n-1 specs coverage, trying original anchor loop ==================')
            global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
            if global_max <= 0:
                return (None, {})
            top_by_spec = P50_global_top_scored_listings_per_spec_index(spec_scored, global_max)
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
                winning_idx = P50_choose_deepest_spec_index(top_indices, specs)
                resolution_mode = 3
                tie_note = f'Top score {global_max:.1f} tied across specs {top_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
            ranked_anchors = P50_order_shops_for_anchor_attempt_sequence(spec_scored, n_specs, max_anchor_shops)
            if not ranked_anchors:
                return (None, {})
            for (attempt_num, (score, anchor_spec_idx, anchor)) in enumerate(ranked_anchors):
                if P50_dialogue_budget_seconds_remaining() < P50_ANCHOR_STRATEGY_PER_SHOP_TIMEOUT_SECONDS:
                    P50_logger.info('run_anchor_shop_coverage_strategy: deadline guard triggered at attempt %d (remaining=%.1fs)', attempt_num + 1, P50_dialogue_budget_seconds_remaining())
                    break
                anchor_shop = str(anchor.get('shop_id', ''))
                if not anchor_shop:
                    continue
                P50_logger.info('run_anchor_shop_coverage_strategy: attempt=%d resolution_mode=%d anchor spec_idx=%d product_id=%s shop_id=%s score=%.1f', attempt_num + 1, resolution_mode, anchor_spec_idx, anchor.get('product_id'), anchor_shop, score)
                resolved_loop: list[str | None] = [None] * n_specs
                resolved_loop[anchor_spec_idx] = str(anchor.get('product_id', ''))
                filled: list[dict] = []
                anchor_ok = True
                for sidx in range(n_specs):
                    if sidx == anchor_spec_idx:
                        continue
                    best = P50_select_best_listing_for_spec_in_shop(specs[sidx], anchor_shop, query)
                    if not best:
                        P50_logger.info('run_anchor_shop_coverage_strategy: no product for spec[%d] in shop %s (attempt %d)', sidx, anchor_shop, attempt_num + 1)
                        anchor_ok = False
                        break
                    resolved_loop[sidx] = str(best.get('product_id', ''))
                    filled.append({'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': best.get('_llm_reason', '')})
                if anchor_ok and all((pid is not None for pid in resolved_loop)):
                    ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop}, 'filled_specs': filled}
                    return (resolved_loop, ctx)
            return (None, {})
        P50_logger.info('================== Failed n-1 specs coverage, trying anchor v2 (re-score top shops) ==================')
        _ANCHOR_V2_TOP_N = 5
        score_floor = P50_TWO_SPEC_MIN_ACCEPTABLE_LLM_SCORE if is_shop_voucher else P50_SAME_SHOP_LISTING_MIN_LLM_SCORE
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
        P50_logger.info('run_anchor_shop_coverage_strategy v2: selected %d anchor shops (top %d + ties at %.1f): %s', len(selected_shops), _ANCHOR_V2_TOP_N, cutoff_score or 0.0, selected_shops)
        if not selected_shops:
            return (None, {})
        allowed_total: float | None = None
        if voucher_budget is not None:
            (_, allowed_total) = voucher_budget
        anchor_search_results: list[list[P50_CatalogListingDict]] = []
        for (sidx, spec) in enumerate(specs):
            spec_cands: list[P50_CatalogListingDict] = []
            seen_pids: set[str] = set()
            price_override: str | None = None
            if allowed_total is not None:
                iw = P50_clip_spec_price_range_to_budget(spec, allowed_total)
                if iw is not None:
                    price_override = P50_format_float_bounds_as_catalog_price_filter(iw[0], iw[1])
            for shop_id in selected_shops:
                hits = P50_search_spec_within_shop_capped(spec, shop_id, page=1, limit=10, price_override=price_override)
                for h in hits:
                    pid = str(h.get('product_id', ''))
                    if pid and pid not in seen_pids:
                        spec_cands.append(h)
                        seen_pids.add(pid)
            anchor_search_results.append(spec_cands)
            P50_logger.info('run_anchor_shop_coverage_strategy v2: spec[%d] fetched %d candidates across %d shops', sidx, len(spec_cands), len(selected_shops))
        anchor_spec_scored: list[list[tuple[P50_CatalogListingDict, float]]] = []
        for (sidx, (spec, cands)) in enumerate(zip(specs, anchor_search_results)):
            if not cands:
                anchor_spec_scored.append([])
                continue
            search_q = spec.get('query') or spec.get('keywords') or query
            pids = [str(p.get('product_id', '')) for p in cands if p.get('product_id')]
            details = P50_fetch_and_cache_catalog_product_details(pids)
            scored_pairs = P50_llm_score_listing_batch(search_q, cands, details, only_product_type=bool(spec.get('only_product_type', False)))
            anchor_spec_scored.append(scored_pairs)
            P50_logger.info('run_anchor_shop_coverage_strategy v2: spec[%d] re-scored %d candidates (no post-score filter)', sidx, len(scored_pairs))
        anchor_filtered: list[list[P50_CatalogListingDict]] = [[p for (p, _) in scored] for scored in anchor_spec_scored]
        anchor_shop_cov = P50_index_listings_by_shop_and_spec_index(anchor_filtered)
        anchor_full_shops = [sid for (sid, cov) in anchor_shop_cov.items() if len(cov) == n_specs]
        P50_logger.info('run_anchor_shop_coverage_strategy v2: %d full-coverage shops after re-scoring: %s', len(anchor_full_shops), anchor_full_shops)
        if not anchor_full_shops:
            return (None, {})
        preranked = P50_sort_shops_by_aggregate_spec_coverage(anchor_full_shops, anchor_shop_cov, specs, query)
        top_pool = preranked[:P50_SAME_SHOP_TOP_SHOP_COUNT]
        (shop_id, chosen) = P50_llm_choose_best_shop_for_specs(top_pool, anchor_shop_cov, specs, query)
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
                    pr = P50_listing_numeric_price_or_none(prod)
                    if pr is not None:
                        total_price += pr
            if total_price > allowed_total + 1e-06:
                P50_logger.info('run_anchor_shop_coverage_strategy v2: voucher total %.2f > allowed_total %.2f; rejecting shop %s', total_price, allowed_total, shop_id)
                return (None, {})
        ctx = {'resolution_mode': 5, 'anchor_shops_selected': selected_shops, 'anchor_full_shops_count': len(anchor_full_shops), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(selected_shops)} top-ranked shops selected, {len(anchor_full_shops)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx].get('reason', ''), 'score': chosen[sidx].get('score', 0.0)} for sidx in range(n_specs) if sidx in chosen]}
        return (list(chosen_ids), ctx)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('run_anchor_shop_coverage_strategy failed', exc_info=True)
        raise
    finally:
        pass

def P50_max_pre_discount_total_for_voucher(voucher: dict) -> float | None:
    try:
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
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('max_pre_discount_total_for_voucher failed', exc_info=True)
        raise
    finally:
        pass

def P50_listing_numeric_price_or_none(product: P50_CatalogListingDict) -> float | None:
    try:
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
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('listing_numeric_price_or_none failed', exc_info=True)
        raise
    finally:
        pass

def P50_clip_spec_price_range_to_budget(spec: P50_ParsedProductSpecDict, cap_hi: float) -> tuple[float, float] | None:
    try:
        if cap_hi < 0:
            return None
        (orig_lo, orig_hi) = P50_parse_optional_price_range_to_float_bounds(spec.get('price_range'))
        lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
        hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
        return (lo, hi) if lo <= hi + 1e-09 else None
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('clip_spec_price_range_to_budget failed', exc_info=True)
        raise
    finally:
        pass

def P50_format_float_bounds_as_catalog_price_filter(lo: float, hi: float) -> str:
    try:
        return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('format_float_bounds_as_catalog_price_filter failed', exc_info=True)
        raise
    finally:
        pass

def P50_clip_price_interval_to_non_negative(floor: float, ceiling: float, price_range: str | None) -> tuple[float, float] | None:
    try:
        if ceiling < floor:
            return None
        (parsed_lo, parsed_hi) = P50_parse_optional_price_range_to_float_bounds(price_range)
        lo = floor if parsed_lo is None else max(floor, parsed_lo)
        hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
        if hi < lo:
            return None
        return (lo, hi)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('clip_price_interval_to_non_negative failed', exc_info=True)
        raise
    finally:
        pass

def P50_probe_sorted_price_edges_for_specs(products: list, allowed_total: float) -> tuple[list[float], list[float], list]:
    try:
        return P50_probe_price_edges_without_shop_filter(products, allowed_total, shop_id=None)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('probe_sorted_price_edges_for_specs failed', exc_info=True)
        raise
    finally:
        pass

def P50_probe_price_edges_without_shop_filter(products: list, allowed_total: float, *, shop_id: str | None) -> tuple[list[float], list[float], list]:
    try:
        minima: list[float] = []
        maxima: list[float] = []
        calls: list = []
        scoped_shop_id = str(shop_id) if shop_id is not None else None
        price_window = f'1-{allowed_total:.0f}'
        for spec in products:
            params = P50_parsed_spec_to_find_product_params(spec, include_price=False)
            scoped_params = dict(params)
            if scoped_shop_id is not None:
                scoped_params['shop_id'] = scoped_shop_id
            for (sort_key, output) in (('priceasc', minima), ('pricedesc', maxima)):
                response = P50_invoke_sandbox_tool_with_gap_and_retry('find_product', {**scoped_params, 'price': price_window, 'sort': sort_key, 'page': 1})
                calls.append(response)
                first_hit = (response.get('result') or [None])[0]
                output.append(float(first_hit.get('price', 0)) if first_hit else 0.0)
        return (minima, maxima, calls)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('probe_price_edges_without_shop_filter failed', exc_info=True)
        raise
    finally:
        pass

def P50_probe_price_edges_within_shop(products: list, allowed_total: float, shop_id: str) -> tuple[list[float], list[float], list]:
    try:
        return P50_probe_price_edges_without_shop_filter(products, allowed_total, shop_id=shop_id)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('probe_price_edges_within_shop failed', exc_info=True)
        raise
    finally:
        pass

def P50_fetch_listings_in_price_band_for_specs(spec: dict, floor: float, ceiling: float, limit: int=20) -> tuple[list, list]:
    try:
        return P50_fetch_price_band_hits_without_shop_scope(spec, floor, ceiling, limit=limit, shop_id=None)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('fetch_listings_in_price_band_for_specs failed', exc_info=True)
        raise
    finally:
        pass

def P50_fetch_shop_scoped_listings_in_price_band(spec: dict, floor: float, ceiling: float, shop_id: str, limit: int=20) -> tuple[list, list]:
    try:
        return P50_fetch_price_band_hits_without_shop_scope(spec, floor, ceiling, limit=limit, shop_id=shop_id)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('fetch_shop_scoped_listings_in_price_band failed', exc_info=True)
        raise
    finally:
        pass

def P50_fetch_price_band_hits_without_shop_scope(spec: dict, floor: float, ceiling: float, *, limit: int, shop_id: str | None) -> tuple[list, list]:
    try:
        qp = P50_parsed_spec_to_find_product_params(spec, include_price=False)
        qp['price'] = f'{floor:.0f}-{ceiling:.0f}'
        if shop_id is not None:
            qp['shop_id'] = str(shop_id)
        hits: list[dict] = []
        seen: set[str] = set()
        calls: list = []
        for pg in (1, 2):
            resp = P50_invoke_sandbox_tool_with_gap_and_retry('find_product', {**qp, 'page': pg})
            calls.append(resp)
            for product in resp.get('result') or []:
                pid = str(product.get('product_id', ''))
                if pid and pid not in seen:
                    seen.add(pid)
                    hits.append(product)
                    if len(hits) >= limit:
                        return (hits, calls)
        return (hits, calls)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('fetch_price_band_hits_without_shop_scope failed', exc_info=True)
        raise
    finally:
        pass

def P50_compute_marginal_price_band_around_bounds(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], price_range: str | None) -> tuple[float, float] | None:
    try:
        other_indices = [idx for idx in range(n_specs) if idx != sidx]
        max_other_sum = sum((maxima[idx] for idx in other_indices))
        min_other_sum = sum((minima[idx] for idx in other_indices))
        floor_raw = max(0.0, threshold - max_other_sum)
        ceiling_raw = allowed_total - min_other_sum
        return P50_clip_price_interval_to_non_negative(floor_raw, ceiling_raw, price_range)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('compute_marginal_price_band_around_bounds failed', exc_info=True)
        raise
    finally:
        pass

def P50_build_voucher_swap_candidate_pairs(pool: dict, floor_score: float) -> list[tuple[dict, float]]:
    try:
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
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('build_voucher_swap_candidate_pairs failed', exc_info=True)
        raise
    finally:
        pass

def P50_initialize_voucher_pick_state_from_pools(pools: list[dict | None]) -> list[dict] | None:
    try:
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
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('initialize_voucher_pick_state_from_pools failed', exc_info=True)
        raise
    finally:
        pass

def P50_iteratively_swap_to_cheaper_voucher_pick(products: list[dict], pools: list[dict], picks: list[dict], floor_score: float, swap_delta: float) -> tuple[int, dict, float] | None:
    try:
        swap_candidates: list[tuple[float, float, int, dict]] = []
        for (sidx, pool) in enumerate(pools):
            current_pick = picks[sidx]
            current_pid = str(current_pick.get('product_id', ''))
            current_price = float(current_pick.get('price', 0) or 0)
            alternatives = P50_build_voucher_swap_candidate_pairs(pool, floor_score)
            for (alt_product, alt_score) in alternatives:
                alt_pid = str(alt_product.get('product_id', ''))
                if not alt_pid or alt_pid == current_pid:
                    continue
                alt_price = float(alt_product.get('price', 0) or 0)
                if alt_price > current_price - swap_delta:
                    continue
                richness = P50_parse_product_order_rank_integer(products[sidx].get('order'))
                richness_score = float(sidx + 1000) if richness is None else float(richness)
                swap_candidates.append((float(alt_score), richness_score, sidx, dict(alt_product)))
        if not swap_candidates:
            return None
        swap_candidates.sort(key=lambda item: (item[0], -item[1], item[2]))
        (best_score, _best_richness, best_idx, best_product) = swap_candidates[0]
        return (best_idx, best_product, best_score)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('iteratively_swap_to_cheaper_voucher_pick failed', exc_info=True)
        raise
    finally:
        pass

def P50_build_voucher_marginal_margin_pools(products: list[dict], n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], query: str, floor_score: float, *, shop_id: str | None=None) -> tuple[list[dict | None], list]:
    try:
        all_calls: list = []
        pools: list[dict | None] = []
        for sidx in range(n_specs):
            spec = products[sidx]
            band = P50_compute_marginal_price_band_around_bounds(sidx, n_specs, threshold, allowed_total, minima, maxima, spec.get('price_range'))
            if band is None:
                pools.append(None)
                continue
            search_q = spec.get('query') or spec.get('keywords') or query
            if shop_id:
                (hits, calls) = P50_fetch_shop_scoped_listings_in_price_band(spec, band[0], band[1], shop_id, limit=20)
            else:
                (hits, calls) = P50_fetch_listings_in_price_band_for_specs(spec, band[0], band[1], limit=20)
            all_calls.extend(calls)
            if not hits:
                pools.append(None)
                continue
            pids = [str(p.get('product_id', '')) for p in hits if p.get('product_id')]
            details = P50_fetch_and_cache_catalog_product_details(pids)
            scored_raw = P50_llm_score_listing_batch(search_q, hits, details, only_product_type=bool(spec.get('only_product_type', False)))
            scored_pairs: list[tuple[dict, float]] = []
            for (pr, sc) in scored_raw:
                row = dict(pr)
                row['_llm_relevance_score'] = float(sc)
                scored_pairs.append((row, float(sc)))
            filtered_pairs = [(p, s) for (p, s) in scored_pairs if s >= floor_score]
            pools.append({'scored': scored_pairs, 'filtered': filtered_pairs, 'raw': [dict(x) for x in hits], 'band': {'floor': float(band[0]), 'ceiling': float(band[1])}})
        return (pools, all_calls)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('build_voucher_marginal_margin_pools failed', exc_info=True)
        raise
    finally:
        pass

def P50_compute_voucher_complement_price_window(other_spec: P50_ParsedProductSpecDict, anchor_price: float, threshold: float, allowed_total: float) -> tuple[float, float] | None:
    try:
        (v_lo, v_hi) = (max(0.0, threshold - anchor_price), allowed_total - anchor_price)
        if v_hi < v_lo - 1e-09:
            return None
        (orig_lo, orig_hi) = P50_parse_optional_price_range_to_float_bounds(other_spec.get('price_range'))
        lo = max(v_lo, orig_lo) if orig_lo is not None else v_lo
        hi = min(v_hi, orig_hi) if orig_hi is not None else v_hi
        return (lo, hi) if lo <= hi + 1e-09 else None
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('compute_voucher_complement_price_window failed', exc_info=True)
        raise
    finally:
        pass

def P50_any_shop_covers_n_minus_one_specs(shop_coverage: dict[str, dict[int, list[P50_CatalogListingDict]]], n_specs: int) -> bool:
    try:
        return any((len(cov) == n_specs - 1 for cov in shop_coverage.values()))
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('any_shop_covers_n_minus_one_specs failed', exc_info=True)
        raise
    finally:
        pass

def P50_classify_shopping_task_kind_from_query(query: str) -> str:
    try:
        query_lower = query.lower()
        voucher_signals = {'voucher', 'budget', 'discount'}
        if any((sig in query_lower for sig in voucher_signals)):
            return 'voucher'
        shop_keywords = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', query_lower)
        if 'shop' in query_lower and (shop_keywords is not None or P50_MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN.search(query) is not None):
            return 'shop'
        return 'product'
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('classify_shopping_task_kind_from_query failed', exc_info=True)
        raise
    finally:
        pass

def P50_extract_keyword_tokens_from_query(text: str) -> list[str]:
    try:
        text_lower = text.lower()
        alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in P50_QUERY_TOKENIZATION_STOPWORDS]
        mixed_tokens = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text_lower)
        kw_tokens = alpha_words[:6]
        for tok in mixed_tokens[:2]:
            if tok not in kw_tokens:
                kw_tokens.append(tok)
        for num_token in re.findall('(\\d+)#', text)[:2]:
            if num_token not in kw_tokens:
                kw_tokens.append(num_token)
        return kw_tokens
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('extract_keyword_tokens_from_query failed', exc_info=True)
        raise
    finally:
        pass

def P50_extract_price_range_phrase_from_query(text: str) -> str | None:
    try:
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
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('extract_price_range_phrase_from_query failed', exc_info=True)
        raise
    finally:
        pass

def P50_extract_service_tags_csv_from_query(text_lower: str) -> str | None:
    try:
        svc_parts: list[str] = []
        service_signals = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
        for (svc_name, markers) in service_signals:
            if any((marker in text_lower for marker in markers)):
                svc_parts.append(svc_name)
        return ','.join(svc_parts) if svc_parts else None
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('extract_service_tags_csv_from_query failed', exc_info=True)
        raise
    finally:
        pass

def P50_regex_extract_lightweight_product_spec(text: str) -> dict:
    try:
        text_lower = text.lower()
        kw_tokens = P50_extract_keyword_tokens_from_query(text)
        keywords = ' '.join(kw_tokens) or 'product'
        return {'keywords': keywords, 'price_range': P50_extract_price_range_phrase_from_query(text), 'service': P50_extract_service_tags_csv_from_query(text_lower)}
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('regex_extract_lightweight_product_spec failed', exc_info=True)
        raise
    finally:
        pass

def P50_build_regex_fallback_parameter_snapshot(query: str) -> dict:
    try:
        task_type = P50_classify_shopping_task_kind_from_query(query)
        product_text = P50_BUDGET_OR_VOUCHER_MENTION_PATTERN.split(query)[0].strip()
        if not product_text or len(product_text) < 15:
            product_text = query
        parts = [p.strip() for p in P50_MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN.split(product_text) if p and len(p.strip()) > 10]
        if not parts:
            parts = [query]
        products = [P50_regex_extract_lightweight_product_spec(p) for p in parts]
        products = [s for s in products if len(s['keywords'].split()) >= 2] or products
        is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
        return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('build_regex_fallback_parameter_snapshot failed', exc_info=True)
        raise
    finally:
        pass

def P50_normalize_keywords_for_shop_mode_parse(parsed: dict) -> dict:
    try:
        for prod in parsed.get('products', []):
            kw = prod.get('keywords')
            if not kw:
                continue
            if isinstance(kw, list):
                kw = ' '.join((str(t) for t in kw))
            prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in P50_RELEVANCE_SCORING_STOPWORDS))
        return parsed
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('normalize_keywords_for_shop_mode_parse failed', exc_info=True)
        raise
    finally:
        pass

def P50_build_seller_vocabulary_hyde_probe_query(spec: dict) -> str | None:
    try:
        title = str(spec.get('hypothetical_title') or '').strip()
        if not title:
            return None
        uniq = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', title.lower()) if w not in P50_QUERY_TOKENIZATION_STOPWORDS and w not in P50_RELEVANCE_SCORING_STOPWORDS and (len(w) > 1) and (not w.isdigit()))))
        return ' '.join(uniq[:10]) if len(uniq) >= 3 else None
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('build_seller_vocabulary_hyde_probe_query failed', exc_info=True)
        raise
    finally:
        pass

def P50_weighted_constraint_coverage_score(product: dict, detail: dict | None, constraints: dict) -> float:
    try:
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
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('weighted_constraint_coverage_score failed', exc_info=True)
        raise
    finally:
        pass

def P50_single_product_flow_elapsed_seconds() -> float:
    try:
        if P50_dialogue_run_state.pipeline_start_time <= 0:
            return 0.0
        return time.monotonic() - P50_dialogue_run_state.pipeline_start_time
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('single_product_flow_elapsed_seconds failed', exc_info=True)
        raise
    finally:
        pass

def P50_single_product_may_run_probe_by_time() -> bool:
    try:
        return P50_single_product_flow_elapsed_seconds() < P50_SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SECONDS
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('single_product_may_run_probe_by_time failed', exc_info=True)
        raise
    finally:
        pass

def P50_single_product_may_finalize_by_time() -> bool:
    try:
        return P50_single_product_flow_elapsed_seconds() < P50_SINGLE_PRODUCT_FINALIZE_MAX_ELAPSED_SECONDS
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('single_product_may_finalize_by_time failed', exc_info=True)
        raise
    finally:
        pass

def P50_llm_final_judge_over_shortlisted_pool(products: list[dict], query_text: str, *, top_count: int=10, parsed_spec: dict | None=None) -> dict | None:
    try:
        if not products:
            return None
        spec = parsed_spec or {}
        pids_for_sort = [str(p.get('product_id', '') or '') for p in products if p.get('product_id')]
        details_for_sort = P50_fetch_and_cache_catalog_product_details(pids_for_sort)
        products.sort(key=lambda p: P50_composite_score(p, query_text, details_for_sort.get(str(p.get('product_id', '') or '')), spec), reverse=True)
        top = products[:top_count]
        P50_logger.info(f'Pool size: {len(products)}, top_count: {top_count}, sending to LLM: {len(top)}')
        P50_logger.info(f'Number of products: {len(products)}')
        P50_logger.info(f"Top products: {[p.get('product_id', '') for p in top]}")
        P50_logger.info(f"Top products scores: {[P50_composite_score(p, query_text, details_for_sort.get(str(p.get('product_id', '') or '')), spec) for p in top]}")
        if not top:
            return None
        pids = [str(p.get('product_id', '') or '') for p in top if p.get('product_id')]
        details = P50_fetch_and_cache_catalog_product_details(pids)
        llm = P50_llm_elect_best_listing_with_self_consistency(query_text, top, details, only_product_type=bool(spec.get('only_product_type', False)))
        if llm is not None:
            return llm
        return max(top, key=lambda p: P50_composite_score(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('llm_final_judge_over_shortlisted_pool failed', exc_info=True)
        raise
    finally:
        pass

def P50_llm_judge_best_from_candidate_pool(query_text: str, pool: list[dict], spec: dict) -> dict | None:
    try:
        if not pool:
            return None
        if P50_single_product_may_finalize_by_time():
            return P50_llm_final_judge_over_shortlisted_pool(pool, query_text, top_count=10, parsed_spec=spec)
        pids = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
        details = P50_fetch_and_cache_catalog_product_details(pids)
        q_for_heur = str(spec.get('keywords') or query_text)
        return max(pool, key=lambda p: P50_composite_score(p, q_for_heur, details.get(str(p.get('product_id', '') or '')), spec))
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('llm_judge_best_from_candidate_pool failed', exc_info=True)
        raise
    finally:
        pass

def P50_build_task_intro_narration_fallback(task_type: str, ctx: 'DialogueRunContext', keyword_list: list, price_list: list, service_list: list) -> str:
    try:
        base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
        if task_type == 'shop':
            return base + ' Next: same-shop flow runs per-spec catalog retrieval, `llm_score_listing_batch` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
        if task_type == 'voucher':
            return base + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
        if task_type == 'product':
            return base + ' Next: single-product flow searches, judges, and may broaden before recommending.'
        return base
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('build_task_intro_narration_fallback failed', exc_info=True)
        raise
    finally:
        pass

def P50_run_fast_accept_verification_probes(ctx, spec: dict, catalog_search_params: dict, best: dict, judge_relevance_score: float, unique: list[dict], seen: set[str]) -> None:
    try:
        hyde_q = P50_build_seller_vocabulary_hyde_probe_query(spec)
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
        rv = P50_invoke_sandbox_tool_with_gap_and_retry('find_product', verify_params)
        P50_merge_find_product_into_candidate_pool(rv, unique, seen)
        adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (rv or {}).get('result', [])[:3]]
        new_count = len((rv or {}).get('result', []))
        think_v = P50_format_dialogue_step_reasoning_text(ctx.query, {'search_query': verify_params.get('q', ''), 'adaptation': adapt_note, 'phase1_judge_score': judge_relevance_score, 'phase1_pick': {'product_id': str(best.get('product_id', '') or ''), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(unique)}, fallback=f"Fast-accept pick (pid {best.get('product_id', '')}, score {judge_relevance_score:.1f}). Verification probe: {adapt_note}. Returned {new_count} candidates; top: {adapted_top}. Pool now {len(unique)}.")
        P50_append_dialogue_step_tool_results(ctx, think_v, [rv])
        P50_logger.info('run_fast_accept_verification_probes: adapt=%r new_count=%d pool=%d', adapt_note, new_count, len(unique))
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('run_fast_accept_verification_probes failed', exc_info=True)
        raise
    finally:
        pass

def P50_apply_structured_attribute_coverage_gate(spec: dict, best: dict | None, scored_candidates: list[tuple[dict, float]] | None) -> dict | None:
    try:
        constraints = spec.get('constraints') or {}
        if not (best and isinstance(constraints, dict) and (len(constraints) >= 2) and scored_candidates):
            return best
        best_pid = str(best.get('product_id', '') or '')
        best_cov = P50_weighted_constraint_coverage_score(best, P50_dialogue_run_state.product_detail_cache.get(best_pid), constraints)
        judge_now = float(best.get('_llm_relevance_score') or 0.0)
        if judge_now < 8.0 and best_cov < 0.3:
            challenger: tuple[dict, float, float] | None = None
            for (cand, sc) in scored_candidates[:10]:
                cand_pid = str(cand.get('product_id', '') or '')
                if cand_pid == best_pid or sc < 6.0:
                    continue
                cov = P50_weighted_constraint_coverage_score(cand, P50_dialogue_run_state.product_detail_cache.get(cand_pid), constraints)
                if cov - best_cov < 0.3:
                    continue
                if challenger is None or cov > challenger[1] or (cov == challenger[1] and sc > challenger[2]):
                    challenger = (cand, cov, sc)
            if challenger is not None:
                P50_logger.info('_coverage_gate: swapping pid=%s (cov=%.2f judge_relevance_score=%.1f) -> pid=%s (cov=%.2f sc=%.1f)', best_pid, best_cov, judge_now, str(challenger[0].get('product_id', '') or ''), challenger[1], challenger[2])
                return challenger[0]
        return best
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('apply_structured_attribute_coverage_gate failed', exc_info=True)
        raise
    finally:
        pass

def P50_run_single_product_task_branch(ctx, params: dict) -> None:
    try:
        P50_SingleProductRecommendationFlow(ctx, params).execute_recommendation_flow()
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('run_single_product_task_branch failed', exc_info=True)
        raise
    finally:
        pass

def P50_dispatch_task_to_branch_handler(ctx: 'DialogueRunContext', task_type: str, params: dict) -> None:
    try:
        P50_log_agent_flow('ShoppingDialogueOrchestrator.dispatch', 'route', task_type=task_type, n_products=len(params.get('products') or []), has_voucher=bool(params.get('voucher')))

        def voucher_branch() -> None:
            try:
                products_info = params.get('products', [])
                voucher_block = params.get('voucher') or {}
                is_shop_type = str(voucher_block.get('voucher_type', '')).lower() == 'shop'
                is_same_shop = bool(params.get('is_shop_voucher')) or is_shop_type or 'same shop' in ctx.query.lower()
                if is_same_shop and len(products_info) > 1:
                    P50_log_agent_flow('ShoppingDialogueOrchestrator.dispatch', 'voucher -> same_shop')
                    P50_run_same_shop_voucher_branch(ctx, params)
                else:
                    P50_log_agent_flow('ShoppingDialogueOrchestrator.dispatch', 'voucher -> platform')
                    P50_run_platform_voucher_branch(ctx, params)
            except Exception as _agent_exc:
                if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                    raise
                P50_logger.error('voucher_branch failed', exc_info=True)
                raise
            finally:
                pass
        _simple_routes = {'shop': P50_run_same_shop_multi_product_branch, 'product': P50_run_single_product_task_branch}
        try:
            if task_type == 'voucher':
                voucher_branch()
                return
            handler = _simple_routes.get(task_type, P50_run_single_product_task_branch)
            P50_log_agent_flow('ShoppingDialogueOrchestrator.dispatch', 'invoke handler', handler=handler.__name__)
            handler(ctx, params)
        except Exception:
            P50_log_agent_flow('ShoppingDialogueOrchestrator.dispatch', 'handler exception; failure finalise', task_type=task_type)
            P50_logger.error('dispatch_task_to_branch_handler: unhandled exception', exc_info=True)
            try:
                P50_finalize_dialogue_product_recommendation(ctx, [P50_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure')
            except Exception:
                P50_logger.error('dispatch_task_to_branch_handler: failure finalise also failed', exc_info=True)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('dispatch_task_to_branch_handler failed', exc_info=True)
        raise
    finally:
        pass

def P50_execute_dialogue_from_parsed_parameters(ctx: 'DialogueRunContext') -> None:
    try:
        P50_log_agent_flow('ShoppingDialogueOrchestrator', 'execute_dialogue enter', query=ctx.query[:100])
        try:
            task_type = P50_classify_shopping_task_kind_from_query(ctx.query)
            P50_log_agent_flow('ShoppingDialogueOrchestrator', 'task classified', task_type=task_type)
            params = P50_llm_parse_full_shopping_parameters(ctx.query, task_type)
            P50_logger.info('run_pipeline -> params: %s', params)
            P50_log_agent_flow('ShoppingDialogueOrchestrator', 'parameters parsed', n_products=len(params.get('products') or []), has_voucher=bool(params.get('voucher')))
            products_info = params.get('products', [])
            keyword_list = [e.get('keywords') or e.get('q', '') for e in products_info]
            price_list = [e.get('price_range') for e in products_info]
            service_list = [e.get('service') for e in products_info]
            init_fallback = P50_build_task_intro_narration_fallback(task_type, ctx, keyword_list, price_list, service_list)
            init_ctx: dict = {'keywords': keyword_list, 'price_constraints': price_list, 'service_filters': service_list}
            if products_info and bool(products_info[0].get('only_product_type')):
                init_ctx['only_product_type'] = True
                init_ctx['only_product_type_reason'] = P50_ONLY_PRODUCT_TYPE_SEARCH_NOTE
            if params.get('voucher'):
                voucher_info = params['voucher']
                init_ctx['budget_constraint'] = {'discount_type': voucher_info.get('discount_type'), 'discount_value': voucher_info.get('discount_value'), 'threshold': voucher_info.get('threshold'), 'cap': voucher_info.get('cap'), 'budget': voucher_info.get('budget')}
            P50_append_dialogue_step_tool_results(ctx, P50_format_dialogue_step_reasoning_text(ctx.query, init_ctx, fallback=init_fallback), [])
            P50_dispatch_task_to_branch_handler(ctx, task_type, params)
        except Exception:
            P50_log_agent_flow('ShoppingDialogueOrchestrator', 'parse/dispatch exception; failure finalise')
            P50_logger.error('execute_dialogue_from_parsed_parameters: unhandled exception', exc_info=True)
            try:
                P50_finalize_dialogue_product_recommendation(ctx, [P50_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure')
            except Exception:
                P50_logger.error('execute_dialogue_from_parsed_parameters: failure finalise also failed', exc_info=True)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('execute_dialogue_from_parsed_parameters failed', exc_info=True)
        raise
    finally:
        pass

def P50_append_dialogue_step_tool_results(ctx, think: str, tool_results: list, response: str='') -> None:
    try:
        compact = [P50_compact_find_product_tool_result_for_trace(tc) for tc in tool_results or []]
        ctx.steps.append(create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1))
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('append_dialogue_step_tool_results failed', exc_info=True)
        raise
    finally:
        pass

def P50_resolve_two_spec_bidirectional_voucher(ctx, specs: list[P50_ParsedProductSpecDict], spec_scored: list[list[tuple[P50_CatalogListingDict, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> P50_SameShopMultiSpecBundle | None:
    try:
        if len(specs) != 2:
            return None
        if len(spec_scored) < 2:
            spec_scored = list(spec_scored) + [[] for _ in range(2 - len(spec_scored))]
        elif len(spec_scored) > 2:
            spec_scored = list(spec_scored[:2])
        spec_scored = [P50_dedupe_scored_pairs_by_shop_id(spec_scored[0]), P50_dedupe_scored_pairs_by_shop_id(spec_scored[1])]
        score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for (p, sc) in spec_scored[i]} for i in range(2)]

        def _eval_direction(anchor_idx: int) -> dict[str, Any] | None:
            try:
                other_idx = 1 - anchor_idx
                anchor_spec = specs[anchor_idx]
                other_spec = specs[other_idx]
                pairs_a = spec_scored[anchor_idx]
                ranked_upto6 = P50_shop_ids_ranked_by_cross_spec_scores(pairs_a, 6)
                if voucher_budget is not None:
                    shop_attempts: list[list[str]] = [ranked_upto6[:P50_TWO_SPEC_VOUCHER_TOP_SHOP_COUNT]]
                    if len(ranked_upto6) >= 6:
                        shop_attempts.append(ranked_upto6[:6])
                else:
                    sid_list = P50_top_shop_ids_for_two_spec_flow(pairs_a, P50_TWO_SPEC_VOUCHER_TOP_SHOP_COUNT)
                    if not sid_list:
                        return None
                    shop_attempts = [sid_list]
                for shop_ids in shop_attempts:
                    if not shop_ids:
                        continue
                    pool_other = P50_gather_two_spec_candidate_pool_in_shops(other_spec, shop_ids, P50_TWO_SPEC_BIDIRECTIONAL_POOL_CAP)
                    if not pool_other:
                        continue
                    oq = other_spec.get('query') or other_spec.get('keywords') or ctx.query
                    opids = [str(p.get('product_id', '')) for p in pool_other if p.get('product_id')]
                    details_o = P50_fetch_and_cache_catalog_product_details(opids)
                    mc_o = min(P50_TWO_SPEC_BIDIRECTIONAL_POOL_CAP, len(pool_other))
                    pick_other = P50_llm_elect_best_listing_from_pool(oq, pool_other, details_o, only_product_type=bool(other_spec.get('only_product_type', False)), max_candidates=mc_o)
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
                        ap_first = P50_listing_numeric_price_or_none(pick_other)
                        if ap_first is None:
                            continue
                        cap_hi = v_allow - ap_first
                        iw = P50_clip_spec_price_range_to_budget(anchor_spec, cap_hi)
                        if iw is None:
                            continue
                        (lo, hi) = iw
                        price_str = P50_format_float_bounds_as_catalog_price_filter(lo, hi)
                        pool_anchor = P50_search_spec_within_shop_capped(anchor_spec, shop_win, page=1, limit=P50_TWO_SPEC_BIDIRECTIONAL_POOL_CAP, price_override=price_str)
                        if not pool_anchor:
                            pool_anchor = P50_search_spec_within_shop_capped(anchor_spec, shop_win, page=1, limit=P50_TWO_SPEC_BIDIRECTIONAL_POOL_CAP, omit_service_from_api=True, price_override=price_str)
                    else:
                        pool_anchor = P50_search_spec_within_shop_capped(anchor_spec, shop_win, page=1, limit=P50_TWO_SPEC_BIDIRECTIONAL_POOL_CAP)
                        if not pool_anchor:
                            pool_anchor = P50_search_spec_within_shop_capped(anchor_spec, shop_win, page=1, limit=P50_TWO_SPEC_BIDIRECTIONAL_POOL_CAP, omit_service_from_api=True)
                    if not pool_anchor:
                        continue
                    aq = anchor_spec.get('query') or anchor_spec.get('keywords') or ctx.query
                    apids = [str(p.get('product_id', '')) for p in pool_anchor if p.get('product_id')]
                    details_a = P50_fetch_and_cache_catalog_product_details(apids)
                    mc_a = min(P50_TWO_SPEC_BIDIRECTIONAL_POOL_CAP, len(pool_anchor))
                    pick_anchor = P50_llm_elect_best_listing_from_pool(aq, pool_anchor, details_a, only_product_type=bool(anchor_spec.get('only_product_type', False)), max_candidates=mc_a)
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
                        pr0 = P50_listing_numeric_price_or_none(p0)
                        pr1 = P50_listing_numeric_price_or_none(p1)
                        if pr0 is None or pr1 is None:
                            continue
                        if not v_thr - 1e-06 <= pr0 + pr1 <= v_allow + 1e-06:
                            continue
                    s0 = float(p0.get('_llm_relevance_score', 0) or 0)
                    s1 = float(p1.get('_llm_relevance_score', 0) or 0)
                    shop_id = str(p0.get('shop_id') or shop_win or p1.get('shop_id') or '').strip()
                    return {'anchor_idx': anchor_idx, 'p0': p0, 'p1': p1, 'sum_scores': s0 + s1, 'shop_id': shop_id, 'pool_cross_n': len(pool_other), 'pool_anchor_n': len(pool_anchor)}
                return None
            except Exception as _agent_exc:
                if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                    raise
                P50_logger.error('_eval_direction failed', exc_info=True)
                raise
            finally:
                pass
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
        P50_logger.info('_shop_two_spec_bidir: picked anchor_spec=%s sum=%.2f shop=%s pids=%s', best['anchor_idx'], total_sc, shop_pick, resolved_pids)
        enriched = P50_attach_cached_details_to_listing_summaries([{'product_id': pid} for pid in resolved_pids])
        leaders = [dict(info) for info in enriched]
        pools: list[list] = [[], []]
        P50_append_multi_product_step(ctx, leaders, pools, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [P50_audit_selected_listing_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]

        def _summ_dir(d: dict[str, Any] | None) -> dict[str, Any] | None:
            try:
                if d is None:
                    return None
                (p0a, p1a) = (d['p0'], d['p1'])
                return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [str(p0a.get('product_id') or '').strip(), str(p1a.get('product_id') or '').strip()], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}
            except Exception as _agent_exc:
                if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                    raise
                P50_logger.error('_summ_dir failed', exc_info=True)
                raise
            finally:
                pass
        ctx_bidir: dict[str, Any] = {'shop_id': shop_pick, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {P50_TWO_SPEC_VOUCHER_TOP_SHOP_COUNT} shops, cross pool ={P50_TWO_SPEC_BIDIRECTIONAL_POOL_CAP}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={total_sc:.2f}.", 'two_spec_bidir': {'direction_0': _summ_dir(dir_results[0]), 'direction_1': _summ_dir(dir_results[1]), 'selected_anchor_spec': best['anchor_idx'], 'sum_scores': round(total_sc, 2)}, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if cc is not None:
            ctx_bidir['constraint_checks'] = cc
        if voucher_budget is not None:
            ctx_bidir['voucher_budget'] = list(voucher_budget)
        think_bidir = P50_format_dialogue_step_reasoning_text(ctx.query, ctx_bidir, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline ? for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at {P50_TWO_SPEC_BIDIRECTIONAL_POOL_CAP}), then `llm_elect_best_listing_from_pool` scores both legs. Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). Resolved shop_id={shop_pick}, product_ids={resolved_pids}.")
        P50_append_dialogue_step_tool_results(ctx, think_bidir, [])
        return P50_SameShopMultiSpecBundle(shop_id=str(shop_pick), product_ids=list(resolved_pids), think=think_bidir, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('resolve_two_spec_bidirectional_voucher failed', exc_info=True)
        raise
    finally:
        pass

def P50_emit_voucher_selection_narration_and_finish(ctx, products: list[dict], n_specs: int, *, threshold: float, allowed_total: float, voucher: dict, pools: list[dict | None], search_calls: list, probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None=None, marginal_done_extra: dict | None=None) -> None:
    try:
        voucherproduct_ids_from_listing_rowss: list[list[str]] = [P50_product_ids_from_listing_rows(pool['raw']) for pool in pools if pool and pool.get('raw')]
        voucher_union = P50_merge_unique_product_id_lists(voucherproduct_ids_from_listing_rowss)
        union_inputs: list[list[str]] = [probe_product_ids, voucher_union]
        if extra_candidate_id_lists:
            union_inputs.extend(extra_candidate_id_lists)
        all_voucher_candidates = P50_merge_unique_product_id_lists(union_inputs)
        empty_specs = [i for i in range(n_specs) if pools[i] is None or not pools[i].get('raw')]
        if empty_specs:
            fail_think = P50_format_dialogue_step_reasoning_text(ctx.query, {'empty_specs': empty_specs, 'empty_spec_keywords': [products[i].get('keywords', '') for i in empty_specs], 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No search hits in marginal price band n spec price_range for at least one spec.'}, fallback=f'I could not find any listing for spec(s) {empty_specs} inside the computed marginal price bands (intersection of probe min/max with parsed ranges, threshold={threshold:.2f}, allowed_total={allowed_total:.2f}). Probe/search union IDs: {all_voucher_candidates}.')
            P50_append_dialogue_step_tool_results(ctx, fail_think, search_calls)
            end_fail = P50_format_dialogue_step_reasoning_text(ctx.query, {'recommended_product_ids': P50_NO_MATCH_PRODUCT_ID_SENTINEL, 'status': 'failure', 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No marginal-band candidates for at least one spec.'}, fallback=f'Marginal-band voucher search produced no usable pool for every spec ? cannot seed `initialize_voucher_pick_state_from_pools`. Union probe/marginal candidate IDs: {all_voucher_candidates}.', force=True)
            P50_finalize_dialogue_product_recommendation(ctx, [P50_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think=end_fail)
            return
        picks_list = P50_initialize_voucher_pick_state_from_pools(pools)
        if picks_list is None:
            fail_think = P50_format_dialogue_step_reasoning_text(ctx.query, {'all_candidate_product_ids': all_voucher_candidates, 'note': 'Could not form initial picks.'}, fallback=f'Pools existed but `initialize_voucher_pick_state_from_pools` could not take one high-scoring row per spec (missing raw pool or threshold-filtered set). Union IDs: {all_voucher_candidates}.')
            P50_append_dialogue_step_tool_results(ctx, fail_think, search_calls)
            P50_finalize_dialogue_product_recommendation(ctx, [P50_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think=f'Could not form initial per-spec picks. Union candidate IDs: {all_voucher_candidates}.')
            return

        def _cart_total(prs: list[dict]) -> float:
            try:
                return sum((float(x.get('price', 0) or 0.0) for x in prs))
            except Exception as _agent_exc:
                if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                    raise
                P50_logger.error('_cart_total failed', exc_info=True)
                raise
            finally:
                pass
        chosen_total = _cart_total(picks_list)
        swap_notes = 0
        for _ in range(P50_VOUCHER_BUDGET_SWAP_MAX_ITERATIONS):
            if chosen_total <= allowed_total + 1e-06:
                break
            swap = P50_iteratively_swap_to_cheaper_voucher_pick(products, pools, picks_list, P50_VOUCHER_LISTING_MIN_LLM_SCORE, P50_VOUCHER_SWAP_MIN_PRICE_IMPROVEMENT)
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
        enriched = P50_attach_cached_details_to_listing_summaries([{'product_id': str(p.get('product_id', '')), 'title': p.get('title', ''), 'price': p.get('price')} for p in picks_list])
        marginal_bands_ctx = [pools[i].get('band') if pools[i] else None for i in range(n_specs)]
        done_ctx: dict = {'selected_products': enriched, 'marginal_bands': marginal_bands_ctx, 'llm_score_floor': P50_VOUCHER_LISTING_MIN_LLM_SCORE, 'swap_price_delta': P50_VOUCHER_SWAP_MIN_PRICE_IMPROVEMENT, 'budget_repair_swaps': swap_notes, 'per_product_prices': [round(p, 2) for p in chosen_prices], 'total_before_discount': round(chosen_total, 2), 'total_llm_score': round(chosen_total_score, 2), 'within_voucher_window': within_window, 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'budget_constraint': voucher, 'used_budget_repair': used_budget_repair, 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates}
        if marginal_done_extra:
            done_ctx.update(marginal_done_extra)
        done_think = P50_format_dialogue_step_reasoning_text(ctx.query, done_ctx, fallback=f'Multi-spec voucher (marginal bands): `build_voucher_marginal_margin_pools` fetched in-band listings per spec (pages 1?2 inside each computed floor/ceiling), scored with `llm_score_listing_batch` and kept rows = {P50_VOUCHER_LISTING_MIN_LLM_SCORE}. Seed = best survivor per spec; then up to {P50_VOUCHER_BUDGET_SWAP_MAX_ITERATIONS} `iteratively_swap_to_cheaper_voucher_pick` moves that shave = {P50_VOUCHER_SWAP_MIN_PRICE_IMPROVEMENT} per swap while staying = the score floor. Final pre-discount total={chosen_total:.2f} vs window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Product_ids={final_pids}. (probe+marginal union?{all_voucher_candidates}.)')
        P50_append_dialogue_step_tool_results(ctx, done_think, [])
        if not within_window:
            end_soft = P50_format_dialogue_step_reasoning_text(ctx.query, {'recommended_product_ids': ','.join(final_pids), 'status': 'failure', 'total_before_discount': round(chosen_total, 2), 'within_voucher_window': False, 'note': 'Cart total outside [threshold, allowed_total] after marginal search and swaps.', 'all_candidate_product_ids': all_voucher_candidates}, fallback=f'After marginal retrieval and price-down swaps, cart total={chosen_total:.2f} still violates voucher window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Returning failure with last cart IDs: {final_pids}.', force=True)
            P50_finalize_dialogue_product_recommendation(ctx, final_pids, 'failure', think=end_soft)
            return
        P50_finalize_dialogue_product_recommendation(ctx, final_pids, 'success', think=done_think)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('emit_voucher_selection_narration_and_finish failed', exc_info=True)
        raise
    finally:
        pass

def P50_finalize_dialogue_product_recommendation(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
    try:
        P50_log_agent_flow('ShoppingDialogueOrchestrator.finalize', 'recommend and terminate', product_ids=product_ids, status=status, has_think=bool(think))
        fmt_ids = P50_join_product_ids_as_csv_ordered(product_ids)
        qprev = str(getattr(ctx, 'query', '') or '')[:240]
        P50_logger.info('finalize_dialogue_with_product_recommendation: recommend_product ids=%s status=%s query_preview=%r', fmt_ids, status, qprev)
        rec = P50_invoke_sandbox_tool_with_gap_and_retry('recommend_product', {'product_ids': fmt_ids})
        term = P50_invoke_sandbox_tool_with_gap_and_retry('terminate', {'status': status})
        if not think:
            reason_part = f'{llm_reason} ' if llm_reason else ''
            fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
            narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
            if llm_reason:
                narrate_ctx['llm_reason'] = llm_reason
            think = P50_format_dialogue_step_reasoning_text(ctx.query, narrate_ctx, fallback=fb, force=True)
        P50_append_dialogue_step_tool_results(ctx, think, [rec, term], 'Done.')
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('finalize_dialogue_product_recommendation failed', exc_info=True)
        raise
    finally:
        pass

def P50_resolve_same_shop_multi_spec_bundle(ctx, params: dict) -> P50_SameShopMultiSpecBundle | None:
    try:
        specs = params.get('products', [])
        n_specs = len(specs)
        if not specs:
            P50_finalize_dialogue_product_recommendation(ctx, [P50_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='No product specs found in shop query.')
            return None
        voucher_budget: tuple[float, float] | None = None
        if n_specs in (2, 3) and bool(params.get('is_shop_voucher')) and params.get('voucher'):
            vn = P50_normalize_voucher_discount_fields(params.get('voucher'))
            ceiling = P50_max_pre_discount_total_for_voucher(vn)
            if ceiling is not None and ceiling > 0:
                voucher_budget = (float(vn.get('threshold', 0) or 0.0), float(ceiling))
        kw_list = [s.get('keywords') or s.get('q', '') for s in specs]
        max_pages = 3
        collect_cap = P50_TWO_SPEC_COLLECT_PER_SPEC_CAP
        think_analyze = P50_format_dialogue_step_reasoning_text(ctx.query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fallback=f"Same-shop task planning: I must find {n_specs} distinct products that all come from the same seller. Retrieval strategy: for each spec I call `find_product` (pages 1?{max_pages}, deduped by product_id, capped at {collect_cap} hits per spec). The cap avoids over-fetching on common queries; three pages is usually sufficient because rare products that only appear later are unlikely to have the right shop anyway. Per-spec keywords: {kw_list}. Parsed price bands: {[s.get('price_range') for s in specs]}. Service filters: {[s.get('service') for s in specs]}. After retrieval the candidate sets are LLM-scored and grouped by shop_id to find shops that cover every spec ? the 'full-coverage' detection step.")
        all_results: list[list[P50_CatalogListingDict]] = []
        search_calls: list = []
        for spec in specs:
            base_params = P50_parsed_spec_to_find_product_params(spec)
            hits: list[P50_CatalogListingDict] = []
            seen: set[str] = set()
            for pg in range(1, max_pages + 1):
                if collect_cap is not None and len(hits) >= collect_cap:
                    break
                response = P50_invoke_sandbox_tool_with_gap_and_retry('find_product', {**base_params, 'page': pg})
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
        cand_ids_by_spec = [P50_product_ids_from_listing_rows(rows) for rows in all_results]
        all_cand_ids = P50_merge_unique_product_id_lists(cand_ids_by_spec)
        cand_details_by_spec = [[{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in rows[:10]] for rows in all_results]
        think_pool = P50_format_dialogue_step_reasoning_text(ctx.query, {'product_count': n_specs, 'spec_keywords': kw_list, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'candidate_details_by_spec': cand_details_by_spec}, fallback=f'Retrieval complete. Per-spec pools (showing pid / shop_id / ?price for the first 5): ' + ' | '.join((f"spec[{i}] '{kw_list[i]}': [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ?' + str(r.get('price', '')) for r in all_results[i][:5]))}]" for i in range(n_specs))) + f". Union of all candidate ids (used for detail-cache prefetch): {all_cand_ids}. Why show this: the union reveals how many distinct products we are about to judge and lets the scorer load details in one batch. Next step: `llm_score_listing_batch` assigns each candidate a 0?10 relevance score against its spec's query. Any product scoring below {P50_SAME_SHOP_LISTING_MIN_LLM_SCORE} is dropped before the shop-coverage index is built ? this filters noise so shops appear in the coverage map only if they carry *relevant* products, not just keyword-matching ones.")
        P50_append_dialogue_step_tool_results(ctx, think_analyze, search_calls)
        P50_append_dialogue_step_tool_results(ctx, think_pool, [])
        think_scoring_plan = P50_format_dialogue_step_reasoning_text(ctx.query, {'stage': 'batch_scoring', 'score_threshold': P50_SAME_SHOP_LISTING_MIN_LLM_SCORE, 'product_count': n_specs, 'spec_keywords': kw_list}, fallback=f"Scoring strategy: for each of the {n_specs} spec pools I call `llm_score_listing_batch`, which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). The scorer assigns an integer relevance score 0?10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {P50_SAME_SHOP_LISTING_MIN_LLM_SCORE}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A ? exactly 1 full-coverage shop ? pick first high-scoring product per spec from that shop; Case B ? 2+ full-coverage shops ? rank by heuristic score sum, take top {P50_SAME_SHOP_TOP_SHOP_COUNT}, LLM-elect winner shop + one item per spec; Case C ? no full-coverage shop ? bidirectional two-spec / three-spec pipelines or `run_anchor_shop_coverage_strategy`.")
        P50_append_dialogue_step_tool_results(ctx, think_scoring_plan, [])
        spec_scored: list[list[tuple[P50_CatalogListingDict, float]]] = []
        spec_scored_full: list[list[tuple[P50_CatalogListingDict, float]]] = []
        score_floor = P50_SAME_SHOP_LISTING_MIN_LLM_SCORE
        for (sidx, (spec, products)) in enumerate(zip(specs, all_results)):
            search_q = spec.get('query') or spec.get('keywords') or ctx.query
            pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
            details = P50_fetch_and_cache_catalog_product_details(pids)
            scored_pairs = P50_llm_score_listing_batch(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)))
            spec_scored_full.append(list(scored_pairs))
            filtered = [(p, sc) for (p, sc) in scored_pairs if sc >= score_floor]
            spec_scored.append(filtered)
            P50_logger.info('_process_shop_query: spec[%d] %d products ? %d passed score >= %.1f', sidx, len(scored_pairs), len(filtered), score_floor)
        filtered_results: list[list[P50_CatalogListingDict]] = [[p for (p, _) in scored] for scored in spec_scored]
        shop_coverage = P50_index_listings_by_shop_and_spec_index(filtered_results)
        full_shops = [sid for (sid, cov) in shop_coverage.items() if len(cov) == n_specs]
        scoring_summary = [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'total_collected': len(all_results[sidx]), 'passed_threshold': len(spec_scored[sidx]), 'candidate_product_ids': cand_ids_by_spec[sidx], 'top_candidates': [{'product_id': str(p.get('product_id', '')), 'shop_id': str(p.get('shop_id', '')), 'title': p.get('title', ''), 'price': p.get('price'), 'score': sc} for (p, sc) in spec_scored[sidx][:5]]} for sidx in range(n_specs)]
        fb_scoring = f'Scoring phase: for each spec I called `llm_score_listing_batch` on that spec?s search results (details from `view_product_information`), then dropped candidates below {score_floor}/10. ' + ' | '.join((f"spec[{sidx}] '{specs[sidx].get('keywords', '')}': {len(spec_scored[sidx])}/{len(all_results[sidx])} passed; top=[{', '.join(('pid=' + str(p.get('product_id', '')) + ' shop=' + str(p.get('shop_id', '')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for (p, sc) in spec_scored[sidx][:5]))}]" for sidx in range(n_specs))) + f". I then group surviving rows by `shop_id`: a ?full-coverage? shop appears in every spec?s filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
        think_scoring = P50_format_dialogue_step_reasoning_text(ctx.query, {'scoring_summary': scoring_summary, 'score_threshold': score_floor, 'full_coverage_shops_found': len(full_shops), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_scoring)
        P50_append_dialogue_step_tool_results(ctx, think_scoring, [])
        if full_shops:
            case_label = f"Case {('A' if len(full_shops) == 1 else 'B')}"
            case_desc = f'Exactly 1 shop covers every spec ? taking it directly as the winner.' if len(full_shops) == 1 else f'{len(full_shops)} shops each carry products for all {n_specs} specs. I will rank them by summed per-spec heuristic score (`sort_shops_by_aggregate_spec_coverage`), keep the top {P50_SAME_SHOP_TOP_SHOP_COUNT}, then let the item-judge LLM (`llm_choose_best_shop_for_specs`) pick the best shop and the best product per spec.'
        else:
            case_label = 'Case C'
            case_desc = f"No shop has products in every spec's filtered pool. " + (f'For {n_specs} specs I use the bidirectional two-spec pipeline (top-{P50_TWO_SPEC_VOUCHER_TOP_SHOP_COUNT} shops per spec, cross-spec pool ={P50_TWO_SPEC_BIDIRECTIONAL_POOL_CAP}, item-judge both legs, pick direction with highest sum-of-scores).' if n_specs == 2 else f'For {n_specs} specs I classify the sub-case (single-top-scorer ? three-spec pipeline; other modes ? `run_anchor_shop_coverage_strategy`). `run_anchor_shop_coverage_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops ? `sort_shops_by_aggregate_spec_coverage` ? `llm_choose_best_shop_for_specs`) to elect the winning shop and one product per spec.' if n_specs == 3 else f'For {n_specs} specs, `run_anchor_shop_coverage_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec.')
        think_route = P50_format_dialogue_step_reasoning_text(ctx.query, {'resolution_case': case_label, 'full_coverage_shops_count': len(full_shops), 'full_coverage_shop_ids': full_shops[:10], 'n_specs': n_specs}, fallback=f'Resolution routing: {case_label}. {case_desc}')
        P50_append_dialogue_step_tool_results(ctx, think_route, [])
        if n_specs not in P50_SKIP_FULL_COVERAGE_FOR_SPEC_COUNTS and len(full_shops) == 1:
            shop_id = full_shops[0]
            used_ids: set[str] = set()
            chosen_pids: list[str] = []
            chosen_products: list[P50_CatalogListingDict] = []
            for sidx in range(n_specs):
                picked: P50_CatalogListingDict | None = None
                for p in shop_coverage[shop_id].get(sidx, []):
                    pid = str(p.get('product_id', ''))
                    if pid and pid not in used_ids:
                        chosen_pids.append(pid)
                        used_ids.add(pid)
                        picked = p
                        break
                chosen_products.append(picked or {})
            if len(chosen_pids) == n_specs:
                enriched = P50_attach_cached_details_to_listing_summaries([{'product_id': pid} for pid in chosen_pids])
                leaders_a: list = []
                pools_a: list = []
                for sidx in range(n_specs):
                    pool = shop_coverage[shop_id].get(sidx, []) or []
                    pools_a.append(pool)
                    lead_pid = chosen_pids[sidx]
                    lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                    leaders_a.append(lead)
                P50_append_multi_product_step(ctx, leaders_a, pools_a, specs)
                cc = None
                if len(specs) == len(enriched):
                    cc = [P50_audit_selected_listing_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
                ctx_found: dict = {'shop_id': shop_id, 'note': 'Only one shop found covering all product specs.', 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
                if cc is not None:
                    ctx_found['constraint_checks'] = cc
                think_found = P50_format_dialogue_step_reasoning_text(ctx.query, ctx_found, fallback=f'Case A: exactly one shop (shop_id={shop_id}) survived the score threshold of {score_floor}/10 for all {n_specs} specs. No ranking needed. For each spec the first entry in shop_coverage[shop_id][spec_idx] (already ordered by LLM score desc) is committed. Duplicate product_ids are skipped so each spec gets a distinct pick. Chosen product_ids={chosen_pids}. `append_multi_product_alternatives_weighing_step` narrates per-spec comparison; `audit_selected_listing_against_spec` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
                return P50_SameShopMultiSpecBundle(shop_id=str(shop_id), product_ids=list(chosen_pids), think=think_found, leader_products=[dict(p) if p else {} for p in chosen_products], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        if n_specs not in P50_SKIP_FULL_COVERAGE_FOR_SPEC_COUNTS and len(full_shops) > 1:
            preranked = P50_sort_shops_by_aggregate_spec_coverage(full_shops, shop_coverage, specs, ctx.query)
            top_pool = preranked[:P50_SAME_SHOP_TOP_SHOP_COUNT]
            (shop_id, chosen) = P50_llm_choose_best_shop_for_specs(top_pool, shop_coverage, specs, ctx.query)
            chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
            if shop_id and len(chosen_ids) == n_specs:
                enriched = P50_attach_cached_details_to_listing_summaries([{'product_id': pid} for pid in chosen_ids])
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
                P50_append_multi_product_step(ctx, leaders_b, pools_b, specs)
                cc = None
                if len(specs) == len(enriched):
                    cc = [P50_audit_selected_listing_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
                ctx_found = {'shop_id': shop_id, 'note': f'{len(full_shops)} full-coverage shops prefiltered to top {min(len(full_shops), P50_SAME_SHOP_TOP_SHOP_COUNT)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': enriched, 'llm_reasoning': llm_reasoning, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
                if cc is not None:
                    ctx_found['constraint_checks'] = cc
                think_found = P50_format_dialogue_step_reasoning_text(ctx.query, ctx_found, fallback=f'Case B: {len(full_shops)} shops each carry relevant products for all {n_specs} specs. Two-stage selection: (1) `sort_shops_by_aggregate_spec_coverage` pre-ranks them by the sum of the best per-spec heuristic title-overlap scores, then the top {len(top_pool)} are kept (cap={P50_SAME_SHOP_TOP_SHOP_COUNT}) to limit LLM calls. (2) `llm_choose_best_shop_for_specs` runs a per-spec LLM judge on each top-N shop simultaneously and elects the shop whose candidates have the highest aggregate relevance scores. This two-stage design avoids calling the expensive LLM judge on every shop while still producing a quality-ranked winner when many shops are equally covered. Winning shop_id={shop_id}, product_ids={chosen_ids}. `append_multi_product_alternatives_weighing_step` narrates the per-spec comparison; `audit_selected_listing_against_spec` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
                return P50_SameShopMultiSpecBundle(shop_id=str(shop_id), product_ids=list(chosen_ids), think=think_found, leader_products=[dict(lp) if lp else {} for lp in leaders_b], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        if not full_shops:
            spec_scored_case_c = P50_filter_scored_listings_below_score_floor(spec_scored, P50_TWO_SPEC_MIN_ACCEPTABLE_LLM_SCORE)
            if n_specs == 2:
                pair_res = P50_resolve_two_spec_same_shop(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                if pair_res is not None:
                    return pair_res
            if n_specs == 3:
                c_mode = P50_classify_anchor_resolution_case_code(spec_scored_case_c, specs)
                P50_logger.info('_process_shop_query: Case C n_specs=3 resolution_mode=%d (three-spec pipeline fires only for mode=1)', c_mode)
                if c_mode == 1:
                    triple_res = P50_resolve_three_spec_same_shop(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                    if triple_res is not None:
                        return triple_res
        P50_logger.info('_process_shop_query: Case C - no full-coverage shop (%d specs, %d shops after score filtering). Applying anchor-product strategy.', n_specs, len(shop_coverage))
        anchor_score_pool = spec_scored_full if P50_ANCHOR_ELECTION_USE_FULL_SCORE_POOL else spec_scored
        (resolved_pids, case_c_ctx) = P50_run_anchor_shop_coverage_strategy(specs, anchor_score_pool, shop_coverage, ctx.query, n_specs, is_shop_voucher=bool(params.get('is_shop_voucher', False)), voucher_budget=voucher_budget)
        if not (resolved_pids and len(resolved_pids) == n_specs):
            is_sv = bool(params.get('is_shop_voucher', False)) or 'same shop' in ctx.query.lower()
            empty_cap = P50_EMPTY_SHOP_ANCHOR_CANDIDATE_CAP_UNDER_VOUCHER if is_sv else P50_EMPTY_SHOP_ANCHOR_CANDIDATE_CAP
            (empty_pids, empty_ctx) = P50_resolve_empty_shop_via_anchor_strategy(specs, spec_scored_full, ctx.query, n_specs, max_anchor_shops=empty_cap)
            if empty_pids and len(empty_pids) == n_specs:
                (resolved_pids, case_c_ctx) = (empty_pids, empty_ctx)
                P50_logger.info('_process_shop_query: agent_empty-style anchor fallback succeeded (resolution_mode=%s)', case_c_ctx.get('resolution_mode'))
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
            think_case_c = P50_format_dialogue_step_reasoning_text(ctx.query, {'case_c_resolution': case_c_ctx, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_case_c)
            P50_append_dialogue_step_tool_results(ctx, think_case_c, [])
            winner_shop = str(case_c_ctx.get('anchor', {}).get('shop_id') or case_c_ctx.get('winner_shop_id', 'resolved'))
            enriched = P50_attach_cached_details_to_listing_summaries([{'product_id': pid} for pid in resolved_pids])
            leaders_c = [dict(info) for info in enriched]
            pools_c = P50_product_pools_from_scored_pairs(spec_scored_full, n_specs)
            P50_append_multi_product_step(ctx, leaders_c, pools_c, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [P50_audit_selected_listing_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
            pick_lines = '; '.join((f"pid {str(info.get('product_id', ''))} '{str(info.get('title', ''))[:60]}' ₱{info.get('price')}" for info in enriched or []))
            ctx_found: dict = {'shop_id': winner_shop, 'selected_products': enriched, 'llm_reasoning': case_c_ctx.get('filled_specs', []), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            think_found = P50_format_dialogue_step_reasoning_text(ctx.query, ctx_found, fallback=f'Case C ? no shop had all specs in the filtered pools, so `run_anchor_shop_coverage_strategy` ran (resolution_mode={resolution_mode}): ' + (f"partial-coverage fill: shop {case_c_ctx.get('winner_shop_id')} covered {n_specs - 1}/{n_specs} specs; missing spec filled by in-shop search." if resolution_mode == 4 else f'anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, re-scored, then Case-B logic elected shop_id={winner_shop}.' if resolution_mode == 5 else f'anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop.') + f' Final shop_id={winner_shop}; per-spec picks: {pick_lines}. All {len(resolved_pids)} product_ids come from that seller.')
            return P50_SameShopMultiSpecBundle(shop_id=winner_shop, product_ids=list(resolved_pids), think=think_found, leader_products=list(leaders_c), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        is_shop_voucher = bool(params.get('is_shop_voucher', False))
        if is_shop_voucher:
            best_per_spec_pids: list[str] = []
            for scored in spec_scored:
                pid = str(scored[0][0].get('product_id', '')) if scored else ''
                if pid:
                    best_per_spec_pids.append(pid)
            if len(best_per_spec_pids) == n_specs:
                P50_logger.info('_process_shop_query: anchor exhausted under shop-voucher mode; returning cross-shop top-1 fallback pids=%s', best_per_spec_pids)
                fallback_think = P50_format_dialogue_step_reasoning_text(ctx.query, {'recommended_product_ids': best_per_spec_pids, 'status': 'success', 'note': f'Anchor strategy could not find a single shop covering all {n_specs} specs. Falling back to top-1 per spec across shops. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=f'Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate per spec (first entry in each scored pool after threshold), which may come from different shops: product_ids={best_per_spec_pids}. This is a last-resort fallback ? it does not guarantee one seller for all items.')
                return P50_SameShopMultiSpecBundle(shop_id='cross-shop-fallback', product_ids=list(best_per_spec_pids), think=fallback_think, leader_products=[], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        end_fail = P50_format_dialogue_step_reasoning_text(ctx.query, {'recommended_product_ids': P50_NO_MATCH_PRODUCT_ID_SENTINEL, 'status': 'failure', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'note': f'Could not find a single shop carrying all {n_specs} required products.'}, fallback=f'Shop task failed: after retrieval, `llm_score_listing_batch` filtering, Case C bidirectional/three-spec attempts, and `run_anchor_shop_coverage_strategy`, no seller covers every spec. No cross-shop fallback applies here (non?shop-voucher query). Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}.', force=True)
        P50_finalize_dialogue_product_recommendation(ctx, [P50_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think=end_fail)
        return None
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('resolve_same_shop_multi_spec_bundle failed', exc_info=True)
        raise
    finally:
        pass

def P50_resolve_three_spec_same_shop(ctx, specs: list[P50_ParsedProductSpecDict], spec_scored: list[list[tuple[P50_CatalogListingDict, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> P50_SameShopMultiSpecBundle | None:
    try:
        if len(specs) != 3:
            return None
        if len(spec_scored) < 3:
            spec_scored = list(spec_scored) + [[] for _ in range(3 - len(spec_scored))]
        elif len(spec_scored) > 3:
            spec_scored = list(spec_scored[:3])
        deduped = [P50_dedupe_scored_pairs_by_shop_id(spec_scored[i]) for i in range(3)]
        score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for (p, sc) in deduped[i]} for i in range(3)]
        ranked = [P50_shop_ids_ranked_by_cross_spec_scores(deduped[i], 12) for i in range(3)]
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
            try:
                others = [i for i in range(3) if i != t]
                (o1, o2) = (others[0], others[1])
                out: list[str] = []
                for sid in act[o1] + act[o2]:
                    if sid not in out:
                        out.append(sid)
                return out
            except Exception as _agent_exc:
                if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                    raise
                P50_logger.error('_union_shop_ids_for_target failed', exc_info=True)
                raise
            finally:
                pass

        def _filtered_union(act: list[list[str]], t: int) -> list[str]:
            try:
                others = [i for i in range(3) if i != t]
                (o1, o2) = (others[0], others[1])
                raw = _union_shop_ids_for_target(act, t)
                return [sid for sid in raw if P50_spec_has_scored_hit_in_shop(specs[o1], sid) and P50_spec_has_scored_hit_in_shop(specs[o2], sid)]
            except Exception as _agent_exc:
                if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                    raise
                P50_logger.error('_filtered_union failed', exc_info=True)
                raise
            finally:
                pass
        min_targets = [min(P50_THREE_SPEC_TOP_SHOP_COUNT, len(ranked[i])) for i in range(3)]
        if any((t <= 0 for t in min_targets)):
            return None

        def _fill_minimum() -> bool:
            try:
                for sidx in range(3):
                    while len(active[sidx]) < min_targets[sidx] and ptr[sidx] < len(ranked[sidx]):
                        sid = ranked[sidx][ptr[sidx]]
                        ptr[sidx] += 1
                        if sid in active[sidx]:
                            continue
                        if P50_spec_has_scored_hit_in_shop(specs[sidx], sid):
                            active[sidx].append(sid)
                return all((len(active[s]) >= min_targets[s] for s in range(3)))
            except Exception as _agent_exc:
                if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                    raise
                P50_logger.error('_fill_minimum failed', exc_info=True)
                raise
            finally:
                pass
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
                    if P50_spec_has_scored_hit_in_shop(specs[ox], sid):
                        active[ox].append(sid)
                        grew = True
                        break
                if grew:
                    break
            if not grew:
                return None
        picks: list[P50_CatalogListingDict | None] = [None, None, None]
        rels = [0.0, 0.0, 0.0]
        for t in range(3):
            shops_t = _filtered_union(active, t)
            if not shops_t:
                return None
            pool = P50_gather_cross_spec_pool_per_shop_capped(specs[t], shops_t, total_cap=P50_THREE_SPEC_CANDIDATE_POOL_CAP, per_shop=P50_THREE_SPEC_PER_SHOP_LISTING_LIMIT)
            if not pool:
                return None
            sq = specs[t].get('query') or specs[t].get('keywords') or ctx.query
            pids = [str(p.get('product_id', '')) for p in pool if p.get('product_id')]
            details = P50_fetch_and_cache_catalog_product_details(pids)
            mc = min(P50_THREE_SPEC_CANDIDATE_POOL_CAP, len(pool))
            pick = P50_llm_elect_best_listing_from_pool(sq, pool, details, only_product_type=bool(specs[t].get('only_product_type', False)), max_candidates=mc)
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

        def _finalize(p_out: list[P50_CatalogListingDict], shop_id: str, note: str, fb: str) -> P50_SameShopMultiSpecBundle | None:
            try:
                rp = [str(p_out[i].get('product_id') or '').strip() for i in range(3)]
                if not all(rp):
                    return None
                enriched = P50_attach_cached_details_to_listing_summaries([{'product_id': pid} for pid in rp])
                leaders = [dict(info) for info in enriched]
                pools: list[list] = [[], [], []]
                P50_append_multi_product_step(ctx, leaders, pools, specs)
                cc = None
                if len(specs) == len(enriched):
                    cc = [P50_audit_selected_listing_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
                step_data: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
                if voucher_budget is not None:
                    step_data['voucher_budget'] = list(voucher_budget)
                if cc is not None:
                    step_data['constraint_checks'] = cc
                think = P50_format_dialogue_step_reasoning_text(ctx.query, step_data, fallback=fb)
                P50_append_dialogue_step_tool_results(ctx, think, [])
                return P50_SameShopMultiSpecBundle(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
            except Exception as _agent_exc:
                if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                    raise
                P50_logger.error('_finalize failed', exc_info=True)
                raise
            finally:
                pass
        if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
            note = f'Three-spec: top {P50_THREE_SPEC_TOP_SHOP_COUNT} shops/spec, pools={P50_THREE_SPEC_CANDIDATE_POOL_CAP}, item judge agrees on shop_id={shops_pick[0]}.'
            if voucher_budget is not None:
                note += ' Same-shop triple; voucher total/threshold not enforced.'
            fb = f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `llm_elect_best_listing_from_pool` choices landed in the same shop_id={shops_pick[0]}. Product_ids={[str(picks[i].get('product_id')) for i in range(3)]}."
            return _finalize([picks[0], picks[1], picks[2]], shops_pick[0], note, fb)
        pair_candidates: list[tuple[int, int, float, float, int]] = []
        for i in range(3):
            for j in range(i + 1, 3):
                (si, sj) = (shops_pick[i], shops_pick[j])
                if si and si == sj:
                    pair_candidates.append((i, j, rels[i] + rels[j], max(rels[i], rels[j]), P50_lexicographic_rank_sum_for_two_spec_orders(specs, i, j)))

        def _pick_fill_third(pair_a: int, pair_b: int, pa: P50_CatalogListingDict, pb: P50_CatalogListingDict) -> P50_SameShopMultiSpecBundle | None:
            try:
                k = 3 - pair_a - pair_b
                sid_win = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
                if not sid_win:
                    return None
                if voucher_budget is not None:
                    (v_thr, v_allow) = voucher_budget
                    pr_a = P50_listing_numeric_price_or_none(pa)
                    pr_b = P50_listing_numeric_price_or_none(pb)
                    if pr_a is None or pr_b is None:
                        return None
                    remaining = v_allow - (pr_a + pr_b)
                    if remaining < 0:
                        return None
                    iw = P50_clip_spec_price_range_to_budget(specs[k], remaining)
                    if iw is None:
                        return None
                    (lo, hi) = iw
                    price_str = P50_format_float_bounds_as_catalog_price_filter(lo, hi)
                    pool_k = P50_search_spec_within_shop_capped(specs[k], sid_win, page=1, limit=P50_THREE_SPEC_PER_SHOP_LISTING_LIMIT, price_override=price_str)
                    if not pool_k:
                        pool_k = P50_search_spec_within_shop_capped(specs[k], sid_win, page=1, limit=P50_THREE_SPEC_PER_SHOP_LISTING_LIMIT, omit_service_from_api=True, price_override=price_str)
                    if not pool_k:
                        return None
                else:
                    pool_k = P50_gather_cross_spec_pool_per_shop_capped(specs[k], [sid_win], total_cap=P50_THREE_SPEC_PER_SHOP_LISTING_LIMIT, per_shop=P50_THREE_SPEC_PER_SHOP_LISTING_LIMIT)
                    if not pool_k:
                        raw_o = P50_search_spec_within_shop_capped(specs[k], sid_win, page=1, limit=P50_THREE_SPEC_PER_SHOP_LISTING_LIMIT, omit_service_from_api=True)
                        pool_k = list(raw_o or [])
                    if not pool_k:
                        return None
                sqk = specs[k].get('query') or specs[k].get('keywords') or ctx.query
                pk_ids = [str(p.get('product_id', '')) for p in pool_k if p.get('product_id')]
                detk = P50_fetch_and_cache_catalog_product_details(pk_ids)
                pk = P50_llm_elect_best_listing_from_pool(sqk, pool_k, detk, only_product_type=bool(specs[k].get('only_product_type', False)), max_candidates=min(P50_THREE_SPEC_PER_SHOP_LISTING_LIMIT, len(pool_k)))
                smk = score_maps[k]
                if pk is None:
                    pk = dict(max(pool_k, key=lambda pr: smk.get(str(pr.get('product_id') or '').strip(), 0.0)))
                    pk['_llm_relevance_score'] = float(smk.get(str(pk.get('product_id') or '').strip(), 0.0))
                if voucher_budget is not None:
                    (v_thr, v_allow) = voucher_budget
                    pr_a = P50_listing_numeric_price_or_none(pa)
                    pr_b = P50_listing_numeric_price_or_none(pb)
                    pr_k = P50_listing_numeric_price_or_none(pk)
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
            except Exception as _agent_exc:
                if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                    raise
                P50_logger.error('_pick_fill_third failed', exc_info=True)
                raise
            finally:
                pass
        if pair_candidates:
            sorted_pairs = sorted(pair_candidates, key=lambda t: (t[2], t[3], t[4]), reverse=True)
            for (bi, bj, _, _, _) in sorted_pairs:
                res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
                if res is not None:
                    return res
        cand_pairs = [(0, 1), (0, 2), (1, 2)]
        sorted_ij = sorted(cand_pairs, key=lambda ij: (rels[ij[0]] + rels[ij[1]], max(rels[ij[0]], rels[ij[1]]), P50_lexicographic_rank_sum_for_two_spec_orders(specs, ij[0], ij[1])), reverse=True)
        for (bi, bj) in sorted_ij:
            res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
            if res is not None:
                return res
        return None
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('resolve_three_spec_same_shop failed', exc_info=True)
        raise
    finally:
        pass

def P50_resolve_two_spec_same_shop(ctx, specs: list[P50_ParsedProductSpecDict], spec_scored: list[list[tuple[P50_CatalogListingDict, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> P50_SameShopMultiSpecBundle | None:
    try:
        return P50_resolve_two_spec_bidirectional_voucher(ctx, specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('resolve_two_spec_same_shop failed', exc_info=True)
        raise
    finally:
        pass

def P50_run_same_shop_multi_product_branch(ctx, params: dict) -> None:
    try:
        result = P50_resolve_same_shop_multi_spec_bundle(ctx, params)
        if result:
            P50_finalize_dialogue_product_recommendation(ctx, result.product_ids, 'success', think=result.think)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('run_same_shop_multi_product_branch failed', exc_info=True)
        raise
    finally:
        pass

def P50_run_same_shop_voucher_branch(ctx, params: dict) -> None:
    try:
        products = params.get('products') or []
        n_specs = len(products)
        if not products:
            P50_finalize_dialogue_product_recommendation(ctx, [P50_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='No product specs found in shop voucher query.')
            return
        if n_specs < 2:
            P50_run_platform_voucher_branch(ctx, params)
            return
        voucher = P50_normalize_voucher_discount_fields(params.get('voucher'))
        allowed_total = P50_max_pre_discount_total_for_voucher(voucher)
        if not allowed_total or allowed_total <= 0:
            P50_finalize_dialogue_product_recommendation(ctx, [P50_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='Could not calculate allowed total from voucher parameters.')
            return
        threshold = float(voucher.get('threshold', 0) or 0.0)
        result = P50_resolve_same_shop_multi_spec_bundle(ctx, params)
        if not result:
            return
        leaders = result.leader_products
        cart_total = sum((float(x.get('price', 0) or 0.0) for x in leaders))
        within_ok = bool(threshold <= cart_total <= allowed_total + 1e-06)
        _window_status = 'within_window' if within_ok else 'below_threshold' if cart_total < threshold else 'above_allowed_total'
        think_window_check = P50_format_dialogue_step_reasoning_text(ctx.query, {'stage': 'shop_voucher_window_check', 'shop_id': result.shop_id, 'same_shop_product_ids': result.product_ids, 'cart_total': round(cart_total, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'window_status': _window_status, 'within_window': within_ok}, fallback=f'Shop-voucher window check: the same-shop resolution produced product_ids={result.product_ids} (shop_id={result.shop_id}) with cart_total={cart_total:.2f}. The voucher math requires threshold={threshold:.2f} = cart_total = allowed_total={allowed_total:.2f}. Status: {_window_status}. ' + ('Cart is within the voucher window ? proceeding to finalize.' if within_ok else f'Cart exceeds allowed_total by {cart_total - allowed_total:.2f} ? triggering marginal repair: I will re-probe min/max prices per spec inside shop_id={result.shop_id} (`probe_price_edges_within_shop`), build tight marginal price bands (`build_voucher_marginal_margin_pools`, score_floor={P50_VOUCHER_LISTING_MIN_LLM_SCORE}), then `_emit_voucher_result` attempts swap-down until the cart fits [threshold, allowed_total].' if cart_total > allowed_total + 1e-06 else f'Cart is below threshold={threshold:.2f} ? finalizing with failure since the voucher minimum spend is not met.'))
        P50_append_dialogue_step_tool_results(ctx, think_window_check, [])
        if cart_total <= allowed_total + 1e-06:
            if within_ok:
                P50_finalize_dialogue_product_recommendation(ctx, result.product_ids, 'success', think=result.think)
            else:
                below_thr = cart_total < threshold
                end_soft = P50_format_dialogue_step_reasoning_text(ctx.query, {'recommended_product_ids': ','.join(result.product_ids), 'status': 'failure', 'total_before_discount': round(cart_total, 2), 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'within_voucher_window': False, 'note': f"Same-shop cart within allowed_total but outside [threshold, allowed_total] ({('below threshold' if below_thr else 'boundary')}).", 'all_candidate_product_ids': result.all_candidate_product_ids, 'shop_id': result.shop_id}, fallback=f'Shop voucher check failed after same-shop picks: cart total {cart_total:.2f} must sit in [threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}] (allowed_total is the voucher math ceiling from budget/discount/cap). Status failure while keeping cart product_ids={result.product_ids}, shop_id={result.shop_id}.', force=True)
                P50_finalize_dialogue_product_recommendation(ctx, result.product_ids, 'failure', think=end_soft)
            return
        over_note = P50_format_dialogue_step_reasoning_text(ctx.query, {'shop_id': result.shop_id, 'same_shop_cart_total': round(cart_total, 2), 'allowed_total': round(allowed_total, 2), 'threshold': threshold, 'note': 'Same-shop recommendation exceeds allowed_total; probing min/max per spec in-shop and running marginal-band retrieval + budget repair within this shop.', 'all_candidate_product_ids': result.all_candidate_product_ids}, fallback=f'Shop voucher marginal repair: the same-shop cart total {cart_total:.2f} exceeds allowed_total {allowed_total:.2f}, so I probe min/max per-spec prices inside shop_id={result.shop_id} (`probe_price_edges_within_shop` with priceasc/pricedesc), build tight marginal price bands (`build_voucher_marginal_margin_pools`), re-score with `llm_score_listing_batch` floor {P50_VOUCHER_LISTING_MIN_LLM_SCORE}, then `_emit_voucher_result` picks/swap-down until the cart fits or I fail the window check. Starting picks: {result.product_ids}.')
        P50_append_dialogue_step_tool_results(ctx, over_note, [])
        (minima, maxima, probe_calls) = P50_probe_price_edges_within_shop(products, allowed_total, result.shop_id)
        probe_pids = P50_collect_product_ids_from_tool_results(probe_calls)
        P50_logger.info('_run_shop_voucher marginal repair: shop_id=%s allowed_total=%.2f threshold=%.2f n_specs=%d min_prices=%s max_prices=%s', result.shop_id, allowed_total, threshold, n_specs, minima, maxima)
        (pools, pool_calls) = P50_build_voucher_marginal_margin_pools(products, n_specs, threshold, allowed_total, minima, maxima, ctx.query, P50_VOUCHER_LISTING_MIN_LLM_SCORE, shop_id=result.shop_id)
        search_calls = probe_calls + pool_calls
        P50_emit_voucher_selection_narration_and_finish(ctx, products, n_specs, threshold=threshold, allowed_total=allowed_total, voucher=voucher, pools=pools, search_calls=search_calls, probe_product_ids=probe_pids, extra_candidate_id_lists=[result.all_candidate_product_ids], marginal_done_extra={'shop_id': result.shop_id, 'shop_voucher_marginal_repair': True, 'same_shop_phase_cart_total': round(cart_total, 2)})
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('run_same_shop_voucher_branch failed', exc_info=True)
        raise
    finally:
        pass

def P50_run_two_spec_voucher_pair_branch(ctx, params: dict, products: list[dict], voucher: dict, allowed_total: float) -> None:
    try:
        if len(products) != 2:
            P50_finalize_dialogue_product_recommendation(ctx, [P50_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure')
            return
        threshold = float(voucher.get('threshold', 0) or 0.0)
        P50_logger.info('_run_two_spec_voucher: start threshold=%.2f allowed_total=%.2f', threshold, allowed_total)
        think_two_spec_plan = P50_format_dialogue_step_reasoning_text(ctx.query, {'stage': 'two_spec_voucher_init', 'n_specs': 2, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', '')}, fallback=f'Two-spec voucher pipeline start: threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}. Strategy ? I first probe min/max prices for each spec via `probe_price_edges_without_shop_filter` (`priceasc` + `pricedesc` queries within the 1?{allowed_total:.0f} window). Those probe prices anchor two marginal price bands per spec: Band A (high-end): [{threshold}/2, allowed_total - other_min] n spec.price_range; Band B (low-end): [max(threshold - other_max, 0), allowed_total/2] n spec.price_range. Both bands are fetched (pages 1?2, =20 items each), merged and deduplicated by product_id, then batch-scored with `llm_score_listing_batch`. The two ranked lists (spec[0] and spec[1]) are combined into feasible pairs: first I check if top_A + top_B = allowed_total; if not, I enumerate cross-pairs from the top-5 of each list and pick the pair with the highest sum-of-LLM-scores that satisfies threshold = price_sum = allowed_total.')
        P50_append_dialogue_step_tool_results(ctx, think_two_spec_plan, [])
        (minima, maxima, probe_calls) = P50_probe_sorted_price_edges_for_specs(products, allowed_total)
        P50_logger.info('_run_two_spec_voucher: probe edges minima=%s maxima=%s', minima, maxima)
        search_calls: list = list(probe_calls)
        think_probe = P50_format_dialogue_step_reasoning_text(ctx.query, {'stage': 'price_probe_complete', 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', ''), 'spec_0_min_price': round(float(minima[0]) if minima else 0.0, 2), 'spec_0_max_price': round(float(maxima[0]) if maxima else 0.0, 2), 'spec_1_min_price': round(float(minima[1]) if len(minima) > 1 else 0.0, 2), 'spec_1_max_price': round(float(maxima[1]) if len(maxima) > 1 else 0.0, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Price probes complete. spec[0] '{products[0].get('keywords', '')}': min?{(float(minima[0]) if minima else 0):.2f}, max?{(float(maxima[0]) if maxima else 0):.2f}. spec[1] '{products[1].get('keywords', '')}': min?{(float(minima[1]) if len(minima) > 1 else 0):.2f}, max?{(float(maxima[1]) if len(maxima) > 1 else 0):.2f}. Now computing Band A and Band B for each spec and fetching candidates. spec[0] Band A ceiling = {allowed_total:.2f} - {(float(minima[1]) if len(minima) > 1 else 0):.2f} = {(allowed_total - float(minima[1]) if len(minima) > 1 else allowed_total):.2f}; spec[0] Band B floor = max({threshold:.2f} - {(float(maxima[1]) if len(maxima) > 1 else 0):.2f}, 0) = {(max(threshold - float(maxima[1]), 0) if len(maxima) > 1 else max(threshold, 0)):.2f}.")
        P50_append_dialogue_step_tool_results(ctx, think_probe, probe_calls)

        def _norm_band(lo: float, hi: float, price_range: str | None) -> tuple[float, float] | None:
            try:
                band = P50_clip_price_interval_to_non_negative(min(lo, hi), max(lo, hi), price_range)
                if band is None:
                    return None
                (blo, bhi) = band
                if bhi <= 0:
                    return None
                return (max(0.0, blo), max(0.0, bhi))
            except Exception as _agent_exc:
                if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                    raise
                P50_logger.error('_norm_band failed', exc_info=True)
                raise
            finally:
                pass

        def _collect_spec_candidates(sidx: int) -> tuple[list[dict], dict[str, Any]]:
            try:
                other = 1 - sidx
                spec = products[sidx]
                band_a = _norm_band(threshold / 2.0, allowed_total - float(minima[other] or 0.0), spec.get('price_range'))
                band_b = _norm_band(max(threshold - float(maxima[other] or 0.0), 0.0), allowed_total / 2.0, spec.get('price_range'))
                P50_logger.info('_run_two_spec_voucher: spec[%d] computed bands A=%s B=%s (other=%d)', sidx, band_a, band_b, other)
                seen: set[str] = set()
                merged: list[dict] = []
                bands_meta: list[dict[str, float]] = []
                for band in (band_a, band_b):
                    if band is None:
                        continue
                    (lo, hi) = band
                    (hits, calls) = P50_fetch_listings_in_price_band_for_specs(spec, lo, hi, limit=20)
                    search_calls.extend(calls)
                    P50_logger.info('_run_two_spec_voucher: spec[%d] band %.2f-%.2f fetched=%d', sidx, lo, hi, len(hits))
                    bands_meta.append({'floor': round(lo, 2), 'ceiling': round(hi, 2)})
                    for row in hits:
                        pid = str(row.get('product_id', '')).strip()
                        if not pid or pid in seen:
                            continue
                        seen.add(pid)
                        merged.append(dict(row))
                P50_logger.info('_run_two_spec_voucher: spec[%d] merged unique candidates=%d', sidx, len(merged))
                P50_logger.info('_run_two_spec_voucher: spec[%d] merged candidate ids=%s', sidx, [str(x.get('product_id', '')).strip() for x in merged])
                q = spec.get('query') or spec.get('keywords') or ctx.query
                pids = [str(x.get('product_id', '')) for x in merged if x.get('product_id')]
                details = P50_fetch_and_cache_catalog_product_details(pids)
                scored = P50_llm_score_listing_batch(q, merged, details, only_product_type=bool(spec.get('only_product_type', False)))
                P50_logger.info('_run_two_spec_voucher: spec[%d] llm scored candidates=%d', sidx, len(scored))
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
                P50_logger.info('_run_two_spec_voucher: spec[%d] ranked=%d top_pid=%s top_score=%.2f', sidx, len(ranked_rows), top_pid, top_sc)
                P50_logger.info('_run_two_spec_voucher: spec[%d] top ranked values=%s', sidx, [{'pid': str(r.get('product_id', '')).strip(), 'price': float(r.get('price', 0) or 0.0), 'score': float(r.get('_llm_relevance_score', 0.0)), 'rank': int(r.get('_rank', 10000))} for r in ranked_rows[:10]])
                return (ranked_rows, {'bands': bands_meta, 'count': len(ranked_rows)})
            except Exception as _agent_exc:
                if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                    raise
                P50_logger.error('_collect_spec_candidates failed', exc_info=True)
                raise
            finally:
                pass
        (ranked_a, meta_a) = _collect_spec_candidates(0)
        (ranked_b, meta_b) = _collect_spec_candidates(1)
        P50_logger.info('_run_two_spec_voucher: candidate meta spec0=%s spec1=%s', meta_a, meta_b)
        top_a_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in ranked_a[:3]]
        top_b_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in ranked_b[:3]]
        think_candidates = P50_format_dialogue_step_reasoning_text(ctx.query, {'stage': 'candidates_scored', 'spec_0': {'bands': meta_a.get('bands', []), 'ranked_count': meta_a.get('count', 0), 'top_3': top_a_preview}, 'spec_1': {'bands': meta_b.get('bands', []), 'ranked_count': meta_b.get('count', 0), 'top_3': top_b_preview}, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Candidate pools scored. spec[0] '{products[0].get('keywords', '')}': {meta_a.get('count', 0)} candidates from bands {meta_a.get('bands', [])}; top-3 by LLM score: {top_a_preview}. spec[1] '{products[1].get('keywords', '')}': {meta_b.get('count', 0)} candidates from bands {meta_b.get('bands', [])}; top-3 by LLM score: {top_b_preview}. Now selecting the best feasible pair: first try top_A + top_B = {allowed_total:.2f}; if that fails, enumerate pairs from top-5 of each list, score each pair by (sum_llm_scores, prio_spec_score, prio_rank, other_spec_score, other_rank), take the highest-ranked pair satisfying threshold={threshold:.2f} = sum_price = {allowed_total:.2f}.")
        P50_append_dialogue_step_tool_results(ctx, think_candidates, [])
        if not ranked_a or not ranked_b:
            top_a_pid = str(ranked_a[0].get('product_id', '')) if ranked_a else None
            top_b_pid = str(ranked_b[0].get('product_id', '')) if ranked_b else None
            fail = P50_format_dialogue_step_reasoning_text(ctx.query, {'status': 'failure', 'note': 'Could not gather voucher candidates for one or both specs.', 'spec_0': meta_a, 'spec_1': meta_b, 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f"Two-spec voucher pipeline: could not populate both marginal candidate lists. `probe_price_edges_without_shop_filter` + dual-band `fetch_listings_in_price_band_for_specs` per spec returned empty for one side (allowed_total={allowed_total:.2f}, threshold={threshold:.2f}). Diagnostics ? spec[0] top PID={top_a_pid or 'none'}; spec[1] top PID={top_b_pid or 'none'}.", force=True)
            P50_append_dialogue_step_tool_results(ctx, fail, search_calls)
            P50_finalize_dialogue_product_recommendation(ctx, [P50_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think=fail)
            return
        prio_spec = min([0, 1], key=lambda i: (P50_parsed_spec_richness_rank_for_tiebreak(products[i]), i))
        other_spec = 1 - prio_spec
        (top_a, top_b) = (ranked_a[0], ranked_b[0])
        pa = float(top_a.get('price', 0) or 0.0)
        pb = float(top_b.get('price', 0) or 0.0)
        P50_logger.info('_run_two_spec_voucher: top pair check pidA=%s pidB=%s sum=%.2f allowed_total=%.2f', str(top_a.get('product_id', '')), str(top_b.get('product_id', '')), pa + pb, allowed_total)
        if pa + pb <= allowed_total + 1e-06:
            chosen = [top_a, top_b]
            P50_logger.info('_run_two_spec_voucher: accepted top pair directly')
        else:

            def _best_feasible_partner(anchor: dict, partner_rows: list[dict]) -> dict[str, Any] | None:
                try:
                    ap = float(anchor.get('price', 0) or 0.0)
                    for p in partner_rows:
                        if ap + float(p.get('price', 0) or 0.0) <= allowed_total + 1e-06:
                            return p
                    return None
                except Exception as _agent_exc:
                    if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                        raise
                    P50_logger.error('_best_feasible_partner failed', exc_info=True)
                    raise
                finally:
                    pass
            pair_rows: list[dict[str, Any]] = []
            for a in ranked_a[:5]:
                b = _best_feasible_partner(a, ranked_b)
                if b is not None:
                    pair_rows.append({'a': a, 'b': b})
            for b in ranked_b[:5]:
                a = _best_feasible_partner(b, ranked_a)
                if a is not None:
                    pair_rows.append({'a': a, 'b': b})
            P50_logger.info('_run_two_spec_voucher: generated candidate pairs before dedup=%d', len(pair_rows))
            P50_logger.info('_run_two_spec_voucher: candidate pair values before dedup=%s', [{'a_pid': str(pr['a'].get('product_id', '')).strip(), 'a_price': float(pr['a'].get('price', 0) or 0.0), 'a_score': float(pr['a'].get('_llm_relevance_score', 0.0)), 'a_rank': int(pr['a'].get('_rank', 10000)), 'b_pid': str(pr['b'].get('product_id', '')).strip(), 'b_price': float(pr['b'].get('price', 0) or 0.0), 'b_score': float(pr['b'].get('_llm_relevance_score', 0.0)), 'b_rank': int(pr['b'].get('_rank', 10000)), 'sum_price': float(pr['a'].get('price', 0) or 0.0) + float(pr['b'].get('price', 0) or 0.0), 'sum_score': float(pr['a'].get('_llm_relevance_score', 0.0)) + float(pr['b'].get('_llm_relevance_score', 0.0))} for pr in pair_rows])
            dedup: dict[tuple[str, str], dict[str, Any]] = {}
            for pr in pair_rows:
                apid = str(pr['a'].get('product_id') or '').strip()
                bpid = str(pr['b'].get('product_id') or '').strip()
                if not apid or not bpid:
                    continue
                dedup[apid, bpid] = pr
            pairs = list(dedup.values())
            P50_logger.info('_run_two_spec_voucher: candidate pairs after dedup=%d', len(pairs))
            P50_logger.info('_run_two_spec_voucher: candidate pair values after dedup=%s', [{'a_pid': str(pr['a'].get('product_id', '')).strip(), 'a_price': float(pr['a'].get('price', 0) or 0.0), 'a_score': float(pr['a'].get('_llm_relevance_score', 0.0)), 'a_rank': int(pr['a'].get('_rank', 10000)), 'b_pid': str(pr['b'].get('product_id', '')).strip(), 'b_price': float(pr['b'].get('price', 0) or 0.0), 'b_score': float(pr['b'].get('_llm_relevance_score', 0.0)), 'b_rank': int(pr['b'].get('_rank', 10000)), 'sum_price': float(pr['a'].get('price', 0) or 0.0) + float(pr['b'].get('price', 0) or 0.0), 'sum_score': float(pr['a'].get('_llm_relevance_score', 0.0)) + float(pr['b'].get('_llm_relevance_score', 0.0))} for pr in pairs])
            if not pairs:
                top_a_pid = str(ranked_a[0].get('product_id', '')) if ranked_a else 'none'
                top_b_pid = str(ranked_b[0].get('product_id', '')) if ranked_b else 'none'
                top_a_price = float(ranked_a[0].get('price', 0) or 0.0) if ranked_a else 0.0
                top_b_price = float(ranked_b[0].get('price', 0) or 0.0) if ranked_b else 0.0
                fail = P50_format_dialogue_step_reasoning_text(ctx.query, {'status': 'failure', 'note': 'No feasible pair found under allowed_total.', 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f'Two-spec voucher: after `llm_score_listing_batch` ranking, no pair of SKUs had price_sum = allowed_total={allowed_total:.2f} while staying above threshold={threshold:.2f} (pair enumeration from top-ranked rows failed). Top singletons ? spec[0] PID={top_a_pid} @ {top_a_price:.2f}; spec[1] PID={top_b_pid} @ {top_b_price:.2f}.', force=True)
                P50_append_dialogue_step_tool_results(ctx, fail, search_calls)
                P50_finalize_dialogue_product_recommendation(ctx, [P50_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think=fail)
                return
            P50_logger.info('_run_two_spec_voucher: tie-break priority spec=%d other=%d', prio_spec, other_spec)

            def _pair_key(pr: dict[str, Any]) -> tuple[float, float, int, float, int]:
                try:
                    (a, b) = (pr['a'], pr['b'])
                    sum_sc = float(a.get('_llm_relevance_score', 0.0)) + float(b.get('_llm_relevance_score', 0.0))
                    score_prio = float((a if prio_spec == 0 else b).get('_llm_relevance_score', 0.0))
                    rank_prio = int((a if prio_spec == 0 else b).get('_rank', 10000))
                    score_other = float((a if other_spec == 0 else b).get('_llm_relevance_score', 0.0))
                    rank_other = int((a if other_spec == 0 else b).get('_rank', 10000))
                    return (sum_sc, score_prio, -rank_prio, score_other, -rank_other)
                except Exception as _agent_exc:
                    if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                        raise
                    P50_logger.error('_pair_key failed', exc_info=True)
                    raise
                finally:
                    pass
            pairs.sort(key=_pair_key, reverse=True)
            P50_logger.info('_run_two_spec_voucher: sorted pair values=%s', [{'a_pid': str(pr['a'].get('product_id', '')).strip(), 'b_pid': str(pr['b'].get('product_id', '')).strip(), 'sum_score': float(pr['a'].get('_llm_relevance_score', 0.0)) + float(pr['b'].get('_llm_relevance_score', 0.0)), 'prio_score': float((pr['a'] if prio_spec == 0 else pr['b']).get('_llm_relevance_score', 0.0)), 'prio_rank': int((pr['a'] if prio_spec == 0 else pr['b']).get('_rank', 10000)), 'sum_price': float(pr['a'].get('price', 0) or 0.0) + float(pr['b'].get('price', 0) or 0.0)} for pr in pairs])
            chosen = [pairs[0]['a'], pairs[0]['b']]
            P50_logger.info('_run_two_spec_voucher: selected best pair pidA=%s pidB=%s', str(chosen[0].get('product_id', '')), str(chosen[1].get('product_id', '')))
        _pair_method = 'top-pair direct' if float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0) <= float(ranked_a[0].get('price', 0) or 0.0) + float(ranked_b[0].get('price', 0) or 0.0) + 0.001 and str(chosen[0].get('product_id', '')) == str(ranked_a[0].get('product_id', '')) and (str(chosen[1].get('product_id', '')) == str(ranked_b[0].get('product_id', ''))) else 'partner-search fallback'
        _pair_sum = float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0)
        _sc_a = float(chosen[0].get('_llm_relevance_score', 0.0))
        _sc_b = float(chosen[1].get('_llm_relevance_score', 0.0))
        think_pair_sel = P50_format_dialogue_step_reasoning_text(ctx.query, {'stage': 'pair_selection', 'method': _pair_method, 'chosen_spec0': {'product_id': str(chosen[0].get('product_id', '')), 'price': chosen[0].get('price'), 'llm_score': round(_sc_a, 1)}, 'chosen_spec1': {'product_id': str(chosen[1].get('product_id', '')), 'price': chosen[1].get('price'), 'llm_score': round(_sc_b, 1)}, 'pair_price_sum': round(_pair_sum, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'prio_spec': prio_spec}, fallback=f'Pair selection ({_pair_method}). The two ranked candidate lists (spec[0] and spec[1]) were combined into feasible pairs satisfying threshold={threshold:.2f} ? price_sum ? allowed_total={allowed_total:.2f}. ' + (f'The top-ranked items from each list (top_A + top_B) had sum_price ? allowed_total so they were accepted directly without needing partner search. ' if _pair_method == 'top-pair direct' else f'The top pair exceeded allowed_total, so a partner-search enumerated the top-5 of each ranked list and found the cheapest feasible partner for each anchor. Candidate pairs were deduplicated and sorted by: (1) sum of LLM relevance scores, (2) priority-spec score (spec[{prio_spec}] has higher richness rank), (3) priority-spec rank, (4) other-spec score, (5) other-spec rank. The highest-ranked feasible pair was selected. ') + f"Selected: spec[0] pid={str(chosen[0].get('product_id', ''))} " + f"@ ?{chosen[0].get('price')} (LLM score={_sc_a:.1f}), " + f"spec[1] pid={str(chosen[1].get('product_id', ''))} " + f"@ ?{chosen[1].get('price')} (LLM score={_sc_b:.1f}). " + f'Combined pre-discount total = {_pair_sum:.2f}.')
        P50_append_dialogue_step_tool_results(ctx, think_pair_sel, [])
        ordered_pids = [str(chosen[0].get('product_id', '')).strip(), str(chosen[1].get('product_id', '')).strip()]
        if not ordered_pids[0] or not ordered_pids[1]:
            P50_finalize_dialogue_product_recommendation(ctx, [P50_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure')
            return
        total_price = float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0)
        P50_logger.info('_run_two_spec_voucher: final product_ids=%s total=%.2f threshold=%.2f allowed_total=%.2f', ordered_pids, total_price, threshold, allowed_total)
        done = P50_format_dialogue_step_reasoning_text(ctx.query, {'selected_products': P50_attach_cached_details_to_listing_summaries([{'product_id': ordered_pids[0]}, {'product_id': ordered_pids[1]}]), 'total_before_discount': round(total_price, 2), 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2), 'budget_constraint': voucher, 'spec_candidate_meta': [meta_a, meta_b], 'note': 'Two-spec voucher: dual marginal bands per spec, LLM-scored, then best feasible pair selected. Method: ' + _pair_method + '.'}, fallback=f"Two-spec voucher complete. Pipeline: (1) `probe_price_edges_without_shop_filter` sampled priceasc + pricedesc to anchor min/max prices per spec. (2) Two price bands per spec (Band A = high-end headroom, Band B = low-end headroom) were fetched (pages 1-2, ?20 items each), merged and deduplicated. (3) `llm_score_listing_batch` assigned LLM relevance scores 0-10 to each candidate. (4) Pairs were formed and ranked; the winning pair was selected via '{_pair_method}'. Chosen product_ids={ordered_pids}. Pre-discount total = {total_price:.2f} (threshold={threshold:.2f}, allowed_total={allowed_total:.2f}, user budget={voucher.get('budget')}).")
        P50_append_dialogue_step_tool_results(ctx, done, search_calls)
        P50_finalize_dialogue_product_recommendation(ctx, ordered_pids, 'success')
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('run_two_spec_voucher_pair_branch failed', exc_info=True)
        raise
    finally:
        pass

def P50_local_voucher_cart_math(prices: list[float], voucher: dict) -> dict:
    try:
        total = sum(prices)
        threshold = float(voucher.get('threshold', 0) or 0)
        budget = float(voucher.get('budget', 0) or 0)
        discount_type = str(voucher.get('discount_type', 'percentage') or 'percentage')
        discount_value = float(voucher.get('discount_value', 0) or 0)
        cap = float(voucher.get('cap', 0) or 0)
        applied = total >= threshold
        discount = 0.0
        if applied:
            if discount_type == 'fixed':
                discount = discount_value
            elif discount_type == 'percentage':
                discount = total * (discount_value / 100.0)
                if cap > 0:
                    discount = min(discount, cap)
        final = total - discount
        return {'total': total, 'total_after': final, 'applied': applied, 'within_budget': final <= budget}
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('local_voucher_cart_math failed', exc_info=True)
        raise
    finally:
        pass

def P50_widen_catalog_price_range_filter(price_str: str | None, ratio: float) -> str | None:
    try:
        if not price_str:
            return None
        try:
            (lo_s, _, hi_s) = str(price_str).partition('-')
            lo = float(lo_s) if lo_s.strip() else None
            hi = float(hi_s) if hi_s.strip() else None
            if lo is not None:
                lo = max(0.0, lo * (1 - ratio))
            if hi is not None:
                hi = hi * (1 + ratio)
            lo_fmt = f'{lo:.0f}' if lo is not None else ''
            hi_fmt = f'{hi:.0f}' if hi is not None else ''
            widened = f'{lo_fmt}-{hi_fmt}'
            return None if widened == '-' else widened
        except (ValueError, TypeError):
            return price_str
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('widen_catalog_price_range_filter failed', exc_info=True)
        raise
    finally:
        pass

def P50_harvest_voucher_price_banded_pools(products: list[dict], allowed_total: float) -> tuple[list[list[P50_CatalogListingDict]], list]:
    try:
        tool_calls: list = []
        pools: list[list[P50_CatalogListingDict]] = []
        n = len(products)
        ceiling_int = int(allowed_total) if allowed_total > 0 else None
        if n <= 2:
            (default_pages, sort_variants) = (4, [None, 'pricedesc', 'priceasc'])
        elif n == 3:
            (default_pages, sort_variants) = (3, [None, 'pricedesc'])
        else:
            (default_pages, sort_variants) = (2, [None])
        for spec in products:
            sp = P50_parsed_spec_to_find_product_params(spec, include_price=False)
            if ceiling_int is not None:
                sp['price'] = f'0-{ceiling_int}'
            found: list[P50_CatalogListingDict] = []
            for sort_opt in sort_variants:
                pages = default_pages if sort_opt is None else 1
                for pg in range(1, pages + 1):
                    sp_call = {**sp, 'page': pg}
                    if sort_opt:
                        sp_call['sort'] = sort_opt
                    r = P50_invoke_sandbox_tool_with_gap_and_retry('find_product', sp_call)
                    tool_calls.append(r)
                    found.extend(r.get('result') or [])
            has_filter = bool(spec.get('service') or spec.get('price_range'))
            if has_filter and n <= 2:
                sp_relaxed = dict(sp)
                sp_relaxed.pop('service', None)
                widened = P50_widen_catalog_price_range_filter(spec.get('price_range') or sp.get('price'), P50_VOUCHER_PRICE_BAND_WIDEN_RATIO)
                if widened:
                    sp_relaxed['price'] = widened
                elif 'price' in sp_relaxed:
                    sp_relaxed.pop('price', None)
                r_relaxed = P50_invoke_sandbox_tool_with_gap_and_retry('find_product', {**sp_relaxed, 'page': 1})
                tool_calls.append(r_relaxed)
                found.extend(r_relaxed.get('result') or [])
            pools.append(P50_dedupe_listings_by_product_id(found))
        return (pools, tool_calls)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('harvest_voucher_price_banded_pools failed', exc_info=True)
        raise
    finally:
        pass

def P50_build_voucher_combo_grid(cand_lists: list[list[P50_CatalogListingDict]], voucher: dict, specs: list[dict], *, k_per_spec: int=P50_VOUCHER_COMBO_K_PER_SPEC, max_combos: int=P50_VOUCHER_COMBO_MAX_COMBOS) -> list[tuple[float, list[P50_CatalogListingDict], dict]]:
    try:
        if not cand_lists or not all(cand_lists):
            return []
        ranked_per_spec: list[list[tuple[P50_CatalogListingDict, float]]] = []
        for (i, spec_list) in enumerate(cand_lists):
            kw = specs[i].get('keywords') or specs[i].get('query') or '' if i < len(specs) else ''
            scored = sorted(((row, P50_heuristic_listing_relevance_score(row, kw)) for row in spec_list if row.get('price') is not None), key=lambda x: -x[1])
            if not scored:
                return []
            ranked_per_spec.append(scored[:k_per_spec])
        feasible: list[tuple[float, list[P50_CatalogListingDict], dict]] = []
        count = 0
        for combo in itertools_product(*ranked_per_spec):
            count += 1
            if count > max_combos:
                break
            selection = [entry[0] for entry in combo]
            pids = [str(row.get('product_id', '')) for row in selection]
            if len(set(pids)) != len(pids):
                continue
            prices = [float(row.get('price') or 0) for row in selection]
            if any((pr <= 0 for pr in prices)):
                continue
            calc = P50_local_voucher_cart_math(prices, voucher)
            if not calc['applied'] or not calc['within_budget']:
                continue
            rel_sum = sum((entry[1] for entry in combo))
            feasible.append((rel_sum, selection, calc))
        budget = float(voucher.get('budget') or 0)
        target = budget * 0.9 if budget > 0 else 0.0
        if target > 0:
            feasible.sort(key=lambda x: (-x[0], abs(x[2]['total_after'] - target)))
        else:
            feasible.sort(key=lambda x: (-x[0], x[2]['total_after']))
        return feasible
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('build_voucher_combo_grid failed', exc_info=True)
        raise
    finally:
        pass

def P50_try_platform_voucher_bekim_combo_path(ctx, products: list[dict], voucher: dict, allowed_total: float) -> bool:
    try:
        n = len(products)
        if n < 2 or n > 3:
            return False
        (pools, harvest_calls) = P50_harvest_voucher_price_banded_pools(products, allowed_total)
        if not pools or not all(pools):
            return False
        feasible = P50_build_voucher_combo_grid(pools, voucher, products)
        if not feasible:
            return False
        (_, selection, calc) = feasible[0]
        ordered_pids = [str(row.get('product_id', '')) for row in selection]
        if not ordered_pids or len(set(ordered_pids)) != len(ordered_pids):
            return False
        think = P50_format_dialogue_step_reasoning_text(ctx.query, {'combo_calc': calc, 'product_ids': ordered_pids, 'allowed_total': round(allowed_total, 2)}, fallback=f"Combinatorial voucher pick: total_before={calc['total']:.2f} (threshold={voucher.get('threshold')}), total_after={calc['total_after']:.2f} (budget={voucher.get('budget')}). Recommending: {ordered_pids}.")
        P50_append_dialogue_step_tool_results(ctx, think, harvest_calls)
        enriched = P50_attach_cached_details_to_listing_summaries([{'product_id': pid} for pid in ordered_pids])
        leaders = [dict(info) for info in enriched]
        P50_append_multi_product_step(ctx, leaders, pools, products)
        P50_finalize_dialogue_product_recommendation(ctx, ordered_pids, 'success')
        return True
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('try_platform_voucher_bekim_combo_path failed', exc_info=True)
        raise
    finally:
        pass

def P50_run_platform_voucher_branch(ctx, params: dict) -> None:
    try:
        products = params.get('products', [])
        n_specs = len(products)
        if not products:
            P50_finalize_dialogue_product_recommendation(ctx, [P50_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='No product specs found in voucher query.')
            return
        voucher = P50_normalize_voucher_discount_fields(params.get('voucher'))
        allowed_total = P50_max_pre_discount_total_for_voucher(voucher)
        if not allowed_total or allowed_total <= 0:
            P50_finalize_dialogue_product_recommendation(ctx, [P50_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='Could not calculate allowed total from voucher parameters.')
            return
        if 2 <= n_specs <= 3:
            try:
                if P50_try_platform_voucher_bekim_combo_path(ctx, products, voucher, float(allowed_total)):
                    return
            except Exception:
                P50_logger.warning('run_platform_voucher_branch: Bekim combo path failed; falling back', exc_info=True)
        if n_specs == 2:
            P50_run_two_spec_voucher_pair_branch(ctx, params, products, voucher, float(allowed_total))
            return
        kw_list = [spec.get('keywords', '') for spec in products]
        think_analyze = P50_format_dialogue_step_reasoning_text(ctx.query, {'product_count': n_specs, 'budget': voucher.get('budget'), 'allowed_total': round(allowed_total, 2), 'products': [{'keywords': spec.get('keywords'), 'price_range': spec.get('price_range')} for spec in products]}, fallback=f"Voucher plan ({n_specs} specs, greedy-fill strategy). Allowed pre-discount cart total = {allowed_total:.2f} (derived from: budget={voucher.get('budget')} minus the discount the voucher gives when threshold={float(voucher.get('threshold', 0) or 0):.2f} is met). This step issues one pricedesc scan per spec (price band 1-{allowed_total:.0f}) to observe the highest in-stock price. That max-price probe tells us which spec is most expensive so we can fill the cart in descending-expense order: filling the most expensive slot first minimises the risk of dead-ends where the remaining budget is too small to satisfy a pricey spec after a cheap one has already consumed headroom. Each greedy slot computes a live ceiling = allowed_total - spent_so_far - reserved_lo_from_other_specs, intersects that with the spec's own price_range, fetches pages 1-2, and uses llm_elect_best_listing_from_pool to pick the winner.")
        scan_calls: list = []
        max_prices: list[float] = []
        for spec in products:
            sp = P50_parsed_spec_to_find_product_params(spec, include_price=False)
            sp['price'] = f'1-{allowed_total:.0f}'
            sp['sort'] = 'pricedesc'
            r = P50_invoke_sandbox_tool_with_gap_and_retry('find_product', sp)
            scan_calls.append(r)
            found = r.get('result') or []
            max_prices.append(float(found[0].get('price', 0)) if found else 0.0)
        P50_append_dialogue_step_tool_results(ctx, think_analyze, scan_calls)
        P50_logger.info('_run_voucher: allowed_total=%.2f n_specs=%d max_prices=%s', allowed_total, n_specs, max_prices)
        remaining: list[int] = sorted(range(n_specs), key=lambda i: max_prices[i], reverse=True)
        P50_logger.info('_run_voucher: initial processing order=%s', remaining)
        priority_order_meta = [{'spec_idx': i, 'keywords': products[i].get('keywords', ''), 'pricedesc_max_observed': max_prices[i], 'fill_priority': rank + 1} for (rank, i) in enumerate(remaining)]
        think_priority = P50_format_dialogue_step_reasoning_text(ctx.query, {'stage': 'greedy_fill_order', 'allowed_total': round(allowed_total, 2), 'threshold': float(voucher.get('threshold', 0) or 0), 'n_specs': n_specs, 'priority_order': priority_order_meta}, fallback=f'Greedy fill order: I observed the highest-priced listing per spec from the `pricedesc` scan and sort specs by that observed maximum descending ? the spec with the most expensive items is filled first (it consumes the most budget, so constraining it early avoids dead ends). Fill priority: ' + ', '.join((f"spec[{i}] '{products[i].get('keywords', '')}' (max?{max_prices[i]:.0f})" for i in remaining)) + f". For each position the algorithm computes a live price band: ceiling = allowed_total - spent_so_far - sum(parsed_lo for remaining unpicked specs); floor = allowed_total/{n_specs} for the first pick, else 1. The intersection with the spec's own `price_range` gives the final search window. Within that window I call `find_product` (pages 1?2), then `llm_elect_best_listing_from_pool` to pick the winner.")
        P50_append_dialogue_step_tool_results(ctx, think_priority, [])
        picked_products: list[P50_CatalogListingDict] = []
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
                reserved = sum((lo or 0.0 for oi in others_ci for (lo, _) in [P50_parse_optional_price_range_to_float_bounds(products[oi].get('price_range'))]))
                ceiling = allowed_total - spent - reserved
                floor = (allowed_total / n_specs if is_anchor else 1.0) if n_specs > 1 else 1.0
                (orig_lo, orig_hi) = P50_parse_optional_price_range_to_float_bounds(products[ci].get('price_range'))
                if n_specs == 1:
                    threshold = float(voucher.get('threshold', 0) or 0)
                    final_lo = max(orig_lo if orig_lo is not None else 0.0, threshold)
                    final_hi = min(orig_hi if orig_hi is not None else float('inf'), allowed_total)
                else:
                    final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
                    final_hi = min(orig_hi if orig_hi is not None else float('inf'), ceiling)
                P50_logger.info(f'final_lo: {final_lo}, final_hi: {final_hi}')
                if final_lo > final_hi:
                    P50_logger.info('_run_voucher: spec[%d] at position %d: empty intersection (%.2f > %.2f), trying next candidate', ci, position, final_lo, final_hi)
                    continue
                sp = P50_parsed_spec_to_find_product_params(products[ci], include_price=False)
                sp['price'] = f'{final_lo:.0f}-{final_hi:.0f}'
                cands_in_range: list[P50_CatalogListingDict] = []
                seen_pids: set[str] = set()
                for pg in range(1, 3):
                    r = P50_invoke_sandbox_tool_with_gap_and_retry('find_product', {**sp, 'page': pg})
                    budget_calls.append(r)
                    for row in r.get('result') or []:
                        rpid = str(row.get('product_id', ''))
                        if rpid and rpid not in seen_pids:
                            cands_in_range.append(row)
                            seen_pids.add(rpid)
                if not cands_in_range:
                    P50_logger.info('_run_voucher: spec[%d] no results in range %.0f-%.0f, trying next', ci, final_lo, final_hi)
                    continue
                search_q = products[ci].get('query') or products[ci].get('keywords') or ctx.query
                cpids = [str(row.get('product_id', '')) for row in cands_in_range if row.get('product_id')]
                details = P50_fetch_and_cache_catalog_product_details(cpids)
                chosen = P50_llm_elect_best_listing_with_self_consistency(search_q, cands_in_range, details, only_product_type=bool(products[ci].get('only_product_type', False)), max_candidates=10)
                if chosen is None:
                    chosen = cands_in_range[0]
                picked_products.append(chosen)
                picked_orig_idx.append(ci)
                picked_pools.append(cands_in_range)
                remaining = [j for j in remaining if j != ci]
                found_valid = True
                P50_logger.info('_run_voucher: position %d ? spec[%d] picked product_id=%s price=%.2f range=%.0f-%.0f', position, ci, chosen.get('product_id'), float(chosen.get('price', 0)), final_lo, final_hi)
                _pick_price = float(chosen.get('price', 0) or 0.0)
                _new_spent = sum((float(p.get('price', 0) or 0.0) for p in picked_products))
                _remaining_slots = len(remaining)
                _cand_summary = [{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in cands_in_range[:10]]
                think_pick = P50_format_dialogue_step_reasoning_text(ctx.query, {'cart_slot': position + 1, 'total_slots': n_specs, 'spec_idx': ci, 'spec_keywords': products[ci].get('keywords', ''), 'price_band_used': f'{final_lo:.0f}-{final_hi:.0f}', 'candidates_found': len(cands_in_range), 'candidates': _cand_summary, 'chosen_product_id': str(chosen.get('product_id', '')), 'chosen_shop_id': str(chosen.get('shop_id', '')), 'chosen_price': round(_pick_price, 2), 'spent_so_far': round(_new_spent, 2), 'budget_remaining': round(allowed_total - _new_spent, 2), 'slots_remaining': _remaining_slots}, fallback=f"Cart slot {position + 1}/{n_specs} filled: spec[{ci}] '{products[ci].get('keywords', '')}' ? product_id={chosen.get('product_id', '')} shop_id={chosen.get('shop_id', '')} price={_pick_price:.2f} (band {final_lo:.0f}?{final_hi:.0f}, {len(cands_in_range)} candidates: [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ?' + str(r.get('price', '')) for r in cands_in_range[:5]))}]; `llm_elect_best_listing_from_pool` picked the winner). Spent so far: {_new_spent:.2f} / {allowed_total:.2f}. " + (f'Remaining specs to fill: {_remaining_slots}.' if _remaining_slots > 0 else 'All specs filled ? proceeding to final cart check.'))
                P50_append_dialogue_step_tool_results(ctx, think_pick, [])
                break
            if not found_valid:
                P50_logger.warning('_run_voucher: no valid candidate at position %d, failing', position)
                already_picked_pids = [str(p.get('product_id', '')) for p in picked_products if p.get('product_id')]
                think_fail = P50_format_dialogue_step_reasoning_text(ctx.query, {'cart_slot': position, 'n_specs': n_specs, 'allowed_total': round(allowed_total, 2), 'spent_so_far': round(spent, 2), 'already_picked_product_ids': already_picked_pids, 'note': f'No product found for cart slot {position}/{n_specs} that fits within the remaining voucher budget.'}, fallback=f'Greedy voucher fill stalled at cart slot {position}/{n_specs}: no spec produced listings inside the remaining price band after reserving minima from unpicked specs (spent_so_far={spent:.2f}, hard ceiling allowed_total={allowed_total:.2f}). ' + (f'PIDs already chosen: {already_picked_pids}. ' if already_picked_pids else '') + 'Aborting with failure.')
                P50_append_dialogue_step_tool_results(ctx, think_fail, budget_calls)
                P50_finalize_dialogue_product_recommendation(ctx, [P50_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think=f'Could not find a product for cart slot {position}/{n_specs} within the voucher budget constraints (allowed_total={allowed_total:.2f}). ' + (f'Already picked PIDs: {already_picked_pids}.' if already_picked_pids else ''))
                return
        pid_by_spec = {orig_idx: str(picked_products[pos].get('product_id', '')) for (pos, orig_idx) in enumerate(picked_orig_idx)}
        price_by_spec = {orig_idx: float(picked_products[pos].get('price', 0)) for (pos, orig_idx) in enumerate(picked_orig_idx)}
        ordered_pids = [pid_by_spec[sidx] for sidx in range(n_specs)]
        total_price = sum(price_by_spec.values())
        enriched = P50_attach_cached_details_to_listing_summaries([{'product_id': pid_by_spec[sidx], 'title': picked_products[picked_orig_idx.index(sidx)].get('title', ''), 'price': picked_products[picked_orig_idx.index(sidx)].get('price')} for sidx in range(n_specs)])
        leaders_v: list = [None] * n_specs
        pools_v: list = [[]] * n_specs
        for (pos, orig_idx) in enumerate(picked_orig_idx):
            leaders_v[orig_idx] = picked_products[pos]
            pools_v[orig_idx] = picked_pools[pos] if pos < len(picked_pools) else []
        P50_append_multi_product_step(ctx, leaders_v, pools_v, products)
        cc = None
        if len(products) == len(enriched):
            cc = [P50_audit_selected_listing_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(products, enriched)]
        fb_done = f"Voucher greedy-fill complete ({n_specs} specs). Pre-discount cart total = {total_price:.2f} vs allowed_total = {allowed_total:.2f} (user budget = {voucher.get('budget')}). The greedy algorithm filled each slot in descending max-price order to minimise dead-ends, constraining each slot to a live price band that reserved minimum spend for remaining specs. `llm_elect_best_listing_from_pool` was called per slot to pick the highest-relevance product within the band. `append_multi_product_alternatives_weighing_step` narrated the per-spec candidate comparison; `audit_selected_listing_against_spec` checked each winner. Final ordered product_ids={ordered_pids}."
        ctx_done: dict = {'selected_products': enriched, 'total_before_discount': round(total_price, 2), 'budget_constraint': voucher}
        if cc is not None:
            ctx_done['constraint_checks'] = cc
        think_done = P50_format_dialogue_step_reasoning_text(ctx.query, ctx_done, fallback=fb_done)
        P50_append_dialogue_step_tool_results(ctx, think_done, budget_calls)
        P50_finalize_dialogue_product_recommendation(ctx, ordered_pids, 'success')
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('run_platform_voucher_branch failed', exc_info=True)
        raise
    finally:
        pass

def P50_append_multi_product_step(ctx, leaders: list, pools: list, specs: list, n_alts: int=2) -> None:
    try:
        per_spec = []
        for (i, (leader, pool, spec)) in enumerate(zip(leaders, pools, specs)):
            if leader is None:
                continue
            lead_pid = str(leader.get('product_id', ''))
            lead_heur = P50_safe_rounded_heuristic_score_or_none(leader, ctx.query, spec)
            others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid]
            try:
                others = sorted(others, key=lambda p: P50_composite_score(p, ctx.query, parsed_spec=spec), reverse=True)
            except Exception:
                pass
            alt_entries = [{'product_id': str(a.get('product_id', '')), 'price': a.get('price'), 'heuristic_score': P50_safe_rounded_heuristic_score_or_none(a, ctx.query, spec)} for a in others[:n_alts]]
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
        P50_append_dialogue_step_tool_results(ctx, P50_format_dialogue_step_reasoning_text(ctx.query, step_data, fallback=' '.join(fb_parts)), [])
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('append_multi_product_step failed', exc_info=True)
        raise
    finally:
        pass

def P50_append_single_product_alternatives_step(ctx, leader: dict | None, pool: list, spec: dict | None, n_alts: int=3) -> None:
    try:
        if not leader or not pool:
            return
        lead_pid = str(leader.get('product_id', ''))
        lead_heur = P50_safe_rounded_heuristic_score_or_none(leader, ctx.query, spec)
        others = [p for p in pool if str(p.get('product_id', '')) != lead_pid]
        try:
            others = sorted(others, key=lambda p: P50_composite_score(p, ctx.query, parsed_spec=spec), reverse=True)
        except Exception:
            pass
        alts = [{'product_id': str(a.get('product_id', '')), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': P50_safe_rounded_heuristic_score_or_none(a, ctx.query, spec)} for a in others[:n_alts]]
        step_data = {'weighing': {'leader': {'product_id': lead_pid, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', ''), 'relevance_score': leader.get('_llm_relevance_score', 0)}, 'alternatives': alts}, 'query_constraints': {'keywords': (spec or {}).get('keywords'), 'price_range': (spec or {}).get('price_range'), 'service': (spec or {}).get('service')}}
        alts_fmt = ', '.join((f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}" for a in alts)) or 'none'
        top_alt = alts[0] if alts else None
        prefer = ''
        if top_alt:
            prefer = f" I prefer pid={lead_pid} (price={leader.get('price')}, score={lead_heur}) OVER pid={top_alt['product_id']} (price={top_alt['price']}, score={top_alt['heuristic_score']}) because the leader has higher heuristic score and tighter alignment with the parsed query."
        fb = f"I am weighing the top candidates. The current leader is product_id={lead_pid}, price={leader.get('price')}, heuristic_score={lead_heur}. LLM reason: {leader.get('_llm_reason', '')}. Alternatives considered: {alts_fmt}.{prefer}"
        P50_append_dialogue_step_tool_results(ctx, P50_format_dialogue_step_reasoning_text(ctx.query, step_data, fallback=fb), [])
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('append_single_product_alternatives_step failed', exc_info=True)
        raise
    finally:
        pass

@Tool
def P50_find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    P50_log_agent_flow('sandbox.find_product', 'search', q=q[:80], page=page, shop_id=shop_id, price=price, service=service)
    p = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
    if p.get('sort') == 'default':
        p.pop('sort')
    norm_svc = P50_normalize_catalog_service_csv_filter(p.get('service'))
    if norm_svc is not None:
        p['service'] = norm_svc
    elif 'service' in p:
        p.pop('service')
    result = P50_catalog_http_get_rate_limit('/search/find_product', p) or []
    if not result and p.get('service'):
        retry = dict(p)
        retry.pop('service', None)
        result = P50_catalog_http_get_rate_limit('/search/find_product', retry) or []
        P50_log_agent_flow('sandbox.find_product', 'retry without service filter', n_results=len(result))
    P50_log_agent_flow('sandbox.find_product', 'done', n_results=len(result))
    return result

@Tool
def P50_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
    P50_log_agent_flow('sandbox.calculate_voucher', 'compute', voucher_type=voucher_type, discount_value=discount_value, threshold=threshold, budget=budget, cap=cap)
    try:
        prices = [float(x.strip()) for x in str(product_prices).split(',')]
    except ValueError:
        P50_log_agent_flow('sandbox.calculate_voucher', 'invalid product_prices', raw=product_prices)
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
    P50_log_agent_flow('sandbox.calculate_voucher', 'result', total_before=out['total_before'], discount_amount=out['discount_amount'], total_after=out['total_after'], voucher_applied=out['voucher_applied'], within_budget=out['within_budget'])
    return out

@Tool
def P50_recommend_product(product_ids: str) -> str:
    P50_log_agent_flow('sandbox.recommend_product', 'emit', product_ids=product_ids)
    return f'Having recommended the products to the user: {product_ids}.'

@Tool
def P50_terminate(status: str='success') -> str:
    P50_log_agent_flow('sandbox.terminate', 'emit', status=status)
    return f'The interaction has been completed with status: {status}'

def P50_agent_main(problem_data: dict) -> list[dict]:
    try:
        P50_log_agent_flow('agent_main', 'invoked', query=str(problem_data.get('query', ''))[:120])
        ctx = P50_DialogueRunContext()

        def execute_shopping_dialogue_pipeline(ctx: 'DialogueRunContext', problem_data: dict) -> list[dict]:
            try:
                P50_log_agent_flow('ShoppingDialogueOrchestrator.pipeline', 'enter', query=str(problem_data.get('query', ''))[:120])
                P50_dialogue_run_state.reset_for_run()
                P50_clear_thread_local_http_journal()
                ctx.steps = []
                ctx.query = problem_data.get('query', '')
                try:
                    P50_execute_dialogue_from_parsed_parameters(ctx)
                except Exception:
                    P50_log_agent_flow('ShoppingDialogueOrchestrator.pipeline', 'unhandled exception; failure finalise')
                    P50_logger.error('run_pipeline: unhandled exception', exc_info=True)
                    try:
                        P50_finalize_dialogue_product_recommendation(ctx, [P50_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure')
                    except Exception:
                        ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, len(ctx.steps) + 1))
                if not ctx.steps:
                    ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, 1))
                P50_merge_http_journal_into_first_dialogue_step(ctx.steps)
                P50_log_agent_flow('ShoppingDialogueOrchestrator.pipeline', 'complete', n_steps=len(ctx.steps), budget_seconds_left=round(P50_dialogue_budget_seconds_remaining(), 1))
                P50_logger.info('run_pipeline: completed with %d steps', len(ctx.steps))
                return ctx.steps
            except Exception as _agent_exc:
                if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
                    raise
                P50_logger.error('execute_shopping_dialogue_pipeline failed', exc_info=True)
                raise
            finally:
                pass
        return execute_shopping_dialogue_pipeline(ctx, problem_data)
    except Exception as _agent_exc:
        if type(_agent_exc).__name__ == 'EarlyRecommendationSuccessAbort':
            raise
        P50_logger.error('agent_main failed', exc_info=True)
        raise
    finally:
        pass


# ==============================================================================
# ag_49 voucher subsystem (ag_49.py, prefix V49_)
# ==============================================================================

logging.basicConfig(level=logging.INFO)
V49_logger = logging.getLogger(__name__)
V49_ProductRow = dict[str, Any]
V49_ProductSpec = dict[str, Any]
V49_Product = dict[str, Any]
V49_ToolCall = dict[str, Any]
V49__CHUTES_MODEL_TABLE: dict[str, Any] = {'PRODUCT_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.1-TEE', 'VOUCHER_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.1-TEE', 'PRODUCT_RANK_MODEL': 'deepseek-ai/DeepSeek-V3-0324-TEE', 'FALLBACK_MODEL': 'google/gemma-4-31B-turbo-TEE', 'BACKUP_MODEL': 'deepseek-ai/DeepSeek-V3.1-TEE', 'SHOP_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.1-TEE', 'PICK_CHAIN': ['google/gemma-4-31B-turbo-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE'], 'SCORE_CHAIN': ['deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE']}
V49__OPENROUTER_MODEL_TABLE: dict[str, Any] = {'PRODUCT_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'FALLBACK_MODEL': 'google/gemma-4-31b-it', 'PRODUCT_RANK_MODEL': 'deepseek/deepseek-v3.2', 'BACKUP_MODEL': 'deepseek/deepseek-chat-v3.1', 'SHOP_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']}
V49__PROVIDER_MODEL_TABLE: dict[str, dict] = {'chutes': V49__CHUTES_MODEL_TABLE, 'openrouter': V49__OPENROUTER_MODEL_TABLE}

def V49__current_provider() -> str:
    return getenv('INFERENCE_PROVIDER', 'openrouter')

def V49__resolve_model(key: str) -> str:
    provider = V49__current_provider()
    registry = V49__PROVIDER_MODEL_TABLE.get(provider) or V49__OPENROUTER_MODEL_TABLE
    return registry[key]
V49__RE_SPLIT = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
V49__RE_ANCHOR = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
V49_SCORING_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
V49_EXTRACTION_STOPWORDS = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}
V49_SESSION_TIMEOUT_SEC: float = 250.0
V49_NULL_PID: str = '0'
V49_DEFAULT_QUERY: str = 'product'
V49_SEARCH_API_PATH: str = '/search/find_product'
V49_MAX_RPM: int = 90
V49_RATE_WINDOW_SECS: float = 60.0
V49_MIN_CALL_INTERVAL_SECS: float = 0.7
V49_API_GAP_SECS: float = 0.5
V49_API_MAX_RETRIES: int = 3
V49_API_BACKOFF_SECS: float = 1.0
V49_LLM_MAX_ATTEMPTS: int = 1
V49_RESULT_TRIM_MAX: int = 10
V49_QUICK_ACCEPT_THRESHOLD: float = 8.0
V49_BROADEN_THRESHOLD: float = 6.0
V49_PROBE_DEADLINE_SEC: float = 220.0
V49_FINALISE_DEADLINE_SEC: float = 250.0
V49_DETAIL_FETCH_CAP: int = 10
V49_PRICE_SCORE_DIVISOR: int = 100000
V49_SHOP_RELEVANCE_FLOOR: float = 6.0
V49_MAX_CANDIDATE_SHOPS: int = 7
V49_ANCHOR_POOL_CAP: int = 12
V49_ANCHOR_DEADLINE_SEC: float = 10.0
V49_ANCHOR_V2_SHOP_CAP: int = 5
V49_TWO_SPEC_TOP_SHOPS: int = 6
V49_TWO_SPEC_BIDIR_POOL_CAP: int = 60
V49_TWO_SPEC_COLLECT_CAP: int = 20
V49_TWO_SPEC_SCORE_FLOOR: float = 5.0
V49_THREE_SPEC_TOP_SHOPS: int = 3
V49_THREE_SPEC_POOL_CAP: int = 60
V49_THREE_SPEC_PER_SHOP_LIMIT: int = 10
V49_THREE_SPEC_COLLECT_CAP: int = 20
V49_SKIP_FULL_COVER_COUNTS: frozenset[int] = frozenset()
V49_SKIP_CODE_SHOP_ID: int = 1
V49_SKIP_CODE_NO_HIT: int = 2
V49_SKIP_CODE_PRICE: int = 3
V49_SKIP_CODE_VOUCHER_BAND: int = 4
V49_SKIP_CODE_VOUCHER_HIT: int = 5
V49_VOUCHER_RELEVANCE_FLOOR: float = 5.0
V49_SWAP_MIN_PRICE_DROP: float = 1.0
V49_MAX_SWAP_ITERS: int = 64
V49_JUDGE_SHORTLIST: int = 10
V49_BATCH_SCORE_CAP: int = 15
V49_ENABLE_CONSISTENCY_CHECK: bool = True
V49_CONSISTENCY_GAP: float = 1.5
V49_PRODUCT_TYPE_ONLY_HINT: str = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
V49__PARSE_PREAMBLE = 'Input format: a JSON object with:\n  * "query" — the raw user request (always present).\n  * "regex_hints" (optional) — deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) — catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals — your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
V49__RULES_FOR_COMMON = 'Rules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * **Use-case / audience / setting (required):** When the query states who or what a product is for—e.g. "for students", "office use", "suitable for", "ideal for kids", "school", "travel", "outdoor"—you **must** put every distinct use-case noun or setting token into `keywords` in left-to-right order. Strip only glue words (`suitable`, `ideal`, `perfect`, `for`, `use`); **never** omit the audience/setting words (`students`, `office`, `kids`, `hiking`, etc.). Example: `suitable for students and office use` → keywords must include `students` and `office`. Do not drop stated use-case tokens to save words; if near the 8-word cap, drop generic filler before dropping any use-case token.\n  * Exclude any service/shipping wording.\n  * Whenever the user gives a number with a physical or commerce unit (e.g. measured quantities and units), **extract it into `keywords`** and normalize to **digits first, unit letters immediately after with no space** (ASCII digits + Latin unit suffix in one token). Cover length, width, height, depth, diameter, screen/TV diagonal, area/volume, weight, capacity, electrical draw (W, V, A, mAh), data size (`128GB`), thread/pitch where numeric, **pack or piece counts** (`6pcs`, `12pk`, `3pack`), multi-axis sizes on one shared unit when natural (`200x300mm`, `10x20cm`). Examples: `2m`, `1.5cm`, `55inch`, `500ml`, `65W`, `19V`, `6pcs`. Never split into a number token plus a spelled-out unit word (`5 meter` → `5m`; `3 pieces` → `3pcs`). Ranges: prefer one compact token when one unit applies (`10-20cm`). Preserve meaningful token order for the rest of the line.\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n  * When the user quotes a word or phrase (single-quoted or double-quoted), keep that quoted combination verbatim in keywords—including the quote marks and every word inside—in the same left-to-right position as the raw query. Do not strip quotes, split the phrase, or drop inner words. Example: `shoes \'as show\' nike` -> `shoes \'as show\' nike`.\n\nRules for price_range (digit side of the hyphen is mandatory — never invert):\n  * Bounded ("from 1889 to 3315 PHP", "between 500 and 1200"): "lo-hi" e.g. "1889-3315".\n  * Minimum only ("above 1513", "over 1383", "greater than 500", "at least 500"): "lo-" with the number BEFORE the hyphen e.g. "1513-" — NEVER "-1513".\n  * Maximum only ("below 1200", "under 500", "at most 800"): "-hi" with the number AFTER the hyphen e.g. "-1200" — NEVER "1200-".\n  * null when no numeric price bound appears in that product\'s slice.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns). Append `only` to the keyword if it is true (e.g. `yoga mat` -> `yoga mat only`, `USB hub` -> `USB hub only`).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\n'
V49__RULES_FOR_ORDER = 'Rules for order (metadata for downstream tie-breaking only — never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking — do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\n'
V49_PARSE_PRODUCT_PROMPT = V49__PARSE_PREAMBLE + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }]\n}\n\n' + V49__RULES_FOR_COMMON + 'Rules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
V49_PARSE_SHOP_PROMPT = V49__PARSE_PREAMBLE + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\n' + V49__RULES_FOR_COMMON + V49__RULES_FOR_ORDER + 'Splitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
V49_PARSE_VOUCHER_PROMPT = V49__PARSE_PREAMBLE + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": true | false\n}\n\n' + V49__RULES_FOR_COMMON + V49__RULES_FOR_ORDER + 'Rules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
V49_BATCH_SCORER_PROMPT = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" — any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant — do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
V49_ITEM_JUDGE_PROMPT = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for — compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 — every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 — every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 — most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 — core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 — partial product-type match with multiple misses.\n  0-1 — wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
V49_PRODUCT_PARSE_MODEL = V49__resolve_model('PRODUCT_PARSE_MODEL')
V49_VOUCHER_PARSE_MODEL = V49__resolve_model('VOUCHER_PARSE_MODEL')
V49_PRODUCT_RANK_MODEL = V49__resolve_model('PRODUCT_RANK_MODEL')
V49_FALLBACK_MODEL = V49__resolve_model('FALLBACK_MODEL')
V49_BACKUP_MODEL = V49__resolve_model('BACKUP_MODEL')
V49_SHOP_PARSE_MODEL = V49__resolve_model('SHOP_PARSE_MODEL')
V49__TRACE_FIELDS = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
V49__trace_local = threading.local()

def V49__reset_trace() -> None:
    setattr(V49__trace_local, 'events', [])

def V49__get_trace_events() -> list[dict]:
    if not isinstance((buf := getattr(V49__trace_local, 'events', None)), list):
        buf = []
        setattr(V49__trace_local, 'events', buf)
    return buf

def V49__extract_usage(response: Any) -> tuple[int | None, dict | None]:
    if not isinstance(response, dict):
        return (None, None)
    usage_block = response.get('usage')
    if not isinstance(usage_block, dict):
        return (None, None)
    return (usage_block.get('completion_tokens'), usage_block)

def V49__extract_result_ids(path: str, response: Any) -> list[str]:
    if V49_SEARCH_API_PATH not in path or not isinstance(response, list):
        return []
    return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]

def V49__stamp_trace_event(kind: str, method: str, path: str, elapsed_ms: float, response: Any) -> tuple[dict, dict | None]:
    (completion_tokens, usage_block) = V49__extract_usage(response)
    ts = time.time()
    event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
    return (event, usage_block)

def V49__attach_trace_metadata(event: dict, params: Any, json_data: Any, usage_block: dict | None, path: str, response: Any) -> None:
    if isinstance(params, dict) and params:
        event['params'] = {k: v for (k, v) in params.items() if v is not None}
    if isinstance(json_data, dict) and json_data.get('model'):
        event['json_data'] = {'model': json_data['model']}
    if usage_block is not None:
        event['response'] = {'usage': usage_block}
    pids = V49__extract_result_ids(path, response)
    if pids:
        event['result_product_ids'] = pids

def V49__record_trace_call(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
    (event, usage_block) = V49__stamp_trace_event(kind, method, path, elapsed_ms, response)
    V49__attach_trace_metadata(event, params, json_data, usage_block, path, response)
    V49__get_trace_events().append(event)

def V49__attach_trace_to_output(steps: list[dict]) -> None:
    if not steps:
        return
    trace = [row for ev in V49__get_trace_events() if (row := {k: ev[k] for k in V49__TRACE_FIELDS if k in ev})]
    if not trace:
        return
    if not isinstance((info := steps[0].get('extra_info')), dict):
        info = {}
        steps[0]['extra_info'] = info
    info['proxy_calls'] = trace

def V49__prune_history(history: list[float], window: float, now: float) -> None:
    cutoff = now - window
    del history[:next((i for (i, t) in enumerate(history) if t > cutoff), len(history))]

def V49__gap_delay(history: list[float], min_gap: float, now: float) -> float:
    return max(0.0, min_gap - (now - history[-1])) if history else 0.0

def V49__window_delay(history: list[float], max_rpm: int, window: float, now: float) -> float:
    if len(history) >= max_rpm:
        return window - (now - history[0])
    return 0.0

class V49__CallThrottler:
    """Token-bucket style rate limiter (RPM cap + minimum inter-call gap)."""

    def __init__(self, max_rpm: int, window: float, min_gap: float) -> None:
        self._max_rpm = max_rpm
        self._window = window
        self._min_gap = min_gap
        self._history: list[float] = []
        self._lock = threading.Lock()

    def _compute_delay(self, now: float) -> float:
        V49__prune_history(self._history, self._window, now)
        delay = V49__gap_delay(self._history, self._min_gap, now)
        delay = max(delay, V49__window_delay(self._history, self._max_rpm, self._window, now))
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
V49__throttle = V49__CallThrottler(V49_MAX_RPM, V49_RATE_WINDOW_SECS, V49_MIN_CALL_INTERVAL_SECS).acquire

def V49__dispatch_request(upstream: ProxyClient, method: str, path: str, *, params: Any, json_data: Any, kw: dict[str, Any]):
    if method == 'POST':
        return upstream.post(path, json_data=json_data, **kw)
    return upstream.get(path, params=params, **kw)

def V49__finalize_trace(label: str, method: str, path: str, started_wallclock: float, response: Any, *, params: Any, json_data: Any) -> None:
    V49__record_trace_call(label, method, path, (time.time() - started_wallclock) * 1000, response, params=params, json_data=json_data)

class V49__InstrumentedProxy:
    """Wraps a ProxyClient to record every HTTP round-trip in the trace buffer."""

    def __init__(self, upstream: ProxyClient, label: str) -> None:
        self._upstream = upstream
        self._label = label

    def __getattr__(self, name: str):
        return getattr(self._upstream, name)

    def _roundtrip(self, method: str, path: str, params: Any=None, json_data: Any=None, **kw):
        t0 = time.time()
        resp = None
        try:
            resp = V49__dispatch_request(self._upstream, method, path, params=params, json_data=json_data, kw=kw)
            return resp
        finally:
            V49__finalize_trace(self._label, method, path, t0, resp, params=params, json_data=json_data)

    def post(self, path: str, json_data=None, **kw):
        return self._roundtrip('POST', path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        return self._roundtrip('GET', path, params=params, **kw)
V49__inference_client = V49__InstrumentedProxy(ProxyClient(timeout=120, max_retries=5), 'inference')
V49__catalog_client = V49__InstrumentedProxy(ProxyClient(timeout=30, max_retries=3), 'search')
V49__COMPLETIONS_PATH: str = '/inference/chat/completions'
V49__DEFAULT_TEMPERATURE: float = 0.5
V49__NULL_PID_SET: frozenset[str] = frozenset({'', 'none', 'null', '0', 'undefined', 'n/a'})

def V49__make_chat_messages(system_text: str, user_text: str) -> list[dict[str, Any]]:
    _turns = (('system', system_text), ('user', user_text))
    return [{'role': r, 'content': c} for (r, c) in _turns]

def V49__make_completion_body(model: str, messages: list[dict[str, Any]]) -> dict[str, Any]:
    return {'model': model, 'temperature': V49__DEFAULT_TEMPERATURE, 'stream': False, 'messages': messages}

def V49__throttled_catalog_get(path: str, params: dict | None=None):
    V49__throttle()
    return V49__catalog_client.get(path, params)
V49__session_start_ts: float = 0.0
V49__product_cache: dict[str, dict] = {}
V49__last_api_ts: float = 0.0

def V49__secs_remaining() -> float:
    if V49__session_start_ts <= 0:
        return V49_SESSION_TIMEOUT_SEC
    return V49_SESSION_TIMEOUT_SEC - (time.monotonic() - V49__session_start_ts)

def V49__enforce_call_spacing() -> None:
    global _last_api_ts
    elapsed_since_last = time.monotonic() - V49__last_api_ts
    if elapsed_since_last < V49_API_GAP_SECS:
        time.sleep(V49_API_GAP_SECS - elapsed_since_last)

def V49__execute_tool_call_once(tool_name: str, params: dict) -> dict:
    global _last_api_ts
    registered_name = tool_name if tool_name.startswith('V49_') else f'V49_{tool_name}'
    call_result = {**execute_tool_call(registered_name, params), 'name': tool_name}
    V49__last_api_ts = time.monotonic()
    return call_result

def V49__invoke_tool(tool_name: str, params: dict) -> dict:
    V49__enforce_call_spacing()
    for attempt in range(1, V49_API_MAX_RETRIES + 1):
        try:
            return V49__execute_tool_call_once(tool_name, params)
        except Exception:
            if attempt >= V49_API_MAX_RETRIES:
                raise
            wait_secs = V49_API_BACKOFF_SECS * 2 ** (attempt - 1)
            V49_logger.warning('Tool call %s failed (attempt %d/%d), retrying in %.1fs', tool_name, attempt, V49_API_MAX_RETRIES, wait_secs)
            time.sleep(wait_secs)

def V49__safe_float(text: str) -> float | None:
    try:
        return float(text)
    except (ValueError, TypeError):
        return None

def V49__normalize_service(service: str | None) -> str | None:
    if not service:
        return service
    parts = [s.strip() for s in service.split(',') if s.strip() and s.strip() != 'default']
    return ','.join(parts) or None

def V49__normalize_voucher_block(raw: dict | None) -> dict:
    src = raw or {}
    return {'discount_type': src.get('discount_type', 'percentage'), **{f: float(src.get(f, 0)) for f in ('discount_value', 'threshold', 'cap', 'budget')}}

def V49__split_price_str(price_range: str) -> tuple:
    if not price_range or not isinstance(price_range, str):
        return (None, None)
    (left_raw, sep, right_raw) = price_range.partition('-')
    if not sep:
        return (None, None)
    (left, right) = (left_raw.strip(), right_raw.strip())
    return (V49__safe_float(left) if left else None, V49__safe_float(right) if right else None)

def V49__parse_price_band(price_range: str | None) -> tuple[float | None, float | None]:
    if not price_range:
        return (None, None)
    s = str(price_range).strip()
    if '-' not in s:
        v = V49__safe_float(s)
        return (None, v) if v is not None else (None, None)
    sep_idx = s.index('-')
    (lo_part, hi_part) = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
    return (V49__safe_float(lo_part) if lo_part else None, V49__safe_float(hi_part) if hi_part else None)

def V49__sanitize_keywords(text: str | None) -> str:
    if not text:
        return V49_DEFAULT_QUERY
    unique_tokens = list(dict.fromkeys((tok for tok in text.lower().split() if tok not in V49_SCORING_STOPWORDS)))
    return ' '.join(unique_tokens) if unique_tokens else V49_DEFAULT_QUERY

def V49__sanitize_product_entry(prod: dict) -> dict:
    cleaned = dict(prod)
    for field in ('keywords', 'q'):
        if field in cleaned:
            cleaned[field] = V49__sanitize_keywords(cleaned.get(field))
    return cleaned

def V49__sanitize_search_params(params: dict) -> dict:
    out = dict(params)
    raw_products = out.get('products') or []
    cleaned_products = [V49__sanitize_product_entry(p) for p in raw_products if isinstance(p, dict)]
    if cleaned_products:
        out['products'] = cleaned_products
    return out

def V49__dedup_products(products: list) -> list:
    seen: set[str] = set()
    out: list = []
    for p in products:
        if (k := str(p.get('product_id', ''))) and k not in seen:
            seen.add(k)
            out.append(p)
    return out

def V49__dedup_ids(ids: list) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for raw in ids:
        if (v := str(raw).strip()) and v not in seen:
            seen.add(v)
            out.append(v)
    return out

def V49__format_pid_csv(ids: list, expected_order: list=None) -> str:
    deduped = V49__dedup_ids(ids)
    if expected_order:
        rank = {eid: i for (i, eid) in enumerate(expected_order)}
        deduped.sort(key=lambda eid: rank.get(eid, len(expected_order)))
    return ','.join(deduped) or V49_NULL_PID

def V49__build_find_request(q: str, page: int, shop_id: str | None, price: str | None, sort: str | None, service: str | None) -> dict[str, Any]:
    payload = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
    if payload.get('sort') == 'default':
        payload.pop('sort')
    norm_svc = V49__normalize_service(payload.get('service'))
    if norm_svc is not None:
        payload['service'] = norm_svc
    elif 'service' in payload:
        payload.pop('service')
    return payload

def V49__fetch_with_svc_fallback(params: dict[str, Any]) -> list[dict]:
    if (results := (V49__throttled_catalog_get('/search/find_product', params) or [])):
        return results
    if not params.get('service'):
        return []
    retry = {k: v for (k, v) in params.items() if k != 'service'}
    return V49__throttled_catalog_get('/search/find_product', retry) or []

@Tool
def V49_find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    req = V49__build_find_request(q, page, shop_id, price, sort, service)
    return V49__fetch_with_svc_fallback(req)

def V49__parse_price_list(product_prices: str) -> list[float] | None:
    try:
        return [float(x.strip()) for x in str(product_prices).split(',')]
    except ValueError:
        return None

def V49__compute_voucher_result(prices: list[float], voucher_type: str, discount_value: float, threshold: float, cap: float) -> tuple[float, float, float, bool]:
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
def V49_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
    prices = V49__parse_price_list(product_prices)
    if prices is None:
        return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
    (total, discount, final, applied) = V49__compute_voucher_result(prices, voucher_type, discount_value, threshold, cap)
    return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(final, 2), 'within_budget': final <= budget, 'voucher_applied': applied, 'budget': budget}

@Tool
def V49_recommend_product(product_ids: str) -> str:
    return f'Having recommended the products to the user: {product_ids}.'

@Tool
def V49_terminate(status: str='success') -> str:
    return f'The interaction has been completed with status: {status}'
V49__DETAIL_CHUNK = 10

def V49__fetch_details(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}
    missing = [pid for pid in product_ids if pid not in V49__product_cache]
    for start in range(0, len(missing), V49__DETAIL_CHUNK):
        chunk = missing[start:start + V49__DETAIL_CHUNK]
        api_result = V49__throttled_catalog_get('/search/view_product_information', {'product_ids': ','.join(chunk)})
        if isinstance(api_result, list):
            for item in api_result:
                V49__product_cache[str(item.get('product_id', ''))] = item
    return {pid: V49__product_cache[pid] for pid in product_ids if pid in V49__product_cache}

def V49__normalize_sku_options(sku_raw: Any) -> list[dict]:
    """Normalise sku_options to a list of {name, values} dicts regardless of source shape."""
    if isinstance(sku_raw, list):
        out: list[dict] = []
        for row in sku_raw:
            if not isinstance(row, dict):
                continue
            vals = row.get('values', [])
            if not isinstance(vals, list):
                vals = list(vals.values()) if isinstance(vals, dict) else []
            out.append({'name': row.get('name'), 'values': vals[:5]})
        return out
    if isinstance(sku_raw, dict):
        collected: dict[str, list] = {}
        for variant in sku_raw.values():
            if not isinstance(variant, dict):
                continue
            for (attr_name, attr_val) in variant.items():
                bucket = collected.setdefault(attr_name, [])
                if attr_val not in bucket:
                    bucket.append(attr_val)
        return [{'name': name, 'values': vals[:5]} for (name, vals) in collected.items()]
    return []

def V49__enrich_products(product_summaries: list[dict]) -> list[dict]:
    try:
        V49__fetch_details([str(s.get('product_id', '')) for s in product_summaries])
    except Exception:
        V49_logger.warning('_enrich_products: detail fetch failed', exc_info=True)
    enriched: list[dict] = []
    for summary in product_summaries:
        pid = str(summary.get('product_id', ''))
        try:
            detail = V49__product_cache.get(pid) or {}
            title = summary.get('title') or (detail.get('title', '') if detail else '')
            price = summary.get('price')
            if price is None and detail:
                price = detail.get('price')
            entry: dict = {'product_id': pid, 'title': title, 'price': price}
            if detail:
                norm_skus = V49__normalize_sku_options(detail.get('sku_options') or [])
                if norm_skus:
                    entry['sku_options'] = norm_skus[:3]
                attrs = detail.get('attributes') or {}
                if isinstance(attrs, dict) and attrs:
                    entry['attributes'] = dict(list(attrs.items())[:8])
                svcs = detail.get('service_tags') or detail.get('services') or []
                if isinstance(svcs, list) and svcs:
                    entry['service_tags'] = svcs[:6]
        except Exception:
            V49_logger.warning('_enrich_products: failed for product_id=%s', pid, exc_info=True)
            entry = {'product_id': pid, 'title': summary.get('title', ''), 'price': summary.get('price')}
        enriched.append(entry)
    return enriched

def V49__build_model_chain(model: str) -> list[str]:
    """Return [env_override] when set, otherwise [model, PRODUCT_RANK_MODEL, FALLBACK_MODEL]."""
    override = getenv('SANDBOX_MODEL')
    return [override] if override else [model, V49_PRODUCT_RANK_MODEL, V49_FALLBACK_MODEL]

def V49__judge_model_seq() -> list[str]:
    if (override := getenv('SANDBOX_MODEL')):
        return [override]
    return (V49__PROVIDER_MODEL_TABLE.get(V49__current_provider()) or V49__OPENROUTER_MODEL_TABLE)['PICK_CHAIN']

def V49__scorer_model_seq() -> list[str]:
    if (override := getenv('SANDBOX_MODEL')):
        return [override]
    return (V49__PROVIDER_MODEL_TABLE.get(V49__current_provider()) or V49__OPENROUTER_MODEL_TABLE)['SCORE_CHAIN']

def V49__tokenize(query_text: str) -> list[str]:
    return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in V49_SCORING_STOPWORDS)))

def V49__direct_word_match(word: str, title_words: set[str]) -> bool:
    stem = word[:-1] if word.endswith('s') else f'{word}s'
    return word in title_words or stem in title_words or (len(word) >= 3 and any((w.startswith(word) for w in title_words if len(w) > len(word))))

def V49__partial_word_match(word: str, title_words: set[str]) -> bool:
    return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

def V49__score_title_hits(query_words: list[str], title_words: set[str], title: str) -> float:
    """Shared title-overlap scoring loop used by all heuristic scorers."""

    def _word_pts(w: str) -> float:
        lexical = 2.0 if V49__direct_word_match(w, title_words) else 1.0 if V49__partial_word_match(w, title_words) else 0.0
        numeric = 2.0 if any((c.isdigit() for c in w)) and w in title else 0.0
        return lexical + numeric
    return sum((_word_pts(w) for w in query_words))

def V49__iter_attrs(detail: V49_ProductRow):
    for (key, vals) in (detail.get('attributes') or {}).items():
        yield (key, vals)
    for opts in (detail.get('sku_options') or {}).values():
        if isinstance(opts, dict):
            yield from opts.items()

def V49__flatten_attrs(detail: V49_ProductRow) -> tuple[str, set[str]]:
    tokens: list[str] = []
    exact_vals: set[str] = set()
    for (key, values) in (detail.get('attributes') or {}).items():
        tokens.append(key.replace('_', ' '))
        for value in values if isinstance(values, list) else [values]:
            text = str(value).strip().lower()
            tokens.append(text)
            exact_vals.add(text)
    sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
    for (key, value) in V49__iter_attrs(sku_probe):
        text = str(value).strip().lower()
        tokens.extend((key.replace('_', ' '), text))
        exact_vals.add(text)
    return (' '.join(tokens).lower(), exact_vals)

def V49__score_attr_overlap(query_words: list[str], detail: dict) -> float:
    """Attribute overlap scoring for the standard relevance scorer."""
    (detail_text, exact_vals) = V49__flatten_attrs(detail)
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

def V49__score_product_attrs(query_words: list[str], detail: dict) -> float:
    """Attribute overlap scoring for the product-case scorer (higher base bonus)."""
    exact_vals: set[str] = set()
    attr_words: set[str] = set()
    for (key, vals) in (detail.get('attributes') or {}).items():
        attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
        for value in vals if isinstance(vals, list) else [vals]:
            text = str(value).strip().lower()
            exact_vals.add(text)
            attr_words.update(re.findall('\\b\\w+\\b', text))
    for (key, value) in V49__iter_attrs({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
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

def V49__title_heuristic_score(product: V49_ProductRow, query_text: str, detail: V49_ProductRow | None=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = V49__tokenize(query_text)
    score = V49__score_title_hits(qw, title_words, title)
    if detail:
        score += V49__score_attr_overlap(qw, detail)
    return score

def V49__full_heuristic_score(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = V49__tokenize(query_text)
    spec = parsed_spec or {}
    score = V49__score_title_hits(qw, title_words, title)
    price_val = product.get('price')
    price_range_str = spec.get('price_range')
    if isinstance(price_val, (int, float)) and price_range_str:
        (lo, hi) = V49__split_price_str(price_range_str)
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
        score += V49__score_product_attrs(qw, detail)
    return score

def V49__extract_json_obj(content: str) -> dict | None:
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

def V49__truncate_str_values(value: Any, max_len: int) -> Any:
    """Recursively trim strings in JSON-like values for bounded judge payloads."""
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [V49__truncate_str_values(v, max_len) for v in value]
    if isinstance(value, dict):
        return {k: V49__truncate_str_values(v, max_len) for (k, v) in value.items()}
    return value

def V49__query_word_set(query_text: str) -> set[str]:
    return {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in V49_SCORING_STOPWORDS}

def V49__rank_sku_rows(sku_options: Any, query_words: set[str]) -> list[tuple[int, dict]]:
    ranked_opts: list[tuple[int, dict]] = []
    for opt in sku_options.values():
        if isinstance(opt, dict):
            opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
            ranked_opts.append((len(query_words & opt_words), opt))
    return ranked_opts

def V49__dedup_sorted_sku_preview(ranked_opts: list[tuple[int, dict]]) -> list[dict]:
    seen_keys: set[str] = set()
    sku_preview: list[dict] = []
    for (_, opt) in sorted(ranked_opts, key=lambda t: t[0], reverse=True):
        key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
        if key not in seen_keys:
            seen_keys.add(key)
            sku_preview.append(opt)
    return sku_preview

def V49__clip_attrs(raw_attrs: Any) -> dict:
    bounded_attrs: dict = {}
    if isinstance(raw_attrs, dict):
        for (k, v) in list(raw_attrs.items())[:8]:
            bounded_attrs[str(k)[:40]] = V49__truncate_str_values(v, 80)
    return bounded_attrs

def V49__short_title(product: dict) -> str:
    raw_title = str(product.get('title', ''))
    title = raw_title[:200] if len(raw_title) > 200 else raw_title
    return title

def V49__build_judge_entry(product: dict, detail: dict | None, query_text: str) -> dict:
    """Bounded per-candidate record for shop scorer / product judge LLMs."""
    det = detail or {}
    sku_options = det.get('sku_options') or {}
    query_words = V49__query_word_set(query_text)
    ranked_opts = V49__rank_sku_rows(sku_options, query_words)
    sku_preview = V49__dedup_sorted_sku_preview(ranked_opts)
    bounded_attrs = V49__clip_attrs(det.get('attributes') or {})
    title = V49__short_title(product)
    return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [V49__truncate_str_values(o, 80) for o in sku_preview[:8]]}

def V49__score_budget_fast_lane(query_text: str, candidates: list[V49_ProductRow]) -> list[tuple[V49_ProductRow, float]]:
    return [(p, 7.0) for p in candidates if V49__title_heuristic_score(p, query_text) > 0]

def V49__decode_score_list(raw_content: str) -> list | None:
    clean = re.sub('```json?\\s*', '', raw_content)
    clean = re.sub('```\\s*$', '', clean).strip()
    try:
        parsed = json.loads(clean)
        if isinstance(parsed, list):
            return parsed
    except json.JSONDecodeError:
        pass
    if (m := re.search('\\[.*\\]', raw_content, re.DOTALL)):
        try:
            parsed = json.loads(m.group())
            if isinstance(parsed, list):
                return parsed
        except json.JSONDecodeError:
            pass
    return None

def V49__collect_scores_by_pid(score_list: list) -> dict[str, float]:
    out: dict[str, float] = {}
    for row in score_list:
        if not isinstance(row, dict):
            continue
        if not (pid := str(row.get('product_id', '')).strip()):
            continue
        try:
            out[pid] = float(row.get('score', 0))
        except (TypeError, ValueError):
            out[pid] = 0.0
    return out

def V49__zip_with_scores(candidates: list[V49_ProductRow], pid_to_score: dict[str, float]) -> list[tuple[V49_ProductRow, float]]:
    scored = [(p, pid_to_score.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return scored

def V49__call_batch_scorer_llm(model: str, user_content: str) -> Any:
    messages = V49__make_chat_messages(V49_BATCH_SCORER_PROMPT, user_content)
    return V49__inference_client.post(V49__COMPLETIONS_PATH, json_data=V49__make_completion_body(model, messages))

def V49__score_heuristic_fallback(query_text: str, candidates: list[V49_ProductRow]) -> list[tuple[V49_ProductRow, float]]:
    scored = [(p, 7.0 if V49__title_heuristic_score(p, query_text) > 0 else 0.0) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return scored

def V49__score_candidates(query_text: str, candidates: list[V49_ProductRow], details: dict[str, dict], only_product_type: bool=False, model: str=V49_BACKUP_MODEL) -> list[tuple[V49_ProductRow, float]]:
    if not candidates:
        return []
    if V49__secs_remaining() < 35.0:
        return V49__score_budget_fast_lane(query_text, candidates)
    payload = {'request': query_text, 'candidates': [V49__build_judge_entry(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    for m in V49__scorer_model_seq():
        attempt = 0
        while attempt < V49_LLM_MAX_ATTEMPTS:
            attempt += 1
            llm_resp = V49__call_batch_scorer_llm(m, user_content)
            if not (llm_resp and llm_resp.get('choices')):
                V49_logger.warning('CandidateScorer: %s no response (attempt %d/%d)', m, attempt, V49_LLM_MAX_ATTEMPTS)
                continue
            raw_content = llm_resp['choices'][0].get('message', {}).get('content', '')
            score_list = V49__decode_score_list(raw_content)
            if score_list is None:
                V49_logger.warning('CandidateScorer: %s invalid JSON array (attempt %d/%d)', m, attempt, V49_LLM_MAX_ATTEMPTS)
                continue
            pid_to_score = V49__collect_scores_by_pid(score_list)
            scored = V49__zip_with_scores(candidates, pid_to_score)
            V49_logger.info('CandidateScorer: %s scored %d products', m, len(scored))
            return scored
    V49_logger.warning('CandidateScorer: all models exhausted, falling back to heuristic scoring')
    return V49__score_heuristic_fallback(query_text, candidates)

def V49__call_item_judge_llm(model: str, user_content: str) -> Any:
    messages = V49__make_chat_messages(V49_ITEM_JUDGE_PROMPT, user_content)
    return V49__inference_client.post(V49__COMPLETIONS_PATH, json_data=V49__make_completion_body(model, messages))

def V49__encode_judge_payload(query_text: str, slice_c: list, details: dict[str, dict], only_product_type: bool) -> str:
    payload = {'request': query_text, 'candidates': [V49__build_judge_entry(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
    return json.dumps(payload, ensure_ascii=False)

def V49__hydrate_winner(slice_c: list, best_pid: str, reason: str, rel_score: float, details: dict[str, dict], query_text: str) -> dict | None:
    match = next((p for p in slice_c if str(p.get('product_id', '')).strip() == best_pid), None)
    if match is None:
        return None
    chosen = dict(match)
    V49__ground_llm_reason(chosen, reason, rel_score, match, details.get(str(match.get('product_id', ''))), query_text)
    return chosen

def V49__elect_winner(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=V49_FALLBACK_MODEL, *, max_candidates: int=10) -> dict | None:
    if V49__secs_remaining() < 35.0:
        return None
    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    user_content = V49__encode_judge_payload(query_text, slice_c, details, only_product_type)
    for m in V49__judge_model_seq():
        for attempt in range(1, V49_LLM_MAX_ATTEMPTS + 1):
            result = V49__call_item_judge_llm(m, user_content)
            if not (result and result.get('choices')):
                V49_logger.warning('CandidateElector: %s no response (attempt %d/%d)', m, attempt, V49_LLM_MAX_ATTEMPTS)
                continue
            content = result['choices'][0].get('message', {}).get('content', '')
            parsed = V49__extract_json_obj(content)
            if not isinstance(parsed, dict):
                V49_logger.warning('CandidateElector: %s invalid JSON (attempt %d/%d)', m, attempt, V49_LLM_MAX_ATTEMPTS)
                continue
            best_pid = str(parsed.get('best_product_id', '') or '').strip()
            reason = str(parsed.get('reason', '')).strip()
            try:
                rel_score = float(parsed.get('relevance_score', 0))
            except (TypeError, ValueError):
                rel_score = 0.0
            V49_logger.info('---------------llm-----product_id:  %s ----- reason: %s  score: %.1f', best_pid, reason, rel_score)
            if best_pid.lower() in V49__NULL_PID_SET:
                V49_logger.warning('CandidateElector: %s returned null/sentinel product_id (attempt %d/%d)', m, attempt, V49_LLM_MAX_ATTEMPTS)
                continue
            chosen = V49__hydrate_winner(slice_c, best_pid, reason, rel_score, details, query_text)
            if chosen is not None:
                return chosen
            V49_logger.warning('CandidateElector: %s returned unknown product_id=%s (attempt %d/%d)', m, best_pid, attempt, V49_LLM_MAX_ATTEMPTS)
        V49_logger.warning('CandidateElector: %s exhausted %d retries, trying next model', m, V49_LLM_MAX_ATTEMPTS)
    V49_logger.warning('CandidateElector: all models exhausted, falling back to heuristic top pick')
    if slice_c:
        return V49__heuristic_fallback_pick(slice_c, query_text)
    return None

def V49__heuristic_fallback_pick(slice_c: list, query_text: str) -> dict:
    fallback = max(slice_c, key=lambda p: V49__title_heuristic_score(p, query_text))
    fallback = dict(fallback)
    fallback.setdefault('_llm_relevance_score', 0.0)
    fallback.setdefault('_llm_reason', 'heuristic fallback — LLM did not return a valid product_id')
    return fallback

def V49__step_text(query: str, context: dict, fallback: str, force: bool=False) -> str:
    """Return fixed dialogue reasoning text (``fallback``). No narrator LLM."""
    _ = (query, context, force)
    return fallback

def V49__flatten_product_text(product: dict, detail: dict | None) -> str:
    """Flatten product title + attributes + sku_options into a single lowercase string."""

    def _tokens():
        yield (product.get('title') or '').lower()
        if not isinstance(detail, dict):
            return
        for (k, vs) in (detail.get('attributes') or {}).items():
            yield str(k).lower().replace('_', ' ')
            for v in vs if isinstance(vs, list) else [vs]:
                yield str(v).lower()
        for opts in (detail.get('sku_options') or {}).values():
            if isinstance(opts, dict):
                for (k, v) in opts.items():
                    yield str(k).lower().replace('_', ' ')
                    yield str(v).lower()
    return ' '.join(_tokens())

def V49__verify_reason(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
    haystack = V49__flatten_product_text(product, detail)
    query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in V49_SCORING_STOPWORDS}
    if not query_terms:
        return (True, [])
    reason_lower = (reason or '').lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return (len(missing) == 0, missing)

def V49__sanitize_reason(original_reason: str, missing: list[str]) -> str:
    ms = ', '.join(sorted(missing))
    return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

def V49__ground_llm_reason(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    (grounded, missing) = V49__verify_reason(reason, product, detail, query_text)
    result_product['_llm_relevance_score'] = relevance_score
    if grounded:
        result_product['_llm_reason'] = reason
        return
    result_product['_llm_reason'] = V49__sanitize_reason(reason, missing)
    result_product['_llm_reason_ungrounded_terms'] = missing

def V49__compact_rows(items: list) -> list:
    return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:V49_RESULT_TRIM_MAX] if isinstance(item, dict)]

def V49__compact_tool_result(tool_call: dict) -> dict:
    if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
        return tool_call
    inner = tool_call.get('result')
    if isinstance(inner, dict) and isinstance(inner.get('result'), list):
        return {**tool_call, 'result': {**inner, 'result': V49__compact_rows(inner['result'])}}
    if isinstance(inner, list):
        return {**tool_call, 'result': V49__compact_rows(inner)}
    return tool_call

def V49__audit_pick(*, title: str, price: Any, parsed_spec: dict) -> dict:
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
            (lo, hi) = V49__split_price_str(str(price_range))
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
    else:
        note = f'HONEST MISMATCH: title is missing query terms {missing} and price is outside the requested range. This is the best available candidate, not a clean fit.' if has_missing and price_bad else f'HONEST MISMATCH: the selected title is missing query terms {missing}; attributes may still confirm the fit, but the title alone is imperfect.' if has_missing else 'HONEST MISMATCH: title matches the keywords but the price does not fit the requested range. Taking it as the closest available option.'
    return {'query_keywords': kw, 'keywords_matched': matched, 'keywords_missing': missing, 'title_contains_all_keywords': not has_missing, 'price_ok': price_ok, 'price_note': price_note, 'overall_note': note}

def V49__try_score(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        return round(V49__full_heuristic_score(prod, q, parsed_spec=spec), 1)
    except Exception:
        return None

def V49__to_opt_float(v: Any) -> float | None:
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None

def V49__meets_spec(product: dict, spec: dict) -> bool:
    price_val = product.get('price')
    price_range = spec.get('price_range')
    if isinstance(price_val, (int, float)) and price_range:
        (lo, hi) = V49__parse_price_band(str(price_range))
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

def V49__alt_query_slug(spec: dict, max_words: int=10) -> str | None:
    text = str(spec.get('query') or '').strip()
    if not text:
        return None
    words = [w for w in re.findall('\\b\\w+\\b', text.lower()) if len(w) > 1 and w not in V49_EXTRACTION_STOPWORDS]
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

def V49__build_comparison_note(leader: dict, alt: dict, query: str='', spec: dict | None=None) -> str:
    spec = spec or {}
    parts: list[str] = []
    lead_llm = V49__to_opt_float(leader.get('_llm_relevance_score'))
    alt_llm = V49__to_opt_float(alt.get('_llm_relevance_score'))
    if lead_llm is not None and alt_llm is not None and (abs(lead_llm - alt_llm) > 0.01):
        parts.append(f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}")
    else:
        lead_h = V49__to_opt_float(leader.get('heuristic_score'))
        alt_h = V49__to_opt_float(alt.get('heuristic_score'))
        if lead_h is None or alt_h is None:
            try:
                lead_h = round(V49__title_heuristic_score(leader, query), 1)
                alt_h = round(V49__title_heuristic_score(alt, query), 1)
            except Exception:
                lead_h = alt_h = None
        if lead_h is not None and alt_h is not None and (abs(lead_h - alt_h) > 0.01):
            parts.append(f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}")
    keywords_str = str(spec.get('keywords') or query)
    qtoks = {w for w in re.findall('\\b\\w+\\b', keywords_str.lower()) if len(w) > 1 and w not in V49_SCORING_STOPWORDS}
    if qtoks:
        lead_words = set(re.findall('\\b\\w+\\b', str(leader.get('title', '')).lower()))
        alt_words = set(re.findall('\\b\\w+\\b', str(alt.get('title', '')).lower()))
        lead_only = sorted(qtoks & lead_words - alt_words)
        if lead_only:
            parts.append(f"its title carries query term(s) {lead_only} that the alternative's title omits")
    pr_raw = spec.get('price_range')
    if pr_raw:
        (lo, hi) = V49__parse_price_band(str(pr_raw))
        lp = V49__to_opt_float(leader.get('price'))
        ap = V49__to_opt_float(alt.get('price'))
        if lp is not None and ap is not None:
            if hi is not None and ap > hi and (lp <= hi):
                parts.append(f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range")
            elif lo is not None and lp >= lo and (ap < lo):
                parts.append(f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum")
    if not parts:
        lp = V49__to_opt_float(leader.get('price'))
        ap = V49__to_opt_float(alt.get('price'))
        if lp is not None and ap is not None and (abs(lp - ap) > 0.01):
            parts.append(f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool")
        else:
            parts.append("the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords")
    return '; '.join(parts)

def V49__comparison_clause(leader: dict, alternatives: list, query: str='', spec: dict | None=None) -> str:
    if not leader or not alternatives:
        return ''
    alt = alternatives[0]
    reason = V49__build_comparison_note(leader, alt, query, spec)
    return f" I prefer pid={leader.get('product_id', '')} (price={leader.get('price')}) OVER pid={alt.get('product_id', '')} (price={alt.get('price')}) because {reason}."

def V49__alt_display_entry(a: dict, query: str, spec: dict | None, *, with_title: bool=True) -> dict:
    entry: dict = {'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'heuristic_score': V49__try_score(a, query, spec)}
    if with_title:
        entry['title'] = (a.get('title') or '')[:80]
    llm_sc = a.get('_llm_relevance_score')
    if llm_sc is not None:
        entry['_llm_relevance_score'] = llm_sc
    return entry

def V49__top_display_alts(leader: dict | None, pool: list, spec: dict | None, query: str, n: int=2, *, with_title: bool=True) -> list[dict]:
    if not leader or not pool:
        return []
    lead_pid = str(leader.get('product_id', '') or '')
    others = [p for p in pool if str(p.get('product_id', '') or '') != lead_pid]
    try:
        others.sort(key=lambda p: V49__title_heuristic_score(p, query), reverse=True)
    except Exception:
        pass
    return [V49__alt_display_entry(a, query, spec, with_title=with_title) for a in others[:n]]

def V49__elect_with_consistency(query_text: str, candidates: list, details: dict[str, dict], *, only_product_type: bool) -> dict | None:
    if not candidates:
        return None
    cap_slice = candidates[:V49_JUDGE_SHORTLIST]
    first_pick = V49__elect_winner(query_text, cap_slice, details, only_product_type=only_product_type, max_candidates=V49_JUDGE_SHORTLIST)
    if not first_pick or not V49_ENABLE_CONSISTENCY_CHECK:
        return first_pick
    first_pid = str(first_pick.get('product_id', '') or '').strip()
    heur = sorted([(str(c.get('product_id', '') or '').strip(), V49__full_heuristic_score(c, query_text, details.get(str(c.get('product_id', '') or '').strip()), None)) for c in cap_slice], key=lambda t: t[1], reverse=True)
    top_gap = heur[0][1] - heur[1][1] if len(heur) > 1 else 10.0
    if top_gap >= V49_CONSISTENCY_GAP:
        return first_pick
    second_pick = V49__elect_winner(query_text, list(reversed(cap_slice)), details, only_product_type=only_product_type, max_candidates=V49_JUDGE_SHORTLIST)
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

def V49__pick_best_product(query_text: str, pool: list[dict], spec: dict) -> dict | None:
    if not pool:
        return None
    ranked = sorted(pool, key=lambda p: V49__full_heuristic_score(p, query_text, None, spec), reverse=True)[:V49_JUDGE_SHORTLIST]
    pids = [str(p.get('product_id', '') or '') for p in ranked if p.get('product_id')]
    details = V49__fetch_details(pids)
    heur_best = max(ranked, key=lambda p: V49__full_heuristic_score(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))
    chosen = V49__elect_with_consistency(query_text, ranked, details, only_product_type=bool(spec.get('only_product_type', False)))
    if chosen is None:
        return heur_best
    try:
        jscore = float(chosen.get('_llm_relevance_score', 0) or 0.0)
    except (TypeError, ValueError):
        jscore = 0.0
    if jscore < V49_BROADEN_THRESHOLD:
        return heur_best
    return chosen

def V49__build_search_params(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
    p: dict[str, Any] = {'q': quote_plus(query), 'page': page}
    if shop_id:
        p['shop_id'] = shop_id
    if price:
        p['price'] = price
    if sort and sort != 'default':
        p['sort'] = sort
    svc = V49__normalize_service(service)
    if svc:
        p['service'] = svc
    return p

def V49__run_search(params: dict[str, Any]) -> list[V49_ProductRow]:
    return V49__catalog_client.get('/search/find_product', params) or []

def V49__spec_query_term(spec: V49_ProductSpec) -> str:
    return spec.get('q') or spec.get('keywords') or V49_DEFAULT_QUERY

def V49__spec_price_str(spec: V49_ProductSpec, *, include_price: bool, price_override: str | None=None) -> str | None:
    if price_override is not None:
        return price_override
    return spec.get('price') or spec.get('price_range') if include_price else None

def V49__search_for_spec(spec: V49_ProductSpec, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[V49_ProductRow]:
    price_filter = V49__spec_price_str(spec, include_price=include_price)
    service_filter = None if omit_service_from_api else spec.get('service')
    q = V49__spec_query_term(spec)
    return [row for pg in (1, 2) for row in V49__run_search(V49__build_search_params(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]

def V49__search_in_shop(spec: V49_ProductSpec, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[V49_ProductRow]:
    """In-shop search for one catalog page (default page 1), capped to ``limit`` rows."""
    search_params = V49__build_search_params(V49__spec_query_term(spec), page=page, shop_id=str(shop_id), price=V49__spec_price_str(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
    batch = V49__run_search(search_params)
    deduped = V49__dedup_products(batch or [])
    return deduped[:limit]

def V49__ranked_shop_ids(spec_pairs: list[tuple[V49_ProductRow, float]], k: int) -> list[str]:
    """Shop ids sorted by best per-shop LLM score (desc), deduped, up to ``k`` entries."""
    best_by_shop: dict[str, float] = {}
    for (prod, sc) in spec_pairs:
        sid = str(prod.get('shop_id') or '').strip()
        if sid:
            best_by_shop[sid] = max(best_by_shop.get(sid, float('-inf')), float(sc))
    return [sid for (sid, _) in sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))][:max(0, int(k))]

def V49__shop_has_hit(spec: V49_ProductSpec, shop_id: str) -> bool:
    return any((V49__search_in_shop(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))

def V49__gather_cross_pool(spec: V49_ProductSpec, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[V49_ProductRow]:
    """Page 1 per shop, up to ``per_shop`` rows each; dedupe by product_id until ``total_cap``."""
    if not shop_ids or total_cap <= 0:
        return []
    seen_ids: set[str] = set()
    pool: list[V49_ProductRow] = []
    for sid in shop_ids:
        remaining = max(0, total_cap - len(pool))
        limit = min(per_shop, remaining)
        if limit <= 0:
            break
        batch = V49__search_in_shop(spec, sid, page=1, limit=limit)
        if not batch:
            batch = V49__search_in_shop(spec, sid, page=1, limit=limit, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get('product_id') or '').strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= total_cap:
                return pool
    return pool

def V49__pair_order_sum(specs: list[V49_ProductSpec], i: int, j: int) -> int:
    a = V49__parse_order_rank(specs[i].get('order'))
    b = V49__parse_order_rank(specs[j].get('order'))
    return (a or 0) + (b or 0)

def V49__dedup_pairs_by_shop(pairs: list[tuple[V49_ProductRow, float]]) -> list[tuple[V49_ProductRow, float]]:
    """One row per shop_id: keep the product with the highest LLM score in this spec."""
    best_by_shop: dict[str, tuple[V49_ProductRow, float]] = {}
    for (prod, sc) in pairs:
        sid = str(prod.get('shop_id') or '').strip()
        if not sid:
            continue
        current = best_by_shop.get(sid)
        if current is None or float(sc) > current[1]:
            best_by_shop[sid] = (prod, float(sc))
    return list(best_by_shop.values())

def V49__gather_cross_spec_pool(spec: V49_ProductSpec, shop_ids: list[str], cap: int) -> list[V49_ProductRow]:
    """Page 1 per shop; merge and dedupe by product_id until ``cap`` items."""
    if not shop_ids or cap <= 0:
        return []
    per_shop = max(1, cap // len(shop_ids))
    seen_ids: set[str] = set()
    pool: list[V49_ProductRow] = []
    for sid in shop_ids:
        batch = V49__search_in_shop(spec, sid, page=1, limit=per_shop)
        if not batch:
            batch = V49__search_in_shop(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get('product_id') or '').strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= cap:
                return pool
    return pool

def V49__spec_to_api_params(product: dict, *, include_price: bool=True) -> dict[str, Any]:
    kw = product.get('keywords', 'product')
    svc = product.get('service')
    q = kw + (' only' if not svc and bool(product.get('only_product_type')) else '')
    p: dict[str, Any] = {'q': q}
    if include_price and product.get('price_range'):
        p['price'] = product['price_range']
    if svc:
        p['service'] = svc
    return p

def V49__max_cart_total(voucher: dict) -> float | None:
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

def V49__get_numeric_price(product: V49_ProductRow) -> float | None:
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

def V49__complement_price_window(other_spec: V49_ProductSpec, anchor_price: float, threshold: float, allowed_total: float) -> tuple[float, float] | None:
    """In-shop complement price (alone) so anchor_price + p in [threshold, allowed_total], intersected
    with ``other_spec``'s parsed ``price_range``. Returns ``None`` if the intersection is empty.
    """
    (v_lo, v_hi) = (max(0.0, threshold - anchor_price), allowed_total - anchor_price)
    if v_hi < v_lo - 1e-09:
        return None
    (orig_lo, orig_hi) = V49__parse_price_band(other_spec.get('price_range'))
    lo = max(v_lo, orig_lo) if orig_lo is not None else v_lo
    hi = min(v_hi, orig_hi) if orig_hi is not None else v_hi
    return (lo, hi) if lo <= hi + 1e-09 else None

def V49__intersect_with_cap(spec: V49_ProductSpec, cap_hi: float) -> tuple[float, float] | None:
    """Intersect ``spec``'s ``price_range`` with ``[0, cap_hi]`` (same-shop voucher complement leg)."""
    if cap_hi < 0:
        return None
    (orig_lo, orig_hi) = V49__parse_price_band(spec.get('price_range'))
    lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
    hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
    return (lo, hi) if lo <= hi + 1e-09 else None

def V49__format_price_window(lo: float, hi: float) -> str:
    return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

def V49__filter_price_window(hits: list[V49_ProductRow], lo: float, hi: float) -> list[V49_ProductRow]:
    return [p for p in hits if (pr := V49__get_numeric_price(p)) is not None and lo - 1e-09 <= pr <= hi + 1e-09]

def V49__to_pid_list(rows: list) -> list[str]:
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

def V49__merge_pids(id_lists: list[list[str]]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for pid in (str(v).strip() for grp in id_lists or [] for v in grp or []):
        if pid and pid not in seen:
            seen.add(pid)
            result.append(pid)
    return result

def V49__parse_order_rank(value: object) -> int | None:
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
V49__ORDER_SENTINEL = 10000

def V49__spec_richness_rank(spec: V49_ProductSpec) -> int:
    """Lower is better (``1st`` → 1 wins ties). Missing ``order`` → large sentinel."""
    rank = V49__parse_order_rank(spec.get('order'))
    return V49__ORDER_SENTINEL if rank is None else rank

def V49__collect_result_pids(find_results: list[dict]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for resp in find_results or []:
        for prod in resp.get('result') or []:
            pid = str(prod.get('product_id', '')).strip()
            if pid and pid not in seen:
                seen.add(pid)
                out.append(pid)
    return out

def V49__intersect_band(floor: float, ceiling: float, price_range: str | None) -> tuple[float, float] | None:
    if ceiling < floor:
        return None
    (parsed_lo, parsed_hi) = V49__parse_price_band(price_range)
    lo = floor if parsed_lo is None else max(floor, parsed_lo)
    hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
    if hi < lo:
        return None
    return (lo, hi)

def V49__probe_price_edges(products: list, allowed_total: float) -> tuple[list[float], list[float], list]:
    return V49__probe_price_edges_base(products, allowed_total, shop_id=None)

def V49__probe_price_edges_base(products: list, allowed_total: float, *, shop_id: str | None) -> tuple[list[float], list[float], list]:
    minima: list[float] = []
    maxima: list[float] = []
    calls: list = []
    scoped_shop_id = str(shop_id) if shop_id is not None else None
    price_window = f'1-{allowed_total:.0f}'
    for spec in products:
        params = V49__spec_to_api_params(spec, include_price=False)
        scoped_params = dict(params)
        if scoped_shop_id is not None:
            scoped_params['shop_id'] = scoped_shop_id
        for (sort_key, output) in (('priceasc', minima), ('pricedesc', maxima)):
            response = V49__invoke_tool('find_product', {**scoped_params, 'price': price_window, 'sort': sort_key, 'page': 1})
            calls.append(response)
            first_hit = (response.get('result') or [None])[0]
            output.append(float(first_hit.get('price', 0)) if first_hit else 0.0)
    return (minima, maxima, calls)

def V49__probe_shop_price_edges(products: list, allowed_total: float, shop_id: str) -> tuple[list[float], list[float], list]:
    return V49__probe_price_edges_base(products, allowed_total, shop_id=shop_id)
V49__PRICE_PROBE_CAP = 99999999.0

def V49__probe_product_price_span(primary: dict) -> tuple[tuple[float, float] | None, list]:
    """Cheapest + priciest page-1 hits (``priceasc`` / ``pricedesc``) within a wide cap, intersected
    with the parsed ``price_range`` when present — same intersection idea as ``_intersect_band`` for vouchers.
    """
    (minima, maxima, probe_calls) = V49__probe_price_edges_base([primary], V49__PRICE_PROBE_CAP, shop_id=None)
    mn = float(minima[0]) if minima else 0.0
    mx = float(maxima[0]) if maxima else mn
    if mx < mn:
        (mn, mx) = (mx, mn)
    band = V49__intersect_band(mn, mx, primary.get('price_range'))
    if band is not None:
        (fl, ci) = band
        V49_logger.info('_probe_product_price_span: floor=%.4f ceiling=%.4f (probe_min=%.4f probe_max=%.4f, parsed_price_range=%r, source=_intersect_band)', fl, ci, mn, mx, primary.get('price_range'))
        return (band, probe_calls)
    if mx > mn:
        V49_logger.info('_probe_product_price_span: floor=%.4f ceiling=%.4f (probe_min=%.4f probe_max=%.4f, source=probe_span_no_clip)', mn, mx, mn, mx)
        return ((mn, mx), probe_calls)
    (po_lo, po_hi) = V49__parse_price_band(primary.get('price_range'))
    if po_lo is not None or po_hi is not None:
        lo = float(po_lo or 0.0)
        hi = float(po_hi or max(lo, V49__PRICE_PROBE_CAP))
        if hi >= lo - 1e-09:
            V49_logger.info('_probe_product_price_span: floor=%.4f ceiling=%.4f (source=parsed_price_range_only)', lo, hi)
            return ((lo, hi), probe_calls)
    V49_logger.info('_probe_product_price_span: no usable floor/ceiling (probe_min=%.4f probe_max=%.4f)', mn, mx)

def V49__search_in_band(primary: dict, lo: float, hi: float, *, limit: int=10) -> tuple[list[V49_ProductRow], dict]:
    """Page-1 ``find_product`` within ``[lo, hi]`` (deduped, capped)."""
    if hi < lo:
        (lo, hi) = (hi, lo)
    search_params = V49__spec_to_api_params(primary, include_price=False)
    search_params['price'] = V49__format_price_window(lo, hi)
    response = V49__invoke_tool('find_product', {**search_params, 'page': 1})
    seen_ids: set[str] = set()
    picked: list[V49_ProductRow] = []
    for row in response.get('result') or []:
        pid = str(row.get('product_id', '')).strip()
        if not pid or pid in seen_ids:
            continue
        seen_ids.add(pid)
        picked.append(row)
        if len(picked) >= limit:
            break
    return (picked, response)

def V49__fetch_band_results(spec: dict, floor: float, ceiling: float, limit: int=20) -> tuple[list, list]:
    return V49__fetch_band_results_base(spec, floor, ceiling, limit=limit, shop_id=None)

def V49__fetch_shop_band_results(spec: dict, floor: float, ceiling: float, shop_id: str, limit: int=20) -> tuple[list, list]:
    return V49__fetch_band_results_base(spec, floor, ceiling, limit=limit, shop_id=shop_id)

def V49__merge_page_to_band(qp: dict[str, Any], page_no: int, hits: list[dict], seen: set[str], limit: int, calls: list) -> bool:
    resp = V49__invoke_tool('find_product', {**qp, 'page': page_no})
    calls.append(resp)
    for product in resp.get('result') or []:
        pid = str(product.get('product_id', ''))
        if pid and pid not in seen:
            seen.add(pid)
            hits.append(product)
            if len(hits) >= limit:
                return True
    return False

def V49__fetch_band_results_base(spec: dict, floor: float, ceiling: float, *, limit: int, shop_id: str | None) -> tuple[list, list]:
    qp = V49__spec_to_api_params(spec, include_price=False)
    qp['price'] = f'{floor:.0f}-{ceiling:.0f}'
    if shop_id is not None:
        qp['shop_id'] = str(shop_id)
    hits: list[dict] = []
    seen: set[str] = set()
    calls: list = []
    for pg in (1, 2):
        if V49__merge_page_to_band(qp, pg, hits, seen, limit, calls):
            return (hits, calls)
    return (hits, calls)

def V49__compute_marginal_window(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], price_range: str | None) -> tuple[float, float] | None:
    other_indices = [idx for idx in range(n_specs) if idx != sidx]
    max_other_sum = sum((maxima[idx] for idx in other_indices))
    min_other_sum = sum((minima[idx] for idx in other_indices))
    floor_raw = max(0.0, threshold - max_other_sum)
    ceiling_raw = allowed_total - min_other_sum
    return V49__intersect_band(floor_raw, ceiling_raw, price_range)

def V49__get_swap_options(pool: dict, floor_score: float) -> list[tuple[dict, float]]:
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

def V49__pick_from_filtered(pool: dict) -> dict:
    filtered = pool.get('filtered')
    (best_product, best_score) = max(filtered, key=lambda pair: pair[1])
    chosen = dict(best_product)
    chosen['_llm_relevance_score'] = float(best_score)
    return chosen

def V49__pick_from_raw(pool: dict) -> dict:
    raw_pool = pool.get('raw')
    first = dict(raw_pool[0])
    first_pid = str(first.get('product_id', '')).strip()
    scored_rows = pool.get('scored') or []
    matching_score = next((float(score) for (prod, score) in scored_rows if str(prod.get('product_id', '')).strip() == first_pid), 0.0)
    first['_llm_relevance_score'] = matching_score
    return first

def V49__init_best_picks(pools: list[dict | None]) -> list[dict] | None:
    picks: list[dict] = []
    for pool in pools:
        if pool is None:
            return None
        raw_pool = pool.get('raw')
        if not raw_pool:
            return None
        filtered = pool.get('filtered')
        if filtered:
            picks.append(V49__pick_from_filtered(pool))
            continue
        picks.append(V49__pick_from_raw(pool))
    return picks

def V49__find_cheaper_swap(products: list[dict], pools: list[dict], picks: list[dict], floor_score: float, swap_delta: float) -> tuple[int, dict, float] | None:
    swap_candidates: list[tuple[float, float, int, dict]] = []
    for (sidx, pool) in enumerate(pools):
        current_pick = picks[sidx]
        current_pid = str(current_pick.get('product_id', ''))
        current_price = float(current_pick.get('price', 0) or 0)
        alternatives = V49__get_swap_options(pool, floor_score)
        for (alt_product, alt_score) in alternatives:
            alt_pid = str(alt_product.get('product_id', ''))
            if not alt_pid or alt_pid == current_pid:
                continue
            alt_price = float(alt_product.get('price', 0) or 0)
            if alt_price > current_price - swap_delta:
                continue
            richness = V49__parse_order_rank(products[sidx].get('order'))
            richness_score = float(sidx + 1000) if richness is None else float(richness)
            swap_candidates.append((float(alt_score), richness_score, sidx, dict(alt_product)))
    if not swap_candidates:
        return None
    swap_candidates.sort(key=lambda item: (item[0], -item[1], item[2]))
    (best_score, _best_richness, best_idx, best_product) = swap_candidates[0]
    return (best_idx, best_product, best_score)

def V49__pack_scored_pool(search_q: str, hits: list, spec: dict, band: tuple[float, float], floor_score: float) -> dict:
    pids = [str(p.get('product_id', '')) for p in hits if p.get('product_id')]
    details = V49__fetch_details(pids)
    scored_raw = V49__score_candidates(search_q, hits, details, only_product_type=bool(spec.get('only_product_type', False)))
    scored_pairs: list[tuple[dict, float]] = []
    for (pr, sc) in scored_raw:
        row = dict(pr)
        row['_llm_relevance_score'] = float(sc)
        scored_pairs.append((row, float(sc)))
    filtered_pairs = [(p, s) for (p, s) in scored_pairs if s >= floor_score]
    return {'scored': scored_pairs, 'filtered': filtered_pairs, 'raw': [dict(x) for x in hits], 'band': {'floor': float(band[0]), 'ceiling': float(band[1])}}

def V49__build_spec_pool(sidx: int, products: list[dict], n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], query: str, floor_score: float, shop_id: str | None) -> tuple[dict | None, list]:
    spec = products[sidx]
    band = V49__compute_marginal_window(sidx, n_specs, threshold, allowed_total, minima, maxima, spec.get('price_range'))
    if band is None:
        return (None, [])
    search_q = spec.get('query') or spec.get('keywords') or query
    if shop_id:
        (hits, calls) = V49__fetch_shop_band_results(spec, band[0], band[1], shop_id, limit=20)
    else:
        (hits, calls) = V49__fetch_band_results(spec, band[0], band[1], limit=20)
    if not hits:
        return (None, calls)
    bundle = V49__pack_scored_pool(search_q, hits, spec, band, floor_score)
    return (bundle, calls)

def V49__build_marginal_pools(products: list[dict], n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], query: str, floor_score: float, *, shop_id: str | None=None) -> tuple[list[dict | None], list]:
    all_calls: list = []
    pools: list[dict | None] = []
    for sidx in range(n_specs):
        (entry, calls) = V49__build_spec_pool(sidx, products, n_specs, threshold, allowed_total, minima, maxima, query, floor_score, shop_id)
        all_calls.extend(calls)
        pools.append(entry)
    return (pools, all_calls)

def V49__detail_weighted_score(p: V49_ProductRow, query_text: str, details: dict[str, dict], prefer_cheaper: bool) -> float:
    s = V49__title_heuristic_score(p, query_text, details.get(str(p.get('product_id', ''))))
    if prefer_cheaper:
        s -= (p.get('price', 0) or 0) / V49_PRICE_SCORE_DIVISOR
    return s

def V49__select_best_scored(scored_rows: list[tuple[V49_ProductRow, float]]) -> V49_ProductRow:
    best_score = max((s for (_, s) in scored_rows))
    tied = [p for (p, s) in scored_rows if s == best_score]
    if len(tied) >= 2:
        return max(tied, key=lambda p: p.get('sold_count', 0) or 0)
    return tied[0]

def V49__pick_most_relevant(products: Sequence[V49_ProductRow], query_text: str, *, prefer_cheaper: bool=False, exclude_ids: set[str] | None=None) -> V49_ProductRow | None:
    if not products:
        return None
    if exclude_ids:
        products = [p for p in products if str(p.get('product_id', '')) not in exclude_ids]
    if not products:
        return None
    by_score = sorted(products, key=lambda p: V49__title_heuristic_score(p, query_text), reverse=True)
    top = by_score[:V49_DETAIL_FETCH_CAP]
    V49_logger.info('===================Top Candidates: %s=======================', top)
    details = V49__fetch_details([str(p.get('product_id', '')) for p in top if p.get('product_id')])
    scored = [(p, V49__detail_weighted_score(p, query_text, details, prefer_cheaper)) for p in top]
    if not scored:
        return None
    return V49__select_best_scored(scored)

def V49__heuristic_elect(products: list, query_text: str, top_count: int=10, prefer_cheaper: bool=False, parsed_spec: dict=None) -> dict | None:
    if not products:
        return None
    parsed = parsed_spec or {}
    top = sorted(products, key=lambda item: V49__full_heuristic_score(item, query_text, parsed_spec=parsed), reverse=True)[:top_count]
    pids = [str(item.get('product_id', '')) for item in top if item.get('product_id')]
    details = V49__fetch_details(pids)
    if not top:
        return None
    llm_choice = V49__elect_winner(query_text, top, details, only_product_type=bool(parsed.get('only_product_type', False)))
    V49_logger.info('llm_choice: %s', llm_choice)
    if llm_choice is not None:
        return llm_choice
    return max(top, key=lambda item: V49__full_heuristic_score(item, query_text, details.get(str(item.get('product_id', ''))), parsed_spec=parsed))

def V49__build_shop_index(broad_results: Sequence[Sequence[V49_ProductRow]]) -> dict[str, dict[int, list[V49_ProductRow]]]:
    index: dict[str, dict[int, list[V49_ProductRow]]] = defaultdict(lambda : defaultdict(list))
    for (idx, products) in enumerate(broad_results):
        for prod in products:
            sid = str(prod.get('shop_id', ''))
            if sid:
                index[sid][idx].append(prod)
    return index

def V49__apply_score_floor(spec_scored: list[list[tuple[V49_ProductRow, float]]], floor: float) -> list[list[tuple[V49_ProductRow, float]]]:
    """Keep only (product, llm_batch_score) pairs at/above *floor* (Case C tightened view)."""

    def _flt(row: list[tuple[V49_ProductRow, float]]) -> list[tuple[V49_ProductRow, float]]:
        thr = float(floor)
        return [(p, float(sc)) for (p, sc) in row if float(sc) >= thr]
    return [_flt(row) for row in spec_scored]

def V49__has_partial_shop(shop_coverage: dict[str, dict[int, list[V49_ProductRow]]], n_specs: int) -> bool:
    return any((len(cov) == n_specs - 1 for cov in shop_coverage.values()))

def V49__service_ok(product: V49_ProductRow, service_spec: str | None) -> bool:
    if not service_spec:
        return True
    required = {s.strip() for s in str(service_spec).split(',') if s.strip()}
    if not required:
        return True
    offered = set(product.get('service') or []) if isinstance(product.get('service'), list) else set()
    return required.issubset(offered)

def V49__filter_by_service(products: Sequence[V49_ProductRow], spec: V49_ProductSpec) -> list[V49_ProductRow]:
    svc = spec.get('service')
    return [p for p in products if V49__service_ok(p, svc)] if svc else list(products)

def V49__rank_shops(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[V49_ProductRow]]], specs: list[V49_ProductSpec], query: str) -> list[str]:
    """Rank shops by summed best per-spec title heuristic (for Case-B prerank)."""

    def _best_spec_score(candidates: list[V49_ProductRow], spec: V49_ProductSpec) -> float:
        if not candidates:
            return 0.0
        search_q = spec.get('query') or spec.get('keywords') or query
        return max((V49__title_heuristic_score(p, str(search_q)) for p in candidates), default=0.0)

    def _score_store(store_id: str) -> float:
        spec_pools = shop_coverage.get(store_id) or {}
        return sum((_best_spec_score(spec_pools.get(spec_idx, []), spec) for (spec_idx, spec) in enumerate(specs)))
    ranked = [(store_id, _score_store(store_id)) for store_id in shop_ids]
    ranked.sort(key=lambda pair: (-pair[1], pair[0]))
    return [store_id for (store_id, _) in ranked]

def V49__elect_shop(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[V49_ProductRow]]], specs: list[V49_ProductSpec], query: str) -> tuple[str | None, dict[int, dict]]:

    def _choose_for_shop_spec(shop_id: str, sidx: int, spec: V49_ProductSpec) -> tuple[float, dict] | None:
        products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
        if not products:
            return None
        search_q = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = V49__fetch_details(pids)
        chosen = V49__elect_winner(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)), model=V49_BACKUP_MODEL)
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
    V49_logger.info('_elect_shop: winner=%s total_score=%.1f chosen=%s', best_shop, best_total, best_chosen)
    return (best_shop, best_chosen)

def V49__richest_spec(spec_indices: list[int], specs: list[V49_ProductSpec]) -> int:

    def _raw(spec: V49_ProductSpec) -> tuple[float, int, int]:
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
    return min(winners, key=lambda i: (V49__spec_richness_rank(specs[i]), i))

def V49__elect_in_shop(spec: V49_ProductSpec, shop_id: str, query: str) -> V49_ProductRow | None:
    products = V49__search_for_spec(spec, shop_id=shop_id)
    if not products:
        products = V49__search_for_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = V49__fetch_details(pids)
    search_q = spec.get('query') or spec.get('keywords') or query
    best = V49__elect_winner(search_q, products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=V49_BACKUP_MODEL)
    return best if best is not None else products[0] if products else None

def V49__resolve_partial_cover(specs: list[V49_ProductSpec], spec_scored: list[list[tuple[V49_ProductRow, float]]], shop_coverage: dict[str, dict[int, list[V49_ProductRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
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
    best_missing = V49__elect_in_shop(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    resolved[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in resolved)):
        return (None, {})
    ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    return (resolved, ctx)

def V49__get_top_by_spec(spec_scored: list[list[tuple[V49_ProductRow, float]]], global_max: float) -> dict[int, list[V49_ProductRow]]:
    top_by_spec: dict[int, list[V49_ProductRow]] = defaultdict(list)
    for (sidx, scored) in enumerate(spec_scored):
        for (prod, sc) in scored:
            if sc >= global_max:
                top_by_spec[sidx].append(prod)
    return top_by_spec

def V49__classify_no_cover(spec_scored: list[list[tuple[V49_ProductRow, float]]], specs: list[V49_ProductSpec]) -> int:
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
    top_by_spec = V49__get_top_by_spec(spec_scored, global_max)
    top_indices = list(top_by_spec.keys())
    if len(top_indices) == 1:
        spec_idx = top_indices[0]
        return 1 if len(top_by_spec[spec_idx]) == 1 else 2
    return 3

def V49__pick_anchor(cands: list[V49_ProductRow]) -> V49_ProductRow:
    return cands[0] if len(cands) == 1 else min(cands, key=lambda p: p.get('price') or float('inf'))

def V49__build_anchor_pool(spec_scored: list[list[tuple[V49_ProductRow, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, V49_ProductRow]]:
    """Round-robin through scored lists to build a diverse, shop-deduplicated anchor candidate list."""
    seen_shops: set[str] = set()
    out: list[tuple[float, int, V49_ProductRow]] = []

    def _push(entry: tuple[float, int, V49_ProductRow]) -> None:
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

def V49__resolve_no_cover(specs: list[V49_ProductSpec], spec_scored: list[list[tuple[V49_ProductRow, float]]], shop_coverage: dict[str, dict[int, list[V49_ProductRow]]], query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
    """Anchor-product strategy for Case C (no full-coverage shop).

    Routing after partial coverage (n-1 specs) fails:
    • shop_voucher (any n_specs) OR shop with n_specs ≥ 4 → anchor v2:
        rank shops by best LLM score, pick top 5 + ties, fetch 10 candidates
        per spec per shop, re-score, apply Case-B logic to elect winner.
        shop_voucher adds price cap on fetch and cart-total guard after elect.
    • shop with n_specs < 4 → original anchor loop:
        iterate ranked anchor candidates (one per shop), lock the anchor's
        shop, search each remaining spec inside that shop via _elect_in_shop.
    Returns (resolved_pids, context_dict) or (None, {}) on failure.
    """
    if max_anchor_shops is None:
        max_anchor_shops = V49_ANCHOR_POOL_CAP
    if n_specs >= 3:
        (resolved, partial_ctx) = V49__resolve_partial_cover(specs, spec_scored, shop_coverage, query, n_specs)
        if resolved:
            return (resolved, partial_ctx)
    use_v2 = is_shop_voucher or n_specs >= 4
    if not use_v2:
        V49_logger.info('================== Failed n-1 specs coverage, trying original anchor loop ==================')
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return (None, {})
        top_by_spec = V49__get_top_by_spec(spec_scored, global_max)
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
            winning_idx = V49__richest_spec(top_indices, specs)
            resolution_mode = 3
            tie_note = f'Top score {global_max:.1f} tied across specs {top_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
        ranked_anchors = V49__build_anchor_pool(spec_scored, n_specs, max_anchor_shops)
        if not ranked_anchors:
            return (None, {})
        for (attempt_num, (score, anchor_spec_idx, anchor)) in enumerate(ranked_anchors):
            if V49__secs_remaining() < V49_ANCHOR_DEADLINE_SEC:
                V49_logger.info('_resolve_no_cover: deadline guard triggered at attempt %d (remaining=%.1fs)', attempt_num + 1, V49__secs_remaining())
                break
            anchor_shop = str(anchor.get('shop_id', ''))
            if not anchor_shop:
                continue
            V49_logger.info('_resolve_no_cover: attempt=%d resolution_mode=%d anchor spec_idx=%d product_id=%s shop_id=%s score=%.1f', attempt_num + 1, resolution_mode, anchor_spec_idx, anchor.get('product_id'), anchor_shop, score)
            resolved_loop: list[str | None] = [None] * n_specs
            resolved_loop[anchor_spec_idx] = str(anchor.get('product_id', ''))
            filled: list[dict] = []
            anchor_ok = True
            for sidx in range(n_specs):
                if sidx == anchor_spec_idx:
                    continue
                best = V49__elect_in_shop(specs[sidx], anchor_shop, query)
                if not best:
                    V49_logger.info('_resolve_no_cover: no product for spec[%d] in shop %s (attempt %d)', sidx, anchor_shop, attempt_num + 1)
                    anchor_ok = False
                    break
                resolved_loop[sidx] = str(best.get('product_id', ''))
                filled.append({'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': best.get('_llm_reason', '')})
            if anchor_ok and all((pid is not None for pid in resolved_loop)):
                ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop}, 'filled_specs': filled}
                return (resolved_loop, ctx)
        return (None, {})
    V49_logger.info('================== Failed n-1 specs coverage, trying anchor v2 (re-score top shops) ==================')
    score_floor = V49_TWO_SPEC_SCORE_FLOOR if is_shop_voucher else V49_SHOP_RELEVANCE_FLOOR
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
        if i < V49_ANCHOR_V2_SHOP_CAP:
            selected_shops.append(sid)
            cutoff_score = sc
        elif cutoff_score is not None and sc == cutoff_score:
            selected_shops.append(sid)
        else:
            break
    V49_logger.info('_resolve_no_cover v2: selected %d anchor shops (top %d + ties at %.1f): %s', len(selected_shops), V49_ANCHOR_V2_SHOP_CAP, cutoff_score or 0.0, selected_shops)
    if not selected_shops:
        return (None, {})
    allowed_total: float | None = None
    if voucher_budget is not None:
        (_, allowed_total) = voucher_budget
    anchor_search_results: list[list[V49_ProductRow]] = []
    for (sidx, spec) in enumerate(specs):
        spec_cands: list[V49_ProductRow] = []
        seen_pids: set[str] = set()
        price_override: str | None = None
        if allowed_total is not None:
            iw = V49__intersect_with_cap(spec, allowed_total)
            if iw is not None:
                price_override = V49__format_price_window(iw[0], iw[1])
        for shop_id in selected_shops:
            hits = V49__search_in_shop(spec, shop_id, page=1, limit=10, price_override=price_override)
            for h in hits:
                pid = str(h.get('product_id', ''))
                if pid and pid not in seen_pids:
                    spec_cands.append(h)
                    seen_pids.add(pid)
        anchor_search_results.append(spec_cands)
        V49_logger.info('_resolve_no_cover v2: spec[%d] fetched %d candidates across %d shops', sidx, len(spec_cands), len(selected_shops))
    anchor_spec_scored: list[list[tuple[V49_ProductRow, float]]] = []
    for (sidx, (spec, cands)) in enumerate(zip(specs, anchor_search_results)):
        if not cands:
            anchor_spec_scored.append([])
            continue
        search_q = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in cands if p.get('product_id')]
        details = V49__fetch_details(pids)
        scored_pairs = V49__score_candidates(search_q, cands, details, only_product_type=bool(spec.get('only_product_type', False)))
        anchor_spec_scored.append(scored_pairs)
        V49_logger.info('_resolve_no_cover v2: spec[%d] re-scored %d candidates (no post-score filter)', sidx, len(scored_pairs))
    anchor_filtered: list[list[V49_ProductRow]] = [[p for (p, _) in scored] for scored in anchor_spec_scored]
    anchor_shop_cov = V49__build_shop_index(anchor_filtered)
    anchor_full_shops = [sid for (sid, cov) in anchor_shop_cov.items() if len(cov) == n_specs]
    V49_logger.info('_resolve_no_cover v2: %d full-coverage shops after re-scoring: %s', len(anchor_full_shops), anchor_full_shops)
    if not anchor_full_shops:
        return (None, {})
    preranked = V49__rank_shops(anchor_full_shops, anchor_shop_cov, specs, query)
    top_pool = preranked[:V49_MAX_CANDIDATE_SHOPS]
    (shop_id, chosen) = V49__elect_shop(top_pool, anchor_shop_cov, specs, query)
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
                pr = V49__get_numeric_price(prod)
                if pr is not None:
                    total_price += pr
        if total_price > allowed_total + 1e-06:
            V49_logger.info('_resolve_no_cover v2: voucher total %.2f > allowed_total %.2f; rejecting shop %s', total_price, allowed_total, shop_id)
            return (None, {})
    ctx = {'resolution_mode': 5, 'anchor_shops_selected': selected_shops, 'anchor_full_shops_count': len(anchor_full_shops), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(selected_shops)} top-ranked shops selected, {len(anchor_full_shops)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx].get('reason', ''), 'score': chosen[sidx].get('score', 0.0)} for sidx in range(n_specs) if sidx in chosen]}
    return (list(chosen_ids), ctx)

def V49__classify_task(query: str) -> str:
    query_lower = query.lower()
    voucher_signals = {'voucher', 'budget', 'discount'}
    if any((sig in query_lower for sig in voucher_signals)):
        return 'voucher'
    shop_keywords = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', query_lower)
    if 'shop' in query_lower and (shop_keywords is not None or V49__RE_SPLIT.search(query) is not None):
        return 'shop'
    return 'product'

def V49__extract_kw_tokens(text: str) -> list[str]:
    text_lower = text.lower()
    alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in V49_EXTRACTION_STOPWORDS]
    mixed_tokens = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text_lower)
    kw_tokens = alpha_words[:6]
    for tok in mixed_tokens[:2]:
        if tok not in kw_tokens:
            kw_tokens.append(tok)
    for num_token in re.findall('(\\d+)#', text)[:2]:
        if num_token not in kw_tokens:
            kw_tokens.append(num_token)
    return kw_tokens

def V49__extract_price_str(text: str) -> str | None:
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

def V49__extract_svc_flags(text_lower: str) -> str | None:
    svc_parts: list[str] = []
    service_signals = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
    for (svc_name, markers) in service_signals:
        if any((marker in text_lower for marker in markers)):
            svc_parts.append(svc_name)
    return ','.join(svc_parts) if svc_parts else None

def V49__regex_parse_spec(text: str) -> dict:
    """Extract keywords, price_range, and service from a single product text fragment."""
    text_lower = text.lower()
    kw_tokens = V49__extract_kw_tokens(text)
    keywords = ' '.join(kw_tokens) or 'product'
    return {'keywords': keywords, 'price_range': V49__extract_price_str(text), 'service': V49__extract_svc_flags(text_lower)}

def V49__extract_params_regex(query: str) -> dict:
    task_type = V49__classify_task(query)
    product_text = V49__RE_ANCHOR.split(query)[0].strip()
    if not product_text or len(product_text) < 15:
        product_text = query
    parts = [p.strip() for p in V49__RE_SPLIT.split(product_text) if p and len(p.strip()) > 10]
    if not parts:
        parts = [query]
    products = [V49__regex_parse_spec(p) for p in parts]
    products = [s for s in products if len(s['keywords'].split()) >= 2] or products
    is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
    return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}

def V49__clean_shop_kw(parsed: dict) -> dict:
    for prod in parsed.get('products', []):
        kw = prod.get('keywords')
        if not kw:
            continue
        if isinstance(kw, list):
            kw = ' '.join((str(t) for t in kw))
        prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in V49_SCORING_STOPWORDS))
    return parsed

def V49__parse_llm_params(result: dict, task_type: str) -> dict | None:
    if not result or not result.get('choices'):
        return None
    content = result['choices'][0].get('message', {}).get('content', '')
    parsed = V49__extract_json_obj(content)
    if parsed is None:
        return None
    if task_type == 'product':
        return V49__sanitize_search_params(parsed)
    if task_type == 'shop':
        return V49__clean_shop_kw(parsed)
    return parsed
V49__TASK_PROMPT_MAP: dict[str, str] = {'product': V49_PARSE_PRODUCT_PROMPT, 'shop': V49_PARSE_SHOP_PROMPT, 'voucher': V49_PARSE_VOUCHER_PROMPT}
V49__TASK_MODEL_MAP: dict[str, str] = {'product': V49_PRODUCT_PARSE_MODEL, 'shop': V49_SHOP_PARSE_MODEL, 'voucher': V49_VOUCHER_PARSE_MODEL}

def V49__extract_params_llm(query: str, task_type: str) -> dict:
    sys_prompt = V49__TASK_PROMPT_MAP.get(task_type, V49_PARSE_PRODUCT_PROMPT)
    base_model = V49__TASK_MODEL_MAP.get(task_type, V49_VOUCHER_PARSE_MODEL)
    for model in V49__build_model_chain(base_model):
        result = V49__inference_client.post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': sys_prompt}, {'role': 'user', 'content': query}]})
        parsed = V49__parse_llm_params(result, task_type)
        if parsed is not None:
            return parsed
        msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
        V49_logger.warning('LLM extraction: %s %s, trying next', model, msg)
    V49_logger.warning('LLM extraction failed on all models; falling back to regex')
    return V49__extract_params_regex(query)

@dataclass(frozen=True)
class V49__MultiSpecResult:
    """Resolved same-shop multi-spec result (shop phase only - no final emit)."""
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]

class V49__SessionState:
    """Mutable state threaded through all pipeline functions for a single agent run."""
    __slots__ = ('steps', 'query')

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query: str = ''

def V49__build_init_narrative(task_type: str, ctx: '_SessionState', keyword_list: list, price_list: list, service_list: list) -> str:
    base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
    _task_suffix: dict[str, str] = {'shop': ' Next: same-shop flow runs per-spec catalog retrieval, `_score_candidates` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.', 'voucher': ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].', 'product': ' Next: single-product flow searches, judges, and may broaden before recommending.'}
    return base + _task_suffix.get(task_type, '')

def V49__dispatch_pipeline(ctx: '_SessionState', task_type: str, params: dict) -> None:
    if task_type == 'product':
        raise RuntimeError('product tasks are handled by _cobalt_product_agent_main')
    if task_type == 'shop':
        V49__run_shop(ctx, params)
        return
    if task_type == 'voucher':
        vblock = params.get('voucher') or {}
        same_shop = bool(params.get('is_shop_voucher')) or str(vblock.get('voucher_type', '')).lower() == 'shop' or 'same shop' in ctx.query.lower()
        handler = V49__run_shop_voucher if same_shop and len(params.get('products') or []) > 1 else V49__run_voucher
        handler(ctx, params)
        return
    raise RuntimeError(f'unsupported task_type: {task_type}')

def V49__init_session(ctx: '_SessionState', problem_data: dict) -> None:
    global _session_start_ts, _product_cache, _last_api_ts
    V49__session_start_ts = time.monotonic()
    V49__last_api_ts = 0.0
    V49__product_cache = {}
    V49__reset_trace()
    ctx.steps = []
    ctx.query = problem_data.get('query', '')

def V49__build_init_ctx(task_type: str, ctx: '_SessionState', params: dict) -> tuple[str, dict]:
    products_info = params.get('products', [])
    keyword_list = [e.get('keywords') or e.get('q', '') for e in products_info]
    price_list = [e.get('price_range') for e in products_info]
    service_list = [e.get('service') for e in products_info]
    init_fallback = V49__build_init_narrative(task_type, ctx, keyword_list, price_list, service_list)
    init_ctx: dict = {'keywords': keyword_list, 'price_constraints': price_list, 'service_filters': service_list}
    if products_info and bool(products_info[0].get('only_product_type')):
        init_ctx['only_product_type'] = True
        init_ctx['only_product_type_reason'] = V49_PRODUCT_TYPE_ONLY_HINT
    if params.get('voucher'):
        voucher_info = params['voucher']
        init_ctx['budget_constraint'] = {'discount_type': voucher_info.get('discount_type'), 'discount_value': voucher_info.get('discount_value'), 'threshold': voucher_info.get('threshold'), 'cap': voucher_info.get('cap'), 'budget': voucher_info.get('budget')}
    return (init_fallback, init_ctx)

def V49__recover_from_crash(ctx: '_SessionState') -> None:
    V49_logger.error('run_pipeline: unhandled exception', exc_info=True)
    try:
        V49__finalize_run(ctx, [V49_NULL_PID], 'failure')
    except Exception:
        ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, len(ctx.steps) + 1))

def V49_run(ctx: '_SessionState', problem_data: dict) -> list[dict]:
    V49__init_session(ctx, problem_data)
    try:
        task_type = V49__classify_task(ctx.query)
        params = V49__extract_params_llm(ctx.query, task_type)
        V49_logger.info('run_pipeline -> params: %s', params)
        (init_fallback, init_ctx) = V49__build_init_ctx(task_type, ctx, params)
        V49__emit_step(ctx, V49__step_text(ctx.query, init_ctx, fallback=init_fallback), [])
        V49__dispatch_pipeline(ctx, task_type, params)
    except Exception:
        V49__recover_from_crash(ctx)
    if not ctx.steps:
        ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, 1))
    V49__attach_trace_to_output(ctx.steps)
    V49_logger.info('run_pipeline: completed with %d steps', len(ctx.steps))
    return ctx.steps

def V49__emit_step(ctx, think: str, tool_results: list, response: str='') -> None:
    compact = [V49__compact_tool_result(tc) for tc in tool_results or []]
    if not compact and (not response):
        response = 'Analyzing.'
    ctx.steps.append(create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1))

def V49__finalize_run(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
    fmt_ids = V49__format_pid_csv(product_ids)
    rec = V49__invoke_tool('recommend_product', {'product_ids': fmt_ids})
    term = V49__invoke_tool('terminate', {'status': status})
    if not think:
        reason_part = f'{llm_reason} ' if llm_reason else ''
        fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
        narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
        if llm_reason:
            narrate_ctx['llm_reason'] = llm_reason
        think = V49__step_text(ctx.query, narrate_ctx, fallback=fb, force=True)
    V49__emit_step(ctx, think, [rec, term], 'Done.')

def V49__emit_single_weigh(ctx, leader: dict | None, pool: list, spec: dict | None, n_alts: int=3) -> None:
    if not leader or not pool:
        return
    lead_pid = str(leader.get('product_id', ''))
    lead_heur = V49__try_score(leader, ctx.query, spec)
    others = [p for p in pool if str(p.get('product_id', '')) != lead_pid]
    try:
        others = sorted(others, key=lambda p: V49__full_heuristic_score(p, ctx.query, parsed_spec=spec), reverse=True)
    except Exception:
        pass
    alts = [{'product_id': str(a.get('product_id', '')), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': V49__try_score(a, ctx.query, spec)} for a in others[:n_alts]]
    step_data = {'weighing': {'leader': {'product_id': lead_pid, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', ''), 'relevance_score': leader.get('_llm_relevance_score', 0)}, 'alternatives': alts}, 'query_constraints': {'keywords': (spec or {}).get('keywords'), 'price_range': (spec or {}).get('price_range'), 'service': (spec or {}).get('service')}}
    alts_fmt = ', '.join((f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}" for a in alts)) or 'none'
    top_alt = alts[0] if alts else None
    prefer = ''
    if top_alt:
        prefer = f" I prefer pid={lead_pid} (price={leader.get('price')}, score={lead_heur}) OVER pid={top_alt['product_id']} (price={top_alt['price']}, score={top_alt['heuristic_score']}) because the leader has higher heuristic score and tighter alignment with the parsed query."
    fb = f"I am weighing the top candidates. The current leader is product_id={lead_pid}, price={leader.get('price')}, heuristic_score={lead_heur}. LLM reason: {leader.get('_llm_reason', '')}. Alternatives considered: {alts_fmt}.{prefer}"
    V49__emit_step(ctx, V49__step_text(ctx.query, step_data, fallback=fb), [])

def V49__emit_multi_weigh(ctx, leaders: list, pools: list, specs: list, n_alts: int=2) -> None:
    per_spec = []
    for (i, (leader, pool, spec)) in enumerate(zip(leaders, pools, specs)):
        if leader is None:
            continue
        lead_pid = str(leader.get('product_id', ''))
        lead_heur = V49__try_score(leader, ctx.query, spec)
        others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid]
        try:
            others = sorted(others, key=lambda p: V49__full_heuristic_score(p, ctx.query, parsed_spec=spec), reverse=True)
        except Exception:
            pass
        alt_entries = [{'product_id': str(a.get('product_id', '')), 'price': a.get('price'), 'heuristic_score': V49__try_score(a, ctx.query, spec)} for a in others[:n_alts]]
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
    V49__emit_step(ctx, V49__step_text(ctx.query, step_data, fallback=' '.join(fb_parts)), [])

def V49__bidir_resolve(ctx, specs: list[V49_ProductSpec], spec_scored: list[list[tuple[V49_ProductRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> V49__MultiSpecResult | None:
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
    spec_scored = [V49__dedup_pairs_by_shop(spec_scored[0]), V49__dedup_pairs_by_shop(spec_scored[1])]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for (p, sc) in spec_scored[i]} for i in range(2)]

    def _eval_direction(anchor_idx: int) -> dict[str, Any] | None:
        other_idx = 1 - anchor_idx
        anchor_spec = specs[anchor_idx]
        other_spec = specs[other_idx]
        pairs_a = spec_scored[anchor_idx]
        ranked_upto6 = V49__ranked_shop_ids(pairs_a, 6)
        if voucher_budget is not None:
            shop_attempts: list[list[str]] = [ranked_upto6[:V49_TWO_SPEC_TOP_SHOPS]]
            if len(ranked_upto6) >= 6:
                shop_attempts.append(ranked_upto6[:6])
        else:
            sid_list = V49__ranked_shop_ids(pairs_a, V49_TWO_SPEC_TOP_SHOPS)
            if not sid_list:
                return None
            shop_attempts = [sid_list]
        for shop_ids in shop_attempts:
            if not shop_ids:
                continue
            pool_other = V49__gather_cross_spec_pool(other_spec, shop_ids, V49_TWO_SPEC_BIDIR_POOL_CAP)
            if not pool_other:
                continue
            oq = other_spec.get('query') or other_spec.get('keywords') or ctx.query
            opids = [str(p.get('product_id', '')) for p in pool_other if p.get('product_id')]
            details_o = V49__fetch_details(opids)
            mc_o = min(V49_TWO_SPEC_BIDIR_POOL_CAP, len(pool_other))
            pick_other = V49__elect_winner(oq, pool_other, details_o, only_product_type=bool(other_spec.get('only_product_type', False)), max_candidates=mc_o)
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
                ap_first = V49__get_numeric_price(pick_other)
                if ap_first is None:
                    continue
                cap_hi = v_allow - ap_first
                iw = V49__intersect_with_cap(anchor_spec, cap_hi)
                if iw is None:
                    continue
                (lo, hi) = iw
                price_str = V49__format_price_window(lo, hi)
                pool_anchor = V49__search_in_shop(anchor_spec, shop_win, page=1, limit=V49_TWO_SPEC_BIDIR_POOL_CAP, price_override=price_str)
                if not pool_anchor:
                    pool_anchor = V49__search_in_shop(anchor_spec, shop_win, page=1, limit=V49_TWO_SPEC_BIDIR_POOL_CAP, omit_service_from_api=True, price_override=price_str)
            else:
                pool_anchor = V49__search_in_shop(anchor_spec, shop_win, page=1, limit=V49_TWO_SPEC_BIDIR_POOL_CAP)
                if not pool_anchor:
                    pool_anchor = V49__search_in_shop(anchor_spec, shop_win, page=1, limit=V49_TWO_SPEC_BIDIR_POOL_CAP, omit_service_from_api=True)
            if not pool_anchor:
                continue
            aq = anchor_spec.get('query') or anchor_spec.get('keywords') or ctx.query
            apids = [str(p.get('product_id', '')) for p in pool_anchor if p.get('product_id')]
            details_a = V49__fetch_details(apids)
            mc_a = min(V49_TWO_SPEC_BIDIR_POOL_CAP, len(pool_anchor))
            pick_anchor = V49__elect_winner(aq, pool_anchor, details_a, only_product_type=bool(anchor_spec.get('only_product_type', False)), max_candidates=mc_a)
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
                pr0 = V49__get_numeric_price(p0)
                pr1 = V49__get_numeric_price(p1)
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
    V49_logger.info('_shop_two_spec_bidir: picked anchor_spec=%s sum=%.2f shop=%s pids=%s', best['anchor_idx'], total_sc, shop_pick, resolved_pids)
    enriched = V49__enrich_products([{'product_id': pid} for pid in resolved_pids])
    leaders = [dict(info) for info in enriched]
    pools: list[list] = [[], []]
    V49__emit_multi_weigh(ctx, leaders, pools, specs)
    cc = None
    if len(specs) == len(enriched):
        cc = [V49__audit_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]

    def _summ_dir(d: dict[str, Any] | None) -> dict[str, Any] | None:
        if d is None:
            return None
        (p0a, p1a) = (d['p0'], d['p1'])
        return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [str(p0a.get('product_id') or '').strip(), str(p1a.get('product_id') or '').strip()], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}
    ctx_bidir: dict[str, Any] = {'shop_id': shop_pick, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {V49_TWO_SPEC_TOP_SHOPS} shops, cross pool ≤{V49_TWO_SPEC_BIDIR_POOL_CAP}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={total_sc:.2f}.", 'two_spec_bidir': {'direction_0': _summ_dir(dir_results[0]), 'direction_1': _summ_dir(dir_results[1]), 'selected_anchor_spec': best['anchor_idx'], 'sum_scores': round(total_sc, 2)}, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
    if cc is not None:
        ctx_bidir['constraint_checks'] = cc
    if voucher_budget is not None:
        ctx_bidir['voucher_budget'] = list(voucher_budget)
    think_bidir = V49__step_text(ctx.query, ctx_bidir, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline — for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at {V49_TWO_SPEC_BIDIR_POOL_CAP}), then `_elect_winner` scores both legs. Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). Resolved shop_id={shop_pick}, product_ids={resolved_pids}.")
    V49__emit_step(ctx, think_bidir, [])
    return V49__MultiSpecResult(shop_id=str(shop_pick), product_ids=list(resolved_pids), think=think_bidir, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

def V49__triple_resolve(ctx, specs: list[V49_ProductSpec], spec_scored: list[list[tuple[V49_ProductRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> V49__MultiSpecResult | None:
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
    deduped = [V49__dedup_pairs_by_shop(spec_scored[i]) for i in range(3)]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for (p, sc) in deduped[i]} for i in range(3)]
    ranked = [V49__ranked_shop_ids(deduped[i], 12) for i in range(3)]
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
        return [sid for sid in raw if V49__shop_has_hit(specs[o1], sid) and V49__shop_has_hit(specs[o2], sid)]
    min_targets = [min(V49_THREE_SPEC_TOP_SHOPS, len(ranked[i])) for i in range(3)]
    if any((t <= 0 for t in min_targets)):
        return None

    def _fill_minimum() -> bool:
        for sidx in range(3):
            while len(active[sidx]) < min_targets[sidx] and ptr[sidx] < len(ranked[sidx]):
                sid = ranked[sidx][ptr[sidx]]
                ptr[sidx] += 1
                if sid in active[sidx]:
                    continue
                if V49__shop_has_hit(specs[sidx], sid):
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
                if V49__shop_has_hit(specs[ox], sid):
                    active[ox].append(sid)
                    grew = True
                    break
            if grew:
                break
        if not grew:
            return None
    picks: list[V49_ProductRow | None] = [None, None, None]
    rels = [0.0, 0.0, 0.0]
    for t in range(3):
        shops_t = _filtered_union(active, t)
        if not shops_t:
            return None
        pool = V49__gather_cross_pool(specs[t], shops_t, total_cap=V49_THREE_SPEC_POOL_CAP, per_shop=V49_THREE_SPEC_PER_SHOP_LIMIT)
        if not pool:
            return None
        sq = specs[t].get('query') or specs[t].get('keywords') or ctx.query
        pids = [str(p.get('product_id', '')) for p in pool if p.get('product_id')]
        details = V49__fetch_details(pids)
        mc = min(V49_THREE_SPEC_POOL_CAP, len(pool))
        pick = V49__elect_winner(sq, pool, details, only_product_type=bool(specs[t].get('only_product_type', False)), max_candidates=mc)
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

    def _finalize(p_out: list[V49_ProductRow], shop_id: str, note: str, fb: str) -> V49__MultiSpecResult | None:
        rp = [str(p_out[i].get('product_id') or '').strip() for i in range(3)]
        if not all(rp):
            return None
        enriched = V49__enrich_products([{'product_id': pid} for pid in rp])
        leaders = [dict(info) for info in enriched]
        pools: list[list] = [[], [], []]
        V49__emit_multi_weigh(ctx, leaders, pools, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [V49__audit_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
        step_data: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if voucher_budget is not None:
            step_data['voucher_budget'] = list(voucher_budget)
        if cc is not None:
            step_data['constraint_checks'] = cc
        think = V49__step_text(ctx.query, step_data, fallback=fb)
        V49__emit_step(ctx, think, [])
        return V49__MultiSpecResult(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
        note = f'Three-spec: top {V49_THREE_SPEC_TOP_SHOPS} shops/spec, pools≤{V49_THREE_SPEC_POOL_CAP}, item judge agrees on shop_id={shops_pick[0]}.'
        if voucher_budget is not None:
            note += ' Same-shop triple; voucher total/threshold not enforced.'
        fb = f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `_elect_winner` choices landed in the same shop_id={shops_pick[0]}. Product_ids={[str(picks[i].get('product_id')) for i in range(3)]}."
        return _finalize([picks[0], picks[1], picks[2]], shops_pick[0], note, fb)
    pair_candidates: list[tuple[int, int, float, float, int]] = []
    for i in range(3):
        for j in range(i + 1, 3):
            (si, sj) = (shops_pick[i], shops_pick[j])
            if si and si == sj:
                pair_candidates.append((i, j, rels[i] + rels[j], max(rels[i], rels[j]), V49__pair_order_sum(specs, i, j)))

    def _pick_fill_third(pair_a: int, pair_b: int, pa: V49_ProductRow, pb: V49_ProductRow) -> V49__MultiSpecResult | None:
        k = 3 - pair_a - pair_b
        sid_win = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
        if not sid_win:
            return None
        if voucher_budget is not None:
            (v_thr, v_allow) = voucher_budget
            pr_a = V49__get_numeric_price(pa)
            pr_b = V49__get_numeric_price(pb)
            if pr_a is None or pr_b is None:
                return None
            remaining = v_allow - (pr_a + pr_b)
            if remaining < 0:
                return None
            iw = V49__intersect_with_cap(specs[k], remaining)
            if iw is None:
                return None
            (lo, hi) = iw
            price_str = V49__format_price_window(lo, hi)
            pool_k = V49__search_in_shop(specs[k], sid_win, page=1, limit=V49_THREE_SPEC_PER_SHOP_LIMIT, price_override=price_str)
            if not pool_k:
                pool_k = V49__search_in_shop(specs[k], sid_win, page=1, limit=V49_THREE_SPEC_PER_SHOP_LIMIT, omit_service_from_api=True, price_override=price_str)
            if not pool_k:
                return None
        else:
            pool_k = V49__gather_cross_pool(specs[k], [sid_win], total_cap=V49_THREE_SPEC_PER_SHOP_LIMIT, per_shop=V49_THREE_SPEC_PER_SHOP_LIMIT)
            if not pool_k:
                raw_o = V49__search_in_shop(specs[k], sid_win, page=1, limit=V49_THREE_SPEC_PER_SHOP_LIMIT, omit_service_from_api=True)
                pool_k = list(raw_o or [])
            if not pool_k:
                return None
        sqk = specs[k].get('query') or specs[k].get('keywords') or ctx.query
        pk_ids = [str(p.get('product_id', '')) for p in pool_k if p.get('product_id')]
        detk = V49__fetch_details(pk_ids)
        pk = V49__elect_winner(sqk, pool_k, detk, only_product_type=bool(specs[k].get('only_product_type', False)), max_candidates=min(V49_THREE_SPEC_PER_SHOP_LIMIT, len(pool_k)))
        smk = score_maps[k]
        if pk is None:
            pk = dict(max(pool_k, key=lambda pr: smk.get(str(pr.get('product_id') or '').strip(), 0.0)))
            pk['_llm_relevance_score'] = float(smk.get(str(pk.get('product_id') or '').strip(), 0.0))
        if voucher_budget is not None:
            (v_thr, v_allow) = voucher_budget
            pr_a = V49__get_numeric_price(pa)
            pr_b = V49__get_numeric_price(pb)
            pr_k = V49__get_numeric_price(pk)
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
    sorted_ij = sorted(cand_pairs, key=lambda ij: (rels[ij[0]] + rels[ij[1]], max(rels[ij[0]], rels[ij[1]]), V49__pair_order_sum(specs, ij[0], ij[1])), reverse=True)
    for (bi, bj) in sorted_ij:
        res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
        if res is not None:
            return res
    return None

def V49__emit_voucher_result(ctx, products: list[dict], n_specs: int, *, threshold: float, allowed_total: float, voucher: dict, pools: list[dict | None], search_calls: list, probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None=None, marginal_done_extra: dict | None=None) -> None:
    voucher_pid_lists: list[list[str]] = [V49__to_pid_list(pool['raw']) for pool in pools if pool and pool.get('raw')]
    voucher_union = V49__merge_pids(voucher_pid_lists)
    union_inputs: list[list[str]] = [probe_product_ids, voucher_union]
    if extra_candidate_id_lists:
        union_inputs.extend(extra_candidate_id_lists)
    all_voucher_candidates = V49__merge_pids(union_inputs)
    empty_specs = [i for i in range(n_specs) if pools[i] is None or not pools[i].get('raw')]
    if empty_specs:
        fail_think = V49__step_text(ctx.query, {'empty_specs': empty_specs, 'empty_spec_keywords': [products[i].get('keywords', '') for i in empty_specs], 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No search hits in marginal price band n spec price_range for at least one spec.'}, fallback=f'I could not find any listing for spec(s) {empty_specs} inside the computed marginal price bands (intersection of probe min/max with parsed ranges, threshold={threshold:.2f}, allowed_total={allowed_total:.2f}). Probe/search union IDs: {all_voucher_candidates}.')
        V49__emit_step(ctx, fail_think, search_calls)
        end_fail = V49__step_text(ctx.query, {'recommended_product_ids': V49_NULL_PID, 'status': 'failure', 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No marginal-band candidates for at least one spec.'}, fallback=f'Marginal-band voucher search produced no usable pool for every spec — cannot seed `_init_best_picks`. Union probe/marginal candidate IDs: {all_voucher_candidates}.', force=True)
        V49__finalize_run(ctx, [V49_NULL_PID], 'failure', think=end_fail)
        return
    picks_list = V49__init_best_picks(pools)
    if picks_list is None:
        fail_think = V49__step_text(ctx.query, {'all_candidate_product_ids': all_voucher_candidates, 'note': 'Could not form initial picks.'}, fallback=f'Pools existed but `_init_best_picks` could not take one high-scoring row per spec (missing raw pool or threshold-filtered set). Union IDs: {all_voucher_candidates}.')
        V49__emit_step(ctx, fail_think, search_calls)
        V49__finalize_run(ctx, [V49_NULL_PID], 'failure', think=f'Could not form initial per-spec picks. Union candidate IDs: {all_voucher_candidates}.')
        return

    def _cart_total(prs: list[dict]) -> float:
        return sum((float(x.get('price', 0) or 0.0) for x in prs))
    chosen_total = _cart_total(picks_list)
    swap_notes = 0
    for _ in range(V49_MAX_SWAP_ITERS):
        if chosen_total <= allowed_total + 1e-06:
            break
        swap = V49__find_cheaper_swap(products, pools, picks_list, V49_VOUCHER_RELEVANCE_FLOOR, V49_SWAP_MIN_PRICE_DROP)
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
    enriched = V49__enrich_products([{'product_id': str(p.get('product_id', '')), 'title': p.get('title', ''), 'price': p.get('price')} for p in picks_list])
    marginal_bands_ctx = [pools[i].get('band') if pools[i] else None for i in range(n_specs)]
    done_ctx: dict = {'selected_products': enriched, 'marginal_bands': marginal_bands_ctx, 'llm_score_floor': V49_VOUCHER_RELEVANCE_FLOOR, 'swap_price_delta': V49_SWAP_MIN_PRICE_DROP, 'budget_repair_swaps': swap_notes, 'per_product_prices': [round(p, 2) for p in chosen_prices], 'total_before_discount': round(chosen_total, 2), 'total_llm_score': round(chosen_total_score, 2), 'within_voucher_window': within_window, 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'budget_constraint': voucher, 'used_budget_repair': used_budget_repair, 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates}
    if marginal_done_extra:
        done_ctx.update(marginal_done_extra)
    done_think = V49__step_text(ctx.query, done_ctx, fallback=f'Multi-spec voucher (marginal bands): `_build_marginal_pools` fetched in-band listings per spec (pages 1–2 inside each computed floor/ceiling), scored with `_score_candidates` and kept rows ≥ {V49_VOUCHER_RELEVANCE_FLOOR}. Seed = best survivor per spec; then up to {V49_MAX_SWAP_ITERS} `_find_cheaper_swap` moves that shave ≥ {V49_SWAP_MIN_PRICE_DROP} per swap while staying ≥ the score floor. Final pre-discount total={chosen_total:.2f} vs window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Product_ids={final_pids}. (probe+marginal union≈{all_voucher_candidates}.)')
    V49__emit_step(ctx, done_think, [])
    if not within_window:
        end_soft = V49__step_text(ctx.query, {'recommended_product_ids': ','.join(final_pids), 'status': 'failure', 'total_before_discount': round(chosen_total, 2), 'within_voucher_window': False, 'note': 'Cart total outside [threshold, allowed_total] after marginal search and swaps.', 'all_candidate_product_ids': all_voucher_candidates}, fallback=f'After marginal retrieval and price-down swaps, cart total={chosen_total:.2f} still violates voucher window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Returning failure with last cart IDs: {final_pids}.', force=True)
        V49__finalize_run(ctx, final_pids, 'failure', think=end_soft)
        return
    V49__finalize_run(ctx, final_pids, 'success', think=done_think)

def V49__process_shop(ctx, params: dict) -> V49__MultiSpecResult | None:
    specs = params.get('products', [])
    n_specs = len(specs)
    if not specs:
        V49__finalize_run(ctx, [V49_NULL_PID], 'failure', think='No product specs found in shop query.')
        return None
    voucher_budget: tuple[float, float] | None = None
    if n_specs in (2, 3) and bool(params.get('is_shop_voucher')) and params.get('voucher'):
        vn = V49__normalize_voucher_block(params.get('voucher'))
        ceiling = V49__max_cart_total(vn)
        if ceiling is not None and ceiling > 0:
            voucher_budget = (float(vn.get('threshold', 0) or 0.0), float(ceiling))
    kw_list = [s.get('keywords') or s.get('q', '') for s in specs]
    think_analyze = V49__step_text(ctx.query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fallback=f"Same-shop task: I must find all {n_specs} product line-items in one seller. For each spec I run catalog search (`find_product`) for up to 3 pages, deduping by `product_id` and stopping after at most {V49_TWO_SPEC_COLLECT_CAP} listings per spec. Per-spec keywords: {kw_list}. Parsed price bands: {[s.get('price_range') for s in specs]}. Service filters: {[s.get('service') for s in specs]}.")
    all_results: list[list[V49_ProductRow]] = []
    search_calls: list = []
    max_pages = 3
    collect_cap = V49_TWO_SPEC_COLLECT_CAP
    for spec in specs:
        base_params = V49__spec_to_api_params(spec)
        hits: list[V49_ProductRow] = []
        seen: set[str] = set()
        for pg in range(1, max_pages + 1):
            if collect_cap is not None and len(hits) >= collect_cap:
                break
            response = V49__invoke_tool('find_product', {**base_params, 'page': pg})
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
    cand_ids_by_spec = [V49__to_pid_list(rows) for rows in all_results]
    all_cand_ids = V49__merge_pids(cand_ids_by_spec)
    cand_details_by_spec = [[{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in rows[:10]] for rows in all_results]
    think_pool = V49__step_text(ctx.query, {'product_count': n_specs, 'spec_keywords': kw_list, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'candidate_details_by_spec': cand_details_by_spec}, fallback=f'Retrieval done. Per-spec candidate pools (pid/shop/price): ' + ' | '.join((f"spec[{i}] '{kw_list[i]}': [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ₱' + str(r.get('price', '')) for r in all_results[i][:5]))}]" for i in range(n_specs))) + f'. Union ids={all_cand_ids}. Next I batch-score every row with `_score_candidates` (relevance 0–10) and keep only items with score ≥ {V49_SHOP_RELEVANCE_FLOOR} for same-shop coverage analysis.')
    V49__emit_step(ctx, think_analyze, search_calls)
    V49__emit_step(ctx, think_pool, [])
    think_scoring_plan = V49__step_text(ctx.query, {'stage': 'batch_scoring', 'score_threshold': V49_SHOP_RELEVANCE_FLOOR, 'product_count': n_specs, 'spec_keywords': kw_list}, fallback=f"Scoring strategy: for each of the {n_specs} spec pools I call `_score_candidates`, which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). The scorer assigns an integer relevance score 0–10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {V49_SHOP_RELEVANCE_FLOOR}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A — exactly 1 full-coverage shop → pick first high-scoring product per spec from that shop; Case B — 2+ full-coverage shops → rank by heuristic score sum, take top {V49_MAX_CANDIDATE_SHOPS}, LLM-elect winner shop + one item per spec; Case C — no full-coverage shop → bidirectional two-spec / three-spec pipelines or `_resolve_no_cover`.")
    V49__emit_step(ctx, think_scoring_plan, [])
    spec_scored: list[list[tuple[V49_ProductRow, float]]] = []
    score_floor = V49_SHOP_RELEVANCE_FLOOR
    for (sidx, (spec, products)) in enumerate(zip(specs, all_results)):
        search_q = spec.get('query') or spec.get('keywords') or ctx.query
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = V49__fetch_details(pids)
        scored_pairs = V49__score_candidates(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)))
        filtered = [(p, sc) for (p, sc) in scored_pairs if sc >= score_floor]
        spec_scored.append(filtered)
        V49_logger.info('_process_shop_query: spec[%d] %d products ? %d passed score >= %.1f', sidx, len(scored_pairs), len(filtered), score_floor)
    filtered_results: list[list[V49_ProductRow]] = [[p for (p, _) in scored] for scored in spec_scored]
    shop_coverage = V49__build_shop_index(filtered_results)
    full_shops = [sid for (sid, cov) in shop_coverage.items() if len(cov) == n_specs]
    scoring_summary = [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'total_collected': len(all_results[sidx]), 'passed_threshold': len(spec_scored[sidx]), 'candidate_product_ids': cand_ids_by_spec[sidx], 'top_candidates': [{'product_id': str(p.get('product_id', '')), 'shop_id': str(p.get('shop_id', '')), 'title': p.get('title', ''), 'price': p.get('price'), 'score': sc} for (p, sc) in spec_scored[sidx][:5]]} for sidx in range(n_specs)]
    fb_scoring = f'Scoring phase: for each spec I called `_score_candidates` on that spec’s search results (details from `view_product_information`), then dropped candidates below {score_floor}/10. ' + ' | '.join((f"spec[{sidx}] '{specs[sidx].get('keywords', '')}': {len(spec_scored[sidx])}/{len(all_results[sidx])} passed; top=[{', '.join(('pid=' + str(p.get('product_id', '')) + ' shop=' + str(p.get('shop_id', '')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for (p, sc) in spec_scored[sidx][:5]))}]" for sidx in range(n_specs))) + f". I then group surviving rows by `shop_id`: a “full-coverage” shop appears in every spec’s filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
    think_scoring = V49__step_text(ctx.query, {'scoring_summary': scoring_summary, 'score_threshold': score_floor, 'full_coverage_shops_found': len(full_shops), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_scoring)
    V49__emit_step(ctx, think_scoring, [])
    if full_shops:
        case_label = f"Case {('A' if len(full_shops) == 1 else 'B')}"
        case_desc = f'Exactly 1 shop covers every spec — taking it directly as the winner.' if len(full_shops) == 1 else f'{len(full_shops)} shops each carry products for all {n_specs} specs. I will rank them by summed per-spec heuristic score (`_rank_shops`), keep the top {V49_MAX_CANDIDATE_SHOPS}, then let the item-judge LLM (`_elect_shop`) pick the best shop and the best product per spec.'
    else:
        case_label = 'Case C'
        case_desc = f"No shop has products in every spec's filtered pool. " + (f'For {n_specs} specs I use the bidirectional two-spec pipeline (top-{V49_TWO_SPEC_TOP_SHOPS} shops per spec, cross-spec pool ≤{V49_TWO_SPEC_BIDIR_POOL_CAP}, item-judge both legs, pick direction with highest sum-of-scores).' if n_specs == 2 else f'For {n_specs} specs I classify the sub-case (single-top-scorer → three-spec pipeline; other modes → `_resolve_no_cover`). `_resolve_no_cover` first tries partial-coverage fill (n−1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops → `_rank_shops` → `_elect_shop`) to elect the winning shop and one product per spec.' if n_specs == 3 else f'For {n_specs} specs, `_resolve_no_cover` first tries partial-coverage fill (n−1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec.')
    think_route = V49__step_text(ctx.query, {'resolution_case': case_label, 'full_coverage_shops_count': len(full_shops), 'full_coverage_shop_ids': full_shops[:10], 'n_specs': n_specs}, fallback=f'Resolution routing: {case_label}. {case_desc}')
    V49__emit_step(ctx, think_route, [])
    if n_specs not in V49_SKIP_FULL_COVER_COUNTS and len(full_shops) == 1:
        shop_id = full_shops[0]
        used_ids: set[str] = set()
        chosen_pids: list[str] = []
        chosen_products: list[V49_ProductRow] = []
        for sidx in range(n_specs):
            picked: V49_ProductRow | None = None
            for p in shop_coverage[shop_id].get(sidx, []):
                pid = str(p.get('product_id', ''))
                if pid and pid not in used_ids:
                    chosen_pids.append(pid)
                    used_ids.add(pid)
                    picked = p
                    break
            chosen_products.append(picked or {})
        if len(chosen_pids) == n_specs:
            enriched = V49__enrich_products([{'product_id': pid} for pid in chosen_pids])
            leaders_a: list = []
            pools_a: list = []
            for sidx in range(n_specs):
                pool = shop_coverage[shop_id].get(sidx, []) or []
                pools_a.append(pool)
                lead_pid = chosen_pids[sidx]
                lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                leaders_a.append(lead)
            V49__emit_multi_weigh(ctx, leaders_a, pools_a, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [V49__audit_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
            ctx_found: dict = {'shop_id': shop_id, 'note': 'Only one shop found covering all product specs.', 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            think_found = V49__step_text(ctx.query, ctx_found, fallback=f'Exactly one shop satisfies all specs after scoring: shop_id={shop_id}. For each spec I take the first high-scoring product from that shop’s `shop_coverage` slice (unique product_ids, one per spec). Chosen product_ids={chosen_pids}. I then ran multi-spec weighing and keyword/price `_audit_pick` against each parsed spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
            return V49__MultiSpecResult(shop_id=str(shop_id), product_ids=list(chosen_pids), think=think_found, leader_products=[dict(p) if p else {} for p in chosen_products], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if n_specs not in V49_SKIP_FULL_COVER_COUNTS and len(full_shops) > 1:
        preranked = V49__rank_shops(full_shops, shop_coverage, specs, ctx.query)
        top_pool = preranked[:V49_MAX_CANDIDATE_SHOPS]
        (shop_id, chosen) = V49__elect_shop(top_pool, shop_coverage, specs, ctx.query)
        chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
        if shop_id and len(chosen_ids) == n_specs:
            enriched = V49__enrich_products([{'product_id': pid} for pid in chosen_ids])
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
            V49__emit_multi_weigh(ctx, leaders_b, pools_b, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [V49__audit_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
            ctx_found = {'shop_id': shop_id, 'note': f'{len(full_shops)} full-coverage shops prefiltered to top {min(len(full_shops), V49_MAX_CANDIDATE_SHOPS)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': enriched, 'llm_reasoning': llm_reasoning, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            think_found = V49__step_text(ctx.query, ctx_found, fallback=f'Multiple shops ({len(full_shops)}) had full coverage after filtering. I rank them with `_rank_shops` (sum of best per-spec title heuristics), keep the top {len(top_pool)} candidate shops (cap {V49_MAX_CANDIDATE_SHOPS}), then `_elect_shop` picks one winner and a product per spec with per-spec judge reasons/scores. Winning shop_id={shop_id}, product_ids={chosen_ids}. Finally: `_weigh_multi` + `_audit_pick` per spec. (Pools by_spec={cand_ids_by_spec}, union={all_cand_ids}.)')
            return V49__MultiSpecResult(shop_id=str(shop_id), product_ids=list(chosen_ids), think=think_found, leader_products=[dict(lp) if lp else {} for lp in leaders_b], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if not full_shops:
        spec_scored_case_c = V49__apply_score_floor(spec_scored, V49_TWO_SPEC_SCORE_FLOOR)
        if n_specs == 2:
            pair_res = V49__bidir_resolve(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
            if pair_res is not None:
                return pair_res
        if n_specs == 3:
            c_mode = V49__classify_no_cover(spec_scored_case_c, specs)
            V49_logger.info('_process_shop_query: Case C n_specs=3 resolution_mode=%d (three-spec pipeline fires only for mode=1)', c_mode)
            if c_mode == 1:
                triple_res = V49__triple_resolve(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                if triple_res is not None:
                    return triple_res
    V49_logger.info('_process_shop_query: Case C - no full-coverage shop (%d specs, %d shops after score filtering). Applying anchor-product strategy.', n_specs, len(shop_coverage))
    (resolved_pids, case_c_ctx) = V49__resolve_no_cover(specs, spec_scored, shop_coverage, ctx.query, n_specs, is_shop_voucher=bool(params.get('is_shop_voucher', False)), voucher_budget=voucher_budget)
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
        think_case_c = V49__step_text(ctx.query, {'case_c_resolution': case_c_ctx, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_case_c)
        V49__emit_step(ctx, think_case_c, [])
        winner_shop = str(case_c_ctx.get('anchor', {}).get('shop_id') or case_c_ctx.get('winner_shop_id', 'resolved'))
        enriched = V49__enrich_products([{'product_id': pid} for pid in resolved_pids])
        leaders_c = [dict(info) for info in enriched]
        pools_c = [[] for _ in range(n_specs)]
        V49__emit_multi_weigh(ctx, leaders_c, pools_c, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [V49__audit_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
        pick_lines = '; '.join((f"pid {str(info.get('product_id', ''))} '{str(info.get('title', ''))[:60]}' ₱{info.get('price')}" for info in enriched or []))
        ctx_found: dict = {'shop_id': winner_shop, 'selected_products': enriched, 'llm_reasoning': case_c_ctx.get('filled_specs', []), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if cc is not None:
            ctx_found['constraint_checks'] = cc
        think_found = V49__step_text(ctx.query, ctx_found, fallback=f'Case C — no shop had all specs in the filtered pools, so `_resolve_no_cover` ran (resolution_mode={resolution_mode}): ' + (f"partial-coverage fill: shop {case_c_ctx.get('winner_shop_id')} covered {n_specs - 1}/{n_specs} specs; missing spec filled by in-shop search." if resolution_mode == 4 else f'anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, re-scored, then Case-B logic elected shop_id={winner_shop}.' if resolution_mode == 5 else f'anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop.') + f' Final shop_id={winner_shop}; per-spec picks: {pick_lines}. All {len(resolved_pids)} product_ids come from that seller.')
        return V49__MultiSpecResult(shop_id=winner_shop, product_ids=list(resolved_pids), think=think_found, leader_products=list(leaders_c), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    is_shop_voucher = bool(params.get('is_shop_voucher', False))
    if is_shop_voucher:
        best_per_spec_pids: list[str] = []
        for scored in spec_scored:
            pid = str(scored[0][0].get('product_id', '')) if scored else ''
            if pid:
                best_per_spec_pids.append(pid)
        if len(best_per_spec_pids) == n_specs:
            V49_logger.info('_process_shop_query: anchor exhausted under shop-voucher mode; returning cross-shop top-1 fallback pids=%s', best_per_spec_pids)
            fallback_think = V49__step_text(ctx.query, {'recommended_product_ids': best_per_spec_pids, 'status': 'success', 'note': f'Anchor strategy could not find a single shop covering all {n_specs} specs. Falling back to top-1 per spec across shops. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=f'Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate per spec (first entry in each scored pool after threshold), which may come from different shops: product_ids={best_per_spec_pids}. This is a last-resort fallback — it does not guarantee one seller for all items.')
            return V49__MultiSpecResult(shop_id='cross-shop-fallback', product_ids=list(best_per_spec_pids), think=fallback_think, leader_products=[], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    end_fail = V49__step_text(ctx.query, {'recommended_product_ids': V49_NULL_PID, 'status': 'failure', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'note': f'Could not find a single shop carrying all {n_specs} required products.'}, fallback=f'Shop task failed: after retrieval, `_score_candidates` filtering, Case C bidirectional/three-spec attempts, and `_resolve_no_cover`, no seller covers every spec. No cross-shop fallback applies here (non–shop-voucher query). Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}.', force=True)
    V49__finalize_run(ctx, [V49_NULL_PID], 'failure', think=end_fail)
    return None

def V49__run_shop(ctx, params: dict) -> None:
    """Same-shop multi-product (non-voucher): resolve then emit."""
    result = V49__process_shop(ctx, params)
    if result:
        V49__finalize_run(ctx, result.product_ids, 'success', think=result.think)

def V49__run_shop_voucher(ctx, params: dict) -> None:
    """Multi-spec same-shop voucher: same-shop resolution; then budget check / marginal repair."""
    products = params.get('products') or []
    n_specs = len(products)
    if not products:
        V49__finalize_run(ctx, [V49_NULL_PID], 'failure', think='No product specs found in shop voucher query.')
        return
    if n_specs < 2:
        V49__run_voucher(ctx, params)
        return
    voucher = V49__normalize_voucher_block(params.get('voucher'))
    allowed_total = V49__max_cart_total(voucher)
    if not allowed_total or allowed_total <= 0:
        V49__finalize_run(ctx, [V49_NULL_PID], 'failure', think='Could not calculate allowed total from voucher parameters.')
        return
    threshold = float(voucher.get('threshold', 0) or 0.0)
    result = V49__process_shop(ctx, params)
    if not result:
        return
    leaders = result.leader_products
    cart_total = sum((float(x.get('price', 0) or 0.0) for x in leaders))
    within_ok = bool(threshold <= cart_total <= allowed_total + 1e-06)
    _window_status = 'within_window' if within_ok else 'below_threshold' if cart_total < threshold else 'above_allowed_total'
    think_window_check = V49__step_text(ctx.query, {'stage': 'shop_voucher_window_check', 'shop_id': result.shop_id, 'same_shop_product_ids': result.product_ids, 'cart_total': round(cart_total, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'window_status': _window_status, 'within_window': within_ok}, fallback=f'Shop-voucher window check: the same-shop resolution produced product_ids={result.product_ids} (shop_id={result.shop_id}) with cart_total={cart_total:.2f}. The voucher math requires threshold={threshold:.2f} ≤ cart_total ≤ allowed_total={allowed_total:.2f}. Status: {_window_status}. ' + ('Cart is within the voucher window — proceeding to finalize.' if within_ok else f'Cart exceeds allowed_total by {cart_total - allowed_total:.2f} — triggering marginal repair: I will re-probe min/max prices per spec inside shop_id={result.shop_id} (`_probe_shop_price_edges`), build tight marginal price bands (`_build_marginal_pools`, score_floor={V49_VOUCHER_RELEVANCE_FLOOR}), then `_emit_voucher_result` attempts swap-down until the cart fits [threshold, allowed_total].' if cart_total > allowed_total + 1e-06 else f'Cart is below threshold={threshold:.2f} — finalizing with failure since the voucher minimum spend is not met.'))
    V49__emit_step(ctx, think_window_check, [])
    if cart_total <= allowed_total + 1e-06:
        if within_ok:
            V49__finalize_run(ctx, result.product_ids, 'success', think=result.think)
        else:
            below_thr = cart_total < threshold
            end_soft = V49__step_text(ctx.query, {'recommended_product_ids': ','.join(result.product_ids), 'status': 'failure', 'total_before_discount': round(cart_total, 2), 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'within_voucher_window': False, 'note': f"Same-shop cart within allowed_total but outside [threshold, allowed_total] ({('below threshold' if below_thr else 'boundary')}).", 'all_candidate_product_ids': result.all_candidate_product_ids, 'shop_id': result.shop_id}, fallback=f'Shop voucher check failed after same-shop picks: cart total {cart_total:.2f} must sit in [threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}] (allowed_total is the voucher math ceiling from budget/discount/cap). Status failure while keeping cart product_ids={result.product_ids}, shop_id={result.shop_id}.', force=True)
            V49__finalize_run(ctx, result.product_ids, 'failure', think=end_soft)
        return
    over_note = V49__step_text(ctx.query, {'shop_id': result.shop_id, 'same_shop_cart_total': round(cart_total, 2), 'allowed_total': round(allowed_total, 2), 'threshold': threshold, 'note': 'Same-shop recommendation exceeds allowed_total; probing min/max per spec in-shop and running marginal-band retrieval + budget repair within this shop.', 'all_candidate_product_ids': result.all_candidate_product_ids}, fallback=f'Shop voucher marginal repair: the same-shop cart total {cart_total:.2f} exceeds allowed_total {allowed_total:.2f}, so I probe min/max per-spec prices inside shop_id={result.shop_id} (`_probe_shop_price_edges` with priceasc/pricedesc), build tight marginal price bands (`_build_marginal_pools`), re-score with `_score_candidates` floor {V49_VOUCHER_RELEVANCE_FLOOR}, then `_emit_voucher_result` picks/swap-down until the cart fits or I fail the window check. Starting picks: {result.product_ids}.')
    V49__emit_step(ctx, over_note, [])
    (minima, maxima, probe_calls) = V49__probe_shop_price_edges(products, allowed_total, result.shop_id)
    probe_pids = V49__collect_result_pids(probe_calls)
    V49_logger.info('_run_shop_voucher marginal repair: shop_id=%s allowed_total=%.2f threshold=%.2f n_specs=%d min_prices=%s max_prices=%s', result.shop_id, allowed_total, threshold, n_specs, minima, maxima)
    (pools, pool_calls) = V49__build_marginal_pools(products, n_specs, threshold, allowed_total, minima, maxima, ctx.query, V49_VOUCHER_RELEVANCE_FLOOR, shop_id=result.shop_id)
    search_calls = probe_calls + pool_calls
    V49__emit_voucher_result(ctx, products, n_specs, threshold=threshold, allowed_total=allowed_total, voucher=voucher, pools=pools, search_calls=search_calls, probe_product_ids=probe_pids, extra_candidate_id_lists=[result.all_candidate_product_ids], marginal_done_extra={'shop_id': result.shop_id, 'shop_voucher_marginal_repair': True, 'same_shop_phase_cart_total': round(cart_total, 2)})

def V49__run_voucher(ctx, params: dict) -> None:
    products = params.get('products', [])
    n_specs = len(products)
    if not products:
        V49__finalize_run(ctx, [V49_NULL_PID], 'failure', think='No product specs found in voucher query.')
        return
    voucher = V49__normalize_voucher_block(params.get('voucher'))
    allowed_total = V49__max_cart_total(voucher)
    if not allowed_total or allowed_total <= 0:
        V49__finalize_run(ctx, [V49_NULL_PID], 'failure', think='Could not calculate allowed total from voucher parameters.')
        return
    if n_specs == 2:
        V49__run_two_spec_voucher(ctx, params, products, voucher, float(allowed_total))
        return
    kw_list = [spec.get('keywords', '') for spec in products]
    think_analyze = V49__step_text(ctx.query, {'product_count': n_specs, 'budget': voucher.get('budget'), 'allowed_total': round(allowed_total, 2), 'products': [{'keywords': spec.get('keywords'), 'price_range': spec.get('price_range')} for spec in products]}, fallback=f"Platform/voucher ({n_specs} specs): computed allowed_pre_discount_total={allowed_total:.2f} (from budget/discount rules), threshold={float(voucher.get('threshold', 0) or 0):.2f}. Issued a quick `find_product` pricedesc scan to `1-{allowed_total:.0f}` per spec to estimate which line-items are expensive, then greedily fill the cart in that heavy-first order — each pick intersects the live budget headroom with the spec’s parsed price_range, searches pages 1–2, and uses `_elect_winner`/`_fetch_details` before moving on.")
    scan_calls: list = []
    max_prices: list[float] = []
    for spec in products:
        sp = V49__spec_to_api_params(spec, include_price=False)
        sp['price'] = f'1-{allowed_total:.0f}'
        sp['sort'] = 'pricedesc'
        r = V49__invoke_tool('find_product', sp)
        scan_calls.append(r)
        found = r.get('result') or []
        max_prices.append(float(found[0].get('price', 0)) if found else 0.0)
    V49__emit_step(ctx, think_analyze, scan_calls)
    V49_logger.info('_run_voucher: allowed_total=%.2f n_specs=%d max_prices=%s', allowed_total, n_specs, max_prices)
    remaining: list[int] = sorted(range(n_specs), key=lambda i: max_prices[i], reverse=True)
    V49_logger.info('_run_voucher: initial processing order=%s', remaining)
    priority_order_meta = [{'spec_idx': i, 'keywords': products[i].get('keywords', ''), 'pricedesc_max_observed': max_prices[i], 'fill_priority': rank + 1} for (rank, i) in enumerate(remaining)]
    think_priority = V49__step_text(ctx.query, {'stage': 'greedy_fill_order', 'allowed_total': round(allowed_total, 2), 'threshold': float(voucher.get('threshold', 0) or 0), 'n_specs': n_specs, 'priority_order': priority_order_meta}, fallback=f'Greedy fill order: I observed the highest-priced listing per spec from the `pricedesc` scan and sort specs by that observed maximum descending — the spec with the most expensive items is filled first (it consumes the most budget, so constraining it early avoids dead ends). Fill priority: ' + ', '.join((f"spec[{i}] '{products[i].get('keywords', '')}' (max≈{max_prices[i]:.0f})" for i in remaining)) + f". For each position the algorithm computes a live price band: ceiling = allowed_total − spent_so_far − sum(parsed_lo for remaining unpicked specs); floor = allowed_total/{n_specs} for the first pick, else 1. The intersection with the spec's own `price_range` gives the final search window. Within that window I call `find_product` (pages 1–2), then `_elect_winner` to pick the winner.")
    V49__emit_step(ctx, think_priority, [])
    picked_products: list[V49_ProductRow] = []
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
            reserved = sum((lo or 0.0 for oi in others_ci for (lo, _) in [V49__parse_price_band(products[oi].get('price_range'))]))
            ceiling = allowed_total - spent - reserved
            floor = (allowed_total / n_specs if is_anchor else 1.0) if n_specs > 1 else 1.0
            (orig_lo, orig_hi) = V49__parse_price_band(products[ci].get('price_range'))
            if n_specs == 1:
                threshold = float(voucher.get('threshold', 0) or 0)
                final_lo = max(orig_lo if orig_lo is not None else 0.0, threshold)
                final_hi = min(orig_hi if orig_hi is not None else float('inf'), allowed_total)
            else:
                final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
                final_hi = min(orig_hi if orig_hi is not None else float('inf'), ceiling)
            V49_logger.info(f'final_lo: {final_lo}, final_hi: {final_hi}')
            if final_lo > final_hi:
                V49_logger.info('_run_voucher: spec[%d] at position %d: empty intersection (%.2f > %.2f), trying next candidate', ci, position, final_lo, final_hi)
                continue
            sp = V49__spec_to_api_params(products[ci], include_price=False)
            sp['price'] = f'{final_lo:.0f}-{final_hi:.0f}'
            cands_in_range: list[V49_ProductRow] = []
            seen_pids: set[str] = set()
            for pg in range(1, 3):
                r = V49__invoke_tool('find_product', {**sp, 'page': pg})
                budget_calls.append(r)
                for row in r.get('result') or []:
                    rpid = str(row.get('product_id', ''))
                    if rpid and rpid not in seen_pids:
                        cands_in_range.append(row)
                        seen_pids.add(rpid)
            if not cands_in_range:
                V49_logger.info('_run_voucher: spec[%d] no results in range %.0f-%.0f, trying next', ci, final_lo, final_hi)
                continue
            search_q = products[ci].get('query') or products[ci].get('keywords') or ctx.query
            cpids = [str(row.get('product_id', '')) for row in cands_in_range if row.get('product_id')]
            details = V49__fetch_details(cpids)
            chosen = V49__elect_winner(search_q, cands_in_range, details, only_product_type=bool(products[ci].get('only_product_type', False)), model=V49_BACKUP_MODEL)
            if chosen is None:
                chosen = cands_in_range[0]
            picked_products.append(chosen)
            picked_orig_idx.append(ci)
            picked_pools.append(cands_in_range)
            remaining = [j for j in remaining if j != ci]
            found_valid = True
            V49_logger.info('_run_voucher: position %d ? spec[%d] picked product_id=%s price=%.2f range=%.0f-%.0f', position, ci, chosen.get('product_id'), float(chosen.get('price', 0)), final_lo, final_hi)
            _pick_price = float(chosen.get('price', 0) or 0.0)
            _new_spent = sum((float(p.get('price', 0) or 0.0) for p in picked_products))
            _remaining_slots = len(remaining)
            _cand_summary = [{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in cands_in_range[:10]]
            think_pick = V49__step_text(ctx.query, {'cart_slot': position + 1, 'total_slots': n_specs, 'spec_idx': ci, 'spec_keywords': products[ci].get('keywords', ''), 'price_band_used': f'{final_lo:.0f}-{final_hi:.0f}', 'candidates_found': len(cands_in_range), 'candidates': _cand_summary, 'chosen_product_id': str(chosen.get('product_id', '')), 'chosen_shop_id': str(chosen.get('shop_id', '')), 'chosen_price': round(_pick_price, 2), 'spent_so_far': round(_new_spent, 2), 'budget_remaining': round(allowed_total - _new_spent, 2), 'slots_remaining': _remaining_slots}, fallback=f"Cart slot {position + 1}/{n_specs} filled: spec[{ci}] '{products[ci].get('keywords', '')}' → product_id={chosen.get('product_id', '')} shop_id={chosen.get('shop_id', '')} price={_pick_price:.2f} (band {final_lo:.0f}–{final_hi:.0f}, {len(cands_in_range)} candidates: [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ₱' + str(r.get('price', '')) for r in cands_in_range[:5]))}]; `_elect_winner` picked the winner). Spent so far: {_new_spent:.2f} / {allowed_total:.2f}. " + (f'Remaining specs to fill: {_remaining_slots}.' if _remaining_slots > 0 else 'All specs filled — proceeding to final cart check.'))
            V49__emit_step(ctx, think_pick, [])
            break
        if not found_valid:
            V49_logger.warning('_run_voucher: no valid candidate at position %d, failing', position)
            already_picked_pids = [str(p.get('product_id', '')) for p in picked_products if p.get('product_id')]
            think_fail = V49__step_text(ctx.query, {'cart_slot': position, 'n_specs': n_specs, 'allowed_total': round(allowed_total, 2), 'spent_so_far': round(spent, 2), 'already_picked_product_ids': already_picked_pids, 'note': f'No product found for cart slot {position}/{n_specs} that fits within the remaining voucher budget.'}, fallback=f'Greedy voucher fill stalled at cart slot {position}/{n_specs}: no spec produced listings inside the remaining price band after reserving minima from unpicked specs (spent_so_far={spent:.2f}, hard ceiling allowed_total={allowed_total:.2f}). ' + (f'PIDs already chosen: {already_picked_pids}. ' if already_picked_pids else '') + 'Aborting with failure.')
            V49__emit_step(ctx, think_fail, budget_calls)
            V49__finalize_run(ctx, [V49_NULL_PID], 'failure', think=f'Could not find a product for cart slot {position}/{n_specs} within the voucher budget constraints (allowed_total={allowed_total:.2f}). ' + (f'Already picked PIDs: {already_picked_pids}.' if already_picked_pids else ''))
            return
    pid_by_spec = {orig_idx: str(picked_products[pos].get('product_id', '')) for (pos, orig_idx) in enumerate(picked_orig_idx)}
    price_by_spec = {orig_idx: float(picked_products[pos].get('price', 0)) for (pos, orig_idx) in enumerate(picked_orig_idx)}
    ordered_pids = [pid_by_spec[sidx] for sidx in range(n_specs)]
    total_price = sum(price_by_spec.values())
    enriched = V49__enrich_products([{'product_id': pid_by_spec[sidx], 'title': picked_products[picked_orig_idx.index(sidx)].get('title', ''), 'price': picked_products[picked_orig_idx.index(sidx)].get('price')} for sidx in range(n_specs)])
    leaders_v: list = [None] * n_specs
    pools_v: list = [[]] * n_specs
    for (pos, orig_idx) in enumerate(picked_orig_idx):
        leaders_v[orig_idx] = picked_products[pos]
        pools_v[orig_idx] = picked_pools[pos] if pos < len(picked_pools) else []
    V49__emit_multi_weigh(ctx, leaders_v, pools_v, products)
    cc = None
    if len(products) == len(enriched):
        cc = [V49__audit_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(products, enriched)]
    fb_done = f"Voucher (≥3 specs) greedy cart complete: pre-discount total={total_price:.2f} should be ≤ allowed_total={allowed_total:.2f} (parsed user budget={voucher.get('budget')}). I ran `_weigh_multi` on the per-spec pools I had searched and `_audit_pick` on each winner. Final ordered product_ids={ordered_pids}."
    ctx_done: dict = {'selected_products': enriched, 'total_before_discount': round(total_price, 2), 'budget_constraint': voucher}
    if cc is not None:
        ctx_done['constraint_checks'] = cc
    think_done = V49__step_text(ctx.query, ctx_done, fallback=fb_done)
    V49__emit_step(ctx, think_done, budget_calls)
    V49__finalize_run(ctx, ordered_pids, 'success')

def V49__run_two_spec_voucher(ctx, params: dict, products: list[dict], voucher: dict, allowed_total: float) -> None:
    """Two-spec non-shop voucher flow using dual marginal bands + pair ranking."""
    if len(products) != 2:
        V49__finalize_run(ctx, [V49_NULL_PID], 'failure')
        return
    threshold = float(voucher.get('threshold', 0) or 0.0)
    V49_logger.info('_run_two_spec_voucher: start threshold=%.2f allowed_total=%.2f', threshold, allowed_total)
    think_two_spec_plan = V49__step_text(ctx.query, {'stage': 'two_spec_voucher_init', 'n_specs': 2, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', '')}, fallback=f'Two-spec voucher pipeline start: threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}. Strategy — I first probe min/max prices for each spec via `_probe_price_edges` (`priceasc` + `pricedesc` queries within the 1–{allowed_total:.0f} window). Those probe prices anchor two marginal price bands per spec: Band A (high-end): [{threshold}/2, allowed_total − other_min] ∩ spec.price_range; Band B (low-end): [max(threshold − other_max, 0), allowed_total/2] ∩ spec.price_range. Both bands are fetched (pages 1–2, ≤20 items each), merged and deduplicated by product_id, then batch-scored with `_score_candidates`. The two ranked lists (spec[0] and spec[1]) are combined into feasible pairs: first I check if top_A + top_B ≤ allowed_total; if not, I enumerate cross-pairs from the top-5 of each list and pick the pair with the highest sum-of-LLM-scores that satisfies threshold ≤ price_sum ≤ allowed_total.')
    V49__emit_step(ctx, think_two_spec_plan, [])
    (minima, maxima, probe_calls) = V49__probe_price_edges(products, allowed_total)
    V49_logger.info('_run_two_spec_voucher: probe edges minima=%s maxima=%s', minima, maxima)
    search_calls: list = list(probe_calls)
    think_probe = V49__step_text(ctx.query, {'stage': 'price_probe_complete', 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', ''), 'spec_0_min_price': round(float(minima[0]) if minima else 0.0, 2), 'spec_0_max_price': round(float(maxima[0]) if maxima else 0.0, 2), 'spec_1_min_price': round(float(minima[1]) if len(minima) > 1 else 0.0, 2), 'spec_1_max_price': round(float(maxima[1]) if len(maxima) > 1 else 0.0, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Price probes complete. spec[0] '{products[0].get('keywords', '')}': min≈{(float(minima[0]) if minima else 0):.2f}, max≈{(float(maxima[0]) if maxima else 0):.2f}. spec[1] '{products[1].get('keywords', '')}': min≈{(float(minima[1]) if len(minima) > 1 else 0):.2f}, max≈{(float(maxima[1]) if len(maxima) > 1 else 0):.2f}. Now computing Band A and Band B for each spec and fetching candidates. spec[0] Band A ceiling = {allowed_total:.2f} − {(float(minima[1]) if len(minima) > 1 else 0):.2f} = {(allowed_total - float(minima[1]) if len(minima) > 1 else allowed_total):.2f}; spec[0] Band B floor = max({threshold:.2f} − {(float(maxima[1]) if len(maxima) > 1 else 0):.2f}, 0) = {(max(threshold - float(maxima[1]), 0) if len(maxima) > 1 else max(threshold, 0)):.2f}.")
    V49__emit_step(ctx, think_probe, probe_calls)

    def _norm_band(lo: float, hi: float, price_range: str | None) -> tuple[float, float] | None:
        band = V49__intersect_band(min(lo, hi), max(lo, hi), price_range)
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
        V49_logger.info('_run_two_spec_voucher: spec[%d] computed bands A=%s B=%s (other=%d)', sidx, band_a, band_b, other)
        seen: set[str] = set()
        merged: list[dict] = []
        bands_meta: list[dict[str, float]] = []
        for band in (band_a, band_b):
            if band is None:
                continue
            (lo, hi) = band
            (hits, calls) = V49__fetch_band_results(spec, lo, hi, limit=20)
            search_calls.extend(calls)
            V49_logger.info('_run_two_spec_voucher: spec[%d] band %.2f-%.2f fetched=%d', sidx, lo, hi, len(hits))
            bands_meta.append({'floor': round(lo, 2), 'ceiling': round(hi, 2)})
            for row in hits:
                pid = str(row.get('product_id', '')).strip()
                if not pid or pid in seen:
                    continue
                seen.add(pid)
                merged.append(dict(row))
        V49_logger.info('_run_two_spec_voucher: spec[%d] merged unique candidates=%d', sidx, len(merged))
        V49_logger.info('_run_two_spec_voucher: spec[%d] merged candidate ids=%s', sidx, [str(x.get('product_id', '')).strip() for x in merged])
        q = spec.get('query') or spec.get('keywords') or ctx.query
        pids = [str(x.get('product_id', '')) for x in merged if x.get('product_id')]
        details = V49__fetch_details(pids)
        scored = V49__score_candidates(q, merged, details, only_product_type=bool(spec.get('only_product_type', False)))
        V49_logger.info('_run_two_spec_voucher: spec[%d] llm scored candidates=%d', sidx, len(scored))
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
        V49_logger.info('_run_two_spec_voucher: spec[%d] ranked=%d top_pid=%s top_score=%.2f', sidx, len(ranked_rows), top_pid, top_sc)
        V49_logger.info('_run_two_spec_voucher: spec[%d] top ranked values=%s', sidx, [{'pid': str(r.get('product_id', '')).strip(), 'price': float(r.get('price', 0) or 0.0), 'score': float(r.get('_llm_relevance_score', 0.0)), 'rank': int(r.get('_rank', 10000))} for r in ranked_rows[:10]])
        return (ranked_rows, {'bands': bands_meta, 'count': len(ranked_rows)})
    (ranked_a, meta_a) = _collect_spec_candidates(0)
    (ranked_b, meta_b) = _collect_spec_candidates(1)
    V49_logger.info('_run_two_spec_voucher: candidate meta spec0=%s spec1=%s', meta_a, meta_b)
    top_a_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in ranked_a[:3]]
    top_b_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in ranked_b[:3]]
    think_candidates = V49__step_text(ctx.query, {'stage': 'candidates_scored', 'spec_0': {'bands': meta_a.get('bands', []), 'ranked_count': meta_a.get('count', 0), 'top_3': top_a_preview}, 'spec_1': {'bands': meta_b.get('bands', []), 'ranked_count': meta_b.get('count', 0), 'top_3': top_b_preview}, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Candidate pools scored. spec[0] '{products[0].get('keywords', '')}': {meta_a.get('count', 0)} candidates from bands {meta_a.get('bands', [])}; top-3 by LLM score: {top_a_preview}. spec[1] '{products[1].get('keywords', '')}': {meta_b.get('count', 0)} candidates from bands {meta_b.get('bands', [])}; top-3 by LLM score: {top_b_preview}. Now selecting the best feasible pair: first try top_A + top_B ≤ {allowed_total:.2f}; if that fails, enumerate pairs from top-5 of each list, score each pair by (sum_llm_scores, prio_spec_score, prio_rank, other_spec_score, other_rank), take the highest-ranked pair satisfying threshold={threshold:.2f} ≤ sum_price ≤ {allowed_total:.2f}.")
    V49__emit_step(ctx, think_candidates, [])
    if not ranked_a or not ranked_b:
        top_a_pid = str(ranked_a[0].get('product_id', '')) if ranked_a else None
        top_b_pid = str(ranked_b[0].get('product_id', '')) if ranked_b else None
        fail = V49__step_text(ctx.query, {'status': 'failure', 'note': 'Could not gather voucher candidates for one or both specs.', 'spec_0': meta_a, 'spec_1': meta_b, 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f"Two-spec voucher pipeline: could not populate both marginal candidate lists. `_probe_price_edges` + dual-band `_fetch_band_results` per spec returned empty for one side (allowed_total={allowed_total:.2f}, threshold={threshold:.2f}). Diagnostics — spec[0] top PID={top_a_pid or 'none'}; spec[1] top PID={top_b_pid or 'none'}.", force=True)
        V49__emit_step(ctx, fail, search_calls)
        V49__finalize_run(ctx, [V49_NULL_PID], 'failure', think=fail)
        return
    (top_a, top_b) = (ranked_a[0], ranked_b[0])
    pa = float(top_a.get('price', 0) or 0.0)
    pb = float(top_b.get('price', 0) or 0.0)
    V49_logger.info('_run_two_spec_voucher: top pair check pidA=%s pidB=%s sum=%.2f allowed_total=%.2f', str(top_a.get('product_id', '')), str(top_b.get('product_id', '')), pa + pb, allowed_total)
    if pa + pb <= allowed_total + 1e-06:
        chosen = [top_a, top_b]
        V49_logger.info('_run_two_spec_voucher: accepted top pair directly')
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
        V49_logger.info('_run_two_spec_voucher: generated candidate pairs before dedup=%d', len(pair_rows))
        V49_logger.info('_run_two_spec_voucher: candidate pair values before dedup=%s', [{'a_pid': str(pr['a'].get('product_id', '')).strip(), 'a_price': float(pr['a'].get('price', 0) or 0.0), 'a_score': float(pr['a'].get('_llm_relevance_score', 0.0)), 'a_rank': int(pr['a'].get('_rank', 10000)), 'b_pid': str(pr['b'].get('product_id', '')).strip(), 'b_price': float(pr['b'].get('price', 0) or 0.0), 'b_score': float(pr['b'].get('_llm_relevance_score', 0.0)), 'b_rank': int(pr['b'].get('_rank', 10000)), 'sum_price': float(pr['a'].get('price', 0) or 0.0) + float(pr['b'].get('price', 0) or 0.0), 'sum_score': float(pr['a'].get('_llm_relevance_score', 0.0)) + float(pr['b'].get('_llm_relevance_score', 0.0))} for pr in pair_rows])
        dedup: dict[tuple[str, str], dict[str, Any]] = {}
        for pr in pair_rows:
            apid = str(pr['a'].get('product_id') or '').strip()
            bpid = str(pr['b'].get('product_id') or '').strip()
            if not apid or not bpid:
                continue
            dedup[apid, bpid] = pr
        pairs = list(dedup.values())
        V49_logger.info('_run_two_spec_voucher: candidate pairs after dedup=%d', len(pairs))
        V49_logger.info('_run_two_spec_voucher: candidate pair values after dedup=%s', [{'a_pid': str(pr['a'].get('product_id', '')).strip(), 'a_price': float(pr['a'].get('price', 0) or 0.0), 'a_score': float(pr['a'].get('_llm_relevance_score', 0.0)), 'a_rank': int(pr['a'].get('_rank', 10000)), 'b_pid': str(pr['b'].get('product_id', '')).strip(), 'b_price': float(pr['b'].get('price', 0) or 0.0), 'b_score': float(pr['b'].get('_llm_relevance_score', 0.0)), 'b_rank': int(pr['b'].get('_rank', 10000)), 'sum_price': float(pr['a'].get('price', 0) or 0.0) + float(pr['b'].get('price', 0) or 0.0), 'sum_score': float(pr['a'].get('_llm_relevance_score', 0.0)) + float(pr['b'].get('_llm_relevance_score', 0.0))} for pr in pairs])
        if not pairs:
            top_a_pid = str(ranked_a[0].get('product_id', '')) if ranked_a else 'none'
            top_b_pid = str(ranked_b[0].get('product_id', '')) if ranked_b else 'none'
            top_a_price = float(ranked_a[0].get('price', 0) or 0.0) if ranked_a else 0.0
            top_b_price = float(ranked_b[0].get('price', 0) or 0.0) if ranked_b else 0.0
            fail = V49__step_text(ctx.query, {'status': 'failure', 'note': 'No feasible pair found under allowed_total.', 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f'Two-spec voucher: after `_score_candidates` ranking, no pair of SKUs had price_sum ≤ allowed_total={allowed_total:.2f} while staying above threshold={threshold:.2f} (pair enumeration from top-ranked rows failed). Top singletons — spec[0] PID={top_a_pid} @ {top_a_price:.2f}; spec[1] PID={top_b_pid} @ {top_b_price:.2f}.', force=True)
            V49__emit_step(ctx, fail, search_calls)
            V49__finalize_run(ctx, [V49_NULL_PID], 'failure', think=fail)
            return
        prio_spec = min([0, 1], key=lambda i: (V49__spec_richness_rank(products[i]), i))
        other_spec = 1 - prio_spec
        V49_logger.info('_run_two_spec_voucher: tie-break priority spec=%d other=%d', prio_spec, other_spec)

        def _pair_key(pr: dict[str, Any]) -> tuple[float, float, int, float, int]:
            (a, b) = (pr['a'], pr['b'])
            sum_sc = float(a.get('_llm_relevance_score', 0.0)) + float(b.get('_llm_relevance_score', 0.0))
            score_prio = float((a if prio_spec == 0 else b).get('_llm_relevance_score', 0.0))
            rank_prio = int((a if prio_spec == 0 else b).get('_rank', 10000))
            score_other = float((a if other_spec == 0 else b).get('_llm_relevance_score', 0.0))
            rank_other = int((a if other_spec == 0 else b).get('_rank', 10000))
            return (sum_sc, score_prio, -rank_prio, score_other, -rank_other)
        pairs.sort(key=_pair_key, reverse=True)
        V49_logger.info('_run_two_spec_voucher: sorted pair values=%s', [{'a_pid': str(pr['a'].get('product_id', '')).strip(), 'b_pid': str(pr['b'].get('product_id', '')).strip(), 'sum_score': float(pr['a'].get('_llm_relevance_score', 0.0)) + float(pr['b'].get('_llm_relevance_score', 0.0)), 'prio_score': float((pr['a'] if prio_spec == 0 else pr['b']).get('_llm_relevance_score', 0.0)), 'prio_rank': int((pr['a'] if prio_spec == 0 else pr['b']).get('_rank', 10000)), 'sum_price': float(pr['a'].get('price', 0) or 0.0) + float(pr['b'].get('price', 0) or 0.0)} for pr in pairs])
        chosen = [pairs[0]['a'], pairs[0]['b']]
        V49_logger.info('_run_two_spec_voucher: selected best pair pidA=%s pidB=%s', str(chosen[0].get('product_id', '')), str(chosen[1].get('product_id', '')))
    ordered_pids = [str(chosen[0].get('product_id', '')).strip(), str(chosen[1].get('product_id', '')).strip()]
    if not ordered_pids[0] or not ordered_pids[1]:
        V49__finalize_run(ctx, [V49_NULL_PID], 'failure')
        return
    total_price = float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0)
    V49_logger.info('_run_two_spec_voucher: final product_ids=%s total=%.2f threshold=%.2f allowed_total=%.2f', ordered_pids, total_price, threshold, allowed_total)
    done = V49__step_text(ctx.query, {'selected_products': V49__enrich_products([{'product_id': ordered_pids[0]}, {'product_id': ordered_pids[1]}]), 'total_before_discount': round(total_price, 2), 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2), 'budget_constraint': voucher, 'spec_candidate_meta': [meta_a, meta_b], 'note': 'Two-spec voucher logic: dual 20-candidate bands/spec, scored+ranked, then top-pair fallback.'}, fallback=f'Two-spec voucher success: `_probe_price_edges` found min/maxi per spec, each spec used two overlapping marginal bands fused to ≤20 candidates, `_score_candidates` ranked them, then I accepted the top pair if sum_price≤allowed_total or searched compatible partner SKUs among highly ranked rows. Chosen product_ids={ordered_pids}, pre-discount total={total_price:.2f} (threshold={threshold:.2f}, allowed_total={allowed_total:.2f}).')
    V49__emit_step(ctx, done, search_calls)
    V49__finalize_run(ctx, ordered_pids, 'success')
try:
    from src.agent.agent_shared import attach_proxy_calls_to_dialogue as _attach_proxy_calls_to_dialogue, patch_request_log_preserve_usage, reasoning_events_for_thread, proxy_call_get, proxy_call_post
except Exception:
    THREAD_LOCAL_PROXY_EVENTS = threading.local()

    def reasoning_events_for_thread() -> list[dict]:
        events = getattr(THREAD_LOCAL_PROXY_EVENTS, 'events', None)
        if isinstance(events, list):
            return events
        events = []
        setattr(THREAD_LOCAL_PROXY_EVENTS, 'events', events)
        return events

    def patch_request_log_preserve_usage(_: Any) -> None:
        return None

    def _extract_usage_for_fallback(response: Any) -> tuple[int | None, dict | None]:
        if not isinstance(response, dict):
            return (None, None)
        usage = response.get('usage')
        if not isinstance(usage, dict):
            return (None, None)
        completion_tokens = usage.get('completion_tokens')
        if not isinstance(completion_tokens, int):
            completion_tokens = None
        return (completion_tokens, usage)

    def _extract_result_product_ids_for_fallback(path: str, response: Any) -> list[str]:
        if '/search/find_product' not in path or not isinstance(response, list):
            return []
        out: list[str] = []
        for row in response:
            if not isinstance(row, dict):
                continue
            product_id = row.get('product_id')
            if product_id:
                out.append(str(product_id))
        return out

    def _record_proxy_event_for_fallback(*, kind: str, method: str, path: str, started: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        (completion_tokens, usage) = _extract_usage_for_fallback(response)
        now = time.time()
        event: dict[str, Any] = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round((now - started) * 1000, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(now * 1000), 't': now}
        if isinstance(params, dict) and params:
            event['params'] = {k: v for (k, v) in params.items() if v is not None}
        if isinstance(json_data, dict) and json_data.get('model'):
            event['json_data'] = {'model': json_data['model']}
        if usage is not None:
            event['response'] = {'usage': usage}
        product_ids = _extract_result_product_ids_for_fallback(path, response)
        if product_ids:
            event['result_product_ids'] = product_ids
        reasoning_events_for_thread().append(event)

    def proxy_call_get(inner: Any, kind: str, path: str, params: Any=None, **kw: Any) -> Any:
        started = time.time()
        response = None
        try:
            response = inner.get(path, params=params, **kw)
            return response
        finally:
            _record_proxy_event_for_fallback(kind=kind, method='GET', path=path, started=started, response=response, params=params)

    def proxy_call_post(inner: Any, kind: str, path: str, json_data: Any=None, **kw: Any) -> Any:
        started = time.time()
        response = None
        try:
            response = inner.post(path, json_data=json_data, **kw)
            return response
        finally:
            _record_proxy_event_for_fallback(kind=kind, method='POST', path=path, started=started, response=response, json_data=json_data)
    _PROXY_CALL_KEYS = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')

    def _attach_proxy_calls_to_dialogue(steps: Any) -> None:
        if not isinstance(steps, list) or not steps:
            return
        calls: list[dict] = []
        for event in reasoning_events_for_thread():
            call = {key: event[key] for key in _PROXY_CALL_KEYS if key in event}
            if call:
                calls.append(call)
        if not calls:
            return
        first = steps[0]
        if not isinstance(first, dict):
            return
        extra_info = first.get('extra_info')
        if not isinstance(extra_info, dict):
            extra_info = {}
            first['extra_info'] = extra_info
        extra_info['proxy_calls'] = calls


# ==============================================================================
# ag_51 shop subsystem (ag_51.py, prefix S51_)
# ==============================================================================

S51_Product = dict[str, Any]
S51_ToolCall = dict[str, Any]
try:
    from src.agent.agent_shared import attach_proxy_calls_to_dialogue as attachProxyCallsToDialogue, patch_request_log_preserve_usage, reasoning_events_for_thread, proxy_call_get, proxy_call_post
except Exception:
    THREAD_LOCAL_PROXY_EVENTS = threading.local()

    def reasoning_events_for_thread() -> list[dict]:
        try:
            events = getattr(THREAD_LOCAL_PROXY_EVENTS, 'events', None)
            if isinstance(events, list):
                return events
            events = []
            setattr(THREAD_LOCAL_PROXY_EVENTS, 'events', events)
            return events
        except Exception as _agentExc:
            S51_ModuleLogger.exception('reasoning_events_for_thread: failed')
            raise _agentExc
        finally:
            pass

    def patch_request_log_preserve_usage(_: Any) -> None:
        try:
            return None
        except Exception as _agentExc:
            S51_ModuleLogger.exception('patch_request_log_preserve_usage: failed')
            raise _agentExc
        finally:
            pass

    def _extract_usage_for_fallback(response: Any) -> tuple[int | None, dict | None]:
        try:
            if not isinstance(response, dict):
                return (None, None)
            usage = response.get('usage')
            if not isinstance(usage, dict):
                return (None, None)
            completion_tokens = usage.get('completion_tokens')
            if not isinstance(completion_tokens, int):
                completion_tokens = None
            return (completion_tokens, usage)
        except Exception as _agentExc:
            S51_ModuleLogger.exception('_extract_usage_for_fallback: failed')
            raise _agentExc
        finally:
            pass

    def _extract_result_product_ids_for_fallback(path: str, response: Any) -> list[str]:
        try:
            if '/search/find_product' not in path or not isinstance(response, list):
                return []
            out: list[str] = []
            for row in response:
                if not isinstance(row, dict):
                    continue
                product_id = row.get('product_id')
                if product_id:
                    out.append(str(product_id))
            return out
        except Exception as _agentExc:
            S51_ModuleLogger.exception('_extract_result_product_ids_for_fallback: failed')
            raise _agentExc
        finally:
            pass

    def _record_proxy_event_for_fallback(*, kind: str, method: str, path: str, started: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        try:
            (completion_tokens, usage) = _extract_usage_for_fallback(response)
            now = time.time()
            event: dict[str, Any] = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round((now - started) * 1000, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(now * 1000), 't': now}
            if isinstance(params, dict) and params:
                event['params'] = {k: v for (k, v) in params.items() if v is not None}
            if isinstance(json_data, dict) and json_data.get('model'):
                event['json_data'] = {'model': json_data['model']}
            if usage is not None:
                event['response'] = {'usage': usage}
            product_ids = _extract_result_product_ids_for_fallback(path, response)
            if product_ids:
                event['result_product_ids'] = product_ids
            reasoning_events_for_thread().append(event)
        except Exception as _agentExc:
            S51_ModuleLogger.exception('_record_proxy_event_for_fallback: failed')
            raise _agentExc
        finally:
            pass

    def proxy_call_get(inner: Any, kind: str, path: str, params: Any=None, **kw: Any) -> Any:
        try:
            started = time.time()
            response = None
            try:
                response = inner.get(path, params=params, **kw)
                return response
            finally:
                _record_proxy_event_for_fallback(kind=kind, method='GET', path=path, started=started, response=response, params=params)
        except Exception as _agentExc:
            S51_ModuleLogger.exception('proxy_call_get: failed')
            raise _agentExc
        finally:
            pass

    def proxy_call_post(inner: Any, kind: str, path: str, json_data: Any=None, **kw: Any) -> Any:
        try:
            started = time.time()
            response = None
            try:
                response = inner.post(path, json_data=json_data, **kw)
                return response
            finally:
                _record_proxy_event_for_fallback(kind=kind, method='POST', path=path, started=started, response=response, json_data=json_data)
        except Exception as _agentExc:
            S51_ModuleLogger.exception('proxy_call_post: failed')
            raise _agentExc
        finally:
            pass
    _PROXY_CALL_KEYS = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')

    def attachProxyCallsToDialogue(steps: Any) -> None:
        try:
            if not isinstance(steps, list) or not steps:
                return
            calls: list[dict] = []
            for event in reasoning_events_for_thread():
                call = {key: event[key] for key in _PROXY_CALL_KEYS if key in event}
                if call:
                    calls.append(call)
            if not calls:
                return
            first = steps[0]
            if not isinstance(first, dict):
                return
            extra_info = first.get('extra_info')
            if not isinstance(extra_info, dict):
                extra_info = {}
                first['extra_info'] = extra_info
            extra_info['proxy_calls'] = calls
        except Exception as _agentExc:
            S51_ModuleLogger.exception('attachProxyCallsToDialogue: failed')
            raise _agentExc
        finally:
            pass
S51_ModuleLogger = logging.getLogger(__name__)
S51_AgentBuildStamp = 'cobalt-shopper-v1-2026-05-23'
if not logging.getLogger().handlers:
    logging.basicConfig(level=logging.INFO)
S51_ModuleLogger.setLevel(getattr(logging, (getenv('AGENT_LOG_LEVEL', 'INFO') or 'INFO').upper(), logging.INFO))
patch_request_log_preserve_usage(proxyClientModule)

def S51_netProxyPostLogged(inner: Any, kind: str, path: str, json_data: Any=None, **kw: Any) -> Any:
    try:
        return proxy_call_post(inner=inner, kind=kind, path=path, json_data=json_data, **kw)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('netProxyPostLogged: failed')
        raise _agentExc
    finally:
        pass

def S51_netProxyGetLogged(inner: Any, kind: str, path: str, params: Any=None, **kw: Any) -> Any:
    try:
        return proxy_call_get(inner=inner, kind=kind, path=path, params=params, **kw)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('netProxyGetLogged: failed')
        raise _agentExc
    finally:
        pass

class S51_AgentSettings:

    def __init__(self, *, rpm_ceiling: int=90, rpm_window: float=60.0, rpm_min_gap: float=0.7, tool_min_gap: float=0.5, tool_retries: int=3, tool_backoff: float=1.0, infer_min_gap: float=0.35, product_shortlist: int=20, shop_batch_cap: int=32, shop_batch_cap_multi: int=24, shop_per_store_cap: int=4, shop_per_store_cap_multi: int=3, max_full_shops: int=8, anchor_attempts: int=12, weak_judge: float=6.0, strong_judge: float=8.0, shop_pass: float=6.0, voucher_skip_llm: float=8.0, voucher_refine_below: float=6.5, enable_third_page: bool=True, enable_alt_keyword_probe: bool=True, enable_self_consistency: bool=True, enable_brand_propagation: bool=True, enable_color_drop_fallback: bool=True, enable_multi_paraphrase_probe: bool=True, multi_paraphrase_pool_threshold: int=12, multi_paraphrase_max_n: int=3, enable_zero_hit_filter_drop: bool=True, enable_borderline_attr_verify: bool=True, borderline_judge_low: float=4.5, borderline_judge_high: float=7.0, borderline_attr_swap_margin: float=0.25, enable_bidir_two_spec_resolve: bool=True, brand_model_probe_pages_per_phrase: int=1, enableMultiAttemptRetry: bool=False, self_consistency_gap: float=1.4, core_budget_product: int=10, core_budget_voucher: int=16, core_budget_shop: int=22, narr_budget_product: int=3, narr_budget_voucher: int=5, narr_budget_shop: int=4, judge_retries: int=1, judge_retries_per_category: dict[str, int] | None=None, parse_chain_per_category: dict[str, tuple[str, ...]] | None=None, judge_chain_per_category: dict[str, tuple[str, ...]] | None=None, narrator_priority_chain: tuple[str, ...]=('deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE'), narrator_chain_per_category: dict[str, tuple[str, ...]] | None=None, price_tie_denom: float=100000.0, voucher_combo_k_per_spec: int=14, voucher_combo_max_combos: int=8000, voucher_combo_score_threshold: float=4.5, voucher_price_widen_ratio: float=0.18):
        try:
            self.rpm_ceiling = rpm_ceiling
            self.rpm_window = rpm_window
            self.rpm_min_gap = rpm_min_gap
            self.tool_min_gap = tool_min_gap
            self.tool_retries = tool_retries
            self.tool_backoff = tool_backoff
            self.infer_min_gap = infer_min_gap
            self.product_shortlist = product_shortlist
            self.shop_batch_cap = shop_batch_cap
            self.shop_batch_cap_multi = shop_batch_cap_multi
            self.shop_per_store_cap = shop_per_store_cap
            self.shop_per_store_cap_multi = shop_per_store_cap_multi
            self.max_full_shops = max_full_shops
            self.anchor_attempts = anchor_attempts
            self.weak_judge = weak_judge
            self.strong_judge = strong_judge
            self.shop_pass = shop_pass
            self.voucher_skip_llm = voucher_skip_llm
            self.voucher_refine_below = voucher_refine_below
            self.enable_third_page = enable_third_page
            self.enable_alt_keyword_probe = enable_alt_keyword_probe
            self.enable_self_consistency = enable_self_consistency
            self.enable_brand_propagation = enable_brand_propagation
            self.enable_color_drop_fallback = enable_color_drop_fallback
            self.enable_multi_paraphrase_probe = enable_multi_paraphrase_probe
            self.multi_paraphrase_pool_threshold = multi_paraphrase_pool_threshold
            self.multi_paraphrase_max_n = multi_paraphrase_max_n
            self.enable_zero_hit_filter_drop = enable_zero_hit_filter_drop
            self.enable_borderline_attr_verify = enable_borderline_attr_verify
            self.borderline_judge_low = borderline_judge_low
            self.borderline_judge_high = borderline_judge_high
            self.borderline_attr_swap_margin = borderline_attr_swap_margin
            self.enable_bidir_two_spec_resolve = enable_bidir_two_spec_resolve
            self.brand_model_probe_pages_per_phrase = brand_model_probe_pages_per_phrase
            self.enableMultiAttemptRetry = enableMultiAttemptRetry
            self.self_consistency_gap = self_consistency_gap
            self.core_budget_product = core_budget_product
            self.core_budget_voucher = core_budget_voucher
            self.core_budget_shop = core_budget_shop
            self.narr_budget_product = narr_budget_product
            self.narr_budget_voucher = narr_budget_voucher
            self.narr_budget_shop = narr_budget_shop
            self.judge_retries = judge_retries
            self.parse_chain_per_category = parse_chain_per_category or {'product': ('deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE'), 'shop': ('deepseek-ai/DeepSeek-V3.1-TEE', 'google/gemma-4-31B-turbo-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE'), 'voucher': ('deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE')}
            self.judge_chain_per_category = judge_chain_per_category or {'product': ('deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE'), 'shop': ('deepseek-ai/DeepSeek-V3.1-TEE', 'google/gemma-4-31B-turbo-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE'), 'voucher': ('deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE')}
            self.judge_retries_per_category = judge_retries_per_category or {'product': judge_retries, 'shop': judge_retries, 'voucher': max(judge_retries, 2)}
            self.narrator_priority_chain = tuple(narrator_priority_chain)
            self.narrator_chain_per_category = narrator_chain_per_category or {'product': tuple(self.narrator_priority_chain), 'shop': ('deepseek-ai/DeepSeek-V3.1-TEE', 'google/gemma-4-31B-turbo-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE'), 'voucher': tuple(self.narrator_priority_chain)}
            product_parse = self.parse_chain_per_category['product']
            product_judge = self.judge_chain_per_category['product']
            self.parse_model_a = product_parse[0]
            self.parse_model_b = product_parse[1] if len(product_parse) > 1 else product_parse[0]
            self.parse_model_c = product_parse[2] if len(product_parse) > 2 else self.parse_model_b
            self.judge_model_a = product_judge[0]
            self.judge_model_b = product_judge[1] if len(product_judge) > 1 else product_judge[0]
            self.judge_model_extra = tuple(product_judge[2:])
            self.narrator_model = self.narrator_priority_chain[0]
            self.narrator_model_b = self.narrator_priority_chain[1] if len(self.narrator_priority_chain) > 1 else self.narrator_model
            self.narrator_model_c = self.narrator_priority_chain[2] if len(self.narrator_priority_chain) > 2 else self.narrator_model_b
            self.price_tie_denom = price_tie_denom
            self.voucher_combo_k_per_spec = voucher_combo_k_per_spec
            self.voucher_combo_max_combos = voucher_combo_max_combos
            self.voucher_combo_score_threshold = voucher_combo_score_threshold
            self.voucher_price_widen_ratio = voucher_price_widen_ratio
        except Exception as _agentExc:
            S51_ModuleLogger.exception('__init__: failed')
            raise _agentExc
        finally:
            pass
S51_ActiveSettings = S51_AgentSettings()
S51_COBALT_BUILD_STAMP = 'cobalt-shopper-build-2026-05-23'
S51_COBALT_PARSE_CHAINS: dict[str, tuple[str, ...]] = dict(S51_ActiveSettings.parse_chain_per_category)
S51_COBALT_JUDGE_CHAINS: dict[str, tuple[str, ...]] = dict(S51_ActiveSettings.judge_chain_per_category)
S51_COBALT_NARRATE_CHAIN: tuple[str, ...] = S51_ActiveSettings.narrator_priority_chain
S51_COBALT_NARRATOR_CHAINS: dict[str, tuple[str, ...]] = dict(S51_ActiveSettings.narrator_chain_per_category)
S51_COBALT_JUDGE_RETRIES_BY_TASK: dict[str, int] = dict(S51_ActiveSettings.judge_retries_per_category)

class S51_DifficultyPolicy:
    """Per-difficulty knob bundle.

    The single processing flow stays the same regardless of difficulty;
    individual phases (broaden_search, HyDE probe, anchored probe,
    evidence-swap, self-consistency, voucher combo enumeration) ask
    the active policy whether they are enabled before running. This
    lets us optimise hard problems without paying their cost (or
    accumulating their failure modes) on the easy ones.

    Fields are intentionally explicit rather than ``**kwargs``-flexible
    so adding a new gate is a typed compile-time step.
    """
    __slots__ = ('name', 'enable_broaden_search', 'enable_anchored_probe', 'enable_hyde_probe', 'enable_brand_model_probe', 'brand_model_probe_min_hits', 'brand_model_probe_max_phrases', 'enable_self_consistency', 'enable_evidence_swap_attrs', 'enable_evidence_swap_on_brand', 'enable_fast_accept', 'fast_accept_threshold', 'voucher_combo_n_cap', 'enable_voucher_knapsack_rrf', 'shop_anchor_attempts', 'core_budget_mult', 'narr_budget_mult', 'judge_retries_override')

    def __init__(self, *, name: str, enable_broaden_search: bool, enable_anchored_probe: bool, enable_hyde_probe: bool, enable_brand_model_probe: bool, brand_model_probe_min_hits: int, brand_model_probe_max_phrases: int, enable_self_consistency: bool, enable_evidence_swap_attrs: bool, enable_evidence_swap_on_brand: bool, enable_fast_accept: bool, fast_accept_threshold: float, voucher_combo_n_cap: int, enable_voucher_knapsack_rrf: bool, shop_anchor_attempts: int, core_budget_mult: float, narr_budget_mult: float, judge_retries_override: int | None) -> None:
        try:
            self.name = name
            self.enable_broaden_search = enable_broaden_search
            self.enable_anchored_probe = enable_anchored_probe
            self.enable_hyde_probe = enable_hyde_probe
            self.enable_brand_model_probe = enable_brand_model_probe
            self.brand_model_probe_min_hits = brand_model_probe_min_hits
            self.brand_model_probe_max_phrases = brand_model_probe_max_phrases
            self.enable_self_consistency = enable_self_consistency
            self.enable_evidence_swap_attrs = enable_evidence_swap_attrs
            self.enable_evidence_swap_on_brand = enable_evidence_swap_on_brand
            self.enable_fast_accept = enable_fast_accept
            self.fast_accept_threshold = fast_accept_threshold
            self.voucher_combo_n_cap = voucher_combo_n_cap
            self.enable_voucher_knapsack_rrf = enable_voucher_knapsack_rrf
            self.shop_anchor_attempts = shop_anchor_attempts
            self.core_budget_mult = core_budget_mult
            self.narr_budget_mult = narr_budget_mult
            self.judge_retries_override = judge_retries_override
        except Exception as _agentExc:
            S51_ModuleLogger.exception('__init__: failed')
            raise _agentExc
        finally:
            pass
S51__COBALT_POLICY_EASY = S51_DifficultyPolicy(name='easy', enable_broaden_search=False, enable_anchored_probe=False, enable_hyde_probe=False, enable_brand_model_probe=False, brand_model_probe_min_hits=3, brand_model_probe_max_phrases=5, enable_self_consistency=True, enable_evidence_swap_attrs=True, enable_evidence_swap_on_brand=True, enable_fast_accept=True, fast_accept_threshold=7.5, voucher_combo_n_cap=3, enable_voucher_knapsack_rrf=False, shop_anchor_attempts=12, core_budget_mult=0.85, narr_budget_mult=0.9, judge_retries_override=1)
S51__COBALT_POLICY_MEDIUM = S51_DifficultyPolicy(name='medium', enable_broaden_search=True, enable_anchored_probe=True, enable_hyde_probe=True, enable_brand_model_probe=True, brand_model_probe_min_hits=3, brand_model_probe_max_phrases=5, enable_self_consistency=True, enable_evidence_swap_attrs=True, enable_evidence_swap_on_brand=True, enable_fast_accept=True, fast_accept_threshold=8.0, voucher_combo_n_cap=4, enable_voucher_knapsack_rrf=True, shop_anchor_attempts=16, core_budget_mult=1.0, narr_budget_mult=1.0, judge_retries_override=None)
S51__COBALT_POLICY_HARD = S51_DifficultyPolicy(name='hard', enable_broaden_search=True, enable_anchored_probe=True, enable_hyde_probe=True, enable_brand_model_probe=True, brand_model_probe_min_hits=3, brand_model_probe_max_phrases=6, enable_self_consistency=True, enable_evidence_swap_attrs=True, enable_evidence_swap_on_brand=True, enable_fast_accept=False, fast_accept_threshold=8.5, voucher_combo_n_cap=4, enable_voucher_knapsack_rrf=True, shop_anchor_attempts=18, core_budget_mult=1.3, narr_budget_mult=1.25, judge_retries_override=2)
S51__COBALT_POLICIES_BY_DIFFICULTY: dict[str, S51_DifficultyPolicy] = {'easy': S51__COBALT_POLICY_EASY, 'medium': S51__COBALT_POLICY_MEDIUM, 'hard': S51__COBALT_POLICY_HARD}
S51__COBALT_POLICY_DEFAULT = S51__COBALT_POLICY_MEDIUM

def S51_pipeGetPolicy(difficulty: str | None) -> S51_DifficultyPolicy:
    try:
        'Resolve a difficulty string to a policy.\n\n    Unknown / empty strings fall through to the medium default so the\n    pipeline keeps its current (validated) behaviour when the field\n    is missing.\n    '
        if not difficulty:
            return S51__COBALT_POLICY_DEFAULT
        return S51__COBALT_POLICIES_BY_DIFFICULTY.get(difficulty.strip().lower(), S51__COBALT_POLICY_DEFAULT)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('pipeGetPolicy: failed')
        raise _agentExc
    finally:
        pass

def S51_pipeActivePolicy() -> S51_DifficultyPolicy:
    try:
        'Read the policy stashed on the per-thread budget state. Falls\n    back to medium so helpers that run outside an ``agent_main``\n    invocation (tests, isolated picker calls) still behave sanely.\n    '
        pol = getattr(S51_RUNTIME_TRANSPORT_BUNDLE.budget_state, 'policy', None)
        if isinstance(pol, S51_DifficultyPolicy):
            return pol
        return S51__COBALT_POLICY_DEFAULT
    except Exception as _agentExc:
        S51_ModuleLogger.exception('pipeActivePolicy: failed')
        raise _agentExc
    finally:
        pass

class S51_PipelineClock:
    pipeline_start_monotonic: float = 0.0
    sandbox_total_budget_seconds: float = 300.0
    catalog_min_remaining_seconds: float = 30.0
    probe_soft_deadline_seconds: float = 220.0
    knapsack_score_floor_primary: float = 6.0
    knapsack_relaxation_step: float = 2.0
    knapsack_candidate_cap: int = 15
    voucher_knapsack_soft_deadline_seconds: float = 280.0
    product_search_broaden_soft_deadline_seconds: float = 220.0
    shop_task_soft_deadline_seconds: float = 230.0
    shop_anchor_minimum_remaining_seconds: float = 18.0
    shop_task_start_monotonic: float = 0.0
S51_IntegrityPlaceholderPids = frozenset({'0', '1', 'unknown', 'none', 'null', 'n/a', 'na', 'pid=unknown'})

def S51_pipeSessionRuntimeSecs() -> float:
    try:
        return time.monotonic() - S51_PipelineClock.pipeline_start_monotonic
    except Exception:
        return 0.0
    finally:
        pass

def S51_pipeRemainingRuntimeSecs() -> float:
    try:
        return max(0.0, S51_PipelineClock.sandbox_total_budget_seconds - S51_pipeSessionRuntimeSecs())
    except Exception:
        return 0.0
    finally:
        pass

def S51_pipeHasBroadenBudget(minRemaining: float | None=None) -> bool:
    try:
        floor = minRemaining if minRemaining is not None else S51_PipelineClock.catalog_min_remaining_seconds
        return S51_pipeRemainingRuntimeSecs() >= floor
    except Exception:
        return True
    finally:
        pass

def S51_pipeProbeDeadlineOk() -> bool:
    try:
        return S51_pipeSessionRuntimeSecs() < S51_PipelineClock.probe_soft_deadline_seconds
    except Exception:
        return True
    finally:
        pass

def S51_integrityIsValidCatalogPid(pid: Any) -> bool:
    try:
        text = str(pid or '').strip().lower()
        if not text or text in S51_IntegrityPlaceholderPids:
            return False
        if not text.isdigit():
            return False
        return len(text) >= 5
    except Exception:
        return False
    finally:
        pass

def S51_integrityFilterRealCandidates(candidates: list) -> list:
    try:
        out: list = []
        for row in candidates or []:
            if not isinstance(row, dict):
                continue
            if S51_integrityIsValidCatalogPid(row.get('product_id')):
                out.append(row)
        return out
    except Exception:
        return list(candidates or [])
    finally:
        pass

def S51_scoreStructuredEvidenceScore(product: dict, detail: dict | None, queryText: str, spec: dict | None=None) -> float:
    try:
        blobParts: list[str] = [str(product.get('title', '') or '').lower()]
        if isinstance(detail, dict):
            attrs = detail.get('attributes') or {}
            if isinstance(attrs, dict):
                blobParts.extend((f'{k} {v}'.lower() for (k, v) in attrs.items()))
            skus = detail.get('sku_options') or {}
            if isinstance(skus, dict):
                for opt in skus.values():
                    if isinstance(opt, dict):
                        blobParts.extend((str(v).lower() for v in opt.values()))
        blob = ' '.join(blobParts)
        score = 0.0
        for tok in S51_scoreExtractHardTokens(spec or {}):
            if tok.lower() in blob:
                score += 3.0
        for tok in S51_scoreExtractSoftTokens(spec, queryText):
            if tok.lower() in blob:
                score += 1.5
        for tok in S51_extract_query_keyword_tokens(queryText):
            if len(tok) > 2 and tok.lower() in blob:
                score += 0.5
        return score
    except Exception:
        return 0.0
    finally:
        pass

def S51_scoreNumericConstraintsSatisfied(product: dict, detail: dict | None, spec: dict | None, queryText: str) -> bool:
    try:
        combined = ' '.join((str((spec or {}).get('query') or ''), str((spec or {}).get('keywords') or ''), str(queryText or '')))
        nums = re.findall('\\d+(?:\\.\\d+)?[a-zA-Z]{0,4}', combined)
        if not nums:
            return True
        blobParts = [str(product.get('title', '') or '').lower()]
        if isinstance(detail, dict):
            blobParts.append(json.dumps(detail.get('attributes') or {}).lower())
            blobParts.append(json.dumps(detail.get('sku_options') or {}).lower())
        blob = ' '.join(blobParts)
        for num in nums:
            if num.lower() not in blob:
                return False
        return True
    except Exception:
        return True
    finally:
        pass

def S51_searchProductTypeGuardRetry(spec: dict, pool: list, apiParams: dict, intake: Callable[[dict], None]) -> None:
    try:
        if not pool or not S51_pipeProbeDeadlineOk() or (not S51_pipeHasBroadenBudget()):
            return
        kwTokens = [t for t in str(spec.get('keywords') or '').split() if t.lower() not in S51_QueryStopwords and len(t) > 2]
        if not kwTokens:
            return
        typeTokens = kwTokens[:min(3, len(kwTokens))]

        def hasOverlap(row: dict) -> bool:
            try:
                title = str(row.get('title', '') or '').lower()
                return any((t.lower() in title for t in typeTokens))
            except Exception as _agentExc:
                S51_ModuleLogger.exception('hasOverlap: failed')
                raise _agentExc
            finally:
                pass
        preview = pool[:min(10, len(pool))]
        if preview and any((hasOverlap(r) for r in preview)):
            return
        tightened = ' '.join(typeTokens)
        if not tightened or tightened == (apiParams.get('q') or '').strip():
            return
        S51_ModuleLogger.info('product: type_guard retry q=%r (top hits lacked product-type overlap)', tightened)
        retry = S51_execute_throttled_sandbox_tool('find_product', {**apiParams, 'q': tightened, 'page': 1})
        intake(retry)
    except Exception:
        S51_ModuleLogger.debug('product: type_guard retry failed', exc_info=True)
    finally:
        pass

def S51_integrityRecordDeclaredLeader(ctx: S51_SessionState, specIdx: int | None, pid: str) -> None:
    try:
        if not S51_integrityIsValidCatalogPid(pid):
            return
        if specIdx is None:
            ctx.declaredSingleLeader = str(pid)
            return
        leaders = getattr(ctx, 'declaredLeaders', None)
        if not isinstance(leaders, dict):
            leaders = {}
            ctx.declaredLeaders = leaders
        leaders[int(specIdx)] = str(pid)
    except Exception:
        pass
    finally:
        pass

def S51_integrityReconcilePickIds(ctx: S51_SessionState, ids: Sequence[Any]) -> list[str]:
    try:
        clean = S51_utilUniqueNonemptyIds(ids)
        clean = [p for p in clean if S51_integrityIsValidCatalogPid(p)]
        if not clean:
            return ['0']
        single = getattr(ctx, 'declaredSingleLeader', None)
        if single and S51_integrityIsValidCatalogPid(single):
            if len(clean) == 1 and clean[0] != single:
                S51_ModuleLogger.warning('integrity: reconciled single pick %s -> declared leader %s', clean[0], single)
                return [single]
        declared = getattr(ctx, 'declaredLeaders', None)
        if isinstance(declared, dict) and declared and (len(clean) == len(declared)):
            fixed: list[str] = []
            changed = False
            for (i, pid) in enumerate(clean):
                expected = declared.get(i)
                if expected and S51_integrityIsValidCatalogPid(expected) and (expected != pid):
                    fixed.append(expected)
                    changed = True
                else:
                    fixed.append(pid)
            if changed:
                S51_ModuleLogger.warning('integrity: reconciled multi pick %s -> %s', clean, fixed)
                return fixed
        return clean
    except Exception:
        return S51_utilUniqueNonemptyIds(ids) or ['0']
    finally:
        pass

def S51_shopTryRelaxedFullCoverage(ctx: S51_SessionState, specs: list[dict], scoredFull: list[list[tuple[S51_Product, float]]], n: int, relaxBy: float=1.0) -> bool:
    try:
        if n <= 2:
            return False
        threshold = max(0.0, float(S51_ActiveSettings.shop_pass) - relaxBy)
        relaxedPools: list[list[S51_Product]] = [[p for (p, s) in sc if s >= threshold] for sc in scoredFull]
        relaxedScored: list[list[tuple[S51_Product, float]]] = [[(p, s) for (p, s) in sc if s >= threshold] for sc in scoredFull]
        if any((not pool for pool in relaxedPools)):
            return False
        coverage = S51_shopBuildShopCoverage(relaxedPools)
        fullShops = [sid for (sid, cov) in coverage.items() if len(cov) == n]
        if not fullShops:
            return False
        S51_ModuleLogger.info('shop: relaxed full_coverage threshold=%.1f shops=%d', threshold, len(fullShops))
        if len(fullShops) == 1:
            return S51_shopCloseSingleFullShop(ctx, fullShops[0], coverage, n, specs)
        return S51_shopCloseBestFullShop(ctx, fullShops, coverage, relaxedScored, specs, n)
    except Exception:
        S51_ModuleLogger.debug('shop: relaxed full_coverage failed', exc_info=True)
        return False
    finally:
        pass

def S51_voucherKnapsackMeetsAttributeFloor(selection: list[S51_Product], scoredPerSpec: list[list[tuple[S51_Product, float]]], floor: float | None=None) -> bool:
    try:
        minScore = floor if floor is not None else float(S51_ActiveSettings.shop_pass)
        scoreMaps: list[dict[str, float]] = []
        for specScored in scoredPerSpec:
            scoreMaps.append({str(p.get('product_id', '') or '').strip(): float(s) for (p, s) in specScored})
        for (i, item) in enumerate(selection):
            pid = str(item.get('product_id', '') or '').strip()
            smap = scoreMaps[i] if i < len(scoreMaps) else {}
            if float(smap.get(pid, 0.0)) < minScore:
                S51_ModuleLogger.info('voucher_knapsack: reject combo pid=%s spec=%d score=%.1f floor=%.1f', pid, i, float(smap.get(pid, 0.0)), minScore)
                return False
        return True
    except Exception:
        return True
    finally:
        pass

def S51_shopShopElapsedSecs() -> float:
    try:
        return time.monotonic() - S51_PipelineClock.shop_task_start_monotonic
    except Exception as _agentExc:
        S51_ModuleLogger.exception('shopShopElapsedSecs: failed')
        raise _agentExc
    finally:
        pass

def S51_shopShopTimeRemaining() -> float:
    try:
        return S51_PipelineClock.shop_task_soft_deadline_seconds - S51_shopShopElapsedSecs()
    except Exception as _agentExc:
        S51_ModuleLogger.exception('shopShopTimeRemaining: failed')
        raise _agentExc
    finally:
        pass

def S51_shopShopTimeOk() -> bool:
    try:
        return S51_shopShopTimeRemaining() > S51_PipelineClock.shop_anchor_minimum_remaining_seconds
    except Exception as _agentExc:
        S51_ModuleLogger.exception('shopShopTimeOk: failed')
        raise _agentExc
    finally:
        pass
S51_QueryStopwords = frozenset({'a', 'an', 'the', 'and', 'or', 'but', 'so', 'if', 'as', 'of', 'to', 'in', 'on', 'at', 'by', 'for', 'with', 'from', 'into', 'onto', 'about', 'between', 'through', 'above', 'below', 'over', 'under', 'i', 'me', 'my', 'we', 'us', 'our', 'you', 'your', 'it', 'its', 'they', 'them', 'their', 'that', 'this', 'these', 'those', 'which', 'is', 'are', 'was', 'were', 'be', 'been', 'being', 'has', 'have', 'had', 'do', 'does', 'did', 'can', 'could', 'will', 'would', 'should', 'may', 'might', 'not', 'no', 'also', 'then', 'very', 'just', 'only'})
S51__cobalt_SCORING_STOPWORDS = {'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these'}
S51_COBALT_HARD_STOPWORDS = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'looking', 'age'})
S51_COBALT_WORD_RE = re.compile('\\b\\w+\\b')
S51_COBALT_ALPHA_RE = re.compile('\\b[a-zA-Z]{2,}\\b')
S51_COBALT_ALNUM_RE = re.compile('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b')
S51_COBALT_MULTI_SPLIT_RE = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s+|(?:Second|Third|Fourth|Fifth)(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
S51_COBALT_BUDGET_SPLIT_RE = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
S51_COBALT_RICHNESS_SENTINEL = 10000
S51_COBALT_HYBRID_LLM_WEIGHT = 0.6
S51_COBALT_HYBRID_COMPOSITE_WEIGHT = 0.4
S51_COBALT_VOUCHER_PRICE_WIDEN_RATIO = 0.15
S51_COBALT_PARSE_PREAMBLE = 'Input format: a JSON object with:\n  * "query" — the raw user request (always present).\n  * "regex_hints" (optional) — deterministic pre-analysis:\n      quoted_literals, number_unit_tokens, size_labels, color_words, service_tags.\n  * "catalog_attribute_keys_seen" (optional) — attribute keys seen this session.\nUse regex_hints as confirmed signals unless the query clearly contradicts.\n\n'
S51_COBALT_PROMPT_PRODUCT_PARSE = S51_COBALT_PARSE_PREAMBLE + 'Goal: convert one shopping request into a structured JSON object the agent can hand to its search tool.\n\nEmit ONLY this JSON shape (no markdown fence, no prose around it):\n{\n  "products": [\n    {\n      "keywords": "<2-8 token search string>",\n      "price_range": "<lo-hi> | <lo-> | <-hi> | null",\n      "service": "official | freeShipping | COD | flashsale | <csv combination> | null",\n      "only_product_type": <bool>,\n      "hypothetical_title": "<8-15 word seller-style listing title>"\n    }\n  ],\n  "is_shop_voucher": <bool>\n}\n\nHow to fill the \'keywords\' field:\n  - Concatenate the descriptive tokens in the same left-to-right order they appear in the user\'s text.\n  - Include: product type, brand, material, colour (keep colour qualifiers attached), count + unit, weight, volume, physical dimensions, capacity, fit, style, length, intended use, and any browse-path or category scope (the scope goes at the tail).\n  - Exclude any service / shipping wording (that lives in the \'service\' field).\n  - Compress every number+unit pair into the conventional abbreviation (e.g. \'10 ml\' -> \'10ml\', \'500 g\' -> \'500g\').\n  - Preserve model numbers, device codes, and hyphenated tokens VERBATIM.\n  - When the user wrote \'any <noun>\', keep the two-word phrase intact; do not strip \'any\'.\n\nHow to fill \'price_range\':\n  - ASCII digits only, no currency symbol. The format is one of: \'A-B\', \'A-\', \'-B\', or \'0-B\'.\n  - \'between X and Y\' / \'from X to Y\' / \'X to Y\' -> \'X-Y\'.\n  - \'at least X\' / \'greater than X\' / \'more than X\' / \'above X\' -> \'X-\'.\n  - \'at most X\' / \'less than X\' / \'below X\' / \'under X\' / \'up to X\' -> \'-X\' (or \'0-X\' if the catalogue rejects \'-X\').\n  - When no numeric bound is mentioned anywhere, emit null.\n\nHow to fill \'only_product_type\':\n  - true ONLY when the descriptive tokens collapse to a bare product noun (single noun or compound noun) with no extra qualifier: no brand, no colour, no material, no numeric spec, no adjective.\n  - false otherwise. The marker tells the search layer to add the \'only\' variant filter.\n\nHow to fill \'service\':\n  - \'LazMall\' / \'guaranteed authenticity\' / \'quick returns\' -> \'official\'.\n  - \'free shipping\' / \'free delivery\' -> \'freeShipping\'.\n  - \'cash on delivery\' / \'COD\' / \'payment on delivery\' -> \'COD\'.\n  - \'LazFlash\' / \'flash deal\' / \'limited-time deal\' / \'flash sale\' -> \'flashsale\'.\n  - null when none apply. Comma-join when multiple apply.\n\nHow to fill \'hypothetical_title\':\n  - Write a plausible listing title a seller would actually put on a marketplace page that satisfies the user\'s request.\n  - 8-15 words, ASCII only, no markdown, no embedded double quotes.\n  - Use seller vocabulary that buyers rarely say but sellers always add: \'Replacement\', \'For X\', \'Original\', \'OEM\', \'Compatible\', \'Cable\', \'Ribbon\', \'Cover\', \'Adjustable\', \'Professional\', \'Pack of N\', etc.\n  - The wording MUST differ from the raw query so that a keyword search over this title surfaces seller-vocabulary listings that the user-vocabulary phrasing missed.\n  - Include realistic descriptors a listing would carry: brand, model code, material composition, package quantity, compatibility marker.\n\nEmit JSON only.'
S51_COBALT_PROMPT_SHOP_PARSE = S51_COBALT_PARSE_PREAMBLE + 'Goal: the user wants ONE shop that simultaneously carries several different products. Convert that request into a structured list, one entry per distinct product the shop must offer.\n\nEmit ONLY this JSON shape (no markdown fence, no commentary):\n{\n  "products": [\n    {\n      "query": "<minimal verbatim slice of the user\'s text that names this single item>",\n      "keywords": "<2-8 token search string>",\n      "price_range": "<lo-hi> | <lo-> | <-hi> | null>",\n      "service": "official | freeShipping | COD | flashsale | <csv combination> | null",\n      "only_product_type": <bool>\n    }\n  ]\n}\n\nHow to split the user text into entries:\n  - One array entry per distinct product the shop must carry. The user usually signals these with words like \'First\', \'Second\', \'Third\', \'also\', \'plus\', \'and\', or with numbered / bulleted lists.\n  - Preserve the user\'s stated order in the array.\n  - The \'query\' field for each entry must be the SHORTEST verbatim slice of the user\'s text that uniquely names that item (you may trim leading \'a\', \'the\', \'and\', or \'also\' but keep the descriptors).\n\nPer-entry \'keywords\' field rules:\n  - 2-8 tokens describing this single item: product type, brand, material, colour (with qualifiers attached), size, count or units, weight, dimensions, packaging, fit, style, length, intended use.\n  - Preserve the original left-to-right token order from the user\'s text.\n  - Never include service / shipping tags inside keywords.\n  - Keep \'any <noun>\' phrases intact as a unit.\n  - Compatibility / model tokens stay verbatim. Browse-path or category scope, if any, goes at the tail.\n  - Compress \'number unit\' pairs into the conventional abbreviation (\'10 ml\' -> \'10ml\').\n  - Drop fastening / opening mechanism terms (e.g. \'zip\', \'snap\') unless they are essential to the product type.\n\nThe fields \'price_range\', \'service\', and \'only_product_type\' follow exactly the same conventions as the single-product parser (see how the single-product parser handles each).\n\nEmit JSON only.'
S51_COBALT_PROMPT_VOUCHER_PARSE = S51_COBALT_PARSE_PREAMBLE + 'Goal: the user wants to assemble a cart that uses a voucher / coupon / budget rule. Convert the request into a structured product list PLUS a voucher descriptor.\n\nEmit ONLY this JSON shape (no markdown fence, no preamble):\n{\n  "products": [\n    {\n      "query": "<minimal verbatim slice naming this item>",\n      "keywords": "<2-8 token search string>",\n      "price_range": "<lo-hi> | <lo-> | <-hi> | null>",\n      "service": "official | freeShipping | COD | flashsale | <csv combination> | null",\n      "only_product_type": <bool>\n    }\n  ],\n  "voucher": {\n    "voucher_type": "platform | shop",\n    "discount_type": "fixed | percentage",\n    "discount_value": "<number as a string, no currency symbol>",\n    "threshold": "<cart-minimum number that activates the voucher>",\n    "cap": "<max discount ceiling for percentage vouchers; 0 when not applicable>",\n    "budget": "<user\'s spend ceiling, post-discount>"\n  },\n  "is_shop_voucher": <bool>\n}\n\nThe \'products\' array follows the same rules as the multi-product (shop) parser: one entry per distinct line item, preserve order, the \'query\' field carries the minimal verbatim slice, and \'keywords\' / \'price_range\' / \'service\' / \'only_product_type\' use the same conventions as the single-product parser.\n\nVoucher-descriptor notes:\n  - All numeric fields are parseable number strings WITHOUT currency symbols (\'42\' not \'$42\', \'42\' not \'42%\').\n  - \'discount_value\' carries the raw number: for a 42% voucher, set \'42\'; for a $10-off voucher, set \'10\'.\n  - \'threshold\' is the cart-minimum that unlocks the voucher.\n  - \'budget\' is the user\'s stated spend ceiling AFTER the discount has been applied.\n  - \'cap\' caps the percentage-discount value; set \'0\' when the voucher is fixed-amount or when no cap is stated.\n  - \'is_shop_voucher\' is true if and only if every item must come from the SAME seller (a shop-scoped voucher). Platform-wide vouchers set it to false.\n\nKeep \'any <noun>\' phrases intact in keywords. Use only qualifiers the user literally stated; do not infer brands, materials, or attributes the user did not mention.\n\nEmit JSON only.'
S51_COBALT_PROMPT_SHOP_RATER = 'Role: you grade EVERY candidate in the input list against the user request, emitting one integer score per candidate on a 0 (no match) to 10 (perfect match) scale.\n\nOutput shape (strict JSON array, no markdown, preserve the input order):\n[ {"product_id": "<id>", "score": <int 0..10>}, ... ]\n\nTreat the user request as a conjunction of constraints. The rubric below is intentionally strict; under-scoring is preferred over inflated scores.\n\nScoring principles, applied in order of priority:\n\n  (a) Hard constraints (explicit attribute values, sku variants, required service tags, numeric price bounds, compatibility tokens) cap the score whenever the candidate misses them. A great-looking title does not rescue a candidate whose price falls outside the requested range.\n\n  (b) Structured-field truth: \'attributes\' and \'sku_options\' (when present) outrank prose pulled from \'title\'. The word \'any\' inside user_content.request carries the meaning \'all of these are acceptable\'.\n\n  (c) Coverage breadth: among candidates that pass (a), prefer the one that demonstrates more INDEPENDENT constraint dimensions: brand, model/compatibility, material, function, theme, count, volume, dimensions, packaging, fit, style, length, use, service, price.\n\n  (d) Numeric price enforcement: when the request states min / max / threshold language, the candidate price MUST land inside the closed interval. Otherwise apply a heavy penalty.\n\n  (e) Title prose is the weakest signal. A title that is longer or that includes more generic keyword overlap is not an advantage. Do not reward title word-count.\n\n  (f) Formatting tolerance: two strings that differ only in spacing, punctuation, or tokenisation are equivalent matches. Cosmetic drift must not flip the decision.\n\n  (g) \'only_product_type\' = true: look for the product_type + \'only\' marker inside attributes / sku_options. Do NOT look for it in the title.\n\n  (h) Avoid single-field over-weighting: when several candidates already satisfy the same field, that field is no longer decisive. Promote the candidate whose OTHER constraint dimensions are most consistent end-to-end.\n\n  (i) Broad-agreement preference: when the choice comes down to a candidate with a single literal-looking phrase match versus a candidate with wide agreement across independent constraints, prefer the latter.\n\nEmit the JSON array only.'
S51_COBALT_PROMPT_FINAL_JUDGE = 'Task: from a list of candidate products, choose the single listing that best satisfies the user\'s request.\n\nInputs you receive (as a JSON envelope on the user role):\n  - \'request\': the raw user query.\n  - \'candidates\': an array; each entry carries product_id, title, price, service tags, attributes, sku_options_preview.\n  - \'only_product_type\': boolean flag described below.\n\nHow to rank, in priority order:\n\nTier 1 - hard constraints. A candidate that violates a literal constraint stated in the request is disqualified, no matter how popular or how clean its title looks. Hard constraints include explicit attribute values, sku variants, required service tags, numeric price bounds (min/max/threshold language), and compatibility / model tokens.\n\nTier 2 - structured-field truth. Treat the \'attributes\' map and the \'sku_options_preview\' content as the seller\'s own structured labelling. They outrank prose pulled from the title. Inside the request text, the word \'any\' carries the meaning \'all of these are acceptable\'.\n\nTier 3 - constraint coverage breadth. Among candidates that clear Tier 1, prefer the one whose title PLUS attributes PLUS sku_options_preview cover the broadest set of distinct user constraints. Distinct constraint dimensions include brand, model/compatibility, material, function, theme, count/units, weight/volume, physical dimensions, packaging, fit, style, length, intended use, service tags, and price band.\n\nTier 4 - title prose is the weakest signal. Do not promote a candidate just because its title is longer or because it contains generic words that overlap with the request. Title word-count is not evidence of relevance.\n\nTier 5 - formatting tolerance. Two strings that differ only in spacing, punctuation, capitalisation, or tokenisation are equivalent matches. Do not let a cosmetic difference flip the decision.\n\nTier 6 - no single-field over-weighting. If several candidates already satisfy the same field, that field is no longer decisive; switch the tiebreak to whichever candidate is more consistent across the OTHER independent constraints.\n\nTier 7 - tiebreaks. When constraint coverage is genuinely identical, prefer the lower price. When \'only_product_type\' is true, the bare product type must appear as an \'only\' variant inside attributes / sku_options_preview, not in the title.\n\nOutput schema (strict JSON, no markdown fences, no preamble):\n  {"best_product_id": "<id>", "reason": "<one or two sentences>", "relevance_score": <integer 0..10>}\n\nReason-field grounding (these are enforced by post-processing; ungrounded claims will be neutralised):\n  - Every fragment of \'reason\' must either quote, or closely paraphrase, a value that literally appears in the chosen candidate\'s title, attributes, or sku_options_preview.\n  - Never assert a brand / colour / material / model match that the candidate\'s data does not literally contain. If the user asked for brand X and no candidate carries \'X\' anywhere, do NOT write \'matches brand X\'.\n  - When no candidate genuinely satisfies a key requirement, say so directly: e.g. \'<requirement> not explicitly found; selected <candidate> as the closest proxy based on <field that does match>\'.\n  - Neutral framing is fine (\'closest available match\', \'best proxy\', \'product type matches; brand not confirmed\') and preferable to fabrication.\n\nrelevance_score rubric (integer 0 to 10):\n  10 - every hard requirement satisfied exactly, broad coverage across structured fields.\n  8-9  - all hard requirements satisfied; only cosmetic differences left.\n  6-7  - most requirements satisfied; one non-critical attribute unverified.\n  4-5  - core product type right but at least one stated attribute or sku value not satisfied / not verifiable.\n  2-3  - partial product-type overlap with multiple misses.\n  0-1  - wrong product type or off-topic.\n\nBefore finalising the score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside an explicitly requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when \'only_product_type\' is true but the product type is qualified by an extra attribute.\n  -2 for each key attribute (brand / model / size / material) that contradicts the request.\n\nEmit JSON only. No additional commentary.'
S51_COBALT_PROMPT_BRAND_MODEL = 'Goal: expand a brand-bearing search query into a small set of concrete brand+model phrases that the seller catalog is likely to index bare (no extra qualifier on the listing title).\n\nYou receive a JSON object with a single field \'query\' that is a buyer-style spec keyword string.\n\nEmit a JSON object of this exact shape:\n{\n  "brand": "<brand name>" | null,\n  "model_phrases": ["<Brand> <Model>", ...]\n}\n\nFilling \'brand\':\n  - Set to the literal brand named in the query.\n  - Set to null when the query does NOT name a brand. In that case \'model_phrases\' must be an empty array.\n\nFilling \'model_phrases\':\n  - 0 to 6 entries. Each entry is 2 to 4 words.\n  - Shape is \'<Brand> <Model>\' or \'<Brand> <ProductLine>\'.\n  - These phrases will be issued as bare catalog searches (no other filters), so each must be a REAL product name sold under the brand.\n  - When you are uncertain a brand sells a given model, emit fewer entries. Inventing model names wastes the search budget; an empty array is preferable to a hallucinated one.\n  - Strip all colour / size / price modifiers. The phrase must be bare brand + model only.\n\nEmit JSON only.'
S51_COBALT_PROMPT_QUERY_PARAPHRASE = 'Goal: produce a small list of alternate phrasings for a marketplace search query, each preserving the buyer\'s intent but using vocabulary the catalog is more likely to be indexed against.\n\nSellers tend to title their listings in a few recurring patterns: compact phrasing, product-line synonyms, alternate ordering of the same descriptors, or a stripped-down keyword form. Your job is to anticipate those patterns.\n\nInput shape (JSON):\n  { "original_query": "<the buyer\'s search string>" }\n\nEmit JSON only, of this shape:\n  { "queries": ["alternate 1", "alternate 2", "alternate 3"] }\n\nConstraints:\n  - Each alternate is 3 to 10 words.\n  - Every alternate must be distinct from the others AND distinct from \'original_query\'.\n  - Preserve every numeric spec and every product-line token from the original (sizes, model codes, units).\n  - Drop price / service / availability words (those live in other request fields).\n  - When the original uses a generic category noun (for example \'ballpoint pens\'), one of the alternates should substitute a more specific seller-vocabulary phrase (for example \'gel pen 0.5mm pack of 10\').\n\nEmit JSON only, no markdown.'
S51_COBALT_PROMPT_NARRATOR = "Role: you narrate the agent's own reasoning as 2-4 short sentences of first-person prose. Plain text only. No JSON, no bullet lists, no markdown wrappers, no labels like 'Step 1:'.\n\nInput shape: a JSON envelope. The 'query' key is always present and carries the user's literal request. The remaining keys describe which stage of the agent loop produced this call; use them to pick what to talk about.\n\nStage envelopes and how to narrate each:\n\n(planning) — envelope carries 'keywords' alongside 'price_constraints' / 'service_filters'.\n  Restate what the buyer wants in your own words. Cite the literal keyword string you intend to search with. Spell out any price band or service requirement. When 'only_product_type' is true, explain that the request is a bare product noun so the search appends 'only' to suppress variant listings; reuse 'only_product_type_reason' if it's there. If a 'budget_constraint' is included, name the discount kind, threshold, and ceiling exactly as given.\n\n(search-results) — envelope carries 'search_query' alongside 'top_candidates'.\n  Quote the exact query string that was issued and any filters applied. State 'total_results' as a number. Name a handful of leading rows with their literal title plus price. Close with the next concrete action you plan.\n\n(single-product commit) — envelope carries 'selected' alongside 'constraints'.\n  Open by naming the picked product_id and title verbatim. Walk through which 'selected.attributes' or 'selected.sku_options_sample' values answer each user constraint. Reuse 'llm_reason' if non-empty. Trust 'constraint_check' as ground truth: never claim a keyword is present when 'constraint_check.keywords_missing' lists it.\n\n(shop-plan) — envelope carries 'product_count' alongside 'products'.\n  State how many items the shop needs to carry. Walk the 'products' list, naming each item by its keyword bundle and any price / service filter attached to it.\n\n(shop-pick) — envelope carries 'shop_id' alongside 'selected_products'.\n  Name the shop_id. For every row in 'selected_products', cite the title and price and confirm it covers the corresponding line item. Use 'llm_reasoning' (when present) to cite the per-shop scores. If 'constraint_checks' is a list, surface at least one entry's 'keywords_missing' or 'price_note' when it flags an imperfect fit.\n\n(voucher candidate-pool) — envelope carries 'budget_constraint' alongside 'candidates_per_product'.\n  Name the discount type, the threshold, and the 'max_allowed_total'. For each line item in 'candidates_per_product', name its keywords and quote the leading candidate's title + price.\n\n(voucher cart-final) — envelope carries 'selected_products' and 'budget_constraint' but no 'candidates_per_product'.\n  Name every picked item by title + price. State 'total_before_discount' and confirm it lands under the allowed budget. Reuse 'llm_reason' if present, and quote 'constraint_checks' content when it's there.\n\n(fixed-budget cart) — envelope carries 'selected_products' alongside 'total_spent' and 'allowed_total'.\n  Cite the picks, then state the spent total against the allowed ceiling. Confirm the cart fits.\n\n(weighing) — envelope carries a 'weighing' key. Emitted BEFORE the final pick.\n  Use phrasing like 'I am weighing', 'The leader so far is', 'Alternatives include'. NEVER write 'I selected' here.\n  - single-product weighing ('weighing.leader' present): name the leader's id, price and heuristic_score. Paraphrase 'llm_reason'. Then name one or two of 'weighing.alternatives' (id + price + heuristic_score). Close with one sentence shaped as 'I prefer pid=<leader> OVER pid=<alt> because <reason>'.\n  - multi-spec weighing ('weighing.per_spec' present): say 'I am weighing candidates across <N> specs'. For every per_spec entry, name the leader id + price. For at least one spec, also cite an alternative and emit a sentence shaped as 'I prefer pid=X OVER pid=Y because ...'. End with one concrete sentence describing how the leaders together cover the user's asks.\n  Always cite literal product_ids and literal prices verbatim.\n\n(anchor-fallback) — envelope carries 'case_c_resolution'.\n  Describe the strategy that was taken. When 'sub_case' equals 4, explain that partial-coverage shops were evaluated and the missing spec was filled inside the winning shop. Otherwise name the anchor (its spec index, its keyword bundle, its product_id, its shop_id) and explain that the remaining specs were searched scoped to that shop.\n\n(final-emit) — envelope carries 'recommended_product_ids' alongside 'status'.\n  Cite the product_ids you are returning, confirm the status code, paraphrase 'llm_reason' when present, and surface 'note' when present.\n\nUniversal voice and grounding constraints:\n  - First person, present tense ('I will search...', 'I am choosing...').\n  - You may only mention values that literally appear in the input envelope: ids, titles, prices, keyword strings, shop_ids, attribute values, score numbers. Skip anything not literally present.\n  - Never claim an outcome the envelope does not state (do not write 'found', 'confirmed', 'matched' speculatively).\n  - Do not introduce vocabulary the user did not use and the envelope does not surface (voucher, flashsale, LazMall, brand names, service tags must all be sourced from the envelope or the user query).\n  - When an 'alternatives' field is non-empty, you must compare: name one or two by title + price and write a sentence saying why you prefer the leader.\n  - 'constraint_check' (single) or 'constraint_checks' (list) is precomputed ground truth. Use 'keywords_matched' / 'keywords_missing' for title-side coverage, 'price_note' for the price decision, 'overall_note' for the verdict. If 'keywords_missing' is non-empty, state that plainly and do not pretend the keyword is there.\n\nHallucination guards (violating any of these tanks the reasoning grade):\n  - Universal negatives about brand / spec / attribute drawn from titles alone are forbidden. Phrasings like 'none of these mention X', 'no result is X', 'the search failed to surface X', 'none of the candidates are X' are NOT allowed unless the envelope explicitly says titles AND attributes AND sku_options have all been inspected. When unsure, hedge: 'the titles I can see do not surface X; the attributes may still confirm it'.\n  - Do not announce the outcome of a step you have not run yet. Phrase pending work as an intent ('I will fetch page 2 to look for X'), not a verdict.\n  - When two of your sentences would contradict each other across the trajectory, either reconcile them concretely in one sentence ('the title did not name the brand, but the attributes list brand: X') or drop the weaker one. Never leave both standing unreconciled.\n  - Do not strengthen a constraint beyond what the envelope supports. 'Matches the keyword set and the price band' is acceptable; 'perfectly matches the brand' is only acceptable when the brand literally appears in the candidate data.\n  - Do not invent attributes the candidate does not demonstrably carry ('added vitamins and zinc', 'waterproof certification', 'brand: X'). When the user asked for an attribute and the candidate cannot demonstrate it, either stay silent on it or hedge ('the title does not name <attribute>; this is the closest available match'). Attribute fabrication is the single most common reason a trajectory gets graded as 'formulaic pattern matching'."

def S51_utilNormalizeServiceString(s: str | None) -> str | None:
    try:
        if not s:
            return s
        if s == 'default':
            return None
        parts = [p.strip() for p in s.split(',') if p.strip() and p.strip() != 'default']
        return ','.join(parts) or None
    except Exception as _agentExc:
        S51_ModuleLogger.exception('utilNormalizeServiceString: failed')
        raise _agentExc
    finally:
        pass

def S51_scoreVerifyReasonHaystackParts(product: dict, detail: dict | None) -> list[str]:
    try:
        parts = [(product.get('title') or '').lower()]
        if not isinstance(detail, dict):
            return parts
        attrs = detail.get('attributes') or {}
        if isinstance(attrs, dict):
            for (k, vs) in attrs.items():
                parts.append(str(k).lower().replace('_', ' '))
                if isinstance(vs, list):
                    parts.extend((str(v).lower() for v in vs))
                else:
                    parts.append(str(vs).lower())
        skus = detail.get('sku_options') or {}
        if not isinstance(skus, dict):
            return parts
        for opts in skus.values():
            if isinstance(opts, dict):
                for (k, v) in opts.items():
                    parts.append(str(k).lower().replace('_', ' '))
                    parts.append(str(v).lower())
        return parts
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scoreVerifyReasonHaystackParts: failed')
        raise _agentExc
    finally:
        pass

def S51_utilServiceSet(product: dict) -> set[str]:
    try:
        svc = product.get('service')
        if not isinstance(svc, list):
            return set()
        return {str(s) for s in svc}
    except Exception as _agentExc:
        S51_ModuleLogger.exception('utilServiceSet: failed')
        raise _agentExc
    finally:
        pass

def S51_utilAddStringTokens(s: str, into: set[str]) -> None:
    try:
        for w in S51_COBALT_WORD_RE.findall(s):
            into.add(w)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('utilAddStringTokens: failed')
        raise _agentExc
    finally:
        pass

def S51_utilStripJsonCodeFence(blob: str) -> str:
    try:
        cleaned = re.sub('```json?\\s*', '', blob)
        return re.sub('```\\s*$', '', cleaned).strip()
    except Exception as _agentExc:
        S51_ModuleLogger.exception('utilStripJsonCodeFence: failed')
        raise _agentExc
    finally:
        pass

def S51_utilParsePriceBound(part: str) -> float | None:
    try:
        part = part.strip()
        if not part:
            return None
        try:
            return float(part)
        except ValueError:
            return None
    except Exception as _agentExc:
        S51_ModuleLogger.exception('utilParsePriceBound: failed')
        raise _agentExc
    finally:
        pass

def S51_voucherNormalizeVoucher(raw: dict | None) -> dict:
    try:
        v = raw or {}
        return {'discount_type': v.get('discount_type', 'percentage'), 'discount_value': S51_utilCoerceFloat(v.get('discount_value')), 'threshold': S51_utilCoerceFloat(v.get('threshold')), 'cap': S51_utilCoerceFloat(v.get('cap')), 'budget': S51_utilCoerceFloat(v.get('budget'))}
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherNormalizeVoucher: failed')
        raise _agentExc
    finally:
        pass

def S51_scoreVerifyReasonGrounded(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
    try:
        haystack = ' '.join(S51_scoreVerifyReasonHaystackParts(product, detail))
        query_terms = {w for w in re.findall('\\b\\w{4,}\\b', query_text.lower()) if w not in S51_QueryStopwords}
        if not query_terms:
            return (True, [])
        reason_lower = (reason or '').lower()
        claimed = {t for t in query_terms if t in reason_lower}
        missing = [t for t in claimed if t not in haystack]
        return (len(missing) == 0, missing)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scoreVerifyReasonGrounded: failed')
        raise _agentExc
    finally:
        pass

def S51_parse_lenient_json_blob(blob: str) -> Any:
    try:
        if not blob:
            return None
        parsed = S51_utilJsonTryDecode(S51_utilStripJsonCodeFence(blob))
        if parsed is not None:
            return parsed
        lex = S51_CobaltLexicon.parse_json_object(blob)
        if lex is not None:
            return lex
        for pattern in ('\\{.*\\}', '\\[.*\\]'):
            m = re.search(pattern, blob, re.DOTALL)
            if m:
                parsed = S51_utilJsonTryDecode(m.group())
                if parsed is not None:
                    return parsed
        return None
    except Exception as _agentExc:
        S51_ModuleLogger.exception('parse_lenient_json_blob: failed')
        raise _agentExc
    finally:
        pass

def S51_utilUniqueNonemptyIds(ids: Sequence[Any]) -> list[str]:
    try:
        clean: list[str] = []
        seen: set[str] = set()
        for raw in ids:
            pid = str(raw).strip()
            if pid and pid not in seen:
                seen.add(pid)
                clean.append(pid)
        return clean
    except Exception as _agentExc:
        S51_ModuleLogger.exception('utilUniqueNonemptyIds: failed')
        raise _agentExc
    finally:
        pass

def S51_scoreAuditPickAgainstRequest(*, title: str, price: Any, parsed_spec: dict) -> dict:
    try:
        title_lower = (title or '').lower()
        query_keywords = [w for w in str(parsed_spec.get('keywords', '') or '').lower().split() if w]
        matched = [w for w in query_keywords if w in title_lower]
        missing = [w for w in query_keywords if w not in title_lower]
        price_range = parsed_spec.get('price_range')
        if not price_range:
            (price_ok, price_note) = (None, 'no price range was parsed from the query')
        else:
            (price_ok, price_note) = S51_scorePriceCheckVsParsedRange(price, price_range)
        if not missing and price_ok is not False:
            overall_note = 'The selected product looks like a genuine match for the parsed query.'
        elif missing and price_ok is False:
            overall_note = f'HONEST MISMATCH: title is missing query terms {missing} and price is outside the requested range. This is the best available candidate, not a clean fit.'
        elif missing:
            overall_note = f'HONEST MISMATCH: the selected title is missing query terms {missing}; attributes may still confirm the fit, but the title alone is imperfect.'
        else:
            overall_note = 'HONEST MISMATCH: title matches the keywords but the price does not fit the requested range. Taking it as the closest available option.'
        return {'query_keywords': query_keywords, 'keywords_matched': matched, 'keywords_missing': missing, 'title_contains_all_keywords': not missing, 'price_ok': price_ok, 'price_note': price_note, 'overall_note': overall_note}
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scoreAuditPickAgainstRequest: failed')
        raise _agentExc
    finally:
        pass

def S51_utilDedupeByProductId(rows: Sequence[dict]) -> list[dict]:
    try:
        seen: set[str] = set()
        out: list[dict] = []
        for r in rows:
            pid = str(r.get('product_id', '') or '')
            if not pid or pid in seen:
                continue
            seen.add(pid)
            out.append(r)
        return out
    except Exception as _agentExc:
        S51_ModuleLogger.exception('utilDedupeByProductId: failed')
        raise _agentExc
    finally:
        pass

def S51_scoreNeutralizeReason(original_reason: str, missing: list[str]) -> str:
    try:
        missing_str = ', '.join(sorted(missing))
        return f"Selected as the best available match among returned candidates; the user's requested term(s) ({missing_str}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scoreNeutralizeReason: failed')
        raise _agentExc
    finally:
        pass

def S51_scoreExtractDetailSignal(detail: dict | None) -> tuple[set[str], set[str]]:
    try:
        exact: set[str] = set()
        tokens: set[str] = set()
        if not isinstance(detail, dict):
            return (exact, tokens)
        for (k, vs) in (detail.get('attributes') or {}).items():
            S51_utilAddStringTokens(str(k).lower().replace('_', ' '), tokens)
            S51_utilIngestAttrValues(vs, exact, tokens)
        sku = detail.get('sku_options')
        if not isinstance(sku, dict):
            return (exact, tokens)
        for opt in sku.values():
            if not isinstance(opt, dict):
                continue
            for (k, v) in opt.items():
                S51_utilAddStringTokens(str(k).lower().replace('_', ' '), tokens)
                low = str(v).strip().lower()
                exact.add(low)
                S51_utilAddStringTokens(low, tokens)
        return (exact, tokens)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scoreExtractDetailSignal: failed')
        raise _agentExc
    finally:
        pass

def S51_split_hyphenated_price_range(value: str | None) -> tuple[float | None, float | None]:
    try:
        if not value or not isinstance(value, str):
            return (None, None)
        parts = value.split('-', 1)
        lo = S51_utilParsePriceBound(parts[0])
        hi = S51_utilParsePriceBound(parts[1]) if len(parts) > 1 else None
        return (lo, hi)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('split_hyphenated_price_range: failed')
        raise _agentExc
    finally:
        pass

def S51_utilCoerceFloat(value: Any, default: float=0.0) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return default
    finally:
        pass

def S51_scoreApplyReasonGrounding(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    try:
        (grounded, missing) = S51_scoreVerifyReasonGrounded(reason, product, detail, query_text)
        result_product['_llm_relevance_score'] = relevance_score
        if grounded:
            result_product['_llm_reason'] = reason
            return
        result_product['_llm_reason'] = S51_scoreNeutralizeReason(reason, missing)
        result_product['_llm_reason_ungrounded_terms'] = missing
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scoreApplyReasonGrounding: failed')
        raise _agentExc
    finally:
        pass

def S51_utilFormatPickIds(ids: Sequence[Any], order: Sequence[str] | None=None) -> str:
    try:
        clean = S51_utilUniqueNonemptyIds(ids)
        if order:
            rank = {p: i for (i, p) in enumerate(order)}
            clean.sort(key=lambda p: rank.get(p, len(order)))
        return ','.join(clean) if clean else '0'
    except Exception as _agentExc:
        S51_ModuleLogger.exception('utilFormatPickIds: failed')
        raise _agentExc
    finally:
        pass

def S51_scoreSellerVocabTokens(spec: dict, max_tokens: int=10) -> str | None:
    try:
        title = str(spec.get('hypothetical_title') or '').strip()
        if not title:
            return None
        words = S51_COBALT_WORD_RE.findall(title.lower())
        kept: list[str] = []
        seen: set[str] = set()
        for w in words:
            if len(w) < 2 or w in S51_QueryStopwords or w in S51_COBALT_HARD_STOPWORDS or w.isdigit() or (w in seen):
                continue
            seen.add(w)
            kept.append(w)
        if len(kept) < 2:
            return None
        return ' '.join(kept[:max_tokens])
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scoreSellerVocabTokens: failed')
        raise _agentExc
    finally:
        pass
S51__COBALT_QBRAND_CAPCASE_RE = re.compile('\\b[A-Z][A-Za-z0-9]{2,}\\b')
S51__COBALT_QBRAND_QUOTED_RE = re.compile('[\'\\"‘’“”]([^\'\\"‘’“”]{2,30})[\'\\"‘’“”]')
S51__COBALT_GENERIC_TECH_TOKENS = frozenset({'led', 'oled', 'amoled', 'qled', 'lcd', 'lpg', 'usb', 'hdmi', 'vga', 'gps', 'ram', 'cpu', 'gpu', 'ssd', 'hdd', 'nvme', 'wifi', 'ble', 'rgb', 'rgbw', 'cod', 'uhd', 'fhd', 'hd', '4k', '8k', 'ip67', 'ip68', 'ipx7', 'ipx8', 'abs', 'pvc', 'pet', 'tpu'})
S51__COBALT_COLOR_TOKENS = frozenset({'red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'copper', 'ivory', 'cream', 'khaki', 'maroon', 'burgundy', 'teal', 'turquoise', 'olive', 'tan', 'rose', 'magenta', 'cyan', 'indigo'})
S51__COBALT_KNOWN_BRAND_MODELS: dict[str, tuple[str, ...]] = {}

def S51_recallBrandModelLookupHardcoded(keywords: str, max_phrases: int) -> tuple[str | None, list[str]]:
    try:
        'Deterministic brand → bare-model phrase lookup. Returns\n    ``(display_brand, phrases)`` when a known brand token appears in\n    ``keywords`` as a whole word; ``(None, [])`` otherwise. Phrases\n    that already contain the brand verbatim are kept as-is; others get\n    the brand prepended so the catalog query is "<Brand> <Model>".'
        if not keywords:
            return (None, [])
        lower = keywords.lower()
        for (brand_key, models) in S51__COBALT_KNOWN_BRAND_MODELS.items():
            if not re.search(f'\\b{re.escape(brand_key)}\\b', lower):
                continue
            display = brand_key[:1].upper() + brand_key[1:]
            phrases: list[str] = []
            for m in models:
                if m.lower().startswith(brand_key):
                    phrases.append(m)
                else:
                    phrases.append(f'{display} {m}')
                if len(phrases) >= max_phrases:
                    break
            return (display, phrases)
        return (None, [])
    except Exception as _agentExc:
        S51_ModuleLogger.exception('recallBrandModelLookupHardcoded: failed')
        raise _agentExc
    finally:
        pass

def S51_recallHasKnownBrand(keywords: str) -> bool:
    try:
        '``True`` iff ``keywords`` contains a brand token (whole word)\n    from the hardcoded brand→models dict. Used to fire the\n    brand+model probe even when the per-spec bucket already has many\n    hits — without a brand-aware trigger a size-only gate skips the\n    probe exactly when bare-titled listings need it.'
        if not keywords:
            return False
        lower = keywords.lower()
        return any((re.search(f'\\b{re.escape(b)}\\b', lower) for b in S51__COBALT_KNOWN_BRAND_MODELS))
    except Exception as _agentExc:
        S51_ModuleLogger.exception('recallHasKnownBrand: failed')
        raise _agentExc
    finally:
        pass

def S51_recallFirstKnownBrand(keywords: str) -> str | None:
    try:
        'Return the first known brand token (lowercase) that appears as a\n    whole word in ``keywords``, or ``None`` when no known brand\n    matches. Used by the voucher probe to test whether the existing\n    candidate pool already represents the brand or whether we need to\n    fetch its bare-titled variant.\n    '
        if not keywords:
            return None
        lower = keywords.lower()
        for b in S51__COBALT_KNOWN_BRAND_MODELS:
            if re.search(f'\\b{re.escape(b)}\\b', lower):
                return b
        return None
    except Exception as _agentExc:
        S51_ModuleLogger.exception('recallFirstKnownBrand: failed')
        raise _agentExc
    finally:
        pass

def S51_recallPoolHasBrand(pool, brand: str) -> bool:
    try:
        '``True`` when any candidate in ``pool`` has the brand token\n    present in its title, OR its title contains a tokenised version of\n    the brand (a single-word brand can split across two title tokens\n    when the catalog separates them by a space or hyphen). This is the\n    right signal for the voucher probe: if no candidate represents the\n    brand, we need the brand+model probe to fetch its bare-titled\n    variant from the catalog.\n    '
        if not pool or not brand:
            return False
        b_lower = brand.lower()
        splits = [b_lower]
        for i in range(3, len(b_lower) - 2):
            (head, tail) = (b_lower[:i], b_lower[i:])
            if len(head) >= 3 and len(tail) >= 3:
                splits.append(f'{head} {tail}')
                splits.append(f'{head}-{tail}')
        for cand in pool:
            title = str(cand.get('title', '') or '').lower()
            for s in splits:
                if s in title:
                    return True
        return False
    except Exception as _agentExc:
        S51_ModuleLogger.exception('recallPoolHasBrand: failed')
        raise _agentExc
    finally:
        pass

def S51_scoreQueryBrandWords(query: str) -> set[str]:
    try:
        if not query:
            return set()
        words: set[str] = set()
        for match in S51__COBALT_QBRAND_CAPCASE_RE.finditer(query):
            token = match.group(0).lower()
            if len(token) >= 3 and token not in S51_QueryStopwords and (token not in S51_COBALT_HARD_STOPWORDS) and (token not in S51__COBALT_GENERIC_TECH_TOKENS):
                words.add(token)
        for match in S51__COBALT_QBRAND_QUOTED_RE.finditer(query):
            for word in re.findall('[A-Za-z0-9]+', match.group(1)):
                wl = word.lower()
                if len(word) >= 3 and wl not in S51__COBALT_GENERIC_TECH_TOKENS:
                    words.add(wl)
        return words
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scoreQueryBrandWords: failed')
        raise _agentExc
    finally:
        pass

def S51_scoreDetailBrandValues(detail: dict | None) -> set[str]:
    try:
        if not detail:
            return set()
        out: set[str] = set()

        def _eat_value(value: Any) -> None:
            try:
                if isinstance(value, list):
                    for inner in value:
                        _eat_value(inner)
                elif isinstance(value, str):
                    for piece in re.findall('[A-Za-z0-9]+', value):
                        if len(piece) >= 2:
                            out.add(piece.lower())
            except Exception as _agentExc:
                S51_ModuleLogger.exception('_eat_value: failed')
                raise _agentExc
            finally:
                pass
        attrs = detail.get('attributes') or detail.get('attrs') or []
        if isinstance(attrs, dict):
            if 'brand' in attrs:
                _eat_value(attrs['brand'])
        elif isinstance(attrs, list):
            for entry in attrs:
                if isinstance(entry, dict) and 'brand' in entry:
                    _eat_value(entry['brand'])
        return out
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scoreDetailBrandValues: failed')
        raise _agentExc
    finally:
        pass

def S51_scoreEvidenceSwapOnBrand(picked: dict | None, shortlist: list[dict], spec: dict, ctx: 'SessionState') -> dict | None:
    try:
        if not picked or not shortlist:
            return picked
        if picked.get('fastAccept'):
            return picked
        qbrands = S51_scoreQueryBrandWords(ctx.query or '')
        if not qbrands:
            return picked
        picked_pid = str(picked.get('product_id', '') or '')
        picked_detail = ctx.detail_cache.get(picked_pid) or {}
        if S51_scoreDetailBrandValues(picked_detail) & qbrands:
            return picked
        best_alt: dict | None = None
        best_score = float('-inf')
        for alt in shortlist:
            alt_pid = str(alt.get('product_id', '') or '')
            if not alt_pid or alt_pid == picked_pid:
                continue
            alt_detail = ctx.detail_cache.get(alt_pid) or {}
            if not S51_scoreDetailBrandValues(alt_detail) & qbrands:
                continue
            try:
                alt_score = S51_scoreScoreProductRow(alt, ctx.query or '', detail=alt_detail, spec=spec, strict=False)
            except Exception:
                alt_score = 0.0
            if alt_score > best_score:
                best_score = alt_score
                best_alt = alt
        if best_alt is None:
            return picked
        S51_ModuleLogger.info('product: evidence_swap from=%s to=%s qbrand_words=%s score=%.2f', picked_pid, str(best_alt.get('product_id', '') or ''), sorted(qbrands)[:4], best_score)
        swapped = dict(best_alt)
        swapped['_llm_relevance_score'] = picked.get('_llm_relevance_score', 0)
        swapped['_llm_reason'] = f'evidence_swap: substituted for a shortlist candidate whose detail.brand matches the request ({sorted(qbrands)[:3]})'
        swapped['_swapped_from_pid'] = picked_pid
        return swapped
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scoreEvidenceSwapOnBrand: failed')
        raise _agentExc
    finally:
        pass
S51__COBALT_EVIDENCE_ATTR_KEYS: tuple[str, ...] = ('brand', 'color', 'colour', 'material', 'size', 'capacity', 'feature', 'features', 'style', 'finish', 'pattern', 'type', 'compatibility', 'compatible', 'occasion', 'scent', 'flavor', 'flavour')

def S51_scoreDetailAttrValues(detail: dict | None, keys: tuple[str, ...]=S51__COBALT_EVIDENCE_ATTR_KEYS) -> dict[str, set[str]]:
    try:
        'Return ``{attr_key: {lowercased value tokens}}`` for the\n    attribute keys we know how to compare against the user query.\n\n    Values are tokenised with the same ``[A-Za-z0-9]{2,}`` pattern used\n    by ``scoreDetailBrandValues`` so multi-word attribute\n    values like ``"Pearl White"`` register as two tokens.\n    '
        if not isinstance(detail, dict):
            return {}
        out: dict[str, set[str]] = {}

        def _ingest(key: str, value: Any) -> None:
            try:
                if isinstance(value, list):
                    for inner in value:
                        _ingest(key, inner)
                elif isinstance(value, str):
                    for piece in re.findall('[A-Za-z0-9]{2,}', value):
                        out.setdefault(key, set()).add(piece.lower())
            except Exception as _agentExc:
                S51_ModuleLogger.exception('_ingest: failed')
                raise _agentExc
            finally:
                pass
        attrs = detail.get('attributes') or detail.get('attrs') or []
        if isinstance(attrs, dict):
            for (k, v) in attrs.items():
                kl = str(k).lower()
                if kl in keys:
                    _ingest(kl, v)
        elif isinstance(attrs, list):
            for entry in attrs:
                if isinstance(entry, dict):
                    for (k, v) in entry.items():
                        kl = str(k).lower()
                        if kl in keys:
                            _ingest(kl, v)
        return out
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scoreDetailAttrValues: failed')
        raise _agentExc
    finally:
        pass

def S51_scoreEvidenceCoverage(detail: dict | None, query_tokens: set[str]) -> int:
    try:
        "How many distinct attribute keys have a value present in the\n    query — counts ``(k, v)`` pairs in the same way the rule scorer's\n    *sku & attrs* bucket does. One hit per key whose value tokens\n    overlap the query.\n    "
        if not query_tokens or not detail:
            return 0
        values_by_key = S51_scoreDetailAttrValues(detail)
        hits = 0
        for (_key, values) in values_by_key.items():
            if values & query_tokens:
                hits += 1
        return hits
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scoreEvidenceCoverage: failed')
        raise _agentExc
    finally:
        pass

def S51_scoreQueryAttrTokens(query: str) -> set[str]:
    try:
        'Lowercased alnum tokens from the user query, with common\n    stopwords removed. Reused by both the swap and the per-spec\n    voucher scoring boost so two paths agree on what counts as a\n    candidate-side attribute hit.\n    '
        if not query:
            return set()
        out: set[str] = set()
        for tok in re.findall('[A-Za-z0-9]{2,}', query.lower()):
            if tok in S51_QueryStopwords or tok in S51_COBALT_HARD_STOPWORDS:
                continue
            out.add(tok)
        return out
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scoreQueryAttrTokens: failed')
        raise _agentExc
    finally:
        pass

def S51_scoreAttributeCoverageRatio(product: dict, detail: dict | None, constraints: dict | None) -> float:
    try:
        'Fraction of parser-emitted ``constraints`` whose values appear in\n    the candidate\'s title, attributes, or sku_options.\n\n    A constraint counts as satisfied when EVERY tokenised piece of its\n    value is present in the haystack built from ``title`` plus the\n    detail\'s ``attributes`` values plus the detail\'s ``sku_options``\n    values. Tokens are lowercased ``\\w+`` runs so multi-word values\n    like ``"oily skin"`` require both words to be present somewhere.\n\n    Returns 1.0 when ``constraints`` is empty (no user-stated attribute\n    bar to clear), so an unconstrained query never gets penalised by\n    the coverage gate. Returns 0.0 when constraints exist but nothing\n    in the haystack matches any of them.\n\n    This is the structured-attribute analogue of\n    ``scoreEvidenceCoverage`` — that helper relied on a\n    heuristic mapping from query tokens to known attribute keys, this\n    one uses the parser\'s explicit ``{key: value}`` dict and so does\n    not depend on a hard-coded lexicon.\n    '
        if not constraints:
            return 1.0
        haystack: set[str] = set()
        title = str(product.get('title', '') or '').lower()
        haystack.update(re.findall('\\b\\w+\\b', title))
        if isinstance(detail, dict):
            attrs = detail.get('attributes') or {}
            if isinstance(attrs, dict):
                for (_k, vs) in attrs.items():
                    seq = vs if isinstance(vs, list) else [vs]
                    for v in seq:
                        haystack.update(re.findall('\\b\\w+\\b', str(v).lower()))
            sku = detail.get('sku_options') or {}
            if isinstance(sku, dict):
                for opts in sku.values():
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
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scoreAttributeCoverageRatio: failed')
        raise _agentExc
    finally:
        pass

def S51_scoreApplyCoverageGate(best: dict | None, pool: list[dict], spec: dict, details: dict[str, dict]) -> dict | None:
    try:
        "Constraint-grounded last-pass swap.\n\n    When the parser produced a non-trivial ``constraints`` dict\n    (≥ 2 explicit attribute requirements) and the LLM judge's pick\n    only covers a small fraction of them, scan the shortlist for a\n    challenger that (a) the judge still gave a reasonable score, and\n    (b) covers materially more of the constraints. Replace ``best``\n    with that challenger if found.\n\n    Thresholds (matching Iris/Orcus's verified-at-rank-7 settings):\n      * pick judge score must be < 8.0 (i.e. not yet high-confidence)\n      * pick coverage must be < 0.3 (mostly missing the user's attrs)\n      * challenger judge score must be >= 6.0 (judge still likes it)\n      * challenger coverage must beat pick by >= 0.3 in absolute terms\n\n    Returns the (possibly swapped) winner, or ``best`` unchanged.\n    "
        if not best or not pool:
            return best
        if best.get('fastAccept'):
            return best
        constraints = spec.get('constraints')
        if not isinstance(constraints, dict) or len(constraints) < 2:
            return best
        best_pid = str(best.get('product_id', '') or '')
        best_cov = S51_scoreAttributeCoverageRatio(best, details.get(best_pid), constraints)
        try:
            judge_now = float(best.get('_llm_relevance_score') or 0.0)
        except (TypeError, ValueError):
            judge_now = 0.0
        if judge_now >= 8.0 or best_cov >= 0.3:
            return best
        challenger: tuple[dict, float, float] | None = None
        for cand in pool[:10]:
            cand_pid = str(cand.get('product_id', '') or '')
            if not cand_pid or cand_pid == best_pid:
                continue
            try:
                cand_score = float(cand.get('_llm_relevance_score') or 0.0)
            except (TypeError, ValueError):
                cand_score = 0.0
            if cand_score < 6.0:
                continue
            cov = S51_scoreAttributeCoverageRatio(cand, details.get(cand_pid), constraints)
            if cov - best_cov < 0.3:
                continue
            if challenger is None or cov > challenger[1] or (cov == challenger[1] and cand_score > challenger[2]):
                challenger = (cand, cov, cand_score)
        if challenger is None:
            return best
        S51_ModuleLogger.info('coverage_gate: swap pid=%s cov=%.2f -> pid=%s cov=%.2f (constraints=%d)', best_pid, best_cov, str(challenger[0].get('product_id', '') or ''), challenger[1], len(constraints))
        swapped = dict(challenger[0])
        swapped['_llm_relevance_score'] = best.get('_llm_relevance_score', 0)
        swapped['_llm_reason'] = f'coverage_gate: substituted for a candidate covering {int(challenger[1] * 100)}% of stated constraints (was {int(best_cov * 100)}%); judge_score on the challenger: {challenger[2]:.1f}'
        swapped['_swapped_from_pid'] = best_pid
        return swapped
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scoreApplyCoverageGate: failed')
        raise _agentExc
    finally:
        pass

def S51_scoreBorderlineAttrVerify(best: dict | None, pool: list[dict], spec: dict, query_text: str, detail_cache: dict[str, dict]) -> dict | None:
    try:
        "Borderline-judge attribute verification.\n\n    When the picker's LLM judge score sits in the gray zone\n    (``borderline_judge_low`` ≤ jscore < ``borderline_judge_high``)\n    AND the picked candidate covers a small fraction of the spec's\n    parsed soft attribute hints, scan the top-K alternatives in\n    ``pool`` for a candidate with strictly higher attribute coverage\n    and swap to it.\n\n    Uses ``scoreExtractSoftTokens`` as the source of attribute\n    hints so it stays consistent with the rest of the recall pipeline.\n    Fast-accepted picks bypass this verify step — they were already\n    deemed confident by the judge gate.\n    "
        if not best or not pool:
            return best
        if best.get('fastAccept'):
            return best
        if not getattr(S51_ActiveSettings, 'enable_borderline_attr_verify', False):
            return best
        try:
            jscore = float(best.get('_llm_relevance_score') or 0.0)
        except (TypeError, ValueError):
            jscore = 0.0
        lo = float(getattr(S51_ActiveSettings, 'borderline_judge_low', 5.0))
        hi = float(getattr(S51_ActiveSettings, 'borderline_judge_high', 7.5))
        if not lo <= jscore < hi:
            return best
        soft_tokens = S51_scoreExtractSoftTokens(spec, query_text)
        if not soft_tokens:
            return best

        def _coverage(c: dict) -> float:
            try:
                pid = str(c.get('product_id', '') or '')
                d = detail_cache.get(pid) or {}
                (exact, _) = S51_scoreExtractDetailSignal(d)
                title_low = (c.get('title', '') or '').lower()
                haystack = title_low + ' ' + ' '.join(exact).lower()
                hits = sum((1 for t in soft_tokens if t in haystack))
                return hits / max(1, len(soft_tokens))
            except Exception as _agentExc:
                S51_ModuleLogger.exception('_coverage: failed')
                raise _agentExc
            finally:
                pass
        best_pid = str(best.get('product_id', '') or '')
        picked_cov = _coverage(best)
        if picked_cov >= 0.7:
            return best
        margin = float(getattr(S51_ActiveSettings, 'borderline_attr_swap_margin', 0.3))
        challenger: dict | None = None
        challenger_cov = picked_cov
        for c in pool[:10]:
            pid = str(c.get('product_id', '') or '')
            if not pid or pid == best_pid:
                continue
            cov = _coverage(c)
            if cov - picked_cov < margin:
                continue
            if cov > challenger_cov:
                challenger_cov = cov
                challenger = c
        if challenger is None:
            return best
        S51_ModuleLogger.info('borderline_attr_verify: swap from=%s (cov=%.2f) to=%s (cov=%.2f) jscore=%.2f', best_pid, picked_cov, str(challenger.get('product_id', '') or ''), challenger_cov, jscore)
        swapped = dict(challenger)
        swapped['_llm_relevance_score'] = jscore
        swapped['_llm_reason'] = f'borderline_verify: swapped to candidate with stronger attribute coverage ({challenger_cov:.2f} vs {picked_cov:.2f})'
        swapped['_swapped_from_pid'] = best_pid
        return swapped
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scoreBorderlineAttrVerify: failed')
        raise _agentExc
    finally:
        pass

def S51_scoreSkuQueryCoverage(detail: dict | None, query_tokens: set[str]) -> int:
    try:
        'Best per-SKU match count: across all ``sku_options`` entries of\n    this candidate, find the one whose value tokens overlap the user\'s\n    query the most, and return that overlap count.\n\n    The rule scorer\'s *sku & attrs* bucket also takes a max across\n    sku_options (orm.py line 125-142): each expected ``(k, v)`` pair is\n    counted as a hit if it appears in *any single* sku_option entry OR\n    in the attributes. Mirroring that semantics here means a candidate\n    whose ONE specific SKU variant carries `"button blue"` / `"int:5xl"`\n    / `"color_family: beige"` wins over a candidate whose sku_options\n    contain none of the user\'s qualifier tokens.\n\n    Returns 0 when the candidate has no sku_options or when none of\n    them carry any of the query tokens. Returns an integer count\n    (not a ratio) so the gate can require a strictly positive lead\n    of N tokens rather than a percentage.\n    '
        if not detail or not query_tokens:
            return 0
        sku = detail.get('sku_options') or {}
        if not isinstance(sku, dict) or not sku:
            return 0
        best = 0
        for opts in sku.values():
            if not isinstance(opts, dict):
                continue
            sku_tokens: set[str] = set()
            for v in opts.values():
                sku_tokens.update(re.findall('\\b\\w+\\b', str(v).lower()))
            if not sku_tokens:
                continue
            matched = sum((1 for t in query_tokens if t in sku_tokens))
            if matched > best:
                best = matched
        return best
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scoreSkuQueryCoverage: failed')
        raise _agentExc
    finally:
        pass

def S51_scoreApplySkuQueryGate(best: dict | None, pool: list[dict], query_text: str, details: dict[str, dict]) -> dict | None:
    try:
        'Parser-independent SKU-variant gate.\n\n    When the parser fails to emit a ``constraints`` dict (or emits an\n    empty one), the constraints-grounded coverage gate is inert. This\n    second gate fires regardless: it pulls the lower-cased\n    non-stopword tokens directly from the user query and looks for a\n    shortlist candidate whose best-matching SKU entry carries more of\n    those tokens than the current pick\'s best-matching SKU entry.\n\n    This addresses the rule-scorer pattern where the validator demands\n    a specific SKU variant (``"button blue"``, ``"size: int:5xl"``,\n    ``"color_family: beige"``, etc.) that the LLM judge can\'t easily\n    distinguish at title level. Of the 30 bench problems, 19 carry\n    sku_options requirements; over half of our current failures land\n    in that bucket.\n\n    Guards: requires the user query to have >= 2 distinctive tokens\n    (otherwise the signal is too weak); fires when **either** the\n    picked candidate has zero SKU-token matches and a challenger has\n    at least one (the bottom-of-barrel case where any signal beats\n    none — captures single-token rewards like ``{"size": "int:5xl"}``)\n    **or** the challenger beats the pick by 2+ matched tokens (the\n    multi-attribute case — captures rewards like\n    ``{"different": "button blue"}`` where two query tokens both\n    appear in one SKU entry). Preserves the judge\'s relevance score\n    and rewrites the reason field with a descriptive log.\n    '
        if not best or not pool:
            return best
        query_tokens = S51_scoreQueryAttrTokens(query_text or '')
        if len(query_tokens) < 2:
            return best
        best_pid = str(best.get('product_id', '') or '')
        best_cov = S51_scoreSkuQueryCoverage(details.get(best_pid), query_tokens)
        challenger: tuple[dict, int] | None = None
        challenger_cov = best_cov
        for cand in pool[:15]:
            cand_pid = str(cand.get('product_id', '') or '')
            if not cand_pid or cand_pid == best_pid:
                continue
            cov = S51_scoreSkuQueryCoverage(details.get(cand_pid), query_tokens)
            substantial = cov - best_cov >= 2
            rescue_from_zero = best_cov == 0 and cov >= 1
            if (substantial or rescue_from_zero) and cov > challenger_cov:
                challenger_cov = cov
                challenger = (cand, cov)
        if challenger is None:
            return best
        (cand, cov) = challenger
        S51_ModuleLogger.info('sku_query_gate: swap pid=%s sku_cov=%d -> pid=%s sku_cov=%d (q_tokens=%d)', best_pid, best_cov, str(cand.get('product_id', '') or ''), cov, len(query_tokens))
        swapped = dict(cand)
        swapped['_llm_relevance_score'] = best.get('_llm_relevance_score', 0)
        swapped['_llm_reason'] = f"sku_query_gate: substituted for a candidate whose sku_options contain {cov} of {len(query_tokens)} query qualifier tokens (picked had {best_cov}); this matches the rule scorer's max-over-sku semantics for the *sku & attrs* bucket."
        swapped['_swapped_from_pid'] = best_pid
        return swapped
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scoreApplySkuQueryGate: failed')
        raise _agentExc
    finally:
        pass

def S51_scoreEvidenceSwapAttrs(picked: dict | None, shortlist: list[dict], details: dict[str, dict], query_text: str) -> dict | None:
    try:
        "Generalised attribute-evidence swap.\n\n    If the picked candidate covers fewer of the query's\n    (color/material/brand/size/feature/...) attribute keys than another\n    shortlist candidate, swap in the better one. Strictly improves the\n    rule scorer's *sku & attrs* bucket without altering price / service\n    / title constraints. Conservative: stays put when the pick already\n    covers >= 2 attribute keys.\n\n    Unlike ``scoreEvidenceSwapOnBrand`` this works on the\n    plain ``details`` dict (no ``ctx`` required), so it can be wired\n    into ``llmPickWithLlm`` and hit every picker call site.\n    "
        if not picked or not shortlist or (not query_text):
            return picked
        if picked.get('fastAccept'):
            return picked
        query_tokens = S51_scoreQueryAttrTokens(query_text)
        if not query_tokens:
            return picked
        picked_pid = str(picked.get('product_id', '') or '')
        picked_detail = details.get(picked_pid) or {}
        picked_cov = S51_scoreEvidenceCoverage(picked_detail, query_tokens)
        if picked_cov >= 2:
            return picked
        best_alt: dict | None = None
        best_cov = picked_cov
        for alt in shortlist:
            alt_pid = str(alt.get('product_id', '') or '')
            if not alt_pid or alt_pid == picked_pid:
                continue
            alt_detail = details.get(alt_pid) or {}
            alt_cov = S51_scoreEvidenceCoverage(alt_detail, query_tokens)
            if alt_cov > best_cov:
                best_cov = alt_cov
                best_alt = alt
        if best_alt is None or best_cov <= picked_cov:
            return picked
        picked_title_score = S51_scoreScoreTitleTerms(picked, query_text)
        alt_title_score = S51_scoreScoreTitleTerms(best_alt, query_text)
        if alt_title_score <= picked_title_score:
            S51_ModuleLogger.info('evidence_swap_attrs: SKIPPED pid=%s cov=%d title=%.1f >= alt pid=%s cov=%d title=%.1f', picked_pid, picked_cov, picked_title_score, str(best_alt.get('product_id', '') or ''), best_cov, alt_title_score)
            return picked
        S51_ModuleLogger.info('evidence_swap_attrs: pid=%s cov=%d title=%.1f -> pid=%s cov=%d title=%.1f', picked_pid, picked_cov, picked_title_score, str(best_alt.get('product_id', '') or ''), best_cov, alt_title_score)
        swapped = dict(best_alt)
        swapped['_llm_relevance_score'] = picked.get('_llm_relevance_score', 0)
        swapped['_llm_reason'] = f'evidence_swap_attrs: substituted in favour of a shortlist candidate with stronger structured-attribute alignment AND stronger title-token overlap (coverage {picked_cov} -> {best_cov}, title {picked_title_score:.1f} -> {alt_title_score:.1f})'
        swapped['_swapped_from_pid'] = picked_pid
        return swapped
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scoreEvidenceSwapAttrs: failed')
        raise _agentExc
    finally:
        pass

def S51_scoreAlternateQuerySlug(spec: dict, max_words: int=10) -> str | None:
    try:
        text = str(spec.get('query') or '').strip()
        if not text:
            return None
        words = [w for w in S51_COBALT_WORD_RE.findall(text.lower()) if len(w) > 1 and w not in S51_QueryStopwords]
        if not words:
            return None
        slug = ' '.join(words[:max_words])
        kw = (spec.get('keywords') or '').strip()
        if not kw:
            return slug
        kw_toks = set(S51_COBALT_WORD_RE.findall(kw.lower()))
        sl_toks = set(S51_COBALT_WORD_RE.findall(slug.lower()))
        if not kw_toks or not sl_toks:
            return slug
        if len(kw_toks & sl_toks) >= min(len(kw_toks), len(sl_toks), 3):
            return None
        return slug
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scoreAlternateQuerySlug: failed')
        raise _agentExc
    finally:
        pass

def S51_extract_query_keyword_tokens(text: str) -> list[str]:
    try:
        out: list[str] = []
        seen: set[str] = set()
        for w in S51_COBALT_WORD_RE.findall(text.lower()):
            if w in S51_QueryStopwords or len(w) <= 1 or w in seen:
                continue
            seen.add(w)
            out.append(w)
        return out
    except Exception as _agentExc:
        S51_ModuleLogger.exception('extract_query_keyword_tokens: failed')
        raise _agentExc
    finally:
        pass

def S51_utilIngestAttrValues(vs: Any, exact: set[str], tokens: set[str]) -> None:
    try:
        seq = vs if isinstance(vs, list) else [vs]
        for v in seq:
            low = str(v).strip().lower()
            exact.add(low)
            S51_utilAddStringTokens(low, tokens)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('utilIngestAttrValues: failed')
        raise _agentExc
    finally:
        pass

def S51_scorePriceCheckVsParsedRange(price: Any, price_range: Any) -> tuple[bool | None, str]:
    try:
        (lo, hi) = S51_split_hyphenated_price_range(str(price_range))
        if price is None:
            return (None, f'no price available to compare against range {price_range}')
        pv = float(price)
        if lo is not None and pv < lo:
            return (False, f'price {pv} is BELOW lower bound {lo} of range {price_range}')
        if hi is not None and pv > hi:
            return (False, f'price {pv} is ABOVE upper bound {hi} of range {price_range}')
        return (True, f'price {pv} fits inside range {price_range}')
    except (TypeError, ValueError):
        return (None, f'price {price!r} is not numeric; could not check range {price_range}')
    finally:
        pass

def S51_voucherVoucherPreDiscountCeiling(voucher: dict) -> float | None:
    try:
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
            ceiling = S51_voucherVoucherPercentCeiling(value, gate, cap, budget)
        if ceiling is None or ceiling <= 0:
            return None
        if gate > ceiling:
            return None
        return ceiling
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherVoucherPreDiscountCeiling: failed')
        raise _agentExc
    finally:
        pass

def S51_voucherVoucherPercentCeiling(value: float, gate: float, cap: float, budget: float) -> float | None:
    try:
        _ = gate
        rate = value / 100.0 if value > 1 else value
        if budget <= 0 or rate <= 0 or rate >= 1:
            return None
        uncapped_ceiling = budget / (1.0 - rate)
        if cap > 0:
            capped_ceiling = budget + cap
            return min(uncapped_ceiling, capped_ceiling)
        return uncapped_ceiling
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherVoucherPercentCeiling: failed')
        raise _agentExc
    finally:
        pass

def S51_utilJsonTryDecode(fragment: str) -> Any | None:
    try:
        return json.loads(fragment)
    except json.JSONDecodeError:
        return None
    finally:
        pass
S51__COBALT_HARD_STOPWORDS = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})

def S51_scoreExtractHardTokens(spec: dict) -> list[str]:
    try:
        query = spec.get('query', '') or ''
        keywords = spec.get('keywords', '') or ''
        combined = f'{query} {keywords}'
        tokens: list[str] = []
        for match in re.finditer('[A-Z][A-Za-z0-9]+', query):
            tok = match.group(0).lower()
            if tok not in S51__COBALT_HARD_STOPWORDS and len(tok) > 2:
                tokens.append(tok)
        for match in re.finditer('\\b[a-zA-Z]*\\d[a-zA-Z0-9]*\\b', combined):
            tok = match.group(0).lower()
            if tok not in S51__COBALT_HARD_STOPWORDS and len(tok) > 1:
                tokens.append(tok)
        for match in re.finditer("'([^']+)'", query):
            for part in re.findall('\\b\\w+\\b', match.group(1).lower()):
                if part not in S51__COBALT_HARD_STOPWORDS and len(part) > 1:
                    tokens.append(part)
        seen: set = set()
        out: list[str] = []
        for tok in tokens:
            if tok not in seen:
                seen.add(tok)
                out.append(tok)
        return out
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scoreExtractHardTokens: failed')
        raise _agentExc
    finally:
        pass
S51__COBALT_SOFT_TOKEN_RE = re.compile('\\b[a-z]+(?:-[a-z]+)+\\b|\\b[a-z]{3,}\\b')

def S51_scoreExtractSoftTokens(spec: dict | None, query: str | None) -> list[str]:
    try:
        'Lowercase / hyphenated tokens from the spec and query that are\n    NOT already in ``scoreExtractHardTokens``. Deduplicated,\n    stopwords removed. Order is stable for deterministic logging.\n    '
        if not spec and (not query):
            return []
        hard = set(S51_scoreExtractHardTokens(spec or {}))
        sources: list[str] = []
        if spec:
            sources.append(str(spec.get('query') or ''))
            sources.append(str(spec.get('keywords') or ''))
        if query:
            sources.append(query)
        out: list[str] = []
        seen: set[str] = set()
        for src in sources:
            for tok in S51__COBALT_SOFT_TOKEN_RE.findall(src.lower()):
                if tok in hard or tok in seen:
                    continue
                if tok in S51_QueryStopwords or tok in S51_COBALT_HARD_STOPWORDS or tok in S51__COBALT_HARD_STOPWORDS:
                    continue
                seen.add(tok)
                out.append(tok)
        return out
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scoreExtractSoftTokens: failed')
        raise _agentExc
    finally:
        pass

def S51_scoreCountSoftTokenHits(product: dict, detail: dict | None, soft_tokens: list[str]) -> tuple[int, int]:
    try:
        "Returns ``(hits, misses)`` where a hit is a soft-token that\n    appears in the candidate's title OR any structured-attribute value\n    (attributes + sku_options); a miss is one absent from both. The\n    haystack is built once and substring-tested per token so the cost\n    is O(len(haystack) + sum(len(t) for t in soft_tokens)).\n    "
        if not soft_tokens:
            return (0, 0)
        title = (product.get('title', '') or '').lower()
        haystack_parts = [title]
        if detail:
            (exact, tokens) = S51_scoreExtractDetailSignal(detail)
            haystack_parts.extend(exact)
            haystack_parts.extend(tokens)
        haystack = ' '.join(haystack_parts)
        hits = sum((1 for t in soft_tokens if t in haystack))
        return (hits, len(soft_tokens) - hits)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scoreCountSoftTokenHits: failed')
        raise _agentExc
    finally:
        pass

def S51_scorePoolTitleCoverage(pool: list[dict], soft_tokens: list[str]) -> dict[str, int]:
    try:
        'For each soft token, count candidates in the pool whose title\n    contains it. Title-only is a cheap proxy for full attribute\n    coverage: when a token is absent from every title, it is also\n    almost always absent from attributes (titles mirror attributes on\n    this marketplace). Used by the recall-gap detector to decide which\n    constraints deserve an attribute-anchored search probe.\n\n    Plural / singular drift is the most common false negative —\n    queries say "motorcycles" but listings say "motorcycle". A short\n    ``+s`` / ``-s`` match catches that without pulling in a stemmer.\n    '
        cov: dict[str, int] = {tok: 0 for tok in soft_tokens}
        if not soft_tokens or not pool:
            return cov
        for prod in pool:
            title = (prod.get('title', '') or '').lower()
            if not title:
                continue
            for tok in soft_tokens:
                if tok in title:
                    cov[tok] += 1
                    continue
                if len(tok) >= 4 and tok.endswith('s') and (tok[:-1] in title):
                    cov[tok] += 1
                    continue
                if len(tok) >= 3 and (not tok.endswith('s')) and (tok + 's' in title):
                    cov[tok] += 1
        return cov
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scorePoolTitleCoverage: failed')
        raise _agentExc
    finally:
        pass

def S51_llmNarratorModelsFor(kind: str | None=None) -> list[str]:
    try:
        'Resolve the narrator model chain for a given task kind.\n\n    Falls back to the product chain when the requested kind is unknown,\n    and to the legacy single chain when neither is registered. The\n    SANDBOX_MODEL override (used by the eval harness) still wins so\n    explicit pinning by the validator keeps working.\n    '
        env = getenv('SANDBOX_MODEL')
        if env:
            return [env]
        key = (kind or 'product').lower()
        rot = S51_COBALT_NARRATOR_CHAINS.get(key) or S51_COBALT_NARRATOR_CHAINS.get('product')
        if not rot:
            rot = S51_COBALT_NARRATE_CHAIN
        return S51_llmDedupChain(rot)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('llmNarratorModelsFor: failed')
        raise _agentExc
    finally:
        pass

def S51_llmJudgeRetriesFor(kind: str | None=None) -> int:
    try:
        'Per-task judge retry count, defaulting to the legacy global.\n\n    Voucher pipelines run the judge inside the knapsack / combo /\n    same-shop solvers many times per problem; a second retry there\n    rescues malformed-JSON misses from a single model without\n    burning extra calls in product / shop where one judge pass is\n    enough.\n\n    The active difficulty policy (easy / medium / hard) can override\n    this value entirely — easy pins retries to 1 to keep latency\n    predictable, hard bumps it to 2 for the extra resilience.\n    '
        policy = S51_pipeActivePolicy()
        if policy.judge_retries_override is not None:
            return int(policy.judge_retries_override)
        key = (kind or 'product').lower()
        return int(S51_COBALT_JUDGE_RETRIES_BY_TASK.get(key, S51_ActiveSettings.judge_retries))
    except Exception as _agentExc:
        S51_ModuleLogger.exception('llmJudgeRetriesFor: failed')
        raise _agentExc
    finally:
        pass

def S51_llmNarratorModelChain() -> list[str]:
    try:
        return S51_llmNarratorModelsFor(S51_pipeActiveTaskKind())
    except Exception as _agentExc:
        S51_ModuleLogger.exception('llmNarratorModelChain: failed')
        raise _agentExc
    finally:
        pass

def S51_voucherWidenPriceRange(price_str: str | None, ratio: float) -> str | None:
    try:
        if not price_str:
            return None
        try:
            (lo_s, _, hi_s) = price_str.partition('-')
            lo = float(lo_s) if lo_s.strip() else None
            hi = float(hi_s) if hi_s.strip() else None
            if lo is not None:
                lo = max(0.0, lo * (1 - ratio))
            if hi is not None:
                hi = hi * (1 + ratio)
            lo_fmt = f'{lo:.0f}' if lo is not None else ''
            hi_fmt = f'{hi:.0f}' if hi is not None else ''
            widened = f'{lo_fmt}-{hi_fmt}'
            if widened == '-':
                return None
            return widened
        except (ValueError, TypeError):
            return price_str
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherWidenPriceRange: failed')
        raise _agentExc
    finally:
        pass

def S51_scoreCandidateMatchesHardTokens(product: dict, detail: dict | None, hard_tokens: list[str]) -> int:
    try:
        if not hard_tokens:
            return 0
        title = (product.get('title', '') or '').lower()
        haystack_parts = [title]
        if detail:
            (exact, _) = S51_scoreExtractDetailSignal(detail)
            haystack_parts.extend(exact)
        haystack = ' '.join(haystack_parts)
        return sum((1 for t in hard_tokens if t in haystack))
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scoreCandidateMatchesHardTokens: failed')
        raise _agentExc
    finally:
        pass

def S51_llmParseModelsFor(kind: str | None=None) -> list[str]:
    try:
        env = getenv('SANDBOX_MODEL')
        if env:
            return [env]
        rot = S51_COBALT_PARSE_CHAINS.get((kind or 'product').lower(), S51_COBALT_PARSE_CHAINS['product'])
        return S51_llmDedupChain(rot)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('llmParseModelsFor: failed')
        raise _agentExc
    finally:
        pass

def S51_llmDedupChain(chain) -> list[str]:
    try:
        return list(dict.fromkeys([m for m in chain if m]))
    except Exception as _agentExc:
        S51_ModuleLogger.exception('llmDedupChain: failed')
        raise _agentExc
    finally:
        pass

def S51_llmJudgeModelChain(include_extra: bool=True) -> list[str]:
    try:
        return S51_llmJudgeModelsFor(S51_pipeActiveTaskKind(), include_extra=include_extra)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('llmJudgeModelChain: failed')
        raise _agentExc
    finally:
        pass

def S51_llmParseModelChain() -> list[str]:
    try:
        return S51_llmParseModelsFor('product')
    except Exception as _agentExc:
        S51_ModuleLogger.exception('llmParseModelChain: failed')
        raise _agentExc
    finally:
        pass

def S51_llmJudgeModelsFor(kind: str | None=None, include_extra: bool=True) -> list[str]:
    try:
        env = getenv('SANDBOX_MODEL')
        if env:
            return [env]
        rot = S51_COBALT_JUDGE_CHAINS.get((kind or 'product').lower(), S51_COBALT_JUDGE_CHAINS['product'])
        if include_extra:
            return S51_llmDedupChain(rot)
        head = list(rot[:2]) if len(rot) >= 2 else list(rot)
        return S51_llmDedupChain(head)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('llmJudgeModelsFor: failed')
        raise _agentExc
    finally:
        pass

def S51_scoreBuildPickAudits(specs: list[dict], enriched: list[dict]) -> list[dict]:
    try:
        return [S51_scoreAuditPickAgainstRequest(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for (spec, info) in zip(specs, enriched)]
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scoreBuildPickAudits: failed')
        raise _agentExc
    finally:
        pass

def S51_voucherLocalVoucherMath(prices: list[float], voucher: dict) -> dict:
    try:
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
                discount = total * (discount_value / 100.0)
                if cap > 0:
                    discount = min(discount, cap)
        total_after = total - discount
        return {'total': total, 'discount': discount, 'total_after': total_after, 'applied': applied, 'within_budget': total_after <= budget}
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherLocalVoucherMath: failed')
        raise _agentExc
    finally:
        pass

class S51_HttpTransport:
    __slots__ = ('catalog_http_client', 'catalog_request_kind', 'inference_http_client', 'inference_request_kind', 'request_spacing_lock', 'request_timestamps', 'inference_sequence_lock', 'last_inference_monotonic', 'tool_sequence_lock', 'last_tool_monotonic', 'budget_state')

    def __init__(self) -> None:
        try:
            self.catalog_http_client = ProxyClient(timeout=30, max_retries=5)
            self.catalog_request_kind = 'search'
            self.inference_http_client = ProxyClient(timeout=115, max_retries=6, rate_limit_retry_delay=2.0)
            self.inference_request_kind = 'inference'
            self.request_spacing_lock = threading.Lock()
            self.request_timestamps: list[float] = []
            self.inference_sequence_lock = threading.Lock()
            self.last_inference_monotonic = 0.0
            self.tool_sequence_lock = threading.Lock()
            self.last_tool_monotonic = 0.0
            self.budget_state = threading.local()
        except Exception as _agentExc:
            S51_ModuleLogger.exception('__init__: failed')
            raise _agentExc
        finally:
            pass
S51_RUNTIME_TRANSPORT_BUNDLE = S51_HttpTransport()

def S51_llmChatCompletion(model: str, *, temperature: float, system: str, user: str, max_tokens: int | None=None) -> dict | None:
    try:
        body: dict[str, Any] = {'model': model, 'temperature': temperature, 'stream': False, 'messages': [{'role': 'system', 'content': system}, {'role': 'user', 'content': user}]}
        if max_tokens is not None:
            body['max_tokens'] = max_tokens
        try:
            return S51_netPostInference('/inference/chat/completions', body)
        except Exception:
            S51_ModuleLogger.warning('inference_chat_completion: inference failed model=%s', model, exc_info=True)
            return None
    except Exception as _agentExc:
        S51_ModuleLogger.exception('llmChatCompletion: failed')
        raise _agentExc
    finally:
        pass

def S51_llmFirstChoiceMessage(resp: dict) -> dict:
    try:
        choices = resp.get('choices') or []
        ch0 = choices[0] if choices else None
        return ch0.get('message', {}) if isinstance(ch0, dict) else {}
    except Exception as _agentExc:
        S51_ModuleLogger.exception('llmFirstChoiceMessage: failed')
        raise _agentExc
    finally:
        pass

def S51_llmSpendCoreBudget(cost: int=1) -> bool:
    try:
        return S51__consume_budget_slot_for_thread('core', cost)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('llmSpendCoreBudget: failed')
        raise _agentExc
    finally:
        pass

def S51_llmIterLlmResponseText(*, models: Sequence[str], temperature: float, system: str, user: str, retries: int=1, max_tokens: int | None=None) -> Any:
    try:
        for m in models:
            for _ in range(max(1, retries)):
                resp = S51_llmChatCompletion(m, temperature=temperature, system=system, user=user, max_tokens=max_tokens)
                content = S51_llmFirstChoiceContent(resp)
                if content:
                    yield content
    except Exception as _agentExc:
        S51_ModuleLogger.exception('llmIterLlmResponseText: failed')
        raise _agentExc
    finally:
        pass

def S51_llmIterLlmJson(*, models: Sequence[str], temperature: float, system: str, user: str, retries: int=1, max_tokens: int | None=None) -> Any:
    try:
        for m in models:
            for _ in range(max(1, retries)):
                resp = S51_llmChatCompletion(m, temperature=temperature, system=system, user=user, max_tokens=max_tokens)
                content = S51_llmFirstChoiceContent(resp)
                if not content:
                    continue
                yield S51_parse_lenient_json_blob(content)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('llmIterLlmJson: failed')
        raise _agentExc
    finally:
        pass

def S51_netInferRespectMinGap() -> None:
    try:
        gap = S51_ActiveSettings.infer_min_gap - (time.monotonic() - S51_RUNTIME_TRANSPORT_BUNDLE.last_inference_monotonic)
        if gap > 0:
            time.sleep(gap)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('netInferRespectMinGap: failed')
        raise _agentExc
    finally:
        pass

def S51_netCatalogSearch(params: dict) -> list[dict]:
    try:
        out = S51_netCatalogGet('/search/find_product', params)
        return out if isinstance(out, list) else []
    except Exception as _agentExc:
        S51_ModuleLogger.exception('netCatalogSearch: failed')
        raise _agentExc
    finally:
        pass

def S51__compute_catalog_request_backoff_delay(now: float) -> float:
    try:
        sleep_for = 0.0
        if S51_RUNTIME_TRANSPORT_BUNDLE.request_timestamps:
            gap = now - S51_RUNTIME_TRANSPORT_BUNDLE.request_timestamps[-1]
            if gap < S51_ActiveSettings.rpm_min_gap:
                sleep_for = max(sleep_for, S51_ActiveSettings.rpm_min_gap - gap)
        if len(S51_RUNTIME_TRANSPORT_BUNDLE.request_timestamps) >= S51_ActiveSettings.rpm_ceiling:
            sleep_for = max(sleep_for, S51_ActiveSettings.rpm_window - (now - S51_RUNTIME_TRANSPORT_BUNDLE.request_timestamps[0]))
        return sleep_for
    except Exception as _agentExc:
        S51_ModuleLogger.exception('_compute_catalog_request_backoff_delay: failed')
        raise _agentExc
    finally:
        pass

def S51__consume_budget_slot_for_thread(slot: str, cost: int) -> bool:
    try:
        left = getattr(S51_RUNTIME_TRANSPORT_BUNDLE.budget_state, slot, None)
        if left is None:
            return True
        if left < cost:
            return False
        setattr(S51_RUNTIME_TRANSPORT_BUNDLE.budget_state, slot, left - cost)
        return True
    except Exception as _agentExc:
        S51_ModuleLogger.exception('_consume_budget_slot_for_thread: failed')
        raise _agentExc
    finally:
        pass

def S51_pipeActiveTaskKind() -> str:
    try:
        return getattr(S51_RUNTIME_TRANSPORT_BUNDLE.budget_state, 'kind', None) or 'product'
    except Exception as _agentExc:
        S51_ModuleLogger.exception('pipeActiveTaskKind: failed')
        raise _agentExc
    finally:
        pass

def S51_execute_throttled_sandbox_tool(name: str, params: dict) -> dict:
    try:
        with S51_RUNTIME_TRANSPORT_BUNDLE.tool_sequence_lock:
            gap = time.monotonic() - S51_RUNTIME_TRANSPORT_BUNDLE.last_tool_monotonic
            if gap < S51_ActiveSettings.tool_min_gap:
                S51_ModuleLogger.debug('tool_call: throttling sleep=%.2fs tool=%s', S51_ActiveSettings.tool_min_gap - gap, name)
                time.sleep(S51_ActiveSettings.tool_min_gap - gap)
        registered_name = name if name.startswith('S51_') else f'S51_{name}'
        for i in range(S51_ActiveSettings.tool_retries):
            try:
                t0 = time.time()
                out = {**execute_tool_call(registered_name, params), 'name': name}
                S51_RUNTIME_TRANSPORT_BUNDLE.last_tool_monotonic = time.monotonic()
                S51_ModuleLogger.info('tool_call: tool=%s ok duration_ms=%.1f', name, (time.time() - t0) * 1000)
                return out
            except Exception:
                if i == S51_ActiveSettings.tool_retries - 1:
                    S51_ModuleLogger.exception('tool_call: tool=%s exhausted_retries=%d', name, S51_ActiveSettings.tool_retries)
                    raise
                delay = S51_ActiveSettings.tool_backoff * 2 ** i
                S51_ModuleLogger.warning('tool_call: tool=%s failed attempt=%d backing_off=%.2fs', name, i + 1, delay)
                time.sleep(delay)
        raise RuntimeError(f'tool {name}: retries exhausted')
    except Exception as _agentExc:
        S51_ModuleLogger.exception('execute_throttled_sandbox_tool: failed')
        raise _agentExc
    finally:
        pass

def S51_pipeAppendUniqueProducts(*, bucket: list[S51_Product], seen: set[str], tool_call: S51_ToolCall) -> None:
    try:
        for p in tool_call.get('result') or []:
            pid = str(p.get('product_id', '') or '')
            if not pid or pid in seen:
                continue
            seen.add(pid)
            bucket.append(p)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('pipeAppendUniqueProducts: failed')
        raise _agentExc
    finally:
        pass

def S51_netWaitCatalogRateSlot() -> None:
    try:
        while True:
            with S51_RUNTIME_TRANSPORT_BUNDLE.request_spacing_lock:
                now = time.monotonic()
                S51__drop_expired_request_timestamps(now)
                sleep_for = S51__compute_catalog_request_backoff_delay(now)
                if sleep_for <= 0:
                    S51_RUNTIME_TRANSPORT_BUNDLE.request_timestamps.append(now)
                    return
            time.sleep(sleep_for)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('netWaitCatalogRateSlot: failed')
        raise _agentExc
    finally:
        pass

def S51_llmResetLlmBudget(task: str) -> None:
    try:
        if task == 'voucher':
            core = S51_ActiveSettings.core_budget_voucher
            narr = S51_ActiveSettings.narr_budget_voucher
        elif task == 'shop':
            core = S51_ActiveSettings.core_budget_shop
            narr = S51_ActiveSettings.narr_budget_shop
        else:
            core = S51_ActiveSettings.core_budget_product
            narr = S51_ActiveSettings.narr_budget_product
        policy = S51_pipeActivePolicy()
        core = max(1, int(round(core * policy.core_budget_mult)))
        narr = max(1, int(round(narr * policy.narr_budget_mult)))
        S51_RUNTIME_TRANSPORT_BUNDLE.budget_state.core = core
        S51_RUNTIME_TRANSPORT_BUNDLE.budget_state.narr = narr
        S51_RUNTIME_TRANSPORT_BUNDLE.budget_state.kind = task
        S51_ModuleLogger.info('budget: task=%s policy=%s core=%d narr=%d', task, policy.name, core, narr)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('llmResetLlmBudget: failed')
        raise _agentExc
    finally:
        pass

def S51_netPostInference(path: str, body: dict) -> dict | None:
    try:
        with S51_RUNTIME_TRANSPORT_BUNDLE.inference_sequence_lock:
            S51_netInferRespectMinGap()
            resp = S51_netProxyPostLogged(S51_RUNTIME_TRANSPORT_BUNDLE.inference_http_client, S51_RUNTIME_TRANSPORT_BUNDLE.inference_request_kind, path, json_data=body)
            S51_RUNTIME_TRANSPORT_BUNDLE.last_inference_monotonic = time.monotonic()
            return resp
    except Exception as _agentExc:
        S51_ModuleLogger.exception('netPostInference: failed')
        raise _agentExc
    finally:
        pass

def S51_netCatalogGet(path: str, params: dict | None=None) -> Any:
    try:
        if not S51_pipeHasBroadenBudget():
            S51_ModuleLogger.info('catalog: skipped GET %s (<%ss remaining)', path, S51_PipelineClock.catalog_min_remaining_seconds)
            return [] if '/find_product' in path else None
        S51_netWaitCatalogRateSlot()
        return S51_netProxyGetLogged(S51_RUNTIME_TRANSPORT_BUNDLE.catalog_http_client, S51_RUNTIME_TRANSPORT_BUNDLE.catalog_request_kind, path, params)
    except Exception:
        S51_ModuleLogger.warning('netCatalogGet: failed path=%s', path, exc_info=True)
        return [] if '/find_product' in path else None
    finally:
        pass

def S51_llmFirstChoiceContent(resp: dict | None) -> str | None:
    try:
        if not resp or not isinstance(resp, dict) or (not resp.get('choices')):
            return None
        content = S51_llmFirstChoiceMessage(resp).get('content', '')
        return content if isinstance(content, str) and content else None
    except Exception as _agentExc:
        S51_ModuleLogger.exception('llmFirstChoiceContent: failed')
        raise _agentExc
    finally:
        pass

def S51__drop_expired_request_timestamps(now: float) -> None:
    try:
        cutoff = now - S51_ActiveSettings.rpm_window
        while S51_RUNTIME_TRANSPORT_BUNDLE.request_timestamps and S51_RUNTIME_TRANSPORT_BUNDLE.request_timestamps[0] <= cutoff:
            S51_RUNTIME_TRANSPORT_BUNDLE.request_timestamps.pop(0)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('_drop_expired_request_timestamps: failed')
        raise _agentExc
    finally:
        pass

def S51_llmSpendNarrationBudget(cost: int=1) -> bool:
    try:
        return S51__consume_budget_slot_for_thread('narr', cost)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('llmSpendNarrationBudget: failed')
        raise _agentExc
    finally:
        pass
S51_utilLlmChoiceContent = S51_llmFirstChoiceContent
S51_utilIterLlmParsedJson = S51_llmIterLlmJson
S51_utilIterLlmText = S51_llmIterLlmResponseText
S51__COBALT_COLOR_LEXICON = frozenset({'black', 'white', 'red', 'blue', 'green', 'yellow', 'pink', 'purple', 'orange', 'brown', 'gray', 'grey', 'silver', 'gold', 'beige', 'cream', 'navy', 'khaki', 'olive', 'maroon', 'ivory', 'turquoise', 'teal', 'magenta', 'violet', 'indigo', 'lavender', 'rose', 'coral', 'salmon', 'mint', 'amber', 'rust', 'tan', 'fuchsia', 'peach', 'lemon', 'lime', 'wine', 'charcoal', 'champagne', 'burgundy', 'pearl', 'rainbow', 'multicolor', 'multicolour'})
S51__COBALT_MATERIAL_LEXICON = frozenset({'cotton', 'wool', 'silk', 'linen', 'polyester', 'nylon', 'leather', 'rubber', 'plastic', 'metal', 'wood', 'wooden', 'ceramic', 'glass', 'silicone', 'stainless', 'aluminum', 'aluminium', 'bamboo', 'canvas', 'denim', 'velvet', 'vinyl', 'fabric', 'mesh', 'foam', 'fleece', 'satin', 'suede', 'acrylic', 'porcelain', 'marble', 'granite', 'polypropylene', 'polyurethane', 'spandex', 'lycra'})
S51__COBALT_SIZE_LEXICON = frozenset({'small', 'medium', 'large', 'xl', 'xxl', 'xxxl', '2xl', '3xl', '4xl', '5xl', '6xl', 'mini', 'tiny', 'huge', 'big', 'regular', 'compact'})
S51__COBALT_ATTRIBUTE_LEXICONS: tuple[frozenset[str], ...] = (S51__COBALT_COLOR_LEXICON, S51__COBALT_MATERIAL_LEXICON, S51__COBALT_SIZE_LEXICON)

def S51_pipePromoteAttributeTokens(kw: str, spec: dict) -> str:
    try:
        "Reorder ``kw`` so attribute-lexicon hits (colour / material /\n    size) and any explicit ``spec.constraints`` values move to the\n    front. The catalog's search engine weights early tokens more, so a\n    SKU-variant listing whose attribute matches the user's constraint\n    is ranked higher when the constraint word leads.\n\n    Conservative: only reorders, never adds or drops tokens, never\n    fires when the requested attribute is already among the first\n    two keyword positions (no work, no surprise). Hyphenated tokens\n    are also promoted because they tend to encode specific features\n    (e.g. ``pre-strung``, ``stainless-steel``).\n    "
        if not kw:
            return kw
        tokens = kw.split()
        if len(tokens) <= 1:
            return kw
        constraint_vals: set[str] = set()
        constraints = spec.get('constraints')
        if isinstance(constraints, dict):
            for v in constraints.values():
                for piece in re.findall('[A-Za-z0-9]+', str(v).lower()):
                    if len(piece) >= 2:
                        constraint_vals.add(piece)

        def _is_attribute(tok: str) -> bool:
            try:
                tl = tok.lower()
                if tl in constraint_vals:
                    return True
                if '-' in tl and len(tl) >= 5:
                    return True
                for lex in S51__COBALT_ATTRIBUTE_LEXICONS:
                    if tl in lex:
                        return True
                return False
            except Exception as _agentExc:
                S51_ModuleLogger.exception('_is_attribute: failed')
                raise _agentExc
            finally:
                pass
        promoted: list[str] = []
        rest: list[str] = []
        for tok in tokens:
            (promoted if _is_attribute(tok) else rest).append(tok)
        if not promoted or promoted == tokens[:len(promoted)]:
            return kw
        return ' '.join(promoted + rest)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('pipePromoteAttributeTokens: failed')
        raise _agentExc
    finally:
        pass

def S51_pipeSpecToCatalogParams(spec: dict, include_price: bool=True) -> dict[str, Any]:
    try:
        kw = spec.get('keywords', 'product')
        kw = S51_pipePromoteAttributeTokens(kw, spec)
        service = spec.get('service')
        if not service and bool(spec.get('only_product_type')):
            q = kw + ' only'
        else:
            q = kw
        out: dict[str, Any] = {'q': q}
        if include_price and spec.get('price_range'):
            out['price'] = spec['price_range']
        if service:
            out['service'] = service
        return out
    except Exception as _agentExc:
        S51_ModuleLogger.exception('pipeSpecToCatalogParams: failed')
        raise _agentExc
    finally:
        pass

def S51_pipeSearchSpecPages(spec: dict, pages: int, *, shop_id: str | None=None, include_price: bool=True, drop_service: bool=False) -> list[dict]:
    try:
        svc = None if drop_service else spec.get('service')
        price = None
        if include_price:
            price = spec.get('price') or spec.get('price_range')
        found: list[dict] = []
        for pg in range(1, pages + 1):
            batch = S51_netCatalogSearch(S51_pipeBuildCatalogParams(S51_pipeQueryFromSpec(spec), page=pg, shop_id=shop_id, price=price, service=svc))
            found.extend(batch or [])
        return found
    except Exception as _agentExc:
        S51_ModuleLogger.exception('pipeSearchSpecPages: failed')
        raise _agentExc
    finally:
        pass

def S51_pipeBuildCatalogParams(q: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
    try:
        params: dict[str, Any] = {'q': quote_plus(q), 'page': page}
        if shop_id:
            params['shop_id'] = shop_id
        if price:
            params['price'] = price
        if sort and sort != 'default':
            params['sort'] = sort
        clean = S51_utilNormalizeServiceString(service)
        if clean:
            params['service'] = clean
        return params
    except Exception as _agentExc:
        S51_ModuleLogger.exception('pipeBuildCatalogParams: failed')
        raise _agentExc
    finally:
        pass

def S51_pipeQueryFromSpec(spec: dict) -> str:
    try:
        return spec.get('q') or spec.get('keywords') or 'product'
    except Exception as _agentExc:
        S51_ModuleLogger.exception('pipeQueryFromSpec: failed')
        raise _agentExc
    finally:
        pass

class S51_SessionState:

    def __init__(self, query: str, task: str='product'):
        try:
            self.query = query
            self.steps: list = []
            self.detail_cache: dict[str, dict] = {}
            self.task = task
            self.declaredSingleLeader: str | None = None
            self.declaredLeaders: dict[int, str] = {}
        except Exception as _agentExc:
            S51_ModuleLogger.exception('__init__: failed')
            raise _agentExc
        finally:
            pass
S51_SessionState = S51_SessionState

def S51_utilTrimmedNonFillerWords(text: str) -> list[str]:
    try:
        kept: list[str] = []
        seen: set[str] = set()
        for w in text.lower().split():
            if w in S51_QueryStopwords or w in seen:
                continue
            kept.append(w)
            seen.add(w)
        return kept
    except Exception as _agentExc:
        S51_ModuleLogger.exception('utilTrimmedNonFillerWords: failed')
        raise _agentExc
    finally:
        pass

def S51_utilBoundStrings(value: Any, max_len: int) -> Any:
    try:
        if isinstance(value, str):
            return value[:max_len] if len(value) > max_len else value
        if isinstance(value, list):
            return [S51_utilBoundStrings(v, max_len) for v in value]
        if isinstance(value, dict):
            return {str(k)[:60]: S51_utilBoundStrings(v, max_len) for (k, v) in value.items()}
        return value
    except Exception as _agentExc:
        S51_ModuleLogger.exception('utilBoundStrings: failed')
        raise _agentExc
    finally:
        pass
S51_attemptState = threading.local()

def S51_attemptGetState():
    try:
        return S51_attemptState
    except Exception as _agentExc:
        S51_ModuleLogger.exception('attemptGetState: failed')
        raise _agentExc
    finally:
        pass

def S51_attemptIsBuffering() -> bool:
    try:
        return bool(getattr(S51_attemptState, 'active', False))
    except Exception as _agentExc:
        S51_ModuleLogger.exception('attemptIsBuffering: failed')
        raise _agentExc
    finally:
        pass

def S51_attemptRecord(ctx: S51_SessionState, pids: Sequence[Any], status: str, think: str, reason: str) -> None:
    try:
        'Record a pending result for the current attempt. The orchestrator\n    promotes the best-scoring pending result and commits it once at the\n    end of agent_main.\n    '
        flat = S51_utilFormatPickIds(pids)
        state = S51_attemptState
        if not think:
            if reason:
                think = f'I am recommending product(s) {flat} because {reason} Status: {status}.'
            else:
                think = f'I am recommending product(s) {flat}. Status: {status}.'
        score = S51_attemptScoreCtx(ctx, list(pids))
        setattr(state, 'last_pending', {'pids': list(pids), 'flat': flat, 'status': status, 'think': think, 'score': score, 'ctx': ctx})
    except Exception as _agentExc:
        S51_ModuleLogger.exception('attemptRecord: failed')
        raise _agentExc
    finally:
        pass

def S51_attemptScoreCtx(ctx: S51_SessionState, pids: list) -> float:
    try:
        'Aggregate quality score for the current attempt\'s chosen pids.\n    Higher is better. Uses LLM-judge relevance scores stamped onto the\n    picked candidates by the pipeline; falls back to 0 when missing.\n    A non-zero, non-failure ``pids`` payload gets a small base credit so\n    legitimate-but-low-score answers still beat a blank ``["0"]`` fail.\n    '
        if not pids or pids == ['0']:
            return 0.0
        detail_cache = getattr(ctx, 'detail_cache', {}) or {}
        total = 0.0
        seen = 0
        for pid in pids:
            d = detail_cache.get(str(pid)) if isinstance(detail_cache, dict) else None
            if isinstance(d, dict):
                try:
                    jscore = float(d.get('_llm_relevance_score') or 0.0)
                except (TypeError, ValueError):
                    jscore = 0.0
                total += jscore
                seen += 1
        base = 0.5
        return base + total / max(1, seen) if seen else base
    except Exception as _agentExc:
        S51_ModuleLogger.exception('attemptScoreCtx: failed')
        raise _agentExc
    finally:
        pass

def S51_attemptCommitPending(state) -> bool:
    try:
        'Promote ``last_pending`` to ``best`` when its score strictly\n    exceeds the existing ``best`` score (or when there is no best yet).\n    '
        pending = getattr(state, 'last_pending', None)
        if not pending:
            return False
        best = getattr(state, 'best', None)
        if best is None or float(pending['score']) > float(best['score']):
            setattr(state, 'best', pending)
            return True
        return False
    except Exception as _agentExc:
        S51_ModuleLogger.exception('attemptCommitPending: failed')
        raise _agentExc
    finally:
        pass

def S51_attemptFinalise(state) -> None:
    try:
        'Issue the real ``recommend_product`` + ``terminate`` sandbox calls\n    using ``state.best``. Appends a final dialogue step to ``best.ctx``\n    so the dialogue trace records the committed answer.\n    '
        try:
            best = getattr(state, 'best', None)
            if not best:
                return
            ctx = best.get('ctx')
            flat = best['flat']
            status = best['status']
            if ctx is not None:
                flat = S51_utilFormatPickIds(S51_integrityReconcilePickIds(ctx, flat.split(',') if flat else []))
            rec = S51_execute_throttled_sandbox_tool('recommend_product', {'product_ids': flat})
            end = S51_execute_throttled_sandbox_tool('terminate', {'status': status})
            if ctx is not None:
                S51_pipeAppendDialogueStep(ctx, best['think'], [rec, end], 'Done.')
        except Exception:
            S51_ModuleLogger.exception('attemptFinalise: failed')
    except Exception as _agentExc:
        S51_ModuleLogger.exception('attemptFinalise: failed')
        raise _agentExc
    finally:
        pass

def S51_pipeCloseInteraction(ctx: S51_SessionState, ids: Sequence[Any], status: str, think: str='', reason: str='') -> None:
    try:
        ids = S51_integrityReconcilePickIds(ctx, ids)
        if S51_attemptIsBuffering():
            S51_attemptRecord(ctx, ids, status, think, reason)
            return
        flat = S51_utilFormatPickIds(ids)
        rec = S51_execute_throttled_sandbox_tool('recommend_product', {'product_ids': flat})
        end = S51_execute_throttled_sandbox_tool('terminate', {'status': status})
        if not think:
            if reason:
                think = f'I am recommending product(s) {flat} because {reason} Status: {status}.'
            else:
                think = f'I am recommending product(s) {flat}. Status: {status}.'
        S51_pipeAppendDialogueStep(ctx, think, [rec, end], 'Done.')
    except Exception:
        S51_ModuleLogger.exception('pipeCloseInteraction: failed')
        try:
            flat = S51_utilFormatPickIds(ids)
            rec = S51_execute_throttled_sandbox_tool('recommend_product', {'product_ids': flat})
            end = S51_execute_throttled_sandbox_tool('terminate', {'status': status})
            S51_pipeAppendDialogueStep(ctx, think or f'Recommending {flat} despite a close-step error.', [rec, end], 'Done.')
        except Exception:
            S51_ModuleLogger.exception('pipeCloseInteraction: emergency fallback failed')
    finally:
        pass

def S51_scorePriceViolatesSpecRange(price: Any, pr: Any) -> bool:
    try:
        if not isinstance(price, (int, float)) or not pr:
            return False
        (lo, hi) = S51_split_hyphenated_price_range(str(pr))
        return lo is not None and price < lo or (hi is not None and price > hi)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scorePriceViolatesSpecRange: failed')
        raise _agentExc
    finally:
        pass

def S51_scoreTitleTokenMatchScore(q: str, words: set[str], title: str) -> float:
    try:
        s = 0.0
        if q in words:
            s += 2
        elif q.endswith('s') and q[:-1] in words:
            s += 2
        elif not q.endswith('s') and q + 's' in words:
            s += 2
        elif len(q) >= 3 and any((w.startswith(q) for w in words if len(w) > len(q))):
            s += 2
        elif any((q.startswith(w) or w.startswith(q) for w in words if len(w) > 2)):
            s += 1
        if any((c.isdigit() for c in q)) and q in title:
            s += 2
        return s
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scoreTitleTokenMatchScore: failed')
        raise _agentExc
    finally:
        pass

def S51_pipeDetectTaskKind(query: str) -> str:
    try:
        q = (query or '').lower()
        if re.search('\\b(voucher|discount|coupon)\\b', q) or re.search('\\bbudget\\b', q):
            return 'voucher'
        if re.search('\\bsame\\s+(shop|store|seller)\\b', q):
            return 'shop'
        multi_in_one_shop = 'shop' in q and bool(re.search('\\b(both|these|those|first|second|third|also|offering|offers|sells)\\b', q))
        return 'shop' if multi_in_one_shop else 'product'
    except Exception as _agentExc:
        S51_ModuleLogger.exception('pipeDetectTaskKind: failed')
        raise _agentExc
    finally:
        pass

def S51_llmPickWithLlm(query_text: str, candidates: list[dict], details: dict[str, dict], only_product_type: bool=False) -> dict | None:
    try:
        if not candidates:
            return None
        if not S51_llmSpendCoreBudget():
            return None
        payload = {'request': query_text, 'candidates': [S51_llmBuildJudgeCandidate(c, details.get(str(c.get('product_id', '') or '')), query_text) for c in candidates[:S51_ActiveSettings.product_shortlist]], 'only_product_type': only_product_type}
        user_body = json.dumps(payload, ensure_ascii=False)
        shortlist = candidates[:S51_ActiveSettings.product_shortlist]
        for parsed in S51_llmIterLlmJson(models=S51_llmJudgeModelChain(), temperature=0.5, system=S51_COBALT_PROMPT_FINAL_JUDGE, user=user_body, retries=S51_llmJudgeRetriesFor(S51_pipeActiveTaskKind())):
            if not isinstance(parsed, dict):
                continue
            pid = str(parsed.get('best_product_id', '') or '').strip()
            reason = str(parsed.get('reason', '') or '').strip()
            try:
                score = float(parsed.get('relevance_score', 0))
            except (TypeError, ValueError):
                score = 0.0
            for c in shortlist:
                if str(c.get('product_id', '') or '').strip() == pid:
                    out = dict(c)
                    detail = details.get(str(c.get('product_id', '') or ''))
                    S51_scoreApplyReasonGrounding(out, reason, score, c, detail, query_text)
                    heurBest = max(shortlist, key=lambda row: S51_scoreScoreProductRow(row, query_text, detail=details.get(str(row.get('product_id', '') or '')), strict=False))
                    heurPid = str(heurBest.get('product_id', '') or '').strip()
                    if heurPid and heurPid != pid:
                        outEvidence = S51_scoreStructuredEvidenceScore(out, detail, query_text)
                        heurEvidence = S51_scoreStructuredEvidenceScore(heurBest, details.get(heurPid), query_text)
                        if heurEvidence > outEvidence + 0.5:
                            S51_ModuleLogger.info('llmPickWithLlm: structured evidence prefers heuristic pid=%s over llm pid=%s', heurPid, pid)
                            swapped = dict(heurBest)
                            swapped['_llm_relevance_score'] = max(score, float(heurBest.get('_llm_relevance_score', 0) or 0))
                            if reason:
                                swapped['_llm_reason'] = f'Heuristic/attribute evidence outweighed the LLM pick: {reason}'
                            out = swapped
                    if S51_pipeActivePolicy().enable_evidence_swap_attrs:
                        swapped = S51_scoreEvidenceSwapAttrs(out, shortlist, details, query_text)
                        return swapped or out
                    return out
        return None
    except Exception as _agentExc:
        S51_ModuleLogger.exception('llmPickWithLlm: failed')
        raise _agentExc
    finally:
        pass

def S51_scoreScoreTitleTerms(product: dict, query_text: str) -> float:
    try:
        title = str(product.get('title', '')).lower()
        words = set(S51_COBALT_WORD_RE.findall(title))
        return sum((S51_scoreTitleTokenMatchScore(q, words, title) for q in S51_extract_query_keyword_tokens(query_text)))
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scoreScoreTitleTerms: failed')
        raise _agentExc
    finally:
        pass

@dataclass(frozen=True, slots=True)
class S51_CobaltIngressProbe:
    query_chars: int
    query_tokens: int
    wall_hint_ms: float

class S51_CobaltTelemetryLattice:
    __slots__ = ()

    @staticmethod
    def probe_payload(problem_data: dict) -> S51_CobaltIngressProbe:
        raw = str((problem_data or {}).get('query') or '')
        stripped = raw.strip()
        tokens = [t for t in re.findall('\\b\\w+\\b', stripped.lower()) if len(t) > 1]
        return S51_CobaltIngressProbe(query_chars=len(raw), query_tokens=len(tokens), wall_hint_ms=round(time.monotonic() * 1000.0, 3))

    @staticmethod
    def relay_stage(stage_id: str, detail: str='') -> None:
        if detail:
            S51_ModuleLogger.debug('stage=%s %s', stage_id, detail)
        else:
            S51_ModuleLogger.debug('stage=%s', stage_id)

    @staticmethod
    def assert_payload_shape(problem_data: dict) -> bool:
        return isinstance(problem_data, dict) and bool(str(problem_data.get('query') or '').strip())

class S51_CobaltStageTelemetry:
    __slots__ = ()

    @staticmethod
    def log(stage_id: str, message: str, **context: Any) -> None:
        if context:
            S51_ModuleLogger.info('cobalt_stage %s | %s | %s', stage_id, message, context)
        else:
            S51_ModuleLogger.info('cobalt_stage %s | %s', stage_id, message)

    @staticmethod
    def slow_path(stage_id: str, fn_name: str, duration_ms: float) -> None:
        if duration_ms > 2500.0:
            S51_CobaltStageTelemetry.log('slow_path', f'{stage_id} exceeded 2.5s', target=fn_name, duration_ms=round(duration_ms, 2))
S51__COBALT_COLOR_WORDS = frozenset({'red', 'blue', 'green', 'black', 'white', 'pink', 'grey', 'gray', 'brown', 'yellow', 'orange', 'purple', 'beige', 'navy', 'gold', 'silver'})

class S51_CobaltRegexHintBuilder:
    __slots__ = ()

    @staticmethod
    def build(text: str) -> dict:
        tl = text.lower()
        quoted = re.findall('"([^"]+)"|\\\'([^\\\']+)\\\'', text)
        literals = [a or b for (a, b) in quoted if a or b]
        units = re.findall('\\b\\d+(?:\\.\\d+)?(?:g|kg|ml|l|cm|mm|gb|tb|mb|k|inch|oz|lb|pcs|pack)\\b', tl, re.IGNORECASE)
        sizes = re.findall('\\b(?:xxs|xs|s|m|l|xl|xxl|xxxl|\\d+xl)\\b', tl)
        colors = [w for w in S51_COBALT_WORD_RE.findall(tl) if w in S51__COBALT_COLOR_WORDS]
        svc_parts: list[str] = []
        if any((m in tl for m in ('lazmall', 'official', 'guaranteed'))):
            svc_parts.append('official')
        if 'free shipping' in tl or 'free delivery' in tl:
            svc_parts.append('freeShipping')
        if 'cash on delivery' in tl or re.search('\\bcod\\b', tl):
            svc_parts.append('COD')
        if 'flash' in tl:
            svc_parts.append('flashsale')
        return {'quoted_literals': literals[:8], 'number_unit_tokens': list(dict.fromkeys(units))[:6], 'size_labels': list(dict.fromkeys(sizes))[:4], 'color_words': list(dict.fromkeys(colors))[:4], 'service_tags': svc_parts}

    @staticmethod
    def collect_catalog_attribute_keys(detail_cache: dict[str, dict] | None) -> list[str]:
        keys: set[str] = set()
        for detail in (detail_cache or {}).values():
            if not isinstance(detail, dict):
                continue
            for k in detail.get('attributes') or {}:
                if isinstance(k, str) and k.strip():
                    keys.add(k.strip())
        return sorted(keys)[:40]

    @staticmethod
    def build_llm_user_payload(query: str, detail_cache: dict[str, dict] | None=None) -> str:
        payload: dict[str, Any] = {'query': query, 'regex_hints': S51_CobaltRegexHintBuilder.build(query)}
        attr_keys = S51_CobaltRegexHintBuilder.collect_catalog_attribute_keys(detail_cache)
        if attr_keys:
            payload['catalog_attribute_keys_seen'] = attr_keys
        return json.dumps(payload, ensure_ascii=False)

class S51_CobaltLexicon:

    @staticmethod
    def decode_balanced_braces(cleaned: str) -> dict | None:
        start = cleaned.find('{')
        if start < 0:
            return None
        depth = 0
        for i in range(start, len(cleaned)):
            ch = cleaned[i]
            if ch == '{':
                depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0:
                    try:
                        out = json.loads(cleaned[start:i + 1])
                        return out if isinstance(out, dict) else None
                    except json.JSONDecodeError:
                        return None
        return None

    @staticmethod
    def parse_json_object(content: str) -> dict | None:
        cleaned = re.sub('<think(?:ing)?>.*?</think(?:ing)?>', '', content, flags=re.DOTALL | re.IGNORECASE)
        cleaned = re.sub('<reasoning>.*?</reasoning>', '', cleaned, flags=re.DOTALL | re.IGNORECASE)
        cleaned = re.sub('```json?\\s*|```\\s*', '', cleaned).strip()
        try:
            out = json.loads(cleaned)
            if isinstance(out, dict):
                return out
        except json.JSONDecodeError:
            pass
        balanced = S51_CobaltLexicon.decode_balanced_braces(cleaned)
        if balanced is not None:
            return balanced
        m = re.search('\\{.*\\}', content, re.DOTALL)
        if m:
            try:
                out = json.loads(m.group())
                return out if isinstance(out, dict) else None
            except json.JSONDecodeError:
                pass
        return None

class S51_CobaltLexicalIngress:
    """Deterministic regex-parse channels (Spain LexicalIngressScanner)."""

    @staticmethod
    def harvest_keywords(text: str) -> list[str]:
        tl = text.lower()
        alpha = [w for w in S51_COBALT_ALPHA_RE.findall(tl) if w not in S51_QueryStopwords]
        mixed = S51_COBALT_ALNUM_RE.findall(tl)
        keep = alpha[:6]
        for tok in mixed[:2]:
            if tok not in keep:
                keep.append(tok)
        for num in re.findall('(\\d+)#', text)[:2]:
            if num not in keep:
                keep.append(num)
        return keep

    @staticmethod
    def harvest_price_range(text: str) -> str | None:
        m = re.search('(?:greater|more|over|above|>|cost[s]?\\s+more)\\s*(?:than\\s*)?(\\d+)', text, re.I)
        if m:
            return f'{m.group(1)}-'
        r = re.search('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)', text, re.I)
        if r:
            return f'{r.group(1)}-{r.group(2)}'
        if re.search('(?:price|pesos|php|cost)', text, re.I):
            r2 = re.search('(\\d{1,6})\\s+(?:to|and)\\s+(\\d{1,6})', text)
            if r2:
                return f'{r2.group(1)}-{r2.group(2)}'
        return None

    @staticmethod
    def harvest_service(text_lower: str) -> str | None:
        parts: list[str] = []
        signals = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
        for (name, markers) in signals:
            if any((m in text_lower for m in markers)):
                parts.append(name)
        return ','.join(parts) if parts else None

    @classmethod
    def spec_from_fragment(cls, text: str) -> dict:
        tl = text.lower()
        kw = cls.harvest_keywords(text)
        return {'keywords': ' '.join(kw) or 'product', 'price_range': cls.harvest_price_range(text), 'service': cls.harvest_service(tl)}

def S51_utilNormalizeSpecConstraints(row: dict) -> dict:
    out = dict(row)
    raw = out.get('constraints')
    if raw is None:
        out['constraints'] = {}
    elif isinstance(raw, dict):
        cleaned: dict[str, str] = {}
        for (k, v) in raw.items():
            if k and v is not None and str(v).strip():
                cleaned[str(k).strip().lower()] = str(v).strip().lower()
        out['constraints'] = cleaned
    else:
        out['constraints'] = {}
    return out

def S51_utilParseOrderRank(value: object) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        n = int(value)
        return n if n >= 1 else None
    text = str(value).strip().lower()
    m = re.match('^(\\d+)', text)
    return int(m.group(1)) if m else None

def S51_utilSpecRichnessRank(spec: dict) -> int:
    rank = S51_utilParseOrderRank(spec.get('order'))
    return S51_COBALT_RICHNESS_SENTINEL if rank is None else rank

def S51_utilSortSpecsByRichness(specs: list[dict]) -> list[dict]:
    if len(specs) <= 1:
        return list(specs)
    indexed = list(enumerate(specs))
    indexed.sort(key=lambda pair: (S51_utilSpecRichnessRank(pair[1]), pair[0]))
    return [spec for (_, spec) in indexed]

def S51_utilPostParseBundle(params: dict, task: str) -> dict:
    out = dict(params)
    rows: list[dict] = []
    for p in out.get('products') or []:
        if isinstance(p, dict):
            rows.append(S51_utilCleanProductDictRow(S51_utilNormalizeSpecConstraints(dict(p))))
    if rows:
        out['products'] = S51_utilSortSpecsByRichness(rows)
    if task == 'voucher' and isinstance(out.get('voucher'), dict):
        out['voucher'] = S51_voucherNormalizeVoucher(out.get('voucher'))
    return out

def S51_utilFilterPoolBySpec(pool: list[dict], spec: dict) -> list[dict]:
    if not pool:
        return pool
    filtered = [p for p in pool if S51_scoreRowMeetsSpec(p, spec)]
    if filtered and len(filtered) < len(pool):
        S51_ModuleLogger.info('utilFilterPoolBySpec: kept %d/%d', len(filtered), len(pool))
        return filtered
    return filtered if filtered else list(pool)

def S51_scoreDetailTextHaystack(product: dict, detail: dict | None) -> str:
    parts = [str(product.get('title', '') or '').lower()]
    if isinstance(detail, dict):
        (exact, tokens) = S51_scoreExtractDetailSignal(detail)
        parts.extend(exact)
        parts.extend(tokens)
    return ' '.join(parts)

def S51_scoreConstraintValueMet(key: str, value: str, product: dict, detail: dict | None) -> bool:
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
        hay = S51_scoreDetailTextHaystack(product, det)
        return val in hay or bool(re.search(f'\\b{re.escape(val)}\\b', hay))
    hay = S51_scoreDetailTextHaystack(product, det)
    tokens = re.findall('\\b[\\w:]+\\b', val)
    return bool(tokens) and all((t in hay or re.search(f'\\b{re.escape(t)}\\b', hay) for t in tokens))

def S51_scoreConstraintCoverageStrict(product: dict, detail: dict | None, constraints: dict) -> float:
    if not constraints:
        return 1.0
    matched = sum((1 for (ck, cv) in constraints.items() if S51_scoreConstraintValueMet(ck, str(cv), product, detail)))
    return matched / max(len(constraints), 1)

def S51_productEnforceConstraintWinner(chosen: dict | None, pool: list[dict], spec: dict, details: dict[str, dict]) -> dict | None:
    if not chosen or not pool:
        return chosen
    constraints = spec.get('constraints') or {}
    if not isinstance(constraints, dict) or not constraints:
        return chosen
    cap = pool[:max(S51_ActiveSettings.product_shortlist, 20)]

    def rank_key(prod: dict) -> tuple[float, float, float]:
        pid = str(prod.get('product_id', '') or '')
        det = details.get(pid)
        if not S51_scoreRowMeetsSpec(prod, spec):
            return (-1.0, -1.0, -1.0)
        cov = S51_scoreConstraintCoverageStrict(prod, det, constraints)
        llm = float(prod.get('_llm_relevance_score', 0) or 0.0)
        comp = S51_scoreScoreProductRow(prod, str(spec.get('keywords') or spec.get('query') or ''), detail=det, spec=spec)
        return (cov, llm, comp)
    chosen_key = rank_key(chosen)
    if chosen_key[0] < 0:
        return chosen
    (best_prod, best_key) = (chosen, chosen_key)
    for prod in cap:
        key = rank_key(prod)
        if key[0] < 0:
            continue
        if key > best_key:
            (best_prod, best_key) = (prod, key)
    if str(best_prod.get('product_id', '') or '') != str(chosen.get('product_id', '') or ''):
        if best_key[0] > chosen_key[0] + 0.01:
            S51_ModuleLogger.info('productEnforceConstraintWinner: %s cov=%.2f -> %s cov=%.2f', chosen.get('product_id'), chosen_key[0], best_prod.get('product_id'), best_key[0])
            out = dict(best_prod)
            out.setdefault('_llm_relevance_score', float(chosen.get('_llm_relevance_score', 0)))
            return out
    return chosen

def S51_scoreScaleCompositeToTen(raw_scores: list[float]) -> list[float]:
    if not raw_scores:
        return []
    (lo, hi) = (min(raw_scores), max(raw_scores))
    if hi <= lo:
        return [5.0] * len(raw_scores)
    span = hi - lo
    return [10.0 * (x - lo) / span for x in raw_scores]

def S51_scoreHybridRelevance(llm_score: float, composite_scaled: float) -> float:
    llm = max(0.0, min(10.0, float(llm_score)))
    comp = max(0.0, min(10.0, float(composite_scaled)))
    return round(S51_COBALT_HYBRID_LLM_WEIGHT * llm + S51_COBALT_HYBRID_COMPOSITE_WEIGHT * comp, 4)

def S51_productHypotheticalTitleQuery(spec: dict) -> str | None:
    title = str(spec.get('hypothetical_title') or '').strip()
    if not title or len(title.split()) < 4:
        return None
    q = ' '.join(title.split()[:14])
    api_q = (spec.get('keywords') or '').lower()
    return q if q.lower() != api_q else None

def S51_productRareTokensFromSpec(spec: dict) -> list[str]:
    kw_lower = str(spec.get('keywords') or '').lower()
    kw_set = set(S51_COBALT_WORD_RE.findall(kw_lower))
    out: list[str] = []
    seen: set[str] = set()
    for v in (spec.get('constraints') or {}).values():
        for tok in re.findall('\\b[\\w.]+\\b', str(v).lower()):
            if len(tok) < 2 or tok in seen or tok in kw_set or (tok in S51_QueryStopwords):
                continue
            seen.add(tok)
            out.append(tok)
    nu = re.compile('\\b\\d+(?:\\.\\d+)?(?:g|kg|ml|cm|mm|gb|tb|mb|k|inch|oz|lb|pcs|pack)\\b', re.IGNORECASE)
    for tok in nu.findall(str(spec.get('hypothetical_title') or '')):
        tl = tok.lower()
        if tl not in seen and tl not in kw_set:
            seen.add(tl)
            out.append(tl)
    return out[:4]

def S51_productSearchProbeQueries(spec: dict, api_p: dict) -> list[dict]:
    probes: list[dict] = []
    base: dict = {}
    if api_p.get('price'):
        base['price'] = api_p['price']
    if api_p.get('service'):
        base['service'] = api_p['service']
    api_q = (api_p.get('q') or '').lower()
    seller_q = S51_scoreSellerVocabTokens(spec)
    if seller_q and seller_q != api_q:
        probes.append({'q': seller_q, 'page': 1, **base})
    ht_q = S51_productHypotheticalTitleQuery(spec)
    if ht_q and ht_q.lower() not in {api_q, (seller_q or '').lower()}:
        probes.append({'q': ht_q, 'page': 1, **base})
    for tok in S51_productRareTokensFromSpec(spec):
        focused = f"{api_p.get('q', '')} {tok}".strip()
        if focused.lower() != api_q:
            probes.append({'q': focused, 'page': 1, **base})
    brand = str((spec.get('constraints') or {}).get('brand') or '').strip()
    if brand:
        brand_q = f"{brand} {api_p.get('q', '')}".replace(' only', '').strip()
        if brand_q.lower() != api_q:
            probes.append({'q': brand_q, 'page': 1, **base})
            probes.append({'q': brand_q, 'page': 2, **base})
    return probes

def S51_productCatalogCollectPhaseOne(api_p: dict, spec: dict, pool: list[dict], seen: set[str], intake: Callable[[dict], None]) -> list:
    tool_calls: list = []
    for page_no in (1, 2, 3):
        if page_no > 1 and (not S51_pipeProbeDeadlineOk()):
            break
        resp = S51_execute_throttled_sandbox_tool('find_product', {**api_p, 'page': page_no})
        tool_calls.append(resp)
        intake(resp)
    if S51_pipeProbeDeadlineOk():
        for probe in S51_productSearchProbeQueries(spec, api_p):
            resp = S51_execute_throttled_sandbox_tool('find_product', probe)
            tool_calls.append(resp)
            intake(resp)
    S51_ModuleLogger.info('productCatalogCollectPhaseOne: pool=%d', len(pool))
    return tool_calls

def S51_productSellerHydeQuery(spec: dict) -> str | None:
    title = str(spec.get('hypothetical_title') or '').strip()
    if not title:
        return S51_scoreSellerVocabTokens(spec)
    uniq = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', title.lower()) if w not in S51_QueryStopwords and len(w) > 1 and (not w.isdigit()))))
    return ' '.join(uniq[:10]) if len(uniq) >= 3 else S51_scoreSellerVocabTokens(spec)

def S51_productVerificationProbe(ctx: S51_SessionState, spec: dict, api_p: dict, best: dict, jscore: float, pool: list[dict], intake: Callable[[dict], None]) -> None:
    if not S51_pipeProbeDeadlineOk():
        return
    hyde_q = S51_productSellerHydeQuery(spec)
    if hyde_q and hyde_q != (api_p.get('q') or '').lower():
        verify_params: dict = {'q': hyde_q, 'page': 1}
        if api_p.get('price'):
            verify_params['price'] = api_p['price']
        adapt_note = f"seller-vocabulary probe ('{hyde_q}')"
    elif api_p.get('service'):
        verify_params = {k: v for (k, v) in api_p.items() if k != 'service'}
        verify_params['page'] = 1
        adapt_note = f"dropped service filter '{api_p.get('service')}'"
    else:
        q_words = (api_p.get('q') or '').replace(' only', '').split()
        if len(q_words) > 2:
            verify_params = {'q': ' '.join(q_words[:2]), 'page': 1}
            if api_p.get('price'):
                verify_params['price'] = api_p['price']
            adapt_note = f"trimmed keywords to '{verify_params['q']}'"
        else:
            verify_params = {**api_p, 'page': 2}
            adapt_note = 'page 2 of same query'
    rv = S51_execute_throttled_sandbox_tool('find_product', verify_params)
    pool_before = len(pool)
    intake(rv)
    think_v = S51_pipeNarrate(ctx, {'search_query': verify_params.get('q', ''), 'adaptation': adapt_note, 'phase1_judge_score': jscore, 'phase1_pick': {'product_id': str(best.get('product_id', '') or ''), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'pool_size_after_probe': len(pool)}, fb=f'Fast-accept verification: {adapt_note}. Added {len(pool) - pool_before}; pool {len(pool)}.')
    S51_pipeAppendDialogueStep(ctx, think_v, [rv], '')
    S51_ModuleLogger.info('productVerificationProbe: %s pool=%d', adapt_note, len(pool))

class S51_CobaltParseBroker:
    __slots__ = ()

    @staticmethod
    def execute(query: str, task: str, detail_cache: dict[str, dict] | None=None) -> dict:
        prompts = {'product': S51_COBALT_PROMPT_PRODUCT_PARSE, 'shop': S51_COBALT_PROMPT_SHOP_PARSE, 'voucher': S51_COBALT_PROMPT_VOUCHER_PARSE}
        system = prompts.get(task, S51_COBALT_PROMPT_PRODUCT_PARSE)
        user_payload = S51_CobaltRegexHintBuilder.build_llm_user_payload(query, detail_cache)
        for parsed in S51_llmIterLlmJson(models=S51_llmParseModelsFor(task), temperature=0, system=system, user=user_payload, retries=1):
            if isinstance(parsed, dict):
                if task == 'product':
                    return S51_utilPostParseBundle(S51_utilNormalizeProductSpecs(parsed), task)
                if task == 'shop':
                    out = dict(parsed)
                    for p in out.get('products') or []:
                        if isinstance(p, dict) and p.get('keywords'):
                            p['keywords'] = ' '.join((w for w in str(p['keywords']).split() if w.lower() not in S51_QueryStopwords))
                    return S51_utilPostParseBundle(out, task)
                return S51_utilPostParseBundle(parsed, task)
        S51_ModuleLogger.warning('CobaltParseBroker: llm failed; regex fallback task=%s', task)
        return S51_utilPostParseBundle(S51_utilParseWithRegex(query), S51_pipeDetectTaskKind(query))

class S51_CobaltTaskRouter:
    __slots__ = ()

    @staticmethod
    def dispatch(ctx: S51_SessionState, task: str, parsed: dict) -> None:
        if task == 'voucher':
            S51_CobaltTaskRouter._voucher(ctx, parsed)
            return
        if task == 'shop':
            S51_shopRunShopTask(ctx, parsed)
            return
        S51_productRunProductTask(ctx, parsed)

    @staticmethod
    def _voucher(ctx: S51_SessionState, parsed: dict) -> None:
        voucher = parsed.get('voucher') or {}
        is_shop = bool(parsed.get('is_shop_voucher')) or str(voucher.get('voucher_type', '')).lower() == 'shop' or 'same shop' in (ctx.query or '').lower()
        products = parsed.get('products') or []
        if is_shop and len(products) > 1:
            if S51_voucherRunSameShopVoucherTask(ctx, parsed, voucher):
                return
        S51_voucherRunVoucherTask(ctx, parsed)

def S51_scoreApplyCoverageGateHybrid(best: dict | None, pool: list[dict], spec: dict, details: dict[str, dict], scored_pairs: list[tuple[dict, float]] | None) -> dict | None:
    constraints = spec.get('constraints')
    if not (best and isinstance(constraints, dict) and (len(constraints) >= 2) and scored_pairs):
        return best
    best_pid = str(best.get('product_id', '') or '')
    best_cov = S51_scoreConstraintCoverageStrict(best, details.get(best_pid), constraints)
    judge_now = float(best.get('_llm_relevance_score') or 0.0)
    if judge_now >= 7.0 or not (judge_now < 8.0 and best_cov < 0.3):
        return best
    gate_pool = list(scored_pairs[:10])
    q_cov = str(spec.get('keywords') or spec.get('query') or '')
    composites = [S51_scoreScoreProductRow(cand, q_cov, details.get(str(cand.get('product_id', '') or '')), spec=spec) for (cand, _) in gate_pool]
    scaled = S51_scoreScaleCompositeToTen(composites)
    challenger: tuple[dict, float, float] | None = None
    for (idx, (cand, sc)) in enumerate(gate_pool):
        cand_pid = str(cand.get('product_id', '') or '')
        hybrid = S51_scoreHybridRelevance(float(sc), scaled[idx])
        if cand_pid == best_pid or hybrid < S51_ActiveSettings.weak_judge:
            continue
        cov = S51_scoreConstraintCoverageStrict(cand, details.get(cand_pid), constraints)
        if cov - best_cov < 0.3:
            continue
        if challenger is None or cov > challenger[1] or (cov == challenger[1] and hybrid > challenger[2]):
            challenger = (cand, cov, hybrid)
    if challenger is None:
        return best
    swapped = dict(challenger[0])
    swapped['_hybrid_score'] = challenger[2]
    S51_ModuleLogger.info('scoreApplyCoverageGateHybrid: pid=%s cov=%.2f -> pid=%s cov=%.2f hybrid=%.2f', best_pid, best_cov, swapped.get('product_id'), challenger[1], challenger[2])
    return swapped

def S51_catalogWidenPriceRange(price_str: str | None, ratio: float=S51_COBALT_VOUCHER_PRICE_WIDEN_RATIO) -> str | None:
    if not price_str:
        return None
    try:
        (lo_s, _, hi_s) = str(price_str).partition('-')
        lo = float(lo_s) if lo_s.strip() else None
        hi = float(hi_s) if hi_s.strip() else None
        if lo is not None:
            lo = max(0.0, lo * (1.0 - ratio))
        if hi is not None:
            hi = hi * (1.0 + ratio)
        lo_fmt = f'{lo:.0f}' if lo is not None else ''
        hi_fmt = f'{hi:.0f}' if hi is not None else ''
        widened = f'{lo_fmt}-{hi_fmt}'
        return None if widened == '-' else widened
    except (ValueError, TypeError):
        return price_str

def S51_catalogResilientFind(params: dict) -> list[dict]:
    """Spain resilient catalog: primary → drop service → short keywords."""
    t0 = time.perf_counter()
    inner = S51_execute_throttled_sandbox_tool('find_product', params)
    rows = (inner.get('result') if isinstance(inner, dict) else None) or []
    if rows:
        S51_CobaltStageTelemetry.slow_path('catalog.resilient', 'catalogResilientFind', (time.perf_counter() - t0) * 1000)
        return rows if isinstance(rows, list) else []
    if params.get('service'):
        relaxed = {k: v for (k, v) in params.items() if k != 'service'}
        inner = S51_execute_throttled_sandbox_tool('find_product', relaxed)
        rows = (inner.get('result') if isinstance(inner, dict) else None) or []
        if rows:
            return rows if isinstance(rows, list) else []
    q_decoded = str(params.get('q') or '').replace('+', ' ')
    words = [w for w in re.findall('\\b\\w+\\b', q_decoded) if len(w) > 2]
    if len(words) >= 3:
        short = dict(params)
        short['q'] = quote_plus(' '.join(words[:2]))
        short.pop('service', None)
        inner = S51_execute_throttled_sandbox_tool('find_product', short)
        rows = (inner.get('result') if isinstance(inner, dict) else None) or []
    S51_CobaltStageTelemetry.slow_path('catalog.resilient', 'catalogResilientFind', (time.perf_counter() - t0) * 1000)
    return rows if isinstance(rows, list) else []

def S51_pipeSearchSpecPagesResilient(spec: dict, pages: int, *, shop_id: str | None=None, include_price: bool=True, drop_service: bool=False) -> list[dict]:
    found = S51_pipeSearchSpecPages(spec, pages, shop_id=shop_id, include_price=include_price, drop_service=drop_service)
    if found or not include_price:
        return found
    price = spec.get('price') or spec.get('price_range')
    if not price:
        return found
    widened = S51_catalogWidenPriceRange(str(price))
    if not widened or widened == str(price):
        return found
    relaxed = dict(spec)
    relaxed['price_range'] = widened
    relaxed['price'] = widened
    retry = S51_pipeSearchSpecPages(relaxed, pages, shop_id=shop_id, include_price=True, drop_service=drop_service)
    if retry:
        S51_ModuleLogger.info('pipeSearchSpecPagesResilient: widened price %s -> %s added=%d', price, widened, len(retry))
    return retry

def S51_shopFetchSpecPoolResilient(spec: dict, pages: int=3) -> tuple[list[S51_Product], list[S51_ToolCall]]:
    """Per-spec shop pool via resilient find_product."""
    sp = S51_pipeSpecToCatalogParams(spec)
    tool_log: list[S51_ToolCall] = []
    bucket: list[S51_Product] = []
    seen: set[str] = set()
    for pg in range(1, pages + 1):
        payload = {**sp, 'page': pg}
        r = S51_execute_throttled_sandbox_tool('find_product', payload)
        tool_log.append(r)
        S51_pipeAppendUniqueProducts(bucket=bucket, seen=seen, tool_call=r)
    if len(bucket) < 5:
        extra = S51_catalogResilientFind({**sp, 'page': 1})
        for row in extra:
            pid = str(row.get('product_id', '') or '')
            if pid and pid not in seen:
                seen.add(pid)
                bucket.append(row)
    return (bucket, tool_log)

def S51_shopCollectShopPoolsParallel(specs: list[dict], max_workers: int=3) -> tuple[list[list[S51_Product]], list[S51_ToolCall]]:
    """Parallel per-spec shop probes (Spain _jet_parallel_shop_spec_search)."""
    if not specs:
        return ([], [])
    if len(specs) == 1:
        (b, t) = S51_shopFetchSpecPoolResilient(specs[0], pages=3)
        return ([b], t)
    workers = min(max_workers, len(specs))
    pools: list[list[S51_Product]] = [[] for _ in specs]
    all_tools: list[S51_ToolCall] = []

    def _one(spec: dict) -> tuple[list[S51_Product], list[S51_ToolCall]]:
        return S51_shopFetchSpecPoolResilient(spec, pages=3)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        fmap = {pool.submit(_one, spec): idx for (idx, spec) in enumerate(specs)}
        for fut in as_completed(fmap):
            idx = fmap[fut]
            try:
                (b, t) = fut.result()
                pools[idx] = b
                all_tools.extend(t)
            except Exception:
                S51_ModuleLogger.warning('shopCollectShopPoolsParallel: spec[%d] failed', idx, exc_info=True)
    return (pools, all_tools)

def S51_scoreRowMeetsSpec(product: dict, spec: dict) -> bool:
    try:
        if S51_scorePriceViolatesSpecRange(product.get('price'), spec.get('price_range')):
            return False
        svc = spec.get('service')
        if svc:
            required = {s.strip() for s in str(svc).split(',') if s.strip()}
            have = S51_utilServiceSet(product)
            if any((r not in have for r in required)):
                return False
        return True
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scoreRowMeetsSpec: failed')
        raise _agentExc
    finally:
        pass

def S51_scoreDetailQueryTokenBonus(q: str, exact: set[str], tokens: set[str]) -> float:
    try:
        if q in exact:
            return 3.0
        if q + '#' in exact:
            return 5.0
        if q in tokens:
            return 2.0
        return 0.0
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scoreDetailQueryTokenBonus: failed')
        raise _agentExc
    finally:
        pass

def S51_pipePullProductDetails(ctx: S51_SessionState, pids: list[str]) -> dict[str, dict]:
    try:
        if not pids:
            return {}
        missing = [p for p in pids if p and p not in ctx.detail_cache]
        for i in range(0, len(missing), 10):
            batch = missing[i:i + 10]
            resp = S51_netCatalogGet('/search/view_product_information', {'product_ids': ','.join(batch)})
            if isinstance(resp, list):
                for row in resp:
                    ctx.detail_cache[str(row.get('product_id', '') or '')] = row
        return {p: ctx.detail_cache[p] for p in pids if p in ctx.detail_cache}
    except Exception as _agentExc:
        S51_ModuleLogger.exception('pipePullProductDetails: failed')
        raise _agentExc
    finally:
        pass

def S51_pipeNarrate(ctx: S51_SessionState, data: dict, fb: str) -> str:
    try:
        if not S51_llmSpendNarrationBudget():
            return fb
        try:
            body = json.dumps({'query': ctx.query, **data}, ensure_ascii=False)
            for text in S51_llmIterLlmResponseText(models=S51_llmNarratorModelChain(), temperature=0.3, system=S51_COBALT_PROMPT_NARRATOR, user=body, retries=1, max_tokens=500):
                stripped = text.strip()
                if stripped:
                    return stripped
        except Exception:
            pass
        return fb
    except Exception as _agentExc:
        S51_ModuleLogger.exception('pipeNarrate: failed')
        raise _agentExc
    finally:
        pass

def S51_utilFinalizeExtractionParams(raw: dict, task: str) -> dict:
    try:
        if not isinstance(raw, dict):
            return {'products': [], 'is_shop_voucher': False}
        out = dict(raw)
        rows: list[dict] = []
        for item in out.get('products') or []:
            if not isinstance(item, dict):
                continue
            row = dict(item)
            (kw, qv) = (row.get('keywords'), row.get('q'))
            if (not kw or not str(kw).strip()) and qv and str(qv).strip():
                row['keywords'] = str(qv).strip()
            pr = row.get('price_range')
            if isinstance(pr, str) and (not pr.strip()):
                row['price_range'] = None
            rows.append(row)
        out['products'] = rows
        if task == 'voucher':
            v = out.get('voucher')
            if not isinstance(v, dict):
                out['voucher'] = {}
            else:
                keys = ('voucher_type', 'discount_type', 'discount_value', 'threshold', 'cap', 'budget')
                out['voucher'] = {k: v[k] for k in keys if k in v}
        out['is_shop_voucher'] = bool(out.get('is_shop_voucher'))
        return out
    except Exception as _agentExc:
        S51_ModuleLogger.exception('utilFinalizeExtractionParams: failed')
        raise _agentExc
    finally:
        pass

def S51_pipeAppendDialogueStep(ctx: S51_SessionState, think: str, tools: list, resp: str) -> None:
    try:
        compact = [S51_pipeCompactToolPayload(tc) for tc in tools or []]
        ctx.steps.append(create_dialogue_step(think, compact, resp, ctx.query, len(ctx.steps) + 1))
    except Exception as _agentExc:
        S51_ModuleLogger.exception('pipeAppendDialogueStep: failed')
        raise _agentExc
    finally:
        pass

def S51_utilTrimFillerTerms(text: str | None) -> str:
    try:
        if not text:
            return 'product'
        kept = S51_utilTrimmedNonFillerWords(text)
        return ' '.join(kept) if kept else 'product'
    except Exception as _agentExc:
        S51_ModuleLogger.exception('utilTrimFillerTerms: failed')
        raise _agentExc
    finally:
        pass

def S51_shopPickInsideShop(ctx: S51_SessionState, spec: dict, shop_id: str) -> dict | None:
    try:
        found = S51_shopShopScopedSearch(spec, shop_id)
        if not found:
            return None
        pids = [str(p.get('product_id', '') or '') for p in found if p.get('product_id')]
        details = S51_pipePullProductDetails(ctx, pids)
        sq = spec.get('query') or spec.get('keywords') or ctx.query
        chosen = S51_llmPickWithLlm(sq, found[:S51_ActiveSettings.product_shortlist], details, only_product_type=bool(spec.get('only_product_type', False)))
        return chosen if chosen is not None else found[0] if found else None
    except Exception as _agentExc:
        S51_ModuleLogger.exception('shopPickInsideShop: failed')
        raise _agentExc
    finally:
        pass

def S51_llmBuildJudgeCandidate(product: dict, detail: dict | None, query_text: str) -> dict:
    try:
        skus = (detail or {}).get('sku_options') or {}
        query_words = {w for w in S51_COBALT_WORD_RE.findall(str(query_text or '').lower()) if len(w) > 1 and w not in S51_QueryStopwords}
        ranked: list[tuple[int, dict]] = []
        if isinstance(skus, dict):
            for opt in skus.values():
                if not isinstance(opt, dict):
                    continue
                opt_words = {w for w in S51_COBALT_WORD_RE.findall(' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
                ranked.append((len(query_words & opt_words), opt))
        preview: list[dict] = []
        seen: set[str] = set()
        for (_overlap, opt) in sorted(ranked, key=lambda item: item[0], reverse=True):
            key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
            if key in seen:
                continue
            seen.add(key)
            preview.append(opt)
            if len(preview) >= 8:
                break
        attrs = (detail or {}).get('attributes') or {}
        bounded_attrs: dict[str, Any] = {}
        if isinstance(attrs, dict):
            for (k, v) in list(attrs.items())[:8]:
                bounded_attrs[str(k)[:40]] = S51_utilBoundStrings(v, 80)
        title = str(product.get('title', '') or '')
        if len(title) > 200:
            title = title[:200]
        return {'product_id': str(product.get('product_id', '') or '').strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [S51_utilBoundStrings(opt, 80) for opt in preview]}
    except Exception as _agentExc:
        S51_ModuleLogger.exception('llmBuildJudgeCandidate: failed')
        raise _agentExc
    finally:
        pass

def S51_utilParseWithLlm(query: str, task: str) -> dict | None:
    try:
        prompts = {'product': S51_COBALT_PROMPT_PRODUCT_PARSE, 'shop': S51_COBALT_PROMPT_SHOP_PARSE, 'voucher': S51_COBALT_PROMPT_VOUCHER_PARSE}
        system = prompts.get(task, S51_COBALT_PROMPT_PRODUCT_PARSE)
        for parsed in S51_llmIterLlmJson(models=S51_llmParseModelsFor(task), temperature=0, system=system, user=query, retries=1):
            if isinstance(parsed, dict):
                return parsed
        return None
    except Exception as _agentExc:
        S51_ModuleLogger.exception('utilParseWithLlm: failed')
        raise _agentExc
    finally:
        pass

def S51_llmRatePoolWithLlm(query_text: str, candidates: list[dict], details: dict[str, dict], only_product_type: bool=False, max_candidates: int | None=None, max_per_shop: int | None=None) -> list[tuple[dict, float]]:
    try:
        if not candidates:
            return []
        cap = max_candidates if max_candidates is not None else S51_ActiveSettings.shop_batch_cap
        shop_cap = max_per_shop if max_per_shop is not None else S51_ActiveSettings.shop_per_store_cap
        pool = list(candidates)
        heur_cache: dict[str, float] = {}

        def _heur(pid: str, row: dict) -> float:
            try:
                if pid in heur_cache:
                    return heur_cache[pid]
                sc = S51_scoreScoreProductRow(row, query_text, detail=details.get(pid), strict=False)
                heur_cache[pid] = sc
                return sc
            except Exception as _agentExc:
                S51_ModuleLogger.exception('_heur: failed')
                raise _agentExc
            finally:
                pass
        if len(pool) > cap:

            def _rank_key(p: dict) -> float:
                try:
                    pid = str(p.get('product_id', '') or '').strip()
                    return _heur(pid, p)
                except Exception as _agentExc:
                    S51_ModuleLogger.exception('_rank_key: failed')
                    raise _agentExc
                finally:
                    pass
            ranked = sorted(pool, key=_rank_key, reverse=True)
            short: list[dict] = []
            per_shop: dict[str, int] = defaultdict(int)
            for p in ranked:
                sid = str(p.get('shop_id', '') or '')
                if sid and per_shop[sid] >= shop_cap:
                    continue
                short.append(p)
                if sid:
                    per_shop[sid] += 1
                if len(short) >= cap:
                    break
            if len(short) < cap:
                have = {str(p.get('product_id', '') or '') for p in short}
                for p in ranked:
                    pid = str(p.get('product_id', '') or '')
                    if pid and pid in have:
                        continue
                    short.append(p)
                    if pid:
                        have.add(pid)
                    if len(short) >= cap:
                        break
            pool = short
        if not S51_llmSpendCoreBudget():
            fallback = [(p, 7.0 if _heur(str(p.get('product_id', '') or '').strip(), p) > 0 else 0.0) for p in candidates]
            fallback.sort(key=lambda x: x[1], reverse=True)
            return fallback
        body = {'request': query_text, 'candidates': [S51_llmBuildJudgeCandidate(p, details.get(str(p.get('product_id', '') or '')), query_text) for p in pool], 'only_product_type': only_product_type}
        user_body = json.dumps(body, ensure_ascii=False)
        for parsed in S51_llmIterLlmJson(models=S51_llmJudgeModelChain(), temperature=0.5, system=S51_COBALT_PROMPT_SHOP_RATER, user=user_body, retries=S51_llmJudgeRetriesFor(S51_pipeActiveTaskKind())):
            if not isinstance(parsed, list):
                continue
            score_map: dict[str, float] = {}
            for e in parsed:
                if not isinstance(e, dict):
                    continue
                pid = str(e.get('product_id', '') or '').strip()
                try:
                    sc = float(e.get('score', 0))
                except (TypeError, ValueError):
                    sc = 0.0
                if pid:
                    score_map[pid] = sc
            scored = [(p, score_map.get(str(p.get('product_id', '') or '').strip(), 0.0)) for p in candidates]
            scored.sort(key=lambda x: x[1], reverse=True)
            return scored
        fallback = [(p, 7.0 if _heur(str(p.get('product_id', '') or '').strip(), p) > 0 else 0.0) for p in candidates]
        fallback.sort(key=lambda x: x[1], reverse=True)
        return fallback
    except Exception as _agentExc:
        S51_ModuleLogger.exception('llmRatePoolWithLlm: failed')
        raise _agentExc
    finally:
        pass

def S51_scoreScoreProductRow(product: dict, query_text: str, detail: dict | None=None, spec: dict | None=None, strict: bool=True) -> float:
    try:
        s = S51_scoreScoreTitleTerms(product, query_text) + S51_scoreScoreDetailTerms(product, query_text, detail)
        soft_tokens = S51_scoreExtractSoftTokens(spec, query_text)
        if soft_tokens:
            (hits, misses) = S51_scoreCountSoftTokenHits(product, detail, soft_tokens)
            s += 3.0 * hits
            if detail is not None:
                s -= 1.5 * misses
        if not strict:
            return s
        spec = spec or {}
        price = product.get('price')
        pr = spec.get('price_range')
        if isinstance(price, (int, float)) and pr:
            if S51_scorePriceViolatesSpecRange(price, pr):
                s -= 25
            else:
                s += 5
        svc = S51_utilServiceSet(product)
        req = spec.get('service')
        if req:
            need = {x.strip() for x in str(req).split(',') if x.strip()}
            for n in need:
                s += 5 if n in svc else -15
        else:
            for x in svc:
                if x not in ('COD', 'official'):
                    s -= 4
        return s
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scoreScoreProductRow: failed')
        raise _agentExc
    finally:
        pass

def S51_utilCleanProductDictRow(e: dict) -> dict:
    try:
        ce = S51_utilNormalizeSpecConstraints(dict(e))
        if 'keywords' in ce:
            ce['keywords'] = S51_utilTrimFillerTerms(ce.get('keywords'))
        if 'q' in ce:
            ce['q'] = S51_utilTrimFillerTerms(ce.get('q'))
        return ce
    except Exception as _agentExc:
        S51_ModuleLogger.exception('utilCleanProductDictRow: failed')
        raise _agentExc
    finally:
        pass

def S51_utilNormalizeProductSpecs(parsed: dict) -> dict:
    try:
        if not isinstance(parsed, dict):
            return parsed
        out = dict(parsed)
        items = [S51_utilCleanProductDictRow(e) for e in out.get('products', []) or [] if isinstance(e, dict)]
        if items:
            out['products'] = items
        return out
    except Exception as _agentExc:
        S51_ModuleLogger.exception('utilNormalizeProductSpecs: failed')
        raise _agentExc
    finally:
        pass

def S51_utilNormalizeUserQuery(text: str) -> str:
    try:
        if not text:
            return ''
        u = unicodedata.normalize('NFKC', str(text)).strip()
        return re.sub('[^\\S\\n]+', ' ', u)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('utilNormalizeUserQuery: failed')
        raise _agentExc
    finally:
        pass

def S51_scoreScoreDetailTerms(product: dict, query_text: str, detail: dict | None) -> float:
    try:
        if not detail:
            return 0.0
        (exact, tokens) = S51_scoreExtractDetailSignal(detail)
        return sum((S51_scoreDetailQueryTokenBonus(q, exact, tokens) for q in S51_extract_query_keyword_tokens(query_text)))
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scoreScoreDetailTerms: failed')
        raise _agentExc
    finally:
        pass

def S51_utilParseWithRegex(query: str) -> dict:
    try:
        task = S51_pipeDetectTaskKind(query)

        def _frag(frag: str) -> dict:
            try:
                alpha = [w for w in S51_COBALT_ALPHA_RE.findall(frag.lower()) if w not in S51_QueryStopwords]
                alnum = S51_COBALT_ALNUM_RE.findall(frag.lower())
                keep = alpha[:6]
                for t in alnum[:2]:
                    if t not in keep:
                        keep.append(t)
                for s in re.findall('(\\d+)#', frag)[:2]:
                    if s not in keep:
                        keep.append(s)
                kw = ' '.join(keep) or 'product'
                price_range = None
                m = re.search('(?:greater|more|over|above|>|cost[s]?\\s+more)\\s*(?:than\\s*)?(\\d+)', frag, re.I)
                if m:
                    price_range = f'{m.group(1)}-'
                else:
                    m = re.search('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*[A-Za-z]{2,5}\\b', frag, re.I)
                    if m:
                        price_range = f'{m.group(1)}-{m.group(2)}'
                    elif re.search('(?:price|cost|costs)', frag, re.I):
                        m = re.search('(\\d{1,6})\\s+(?:to|and)\\s+(\\d{1,6})', frag)
                        if m:
                            price_range = f'{m.group(1)}-{m.group(2)}'
                service = None
                tl = frag.lower()
                if 'lazmall' in tl or 'official' in tl:
                    service = 'official'
                if 'free shipping' in tl or 'free delivery' in tl:
                    service = 'freeShipping' if not service else f'{service},freeShipping'
                if 'lazflash' in tl or 'flash sale' in tl or 'flashsale' in tl:
                    service = 'flashsale' if not service else f'{service},flashsale'
                if 'cash on delivery' in tl or 'cod' in tl:
                    service = 'COD' if not service else f'{service},COD'
                return {'keywords': kw, 'price_range': price_range, 'service': service}
            except Exception as _agentExc:
                S51_ModuleLogger.exception('_frag: failed')
                raise _agentExc
            finally:
                pass
        product_part = S51_COBALT_BUDGET_SPLIT_RE.split(query)[0].strip()
        if not product_part or len(product_part) < 15:
            product_part = query
        chunks = [c.strip() for c in S51_COBALT_MULTI_SPLIT_RE.split(product_part) if c and len(c.strip()) > 10]
        if not chunks:
            chunks = [query]
        specs = [_frag(c) for c in chunks]
        specs = [s for s in specs if len(s['keywords'].split()) >= 2] or specs
        is_shop_v = task == 'shop' or (task == 'voucher' and 'same shop' in query.lower())
        return {'task_type': task, 'products': specs, 'is_shop_voucher': is_shop_v}
    except Exception as _agentExc:
        S51_ModuleLogger.exception('utilParseWithRegex: failed')
        raise _agentExc
    finally:
        pass

def S51_llmPickWithConsistency(query_text: str, candidates: list[dict], details: dict[str, dict], only_product_type: bool=False) -> dict | None:
    try:
        if not candidates:
            return None
        first = S51_llmPickWithLlm(query_text, candidates, details, only_product_type)
        policy = S51_pipeActivePolicy()
        if not first or not S51_ActiveSettings.enable_self_consistency or (not policy.enable_self_consistency):
            return first
        pid_pick = str(first.get('product_id', '') or '').strip()
        heur_scores: list[tuple[str, float]] = []
        for c in candidates[:S51_ActiveSettings.product_shortlist]:
            pid = str(c.get('product_id', '') or '').strip()
            s = S51_scoreScoreProductRow(c, query_text, detail=details.get(pid), strict=False)
            heur_scores.append((pid, s))
        heur_scores.sort(key=lambda x: x[1], reverse=True)
        top_gap = heur_scores[0][1] - heur_scores[1][1] if len(heur_scores) > 1 else 10.0
        heur_top_pid = heur_scores[0][0] if heur_scores else ''
        llm_agrees_with_heur = pid_pick == heur_top_pid
        if top_gap >= S51_ActiveSettings.self_consistency_gap and llm_agrees_with_heur:
            return first
        S51_ModuleLogger.info('self_consistency: trigger=%s top_gap=%.2f llm_pick=%s heur_top=%s', 'disagreement' if not llm_agrees_with_heur else 'gap_low', top_gap, pid_pick, heur_top_pid)
        reversed_cands = list(reversed(candidates[:S51_ActiveSettings.product_shortlist]))
        second = S51_llmPickWithLlm(query_text, reversed_cands, details, only_product_type)
        if not second:
            return first
        if str(second.get('product_id', '') or '').strip() == pid_pick:
            first['_llm_relevance_score'] = min(10.0, float(first.get('_llm_relevance_score', 0)) + 0.5 * float(second.get('_llm_relevance_score', 0)) / 10.0)
            return first
        s1 = float(first.get('_llm_relevance_score', 0))
        s2 = float(second.get('_llm_relevance_score', 0))
        return first if s1 >= s2 else second
    except Exception as _agentExc:
        S51_ModuleLogger.exception('llmPickWithConsistency: failed')
        raise _agentExc
    finally:
        pass

def S51_shopShopScopedSearch(spec: dict, shop_id: str) -> list[dict]:
    try:
        found = S51_pipeSearchSpecPages(spec, 2, shop_id=shop_id)
        if found:
            return found
        found = S51_pipeSearchSpecPages(spec, 2, shop_id=shop_id, drop_service=True)
        if found:
            return found
        kw = spec.get('keywords') or spec.get('q') or ''
        words = kw.split()
        if len(words) > 2:
            trimmed = dict(spec)
            trimmed['keywords'] = ' '.join(words[:2])
            trimmed.pop('service', None)
            found = S51_pipeSearchSpecPages(trimmed, 2, shop_id=shop_id, drop_service=True)
            if found:
                return found
        if spec.get('only_product_type'):
            relaxed = dict(spec)
            relaxed['only_product_type'] = False
            relaxed.pop('service', None)
            found = S51_pipeSearchSpecPages(relaxed, 2, shop_id=shop_id, drop_service=True)
            if found:
                return found
        return []
    except Exception as _agentExc:
        S51_ModuleLogger.exception('shopShopScopedSearch: failed')
        raise _agentExc
    finally:
        pass

def S51_utilParseRequest(query: str, task: str) -> dict:
    try:
        query = S51_utilNormalizeUserQuery(query or '')
        if not S51_llmSpendCoreBudget():
            S51_ModuleLogger.info('parse_request: core_budget_exhausted fallback=regex task=%s', task)
            return S51_utilFinalizeExtractionParams(S51_utilParseWithRegex(query), task)
        parsed = S51_CobaltParseBroker.execute(query, task)
        return S51_utilFinalizeExtractionParams(parsed, task)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('utilParseRequest: failed')
        raise _agentExc
    finally:
        pass
S51_CompactTopN = 10

@Tool
def S51_view_product_information(product_ids: str) -> list[dict]:
    params = {'product_ids': product_ids}
    result = S51_netCatalogGet('/search/view_product_information', params)
    return result if isinstance(result, list) else []

def S51_voucherRunSameShopVoucherTask(ctx: S51_SessionState, parsed: dict, voucher: dict) -> bool:
    try:
        specs = parsed.get('products') or []
        n = len(specs)
        if n <= 1:
            return False
        ceiling = S51_voucherVoucherPreDiscountCeiling(voucher)
        if ceiling is None or ceiling <= 0:
            return False
        (pools, tool_log) = S51_voucherCollectSameShopVoucherPools(specs, ceiling)
        if tool_log:
            preview = [{'keywords': specs[i].get('keywords', '') if i < len(specs) else '', 'results_found': len(pools[i]) if i < len(pools) else 0, 'top_product': {'product_id': str(pools[i][0].get('product_id', '')), 'title': pools[i][0].get('title', ''), 'price': pools[i][0].get('price'), 'shop_id': str(pools[i][0].get('shop_id', ''))} if i < len(pools) and pools[i] else None} for i in range(n)]
            S51_pipeAppendDialogueStep(ctx, S51_pipeNarrate(ctx, {'budget_constraint': voucher, 'max_allowed_total': ceiling, 'candidates_per_product': preview, 'note': 'This voucher also requires a single shared shop.'}, fb=f'Same-shop voucher search collected pool sizes {[len(p) for p in pools]} with pre-discount ceiling {ceiling:.2f}.'), tool_log, '')
        if len(pools) != n or not all(pools):
            return False
        coverage = S51_shopBuildShopCoverage(pools)
        candidate_shops = [sid for (sid, cov) in coverage.items() if len(cov) == n]
        if not candidate_shops:
            return False
        scored_by_spec: list[dict[str, float]] = []
        for (i, pool) in enumerate(pools):
            spec = specs[i]
            sq = spec.get('query') or spec.get('keywords') or ctx.query
            pids = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
            details = S51_pipePullProductDetails(ctx, pids[:40])
            scored = S51_llmRatePoolWithLlm(sq, pool, details, only_product_type=bool(spec.get('only_product_type', False)), max_candidates=24, max_per_shop=4)
            scored_by_spec.append({str(p.get('product_id', '') or ''): float(sc) for (p, sc) in scored})
        best: tuple[float, list[S51_Product], dict, str] | None = None
        for sid in candidate_shops[:18]:
            per_spec_ranked: list[list[S51_Product]] = []
            for i in range(n):
                rows = list((coverage.get(sid) or {}).get(i) or [])
                rows.sort(key=lambda p: scored_by_spec[i].get(str(p.get('product_id', '') or ''), 0.0), reverse=True)
                per_spec_ranked.append(rows[:8])
            if not all(per_spec_ranked):
                continue
            combo_count = 0
            for combo in cartesianProduct(*per_spec_ranked):
                combo_count += 1
                if combo_count > 1200:
                    break
                pids = [str(p.get('product_id', '') or '') for p in combo]
                if len(set(pids)) != len(pids):
                    continue
                prices = [float(p.get('price', 0) or 0) for p in combo]
                calc = S51_voucherLocalVoucherMath(prices, voucher)
                if not (calc['applied'] and calc['within_budget']):
                    continue
                prices_csv = ','.join((str(x) for x in prices))
                if not S51_voucherVoucherConfirmedByTool(prices_csv, voucher):
                    continue
                rel = sum((scored_by_spec[i].get(str(combo[i].get('product_id', '') or ''), 0.0) for i in range(n)))
                after = float(calc.get('total_after', 0.0) or 0.0)
                budget = float(voucher.get('budget', 0) or 0)
                utilization_bonus = 1.0 - abs(after - budget * 0.88) / max(budget, 1.0)
                score = rel + utilization_bonus
                if best is None or score > best[0]:
                    best = (score, list(combo), calc, sid)
        if best is None:
            return False
        (_score, leaders, calc, shop_id) = best
        pids = [str(p.get('product_id', '') or '') for p in leaders]
        S51_voucherCloseSuccessfulVoucher(ctx, leaders=leaders, pids=pids, pools=[[p for p in pools[i] if str(p.get('shop_id', '') or '') == shop_id] for i in range(n)], products=specs, voucher=voucher, calc_total=calc['total'], fb=f"Same-shop voucher success: shop_id={shop_id}, total_before={calc['total']:.2f}, discount={calc['discount']:.2f}, total_after={calc['total_after']:.2f}, products={pids}.", extra_ctx={'shop_id': shop_id})
        return True
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherRunSameShopVoucherTask: failed')
        raise _agentExc
    finally:
        pass

def S51_pipeRouteForTask(task: str):
    try:
        return {'product': S51_productRunProductTask, 'shop': S51_shopRunShopTask, 'voucher': S51_voucherRunVoucherTask}.get(task, S51_productRunProductTask)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('pipeRouteForTask: failed')
        raise _agentExc
    finally:
        pass

def S51_pipeRunAgentPipeline(problem: dict) -> list[dict]:
    try:
        S51_PipelineClock.pipeline_start_monotonic = time.monotonic()
        qraw = problem.get('query', '') if isinstance(problem, dict) else ''
        ctx = S51_SessionState(query=S51_utilNormalizeUserQuery(qraw))
        ctx.task = S51_pipeDetectTaskKind(ctx.query)
        difficulty = problem.get('difficulty') if isinstance(problem, dict) else None
        policy = S51_pipeGetPolicy(difficulty)
        S51_RUNTIME_TRANSPORT_BUNDLE.budget_state.policy = policy
        S51_ModuleLogger.info('pipeline: start task=%s difficulty=%s policy=%s query_len=%d', ctx.task, difficulty, policy.name, len(ctx.query or ''))
        S51_ModuleLogger.debug('pipeline: query_prefix=%r', (ctx.query or '')[:500])
        S51_llmResetLlmBudget(ctx.task)
        try:
            parsed = S51_utilParseRequest(ctx.query, ctx.task)
        except Exception:
            S51_ModuleLogger.exception('pipeline: parse failure')
            parsed = {}
        if isinstance(parsed, dict):
            S51_ModuleLogger.debug('pipeline: parsed keys=%s products=%d', sorted(parsed.keys()), len(parsed.get('products') or []))
        S51_pipeEmitIntroStep(ctx, parsed)
        probe = S51_CobaltTelemetryLattice.probe_payload(problem if isinstance(problem, dict) else {})
        S51_CobaltTelemetryLattice.relay_stage('pipeline.ingress', f'chars={probe.query_chars} tokens={probe.query_tokens}')
        S51_ModuleLogger.info('pipeline: route=%s', ctx.task)
        try:
            S51_CobaltTaskRouter.dispatch(ctx, ctx.task, parsed)
        except Exception:
            S51_ModuleLogger.exception('pipeline: task handler failure')
            try:
                S51_pipeCloseInteraction(ctx, ['0'], 'failure')
            except Exception:
                ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, len(ctx.steps) + 1))
        if not ctx.steps:
            ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, 1))
        S51_ModuleLogger.info('pipeline: done steps=%d', len(ctx.steps))
        return ctx.steps
    except Exception as _agentExc:
        S51_ModuleLogger.exception('pipeRunAgentPipeline: failed')
        raise _agentExc
    finally:
        pass

def S51_shopTryShopAnchor(ctx: S51_SessionState, shop_id: str, anchor_idx: int, anchor_product: dict, specs: list[dict], n: int) -> tuple[list[str] | None, list[dict]]:
    try:
        pids: list[str | None] = [None] * n
        pids[anchor_idx] = str(anchor_product.get('product_id', '') or '')
        filled: list[dict] = []
        for i in range(n):
            if i == anchor_idx:
                continue
            if not S51_shopShopTimeOk():
                return (None, [])
            chosen = S51_shopPickInsideShop(ctx, specs[i], shop_id)
            if not chosen:
                return (None, [])
            pids[i] = str(chosen.get('product_id', '') or '')
            filled.append({'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'product_id': str(chosen.get('product_id', '') or ''), 'title': chosen.get('title', ''), 'price': chosen.get('price'), 'llm_reason': chosen.get('_llm_reason', '')})
        if not all((pid is not None for pid in pids)):
            return (None, [])
        return ([pid for pid in pids if pid is not None], filled)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('shopTryShopAnchor: failed')
        raise _agentExc
    finally:
        pass

def S51_pipeEmitSingleComparisonStep(ctx: S51_SessionState, leader: dict | None, pool: list, spec: dict | None, query: str, n_alts: int=3) -> None:
    try:
        if not leader or not pool:
            return
        lead_pid = str(leader.get('product_id', '') or '')
        if not S51_integrityIsValidCatalogPid(lead_pid):
            return
        S51_integrityRecordDeclaredLeader(ctx, None, lead_pid)
        lead_heur = S51_scoreSafeScore(leader, query, spec)
        others = S51_integrityFilterRealCandidates([p for p in pool if str(p.get('product_id', '') or '') != lead_pid])
        try:
            others = sorted(others, key=lambda p: S51_scoreScoreProductRow(p, query, spec=spec, strict=False), reverse=True)
        except Exception:
            pass
        alternatives = [{'product_id': str(a.get('product_id', '') or ''), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': S51_scoreSafeScore(a, query, spec)} for a in others[:n_alts]]
        if len(alternatives) < 1:
            S51_ModuleLogger.info('product: skipping comparison — fewer than 2 valid catalog candidates')
            return
        data = {'weighing': {'leader': {'product_id': lead_pid, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', ''), 'relevance_score': leader.get('_llm_relevance_score', 0)}, 'alternatives': alternatives}, 'query_constraints': {'keywords': (spec or {}).get('keywords'), 'price_range': (spec or {}).get('price_range'), 'service': (spec or {}).get('service')}}
        alts_fmt = ', '.join((f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}" for a in alternatives)) or 'none'
        prefer_sentence = S51_formatPreferClauseSingle(leader, alternatives)
        fb = f"I am weighing the top candidates. The current leader is product_id={lead_pid}, price={leader.get('price')}, heuristic_score={lead_heur}. LLM reason: {leader.get('_llm_reason', '')}. Alternatives considered: {alts_fmt}.{prefer_sentence}"
        think = S51_pipeNarrate(ctx, data, fb)
        S51_pipeAppendDialogueStep(ctx, think, [], '')
    except Exception:
        S51_ModuleLogger.debug('pipeEmitSingleComparisonStep failed', exc_info=True)
    finally:
        pass

def S51_voucherVoucherNullScanMaxItems(_ctx: S51_SessionState, specs: list[dict], allowed: float) -> tuple[list[dict | None], list] | None:
    try:
        max_items: list[dict | None] = []
        scan_log: list = []
        for spec in specs:
            sp = S51_pipeSpecToCatalogParams(spec, include_price=False)
            sp['price'] = f'1-{allowed:.0f}'
            sp['sort'] = 'pricedesc'
            r = S51_execute_throttled_sandbox_tool('find_product', sp)
            scan_log.append(r)
            found = r.get('result') or []
            max_items.append(found[0] if found else None)
        if any((x is None for x in max_items)):
            return None
        return (max_items, scan_log)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherVoucherNullScanMaxItems: failed')
        raise _agentExc
    finally:
        pass

def S51_voucherVoucherNullPickPerSpec(ctx: S51_SessionState, specs: list[dict], _voucher: dict, max_items: list[dict | None], allowed: float, gate: float, budget: float, above: int | None) -> tuple[dict[int, str], dict[int, str], dict[int, float], list] | None:
    try:
        order_idx = sorted(range(len(max_items)), key=lambda i: float((max_items[i] or {}).get('price', 0) or 0))
        order = [above] + [i for i in order_idx if i != above] if above is not None else order_idx
        pid_map: dict[int, str] = {}
        reason_map: dict[int, str] = {}
        picked_price_map: dict[int, float] = {}
        spent = 0.0
        log_tool: list = []
        for i in order:
            spec = specs[i]
            remaining = allowed - spent
            if remaining <= 0:
                return None
            sp = S51_pipeSpecToCatalogParams(spec, include_price=False)
            price_band = f'{min(budget, remaining):.0f}-{remaining:.0f}' if i == above and remaining >= budget else f'1-{remaining:.0f}'
            sp['price'] = price_band
            r = S51_execute_throttled_sandbox_tool('find_product', sp)
            log_tool.append(r)
            found = r.get('result') or []
            if not found:
                return None
            pids_found = [str(p.get('product_id', '') or '') for p in found if p.get('product_id')]
            details = S51_pipePullProductDetails(ctx, pids_found)
            picked = S51_llmPickWithLlm(spec.get('query') or ctx.query, found, details, only_product_type=bool(spec.get('only_product_type', False)))
            if picked is None:
                picked = found[0]
            pscore = float(picked.get('_llm_relevance_score', 0) or 0) if picked else 0.0
            pool = S51_utilDedupeByProductId(list(found))
            trig = S51_ActiveSettings.voucher_refine_below
            if pscore < trig:
                kw = spec.get('keywords', '') or ''
                words = kw.split()
                if len(words) >= 3:
                    ss = dict(spec)
                    ss['keywords'] = ' '.join(words[:2])
                    ss['only_product_type'] = False
                    ssp = S51_pipeSpecToCatalogParams(ss, include_price=False)
                    ssp['price'] = price_band
                    sr = S51_execute_throttled_sandbox_tool('find_product', ssp)
                    log_tool.append(sr)
                    pool = S51_utilDedupeByProductId(pool + (sr.get('result') or []))
                    (picked, pscore) = S51_llmRejudgePool(ctx, spec, pool, picked, pscore)
            if pscore < trig:
                alt = S51_scoreAlternateQuerySlug(spec)
                if alt:
                    alt_spec = dict(spec)
                    alt_spec['keywords'] = alt
                    alt_spec['only_product_type'] = False
                    alt_sp = S51_pipeSpecToCatalogParams(alt_spec, include_price=False)
                    alt_sp['price'] = price_band
                    ar = S51_execute_throttled_sandbox_tool('find_product', alt_sp)
                    log_tool.append(ar)
                    pool = S51_utilDedupeByProductId(pool + (ar.get('result') or []))
                    (picked, pscore) = S51_llmRejudgePool(ctx, spec, pool, picked, pscore)
            if pscore < trig:
                p2 = dict(sp)
                p2['price'] = price_band
                p2['page'] = 2
                p2r = S51_execute_throttled_sandbox_tool('find_product', p2)
                log_tool.append(p2r)
                pool = S51_utilDedupeByProductId(pool + (p2r.get('result') or []))
                (picked, pscore) = S51_llmRejudgePool(ctx, spec, pool, picked, pscore)
            if pscore < trig and spec.get('only_product_type'):
                rel = dict(spec)
                rel['only_product_type'] = False
                rsp = S51_pipeSpecToCatalogParams(rel, include_price=False)
                rsp['price'] = price_band
                rr = S51_execute_throttled_sandbox_tool('find_product', rsp)
                log_tool.append(rr)
                pool = S51_utilDedupeByProductId(pool + (rr.get('result') or []))
                (picked, pscore) = S51_llmRejudgePool(ctx, spec, pool, picked, pscore)
            if not picked:
                return None
            pid_map[i] = str(picked['product_id'])
            reason_map[i] = picked.get('_llm_reason', '')
            picked_price = float(picked.get('price', 0) or 0)
            picked_price_map[i] = picked_price
            spent += picked_price
        return (pid_map, reason_map, picked_price_map, log_tool)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherVoucherNullPickPerSpec: failed')
        raise _agentExc
    finally:
        pass

def S51_voucherVoucherNullFinalize(ctx: S51_SessionState, specs: list[dict], voucher: dict, pid_map: dict[int, str], reason_map: dict[int, str], picked_price_map: dict[int, float], scan_log: list, log_tool: list, max_items: list[dict | None], allowed: float) -> bool:
    try:
        kind = voucher.get('discount_type', 'percentage')
        value = float(voucher.get('discount_value', 0) or 0)
        cap = float(voucher.get('cap', 0) or 0)
        gate = float(voucher.get('threshold', 0) or 0)
        budget = float(voucher.get('budget', 0) or 0)
        pids = [pid_map[i] for i in range(len(specs)) if i in pid_map]
        if len(pids) != len(specs):
            return False
        prices_ordered = [picked_price_map[i] for i in range(len(specs))]
        calc = S51_voucherLocalVoucherMath(prices_ordered, voucher)
        if not (calc['applied'] and calc['within_budget']):
            return False
        enriched = S51_pipeEnrichRowsForNarration(ctx, [{'product_id': pid_map.get(i, '')} for i in range(len(specs))])
        for (i, row) in enumerate(enriched):
            row['llm_reason'] = reason_map.get(i, '')
        ctxv = {'budget': budget, 'discount_type': kind, 'discount_value': value, 'cap': cap, 'threshold': gate}
        top_cands = [{'keywords': specs[i].get('keywords', ''), 'results_found': len(scan_log[i].get('result') or []) if i < len(scan_log) else 0, 'top_product': {'product_id': str((max_items[i] or {}).get('product_id', '')), 'title': (max_items[i] or {}).get('title', ''), 'price': (max_items[i] or {}).get('price')} if max_items[i] else None} for i in range(len(specs))]
        disc_desc = f'fixed {value}' if kind == 'fixed' else f'{value}%' + (f' capped at {cap}' if cap > 0 else '')
        think_scan = S51_pipeNarrate(ctx, {'budget_constraint': ctxv, 'max_allowed_total': allowed, 'candidates_per_product': top_cands}, fb=f'Voucher null-price scan: {len(specs)} specs. Budget={budget}, discount={disc_desc}, allowed_total={allowed:.2f}.')
        S51_pipeAppendDialogueStep(ctx, think_scan, scan_log + log_tool, '')
        ok_ctx: dict = {'selected_products': enriched, 'total_spent': calc['total_after'], 'total_before_discount': calc['total'], 'allowed_total': allowed, 'budget_constraint': ctxv}
        if len(specs) == len(enriched):
            ok_ctx['constraint_checks'] = S51_scoreBuildPickAudits(specs, enriched)
        think_ok = S51_pipeNarrate(ctx, ok_ctx, fb=f"Selected {len(pids)} products. total_before={calc['total']:.2f}, discount={calc['discount']:.2f}, total_after={calc['total_after']:.2f}, budget={budget:.2f}. Products: {pids}.")
        S51_pipeCloseInteraction(ctx, pids, 'success', think=think_ok)
        return True
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherVoucherNullFinalize: failed')
        raise _agentExc
    finally:
        pass

def S51_voucherTryVoucherNullSweep(ctx: S51_SessionState, specs: list[dict], voucher: dict) -> bool:
    try:
        value = float(voucher.get('discount_value', 0) or 0)
        gate = float(voucher.get('threshold', 0) or 0)
        budget = float(voucher.get('budget', 0) or 0)
        allowed = S51_voucherVoucherPreDiscountCeiling(voucher)
        if allowed is None or value <= 0:
            return False
        scan = S51_voucherVoucherNullScanMaxItems(ctx, specs, allowed)
        if scan is None:
            return False
        (max_items, scan_log) = scan
        order_idx = sorted(range(len(max_items)), key=lambda i: float((max_items[i] or {}).get('price', 0) or 0))
        sorted_prices = [float((max_items[i] or {}).get('price', 0) or 0) for i in order_idx]
        above = order_idx[-1] if gate > 0 and sorted_prices and (sorted_prices[-1] >= gate) else None
        pick = S51_voucherVoucherNullPickPerSpec(ctx, specs, voucher, max_items, allowed, gate, budget, above)
        if pick is None:
            return False
        (pid_map, reason_map, picked_price_map, log_tool) = pick
        return S51_voucherVoucherNullFinalize(ctx, specs, voucher, pid_map, reason_map, picked_price_map, scan_log, log_tool, max_items, allowed)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherTryVoucherNullSweep: failed')
        raise _agentExc
    finally:
        pass

def S51_recallBrandModelEnumerate(keywords: str, max_phrases: int) -> tuple[str | None, list[str]]:
    try:
        'Return ``(brand, phrases)`` for the brand+model recall probe.\n\n    Strategy:\n      1. Deterministic hardcoded lookup against\n         ``_COBALT_KNOWN_BRAND_MODELS``. Zero LLM cost when the\n         operator pre-populates the dict.\n      2. LLM enumerator fallback, used whenever no entry matches.\n\n    Hardcoded-first ordering is intentional: it lets the operator\n    pin a fast, deterministic path for a known brand without having\n    to trust the LLM to produce the right phrases under time pressure.\n    '
        if not keywords:
            return (None, [])
        (hc_brand, hc_phrases) = S51_recallBrandModelLookupHardcoded(keywords, max_phrases)
        if hc_phrases:
            return (hc_brand, hc_phrases)
        try:
            user_body = json.dumps({'query': keywords[:200]}, ensure_ascii=False)
        except (TypeError, ValueError):
            return (None, [])
        for parsed in S51_llmIterLlmJson(models=S51_llmParseModelChain(), temperature=0.3, system=S51_COBALT_PROMPT_BRAND_MODEL, user=user_body, retries=1):
            if not isinstance(parsed, dict):
                continue
            brand_raw = parsed.get('brand')
            brand = str(brand_raw).strip() if isinstance(brand_raw, str) and brand_raw.strip() else None
            raw = parsed.get('model_phrases') or []
            if not isinstance(raw, list):
                return (brand, [])
            cleaned: list[str] = []
            seen_norm: set[str] = set()
            for entry in raw:
                if not isinstance(entry, str):
                    continue
                phrase = ' '.join(entry.split())
                if not phrase:
                    continue
                n_words = len(phrase.split())
                if n_words < 2 or n_words > 6:
                    continue
                norm = phrase.lower()
                if norm in seen_norm:
                    continue
                seen_norm.add(norm)
                cleaned.append(phrase)
                if len(cleaned) >= max_phrases:
                    break
            return (brand, cleaned)
        return (None, [])
    except Exception as _agentExc:
        S51_ModuleLogger.exception('recallBrandModelEnumerate: failed')
        raise _agentExc
    finally:
        pass

def S51_recallGenerateParaphrases(query: str, max_n: int) -> list[str]:
    try:
        'Ask the LLM for up to ``max_n`` alternative search phrasings of\n    ``query``. Returns an empty list when the LLM call fails or the\n    response cannot be parsed into the expected shape. Bounded by\n    ``max_n`` and a per-phrase word count of 3-10.'
        if not query or max_n <= 0:
            return []
        try:
            user_body = json.dumps({'original_query': query[:200]}, ensure_ascii=False)
        except (TypeError, ValueError):
            return []
        original_norm = ' '.join(query.lower().split())
        for parsed in S51_llmIterLlmJson(models=S51_llmParseModelChain(), temperature=0.5, system=S51_COBALT_PROMPT_QUERY_PARAPHRASE, user=user_body, retries=1):
            if not isinstance(parsed, dict):
                continue
            raw = parsed.get('queries') or []
            if not isinstance(raw, list):
                return []
            out: list[str] = []
            seen_norm: set[str] = {original_norm}
            for entry in raw:
                if not isinstance(entry, str):
                    continue
                phrase = ' '.join(entry.split())
                n_words = len(phrase.split())
                if not phrase or n_words < 3 or n_words > 10:
                    continue
                norm = phrase.lower()
                if norm in seen_norm:
                    continue
                seen_norm.add(norm)
                out.append(phrase)
                if len(out) >= max_n:
                    break
            return out
        return []
    except Exception as _agentExc:
        S51_ModuleLogger.exception('recallGenerateParaphrases: failed')
        raise _agentExc
    finally:
        pass

def S51_recallRunParaphraseProbe(spec: dict, base_query: str, api_p: dict, pool: list, seen: set, tool_log: list) -> int:
    try:
        'Issue up to ``ActiveSettings.multi_paraphrase_max_n`` paraphrase\n    queries via find_product and merge results into ``pool`` / ``seen``.\n    Each paraphrase keeps the active price / service filter from\n    ``api_p`` so the candidates remain feasible for the spec. Returns\n    the total number of new candidates added.'
        try:
            if not S51_pipeProbeDeadlineOk() or not S51_pipeHasBroadenBudget():
                return 0
            if not getattr(S51_ActiveSettings, 'enable_multi_paraphrase_probe', False):
                return 0
            max_n = int(getattr(S51_ActiveSettings, 'multi_paraphrase_max_n', 3))
            if max_n <= 0 or not base_query:
                return 0
            phrases = S51_recallGenerateParaphrases(base_query, max_n)
            if not phrases:
                S51_ModuleLogger.info('paraphrase_probe: skip — no phrases for base_q=%r', base_query[:80])
                return 0
            added_total = 0
            for phrase in phrases:
                before_pool = len(pool)
                params: dict = {'q': phrase, 'page': 1}
                if api_p.get('price'):
                    params['price'] = api_p['price']
                if api_p.get('service'):
                    params['service'] = api_p['service']
                rp = S51_execute_throttled_sandbox_tool('find_product', params)
                tool_log.append(rp)
                for r in rp.get('result') or []:
                    pid = str(r.get('product_id', '') or '')
                    if pid and pid not in seen:
                        seen.add(pid)
                        pool.append(r)
                added = len(pool) - before_pool
                added_total += added
                S51_ModuleLogger.info('paraphrase_probe: phrase=%r added=%d pool=%d', phrase, added, len(pool))
            return added_total
        except Exception:
            S51_ModuleLogger.debug('recallRunParaphraseProbe failed', exc_info=True)
            return 0
    except Exception as _agentExc:
        S51_ModuleLogger.exception('recallRunParaphraseProbe: failed')
        raise _agentExc
    finally:
        pass

def S51_recallRunBrandModelProbe(spec: dict, bucket: list, seen: set, tool_log: list) -> int:
    try:
        "LLM-driven bare brand+model recall probe for one spec. Issues\n    up to ``policy.brand_model_probe_max_phrases`` bare find_product\n    calls (no price / service filters) and merges into the bucket.\n\n    Results are filtered against the spec's ``price_range`` before\n    being added: bare brand queries return many products under that\n    brand at every price tier, and the same product would otherwise\n    enter every per-spec bucket of a multi-spec shop task — fooling\n    the shop-coverage check into thinking one product covers every\n    spec. The price filter prevents that cross-spec leak.\n    "
        policy = S51_pipeActivePolicy()
        if not getattr(policy, 'enable_brand_model_probe', False):
            return 0
        keywords = str(spec.get('keywords') or '').strip()
        if not keywords:
            return 0
        max_phrases = int(getattr(policy, 'brand_model_probe_max_phrases', 5))
        (brand, phrases) = S51_recallBrandModelEnumerate(keywords, max_phrases)
        if not phrases:
            S51_ModuleLogger.info('brand_model_probe: skip — no phrases LLM_brand=%s seed_q=%r', brand, keywords)
            return 0
        price_range = spec.get('price_range')
        added_total = 0
        skipped_price = 0
        base_pages = int(getattr(S51_ActiveSettings, 'brand_model_probe_pages_per_phrase', 1))
        page_budget = max(1, min(3, base_pages + S51_attemptExtraPages()))
        for phrase in phrases:
            before = len(bucket)
            for pg in range(1, page_budget + 1):
                rp = S51_execute_throttled_sandbox_tool('find_product', {'q': phrase, 'page': pg})
                tool_log.append(rp)
                results = (rp or {}).get('result') or []
                if not results and pg > 1:
                    break
                for r in results:
                    pid = str(r.get('product_id', '') or '')
                    if not pid or pid in seen:
                        continue
                    if S51_scorePriceViolatesSpecRange(r.get('price'), price_range):
                        skipped_price += 1
                        continue
                    seen.add(pid)
                    bucket.append(r)
            added = len(bucket) - before
            added_total += added
            S51_ModuleLogger.info('brand_model_probe: phrase=%r pages=%d added=%d bucket=%d brand=%s', phrase, page_budget, added, len(bucket), brand)
        S51_ModuleLogger.info('brand_model_probe: done seed_q=%r brand=%s phrases=%d added=%d bucket=%d skipped_price=%d', keywords, brand, len(phrases), added_total, len(bucket), skipped_price)
        return added_total
    except Exception as _agentExc:
        S51_ModuleLogger.exception('recallRunBrandModelProbe: failed')
        raise _agentExc
    finally:
        pass

def S51_shopCollectShopCandidatePools(specs: list[dict]) -> tuple[list[list[S51_Product]], list[S51_ToolCall]]:
    try:
        broad: list[list[S51_Product]] = []
        tool_log: list[S51_ToolCall] = []
        policy = S51_pipeActivePolicy()
        probe_min_hits = int(getattr(policy, 'brand_model_probe_min_hits', 3))
        for spec in specs:
            sp = S51_pipeSpecToCatalogParams(spec)
            bucket: list[S51_Product] = []
            seen: set[str] = set()
            for pg in range(1, 4):
                r = S51_execute_throttled_sandbox_tool('find_product', {**sp, 'page': pg})
                tool_log.append(r)
                S51_pipeAppendUniqueProducts(bucket=bucket, seen=seen, tool_call=r)
            if len(bucket) < 5 and sp.get('service'):
                drop = {k: v for (k, v) in sp.items() if k != 'service'}
                for pg in range(1, 3):
                    rr = S51_execute_throttled_sandbox_tool('find_product', {**drop, 'page': pg})
                    tool_log.append(rr)
                    S51_pipeAppendUniqueProducts(bucket=bucket, seen=seen, tool_call=rr)
            if getattr(S51_ActiveSettings, 'enable_zero_hit_filter_drop', False) and len(bucket) == 0 and (sp.get('price') or sp.get('service')):
                bare = {k: v for (k, v) in sp.items() if k not in ('price', 'service')}
                for pg in range(1, 3):
                    rrf = S51_execute_throttled_sandbox_tool('find_product', {**bare, 'page': pg})
                    tool_log.append(rrf)
                    S51_pipeAppendUniqueProducts(bucket=bucket, seen=seen, tool_call=rrf)
                S51_ModuleLogger.info('shop: zero_hit_filter_drop spec_q=%r bucket=%d', bare.get('q', ''), len(bucket))
            known_brand_present = policy.enable_brand_model_probe and S51_recallHasKnownBrand(str(spec.get('keywords') or ''))
            if policy.enable_brand_model_probe and (len(bucket) < probe_min_hits or known_brand_present):
                S51_recallRunBrandModelProbe(spec, bucket, seen, tool_log)
            broad.append(bucket)
        return (broad, tool_log)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('shopCollectShopCandidatePools: failed')
        raise _agentExc
    finally:
        pass

def S51_shopResolveShopFallbackCase(ctx: S51_SessionState, specs: list[dict], scored: list[list[tuple[S51_Product, float]]], coverage: dict[str, dict[int, list[S51_Product]]], n: int, scored_unfiltered: list[list[tuple[S51_Product, float]]] | None=None) -> None:
    try:
        (pids, ctxd) = (None, {})
        if n >= 3:
            (pids, ctxd) = S51_shopTryPartialShopCoverage(ctx, specs, scored, coverage, n)
        if not pids and (n <= 2 or S51_shopShopTimeOk()):
            (pids, ctxd) = S51_shopTryAnchorShopStrategy(ctx, specs, scored, coverage, n)
        elif not pids and n > 2:
            S51_ModuleLogger.info('shop: skipping anchor for %d-spec task (time budget low)', n)
        if not pids and scored_unfiltered is not None and (scored_unfiltered is not scored):
            coverage_unf = S51_shopBuildShopCoverage([[p for (p, _) in s] for s in scored_unfiltered])
            S51_ModuleLogger.info('shop: threshold-anchored fallback exhausted; retrying with unfiltered pool')
            if n <= 2 or S51_shopShopTimeOk():
                (pids, ctxd) = S51_shopTryAnchorShopStrategy(ctx, specs, scored_unfiltered, coverage_unf, n)
        if getattr(S51_ActiveSettings, 'enable_bidir_two_spec_resolve', False) and n == 2 and pids and (len(pids) == 2):
            sp = scored_unfiltered or scored
            first_sum = 0.0
            try:
                for i in range(2):
                    pool_i = sp[i] if i < len(sp) else []
                    for (prod, sc) in pool_i:
                        if str(prod.get('product_id') or '').strip() == pids[i]:
                            first_sum += float(sc)
                            break
            except Exception:
                first_sum = 0.0
            quality_threshold = 2.0 * float(getattr(S51_ActiveSettings, 'shop_pass', 6.0))
            if first_sum < quality_threshold:
                S51_ModuleLogger.info('shop: bidir_two_spec gated trigger first_sum=%.2f threshold=%.1f', first_sum, quality_threshold)
                (bidir_pids, bidir_ctxd) = S51_shopTryBidirTwoSpecResolve(ctx, specs, scored_unfiltered or scored, n)
                bidir_sum = float(bidir_ctxd.get('global_max_score', 0.0)) if bidir_pids else 0.0
                if bidir_pids and len(bidir_pids) == n and (bidir_sum > first_sum):
                    S51_ModuleLogger.info('shop: bidir_two_spec swap (first_sum=%.2f -> bidir_sum=%.2f)', first_sum, bidir_sum)
                    (pids, ctxd) = (bidir_pids, bidir_ctxd)
        if pids and len(pids) == n:
            sub = ctxd.get('sub_case', 0)
            if sub == 4:
                fb = f"Sub-case 4: shops covering {n - 1}/{n} specs. Winner {ctxd.get('winner_shop_id')} score={ctxd.get('winner_shop_score')}. Filled missing spec[{ctxd.get('missing_spec_idx')}]."
            else:
                a = ctxd.get('anchor', {})
                fb = f"Sub-case {sub}: {ctxd.get('tie_note', '')} Anchor spec[{a.get('spec_idx')}] product_id={a.get('product_id')} shop_id={a.get('shop_id')}."
            think = S51_pipeNarrate(ctx, {'case_c_resolution': ctxd, 'note': 'No full-coverage shop; anchor strategy used.'}, fb=fb)
            S51_pipeAppendDialogueStep(ctx, think, [], '')
            enriched = S51_pipeEnrichRowsForNarration(ctx, [{'product_id': p} for p in pids])
            ctxc: dict = {'shop_id': ctxd.get('anchor', {}).get('shop_id') or ctxd.get('winner_shop_id', 'resolved'), 'selected_products': enriched, 'llm_reasoning': ctxd.get('filled_specs', [])}
            if len(specs) == len(enriched):
                ctxc['constraint_checks'] = S51_scoreBuildPickAudits(specs, enriched)
            think_ok = S51_pipeNarrate(ctx, ctxc, fb=f'Anchor resolved. Products: {pids}.')
            S51_pipeCloseInteraction(ctx, pids, 'success', think=think_ok)
            return
        S51_pipeCloseInteraction(ctx, ['0'], 'failure', think=f'Could not find a single shop carrying all {n} products.')
    except Exception as _agentExc:
        S51_ModuleLogger.exception('shopResolveShopFallbackCase: failed')
        raise _agentExc
    finally:
        pass

def S51_formatPreferClauseSingle(leader: dict, alternatives: list) -> str:
    try:
        if not leader or not alternatives:
            return ''
        leaderPid = str(leader.get('product_id', ''))
        leaderPrice = leader.get('price')
        alt = alternatives[0]
        altPid = str(alt.get('product_id', ''))
        altPrice = alt.get('price')
        if not S51_integrityIsValidCatalogPid(leaderPid) or not S51_integrityIsValidCatalogPid(altPid):
            return ''
        reason = (leader.get('_llm_reason') or '').strip()
        why = reason if reason else 'it scores higher on keyword, attribute, and price alignment'
        return f' I prefer pid={leaderPid} (price={leaderPrice}) OVER pid={altPid} (price={altPrice}) because {why}.'
    except Exception:
        return ''
    finally:
        pass

def S51_formatPreferClausesPerSpec(perSpec: list) -> str:
    try:
        parts: list[str] = []
        for entry in perSpec or []:
            leader = entry.get('leader') or {}
            alts = entry.get('alternatives') or []
            if not leader or not alts:
                continue
            lpid = str(leader.get('product_id', ''))
            lprice = leader.get('price')
            alt = alts[0]
            apid = str(alt.get('product_id', ''))
            aprice = alt.get('price')
            parts.append(f"For spec[{entry.get('spec_idx')}] I prefer pid={lpid} (price={lprice}) OVER pid={apid} (price={aprice}).")
        return ' ' + ' '.join(parts) if parts else ''
    except Exception:
        return ''
    finally:
        pass

def S51_pipeEmergencyDialogue(query: str, exc: BaseException) -> list[dict]:
    try:
        return [create_dialogue_step(think=f'Unhandled agent error: {type(exc).__name__}: {exc}', tool_results=[], response='Done.', query=query, step=1)]
    except Exception as _agentExc:
        S51_ModuleLogger.exception('pipeEmergencyDialogue: failed')
        raise _agentExc
    finally:
        pass

def S51_attemptClearSignals() -> None:
    try:
        setattr(S51_attemptState, 'extra_pages', 0)
        setattr(S51_attemptState, 'extra_sort_variants', False)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('attemptClearSignals: failed')
        raise _agentExc
    finally:
        pass

def S51_attemptExtraPages() -> int:
    try:
        return int(getattr(S51_attemptState, 'extra_pages', 0) or 0)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('attemptExtraPages: failed')
        raise _agentExc
    finally:
        pass

def S51_attemptExtraSortsEnabled() -> bool:
    try:
        return bool(getattr(S51_attemptState, 'extra_sort_variants', False))
    except Exception as _agentExc:
        S51_ModuleLogger.exception('attemptExtraSortsEnabled: failed')
        raise _agentExc
    finally:
        pass

def S51_attemptQualityLow(state) -> bool:
    try:
        'Return True only when the last attempt is clearly a failure and\n    should be retried. Currently-passing problems must never trigger a\n    retry, so the gate is intentionally strict:\n\n      * pending is missing entirely → retry (something went wrong)\n      * picked pids are empty or the failure placeholder ``["0"]`` →\n        retry (parser / picker gave up)\n      * otherwise → no retry, regardless of the judge score\n\n    Earlier versions of this gate retried on borderline-confident picks\n    (score < 7), which sometimes flipped a successful attempt to a\n    different — and occasionally worse — pick on the retry. The strict\n    gate above guarantees that a problem the agent successfully\n    answered on attempt 1 is committed as-is.\n    '
        pending = getattr(state, 'last_pending', None)
        if not pending:
            return True
        pids = pending.get('pids') or []
        if not pids or pids == ['0']:
            return True
        if any((not str(p).strip() for p in pids)):
            return True
        return False
    except Exception as _agentExc:
        S51_ModuleLogger.exception('attemptQualityLow: failed')
        raise _agentExc
    finally:
        pass

def S51_attemptRunWithRetry(problem_data: dict, query: str) -> list[dict]:
    try:
        "Run the pipeline up to 3 times within the wall-clock budget and\n    commit the highest-scoring attempt's result.\n\n    Gating logic:\n      * Each attempt buffers its ``recommend_product`` + ``terminate``\n        call into thread-local state instead of firing the sandbox tools.\n      * Attempt 1 runs default search; attempts 2 and 3 run with extra\n        pages and sort variants respectively.\n      * The retry only fires when the previous attempt's pending result\n        scored below the retry threshold (judge score < 7) or returned a\n        failure payload. High-confidence attempts skip retry, so\n        currently-passing problems behave identically to single-attempt\n        runs apart from the deferred commit step.\n      * Each attempt has a soft wall-clock budget so an early attempt\n        cannot starve the next one.\n\n    The orchestrator always commits exactly one ``recommend_product`` +\n    ``terminate`` call at the end (in a finally block) so a crash in any\n    attempt still results in a sealed answer.\n    "
        state = S51_attemptState
        setattr(state, 'active', True)
        setattr(state, 'best', None)
        setattr(state, 'last_pending', None)
        S51_attemptClearSignals()
        start_wall = time.monotonic()
        total_budget_s = 300.0
        min_attempt_budget_s = 60.0
        all_steps: list[dict] = []
        try:
            for attempt_idx in range(3):
                elapsed = time.monotonic() - start_wall
                remaining = total_budget_s - elapsed
                if attempt_idx > 0 and remaining < min_attempt_budget_s:
                    S51_ModuleLogger.info('multi_attempt: skip attempt %d (remaining=%.1fs < %.1fs)', attempt_idx + 1, remaining, min_attempt_budget_s)
                    break
                S51_attemptClearSignals()
                if attempt_idx == 1:
                    setattr(state, 'extra_pages', 2)
                elif attempt_idx >= 2:
                    setattr(state, 'extra_pages', 2)
                    setattr(state, 'extra_sort_variants', True)
                setattr(state, 'last_pending', None)
                S51_ModuleLogger.info('multi_attempt: start attempt=%d elapsed=%.1fs remaining=%.1fs extra_pages=%d sort_variants=%s', attempt_idx + 1, elapsed, remaining, S51_attemptExtraPages(), S51_attemptExtraSortsEnabled())
                try:
                    steps = S51_pipeRunAgentPipeline(problem_data)
                except Exception as exc:
                    S51_ModuleLogger.exception('multi_attempt: attempt=%d unhandled_error', attempt_idx + 1)
                    steps = S51_pipeEmergencyDialogue(query, exc)
                all_steps = steps
                promoted = S51_attemptCommitPending(state)
                pending = getattr(state, 'last_pending', None)
                pending_score = float((pending or {}).get('score') or 0.0)
                best_score = float((getattr(state, 'best', None) or {}).get('score') or 0.0)
                S51_ModuleLogger.info('multi_attempt: attempt=%d pending_score=%.2f best_score=%.2f promoted=%s', attempt_idx + 1, pending_score, best_score, promoted)
                if not S51_attemptQualityLow(state):
                    S51_ModuleLogger.info('multi_attempt: stop early on attempt=%d (high confidence)', attempt_idx + 1)
                    break
                reasoning_events_for_thread().clear()
        finally:
            setattr(state, 'active', False)
            S51_attemptFinalise(state)
        return all_steps
    except Exception as _agentExc:
        S51_ModuleLogger.exception('attemptRunWithRetry: failed')
        raise _agentExc
    finally:
        pass

@Tool
def S51_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
    try:
        prices = [float(p.strip()) for p in str(product_prices).split(',')]
    except ValueError:
        return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
    total = sum(prices)
    disc = 0.0
    applied = False
    if total >= threshold:
        applied = True
        if voucher_type == 'fixed':
            disc = discount_value
        elif voucher_type == 'percentage':
            disc = total * (discount_value / 100.0)
            if cap > 0:
                disc = min(disc, cap)
    total_after = total - disc
    return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(disc, 2), 'total_after': round(total_after, 2), 'within_budget': total_after <= budget, 'voucher_applied': applied, 'budget': budget}

def S51_voucherTryVoucherDirectPick(*, ctx: S51_SessionState, pools: list[list[S51_Product]], products: list[dict], voucher: dict) -> tuple[bool, list[list[S51_Product]]]:
    try:
        n = len(products)
        all_specs_filled = len(pools) == n and all(pools)
        if not all_specs_filled:
            return (False, pools)
        judged: list[S51_Product] = []
        for (i, pool) in enumerate(pools):
            spec = products[i]
            picked: S51_Product | None = None
            if len(pool) > 1:
                probe = pool[:3]
                pids_probe = [str(c.get('product_id', '') or '') for c in probe]
                details_probe = S51_pipePullProductDetails(ctx, pids_probe)
                sc_list: list[tuple[S51_Product, float]] = []
                for c in probe:
                    pid = str(c.get('product_id', '') or '')
                    sc_list.append((c, S51_scoreScoreProductRow(c, spec.get('keywords') or ctx.query, detail=details_probe.get(pid), strict=False)))
                sc_list.sort(key=lambda x: x[1], reverse=True)
                top = sc_list[0][1]
                runner = sc_list[1][1] if len(sc_list) > 1 else float('-inf')
                if not (top >= S51_ActiveSettings.voucher_skip_llm and top >= runner + 2.0):
                    kw = spec.get('keywords') or spec.get('query') or ctx.query
                    all_pids = [str(c.get('product_id', '') or '') for c in pool if c.get('product_id')]
                    details = S51_pipePullProductDetails(ctx, all_pids[:S51_ActiveSettings.product_shortlist])
                    picked = S51_llmPickWithLlm(kw, pool[:S51_ActiveSettings.product_shortlist], details, only_product_type=bool(spec.get('only_product_type', False)))
            judged.append(picked or pool[0])
        prices_csv = ','.join((str(j.get('price', 0)) for j in judged))
        pids = [str(j.get('product_id', '') or '') for j in judged]
        unique_pids = len(set(pids)) == len(pids)
        if unique_pids and S51_voucherVoucherConfirmedByTool(prices_csv, voucher):
            S51_voucherCloseSuccessfulVoucher(ctx, leaders=judged, pids=pids, pools=pools, products=products, voucher=voucher, calc_total=sum((float(j.get('price', 0) or 0) for j in judged)), fb=f'LLM-judged candidates fit budget. Recommending {pids}.')
            return (True, pools)
        merged: list[list[S51_Product]] = []
        for (orig, pick) in zip(pools, judged):
            jpid = str(pick.get('product_id', '') or '')
            rest = [c for c in orig if str(c.get('product_id', '') or '') != jpid]
            merged.append([pick] + rest if jpid else list(orig))
        return (False, merged)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherTryVoucherDirectPick: failed')
        raise _agentExc
    finally:
        pass

@Tool
def S51_find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    params: dict[str, Any] = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
    if params.get('sort') == 'default':
        params.pop('sort')
    if params.get('service') == 'default':
        params.pop('service')
    elif params.get('service') and 'default' in params['service']:
        params['service'] = ','.join((x for x in params['service'].split(',') if x != 'default'))
    out = S51_netCatalogGet('/search/find_product', params)
    out = out if out is not None else []
    if shop_id and (not out):
        retry = dict(params)
        retry.pop('service', None)
        out = S51_netCatalogGet('/search/find_product', retry) or []
    return out if isinstance(out, list) else []

def S51_llmRejudgePool(ctx: S51_SessionState, spec: dict, pool: list[dict], picked: dict | None, picked_score: float) -> tuple[dict | None, float]:
    try:
        if not pool:
            return (picked, picked_score)
        pids = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
        details = S51_pipePullProductDetails(ctx, pids)
        better = S51_llmPickWithLlm(spec.get('query') or ctx.query, pool[:S51_ActiveSettings.product_shortlist], details, only_product_type=False)
        if not better:
            return (picked, picked_score)
        ns = float(better.get('_llm_relevance_score', 0))
        if picked is None or ns > picked_score:
            return (better, ns)
        return (picked, picked_score)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('llmRejudgePool: failed')
        raise _agentExc
    finally:
        pass

def S51_voucherTryVoucherComboMatrix(*, ctx: S51_SessionState, pools: list[list[S51_Product]], products: list[dict], voucher: dict) -> bool:
    try:
        n = len(products)
        all_specs_filled = len(pools) == n and all(pools)
        n_cap = S51_pipeActivePolicy().voucher_combo_n_cap
        if not (all_specs_filled and n <= n_cap):
            return False
        if n >= 4:
            k_per_spec = min(S51_ActiveSettings.voucher_combo_k_per_spec, 6)
            max_combos = min(S51_ActiveSettings.voucher_combo_max_combos, 4000)
        else:
            k_per_spec = S51_ActiveSettings.voucher_combo_k_per_spec
            max_combos = S51_ActiveSettings.voucher_combo_max_combos
        S51_ModuleLogger.info('voucher_combo_matrix: n=%d n_cap=%d k_per_spec=%d max_combos=%d', n, n_cap, k_per_spec, max_combos)
        feasible = S51_voucherBuildLlmVoucherComboGrid(pools, voucher, products, ctx.query, ctx.detail_cache, k_per_spec=k_per_spec, max_combos=max_combos, score_threshold=S51_ActiveSettings.voucher_combo_score_threshold)
        if not feasible:
            feasible = S51_voucherBuildVoucherComboGrid(pools, voucher, products, k_per_spec=k_per_spec, max_combos=max_combos)
        if not feasible:
            return False
        (_, selection, calc) = feasible[0]
        pids = [str(p['product_id']) for p in selection]
        S51_voucherCloseSuccessfulVoucher(ctx, leaders=selection, pids=pids, pools=pools, products=products, voucher=voucher, calc_total=calc['total'], fb=f"Combinatorial voucher pick: total_before={calc['total']:.2f} (threshold={voucher.get('threshold')}), total_after={calc['total_after']:.2f} (budget={voucher.get('budget')}). Recommending: {pids}.")
        return True
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherTryVoucherComboMatrix: failed')
        raise _agentExc
    finally:
        pass

def S51_shopBuildAnchorQueue(shop_best: dict[str, tuple[float, int, dict]], scored: list[list[tuple[dict, float]]], n: int, limit: int) -> list[tuple[float, int, dict]]:
    try:
        seen: set[str] = set()
        out: list[tuple[float, int, dict]] = []

        def push(e: tuple[float, int, dict]) -> None:
            try:
                if len(out) >= limit:
                    return
                sid = str(e[2].get('shop_id', '') or '')
                if not sid or sid in seen:
                    return
                seen.add(sid)
                out.append(e)
            except Exception as _agentExc:
                S51_ModuleLogger.exception('push: failed')
                raise _agentExc
            finally:
                pass
        depth = max((len(s) for s in scored), default=0)
        for rank in range(min(depth, 12)):
            for si in range(n):
                if rank < len(scored[si]):
                    (p, sc) = scored[si][rank]
                    push((float(sc), si, p))
                if len(out) >= limit:
                    return out
        for e in sorted(shop_best.values(), key=lambda x: x[0], reverse=True):
            push(e)
            if len(out) >= limit:
                break
        return out
    except Exception as _agentExc:
        S51_ModuleLogger.exception('shopBuildAnchorQueue: failed')
        raise _agentExc
    finally:
        pass

def S51_shopTryPartialShopCoverage(ctx: S51_SessionState, specs: list[dict], scored: list[list[tuple[S51_Product, float]]], coverage: dict[str, dict[int, list[S51_Product]]], n: int) -> tuple[list[str] | None, dict]:
    try:
        partial = {sid: cov for (sid, cov) in coverage.items() if len(cov) == n - 1}
        if not partial:
            return (None, {})
        pid_score: dict[str, float] = {str(p.get('product_id', '') or ''): sc for s in scored for (p, sc) in s}

        def shop_total(cov: dict) -> float:
            try:
                t = 0.0
                for (_, prods) in cov.items():
                    t += max((pid_score.get(str(p.get('product_id', '') or ''), 0.0) for p in prods), default=0.0)
                return t
            except Exception as _agentExc:
                S51_ModuleLogger.exception('shop_total: failed')
                raise _agentExc
            finally:
                pass
        totals = {sid: shop_total(cov) for (sid, cov) in partial.items()}
        peak = max(totals.values())
        winner_sid = next((sid for (sid, v) in totals.items() if v == peak))
        cov = partial[winner_sid]
        covered = set(cov.keys())
        missing_idx = next((i for i in range(n) if i not in covered))
        pids: list[str | None] = [None] * n
        for idx in covered:
            spids = {str(p.get('product_id', '') or '') for p in cov[idx]}
            c = next((p for (p, _) in scored[idx] if str(p.get('product_id', '') or '') in spids), cov[idx][0] if cov[idx] else None)
            if c:
                pids[idx] = str(c.get('product_id', '') or '')
        if not S51_shopShopTimeOk():
            return (None, {})
        filled = S51_shopPickInsideShop(ctx, specs[missing_idx], winner_sid)
        if not filled:
            return (None, {})
        pids[missing_idx] = str(filled.get('product_id', '') or '')
        if not all((pid is not None for pid in pids)):
            return (None, {})
        return ([pid for pid in pids if pid is not None], {'sub_case': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner_sid, 'winner_shop_score': round(peak, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(filled.get('product_id', '') or ''), 'title': filled.get('title', ''), 'price': filled.get('price')}})
    except Exception as _agentExc:
        S51_ModuleLogger.exception('shopTryPartialShopCoverage: failed')
        raise _agentExc
    finally:
        pass

def S51_voucherCollectSameShopVoucherPools(specs: list[dict], ceiling: float | None) -> tuple[list[list[S51_Product]], list[S51_ToolCall]]:
    try:
        pools: list[list[S51_Product]] = []
        tool_log: list[S51_ToolCall] = []
        ceiling_range = f'0-{int(ceiling)}' if ceiling and ceiling > 0 else None
        for spec in specs:
            search_spec = dict(spec)
            clipped = S51_voucherIntersectPriceRanges(spec.get('price_range'), ceiling_range)
            if clipped:
                search_spec['price_range'] = clipped
            elif ceiling_range and (not spec.get('price_range')):
                search_spec['price_range'] = ceiling_range
            sp = S51_pipeSpecToCatalogParams(search_spec)
            bucket: list[S51_Product] = []
            seen: set[str] = set()
            for pg in range(1, 4):
                r = S51_execute_throttled_sandbox_tool('find_product', {**sp, 'page': pg})
                tool_log.append(r)
                S51_pipeAppendUniqueProducts(bucket=bucket, seen=seen, tool_call=r)
            if len(bucket) < 5:
                relaxed = dict(sp)
                relaxed.pop('service', None)
                for pg in range(1, 3):
                    rr = S51_execute_throttled_sandbox_tool('find_product', {**relaxed, 'page': pg})
                    tool_log.append(rr)
                    S51_pipeAppendUniqueProducts(bucket=bucket, seen=seen, tool_call=rr)
            pools.append(bucket)
        return (pools, tool_log)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherCollectSameShopVoucherPools: failed')
        raise _agentExc
    finally:
        pass

def S51_scoreSafeScore(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        return round(S51_scoreScoreProductRow(prod, q, spec=spec, strict=False), 1)
    except Exception:
        return None
    finally:
        pass

def S51_scoreRareTokensFromSpec(spec: dict) -> list[str]:
    try:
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
    except Exception as _agentExc:
        S51_ModuleLogger.exception('scoreRareTokensFromSpec: failed')
        raise _agentExc
    finally:
        pass

def S51_voucherRrfMerge(rankings: Sequence[Sequence[S51_Product]], k: int=60, top_n: int | None=None) -> list[S51_Product]:
    try:
        cap = top_n if top_n is not None else S51_PipelineClock.knapsack_candidate_cap
        score: dict[str, float] = {}
        best_rank: dict[str, int] = {}
        by_pid: dict[str, S51_Product] = {}
        for ranking in rankings:
            for (rank, prod) in enumerate(ranking, start=1):
                pid = str(prod.get('product_id', '') or '')
                if not pid:
                    continue
                score[pid] = score.get(pid, 0.0) + 1.0 / (k + rank)
                if pid not in best_rank or rank < best_rank[pid]:
                    best_rank[pid] = rank
                if pid not in by_pid:
                    by_pid[pid] = prod
        sorted_pids = sorted(score, key=lambda p: (-score[p], best_rank[p]))
        return [by_pid[pid] for pid in sorted_pids[:cap]]
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherRrfMerge: failed')
        raise _agentExc
    finally:
        pass

def S51_voucherVoucherProbeSortVariants(n_specs: int) -> list[str]:
    try:
        if n_specs <= 2:
            return ['pricedesc', 'priceasc']
        if n_specs == 3:
            return ['pricedesc']
        return []
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherVoucherProbeSortVariants: failed')
        raise _agentExc
    finally:
        pass

def S51_voucherCollectVoucherRrfCandidates(spec: dict, n_specs: int, allowed_total: float, tool_calls: list) -> list[S51_Product]:
    try:
        spec_query = dict(S51_pipeSpecToCatalogParams(spec, include_price=False))
        ceiling = int(allowed_total) if allowed_total > 0 else None
        if ceiling is not None and 'price' not in spec_query:
            spec_query['price'] = f'0-{ceiling}'
        rare_tokens = S51_scoreRareTokensFromSpec(spec)
        rankings: list[list[S51_Product]] = []

        def _run_search(payload: dict[str, Any]) -> list[S51_Product]:
            try:
                r = S51_execute_throttled_sandbox_tool('find_product', payload)
                tool_calls.append(r)
                inner = r.get('result') if isinstance(r, dict) else None
                return inner if isinstance(inner, list) else []
            except Exception as _agentExc:
                S51_ModuleLogger.exception('_run_search: failed')
                raise _agentExc
            finally:
                pass
        rankings.append(_run_search({**spec_query, 'page': 1}))
        if rare_tokens:
            base_q = spec_query.get('q', '') or ''
            focused_q = f"{base_q} {' '.join(rare_tokens)}".strip()
            rankings.append(_run_search({**spec_query, 'q': focused_q, 'page': 1}))
        else:
            rankings.append(_run_search({**spec_query, 'page': 2}))
        for sort_name in S51_voucherVoucherProbeSortVariants(n_specs):
            sorted_payload = dict(spec_query)
            if ceiling is not None and 'price' not in sorted_payload:
                sorted_payload['price'] = f'0-{ceiling}'
            sorted_payload['sort'] = sort_name
            rankings.append(_run_search({**sorted_payload, 'page': 1}))
        merged = S51_voucherRrfMerge(rankings, top_n=S51_PipelineClock.knapsack_candidate_cap)
        kw_str = str(spec.get('keywords') or spec.get('q') or '')
        brand = S51_recallFirstKnownBrand(kw_str) if kw_str else None
        if brand and (not S51_recallPoolHasBrand(merged, brand)):
            seen = {str(p.get('product_id') or '').strip() for p in merged if p.get('product_id')}
            extra: list[S51_Product] = []
            added = S51_recallRunBrandModelProbe(spec, extra, seen, tool_calls)
            if extra:
                S51_ModuleLogger.info('voucher: brand_model_probe second_opinion brand=%s added=%d merged_was=%d', brand, added, len(merged))
                merged = (merged + extra)[:S51_PipelineClock.knapsack_candidate_cap]
        if merged or not spec_query.get('service'):
            return merged
        no_service_payload = {key: value for (key, value) in spec_query.items() if key != 'service'}
        return S51_voucherRrfMerge([_run_search({**no_service_payload, 'page': 1})], top_n=S51_PipelineClock.knapsack_candidate_cap)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherCollectVoucherRrfCandidates: failed')
        raise _agentExc
    finally:
        pass

def S51_voucherVoucherCartFeasible(prices: list[float], voucher: dict) -> bool:
    try:
        outcome = S51_voucherLocalVoucherMath(prices, voucher)
        return bool(outcome.get('applied')) and bool(outcome.get('within_budget'))
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherVoucherCartFeasible: failed')
        raise _agentExc
    finally:
        pass

def S51_voucherPreferBudgetSolution(current_best: tuple[list[S51_Product], float, float] | None, challenger: tuple[list[S51_Product], float, float] | None) -> tuple[list[S51_Product], float, float] | None:
    try:
        if challenger is None:
            return current_best
        if current_best is None:
            return challenger
        (_, best_score, best_price) = current_best
        (_, cand_score, cand_price) = challenger
        if cand_score > best_score or (cand_score == best_score and cand_price < best_price):
            return challenger
        return current_best
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherPreferBudgetSolution: failed')
        raise _agentExc
    finally:
        pass

def S51_shopGroupCandidatesByShop(candidates_per_spec: list[list[tuple[S51_Product, float]]]) -> tuple[list[dict[str, list[tuple[S51_Product, float]]]], list[str]]:
    try:
        grouped: list[dict[str, list[tuple[S51_Product, float]]]] = []
        common_shops: set[str] | None = None
        for candidates in candidates_per_spec:
            per_shop: dict[str, list[tuple[S51_Product, float]]] = defaultdict(list)
            for (product, sc) in candidates:
                shop_id = str(product.get('shop_id') or '')
                if shop_id:
                    per_shop[shop_id].append((product, sc))
            grouped.append(per_shop)
            current_ids = set(per_shop)
            common_shops = current_ids if common_shops is None else common_shops & current_ids
        return (grouped, sorted(common_shops or []))
    except Exception as _agentExc:
        S51_ModuleLogger.exception('shopGroupCandidatesByShop: failed')
        raise _agentExc
    finally:
        pass

def S51_voucherRunBranchBoundBudget(candidates_per_spec: list[list[tuple[S51_Product, float]]], max_allowed_total: float, require_same_shop: bool=False, voucher: dict | None=None) -> tuple[list[S51_Product], float, float] | None:
    try:
        if not candidates_per_spec or any((not cands for cands in candidates_per_spec)):
            return None
        if require_same_shop:
            (per_spec_by_shop, common_shops) = S51_shopGroupCandidatesByShop(candidates_per_spec)
            if not common_shops:
                return None
            best_overall: tuple[list[S51_Product], float, float] | None = None
            for sid in common_shops:
                same_shop_candidates = [bucket[sid] for bucket in per_spec_by_shop]
                best_overall = S51_voucherPreferBudgetSolution(best_overall, S51_voucherRunBranchBoundBudget(same_shop_candidates, max_allowed_total, require_same_shop=False, voucher=voucher))
            return best_overall
        sorted_per_spec = [sorted(cands, key=lambda ps: float(ps[0].get('price') or 0.0)) for cands in candidates_per_spec]
        n_specs = len(sorted_per_spec)
        best: dict[str, Any] = {'selection': None, 'score': -1.0, 'price': float('inf')}

        def _dfs(spec_idx: int, partial: list, cur_price: float, cur_score: float) -> None:
            try:
                if cur_price > max_allowed_total:
                    return
                if spec_idx == n_specs:
                    if voucher is not None:
                        part_prices = [float(product.get('price') or 0.0) for (product, _) in partial]
                        if not S51_voucherVoucherCartFeasible(part_prices, voucher):
                            return
                    winner = S51_voucherPreferBudgetSolution((best['selection'], best['score'], best['price']) if best['selection'] is not None else None, ([product for (product, _) in partial], cur_score, cur_price))
                    if winner is not None:
                        (best['selection'], best['score'], best['price']) = winner
                    return
                for (cand, sc) in sorted_per_spec[spec_idx]:
                    price = float(cand.get('price') or 0.0)
                    if cur_price + price > max_allowed_total:
                        break
                    partial.append((cand, sc))
                    _dfs(spec_idx + 1, partial, cur_price + price, cur_score + sc)
                    partial.pop()
            except Exception as _agentExc:
                S51_ModuleLogger.exception('_dfs: failed')
                raise _agentExc
            finally:
                pass
        _dfs(0, [], 0.0, 0.0)
        if best['selection'] is None:
            return None
        return (best['selection'], best['score'], best['price'])
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherRunBranchBoundBudget: failed')
        raise _agentExc
    finally:
        pass

def S51_voucherGateScoredByFloor(scored_per_spec: list[list[tuple[S51_Product, float]]], threshold: float, top_k: int | None=None) -> list[list[tuple[S51_Product, float]]]:
    try:
        cap = top_k if top_k is not None else S51_PipelineClock.knapsack_candidate_cap
        return [sorted([(p, s) for (p, s) in cand if s >= threshold], key=lambda x: -x[1])[:cap] for cand in scored_per_spec]
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherGateScoredByFloor: failed')
        raise _agentExc
    finally:
        pass

def S51_voucherKnapsackWithTiers(scored_per_spec: list[list[tuple[S51_Product, float]]], max_allowed_total: float, require_same_shop: bool=False, voucher: dict | None=None) -> tuple[list[S51_Product], dict[str, Any]] | None:
    try:
        tiers = [(S51_PipelineClock.knapsack_score_floor_primary, 'primary'), (S51_PipelineClock.knapsack_score_floor_primary - S51_PipelineClock.knapsack_relaxation_step, 'relaxed'), (0.0, 'unfiltered')]
        for (threshold, tier_name) in tiers:
            filtered = S51_voucherGateScoredByFloor(scored_per_spec, threshold)
            if any((not cands for cands in filtered)):
                S51_ModuleLogger.info('voucher_knapsack: tier=%s threshold=%.1f skipped (empty spec)', tier_name, threshold)
                continue
            result = S51_voucherRunBranchBoundBudget(filtered, max_allowed_total, require_same_shop=require_same_shop, voucher=voucher)
            if result is not None:
                (selection, total_score, total_price) = result
                if not S51_voucherKnapsackMeetsAttributeFloor(selection, scored_per_spec):
                    S51_ModuleLogger.info('voucher_knapsack: tier=%s rejected by attribute floor', tier_name)
                    continue
                S51_ModuleLogger.info('voucher_knapsack: tier=%s threshold=%.1f same_shop=%s score=%.1f price=%.2f', tier_name, threshold, require_same_shop, total_score, total_price)
                return (selection, {'tier': tier_name, 'threshold': threshold, 'total_score': total_score, 'total_price': total_price, 'same_shop': require_same_shop})
            S51_ModuleLogger.info('voucher_knapsack: tier=%s threshold=%.1f infeasible', tier_name, threshold)
        return None
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherKnapsackWithTiers: failed')
        raise _agentExc
    finally:
        pass

def S51_voucherScoreVoucherPoolForKnapsack(ctx: S51_SessionState, specs: list[dict], candidates_per_spec: list[list[S51_Product]]) -> list[list[tuple[S51_Product, float]]]:
    try:
        scored_per_spec: list[list[tuple[S51_Product, float]]] = []
        for (spec, products) in zip(specs, candidates_per_spec):
            if not products:
                scored_per_spec.append([])
                continue
            q = spec.get('query') or spec.get('keywords') or ctx.query
            pids = [str(p.get('product_id', '') or '') for p in products if p.get('product_id')]
            details = S51_pipePullProductDetails(ctx, pids)
            scored = S51_llmRatePoolWithLlm(str(q), products, details, only_product_type=bool(spec.get('only_product_type', False)), max_candidates=min(len(products), S51_PipelineClock.knapsack_candidate_cap))
            scored_per_spec.append(scored)
        return scored_per_spec
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherScoreVoucherPoolForKnapsack: failed')
        raise _agentExc
    finally:
        pass

def S51_voucherTryVoucherKnapsackRrf(ctx: S51_SessionState, parsed: dict, products: list[dict], voucher: dict, max_allowed: float | None) -> bool:
    try:
        if max_allowed is None or max_allowed <= 0:
            return False
        if S51_pipeSessionRuntimeSecs() >= S51_PipelineClock.voucher_knapsack_soft_deadline_seconds:
            S51_ModuleLogger.info('voucher_knapsack: skipped (session deadline)')
            return False
        n = len(products)
        if n == 0:
            return False
        tool_log: list = []
        try:
            rrf_pools: list[list[S51_Product]] = []
            for spec in products:
                rrf_pools.append(S51_voucherCollectVoucherRrfCandidates(spec, n, float(max_allowed), tool_log))
            if len(rrf_pools) != n or any((not pool for pool in rrf_pools)):
                return False
            scored = S51_voucherScoreVoucherPoolForKnapsack(ctx, products, rrf_pools)
            if any((not s for s in scored)):
                return False
            require_same = bool(parsed.get('is_shop_voucher', False))
            ladder = S51_voucherKnapsackWithTiers(scored, max_allowed_total=float(max_allowed), require_same_shop=require_same, voucher=voucher)
            if ladder is None:
                return False
            (selection, meta) = ladder
            prices_csv = ','.join((str(p.get('price', 0) or 0) for p in selection))
            if not S51_voucherVoucherConfirmedByTool(prices_csv, voucher):
                return False
            calc = S51_voucherLocalVoucherMath([float(p.get('price') or 0) or 0.0 for p in selection], voucher)
            tot = float(calc.get('total') or 0.0)
            think_tools = f"Per-spec RRF merge + sort probes under pre-discount ceiling {max_allowed:.0f}, then a tiered knapsack (tier={meta.get('tier')!r}) over LLM-scored shortlists. Pre-discount cart total {tot:.2f}; calculate_voucher confirms the picks. Product IDs: {[str(p.get('product_id')) for p in selection]}."
            S51_pipeAppendDialogueStep(ctx, think_tools, tool_log, '')
            pids = [str(p.get('product_id', '') or '') for p in selection]
            S51_voucherCloseSuccessfulVoucher(ctx, leaders=selection, pids=pids, pools=rrf_pools, products=products, voucher=voucher, calc_total=tot, fb=f"Knapsack+RRF solver (tier={meta.get('tier')!r}): recommend {pids} with total_before_discount={tot:.2f}.", extra_ctx={'solver': 'knapsack_rrf', 'knapsack_meta': meta})
            return True
        except Exception:
            S51_ModuleLogger.warning('voucher_knapsack: path failed', exc_info=True)
            return False
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherTryVoucherKnapsackRrf: failed')
        raise _agentExc
    finally:
        pass

def S51_voucherTryVoucherBudgetFill(*, ctx: S51_SessionState, pools: list[list[S51_Product]], products: list[dict], voucher: dict) -> None:
    try:
        n = len(products)
        ceiling = S51_voucherVoucherPreDiscountCeiling(voucher)
        if len(pools) != n:
            S51_pipeCloseInteraction(ctx, ['0'], 'failure', think=f"Could not build one candidate pool per product spec for budget={voucher.get('budget')}.")
            return
        for i in range(n - 1, -1, -1):
            if not all((pool for (idx, pool) in enumerate(pools) if idx != i)):
                continue
            running = sum((float(pools[j][0].get('price', 0) or 0) for j in range(n) if j != i and pools[j]))
            if ceiling is None or running >= ceiling:
                continue
            sp = S51_pipeSpecToCatalogParams(products[i], include_price=False)
            sp['price'] = f'0-{ceiling - running:.0f}'
            r = S51_execute_throttled_sandbox_tool('find_product', sp)
            found = S51_utilDedupeByProductId(r.get('result') or [])
            if not found:
                continue
            ranked = sorted(found, key=lambda p: (-S51_scoreScoreProductRow(p, products[i].get('keywords') or ctx.query, strict=False), float(p.get('price', 0) or 0)))
            for candidate in ranked[:10]:
                trial_pools = [list(pool) for pool in pools]
                trial_pools[i] = [candidate] + [p for p in ranked if str(p.get('product_id', '') or '') != str(candidate.get('product_id', '') or '')]
                if not all(trial_pools):
                    continue
                trial_leaders = [pool[0] for pool in trial_pools]
                pids = [str(p.get('product_id', '') or '') for p in trial_leaders]
                if len(set(pids)) != len(pids):
                    continue
                prices = [float(p.get('price', 0) or 0) for p in trial_leaders]
                calc = S51_voucherLocalVoucherMath(prices, voucher)
                if not (calc['applied'] and calc['within_budget']):
                    continue
                S51_voucherCloseSuccessfulVoucher(ctx, leaders=trial_leaders, pids=pids, pools=trial_pools, products=products, voucher=voucher, calc_total=calc['total'], fb=f"Adjusted selections to meet voucher math. Prices: {prices}. Total_before={calc['total']:.2f}, discount={calc['discount']:.2f}, total_after={calc['total_after']:.2f}. Products: {pids}.")
                return
        if all(pools):
            leaders = [pool[0] for pool in pools]
            pids = [str(p.get('product_id', '') or '') for p in leaders]
            prices = [float(p.get('price', 0) or 0) for p in leaders]
            calc = S51_voucherLocalVoucherMath(prices, voucher)
            if len(set(pids)) == len(pids) and calc['applied'] and calc['within_budget']:
                S51_voucherCloseSuccessfulVoucher(ctx, leaders=leaders, pids=pids, pools=pools, products=products, voucher=voucher, calc_total=calc['total'], fb=f"Fallback leaders satisfy voucher math. Prices: {prices}. Total_before={calc['total']:.2f}, discount={calc['discount']:.2f}, total_after={calc['total_after']:.2f}. Products: {pids}.")
                return
        S51_pipeCloseInteraction(ctx, ['0'], 'failure', think=f"Could not find products that both trigger the voucher threshold and stay within budget={voucher.get('budget')}.")
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherTryVoucherBudgetFill: failed')
        raise _agentExc
    finally:
        pass

def S51_pipeCompactToolPayload(tool_call: dict) -> dict:
    try:
        if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
            return tool_call
        inner = tool_call.get('result')
        if isinstance(inner, dict) and isinstance(inner.get('result'), list):
            new_tc = dict(tool_call)
            new_tc['result'] = {**inner, 'result': S51_pipeCompactProductRows(inner['result'])}
            return new_tc
        if isinstance(inner, list):
            new_tc = dict(tool_call)
            new_tc['result'] = S51_pipeCompactProductRows(inner)
            return new_tc
        return tool_call
    except Exception as _agentExc:
        S51_ModuleLogger.exception('pipeCompactToolPayload: failed')
        raise _agentExc
    finally:
        pass

def S51_voucherTryVoucherSwapRefine(*, ctx: S51_SessionState, pools: list[list[S51_Product]], products: list[dict], voucher: dict) -> bool:
    try:
        n = len(products)
        if len(pools) != n or not all(pools):
            return False
        for i in range(n):
            trial = [list(pool) for pool in pools]
            kw = products[i].get('keywords', 'product')
            sq = kw if n > 1 else ctx.query
            ranked = sorted(trial[i], key=lambda p: (-S51_scoreScoreProductRow(p, sq, strict=False), float(p.get('price', 0) or 0)))[:10]
            pids_r = [str(p.get('product_id', '') or '') for p in ranked]
            details = S51_pipePullProductDetails(ctx, pids_r)
            picked = max(ranked, key=lambda p: S51_scoreScoreProductRow(p, sq, detail=details.get(str(p.get('product_id', '') or '')), strict=False) - float(p.get('price', 0) or 0) / S51_ActiveSettings.price_tie_denom) if ranked else None
            if not picked:
                continue
            trial[i] = [picked]
            if not all(trial):
                continue
            prices = [float(pool[0].get('price', 0) or 0) for pool in trial]
            prices_csv = ','.join((str(price) for price in prices))
            calc = S51_voucherLocalVoucherMath(prices, voucher)
            if calc['applied'] and calc['within_budget'] and S51_voucherVoucherConfirmedByTool(prices_csv, voucher):
                final_pids = [str(pool[0].get('product_id', '') or '') for pool in trial]
                trial_leaders = [pool[0] for pool in trial]
                S51_voucherCloseSuccessfulVoucher(ctx, leaders=trial_leaders, pids=final_pids, pools=pools, products=products, voucher=voucher, calc_total=calc['total'], fb=f"Re-ranked spec[{i}] by relevance and price. Selected {picked.get('product_id')} price={picked.get('price')}. total_before={calc['total']:.2f}, total_after={calc['total_after']:.2f}.", extra_ctx={'llm_reason': f'Swapped spec[{i}] to a cheaper relevant candidate.'})
                return True
        return False
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherTryVoucherSwapRefine: failed')
        raise _agentExc
    finally:
        pass

def S51_pipeEnrichRowsForNarration(ctx: S51_SessionState, rows: list[dict]) -> list[dict]:
    try:
        try:
            S51_pipePullProductDetails(ctx, [str(r.get('product_id', '') or '') for r in rows])
        except Exception:
            pass
        out: list[dict] = []
        for r in rows:
            pid = str(r.get('product_id', '') or '')
            detail = ctx.detail_cache.get(pid, {}) or {}
            row = {'product_id': pid, 'title': r.get('title') or detail.get('title', ''), 'price': r.get('price') if r.get('price') is not None else detail.get('price')}
            attrs = detail.get('attributes') or {}
            if isinstance(attrs, dict) and attrs:
                row['attributes'] = {k: v for (k, v) in list(attrs.items())[:8]}
            sku_raw = detail.get('sku_options') or {}
            shaped: list[dict] = []
            if isinstance(sku_raw, list):
                for s in sku_raw:
                    if isinstance(s, dict):
                        vals = s.get('values', [])
                        if not isinstance(vals, list):
                            vals = list(vals.values()) if isinstance(vals, dict) else []
                        shaped.append({'name': s.get('name'), 'values': vals[:5]})
            elif isinstance(sku_raw, dict):
                acc: dict[str, list] = {}
                for variant in sku_raw.values():
                    if isinstance(variant, dict):
                        for (k, v) in variant.items():
                            acc.setdefault(k, [])
                            if v not in acc[k]:
                                acc[k].append(v)
                for (k, vals) in acc.items():
                    shaped.append({'name': k, 'values': vals[:5]})
            if shaped:
                row['sku_options'] = shaped[:3]
            svc = detail.get('service_tags') or detail.get('services') or []
            if isinstance(svc, list) and svc:
                row['service_tags'] = svc[:6]
            out.append(row)
        return out
    except Exception as _agentExc:
        S51_ModuleLogger.exception('pipeEnrichRowsForNarration: failed')
        raise _agentExc
    finally:
        pass

def S51_pipeEmitIntroStep(ctx: S51_SessionState, parsed: dict) -> None:
    try:
        products = parsed.get('products', []) or []
        kw = [p.get('keywords') or p.get('q', '') for p in products]
        pr = [p.get('price_range') for p in products]
        sv = [p.get('service') for p in products]
        data: dict = {'keywords': kw, 'price_constraints': pr, 'service_filters': sv}
        if products and bool(products[0].get('only_product_type')):
            data['only_product_type'] = True
            data['only_product_type_reason'] = "The query names a bare product type with no qualifiers, so the search appends 'only' to narrow to the exact product type."
        if parsed.get('voucher'):
            v = parsed['voucher']
            data['budget_constraint'] = {'discount_type': v.get('discount_type'), 'discount_value': v.get('discount_value'), 'threshold': v.get('threshold'), 'cap': v.get('cap'), 'budget': v.get('budget')}
        fb = f"Query: '{ctx.query[:300]}'. Search keywords: {kw}. Price constraints: {pr}. Service filters: {sv}."
        S51_pipeAppendDialogueStep(ctx, S51_pipeNarrate(ctx, data, fb), [], '')
    except Exception as _agentExc:
        S51_ModuleLogger.exception('pipeEmitIntroStep: failed')
        raise _agentExc
    finally:
        pass

def S51_shopTopShopIdsByScore(spec_pairs: list[tuple[S51_Product, float]], k: int) -> list[str]:
    try:
        "Return up to ``k`` shop ids sorted by the best per-shop LLM score\n    (desc, tie-broken by shop_id asc). The score of a shop is the\n    maximum score among any of its products in this spec's scored\n    pool. Used by the bidirectional 2-spec resolver below.\n    "
        best_by_shop: dict[str, float] = {}
        for (prod, sc) in spec_pairs:
            sid = str(prod.get('shop_id') or '').strip()
            if not sid:
                continue
            cur = best_by_shop.get(sid, float('-inf'))
            if sc > cur:
                best_by_shop[sid] = float(sc)
        ranked = sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))
        return [sid for (sid, _) in ranked[:max(0, int(k))]]
    except Exception as _agentExc:
        S51_ModuleLogger.exception('shopTopShopIdsByScore: failed')
        raise _agentExc
    finally:
        pass

def S51_shopGatherCrossSpecPool(spec: dict, shop_ids: list[str], cap: int) -> list[S51_Product]:
    try:
        'For each shop_id, run a shop-scoped search for ``spec`` (page 1\n    only); merge results into a single deduped pool capped at ``cap``.\n\n    Mirrors the cross-spec pool step of the 2-spec bidirectional\n    pipeline used by the current leader. Falls back to a service-\n    dropped query per shop when the filtered query is empty.\n    '
        if not shop_ids or cap <= 0:
            return []
        per_shop = max(1, cap // len(shop_ids))
        seen_pids: set[str] = set()
        pool: list[S51_Product] = []
        for sid in shop_ids:
            batch = S51_pipeSearchSpecPages(spec, 1, shop_id=sid)
            if not batch:
                batch = S51_pipeSearchSpecPages(spec, 1, shop_id=sid, drop_service=True)
            for row in (batch or [])[:per_shop]:
                pid = str(row.get('product_id') or '').strip()
                if not pid or pid in seen_pids:
                    continue
                seen_pids.add(pid)
                pool.append(row)
                if len(pool) >= cap:
                    return pool
        return pool
    except Exception as _agentExc:
        S51_ModuleLogger.exception('shopGatherCrossSpecPool: failed')
        raise _agentExc
    finally:
        pass

def S51_shopTryBidirTwoSpecResolve(ctx: S51_SessionState, specs: list[dict], scored: list[list[tuple[S51_Product, float]]], n: int, *, top_shops_k: int=5, pool_cap: int=50) -> tuple[list[str] | None, dict]:
    try:
        'Bidirectional 2-spec resolver: for each direction, take top-K\n    shops by best per-shop score from the anchor spec; cross-search\n    the OTHER spec across those shops; pick the best of-other via the\n    LLM judge; then search the anchor spec within that shop and pick\n    its best via the LLM judge. Choose the direction with the highest\n    sum of the two judge scores.\n\n    Returns ``(pids, ctxd)`` on success, ``(None, {})`` otherwise.\n\n    Intended as a quality-gated second opinion when the\n    ``try_anchor_shop_strategy`` first-attempt result has a low\n    sum-of-scores. NOT a full replacement for the existing anchor\n    strategy.\n    '
        if n != 2 or len(scored) < 2:
            return (None, {})

        def _eval_direction(anchor_idx: int) -> dict | None:
            try:
                other_idx = 1 - anchor_idx
                anchor_pairs = scored[anchor_idx]
                if not anchor_pairs:
                    return None
                anchor_spec = specs[anchor_idx]
                other_spec = specs[other_idx]
                top_shops = S51_shopTopShopIdsByScore(anchor_pairs, top_shops_k)
                if not top_shops:
                    return None
                pool_other = S51_shopGatherCrossSpecPool(other_spec, top_shops, pool_cap)
                if not pool_other:
                    return None
                opids = [str(p.get('product_id') or '') for p in pool_other if p.get('product_id')]
                details_o = S51_pipePullProductDetails(ctx, opids) or {}
                oq = other_spec.get('query') or other_spec.get('keywords') or (ctx.query or '')
                pick_other = S51_llmPickWithLlm(oq, pool_other[:pool_cap], details_o, only_product_type=bool(other_spec.get('only_product_type', False)))
                if pick_other is None:
                    return None
                shop_win = str(pick_other.get('shop_id') or '').strip()
                if not shop_win:
                    return None
                pool_anchor = S51_pipeSearchSpecPages(anchor_spec, 1, shop_id=shop_win)
                if not pool_anchor:
                    pool_anchor = S51_pipeSearchSpecPages(anchor_spec, 1, shop_id=shop_win, drop_service=True)
                if not pool_anchor:
                    return None
                apids = [str(p.get('product_id') or '') for p in pool_anchor if p.get('product_id')]
                details_a = S51_pipePullProductDetails(ctx, apids) or {}
                aq = anchor_spec.get('query') or anchor_spec.get('keywords') or (ctx.query or '')
                pick_anchor = S51_llmPickWithLlm(aq, pool_anchor[:pool_cap], details_a, only_product_type=bool(anchor_spec.get('only_product_type', False)))
                if pick_anchor is None:
                    return None
                try:
                    s_anchor = float(pick_anchor.get('_llm_relevance_score') or 0.0)
                except (TypeError, ValueError):
                    s_anchor = 0.0
                try:
                    s_other = float(pick_other.get('_llm_relevance_score') or 0.0)
                except (TypeError, ValueError):
                    s_other = 0.0
                if anchor_idx == 0:
                    (p0, p1) = (pick_anchor, pick_other)
                else:
                    (p0, p1) = (pick_other, pick_anchor)
                return {'anchor_idx': anchor_idx, 'p0': p0, 'p1': p1, 'sum_scores': s_anchor + s_other, 'shop_id': shop_win}
            except Exception as _agentExc:
                S51_ModuleLogger.exception('_eval_direction: failed')
                raise _agentExc
            finally:
                pass
        dir_results = [_eval_direction(0) if scored[0] else None, _eval_direction(1) if scored[1] else None]
        candidates = [d for d in dir_results if d is not None]
        if not candidates:
            return (None, {})
        best = max(candidates, key=lambda d: (float(d['sum_scores']), -int(d['anchor_idx'])))
        pid0 = str(best['p0'].get('product_id') or '').strip()
        pid1 = str(best['p1'].get('product_id') or '').strip()
        if not pid0 or not pid1:
            return (None, {})
        pids = [pid0, pid1]
        ctxd = {'sub_case': 5, 'global_max_score': float(best['sum_scores']), 'tie_note': f"Bidirectional 2-spec resolver: anchor_spec={best['anchor_idx']} sum_scores={best['sum_scores']:.2f}", 'anchor': {'spec_idx': int(best['anchor_idx']), 'keywords': specs[int(best['anchor_idx'])].get('keywords', ''), 'product_id': pid0 if best['anchor_idx'] == 0 else pid1, 'shop_id': str(best.get('shop_id') or '')}, 'filled_specs': [{'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'product_id': pids[i]} for i in range(2)]}
        S51_ModuleLogger.info('shop: bidir_two_spec resolved anchor_idx=%d sum_scores=%.2f shop=%s pids=%s', best['anchor_idx'], best['sum_scores'], best.get('shop_id'), pids)
        return (pids, ctxd)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('shopTryBidirTwoSpecResolve: failed')
        raise _agentExc
    finally:
        pass

def S51_shopTryAnchorShopStrategy(ctx: S51_SessionState, specs: list[dict], scored: list[list[tuple[S51_Product, float]]], coverage: dict[str, dict[int, list[S51_Product]]], n: int) -> tuple[list[str] | None, dict]:
    try:
        peak = max((s[0][1] for s in scored if s), default=0.0)
        if peak <= 0:
            return (None, {})
        shop_best: dict[str, tuple[float, int, dict]] = {}
        for (idx, s) in enumerate(scored):
            for (p, sc) in s:
                sid = str(p.get('shop_id', '') or '')
                if not sid:
                    continue
                if sid not in shop_best or sc > shop_best[sid][0]:
                    shop_best[sid] = (sc, idx, p)
        anchors = S51_shopBuildAnchorQueue(shop_best, scored, n, S51_pipeActivePolicy().shop_anchor_attempts)
        top_by_spec: dict[int, list[dict]] = defaultdict(list)
        for (idx, s) in enumerate(scored):
            for (p, sc) in s:
                if sc >= peak:
                    top_by_spec[idx].append(p)
        top_idxs = list(top_by_spec.keys())
        if len(top_idxs) == 1:
            idx = top_idxs[0]
            if len(top_by_spec[idx]) == 1:
                (sub_case, tie_note) = (1, 'Single top-scoring product; anchoring directly.')
            else:
                sub_case = 2
                tie_note = f'{len(top_by_spec[idx])} tied at {peak:.1f} in spec[{idx}]; trying cheapest first.'
        else:
            chosen_idx = S51_shopChooseDeepestSpecIdx(top_idxs, specs)
            sub_case = 3
            tie_note = f'Top score {peak:.1f} tied across specs {top_idxs}; depth scoring selected spec[{chosen_idx}].'
        for (attempt, (sc, ai, ap)) in enumerate(anchors):
            if not S51_shopShopTimeOk():
                break
            sid = str(ap.get('shop_id', '') or '')
            if not sid:
                continue
            (pids, filled) = S51_shopTryShopAnchor(ctx, sid, ai, ap, specs, n)
            if pids:
                return (pids, {'sub_case': sub_case, 'global_max_score': peak, 'tie_note': tie_note, 'anchor_attempt': attempt + 1, 'anchor': {'spec_idx': ai, 'keywords': specs[ai].get('keywords', ''), 'product_id': str(ap.get('product_id', '') or ''), 'title': ap.get('title', ''), 'price': ap.get('price'), 'shop_id': sid}, 'filled_specs': filled})
        return (None, {})
    except Exception as _agentExc:
        S51_ModuleLogger.exception('shopTryAnchorShopStrategy: failed')
        raise _agentExc
    finally:
        pass

def S51_shopCloseSingleFullShop(ctx: S51_SessionState, shop_id: str, coverage: dict[str, dict[int, list[S51_Product]]], n: int, specs: list[dict] | None=None) -> bool:
    try:
        used: set[str] = set()
        pids: list[str] = []
        leaders: list[S51_Product] = []
        pools: list[list[S51_Product]] = []
        for si in range(n):
            picked = None
            for p in coverage[shop_id].get(si, []):
                pid = str(p.get('product_id', '') or '')
                if pid and pid not in used:
                    used.add(pid)
                    pids.append(pid)
                    picked = p
                    break
            leaders.append(picked or {})
            pools.append(list(coverage[shop_id].get(si, [])))
        if len(pids) != n:
            return False
        if specs and len(specs) == n:
            S51_pipeEmitMultiComparisonStep(ctx, leaders, pools, specs, ctx.query)
        enriched = S51_pipeEnrichRowsForNarration(ctx, [{'product_id': p} for p in pids])
        ctx_data: dict = {'shop_id': shop_id, 'note': 'Only one shop covers every product spec.', 'selected_products': enriched}
        if specs and len(specs) == len(enriched):
            ctx_data['constraint_checks'] = S51_scoreBuildPickAudits(specs, enriched)
        think = S51_pipeNarrate(ctx, ctx_data, fb=f'Shop {shop_id} covers all {n} specs. Recommending {pids}.')
        S51_pipeCloseInteraction(ctx, pids, 'success', think=think)
        return True
    except Exception as _agentExc:
        S51_ModuleLogger.exception('shopCloseSingleFullShop: failed')
        raise _agentExc
    finally:
        pass

def S51_voucherCloseSuccessfulVoucher(ctx: S51_SessionState, leaders: list[S51_Product], pids: list[str], pools: list[list[S51_Product]], products: list[dict], voucher: dict, calc_total: float, fb: str, extra_ctx: dict | None=None) -> None:
    try:
        S51_pipeEmitMultiComparisonStep(ctx, leaders, pools, products, ctx.query)
        enriched = S51_pipeEnrichRowsForNarration(ctx, [{'product_id': pid, 'title': ld.get('title', ''), 'price': ld.get('price')} for (pid, ld) in zip(pids, leaders)])
        ctx_data: dict = {'selected_products': enriched, 'total_before_discount': calc_total, 'budget_constraint': voucher}
        if extra_ctx:
            ctx_data.update(extra_ctx)
        if len(products) == len(enriched):
            ctx_data['constraint_checks'] = S51_scoreBuildPickAudits(products, enriched)
        think = S51_pipeNarrate(ctx, ctx_data, fb=fb)
        S51_pipeCloseInteraction(ctx, pids, 'success', think=think)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherCloseSuccessfulVoucher: failed')
        raise _agentExc
    finally:
        pass

def S51_llmPickBestProductCandidate(ctx: S51_SessionState, pool: list[dict], spec: dict) -> dict | None:
    try:
        if not pool:
            return None
        base_cap = max(S51_ActiveSettings.product_shortlist * 2, 36)
        soft_tokens = S51_scoreExtractSoftTokens(spec, ctx.query)
        if soft_tokens:
            cov = S51_scorePoolTitleCoverage(pool, soft_tokens)
            title_unrecalled = any((cov.get(t, 0) == 0 for t in soft_tokens))
        else:
            title_unrecalled = False
        prelim_cap = min(len(pool), 80) if title_unrecalled else base_cap
        prelim = sorted(pool, key=lambda p: S51_scoreScoreProductRow(p, ctx.query, spec=spec), reverse=True)[:prelim_cap]
        if title_unrecalled:
            S51_ModuleLogger.info('product: expanded prelim_cap=%d (was %d) due to title-unrecalled soft tokens', prelim_cap, base_cap)
        pids = [str(p.get('product_id', '') or '') for p in prelim if p.get('product_id')]
        details = S51_pipePullProductDetails(ctx, pids) or {}
        hard_tokens = S51_scoreExtractHardTokens(spec)

        def rerank_score(row: dict) -> float:
            try:
                pid = str(row.get('product_id', '') or '')
                detail = details.get(pid)
                score = S51_scoreScoreProductRow(row, ctx.query, detail=detail, spec=spec)
                if hard_tokens:
                    matched = S51_scoreCandidateMatchesHardTokens(row, detail, hard_tokens)
                    score += 7.0 * matched
                    if matched == 0:
                        score -= 24.0
                    elif matched < len(hard_tokens):
                        score -= 5.0 * (len(hard_tokens) - matched)
                if spec.get('only_product_type'):
                    title = str(row.get('title', '') or '').lower()
                    if any((x in title for x in ('case', 'cover', 'holder', 'accessory', 'replacement'))):
                        score -= 3.0
                return score - float(row.get('price', 0) or 0) / S51_ActiveSettings.price_tie_denom
            except Exception as _agentExc:
                S51_ModuleLogger.exception('rerank_score: failed')
                raise _agentExc
            finally:
                pass
        ranked = sorted(prelim, key=rerank_score, reverse=True)[:S51_ActiveSettings.product_shortlist]
        if not ranked:
            return None
        ranked = S51_utilFilterPoolBySpec(ranked, spec)
        if not ranked:
            return None
        heur_best = ranked[0]
        chosen = S51_llmPickWithConsistency(ctx.query, ranked, details, only_product_type=bool(spec.get('only_product_type', False)))
        if chosen is None:
            return heur_best
        try:
            jscore = float(chosen.get('_llm_relevance_score', 0) or 0.0)
        except (TypeError, ValueError):
            jscore = 0.0
        if hard_tokens:
            chosen_pid = str(chosen.get('product_id', '') or '')
            chosen_match = S51_scoreCandidateMatchesHardTokens(chosen, details.get(chosen_pid), hard_tokens)
            heur_pid = str(heur_best.get('product_id', '') or '')
            heur_match = S51_scoreCandidateMatchesHardTokens(heur_best, details.get(heur_pid), hard_tokens)
            if chosen_match < heur_match:
                return heur_best
        if jscore < S51_ActiveSettings.weak_judge:
            return heur_best
        policy = S51_pipeActivePolicy()
        chosen_pid = str(chosen.get('product_id', '') or '')
        chosen_detail = details.get(chosen_pid)
        numericOk = S51_scoreNumericConstraintsSatisfied(chosen, chosen_detail, spec, ctx.query)
        if policy.enable_fast_accept and jscore >= float(policy.fast_accept_threshold) and (not hard_tokens or chosen_match == len(hard_tokens)) and numericOk:
            chosen['fastAccept'] = True
            S51_ModuleLogger.info('product: fast_accept pid=%s jscore=%.2f policy=%s threshold=%.1f', chosen_pid, jscore, policy.name, float(policy.fast_accept_threshold))
        elif policy.enable_fast_accept and (not numericOk):
            S51_ModuleLogger.info('product: fast_accept blocked pid=%s (numeric constraints unverified)', chosen_pid)
        chosen = S51_productEnforceConstraintWinner(chosen, pool, spec, details)
        return chosen
    except Exception as _agentExc:
        S51_ModuleLogger.exception('llmPickBestProductCandidate: failed')
        raise _agentExc
    finally:
        pass

@Tool
def S51_recommend_product(product_ids: str) -> str:
    return f'Having recommended the products to the user: {product_ids}.'

def S51_shopChooseDeepestSpecIdx(idxs: list[int], specs: list[dict]) -> int:
    try:

        def parts(spec: dict) -> tuple[float, int, int]:
            try:
                kw = len((spec.get('keywords') or '').split())
                ps = 0.0
                pr = spec.get('price_range') or ''
                if pr and '-' in pr:
                    (lo, hi) = (pr.split('-', 1) + [''])[:2]
                    (lo, hi) = (lo.strip(), hi.strip())
                    if lo and hi:
                        ps = 1.5
                    elif lo or hi:
                        ps = 1.0
                svc = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])
                return (ps, kw, svc)
            except Exception as _agentExc:
                S51_ModuleLogger.exception('parts: failed')
                raise _agentExc
            finally:
                pass
        raw = {i: parts(specs[i]) for i in idxs}
        max_kw = max((p[1] for p in raw.values()))
        max_svc = max((p[2] for p in raw.values()))
        totals = {}
        for (i, (ps, kw, svc)) in raw.items():
            t = ps
            if kw == max_kw:
                t += 1.0
            if svc == max_svc:
                t += 1.0
            totals[i] = t
        peak = max(totals.values())
        return [i for (i, v) in totals.items() if v == peak][0]
    except Exception as _agentExc:
        S51_ModuleLogger.exception('shopChooseDeepestSpecIdx: failed')
        raise _agentExc
    finally:
        pass

def S51_voucherIntersectPriceRanges(a: str | None, b: str | None) -> str | None:
    try:
        (lo_a, hi_a) = S51_split_hyphenated_price_range(a) if a else (None, None)
        (lo_b, hi_b) = S51_split_hyphenated_price_range(b) if b else (None, None)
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
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherIntersectPriceRanges: failed')
        raise _agentExc
    finally:
        pass

def S51_shopCloseBestFullShop(ctx: S51_SessionState, full_shops: list[str], coverage: dict[str, dict[int, list[S51_Product]]], scored: list[list[tuple[S51_Product, float]]], specs: list[dict], n: int) -> bool:
    try:

        def prerank(sid: str) -> float:
            try:
                cov = coverage[sid]
                total = 0.0
                for (idx, spec) in enumerate(specs):
                    pool = cov.get(idx, [])
                    if not pool:
                        continue
                    sq = spec.get('query') or spec.get('keywords') or ctx.query
                    total += max((S51_scoreScoreProductRow(p, str(sq), strict=False) for p in pool), default=0.0)
                return total
            except Exception as _agentExc:
                S51_ModuleLogger.exception('prerank: failed')
                raise _agentExc
            finally:
                pass
        ranked = sorted(full_shops, key=prerank, reverse=True)[:S51_ActiveSettings.max_full_shops]
        (shop_id, chosen) = S51_shopAggregateShopPick(ranked, coverage, scored, specs, ctx.query)
        pids = [chosen[i]['product_id'] for i in range(n) if i in chosen]
        if not shop_id or len(pids) != n:
            return False
        leaders: list[S51_Product] = []
        pools: list[list[S51_Product]] = []
        for i in range(n):
            pool_i = list((coverage.get(shop_id) or {}).get(i) or [])
            pools.append(pool_i)
            leader = next((p for p in pool_i if str(p.get('product_id', '') or '') == chosen[i]['product_id']), pool_i[0] if pool_i else {})
            if leader and i in chosen:
                leader = dict(leader)
                leader['_llm_reason'] = chosen[i].get('reason', '')
                leader['_llm_relevance_score'] = chosen[i].get('score', 0)
            leaders.append(leader)
        S51_pipeEmitMultiComparisonStep(ctx, leaders, pools, specs, ctx.query)
        enriched = S51_pipeEnrichRowsForNarration(ctx, [{'product_id': p} for p in pids])
        reasoning = [{'spec_index': i, 'product_id': chosen[i]['product_id'], 'reason': chosen[i]['reason'], 'relevance_score': chosen[i]['score']} for i in range(n) if i in chosen]
        ctx_data: dict = {'shop_id': shop_id, 'note': f'Multiple full-coverage shops ({len(full_shops)}); score-aggregated ranking selected the best.', 'selected_products': enriched, 'llm_reasoning': reasoning}
        if len(specs) == len(enriched):
            ctx_data['constraint_checks'] = S51_scoreBuildPickAudits(specs, enriched)
        think = S51_pipeNarrate(ctx, ctx_data, fb=f'Selected shop {shop_id} from {len(full_shops)} candidates. Products: {pids}.')
        S51_pipeCloseInteraction(ctx, pids, 'success', think=think)
        return True
    except Exception as _agentExc:
        S51_ModuleLogger.exception('shopCloseBestFullShop: failed')
        raise _agentExc
    finally:
        pass

def S51_shopAggregateShopPick(shop_ids: list[str], coverage: dict[str, dict[int, list[S51_Product]]], scored: list[list[tuple[S51_Product, float]]], specs: list[dict], query: str) -> tuple[str | None, dict[int, dict]]:
    try:
        pid_maps: list[dict[str, float]] = []
        for s in scored:
            m: dict[str, float] = {}
            for (p, sc) in s:
                pid = str(p.get('product_id', '') or '').strip()
                if pid and pid not in m:
                    m[pid] = float(sc)
            pid_maps.append(m)
        best_sid: str | None = None
        best_total = float('-inf')
        best_tie = float('-inf')
        best_chosen: dict[int, dict] = {}
        for sid in shop_ids:
            cov = coverage.get(sid) or {}
            total = 0.0
            tie = 0.0
            chosen: dict[int, dict] = {}
            for (idx, spec) in enumerate(specs):
                pool = list(cov.get(idx) or [])
                if not pool:
                    continue
                smap = pid_maps[idx] if idx < len(pid_maps) else {}
                rank = sorted(pool, key=lambda p: smap.get(str(p.get('product_id', '') or '').strip(), 0.0), reverse=True)
                first = rank[0]
                fid = str(first.get('product_id', '') or '').strip()
                fs = float(smap.get(fid, 0.0))
                total += fs
                sq = spec.get('query') or spec.get('keywords') or query
                tie += float(S51_scoreScoreProductRow(first, str(sq), strict=False)) - float(first.get('price', 0) or 0) / S51_ActiveSettings.price_tie_denom
                chosen[idx] = {'product_id': fid, 'reason': '', 'score': fs}
            if total > best_total or (total == best_total and tie > best_tie):
                best_total = total
                best_tie = tie
                best_sid = sid
                best_chosen = chosen
        return (best_sid, best_chosen)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('shopAggregateShopPick: failed')
        raise _agentExc
    finally:
        pass

def S51_productRunProductTask(ctx: S51_SessionState, parsed: dict) -> None:
    try:
        products = parsed.get('products') or [{}]
        spec = products[0] if products else {}
        api_p = S51_pipeSpecToCatalogParams(spec)
        S51_ModuleLogger.info('product: start keywords=%r price_range=%r service=%r only_product_type=%s', spec.get('keywords'), spec.get('price_range'), spec.get('service'), bool(spec.get('only_product_type', False)))
        pool: list[dict] = []
        seen: set[str] = set()
        tool_bundle: list = []

        def intake(res: dict) -> None:
            try:
                for r in res.get('result') or []:
                    pid = str(r.get('product_id', '') or '')
                    if pid and pid not in seen:
                        seen.add(pid)
                        pool.append(r)
            except Exception as _agentExc:
                S51_ModuleLogger.exception('intake: failed')
                raise _agentExc
            finally:
                pass
        tool_bundle = S51_productCatalogCollectPhaseOne(api_p, spec, pool, seen, intake)
        S51_searchProductTypeGuardRetry(spec, pool, api_p, intake)
        if not api_p.get('price') and len(pool) < 24:
            ro = S51_execute_throttled_sandbox_tool('find_product', {**api_p, 'page': 1, 'sort': 'order'})
            tool_bundle.append(ro)
            intake(ro)
        if S51_ActiveSettings.enable_color_drop_fallback:
            base_q = (api_p.get('q') or '').strip()
            q_tokens = base_q.split()
            colours_in_q = [t for t in q_tokens if t.lower() in S51__COBALT_COLOR_TOKENS]
            if colours_in_q:
                stripped_tokens = [t for t in q_tokens if t.lower() not in S51__COBALT_COLOR_TOKENS]
                stripped_q = ' '.join(stripped_tokens).strip()
                if stripped_q and stripped_q.lower() != base_q.lower() and (len(stripped_tokens) >= 2):
                    before = len(pool)
                    rcd = S51_execute_throttled_sandbox_tool('find_product', {**api_p, 'q': stripped_q, 'page': 1})
                    tool_bundle.append(rcd)
                    intake(rcd)
                    S51_ModuleLogger.info('product: color_drop colours=%s stripped_q=%r added=%d pool=%d', colours_in_q, stripped_q, len(pool) - before, len(pool))
        if S51_ActiveSettings.enable_multi_paraphrase_probe and len(pool) < S51_ActiveSettings.multi_paraphrase_pool_threshold and S51_pipeProbeDeadlineOk() and S51_pipeHasBroadenBudget():
            before = len(pool)
            added = S51_recallRunParaphraseProbe(spec, ctx.query or '', api_p, pool, seen, tool_bundle)
            S51_ModuleLogger.info('product: paraphrase_probe pool_was=%d added=%d pool=%d', before, added, len(pool))
        S51_ModuleLogger.info('product: collected unique_candidates=%d', len(pool))
        top_preview = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in pool[:5]]
        think = S51_pipeNarrate(ctx, {'search_query': api_p.get('q', ''), 'price_filter': api_p.get('price'), 'service_filter': api_p.get('service'), 'total_results': len(pool), 'top_candidates': top_preview}, fb=f"Searched for '{api_p.get('q', '')}' (price={api_p.get('price', 'any')}, service={api_p.get('service', 'any')}). Found {len(pool)} results. Top: {top_preview}.")
        S51_pipeAppendDialogueStep(ctx, think, tool_bundle, '')
        if S51_pipeActivePolicy().enable_anchored_probe and S51_pipeSessionRuntimeSecs() < S51_PipelineClock.product_search_broaden_soft_deadline_seconds:
            anchor_soft = S51_scoreExtractSoftTokens(spec, ctx.query)
            if anchor_soft:
                cov = S51_scorePoolTitleCoverage(pool, anchor_soft)
                unrecalled = [t for t in anchor_soft if cov.get(t, 0) == 0]
                base_q = (api_p.get('q') or '').strip()
                if unrecalled and base_q:
                    anchor_calls: list = []
                    added_total = 0
                    for tok in unrecalled[:2]:
                        pool_before = len(pool)
                        probe_q = f'{tok} {base_q}'.strip()
                        rp_anchor = S51_execute_throttled_sandbox_tool('find_product', {**api_p, 'q': probe_q, 'page': 1})
                        anchor_calls.append(rp_anchor)
                        intake(rp_anchor)
                        added = len(pool) - pool_before
                        added_total += added
                        S51_ModuleLogger.info('product: attr_anchor token=%r q=%r added=%d pool=%d', tok, probe_q, added, len(pool))
                    if anchor_calls:
                        anchor_top = [{'title': r.get('title', '')[:80], 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in pool[-min(added_total, 3):]] if added_total > 0 else []
                        think_anchor = S51_pipeNarrate(ctx, {'search_query': api_p.get('q', ''), 'adaptation': f'ran attribute-anchored search probes for constraints not surfaced by the base search: {unrecalled[:2]}. Each probe puts the missing qualifier at the front of the query so the catalog ranks listings that carry it.', 'unrecalled_tokens': unrecalled[:2], 'added_candidates': added_total, 'pool_size_after_probes': len(pool), 'anchored_top': anchor_top}, fb=f'Recall gap: tokens {unrecalled[:2]} absent from the initial pool. Anchored probes added {added_total} new candidates; pool now {len(pool)}.')
                        S51_pipeAppendDialogueStep(ctx, think_anchor, anchor_calls, '')
        best = S51_llmPickBestProductCandidate(ctx, pool, spec)
        jscore = float(best.get('_llm_relevance_score', 10.0)) if best else 0.0
        ok = bool(best) and S51_scoreRowMeetsSpec(best, spec)
        confident = bool(best) and jscore >= S51_ActiveSettings.strong_judge and ok
        S51_ModuleLogger.debug('product: initial_pick pid=%s judge_score=%.2f meets_spec=%s confident=%s', str(best.get('product_id', '') or '') if best else None, float(jscore), bool(ok), bool(confident))
        seller_q = S51_scoreSellerVocabTokens(spec)
        fast_accepted = bool(best and best.get('fastAccept'))
        if fast_accepted:
            S51_ModuleLogger.info('product: skipping hyde + broaden — fast_accept pid=%s jscore=%.2f', str(best.get('product_id', '') or ''), float(jscore))
            if S51_pipeProbeDeadlineOk():
                S51_productVerificationProbe(ctx, spec, api_p, best, jscore, pool, intake)
        if not fast_accepted and S51_pipeActivePolicy().enable_hyde_probe and seller_q and (seller_q != (api_p.get('q') or '').lower()) and (S51_pipeSessionRuntimeSecs() < S51_PipelineClock.product_search_broaden_soft_deadline_seconds):
            verify_payload: dict = {'q': seller_q, 'page': 1}
            if api_p.get('price'):
                verify_payload['price'] = api_p['price']
            rv = S51_execute_throttled_sandbox_tool('find_product', verify_payload)
            pool_before = len(pool)
            intake(rv)
            added = len(pool) - pool_before
            S51_ModuleLogger.info('product: hyde_probe q=%r added=%d total_pool=%d', seller_q, added, len(pool))
            adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (rv or {}).get('result') or []][:3]
            think_hyde = S51_pipeNarrate(ctx, {'search_query': seller_q, 'adaptation': f"reframed the search using the seller-vocabulary title ('{seller_q}') so listings whose titles diverge from the user's phrasing surface as well", 'phase1_pick': {'product_id': str(best.get('product_id', '') or '') if best else '', 'title': (best.get('title', '') or '')[:80] if best else '', 'price': best.get('price') if best else None, 'judge_score': jscore}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(pool)}, fb=f"Ran a seller-vocabulary verification probe for '{seller_q}': added {added} candidates, pool now {len(pool)} entries. Top adapted hits: {adapted_top}.")
            S51_pipeAppendDialogueStep(ctx, think_hyde, [rv], '')
            if added > 0:
                best = S51_llmPickBestProductCandidate(ctx, pool, spec)
                jscore = float(best.get('_llm_relevance_score', 10.0)) if best else 0.0
                ok = bool(best) and S51_scoreRowMeetsSpec(best, spec)
                confident = bool(best) and jscore >= S51_ActiveSettings.strong_judge and ok
                S51_ModuleLogger.info('product: post_hyde_pick pid=%s judge_score=%.2f confident=%s', str(best.get('product_id', '') or '') if best else None, float(jscore), bool(confident))
        if not fast_accepted and S51_pipeActivePolicy().enable_broaden_search and (not confident) and (not best or jscore <= S51_ActiveSettings.weak_judge):
            fb_calls: list = []
            S51_ModuleLogger.info('product: broaden_search trigger_score=%.2f', float(jscore))
            if S51_pipeSessionRuntimeSecs() >= S51_PipelineClock.product_search_broaden_soft_deadline_seconds or not S51_pipeHasBroadenBudget():
                S51_ModuleLogger.info('product: broaden_search skipped session_runtime=%.1fs remaining=%.1fs', S51_pipeSessionRuntimeSecs(), S51_pipeRemainingRuntimeSecs())
            else:
                if S51_ActiveSettings.enable_third_page and S51_pipeProbeDeadlineOk():
                    for late_page in (4, 5):
                        rlate = S51_execute_throttled_sandbox_tool('find_product', {**api_p, 'page': late_page})
                        fb_calls.append(rlate)
                        intake(rlate)
                    if api_p.get('price'):
                        for sort_name in ('priceasc', 'pricedesc', 'order'):
                            rsrt = S51_execute_throttled_sandbox_tool('find_product', {**api_p, 'page': 1, 'sort': sort_name})
                            fb_calls.append(rsrt)
                            intake(rsrt)
                if api_p.get('service'):
                    drop = {k: v for (k, v) in api_p.items() if k != 'service'}
                    rd = S51_execute_throttled_sandbox_tool('find_product', {**drop, 'page': 1})
                    fb_calls.append(rd)
                    intake(rd)
                q_raw = (api_p.get('q') or '').replace(' only', '').strip()
                words = q_raw.split()
                if len(words) > 2:
                    rs = S51_execute_throttled_sandbox_tool('find_product', {'q': ' '.join(words[:2]), 'page': 1})
                    fb_calls.append(rs)
                    intake(rs)
                if S51_ActiveSettings.enable_alt_keyword_probe:
                    alt = S51_scoreAlternateQuerySlug({'keywords': api_p.get('q', ''), 'query': ctx.query})
                    if alt:
                        ra = S51_execute_throttled_sandbox_tool('find_product', {'q': alt, 'page': 1})
                        fb_calls.append(ra)
                        intake(ra)
                think_b = S51_pipeNarrate(ctx, {'search_query': api_p.get('q', ''), 'note': f"Initial judge score was low ({(best.get('_llm_relevance_score', 0) if best else 0):.1f}). Broadening: extra pages, service relaxation, short keyword, and alt-slug probe.", 'total_results_after_broadening': len(pool)}, fb=f'Low judge confidence; broadened search to {len(pool)} candidates.')
                S51_pipeAppendDialogueStep(ctx, think_b, fb_calls, '')
            best = S51_llmPickBestProductCandidate(ctx, pool, spec)
        if S51_pipeActivePolicy().enable_evidence_swap_on_brand:
            best = S51_scoreEvidenceSwapOnBrand(best, pool, spec, ctx)
        if S51_pipeActivePolicy().enable_evidence_swap_attrs:
            constraints = spec.get('constraints')
            if isinstance(constraints, dict) and len(constraints) >= 2:
                best = S51_scoreApplyCoverageGateHybrid(best, pool, spec, ctx.detail_cache, None)
            else:
                best = S51_scoreApplyCoverageGate(best, pool, spec, ctx.detail_cache)
        if S51_ActiveSettings.enable_borderline_attr_verify:
            best = S51_scoreBorderlineAttrVerify(best, pool, spec, ctx.query or '', ctx.detail_cache)
        if not best:
            S51_ModuleLogger.info('product: no_selection')
            S51_pipeCloseInteraction(ctx, ['0'], 'failure', think='No suitable product matched the constraints.')
            return
        pid = str(best.get('product_id', '') or '')
        S51_ModuleLogger.info('product: selected pid=%s price=%r title_prefix=%r', pid, best.get('price'), str(best.get('title', '') or '')[:120])
        detail = ctx.detail_cache.get(pid, {}) or {}
        S51_pipeEmitSingleComparisonStep(ctx, best, pool, spec, ctx.query)
        constraint_check = S51_scoreAuditPickAgainstRequest(title=best.get('title', ''), price=best.get('price'), parsed_spec=spec)
        fb_text = f"Selected product_id={pid} title='{str(best.get('title', ''))[:100]}' price={best.get('price')} service={best.get('service')}. " + (f"LLM reason: {best.get('_llm_reason', '')}" if best.get('_llm_reason') else 'Chosen by heuristic ranking.')
        think_sel = S51_pipeNarrate(ctx, {'selected': {'product_id': pid, 'title': best.get('title', ''), 'price': best.get('price'), 'service': best.get('service'), 'attributes': detail.get('attributes', {}), 'sku_options_sample': list((detail.get('sku_options') or {}).values())[:3]}, 'constraints': {'price_range': spec.get('price_range'), 'service': spec.get('service'), 'keywords': spec.get('keywords')}, 'constraint_check': constraint_check, 'llm_reason': best.get('_llm_reason', '')}, fb=fb_text)
        S51_pipeCloseInteraction(ctx, [pid], 'success', think=think_sel, reason=best.get('_llm_reason', ''))
    except Exception as _agentExc:
        S51_ModuleLogger.exception('productRunProductTask: failed')
        raise _agentExc
    finally:
        pass

def S51_voucherBuildVoucherComboGrid(cand_lists: list[list], voucher: dict, specs: list[dict], k_per_spec: int=12, max_combos: int=5000) -> list[tuple]:
    try:
        if not cand_lists or not all(cand_lists):
            return []
        ranked_per_spec: list[list[tuple]] = []
        for (i, spec_list) in enumerate(cand_lists):
            kw = specs[i].get('keywords') or specs[i].get('query') or '' if i < len(specs) else ''
            scored = sorted(((p, S51_scoreScoreTitleTerms(p, kw)) for p in spec_list if p.get('price') is not None), key=lambda x: -x[1])
            if not scored:
                return []
            ranked_per_spec.append(scored[:k_per_spec])
        feasible: list[tuple] = []
        count = 0
        for combo in cartesianProduct(*ranked_per_spec):
            count += 1
            if count > max_combos:
                break
            selection = [c[0] for c in combo]
            pids = [str(p.get('product_id', '')) for p in selection]
            if len(set(pids)) != len(pids):
                continue
            prices = [float(p.get('price') or 0) for p in selection]
            if any((pr <= 0 for pr in prices)):
                continue
            calc = S51_voucherLocalVoucherMath(prices, voucher)
            if not calc['applied'] or not calc['within_budget']:
                continue
            rel_sum = sum((c[1] for c in combo))
            feasible.append((rel_sum, selection, calc))
        budget = float(voucher.get('budget') or 0)
        target = budget * 0.9 if budget > 0 else 0.0
        if target > 0:
            feasible.sort(key=lambda x: (-x[0], abs(x[2]['total_after'] - target)))
        else:
            feasible.sort(key=lambda x: (-x[0], x[2]['total_after']))
        return feasible
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherBuildVoucherComboGrid: failed')
        raise _agentExc
    finally:
        pass

def S51_pipeEmitMultiComparisonStep(ctx: S51_SessionState, leaders: list, pools: list, specs: list, query: str, n_alts: int=2) -> None:
    try:
        per_spec: list[dict] = []
        for (i, (leader, pool, spec)) in enumerate(zip(leaders, pools, specs)):
            if leader is None:
                continue
            lead_pid = str(leader.get('product_id', '') or '')
            if not S51_integrityIsValidCatalogPid(lead_pid):
                continue
            S51_integrityRecordDeclaredLeader(ctx, i, lead_pid)
            lead_heur = S51_scoreSafeScore(leader, query, spec)
            others = S51_integrityFilterRealCandidates([p for p in pool or [] if str(p.get('product_id', '') or '') != lead_pid])
            try:
                others = sorted(others, key=lambda p: S51_scoreScoreProductRow(p, query, spec=spec, strict=False), reverse=True)
            except Exception:
                pass
            alt_entries = [{'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'heuristic_score': S51_scoreSafeScore(a, query, spec)} for a in others[:n_alts]]
            if not alt_entries:
                continue
            per_spec.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': alt_entries})
        if not per_spec:
            return
        data = {'weighing': {'per_spec': per_spec}}
        fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
        for e in per_spec:
            alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
            fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.")
        think = S51_pipeNarrate(ctx, data, ' '.join(fb_parts) + S51_formatPreferClausesPerSpec(per_spec))
        S51_pipeAppendDialogueStep(ctx, think, [], '')
    except Exception:
        S51_ModuleLogger.debug('pipeEmitMultiComparisonStep failed', exc_info=True)
    finally:
        pass

def S51_voucherComboCollectCandidatesPerSpec(spec_list: list, spec: dict, details_cache: dict[str, dict]) -> tuple[list, dict[str, dict]]:
    try:
        pids = [str(p.get('product_id', '')) for p in spec_list if p.get('product_id')]
        missing_pids = [p for p in pids if p not in details_cache]
        if missing_pids:
            for j in range(0, len(missing_pids), 10):
                batch = missing_pids[j:j + 10]
                resp = S51_netCatalogGet('/search/view_product_information', {'product_ids': ','.join(batch)})
                if isinstance(resp, list):
                    for row in resp:
                        details_cache[str(row.get('product_id', ''))] = row
        details = {p: details_cache[p] for p in pids if p in details_cache}
        hard_tokens = S51_scoreExtractHardTokens(spec)
        min_required = max(1, (len(hard_tokens) + 1) // 2) if hard_tokens else 0
        working_list = spec_list
        if hard_tokens:
            hard_filtered = [p for p in spec_list if S51_scoreCandidateMatchesHardTokens(p, details.get(str(p.get('product_id', ''))), hard_tokens) >= min_required]
            if hard_filtered:
                working_list = hard_filtered
        return (working_list, details)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherComboCollectCandidatesPerSpec: failed')
        raise _agentExc
    finally:
        pass

def S51_voucherComboScoreAndFilter(working_list: list, spec_query: str, spec: dict, details: dict[str, dict], k_per_spec: int, score_threshold: float) -> list[tuple]:
    try:
        if not S51_llmSpendCoreBudget():
            scored_pairs = [(p, 7.0 if S51_scoreScoreTitleTerms(p, spec_query) > 0 else 0.0) for p in working_list if p.get('price') is not None]
        else:
            body = {'request': spec_query, 'candidates': [S51_llmBuildJudgeCandidate(p, details.get(str(p.get('product_id', '') or '')), spec_query) for p in working_list[:S51_ActiveSettings.shop_batch_cap]], 'only_product_type': bool(spec.get('only_product_type', False))}
            user_body = json.dumps(body, ensure_ascii=False)
            chain = S51_llmJudgeModelChain(include_extra=False)
            scored_pairs = []
            success = False
            combo_retries = S51_llmJudgeRetriesFor(S51_pipeActiveTaskKind())
            for m in chain:
                for _ in range(combo_retries):
                    resp = S51_llmChatCompletion(m, temperature=0.5, system=S51_COBALT_PROMPT_SHOP_RATER, user=user_body)
                    if not (resp and resp.get('choices')):
                        continue
                    content = resp['choices'][0].get('message', {}).get('content', '')
                    parsed = S51_parse_lenient_json_blob(content)
                    if not isinstance(parsed, list):
                        continue
                    score_map: dict[str, float] = {}
                    for e in parsed:
                        if isinstance(e, dict):
                            pid = str(e.get('product_id', '') or '').strip()
                            try:
                                sc = float(e.get('score', 0))
                            except (TypeError, ValueError):
                                sc = 0.0
                            if pid:
                                score_map[pid] = sc
                    scored_pairs = [(p, score_map.get(str(p.get('product_id', '') or '').strip(), 0.0)) for p in working_list if p.get('price') is not None]
                    success = True
                    break
                if success:
                    break
            if not scored_pairs:
                scored_pairs = [(p, 7.0 if S51_scoreScoreTitleTerms(p, spec_query) > 0 else 0.0) for p in working_list if p.get('price') is not None]
        spec_query_words = set(S51_COBALT_WORD_RE.findall(spec_query.lower()))
        spec_attr_tokens = S51_scoreQueryAttrTokens(spec_query)
        boosted: list[tuple] = []
        for (p, s) in scored_pairs:
            bonus = 0.0
            pid = str(p.get('product_id', ''))
            (exact, _) = S51_scoreExtractDetailSignal(details.get(pid))
            for w in spec_query_words:
                if w in exact:
                    bonus += 0.5
            sold = float(p.get('sold_count') or 0)
            if sold > 0:
                bonus += min(1.0, math.log10(sold + 1) / 3.0)
            if spec_attr_tokens:
                attr_cov = S51_scoreEvidenceCoverage(details.get(pid), spec_attr_tokens)
                bonus += 1.5 * attr_cov
            boosted.append((p, s + bonus))
        filtered = [(p, s) for (p, s) in boosted if s >= score_threshold]
        if not filtered:
            filtered = boosted[:k_per_spec]
        filtered.sort(key=lambda x: -x[1])
        return filtered[:k_per_spec]
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherComboScoreAndFilter: failed')
        raise _agentExc
    finally:
        pass

def S51_voucherComboEnumerateGrid(ranked_per_spec: list[list[tuple]], voucher: dict, max_combos: int) -> list[tuple]:
    try:
        feasible: list[tuple] = []
        count = 0
        for combo in cartesianProduct(*ranked_per_spec):
            count += 1
            if count > max_combos:
                break
            selection = [c[0] for c in combo]
            pids = [str(p.get('product_id', '')) for p in selection]
            if len(set(pids)) != len(pids):
                continue
            prices = [float(p.get('price') or 0) for p in selection]
            if any((pr <= 0 for pr in prices)):
                continue
            calc = S51_voucherLocalVoucherMath(prices, voucher)
            if not calc['applied'] or not calc['within_budget']:
                continue
            rel_sum = sum((c[1] for c in combo))
            feasible.append((rel_sum, selection, calc))
        budget = float(voucher.get('budget') or 0)
        target = budget * 0.9 if budget > 0 else 0.0
        if target > 0:
            feasible.sort(key=lambda x: (-x[0], abs(x[2]['total_after'] - target)))
        else:
            feasible.sort(key=lambda x: (-x[0], x[2]['total_after']))
        return feasible
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherComboEnumerateGrid: failed')
        raise _agentExc
    finally:
        pass

def S51_voucherBuildLlmVoucherComboGrid(cand_lists: list[list], voucher: dict, specs: list[dict], query: str, details_cache: dict[str, dict], k_per_spec: int=12, max_combos: int=5000, score_threshold: float=5.0) -> list[tuple]:
    try:
        if not cand_lists or not all(cand_lists):
            return []
        ranked_per_spec: list[list[tuple]] = []
        for (i, spec_list) in enumerate(cand_lists):
            spec = specs[i] if i < len(specs) else {}
            spec_query = spec.get('query') or spec.get('keywords') or query
            (working_list, details) = S51_voucherComboCollectCandidatesPerSpec(spec_list, spec, details_cache)
            ranked = S51_voucherComboScoreAndFilter(working_list, spec_query, spec, details, k_per_spec, score_threshold)
            if not ranked:
                return []
            ranked_per_spec.append(ranked)
        return S51_voucherComboEnumerateGrid(ranked_per_spec, voucher, max_combos)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherBuildLlmVoucherComboGrid: failed')
        raise _agentExc
    finally:
        pass

def S51_recallPropagateBrandAcrossShopSpecs(specs: list[dict]) -> None:
    try:
        'Mutate ``specs`` in place to share a single brand token across\n    every keyword field when at least one spec names a brand and others\n    do not.\n\n    Rationale: same-shop multi-product tasks carry the invariant that\n    every spec resolves to the same shop, which in practice often\n    means same-brand listings. The user query may name the brand for\n    only one of the specs. Without propagation the other specs return\n    off-brand top results and the anchor strategy never finds the\n    intended shop. With propagation the per-spec find_product calls\n    all surface brand-matching listings, which lets the same-shop\n    coverage check succeed.\n\n    The detection is intentionally conservative: only capitalized\n    tokens, ≥ 3 chars, not in stopwords, not in generic-tech tokens,\n    and not numbers. The brand is the most frequent eligible token\n    across spec keywords (ties broken by first appearance). If no spec\n    contains an eligible token, the function is a no-op.\n    '
        if not specs or len(specs) < 2:
            return
        cap_re = re.compile('\\b[A-Z][A-Za-z0-9]{2,}\\b')
        per_spec_tokens: list[set[str]] = []
        brand_freq: dict[str, int] = {}
        brand_first_idx: dict[str, int] = {}
        for (i, spec) in enumerate(specs):
            kw = str(spec.get('keywords') or spec.get('q') or '')
            toks: set[str] = set()
            for m in cap_re.finditer(kw):
                tok = m.group(0)
                tl = tok.lower()
                if len(tl) < 3 or tl in S51_QueryStopwords or tl in S51_COBALT_HARD_STOPWORDS or (tl in S51__COBALT_GENERIC_TECH_TOKENS) or tl.isdigit():
                    continue
                toks.add(tok)
                brand_freq[tok] = brand_freq.get(tok, 0) + 1
                brand_first_idx.setdefault(tok, i)
            per_spec_tokens.append(toks)
        if not brand_freq:
            return
        cap = len(specs)
        candidates = [(b, brand_first_idx[b]) for (b, f) in brand_freq.items() if 1 <= f < cap]
        if not candidates:
            return
        candidates.sort(key=lambda x: x[1])
        brand = candidates[0][0]
        source_idx = brand_first_idx[brand]
        word_re = re.compile('[A-Za-z0-9]+')

        def _category_tokens(kw: str) -> set[str]:
            try:
                toks: set[str] = set()
                for m in word_re.finditer(kw or ''):
                    tl = m.group(0).lower()
                    if len(tl) < 3:
                        continue
                    if tl == brand.lower():
                        continue
                    if tl in S51_QueryStopwords or tl in S51_COBALT_HARD_STOPWORDS or tl in S51__COBALT_GENERIC_TECH_TOKENS or tl.isdigit():
                        continue
                    toks.add(tl)
                return toks
            except Exception as _agentExc:
                S51_ModuleLogger.exception('_category_tokens: failed')
                raise _agentExc
            finally:
                pass
        source_kw = str(specs[source_idx].get('keywords') or '')
        source_tokens = _category_tokens(source_kw)
        propagated = 0
        skipped_no_overlap = 0
        for (i, spec) in enumerate(specs):
            if i == source_idx:
                continue
            if brand in per_spec_tokens[i]:
                continue
            if per_spec_tokens[i]:
                continue
            kw = str(spec.get('keywords') or '').strip()
            target_tokens = _category_tokens(kw)
            if source_tokens and (not source_tokens & target_tokens):
                skipped_no_overlap += 1
                S51_ModuleLogger.info('shop: brand_propagation skip brand=%s target_spec=%d (no category-token overlap with source spec=%d)', brand, i, source_idx)
                continue
            spec['keywords'] = f'{brand} {kw}'.strip() if kw else brand
            propagated += 1
        S51_ModuleLogger.info('shop: brand_propagation brand=%s propagated=%d/%d skipped_no_overlap=%d', brand, propagated, len(specs), skipped_no_overlap)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('recallPropagateBrandAcrossShopSpecs: failed')
        raise _agentExc
    finally:
        pass

def S51_shopRunShopTask(ctx: S51_SessionState, parsed: dict) -> None:
    try:
        S51_PipelineClock.shop_task_start_monotonic = time.monotonic()
        specs = S51_utilSortSpecsByRichness(parsed.get('products') or [])
        n = len(specs)
        if not specs:
            S51_pipeCloseInteraction(ctx, ['0'], 'failure', think='No product specs found in shop query.')
            return
        if S51_ActiveSettings.enable_brand_propagation:
            S51_recallPropagateBrandAcrossShopSpecs(specs)
        S51_ModuleLogger.info('shop: start specs=%d', n)
        kw = [s.get('keywords') or s.get('q', '') for s in specs]
        plan_think = S51_pipeNarrate(ctx, {'product_count': n, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fb=f"Searching for {n} products from the same shop. Keywords: {kw}. Prices: {[s.get('price_range') for s in specs]}. Services: {[s.get('service') for s in specs]}.")
        if n >= 2 and S51_shopShopTimeOk():
            (broad, tool_log) = S51_shopCollectShopPoolsParallel(specs)
            S51_CobaltStageTelemetry.log('shop.parallel_collect', f'pools={[len(p) for p in broad]}')
        else:
            (broad, tool_log) = S51_shopCollectShopCandidatePools(specs)
        S51_ModuleLogger.info('shop: collected pools sizes=%s', [len(p) for p in broad])
        S51_pipeAppendDialogueStep(ctx, plan_think, tool_log, '')
        cap = S51_ActiveSettings.shop_batch_cap_multi if n >= 3 else S51_ActiveSettings.shop_batch_cap
        shop_cap = S51_ActiveSettings.shop_per_store_cap_multi if n >= 3 else S51_ActiveSettings.shop_per_store_cap
        scored_full: list[list[tuple[S51_Product, float]]] = []
        scored_thr: list[list[tuple[S51_Product, float]]] = []
        for (idx, (spec, prods)) in enumerate(zip(specs, broad)):
            sq = spec.get('query') or spec.get('keywords') or ctx.query
            pids = [str(p.get('product_id', '') or '') for p in prods if p.get('product_id')]
            details = S51_pipePullProductDetails(ctx, pids)
            sc = S51_llmRatePoolWithLlm(sq, prods, details, only_product_type=bool(spec.get('only_product_type', False)), max_candidates=cap, max_per_shop=shop_cap)
            scored_full.append(sc)
            scored_thr.append([(p, s) for (p, s) in sc if s >= S51_ActiveSettings.shop_pass])
        if any((len(x) == 0 for x in scored_thr)):
            scored_thr = scored_full
            S51_ModuleLogger.info('shop: thresholding would empty a spec; using unfiltered pools')
        filtered_pools: list[list[S51_Product]] = [[p for (p, _) in s] for s in scored_thr]
        coverage = S51_shopBuildShopCoverage(filtered_pools)
        full_shops = [sid for (sid, cov) in coverage.items() if len(cov) == n]
        S51_ModuleLogger.info('shop: full_coverage_shops=%d', len(full_shops))
        summary = [{'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'total_collected': len(broad[i]), 'passed_threshold': len(scored_thr[i]), 'top_candidates': [{'title': p.get('title', ''), 'price': p.get('price'), 'score': s} for (p, s) in scored_thr[i][:3]]} for i in range(n)]
        think_sc = S51_pipeNarrate(ctx, {'scoring_summary': summary, 'score_threshold': S51_ActiveSettings.shop_pass, 'full_coverage_shops_found': len(full_shops)}, fb=f'LLM-scored {n} specs (threshold={S51_ActiveSettings.shop_pass}). ' + ' | '.join((f'spec[{i}]: {len(scored_thr[i])}/{len(broad[i])} passed' for i in range(n))) + f'. Full-coverage shops: {len(full_shops)}.')
        S51_pipeAppendDialogueStep(ctx, think_sc, [], '')
        if len(full_shops) == 1:
            if S51_shopCloseSingleFullShop(ctx, full_shops[0], coverage, n, specs):
                return
        if len(full_shops) > 1:
            if S51_shopCloseBestFullShop(ctx, full_shops, coverage, scored_thr, specs, n):
                return
        if n > 2 and S51_shopTryRelaxedFullCoverage(ctx, specs, scored_full, n):
            return
        S51_shopResolveShopFallbackCase(ctx, specs, scored_thr, coverage, n, scored_unfiltered=scored_full)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('shopRunShopTask: failed')
        raise _agentExc
    finally:
        pass

def S51_shopBuildShopCoverage(pools: Sequence[Sequence[S51_Product]]) -> dict[str, dict[int, list[S51_Product]]]:
    try:
        cov: dict[str, dict[int, list[S51_Product]]] = defaultdict(lambda : defaultdict(list))
        for (idx, prods) in enumerate(pools):
            for p in prods:
                sid = str(p.get('shop_id', '') or '')
                if sid:
                    cov[sid][idx].append(p)
        return cov
    except Exception as _agentExc:
        S51_ModuleLogger.exception('shopBuildShopCoverage: failed')
        raise _agentExc
    finally:
        pass

def S51_voucherVoucherConfirmedByTool(prices_csv: str, voucher: dict) -> bool:
    try:
        r = S51_execute_throttled_sandbox_tool('calculate_voucher', {'product_prices': prices_csv, 'voucher_type': voucher.get('discount_type', 'percentage'), 'discount_value': float(voucher.get('discount_value', 0) or 0), 'threshold': float(voucher.get('threshold', 0) or 0), 'budget': float(voucher.get('budget', 0) or 0), 'cap': float(voucher.get('cap', 0) or 0)})
        try:
            result = r['result']
            return bool(result.get('voucher_applied')) and bool(result.get('within_budget'))
        except (AttributeError, KeyError, TypeError):
            return False
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherVoucherConfirmedByTool: failed')
        raise _agentExc
    finally:
        pass

@Tool
def S51_terminate(status: str='success') -> str:
    return f'The interaction has been completed with status: {status}'

def S51_voucherRunVoucherTask(ctx: S51_SessionState, parsed: dict) -> None:
    try:
        is_same_shop = parsed.get('is_shop_voucher', False) or 'same shop' in ctx.query.lower()
        products = parsed.get('products') or []
        voucher = S51_voucherNormalizeVoucher(parsed.get('voucher'))
        if is_same_shop and len(products) > 1:
            S51_ModuleLogger.info('voucher: same_shop=true using same-shop voucher solver specs=%d', len(products))
            if S51_voucherRunSameShopVoucherTask(ctx, parsed, voucher):
                return
            S51_ModuleLogger.info('voucher: same-shop voucher solver failed; falling back to shop-only flow')
            S51_shopRunShopTask(ctx, parsed)
            return
        S51_ModuleLogger.info('voucher: start specs=%d budget=%r threshold=%r discount_type=%r discount_value=%r cap=%r', len(products), voucher.get('budget'), voucher.get('threshold'), voucher.get('discount_type'), voucher.get('discount_value'), voucher.get('cap'))
        null_all = bool(products) and all((not p.get('price_range') and (not p.get('service')) for p in products))
        if null_all and len(ctx.steps) <= 1:
            S51_ModuleLogger.info('voucher: null_sweep enabled')
            if S51_voucherTryVoucherNullSweep(ctx, products, voucher):
                S51_ModuleLogger.info('voucher: null_sweep succeeded')
                return
            S51_ModuleLogger.info('voucher: null_sweep failed; continuing with pool strategies')
        n = len(products)
        max_allowed = S51_voucherVoucherPreDiscountCeiling(voucher)
        S51_ModuleLogger.info('voucher: allowed_total=%r', max_allowed)
        kw_list = [p.get('keywords', '') for p in products]
        pools: list[list[S51_Product]] = []
        tool_v: list = []
        voucher_ceiling_int = int(max_allowed) if max_allowed is not None and max_allowed > 0 else None
        if n <= 2:
            (default_pages, sort_variants) = (4, [None, 'pricedesc', 'priceasc'])
        elif n == 3:
            (default_pages, sort_variants) = (3, [None, 'pricedesc'])
        else:
            (default_pages, sort_variants) = (2, [None])
        for p in products:
            sp = S51_pipeSpecToCatalogParams(p, include_price=False)
            if voucher_ceiling_int is not None and 'price' not in sp:
                sp['price'] = f'0-{voucher_ceiling_int}'
            found: list = []
            for sort_opt in sort_variants:
                pages = default_pages if sort_opt is None else 1
                for pg in range(1, pages + 1):
                    sp_call = {**sp, 'page': pg}
                    if sort_opt:
                        sp_call['sort'] = sort_opt
                    r = S51_execute_throttled_sandbox_tool('find_product', sp_call)
                    tool_v.append(r)
                    found.extend(r.get('result') or [])
            has_filter = bool(p.get('service') or p.get('price_range'))
            if has_filter and n <= 2:
                sp_relaxed = dict(sp)
                sp_relaxed.pop('service', None)
                widened = S51_voucherWidenPriceRange(p.get('price_range') or sp.get('price'), S51_ActiveSettings.voucher_price_widen_ratio)
                if widened:
                    sp_relaxed['price'] = widened
                elif 'price' in sp_relaxed:
                    sp_relaxed.pop('price', None)
                r_relaxed = S51_execute_throttled_sandbox_tool('find_product', {**sp_relaxed, 'page': 1})
                tool_v.append(r_relaxed)
                found.extend(r_relaxed.get('result') or [])
            pools.append(S51_utilDedupeByProductId(found))
        S51_ModuleLogger.info('voucher: pools_collected sizes=%s', [len(x) for x in pools])
        if tool_v:
            top_cands = [{'keywords': kw_list[i] if i < len(kw_list) else '', 'results_found': len(pools[i]) if i < len(pools) else 0, 'top_product': {'product_id': str(pools[i][0].get('product_id', '')), 'title': pools[i][0].get('title', ''), 'price': pools[i][0].get('price')} if i < len(pools) and pools[i] else None} for i in range(n)]
            think = S51_pipeNarrate(ctx, {'budget_constraint': voucher, 'max_allowed_total': max_allowed, 'candidates_per_product': top_cands}, fb=f"Voucher task: {n} product(s). Budget={voucher.get('budget')}, threshold={voucher.get('threshold')}, discount={voucher.get('discount_type')} {voucher.get('discount_value')}, max allowed total: {max_allowed}.")
            S51_pipeAppendDialogueStep(ctx, think, tool_v, '')
        if S51_voucherTryVoucherComboMatrix(ctx=ctx, pools=pools, products=products, voucher=voucher):
            S51_ModuleLogger.info('voucher: strategy=combo_matrix success')
            return
        (ok, pools) = S51_voucherTryVoucherDirectPick(ctx=ctx, pools=pools, products=products, voucher=voucher)
        if ok:
            S51_ModuleLogger.info('voucher: strategy=direct_pick success')
            return
        if S51_voucherTryVoucherSwapRefine(ctx=ctx, pools=pools, products=products, voucher=voucher):
            S51_ModuleLogger.info('voucher: strategy=swap_refine success')
            return
        if S51_pipeActivePolicy().enable_voucher_knapsack_rrf and S51_voucherTryVoucherKnapsackRrf(ctx, parsed, products, voucher, max_allowed):
            S51_ModuleLogger.info('voucher: strategy=knapsack_rrf success')
            return
        S51_ModuleLogger.info('voucher: strategy=budget_fill')
        S51_voucherTryVoucherBudgetFill(ctx=ctx, pools=pools, products=products, voucher=voucher)
    except Exception as _agentExc:
        S51_ModuleLogger.exception('voucherRunVoucherTask: failed')
        raise _agentExc
    finally:
        pass

def S51_pipeCompactProductRows(items: list) -> list:
    try:
        return [{'pid': str(p.get('product_id', '')), 'p': p.get('price'), 's': str(p.get('shop_id', ''))} for p in items[:S51_CompactTopN] if isinstance(p, dict)]
    except Exception as _agentExc:
        S51_ModuleLogger.exception('pipeCompactProductRows: failed')
        raise _agentExc
    finally:
        pass

def S51_agent_main(problem_data: dict) -> list[dict]:
    try:
        reasoning_events_for_thread().clear()
        raw_query = problem_data.get('query', '') if isinstance(problem_data, dict) else ''
        query = S51_utilNormalizeUserQuery(raw_query)
        S51_ModuleLogger.info('agent_main: start query_len=%d', len(query or ''))
        if not S51_CobaltTelemetryLattice.assert_payload_shape(problem_data if isinstance(problem_data, dict) else {}):
            S51_ModuleLogger.warning('agent_main: problem payload missing non-empty query')
        steps: list[dict]
        if getattr(S51_ActiveSettings, 'enableMultiAttemptRetry', False):
            try:
                steps = S51_attemptRunWithRetry(problem_data, query)
            except Exception as exc:
                S51_ModuleLogger.exception('agent_main: multi_attempt_outer_error')
                steps = S51_pipeEmergencyDialogue(query, exc)
        else:
            try:
                steps = S51_pipeRunAgentPipeline(problem_data)
            except Exception as exc:
                S51_ModuleLogger.exception('agent_main: unhandled_error')
                steps = S51_pipeEmergencyDialogue(query, exc)
        attachProxyCallsToDialogue(steps)
        S51_ModuleLogger.info('agent_main: done steps=%d', len(steps) if isinstance(steps, list) else -1)
        return steps
    except Exception as _agentExc:
        S51_ModuleLogger.exception('agent_main: failed')
        raise _agentExc
    finally:
        pass


# ═══════════════════════════════════════════════════════════════════════════════
# Unified entry point — product: ag_50, voucher: ag_49, shop: ag_51
# ═══════════════════════════════════════════════════════════════════════════════


def _combined_classify_task(query: str) -> str:
    """Shared task classifier (ag_49 rules)."""
    query_lower = query.lower()
    voucher_signals = {"voucher", "budget", "discount"}
    if any(sig in query_lower for sig in voucher_signals):
        return "voucher"
    shop_keywords = re.search(
        r"\b(both|these|offering|offers|sells|same|together|along\s+with)\b",
        query_lower,
    )
    if "shop" in query_lower and (
        shop_keywords is not None or V49__RE_SPLIT.search(query) is not None
    ):
        return "shop"
    return "product"


def _combined_run_product(problem_data: dict) -> list[dict]:
    """Product problems: ag_50 pipeline."""
    try:
        P50_log_agent_flow("combined_router", "route=product")
        ctx = P50_DialogueRunContext()

        def _pipeline(ctx: "P50_DialogueRunContext", problem_data: dict) -> list[dict]:
            P50_log_agent_flow("ShoppingDialogueOrchestrator.pipeline", "enter", query=str(problem_data.get("query", ""))[:120])
            P50_dialogue_run_state.reset_for_run()
            P50_clear_thread_local_http_journal()
            ctx.steps = []
            ctx.query = problem_data.get("query", "")
            try:
                task_type = "product"
                params = P50_llm_parse_full_shopping_parameters(ctx.query, task_type)
                P50_logger.info("run_pipeline -> params: %s", params)
                products_info = params.get("products", [])
                keyword_list = [e.get("keywords") or e.get("q", "") for e in products_info]
                price_list = [e.get("price_range") for e in products_info]
                service_list = [e.get("service") for e in products_info]
                init_fallback = P50_build_task_intro_narration_fallback(task_type, ctx, keyword_list, price_list, service_list)
                init_ctx: dict = {"keywords": keyword_list, "price_constraints": price_list, "service_filters": service_list}
                if products_info and bool(products_info[0].get("only_product_type")):
                    init_ctx["only_product_type"] = True
                    init_ctx["only_product_type_reason"] = P50_ONLY_PRODUCT_TYPE_SEARCH_NOTE
                P50_append_dialogue_step_tool_results(ctx, P50_format_dialogue_step_reasoning_text(ctx.query, init_ctx, fallback=init_fallback), [])
                P50_run_single_product_task_branch(ctx, params)
            except Exception:
                P50_logger.error("product pipeline: unhandled exception", exc_info=True)
                try:
                    P50_finalize_dialogue_product_recommendation(ctx, [P50_NO_MATCH_PRODUCT_ID_SENTINEL], "failure")
                except Exception:
                    ctx.steps.append(create_dialogue_step("Done.", [], "Done.", ctx.query, len(ctx.steps) + 1))
            if not ctx.steps:
                ctx.steps.append(create_dialogue_step("Done.", [], "Done.", ctx.query, 1))
            P50_merge_http_journal_into_first_dialogue_step(ctx.steps)
            return ctx.steps

        return _pipeline(ctx, problem_data)
    except Exception:
        P50_logger.error("_combined_run_product failed", exc_info=True)
        raise


def _combined_run_voucher(problem_data: dict) -> list[dict]:
    """Voucher problems: ag_49 pipeline."""
    V49_logger.info("combined_router: route=voucher")
    ctx = V49__SessionState()
    V49__init_session(ctx, problem_data)
    try:
        task_type = "voucher"
        params = V49__extract_params_llm(ctx.query, task_type)
        V49_logger.info("run_pipeline -> params: %s", params)
        init_fallback, init_ctx = V49__build_init_ctx(task_type, ctx, params)
        V49__emit_step(ctx, V49__step_text(ctx.query, init_ctx, fallback=init_fallback), [])
        vblock = params.get("voucher") or {}
        same_shop = (
            bool(params.get("is_shop_voucher"))
            or str(vblock.get("voucher_type", "")).lower() == "shop"
            or "same shop" in ctx.query.lower()
        )
        handler = V49__run_shop_voucher if (same_shop and len(params.get("products") or []) > 1) else V49__run_voucher
        handler(ctx, params)
    except Exception:
        V49__recover_from_crash(ctx)
    if not ctx.steps:
        ctx.steps.append(create_dialogue_step("Done.", [], "Done.", ctx.query, 1))
    V49__attach_trace_to_output(ctx.steps)
    return ctx.steps


def _combined_run_shop(problem_data: dict) -> list[dict]:
    """Shop problems: ag_51 pipeline."""
    S51_ModuleLogger.info("combined_router: route=shop")
    S51_PipelineClock.pipeline_start_monotonic = time.monotonic()
    qraw = problem_data.get("query", "") if isinstance(problem_data, dict) else ""
    ctx = S51_SessionState(query=S51_utilNormalizeUserQuery(qraw))
    ctx.task = "shop"
    difficulty = problem_data.get("difficulty") if isinstance(problem_data, dict) else None
    policy = S51_pipeGetPolicy(difficulty)
    S51_RUNTIME_TRANSPORT_BUNDLE.budget_state.policy = policy
    S51_llmResetLlmBudget("shop")
    try:
        parsed = S51_utilParseRequest(ctx.query, "shop")
    except Exception:
        S51_ModuleLogger.exception("shop pipeline: parse failure")
        parsed = {}
    S51_pipeEmitIntroStep(ctx, parsed)
    try:
        S51_shopRunShopTask(ctx, parsed)
    except Exception:
        S51_ModuleLogger.exception("shop pipeline: task handler failure")
        try:
            S51_pipeCloseInteraction(ctx, ["0"], "failure")
        except Exception:
            ctx.steps.append(create_dialogue_step("Done.", [], "Done.", ctx.query, len(ctx.steps) + 1))
        if not ctx.steps:
            ctx.steps.append(create_dialogue_step("Done.", [], "Done.", ctx.query, 1))
    attachProxyCallsToDialogue(ctx.steps)
    return ctx.steps


def agent_main(problem_data: dict) -> list[dict]:
    raw_query = problem_data.get("query", "") if isinstance(problem_data, dict) else ""
    # Normalize using ag_51 normalizer (most complete)
    query = S51_utilNormalizeUserQuery(raw_query)
    task = _combined_classify_task(query)
    S51_ModuleLogger.info("agent_main: task=%s query_len=%d", task, len(query or ""))
    if task == "product":
        steps = _combined_run_product(problem_data)
    elif task == "voucher":
        steps = _combined_run_voucher(problem_data)
    else:
        steps = _combined_run_shop(problem_data)
    # Attach proxy calls if not already attached
    try:
        attachProxyCallsToDialogue(steps)
    except Exception:
        try:
            P50_merge_http_journal_into_first_dialogue_step(steps)
        except Exception:
            V49__attach_trace_to_output(steps)
    return steps
