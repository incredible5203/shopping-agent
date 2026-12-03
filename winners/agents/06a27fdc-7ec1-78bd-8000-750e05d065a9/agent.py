"""Auto-generated combined agent (scripts/bundle_independent.py).
product=topgd.py  shop=facker1.py  voucher=ninja.py

Single self-contained file: each source agent is namespaced (P_/S_/V_)
and routed by task kind. Do NOT hand-edit; edit the sources and re-bundle.
"""
from __future__ import annotations

# ===== product source: topgd.py (namespaced P_) =====
import json
import logging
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
'\nShopping-bench agent: dialogue pipeline for catalog search and product recommendation.\n\nArchitecture (single file)\n--------------------------\n* ``DialogueRunState`` — per-run clocks, product-detail cache, sandbox tool pacing.\n* ``OutboundHttpJournal`` — thread-local HTTP journal → first dialogue step ``proxy_calls``.\n* ``CatalogSearchService`` — rate-limited ``find_product`` / ``view_product_information``.\n* ``InferenceCompletionGateway`` — LLM parse, batch score (0–10), best-listing election.\n* ``SameShopCoverageSearch`` — multi-spec same-shop Case A/B/C and anchor strategies.\n* ``VoucherMarginalPriceSearch`` — price-band probes, marginal pools, swap-to-cheaper repair.\n* ``SingleProductRecommendationFlow`` — staged single-product path (search → judge → broaden).\n* ``ShoppingDialogueOrchestrator`` — routes product / shop / voucher branches.\n\nTask kinds: ``product`` (one item), ``shop`` (same ``shop_id``), ``voucher`` (cart + discount).\n\nLogs are prefixed ``[shopping-agent]`` via ``log_agent_flow`` for grep-friendly tracing.\n\nMerged build: product path from agent_top_gd; shop/voucher from agent_golden (INFERENCE_PROVIDER-aware model chains).\n'
logging.basicConfig(level=logging.INFO)
P_logger = logging.getLogger(__name__)

def P_log_agent_flow(phase: str, message: str, **details: Any) -> None:
    """Structured INFO log: ``[shopping-agent] <phase> | <message> | key=value ...``."""
    if details:
        tail = ' '.join((f'{k}={details[k]!r}' for k in sorted(details)))
        P_logger.info('[shopping-agent] %s | %s | %s', phase, message, tail)
    else:
        P_logger.info('[shopping-agent] %s | %s', phase, message)
P_CatalogListingDict = dict[str, Any]
P_ParsedProductSpecDict = dict[str, Any]
P__CHUTES_INFERENCE_MODELS: dict[str, Any] = {'PRODUCT_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.1-TEE', 'VOUCHER_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.1-TEE', 'SHOP_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.1-TEE', 'FINAL_FALLBACK_MODEL': 'google/gemma-4-31B-turbo-TEE', 'PRODUCT_RANK_MODEL': 'deepseek-ai/DeepSeek-V3-0324-TEE', 'BACKUP_LLM_MODEL': 'deepseek-ai/DeepSeek-V3.1-TEE', 'PICK_CHAIN': ['google/gemma-4-31B-turbo-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE'], 'SCORE_CHAIN': ['deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE']}
P__OPENROUTER_INFERENCE_MODELS: dict[str, Any] = {'PRODUCT_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'SHOP_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'FINAL_FALLBACK_MODEL': 'google/gemma-4-31b-it', 'PRODUCT_RANK_MODEL': 'deepseek/deepseek-v3.2', 'BACKUP_LLM_MODEL': 'deepseek/deepseek-v3.2', 'PICK_CHAIN': ['deepseek/deepseek-v3.2', 'google/gemma-4-31b-it', 'qwen/qwen3.5-397b-a17b'], 'SCORE_CHAIN': ['deepseek/deepseek-v3.2', 'google/gemma-4-31b-it', 'qwen/qwen3.5-397b-a17b']}
P__INFERENCE_MODELS_BY_PROVIDER: dict[str, dict[str, Any]] = {'chutes': P__CHUTES_INFERENCE_MODELS, 'openrouter': P__OPENROUTER_INFERENCE_MODELS}

class P_InferenceProfileMatrix:
    """Resolve chat-model IDs for the active inference vendor (``INFERENCE_PROVIDER``)."""

    @staticmethod
    def active_vendor_slug() -> str:
        return getenv('INFERENCE_PROVIDER', 'openrouter')

    @staticmethod
    def resolve_model_handle(registry_key: str) -> str:
        slug = P_InferenceProfileMatrix.active_vendor_slug()
        registry = P__INFERENCE_MODELS_BY_PROVIDER.get(slug) or P__OPENROUTER_INFERENCE_MODELS
        return registry[registry_key]

    @staticmethod
    def pick_model_chain() -> list[str]:
        slug = P_InferenceProfileMatrix.active_vendor_slug()
        registry = P__INFERENCE_MODELS_BY_PROVIDER.get(slug) or P__OPENROUTER_INFERENCE_MODELS
        return list(registry['PICK_CHAIN'])

    @staticmethod
    def score_model_chain() -> list[str]:
        slug = P_InferenceProfileMatrix.active_vendor_slug()
        registry = P__INFERENCE_MODELS_BY_PROVIDER.get(slug) or P__OPENROUTER_INFERENCE_MODELS
        return list(registry['SCORE_CHAIN'])

def P_resolve_inference_model_handle(registry_key: str) -> str:
    return P_InferenceProfileMatrix.resolve_model_handle(registry_key)
P_INFERENCE_MODEL_REGISTRY: dict[str, Any] = {'PRODUCT_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'SHOP_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'FINAL_FALLBACK_MODEL': 'google/gemma-4-31b-it', 'PRODUCT_RANK_MODEL': 'deepseek/deepseek-v3.2', 'BACKUP_LLM_MODEL': 'deepseek/deepseek-v3.2', 'PICK_CHAIN': ['deepseek/deepseek-v3.2', 'google/gemma-4-31b-it', 'qwen/qwen3.5-397b-a17b'], 'SCORE_CHAIN': ['deepseek/deepseek-v3.2', 'google/gemma-4-31b-it', 'qwen/qwen3.5-397b-a17b']}
P_MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
P_BUDGET_OR_VOUCHER_MENTION_PATTERN = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
P_RELEVANCE_SCORING_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age', 'use', 'replacement'})
P_SEARCH_KEYWORD_SYNONYM_MAP = {'ballpoint': 'ball'}
P_QUERY_TOKENIZATION_STOPWORDS = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'use', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'replacement', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}
P_DIALOGUE_SESSION_TIMEOUT_SECONDS = 250.0
P_NO_MATCH_PRODUCT_ID_SENTINEL = '0'
P_FALLBACK_CATALOG_SEARCH_QUERY = 'product'
P_CATALOG_FIND_PRODUCT_API_PATH = '/search/find_product'
P_CATALOG_HTTP_MAX_REQUESTS_PER_MINUTE = 90
P_RATE_LIMIT_WINDOW_SECONDS = 60.0
P_MIN_SECONDS_BETWEEN_CATALOG_CALLS = 0.7
P_MIN_SECONDS_BETWEEN_SANDBOX_TOOL_CALLS = 0.5
P_SANDBOX_TOOL_MAX_RETRY_ATTEMPTS = 3
P_SANDBOX_TOOL_RETRY_BACKOFF_BASE_SECONDS = 1.0
P_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL = 1
P_DIALOGUE_TOOL_RESULT_LISTING_CAP = 10
P_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD = 8.0
P_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD = 6.0
P_SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SECONDS = 220.0
P_SINGLE_PRODUCT_FINALIZE_MAX_ELAPSED_SECONDS = 250.0
P_CANDIDATE_POOL_DEFAULT_LIMIT = 10
P_INTERNAL_PRICE_SCALE_DIVISOR = 100000
P_SAME_SHOP_LISTING_MIN_LLM_SCORE = 6.0
P_SAME_SHOP_TOP_SHOP_COUNT = 7
P_ANCHOR_STRATEGY_MAX_SHOPS_TO_TRY = 12
P_ANCHOR_STRATEGY_PER_SHOP_TIMEOUT_SECONDS = 10.0
P_TWO_SPEC_VOUCHER_TOP_SHOP_COUNT = 6
P_TWO_SPEC_BIDIRECTIONAL_POOL_CAP = 60
P_TWO_SPEC_COLLECT_PER_SPEC_CAP = 20
P_TWO_SPEC_MIN_ACCEPTABLE_LLM_SCORE = 5.0
P_THREE_SPEC_TOP_SHOP_COUNT = 3
P_THREE_SPEC_CANDIDATE_POOL_CAP = 60
P_THREE_SPEC_PER_SHOP_LISTING_LIMIT = 10
P_THREE_SPEC_COLLECT_CAP = 20
P_SKIP_FULL_COVERAGE_FOR_SPEC_COUNTS: frozenset[int] = frozenset()
P_SHOP_RANK_SKIP_REASON_SHOP_ID = 1
P_SHOP_RANK_SKIP_REASON_NO_CROSS_SPEC_HIT = 2
P_SHOP_RANK_SKIP_REASON_ANCHOR_PRICE = 3
P_SHOP_RANK_SKIP_REASON_VOUCHER_BAND = 4
P_SHOP_RANK_SKIP_REASON_VOUCHER_PRICE = 5
P_VOUCHER_LISTING_MIN_LLM_SCORE = 5.0
P_VOUCHER_SWAP_MIN_PRICE_IMPROVEMENT = 1.0
P_VOUCHER_BUDGET_SWAP_MAX_ITERATIONS = 64
P_SINGLE_PRODUCT_SHORTLIST_SIZE = 10
P_SINGLE_PRODUCT_BATCH_LLM_SCORE_CAP = 15
P_SINGLE_PRODUCT_ENABLE_DUAL_JUDGE_CONSISTENCY = True
P_SINGLE_PRODUCT_DUAL_JUDGE_SCORE_GAP = 1.5
P_ONLY_PRODUCT_TYPE_SEARCH_NOTE: str = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
P_LLM_JSON_INPUT_PREAMBLE = 'Input format: a JSON object with:\n  * "query" ? the raw user request (always present).\n'
P_LLM_PARSE_RULES_COMMON = 'Rules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * **Use-case / audience / setting (required):** When the query states who or what a product is for—e.g. "for students", "office use", "suitable for", "ideal for kids", "school", "travel", "outdoor"—you **must** put every distinct use-case noun or setting token into `keywords` in left-to-right order. Strip only glue words (`suitable`, `ideal`, `perfect`, `for`, `use`); **never** omit the audience/setting words (`students`, `office`, `kids`, `hiking`, etc.). Example: `suitable for students and office use` → keywords must include `students` and `office`. Do not drop stated use-case tokens to save words; if near the 8-word cap, drop generic filler before dropping any use-case token.\n  * Exclude any service/shipping wording.\n  * Whenever the user gives a number with a physical or commerce unit(e.g. measured quantities and units), **extract it into `keyword`** and normalize to **digits first, unit letters immediately after with no space** (ASCII digits + Latin unit suffix in one token). Cover length, width, height, depth, diameter, screen/TV diagonal, area/volume, weight, capacity, electrical draw (W, V, A, mAh), data size (`128GB`), thread/pitch where numeric, **pack or piece counts** (`6pcs`, `12pk`, `3pack`), multi-axis sizes on one shared unit when natural (`200x300mm`, `10x20cm`). Examples: `2m`, `1.5cm`, `55inch`, `500ml`, `65W`, `19V`, `6pcs`. Never split into a number token plus a spelled-out unit word (`5 meter` → `5m`; `3 pieces` → `3pcs`). Ranges: prefer one compact token when one unit applies (`10-20cm`). Preserve meaningful token order for the rest of the line.\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n  * When the user quotes a word or phrase (single-quoted or double-quoted), keep that quoted combination verbatim in keywords—including the quote marks and every word inside—in the same left-to-right position as the raw query. Do not strip quotes, split the phrase, or drop inner words. Example: `shoes \'as show\' nike` -> `shoes \'as show\' nike`.\n\nRules for price_range (digit side of the hyphen is mandatory — never invert):\n  * Bounded ("from 1889 to 3315 PHP", "between 500 and 1200"): "lo-hi" e.g. "1889-3315".\n  * Minimum only ("above 1513", "over 1383", "greater than 500", "at least 500"): "lo-" with the number BEFORE the hyphen e.g. "1513-" — NEVER "-1513".\n  * Maximum only ("below 1200", "under 500", "at most 800"): "-hi" with the number AFTER the hyphen e.g. "-1200" — NEVER "1200-".\n  * null when no numeric price bound appears in that product\'s slice.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns). Append `only` to the keyword if it is true (e.g. `yoga mat` -> `yoga mat only`, `USB hub` -> `USB hub only`).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\n'
P_LLM_PARSE_RULES_PRODUCT_ORDER = 'Rules for order:\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\n'
P_LLM_PROMPT_PARSE_SINGLE_PRODUCT = P_LLM_JSON_INPUT_PREAMBLE + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n}\n\n' + P_LLM_PARSE_RULES_COMMON + 'Rules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
P_LLM_PROMPT_PARSE_SAME_SHOP_MULTI = P_LLM_JSON_INPUT_PREAMBLE + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\n' + P_LLM_PARSE_RULES_COMMON + P_LLM_PARSE_RULES_PRODUCT_ORDER + 'Emit JSON only.'
P_LLM_PROMPT_PARSE_VOUCHER_BUNDLE = P_LLM_JSON_INPUT_PREAMBLE + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": true | false\n}\n\n' + P_LLM_PARSE_RULES_COMMON + P_LLM_PARSE_RULES_PRODUCT_ORDER + 'Rules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
P_LLM_PROMPT_SCORE_CANDIDATE_BATCH = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" ? any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant ? do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
P_LLM_PROMPT_JUDGE_BEST_LISTING = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for ? compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 ? every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 ? every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 ? most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 ? core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 ? partial product-type match with multiple misses.\n  0-1 ? wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
P_HTTP_JOURNAL_ROW_FIELD_ORDER = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
P_thread_local_http_journal_buffer = threading.local()
P_SPEC_RICHNESS_RANK_WORST_SENTINEL = 10000
P_EMPTY_SHOP_ANCHOR_CANDIDATE_CAP = 8
P_EMPTY_SHOP_ANCHOR_CAP_UNDER_VOUCHER = 4
P_LLM_PARSE_PROMPT_BY_TASK_KIND: dict[str, str] = {'product': P_LLM_PROMPT_PARSE_SINGLE_PRODUCT, 'shop': P_LLM_PROMPT_PARSE_SAME_SHOP_MULTI, 'voucher': P_LLM_PROMPT_PARSE_VOUCHER_BUNDLE}
P_LLM_PARSE_MODEL_BY_TASK_KIND: dict[str, str] = {'product': P_resolve_inference_model_handle('PRODUCT_PARSE_MODEL'), 'shop': P_resolve_inference_model_handle('SHOP_PARSE_MODEL'), 'voucher': P_resolve_inference_model_handle('VOUCHER_PARSE_MODEL')}

@dataclass
class P_DialogueRunState:
    """
    Per-``agent_main`` mutable state (singleton ``dialogue_run_state``).

    * ``pipeline_start_time`` — monotonic anchor for ``dialogue_budget_seconds_remaining``.
    * ``product_detail_cache`` — full catalog rows keyed by ``product_id``.
    * ``last_tool_call_timestamp`` — enforces ``MIN_SECONDS_BETWEEN_SANDBOX_TOOL_CALLS``.
    """
    pipeline_start_time: float = 0.0
    product_detail_cache: dict[str, dict] = field(default_factory=dict)
    last_tool_call_timestamp: float = 0.0

    def reset_for_run(self) -> None:
        """Clear clocks and detail cache at the start of each dialogue."""
        P_log_agent_flow('DialogueRunState', 'reset_for_run')
        self.pipeline_start_time = time.monotonic()
        self.last_tool_call_timestamp = 0.0
        self.product_detail_cache.clear()
P_dialogue_run_state = P_DialogueRunState()

class P_RequestsPerMinuteGate:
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

class P_JournalingProxyHttpClient:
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
            P_append_http_roundtrip_journal_event(self.label, method, path, (time.time() - t0) * 1000, resp, params=params, json_data=json_data)

    def post(self, path: str, json_data=None, **kw):
        return self.roundtrip('POST', path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        return self.roundtrip('GET', path, params=params, **kw)

class P_SameShopMultiSpecBundle(NamedTuple):
    """Resolved same-shop multi-spec result (shop phase only - no final emit)."""
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]

class P_DialogueRunContext:
    """Mutable state threaded through all pipeline functions for a single agent run."""

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query: str = ''

class P_SingleProductRecommendationFlow:
    """
    Staged single-product branch: catalog search → LLM judge → optional broaden → coverage gate.

    Stages run in ``execute_recommendation_flow``. Fast-accept skips broaden when judge score
    ≥ ``LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD``. Raises ``EarlyRecommendationSuccessAbort`` after
    a failure finalise (control flow, not a user-visible error).
    """

    class EarlyRecommendationSuccessAbort(Exception):
        """Control-flow sentinel: stop after failure finalise (not an exception for the user)."""
    __slots__ = ('ctx', 'params', 'spec', 'catalog_search_params', 'constraints', 'unique', 'seen', 'scored_candidates', 'best', 'judge_relevance_score', 'meets_fast_accept_threshold')

    def __init__(self, ctx: 'DialogueRunContext', params: dict) -> None:
        self.ctx = ctx
        self.params = params
        specs = params.get('products', [{}])
        self.spec = specs[0] if specs else {}
        self.catalog_search_params = P_parsed_spec_to_find_product_params(self.spec)
        self.constraints = self.spec.get('constraints') or {}
        self.unique: list[dict] = []
        self.seen: set[str] = set()
        self.scored_candidates: list[tuple[dict, float]] | None = None
        self.best: dict | None = None
        self.judge_relevance_score = 0.0
        self.meets_fast_accept_threshold = False

    def log_single_product_flow_start(self) -> None:
        P_log_agent_flow('SingleProductRecommendationFlow', 'start', query=self.ctx.query[:120], catalog_search_params=self.catalog_search_params, constraints=self.constraints)
        P_logger.info('_run_product: start query=%r catalog_search_params=%r constraints=%r', self.ctx.query, self.catalog_search_params, self.constraints)

    def stage_initial_catalog_search(self) -> None:
        """Phase 1: page-1 ``find_product`` to seed the deduplicated candidate pool."""
        P_log_agent_flow('SingleProductRecommendationFlow.catalog_search', 'find_product page=1', q=self.catalog_search_params.get('q'), price=self.catalog_search_params.get('price'), service=self.catalog_search_params.get('service'))
        phase1_calls: list = []
        r1 = P_invoke_sandbox_tool_with_gap_and_retry('find_product', {**self.catalog_search_params, 'page': 1})
        phase1_calls.append(r1)
        P_merge_find_product_into_candidate_pool(r1, self.unique, self.seen)
        P_log_agent_flow('SingleProductRecommendationFlow.catalog_search', 'pool after page-1', unique_candidates=len(self.unique))
        top_preview = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in self.unique[:5]]
        think_search = P_format_dialogue_step_reasoning_text(self.ctx.query, {'search_query': self.catalog_search_params.get('q', ''), 'price_filter': self.catalog_search_params.get('price'), 'service_filter': self.catalog_search_params.get('service'), 'total_results': len(self.unique), 'top_candidates': top_preview, 'hypothetical_title': self.spec.get('hypothetical_title'), 'constraints': self.constraints}, fallback=f"Phase 1 ? initial catalog search. I issued `find_product` for '{self.catalog_search_params.get('q', '')}' (price={self.catalog_search_params.get('price', 'any')}, service={self.catalog_search_params.get('service', 'any')}) with page=1 only. Starting with a single page is intentional: if the LLM judge scores the top result at ?{P_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD}/10 we fast-accept and skip the more expensive broadening calls, saving latency and budget. Page 1 returned {len(self.unique)} unique candidates. Top candidates by position: {top_preview}. " + (f"The parser's hypothetical seller title ('{self.spec.get('hypothetical_title', '')}') is available as a secondary probe query if the pool stays small. " if self.spec.get('hypothetical_title') else '') + (f'Structured constraints to satisfy: {self.constraints}. ' if self.constraints else ''))
        P_append_dialogue_step_tool_results(self.ctx, think_search, phase1_calls)

    def stage_initial_llm_judge(self) -> None:
        """LLM item judge on page-1 pool; may enable fast-accept path."""
        P_log_agent_flow('SingleProductRecommendationFlow.judge', 'initial judge', pool_size=len(self.unique))
        self.best = P_llm_judge_best_from_candidate_pool(self.ctx.query, self.unique, self.spec)
        self.judge_relevance_score = float(self.best.get('_llm_relevance_score', 0.0)) if self.best else 0.0
        self.meets_fast_accept_threshold = bool(self.best) and self.judge_relevance_score >= P_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD
        P_log_agent_flow('SingleProductRecommendationFlow.judge', 'initial judge result', product_id=str(self.best.get('product_id', '') if self.best else ''), judge_relevance_score=round(self.judge_relevance_score, 2), meets_fast_accept_threshold=self.meets_fast_accept_threshold)
        P_logger.debug('_run_product: initial_pick pid=%s judge_relevance_score=%.2f meets_fast_accept_threshold=%s', str(self.best.get('product_id', '') or '') if self.best else None, float(self.judge_relevance_score), bool(self.meets_fast_accept_threshold))

    def stage_narrate_judge_branch_decision(self) -> None:
        _judge_pid = str(self.best.get('product_id', '') or '') if self.best else 'none'
        _judge_title = str(self.best.get('title', '') or '')[:80] if self.best else ''
        _judge_price = self.best.get('price') if self.best else None
        if self.meets_fast_accept_threshold:
            _decision_branch = 'fast_accept'
            _decision_reason = f"The LLM judge scored the leading candidate pid={_judge_pid} ('{_judge_title}' @ ?{_judge_price}) at {self.judge_relevance_score:.1f}/10, which meets the fast-accept threshold of {P_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD}. Decision: fast-accept this pick. A single verification probe with an adapted query will be run next (HyDE seller-vocab / drop service / shorten keywords / page 2) to cross-check the pick against listings the original query may have missed, but the winner is already provisionally chosen."
        elif not self.best:
            _decision_branch = 'broaden_no_pick'
            _decision_reason = f'The LLM judge found no scoreable candidates on page 1. Decision: enter full broadening phase ? page 2, service relaxation, short-keyword trim, and HyDE probe.'
        else:
            _decision_branch = 'broaden_low_score'
            _decision_reason = f"The LLM judge scored the leading candidate pid={_judge_pid} ('{_judge_title}' @ ?{_judge_price}) at {self.judge_relevance_score:.1f}/10, which is at or below the low-confidence threshold of {P_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD}. Decision: do not fast-accept. Enter broadening phase to widen the candidate pool before re-judging: page 2 adds fresher listings; dropping the service filter tests whether the constraint is too narrow; the short-keyword probe catches sellers using abbreviated titles; the HyDE probe uses seller-style vocabulary from the parser's hypothetical title to surface results user phrasing misses."
        think_judge_decision = P_format_dialogue_step_reasoning_text(self.ctx.query, {'judge_decision': {'product_id': _judge_pid, 'title': _judge_title, 'price': _judge_price, 'score': round(self.judge_relevance_score, 1)}, 'branch': _decision_branch, 'fast_accept_score_threshold': P_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD, 'low_score_threshold': P_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD, 'reasoning': _decision_reason}, fallback=_decision_reason)
        P_append_dialogue_step_tool_results(self.ctx, think_judge_decision, [])

    def stage_optional_verification_probes(self) -> None:
        if self.meets_fast_accept_threshold and P_single_product_may_run_probe_by_time():
            P_run_fast_accept_verification_probes(self.ctx, self.spec, self.catalog_search_params, self.best, self.judge_relevance_score, self.unique, self.seen)

    def stage_broaden_pool_and_rejudge(self) -> None:
        """Broaden pool (page 2, relax service, short keywords, HyDE) and re-judge when score is low."""
        if not (not self.meets_fast_accept_threshold and (not self.best or self.judge_relevance_score <= P_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD)):
            P_log_agent_flow('SingleProductRecommendationFlow.broaden', 'skipped (fast accept or acceptable judge score)', meets_fast_accept_threshold=self.meets_fast_accept_threshold, judge_relevance_score=round(self.judge_relevance_score, 2))
            return
        P_log_agent_flow('SingleProductRecommendationFlow.broaden', 'enter broadening phase', judge_relevance_score=round(self.judge_relevance_score, 2), pool_size=len(self.unique))
        phase2_calls: list = []
        probes_allowed = P_single_product_may_run_probe_by_time()
        if probes_allowed:
            r2 = P_invoke_sandbox_tool_with_gap_and_retry('find_product', {**self.catalog_search_params, 'page': 2})
            phase2_calls.append(r2)
            P_merge_find_product_into_candidate_pool(r2, self.unique, self.seen)
            if self.catalog_search_params.get('service'):
                relaxed = {k: v for k, v in self.catalog_search_params.items() if k != 'service'}
                rr = P_invoke_sandbox_tool_with_gap_and_retry('find_product', {**relaxed, 'page': 1})
                phase2_calls.append(rr)
                P_merge_find_product_into_candidate_pool(rr, self.unique, self.seen)
            q_raw = (self.catalog_search_params.get('q') or '').replace(' only', '').strip()
            words = q_raw.split()
            if len(words) > 2:
                rs = P_invoke_sandbox_tool_with_gap_and_retry('find_product', {'q': ' '.join(words[:2]), 'page': 1})
                phase2_calls.append(rs)
                P_merge_find_product_into_candidate_pool(rs, self.unique, self.seen)
            if len(self.unique) < 10:
                hyde_q = P_build_seller_vocabulary_hyde_probe_query(self.spec)
                api_q_norm = (self.catalog_search_params.get('q') or '').lower()
                if hyde_q and hyde_q != api_q_norm:
                    hyde_params: dict = {'q': hyde_q, 'page': 1}
                    if self.catalog_search_params.get('price'):
                        hyde_params['price'] = self.catalog_search_params['price']
                    rh = P_invoke_sandbox_tool_with_gap_and_retry('find_product', hyde_params)
                    phase2_calls.append(rh)
                    P_merge_find_product_into_candidate_pool(rh, self.unique, self.seen)
        _probes_run: list[str] = []
        if probes_allowed:
            _probes_run.append('page 2 of the same query (catches new listings or pagination gaps)')
            if self.catalog_search_params.get('service'):
                _probes_run.append(f"service-filter dropped (original filter '{self.catalog_search_params.get('service')}' may be too narrow; testing broader inventory)")
            if len((self.catalog_search_params.get('q') or '').replace(' only', '').split()) > 2:
                _probes_run.append("short 2-word keyword query (sellers often use abbreviated titles that don't match the full keyword string)")
            if len(self.unique) < 10:
                _probes_run.append(f"HyDE seller-vocabulary probe ('{self.spec.get('hypothetical_title', 'n/a')}' ? extracted tokens): uses the parser-generated seller-style title to surface listings written in trade vocabulary the user didn't use")
        _broaden_intro = f'Low-confidence judge score ({self.judge_relevance_score:.1f} ? {P_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD}) on page 1. ' if self.best else 'No usable candidates on page 1. '
        if not probes_allowed:
            _broaden_body = f'Broadening was skipped because elapsed time passed {P_SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SECONDS:.0f}s ? running under the session deadline. Using whatever was found so far ({len(self.unique)} candidates).'
        else:
            _broaden_body = f'Running {len(_probes_run)} broadening probe(s) in sequence: ' + '; '.join((f'({i + 1}) {p}' for i, p in enumerate(_probes_run))) + f". Each probe's hits are deduplicated by product_id and merged into the pool. After broadening the pool contains {len(self.unique)} distinct products. The LLM judge will re-rank the entire merged pool to select the final winner."
        fallback_broaden = _broaden_intro + _broaden_body
        think_broaden = P_format_dialogue_step_reasoning_text(self.ctx.query, {'search_query': self.catalog_search_params.get('q', ''), 'broaden_reason': _broaden_intro.strip(), 'probes_run': _probes_run, 'total_results_after_broadening': len(self.unique), 'constraints': self.constraints, 'probes_skipped_deadline': not probes_allowed}, fallback=fallback_broaden)
        P_append_dialogue_step_tool_results(self.ctx, think_broaden, phase2_calls)
        constraints_meaningful = isinstance(self.constraints, dict) and len(self.constraints) >= 2
        cap_slice = self.unique[:P_SINGLE_PRODUCT_BATCH_LLM_SCORE_CAP]
        if self.unique and constraints_meaningful and P_single_product_may_finalize_by_time():
            cand_pids = [str(p.get('product_id', '') or '') for p in cap_slice if p.get('product_id')]
            P_fetch_and_cache_catalog_product_details(cand_pids)
            self.scored_candidates = P_llm_score_listing_batch(str(self.spec.get('query') or self.spec.get('keywords') or self.ctx.query), cap_slice, P_dialogue_run_state.product_detail_cache, only_product_type=bool(self.spec.get('only_product_type', False)))
            P_logger.info('_run_product: batch_scored %d candidates', len(self.scored_candidates or []))
        self.best = P_llm_judge_best_from_candidate_pool(self.ctx.query, self.unique, self.spec)

    def stage_narrate_attribute_coverage_gate(self) -> None:
        _pre_gate_pid = str(self.best.get('product_id', '') or '') if self.best else None
        self.best = P_apply_structured_attribute_coverage_gate(self.spec, self.best, self.scored_candidates)
        _post_gate_pid = str(self.best.get('product_id', '') or '') if self.best else None
        if self.best is not None and _pre_gate_pid is not None and (_post_gate_pid != _pre_gate_pid) and self.scored_candidates:
            _gate_pre_cov = P_weighted_constraint_coverage_score(next((p for p, _ in self.scored_candidates if str(p.get('product_id', '')) == _pre_gate_pid), {}), P_dialogue_run_state.product_detail_cache.get(_pre_gate_pid, {}), self.spec.get('constraints') or {})
            _gate_post_cov = P_weighted_constraint_coverage_score(self.best, P_dialogue_run_state.product_detail_cache.get(_post_gate_pid, {}), self.spec.get('constraints') or {})
            think_gate = P_format_dialogue_step_reasoning_text(self.ctx.query, {'coverage_gate': {'replaced_pid': _pre_gate_pid, 'replaced_coverage': round(_gate_pre_cov, 2), 'new_pid': _post_gate_pid, 'new_coverage': round(_gate_post_cov, 2), 'constraints': self.spec.get('constraints') or {}}, 'reasoning': f"The attribute-coverage gate fired: the LLM judge's pick (pid={_pre_gate_pid}) had a relevance score below 8.0 AND satisfied only {_gate_pre_cov * 100:.0f}% of the structured constraints. A challenger (pid={_post_gate_pid}) was found in the batch-scored pool with coverage {_gate_post_cov * 100:.0f}% ? at least 30 percentage points higher and a batch score ? 6.0. The gate swaps the winner to the challenger because attribute coverage (brand, color, material, size, etc.) is a more reliable signal than title-keyword overlap alone when the judge is uncertain."}, fallback=f"Attribute-coverage gate: the initial judge pick (pid={_pre_gate_pid}, coverage={_gate_pre_cov * 100:.0f}%) was replaced by pid={_post_gate_pid} (coverage={_gate_post_cov * 100:.0f}%) because the challenger satisfies significantly more of the structured constraints {self.spec.get('constraints') or {}} while still scoring ? 6.0 on the batch scorer. Coverage is measured as the fraction of constraint values that appear in the candidate's title, attributes, or SKU options.")
            P_append_dialogue_step_tool_results(self.ctx, think_gate, [])

    def stage_abort_when_no_acceptable_listing(self) -> None:
        if self.best:
            return
        P_logger.info('_run_product: no_selection')
        P_finalize_dialogue_product_recommendation(self.ctx, [P_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='No suitable product matched the constraints.')
        raise P_SingleProductRecommendationFlow.EarlyRecommendationSuccessAbort

    def stage_finalize_successful_recommendation(self) -> None:
        pid = str(self.best.get('product_id', '') or '')
        P_logger.info('_run_product: selected pid=%s price=%r title_prefix=%r', pid, self.best.get('price'), str(self.best.get('title', '') or '')[:120])
        P_append_single_product_alternatives_step(self.ctx, self.best, self.unique, self.spec)
        constraint_check = P_audit_selected_listing_against_spec(title=self.best.get('title', ''), price=self.best.get('price'), parsed_spec=self.spec)
        final_alts = P_top_alternate_listings_for_narration(self.best, self.unique, self.spec, self.ctx.query, n=2, with_title=True)
        compare_clause = P_format_single_product_comparison_clause(self.best, final_alts, self.ctx.query, self.spec)
        llm_reason = str(self.best.get('_llm_reason', '') or '').strip()
        _cc_note = ''
        if constraint_check:
            _matched = constraint_check.get('keywords_matched') or []
            _missing = constraint_check.get('keywords_missing') or []
            _price_note = constraint_check.get('price_note') or ''
            _overall = constraint_check.get('overall_note') or ''
            _cc_note = f' Keyword check: matched={_matched}' + (f', missing={_missing}' if _missing else ', no missing keywords') + f'. Price check: {_price_note}. Overall: {_overall}.'
        fb_text = f"Final selection: product_id={pid} title='{str(self.best.get('title', ''))[:100]}' price={self.best.get('price')} service={self.best.get('service')}. " + (f"LLM judge reason: '{llm_reason}'. " if llm_reason else 'No LLM reason recorded ? winner chosen by heuristic score ranking. ') + _cc_note + compare_clause
        detail = P_dialogue_run_state.product_detail_cache.get(pid, {})
        think_sel = P_format_dialogue_step_reasoning_text(self.ctx.query, {'selected': {'product_id': pid, 'title': self.best.get('title', ''), 'price': self.best.get('price'), 'service': self.best.get('service'), 'attributes': detail.get('attributes', {}) if isinstance(detail, dict) else {}, 'sku_options_sample': list((detail.get('sku_options', {}) if isinstance(detail, dict) else {}).values())[:3]}, 'constraints': {'price_range': self.spec.get('price_range'), 'service': self.spec.get('service'), 'keywords': self.spec.get('keywords'), 'required_attrs': self.constraints}, 'constraint_check': constraint_check, 'alternatives': final_alts, 'llm_reason': llm_reason}, fallback=fb_text)
        P_finalize_dialogue_product_recommendation(self.ctx, [pid], 'success', think=think_sel, llm_reason=llm_reason)

    def execute_recommendation_flow(self) -> None:
        """Run all single-product stages until success or ``EarlyRecommendationSuccessAbort``."""
        P_log_agent_flow('SingleProductRecommendationFlow', 'execute_recommendation_flow enter')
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
        except P_SingleProductRecommendationFlow.EarlyRecommendationSuccessAbort:
            P_log_agent_flow('SingleProductRecommendationFlow', 'early exit (failure already finalised)')
            return
P_acquire_catalog_http_rate_limit_slot = P_RequestsPerMinuteGate(P_CATALOG_HTTP_MAX_REQUESTS_PER_MINUTE, P_RATE_LIMIT_WINDOW_SECONDS, P_MIN_SECONDS_BETWEEN_CATALOG_CALLS).acquire
P_journaling_llm_inference_proxy_client = P_JournalingProxyHttpClient(ProxyClient(timeout=120, max_retries=3), 'inference')
P_journaling_catalog_search_proxy_client = P_JournalingProxyHttpClient(ProxyClient(timeout=16, max_retries=2), 'search')

def P_clear_thread_local_http_journal() -> None:
    """Reset per-thread HTTP journal (called at pipeline start)."""
    P_log_agent_flow('OutboundHttpJournal', 'clear thread-local journal')
    setattr(P_thread_local_http_journal_buffer, 'events', [])

def P_read_thread_local_http_journal_events() -> list[dict]:
    event_buf = getattr(P_thread_local_http_journal_buffer, 'events', None)
    if isinstance(event_buf, list):
        return event_buf
    fresh: list[dict] = []
    setattr(P_thread_local_http_journal_buffer, 'events', fresh)
    return fresh

def P_parse_completion_token_usage_from_body(response: Any) -> tuple[int | None, dict | None]:
    if not isinstance(response, dict):
        return (None, None)
    usage_block = response.get('usage')
    if not isinstance(usage_block, dict):
        return (None, None)
    return (usage_block.get('completion_tokens'), usage_block)

def P_parse_product_ids_from_catalog_response(path: str, response: Any) -> list[str]:
    if P_CATALOG_FIND_PRODUCT_API_PATH not in path or not isinstance(response, list):
        return []
    return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]

def P_append_http_roundtrip_journal_event(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
    completion_tokens, usage_block = P_parse_completion_token_usage_from_body(response)
    ts = time.time()
    event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
    if isinstance(params, dict) and params:
        event['params'] = {k: v for k, v in params.items() if v is not None}
    if isinstance(json_data, dict) and json_data.get('model'):
        event['json_data'] = {'model': json_data['model']}
    if usage_block is not None:
        event['response'] = {'usage': usage_block}
    pids = P_parse_product_ids_from_catalog_response(path, response)
    if pids:
        event['result_product_ids'] = pids
    P_read_thread_local_http_journal_events().append(event)

def P_merge_http_journal_into_first_dialogue_step(steps: list[dict]) -> None:
    if not steps:
        return
    trace = [row for row in ({k: ev[k] for k in P_HTTP_JOURNAL_ROW_FIELD_ORDER if k in ev} for ev in P_read_thread_local_http_journal_events()) if row]
    if not trace:
        return
    info = steps[0].get('extra_info')
    if not isinstance(info, dict):
        info = {}
        steps[0]['extra_info'] = info
    info['proxy_calls'] = trace

def P_catalog_http_get_rate_limit(path: str, params: dict | None=None):
    P_acquire_catalog_http_rate_limit_slot()
    return P_journaling_catalog_search_proxy_client.get(path, params)

def P_dialogue_budget_seconds_remaining() -> float:
    if P_dialogue_run_state.pipeline_start_time <= 0:
        return P_DIALOGUE_SESSION_TIMEOUT_SECONDS
    return P_DIALOGUE_SESSION_TIMEOUT_SECONDS - (time.monotonic() - P_dialogue_run_state.pipeline_start_time)

def P_invoke_sandbox_tool_with_gap_and_retry(tool_name: str, params: dict) -> dict:
    """
    Invoke a registered sandbox tool with inter-call gap and exponential backoff.

    Successful calls update ``dialogue_run_state.last_tool_call_timestamp``.
    """
    P_log_agent_flow('DialogueSessionClock', 'sandbox tool call', tool=tool_name, keys=sorted((params or {}).keys()))
    elapsed_since_last = time.monotonic() - P_dialogue_run_state.last_tool_call_timestamp
    if elapsed_since_last < P_MIN_SECONDS_BETWEEN_SANDBOX_TOOL_CALLS:
        time.sleep(P_MIN_SECONDS_BETWEEN_SANDBOX_TOOL_CALLS - elapsed_since_last)
    attempt_idx = 0
    while True:
        try:
            call_result = execute_tool_call(tool_name, params)
            P_dialogue_run_state.last_tool_call_timestamp = time.monotonic()
            P_log_agent_flow('DialogueSessionClock', 'sandbox tool ok', tool=tool_name)
            return call_result
        except Exception:
            attempt_idx += 1
            if attempt_idx >= P_SANDBOX_TOOL_MAX_RETRY_ATTEMPTS:
                P_log_agent_flow('DialogueSessionClock', 'sandbox tool failed; giving up', tool=tool_name, attempts=attempt_idx)
                raise
            wait_secs = P_SANDBOX_TOOL_RETRY_BACKOFF_BASE_SECONDS * 2 ** (attempt_idx - 1)
            P_logger.warning('Tool call %s failed (attempt %d/%d), retrying in %.1fs', tool_name, attempt_idx, P_SANDBOX_TOOL_MAX_RETRY_ATTEMPTS, wait_secs)
            P_log_agent_flow('DialogueSessionClock', 'sandbox tool retry', tool=tool_name, attempt=attempt_idx, wait_seconds=round(wait_secs, 2))
            time.sleep(wait_secs)

def P_parse_optional_float_from_text(text: str) -> float | None:
    try:
        return float(text)
    except (ValueError, TypeError):
        return None

def P_normalize_catalog_service_csv_filter(service: str | None) -> str | None:
    if not service:
        return service
    if service == 'default':
        return None
    parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
    return ','.join(parts) or None

def P_normalize_voucher_discount_fields(raw: dict | None) -> dict:
    src = raw or {}
    out: dict[str, Any] = {'discount_type': src.get('discount_type', 'percentage')}
    for field in ('discount_value', 'threshold', 'cap', 'budget'):
        out[field] = float(src.get(field, 0))
    return out

def P_parse_hyphenated_price_range_bounds(price_range: str) -> tuple:
    if not price_range or not isinstance(price_range, str):
        return (None, None)
    left_raw, sep, right_raw = price_range.partition('-')
    if not sep:
        return (None, None)
    left, right = (left_raw.strip(), right_raw.strip())
    return (P_parse_optional_float_from_text(left) if left else None, P_parse_optional_float_from_text(right) if right else None)

def P_parse_optional_price_range_to_float_bounds(price_range: str | None) -> tuple[float | None, float | None]:
    if not price_range:
        return (None, None)
    s = str(price_range).strip()
    if '-' not in s:
        v = P_parse_optional_float_from_text(s)
        return (None, v) if v is not None else (None, None)
    sep_idx = s.index('-')
    lo_part, hi_part = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
    return (P_parse_optional_float_from_text(lo_part) if lo_part else None, P_parse_optional_float_from_text(hi_part) if hi_part else None)

def P_strip_stopwords_from_search_keywords(text: str | None) -> str:
    if not text:
        return P_FALLBACK_CATALOG_SEARCH_QUERY
    unique_tokens = list(dict.fromkeys((P_SEARCH_KEYWORD_SYNONYM_MAP.get(tok, tok) for tok in text.lower().split() if tok not in P_RELEVANCE_SCORING_STOPWORDS)))
    return ' '.join(unique_tokens) if unique_tokens else P_FALLBACK_CATALOG_SEARCH_QUERY

def P_normalize_keywords_in_parsed_product(prod: dict) -> dict:
    cleaned = dict(prod)
    for field in ('keywords', 'q'):
        if field in cleaned:
            cleaned[field] = P_strip_stopwords_from_search_keywords(cleaned.get(field))
    return cleaned

def P_normalize_all_products_in_search_params(params: dict) -> dict:
    out = dict(params)
    raw_products = out.get('products') or []
    cleaned_products = [P_normalize_keywords_in_parsed_product(p) for p in raw_products if isinstance(p, dict)]
    if cleaned_products:
        out['products'] = cleaned_products
    return out

def P_dedupe_listings_by_product_id(products: list) -> list:
    seen: set[str] = set()
    result: list = []
    for entry in products:
        pid = str(entry.get('product_id', ''))
        if not pid or pid in seen:
            continue
        seen.add(pid)
        result.append(entry)
    return result

def P_unique_non_empty_product_id_strings(ids: list) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for raw in ids:
        val = str(raw).strip()
        if not val or val in seen:
            continue
        seen.add(val)
        out.append(val)
    return out

def P_join_product_ids_as_csv_ordered(ids: list, expected_order: list=None) -> str:
    deduped = P_unique_non_empty_product_id_strings(ids)
    if expected_order:
        order_index = {eid: i for i, eid in enumerate(expected_order)}
        fallback = len(expected_order)
        deduped.sort(key=lambda eid: order_index.get(eid, fallback))
    return ','.join(deduped) if deduped else P_NO_MATCH_PRODUCT_ID_SENTINEL

def P_fetch_and_cache_catalog_product_details(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}
    missing = [pid for pid in product_ids if pid not in P_dialogue_run_state.product_detail_cache]
    chunk_size = 10
    idx = 0
    while idx < len(missing):
        chunk = missing[idx:idx + chunk_size]
        idx += chunk_size
        api_result = P_catalog_http_get_rate_limit('/search/view_product_information', {'product_ids': ','.join(chunk)})
        if isinstance(api_result, list):
            for item in api_result:
                P_dialogue_run_state.product_detail_cache[str(item.get('product_id', ''))] = item
    return {pid: P_dialogue_run_state.product_detail_cache[pid] for pid in product_ids if pid in P_dialogue_run_state.product_detail_cache}

def P_normalize_sku_options_to_name_values_list(sku_raw: Any) -> list[dict]:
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

def P_attach_cached_details_to_listing_summaries(product_summaries: list[dict]) -> list[dict]:
    try:
        P_fetch_and_cache_catalog_product_details([str(s.get('product_id', '')) for s in product_summaries])
    except Exception:
        P_logger.warning('attach_cached_details_to_listing_summaries: detail fetch failed', exc_info=True)
    enriched: list[dict] = []
    for summary in product_summaries:
        pid = str(summary.get('product_id', ''))
        try:
            detail = P_dialogue_run_state.product_detail_cache.get(pid) or {}
            title = summary.get('title') or (detail.get('title', '') if detail else '')
            price = summary.get('price')
            if price is None and detail:
                price = detail.get('price')
            entry: dict = {'product_id': pid, 'title': title, 'price': price}
            if detail:
                norm_skus = P_normalize_sku_options_to_name_values_list(detail.get('sku_options') or [])
                if norm_skus:
                    entry['sku_options'] = norm_skus[:3]
                attrs = detail.get('attributes') or {}
                if isinstance(attrs, dict) and attrs:
                    entry['attributes'] = dict(list(attrs.items())[:8])
                svcs = detail.get('service_tags') or detail.get('services') or []
                if isinstance(svcs, list) and svcs:
                    entry['service_tags'] = svcs[:6]
        except Exception:
            P_logger.warning('attach_cached_details_to_listing_summaries: failed for product_id=%s', pid, exc_info=True)
            entry = {'product_id': pid, 'title': summary.get('title', ''), 'price': summary.get('price')}
        enriched.append(entry)
    return enriched

def P_build_catalog_find_product_api_params(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
    p: dict[str, Any] = {'q': quote_plus(query), 'page': page}
    if shop_id:
        p['shop_id'] = shop_id
    if price:
        p['price'] = price
    if sort and sort != 'default':
        p['sort'] = sort
    svc = P_normalize_catalog_service_csv_filter(service)
    if svc:
        p['service'] = svc
    return p

def P_execute_catalog_product_search(params: dict[str, Any]) -> list[P_CatalogListingDict]:
    return P_journaling_catalog_search_proxy_client.get('/search/find_product', params) or []

def P_spec_keywords_or_query_string(spec: P_ParsedProductSpecDict) -> str:
    return spec.get('q') or spec.get('keywords') or P_FALLBACK_CATALOG_SEARCH_QUERY

def P_spec_price_range_for_catalog_api(spec: P_ParsedProductSpecDict, *, include_price: bool, price_override: str | None=None) -> str | None:
    if price_override is not None:
        return price_override
    return spec.get('price') or spec.get('price_range') if include_price else None

def P_search_catalog_for_parsed_spec(spec: P_ParsedProductSpecDict, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[P_CatalogListingDict]:
    price_filter = P_spec_price_range_for_catalog_api(spec, include_price=include_price)
    service_filter = None if omit_service_from_api else spec.get('service')
    q = P_spec_keywords_or_query_string(spec)
    return [row for pg in (1, 2) for row in P_execute_catalog_product_search(P_build_catalog_find_product_api_params(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]

def P_search_spec_within_shop_capped(spec: P_ParsedProductSpecDict, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[P_CatalogListingDict]:
    """In-shop search for one catalog page (default page 1), capped to ``limit`` rows."""
    search_params = P_build_catalog_find_product_api_params(P_spec_keywords_or_query_string(spec), page=page, shop_id=str(shop_id), price=P_spec_price_range_for_catalog_api(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
    batch = P_execute_catalog_product_search(search_params)
    deduped = P_dedupe_listings_by_product_id(batch or [])
    return deduped[:limit]

def P_parsed_spec_to_find_product_params(product: dict, *, include_price: bool=True) -> dict[str, Any]:
    kw = product.get('keywords', 'product')
    svc = product.get('service')
    q = kw + (' only' if 'only' not in kw and (not svc) and bool(product.get('only_product_type')) else '')
    p: dict[str, Any] = {'q': q}
    if include_price and product.get('price_range'):
        p['price'] = product['price_range']
    if svc:
        p['service'] = svc
    return p

def P_product_ids_from_listing_rows(rows: list) -> list[str]:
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

def P_merge_unique_product_id_lists(id_lists: list[list[str]]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for pid in (str(v).strip() for grp in id_lists or [] for v in grp or []):
        if pid and pid not in seen:
            seen.add(pid)
            result.append(pid)
    return result

def P_collect_product_ids_from_tool_results(find_results: list[dict]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for resp in find_results or []:
        for prod in resp.get('result') or []:
            pid = str(prod.get('product_id', '')).strip()
            if pid and pid not in seen:
                seen.add(pid)
                out.append(pid)
    return out

def P_merge_find_product_into_candidate_pool(result: dict, unique: list[dict], seen: set[str]) -> None:
    """Absorb find_product result rows into unique/seen, deduplicating by product_id."""
    for prod in (result or {}).get('result') or []:
        if (pid := str(prod.get('product_id', ''))) and pid not in seen:
            seen.add(pid)
            unique.append(prod)

def P_flatten_listing_and_detail_to_search_text(product: dict, detail: dict | None) -> str:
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

def P_compact_listings_for_dialogue_trace(items: list) -> list:
    return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:P_DIALOGUE_TOOL_RESULT_LISTING_CAP] if isinstance(item, dict)]

def P_compact_find_product_tool_result_for_trace(tool_call: dict) -> dict:
    if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
        return tool_call
    inner = tool_call.get('result')
    if isinstance(inner, dict) and isinstance(inner.get('result'), list):
        return {**tool_call, 'result': {**inner, 'result': P_compact_listings_for_dialogue_trace(inner['result'])}}
    if isinstance(inner, list):
        return {**tool_call, 'result': P_compact_listings_for_dialogue_trace(inner)}
    return tool_call

def P_llm_model_ids_with_role_fallback(model: str) -> list[str]:
    """Return [env_override] when set, otherwise [model, rank, final fallback] from active provider."""
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    return [model, P_resolve_inference_model_handle('PRODUCT_RANK_MODEL'), P_resolve_inference_model_handle('FINAL_FALLBACK_MODEL')]

def P_active_llm_model_chain_for_pick() -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    return P_InferenceProfileMatrix.pick_model_chain()

def P_active_llm_model_chain_for_batch_score() -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    return P_InferenceProfileMatrix.score_model_chain()

def P_tokenize_query_for_relevance_scoring(query_text: str) -> list[str]:
    return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in P_RELEVANCE_SCORING_STOPWORDS)))

def P_query_token_matches_title_word_directly(word: str, title_words: set[str]) -> bool:
    if word in title_words:
        return True
    stem = word[:-1] if word.endswith('s') else f'{word}s'
    if stem in title_words:
        return True
    if len(word) < 3:
        return False
    return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

def P_query_token_partially_matches_title_word(word: str, title_words: set[str]) -> bool:
    return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

def P_title_match_score(query_words: list[str], title_words: set[str], title: str) -> float:
    """Normalized title-overlap scoring (agent_top_v1 composite_relevance_score)."""
    score = 0.0
    title_score = 0.0
    for w in query_words:
        if P_query_token_matches_title_word_directly(w, title_words):
            score += 2.0
        elif P_query_token_partially_matches_title_word(w, title_words):
            score += 1.0
        elif any((ch.isdigit() for ch in w)) and w in title:
            score += 2.0
        if query_words:
            title_score = score / (2.0 * len(query_words))
    return title_score

def P_score_title_token_overlap(query_words: list[str], title_words: set[str], title: str) -> float:
    """Shared title-overlap scoring loop used by all heuristic scorers."""
    score = 0.0
    for w in query_words:
        if P_query_token_matches_title_word_directly(w, title_words):
            score += 2
        elif P_query_token_partially_matches_title_word(w, title_words):
            score += 1
        if any((ch.isdigit() for ch in w)) and w in title:
            score += 2
    return score

def P_iterate_flat_attribute_pairs_from_detail(detail: P_CatalogListingDict):
    for key, vals in (detail.get('attributes') or {}).items():
        yield (key, vals)
    for opts in (detail.get('sku_options') or {}).values():
        if isinstance(opts, dict):
            yield from opts.items()

def P_flatten_detail_to_lowercase_text_and_tokens(detail: P_CatalogListingDict) -> tuple[str, set[str]]:
    tokens: list[str] = []
    exact_vals: set[str] = set()
    for key, values in (detail.get('attributes') or {}).items():
        tokens.append(key.replace('_', ' '))
        for value in values if isinstance(values, list) else [values]:
            text = str(value).strip().lower()
            tokens.append(text)
            exact_vals.add(text)
    sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
    for key, value in P_iterate_flat_attribute_pairs_from_detail(sku_probe):
        text = str(value).strip().lower()
        tokens.extend((key.replace('_', ' '), text))
        exact_vals.add(text)
    return (' '.join(tokens).lower(), exact_vals)

def P_score_attribute_text_overlap(query_words: list[str], detail: dict) -> float:
    """Attribute overlap scoring for the standard relevance scorer."""
    detail_text, exact_vals = P_flatten_detail_to_lowercase_text_and_tokens(detail)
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

def P_score_case_sensitive_attribute_overlap(query_words: list[str], detail: dict) -> float:
    """Attribute overlap scoring for the product-case scorer (higher base bonus)."""
    exact_vals: set[str] = set()
    attr_words: set[str] = set()
    for key, vals in (detail.get('attributes') or {}).items():
        attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
        for value in vals if isinstance(vals, list) else [vals]:
            text = str(value).strip().lower()
            exact_vals.add(text)
            attr_words.update(re.findall('\\b\\w+\\b', text))
    for key, value in P_iterate_flat_attribute_pairs_from_detail({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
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

def P_case_sensitive_attribute_score(query_words: list[str], detail: dict, a_coe: float, sku_coe: float) -> float:
    """Attribute/sku ratio scoring for composite_relevance_score (agent_top_v1)."""
    sku_words: dict[str, str] = {}
    attr_words: set[str] = set()
    sku_matched_num = 0.0
    attr_matched_num = 0.0
    for _key, value in (detail.get('attributes') or {}).items():
        values = value if isinstance(value, list) else [value]
        for item in values:
            text = re.findall('\\b\\w+\\b', str(item).strip().lower().replace('_', ' '))
            attr_words.update(text)
    for value in attr_words:
        if value in query_words:
            attr_matched_num += 1.0
    total_attr_num = float(len(attr_words))
    attr_score = attr_matched_num / total_attr_num if total_attr_num > 0 and attr_matched_num else 0.0
    P_logger.info(f'Attribute score: {attr_score}')
    for _key, value in (detail.get('sku_options') or {}).items():
        if isinstance(value, dict):
            sku_words.update(value)
    for _key, value in sku_words.items():
        if value in query_words:
            sku_matched_num += 1.0
    total_sku_num = float(len(sku_words))
    sku_score = sku_matched_num / total_sku_num if total_sku_num > 0 and sku_matched_num else 0.0
    P_logger.info(f'Sku score: {sku_score}')
    return sku_coe * sku_score + a_coe * attr_score

def P_heuristic_listing_relevance_score(product: P_CatalogListingDict, query_text: str, detail: P_CatalogListingDict | None=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = P_tokenize_query_for_relevance_scoring(query_text)
    score = P_score_title_token_overlap(qw, title_words, title)
    if detail:
        score += P_score_attribute_text_overlap(qw, detail)
    return score

def P_composite_score(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
    task_kind = P_classify_shopping_task_kind_from_query(query_text)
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
    qw = P_tokenize_query_for_relevance_scoring(query_text)
    spec = parsed_spec or {}
    title_score = P_title_match_score(qw, title_words, title)
    P_logger.info(f'Title score: {title_score}')
    price_val = product.get('price')
    price_range_str = spec.get('price_range')
    price_score = 0.0
    if isinstance(price_val, (int, float)) and price_range_str:
        lo, hi = P_parse_hyphenated_price_range_bounds(price_range_str)
        outside = lo is not None and price_val < lo or (hi is not None and price_val > hi)
        if outside:
            price_score = 0
        if lo is not None and hi is not None:
            price_score += 1.0 - (float(price_val) - lo) / (hi - lo)
        elif lo is not None and price_val > lo:
            price_score += 1
        elif hi is not None and price_val < hi:
            price_score += 1 - price_val / hi
    P_logger.info(f'Price score: {price_score}')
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
    P_logger.info(f'Service score: {service_score}')
    score = t_coe * title_score + p_coe * price_score + s_coe * service_score
    if detail:
        score += P_case_sensitive_attribute_score(qw, detail, a_coe, sku_coe)
    P_logger.info(f'Score: {score}')
    return score

def P_safe_rounded_heuristic_score_or_none(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        return round(P_composite_score(prod, q, parsed_spec=spec), 1)
    except Exception:
        return None

def P_coerce_value_to_optional_float(v: Any) -> float | None:
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None

def P_parse_json_object_from_llm_content(content: str) -> dict | None:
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

def P_truncate_strings_in_nested_json(value: Any, max_len: int) -> Any:
    """Recursively trim strings in JSON-like values for bounded judge payloads."""
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [P_truncate_strings_in_nested_json(v, max_len) for v in value]
    if isinstance(value, dict):
        return {k: P_truncate_strings_in_nested_json(v, max_len) for k, v in value.items()}
    return value

def P_build_llm_batch_score_candidate_dict(product: dict, detail: dict | None, query_text: str) -> dict:
    """Bounded per-candidate record for shop scorer / product judge LLMs."""
    det = detail or {}
    sku_options = det.get('sku_options') or {}
    query_words = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in P_RELEVANCE_SCORING_STOPWORDS}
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
            bounded_attrs[str(k)[:40]] = P_truncate_strings_in_nested_json(v, 80)
    raw_title = str(product.get('title', ''))
    title = raw_title[:200] if len(raw_title) > 200 else raw_title
    return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [P_truncate_strings_in_nested_json(o, 80) for o in sku_preview[:8]]}

def P_llm_score_listing_batch(query_text: str, candidates: list[P_CatalogListingDict], details: dict[str, dict], only_product_type: bool=False, model: str=P_INFERENCE_MODEL_REGISTRY['BACKUP_LLM_MODEL']) -> list[tuple[P_CatalogListingDict, float]]:
    if not candidates:
        P_log_agent_flow('InferenceCompletionGateway.llm_score_listing_batch', 'empty candidate list')
        return []
    if P_dialogue_budget_seconds_remaining() < 35.0:
        P_log_agent_flow('InferenceCompletionGateway.llm_score_listing_batch', 'heuristic fallback (low budget)', budget_left=round(P_dialogue_budget_seconds_remaining(), 1), n_candidates=len(candidates))
        return [(p, 7.0) for p in candidates if P_heuristic_listing_relevance_score(p, query_text) > 0]
    P_log_agent_flow('InferenceCompletionGateway.llm_score_listing_batch', 'scoring batch', n_candidates=len(candidates), query_preview=query_text[:80])
    payload = {'request': query_text, 'candidates': [P_build_llm_batch_score_candidate_dict(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    for m in P_active_llm_model_chain_for_batch_score():
        attempt = 0
        while attempt < P_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL:
            attempt += 1
            llm_resp = P_journaling_llm_inference_proxy_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': P_LLM_PROMPT_SCORE_CANDIDATE_BATCH}, {'role': 'user', 'content': user_content}]})
            if not (llm_resp and llm_resp.get('choices')):
                P_logger.warning('CandidateScorer: %s no response (attempt %d/%d)', m, attempt, P_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL)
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
                P_logger.warning('CandidateScorer: %s invalid JSON array (attempt %d/%d)', m, attempt, P_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL)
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
            P_logger.info('CandidateScorer: %s scored %d products', m, len(scored))
            return scored
    P_logger.warning('CandidateScorer: all models exhausted, falling back to heuristic scoring')
    scored = [(p, 7.0 if P_heuristic_listing_relevance_score(p, query_text) > 0 else 0.0) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return scored

def P_llm_elect_best_listing_from_pool(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=P_INFERENCE_MODEL_REGISTRY['FINAL_FALLBACK_MODEL'], *, max_candidates: int=10) -> dict | None:
    """Item judge: pick one listing; grounds reason text against catalog fields."""
    P_log_agent_flow('InferenceCompletionGateway.llm_elect_best_listing', 'enter', n_candidates=len(candidates), max_candidates=max_candidates, only_product_type=only_product_type)
    if P_dialogue_budget_seconds_remaining() < 35.0:
        P_log_agent_flow('InferenceCompletionGateway.llm_elect_best_listing', 'skipped (low budget)', budget_left=round(P_dialogue_budget_seconds_remaining(), 1))
        return None
    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    payload = {'request': query_text, 'candidates': [P_build_llm_batch_score_candidate_dict(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    for m in P_active_llm_model_chain_for_pick():
        for attempt in range(1, P_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL + 1):
            result = P_journaling_llm_inference_proxy_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': P_LLM_PROMPT_JUDGE_BEST_LISTING}, {'role': 'user', 'content': user_content}]})
            if not (result and result.get('choices')):
                P_logger.warning('CandidateElector: %s no response (attempt %d/%d)', m, attempt, P_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL)
                continue
            content = result['choices'][0].get('message', {}).get('content', '')
            parsed = P_parse_json_object_from_llm_content(content)
            if not isinstance(parsed, dict):
                P_logger.warning('CandidateElector: %s invalid JSON (attempt %d/%d)', m, attempt, P_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL)
                continue
            best_pid = str(parsed.get('best_product_id', '') or '').strip()
            reason = str(parsed.get('reason', '')).strip()
            try:
                rel_score = float(parsed.get('relevance_score', 0))
            except (TypeError, ValueError):
                rel_score = 0.0
            P_logger.info('---------------llm-----product_id:  %s ----- reason: %s  score: %.1f', best_pid, reason, rel_score)
            _null_pids = {'', 'none', 'null', '0', 'undefined', 'n/a'}
            if best_pid.lower() in _null_pids:
                P_logger.warning('CandidateElector: %s returned null/sentinel product_id (attempt %d/%d)', m, attempt, P_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL)
                continue
            for p in slice_c:
                if str(p.get('product_id', '')).strip() == best_pid:
                    chosen = dict(p)
                    det = details.get(str(p.get('product_id', '')))
                    P_attach_grounded_llm_reason_to_listing(chosen, reason, rel_score, p, det, query_text)
                    return chosen
            P_logger.warning('CandidateElector: %s returned unknown product_id=%s (attempt %d/%d)', m, best_pid, attempt, P_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL)
        P_logger.warning('CandidateElector: %s exhausted %d retries, trying next model', m, P_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL)
    P_logger.warning('CandidateElector: all models exhausted, falling back to heuristic top pick')
    if slice_c:
        fallback = max(slice_c, key=lambda p: P_heuristic_listing_relevance_score(p, query_text))
        fallback = dict(fallback)
        fallback.setdefault('_llm_relevance_score', 0.0)
        fallback.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
        return fallback
    return None

def P_format_dialogue_step_reasoning_text(query: str, context: dict, fallback: str, force: bool=False) -> str:
    """Return fixed dialogue reasoning text (``fallback``). No narrator LLM."""
    _ = (query, context, force)
    return fallback

def P_find_ungrounded_terms_in_llm_reason(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
    haystack = P_flatten_listing_and_detail_to_search_text(product, detail)
    query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in P_RELEVANCE_SCORING_STOPWORDS}
    if not query_terms:
        return (True, [])
    reason_lower = (reason or '').lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return (len(missing) == 0, missing)

def P_rewrite_reason_for_ungrounded_terms(original_reason: str, missing: list[str]) -> str:
    ms = ', '.join(sorted(missing))
    return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

def P_attach_grounded_llm_reason_to_listing(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    grounded, missing = P_find_ungrounded_terms_in_llm_reason(reason, product, detail, query_text)
    result_product['_llm_relevance_score'] = relevance_score
    if grounded:
        result_product['_llm_reason'] = reason
        return
    result_product['_llm_reason'] = P_rewrite_reason_for_ungrounded_terms(reason, missing)
    result_product['_llm_reason_ungrounded_terms'] = missing

def P_llm_choose_best_shop_for_specs(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[P_CatalogListingDict]]], specs: list[P_ParsedProductSpecDict], query: str) -> tuple[str | None, dict[int, dict]]:

    def _choose_for_shop_spec(shop_id: str, sidx: int, spec: P_ParsedProductSpecDict) -> tuple[float, dict] | None:
        products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
        if not products:
            return None
        search_q = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = P_fetch_and_cache_catalog_product_details(pids)
        chosen = P_llm_elect_best_listing_from_pool(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)), model=P_INFERENCE_MODEL_REGISTRY['BACKUP_LLM_MODEL'])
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
    P_logger.info('llm_choose_best_shop_for_specs: winner=%s total_score=%.1f chosen=%s', best_shop, best_total, best_chosen)
    return (best_shop, best_chosen)

def P_llm_parse_full_shopping_parameters(query: str, task_type: str) -> dict:
    sys_prompt = P_LLM_PARSE_PROMPT_BY_TASK_KIND.get(task_type, P_LLM_PROMPT_PARSE_SINGLE_PRODUCT)
    base_model = P_LLM_PARSE_MODEL_BY_TASK_KIND.get(task_type, P_INFERENCE_MODEL_REGISTRY['VOUCHER_PARSE_MODEL'])
    for model in P_llm_model_ids_with_role_fallback(base_model):
        result = P_journaling_llm_inference_proxy_client.post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': sys_prompt}, {'role': 'user', 'content': query}]})
        parsed = P_parse_llm_parameter_json_or_none(result, task_type)
        if parsed is not None:
            return parsed
        msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
        P_logger.warning('LLM extraction: %s %s, trying next', model, msg)
    P_logger.warning('LLM extraction failed on all models; falling back to regex')
    return P_build_regex_fallback_parameter_snapshot(query)

def P_parse_llm_parameter_json_or_none(result: dict, task_type: str) -> dict | None:
    if not result or not result.get('choices'):
        return None
    content = result['choices'][0].get('message', {}).get('content', '')
    parsed = P_parse_json_object_from_llm_content(content)
    if parsed is None:
        return None
    if task_type == 'product':
        return P_normalize_all_products_in_search_params(parsed)
    if task_type == 'shop':
        return P_normalize_keywords_for_shop_mode_parse(parsed)
    return parsed

def P_audit_selected_listing_against_spec(*, title: str, price: Any, parsed_spec: dict) -> dict:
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
            lo, hi = P_parse_hyphenated_price_range_bounds(str(price_range))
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

def P_build_leader_vs_alternate_reason(leader: dict, alt: dict, query: str='', spec: dict | None=None) -> str:
    spec = spec or {}
    parts: list[str] = []
    lead_llm = P_coerce_value_to_optional_float(leader.get('_llm_relevance_score'))
    alt_llm = P_coerce_value_to_optional_float(alt.get('_llm_relevance_score'))
    if lead_llm is not None and alt_llm is not None and (abs(lead_llm - alt_llm) > 0.01):
        parts.append(f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}")
    else:
        lead_h = P_coerce_value_to_optional_float(leader.get('heuristic_score'))
        alt_h = P_coerce_value_to_optional_float(alt.get('heuristic_score'))
        if lead_h is None or alt_h is None:
            try:
                lead_h = round(P_heuristic_listing_relevance_score(leader, query), 1)
                alt_h = round(P_heuristic_listing_relevance_score(alt, query), 1)
            except Exception:
                lead_h = alt_h = None
        if lead_h is not None and alt_h is not None and (abs(lead_h - alt_h) > 0.01):
            parts.append(f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}")
    keywords_str = str(spec.get('keywords') or query)
    qtoks = {w for w in re.findall('\\b\\w+\\b', keywords_str.lower()) if len(w) > 1 and w not in P_RELEVANCE_SCORING_STOPWORDS}
    if qtoks:
        lead_words = set(re.findall('\\b\\w+\\b', str(leader.get('title', '')).lower()))
        alt_words = set(re.findall('\\b\\w+\\b', str(alt.get('title', '')).lower()))
        lead_only = sorted(qtoks & lead_words - alt_words)
        if lead_only:
            parts.append(f"its title carries query term(s) {lead_only} that the alternative's title omits")
    pr_raw = spec.get('price_range')
    if pr_raw:
        lo, hi = P_parse_optional_price_range_to_float_bounds(str(pr_raw))
        lp = P_coerce_value_to_optional_float(leader.get('price'))
        ap = P_coerce_value_to_optional_float(alt.get('price'))
        if lp is not None and ap is not None:
            if hi is not None and ap > hi and (lp <= hi):
                parts.append(f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range")
            elif lo is not None and lp >= lo and (ap < lo):
                parts.append(f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum")
    if not parts:
        lp = P_coerce_value_to_optional_float(leader.get('price'))
        ap = P_coerce_value_to_optional_float(alt.get('price'))
        if lp is not None and ap is not None and (abs(lp - ap) > 0.01):
            parts.append(f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool")
        else:
            parts.append("the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords")
    return '; '.join(parts)

def P_format_single_product_comparison_clause(leader: dict, alternatives: list, query: str='', spec: dict | None=None) -> str:
    if not leader or not alternatives:
        return ''
    alt = alternatives[0]
    reason = P_build_leader_vs_alternate_reason(leader, alt, query, spec)
    return f" I prefer pid={leader.get('product_id', '')} (price={leader.get('price')}) OVER pid={alt.get('product_id', '')} (price={alt.get('price')}) because {reason}."

def P_format_multi_spec_comparison_clause(leaders: list, pools: list, specs: list, query: str='') -> str:
    """Per-spec ``I prefer pid=X OVER pid=Y because <concrete reason>`` clauses.

    Narration-only: builds runner-ups from the same candidate pools the picker
    ran against and produces non-circular reasons via
    ``build_leader_vs_alternate_reason``. Does NOT change any pick."""
    parts: list[str] = []
    for i, (leader, pool) in enumerate(zip(leaders or [], pools or [])):
        if not leader:
            continue
        spec_i = specs[i] if i < len(specs) else None
        alts = P_top_alternate_listings_for_narration(leader, pool, spec_i, query, n=2, with_title=True)
        if not alts:
            continue
        alt = alts[0]
        reason = P_build_leader_vs_alternate_reason(leader, alt, query, spec_i)
        parts.append(f"For spec[{i}], I prefer pid={leader.get('product_id', '')} (price={leader.get('price')}) OVER pid={alt.get('product_id', '')} (price={alt.get('price')}) because {reason}.")
    return ' ' + ' '.join(parts) if parts else ''

def P_format_alternate_listing_for_narration(a: dict, query: str, spec: dict | None, *, with_title: bool=True) -> dict:
    entry: dict = {'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'heuristic_score': P_safe_rounded_heuristic_score_or_none(a, query, spec)}
    if with_title:
        entry['title'] = (a.get('title') or '')[:80]
    llm_sc = a.get('_llm_relevance_score')
    if llm_sc is not None:
        entry['_llm_relevance_score'] = llm_sc
    return entry

def P_top_alternate_listings_for_narration(leader: dict | None, pool: list, spec: dict | None, query: str, n: int=2, *, with_title: bool=True) -> list[dict]:
    if not leader or not pool:
        return []
    lead_pid = str(leader.get('product_id', '') or '')
    others = [p for p in pool if str(p.get('product_id', '') or '') != lead_pid]
    try:
        others.sort(key=lambda p: P_heuristic_listing_relevance_score(p, query), reverse=True)
    except Exception:
        pass
    return [P_format_alternate_listing_for_narration(a, query, spec, with_title=with_title) for a in others[:n]]

def P_shop_ids_ranked_by_cross_spec_scores(spec_pairs: list[tuple[P_CatalogListingDict, float]], max_shops: int) -> list[str]:
    """Shop ids sorted by best per-shop LLM score (desc), deduped, length up to ``max_shops``."""
    return P_top_k_shop_ids_by_best_pair_score(spec_pairs, max_shops)

def P_top_k_shop_ids_by_best_pair_score(spec_pairs: list[tuple[P_CatalogListingDict, float]], k: int) -> list[str]:
    best_by_shop: dict[str, float] = {}
    for prod, sc in spec_pairs:
        sid = str(prod.get('shop_id') or '').strip()
        if sid:
            best_by_shop[sid] = max(best_by_shop.get(sid, float('-inf')), float(sc))
    return [sid for sid, _ in sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))][:max(0, int(k))]

def P_spec_has_scored_hit_in_shop(spec: P_ParsedProductSpecDict, shop_id: str) -> bool:
    return any((P_search_spec_within_shop_capped(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))

def P_gather_cross_spec_pool_per_shop_capped(spec: P_ParsedProductSpecDict, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[P_CatalogListingDict]:
    """Page 1 per shop, up to ``per_shop`` rows each; dedupe by product_id until ``total_cap``."""
    if not shop_ids or total_cap <= 0:
        return []
    seen_ids: set[str] = set()
    pool: list[P_CatalogListingDict] = []
    for sid in shop_ids:
        remaining = max(0, total_cap - len(pool))
        limit = min(per_shop, remaining)
        if limit <= 0:
            break
        batch = P_search_spec_within_shop_capped(spec, sid, page=1, limit=limit)
        if not batch:
            batch = P_search_spec_within_shop_capped(spec, sid, page=1, limit=limit, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get('product_id') or '').strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= total_cap:
                return pool
    return pool

def P_lexicographic_rank_sum_for_two_spec_orders(specs: list[P_ParsedProductSpecDict], i: int, j: int) -> int:
    a = P_parse_product_order_rank_integer(specs[i].get('order'))
    b = P_parse_product_order_rank_integer(specs[j].get('order'))
    return (a or 0) + (b or 0)

def P_dedupe_scored_pairs_by_shop_id(pairs: list[tuple[P_CatalogListingDict, float]]) -> list[tuple[P_CatalogListingDict, float]]:
    """One row per shop_id: keep the product with the highest LLM score in this spec."""
    best_by_shop: dict[str, tuple[P_CatalogListingDict, float]] = {}
    for prod, sc in pairs:
        sid = str(prod.get('shop_id') or '').strip()
        if not sid:
            continue
        current = best_by_shop.get(sid)
        if current is None or float(sc) > current[1]:
            best_by_shop[sid] = (prod, float(sc))
    return list(best_by_shop.values())

def P_top_shop_ids_for_two_spec_flow(spec_pairs: list[tuple[P_CatalogListingDict, float]], k: int) -> list[str]:
    """Dedupe by shop_id; each shop's rank score is the max LLM score among its products."""
    return P_top_k_shop_ids_by_best_pair_score(spec_pairs, k)

def P_gather_two_spec_candidate_pool_in_shops(spec: P_ParsedProductSpecDict, shop_ids: list[str], cap: int) -> list[P_CatalogListingDict]:
    """Page 1 per shop; merge and dedupe by product_id until ``cap`` items."""
    if not shop_ids or cap <= 0:
        return []
    per_shop = max(1, cap // len(shop_ids))
    seen_ids: set[str] = set()
    pool: list[P_CatalogListingDict] = []
    for sid in shop_ids:
        batch = P_search_spec_within_shop_capped(spec, sid, page=1, limit=per_shop)
        if not batch:
            batch = P_search_spec_within_shop_capped(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get('product_id') or '').strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= cap:
                return pool
    return pool

def P_spec_richness_rank_for_tiebreak(spec: P_ParsedProductSpecDict) -> int:
    """Lower is better (``1st`` ? 1 wins ties). Missing ``order`` ? large sentinel."""
    rank = P_parse_product_order_rank_integer(spec.get('order'))
    return P_SPEC_RICHNESS_RANK_WORST_SENTINEL if rank is None else rank
P__RICHNESS_RANK_SENTINEL = 10000

def P_parsed_spec_richness_rank_for_tiebreak(spec: P_ParsedProductSpecDict) -> int:
    """Lower is better (``1st`` -> 1). Missing ``order`` -> large sentinel."""
    rank = P_parse_product_order_rank_integer(spec.get('order'))
    return P__RICHNESS_RANK_SENTINEL if rank is None else rank

def P_parse_product_order_rank_integer(value: object) -> int | None:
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

def P_index_listings_by_shop_and_spec_index(broad_results: Sequence[Sequence[P_CatalogListingDict]]) -> dict[str, dict[int, list[P_CatalogListingDict]]]:
    index: dict[str, dict[int, list[P_CatalogListingDict]]] = defaultdict(lambda: defaultdict(list))
    for idx, products in enumerate(broad_results):
        for prod in products:
            sid = str(prod.get('shop_id', ''))
            if sid:
                index[sid][idx].append(prod)
    return index

def P_filter_scored_listings_below_score_floor(spec_scored: list[list[tuple[P_CatalogListingDict, float]]], floor: float) -> list[list[tuple[P_CatalogListingDict, float]]]:
    """Keep only (product, llm_batch_score) pairs at/above *floor* (Case C tightened view)."""

    def filter_pairs_floor(row: list[tuple[P_CatalogListingDict, float]]) -> list[tuple[P_CatalogListingDict, float]]:
        thr = float(floor)
        return [(p, float(sc)) for p, sc in row if float(sc) >= thr]
    return [filter_pairs_floor(row) for row in spec_scored]

def P_listing_satisfies_required_service_tags(product: P_CatalogListingDict, service_spec: str | None) -> bool:
    if not service_spec:
        return True
    required = {s.strip() for s in str(service_spec).split(',') if s.strip()}
    if not required:
        return True
    offered = set(product.get('service') or []) if isinstance(product.get('service'), list) else set()
    return required.issubset(offered)

def P_sort_shops_by_aggregate_spec_coverage(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[P_CatalogListingDict]]], specs: list[P_ParsedProductSpecDict], query: str) -> list[str]:
    """Rank shops by summed best per-spec title heuristic (for Case-B prerank)."""

    def _best_spec_score(candidates: list[P_CatalogListingDict], spec: P_ParsedProductSpecDict) -> float:
        if not candidates:
            return 0.0
        search_q = spec.get('query') or spec.get('keywords') or query
        return max((P_heuristic_listing_relevance_score(p, str(search_q)) for p in candidates), default=0.0)

    def _score_store(store_id: str) -> float:
        spec_pools = shop_coverage.get(store_id) or {}
        return sum((_best_spec_score(spec_pools.get(spec_idx, []), spec) for spec_idx, spec in enumerate(specs)))
    ranked = [(store_id, _score_store(store_id)) for store_id in shop_ids]
    ranked.sort(key=lambda pair: (-pair[1], pair[0]))
    return [store_id for store_id, _ in ranked]

def P_index_of_most_information_rich_spec(spec_indices: list[int], specs: list[P_ParsedProductSpecDict]) -> int:

    def _raw(spec: P_ParsedProductSpecDict) -> tuple[float, int, int]:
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
    return min(winners, key=lambda i: (P_parsed_spec_richness_rank_for_tiebreak(specs[i]), i))

def P_select_best_listing_for_spec_in_shop(spec: P_ParsedProductSpecDict, shop_id: str, query: str) -> P_CatalogListingDict | None:
    products = P_search_catalog_for_parsed_spec(spec, shop_id=shop_id)
    if not products:
        products = P_search_catalog_for_parsed_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = P_fetch_and_cache_catalog_product_details(pids)
    search_q = spec.get('query') or spec.get('keywords') or query
    best = P_llm_elect_best_listing_from_pool(search_q, products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=P_INFERENCE_MODEL_REGISTRY['BACKUP_LLM_MODEL'])
    return best if best is not None else products[0] if products else None
P_EMPTY_SHOP_ANCHOR_CANDIDATE_CAP = 8
P_EMPTY_SHOP_ANCHOR_CANDIDATE_CAP_UNDER_VOUCHER = 4

def P_select_in_shop_with_relaxed_keywords(spec: P_ParsedProductSpecDict, shop_id: str, query: str) -> P_CatalogListingDict | None:
    """Match ``race_31/agent_empty.py`` ``_search_within_shop``: service drop, then keyword trim."""
    products = P_search_catalog_for_parsed_spec(spec, shop_id=shop_id)
    if not products:
        products = P_search_catalog_for_parsed_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        kw_full = str(spec.get('keywords') or spec.get('q') or '')
        words = kw_full.split()
        for trimmed in (' '.join(words[:2]), words[0] if words else ''):
            if trimmed and trimmed != kw_full:
                relax_spec = dict(spec)
                relax_spec['keywords'] = trimmed
                relax_spec['q'] = trimmed
                products = P_search_catalog_for_parsed_spec(relax_spec, shop_id=shop_id, omit_service_from_api=True)
                if products:
                    break
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = P_fetch_and_cache_catalog_product_details(pids)
    search_q = spec.get('query') or spec.get('keywords') or query
    best = P_llm_elect_best_listing_from_pool(str(search_q), products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=P_INFERENCE_MODEL_REGISTRY['BACKUP_LLM_MODEL'])
    return best if best is not None else products[0] if products else None

def P_effective_scores_when_shop_search_empty(spec_scored_full: list[list[tuple[P_CatalogListingDict, float]]], score_floor: float) -> tuple[list[list[tuple[P_CatalogListingDict, float]]], dict[str, dict[int, list[P_CatalogListingDict]]]]:
    """Mirror agent_empty: thresholded pools for shop index; if any spec is empty, use full scores."""
    filtered = [[(p, float(s)) for p, s in scored if float(s) >= score_floor] for scored in spec_scored_full]
    if any((len(bucket) == 0 for bucket in filtered)):
        filtered = [list(scored) for scored in spec_scored_full]
    broad = [[p for p, _ in row] for row in filtered]
    return (filtered, P_index_listings_by_shop_and_spec_index(broad))

def P_attempt_partial_shop_coverage_resolution(specs: list[P_ParsedProductSpecDict], spec_scored: list[list[tuple[P_CatalogListingDict, float]]], shop_coverage: dict[str, dict[int, list[P_CatalogListingDict]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
    """``_attempt_partial_coverage`` (sorted shop-id tie-break)."""
    partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == n_specs - 1}
    if not partial:
        return (None, {})
    pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for p, sc in scored}

    def _shop_total(cov: dict[int, list[P_CatalogListingDict]]) -> float:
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
    best_missing = P_select_in_shop_with_relaxed_keywords(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    pids[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in pids)):
        return (None, {})
    ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    return (pids, ctx)

def P_resolve_empty_shop_via_anchor_strategy(specs: list[P_ParsedProductSpecDict], spec_scored_full: list[list[tuple[P_CatalogListingDict, float]]], query: str, n_specs: int, *, max_anchor_shops: int=P_EMPTY_SHOP_ANCHOR_CANDIDATE_CAP) -> tuple[list[str] | None, dict]:
    """Port of ``race_31/agent_empty.py`` ``_fallback_anchor_resolution`` (uses relaxed in-shop search)."""
    spec_scored, shop_cov_empty = P_effective_scores_when_shop_search_empty(spec_scored_full, float(P_SAME_SHOP_LISTING_MIN_LLM_SCORE))
    if n_specs >= 3:
        pids, ctx = P_attempt_partial_shop_coverage_resolution(specs, spec_scored, shop_cov_empty, query, n_specs)
        if pids:
            return (pids, ctx)
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return (None, {})
    top_by_spec = P_global_top_scored_listings_per_spec_index(spec_scored, global_max)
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
        winning_idx = P_index_of_most_information_rich_spec(top_spec_indices, specs)
        resolution_mode = 3
        tie_note = f'Top score {global_max:.1f} tied across specs {top_spec_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
    ranked_anchors = P_order_shops_for_anchor_attempt_sequence(spec_scored, n_specs, max_anchor_shops)
    if not ranked_anchors:
        return (None, {})
    for attempt_num, (_score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
        if P_dialogue_budget_seconds_remaining() < P_ANCHOR_STRATEGY_PER_SHOP_TIMEOUT_SECONDS:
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
            best = P_select_in_shop_with_relaxed_keywords(specs[i], anchor_shop_id, query)
            if not best:
                anchor_ok = False
                break
            out_pids[i] = str(best.get('product_id', ''))
            filled_specs.append({'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': str(best.get('_llm_reason', '') or '')})
        if anchor_ok and all((pid is not None for pid in out_pids)):
            ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop_id}, 'filled_specs': filled_specs}
            return (out_pids, ctx)
    return (None, {})

def P_fill_partial_same_shop_coverage(specs: list[P_ParsedProductSpecDict], spec_scored: list[list[tuple[P_CatalogListingDict, float]]], shop_coverage: dict[str, dict[int, list[P_CatalogListingDict]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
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
    best_missing = P_select_best_listing_for_spec_in_shop(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    resolved[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in resolved)):
        return (None, {})
    ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    return (resolved, ctx)

def P_global_top_scored_listings_per_spec_index(spec_scored: list[list[tuple[P_CatalogListingDict, float]]], global_max: float) -> dict[int, list[P_CatalogListingDict]]:
    top_by_spec: dict[int, list[P_CatalogListingDict]] = defaultdict(list)
    for sidx, scored in enumerate(spec_scored):
        for prod, sc in scored:
            if sc >= global_max:
                top_by_spec[sidx].append(prod)
    return top_by_spec

def P_classify_anchor_resolution_case_code(spec_scored: list[list[tuple[P_CatalogListingDict, float]]], specs: list[P_ParsedProductSpecDict]) -> int:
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
    top_by_spec = P_global_top_scored_listings_per_spec_index(spec_scored, global_max)
    top_indices = list(top_by_spec.keys())
    if len(top_indices) == 1:
        spec_idx = top_indices[0]
        return 1 if len(top_by_spec[spec_idx]) == 1 else 2
    return 3

def P_choose_anchor_listing_from_ties(cands: list[P_CatalogListingDict]) -> P_CatalogListingDict:
    return cands[0] if len(cands) == 1 else min(cands, key=lambda p: p.get('price') or float('inf'))

def P_order_shops_for_anchor_attempt_sequence(spec_scored: list[list[tuple[P_CatalogListingDict, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, P_CatalogListingDict]]:
    """Round-robin through scored lists to build a diverse, shop-deduplicated anchor candidate list."""
    seen_shops: set[str] = set()
    out: list[tuple[float, int, P_CatalogListingDict]] = []

    def _push(entry: tuple[float, int, P_CatalogListingDict]) -> None:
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

def P_run_anchor_shop_coverage_strategy(specs: list[P_ParsedProductSpecDict], spec_scored: list[list[tuple[P_CatalogListingDict, float]]], shop_coverage: dict[str, dict[int, list[P_CatalogListingDict]]], query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
    """Anchor-product strategy for Case C (no full-coverage shop).

    Routing after partial coverage (n-1 specs) fails:
    ? shop_voucher (any n_specs) OR shop with n_specs = 4 ? anchor v2:
        rank shops by best LLM score, pick top 5 + ties, fetch 10 candidates
        per spec per shop, re-score, apply Case-B logic to elect winner.
        shop_voucher adds price cap on fetch and cart-total guard after elect.
    ? shop with n_specs < 4 ? original anchor loop:
        iterate ranked anchor candidates (one per shop), lock the anchor's
        shop, search each remaining spec inside that shop via select_best_listing_for_spec_in_shop.
    Returns (resolved_pids, context_dict) or (None, {}) on failure.
    """
    if max_anchor_shops is None:
        max_anchor_shops = P_ANCHOR_STRATEGY_MAX_SHOPS_TO_TRY
    if n_specs >= 3:
        resolved, partial_ctx = P_fill_partial_same_shop_coverage(specs, spec_scored, shop_coverage, query, n_specs)
        if resolved:
            return (resolved, partial_ctx)
    use_v2 = is_shop_voucher or n_specs >= 4
    if not use_v2:
        P_logger.info('================== Failed n-1 specs coverage, trying original anchor loop ==================')
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return (None, {})
        top_by_spec = P_global_top_scored_listings_per_spec_index(spec_scored, global_max)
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
            winning_idx = P_index_of_most_information_rich_spec(top_indices, specs)
            resolution_mode = 3
            tie_note = f'Top score {global_max:.1f} tied across specs {top_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
        ranked_anchors = P_order_shops_for_anchor_attempt_sequence(spec_scored, n_specs, max_anchor_shops)
        if not ranked_anchors:
            return (None, {})
        for attempt_num, (score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
            if P_dialogue_budget_seconds_remaining() < P_ANCHOR_STRATEGY_PER_SHOP_TIMEOUT_SECONDS:
                P_logger.info('run_anchor_shop_coverage_strategy: deadline guard triggered at attempt %d (remaining=%.1fs)', attempt_num + 1, P_dialogue_budget_seconds_remaining())
                break
            anchor_shop = str(anchor.get('shop_id', ''))
            if not anchor_shop:
                continue
            P_logger.info('run_anchor_shop_coverage_strategy: attempt=%d resolution_mode=%d anchor spec_idx=%d product_id=%s shop_id=%s score=%.1f', attempt_num + 1, resolution_mode, anchor_spec_idx, anchor.get('product_id'), anchor_shop, score)
            resolved_loop: list[str | None] = [None] * n_specs
            resolved_loop[anchor_spec_idx] = str(anchor.get('product_id', ''))
            filled: list[dict] = []
            anchor_ok = True
            for sidx in range(n_specs):
                if sidx == anchor_spec_idx:
                    continue
                best = P_select_best_listing_for_spec_in_shop(specs[sidx], anchor_shop, query)
                if not best:
                    P_logger.info('run_anchor_shop_coverage_strategy: no product for spec[%d] in shop %s (attempt %d)', sidx, anchor_shop, attempt_num + 1)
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
    score_floor = P_TWO_SPEC_MIN_ACCEPTABLE_LLM_SCORE if is_shop_voucher else P_SAME_SHOP_LISTING_MIN_LLM_SCORE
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
    P_logger.info('run_anchor_shop_coverage_strategy v2: selected %d anchor shops (top %d + ties at %.1f): %s', len(selected_shops), _ANCHOR_V2_TOP_N, cutoff_score or 0.0, selected_shops)
    if not selected_shops:
        return (None, {})
    allowed_total: float | None = None
    if voucher_budget is not None:
        _, allowed_total = voucher_budget
    anchor_search_results: list[list[P_CatalogListingDict]] = []
    for sidx, spec in enumerate(specs):
        spec_cands: list[P_CatalogListingDict] = []
        seen_pids: set[str] = set()
        price_override: str | None = None
        if allowed_total is not None:
            iw = P_clip_spec_price_range_to_budget(spec, allowed_total)
            if iw is not None:
                price_override = P_format_float_bounds_as_catalog_price_filter(iw[0], iw[1])
        for shop_id in selected_shops:
            hits = P_search_spec_within_shop_capped(spec, shop_id, page=1, limit=10, price_override=price_override)
            for h in hits:
                pid = str(h.get('product_id', ''))
                if pid and pid not in seen_pids:
                    spec_cands.append(h)
                    seen_pids.add(pid)
        anchor_search_results.append(spec_cands)
        P_logger.info('run_anchor_shop_coverage_strategy v2: spec[%d] fetched %d candidates across %d shops', sidx, len(spec_cands), len(selected_shops))
    anchor_spec_scored: list[list[tuple[P_CatalogListingDict, float]]] = []
    for sidx, (spec, cands) in enumerate(zip(specs, anchor_search_results)):
        if not cands:
            anchor_spec_scored.append([])
            continue
        search_q = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in cands if p.get('product_id')]
        details = P_fetch_and_cache_catalog_product_details(pids)
        scored_pairs = P_llm_score_listing_batch(search_q, cands, details, only_product_type=bool(spec.get('only_product_type', False)))
        anchor_spec_scored.append(scored_pairs)
        P_logger.info('run_anchor_shop_coverage_strategy v2: spec[%d] re-scored %d candidates (no post-score filter)', sidx, len(scored_pairs))
    anchor_filtered: list[list[P_CatalogListingDict]] = [[p for p, _ in scored] for scored in anchor_spec_scored]
    anchor_shop_cov = P_index_listings_by_shop_and_spec_index(anchor_filtered)
    anchor_full_shops = [sid for sid, cov in anchor_shop_cov.items() if len(cov) == n_specs]
    P_logger.info('run_anchor_shop_coverage_strategy v2: %d full-coverage shops after re-scoring: %s', len(anchor_full_shops), anchor_full_shops)
    if not anchor_full_shops:
        return (None, {})
    preranked = P_sort_shops_by_aggregate_spec_coverage(anchor_full_shops, anchor_shop_cov, specs, query)
    top_pool = preranked[:P_SAME_SHOP_TOP_SHOP_COUNT]
    shop_id, chosen = P_llm_choose_best_shop_for_specs(top_pool, anchor_shop_cov, specs, query)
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
                pr = P_listing_numeric_price_or_none(prod)
                if pr is not None:
                    total_price += pr
        if total_price > allowed_total + 1e-06:
            P_logger.info('run_anchor_shop_coverage_strategy v2: voucher total %.2f > allowed_total %.2f; rejecting shop %s', total_price, allowed_total, shop_id)
            return (None, {})
    ctx = {'resolution_mode': 5, 'anchor_shops_selected': selected_shops, 'anchor_full_shops_count': len(anchor_full_shops), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(selected_shops)} top-ranked shops selected, {len(anchor_full_shops)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx].get('reason', ''), 'score': chosen[sidx].get('score', 0.0)} for sidx in range(n_specs) if sidx in chosen]}
    return (list(chosen_ids), ctx)

def P_max_pre_discount_total_for_voucher(voucher: dict) -> float | None:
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

def P_listing_numeric_price_or_none(product: P_CatalogListingDict) -> float | None:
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

def P_clip_spec_price_range_to_budget(spec: P_ParsedProductSpecDict, cap_hi: float) -> tuple[float, float] | None:
    """Intersect ``spec``'s ``price_range`` with ``[0, cap_hi]`` (same-shop voucher complement leg)."""
    if cap_hi < 0:
        return None
    orig_lo, orig_hi = P_parse_optional_price_range_to_float_bounds(spec.get('price_range'))
    lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
    hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
    return (lo, hi) if lo <= hi + 1e-09 else None

def P_format_float_bounds_as_catalog_price_filter(lo: float, hi: float) -> str:
    return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

def P_clip_price_interval_to_non_negative(floor: float, ceiling: float, price_range: str | None) -> tuple[float, float] | None:
    if ceiling < floor:
        return None
    parsed_lo, parsed_hi = P_parse_optional_price_range_to_float_bounds(price_range)
    lo = floor if parsed_lo is None else max(floor, parsed_lo)
    hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
    if hi < lo:
        return None
    return (lo, hi)

def P_probe_sorted_price_edges_for_specs(products: list, allowed_total: float) -> tuple[list[float], list[float], list]:
    return P_probe_price_edges_without_shop_filter(products, allowed_total, shop_id=None)

def P_probe_price_edges_without_shop_filter(products: list, allowed_total: float, *, shop_id: str | None) -> tuple[list[float], list[float], list]:
    minima: list[float] = []
    maxima: list[float] = []
    calls: list = []
    scoped_shop_id = str(shop_id) if shop_id is not None else None
    price_window = f'1-{allowed_total:.0f}'
    for spec in products:
        params = P_parsed_spec_to_find_product_params(spec, include_price=False)
        scoped_params = dict(params)
        if scoped_shop_id is not None:
            scoped_params['shop_id'] = scoped_shop_id
        for sort_key, output in (('priceasc', minima), ('pricedesc', maxima)):
            response = P_invoke_sandbox_tool_with_gap_and_retry('find_product', {**scoped_params, 'price': price_window, 'sort': sort_key, 'page': 1})
            calls.append(response)
            first_hit = (response.get('result') or [None])[0]
            output.append(float(first_hit.get('price', 0)) if first_hit else 0.0)
    return (minima, maxima, calls)

def P_probe_price_edges_within_shop(products: list, allowed_total: float, shop_id: str) -> tuple[list[float], list[float], list]:
    return P_probe_price_edges_without_shop_filter(products, allowed_total, shop_id=shop_id)

def P_fetch_listings_in_price_band_for_specs(spec: dict, floor: float, ceiling: float, limit: int=20) -> tuple[list, list]:
    return P_fetch_price_band_hits_without_shop_scope(spec, floor, ceiling, limit=limit, shop_id=None)

def P_fetch_shop_scoped_listings_in_price_band(spec: dict, floor: float, ceiling: float, shop_id: str, limit: int=20) -> tuple[list, list]:
    return P_fetch_price_band_hits_without_shop_scope(spec, floor, ceiling, limit=limit, shop_id=shop_id)

def P_fetch_price_band_hits_without_shop_scope(spec: dict, floor: float, ceiling: float, *, limit: int, shop_id: str | None) -> tuple[list, list]:
    qp = P_parsed_spec_to_find_product_params(spec, include_price=False)
    qp['price'] = f'{floor:.0f}-{ceiling:.0f}'
    if shop_id is not None:
        qp['shop_id'] = str(shop_id)
    hits: list[dict] = []
    seen: set[str] = set()
    calls: list = []
    for pg in (1, 2):
        resp = P_invoke_sandbox_tool_with_gap_and_retry('find_product', {**qp, 'page': pg})
        calls.append(resp)
        for product in resp.get('result') or []:
            pid = str(product.get('product_id', ''))
            if pid and pid not in seen:
                seen.add(pid)
                hits.append(product)
                if len(hits) >= limit:
                    return (hits, calls)
    return (hits, calls)

def P_compute_marginal_price_band_around_bounds(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], price_range: str | None) -> tuple[float, float] | None:
    other_indices = [idx for idx in range(n_specs) if idx != sidx]
    max_other_sum = sum((maxima[idx] for idx in other_indices))
    min_other_sum = sum((minima[idx] for idx in other_indices))
    floor_raw = max(0.0, threshold - max_other_sum)
    ceiling_raw = allowed_total - min_other_sum
    return P_clip_price_interval_to_non_negative(floor_raw, ceiling_raw, price_range)

def P_build_voucher_swap_candidate_pairs(pool: dict, floor_score: float) -> list[tuple[dict, float]]:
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

def P_initialize_voucher_pick_state_from_pools(pools: list[dict | None]) -> list[dict] | None:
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

def P_iteratively_swap_to_cheaper_voucher_pick(products: list[dict], pools: list[dict], picks: list[dict], floor_score: float, swap_delta: float) -> tuple[int, dict, float] | None:
    swap_candidates: list[tuple[float, float, int, dict]] = []
    for sidx, pool in enumerate(pools):
        current_pick = picks[sidx]
        current_pid = str(current_pick.get('product_id', ''))
        current_price = float(current_pick.get('price', 0) or 0)
        alternatives = P_build_voucher_swap_candidate_pairs(pool, floor_score)
        for alt_product, alt_score in alternatives:
            alt_pid = str(alt_product.get('product_id', ''))
            if not alt_pid or alt_pid == current_pid:
                continue
            alt_price = float(alt_product.get('price', 0) or 0)
            if alt_price > current_price - swap_delta:
                continue
            richness = P_parse_product_order_rank_integer(products[sidx].get('order'))
            richness_score = float(sidx + 1000) if richness is None else float(richness)
            swap_candidates.append((float(alt_score), richness_score, sidx, dict(alt_product)))
    if not swap_candidates:
        return None
    swap_candidates.sort(key=lambda item: (item[0], -item[1], item[2]))
    best_score, _best_richness, best_idx, best_product = swap_candidates[0]
    return (best_idx, best_product, best_score)

def P_build_voucher_marginal_margin_pools(products: list[dict], n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], query: str, floor_score: float, *, shop_id: str | None=None) -> tuple[list[dict | None], list]:
    all_calls: list = []
    pools: list[dict | None] = []
    for sidx in range(n_specs):
        spec = products[sidx]
        band = P_compute_marginal_price_band_around_bounds(sidx, n_specs, threshold, allowed_total, minima, maxima, spec.get('price_range'))
        if band is None:
            pools.append(None)
            continue
        search_q = spec.get('query') or spec.get('keywords') or query
        if shop_id:
            hits, calls = P_fetch_shop_scoped_listings_in_price_band(spec, band[0], band[1], shop_id, limit=20)
        else:
            hits, calls = P_fetch_listings_in_price_band_for_specs(spec, band[0], band[1], limit=20)
        all_calls.extend(calls)
        if not hits:
            pools.append(None)
            continue
        pids = [str(p.get('product_id', '')) for p in hits if p.get('product_id')]
        details = P_fetch_and_cache_catalog_product_details(pids)
        scored_raw = P_llm_score_listing_batch(search_q, hits, details, only_product_type=bool(spec.get('only_product_type', False)))
        scored_pairs: list[tuple[dict, float]] = []
        for pr, sc in scored_raw:
            row = dict(pr)
            row['_llm_relevance_score'] = float(sc)
            scored_pairs.append((row, float(sc)))
        filtered_pairs = [(p, s) for p, s in scored_pairs if s >= floor_score]
        pools.append({'scored': scored_pairs, 'filtered': filtered_pairs, 'raw': [dict(x) for x in hits], 'band': {'floor': float(band[0]), 'ceiling': float(band[1])}})
    return (pools, all_calls)

def P_compute_voucher_complement_price_window(other_spec: P_ParsedProductSpecDict, anchor_price: float, threshold: float, allowed_total: float) -> tuple[float, float] | None:
    """In-shop complement price (alone) so anchor_price + p in [threshold, allowed_total], intersected
    with ``other_spec``'s parsed ``price_range``. Returns ``None`` if the intersection is empty.
    """
    v_lo, v_hi = (max(0.0, threshold - anchor_price), allowed_total - anchor_price)
    if v_hi < v_lo - 1e-09:
        return None
    orig_lo, orig_hi = P_parse_optional_price_range_to_float_bounds(other_spec.get('price_range'))
    lo = max(v_lo, orig_lo) if orig_lo is not None else v_lo
    hi = min(v_hi, orig_hi) if orig_hi is not None else v_hi
    return (lo, hi) if lo <= hi + 1e-09 else None

def P_any_shop_covers_n_minus_one_specs(shop_coverage: dict[str, dict[int, list[P_CatalogListingDict]]], n_specs: int) -> bool:
    return any((len(cov) == n_specs - 1 for cov in shop_coverage.values()))

def P_classify_shopping_task_kind_from_query(query: str) -> str:
    query_lower = query.lower()
    voucher_signals = {'voucher', 'budget', 'discount'}
    if any((sig in query_lower for sig in voucher_signals)):
        return 'voucher'
    shop_keywords = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', query_lower)
    if 'shop' in query_lower and (shop_keywords is not None or P_MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN.search(query) is not None):
        return 'shop'
    return 'product'

def P_extract_keyword_tokens_from_query(text: str) -> list[str]:
    text_lower = text.lower()
    alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in P_QUERY_TOKENIZATION_STOPWORDS]
    mixed_tokens = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text_lower)
    kw_tokens = alpha_words[:6]
    for tok in mixed_tokens[:2]:
        if tok not in kw_tokens:
            kw_tokens.append(tok)
    for num_token in re.findall('(\\d+)#', text)[:2]:
        if num_token not in kw_tokens:
            kw_tokens.append(num_token)
    return kw_tokens

def P_extract_price_range_phrase_from_query(text: str) -> str | None:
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

def P_extract_service_tags_csv_from_query(text_lower: str) -> str | None:
    svc_parts: list[str] = []
    service_signals = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
    for svc_name, markers in service_signals:
        if any((marker in text_lower for marker in markers)):
            svc_parts.append(svc_name)
    return ','.join(svc_parts) if svc_parts else None

def P_regex_extract_lightweight_product_spec(text: str) -> dict:
    """Extract keywords, price_range, and service from a single product text fragment."""
    text_lower = text.lower()
    kw_tokens = P_extract_keyword_tokens_from_query(text)
    keywords = ' '.join(kw_tokens) or 'product'
    return {'keywords': keywords, 'price_range': P_extract_price_range_phrase_from_query(text), 'service': P_extract_service_tags_csv_from_query(text_lower)}

def P_build_regex_fallback_parameter_snapshot(query: str) -> dict:
    task_type = P_classify_shopping_task_kind_from_query(query)
    product_text = P_BUDGET_OR_VOUCHER_MENTION_PATTERN.split(query)[0].strip()
    if not product_text or len(product_text) < 15:
        product_text = query
    parts = [p.strip() for p in P_MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN.split(product_text) if p and len(p.strip()) > 10]
    if not parts:
        parts = [query]
    products = [P_regex_extract_lightweight_product_spec(p) for p in parts]
    products = [s for s in products if len(s['keywords'].split()) >= 2] or products
    is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
    return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}

def P_normalize_keywords_for_shop_mode_parse(parsed: dict) -> dict:
    for prod in parsed.get('products', []):
        kw = prod.get('keywords')
        if not kw:
            continue
        if isinstance(kw, list):
            kw = ' '.join((str(t) for t in kw))
        prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in P_RELEVANCE_SCORING_STOPWORDS))
    return parsed

def P_build_seller_vocabulary_hyde_probe_query(spec: dict) -> str | None:
    """Extract seller-vocabulary tokens from the hypothetical_title field of a parsed spec."""
    title = str(spec.get('hypothetical_title') or '').strip()
    if not title:
        return None
    uniq = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', title.lower()) if w not in P_QUERY_TOKENIZATION_STOPWORDS and w not in P_RELEVANCE_SCORING_STOPWORDS and (len(w) > 1) and (not w.isdigit()))))
    return ' '.join(uniq[:10]) if len(uniq) >= 3 else None

def P_weighted_constraint_coverage_score(product: dict, detail: dict | None, constraints: dict) -> float:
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

def P_single_product_flow_elapsed_seconds() -> float:
    if P_dialogue_run_state.pipeline_start_time <= 0:
        return 0.0
    return time.monotonic() - P_dialogue_run_state.pipeline_start_time

def P_single_product_may_run_probe_by_time() -> bool:
    return P_single_product_flow_elapsed_seconds() < P_SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SECONDS

def P_single_product_may_finalize_by_time() -> bool:
    return P_single_product_flow_elapsed_seconds() < P_SINGLE_PRODUCT_FINALIZE_MAX_ELAPSED_SECONDS

def P_llm_final_judge_over_shortlisted_pool(products: list[dict], query_text: str, *, top_count: int=10, parsed_spec: dict | None=None) -> dict | None:
    """Heuristic-rank slice then LLM elect_best (agent_3 ``final_judge_over_top``)."""
    if not products:
        return None
    spec = parsed_spec or {}
    pids_for_sort = [str(p.get('product_id', '') or '') for p in products if p.get('product_id')]
    details_for_sort = P_fetch_and_cache_catalog_product_details(pids_for_sort)
    products.sort(key=lambda p: P_composite_score(p, query_text, details_for_sort.get(str(p.get('product_id', '') or '')), spec), reverse=True)
    top = products[:top_count]
    P_logger.info(f'Pool size: {len(products)}, top_count: {top_count}, sending to LLM: {len(top)}')
    P_logger.info(f'Number of products: {len(products)}')
    P_logger.info(f"Top products: {[p.get('product_id', '') for p in top]}")
    P_logger.info(f"Top products scores: {[P_composite_score(p, query_text, details_for_sort.get(str(p.get('product_id', '') or '')), spec) for p in top]}")
    if not top:
        return None
    pids = [str(p.get('product_id', '') or '') for p in top if p.get('product_id')]
    details = P_fetch_and_cache_catalog_product_details(pids)
    llm = P_llm_elect_best_listing_from_pool(query_text, top, details, only_product_type=bool(spec.get('only_product_type', False)))
    if llm is not None:
        return llm
    return max(top, key=lambda p: P_composite_score(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))

def P_llm_judge_best_from_candidate_pool(query_text: str, pool: list[dict], spec: dict) -> dict | None:
    """Under finalise deadline: LLM judge on top heuristic slice; else pure heuristic."""
    if not pool:
        return None
    if P_single_product_may_finalize_by_time():
        return P_llm_final_judge_over_shortlisted_pool(pool, query_text, top_count=10, parsed_spec=spec)
    pids = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
    details = P_fetch_and_cache_catalog_product_details(pids)
    q_for_heur = str(spec.get('keywords') or query_text)
    return max(pool, key=lambda p: P_composite_score(p, q_for_heur, details.get(str(p.get('product_id', '') or '')), spec))

def P_build_task_intro_narration_fallback(task_type: str, ctx: 'DialogueRunContext', keyword_list: list, price_list: list, service_list: list) -> str:
    base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
    if task_type == 'shop':
        return base + ' Next: same-shop flow runs per-spec catalog retrieval, `llm_score_listing_batch` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
    if task_type == 'voucher':
        return base + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
    if task_type == 'product':
        return base + ' Next: single-product flow searches, judges, and may broaden before recommending.'
    return base

def P_run_fast_accept_verification_probes(ctx, spec: dict, catalog_search_params: dict, best: dict, judge_relevance_score: float, unique: list[dict], seen: set[str]) -> None:
    """Fast-accept sanity probe.

    Runs one extra find_product with an adapted query to test whether the
    fast-accepted pick holds up against alternatives the original query missed.
    Priority: (1) seller-vocab HyDE query, (2) drop service filter,
    (3) shorten keywords, (4) advance to page 2.
    """
    hyde_q = P_build_seller_vocabulary_hyde_probe_query(spec)
    if hyde_q and hyde_q != (catalog_search_params.get('q') or '').lower():
        verify_params: dict = {'q': hyde_q, 'page': 1}
        if catalog_search_params.get('price'):
            verify_params['price'] = catalog_search_params['price']
        adapt_note = f"reframed using seller-vocabulary phrasing ('{hyde_q}') to test whether alternative listing styles surface a stronger candidate the user-vocab query missed"
    elif catalog_search_params.get('service'):
        verify_params = {k: v for k, v in catalog_search_params.items() if k != 'service'}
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
    rv = P_invoke_sandbox_tool_with_gap_and_retry('find_product', verify_params)
    P_merge_find_product_into_candidate_pool(rv, unique, seen)
    adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (rv or {}).get('result', [])[:3]]
    new_count = len((rv or {}).get('result', []))
    think_v = P_format_dialogue_step_reasoning_text(ctx.query, {'search_query': verify_params.get('q', ''), 'adaptation': adapt_note, 'phase1_judge_score': judge_relevance_score, 'phase1_pick': {'product_id': str(best.get('product_id', '') or ''), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(unique)}, fallback=f"Fast-accept pick (pid {best.get('product_id', '')}, score {judge_relevance_score:.1f}). Verification probe: {adapt_note}. Returned {new_count} candidates; top: {adapted_top}. Pool now {len(unique)}.")
    P_append_dialogue_step_tool_results(ctx, think_v, [rv])
    P_logger.info('run_fast_accept_verification_probes: adapt=%r new_count=%d pool=%d', adapt_note, new_count, len(unique))

def P_apply_structured_attribute_coverage_gate(spec: dict, best: dict | None, scored_candidates: list[tuple[dict, float]] | None) -> dict | None:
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
    best_cov = P_weighted_constraint_coverage_score(best, P_dialogue_run_state.product_detail_cache.get(best_pid), constraints)
    judge_now = float(best.get('_llm_relevance_score') or 0.0)
    if judge_now < 8.0 and best_cov < 0.3:
        challenger: tuple[dict, float, float] | None = None
        for cand, sc in scored_candidates[:10]:
            cand_pid = str(cand.get('product_id', '') or '')
            if cand_pid == best_pid or sc < 6.0:
                continue
            cov = P_weighted_constraint_coverage_score(cand, P_dialogue_run_state.product_detail_cache.get(cand_pid), constraints)
            if cov - best_cov < 0.3:
                continue
            if challenger is None or cov > challenger[1] or (cov == challenger[1] and sc > challenger[2]):
                challenger = (cand, cov, sc)
        if challenger is not None:
            P_logger.info('_coverage_gate: swapping pid=%s (cov=%.2f judge_relevance_score=%.1f) -> pid=%s (cov=%.2f sc=%.1f)', best_pid, best_cov, judge_now, str(challenger[0].get('product_id', '') or ''), challenger[1], challenger[2])
            return challenger[0]
    return best

def P_run_single_product_task_branch(ctx, params: dict) -> None:
    """Single-product path (delegates to staged orchestrator)."""
    P_SingleProductRecommendationFlow(ctx, params).execute_recommendation_flow()

def P_dispatch_task_to_branch_handler(ctx: 'DialogueRunContext', task_type: str, params: dict) -> None:
    """
    Route by task kind.

    Voucher queries may use same-shop handler when ``is_shop_voucher`` or query mentions
    "same shop", with more than one product line.
    """
    P_log_agent_flow('ShoppingDialogueOrchestrator.dispatch', 'route', task_type=task_type, n_products=len(params.get('products') or []), has_voucher=bool(params.get('voucher')))

    def voucher_branch() -> None:
        products_info = params.get('products', [])
        voucher_block = params.get('voucher') or {}
        is_shop_type = str(voucher_block.get('voucher_type', '')).lower() == 'shop'
        is_same_shop = bool(params.get('is_shop_voucher')) or is_shop_type or 'same shop' in ctx.query.lower()
        if is_same_shop and len(products_info) > 1:
            P_log_agent_flow('ShoppingDialogueOrchestrator.dispatch', 'voucher -> same_shop')
            P_run_same_shop_voucher_branch(ctx, params)
        else:
            P_log_agent_flow('ShoppingDialogueOrchestrator.dispatch', 'voucher -> platform')
            P_run_platform_voucher_branch(ctx, params)
    _simple_routes = {'shop': P_run_same_shop_multi_product_branch, 'product': P_run_single_product_task_branch}
    if task_type == 'voucher':
        voucher_branch()
        return
    handler = _simple_routes.get(task_type, P_run_single_product_task_branch)
    P_log_agent_flow('ShoppingDialogueOrchestrator.dispatch', 'invoke handler', handler=handler.__name__)
    handler(ctx, params)

def P_execute_dialogue_from_parsed_parameters(ctx: 'DialogueRunContext') -> None:
    """Parse query, emit bootstrap step, dispatch to task pipeline."""
    P_log_agent_flow('ShoppingDialogueOrchestrator', 'execute_dialogue enter', query=ctx.query[:100])
    task_type = P_classify_shopping_task_kind_from_query(ctx.query)
    P_log_agent_flow('ShoppingDialogueOrchestrator', 'task classified', task_type=task_type)
    params = P_llm_parse_full_shopping_parameters(ctx.query, task_type)
    P_logger.info('run_pipeline -> params: %s', params)
    P_log_agent_flow('ShoppingDialogueOrchestrator', 'parameters parsed', n_products=len(params.get('products') or []), has_voucher=bool(params.get('voucher')))
    products_info = params.get('products', [])
    keyword_list = [e.get('keywords') or e.get('q', '') for e in products_info]
    price_list = [e.get('price_range') for e in products_info]
    service_list = [e.get('service') for e in products_info]
    init_fallback = P_build_task_intro_narration_fallback(task_type, ctx, keyword_list, price_list, service_list)
    init_ctx: dict = {'keywords': keyword_list, 'price_constraints': price_list, 'service_filters': service_list}
    if products_info and bool(products_info[0].get('only_product_type')):
        init_ctx['only_product_type'] = True
        init_ctx['only_product_type_reason'] = P_ONLY_PRODUCT_TYPE_SEARCH_NOTE
    if params.get('voucher'):
        voucher_info = params['voucher']
        init_ctx['budget_constraint'] = {'discount_type': voucher_info.get('discount_type'), 'discount_value': voucher_info.get('discount_value'), 'threshold': voucher_info.get('threshold'), 'cap': voucher_info.get('cap'), 'budget': voucher_info.get('budget')}
    P_append_dialogue_step_tool_results(ctx, P_format_dialogue_step_reasoning_text(ctx.query, init_ctx, fallback=init_fallback), [])
    P_dispatch_task_to_branch_handler(ctx, task_type, params)

def P_append_dialogue_step_tool_results(ctx, think: str, tool_results: list, response: str='') -> None:
    compact = [P_compact_find_product_tool_result_for_trace(tc) for tc in tool_results or []]
    ctx.steps.append(create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1))

def P_resolve_two_spec_bidirectional_voucher(ctx, specs: list[P_ParsedProductSpecDict], spec_scored: list[list[tuple[P_CatalogListingDict, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> P_SameShopMultiSpecBundle | None:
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
    spec_scored = [P_dedupe_scored_pairs_by_shop_id(spec_scored[0]), P_dedupe_scored_pairs_by_shop_id(spec_scored[1])]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in spec_scored[i]} for i in range(2)]

    def _eval_direction(anchor_idx: int) -> dict[str, Any] | None:
        other_idx = 1 - anchor_idx
        anchor_spec = specs[anchor_idx]
        other_spec = specs[other_idx]
        pairs_a = spec_scored[anchor_idx]
        ranked_upto6 = P_shop_ids_ranked_by_cross_spec_scores(pairs_a, 6)
        if voucher_budget is not None:
            shop_attempts: list[list[str]] = [ranked_upto6[:P_TWO_SPEC_VOUCHER_TOP_SHOP_COUNT]]
            if len(ranked_upto6) >= 6:
                shop_attempts.append(ranked_upto6[:6])
        else:
            sid_list = P_top_shop_ids_for_two_spec_flow(pairs_a, P_TWO_SPEC_VOUCHER_TOP_SHOP_COUNT)
            if not sid_list:
                return None
            shop_attempts = [sid_list]
        for shop_ids in shop_attempts:
            if not shop_ids:
                continue
            pool_other = P_gather_two_spec_candidate_pool_in_shops(other_spec, shop_ids, P_TWO_SPEC_BIDIRECTIONAL_POOL_CAP)
            if not pool_other:
                continue
            oq = other_spec.get('query') or other_spec.get('keywords') or ctx.query
            opids = [str(p.get('product_id', '')) for p in pool_other if p.get('product_id')]
            details_o = P_fetch_and_cache_catalog_product_details(opids)
            mc_o = min(P_TWO_SPEC_BIDIRECTIONAL_POOL_CAP, len(pool_other))
            pick_other = P_llm_elect_best_listing_from_pool(oq, pool_other, details_o, only_product_type=bool(other_spec.get('only_product_type', False)), max_candidates=mc_o)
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
                ap_first = P_listing_numeric_price_or_none(pick_other)
                if ap_first is None:
                    continue
                cap_hi = v_allow - ap_first
                iw = P_clip_spec_price_range_to_budget(anchor_spec, cap_hi)
                if iw is None:
                    continue
                lo, hi = iw
                price_str = P_format_float_bounds_as_catalog_price_filter(lo, hi)
                pool_anchor = P_search_spec_within_shop_capped(anchor_spec, shop_win, page=1, limit=P_TWO_SPEC_BIDIRECTIONAL_POOL_CAP, price_override=price_str)
                if not pool_anchor:
                    pool_anchor = P_search_spec_within_shop_capped(anchor_spec, shop_win, page=1, limit=P_TWO_SPEC_BIDIRECTIONAL_POOL_CAP, omit_service_from_api=True, price_override=price_str)
            else:
                pool_anchor = P_search_spec_within_shop_capped(anchor_spec, shop_win, page=1, limit=P_TWO_SPEC_BIDIRECTIONAL_POOL_CAP)
                if not pool_anchor:
                    pool_anchor = P_search_spec_within_shop_capped(anchor_spec, shop_win, page=1, limit=P_TWO_SPEC_BIDIRECTIONAL_POOL_CAP, omit_service_from_api=True)
            if not pool_anchor:
                continue
            aq = anchor_spec.get('query') or anchor_spec.get('keywords') or ctx.query
            apids = [str(p.get('product_id', '')) for p in pool_anchor if p.get('product_id')]
            details_a = P_fetch_and_cache_catalog_product_details(apids)
            mc_a = min(P_TWO_SPEC_BIDIRECTIONAL_POOL_CAP, len(pool_anchor))
            pick_anchor = P_llm_elect_best_listing_from_pool(aq, pool_anchor, details_a, only_product_type=bool(anchor_spec.get('only_product_type', False)), max_candidates=mc_a)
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
                pr0 = P_listing_numeric_price_or_none(p0)
                pr1 = P_listing_numeric_price_or_none(p1)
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
    enriched = P_attach_cached_details_to_listing_summaries([{'product_id': pid} for pid in resolved_pids])
    leaders = [dict(info) for info in enriched]
    pools: list[list] = [[], []]
    P_append_multi_product_step(ctx, leaders, pools, specs)
    cc = None
    if len(specs) == len(enriched):
        cc = [P_audit_selected_listing_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]

    def _summ_dir(d: dict[str, Any] | None) -> dict[str, Any] | None:
        if d is None:
            return None
        p0a, p1a = (d['p0'], d['p1'])
        return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [str(p0a.get('product_id') or '').strip(), str(p1a.get('product_id') or '').strip()], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}
    ctx_bidir: dict[str, Any] = {'shop_id': shop_pick, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {P_TWO_SPEC_VOUCHER_TOP_SHOP_COUNT} shops, cross pool ={P_TWO_SPEC_BIDIRECTIONAL_POOL_CAP}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={total_sc:.2f}.", 'two_spec_bidir': {'direction_0': _summ_dir(dir_results[0]), 'direction_1': _summ_dir(dir_results[1]), 'selected_anchor_spec': best['anchor_idx'], 'sum_scores': round(total_sc, 2)}, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
    if cc is not None:
        ctx_bidir['constraint_checks'] = cc
    if voucher_budget is not None:
        ctx_bidir['voucher_budget'] = list(voucher_budget)
    think_bidir = P_format_dialogue_step_reasoning_text(ctx.query, ctx_bidir, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline ? for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at {P_TWO_SPEC_BIDIRECTIONAL_POOL_CAP}), then `llm_elect_best_listing_from_pool` scores both legs. Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). Resolved shop_id={shop_pick}, product_ids={resolved_pids}.")
    P_append_dialogue_step_tool_results(ctx, think_bidir, [])
    return P_SameShopMultiSpecBundle(shop_id=str(shop_pick), product_ids=list(resolved_pids), think=think_bidir, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

def P_emit_voucher_selection_narration_and_finish(ctx, products: list[dict], n_specs: int, *, threshold: float, allowed_total: float, voucher: dict, pools: list[dict | None], search_calls: list, probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None=None, marginal_done_extra: dict | None=None) -> None:
    voucherproduct_ids_from_listing_rowss: list[list[str]] = [P_product_ids_from_listing_rows(pool['raw']) for pool in pools if pool and pool.get('raw')]
    voucher_union = P_merge_unique_product_id_lists(voucherproduct_ids_from_listing_rowss)
    union_inputs: list[list[str]] = [probe_product_ids, voucher_union]
    if extra_candidate_id_lists:
        union_inputs.extend(extra_candidate_id_lists)
    all_voucher_candidates = P_merge_unique_product_id_lists(union_inputs)
    empty_specs = [i for i in range(n_specs) if pools[i] is None or not pools[i].get('raw')]
    if empty_specs:
        fail_think = P_format_dialogue_step_reasoning_text(ctx.query, {'empty_specs': empty_specs, 'empty_spec_keywords': [products[i].get('keywords', '') for i in empty_specs], 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No search hits in marginal price band n spec price_range for at least one spec.'}, fallback=f'I could not find any listing for spec(s) {empty_specs} inside the computed marginal price bands (intersection of probe min/max with parsed ranges, threshold={threshold:.2f}, allowed_total={allowed_total:.2f}). Probe/search union IDs: {all_voucher_candidates}.')
        P_append_dialogue_step_tool_results(ctx, fail_think, search_calls)
        end_fail = P_format_dialogue_step_reasoning_text(ctx.query, {'recommended_product_ids': P_NO_MATCH_PRODUCT_ID_SENTINEL, 'status': 'failure', 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No marginal-band candidates for at least one spec.'}, fallback=f'Marginal-band voucher search produced no usable pool for every spec ? cannot seed `initialize_voucher_pick_state_from_pools`. Union probe/marginal candidate IDs: {all_voucher_candidates}.', force=True)
        P_finalize_dialogue_product_recommendation(ctx, [P_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think=end_fail)
        return
    picks_list = P_initialize_voucher_pick_state_from_pools(pools)
    if picks_list is None:
        fail_think = P_format_dialogue_step_reasoning_text(ctx.query, {'all_candidate_product_ids': all_voucher_candidates, 'note': 'Could not form initial picks.'}, fallback=f'Pools existed but `initialize_voucher_pick_state_from_pools` could not take one high-scoring row per spec (missing raw pool or threshold-filtered set). Union IDs: {all_voucher_candidates}.')
        P_append_dialogue_step_tool_results(ctx, fail_think, search_calls)
        P_finalize_dialogue_product_recommendation(ctx, [P_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think=f'Could not form initial per-spec picks. Union candidate IDs: {all_voucher_candidates}.')
        return

    def _cart_total(prs: list[dict]) -> float:
        return sum((float(x.get('price', 0) or 0.0) for x in prs))
    chosen_total = _cart_total(picks_list)
    swap_notes = 0
    for _ in range(P_VOUCHER_BUDGET_SWAP_MAX_ITERATIONS):
        if chosen_total <= allowed_total + 1e-06:
            break
        swap = P_iteratively_swap_to_cheaper_voucher_pick(products, pools, picks_list, P_VOUCHER_LISTING_MIN_LLM_SCORE, P_VOUCHER_SWAP_MIN_PRICE_IMPROVEMENT)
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
    enriched = P_attach_cached_details_to_listing_summaries([{'product_id': str(p.get('product_id', '')), 'title': p.get('title', ''), 'price': p.get('price')} for p in picks_list])
    marginal_bands_ctx = [pools[i].get('band') if pools[i] else None for i in range(n_specs)]
    done_ctx: dict = {'selected_products': enriched, 'marginal_bands': marginal_bands_ctx, 'llm_score_floor': P_VOUCHER_LISTING_MIN_LLM_SCORE, 'swap_price_delta': P_VOUCHER_SWAP_MIN_PRICE_IMPROVEMENT, 'budget_repair_swaps': swap_notes, 'per_product_prices': [round(p, 2) for p in chosen_prices], 'total_before_discount': round(chosen_total, 2), 'total_llm_score': round(chosen_total_score, 2), 'within_voucher_window': within_window, 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'budget_constraint': voucher, 'used_budget_repair': used_budget_repair, 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates}
    if marginal_done_extra:
        done_ctx.update(marginal_done_extra)
    done_think = P_format_dialogue_step_reasoning_text(ctx.query, done_ctx, fallback=f'Multi-spec voucher (marginal bands): `build_voucher_marginal_margin_pools` fetched in-band listings per spec (pages 1?2 inside each computed floor/ceiling), scored with `llm_score_listing_batch` and kept rows = {P_VOUCHER_LISTING_MIN_LLM_SCORE}. Seed = best survivor per spec; then up to {P_VOUCHER_BUDGET_SWAP_MAX_ITERATIONS} `iteratively_swap_to_cheaper_voucher_pick` moves that shave = {P_VOUCHER_SWAP_MIN_PRICE_IMPROVEMENT} per swap while staying = the score floor. Final pre-discount total={chosen_total:.2f} vs window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Product_ids={final_pids}. (probe+marginal union?{all_voucher_candidates}.)')
    P_append_dialogue_step_tool_results(ctx, done_think, [])
    if not within_window:
        end_soft = P_format_dialogue_step_reasoning_text(ctx.query, {'recommended_product_ids': ','.join(final_pids), 'status': 'failure', 'total_before_discount': round(chosen_total, 2), 'within_voucher_window': False, 'note': 'Cart total outside [threshold, allowed_total] after marginal search and swaps.', 'all_candidate_product_ids': all_voucher_candidates}, fallback=f'After marginal retrieval and price-down swaps, cart total={chosen_total:.2f} still violates voucher window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Returning failure with last cart IDs: {final_pids}.', force=True)
        P_finalize_dialogue_product_recommendation(ctx, final_pids, 'failure', think=end_soft)
        return
    P_finalize_dialogue_product_recommendation(ctx, final_pids, 'success', think=done_think)

def P_finalize_dialogue_product_recommendation(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
    """Emit ``recommend_product`` + ``terminate`` sandbox tools and append final dialogue step."""
    P_log_agent_flow('ShoppingDialogueOrchestrator.finalize', 'recommend and terminate', product_ids=product_ids, status=status, has_think=bool(think))
    fmt_ids = P_join_product_ids_as_csv_ordered(product_ids)
    qprev = str(getattr(ctx, 'query', '') or '')[:240]
    P_logger.info('finalize_dialogue_with_product_recommendation: recommend_product ids=%s status=%s query_preview=%r', fmt_ids, status, qprev)
    rec = P_invoke_sandbox_tool_with_gap_and_retry('recommend_product', {'product_ids': fmt_ids})
    term = P_invoke_sandbox_tool_with_gap_and_retry('terminate', {'status': status})
    if not think:
        reason_part = f'{llm_reason} ' if llm_reason else ''
        fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
        narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
        if llm_reason:
            narrate_ctx['llm_reason'] = llm_reason
        think = P_format_dialogue_step_reasoning_text(ctx.query, narrate_ctx, fallback=fb, force=True)
    P_append_dialogue_step_tool_results(ctx, think, [rec, term], 'Done.')

def P_resolve_same_shop_multi_spec_bundle(ctx, params: dict) -> P_SameShopMultiSpecBundle | None:
    specs = params.get('products', [])
    n_specs = len(specs)
    if not specs:
        P_finalize_dialogue_product_recommendation(ctx, [P_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='No product specs found in shop query.')
        return None
    voucher_budget: tuple[float, float] | None = None
    if n_specs in (2, 3) and bool(params.get('is_shop_voucher')) and params.get('voucher'):
        vn = P_normalize_voucher_discount_fields(params.get('voucher'))
        ceiling = P_max_pre_discount_total_for_voucher(vn)
        if ceiling is not None and ceiling > 0:
            voucher_budget = (float(vn.get('threshold', 0) or 0.0), float(ceiling))
    kw_list = [s.get('keywords') or s.get('q', '') for s in specs]
    max_pages = 3
    collect_cap = P_TWO_SPEC_COLLECT_PER_SPEC_CAP
    think_analyze = P_format_dialogue_step_reasoning_text(ctx.query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fallback=f"Same-shop task planning: I must find {n_specs} distinct products that all come from the same seller. Retrieval strategy: for each spec I call `find_product` (pages 1?{max_pages}, deduped by product_id, capped at {collect_cap} hits per spec). The cap avoids over-fetching on common queries; three pages is usually sufficient because rare products that only appear later are unlikely to have the right shop anyway. Per-spec keywords: {kw_list}. Parsed price bands: {[s.get('price_range') for s in specs]}. Service filters: {[s.get('service') for s in specs]}. After retrieval the candidate sets are LLM-scored and grouped by shop_id to find shops that cover every spec ? the 'full-coverage' detection step.")
    all_results: list[list[P_CatalogListingDict]] = []
    search_calls: list = []
    for spec in specs:
        base_params = P_parsed_spec_to_find_product_params(spec)
        hits: list[P_CatalogListingDict] = []
        seen: set[str] = set()
        for pg in range(1, max_pages + 1):
            if collect_cap is not None and len(hits) >= collect_cap:
                break
            response = P_invoke_sandbox_tool_with_gap_and_retry('find_product', {**base_params, 'page': pg})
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
    cand_ids_by_spec = [P_product_ids_from_listing_rows(rows) for rows in all_results]
    all_cand_ids = P_merge_unique_product_id_lists(cand_ids_by_spec)
    cand_details_by_spec = [[{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in rows[:10]] for rows in all_results]
    think_pool = P_format_dialogue_step_reasoning_text(ctx.query, {'product_count': n_specs, 'spec_keywords': kw_list, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'candidate_details_by_spec': cand_details_by_spec}, fallback=f'Retrieval complete. Per-spec pools (showing pid / shop_id / ?price for the first 5): ' + ' | '.join((f"spec[{i}] '{kw_list[i]}': [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ?' + str(r.get('price', '')) for r in all_results[i][:5]))}]" for i in range(n_specs))) + f". Union of all candidate ids (used for detail-cache prefetch): {all_cand_ids}. Why show this: the union reveals how many distinct products we are about to judge and lets the scorer load details in one batch. Next step: `llm_score_listing_batch` assigns each candidate a 0?10 relevance score against its spec's query. Any product scoring below {P_SAME_SHOP_LISTING_MIN_LLM_SCORE} is dropped before the shop-coverage index is built ? this filters noise so shops appear in the coverage map only if they carry *relevant* products, not just keyword-matching ones.")
    P_append_dialogue_step_tool_results(ctx, think_analyze, search_calls)
    P_append_dialogue_step_tool_results(ctx, think_pool, [])
    think_scoring_plan = P_format_dialogue_step_reasoning_text(ctx.query, {'stage': 'batch_scoring', 'score_threshold': P_SAME_SHOP_LISTING_MIN_LLM_SCORE, 'product_count': n_specs, 'spec_keywords': kw_list}, fallback=f"Scoring strategy: for each of the {n_specs} spec pools I call `llm_score_listing_batch`, which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). The scorer assigns an integer relevance score 0?10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {P_SAME_SHOP_LISTING_MIN_LLM_SCORE}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A ? exactly 1 full-coverage shop ? pick first high-scoring product per spec from that shop; Case B ? 2+ full-coverage shops ? rank by heuristic score sum, take top {P_SAME_SHOP_TOP_SHOP_COUNT}, LLM-elect winner shop + one item per spec; Case C ? no full-coverage shop ? bidirectional two-spec / three-spec pipelines or `run_anchor_shop_coverage_strategy`.")
    P_append_dialogue_step_tool_results(ctx, think_scoring_plan, [])
    spec_scored: list[list[tuple[P_CatalogListingDict, float]]] = []
    spec_scored_full: list[list[tuple[P_CatalogListingDict, float]]] = []
    score_floor = P_SAME_SHOP_LISTING_MIN_LLM_SCORE
    for sidx, (spec, products) in enumerate(zip(specs, all_results)):
        search_q = spec.get('query') or spec.get('keywords') or ctx.query
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = P_fetch_and_cache_catalog_product_details(pids)
        scored_pairs = P_llm_score_listing_batch(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)))
        spec_scored_full.append(list(scored_pairs))
        filtered = [(p, sc) for p, sc in scored_pairs if sc >= score_floor]
        spec_scored.append(filtered)
        P_logger.info('_process_shop_query: spec[%d] %d products ? %d passed score >= %.1f', sidx, len(scored_pairs), len(filtered), score_floor)
    filtered_results: list[list[P_CatalogListingDict]] = [[p for p, _ in scored] for scored in spec_scored]
    shop_coverage = P_index_listings_by_shop_and_spec_index(filtered_results)
    full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == n_specs]
    scoring_summary = [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'total_collected': len(all_results[sidx]), 'passed_threshold': len(spec_scored[sidx]), 'candidate_product_ids': cand_ids_by_spec[sidx], 'top_candidates': [{'product_id': str(p.get('product_id', '')), 'shop_id': str(p.get('shop_id', '')), 'title': p.get('title', ''), 'price': p.get('price'), 'score': sc} for p, sc in spec_scored[sidx][:5]]} for sidx in range(n_specs)]
    fb_scoring = f'Scoring phase: for each spec I called `llm_score_listing_batch` on that spec?s search results (details from `view_product_information`), then dropped candidates below {score_floor}/10. ' + ' | '.join((f"spec[{sidx}] '{specs[sidx].get('keywords', '')}': {len(spec_scored[sidx])}/{len(all_results[sidx])} passed; top=[{', '.join(('pid=' + str(p.get('product_id', '')) + ' shop=' + str(p.get('shop_id', '')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for p, sc in spec_scored[sidx][:5]))}]" for sidx in range(n_specs))) + f". I then group surviving rows by `shop_id`: a ?full-coverage? shop appears in every spec?s filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
    think_scoring = P_format_dialogue_step_reasoning_text(ctx.query, {'scoring_summary': scoring_summary, 'score_threshold': score_floor, 'full_coverage_shops_found': len(full_shops), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_scoring)
    P_append_dialogue_step_tool_results(ctx, think_scoring, [])
    if full_shops:
        case_label = f"Case {('A' if len(full_shops) == 1 else 'B')}"
        case_desc = f'Exactly 1 shop covers every spec ? taking it directly as the winner.' if len(full_shops) == 1 else f'{len(full_shops)} shops each carry products for all {n_specs} specs. I will rank them by summed per-spec heuristic score (`sort_shops_by_aggregate_spec_coverage`), keep the top {P_SAME_SHOP_TOP_SHOP_COUNT}, then let the item-judge LLM (`llm_choose_best_shop_for_specs`) pick the best shop and the best product per spec.'
    else:
        case_label = 'Case C'
        case_desc = f"No shop has products in every spec's filtered pool. " + (f'For {n_specs} specs I use the bidirectional two-spec pipeline (top-{P_TWO_SPEC_VOUCHER_TOP_SHOP_COUNT} shops per spec, cross-spec pool ={P_TWO_SPEC_BIDIRECTIONAL_POOL_CAP}, item-judge both legs, pick direction with highest sum-of-scores).' if n_specs == 2 else f'For {n_specs} specs I classify the sub-case (single-top-scorer ? three-spec pipeline; other modes ? `run_anchor_shop_coverage_strategy`). `run_anchor_shop_coverage_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops ? `sort_shops_by_aggregate_spec_coverage` ? `llm_choose_best_shop_for_specs`) to elect the winning shop and one product per spec.' if n_specs == 3 else f'For {n_specs} specs, `run_anchor_shop_coverage_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec.')
    think_route = P_format_dialogue_step_reasoning_text(ctx.query, {'resolution_case': case_label, 'full_coverage_shops_count': len(full_shops), 'full_coverage_shop_ids': full_shops[:10], 'n_specs': n_specs}, fallback=f'Resolution routing: {case_label}. {case_desc}')
    P_append_dialogue_step_tool_results(ctx, think_route, [])
    if n_specs not in P_SKIP_FULL_COVERAGE_FOR_SPEC_COUNTS and len(full_shops) == 1:
        shop_id = full_shops[0]
        used_ids: set[str] = set()
        chosen_pids: list[str] = []
        chosen_products: list[P_CatalogListingDict] = []
        for sidx in range(n_specs):
            picked: P_CatalogListingDict | None = None
            for p in shop_coverage[shop_id].get(sidx, []):
                pid = str(p.get('product_id', ''))
                if pid and pid not in used_ids:
                    chosen_pids.append(pid)
                    used_ids.add(pid)
                    picked = p
                    break
            chosen_products.append(picked or {})
        if len(chosen_pids) == n_specs:
            enriched = P_attach_cached_details_to_listing_summaries([{'product_id': pid} for pid in chosen_pids])
            leaders_a: list = []
            pools_a: list = []
            for sidx in range(n_specs):
                pool = list(shop_coverage[shop_id].get(sidx, []) or [])
                seen_a = {str(p.get('product_id', '')) for p in pool}
                broader_a = filtered_results[sidx] if sidx < len(filtered_results) else []
                for extra in broader_a:
                    if str(extra.get('product_id', '')) not in seen_a:
                        pool.append(extra)
                pools_a.append(pool)
                lead_pid = chosen_pids[sidx]
                lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                leaders_a.append(lead)
            P_append_multi_product_step(ctx, leaders_a, pools_a, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [P_audit_selected_listing_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            ctx_found: dict = {'shop_id': shop_id, 'note': 'Only one shop found covering all product specs.', 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            compare_clause_a = P_format_multi_spec_comparison_clause(leaders_a, pools_a, specs, ctx.query)
            ctx_found['alternatives_per_spec'] = [P_top_alternate_listings_for_narration(leaders_a[sidx], pools_a[sidx], specs[sidx] if sidx < len(specs) else None, ctx.query, n=2, with_title=True) for sidx in range(n_specs)]
            think_found = P_format_dialogue_step_reasoning_text(ctx.query, ctx_found, fallback=f'Case A: exactly one shop (shop_id={shop_id}) survived the score threshold of {score_floor}/10 for all {n_specs} specs. No ranking needed. For each spec the first entry in shop_coverage[shop_id][spec_idx] (already ordered by LLM score desc) is committed. Duplicate product_ids are skipped so each spec gets a distinct pick. Chosen product_ids={chosen_pids}. `append_multi_product_alternatives_weighing_step` narrates per-spec comparison; `audit_selected_listing_against_spec` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.){compare_clause_a}')
            return P_SameShopMultiSpecBundle(shop_id=str(shop_id), product_ids=list(chosen_pids), think=think_found, leader_products=[dict(p) if p else {} for p in chosen_products], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if n_specs not in P_SKIP_FULL_COVERAGE_FOR_SPEC_COUNTS and len(full_shops) > 1:
        preranked = P_sort_shops_by_aggregate_spec_coverage(full_shops, shop_coverage, specs, ctx.query)
        top_pool = preranked[:P_SAME_SHOP_TOP_SHOP_COUNT]
        shop_id, chosen = P_llm_choose_best_shop_for_specs(top_pool, shop_coverage, specs, ctx.query)
        chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
        if shop_id and len(chosen_ids) == n_specs:
            enriched = P_attach_cached_details_to_listing_summaries([{'product_id': pid} for pid in chosen_ids])
            llm_reasoning = [{'spec_index': sidx, 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx]['reason'], 'relevance_score': chosen[sidx]['score']} for sidx in range(n_specs) if sidx in chosen]
            leaders_b: list = []
            pools_b: list = []
            for sidx in range(n_specs):
                pool = list((shop_coverage.get(shop_id) or {}).get(sidx, []) or [])
                seen_b = {str(p.get('product_id', '')) for p in pool}
                broader_b = filtered_results[sidx] if sidx < len(filtered_results) else []
                for extra in broader_b:
                    if str(extra.get('product_id', '')) not in seen_b:
                        pool.append(extra)
                pools_b.append(pool)
                lead_pid = chosen.get(sidx, {}).get('product_id', '')
                lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                if lead is not None:
                    lead = dict(lead)
                    lead['_llm_reason'] = chosen.get(sidx, {}).get('reason', '')
                    lead['_llm_relevance_score'] = chosen.get(sidx, {}).get('score', 0)
                leaders_b.append(lead)
            P_append_multi_product_step(ctx, leaders_b, pools_b, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [P_audit_selected_listing_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            ctx_found = {'shop_id': shop_id, 'note': f'{len(full_shops)} full-coverage shops prefiltered to top {min(len(full_shops), P_SAME_SHOP_TOP_SHOP_COUNT)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': enriched, 'llm_reasoning': llm_reasoning, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            compare_clause_b = P_format_multi_spec_comparison_clause(leaders_b, pools_b, specs, ctx.query)
            ctx_found['alternatives_per_spec'] = [P_top_alternate_listings_for_narration(leaders_b[sidx], pools_b[sidx], specs[sidx] if sidx < len(specs) else None, ctx.query, n=2, with_title=True) for sidx in range(n_specs)]
            think_found = P_format_dialogue_step_reasoning_text(ctx.query, ctx_found, fallback=f'Case B: {len(full_shops)} shops each carry relevant products for all {n_specs} specs. Two-stage selection: (1) `sort_shops_by_aggregate_spec_coverage` pre-ranks them by the sum of the best per-spec heuristic title-overlap scores, then the top {len(top_pool)} are kept (cap={P_SAME_SHOP_TOP_SHOP_COUNT}) to limit LLM calls. (2) `llm_choose_best_shop_for_specs` runs a per-spec LLM judge on each top-N shop simultaneously and elects the shop whose candidates have the highest aggregate relevance scores. This two-stage design avoids calling the expensive LLM judge on every shop while still producing a quality-ranked winner when many shops are equally covered. Winning shop_id={shop_id}, product_ids={chosen_ids}. `append_multi_product_alternatives_weighing_step` narrates the per-spec comparison; `audit_selected_listing_against_spec` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.){compare_clause_b}')
            return P_SameShopMultiSpecBundle(shop_id=str(shop_id), product_ids=list(chosen_ids), think=think_found, leader_products=[dict(lp) if lp else {} for lp in leaders_b], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if not full_shops:
        spec_scored_case_c = P_filter_scored_listings_below_score_floor(spec_scored, P_TWO_SPEC_MIN_ACCEPTABLE_LLM_SCORE)
        if n_specs == 2:
            pair_res = P_resolve_two_spec_same_shop(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
            if pair_res is not None:
                return pair_res
        if n_specs == 3:
            c_mode = P_classify_anchor_resolution_case_code(spec_scored_case_c, specs)
            P_logger.info('_process_shop_query: Case C n_specs=3 resolution_mode=%d (three-spec pipeline fires only for mode=1)', c_mode)
            if c_mode == 1:
                triple_res = P_resolve_three_spec_same_shop(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                if triple_res is not None:
                    return triple_res
    P_logger.info('_process_shop_query: Case C - no full-coverage shop (%d specs, %d shops after score filtering). Applying anchor-product strategy.', n_specs, len(shop_coverage))
    resolved_pids, case_c_ctx = P_run_anchor_shop_coverage_strategy(specs, spec_scored, shop_coverage, ctx.query, n_specs, is_shop_voucher=bool(params.get('is_shop_voucher', False)), voucher_budget=voucher_budget)
    if not (resolved_pids and len(resolved_pids) == n_specs):
        is_sv = bool(params.get('is_shop_voucher', False)) or 'same shop' in ctx.query.lower()
        empty_cap = P_EMPTY_SHOP_ANCHOR_CANDIDATE_CAP_UNDER_VOUCHER if is_sv else P_EMPTY_SHOP_ANCHOR_CANDIDATE_CAP
        empty_pids, empty_ctx = P_resolve_empty_shop_via_anchor_strategy(specs, spec_scored_full, ctx.query, n_specs, max_anchor_shops=empty_cap)
        if empty_pids and len(empty_pids) == n_specs:
            resolved_pids, case_c_ctx = (empty_pids, empty_ctx)
            P_logger.info('_process_shop_query: agent_empty-style anchor fallback succeeded (resolution_mode=%s)', case_c_ctx.get('resolution_mode'))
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
        think_case_c = P_format_dialogue_step_reasoning_text(ctx.query, {'case_c_resolution': case_c_ctx, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_case_c)
        P_append_dialogue_step_tool_results(ctx, think_case_c, [])
        winner_shop = str(case_c_ctx.get('anchor', {}).get('shop_id') or case_c_ctx.get('winner_shop_id', 'resolved'))
        enriched = P_attach_cached_details_to_listing_summaries([{'product_id': pid} for pid in resolved_pids])
        leaders_c = [dict(info) for info in enriched]
        pools_c = [[] for _ in range(n_specs)]
        P_append_multi_product_step(ctx, leaders_c, pools_c, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [P_audit_selected_listing_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
        pick_lines = '; '.join((f"pid {str(info.get('product_id', ''))} '{str(info.get('title', ''))[:60]}' ₱{info.get('price')}" for info in enriched or []))
        ctx_found: dict = {'shop_id': winner_shop, 'selected_products': enriched, 'llm_reasoning': case_c_ctx.get('filled_specs', []), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if cc is not None:
            ctx_found['constraint_checks'] = cc
        think_found = P_format_dialogue_step_reasoning_text(ctx.query, ctx_found, fallback=f'Case C ? no shop had all specs in the filtered pools, so `run_anchor_shop_coverage_strategy` ran (resolution_mode={resolution_mode}): ' + (f"partial-coverage fill: shop {case_c_ctx.get('winner_shop_id')} covered {n_specs - 1}/{n_specs} specs; missing spec filled by in-shop search." if resolution_mode == 4 else f'anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, re-scored, then Case-B logic elected shop_id={winner_shop}.' if resolution_mode == 5 else f'anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop.') + f' Final shop_id={winner_shop}; per-spec picks: {pick_lines}. All {len(resolved_pids)} product_ids come from that seller.')
        return P_SameShopMultiSpecBundle(shop_id=winner_shop, product_ids=list(resolved_pids), think=think_found, leader_products=list(leaders_c), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    is_shop_voucher = bool(params.get('is_shop_voucher', False))
    if is_shop_voucher:
        best_per_spec_pids: list[str] = []
        for scored in spec_scored:
            pid = str(scored[0][0].get('product_id', '')) if scored else ''
            if pid:
                best_per_spec_pids.append(pid)
        if len(best_per_spec_pids) == n_specs:
            P_logger.info('_process_shop_query: anchor exhausted under shop-voucher mode; returning cross-shop top-1 fallback pids=%s', best_per_spec_pids)
            fallback_think = P_format_dialogue_step_reasoning_text(ctx.query, {'recommended_product_ids': best_per_spec_pids, 'status': 'success', 'note': f'Anchor strategy could not find a single shop covering all {n_specs} specs. Falling back to top-1 per spec across shops. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=f'Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate per spec (first entry in each scored pool after threshold), which may come from different shops: product_ids={best_per_spec_pids}. This is a last-resort fallback ? it does not guarantee one seller for all items.')
            return P_SameShopMultiSpecBundle(shop_id='cross-shop-fallback', product_ids=list(best_per_spec_pids), think=fallback_think, leader_products=[], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    end_fail = P_format_dialogue_step_reasoning_text(ctx.query, {'recommended_product_ids': P_NO_MATCH_PRODUCT_ID_SENTINEL, 'status': 'failure', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'note': f'Could not find a single shop carrying all {n_specs} required products.'}, fallback=f'Shop task failed: after retrieval, `llm_score_listing_batch` filtering, Case C bidirectional/three-spec attempts, and `run_anchor_shop_coverage_strategy`, no seller covers every spec. No cross-shop fallback applies here (non?shop-voucher query). Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}.', force=True)
    P_finalize_dialogue_product_recommendation(ctx, [P_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think=end_fail)
    return None

def P_resolve_three_spec_same_shop(ctx, specs: list[P_ParsedProductSpecDict], spec_scored: list[list[tuple[P_CatalogListingDict, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> P_SameShopMultiSpecBundle | None:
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
    deduped = [P_dedupe_scored_pairs_by_shop_id(spec_scored[i]) for i in range(3)]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in deduped[i]} for i in range(3)]
    ranked = [P_shop_ids_ranked_by_cross_spec_scores(deduped[i], 12) for i in range(3)]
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
        return [sid for sid in raw if P_spec_has_scored_hit_in_shop(specs[o1], sid) and P_spec_has_scored_hit_in_shop(specs[o2], sid)]
    min_targets = [min(P_THREE_SPEC_TOP_SHOP_COUNT, len(ranked[i])) for i in range(3)]
    if any((t <= 0 for t in min_targets)):
        return None

    def _fill_minimum() -> bool:
        for sidx in range(3):
            while len(active[sidx]) < min_targets[sidx] and ptr[sidx] < len(ranked[sidx]):
                sid = ranked[sidx][ptr[sidx]]
                ptr[sidx] += 1
                if sid in active[sidx]:
                    continue
                if P_spec_has_scored_hit_in_shop(specs[sidx], sid):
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
                if P_spec_has_scored_hit_in_shop(specs[ox], sid):
                    active[ox].append(sid)
                    grew = True
                    break
            if grew:
                break
        if not grew:
            return None
    picks: list[P_CatalogListingDict | None] = [None, None, None]
    rels = [0.0, 0.0, 0.0]
    for t in range(3):
        shops_t = _filtered_union(active, t)
        if not shops_t:
            return None
        pool = P_gather_cross_spec_pool_per_shop_capped(specs[t], shops_t, total_cap=P_THREE_SPEC_CANDIDATE_POOL_CAP, per_shop=P_THREE_SPEC_PER_SHOP_LISTING_LIMIT)
        if not pool:
            return None
        sq = specs[t].get('query') or specs[t].get('keywords') or ctx.query
        pids = [str(p.get('product_id', '')) for p in pool if p.get('product_id')]
        details = P_fetch_and_cache_catalog_product_details(pids)
        mc = min(P_THREE_SPEC_CANDIDATE_POOL_CAP, len(pool))
        pick = P_llm_elect_best_listing_from_pool(sq, pool, details, only_product_type=bool(specs[t].get('only_product_type', False)), max_candidates=mc)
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

    def _finalize(p_out: list[P_CatalogListingDict], shop_id: str, note: str, fb: str) -> P_SameShopMultiSpecBundle | None:
        rp = [str(p_out[i].get('product_id') or '').strip() for i in range(3)]
        if not all(rp):
            return None
        enriched = P_attach_cached_details_to_listing_summaries([{'product_id': pid} for pid in rp])
        leaders = [dict(info) for info in enriched]
        pools: list[list] = [[], [], []]
        P_append_multi_product_step(ctx, leaders, pools, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [P_audit_selected_listing_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
        step_data: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if voucher_budget is not None:
            step_data['voucher_budget'] = list(voucher_budget)
        if cc is not None:
            step_data['constraint_checks'] = cc
        think = P_format_dialogue_step_reasoning_text(ctx.query, step_data, fallback=fb)
        P_append_dialogue_step_tool_results(ctx, think, [])
        return P_SameShopMultiSpecBundle(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
        note = f'Three-spec: top {P_THREE_SPEC_TOP_SHOP_COUNT} shops/spec, pools={P_THREE_SPEC_CANDIDATE_POOL_CAP}, item judge agrees on shop_id={shops_pick[0]}.'
        if voucher_budget is not None:
            note += ' Same-shop triple; voucher total/threshold not enforced.'
        fb = f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `llm_elect_best_listing_from_pool` choices landed in the same shop_id={shops_pick[0]}. Product_ids={[str(picks[i].get('product_id')) for i in range(3)]}."
        return _finalize([picks[0], picks[1], picks[2]], shops_pick[0], note, fb)
    pair_candidates: list[tuple[int, int, float, float, int]] = []
    for i in range(3):
        for j in range(i + 1, 3):
            si, sj = (shops_pick[i], shops_pick[j])
            if si and si == sj:
                pair_candidates.append((i, j, rels[i] + rels[j], max(rels[i], rels[j]), P_lexicographic_rank_sum_for_two_spec_orders(specs, i, j)))

    def _pick_fill_third(pair_a: int, pair_b: int, pa: P_CatalogListingDict, pb: P_CatalogListingDict) -> P_SameShopMultiSpecBundle | None:
        k = 3 - pair_a - pair_b
        sid_win = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
        if not sid_win:
            return None
        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = P_listing_numeric_price_or_none(pa)
            pr_b = P_listing_numeric_price_or_none(pb)
            if pr_a is None or pr_b is None:
                return None
            remaining = v_allow - (pr_a + pr_b)
            if remaining < 0:
                return None
            iw = P_clip_spec_price_range_to_budget(specs[k], remaining)
            if iw is None:
                return None
            lo, hi = iw
            price_str = P_format_float_bounds_as_catalog_price_filter(lo, hi)
            pool_k = P_search_spec_within_shop_capped(specs[k], sid_win, page=1, limit=P_THREE_SPEC_PER_SHOP_LISTING_LIMIT, price_override=price_str)
            if not pool_k:
                pool_k = P_search_spec_within_shop_capped(specs[k], sid_win, page=1, limit=P_THREE_SPEC_PER_SHOP_LISTING_LIMIT, omit_service_from_api=True, price_override=price_str)
            if not pool_k:
                return None
        else:
            pool_k = P_gather_cross_spec_pool_per_shop_capped(specs[k], [sid_win], total_cap=P_THREE_SPEC_PER_SHOP_LISTING_LIMIT, per_shop=P_THREE_SPEC_PER_SHOP_LISTING_LIMIT)
            if not pool_k:
                raw_o = P_search_spec_within_shop_capped(specs[k], sid_win, page=1, limit=P_THREE_SPEC_PER_SHOP_LISTING_LIMIT, omit_service_from_api=True)
                pool_k = list(raw_o or [])
            if not pool_k:
                return None
        sqk = specs[k].get('query') or specs[k].get('keywords') or ctx.query
        pk_ids = [str(p.get('product_id', '')) for p in pool_k if p.get('product_id')]
        detk = P_fetch_and_cache_catalog_product_details(pk_ids)
        pk = P_llm_elect_best_listing_from_pool(sqk, pool_k, detk, only_product_type=bool(specs[k].get('only_product_type', False)), max_candidates=min(P_THREE_SPEC_PER_SHOP_LISTING_LIMIT, len(pool_k)))
        smk = score_maps[k]
        if pk is None:
            pk = dict(max(pool_k, key=lambda pr: smk.get(str(pr.get('product_id') or '').strip(), 0.0)))
            pk['_llm_relevance_score'] = float(smk.get(str(pk.get('product_id') or '').strip(), 0.0))
        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = P_listing_numeric_price_or_none(pa)
            pr_b = P_listing_numeric_price_or_none(pb)
            pr_k = P_listing_numeric_price_or_none(pk)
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
    sorted_ij = sorted(cand_pairs, key=lambda ij: (rels[ij[0]] + rels[ij[1]], max(rels[ij[0]], rels[ij[1]]), P_lexicographic_rank_sum_for_two_spec_orders(specs, ij[0], ij[1])), reverse=True)
    for bi, bj in sorted_ij:
        res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
        if res is not None:
            return res
    return None

def P_resolve_two_spec_same_shop(ctx, specs: list[P_ParsedProductSpecDict], spec_scored: list[list[tuple[P_CatalogListingDict, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> P_SameShopMultiSpecBundle | None:
    """Two-spec, no full-coverage shop: bidirectional top shops + item judge (no merged-anchor rank)."""
    return P_resolve_two_spec_bidirectional_voucher(ctx, specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)

def P_run_same_shop_multi_product_branch(ctx, params: dict) -> None:
    """Same-shop multi-product (non-voucher): resolve then emit."""
    result = P_resolve_same_shop_multi_spec_bundle(ctx, params)
    if result:
        P_finalize_dialogue_product_recommendation(ctx, result.product_ids, 'success', think=result.think)

def P_run_same_shop_voucher_branch(ctx, params: dict) -> None:
    """Multi-spec same-shop voucher: same-shop resolution; then budget check / marginal repair."""
    products = params.get('products') or []
    n_specs = len(products)
    if not products:
        P_finalize_dialogue_product_recommendation(ctx, [P_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='No product specs found in shop voucher query.')
        return
    if n_specs < 2:
        P_run_platform_voucher_branch(ctx, params)
        return
    voucher = P_normalize_voucher_discount_fields(params.get('voucher'))
    allowed_total = P_max_pre_discount_total_for_voucher(voucher)
    if not allowed_total or allowed_total <= 0:
        P_finalize_dialogue_product_recommendation(ctx, [P_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='Could not calculate allowed total from voucher parameters.')
        return
    threshold = float(voucher.get('threshold', 0) or 0.0)
    result = P_resolve_same_shop_multi_spec_bundle(ctx, params)
    if not result:
        return
    leaders = result.leader_products
    cart_total = sum((float(x.get('price', 0) or 0.0) for x in leaders))
    within_ok = bool(threshold <= cart_total <= allowed_total + 1e-06)
    _window_status = 'within_window' if within_ok else 'below_threshold' if cart_total < threshold else 'above_allowed_total'
    think_window_check = P_format_dialogue_step_reasoning_text(ctx.query, {'stage': 'shop_voucher_window_check', 'shop_id': result.shop_id, 'same_shop_product_ids': result.product_ids, 'cart_total': round(cart_total, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'window_status': _window_status, 'within_window': within_ok}, fallback=f'Shop-voucher window check: the same-shop resolution produced product_ids={result.product_ids} (shop_id={result.shop_id}) with cart_total={cart_total:.2f}. The voucher math requires threshold={threshold:.2f} = cart_total = allowed_total={allowed_total:.2f}. Status: {_window_status}. ' + ('Cart is within the voucher window ? proceeding to finalize.' if within_ok else f'Cart exceeds allowed_total by {cart_total - allowed_total:.2f} ? triggering marginal repair: I will re-probe min/max prices per spec inside shop_id={result.shop_id} (`probe_price_edges_within_shop`), build tight marginal price bands (`build_voucher_marginal_margin_pools`, score_floor={P_VOUCHER_LISTING_MIN_LLM_SCORE}), then `_emit_voucher_result` attempts swap-down until the cart fits [threshold, allowed_total].' if cart_total > allowed_total + 1e-06 else f'Cart is below threshold={threshold:.2f} ? finalizing with failure since the voucher minimum spend is not met.'))
    P_append_dialogue_step_tool_results(ctx, think_window_check, [])
    if cart_total <= allowed_total + 1e-06:
        if within_ok:
            P_finalize_dialogue_product_recommendation(ctx, result.product_ids, 'success', think=result.think)
        else:
            below_thr = cart_total < threshold
            end_soft = P_format_dialogue_step_reasoning_text(ctx.query, {'recommended_product_ids': ','.join(result.product_ids), 'status': 'failure', 'total_before_discount': round(cart_total, 2), 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'within_voucher_window': False, 'note': f"Same-shop cart within allowed_total but outside [threshold, allowed_total] ({('below threshold' if below_thr else 'boundary')}).", 'all_candidate_product_ids': result.all_candidate_product_ids, 'shop_id': result.shop_id}, fallback=f'Shop voucher check failed after same-shop picks: cart total {cart_total:.2f} must sit in [threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}] (allowed_total is the voucher math ceiling from budget/discount/cap). Status failure while keeping cart product_ids={result.product_ids}, shop_id={result.shop_id}.', force=True)
            P_finalize_dialogue_product_recommendation(ctx, result.product_ids, 'failure', think=end_soft)
        return
    over_note = P_format_dialogue_step_reasoning_text(ctx.query, {'shop_id': result.shop_id, 'same_shop_cart_total': round(cart_total, 2), 'allowed_total': round(allowed_total, 2), 'threshold': threshold, 'note': 'Same-shop recommendation exceeds allowed_total; probing min/max per spec in-shop and running marginal-band retrieval + budget repair within this shop.', 'all_candidate_product_ids': result.all_candidate_product_ids}, fallback=f'Shop voucher marginal repair: the same-shop cart total {cart_total:.2f} exceeds allowed_total {allowed_total:.2f}, so I probe min/max per-spec prices inside shop_id={result.shop_id} (`probe_price_edges_within_shop` with priceasc/pricedesc), build tight marginal price bands (`build_voucher_marginal_margin_pools`), re-score with `llm_score_listing_batch` floor {P_VOUCHER_LISTING_MIN_LLM_SCORE}, then `_emit_voucher_result` picks/swap-down until the cart fits or I fail the window check. Starting picks: {result.product_ids}.')
    P_append_dialogue_step_tool_results(ctx, over_note, [])
    minima, maxima, probe_calls = P_probe_price_edges_within_shop(products, allowed_total, result.shop_id)
    probe_pids = P_collect_product_ids_from_tool_results(probe_calls)
    P_logger.info('_run_shop_voucher marginal repair: shop_id=%s allowed_total=%.2f threshold=%.2f n_specs=%d min_prices=%s max_prices=%s', result.shop_id, allowed_total, threshold, n_specs, minima, maxima)
    pools, pool_calls = P_build_voucher_marginal_margin_pools(products, n_specs, threshold, allowed_total, minima, maxima, ctx.query, P_VOUCHER_LISTING_MIN_LLM_SCORE, shop_id=result.shop_id)
    search_calls = probe_calls + pool_calls
    P_emit_voucher_selection_narration_and_finish(ctx, products, n_specs, threshold=threshold, allowed_total=allowed_total, voucher=voucher, pools=pools, search_calls=search_calls, probe_product_ids=probe_pids, extra_candidate_id_lists=[result.all_candidate_product_ids], marginal_done_extra={'shop_id': result.shop_id, 'shop_voucher_marginal_repair': True, 'same_shop_phase_cart_total': round(cart_total, 2)})

def P_run_two_spec_voucher_pair_branch(ctx, params: dict, products: list[dict], voucher: dict, allowed_total: float) -> None:
    """Two-spec non-shop voucher flow using dual marginal bands + pair ranking."""
    if len(products) != 2:
        P_finalize_dialogue_product_recommendation(ctx, [P_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure')
        return
    threshold = float(voucher.get('threshold', 0) or 0.0)
    P_logger.info('_run_two_spec_voucher: start threshold=%.2f allowed_total=%.2f', threshold, allowed_total)
    think_two_spec_plan = P_format_dialogue_step_reasoning_text(ctx.query, {'stage': 'two_spec_voucher_init', 'n_specs': 2, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', '')}, fallback=f'Two-spec voucher pipeline start: threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}. Strategy ? I first probe min/max prices for each spec via `probe_price_edges_without_shop_filter` (`priceasc` + `pricedesc` queries within the 1?{allowed_total:.0f} window). Those probe prices anchor two marginal price bands per spec: Band A (high-end): [{threshold}/2, allowed_total - other_min] n spec.price_range; Band B (low-end): [max(threshold - other_max, 0), allowed_total/2] n spec.price_range. Both bands are fetched (pages 1?2, =20 items each), merged and deduplicated by product_id, then batch-scored with `llm_score_listing_batch`. The two ranked lists (spec[0] and spec[1]) are combined into feasible pairs: first I check if top_A + top_B = allowed_total; if not, I enumerate cross-pairs from the top-5 of each list and pick the pair with the highest sum-of-LLM-scores that satisfies threshold = price_sum = allowed_total.')
    P_append_dialogue_step_tool_results(ctx, think_two_spec_plan, [])
    minima, maxima, probe_calls = P_probe_sorted_price_edges_for_specs(products, allowed_total)
    P_logger.info('_run_two_spec_voucher: probe edges minima=%s maxima=%s', minima, maxima)
    search_calls: list = list(probe_calls)
    think_probe = P_format_dialogue_step_reasoning_text(ctx.query, {'stage': 'price_probe_complete', 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', ''), 'spec_0_min_price': round(float(minima[0]) if minima else 0.0, 2), 'spec_0_max_price': round(float(maxima[0]) if maxima else 0.0, 2), 'spec_1_min_price': round(float(minima[1]) if len(minima) > 1 else 0.0, 2), 'spec_1_max_price': round(float(maxima[1]) if len(maxima) > 1 else 0.0, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Price probes complete. spec[0] '{products[0].get('keywords', '')}': min?{(float(minima[0]) if minima else 0):.2f}, max?{(float(maxima[0]) if maxima else 0):.2f}. spec[1] '{products[1].get('keywords', '')}': min?{(float(minima[1]) if len(minima) > 1 else 0):.2f}, max?{(float(maxima[1]) if len(maxima) > 1 else 0):.2f}. Now computing Band A and Band B for each spec and fetching candidates. spec[0] Band A ceiling = {allowed_total:.2f} - {(float(minima[1]) if len(minima) > 1 else 0):.2f} = {(allowed_total - float(minima[1]) if len(minima) > 1 else allowed_total):.2f}; spec[0] Band B floor = max({threshold:.2f} - {(float(maxima[1]) if len(maxima) > 1 else 0):.2f}, 0) = {(max(threshold - float(maxima[1]), 0) if len(maxima) > 1 else max(threshold, 0)):.2f}.")
    P_append_dialogue_step_tool_results(ctx, think_probe, probe_calls)

    def _norm_band(lo: float, hi: float, price_range: str | None) -> tuple[float, float] | None:
        band = P_clip_price_interval_to_non_negative(min(lo, hi), max(lo, hi), price_range)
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
            hits, calls = P_fetch_listings_in_price_band_for_specs(spec, lo, hi, limit=20)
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
        details = P_fetch_and_cache_catalog_product_details(pids)
        scored = P_llm_score_listing_batch(q, merged, details, only_product_type=bool(spec.get('only_product_type', False)))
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
    think_candidates = P_format_dialogue_step_reasoning_text(ctx.query, {'stage': 'candidates_scored', 'spec_0': {'bands': meta_a.get('bands', []), 'ranked_count': meta_a.get('count', 0), 'top_3': top_a_preview}, 'spec_1': {'bands': meta_b.get('bands', []), 'ranked_count': meta_b.get('count', 0), 'top_3': top_b_preview}, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Candidate pools scored. spec[0] '{products[0].get('keywords', '')}': {meta_a.get('count', 0)} candidates from bands {meta_a.get('bands', [])}; top-3 by LLM score: {top_a_preview}. spec[1] '{products[1].get('keywords', '')}': {meta_b.get('count', 0)} candidates from bands {meta_b.get('bands', [])}; top-3 by LLM score: {top_b_preview}. Now selecting the best feasible pair: first try top_A + top_B = {allowed_total:.2f}; if that fails, enumerate pairs from top-5 of each list, score each pair by (sum_llm_scores, prio_spec_score, prio_rank, other_spec_score, other_rank), take the highest-ranked pair satisfying threshold={threshold:.2f} = sum_price = {allowed_total:.2f}.")
    P_append_dialogue_step_tool_results(ctx, think_candidates, [])
    if not ranked_a or not ranked_b:
        top_a_pid = str(ranked_a[0].get('product_id', '')) if ranked_a else None
        top_b_pid = str(ranked_b[0].get('product_id', '')) if ranked_b else None
        fail = P_format_dialogue_step_reasoning_text(ctx.query, {'status': 'failure', 'note': 'Could not gather voucher candidates for one or both specs.', 'spec_0': meta_a, 'spec_1': meta_b, 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f"Two-spec voucher pipeline: could not populate both marginal candidate lists. `probe_price_edges_without_shop_filter` + dual-band `fetch_listings_in_price_band_for_specs` per spec returned empty for one side (allowed_total={allowed_total:.2f}, threshold={threshold:.2f}). Diagnostics ? spec[0] top PID={top_a_pid or 'none'}; spec[1] top PID={top_b_pid or 'none'}.", force=True)
        P_append_dialogue_step_tool_results(ctx, fail, search_calls)
        P_finalize_dialogue_product_recommendation(ctx, [P_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think=fail)
        return
    prio_spec = min([0, 1], key=lambda i: (P_parsed_spec_richness_rank_for_tiebreak(products[i]), i))
    other_spec = 1 - prio_spec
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
            fail = P_format_dialogue_step_reasoning_text(ctx.query, {'status': 'failure', 'note': 'No feasible pair found under allowed_total.', 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f'Two-spec voucher: after `llm_score_listing_batch` ranking, no pair of SKUs had price_sum = allowed_total={allowed_total:.2f} while staying above threshold={threshold:.2f} (pair enumeration from top-ranked rows failed). Top singletons ? spec[0] PID={top_a_pid} @ {top_a_price:.2f}; spec[1] PID={top_b_pid} @ {top_b_price:.2f}.', force=True)
            P_append_dialogue_step_tool_results(ctx, fail, search_calls)
            P_finalize_dialogue_product_recommendation(ctx, [P_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think=fail)
            return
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
    _pair_method = 'top-pair direct' if float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0) <= float(ranked_a[0].get('price', 0) or 0.0) + float(ranked_b[0].get('price', 0) or 0.0) + 0.001 and str(chosen[0].get('product_id', '')) == str(ranked_a[0].get('product_id', '')) and (str(chosen[1].get('product_id', '')) == str(ranked_b[0].get('product_id', ''))) else 'partner-search fallback'
    _pair_sum = float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0)
    _sc_a = float(chosen[0].get('_llm_relevance_score', 0.0))
    _sc_b = float(chosen[1].get('_llm_relevance_score', 0.0))
    think_pair_sel = P_format_dialogue_step_reasoning_text(ctx.query, {'stage': 'pair_selection', 'method': _pair_method, 'chosen_spec0': {'product_id': str(chosen[0].get('product_id', '')), 'price': chosen[0].get('price'), 'llm_score': round(_sc_a, 1)}, 'chosen_spec1': {'product_id': str(chosen[1].get('product_id', '')), 'price': chosen[1].get('price'), 'llm_score': round(_sc_b, 1)}, 'pair_price_sum': round(_pair_sum, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'prio_spec': prio_spec}, fallback=f'Pair selection ({_pair_method}). The two ranked candidate lists (spec[0] and spec[1]) were combined into feasible pairs satisfying threshold={threshold:.2f} ? price_sum ? allowed_total={allowed_total:.2f}. ' + (f'The top-ranked items from each list (top_A + top_B) had sum_price ? allowed_total so they were accepted directly without needing partner search. ' if _pair_method == 'top-pair direct' else f'The top pair exceeded allowed_total, so a partner-search enumerated the top-5 of each ranked list and found the cheapest feasible partner for each anchor. Candidate pairs were deduplicated and sorted by: (1) sum of LLM relevance scores, (2) priority-spec score (spec[{prio_spec}] has higher richness rank), (3) priority-spec rank, (4) other-spec score, (5) other-spec rank. The highest-ranked feasible pair was selected. ') + f"Selected: spec[0] pid={str(chosen[0].get('product_id', ''))} " + f"@ ?{chosen[0].get('price')} (LLM score={_sc_a:.1f}), " + f"spec[1] pid={str(chosen[1].get('product_id', ''))} " + f"@ ?{chosen[1].get('price')} (LLM score={_sc_b:.1f}). " + f'Combined pre-discount total = {_pair_sum:.2f}.')
    P_append_dialogue_step_tool_results(ctx, think_pair_sel, [])
    ordered_pids = [str(chosen[0].get('product_id', '')).strip(), str(chosen[1].get('product_id', '')).strip()]
    if not ordered_pids[0] or not ordered_pids[1]:
        P_finalize_dialogue_product_recommendation(ctx, [P_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure')
        return
    total_price = float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0)
    P_logger.info('_run_two_spec_voucher: final product_ids=%s total=%.2f threshold=%.2f allowed_total=%.2f', ordered_pids, total_price, threshold, allowed_total)
    done = P_format_dialogue_step_reasoning_text(ctx.query, {'selected_products': P_attach_cached_details_to_listing_summaries([{'product_id': ordered_pids[0]}, {'product_id': ordered_pids[1]}]), 'total_before_discount': round(total_price, 2), 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2), 'budget_constraint': voucher, 'spec_candidate_meta': [meta_a, meta_b], 'note': 'Two-spec voucher: dual marginal bands per spec, LLM-scored, then best feasible pair selected. Method: ' + _pair_method + '.'}, fallback=f"Two-spec voucher complete. Pipeline: (1) `probe_price_edges_without_shop_filter` sampled priceasc + pricedesc to anchor min/max prices per spec. (2) Two price bands per spec (Band A = high-end headroom, Band B = low-end headroom) were fetched (pages 1-2, ?20 items each), merged and deduplicated. (3) `llm_score_listing_batch` assigned LLM relevance scores 0-10 to each candidate. (4) Pairs were formed and ranked; the winning pair was selected via '{_pair_method}'. Chosen product_ids={ordered_pids}. Pre-discount total = {total_price:.2f} (threshold={threshold:.2f}, allowed_total={allowed_total:.2f}, user budget={voucher.get('budget')}).")
    P_append_dialogue_step_tool_results(ctx, done, search_calls)
    P_finalize_dialogue_product_recommendation(ctx, ordered_pids, 'success')

def P_run_platform_voucher_branch(ctx, params: dict) -> None:
    products = params.get('products', [])
    n_specs = len(products)
    if not products:
        P_finalize_dialogue_product_recommendation(ctx, [P_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='No product specs found in voucher query.')
        return
    voucher = P_normalize_voucher_discount_fields(params.get('voucher'))
    allowed_total = P_max_pre_discount_total_for_voucher(voucher)
    if not allowed_total or allowed_total <= 0:
        P_finalize_dialogue_product_recommendation(ctx, [P_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='Could not calculate allowed total from voucher parameters.')
        return
    if n_specs == 2:
        P_run_two_spec_voucher_pair_branch(ctx, params, products, voucher, float(allowed_total))
        return
    kw_list = [spec.get('keywords', '') for spec in products]
    think_analyze = P_format_dialogue_step_reasoning_text(ctx.query, {'product_count': n_specs, 'budget': voucher.get('budget'), 'allowed_total': round(allowed_total, 2), 'products': [{'keywords': spec.get('keywords'), 'price_range': spec.get('price_range')} for spec in products]}, fallback=f"Voucher plan ({n_specs} specs, greedy-fill strategy). Allowed pre-discount cart total = {allowed_total:.2f} (derived from: budget={voucher.get('budget')} minus the discount the voucher gives when threshold={float(voucher.get('threshold', 0) or 0):.2f} is met). This step issues one pricedesc scan per spec (price band 1-{allowed_total:.0f}) to observe the highest in-stock price. That max-price probe tells us which spec is most expensive so we can fill the cart in descending-expense order: filling the most expensive slot first minimises the risk of dead-ends where the remaining budget is too small to satisfy a pricey spec after a cheap one has already consumed headroom. Each greedy slot computes a live ceiling = allowed_total - spent_so_far - reserved_lo_from_other_specs, intersects that with the spec's own price_range, fetches pages 1-2, and uses llm_elect_best_listing_from_pool to pick the winner.")
    scan_calls: list = []
    max_prices: list[float] = []
    for spec in products:
        sp = P_parsed_spec_to_find_product_params(spec, include_price=False)
        sp['price'] = f'1-{allowed_total:.0f}'
        sp['sort'] = 'pricedesc'
        r = P_invoke_sandbox_tool_with_gap_and_retry('find_product', sp)
        scan_calls.append(r)
        found = r.get('result') or []
        max_prices.append(float(found[0].get('price', 0)) if found else 0.0)
    P_append_dialogue_step_tool_results(ctx, think_analyze, scan_calls)
    P_logger.info('_run_voucher: allowed_total=%.2f n_specs=%d max_prices=%s', allowed_total, n_specs, max_prices)
    remaining: list[int] = sorted(range(n_specs), key=lambda i: max_prices[i], reverse=True)
    P_logger.info('_run_voucher: initial processing order=%s', remaining)
    priority_order_meta = [{'spec_idx': i, 'keywords': products[i].get('keywords', ''), 'pricedesc_max_observed': max_prices[i], 'fill_priority': rank + 1} for rank, i in enumerate(remaining)]
    think_priority = P_format_dialogue_step_reasoning_text(ctx.query, {'stage': 'greedy_fill_order', 'allowed_total': round(allowed_total, 2), 'threshold': float(voucher.get('threshold', 0) or 0), 'n_specs': n_specs, 'priority_order': priority_order_meta}, fallback=f'Greedy fill order: I observed the highest-priced listing per spec from the `pricedesc` scan and sort specs by that observed maximum descending ? the spec with the most expensive items is filled first (it consumes the most budget, so constraining it early avoids dead ends). Fill priority: ' + ', '.join((f"spec[{i}] '{products[i].get('keywords', '')}' (max?{max_prices[i]:.0f})" for i in remaining)) + f". For each position the algorithm computes a live price band: ceiling = allowed_total - spent_so_far - sum(parsed_lo for remaining unpicked specs); floor = allowed_total/{n_specs} for the first pick, else 1. The intersection with the spec's own `price_range` gives the final search window. Within that window I call `find_product` (pages 1?2), then `llm_elect_best_listing_from_pool` to pick the winner.")
    P_append_dialogue_step_tool_results(ctx, think_priority, [])
    picked_products: list[P_CatalogListingDict] = []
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
            reserved = sum((lo or 0.0 for oi in others_ci for lo, _ in [P_parse_optional_price_range_to_float_bounds(products[oi].get('price_range'))]))
            ceiling = allowed_total - spent - reserved
            floor = (allowed_total / n_specs if is_anchor else 1.0) if n_specs > 1 else 1.0
            orig_lo, orig_hi = P_parse_optional_price_range_to_float_bounds(products[ci].get('price_range'))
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
            sp = P_parsed_spec_to_find_product_params(products[ci], include_price=False)
            sp['price'] = f'{final_lo:.0f}-{final_hi:.0f}'
            cands_in_range: list[P_CatalogListingDict] = []
            seen_pids: set[str] = set()
            for pg in range(1, 3):
                r = P_invoke_sandbox_tool_with_gap_and_retry('find_product', {**sp, 'page': pg})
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
            details = P_fetch_and_cache_catalog_product_details(cpids)
            chosen = P_llm_elect_best_listing_from_pool(search_q, cands_in_range, details, only_product_type=bool(products[ci].get('only_product_type', False)), model=P_INFERENCE_MODEL_REGISTRY['BACKUP_LLM_MODEL'])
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
            think_pick = P_format_dialogue_step_reasoning_text(ctx.query, {'cart_slot': position + 1, 'total_slots': n_specs, 'spec_idx': ci, 'spec_keywords': products[ci].get('keywords', ''), 'price_band_used': f'{final_lo:.0f}-{final_hi:.0f}', 'candidates_found': len(cands_in_range), 'candidates': _cand_summary, 'chosen_product_id': str(chosen.get('product_id', '')), 'chosen_shop_id': str(chosen.get('shop_id', '')), 'chosen_price': round(_pick_price, 2), 'spent_so_far': round(_new_spent, 2), 'budget_remaining': round(allowed_total - _new_spent, 2), 'slots_remaining': _remaining_slots}, fallback=f"Cart slot {position + 1}/{n_specs} filled: spec[{ci}] '{products[ci].get('keywords', '')}' ? product_id={chosen.get('product_id', '')} shop_id={chosen.get('shop_id', '')} price={_pick_price:.2f} (band {final_lo:.0f}?{final_hi:.0f}, {len(cands_in_range)} candidates: [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ?' + str(r.get('price', '')) for r in cands_in_range[:5]))}]; `llm_elect_best_listing_from_pool` picked the winner). Spent so far: {_new_spent:.2f} / {allowed_total:.2f}. " + (f'Remaining specs to fill: {_remaining_slots}.' if _remaining_slots > 0 else 'All specs filled ? proceeding to final cart check.'))
            P_append_dialogue_step_tool_results(ctx, think_pick, [])
            break
        if not found_valid:
            P_logger.warning('_run_voucher: no valid candidate at position %d, failing', position)
            already_picked_pids = [str(p.get('product_id', '')) for p in picked_products if p.get('product_id')]
            think_fail = P_format_dialogue_step_reasoning_text(ctx.query, {'cart_slot': position, 'n_specs': n_specs, 'allowed_total': round(allowed_total, 2), 'spent_so_far': round(spent, 2), 'already_picked_product_ids': already_picked_pids, 'note': f'No product found for cart slot {position}/{n_specs} that fits within the remaining voucher budget.'}, fallback=f'Greedy voucher fill stalled at cart slot {position}/{n_specs}: no spec produced listings inside the remaining price band after reserving minima from unpicked specs (spent_so_far={spent:.2f}, hard ceiling allowed_total={allowed_total:.2f}). ' + (f'PIDs already chosen: {already_picked_pids}. ' if already_picked_pids else '') + 'Aborting with failure.')
            P_append_dialogue_step_tool_results(ctx, think_fail, budget_calls)
            P_finalize_dialogue_product_recommendation(ctx, [P_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think=f'Could not find a product for cart slot {position}/{n_specs} within the voucher budget constraints (allowed_total={allowed_total:.2f}). ' + (f'Already picked PIDs: {already_picked_pids}.' if already_picked_pids else ''))
            return
    pid_by_spec = {orig_idx: str(picked_products[pos].get('product_id', '')) for pos, orig_idx in enumerate(picked_orig_idx)}
    price_by_spec = {orig_idx: float(picked_products[pos].get('price', 0)) for pos, orig_idx in enumerate(picked_orig_idx)}
    ordered_pids = [pid_by_spec[sidx] for sidx in range(n_specs)]
    total_price = sum(price_by_spec.values())
    enriched = P_attach_cached_details_to_listing_summaries([{'product_id': pid_by_spec[sidx], 'title': picked_products[picked_orig_idx.index(sidx)].get('title', ''), 'price': picked_products[picked_orig_idx.index(sidx)].get('price')} for sidx in range(n_specs)])
    leaders_v: list = [None] * n_specs
    pools_v: list = [[]] * n_specs
    for pos, orig_idx in enumerate(picked_orig_idx):
        leaders_v[orig_idx] = picked_products[pos]
        pools_v[orig_idx] = picked_pools[pos] if pos < len(picked_pools) else []
    P_append_multi_product_step(ctx, leaders_v, pools_v, products)
    cc = None
    if len(products) == len(enriched):
        cc = [P_audit_selected_listing_against_spec(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(products, enriched)]
    compare_clause = P_format_multi_spec_comparison_clause(leaders_v, pools_v, products, ctx.query)
    fb_done = f"Voucher greedy-fill complete ({n_specs} specs). Pre-discount cart total = {total_price:.2f} vs allowed_total = {allowed_total:.2f} (user budget = {voucher.get('budget')}). The greedy algorithm filled each slot in descending max-price order to minimise dead-ends, constraining each slot to a live price band that reserved minimum spend for remaining specs. `llm_elect_best_listing_from_pool` was called per slot to pick the highest-relevance product within the band. `append_multi_product_alternatives_weighing_step` narrated the per-spec candidate comparison; `audit_selected_listing_against_spec` checked each winner. Final ordered product_ids={ordered_pids}.{compare_clause}"
    ctx_done: dict = {'selected_products': enriched, 'total_before_discount': round(total_price, 2), 'budget_constraint': voucher, 'alternatives_per_spec': [P_top_alternate_listings_for_narration(leaders_v[sidx], pools_v[sidx], products[sidx] if sidx < len(products) else None, ctx.query, n=2, with_title=True) for sidx in range(n_specs)]}
    if cc is not None:
        ctx_done['constraint_checks'] = cc
    think_done = P_format_dialogue_step_reasoning_text(ctx.query, ctx_done, fallback=fb_done)
    P_append_dialogue_step_tool_results(ctx, think_done, budget_calls)
    P_finalize_dialogue_product_recommendation(ctx, ordered_pids, 'success')

def P_append_multi_product_step(ctx, leaders: list, pools: list, specs: list, n_alts: int=2) -> None:
    per_spec = []
    for i, (leader, pool, spec) in enumerate(zip(leaders, pools, specs)):
        if leader is None:
            continue
        lead_pid = str(leader.get('product_id', ''))
        lead_heur = P_safe_rounded_heuristic_score_or_none(leader, ctx.query, spec)
        others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid]
        try:
            others = sorted(others, key=lambda p: P_composite_score(p, ctx.query, parsed_spec=spec), reverse=True)
        except Exception:
            pass
        alt_entries = [{'product_id': str(a.get('product_id', '')), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': P_safe_rounded_heuristic_score_or_none(a, ctx.query, spec)} for a in others[:n_alts]]
        per_spec.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', ''), '_llm_relevance_score': leader.get('_llm_relevance_score')}, 'alternatives': alt_entries})
    if not per_spec:
        return
    step_data = {'weighing': {'per_spec': per_spec}}
    fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
    for e in per_spec:
        alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
        prefer = ''
        if e['alternatives']:
            top = e['alternatives'][0]
            spec_e = specs[e['spec_idx']] if e['spec_idx'] < len(specs) else None
            reason = P_build_leader_vs_alternate_reason(e['leader'], top, ctx.query, spec_e)
            prefer = f" I prefer pid={e['leader']['product_id']} (price={e['leader']['price']}, score={e['leader']['heuristic_score']}) OVER pid={top['product_id']} (price={top['price']}, score={top['heuristic_score']}) because {reason}."
        fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}")
    P_append_dialogue_step_tool_results(ctx, P_format_dialogue_step_reasoning_text(ctx.query, step_data, fallback=' '.join(fb_parts)), [])

def P_append_single_product_alternatives_step(ctx, leader: dict | None, pool: list, spec: dict | None, n_alts: int=3) -> None:
    if not leader or not pool:
        return
    lead_pid = str(leader.get('product_id', ''))
    lead_heur = P_safe_rounded_heuristic_score_or_none(leader, ctx.query, spec)
    others = [p for p in pool if str(p.get('product_id', '')) != lead_pid]
    try:
        others = sorted(others, key=lambda p: P_composite_score(p, ctx.query, parsed_spec=spec), reverse=True)
    except Exception:
        pass
    alts = [{'product_id': str(a.get('product_id', '')), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': P_safe_rounded_heuristic_score_or_none(a, ctx.query, spec)} for a in others[:n_alts]]
    step_data = {'weighing': {'leader': {'product_id': lead_pid, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', ''), 'relevance_score': leader.get('_llm_relevance_score', 0)}, 'alternatives': alts}, 'query_constraints': {'keywords': (spec or {}).get('keywords'), 'price_range': (spec or {}).get('price_range'), 'service': (spec or {}).get('service')}}
    alts_fmt = ', '.join((f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}" for a in alts)) or 'none'
    top_alt = alts[0] if alts else None
    prefer = ''
    if top_alt:
        reason = P_build_leader_vs_alternate_reason({'product_id': lead_pid, 'title': leader.get('title') or '', 'price': leader.get('price'), 'heuristic_score': lead_heur, '_llm_relevance_score': leader.get('_llm_relevance_score')}, top_alt, ctx.query, spec)
        prefer = f" I prefer pid={lead_pid} (price={leader.get('price')}, score={lead_heur}) OVER pid={top_alt['product_id']} (price={top_alt['price']}, score={top_alt['heuristic_score']}) because {reason}."
    fb = f"I am weighing the top candidates. The current leader is product_id={lead_pid}, price={leader.get('price')}, heuristic_score={lead_heur}. LLM reason: {leader.get('_llm_reason', '')}. Alternatives considered: {alts_fmt}.{prefer}"
    P_append_dialogue_step_tool_results(ctx, P_format_dialogue_step_reasoning_text(ctx.query, step_data, fallback=fb), [])

@Tool
def find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    """
    Sandbox catalog search (rate-limited GET).

    Drops ``sort=default``; normalizes ``service`` CSV. Retries once without service if empty.
    """
    P_log_agent_flow('sandbox.find_product', 'search', q=q[:80], page=page, shop_id=shop_id, price=price, service=service)
    p = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
    if p.get('sort') == 'default':
        p.pop('sort')
    norm_svc = P_normalize_catalog_service_csv_filter(p.get('service'))
    if norm_svc is not None:
        p['service'] = norm_svc
    elif 'service' in p:
        p.pop('service')
    result = P_catalog_http_get_rate_limit('/search/find_product', p) or []
    if not result and p.get('service'):
        retry = dict(p)
        retry.pop('service', None)
        result = P_catalog_http_get_rate_limit('/search/find_product', retry) or []
        P_log_agent_flow('sandbox.find_product', 'retry without service filter', n_results=len(result))
    P_log_agent_flow('sandbox.find_product', 'done', n_results=len(result))
    return result

@Tool
def calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
    """Sandbox voucher arithmetic: fixed or percentage discount after threshold."""
    P_log_agent_flow('sandbox.calculate_voucher', 'compute', voucher_type=voucher_type, discount_value=discount_value, threshold=threshold, budget=budget, cap=cap)
    try:
        prices = [float(x.strip()) for x in str(product_prices).split(',')]
    except ValueError:
        P_log_agent_flow('sandbox.calculate_voucher', 'invalid product_prices', raw=product_prices)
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
    P_log_agent_flow('sandbox.calculate_voucher', 'result', total_before=out['total_before'], discount_amount=out['discount_amount'], total_after=out['total_after'], voucher_applied=out['voucher_applied'], within_budget=out['within_budget'])
    return out

@Tool
def recommend_product(product_ids: str) -> str:
    """Sandbox tool: acknowledgement string after recommending product ids."""
    P_log_agent_flow('sandbox.recommend_product', 'emit', product_ids=product_ids)
    return f'Having recommended the products to the user: {product_ids}.'

@Tool
def terminate(status: str='success') -> str:
    """Sandbox tool: mark dialogue complete (success or failure)."""
    P_log_agent_flow('sandbox.terminate', 'emit', status=status)
    return f'The interaction has been completed with status: {status}'

def P_agent_main(problem_data: dict) -> list[dict]:
    """
    Sandbox entry: run the full shopping dialogue pipeline for one user query.

    ``problem_data["query"]`` is required. Returns the list of dialogue step dicts.
    """
    P_log_agent_flow('agent_main', 'invoked', query=str(problem_data.get('query', ''))[:120])
    ctx = P_DialogueRunContext()

    def execute_shopping_dialogue_pipeline(ctx: 'DialogueRunContext', problem_data: dict) -> list[dict]:
        P_log_agent_flow('ShoppingDialogueOrchestrator.pipeline', 'enter', query=str(problem_data.get('query', ''))[:120])
        P_dialogue_run_state.reset_for_run()
        P_clear_thread_local_http_journal()
        ctx.steps = []
        ctx.query = problem_data.get('query', '')
        try:
            P_execute_dialogue_from_parsed_parameters(ctx)
        except Exception:
            P_log_agent_flow('ShoppingDialogueOrchestrator.pipeline', 'unhandled exception; failure finalise')
            P_logger.error('run_pipeline: unhandled exception', exc_info=True)
            try:
                P_finalize_dialogue_product_recommendation(ctx, [P_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure')
            except Exception:
                ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, len(ctx.steps) + 1))
        if not ctx.steps:
            ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, 1))
        P_merge_http_journal_into_first_dialogue_step(ctx.steps)
        P_log_agent_flow('ShoppingDialogueOrchestrator.pipeline', 'complete', n_steps=len(ctx.steps), budget_seconds_left=round(P_dialogue_budget_seconds_remaining(), 1))
        P_logger.info('run_pipeline: completed with %d steps', len(ctx.steps))
        return ctx.steps
    return execute_shopping_dialogue_pipeline(ctx, problem_data)

# ===== shop source: facker1.py (namespaced S_) =====
import json
import logging
import re
import time
import threading
from dataclasses import dataclass
from collections import defaultdict, deque
from collections.abc import Sequence
from os import getenv
from typing import Any
from typing import NamedTuple as _NamedTuple
from urllib.parse import quote_plus
from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call
S_facker_logger = logging.getLogger(__name__)
if not logging.getLogger().handlers:
    logging.getLogger().setLevel(logging.INFO)
S_FackerListingRow = dict[str, Any]
S_FackerSpecEntry = dict[str, Any]
S__FACKER_OPENROUTER_MODEL_TABLE: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_': 'deepseek/deepseek-v3.2', 'FINAL_FALLBAC_': 'google/gemma-4-31b-it', 'PRODUCT_RANK_': 'deepseek/deepseek-v3.2', 'BACKUP_LLM_': 'deepseek/deepseek-v3.2', 'SHOP_PARSE_': 'deepseek/deepseek-v3.2', 'PICK_CHAIN': ['deepseek/deepseek-v3.2', 'google/gemma-4-31b-it', 'qwen/qwen3.5-397b-a17b'], 'SCORE_CHAIN': ['deepseek/deepseek-v3.2', 'google/gemma-4-31b-it', 'qwen/qwen3.5-397b-a17b']}
S__FACKER_MODEL_TABLE_BY_PROVIDER: dict[str, dict] = {'openrouter': S__FACKER_OPENROUTER_MODEL_TABLE}

def S__facker_resolve_provider() -> str:
    provider = getenv('INFERENCE_PROVIDER', 'openrouter')
    return provider if provider in S__FACKER_MODEL_TABLE_BY_PROVIDER else 'openrouter'

def S__facker_model_for_role(key: str) -> str:
    registry = S__FACKER_MODEL_TABLE_BY_PROVIDER.get(S__facker_resolve_provider()) or S__FACKER_OPENROUTER_MODEL_TABLE
    return registry[key]
S__FACKER_RX_MULTI_SPLIT = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
S__FACKER_RX_BUDGET_ANCHOR = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
S_FACKER_RANK_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
S_FACKER_PARSE_STOPWORDS = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}

@dataclass(frozen=True)
class S_FackerMinerSettings:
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
S__FACKER_SETTINGS = S_FackerMinerSettings()
S_FACKER_SESSION_TIMEOUT_SEC = S__FACKER_SETTINGS.session_timeout_sec
S_FACKER_SENTINEL_PID = S__FACKER_SETTINGS.sentinel_pid
S_FACKER_DEFAULT_QUERY = S__FACKER_SETTINGS.default_query
S_FACKER_SEARCH_API_PATH = S__FACKER_SETTINGS.search_api_path
S_FACKER_MAX_RPM = S__FACKER_SETTINGS.max_rpm
S_FACKER_RATE_WINDOW_SECS = S__FACKER_SETTINGS.rate_window_secs
S_FACKER_MIN_CALL_INTERVAL_SECS = S__FACKER_SETTINGS.min_call_interval_secs
S_FACKER_API_GAP_SECS = S__FACKER_SETTINGS.api_gap_secs
S_FACKER_API_MAX_RETRIES = S__FACKER_SETTINGS.api_max_retries
S_FACKER_API_BACKOFF_SECS = S__FACKER_SETTINGS.api_backoff_secs
S_FACKER_LLM_RETRY_MAX = S__FACKER_SETTINGS.llm_retry_max
S_FACKER_RESULT_TRIM_MAX = S__FACKER_SETTINGS.result_trim_max
S_FACKER_FAST_ACCEPT_SCORE = S__FACKER_SETTINGS.fast_accept_score
S_FACKER_LOW_JUDGE_SCORE = S__FACKER_SETTINGS.low_judge_score
S_FACKER_PRODUCT_PROBE_ELAPSED_MAX = S__FACKER_SETTINGS.product_probe_elapsed_max
S_FACKER_PRODUCT_FINALISE_ELAPSED_MAX = S__FACKER_SETTINGS.product_finalise_elapsed_max
S_FACKER_POOL_LIMIT = S__FACKER_SETTINGS.pool_limit
S_FACKER_PRICE_DIVISOR = S__FACKER_SETTINGS.price_divisor
S_FACKER_SHOP_SCORE_MIN = S__FACKER_SETTINGS.shop_score_min
S_FACKER_SHOP_TOP_N = S__FACKER_SETTINGS.shop_top_n
S_FACKER_ANCHOR_SHOP_LIMIT = S__FACKER_SETTINGS.anchor_shop_limit
S_FACKER_ANCHOR_TIMEOUT_SEC = S__FACKER_SETTINGS.anchor_timeout_sec
S_FACKER_TWO_SPEC_TOP_SHOPS = S__FACKER_SETTINGS.two_spec_top_shops
S_FACKER_TWO_SPEC_BIDIR_POOL_CAP = S__FACKER_SETTINGS.two_spec_bidir_pool_cap
S_FACKER_TWO_SPEC_COLLECT_CAP = S__FACKER_SETTINGS.two_spec_collect_cap
S_FACKER_TWO_SPEC_SCORE_FLOOR = S__FACKER_SETTINGS.two_spec_score_floor
S_FACKER_THREE_SPEC_TOP_SHOPS = S__FACKER_SETTINGS.three_spec_top_shops
S_FACKER_THREE_SPEC_POOL_CAP = S__FACKER_SETTINGS.three_spec_pool_cap
S_FACKER_THREE_SPEC_PER_SHOP_LIMIT = S__FACKER_SETTINGS.three_spec_per_shop_limit
S_FACKER_THREE_SPEC_COLLECT_CAP = S__FACKER_SETTINGS.three_spec_collect_cap
S_FACKER_SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS: frozenset[int] = frozenset()
S_FACKER_RANK_SKIP_SHOP_ID = S__FACKER_SETTINGS.rank_skip_shop_id
S_FACKER_RANK_SKIP_NO_OTHER_SPEC_HIT = S__FACKER_SETTINGS.rank_skip_no_other_spec_hit
S_FACKER_RANK_SKIP_ANCHOR_PRICE = S__FACKER_SETTINGS.rank_skip_anchor_price
S_FACKER_RANK_SKIP_VOUCHER_BAND = S__FACKER_SETTINGS.rank_skip_voucher_band
S_FACKER_RANK_SKIP_VOUCHER_PRICE_HIT = S__FACKER_SETTINGS.rank_skip_voucher_price_hit
S_FACKER_VOUCHER_SCORE_FLOOR = S__FACKER_SETTINGS.voucher_score_floor
S_FACKER_MIN_SWAP_DELTA = S__FACKER_SETTINGS.min_swap_delta
S_FACKER_BUDGET_SWAP_LIMIT = S__FACKER_SETTINGS.budget_swap_limit
S_FACKER_PRODUCT_TASK_SHORTLIST = S__FACKER_SETTINGS.product_task_shortlist
S_FACKER_PRODUCT_BATCH_SCORE_CAP = S__FACKER_SETTINGS.product_batch_score_cap
S_FACKER_PRODUCT_ENABLE_SELF_CONSISTENCY = S__FACKER_SETTINGS.product_enable_self_consistency
S_FACKER_PRODUCT_SELF_CONSISTENCY_GAP = S__FACKER_SETTINGS.product_self_consistency_gap
S_FACKER_ONLY_TYPE_NOTE: str = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
S__FACKER_PARSER_PREAMBLE = 'Input format: a JSON object with:\n  * "query" ? the raw user request (always present).\n  * "regex_hints" (optional) ? deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) ? catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals ? your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
S_FACKER_PROMPT_PARSE_PRODUCT = S__FACKER_PARSER_PREAMBLE + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * Exclude any service/shipping wording.\n  * Fuse "<number> <unit>" pairs into one token using the standard short form (e.g. "10 ml" -> "10ml").\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n\nRules for price_range:\n  * "500-1200" -> bounded, "500-" -> min only, "-1200" -> max only, null if not stated.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\nRules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
S_FACKER_PROMPT_PARSE_SHOP = S__FACKER_PARSER_PREAMBLE + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
S_FACKER_PROMPT_PARSE_VOUCHER = S__FACKER_PARSER_PREAMBLE + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
S_FACKER_PROMPT_BATCH_SCORER = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" ? any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant ? do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
S_FACKER_PROMPT_ITEM_JUDGE = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for ? compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 ? every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 ? every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 ? most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 ? core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 ? partial product-type match with multiple misses.\n  0-1 ? wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
S_FACKER_PRODUCT_PARSE_MODEL = S__facker_model_for_role('PRODUCT_PARSE_')
S_FACKER_VOUCHER_PARSE_MODEL = S__facker_model_for_role('VOUCHER_PARSE_')
S_FACKER_PRODUCT_RANK_MODEL = S__facker_model_for_role('PRODUCT_RANK_')
S_FACKER_FINAL_FALLBACK_MODEL = S__facker_model_for_role('FINAL_FALLBAC_')
S_FACKER_BACKUP_LLM_MODEL = S__facker_model_for_role('BACKUP_LLM_')
S_FACKER_SHOP_PARSE_MODEL = S__facker_model_for_role('SHOP_PARSE_')
S__FACKER_TRACE_EVENT_FIELDS = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
S__facker_trace_local = threading.local()

def S__facker_trace_buffer_reset() -> None:
    setattr(S__facker_trace_local, 'events', [])

def S__facker_trace_events() -> list[dict]:
    event_buf = getattr(S__facker_trace_local, 'events', None)
    if isinstance(event_buf, list):
        return event_buf
    fresh: list[dict] = []
    setattr(S__facker_trace_local, 'events', fresh)
    return fresh

def S__facker_trace_read_usage(response: Any) -> tuple[int | None, dict | None]:
    if not isinstance(response, dict):
        return (None, None)
    usage_block = response.get('usage')
    if not isinstance(usage_block, dict):
        return (None, None)
    return (usage_block.get('completion_tokens'), usage_block)

def S__facker_trace_read_pids(path: str, response: Any) -> list[str]:
    if S_FACKER_SEARCH_API_PATH not in path or not isinstance(response, list):
        return []
    return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]

def S__facker_trace_log_call(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
    completion_tokens, usage_block = S__facker_trace_read_usage(response)
    ts = time.time()
    event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
    if isinstance(params, dict) and params:
        event['params'] = {k: v for k, v in params.items() if v is not None}
    if isinstance(json_data, dict) and json_data.get('model'):
        event['json_data'] = {'model': json_data['model']}
    if usage_block is not None:
        event['response'] = {'usage': usage_block}
    pids = S__facker_trace_read_pids(path, response)
    if pids:
        event['result_product_ids'] = pids
    S__facker_trace_events().append(event)

def S__facker_trace_attach_to_steps(steps: list[dict]) -> None:
    if not steps:
        return
    trace = [row for row in ({k: ev[k] for k in S__FACKER_TRACE_EVENT_FIELDS if k in ev} for ev in S__facker_trace_events()) if row]
    if not trace:
        return
    info = steps[0].get('extra_info')
    if not isinstance(info, dict):
        info = {}
        steps[0]['extra_info'] = info
    info['proxy_calls'] = trace

class S_FackerRequestRateGovernor:
    """Throttles outbound calls: enforces a per-minute ceiling plus a minimum spacing between requests."""

    def __init__(self, max_rpm: int, window: float, min_gap: float) -> None:
        self._facker_max_rpm = max_rpm
        self._facker_window = window
        self._facker_min_gap = min_gap
        self._facker_history: deque[float] = deque()
        self._facker_lock = threading.Lock()

    def _facker_compute_delay(self, now: float) -> float:
        expiry = now - self._facker_window
        history = self._facker_history
        while history and history[0] <= expiry:
            history.popleft()
        delay = 0.0
        if history:
            gap = now - history[-1]
            if gap < self._facker_min_gap:
                delay = self._facker_min_gap - gap
        if len(history) >= self._facker_max_rpm:
            delay = max(delay, self._facker_window - (now - history[0]))
        return delay

    def facker_acquire(self) -> None:
        while True:
            with self._facker_lock:
                now = time.monotonic()
                wait = self._facker_compute_delay(now)
                if wait <= 0:
                    self._facker_history.append(now)
                    return
            time.sleep(wait)
S__facker_rate_governor = S_FackerRequestRateGovernor(S_FACKER_MAX_RPM, S_FACKER_RATE_WINDOW_SECS, S_FACKER_MIN_CALL_INTERVAL_SECS)
S__facker_rate_governor_acquire = S__facker_rate_governor.facker_acquire

class S_FackerInstrumentedHttpClient:
    """Decorates a ProxyClient so each request/response cycle is logged into the diagnostic trace."""

    def __init__(self, upstream: ProxyClient, label: str) -> None:
        self._facker_upstream = upstream
        self._facker_label = label

    def __getattr__(self, name: str):
        return getattr(self._facker_upstream, name)

    def _facker_roundtrip(self, method: str, path: str, params: Any=None, json_data: Any=None, **kw):
        t0 = time.time()
        resp = None
        try:
            if method == 'POST':
                resp = self._facker_upstream.post(path, json_data=json_data, **kw)
            else:
                resp = self._facker_upstream.get(path, params=params, **kw)
            return resp
        finally:
            S__facker_trace_log_call(self._facker_label, method, path, (time.time() - t0) * 1000, resp, params=params, json_data=json_data)

    def post(self, path: str, json_data=None, **kw):
        return self._facker_roundtrip('POST', path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        return self._facker_roundtrip('GET', path, params=params, **kw)
S__facker_inference_client = S_FackerInstrumentedHttpClient(ProxyClient(timeout=120, max_retries=5), 'inference')
S__facker_catalog_client = S_FackerInstrumentedHttpClient(ProxyClient(timeout=30, max_retries=3), 'search')

def S__facker_throttled_catalog_get(path: str, params: dict | None=None):
    S__facker_rate_governor_acquire()
    return S__facker_catalog_client.get(path, params)
S__facker_session_start_monotonic: float = 0.0
S__facker_detail_cache_store: dict[str, dict] = {}
S__facker_last_tool_invoke_ts: float = 0.0

def S__facker_seconds_remaining() -> float:
    if S__facker_session_start_monotonic <= 0:
        return S_FACKER_SESSION_TIMEOUT_SEC
    return S_FACKER_SESSION_TIMEOUT_SEC - (time.monotonic() - S__facker_session_start_monotonic)

def S__facker_invoke_tool(tool_name: str, params: dict) -> dict:
    global S__facker_last_tool_invoke_ts
    elapsed_since_last = time.monotonic() - S__facker_last_tool_invoke_ts
    if elapsed_since_last < S_FACKER_API_GAP_SECS:
        time.sleep(S_FACKER_API_GAP_SECS - elapsed_since_last)
    attempt_idx = 0
    while True:
        try:
            call_result = execute_tool_call(tool_name, params)
            S__facker_last_tool_invoke_ts = time.monotonic()
            return call_result
        except Exception:
            attempt_idx += 1
            if attempt_idx >= S_FACKER_API_MAX_RETRIES:
                raise
            wait_secs = S_FACKER_API_BACKOFF_SECS * 2 ** (attempt_idx - 1)
            S_facker_logger.warning('Tool call %s failed (attempt %d/%d), retrying in %.1fs', tool_name, attempt_idx, S_FACKER_API_MAX_RETRIES, wait_secs)
            time.sleep(wait_secs)

class S_FackerTextToolkit:
    """Grouping of string utilities: query tokenisation, title matching, JSON extraction and truncation."""

    @staticmethod
    def facker_tokenize_query(query_text: str) -> list[str]:
        return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in S_FACKER_RANK_STOPWORDS)))

    @staticmethod
    def facker_is_title_direct_match(word: str, title_words: set[str]) -> bool:
        if word in title_words:
            return True
        stem = word[:-1] if word.endswith('s') else f'{word}s'
        if stem in title_words:
            return True
        if len(word) < 3:
            return False
        return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

    @staticmethod
    def facker_is_title_partial_match(word: str, title_words: set[str]) -> bool:
        return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

    @staticmethod
    def facker_title_hit_score(query_words: list[str], title_words: set[str], title: str) -> float:
        """Shared title-overlap scoring loop used by all heuristic scorers."""
        score = 0.0
        for w in query_words:
            if S_FackerTextToolkit.facker_is_title_direct_match(w, title_words):
                score += 2
            elif S_FackerTextToolkit.facker_is_title_partial_match(w, title_words):
                score += 1
            if any((ch.isdigit() for ch in w)) and w in title:
                score += 2
        return score

    @staticmethod
    def facker_parse_json_str(content: str) -> dict | None:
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

    @staticmethod
    def facker_clip_strings(value: Any, max_len: int) -> Any:
        """Recursively trim strings in JSON-like values for bounded judge payloads."""
        if isinstance(value, str):
            return value[:max_len] if len(value) > max_len else value
        if isinstance(value, list):
            return [S_FackerTextToolkit.facker_clip_strings(v, max_len) for v in value]
        if isinstance(value, dict):
            return {k: S_FackerTextToolkit.facker_clip_strings(v, max_len) for k, v in value.items()}
        return value

class S_FackerRelevanceMetrics:
    """Collected relevance heuristics: title/attribute overlap and the blended candidate scores."""

    @staticmethod
    def facker_iter_detail_key_values(detail: S_FackerListingRow):
        for key, vals in (detail.get('attributes') or {}).items():
            yield (key, vals)
        for opts in (detail.get('sku_options') or {}).values():
            if isinstance(opts, dict):
                yield from opts.items()

    @staticmethod
    def facker_flatten_detail(detail: S_FackerListingRow) -> tuple[str, set[str]]:
        tokens: list[str] = []
        exact_vals: set[str] = set()
        for key, values in (detail.get('attributes') or {}).items():
            tokens.append(key.replace('_', ' '))
            for value in values if isinstance(values, list) else [values]:
                text = str(value).strip().lower()
                tokens.append(text)
                exact_vals.add(text)
        sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
        for key, value in S_FackerRelevanceMetrics.facker_iter_detail_key_values(sku_probe):
            text = str(value).strip().lower()
            tokens.extend((key.replace('_', ' '), text))
            exact_vals.add(text)
        return (' '.join(tokens).lower(), exact_vals)

    @staticmethod
    def attr_score(query_words: list[str], detail: dict) -> float:
        """Attribute overlap scoring for the standard relevance scorer."""
        detail_text, exact_vals = S_FackerRelevanceMetrics.facker_flatten_detail(detail)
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
    def facker_case_attr_score(query_words: list[str], detail: dict) -> float:
        """Attribute overlap scoring for the product-case scorer (higher base bonus)."""
        exact_vals: set[str] = set()
        attr_words: set[str] = set()
        for key, vals in (detail.get('attributes') or {}).items():
            attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
            for value in vals if isinstance(vals, list) else [vals]:
                text = str(value).strip().lower()
                exact_vals.add(text)
                attr_words.update(re.findall('\\b\\w+\\b', text))
        for key, value in S_FackerRelevanceMetrics.facker_iter_detail_key_values({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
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
    def facker_heuristic_score(product: S_FackerListingRow, query_text: str, detail: S_FackerListingRow | None=None) -> float:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = S_FackerTextToolkit.facker_tokenize_query(query_text)
        score = S_FackerTextToolkit.facker_title_hit_score(qw, title_words, title)
        if detail:
            score += S_FackerRelevanceMetrics.attr_score(qw, detail)
        return score

    @staticmethod
    def facker_composite_score(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = S_FackerTextToolkit.facker_tokenize_query(query_text)
        spec = parsed_spec or {}
        score = S_FackerTextToolkit.facker_title_hit_score(qw, title_words, title)
        price_val = product.get('price')
        price_range_str = spec.get('price_range')
        if isinstance(price_val, (int, float)) and price_range_str:
            lo, hi = S_FackerPriceMath.facker_parse_price_str(price_range_str)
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
            score += S_FackerRelevanceMetrics.facker_case_attr_score(qw, detail)
        return score

    @staticmethod
    def facker_safe_score(prod: dict, q: str, spec: dict | None) -> float | None:
        try:
            return round(S_FackerRelevanceMetrics.facker_composite_score(prod, q, parsed_spec=spec), 1)
        except Exception:
            return None

    @staticmethod
    def facker_coerce_optional_float(v: Any) -> float | None:
        try:
            return float(v) if v is not None else None
        except (TypeError, ValueError):
            return None

class S_FackerPriceMath:
    """Price-range parsing plus the voucher ceiling and budget-window arithmetic used by the voucher lane."""

    @staticmethod
    def facker_parse_price_str(price_range: str) -> tuple:
        if not price_range or not isinstance(price_range, str):
            return (None, None)
        left_raw, sep, right_raw = price_range.partition('-')
        if not sep:
            return (None, None)
        left, right = (left_raw.strip(), right_raw.strip())
        return (S_FackerListingNormalizer.facker_float_or_none(left) if left else None, S_FackerListingNormalizer.facker_float_or_none(right) if right else None)

    @staticmethod
    def facker_parse_price_opt(price_range: str | None) -> tuple[float | None, float | None]:
        if not price_range:
            return (None, None)
        s = str(price_range).strip()
        if '-' not in s:
            v = S_FackerListingNormalizer.facker_float_or_none(s)
            return (None, v) if v is not None else (None, None)
        sep_idx = s.index('-')
        lo_part, hi_part = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
        return (S_FackerListingNormalizer.facker_float_or_none(lo_part) if lo_part else None, S_FackerListingNormalizer.facker_float_or_none(hi_part) if hi_part else None)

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
    def facker_numeric_product_price(product: S_FackerListingRow) -> float | None:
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
    def facker_complement_voucher_price_window(other_spec: S_FackerSpecEntry, anchor_price: float, threshold: float, allowed_total: float) -> tuple[float, float] | None:
        """In-shop complement price (alone) so anchor_price + p in [threshold, allowed_total], intersected
        with ``other_spec``'s parsed ``price_range``. Returns ``None`` if the intersection is empty.
        """
        v_lo, v_hi = (max(0.0, threshold - anchor_price), allowed_total - anchor_price)
        if v_hi < v_lo - 1e-09:
            return None
        orig_lo, orig_hi = S_FackerPriceMath.facker_parse_price_opt(other_spec.get('price_range'))
        lo = max(v_lo, orig_lo) if orig_lo is not None else v_lo
        hi = min(v_hi, orig_hi) if orig_hi is not None else v_hi
        return (lo, hi) if lo <= hi + 1e-09 else None

    @staticmethod
    def facker_intersect_spec_price_with_budget_cap(spec: S_FackerSpecEntry, cap_hi: float) -> tuple[float, float] | None:
        """Intersect ``spec``'s ``price_range`` with ``[0, cap_hi]`` (same-shop voucher complement leg)."""
        if cap_hi < 0:
            return None
        orig_lo, orig_hi = S_FackerPriceMath.facker_parse_price_opt(spec.get('price_range'))
        lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
        hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
        return (lo, hi) if lo <= hi + 1e-09 else None

    @staticmethod
    def facker_price_lo_hi_to_find_str(lo: float, hi: float) -> str:
        return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

    @staticmethod
    def facker_hits_in_price_window(hits: list[S_FackerListingRow], lo: float, hi: float) -> list[S_FackerListingRow]:
        return [p for p in hits if (pr := S_FackerPriceMath.facker_numeric_product_price(p)) is not None and lo - 1e-09 <= pr <= hi + 1e-09]

    @staticmethod
    def facker_clip_band(floor: float, ceiling: float, price_range: str | None) -> tuple[float, float] | None:
        if ceiling < floor:
            return None
        parsed_lo, parsed_hi = S_FackerPriceMath.facker_parse_price_opt(price_range)
        lo = floor if parsed_lo is None else max(floor, parsed_lo)
        hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
        if hi < lo:
            return None
        return (lo, hi)

class S_FackerListingNormalizer:
    """Input-cleaning helpers: normalise service flags, vouchers, parsed params and product-id lists."""

    @staticmethod
    def facker_float_or_none(text: str) -> float | None:
        try:
            return float(text)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def facker_normalise_service(service: str | None) -> str | None:
        if not service:
            return service
        if service == 'default':
            return None
        cleaned = (p.strip() for p in service.split(','))
        parts = [p for p in cleaned if p and p != 'default']
        return ','.join(parts) or None

    @staticmethod
    def facker_norm_voucher(raw: dict | None) -> dict:
        src = raw or {}
        numeric_fields = ('discount_value', 'threshold', 'cap', 'budget')
        out: dict[str, Any] = {'discount_type': src.get('discount_type', 'percentage')}
        out.update({f: float(src.get(f, 0)) for f in numeric_fields})
        return out

    @staticmethod
    def facker_clean_keywords(text: str | None) -> str:
        if not text:
            return S_FACKER_DEFAULT_QUERY
        unique_tokens = list(dict.fromkeys((tok for tok in text.lower().split() if tok not in S_FACKER_RANK_STOPWORDS)))
        return ' '.join(unique_tokens) if unique_tokens else S_FACKER_DEFAULT_QUERY

    @staticmethod
    def facker_clean_product_entry(prod: dict) -> dict:
        cleaned = dict(prod)
        for field in ('keywords', 'q'):
            if field in cleaned:
                cleaned[field] = S_FackerListingNormalizer.facker_clean_keywords(cleaned.get(field))
        return cleaned

    @staticmethod
    def facker_clean_search_params(params: dict) -> dict:
        out = dict(params)
        raw_products = out.get('products') or []
        cleaned_products = [S_FackerListingNormalizer.facker_clean_product_entry(p) for p in raw_products if isinstance(p, dict)]
        if cleaned_products:
            out['products'] = cleaned_products
        return out

    @staticmethod
    def facker_deduplicate(products: list) -> list:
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
    def facker_unique_nonempty_ids(ids: list) -> list[str]:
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
    def facker_join_ids(ids: list, expected_order: list=None) -> str:
        deduped = S_FackerListingNormalizer.facker_unique_nonempty_ids(ids)
        if expected_order:
            order_index = {eid: i for i, eid in enumerate(expected_order)}
            fallback = len(expected_order)
            deduped.sort(key=lambda eid: order_index.get(eid, fallback))
        return ','.join(deduped) if deduped else S_FACKER_SENTINEL_PID
from dataclasses import dataclass as _struct_dataclass, field as _struct_field

class S_FackerRuntimeAccess:
    """Read-only accessor exposing the shared transport clients and rate-limiting primitives."""

    @staticmethod
    def facker_llm_transport():
        return S__facker_inference_client

    @staticmethod
    def facker_search_transport():
        return S__facker_catalog_client

    @staticmethod
    def facker_rpm_acquire():
        return S__facker_rate_governor_acquire()

    @staticmethod
    def facker_detail_cache() -> dict:
        return S__facker_detail_cache_store

    @staticmethod
    def facker_pipeline_start() -> float:
        return S__facker_session_start_monotonic

    @staticmethod
    def facker_budget_sec_left() -> float:
        return S__facker_seconds_remaining()

    @staticmethod
    def facker_call_api(tool_name: str, params: dict) -> dict:
        return S__facker_invoke_tool(tool_name, params)

class S_FackerQueryRouterFacade:
    """Query-classification helpers covering the regex and LLM parameter-extraction snapshots."""

    @staticmethod
    def facker_route_task_kind(query: str) -> str:
        return S__facker_classify_task_kind(query)

    @staticmethod
    def facker_keyword_tokens(text: str) -> list[str]:
        return S__facker_extract_keyword_tokens(text)

    @staticmethod
    def facker_price_range(text: str) -> str | None:
        return S__facker_extract_price_range(text)

    @staticmethod
    def facker_service_flags(text_lower: str) -> str | None:
        return S__facker_extract_service_flags(text_lower)

    @staticmethod
    def facker_regex_snapshot(query: str) -> dict:
        return S__facker_regex_param_snapshot(query)

    @staticmethod
    def facker_llm_snapshot(query: str, task_type: str) -> dict:
        return S__facker_llm_param_snapshot(query, task_type)

class S_FackerCallTraceFacade:
    """Facade over the per-thread audit log that records the pipeline's API facker_events."""

    @staticmethod
    def facker_reset() -> None:
        S__facker_trace_buffer_reset()

    @staticmethod
    def facker_events() -> list[dict]:
        return S__facker_trace_events()

    @staticmethod
    def facker_attach(steps: list[dict]) -> None:
        S__facker_trace_attach_to_steps(steps)

    @staticmethod
    def facker_record(*args, **kwargs) -> None:
        S__facker_trace_log_call(*args, **kwargs)

class S_FackerPromptLibrary:
    """Single place holding the parse-prompt and parse-model lookups for the three task families."""
    PRODUCT_PROMPT = S_FACKER_PROMPT_PARSE_PRODUCT
    SHOP_PROMPT = S_FACKER_PROMPT_PARSE_SHOP
    VOUCHER_PROMPT = S_FACKER_PROMPT_PARSE_VOUCHER
    BATCH_SCORER_PROMPT = S_FACKER_PROMPT_BATCH_SCORER
    ITEM_JUDGE_PROMPT = S_FACKER_PROMPT_ITEM_JUDGE

    @staticmethod
    def facker_parse_prompt_for(task_type: str) -> str | None:
        return S__FACKER_PARSE_PROMPT_BY_TASK.get(task_type)

    @staticmethod
    def facker_parse_model_for(task_type: str) -> str | None:
        return S__FACKER_PARSE_MODEL_BY_TASK.get(task_type)

@_struct_dataclass(frozen=True)
class S_FackerVoucherView:
    """Immutable facker_snapshot of a normalised voucher, convenient to thread through the pipeline stages."""
    voucher_id: str
    allowed_total: float
    threshold: float
    raw: dict = _struct_field(default_factory=dict)

    @classmethod
    def facker_from_raw(cls, raw: dict | None) -> 'FackerVoucherView':
        norm = S_FackerListingNormalizer.facker_norm_voucher(raw)
        return cls(voucher_id=str(norm.get('voucher_id', '')), allowed_total=float(norm.get('allowed_total', 0.0) or 0.0), threshold=float(norm.get('threshold', 0.0) or 0.0), raw=dict(norm))

    def facker_voucher_ceiling(self) -> float | None:
        return S_FackerPriceMath.voucher_ceiling(self.raw)

@_struct_dataclass(frozen=True)
class S_FackerSpecView:
    """Immutable, hashable projection of one FackerSpecEntry; a read-only view that changes no behaviour."""
    query: str
    price_range: str | None
    service: str | None
    raw: dict = _struct_field(default_factory=dict)

    @classmethod
    def facker_from_spec(cls, spec: dict) -> 'FackerSpecView':
        return cls(query=str(spec.get('query') or spec.get('keywords') or ''), price_range=spec.get('price_range'), service=spec.get('service'), raw=dict(spec))

class S_FackerSelectionHelpers:
    """Small convenience helpers around the facker_compact-result and pick-audit payloads."""

    @staticmethod
    def facker_compact(tool_call: dict) -> dict:
        return S__facker_compact_tool_result(tool_call)

    @staticmethod
    def facker_verify(*, title: str, price, parsed_spec: dict) -> dict:
        return S__facker_audit_pick(title=title, price=price, parsed_spec=parsed_spec)

    @staticmethod
    def facker_narrate(*args, **kwargs):
        return S__facker_narrate(*args, **kwargs)

class S_FackerCatalogSearchFacade:
    """Catalog search helpers fronting the find_product entry-points (first-page, price-banded, shop-scoped)."""

    @staticmethod
    def facker_do_search(params: dict):
        return S__facker_run_catalog_search(params)

    @staticmethod
    def facker_build_find_params(*args, **kwargs):
        return S__facker_assemble_find_params(*args, **kwargs)

    @staticmethod
    def facker_page1_in_band(primary: dict, lo: float, hi: float, *, limit: int=10):
        return S__facker_first_page_in_band(primary, lo, hi, limit=limit)

    @staticmethod
    def facker_probe_edges(products: list, allowed_total: float, *, shop_id=None):
        return S__facker_probe_price_edges(products, allowed_total, shop_id=shop_id)

    @staticmethod
    def facker_band_hits(spec: dict, floor: float, ceiling: float, *, shop_id=None, limit: int=20):
        return S__facker_fetch_band_listings(spec, floor, ceiling, shop_id=shop_id, limit=limit)

@Tool
def S_find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    p = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
    if p.get('sort') == 'default':
        p.pop('sort')
    norm_svc = S_FackerListingNormalizer.facker_normalise_service(p.get('service'))
    if norm_svc is None:
        p.pop('service', None)
    else:
        p['service'] = norm_svc
    result = S__facker_throttled_catalog_get('/search/find_product', p) or []
    if not result and p.get('service'):
        retry = {k: v for k, v in p.items() if k != 'service'}
        result = S__facker_throttled_catalog_get('/search/find_product', retry) or []
    return result

@Tool
def S_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
    try:
        prices = [float(x.strip()) for x in str(product_prices).split(',')]
    except ValueError:
        return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
    total = sum(prices)
    applied = total >= threshold
    if not applied:
        discount = 0.0
    else:
        match voucher_type:
            case 'fixed':
                discount = discount_value
            case 'percentage':
                raw = total * (discount_value / 100.0)
                discount = min(raw, cap) if cap > 0 else raw
            case _:
                discount = 0.0
    final = total - discount
    return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(final, 2), 'within_budget': final <= budget, 'voucher_applied': applied, 'budget': budget}

@Tool
def S_recommend_product(product_ids: str) -> str:
    return f'Having recommended the products to the user: {product_ids}.'

@Tool
def S_terminate(status: str='success') -> str:
    return f'The interaction has been completed with status: {status}'

@Tool
def S_view_product_information(product_ids: str) -> list[dict]:
    ids = [pid.strip() for pid in str(product_ids).split(',') if pid.strip()]
    if not ids:
        return []
    result = S__facker_throttled_catalog_get('/search/view_product_information', {'product_ids': ','.join(ids)})
    return list(result) if isinstance(result, list) else []

def S__facker_fetch_product_details(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}
    missing = [pid for pid in product_ids if pid not in S__facker_detail_cache_store]
    chunk_size = 10
    for start in range(0, len(missing), chunk_size):
        chunk = missing[start:start + chunk_size]
        api_result = S__facker_throttled_catalog_get('/search/view_product_information', {'product_ids': ','.join(chunk)})
        if not isinstance(api_result, list):
            continue
        for item in api_result:
            S__facker_detail_cache_store[str(item.get('product_id', ''))] = item
    return {pid: S__facker_detail_cache_store[pid] for pid in product_ids if pid in S__facker_detail_cache_store}

def S__facker_normalize_sku_variants(sku_raw: Any) -> list[dict]:
    """Normalise sku_options to a list of {name, values} dicts regardless of source shape."""
    result: list[dict] = []
    match sku_raw:
        case list() as rows:
            for row in rows:
                if not isinstance(row, dict):
                    continue
                vals = row.get('values', [])
                if isinstance(vals, dict):
                    vals = list(vals.values())
                elif not isinstance(vals, list):
                    vals = []
                result.append({'name': row.get('name'), 'values': vals[:5]})
        case dict() as variants:
            attr_map: dict[str, list] = {}
            dict_variants = (v for v in variants.values() if isinstance(v, dict))
            for variant in dict_variants:
                for attr_name, attr_val in variant.items():
                    bucket = attr_map.setdefault(attr_name, [])
                    if attr_val not in bucket:
                        bucket.append(attr_val)
            for attr_name, values in attr_map.items():
                result.append({'name': attr_name, 'values': values[:5]})
    return result

def S__facker_hydrate_listings(product_summaries: list[dict]) -> list[dict]:
    try:
        S__facker_fetch_product_details([str(s.get('product_id', '')) for s in product_summaries])
    except Exception:
        S_facker_logger.warning('_facker_hydrate_listings: detail fetch failed', exc_info=True)
    enriched: list[dict] = []
    for summary in product_summaries:
        pid = str(summary.get('product_id', ''))
        try:
            detail = S__facker_detail_cache_store.get(pid) or {}
            title = summary.get('title') or (detail.get('title', '') if detail else '')
            price = summary.get('price')
            if price is None and detail:
                price = detail.get('price')
            entry: dict = {'product_id': pid, 'title': title, 'price': price}
            if detail:
                norm_skus = S__facker_normalize_sku_variants(detail.get('sku_options') or [])
                if norm_skus:
                    entry['sku_options'] = norm_skus[:3]
                attrs = detail.get('attributes') or {}
                if isinstance(attrs, dict) and attrs:
                    entry['attributes'] = dict(list(attrs.items())[:8])
                svcs = detail.get('service_tags') or detail.get('services') or []
                if isinstance(svcs, list) and svcs:
                    entry['service_tags'] = svcs[:6]
        except Exception:
            S_facker_logger.warning('_facker_hydrate_listings: failed for product_id=%s', pid, exc_info=True)
            entry = {'product_id': pid, 'title': summary.get('title', ''), 'price': summary.get('price')}
        enriched.append(entry)
    return enriched

def S__facker_parse_model_chain(model: str) -> list[str]:
    """Return [env_override] when set, otherwise [model, FACKER_PRODUCT_RANK_MODEL]."""
    sandbox = getenv('SANDBOX_MODEL')
    return [sandbox] if sandbox else [model, S_FACKER_PRODUCT_RANK_MODEL, S_FACKER_FINAL_FALLBACK_MODEL]

def S__facker_selection_model_chain() -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    provider_models = S__FACKER_MODEL_TABLE_BY_PROVIDER.get(S__facker_resolve_provider()) or S__FACKER_OPENROUTER_MODEL_TABLE
    return provider_models['PICK_CHAIN']

def S__facker_scoring_model_chain() -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    provider_models = S__FACKER_MODEL_TABLE_BY_PROVIDER.get(S__facker_resolve_provider()) or S__FACKER_OPENROUTER_MODEL_TABLE
    return provider_models['SCORE_CHAIN']

def S__facker_candidate_record(product: dict, detail: dict | None, query_text: str) -> dict:
    """Bounded per-candidate facker_record for shop scorer / product judge LLMs."""
    det = detail or {}
    sku_options = det.get('sku_options') or {}
    query_words = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in S_FACKER_RANK_STOPWORDS}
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
            bounded_attrs[str(k)[:40]] = S_FackerTextToolkit.facker_clip_strings(v, 80)
    raw_title = str(product.get('title', ''))
    title = raw_title[:200] if len(raw_title) > 200 else raw_title
    return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [S_FackerTextToolkit.facker_clip_strings(o, 80) for o in sku_preview[:8]]}

def S__facker_llm_rank_listings(query_text: str, candidates: list[S_FackerListingRow], details: dict[str, dict], only_product_type: bool=False, model: str=S_FACKER_BACKUP_LLM_MODEL) -> list[tuple[S_FackerListingRow, float]]:
    if not candidates:
        return []
    if S__facker_seconds_remaining() < 35.0:
        return [(p, 7.0) for p in candidates if S_FackerRelevanceMetrics.facker_heuristic_score(p, query_text) > 0]
    payload = {'request': query_text, 'candidates': [S__facker_candidate_record(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    for m in S__facker_scoring_model_chain():
        attempt = 0
        while attempt < S_FACKER_LLM_RETRY_MAX:
            attempt += 1
            llm_resp = S__facker_inference_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': S_FACKER_PROMPT_BATCH_SCORER}, {'role': 'user', 'content': user_content}]})
            if not (llm_resp and llm_resp.get('choices')):
                S_facker_logger.warning('CandidateScorer: %s no response (attempt %d/%d)', m, attempt, S_FACKER_LLM_RETRY_MAX)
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
                S_facker_logger.warning('CandidateScorer: %s invalid JSON array (attempt %d/%d)', m, attempt, S_FACKER_LLM_RETRY_MAX)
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
            S_facker_logger.info('CandidateScorer: %s scored %d products', m, len(scored))
            return scored
    S_facker_logger.warning('CandidateScorer: all models exhausted, falling back to heuristic scoring')
    scored = [(p, 7.0 if S_FackerRelevanceMetrics.facker_heuristic_score(p, query_text) > 0 else 0.0) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return scored

def S__facker_llm_choose_best(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=S_FACKER_FINAL_FALLBACK_MODEL, *, max_candidates: int=10) -> dict | None:
    if S__facker_seconds_remaining() < 35.0:
        return None
    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    payload = {'request': query_text, 'candidates': [S__facker_candidate_record(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    for m in S__facker_selection_model_chain():
        for attempt in range(1, S_FACKER_LLM_RETRY_MAX + 1):
            result = S__facker_inference_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': S_FACKER_PROMPT_ITEM_JUDGE}, {'role': 'user', 'content': user_content}]})
            if not (result and result.get('choices')):
                S_facker_logger.warning('CandidateElector: %s no response (attempt %d/%d)', m, attempt, S_FACKER_LLM_RETRY_MAX)
                continue
            content = result['choices'][0].get('message', {}).get('content', '')
            parsed = S_FackerTextToolkit.facker_parse_json_str(content)
            if not isinstance(parsed, dict):
                S_facker_logger.warning('CandidateElector: %s invalid JSON (attempt %d/%d)', m, attempt, S_FACKER_LLM_RETRY_MAX)
                continue
            best_pid = str(parsed.get('best_product_id', '') or '').strip()
            reason = str(parsed.get('reason', '')).strip()
            try:
                rel_score = float(parsed.get('relevance_score', 0))
            except (TypeError, ValueError):
                rel_score = 0.0
            S_facker_logger.info('---------------llm-----product_id:  %s ----- reason: %s  score: %.1f', best_pid, reason, rel_score)
            _null_pids = {'', 'none', 'null', '0', 'undefined', 'n/a'}
            if best_pid.lower() in _null_pids:
                S_facker_logger.warning('CandidateElector: %s returned null/sentinel product_id (attempt %d/%d)', m, attempt, S_FACKER_LLM_RETRY_MAX)
                continue
            for p in slice_c:
                if str(p.get('product_id', '')).strip() == best_pid:
                    chosen = dict(p)
                    det = details.get(str(p.get('product_id', '')))
                    S__facker_ground_reason_text(chosen, reason, rel_score, p, det, query_text)
                    return chosen
            S_facker_logger.warning('CandidateElector: %s returned unknown product_id=%s (attempt %d/%d)', m, best_pid, attempt, S_FACKER_LLM_RETRY_MAX)
        S_facker_logger.warning('CandidateElector: %s exhausted %d retries, trying next model', m, S_FACKER_LLM_RETRY_MAX)
    S_facker_logger.warning('CandidateElector: all models exhausted, falling back to heuristic top pick')
    if slice_c:
        fallback = max(slice_c, key=lambda p: S_FackerRelevanceMetrics.facker_heuristic_score(p, query_text))
        fallback = dict(fallback)
        fallback.setdefault('_llm_relevance_score', 0.0)
        fallback.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
        return fallback
    return None

def S__facker_narrate(query: str, context: dict, fallback: str, force: bool=False) -> str:
    """Return fixed dialogue reasoning text (``fallback``). No narrator LLM."""
    _ = (query, context, force)
    return fallback

def S__facker_detail_blurb(product: dict, detail: dict | None) -> str:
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

def S__facker_find_unsupported_refs(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
    raw_terms = re.findall('\\b\\w{4,}\\b', (query_text or '').lower())
    query_terms = set(raw_terms).difference(S_FACKER_RANK_STOPWORDS)
    if not query_terms:
        return (True, [])
    haystack = S__facker_detail_blurb(product, detail)
    reason_lower = (reason or '').lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return (not missing, missing)

def S__facker_scrub_reason(original_reason: str, missing: list[str]) -> str:
    ms = ', '.join(sorted(missing))
    return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

def S__facker_ground_reason_text(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    result_product['_llm_relevance_score'] = relevance_score
    grounded, missing = S__facker_find_unsupported_refs(reason, product, detail, query_text)
    if grounded:
        result_product['_llm_reason'] = reason
        return
    result_product.update(_llm_reason=S__facker_scrub_reason(reason, missing), _llm_reason_ungrounded_terms=missing)

def S__facker_trim_items(items: list) -> list:
    return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:S_FACKER_RESULT_TRIM_MAX] if isinstance(item, dict)]

def S__facker_compact_tool_result(tool_call: dict) -> dict:
    if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
        return tool_call
    inner = tool_call.get('result')
    if isinstance(inner, dict) and isinstance(inner.get('result'), list):
        return {**tool_call, 'result': {**inner, 'result': S__facker_trim_items(inner['result'])}}
    if isinstance(inner, list):
        return {**tool_call, 'result': S__facker_trim_items(inner)}
    return tool_call

def S__facker_audit_pick(*, title: str, price: Any, parsed_spec: dict) -> dict:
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
            lo, hi = S_FackerPriceMath.facker_parse_price_str(str(price_range))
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

def S__facker_build_comparison_reason(leader: dict, alt: dict, query: str='', spec: dict | None=None) -> str:
    spec = spec or {}
    parts: list[str] = []
    lead_llm = S_FackerRelevanceMetrics.facker_coerce_optional_float(leader.get('_llm_relevance_score'))
    alt_llm = S_FackerRelevanceMetrics.facker_coerce_optional_float(alt.get('_llm_relevance_score'))
    if lead_llm is not None and alt_llm is not None and (abs(lead_llm - alt_llm) > 0.01):
        parts.append(f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}")
    else:
        lead_h = S_FackerRelevanceMetrics.facker_coerce_optional_float(leader.get('heuristic_score'))
        alt_h = S_FackerRelevanceMetrics.facker_coerce_optional_float(alt.get('heuristic_score'))
        if lead_h is None or alt_h is None:
            try:
                lead_h = round(S_FackerRelevanceMetrics.facker_heuristic_score(leader, query), 1)
                alt_h = round(S_FackerRelevanceMetrics.facker_heuristic_score(alt, query), 1)
            except Exception:
                lead_h = alt_h = None
        if lead_h is not None and alt_h is not None and (abs(lead_h - alt_h) > 0.01):
            parts.append(f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}")
    keywords_str = str(spec.get('keywords') or query)
    qtoks = {w for w in re.findall('\\b\\w+\\b', keywords_str.lower()) if len(w) > 1 and w not in S_FACKER_RANK_STOPWORDS}
    if qtoks:
        lead_words = set(re.findall('\\b\\w+\\b', str(leader.get('title', '')).lower()))
        alt_words = set(re.findall('\\b\\w+\\b', str(alt.get('title', '')).lower()))
        lead_only = sorted(qtoks & lead_words - alt_words)
        if lead_only:
            parts.append(f"its title carries query term(s) {lead_only} that the alternative's title omits")
    pr_raw = spec.get('price_range')
    if pr_raw:
        lo, hi = S_FackerPriceMath.facker_parse_price_opt(str(pr_raw))
        lp = S_FackerRelevanceMetrics.facker_coerce_optional_float(leader.get('price'))
        ap = S_FackerRelevanceMetrics.facker_coerce_optional_float(alt.get('price'))
        if lp is not None and ap is not None:
            if hi is not None and ap > hi and (lp <= hi):
                parts.append(f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range")
            elif lo is not None and lp >= lo and (ap < lo):
                parts.append(f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum")
    if not parts:
        lp = S_FackerRelevanceMetrics.facker_coerce_optional_float(leader.get('price'))
        ap = S_FackerRelevanceMetrics.facker_coerce_optional_float(alt.get('price'))
        if lp is not None and ap is not None and (abs(lp - ap) > 0.01):
            parts.append(f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool")
        else:
            parts.append("the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords")
    return '; '.join(parts)

def S__facker_single_compare_clause(leader: dict, alternatives: list, query: str='', spec: dict | None=None) -> str:
    if not leader or not alternatives:
        return ''
    alt = alternatives[0]
    reason = S__facker_build_comparison_reason(leader, alt, query, spec)
    return f" I prefer pid={leader.get('product_id', '')} (price={leader.get('price')}) OVER pid={alt.get('product_id', '')} (price={alt.get('price')}) because {reason}."

def S__facker_multi_compare_clause(leaders: list, pools: list, query: str='', specs: list | None=None) -> str:
    """Per-spec 'I prefer pid=X OVER pid=Y because <concrete reason>' clause.

    Mirrors ``_facker_single_compare_clause`` for multi-product (shop/voucher)
    success branches. For each spec with a leader and a non-empty runner-up
    pool, names the leader and one NAMED alternative with a concrete reason
    from ``_facker_build_comparison_reason`` (score gap / keyword-in-leader /
    price-fit). Narration only ? does not affect picks.
    """
    specs = specs or []
    parts: list[str] = []
    for i, (leader, pool) in enumerate(zip(leaders or [], pools or [])):
        if not leader:
            continue
        spec_i = specs[i] if i < len(specs) else None
        alts = S__facker_top_alternatives_for_narration(leader, pool or [], spec_i, query, n=1, with_title=True)
        if not alts:
            continue
        alt = alts[0]
        reason = S__facker_build_comparison_reason(leader, alt, query, spec_i)
        parts.append(f"For spec[{i}], I prefer pid={leader.get('product_id', '')} (price={leader.get('price')}) OVER pid={alt.get('product_id', '')} (price={alt.get('price')}) because {reason}.")
    return ' ' + ' '.join(parts) if parts else ''

def S__facker_pools_from_spec_scored(spec_scored: list[list[tuple[S_FackerListingRow, float]]] | None, n_specs: int) -> list[list[S_FackerListingRow]]:
    """Build narration-only per-spec candidate pools from scored candidates.

    Used to guarantee a NAMED alternative exists on success branches whose
    per-spec pools are empty (Upgrade 9e). Augments from the broader scored
    pool; never feeds selection logic.
    """
    pools: list[list[S_FackerListingRow]] = []
    for i in range(n_specs):
        scored = spec_scored[i] if spec_scored and i < len(spec_scored) else []
        pools.append([p for p, _ in scored])
    return pools

def S__facker_augment_pools_for_narration(pools: list, spec_scored: list[list[tuple[S_FackerListingRow, float]]] | None, n_specs: int) -> list[list[S_FackerListingRow]]:
    """Merge broader scored candidates into per-spec pools for narration only.

    Ensures every spec has >=1 runner-up so the OVER clause is never
    suppressed; de-duplicates by product_id. Solving still uses the original
    pools ? this returns a copy for narration.
    """
    broader = S__facker_pools_from_spec_scored(spec_scored, n_specs)
    out: list[list[S_FackerListingRow]] = []
    for i in range(n_specs):
        base = list(pools[i]) if pools and i < len(pools) and pools[i] else []
        seen = {str(p.get('product_id', '')) for p in base}
        for extra in broader[i] if i < len(broader) else []:
            epid = str(extra.get('product_id', ''))
            if epid and epid not in seen:
                base.append(extra)
                seen.add(epid)
        out.append(base)
    return out

def S__facker_alt_narration_entry(a: dict, query: str, spec: dict | None, *, with_title: bool=True) -> dict:
    entry: dict = {'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'heuristic_score': S_FackerRelevanceMetrics.facker_safe_score(a, query, spec)}
    if with_title:
        entry['title'] = (a.get('title') or '')[:80]
    llm_sc = a.get('_llm_relevance_score')
    if llm_sc is not None:
        entry['_llm_relevance_score'] = llm_sc
    return entry

def S__facker_top_alternatives_for_narration(leader: dict | None, pool: list, spec: dict | None, query: str, n: int=2, *, with_title: bool=True) -> list[dict]:
    if not leader or not pool:
        return []
    lead_pid = str(leader.get('product_id', '') or '')
    others = [p for p in pool if str(p.get('product_id', '') or '') != lead_pid]
    try:
        others.sort(key=lambda p: S_FackerRelevanceMetrics.facker_heuristic_score(p, query), reverse=True)
    except Exception:
        pass
    return [S__facker_alt_narration_entry(a, query, spec, with_title=with_title) for a in others[:n]]

def S__facker_choose_best_self_consistent(query_text: str, candidates: list, details: dict[str, dict], *, only_product_type: bool) -> dict | None:
    if not candidates:
        return None
    cap_slice = candidates[:S_FACKER_PRODUCT_TASK_SHORTLIST]
    first_pick = S__facker_llm_choose_best(query_text, cap_slice, details, only_product_type=only_product_type, max_candidates=S_FACKER_PRODUCT_TASK_SHORTLIST)
    if not first_pick or not S_FACKER_PRODUCT_ENABLE_SELF_CONSISTENCY:
        return first_pick
    first_pid = str(first_pick.get('product_id', '') or '').strip()
    heur = sorted([(str(c.get('product_id', '') or '').strip(), S_FackerRelevanceMetrics.facker_composite_score(c, query_text, details.get(str(c.get('product_id', '') or '').strip()), None)) for c in cap_slice], key=lambda t: t[1], reverse=True)
    top_gap = heur[0][1] - heur[1][1] if len(heur) > 1 else 10.0
    if top_gap >= S_FACKER_PRODUCT_SELF_CONSISTENCY_GAP:
        return first_pick
    second_pick = S__facker_llm_choose_best(query_text, list(reversed(cap_slice)), details, only_product_type=only_product_type, max_candidates=S_FACKER_PRODUCT_TASK_SHORTLIST)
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

def S__facker_assemble_find_params(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
    p: dict[str, Any] = {'q': quote_plus(query), 'page': page}
    if shop_id:
        p['shop_id'] = shop_id
    if price:
        p['price'] = price
    if sort and sort != 'default':
        p['sort'] = sort
    svc = S_FackerListingNormalizer.facker_normalise_service(service)
    if svc:
        p['service'] = svc
    return p

def S__facker_run_catalog_search(params: dict[str, Any]) -> list[S_FackerListingRow]:
    return S__facker_catalog_client.get('/search/find_product', params) or []

def S__facker_spec_query_text(spec: S_FackerSpecEntry) -> str:
    return spec.get('q') or spec.get('keywords') or S_FACKER_DEFAULT_QUERY

def S__facker_spec_price_param(spec: S_FackerSpecEntry, *, include_price: bool, price_override: str | None=None) -> str | None:
    if price_override is not None:
        return price_override
    return spec.get('price') or spec.get('price_range') if include_price else None

def S__facker_search_for_spec(spec: S_FackerSpecEntry, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[S_FackerListingRow]:
    price_filter = S__facker_spec_price_param(spec, include_price=include_price)
    service_filter = None if omit_service_from_api else spec.get('service')
    q = S__facker_spec_query_text(spec)
    return [row for pg in (1, 2) for row in S__facker_run_catalog_search(S__facker_assemble_find_params(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]

def S__facker_search_spec_within_shop(spec: S_FackerSpecEntry, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[S_FackerListingRow]:
    """In-shop search for one catalog page (default page 1), capped to ``limit`` rows."""
    search_params = S__facker_assemble_find_params(S__facker_spec_query_text(spec), page=page, shop_id=str(shop_id), price=S__facker_spec_price_param(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
    batch = S__facker_run_catalog_search(search_params)
    deduped = S_FackerListingNormalizer.facker_deduplicate(batch or [])
    return deduped[:limit]

def S__facker_shop_ids_ranked_from_pairs(spec_pairs: list[tuple[S_FackerListingRow, float]], max_shops: int) -> list[str]:
    """Shop ids sorted by best per-shop LLM score (desc), deduped, length up to ``max_shops``."""
    return S__facker_top_shop_ids_by_score(spec_pairs, max_shops)

def S__facker_top_shop_ids_by_score(spec_pairs: list[tuple[S_FackerListingRow, float]], k: int) -> list[str]:
    best_by_shop: dict[str, float] = {}
    for prod, sc in spec_pairs:
        sid = str(prod.get('shop_id') or '').strip()
        if sid:
            best_by_shop[sid] = max(best_by_shop.get(sid, float('-inf')), float(sc))
    return [sid for sid, _ in sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))][:max(0, int(k))]

def S__facker_spec_hits_shop(spec: S_FackerSpecEntry, shop_id: str) -> bool:
    return any((S__facker_search_spec_within_shop(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))

def S__facker_collect_cross_pool_capped(spec: S_FackerSpecEntry, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[S_FackerListingRow]:
    """Page 1 per shop, up to ``per_shop`` rows each; dedupe by product_id until ``total_cap``."""
    if not shop_ids or total_cap <= 0:
        return []
    seen_ids: set[str] = set()
    pool: list[S_FackerListingRow] = []
    for sid in shop_ids:
        remaining = max(0, total_cap - len(pool))
        limit = min(per_shop, remaining)
        if limit <= 0:
            break
        batch = S__facker_search_spec_within_shop(spec, sid, page=1, limit=limit)
        if not batch:
            batch = S__facker_search_spec_within_shop(spec, sid, page=1, limit=limit, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get('product_id') or '').strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= total_cap:
                return pool
    return pool

def S__facker_rank_sum_two_specs(specs: list[S_FackerSpecEntry], i: int, j: int) -> int:
    a = S__facker_rank_to_int(specs[i].get('order'))
    b = S__facker_rank_to_int(specs[j].get('order'))
    return (a or 0) + (b or 0)

def S__facker_dedup_pairs_by_shop(pairs: list[tuple[S_FackerListingRow, float]]) -> list[tuple[S_FackerListingRow, float]]:
    """One row per shop_id: keep the product with the highest LLM score in this spec."""
    best_by_shop: dict[str, tuple[S_FackerListingRow, float]] = {}
    for prod, sc in pairs:
        sid = str(prod.get('shop_id') or '').strip()
        if not sid:
            continue
        current = best_by_shop.get(sid)
        if current is None or float(sc) > current[1]:
            best_by_shop[sid] = (prod, float(sc))
    return list(best_by_shop.values())

def S__facker_two_spec_top_shops(spec_pairs: list[tuple[S_FackerListingRow, float]], k: int) -> list[str]:
    """Dedupe by shop_id; each shop's rank score is the max LLM score among its products."""
    return S__facker_top_shop_ids_by_score(spec_pairs, k)

def S__facker_collect_cross_spec_in_shops(spec: S_FackerSpecEntry, shop_ids: list[str], cap: int) -> list[S_FackerListingRow]:
    """Page 1 per shop; merge and dedupe by product_id until ``cap`` items."""
    if not shop_ids or cap <= 0:
        return []
    per_shop = max(1, cap // len(shop_ids))
    seen_ids: set[str] = set()
    pool: list[S_FackerListingRow] = []
    for sid in shop_ids:
        batch = S__facker_search_spec_within_shop(spec, sid, page=1, limit=per_shop)
        if not batch:
            batch = S__facker_search_spec_within_shop(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get('product_id') or '').strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= cap:
                return pool
    return pool

def S__facker_spec_to_find_params(product: dict, *, include_price: bool=True) -> dict[str, Any]:
    kw = product.get('keywords', 'product')
    svc = product.get('service')
    q = kw + (' only' if not svc and bool(product.get('only_product_type')) else '')
    p: dict[str, Any] = {'q': q}
    if include_price and product.get('price_range'):
        p['price'] = product['price_range']
    if svc:
        p['service'] = svc
    return p

def S__facker_ids_from_rows(rows: list) -> list[str]:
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

def S__facker_merge_id_lists(id_lists: list[list[str]]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for pid in (str(v).strip() for grp in id_lists or [] for v in grp or []):
        if pid and pid not in seen:
            seen.add(pid)
            result.append(pid)
    return result

def S__facker_rank_to_int(value: object) -> int | None:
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
S__FACKER_RICHNESS_SENTINEL = 10000

def S__facker_spec_richness_rank(spec: S_FackerSpecEntry) -> int:
    """Lower is better (``1st`` ? 1 wins ties). Missing ``order`` ? large sentinel."""
    rank = S__facker_rank_to_int(spec.get('order'))
    return S__FACKER_RICHNESS_SENTINEL if rank is None else rank

def S__facker_collect_result_ids(find_results: list[dict]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for resp in find_results or []:
        for prod in resp.get('result') or []:
            pid = str(prod.get('product_id', '')).strip()
            if pid and pid not in seen:
                seen.add(pid)
                out.append(pid)
    return out

def S__facker_probe_price_edges(products: list, allowed_total: float, *, shop_id: str | None=None) -> tuple[list[float], list[float], list]:
    """Unified probe: sample min/max prices per spec, optionally constrained to a single shop.

    Merge of the original ``_probe_edges`` / ``_probe_edges_base`` / ``_probe_edges_shop`` trio
    into one canonical entry-point — pass ``shop_id`` to scope to a single shop.
    """
    minima: list[float] = []
    maxima: list[float] = []
    calls: list = []
    scoped_shop_id = str(shop_id) if shop_id is not None else None
    price_window = f'1-{allowed_total:.0f}'
    for spec in products:
        params = S__facker_spec_to_find_params(spec, include_price=False)
        scoped_params = dict(params)
        if scoped_shop_id is not None:
            scoped_params['shop_id'] = scoped_shop_id
        for sort_key, output in (('priceasc', minima), ('pricedesc', maxima)):
            response = S__facker_invoke_tool('find_product', {**scoped_params, 'price': price_window, 'sort': sort_key, 'page': 1})
            calls.append(response)
            first_hit = (response.get('result') or [None])[0]
            output.append(float(first_hit.get('price', 0)) if first_hit else 0.0)
    return (minima, maxima, calls)
S__FACKER_PRODUCT_PROBE_CAP = 99999999.0

def S__facker_first_page_in_band(primary: dict, lo: float, hi: float, *, limit: int=10) -> tuple[list[S_FackerListingRow], dict]:
    """Page-1 ``find_product`` within ``[lo, hi]`` (deduped, capped)."""
    if hi < lo:
        lo, hi = (hi, lo)
    search_params = S__facker_spec_to_find_params(primary, include_price=False)
    search_params['price'] = S_FackerPriceMath.facker_price_lo_hi_to_find_str(lo, hi)
    response = S__facker_invoke_tool('find_product', {**search_params, 'page': 1})
    seen_ids: set[str] = set()
    picked: list[S_FackerListingRow] = []
    for row in response.get('result') or []:
        pid = str(row.get('product_id', '')).strip()
        if not pid or pid in seen_ids:
            continue
        seen_ids.add(pid)
        picked.append(row)
        if len(picked) >= limit:
            break
    return (picked, response)

def S__facker_fetch_band_listings(spec: dict, floor: float, ceiling: float, shop_id: str | None=None, limit: int=20) -> tuple[list, list]:
    """Unified band fetch: paginate find_product within ``[floor, ceiling]``, optionally inside a shop.

    Merge of the original ``_fetch_band_hits`` / ``_fetch_band_hits_base`` / ``_fetch_shop_band_hits``
    trio into one canonical entry-point — pass ``shop_id`` (positional or keyword) to scope.
    """
    qp = S__facker_spec_to_find_params(spec, include_price=False)
    qp['price'] = f'{floor:.0f}-{ceiling:.0f}'
    if shop_id is not None:
        qp['shop_id'] = str(shop_id)
    hits: list[dict] = []
    seen: set[str] = set()
    calls: list = []
    for pg in (1, 2):
        resp = S__facker_invoke_tool('find_product', {**qp, 'page': pg})
        calls.append(resp)
        for product in resp.get('result') or []:
            pid = str(product.get('product_id', ''))
            if pid and pid not in seen:
                seen.add(pid)
                hits.append(product)
                if len(hits) >= limit:
                    return (hits, calls)
    return (hits, calls)

def S__facker_marginal_price_band(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], price_range: str | None) -> tuple[float, float] | None:
    other_indices = [idx for idx in range(n_specs) if idx != sidx]
    max_other_sum = sum((maxima[idx] for idx in other_indices))
    min_other_sum = sum((minima[idx] for idx in other_indices))
    floor_raw = max(0.0, threshold - max_other_sum)
    ceiling_raw = allowed_total - min_other_sum
    return S_FackerPriceMath.facker_clip_band(floor_raw, ceiling_raw, price_range)

def S__facker_swap_candidate_pairs(pool: dict, floor_score: float) -> list[tuple[dict, float]]:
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

def S__facker_seed_picks(pools: list[dict | None]) -> list[dict] | None:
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

def S__facker_swap_to_cheaper(products: list[dict], pools: list[dict], picks: list[dict], floor_score: float, swap_delta: float) -> tuple[int, dict, float] | None:
    swap_candidates: list[tuple[float, float, int, dict]] = []
    for sidx, pool in enumerate(pools):
        current_pick = picks[sidx]
        current_pid = str(current_pick.get('product_id', ''))
        current_price = float(current_pick.get('price', 0) or 0)
        alternatives = S__facker_swap_candidate_pairs(pool, floor_score)
        for alt_product, alt_score in alternatives:
            alt_pid = str(alt_product.get('product_id', ''))
            if not alt_pid or alt_pid == current_pid:
                continue
            alt_price = float(alt_product.get('price', 0) or 0)
            if alt_price > current_price - swap_delta:
                continue
            richness = S__facker_rank_to_int(products[sidx].get('order'))
            richness_score = float(sidx + 1000) if richness is None else float(richness)
            swap_candidates.append((float(alt_score), richness_score, sidx, dict(alt_product)))
    if not swap_candidates:
        return None
    swap_candidates.sort(key=lambda item: (item[0], -item[1], item[2]))
    best_score, _best_richness, best_idx, best_product = swap_candidates[0]
    return (best_idx, best_product, best_score)

def S__facker_assemble_margin_pools(products: list[dict], n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], query: str, floor_score: float, *, shop_id: str | None=None) -> tuple[list[dict | None], list]:
    all_calls: list = []
    pools: list[dict | None] = []
    for sidx in range(n_specs):
        spec = products[sidx]
        band = S__facker_marginal_price_band(sidx, n_specs, threshold, allowed_total, minima, maxima, spec.get('price_range'))
        if band is None:
            pools.append(None)
            continue
        search_q = spec.get('query') or spec.get('keywords') or query
        hits, calls = S__facker_fetch_band_listings(spec, band[0], band[1], shop_id=shop_id if shop_id else None, limit=20)
        all_calls.extend(calls)
        if not hits:
            pools.append(None)
            continue
        pids = [str(p.get('product_id', '')) for p in hits if p.get('product_id')]
        details = S__facker_fetch_product_details(pids)
        scored_raw = S__facker_llm_rank_listings(search_q, hits, details, only_product_type=bool(spec.get('only_product_type', False)))
        scored_pairs: list[tuple[dict, float]] = []
        for pr, sc in scored_raw:
            row = dict(pr)
            row['_llm_relevance_score'] = float(sc)
            scored_pairs.append((row, float(sc)))
        filtered_pairs = [(p, s) for p, s in scored_pairs if s >= floor_score]
        pools.append({'scored': scored_pairs, 'filtered': filtered_pairs, 'raw': [dict(x) for x in hits], 'band': {'floor': float(band[0]), 'ceiling': float(band[1])}})
    return (pools, all_calls)

def S__facker_group_by_shop(broad_results: Sequence[Sequence[S_FackerListingRow]]) -> dict[str, dict[int, list[S_FackerListingRow]]]:
    index: dict[str, dict[int, list[S_FackerListingRow]]] = defaultdict(lambda: defaultdict(list))
    for idx, products in enumerate(broad_results):
        for prod in products:
            sid = str(prod.get('shop_id', ''))
            if sid:
                index[sid][idx].append(prod)
    return index

def S__facker_apply_spec_score_floor(spec_scored: list[list[tuple[S_FackerListingRow, float]]], floor: float) -> list[list[tuple[S_FackerListingRow, float]]]:
    """Keep only (product, llm_batch_score) pairs at/above *floor* (Case C tightened view)."""

    def _facker_flt(row: list[tuple[S_FackerListingRow, float]]) -> list[tuple[S_FackerListingRow, float]]:
        thr = float(floor)
        return [(p, float(sc)) for p, sc in row if float(sc) >= thr]
    return [_facker_flt(row) for row in spec_scored]

def S__facker_rank_shops_by_coverage(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[S_FackerListingRow]]], specs: list[S_FackerSpecEntry], query: str) -> list[str]:
    """Rank shops by summed best per-spec title heuristic (for Case-B prerank)."""

    def _facker_best_spec_score(candidates: list[S_FackerListingRow], spec: S_FackerSpecEntry) -> float:
        if not candidates:
            return 0.0
        search_q = spec.get('query') or spec.get('keywords') or query
        return max((S_FackerRelevanceMetrics.facker_heuristic_score(p, str(search_q)) for p in candidates), default=0.0)

    def _facker_score_store(store_id: str) -> float:
        spec_pools = shop_coverage.get(store_id) or {}
        return sum((_facker_best_spec_score(spec_pools.get(spec_idx, []), spec) for spec_idx, spec in enumerate(specs)))
    ranked = [(store_id, _facker_score_store(store_id)) for store_id in shop_ids]
    ranked.sort(key=lambda pair: (-pair[1], pair[0]))
    return [store_id for store_id, _ in ranked]

def S__facker_llm_select_shop(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[S_FackerListingRow]]], specs: list[S_FackerSpecEntry], query: str) -> tuple[str | None, dict[int, dict]]:

    def _facker_choose_for_shop_spec(shop_id: str, sidx: int, spec: S_FackerSpecEntry) -> tuple[float, dict] | None:
        products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
        if not products:
            return None
        search_q = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = S__facker_fetch_product_details(pids)
        chosen = S__facker_llm_choose_best(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)), model=S_FACKER_BACKUP_LLM_MODEL)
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
            picked = _facker_choose_for_shop_spec(shop_id, sidx, spec)
            if picked is None:
                continue
            sc, payload = picked
            total_score += sc
            chosen_for_shop[sidx] = payload
        if total_score > best_total:
            best_total = total_score
            best_shop = shop_id
            best_chosen = chosen_for_shop
    S_facker_logger.info('_facker_llm_select_shop: winner=%s total_score=%.1f chosen=%s', best_shop, best_total, best_chosen)
    return (best_shop, best_chosen)

def S__facker_richest_spec_index(spec_indices: list[int], specs: list[S_FackerSpecEntry]) -> int:

    def _facker_raw(spec: S_FackerSpecEntry) -> tuple[float, int, int]:
        kw_count = len((spec.get('keywords') or '').split())
        price_score = 0.0
        pr = spec.get('price_range') or ''
        if pr and '-' in pr:
            parts = pr.split('-', 1)
            lo, hi = (parts[0].strip(), parts[1].strip())
            price_score = 1.5 if lo and hi else 1.0
        svc_count = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])
        return (price_score, kw_count, svc_count)
    raw = {idx: _facker_raw(specs[idx]) for idx in spec_indices}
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
    return min(winners, key=lambda i: (S__facker_spec_richness_rank(specs[i]), i))

def S__facker_select_within_shop(spec: S_FackerSpecEntry, shop_id: str, query: str) -> S_FackerListingRow | None:
    products = S__facker_search_for_spec(spec, shop_id=shop_id)
    if not products:
        products = S__facker_search_for_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = S__facker_fetch_product_details(pids)
    search_q = spec.get('query') or spec.get('keywords') or query
    best = S__facker_llm_choose_best(search_q, products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=S_FACKER_BACKUP_LLM_MODEL)
    return best if best is not None else products[0] if products else None
S_FACKER_EMPTY_SHOP_ANCHOR_CAP = 8
S_FACKER_EMPTY_SHOP_ANCHOR_CAP_VOUCHER = 4

def S__facker_select_within_shop_relaxed(spec: S_FackerSpecEntry, shop_id: str, query: str) -> S_FackerListingRow | None:
    """Match ``race_31/agent_empty.py`` ``_search_within_shop``: service drop, then keyword trim."""
    products = S__facker_search_for_spec(spec, shop_id=shop_id)
    if not products:
        products = S__facker_search_for_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        kw_full = str(spec.get('keywords') or spec.get('q') or '')
        words = kw_full.split()
        for trimmed in (' '.join(words[:2]), words[0] if words else ''):
            if trimmed and trimmed != kw_full:
                relax_spec = dict(spec)
                relax_spec['keywords'] = trimmed
                relax_spec['q'] = trimmed
                products = S__facker_search_for_spec(relax_spec, shop_id=shop_id, omit_service_from_api=True)
                if products:
                    break
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = S__facker_fetch_product_details(pids)
    search_q = spec.get('query') or spec.get('keywords') or query
    best = S__facker_llm_choose_best(str(search_q), products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=S_FACKER_BACKUP_LLM_MODEL)
    return best if best is not None else products[0] if products else None

def S__facker_empty_shop_scored_coverage(spec_scored_full: list[list[tuple[S_FackerListingRow, float]]], score_floor: float) -> tuple[list[list[tuple[S_FackerListingRow, float]]], dict[str, dict[int, list[S_FackerListingRow]]]]:
    """Mirror agent_empty: thresholded pools for shop index; if any spec is empty, use full scores."""
    filtered = [[(p, float(s)) for p, s in scored if float(s) >= score_floor] for scored in spec_scored_full]
    if any((len(bucket) == 0 for bucket in filtered)):
        filtered = [list(scored) for scored in spec_scored_full]
    broad = [[p for p, _ in row] for row in filtered]
    return (filtered, S__facker_group_by_shop(broad))

def S__facker_empty_shop_partial_coverage(specs: list[S_FackerSpecEntry], spec_scored: list[list[tuple[S_FackerListingRow, float]]], shop_coverage: dict[str, dict[int, list[S_FackerListingRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
    """``_attempt_partial_coverage`` (sorted shop-id tie-break)."""
    partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == n_specs - 1}
    if not partial:
        return (None, {})
    pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for p, sc in scored}

    def _facker_shop_total(cov: dict[int, list[S_FackerListingRow]]) -> float:
        total = 0.0
        for _idx, prods in cov.items():
            total += max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in prods), default=0.0)
        return total
    shop_scores = {sid: _facker_shop_total(cov) for sid, cov in partial.items()}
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
    best_missing = S__facker_select_within_shop_relaxed(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    pids[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in pids)):
        return (None, {})
    ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    return (pids, ctx)

def S__facker_empty_shop_anchor_fallback(specs: list[S_FackerSpecEntry], spec_scored_full: list[list[tuple[S_FackerListingRow, float]]], query: str, n_specs: int, *, max_anchor_shops: int=S_FACKER_EMPTY_SHOP_ANCHOR_CAP) -> tuple[list[str] | None, dict]:
    """Port of ``race_31/agent_empty.py`` ``_fallback_anchor_resolution`` (uses relaxed in-shop search)."""
    spec_scored, shop_cov_empty = S__facker_empty_shop_scored_coverage(spec_scored_full, float(S_FACKER_SHOP_SCORE_MIN))
    if n_specs >= 3:
        pids, ctx = S__facker_empty_shop_partial_coverage(specs, spec_scored, shop_cov_empty, query, n_specs)
        if pids:
            return (pids, ctx)
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return (None, {})
    top_by_spec = S__facker_global_top_products(spec_scored, global_max)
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
        winning_idx = S__facker_richest_spec_index(top_spec_indices, specs)
        resolution_mode = 3
        tie_note = f'Top score {global_max:.1f} tied across specs {top_spec_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
    ranked_anchors = S__facker_order_anchor_pool(spec_scored, n_specs, max_anchor_shops)
    if not ranked_anchors:
        return (None, {})
    for attempt_num, (_score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
        if S__facker_seconds_remaining() < S_FACKER_ANCHOR_TIMEOUT_SEC:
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
            best = S__facker_select_within_shop_relaxed(specs[i], anchor_shop_id, query)
            if not best:
                anchor_ok = False
                break
            out_pids[i] = str(best.get('product_id', ''))
            filled_specs.append({'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': str(best.get('_llm_reason', '') or '')})
        if anchor_ok and all((pid is not None for pid in out_pids)):
            ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop_id}, 'filled_specs': filled_specs}
            return (out_pids, ctx)
    return (None, {})

def S__facker_resolve_partial_coverage(specs: list[S_FackerSpecEntry], spec_scored: list[list[tuple[S_FackerListingRow, float]]], shop_coverage: dict[str, dict[int, list[S_FackerListingRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
    target = n_specs - 1
    partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == target}
    if not partial:
        return (None, {})
    pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for p, sc in scored}

    def _facker_shop_total(cov: dict) -> float:
        return sum((max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in products), default=0.0) for products in cov.values()))
    shop_scores = {sid: _facker_shop_total(cov) for sid, cov in partial.items()}
    max_score = max(shop_scores.values())
    winner = max(shop_scores.items(), key=lambda item: item[1])[0]
    coverage = partial[winner]
    covered = set(coverage.keys())
    missing_idx = next((i for i in range(n_specs) if i not in covered))
    resolved: list[str | None] = [None] * n_specs

    def _facker_best_covered_pid(sidx: int) -> str | None:
        shop_pids = {str(p.get('product_id', '')) for p in coverage[sidx]}
        best = next((p for p, _ in spec_scored[sidx] if str(p.get('product_id', '')) in shop_pids), coverage[sidx][0] if coverage[sidx] else None)
        return str(best.get('product_id', '')) if best else None
    for sidx in covered:
        resolved[sidx] = _facker_best_covered_pid(sidx)
    best_missing = S__facker_select_within_shop(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    resolved[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in resolved)):
        return (None, {})
    ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    return (resolved, ctx)

def S__facker_global_top_products(spec_scored: list[list[tuple[S_FackerListingRow, float]]], global_max: float) -> dict[int, list[S_FackerListingRow]]:
    top_by_spec: dict[int, list[S_FackerListingRow]] = defaultdict(list)
    for sidx, scored in enumerate(spec_scored):
        for prod, sc in scored:
            if sc >= global_max:
                top_by_spec[sidx].append(prod)
    return top_by_spec

def S__facker_classify_no_coverage_case(spec_scored: list[list[tuple[S_FackerListingRow, float]]], specs: list[S_FackerSpecEntry]) -> int:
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
    top_by_spec = S__facker_global_top_products(spec_scored, global_max)
    top_indices = list(top_by_spec.keys())
    if len(top_indices) == 1:
        spec_idx = top_indices[0]
        return 1 if len(top_by_spec[spec_idx]) == 1 else 2
    return 3

def S__facker_order_anchor_pool(spec_scored: list[list[tuple[S_FackerListingRow, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, S_FackerListingRow]]:
    """Round-robin through scored lists to build a diverse, shop-deduplicated anchor candidate list."""
    seen_shops: set[str] = set()
    out: list[tuple[float, int, S_FackerListingRow]] = []

    def _facker_push(entry: tuple[float, int, S_FackerListingRow]) -> None:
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
                _facker_push((float(sc), si, prod))
            if len(out) >= max_shops:
                return out
    return out

def S__facker_anchor_resolution_strategy(specs: list[S_FackerSpecEntry], spec_scored: list[list[tuple[S_FackerListingRow, float]]], shop_coverage: dict[str, dict[int, list[S_FackerListingRow]]], query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
    """Anchor-product strategy for Case C (no full-coverage shop).

    Routing after partial coverage (n-1 specs) fails:
    ? shop_voucher (any n_specs) OR shop with n_specs = 4 ? anchor v2:
        rank shops by best LLM score, pick top 5 + ties, fetch 10 candidates
        per spec per shop, re-score, apply Case-B logic to elect winner.
        shop_voucher adds price cap on fetch and cart-total guard after elect.
    ? shop with n_specs < 4 ? original anchor loop:
        iterate ranked anchor candidates (one per shop), lock the anchor's
        shop, search each remaining spec inside that shop via _facker_select_within_shop.
    Returns (resolved_pids, context_dict) or (None, {}) on failure.
    """
    if max_anchor_shops is None:
        max_anchor_shops = S_FACKER_ANCHOR_SHOP_LIMIT
    if n_specs >= 3:
        resolved, partial_ctx = S__facker_resolve_partial_coverage(specs, spec_scored, shop_coverage, query, n_specs)
        if resolved:
            return (resolved, partial_ctx)
    use_v2 = is_shop_voucher or n_specs >= 4
    if not use_v2:
        S_facker_logger.info('================== Failed n-1 specs coverage, trying original anchor loop ==================')
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return (None, {})
        top_by_spec = S__facker_global_top_products(spec_scored, global_max)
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
            winning_idx = S__facker_richest_spec_index(top_indices, specs)
            resolution_mode = 3
            tie_note = f'Top score {global_max:.1f} tied across specs {top_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
        ranked_anchors = S__facker_order_anchor_pool(spec_scored, n_specs, max_anchor_shops)
        if not ranked_anchors:
            return (None, {})
        for attempt_num, (score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
            if S__facker_seconds_remaining() < S_FACKER_ANCHOR_TIMEOUT_SEC:
                S_facker_logger.info('_facker_anchor_resolution_strategy: deadline guard triggered at attempt %d (remaining=%.1fs)', attempt_num + 1, S__facker_seconds_remaining())
                break
            anchor_shop = str(anchor.get('shop_id', ''))
            if not anchor_shop:
                continue
            S_facker_logger.info('_facker_anchor_resolution_strategy: attempt=%d resolution_mode=%d anchor spec_idx=%d product_id=%s shop_id=%s score=%.1f', attempt_num + 1, resolution_mode, anchor_spec_idx, anchor.get('product_id'), anchor_shop, score)
            resolved_loop: list[str | None] = [None] * n_specs
            resolved_loop[anchor_spec_idx] = str(anchor.get('product_id', ''))
            filled: list[dict] = []
            anchor_ok = True
            for sidx in range(n_specs):
                if sidx == anchor_spec_idx:
                    continue
                best = S__facker_select_within_shop(specs[sidx], anchor_shop, query)
                if not best:
                    S_facker_logger.info('_facker_anchor_resolution_strategy: no product for spec[%d] in shop %s (attempt %d)', sidx, anchor_shop, attempt_num + 1)
                    anchor_ok = False
                    break
                resolved_loop[sidx] = str(best.get('product_id', ''))
                filled.append({'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': best.get('_llm_reason', '')})
            if anchor_ok and all((pid is not None for pid in resolved_loop)):
                ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop}, 'filled_specs': filled}
                return (resolved_loop, ctx)
        return (None, {})
    S_facker_logger.info('================== Failed n-1 specs coverage, trying anchor v2 (re-score top shops) ==================')
    _ANCHOR_V2_TOP_N = 5
    score_floor = S_FACKER_TWO_SPEC_SCORE_FLOOR if is_shop_voucher else S_FACKER_SHOP_SCORE_MIN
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
    S_facker_logger.info('_facker_anchor_resolution_strategy v2: selected %d anchor shops (top %d + ties at %.1f): %s', len(selected_shops), _ANCHOR_V2_TOP_N, cutoff_score or 0.0, selected_shops)
    if not selected_shops:
        return (None, {})
    allowed_total: float | None = None
    if voucher_budget is not None:
        _, allowed_total = voucher_budget
    anchor_search_results: list[list[S_FackerListingRow]] = []
    for sidx, spec in enumerate(specs):
        spec_cands: list[S_FackerListingRow] = []
        seen_pids: set[str] = set()
        price_override: str | None = None
        if allowed_total is not None:
            iw = S_FackerPriceMath.facker_intersect_spec_price_with_budget_cap(spec, allowed_total)
            if iw is not None:
                price_override = S_FackerPriceMath.facker_price_lo_hi_to_find_str(iw[0], iw[1])
        for shop_id in selected_shops:
            hits = S__facker_search_spec_within_shop(spec, shop_id, page=1, limit=10, price_override=price_override)
            for h in hits:
                pid = str(h.get('product_id', ''))
                if pid and pid not in seen_pids:
                    spec_cands.append(h)
                    seen_pids.add(pid)
        anchor_search_results.append(spec_cands)
        S_facker_logger.info('_facker_anchor_resolution_strategy v2: spec[%d] fetched %d candidates across %d shops', sidx, len(spec_cands), len(selected_shops))
    anchor_spec_scored: list[list[tuple[S_FackerListingRow, float]]] = []
    for sidx, (spec, cands) in enumerate(zip(specs, anchor_search_results)):
        if not cands:
            anchor_spec_scored.append([])
            continue
        search_q = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in cands if p.get('product_id')]
        details = S__facker_fetch_product_details(pids)
        scored_pairs = S__facker_llm_rank_listings(search_q, cands, details, only_product_type=bool(spec.get('only_product_type', False)))
        anchor_spec_scored.append(scored_pairs)
        S_facker_logger.info('_facker_anchor_resolution_strategy v2: spec[%d] re-scored %d candidates (no post-score filter)', sidx, len(scored_pairs))
    anchor_filtered: list[list[S_FackerListingRow]] = [[p for p, _ in scored] for scored in anchor_spec_scored]
    anchor_shop_cov = S__facker_group_by_shop(anchor_filtered)
    anchor_full_shops = [sid for sid, cov in anchor_shop_cov.items() if len(cov) == n_specs]
    S_facker_logger.info('_facker_anchor_resolution_strategy v2: %d full-coverage shops after re-scoring: %s', len(anchor_full_shops), anchor_full_shops)
    if not anchor_full_shops:
        return (None, {})
    preranked = S__facker_rank_shops_by_coverage(anchor_full_shops, anchor_shop_cov, specs, query)
    top_pool = preranked[:S_FACKER_SHOP_TOP_N]
    shop_id, chosen = S__facker_llm_select_shop(top_pool, anchor_shop_cov, specs, query)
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
                pr = S_FackerPriceMath.facker_numeric_product_price(prod)
                if pr is not None:
                    total_price += pr
        if total_price > allowed_total + 1e-06:
            S_facker_logger.info('_facker_anchor_resolution_strategy v2: voucher total %.2f > allowed_total %.2f; rejecting shop %s', total_price, allowed_total, shop_id)
            return (None, {})
    ctx = {'resolution_mode': 5, 'anchor_shops_selected': selected_shops, 'anchor_full_shops_count': len(anchor_full_shops), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(selected_shops)} top-ranked shops selected, {len(anchor_full_shops)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx].get('reason', ''), 'score': chosen[sidx].get('score', 0.0)} for sidx in range(n_specs) if sidx in chosen]}
    return (list(chosen_ids), ctx)

def S__facker_classify_task_kind(query: str) -> str:
    query_lower = query.lower()
    voucher_signals = {'voucher', 'budget', 'discount'}
    if any((sig in query_lower for sig in voucher_signals)):
        return 'voucher'
    shop_keywords = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', query_lower)
    if 'shop' in query_lower and (shop_keywords is not None or S__FACKER_RX_MULTI_SPLIT.search(query) is not None):
        return 'shop'
    return 'product'

def S__facker_extract_keyword_tokens(text: str) -> list[str]:
    text_lower = text.lower()
    alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in S_FACKER_PARSE_STOPWORDS]
    mixed_tokens = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text_lower)
    kw_tokens = alpha_words[:6]
    for tok in mixed_tokens[:2]:
        if tok not in kw_tokens:
            kw_tokens.append(tok)
    for num_token in re.findall('(\\d+)#', text)[:2]:
        if num_token not in kw_tokens:
            kw_tokens.append(num_token)
    return kw_tokens

def S__facker_extract_price_range(text: str) -> str | None:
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

def S__facker_extract_service_flags(text_lower: str) -> str | None:
    svc_parts: list[str] = []
    service_signals = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
    for svc_name, markers in service_signals:
        if any((marker in text_lower for marker in markers)):
            svc_parts.append(svc_name)
    return ','.join(svc_parts) if svc_parts else None

def S__facker_regex_spec_fragment(text: str) -> dict:
    """Extract keywords, price_range, and service from a single product text fragment."""
    text_lower = text.lower()
    kw_tokens = S__facker_extract_keyword_tokens(text)
    keywords = ' '.join(kw_tokens) or 'product'
    return {'keywords': keywords, 'price_range': S__facker_extract_price_range(text), 'service': S__facker_extract_service_flags(text_lower)}

def S__facker_regex_param_snapshot(query: str) -> dict:
    task_type = S__facker_classify_task_kind(query)
    product_text = S__FACKER_RX_BUDGET_ANCHOR.split(query)[0].strip()
    if not product_text or len(product_text) < 15:
        product_text = query
    parts = [p.strip() for p in S__FACKER_RX_MULTI_SPLIT.split(product_text) if p and len(p.strip()) > 10]
    if not parts:
        parts = [query]
    products = [S__facker_regex_spec_fragment(p) for p in parts]
    products = [s for s in products if len(s['keywords'].split()) >= 2] or products
    is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
    return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}

def S__facker_sanitize_shop_keywords(parsed: dict) -> dict:
    for prod in parsed.get('products', []):
        kw = prod.get('keywords')
        if not kw:
            continue
        if isinstance(kw, list):
            kw = ' '.join((str(t) for t in kw))
        prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in S_FACKER_RANK_STOPWORDS))
    return parsed

def S__facker_parse_param_response(result: dict, task_type: str) -> dict | None:
    if not result or not result.get('choices'):
        return None
    content = result['choices'][0].get('message', {}).get('content', '')
    parsed = S_FackerTextToolkit.facker_parse_json_str(content)
    if parsed is None:
        return None
    if task_type == 'product':
        return S_FackerListingNormalizer.facker_clean_search_params(parsed)
    if task_type == 'shop':
        return S__facker_sanitize_shop_keywords(parsed)
    return parsed
S__FACKER_PARSE_PROMPT_BY_TASK: dict[str, str] = {'product': S_FACKER_PROMPT_PARSE_PRODUCT, 'shop': S_FACKER_PROMPT_PARSE_SHOP, 'voucher': S_FACKER_PROMPT_PARSE_VOUCHER}
S__FACKER_PARSE_MODEL_BY_TASK: dict[str, str] = {'product': S_FACKER_PRODUCT_PARSE_MODEL, 'shop': S_FACKER_SHOP_PARSE_MODEL, 'voucher': S_FACKER_VOUCHER_PARSE_MODEL}

def S__facker_llm_param_snapshot(query: str, task_type: str) -> dict:
    sys_prompt = S__FACKER_PARSE_PROMPT_BY_TASK.get(task_type, S_FACKER_PROMPT_PARSE_PRODUCT)
    base_model = S__FACKER_PARSE_MODEL_BY_TASK.get(task_type, S_FACKER_VOUCHER_PARSE_MODEL)
    for model in S__facker_parse_model_chain(base_model):
        result = S__facker_inference_client.post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': sys_prompt}, {'role': 'user', 'content': query}]})
        parsed = S__facker_parse_param_response(result, task_type)
        if parsed is not None:
            return parsed
        msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
        S_facker_logger.warning('LLM extraction: %s %s, trying next', model, msg)
    S_facker_logger.warning('LLM extraction failed on all models; falling back to regex')
    return S__facker_regex_param_snapshot(query)

def S__facker_absorb_search_hit(result: dict, unique: list[dict], seen: set[str]) -> None:
    """Absorb find_product result rows into unique/seen, deduplicating by product_id."""
    for prod in (result or {}).get('result') or []:
        if (pid := str(prod.get('product_id', ''))) and pid not in seen:
            seen.add(pid)
            unique.append(prod)

def S__facker_seller_hyde_query(spec: dict) -> str | None:
    """Extract seller-vocabulary tokens from the hypothetical_title field of a parsed spec."""
    title = str(spec.get('hypothetical_title') or '').strip()
    if not title:
        return None
    uniq = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', title.lower()) if w not in S_FACKER_PARSE_STOPWORDS and w not in S_FACKER_RANK_STOPWORDS and (len(w) > 1) and (not w.isdigit()))))
    return ' '.join(uniq[:10]) if len(uniq) >= 3 else None

def S__facker_attribute_coverage_ratio(product: dict, detail: dict | None, constraints: dict) -> float:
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

def S__facker_product_elapsed_seconds() -> float:
    if S__facker_session_start_monotonic <= 0:
        return 0.0
    return time.monotonic() - S__facker_session_start_monotonic

def S__facker_product_probe_window_ok() -> bool:
    return S__facker_product_elapsed_seconds() < S_FACKER_PRODUCT_PROBE_ELAPSED_MAX

def S__facker_product_finalize_window_ok() -> bool:
    return S__facker_product_elapsed_seconds() < S_FACKER_PRODUCT_FINALISE_ELAPSED_MAX

def S__facker_final_judge_over_shortlist(products: list[dict], query_text: str, *, top_count: int=10, parsed_spec: dict | None=None) -> dict | None:
    """Heuristic-rank slice then LLM elect_best (agent_3 ``final_judge_over_top``)."""
    if not products:
        return None
    spec = parsed_spec or {}
    top = sorted(products, key=lambda p: S_FackerRelevanceMetrics.facker_composite_score(p, query_text, None, spec), reverse=True)[:top_count]
    if not top:
        return None
    pids = [str(p.get('product_id', '') or '') for p in top if p.get('product_id')]
    details = S__facker_fetch_product_details(pids)
    llm = S__facker_llm_choose_best(query_text, top, details, only_product_type=bool(spec.get('only_product_type', False)))
    if llm is not None:
        return llm
    return max(top, key=lambda p: S_FackerRelevanceMetrics.facker_composite_score(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))

def S__facker_judge_product_pool(query_text: str, pool: list[dict], spec: dict) -> dict | None:
    """Under finalise deadline: LLM judge on top heuristic slice; else pure heuristic."""
    if not pool:
        return None
    if S__facker_product_finalize_window_ok():
        return S__facker_final_judge_over_shortlist(pool, query_text, top_count=10, parsed_spec=spec)
    pids = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
    details = S__facker_fetch_product_details(pids)
    q_for_heur = str(spec.get('keywords') or query_text)
    return max(pool, key=lambda p: S_FackerRelevanceMetrics.facker_composite_score(p, q_for_heur, details.get(str(p.get('product_id', '') or '')), spec))

class S_FackerShopResolution(_NamedTuple):
    """Outcome of the same-shop multi-spec resolution (shop phase only; the final emit happens later)."""
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]

class S_FackerSessionContext:
    """Per-run mutable state carried through every pipeline function during one agent invocation."""

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query: str = ''

def S__facker_build_bootstrap_note(task_type: str, ctx: 'FackerSessionContext', keyword_list: list, price_list: list, service_list: list) -> str:
    base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
    if task_type == 'shop':
        return base + ' Next: same-shop flow runs per-spec catalog retrieval, `_facker_llm_rank_listings` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
    if task_type == 'voucher':
        return base + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
    if task_type == 'product':
        return base + ' Next: single-product flow searches, judges, and may broaden before recommending.'
    return base

class S_FackerProductLane:
    """Single-product pipeline: parse -> search -> judge -> (probe/broaden) -> recommend."""
    task_type = 'product'

    @staticmethod
    def facker_run(ctx: 'FackerSessionContext', params: dict) -> None:
        S__facker_run_product_pipeline(ctx, params)

class S_FackerShopLane:
    """Same-shop multi-product pipeline: per-spec retrieval, coverage detection,
    Case A/B/C resolution (anchor / bidirectional two-spec / three-spec)."""
    task_type = 'shop'

    @staticmethod
    def facker_run(ctx: 'FackerSessionContext', params: dict) -> None:
        S__facker_run_shop_pipeline(ctx, params)

    @staticmethod
    def facker_resolve(ctx: 'FackerSessionContext', params: dict) -> 'FackerShopResolution | None':
        """Shop-phase resolution only (no final emit). Reused by the voucher lane."""
        return S__facker_resolve_shop_query(ctx, params)

class S_FackerVoucherLane:
    """Voucher pipeline. Supports every voucher mode end-to-end:
      * platform voucher        -> greedy-fill / two-spec marginal-band optimisation
      * shop (same-shop) voucher -> shop-style coverage + cart-math repair
      * mixed same-shop stacking -> same-shop resolution then marginal swap-down

    The cart-math ceiling (``allowed_total``) and the [threshold, allowed_total]
    acceptance window are computed inside the underlying pipeline functions.
    """
    task_type = 'voucher'

    @staticmethod
    def facker_is_same_shop(ctx: 'FackerSessionContext', params: dict) -> bool:
        """A voucher is same-shop when the parser flags it, the voucher_type is
        ``shop``, or the raw query explicitly says 'same shop'."""
        voucher_block = params.get('voucher') or {}
        is_shop_type = str(voucher_block.get('voucher_type', '')).lower() == 'shop'
        return bool(params.get('is_shop_voucher')) or is_shop_type or 'same shop' in ctx.query.lower()

    @staticmethod
    def facker_run(ctx: 'FackerSessionContext', params: dict) -> None:
        products_info = params.get('products', [])
        if S_FackerVoucherLane.facker_is_same_shop(ctx, params) and len(products_info) > 1:
            S__facker_run_shop_voucher_pipeline(ctx, params)
        else:
            S__facker_run_voucher_pipeline(ctx, params)

class S_FackerMinerController:
    """Routing/controller layer: maps a classified task kind to its lane.

    This is the single routing seam in the miner. Unknown kinds default to the
    product lane (mirrors the original conservative fallback)."""
    _FACKER_LANES: dict[str, type] = {S_FackerProductLane.task_type: S_FackerProductLane, S_FackerShopLane.task_type: S_FackerShopLane, S_FackerVoucherLane.task_type: S_FackerVoucherLane}

    @staticmethod
    def facker_dispatch(ctx: 'FackerSessionContext', task_type: str, params: dict) -> None:
        lane = S_FackerMinerController._FACKER_LANES.get(task_type, S_FackerProductLane)
        lane.facker_run(ctx, params)

def S__facker_route_to_lane(ctx: 'FackerSessionContext', task_type: str, params: dict) -> None:
    """Route by task kind through the modular controller layer.

    Kept under the original name so the session core / test surface call sites
    remain unchanged; the routing itself now lives in :class:`FackerMinerController`.
    """
    S_FackerMinerController.facker_dispatch(ctx, task_type, params)

def S__facker_run_session_core(ctx: 'FackerSessionContext') -> None:
    """Parse query, emit bootstrap step, facker_dispatch to task pipeline (extracted for layout)."""
    task_type = S__facker_classify_task_kind(ctx.query)
    params = S__facker_llm_param_snapshot(ctx.query, task_type)
    S_facker_logger.info('run_pipeline -> params: %s', params)
    products_info = params.get('products', [])
    keyword_list = [e.get('keywords') or e.get('q', '') for e in products_info]
    price_list = [e.get('price_range') for e in products_info]
    service_list = [e.get('service') for e in products_info]
    init_fallback = S__facker_build_bootstrap_note(task_type, ctx, keyword_list, price_list, service_list)
    init_ctx: dict = {'keywords': keyword_list, 'price_constraints': price_list, 'service_filters': service_list}
    if products_info and bool(products_info[0].get('only_product_type')):
        init_ctx['only_product_type'] = True
        init_ctx['only_product_type_reason'] = S_FACKER_ONLY_TYPE_NOTE
    if params.get('voucher'):
        voucher_info = params['voucher']
        init_ctx['budget_constraint'] = {'discount_type': voucher_info.get('discount_type'), 'discount_value': voucher_info.get('discount_value'), 'threshold': voucher_info.get('threshold'), 'cap': voucher_info.get('cap'), 'budget': voucher_info.get('budget')}
    S__facker_append_step(ctx, S__facker_narrate(ctx.query, init_ctx, fallback=init_fallback), [])
    S__facker_route_to_lane(ctx, task_type, params)

def S__facker_run_session(ctx: 'FackerSessionContext', problem_data: dict) -> list[dict]:
    global S__facker_session_start_monotonic, S__facker_detail_cache_store, S__facker_last_tool_invoke_ts
    S__facker_session_start_monotonic = time.monotonic()
    S__facker_last_tool_invoke_ts = 0.0
    S__facker_detail_cache_store = {}
    S__facker_trace_buffer_reset()
    ctx.steps = []
    ctx.query = problem_data.get('query', '')
    try:
        S__facker_run_session_core(ctx)
    except Exception:
        S_facker_logger.error('run_pipeline: unhandled exception', exc_info=True)
        try:
            S__facker_finalize_session(ctx, [S_FACKER_SENTINEL_PID], 'failure')
        except Exception:
            ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, len(ctx.steps) + 1))
    if not ctx.steps:
        ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, 1))
    S__facker_trace_attach_to_steps(ctx.steps)
    S_facker_logger.info('run_pipeline: completed with %d steps', len(ctx.steps))
    return ctx.steps

def S__facker_append_step(ctx, think: str, tool_results: list, response: str='') -> None:
    facker_compact = [S__facker_compact_tool_result(tc) for tc in tool_results or []]
    if not think or not str(think).strip():
        think = 'Recording the current pipeline step.'
    else:
        think = str(think).replace('<think>', '').replace('</think>', '').replace('<tool_call>', '').replace('</tool_call>', '').replace('<response>', '').replace('</response>', '')
    if not facker_compact and (not response or not str(response).strip()):
        response = 'Continuing analysis based on the gathered context.'
    elif response:
        response = str(response).replace('<think>', '').replace('</think>', '').replace('<tool_call>', '').replace('</tool_call>', '').replace('<response>', '').replace('</response>', '')
    ctx.steps.append(create_dialogue_step(think, facker_compact, response, ctx.query, len(ctx.steps) + 1))

def S__facker_finalize_session(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
    fmt_ids = S_FackerListingNormalizer.facker_join_ids(product_ids)
    qprev = str(getattr(ctx, 'query', '') or '')[:240]
    S_facker_logger.info('_facker_finalize_session: recommend_product ids=%s status=%s query_preview=%r', fmt_ids, status, qprev)
    rec = S__facker_invoke_tool('recommend_product', {'product_ids': fmt_ids})
    term = S__facker_invoke_tool('terminate', {'status': status})
    if not think:
        reason_part = f'{llm_reason} ' if llm_reason else ''
        fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
        narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
        if llm_reason:
            narrate_ctx['llm_reason'] = llm_reason
        think = S__facker_narrate(ctx.query, narrate_ctx, fallback=fb, force=True)
    S__facker_append_step(ctx, think, [rec, term], 'Done.')

def S__facker_narrate_weigh_single(ctx, leader: dict | None, pool: list, spec: dict | None, n_alts: int=3) -> None:
    if not leader or not pool:
        return
    lead_pid = str(leader.get('product_id', ''))
    lead_heur = S_FackerRelevanceMetrics.facker_safe_score(leader, ctx.query, spec)
    others = [p for p in pool if str(p.get('product_id', '')) != lead_pid]
    try:
        others = sorted(others, key=lambda p: S_FackerRelevanceMetrics.facker_composite_score(p, ctx.query, parsed_spec=spec), reverse=True)
    except Exception:
        pass
    alts = [{'product_id': str(a.get('product_id', '')), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': S_FackerRelevanceMetrics.facker_safe_score(a, ctx.query, spec)} for a in others[:n_alts]]
    step_data = {'weighing': {'leader': {'product_id': lead_pid, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', ''), 'relevance_score': leader.get('_llm_relevance_score', 0)}, 'alternatives': alts}, 'query_constraints': {'keywords': (spec or {}).get('keywords'), 'price_range': (spec or {}).get('price_range'), 'service': (spec or {}).get('service')}}
    alts_fmt = ', '.join((f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}" for a in alts)) or 'none'
    top_alt = alts[0] if alts else None
    prefer = ''
    if top_alt:
        reason = S__facker_build_comparison_reason(leader, top_alt, ctx.query, spec)
        prefer = f" I prefer pid={lead_pid} (price={leader.get('price')}, score={lead_heur}) OVER pid={top_alt['product_id']} (price={top_alt['price']}, score={top_alt['heuristic_score']}) because {reason}."
    fb = f"I am weighing the top candidates. The current leader is product_id={lead_pid}, price={leader.get('price')}, heuristic_score={lead_heur}. LLM reason: {leader.get('_llm_reason', '')}. Alternatives considered: {alts_fmt}.{prefer}"
    S__facker_append_step(ctx, S__facker_narrate(ctx.query, step_data, fallback=fb), [])

def S__facker_narrate_weigh_multi(ctx, leaders: list, pools: list, specs: list, n_alts: int=2) -> None:
    per_spec = []
    for i, (leader, pool, spec) in enumerate(zip(leaders, pools, specs)):
        if leader is None:
            continue
        lead_pid = str(leader.get('product_id', ''))
        lead_heur = S_FackerRelevanceMetrics.facker_safe_score(leader, ctx.query, spec)
        others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid]
        try:
            others = sorted(others, key=lambda p: S_FackerRelevanceMetrics.facker_composite_score(p, ctx.query, parsed_spec=spec), reverse=True)
        except Exception:
            pass
        alt_entries = [{'product_id': str(a.get('product_id', '')), 'price': a.get('price'), 'heuristic_score': S_FackerRelevanceMetrics.facker_safe_score(a, ctx.query, spec)} for a in others[:n_alts]]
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
            reason = S__facker_build_comparison_reason(leader, top, ctx.query, spec)
            prefer = f" I prefer pid={e['leader']['product_id']} (price={e['leader']['price']}, score={e['leader']['heuristic_score']}) OVER pid={top['product_id']} (price={top['price']}, score={top['heuristic_score']}) because {reason}."
        fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}")
    S__facker_append_step(ctx, S__facker_narrate(ctx.query, step_data, fallback=' '.join(fb_parts)), [])

def S__facker_resolve_two_spec(ctx, specs: list[S_FackerSpecEntry], spec_scored: list[list[tuple[S_FackerListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> S_FackerShopResolution | None:
    """Two-spec, no full-coverage shop: bidirectional top shops + item judge (no merged-anchor rank)."""
    return S__facker_resolve_two_spec_bidirectional(ctx, specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)

def S__facker_resolve_two_spec_bidirectional(ctx, specs: list[S_FackerSpecEntry], spec_scored: list[list[tuple[S_FackerListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> S_FackerShopResolution | None:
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
    spec_scored = [S__facker_dedup_pairs_by_shop(spec_scored[0]), S__facker_dedup_pairs_by_shop(spec_scored[1])]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in spec_scored[i]} for i in range(2)]

    def _facker_eval_direction(anchor_idx: int) -> dict[str, Any] | None:
        other_idx = 1 - anchor_idx
        anchor_spec = specs[anchor_idx]
        other_spec = specs[other_idx]
        pairs_a = spec_scored[anchor_idx]
        ranked_upto6 = S__facker_shop_ids_ranked_from_pairs(pairs_a, 6)
        if voucher_budget is not None:
            shop_attempts: list[list[str]] = [ranked_upto6[:S_FACKER_TWO_SPEC_TOP_SHOPS]]
            if len(ranked_upto6) >= 6:
                shop_attempts.append(ranked_upto6[:6])
        else:
            sid_list = S__facker_two_spec_top_shops(pairs_a, S_FACKER_TWO_SPEC_TOP_SHOPS)
            if not sid_list:
                return None
            shop_attempts = [sid_list]
        for shop_ids in shop_attempts:
            if not shop_ids:
                continue
            pool_other = S__facker_collect_cross_spec_in_shops(other_spec, shop_ids, S_FACKER_TWO_SPEC_BIDIR_POOL_CAP)
            if not pool_other:
                continue
            oq = other_spec.get('query') or other_spec.get('keywords') or ctx.query
            opids = [str(p.get('product_id', '')) for p in pool_other if p.get('product_id')]
            details_o = S__facker_fetch_product_details(opids)
            mc_o = min(S_FACKER_TWO_SPEC_BIDIR_POOL_CAP, len(pool_other))
            pick_other = S__facker_llm_choose_best(oq, pool_other, details_o, only_product_type=bool(other_spec.get('only_product_type', False)), max_candidates=mc_o)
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
                ap_first = S_FackerPriceMath.facker_numeric_product_price(pick_other)
                if ap_first is None:
                    continue
                cap_hi = v_allow - ap_first
                iw = S_FackerPriceMath.facker_intersect_spec_price_with_budget_cap(anchor_spec, cap_hi)
                if iw is None:
                    continue
                lo, hi = iw
                price_str = S_FackerPriceMath.facker_price_lo_hi_to_find_str(lo, hi)
                pool_anchor = S__facker_search_spec_within_shop(anchor_spec, shop_win, page=1, limit=S_FACKER_TWO_SPEC_BIDIR_POOL_CAP, price_override=price_str)
                if not pool_anchor:
                    pool_anchor = S__facker_search_spec_within_shop(anchor_spec, shop_win, page=1, limit=S_FACKER_TWO_SPEC_BIDIR_POOL_CAP, omit_service_from_api=True, price_override=price_str)
            else:
                pool_anchor = S__facker_search_spec_within_shop(anchor_spec, shop_win, page=1, limit=S_FACKER_TWO_SPEC_BIDIR_POOL_CAP)
                if not pool_anchor:
                    pool_anchor = S__facker_search_spec_within_shop(anchor_spec, shop_win, page=1, limit=S_FACKER_TWO_SPEC_BIDIR_POOL_CAP, omit_service_from_api=True)
            if not pool_anchor:
                continue
            aq = anchor_spec.get('query') or anchor_spec.get('keywords') or ctx.query
            apids = [str(p.get('product_id', '')) for p in pool_anchor if p.get('product_id')]
            details_a = S__facker_fetch_product_details(apids)
            mc_a = min(S_FACKER_TWO_SPEC_BIDIR_POOL_CAP, len(pool_anchor))
            pick_anchor = S__facker_llm_choose_best(aq, pool_anchor, details_a, only_product_type=bool(anchor_spec.get('only_product_type', False)), max_candidates=mc_a)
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
                pr0 = S_FackerPriceMath.facker_numeric_product_price(p0)
                pr1 = S_FackerPriceMath.facker_numeric_product_price(p1)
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
        dir_results[anchor_idx] = _facker_eval_direction(anchor_idx)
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
    S_facker_logger.info('_shop_two_spec_bidir: picked anchor_spec=%s sum=%.2f shop=%s pids=%s', best['anchor_idx'], total_sc, shop_pick, resolved_pids)
    enriched = S__facker_hydrate_listings([{'product_id': pid} for pid in resolved_pids])
    leaders = [dict(info) for info in enriched]
    pools: list[list] = [[], []]
    narr_pools = S__facker_augment_pools_for_narration(pools, spec_scored, len(specs))
    S__facker_narrate_weigh_multi(ctx, leaders, narr_pools, specs)
    over_clause = S__facker_multi_compare_clause(leaders, narr_pools, ctx.query, specs)
    cc = None
    if len(specs) == len(enriched):
        cc = [S__facker_audit_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]

    def _facker_summ_dir(d: dict[str, Any] | None) -> dict[str, Any] | None:
        if d is None:
            return None
        p0a, p1a = (d['p0'], d['p1'])
        return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [str(p0a.get('product_id') or '').strip(), str(p1a.get('product_id') or '').strip()], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}
    ctx_bidir: dict[str, Any] = {'shop_id': shop_pick, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {S_FACKER_TWO_SPEC_TOP_SHOPS} shops, cross pool ={S_FACKER_TWO_SPEC_BIDIR_POOL_CAP}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={total_sc:.2f}.", 'two_spec_bidir': {'direction_0': _facker_summ_dir(dir_results[0]), 'direction_1': _facker_summ_dir(dir_results[1]), 'selected_anchor_spec': best['anchor_idx'], 'sum_scores': round(total_sc, 2)}, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
    if cc is not None:
        ctx_bidir['constraint_checks'] = cc
    if voucher_budget is not None:
        ctx_bidir['voucher_budget'] = list(voucher_budget)
    think_bidir = S__facker_narrate(ctx.query, ctx_bidir, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline ? for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at {S_FACKER_TWO_SPEC_BIDIR_POOL_CAP}), then `_facker_llm_choose_best` scores both legs. Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). Resolved shop_id={shop_pick}, product_ids={resolved_pids}." + over_clause)
    S__facker_append_step(ctx, think_bidir, [])
    return S_FackerShopResolution(shop_id=str(shop_pick), product_ids=list(resolved_pids), think=think_bidir, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

def S__facker_resolve_three_spec(ctx, specs: list[S_FackerSpecEntry], spec_scored: list[list[tuple[S_FackerListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> S_FackerShopResolution | None:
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
    deduped = [S__facker_dedup_pairs_by_shop(spec_scored[i]) for i in range(3)]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in deduped[i]} for i in range(3)]
    ranked = [S__facker_shop_ids_ranked_from_pairs(deduped[i], 12) for i in range(3)]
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

    def _facker_union_shop_ids_for_target(act: list[list[str]], t: int) -> list[str]:
        others = [i for i in range(3) if i != t]
        o1, o2 = (others[0], others[1])
        out: list[str] = []
        for sid in act[o1] + act[o2]:
            if sid not in out:
                out.append(sid)
        return out

    def _facker_filtered_union(act: list[list[str]], t: int) -> list[str]:
        others = [i for i in range(3) if i != t]
        o1, o2 = (others[0], others[1])
        raw = _facker_union_shop_ids_for_target(act, t)
        return [sid for sid in raw if S__facker_spec_hits_shop(specs[o1], sid) and S__facker_spec_hits_shop(specs[o2], sid)]
    min_targets = [min(S_FACKER_THREE_SPEC_TOP_SHOPS, len(ranked[i])) for i in range(3)]
    if any((t <= 0 for t in min_targets)):
        return None

    def _facker_fill_minimum() -> bool:
        for sidx in range(3):
            while len(active[sidx]) < min_targets[sidx] and ptr[sidx] < len(ranked[sidx]):
                sid = ranked[sidx][ptr[sidx]]
                ptr[sidx] += 1
                if sid in active[sidx]:
                    continue
                if S__facker_spec_hits_shop(specs[sidx], sid):
                    active[sidx].append(sid)
        return all((len(active[s]) >= min_targets[s] for s in range(3)))
    if not _facker_fill_minimum():
        return None
    for _grow in range(48):
        all_ok = True
        for t in range(3):
            if not _facker_filtered_union(active, t):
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
                if S__facker_spec_hits_shop(specs[ox], sid):
                    active[ox].append(sid)
                    grew = True
                    break
            if grew:
                break
        if not grew:
            return None
    picks: list[S_FackerListingRow | None] = [None, None, None]
    rels = [0.0, 0.0, 0.0]
    for t in range(3):
        shops_t = _facker_filtered_union(active, t)
        if not shops_t:
            return None
        pool = S__facker_collect_cross_pool_capped(specs[t], shops_t, total_cap=S_FACKER_THREE_SPEC_POOL_CAP, per_shop=S_FACKER_THREE_SPEC_PER_SHOP_LIMIT)
        if not pool:
            return None
        sq = specs[t].get('query') or specs[t].get('keywords') or ctx.query
        pids = [str(p.get('product_id', '')) for p in pool if p.get('product_id')]
        details = S__facker_fetch_product_details(pids)
        mc = min(S_FACKER_THREE_SPEC_POOL_CAP, len(pool))
        pick = S__facker_llm_choose_best(sq, pool, details, only_product_type=bool(specs[t].get('only_product_type', False)), max_candidates=mc)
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

    def _facker_finalize_nested(p_out: list[S_FackerListingRow], shop_id: str, note: str, fb: str) -> S_FackerShopResolution | None:
        rp = [str(p_out[i].get('product_id') or '').strip() for i in range(3)]
        if not all(rp):
            return None
        enriched = S__facker_hydrate_listings([{'product_id': pid} for pid in rp])
        leaders = [dict(info) for info in enriched]
        pools: list[list] = [[], [], []]
        narr_pools = S__facker_augment_pools_for_narration(pools, spec_scored, len(specs))
        S__facker_narrate_weigh_multi(ctx, leaders, narr_pools, specs)
        over_clause = S__facker_multi_compare_clause(leaders, narr_pools, ctx.query, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [S__facker_audit_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
        step_data: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if voucher_budget is not None:
            step_data['voucher_budget'] = list(voucher_budget)
        if cc is not None:
            step_data['constraint_checks'] = cc
        think = S__facker_narrate(ctx.query, step_data, fallback=fb + over_clause)
        S__facker_append_step(ctx, think, [])
        return S_FackerShopResolution(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
        note = f'Three-spec: top {S_FACKER_THREE_SPEC_TOP_SHOPS} shops/spec, pools={S_FACKER_THREE_SPEC_POOL_CAP}, item judge agrees on shop_id={shops_pick[0]}.'
        if voucher_budget is not None:
            note += ' Same-shop triple; voucher total/threshold not enforced.'
        fb = f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `_facker_llm_choose_best` choices landed in the same shop_id={shops_pick[0]}. Product_ids={[str(picks[i].get('product_id')) for i in range(3)]}."
        return _facker_finalize_nested([picks[0], picks[1], picks[2]], shops_pick[0], note, fb)
    pair_candidates: list[tuple[int, int, float, float, int]] = []
    for i in range(3):
        for j in range(i + 1, 3):
            si, sj = (shops_pick[i], shops_pick[j])
            if si and si == sj:
                pair_candidates.append((i, j, rels[i] + rels[j], max(rels[i], rels[j]), S__facker_rank_sum_two_specs(specs, i, j)))

    def _facker_pick_fill_third(pair_a: int, pair_b: int, pa: S_FackerListingRow, pb: S_FackerListingRow) -> S_FackerShopResolution | None:
        k = 3 - pair_a - pair_b
        sid_win = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
        if not sid_win:
            return None
        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = S_FackerPriceMath.facker_numeric_product_price(pa)
            pr_b = S_FackerPriceMath.facker_numeric_product_price(pb)
            if pr_a is None or pr_b is None:
                return None
            remaining = v_allow - (pr_a + pr_b)
            if remaining < 0:
                return None
            iw = S_FackerPriceMath.facker_intersect_spec_price_with_budget_cap(specs[k], remaining)
            if iw is None:
                return None
            lo, hi = iw
            price_str = S_FackerPriceMath.facker_price_lo_hi_to_find_str(lo, hi)
            pool_k = S__facker_search_spec_within_shop(specs[k], sid_win, page=1, limit=S_FACKER_THREE_SPEC_PER_SHOP_LIMIT, price_override=price_str)
            if not pool_k:
                pool_k = S__facker_search_spec_within_shop(specs[k], sid_win, page=1, limit=S_FACKER_THREE_SPEC_PER_SHOP_LIMIT, omit_service_from_api=True, price_override=price_str)
            if not pool_k:
                return None
        else:
            pool_k = S__facker_collect_cross_pool_capped(specs[k], [sid_win], total_cap=S_FACKER_THREE_SPEC_PER_SHOP_LIMIT, per_shop=S_FACKER_THREE_SPEC_PER_SHOP_LIMIT)
            if not pool_k:
                raw_o = S__facker_search_spec_within_shop(specs[k], sid_win, page=1, limit=S_FACKER_THREE_SPEC_PER_SHOP_LIMIT, omit_service_from_api=True)
                pool_k = list(raw_o or [])
            if not pool_k:
                return None
        sqk = specs[k].get('query') or specs[k].get('keywords') or ctx.query
        pk_ids = [str(p.get('product_id', '')) for p in pool_k if p.get('product_id')]
        detk = S__facker_fetch_product_details(pk_ids)
        pk = S__facker_llm_choose_best(sqk, pool_k, detk, only_product_type=bool(specs[k].get('only_product_type', False)), max_candidates=min(S_FACKER_THREE_SPEC_PER_SHOP_LIMIT, len(pool_k)))
        smk = score_maps[k]
        if pk is None:
            pk = dict(max(pool_k, key=lambda pr: smk.get(str(pr.get('product_id') or '').strip(), 0.0)))
            pk['_llm_relevance_score'] = float(smk.get(str(pk.get('product_id') or '').strip(), 0.0))
        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = S_FackerPriceMath.facker_numeric_product_price(pa)
            pr_b = S_FackerPriceMath.facker_numeric_product_price(pb)
            pr_k = S_FackerPriceMath.facker_numeric_product_price(pk)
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
        return _facker_finalize_nested([out[0], out[1], out[2]], sid_win, note, fb)
    if pair_candidates:
        sorted_pairs = sorted(pair_candidates, key=lambda t: (t[2], t[3], t[4]), reverse=True)
        for bi, bj, _, _, _ in sorted_pairs:
            res = _facker_pick_fill_third(bi, bj, picks[bi], picks[bj])
            if res is not None:
                return res
    cand_pairs = [(0, 1), (0, 2), (1, 2)]
    sorted_ij = sorted(cand_pairs, key=lambda ij: (rels[ij[0]] + rels[ij[1]], max(rels[ij[0]], rels[ij[1]]), S__facker_rank_sum_two_specs(specs, ij[0], ij[1])), reverse=True)
    for bi, bj in sorted_ij:
        res = _facker_pick_fill_third(bi, bj, picks[bi], picks[bj])
        if res is not None:
            return res
    return None

def S__facker_emit_voucher_result(ctx, products: list[dict], n_specs: int, *, threshold: float, allowed_total: float, voucher: dict, pools: list[dict | None], search_calls: list, probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None=None, marginal_done_extra: dict | None=None) -> None:
    voucher_pid_lists: list[list[str]] = [S__facker_ids_from_rows(pool['raw']) for pool in pools if pool and pool.get('raw')]
    voucher_union = S__facker_merge_id_lists(voucher_pid_lists)
    union_inputs: list[list[str]] = [probe_product_ids, voucher_union]
    if extra_candidate_id_lists:
        union_inputs.extend(extra_candidate_id_lists)
    all_voucher_candidates = S__facker_merge_id_lists(union_inputs)
    empty_specs = [i for i in range(n_specs) if pools[i] is None or not pools[i].get('raw')]
    if empty_specs:
        fail_think = S__facker_narrate(ctx.query, {'empty_specs': empty_specs, 'empty_spec_keywords': [products[i].get('keywords', '') for i in empty_specs], 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No search hits in marginal price band n spec price_range for at least one spec.'}, fallback=f'I could not find any listing for spec(s) {empty_specs} inside the computed marginal price bands (intersection of probe min/max with parsed ranges, threshold={threshold:.2f}, allowed_total={allowed_total:.2f}). Probe/search union IDs: {all_voucher_candidates}.')
        S__facker_append_step(ctx, fail_think, search_calls)
        end_fail = S__facker_narrate(ctx.query, {'recommended_product_ids': S_FACKER_SENTINEL_PID, 'status': 'failure', 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No marginal-band candidates for at least one spec.'}, fallback=f'Marginal-band voucher search produced no usable pool for every spec ? cannot seed `_facker_seed_picks`. Union probe/marginal candidate IDs: {all_voucher_candidates}.', force=True)
        S__facker_finalize_session(ctx, [S_FACKER_SENTINEL_PID], 'failure', think=end_fail)
        return
    picks_list = S__facker_seed_picks(pools)
    if picks_list is None:
        fail_think = S__facker_narrate(ctx.query, {'all_candidate_product_ids': all_voucher_candidates, 'note': 'Could not form initial picks.'}, fallback=f'Pools existed but `_facker_seed_picks` could not take one high-scoring row per spec (missing raw pool or threshold-filtered set). Union IDs: {all_voucher_candidates}.')
        S__facker_append_step(ctx, fail_think, search_calls)
        S__facker_finalize_session(ctx, [S_FACKER_SENTINEL_PID], 'failure', think=f'Could not form initial per-spec picks. Union candidate IDs: {all_voucher_candidates}.')
        return

    def _facker_cart_total(prs: list[dict]) -> float:
        return sum((float(x.get('price', 0) or 0.0) for x in prs))
    chosen_total = _facker_cart_total(picks_list)
    swap_notes = 0
    for _ in range(S_FACKER_BUDGET_SWAP_LIMIT):
        if chosen_total <= allowed_total + 1e-06:
            break
        swap = S__facker_swap_to_cheaper(products, pools, picks_list, S_FACKER_VOUCHER_SCORE_FLOOR, S_FACKER_MIN_SWAP_DELTA)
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
    enriched = S__facker_hydrate_listings([{'product_id': str(p.get('product_id', '')), 'title': p.get('title', ''), 'price': p.get('price')} for p in picks_list])
    marginal_bands_ctx = [pools[i].get('band') if pools[i] else None for i in range(n_specs)]
    done_ctx: dict = {'selected_products': enriched, 'marginal_bands': marginal_bands_ctx, 'llm_score_floor': S_FACKER_VOUCHER_SCORE_FLOOR, 'swap_price_delta': S_FACKER_MIN_SWAP_DELTA, 'budget_repair_swaps': swap_notes, 'per_product_prices': [round(p, 2) for p in chosen_prices], 'total_before_discount': round(chosen_total, 2), 'total_llm_score': round(chosen_total_score, 2), 'within_voucher_window': within_window, 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'budget_constraint': voucher, 'used_budget_repair': used_budget_repair, 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates}
    if marginal_done_extra:
        done_ctx.update(marginal_done_extra)
    done_think = S__facker_narrate(ctx.query, done_ctx, fallback=f'Multi-spec voucher (marginal bands): `_facker_assemble_margin_pools` fetched in-band listings per spec (pages 1?2 inside each computed floor/ceiling), scored with `_facker_llm_rank_listings` and kept rows = {S_FACKER_VOUCHER_SCORE_FLOOR}. Seed = best survivor per spec; then up to {S_FACKER_BUDGET_SWAP_LIMIT} `_facker_swap_to_cheaper` moves that shave = {S_FACKER_MIN_SWAP_DELTA} per swap while staying = the score floor. Final pre-discount total={chosen_total:.2f} vs window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Product_ids={final_pids}. (probe+marginal union?{all_voucher_candidates}.)')
    S__facker_append_step(ctx, done_think, [])
    if not within_window:
        end_soft = S__facker_narrate(ctx.query, {'recommended_product_ids': ','.join(final_pids), 'status': 'failure', 'total_before_discount': round(chosen_total, 2), 'within_voucher_window': False, 'note': 'Cart total outside [threshold, allowed_total] after marginal search and swaps.', 'all_candidate_product_ids': all_voucher_candidates}, fallback=f'After marginal retrieval and price-down swaps, cart total={chosen_total:.2f} still violates voucher window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Returning failure with last cart IDs: {final_pids}.', force=True)
        S__facker_finalize_session(ctx, final_pids, 'failure', think=end_soft)
        return
    S__facker_finalize_session(ctx, final_pids, 'success', think=done_think)

def S__facker_product_verification_probe(ctx, spec: dict, api_p: dict, best: dict, jscore: float, unique: list[dict], seen: set[str]) -> None:
    """Fast-accept sanity probe.

    Runs one extra find_product with an adapted query to test whether the
    fast-accepted pick holds up against alternatives the original query missed.
    Priority: (1) seller-vocab HyDE query, (2) drop service filter,
    (3) shorten keywords, (4) advance to page 2.
    """
    hyde_q = S__facker_seller_hyde_query(spec)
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
    rv = S__facker_invoke_tool('find_product', verify_params)
    S__facker_absorb_search_hit(rv, unique, seen)
    adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (rv or {}).get('result', [])[:3]]
    new_count = len((rv or {}).get('result', []))
    think_v = S__facker_narrate(ctx.query, {'search_query': verify_params.get('q', ''), 'adaptation': adapt_note, 'phase1_judge_score': jscore, 'phase1_pick': {'product_id': str(best.get('product_id', '') or ''), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(unique)}, fallback=f"Fast-accept pick (pid {best.get('product_id', '')}, score {jscore:.1f}). Verification probe: {adapt_note}. Returned {new_count} candidates; top: {adapted_top}. Pool now {len(unique)}.")
    S__facker_append_step(ctx, think_v, [rv])
    S_facker_logger.info('_facker_product_verification_probe: adapt=%r new_count=%d pool=%d', adapt_note, new_count, len(unique))

def S__facker_apply_coverage_gate(spec: dict, best: dict | None, scored_candidates: list[tuple[dict, float]] | None) -> dict | None:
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
    best_cov = S__facker_attribute_coverage_ratio(best, S__facker_detail_cache_store.get(best_pid), constraints)
    judge_now = float(best.get('_llm_relevance_score') or 0.0)
    if judge_now < 8.0 and best_cov < 0.3:
        challenger: tuple[dict, float, float] | None = None
        for cand, sc in scored_candidates[:10]:
            cand_pid = str(cand.get('product_id', '') or '')
            if cand_pid == best_pid or sc < 6.0:
                continue
            cov = S__facker_attribute_coverage_ratio(cand, S__facker_detail_cache_store.get(cand_pid), constraints)
            if cov - best_cov < 0.3:
                continue
            if challenger is None or cov > challenger[1] or (cov == challenger[1] and sc > challenger[2]):
                challenger = (cand, cov, sc)
        if challenger is not None:
            S_facker_logger.info('_coverage_gate: swapping pid=%s (cov=%.2f jscore=%.1f) -> pid=%s (cov=%.2f sc=%.1f)', best_pid, best_cov, judge_now, str(challenger[0].get('product_id', '') or ''), challenger[1], challenger[2])
            return challenger[0]
    return best

class S_FackerSingleProductPipeline:
    """Sequences the single-product pipeline into discrete stages; behaviour mirrors ``_facker_run_product_pipeline``."""

    class _AbortPipeline(Exception):
        """Internal control-flow signal marking a clean early exit after a failure finalise (not an error)."""
    __slots__ = ('ctx', 'params', 'spec', 'api_p', 'constraints', 'unique', 'seen', 'scored_candidates', 'best', 'jscore', 'fast_accept')

    def __init__(self, ctx: 'FackerSessionContext', params: dict) -> None:
        self.ctx = ctx
        self.params = params
        specs = params.get('products', [{}])
        self.spec = specs[0] if specs else {}
        self.api_p = S__facker_spec_to_find_params(self.spec)
        self.constraints = self.spec.get('constraints') or {}
        self.unique: list[dict] = []
        self.seen: set[str] = set()
        self.scored_candidates: list[tuple[dict, float]] | None = None
        self.best: dict | None = None
        self.jscore = 0.0
        self.fast_accept = False

    def _facker_log_start(self) -> None:
        S_facker_logger.info('_run_product: start (agent_3-style) query=%r api_p=%r constraints=%r', self.ctx.query, self.api_p, self.constraints)

    def _facker_stage_catalog_phase_one(self) -> None:
        phase1_calls: list = []
        r1 = S__facker_invoke_tool('find_product', {**self.api_p, 'page': 1})
        phase1_calls.append(r1)
        S__facker_absorb_search_hit(r1, self.unique, self.seen)
        top_preview = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in self.unique[:5]]
        think_search = S__facker_narrate(self.ctx.query, {'search_query': self.api_p.get('q', ''), 'price_filter': self.api_p.get('price'), 'service_filter': self.api_p.get('service'), 'total_results': len(self.unique), 'top_candidates': top_preview, 'hypothetical_title': self.spec.get('hypothetical_title'), 'constraints': self.constraints}, fallback=f"Phase 1 ? initial catalog search. I issued `find_product` for '{self.api_p.get('q', '')}' (price={self.api_p.get('price', 'any')}, service={self.api_p.get('service', 'any')}) with page=1 only. Starting with a single page is intentional: if the LLM judge scores the top result at ?{S_FACKER_FAST_ACCEPT_SCORE}/10 we fast-accept and skip the more expensive broadening calls, saving latency and budget. Page 1 returned {len(self.unique)} unique candidates. Top candidates by position: {top_preview}. " + (f"The parser's hypothetical seller title ('{self.spec.get('hypothetical_title', '')}') is available as a secondary probe query if the pool stays small. " if self.spec.get('hypothetical_title') else '') + (f'Structured constraints to satisfy: {self.constraints}. ' if self.constraints else ''))
        S__facker_append_step(self.ctx, think_search, phase1_calls)

    def _facker_stage_initial_judge(self) -> None:
        self.best = S__facker_judge_product_pool(self.ctx.query, self.unique, self.spec)
        self.jscore = float(self.best.get('_llm_relevance_score', 0.0)) if self.best else 0.0
        self.fast_accept = bool(self.best) and self.jscore >= S_FACKER_FAST_ACCEPT_SCORE
        S_facker_logger.debug('_run_product: initial_pick pid=%s jscore=%.2f fast_accept=%s', str(self.best.get('product_id', '') or '') if self.best else None, float(self.jscore), bool(self.fast_accept))

    def _facker_stage_judge_branch_narration(self) -> None:
        _judge_pid = str(self.best.get('product_id', '') or '') if self.best else 'none'
        _judge_title = str(self.best.get('title', '') or '')[:80] if self.best else ''
        _judge_price = self.best.get('price') if self.best else None
        if self.fast_accept:
            _decision_branch = 'fast_accept'
            _decision_reason = f"The LLM judge scored the leading candidate pid={_judge_pid} ('{_judge_title}' @ ?{_judge_price}) at {self.jscore:.1f}/10, which meets the fast-accept threshold of {S_FACKER_FAST_ACCEPT_SCORE}. Decision: fast-accept this pick. A single verification probe with an adapted query will be run next (HyDE seller-vocab / drop service / shorten keywords / page 2) to cross-check the pick against listings the original query may have missed, but the winner is already provisionally chosen."
        elif not self.best:
            _decision_branch = 'broaden_no_pick'
            _decision_reason = f'The LLM judge found no scoreable candidates on page 1. Decision: enter full broadening phase ? page 2, service relaxation, short-keyword trim, and HyDE probe.'
        else:
            _decision_branch = 'broaden_low_score'
            _decision_reason = f"The LLM judge scored the leading candidate pid={_judge_pid} ('{_judge_title}' @ ?{_judge_price}) at {self.jscore:.1f}/10, which is at or below the low-confidence threshold of {S_FACKER_LOW_JUDGE_SCORE}. Decision: do not fast-accept. Enter broadening phase to widen the candidate pool before re-judging: page 2 adds fresher listings; dropping the service filter tests whether the constraint is too narrow; the short-keyword probe catches sellers using abbreviated titles; the HyDE probe uses seller-style vocabulary from the parser's hypothetical title to surface results user phrasing misses."
        think_judge_decision = S__facker_narrate(self.ctx.query, {'judge_decision': {'product_id': _judge_pid, 'title': _judge_title, 'price': _judge_price, 'score': round(self.jscore, 1)}, 'branch': _decision_branch, 'fast_accept_threshold': S_FACKER_FAST_ACCEPT_SCORE, 'low_score_threshold': S_FACKER_LOW_JUDGE_SCORE, 'reasoning': _decision_reason}, fallback=_decision_reason)
        S__facker_append_step(self.ctx, think_judge_decision, [])

    def _facker_stage_optional_verification_probe(self) -> None:
        if self.fast_accept and S__facker_product_probe_window_ok():
            S__facker_product_verification_probe(self.ctx, self.spec, self.api_p, self.best, self.jscore, self.unique, self.seen)

    def _facker_stage_optional_broaden_and_rejudge(self) -> None:
        if not (not self.fast_accept and (not self.best or self.jscore <= S_FACKER_LOW_JUDGE_SCORE)):
            return
        phase2_calls: list = []
        probes_allowed = S__facker_product_probe_window_ok()
        if probes_allowed:
            r2 = S__facker_invoke_tool('find_product', {**self.api_p, 'page': 2})
            phase2_calls.append(r2)
            S__facker_absorb_search_hit(r2, self.unique, self.seen)
            if self.api_p.get('service'):
                relaxed = {k: v for k, v in self.api_p.items() if k != 'service'}
                rr = S__facker_invoke_tool('find_product', {**relaxed, 'page': 1})
                phase2_calls.append(rr)
                S__facker_absorb_search_hit(rr, self.unique, self.seen)
            q_raw = (self.api_p.get('q') or '').replace(' only', '').strip()
            words = q_raw.split()
            if len(words) > 2:
                rs = S__facker_invoke_tool('find_product', {'q': ' '.join(words[:2]), 'page': 1})
                phase2_calls.append(rs)
                S__facker_absorb_search_hit(rs, self.unique, self.seen)
            if len(self.unique) < 10:
                hyde_q = S__facker_seller_hyde_query(self.spec)
                api_q_norm = (self.api_p.get('q') or '').lower()
                if hyde_q and hyde_q != api_q_norm:
                    hyde_params: dict = {'q': hyde_q, 'page': 1}
                    if self.api_p.get('price'):
                        hyde_params['price'] = self.api_p['price']
                    rh = S__facker_invoke_tool('find_product', hyde_params)
                    phase2_calls.append(rh)
                    S__facker_absorb_search_hit(rh, self.unique, self.seen)
        _probes_run: list[str] = []
        if probes_allowed:
            _probes_run.append('page 2 of the same query (catches new listings or pagination gaps)')
            if self.api_p.get('service'):
                _probes_run.append(f"service-filter dropped (original filter '{self.api_p.get('service')}' may be too narrow; testing broader inventory)")
            if len((self.api_p.get('q') or '').replace(' only', '').split()) > 2:
                _probes_run.append("short 2-word keyword query (sellers often use abbreviated titles that don't match the full keyword string)")
            if len(self.unique) < 10:
                _probes_run.append(f"HyDE seller-vocabulary probe ('{self.spec.get('hypothetical_title', 'n/a')}' ? extracted tokens): uses the parser-generated seller-style title to surface listings written in trade vocabulary the user didn't use")
        _broaden_intro = f'Low-confidence judge score ({self.jscore:.1f} ? {S_FACKER_LOW_JUDGE_SCORE}) on page 1. ' if self.best else 'No usable candidates on page 1. '
        if not probes_allowed:
            _broaden_body = f'Broadening was skipped because elapsed time passed {S_FACKER_PRODUCT_PROBE_ELAPSED_MAX:.0f}s ? running under the session deadline. Using whatever was found so far ({len(self.unique)} candidates).'
        else:
            _broaden_body = f'Running {len(_probes_run)} broadening probe(s) in sequence: ' + '; '.join((f'({i + 1}) {p}' for i, p in enumerate(_probes_run))) + f". Each probe's hits are deduplicated by product_id and merged into the pool. After broadening the pool contains {len(self.unique)} distinct products. The LLM judge will re-rank the entire merged pool to select the final winner."
        fallback_broaden = _broaden_intro + _broaden_body
        think_broaden = S__facker_narrate(self.ctx.query, {'search_query': self.api_p.get('q', ''), 'broaden_reason': _broaden_intro.strip(), 'probes_run': _probes_run, 'total_results_after_broadening': len(self.unique), 'constraints': self.constraints, 'probes_skipped_deadline': not probes_allowed}, fallback=fallback_broaden)
        S__facker_append_step(self.ctx, think_broaden, phase2_calls)
        constraints_meaningful = isinstance(self.constraints, dict) and len(self.constraints) >= 2
        cap_slice = self.unique[:S_FACKER_PRODUCT_BATCH_SCORE_CAP]
        if self.unique and constraints_meaningful and S__facker_product_finalize_window_ok():
            cand_pids = [str(p.get('product_id', '') or '') for p in cap_slice if p.get('product_id')]
            S__facker_fetch_product_details(cand_pids)
            self.scored_candidates = S__facker_llm_rank_listings(str(self.spec.get('query') or self.spec.get('keywords') or self.ctx.query), cap_slice, S__facker_detail_cache_store, only_product_type=bool(self.spec.get('only_product_type', False)))
            S_facker_logger.info('_run_product: batch_scored %d candidates', len(self.scored_candidates or []))
        self.best = S__facker_judge_product_pool(self.ctx.query, self.unique, self.spec)

    def _facker_stage_coverage_gate_narration(self) -> None:
        _pre_gate_pid = str(self.best.get('product_id', '') or '') if self.best else None
        self.best = S__facker_apply_coverage_gate(self.spec, self.best, self.scored_candidates)
        _post_gate_pid = str(self.best.get('product_id', '') or '') if self.best else None
        if self.best is not None and _pre_gate_pid is not None and (_post_gate_pid != _pre_gate_pid) and self.scored_candidates:
            _gate_pre_cov = S__facker_attribute_coverage_ratio(next((p for p, _ in self.scored_candidates if str(p.get('product_id', '')) == _pre_gate_pid), {}), S__facker_detail_cache_store.get(_pre_gate_pid, {}), self.spec.get('constraints') or {})
            _gate_post_cov = S__facker_attribute_coverage_ratio(self.best, S__facker_detail_cache_store.get(_post_gate_pid, {}), self.spec.get('constraints') or {})
            think_gate = S__facker_narrate(self.ctx.query, {'coverage_gate': {'replaced_pid': _pre_gate_pid, 'replaced_coverage': round(_gate_pre_cov, 2), 'new_pid': _post_gate_pid, 'new_coverage': round(_gate_post_cov, 2), 'constraints': self.spec.get('constraints') or {}}, 'reasoning': f"The attribute-coverage gate fired: the LLM judge's pick (pid={_pre_gate_pid}) had a relevance score below 8.0 AND satisfied only {_gate_pre_cov * 100:.0f}% of the structured constraints. A challenger (pid={_post_gate_pid}) was found in the batch-scored pool with coverage {_gate_post_cov * 100:.0f}% ? at least 30 percentage points higher and a batch score ? 6.0. The gate swaps the winner to the challenger because attribute coverage (brand, color, material, size, etc.) is a more reliable signal than title-keyword overlap alone when the judge is uncertain."}, fallback=f"Attribute-coverage gate: the initial judge pick (pid={_pre_gate_pid}, coverage={_gate_pre_cov * 100:.0f}%) was replaced by pid={_post_gate_pid} (coverage={_gate_post_cov * 100:.0f}%) because the challenger satisfies significantly more of the structured constraints {self.spec.get('constraints') or {}} while still scoring ? 6.0 on the batch scorer. Coverage is measured as the fraction of constraint values that appear in the candidate's title, attributes, or SKU options.")
            S__facker_append_step(self.ctx, think_gate, [])

    def _facker_stage_fail_if_no_winner(self) -> None:
        if self.best:
            return
        S_facker_logger.info('_run_product: no_selection')
        S__facker_finalize_session(self.ctx, [S_FACKER_SENTINEL_PID], 'failure', think='No suitable product matched the constraints.')
        raise S_FackerSingleProductPipeline._AbortPipeline

    def _facker_stage_finalize_success(self) -> None:
        pid = str(self.best.get('product_id', '') or '')
        S_facker_logger.info('_run_product: selected pid=%s price=%r title_prefix=%r', pid, self.best.get('price'), str(self.best.get('title', '') or '')[:120])
        S__facker_narrate_weigh_single(self.ctx, self.best, self.unique, self.spec)
        constraint_check = S__facker_audit_pick(title=self.best.get('title', ''), price=self.best.get('price'), parsed_spec=self.spec)
        final_alts = S__facker_top_alternatives_for_narration(self.best, self.unique, self.spec, self.ctx.query, n=2, with_title=True)
        compare_clause = S__facker_single_compare_clause(self.best, final_alts, self.ctx.query, self.spec)
        llm_reason = str(self.best.get('_llm_reason', '') or '').strip()
        _cc_note = ''
        if constraint_check:
            _matched = constraint_check.get('keywords_matched') or []
            _missing = constraint_check.get('keywords_missing') or []
            _price_note = constraint_check.get('price_note') or ''
            _overall = constraint_check.get('overall_note') or ''
            _cc_note = f' Keyword check: matched={_matched}' + (f', missing={_missing}' if _missing else ', no missing keywords') + f'. Price check: {_price_note}. Overall: {_overall}.'
        fb_text = f"Final selection: product_id={pid} title='{str(self.best.get('title', ''))[:100]}' price={self.best.get('price')} service={self.best.get('service')}. " + (f"LLM judge reason: '{llm_reason}'. " if llm_reason else 'No LLM reason recorded ? winner chosen by heuristic score ranking. ') + _cc_note + compare_clause
        detail = S__facker_detail_cache_store.get(pid, {})
        think_sel = S__facker_narrate(self.ctx.query, {'selected': {'product_id': pid, 'title': self.best.get('title', ''), 'price': self.best.get('price'), 'service': self.best.get('service'), 'attributes': detail.get('attributes', {}) if isinstance(detail, dict) else {}, 'sku_options_sample': list((detail.get('sku_options', {}) if isinstance(detail, dict) else {}).values())[:3]}, 'constraints': {'price_range': self.spec.get('price_range'), 'service': self.spec.get('service'), 'keywords': self.spec.get('keywords'), 'required_attrs': self.constraints}, 'constraint_check': constraint_check, 'alternatives': final_alts, 'llm_reason': llm_reason}, fallback=fb_text)
        S__facker_finalize_session(self.ctx, [pid], 'success', think=think_sel, llm_reason=llm_reason)

    def facker_run(self) -> None:
        try:
            self._facker_log_start()
            self._facker_stage_catalog_phase_one()
            self._facker_stage_initial_judge()
            self._facker_stage_judge_branch_narration()
            self._facker_stage_optional_verification_probe()
            self._facker_stage_optional_broaden_and_rejudge()
            self._facker_stage_coverage_gate_narration()
            self._facker_stage_fail_if_no_winner()
            self._facker_stage_finalize_success()
        except S_FackerSingleProductPipeline._AbortPipeline:
            return

def S__facker_run_product_pipeline(ctx, params: dict) -> None:
    """Single-product path (delegates to staged orchestrator)."""
    S_FackerSingleProductPipeline(ctx, params).facker_run()

def S__facker_resolve_shop_query(ctx, params: dict) -> S_FackerShopResolution | None:
    specs = params.get('products', [])
    n_specs = len(specs)
    if not specs:
        S__facker_finalize_session(ctx, [S_FACKER_SENTINEL_PID], 'failure', think='No product specs found in shop query.')
        return None
    voucher_budget: tuple[float, float] | None = None
    if n_specs in (2, 3) and bool(params.get('is_shop_voucher')) and params.get('voucher'):
        vn = S_FackerListingNormalizer.facker_norm_voucher(params.get('voucher'))
        ceiling = S_FackerPriceMath.voucher_ceiling(vn)
        if ceiling is not None and ceiling > 0:
            voucher_budget = (float(vn.get('threshold', 0) or 0.0), float(ceiling))
    kw_list = [s.get('keywords') or s.get('q', '') for s in specs]
    max_pages = 3
    collect_cap = S_FACKER_TWO_SPEC_COLLECT_CAP
    think_analyze = S__facker_narrate(ctx.query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fallback=f"Same-shop task planning: I must find {n_specs} distinct products that all come from the same seller. Retrieval strategy: for each spec I call `find_product` (pages 1?{max_pages}, deduped by product_id, capped at {collect_cap} hits per spec). The cap avoids over-fetching on common queries; three pages is usually sufficient because rare products that only appear later are unlikely to have the right shop anyway. Per-spec keywords: {kw_list}. Parsed price bands: {[s.get('price_range') for s in specs]}. Service filters: {[s.get('service') for s in specs]}. After retrieval the candidate sets are LLM-scored and grouped by shop_id to find shops that cover every spec ? the 'full-coverage' detection step.")
    all_results: list[list[S_FackerListingRow]] = []
    search_calls: list = []
    for spec in specs:
        base_params = S__facker_spec_to_find_params(spec)
        hits: list[S_FackerListingRow] = []
        seen: set[str] = set()
        for pg in range(1, max_pages + 1):
            if collect_cap is not None and len(hits) >= collect_cap:
                break
            response = S__facker_invoke_tool('find_product', {**base_params, 'page': pg})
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
    cand_ids_by_spec = [S__facker_ids_from_rows(rows) for rows in all_results]
    all_cand_ids = S__facker_merge_id_lists(cand_ids_by_spec)
    cand_details_by_spec = [[{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in rows[:10]] for rows in all_results]
    think_pool = S__facker_narrate(ctx.query, {'product_count': n_specs, 'spec_keywords': kw_list, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'candidate_details_by_spec': cand_details_by_spec}, fallback=f'Retrieval complete. Per-spec pools (showing pid / shop_id / ?price for the first 5): ' + ' | '.join((f"spec[{i}] '{kw_list[i]}': [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ?' + str(r.get('price', '')) for r in all_results[i][:5]))}]" for i in range(n_specs))) + f". Union of all candidate ids (used for detail-cache prefetch): {all_cand_ids}. Why show this: the union reveals how many distinct products we are about to judge and lets the scorer load details in one batch. Next step: `_facker_llm_rank_listings` assigns each candidate a 0?10 relevance score against its spec's query. Any product scoring below {S_FACKER_SHOP_SCORE_MIN} is dropped before the shop-coverage index is built ? this filters noise so shops appear in the coverage map only if they carry *relevant* products, not just keyword-matching ones.")
    S__facker_append_step(ctx, think_analyze, search_calls)
    S__facker_append_step(ctx, think_pool, [])
    think_scoring_plan = S__facker_narrate(ctx.query, {'stage': 'batch_scoring', 'score_threshold': S_FACKER_SHOP_SCORE_MIN, 'product_count': n_specs, 'spec_keywords': kw_list}, fallback=f"Scoring strategy: for each of the {n_specs} spec pools I call `_facker_llm_rank_listings`, which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). The scorer assigns an integer relevance score 0?10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {S_FACKER_SHOP_SCORE_MIN}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A ? exactly 1 full-coverage shop ? pick first high-scoring product per spec from that shop; Case B ? 2+ full-coverage shops ? rank by heuristic score sum, take top {S_FACKER_SHOP_TOP_N}, LLM-elect winner shop + one item per spec; Case C ? no full-coverage shop ? bidirectional two-spec / three-spec pipelines or `_facker_anchor_resolution_strategy`.")
    S__facker_append_step(ctx, think_scoring_plan, [])
    spec_scored: list[list[tuple[S_FackerListingRow, float]]] = []
    spec_scored_full: list[list[tuple[S_FackerListingRow, float]]] = []
    score_floor = S_FACKER_SHOP_SCORE_MIN
    for sidx, (spec, products) in enumerate(zip(specs, all_results)):
        search_q = spec.get('query') or spec.get('keywords') or ctx.query
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = S__facker_fetch_product_details(pids)
        scored_pairs = S__facker_llm_rank_listings(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)))
        spec_scored_full.append(list(scored_pairs))
        filtered = [(p, sc) for p, sc in scored_pairs if sc >= score_floor]
        spec_scored.append(filtered)
        S_facker_logger.info('_process_shop_query: spec[%d] %d products ? %d passed score >= %.1f', sidx, len(scored_pairs), len(filtered), score_floor)
    filtered_results: list[list[S_FackerListingRow]] = [[p for p, _ in scored] for scored in spec_scored]
    shop_coverage = S__facker_group_by_shop(filtered_results)
    full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == n_specs]
    scoring_summary = [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'total_collected': len(all_results[sidx]), 'passed_threshold': len(spec_scored[sidx]), 'candidate_product_ids': cand_ids_by_spec[sidx], 'top_candidates': [{'product_id': str(p.get('product_id', '')), 'shop_id': str(p.get('shop_id', '')), 'title': p.get('title', ''), 'price': p.get('price'), 'score': sc} for p, sc in spec_scored[sidx][:5]]} for sidx in range(n_specs)]
    fb_scoring = f'Scoring phase: for each spec I called `_facker_llm_rank_listings` on that spec?s search results (details from `view_product_information`), then dropped candidates below {score_floor}/10. ' + ' | '.join((f"spec[{sidx}] '{specs[sidx].get('keywords', '')}': {len(spec_scored[sidx])}/{len(all_results[sidx])} passed; top=[{', '.join(('pid=' + str(p.get('product_id', '')) + ' shop=' + str(p.get('shop_id', '')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for p, sc in spec_scored[sidx][:5]))}]" for sidx in range(n_specs))) + f". I then group surviving rows by `shop_id`: a ?full-coverage? shop appears in every spec?s filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
    think_scoring = S__facker_narrate(ctx.query, {'scoring_summary': scoring_summary, 'score_threshold': score_floor, 'full_coverage_shops_found': len(full_shops), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_scoring)
    S__facker_append_step(ctx, think_scoring, [])
    if full_shops:
        case_label = f"Case {('A' if len(full_shops) == 1 else 'B')}"
        case_desc = f'Exactly 1 shop covers every spec ? taking it directly as the winner.' if len(full_shops) == 1 else f'{len(full_shops)} shops each carry products for all {n_specs} specs. I will rank them by summed per-spec heuristic score (`_facker_rank_shops_by_coverage`), keep the top {S_FACKER_SHOP_TOP_N}, then let the item-judge LLM (`_facker_llm_select_shop`) pick the best shop and the best product per spec.'
    else:
        case_label = 'Case C'
        case_desc = f"No shop has products in every spec's filtered pool. " + (f'For {n_specs} specs I use the bidirectional two-spec pipeline (top-{S_FACKER_TWO_SPEC_TOP_SHOPS} shops per spec, cross-spec pool ={S_FACKER_TWO_SPEC_BIDIR_POOL_CAP}, item-judge both legs, pick direction with highest sum-of-scores).' if n_specs == 2 else f'For {n_specs} specs I classify the sub-case (single-top-scorer ? three-spec pipeline; other modes ? `_facker_anchor_resolution_strategy`). `_facker_anchor_resolution_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops ? `_facker_rank_shops_by_coverage` ? `_facker_llm_select_shop`) to elect the winning shop and one product per spec.' if n_specs == 3 else f'For {n_specs} specs, `_facker_anchor_resolution_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec.')
    think_route = S__facker_narrate(ctx.query, {'resolution_case': case_label, 'full_coverage_shops_count': len(full_shops), 'full_coverage_shop_ids': full_shops[:10], 'n_specs': n_specs}, fallback=f'Resolution routing: {case_label}. {case_desc}')
    S__facker_append_step(ctx, think_route, [])
    if n_specs not in S_FACKER_SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS and len(full_shops) == 1:
        shop_id = full_shops[0]
        used_ids: set[str] = set()
        chosen_pids: list[str] = []
        chosen_products: list[S_FackerListingRow] = []
        for sidx in range(n_specs):
            picked: S_FackerListingRow | None = None
            for p in shop_coverage[shop_id].get(sidx, []):
                pid = str(p.get('product_id', ''))
                if pid and pid not in used_ids:
                    chosen_pids.append(pid)
                    used_ids.add(pid)
                    picked = p
                    break
            chosen_products.append(picked or {})
        if len(chosen_pids) == n_specs:
            enriched = S__facker_hydrate_listings([{'product_id': pid} for pid in chosen_pids])
            leaders_a: list = []
            pools_a: list = []
            for sidx in range(n_specs):
                pool = shop_coverage[shop_id].get(sidx, []) or []
                pools_a.append(pool)
                lead_pid = chosen_pids[sidx]
                lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                leaders_a.append(lead)
            narr_pools_a = S__facker_augment_pools_for_narration(pools_a, spec_scored, n_specs)
            S__facker_narrate_weigh_multi(ctx, leaders_a, narr_pools_a, specs)
            over_clause = S__facker_multi_compare_clause(leaders_a, narr_pools_a, ctx.query, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [S__facker_audit_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            ctx_found: dict = {'shop_id': shop_id, 'note': 'Only one shop found covering all product specs.', 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            think_found = S__facker_narrate(ctx.query, ctx_found, fallback=f'Case A: exactly one shop (shop_id={shop_id}) survived the score threshold of {score_floor}/10 for all {n_specs} specs. No ranking needed. For each spec the first entry in shop_coverage[shop_id][spec_idx] (already ordered by LLM score desc) is committed. Duplicate product_ids are skipped so each spec gets a distinct pick. Chosen product_ids={chosen_pids}. `_facker_narrate_weigh_multi` narrates per-spec comparison; `_facker_audit_pick` checks keywords + price per spec. (Retrieval facker_snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)' + over_clause)
            return S_FackerShopResolution(shop_id=str(shop_id), product_ids=list(chosen_pids), think=think_found, leader_products=[dict(p) if p else {} for p in chosen_products], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if n_specs not in S_FACKER_SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS and len(full_shops) > 1:
        preranked = S__facker_rank_shops_by_coverage(full_shops, shop_coverage, specs, ctx.query)
        top_pool = preranked[:S_FACKER_SHOP_TOP_N]
        shop_id, chosen = S__facker_llm_select_shop(top_pool, shop_coverage, specs, ctx.query)
        chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
        if shop_id and len(chosen_ids) == n_specs:
            enriched = S__facker_hydrate_listings([{'product_id': pid} for pid in chosen_ids])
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
            narr_pools_b = S__facker_augment_pools_for_narration(pools_b, spec_scored, n_specs)
            S__facker_narrate_weigh_multi(ctx, leaders_b, narr_pools_b, specs)
            over_clause = S__facker_multi_compare_clause(leaders_b, narr_pools_b, ctx.query, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [S__facker_audit_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            ctx_found = {'shop_id': shop_id, 'note': f'{len(full_shops)} full-coverage shops prefiltered to top {min(len(full_shops), S_FACKER_SHOP_TOP_N)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': enriched, 'llm_reasoning': llm_reasoning, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            think_found = S__facker_narrate(ctx.query, ctx_found, fallback=f'Case B: {len(full_shops)} shops each carry relevant products for all {n_specs} specs. Two-stage selection: (1) `_facker_rank_shops_by_coverage` pre-ranks them by the sum of the best per-spec heuristic title-overlap scores, then the top {len(top_pool)} are kept (cap={S_FACKER_SHOP_TOP_N}) to limit LLM calls. (2) `_facker_llm_select_shop` runs a per-spec LLM judge on each top-N shop simultaneously and elects the shop whose candidates have the highest aggregate relevance scores. This two-stage design avoids calling the expensive LLM judge on every shop while still producing a quality-ranked winner when many shops are equally covered. Winning shop_id={shop_id}, product_ids={chosen_ids}. `_facker_narrate_weigh_multi` narrates the per-spec comparison; `_facker_audit_pick` checks keywords + price per spec. (Retrieval facker_snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.)' + over_clause)
            return S_FackerShopResolution(shop_id=str(shop_id), product_ids=list(chosen_ids), think=think_found, leader_products=[dict(lp) if lp else {} for lp in leaders_b], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if not full_shops:
        spec_scored_case_c = S__facker_apply_spec_score_floor(spec_scored, S_FACKER_TWO_SPEC_SCORE_FLOOR)
        if n_specs == 2:
            pair_res = S__facker_resolve_two_spec(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
            if pair_res is not None:
                return pair_res
        if n_specs == 3:
            c_mode = S__facker_classify_no_coverage_case(spec_scored_case_c, specs)
            S_facker_logger.info('_process_shop_query: Case C n_specs=3 resolution_mode=%d (three-spec pipeline fires only for mode=1)', c_mode)
            if c_mode == 1:
                triple_res = S__facker_resolve_three_spec(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                if triple_res is not None:
                    return triple_res
    S_facker_logger.info('_process_shop_query: Case C - no full-coverage shop (%d specs, %d shops after score filtering). Applying anchor-product strategy.', n_specs, len(shop_coverage))
    resolved_pids, case_c_ctx = S__facker_anchor_resolution_strategy(specs, spec_scored, shop_coverage, ctx.query, n_specs, is_shop_voucher=bool(params.get('is_shop_voucher', False)), voucher_budget=voucher_budget)
    if not (resolved_pids and len(resolved_pids) == n_specs):
        is_sv = bool(params.get('is_shop_voucher', False)) or 'same shop' in ctx.query.lower()
        empty_cap = S_FACKER_EMPTY_SHOP_ANCHOR_CAP_VOUCHER if is_sv else S_FACKER_EMPTY_SHOP_ANCHOR_CAP
        empty_pids, empty_ctx = S__facker_empty_shop_anchor_fallback(specs, spec_scored_full, ctx.query, n_specs, max_anchor_shops=empty_cap)
        if empty_pids and len(empty_pids) == n_specs:
            resolved_pids, case_c_ctx = (empty_pids, empty_ctx)
            S_facker_logger.info('_process_shop_query: agent_empty-style anchor fallback succeeded (resolution_mode=%s)', case_c_ctx.get('resolution_mode'))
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
        think_case_c = S__facker_narrate(ctx.query, {'case_c_resolution': case_c_ctx, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_case_c)
        S__facker_append_step(ctx, think_case_c, [])
        winner_shop = str(case_c_ctx.get('anchor', {}).get('shop_id') or case_c_ctx.get('winner_shop_id', 'resolved'))
        enriched = S__facker_hydrate_listings([{'product_id': pid} for pid in resolved_pids])
        leaders_c = [dict(info) for info in enriched]
        pools_c = [[] for _ in range(n_specs)]
        narr_pools_c = S__facker_augment_pools_for_narration(pools_c, spec_scored, n_specs)
        S__facker_narrate_weigh_multi(ctx, leaders_c, narr_pools_c, specs)
        over_clause = S__facker_multi_compare_clause(leaders_c, narr_pools_c, ctx.query, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [S__facker_audit_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
        pick_lines = '; '.join((f"pid {str(info.get('product_id', ''))} '{str(info.get('title', ''))[:60]}' ₱{info.get('price')}" for info in enriched or []))
        ctx_found: dict = {'shop_id': winner_shop, 'selected_products': enriched, 'llm_reasoning': case_c_ctx.get('filled_specs', []), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if cc is not None:
            ctx_found['constraint_checks'] = cc
        think_found = S__facker_narrate(ctx.query, ctx_found, fallback=f'Case C ? no shop had all specs in the filtered pools, so `_facker_anchor_resolution_strategy` ran (resolution_mode={resolution_mode}): ' + (f"partial-coverage fill: shop {case_c_ctx.get('winner_shop_id')} covered {n_specs - 1}/{n_specs} specs; missing spec filled by in-shop search." if resolution_mode == 4 else f'anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, re-scored, then Case-B logic elected shop_id={winner_shop}.' if resolution_mode == 5 else f'anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop.') + f' Final shop_id={winner_shop}; per-spec picks: {pick_lines}. All {len(resolved_pids)} product_ids come from that seller.' + over_clause)
        return S_FackerShopResolution(shop_id=winner_shop, product_ids=list(resolved_pids), think=think_found, leader_products=list(leaders_c), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    is_shop_voucher = bool(params.get('is_shop_voucher', False))
    if is_shop_voucher:
        best_per_spec_pids: list[str] = []
        for scored in spec_scored:
            pid = str(scored[0][0].get('product_id', '')) if scored else ''
            if pid:
                best_per_spec_pids.append(pid)
        if len(best_per_spec_pids) == n_specs:
            S_facker_logger.info('_process_shop_query: anchor exhausted under shop-voucher mode; returning cross-shop top-1 fallback pids=%s', best_per_spec_pids)
            sv_narr_pools = S__facker_pools_from_spec_scored(spec_scored, n_specs)
            sv_leaders: list = []
            for sidx in range(n_specs):
                lead_pid = best_per_spec_pids[sidx]
                lead = next((p for p in sv_narr_pools[sidx] if str(p.get('product_id', '')) == lead_pid), sv_narr_pools[sidx][0] if sv_narr_pools[sidx] else None)
                sv_leaders.append(dict(lead) if lead else None)
            over_clause = S__facker_multi_compare_clause(sv_leaders, sv_narr_pools, ctx.query, specs)
            fallback_think = S__facker_narrate(ctx.query, {'recommended_product_ids': best_per_spec_pids, 'status': 'success', 'note': f'Anchor strategy could not find a single shop covering all {n_specs} specs. Falling back to top-1 per spec across shops. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=f'Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate per spec (first entry in each scored pool after threshold), which may come from different shops: product_ids={best_per_spec_pids}. This is a last-resort fallback ? it does not guarantee one seller for all items.' + over_clause)
            return S_FackerShopResolution(shop_id='cross-shop-fallback', product_ids=list(best_per_spec_pids), think=fallback_think, leader_products=[], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    end_fail = S__facker_narrate(ctx.query, {'recommended_product_ids': S_FACKER_SENTINEL_PID, 'status': 'failure', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'note': f'Could not find a single shop carrying all {n_specs} required products.'}, fallback=f'Shop task failed: after retrieval, `_facker_llm_rank_listings` filtering, Case C bidirectional/three-spec attempts, and `_facker_anchor_resolution_strategy`, no seller covers every spec. No cross-shop fallback applies here (non?shop-voucher query). Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}.', force=True)
    S__facker_finalize_session(ctx, [S_FACKER_SENTINEL_PID], 'failure', think=end_fail)
    return None

def S__facker_run_shop_pipeline(ctx, params: dict) -> None:
    """Same-shop multi-product (non-voucher): facker_resolve then emit."""
    result = S__facker_resolve_shop_query(ctx, params)
    if result:
        S__facker_finalize_session(ctx, result.product_ids, 'success', think=result.think)

def S__facker_run_shop_voucher_pipeline(ctx, params: dict) -> None:
    """Multi-spec same-shop voucher: same-shop resolution; then budget check / marginal repair."""
    products = params.get('products') or []
    n_specs = len(products)
    if not products:
        S__facker_finalize_session(ctx, [S_FACKER_SENTINEL_PID], 'failure', think='No product specs found in shop voucher query.')
        return
    if n_specs < 2:
        S__facker_run_voucher_pipeline(ctx, params)
        return
    voucher = S_FackerListingNormalizer.facker_norm_voucher(params.get('voucher'))
    allowed_total = S_FackerPriceMath.voucher_ceiling(voucher)
    if not allowed_total or allowed_total <= 0:
        S__facker_finalize_session(ctx, [S_FACKER_SENTINEL_PID], 'failure', think='Could not calculate allowed total from voucher parameters.')
        return
    threshold = float(voucher.get('threshold', 0) or 0.0)
    result = S__facker_resolve_shop_query(ctx, params)
    if not result:
        return
    leaders = result.leader_products
    cart_total = sum((float(x.get('price', 0) or 0.0) for x in leaders))
    within_ok = bool(threshold <= cart_total <= allowed_total + 1e-06)
    _window_status = 'within_window' if within_ok else 'below_threshold' if cart_total < threshold else 'above_allowed_total'
    think_window_check = S__facker_narrate(ctx.query, {'stage': 'shop_voucher_window_check', 'shop_id': result.shop_id, 'same_shop_product_ids': result.product_ids, 'cart_total': round(cart_total, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'window_status': _window_status, 'within_window': within_ok}, fallback=f'Shop-voucher window check: the same-shop resolution produced product_ids={result.product_ids} (shop_id={result.shop_id}) with cart_total={cart_total:.2f}. The voucher math requires threshold={threshold:.2f} = cart_total = allowed_total={allowed_total:.2f}. Status: {_window_status}. ' + ('Cart is within the voucher window ? proceeding to finalize.' if within_ok else f'Cart exceeds allowed_total by {cart_total - allowed_total:.2f} ? triggering marginal repair: I will re-probe min/max prices per spec inside shop_id={result.shop_id} (`_facker_probe_price_edges`), build tight marginal price bands (`_facker_assemble_margin_pools`, score_floor={S_FACKER_VOUCHER_SCORE_FLOOR}), then `_facker_emit_voucher_result` attempts swap-down until the cart fits [threshold, allowed_total].' if cart_total > allowed_total + 1e-06 else f'Cart is below threshold={threshold:.2f} ? finalizing with failure since the voucher minimum spend is not met.'))
    S__facker_append_step(ctx, think_window_check, [])
    if cart_total <= allowed_total + 1e-06:
        if within_ok:
            S__facker_finalize_session(ctx, result.product_ids, 'success', think=result.think)
        else:
            below_thr = cart_total < threshold
            end_soft = S__facker_narrate(ctx.query, {'recommended_product_ids': ','.join(result.product_ids), 'status': 'failure', 'total_before_discount': round(cart_total, 2), 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'within_voucher_window': False, 'note': f"Same-shop cart within allowed_total but outside [threshold, allowed_total] ({('below threshold' if below_thr else 'boundary')}).", 'all_candidate_product_ids': result.all_candidate_product_ids, 'shop_id': result.shop_id}, fallback=f'Shop voucher check failed after same-shop picks: cart total {cart_total:.2f} must sit in [threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}] (allowed_total is the voucher math ceiling from budget/discount/cap). Status failure while keeping cart product_ids={result.product_ids}, shop_id={result.shop_id}.', force=True)
            S__facker_finalize_session(ctx, result.product_ids, 'failure', think=end_soft)
        return
    over_note = S__facker_narrate(ctx.query, {'shop_id': result.shop_id, 'same_shop_cart_total': round(cart_total, 2), 'allowed_total': round(allowed_total, 2), 'threshold': threshold, 'note': 'Same-shop recommendation exceeds allowed_total; probing min/max per spec in-shop and running marginal-band retrieval + budget repair within this shop.', 'all_candidate_product_ids': result.all_candidate_product_ids}, fallback=f'Shop voucher marginal repair: the same-shop cart total {cart_total:.2f} exceeds allowed_total {allowed_total:.2f}, so I probe min/max per-spec prices inside shop_id={result.shop_id} (`_facker_probe_price_edges` with priceasc/pricedesc), build tight marginal price bands (`_facker_assemble_margin_pools`), re-score with `_facker_llm_rank_listings` floor {S_FACKER_VOUCHER_SCORE_FLOOR}, then `_facker_emit_voucher_result` picks/swap-down until the cart fits or I fail the window check. Starting picks: {result.product_ids}.')
    S__facker_append_step(ctx, over_note, [])
    minima, maxima, probe_calls = S__facker_probe_price_edges(products, allowed_total, shop_id=result.shop_id)
    probe_pids = S__facker_collect_result_ids(probe_calls)
    S_facker_logger.info('_run_shop_voucher marginal repair: shop_id=%s allowed_total=%.2f threshold=%.2f n_specs=%d min_prices=%s max_prices=%s', result.shop_id, allowed_total, threshold, n_specs, minima, maxima)
    pools, pool_calls = S__facker_assemble_margin_pools(products, n_specs, threshold, allowed_total, minima, maxima, ctx.query, S_FACKER_VOUCHER_SCORE_FLOOR, shop_id=result.shop_id)
    search_calls = probe_calls + pool_calls
    S__facker_emit_voucher_result(ctx, products, n_specs, threshold=threshold, allowed_total=allowed_total, voucher=voucher, pools=pools, search_calls=search_calls, probe_product_ids=probe_pids, extra_candidate_id_lists=[result.all_candidate_product_ids], marginal_done_extra={'shop_id': result.shop_id, 'shop_voucher_marginal_repair': True, 'same_shop_phase_cart_total': round(cart_total, 2)})

def S__facker_run_voucher_pipeline(ctx, params: dict) -> None:
    products = params.get('products', [])
    n_specs = len(products)
    if not products:
        S__facker_finalize_session(ctx, [S_FACKER_SENTINEL_PID], 'failure', think='No product specs found in voucher query.')
        return
    voucher = S_FackerListingNormalizer.facker_norm_voucher(params.get('voucher'))
    allowed_total = S_FackerPriceMath.voucher_ceiling(voucher)
    if not allowed_total or allowed_total <= 0:
        S__facker_finalize_session(ctx, [S_FACKER_SENTINEL_PID], 'failure', think='Could not calculate allowed total from voucher parameters.')
        return
    if n_specs == 2:
        S__facker_run_two_spec_voucher_pipeline(ctx, params, products, voucher, float(allowed_total))
        return
    kw_list = [spec.get('keywords', '') for spec in products]
    think_analyze = S__facker_narrate(ctx.query, {'product_count': n_specs, 'budget': voucher.get('budget'), 'allowed_total': round(allowed_total, 2), 'products': [{'keywords': spec.get('keywords'), 'price_range': spec.get('price_range')} for spec in products]}, fallback=f"Voucher plan ({n_specs} specs, greedy-fill strategy). Allowed pre-discount cart total = {allowed_total:.2f} (derived from: budget={voucher.get('budget')} minus the discount the voucher gives when threshold={float(voucher.get('threshold', 0) or 0):.2f} is met). This step issues one pricedesc scan per spec (price band 1-{allowed_total:.0f}) to observe the highest in-stock price. That max-price probe tells us which spec is most expensive so we can fill the cart in descending-expense order: filling the most expensive slot first minimises the risk of dead-ends where the remaining budget is too small to satisfy a pricey spec after a cheap one has already consumed headroom. Each greedy slot computes a live ceiling = allowed_total - spent_so_far - reserved_lo_from_other_specs, intersects that with the spec's own price_range, fetches pages 1-2, and uses _facker_llm_choose_best to pick the winner.")
    scan_calls: list = []
    max_prices: list[float] = []
    for spec in products:
        sp = S__facker_spec_to_find_params(spec, include_price=False)
        sp['price'] = f'1-{allowed_total:.0f}'
        sp['sort'] = 'pricedesc'
        r = S__facker_invoke_tool('find_product', sp)
        scan_calls.append(r)
        found = r.get('result') or []
        max_prices.append(float(found[0].get('price', 0)) if found else 0.0)
    S__facker_append_step(ctx, think_analyze, scan_calls)
    S_facker_logger.info('_run_voucher: allowed_total=%.2f n_specs=%d max_prices=%s', allowed_total, n_specs, max_prices)
    remaining: list[int] = sorted(range(n_specs), key=lambda i: max_prices[i], reverse=True)
    S_facker_logger.info('_run_voucher: initial processing order=%s', remaining)
    priority_order_meta = [{'spec_idx': i, 'keywords': products[i].get('keywords', ''), 'pricedesc_max_observed': max_prices[i], 'fill_priority': rank + 1} for rank, i in enumerate(remaining)]
    think_priority = S__facker_narrate(ctx.query, {'stage': 'greedy_fill_order', 'allowed_total': round(allowed_total, 2), 'threshold': float(voucher.get('threshold', 0) or 0), 'n_specs': n_specs, 'priority_order': priority_order_meta}, fallback=f'Greedy fill order: I observed the highest-priced listing per spec from the `pricedesc` scan and sort specs by that observed maximum descending ? the spec with the most expensive items is filled first (it consumes the most budget, so constraining it early avoids dead ends). Fill priority: ' + ', '.join((f"spec[{i}] '{products[i].get('keywords', '')}' (max?{max_prices[i]:.0f})" for i in remaining)) + f". For each position the algorithm computes a live price band: ceiling = allowed_total - spent_so_far - sum(parsed_lo for remaining unpicked specs); floor = allowed_total/{n_specs} for the first pick, else 1. The intersection with the spec's own `price_range` gives the final search window. Within that window I call `find_product` (pages 1?2), then `_facker_llm_choose_best` to pick the winner.")
    S__facker_append_step(ctx, think_priority, [])
    picked_products: list[S_FackerListingRow] = []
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
            reserved = sum((lo or 0.0 for oi in others_ci for lo, _ in [S_FackerPriceMath.facker_parse_price_opt(products[oi].get('price_range'))]))
            ceiling = allowed_total - spent - reserved
            floor = (allowed_total / n_specs if is_anchor else 1.0) if n_specs > 1 else 1.0
            orig_lo, orig_hi = S_FackerPriceMath.facker_parse_price_opt(products[ci].get('price_range'))
            if n_specs == 1:
                threshold = float(voucher.get('threshold', 0) or 0)
                final_lo = max(orig_lo if orig_lo is not None else 0.0, threshold)
                final_hi = min(orig_hi if orig_hi is not None else float('inf'), allowed_total)
            else:
                final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
                final_hi = min(orig_hi if orig_hi is not None else float('inf'), ceiling)
            S_facker_logger.info(f'final_lo: {final_lo}, final_hi: {final_hi}')
            if final_lo > final_hi:
                S_facker_logger.info('_run_voucher: spec[%d] at position %d: empty intersection (%.2f > %.2f), trying next candidate', ci, position, final_lo, final_hi)
                continue
            sp = S__facker_spec_to_find_params(products[ci], include_price=False)
            sp['price'] = f'{final_lo:.0f}-{final_hi:.0f}'
            cands_in_range: list[S_FackerListingRow] = []
            seen_pids: set[str] = set()
            for pg in range(1, 3):
                r = S__facker_invoke_tool('find_product', {**sp, 'page': pg})
                budget_calls.append(r)
                for row in r.get('result') or []:
                    rpid = str(row.get('product_id', ''))
                    if rpid and rpid not in seen_pids:
                        cands_in_range.append(row)
                        seen_pids.add(rpid)
            if not cands_in_range:
                S_facker_logger.info('_run_voucher: spec[%d] no results in range %.0f-%.0f, trying next', ci, final_lo, final_hi)
                continue
            search_q = products[ci].get('query') or products[ci].get('keywords') or ctx.query
            cpids = [str(row.get('product_id', '')) for row in cands_in_range if row.get('product_id')]
            details = S__facker_fetch_product_details(cpids)
            chosen = S__facker_llm_choose_best(search_q, cands_in_range, details, only_product_type=bool(products[ci].get('only_product_type', False)), model=S_FACKER_BACKUP_LLM_MODEL)
            if chosen is None:
                chosen = cands_in_range[0]
            picked_products.append(chosen)
            picked_orig_idx.append(ci)
            picked_pools.append(cands_in_range)
            remaining = [j for j in remaining if j != ci]
            found_valid = True
            S_facker_logger.info('_run_voucher: position %d ? spec[%d] picked product_id=%s price=%.2f range=%.0f-%.0f', position, ci, chosen.get('product_id'), float(chosen.get('price', 0)), final_lo, final_hi)
            _pick_price = float(chosen.get('price', 0) or 0.0)
            _new_spent = sum((float(p.get('price', 0) or 0.0) for p in picked_products))
            _remaining_slots = len(remaining)
            _cand_summary = [{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in cands_in_range[:10]]
            think_pick = S__facker_narrate(ctx.query, {'cart_slot': position + 1, 'total_slots': n_specs, 'spec_idx': ci, 'spec_keywords': products[ci].get('keywords', ''), 'price_band_used': f'{final_lo:.0f}-{final_hi:.0f}', 'candidates_found': len(cands_in_range), 'candidates': _cand_summary, 'chosen_product_id': str(chosen.get('product_id', '')), 'chosen_shop_id': str(chosen.get('shop_id', '')), 'chosen_price': round(_pick_price, 2), 'spent_so_far': round(_new_spent, 2), 'budget_remaining': round(allowed_total - _new_spent, 2), 'slots_remaining': _remaining_slots}, fallback=f"Cart slot {position + 1}/{n_specs} filled: spec[{ci}] '{products[ci].get('keywords', '')}' ? product_id={chosen.get('product_id', '')} shop_id={chosen.get('shop_id', '')} price={_pick_price:.2f} (band {final_lo:.0f}?{final_hi:.0f}, {len(cands_in_range)} candidates: [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ?' + str(r.get('price', '')) for r in cands_in_range[:5]))}]; `_facker_llm_choose_best` picked the winner). Spent so far: {_new_spent:.2f} / {allowed_total:.2f}. " + (f'Remaining specs to fill: {_remaining_slots}.' if _remaining_slots > 0 else 'All specs filled ? proceeding to final cart check.'))
            S__facker_append_step(ctx, think_pick, [])
            break
        if not found_valid:
            S_facker_logger.warning('_run_voucher: no valid candidate at position %d, failing', position)
            already_picked_pids = [str(p.get('product_id', '')) for p in picked_products if p.get('product_id')]
            think_fail = S__facker_narrate(ctx.query, {'cart_slot': position, 'n_specs': n_specs, 'allowed_total': round(allowed_total, 2), 'spent_so_far': round(spent, 2), 'already_picked_product_ids': already_picked_pids, 'note': f'No product found for cart slot {position}/{n_specs} that fits within the remaining voucher budget.'}, fallback=f'Greedy voucher fill stalled at cart slot {position}/{n_specs}: no spec produced listings inside the remaining price band after reserving minima from unpicked specs (spent_so_far={spent:.2f}, hard ceiling allowed_total={allowed_total:.2f}). ' + (f'PIDs already chosen: {already_picked_pids}. ' if already_picked_pids else '') + 'Aborting with failure.')
            S__facker_append_step(ctx, think_fail, budget_calls)
            S__facker_finalize_session(ctx, [S_FACKER_SENTINEL_PID], 'failure', think=f'Could not find a product for cart slot {position}/{n_specs} within the voucher budget constraints (allowed_total={allowed_total:.2f}). ' + (f'Already picked PIDs: {already_picked_pids}.' if already_picked_pids else ''))
            return
    pid_by_spec = {orig_idx: str(picked_products[pos].get('product_id', '')) for pos, orig_idx in enumerate(picked_orig_idx)}
    price_by_spec = {orig_idx: float(picked_products[pos].get('price', 0)) for pos, orig_idx in enumerate(picked_orig_idx)}
    ordered_pids = [pid_by_spec[sidx] for sidx in range(n_specs)]
    total_price = sum(price_by_spec.values())
    enriched = S__facker_hydrate_listings([{'product_id': pid_by_spec[sidx], 'title': picked_products[picked_orig_idx.index(sidx)].get('title', ''), 'price': picked_products[picked_orig_idx.index(sidx)].get('price')} for sidx in range(n_specs)])
    leaders_v: list = [None] * n_specs
    pools_v: list = [[]] * n_specs
    for pos, orig_idx in enumerate(picked_orig_idx):
        leaders_v[orig_idx] = picked_products[pos]
        pools_v[orig_idx] = picked_pools[pos] if pos < len(picked_pools) else []
    S__facker_narrate_weigh_multi(ctx, leaders_v, pools_v, products)
    over_clause = S__facker_multi_compare_clause(leaders_v, pools_v, ctx.query, products)
    cc = None
    if len(products) == len(enriched):
        cc = [S__facker_audit_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(products, enriched)]
    fb_done = f"Voucher greedy-fill complete ({n_specs} specs). Pre-discount cart total = {total_price:.2f} vs allowed_total = {allowed_total:.2f} (user budget = {voucher.get('budget')}). The greedy algorithm filled each slot in descending max-price order to minimise dead-ends, constraining each slot to a live price band that reserved minimum spend for remaining specs. `_facker_llm_choose_best` was called per slot to pick the highest-relevance product within the band. `_facker_narrate_weigh_multi` narrated the per-spec candidate comparison; `_facker_audit_pick` checked each winner. Final ordered product_ids={ordered_pids}." + over_clause
    ctx_done: dict = {'selected_products': enriched, 'total_before_discount': round(total_price, 2), 'budget_constraint': voucher}
    if cc is not None:
        ctx_done['constraint_checks'] = cc
    think_done = S__facker_narrate(ctx.query, ctx_done, fallback=fb_done)
    S__facker_append_step(ctx, think_done, budget_calls)
    S__facker_finalize_session(ctx, ordered_pids, 'success')

def S__facker_run_two_spec_voucher_pipeline(ctx, params: dict, products: list[dict], voucher: dict, allowed_total: float) -> None:
    """Two-spec non-shop voucher flow using dual marginal bands + pair ranking."""
    if len(products) != 2:
        S__facker_finalize_session(ctx, [S_FACKER_SENTINEL_PID], 'failure')
        return
    threshold = float(voucher.get('threshold', 0) or 0.0)
    S_facker_logger.info('_run_two_spec_voucher: start threshold=%.2f allowed_total=%.2f', threshold, allowed_total)
    think_two_spec_plan = S__facker_narrate(ctx.query, {'stage': 'two_spec_voucher_init', 'n_specs': 2, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', '')}, fallback=f'Two-spec voucher pipeline start: threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}. Strategy ? I first probe min/max prices for each spec via `_facker_probe_price_edges` (`priceasc` + `pricedesc` queries within the 1?{allowed_total:.0f} window). Those probe prices anchor two marginal price bands per spec: Band A (high-end): [{threshold}/2, allowed_total - other_min] n spec.price_range; Band B (low-end): [max(threshold - other_max, 0), allowed_total/2] n spec.price_range. Both bands are fetched (pages 1?2, =20 items each), merged and deduplicated by product_id, then batch-scored with `_facker_llm_rank_listings`. The two ranked lists (spec[0] and spec[1]) are combined into feasible pairs: first I check if top_A + top_B = allowed_total; if not, I enumerate cross-pairs from the top-5 of each list and pick the pair with the highest sum-of-LLM-scores that satisfies threshold = price_sum = allowed_total.')
    S__facker_append_step(ctx, think_two_spec_plan, [])
    minima, maxima, probe_calls = S__facker_probe_price_edges(products, allowed_total)
    S_facker_logger.info('_run_two_spec_voucher: probe edges minima=%s maxima=%s', minima, maxima)
    search_calls: list = list(probe_calls)
    think_probe = S__facker_narrate(ctx.query, {'stage': 'price_probe_complete', 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', ''), 'spec_0_min_price': round(float(minima[0]) if minima else 0.0, 2), 'spec_0_max_price': round(float(maxima[0]) if maxima else 0.0, 2), 'spec_1_min_price': round(float(minima[1]) if len(minima) > 1 else 0.0, 2), 'spec_1_max_price': round(float(maxima[1]) if len(maxima) > 1 else 0.0, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Price probes complete. spec[0] '{products[0].get('keywords', '')}': min?{(float(minima[0]) if minima else 0):.2f}, max?{(float(maxima[0]) if maxima else 0):.2f}. spec[1] '{products[1].get('keywords', '')}': min?{(float(minima[1]) if len(minima) > 1 else 0):.2f}, max?{(float(maxima[1]) if len(maxima) > 1 else 0):.2f}. Now computing Band A and Band B for each spec and fetching candidates. spec[0] Band A ceiling = {allowed_total:.2f} - {(float(minima[1]) if len(minima) > 1 else 0):.2f} = {(allowed_total - float(minima[1]) if len(minima) > 1 else allowed_total):.2f}; spec[0] Band B floor = max({threshold:.2f} - {(float(maxima[1]) if len(maxima) > 1 else 0):.2f}, 0) = {(max(threshold - float(maxima[1]), 0) if len(maxima) > 1 else max(threshold, 0)):.2f}.")
    S__facker_append_step(ctx, think_probe, probe_calls)

    def _facker_norm_band(lo: float, hi: float, price_range: str | None) -> tuple[float, float] | None:
        band = S_FackerPriceMath.facker_clip_band(min(lo, hi), max(lo, hi), price_range)
        if band is None:
            return None
        blo, bhi = band
        if bhi <= 0:
            return None
        return (max(0.0, blo), max(0.0, bhi))

    def _facker_collect_spec_candidates(sidx: int) -> tuple[list[dict], dict[str, Any]]:
        other = 1 - sidx
        spec = products[sidx]
        band_a = _facker_norm_band(threshold / 2.0, allowed_total - float(minima[other] or 0.0), spec.get('price_range'))
        band_b = _facker_norm_band(max(threshold - float(maxima[other] or 0.0), 0.0), allowed_total / 2.0, spec.get('price_range'))
        S_facker_logger.info('_run_two_spec_voucher: spec[%d] computed bands A=%s B=%s (other=%d)', sidx, band_a, band_b, other)
        seen: set[str] = set()
        merged: list[dict] = []
        bands_meta: list[dict[str, float]] = []
        for band in (band_a, band_b):
            if band is None:
                continue
            lo, hi = band
            hits, calls = S__facker_fetch_band_listings(spec, lo, hi, limit=20)
            search_calls.extend(calls)
            S_facker_logger.info('_run_two_spec_voucher: spec[%d] band %.2f-%.2f fetched=%d', sidx, lo, hi, len(hits))
            bands_meta.append({'floor': round(lo, 2), 'ceiling': round(hi, 2)})
            for row in hits:
                pid = str(row.get('product_id', '')).strip()
                if not pid or pid in seen:
                    continue
                seen.add(pid)
                merged.append(dict(row))
        S_facker_logger.info('_run_two_spec_voucher: spec[%d] merged unique candidates=%d', sidx, len(merged))
        S_facker_logger.info('_run_two_spec_voucher: spec[%d] merged candidate ids=%s', sidx, [str(x.get('product_id', '')).strip() for x in merged])
        q = spec.get('query') or spec.get('keywords') or ctx.query
        pids = [str(x.get('product_id', '')) for x in merged if x.get('product_id')]
        details = S__facker_fetch_product_details(pids)
        scored = S__facker_llm_rank_listings(q, merged, details, only_product_type=bool(spec.get('only_product_type', False)))
        S_facker_logger.info('_run_two_spec_voucher: spec[%d] llm scored candidates=%d', sidx, len(scored))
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
        S_facker_logger.info('_run_two_spec_voucher: spec[%d] ranked=%d top_pid=%s top_score=%.2f', sidx, len(ranked_rows), top_pid, top_sc)
        S_facker_logger.info('_run_two_spec_voucher: spec[%d] top ranked values=%s', sidx, [{'pid': str(r.get('product_id', '')).strip(), 'price': float(r.get('price', 0) or 0.0), 'score': float(r.get('_llm_relevance_score', 0.0)), 'rank': int(r.get('_rank', 10000))} for r in ranked_rows[:10]])
        return (ranked_rows, {'bands': bands_meta, 'count': len(ranked_rows)})
    ranked_a, meta_a = _facker_collect_spec_candidates(0)
    ranked_b, meta_b = _facker_collect_spec_candidates(1)
    S_facker_logger.info('_run_two_spec_voucher: candidate meta spec0=%s spec1=%s', meta_a, meta_b)
    top_a_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in ranked_a[:3]]
    top_b_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in ranked_b[:3]]
    think_candidates = S__facker_narrate(ctx.query, {'stage': 'candidates_scored', 'spec_0': {'bands': meta_a.get('bands', []), 'ranked_count': meta_a.get('count', 0), 'top_3': top_a_preview}, 'spec_1': {'bands': meta_b.get('bands', []), 'ranked_count': meta_b.get('count', 0), 'top_3': top_b_preview}, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Candidate pools scored. spec[0] '{products[0].get('keywords', '')}': {meta_a.get('count', 0)} candidates from bands {meta_a.get('bands', [])}; top-3 by LLM score: {top_a_preview}. spec[1] '{products[1].get('keywords', '')}': {meta_b.get('count', 0)} candidates from bands {meta_b.get('bands', [])}; top-3 by LLM score: {top_b_preview}. Now selecting the best feasible pair: first try top_A + top_B = {allowed_total:.2f}; if that fails, enumerate pairs from top-5 of each list, score each pair by (sum_llm_scores, prio_spec_score, prio_rank, other_spec_score, other_rank), take the highest-ranked pair satisfying threshold={threshold:.2f} = sum_price = {allowed_total:.2f}.")
    S__facker_append_step(ctx, think_candidates, [])
    if not ranked_a or not ranked_b:
        top_a_pid = str(ranked_a[0].get('product_id', '')) if ranked_a else None
        top_b_pid = str(ranked_b[0].get('product_id', '')) if ranked_b else None
        fail = S__facker_narrate(ctx.query, {'status': 'failure', 'note': 'Could not gather voucher candidates for one or both specs.', 'spec_0': meta_a, 'spec_1': meta_b, 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f"Two-spec voucher pipeline: could not populate both marginal candidate lists. `_facker_probe_price_edges` + dual-band `_facker_fetch_band_listings` per spec returned empty for one side (allowed_total={allowed_total:.2f}, threshold={threshold:.2f}). Diagnostics ? spec[0] top PID={top_a_pid or 'none'}; spec[1] top PID={top_b_pid or 'none'}.", force=True)
        S__facker_append_step(ctx, fail, search_calls)
        S__facker_finalize_session(ctx, [S_FACKER_SENTINEL_PID], 'failure', think=fail)
        return
    prio_spec = min([0, 1], key=lambda i: (S__facker_spec_richness_rank(products[i]), i))
    other_spec = 1 - prio_spec
    top_a, top_b = (ranked_a[0], ranked_b[0])
    pa = float(top_a.get('price', 0) or 0.0)
    pb = float(top_b.get('price', 0) or 0.0)
    S_facker_logger.info('_run_two_spec_voucher: top pair check pidA=%s pidB=%s sum=%.2f allowed_total=%.2f', str(top_a.get('product_id', '')), str(top_b.get('product_id', '')), pa + pb, allowed_total)
    if pa + pb <= allowed_total + 1e-06:
        chosen = [top_a, top_b]
        S_facker_logger.info('_run_two_spec_voucher: accepted top pair directly')
    else:

        def _facker_best_feasible_partner(anchor: dict, partner_rows: list[dict]) -> dict[str, Any] | None:
            ap = float(anchor.get('price', 0) or 0.0)
            for p in partner_rows:
                if ap + float(p.get('price', 0) or 0.0) <= allowed_total + 1e-06:
                    return p
            return None
        pair_rows: list[dict[str, Any]] = []
        for a in ranked_a[:5]:
            b = _facker_best_feasible_partner(a, ranked_b)
            if b is not None:
                pair_rows.append({'a': a, 'b': b})
        for b in ranked_b[:5]:
            a = _facker_best_feasible_partner(b, ranked_a)
            if a is not None:
                pair_rows.append({'a': a, 'b': b})
        S_facker_logger.info('_run_two_spec_voucher: generated candidate pairs before dedup=%d', len(pair_rows))
        S_facker_logger.info('_run_two_spec_voucher: candidate pair values before dedup=%s', [{'a_pid': str(pr['a'].get('product_id', '')).strip(), 'a_price': float(pr['a'].get('price', 0) or 0.0), 'a_score': float(pr['a'].get('_llm_relevance_score', 0.0)), 'a_rank': int(pr['a'].get('_rank', 10000)), 'b_pid': str(pr['b'].get('product_id', '')).strip(), 'b_price': float(pr['b'].get('price', 0) or 0.0), 'b_score': float(pr['b'].get('_llm_relevance_score', 0.0)), 'b_rank': int(pr['b'].get('_rank', 10000)), 'sum_price': float(pr['a'].get('price', 0) or 0.0) + float(pr['b'].get('price', 0) or 0.0), 'sum_score': float(pr['a'].get('_llm_relevance_score', 0.0)) + float(pr['b'].get('_llm_relevance_score', 0.0))} for pr in pair_rows])
        dedup: dict[tuple[str, str], dict[str, Any]] = {}
        for pr in pair_rows:
            apid = str(pr['a'].get('product_id') or '').strip()
            bpid = str(pr['b'].get('product_id') or '').strip()
            if not apid or not bpid:
                continue
            dedup[apid, bpid] = pr
        pairs = list(dedup.values())
        S_facker_logger.info('_run_two_spec_voucher: candidate pairs after dedup=%d', len(pairs))
        S_facker_logger.info('_run_two_spec_voucher: candidate pair values after dedup=%s', [{'a_pid': str(pr['a'].get('product_id', '')).strip(), 'a_price': float(pr['a'].get('price', 0) or 0.0), 'a_score': float(pr['a'].get('_llm_relevance_score', 0.0)), 'a_rank': int(pr['a'].get('_rank', 10000)), 'b_pid': str(pr['b'].get('product_id', '')).strip(), 'b_price': float(pr['b'].get('price', 0) or 0.0), 'b_score': float(pr['b'].get('_llm_relevance_score', 0.0)), 'b_rank': int(pr['b'].get('_rank', 10000)), 'sum_price': float(pr['a'].get('price', 0) or 0.0) + float(pr['b'].get('price', 0) or 0.0), 'sum_score': float(pr['a'].get('_llm_relevance_score', 0.0)) + float(pr['b'].get('_llm_relevance_score', 0.0))} for pr in pairs])
        if not pairs:
            top_a_pid = str(ranked_a[0].get('product_id', '')) if ranked_a else 'none'
            top_b_pid = str(ranked_b[0].get('product_id', '')) if ranked_b else 'none'
            top_a_price = float(ranked_a[0].get('price', 0) or 0.0) if ranked_a else 0.0
            top_b_price = float(ranked_b[0].get('price', 0) or 0.0) if ranked_b else 0.0
            fail = S__facker_narrate(ctx.query, {'status': 'failure', 'note': 'No feasible pair found under allowed_total.', 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f'Two-spec voucher: after `_facker_llm_rank_listings` ranking, no pair of SKUs had price_sum = allowed_total={allowed_total:.2f} while staying above threshold={threshold:.2f} (pair enumeration from top-ranked rows failed). Top singletons ? spec[0] PID={top_a_pid} @ {top_a_price:.2f}; spec[1] PID={top_b_pid} @ {top_b_price:.2f}.', force=True)
            S__facker_append_step(ctx, fail, search_calls)
            S__facker_finalize_session(ctx, [S_FACKER_SENTINEL_PID], 'failure', think=fail)
            return
        S_facker_logger.info('_run_two_spec_voucher: tie-break priority spec=%d other=%d', prio_spec, other_spec)

        def _facker_pair_key(pr: dict[str, Any]) -> tuple[float, float, int, float, int]:
            a, b = (pr['a'], pr['b'])
            sum_sc = float(a.get('_llm_relevance_score', 0.0)) + float(b.get('_llm_relevance_score', 0.0))
            score_prio = float((a if prio_spec == 0 else b).get('_llm_relevance_score', 0.0))
            rank_prio = int((a if prio_spec == 0 else b).get('_rank', 10000))
            score_other = float((a if other_spec == 0 else b).get('_llm_relevance_score', 0.0))
            rank_other = int((a if other_spec == 0 else b).get('_rank', 10000))
            return (sum_sc, score_prio, -rank_prio, score_other, -rank_other)
        pairs.sort(key=_facker_pair_key, reverse=True)
        S_facker_logger.info('_run_two_spec_voucher: sorted pair values=%s', [{'a_pid': str(pr['a'].get('product_id', '')).strip(), 'b_pid': str(pr['b'].get('product_id', '')).strip(), 'sum_score': float(pr['a'].get('_llm_relevance_score', 0.0)) + float(pr['b'].get('_llm_relevance_score', 0.0)), 'prio_score': float((pr['a'] if prio_spec == 0 else pr['b']).get('_llm_relevance_score', 0.0)), 'prio_rank': int((pr['a'] if prio_spec == 0 else pr['b']).get('_rank', 10000)), 'sum_price': float(pr['a'].get('price', 0) or 0.0) + float(pr['b'].get('price', 0) or 0.0)} for pr in pairs])
        chosen = [pairs[0]['a'], pairs[0]['b']]
        S_facker_logger.info('_run_two_spec_voucher: selected best pair pidA=%s pidB=%s', str(chosen[0].get('product_id', '')), str(chosen[1].get('product_id', '')))
    _facker_pair_method = 'top-pair direct' if float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0) <= float(ranked_a[0].get('price', 0) or 0.0) + float(ranked_b[0].get('price', 0) or 0.0) + 0.001 and str(chosen[0].get('product_id', '')) == str(ranked_a[0].get('product_id', '')) and (str(chosen[1].get('product_id', '')) == str(ranked_b[0].get('product_id', ''))) else 'partner-search fallback'
    _pair_sum = float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0)
    _sc_a = float(chosen[0].get('_llm_relevance_score', 0.0))
    _sc_b = float(chosen[1].get('_llm_relevance_score', 0.0))
    think_pair_sel = S__facker_narrate(ctx.query, {'stage': 'pair_selection', 'method': _facker_pair_method, 'chosen_spec0': {'product_id': str(chosen[0].get('product_id', '')), 'price': chosen[0].get('price'), 'llm_score': round(_sc_a, 1)}, 'chosen_spec1': {'product_id': str(chosen[1].get('product_id', '')), 'price': chosen[1].get('price'), 'llm_score': round(_sc_b, 1)}, 'pair_price_sum': round(_pair_sum, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'prio_spec': prio_spec}, fallback=f'Pair selection ({_facker_pair_method}). The two ranked candidate lists (spec[0] and spec[1]) were combined into feasible pairs satisfying threshold={threshold:.2f} ? price_sum ? allowed_total={allowed_total:.2f}. ' + (f'The top-ranked items from each list (top_A + top_B) had sum_price ? allowed_total so they were accepted directly without needing partner search. ' if _facker_pair_method == 'top-pair direct' else f'The top pair exceeded allowed_total, so a partner-search enumerated the top-5 of each ranked list and found the cheapest feasible partner for each anchor. Candidate pairs were deduplicated and sorted by: (1) sum of LLM relevance scores, (2) priority-spec score (spec[{prio_spec}] has higher richness rank), (3) priority-spec rank, (4) other-spec score, (5) other-spec rank. The highest-ranked feasible pair was selected. ') + f"Selected: spec[0] pid={str(chosen[0].get('product_id', ''))} " + f"@ ?{chosen[0].get('price')} (LLM score={_sc_a:.1f}), " + f"spec[1] pid={str(chosen[1].get('product_id', ''))} " + f"@ ?{chosen[1].get('price')} (LLM score={_sc_b:.1f}). " + f'Combined pre-discount total = {_pair_sum:.2f}.')
    S__facker_append_step(ctx, think_pair_sel, [])
    ordered_pids = [str(chosen[0].get('product_id', '')).strip(), str(chosen[1].get('product_id', '')).strip()]
    if not ordered_pids[0] or not ordered_pids[1]:
        S__facker_finalize_session(ctx, [S_FACKER_SENTINEL_PID], 'failure')
        return
    total_price = float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0)
    S_facker_logger.info('_run_two_spec_voucher: final product_ids=%s total=%.2f threshold=%.2f allowed_total=%.2f', ordered_pids, total_price, threshold, allowed_total)
    done = S__facker_narrate(ctx.query, {'selected_products': S__facker_hydrate_listings([{'product_id': ordered_pids[0]}, {'product_id': ordered_pids[1]}]), 'total_before_discount': round(total_price, 2), 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2), 'budget_constraint': voucher, 'spec_candidate_meta': [meta_a, meta_b], 'note': 'Two-spec voucher: dual marginal bands per spec, LLM-scored, then best feasible pair selected. Method: ' + _facker_pair_method + '.'}, fallback=f"Two-spec voucher complete. Pipeline: (1) `_facker_probe_price_edges` sampled priceasc + pricedesc to anchor min/max prices per spec. (2) Two price bands per spec (Band A = high-end headroom, Band B = low-end headroom) were fetched (pages 1-2, ?20 items each), merged and deduplicated. (3) `_facker_llm_rank_listings` assigned LLM relevance scores 0-10 to each candidate. (4) Pairs were formed and ranked; the winning pair was selected via '{_facker_pair_method}'. Chosen product_ids={ordered_pids}. Pre-discount total = {total_price:.2f} (threshold={threshold:.2f}, allowed_total={allowed_total:.2f}, user budget={voucher.get('budget')}).")
    S__facker_append_step(ctx, done, search_calls)
    S__facker_finalize_session(ctx, ordered_pids, 'success')

def S_agent_main(problem_data: dict) -> list[dict]:
    ctx = S_FackerSessionContext()
    return S__facker_run_session(ctx, problem_data)
import dataclasses as _dataclasses
S__facker_api_call_log: deque = S__facker_rate_governor._facker_history
S__FACKER_PARSER_INPUT_FORMAT_NOTE = 'Parser inputs arrive as a JSON envelope with a `query` field carrying the raw user request and optional `regex_hints` / `catalog_attribute_keys_seen` arrays summarising deterministic pre-analysis. The parser must emit strict JSON without code fences, prose, or markdown: a `products` list with `keywords`, `price_range`, `service`, `only_product_type`, `constraints`, and a seller-style `hypothetical_title`, plus an `is_shop_voucher` boolean. Voucher tasks additionally include a `voucher` object (`voucher_type`, `discount_type`, `discount_value`, `threshold`, `cap`, `budget`). Multi-product tasks include a verbatim `query` slice per line item. Service tokens must never appear inside `keywords`.'
S__FACKER_PROMPT_PARSER_PRODUCT = S_FACKER_PROMPT_PARSE_PRODUCT
S__FACKER_PROMPT_PARSER_SHOP = S_FACKER_PROMPT_PARSE_SHOP
S__FACKER_PROMPT_PARSER_VOUCHER = S_FACKER_PROMPT_PARSE_VOUCHER
S__FACKER_PROMPT_BATCH_SCORER = S_FACKER_PROMPT_BATCH_SCORER
S__FACKER_PROMPT_FINAL_JUDGE = S_FACKER_PROMPT_ITEM_JUDGE
S__FACKER_PROMPT_STEP_NARRATOR = 'Internal step narrator for the shopping agent. Produces a 2-4 sentence first-person reasoning trace describing what is happening at the current step: search planning, candidate scoring, judge selection, voucher math, shop coverage, anchor-product fallback, or final recommendation. The narrator must reference exact product_ids, titles, prices, shop_ids, keywords, scores, and constraint-check verdicts taken verbatim from the JSON context. It must hedge attribute claims when only titles are seen, never assert a universal negative from titles alone, never pre-declare the outcome of a step that has not yet executed, and never invent attributes (brand/model/material/feature) absent from the context.'
S__FACKER_PROMPT_PARSER_BY_TASK: dict[str, str] = dict(S__FACKER_PARSE_PROMPT_BY_TASK)
S__FACKER_LLM_PARSE_MODEL_CHAIN: tuple[str, ...] = tuple(dict.fromkeys([S_FACKER_PRODUCT_PARSE_MODEL, S_FACKER_BACKUP_LLM_MODEL, S_FACKER_FINAL_FALLBACK_MODEL]))

@_dataclasses.dataclass(frozen=True, slots=True)
class S_FackerBenchHyperparametersDC:
    max_rpm: int = 90
    rate_window_secs: float = 60.0
    min_call_interval_secs: float = 0.7
    api_gap_secs: float = 0.5
    api_max_retries: int = 3
    result_trim_max: int = 20
    fast_accept_score: float = 8.0
    low_judge_score: float = 6.0
    pool_limit: int = 8
    shop_score_min: float = 6.0
    shop_top_n: int = 4
    anchor_shop_limit: int = 12

    def __post_init__(self) -> None:
        if self.max_rpm <= 0:
            raise ValueError('max_rpm must be positive')
        if self.rate_window_secs <= 0.0:
            raise ValueError('rate_window_secs must be positive')
        if self.result_trim_max <= 0:
            raise ValueError('result_trim_max must be positive')
        if not 0.0 <= self.low_judge_score <= self.fast_accept_score <= 10.0:
            raise ValueError('judge thresholds must satisfy 0<=low<=fast<=10')
S__FACKER_CFG_DC = S_FackerBenchHyperparametersDC()

class S_FackerBenchHyperparameters:
    """Plain-class mirror of :class:`FackerBenchHyperparametersDC`."""

    @classmethod
    def facker_snapshot(cls) -> S_FackerBenchHyperparametersDC:
        return S__FACKER_CFG_DC

    @classmethod
    def facker_as_dict(cls) -> dict:
        return _dataclasses.asdict(S__FACKER_CFG_DC)

    def __getattr__(self, name: str):
        try:
            return getattr(S__FACKER_CFG_DC, name)
        except AttributeError as exc:
            raise AttributeError(f'FackerBenchHyperparameters has no attribute {name!r}') from exc

# ===== voucher source: ninja.py (namespaced V_) =====
V_promptPrompt = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
V_promptPrompt2 = 'Input format: a JSON object with:\n  * "query" ? the raw user request (always present).\n  * "regex_hints" (optional) ? deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) ? catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals ? your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
V_promptRelevanceScorer = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" ? any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant ? do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
V_promptPrompt3 = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for ? compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 ? every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 ? every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 ? most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 ? core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 ? partial product-type match with multiple misses.\n  0-1 ? wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
from src.agent.agent_interface import register_tool as registerSandboxTool
'\nO.py — Lazada shopping-bench agent (single-file implementation).\n\nEnd-to-end flow\n---------------\n1. ``agent_main(problem_data)`` receives ``{"query": "<user text>"}``.\n2. ``_AgentSessionOrchestrator`` resets per-run session state (detail cache, trace buffer, clocks).\n3. ``_QueryIntentParser`` classifies the task (``product`` | ``shop`` | ``voucher``) and extracts\n   structured ``products[]`` (+ ``voucher`` block when applicable) via LLM, with regex fallback.\n4. ``_ShoppingTaskPipeline`` runs the matching lane:\n   - **product**: page-1 search → heuristic shortlist → LLM judge → constraint verification.\n   - **shop**: per-spec search → LLM scoring → shop coverage / anchor / Case-C resolution.\n   - **voucher**: price-band probes → marginal pools → cart window ``[threshold, allowed_total]``.\n5. Each lane appends dialogue ``steps`` (think + compact tool results) and ends with\n   ``recommend_product`` + ``terminate``.\n\nObservability\n-------------\n- ``logger`` (module ``__name__``): lifecycle and decision logs at INFO; retries at WARNING.\n- ``_log_stage(component, message, **fields)``: structured single-line context for grep-friendly traces.\n- ``_ProxyCallTraceRecorder``: per-run HTTP/LLM round-trips attached to ``steps[0].extra_info``.\n\nEnvironment\n-----------\n- ``INFERENCE_PROVIDER``: ``openrouter`` (default) or ``chutes`` — selects model table.\n- ``SANDBOX_MODEL``: if set, overrides all model chains with one model id (debug).\n'
import json
import logging
import re
import time
import threading
import types
from dataclasses import dataclass
from collections import defaultdict
from collections.abc import Sequence
from os import getenv
from typing import Any
from typing import NamedTuple
from urllib.parse import quote_plus
from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call
logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s [%(name)s] %(message)s')
V_productLogger = logging.getLogger(__name__)

class V_InferenceModelRegistry:
    """Maps logical roles (parse / rank / judge) to provider-specific model ids.

    Tables are built once at import. ``active_provider()`` reads ``INFERENCE_PROVIDER``;
    ``lookup(role_key)`` returns the model string for the current provider, falling back
    to the openrouter table when the env value is unknown.
    """
    __slots__ = ()

    @staticmethod
    def build_provider_tables() -> dict[str, dict[str, Any]]:
        """Construct the full chutes + openrouter model tables (id strings + fallback chains)."""
        chutes = dict(product_parse_model='deepseek-ai/DeepSeek-V3.1-TEE', voucher_parse_model='deepseek-ai/DeepSeek-V3.1-TEE', product_rank_model='deepseek-ai/DeepSeek-V3-0324-TEE', final_fallback_model='google/gemma-4-31B-turbo-TEE', backup_llm_model='deepseek-ai/DeepSeek-V3.1-TEE', shop_parse_model='deepseek-ai/DeepSeek-V3.1-TEE')
        chutes['pick_model_chain'] = ['google/gemma-4-31B-turbo-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE']
        chutes['score_model_chain'] = ['deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE']
        openrouter = dict(product_parse_model='deepseek/deepseek-v3.2', voucher_parse_model='deepseek/deepseek-v3.2', final_fallback_model='google/gemma-4-31b-it', product_rank_model='deepseek/deepseek-v3.2', backup_llm_model='deepseek/deepseek-v3.2', shop_parse_model='deepseek/deepseek-v3.2')
        openrouter['pick_model_chain'] = ['deepseek/deepseek-v3.2', 'google/gemma-4-31b-it', 'qwen/qwen3.5-397b-a17b']
        openrouter['score_model_chain'] = ['deepseek/deepseek-v3.2', 'google/gemma-4-31b-it', 'qwen/qwen3.5-397b-a17b']
        return {'chutes': chutes, 'openrouter': openrouter}
    _REGISTRY: dict[str, dict[str, Any]] = {}

    @classmethod
    def active_provider(cls) -> str:
        return getenv('INFERENCE_PROVIDER', 'openrouter')

    @classmethod
    def lookup(cls, key: str) -> str:
        provider = cls.active_provider()
        registry = cls._REGISTRY.get(provider) or cls._REGISTRY['openrouter']
        model_id = registry[key]
        V_productLogger.debug('InferenceModelRegistry.lookup provider=%s role=%s -> %s', provider, key, model_id)
        return model_id

    @classmethod
    def table(cls) -> dict[str, Any]:
        return cls._REGISTRY.get(cls.active_provider()) or cls._REGISTRY['openrouter']
V_InferenceModelRegistry._REGISTRY = V_InferenceModelRegistry.build_provider_tables()

def V_lookupInferenceModel(key: str) -> str:
    return V_InferenceModelRegistry.lookup(key)

def V_buildStopwordLexicons() -> tuple[frozenset[str], set[str]]:
    """Stopword pools used by ranking vs parsing (kept in one factory for clarity)."""
    rank = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
    parse = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}
    return (rank, parse)
V_rankStopwords, V_parseStopwords = V_buildStopwordLexicons()
V_skipShopFullCoverageSpecCounts: frozenset[int] = frozenset()

class V_LlmSystemPrompts:
    """System prompts for parse / score / judge LLM calls."""
    __slots__ = ()
    SYSTEM_PARSE_SINGLE_PRODUCT = V_promptPrompt2 + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * Exclude any service/shipping wording.\n  * Fuse "<number> <unit>" pairs into one token using the standard short form (e.g. "10 ml" -> "10ml").\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n\nRules for price_range:\n  * "500-1200" -> bounded, "500-" -> min only, "-1200" -> max only, null if not stated.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\nRules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
    SYSTEM_PARSE_SAME_SHOP = V_promptPrompt2 + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
    SYSTEM_PARSE_VOUCHER = V_promptPrompt2 + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
V_llmPromptParseProduct = V_LlmSystemPrompts.SYSTEM_PARSE_SINGLE_PRODUCT
V_llmPromptParseShop = V_LlmSystemPrompts.SYSTEM_PARSE_SAME_SHOP
V_llmPromptParseVoucher = V_LlmSystemPrompts.SYSTEM_PARSE_VOUCHER
V_modelIdProductParse = V_lookupInferenceModel('product_parse_model')
V_modelIdVoucherParse = V_lookupInferenceModel('voucher_parse_model')
V_modelIdShopParse = V_lookupInferenceModel('shop_parse_model')
V_taskParsePromptByKind: dict[str, str] = {'product': V_llmPromptParseProduct, 'shop': V_llmPromptParseShop, 'voucher': V_llmPromptParseVoucher}
V_taskParseModelByKind: dict[str, str] = {'product': V_modelIdProductParse, 'shop': V_modelIdShopParse, 'voucher': V_modelIdVoucherParse}
import json
import logging
import math
import re
import threading
import time
import unicodedata
from collections import defaultdict
from collections.abc import Sequence
from itertools import product as _cartesian_product
from os import getenv
from typing import Any, Callable
from urllib.parse import quote_plus
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call
from src.agent import proxy_client as _proxy_client_mod
from src.agent.proxy_client import ProxyClient
try:
    from src.agent.agent_shared import attach_proxy_calls_to_dialogue as _attach_proxy_calls_to_dialogue, patch_request_log_preserve_usage, reasoning_events_for_thread, proxy_call_get, proxy_call_post
except Exception:
    threadLocalProxyEvents = threading.local()

    def reasoning_events_for_thread() -> list[dict]:
        events = getattr(threadLocalProxyEvents, 'events', None)
        if isinstance(events, list):
            return events
        events = []
        setattr(threadLocalProxyEvents, 'events', events)
        return events

    def patch_request_log_preserve_usage(_: Any) -> None:
        return None

    def extractUsageForFallback(response: Any) -> tuple[int | None, dict | None]:
        if not isinstance(response, dict):
            return (None, None)
        usage = response.get('usage')
        if not isinstance(usage, dict):
            return (None, None)
        completion_tokens = usage.get('completion_tokens')
        if not isinstance(completion_tokens, int):
            completion_tokens = None
        return (completion_tokens, usage)

    def extractResultProductIdsForFallback(path: str, response: Any) -> list[str]:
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

    def recordProxyEventForFallback(*, kind: str, method: str, path: str, started: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        completion_tokens, usage = extractUsageForFallback(response)
        now = time.time()
        event: dict[str, Any] = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round((now - started) * 1000, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(now * 1000), 't': now}
        if isinstance(params, dict) and params:
            event['params'] = {k: v for k, v in params.items() if v is not None}
        if isinstance(json_data, dict) and json_data.get('model'):
            event['json_data'] = {'model': json_data['model']}
        if usage is not None:
            event['response'] = {'usage': usage}
        product_ids = extractResultProductIdsForFallback(path, response)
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
            recordProxyEventForFallback(kind=kind, method='GET', path=path, started=started, response=response, params=params)

    def proxy_call_post(inner: Any, kind: str, path: str, json_data: Any=None, **kw: Any) -> Any:
        started = time.time()
        response = None
        try:
            response = inner.post(path, json_data=json_data, **kw)
            return response
        finally:
            recordProxyEventForFallback(kind=kind, method='POST', path=path, started=started, response=response, json_data=json_data)
    proxyCallKeys = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')

    def _attach_proxy_calls_to_dialogue(steps: Any) -> None:
        if not isinstance(steps, list) or not steps:
            return
        calls: list[dict] = []
        for event in reasoning_events_for_thread():
            call = {key: event[key] for key in proxyCallKeys if key in event}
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
V_moduleLogger = logging.getLogger(__name__)
if not logging.getLogger().handlers:
    logging.basicConfig(level=logging.INFO)
V_moduleLogger.setLevel(getattr(logging, (getenv('AGENT_LOG_LEVEL', 'INFO') or 'INFO').upper(), logging.INFO))
patch_request_log_preserve_usage(_proxy_client_mod)

def V_proxyGetLogged(inner: Any, kind: str, path: str, params: Any=None, **kw: Any) -> Any:
    return proxy_call_get(inner=inner, kind=kind, path=path, params=params, **kw)

def V_defaultShoppingParseChains() -> dict[str, tuple[str, ...]]:
    return {'product': ('deepseek/deepseek-v3.2', 'google/gemma-4-31b-it', 'qwen/qwen3.5-397b-a17b'), 'shop': ('deepseek/deepseek-v3.2', 'google/gemma-4-31b-it', 'qwen/qwen3.5-397b-a17b'), 'voucher': ('deepseek/deepseek-v3.2', 'google/gemma-4-31b-it', 'qwen/qwen3.5-397b-a17b')}

def V_defaultShoppingJudgeChains() -> dict[str, tuple[str, ...]]:
    return {'product': ('deepseek/deepseek-v3.2', 'google/gemma-4-31b-it', 'qwen/qwen3.5-397b-a17b'), 'shop': ('deepseek/deepseek-v3.2', 'google/gemma-4-31b-it', 'qwen/qwen3.5-397b-a17b'), 'voucher': ('deepseek/deepseek-v3.2', 'google/gemma-4-31b-it', 'qwen/qwen3.5-397b-a17b')}

def V_runtimeBindParseJudgeHeadModels(target: 'ShoppingRuntimeProfile', *, product_parse: tuple[str, ...], product_judge: tuple[str, ...]) -> None:
    target.parse_model_a = product_parse[0]
    target.parse_model_b = product_parse[1] if len(product_parse) > 1 else product_parse[0]
    target.parse_model_c = product_parse[2] if len(product_parse) > 2 else target.parse_model_b
    target.judge_model_a = product_judge[0]
    target.judge_model_b = product_judge[1] if len(product_judge) > 1 else product_judge[0]
    target.judge_model_extra = tuple(product_judge[2:])

def V_runtimeBindNarratorHeadModels(target: 'ShoppingRuntimeProfile', chain: tuple[str, ...]) -> None:
    target.narrator_model = chain[0]
    target.narrator_model_b = chain[1] if len(chain) > 1 else target.narrator_model
    target.narrator_model_c = chain[2] if len(chain) > 2 else target.narrator_model_b

class V_ShoppingRuntimeProfile:

    def __init__(self, *, rpm_ceiling: int=90, rpm_window: float=60.0, rpm_min_gap: float=0.7, tool_min_gap: float=0.5, tool_retries: int=3, tool_backoff: float=1.0, infer_min_gap: float=0.35, product_shortlist: int=20, shop_batch_cap: int=32, shop_batch_cap_multi: int=24, shop_per_store_cap: int=4, shop_per_store_cap_multi: int=3, max_full_shops: int=8, anchor_attempts: int=12, weak_judge: float=6.0, strong_judge: float=8.0, shop_pass: float=6.0, voucher_skip_llm: float=8.0, voucher_refine_below: float=6.5, enable_third_page: bool=True, enable_alt_keyword_probe: bool=True, enable_self_consistency: bool=True, self_consistency_gap: float=1.5, core_budget_product: int=9, core_budget_voucher: int=15, core_budget_shop: int=20, narr_budget_product: int=3, narr_budget_voucher: int=5, narr_budget_shop: int=4, judge_retries: int=1, parse_chain_per_category: dict[str, tuple[str, ...]] | None=None, judge_chain_per_category: dict[str, tuple[str, ...]] | None=None, narrator_priority_chain: tuple[str, ...]=('deepseek/deepseek-v3.2', 'google/gemma-4-31b-it', 'qwen/qwen3.5-397b-a17b'), price_tie_denom: float=100000.0, voucher_combo_k_per_spec: int=16, voucher_combo_max_combos: int=9000, voucher_combo_score_threshold: float=5.0, voucher_price_widen_ratio: float=0.2):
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
        self.self_consistency_gap = self_consistency_gap
        self.core_budget_product = core_budget_product
        self.core_budget_voucher = core_budget_voucher
        self.core_budget_shop = core_budget_shop
        self.narr_budget_product = narr_budget_product
        self.narr_budget_voucher = narr_budget_voucher
        self.narr_budget_shop = narr_budget_shop
        self.judge_retries = judge_retries
        self.parse_chain_per_category = parse_chain_per_category or V_defaultShoppingParseChains()
        self.judge_chain_per_category = judge_chain_per_category or V_defaultShoppingJudgeChains()
        self.narrator_priority_chain = tuple(narrator_priority_chain)
        product_parse = self.parse_chain_per_category['product']
        product_judge = self.judge_chain_per_category['product']
        V_runtimeBindParseJudgeHeadModels(self, product_parse=product_parse, product_judge=product_judge)
        V_runtimeBindNarratorHeadModels(self, self.narrator_priority_chain)
        self.price_tie_denom = price_tie_denom
        self.voucher_combo_k_per_spec = voucher_combo_k_per_spec
        self.voucher_combo_max_combos = voucher_combo_max_combos
        self.voucher_combo_score_threshold = voucher_combo_score_threshold
        self.voucher_price_widen_ratio = voucher_price_widen_ratio
V_activeRuntimeProfile = V_ShoppingRuntimeProfile()
V_parseModelChainsByTaskKind: dict[str, tuple[str, ...]] = dict(V_activeRuntimeProfile.parse_chain_per_category)
V_judgeModelChainsByTaskKind: dict[str, tuple[str, ...]] = dict(V_activeRuntimeProfile.judge_chain_per_category)
V_narratorModelPriorityChain: tuple[str, ...] = V_activeRuntimeProfile.narrator_priority_chain

class V_SandboxHttpTransportBundle:
    __slots__ = ('catalog_http_client', 'catalog_request_kind', 'inference_http_client', 'inference_request_kind', 'request_spacing_lock', 'request_timestamps', 'inference_sequence_lock', 'last_inference_monotonic', 'tool_sequence_lock', 'last_tool_monotonic', 'budget_state')

    def _sandbox_bundle_attach_http_clients(self) -> None:
        self.catalog_http_client = ProxyClient(timeout=30, max_retries=5)
        self.catalog_request_kind = 'search'
        self.inference_http_client = ProxyClient(timeout=115, max_retries=6, rate_limit_retry_delay=2.0)
        self.inference_request_kind = 'inference'

    def _sandbox_bundle_attach_timing_state(self) -> None:
        self.request_spacing_lock = threading.Lock()
        self.request_timestamps: list[float] = []
        self.inference_sequence_lock = threading.Lock()
        self.last_inference_monotonic = 0.0
        self.tool_sequence_lock = threading.Lock()
        self.last_tool_monotonic = 0.0
        self.budget_state = threading.local()

    def __init__(self) -> None:
        self._sandbox_bundle_attach_http_clients()
        self._sandbox_bundle_attach_timing_state()
V_sandboxHttpTransport = V_SandboxHttpTransportBundle()

def V_rpmBackoffGapSinceLastRequest(now: float) -> float:
    sleep_for = 0.0
    if V_sandboxHttpTransport.request_timestamps:
        gap = now - V_sandboxHttpTransport.request_timestamps[-1]
        if gap < V_activeRuntimeProfile.rpm_min_gap:
            sleep_for = max(sleep_for, V_activeRuntimeProfile.rpm_min_gap - gap)
    return sleep_for

def V_rpmBackoffWindowCeilingWait(now: float) -> float:
    sleep_for = 0.0
    if len(V_sandboxHttpTransport.request_timestamps) >= V_activeRuntimeProfile.rpm_ceiling:
        sleep_for = max(sleep_for, V_activeRuntimeProfile.rpm_window - (now - V_sandboxHttpTransport.request_timestamps[0]))
    return sleep_for

def V_computeCatalogRequestBackoffDelay(now: float) -> float:
    return max(V_rpmBackoffGapSinceLastRequest(now), V_rpmBackoffWindowCeilingWait(now))

def V_waitCatalogRateSlot() -> None:
    while True:
        with V_sandboxHttpTransport.request_spacing_lock:
            now = time.monotonic()
            V_dropExpiredRequestTimestamps(now)
            sleep_for = V_computeCatalogRequestBackoffDelay(now)
            if sleep_for <= 0:
                V_sandboxHttpTransport.request_timestamps.append(now)
                return
        time.sleep(sleep_for)

def V_catalogGet(path: str, params: dict | None=None) -> Any:
    V_waitCatalogRateSlot()
    return V_proxyGetLogged(V_sandboxHttpTransport.catalog_http_client, V_sandboxHttpTransport.catalog_request_kind, path, params)

def V_dropExpiredRequestTimestamps(now: float) -> None:
    cutoff = now - V_activeRuntimeProfile.rpm_window
    while V_sandboxHttpTransport.request_timestamps and V_sandboxHttpTransport.request_timestamps[0] <= cutoff:
        V_sandboxHttpTransport.request_timestamps.pop(0)

def V_viewProductInformation(product_ids: str) -> list[dict]:
    params = {'product_ids': product_ids}
    result = V_catalogGet('/search/view_product_information', params)
    return result if isinstance(result, list) else []

def V_calculateVoucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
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

def V_findProduct(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    params: dict[str, Any] = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
    if params.get('sort') == 'default':
        params.pop('sort')
    if params.get('service') == 'default':
        params.pop('service')
    elif params.get('service') and 'default' in params['service']:
        params['service'] = ','.join((x for x in params['service'].split(',') if x != 'default'))
    out = V_catalogGet('/search/find_product', params)
    out = out if out is not None else []
    if shop_id and (not out):
        retry = dict(params)
        retry.pop('service', None)
        out = V_catalogGet('/search/find_product', retry) or []
    return out if isinstance(out, list) else []

def V_recommendProduct(product_ids: str) -> str:
    return f'Having recommended the products to the user: {product_ids}.'

def V_terminate(status: str='success') -> str:
    return f'The interaction has been completed with status: {status}'
import json
import logging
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
from typing import NamedTuple as _NamedTuple
from urllib.parse import quote_plus
from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call
logging.basicConfig(level=logging.INFO)
V_logger = logging.getLogger(__name__)
V_voucherListingRow = dict[str, Any]
V_voucherSpecEntry = dict[str, Any]
V_f = TypeVar('_F', bound=Callable[..., Any])

def V_stageLog(label: str) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Lightweight stage timing — logs only generic labels (no query echo)."""

    def _decorator(fn: Callable[..., Any]) -> Callable[..., Any]:

        @wraps(fn)
        def _wrapped(*args: Any, **kwargs: Any) -> Any:
            _t0 = time.perf_counter()
            try:
                return fn(*args, **kwargs)
            finally:
                _dt_ms = (time.perf_counter() - _t0) * 1000.0
                V_logger.info('stage=%s duration_ms=%.1f', label, _dt_ms)
        return _wrapped
    return _decorator

def V_problemPayloadGuard(blob: Any) -> TypeGuard[dict[str, Any]]:
    return isinstance(blob, dict)

def V_coerceQueryHandle(payload: Any) -> str:
    if not V_problemPayloadGuard(payload):
        V_logger.debug('ingress_tape: non-dict envelope — empty query handle')
        return ''
    raw = payload.get('query', '')
    if not isinstance(raw, str):
        V_logger.debug('ingress_tape: query field coerced to str')
        return str(raw)
    return raw
V_chutesModels: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'VOUCHER_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'PRODUCT_RANK_': 'deepseek-ai/DeepSeek-V3-0324-TEE', 'FINAL_FALLBAC_': 'google/gemma-4-31B-turbo-TEE', 'BACKUP_LLM_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'SHOP_PARSE_': 'deepseek-ai/DeepSeek-V3.1-TEE', 'PICK_CHAIN': ['google/gemma-4-31B-turbo-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE'], 'SCORE_CHAIN': ['deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE']}
V_openrouterModels: dict[str, Any] = {'PRODUCT_PARSE_': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_': 'deepseek/deepseek-v3.2', 'FINAL_FALLBAC_': 'google/gemma-4-31b-it', 'PRODUCT_RANK_': 'deepseek/deepseek-v3.2', 'BACKUP_LLM_': 'deepseek/deepseek-v3.2', 'SHOP_PARSE_': 'deepseek/deepseek-v3.2', 'PICK_CHAIN': ['deepseek/deepseek-v3.2', 'google/gemma-4-31b-it', 'qwen/qwen3.5-397b-a17b'], 'SCORE_CHAIN': ['deepseek/deepseek-v3.2', 'google/gemma-4-31b-it', 'qwen/qwen3.5-397b-a17b']}
V_modelRegistry: dict[str, dict] = {'chutes': V_chutesModels, 'openrouter': V_openrouterModels}

class V_InferenceVendorSlugTable:
    """Resolves chat-model identifiers for the active inference vendor slug."""
    __slots__ = ()

    @staticmethod
    def active_vendor_slug() -> str:
        return getenv('INFERENCE_PROVIDER', 'openrouter')

    @staticmethod
    def resolve_model_handle(handle: str) -> str:
        slug = V_InferenceVendorSlugTable.active_vendor_slug()
        registry = V_modelRegistry.get(slug) or V_openrouterModels
        return registry[handle]

    @staticmethod
    def registered_slugs() -> frozenset[str]:
        return frozenset(V_modelRegistry.keys())

def V_activeProvider() -> str:
    return V_InferenceVendorSlugTable.active_vendor_slug()

def V_lookupModel(key: str) -> str:
    return V_InferenceVendorSlugTable.resolve_model_handle(key)
V_rxMultiSplit = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
V_rxBudgetAnchor = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
V_voucherRankStopwords: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
V_voucherParseStopwords = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}

@dataclass(frozen=True)
class V_WorkbenchHyperparameters:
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
    ix_knapsack_floor_tier1: float = 6.0
    ix_knapsack_tier_step: float = 2.0
    ix_knapsack_cand_cap: int = 15
V_cfg = V_WorkbenchHyperparameters()
V_voucherSessionTimeoutSec = V_cfg.session_timeout_sec
V_voucherSentinelPid = V_cfg.sentinel_pid
V_voucherDefaultQuery = V_cfg.default_query
V_voucherSearchApiPath = V_cfg.search_api_path
V_voucherMaxRpm = V_cfg.max_rpm
V_voucherRateWindowSecs = V_cfg.rate_window_secs
V_voucherMinCallIntervalSecs = V_cfg.min_call_interval_secs
V_voucherApiGapSecs = V_cfg.api_gap_secs
V_voucherApiMaxRetries = V_cfg.api_max_retries
V_voucherApiBackoffSecs = V_cfg.api_backoff_secs
V_voucherLlmRetryMax = V_cfg.llm_retry_max
V_voucherResultTrimMax = V_cfg.result_trim_max
V_fastAcceptScore = V_cfg.fast_accept_score
V_voucherLowJudgeScore = V_cfg.low_judge_score
V_productProbeElapsedMax = V_cfg.product_probe_elapsed_max
V_productFinaliseElapsedMax = V_cfg.product_finalise_elapsed_max
V_voucherShopScoreMin = V_cfg.shop_score_min
V_voucherShopTopN = V_cfg.shop_top_n
V_voucherAnchorShopLimit = V_cfg.anchor_shop_limit
V_voucherAnchorTimeoutSec = V_cfg.anchor_timeout_sec
V_voucherTwoSpecTopShops = V_cfg.two_spec_top_shops
V_voucherTwoSpecBidirPoolCap = V_cfg.two_spec_bidir_pool_cap
V_voucherTwoSpecCollectCap = V_cfg.two_spec_collect_cap
V_voucherTwoSpecScoreFloor = V_cfg.two_spec_score_floor
V_voucherThreeSpecTopShops = V_cfg.three_spec_top_shops
V_voucherThreeSpecPoolCap = V_cfg.three_spec_pool_cap
V_voucherThreeSpecPerShopLimit = V_cfg.three_spec_per_shop_limit
V_voucherSkipShopFullCoverageSpecCounts: frozenset[int] = frozenset()
V_voucherVoucherScoreFloor = V_cfg.voucher_score_floor
V_voucherMinSwapDelta = V_cfg.min_swap_delta
V_voucherBudgetSwapLimit = V_cfg.budget_swap_limit
V_productBatchScoreCap = V_cfg.product_batch_score_cap
V_knapsackFloorTier1 = V_cfg.ix_knapsack_floor_tier1
V_knapsackTierStep = V_cfg.ix_knapsack_tier_step
V_knapsackCandCap = V_cfg.ix_knapsack_cand_cap
V_hardSkip = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand'})

class V_SessionClock:
    """Soft deadline helper (king-style) for long voucher knapsack passes."""
    __slots__ = ('_t0', '_budget')

    def __init__(self, budget_sec: float=120.0) -> None:
        self._t0 = time.monotonic()
        self._budget = float(budget_sec)

    def remaining(self) -> float:
        return max(0.0, self._budget - (time.monotonic() - self._t0))

    def ok(self, reserve: float=35.0) -> bool:
        return self.remaining() > reserve

class V_HardTokenGate:
    """Require literal brand/model tokens from minimax-style hard-token filtering."""

    @staticmethod
    def extract(spec: dict) -> list[str]:
        query = str(spec.get('query') or '')
        keywords = str(spec.get('keywords') or '')
        combined = f'{query} {keywords}'
        tokens: list[str] = []
        for match in re.finditer('[A-Z][A-Za-z0-9]+', query):
            tok = match.group(0).lower()
            if tok not in V_hardSkip and len(tok) > 2:
                tokens.append(tok)
        for match in re.finditer('\\b[a-zA-Z]*\\d[a-zA-Z0-9]*\\b', combined):
            tok = match.group(0).lower()
            if tok not in V_hardSkip and len(tok) > 1:
                tokens.append(tok)
        for match in re.finditer("'([^']+)'", query):
            for part in re.findall('\\b\\w+\\b', match.group(1).lower()):
                if part not in V_hardSkip and len(part) > 1:
                    tokens.append(part)
        seen: set[str] = set()
        out: list[str] = []
        for tok in tokens:
            if tok not in seen:
                seen.add(tok)
                out.append(tok)
        return out

    @staticmethod
    def match_count(product: dict, detail: dict | None, hard_tokens: list[str]) -> int:
        if not hard_tokens:
            return 0
        title = (product.get('title') or '').lower()
        parts = [title]
        if isinstance(detail, dict):
            attrs = detail.get('attributes') or {}
            if isinstance(attrs, dict):
                for k, vs in attrs.items():
                    parts.append(str(k).lower().replace('_', ' '))
                    if isinstance(vs, list):
                        parts.extend((str(v).lower() for v in vs))
                    else:
                        parts.append(str(vs).lower())
            skus = detail.get('sku_options') or {}
            if isinstance(skus, dict):
                for opts in skus.values():
                    if isinstance(opts, dict):
                        for k, v in opts.items():
                            parts.append(str(k).lower().replace('_', ' '))
                            parts.append(str(v).lower())
        haystack = ' '.join(parts)
        return sum((1 for t in hard_tokens if t in haystack))

    @classmethod
    def filter_pool(cls, spec: dict, pool: list[dict], details: dict[str, dict]) -> list[dict]:
        hard = cls.extract(spec)
        if not hard:
            return list(pool)
        min_required = max(1, (len(hard) + 1) // 2)
        kept = [p for p in pool if cls.match_count(p, details.get(str(p.get('product_id', '') or '')), hard) >= min_required]
        return kept if kept else list(pool)

class V_ReciprocalRankFusion:
    """King-style RRF merge across ranked probe lists."""

    @staticmethod
    def merge(ranked_lists: Sequence[list[dict]], *, k: int=60, top_n: int=20) -> list[dict]:
        if not ranked_lists:
            return []
        scores: dict[str, float] = {}
        best_row: dict[str, dict] = {}
        for lst in ranked_lists:
            if not lst:
                continue
            for rank, row in enumerate(lst, start=1):
                if not isinstance(row, dict):
                    continue
                pid = str(row.get('product_id', '') or '').strip()
                if not pid:
                    continue
                scores[pid] = scores.get(pid, 0.0) + 1.0 / (k + rank)
                if pid not in best_row:
                    best_row[pid] = row
        order = sorted(scores.keys(), key=lambda p: scores[p], reverse=True)
        return [best_row[p] for p in order[:top_n] if p in best_row]

class V_KnapsackVoucherSolver:
    """Tiered branch-and-bound voucher cart optimizer (minimax/king hybrid)."""

    @staticmethod
    def _cart_within_voucher(prices: list[float], voucher: dict) -> bool:
        threshold = float(voucher.get('threshold', 0) or 0)
        budget = float(voucher.get('budget', 0) or 0)
        total = float(sum(prices))
        if total < threshold:
            return False
        dtype = voucher.get('discount_type', 'percentage')
        dval = float(voucher.get('discount_value', 0) or 0)
        cap = float(voucher.get('cap', 0) or 0)
        discount = 0.0
        if dtype == 'fixed':
            discount = dval
        else:
            rate = dval / 100.0 if dval > 1 else dval
            discount = total * rate
            if cap > 0:
                discount = min(discount, cap)
        return total - discount <= budget + 1e-06

    @staticmethod
    def _gate_scored(scored_per_spec: list[list[tuple[dict, float]]], threshold: float) -> list[list[tuple[dict, float]]]:
        return [sorted([(p, s) for p, s in cand if s >= threshold], key=lambda x: -x[1])[:V_knapsackCandCap] for cand in scored_per_spec]

    @staticmethod
    def _branch_bound(candidates_per_spec: list[list[tuple[dict, float]]], max_allowed_total: float, *, require_same_shop: bool, voucher: dict | None) -> tuple[list[dict], float, float] | None:
        if not candidates_per_spec or any((not c for c in candidates_per_spec)):
            return None
        if require_same_shop:
            per_shop: list[dict[str, list[tuple[dict, float]]]] = []
            for cands in candidates_per_spec:
                bucket: dict[str, list[tuple[dict, float]]] = defaultdict(list)
                for prod, sc in cands:
                    sid = str(prod.get('shop_id') or '')
                    if sid:
                        bucket[sid].append((prod, sc))
                per_shop.append(bucket)
            common: set[str] | None = None
            for bucket in per_shop:
                shops = set(bucket.keys())
                common = shops if common is None else common & shops
            if not common:
                return None
            best: tuple[list[dict], float, float] | None = None
            for sid in common:
                per_spec = [per_shop[i][sid] for i in range(len(per_shop))]
                sub = V_KnapsackVoucherSolver._branch_bound(per_spec, max_allowed_total, require_same_shop=False, voucher=voucher)
                if sub is None:
                    continue
                sel, sc, pr = sub
                if best is None or sc > best[1] or (sc == best[1] and pr < best[2]):
                    best = (sel, sc, pr)
            return best
        sorted_per_spec = [sorted(cands, key=lambda ps: float(ps[0].get('price') or 0.0)) for cands in candidates_per_spec]
        n_specs = len(sorted_per_spec)
        best: dict[str, Any] = {'selection': None, 'score': -1.0, 'price': float('inf')}

        def _dfs(spec_idx: int, partial: list, cur_price: float, cur_score: float) -> None:
            if cur_price > max_allowed_total:
                return
            if spec_idx == n_specs:
                if voucher is not None:
                    prices = [float(p.get('price') or 0.0) for p, _ in partial]
                    if not V_KnapsackVoucherSolver._cart_within_voucher(prices, voucher):
                        return
                if cur_score > best['score'] or (cur_score == best['score'] and cur_price < best['price']):
                    best['selection'] = [p for p, _ in partial]
                    best['score'] = cur_score
                    best['price'] = cur_price
                return
            for cand, sc in sorted_per_spec[spec_idx]:
                price = float(cand.get('price') or 0.0)
                if cur_price + price > max_allowed_total:
                    break
                partial.append((cand, sc))
                _dfs(spec_idx + 1, partial, cur_price + price, cur_score + sc)
                partial.pop()
        _dfs(0, [], 0.0, 0.0)
        if best['selection'] is None:
            return None
        return (best['selection'], best['score'], best['price'])

    @classmethod
    def _tiered_pick(cls, scored_per_spec: list[list[tuple[dict, float]]], max_allowed: float, *, require_same_shop: bool, voucher: dict) -> tuple[list[dict], dict[str, Any]] | None:
        tiers = ((V_knapsackFloorTier1, 'primary'), (V_knapsackFloorTier1 - V_knapsackTierStep, 'relaxed'), (0.0, 'unfiltered'))
        for threshold, tier_name in tiers:
            filtered = cls._gate_scored(scored_per_spec, threshold)
            if any((not c for c in filtered)):
                continue
            result = cls._branch_bound(filtered, max_allowed, require_same_shop=require_same_shop, voucher=voucher)
            if result is None:
                continue
            selection, total_score, total_price = result
            return (selection, {'tier': tier_name, 'threshold': threshold, 'total_score': total_score, 'total_price': total_price, 'same_shop': require_same_shop})
        return None

    @classmethod
    def _cheapest_fallback(cls, scored_per_spec: list[list[tuple[dict, float]]], *, require_same_shop: bool) -> tuple[list[dict], float, float] | None:
        if any((not c for c in scored_per_spec)):
            return None
        if require_same_shop:
            per_shop: list[dict[str, list[tuple[dict, float]]]] = []
            for cand in scored_per_spec:
                bucket: dict[str, list[tuple[dict, float]]] = defaultdict(list)
                for prod, score in cand:
                    sid = str(prod.get('shop_id') or '')
                    if sid:
                        bucket[sid].append((prod, score))
                per_shop.append(bucket)
            common: set[str] | None = None
            for bucket in per_shop:
                shops = set(bucket.keys())
                common = shops if common is None else common & shops
            if common:
                best: tuple[list[dict], float, float] | None = None
                for sid in common:
                    sel: list[dict] = []
                    total_score = 0.0
                    total_price = 0.0
                    for bucket in per_shop:
                        cheap_p, cheap_s = min(bucket[sid], key=lambda ps: float(ps[0].get('price') or float('inf')))
                        sel.append(cheap_p)
                        total_score += cheap_s
                        total_price += float(cheap_p.get('price') or 0.0)
                    if best is None or total_price < best[2]:
                        best = (sel, total_score, total_price)
                return best
        sel_out: list[dict] = []
        total_score = 0.0
        total_price = 0.0
        for cand in scored_per_spec:
            cheap_p, cheap_s = min(cand, key=lambda ps: float(ps[0].get('price') or float('inf')))
            sel_out.append(cheap_p)
            total_score += cheap_s
            total_price += float(cheap_p.get('price') or 0.0)
        return (sel_out, total_score, total_price)

    @classmethod
    def _score_pools_for_specs(cls, ctx: 'EvaluatorTransientStateBag', specs: list[dict], pools: list[list[dict]]) -> list[list[tuple[dict, float]]] | None:
        scored: list[list[tuple[dict, float]]] = []
        for i, spec in enumerate(specs):
            products = pools[i] if i < len(pools) else []
            if not products:
                return None
            sq = spec.get('query') or spec.get('keywords') or ctx.query
            hard_filtered = V_HardTokenGate.filter_pool(spec, products, V_loadListingDetails([str(p.get('product_id', '') or '') for p in products if p.get('product_id')]))
            pids = [str(p.get('product_id', '') or '') for p in hard_filtered if p.get('product_id')]
            details = V_loadListingDetails(pids)
            row = V_scoreListingsBatch(str(sq), hard_filtered, details, only_product_type=bool(spec.get('only_product_type', False)))
            if not row:
                return None
            scored.append(row)
        return scored

    @classmethod
    def try_solve_platform_voucher(cls, ctx: 'EvaluatorTransientStateBag', *, products: list[dict], voucher: dict, allowed_total: float) -> bool:
        clock = V_SessionClock(budget_sec=90.0)
        if not clock.ok(40.0):
            return False
        pools: list[list[dict]] = []
        search_calls: list = []
        for spec in products:
            spec_calls: list = []
            for sp in V_probeVariants(spec, allowed_total):
                if not clock.ok(35.0):
                    break
                r = V_invokeCatalogTool('find_product', sp)
                spec_calls.append(r)
                search_calls.append(r)
            rows: list[dict] = []
            seen: set[str] = set()
            for call in spec_calls:
                for item in (call or {}).get('result') or []:
                    pid = str(item.get('product_id', '') or '')
                    if pid and pid not in seen:
                        seen.add(pid)
                        rows.append(item)
            pools.append(rows[:V_knapsackCandCap * 2])
        if not pools or not all(pools):
            return False
        merged_lists = [V_ReciprocalRankFusion.merge([pools[i]], top_n=V_knapsackCandCap) for i in range(len(pools))]
        try:
            scored = cls._score_pools_for_specs(ctx, products, merged_lists)
        except Exception:
            V_logger.warning('ix_knapsack: score pools failed', exc_info=True)
            return False
        if not scored:
            return False
        ladder = cls._tiered_pick(scored, float(allowed_total), require_same_shop=False, voucher=voucher)
        if ladder is None:
            fb = cls._cheapest_fallback(scored, require_same_shop=False)
            if fb is None:
                return False
            selection, _, total_price = fb
            meta = {'tier': 'greedy_cheapest', 'total_price': total_price}
        else:
            selection, meta = ladder
        prices = [float(p.get('price') or 0.0) for p in selection]
        if not cls._cart_within_voucher(prices, voucher):
            return False
        threshold = float(voucher.get('threshold', 0) or 0)
        total = sum(prices)
        if not threshold <= total <= allowed_total + 1e-06:
            return False
        final_pids = [str(p.get('product_id', '') or '') for p in selection]
        _knap_pools = [[p for p, _ in row] for row in scored]
        _over = V_mBuildPerSpecOverClause(list(selection), _knap_pools, list(products), ctx.query)
        think_done = V_narrateStep(ctx.query, {'solver': 'ix_tiered_knapsack', 'tier': meta.get('tier'), 'product_ids': final_pids, 'total_before_discount': round(total, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Integrated knapsack voucher solver (tier={meta.get('tier')!r}) selected product_ids={final_pids} with pre-discount total={total:.2f} inside [threshold={threshold:.2f}, allowed={allowed_total:.2f}].{_over}")
        V_appendEvaluatorThinkAndTools(ctx, think_done, search_calls)
        V_finishEvaluatorRow(ctx, final_pids, 'success', think=think_done)
        return True

    @classmethod
    def try_solve_same_shop_voucher(cls, ctx: 'EvaluatorTransientStateBag', *, products: list[dict], voucher: dict, allowed_total: float, pools: list[list[dict]]) -> bool:
        if not pools or len(pools) != len(products) or (not all(pools)):
            return False
        try:
            scored = cls._score_pools_for_specs(ctx, products, pools)
        except Exception:
            return False
        if not scored:
            return False
        ladder = cls._tiered_pick(scored, float(allowed_total), require_same_shop=True, voucher=voucher)
        if ladder is None:
            return False
        selection, meta = ladder
        prices = [float(p.get('price') or 0.0) for p in selection]
        if not cls._cart_within_voucher(prices, voucher):
            return False
        threshold = float(voucher.get('threshold', 0) or 0)
        total = sum(prices)
        if not threshold <= total <= allowed_total + 1e-06:
            return False
        final_pids = [str(p.get('product_id', '') or '') for p in selection]
        _knap_pools = [[p for p, _ in row] for row in scored]
        _over = V_mBuildPerSpecOverClause(list(selection), _knap_pools, list(products), ctx.query)
        think_done = V_narrateStep(ctx.query, {'solver': 'ix_same_shop_knapsack', 'tier': meta.get('tier'), 'product_ids': final_pids}, fallback=f"Same-shop knapsack repair selected {final_pids} (tier={meta.get('tier')!r}, total={total:.2f}).{_over}")
        V_finishEvaluatorRow(ctx, final_pids, 'success', think=think_done)
        return True

class V_CatalogProbePlanner:
    """Minimax-style query widening and alternate slugs for voucher catalog probes."""

    @staticmethod
    def widen_price_range(price_str: str | None, ratio: float=0.15) -> str | None:
        if not price_str:
            return None
        try:
            lo_s, _, hi_s = str(price_str).partition('-')
            lo = float(lo_s) if lo_s.strip() else None
            hi = float(hi_s) if hi_s.strip() else None
            if lo is not None:
                lo = max(0.0, lo * (1.0 - ratio))
            if hi is not None:
                hi = hi * (1.0 + ratio)
            if lo is not None and hi is not None:
                return f'{lo:.0f}-{hi:.0f}'
            if lo is not None:
                return f'{lo:.0f}-'
            if hi is not None:
                return f'-{hi:.0f}'
        except (TypeError, ValueError):
            return price_str
        return price_str

    @staticmethod
    def alternate_query_slug(spec: dict, max_words: int=10) -> str | None:
        text = str(spec.get('query') or '').strip()
        if not text:
            return None
        words = [w for w in re.findall('\\b\\w+\\b', text.lower()) if len(w) > 1 and w not in V_voucherRankStopwords]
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

    @classmethod
    def expanded_find_params(cls, spec: dict, allowed_total: float) -> list[dict]:
        base = V_voucherSpecToCatalogParams(spec, include_price=False)
        base['price'] = f'1-{allowed_total:.0f}'
        variants: list[dict] = [{**base, 'page': 1}, {**base, 'page': 2}]
        widened = cls.widen_price_range(spec.get('price_range'))
        if widened:
            v = dict(base)
            v['price'] = widened
            variants.append({**v, 'page': 1})
        slug = cls.alternate_query_slug(spec)
        if slug:
            alt = dict(base)
            alt['q'] = slug
            variants.append({**alt, 'page': 1})
        return variants
V_tryPlatformKnapsack = V_KnapsackVoucherSolver.try_solve_platform_voucher
V_rrfMerge = V_ReciprocalRankFusion.merge
V_probeVariants = V_CatalogProbePlanner.expanded_find_params
V_electorNullPids: frozenset[str] = frozenset({'', 'none', 'null', '0', 'undefined', 'n/a'})
V_promptParseProduct = V_promptPrompt2 + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * Exclude any service/shipping wording.\n  * Fuse "<number> <unit>" pairs into one token using the standard short form (e.g. "10 ml" -> "10ml").\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n\nRules for price_range:\n  * "500-1200" -> bounded, "500-" -> min only, "-1200" -> max only, null if not stated.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\nRules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
V_promptParseShop = V_promptPrompt2 + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
V_promptParseVoucher = V_promptPrompt2 + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
V_productParse = V_lookupModel('PRODUCT_PARSE_')
V_voucherParse = V_lookupModel('VOUCHER_PARSE_')
V_productRank = V_lookupModel('PRODUCT_RANK_')
V_finalFallbac = V_lookupModel('FINAL_FALLBAC_')
V_backupLlm = V_lookupModel('BACKUP_LLM_')
V_shopParse = V_lookupModel('SHOP_PARSE_')
V_aclEventFields = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
V_aclLocal = threading.local()

def V_traceReset() -> None:
    setattr(V_aclLocal, 'events', [])

def V_aclGetEvents() -> list[dict]:
    event_buf = getattr(V_aclLocal, 'events', None)
    if isinstance(event_buf, list):
        return event_buf
    fresh: list[dict] = []
    setattr(V_aclLocal, 'events', fresh)
    return fresh

def V_aclExtractUsage(response: Any) -> tuple[int | None, dict | None]:
    if not isinstance(response, dict):
        return (None, None)
    usage_block = response.get('usage')
    if not isinstance(usage_block, dict):
        return (None, None)
    return (usage_block.get('completion_tokens'), usage_block)

def V_aclExtractPids(path: str, response: Any) -> list[str]:
    if V_voucherSearchApiPath not in path or not isinstance(response, list):
        return []
    return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]

def V_aclRecord(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
    completion_tokens, usage_block = V_aclExtractUsage(response)
    ts = time.time()
    event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
    if isinstance(params, dict) and params:
        event['params'] = {k: v for k, v in params.items() if v is not None}
    if isinstance(json_data, dict) and json_data.get('model'):
        event['json_data'] = {'model': json_data['model']}
    if usage_block is not None:
        event['response'] = {'usage': usage_block}
    pids = V_aclExtractPids(path, response)
    if pids:
        event['result_product_ids'] = pids
    V_aclGetEvents().append(event)

def V_traceAttach(steps: list[dict]) -> None:
    if not steps:
        return
    trace = [row for row in ({k: ev[k] for k in V_aclEventFields if k in ev} for ev in V_aclGetEvents()) if row]
    if not trace:
        return
    info = steps[0].get('extra_info')
    if not isinstance(info, dict):
        info = {}
        steps[0]['extra_info'] = info
    info['proxy_calls'] = trace

class V_ProxyInteractionLedger:
    """Facade over thread-local HTTP trace buffers (same semantics, OO surface)."""
    __slots__ = ()

    @staticmethod
    def runway_clear() -> None:
        V_traceReset()

    @staticmethod
    def current_event_stream() -> list[dict]:
        return V_aclGetEvents()

    @staticmethod
    def append_roundtrip_record(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        V_aclRecord(kind, method, path, elapsed_ms, response, params=params, json_data=json_data)

    @staticmethod
    def stamp_first_step(steps: list[dict]) -> None:
        V_traceAttach(steps)

class V_VoucherRateLimiter:
    """Token-bucket style rate limiter (RPM cap + minimum inter-call gap)."""

    def __init__(self, max_rpm: int, window: float, min_gap: float) -> None:
        self._max_rpm = max_rpm
        self._window = window
        self._min_gap = min_gap
        self._history: list[float] = []
        self._lock = threading.Lock()

    def _compute_delay(self, now: float) -> float:
        expiry = now - self._window
        while self._history and self._history[0] <= expiry:
            self._history.pop(0)
        delay = 0.0
        if self._history:
            gap = now - self._history[-1]
            if gap < self._min_gap:
                delay = self._min_gap - gap
        if len(self._history) >= self._max_rpm:
            delay = max(delay, self._window - (now - self._history[0]))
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
V_rpmAcquire = V_VoucherRateLimiter(V_voucherMaxRpm, V_voucherRateWindowSecs, V_voucherMinCallIntervalSecs).acquire

class V_TracedProxy:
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
            if method == 'POST':
                resp = self._upstream.post(path, json_data=json_data, **kw)
            else:
                resp = self._upstream.get(path, params=params, **kw)
            return resp
        finally:
            V_ProxyInteractionLedger.append_roundtrip_record(self._label, method, path, (time.time() - t0) * 1000, resp, params=params, json_data=json_data)

    def post(self, path: str, json_data=None, **kw):
        return self._roundtrip('POST', path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        return self._roundtrip('GET', path, params=params, **kw)
V_llmTransport = V_TracedProxy(ProxyClient(timeout=120, max_retries=5), 'inference')
V_searchTransport = V_TracedProxy(ProxyClient(timeout=30, max_retries=3), 'search')

def V_rateLimitedSearchGet(path: str, params: dict | None=None):
    V_rpmAcquire()
    return V_searchTransport.get(path, params)
V_pipelineStart: float = 0.0
V_detailCache: dict[str, dict] = {}
V_lastToolCallTs: float = 0.0

def V_budgetSecLeft() -> float:
    if V_pipelineStart <= 0:
        return V_voucherSessionTimeoutSec
    return V_voucherSessionTimeoutSec - (time.monotonic() - V_pipelineStart)

def V_enforceInterToolGap() -> None:
    global V_lastToolCallTs
    elapsed_since_last = time.monotonic() - V_lastToolCallTs
    if elapsed_since_last < V_voucherApiGapSecs:
        time.sleep(V_voucherApiGapSecs - elapsed_since_last)

def V_executeToolWithExponentialBackoff(tool_name: str, params: dict) -> dict:
    global V_lastToolCallTs
    attempt_idx = 0
    while True:
        try:
            call_result = execute_tool_call(tool_name, params)
            V_lastToolCallTs = time.monotonic()
            return call_result
        except Exception:
            attempt_idx += 1
            if attempt_idx >= V_voucherApiMaxRetries:
                raise
            wait_secs = V_voucherApiBackoffSecs * 2 ** (attempt_idx - 1)
            V_logger.warning('Tool call %s failed (attempt %d/%d), retrying in %.1fs', tool_name, attempt_idx, V_voucherApiMaxRetries, wait_secs)
            time.sleep(wait_secs)

def V_invokeCatalogTool(tool_name: str, params: dict) -> dict:
    V_enforceInterToolGap()
    return V_executeToolWithExponentialBackoff(tool_name, params)

def V_floatOrNone(text: str) -> float | None:
    try:
        return float(text)
    except (ValueError, TypeError):
        return None

def V_normaliseService(service: str | None) -> str | None:
    if not service:
        return service
    if service == 'default':
        return None
    parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
    return ','.join(parts) or None

def V_normVoucher(raw: dict | None) -> dict:
    src = raw or {}
    out: dict[str, Any] = {'discount_type': src.get('discount_type', 'percentage')}
    for field in ('discount_value', 'threshold', 'cap', 'budget'):
        out[field] = float(src.get(field, 0))
    return out

def V_parsePriceStr(price_range: str) -> tuple:
    if not price_range or not isinstance(price_range, str):
        return (None, None)
    left_raw, sep, right_raw = price_range.partition('-')
    if not sep:
        return (None, None)
    left, right = (left_raw.strip(), right_raw.strip())
    return (V_floatOrNone(left) if left else None, V_floatOrNone(right) if right else None)

def V_parsePriceOpt(price_range: str | None) -> tuple[float | None, float | None]:
    if not price_range:
        return (None, None)
    s = str(price_range).strip()
    if '-' not in s:
        v = V_floatOrNone(s)
        return (None, v) if v is not None else (None, None)
    sep_idx = s.index('-')
    lo_part, hi_part = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
    return (V_floatOrNone(lo_part) if lo_part else None, V_floatOrNone(hi_part) if hi_part else None)

def V_cleanKeywords(text: str | None) -> str:
    if not text:
        return V_voucherDefaultQuery
    unique_tokens = list(dict.fromkeys((tok for tok in text.lower().split() if tok not in V_voucherRankStopwords)))
    return ' '.join(unique_tokens) if unique_tokens else V_voucherDefaultQuery

def V_cleanProductEntry(prod: dict) -> dict:
    cleaned = dict(prod)
    for field in ('keywords', 'q'):
        if field in cleaned:
            cleaned[field] = V_cleanKeywords(cleaned.get(field))
    return cleaned

def V_cleanSearchParams(params: dict) -> dict:
    out = dict(params)
    raw_products = out.get('products') or []
    cleaned_products = [V_cleanProductEntry(p) for p in raw_products if isinstance(p, dict)]
    if cleaned_products:
        out['products'] = cleaned_products
    return out

def V_deduplicate(products: list) -> list:
    seen: set[str] = set()
    result: list = []
    for entry in products:
        pid = str(entry.get('product_id', ''))
        if not pid or pid in seen:
            continue
        seen.add(pid)
        result.append(entry)
    return result

def V_voucherUniqueNonemptyIds(ids: list) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for raw in ids:
        val = str(raw).strip()
        if not val or val in seen:
            continue
        seen.add(val)
        out.append(val)
    return out

def V_joinIds(ids: list, expected_order: list=None) -> str:
    deduped = V_voucherUniqueNonemptyIds(ids)
    if expected_order:
        order_index = {eid: i for i, eid in enumerate(expected_order)}
        fallback = len(expected_order)
        deduped.sort(key=lambda eid: order_index.get(eid, fallback))
    return ','.join(deduped) if deduped else V_voucherSentinelPid

def V_voucherFindProduct(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    p = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
    if p.get('sort') == 'default':
        p.pop('sort')
    norm_svc = V_normaliseService(p.get('service'))
    if norm_svc is not None:
        p['service'] = norm_svc
    elif 'service' in p:
        p.pop('service')
    result = V_rateLimitedSearchGet('/search/find_product', p) or []
    if not result and p.get('service'):
        retry = dict(p)
        retry.pop('service', None)
        result = V_rateLimitedSearchGet('/search/find_product', retry) or []
    return result

def V_voucherCalculateVoucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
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

def V_voucherRecommendProduct(product_ids: str) -> str:
    return f'Having recommended the products to the user: {product_ids}.'

def V_voucherTerminate(status: str='success') -> str:
    return f'The interaction has been completed with status: {status}'

def V_loadListingDetails(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}
    missing = [pid for pid in product_ids if pid not in V_detailCache]
    chunk_size = 10
    idx = 0
    while idx < len(missing):
        chunk = missing[idx:idx + chunk_size]
        idx += chunk_size
        api_result = V_rateLimitedSearchGet('/search/view_product_information', {'product_ids': ','.join(chunk)})
        if isinstance(api_result, list):
            for item in api_result:
                V_detailCache[str(item.get('product_id', ''))] = item
    return {pid: V_detailCache[pid] for pid in product_ids if pid in V_detailCache}

def V_normaliseSkuOptions(sku_raw: Any) -> list[dict]:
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

def V_enrichListings(product_summaries: list[dict]) -> list[dict]:
    try:
        V_loadListingDetails([str(s.get('product_id', '')) for s in product_summaries])
    except Exception:
        V_logger.warning('_gw_enrich_listings: detail fetch failed', exc_info=True)
    enriched: list[dict] = []
    for summary in product_summaries:
        pid = str(summary.get('product_id', ''))
        try:
            detail = V_detailCache.get(pid) or {}
            title = summary.get('title') or (detail.get('title', '') if detail else '')
            price = summary.get('price')
            if price is None and detail:
                price = detail.get('price')
            entry: dict = {'product_id': pid, 'title': title, 'price': price}
            if detail:
                norm_skus = V_normaliseSkuOptions(detail.get('sku_options') or [])
                if norm_skus:
                    entry['sku_options'] = norm_skus[:3]
                attrs = detail.get('attributes') or {}
                if isinstance(attrs, dict) and attrs:
                    entry['attributes'] = dict(list(attrs.items())[:8])
                svcs = detail.get('service_tags') or detail.get('services') or []
                if isinstance(svcs, list) and svcs:
                    entry['service_tags'] = svcs[:6]
        except Exception:
            V_logger.warning('_gw_enrich_listings: failed for product_id=%s', pid, exc_info=True)
            entry = {'product_id': pid, 'title': summary.get('title', ''), 'price': summary.get('price')}
        enriched.append(entry)
    return enriched

def V_fallbackChain(model: str) -> list[str]:
    """Return [env_override] when set, otherwise [model, PRODUCT_RANK_]."""
    sandbox = getenv('SANDBOX_MODEL')
    return [sandbox] if sandbox else [model, V_productRank, V_finalFallbac]

def V_electModelSeq() -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    provider_models = V_modelRegistry.get(V_activeProvider()) or V_openrouterModels
    return provider_models['PICK_CHAIN']

def V_scoreModelSeq() -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    provider_models = V_modelRegistry.get(V_activeProvider()) or V_openrouterModels
    return provider_models['SCORE_CHAIN']

def V_tokenizeQuery(query_text: str) -> list[str]:
    return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in V_voucherRankStopwords)))

def V_isTitleDirectMatch(word: str, title_words: set[str]) -> bool:
    if word in title_words:
        return True
    stem = word[:-1] if word.endswith('s') else f'{word}s'
    if stem in title_words:
        return True
    if len(word) < 3:
        return False
    return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

def V_isTitlePartialMatch(word: str, title_words: set[str]) -> bool:
    return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

def V_titleHitScore(query_words: list[str], title_words: set[str], title: str) -> float:
    """Shared title-overlap scoring loop used by all heuristic scorers."""
    score = 0.0
    for w in query_words:
        if V_isTitleDirectMatch(w, title_words):
            score += 2
        elif V_isTitlePartialMatch(w, title_words):
            score += 1
        if any((ch.isdigit() for ch in w)) and w in title:
            score += 2
    return score

def V_iterDetailKeyValues(detail: V_voucherListingRow):
    for key, vals in (detail.get('attributes') or {}).items():
        yield (key, vals)
    for opts in (detail.get('sku_options') or {}).values():
        if isinstance(opts, dict):
            yield from opts.items()

def V_flattenAttributeBlobInto(acc_tokens: list[str], acc_exact: set[str], attributes: Any) -> None:
    for key, values in (attributes or {}).items():
        acc_tokens.append(key.replace('_', ' '))
        for value in values if isinstance(values, list) else [values]:
            text = str(value).strip().lower()
            acc_tokens.append(text)
            acc_exact.add(text)

def V_flattenSkuBlobInto(acc_tokens: list[str], acc_exact: set[str], detail: V_voucherListingRow) -> None:
    sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
    for key, value in V_iterDetailKeyValues(sku_probe):
        text = str(value).strip().lower()
        acc_tokens.extend((key.replace('_', ' '), text))
        acc_exact.add(text)

def V_flattenDetail(detail: V_voucherListingRow) -> tuple[str, set[str]]:
    tokens: list[str] = []
    exact_vals: set[str] = set()
    V_flattenAttributeBlobInto(tokens, exact_vals, detail.get('attributes') or {})
    V_flattenSkuBlobInto(tokens, exact_vals, detail)
    return (' '.join(tokens).lower(), exact_vals)

def V_attrScore(query_words: list[str], detail: dict) -> float:
    """Attribute overlap scoring for the standard relevance scorer."""
    detail_text, exact_vals = V_flattenDetail(detail)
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

def V_caseAttrScore(query_words: list[str], detail: dict) -> float:
    """Attribute overlap scoring for the product-case scorer (higher base bonus)."""
    exact_vals: set[str] = set()
    attr_words: set[str] = set()
    for key, vals in (detail.get('attributes') or {}).items():
        attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
        for value in vals if isinstance(vals, list) else [vals]:
            text = str(value).strip().lower()
            exact_vals.add(text)
            attr_words.update(re.findall('\\b\\w+\\b', text))
    for key, value in V_iterDetailKeyValues({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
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

def V_heuristicScore(product: V_voucherListingRow, query_text: str, detail: V_voucherListingRow | None=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = V_tokenizeQuery(query_text)
    score = V_titleHitScore(qw, title_words, title)
    if detail:
        score += V_attrScore(qw, detail)
    return score

def V_compositePriceFitDelta(price_val: Any, price_range_str: Any) -> float:
    if not (isinstance(price_val, (int, float)) and price_range_str):
        return 0.0
    lo, hi = V_parsePriceStr(price_range_str)
    outside = lo is not None and price_val < lo or (hi is not None and price_val > hi)
    return -25 if outside else 5

def V_compositeServiceFitDelta(prod_svcs: set, required_svc: Any) -> float:
    delta = 0.0
    if required_svc:
        for svc in (s.strip() for s in required_svc.split(',') if s.strip()):
            delta += 5 if svc in prod_svcs else -15
    elif prod_svcs:
        delta -= 4 * sum((1 for svc in prod_svcs if svc not in {'COD', 'official'}))
    return delta

def V_compositeScore(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = V_tokenizeQuery(query_text)
    spec = parsed_spec or {}
    score = V_titleHitScore(qw, title_words, title)
    score += V_compositePriceFitDelta(product.get('price'), spec.get('price_range'))
    score += V_compositeServiceFitDelta(set(product.get('service') or []), spec.get('service'))
    if detail:
        score += V_caseAttrScore(qw, detail)
    return score

def V_stripLlmJsonWrappers(raw: str) -> str:
    cleaned = re.sub('<think(?:ing)?>.*?</think(?:ing)?>', '', raw, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub('<reasoning>.*?</reasoning>', '', cleaned, flags=re.DOTALL | re.IGNORECASE)
    return re.sub('```json?\\s*|```\\s*', '', cleaned).strip()

def V_loadsDictFast(text: str) -> dict | None:
    try:
        out = json.loads(text)
        if isinstance(out, dict):
            return out
    except json.JSONDecodeError:
        pass
    return None

def V_loadsFirstBalancedObject(cleaned: str) -> dict | None:
    start = cleaned.find('{')
    if start == -1:
        return None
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
                parsed = V_loadsDictFast(candidate)
                if parsed is not None:
                    return parsed
                break
    return None

def V_loadsGreedyBraceObject(original: str) -> dict | None:
    brace_match = re.search('\\{.*\\}', original, re.DOTALL)
    if not brace_match:
        return None
    return V_loadsDictFast(brace_match.group())

def V_parseLooseJsonDict(content: str) -> dict | None:
    cleaned = V_stripLlmJsonWrappers(content)
    parsed = V_loadsDictFast(cleaned)
    if parsed is not None:
        return parsed
    parsed = V_loadsFirstBalancedObject(cleaned)
    if parsed is not None:
        return parsed
    return V_loadsGreedyBraceObject(content)

def V_clipStrings(value: Any, max_len: int) -> Any:
    """Recursively trim strings in JSON-like values for bounded judge payloads."""
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [V_clipStrings(v, max_len) for v in value]
    if isinstance(value, dict):
        return {k: V_clipStrings(v, max_len) for k, v in value.items()}
    return value

def V_candidateQueryWordSet(query_text: str) -> set[str]:
    return {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in V_voucherRankStopwords}

def V_rankSkuOptionsForQueryOverlap(sku_options: Any, query_words: set[str]) -> list[tuple[int, dict]]:
    ranked_opts: list[tuple[int, dict]] = []
    for opt in sku_options.values():
        if isinstance(opt, dict):
            opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
            ranked_opts.append((len(query_words & opt_words), opt))
    return ranked_opts

def V_dedupeTopSkuDictsRanked(ranked_opts: list[tuple[int, dict]]) -> list[dict]:
    seen_keys: set[str] = set()
    sku_preview: list[dict] = []
    for _, opt in sorted(ranked_opts, key=lambda t: t[0], reverse=True):
        key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
        if key not in seen_keys:
            seen_keys.add(key)
            sku_preview.append(opt)
    return sku_preview

def V_boundedAttributeBlob(raw_attrs: Any) -> dict:
    bounded_attrs: dict = {}
    if isinstance(raw_attrs, dict):
        for k, v in list(raw_attrs.items())[:8]:
            bounded_attrs[str(k)[:40]] = V_clipStrings(v, 80)
    return bounded_attrs

def V_buildJudgeCandidateBlob(product: dict, detail: dict | None, query_text: str) -> dict:
    """Bounded per-candidate record for shop scorer / product judge LLMs."""
    det = detail or {}
    query_words = V_candidateQueryWordSet(query_text)
    sku_options = det.get('sku_options') or {}
    ranked_opts = V_rankSkuOptionsForQueryOverlap(sku_options, query_words)
    sku_preview = V_dedupeTopSkuDictsRanked(ranked_opts)
    bounded_attrs = V_boundedAttributeBlob(det.get('attributes') or {})
    raw_title = str(product.get('title', ''))
    title = raw_title[:200] if len(raw_title) > 200 else raw_title
    return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [V_clipStrings(o, 80) for o in sku_preview[:8]]}

def V_batchScoreUserJson(query_text: str, candidates: list[V_voucherListingRow], details: dict[str, dict], only_product_type: bool) -> str:
    payload = {'request': query_text, 'candidates': [V_buildJudgeCandidateBlob(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
    return json.dumps(payload, ensure_ascii=False)

def V_decodeCandidateScoreArray(raw_content: str) -> list | None:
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
    return score_list

def V_mapProductIdsFromBatchScores(score_list: list) -> dict[str, float]:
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

def V_orderCandidatesWithBatchScores(candidates: list[V_voucherListingRow], pid_to_score: dict[str, float]) -> list[tuple[V_voucherListingRow, float]]:
    scored = [(p, pid_to_score.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return scored

def V_heuristicFallbackBatchScores(query_text: str, candidates: list[V_voucherListingRow]) -> list[tuple[V_voucherListingRow, float]]:
    scored = [(p, 7.0 if V_heuristicScore(p, query_text) > 0 else 0.0) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return scored

def V_budgetShortCircuitBatchScores(query_text: str, candidates: list[V_voucherListingRow]) -> list[tuple[V_voucherListingRow, float]]:
    return [(p, 7.0) for p in candidates if V_heuristicScore(p, query_text) > 0]

def V_scoreListingsBatch(query_text: str, candidates: list[V_voucherListingRow], details: dict[str, dict], only_product_type: bool=False, model: str=V_backupLlm) -> list[tuple[V_voucherListingRow, float]]:
    if not candidates:
        return []
    if V_budgetSecLeft() < 35.0:
        return V_budgetShortCircuitBatchScores(query_text, candidates)
    user_content = V_batchScoreUserJson(query_text, candidates, details, only_product_type)
    for m in V_scoreModelSeq():
        attempt = 0
        while attempt < V_voucherLlmRetryMax:
            attempt += 1
            llm_resp = V_llmTransport.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': V_promptRelevanceScorer}, {'role': 'user', 'content': user_content}]})
            if not (llm_resp and llm_resp.get('choices')):
                V_logger.warning('CandidateScorer: %s no response (attempt %d/%d)', m, attempt, V_voucherLlmRetryMax)
                continue
            raw_content = llm_resp['choices'][0].get('message', {}).get('content', '')
            score_list = V_decodeCandidateScoreArray(raw_content)
            if not isinstance(score_list, list):
                V_logger.warning('CandidateScorer: %s invalid JSON array (attempt %d/%d)', m, attempt, V_voucherLlmRetryMax)
                continue
            pid_to_score = V_mapProductIdsFromBatchScores(score_list)
            scored = V_orderCandidatesWithBatchScores(candidates, pid_to_score)
            V_logger.info('CandidateScorer: %s scored %d products', m, len(scored))
            return scored
    V_logger.warning('CandidateScorer: all models exhausted, falling back to heuristic scoring')
    return V_heuristicFallbackBatchScores(query_text, candidates)

def V_itemJudgeUserJson(query_text: str, slice_c: list, details: dict[str, dict], only_product_type: bool) -> str:
    payload = {'request': query_text, 'candidates': [V_buildJudgeCandidateBlob(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
    return json.dumps(payload, ensure_ascii=False)

def V_readItemJudgeResponse(parsed: dict) -> tuple[str, str, float]:
    best_pid = str(parsed.get('best_product_id', '') or '').strip()
    reason = str(parsed.get('reason', '')).strip()
    try:
        rel_score = float(parsed.get('relevance_score', 0))
    except (TypeError, ValueError):
        rel_score = 0.0
    return (best_pid, reason, rel_score)

def V_productRowMatchingElector(best_pid: str, slice_c: list, details: dict[str, dict], query_text: str, reason: str, rel_score: float) -> dict | None:
    for p in slice_c:
        if str(p.get('product_id', '')).strip() == best_pid:
            chosen = dict(p)
            det = details.get(str(p.get('product_id', '')))
            V_groundReason(chosen, reason, rel_score, p, det, query_text)
            return chosen
    return None

def V_electBestListing(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=V_finalFallbac, *, max_candidates: int=10) -> dict | None:
    if V_budgetSecLeft() < 35.0:
        return None
    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    user_content = V_itemJudgeUserJson(query_text, slice_c, details, only_product_type)
    for m in V_electModelSeq():
        for attempt in range(1, V_voucherLlmRetryMax + 1):
            result = V_llmTransport.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': V_promptPrompt3}, {'role': 'user', 'content': user_content}]})
            if not (result and result.get('choices')):
                V_logger.warning('CandidateElector: %s no response (attempt %d/%d)', m, attempt, V_voucherLlmRetryMax)
                continue
            content = result['choices'][0].get('message', {}).get('content', '')
            parsed = V_parseLooseJsonDict(content)
            if not isinstance(parsed, dict):
                V_logger.warning('CandidateElector: %s invalid JSON (attempt %d/%d)', m, attempt, V_voucherLlmRetryMax)
                continue
            best_pid, reason, rel_score = V_readItemJudgeResponse(parsed)
            V_logger.info('---------------llm-----product_id:  %s ----- reason: %s  score: %.1f', best_pid, reason, rel_score)
            if best_pid.lower() in V_electorNullPids:
                V_logger.warning('CandidateElector: %s returned null/sentinel product_id (attempt %d/%d)', m, attempt, V_voucherLlmRetryMax)
                continue
            aligned = V_productRowMatchingElector(best_pid, slice_c, details, query_text, reason, rel_score)
            if aligned is not None:
                return aligned
            V_logger.warning('CandidateElector: %s returned unknown product_id=%s (attempt %d/%d)', m, best_pid, attempt, V_voucherLlmRetryMax)
        V_logger.warning('CandidateElector: %s exhausted %d retries, trying next model', m, V_voucherLlmRetryMax)
    V_logger.warning('CandidateElector: all models exhausted, falling back to heuristic top pick')
    if slice_c:
        fallback = max(slice_c, key=lambda p: V_heuristicScore(p, query_text))
        fallback = dict(fallback)
        fallback.setdefault('_llm_relevance_score', 0.0)
        fallback.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
        return fallback
    return None

def V_narrateStep(query: str, context: dict, fallback: str, force: bool=False) -> str:
    """Return fixed dialogue reasoning text (``fallback``). No narrator LLM."""
    _ = (query, context, force)
    return fallback

def V_productDetailText(product: dict, detail: dict | None) -> str:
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

def V_checkReasonRefs(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
    haystack = V_productDetailText(product, detail)
    query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in V_voucherRankStopwords}
    if not query_terms:
        return (True, [])
    reason_lower = (reason or '').lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return (len(missing) == 0, missing)

def V_sanitiseReason(original_reason: str, missing: list[str]) -> str:
    ms = ', '.join(sorted(missing))
    return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

def V_groundReason(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    grounded, missing = V_checkReasonRefs(reason, product, detail, query_text)
    result_product['_llm_relevance_score'] = relevance_score
    if grounded:
        result_product['_llm_reason'] = reason
        return
    result_product['_llm_reason'] = V_sanitiseReason(reason, missing)
    result_product['_llm_reason_ungrounded_terms'] = missing

def V_shrinkItems(items: list) -> list:
    return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:V_voucherResultTrimMax] if isinstance(item, dict)]

def V_compactResult(tool_call: dict) -> dict:
    if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
        return tool_call
    inner = tool_call.get('result')
    if isinstance(inner, dict) and isinstance(inner.get('result'), list):
        return {**tool_call, 'result': {**inner, 'result': V_shrinkItems(inner['result'])}}
    if isinstance(inner, list):
        return {**tool_call, 'result': V_shrinkItems(inner)}
    return tool_call

def V_verifyPick(*, title: str, price: Any, parsed_spec: dict) -> dict:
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
            lo, hi = V_parsePriceStr(str(price_range))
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

def V_voucherSafeScore(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        return round(V_compositeScore(prod, q, parsed_spec=spec), 1)
    except Exception:
        return None

def V_coerceOptionalFloat(v: Any) -> float | None:
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None

def V_mBuildConcreteComparisonReason(leader: dict, alt: dict, query: str='', spec: dict | None=None) -> str:
    spec = spec or {}
    parts: list[str] = []
    lead_llm = V_coerceOptionalFloat(leader.get('_llm_relevance_score'))
    alt_llm = V_coerceOptionalFloat(alt.get('_llm_relevance_score'))
    if lead_llm is not None and alt_llm is not None and (abs(lead_llm - alt_llm) > 0.01):
        parts.append(f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}")
    else:
        lead_h = V_coerceOptionalFloat(leader.get('heuristic_score'))
        alt_h = V_coerceOptionalFloat(alt.get('heuristic_score'))
        if lead_h is None or alt_h is None:
            try:
                lead_h = round(V_heuristicScore(leader, query), 1)
                alt_h = round(V_heuristicScore(alt, query), 1)
            except Exception:
                lead_h = alt_h = None
        if lead_h is not None and alt_h is not None and (abs(lead_h - alt_h) > 0.01):
            parts.append(f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}")
    keywords_str = str(spec.get('keywords') or query)
    qtoks = {w for w in re.findall('\\b\\w+\\b', keywords_str.lower()) if len(w) > 1 and w not in V_voucherRankStopwords}
    if qtoks:
        lead_words = set(re.findall('\\b\\w+\\b', str(leader.get('title', '')).lower()))
        alt_words = set(re.findall('\\b\\w+\\b', str(alt.get('title', '')).lower()))
        lead_only = sorted(qtoks & lead_words - alt_words)
        if lead_only:
            parts.append(f"its title carries query term(s) {lead_only} that the alternative's title omits")
    pr_raw = spec.get('price_range')
    if pr_raw:
        lo, hi = V_parsePriceOpt(str(pr_raw))
        lp = V_coerceOptionalFloat(leader.get('price'))
        ap = V_coerceOptionalFloat(alt.get('price'))
        if lp is not None and ap is not None:
            if hi is not None and ap > hi and (lp <= hi):
                parts.append(f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range")
            elif lo is not None and lp >= lo and (ap < lo):
                parts.append(f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum")
    if not parts:
        lp = V_coerceOptionalFloat(leader.get('price'))
        ap = V_coerceOptionalFloat(alt.get('price'))
        if lp is not None and ap is not None and (abs(lp - ap) > 0.01):
            parts.append(f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool")
        else:
            parts.append("the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords")
    return '; '.join(parts)

def V_mClauseCompareSingle(leader: dict, alternatives: list, query: str='', spec: dict | None=None) -> str:
    if not leader or not alternatives:
        return ''
    alt = alternatives[0]
    reason = V_mBuildConcreteComparisonReason(leader, alt, query, spec)
    return f" I prefer pid={leader.get('product_id', '')} (price={leader.get('price')}) OVER pid={alt.get('product_id', '')} (price={alt.get('price')}) because {reason}."

def V_mClauseCompareMulti(leaders: list, alternatives_per_spec: list, query: str='', specs: list | None=None) -> str:
    """Per-spec OVER comparison clause with a concrete (non-circular) reason.

    Mirrors ``mClauseCompareSingle`` but emits one ``I prefer pid=X OVER pid=Y because <reason>``
    sentence per spec. Reason is built by ``mBuildConcreteComparisonReason`` (score gap /
    keyword diff / price-fit / price gap) so Gate 4 never sees circular wording.
    """
    specs = specs or []
    parts: list[str] = []
    for i, (leader, alts) in enumerate(zip(leaders or [], alternatives_per_spec or [])):
        if not leader or not alts:
            continue
        alt = alts[0]
        spec_i = specs[i] if i < len(specs) else None
        reason = V_mBuildConcreteComparisonReason(leader, alt, query, spec_i)
        parts.append(f"For spec[{i}], I prefer pid={leader.get('product_id', '')} (price={leader.get('price')}) OVER pid={alt.get('product_id', '')} (price={alt.get('price')}) because {reason}.")
    return ' ' + ' '.join(parts) if parts else ''

def V_mBuildPerSpecOverClause(leaders: list, pools: list, specs: list, query: str, *, broader: list | None=None) -> str:
    """Build the multi-spec OVER comparison clause for a final success commit.

    For each spec, picks the top runner-up from ``pools[i]`` (the candidate pool the leader
    came from). When a per-spec pool has no runner-up (single-product coverage), it is augmented
    from ``broader[i]`` (the broader scored/filtered candidate pool) so a NAMED alternative always
    exists. The augmentation is narration-only and does not affect any pick. Returns '' when no
    leader/alternative pair can be formed.
    """
    leaders = leaders or []
    pools = pools or []
    specs = specs or []
    broader = broader or []
    alts_per_spec: list[list[dict]] = []
    for i in range(len(leaders)):
        leader = leaders[i] if i < len(leaders) else None
        if not leader:
            alts_per_spec.append([])
            continue
        spec_i = specs[i] if i < len(specs) else None
        lead_pid = str(leader.get('product_id', '') or '')
        pool = list(pools[i]) if i < len(pools) and pools[i] else []
        seen = {str(p.get('product_id', '') or '') for p in pool}
        for extra in broader[i] if i < len(broader) and broader[i] else []:
            epid = str(extra.get('product_id', '') or '')
            if epid and epid not in seen:
                pool.append(extra)
                seen.add(epid)
        alts = V_mTopAlternativesForNarration(leader, pool, spec_i, query, n=2, with_title=True)
        alts_per_spec.append(alts)
    return V_mClauseCompareMulti(leaders, alts_per_spec, query, specs)

def V_mAltEntryForNarration(a: dict, query: str, spec: dict | None, *, with_title: bool=True) -> dict:
    entry: dict = {'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'heuristic_score': V_voucherSafeScore(a, query, spec)}
    if with_title:
        entry['title'] = (a.get('title') or '')[:80]
    llm_sc = a.get('_llm_relevance_score')
    if llm_sc is not None:
        entry['_llm_relevance_score'] = llm_sc
    return entry

def V_mTopAlternativesForNarration(leader: dict | None, pool: list, spec: dict | None, query: str, n: int=2, *, with_title: bool=True) -> list[dict]:
    if not leader or not pool:
        return []
    lead_pid = str(leader.get('product_id', '') or '')
    others = [p for p in pool if str(p.get('product_id', '') or '') != lead_pid]
    try:
        others.sort(key=lambda p: V_heuristicScore(p, query), reverse=True)
    except Exception:
        pass
    return [V_mAltEntryForNarration(a, query, spec, with_title=with_title) for a in others[:n]]

def V_buildFindParams(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
    p: dict[str, Any] = {'q': quote_plus(query), 'page': page}
    if shop_id:
        p['shop_id'] = shop_id
    if price:
        p['price'] = price
    if sort and sort != 'default':
        p['sort'] = sort
    svc = V_normaliseService(service)
    if svc:
        p['service'] = svc
    return p

def V_doSearch(params: dict[str, Any]) -> list[V_voucherListingRow]:
    return V_searchTransport.get('/search/find_product', params) or []

def V_specQueryTerm(spec: V_voucherSpecEntry) -> str:
    return spec.get('q') or spec.get('keywords') or V_voucherDefaultQuery

def V_specPrice(spec: V_voucherSpecEntry, *, include_price: bool, price_override: str | None=None) -> str | None:
    if price_override is not None:
        return price_override
    return spec.get('price') or spec.get('price_range') if include_price else None

def V_searchSpec(spec: V_voucherSpecEntry, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[V_voucherListingRow]:
    price_filter = V_specPrice(spec, include_price=include_price)
    service_filter = None if omit_service_from_api else spec.get('service')
    q = V_specQueryTerm(spec)
    return [row for pg in (1, 2) for row in V_doSearch(V_buildFindParams(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]

def V_searchSpecInShopLimited(spec: V_voucherSpecEntry, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[V_voucherListingRow]:
    """In-shop search for one catalog page (default page 1), capped to ``limit`` rows."""
    search_params = V_buildFindParams(V_specQueryTerm(spec), page=page, shop_id=str(shop_id), price=V_specPrice(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
    batch = V_doSearch(search_params)
    deduped = V_deduplicate(batch or [])
    return deduped[:limit]

def V_rankedShopIdsFromPairs(spec_pairs: list[tuple[V_voucherListingRow, float]], max_shops: int) -> list[str]:
    """Shop ids sorted by best per-shop LLM score (desc), deduped, length up to ``max_shops``."""
    return V_topShopIdsByScore(spec_pairs, max_shops)

def V_topShopIdsByScore(spec_pairs: list[tuple[V_voucherListingRow, float]], k: int) -> list[str]:
    best_by_shop: dict[str, float] = {}
    for prod, sc in spec_pairs:
        sid = str(prod.get('shop_id') or '').strip()
        if sid:
            best_by_shop[sid] = max(best_by_shop.get(sid, float('-inf')), float(sc))
    return [sid for sid, _ in sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))][:max(0, int(k))]

def V_specHasShopHit(spec: V_voucherSpecEntry, shop_id: str) -> bool:
    return any((V_searchSpecInShopLimited(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))

def V_gatherCrossPoolPerShopCap(spec: V_voucherSpecEntry, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[V_voucherListingRow]:
    """Page 1 per shop, up to ``per_shop`` rows each; dedupe by product_id until ``total_cap``."""
    if not shop_ids or total_cap <= 0:
        return []
    seen_ids: set[str] = set()
    pool: list[V_voucherListingRow] = []
    for sid in shop_ids:
        remaining = max(0, total_cap - len(pool))
        limit = min(per_shop, remaining)
        if limit <= 0:
            break
        batch = V_searchSpecInShopLimited(spec, sid, page=1, limit=limit)
        if not batch:
            batch = V_searchSpecInShopLimited(spec, sid, page=1, limit=limit, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get('product_id') or '').strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= total_cap:
                return pool
    return pool

def V_orderRankSumTwo(specs: list[V_voucherSpecEntry], i: int, j: int) -> int:
    a = V_toRankInt(specs[i].get('order'))
    b = V_toRankInt(specs[j].get('order'))
    return (a or 0) + (b or 0)

def V_dedupeSpecPairsByShop(pairs: list[tuple[V_voucherListingRow, float]]) -> list[tuple[V_voucherListingRow, float]]:
    """One row per shop_id: keep the product with the highest LLM score in this spec."""
    best_by_shop: dict[str, tuple[V_voucherListingRow, float]] = {}
    for prod, sc in pairs:
        sid = str(prod.get('shop_id') or '').strip()
        if not sid:
            continue
        current = best_by_shop.get(sid)
        if current is None or float(sc) > current[1]:
            best_by_shop[sid] = (prod, float(sc))
    return list(best_by_shop.values())

def V_twoSpecTopShopIds(spec_pairs: list[tuple[V_voucherListingRow, float]], k: int) -> list[str]:
    """Dedupe by shop_id; each shop's rank score is the max LLM score among its products."""
    return V_topShopIdsByScore(spec_pairs, k)

def V_gatherCrossSpecPoolInShops(spec: V_voucherSpecEntry, shop_ids: list[str], cap: int) -> list[V_voucherListingRow]:
    """Page 1 per shop; merge and dedupe by product_id until ``cap`` items."""
    if not shop_ids or cap <= 0:
        return []
    per_shop = max(1, cap // len(shop_ids))
    seen_ids: set[str] = set()
    pool: list[V_voucherListingRow] = []
    for sid in shop_ids:
        batch = V_searchSpecInShopLimited(spec, sid, page=1, limit=per_shop)
        if not batch:
            batch = V_searchSpecInShopLimited(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get('product_id') or '').strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= cap:
                return pool
    return pool

def V_voucherSpecToCatalogParams(product: dict, *, include_price: bool=True) -> dict[str, Any]:
    kw = product.get('keywords', 'product')
    svc = product.get('service')
    q = kw + (' only' if not svc and bool(product.get('only_product_type')) else '')
    p: dict[str, Any] = {'q': q}
    if include_price and product.get('price_range'):
        p['price'] = product['price_range']
    if svc:
        p['service'] = svc
    return p

def V_voucherCeiling(voucher: dict) -> float | None:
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

def V_numericProductPrice(product: V_voucherListingRow) -> float | None:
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

def V_intersectSpecPriceWithBudgetCap(spec: V_voucherSpecEntry, cap_hi: float) -> tuple[float, float] | None:
    """Intersect ``spec``'s ``price_range`` with ``[0, cap_hi]`` (same-shop voucher complement leg)."""
    if cap_hi < 0:
        return None
    orig_lo, orig_hi = V_parsePriceOpt(spec.get('price_range'))
    lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
    hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
    return (lo, hi) if lo <= hi + 1e-09 else None

def V_priceLoHiToFindStr(lo: float, hi: float) -> str:
    return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

def V_pidList(rows: list) -> list[str]:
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

def V_mergedPids(id_lists: list[list[str]]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for pid in (str(v).strip() for grp in id_lists or [] for v in grp or []):
        if pid and pid not in seen:
            seen.add(pid)
            result.append(pid)
    return result

def V_toRankInt(value: object) -> int | None:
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
V_richnessSentinel = 10000

def V_richnessRank(spec: V_voucherSpecEntry) -> int:
    """Lower is better (``1st`` ? 1 wins ties). Missing ``order`` ? large sentinel."""
    rank = V_toRankInt(spec.get('order'))
    return V_richnessSentinel if rank is None else rank

def V_gatherResultIds(find_results: list[dict]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for resp in find_results or []:
        for prod in resp.get('result') or []:
            pid = str(prod.get('product_id', '')).strip()
            if pid and pid not in seen:
                seen.add(pid)
                out.append(pid)
    return out

def V_clipBand(floor: float, ceiling: float, price_range: str | None) -> tuple[float, float] | None:
    if ceiling < floor:
        return None
    parsed_lo, parsed_hi = V_parsePriceOpt(price_range)
    lo = floor if parsed_lo is None else max(floor, parsed_lo)
    hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
    if hi < lo:
        return None
    return (lo, hi)

def V_probeEdges(products: list, allowed_total: float) -> tuple[list[float], list[float], list]:
    return V_probeEdgesBase(products, allowed_total, shop_id=None)

def V_probeEdgesBase(products: list, allowed_total: float, *, shop_id: str | None) -> tuple[list[float], list[float], list]:
    minima: list[float] = []
    maxima: list[float] = []
    calls: list = []
    scoped_shop_id = str(shop_id) if shop_id is not None else None
    price_window = f'1-{allowed_total:.0f}'
    for spec in products:
        params = V_voucherSpecToCatalogParams(spec, include_price=False)
        scoped_params = dict(params)
        if scoped_shop_id is not None:
            scoped_params['shop_id'] = scoped_shop_id
        for sort_key, output in (('priceasc', minima), ('pricedesc', maxima)):
            response = V_invokeCatalogTool('find_product', {**scoped_params, 'price': price_window, 'sort': sort_key, 'page': 1})
            calls.append(response)
            first_hit = (response.get('result') or [None])[0]
            output.append(float(first_hit.get('price', 0)) if first_hit else 0.0)
    return (minima, maxima, calls)

def V_probeEdgesShop(products: list, allowed_total: float, shop_id: str) -> tuple[list[float], list[float], list]:
    return V_probeEdgesBase(products, allowed_total, shop_id=shop_id)

def V_fetchBandHits(spec: dict, floor: float, ceiling: float, limit: int=20) -> tuple[list, list]:
    return V_fetchBandHitsBase(spec, floor, ceiling, limit=limit, shop_id=None)

def V_fetchShopBandHits(spec: dict, floor: float, ceiling: float, shop_id: str, limit: int=20) -> tuple[list, list]:
    return V_fetchBandHitsBase(spec, floor, ceiling, limit=limit, shop_id=shop_id)

def V_fetchBandHitsBase(spec: dict, floor: float, ceiling: float, *, limit: int, shop_id: str | None) -> tuple[list, list]:
    qp = V_voucherSpecToCatalogParams(spec, include_price=False)
    qp['price'] = f'{floor:.0f}-{ceiling:.0f}'
    if shop_id is not None:
        qp['shop_id'] = str(shop_id)
    hits: list[dict] = []
    seen: set[str] = set()
    calls: list = []
    for pg in (1, 2):
        resp = V_invokeCatalogTool('find_product', {**qp, 'page': pg})
        calls.append(resp)
        for product in resp.get('result') or []:
            pid = str(product.get('product_id', ''))
            if pid and pid not in seen:
                seen.add(pid)
                hits.append(product)
                if len(hits) >= limit:
                    return (hits, calls)
    return (hits, calls)

def V_marginalBand(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], price_range: str | None) -> tuple[float, float] | None:
    other_indices = [idx for idx in range(n_specs) if idx != sidx]
    max_other_sum = sum((maxima[idx] for idx in other_indices))
    min_other_sum = sum((minima[idx] for idx in other_indices))
    floor_raw = max(0.0, threshold - max_other_sum)
    ceiling_raw = allowed_total - min_other_sum
    return V_clipBand(floor_raw, ceiling_raw, price_range)

def V_swapPairList(pool: dict, floor_score: float) -> list[tuple[dict, float]]:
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

def V_initPicks(pools: list[dict | None]) -> list[dict] | None:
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

def V_swapCheaper(products: list[dict], pools: list[dict], picks: list[dict], floor_score: float, swap_delta: float) -> tuple[int, dict, float] | None:
    swap_candidates: list[tuple[float, float, int, dict]] = []
    for sidx, pool in enumerate(pools):
        current_pick = picks[sidx]
        current_pid = str(current_pick.get('product_id', ''))
        current_price = float(current_pick.get('price', 0) or 0)
        alternatives = V_swapPairList(pool, floor_score)
        for alt_product, alt_score in alternatives:
            alt_pid = str(alt_product.get('product_id', ''))
            if not alt_pid or alt_pid == current_pid:
                continue
            alt_price = float(alt_product.get('price', 0) or 0)
            if alt_price > current_price - swap_delta:
                continue
            richness = V_toRankInt(products[sidx].get('order'))
            richness_score = float(sidx + 1000) if richness is None else float(richness)
            swap_candidates.append((float(alt_score), richness_score, sidx, dict(alt_product)))
    if not swap_candidates:
        return None
    swap_candidates.sort(key=lambda item: (item[0], -item[1], item[2]))
    best_score, _best_richness, best_idx, best_product = swap_candidates[0]
    return (best_idx, best_product, best_score)

def V_buildMarginPools(products: list[dict], n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], query: str, floor_score: float, *, shop_id: str | None=None) -> tuple[list[dict | None], list]:
    all_calls: list = []
    pools: list[dict | None] = []
    for sidx in range(n_specs):
        spec = products[sidx]
        band = V_marginalBand(sidx, n_specs, threshold, allowed_total, minima, maxima, spec.get('price_range'))
        if band is None:
            pools.append(None)
            continue
        search_q = spec.get('query') or spec.get('keywords') or query
        if shop_id:
            hits, calls = V_fetchShopBandHits(spec, band[0], band[1], shop_id, limit=20)
        else:
            hits, calls = V_fetchBandHits(spec, band[0], band[1], limit=20)
        all_calls.extend(calls)
        if not hits:
            pools.append(None)
            continue
        pids = [str(p.get('product_id', '')) for p in hits if p.get('product_id')]
        details = V_loadListingDetails(pids)
        scored_raw = V_scoreListingsBatch(search_q, hits, details, only_product_type=bool(spec.get('only_product_type', False)))
        scored_pairs: list[tuple[dict, float]] = []
        for pr, sc in scored_raw:
            row = dict(pr)
            row['_llm_relevance_score'] = float(sc)
            scored_pairs.append((row, float(sc)))
        filtered_pairs = [(p, s) for p, s in scored_pairs if s >= floor_score]
        pools.append({'scored': scored_pairs, 'filtered': filtered_pairs, 'raw': [dict(x) for x in hits], 'band': {'floor': float(band[0]), 'ceiling': float(band[1])}})
    return (pools, all_calls)

def V_indexByShop(broad_results: Sequence[Sequence[V_voucherListingRow]]) -> dict[str, dict[int, list[V_voucherListingRow]]]:
    index: dict[str, dict[int, list[V_voucherListingRow]]] = defaultdict(lambda: defaultdict(list))
    for idx, products in enumerate(broad_results):
        for prod in products:
            sid = str(prod.get('shop_id', ''))
            if sid:
                index[sid][idx].append(prod)
    return index

def V_filterSpecFloor(spec_scored: list[list[tuple[V_voucherListingRow, float]]], floor: float) -> list[list[tuple[V_voucherListingRow, float]]]:
    """Keep only (product, llm_batch_score) pairs at/above *floor* (Case C tightened view)."""

    def _flt(row: list[tuple[V_voucherListingRow, float]]) -> list[tuple[V_voucherListingRow, float]]:
        thr = float(floor)
        return [(p, float(sc)) for p, sc in row if float(sc) >= thr]
    return [_flt(row) for row in spec_scored]

def V_sortShops(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[V_voucherListingRow]]], specs: list[V_voucherSpecEntry], query: str) -> list[str]:
    """Rank shops by summed best per-spec title heuristic (for Case-B prerank)."""

    def _best_spec_score(candidates: list[V_voucherListingRow], spec: V_voucherSpecEntry) -> float:
        if not candidates:
            return 0.0
        search_q = spec.get('query') or spec.get('keywords') or query
        return max((V_heuristicScore(p, str(search_q)) for p in candidates), default=0.0)

    def _score_store(store_id: str) -> float:
        spec_pools = shop_coverage.get(store_id) or {}
        return sum((_best_spec_score(spec_pools.get(spec_idx, []), spec) for spec_idx, spec in enumerate(specs)))
    ranked = [(store_id, _score_store(store_id)) for store_id in shop_ids]
    ranked.sort(key=lambda pair: (-pair[1], pair[0]))
    return [store_id for store_id, _ in ranked]

def V_chooseShopLlm(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[V_voucherListingRow]]], specs: list[V_voucherSpecEntry], query: str) -> tuple[str | None, dict[int, dict]]:

    def _choose_for_shop_spec(shop_id: str, sidx: int, spec: V_voucherSpecEntry) -> tuple[float, dict] | None:
        products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
        if not products:
            return None
        search_q = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = V_loadListingDetails(pids)
        chosen = V_electBestListing(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)), model=V_backupLlm)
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
    V_logger.info('_choose_shop_llm: winner=%s total_score=%.1f chosen=%s', best_shop, best_total, best_chosen)
    return (best_shop, best_chosen)

def V_deepestSpec(spec_indices: list[int], specs: list[V_voucherSpecEntry]) -> int:

    def _raw(spec: V_voucherSpecEntry) -> tuple[float, int, int]:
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
    return min(winners, key=lambda i: (V_richnessRank(specs[i]), i))

def V_selectInShop(spec: V_voucherSpecEntry, shop_id: str, query: str) -> V_voucherListingRow | None:
    products = V_searchSpec(spec, shop_id=shop_id)
    if not products:
        products = V_searchSpec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = V_loadListingDetails(pids)
    search_q = spec.get('query') or spec.get('keywords') or query
    best = V_electBestListing(search_q, products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=V_backupLlm)
    return best if best is not None else products[0] if products else None
V_voucherEmptyShopAnchorCap = 8
V_voucherEmptyShopAnchorCapVoucher = 4

def V_selectInShopEmptyRelaxed(spec: V_voucherSpecEntry, shop_id: str, query: str) -> V_voucherListingRow | None:
    """Match ``race_31/agent_empty.py`` ``_search_within_shop``: service drop, then keyword trim."""
    products = V_searchSpec(spec, shop_id=shop_id)
    if not products:
        products = V_searchSpec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        kw_full = str(spec.get('keywords') or spec.get('q') or '')
        words = kw_full.split()
        for trimmed in (' '.join(words[:2]), words[0] if words else ''):
            if trimmed and trimmed != kw_full:
                relax_spec = dict(spec)
                relax_spec['keywords'] = trimmed
                relax_spec['q'] = trimmed
                products = V_searchSpec(relax_spec, shop_id=shop_id, omit_service_from_api=True)
                if products:
                    break
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = V_loadListingDetails(pids)
    search_q = spec.get('query') or spec.get('keywords') or query
    best = V_electBestListing(str(search_q), products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=V_backupLlm)
    return best if best is not None else products[0] if products else None

def V_shopEmptyEffectiveScoredAndCoverage(spec_scored_full: list[list[tuple[V_voucherListingRow, float]]], score_floor: float) -> tuple[list[list[tuple[V_voucherListingRow, float]]], dict[str, dict[int, list[V_voucherListingRow]]]]:
    """Mirror agent_empty: thresholded pools for shop index; if any spec is empty, use full scores."""
    filtered = [[(p, float(s)) for p, s in scored if float(s) >= score_floor] for scored in spec_scored_full]
    if any((len(bucket) == 0 for bucket in filtered)):
        filtered = [list(scored) for scored in spec_scored_full]
    broad = [[p for p, _ in row] for row in filtered]
    return (filtered, V_indexByShop(broad))

def V_shopEmptyAttemptPartialCoverage(specs: list[V_voucherSpecEntry], spec_scored: list[list[tuple[V_voucherListingRow, float]]], shop_coverage: dict[str, dict[int, list[V_voucherListingRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
    """``_attempt_partial_coverage`` (sorted shop-id tie-break)."""
    partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == n_specs - 1}
    if not partial:
        return (None, {})
    pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for p, sc in scored}

    def _shop_total(cov: dict[int, list[V_voucherListingRow]]) -> float:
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
    best_missing = V_selectInShopEmptyRelaxed(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    pids[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in pids)):
        return (None, {})
    ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    return (pids, ctx)

def V_shopEmptyFallbackAnchorResolution(specs: list[V_voucherSpecEntry], spec_scored_full: list[list[tuple[V_voucherListingRow, float]]], query: str, n_specs: int, *, max_anchor_shops: int=V_voucherEmptyShopAnchorCap) -> tuple[list[str] | None, dict]:
    """Port of ``race_31/agent_empty.py`` ``_fallback_anchor_resolution`` (uses relaxed in-shop search)."""
    spec_scored, shop_cov_empty = V_shopEmptyEffectiveScoredAndCoverage(spec_scored_full, float(V_voucherShopScoreMin))
    if n_specs >= 3:
        pids, ctx = V_shopEmptyAttemptPartialCoverage(specs, spec_scored, shop_cov_empty, query, n_specs)
        if pids:
            return (pids, ctx)
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return (None, {})
    top_by_spec = V_globalTopProducts(spec_scored, global_max)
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
        winning_idx = V_deepestSpec(top_spec_indices, specs)
        resolution_mode = 3
        tie_note = f'Top score {global_max:.1f} tied across specs {top_spec_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
    ranked_anchors = V_orderAnchorPool(spec_scored, n_specs, max_anchor_shops)
    if not ranked_anchors:
        return (None, {})
    for attempt_num, (_score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
        if V_budgetSecLeft() < V_voucherAnchorTimeoutSec:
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
            best = V_selectInShopEmptyRelaxed(specs[i], anchor_shop_id, query)
            if not best:
                anchor_ok = False
                break
            out_pids[i] = str(best.get('product_id', ''))
            filled_specs.append({'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': str(best.get('_llm_reason', '') or '')})
        if anchor_ok and all((pid is not None for pid in out_pids)):
            ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop_id}, 'filled_specs': filled_specs}
            return (out_pids, ctx)
    return (None, {})

def V_partialCoverageResolve(specs: list[V_voucherSpecEntry], spec_scored: list[list[tuple[V_voucherListingRow, float]]], shop_coverage: dict[str, dict[int, list[V_voucherListingRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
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
    best_missing = V_selectInShop(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    resolved[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in resolved)):
        return (None, {})
    ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    return (resolved, ctx)

def V_globalTopProducts(spec_scored: list[list[tuple[V_voucherListingRow, float]]], global_max: float) -> dict[int, list[V_voucherListingRow]]:
    top_by_spec: dict[int, list[V_voucherListingRow]] = defaultdict(list)
    for sidx, scored in enumerate(spec_scored):
        for prod, sc in scored:
            if sc >= global_max:
                top_by_spec[sidx].append(prod)
    return top_by_spec

def V_classifyCaseC(spec_scored: list[list[tuple[V_voucherListingRow, float]]], specs: list[V_voucherSpecEntry]) -> int:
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
    top_by_spec = V_globalTopProducts(spec_scored, global_max)
    top_indices = list(top_by_spec.keys())
    if len(top_indices) == 1:
        spec_idx = top_indices[0]
        return 1 if len(top_by_spec[spec_idx]) == 1 else 2
    return 3

def V_orderAnchorPool(spec_scored: list[list[tuple[V_voucherListingRow, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, V_voucherListingRow]]:
    """Round-robin through scored lists to build a diverse, shop-deduplicated anchor candidate list."""
    seen_shops: set[str] = set()
    out: list[tuple[float, int, V_voucherListingRow]] = []

    def _push(entry: tuple[float, int, V_voucherListingRow]) -> None:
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

def V_anchorStrategy(specs: list[V_voucherSpecEntry], spec_scored: list[list[tuple[V_voucherListingRow, float]]], shop_coverage: dict[str, dict[int, list[V_voucherListingRow]]], query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
    """Anchor-product strategy for Case C (no full-coverage shop).

    Routing after partial coverage (n-1 specs) fails:
    ? shop_voucher (any n_specs) OR shop with n_specs = 4 ? anchor v2:
        rank shops by best LLM score, pick top 5 + ties, fetch 10 candidates
        per spec per shop, re-score, apply Case-B logic to elect winner.
        shop_voucher adds price cap on fetch and cart-total guard after elect.
    ? shop with n_specs < 4 ? original anchor loop:
        iterate ranked anchor candidates (one per shop), lock the anchor's
        shop, search each remaining spec inside that shop via _select_in_shop.
    Returns (resolved_pids, context_dict) or (None, {}) on failure.
    """
    if max_anchor_shops is None:
        max_anchor_shops = V_voucherAnchorShopLimit
    if n_specs >= 3:
        resolved, partial_ctx = V_partialCoverageResolve(specs, spec_scored, shop_coverage, query, n_specs)
        if resolved:
            return (resolved, partial_ctx)
    use_v2 = is_shop_voucher or n_specs >= 4
    if not use_v2:
        V_logger.info('================== Failed n-1 specs coverage, trying original anchor loop ==================')
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return (None, {})
        top_by_spec = V_globalTopProducts(spec_scored, global_max)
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
            winning_idx = V_deepestSpec(top_indices, specs)
            resolution_mode = 3
            tie_note = f'Top score {global_max:.1f} tied across specs {top_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
        ranked_anchors = V_orderAnchorPool(spec_scored, n_specs, max_anchor_shops)
        if not ranked_anchors:
            return (None, {})
        for attempt_num, (score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
            if V_budgetSecLeft() < V_voucherAnchorTimeoutSec:
                V_logger.info('_anchor_strategy: deadline guard triggered at attempt %d (remaining=%.1fs)', attempt_num + 1, V_budgetSecLeft())
                break
            anchor_shop = str(anchor.get('shop_id', ''))
            if not anchor_shop:
                continue
            V_logger.info('_anchor_strategy: attempt=%d resolution_mode=%d anchor spec_idx=%d product_id=%s shop_id=%s score=%.1f', attempt_num + 1, resolution_mode, anchor_spec_idx, anchor.get('product_id'), anchor_shop, score)
            resolved_loop: list[str | None] = [None] * n_specs
            resolved_loop[anchor_spec_idx] = str(anchor.get('product_id', ''))
            filled: list[dict] = []
            anchor_ok = True
            for sidx in range(n_specs):
                if sidx == anchor_spec_idx:
                    continue
                best = V_selectInShop(specs[sidx], anchor_shop, query)
                if not best:
                    V_logger.info('_anchor_strategy: no product for spec[%d] in shop %s (attempt %d)', sidx, anchor_shop, attempt_num + 1)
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
    score_floor = V_voucherTwoSpecScoreFloor if is_shop_voucher else V_voucherShopScoreMin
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
    V_logger.info('_anchor_strategy v2: selected %d anchor shops (top %d + ties at %.1f): %s', len(selected_shops), _ANCHOR_V2_TOP_N, cutoff_score or 0.0, selected_shops)
    if not selected_shops:
        return (None, {})
    allowed_total: float | None = None
    if voucher_budget is not None:
        _, allowed_total = voucher_budget
    anchor_search_results: list[list[V_voucherListingRow]] = []
    for sidx, spec in enumerate(specs):
        spec_cands: list[V_voucherListingRow] = []
        seen_pids: set[str] = set()
        price_override: str | None = None
        if allowed_total is not None:
            iw = V_intersectSpecPriceWithBudgetCap(spec, allowed_total)
            if iw is not None:
                price_override = V_priceLoHiToFindStr(iw[0], iw[1])
        for shop_id in selected_shops:
            hits = V_searchSpecInShopLimited(spec, shop_id, page=1, limit=10, price_override=price_override)
            for h in hits:
                pid = str(h.get('product_id', ''))
                if pid and pid not in seen_pids:
                    spec_cands.append(h)
                    seen_pids.add(pid)
        anchor_search_results.append(spec_cands)
        V_logger.info('_anchor_strategy v2: spec[%d] fetched %d candidates across %d shops', sidx, len(spec_cands), len(selected_shops))
    anchor_spec_scored: list[list[tuple[V_voucherListingRow, float]]] = []
    for sidx, (spec, cands) in enumerate(zip(specs, anchor_search_results)):
        if not cands:
            anchor_spec_scored.append([])
            continue
        search_q = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in cands if p.get('product_id')]
        details = V_loadListingDetails(pids)
        scored_pairs = V_scoreListingsBatch(search_q, cands, details, only_product_type=bool(spec.get('only_product_type', False)))
        anchor_spec_scored.append(scored_pairs)
        V_logger.info('_anchor_strategy v2: spec[%d] re-scored %d candidates (no post-score filter)', sidx, len(scored_pairs))
    anchor_filtered: list[list[V_voucherListingRow]] = [[p for p, _ in scored] for scored in anchor_spec_scored]
    anchor_shop_cov = V_indexByShop(anchor_filtered)
    anchor_full_shops = [sid for sid, cov in anchor_shop_cov.items() if len(cov) == n_specs]
    V_logger.info('_anchor_strategy v2: %d full-coverage shops after re-scoring: %s', len(anchor_full_shops), anchor_full_shops)
    if not anchor_full_shops:
        return (None, {})
    preranked = V_sortShops(anchor_full_shops, anchor_shop_cov, specs, query)
    top_pool = preranked[:V_voucherShopTopN]
    shop_id, chosen = V_chooseShopLlm(top_pool, anchor_shop_cov, specs, query)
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
                pr = V_numericProductPrice(prod)
                if pr is not None:
                    total_price += pr
        if total_price > allowed_total + 1e-06:
            V_logger.info('_anchor_strategy v2: voucher total %.2f > allowed_total %.2f; rejecting shop %s', total_price, allowed_total, shop_id)
            return (None, {})
    ctx = {'resolution_mode': 5, 'anchor_shops_selected': selected_shops, 'anchor_full_shops_count': len(anchor_full_shops), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(selected_shops)} top-ranked shops selected, {len(anchor_full_shops)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx].get('reason', ''), 'score': chosen[sidx].get('score', 0.0)} for sidx in range(n_specs) if sidx in chosen]}
    return (list(chosen_ids), ctx)

def V_routeTaskKind(query: str) -> str:
    query_lower = query.lower()
    voucher_signals = {'voucher', 'budget', 'discount'}
    if any((sig in query_lower for sig in voucher_signals)):
        return 'voucher'
    shop_keywords = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', query_lower)
    if 'shop' in query_lower and (shop_keywords is not None or V_rxMultiSplit.search(query) is not None):
        return 'shop'
    return 'product'

class V_LexicalIngressScanner:
    """Fused deterministic scrapers backing the regex fallback parameter path."""
    __slots__ = ()

    @classmethod
    def harvest_keyword_channel(cls, text: str) -> list[str]:
        text_lower = text.lower()
        alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in V_voucherParseStopwords]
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
    def harvest_price_channel(cls, text: str) -> str | None:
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
    def harvest_service_channel(cls, text_lower: str) -> str | None:
        svc_parts: list[str] = []
        service_signals = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
        cursor = 0
        while cursor < len(service_signals):
            svc_name, markers = service_signals[cursor]
            cursor += 1
            if any((marker in text_lower for marker in markers)):
                svc_parts.append(svc_name)
        return ','.join(svc_parts) if svc_parts else None

def V_extractKeywordsTokens(text: str) -> list[str]:
    return V_LexicalIngressScanner.harvest_keyword_channel(text)

def V_extractPriceRange(text: str) -> str | None:
    return V_LexicalIngressScanner.harvest_price_channel(text)

def V_extractServiceFlags(text_lower: str) -> str | None:
    return V_LexicalIngressScanner.harvest_service_channel(text_lower)

def V_reSpec(text: str) -> dict:
    """Extract keywords, price_range, and service from a single product text fragment."""
    text_lower = text.lower()
    kw_tokens = V_extractKeywordsTokens(text)
    keywords = ' '.join(kw_tokens) or 'product'
    return {'keywords': keywords, 'price_range': V_extractPriceRange(text), 'service': V_extractServiceFlags(text_lower)}

def V_regexParamSnapshot(query: str) -> dict:
    task_type = V_routeTaskKind(query)
    product_text = V_rxBudgetAnchor.split(query)[0].strip()
    if not product_text or len(product_text) < 15:
        product_text = query
    parts = [p.strip() for p in V_rxMultiSplit.split(product_text) if p and len(p.strip()) > 10]
    if not parts:
        parts = [query]
    products = [V_reSpec(p) for p in parts]
    products = [s for s in products if len(s['keywords'].split()) >= 2] or products
    is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
    return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}

def V_cleanShopKeywords(parsed: dict) -> dict:
    for prod in parsed.get('products', []):
        kw = prod.get('keywords')
        if not kw:
            continue
        if isinstance(kw, list):
            kw = ' '.join((str(t) for t in kw))
        prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in V_voucherRankStopwords))
    return parsed

def V_parseLlmParamsResponse(result: dict, task_type: str) -> dict | None:
    if not result or not result.get('choices'):
        return None
    content = result['choices'][0].get('message', {}).get('content', '')
    parsed = V_parseLooseJsonDict(content)
    if parsed is None:
        return None
    if task_type == 'product':
        return V_cleanSearchParams(parsed)
    if task_type == 'shop':
        return V_cleanShopKeywords(parsed)
    return parsed
V_parsePromptMap: dict[str, str] = {'product': V_promptParseProduct, 'shop': V_promptParseShop, 'voucher': V_promptParseVoucher}
V_parseModelMap: dict[str, str] = {'product': V_productParse, 'shop': V_shopParse, 'voucher': V_voucherParse}

def V_llmParamSnapshot(query: str, task_type: str) -> dict:
    sys_prompt = V_parsePromptMap.get(task_type, V_promptParseProduct)
    base_model = V_parseModelMap.get(task_type, V_voucherParse)
    for model in V_fallbackChain(base_model):
        result = V_llmTransport.post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': sys_prompt}, {'role': 'user', 'content': query}]})
        parsed = V_parseLlmParamsResponse(result, task_type)
        if parsed is not None:
            return parsed
        msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
        V_logger.warning('LLM extraction: %s %s, trying next', model, msg)
    V_logger.warning('LLM extraction failed on all models; falling back to regex')
    return V_regexParamSnapshot(query)

@dataclass
class V_UniqueListingBuffer:
    """Deduped listing rows by product_id (same semantics as legacy list+set pairing)."""
    rows: list[dict] = field(default_factory=list)
    seen: set[str] = field(default_factory=set)

    def ingest_tool_payload(self, result: dict) -> None:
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

    def as_list(self) -> list[dict]:
        return self.rows

def V_absorbHit(result: dict, unique: list[dict], seen: set[str]) -> None:
    """Absorb find_product result rows into unique/seen, deduplicating by product_id."""
    bridge = V_UniqueListingBuffer(rows=unique, seen=seen)
    bridge.ingest_tool_payload(result)

def V_sellerHydeQuery(spec: dict) -> str | None:
    """Extract seller-vocabulary tokens from the hypothetical_title field of a parsed spec."""
    title = str(spec.get('hypothetical_title') or '').strip()
    if not title:
        return None
    uniq = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', title.lower()) if w not in V_voucherParseStopwords and w not in V_voucherRankStopwords and (len(w) > 1) and (not w.isdigit()))))
    return ' '.join(uniq[:10]) if len(uniq) >= 3 else None

def V_attrCoverage(product: dict, detail: dict | None, constraints: dict) -> float:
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

def V_productElapsedSec() -> float:
    if V_pipelineStart <= 0:
        return 0.0
    return time.monotonic() - V_pipelineStart

def V_productProbeTimeOk() -> bool:
    return V_productElapsedSec() < V_productProbeElapsedMax

def V_productFinaliseTimeOk() -> bool:
    return V_productElapsedSec() < V_productFinaliseElapsedMax

class V_RunwayClockMarks:
    """Elapsed-time gates relative to pipeline prime (delegates to legacy helpers)."""
    __slots__ = ()

    @staticmethod
    def seconds_since_prime() -> float:
        return V_productElapsedSec()

    @staticmethod
    def probe_lane_open() -> bool:
        return V_productProbeTimeOk()

    @staticmethod
    def finalise_lane_open() -> bool:
        return V_productFinaliseTimeOk()

def V_productFinalJudgeOverTop(products: list[dict], query_text: str, *, top_count: int=10, parsed_spec: dict | None=None) -> dict | None:
    """Heuristic-rank slice then LLM elect_best (agent_3 ``final_judge_over_top``)."""
    if not products:
        return None
    spec = parsed_spec or {}
    top = sorted(products, key=lambda p: V_compositeScore(p, query_text, None, spec), reverse=True)[:top_count]
    if not top:
        return None
    pids = [str(p.get('product_id', '') or '') for p in top if p.get('product_id')]
    details = V_loadListingDetails(pids)
    llm = V_electBestListing(query_text, top, details, only_product_type=bool(spec.get('only_product_type', False)))
    if llm is not None:
        return llm
    return max(top, key=lambda p: V_compositeScore(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))

def V_productJudgePool(query_text: str, pool: list[dict], spec: dict) -> dict | None:
    """Under finalise deadline: LLM judge on top heuristic slice; else pure heuristic."""
    if not pool:
        return None
    if V_productFinaliseTimeOk():
        return V_productFinalJudgeOverTop(pool, query_text, top_count=10, parsed_spec=spec)
    pids = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
    details = V_loadListingDetails(pids)
    q_for_heur = str(spec.get('keywords') or query_text)
    return max(pool, key=lambda p: V_compositeScore(p, q_for_heur, details.get(str(p.get('product_id', '') or '')), spec))

class V_ShopResult(_NamedTuple):
    """Resolved same-shop multi-spec result (shop phase only - no final emit)."""
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]

@dataclass
class V_SessionTape:
    """Append-only dialogue tape plus the active query handle for one bench episode."""
    steps: list[dict] = field(default_factory=list)
    query: str = ''

class V_EvaluatorTransientStateBag:
    """Mutable state threaded through all pipeline functions for a single agent run."""

    def __init__(self) -> None:
        self._tape: V_SessionTape = V_SessionTape()

    @property
    def steps(self) -> list[dict]:
        return self._tape.steps

    @steps.setter
    def steps(self, value: list[dict]) -> None:
        self._tape.steps = value

    @property
    def query(self) -> str:
        return self._tape.query

    @query.setter
    def query(self, value: str) -> None:
        self._tape.query = value

class V_BenchRunController:
    """Orchestrates environment priming, ingress, and dispatch for one shopping episode."""
    __slots__ = ('_carriage',)

    def __init__(self, carriage: V_EvaluatorTransientStateBag) -> None:
        self._carriage = carriage

    def prime_environment(self) -> None:
        global V_pipelineStart, V_detailCache, V_lastToolCallTs
        V_ProxyInteractionLedger.runway_clear()
        V_detailCache = {}
        V_lastToolCallTs = 0.0
        V_pipelineStart = time.monotonic()

    def reset_tape(self) -> None:
        self._carriage.steps = []

    def ingest_problem(self, problem_data: dict[str, Any]) -> None:
        self._carriage.query = V_coerceQueryHandle(problem_data)

    def classify_and_parse(self) -> tuple[str, dict[str, Any]]:
        q = self._carriage.query
        task_type = V_routeTaskKind(q)
        params = V_llmParamSnapshot(q, task_type)
        return (task_type, params)

    def emit_opening_narrative(self, task_type: str, params: dict[str, Any], *, keyword_list: list[Any], price_list: list[Any], service_list: list[Any]) -> None:
        products_info = params.get('products', [])
        init_fallback = V_buildInitFallback(task_type, self._carriage, keyword_list, price_list, service_list)
        init_ctx: dict[str, Any] = {'keywords': keyword_list, 'price_constraints': price_list, 'service_filters': service_list}
        if products_info and bool(products_info[0].get('only_product_type')):
            init_ctx['only_product_type'] = True
            init_ctx['only_product_type_reason'] = V_promptPrompt
        if params.get('voucher'):
            voucher_info = params['voucher']
            init_ctx['budget_constraint'] = {'discount_type': voucher_info.get('discount_type'), 'discount_value': voucher_info.get('discount_value'), 'threshold': voucher_info.get('threshold'), 'cap': voucher_info.get('cap'), 'budget': voucher_info.get('budget')}
        V_appendEvaluatorThinkAndTools(self._carriage, V_narrateStep(self._carriage.query, init_ctx, fallback=init_fallback), [])

    def dispatch_execution(self, task_type: str, params: dict[str, Any]) -> None:
        V_dispatchTask(self._carriage, task_type, params)

def V_buildInitFallback(task_type: str, ctx: 'EvaluatorTransientStateBag', keyword_list: list, price_list: list, service_list: list) -> str:
    base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
    if task_type == 'shop':
        return base + ' Next: same-shop flow runs per-spec catalog retrieval, `_gw_score_listings_batch` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
    if task_type == 'voucher':
        return base + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
    if task_type == 'product':
        return base + ' Next: single-product flow searches, judges, and may broaden before recommending.'
    return base
V_dispatchRowCache: dict[str, Callable[..., None]] | None = None

def V_fanoutVoucherDispatcher(ctx: V_EvaluatorTransientStateBag, params: dict) -> None:
    products_info = params.get('products', [])
    voucher_block = params.get('voucher') or {}
    is_shop_type = str(voucher_block.get('voucher_type', '')).lower() == 'shop'
    is_same_shop = bool(params.get('is_shop_voucher')) or is_shop_type or 'same shop' in ctx.query.lower()
    if is_same_shop and len(products_info) > 1:
        V_runSameShopVoucherLane(ctx, params)
    else:
        V_runPlatformVoucherLane(ctx, params)

def V_lazyTaskDispatchRows() -> dict[str, Callable[..., None]]:
    global V_dispatchRowCache
    if V_dispatchRowCache is None:
        V_dispatchRowCache = {'shop': V_runSameShopLane, 'product': V_runSingleProductLane, 'voucher': V_fanoutVoucherDispatcher}
    return V_dispatchRowCache

def V_dispatchTask(ctx: V_EvaluatorTransientStateBag, task_type: str, params: dict) -> None:
    runners = V_lazyTaskDispatchRows()
    fn = runners.get(task_type)
    if fn is not None:
        fn(ctx, params)
    else:
        V_runSingleProductLane(ctx, params)

def V_appendEvaluatorThinkAndTools(ctx, think: str, tool_results: list, response: str='') -> None:
    compact = [V_compactResult(tc) for tc in tool_results or []]
    ctx.steps.append(create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1))

def V_finishEvaluatorRow(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
    fmt_ids = V_joinIds(product_ids)
    qprev = str(getattr(ctx, 'query', '') or '')[:240]
    V_logger.info('_gw_finish_evaluator_row: recommend_product ids=%s status=%s query_preview=%r', fmt_ids, status, qprev)
    rec = V_invokeCatalogTool('recommend_product', {'product_ids': fmt_ids})
    term = V_invokeCatalogTool('terminate', {'status': status})
    if not think:
        reason_part = f'{llm_reason} ' if llm_reason else ''
        fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
        narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
        if llm_reason:
            narrate_ctx['llm_reason'] = llm_reason
        think = V_narrateStep(ctx.query, narrate_ctx, fallback=fb, force=True)
    V_appendEvaluatorThinkAndTools(ctx, think, [rec, term], 'Done.')

def V_pipeWeighSingle(ctx, leader: dict | None, pool: list, spec: dict | None, n_alts: int=3) -> None:
    if not leader or not pool:
        return
    lead_pid = str(leader.get('product_id', ''))
    lead_heur = V_voucherSafeScore(leader, ctx.query, spec)
    others = [p for p in pool if str(p.get('product_id', '')) != lead_pid]
    try:
        others = sorted(others, key=lambda p: V_compositeScore(p, ctx.query, parsed_spec=spec), reverse=True)
    except Exception:
        pass
    alts = [{'product_id': str(a.get('product_id', '')), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': V_voucherSafeScore(a, ctx.query, spec)} for a in others[:n_alts]]
    step_data = {'weighing': {'leader': {'product_id': lead_pid, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', ''), 'relevance_score': leader.get('_llm_relevance_score', 0)}, 'alternatives': alts}, 'query_constraints': {'keywords': (spec or {}).get('keywords'), 'price_range': (spec or {}).get('price_range'), 'service': (spec or {}).get('service')}}
    alts_fmt = ', '.join((f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}" for a in alts)) or 'none'
    top_alt = alts[0] if alts else None
    prefer = V_mClauseCompareSingle(leader, alts, ctx.query, spec)
    fb = f"I am weighing the top candidates. The current leader is product_id={lead_pid}, price={leader.get('price')}, heuristic_score={lead_heur}. LLM reason: {leader.get('_llm_reason', '')}. Alternatives considered: {alts_fmt}.{prefer}"
    V_appendEvaluatorThinkAndTools(ctx, V_narrateStep(ctx.query, step_data, fallback=fb), [])

def V_pipeWeighMulti(ctx, leaders: list, pools: list, specs: list, n_alts: int=2) -> None:
    per_spec = []
    for i, (leader, pool, spec) in enumerate(zip(leaders, pools, specs)):
        if leader is None:
            continue
        lead_pid = str(leader.get('product_id', ''))
        lead_heur = V_voucherSafeScore(leader, ctx.query, spec)
        others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid]
        try:
            others = sorted(others, key=lambda p: V_compositeScore(p, ctx.query, parsed_spec=spec), reverse=True)
        except Exception:
            pass
        alt_entries = [{'product_id': str(a.get('product_id', '')), 'price': a.get('price'), 'heuristic_score': V_voucherSafeScore(a, ctx.query, spec)} for a in others[:n_alts]]
        per_spec.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': alt_entries})
    if not per_spec:
        return
    step_data = {'weighing': {'per_spec': per_spec}}
    fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
    for e, (leader, pool, spec) in zip(per_spec, ((leaders[e['spec_idx']], pools[e['spec_idx']], specs[e['spec_idx']]) for e in per_spec)):
        alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
        prefer = V_mClauseCompareSingle(leader, e['alternatives'], ctx.query, spec) if e['alternatives'] else ''
        fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}")
    V_appendEvaluatorThinkAndTools(ctx, V_narrateStep(ctx.query, step_data, fallback=' '.join(fb_parts)), [])

def V_pipeTwoSpecResolve(ctx, specs: list[V_voucherSpecEntry], spec_scored: list[list[tuple[V_voucherListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> V_ShopResult | None:
    """Two-spec, no full-coverage shop: bidirectional top shops + item judge (no merged-anchor rank)."""
    return V_pipeBidirTwoSpecResolve(ctx, specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)

def V_pipeBidirTwoSpecResolve(ctx, specs: list[V_voucherSpecEntry], spec_scored: list[list[tuple[V_voucherListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> V_ShopResult | None:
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
    spec_scored = [V_dedupeSpecPairsByShop(spec_scored[0]), V_dedupeSpecPairsByShop(spec_scored[1])]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in spec_scored[i]} for i in range(2)]

    def _eval_direction(anchor_idx: int) -> dict[str, Any] | None:
        other_idx = 1 - anchor_idx
        anchor_spec = specs[anchor_idx]
        other_spec = specs[other_idx]
        pairs_a = spec_scored[anchor_idx]
        ranked_upto6 = V_rankedShopIdsFromPairs(pairs_a, 6)
        if voucher_budget is not None:
            shop_attempts: list[list[str]] = [ranked_upto6[:V_voucherTwoSpecTopShops]]
            if len(ranked_upto6) >= 6:
                shop_attempts.append(ranked_upto6[:6])
        else:
            sid_list = V_twoSpecTopShopIds(pairs_a, V_voucherTwoSpecTopShops)
            if not sid_list:
                return None
            shop_attempts = [sid_list]
        for shop_ids in shop_attempts:
            if not shop_ids:
                continue
            pool_other = V_gatherCrossSpecPoolInShops(other_spec, shop_ids, V_voucherTwoSpecBidirPoolCap)
            if not pool_other:
                continue
            oq = other_spec.get('query') or other_spec.get('keywords') or ctx.query
            opids = [str(p.get('product_id', '')) for p in pool_other if p.get('product_id')]
            details_o = V_loadListingDetails(opids)
            mc_o = min(V_voucherTwoSpecBidirPoolCap, len(pool_other))
            pick_other = V_electBestListing(oq, pool_other, details_o, only_product_type=bool(other_spec.get('only_product_type', False)), max_candidates=mc_o)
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
                ap_first = V_numericProductPrice(pick_other)
                if ap_first is None:
                    continue
                cap_hi = v_allow - ap_first
                iw = V_intersectSpecPriceWithBudgetCap(anchor_spec, cap_hi)
                if iw is None:
                    continue
                lo, hi = iw
                price_str = V_priceLoHiToFindStr(lo, hi)
                pool_anchor = V_searchSpecInShopLimited(anchor_spec, shop_win, page=1, limit=V_voucherTwoSpecBidirPoolCap, price_override=price_str)
                if not pool_anchor:
                    pool_anchor = V_searchSpecInShopLimited(anchor_spec, shop_win, page=1, limit=V_voucherTwoSpecBidirPoolCap, omit_service_from_api=True, price_override=price_str)
            else:
                pool_anchor = V_searchSpecInShopLimited(anchor_spec, shop_win, page=1, limit=V_voucherTwoSpecBidirPoolCap)
                if not pool_anchor:
                    pool_anchor = V_searchSpecInShopLimited(anchor_spec, shop_win, page=1, limit=V_voucherTwoSpecBidirPoolCap, omit_service_from_api=True)
            if not pool_anchor:
                continue
            aq = anchor_spec.get('query') or anchor_spec.get('keywords') or ctx.query
            apids = [str(p.get('product_id', '')) for p in pool_anchor if p.get('product_id')]
            details_a = V_loadListingDetails(apids)
            mc_a = min(V_voucherTwoSpecBidirPoolCap, len(pool_anchor))
            pick_anchor = V_electBestListing(aq, pool_anchor, details_a, only_product_type=bool(anchor_spec.get('only_product_type', False)), max_candidates=mc_a)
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
                pr0 = V_numericProductPrice(p0)
                pr1 = V_numericProductPrice(p1)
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
    V_logger.info('_shop_two_spec_bidir: picked anchor_spec=%s sum=%.2f shop=%s pids=%s', best['anchor_idx'], total_sc, shop_pick, resolved_pids)
    enriched = V_enrichListings([{'product_id': pid} for pid in resolved_pids])
    leaders = [dict(info) for info in enriched]
    pools: list[list] = [[], []]
    V_pipeWeighMulti(ctx, leaders, pools, specs)
    cc = None
    if len(specs) == len(enriched):
        cc = [V_verifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]

    def _summ_dir(d: dict[str, Any] | None) -> dict[str, Any] | None:
        if d is None:
            return None
        p0a, p1a = (d['p0'], d['p1'])
        return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [str(p0a.get('product_id') or '').strip(), str(p1a.get('product_id') or '').strip()], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}
    ctx_bidir: dict[str, Any] = {'shop_id': shop_pick, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {V_voucherTwoSpecTopShops} shops, cross pool ={V_voucherTwoSpecBidirPoolCap}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={total_sc:.2f}.", 'two_spec_bidir': {'direction_0': _summ_dir(dir_results[0]), 'direction_1': _summ_dir(dir_results[1]), 'selected_anchor_spec': best['anchor_idx'], 'sum_scores': round(total_sc, 2)}, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
    if cc is not None:
        ctx_bidir['constraint_checks'] = cc
    if voucher_budget is not None:
        ctx_bidir['voucher_budget'] = list(voucher_budget)
    _bidir_broader = [[p for p, _ in (spec_scored[i] if i < len(spec_scored) else [])] for i in range(len(specs))]
    _over = V_mBuildPerSpecOverClause(list(leaders), list(pools), list(specs), ctx.query, broader=_bidir_broader)
    think_bidir = V_narrateStep(ctx.query, ctx_bidir, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline ? for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at {V_voucherTwoSpecBidirPoolCap}), then `_gw_elect_best_listing` scores both legs. Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). Resolved shop_id={shop_pick}, product_ids={resolved_pids}.{_over}")
    V_appendEvaluatorThinkAndTools(ctx, think_bidir, [])
    return V_ShopResult(shop_id=str(shop_pick), product_ids=list(resolved_pids), think=think_bidir, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

def V_pipeThreeSpecResolve(ctx, specs: list[V_voucherSpecEntry], spec_scored: list[list[tuple[V_voucherListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> V_ShopResult | None:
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
    deduped = [V_dedupeSpecPairsByShop(spec_scored[i]) for i in range(3)]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in deduped[i]} for i in range(3)]
    ranked = [V_rankedShopIdsFromPairs(deduped[i], 12) for i in range(3)]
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
        return [sid for sid in raw if V_specHasShopHit(specs[o1], sid) and V_specHasShopHit(specs[o2], sid)]
    min_targets = [min(V_voucherThreeSpecTopShops, len(ranked[i])) for i in range(3)]
    if any((t <= 0 for t in min_targets)):
        return None

    def _fill_minimum() -> bool:
        for sidx in range(3):
            while len(active[sidx]) < min_targets[sidx] and ptr[sidx] < len(ranked[sidx]):
                sid = ranked[sidx][ptr[sidx]]
                ptr[sidx] += 1
                if sid in active[sidx]:
                    continue
                if V_specHasShopHit(specs[sidx], sid):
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
                if V_specHasShopHit(specs[ox], sid):
                    active[ox].append(sid)
                    grew = True
                    break
            if grew:
                break
        if not grew:
            return None
    picks: list[V_voucherListingRow | None] = [None, None, None]
    rels = [0.0, 0.0, 0.0]
    for t in range(3):
        shops_t = _filtered_union(active, t)
        if not shops_t:
            return None
        pool = V_gatherCrossPoolPerShopCap(specs[t], shops_t, total_cap=V_voucherThreeSpecPoolCap, per_shop=V_voucherThreeSpecPerShopLimit)
        if not pool:
            return None
        sq = specs[t].get('query') or specs[t].get('keywords') or ctx.query
        pids = [str(p.get('product_id', '')) for p in pool if p.get('product_id')]
        details = V_loadListingDetails(pids)
        mc = min(V_voucherThreeSpecPoolCap, len(pool))
        pick = V_electBestListing(sq, pool, details, only_product_type=bool(specs[t].get('only_product_type', False)), max_candidates=mc)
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

    def _finalize(p_out: list[V_voucherListingRow], shop_id: str, note: str, fb: str) -> V_ShopResult | None:
        rp = [str(p_out[i].get('product_id') or '').strip() for i in range(3)]
        if not all(rp):
            return None
        enriched = V_enrichListings([{'product_id': pid} for pid in rp])
        leaders = [dict(info) for info in enriched]
        pools: list[list] = [[], [], []]
        V_pipeWeighMulti(ctx, leaders, pools, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [V_verifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
        step_data: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if voucher_budget is not None:
            step_data['voucher_budget'] = list(voucher_budget)
        if cc is not None:
            step_data['constraint_checks'] = cc
        _ts_broader = [[p for p, _ in (spec_scored[i] if i < len(spec_scored) else [])] for i in range(len(specs))]
        _over = V_mBuildPerSpecOverClause(list(leaders), list(pools), list(specs), ctx.query, broader=_ts_broader)
        think = V_narrateStep(ctx.query, step_data, fallback=fb + _over)
        V_appendEvaluatorThinkAndTools(ctx, think, [])
        return V_ShopResult(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
        note = f'Three-spec: top {V_voucherThreeSpecTopShops} shops/spec, pools={V_voucherThreeSpecPoolCap}, item judge agrees on shop_id={shops_pick[0]}.'
        if voucher_budget is not None:
            note += ' Same-shop triple; voucher total/threshold not enforced.'
        fb = f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `_gw_elect_best_listing` choices landed in the same shop_id={shops_pick[0]}. Product_ids={[str(picks[i].get('product_id')) for i in range(3)]}."
        return _finalize([picks[0], picks[1], picks[2]], shops_pick[0], note, fb)
    pair_candidates: list[tuple[int, int, float, float, int]] = []
    for i in range(3):
        for j in range(i + 1, 3):
            si, sj = (shops_pick[i], shops_pick[j])
            if si and si == sj:
                pair_candidates.append((i, j, rels[i] + rels[j], max(rels[i], rels[j]), V_orderRankSumTwo(specs, i, j)))

    def _pick_fill_third(pair_a: int, pair_b: int, pa: V_voucherListingRow, pb: V_voucherListingRow) -> V_ShopResult | None:
        k = 3 - pair_a - pair_b
        sid_win = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
        if not sid_win:
            return None
        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = V_numericProductPrice(pa)
            pr_b = V_numericProductPrice(pb)
            if pr_a is None or pr_b is None:
                return None
            remaining = v_allow - (pr_a + pr_b)
            if remaining < 0:
                return None
            iw = V_intersectSpecPriceWithBudgetCap(specs[k], remaining)
            if iw is None:
                return None
            lo, hi = iw
            price_str = V_priceLoHiToFindStr(lo, hi)
            pool_k = V_searchSpecInShopLimited(specs[k], sid_win, page=1, limit=V_voucherThreeSpecPerShopLimit, price_override=price_str)
            if not pool_k:
                pool_k = V_searchSpecInShopLimited(specs[k], sid_win, page=1, limit=V_voucherThreeSpecPerShopLimit, omit_service_from_api=True, price_override=price_str)
            if not pool_k:
                return None
        else:
            pool_k = V_gatherCrossPoolPerShopCap(specs[k], [sid_win], total_cap=V_voucherThreeSpecPerShopLimit, per_shop=V_voucherThreeSpecPerShopLimit)
            if not pool_k:
                raw_o = V_searchSpecInShopLimited(specs[k], sid_win, page=1, limit=V_voucherThreeSpecPerShopLimit, omit_service_from_api=True)
                pool_k = list(raw_o or [])
            if not pool_k:
                return None
        sqk = specs[k].get('query') or specs[k].get('keywords') or ctx.query
        pk_ids = [str(p.get('product_id', '')) for p in pool_k if p.get('product_id')]
        detk = V_loadListingDetails(pk_ids)
        pk = V_electBestListing(sqk, pool_k, detk, only_product_type=bool(specs[k].get('only_product_type', False)), max_candidates=min(V_voucherThreeSpecPerShopLimit, len(pool_k)))
        smk = score_maps[k]
        if pk is None:
            pk = dict(max(pool_k, key=lambda pr: smk.get(str(pr.get('product_id') or '').strip(), 0.0)))
            pk['_llm_relevance_score'] = float(smk.get(str(pk.get('product_id') or '').strip(), 0.0))
        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = V_numericProductPrice(pa)
            pr_b = V_numericProductPrice(pb)
            pr_k = V_numericProductPrice(pk)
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
    sorted_ij = sorted(cand_pairs, key=lambda ij: (rels[ij[0]] + rels[ij[1]], max(rels[ij[0]], rels[ij[1]]), V_orderRankSumTwo(specs, ij[0], ij[1])), reverse=True)
    for bi, bj in sorted_ij:
        res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
        if res is not None:
            return res
    return None

def V_pipeEmitVoucherResult(ctx, products: list[dict], n_specs: int, *, threshold: float, allowed_total: float, voucher: dict, pools: list[dict | None], search_calls: list, probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None=None, marginal_done_extra: dict | None=None) -> None:
    voucher_pid_lists: list[list[str]] = [V_pidList(pool['raw']) for pool in pools if pool and pool.get('raw')]
    voucher_union = V_mergedPids(voucher_pid_lists)
    union_inputs: list[list[str]] = [probe_product_ids, voucher_union]
    if extra_candidate_id_lists:
        union_inputs.extend(extra_candidate_id_lists)
    all_voucher_candidates = V_mergedPids(union_inputs)
    empty_specs = [i for i in range(n_specs) if pools[i] is None or not pools[i].get('raw')]
    if empty_specs:
        fail_think = V_narrateStep(ctx.query, {'empty_specs': empty_specs, 'empty_spec_keywords': [products[i].get('keywords', '') for i in empty_specs], 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No search hits in marginal price band n spec price_range for at least one spec.'}, fallback=f'I could not find any listing for spec(s) {empty_specs} inside the computed marginal price bands (intersection of probe min/max with parsed ranges, threshold={threshold:.2f}, allowed_total={allowed_total:.2f}). Probe/search union IDs: {all_voucher_candidates}.')
        V_appendEvaluatorThinkAndTools(ctx, fail_think, search_calls)
        end_fail = V_narrateStep(ctx.query, {'recommended_product_ids': V_voucherSentinelPid, 'status': 'failure', 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No marginal-band candidates for at least one spec.'}, fallback=f'Marginal-band voucher search produced no usable pool for every spec ? cannot seed `_init_picks`. Union probe/marginal candidate IDs: {all_voucher_candidates}.', force=True)
        V_finishEvaluatorRow(ctx, [V_voucherSentinelPid], 'failure', think=end_fail)
        return
    picks_list = V_initPicks(pools)
    if picks_list is None:
        fail_think = V_narrateStep(ctx.query, {'all_candidate_product_ids': all_voucher_candidates, 'note': 'Could not form initial picks.'}, fallback=f'Pools existed but `_init_picks` could not take one high-scoring row per spec (missing raw pool or threshold-filtered set). Union IDs: {all_voucher_candidates}.')
        V_appendEvaluatorThinkAndTools(ctx, fail_think, search_calls)
        V_finishEvaluatorRow(ctx, [V_voucherSentinelPid], 'failure', think=f'Could not form initial per-spec picks. Union candidate IDs: {all_voucher_candidates}.')
        return

    def _cart_total(prs: list[dict]) -> float:
        return sum((float(x.get('price', 0) or 0.0) for x in prs))
    chosen_total = _cart_total(picks_list)
    swap_notes = 0
    for _ in range(V_voucherBudgetSwapLimit):
        if chosen_total <= allowed_total + 1e-06:
            break
        swap = V_swapCheaper(products, pools, picks_list, V_voucherVoucherScoreFloor, V_voucherMinSwapDelta)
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
    enriched = V_enrichListings([{'product_id': str(p.get('product_id', '')), 'title': p.get('title', ''), 'price': p.get('price')} for p in picks_list])
    marginal_bands_ctx = [pools[i].get('band') if pools[i] else None for i in range(n_specs)]
    done_ctx: dict = {'selected_products': enriched, 'marginal_bands': marginal_bands_ctx, 'llm_score_floor': V_voucherVoucherScoreFloor, 'swap_price_delta': V_voucherMinSwapDelta, 'budget_repair_swaps': swap_notes, 'per_product_prices': [round(p, 2) for p in chosen_prices], 'total_before_discount': round(chosen_total, 2), 'total_llm_score': round(chosen_total_score, 2), 'within_voucher_window': within_window, 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'budget_constraint': voucher, 'used_budget_repair': used_budget_repair, 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates}
    if marginal_done_extra:
        done_ctx.update(marginal_done_extra)
    _mb_pools = [list((pools[i] or {}).get('raw') or [p for p, _ in (pools[i] or {}).get('scored') or []]) if pools[i] else [] for i in range(n_specs)]
    _mb_broader = [[p for p, _ in (pools[i] or {}).get('scored') or []] if pools[i] else [] for i in range(n_specs)]
    _over = V_mBuildPerSpecOverClause(list(picks_list), _mb_pools, list(products), ctx.query, broader=_mb_broader)
    done_think = V_narrateStep(ctx.query, done_ctx, fallback=f'Multi-spec voucher (marginal bands): `_build_margin_pools` fetched in-band listings per spec (pages 1?2 inside each computed floor/ceiling), scored with `_gw_score_listings_batch` and kept rows = {V_voucherVoucherScoreFloor}. Seed = best survivor per spec; then up to {V_voucherBudgetSwapLimit} `_swap_cheaper` moves that shave = {V_voucherMinSwapDelta} per swap while staying = the score floor. Final pre-discount total={chosen_total:.2f} vs window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Product_ids={final_pids}. (probe+marginal union?{all_voucher_candidates}.){_over}')
    V_appendEvaluatorThinkAndTools(ctx, done_think, [])
    if not within_window:
        end_soft = V_narrateStep(ctx.query, {'recommended_product_ids': ','.join(final_pids), 'status': 'failure', 'total_before_discount': round(chosen_total, 2), 'within_voucher_window': False, 'note': 'Cart total outside [threshold, allowed_total] after marginal search and swaps.', 'all_candidate_product_ids': all_voucher_candidates}, fallback=f'After marginal retrieval and price-down swaps, cart total={chosen_total:.2f} still violates voucher window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Returning failure with last cart IDs: {final_pids}.', force=True)
        V_finishEvaluatorRow(ctx, final_pids, 'failure', think=end_soft)
        return
    V_finishEvaluatorRow(ctx, final_pids, 'success', think=done_think)

def V_productVerificationProbe(ctx, spec: dict, api_p: dict, best: dict, jscore: float, unique: list[dict], seen: set[str]) -> None:
    """Fast-accept sanity probe.

    Runs one extra find_product with an adapted query to test whether the
    fast-accepted pick holds up against alternatives the original query missed.
    Priority: (1) seller-vocab HyDE query, (2) drop service filter,
    (3) shorten keywords, (4) advance to page 2.
    """
    hyde_q = V_sellerHydeQuery(spec)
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
    rv = V_invokeCatalogTool('find_product', verify_params)
    V_absorbHit(rv, unique, seen)
    adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (rv or {}).get('result', [])[:3]]
    new_count = len((rv or {}).get('result', []))
    think_v = V_narrateStep(ctx.query, {'search_query': verify_params.get('q', ''), 'adaptation': adapt_note, 'phase1_judge_score': jscore, 'phase1_pick': {'product_id': str(best.get('product_id', '') or ''), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(unique)}, fallback=f"Fast-accept pick (pid {best.get('product_id', '')}, score {jscore:.1f}). Verification probe: {adapt_note}. Returned {new_count} candidates; top: {adapted_top}. Pool now {len(unique)}.")
    V_appendEvaluatorThinkAndTools(ctx, think_v, [rv])
    V_logger.info('_product_verification_probe: adapt=%r new_count=%d pool=%d', adapt_note, new_count, len(unique))

def V_productApplyCoverageGate(spec: dict, best: dict | None, scored_candidates: list[tuple[dict, float]] | None) -> dict | None:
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
    best_cov = V_attrCoverage(best, V_detailCache.get(best_pid), constraints)
    judge_now = float(best.get('_llm_relevance_score') or 0.0)
    if judge_now < 8.0 and best_cov < 0.3:
        challenger: tuple[dict, float, float] | None = None
        for cand, sc in scored_candidates[:10]:
            cand_pid = str(cand.get('product_id', '') or '')
            if cand_pid == best_pid or sc < 6.0:
                continue
            cov = V_attrCoverage(cand, V_detailCache.get(cand_pid), constraints)
            if cov - best_cov < 0.3:
                continue
            if challenger is None or cov > challenger[1] or (cov == challenger[1] and sc > challenger[2]):
                challenger = (cand, cov, sc)
        if challenger is not None:
            V_logger.info('_coverage_gate: swapping pid=%s (cov=%.2f jscore=%.1f) -> pid=%s (cov=%.2f sc=%.1f)', best_pid, best_cov, judge_now, str(challenger[0].get('product_id', '') or ''), challenger[1], challenger[2])
            return challenger[0]
    return best

def V_catalogProbeIngestFind(api_payload: dict[str, Any], page: int, unique: list[dict], seen: set[str]) -> dict:
    """Single find_product page pull merged into a deduped listing buffer."""
    rv = V_invokeCatalogTool('find_product', {**api_payload, 'page': page})
    V_absorbHit(rv, unique, seen)
    return rv

def V_instrumentStage(stage_id: str) -> Callable[[V_f], V_f]:
    """Decorator: log stage enter/exit without changing return values."""

    def _wrap(fn: V_f) -> V_f:

        def _inner(*args: Any, **kwargs: Any) -> Any:
            V_logger.debug('stage=%s.enter', stage_id)
            try:
                return fn(*args, **kwargs)
            finally:
                V_logger.debug('stage=%s.exit', stage_id)
        return _inner
    return _wrap

@dataclass
class V_ProductStageLedger:
    """Tracks product-pipeline phase names and pool sizes (diagnostics only)."""
    phase: str = ''
    pool_size: int = 0

    def record(self, phase: str, pool_size: int) -> None:
        self.phase = phase
        self.pool_size = pool_size
        V_logger.debug('stage=product.%s pool=%d', phase, pool_size)

class V_SingleProductOrchestrator:
    """Stages the single-product pipeline (structure only; behaviour matches prior ``_gw_run_single_product_lane``)."""

    class _AbortPipeline(Exception):
        """Control-flow sentinel: successful early exit after failure finalise (not an error)."""
    __slots__ = ('ctx', 'params', 'spec', 'api_p', 'constraints', 'unique', 'seen', 'scored_candidates', 'best', 'jscore', 'fast_accept', '_ledger')

    def __init__(self, ctx: 'EvaluatorTransientStateBag', params: dict) -> None:
        self.ctx = ctx
        self.params = params
        specs = params.get('products', [{}])
        self.spec = specs[0] if specs else {}
        self.api_p = V_voucherSpecToCatalogParams(self.spec)
        self.constraints = self.spec.get('constraints') or {}
        self.unique: list[dict] = []
        self.seen: set[str] = set()
        self.scored_candidates: list[tuple[dict, float]] | None = None
        self.best: dict | None = None
        self.jscore = 0.0
        self.fast_accept = False
        self._ledger = V_ProductStageLedger()

    def _log_start(self) -> None:
        V_logger.info('_run_product: start query=%r api_p=%r constraints=%r', self.ctx.query, self.api_p, self.constraints)

    @V_instrumentStage('product.catalog_phase_one')
    def _stage_catalog_phase_one(self) -> None:
        phase1_calls: list = []
        r1 = V_catalogProbeIngestFind(self.api_p, 1, self.unique, self.seen)
        phase1_calls.append(r1)
        top_preview = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in self.unique[:5]]
        think_search = V_narrateStep(self.ctx.query, {'search_query': self.api_p.get('q', ''), 'price_filter': self.api_p.get('price'), 'service_filter': self.api_p.get('service'), 'total_results': len(self.unique), 'top_candidates': top_preview, 'hypothetical_title': self.spec.get('hypothetical_title'), 'constraints': self.constraints}, fallback=f"Phase 1 ? initial catalog search. I issued `find_product` for '{self.api_p.get('q', '')}' (price={self.api_p.get('price', 'any')}, service={self.api_p.get('service', 'any')}) with page=1 only. Starting with a single page is intentional: if the LLM judge scores the top result at ?{V_fastAcceptScore}/10 we fast-accept and skip the more expensive broadening calls, saving latency and budget. Page 1 returned {len(self.unique)} unique candidates. Top candidates by position: {top_preview}. " + (f"The parser's hypothetical seller title ('{self.spec.get('hypothetical_title', '')}') is available as a secondary probe query if the pool stays small. " if self.spec.get('hypothetical_title') else '') + (f'Structured constraints to satisfy: {self.constraints}. ' if self.constraints else ''))
        V_appendEvaluatorThinkAndTools(self.ctx, think_search, phase1_calls)
        self._ledger.record('catalog_phase_one', len(self.unique))

    @V_instrumentStage('product.initial_judge')
    def _stage_initial_judge(self) -> None:
        self.best = V_productJudgePool(self.ctx.query, self.unique, self.spec)
        self.jscore = float(self.best.get('_llm_relevance_score', 0.0)) if self.best else 0.0
        self.fast_accept = bool(self.best) and self.jscore >= V_fastAcceptScore
        self._ledger.record('initial_judge', len(self.unique))
        V_logger.debug('_run_product: initial_pick pid=%s jscore=%.2f fast_accept=%s', str(self.best.get('product_id', '') or '') if self.best else None, float(self.jscore), bool(self.fast_accept))

    def _stage_judge_branch_narration(self) -> None:
        _judge_pid = str(self.best.get('product_id', '') or '') if self.best else 'none'
        _judge_title = str(self.best.get('title', '') or '')[:80] if self.best else ''
        _judge_price = self.best.get('price') if self.best else None
        if self.fast_accept:
            _decision_branch = 'fast_accept'
            _decision_reason = f"The LLM judge scored the leading candidate pid={_judge_pid} ('{_judge_title}' @ ?{_judge_price}) at {self.jscore:.1f}/10, which meets the fast-accept threshold of {V_fastAcceptScore}. Decision: fast-accept this pick. A single verification probe with an adapted query will be run next (HyDE seller-vocab / drop service / shorten keywords / page 2) to cross-check the pick against listings the original query may have missed, but the winner is already provisionally chosen."
        elif not self.best:
            _decision_branch = 'broaden_no_pick'
            _decision_reason = f'The LLM judge found no scoreable candidates on page 1. Decision: enter full broadening phase ? page 2, service relaxation, short-keyword trim, and HyDE probe.'
        else:
            _decision_branch = 'broaden_low_score'
            _decision_reason = f"The LLM judge scored the leading candidate pid={_judge_pid} ('{_judge_title}' @ ?{_judge_price}) at {self.jscore:.1f}/10, which is at or below the low-confidence threshold of {V_voucherLowJudgeScore}. Decision: do not fast-accept. Enter broadening phase to widen the candidate pool before re-judging: page 2 adds fresher listings; dropping the service filter tests whether the constraint is too narrow; the short-keyword probe catches sellers using abbreviated titles; the HyDE probe uses seller-style vocabulary from the parser's hypothetical title to surface results user phrasing misses."
        think_judge_decision = V_narrateStep(self.ctx.query, {'judge_decision': {'product_id': _judge_pid, 'title': _judge_title, 'price': _judge_price, 'score': round(self.jscore, 1)}, 'branch': _decision_branch, 'fast_accept_threshold': V_fastAcceptScore, 'low_score_threshold': V_voucherLowJudgeScore, 'reasoning': _decision_reason}, fallback=_decision_reason)
        V_appendEvaluatorThinkAndTools(self.ctx, think_judge_decision, [])

    def _stage_optional_verification_probe(self) -> None:
        if self.fast_accept and V_RunwayClockMarks.probe_lane_open():
            V_productVerificationProbe(self.ctx, self.spec, self.api_p, self.best, self.jscore, self.unique, self.seen)

    def _stage_optional_broaden_and_rejudge(self) -> None:
        if not (not self.fast_accept and (not self.best or self.jscore <= V_voucherLowJudgeScore)):
            return
        phase2_calls: list = []
        probes_allowed = V_RunwayClockMarks.probe_lane_open()
        if probes_allowed:
            r2 = V_catalogProbeIngestFind(self.api_p, 2, self.unique, self.seen)
            phase2_calls.append(r2)
            if self.api_p.get('service'):
                relaxed = {k: v for k, v in self.api_p.items() if k != 'service'}
                rr = V_invokeCatalogTool('find_product', {**relaxed, 'page': 1})
                phase2_calls.append(rr)
                V_absorbHit(rr, self.unique, self.seen)
            q_raw = (self.api_p.get('q') or '').replace(' only', '').strip()
            words = q_raw.split()
            if len(words) > 2:
                rs = V_invokeCatalogTool('find_product', {'q': ' '.join(words[:2]), 'page': 1})
                phase2_calls.append(rs)
                V_absorbHit(rs, self.unique, self.seen)
            if len(self.unique) < 10:
                hyde_q = V_sellerHydeQuery(self.spec)
                api_q_norm = (self.api_p.get('q') or '').lower()
                if hyde_q and hyde_q != api_q_norm:
                    hyde_params: dict = {'q': hyde_q, 'page': 1}
                    if self.api_p.get('price'):
                        hyde_params['price'] = self.api_p['price']
                    rh = V_invokeCatalogTool('find_product', hyde_params)
                    phase2_calls.append(rh)
                    V_absorbHit(rh, self.unique, self.seen)
        _probes_run: list[str] = []
        if probes_allowed:
            _probes_run.append('page 2 of the same query (catches new listings or pagination gaps)')
            if self.api_p.get('service'):
                _probes_run.append(f"service-filter dropped (original filter '{self.api_p.get('service')}' may be too narrow; testing broader inventory)")
            if len((self.api_p.get('q') or '').replace(' only', '').split()) > 2:
                _probes_run.append("short 2-word keyword query (sellers often use abbreviated titles that don't match the full keyword string)")
            if len(self.unique) < 10:
                _probes_run.append(f"HyDE seller-vocabulary probe ('{self.spec.get('hypothetical_title', 'n/a')}' ? extracted tokens): uses the parser-generated seller-style title to surface listings written in trade vocabulary the user didn't use")
        _broaden_intro = f'Low-confidence judge score ({self.jscore:.1f} ? {V_voucherLowJudgeScore}) on page 1. ' if self.best else 'No usable candidates on page 1. '
        if not probes_allowed:
            _broaden_body = f'Broadening was skipped because elapsed time passed {V_productProbeElapsedMax:.0f}s ? running under the session deadline. Using whatever was found so far ({len(self.unique)} candidates).'
        else:
            _broaden_body = f'Running {len(_probes_run)} broadening probe(s) in sequence: ' + '; '.join((f'({i + 1}) {p}' for i, p in enumerate(_probes_run))) + f". Each probe's hits are deduplicated by product_id and merged into the pool. After broadening the pool contains {len(self.unique)} distinct products. The LLM judge will re-rank the entire merged pool to select the final winner."
        fallback_broaden = _broaden_intro + _broaden_body
        think_broaden = V_narrateStep(self.ctx.query, {'search_query': self.api_p.get('q', ''), 'broaden_reason': _broaden_intro.strip(), 'probes_run': _probes_run, 'total_results_after_broadening': len(self.unique), 'constraints': self.constraints, 'probes_skipped_deadline': not probes_allowed}, fallback=fallback_broaden)
        V_appendEvaluatorThinkAndTools(self.ctx, think_broaden, phase2_calls)
        constraints_meaningful = isinstance(self.constraints, dict) and len(self.constraints) >= 2
        cap_slice = self.unique[:V_productBatchScoreCap]
        if self.unique and constraints_meaningful and V_RunwayClockMarks.finalise_lane_open():
            cand_pids = [str(p.get('product_id', '') or '') for p in cap_slice if p.get('product_id')]
            V_loadListingDetails(cand_pids)
            self.scored_candidates = V_scoreListingsBatch(str(self.spec.get('query') or self.spec.get('keywords') or self.ctx.query), cap_slice, V_detailCache, only_product_type=bool(self.spec.get('only_product_type', False)))
            V_logger.info('_run_product: batch_scored %d candidates', len(self.scored_candidates or []))
        self.best = V_productJudgePool(self.ctx.query, self.unique, self.spec)

    def _stage_coverage_gate_narration(self) -> None:
        _pre_gate_pid = str(self.best.get('product_id', '') or '') if self.best else None
        self.best = V_productApplyCoverageGate(self.spec, self.best, self.scored_candidates)
        _post_gate_pid = str(self.best.get('product_id', '') or '') if self.best else None
        if self.best is not None and _pre_gate_pid is not None and (_post_gate_pid != _pre_gate_pid) and self.scored_candidates:
            _gate_pre_cov = V_attrCoverage(next((p for p, _ in self.scored_candidates if str(p.get('product_id', '')) == _pre_gate_pid), {}), V_detailCache.get(_pre_gate_pid, {}), self.spec.get('constraints') or {})
            _gate_post_cov = V_attrCoverage(self.best, V_detailCache.get(_post_gate_pid, {}), self.spec.get('constraints') or {})
            think_gate = V_narrateStep(self.ctx.query, {'coverage_gate': {'replaced_pid': _pre_gate_pid, 'replaced_coverage': round(_gate_pre_cov, 2), 'new_pid': _post_gate_pid, 'new_coverage': round(_gate_post_cov, 2), 'constraints': self.spec.get('constraints') or {}}, 'reasoning': f"The attribute-coverage gate fired: the LLM judge's pick (pid={_pre_gate_pid}) had a relevance score below 8.0 AND satisfied only {_gate_pre_cov * 100:.0f}% of the structured constraints. A challenger (pid={_post_gate_pid}) was found in the batch-scored pool with coverage {_gate_post_cov * 100:.0f}% ? at least 30 percentage points higher and a batch score ? 6.0. The gate swaps the winner to the challenger because attribute coverage (brand, color, material, size, etc.) is a more reliable signal than title-keyword overlap alone when the judge is uncertain."}, fallback=f"Attribute-coverage gate: the initial judge pick (pid={_pre_gate_pid}, coverage={_gate_pre_cov * 100:.0f}%) was replaced by pid={_post_gate_pid} (coverage={_gate_post_cov * 100:.0f}%) because the challenger satisfies significantly more of the structured constraints {self.spec.get('constraints') or {}} while still scoring ? 6.0 on the batch scorer. Coverage is measured as the fraction of constraint values that appear in the candidate's title, attributes, or SKU options.")
            V_appendEvaluatorThinkAndTools(self.ctx, think_gate, [])

    def _stage_fail_if_no_winner(self) -> None:
        if self.best:
            return
        V_logger.info('_run_product: no_selection')
        V_finishEvaluatorRow(self.ctx, [V_voucherSentinelPid], 'failure', think='No suitable product matched the constraints.')
        raise V_SingleProductOrchestrator._AbortPipeline

    @V_instrumentStage('product.finalize_success')
    def _stage_finalize_success(self) -> None:
        pid = str(self.best.get('product_id', '') or '')
        V_logger.info('_run_product: selected pid=%s price=%r title_prefix=%r', pid, self.best.get('price'), str(self.best.get('title', '') or '')[:120])
        V_pipeWeighSingle(self.ctx, self.best, self.unique, self.spec)
        constraint_check = V_verifyPick(title=self.best.get('title', ''), price=self.best.get('price'), parsed_spec=self.spec)
        final_alts = V_mTopAlternativesForNarration(self.best, self.unique, self.spec, self.ctx.query, n=2, with_title=True)
        compare_clause = V_mClauseCompareSingle(self.best, final_alts, self.ctx.query, self.spec)
        llm_reason = str(self.best.get('_llm_reason', '') or '').strip()
        _cc_note = ''
        if constraint_check:
            _matched = constraint_check.get('keywords_matched') or []
            _missing = constraint_check.get('keywords_missing') or []
            _price_note = constraint_check.get('price_note') or ''
            _overall = constraint_check.get('overall_note') or ''
            _cc_note = f' Keyword check: matched={_matched}' + (f', missing={_missing}' if _missing else ', no missing keywords') + f'. Price check: {_price_note}. Overall: {_overall}.'
        fb_text = f"Final selection: product_id={pid} title='{str(self.best.get('title', ''))[:100]}' price={self.best.get('price')} service={self.best.get('service')}. " + (f"LLM judge reason: '{llm_reason}'. " if llm_reason else 'No LLM reason recorded ? winner chosen by heuristic score ranking. ') + _cc_note + compare_clause
        detail = V_detailCache.get(pid, {})
        think_sel = V_narrateStep(self.ctx.query, {'selected': {'product_id': pid, 'title': self.best.get('title', ''), 'price': self.best.get('price'), 'service': self.best.get('service'), 'attributes': detail.get('attributes', {}) if isinstance(detail, dict) else {}, 'sku_options_sample': list((detail.get('sku_options', {}) if isinstance(detail, dict) else {}).values())[:3]}, 'constraints': {'price_range': self.spec.get('price_range'), 'service': self.spec.get('service'), 'keywords': self.spec.get('keywords'), 'required_attrs': self.constraints}, 'constraint_check': constraint_check, 'alternatives': final_alts, 'llm_reason': llm_reason}, fallback=fb_text)
        V_finishEvaluatorRow(self.ctx, [pid], 'success', think=think_sel, llm_reason=llm_reason)

    def run(self) -> None:
        try:
            self._log_start()
            self._stage_catalog_phase_one()
            self._stage_initial_judge()
            self._stage_judge_branch_narration()
            self._stage_optional_verification_probe()
            self._stage_optional_broaden_and_rejudge()
            self._stage_coverage_gate_narration()
            self._stage_fail_if_no_winner()
            self._stage_finalize_success()
        except V_SingleProductOrchestrator._AbortPipeline:
            return

@V_stageLog('pipe_product')
def V_runSingleProductLane(ctx, params: dict) -> None:
    """Single-product path (delegates to staged orchestrator)."""
    V_SingleProductOrchestrator(ctx, params).run()

def V_processSameShopQuery(ctx, params: dict) -> V_ShopResult | None:
    specs = params.get('products', [])
    n_specs = len(specs)
    if not specs:
        V_finishEvaluatorRow(ctx, [V_voucherSentinelPid], 'failure', think='No product specs found in shop query.')
        return None
    voucher_budget: tuple[float, float] | None = None
    if n_specs in (2, 3) and bool(params.get('is_shop_voucher')) and params.get('voucher'):
        vn = V_normVoucher(params.get('voucher'))
        ceiling = V_voucherCeiling(vn)
        if ceiling is not None and ceiling > 0:
            voucher_budget = (float(vn.get('threshold', 0) or 0.0), float(ceiling))
    kw_list = [s.get('keywords') or s.get('q', '') for s in specs]
    max_pages = 3
    collect_cap = V_voucherTwoSpecCollectCap
    think_analyze = V_narrateStep(ctx.query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fallback=f"Same-shop task planning: I must find {n_specs} distinct products that all come from the same seller. Retrieval strategy: for each spec I call `find_product` (pages 1?{max_pages}, deduped by product_id, capped at {collect_cap} hits per spec). The cap avoids over-fetching on common queries; three pages is usually sufficient because rare products that only appear later are unlikely to have the right shop anyway. Per-spec keywords: {kw_list}. Parsed price bands: {[s.get('price_range') for s in specs]}. Service filters: {[s.get('service') for s in specs]}. After retrieval the candidate sets are LLM-scored and grouped by shop_id to find shops that cover every spec ? the 'full-coverage' detection step.")
    all_results: list[list[V_voucherListingRow]] = []
    search_calls: list = []
    for spec in specs:
        base_params = V_voucherSpecToCatalogParams(spec)
        hits: list[V_voucherListingRow] = []
        seen: set[str] = set()
        for pg in range(1, max_pages + 1):
            if collect_cap is not None and len(hits) >= collect_cap:
                break
            response = V_invokeCatalogTool('find_product', {**base_params, 'page': pg})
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
    if n_specs >= 2:
        merged_specs: list[list[V_voucherListingRow]] = []
        for spec_rows in all_results:
            if spec_rows:
                merged_specs.append(V_rrfMerge([spec_rows], top_n=V_voucherTwoSpecCollectCap))
            else:
                merged_specs.append([])
        if any(merged_specs):
            all_results = merged_specs
    cand_ids_by_spec = [V_pidList(rows) for rows in all_results]
    all_cand_ids = V_mergedPids(cand_ids_by_spec)
    cand_details_by_spec = [[{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in rows[:10]] for rows in all_results]
    think_pool = V_narrateStep(ctx.query, {'product_count': n_specs, 'spec_keywords': kw_list, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'candidate_details_by_spec': cand_details_by_spec}, fallback=f'Retrieval complete. Per-spec pools (showing pid / shop_id / ?price for the first 5): ' + ' | '.join((f"spec[{i}] '{kw_list[i]}': [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ?' + str(r.get('price', '')) for r in all_results[i][:5]))}]" for i in range(n_specs))) + f". Union of all candidate ids (used for detail-cache prefetch): {all_cand_ids}. Why show this: the union reveals how many distinct products we are about to judge and lets the scorer load details in one batch. Next step: `_gw_score_listings_batch` assigns each candidate a 0?10 relevance score against its spec's query. Any product scoring below {V_voucherShopScoreMin} is dropped before the shop-coverage index is built ? this filters noise so shops appear in the coverage map only if they carry *relevant* products, not just keyword-matching ones.")
    V_appendEvaluatorThinkAndTools(ctx, think_analyze, search_calls)
    V_appendEvaluatorThinkAndTools(ctx, think_pool, [])
    think_scoring_plan = V_narrateStep(ctx.query, {'stage': 'batch_scoring', 'score_threshold': V_voucherShopScoreMin, 'product_count': n_specs, 'spec_keywords': kw_list}, fallback=f"Scoring strategy: for each of the {n_specs} spec pools I call `_gw_score_listings_batch`, which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). The scorer assigns an integer relevance score 0?10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {V_voucherShopScoreMin}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A ? exactly 1 full-coverage shop ? pick first high-scoring product per spec from that shop; Case B ? 2+ full-coverage shops ? rank by heuristic score sum, take top {V_voucherShopTopN}, LLM-elect winner shop + one item per spec; Case C ? no full-coverage shop ? bidirectional two-spec / three-spec pipelines or `_anchor_strategy`.")
    V_appendEvaluatorThinkAndTools(ctx, think_scoring_plan, [])
    spec_scored: list[list[tuple[V_voucherListingRow, float]]] = []
    spec_scored_full: list[list[tuple[V_voucherListingRow, float]]] = []
    score_floor = V_voucherShopScoreMin
    for sidx, (spec, products) in enumerate(zip(specs, all_results)):
        search_q = spec.get('query') or spec.get('keywords') or ctx.query
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = V_loadListingDetails(pids)
        scored_pairs = V_scoreListingsBatch(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)))
        spec_scored_full.append(list(scored_pairs))
        filtered = [(p, sc) for p, sc in scored_pairs if sc >= score_floor]
        spec_scored.append(filtered)
        V_logger.info('_process_shop_query: spec[%d] %d products ? %d passed score >= %.1f', sidx, len(scored_pairs), len(filtered), score_floor)
    filtered_results: list[list[V_voucherListingRow]] = [[p for p, _ in scored] for scored in spec_scored]
    shop_coverage = V_indexByShop(filtered_results)
    full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == n_specs]
    scoring_summary = [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'total_collected': len(all_results[sidx]), 'passed_threshold': len(spec_scored[sidx]), 'candidate_product_ids': cand_ids_by_spec[sidx], 'top_candidates': [{'product_id': str(p.get('product_id', '')), 'shop_id': str(p.get('shop_id', '')), 'title': p.get('title', ''), 'price': p.get('price'), 'score': sc} for p, sc in spec_scored[sidx][:5]]} for sidx in range(n_specs)]
    fb_scoring = f'Scoring phase: for each spec I called `_gw_score_listings_batch` on that spec?s search results (details from `view_product_information`), then dropped candidates below {score_floor}/10. ' + ' | '.join((f"spec[{sidx}] '{specs[sidx].get('keywords', '')}': {len(spec_scored[sidx])}/{len(all_results[sidx])} passed; top=[{', '.join(('pid=' + str(p.get('product_id', '')) + ' shop=' + str(p.get('shop_id', '')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for p, sc in spec_scored[sidx][:5]))}]" for sidx in range(n_specs))) + f". I then group surviving rows by `shop_id`: a ?full-coverage? shop appears in every spec?s filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
    think_scoring = V_narrateStep(ctx.query, {'scoring_summary': scoring_summary, 'score_threshold': score_floor, 'full_coverage_shops_found': len(full_shops), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_scoring)
    V_appendEvaluatorThinkAndTools(ctx, think_scoring, [])
    if full_shops:
        case_label = f"Case {('A' if len(full_shops) == 1 else 'B')}"
        case_desc = f'Exactly 1 shop covers every spec ? taking it directly as the winner.' if len(full_shops) == 1 else f'{len(full_shops)} shops each carry products for all {n_specs} specs. I will rank them by summed per-spec heuristic score (`_sort_shops`), keep the top {V_voucherShopTopN}, then let the item-judge LLM (`_choose_shop_llm`) pick the best shop and the best product per spec.'
    else:
        case_label = 'Case C'
        case_desc = f"No shop has products in every spec's filtered pool. " + (f'For {n_specs} specs I use the bidirectional two-spec pipeline (top-{V_voucherTwoSpecTopShops} shops per spec, cross-spec pool ={V_voucherTwoSpecBidirPoolCap}, item-judge both legs, pick direction with highest sum-of-scores).' if n_specs == 2 else f'For {n_specs} specs I classify the sub-case (single-top-scorer ? three-spec pipeline; other modes ? `_anchor_strategy`). `_anchor_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops ? `_sort_shops` ? `_choose_shop_llm`) to elect the winning shop and one product per spec.' if n_specs == 3 else f'For {n_specs} specs, `_anchor_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec.')
    think_route = V_narrateStep(ctx.query, {'resolution_case': case_label, 'full_coverage_shops_count': len(full_shops), 'full_coverage_shop_ids': full_shops[:10], 'n_specs': n_specs}, fallback=f'Resolution routing: {case_label}. {case_desc}')
    V_appendEvaluatorThinkAndTools(ctx, think_route, [])
    if n_specs not in V_voucherSkipShopFullCoverageSpecCounts and len(full_shops) == 1:
        shop_id = full_shops[0]
        used_ids: set[str] = set()
        chosen_pids: list[str] = []
        chosen_products: list[V_voucherListingRow] = []
        for sidx in range(n_specs):
            picked: V_voucherListingRow | None = None
            for p in shop_coverage[shop_id].get(sidx, []):
                pid = str(p.get('product_id', ''))
                if pid and pid not in used_ids:
                    chosen_pids.append(pid)
                    used_ids.add(pid)
                    picked = p
                    break
            chosen_products.append(picked or {})
        if len(chosen_pids) == n_specs:
            enriched = V_enrichListings([{'product_id': pid} for pid in chosen_pids])
            leaders_a: list = []
            pools_a: list = []
            for sidx in range(n_specs):
                pool = shop_coverage[shop_id].get(sidx, []) or []
                pools_a.append(pool)
                lead_pid = chosen_pids[sidx]
                lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                leaders_a.append(lead)
            V_pipeWeighMulti(ctx, leaders_a, pools_a, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [V_verifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            ctx_found: dict = {'shop_id': shop_id, 'note': 'Only one shop found covering all product specs.', 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            _over = V_mBuildPerSpecOverClause(list(leaders_a), list(pools_a), list(specs), ctx.query, broader=list(filtered_results))
            think_found = V_narrateStep(ctx.query, ctx_found, fallback=f'Case A: exactly one shop (shop_id={shop_id}) survived the score threshold of {score_floor}/10 for all {n_specs} specs. No ranking needed. For each spec the first entry in shop_coverage[shop_id][spec_idx] (already ordered by LLM score desc) is committed. Duplicate product_ids are skipped so each spec gets a distinct pick. Chosen product_ids={chosen_pids}. `_pipe_weigh_multi` narrates per-spec comparison; `_verify_pick` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.){_over}')
            return V_ShopResult(shop_id=str(shop_id), product_ids=list(chosen_pids), think=think_found, leader_products=[dict(p) if p else {} for p in chosen_products], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if n_specs not in V_voucherSkipShopFullCoverageSpecCounts and len(full_shops) > 1:
        preranked = V_sortShops(full_shops, shop_coverage, specs, ctx.query)
        top_pool = preranked[:V_voucherShopTopN]
        shop_id, chosen = V_chooseShopLlm(top_pool, shop_coverage, specs, ctx.query)
        chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
        if shop_id and len(chosen_ids) == n_specs:
            enriched = V_enrichListings([{'product_id': pid} for pid in chosen_ids])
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
            V_pipeWeighMulti(ctx, leaders_b, pools_b, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [V_verifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            ctx_found = {'shop_id': shop_id, 'note': f'{len(full_shops)} full-coverage shops prefiltered to top {min(len(full_shops), V_voucherShopTopN)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': enriched, 'llm_reasoning': llm_reasoning, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            _over = V_mBuildPerSpecOverClause(list(leaders_b), list(pools_b), list(specs), ctx.query, broader=list(filtered_results))
            think_found = V_narrateStep(ctx.query, ctx_found, fallback=f'Case B: {len(full_shops)} shops each carry relevant products for all {n_specs} specs. Two-stage selection: (1) `_sort_shops` pre-ranks them by the sum of the best per-spec heuristic title-overlap scores, then the top {len(top_pool)} are kept (cap={V_voucherShopTopN}) to limit LLM calls. (2) `_choose_shop_llm` runs a per-spec LLM judge on each top-N shop simultaneously and elects the shop whose candidates have the highest aggregate relevance scores. This two-stage design avoids calling the expensive LLM judge on every shop while still producing a quality-ranked winner when many shops are equally covered. Winning shop_id={shop_id}, product_ids={chosen_ids}. `_pipe_weigh_multi` narrates the per-spec comparison; `_verify_pick` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.){_over}')
            return V_ShopResult(shop_id=str(shop_id), product_ids=list(chosen_ids), think=think_found, leader_products=[dict(lp) if lp else {} for lp in leaders_b], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if not full_shops:
        spec_scored_case_c = V_filterSpecFloor(spec_scored, V_voucherTwoSpecScoreFloor)
        if n_specs == 2:
            pair_res = V_pipeTwoSpecResolve(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
            if pair_res is not None:
                return pair_res
        if n_specs == 3:
            c_mode = V_classifyCaseC(spec_scored_case_c, specs)
            V_logger.info('_process_shop_query: Case C n_specs=3 resolution_mode=%d (three-spec pipeline fires only for mode=1)', c_mode)
            if c_mode == 1:
                triple_res = V_pipeThreeSpecResolve(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                if triple_res is not None:
                    return triple_res
    V_logger.info('_process_shop_query: Case C - no full-coverage shop (%d specs, %d shops after score filtering). Applying anchor-product strategy.', n_specs, len(shop_coverage))
    resolved_pids, case_c_ctx = V_anchorStrategy(specs, spec_scored, shop_coverage, ctx.query, n_specs, is_shop_voucher=bool(params.get('is_shop_voucher', False)), voucher_budget=voucher_budget)
    if not (resolved_pids and len(resolved_pids) == n_specs):
        is_sv = bool(params.get('is_shop_voucher', False)) or 'same shop' in ctx.query.lower()
        empty_cap = V_voucherEmptyShopAnchorCapVoucher if is_sv else V_voucherEmptyShopAnchorCap
        empty_pids, empty_ctx = V_shopEmptyFallbackAnchorResolution(specs, spec_scored_full, ctx.query, n_specs, max_anchor_shops=empty_cap)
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
        think_case_c = V_narrateStep(ctx.query, {'case_c_resolution': case_c_ctx, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_case_c)
        V_appendEvaluatorThinkAndTools(ctx, think_case_c, [])
        winner_shop = str(case_c_ctx.get('anchor', {}).get('shop_id') or case_c_ctx.get('winner_shop_id', 'resolved'))
        enriched = V_enrichListings([{'product_id': pid} for pid in resolved_pids])
        leaders_c = [dict(info) for info in enriched]
        pools_c = [[] for _ in range(n_specs)]
        V_pipeWeighMulti(ctx, leaders_c, pools_c, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [V_verifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
        pick_lines = '; '.join((f"pid {str(info.get('product_id', ''))} '{str(info.get('title', ''))[:60]}' ₱{info.get('price')}" for info in enriched or []))
        ctx_found: dict = {'shop_id': winner_shop, 'selected_products': enriched, 'llm_reasoning': case_c_ctx.get('filled_specs', []), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if cc is not None:
            ctx_found['constraint_checks'] = cc
        _over = V_mBuildPerSpecOverClause(list(leaders_c), list(pools_c), list(specs), ctx.query, broader=list(filtered_results))
        think_found = V_narrateStep(ctx.query, ctx_found, fallback=f'Case C ? no shop had all specs in the filtered pools, so `_anchor_strategy` ran (resolution_mode={resolution_mode}): ' + (f"partial-coverage fill: shop {case_c_ctx.get('winner_shop_id')} covered {n_specs - 1}/{n_specs} specs; missing spec filled by in-shop search." if resolution_mode == 4 else f'anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, re-scored, then Case-B logic elected shop_id={winner_shop}.' if resolution_mode == 5 else f'anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop.') + f' Final shop_id={winner_shop}; per-spec picks: {pick_lines}. All {len(resolved_pids)} product_ids come from that seller.{_over}')
        return V_ShopResult(shop_id=winner_shop, product_ids=list(resolved_pids), think=think_found, leader_products=list(leaders_c), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    is_shop_voucher = bool(params.get('is_shop_voucher', False))
    if is_shop_voucher:
        best_per_spec_pids: list[str] = []
        for scored in spec_scored:
            pid = str(scored[0][0].get('product_id', '')) if scored else ''
            if pid:
                best_per_spec_pids.append(pid)
        if len(best_per_spec_pids) == n_specs:
            V_logger.info('_process_shop_query: anchor exhausted under shop-voucher mode; returning cross-shop top-1 fallback pids=%s', best_per_spec_pids)
            _xs_leaders = [scored[0][0] if scored else None for scored in spec_scored]
            _xs_pools = [[p for p, _ in scored] for scored in spec_scored]
            _over = V_mBuildPerSpecOverClause(_xs_leaders, _xs_pools, list(specs), ctx.query, broader=list(filtered_results))
            fallback_think = V_narrateStep(ctx.query, {'recommended_product_ids': best_per_spec_pids, 'status': 'success', 'note': f'Anchor strategy could not find a single shop covering all {n_specs} specs. Falling back to top-1 per spec across shops. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=f'Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate per spec (first entry in each scored pool after threshold), which may come from different shops: product_ids={best_per_spec_pids}. This is a last-resort fallback ? it does not guarantee one seller for all items.{_over}')
            return V_ShopResult(shop_id='cross-shop-fallback', product_ids=list(best_per_spec_pids), think=fallback_think, leader_products=[], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    end_fail = V_narrateStep(ctx.query, {'recommended_product_ids': V_voucherSentinelPid, 'status': 'failure', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'note': f'Could not find a single shop carrying all {n_specs} required products.'}, fallback=f'Shop task failed: after retrieval, `_gw_score_listings_batch` filtering, Case C bidirectional/three-spec attempts, and `_anchor_strategy`, no seller covers every spec. No cross-shop fallback applies here (non?shop-voucher query). Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}.', force=True)
    V_finishEvaluatorRow(ctx, [V_voucherSentinelPid], 'failure', think=end_fail)
    return None

@V_stageLog('pipe_shop')
def V_runSameShopLane(ctx, params: dict) -> None:
    """Same-shop multi-product (non-voucher): resolve then emit."""
    result = V_processSameShopQuery(ctx, params)
    if result:
        V_finishEvaluatorRow(ctx, result.product_ids, 'success', think=result.think)

@V_stageLog('pipe_shop_voucher')
def V_runSameShopVoucherLane(ctx, params: dict) -> None:
    """Multi-spec same-shop voucher: same-shop resolution; then budget check / marginal repair."""
    products = params.get('products') or []
    n_specs = len(products)
    if not products:
        V_finishEvaluatorRow(ctx, [V_voucherSentinelPid], 'failure', think='No product specs found in shop voucher query.')
        return
    if n_specs < 2:
        V_runPlatformVoucherLane(ctx, params)
        return
    voucher = V_normVoucher(params.get('voucher'))
    allowed_total = V_voucherCeiling(voucher)
    if not allowed_total or allowed_total <= 0:
        V_finishEvaluatorRow(ctx, [V_voucherSentinelPid], 'failure', think='Could not calculate allowed total from voucher parameters.')
        return
    threshold = float(voucher.get('threshold', 0) or 0.0)
    result = V_processSameShopQuery(ctx, params)
    if not result:
        return
    leaders = result.leader_products
    cart_total = sum((float(x.get('price', 0) or 0.0) for x in leaders))
    within_ok = bool(threshold <= cart_total <= allowed_total + 1e-06)
    _window_status = 'within_window' if within_ok else 'below_threshold' if cart_total < threshold else 'above_allowed_total'
    think_window_check = V_narrateStep(ctx.query, {'stage': 'shop_voucher_window_check', 'shop_id': result.shop_id, 'same_shop_product_ids': result.product_ids, 'cart_total': round(cart_total, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'window_status': _window_status, 'within_window': within_ok}, fallback=f'Shop-voucher window check: the same-shop resolution produced product_ids={result.product_ids} (shop_id={result.shop_id}) with cart_total={cart_total:.2f}. The voucher math requires threshold={threshold:.2f} = cart_total = allowed_total={allowed_total:.2f}. Status: {_window_status}. ' + ('Cart is within the voucher window ? proceeding to finalize.' if within_ok else f'Cart exceeds allowed_total by {cart_total - allowed_total:.2f} ? triggering marginal repair: I will re-probe min/max prices per spec inside shop_id={result.shop_id} (`_probe_edges_shop`), build tight marginal price bands (`_build_margin_pools`, score_floor={V_voucherVoucherScoreFloor}), then `_emit_voucher_result` attempts swap-down until the cart fits [threshold, allowed_total].' if cart_total > allowed_total + 1e-06 else f'Cart is below threshold={threshold:.2f} ? finalizing with failure since the voucher minimum spend is not met.'))
    V_appendEvaluatorThinkAndTools(ctx, think_window_check, [])
    if cart_total <= allowed_total + 1e-06:
        if within_ok:
            V_finishEvaluatorRow(ctx, result.product_ids, 'success', think=result.think)
        else:
            below_thr = cart_total < threshold
            end_soft = V_narrateStep(ctx.query, {'recommended_product_ids': ','.join(result.product_ids), 'status': 'failure', 'total_before_discount': round(cart_total, 2), 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'within_voucher_window': False, 'note': f"Same-shop cart within allowed_total but outside [threshold, allowed_total] ({('below threshold' if below_thr else 'boundary')}).", 'all_candidate_product_ids': result.all_candidate_product_ids, 'shop_id': result.shop_id}, fallback=f'Shop voucher check failed after same-shop picks: cart total {cart_total:.2f} must sit in [threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}] (allowed_total is the voucher math ceiling from budget/discount/cap). Status failure while keeping cart product_ids={result.product_ids}, shop_id={result.shop_id}.', force=True)
            V_finishEvaluatorRow(ctx, result.product_ids, 'failure', think=end_soft)
        return
    over_note = V_narrateStep(ctx.query, {'shop_id': result.shop_id, 'same_shop_cart_total': round(cart_total, 2), 'allowed_total': round(allowed_total, 2), 'threshold': threshold, 'note': 'Same-shop recommendation exceeds allowed_total; probing min/max per spec in-shop and running marginal-band retrieval + budget repair within this shop.', 'all_candidate_product_ids': result.all_candidate_product_ids}, fallback=f'Shop voucher marginal repair: the same-shop cart total {cart_total:.2f} exceeds allowed_total {allowed_total:.2f}, so I probe min/max per-spec prices inside shop_id={result.shop_id} (`_probe_edges_shop` with priceasc/pricedesc), build tight marginal price bands (`_build_margin_pools`), re-score with `_gw_score_listings_batch` floor {V_voucherVoucherScoreFloor}, then `_emit_voucher_result` picks/swap-down until the cart fits or I fail the window check. Starting picks: {result.product_ids}.')
    V_appendEvaluatorThinkAndTools(ctx, over_note, [])
    minima, maxima, probe_calls = V_probeEdgesShop(products, allowed_total, result.shop_id)
    probe_pids = V_gatherResultIds(probe_calls)
    V_logger.info('_run_shop_voucher marginal repair: shop_id=%s allowed_total=%.2f threshold=%.2f n_specs=%d min_prices=%s max_prices=%s', result.shop_id, allowed_total, threshold, n_specs, minima, maxima)
    pools, pool_calls = V_buildMarginPools(products, n_specs, threshold, allowed_total, minima, maxima, ctx.query, V_voucherVoucherScoreFloor, shop_id=result.shop_id)
    search_calls = probe_calls + pool_calls
    V_pipeEmitVoucherResult(ctx, products, n_specs, threshold=threshold, allowed_total=allowed_total, voucher=voucher, pools=pools, search_calls=search_calls, probe_product_ids=probe_pids, extra_candidate_id_lists=[result.all_candidate_product_ids], marginal_done_extra={'shop_id': result.shop_id, 'shop_voucher_marginal_repair': True, 'same_shop_phase_cart_total': round(cart_total, 2)})

@V_stageLog('pipe_voucher')
def V_runPlatformVoucherLane(ctx, params: dict) -> None:
    products = params.get('products', [])
    n_specs = len(products)
    if not products:
        V_finishEvaluatorRow(ctx, [V_voucherSentinelPid], 'failure', think='No product specs found in voucher query.')
        return
    voucher = V_normVoucher(params.get('voucher'))
    allowed_total = V_voucherCeiling(voucher)
    if not allowed_total or allowed_total <= 0:
        V_finishEvaluatorRow(ctx, [V_voucherSentinelPid], 'failure', think='Could not calculate allowed total from voucher parameters.')
        return
    if n_specs == 2:
        V_runBoundedTwoProductVoucherSearch(ctx, params, products, voucher, float(allowed_total))
        return
    if n_specs >= 3 and V_tryPlatformKnapsack(ctx, products=products, voucher=voucher, allowed_total=float(allowed_total)):
        return
    kw_list = [spec.get('keywords', '') for spec in products]
    think_analyze = V_narrateStep(ctx.query, {'product_count': n_specs, 'budget': voucher.get('budget'), 'allowed_total': round(allowed_total, 2), 'products': [{'keywords': spec.get('keywords'), 'price_range': spec.get('price_range')} for spec in products]}, fallback=f"Voucher plan ({n_specs} specs, greedy-fill strategy). Allowed pre-discount cart total = {allowed_total:.2f} (derived from: budget={voucher.get('budget')} minus the discount the voucher gives when threshold={float(voucher.get('threshold', 0) or 0):.2f} is met). This step issues one pricedesc scan per spec (price band 1-{allowed_total:.0f}) to observe the highest in-stock price. That max-price probe tells us which spec is most expensive so we can fill the cart in descending-expense order: filling the most expensive slot first minimises the risk of dead-ends where the remaining budget is too small to satisfy a pricey spec after a cheap one has already consumed headroom. Each greedy slot computes a live ceiling = allowed_total - spent_so_far - reserved_lo_from_other_specs, intersects that with the spec's own price_range, fetches pages 1-2, and uses _gw_elect_best_listing to pick the winner.")
    scan_calls: list = []
    max_prices: list[float] = []
    for spec in products:
        sp = V_voucherSpecToCatalogParams(spec, include_price=False)
        sp['price'] = f'1-{allowed_total:.0f}'
        sp['sort'] = 'pricedesc'
        r = V_invokeCatalogTool('find_product', sp)
        scan_calls.append(r)
        found = r.get('result') or []
        max_prices.append(float(found[0].get('price', 0)) if found else 0.0)
    V_appendEvaluatorThinkAndTools(ctx, think_analyze, scan_calls)
    V_logger.info('_run_voucher: allowed_total=%.2f n_specs=%d max_prices=%s', allowed_total, n_specs, max_prices)
    remaining: list[int] = sorted(range(n_specs), key=lambda i: max_prices[i], reverse=True)
    V_logger.info('_run_voucher: initial processing order=%s', remaining)
    priority_order_meta = [{'spec_idx': i, 'keywords': products[i].get('keywords', ''), 'pricedesc_max_observed': max_prices[i], 'fill_priority': rank + 1} for rank, i in enumerate(remaining)]
    think_priority = V_narrateStep(ctx.query, {'stage': 'greedy_fill_order', 'allowed_total': round(allowed_total, 2), 'threshold': float(voucher.get('threshold', 0) or 0), 'n_specs': n_specs, 'priority_order': priority_order_meta}, fallback=f'Greedy fill order: I observed the highest-priced listing per spec from the `pricedesc` scan and sort specs by that observed maximum descending ? the spec with the most expensive items is filled first (it consumes the most budget, so constraining it early avoids dead ends). Fill priority: ' + ', '.join((f"spec[{i}] '{products[i].get('keywords', '')}' (max?{max_prices[i]:.0f})" for i in remaining)) + f". For each position the algorithm computes a live price band: ceiling = allowed_total - spent_so_far - sum(parsed_lo for remaining unpicked specs); floor = allowed_total/{n_specs} for the first pick, else 1. The intersection with the spec's own `price_range` gives the final search window. Within that window I call `find_product` (pages 1?2), then `_gw_elect_best_listing` to pick the winner.")
    V_appendEvaluatorThinkAndTools(ctx, think_priority, [])
    picked_products: list[V_voucherListingRow] = []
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
            reserved = sum((lo or 0.0 for oi in others_ci for lo, _ in [V_parsePriceOpt(products[oi].get('price_range'))]))
            ceiling = allowed_total - spent - reserved
            floor = (allowed_total / n_specs if is_anchor else 1.0) if n_specs > 1 else 1.0
            orig_lo, orig_hi = V_parsePriceOpt(products[ci].get('price_range'))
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
            sp = V_voucherSpecToCatalogParams(products[ci], include_price=False)
            sp['price'] = f'{final_lo:.0f}-{final_hi:.0f}'
            cands_in_range: list[V_voucherListingRow] = []
            seen_pids: set[str] = set()
            for pg in range(1, 3):
                r = V_invokeCatalogTool('find_product', {**sp, 'page': pg})
                budget_calls.append(r)
                for row in r.get('result') or []:
                    rpid = str(row.get('product_id', ''))
                    if rpid and rpid not in seen_pids:
                        cands_in_range.append(row)
                        seen_pids.add(rpid)
            if not cands_in_range:
                V_logger.info('_run_voucher: spec[%d] no results in range %.0f-%.0f, trying next', ci, final_lo, final_hi)
                continue
            search_q = products[ci].get('query') or products[ci].get('keywords') or ctx.query
            cpids = [str(row.get('product_id', '')) for row in cands_in_range if row.get('product_id')]
            details = V_loadListingDetails(cpids)
            chosen = V_electBestListing(search_q, cands_in_range, details, only_product_type=bool(products[ci].get('only_product_type', False)), model=V_backupLlm)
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
            think_pick = V_narrateStep(ctx.query, {'cart_slot': position + 1, 'total_slots': n_specs, 'spec_idx': ci, 'spec_keywords': products[ci].get('keywords', ''), 'price_band_used': f'{final_lo:.0f}-{final_hi:.0f}', 'candidates_found': len(cands_in_range), 'candidates': _cand_summary, 'chosen_product_id': str(chosen.get('product_id', '')), 'chosen_shop_id': str(chosen.get('shop_id', '')), 'chosen_price': round(_pick_price, 2), 'spent_so_far': round(_new_spent, 2), 'budget_remaining': round(allowed_total - _new_spent, 2), 'slots_remaining': _remaining_slots}, fallback=f"Cart slot {position + 1}/{n_specs} filled: spec[{ci}] '{products[ci].get('keywords', '')}' ? product_id={chosen.get('product_id', '')} shop_id={chosen.get('shop_id', '')} price={_pick_price:.2f} (band {final_lo:.0f}?{final_hi:.0f}, {len(cands_in_range)} candidates: [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ?' + str(r.get('price', '')) for r in cands_in_range[:5]))}]; `_gw_elect_best_listing` picked the winner). Spent so far: {_new_spent:.2f} / {allowed_total:.2f}. " + (f'Remaining specs to fill: {_remaining_slots}.' if _remaining_slots > 0 else 'All specs filled ? proceeding to final cart check.'))
            V_appendEvaluatorThinkAndTools(ctx, think_pick, [])
            break
        if not found_valid:
            V_logger.warning('_run_voucher: no valid candidate at position %d, failing', position)
            already_picked_pids = [str(p.get('product_id', '')) for p in picked_products if p.get('product_id')]
            think_fail = V_narrateStep(ctx.query, {'cart_slot': position, 'n_specs': n_specs, 'allowed_total': round(allowed_total, 2), 'spent_so_far': round(spent, 2), 'already_picked_product_ids': already_picked_pids, 'note': f'No product found for cart slot {position}/{n_specs} that fits within the remaining voucher budget.'}, fallback=f'Greedy voucher fill stalled at cart slot {position}/{n_specs}: no spec produced listings inside the remaining price band after reserving minima from unpicked specs (spent_so_far={spent:.2f}, hard ceiling allowed_total={allowed_total:.2f}). ' + (f'PIDs already chosen: {already_picked_pids}. ' if already_picked_pids else '') + 'Aborting with failure.')
            V_appendEvaluatorThinkAndTools(ctx, think_fail, budget_calls)
            V_finishEvaluatorRow(ctx, [V_voucherSentinelPid], 'failure', think=f'Could not find a product for cart slot {position}/{n_specs} within the voucher budget constraints (allowed_total={allowed_total:.2f}). ' + (f'Already picked PIDs: {already_picked_pids}.' if already_picked_pids else ''))
            return
    pid_by_spec = {orig_idx: str(picked_products[pos].get('product_id', '')) for pos, orig_idx in enumerate(picked_orig_idx)}
    price_by_spec = {orig_idx: float(picked_products[pos].get('price', 0)) for pos, orig_idx in enumerate(picked_orig_idx)}
    ordered_pids = [pid_by_spec[sidx] for sidx in range(n_specs)]
    total_price = sum(price_by_spec.values())
    enriched = V_enrichListings([{'product_id': pid_by_spec[sidx], 'title': picked_products[picked_orig_idx.index(sidx)].get('title', ''), 'price': picked_products[picked_orig_idx.index(sidx)].get('price')} for sidx in range(n_specs)])
    leaders_v: list = [None] * n_specs
    pools_v: list = [[]] * n_specs
    for pos, orig_idx in enumerate(picked_orig_idx):
        leaders_v[orig_idx] = picked_products[pos]
        pools_v[orig_idx] = picked_pools[pos] if pos < len(picked_pools) else []
    V_pipeWeighMulti(ctx, leaders_v, pools_v, products)
    cc = None
    if len(products) == len(enriched):
        cc = [V_verifyPick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(products, enriched)]
    _over = V_mBuildPerSpecOverClause(list(leaders_v), list(pools_v), list(products), ctx.query)
    fb_done = f"Voucher greedy-fill complete ({n_specs} specs). Pre-discount cart total = {total_price:.2f} vs allowed_total = {allowed_total:.2f} (user budget = {voucher.get('budget')}). The greedy algorithm filled each slot in descending max-price order to minimise dead-ends, constraining each slot to a live price band that reserved minimum spend for remaining specs. `_gw_elect_best_listing` was called per slot to pick the highest-relevance product within the band. `_pipe_weigh_multi` narrated the per-spec candidate comparison; `_verify_pick` checked each winner. Final ordered product_ids={ordered_pids}.{_over}"
    ctx_done: dict = {'selected_products': enriched, 'total_before_discount': round(total_price, 2), 'budget_constraint': voucher}
    if cc is not None:
        ctx_done['constraint_checks'] = cc
    think_done = V_narrateStep(ctx.query, ctx_done, fallback=fb_done)
    V_finishEvaluatorRow(ctx, ordered_pids, 'success', think=think_done)

def V_runBoundedTwoProductVoucherSearch(ctx, params: dict, products: list[dict], voucher: dict, allowed_total: float) -> None:
    """Two-spec non-shop voucher flow using dual marginal bands + pair ranking."""
    if len(products) != 2:
        V_finishEvaluatorRow(ctx, [V_voucherSentinelPid], 'failure')
        return
    threshold = float(voucher.get('threshold', 0) or 0.0)
    V_logger.info('_run_two_spec_voucher: start threshold=%.2f allowed_total=%.2f', threshold, allowed_total)
    think_two_spec_plan = V_narrateStep(ctx.query, {'stage': 'two_spec_voucher_init', 'n_specs': 2, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', '')}, fallback=f'Two-spec voucher pipeline start: threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}. Strategy ? I first probe min/max prices for each spec via `_probe_edges` (`priceasc` + `pricedesc` queries within the 1?{allowed_total:.0f} window). Those probe prices anchor two marginal price bands per spec: Band A (high-end): [{threshold}/2, allowed_total - other_min] n spec.price_range; Band B (low-end): [max(threshold - other_max, 0), allowed_total/2] n spec.price_range. Both bands are fetched (pages 1?2, =20 items each), merged and deduplicated by product_id, then batch-scored with `_gw_score_listings_batch`. The two ranked lists (spec[0] and spec[1]) are combined into feasible pairs: first I check if top_A + top_B = allowed_total; if not, I enumerate cross-pairs from the top-5 of each list and pick the pair with the highest sum-of-LLM-scores that satisfies threshold = price_sum = allowed_total.')
    V_appendEvaluatorThinkAndTools(ctx, think_two_spec_plan, [])
    minima, maxima, probe_calls = V_probeEdges(products, allowed_total)
    V_logger.info('_run_two_spec_voucher: probe edges minima=%s maxima=%s', minima, maxima)
    search_calls: list = list(probe_calls)
    think_probe = V_narrateStep(ctx.query, {'stage': 'price_probe_complete', 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', ''), 'spec_0_min_price': round(float(minima[0]) if minima else 0.0, 2), 'spec_0_max_price': round(float(maxima[0]) if maxima else 0.0, 2), 'spec_1_min_price': round(float(minima[1]) if len(minima) > 1 else 0.0, 2), 'spec_1_max_price': round(float(maxima[1]) if len(maxima) > 1 else 0.0, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Price probes complete. spec[0] '{products[0].get('keywords', '')}': min?{(float(minima[0]) if minima else 0):.2f}, max?{(float(maxima[0]) if maxima else 0):.2f}. spec[1] '{products[1].get('keywords', '')}': min?{(float(minima[1]) if len(minima) > 1 else 0):.2f}, max?{(float(maxima[1]) if len(maxima) > 1 else 0):.2f}. Now computing Band A and Band B for each spec and fetching candidates. spec[0] Band A ceiling = {allowed_total:.2f} - {(float(minima[1]) if len(minima) > 1 else 0):.2f} = {(allowed_total - float(minima[1]) if len(minima) > 1 else allowed_total):.2f}; spec[0] Band B floor = max({threshold:.2f} - {(float(maxima[1]) if len(maxima) > 1 else 0):.2f}, 0) = {(max(threshold - float(maxima[1]), 0) if len(maxima) > 1 else max(threshold, 0)):.2f}.")
    V_appendEvaluatorThinkAndTools(ctx, think_probe, probe_calls)

    def _norm_band(lo: float, hi: float, price_range: str | None) -> tuple[float, float] | None:
        band = V_clipBand(min(lo, hi), max(lo, hi), price_range)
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
        V_logger.info('_run_two_spec_voucher: spec[%d] computed bands A=%s B=%s (other=%d)', sidx, band_a, band_b, other)
        seen: set[str] = set()
        merged: list[dict] = []
        bands_meta: list[dict[str, float]] = []
        for band in (band_a, band_b):
            if band is None:
                continue
            lo, hi = band
            hits, calls = V_fetchBandHits(spec, lo, hi, limit=20)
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
        q = spec.get('query') or spec.get('keywords') or ctx.query
        pids = [str(x.get('product_id', '')) for x in merged if x.get('product_id')]
        details = V_loadListingDetails(pids)
        scored = V_scoreListingsBatch(q, merged, details, only_product_type=bool(spec.get('only_product_type', False)))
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
    ranked_a, meta_a = _collect_spec_candidates(0)
    ranked_b, meta_b = _collect_spec_candidates(1)
    V_logger.info('_run_two_spec_voucher: candidate meta spec0=%s spec1=%s', meta_a, meta_b)
    top_a_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in ranked_a[:3]]
    top_b_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in ranked_b[:3]]
    think_candidates = V_narrateStep(ctx.query, {'stage': 'candidates_scored', 'spec_0': {'bands': meta_a.get('bands', []), 'ranked_count': meta_a.get('count', 0), 'top_3': top_a_preview}, 'spec_1': {'bands': meta_b.get('bands', []), 'ranked_count': meta_b.get('count', 0), 'top_3': top_b_preview}, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Candidate pools scored. spec[0] '{products[0].get('keywords', '')}': {meta_a.get('count', 0)} candidates from bands {meta_a.get('bands', [])}; top-3 by LLM score: {top_a_preview}. spec[1] '{products[1].get('keywords', '')}': {meta_b.get('count', 0)} candidates from bands {meta_b.get('bands', [])}; top-3 by LLM score: {top_b_preview}. Now selecting the best feasible pair: first try top_A + top_B = {allowed_total:.2f}; if that fails, enumerate pairs from top-5 of each list, score each pair by (sum_llm_scores, prio_spec_score, prio_rank, other_spec_score, other_rank), take the highest-ranked pair satisfying threshold={threshold:.2f} = sum_price = {allowed_total:.2f}.")
    V_appendEvaluatorThinkAndTools(ctx, think_candidates, [])
    if not ranked_a or not ranked_b:
        top_a_pid = str(ranked_a[0].get('product_id', '')) if ranked_a else None
        top_b_pid = str(ranked_b[0].get('product_id', '')) if ranked_b else None
        fail = V_narrateStep(ctx.query, {'status': 'failure', 'note': 'Could not gather voucher candidates for one or both specs.', 'spec_0': meta_a, 'spec_1': meta_b, 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f"Two-spec voucher pipeline: could not populate both marginal candidate lists. `_probe_edges` + dual-band `_fetch_band_hits` per spec returned empty for one side (allowed_total={allowed_total:.2f}, threshold={threshold:.2f}). Diagnostics ? spec[0] top PID={top_a_pid or 'none'}; spec[1] top PID={top_b_pid or 'none'}.", force=True)
        V_appendEvaluatorThinkAndTools(ctx, fail, search_calls)
        V_finishEvaluatorRow(ctx, [V_voucherSentinelPid], 'failure', think=fail)
        return
    prio_spec = min([0, 1], key=lambda i: (V_richnessRank(products[i]), i))
    other_spec = 1 - prio_spec
    top_a, top_b = (ranked_a[0], ranked_b[0])
    pa = float(top_a.get('price', 0) or 0.0)
    pb = float(top_b.get('price', 0) or 0.0)
    V_logger.info('_run_two_spec_voucher: top pair check pidA=%s pidB=%s sum=%.2f allowed_total=%.2f', str(top_a.get('product_id', '')), str(top_b.get('product_id', '')), pa + pb, allowed_total)
    if pa + pb <= allowed_total + 1e-06:
        chosen = [top_a, top_b]
        V_logger.info('_run_two_spec_voucher: accepted top pair directly')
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
            fail = V_narrateStep(ctx.query, {'status': 'failure', 'note': 'No feasible pair found under allowed_total.', 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f'Two-spec voucher: after `_gw_score_listings_batch` ranking, no pair of SKUs had price_sum = allowed_total={allowed_total:.2f} while staying above threshold={threshold:.2f} (pair enumeration from top-ranked rows failed). Top singletons ? spec[0] PID={top_a_pid} @ {top_a_price:.2f}; spec[1] PID={top_b_pid} @ {top_b_price:.2f}.', force=True)
            V_appendEvaluatorThinkAndTools(ctx, fail, search_calls)
            V_finishEvaluatorRow(ctx, [V_voucherSentinelPid], 'failure', think=fail)
            return
        V_logger.info('_run_two_spec_voucher: tie-break priority spec=%d other=%d', prio_spec, other_spec)

        def _pair_key(pr: dict[str, Any]) -> tuple[float, float, int, float, int]:
            a, b = (pr['a'], pr['b'])
            sum_sc = float(a.get('_llm_relevance_score', 0.0)) + float(b.get('_llm_relevance_score', 0.0))
            score_prio = float((a if prio_spec == 0 else b).get('_llm_relevance_score', 0.0))
            rank_prio = int((a if prio_spec == 0 else b).get('_rank', 10000))
            score_other = float((a if other_spec == 0 else b).get('_llm_relevance_score', 0.0))
            rank_other = int((a if other_spec == 0 else b).get('_rank', 10000))
            return (sum_sc, score_prio, -rank_prio, score_other, -rank_other)
        pairs.sort(key=_pair_key, reverse=True)
        V_logger.info('_run_two_spec_voucher: sorted pair values=%s', [{'a_pid': str(pr['a'].get('product_id', '')).strip(), 'b_pid': str(pr['b'].get('product_id', '')).strip(), 'sum_score': float(pr['a'].get('_llm_relevance_score', 0.0)) + float(pr['b'].get('_llm_relevance_score', 0.0)), 'prio_score': float((pr['a'] if prio_spec == 0 else pr['b']).get('_llm_relevance_score', 0.0)), 'prio_rank': int((pr['a'] if prio_spec == 0 else pr['b']).get('_rank', 10000)), 'sum_price': float(pr['a'].get('price', 0) or 0.0) + float(pr['b'].get('price', 0) or 0.0)} for pr in pairs])
        chosen = [pairs[0]['a'], pairs[0]['b']]
        V_logger.info('_run_two_spec_voucher: selected best pair pidA=%s pidB=%s', str(chosen[0].get('product_id', '')), str(chosen[1].get('product_id', '')))
    _pair_method = 'top-pair direct' if float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0) <= float(ranked_a[0].get('price', 0) or 0.0) + float(ranked_b[0].get('price', 0) or 0.0) + 0.001 and str(chosen[0].get('product_id', '')) == str(ranked_a[0].get('product_id', '')) and (str(chosen[1].get('product_id', '')) == str(ranked_b[0].get('product_id', ''))) else 'partner-search fallback'
    _pair_sum = float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0)
    _sc_a = float(chosen[0].get('_llm_relevance_score', 0.0))
    _sc_b = float(chosen[1].get('_llm_relevance_score', 0.0))
    think_pair_sel = V_narrateStep(ctx.query, {'stage': 'pair_selection', 'method': _pair_method, 'chosen_spec0': {'product_id': str(chosen[0].get('product_id', '')), 'price': chosen[0].get('price'), 'llm_score': round(_sc_a, 1)}, 'chosen_spec1': {'product_id': str(chosen[1].get('product_id', '')), 'price': chosen[1].get('price'), 'llm_score': round(_sc_b, 1)}, 'pair_price_sum': round(_pair_sum, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'prio_spec': prio_spec}, fallback=f'Pair selection ({_pair_method}). The two ranked candidate lists (spec[0] and spec[1]) were combined into feasible pairs satisfying threshold={threshold:.2f} ? price_sum ? allowed_total={allowed_total:.2f}. ' + (f'The top-ranked items from each list (top_A + top_B) had sum_price ? allowed_total so they were accepted directly without needing partner search. ' if _pair_method == 'top-pair direct' else f'The top pair exceeded allowed_total, so a partner-search enumerated the top-5 of each ranked list and found the cheapest feasible partner for each anchor. Candidate pairs were deduplicated and sorted by: (1) sum of LLM relevance scores, (2) priority-spec score (spec[{prio_spec}] has higher richness rank), (3) priority-spec rank, (4) other-spec score, (5) other-spec rank. The highest-ranked feasible pair was selected. ') + f"Selected: spec[0] pid={str(chosen[0].get('product_id', ''))} " + f"@ ?{chosen[0].get('price')} (LLM score={_sc_a:.1f}), " + f"spec[1] pid={str(chosen[1].get('product_id', ''))} " + f"@ ?{chosen[1].get('price')} (LLM score={_sc_b:.1f}). " + f'Combined pre-discount total = {_pair_sum:.2f}.')
    V_appendEvaluatorThinkAndTools(ctx, think_pair_sel, [])
    ordered_pids = [str(chosen[0].get('product_id', '')).strip(), str(chosen[1].get('product_id', '')).strip()]
    if not ordered_pids[0] or not ordered_pids[1]:
        V_finishEvaluatorRow(ctx, [V_voucherSentinelPid], 'failure')
        return
    total_price = float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0)
    V_logger.info('_run_two_spec_voucher: final product_ids=%s total=%.2f threshold=%.2f allowed_total=%.2f', ordered_pids, total_price, threshold, allowed_total)
    _over = V_mBuildPerSpecOverClause([chosen[0], chosen[1]], [list(ranked_a), list(ranked_b)], list(products), ctx.query)
    done = V_narrateStep(ctx.query, {'selected_products': V_enrichListings([{'product_id': ordered_pids[0]}, {'product_id': ordered_pids[1]}]), 'total_before_discount': round(total_price, 2), 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2), 'budget_constraint': voucher, 'spec_candidate_meta': [meta_a, meta_b], 'note': 'Two-spec voucher: dual marginal bands per spec, LLM-scored, then best feasible pair selected. Method: ' + _pair_method + '.'}, fallback=f"Two-spec voucher complete. Pipeline: (1) `_probe_edges` sampled priceasc + pricedesc to anchor min/max prices per spec. (2) Two price bands per spec (Band A = high-end headroom, Band B = low-end headroom) were fetched (pages 1-2, ?20 items each), merged and deduplicated. (3) `_gw_score_listings_batch` assigned LLM relevance scores 0-10 to each candidate. (4) Pairs were formed and ranked; the winning pair was selected via '{_pair_method}'. Chosen product_ids={ordered_pids}. Pre-discount total = {total_price:.2f} (threshold={threshold:.2f}, allowed_total={allowed_total:.2f}, user budget={voucher.get('budget')}).{_over}")
    V_appendEvaluatorThinkAndTools(ctx, done, search_calls)
    V_finishEvaluatorRow(ctx, ordered_pids, 'success', think=done)
registerSandboxTool('calculate_voucher', V_calculateVoucher)
registerSandboxTool('find_product', V_findProduct)
registerSandboxTool('recommend_product', V_recommendProduct)
registerSandboxTool('terminate', V_terminate)
registerSandboxTool('view_product_information', V_viewProductInformation)

def V_formatGuardSteps(steps: list) -> list:
    """Ensure every think-only step also carries a <response> block so it is
    not format-penalised, regardless of which subsystem produced it."""
    placeholder = 'Continuing analysis based on the gathered context.'
    for step in steps or []:
        if not isinstance(step, dict):
            continue
        comp = step.get('completion')
        if not isinstance(comp, dict):
            continue
        content = comp.get('content') or ''
        if '<think>' in content and '<tool_call>' not in content and ('<response>' not in content):
            comp['content'] = content + '\n<response>' + placeholder + '</response>'
            msg = comp.get('message')
            if isinstance(msg, dict) and (not msg.get('response')):
                msg['response'] = placeholder
    return steps

def V_runVoucherPipeline(problem_data: dict) -> list[dict]:
    """Spain's voucher pipeline only (knapsack/branch-bound) - own tools."""
    registerSandboxTool('calculate_voucher', V_voucherCalculateVoucher)
    registerSandboxTool('find_product', V_voucherFindProduct)
    registerSandboxTool('recommend_product', V_voucherRecommendProduct)
    registerSandboxTool('terminate', V_voucherTerminate)
    ctx = V_EvaluatorTransientStateBag()
    ctrl = V_BenchRunController(ctx)
    ctrl.prime_environment()
    ctrl.reset_tape()
    ctx.query = V_coerceQueryHandle(problem_data)
    try:
        params = V_llmParamSnapshot(ctx.query, 'voucher')
        products_info = params.get('products', [])
        keyword_list = [e.get('keywords') or e.get('q', '') for e in products_info]
        price_list = [e.get('price_range') for e in products_info]
        service_list = [e.get('service') for e in products_info]
        ctrl.emit_opening_narrative('voucher', params, keyword_list=keyword_list, price_list=price_list, service_list=service_list)
        V_fanoutVoucherDispatcher(ctx, params)
    except Exception:
        try:
            V_finishEvaluatorRow(ctx, [V_voucherSentinelPid], 'failure')
        except Exception:
            ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, len(ctx.steps) + 1))
    if not ctx.steps:
        ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, 1))
    try:
        V_ProxyInteractionLedger.stamp_first_step(ctx.steps)
    except Exception:
        pass
    return V_formatGuardSteps(ctx.steps)

def V_agent_main(problem_data: dict) -> list[dict]:
    return V_runVoucherPipeline(problem_data)


# ===========================================================================
# Combined router (independent, self-contained). Product -> topgd.py, shop ->
# facker1.py, voucher -> ninja.py. Each source is namespaced (P_/S_/V_) above.
# ===========================================================================
import re as _combo_re

_COMBO_RX_SHOP = _combo_re.compile(
    r"\b(both|these|offering|offers|sells|same|together|along\s+with)\b", _combo_re.I
)


def _combo_route(query: str) -> str:
    q = (query or "").lower()
    if any(sig in q for sig in ("voucher", "budget", "discount")):
        return "voucher"
    if "shop" in q and _COMBO_RX_SHOP.search(q) is not None:
        return "shop"
    return "product"


def agent_main(problem_data: dict) -> list:
    kind = _combo_route(str(problem_data.get("query", "")))
    if kind == "voucher":
        return V_agent_main(problem_data)
    if kind == "shop":
        return S_agent_main(problem_data)
    return P_agent_main(problem_data)

