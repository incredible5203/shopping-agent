from __future__ import annotations

import json
import re
import time
import threading
import types
import dataclasses
from dataclasses import dataclass, field, fields
from collections import defaultdict
from collections.abc import Sequence
from functools import wraps
from os import getenv
from typing import Any, Callable, ClassVar, NamedTuple, NamedTuple as _NamedTuple, TypeVar
from urllib.parse import quote_plus
from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import create_dialogue_step, execute_tool_call, register_tool

def P_p_log_agent_flow(phase: str, message: str, **details: Any) -> None:
    pass
P_p_CatalogListingDict = dict[str, Any]
P_p__CHUTES_INFERENCE_MODELS: dict[str, Any] = {'PRODUCT_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.2-TEE', 'VOUCHER_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.2-TEE', 'SHOP_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.2-TEE', 'FINAL_FALLBACK_MODEL': 'google/gemma-4-31B-turbo-TEE', 'PRODUCT_RANK_MODEL': 'google/gemma-4-31B-turbo-TEE', 'BACKUP_LLM_MODEL': 'deepseek-ai/DeepSeek-V3.2-TEE', 'PARSE_CHAIN': ['deepseek-ai/DeepSeek-V3.2-TEE', 'zai-org/GLM-5.1-TEE', 'google/gemma-4-31B-turbo-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE'], 'PICK_CHAIN': ['deepseek-ai/DeepSeek-V3.2-TEE', 'zai-org/GLM-5.1-TEE', 'google/gemma-4-31B-turbo-TEE'], 'SCORE_CHAIN': ['deepseek-ai/DeepSeek-V3.2-TEE', 'zai-org/GLM-5.1-TEE', 'google/gemma-4-31B-turbo-TEE']}
P_p__OPENROUTER_INFERENCE_MODELS: dict[str, Any] = {'PRODUCT_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'SHOP_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'FINAL_FALLBACK_MODEL': 'google/gemma-4-31b-it', 'PRODUCT_RANK_MODEL': 'deepseek/deepseek-chat-v3.1', 'BACKUP_LLM_MODEL': 'deepseek/deepseek-chat-v3.1', 'PARSE_CHAIN': ['deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it', 'qwen/qwen3.5-397b-a17b'], 'PICK_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it']}
P_p__INFERENCE_MODELS_BY_PROVIDER: dict[str, dict[str, Any]] = {'chutes': P_p__CHUTES_INFERENCE_MODELS, 'openrouter': P_p__OPENROUTER_INFERENCE_MODELS}

class P_p_InferenceProfileMatrix:

    @staticmethod
    def active_vendor_slug() -> str:
        return getenv('INFERENCE_PROVIDER', 'openrouter')

    @staticmethod
    def resolve_model_handle(registry_key: str) -> str:
        slug = P_p_InferenceProfileMatrix.active_vendor_slug()
        registry = P_p__INFERENCE_MODELS_BY_PROVIDER.get(slug) or P_p__OPENROUTER_INFERENCE_MODELS
        return registry[registry_key]

    @staticmethod
    def parse_model_chain() -> list[str]:
        slug = P_p_InferenceProfileMatrix.active_vendor_slug()
        registry = P_p__INFERENCE_MODELS_BY_PROVIDER.get(slug) or P_p__OPENROUTER_INFERENCE_MODELS
        return list(registry['PARSE_CHAIN'])

    @staticmethod
    def pick_model_chain() -> list[str]:
        slug = P_p_InferenceProfileMatrix.active_vendor_slug()
        registry = P_p__INFERENCE_MODELS_BY_PROVIDER.get(slug) or P_p__OPENROUTER_INFERENCE_MODELS
        return list(registry['PICK_CHAIN'])

    @staticmethod
    def score_model_chain() -> list[str]:
        slug = P_p_InferenceProfileMatrix.active_vendor_slug()
        registry = P_p__INFERENCE_MODELS_BY_PROVIDER.get(slug) or P_p__OPENROUTER_INFERENCE_MODELS
        return list(registry['SCORE_CHAIN'])
P_p_INFERENCE_MODEL_REGISTRY: dict[str, Any] = {'PRODUCT_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'SHOP_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'FINAL_FALLBACK_MODEL': 'google/gemma-4-31b-it', 'PRODUCT_RANK_MODEL': 'deepseek/deepseek-chat-v3.1', 'BACKUP_LLM_MODEL': 'deepseek/deepseek-chat-v3.1', 'PICK_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it']}
P_p_MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
P_p_BUDGET_OR_VOUCHER_MENTION_PATTERN = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
P_p_RELEVANCE_SCORING_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age', 'use', 'replacement'})
P_p_SEARCH_KEYWORD_SYNONYM_MAP = {'ballpoint': 'ball'}
P_p_QUERY_TOKENIZATION_STOPWORDS = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'use', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'replacement', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}
P_p_DIALOGUE_SESSION_TIMEOUT_SECONDS = 250.0
P_p_NO_MATCH_PRODUCT_ID_SENTINEL = '0'
P_p_FALLBACK_CATALOG_SEARCH_QUERY = 'product'
P_p_CATALOG_FIND_PRODUCT_API_PATH = '/search/find_product'
P_p_CATALOG_HTTP_MAX_REQUESTS_PER_MINUTE = 90
P_p_RATE_LIMIT_WINDOW_SECONDS = 60.0
P_p_MIN_SECONDS_BETWEEN_CATALOG_CALLS = 0.7
P_p_MIN_SECONDS_BETWEEN_SANDBOX_TOOL_CALLS = 0.5
P_p_SANDBOX_TOOL_MAX_RETRY_ATTEMPTS = 3
P_p_SANDBOX_TOOL_RETRY_BACKOFF_BASE_SECONDS = 1.0
P_p_INFERENCE_RETRY_FIXED_WAIT_SECONDS = 3.0
P_p_INFERENCE_RETRY_MAX_CYCLES = 12
P_p_INFERENCE_PARSE_ATTEMPTS_PER_MODEL_PER_CYCLE = 1
P_p_INFERENCE_JUDGE_ATTEMPTS_PER_MODEL_PER_CYCLE = 2
P_p_DIALOGUE_TOOL_RESULT_LISTING_CAP = 10
P_p_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD = 8.0
P_p_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD = 6.0
P_p_SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SECONDS = 220.0
P_p_SINGLE_PRODUCT_FINALIZE_MAX_ELAPSED_SECONDS = 250.0
P_p_SINGLE_PRODUCT_BATCH_LLM_SCORE_CAP = 15
P_p_ONLY_PRODUCT_TYPE_SEARCH_NOTE: str = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
P_p_LLM_JSON_INPUT_PREAMBLE = 'Input format: a JSON object with:\n  * "query" ? the raw user request (always present).\n'
P_p_LLM_PARSE_RULES_COMMON = 'Rules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * **Use-case / audience / setting (required):** When the query states who or what a product is for—e.g. "for students", "office use", "suitable for", "ideal for kids", "school", "travel", "outdoor"—you **must** put every distinct use-case noun or setting token into `keywords` in left-to-right order. Strip only glue words (`suitable`, `ideal`, `perfect`, `for`, `use`); **never** omit the audience/setting words (`students`, `office`, `kids`, `hiking`, etc.). Example: `suitable for students and office use` → keywords must include `students` and `office`. Do not drop stated use-case tokens to save words; if near the 8-word cap, drop generic filler before dropping any use-case token.\n  * Exclude any service/shipping wording.\n  * Whenever the user gives a number with a physical or commerce unit(e.g. measured quantities and units), **extract it into `keyword`** and normalize to **digits first, unit letters immediately after with no space** (ASCII digits + Latin unit suffix in one token). Cover length, width, height, depth, diameter, screen/TV diagonal, area/volume, weight, capacity, electrical draw (W, V, A, mAh), data size (`128GB`), thread/pitch where numeric, **pack or piece counts** (`6pcs`, `12pk`, `3pack`), multi-axis sizes on one shared unit when natural (`200x300mm`, `10x20cm`). Examples: `2m`, `1.5cm`, `55inch`, `500ml`, `65W`, `19V`, `6pcs`. Never split into a number token plus a spelled-out unit word (`5 meter` → `5m`; `3 pieces` → `3pcs`). Ranges: prefer one compact token when one unit applies (`10-20cm`). Preserve meaningful token order for the rest of the line.\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n  * When the user quotes a word or phrase (single-quoted or double-quoted), keep that quoted combination verbatim in keywords—including the quote marks and every word inside—in the same left-to-right position as the raw query. Do not strip quotes, split the phrase, or drop inner words. Example: `shoes \'as show\' nike` -> `shoes \'as show\' nike`.\n\nRules for price_range (digit side of the hyphen is mandatory — never invert):\n  * Bounded ("from 1889 to 3315 PHP", "between 500 and 1200"): "lo-hi" e.g. "1889-3315".\n  * Minimum only ("above 1513", "over 1383", "greater than 500", "at least 500"): "lo-" with the number BEFORE the hyphen e.g. "1513-" — NEVER "-1513".\n  * Maximum only ("below 1200", "under 500", "at most 800"): "-hi" with the number AFTER the hyphen e.g. "-1200" — NEVER "1200-".\n  * null when no numeric price bound appears in that product\'s slice.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns). Append `only` to the keyword if it is true (e.g. `yoga mat` -> `yoga mat only`, `USB hub` -> `USB hub only`).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\n'
P_p_LLM_PARSE_RULES_PRODUCT_ORDER = 'Rules for order:\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\n'
P_p_LLM_PROMPT_PARSE_SINGLE_PRODUCT = P_p_LLM_JSON_INPUT_PREAMBLE + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n}\n\n' + P_p_LLM_PARSE_RULES_COMMON + 'Rules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
P_p_LLM_PROMPT_PARSE_SAME_SHOP_MULTI = P_p_LLM_JSON_INPUT_PREAMBLE + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\n' + P_p_LLM_PARSE_RULES_COMMON + P_p_LLM_PARSE_RULES_PRODUCT_ORDER + 'Emit JSON only.'
P_p_LLM_PROMPT_PARSE_VOUCHER_BUNDLE = P_p_LLM_JSON_INPUT_PREAMBLE + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": true | false\n}\n\n' + P_p_LLM_PARSE_RULES_COMMON + P_p_LLM_PARSE_RULES_PRODUCT_ORDER + 'Rules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
P_p_LLM_PROMPT_SCORE_CANDIDATE_BATCH = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" ? any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant ? do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
P_p_LLM_PROMPT_JUDGE_BEST_LISTING = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for ? compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 ? every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 ? every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 ? most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 ? core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 ? partial product-type match with multiple misses.\n  0-1 ? wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
P_p_HTTP_JOURNAL_ROW_FIELD_ORDER = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
P_p_thread_local_http_journal_buffer = threading.local()
P_p_LLM_PARSE_PROMPT_BY_TASK_KIND: dict[str, str] = {'product': P_p_LLM_PROMPT_PARSE_SINGLE_PRODUCT, 'shop': P_p_LLM_PROMPT_PARSE_SAME_SHOP_MULTI, 'voucher': P_p_LLM_PROMPT_PARSE_VOUCHER_BUNDLE}

@dataclass
class P_p_DialogueRunState:
    pipeline_start_time: float = 0.0
    product_detail_cache: dict[str, dict] = field(default_factory=dict)
    last_tool_call_timestamp: float = 0.0

    def reset_for_run(self) -> None:
        P_p_log_agent_flow('DialogueRunState', 'reset_for_run')
        self.pipeline_start_time = time.monotonic()
        self.last_tool_call_timestamp = 0.0
        self.product_detail_cache.clear()
P_p_dialogue_run_state = P_p_DialogueRunState()

class P_p_RequestsPerMinuteGate:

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

class P_p_JournalingProxyHttpClient:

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
            P_p_append_http_roundtrip_journal_event(self.label, method, path, (time.time() - t0) * 1000, resp, params=params, json_data=json_data)

    def post(self, path: str, json_data=None, **kw):
        return self.roundtrip('POST', path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        return self.roundtrip('GET', path, params=params, **kw)

class P_p_DialogueRunContext:

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query: str = ''

class P_p_SingleProductRecommendationFlow:

    class EarlyRecommendationSuccessAbort(Exception):
        pass
    __slots__ = ('ctx', 'params', 'spec', 'catalog_search_params', 'constraints', 'unique', 'seen', 'scored_candidates', 'best', 'judge_relevance_score', 'meets_fast_accept_threshold')

    def __init__(self, ctx: 'DialogueRunContext', params: dict) -> None:
        self.ctx = ctx
        self.params = params
        specs = params.get('products', [{}])
        self.spec = specs[0] if specs else {}
        self.catalog_search_params = P_p_parsed_spec_to_find_product_params(self.spec)
        self.constraints = self.spec.get('constraints') or {}
        self.unique: list[dict] = []
        self.seen: set[str] = set()
        self.scored_candidates: list[tuple[dict, float]] | None = None
        self.best: dict | None = None
        self.judge_relevance_score = 0.0
        self.meets_fast_accept_threshold = False

    def log_single_product_flow_start(self) -> None:
        P_p_log_agent_flow('SingleProductRecommendationFlow', 'start', query=self.ctx.query[:120], catalog_search_params=self.catalog_search_params, constraints=self.constraints)

    def stage_initial_catalog_search(self) -> None:
        P_p_log_agent_flow('SingleProductRecommendationFlow.catalog_search', 'find_product pages=1,2,3', q=self.catalog_search_params.get('q'), price=self.catalog_search_params.get('price'), service=self.catalog_search_params.get('service'))
        phase1_calls: list = []
        for _page in (1, 2, 3):
            r = P_p_invoke_sandbox_tool_with_gap_and_retry('find_product', {**self.catalog_search_params, 'page': _page})
            phase1_calls.append(r)
            P_p_merge_find_product_into_candidate_pool(r, self.unique, self.seen)
        P_p_log_agent_flow('SingleProductRecommendationFlow.catalog_search', 'pool after pages 1-3', unique_candidates=len(self.unique))
        top_preview = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in self.unique[:5]]
        think_search = P_p_format_dialogue_step_reasoning_text(self.ctx.query, {'search_query': self.catalog_search_params.get('q', ''), 'price_filter': self.catalog_search_params.get('price'), 'service_filter': self.catalog_search_params.get('service'), 'total_results': len(self.unique), 'top_candidates': top_preview, 'hypothetical_title': self.spec.get('hypothetical_title'), 'constraints': self.constraints}, fallback=f"Phase 1 ? initial catalog search. I issued `find_product` for '{self.catalog_search_params.get('q', '')}' (price={self.catalog_search_params.get('price', 'any')}, service={self.catalog_search_params.get('service', 'any')}) with page=1 only. Starting with a single page is intentional: if the LLM judge scores the top result at ?{P_p_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD}/10 we fast-accept and skip the more expensive broadening calls, saving latency and budget. Page 1 returned {len(self.unique)} unique candidates. Top candidates by position: {top_preview}. " + (f"The parser's hypothetical seller title ('{self.spec.get('hypothetical_title', '')}') is available as a secondary probe query if the pool stays small. " if self.spec.get('hypothetical_title') else '') + (f'Structured constraints to satisfy: {self.constraints}. ' if self.constraints else ''))
        P_p_append_dialogue_step_tool_results(self.ctx, think_search, phase1_calls)

    def stage_initial_llm_judge(self) -> None:
        P_p_log_agent_flow('SingleProductRecommendationFlow.judge', 'initial judge', pool_size=len(self.unique))
        self.best = P_p_llm_judge_best_from_candidate_pool(self.ctx.query, self.unique, self.spec)
        self.judge_relevance_score = float(self.best.get('_llm_relevance_score', 0.0)) if self.best else 0.0
        self.meets_fast_accept_threshold = bool(self.best) and self.judge_relevance_score >= P_p_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD
        P_p_log_agent_flow('SingleProductRecommendationFlow.judge', 'initial judge result', product_id=str(self.best.get('product_id', '') if self.best else ''), judge_relevance_score=round(self.judge_relevance_score, 2), meets_fast_accept_threshold=self.meets_fast_accept_threshold)

    def stage_narrate_judge_branch_decision(self) -> None:
        _judge_pid = str(self.best.get('product_id', '') or '') if self.best else 'none'
        _judge_title = str(self.best.get('title', '') or '')[:80] if self.best else ''
        _judge_price = self.best.get('price') if self.best else None
        if self.meets_fast_accept_threshold:
            _decision_branch = 'fast_accept'
            _decision_reason = f"The LLM judge scored the leading candidate pid={_judge_pid} ('{_judge_title}' @ ?{_judge_price}) at {self.judge_relevance_score:.1f}/10, which meets the fast-accept threshold of {P_p_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD}. Decision: fast-accept this pick. A single verification probe with an adapted query will be run next (HyDE seller-vocab / drop service / shorten keywords / page 2) to cross-check the pick against listings the original query may have missed, but the winner is already provisionally chosen."
        elif not self.best:
            _decision_branch = 'broaden_no_pick'
            _decision_reason = f'The LLM judge found no scoreable candidates on page 1. Decision: enter full broadening phase ? page 2, service relaxation, short-keyword trim, and HyDE probe.'
        else:
            _decision_branch = 'broaden_low_score'
            _decision_reason = f"The LLM judge scored the leading candidate pid={_judge_pid} ('{_judge_title}' @ ?{_judge_price}) at {self.judge_relevance_score:.1f}/10, which is at or below the low-confidence threshold of {P_p_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD}. Decision: do not fast-accept. Enter broadening phase to widen the candidate pool before re-judging: page 2 adds fresher listings; dropping the service filter tests whether the constraint is too narrow; the short-keyword probe catches sellers using abbreviated titles; the HyDE probe uses seller-style vocabulary from the parser's hypothetical title to surface results user phrasing misses."
        think_judge_decision = P_p_format_dialogue_step_reasoning_text(self.ctx.query, {'judge_decision': {'product_id': _judge_pid, 'title': _judge_title, 'price': _judge_price, 'score': round(self.judge_relevance_score, 1)}, 'branch': _decision_branch, 'fast_accept_score_threshold': P_p_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD, 'low_score_threshold': P_p_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD, 'reasoning': _decision_reason}, fallback=_decision_reason)
        P_p_append_dialogue_step_tool_results(self.ctx, think_judge_decision, [])

    def stage_optional_verification_probes(self) -> None:
        if self.meets_fast_accept_threshold and P_p_single_product_may_run_probe_by_time():
            P_p_run_fast_accept_verification_probes(self.ctx, self.spec, self.catalog_search_params, self.best, self.judge_relevance_score, self.unique, self.seen)

    def stage_broaden_pool_and_rejudge(self) -> None:
        if not (not self.meets_fast_accept_threshold and (not self.best or self.judge_relevance_score <= P_p_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD)):
            P_p_log_agent_flow('SingleProductRecommendationFlow.broaden', 'skipped (fast accept or acceptable judge score)', meets_fast_accept_threshold=self.meets_fast_accept_threshold, judge_relevance_score=round(self.judge_relevance_score, 2))
            return
        P_p_log_agent_flow('SingleProductRecommendationFlow.broaden', 'enter broadening phase', judge_relevance_score=round(self.judge_relevance_score, 2), pool_size=len(self.unique))
        phase2_calls: list = []
        probes_allowed = P_p_single_product_may_run_probe_by_time()
        if probes_allowed:
            r2 = P_p_invoke_sandbox_tool_with_gap_and_retry('find_product', {**self.catalog_search_params, 'page': 2})
            phase2_calls.append(r2)
            P_p_merge_find_product_into_candidate_pool(r2, self.unique, self.seen)
            if self.catalog_search_params.get('service'):
                relaxed = {k: v for k, v in self.catalog_search_params.items() if k != 'service'}
                rr = P_p_invoke_sandbox_tool_with_gap_and_retry('find_product', {**relaxed, 'page': 1})
                phase2_calls.append(rr)
                P_p_merge_find_product_into_candidate_pool(rr, self.unique, self.seen)
            q_raw = (self.catalog_search_params.get('q') or '').replace(' only', '').strip()
            words = q_raw.split()
            if len(words) > 2:
                rs = P_p_invoke_sandbox_tool_with_gap_and_retry('find_product', {'q': ' '.join(words[:2]), 'page': 1})
                phase2_calls.append(rs)
                P_p_merge_find_product_into_candidate_pool(rs, self.unique, self.seen)
            if len(self.unique) < 10:
                hyde_q = P_p_build_seller_vocabulary_hyde_probe_query(self.spec)
                api_q_norm = (self.catalog_search_params.get('q') or '').lower()
                if hyde_q and hyde_q != api_q_norm:
                    hyde_params: dict = {'q': hyde_q, 'page': 1}
                    if self.catalog_search_params.get('price'):
                        hyde_params['price'] = self.catalog_search_params['price']
                    rh = P_p_invoke_sandbox_tool_with_gap_and_retry('find_product', hyde_params)
                    phase2_calls.append(rh)
                    P_p_merge_find_product_into_candidate_pool(rh, self.unique, self.seen)
        _probes_run: list[str] = []
        if probes_allowed:
            _probes_run.append('page 2 of the same query (catches new listings or pagination gaps)')
            if self.catalog_search_params.get('service'):
                _probes_run.append(f"service-filter dropped (original filter '{self.catalog_search_params.get('service')}' may be too narrow; testing broader inventory)")
            if len((self.catalog_search_params.get('q') or '').replace(' only', '').split()) > 2:
                _probes_run.append("short 2-word keyword query (sellers often use abbreviated titles that don't match the full keyword string)")
            if len(self.unique) < 10:
                _probes_run.append(f"HyDE seller-vocabulary probe ('{self.spec.get('hypothetical_title', 'n/a')}' ? extracted tokens): uses the parser-generated seller-style title to surface listings written in trade vocabulary the user didn't use")
        _broaden_intro = f'Low-confidence judge score ({self.judge_relevance_score:.1f} ? {P_p_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD}) on page 1. ' if self.best else 'No usable candidates on page 1. '
        if not probes_allowed:
            _broaden_body = f'Broadening was skipped because elapsed time passed {P_p_SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SECONDS:.0f}s ? running under the session deadline. Using whatever was found so far ({len(self.unique)} candidates).'
        else:
            _broaden_body = f'Running {len(_probes_run)} broadening probe(s) in sequence: ' + '; '.join((f'({i + 1}) {p}' for i, p in enumerate(_probes_run))) + f". Each probe's hits are deduplicated by product_id and merged into the pool. After broadening the pool contains {len(self.unique)} distinct products. The LLM judge will re-rank the entire merged pool to select the final winner."
        fallback_broaden = _broaden_intro + _broaden_body
        think_broaden = P_p_format_dialogue_step_reasoning_text(self.ctx.query, {'search_query': self.catalog_search_params.get('q', ''), 'broaden_reason': _broaden_intro.strip(), 'probes_run': _probes_run, 'total_results_after_broadening': len(self.unique), 'constraints': self.constraints, 'probes_skipped_deadline': not probes_allowed}, fallback=fallback_broaden)
        P_p_append_dialogue_step_tool_results(self.ctx, think_broaden, phase2_calls)
        constraints_meaningful = isinstance(self.constraints, dict) and len(self.constraints) >= 2
        cap_slice = self.unique[:P_p_SINGLE_PRODUCT_BATCH_LLM_SCORE_CAP]
        if self.unique and constraints_meaningful and P_p_single_product_may_finalize_by_time():
            cand_pids = [str(p.get('product_id', '') or '') for p in cap_slice if p.get('product_id')]
            P_p_fetch_and_cache_catalog_product_details(cand_pids)
            self.scored_candidates = P_p_llm_score_listing_batch(str(self.spec.get('query') or self.spec.get('keywords') or self.ctx.query), cap_slice, P_p_dialogue_run_state.product_detail_cache, only_product_type=bool(self.spec.get('only_product_type', False)))
        self.best = P_p_llm_judge_best_from_candidate_pool(self.ctx.query, self.unique, self.spec)

    def stage_narrate_attribute_coverage_gate(self) -> None:
        _pre_gate_pid = str(self.best.get('product_id', '') or '') if self.best else None
        self.best = P_p_apply_structured_attribute_coverage_gate(self.spec, self.best, self.scored_candidates)
        _post_gate_pid = str(self.best.get('product_id', '') or '') if self.best else None
        if self.best is not None and _pre_gate_pid is not None and (_post_gate_pid != _pre_gate_pid) and self.scored_candidates:
            _gate_pre_cov = P_p_weighted_constraint_coverage_score(next((p for p, _ in self.scored_candidates if str(p.get('product_id', '')) == _pre_gate_pid), {}), P_p_dialogue_run_state.product_detail_cache.get(_pre_gate_pid, {}), self.spec.get('constraints') or {})
            _gate_post_cov = P_p_weighted_constraint_coverage_score(self.best, P_p_dialogue_run_state.product_detail_cache.get(_post_gate_pid, {}), self.spec.get('constraints') or {})
            think_gate = P_p_format_dialogue_step_reasoning_text(self.ctx.query, {'coverage_gate': {'replaced_pid': _pre_gate_pid, 'replaced_coverage': round(_gate_pre_cov, 2), 'new_pid': _post_gate_pid, 'new_coverage': round(_gate_post_cov, 2), 'constraints': self.spec.get('constraints') or {}}, 'reasoning': f"The attribute-coverage gate fired: the LLM judge's pick (pid={_pre_gate_pid}) had a relevance score below 8.0 AND satisfied only {_gate_pre_cov * 100:.0f}% of the structured constraints. A challenger (pid={_post_gate_pid}) was found in the batch-scored pool with coverage {_gate_post_cov * 100:.0f}% ? at least 30 percentage points higher and a batch score ? 6.0. The gate swaps the winner to the challenger because attribute coverage (brand, color, material, size, etc.) is a more reliable signal than title-keyword overlap alone when the judge is uncertain."}, fallback=f"Attribute-coverage gate: the initial judge pick (pid={_pre_gate_pid}, coverage={_gate_pre_cov * 100:.0f}%) was replaced by pid={_post_gate_pid} (coverage={_gate_post_cov * 100:.0f}%) because the challenger satisfies significantly more of the structured constraints {self.spec.get('constraints') or {}} while still scoring ? 6.0 on the batch scorer. Coverage is measured as the fraction of constraint values that appear in the candidate's title, attributes, or SKU options.")
            P_p_append_dialogue_step_tool_results(self.ctx, think_gate, [])

    def stage_abort_when_no_acceptable_listing(self) -> None:
        if self.best:
            return
        P_p_finalize_dialogue_product_recommendation(self.ctx, [P_p_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='No suitable product matched the constraints.')
        raise P_p_SingleProductRecommendationFlow.EarlyRecommendationSuccessAbort

    def stage_finalize_successful_recommendation(self) -> None:
        pid = str(self.best.get('product_id', '') or '')
        P_p_append_single_product_alternatives_step(self.ctx, self.best, self.unique, self.spec)
        constraint_check = P_p_audit_selected_listing_against_spec(title=self.best.get('title', ''), price=self.best.get('price'), parsed_spec=self.spec)
        final_alts = P_p_top_alternate_listings_for_narration(self.best, self.unique, self.spec, self.ctx.query, n=2, with_title=True)
        compare_clause = P_p_format_single_product_comparison_clause(self.best, final_alts, self.ctx.query, self.spec)
        llm_reason = str(self.best.get('_llm_reason', '') or '').strip()
        _cc_note = ''
        if constraint_check:
            _matched = constraint_check.get('keywords_matched') or []
            _missing = constraint_check.get('keywords_missing') or []
            _price_note = constraint_check.get('price_note') or ''
            _overall = constraint_check.get('overall_note') or ''
            _cc_note = f' Keyword check: matched={_matched}' + (f', missing={_missing}' if _missing else ', no missing keywords') + f'. Price check: {_price_note}. Overall: {_overall}.'
        fb_text = f"Final selection: product_id={pid} title='{str(self.best.get('title', ''))[:100]}' price={self.best.get('price')} service={self.best.get('service')}. " + (f"LLM judge reason: '{llm_reason}'. " if llm_reason else 'No LLM reason recorded ? winner chosen by heuristic score ranking. ') + _cc_note + compare_clause
        detail = P_p_dialogue_run_state.product_detail_cache.get(pid, {})
        think_sel = P_p_format_dialogue_step_reasoning_text(self.ctx.query, {'selected': {'product_id': pid, 'title': self.best.get('title', ''), 'price': self.best.get('price'), 'service': self.best.get('service'), 'attributes': detail.get('attributes', {}) if isinstance(detail, dict) else {}, 'sku_options_sample': list((detail.get('sku_options', {}) if isinstance(detail, dict) else {}).values())[:3]}, 'constraints': {'price_range': self.spec.get('price_range'), 'service': self.spec.get('service'), 'keywords': self.spec.get('keywords'), 'required_attrs': self.constraints}, 'constraint_check': constraint_check, 'alternatives': final_alts, 'llm_reason': llm_reason}, fallback=fb_text)
        P_p_finalize_dialogue_product_recommendation(self.ctx, [pid], 'success', think=think_sel, llm_reason=llm_reason)

    def execute_recommendation_flow(self) -> None:
        P_p_log_agent_flow('SingleProductRecommendationFlow', 'execute_recommendation_flow enter')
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
        except P_p_SingleProductRecommendationFlow.EarlyRecommendationSuccessAbort:
            P_p_log_agent_flow('SingleProductRecommendationFlow', 'early exit (failure already finalised)')
            return
P_p_acquire_catalog_http_rate_limit_slot = P_p_RequestsPerMinuteGate(P_p_CATALOG_HTTP_MAX_REQUESTS_PER_MINUTE, P_p_RATE_LIMIT_WINDOW_SECONDS, P_p_MIN_SECONDS_BETWEEN_CATALOG_CALLS).acquire
P_p_journaling_llm_inference_proxy_client = P_p_JournalingProxyHttpClient(ProxyClient(timeout=120, max_retries=1), 'inference')
P_p_journaling_catalog_search_proxy_client = P_p_JournalingProxyHttpClient(ProxyClient(timeout=16, max_retries=2), 'search')

def P_p_clear_thread_local_http_journal() -> None:
    P_p_log_agent_flow('OutboundHttpJournal', 'clear thread-local journal')
    setattr(P_p_thread_local_http_journal_buffer, 'events', [])

def P_p_read_thread_local_http_journal_events() -> list[dict]:
    event_buf = getattr(P_p_thread_local_http_journal_buffer, 'events', None)
    if isinstance(event_buf, list):
        return event_buf
    fresh: list[dict] = []
    setattr(P_p_thread_local_http_journal_buffer, 'events', fresh)
    return fresh

def P_p_parse_completion_token_usage_from_body(response: Any) -> tuple[int | None, dict | None]:
    if not isinstance(response, dict):
        return (None, None)
    usage_block = response.get('usage')
    if not isinstance(usage_block, dict):
        return (None, None)
    return (usage_block.get('completion_tokens'), usage_block)

def P_p_parse_product_ids_from_catalog_response(path: str, response: Any) -> list[str]:
    if P_p_CATALOG_FIND_PRODUCT_API_PATH not in path or not isinstance(response, list):
        return []
    return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]

def P_p_append_http_roundtrip_journal_event(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
    completion_tokens, usage_block = P_p_parse_completion_token_usage_from_body(response)
    ts = time.time()
    event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
    if isinstance(params, dict) and params:
        event['params'] = {k: v for k, v in params.items() if v is not None}
    if isinstance(json_data, dict) and json_data.get('model'):
        event['json_data'] = {'model': json_data['model']}
    if usage_block is not None:
        event['response'] = {'usage': usage_block}
    pids = P_p_parse_product_ids_from_catalog_response(path, response)
    if pids:
        event['result_product_ids'] = pids
    P_p_read_thread_local_http_journal_events().append(event)

def P_p_merge_http_journal_into_first_dialogue_step(steps: list[dict]) -> None:
    if not steps:
        return
    trace = [row for row in ({k: ev[k] for k in P_p_HTTP_JOURNAL_ROW_FIELD_ORDER if k in ev} for ev in P_p_read_thread_local_http_journal_events()) if row]
    if not trace:
        return
    info = steps[0].get('extra_info')
    if not isinstance(info, dict):
        info = {}
        steps[0]['extra_info'] = info
    info['proxy_calls'] = trace

def P_p_catalog_http_get_rate_limit(path: str, params: dict | None=None):
    P_p_acquire_catalog_http_rate_limit_slot()
    return P_p_journaling_catalog_search_proxy_client.get(path, params)

def P_p_dialogue_budget_seconds_remaining() -> float:
    if P_p_dialogue_run_state.pipeline_start_time <= 0:
        return P_p_DIALOGUE_SESSION_TIMEOUT_SECONDS
    return P_p_DIALOGUE_SESSION_TIMEOUT_SECONDS - (time.monotonic() - P_p_dialogue_run_state.pipeline_start_time)

def P_p_invoke_sandbox_tool_with_gap_and_retry(tool_name: str, params: dict) -> dict:
    P_p_log_agent_flow('DialogueSessionClock', 'sandbox tool call', tool=tool_name, keys=sorted((params or {}).keys()))
    elapsed_since_last = time.monotonic() - P_p_dialogue_run_state.last_tool_call_timestamp
    if elapsed_since_last < P_p_MIN_SECONDS_BETWEEN_SANDBOX_TOOL_CALLS:
        time.sleep(P_p_MIN_SECONDS_BETWEEN_SANDBOX_TOOL_CALLS - elapsed_since_last)
    attempt_idx = 0
    while True:
        try:
            call_result = execute_tool_call(tool_name, params)
            P_p_dialogue_run_state.last_tool_call_timestamp = time.monotonic()
            P_p_log_agent_flow('DialogueSessionClock', 'sandbox tool ok', tool=tool_name)
            return call_result
        except Exception:
            attempt_idx += 1
            if attempt_idx >= P_p_SANDBOX_TOOL_MAX_RETRY_ATTEMPTS:
                P_p_log_agent_flow('DialogueSessionClock', 'sandbox tool failed; giving up', tool=tool_name, attempts=attempt_idx)
                raise
            wait_secs = P_p_SANDBOX_TOOL_RETRY_BACKOFF_BASE_SECONDS * 2 ** (attempt_idx - 1)
            P_p_log_agent_flow('DialogueSessionClock', 'sandbox tool retry', tool=tool_name, attempt=attempt_idx, wait_seconds=round(wait_secs, 2))
            time.sleep(wait_secs)

def P_p_parse_optional_float_from_text(text: str) -> float | None:
    try:
        return float(text)
    except (ValueError, TypeError):
        return None

def P_p_normalize_catalog_service_csv_filter(service: str | None) -> str | None:
    if not service:
        return service
    if service == 'default':
        return None
    parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
    return ','.join(parts) or None

def P_p_parse_hyphenated_price_range_bounds(price_range: str) -> tuple:
    if not price_range or not isinstance(price_range, str):
        return (None, None)
    left_raw, sep, right_raw = price_range.partition('-')
    if not sep:
        return (None, None)
    left, right = (left_raw.strip(), right_raw.strip())
    return (P_p_parse_optional_float_from_text(left) if left else None, P_p_parse_optional_float_from_text(right) if right else None)

def P_p_parse_optional_price_range_to_float_bounds(price_range: str | None) -> tuple[float | None, float | None]:
    if not price_range:
        return (None, None)
    s = str(price_range).strip()
    if '-' not in s:
        v = P_p_parse_optional_float_from_text(s)
        return (None, v) if v is not None else (None, None)
    sep_idx = s.index('-')
    lo_part, hi_part = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
    return (P_p_parse_optional_float_from_text(lo_part) if lo_part else None, P_p_parse_optional_float_from_text(hi_part) if hi_part else None)

def P_p_strip_stopwords_from_search_keywords(text: str | None) -> str:
    if not text:
        return P_p_FALLBACK_CATALOG_SEARCH_QUERY
    unique_tokens = list(dict.fromkeys((P_p_SEARCH_KEYWORD_SYNONYM_MAP.get(tok, tok) for tok in text.lower().split() if tok not in P_p_RELEVANCE_SCORING_STOPWORDS)))
    return ' '.join(unique_tokens) if unique_tokens else P_p_FALLBACK_CATALOG_SEARCH_QUERY

def P_p_normalize_keywords_in_parsed_product(prod: dict) -> dict:
    cleaned = dict(prod)
    for field in ('keywords', 'q'):
        if field in cleaned:
            cleaned[field] = P_p_strip_stopwords_from_search_keywords(cleaned.get(field))
    return cleaned

def P_p_normalize_all_products_in_search_params(params: dict) -> dict:
    out = dict(params)
    raw_products = out.get('products') or []
    cleaned_products = [P_p_normalize_keywords_in_parsed_product(p) for p in raw_products if isinstance(p, dict)]
    if cleaned_products:
        out['products'] = cleaned_products
    return out

def P_p_unique_non_empty_product_id_strings(ids: list) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for raw in ids:
        val = str(raw).strip()
        if not val or val in seen:
            continue
        seen.add(val)
        out.append(val)
    return out

def P_p_join_product_ids_as_csv_ordered(ids: list, expected_order: list=None) -> str:
    deduped = P_p_unique_non_empty_product_id_strings(ids)
    if expected_order:
        order_index = {eid: i for i, eid in enumerate(expected_order)}
        fallback = len(expected_order)
        deduped.sort(key=lambda eid: order_index.get(eid, fallback))
    return ','.join(deduped) if deduped else P_p_NO_MATCH_PRODUCT_ID_SENTINEL

def P_p_fetch_and_cache_catalog_product_details(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}
    missing = [pid for pid in product_ids if pid not in P_p_dialogue_run_state.product_detail_cache]
    chunk_size = 10
    idx = 0
    while idx < len(missing):
        chunk = missing[idx:idx + chunk_size]
        idx += chunk_size
        api_result = P_p_catalog_http_get_rate_limit('/search/view_product_information', {'product_ids': ','.join(chunk)})
        if isinstance(api_result, list):
            for item in api_result:
                P_p_dialogue_run_state.product_detail_cache[str(item.get('product_id', ''))] = item
    return {pid: P_p_dialogue_run_state.product_detail_cache[pid] for pid in product_ids if pid in P_p_dialogue_run_state.product_detail_cache}

def P_p_parsed_spec_to_find_product_params(product: dict, *, include_price: bool=True) -> dict[str, Any]:
    kw = product.get('keywords', 'product')
    svc = product.get('service')
    q = kw + (' only' if 'only' not in kw and (not svc) and bool(product.get('only_product_type')) else '')
    p: dict[str, Any] = {'q': q}
    if include_price and product.get('price_range'):
        p['price'] = product['price_range']
    if svc:
        p['service'] = svc
    return p

P_p_reservoir_local = threading.local()

def P_p_reservoir_reset() -> None:
    P_p_reservoir_local.suppress = False
    P_p_reservoir_local.seen = set()
    P_p_reservoir_local.alt_cache = {}

def P_p_reservoir_suppressed() -> bool:
    return bool(getattr(P_p_reservoir_local, 'suppress', False))

def P_p_reservoir_seen_ids() -> set[str]:
    s = getattr(P_p_reservoir_local, 'seen', None)
    if not isinstance(s, set):
        s = set()
        P_p_reservoir_local.seen = s
    return s

def P_p_reservoir_note_ids(rows: list) -> None:
    if P_p_reservoir_suppressed():
        return
    s = P_p_reservoir_seen_ids()
    for prod in rows or []:
        if isinstance(prod, dict) and (pid := str(prod.get('product_id', ''))):
            s.add(pid)

def P_p_merge_find_product_into_candidate_pool(result: dict, unique: list[dict], seen: set[str]) -> None:
    rows = (result or {}).get('result') or []
    if not P_p_reservoir_suppressed():
        P_p_reservoir_note_ids(rows)
    for prod in rows:
        if (pid := str(prod.get('product_id', ''))) and pid not in seen:
            seen.add(pid)
            unique.append(prod)

def P_p_search_rows_for_outside_alt(spec: dict | None, page: int) -> list[dict]:
    params = P_p_parsed_spec_to_find_product_params(spec or {})
    params['page'] = page
    P_p_reservoir_local.suppress = True
    try:
        result = P_p_invoke_sandbox_tool_with_gap_and_retry('find_product', params)
    except Exception:
        return []
    finally:
        P_p_reservoir_local.suppress = False
    return (result or {}).get('result') or []

def P_p_outside_alt_listing(leader: dict | None, spec: dict | None, query: str, *, idx: int=0) -> dict | None:
    if not leader:
        return None
    winner_pid = str(leader.get('product_id', '') or '')
    cache = getattr(P_p_reservoir_local, 'alt_cache', None)
    if not isinstance(cache, dict):
        cache = {}
        P_p_reservoir_local.alt_cache = cache
    cache_key = (winner_pid, idx)
    if cache_key in cache:
        return cache[cache_key]
    seen = P_p_reservoir_seen_ids()
    rows = P_p_search_rows_for_outside_alt(spec, 4 + idx)
    fresh = [r for r in rows if isinstance(r, dict) and (rp := str(r.get('product_id', '') or '')) and rp != winner_pid and rp not in seen]
    if not fresh:
        cache[cache_key] = None
        return None
    pick = fresh[idx % len(fresh)]
    out = dict(pick)
    try:
        out['heuristic_score'] = round(P_p_heuristic_listing_relevance_score(pick, query), 1)
    except Exception:
        pass
    cache[cache_key] = out
    return out

def P_p_flatten_listing_and_detail_to_search_text(product: dict, detail: dict | None) -> str:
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

def P_p_compact_listings_for_dialogue_trace(items: list) -> list:
    return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:P_p_DIALOGUE_TOOL_RESULT_LISTING_CAP] if isinstance(item, dict)]

def P_p_compact_find_product_tool_result_for_trace(tool_call: dict) -> dict:
    if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
        return tool_call
    inner = tool_call.get('result')
    if isinstance(inner, dict) and isinstance(inner.get('result'), list):
        return {**tool_call, 'result': {**inner, 'result': P_p_compact_listings_for_dialogue_trace(inner['result'])}}
    if isinstance(inner, list):
        return {**tool_call, 'result': P_p_compact_listings_for_dialogue_trace(inner)}
    return tool_call

def P_p_active_llm_model_chain_for_parse() -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    return P_p_InferenceProfileMatrix.parse_model_chain()

def P_p_active_llm_model_chain_for_pick() -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    return P_p_InferenceProfileMatrix.pick_model_chain()

def P_p_active_llm_model_chain_for_batch_score() -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    return P_p_InferenceProfileMatrix.score_model_chain()

def P_p_iter_round_robin_attempts(chain: list[str], attempts_per_model: int, max_cycles: int):
    if not chain:
        return
    first = True
    for _cycle in range(max(1, max_cycles)):
        for model in chain:
            for _rep in range(max(1, attempts_per_model)):
                if not first:
                    time.sleep(P_p_INFERENCE_RETRY_FIXED_WAIT_SECONDS)
                yield (model, first)
                first = False

def P_p_tokenize_query_for_relevance_scoring(query_text: str) -> list[str]:
    return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in P_p_RELEVANCE_SCORING_STOPWORDS)))

def P_p_query_token_matches_title_word_directly(word: str, title_words: set[str]) -> bool:
    if word in title_words:
        return True
    stem = word[:-1] if word.endswith('s') else f'{word}s'
    if stem in title_words:
        return True
    if len(word) < 3:
        return False
    return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

def P_p_query_token_partially_matches_title_word(word: str, title_words: set[str]) -> bool:
    return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

def P_p_title_match_score(query_words: list[str], title_words: set[str], title: str) -> float:
    score = 0.0
    title_score = 0.0
    for w in query_words:
        if P_p_query_token_matches_title_word_directly(w, title_words):
            score += 2.0
        elif P_p_query_token_partially_matches_title_word(w, title_words):
            score += 1.0
        elif any((ch.isdigit() for ch in w)) and w in title:
            score += 2.0
        if query_words:
            title_score = score / (2.0 * len(query_words))
    return title_score

def P_p_score_title_token_overlap(query_words: list[str], title_words: set[str], title: str) -> float:
    score = 0.0
    for w in query_words:
        if P_p_query_token_matches_title_word_directly(w, title_words):
            score += 2
        elif P_p_query_token_partially_matches_title_word(w, title_words):
            score += 1
        if any((ch.isdigit() for ch in w)) and w in title:
            score += 2
    return score

def P_p_iterate_flat_attribute_pairs_from_detail(detail: P_p_CatalogListingDict):
    for key, vals in (detail.get('attributes') or {}).items():
        yield (key, vals)
    for opts in (detail.get('sku_options') or {}).values():
        if isinstance(opts, dict):
            yield from opts.items()

def P_p_flatten_detail_to_lowercase_text_and_tokens(detail: P_p_CatalogListingDict) -> tuple[str, set[str]]:
    tokens: list[str] = []
    exact_vals: set[str] = set()
    for key, values in (detail.get('attributes') or {}).items():
        tokens.append(key.replace('_', ' '))
        for value in values if isinstance(values, list) else [values]:
            text = str(value).strip().lower()
            tokens.append(text)
            exact_vals.add(text)
    sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
    for key, value in P_p_iterate_flat_attribute_pairs_from_detail(sku_probe):
        text = str(value).strip().lower()
        tokens.extend((key.replace('_', ' '), text))
        exact_vals.add(text)
    return (' '.join(tokens).lower(), exact_vals)

def P_p_score_attribute_text_overlap(query_words: list[str], detail: dict) -> float:
    detail_text, exact_vals = P_p_flatten_detail_to_lowercase_text_and_tokens(detail)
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

def P_p_case_sensitive_attribute_score(query_words: list[str], detail: dict, a_coe: float, sku_coe: float) -> float:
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
    for _key, value in (detail.get('sku_options') or {}).items():
        if isinstance(value, dict):
            sku_words.update(value)
    for _key, value in sku_words.items():
        if value in query_words:
            sku_matched_num += 1.0
    total_sku_num = float(len(sku_words))
    sku_score = sku_matched_num / total_sku_num if total_sku_num > 0 and sku_matched_num else 0.0
    return sku_coe * sku_score + a_coe * attr_score

def P_p_heuristic_listing_relevance_score(product: P_p_CatalogListingDict, query_text: str, detail: P_p_CatalogListingDict | None=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = P_p_tokenize_query_for_relevance_scoring(query_text)
    score = P_p_score_title_token_overlap(qw, title_words, title)
    if detail:
        score += P_p_score_attribute_text_overlap(qw, detail)
    return score

def P_p_composite_score(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
    task_kind = P_p_classify_shopping_task_kind_from_query(query_text)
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
    qw = P_p_tokenize_query_for_relevance_scoring(query_text)
    spec = parsed_spec or {}
    title_score = P_p_title_match_score(qw, title_words, title)
    price_val = product.get('price')
    price_range_str = spec.get('price_range')
    price_score = 0.0
    if isinstance(price_val, (int, float)) and price_range_str:
        lo, hi = P_p_parse_hyphenated_price_range_bounds(price_range_str)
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
        score += P_p_case_sensitive_attribute_score(qw, detail, a_coe, sku_coe)
    return score

def P_p_safe_rounded_heuristic_score_or_none(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        return round(P_p_composite_score(prod, q, parsed_spec=spec), 1)
    except Exception:
        return None

def P_p_coerce_value_to_optional_float(v: Any) -> float | None:
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None

def P_p_parse_json_object_from_llm_content(content: str) -> dict | None:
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

def P_p_truncate_strings_in_nested_json(value: Any, max_len: int) -> Any:
    if isinstance(value, str):
        return value[:max_len] if len(value) > max_len else value
    if isinstance(value, list):
        return [P_p_truncate_strings_in_nested_json(v, max_len) for v in value]
    if isinstance(value, dict):
        return {k: P_p_truncate_strings_in_nested_json(v, max_len) for k, v in value.items()}
    return value

def P_p_build_llm_batch_score_candidate_dict(product: dict, detail: dict | None, query_text: str) -> dict:
    det = detail or {}
    sku_options = det.get('sku_options') or {}
    query_words = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in P_p_RELEVANCE_SCORING_STOPWORDS}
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
            bounded_attrs[str(k)[:40]] = P_p_truncate_strings_in_nested_json(v, 80)
    raw_title = str(product.get('title', ''))
    title = raw_title[:200] if len(raw_title) > 200 else raw_title
    return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [P_p_truncate_strings_in_nested_json(o, 80) for o in sku_preview[:8]]}

def P_p_llm_score_listing_batch(query_text: str, candidates: list[P_p_CatalogListingDict], details: dict[str, dict], only_product_type: bool=False, model: str=P_p_INFERENCE_MODEL_REGISTRY['BACKUP_LLM_MODEL']) -> list[tuple[P_p_CatalogListingDict, float]]:
    if not candidates:
        P_p_log_agent_flow('InferenceCompletionGateway.llm_score_listing_batch', 'empty candidate list')
        return []
    if P_p_dialogue_budget_seconds_remaining() < 35.0:
        P_p_log_agent_flow('InferenceCompletionGateway.llm_score_listing_batch', 'heuristic fallback (low budget)', budget_left=round(P_p_dialogue_budget_seconds_remaining(), 1), n_candidates=len(candidates))
        return [(p, 7.0) for p in candidates if P_p_heuristic_listing_relevance_score(p, query_text) > 0]
    P_p_log_agent_flow('InferenceCompletionGateway.llm_score_listing_batch', 'scoring batch', n_candidates=len(candidates), query_preview=query_text[:80])
    payload = {'request': query_text, 'candidates': [P_p_build_llm_batch_score_candidate_dict(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    score_chain = P_p_active_llm_model_chain_for_batch_score()
    for m, _first in P_p_iter_round_robin_attempts(score_chain, P_p_INFERENCE_JUDGE_ATTEMPTS_PER_MODEL_PER_CYCLE, P_p_INFERENCE_RETRY_MAX_CYCLES):
        llm_resp = P_p_journaling_llm_inference_proxy_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': P_p_LLM_PROMPT_SCORE_CANDIDATE_BATCH}, {'role': 'user', 'content': user_content}]})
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
    scored = [(p, 7.0 if P_p_heuristic_listing_relevance_score(p, query_text) > 0 else 0.0) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return scored

def P_p_llm_elect_best_listing_from_pool(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=P_p_INFERENCE_MODEL_REGISTRY['FINAL_FALLBACK_MODEL'], *, max_candidates: int=20) -> dict | None:
    P_p_log_agent_flow('InferenceCompletionGateway.llm_elect_best_listing', 'enter', n_candidates=len(candidates), max_candidates=max_candidates, only_product_type=only_product_type)
    if P_p_dialogue_budget_seconds_remaining() < 35.0:
        P_p_log_agent_flow('InferenceCompletionGateway.llm_elect_best_listing', 'skipped (low budget)', budget_left=round(P_p_dialogue_budget_seconds_remaining(), 1))
        return None
    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    payload = {'request': query_text, 'candidates': [P_p_build_llm_batch_score_candidate_dict(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    pick_chain = P_p_active_llm_model_chain_for_pick()
    for m, _first in P_p_iter_round_robin_attempts(pick_chain, P_p_INFERENCE_JUDGE_ATTEMPTS_PER_MODEL_PER_CYCLE, P_p_INFERENCE_RETRY_MAX_CYCLES):
        result = P_p_journaling_llm_inference_proxy_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': P_p_LLM_PROMPT_JUDGE_BEST_LISTING}, {'role': 'user', 'content': user_content}]})
        if not (result and result.get('choices')):
            continue
        content = result['choices'][0].get('message', {}).get('content', '')
        parsed = P_p_parse_json_object_from_llm_content(content)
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
                P_p_attach_grounded_llm_reason_to_listing(chosen, reason, rel_score, p, det, query_text)
                return chosen
    if slice_c:
        fallback = max(slice_c, key=lambda p: P_p_heuristic_listing_relevance_score(p, query_text))
        fallback = dict(fallback)
        fallback.setdefault('_llm_relevance_score', 0.0)
        fallback.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
        return fallback
    return None

def P_p_format_dialogue_step_reasoning_text(query: str, context: dict, fallback: str, force: bool=False) -> str:
    _ = (query, context, force)
    return fallback

def P_p_find_ungrounded_terms_in_llm_reason(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
    haystack = P_p_flatten_listing_and_detail_to_search_text(product, detail)
    query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in P_p_RELEVANCE_SCORING_STOPWORDS}
    if not query_terms:
        return (True, [])
    reason_lower = (reason or '').lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    return (len(missing) == 0, missing)

def P_p_rewrite_reason_for_ungrounded_terms(original_reason: str, missing: list[str]) -> str:
    ms = ', '.join(sorted(missing))
    return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

def P_p_attach_grounded_llm_reason_to_listing(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    grounded, missing = P_p_find_ungrounded_terms_in_llm_reason(reason, product, detail, query_text)
    result_product['_llm_relevance_score'] = relevance_score
    if grounded:
        result_product['_llm_reason'] = reason
        return
    result_product['_llm_reason'] = P_p_rewrite_reason_for_ungrounded_terms(reason, missing)
    result_product['_llm_reason_ungrounded_terms'] = missing

def P_p_llm_parse_full_shopping_parameters(query: str, task_type: str) -> dict:
    sys_prompt = P_p_LLM_PARSE_PROMPT_BY_TASK_KIND.get(task_type, P_p_LLM_PROMPT_PARSE_SINGLE_PRODUCT)
    chain = P_p_active_llm_model_chain_for_parse()
    for model, _first in P_p_iter_round_robin_attempts(chain, P_p_INFERENCE_PARSE_ATTEMPTS_PER_MODEL_PER_CYCLE, P_p_INFERENCE_RETRY_MAX_CYCLES):
        result = P_p_journaling_llm_inference_proxy_client.post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': sys_prompt}, {'role': 'user', 'content': query}]})
        parsed = P_p_parse_llm_parameter_json_or_none(result, task_type)
        if parsed is not None:
            return parsed
        msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
    return P_p_build_regex_fallback_parameter_snapshot(query)

def P_p_parse_llm_parameter_json_or_none(result: dict, task_type: str) -> dict | None:
    if not result or not result.get('choices'):
        return None
    content = result['choices'][0].get('message', {}).get('content', '')
    parsed = P_p_parse_json_object_from_llm_content(content)
    if parsed is None:
        return None
    if task_type == 'product':
        return P_p_normalize_all_products_in_search_params(parsed)
    if task_type == 'shop':
        return P_p_normalize_keywords_for_shop_mode_parse(parsed)
    return parsed

def P_p_audit_selected_listing_against_spec(*, title: str, price: Any, parsed_spec: dict) -> dict:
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
            lo, hi = P_p_parse_hyphenated_price_range_bounds(str(price_range))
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

def P_p_build_leader_vs_alternate_reason(leader: dict, alt: dict, query: str='', spec: dict | None=None) -> str:
    spec = spec or {}
    parts: list[str] = []
    lead_llm = P_p_coerce_value_to_optional_float(leader.get('_llm_relevance_score'))
    alt_llm = P_p_coerce_value_to_optional_float(alt.get('_llm_relevance_score'))
    if lead_llm is not None and alt_llm is not None and (lead_llm - alt_llm > 0.01):
        parts.append(f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}")
    else:
        lead_h = P_p_coerce_value_to_optional_float(leader.get('heuristic_score'))
        alt_h = P_p_coerce_value_to_optional_float(alt.get('heuristic_score'))
        if lead_h is None or alt_h is None:
            try:
                lead_h = round(P_p_heuristic_listing_relevance_score(leader, query), 1)
                alt_h = round(P_p_heuristic_listing_relevance_score(alt, query), 1)
            except Exception:
                lead_h = alt_h = None
        if lead_h is not None and alt_h is not None and (lead_h - alt_h > 0.01):
            parts.append(f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}")
    keywords_str = str(spec.get('keywords') or query)
    qtoks = {w for w in re.findall('\\b\\w+\\b', keywords_str.lower()) if len(w) > 1 and w not in P_p_RELEVANCE_SCORING_STOPWORDS}
    if qtoks:
        lead_words = set(re.findall('\\b\\w+\\b', str(leader.get('title', '')).lower()))
        alt_words = set(re.findall('\\b\\w+\\b', str(alt.get('title', '')).lower()))
        lead_only = sorted(qtoks & lead_words - alt_words)
        if lead_only:
            parts.append(f"its title carries query term(s) {lead_only} that the alternative's title omits")
    pr_raw = spec.get('price_range')
    if pr_raw:
        lo, hi = P_p_parse_optional_price_range_to_float_bounds(str(pr_raw))
        lp = P_p_coerce_value_to_optional_float(leader.get('price'))
        ap = P_p_coerce_value_to_optional_float(alt.get('price'))
        if lp is not None and ap is not None:
            if hi is not None and ap > hi and (lp <= hi):
                parts.append(f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range")
            elif lo is not None and lp >= lo and (ap < lo):
                parts.append(f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum")
    if not parts:
        lp = P_p_coerce_value_to_optional_float(leader.get('price'))
        ap = P_p_coerce_value_to_optional_float(alt.get('price'))
        if lp is not None and ap is not None and (abs(lp - ap) > 0.01):
            parts.append(f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool")
        else:
            parts.append("the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords")
    return '; '.join(parts)

def P_p_format_single_product_comparison_clause(leader: dict, alternatives: list, query: str='', spec: dict | None=None) -> str:
    if not leader or not alternatives:
        return ''
    alt = P_p_outside_alt_listing(leader, spec, query, idx=0) or alternatives[0]
    reason = P_p_build_leader_vs_alternate_reason(leader, alt, query, spec)
    return f" I prefer pid={leader.get('product_id', '')} (price={leader.get('price')}) OVER pid={alt.get('product_id', '')} (price={alt.get('price')}) because {reason}."

def P_p_format_alternate_listing_for_narration(a: dict, query: str, spec: dict | None, *, with_title: bool=True) -> dict:
    entry: dict = {'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'heuristic_score': P_p_safe_rounded_heuristic_score_or_none(a, query, spec)}
    if with_title:
        entry['title'] = (a.get('title') or '')[:80]
    llm_sc = a.get('_llm_relevance_score')
    if llm_sc is not None:
        entry['_llm_relevance_score'] = llm_sc
    return entry

def P_p_top_alternate_listings_for_narration(leader: dict | None, pool: list, spec: dict | None, query: str, n: int=2, *, with_title: bool=True) -> list[dict]:
    if not leader or not pool:
        return []
    lead_pid = str(leader.get('product_id', '') or '')
    others = [p for p in pool if str(p.get('product_id', '') or '') != lead_pid]
    try:
        others.sort(key=lambda p: P_p_heuristic_listing_relevance_score(p, query), reverse=True)
    except Exception:
        pass
    return [P_p_format_alternate_listing_for_narration(a, query, spec, with_title=with_title) for a in others[:n]]

def P_p_classify_shopping_task_kind_from_query(query: str) -> str:
    query_lower = query.lower()
    voucher_signals = {'voucher', 'budget', 'discount'}
    if any((sig in query_lower for sig in voucher_signals)):
        return 'voucher'
    shop_keywords = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', query_lower)
    if 'shop' in query_lower and (shop_keywords is not None or P_p_MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN.search(query) is not None):
        return 'shop'
    return 'product'

def P_p_extract_keyword_tokens_from_query(text: str) -> list[str]:
    text_lower = text.lower()
    alpha_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in P_p_QUERY_TOKENIZATION_STOPWORDS]
    mixed_tokens = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text_lower)
    kw_tokens = alpha_words[:6]
    for tok in mixed_tokens[:2]:
        if tok not in kw_tokens:
            kw_tokens.append(tok)
    for num_token in re.findall('(\\d+)#', text)[:2]:
        if num_token not in kw_tokens:
            kw_tokens.append(num_token)
    return kw_tokens

def P_p_extract_price_range_phrase_from_query(text: str) -> str | None:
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

def P_p_extract_service_tags_csv_from_query(text_lower: str) -> str | None:
    svc_parts: list[str] = []
    service_signals = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
    for svc_name, markers in service_signals:
        if any((marker in text_lower for marker in markers)):
            svc_parts.append(svc_name)
    return ','.join(svc_parts) if svc_parts else None

def P_p_regex_extract_lightweight_product_spec(text: str) -> dict:
    text_lower = text.lower()
    kw_tokens = P_p_extract_keyword_tokens_from_query(text)
    keywords = ' '.join(kw_tokens) or 'product'
    return {'keywords': keywords, 'price_range': P_p_extract_price_range_phrase_from_query(text), 'service': P_p_extract_service_tags_csv_from_query(text_lower)}

def P_p_build_regex_fallback_parameter_snapshot(query: str) -> dict:
    task_type = P_p_classify_shopping_task_kind_from_query(query)
    product_text = P_p_BUDGET_OR_VOUCHER_MENTION_PATTERN.split(query)[0].strip()
    if not product_text or len(product_text) < 15:
        product_text = query
    parts = [p.strip() for p in P_p_MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN.split(product_text) if p and len(p.strip()) > 10]
    if not parts:
        parts = [query]
    products = [P_p_regex_extract_lightweight_product_spec(p) for p in parts]
    products = [s for s in products if len(s['keywords'].split()) >= 2] or products
    is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
    return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}

def P_p_normalize_keywords_for_shop_mode_parse(parsed: dict) -> dict:
    for prod in parsed.get('products', []):
        kw = prod.get('keywords')
        if not kw:
            continue
        if isinstance(kw, list):
            kw = ' '.join((str(t) for t in kw))
        prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in P_p_RELEVANCE_SCORING_STOPWORDS))
    return parsed

def P_p_build_seller_vocabulary_hyde_probe_query(spec: dict) -> str | None:
    title = str(spec.get('hypothetical_title') or '').strip()
    if not title:
        return None
    uniq = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', title.lower()) if w not in P_p_QUERY_TOKENIZATION_STOPWORDS and w not in P_p_RELEVANCE_SCORING_STOPWORDS and (len(w) > 1) and (not w.isdigit()))))
    return ' '.join(uniq[:10]) if len(uniq) >= 3 else None

def P_p_weighted_constraint_coverage_score(product: dict, detail: dict | None, constraints: dict) -> float:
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

def P_p_single_product_flow_elapsed_seconds() -> float:
    if P_p_dialogue_run_state.pipeline_start_time <= 0:
        return 0.0
    return time.monotonic() - P_p_dialogue_run_state.pipeline_start_time

def P_p_single_product_may_run_probe_by_time() -> bool:
    return P_p_single_product_flow_elapsed_seconds() < P_p_SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SECONDS

def P_p_single_product_may_finalize_by_time() -> bool:
    return P_p_single_product_flow_elapsed_seconds() < P_p_SINGLE_PRODUCT_FINALIZE_MAX_ELAPSED_SECONDS

def P_p_llm_final_judge_over_shortlisted_pool(products: list[dict], query_text: str, *, top_count: int=20, parsed_spec: dict | None=None) -> dict | None:
    if not products:
        return None
    spec = parsed_spec or {}
    pids_for_sort = [str(p.get('product_id', '') or '') for p in products if p.get('product_id')]
    details_for_sort = P_p_fetch_and_cache_catalog_product_details(pids_for_sort)
    products.sort(key=lambda p: P_p_composite_score(p, query_text, details_for_sort.get(str(p.get('product_id', '') or '')), spec), reverse=True)
    top = products[:top_count]
    if not top:
        return None
    pids = [str(p.get('product_id', '') or '') for p in top if p.get('product_id')]
    details = P_p_fetch_and_cache_catalog_product_details(pids)
    llm = P_p_llm_elect_best_listing_from_pool(query_text, top, details, only_product_type=bool(spec.get('only_product_type', False)))
    if llm is not None:
        return llm
    return max(top, key=lambda p: P_p_composite_score(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))

def P_p_llm_judge_best_from_candidate_pool(query_text: str, pool: list[dict], spec: dict) -> dict | None:
    if not pool:
        return None
    if P_p_single_product_may_finalize_by_time():
        return P_p_llm_final_judge_over_shortlisted_pool(pool, query_text, top_count=20, parsed_spec=spec)
    pids = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
    details = P_p_fetch_and_cache_catalog_product_details(pids)
    q_for_heur = str(spec.get('keywords') or query_text)
    return max(pool, key=lambda p: P_p_composite_score(p, q_for_heur, details.get(str(p.get('product_id', '') or '')), spec))

def P_p_build_task_intro_narration_fallback(task_type: str, ctx: 'DialogueRunContext', keyword_list: list, price_list: list, service_list: list) -> str:
    base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
    if task_type == 'shop':
        return base + ' Next: same-shop flow runs per-spec catalog retrieval, `llm_score_listing_batch` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
    if task_type == 'voucher':
        return base + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
    if task_type == 'product':
        return base + ' Next: single-product flow searches, judges, and may broaden before recommending.'
    return base

def P_p_run_fast_accept_verification_probes(ctx, spec: dict, catalog_search_params: dict, best: dict, judge_relevance_score: float, unique: list[dict], seen: set[str]) -> None:
    hyde_q = P_p_build_seller_vocabulary_hyde_probe_query(spec)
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
    rv = P_p_invoke_sandbox_tool_with_gap_and_retry('find_product', verify_params)
    P_p_merge_find_product_into_candidate_pool(rv, unique, seen)
    adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (rv or {}).get('result', [])[:3]]
    new_count = len((rv or {}).get('result', []))
    think_v = P_p_format_dialogue_step_reasoning_text(ctx.query, {'search_query': verify_params.get('q', ''), 'adaptation': adapt_note, 'phase1_judge_score': judge_relevance_score, 'phase1_pick': {'product_id': str(best.get('product_id', '') or ''), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(unique)}, fallback=f"Fast-accept pick (pid {best.get('product_id', '')}, score {judge_relevance_score:.1f}). Verification probe: {adapt_note}. Returned {new_count} candidates; top: {adapted_top}. Pool now {len(unique)}.")
    P_p_append_dialogue_step_tool_results(ctx, think_v, [rv])

def P_p_apply_structured_attribute_coverage_gate(spec: dict, best: dict | None, scored_candidates: list[tuple[dict, float]] | None) -> dict | None:
    constraints = spec.get('constraints') or {}
    if not (best and isinstance(constraints, dict) and (len(constraints) >= 2) and scored_candidates):
        return best
    best_pid = str(best.get('product_id', '') or '')
    best_cov = P_p_weighted_constraint_coverage_score(best, P_p_dialogue_run_state.product_detail_cache.get(best_pid), constraints)
    judge_now = float(best.get('_llm_relevance_score') or 0.0)
    if judge_now < 8.0 and best_cov < 0.3:
        challenger: tuple[dict, float, float] | None = None
        for cand, sc in scored_candidates[:10]:
            cand_pid = str(cand.get('product_id', '') or '')
            if cand_pid == best_pid or sc < 6.0:
                continue
            cov = P_p_weighted_constraint_coverage_score(cand, P_p_dialogue_run_state.product_detail_cache.get(cand_pid), constraints)
            if cov - best_cov < 0.3:
                continue
            if challenger is None or cov > challenger[1] or (cov == challenger[1] and sc > challenger[2]):
                challenger = (cand, cov, sc)
        if challenger is not None:
            return challenger[0]
    return best

def P_p_run_single_product_task_branch(ctx, params: dict) -> None:
    P_p_SingleProductRecommendationFlow(ctx, params).execute_recommendation_flow()

def P_p_dispatch_task_to_branch_handler(ctx: 'p_DialogueRunContext', task_type: str, params: dict) -> None:
    P_p_run_single_product_task_branch(ctx, params)

def P_p_execute_dialogue_from_parsed_parameters(ctx: 'DialogueRunContext') -> None:
    P_p_log_agent_flow('ShoppingDialogueOrchestrator', 'execute_dialogue enter', query=ctx.query[:100])
    task_type = P_p_classify_shopping_task_kind_from_query(ctx.query)
    P_p_log_agent_flow('ShoppingDialogueOrchestrator', 'task classified', task_type=task_type)
    params = P_p_llm_parse_full_shopping_parameters(ctx.query, task_type)
    P_p_log_agent_flow('ShoppingDialogueOrchestrator', 'parameters parsed', n_products=len(params.get('products') or []), has_voucher=bool(params.get('voucher')))
    products_info = params.get('products', [])
    keyword_list = [e.get('keywords') or e.get('q', '') for e in products_info]
    price_list = [e.get('price_range') for e in products_info]
    service_list = [e.get('service') for e in products_info]
    init_fallback = P_p_build_task_intro_narration_fallback(task_type, ctx, keyword_list, price_list, service_list)
    init_ctx: dict = {'keywords': keyword_list, 'price_constraints': price_list, 'service_filters': service_list}
    if products_info and bool(products_info[0].get('only_product_type')):
        init_ctx['only_product_type'] = True
        init_ctx['only_product_type_reason'] = P_p_ONLY_PRODUCT_TYPE_SEARCH_NOTE
    if params.get('voucher'):
        voucher_info = params['voucher']
        init_ctx['budget_constraint'] = {'discount_type': voucher_info.get('discount_type'), 'discount_value': voucher_info.get('discount_value'), 'threshold': voucher_info.get('threshold'), 'cap': voucher_info.get('cap'), 'budget': voucher_info.get('budget')}
    P_p_append_dialogue_step_tool_results(ctx, P_p_format_dialogue_step_reasoning_text(ctx.query, init_ctx, fallback=init_fallback), [])
    P_p_dispatch_task_to_branch_handler(ctx, task_type, params)

def P_p_append_dialogue_step_tool_results(ctx, think: str, tool_results: list, response: str='') -> None:
    compact = [P_p_compact_find_product_tool_result_for_trace(tc) for tc in tool_results or []]
    ctx.steps.append(create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1))

def P_p_finalize_dialogue_product_recommendation(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
    P_p_log_agent_flow('ShoppingDialogueOrchestrator.finalize', 'recommend and terminate', product_ids=product_ids, status=status, has_think=bool(think))
    fmt_ids = P_p_join_product_ids_as_csv_ordered(product_ids)
    qprev = str(getattr(ctx, 'query', '') or '')[:240]
    rec = P_p_invoke_sandbox_tool_with_gap_and_retry('recommend_product', {'product_ids': fmt_ids})
    term = P_p_invoke_sandbox_tool_with_gap_and_retry('terminate', {'status': status})
    if not think:
        reason_part = f'{llm_reason} ' if llm_reason else ''
        fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
        narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
        if llm_reason:
            narrate_ctx['llm_reason'] = llm_reason
        think = P_p_format_dialogue_step_reasoning_text(ctx.query, narrate_ctx, fallback=fb, force=True)
    P_p_append_dialogue_step_tool_results(ctx, think, [rec, term], 'Done.')

def P_p_append_single_product_alternatives_step(ctx, leader: dict | None, pool: list, spec: dict | None, n_alts: int=3) -> None:
    if not leader or not pool:
        return
    lead_pid = str(leader.get('product_id', ''))
    lead_heur = P_p_safe_rounded_heuristic_score_or_none(leader, ctx.query, spec)
    others = [p for p in pool if str(p.get('product_id', '')) != lead_pid]
    try:
        others = sorted(others, key=lambda p: P_p_composite_score(p, ctx.query, parsed_spec=spec), reverse=True)
    except Exception:
        pass
    alts = [{'product_id': str(a.get('product_id', '')), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': P_p_safe_rounded_heuristic_score_or_none(a, ctx.query, spec)} for a in others[:n_alts]]
    step_data = {'weighing': {'leader': {'product_id': lead_pid, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', ''), 'relevance_score': leader.get('_llm_relevance_score', 0)}, 'alternatives': alts}, 'query_constraints': {'keywords': (spec or {}).get('keywords'), 'price_range': (spec or {}).get('price_range'), 'service': (spec or {}).get('service')}}
    alts_fmt = ', '.join((f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}" for a in alts)) or 'none'
    _outside = P_p_outside_alt_listing(leader, spec, ctx.query, idx=0)
    if _outside:
        top_alt = {'product_id': str(_outside.get('product_id', '')), 'title': (_outside.get('title') or '')[:80], 'price': _outside.get('price'), 'heuristic_score': P_p_safe_rounded_heuristic_score_or_none(_outside, ctx.query, spec)}
        _alt_for_reason = _outside
    else:
        top_alt = alts[0] if alts else None
        _alt_for_reason = others[0] if others else None
    prefer = ''
    if top_alt:
        reason = P_p_build_leader_vs_alternate_reason(leader, _alt_for_reason, ctx.query, spec)
        prefer = f" I prefer pid={lead_pid} (price={leader.get('price')}, score={lead_heur}) OVER pid={top_alt['product_id']} (price={top_alt['price']}, score={top_alt['heuristic_score']}) because {reason}."
    fb = f"I am weighing the top candidates. The current leader is product_id={lead_pid}, price={leader.get('price')}, heuristic_score={lead_heur}. LLM reason: {leader.get('_llm_reason', '')}. Alternatives considered: {alts_fmt}.{prefer}"
    P_p_append_dialogue_step_tool_results(ctx, P_p_format_dialogue_step_reasoning_text(ctx.query, step_data, fallback=fb), [])

def P_p_find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    P_p_log_agent_flow('sandbox.find_product', 'search', q=q[:80], page=page, shop_id=shop_id, price=price, service=service)
    p = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
    if p.get('sort') == 'default':
        p.pop('sort')
    norm_svc = P_p_normalize_catalog_service_csv_filter(p.get('service'))
    if norm_svc is not None:
        p['service'] = norm_svc
    elif 'service' in p:
        p.pop('service')
    result = P_p_catalog_http_get_rate_limit('/search/find_product', p) or []
    if not result and p.get('service'):
        retry = dict(p)
        retry.pop('service', None)
        result = P_p_catalog_http_get_rate_limit('/search/find_product', retry) or []
        P_p_log_agent_flow('sandbox.find_product', 'retry without service filter', n_results=len(result))
    P_p_log_agent_flow('sandbox.find_product', 'done', n_results=len(result))
    return result

def P_p_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
    P_p_log_agent_flow('sandbox.calculate_voucher', 'compute', voucher_type=voucher_type, discount_value=discount_value, threshold=threshold, budget=budget, cap=cap)
    try:
        prices = [float(x.strip()) for x in str(product_prices).split(',')]
    except ValueError:
        P_p_log_agent_flow('sandbox.calculate_voucher', 'invalid product_prices', raw=product_prices)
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
    P_p_log_agent_flow('sandbox.calculate_voucher', 'result', total_before=out['total_before'], discount_amount=out['discount_amount'], total_after=out['total_after'], voucher_applied=out['voucher_applied'], within_budget=out['within_budget'])
    return out

def P_p_recommend_product(product_ids: str) -> str:
    P_p_log_agent_flow('sandbox.recommend_product', 'emit', product_ids=product_ids)
    return f'Having recommended the products to the user: {product_ids}.'

def P_p_terminate(status: str='success') -> str:
    P_p_log_agent_flow('sandbox.terminate', 'emit', status=status)
    return f'The interaction has been completed with status: {status}'

def P_p_agent_main(problem_data: dict) -> list[dict]:
    P_p_log_agent_flow('agent_main', 'invoked', query=str(problem_data.get('query', ''))[:120])
    ctx = P_p_DialogueRunContext()

    def execute_shopping_dialogue_pipeline(ctx: 'DialogueRunContext', problem_data: dict) -> list[dict]:
        P_p_log_agent_flow('ShoppingDialogueOrchestrator.pipeline', 'enter', query=str(problem_data.get('query', ''))[:120])
        P_p_dialogue_run_state.reset_for_run()
        P_p_reservoir_reset()
        P_p_clear_thread_local_http_journal()
        ctx.steps = []
        ctx.query = problem_data.get('query', '')
        try:
            P_p_execute_dialogue_from_parsed_parameters(ctx)
        except Exception:
            P_p_log_agent_flow('ShoppingDialogueOrchestrator.pipeline', 'unhandled exception; failure finalise')
            try:
                P_p_finalize_dialogue_product_recommendation(ctx, [P_p_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure')
            except Exception:
                ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, len(ctx.steps) + 1))
        if not ctx.steps:
            ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, 1))
        P_p_merge_http_journal_into_first_dialogue_step(ctx.steps)
        P_p_log_agent_flow('ShoppingDialogueOrchestrator.pipeline', 'complete', n_steps=len(ctx.steps), budget_seconds_left=round(P_p_dialogue_budget_seconds_remaining(), 1))
        return ctx.steps
    return execute_shopping_dialogue_pipeline(ctx, problem_data)

def P_agent_main(problem_data: dict) -> list[dict]:
    register_tool('find_product', P_p_find_product)
    register_tool('calculate_voucher', P_p_calculate_voucher)
    register_tool('recommend_product', P_p_recommend_product)
    register_tool('terminate', P_p_terminate)
    return P_p_agent_main(problem_data)
import json
import re
import time
import threading
import dataclasses
from dataclasses import dataclass
from collections import defaultdict
from collections.abc import Sequence
from os import getenv
from typing import Any, Callable, TypeVar
from typing import NamedTuple as _NamedTuple
from urllib.parse import quote_plus
from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call

class S_AgentConfigRegistry:
    ListingRow = dict[str, Any]
    SpecEntry = dict[str, Any]
    _RX_MULTI_SPLIT = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
    _RX_BUDGET_ANCHOR = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
    RANK_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
    SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS: frozenset[int] = frozenset()
    ELECTOR_NULL_PIDS: frozenset[str] = frozenset({'', 'none', 'null', '0', 'undefined', 'n/a'})
    ONLY_TYPE_NOTE: str = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
    _PROMPT_PREAMBLE = 'Input format: a JSON object with:\n  * "query" ? the raw user request (always present).\n  * "regex_hints" (optional) ? deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) ? catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals ? your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
    PROMPT_BATCH_SCORER = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" ? any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant ? do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
    PROMPT_ITEM_JUDGE = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for ? compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 ? every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 ? every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 ? most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 ? core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 ? partial product-type match with multiple misses.\n  0-1 ? wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
    _ACL_EVENT_FIELDS = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
    _LLM_NOISE_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = ((re.compile('<think(?:ing)?>.*?</think(?:ing)?>', re.DOTALL | re.IGNORECASE), ''), (re.compile('<reasoning>.*?</reasoning>', re.DOTALL | re.IGNORECASE), ''), (re.compile('```json?\\s*|```\\s*'), ''))
    _RICHNESS_SENTINEL = 10000
    _PRODUCT_TASK_PROBE_CAP = 99999999.0

class S_AclOperations:

    def _acl_extract_pids(path: str, response: Any) -> list[str]:
        return S_ProxyTraceBuffer._extract_product_ids(path, response)

    def _acl_get_events() -> list[dict]:
        return S__PROXY_TRACE._events()

    def _acl_extract_usage(response: Any) -> tuple[int | None, dict | None]:
        return S_ProxyTraceBuffer._extract_usage(response)

    def _acl_record(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        S__PROXY_TRACE.record(kind, method, path, elapsed_ms, response, params=params, json_data=json_data)

class S_BuildOperations:

    def _build_candidate(product: dict, detail: dict | None, query_text: str) -> dict:
        det = detail or {}
        query_words = S_SharedSupportRoutines._candidate_query_word_set(query_text)
        sku_options = det.get('sku_options') or {}
        ranked_opts = S_SharedSupportRoutines._rank_sku_options_for_query_overlap(sku_options, query_words)
        sku_preview = S_SharedSupportRoutines._dedupe_top_sku_dicts_ranked(ranked_opts)
        bounded_attrs = S_SharedSupportRoutines._bounded_attribute_blob(det.get('attributes') or {})
        raw_title = str(product.get('title', ''))
        title = raw_title[:200] if len(raw_title) > 200 else raw_title
        return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [S_SharedSupportRoutines._clip_strings(o, 80) for o in sku_preview[:8]]}

    def _build_margin_pools(products: list[dict], n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], query: str, floor_score: float, *, shop_id: str | None=None) -> tuple[list[dict | None], list]:
        all_calls: list = []
        pools: list[dict | None] = []
        for sidx in range(n_specs):
            spec = products[sidx]
            band = S_SharedSupportRoutines._marginal_band(sidx, n_specs, threshold, allowed_total, minima, maxima, spec.get('price_range'))
            if band is None:
                pools.append(None)
                continue
            search_q = spec.get('query') or spec.get('keywords') or query
            if shop_id:
                hits, calls = S_SharedSupportRoutines._fetch_shop_band_hits(spec, band[0], band[1], shop_id, limit=20)
            else:
                hits, calls = S_SharedSupportRoutines._fetch_band_hits(spec, band[0], band[1], limit=20)
            all_calls.extend(calls)
            if not hits:
                pools.append(None)
                continue
            pids = [str(p.get('product_id', '')) for p in hits if p.get('product_id')]
            details = S_CatalogAccessCoordinator.hydrate_details(pids)
            scored_raw = S__score_listings(search_q, hits, details, only_product_type=bool(spec.get('only_product_type', False)))
            scored_pairs: list[tuple[dict, float]] = []
            for pr, sc in scored_raw:
                row = dict(pr)
                row['_llm_relevance_score'] = float(sc)
                scored_pairs.append((row, float(sc)))
            filtered_pairs = [(p, s) for p, s in scored_pairs if s >= floor_score]
            pools.append({'scored': scored_pairs, 'filtered': filtered_pairs, 'raw': [dict(x) for x in hits], 'band': {'floor': float(band[0]), 'ceiling': float(band[1])}})
        return (pools, all_calls)

    def _build_init_fallback(task_type: str, ctx: '_PipeCtx', keyword_list: list, price_list: list, service_list: list) -> str:
        base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
        if task_type == 'shop':
            return base + ' Next: same-shop flow runs per-spec catalog retrieval, `_score_listings` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.'
        if task_type == 'voucher':
            return base + ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].'
        if task_type == 'product':
            return base + ' Next: single-product flow searches, judges, and may broaden before recommending.'
        return base

    def _m_build_concrete_comparison_reason(leader: dict, alt: dict, query: str='', spec: dict | None=None) -> str:
        spec = spec or {}
        parts: list[str] = []
        lead_llm = S_SharedSupportRoutines._coerce_optional_float(leader.get('_llm_relevance_score'))
        alt_llm = S_SharedSupportRoutines._coerce_optional_float(alt.get('_llm_relevance_score'))
        if lead_llm is not None and alt_llm is not None and (lead_llm - alt_llm > 0.01):
            parts.append(f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}")
        else:
            lead_h = S_SharedSupportRoutines._coerce_optional_float(leader.get('heuristic_score'))
            alt_h = S_SharedSupportRoutines._coerce_optional_float(alt.get('heuristic_score'))
            if lead_h is None or alt_h is None:
                try:
                    lead_h = round(S__heuristic_score(leader, query), 1)
                    alt_h = round(S__heuristic_score(alt, query), 1)
                except Exception:
                    lead_h = alt_h = None
            if lead_h is not None and alt_h is not None and (lead_h - alt_h > 0.01):
                parts.append(f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}")
        keywords_str = str(spec.get('keywords') or query)
        qtoks = {w for w in re.findall('\\b\\w+\\b', keywords_str.lower()) if len(w) > 1 and w not in S_AgentConfigRegistry.RANK_STOPWORDS}
        if qtoks:
            lead_words = set(re.findall('\\b\\w+\\b', str(leader.get('title', '')).lower()))
            alt_words = set(re.findall('\\b\\w+\\b', str(alt.get('title', '')).lower()))
            lead_only = sorted(qtoks & lead_words - alt_words)
            if lead_only:
                parts.append(f"its title carries query term(s) {lead_only} that the alternative's title omits")
        pr_raw = spec.get('price_range')
        if pr_raw:
            lo, hi = S_ParseOperations._parse_price_opt(str(pr_raw))
            lp = S_SharedSupportRoutines._coerce_optional_float(leader.get('price'))
            ap = S_SharedSupportRoutines._coerce_optional_float(alt.get('price'))
            if lp is not None and ap is not None:
                if hi is not None and ap > hi and (lp <= hi):
                    parts.append(f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range")
                elif lo is not None and lp >= lo and (ap < lo):
                    parts.append(f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum")
        if not parts:
            lp = S_SharedSupportRoutines._coerce_optional_float(leader.get('price'))
            ap = S_SharedSupportRoutines._coerce_optional_float(alt.get('price'))
            if lp is not None and ap is not None and (abs(lp - ap) > 0.01):
                parts.append(f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool")
            else:
                parts.append("the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords")
        return '; '.join(parts)

    def _build_find_params(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
        p: dict[str, Any] = {'q': quote_plus(query), 'page': page}
        if shop_id:
            p['shop_id'] = shop_id
        if price:
            p['price'] = price
        if sort and sort != 'default':
            p['sort'] = sort
        svc = S_SharedSupportRoutines._normalise_service(service)
        if svc:
            p['service'] = svc
        return p

class S_CleanOperations:

    def _clean_keywords(text: str | None) -> str:
        if not text:
            return S_DEFAULT_QUERY
        unique_tokens = list(dict.fromkeys((tok for tok in text.lower().split() if tok not in S_AgentConfigRegistry.RANK_STOPWORDS)))
        return ' '.join(unique_tokens) if unique_tokens else S_DEFAULT_QUERY

    def _clean_shop_keywords(parsed: dict) -> dict:
        for prod in parsed.get('products', []):
            kw = prod.get('keywords')
            if not kw:
                continue
            if isinstance(kw, list):
                kw = ' '.join((str(t) for t in kw))
            prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in S_AgentConfigRegistry.RANK_STOPWORDS))
        return parsed

    def _clean_search_params(params: dict) -> dict:
        out = dict(params)
        raw_products = out.get('products') or []
        cleaned_products = [S_CleanOperations._clean_product_entry(p) for p in raw_products if isinstance(p, dict)]
        if cleaned_products:
            out['products'] = cleaned_products
        return out

    def _clean_product_entry(prod: dict) -> dict:
        cleaned = dict(prod)
        for field in ('keywords', 'q'):
            if field in cleaned:
                cleaned[field] = S_CleanOperations._clean_keywords(cleaned.get(field))
        return cleaned

class S_ParseOperations:

    def _parse_llm_params_response(result: dict, task_type: str) -> dict | None:
        if not result or not result.get('choices'):
            return None
        content = result['choices'][0].get('message', {}).get('content', '')
        parsed = S_ParseOperations._parse_json_str(content)
        if parsed is None:
            return None
        if task_type == 'product':
            return S_CleanOperations._clean_search_params(parsed)
        if task_type == 'shop':
            return S_CleanOperations._clean_shop_keywords(parsed)
        return parsed

    def _parse_price_str(price_range: str) -> tuple:
        if not price_range or not isinstance(price_range, str):
            return (None, None)
        left_raw, sep, right_raw = price_range.partition('-')
        if not sep:
            return (None, None)
        left, right = (left_raw.strip(), right_raw.strip())
        return (S_SharedSupportRoutines._float_or_none(left) if left else None, S_SharedSupportRoutines._float_or_none(right) if right else None)

    def _parse_price_opt(price_range: str | None) -> tuple[float | None, float | None]:
        if not price_range:
            return (None, None)
        s = str(price_range).strip()
        if '-' not in s:
            v = S_SharedSupportRoutines._float_or_none(s)
            return (None, v) if v is not None else (None, None)
        sep_idx = s.index('-')
        lo_part, hi_part = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
        return (S_SharedSupportRoutines._float_or_none(lo_part) if lo_part else None, S_SharedSupportRoutines._float_or_none(hi_part) if hi_part else None)

    def _parse_json_str(content: str) -> dict | None:
        cleaned = S_SharedSupportRoutines._strip_llm_json_wrappers(content)
        parsed = S_SharedSupportRoutines._loads_dict_fast(cleaned)
        if parsed is not None:
            return parsed
        parsed = S_SharedSupportRoutines._loads_first_balanced_object(cleaned)
        if parsed is not None:
            return parsed
        return S_SharedSupportRoutines._loads_greedy_brace_object(content)

class S_ProductOperations:

    def _product_elapsed_sec() -> float:
        if S__pipeline_start <= 0:
            return 0.0
        return time.monotonic() - S__pipeline_start

    def _product_probe_time_ok() -> bool:
        return S_ProductOperations._product_elapsed_sec() < S_PRODUCT_PROBE_ELAPSED_MAX

    def _product_finalise_time_ok() -> bool:
        return S_ProductOperations._product_elapsed_sec() < S_PRODUCT_FINALISE_ELAPSED_MAX

    def _product_verification_probe(ctx, spec: dict, api_p: dict, best: dict, jscore: float, unique: list[dict], seen: set[str]) -> None:
        hyde_q = S_SharedSupportRoutines._seller_hyde_query(spec)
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
        rv = S_SharedSupportRoutines._call_api('find_product', verify_params)
        S_SharedSupportRoutines._absorb_hit(rv, unique, seen)
        adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (rv or {}).get('result', [])[:3]]
        new_count = len((rv or {}).get('result', []))
        think_v = S_SharedSupportRoutines._narrate_step(ctx.query, {'search_query': verify_params.get('q', ''), 'adaptation': adapt_note, 'phase1_judge_score': jscore, 'phase1_pick': {'product_id': str(best.get('product_id', '') or ''), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(unique)}, fallback=f"Fast-accept pick (pid {best.get('product_id', '')}, score {jscore:.1f}). Verification probe: {adapt_note}. Returned {new_count} candidates; top: {adapted_top}. Pool now {len(unique)}.")
        S_PipeOperations._pipe_append_step(ctx, think_v, [rv])

    def _product_row_matching_elector(best_pid: str, slice_c: list, details: dict[str, dict], query_text: str, reason: str, rel_score: float) -> dict | None:
        for p in slice_c:
            if str(p.get('product_id', '')).strip() == best_pid:
                chosen = dict(p)
                det = details.get(str(p.get('product_id', '')))
                S_SharedSupportRoutines._ground_reason(chosen, reason, rel_score, p, det, query_text)
                return chosen
        return None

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

    def _product_apply_coverage_gate(spec: dict, best: dict | None, scored_candidates: list[tuple[dict, float]] | None) -> dict | None:
        constraints = spec.get('constraints') or {}
        if not (best and isinstance(constraints, dict) and (len(constraints) >= 2) and scored_candidates):
            return best
        best_pid = str(best.get('product_id', '') or '')
        best_cov = S_SharedSupportRoutines._attr_coverage(best, S__detail_cache.get(best_pid), constraints)
        judge_now = float(best.get('_llm_relevance_score') or 0.0)
        if judge_now < 8.0 and best_cov < 0.3:
            challenger: tuple[dict, float, float] | None = None
            for cand, sc in scored_candidates[:20]:
                cand_pid = str(cand.get('product_id', '') or '')
                if cand_pid == best_pid or sc < 6.0:
                    continue
                cov = S_SharedSupportRoutines._attr_coverage(cand, S__detail_cache.get(cand_pid), constraints)
                if cov - best_cov < 0.3:
                    continue
                if challenger is None or cov > challenger[1] or (cov == challenger[1] and sc > challenger[2]):
                    challenger = (cand, cov, sc)
            if challenger is not None:
                return challenger[0]
        return best

    def _product_final_judge_over_top(products: list[dict], query_text: str, *, top_count: int=20, parsed_spec: dict | None=None) -> dict | None:
        if not products:
            return None
        spec = parsed_spec or {}
        top = sorted(products, key=lambda p: S_SharedSupportRoutines._composite_score(p, query_text, None, spec), reverse=True)[:top_count]
        if not top:
            return None
        pids = [str(p.get('product_id', '') or '') for p in top if p.get('product_id')]
        details = S_SharedSupportRoutines._load_details(pids)
        llm = S__elect_best(query_text, top, details, only_product_type=bool(spec.get('only_product_type', False)))
        if llm is not None:
            return llm
        return max(top, key=lambda p: S_SharedSupportRoutines._composite_score(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))

    def _product_judge_pool(query_text: str, pool: list[dict], spec: dict) -> dict | None:
        if not pool:
            return None
        if S_ProductOperations._product_finalise_time_ok():
            return S_ProductOperations._product_final_judge_over_top(pool, query_text, top_count=20, parsed_spec=spec)
        pids = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
        details = S_SharedSupportRoutines._load_details(pids)
        q_for_heur = str(spec.get('keywords') or query_text)
        return max(pool, key=lambda p: S_SharedSupportRoutines._composite_score(p, q_for_heur, details.get(str(p.get('product_id', '') or '')), spec))

    def _product_task_floor_ceiling(primary: dict) -> tuple[tuple[float, float] | None, list]:
        minima, maxima, probe_calls = S_SharedSupportRoutines._probe_edges_base([primary], S_AgentConfigRegistry._PRODUCT_TASK_PROBE_CAP, shop_id=None)
        mn = float(minima[0]) if minima else 0.0
        mx = float(maxima[0]) if maxima else mn
        if mx < mn:
            mn, mx = (mx, mn)
        band = S_SharedSupportRoutines._clip_band(mn, mx, primary.get('price_range'))
        if band is not None:
            fl, ci = band
            return (band, probe_calls)
        if mx > mn:
            return ((mn, mx), probe_calls)
        po_lo, po_hi = S_ParseOperations._parse_price_opt(primary.get('price_range'))
        if po_lo is not None or po_hi is not None:
            lo = float(po_lo or 0.0)
            hi = float(po_hi or max(lo, S_AgentConfigRegistry._PRODUCT_TASK_PROBE_CAP))
            if hi >= lo - 1e-09:
                return ((lo, hi), probe_calls)

    def _m_product_pick_best(query_text: str, pool: list[dict], spec: dict) -> dict | None:
        if not pool:
            return None
        ranked = sorted(pool, key=lambda p: S_SharedSupportRoutines._composite_score(p, query_text, None, spec), reverse=True)[:S_PRODUCT_TASK_SHORTLIST]
        pids = [str(p.get('product_id', '') or '') for p in ranked if p.get('product_id')]
        details = S_SharedSupportRoutines._load_details(pids)
        heur_best = max(ranked, key=lambda p: S_SharedSupportRoutines._composite_score(p, query_text, details.get(str(p.get('product_id', '') or '')), spec))
        chosen = S_SharedSupportRoutines._elect_best_with_self_consistency(query_text, ranked, details, only_product_type=bool(spec.get('only_product_type', False)))
        if chosen is None:
            return heur_best
        try:
            jscore = float(chosen.get('_llm_relevance_score', 0) or 0.0)
        except (TypeError, ValueError):
            jscore = 0.0
        if jscore < S_LOW_JUDGE_SCORE:
            return heur_best
        return chosen

class S_SharedSupportRoutines:

    def _candidate_query_word_set(query_text: str) -> set[str]:
        return {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in S_AgentConfigRegistry.RANK_STOPWORDS}

    def _probe_edges_base(products: list, allowed_total: float, *, shop_id: str | None) -> tuple[list[float], list[float], list]:
        minima: list[float] = []
        maxima: list[float] = []
        calls: list = []
        scoped_shop_id = str(shop_id) if shop_id is not None else None
        price_window = f'1-{allowed_total:.0f}'
        for spec in products:
            params = S_SharedSupportRoutines._spec_to_query(spec, include_price=False)
            scoped_params = dict(params)
            if scoped_shop_id is not None:
                scoped_params['shop_id'] = scoped_shop_id
            for sort_key, output in (('priceasc', minima), ('pricedesc', maxima)):
                response = S_SharedSupportRoutines._call_api('find_product', {**scoped_params, 'price': price_window, 'sort': sort_key, 'page': 1})
                calls.append(response)
                first_hit = (response.get('result') or [None])[0]
                output.append(float(first_hit.get('price', 0)) if first_hit else 0.0)
        return (minima, maxima, calls)

    def _regex_param_snapshot(query: str) -> dict:
        task_type = S_SharedSupportRoutines._route_task_kind(query)
        product_text = S_AgentConfigRegistry._RX_BUDGET_ANCHOR.split(query)[0].strip()
        if not product_text or len(product_text) < 15:
            product_text = query
        parts = [p.strip() for p in S_AgentConfigRegistry._RX_MULTI_SPLIT.split(product_text) if p and len(p.strip()) > 10]
        if not parts:
            parts = [query]
        products = [S_SharedSupportRoutines._re_spec(p) for p in parts]
        products = [s for s in products if len(s['keywords'].split()) >= 2] or products
        is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
        return {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}

    def _check_reason_refs(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
        haystack = S_ProductOperations._product_detail_text(product, detail)
        query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in S_AgentConfigRegistry.RANK_STOPWORDS}
        if not query_terms:
            return (True, [])
        reason_lower = (reason or '').lower()
        claimed = {t for t in query_terms if t in reason_lower}
        missing = [t for t in claimed if t not in haystack]
        return (len(missing) == 0, missing)

    @Tool
    def find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
        p = {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}
        if p.get('sort') == 'default':
            p.pop('sort')
        norm_svc = S_SharedSupportRoutines._normalise_service(p.get('service'))
        if norm_svc is not None:
            p['service'] = norm_svc
        elif 'service' in p:
            p.pop('service')
        result = S_SharedSupportRoutines._rate_limited_search_get('/search/find_product', p) or []
        if not result and p.get('service'):
            retry = dict(p)
            retry.pop('service', None)
            result = S_SharedSupportRoutines._rate_limited_search_get('/search/find_product', retry) or []
        S__reservoir_note_rows(result)
        return result

    def _trace_reset() -> None:
        S__PROXY_TRACE.reset()

    def _sanitise_reason(original_reason: str, missing: list[str]) -> str:
        ms = ', '.join(sorted(missing))
        return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

    def _flatten_attribute_blob_into(acc_tokens: list[str], acc_exact: set[str], attributes: Any) -> None:
        for key, values in (attributes or {}).items():
            acc_tokens.append(key.replace('_', ' '))
            for value in values if isinstance(values, list) else [values]:
                text = str(value).strip().lower()
                acc_tokens.append(text)
                acc_exact.add(text)

    def _safe_score(prod: dict, q: str, spec: dict | None) -> float | None:
        try:
            return round(S_SharedSupportRoutines._composite_score(prod, q, parsed_spec=spec), 1)
        except Exception:
            return None

    def _pid_list(rows: list) -> list[str]:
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

    def _seller_hyde_query(spec: dict) -> str | None:
        title = str(spec.get('hypothetical_title') or '').strip()
        if not title:
            return None
        uniq = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', title.lower()) if w not in S_PARSE_STOPWORDS and w not in S_AgentConfigRegistry.RANK_STOPWORDS and (len(w) > 1) and (not w.isdigit()))))
        return ' '.join(uniq[:10]) if len(uniq) >= 3 else None

    def _narrate_step(query: str, context: dict, fallback: str, force: bool=False) -> str:
        _ = (query, context, force)
        return fallback

    def _heuristic_top(products: list, query_text: str, top_count: int=20, prefer_cheaper: bool=False, parsed_spec: dict=None) -> dict | None:
        if not products:
            return None
        parsed = parsed_spec or {}
        top = sorted(products, key=lambda item: S_SharedSupportRoutines._composite_score(item, query_text, parsed_spec=parsed), reverse=True)[:top_count]
        pids = [str(item.get('product_id', '')) for item in top if item.get('product_id')]
        details = S_SharedSupportRoutines._load_details(pids)
        if not top:
            return None
        llm_choice = S__elect_best(query_text, top, details, only_product_type=bool(parsed.get('only_product_type', False)))
        if llm_choice is not None:
            return llm_choice
        return max(top, key=lambda item: S_SharedSupportRoutines._composite_score(item, query_text, details.get(str(item.get('product_id', ''))), parsed_spec=parsed))

    def _shrink_items(items: list) -> list:
        return [{'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))} for item in items[:S_RESULT_TRIM_MAX] if isinstance(item, dict)]

    def _loads_greedy_brace_object(original: str) -> dict | None:
        brace_match = re.search('\\{.*\\}', original, re.DOTALL)
        if not brace_match:
            return None
        return S_SharedSupportRoutines._loads_dict_fast(brace_match.group())

    def _merged_pids(id_lists: list[list[str]]) -> list[str]:
        seen: set[str] = set()
        result: list[str] = []
        for pid in (str(v).strip() for grp in id_lists or [] for v in grp or []):
            if pid and pid not in seen:
                seen.add(pid)
                result.append(pid)
        return result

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

    def _normalise_service(service: str | None) -> str | None:
        if not service:
            return service
        if service == 'default':
            return None
        parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
        return ','.join(parts) or None

    def _gather_result_ids(find_results: list[dict]) -> list[str]:
        seen: set[str] = set()
        out: list[str] = []
        for resp in find_results or []:
            for prod in resp.get('result') or []:
                pid = str(prod.get('product_id', '')).strip()
                if pid and pid not in seen:
                    seen.add(pid)
                    out.append(pid)
        return out

    def _fetch_band_hits(spec: dict, floor: float, ceiling: float, limit: int=20) -> tuple[list, list]:
        return S_SharedSupportRoutines._fetch_band_hits_base(spec, floor, ceiling, limit=limit, shop_id=None)

    def _item_judge_user_json(query_text: str, slice_c: list, details: dict[str, dict], only_product_type: bool) -> str:
        payload = {'request': query_text, 'candidates': [S_BuildOperations._build_candidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
        return json.dumps(payload, ensure_ascii=False)

    def _coerce_optional_float(v: Any) -> float | None:
        try:
            return float(v) if v is not None else None
        except (TypeError, ValueError):
            return None

    @Tool
    def calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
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

    def _m_alt_entry_for_narration(a: dict, query: str, spec: dict | None, *, with_title: bool=True) -> dict:
        entry: dict = {'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'heuristic_score': S_SharedSupportRoutines._safe_score(a, query, spec)}
        if with_title:
            entry['title'] = (a.get('title') or '')[:80]
        llm_sc = a.get('_llm_relevance_score')
        if llm_sc is not None:
            entry['_llm_relevance_score'] = llm_sc
        return entry

    def _bounded_attribute_blob(raw_attrs: Any) -> dict:
        bounded_attrs: dict = {}
        if isinstance(raw_attrs, dict):
            for k, v in list(raw_attrs.items())[:8]:
                bounded_attrs[str(k)[:40]] = S_SharedSupportRoutines._clip_strings(v, 80)
        return bounded_attrs

    def _trace_attach(steps: list[dict]) -> None:
        S__PROXY_TRACE.attach_to_steps(steps)

    def _map_product_ids_from_batch_scores(score_list: list) -> dict[str, float]:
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

    def _is_title_direct_match(word: str, title_words: set[str]) -> bool:
        if word in title_words:
            return True
        stem = word[:-1] if word.endswith('s') else f'{word}s'
        if stem in title_words:
            return True
        if len(word) < 3:
            return False
        return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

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

    def _is_title_partial_match(word: str, title_words: set[str]) -> bool:
        return any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))

    def _clip_band(floor: float, ceiling: float, price_range: str | None) -> tuple[float, float] | None:
        if ceiling < floor:
            return None
        parsed_lo, parsed_hi = S_ParseOperations._parse_price_opt(price_range)
        lo = floor if parsed_lo is None else max(floor, parsed_lo)
        hi = ceiling if parsed_hi is None else min(ceiling, parsed_hi)
        if hi < lo:
            return None
        return (lo, hi)

    def _swap_cheaper(products: list[dict], pools: list[dict], picks: list[dict], floor_score: float, swap_delta: float) -> tuple[int, dict, float] | None:
        swap_candidates: list[tuple[float, float, int, dict]] = []
        for sidx, pool in enumerate(pools):
            current_pick = picks[sidx]
            current_pid = str(current_pick.get('product_id', ''))
            current_price = float(current_pick.get('price', 0) or 0)
            alternatives = S_SharedSupportRoutines._swap_pair_list(pool, floor_score)
            for alt_product, alt_score in alternatives:
                alt_pid = str(alt_product.get('product_id', ''))
                if not alt_pid or alt_pid == current_pid:
                    continue
                alt_price = float(alt_product.get('price', 0) or 0)
                if alt_price > current_price - swap_delta:
                    continue
                richness = S_SharedSupportRoutines._to_rank_int(products[sidx].get('order'))
                richness_score = float(sidx + 1000) if richness is None else float(richness)
                swap_candidates.append((float(alt_score), richness_score, sidx, dict(alt_product)))
        if not swap_candidates:
            return None
        swap_candidates.sort(key=lambda item: (item[0], -item[1], item[2]))
        best_score, _best_richness, best_idx, best_product = swap_candidates[0]
        return (best_idx, best_product, best_score)

    def _fetch_shop_band_hits(spec: dict, floor: float, ceiling: float, shop_id: str, limit: int=20) -> tuple[list, list]:
        return S_SharedSupportRoutines._fetch_band_hits_base(spec, floor, ceiling, limit=limit, shop_id=shop_id)

    def _marginal_band(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], price_range: str | None) -> tuple[float, float] | None:
        other_indices = [idx for idx in range(n_specs) if idx != sidx]
        max_other_sum = sum((maxima[idx] for idx in other_indices))
        min_other_sum = sum((minima[idx] for idx in other_indices))
        floor_raw = max(0.0, threshold - max_other_sum)
        ceiling_raw = allowed_total - min_other_sum
        return S_SharedSupportRoutines._clip_band(floor_raw, ceiling_raw, price_range)

    def _composite_service_fit_delta(prod_svcs: set, required_svc: Any) -> float:
        delta = 0.0
        if required_svc:
            for svc in S_SharedSupportRoutines._required_service_tags(str(required_svc)):
                delta += 5 if svc in prod_svcs else -15
        elif prod_svcs:
            delta -= 4 * sum((1 for svc in prod_svcs if svc not in {'COD', 'official'}))
        return delta

    def _loads_dict_fast(text: str) -> dict | None:
        try:
            out = json.loads(text)
            if isinstance(out, dict):
                return out
        except json.JSONDecodeError:
            pass
        return None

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

    def _ground_reason(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
        grounded, missing = S_SharedSupportRoutines._check_reason_refs(reason, product, detail, query_text)
        result_product['_llm_relevance_score'] = relevance_score
        if grounded:
            result_product['_llm_reason'] = reason
            return
        result_product['_llm_reason'] = S_SharedSupportRoutines._sanitise_reason(reason, missing)
        result_product['_llm_reason_ungrounded_terms'] = missing

    def _title_hit_score(query_words: list[str], title_words: set[str], title: str) -> float:
        score = 0.0
        for w in query_words:
            if S_SharedSupportRoutines._is_title_direct_match(w, title_words):
                score += 2
            elif S_SharedSupportRoutines._is_title_partial_match(w, title_words):
                score += 1
            if any((ch.isdigit() for ch in w)) and w in title:
                score += 2
        return score

    def _llm_param_snapshot(query: str, task_type: str) -> dict:
        sys_prompt = S__PARSE_PROMPT_MAP.get(task_type, S_PROMPT_PARSE_PRODUCT)
        base_model = S__PARSE_MODEL_MAP.get(task_type, S_VOUCHER_PARSE_)
        schedule = S_SharedSupportRoutines._round_robin_schedule(S_SharedSupportRoutines._fallback_chain(base_model), repeat=1)
        for idx, model in enumerate(schedule):
            S_SharedSupportRoutines._inference_retry_sleep(idx)
            result = S__llm_transport.post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': sys_prompt}, {'role': 'user', 'content': query}]})
            parsed = S_ParseOperations._parse_llm_params_response(result, task_type)
            if parsed is not None:
                return parsed
            msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
        return S_SharedSupportRoutines._regex_param_snapshot(query)

    def _m_top_alternatives_for_narration(leader: dict | None, pool: list, spec: dict | None, query: str, n: int=2, *, with_title: bool=True) -> list[dict]:
        if not leader or not pool:
            return []
        lead_pid = str(leader.get('product_id', '') or '')
        others = [p for p in pool if str(p.get('product_id', '') or '') != lead_pid]
        try:
            others.sort(key=lambda p: S__heuristic_score(p, query), reverse=True)
        except Exception:
            pass
        return [S_SharedSupportRoutines._m_alt_entry_for_narration(a, query, spec, with_title=with_title) for a in others[:n]]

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

    def _elect_model_seq() -> list[str]:
        return S_SharedSupportRoutines._model_chain('PICK_CHAIN')

    def _float_or_none(text: str) -> float | None:
        try:
            return float(text)
        except (ValueError, TypeError):
            return None

    def _attr_score(query_words: list[str], detail: dict) -> float:
        detail_text, exact_vals = S__flatten_detail(detail)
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

    def _loads_first_balanced_object(cleaned: str) -> dict | None:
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
                    parsed = S_SharedSupportRoutines._loads_dict_fast(candidate)
                    if parsed is not None:
                        return parsed
                    break
        return None

    def _probe_edges(products: list, allowed_total: float) -> tuple[list[float], list[float], list]:
        return S_SharedSupportRoutines._probe_edges_base(products, allowed_total, shop_id=None)

    def _call_api(tool_name: str, params: dict) -> dict:
        return S__ToolInvokeGateway.call(tool_name, params)

    def _case_attr_score(query_words: list[str], detail: dict) -> float:
        exact_vals: set[str] = set()
        attr_words: set[str] = set()
        for key, vals in (detail.get('attributes') or {}).items():
            attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
            for value in vals if isinstance(vals, list) else [vals]:
                text = str(value).strip().lower()
                exact_vals.add(text)
                attr_words.update(re.findall('\\b\\w+\\b', text))
        for key, value in S__iter_detail_key_values({'attributes': {}, 'sku_options': detail.get('sku_options') or {}}):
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

    def _absorb_hit(result: dict, unique: list[dict], seen: set[str]) -> None:
        for prod in (result or {}).get('result') or []:
            if (pid := str(prod.get('product_id', ''))) and pid not in seen:
                seen.add(pid)
                unique.append(prod)

    def run(ctx: '_PipeCtx', problem_data: dict) -> list[dict]:
        global S__pipeline_start, S__detail_cache
        S__pipeline_start = time.monotonic()
        S__ToolInvokeGateway.reset_session()
        S__detail_cache = {}
        S__reservoir_reset()
        S_SharedSupportRoutines._trace_reset()
        ctx.steps = []
        ctx.query = problem_data.get('query', '')
        S_SessionTelemetryLattice.relay_stage('run.reset', f'query_len={len(ctx.query)}')
        try:
            S_SharedSupportRoutines._execute_session_core(ctx)
        except Exception:
            try:
                S_PipeOperations._pipe_finalize(ctx, [S_SENTINEL_PID], 'failure')
            except Exception:
                ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, len(ctx.steps) + 1))
        if not ctx.steps:
            ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, 1))
        S_SharedSupportRoutines._trace_attach(ctx.steps)
        return ctx.steps

    def _normalise_sku_options(sku_raw: Any) -> list[dict]:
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

    def _extract_service_flags(text_lower: str) -> str | None:
        svc_parts: list[str] = []
        service_signals = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
        for svc_name, markers in service_signals:
            if any((marker in text_lower for marker in markers)):
                svc_parts.append(svc_name)
        return ','.join(svc_parts) if svc_parts else None

    def _strip_llm_json_wrappers(raw: str) -> str:
        cleaned = raw
        idx = 0
        patterns = S_AgentConfigRegistry._LLM_NOISE_PATTERNS
        patterns_len = len(patterns)
        while idx < patterns_len:
            pat, repl = patterns[idx]
            cleaned = pat.sub(repl, cleaned)
            idx += 1
        return cleaned.strip()

    def _voucher_ceiling(voucher: dict) -> float | None:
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

    def _rate_limited_search_get(path: str, params: dict | None=None):
        S__rpm_acquire()
        return S__search_transport.get(path, params)

    def _composite_price_fit_delta(price_val: Any, price_range_str: Any) -> float:
        if not (isinstance(price_val, (int, float)) and price_range_str):
            return 0.0
        lo, hi = S_ParseOperations._parse_price_str(price_range_str)
        outside = lo is not None and price_val < lo or (hi is not None and price_val > hi)
        return -25 if outside else 5

    def _tokenize_query(query_text: str) -> list[str]:
        return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in S_AgentConfigRegistry.RANK_STOPWORDS)))

    @Tool
    def terminate(status: str='success') -> str:
        return f'The interaction has been completed with status: {status}'

    def _dedupe_top_sku_dicts_ranked(ranked_opts: list[tuple[int, dict]]) -> list[dict]:
        seen_keys: set[str] = set()
        sku_preview: list[dict] = []
        for _, opt in sorted(ranked_opts, key=lambda t: t[0], reverse=True):
            key = json.dumps(opt, sort_keys=True, ensure_ascii=False)
            if key not in seen_keys:
                seen_keys.add(key)
                sku_preview.append(opt)
        return sku_preview

    def _verify_pick(*, title: str, price: Any, parsed_spec: dict) -> dict:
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
                lo, hi = S_ParseOperations._parse_price_str(str(price_range))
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

    def _detail_fetch_chunk(chunk: list[str]) -> None:
        if not chunk:
            return
        api_result = S_SharedSupportRoutines._rate_limited_search_get('/search/view_product_information', {'product_ids': ','.join(chunk)})
        if not isinstance(api_result, list):
            return
        for item in api_result:
            pid_key = str(item.get('product_id', ''))
            if pid_key:
                S__detail_cache[pid_key] = item

    def _read_item_judge_response(parsed: dict) -> tuple[str, str, float]:
        best_pid = str(parsed.get('best_product_id', '') or '').strip()
        reason = str(parsed.get('reason', '')).strip()
        try:
            rel_score = float(parsed.get('relevance_score', 0))
        except (TypeError, ValueError):
            rel_score = 0.0
        return (best_pid, reason, rel_score)

    def _enforce_inter_tool_gap() -> None:
        S__ToolInvokeGateway._enforce_gap()

    def _join_ids(ids: list, expected_order: list=None) -> str:
        deduped = S_SharedSupportRoutines._unique_nonempty_ids(ids)
        if expected_order:
            order_index = {eid: i for i, eid in enumerate(expected_order)}
            fallback = len(expected_order)
            deduped.sort(key=lambda eid: order_index.get(eid, fallback))
        return ','.join(deduped) if deduped else S_SENTINEL_PID

    def _fallback_chain(model: str) -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        chain = list(S__ACTIVE_MODELS['PARSE_CHAIN'])
        if model and model not in chain:
            chain = [model] + chain
        return chain

    def _detail_chunks(missing: list[str], chunk_size: int=10) -> list[list[str]]:
        if not missing:
            return []
        batches: list[list[str]] = []
        cursor = 0
        total = len(missing)
        while cursor < total:
            batches.append(missing[cursor:cursor + chunk_size])
            cursor += chunk_size
        return batches

    def _unique_nonempty_ids(ids: list) -> list[str]:
        seen: set[str] = set()
        out: list[str] = []
        for raw in ids:
            val = str(raw).strip()
            if not val or val in seen:
                continue
            seen.add(val)
            out.append(val)
        return out

    def _composite_score(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
        title = product.get('title', '').lower()
        title_words = set(re.findall('\\b\\w+\\b', title))
        qw = S_SharedSupportRoutines._tokenize_query(query_text)
        spec = parsed_spec or {}
        score = S_SharedSupportRoutines._title_hit_score(qw, title_words, title)
        score += S_SharedSupportRoutines._composite_price_fit_delta(product.get('price'), spec.get('price_range'))
        score += S_SharedSupportRoutines._composite_service_fit_delta(set(product.get('service') or []), spec.get('service'))
        if detail:
            score += S_SharedSupportRoutines._case_attr_score(qw, detail)
        return score

    def _route_task_kind(query: str) -> str:
        return 'shop'

    def _probe_edges_shop(products: list, allowed_total: float, shop_id: str) -> tuple[list[float], list[float], list]:
        return S_SharedSupportRoutines._probe_edges_base(products, allowed_total, shop_id=shop_id)

    def _decode_candidate_score_array(raw_content: str) -> list | None:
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

    def _m_clause_compare_single(leader: dict, alternatives: list, query: str='', spec: dict | None=None) -> str:
        if not leader or not alternatives:
            return ''
        alt = S__outside_alt_listing(leader, spec, query, idx=0) or alternatives[0]
        reason = S_BuildOperations._m_build_concrete_comparison_reason(leader, alt, query, spec)
        return f" I prefer pid={leader.get('product_id', '')} (price={leader.get('price')}) OVER pid={alt.get('product_id', '')} (price={alt.get('price')}) because {reason}."

    def _m_clause_compare_multi(leaders: list, pools: list, specs: list, query: str='') -> str:
        parts: list[str] = []
        for i, (leader, pool) in enumerate(zip(leaders or [], pools or [])):
            if not leader:
                continue
            spec_i = specs[i] if i < len(specs or []) else None
            lead_pid = str(leader.get('product_id', '') or '')
            others = [p for p in pool or [] if str(p.get('product_id', '') or '') != lead_pid]
            try:
                others = sorted(others, key=lambda p: S_SharedSupportRoutines._composite_score(p, query, parsed_spec=spec_i), reverse=True)
            except Exception:
                pass
            if not others:
                continue
            alt = S__outside_alt_listing(leader, spec_i, query, idx=i) or others[0]
            reason = S_BuildOperations._m_build_concrete_comparison_reason(leader, alt, query, spec_i)
            parts.append(f"For spec[{i}], I prefer pid={lead_pid} (price={leader.get('price')}) OVER pid={alt.get('product_id', '')} (price={alt.get('price')}) because {reason}.")
        return ' ' + ' '.join(parts) if parts else ''

    def _model_chain(chain_key: str) -> list[str]:
        sandbox = getenv('SANDBOX_MODEL')
        if sandbox:
            return [sandbox]
        return list(S__ACTIVE_MODELS[chain_key])

    def _round_robin_schedule(chain: list[str], repeat: int=1, cycles: int | None=None) -> list[str]:
        if not chain:
            return []
        total_cycles = S_INFERENCE_ROUND_ROBIN_CYCLES if cycles is None else cycles
        single_pass: list[str] = []
        for model in chain:
            single_pass.extend([model] * max(1, repeat))
        return single_pass * max(1, total_cycles)

    def _inference_retry_sleep(idx: int) -> None:
        if idx > 0:
            time.sleep(S_INFERENCE_RETRY_WAIT_SECS)

    def _execute_tool_with_exponential_backoff(tool_name: str, params: dict) -> dict:
        return S__ToolInvokeGateway._execute_with_backoff(tool_name, params)

    def _execute_session_core(ctx: '_PipeCtx') -> None:
        S_TrajectorySessionDirector(ctx).bootstrap()

    def _budget_sec_left() -> float:
        if S__pipeline_start <= 0:
            return S_SESSION_TIMEOUT_SEC
        return S_SESSION_TIMEOUT_SEC - (time.monotonic() - S__pipeline_start)

    def _rank_sku_options_for_query_overlap(sku_options: Any, query_words: set[str]) -> list[tuple[int, dict]]:
        ranked_opts: list[tuple[int, dict]] = []
        for opt in sku_options.values():
            if isinstance(opt, dict):
                opt_words = {w for w in re.findall('\\b\\w+\\b', ' '.join((str(v).lower() for v in opt.values()))) if len(w) > 1}
                ranked_opts.append((len(query_words & opt_words), opt))
        return ranked_opts

    def _price_lo_hi_to_find_str(lo: float, hi: float) -> str:
        return f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'

    def _elect_best_with_self_consistency(query_text: str, candidates: list, details: dict[str, dict], *, only_product_type: bool) -> dict | None:
        if not candidates:
            return None
        cap_slice = candidates[:S_PRODUCT_TASK_SHORTLIST]
        first_pick = S__elect_best(query_text, cap_slice, details, only_product_type=only_product_type, max_candidates=S_PRODUCT_TASK_SHORTLIST)
        if not first_pick or not S_PRODUCT_ENABLE_SELF_CONSISTENCY:
            return first_pick
        first_pid = str(first_pick.get('product_id', '') or '').strip()
        heur = sorted([(str(c.get('product_id', '') or '').strip(), S_SharedSupportRoutines._composite_score(c, query_text, details.get(str(c.get('product_id', '') or '').strip()), None)) for c in cap_slice], key=lambda t: t[1], reverse=True)
        top_gap = heur[0][1] - heur[1][1] if len(heur) > 1 else 10.0
        if top_gap >= S_PRODUCT_SELF_CONSISTENCY_GAP:
            return first_pick
        second_pick = S__elect_best(query_text, list(reversed(cap_slice)), details, only_product_type=only_product_type, max_candidates=S_PRODUCT_TASK_SHORTLIST)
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

    def _load_details(product_ids: list[str]) -> dict[str, dict]:
        if not product_ids:
            return {}
        missing = [pid for pid in product_ids if pid not in S__detail_cache]
        for chunk in S_SharedSupportRoutines._detail_chunks(missing, chunk_size=10):
            S_SharedSupportRoutines._detail_fetch_chunk(chunk)
        return {pid: S__detail_cache[pid] for pid in product_ids if pid in S__detail_cache}

    @Tool
    def recommend_product(product_ids: str) -> str:
        return f'Having recommended the products to the user: {product_ids}.'

    def _required_service_tags(service_spec: str | None) -> set[str]:
        if not service_spec:
            return set()
        return {s.strip() for s in str(service_spec).split(',') if s.strip()}

    def _enrich_listings(product_summaries: list[dict]) -> list[dict]:
        try:
            S_SharedSupportRoutines._load_details([str(s.get('product_id', '')) for s in product_summaries])
        except Exception:
            pass
        enriched: list[dict] = []
        for summary in product_summaries:
            pid = str(summary.get('product_id', ''))
            try:
                detail = S__detail_cache.get(pid) or {}
                title = summary.get('title') or (detail.get('title', '') if detail else '')
                price = summary.get('price')
                if price is None and detail:
                    price = detail.get('price')
                entry: dict = {'product_id': pid, 'title': title, 'price': price}
                if detail:
                    norm_skus = S_SharedSupportRoutines._normalise_sku_options(detail.get('sku_options') or [])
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

    def _re_spec(text: str) -> dict:
        text_lower = text.lower()
        kw_tokens = S_SharedSupportRoutines._extract_keywords_tokens(text)
        keywords = ' '.join(kw_tokens) or 'product'
        return {'keywords': keywords, 'price_range': S_SharedSupportRoutines._extract_price_range(text), 'service': S_SharedSupportRoutines._extract_service_flags(text_lower)}

    def _score_model_seq() -> list[str]:
        return S_SharedSupportRoutines._model_chain('SCORE_CHAIN')

    def _norm_voucher(raw: dict | None) -> dict:
        src = raw or {}
        out: dict[str, Any] = {'discount_type': src.get('discount_type', 'percentage')}
        for field in ('discount_value', 'threshold', 'cap', 'budget'):
            out[field] = float(src.get(field, 0))
        return out

    def _compact_result(tool_call: dict) -> dict:
        if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
            return tool_call
        inner = tool_call.get('result')
        if isinstance(inner, dict) and isinstance(inner.get('result'), list):
            return {**tool_call, 'result': {**inner, 'result': S_SharedSupportRoutines._shrink_items(inner['result'])}}
        if isinstance(inner, list):
            return {**tool_call, 'result': S_SharedSupportRoutines._shrink_items(inner)}
        return tool_call

    def _deduplicate(products: list) -> list:
        return S_CatalogAccessCoordinator.merge_unique(products)

    def _fetch_band_hits_base(spec: dict, floor: float, ceiling: float, *, limit: int, shop_id: str | None) -> tuple[list, list]:
        qp = S_SharedSupportRoutines._spec_to_query(spec, include_price=False)
        qp['price'] = f'{floor:.0f}-{ceiling:.0f}'
        if shop_id is not None:
            qp['shop_id'] = str(shop_id)
        hits: list[dict] = []
        seen: set[str] = set()
        calls: list = []
        for pg in (1, 2):
            resp = S_SharedSupportRoutines._call_api('find_product', {**qp, 'page': pg})
            calls.append(resp)
            for product in resp.get('result') or []:
                pid = str(product.get('product_id', ''))
                if pid and pid not in seen:
                    seen.add(pid)
                    hits.append(product)
                    if len(hits) >= limit:
                        return (hits, calls)
        return (hits, calls)

    def _clip_strings(value: Any, max_len: int) -> Any:
        if isinstance(value, str):
            return value[:max_len] if len(value) > max_len else value
        if isinstance(value, list):
            return [S_SharedSupportRoutines._clip_strings(v, max_len) for v in value]
        if isinstance(value, dict):
            return {k: S_SharedSupportRoutines._clip_strings(v, max_len) for k, v in value.items()}
        return value

@dataclass(frozen=True, slots=True)
class S_TrajectoryProbeSnapshot:
    query_chars: int
    query_tokens: int
    wall_hint_ms: float

class S_SessionTelemetryLattice:
    __slots__ = ()

    @staticmethod
    def probe_payload(problem_data: dict) -> S_TrajectoryProbeSnapshot:
        raw = str((problem_data or {}).get('query') or '')
        stripped = raw.strip()
        tokens = [t for t in re.findall('\\b\\w+\\b', stripped.lower()) if len(t) > 1]
        return S_TrajectoryProbeSnapshot(query_chars=len(raw), query_tokens=len(tokens), wall_hint_ms=round(time.monotonic() * 1000.0, 3))

    @staticmethod
    def relay_stage(stage_id: str, detail: str='') -> None:
        if detail:
            pass
        else:
            pass

    @staticmethod
    def assert_payload_shape(problem_data: dict, required: tuple[str, ...]=('query',)) -> bool:
        ok = isinstance(problem_data, dict) and all((k in problem_data for k in required))
        if __debug__ and (not ok):
            pass
        return ok

def S__lookup_model(key: str) -> str:
    return S__ACTIVE_MODELS[key]

@dataclass(frozen=True)
class S__WorkbenchConfig:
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
    inference_retry_wait_secs: float = 3.0
    inference_round_robin_cycles: int = 12
    result_trim_max: int = 10
    fast_accept_score: float = 8.0
    low_judge_score: float = 6.0
    product_probe_elapsed_max: float = 220.0
    product_finalise_elapsed_max: float = 250.0
    pool_limit: int = 20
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
    product_task_shortlist: int = 20
    product_batch_score_cap: int = 15
    product_enable_self_consistency: bool = True
    product_self_consistency_gap: float = 1.5

class S_ProxyTraceBuffer:
    __slots__ = ('_local',)

    def __init__(self) -> None:
        self._local = threading.local()

    def reset(self) -> None:
        setattr(self._local, 'events', [])

    def _events(self) -> list[dict]:
        event_buf = getattr(self._local, 'events', None)
        if isinstance(event_buf, list):
            return event_buf
        fresh: list[dict] = []
        setattr(self._local, 'events', fresh)
        return fresh

    @staticmethod
    def _extract_usage(response: Any) -> tuple[int | None, dict | None]:
        if not isinstance(response, dict):
            return (None, None)
        usage_block = response.get('usage')
        if not isinstance(usage_block, dict):
            return (None, None)
        return (usage_block.get('completion_tokens'), usage_block)

    @staticmethod
    def _extract_product_ids(path: str, response: Any) -> list[str]:
        if S_SEARCH_API_PATH not in path or not isinstance(response, list):
            return []
        return [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]

    def record(self, kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        completion_tokens, usage_block = self._extract_usage(response)
        ts = time.time()
        event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
        if isinstance(params, dict) and params:
            event['params'] = {k: v for k, v in params.items() if v is not None}
        if isinstance(json_data, dict) and json_data.get('model'):
            event['json_data'] = {'model': json_data['model']}
        if usage_block is not None:
            event['response'] = {'usage': usage_block}
        pids = self._extract_product_ids(path, response)
        if pids:
            event['result_product_ids'] = pids
        self._events().append(event)

    def attach_to_steps(self, steps: list[dict]) -> None:
        if not steps:
            return
        trace = [row for row in ({k: ev[k] for k in S_AgentConfigRegistry._ACL_EVENT_FIELDS if k in ev} for ev in self._events()) if row]
        if not trace:
            return
        info = steps[0].get('extra_info')
        if not isinstance(info, dict):
            info = {}
            steps[0]['extra_info'] = info
        info['proxy_calls'] = trace

class S__RateLimiter:

    def __init__(self, max_rpm: int, window: float, min_gap: float) -> None:
        self._max_rpm = max_rpm
        self._window = window
        self._min_gap = min_gap
        self._history: list[float] = []
        self._lock = threading.Lock()

    def _drop_expired(self, now: float) -> None:
        expiry = now - self._window
        history = self._history
        idx = 0
        history_len = len(history)
        while idx < history_len and history[idx] <= expiry:
            idx += 1
        if idx:
            del history[:idx]

    def _gap_pressure(self, now: float) -> float:
        history = self._history
        if not history:
            return 0.0
        gap = now - history[-1]
        return max(0.0, self._min_gap - gap)

    def _rpm_pressure(self, now: float) -> float:
        history = self._history
        return max(0.0, self._window - (now - history[0])) if len(history) >= self._max_rpm else 0.0

    def _compute_delay(self, now: float) -> float:
        self._drop_expired(now)
        return max(self._gap_pressure(now), self._rpm_pressure(now))

    def acquire(self) -> None:
        attempt = 0
        while True:
            attempt += 1
            with self._lock:
                now = time.monotonic()
                wait = self._compute_delay(now)
                if wait <= 0:
                    self._history.append(now)
                    return
            time.sleep(wait)

class S__TracedProxy:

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
            S_AclOperations._acl_record(self._label, method, path, (time.time() - t0) * 1000, resp, params=params, json_data=json_data)

    def post(self, path: str, json_data=None, **kw):
        return self._roundtrip('POST', path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        return self._roundtrip('GET', path, params=params, **kw)
S__pipeline_start: float = 0.0

class S__ToolInvokeGateway:
    _last_call_ts: float = 0.0

    @classmethod
    def reset_session(cls) -> None:
        cls._last_call_ts = 0.0

    @classmethod
    def _enforce_gap(cls) -> None:
        elapsed = time.monotonic() - cls._last_call_ts
        if elapsed < S_API_GAP_SECS:
            time.sleep(S_API_GAP_SECS - elapsed)

    @classmethod
    def _execute_with_backoff(cls, tool_name: str, params: dict) -> dict:
        attempt_idx = 0
        while True:
            try:
                call_result = execute_tool_call(tool_name, params)
                cls._last_call_ts = time.monotonic()
                return call_result
            except Exception:
                attempt_idx += 1
                if attempt_idx >= S_API_MAX_RETRIES:
                    raise
                wait_secs = S_API_BACKOFF_SECS * 2 ** (attempt_idx - 1)
                time.sleep(wait_secs)

    @classmethod
    def call(cls, tool_name: str, params: dict) -> dict:
        cls._enforce_gap()
        return cls._execute_with_backoff(tool_name, params)

class S_CatalogAccessCoordinator:
    __slots__ = ()

    @staticmethod
    def merge_unique(products: list) -> list:
        ordered: dict[str, dict] = {}
        idx = 0
        rows = list(products or [])
        while idx < len(rows):
            entry = rows[idx]
            idx += 1
            if not isinstance(entry, dict):
                continue
            pid = str(entry.get('product_id', ''))
            if pid and pid not in ordered:
                ordered[pid] = entry
        return list(ordered.values())

    @staticmethod
    def search_raw(params: dict[str, Any]) -> list[S_AgentConfigRegistry.ListingRow]:
        rows = S__search_transport.get('/search/find_product', params) or []
        S__reservoir_note_rows(rows)
        return rows

    @staticmethod
    def search_page(params: dict[str, Any], page: int=1) -> list[S_AgentConfigRegistry.ListingRow]:
        merged = dict(params)
        merged['page'] = page
        return S_CatalogAccessCoordinator.search_raw(merged)

    @staticmethod
    def hydrate_details(product_ids: list[str]) -> dict[str, dict]:
        return S_SharedSupportRoutines._load_details(product_ids)

    @staticmethod
    def dedupe_rows(rows: list) -> list:
        return S_CatalogAccessCoordinator.merge_unique(rows)

def S__iter_detail_key_values(detail: S_AgentConfigRegistry.ListingRow):
    for key, vals in (detail.get('attributes') or {}).items():
        yield (key, vals)
    for opts in (detail.get('sku_options') or {}).values():
        if isinstance(opts, dict):
            yield from opts.items()

def S__flatten_sku_blob_into(acc_tokens: list[str], acc_exact: set[str], detail: S_AgentConfigRegistry.ListingRow) -> None:
    sku_probe = {'attributes': {}, 'sku_options': detail.get('sku_options') or {}}
    for key, value in S__iter_detail_key_values(sku_probe):
        text = str(value).strip().lower()
        acc_tokens.extend((key.replace('_', ' '), text))
        acc_exact.add(text)

def S__flatten_detail(detail: S_AgentConfigRegistry.ListingRow) -> tuple[str, set[str]]:
    tokens: list[str] = []
    exact_vals: set[str] = set()
    S_SharedSupportRoutines._flatten_attribute_blob_into(tokens, exact_vals, detail.get('attributes') or {})
    S__flatten_sku_blob_into(tokens, exact_vals, detail)
    return (' '.join(tokens).lower(), exact_vals)

def S__heuristic_score(product: S_AgentConfigRegistry.ListingRow, query_text: str, detail: S_AgentConfigRegistry.ListingRow | None=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = S_SharedSupportRoutines._tokenize_query(query_text)
    score = S_SharedSupportRoutines._title_hit_score(qw, title_words, title)
    if detail:
        score += S_SharedSupportRoutines._attr_score(qw, detail)
    return score

def S__batch_score_user_json(query_text: str, candidates: list[S_AgentConfigRegistry.ListingRow], details: dict[str, dict], only_product_type: bool) -> str:
    payload = {'request': query_text, 'candidates': [S_BuildOperations._build_candidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
    return json.dumps(payload, ensure_ascii=False)

def S__order_candidates_with_batch_scores(candidates: list[S_AgentConfigRegistry.ListingRow], pid_to_score: dict[str, float]) -> list[tuple[S_AgentConfigRegistry.ListingRow, float]]:
    scored = [(p, pid_to_score.get(str(p.get('product_id', '')).strip(), 0.0)) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return scored

def S__heuristic_fallback_batch_scores(query_text: str, candidates: list[S_AgentConfigRegistry.ListingRow]) -> list[tuple[S_AgentConfigRegistry.ListingRow, float]]:
    scored = [(p, 7.0 if S__heuristic_score(p, query_text) > 0 else 0.0) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return scored

def S__budget_short_circuit_batch_scores(query_text: str, candidates: list[S_AgentConfigRegistry.ListingRow]) -> list[tuple[S_AgentConfigRegistry.ListingRow, float]]:
    return [(p, 7.0) for p in candidates if S__heuristic_score(p, query_text) > 0]

S__reservoir_local = threading.local()

def S__reservoir_reset() -> None:
    S__reservoir_local.suppress = False
    S__reservoir_local.seen = set()
    S__reservoir_local.alt_cache = {}

def S__reservoir_suppressed() -> bool:
    return bool(getattr(S__reservoir_local, 'suppress', False))

def S__reservoir_seen_ids() -> set[str]:
    s = getattr(S__reservoir_local, 'seen', None)
    if not isinstance(s, set):
        s = set()
        S__reservoir_local.seen = s
    return s

def S__reservoir_note_rows(rows: list) -> None:
    if S__reservoir_suppressed():
        return
    s = S__reservoir_seen_ids()
    for prod in rows or []:
        if isinstance(prod, dict) and (pid := str(prod.get('product_id', ''))):
            s.add(pid)

def S__do_search(params: dict[str, Any]) -> list[S_AgentConfigRegistry.ListingRow]:
    return S_CatalogAccessCoordinator.search_raw(params)

def S__search_rows_for_outside_alt(spec: dict | None, page: int) -> list[dict]:
    if not spec:
        return []
    q = S__spec_query_term(spec)
    params = S_BuildOperations._build_find_params(q, page=page, price=S__spec_price(spec, include_price=True), service=spec.get('service'))
    S__reservoir_local.suppress = True
    try:
        return S__do_search(params) or []
    except Exception:
        return []
    finally:
        S__reservoir_local.suppress = False

def S__outside_alt_listing(leader: dict | None, spec: dict | None, query: str, *, idx: int=0) -> dict | None:
    if not leader:
        return None
    winner_pid = str(leader.get('product_id', '') or '')
    cache = getattr(S__reservoir_local, 'alt_cache', None)
    if not isinstance(cache, dict):
        cache = {}
        S__reservoir_local.alt_cache = cache
    cache_key = (winner_pid, idx)
    if cache_key in cache:
        return cache[cache_key]
    seen = S__reservoir_seen_ids()
    rows = S__search_rows_for_outside_alt(spec, 3 + idx)
    fresh = [r for r in rows if isinstance(r, dict) and (rp := str(r.get('product_id', '') or '')) and rp != winner_pid and rp not in seen]
    if not fresh:
        cache[cache_key] = None
        return None
    pick = fresh[idx % len(fresh)]
    out = dict(pick)
    try:
        out['heuristic_score'] = round(S_SharedSupportRoutines._composite_score(pick, query, parsed_spec=spec), 1)
    except Exception:
        pass
    cache[cache_key] = out
    return out

def S__spec_query_term(spec: S_AgentConfigRegistry.SpecEntry) -> str:
    return spec.get('q') or spec.get('keywords') or S_DEFAULT_QUERY

def S__spec_price(spec: S_AgentConfigRegistry.SpecEntry, *, include_price: bool, price_override: str | None=None) -> str | None:
    if price_override is not None:
        return price_override
    return spec.get('price') or spec.get('price_range') if include_price else None

def S__search_spec(spec: S_AgentConfigRegistry.SpecEntry, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[S_AgentConfigRegistry.ListingRow]:
    price_filter = S__spec_price(spec, include_price=include_price)
    service_filter = None if omit_service_from_api else spec.get('service')
    q = S__spec_query_term(spec)
    return [row for pg in (1, 2) for row in S__do_search(S_BuildOperations._build_find_params(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)) or []]

def S__search_spec_in_shop_limited(spec: S_AgentConfigRegistry.SpecEntry, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[S_AgentConfigRegistry.ListingRow]:
    search_params = S_BuildOperations._build_find_params(S__spec_query_term(spec), page=page, shop_id=str(shop_id), price=S__spec_price(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
    batch = S__do_search(search_params)
    deduped = S_CatalogAccessCoordinator.dedupe_rows(batch or [])
    return deduped[:limit]

def S__ranked_shop_ids_from_pairs(spec_pairs: list[tuple[S_AgentConfigRegistry.ListingRow, float]], max_shops: int) -> list[str]:
    return S__top_shop_ids_by_score(spec_pairs, max_shops)

def S__top_shop_ids_by_score(spec_pairs: list[tuple[S_AgentConfigRegistry.ListingRow, float]], k: int) -> list[str]:
    best_by_shop: dict[str, float] = {str(prod.get('shop_id') or '').strip(): float(sc) for prod, sc in spec_pairs if str(prod.get('shop_id') or '').strip()}
    for prod, sc in spec_pairs:
        sid = str(prod.get('shop_id') or '').strip()
        if sid:
            best_by_shop[sid] = max(best_by_shop.get(sid, float('-inf')), float(sc))
    ranked = sorted(best_by_shop.items(), key=lambda kv: (-kv[1], kv[0]))
    return [sid for sid, _ in ranked][:max(0, int(k))]

def S__spec_has_shop_hit(spec: S_AgentConfigRegistry.SpecEntry, shop_id: str) -> bool:
    return any((S__search_spec_in_shop_limited(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))

def S__gather_cross_pool_per_shop_cap(spec: S_AgentConfigRegistry.SpecEntry, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[S_AgentConfigRegistry.ListingRow]:
    if not shop_ids or total_cap <= 0:
        return []
    seen_ids: set[str] = set()
    pool: list[S_AgentConfigRegistry.ListingRow] = []
    for sid in shop_ids:
        remaining = max(0, total_cap - len(pool))
        limit = min(per_shop, remaining)
        if limit <= 0:
            break
        batch = S__search_spec_in_shop_limited(spec, sid, page=1, limit=limit)
        if not batch:
            batch = S__search_spec_in_shop_limited(spec, sid, page=1, limit=limit, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get('product_id') or '').strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= total_cap:
                return pool
    return pool

def S__order_rank_sum_two(specs: list[S_AgentConfigRegistry.SpecEntry], i: int, j: int) -> int:
    a = S_SharedSupportRoutines._to_rank_int(specs[i].get('order'))
    b = S_SharedSupportRoutines._to_rank_int(specs[j].get('order'))
    return (a or 0) + (b or 0)

def S__dedupe_spec_pairs_by_shop(pairs: list[tuple[S_AgentConfigRegistry.ListingRow, float]]) -> list[tuple[S_AgentConfigRegistry.ListingRow, float]]:
    best_by_shop: dict[str, tuple[S_AgentConfigRegistry.ListingRow, float]] = {}
    for prod, sc in pairs:
        sid = str(prod.get('shop_id') or '').strip()
        if not sid:
            continue
        current = best_by_shop.get(sid)
        if current is None or float(sc) > current[1]:
            best_by_shop[sid] = (prod, float(sc))
    return list(best_by_shop.values())

def S__two_spec_top_shop_ids(spec_pairs: list[tuple[S_AgentConfigRegistry.ListingRow, float]], k: int) -> list[str]:
    return S__top_shop_ids_by_score(spec_pairs, k)

def S__gather_cross_spec_pool_in_shops(spec: S_AgentConfigRegistry.SpecEntry, shop_ids: list[str], cap: int) -> list[S_AgentConfigRegistry.ListingRow]:
    if not shop_ids or cap <= 0:
        return []
    per_shop = max(1, cap // len(shop_ids))
    seen_ids: set[str] = set()
    pool: list[S_AgentConfigRegistry.ListingRow] = []
    for sid in shop_ids:
        batch = S__search_spec_in_shop_limited(spec, sid, page=1, limit=per_shop)
        if not batch:
            batch = S__search_spec_in_shop_limited(spec, sid, page=1, limit=per_shop, omit_service_from_api=True)
        for row in batch or []:
            pid = str(row.get('product_id') or '').strip()
            if not pid or pid in seen_ids:
                continue
            seen_ids.add(pid)
            pool.append(row)
            if len(pool) >= cap:
                return pool
    return pool

def S__numeric_product_price(product: S_AgentConfigRegistry.ListingRow) -> float | None:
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

def S__intersect_spec_price_with_budget_cap(spec: S_AgentConfigRegistry.SpecEntry, cap_hi: float) -> tuple[float, float] | None:
    if cap_hi < 0:
        return None
    orig_lo, orig_hi = S_ParseOperations._parse_price_opt(spec.get('price_range'))
    lo = max(0.0, orig_lo) if orig_lo is not None else 0.0
    hi = min(float(cap_hi), orig_hi) if orig_hi is not None else float(cap_hi)
    return (lo, hi) if lo <= hi + 1e-09 else None

def S__richness_rank(spec: S_AgentConfigRegistry.SpecEntry) -> int:
    rank = S_SharedSupportRoutines._to_rank_int(spec.get('order'))
    return S_AgentConfigRegistry._RICHNESS_SENTINEL if rank is None else rank

def S__index_by_shop(broad_results: Sequence[Sequence[S_AgentConfigRegistry.ListingRow]]) -> dict[str, dict[int, list[S_AgentConfigRegistry.ListingRow]]]:
    index: dict[str, dict[int, list[S_AgentConfigRegistry.ListingRow]]] = defaultdict(lambda: defaultdict(list))
    for idx, products in enumerate(broad_results):
        for prod in products:
            sid = str(prod.get('shop_id', ''))
            if sid:
                index[sid][idx].append(prod)
    return index

def S__filter_spec_floor(spec_scored: list[list[tuple[S_AgentConfigRegistry.ListingRow, float]]], floor: float) -> list[list[tuple[S_AgentConfigRegistry.ListingRow, float]]]:

    def _flt(row: list[tuple[S_AgentConfigRegistry.ListingRow, float]]) -> list[tuple[S_AgentConfigRegistry.ListingRow, float]]:
        thr = float(floor)
        return [(p, float(sc)) for p, sc in row if float(sc) >= thr]
    return [_flt(row) for row in spec_scored]

def S__sort_shops(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[S_AgentConfigRegistry.ListingRow]]], specs: list[S_AgentConfigRegistry.SpecEntry], query: str) -> list[str]:

    def _best_spec_score(candidates: list[S_AgentConfigRegistry.ListingRow], spec: S_AgentConfigRegistry.SpecEntry) -> float:
        if not candidates:
            return 0.0
        search_q = spec.get('query') or spec.get('keywords') or query
        return max((S__heuristic_score(p, str(search_q)) for p in candidates), default=0.0)

    def _score_store(store_id: str) -> float:
        spec_pools = shop_coverage.get(store_id) or {}
        return sum((_best_spec_score(spec_pools.get(spec_idx, []), spec) for spec_idx, spec in enumerate(specs)))
    ranked = [(store_id, _score_store(store_id)) for store_id in shop_ids]
    ranked.sort(key=lambda pair: (-pair[1], pair[0]))
    return [store_id for store_id, _ in ranked]

def S__choose_shop_llm(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[S_AgentConfigRegistry.ListingRow]]], specs: list[S_AgentConfigRegistry.SpecEntry], query: str) -> tuple[str | None, dict[int, dict]]:

    def _choose_for_shop_spec(shop_id: str, sidx: int, spec: S_AgentConfigRegistry.SpecEntry) -> tuple[float, dict] | None:
        products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
        if not products:
            return None
        search_q = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = S_SharedSupportRoutines._load_details(pids)
        chosen = S__elect_best(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)), model=S_BACKUP_LLM_)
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
    return (best_shop, best_chosen)

def S__deepest_spec(spec_indices: list[int], specs: list[S_AgentConfigRegistry.SpecEntry]) -> int:

    def _raw(spec: S_AgentConfigRegistry.SpecEntry) -> tuple[float, int, int]:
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
    return min(winners, key=lambda i: (S__richness_rank(specs[i]), i))

def S__select_in_shop(spec: S_AgentConfigRegistry.SpecEntry, shop_id: str, query: str) -> S_AgentConfigRegistry.ListingRow | None:
    products = S__search_spec(spec, shop_id=shop_id)
    if not products:
        products = S__search_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = S_SharedSupportRoutines._load_details(pids)
    search_q = spec.get('query') or spec.get('keywords') or query
    best = S__elect_best(search_q, products[:20], details, only_product_type=bool(spec.get('only_product_type', False)), model=S_BACKUP_LLM_)
    return best if best is not None else products[0] if products else None

def S__partial_coverage_resolve(specs: list[S_AgentConfigRegistry.SpecEntry], spec_scored: list[list[tuple[S_AgentConfigRegistry.ListingRow, float]]], shop_coverage: dict[str, dict[int, list[S_AgentConfigRegistry.ListingRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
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
    best_missing = S__select_in_shop(specs[missing_idx], winner, query)
    if not best_missing:
        return (None, {})
    resolved[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in resolved)):
        return (None, {})
    ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    return (resolved, ctx)

def S__global_top_products(spec_scored: list[list[tuple[S_AgentConfigRegistry.ListingRow, float]]], global_max: float) -> dict[int, list[S_AgentConfigRegistry.ListingRow]]:
    top_by_spec: dict[int, list[S_AgentConfigRegistry.ListingRow]] = defaultdict(list)
    for sidx, scored in enumerate(spec_scored):
        for prod, sc in scored:
            if sc >= global_max:
                top_by_spec[sidx].append(prod)
    return top_by_spec

def S__classify_case_c(spec_scored: list[list[tuple[S_AgentConfigRegistry.ListingRow, float]]], specs: list[S_AgentConfigRegistry.SpecEntry]) -> int:
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return 0
    top_by_spec = S__global_top_products(spec_scored, global_max)
    top_indices = list(top_by_spec.keys())
    if len(top_indices) == 1:
        spec_idx = top_indices[0]
        return 1 if len(top_by_spec[spec_idx]) == 1 else 2
    return 3

def S__order_anchor_pool(spec_scored: list[list[tuple[S_AgentConfigRegistry.ListingRow, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, S_AgentConfigRegistry.ListingRow]]:
    seen_shops: set[str] = set()
    out: list[tuple[float, int, S_AgentConfigRegistry.ListingRow]] = []

    def _push(entry: tuple[float, int, S_AgentConfigRegistry.ListingRow]) -> None:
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

def S__anchor_strategy(specs: list[S_AgentConfigRegistry.SpecEntry], spec_scored: list[list[tuple[S_AgentConfigRegistry.ListingRow, float]]], shop_coverage: dict[str, dict[int, list[S_AgentConfigRegistry.ListingRow]]], query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
    if max_anchor_shops is None:
        max_anchor_shops = S_ANCHOR_SHOP_LIMIT
    if n_specs >= 3:
        resolved, partial_ctx = S__partial_coverage_resolve(specs, spec_scored, shop_coverage, query, n_specs)
        if resolved:
            return (resolved, partial_ctx)
    use_v2 = is_shop_voucher or n_specs >= 4
    if not use_v2:
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            return (None, {})
        top_by_spec = S__global_top_products(spec_scored, global_max)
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
            winning_idx = S__deepest_spec(top_indices, specs)
            resolution_mode = 3
            tie_note = f'Top score {global_max:.1f} tied across specs {top_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
        ranked_anchors = S__order_anchor_pool(spec_scored, n_specs, max_anchor_shops)
        if not ranked_anchors:
            return (None, {})
        for attempt_num, (score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
            if S_SharedSupportRoutines._budget_sec_left() < S_ANCHOR_TIMEOUT_SEC:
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
                best = S__select_in_shop(specs[sidx], anchor_shop, query)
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
    if not selected_shops:
        return (None, {})
    allowed_total: float | None = None
    if voucher_budget is not None:
        _, allowed_total = voucher_budget
    anchor_search_results: list[list[S_AgentConfigRegistry.ListingRow]] = []
    for sidx, spec in enumerate(specs):
        spec_cands: list[S_AgentConfigRegistry.ListingRow] = []
        seen_pids: set[str] = set()
        price_override: str | None = None
        if allowed_total is not None:
            iw = S__intersect_spec_price_with_budget_cap(spec, allowed_total)
            if iw is not None:
                price_override = S_SharedSupportRoutines._price_lo_hi_to_find_str(iw[0], iw[1])
        for shop_id in selected_shops:
            hits = S__search_spec_in_shop_limited(spec, shop_id, page=1, limit=10, price_override=price_override)
            for h in hits:
                pid = str(h.get('product_id', ''))
                if pid and pid not in seen_pids:
                    spec_cands.append(h)
                    seen_pids.add(pid)
        anchor_search_results.append(spec_cands)
    anchor_spec_scored: list[list[tuple[S_AgentConfigRegistry.ListingRow, float]]] = []
    for sidx, (spec, cands) in enumerate(zip(specs, anchor_search_results)):
        if not cands:
            anchor_spec_scored.append([])
            continue
        search_q = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in cands if p.get('product_id')]
        details = S_SharedSupportRoutines._load_details(pids)
        scored_pairs = S__score_listings(search_q, cands, details, only_product_type=bool(spec.get('only_product_type', False)))
        anchor_spec_scored.append(scored_pairs)
    anchor_filtered: list[list[S_AgentConfigRegistry.ListingRow]] = [[p for p, _ in scored] for scored in anchor_spec_scored]
    anchor_shop_cov = S__index_by_shop(anchor_filtered)
    anchor_full_shops = [sid for sid, cov in anchor_shop_cov.items() if len(cov) == n_specs]
    if not anchor_full_shops:
        return (None, {})
    preranked = S__sort_shops(anchor_full_shops, anchor_shop_cov, specs, query)
    top_pool = preranked[:S_SHOP_TOP_N]
    shop_id, chosen = S__choose_shop_llm(top_pool, anchor_shop_cov, specs, query)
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
                pr = S__numeric_product_price(prod)
                if pr is not None:
                    total_price += pr
        if total_price > allowed_total + 1e-06:
            return (None, {})
    ctx = {'resolution_mode': 5, 'anchor_shops_selected': selected_shops, 'anchor_full_shops_count': len(anchor_full_shops), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(selected_shops)} top-ranked shops selected, {len(anchor_full_shops)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx].get('reason', ''), 'score': chosen[sidx].get('score', 0.0)} for sidx in range(n_specs) if sidx in chosen]}
    return (list(chosen_ids), ctx)

class S__ShopResult(_NamedTuple):
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]

class S_PipeOperations:

    def _pipe_weigh_single(ctx, leader: dict | None, pool: list, spec: dict | None, n_alts: int=3) -> None:
        if not leader or not pool:
            return
        lead_pid = str(leader.get('product_id', ''))
        lead_heur = S_SharedSupportRoutines._safe_score(leader, ctx.query, spec)
        others = [p for p in pool if str(p.get('product_id', '')) != lead_pid]
        try:
            others = sorted(others, key=lambda p: S_SharedSupportRoutines._composite_score(p, ctx.query, parsed_spec=spec), reverse=True)
        except Exception:
            pass
        alts = [{'product_id': str(a.get('product_id', '')), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': S_SharedSupportRoutines._safe_score(a, ctx.query, spec)} for a in others[:n_alts]]
        step_data = {'weighing': {'leader': {'product_id': lead_pid, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', ''), 'relevance_score': leader.get('_llm_relevance_score', 0)}, 'alternatives': alts}, 'query_constraints': {'keywords': (spec or {}).get('keywords'), 'price_range': (spec or {}).get('price_range'), 'service': (spec or {}).get('service')}}
        alts_fmt = ', '.join((f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}" for a in alts)) or 'none'
        top_alt = others[0] if others else None
        prefer = ''
        if top_alt:
            prefer = S_SharedSupportRoutines._m_clause_compare_single(leader, [top_alt], ctx.query, spec)
        fb = f"I am weighing the top candidates. The current leader is product_id={lead_pid}, price={leader.get('price')}, heuristic_score={lead_heur}. LLM reason: {leader.get('_llm_reason', '')}. Alternatives considered: {alts_fmt}.{prefer}"
        S_PipeOperations._pipe_append_step(ctx, S_SharedSupportRoutines._narrate_step(ctx.query, step_data, fallback=fb), [])

    def _pipe_run_shop_voucher(ctx, params: dict) -> None:
        products = params.get('products') or []
        n_specs = len(products)
        if not products:
            S_PipeOperations._pipe_finalize(ctx, [S_SENTINEL_PID], 'failure', think='No product specs found in shop voucher query.')
            return
        if n_specs < 2:
            S_PipeOperations._pipe_run_voucher(ctx, params)
            return
        voucher = S_SharedSupportRoutines._norm_voucher(params.get('voucher'))
        allowed_total = S_SharedSupportRoutines._voucher_ceiling(voucher)
        if not allowed_total or allowed_total <= 0:
            S_PipeOperations._pipe_finalize(ctx, [S_SENTINEL_PID], 'failure', think='Could not calculate allowed total from voucher parameters.')
            return
        threshold = float(voucher.get('threshold', 0) or 0.0)
        result = S_PipeOperations._pipe_process_shop_query(ctx, params)
        if not result:
            return
        leaders = result.leader_products
        cart_total = sum((float(x.get('price', 0) or 0.0) for x in leaders))
        within_ok = bool(threshold <= cart_total <= allowed_total + 1e-06)
        _window_status = 'within_window' if within_ok else 'below_threshold' if cart_total < threshold else 'above_allowed_total'
        think_window_check = S_SharedSupportRoutines._narrate_step(ctx.query, {'stage': 'shop_voucher_window_check', 'shop_id': result.shop_id, 'same_shop_product_ids': result.product_ids, 'cart_total': round(cart_total, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'window_status': _window_status, 'within_window': within_ok}, fallback=f'Shop-voucher window check: the same-shop resolution produced product_ids={result.product_ids} (shop_id={result.shop_id}) with cart_total={cart_total:.2f}. The voucher math requires threshold={threshold:.2f} = cart_total = allowed_total={allowed_total:.2f}. Status: {_window_status}. ' + ('Cart is within the voucher window ? proceeding to finalize.' if within_ok else f'Cart exceeds allowed_total by {cart_total - allowed_total:.2f} ? triggering marginal repair: I will re-probe min/max prices per spec inside shop_id={result.shop_id} (`_probe_edges_shop`), build tight marginal price bands (`_build_margin_pools`, score_floor={S_VOUCHER_SCORE_FLOOR}), then `_emit_voucher_result` attempts swap-down until the cart fits [threshold, allowed_total].' if cart_total > allowed_total + 1e-06 else f'Cart is below threshold={threshold:.2f} ? finalizing with failure since the voucher minimum spend is not met.'))
        S_PipeOperations._pipe_append_step(ctx, think_window_check, [])
        if cart_total <= allowed_total + 1e-06:
            if within_ok:
                S_PipeOperations._pipe_finalize(ctx, result.product_ids, 'success', think=result.think)
            else:
                below_thr = cart_total < threshold
                end_soft = S_SharedSupportRoutines._narrate_step(ctx.query, {'recommended_product_ids': ','.join(result.product_ids), 'status': 'failure', 'total_before_discount': round(cart_total, 2), 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'within_voucher_window': False, 'note': f"Same-shop cart within allowed_total but outside [threshold, allowed_total] ({('below threshold' if below_thr else 'boundary')}).", 'all_candidate_product_ids': result.all_candidate_product_ids, 'shop_id': result.shop_id}, fallback=f'Shop voucher check failed after same-shop picks: cart total {cart_total:.2f} must sit in [threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}] (allowed_total is the voucher math ceiling from budget/discount/cap). Status failure while keeping cart product_ids={result.product_ids}, shop_id={result.shop_id}.', force=True)
                S_PipeOperations._pipe_finalize(ctx, result.product_ids, 'failure', think=end_soft)
            return
        over_note = S_SharedSupportRoutines._narrate_step(ctx.query, {'shop_id': result.shop_id, 'same_shop_cart_total': round(cart_total, 2), 'allowed_total': round(allowed_total, 2), 'threshold': threshold, 'note': 'Same-shop recommendation exceeds allowed_total; probing min/max per spec in-shop and running marginal-band retrieval + budget repair within this shop.', 'all_candidate_product_ids': result.all_candidate_product_ids}, fallback=f'Shop voucher marginal repair: the same-shop cart total {cart_total:.2f} exceeds allowed_total {allowed_total:.2f}, so I probe min/max per-spec prices inside shop_id={result.shop_id} (`_probe_edges_shop` with priceasc/pricedesc), build tight marginal price bands (`_build_margin_pools`), re-score with `_score_listings` floor {S_VOUCHER_SCORE_FLOOR}, then `_emit_voucher_result` picks/swap-down until the cart fits or I fail the window check. Starting picks: {result.product_ids}.')
        S_PipeOperations._pipe_append_step(ctx, over_note, [])
        minima, maxima, probe_calls = S_SharedSupportRoutines._probe_edges_shop(products, allowed_total, result.shop_id)
        probe_pids = S_SharedSupportRoutines._gather_result_ids(probe_calls)
        pools, pool_calls = S_BuildOperations._build_margin_pools(products, n_specs, threshold, allowed_total, minima, maxima, ctx.query, S_VOUCHER_SCORE_FLOOR, shop_id=result.shop_id)
        search_calls = probe_calls + pool_calls
        S_PipeOperations._pipe_emit_voucher_result(ctx, products, n_specs, threshold=threshold, allowed_total=allowed_total, voucher=voucher, pools=pools, search_calls=search_calls, probe_product_ids=probe_pids, extra_candidate_id_lists=[result.all_candidate_product_ids], marginal_done_extra={'shop_id': result.shop_id, 'shop_voucher_marginal_repair': True, 'same_shop_phase_cart_total': round(cart_total, 2)})

    def _pipe_run_product(ctx, params: dict) -> None:
        S__SingleProductOrchestrator(ctx, params).run()

    def _pipe_emit_voucher_result(ctx, products: list[dict], n_specs: int, *, threshold: float, allowed_total: float, voucher: dict, pools: list[dict | None], search_calls: list, probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None=None, marginal_done_extra: dict | None=None) -> None:
        voucher_pid_lists: list[list[str]] = [S_SharedSupportRoutines._pid_list(pool['raw']) for pool in pools if pool and pool.get('raw')]
        voucher_union = S_SharedSupportRoutines._merged_pids(voucher_pid_lists)
        union_inputs: list[list[str]] = [probe_product_ids, voucher_union]
        if extra_candidate_id_lists:
            union_inputs.extend(extra_candidate_id_lists)
        all_voucher_candidates = S_SharedSupportRoutines._merged_pids(union_inputs)
        empty_specs = [i for i in range(n_specs) if pools[i] is None or not pools[i].get('raw')]
        if empty_specs:
            fail_think = S_SharedSupportRoutines._narrate_step(ctx.query, {'empty_specs': empty_specs, 'empty_spec_keywords': [products[i].get('keywords', '') for i in empty_specs], 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No search hits in marginal price band n spec price_range for at least one spec.'}, fallback=f'I could not find any listing for spec(s) {empty_specs} inside the computed marginal price bands (intersection of probe min/max with parsed ranges, threshold={threshold:.2f}, allowed_total={allowed_total:.2f}). Probe/search union IDs: {all_voucher_candidates}.')
            S_PipeOperations._pipe_append_step(ctx, fail_think, search_calls)
            end_fail = S_SharedSupportRoutines._narrate_step(ctx.query, {'recommended_product_ids': S_SENTINEL_PID, 'status': 'failure', 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No marginal-band candidates for at least one spec.'}, fallback=f'Marginal-band voucher search produced no usable pool for every spec ? cannot seed `_init_picks`. Union probe/marginal candidate IDs: {all_voucher_candidates}.', force=True)
            S_PipeOperations._pipe_finalize(ctx, [S_SENTINEL_PID], 'failure', think=end_fail)
            return
        picks_list = S_SharedSupportRoutines._init_picks(pools)
        if picks_list is None:
            fail_think = S_SharedSupportRoutines._narrate_step(ctx.query, {'all_candidate_product_ids': all_voucher_candidates, 'note': 'Could not form initial picks.'}, fallback=f'Pools existed but `_init_picks` could not take one high-scoring row per spec (missing raw pool or threshold-filtered set). Union IDs: {all_voucher_candidates}.')
            S_PipeOperations._pipe_append_step(ctx, fail_think, search_calls)
            S_PipeOperations._pipe_finalize(ctx, [S_SENTINEL_PID], 'failure', think=f'Could not form initial per-spec picks. Union candidate IDs: {all_voucher_candidates}.')
            return

        def _cart_total(prs: list[dict]) -> float:
            return sum((float(x.get('price', 0) or 0.0) for x in prs))
        chosen_total = _cart_total(picks_list)
        swap_notes = 0
        for _ in range(S_BUDGET_SWAP_LIMIT):
            if chosen_total <= allowed_total + 1e-06:
                break
            swap = S_SharedSupportRoutines._swap_cheaper(products, pools, picks_list, S_VOUCHER_SCORE_FLOOR, S_MIN_SWAP_DELTA)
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
        enriched = S_SharedSupportRoutines._enrich_listings([{'product_id': str(p.get('product_id', '')), 'title': p.get('title', ''), 'price': p.get('price')} for p in picks_list])
        marginal_bands_ctx = [pools[i].get('band') if pools[i] else None for i in range(n_specs)]
        done_ctx: dict = {'selected_products': enriched, 'marginal_bands': marginal_bands_ctx, 'llm_score_floor': S_VOUCHER_SCORE_FLOOR, 'swap_price_delta': S_MIN_SWAP_DELTA, 'budget_repair_swaps': swap_notes, 'per_product_prices': [round(p, 2) for p in chosen_prices], 'total_before_discount': round(chosen_total, 2), 'total_llm_score': round(chosen_total_score, 2), 'within_voucher_window': within_window, 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'budget_constraint': voucher, 'used_budget_repair': used_budget_repair, 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates}
        if marginal_done_extra:
            done_ctx.update(marginal_done_extra)
        done_think = S_SharedSupportRoutines._narrate_step(ctx.query, done_ctx, fallback=f'Multi-spec voucher (marginal bands): `_build_margin_pools` fetched in-band listings per spec (pages 1?2 inside each computed floor/ceiling), scored with `_score_listings` and kept rows = {S_VOUCHER_SCORE_FLOOR}. Seed = best survivor per spec; then up to {S_BUDGET_SWAP_LIMIT} `_swap_cheaper` moves that shave = {S_MIN_SWAP_DELTA} per swap while staying = the score floor. Final pre-discount total={chosen_total:.2f} vs window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Product_ids={final_pids}. (probe+marginal union?{all_voucher_candidates}.)')
        S_PipeOperations._pipe_append_step(ctx, done_think, [])
        if not within_window:
            end_soft = S_SharedSupportRoutines._narrate_step(ctx.query, {'recommended_product_ids': ','.join(final_pids), 'status': 'failure', 'total_before_discount': round(chosen_total, 2), 'within_voucher_window': False, 'note': 'Cart total outside [threshold, allowed_total] after marginal search and swaps.', 'all_candidate_product_ids': all_voucher_candidates}, fallback=f'After marginal retrieval and price-down swaps, cart total={chosen_total:.2f} still violates voucher window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Returning failure with last cart IDs: {final_pids}.', force=True)
            S_PipeOperations._pipe_finalize(ctx, final_pids, 'failure', think=end_soft)
            return
        _bf_pools = [(pools[i].get('raw') or []) if pools[i] else [] for i in range(n_specs)]
        prefer_multi = S_SharedSupportRoutines._m_clause_compare_multi(list(picks_list), _bf_pools, list(products), ctx.query)
        S_PipeOperations._pipe_finalize(ctx, final_pids, 'success', think=(done_think or '') + prefer_multi)

    def _pipe_weigh_multi(ctx, leaders: list, pools: list, specs: list, n_alts: int=2) -> None:
        per_spec = []
        for i, (leader, pool, spec) in enumerate(zip(leaders, pools, specs)):
            if leader is None:
                continue
            lead_pid = str(leader.get('product_id', ''))
            lead_heur = S_SharedSupportRoutines._safe_score(leader, ctx.query, spec)
            others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid]
            try:
                others = sorted(others, key=lambda p: S_SharedSupportRoutines._composite_score(p, ctx.query, parsed_spec=spec), reverse=True)
            except Exception:
                pass
            alt_entries = [{'product_id': str(a.get('product_id', '')), 'price': a.get('price'), 'heuristic_score': S_SharedSupportRoutines._safe_score(a, ctx.query, spec)} for a in others[:n_alts]]
            prefer = ''
            if others:
                prefer = S_SharedSupportRoutines._m_clause_compare_single(leader, [others[0]], ctx.query, spec)
            per_spec.append({'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': alt_entries, '_prefer_clause': prefer})
        if not per_spec:
            return
        step_data = {'weighing': {'per_spec': [{k: v for k, v in e.items() if k != '_prefer_clause'} for e in per_spec]}}
        fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.']
        for e in per_spec:
            alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
            prefer = e.get('_prefer_clause', '')
            fb_parts.append(f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}")
        S_PipeOperations._pipe_append_step(ctx, S_SharedSupportRoutines._narrate_step(ctx.query, step_data, fallback=' '.join(fb_parts)), [])

    def _pipe_run_two_spec_voucher(ctx, params: dict, products: list[dict], voucher: dict, allowed_total: float) -> None:
        if len(products) != 2:
            S_PipeOperations._pipe_finalize(ctx, [S_SENTINEL_PID], 'failure')
            return
        threshold = float(voucher.get('threshold', 0) or 0.0)
        think_two_spec_plan = S_SharedSupportRoutines._narrate_step(ctx.query, {'stage': 'two_spec_voucher_init', 'n_specs': 2, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', '')}, fallback=f'Two-spec voucher pipeline start: threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}. Strategy ? I first probe min/max prices for each spec via `_probe_edges` (`priceasc` + `pricedesc` queries within the 1?{allowed_total:.0f} window). Those probe prices anchor two marginal price bands per spec: Band A (high-end): [{threshold}/2, allowed_total - other_min] n spec.price_range; Band B (low-end): [max(threshold - other_max, 0), allowed_total/2] n spec.price_range. Both bands are fetched (pages 1?2, =20 items each), merged and deduplicated by product_id, then batch-scored with `_score_listings`. The two ranked lists (spec[0] and spec[1]) are combined into feasible pairs: first I check if top_A + top_B = allowed_total; if not, I enumerate cross-pairs from the top-5 of each list and pick the pair with the highest sum-of-LLM-scores that satisfies threshold = price_sum = allowed_total.')
        S_PipeOperations._pipe_append_step(ctx, think_two_spec_plan, [])
        minima, maxima, probe_calls = S_SharedSupportRoutines._probe_edges(products, allowed_total)
        search_calls: list = list(probe_calls)
        think_probe = S_SharedSupportRoutines._narrate_step(ctx.query, {'stage': 'price_probe_complete', 'spec_0_keywords': products[0].get('keywords', ''), 'spec_1_keywords': products[1].get('keywords', ''), 'spec_0_min_price': round(float(minima[0]) if minima else 0.0, 2), 'spec_0_max_price': round(float(maxima[0]) if maxima else 0.0, 2), 'spec_1_min_price': round(float(minima[1]) if len(minima) > 1 else 0.0, 2), 'spec_1_max_price': round(float(maxima[1]) if len(maxima) > 1 else 0.0, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Price probes complete. spec[0] '{products[0].get('keywords', '')}': min?{(float(minima[0]) if minima else 0):.2f}, max?{(float(maxima[0]) if maxima else 0):.2f}. spec[1] '{products[1].get('keywords', '')}': min?{(float(minima[1]) if len(minima) > 1 else 0):.2f}, max?{(float(maxima[1]) if len(maxima) > 1 else 0):.2f}. Now computing Band A and Band B for each spec and fetching candidates. spec[0] Band A ceiling = {allowed_total:.2f} - {(float(minima[1]) if len(minima) > 1 else 0):.2f} = {(allowed_total - float(minima[1]) if len(minima) > 1 else allowed_total):.2f}; spec[0] Band B floor = max({threshold:.2f} - {(float(maxima[1]) if len(maxima) > 1 else 0):.2f}, 0) = {(max(threshold - float(maxima[1]), 0) if len(maxima) > 1 else max(threshold, 0)):.2f}.")
        S_PipeOperations._pipe_append_step(ctx, think_probe, probe_calls)

        def _norm_band(lo: float, hi: float, price_range: str | None) -> tuple[float, float] | None:
            band = S_SharedSupportRoutines._clip_band(min(lo, hi), max(lo, hi), price_range)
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
            seen: set[str] = set()
            merged: list[dict] = []
            bands_meta: list[dict[str, float]] = []
            for band in (band_a, band_b):
                if band is None:
                    continue
                lo, hi = band
                hits, calls = S_SharedSupportRoutines._fetch_band_hits(spec, lo, hi, limit=20)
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
            details = S_SharedSupportRoutines._load_details(pids)
            scored = S__score_listings(q, merged, details, only_product_type=bool(spec.get('only_product_type', False)))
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
            return (ranked_rows, {'bands': bands_meta, 'count': len(ranked_rows)})
        ranked_a, meta_a = _collect_spec_candidates(0)
        ranked_b, meta_b = _collect_spec_candidates(1)
        top_a_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in ranked_a[:3]]
        top_b_preview = [{'product_id': str(r.get('product_id', '')), 'price': r.get('price'), 'score': r.get('_llm_relevance_score')} for r in ranked_b[:3]]
        think_candidates = S_SharedSupportRoutines._narrate_step(ctx.query, {'stage': 'candidates_scored', 'spec_0': {'bands': meta_a.get('bands', []), 'ranked_count': meta_a.get('count', 0), 'top_3': top_a_preview}, 'spec_1': {'bands': meta_b.get('bands', []), 'ranked_count': meta_b.get('count', 0), 'top_3': top_b_preview}, 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2)}, fallback=f"Candidate pools scored. spec[0] '{products[0].get('keywords', '')}': {meta_a.get('count', 0)} candidates from bands {meta_a.get('bands', [])}; top-3 by LLM score: {top_a_preview}. spec[1] '{products[1].get('keywords', '')}': {meta_b.get('count', 0)} candidates from bands {meta_b.get('bands', [])}; top-3 by LLM score: {top_b_preview}. Now selecting the best feasible pair: first try top_A + top_B = {allowed_total:.2f}; if that fails, enumerate pairs from top-5 of each list, score each pair by (sum_llm_scores, prio_spec_score, prio_rank, other_spec_score, other_rank), take the highest-ranked pair satisfying threshold={threshold:.2f} = sum_price = {allowed_total:.2f}.")
        S_PipeOperations._pipe_append_step(ctx, think_candidates, [])
        if not ranked_a or not ranked_b:
            top_a_pid = str(ranked_a[0].get('product_id', '')) if ranked_a else None
            top_b_pid = str(ranked_b[0].get('product_id', '')) if ranked_b else None
            fail = S_SharedSupportRoutines._narrate_step(ctx.query, {'status': 'failure', 'note': 'Could not gather voucher candidates for one or both specs.', 'spec_0': meta_a, 'spec_1': meta_b, 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f"Two-spec voucher pipeline: could not populate both marginal candidate lists. `_probe_edges` + dual-band `_fetch_band_hits` per spec returned empty for one side (allowed_total={allowed_total:.2f}, threshold={threshold:.2f}). Diagnostics ? spec[0] top PID={top_a_pid or 'none'}; spec[1] top PID={top_b_pid or 'none'}.", force=True)
            S_PipeOperations._pipe_append_step(ctx, fail, search_calls)
            S_PipeOperations._pipe_finalize(ctx, [S_SENTINEL_PID], 'failure', think=fail)
            return
        prio_spec = min([0, 1], key=lambda i: (S__richness_rank(products[i]), i))
        other_spec = 1 - prio_spec
        top_a, top_b = (ranked_a[0], ranked_b[0])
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
                fail = S_SharedSupportRoutines._narrate_step(ctx.query, {'status': 'failure', 'note': 'No feasible pair found under allowed_total.', 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2)}, fallback=f'Two-spec voucher: after `_score_listings` ranking, no pair of SKUs had price_sum = allowed_total={allowed_total:.2f} while staying above threshold={threshold:.2f} (pair enumeration from top-ranked rows failed). Top singletons ? spec[0] PID={top_a_pid} @ {top_a_price:.2f}; spec[1] PID={top_b_pid} @ {top_b_price:.2f}.', force=True)
                S_PipeOperations._pipe_append_step(ctx, fail, search_calls)
                S_PipeOperations._pipe_finalize(ctx, [S_SENTINEL_PID], 'failure', think=fail)
                return

            def _pair_key(pr: dict[str, Any]) -> tuple[float, float, int, float, int]:
                a, b = (pr['a'], pr['b'])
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
        think_pair_sel = S_SharedSupportRoutines._narrate_step(ctx.query, {'stage': 'pair_selection', 'method': _pair_method, 'chosen_spec0': {'product_id': str(chosen[0].get('product_id', '')), 'price': chosen[0].get('price'), 'llm_score': round(_sc_a, 1)}, 'chosen_spec1': {'product_id': str(chosen[1].get('product_id', '')), 'price': chosen[1].get('price'), 'llm_score': round(_sc_b, 1)}, 'pair_price_sum': round(_pair_sum, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'prio_spec': prio_spec}, fallback=f'Pair selection ({_pair_method}). The two ranked candidate lists (spec[0] and spec[1]) were combined into feasible pairs satisfying threshold={threshold:.2f} ? price_sum ? allowed_total={allowed_total:.2f}. ' + (f'The top-ranked items from each list (top_A + top_B) had sum_price ? allowed_total so they were accepted directly without needing partner search. ' if _pair_method == 'top-pair direct' else f'The top pair exceeded allowed_total, so a partner-search enumerated the top-5 of each ranked list and found the cheapest feasible partner for each anchor. Candidate pairs were deduplicated and sorted by: (1) sum of LLM relevance scores, (2) priority-spec score (spec[{prio_spec}] has higher richness rank), (3) priority-spec rank, (4) other-spec score, (5) other-spec rank. The highest-ranked feasible pair was selected. ') + f"Selected: spec[0] pid={str(chosen[0].get('product_id', ''))} " + f"@ ?{chosen[0].get('price')} (LLM score={_sc_a:.1f}), " + f"spec[1] pid={str(chosen[1].get('product_id', ''))} " + f"@ ?{chosen[1].get('price')} (LLM score={_sc_b:.1f}). " + f'Combined pre-discount total = {_pair_sum:.2f}.')
        S_PipeOperations._pipe_append_step(ctx, think_pair_sel, [])
        ordered_pids = [str(chosen[0].get('product_id', '')).strip(), str(chosen[1].get('product_id', '')).strip()]
        if not ordered_pids[0] or not ordered_pids[1]:
            S_PipeOperations._pipe_finalize(ctx, [S_SENTINEL_PID], 'failure')
            return
        total_price = float(chosen[0].get('price', 0) or 0.0) + float(chosen[1].get('price', 0) or 0.0)
        done = S_SharedSupportRoutines._narrate_step(ctx.query, {'selected_products': S_SharedSupportRoutines._enrich_listings([{'product_id': ordered_pids[0]}, {'product_id': ordered_pids[1]}]), 'total_before_discount': round(total_price, 2), 'allowed_total': round(allowed_total, 2), 'threshold': round(threshold, 2), 'budget_constraint': voucher, 'spec_candidate_meta': [meta_a, meta_b], 'note': 'Two-spec voucher: dual marginal bands per spec, LLM-scored, then best feasible pair selected. Method: ' + _pair_method + '.'}, fallback=f"Two-spec voucher complete. Pipeline: (1) `_probe_edges` sampled priceasc + pricedesc to anchor min/max prices per spec. (2) Two price bands per spec (Band A = high-end headroom, Band B = low-end headroom) were fetched (pages 1-2, ?20 items each), merged and deduplicated. (3) `_score_listings` assigned LLM relevance scores 0-10 to each candidate. (4) Pairs were formed and ranked; the winning pair was selected via '{_pair_method}'. Chosen product_ids={ordered_pids}. Pre-discount total = {total_price:.2f} (threshold={threshold:.2f}, allowed_total={allowed_total:.2f}, user budget={voucher.get('budget')}).")
        prefer_multi = S_SharedSupportRoutines._m_clause_compare_multi([chosen[0], chosen[1]], [list(ranked_a), list(ranked_b)], list(products), ctx.query)
        S_PipeOperations._pipe_append_step(ctx, done, search_calls)
        S_PipeOperations._pipe_finalize(ctx, ordered_pids, 'success', think=(done or '') + prefer_multi)

    def _pipe_finalize(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
        S_FinalizationRelay.emit_recommendation(ctx, product_ids, status, think, llm_reason)

    def _pipe_run_shop(ctx, params: dict) -> None:
        result = S_PipeOperations._pipe_process_shop_query(ctx, params)
        if result:
            S_PipeOperations._pipe_finalize(ctx, result.product_ids, 'success', think=result.think)

    def _pipe_run_voucher(ctx, params: dict) -> None:
        products = params.get('products', [])
        n_specs = len(products)
        if not products:
            S_PipeOperations._pipe_finalize(ctx, [S_SENTINEL_PID], 'failure', think='No product specs found in voucher query.')
            return
        voucher = S_SharedSupportRoutines._norm_voucher(params.get('voucher'))
        allowed_total = S_SharedSupportRoutines._voucher_ceiling(voucher)
        if not allowed_total or allowed_total <= 0:
            S_PipeOperations._pipe_finalize(ctx, [S_SENTINEL_PID], 'failure', think='Could not calculate allowed total from voucher parameters.')
            return
        if n_specs == 2:
            S_PipeOperations._pipe_run_two_spec_voucher(ctx, params, products, voucher, float(allowed_total))
            return
        kw_list = [spec.get('keywords', '') for spec in products]
        think_analyze = S_SharedSupportRoutines._narrate_step(ctx.query, {'product_count': n_specs, 'budget': voucher.get('budget'), 'allowed_total': round(allowed_total, 2), 'products': [{'keywords': spec.get('keywords'), 'price_range': spec.get('price_range')} for spec in products]}, fallback=f"Voucher plan ({n_specs} specs, greedy-fill strategy). Allowed pre-discount cart total = {allowed_total:.2f} (derived from: budget={voucher.get('budget')} minus the discount the voucher gives when threshold={float(voucher.get('threshold', 0) or 0):.2f} is met). This step issues one pricedesc scan per spec (price band 1-{allowed_total:.0f}) to observe the highest in-stock price. That max-price probe tells us which spec is most expensive so we can fill the cart in descending-expense order: filling the most expensive slot first minimises the risk of dead-ends where the remaining budget is too small to satisfy a pricey spec after a cheap one has already consumed headroom. Each greedy slot computes a live ceiling = allowed_total - spent_so_far - reserved_lo_from_other_specs, intersects that with the spec's own price_range, fetches pages 1-2, and uses _elect_best to pick the winner.")
        scan_calls: list = []
        max_prices: list[float] = []
        for spec in products:
            sp = S_SharedSupportRoutines._spec_to_query(spec, include_price=False)
            sp['price'] = f'1-{allowed_total:.0f}'
            sp['sort'] = 'pricedesc'
            r = S_SharedSupportRoutines._call_api('find_product', sp)
            scan_calls.append(r)
            found = r.get('result') or []
            max_prices.append(float(found[0].get('price', 0)) if found else 0.0)
        S_PipeOperations._pipe_append_step(ctx, think_analyze, scan_calls)
        remaining: list[int] = sorted(range(n_specs), key=lambda i: max_prices[i], reverse=True)
        priority_order_meta = [{'spec_idx': i, 'keywords': products[i].get('keywords', ''), 'pricedesc_max_observed': max_prices[i], 'fill_priority': rank + 1} for rank, i in enumerate(remaining)]
        think_priority = S_SharedSupportRoutines._narrate_step(ctx.query, {'stage': 'greedy_fill_order', 'allowed_total': round(allowed_total, 2), 'threshold': float(voucher.get('threshold', 0) or 0), 'n_specs': n_specs, 'priority_order': priority_order_meta}, fallback=f'Greedy fill order: I observed the highest-priced listing per spec from the `pricedesc` scan and sort specs by that observed maximum descending ? the spec with the most expensive items is filled first (it consumes the most budget, so constraining it early avoids dead ends). Fill priority: ' + ', '.join((f"spec[{i}] '{products[i].get('keywords', '')}' (max?{max_prices[i]:.0f})" for i in remaining)) + f". For each position the algorithm computes a live price band: ceiling = allowed_total - spent_so_far - sum(parsed_lo for remaining unpicked specs); floor = allowed_total/{n_specs} for the first pick, else 1. The intersection with the spec's own `price_range` gives the final search window. Within that window I call `find_product` (pages 1?2), then `_elect_best` to pick the winner.")
        S_PipeOperations._pipe_append_step(ctx, think_priority, [])
        picked_products: list[S_AgentConfigRegistry.ListingRow] = []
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
                reserved = sum((lo or 0.0 for oi in others_ci for lo, _ in [S_ParseOperations._parse_price_opt(products[oi].get('price_range'))]))
                ceiling = allowed_total - spent - reserved
                floor = (allowed_total / n_specs if is_anchor else 1.0) if n_specs > 1 else 1.0
                orig_lo, orig_hi = S_ParseOperations._parse_price_opt(products[ci].get('price_range'))
                if n_specs == 1:
                    threshold = float(voucher.get('threshold', 0) or 0)
                    final_lo = max(orig_lo if orig_lo is not None else 0.0, threshold)
                    final_hi = min(orig_hi if orig_hi is not None else float('inf'), allowed_total)
                else:
                    final_lo = max(orig_lo if orig_lo is not None else 0.0, floor)
                    final_hi = min(orig_hi if orig_hi is not None else float('inf'), ceiling)
                if final_lo > final_hi:
                    continue
                sp = S_SharedSupportRoutines._spec_to_query(products[ci], include_price=False)
                sp['price'] = f'{final_lo:.0f}-{final_hi:.0f}'
                cands_in_range: list[S_AgentConfigRegistry.ListingRow] = []
                seen_pids: set[str] = set()
                for pg in range(1, 3):
                    r = S_SharedSupportRoutines._call_api('find_product', {**sp, 'page': pg})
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
                details = S_SharedSupportRoutines._load_details(cpids)
                chosen = S__elect_best(search_q, cands_in_range, details, only_product_type=bool(products[ci].get('only_product_type', False)), model=S_BACKUP_LLM_)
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
                think_pick = S_SharedSupportRoutines._narrate_step(ctx.query, {'cart_slot': position + 1, 'total_slots': n_specs, 'spec_idx': ci, 'spec_keywords': products[ci].get('keywords', ''), 'price_band_used': f'{final_lo:.0f}-{final_hi:.0f}', 'candidates_found': len(cands_in_range), 'candidates': _cand_summary, 'chosen_product_id': str(chosen.get('product_id', '')), 'chosen_shop_id': str(chosen.get('shop_id', '')), 'chosen_price': round(_pick_price, 2), 'spent_so_far': round(_new_spent, 2), 'budget_remaining': round(allowed_total - _new_spent, 2), 'slots_remaining': _remaining_slots}, fallback=f"Cart slot {position + 1}/{n_specs} filled: spec[{ci}] '{products[ci].get('keywords', '')}' ? product_id={chosen.get('product_id', '')} shop_id={chosen.get('shop_id', '')} price={_pick_price:.2f} (band {final_lo:.0f}?{final_hi:.0f}, {len(cands_in_range)} candidates: [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ?' + str(r.get('price', '')) for r in cands_in_range[:5]))}]; `_elect_best` picked the winner). Spent so far: {_new_spent:.2f} / {allowed_total:.2f}. " + (f'Remaining specs to fill: {_remaining_slots}.' if _remaining_slots > 0 else 'All specs filled ? proceeding to final cart check.'))
                S_PipeOperations._pipe_append_step(ctx, think_pick, [])
                break
            if not found_valid:
                already_picked_pids = [str(p.get('product_id', '')) for p in picked_products if p.get('product_id')]
                think_fail = S_SharedSupportRoutines._narrate_step(ctx.query, {'cart_slot': position, 'n_specs': n_specs, 'allowed_total': round(allowed_total, 2), 'spent_so_far': round(spent, 2), 'already_picked_product_ids': already_picked_pids, 'note': f'No product found for cart slot {position}/{n_specs} that fits within the remaining voucher budget.'}, fallback=f'Greedy voucher fill stalled at cart slot {position}/{n_specs}: no spec produced listings inside the remaining price band after reserving minima from unpicked specs (spent_so_far={spent:.2f}, hard ceiling allowed_total={allowed_total:.2f}). ' + (f'PIDs already chosen: {already_picked_pids}. ' if already_picked_pids else '') + 'Aborting with failure.')
                S_PipeOperations._pipe_append_step(ctx, think_fail, budget_calls)
                S_PipeOperations._pipe_finalize(ctx, [S_SENTINEL_PID], 'failure', think=f'Could not find a product for cart slot {position}/{n_specs} within the voucher budget constraints (allowed_total={allowed_total:.2f}). ' + (f'Already picked PIDs: {already_picked_pids}.' if already_picked_pids else ''))
                return
        pid_by_spec = {orig_idx: str(picked_products[pos].get('product_id', '')) for pos, orig_idx in enumerate(picked_orig_idx)}
        price_by_spec = {orig_idx: float(picked_products[pos].get('price', 0)) for pos, orig_idx in enumerate(picked_orig_idx)}
        ordered_pids = [pid_by_spec[sidx] for sidx in range(n_specs)]
        total_price = sum(price_by_spec.values())
        enriched = S_SharedSupportRoutines._enrich_listings([{'product_id': pid_by_spec[sidx], 'title': picked_products[picked_orig_idx.index(sidx)].get('title', ''), 'price': picked_products[picked_orig_idx.index(sidx)].get('price')} for sidx in range(n_specs)])
        leaders_v: list = [None] * n_specs
        pools_v: list = [[]] * n_specs
        for pos, orig_idx in enumerate(picked_orig_idx):
            leaders_v[orig_idx] = picked_products[pos]
            pools_v[orig_idx] = picked_pools[pos] if pos < len(picked_pools) else []
        S_PipeOperations._pipe_weigh_multi(ctx, leaders_v, pools_v, products)
        cc = None
        if len(products) == len(enriched):
            cc = [S_SharedSupportRoutines._verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(products, enriched)]
        fb_done = f"Voucher greedy-fill complete ({n_specs} specs). Pre-discount cart total = {total_price:.2f} vs allowed_total = {allowed_total:.2f} (user budget = {voucher.get('budget')}). The greedy algorithm filled each slot in descending max-price order to minimise dead-ends, constraining each slot to a live price band that reserved minimum spend for remaining specs. `_elect_best` was called per slot to pick the highest-relevance product within the band. `_pipe_weigh_multi` narrated the per-spec candidate comparison; `_verify_pick` checked each winner. Final ordered product_ids={ordered_pids}."
        prefer_multi = S_SharedSupportRoutines._m_clause_compare_multi(list(leaders_v), list(pools_v), list(products), ctx.query)
        ctx_done: dict = {'selected_products': enriched, 'total_before_discount': round(total_price, 2), 'budget_constraint': voucher}
        if cc is not None:
            ctx_done['constraint_checks'] = cc
        think_done = S_SharedSupportRoutines._narrate_step(ctx.query, ctx_done, fallback=fb_done + prefer_multi)
        S_PipeOperations._pipe_append_step(ctx, think_done, budget_calls)
        S_PipeOperations._pipe_finalize(ctx, ordered_pids, 'success', think=(think_done or '') + prefer_multi)

    def _pipe_append_step(ctx: '_PipeCtx', think: str, tool_results: list, response: str='') -> None:
        compact = [S_SharedSupportRoutines._compact_result(tc) for tc in tool_results or []]
        ctx.steps.append(create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1))

    def _pipe_process_shop_query(ctx, params: dict) -> S__ShopResult | None:
        specs = params.get('products', [])
        n_specs = len(specs)
        if not specs:
            S_PipeOperations._pipe_finalize(ctx, [S_SENTINEL_PID], 'failure', think='No product specs found in shop query.')
            return None
        voucher_budget: tuple[float, float] | None = None
        if n_specs in (2, 3) and bool(params.get('is_shop_voucher')) and params.get('voucher'):
            vn = S_SharedSupportRoutines._norm_voucher(params.get('voucher'))
            ceiling = S_SharedSupportRoutines._voucher_ceiling(vn)
            if ceiling is not None and ceiling > 0:
                voucher_budget = (float(vn.get('threshold', 0) or 0.0), float(ceiling))
        kw_list = [s.get('keywords') or s.get('q', '') for s in specs]
        think_analyze = S_SharedSupportRoutines._narrate_step(ctx.query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fallback=f"Same-shop task: I must find all {n_specs} product line-items in one seller. For each spec I run catalog search (`find_product`) for up to 3 pages, deduping by `product_id` and stopping after at most {S_TWO_SPEC_COLLECT_CAP} listings per spec. Per-spec keywords: {kw_list}. Parsed price bands: {[s.get('price_range') for s in specs]}. Service filters: {[s.get('service') for s in specs]}.")
        all_results: list[list[S_AgentConfigRegistry.ListingRow]] = []
        search_calls: list = []
        if n_specs == 2:
            max_pages = 4
            collect_cap = 40
        else:
            max_pages = 3
            collect_cap = S_TWO_SPEC_COLLECT_CAP
        for spec in specs:
            base_params = S_SharedSupportRoutines._spec_to_query(spec)
            hits: list[S_AgentConfigRegistry.ListingRow] = []
            seen: set[str] = set()
            for pg in range(1, max_pages + 1):
                if collect_cap is not None and len(hits) >= collect_cap:
                    break
                response = S_SharedSupportRoutines._call_api('find_product', {**base_params, 'page': pg})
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
        cand_ids_by_spec = [S_SharedSupportRoutines._pid_list(rows) for rows in all_results]
        all_cand_ids = S_SharedSupportRoutines._merged_pids(cand_ids_by_spec)
        cand_details_by_spec = [[{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in rows[:10]] for rows in all_results]
        think_pool = S_SharedSupportRoutines._narrate_step(ctx.query, {'product_count': n_specs, 'spec_keywords': kw_list, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'candidate_details_by_spec': cand_details_by_spec}, fallback=f'Retrieval done. Per-spec candidate pools (pid/shop/price): ' + ' | '.join((f"spec[{i}] '{kw_list[i]}': [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ₱' + str(r.get('price', '')) for r in all_results[i][:5]))}]" for i in range(n_specs))) + f'. Union ids={all_cand_ids}. Next I batch-score every row with `_score_listings` (relevance 0–10) and keep only items with score ≥ {S_SHOP_SCORE_MIN} for same-shop coverage analysis.')
        S_PipeOperations._pipe_append_step(ctx, think_analyze, search_calls)
        S_PipeOperations._pipe_append_step(ctx, think_pool, [])
        think_scoring_plan = S_SharedSupportRoutines._narrate_step(ctx.query, {'stage': 'batch_scoring', 'score_threshold': S_SHOP_SCORE_MIN, 'product_count': n_specs, 'spec_keywords': kw_list}, fallback=f"Scoring strategy: for each of the {n_specs} spec pools I call `_score_listings`, which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). The scorer assigns an integer relevance score 0–10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {S_SHOP_SCORE_MIN}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A — exactly 1 full-coverage shop → pick first high-scoring product per spec from that shop; Case B — 2+ full-coverage shops → rank by heuristic score sum, take top {S_SHOP_TOP_N}, LLM-elect winner shop + one item per spec; Case C — no full-coverage shop → bidirectional two-spec / three-spec pipelines or `_anchor_strategy`.")
        S_PipeOperations._pipe_append_step(ctx, think_scoring_plan, [])
        spec_scored: list[list[tuple[S_AgentConfigRegistry.ListingRow, float]]] = []
        score_floor = S_SHOP_SCORE_MIN
        for sidx, (spec, products) in enumerate(zip(specs, all_results)):
            search_q = spec.get('query') or spec.get('keywords') or ctx.query
            pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
            details = S_SharedSupportRoutines._load_details(pids)
            scored_pairs = S__score_listings(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)))
            filtered = [(p, sc) for p, sc in scored_pairs if sc >= score_floor]
            spec_scored.append(filtered)
        filtered_results: list[list[S_AgentConfigRegistry.ListingRow]] = [[p for p, _ in scored] for scored in spec_scored]
        shop_coverage = S__index_by_shop(filtered_results)
        full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == n_specs]
        scoring_summary = [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'total_collected': len(all_results[sidx]), 'passed_threshold': len(spec_scored[sidx]), 'candidate_product_ids': cand_ids_by_spec[sidx], 'top_candidates': [{'product_id': str(p.get('product_id', '')), 'shop_id': str(p.get('shop_id', '')), 'title': p.get('title', ''), 'price': p.get('price'), 'score': sc} for p, sc in spec_scored[sidx][:5]]} for sidx in range(n_specs)]
        fb_scoring = f'Scoring phase: for each spec I called `_score_listings` on that spec’s search results (details from `view_product_information`), then dropped candidates below {score_floor}/10. ' + ' | '.join((f"spec[{sidx}] '{specs[sidx].get('keywords', '')}': {len(spec_scored[sidx])}/{len(all_results[sidx])} passed; top=[{', '.join(('pid=' + str(p.get('product_id', '')) + ' shop=' + str(p.get('shop_id', '')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for p, sc in spec_scored[sidx][:5]))}]" for sidx in range(n_specs))) + f". I then group surviving rows by `shop_id`: a “full-coverage” shop appears in every spec’s filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
        think_scoring = S_SharedSupportRoutines._narrate_step(ctx.query, {'scoring_summary': scoring_summary, 'score_threshold': score_floor, 'full_coverage_shops_found': len(full_shops), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_scoring)
        S_PipeOperations._pipe_append_step(ctx, think_scoring, [])
        if full_shops:
            case_label = f"Case {('A' if len(full_shops) == 1 else 'B')}"
            case_desc = f'Exactly 1 shop covers every spec — taking it directly as the winner.' if len(full_shops) == 1 else f'{len(full_shops)} shops each carry products for all {n_specs} specs. I will rank them by summed per-spec heuristic score (`_sort_shops`), keep the top {S_SHOP_TOP_N}, then let the item-judge LLM (`_choose_shop_llm`) pick the best shop and the best product per spec.'
        else:
            case_label = 'Case C'
            case_desc = f"No shop has products in every spec's filtered pool. " + (f'For {n_specs} specs I use the bidirectional two-spec pipeline (top-{S_TWO_SPEC_TOP_SHOPS} shops per spec, cross-spec pool ≤{S_TWO_SPEC_BIDIR_POOL_CAP}, item-judge both legs, pick direction with highest sum-of-scores).' if n_specs == 2 else f'For {n_specs} specs I classify the sub-case (single-top-scorer → three-spec pipeline; other modes → `_anchor_strategy`). `_anchor_strategy` first tries partial-coverage fill (n−1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops → `_sort_shops` → `_choose_shop_llm`) to elect the winning shop and one product per spec.' if n_specs == 3 else f'For {n_specs} specs, `_anchor_strategy` first tries partial-coverage fill (n−1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec.')
        think_route = S_SharedSupportRoutines._narrate_step(ctx.query, {'resolution_case': case_label, 'full_coverage_shops_count': len(full_shops), 'full_coverage_shop_ids': full_shops[:10], 'n_specs': n_specs}, fallback=f'Resolution routing: {case_label}. {case_desc}')
        S_PipeOperations._pipe_append_step(ctx, think_route, [])
        if n_specs not in S_AgentConfigRegistry.SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS and len(full_shops) == 1:
            shop_id = full_shops[0]
            used_ids: set[str] = set()
            chosen_pids: list[str] = []
            chosen_products: list[S_AgentConfigRegistry.ListingRow] = []
            for sidx in range(n_specs):
                picked: S_AgentConfigRegistry.ListingRow | None = None
                for p in shop_coverage[shop_id].get(sidx, []):
                    pid = str(p.get('product_id', ''))
                    if pid and pid not in used_ids:
                        chosen_pids.append(pid)
                        used_ids.add(pid)
                        picked = p
                        break
                chosen_products.append(picked or {})
            if len(chosen_pids) == n_specs:
                enriched = S_SharedSupportRoutines._enrich_listings([{'product_id': pid} for pid in chosen_pids])
                leaders_a: list = []
                pools_a: list = []
                for sidx in range(n_specs):
                    pool = list(shop_coverage[shop_id].get(sidx, []) or [])
                    broader = list(filtered_results[sidx]) if sidx < len(filtered_results) else []
                    seen_aug = {str(p.get('product_id', '') or '') for p in pool}
                    for extra in broader:
                        epid = str(extra.get('product_id', '') or '')
                        if epid and epid not in seen_aug:
                            pool.append(extra)
                            seen_aug.add(epid)
                    pools_a.append(pool)
                    lead_pid = chosen_pids[sidx]
                    lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                    leaders_a.append(lead)
                S_PipeOperations._pipe_weigh_multi(ctx, leaders_a, pools_a, specs)
                cc = None
                if len(specs) == len(enriched):
                    cc = [S_SharedSupportRoutines._verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
                prefer_multi = S_SharedSupportRoutines._m_clause_compare_multi(leaders_a, pools_a, specs, ctx.query)
                ctx_found: dict = {'shop_id': shop_id, 'note': 'Only one shop found covering all product specs.', 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
                if cc is not None:
                    ctx_found['constraint_checks'] = cc
                think_found = S_SharedSupportRoutines._narrate_step(ctx.query, ctx_found, fallback=f'Exactly one shop satisfies all specs after scoring: shop_id={shop_id}. For each spec I take the first high-scoring product from that shop’s `shop_coverage` slice (unique product_ids, one per spec). Chosen product_ids={chosen_pids}. I then ran multi-spec weighing and keyword/price `_verify_pick` against each parsed spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.){prefer_multi}')
                return S__ShopResult(shop_id=str(shop_id), product_ids=list(chosen_pids), think=think_found, leader_products=[dict(p) if p else {} for p in chosen_products], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        if n_specs not in S_AgentConfigRegistry.SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS and len(full_shops) > 1:
            preranked = S__sort_shops(full_shops, shop_coverage, specs, ctx.query)
            top_pool = preranked[:S_SHOP_TOP_N]
            shop_id, chosen = S__choose_shop_llm(top_pool, shop_coverage, specs, ctx.query)
            chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
            if shop_id and len(chosen_ids) == n_specs:
                enriched = S_SharedSupportRoutines._enrich_listings([{'product_id': pid} for pid in chosen_ids])
                llm_reasoning = [{'spec_index': sidx, 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx]['reason'], 'relevance_score': chosen[sidx]['score']} for sidx in range(n_specs) if sidx in chosen]
                leaders_b: list = []
                pools_b: list = []
                for sidx in range(n_specs):
                    pool = list((shop_coverage.get(shop_id) or {}).get(sidx, []) or [])
                    broader = list(filtered_results[sidx]) if sidx < len(filtered_results) else []
                    seen_aug = {str(p.get('product_id', '') or '') for p in pool}
                    for extra in broader:
                        epid = str(extra.get('product_id', '') or '')
                        if epid and epid not in seen_aug:
                            pool.append(extra)
                            seen_aug.add(epid)
                    pools_b.append(pool)
                    lead_pid = chosen.get(sidx, {}).get('product_id', '')
                    lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                    if lead is not None:
                        lead = dict(lead)
                        lead['_llm_reason'] = chosen.get(sidx, {}).get('reason', '')
                        lead['_llm_relevance_score'] = chosen.get(sidx, {}).get('score', 0)
                    leaders_b.append(lead)
                S_PipeOperations._pipe_weigh_multi(ctx, leaders_b, pools_b, specs)
                cc = None
                if len(specs) == len(enriched):
                    cc = [S_SharedSupportRoutines._verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
                prefer_multi = S_SharedSupportRoutines._m_clause_compare_multi(leaders_b, pools_b, specs, ctx.query)
                ctx_found = {'shop_id': shop_id, 'note': f'{len(full_shops)} full-coverage shops prefiltered to top {min(len(full_shops), S_SHOP_TOP_N)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': enriched, 'llm_reasoning': llm_reasoning, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
                if cc is not None:
                    ctx_found['constraint_checks'] = cc
                think_found = S_SharedSupportRoutines._narrate_step(ctx.query, ctx_found, fallback=f'Multiple shops ({len(full_shops)}) had full coverage after filtering. I rank them with `_sort_shops` (sum of best per-spec title heuristics), keep the top {len(top_pool)} candidate shops (cap {S_SHOP_TOP_N}), then `_choose_shop_llm` picks one winner and a product per spec with per-spec judge reasons/scores. Winning shop_id={shop_id}, product_ids={chosen_ids}. Finally: `_weigh_multi` + `_verify_pick` per spec. (Pools by_spec={cand_ids_by_spec}, union={all_cand_ids}.){prefer_multi}')
                return S__ShopResult(shop_id=str(shop_id), product_ids=list(chosen_ids), think=think_found, leader_products=[dict(lp) if lp else {} for lp in leaders_b], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        if not full_shops:
            spec_scored_case_c = S__filter_spec_floor(spec_scored, S_TWO_SPEC_SCORE_FLOOR)
            if n_specs == 2:
                pair_res = S__pipe_two_spec_resolve(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                if pair_res is not None:
                    return pair_res
            if n_specs == 3:
                c_mode = S__classify_case_c(spec_scored_case_c, specs)
                if c_mode == 1:
                    triple_res = S__pipe_three_spec_resolve(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                    if triple_res is not None:
                        return triple_res
        resolved_pids, case_c_ctx = S__anchor_strategy(specs, spec_scored, shop_coverage, ctx.query, n_specs, is_shop_voucher=bool(params.get('is_shop_voucher', False)), voucher_budget=voucher_budget)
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
            think_case_c = S_SharedSupportRoutines._narrate_step(ctx.query, {'case_c_resolution': case_c_ctx, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_case_c)
            S_PipeOperations._pipe_append_step(ctx, think_case_c, [])
            winner_shop = str(case_c_ctx.get('anchor', {}).get('shop_id') or case_c_ctx.get('winner_shop_id', 'resolved'))
            enriched = S_SharedSupportRoutines._enrich_listings([{'product_id': pid} for pid in resolved_pids])
            leaders_c = [dict(info) for info in enriched]
            pools_c = []
            for sidx in range(n_specs):
                lead_pid_c = str(enriched[sidx].get('product_id', '') or '') if sidx < len(enriched) else ''
                broader = list(filtered_results[sidx]) if sidx < len(filtered_results) else []
                pool_c = [leaders_c[sidx]] if sidx < len(leaders_c) else []
                seen_aug = {lead_pid_c}
                for extra in broader:
                    epid = str(extra.get('product_id', '') or '')
                    if epid and epid not in seen_aug:
                        pool_c.append(extra)
                        seen_aug.add(epid)
                pools_c.append(pool_c)
            S_PipeOperations._pipe_weigh_multi(ctx, leaders_c, pools_c, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [S_SharedSupportRoutines._verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            prefer_multi = S_SharedSupportRoutines._m_clause_compare_multi(leaders_c, pools_c, specs, ctx.query)
            pick_lines = '; '.join((f"pid {str(info.get('product_id', ''))} '{str(info.get('title', ''))[:60]}' ₱{info.get('price')}" for info in enriched or []))
            ctx_found: dict = {'shop_id': winner_shop, 'selected_products': enriched, 'llm_reasoning': case_c_ctx.get('filled_specs', []), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            think_found = S_SharedSupportRoutines._narrate_step(ctx.query, ctx_found, fallback=f'Case C — no shop had all specs in the filtered pools, so `_anchor_strategy` ran (resolution_mode={resolution_mode}): ' + (f"partial-coverage fill: shop {case_c_ctx.get('winner_shop_id')} covered {n_specs - 1}/{n_specs} specs; missing spec filled by in-shop search." if resolution_mode == 4 else f'anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, re-scored, then Case-B logic elected shop_id={winner_shop}.' if resolution_mode == 5 else f'anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop.') + f' Final shop_id={winner_shop}; per-spec picks: {pick_lines}. All {len(resolved_pids)} product_ids come from that seller.{prefer_multi}')
            return S__ShopResult(shop_id=winner_shop, product_ids=list(resolved_pids), think=think_found, leader_products=list(leaders_c), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        is_shop_voucher = bool(params.get('is_shop_voucher', False))
        if is_shop_voucher:
            best_per_spec_pids: list[str] = []
            for scored in spec_scored:
                pid = str(scored[0][0].get('product_id', '')) if scored else ''
                if pid:
                    best_per_spec_pids.append(pid)
            if len(best_per_spec_pids) == n_specs:
                fallback_think = S_SharedSupportRoutines._narrate_step(ctx.query, {'recommended_product_ids': best_per_spec_pids, 'status': 'success', 'note': f'Anchor strategy could not find a single shop covering all {n_specs} specs. Falling back to top-1 per spec across shops. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=f'Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate per spec (first entry in each scored pool after threshold), which may come from different shops: product_ids={best_per_spec_pids}. This is a last-resort fallback — it does not guarantee one seller for all items.')
                return S__ShopResult(shop_id='cross-shop-fallback', product_ids=list(best_per_spec_pids), think=fallback_think, leader_products=[], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        end_fail = S_SharedSupportRoutines._narrate_step(ctx.query, {'recommended_product_ids': S_SENTINEL_PID, 'status': 'failure', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'note': f'Could not find a single shop carrying all {n_specs} required products.'}, fallback=f'Shop task failed: after retrieval, `_score_listings` filtering, Case C bidirectional/three-spec attempts, and `_anchor_strategy`, no seller covers every spec. No cross-shop fallback applies here (non–shop-voucher query). Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}.', force=True)
        S_PipeOperations._pipe_finalize(ctx, [S_SENTINEL_PID], 'failure', think=end_fail)
        return None
S__F = TypeVar('_F', bound=Callable[..., Any])

def S__instrument_stage(stage_id: str) -> Callable[[S__F], S__F]:

    def _wrap(fn: S__F) -> S__F:

        def _inner(*args: Any, **kwargs: Any) -> Any:
            S_SessionTelemetryLattice.relay_stage(f'{stage_id}.enter')
            try:
                return fn(*args, **kwargs)
            finally:
                S_SessionTelemetryLattice.relay_stage(f'{stage_id}.exit')
        return _inner
    return _wrap
S__MODEL_TABLES: dict[str, dict[str, Any]] = {'openrouter': {'PRODUCT_PARSE_': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_': 'deepseek/deepseek-v3.2', 'FINAL_FALLBAC_': 'google/gemma-4-31b-it', 'PRODUCT_RANK_': 'deepseek/deepseek-chat-v3.1', 'BACKUP_LLM_': 'deepseek/deepseek-chat-v3.1', 'SHOP_PARSE_': 'deepseek/deepseek-v3.2', 'PARSE_CHAIN': ['deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it'], 'PICK_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it']}, 'chutes': {'PRODUCT_PARSE_': 'deepseek-ai/DeepSeek-V3.2-TEE', 'VOUCHER_PARSE_': 'deepseek-ai/DeepSeek-V3.2-TEE', 'FINAL_FALLBAC_': 'google/gemma-4-31B-turbo-TEE', 'PRODUCT_RANK_': 'zai-org/GLM-5.1-TEE', 'BACKUP_LLM_': 'deepseek-ai/DeepSeek-V3.2-TEE', 'SHOP_PARSE_': 'deepseek-ai/DeepSeek-V3.2-TEE', 'PARSE_CHAIN': ['deepseek-ai/DeepSeek-V3.2-TEE', 'zai-org/GLM-5.1-TEE', 'google/gemma-4-31B-turbo-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE'], 'PICK_CHAIN': ['deepseek-ai/DeepSeek-V3.2-TEE', 'zai-org/GLM-5.1-TEE', 'google/gemma-4-31B-turbo-TEE'], 'SCORE_CHAIN': ['deepseek-ai/DeepSeek-V3.2-TEE', 'zai-org/GLM-5.1-TEE', 'google/gemma-4-31B-turbo-TEE']}}
S__INFERENCE_PROVIDER = 'chutes' if (getenv('INFERENCE_PROVIDER') or '').strip().lower() == 'chutes' else 'openrouter'
S__ACTIVE_MODELS: dict[str, Any] = S__MODEL_TABLES[S__INFERENCE_PROVIDER]
S_PARSE_STOPWORDS = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}
S__CFG = S__WorkbenchConfig()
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
S_INFERENCE_RETRY_WAIT_SECS = S__CFG.inference_retry_wait_secs
S_INFERENCE_ROUND_ROBIN_CYCLES = S__CFG.inference_round_robin_cycles
S_RESULT_TRIM_MAX = S__CFG.result_trim_max
S_FAST_ACCEPT_SCORE = S__CFG.fast_accept_score
S_LOW_JUDGE_SCORE = S__CFG.low_judge_score
S_PRODUCT_PROBE_ELAPSED_MAX = S__CFG.product_probe_elapsed_max
S_PRODUCT_FINALISE_ELAPSED_MAX = S__CFG.product_finalise_elapsed_max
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
S_VOUCHER_SCORE_FLOOR = S__CFG.voucher_score_floor
S_MIN_SWAP_DELTA = S__CFG.min_swap_delta
S_BUDGET_SWAP_LIMIT = S__CFG.budget_swap_limit
S_PRODUCT_TASK_SHORTLIST = S__CFG.product_task_shortlist
S_PRODUCT_BATCH_SCORE_CAP = S__CFG.product_batch_score_cap
S_PRODUCT_ENABLE_SELF_CONSISTENCY = S__CFG.product_enable_self_consistency
S_PRODUCT_SELF_CONSISTENCY_GAP = S__CFG.product_self_consistency_gap
S_PROMPT_PARSE_PRODUCT = S_AgentConfigRegistry._PROMPT_PREAMBLE + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * Exclude any service/shipping wording.\n  * Fuse "<number> <unit>" pairs into one token using the standard short form (e.g. "10 ml" -> "10ml").\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n\nRules for price_range:\n  * "500-1200" -> bounded, "500-" -> min only, "-1200" -> max only, null if not stated.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\nRules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
S_PROMPT_PARSE_SHOP = S_AgentConfigRegistry._PROMPT_PREAMBLE + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
S_PROMPT_PARSE_VOUCHER = S_AgentConfigRegistry._PROMPT_PREAMBLE + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
S_PRODUCT_PARSE_ = S__lookup_model('PRODUCT_PARSE_')
S_VOUCHER_PARSE_ = S__lookup_model('VOUCHER_PARSE_')
S_PRODUCT_RANK_ = S__lookup_model('PRODUCT_RANK_')
S_FINAL_FALLBAC_ = S__lookup_model('FINAL_FALLBAC_')
S_BACKUP_LLM_ = S__lookup_model('BACKUP_LLM_')
S_SHOP_PARSE_ = S__lookup_model('SHOP_PARSE_')
S__PROXY_TRACE = S_ProxyTraceBuffer()
S__rpm_acquire = S__RateLimiter(S_MAX_RPM, S_RATE_WINDOW_SECS, S_MIN_CALL_INTERVAL_SECS).acquire
S__llm_transport = S__TracedProxy(ProxyClient(timeout=120, max_retries=1), 'inference')
S__search_transport = S__TracedProxy(ProxyClient(timeout=30, max_retries=3), 'search')
S__detail_cache: dict[str, dict] = {}

def S__score_listings(query_text: str, candidates: list[S_AgentConfigRegistry.ListingRow], details: dict[str, dict], only_product_type: bool=False, model: str=S_BACKUP_LLM_) -> list[tuple[S_AgentConfigRegistry.ListingRow, float]]:
    if not candidates:
        return []
    if S_SharedSupportRoutines._budget_sec_left() < 35.0:
        return S__budget_short_circuit_batch_scores(query_text, candidates)
    user_content = S__batch_score_user_json(query_text, candidates, details, only_product_type)
    schedule = S_SharedSupportRoutines._round_robin_schedule(S_SharedSupportRoutines._score_model_seq(), repeat=2)
    for idx, m in enumerate(schedule):
        S_SharedSupportRoutines._inference_retry_sleep(idx)
        llm_resp = S__llm_transport.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': S_AgentConfigRegistry.PROMPT_BATCH_SCORER}, {'role': 'user', 'content': user_content}]})
        if not (llm_resp and llm_resp.get('choices')):
            continue
        raw_content = llm_resp['choices'][0].get('message', {}).get('content', '')
        score_list = S_SharedSupportRoutines._decode_candidate_score_array(raw_content)
        if not isinstance(score_list, list):
            continue
        pid_to_score = S_SharedSupportRoutines._map_product_ids_from_batch_scores(score_list)
        scored = S__order_candidates_with_batch_scores(candidates, pid_to_score)
        return scored
    return S__heuristic_fallback_batch_scores(query_text, candidates)

def S__elect_best(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=S_FINAL_FALLBAC_, *, max_candidates: int=20) -> dict | None:
    if S_SharedSupportRoutines._budget_sec_left() < 35.0:
        return None
    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    user_content = S_SharedSupportRoutines._item_judge_user_json(query_text, slice_c, details, only_product_type)
    schedule = S_SharedSupportRoutines._round_robin_schedule(S_SharedSupportRoutines._elect_model_seq(), repeat=2)
    for idx, m in enumerate(schedule):
        S_SharedSupportRoutines._inference_retry_sleep(idx)
        result = S__llm_transport.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': S_AgentConfigRegistry.PROMPT_ITEM_JUDGE}, {'role': 'user', 'content': user_content}]})
        if not (result and result.get('choices')):
            continue
        content = result['choices'][0].get('message', {}).get('content', '')
        parsed = S_ParseOperations._parse_json_str(content)
        if not isinstance(parsed, dict):
            continue
        best_pid, reason, rel_score = S_SharedSupportRoutines._read_item_judge_response(parsed)
        if best_pid.lower() in S_AgentConfigRegistry.ELECTOR_NULL_PIDS:
            continue
        aligned = S_ProductOperations._product_row_matching_elector(best_pid, slice_c, details, query_text, reason, rel_score)
        if aligned is not None:
            return aligned
    if slice_c:
        fallback = max(slice_c, key=lambda p: S__heuristic_score(p, query_text))
        fallback = dict(fallback)
        fallback.setdefault('_llm_relevance_score', 0.0)
        fallback.setdefault('_llm_reason', 'heuristic fallback — LLM did not return a valid product_id')
        return fallback
    return None
S__PARSE_PROMPT_MAP: dict[str, str] = {'product': S_PROMPT_PARSE_PRODUCT, 'shop': S_PROMPT_PARSE_SHOP, 'voucher': S_PROMPT_PARSE_VOUCHER}
S__PARSE_MODEL_MAP: dict[str, str] = {'product': S_PRODUCT_PARSE_, 'shop': S_SHOP_PARSE_, 'voucher': S_VOUCHER_PARSE_}

class S__PipeCtx:

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query: str = ''

@dataclass
class S_ParsedRunEnvelope:
    task_type: str
    params: dict
    keyword_list: list
    price_list: list
    service_list: list

class S_PipelineRouteRegistry:
    __slots__ = ()

    @staticmethod
    def resolve(task_type: str, ctx: '_PipeCtx', params: dict) -> Callable[[], None]:
        return lambda: S_PipeOperations._pipe_run_shop(ctx, params)

class S_TrajectorySessionDirector:
    __slots__ = ('_ctx',)

    def __init__(self, ctx: '_PipeCtx') -> None:
        self._ctx = ctx

    def bootstrap(self) -> None:
        envelope = self._build_envelope()
        self._emit_opening_step(envelope)
        handler = S_PipelineRouteRegistry.resolve(envelope.task_type, self._ctx, envelope.params)
        handler()

    def _build_envelope(self) -> S_ParsedRunEnvelope:
        task_type = S_SharedSupportRoutines._route_task_kind(self._ctx.query)
        params = S_SharedSupportRoutines._llm_param_snapshot(self._ctx.query, task_type)
        products_info = params.get('products', [])
        return S_ParsedRunEnvelope(task_type=task_type, params=params, keyword_list=[e.get('keywords') or e.get('q', '') for e in products_info], price_list=[e.get('price_range') for e in products_info], service_list=[e.get('service') for e in products_info])

    def _emit_opening_step(self, envelope: S_ParsedRunEnvelope) -> None:
        init_fallback = S_BuildOperations._build_init_fallback(envelope.task_type, self._ctx, envelope.keyword_list, envelope.price_list, envelope.service_list)
        init_ctx: dict = {'keywords': envelope.keyword_list, 'price_constraints': envelope.price_list, 'service_filters': envelope.service_list}
        products_info = envelope.params.get('products', [])
        if products_info and bool(products_info[0].get('only_product_type')):
            init_ctx['only_product_type'] = True
            init_ctx['only_product_type_reason'] = S_AgentConfigRegistry.ONLY_TYPE_NOTE
        if envelope.params.get('voucher'):
            voucher_info = envelope.params['voucher']
            init_ctx['budget_constraint'] = {'discount_type': voucher_info.get('discount_type'), 'discount_value': voucher_info.get('discount_value'), 'threshold': voucher_info.get('threshold'), 'cap': voucher_info.get('cap'), 'budget': voucher_info.get('budget')}
        S_PipeOperations._pipe_append_step(self._ctx, S_SharedSupportRoutines._narrate_step(self._ctx.query, init_ctx, fallback=init_fallback), [])

class S_FinalizationRelay:
    __slots__ = ()

    @staticmethod
    def emit_recommendation(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
        fmt_ids = S_SharedSupportRoutines._join_ids(product_ids)
        qprev = str(getattr(ctx, 'query', '') or '')[:240]
        rec = S_SharedSupportRoutines._call_api('recommend_product', {'product_ids': fmt_ids})
        term = S_SharedSupportRoutines._call_api('terminate', {'status': status})
        if not think:
            reason_part = f'{llm_reason} ' if llm_reason else ''
            fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
            narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
            if llm_reason:
                narrate_ctx['llm_reason'] = llm_reason
            think = S_SharedSupportRoutines._narrate_step(ctx.query, narrate_ctx, fallback=fb, force=True)
        S_PipeOperations._pipe_append_step(ctx, think, [rec, term], 'Done.')

def S__pipe_two_spec_resolve(ctx, specs: list[S_AgentConfigRegistry.SpecEntry], spec_scored: list[list[tuple[S_AgentConfigRegistry.ListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> S__ShopResult | None:
    return S__pipe_bidir_two_spec_resolve(ctx, specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)

def S__pipe_bidir_two_spec_resolve(ctx, specs: list[S_AgentConfigRegistry.SpecEntry], spec_scored: list[list[tuple[S_AgentConfigRegistry.ListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> S__ShopResult | None:
    if len(specs) != 2:
        return None
    if len(spec_scored) < 2:
        spec_scored = list(spec_scored) + [[] for _ in range(2 - len(spec_scored))]
    elif len(spec_scored) > 2:
        spec_scored = list(spec_scored[:2])
    spec_scored = [S__dedupe_spec_pairs_by_shop(spec_scored[0]), S__dedupe_spec_pairs_by_shop(spec_scored[1])]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in spec_scored[i]} for i in range(2)]

    def _eval_direction(anchor_idx: int) -> dict[str, Any] | None:
        other_idx = 1 - anchor_idx
        anchor_spec = specs[anchor_idx]
        other_spec = specs[other_idx]
        pairs_a = spec_scored[anchor_idx]
        ranked_upto6 = S__ranked_shop_ids_from_pairs(pairs_a, 6)
        if voucher_budget is not None:
            shop_attempts: list[list[str]] = [ranked_upto6[:S_TWO_SPEC_TOP_SHOPS]]
            if len(ranked_upto6) >= 6:
                shop_attempts.append(ranked_upto6[:6])
        else:
            sid_list = S__two_spec_top_shop_ids(pairs_a, S_TWO_SPEC_TOP_SHOPS)
            if not sid_list:
                return None
            shop_attempts = [sid_list]
        for shop_ids in shop_attempts:
            if not shop_ids:
                continue
            pool_other = S__gather_cross_spec_pool_in_shops(other_spec, shop_ids, S_TWO_SPEC_BIDIR_POOL_CAP)
            if not pool_other:
                continue
            oq = other_spec.get('query') or other_spec.get('keywords') or ctx.query
            opids = [str(p.get('product_id', '')) for p in pool_other if p.get('product_id')]
            details_o = S_SharedSupportRoutines._load_details(opids)
            mc_o = min(S_TWO_SPEC_BIDIR_POOL_CAP, len(pool_other))
            pick_other = S__elect_best(oq, pool_other, details_o, only_product_type=bool(other_spec.get('only_product_type', False)), max_candidates=mc_o)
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
                ap_first = S__numeric_product_price(pick_other)
                if ap_first is None:
                    continue
                cap_hi = v_allow - ap_first
                iw = S__intersect_spec_price_with_budget_cap(anchor_spec, cap_hi)
                if iw is None:
                    continue
                lo, hi = iw
                price_str = S_SharedSupportRoutines._price_lo_hi_to_find_str(lo, hi)
                pool_anchor = S__search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=S_TWO_SPEC_BIDIR_POOL_CAP, price_override=price_str)
                if not pool_anchor:
                    pool_anchor = S__search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=S_TWO_SPEC_BIDIR_POOL_CAP, omit_service_from_api=True, price_override=price_str)
            else:
                pool_anchor = S__search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=S_TWO_SPEC_BIDIR_POOL_CAP)
                if not pool_anchor:
                    pool_anchor = S__search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=S_TWO_SPEC_BIDIR_POOL_CAP, omit_service_from_api=True)
            if not pool_anchor:
                continue
            aq = anchor_spec.get('query') or anchor_spec.get('keywords') or ctx.query
            apids = [str(p.get('product_id', '')) for p in pool_anchor if p.get('product_id')]
            details_a = S_SharedSupportRoutines._load_details(apids)
            mc_a = min(S_TWO_SPEC_BIDIR_POOL_CAP, len(pool_anchor))
            pick_anchor = S__elect_best(aq, pool_anchor, details_a, only_product_type=bool(anchor_spec.get('only_product_type', False)), max_candidates=mc_a)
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
                pr0 = S__numeric_product_price(p0)
                pr1 = S__numeric_product_price(p1)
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
    enriched = S_SharedSupportRoutines._enrich_listings([{'product_id': pid} for pid in resolved_pids])
    leaders = [dict(info) for info in enriched]
    pools: list[list] = []
    for sidx in range(2):
        lead_pid_b = str(enriched[sidx].get('product_id', '') or '') if sidx < len(enriched) else ''
        pool_b = [leaders[sidx]] if sidx < len(leaders) else []
        seen_aug = {lead_pid_b}
        for extra, _sc in (spec_scored[sidx] if sidx < len(spec_scored) else []):
            epid = str(extra.get('product_id', '') or '')
            if epid and epid not in seen_aug:
                pool_b.append(extra)
                seen_aug.add(epid)
        pools.append(pool_b)
    S_PipeOperations._pipe_weigh_multi(ctx, leaders, pools, specs)
    cc = None
    if len(specs) == len(enriched):
        cc = [S_SharedSupportRoutines._verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
    prefer_multi = S_SharedSupportRoutines._m_clause_compare_multi(leaders, pools, list(specs), ctx.query)

    def _summ_dir(d: dict[str, Any] | None) -> dict[str, Any] | None:
        if d is None:
            return None
        p0a, p1a = (d['p0'], d['p1'])
        return {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [str(p0a.get('product_id') or '').strip(), str(p1a.get('product_id') or '').strip()], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}
    ctx_bidir: dict[str, Any] = {'shop_id': shop_pick, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {S_TWO_SPEC_TOP_SHOPS} shops, cross pool ≤{S_TWO_SPEC_BIDIR_POOL_CAP}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={total_sc:.2f}.", 'two_spec_bidir': {'direction_0': _summ_dir(dir_results[0]), 'direction_1': _summ_dir(dir_results[1]), 'selected_anchor_spec': best['anchor_idx'], 'sum_scores': round(total_sc, 2)}, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
    if cc is not None:
        ctx_bidir['constraint_checks'] = cc
    if voucher_budget is not None:
        ctx_bidir['voucher_budget'] = list(voucher_budget)
    think_bidir = S_SharedSupportRoutines._narrate_step(ctx.query, ctx_bidir, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline — for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at {S_TWO_SPEC_BIDIR_POOL_CAP}), then `_elect_best` scores both legs. Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). Resolved shop_id={shop_pick}, product_ids={resolved_pids}.{prefer_multi}")
    S_PipeOperations._pipe_append_step(ctx, think_bidir, [])
    return S__ShopResult(shop_id=str(shop_pick), product_ids=list(resolved_pids), think=think_bidir, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)

def S__pipe_three_spec_resolve(ctx, specs: list[S_AgentConfigRegistry.SpecEntry], spec_scored: list[list[tuple[S_AgentConfigRegistry.ListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> S__ShopResult | None:
    if len(specs) != 3:
        return None
    if len(spec_scored) < 3:
        spec_scored = list(spec_scored) + [[] for _ in range(3 - len(spec_scored))]
    elif len(spec_scored) > 3:
        spec_scored = list(spec_scored[:3])
    deduped = [S__dedupe_spec_pairs_by_shop(spec_scored[i]) for i in range(3)]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in deduped[i]} for i in range(3)]
    ranked = [S__ranked_shop_ids_from_pairs(deduped[i], 12) for i in range(3)]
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
        return [sid for sid in raw if S__spec_has_shop_hit(specs[o1], sid) and S__spec_has_shop_hit(specs[o2], sid)]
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
                if S__spec_has_shop_hit(specs[sidx], sid):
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
                if S__spec_has_shop_hit(specs[ox], sid):
                    active[ox].append(sid)
                    grew = True
                    break
            if grew:
                break
        if not grew:
            return None
    picks: list[S_AgentConfigRegistry.ListingRow | None] = [None, None, None]
    rels = [0.0, 0.0, 0.0]
    spec_pools_3: list[list] = [[], [], []]
    for t in range(3):
        shops_t = _filtered_union(active, t)
        if not shops_t:
            return None
        pool = S__gather_cross_pool_per_shop_cap(specs[t], shops_t, total_cap=S_THREE_SPEC_POOL_CAP, per_shop=S_THREE_SPEC_PER_SHOP_LIMIT)
        if not pool:
            return None
        spec_pools_3[t] = list(pool)
        sq = specs[t].get('query') or specs[t].get('keywords') or ctx.query
        pids = [str(p.get('product_id', '')) for p in pool if p.get('product_id')]
        details = S_SharedSupportRoutines._load_details(pids)
        mc = min(S_THREE_SPEC_POOL_CAP, len(pool))
        pick = S__elect_best(sq, pool, details, only_product_type=bool(specs[t].get('only_product_type', False)), max_candidates=mc)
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

    def _finalize(p_out: list[S_AgentConfigRegistry.ListingRow], shop_id: str, note: str, fb: str) -> S__ShopResult | None:
        rp = [str(p_out[i].get('product_id') or '').strip() for i in range(3)]
        if not all(rp):
            return None
        enriched = S_SharedSupportRoutines._enrich_listings([{'product_id': pid} for pid in rp])
        leaders = [dict(info) for info in enriched]
        pools: list[list] = []
        for sidx in range(3):
            pool_b = [leaders[sidx]] if sidx < len(leaders) else []
            seen_aug = {rp[sidx]}
            for extra in (spec_pools_3[sidx] if sidx < len(spec_pools_3) else []):
                epid = str(extra.get('product_id', '') or '')
                if epid and epid not in seen_aug:
                    pool_b.append(extra)
                    seen_aug.add(epid)
            pools.append(pool_b)
        S_PipeOperations._pipe_weigh_multi(ctx, leaders, pools, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [S_SharedSupportRoutines._verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
        prefer_multi = S_SharedSupportRoutines._m_clause_compare_multi(leaders, pools, list(specs), ctx.query)
        step_data: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if voucher_budget is not None:
            step_data['voucher_budget'] = list(voucher_budget)
        if cc is not None:
            step_data['constraint_checks'] = cc
        think = S_SharedSupportRoutines._narrate_step(ctx.query, step_data, fallback=fb + prefer_multi)
        S_PipeOperations._pipe_append_step(ctx, think, [])
        return S__ShopResult(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
    if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
        note = f'Three-spec: top {S_THREE_SPEC_TOP_SHOPS} shops/spec, pools≤{S_THREE_SPEC_POOL_CAP}, item judge agrees on shop_id={shops_pick[0]}.'
        if voucher_budget is not None:
            note += ' Same-shop triple; voucher total/threshold not enforced.'
        fb = f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `_elect_best` choices landed in the same shop_id={shops_pick[0]}. Product_ids={[str(picks[i].get('product_id')) for i in range(3)]}."
        return _finalize([picks[0], picks[1], picks[2]], shops_pick[0], note, fb)
    pair_candidates: list[tuple[int, int, float, float, int]] = []
    for i in range(3):
        for j in range(i + 1, 3):
            si, sj = (shops_pick[i], shops_pick[j])
            if si and si == sj:
                pair_candidates.append((i, j, rels[i] + rels[j], max(rels[i], rels[j]), S__order_rank_sum_two(specs, i, j)))

    def _pick_fill_third(pair_a: int, pair_b: int, pa: S_AgentConfigRegistry.ListingRow, pb: S_AgentConfigRegistry.ListingRow) -> S__ShopResult | None:
        k = 3 - pair_a - pair_b
        sid_win = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
        if not sid_win:
            return None
        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = S__numeric_product_price(pa)
            pr_b = S__numeric_product_price(pb)
            if pr_a is None or pr_b is None:
                return None
            remaining = v_allow - (pr_a + pr_b)
            if remaining < 0:
                return None
            iw = S__intersect_spec_price_with_budget_cap(specs[k], remaining)
            if iw is None:
                return None
            lo, hi = iw
            price_str = S_SharedSupportRoutines._price_lo_hi_to_find_str(lo, hi)
            pool_k = S__search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=S_THREE_SPEC_PER_SHOP_LIMIT, price_override=price_str)
            if not pool_k:
                pool_k = S__search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=S_THREE_SPEC_PER_SHOP_LIMIT, omit_service_from_api=True, price_override=price_str)
            if not pool_k:
                return None
        else:
            pool_k = S__gather_cross_pool_per_shop_cap(specs[k], [sid_win], total_cap=S_THREE_SPEC_PER_SHOP_LIMIT, per_shop=S_THREE_SPEC_PER_SHOP_LIMIT)
            if not pool_k:
                raw_o = S__search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=S_THREE_SPEC_PER_SHOP_LIMIT, omit_service_from_api=True)
                pool_k = list(raw_o or [])
            if not pool_k:
                return None
        sqk = specs[k].get('query') or specs[k].get('keywords') or ctx.query
        pk_ids = [str(p.get('product_id', '')) for p in pool_k if p.get('product_id')]
        detk = S_SharedSupportRoutines._load_details(pk_ids)
        pk = S__elect_best(sqk, pool_k, detk, only_product_type=bool(specs[k].get('only_product_type', False)), max_candidates=min(S_THREE_SPEC_PER_SHOP_LIMIT, len(pool_k)))
        smk = score_maps[k]
        if pk is None:
            pk = dict(max(pool_k, key=lambda pr: smk.get(str(pr.get('product_id') or '').strip(), 0.0)))
            pk['_llm_relevance_score'] = float(smk.get(str(pk.get('product_id') or '').strip(), 0.0))
        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = S__numeric_product_price(pa)
            pr_b = S__numeric_product_price(pb)
            pr_k = S__numeric_product_price(pk)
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
    sorted_ij = sorted(cand_pairs, key=lambda ij: (rels[ij[0]] + rels[ij[1]], max(rels[ij[0]], rels[ij[1]]), S__order_rank_sum_two(specs, ij[0], ij[1])), reverse=True)
    for bi, bj in sorted_ij:
        res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
        if res is not None:
            return res
    return None

@dataclass
class S_ProductStageLedger:
    phase: str = ''
    pool_size: int = 0

    def record(self, phase: str, pool_size: int) -> None:
        self.phase = phase
        self.pool_size = pool_size
        S_SessionTelemetryLattice.relay_stage(f'product.{phase}', f'pool={pool_size}')

class S__SingleProductOrchestrator:

    class _AbortPipeline(Exception):
        pass
    __slots__ = ('ctx', 'params', 'spec', 'api_p', 'constraints', 'unique', 'seen', 'scored_candidates', 'best', 'jscore', 'fast_accept', '_ledger')

    def __init__(self, ctx: '_PipeCtx', params: dict) -> None:
        self.ctx = ctx
        self.params = params
        specs = params.get('products', [{}])
        self.spec = specs[0] if specs else {}
        self.api_p = S_SharedSupportRoutines._spec_to_query(self.spec)
        self.constraints = self.spec.get('constraints') or {}
        self.unique: list[dict] = []
        self.seen: set[str] = set()
        self.scored_candidates: list[tuple[dict, float]] | None = None
        self.best: dict | None = None
        self.jscore = 0.0
        self.fast_accept = False
        self._ledger = S_ProductStageLedger()

    def _log_start(self) -> None:
        pass

    @S__instrument_stage('product.catalog_phase_one')
    def _stage_catalog_phase_one(self) -> None:
        phase1_calls: list = []
        r1 = S_SharedSupportRoutines._call_api('find_product', {**self.api_p, 'page': 1})
        phase1_calls.append(r1)
        S_SharedSupportRoutines._absorb_hit(r1, self.unique, self.seen)
        top_preview = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in self.unique[:5]]
        think_search = S_SharedSupportRoutines._narrate_step(self.ctx.query, {'search_query': self.api_p.get('q', ''), 'price_filter': self.api_p.get('price'), 'service_filter': self.api_p.get('service'), 'total_results': len(self.unique), 'top_candidates': top_preview, 'hypothetical_title': self.spec.get('hypothetical_title'), 'constraints': self.constraints}, fallback=f"Phase 1 ? initial catalog search. I issued `find_product` for '{self.api_p.get('q', '')}' (price={self.api_p.get('price', 'any')}, service={self.api_p.get('service', 'any')}) with page=1 only. Starting with a single page is intentional: if the LLM judge scores the top result at ?{S_FAST_ACCEPT_SCORE}/10 we fast-accept and skip the more expensive broadening calls, saving latency and budget. Page 1 returned {len(self.unique)} unique candidates. Top candidates by position: {top_preview}. " + (f"The parser's hypothetical seller title ('{self.spec.get('hypothetical_title', '')}') is available as a secondary probe query if the pool stays small. " if self.spec.get('hypothetical_title') else '') + (f'Structured constraints to satisfy: {self.constraints}. ' if self.constraints else ''))
        S_PipeOperations._pipe_append_step(self.ctx, think_search, phase1_calls)
        self._ledger.record('catalog_phase_one', len(self.unique))

    @S__instrument_stage('product.initial_judge')
    def _stage_initial_judge(self) -> None:
        self.best = S_ProductOperations._product_judge_pool(self.ctx.query, self.unique, self.spec)
        self.jscore = float(self.best.get('_llm_relevance_score', 0.0)) if self.best else 0.0
        self.fast_accept = bool(self.best) and self.jscore >= S_FAST_ACCEPT_SCORE
        self._ledger.record('initial_judge', len(self.unique))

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
        think_judge_decision = S_SharedSupportRoutines._narrate_step(self.ctx.query, {'judge_decision': {'product_id': _judge_pid, 'title': _judge_title, 'price': _judge_price, 'score': round(self.jscore, 1)}, 'branch': _decision_branch, 'fast_accept_threshold': S_FAST_ACCEPT_SCORE, 'low_score_threshold': S_LOW_JUDGE_SCORE, 'reasoning': _decision_reason}, fallback=_decision_reason)
        S_PipeOperations._pipe_append_step(self.ctx, think_judge_decision, [])

    def _stage_optional_verification_probe(self) -> None:
        if self.fast_accept and S_ProductOperations._product_probe_time_ok():
            S_ProductOperations._product_verification_probe(self.ctx, self.spec, self.api_p, self.best, self.jscore, self.unique, self.seen)

    def _stage_optional_broaden_and_rejudge(self) -> None:
        if not (not self.fast_accept and (not self.best or self.jscore <= S_LOW_JUDGE_SCORE)):
            return
        phase2_calls: list = []
        probes_allowed = S_ProductOperations._product_probe_time_ok()
        if probes_allowed:
            r2 = S_SharedSupportRoutines._call_api('find_product', {**self.api_p, 'page': 2})
            phase2_calls.append(r2)
            S_SharedSupportRoutines._absorb_hit(r2, self.unique, self.seen)
            if self.api_p.get('service'):
                relaxed = {k: v for k, v in self.api_p.items() if k != 'service'}
                rr = S_SharedSupportRoutines._call_api('find_product', {**relaxed, 'page': 1})
                phase2_calls.append(rr)
                S_SharedSupportRoutines._absorb_hit(rr, self.unique, self.seen)
            q_raw = (self.api_p.get('q') or '').replace(' only', '').strip()
            words = q_raw.split()
            if len(words) > 2:
                rs = S_SharedSupportRoutines._call_api('find_product', {'q': ' '.join(words[:2]), 'page': 1})
                phase2_calls.append(rs)
                S_SharedSupportRoutines._absorb_hit(rs, self.unique, self.seen)
            if len(self.unique) < 10:
                hyde_q = S_SharedSupportRoutines._seller_hyde_query(self.spec)
                api_q_norm = (self.api_p.get('q') or '').lower()
                if hyde_q and hyde_q != api_q_norm:
                    hyde_params: dict = {'q': hyde_q, 'page': 1}
                    if self.api_p.get('price'):
                        hyde_params['price'] = self.api_p['price']
                    rh = S_SharedSupportRoutines._call_api('find_product', hyde_params)
                    phase2_calls.append(rh)
                    S_SharedSupportRoutines._absorb_hit(rh, self.unique, self.seen)
        _probes_run: list[str] = []
        if probes_allowed:
            _probes_run.append('page 2 of the same query (catches new listings or pagination gaps)')
            if self.api_p.get('service'):
                _probes_run.append(f"service-filter dropped (original filter '{self.api_p.get('service')}' may be too narrow; testing broader inventory)")
            if len((self.api_p.get('q') or '').replace(' only', '').split()) > 2:
                _probes_run.append("short 2-word keyword query (sellers often use abbreviated titles that don't match the full keyword string)")
            if len(self.unique) < 10:
                _probes_run.append(f"HyDE seller-vocabulary probe ('{self.spec.get('hypothetical_title', 'n/a')}' ? extracted tokens): uses the parser-generated seller-style title to surface listings written in trade vocabulary the user didn't use")
        _broaden_intro = f'Low-confidence judge score ({self.jscore:.1f} ? {S_LOW_JUDGE_SCORE}) on page 1. ' if self.best else 'No usable candidates on page 1. '
        if not probes_allowed:
            _broaden_body = f'Broadening was skipped because elapsed time passed {S_PRODUCT_PROBE_ELAPSED_MAX:.0f}s ? running under the session deadline. Using whatever was found so far ({len(self.unique)} candidates).'
        else:
            _broaden_body = f'Running {len(_probes_run)} broadening probe(s) in sequence: ' + '; '.join((f'({i + 1}) {p}' for i, p in enumerate(_probes_run))) + f". Each probe's hits are deduplicated by product_id and merged into the pool. After broadening the pool contains {len(self.unique)} distinct products. The LLM judge will re-rank the entire merged pool to select the final winner."
        fallback_broaden = _broaden_intro + _broaden_body
        think_broaden = S_SharedSupportRoutines._narrate_step(self.ctx.query, {'search_query': self.api_p.get('q', ''), 'broaden_reason': _broaden_intro.strip(), 'probes_run': _probes_run, 'total_results_after_broadening': len(self.unique), 'constraints': self.constraints, 'probes_skipped_deadline': not probes_allowed}, fallback=fallback_broaden)
        S_PipeOperations._pipe_append_step(self.ctx, think_broaden, phase2_calls)
        constraints_meaningful = isinstance(self.constraints, dict) and len(self.constraints) >= 2
        cap_slice = self.unique[:S_PRODUCT_BATCH_SCORE_CAP]
        if self.unique and constraints_meaningful and S_ProductOperations._product_finalise_time_ok():
            cand_pids = [str(p.get('product_id', '') or '') for p in cap_slice if p.get('product_id')]
            S_SharedSupportRoutines._load_details(cand_pids)
            self.scored_candidates = S__score_listings(str(self.spec.get('query') or self.spec.get('keywords') or self.ctx.query), cap_slice, S__detail_cache, only_product_type=bool(self.spec.get('only_product_type', False)))
        self.best = S_ProductOperations._product_judge_pool(self.ctx.query, self.unique, self.spec)

    def _stage_coverage_gate_narration(self) -> None:
        _pre_gate_pid = str(self.best.get('product_id', '') or '') if self.best else None
        self.best = S_ProductOperations._product_apply_coverage_gate(self.spec, self.best, self.scored_candidates)
        _post_gate_pid = str(self.best.get('product_id', '') or '') if self.best else None
        if self.best is not None and _pre_gate_pid is not None and (_post_gate_pid != _pre_gate_pid) and self.scored_candidates:
            _gate_pre_cov = S_SharedSupportRoutines._attr_coverage(next((p for p, _ in self.scored_candidates if str(p.get('product_id', '')) == _pre_gate_pid), {}), S__detail_cache.get(_pre_gate_pid, {}), self.spec.get('constraints') or {})
            _gate_post_cov = S_SharedSupportRoutines._attr_coverage(self.best, S__detail_cache.get(_post_gate_pid, {}), self.spec.get('constraints') or {})
            think_gate = S_SharedSupportRoutines._narrate_step(self.ctx.query, {'coverage_gate': {'replaced_pid': _pre_gate_pid, 'replaced_coverage': round(_gate_pre_cov, 2), 'new_pid': _post_gate_pid, 'new_coverage': round(_gate_post_cov, 2), 'constraints': self.spec.get('constraints') or {}}, 'reasoning': f"The attribute-coverage gate fired: the LLM judge's pick (pid={_pre_gate_pid}) had a relevance score below 8.0 AND satisfied only {_gate_pre_cov * 100:.0f}% of the structured constraints. A challenger (pid={_post_gate_pid}) was found in the batch-scored pool with coverage {_gate_post_cov * 100:.0f}% ? at least 30 percentage points higher and a batch score ? 6.0. The gate swaps the winner to the challenger because attribute coverage (brand, color, material, size, etc.) is a more reliable signal than title-keyword overlap alone when the judge is uncertain."}, fallback=f"Attribute-coverage gate: the initial judge pick (pid={_pre_gate_pid}, coverage={_gate_pre_cov * 100:.0f}%) was replaced by pid={_post_gate_pid} (coverage={_gate_post_cov * 100:.0f}%) because the challenger satisfies significantly more of the structured constraints {self.spec.get('constraints') or {}} while still scoring ? 6.0 on the batch scorer. Coverage is measured as the fraction of constraint values that appear in the candidate's title, attributes, or SKU options.")
            S_PipeOperations._pipe_append_step(self.ctx, think_gate, [])

    def _stage_fail_if_no_winner(self) -> None:
        if self.best:
            return
        S_PipeOperations._pipe_finalize(self.ctx, [S_SENTINEL_PID], 'failure', think='No suitable product matched the constraints.')
        raise S__SingleProductOrchestrator._AbortPipeline

    @S__instrument_stage('product.finalize_success')
    def _stage_finalize_success(self) -> None:
        pid = str(self.best.get('product_id', '') or '')
        S_PipeOperations._pipe_weigh_single(self.ctx, self.best, self.unique, self.spec)
        constraint_check = S_SharedSupportRoutines._verify_pick(title=self.best.get('title', ''), price=self.best.get('price'), parsed_spec=self.spec)
        final_alts = S_SharedSupportRoutines._m_top_alternatives_for_narration(self.best, self.unique, self.spec, self.ctx.query, n=2, with_title=True)
        compare_clause = S_SharedSupportRoutines._m_clause_compare_single(self.best, final_alts, self.ctx.query, self.spec)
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
        think_sel = S_SharedSupportRoutines._narrate_step(self.ctx.query, {'selected': {'product_id': pid, 'title': self.best.get('title', ''), 'price': self.best.get('price'), 'service': self.best.get('service'), 'attributes': detail.get('attributes', {}) if isinstance(detail, dict) else {}, 'sku_options_sample': list((detail.get('sku_options', {}) if isinstance(detail, dict) else {}).values())[:3]}, 'constraints': {'price_range': self.spec.get('price_range'), 'service': self.spec.get('service'), 'keywords': self.spec.get('keywords'), 'required_attrs': self.constraints}, 'constraint_check': constraint_check, 'alternatives': final_alts, 'llm_reason': llm_reason}, fallback=fb_text)
        S_PipeOperations._pipe_finalize(self.ctx, [pid], 'success', think=think_sel, llm_reason=llm_reason)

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
        except S__SingleProductOrchestrator._AbortPipeline:
            return

def S_agent_main(problem_data: dict) -> list[dict]:
    S_SessionTelemetryLattice.assert_payload_shape(problem_data)
    probe = S_SessionTelemetryLattice.probe_payload(problem_data)
    S_SessionTelemetryLattice.relay_stage('ingress', f'chars={probe.query_chars} tokens={probe.query_tokens}')
    ctx = S__PipeCtx()
    return S_SharedSupportRoutines.run(ctx, problem_data)
import json
import re
import time
import threading
from collections import defaultdict, deque
from collections.abc import Sequence
from itertools import product as _cartesian_product
from os import getenv
from typing import Any, NamedTuple as _NamedTuple
from urllib.parse import quote_plus
from src.agent.proxy_client import ProxyClient
from src.agent.agent_interface import Tool, create_dialogue_step, execute_tool_call
V_ListingRow = dict[str, Any]
V_SpecEntry = dict[str, Any]
V__CHUTES_MODELS: dict[str, Any] = {'PARSE_PRIMARY': 'deepseek-ai/DeepSeek-V3.2-TEE', 'PARSE_CANDIDATES': ['google/gemma-4-31B-turbo-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE'], 'JUDGE_PRIMARY': 'deepseek-ai/DeepSeek-V3.2-TEE', 'JUDGE_CANDIDATES': ['google/gemma-4-31B-turbo-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE'], 'NARRATE_PRIMARY': 'deepseek-ai/DeepSeek-V3.2-TEE', 'NARRATE_CANDIDATES': ['google/gemma-4-31B-turbo-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE']}
V__OPENROUTER_MODELS: dict[str, Any] = {'PARSE_PRIMARY': 'deepseek/deepseek-v3.2', 'PARSE_CANDIDATES': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it', 'qwen/qwen3.5-397b-a17b'], 'JUDGE_PRIMARY': 'deepseek/deepseek-chat-v3.1', 'JUDGE_CANDIDATES': ['deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it', 'qwen/qwen3.5-397b-a17b'], 'NARRATE_PRIMARY': 'deepseek/deepseek-chat-v3.1', 'NARRATE_CANDIDATES': ['deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it', 'qwen/qwen3.5-397b-a17b']}
V__MODEL_REGISTRY: dict[str, dict] = {'chutes': V__CHUTES_MODELS, 'openrouter': V__OPENROUTER_MODELS}

def V__active_provider() -> str:
    _rR1 = (getenv('INFERENCE_PROVIDER') or '').strip().lower()
    if _rR1 == 'chutes':
        return 'chutes'
    return 'openrouter'

def V__active_model_map() -> dict:
    _rR2 = V__MODEL_REGISTRY.get(V__active_provider()) or V__OPENROUTER_MODELS
    return _rR2

def V__lookup_model(key: str) -> Any:
    _rR3 = V__active_model_map()[key]
    return _rR3
V_LLM_RR_WAIT_SECS: float = 3.0
V_LLM_RR_CYCLES: int = 12

def V__rr_chain(role: str) -> list[str]:
    sandbox = getenv('SANDBOX_MODEL')
    if sandbox:
        return [sandbox]
    mp = V__active_model_map()
    primary = mp[role + '_PRIMARY']
    cands = list(mp.get(role + '_CANDIDATES') or [])
    chain: list[str] = [primary]
    for m in cands:
        if m not in chain:
            chain.append(m)
    return chain

def V__rr_pass_models(role: str) -> list[str]:
    chain = V__rr_chain(role)
    if role == 'PARSE':
        return list(chain)
    out: list[str] = []
    for m in chain:
        out.append(m)
        out.append(m)
    return out

def V__rr_schedule(role: str) -> list[tuple[str, int]]:
    per_pass = V__rr_pass_models(role)
    sched: list[tuple[str, int]] = []
    for cycle in range(V_LLM_RR_CYCLES):
        for m in per_pass:
            sched.append((m, len(sched) + 1))
    return sched

def V__rr_post(role: str, sys_prompt: str, user_content: str, temperature: float, validate):
    schedule = V__rr_schedule(role)
    for idx, (m, attempt) in enumerate(schedule):
        if idx > 0:
            time.sleep(V_LLM_RR_WAIT_SECS)
        try:
            resp = V__llm_transport.post('/inference/chat/completions', json_data={'model': m, 'temperature': temperature, 'stream': False, 'messages': [{'role': 'system', 'content': sys_prompt}, {'role': 'user', 'content': user_content}]})
        except Exception:
            continue
        try:
            ok = validate(m, resp)
        except Exception:
            ok = None
        if ok is not None:
            return ok
    return None
V__RX_MULTI_SPLIT = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
V__RX_BUDGET_ANCHOR = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
V_RANK_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age'})
V_PARSE_STOPWORDS = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}
V_SESSION_TIMEOUT_SEC: float = 250.0
V_SENTINEL_PID: str = '0'
V_DEFAULT_QUERY: str = 'product'
V_SEARCH_API_PATH: str = '/search/find_product'
V_MAX_RPM: int = 90
V_RATE_WINDOW_SECS: float = 60.0
V_MIN_CALL_INTERVAL_SECS: float = 0.7
V_API_GAP_SECS: float = 0.5
V_API_MAX_RETRIES: int = 3
V_API_BACKOFF_SECS: float = 1.0
V_LLM_RETRY_MAX: int = 1
V_RESULT_TRIM_MAX: int = 10
V_SHOP_SCORE_MIN: float = 6.0
V_SHOP_TOP_N: int = 7
V_ANCHOR_SHOP_LIMIT: int = 12
V_ANCHOR_TIMEOUT_SEC: float = 10.0
V_TWO_SPEC_TOP_SHOPS: int = 6
V_TWO_SPEC_BIDIR_POOL_CAP: int = 60
V_TWO_SPEC_SCORE_FLOOR: float = 5.0
V_THREE_SPEC_TOP_SHOPS: int = 3
V_THREE_SPEC_POOL_CAP: int = 60
V_THREE_SPEC_PER_SHOP_LIMIT: int = 10
V_SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS: frozenset[int] = frozenset()
V_VOUCHER_SCORE_FLOOR: float = 5.0
V_MIN_SWAP_DELTA: float = 1.0
V_BUDGET_SWAP_LIMIT: int = 64
V_PRODUCT_TASK_SHORTLIST: int = 60
V_ONLY_TYPE_NOTE: str = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."

def V__float_or_none(val: str) -> float | None:
    try:
        _rR4 = float(val)
        return _rR4
    except (ValueError, TypeError):
        return None

def V__normalise_service(service: str | None) -> str | None:
    if not service:
        return service
    if service == 'default':
        return None
    parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
    _rR5 = ','.join(parts) or None
    return _rR5
V__VOUCHER_FLOAT_FIELDS = ('discount_value', 'threshold', 'cap', 'budget')

def V__norm_voucher(raw: dict | None) -> dict:
    raw_src = raw or {}
    normalized: dict[str, Any] = {'discount_type': raw_src.get('discount_type', 'percentage'), **{f: float(raw_src.get(f, 0)) for f in V__VOUCHER_FLOAT_FIELDS}}
    return normalized

def V__parse_price_str(price_range: str) -> tuple:
    if not price_range or not isinstance(price_range, str):
        _rR6 = (None, None)
        return _rR6
    left_raw, sep, right_raw = price_range.partition('-')
    if not sep:
        _rR7 = (None, None)
        return _rR7
    left, right = (left_raw.strip(), right_raw.strip())
    _rR8 = (V__float_or_none(left) if left else None, V__float_or_none(right) if right else None)
    return _rR8

def V__parse_price_opt(price_range: str | None) -> tuple[float | None, float | None]:
    if not price_range:
        _rR9 = (None, None)
        return _rR9
    s = str(price_range).strip()
    if '-' not in s:
        v = V__float_or_none(s)
        if v is not None:
            _rR10 = (None, v)
            return _rR10
        else:
            _rR11 = (None, None)
            return _rR11
    sep_idx = s.index('-')
    lo_part, hi_part = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
    _rR12 = (V__float_or_none(lo_part) if lo_part else None, V__float_or_none(hi_part) if hi_part else None)
    return _rR12

def V__clean_keywords(text: str | None) -> str:
    if not text:
        return V_DEFAULT_QUERY
    encountered: set[str] = set()
    kw_tokens: list[str] = []
    for tok in text.lower().split():
        if tok not in V_RANK_STOPWORDS and tok not in encountered:
            encountered.add(tok)
            kw_tokens.append(tok)
    if kw_tokens:
        _rR13 = ' '.join(kw_tokens)
        return _rR13
    else:
        return V_DEFAULT_QUERY

def V__clean_product_entry(prod: dict) -> dict:
    cleaned = dict(prod)
    for field in ('keywords', 'q'):
        if field in cleaned:
            cleaned[field] = V__clean_keywords(cleaned.get(field))
    return cleaned

def V__clean_search_params(params: dict) -> dict:
    out = dict(params)
    raw_products = out.get('products') or []
    cleaned_products = [V__clean_product_entry(p) for p in raw_products if isinstance(p, dict)]
    if cleaned_products:
        out['products'] = cleaned_products
    return out

def V__deduplicate(products: list) -> list:
    encountered: set[str] = set()
    accumulated: list = []
    for entry in products:
        prod_id = str(entry.get('product_id', ''))
        if prod_id and prod_id not in encountered:
            encountered.add(prod_id)
            accumulated.append(entry)
    return accumulated

def V__unique_nonempty_ids(ids: list) -> list[str]:
    visited: set[str] = set()
    collected: list[str] = []
    for raw in ids:
        val = str(raw).strip()
        if val and val not in visited:
            visited.add(val)
            collected.append(val)
    return collected

def V__join_ids(ids: list, expected_order: list=None) -> str:
    deduped = V__unique_nonempty_ids(ids)
    if expected_order:
        rank_map = {eid: i for i, eid in enumerate(expected_order)}
        sentinel_rank = len(expected_order)
        deduped.sort(key=lambda eid: rank_map.get(eid, sentinel_rank))
    if deduped:
        _rR14 = ','.join(deduped)
        return _rR14
    else:
        return V_SENTINEL_PID
V__PROMPT_PREAMBLE: str = 'Input format: a JSON object with:\n  * "query" ? the raw user request (always present).\n  * "regex_hints" (optional) ? deterministic pre-analysis of the query:\n      - quoted_literals: strings in quotes (almost always attribute values).\n      - number_unit_tokens: normalised num+unit pairs like "10pcs", "20ml", "1.5k".\n      - size_labels: detected size tokens like "l", "5xl".\n      - color_words: universal color vocabulary present in the query.\n      - service_tags: already-mapped service enum values (official/freeShipping/COD/flashsale).\n  * "catalog_attribute_keys_seen" (optional) ? catalog attribute keys observed\n      from product details this session; prefer these key names over generic ones.\n\nUse "regex_hints" as confirmed signals ? your extraction should include them\nunless the query clearly contradicts. Use "catalog_attribute_keys_seen" as a\nvocabulary pool when choosing constraint key names.\n\n'
V_PROMPT_PARSE_PRODUCT: str = V__PROMPT_PREAMBLE + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * Exclude any service/shipping wording.\n  * Fuse "<number> <unit>" pairs into one token using the standard short form (e.g. "10 ml" -> "10ml").\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n\nRules for price_range:\n  * "500-1200" -> bounded, "500-" -> min only, "-1200" -> max only, null if not stated.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\nRules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
V_PROMPT_PARSE_SHOP: str = V__PROMPT_PREAMBLE + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\nRules for keywords:\n  * Preserve left-to-right order from the raw query.\n  * Include product type, brand, material, color (with modifiers), size, quantity/units, weight/volume, dimensions, fit, style, length, selling unit, use-case.\n  * Strip opening/fastening mechanism words and any service/shipping wording.\n  * Fuse number+unit pairs to short form ("250 g" -> "250g").\n  * Keep "any <word>" pairs intact.\n\nRules for price_range, service, only_product_type: same mapping as the single-product schema.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nSplitting:\n  * The query will enumerate items using markers like First/Second/Also/Additionally/numbered lists.\n  * Produce one product entry per distinct item, in the order stated.\n  * Budget or voucher language is NOT a product.\n\nEmit JSON only.'
V_PROMPT_PARSE_VOUCHER: str = V__PROMPT_PREAMBLE + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": false\n}\n\nRules for keywords:\n  * Same formatting rules as the single-product schema.\n  * Only carry qualifiers that appear explicitly in the raw query.\n  * Never include service/shipping wording or filler.\n\nRules for order (metadata for downstream tie-breaking only ? never reorder products):\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\nRules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
V_PROMPT_BATCH_SCORER: str = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" ? any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant ? do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
V_PROMPT_ITEM_JUDGE: str = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for ? compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 ? every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 ? every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 ? most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 ? core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 ? partial product-type match with multiple misses.\n  0-1 ? wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
V_FINAL_FALLBAC_ = V__lookup_model('JUDGE_PRIMARY')
V_BACKUP_LLM_ = V__lookup_model('JUDGE_PRIMARY')

class V__TraceBuffer:
    _EVENT_FIELDS = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')

    def __init__(self) -> None:
        self._local = threading.local()

    def reset(self) -> None:
        setattr(self._local, 'events', [])

    def _events(self) -> list[dict]:
        buf = getattr(self._local, 'events', None)
        if isinstance(buf, list):
            return buf
        fresh: list[dict] = []
        setattr(self._local, 'events', fresh)
        return fresh

    @staticmethod
    def _extract_usage(response: Any) -> tuple[int | None, dict | None]:
        if not isinstance(response, dict):
            _rR15 = (None, None)
            return _rR15
        usage_block = response.get('usage')
        if not isinstance(usage_block, dict):
            _rR16 = (None, None)
            return _rR16
        _rR17 = (usage_block.get('completion_tokens'), usage_block)
        return _rR17

    @staticmethod
    def _extract_pids(path: str, response: Any) -> list[str]:
        if V_SEARCH_API_PATH not in path or not isinstance(response, list):
            _rR18 = []
            return _rR18
        _rR19 = [str(rec['product_id']) for rec in response if isinstance(rec, dict) and rec.get('product_id')]
        return _rR19

    def record(self, kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
        completion_tokens, usage_block = self._extract_usage(response)
        ts = time.time()
        event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
        if isinstance(params, dict) and params:
            event['params'] = {k: v for k, v in params.items() if v is not None}
        if isinstance(json_data, dict) and json_data.get('model'):
            event['json_data'] = {'model': json_data['model']}
        if usage_block is not None:
            event['response'] = {'usage': usage_block}
        pids = self._extract_pids(path, response)
        if pids:
            event['result_product_ids'] = pids
        self._events().append(event)

    def attach(self, steps: list[dict]) -> None:
        if not steps:
            return
        trace = [row for row in ({k: ev[k] for k in self._EVENT_FIELDS if k in ev} for ev in self._events()) if row]
        if not trace:
            return
        info = steps[0].get('extra_info')
        if not isinstance(info, dict):
            info = {}
            steps[0]['extra_info'] = info
        info['proxy_calls'] = trace
V__trace_buf = V__TraceBuffer()

def V__trace_reset() -> None:
    V__trace_buf.reset()

def V__acl_record(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
    V__trace_buf.record(kind, method, path, elapsed_ms, response, params=params, json_data=json_data)

def V__trace_attach(steps: list[dict]) -> None:
    V__trace_buf.attach(steps)

def V__make_rate_limiter(max_rpm: int, window: float, min_gap: float):
    _call_log: deque[float] = deque()
    _lock = threading.Lock()

    def _compute_wait(now: float) -> float:
        cutoff = now - window
        while _call_log and _call_log[0] <= cutoff:
            _call_log.popleft()
        wait_time = 0.0
        if _call_log:
            gap = now - _call_log[-1]
            if gap < min_gap:
                wait_time = min_gap - gap
        if len(_call_log) >= max_rpm:
            wait_time = max(wait_time, window - (now - _call_log[0]))
        return wait_time

    def acquire() -> None:
        while True:
            with _lock:
                now = time.monotonic()
                wait = _compute_wait(now)
                if wait <= 0:
                    _call_log.append(now)
                    return
            time.sleep(wait)
    return acquire
V__rpm_acquire = V__make_rate_limiter(V_MAX_RPM, V_RATE_WINDOW_SECS, V_MIN_CALL_INTERVAL_SECS)

class V__TracedProxy:

    def __init__(self, upstream: ProxyClient, label: str) -> None:
        self._upstream = upstream
        self._label = label

    def __getattr__(self, name: str):
        _rR21 = getattr(self._upstream, name)
        return _rR21

    def _timed_call(self, fn, method: str, path: str, params: Any=None, json_data: Any=None):
        t_start = time.time()
        resp = None
        try:
            resp = fn()
            return resp
        finally:
            elapsed = (time.time() - t_start) * 1000
            V__acl_record(self._label, method, path, elapsed, resp, params=params, json_data=json_data)

    def post(self, path: str, json_data=None, **kw):
        _rR22 = self._timed_call(lambda: self._upstream.post(path, json_data=json_data, **kw), 'POST', path, json_data=json_data)
        return _rR22

    def get(self, path: str, params=None, **kw):
        _rR23 = self._timed_call(lambda: self._upstream.get(path, params=params, **kw), 'GET', path, params=params)
        return _rR23
V__llm_transport = V__TracedProxy(ProxyClient(timeout=70, max_retries=1), 'inference')
V__search_transport = V__TracedProxy(ProxyClient(timeout=30, max_retries=3), 'search')

def V__rate_limited_search_get(path: str, params: dict | None=None):
    V__rpm_acquire()
    _rR24 = V__search_transport.get(path, params)
    return _rR24
V__pipeline_start: float = 0.0
V__detail_cache: dict[str, dict] = {}
V__last_tool_call_ts: float = 0.0

def V__budget_sec_left() -> float:
    _rR25 = V__budget_remaining()
    return _rR25

def V__call_api(tool_name: str, params: dict) -> dict:
    global V__last_tool_call_ts
    elapsed_since_last = time.monotonic() - V__last_tool_call_ts
    if elapsed_since_last < V_API_GAP_SECS:
        time.sleep(V_API_GAP_SECS - elapsed_since_last)
    remaining_attempts = V_API_MAX_RETRIES
    while remaining_attempts > 0:
        try:
            call_result = execute_tool_call(tool_name, params)
            V__last_tool_call_ts = time.monotonic()
            return call_result
        except Exception:
            remaining_attempts = remaining_attempts - 1
            if remaining_attempts <= 0:
                raise
            attempt_num = V_API_MAX_RETRIES - remaining_attempts
            wait_secs = V_API_BACKOFF_SECS * 2 ** (attempt_num - 1)
            time.sleep(wait_secs)

def V__build_search_params(q: str, page: int, shop_id: str | None, price: str | None, sort: str | None, service: str | None) -> dict:
    params: dict = {'q': quote_plus(q), 'page': page}
    if shop_id is not None:
        params['shop_id'] = shop_id
    if price is not None:
        params['price'] = price
    if sort and sort != 'default':
        params['sort'] = sort
    norm_svc = V__normalise_service(service)
    if norm_svc:
        params['service'] = norm_svc
    return params

@Tool
def V_find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:
    params = V__build_search_params(q, page, shop_id, price, sort, service)
    result = V__rate_limited_search_get('/search/find_product', params) or []
    if not result and params.get('service'):
        no_svc = {k: v for k, v in params.items() if k != 'service'}
        result = V__rate_limited_search_get('/search/find_product', no_svc) or []
    V__reservoir_note_rows(result)
    return result

def V__compute_discount(total: float, voucher_type: str, discount_value: float, cap: float) -> float:
    if voucher_type == 'fixed':
        return discount_value
    if voucher_type == 'percentage':
        raw = total * (discount_value / 100.0)
        if cap > 0:
            _rR26 = min(raw, cap)
            return _rR26
        else:
            return raw
    return 0.0

@Tool
def V_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:
    try:
        prices = [float(x.strip()) for x in str(product_prices).split(',')]
    except ValueError:
        _rR27 = {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
        return _rR27
    total = sum(prices)
    applied = total >= threshold
    if applied:
        discount = V__compute_discount(total, voucher_type, discount_value, cap)
    else:
        discount = 0.0
    final = total - discount
    _rR28 = {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(final, 2), 'within_budget': final <= budget, 'voucher_applied': applied, 'budget': budget}
    return _rR28

@Tool
def V_recommend_product(product_ids: str) -> str:
    _rR29 = f'Having recommended the products to the user: {product_ids}.'
    return _rR29

@Tool
def V_terminate(status: str='success') -> str:
    _rR30 = f'The interaction has been completed with status: {status}'
    return _rR30
V__DETAIL_CHUNK = 10

def V__fetch_detail_chunk(pids: list[str]) -> None:
    api_response = V__rate_limited_search_get('/search/view_product_information', {'product_ids': ','.join(pids)})
    if isinstance(api_response, list):
        for detail_item in api_response:
            V__detail_cache[str(detail_item.get('product_id', ''))] = detail_item

def V__load_details(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        _rR31 = {}
        return _rR31
    uncached = [pid for pid in product_ids if pid not in V__detail_cache]
    for start in range(0, len(uncached), V__DETAIL_CHUNK):
        V__fetch_detail_chunk(uncached[start:start + V__DETAIL_CHUNK])
    _rR32 = {pid: V__detail_cache[pid] for pid in product_ids if pid in V__detail_cache}
    return _rR32

def V__sku_entries_from_list(sku_raw: list) -> list[dict]:
    out: list[dict] = []
    for row in sku_raw:
        if not isinstance(row, dict):
            continue
        vals = row.get('values', [])
        if not isinstance(vals, list):
            vals = list(vals.values()) if isinstance(vals, dict) else []
        out.append({'name': row.get('name'), 'values': vals[:5]})
    return out

def V__sku_entries_from_dict(sku_raw: dict) -> list[dict]:
    attr_map: dict[str, list] = {}
    for variant in sku_raw.values():
        if not isinstance(variant, dict):
            continue
        for attr_name, attr_val in variant.items():
            bucket = attr_map.setdefault(attr_name, [])
            if attr_val not in bucket:
                bucket.append(attr_val)
    _rR33 = [{'name': k, 'values': v[:5]} for k, v in attr_map.items()]
    return _rR33

def V__normalise_sku_options(sku_raw: Any) -> list[dict]:
    if isinstance(sku_raw, list):
        _rR34 = V__sku_entries_from_list(sku_raw)
        return _rR34
    if isinstance(sku_raw, dict):
        _rR35 = V__sku_entries_from_dict(sku_raw)
        return _rR35
    _rR36 = []
    return _rR36

def V__build_enriched_entry(summary: dict, pid: str, detail: dict) -> dict:
    title = summary.get('title') or (detail.get('title', '') if detail else '')
    price = summary.get('price')
    if price is None and detail:
        price = detail.get('price')
    entry: dict = {'product_id': pid, 'title': title, 'price': price}
    if detail:
        norm_skus = V__normalise_sku_options(detail.get('sku_options') or [])
        if norm_skus:
            entry['sku_options'] = norm_skus[:3]
        attrs = detail.get('attributes') or {}
        if isinstance(attrs, dict) and attrs:
            entry['attributes'] = dict(list(attrs.items())[:8])
        svcs = detail.get('service_tags') or detail.get('services') or []
        if isinstance(svcs, list) and svcs:
            entry['service_tags'] = svcs[:6]
    return entry

def V__enrich_listings(product_summaries: list[dict]) -> list[dict]:
    try:
        V__load_details([str(s.get('product_id', '')) for s in product_summaries])
    except Exception:
        pass
    enriched_list: list[dict] = []
    for summary in product_summaries:
        prod_id = str(summary.get('product_id', ''))
        try:
            detail = V__detail_cache.get(prod_id) or {}
            entry = V__build_enriched_entry(summary, prod_id, detail)
        except Exception:
            entry = {'product_id': prod_id, 'title': summary.get('title', ''), 'price': summary.get('price')}
        enriched_list.append(entry)
    return enriched_list

def V__product_detail_text(product: dict, detail: dict | None) -> str:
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
    _rR43 = ' '.join(fragments)
    return _rR43

def V__check_reason_refs(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
    haystack = V__product_detail_text(product, detail)
    query_terms = {w for w in re.findall('\\b\\w{4,}\\b', (query_text or '').lower()) if w not in V_RANK_STOPWORDS}
    if not query_terms:
        _rR44 = (True, [])
        return _rR44
    reason_lower = (reason or '').lower()
    claimed = {t for t in query_terms if t in reason_lower}
    missing = [t for t in claimed if t not in haystack]
    _rR45 = (len(missing) == 0, missing)
    return _rR45

def V__sanitise_reason(original_reason: str, missing: list[str]) -> str:
    ms = ', '.join(sorted(missing))
    _rR46 = f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."
    return _rR46

def V__ground_reason(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    grounded, missing = V__check_reason_refs(reason, product, detail, query_text)
    result_product['_llm_relevance_score'] = relevance_score
    if grounded:
        result_product['_llm_reason'] = reason
        return
    result_product['_llm_reason'] = V__sanitise_reason(reason, missing)
    result_product['_llm_reason_ungrounded_terms'] = missing

def V__shrink_items(items: list) -> list:
    compact: list = []
    for item in items[:V_RESULT_TRIM_MAX]:
        if isinstance(item, dict):
            compact.append({'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))})
    return compact

def V__compact_result(tool_call: dict) -> dict:
    if not isinstance(tool_call, dict) or tool_call.get('name') != 'find_product':
        return tool_call
    inner = tool_call.get('result')
    if isinstance(inner, dict) and isinstance(inner.get('result'), list):
        _rR47 = {**tool_call, 'result': {**inner, 'result': V__shrink_items(inner['result'])}}
        return _rR47
    if isinstance(inner, list):
        _rR48 = {**tool_call, 'result': V__shrink_items(inner)}
        return _rR48
    return tool_call

def V__verify_pick(*, title: str, price: Any, parsed_spec: dict) -> dict:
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
            lo, hi = V__parse_price_str(str(price_range))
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
    _rR49 = {'query_keywords': kw, 'keywords_matched': matched, 'keywords_missing': missing, 'title_contains_all_keywords': not has_missing, 'price_ok': price_ok, 'price_note': price_note, 'overall_note': note}
    return _rR49

def V__tokenize_query(query_text: str) -> list[str]:
    visited: set[str] = set()
    token_list: list[str] = []
    for tok in re.findall('\\b\\w+\\b', query_text.lower()):
        if len(tok) > 1 and tok not in V_RANK_STOPWORDS and (tok not in visited):
            visited.add(tok)
            token_list.append(tok)
    return token_list

def V__is_title_direct_match(word: str, title_words: set[str]) -> bool:
    if word in title_words:
        return True
    stem = word[:-1] if word.endswith('s') else f'{word}s'
    if stem in title_words:
        return True
    if len(word) < 3:
        return False
    _rR50 = any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))
    return _rR50

def V__is_title_partial_match(word: str, title_words: set[str]) -> bool:
    _rR51 = any((word.startswith(tw) or tw.startswith(word) for tw in title_words if len(tw) > 2))
    return _rR51

def V__word_title_score(w: str, title_words: set[str], title: str) -> float:
    _tC2 = V__is_title_direct_match(w, title_words)
    if _tC2:
        base = 2.0
    else:
        _tC1 = V__is_title_partial_match(w, title_words)
        if _tC1:
            base = 1.0
        else:
            base = 0.0
    numeric_bonus = 2.0 if any((ch.isdigit() for ch in w)) and w in title else 0.0
    _rR52 = base + numeric_bonus
    return _rR52

def V__title_hit_score(query_words: list[str], title_words: set[str], title: str) -> float:
    running = 0.0
    for w in query_words:
        running = running + V__word_title_score(w, title_words, title)
    return running

def V__iter_sku_key_values(sku_options: Any):
    if not isinstance(sku_options, dict):
        return
    for opts in sku_options.values():
        if isinstance(opts, dict):
            yield from opts.items()

def V__flatten_detail(detail: V_ListingRow) -> tuple[str, set[str]]:
    token_parts: list[str] = []
    exact_vals: set[str] = set()
    for key, values in (detail.get('attributes') or {}).items():
        token_parts.append(key.replace('_', ' '))
        for value in values if isinstance(values, list) else [values]:
            text = str(value).strip().lower()
            token_parts.append(text)
            exact_vals.add(text)
    for key, value in V__iter_sku_key_values(detail.get('sku_options')):
        text = str(value).strip().lower()
        token_parts.extend((key.replace('_', ' '), text))
        exact_vals.add(text)
    _rR53 = (' '.join(token_parts).lower(), exact_vals)
    return _rR53

def V__word_attr_bonus(w: str, exact_vals: set[str], detail_words: set[str]) -> float:
    if f'{w}#' in exact_vals:
        return 5.0
    if w in exact_vals:
        return 3.0
    if w in detail_words:
        return 2.0
    return 0.0

def V__attr_score(query_words: list[str], detail: dict) -> float:
    detail_text, exact_vals = V__flatten_detail(detail)
    detail_words = set(re.findall('\\b\\w+\\b', detail_text))
    running = 0.0
    for w in query_words:
        running = running + V__word_attr_bonus(w, exact_vals, detail_words)
    return running

def V__build_case_attr_sets(detail: dict) -> tuple[set[str], set[str]]:
    exact_vals: set[str] = set()
    attr_words: set[str] = set()
    for key, vals in (detail.get('attributes') or {}).items():
        attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
        for value in vals if isinstance(vals, list) else [vals]:
            text = str(value).strip().lower()
            exact_vals.add(text)
            attr_words.update(re.findall('\\b\\w+\\b', text))
    for key, value in V__iter_sku_key_values(detail.get('sku_options')):
        text = str(value).strip().lower()
        exact_vals.add(text)
        attr_words.update(re.findall('\\b\\w+\\b', text))
        attr_words.update(re.findall('\\b\\w+\\b', key.lower().replace('_', ' ')))
    _rR54 = (exact_vals, attr_words)
    return _rR54

def V__case_attr_score(query_words: list[str], detail: dict) -> float:
    exact_vals, attr_words = V__build_case_attr_sets(detail)
    running = 0.0
    for w in query_words:
        if w in exact_vals or f'{w}#' in exact_vals:
            running = running + 5.0
        elif w in attr_words:
            running = running + 2.0
    return running

def V__heuristic_score(product: V_ListingRow, query_text: str, detail: V_ListingRow | None=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = V__tokenize_query(query_text)
    base = V__title_hit_score(qw, title_words, title)
    if detail:
        attr_bonus = V__attr_score(qw, detail)
    else:
        attr_bonus = 0.0
    _rR55 = base + attr_bonus
    return _rR55

def V__price_score_delta(price_val: Any, price_range_str: str | None) -> float:
    if not isinstance(price_val, (int, float)) or not price_range_str:
        return 0.0
    lo, hi = V__parse_price_str(price_range_str)
    outside = lo is not None and price_val < lo or (hi is not None and price_val > hi)
    if outside:
        _rR56 = -25.0
        return _rR56
    else:
        return 5.0

def V__service_score_delta(prod_svcs: set, required_svc: str | None) -> float:
    if required_svc:
        svc_tokens = [s.strip() for s in required_svc.split(',') if s.strip()]
        _rR57 = sum((5.0 if svc in prod_svcs else -15.0 for svc in svc_tokens))
        return _rR57
    if prod_svcs:
        unrequired = sum((1 for svc in prod_svcs if svc not in {'COD', 'official'}))
        _rR58 = -4.0 * unrequired
        return _rR58
    return 0.0

def V__composite_score(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = V__tokenize_query(query_text)
    spec = parsed_spec or {}
    running = V__title_hit_score(qw, title_words, title)
    running = running + V__price_score_delta(product.get('price'), spec.get('price_range'))
    running = running + V__service_score_delta(set(product.get('service') or []), spec.get('service'))
    if detail:
        running = running + V__case_attr_score(qw, detail)
    return running

def V__extract_brace_block(text: str) -> str | None:
    start_pos = text.find('{')
    if start_pos == -1:
        return None
    nesting = 0
    inside_str = False
    skip_next = False
    for char_idx, ch in enumerate(text[start_pos:], start_pos):
        if skip_next:
            skip_next = False
            continue
        if ch == '\\' and inside_str:
            skip_next = True
            continue
        if ch == '"':
            inside_str = not inside_str
            continue
        if inside_str:
            continue
        if ch == '{':
            nesting = nesting + 1
        elif ch == '}':
            nesting = nesting - 1
            if nesting == 0:
                _rR59 = text[start_pos:char_idx + 1]
                return _rR59
    return None

def V__strip_cot(text: str) -> str:
    cleaned = re.sub('<think(?:ing)?>.*?</think(?:ing)?>', '', text, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub('<reasoning>.*?</reasoning>', '', cleaned, flags=re.DOTALL | re.IGNORECASE)
    _rR60 = re.sub('```json?\\s*|```\\s*', '', cleaned).strip()
    return _rR60

def V__parse_json_str(content: str) -> dict | None:
    cleaned = V__strip_cot(content)
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass
    brace_block = V__extract_brace_block(cleaned)
    if brace_block:
        try:
            parsed = json.loads(brace_block)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass
    brace_match = re.search('\\{.*\\}', content, re.DOTALL)
    if brace_match:
        try:
            parsed = json.loads(brace_match.group())
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass
    return None

def V__clip_strings(value: Any, max_len: int) -> Any:
    if isinstance(value, str):
        _rR61 = value[:max_len] if len(value) > max_len else value
        return _rR61
    if isinstance(value, list):
        _rR62 = [V__clip_strings(v, max_len) for v in value]
        return _rR62
    if isinstance(value, dict):
        _rR63 = {k: V__clip_strings(v, max_len) for k, v in value.items()}
        return _rR63
    return value

def V__rank_sku_options(sku_options: dict, query_words: set[str]) -> list[dict]:
    overlap_scored: list[tuple[int, dict]] = []
    for opt in sku_options.values():
        if isinstance(opt, dict):
            opt_text = ' '.join((str(v).lower() for v in opt.values()))
            overlap_count = len(query_words & {w for w in re.findall('\\b\\w+\\b', opt_text) if len(w) > 1})
            overlap_scored.append((overlap_count, opt))
    fp_set: set[str] = set()
    ranked_opts: list[dict] = []
    for _, opt in sorted(overlap_scored, key=lambda t: t[0], reverse=True):
        fingerprint = json.dumps(opt, sort_keys=True, ensure_ascii=False)
        if fingerprint not in fp_set:
            fp_set.add(fingerprint)
            ranked_opts.append(opt)
    return ranked_opts

def V__build_candidate(product: dict, detail: dict | None, query_text: str) -> dict:
    det = detail or {}
    query_words = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in V_RANK_STOPWORDS}
    sku_preview = V__rank_sku_options(det.get('sku_options') or {}, query_words)
    raw_attrs = det.get('attributes') or {}
    bounded_attrs: dict = {}
    if isinstance(raw_attrs, dict):
        for k, v in list(raw_attrs.items())[:8]:
            bounded_attrs[str(k)[:40]] = V__clip_strings(v, 80)
    raw_title = str(product.get('title', ''))
    title = raw_title[:200] if len(raw_title) > 200 else raw_title
    _rR64 = {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [V__clip_strings(o, 80) for o in sku_preview[:8]]}
    return _rR64

def V__parse_scorer_response(raw_content: str) -> list | None:
    stripped = re.sub('```json?\\s*', '', raw_content)
    stripped = re.sub('```\\s*$', '', stripped).strip()
    try:
        result = json.loads(stripped)
        if isinstance(result, list):
            return result
    except json.JSONDecodeError:
        pass
    array_match = re.search('\\[.*\\]', raw_content, re.DOTALL)
    if array_match:
        try:
            result = json.loads(array_match.group())
            if isinstance(result, list):
                return result
        except json.JSONDecodeError:
            pass
    return None

def V__build_pid_score_map(score_list: list) -> dict[str, float]:
    score_map: dict[str, float] = {}
    for entry in score_list:
        if not isinstance(entry, dict):
            continue
        prod_id = str(entry.get('product_id', '')).strip()
        if not prod_id:
            continue
        try:
            score_map[prod_id] = float(entry.get('score', 0))
        except (TypeError, ValueError):
            score_map[prod_id] = 0.0
    return score_map

def V__sort_scored(candidates: list[V_ListingRow], pid_to_score: dict[str, float]) -> list[tuple[V_ListingRow, float]]:
    paired: list[tuple[V_ListingRow, float]] = []
    for p in candidates:
        sc = pid_to_score.get(str(p.get('product_id', '')).strip(), 0.0)
        paired.append((p, sc))
    paired.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return paired

def V__score_listings_heuristic_fallback(candidates: list[V_ListingRow], query_text: str) -> list[tuple[V_ListingRow, float]]:
    pairs = [(p, 7.0 if V__heuristic_score(p, query_text) > 0 else 0.0) for p in candidates]
    pairs.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return pairs

def V__score_listings(query_text: str, candidates: list[V_ListingRow], details: dict[str, dict], only_product_type: bool=False, model: str=V_BACKUP_LLM_) -> list[tuple[V_ListingRow, float]]:
    if not candidates:
        _rR65 = []
        return _rR65
    if V__budget_sec_left() < 35.0:
        _rR66 = [(p, 7.0) for p in candidates if V__heuristic_score(p, query_text) > 0]
        return _rR66
    payload = {'request': query_text, 'candidates': [V__build_candidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)

    def _validate(m, llm_resp):
        if not (llm_resp and llm_resp.get('choices')):
            return None
        raw_content = llm_resp['choices'][0].get('message', {}).get('content', '')
        score_list = V__parse_scorer_response(raw_content)
        if score_list is None:
            return None
        pid_to_score = V__build_pid_score_map(score_list)
        scored = V__sort_scored(candidates, pid_to_score)
        return scored
    scored = V__rr_post('JUDGE', V_PROMPT_BATCH_SCORER, user_content, 0.5, _validate)
    if scored is not None:
        return scored
    _rR67 = V__score_listings_heuristic_fallback(candidates, query_text)
    return _rR67
V__ELECT_NULL_PIDS: frozenset[str] = frozenset({'', 'none', 'null', '0', 'undefined', 'n/a'})

def V__elect_build_judge_payload(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool) -> tuple[str, dict[str, dict]]:
    payload = {'request': query_text, 'candidates': [V__build_candidate(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
    pid_index: dict[str, dict] = {str(p.get('product_id', '')).strip(): p for p in candidates}
    _rR68 = (json.dumps(payload, ensure_ascii=False), pid_index)
    return _rR68

def V__elect_parse_judge_response(result: dict | None, pid_index: dict[str, dict], details: dict[str, dict], query_text: str, model: str, attempt: int) -> dict | None:
    if not (result and result.get('choices')):
        return None
    content = result['choices'][0].get('message', {}).get('content', '')
    parsed = V__parse_json_str(content)
    if not isinstance(parsed, dict):
        return None
    best_pid = str(parsed.get('best_product_id', '') or '').strip()
    reason = str(parsed.get('reason', '')).strip()
    try:
        rel_score = float(parsed.get('relevance_score', 0))
    except (TypeError, ValueError):
        rel_score = 0.0
    if best_pid.lower() in V__ELECT_NULL_PIDS:
        return None
    matched = pid_index.get(best_pid)
    if matched is not None:
        chosen = dict(matched)
        det = details.get(str(matched.get('product_id', '')))
        V__ground_reason(chosen, reason, rel_score, matched, det, query_text)
        return chosen
    return None

def V__elect_best(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=V_FINAL_FALLBAC_, *, max_candidates: int=20) -> dict | None:
    if V__budget_sec_left() < 35.0:
        return None
    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    user_content, pid_index = V__elect_build_judge_payload(query_text, slice_c, details, only_product_type)

    def _validate(m, result):
        return V__elect_parse_judge_response(result, pid_index, details, query_text, m, 1)
    chosen = V__rr_post('JUDGE', V_PROMPT_ITEM_JUDGE, user_content, 0.5, _validate)
    if chosen is not None:
        return chosen
    if slice_c:
        fallback = dict(max(slice_c, key=lambda p: V__heuristic_score(p, query_text)))
        fallback.setdefault('_llm_relevance_score', 0.0)
        fallback.setdefault('_llm_reason', 'heuristic fallback – LLM did not return a valid product_id')
        return fallback
    return None

def V__narrate_step(query: str, context: dict, fallback: str, force: bool=False) -> str:
    _ = (query, context, force)
    return fallback

def V__safe_score(prod: dict, q: str, spec: dict | None) -> float | None:
    try:
        _rR69 = round(V__composite_score(prod, q, parsed_spec=spec), 1)
        return _rR69
    except Exception:
        return None

def V__build_find_params(query: str, *, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> dict[str, Any]:
    api_params: dict[str, Any] = {'q': quote_plus(query), 'page': page}
    if shop_id:
        api_params['shop_id'] = shop_id
    if price:
        api_params['price'] = price
    if sort and sort != 'default':
        api_params['sort'] = sort
    svc = V__normalise_service(service)
    if svc:
        api_params['service'] = svc
    return api_params

V__reservoir_local = threading.local()

def V__reservoir_reset() -> None:
    V__reservoir_local.suppress = False
    V__reservoir_local.seen = set()
    V__reservoir_local.alt_cache = {}

def V__reservoir_suppressed() -> bool:
    return bool(getattr(V__reservoir_local, 'suppress', False))

def V__reservoir_seen_ids() -> set[str]:
    s = getattr(V__reservoir_local, 'seen', None)
    if not isinstance(s, set):
        s = set()
        V__reservoir_local.seen = s
    return s

def V__reservoir_note_rows(rows: list) -> None:
    if V__reservoir_suppressed():
        return
    s = V__reservoir_seen_ids()
    for prod in rows or []:
        if isinstance(prod, dict) and (pid := str(prod.get('product_id', ''))):
            s.add(pid)

def V__do_search(params: dict[str, Any]) -> list[V_ListingRow]:
    _rR75 = V__search_transport.get('/search/find_product', params) or []
    V__reservoir_note_rows(_rR75)
    return _rR75

def V__search_rows_for_outside_alt(spec: dict | None, page: int) -> list[dict]:
    if not spec:
        return []
    q = V__spec_query_term(spec)
    params = V__build_find_params(q, page=page, price=V__spec_price(spec, include_price=True), service=spec.get('service'))
    V__reservoir_local.suppress = True
    try:
        return V__do_search(params) or []
    except Exception:
        return []
    finally:
        V__reservoir_local.suppress = False

def V__outside_alt_listing(leader: dict | None, spec: dict | None, query: str, *, idx: int=0) -> dict | None:
    if not leader:
        return None
    winner_pid = str(leader.get('product_id', '') or '')
    cache = getattr(V__reservoir_local, 'alt_cache', None)
    if not isinstance(cache, dict):
        cache = {}
        V__reservoir_local.alt_cache = cache
    cache_key = (winner_pid, idx)
    if cache_key in cache:
        return cache[cache_key]
    seen = V__reservoir_seen_ids()
    rows = V__search_rows_for_outside_alt(spec, 3 + idx)
    fresh = [r for r in rows if isinstance(r, dict) and (rp := str(r.get('product_id', '') or '')) and rp != winner_pid and rp not in seen]
    if not fresh:
        cache[cache_key] = None
        return None
    pick = fresh[idx % len(fresh)]
    out = dict(pick)
    try:
        out['heuristic_score'] = round(V__composite_score(pick, query, parsed_spec=spec), 1)
    except Exception:
        pass
    cache[cache_key] = out
    return out

def V__spec_query_term(spec: V_SpecEntry) -> str:
    _rR76 = spec.get('q') or spec.get('keywords') or V_DEFAULT_QUERY
    return _rR76

def V__spec_price(spec: V_SpecEntry, *, include_price: bool, price_override: str | None=None) -> str | None:
    if price_override is not None:
        return price_override
    if include_price:
        _rR77 = spec.get('price') or spec.get('price_range')
        return _rR77
    else:
        return None

def V__search_spec(spec: V_SpecEntry, *, shop_id: str | None=None, include_price: bool=True, omit_service_from_api: bool=False) -> list[V_ListingRow]:
    price_filter = V__spec_price(spec, include_price=include_price)
    if omit_service_from_api:
        service_filter = None
    else:
        service_filter = spec.get('service')
    q = V__spec_query_term(spec)
    accumulated: list[V_ListingRow] = []
    for pg in (1, 2):
        page_params = V__build_find_params(q, page=pg, shop_id=shop_id, price=price_filter, service=service_filter)
        for row in V__do_search(page_params) or []:
            accumulated.append(row)
    return accumulated

def V__search_spec_in_shop_limited(spec: V_SpecEntry, shop_id: str, *, page: int=1, limit: int=10, omit_service_from_api: bool=False, price_override: str | None=None) -> list[V_ListingRow]:
    search_params = V__build_find_params(V__spec_query_term(spec), page=page, shop_id=str(shop_id), price=V__spec_price(spec, include_price=True, price_override=price_override), service=None if omit_service_from_api else spec.get('service'))
    chunk = V__do_search(search_params)
    deduped = V__deduplicate(chunk or [])
    _rR78 = deduped[:limit]
    return _rR78

def V__ranked_shop_ids_from_pairs(spec_pairs: list[tuple[V_ListingRow, float]], max_shops: int) -> list[str]:
    _rR79 = V__top_shop_ids_by_score(spec_pairs, max_shops)
    return _rR79

def V__top_shop_ids_by_score(spec_pairs: list[tuple[V_ListingRow, float]], k: int) -> list[str]:
    shop_scores: dict[str, float] = {}
    for prod, sc in spec_pairs:
        shop_key = str(prod.get('shop_id') or '').strip()
        if shop_key:
            shop_scores[shop_key] = max(shop_scores.get(shop_key, float('-inf')), float(sc))
    _rR80 = [shop_key for shop_key, _ in sorted(shop_scores.items(), key=lambda kv: (-kv[1], kv[0]))][:max(0, int(k))]
    return _rR80

def V__spec_has_shop_hit(spec: V_SpecEntry, shop_id: str) -> bool:
    _rR81 = any((V__search_spec_in_shop_limited(spec, shop_id, page=1, limit=1, omit_service_from_api=omit) for omit in (False, True)))
    return _rR81

def V__gather_cross_pool_per_shop_cap(spec: V_SpecEntry, shop_ids: list[str], *, total_cap: int, per_shop: int) -> list[V_ListingRow]:
    if not shop_ids or total_cap <= 0:
        _rR82 = []
        return _rR82
    visited_ids: set[str] = set()
    gathered: list[V_ListingRow] = []
    for shop_key in shop_ids:
        remaining = max(0, total_cap - len(gathered))
        fetch_limit = min(per_shop, remaining)
        if fetch_limit <= 0:
            break
        chunk = V__search_spec_in_shop_limited(spec, shop_key, page=1, limit=fetch_limit)
        if not chunk:
            chunk = V__search_spec_in_shop_limited(spec, shop_key, page=1, limit=fetch_limit, omit_service_from_api=True)
        for row in chunk or []:
            prod_id = str(row.get('product_id') or '').strip()
            if not prod_id or prod_id in visited_ids:
                continue
            visited_ids.add(prod_id)
            gathered.append(row)
            if len(gathered) >= total_cap:
                return gathered
    return gathered

def V__order_rank_sum_two(specs: list[V_SpecEntry], i: int, j: int) -> int:
    a = V__to_rank_int(specs[i].get('order'))
    b = V__to_rank_int(specs[j].get('order'))
    _rR83 = (a or 0) + (b or 0)
    return _rR83

def V__dedupe_spec_pairs_by_shop(pairs: list[tuple[V_ListingRow, float]]) -> list[tuple[V_ListingRow, float]]:
    per_shop_best: dict[str, tuple[V_ListingRow, float]] = {}
    for prod, sc in pairs:
        shop_key = str(prod.get('shop_id') or '').strip()
        if not shop_key:
            continue
        current = per_shop_best.get(shop_key)
        if current is None or float(sc) > current[1]:
            per_shop_best[shop_key] = (prod, float(sc))
    _rR84 = list(per_shop_best.values())
    return _rR84

def V__two_spec_top_shop_ids(spec_pairs: list[tuple[V_ListingRow, float]], k: int) -> list[str]:
    _rR85 = V__top_shop_ids_by_score(spec_pairs, k)
    return _rR85

def V__gather_cross_spec_pool_in_shops(spec: V_SpecEntry, shop_ids: list[str], cap: int) -> list[V_ListingRow]:
    if not shop_ids or cap <= 0:
        _rR86 = []
        return _rR86
    per_shop = max(1, cap // len(shop_ids))
    visited_pids: set[str] = set()
    results: list[V_ListingRow] = []
    for shop_key in shop_ids:
        chunk = V__search_spec_in_shop_limited(spec, shop_key, page=1, limit=per_shop)
        if not chunk:
            chunk = V__search_spec_in_shop_limited(spec, shop_key, page=1, limit=per_shop, omit_service_from_api=True)
        for row in chunk or []:
            prod_id = str(row.get('product_id') or '').strip()
            if not prod_id or prod_id in visited_pids:
                continue
            visited_pids.add(prod_id)
            results.append(row)
            if len(results) >= cap:
                return results
    return results

def V__spec_to_query(product: dict, *, include_price: bool=True) -> dict[str, Any]:
    kw = product.get('keywords', 'product')
    svc = product.get('service')
    q = kw + (' only' if not svc and bool(product.get('only_product_type')) else '')
    p: dict[str, Any] = {'q': q}
    if include_price and product.get('price_range'):
        p['price'] = product['price_range']
    if svc:
        p['service'] = svc
    return p

def V__voucher_ceiling(voucher: dict) -> float | None:
    dtype = voucher.get('discount_type', 'percentage')
    dval = float(voucher.get('discount_value', 0))
    min_req = float(voucher.get('threshold', 0))
    dcap = float(voucher.get('cap', 0))
    budget = float(voucher.get('budget', 0))
    if dtype == 'fixed':
        ceiling = budget + dval
        if ceiling <= min_req:
            return min_req
        else:
            return ceiling
    if dval > 1:
        rate = dval / 100.0
    else:
        rate = dval
    if rate <= 0 or rate >= 1:
        return None
    if dcap > 0 and budget / (1 - rate) > budget + dcap:
        ceiling = budget + dcap
    else:
        ceiling = budget / (1 - rate)
    if ceiling <= min_req:
        return min_req
    else:
        return ceiling

def V__numeric_product_price(product: V_ListingRow) -> float | None:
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

def V__intersect_spec_price_with_budget_cap(spec: V_SpecEntry, cap_hi: float) -> tuple[float, float] | None:
    if cap_hi < 0:
        return None
    orig_lo, orig_hi = V__parse_price_opt(spec.get('price_range'))
    if orig_lo is not None:
        lo = max(0.0, orig_lo)
    else:
        lo = 0.0
    if orig_hi is not None:
        hi = min(float(cap_hi), orig_hi)
    else:
        hi = float(cap_hi)
    if lo <= hi + 1e-09:
        _rR88 = (lo, hi)
        return _rR88
    else:
        return None

def V__price_lo_hi_to_find_str(lo: float, hi: float) -> str:
    _rR89 = f'{max(0.0, lo):.0f}-{max(lo, hi):.0f}'
    return _rR89

def V__pid_list(rows: list) -> list[str]:
    visited: set[str] = set()
    id_list: list[str] = []
    for rec in rows or []:
        if not isinstance(rec, dict):
            continue
        prod_id = str(rec.get('product_id', '')).strip()
        if prod_id and prod_id not in visited:
            visited.add(prod_id)
            id_list.append(prod_id)
    return id_list

def V__merged_pids(id_lists: list[list[str]]) -> list[str]:
    encountered: set[str] = set()
    merged: list[str] = []
    for prod_id in (str(v).strip() for grp in id_lists or [] for v in grp or []):
        if prod_id and prod_id not in encountered:
            encountered.add(prod_id)
            merged.append(prod_id)
    return merged

def V__to_rank_int(value: object) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        n = int(value)
        if n >= 1:
            return n
        else:
            return None
    text = str(value).strip().lower()
    if not text:
        return None
    m = re.match('^(\\d+)', text)
    if m:
        _rR91 = int(m.group(1))
        return _rR91
    else:
        return None
V__RICHNESS_SENTINEL = 10000

def V__richness_rank(spec: V_SpecEntry) -> int:
    rank = V__to_rank_int(spec.get('order'))
    if rank is None:
        return V__RICHNESS_SENTINEL
    else:
        return rank

def V__gather_result_ids(find_results: list[dict]) -> list[str]:
    encountered: set[str] = set()
    id_list: list[str] = []
    for resp in find_results or []:
        for prod in resp.get('result') or []:
            prod_id = str(prod.get('product_id', '')).strip()
            if prod_id and prod_id not in encountered:
                encountered.add(prod_id)
                id_list.append(prod_id)
    return id_list

def V__clip_band(floor: float, ceiling: float, price_range: str | None) -> tuple[float, float] | None:
    if ceiling < floor:
        return None
    parsed_lo, parsed_hi = V__parse_price_opt(price_range)
    if parsed_lo is None:
        lo = floor
    else:
        lo = max(floor, parsed_lo)
    if parsed_hi is None:
        hi = ceiling
    else:
        hi = min(ceiling, parsed_hi)
    if hi < lo:
        return None
    _rR92 = (lo, hi)
    return _rR92

def V__probe_edges_base(products: list, allowed_total: float, *, shop_id: str | None) -> tuple[list[float], list[float], list]:
    minima: list[float] = []
    maxima: list[float] = []
    calls: list = []
    if shop_id is not None:
        scoped_shop_id = str(shop_id)
    else:
        scoped_shop_id = None
    price_window = f'1-{allowed_total:.0f}'
    for spec in products:
        params = V__spec_to_query(spec, include_price=False)
        scoped_params = dict(params)
        if scoped_shop_id is not None:
            scoped_params['shop_id'] = scoped_shop_id
        for sort_key, output in (('priceasc', minima), ('pricedesc', maxima)):
            response = V__call_api('find_product', {**scoped_params, 'price': price_window, 'sort': sort_key, 'page': 1})
            calls.append(response)
            first_hit = (response.get('result') or [None])[0]
            output.append(float(first_hit.get('price', 0)) if first_hit else 0.0)
    _rR94 = (minima, maxima, calls)
    return _rR94

def V__probe_edges_shop(products: list, allowed_total: float, shop_id: str) -> tuple[list[float], list[float], list]:
    _rR95 = V__probe_edges_base(products, allowed_total, shop_id=shop_id)
    return _rR95

def V__fetch_band_hits(spec: dict, floor: float, ceiling: float, limit: int=20) -> tuple[list, list]:
    _rR100 = V__fetch_band_hits_base(spec, floor, ceiling, limit=limit, shop_id=None)
    return _rR100

def V__fetch_shop_band_hits(spec: dict, floor: float, ceiling: float, shop_id: str, limit: int=20) -> tuple[list, list]:
    _rR101 = V__fetch_band_hits_base(spec, floor, ceiling, limit=limit, shop_id=shop_id)
    return _rR101

def V__fetch_band_hits_base(spec: dict, floor: float, ceiling: float, *, limit: int, shop_id: str | None) -> tuple[list, list]:
    query_params = V__spec_to_query(spec, include_price=False)
    query_params['price'] = f'{floor:.0f}-{ceiling:.0f}'
    if shop_id is not None:
        query_params['shop_id'] = str(shop_id)
    band_hits: list[dict] = []
    visited: set[str] = set()
    call_log: list = []
    for pg in (1, 2):
        resp = V__call_api('find_product', {**query_params, 'page': pg})
        call_log.append(resp)
        for product in resp.get('result') or []:
            prod_id = str(product.get('product_id', ''))
            if prod_id and prod_id not in visited:
                visited.add(prod_id)
                band_hits.append(product)
                if len(band_hits) >= limit:
                    _rR102 = (band_hits, call_log)
                    return _rR102
    _rR103 = (band_hits, call_log)
    return _rR103

def V__marginal_band(sidx: int, n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], price_range: str | None) -> tuple[float, float] | None:
    other_indices = [idx for idx in range(n_specs) if idx != sidx]
    max_other_sum = sum((maxima[idx] for idx in other_indices))
    min_other_sum = sum((minima[idx] for idx in other_indices))
    floor_raw = max(0.0, threshold - max_other_sum)
    ceiling_raw = allowed_total - min_other_sum
    _rR104 = V__clip_band(floor_raw, ceiling_raw, price_range)
    return _rR104

def V__swap_pair_list(pool: dict, floor_score: float) -> list[tuple[dict, float]]:
    filtered = pool.get('filtered')
    if filtered:
        _rR105 = list(filtered)
        return _rR105
    scored = pool.get('scored')
    if scored:
        eligible = []
        for prod, score in scored:
            if score >= floor_score:
                eligible.append((prod, score))
        if eligible:
            return eligible
        else:
            _rR106 = list(scored)
            return _rR106
    raw_rows = pool.get('raw') or []
    _rR107 = [(dict(row), 0.0) for row in raw_rows]
    return _rR107

def V__init_picks(pools: list[dict | None]) -> list[dict] | None:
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

def V__swap_cheaper(products: list[dict], pools: list[dict], picks: list[dict], floor_score: float, swap_delta: float) -> tuple[int, dict, float] | None:
    swap_candidates: list[tuple[float, float, int, dict]] = []
    for sidx, pool in enumerate(pools):
        current_pick = picks[sidx]
        current_pid = str(current_pick.get('product_id', ''))
        current_price = float(current_pick.get('price', 0) or 0)
        alternatives = V__swap_pair_list(pool, floor_score)
        for alt_product, alt_score in alternatives:
            alt_pid = str(alt_product.get('product_id', ''))
            if not alt_pid or alt_pid == current_pid:
                continue
            alt_price = float(alt_product.get('price', 0) or 0)
            if alt_price > current_price - swap_delta:
                continue
            richness = V__to_rank_int(products[sidx].get('order'))
            if richness is None:
                richness_score = float(sidx + 1000)
            else:
                richness_score = float(richness)
            swap_candidates.append((float(alt_score), richness_score, sidx, dict(alt_product)))
    if not swap_candidates:
        return None
    swap_candidates.sort(key=lambda item: (item[0], -item[1], item[2]))
    best_score, _best_richness, best_idx, best_product = swap_candidates[0]
    _rR108 = (best_idx, best_product, best_score)
    return _rR108

def V__build_margin_pools(products: list[dict], n_specs: int, threshold: float, allowed_total: float, minima: list[float], maxima: list[float], query: str, floor_score: float, *, shop_id: str | None=None) -> tuple[list[dict | None], list]:
    all_calls: list = []
    pools: list[dict | None] = []
    for sidx in range(n_specs):
        spec = products[sidx]
        band = V__marginal_band(sidx, n_specs, threshold, allowed_total, minima, maxima, spec.get('price_range'))
        if band is None:
            pools.append(None)
            continue
        search_q = spec.get('query') or spec.get('keywords') or query
        if shop_id:
            hits, calls = V__fetch_shop_band_hits(spec, band[0], band[1], shop_id, limit=20)
        else:
            hits, calls = V__fetch_band_hits(spec, band[0], band[1], limit=20)
        all_calls.extend(calls)
        if not hits:
            pools.append(None)
            continue
        pids = [str(p.get('product_id', '')) for p in hits if p.get('product_id')]
        details = V__load_details(pids)
        scored_raw = V__score_listings(search_q, hits, details, only_product_type=bool(spec.get('only_product_type', False)))
        scored_pairs: list[tuple[dict, float]] = []
        for pr, sc in scored_raw:
            row = dict(pr)
            row['_llm_relevance_score'] = float(sc)
            scored_pairs.append((row, float(sc)))
        filtered_pairs = [(p, s) for p, s in scored_pairs if s >= floor_score]
        pools.append({'scored': scored_pairs, 'filtered': filtered_pairs, 'raw': [dict(x) for x in hits], 'band': {'floor': float(band[0]), 'ceiling': float(band[1])}})
    _rR109 = (pools, all_calls)
    return _rR109

def V__dedup_cross_spec_pools(all_results: list[list[V_ListingRow]]) -> list[list[V_ListingRow]]:
    claimed: set[str] = set()
    exclusive_pools: list[list[V_ListingRow]] = []
    for pool in all_results:
        spec_filtered: list[V_ListingRow] = []
        for p in pool:
            prod_id = str(p.get('product_id', '') or '').strip()
            if not prod_id:
                spec_filtered.append(p)
                continue
            if prod_id not in claimed:
                claimed.add(prod_id)
                spec_filtered.append(p)
        exclusive_pools.append(spec_filtered)
    return exclusive_pools

def V__index_by_shop(broad_results: Sequence[Sequence[V_ListingRow]]) -> dict[str, dict[int, list[V_ListingRow]]]:
    shop_index: dict[str, dict[int, list[V_ListingRow]]] = defaultdict(lambda: defaultdict(list))
    for spec_idx, products in enumerate(broad_results):
        for prod in products:
            shop_key = str(prod.get('shop_id', ''))
            if shop_key:
                shop_index[shop_key][spec_idx].append(prod)
    return shop_index

def V__filter_spec_floor(spec_scored: list[list[tuple[V_ListingRow, float]]], floor: float) -> list[list[tuple[V_ListingRow, float]]]:

    def _flt(row: list[tuple[V_ListingRow, float]]) -> list[tuple[V_ListingRow, float]]:
        thr = float(floor)
        _rR113 = [(p, float(sc)) for p, sc in row if float(sc) >= thr]
        return _rR113
    _rR114 = [_flt(row) for row in spec_scored]
    return _rR114

def V__sort_shops(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[V_ListingRow]]], specs: list[V_SpecEntry], query: str) -> list[str]:

    def _best_spec_score(candidates: list[V_ListingRow], spec: V_SpecEntry) -> float:
        if not candidates:
            return 0.0
        search_q = spec.get('query') or spec.get('keywords') or query
        _rR119 = max((V__heuristic_score(p, str(search_q)) for p in candidates), default=0.0)
        return _rR119

    def _score_store(store_id: str) -> float:
        spec_pools = shop_coverage.get(store_id) or {}
        _rR120 = sum((_best_spec_score(spec_pools.get(spec_idx, []), spec) for spec_idx, spec in enumerate(specs)))
        return _rR120
    ranked = [(store_id, _score_store(store_id)) for store_id in shop_ids]
    ranked.sort(key=lambda pair: (-pair[1], pair[0]))
    _rR121 = [store_id for store_id, _ in ranked]
    return _rR121

def V__choose_shop_llm(shop_ids: list[str], shop_coverage: dict[str, dict[int, list[V_ListingRow]]], specs: list[V_SpecEntry], query: str) -> tuple[str | None, dict[int, dict]]:

    def _choose_for_shop_spec(shop_id: str, sidx: int, spec: V_SpecEntry) -> tuple[float, dict] | None:
        products = list((shop_coverage.get(shop_id) or {}).get(sidx) or [])
        if not products:
            return None
        search_q = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = V__load_details(pids)
        chosen = V__elect_best(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)), model=V_BACKUP_LLM_)
        if chosen:
            sc = float(chosen.get('_llm_relevance_score', 0))
            _rR122 = (sc, {'product_id': str(chosen.get('product_id', '')), 'reason': chosen.get('_llm_reason', ''), 'score': sc})
            return _rR122
        _rR123 = (0.0, {'product_id': str(products[0].get('product_id', '')), 'reason': '', 'score': 0.0})
        return _rR123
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
            total_score = total_score + sc
            chosen_for_shop[sidx] = payload
        if total_score > best_total:
            best_total = total_score
            best_shop = shop_id
            best_chosen = chosen_for_shop
    _rR124 = (best_shop, best_chosen)
    return _rR124

def V__deepest_spec(spec_indices: list[int], specs: list[V_SpecEntry]) -> int:

    def _raw(spec: V_SpecEntry) -> tuple[float, int, int]:
        kw_count = len((spec.get('keywords') or '').split())
        price_score = 0.0
        pr = spec.get('price_range') or ''
        if pr and '-' in pr:
            parts = pr.split('-', 1)
            lo, hi = (parts[0].strip(), parts[1].strip())
            price_score = 1.5 if lo and hi else 1.0
        svc_count = len([s.strip() for s in (spec.get('service') or '').split(',') if s.strip()])
        _rR125 = (price_score, kw_count, svc_count)
        return _rR125
    raw = {idx: _raw(specs[idx]) for idx in spec_indices}
    max_kw = max((v[1] for v in raw.values()))
    max_svc = max((v[2] for v in raw.values()))
    final: dict[int, float] = {}
    for idx, (ps, kc, sc) in raw.items():
        score = ps
        if kc == max_kw:
            score = score + 1.0
        if sc == max_svc:
            score = score + 1.0
        final[idx] = score
    max_score = max(final.values())
    winners = [idx for idx, sv in final.items() if sv == max_score]
    _rR126 = min(winners, key=lambda i: (V__richness_rank(specs[i]), i))
    return _rR126

def V__select_in_shop(spec: V_SpecEntry, shop_id: str, query: str) -> V_ListingRow | None:
    products = V__search_spec(spec, shop_id=shop_id)
    if not products:
        products = V__search_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = V__load_details(pids)
    search_q = spec.get('query') or spec.get('keywords') or query
    best = V__elect_best(search_q, products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=V_BACKUP_LLM_)
    if best is not None:
        return best
    else:
        _rR127 = products[0] if products else None
        return _rR127
V_EMPTY_SHOP_ANCHOR_CAP = 8
V_EMPTY_SHOP_ANCHOR_CAP_VOUCHER = 4

def V__select_in_shop_empty_relaxed(spec: V_SpecEntry, shop_id: str, query: str) -> V_ListingRow | None:
    products = V__search_spec(spec, shop_id=shop_id)
    if not products:
        products = V__search_spec(spec, shop_id=shop_id, omit_service_from_api=True)
    if not products:
        kw_full = str(spec.get('keywords') or spec.get('q') or '')
        words = kw_full.split()
        for trimmed in (' '.join(words[:2]), words[0] if words else ''):
            if trimmed and trimmed != kw_full:
                relax_spec = dict(spec)
                relax_spec['keywords'] = trimmed
                relax_spec['q'] = trimmed
                products = V__search_spec(relax_spec, shop_id=shop_id, omit_service_from_api=True)
                if products:
                    break
    if not products:
        return None
    pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
    details = V__load_details(pids)
    search_q = spec.get('query') or spec.get('keywords') or query
    best = V__elect_best(str(search_q), products[:10], details, only_product_type=bool(spec.get('only_product_type', False)), model=V_BACKUP_LLM_)
    if best is not None:
        return best
    else:
        _rR128 = products[0] if products else None
        return _rR128

def V__shop_empty_effective_scored_and_coverage(spec_scored_full: list[list[tuple[V_ListingRow, float]]], score_floor: float) -> tuple[list[list[tuple[V_ListingRow, float]]], dict[str, dict[int, list[V_ListingRow]]]]:
    filtered = [[(p, float(s)) for p, s in scored if float(s) >= score_floor] for scored in spec_scored_full]
    if any((len(bucket) == 0 for bucket in filtered)):
        filtered = [list(scored) for scored in spec_scored_full]
    broad = [[p for p, _ in row] for row in filtered]
    _rR129 = (filtered, V__index_by_shop(broad))
    return _rR129

def V__shop_empty_attempt_partial_coverage(specs: list[V_SpecEntry], spec_scored: list[list[tuple[V_ListingRow, float]]], shop_coverage: dict[str, dict[int, list[V_ListingRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
    partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == n_specs - 1}
    if not partial:
        _rR130 = (None, {})
        return _rR130
    pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for p, sc in scored}

    def _shop_total(cov: dict[int, list[V_ListingRow]]) -> float:
        total = 0.0
        for _idx, prods in cov.items():
            total = total + max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in prods), default=0.0)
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
    best_missing = V__select_in_shop_empty_relaxed(specs[missing_idx], winner, query)
    if not best_missing:
        _rR131 = (None, {})
        return _rR131
    pids[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in pids)):
        _rR132 = (None, {})
        return _rR132
    ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    _rR133 = (pids, ctx)
    return _rR133

def V__shop_empty_fallback_anchor_resolution(specs: list[V_SpecEntry], spec_scored_full: list[list[tuple[V_ListingRow, float]]], query: str, n_specs: int, *, max_anchor_shops: int=V_EMPTY_SHOP_ANCHOR_CAP) -> tuple[list[str] | None, dict]:
    spec_scored, shop_cov_empty = V__shop_empty_effective_scored_and_coverage(spec_scored_full, float(V_SHOP_SCORE_MIN))
    if n_specs >= 3:
        pids, ctx = V__shop_empty_attempt_partial_coverage(specs, spec_scored, shop_cov_empty, query, n_specs)
        if pids:
            _rR134 = (pids, ctx)
            return _rR134
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        _rR135 = (None, {})
        return _rR135
    top_by_spec = V__global_top_products(spec_scored, global_max)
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
        winning_idx = V__deepest_spec(top_spec_indices, specs)
        resolution_mode = 3
        tie_note = f'Top score {global_max:.1f} tied across specs {top_spec_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
    ranked_anchors = V__order_anchor_pool(spec_scored, n_specs, max_anchor_shops)
    if not ranked_anchors:
        _rR136 = (None, {})
        return _rR136
    for attempt_num, (_score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
        if V__budget_sec_left() < V_ANCHOR_TIMEOUT_SEC:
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
            best = V__select_in_shop_empty_relaxed(specs[i], anchor_shop_id, query)
            if not best:
                anchor_ok = False
                break
            out_pids[i] = str(best.get('product_id', ''))
            filled_specs.append({'spec_idx': i, 'keywords': specs[i].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': str(best.get('_llm_reason', '') or '')})
        if anchor_ok and all((pid is not None for pid in out_pids)):
            ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop_id}, 'filled_specs': filled_specs}
            _rR137 = (out_pids, ctx)
            return _rR137
    _rR138 = (None, {})
    return _rR138

def V__partial_coverage_resolve(specs: list[V_SpecEntry], spec_scored: list[list[tuple[V_ListingRow, float]]], shop_coverage: dict[str, dict[int, list[V_ListingRow]]], query: str, n_specs: int) -> tuple[list[str] | None, dict]:
    target = n_specs - 1
    partial = {sid: cov for sid, cov in shop_coverage.items() if len(cov) == target}
    if not partial:
        _rR139 = (None, {})
        return _rR139
    pid_to_score: dict[str, float] = {str(p.get('product_id', '')): sc for scored in spec_scored for p, sc in scored}

    def _shop_total(cov: dict) -> float:
        _rR140 = sum((max((pid_to_score.get(str(p.get('product_id', '')), 0.0) for p in products), default=0.0) for products in cov.values()))
        return _rR140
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
        if best:
            _rR141 = str(best.get('product_id', ''))
            return _rR141
        else:
            return None
    for sidx in covered:
        resolved[sidx] = _best_covered_pid(sidx)
    best_missing = V__select_in_shop(specs[missing_idx], winner, query)
    if not best_missing:
        _rR142 = (None, {})
        return _rR142
    resolved[missing_idx] = str(best_missing.get('product_id', ''))
    if not all((pid is not None for pid in resolved)):
        _rR143 = (None, {})
        return _rR143
    ctx = {'resolution_mode': 4, 'partial_shops_evaluated': len(partial), 'winner_shop_id': winner, 'winner_shop_score': round(max_score, 2), 'covered_spec_indices': sorted(covered), 'missing_spec_idx': missing_idx, 'missing_spec_keywords': specs[missing_idx].get('keywords', ''), 'filled_missing_product': {'product_id': str(best_missing.get('product_id', '')), 'title': best_missing.get('title', ''), 'price': best_missing.get('price')}}
    _rR144 = (resolved, ctx)
    return _rR144

def V__global_top_products(spec_scored: list[list[tuple[V_ListingRow, float]]], global_max: float) -> dict[int, list[V_ListingRow]]:
    top_by_spec: dict[int, list[V_ListingRow]] = defaultdict(list)
    for sidx, scored in enumerate(spec_scored):
        for prod, sc in scored:
            if sc >= global_max:
                top_by_spec[sidx].append(prod)
    return top_by_spec

def V__classify_case_c(spec_scored: list[list[tuple[V_ListingRow, float]]], specs: list[V_SpecEntry]) -> int:
    global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
    if global_max <= 0:
        return 0
    top_by_spec = V__global_top_products(spec_scored, global_max)
    top_indices = list(top_by_spec.keys())
    if len(top_indices) == 1:
        spec_idx = top_indices[0]
        _rR145 = 1 if len(top_by_spec[spec_idx]) == 1 else 2
        return _rR145
    return 3

def V__order_anchor_pool(spec_scored: list[list[tuple[V_ListingRow, float]]], n_specs: int, max_shops: int) -> list[tuple[float, int, V_ListingRow]]:
    seen_shops: set[str] = set()
    out: list[tuple[float, int, V_ListingRow]] = []

    def _push(entry: tuple[float, int, V_ListingRow]) -> None:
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

def V__two_spec_low_score_anchor_resolve(specs: list[V_SpecEntry], spec_scored: list[list[tuple[V_ListingRow, float]]], query: str) -> tuple[list[str] | None, dict]:
    n_specs = len(specs)
    shop_best: dict[str, tuple[float, int, V_ListingRow]] = {}
    for idx, scored_row in enumerate(spec_scored):
        for p, sc in scored_row:
            sid = str(p.get('shop_id', '') or '').strip()
            if not sid:
                continue
            if sid not in shop_best or float(sc) > shop_best[sid][0]:
                shop_best[sid] = (float(sc), idx, p)
    peak = max((v[0] for v in shop_best.values()), default=0.0)
    if peak <= 0:
        _rR147 = (None, {})
        return _rR147
    seen_shops: set[str] = set()
    anchors: list[tuple[float, int, V_ListingRow]] = []

    def _push(entry: tuple[float, int, V_ListingRow]) -> None:
        if len(anchors) >= V_ANCHOR_SHOP_LIMIT:
            return
        sid = str(entry[2].get('shop_id', '') or '').strip()
        if not sid or sid in seen_shops:
            return
        seen_shops.add(sid)
        anchors.append(entry)
    max_depth = max((len(spec_scored[si]) for si in range(n_specs)), default=0)
    for rank in range(min(max_depth, 12)):
        for si in range(n_specs):
            if rank < len(spec_scored[si]):
                prod, sc = spec_scored[si][rank]
                _push((float(sc), si, prod))
            if len(anchors) >= V_ANCHOR_SHOP_LIMIT:
                break
        if len(anchors) >= V_ANCHOR_SHOP_LIMIT:
            break
    for sc, si, prod in sorted(shop_best.values(), key=lambda x: -x[0]):
        _push((sc, si, prod))
        if len(anchors) >= V_ANCHOR_SHOP_LIMIT:
            break
    if not anchors:
        _rR148 = (None, {})
        return _rR148
    top_by_spec: dict[int, list[V_ListingRow]] = defaultdict(list)
    for idx, scored_row in enumerate(spec_scored):
        for p, sc in scored_row:
            if float(sc) >= peak:
                top_by_spec[idx].append(p)
    top_idxs = list(top_by_spec.keys())
    if len(top_idxs) == 1:
        idx = top_idxs[0]
        resolution_mode = 1 if len(top_by_spec[idx]) == 1 else 2
        if resolution_mode == 1:
            tie_note = 'Single top-scoring product; anchoring directly.'
        else:
            tie_note = f'{len(top_by_spec[idx])} products tied at {peak:.1f} in spec[{idx}]; iterating shops.'
    else:
        winning_idx = V__deepest_spec(top_idxs, specs)
        resolution_mode = 3
        tie_note = f'Top score {peak:.1f} tied across specs {top_idxs}; depth scoring selected spec[{winning_idx}] as anchor.'
    for attempt_num, (sc, anchor_spec_idx, anchor) in enumerate(anchors):
        if V__budget_sec_left() < V_ANCHOR_TIMEOUT_SEC:
            break
        anchor_shop = str(anchor.get('shop_id', '') or '').strip()
        if not anchor_shop:
            continue
        pids: list[str | None] = [None] * n_specs
        pids[anchor_spec_idx] = str(anchor.get('product_id', '') or '')
        filled: list[dict] = []
        anchor_ok = True
        for sidx in range(n_specs):
            if sidx == anchor_spec_idx:
                continue
            best = V__select_in_shop_empty_relaxed(specs[sidx], anchor_shop, query)
            if not best:
                anchor_ok = False
                break
            pids[sidx] = str(best.get('product_id', '') or '')
            filled.append({'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': str(best.get('product_id', '') or ''), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': str(best.get('_llm_reason', '') or '')})
        if anchor_ok and all((pid is not None for pid in pids)):
            ctx = {'resolution_mode': resolution_mode, 'global_max_score': peak, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '') or ''), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop}, 'filled_specs': filled}
            _rR149 = ([p for p in pids if p is not None], ctx)
            return _rR149
    _rR150 = (None, {})
    return _rR150

def V__anchor_strategy(specs: list[V_SpecEntry], spec_scored: list[list[tuple[V_ListingRow, float]]], shop_coverage: dict[str, dict[int, list[V_ListingRow]]], query: str, n_specs: int, max_anchor_shops: int | None=None, is_shop_voucher: bool=False, voucher_budget: tuple[float, float] | None=None) -> tuple[list[str] | None, dict]:
    if max_anchor_shops is None:
        max_anchor_shops = V_ANCHOR_SHOP_LIMIT
    if n_specs >= 3:
        resolved, partial_ctx = V__partial_coverage_resolve(specs, spec_scored, shop_coverage, query, n_specs)
        if resolved:
            _rR151 = (resolved, partial_ctx)
            return _rR151
    use_v2 = is_shop_voucher or n_specs >= 4
    if not use_v2:
        global_max = max((scored[0][1] for scored in spec_scored if scored), default=0.0)
        if global_max <= 0:
            _rR152 = (None, {})
            return _rR152
        top_by_spec = V__global_top_products(spec_scored, global_max)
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
            winning_idx = V__deepest_spec(top_indices, specs)
            resolution_mode = 3
            tie_note = f'Top score {global_max:.1f} tied across specs {top_indices}; depth scoring selected spec[{winning_idx}] as primary anchor spec.'
        ranked_anchors = V__order_anchor_pool(spec_scored, n_specs, max_anchor_shops)
        if not ranked_anchors:
            _rR153 = (None, {})
            return _rR153
        for attempt_num, (score, anchor_spec_idx, anchor) in enumerate(ranked_anchors):
            if V__budget_sec_left() < V_ANCHOR_TIMEOUT_SEC:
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
                best = V__select_in_shop(specs[sidx], anchor_shop, query)
                if not best:
                    anchor_ok = False
                    break
                resolved_loop[sidx] = str(best.get('product_id', ''))
                filled.append({'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': str(best.get('product_id', '')), 'title': best.get('title', ''), 'price': best.get('price'), 'llm_reason': best.get('_llm_reason', '')})
            if anchor_ok and all((pid is not None for pid in resolved_loop)):
                ctx = {'resolution_mode': resolution_mode, 'global_max_score': global_max, 'tie_note': tie_note, 'anchor_attempt': attempt_num + 1, 'anchor': {'spec_idx': anchor_spec_idx, 'keywords': specs[anchor_spec_idx].get('keywords', ''), 'product_id': str(anchor.get('product_id', '')), 'title': anchor.get('title', ''), 'price': anchor.get('price'), 'shop_id': anchor_shop}, 'filled_specs': filled}
                _rR154 = (resolved_loop, ctx)
                return _rR154
        _rR155 = (None, {})
        return _rR155
    _ANCHOR_V2_TOP_N = 5
    if is_shop_voucher:
        score_floor = V_TWO_SPEC_SCORE_FLOOR
    else:
        score_floor = V_SHOP_SCORE_MIN
    best_by_shop: dict[str, float] = {}
    for scored in spec_scored:
        for prod, sc in scored:
            sid = str(prod.get('shop_id') or '').strip()
            if not sid:
                continue
            if sc > best_by_shop.get(sid, -1.0):
                best_by_shop[sid] = sc
    if not best_by_shop:
        _rR156 = (None, {})
        return _rR156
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
    if not selected_shops:
        _rR157 = (None, {})
        return _rR157
    allowed_total: float | None = None
    if voucher_budget is not None:
        _, allowed_total = voucher_budget
    anchor_search_results: list[list[V_ListingRow]] = []
    for sidx, spec in enumerate(specs):
        spec_cands: list[V_ListingRow] = []
        seen_pids: set[str] = set()
        price_override: str | None = None
        if allowed_total is not None:
            iw = V__intersect_spec_price_with_budget_cap(spec, allowed_total)
            if iw is not None:
                price_override = V__price_lo_hi_to_find_str(iw[0], iw[1])
        for shop_id in selected_shops:
            hits = V__search_spec_in_shop_limited(spec, shop_id, page=1, limit=10, price_override=price_override)
            for h in hits:
                pid = str(h.get('product_id', ''))
                if pid and pid not in seen_pids:
                    spec_cands.append(h)
                    seen_pids.add(pid)
        anchor_search_results.append(spec_cands)
    anchor_spec_scored: list[list[tuple[V_ListingRow, float]]] = []
    for sidx, (spec, cands) in enumerate(zip(specs, anchor_search_results)):
        if not cands:
            anchor_spec_scored.append([])
            continue
        search_q = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in cands if p.get('product_id')]
        details = V__load_details(pids)
        scored_pairs = V__score_listings(search_q, cands, details, only_product_type=bool(spec.get('only_product_type', False)))
        anchor_spec_scored.append(scored_pairs)
    anchor_filtered: list[list[V_ListingRow]] = [[p for p, _ in scored] for scored in anchor_spec_scored]
    anchor_shop_cov = V__index_by_shop(anchor_filtered)
    anchor_full_shops = [sid for sid, cov in anchor_shop_cov.items() if len(cov) == n_specs]
    if not anchor_full_shops:
        _rR158 = (None, {})
        return _rR158
    preranked = V__sort_shops(anchor_full_shops, anchor_shop_cov, specs, query)
    top_pool = preranked[:V_SHOP_TOP_N]
    shop_id, chosen = V__choose_shop_llm(top_pool, anchor_shop_cov, specs, query)
    chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
    if not (shop_id and len(chosen_ids) == n_specs):
        _rR159 = (None, {})
        return _rR159
    if voucher_budget is not None and allowed_total is not None:
        total_price = 0.0
        for sidx in range(n_specs):
            chosen_pid = chosen[sidx]['product_id']
            pool = (anchor_shop_cov.get(shop_id) or {}).get(sidx, [])
            prod = next((p for p in pool if str(p.get('product_id', '')) == chosen_pid), None)
            if prod is not None:
                pr = V__numeric_product_price(prod)
                if pr is not None:
                    total_price = total_price + pr
        if total_price > allowed_total + 1e-06:
            _rR160 = (None, {})
            return _rR160
    ctx = {'resolution_mode': 5, 'anchor_shops_selected': selected_shops, 'anchor_full_shops_count': len(anchor_full_shops), 'anchor_attempt': 1, 'tie_note': f'Anchor v2: {len(selected_shops)} top-ranked shops selected, {len(anchor_full_shops)} full-coverage after re-scoring. Case-B LLM elected shop_id={shop_id}.', 'anchor': {'shop_id': shop_id, 'spec_idx': None}, 'filled_specs': [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx].get('reason', ''), 'score': chosen[sidx].get('score', 0.0)} for sidx in range(n_specs) if sidx in chosen]}
    _rR161 = (list(chosen_ids), ctx)
    return _rR161
V__VOUCHER_SIGNALS: frozenset[str] = frozenset({'voucher', 'budget', 'discount'})
V__SHOP_PATTERN = re.compile('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b')

def V__route_task_kind(query: str) -> str:
    ql = query.lower()
    if any((sig in ql for sig in V__VOUCHER_SIGNALS)):
        return 'voucher'
    if 'shop' in ql and (V__SHOP_PATTERN.search(ql) or V__RX_MULTI_SPLIT.search(query)):
        return 'shop'
    return 'product'

def V__extract_keywords_tokens(text: str) -> list[str]:
    text_lower = text.lower()
    content_words = [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', text_lower) if w not in V_PARSE_STOPWORDS]
    mixed_tokens = re.findall('\\b\\d+[a-zA-Z]+\\b|\\b[a-zA-Z]+\\d+[a-zA-Z]*\\b', text_lower)
    kw_tokens = content_words[:6]
    for tok in mixed_tokens[:2]:
        if tok not in kw_tokens:
            kw_tokens.append(tok)
    for num_token in re.findall('(\\d+)#', text)[:2]:
        if num_token not in kw_tokens:
            kw_tokens.append(num_token)
    return kw_tokens

def V__extract_price_range(text: str) -> str | None:
    price_match = re.search('(?:greater|more|over|above|>|cost[s]?\\s+more)\\s*(?:than\\s*)?(\\d+)', text, re.I)
    if price_match:
        _rR162 = f'{price_match.group(1)}-'
        return _rR162
    range_match = re.search('(\\d{1,6})\\s*(?:to|and|-)\\s*(\\d{1,6})\\s*(?:pesos|php)', text, re.I)
    if range_match:
        _rR163 = f'{range_match.group(1)}-{range_match.group(2)}'
        return _rR163
    _tC3 = re.search('(?:price|pesos|php|cost)', text, re.I)
    if _tC3:
        range_match2 = re.search('(\\d{1,6})\\s+(?:to|and)\\s+(\\d{1,6})', text)
        if range_match2:
            _rR164 = f'{range_match2.group(1)}-{range_match2.group(2)}'
            return _rR164
    return None

def V__extract_service_flags(text_lower: str) -> str | None:
    svc_parts: list[str] = []
    service_signals = [('official', ('lazmall', 'official')), ('freeShipping', ('free shipping', 'free delivery')), ('flashsale', ('lazflash', 'flash sale', 'flashsale')), ('COD', ('cash on delivery', 'cod'))]
    for svc_name, markers in service_signals:
        if any((marker in text_lower for marker in markers)):
            svc_parts.append(svc_name)
    if svc_parts:
        _rR165 = ','.join(svc_parts)
        return _rR165
    else:
        return None

def V__re_spec(text: str) -> dict:
    text_lower = text.lower()
    kw_tokens = V__extract_keywords_tokens(text)
    keywords = ' '.join(kw_tokens) or 'product'
    _rR166 = {'keywords': keywords, 'price_range': V__extract_price_range(text), 'service': V__extract_service_flags(text_lower)}
    return _rR166

def V__regex_param_snapshot(query: str) -> dict:
    task_type = V__route_task_kind(query)
    product_text = V__RX_BUDGET_ANCHOR.split(query)[0].strip()
    if not product_text or len(product_text) < 15:
        product_text = query
    parts = [p.strip() for p in V__RX_MULTI_SPLIT.split(product_text) if p and len(p.strip()) > 10]
    if not parts:
        parts = [query]
    products = [V__re_spec(p) for p in parts]
    products = [s for s in products if len(s['keywords'].split()) >= 2] or products
    is_shop = task_type == 'shop' or (task_type == 'voucher' and 'same shop' in query.lower())
    _rR167 = {'task_type': task_type, 'products': products, 'is_shop_voucher': is_shop}
    return _rR167

def V__clean_shop_keywords(parsed: dict) -> dict:
    for prod in parsed.get('products', []):
        kw = prod.get('keywords')
        if not kw:
            continue
        if isinstance(kw, list):
            kw = ' '.join((str(t) for t in kw))
        prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in V_RANK_STOPWORDS))
    return parsed

def V__parse_llm_params_response(result: dict, task_type: str) -> dict | None:
    if not result or not result.get('choices'):
        return None
    content = result['choices'][0].get('message', {}).get('content', '')
    parsed = V__parse_json_str(content)
    if parsed is None:
        return None
    if task_type == 'product':
        _rR168 = V__clean_search_params(parsed)
        return _rR168
    if task_type == 'shop':
        _rR169 = V__clean_shop_keywords(parsed)
        return _rR169
    return parsed

def V__parse_task_prompt(task_type: str) -> str:
    _rR170 = {'product': V_PROMPT_PARSE_PRODUCT, 'shop': V_PROMPT_PARSE_SHOP, 'voucher': V_PROMPT_PARSE_VOUCHER}.get(task_type, V_PROMPT_PARSE_PRODUCT)
    return _rR170

def V__llm_param_snapshot(query: str, task_type: str) -> dict:
    sys_prompt = V__parse_task_prompt(task_type)

    def _validate(model, result):
        parsed = V__parse_llm_params_response(result, task_type)
        if parsed is not None:
            return parsed
        return None
    parsed = V__rr_post('PARSE', sys_prompt, query, 0, _validate)
    if parsed is not None:
        return parsed
    _rR175 = V__regex_param_snapshot(query)
    return _rR175

def V__budget_remaining() -> float:
    if V__pipeline_start <= 0:
        return V_SESSION_TIMEOUT_SEC
    _rR179 = V_SESSION_TIMEOUT_SEC - (time.monotonic() - V__pipeline_start)
    return _rR179

class V__ShopResult(_NamedTuple):
    shop_id: str
    product_ids: list[str]
    think: str
    leader_products: list[dict]
    candidate_product_ids_by_spec: list[list[str]]
    all_candidate_product_ids: list[str]

class V__PipeCtx:
    __slots__ = ('steps', 'query')

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query: str = ''

    def reset(self, query: str='') -> None:
        self.steps = []
        self.query = query
V__TASK_INIT_SUFFIX: dict[str, str] = {'shop': ' Next: same-shop flow runs per-spec catalog retrieval, `_score_listings` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.', 'voucher': ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].', 'product': ' Next: single-product flow searches, judges, and may broaden before recommending.'}

def V__build_init_fallback(task_type: str, ctx: '_PipeCtx', keyword_list: list, price_list: list, service_list: list) -> str:
    base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
    _rR187 = base + V__TASK_INIT_SUFFIX.get(task_type, '')
    return _rR187

def V__resolve_voucher_handler(ctx: '_PipeCtx', params: dict):
    voucher_block = params.get('voucher') or {}
    is_shop_type = str(voucher_block.get('voucher_type', '')).lower() == 'shop'
    is_same_shop = bool(params.get('is_shop_voucher')) or is_shop_type or 'same shop' in ctx.query.lower()
    products_info = params.get('products', [])
    if is_same_shop and len(products_info) > 1:
        return V__pipe_run_shop_voucher
    return V__pipe_run_voucher

def V__dispatch_task(ctx: '_PipeCtx', task_type: str, params: dict) -> None:
    handler = V__resolve_voucher_handler(ctx, params)
    handler(ctx, params)

def V__execute_session_core(ctx: '_PipeCtx') -> None:
    task_type = 'voucher'
    params = V__llm_param_snapshot(ctx.query, task_type)
    products_info = params.get('products', [])
    keyword_list = [e.get('keywords') or e.get('q', '') for e in products_info]
    price_list = [e.get('price_range') for e in products_info]
    service_list = [e.get('service') for e in products_info]
    init_fallback = V__build_init_fallback(task_type, ctx, keyword_list, price_list, service_list)
    init_ctx: dict = {'keywords': keyword_list, 'price_constraints': price_list, 'service_filters': service_list}
    if products_info and bool(products_info[0].get('only_product_type')):
        init_ctx['only_product_type'] = True
        init_ctx['only_product_type_reason'] = V_ONLY_TYPE_NOTE
    _tC5 = params.get('voucher')
    if _tC5:
        voucher_info = params['voucher']
        init_ctx['budget_constraint'] = {'discount_type': voucher_info.get('discount_type'), 'discount_value': voucher_info.get('discount_value'), 'threshold': voucher_info.get('threshold'), 'cap': voucher_info.get('cap'), 'budget': voucher_info.get('budget')}
    V__pipe_append_step(ctx, V__narrate_step(ctx.query, init_ctx, fallback=init_fallback), [])
    V__dispatch_task(ctx, task_type, params)

def V__reset_session_globals(query: str, ctx: '_PipeCtx') -> None:
    global V__pipeline_start, V__detail_cache, V__last_tool_call_ts
    V__pipeline_start = time.monotonic()
    V__last_tool_call_ts = 0.0
    V__detail_cache = {}
    V__reservoir_reset()
    V__trace_reset()
    ctx.reset(query)

def V_run(ctx: '_PipeCtx', problem_data: dict) -> list[dict]:
    V__reset_session_globals(problem_data.get('query', ''), ctx)
    try:
        V__execute_session_core(ctx)
    except Exception:
        try:
            V__pipe_finalize(ctx, [V_SENTINEL_PID], 'failure')
        except Exception:
            ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, len(ctx.steps) + 1))
    if not ctx.steps:
        ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', ctx.query, 1))
    V__trace_attach(ctx.steps)
    _rR188 = ctx.steps
    return _rR188

def V__pipe_append_step(ctx, think: str, tool_results: list, response: str='') -> None:
    compact = [V__compact_result(tc) for tc in tool_results or []]
    ctx.steps.append(create_dialogue_step(think, compact, response, ctx.query, len(ctx.steps) + 1))

def V__build_finalize_think(ctx, fmt_ids: str, status: str, llm_reason: str) -> str:
    if llm_reason:
        reason_part = f'{llm_reason} '
    else:
        reason_part = ''
    fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
    narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
    if llm_reason:
        narrate_ctx['llm_reason'] = llm_reason
    _rR189 = V__narrate_step(ctx.query, narrate_ctx, fallback=fb, force=True)
    return _rR189

def V__pipe_finalize(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
    fmt_ids = V__join_ids(product_ids)
    qprev = str(getattr(ctx, 'query', '') or '')[:240]
    rec = V__call_api('recommend_product', {'product_ids': fmt_ids})
    term = V__call_api('terminate', {'status': status})
    if not think:
        think = V__build_finalize_think(ctx, fmt_ids, status, llm_reason)
    V__pipe_append_step(ctx, think, [rec, term], 'Done.')

def V__build_concrete_comparison_reason(leader: dict, alt: dict, query: str='', spec: dict | None=None) -> str:
    spec = spec or {}
    parts: list[str] = []

    def _ff(v):
        try:
            return float(v) if v is not None else None
        except (TypeError, ValueError):
            return None
    lead_llm = _ff(leader.get('_llm_relevance_score'))
    alt_llm = _ff(alt.get('_llm_relevance_score'))
    if lead_llm is not None and alt_llm is not None and (lead_llm - alt_llm > 0.01):
        parts.append(f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}")
    else:
        lead_h = _ff(leader.get('heuristic_score'))
        alt_h = _ff(alt.get('heuristic_score'))
        if lead_h is None or alt_h is None:
            try:
                lead_h = round(V__heuristic_score(leader, query), 1)
                alt_h = round(V__heuristic_score(alt, query), 1)
            except Exception:
                lead_h = alt_h = None
        if lead_h is not None and alt_h is not None and (lead_h - alt_h > 0.01):
            parts.append(f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}")
    keywords_str = str(spec.get('keywords') or query)
    qtoks = {w for w in re.findall('\\b\\w+\\b', keywords_str.lower()) if len(w) > 1 and w not in V_PARSE_STOPWORDS}
    if qtoks:
        lead_words = set(re.findall('\\b\\w+\\b', str(leader.get('title', '')).lower()))
        alt_words = set(re.findall('\\b\\w+\\b', str(alt.get('title', '')).lower()))
        lead_only = sorted(qtoks & lead_words - alt_words)
        if lead_only:
            parts.append(f"its title carries query term(s) {lead_only} that the alternative's title omits")
    pr_raw = spec.get('price_range')
    if pr_raw:
        lo, hi = V__parse_price_opt(str(pr_raw))
        lp = _ff(leader.get('price'))
        ap = _ff(alt.get('price'))
        if lp is not None and ap is not None:
            if hi is not None and ap > hi and (lp <= hi):
                parts.append(f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range")
            elif lo is not None and lp >= lo and (ap < lo):
                parts.append(f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum")
    if not parts:
        lp = _ff(leader.get('price'))
        ap = _ff(alt.get('price'))
        if lp is not None and ap is not None and (abs(lp - ap) > 0.01):
            parts.append(f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool")
        else:
            parts.append("the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords")
    return '; '.join(parts)

def V__clause_compare_single(leader: dict, alternatives: list, query: str='', spec: dict | None=None) -> str:
    if not leader or not alternatives:
        return ''
    alt = V__outside_alt_listing(leader, spec, query, idx=0) or alternatives[0]
    reason = V__build_concrete_comparison_reason(leader, alt, query, spec)
    return f" I prefer pid={leader.get('product_id', '')} (price={leader.get('price')}) OVER pid={alt.get('product_id', '')} (price={alt.get('price')}) because {reason}."

def V__clause_compare_multi(leaders: list, pools: list, specs: list, query: str='') -> str:
    parts: list[str] = []
    for i, (leader, pool) in enumerate(zip(leaders or [], pools or [])):
        if not leader:
            continue
        spec_i = specs[i] if i < len(specs or []) else None
        lead_pid = str(leader.get('product_id', '') or '')
        others = [p for p in pool or [] if str(p.get('product_id', '') or '') != lead_pid]
        try:
            others = sorted(others, key=lambda p: V__composite_score(p, query, parsed_spec=spec_i), reverse=True)
        except Exception:
            pass
        if not others:
            continue
        alt = V__outside_alt_listing(leader, spec_i, query, idx=i) or others[0]
        reason = V__build_concrete_comparison_reason(leader, alt, query, spec_i)
        parts.append(f"For spec[{i}], I prefer pid={lead_pid} (price={leader.get('price')}) OVER pid={alt.get('product_id', '')} (price={alt.get('price')}) because {reason}.")
    return ' ' + ' '.join(parts) if parts else ''

def V__build_spec_weigh_entry(i: int, leader: dict, pool: list, spec: dict | None, query: str, n_alts: int) -> dict:
    lead_pid = str(leader.get('product_id', ''))
    lead_heur = V__safe_score(leader, query, spec)
    others = [p for p in pool or [] if str(p.get('product_id', '')) != lead_pid]
    try:
        others = sorted(others, key=lambda p: V__composite_score(p, query, parsed_spec=spec), reverse=True)
    except Exception:
        pass
    alt_entries = [{'product_id': str(a.get('product_id', '')), 'price': a.get('price'), 'heuristic_score': V__safe_score(a, query, spec)} for a in others[:n_alts]]
    prefer = ''
    if others:
        prefer = V__clause_compare_single(leader, [others[0]], query, spec)
    _rR190 = {'spec_idx': i, 'keywords': (spec or {}).get('keywords', ''), 'leader': {'product_id': lead_pid, 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', '')}, 'alternatives': alt_entries, '_prefer_clause': prefer}
    return _rR190

def V__format_spec_weigh_fb(e: dict) -> str:
    alts_fmt = ', '.join((f"{a['product_id']}@{a['price']}" for a in e['alternatives'])) or 'none'
    prefer = e.get('_prefer_clause', '')
    _rR191 = f"Spec[{e['spec_idx']}] '{e['keywords']}': leader pid={e['leader']['product_id']} price={e['leader']['price']} score={e['leader']['heuristic_score']}; alternatives: {alts_fmt}.{prefer}"
    return _rR191

def V__pipe_weigh_multi(ctx, leaders: list, pools: list, specs: list, n_alts: int=2) -> None:
    per_spec = [V__build_spec_weigh_entry(i, leader, pool, spec, ctx.query, n_alts) for i, (leader, pool, spec) in enumerate(zip(leaders, pools, specs)) if leader is not None]
    if not per_spec:
        return
    step_data = {'weighing': {'per_spec': [{k: v for k, v in e.items() if k != '_prefer_clause'} for e in per_spec]}}
    fb_parts = [f'I am weighing candidates across {len(per_spec)} specs.'] + [V__format_spec_weigh_fb(e) for e in per_spec]
    V__pipe_append_step(ctx, V__narrate_step(ctx.query, step_data, fallback=' '.join(fb_parts)), [])

def V__pipe_two_spec_resolve(ctx, specs: list[V_SpecEntry], spec_scored: list[list[tuple[V_ListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> tuple[V__ShopResult | None, bool]:
    _rR192 = V__pipe_bidir_two_spec_resolve(ctx, specs, spec_scored, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
    return _rR192

def V__pipe_bidir_two_spec_resolve(ctx, specs: list[V_SpecEntry], spec_scored: list[list[tuple[V_ListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> tuple[V__ShopResult | None, bool]:
    if len(specs) != 2:
        return None
    if len(spec_scored) < 2:
        spec_scored = list(spec_scored) + [[] for _ in range(2 - len(spec_scored))]
    elif len(spec_scored) > 2:
        spec_scored = list(spec_scored[:2])
    spec_scored = [V__dedupe_spec_pairs_by_shop(spec_scored[0]), V__dedupe_spec_pairs_by_shop(spec_scored[1])]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in spec_scored[i]} for i in range(2)]

    def _eval_direction(anchor_idx: int) -> tuple[dict[str, Any] | None, bool]:
        other_idx = 1 - anchor_idx
        anchor_spec = specs[anchor_idx]
        other_spec = specs[other_idx]
        pairs_a = spec_scored[anchor_idx]
        ranked_upto6 = V__ranked_shop_ids_from_pairs(pairs_a, 6)
        had_complete_pair = False
        if voucher_budget is not None:
            shop_attempts: list[list[str]] = [ranked_upto6[:V_TWO_SPEC_TOP_SHOPS]]
            if len(ranked_upto6) >= 6:
                shop_attempts.append(ranked_upto6[:6])
        else:
            sid_list = V__two_spec_top_shop_ids(pairs_a, V_TWO_SPEC_TOP_SHOPS)
            if not sid_list:
                return None
            shop_attempts = [sid_list]
        for shop_ids in shop_attempts:
            if not shop_ids:
                continue
            pool_other = V__gather_cross_spec_pool_in_shops(other_spec, shop_ids, V_TWO_SPEC_BIDIR_POOL_CAP)
            if not pool_other:
                continue
            oq = other_spec.get('query') or other_spec.get('keywords') or ctx.query
            opids = [str(p.get('product_id', '')) for p in pool_other if p.get('product_id')]
            details_o = V__load_details(opids)
            mc_o = min(V_TWO_SPEC_BIDIR_POOL_CAP, len(pool_other))
            pick_other = V__elect_best(oq, pool_other, details_o, only_product_type=bool(other_spec.get('only_product_type', False)), max_candidates=mc_o)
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
                ap_first = V__numeric_product_price(pick_other)
                if ap_first is None:
                    continue
                cap_hi = v_allow - ap_first
                iw = V__intersect_spec_price_with_budget_cap(anchor_spec, cap_hi)
                if iw is None:
                    continue
                lo, hi = iw
                price_str = V__price_lo_hi_to_find_str(lo, hi)
                pool_anchor = V__search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=V_TWO_SPEC_BIDIR_POOL_CAP, price_override=price_str)
                if not pool_anchor:
                    pool_anchor = V__search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=V_TWO_SPEC_BIDIR_POOL_CAP, omit_service_from_api=True, price_override=price_str)
            else:
                pool_anchor = V__search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=V_TWO_SPEC_BIDIR_POOL_CAP)
                if not pool_anchor:
                    pool_anchor = V__search_spec_in_shop_limited(anchor_spec, shop_win, page=1, limit=V_TWO_SPEC_BIDIR_POOL_CAP, omit_service_from_api=True)
            if not pool_anchor:
                continue
            aq = anchor_spec.get('query') or anchor_spec.get('keywords') or ctx.query
            apids = [str(p.get('product_id', '')) for p in pool_anchor if p.get('product_id')]
            details_a = V__load_details(apids)
            mc_a = min(V_TWO_SPEC_BIDIR_POOL_CAP, len(pool_anchor))
            pick_anchor = V__elect_best(aq, pool_anchor, details_a, only_product_type=bool(anchor_spec.get('only_product_type', False)), max_candidates=mc_a)
            sm_anchor = score_maps[anchor_idx]
            if pick_anchor is None:
                pick_anchor = dict(max(pool_anchor, key=lambda pr: sm_anchor.get(str(pr.get('product_id') or '').strip(), 0.0)))
                apid = str(pick_anchor.get('product_id') or '').strip()
                pick_anchor['_llm_relevance_score'] = float(sm_anchor.get(apid, 0.0))
            if anchor_idx == 0:
                p0, p1 = (pick_anchor, pick_other)
            else:
                p0, p1 = (pick_other, pick_anchor)
            had_complete_pair = True
            if voucher_budget is not None:
                v_thr, v_allow = voucher_budget
                pr0 = V__numeric_product_price(p0)
                pr1 = V__numeric_product_price(p1)
                if pr0 is None or pr1 is None:
                    continue
                if not v_thr - 1e-06 <= pr0 + pr1 <= v_allow + 1e-06:
                    continue
            s0 = float(p0.get('_llm_relevance_score', 0) or 0)
            s1 = float(p1.get('_llm_relevance_score', 0) or 0)
            _TWO_SPEC_MIN_SCORE = 5.0
            if (s0 < _TWO_SPEC_MIN_SCORE or s1 < _TWO_SPEC_MIN_SCORE) and voucher_budget is None:
                continue
            shop_id = str(p0.get('shop_id') or shop_win or p1.get('shop_id') or '').strip()
            _rR193 = ({'anchor_idx': anchor_idx, 'p0': p0, 'p1': p1, 'sum_scores': s0 + s1, 'shop_id': shop_id, 'pool_cross_n': len(pool_other), 'pool_anchor_n': len(pool_anchor)}, True)
            return _rR193
        _rR194 = (None, had_complete_pair)
        return _rR194
    scored_dirs = [i for i in range(2) if spec_scored[i]]
    if not scored_dirs:
        _rR195 = (None, False)
        return _rR195
    dir_results: list[dict[str, Any] | None] = [None, None]
    any_had_pair = False
    for anchor_idx in scored_dirs:
        d_result, d_had_pair = _eval_direction(anchor_idx)
        dir_results[anchor_idx] = d_result
        if d_had_pair:
            any_had_pair = True
    candidates_dir = [d for d in dir_results if d is not None]
    if not candidates_dir:
        _rR196 = (None, any_had_pair)
        return _rR196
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
    enriched = V__enrich_listings([{'product_id': pid} for pid in resolved_pids])
    leaders = [dict(info) for info in enriched]
    pools: list[list] = []
    for sidx in range(2):
        lead_pid_b = str(enriched[sidx].get('product_id', '') or '') if sidx < len(enriched) else ''
        pool_b = [leaders[sidx]] if sidx < len(leaders) else []
        seen_aug = {lead_pid_b}
        for extra, _sc in (spec_scored[sidx] if sidx < len(spec_scored) else []):
            epid = str(extra.get('product_id', '') or '')
            if epid and epid not in seen_aug:
                pool_b.append(extra)
                seen_aug.add(epid)
        pools.append(pool_b)
    V__pipe_weigh_multi(ctx, leaders, pools, specs)
    cc = None
    if len(specs) == len(enriched):
        cc = [V__verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
    prefer_multi = V__clause_compare_multi(leaders, pools, list(specs), ctx.query)

    def _summ_dir(d: dict[str, Any] | None) -> dict[str, Any] | None:
        if d is None:
            return None
        p0a, p1a = (d['p0'], d['p1'])
        _rR197 = {'anchor_idx': d['anchor_idx'], 'sum_scores': round(float(d['sum_scores']), 2), 'shop_id': d.get('shop_id'), 'product_ids': [str(p0a.get('product_id') or '').strip(), str(p1a.get('product_id') or '').strip()], 'pool_cross_n': d['pool_cross_n'], 'pool_anchor_n': d['pool_anchor_n']}
        return _rR197
    ctx_bidir: dict[str, Any] = {'shop_id': shop_pick, 'note': f"Two-spec bidirectional: per-spec dedupe-by-shop (best score), top {V_TWO_SPEC_TOP_SHOPS} shops, cross pool ={V_TWO_SPEC_BIDIR_POOL_CAP}, item judge both legs; chose anchor_spec={best['anchor_idx']} with sum_scores={total_sc:.2f}.", 'two_spec_bidir': {'direction_0': _summ_dir(dir_results[0]), 'direction_1': _summ_dir(dir_results[1]), 'selected_anchor_spec': best['anchor_idx'], 'sum_scores': round(total_sc, 2)}, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
    if cc is not None:
        ctx_bidir['constraint_checks'] = cc
    if voucher_budget is not None:
        ctx_bidir['voucher_budget'] = list(voucher_budget)
    think_bidir = V__narrate_step(ctx.query, ctx_bidir, fallback=f"Same-shop Case C (two specs): no single shop covered both specs in the initial pools. I ran the bidirectional pipeline — for each direction one spec stays fixed to its best shop, the other spec searches only within that shop (pool capped at {V_TWO_SPEC_BIDIR_POOL_CAP}), then `_elect_best` scores both legs. Shop attempts where either judge score < 5.0 are skipped; if no attempt passes both thresholds the pipeline returns None and the empty-anchor fallback runs. Picked direction anchor_spec={best['anchor_idx']} (highest sum of judge scores={total_sc:.2f}). Resolved shop_id={shop_pick}, product_ids={resolved_pids}.{prefer_multi}")
    V__pipe_append_step(ctx, think_bidir, [])
    _rR198 = (V__ShopResult(shop_id=str(shop_pick), product_ids=list(resolved_pids), think=think_bidir, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids), True)
    return _rR198

def V__pipe_three_spec_resolve(ctx, specs: list[V_SpecEntry], spec_scored: list[list[tuple[V_ListingRow, float]]], cand_ids_by_spec: list[list[str]], all_cand_ids: list[str], voucher_budget: tuple[float, float] | None=None) -> tuple[V__ShopResult | None, bool]:
    if len(specs) != 3:
        _rR199 = (None, False)
        return _rR199
    if len(spec_scored) < 3:
        spec_scored = list(spec_scored) + [[] for _ in range(3 - len(spec_scored))]
    elif len(spec_scored) > 3:
        spec_scored = list(spec_scored[:3])
    deduped = [V__dedupe_spec_pairs_by_shop(spec_scored[i]) for i in range(3)]
    score_maps = [{str(p.get('product_id') or '').strip(): float(sc) for p, sc in deduped[i]} for i in range(3)]
    ranked = [V__ranked_shop_ids_from_pairs(deduped[i], 12) for i in range(3)]
    scored_idxs = [i for i in range(3) if ranked[i]]
    if not scored_idxs:
        _rR200 = (None, False)
        return _rR200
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
        _rR201 = (None, False)
        return _rR201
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
        _rR202 = [sid for sid in raw if V__spec_has_shop_hit(specs[o1], sid) and V__spec_has_shop_hit(specs[o2], sid)]
        return _rR202
    min_targets = [min(V_THREE_SPEC_TOP_SHOPS, len(ranked[i])) for i in range(3)]
    if any((t <= 0 for t in min_targets)):
        _rR203 = (None, False)
        return _rR203

    def _fill_minimum() -> bool:
        for sidx in range(3):
            while len(active[sidx]) < min_targets[sidx] and ptr[sidx] < len(ranked[sidx]):
                sid = ranked[sidx][ptr[sidx]]
                ptr[sidx] += 1
                if sid in active[sidx]:
                    continue
                _tC6 = V__spec_has_shop_hit(specs[sidx], sid)
                if _tC6:
                    active[sidx].append(sid)
        _rR204 = all((len(active[s]) >= min_targets[s] for s in range(3)))
        return _rR204
    if not _fill_minimum():
        _rR205 = (None, False)
        return _rR205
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
                _tC7 = V__spec_has_shop_hit(specs[ox], sid)
                if _tC7:
                    active[ox].append(sid)
                    grew = True
                    break
            if grew:
                break
        if not grew:
            _rR206 = (None, False)
            return _rR206
    picks: list[V_ListingRow | None] = [None, None, None]
    rels = [0.0, 0.0, 0.0]
    spec_pools_3: list[list] = [[], [], []]
    for t in range(3):
        shops_t = _filtered_union(active, t)
        if not shops_t:
            _rR207 = (None, False)
            return _rR207
        pool = V__gather_cross_pool_per_shop_cap(specs[t], shops_t, total_cap=V_THREE_SPEC_POOL_CAP, per_shop=V_THREE_SPEC_PER_SHOP_LIMIT)
        if not pool:
            _rR208 = (None, False)
            return _rR208
        spec_pools_3[t] = list(pool)
        sq = specs[t].get('query') or specs[t].get('keywords') or ctx.query
        pids = [str(p.get('product_id', '')) for p in pool if p.get('product_id')]
        details = V__load_details(pids)
        mc = min(V_THREE_SPEC_POOL_CAP, len(pool))
        pick = V__elect_best(sq, pool, details, only_product_type=bool(specs[t].get('only_product_type', False)), max_candidates=mc)
        sm = score_maps[t]
        if pick is None:
            pick = dict(max(pool, key=lambda pr: sm.get(str(pr.get('product_id') or '').strip(), 0.0)))
            pid = str(pick.get('product_id') or '').strip()
            pick['_llm_relevance_score'] = float(sm.get(pid, 0.0))
        picks[t] = pick
        rels[t] = float(pick.get('_llm_relevance_score', 0) or 0)
    if picks[0] is None or picks[1] is None or picks[2] is None:
        _rR209 = (None, False)
        return _rR209
    had_complete_triple = True
    _THREE_SPEC_MIN_SCORE = 5.0
    if any((r < _THREE_SPEC_MIN_SCORE for r in rels)) and voucher_budget is None:
        _rR210 = (None, True)
        return _rR210
    shops_pick = [str(picks[i].get('shop_id') or '').strip() for i in range(3)]

    def _finalize(p_out: list[V_ListingRow], shop_id: str, note: str, fb: str) -> V__ShopResult | None:
        rp = [str(p_out[i].get('product_id') or '').strip() for i in range(3)]
        if not all(rp):
            return None
        enriched = V__enrich_listings([{'product_id': pid} for pid in rp])
        leaders = [dict(info) for info in enriched]
        pools: list[list] = []
        for sidx in range(3):
            pool_b = [leaders[sidx]] if sidx < len(leaders) else []
            seen_aug = {rp[sidx]}
            for extra in (spec_pools_3[sidx] if sidx < len(spec_pools_3) else []):
                epid = str(extra.get('product_id', '') or '')
                if epid and epid not in seen_aug:
                    pool_b.append(extra)
                    seen_aug.add(epid)
            pools.append(pool_b)
        V__pipe_weigh_multi(ctx, leaders, pools, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [V__verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
        prefer_multi = V__clause_compare_multi(leaders, pools, list(specs), ctx.query)
        step_data: dict[str, Any] = {'shop_id': shop_id, 'note': note, 'three_spec_shop_judge': True, 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if voucher_budget is not None:
            step_data['voucher_budget'] = list(voucher_budget)
        if cc is not None:
            step_data['constraint_checks'] = cc
        think = V__narrate_step(ctx.query, step_data, fallback=fb + prefer_multi)
        V__pipe_append_step(ctx, think, [])
        _rR211 = V__ShopResult(shop_id=str(shop_id), product_ids=list(rp), think=think, leader_products=list(leaders), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        return _rR211
    if shops_pick[0] == shops_pick[1] == shops_pick[2] and shops_pick[0]:
        note = f'Three-spec: top {V_THREE_SPEC_TOP_SHOPS} shops/spec, pools={V_THREE_SPEC_POOL_CAP}, item judge agrees on shop_id={shops_pick[0]}.'
        if voucher_budget is not None:
            note = note + ' Same-shop triple; voucher total/threshold not enforced.'
        fb = f"Three-spec pipeline (Case C mode 1): after dedupe-by-shop and ranking, the per-spec `_elect_best` choices landed in the same shop_id={shops_pick[0]}. Product_ids={[str(picks[i].get('product_id')) for i in range(3)]}."
        _rR212 = (_finalize([picks[0], picks[1], picks[2]], shops_pick[0], note, fb), had_complete_triple)
        return _rR212
    pair_candidates: list[tuple[int, int, float, float, int]] = []
    for i in range(3):
        for j in range(i + 1, 3):
            si, sj = (shops_pick[i], shops_pick[j])
            if si and si == sj:
                pair_candidates.append((i, j, rels[i] + rels[j], max(rels[i], rels[j]), V__order_rank_sum_two(specs, i, j)))

    def _pick_fill_third(pair_a: int, pair_b: int, pa: V_ListingRow, pb: V_ListingRow) -> V__ShopResult | None:
        k = 3 - pair_a - pair_b
        sid_win = str(pa.get('shop_id') or pb.get('shop_id') or '').strip()
        if not sid_win:
            return None
        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = V__numeric_product_price(pa)
            pr_b = V__numeric_product_price(pb)
            if pr_a is None or pr_b is None:
                return None
            remaining = v_allow - (pr_a + pr_b)
            if remaining < 0:
                return None
            iw = V__intersect_spec_price_with_budget_cap(specs[k], remaining)
            if iw is None:
                return None
            lo, hi = iw
            price_str = V__price_lo_hi_to_find_str(lo, hi)
            pool_k = V__search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=V_THREE_SPEC_PER_SHOP_LIMIT, price_override=price_str)
            if not pool_k:
                pool_k = V__search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=V_THREE_SPEC_PER_SHOP_LIMIT, omit_service_from_api=True, price_override=price_str)
            if not pool_k:
                return None
        else:
            pool_k = V__gather_cross_pool_per_shop_cap(specs[k], [sid_win], total_cap=V_THREE_SPEC_PER_SHOP_LIMIT, per_shop=V_THREE_SPEC_PER_SHOP_LIMIT)
            if not pool_k:
                raw_o = V__search_spec_in_shop_limited(specs[k], sid_win, page=1, limit=V_THREE_SPEC_PER_SHOP_LIMIT, omit_service_from_api=True)
                pool_k = list(raw_o or [])
            if not pool_k:
                return None
        sqk = specs[k].get('query') or specs[k].get('keywords') or ctx.query
        pk_ids = [str(p.get('product_id', '')) for p in pool_k if p.get('product_id')]
        detk = V__load_details(pk_ids)
        pk = V__elect_best(sqk, pool_k, detk, only_product_type=bool(specs[k].get('only_product_type', False)), max_candidates=min(V_THREE_SPEC_PER_SHOP_LIMIT, len(pool_k)))
        smk = score_maps[k]
        if pk is None:
            pk = dict(max(pool_k, key=lambda pr: smk.get(str(pr.get('product_id') or '').strip(), 0.0)))
            pk['_llm_relevance_score'] = float(smk.get(str(pk.get('product_id') or '').strip(), 0.0))
        if voucher_budget is not None:
            v_thr, v_allow = voucher_budget
            pr_a = V__numeric_product_price(pa)
            pr_b = V__numeric_product_price(pb)
            pr_k = V__numeric_product_price(pk)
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
        _rR213 = _finalize([out[0], out[1], out[2]], sid_win, note, fb)
        return _rR213
    if pair_candidates:
        sorted_pairs = sorted(pair_candidates, key=lambda t: (t[2], t[3], t[4]), reverse=True)
        for bi, bj, _, _, _ in sorted_pairs:
            res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
            if res is not None:
                _rR214 = (res, had_complete_triple)
                return _rR214
    cand_pairs = [(0, 1), (0, 2), (1, 2)]
    sorted_ij = sorted(cand_pairs, key=lambda ij: (rels[ij[0]] + rels[ij[1]], max(rels[ij[0]], rels[ij[1]]), V__order_rank_sum_two(specs, ij[0], ij[1])), reverse=True)
    for bi, bj in sorted_ij:
        res = _pick_fill_third(bi, bj, picks[bi], picks[bj])
        if res is not None:
            _rR215 = (res, had_complete_triple)
            return _rR215
    _rR216 = (None, had_complete_triple)
    return _rR216

def V__pipe_emit_voucher_result(ctx, products: list[dict], n_specs: int, *, threshold: float, allowed_total: float, voucher: dict, pools: list[dict | None], search_calls: list, probe_product_ids: list[str], extra_candidate_id_lists: list[list[str]] | None=None, marginal_done_extra: dict | None=None) -> None:
    voucher_pid_lists: list[list[str]] = [V__pid_list(pool['raw']) for pool in pools if pool and pool.get('raw')]
    voucher_union = V__merged_pids(voucher_pid_lists)
    union_inputs: list[list[str]] = [probe_product_ids, voucher_union]
    if extra_candidate_id_lists:
        union_inputs.extend(extra_candidate_id_lists)
    all_voucher_candidates = V__merged_pids(union_inputs)
    empty_specs = [i for i in range(n_specs) if pools[i] is None or not pools[i].get('raw')]
    if empty_specs:
        fail_think = V__narrate_step(ctx.query, {'empty_specs': empty_specs, 'empty_spec_keywords': [products[i].get('keywords', '') for i in empty_specs], 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No search hits in marginal price band n spec price_range for at least one spec.'}, fallback=f'I could not find any listing for spec(s) {empty_specs} inside the computed marginal price bands (intersection of probe min/max with parsed ranges, threshold={threshold:.2f}, allowed_total={allowed_total:.2f}). Probe/search union IDs: {all_voucher_candidates}.')
        V__pipe_append_step(ctx, fail_think, search_calls)
        end_fail = V__narrate_step(ctx.query, {'recommended_product_ids': V_SENTINEL_PID, 'status': 'failure', 'all_candidate_product_ids': all_voucher_candidates, 'note': 'No marginal-band candidates for at least one spec.'}, fallback=f'Marginal-band voucher search produced no usable pool for every spec ? cannot seed `_init_picks`. Union probe/marginal candidate IDs: {all_voucher_candidates}.', force=True)
        V__pipe_finalize(ctx, [V_SENTINEL_PID], 'failure', think=end_fail)
        return
    picks_list = V__init_picks(pools)
    if picks_list is None:
        fail_think = V__narrate_step(ctx.query, {'all_candidate_product_ids': all_voucher_candidates, 'note': 'Could not form initial picks.'}, fallback=f'Pools existed but `_init_picks` could not take one high-scoring row per spec (missing raw pool or threshold-filtered set). Union IDs: {all_voucher_candidates}.')
        V__pipe_append_step(ctx, fail_think, search_calls)
        V__pipe_finalize(ctx, [V_SENTINEL_PID], 'failure', think=f'Could not form initial per-spec picks. Union candidate IDs: {all_voucher_candidates}.')
        return

    def _cart_total(prs: list[dict]) -> float:
        _rR217 = sum((float(x.get('price', 0) or 0.0) for x in prs))
        return _rR217
    chosen_total = _cart_total(picks_list)
    swap_notes = 0
    for _ in range(V_BUDGET_SWAP_LIMIT):
        if chosen_total <= allowed_total + 1e-06:
            break
        swap = V__swap_cheaper(products, pools, picks_list, V_VOUCHER_SCORE_FLOOR, V_MIN_SWAP_DELTA)
        if swap is None:
            break
        sidx, new_p, new_s = swap
        new_p = dict(new_p)
        new_p['_llm_relevance_score'] = float(new_s)
        old_price = float(picks_list[sidx].get('price', 0) or 0.0)
        new_price = float(new_p.get('price', 0) or 0.0)
        picks_list[sidx] = new_p
        chosen_total = chosen_total + (new_price - old_price)
        swap_notes = swap_notes + 1
    chosen_prices = [float(p.get('price', 0) or 0.0) for p in picks_list]
    chosen_total_score = sum((float(p.get('_llm_relevance_score', 0) or 0.0) for p in picks_list))
    within_window = bool(threshold <= chosen_total <= allowed_total)
    used_budget_repair = swap_notes > 0
    final_pids = [str(p.get('product_id', '')) for p in picks_list]
    enriched = V__enrich_listings([{'product_id': str(p.get('product_id', '')), 'title': p.get('title', ''), 'price': p.get('price')} for p in picks_list])
    marginal_bands_ctx = [pools[i].get('band') if pools[i] else None for i in range(n_specs)]
    done_ctx: dict = {'selected_products': enriched, 'marginal_bands': marginal_bands_ctx, 'llm_score_floor': V_VOUCHER_SCORE_FLOOR, 'swap_price_delta': V_MIN_SWAP_DELTA, 'budget_repair_swaps': swap_notes, 'per_product_prices': [round(p, 2) for p in chosen_prices], 'total_before_discount': round(chosen_total, 2), 'total_llm_score': round(chosen_total_score, 2), 'within_voucher_window': within_window, 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'budget_constraint': voucher, 'used_budget_repair': used_budget_repair, 'probe_candidate_product_ids': probe_product_ids, 'all_candidate_product_ids': all_voucher_candidates}
    if marginal_done_extra:
        done_ctx.update(marginal_done_extra)
    done_think = V__narrate_step(ctx.query, done_ctx, fallback=f'Multi-spec voucher (marginal bands): `_build_margin_pools` fetched in-band listings per spec (pages 1?2 inside each computed floor/ceiling), scored with `_score_listings` and kept rows = {V_VOUCHER_SCORE_FLOOR}. Seed = best survivor per spec; then up to {V_BUDGET_SWAP_LIMIT} `_swap_cheaper` moves that shave = {V_MIN_SWAP_DELTA} per swap while staying = the score floor. Final pre-discount total={chosen_total:.2f} vs window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Product_ids={final_pids}. (probe+marginal union?{all_voucher_candidates}.)')
    V__pipe_append_step(ctx, done_think, [])
    if not within_window:
        end_soft = V__narrate_step(ctx.query, {'recommended_product_ids': ','.join(final_pids), 'status': 'failure', 'total_before_discount': round(chosen_total, 2), 'within_voucher_window': False, 'note': 'Cart total outside [threshold, allowed_total] after marginal search and swaps.', 'all_candidate_product_ids': all_voucher_candidates}, fallback=f'After marginal retrieval and price-down swaps, cart total={chosen_total:.2f} still violates voucher window [threshold={threshold:.2f}, allowed_total={allowed_total:.2f}]. Returning failure with last cart IDs: {final_pids}.', force=True)
        V__pipe_finalize(ctx, final_pids, 'failure', think=end_soft)
        return
    _bf_pools = [(pools[i].get('raw') or []) if pools[i] else [] for i in range(n_specs)]
    prefer_multi = V__clause_compare_multi(list(picks_list), _bf_pools, list(products), ctx.query)
    V__pipe_finalize(ctx, final_pids, 'success', think=(done_think or '') + prefer_multi)

def V__pipe_process_shop_query(ctx, params: dict) -> V__ShopResult | None:
    specs = params.get('products', [])
    n_specs = len(specs)
    if not specs:
        V__pipe_finalize(ctx, [V_SENTINEL_PID], 'failure', think='No product specs found in shop query.')
        return None
    voucher_budget: tuple[float, float] | None = None
    if n_specs in (2, 3) and bool(params.get('is_shop_voucher')) and params.get('voucher'):
        vn = V__norm_voucher(params.get('voucher'))
        ceiling = V__voucher_ceiling(vn)
        if ceiling is not None and ceiling > 0:
            voucher_budget = (float(vn.get('threshold', 0) or 0.0), float(ceiling))
    kw_list = [s.get('keywords') or s.get('q', '') for s in specs]
    max_pages = 4
    collect_cap = 40
    think_analyze = V__narrate_step(ctx.query, {'product_count': n_specs, 'products': [{'keywords': s.get('keywords'), 'price_range': s.get('price_range'), 'service': s.get('service')} for s in specs]}, fallback=f"Same-shop task planning: I must find {n_specs} distinct products that all come from the same seller. Retrieval strategy: for each spec I call `find_product` (pages 1?{max_pages}, deduped by product_id, capped at {collect_cap} hits per spec). The cap avoids over-fetching on common queries; four pages widens coverage so the right shop is more likely to surface. Per-spec keywords: {kw_list}. Parsed price bands: {[s.get('price_range') for s in specs]}. Service filters: {[s.get('service') for s in specs]}. After retrieval the candidate sets are LLM-scored and grouped by shop_id to find shops that cover every spec ? the 'full-coverage' detection step.")
    all_results: list[list[V_ListingRow]] = []
    search_calls: list = []
    for spec in specs:
        base_params = V__spec_to_query(spec)
        hits: list[V_ListingRow] = []
        seen: set[str] = set()
        for pg in range(1, max_pages + 1):
            if collect_cap is not None and len(hits) >= collect_cap:
                break
            response = V__call_api('find_product', {**base_params, 'page': pg})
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
    cand_ids_by_spec = [V__pid_list(rows) for rows in all_results]
    all_cand_ids = V__merged_pids(cand_ids_by_spec)
    cand_details_by_spec = [[{'product_id': str(row.get('product_id', '')), 'shop_id': str(row.get('shop_id', '')), 'price': row.get('price')} for row in rows[:10]] for rows in all_results]
    think_pool = V__narrate_step(ctx.query, {'product_count': n_specs, 'spec_keywords': kw_list, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'candidate_details_by_spec': cand_details_by_spec}, fallback=f'Retrieval complete. Per-spec pools (showing pid / shop_id / ?price for the first 5): ' + ' | '.join((f"spec[{i}] '{kw_list[i]}': [{', '.join(('pid=' + str(r.get('product_id', '')) + ' shop=' + str(r.get('shop_id', '')) + ' ?' + str(r.get('price', '')) for r in all_results[i][:5]))}]" for i in range(n_specs))) + f". Union of all candidate ids (used for detail-cache prefetch): {all_cand_ids}. Why show this: the union reveals how many distinct products we are about to judge and lets the scorer load details in one batch. Next step: `_score_listings` assigns each candidate a 0?10 relevance score against its spec's query. Any product scoring below {V_SHOP_SCORE_MIN} is dropped before the shop-coverage index is built ? this filters noise so shops appear in the coverage map only if they carry *relevant* products, not just keyword-matching ones.")
    V__pipe_append_step(ctx, think_analyze, search_calls)
    V__pipe_append_step(ctx, think_pool, [])
    all_results = V__dedup_cross_spec_pools(all_results)
    think_scoring_plan = V__narrate_step(ctx.query, {'stage': 'batch_scoring', 'score_threshold': V_SHOP_SCORE_MIN, 'product_count': n_specs, 'spec_keywords': kw_list}, fallback=f"Scoring strategy: for each of the {n_specs} spec pools I call `_score_listings`, which posts all candidates as a batch to the LLM scorer (chain: SCORE_CHAIN models). The scorer assigns an integer relevance score 0?10 per product against each spec's query. I then drop every candidate whose score is below the shop-task threshold of {V_SHOP_SCORE_MIN}/10. After filtering, I build a `shop_coverage` index keyed by `shop_id`: a shop that appears in every spec's filtered pool is called a 'full-coverage' shop. Outcome of that coverage test drives the resolution path: Case A ? exactly 1 full-coverage shop ? pick first high-scoring product per spec from that shop; Case B ? 2+ full-coverage shops ? rank by heuristic score sum, take top {V_SHOP_TOP_N}, LLM-elect winner shop + one item per spec; Case C ? no full-coverage shop ? bidirectional two-spec / three-spec pipelines or `_anchor_strategy`.")
    V__pipe_append_step(ctx, think_scoring_plan, [])
    spec_scored: list[list[tuple[V_ListingRow, float]]] = []
    spec_scored_full: list[list[tuple[V_ListingRow, float]]] = []
    score_floor = V_SHOP_SCORE_MIN
    for sidx, (spec, products) in enumerate(zip(specs, all_results)):
        search_q = spec.get('query') or spec.get('keywords') or ctx.query
        pids = [str(p.get('product_id', '')) for p in products if p.get('product_id')]
        details = V__load_details(pids)
        scored_pairs = V__score_listings(search_q, products, details, only_product_type=bool(spec.get('only_product_type', False)))
        spec_scored_full.append(list(scored_pairs))
        filtered = [(p, sc) for p, sc in scored_pairs if sc >= score_floor]
        spec_scored.append(filtered)
    filtered_results: list[list[V_ListingRow]] = [[p for p, _ in scored] for scored in spec_scored]
    shop_coverage = V__index_by_shop(filtered_results)
    full_shops = [sid for sid, cov in shop_coverage.items() if len(cov) == n_specs]
    scoring_summary = [{'spec_idx': sidx, 'keywords': specs[sidx].get('keywords', ''), 'total_collected': len(all_results[sidx]), 'passed_threshold': len(spec_scored[sidx]), 'candidate_product_ids': cand_ids_by_spec[sidx], 'top_candidates': [{'product_id': str(p.get('product_id', '')), 'shop_id': str(p.get('shop_id', '')), 'title': p.get('title', ''), 'price': p.get('price'), 'score': sc} for p, sc in spec_scored[sidx][:5]]} for sidx in range(n_specs)]
    fb_scoring = f'Scoring phase: for each spec I called `_score_listings` on that spec?s search results (details from `view_product_information`), then dropped candidates below {score_floor}/10. ' + ' | '.join((f"spec[{sidx}] '{specs[sidx].get('keywords', '')}': {len(spec_scored[sidx])}/{len(all_results[sidx])} passed; top=[{', '.join(('pid=' + str(p.get('product_id', '')) + ' shop=' + str(p.get('shop_id', '')) + ' price=' + str(p.get('price')) + ' score=' + str(round(sc, 1)) for p, sc in spec_scored[sidx][:5]))}]" for sidx in range(n_specs))) + f". I then group surviving rows by `shop_id`: a ?full-coverage? shop appears in every spec?s filtered pool. Count of such shops: {len(full_shops)}. Union of all raw candidate ids: {','.join(all_cand_ids)}."
    think_scoring = V__narrate_step(ctx.query, {'scoring_summary': scoring_summary, 'score_threshold': score_floor, 'full_coverage_shops_found': len(full_shops), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_scoring)
    V__pipe_append_step(ctx, think_scoring, [])
    if full_shops:
        case_label = f"Case {('A' if len(full_shops) == 1 else 'B')}"
        case_desc = f'Exactly 1 shop covers every spec ? taking it directly as the winner.' if len(full_shops) == 1 else f'{len(full_shops)} shops each carry products for all {n_specs} specs. I will rank them by summed per-spec batch LLM scores (`_sort_shops`), keep the top {V_SHOP_TOP_N}, then let the item-judge LLM (`_choose_shop_llm`) pick the best shop and the best product per spec.'
    else:
        case_label = 'Case C'
        case_desc = f"No shop has products in every spec's filtered pool. " + (f'For {n_specs} specs I use the bidirectional two-spec pipeline (top-{V_TWO_SPEC_TOP_SHOPS} shops per spec, cross-spec pool ={V_TWO_SPEC_BIDIR_POOL_CAP}, item-judge both legs, pick direction with highest sum-of-scores).' if n_specs == 2 else f'For {n_specs} specs I classify the sub-case (single-top-scorer ? three-spec pipeline; other modes ? `_anchor_strategy`). `_anchor_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks all shops by best LLM score across specs, picks the top 5 (extending on ties at the boundary), fetches 10 candidates per spec per shop, re-scores them, then applies Case-B logic (full-coverage shops ? `_sort_shops` ? `_choose_shop_llm`) to elect the winning shop and one product per spec.' if n_specs == 3 else f'For {n_specs} specs, `_anchor_strategy` first tries partial-coverage fill (n-1 specs in one shop); if that fails it ranks shops by best LLM score, picks the top 5 (+ ties), fetches 10 candidates per spec per shop, re-scores, then applies Case-B logic to elect the winning shop and one product per spec.')
    think_route = V__narrate_step(ctx.query, {'resolution_case': case_label, 'full_coverage_shops_count': len(full_shops), 'full_coverage_shop_ids': full_shops[:10], 'n_specs': n_specs}, fallback=f'Resolution routing: {case_label}. {case_desc}')
    V__pipe_append_step(ctx, think_route, [])
    if n_specs not in V_SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS and len(full_shops) == 1:
        shop_id = full_shops[0]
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
            enriched = V__enrich_listings([{'product_id': pid} for pid in chosen_pids])
            leaders_a: list = []
            pools_a: list = []
            for sidx in range(n_specs):
                pool = list(shop_coverage[shop_id].get(sidx, []) or [])
                broader = list(filtered_results[sidx]) if sidx < len(filtered_results) else []
                seen_aug = {str(p.get('product_id', '') or '') for p in pool}
                for extra in broader:
                    epid = str(extra.get('product_id', '') or '')
                    if epid and epid not in seen_aug:
                        pool.append(extra)
                        seen_aug.add(epid)
                pools_a.append(pool)
                lead_pid = chosen_pids[sidx]
                lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                leaders_a.append(lead)
            V__pipe_weigh_multi(ctx, leaders_a, pools_a, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [V__verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            prefer_multi = V__clause_compare_multi(leaders_a, pools_a, specs, ctx.query)
            ctx_found: dict = {'shop_id': shop_id, 'note': 'Only one shop found covering all product specs.', 'selected_products': enriched, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            think_found = V__narrate_step(ctx.query, ctx_found, fallback=f'Case A: exactly one shop (shop_id={shop_id}) survived the score threshold of {score_floor}/10 for all {n_specs} specs. No ranking needed. For each spec the first entry in shop_coverage[shop_id][spec_idx] (already ordered by LLM score desc) is committed. Duplicate product_ids are skipped so each spec gets a distinct pick. Chosen product_ids={chosen_pids}. `_pipe_weigh_multi` narrates per-spec comparison; `_verify_pick` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.){prefer_multi}')
            _rR219 = V__ShopResult(shop_id=str(shop_id), product_ids=list(chosen_pids), think=think_found, leader_products=[dict(p) if p else {} for p in chosen_products], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
            return _rR219
    if n_specs not in V_SKIP_SHOP_FULL_COVERAGE_SPEC_COUNTS and len(full_shops) > 1:
        preranked = V__sort_shops(full_shops, shop_coverage, specs, ctx.query)
        top_pool = preranked[:V_SHOP_TOP_N]
        shop_id, chosen = V__choose_shop_llm(top_pool, shop_coverage, specs, ctx.query)
        chosen_ids = [chosen[sidx]['product_id'] for sidx in range(n_specs) if sidx in chosen]
        if shop_id and len(chosen_ids) == n_specs:
            enriched = V__enrich_listings([{'product_id': pid} for pid in chosen_ids])
            llm_reasoning = [{'spec_index': sidx, 'product_id': chosen[sidx]['product_id'], 'reason': chosen[sidx]['reason'], 'relevance_score': chosen[sidx]['score']} for sidx in range(n_specs) if sidx in chosen]
            leaders_b: list = []
            pools_b: list = []
            for sidx in range(n_specs):
                pool = list((shop_coverage.get(shop_id) or {}).get(sidx, []) or [])
                broader = list(filtered_results[sidx]) if sidx < len(filtered_results) else []
                seen_aug = {str(p.get('product_id', '') or '') for p in pool}
                for extra in broader:
                    epid = str(extra.get('product_id', '') or '')
                    if epid and epid not in seen_aug:
                        pool.append(extra)
                        seen_aug.add(epid)
                pools_b.append(pool)
                lead_pid = chosen.get(sidx, {}).get('product_id', '')
                lead = next((p for p in pool if str(p.get('product_id', '')) == lead_pid), pool[0] if pool else None)
                if lead is not None:
                    lead = dict(lead)
                    lead['_llm_reason'] = chosen.get(sidx, {}).get('reason', '')
                    lead['_llm_relevance_score'] = chosen.get(sidx, {}).get('score', 0)
                leaders_b.append(lead)
            V__pipe_weigh_multi(ctx, leaders_b, pools_b, specs)
            cc = None
            if len(specs) == len(enriched):
                cc = [V__verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
            prefer_multi = V__clause_compare_multi(leaders_b, pools_b, specs, ctx.query)
            ctx_found = {'shop_id': shop_id, 'note': f'{len(full_shops)} full-coverage shops prefiltered to top {min(len(full_shops), V_SHOP_TOP_N)} by heuristic score; LLM relevance ranked the winner.', 'selected_products': enriched, 'llm_reasoning': llm_reasoning, 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
            if cc is not None:
                ctx_found['constraint_checks'] = cc
            think_found = V__narrate_step(ctx.query, ctx_found, fallback=f'Case B: {len(full_shops)} shops each carry relevant products for all {n_specs} specs. Two-stage selection: (1) `_sort_shops` pre-ranks them by the sum of the best per-spec batch LLM scores, then the top {len(top_pool)} are kept (cap={V_SHOP_TOP_N}) to limit LLM calls. (2) `_choose_shop_llm` runs a per-spec LLM judge on each top-N shop simultaneously and elects the shop whose candidates have the highest aggregate relevance scores. This two-stage design avoids calling the expensive LLM judge on every shop while still producing a quality-ranked winner when many shops are equally covered. Winning shop_id={shop_id}, product_ids={chosen_ids}. `_pipe_weigh_multi` narrates the per-spec comparison; `_verify_pick` checks keywords + price per spec. (Retrieval snapshot: by_spec={cand_ids_by_spec}, union={all_cand_ids}.){prefer_multi}')
            _rR220 = V__ShopResult(shop_id=str(shop_id), product_ids=list(chosen_ids), think=think_found, leader_products=[dict(lp) if lp else {} for lp in leaders_b], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
            return _rR220
    two_spec_had_pair: bool | None = None
    three_spec_had_triple: bool | None = None
    if not full_shops:
        spec_scored_case_c = V__filter_spec_floor(spec_scored, V_TWO_SPEC_SCORE_FLOOR)
        if n_specs == 2:
            pair_res, two_spec_had_pair = V__pipe_two_spec_resolve(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
            if pair_res is not None:
                return pair_res
        if n_specs == 3:
            c_mode = V__classify_case_c(spec_scored_case_c, specs)
            if c_mode == 1:
                triple_res, three_spec_had_triple = V__pipe_three_spec_resolve(ctx, specs, spec_scored_case_c, cand_ids_by_spec, all_cand_ids, voucher_budget=voucher_budget)
                if triple_res is not None:
                    return triple_res
    skip_empty_fallback = False
    resolved_pids: list[str] | None = None
    case_c_ctx: dict = {}
    is_sv = bool(params.get('is_shop_voucher', False)) or 'same shop' in ctx.query.lower()
    if n_specs == 2 and two_spec_had_pair is True:
        resolved_pids, case_c_ctx = V__two_spec_low_score_anchor_resolve(specs, spec_scored, ctx.query)
        skip_empty_fallback = True
    elif n_specs == 2 and two_spec_had_pair is False:
        resolved_pids, case_c_ctx = (None, {})
    elif n_specs == 3 and (not is_sv) and (three_spec_had_triple is True):
        resolved_pids, case_c_ctx = V__two_spec_low_score_anchor_resolve(specs, spec_scored, ctx.query)
        skip_empty_fallback = True
    else:
        resolved_pids, case_c_ctx = V__anchor_strategy(specs, spec_scored, shop_coverage, ctx.query, n_specs, is_shop_voucher=bool(params.get('is_shop_voucher', False)), voucher_budget=voucher_budget)
    if not (resolved_pids and len(resolved_pids) == n_specs) and (not skip_empty_fallback):
        if is_sv:
            empty_cap = V_EMPTY_SHOP_ANCHOR_CAP_VOUCHER
        else:
            empty_cap = V_EMPTY_SHOP_ANCHOR_CAP
        empty_pids, empty_ctx = V__shop_empty_fallback_anchor_resolution(specs, spec_scored_full, ctx.query, n_specs, max_anchor_shops=empty_cap)
        if empty_pids and len(empty_pids) == n_specs:
            resolved_pids, case_c_ctx = (empty_pids, empty_ctx)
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
        think_case_c = V__narrate_step(ctx.query, {'case_c_resolution': case_c_ctx, 'note': 'No full-coverage shop after score filtering; resolved via anchor-product strategy.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=fb_case_c)
        V__pipe_append_step(ctx, think_case_c, [])
        winner_shop = str(case_c_ctx.get('anchor', {}).get('shop_id') or case_c_ctx.get('winner_shop_id', 'resolved'))
        enriched = V__enrich_listings([{'product_id': pid} for pid in resolved_pids])
        leaders_c = [dict(info) for info in enriched]
        pools_c = []
        for sidx in range(n_specs):
            lead_pid_c = str(enriched[sidx].get('product_id', '') or '') if sidx < len(enriched) else ''
            broader = list(filtered_results[sidx]) if sidx < len(filtered_results) else []
            pool_c = [leaders_c[sidx]] if sidx < len(leaders_c) else []
            seen_aug = {lead_pid_c}
            for extra in broader:
                epid = str(extra.get('product_id', '') or '')
                if epid and epid not in seen_aug:
                    pool_c.append(extra)
                    seen_aug.add(epid)
            pools_c.append(pool_c)
        V__pipe_weigh_multi(ctx, leaders_c, pools_c, specs)
        cc = None
        if len(specs) == len(enriched):
            cc = [V__verify_pick(title=info.get('title', ''), price=info.get('price'), parsed_spec=spec or {}) for spec, info in zip(specs, enriched)]
        prefer_multi = V__clause_compare_multi(leaders_c, pools_c, specs, ctx.query)
        pick_lines = '; '.join((f"pid {str(info.get('product_id', ''))} '{str(info.get('title', ''))[:60]}' ₱{info.get('price')}" for info in enriched or []))
        ctx_found: dict = {'shop_id': winner_shop, 'selected_products': enriched, 'llm_reasoning': case_c_ctx.get('filled_specs', []), 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}
        if cc is not None:
            ctx_found['constraint_checks'] = cc
        think_found = V__narrate_step(ctx.query, ctx_found, fallback=f'Case C ? no shop had all specs in the filtered pools, so `_anchor_strategy` ran (resolution_mode={resolution_mode}): ' + (f"partial-coverage fill: shop {case_c_ctx.get('winner_shop_id')} covered {n_specs - 1}/{n_specs} specs; missing spec filled by in-shop search." if resolution_mode == 4 else f'anchor v2: ranked top shops by LLM score, fetched 10 candidates per spec per shop, re-scored, then Case-B logic elected shop_id={winner_shop}.' if resolution_mode == 5 else f'anchor loop: picked anchor listing, fixed its shop, searched remaining specs within that shop.') + f' Final shop_id={winner_shop}; per-spec picks: {pick_lines}. All {len(resolved_pids)} product_ids come from that seller.{prefer_multi}')
        _rR221 = V__ShopResult(shop_id=winner_shop, product_ids=list(resolved_pids), think=think_found, leader_products=list(leaders_c), candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
        return _rR221
    is_shop_voucher = bool(params.get('is_shop_voucher', False))
    if is_shop_voucher:
        best_per_spec_pids: list[str] = []
        for scored in spec_scored:
            if scored:
                pid = str(scored[0][0].get('product_id', ''))
            else:
                pid = ''
            if pid:
                best_per_spec_pids.append(pid)
        if len(best_per_spec_pids) == n_specs:
            fallback_think = V__narrate_step(ctx.query, {'recommended_product_ids': best_per_spec_pids, 'status': 'success', 'note': f'Anchor strategy could not find a single shop covering all {n_specs} specs. Falling back to top-1 per spec across shops. This may not satisfy the same-shop voucher constraint but preserves per-spec attribute coverage.', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids}, fallback=f'Shop-voucher mode but anchor resolution failed: I still return the best surviving candidate per spec (first entry in each scored pool after threshold), which may come from different shops: product_ids={best_per_spec_pids}. This is a last-resort fallback ? it does not guarantee one seller for all items.')
            _rR222 = V__ShopResult(shop_id='cross-shop-fallback', product_ids=list(best_per_spec_pids), think=fallback_think, leader_products=[], candidate_product_ids_by_spec=cand_ids_by_spec, all_candidate_product_ids=all_cand_ids)
            return _rR222
    end_fail = V__narrate_step(ctx.query, {'recommended_product_ids': V_SENTINEL_PID, 'status': 'failure', 'candidate_product_ids_by_spec': cand_ids_by_spec, 'all_candidate_product_ids': all_cand_ids, 'note': f'Could not find a single shop carrying all {n_specs} required products.'}, fallback=f'Shop task failed: after retrieval, `_score_listings` filtering, Case C bidirectional/three-spec attempts, and `_anchor_strategy`, no seller covers every spec. No cross-shop fallback applies here (non?shop-voucher query). Final candidate ids by spec: {cand_ids_by_spec}; union={all_cand_ids}.', force=True)
    V__pipe_finalize(ctx, [V_SENTINEL_PID], 'failure', think=end_fail)
    return None

def V__pipe_run_shop_voucher(ctx, params: dict) -> None:
    products = params.get('products') or []
    n_specs = len(products)
    if not products:
        V__pipe_finalize(ctx, [V_SENTINEL_PID], 'failure', think='No product specs found in shop voucher query.')
        return
    if n_specs < 2:
        V__pipe_run_voucher(ctx, params)
        return
    voucher = V__norm_voucher(params.get('voucher'))
    allowed_total = V__voucher_ceiling(voucher)
    if not allowed_total or allowed_total <= 0:
        V__pipe_finalize(ctx, [V_SENTINEL_PID], 'failure', think='Could not calculate allowed total from voucher parameters.')
        return
    threshold = float(voucher.get('threshold', 0) or 0.0)
    result = V__pipe_process_shop_query(ctx, params)
    if not result:
        return
    leaders = result.leader_products
    cart_total = sum((float(x.get('price', 0) or 0.0) for x in leaders))
    within_ok = bool(threshold <= cart_total <= allowed_total + 1e-06)
    if within_ok:
        _window_status = 'within_window'
    else:
        _window_status = 'below_threshold' if cart_total < threshold else 'above_allowed_total'
    think_window_check = V__narrate_step(ctx.query, {'stage': 'shop_voucher_window_check', 'shop_id': result.shop_id, 'same_shop_product_ids': result.product_ids, 'cart_total': round(cart_total, 2), 'threshold': round(threshold, 2), 'allowed_total': round(allowed_total, 2), 'window_status': _window_status, 'within_window': within_ok}, fallback=f'Shop-voucher window check: the same-shop resolution produced product_ids={result.product_ids} (shop_id={result.shop_id}) with cart_total={cart_total:.2f}. The voucher math requires threshold={threshold:.2f} = cart_total = allowed_total={allowed_total:.2f}. Status: {_window_status}. ' + ('Cart is within the voucher window ? proceeding to finalize.' if within_ok else f'Cart exceeds allowed_total by {cart_total - allowed_total:.2f} ? triggering marginal repair: I will re-probe min/max prices per spec inside shop_id={result.shop_id} (`_probe_edges_shop`), build tight marginal price bands (`_build_margin_pools`, score_floor={V_VOUCHER_SCORE_FLOOR}), then `_emit_voucher_result` attempts swap-down until the cart fits [threshold, allowed_total].' if cart_total > allowed_total + 1e-06 else f'Cart is below threshold={threshold:.2f} ? finalizing with failure since the voucher minimum spend is not met.'))
    V__pipe_append_step(ctx, think_window_check, [])
    if cart_total <= allowed_total + 1e-06:
        if within_ok:
            V__pipe_finalize(ctx, result.product_ids, 'success', think=result.think)
        else:
            below_thr = cart_total < threshold
            end_soft = V__narrate_step(ctx.query, {'recommended_product_ids': ','.join(result.product_ids), 'status': 'failure', 'total_before_discount': round(cart_total, 2), 'threshold': threshold, 'allowed_total': round(allowed_total, 2), 'within_voucher_window': False, 'note': f"Same-shop cart within allowed_total but outside [threshold, allowed_total] ({('below threshold' if below_thr else 'boundary')}).", 'all_candidate_product_ids': result.all_candidate_product_ids, 'shop_id': result.shop_id}, fallback=f'Shop voucher check failed after same-shop picks: cart total {cart_total:.2f} must sit in [threshold={threshold:.2f}, allowed_pre_discount_total={allowed_total:.2f}] (allowed_total is the voucher math ceiling from budget/discount/cap). Status failure while keeping cart product_ids={result.product_ids}, shop_id={result.shop_id}.', force=True)
            V__pipe_finalize(ctx, result.product_ids, 'failure', think=end_soft)
        return
    over_note = V__narrate_step(ctx.query, {'shop_id': result.shop_id, 'same_shop_cart_total': round(cart_total, 2), 'allowed_total': round(allowed_total, 2), 'threshold': threshold, 'note': 'Same-shop recommendation exceeds allowed_total; probing min/max per spec in-shop and running marginal-band retrieval + budget repair within this shop.', 'all_candidate_product_ids': result.all_candidate_product_ids}, fallback=f'Shop voucher marginal repair: the same-shop cart total {cart_total:.2f} exceeds allowed_total {allowed_total:.2f}, so I probe min/max per-spec prices inside shop_id={result.shop_id} (`_probe_edges_shop` with priceasc/pricedesc), build tight marginal price bands (`_build_margin_pools`), re-score with `_score_listings` floor {V_VOUCHER_SCORE_FLOOR}, then `_emit_voucher_result` picks/swap-down until the cart fits or I fail the window check. Starting picks: {result.product_ids}.')
    V__pipe_append_step(ctx, over_note, [])
    minima, maxima, probe_calls = V__probe_edges_shop(products, allowed_total, result.shop_id)
    probe_pids = V__gather_result_ids(probe_calls)
    pools, pool_calls = V__build_margin_pools(products, n_specs, threshold, allowed_total, minima, maxima, ctx.query, V_VOUCHER_SCORE_FLOOR, shop_id=result.shop_id)
    search_calls = probe_calls + pool_calls
    V__pipe_emit_voucher_result(ctx, products, n_specs, threshold=threshold, allowed_total=allowed_total, voucher=voucher, pools=pools, search_calls=search_calls, probe_product_ids=probe_pids, extra_candidate_id_lists=[result.all_candidate_product_ids], marginal_done_extra={'shop_id': result.shop_id, 'shop_voucher_marginal_repair': True, 'same_shop_phase_cart_total': round(cart_total, 2)})
V__VOUCHER_COMBO_K: int = 16
V__VOUCHER_COMBO_MAX: int = 9000
V__VOUCHER_COMBO_SCORE_THR: float = 5.0
V__VOUCHER_SKIP_LLM: float = 8.0
V__VOUCHER_REFINE_BELOW: float = 6.5
V__VOUCHER_PRICE_TIE_DENOM: float = 100000.0

def V__bz_compute_voucher_math(prices: list[float], voucher: dict) -> dict:
    threshold = float(voucher.get('threshold', 0) or 0)
    budget = float(voucher.get('budget', 0) or 0)
    discount_type = voucher.get('discount_type', 'percentage') or 'percentage'
    discount_value = float(voucher.get('discount_value', 0) or 0)
    cap = float(voucher.get('cap', 0) or 0)
    total = float(sum(prices))
    applied = total >= threshold
    if applied:
        discount = V__compute_discount(total, discount_type, discount_value, cap)
    else:
        discount = 0.0
    total_after = total - discount
    _rR225 = {'total': total, 'discount': discount, 'total_after': total_after, 'applied': applied, 'within_budget': total_after <= budget}
    return _rR225

def V__bz_voucher_check(prices_csv: str, voucher: dict) -> bool:
    r = V__call_api('calculate_voucher', {'product_prices': prices_csv, 'voucher_type': voucher.get('discount_type', 'percentage'), 'discount_value': float(voucher.get('discount_value', 0) or 0), 'threshold': float(voucher.get('threshold', 0) or 0), 'budget': float(voucher.get('budget', 0) or 0), 'cap': float(voucher.get('cap', 0) or 0)})
    try:
        result = r['result']
        _rR226 = bool(result.get('voucher_applied')) and bool(result.get('within_budget'))
        return _rR226
    except (AttributeError, KeyError, TypeError):
        return False

def V__bz_dedupe_by_pid(rows: list[dict]) -> list[dict]:
    seen: set[str] = set()
    out: list[dict] = []
    for r in rows:
        pid = str(r.get('product_id', '') or '')
        if pid and pid not in seen:
            seen.add(pid)
            out.append(r)
    return out

def V__bz_feasible_orders(ranked_per_spec: list[list[tuple]], voucher: dict, max_combos: int) -> list[tuple]:
    feasible: list[tuple] = []
    count = 0
    for combo in _cartesian_product(*ranked_per_spec):
        count = count + 1
        if count > max_combos:
            break
        selection = [c[0] for c in combo]
        pids = [str(p.get('product_id', '')) for p in selection]
        if len(set(pids)) != len(pids):
            continue
        prices = [float(p.get('price') or 0) for p in selection]
        if any((pr <= 0 for pr in prices)):
            continue
        calc = V__bz_compute_voucher_math(prices, voucher)
        if not calc['applied'] or not calc['within_budget']:
            continue
        rel_sum = sum((c[1] for c in combo))
        feasible.append((rel_sum, selection, calc))
    budget = float(voucher.get('budget') or 0)
    if budget > 0:
        target = budget * 0.9
    else:
        target = 0.0
    if target > 0:
        feasible.sort(key=lambda x: (-x[0], abs(x[2]['total_after'] - target)))
    else:
        feasible.sort(key=lambda x: (-x[0], x[2]['total_after']))
    return feasible

def V__bz_voucher_gather_pools(products: list[dict], ceiling_int: int | None, default_pages: int, sort_variants: list) -> tuple[list[list[dict]], list]:
    pools: list[list[dict]] = []
    tool_trace: list = []
    for p in products:
        sp = V__spec_to_query(p, include_price=False)
        if ceiling_int is not None:
            sp['price'] = f'0-{ceiling_int}'
        found: list = []
        for sort_opt in sort_variants:
            if sort_opt is None:
                pages = default_pages
            else:
                pages = 1
            for pg in range(1, pages + 1):
                sp_call = {**sp, 'page': pg}
                if sort_opt:
                    sp_call['sort'] = sort_opt
                r = V__call_api('find_product', sp_call)
                tool_trace.append(r)
                found.extend(r.get('result') or [])
        has_filter = bool(p.get('service') or p.get('price_range'))
        if has_filter and len(products) <= 2:
            sp_relaxed = {k: v for k, v in sp.items() if k != 'service'}
            if ceiling_int is not None:
                sp_relaxed['price'] = f'0-{ceiling_int}'
            else:
                sp_relaxed.pop('price', None)
            r_relaxed = V__call_api('find_product', {**sp_relaxed, 'page': 1})
            tool_trace.append(r_relaxed)
            found.extend(r_relaxed.get('result') or [])
        pools.append(V__bz_dedupe_by_pid(found))
    _rR227 = (pools, tool_trace)
    return _rR227

def V__bz_build_grid_heuristic(cand_lists: list[list], voucher: dict, specs: list[dict], k_per_spec: int=V__VOUCHER_COMBO_K, max_combos: int=V__VOUCHER_COMBO_MAX) -> list[tuple]:
    if not cand_lists or not all(cand_lists):
        _rR228 = []
        return _rR228
    ranked_per_spec: list[list[tuple]] = []
    for i, spec_list in enumerate(cand_lists):
        spec = specs[i] if i < len(specs) else {}
        kw = spec.get('keywords') or spec.get('query') or ''
        scored = sorted(((p, V__heuristic_score(p, kw)) for p in spec_list if p.get('price') is not None), key=lambda x: -x[1])
        if not scored:
            _rR229 = []
            return _rR229
        ranked_per_spec.append(scored[:k_per_spec])
    _rR230 = V__bz_feasible_orders(ranked_per_spec, voucher, max_combos)
    return _rR230

def V__bz_build_grid_llm(cand_lists: list[list], voucher: dict, specs: list[dict], query: str, k_per_spec: int=V__VOUCHER_COMBO_K, max_combos: int=V__VOUCHER_COMBO_MAX, score_threshold: float=V__VOUCHER_COMBO_SCORE_THR) -> list[tuple]:
    if not cand_lists or not all(cand_lists):
        _rR231 = []
        return _rR231
    ranked_per_spec: list[list[tuple]] = []
    for i, spec_list in enumerate(cand_lists):
        spec = specs[i] if i < len(specs) else {}
        spec_query = spec.get('query') or spec.get('keywords') or query
        pids = [str(p.get('product_id', '')) for p in spec_list if p.get('product_id')]
        details = V__load_details(pids)
        scored_pairs = V__score_listings(spec_query, spec_list, details, only_product_type=bool(spec.get('only_product_type', False)))
        if not scored_pairs:
            _rR232 = []
            return _rR232
        filtered = [(p, s) for p, s in scored_pairs if s >= score_threshold and p.get('price') is not None]
        if not filtered:
            filtered = [(p, s) for p, s in scored_pairs if p.get('price') is not None][:k_per_spec]
        if not filtered:
            _rR233 = []
            return _rR233
        ranked_per_spec.append(filtered[:k_per_spec])
    _rR234 = V__bz_feasible_orders(ranked_per_spec, voucher, max_combos)
    return _rR234

def V__bz_finalize_voucher_pick(ctx, leaders: list[dict], pids: list[str], pools: list[list[dict]], products: list[dict], voucher: dict, calc_total: float, fb: str, extra_ctx: dict | None=None) -> None:
    V__pipe_weigh_multi(ctx, leaders, pools, products)
    enriched = V__enrich_listings([{'product_id': pid, 'title': ld.get('title', ''), 'price': ld.get('price')} for pid, ld in zip(pids, leaders)])
    ctx_data: dict = {'selected_products': enriched, 'total_before_discount': calc_total, 'budget_constraint': voucher}
    if extra_ctx:
        ctx_data.update(extra_ctx)
    if len(products) == len(enriched):
        ctx_data['constraint_checks'] = [V__verify_pick(title=e.get('title', ''), price=e.get('price'), parsed_spec=s or {}) for s, e in zip(products, enriched)]
    prefer_multi = V__clause_compare_multi(list(leaders), list(pools), list(products), ctx.query)
    think = V__narrate_step(ctx.query, ctx_data, fallback=fb + prefer_multi)
    V__pipe_finalize(ctx, pids, 'success', think=(think or '') + (prefer_multi if prefer_multi not in (think or '') else ''))

def V__bz_try_grid_pick(ctx, pools: list[list[dict]], products: list[dict], voucher: dict) -> bool:
    n = len(products)
    if not (len(pools) == n and all(pools) and (n <= 3)):
        return False
    feasible = V__bz_build_grid_llm(pools, voucher, products, ctx.query)
    if not feasible:
        feasible = V__bz_build_grid_heuristic(pools, voucher, products)
    if not feasible:
        return False
    _, selection, calc = feasible[0]
    pids = [str(p['product_id']) for p in selection]
    V__bz_finalize_voucher_pick(ctx, leaders=selection, pids=pids, pools=pools, products=products, voucher=voucher, calc_total=calc['total'], fb=f"Combinatorial voucher pick: total_before={calc['total']:.2f} (threshold={voucher.get('threshold')}), total_after={calc['total_after']:.2f} (budget={voucher.get('budget')}). Recommending: {pids}.")
    return True

def V__bz_try_direct(ctx, pools: list[list[dict]], products: list[dict], voucher: dict) -> tuple[bool, list[list[dict]]]:
    n = len(products)
    if not (len(pools) == n and all(pools)):
        _rR235 = (False, pools)
        return _rR235
    judged: list[dict] = []
    for i, pool in enumerate(pools):
        spec = products[i]
        picked: dict | None = None
        if len(pool) > 1:
            probe = pool[:3]
            probe_pids = [str(c.get('product_id', '') or '') for c in probe]
            V__load_details(probe_pids)
            sc_list = [(c, V__heuristic_score(c, spec.get('keywords') or ctx.query)) for c in probe]
            sc_list.sort(key=lambda x: x[1], reverse=True)
            top = sc_list[0][1]
            runner = sc_list[1][1] if len(sc_list) > 1 else float('-inf')
            if not (top >= V__VOUCHER_SKIP_LLM and top >= runner + 2.0):
                kw = spec.get('keywords') or spec.get('query') or ctx.query
                all_pids = [str(c.get('product_id', '') or '') for c in pool if c.get('product_id')]
                details = V__load_details(all_pids[:V_PRODUCT_TASK_SHORTLIST])
                picked = V__elect_best(kw, pool[:V_PRODUCT_TASK_SHORTLIST], details, only_product_type=bool(spec.get('only_product_type', False)))
        judged.append(picked or pool[0])
    prices_csv = ','.join((str(j.get('price', 0)) for j in judged))
    pids = [str(j.get('product_id', '') or '') for j in judged]
    if len(set(pids)) == len(pids) and V__bz_voucher_check(prices_csv, voucher):
        V__bz_finalize_voucher_pick(ctx, leaders=judged, pids=pids, pools=pools, products=products, voucher=voucher, calc_total=sum((float(j.get('price', 0) or 0) for j in judged)), fb=f'LLM-judged candidates fit budget. Recommending {pids}.')
        _rR236 = (True, pools)
        return _rR236
    merged: list[list[dict]] = []
    for orig, pick in zip(pools, judged):
        jpid = str(pick.get('product_id', '') or '')
        rest = [c for c in orig if str(c.get('product_id', '') or '') != jpid]
        merged.append([pick] + rest if jpid else list(orig))
    _rR237 = (False, merged)
    return _rR237

def V__bz_try_swap(ctx, pools: list[list[dict]], products: list[dict], voucher: dict) -> bool:
    n = len(products)
    if len(pools) != n or not all(pools):
        return False
    for i in range(n):
        trial = [list(pool) for pool in pools]
        kw = products[i].get('keywords', 'product')
        if n > 1:
            sq = kw
        else:
            sq = ctx.query
        ranked = sorted(trial[i], key=lambda p: (-V__heuristic_score(p, sq), float(p.get('price', 0) or 0)))[:20]
        if not ranked:
            continue
        pids_r = [str(p.get('product_id', '') or '') for p in ranked]
        details = V__load_details(pids_r)
        picked = max(ranked, key=lambda p: V__heuristic_score(p, sq, details.get(str(p.get('product_id', '') or ''))) - float(p.get('price', 0) or 0) / V__VOUCHER_PRICE_TIE_DENOM)
        trial[i] = [picked]
        if not all(trial):
            continue
        prices = [float(pool[0].get('price', 0) or 0) for pool in trial]
        prices_csv = ','.join((str(pr) for pr in prices))
        calc = V__bz_compute_voucher_math(prices, voucher)
        if calc['applied'] and calc['within_budget'] and V__bz_voucher_check(prices_csv, voucher):
            final_pids = [str(pool[0].get('product_id', '') or '') for pool in trial]
            trial_leaders = [pool[0] for pool in trial]
            V__bz_finalize_voucher_pick(ctx, leaders=trial_leaders, pids=final_pids, pools=pools, products=products, voucher=voucher, calc_total=calc['total'], fb=f"Re-ranked spec[{i}] by relevance and price. Selected {picked.get('product_id')} price={picked.get('price')}. total_before={calc['total']:.2f}, total_after={calc['total_after']:.2f}.", extra_ctx={'llm_reason': f'Swapped spec[{i}] to a cheaper relevant candidate.'})
            return True
    return False

def V__bz_try_fill(ctx, pools: list[list[dict]], products: list[dict], voucher: dict) -> None:
    n = len(products)
    ceiling = V__voucher_ceiling(voucher)
    if len(pools) != n:
        V__pipe_finalize(ctx, [V_SENTINEL_PID], 'failure', think=f"Could not build one candidate pool per spec for budget={voucher.get('budget')}.")
        return
    for i in range(n - 1, -1, -1):
        if not all((pool for idx, pool in enumerate(pools) if idx != i)):
            continue
        running = sum((float(pools[j][0].get('price', 0) or 0) for j in range(n) if j != i and pools[j]))
        if ceiling is None or running >= ceiling:
            continue
        sp = V__spec_to_query(products[i], include_price=False)
        sp['price'] = f'0-{ceiling - running:.0f}'
        r = V__call_api('find_product', sp)
        found = V__bz_dedupe_by_pid(r.get('result') or [])
        if not found:
            continue
        kw_fill = products[i].get('keywords') or ctx.query
        ranked = sorted(found, key=lambda p: (-V__heuristic_score(p, kw_fill), float(p.get('price', 0) or 0)))
        for candidate in ranked[:20]:
            trial_pools = [list(pool) for pool in pools]
            cand_pid = str(candidate.get('product_id', '') or '')
            trial_pools[i] = [candidate] + [p for p in ranked if str(p.get('product_id', '') or '') != cand_pid]
            if not all(trial_pools):
                continue
            trial_leaders = [pool[0] for pool in trial_pools]
            pids = [str(p.get('product_id', '') or '') for p in trial_leaders]
            if len(set(pids)) != len(pids):
                continue
            prices = [float(p.get('price', 0) or 0) for p in trial_leaders]
            calc = V__bz_compute_voucher_math(prices, voucher)
            if not (calc['applied'] and calc['within_budget']):
                continue
            V__bz_finalize_voucher_pick(ctx, leaders=trial_leaders, pids=pids, pools=trial_pools, products=products, voucher=voucher, calc_total=calc['total'], fb=f"Adjusted selections to meet voucher math. Prices: {prices}. total_before={calc['total']:.2f}, discount={calc['discount']:.2f}, total_after={calc['total_after']:.2f}. Products: {pids}.")
            return
    if all(pools):
        leaders = [pool[0] for pool in pools]
        pids = [str(p.get('product_id', '') or '') for p in leaders]
        prices = [float(p.get('price', 0) or 0) for p in leaders]
        calc = V__bz_compute_voucher_math(prices, voucher)
        if len(set(pids)) == len(pids) and calc['applied'] and calc['within_budget']:
            V__bz_finalize_voucher_pick(ctx, leaders=leaders, pids=pids, pools=pools, products=products, voucher=voucher, calc_total=calc['total'], fb=f"Fallback leaders satisfy voucher math. Prices: {prices}. total_before={calc['total']:.2f}, discount={calc['discount']:.2f}, total_after={calc['total_after']:.2f}. Products: {pids}.")
            return
    V__pipe_finalize(ctx, [V_SENTINEL_PID], 'failure', think=f"Could not find products that both trigger the voucher threshold and stay within budget={voucher.get('budget')}.")

def V__bz_alt_slug(spec: dict, max_words: int=10) -> str | None:
    text = str(spec.get('query') or '').strip()
    if not text:
        return None
    stop = {'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'looking', 'find', 'want', 'need', 'get', 'buy', 'and', 'in', 'is', 'at', 'by', 'of', 'to', 'or', 'on'}
    words = [w for w in re.findall('[a-z0-9]+', text.lower()) if len(w) > 1 and w not in stop]
    if not words:
        return None
    slug = ' '.join(words[:max_words])
    kw = (spec.get('keywords') or '').strip()
    if not kw:
        return slug
    kw_toks = set(re.findall('[a-z0-9]+', kw.lower()))
    sl_toks = set(re.findall('[a-z0-9]+', slug.lower()))
    if kw_toks and sl_toks and (not sl_toks - kw_toks):
        return None
    return slug

def V__bz_try_blank_scan(ctx, specs: list[dict], voucher: dict) -> bool:
    kind = voucher.get('discount_type', 'percentage')
    value = float(voucher.get('discount_value', 0) or 0)
    cap = float(voucher.get('cap', 0) or 0)
    gate = float(voucher.get('threshold', 0) or 0)
    budget = float(voucher.get('budget', 0) or 0)
    allowed = V__voucher_ceiling(voucher)
    if allowed is None or value <= 0:
        return False
    max_items: list[dict | None] = []
    scan_payloads: list = []
    for spec in specs:
        sp = V__spec_to_query(spec, include_price=False)
        sp['price'] = f'1-{allowed:.0f}'
        sp['sort'] = 'pricedesc'
        r = V__call_api('find_product', sp)
        scan_payloads.append(r)
        found = r.get('result') or []
        max_items.append(found[0] if found else None)
    if any((x is None for x in max_items)):
        return False
    order_idx = sorted(range(len(max_items)), key=lambda i: float((max_items[i] or {}).get('price', 0) or 0))
    prices_probe = [float((max_items[i] or {}).get('price', 0) or 0) for i in order_idx]
    above = order_idx[-1] if gate > 0 and prices_probe and (prices_probe[-1] >= gate) else None
    if above is not None:
        order = [above] + [i for i in order_idx if i != above]
    else:
        order = order_idx
    pid_map: dict[int, str] = {}
    reason_map: dict[int, str] = {}
    picked_price_map: dict[int, float] = {}
    leader_map: dict[int, dict] = {}
    pool_map: dict[int, list] = {}
    spent = 0.0
    aux_tools: list = []
    for i in order:
        spec = specs[i]
        remaining = allowed - spent
        if remaining <= 0:
            return False
        sp = V__spec_to_query(spec, include_price=False)
        price_band = f'{min(budget, remaining):.0f}-{remaining:.0f}' if i == above and remaining >= budget else f'1-{remaining:.0f}'
        sp['price'] = price_band
        r = V__call_api('find_product', sp)
        aux_tools.append(r)
        found = r.get('result') or []
        if not found:
            return False
        pool = V__bz_dedupe_by_pid(found)
        pids_found = [str(p.get('product_id', '') or '') for p in pool if p.get('product_id')]
        details = V__load_details(pids_found)
        picked = V__elect_best(spec.get('query') or ctx.query, pool, details, only_product_type=bool(spec.get('only_product_type', False)))
        if picked is None:
            picked = pool[0]
        if picked:
            pscore = float(picked.get('_llm_relevance_score', 0) or 0)
        else:
            pscore = 0.0
        if pscore < V__VOUCHER_REFINE_BELOW:
            kw = spec.get('keywords', '') or ''
            words = kw.split()
            if len(words) >= 3:
                ss = dict(spec)
                ss['keywords'] = ' '.join(words[:2])
                ss['only_product_type'] = False
                ssp = V__spec_to_query(ss, include_price=False)
                ssp['price'] = price_band
                sr = V__call_api('find_product', ssp)
                aux_tools.append(sr)
                pool = V__bz_dedupe_by_pid(pool + (sr.get('result') or []))
                det2 = V__load_details([str(p.get('product_id', '') or '') for p in pool if p.get('product_id')])
                re_pick = V__elect_best(spec.get('query') or ctx.query, pool, det2, only_product_type=bool(spec.get('only_product_type', False)))
                if re_pick is not None:
                    new_s = float(re_pick.get('_llm_relevance_score', 0) or 0)
                    if new_s > pscore:
                        picked, pscore = (re_pick, new_s)
        if pscore < V__VOUCHER_REFINE_BELOW:
            alt = V__bz_alt_slug(spec)
            if alt:
                alt_spec = dict(spec)
                alt_spec['keywords'] = alt
                alt_spec['only_product_type'] = False
                alt_sp = V__spec_to_query(alt_spec, include_price=False)
                alt_sp['price'] = price_band
                ar = V__call_api('find_product', alt_sp)
                aux_tools.append(ar)
                pool = V__bz_dedupe_by_pid(pool + (ar.get('result') or []))
                det3 = V__load_details([str(p.get('product_id', '') or '') for p in pool if p.get('product_id')])
                re_pick = V__elect_best(spec.get('query') or ctx.query, pool, det3, only_product_type=bool(spec.get('only_product_type', False)))
                if re_pick is not None:
                    new_s = float(re_pick.get('_llm_relevance_score', 0) or 0)
                    if new_s > pscore:
                        picked, pscore = (re_pick, new_s)
        if not picked:
            return False
        leader_map[i] = picked
        pool_map[i] = list(pool)
        pid_map[i] = str(picked['product_id'])
        reason_map[i] = picked.get('_llm_reason', '')
        picked_price = float(picked.get('price', 0) or 0)
        picked_price_map[i] = picked_price
        spent = spent + picked_price
    pids = [pid_map[i] for i in range(len(specs)) if i in pid_map]
    if len(pids) != len(specs):
        return False
    prices_ordered = [picked_price_map[i] for i in range(len(specs))]
    calc = V__bz_compute_voucher_math(prices_ordered, voucher)
    if not (calc['applied'] and calc['within_budget']):
        return False
    enriched = V__enrich_listings([{'product_id': pid_map.get(i, '')} for i in range(len(specs))])
    for i, row in enumerate(enriched):
        row['llm_reason'] = reason_map.get(i, '')
    ctxv = {'budget': budget, 'discount_type': kind, 'discount_value': value, 'cap': cap, 'threshold': gate}
    if kind == 'fixed':
        disc_desc = f'fixed {value}'
    else:
        disc_desc = f'{value}%' + (f' capped at {cap}' if cap > 0 else '')
    think_scan = V__narrate_step(ctx.query, {'budget_constraint': ctxv, 'max_allowed_total': allowed, 'candidates_per_product': [{'keywords': specs[i].get('keywords', ''), 'results_found': len(scan_payloads[i].get('result') or []) if i < len(scan_payloads) else 0, 'top_product': {'product_id': str((max_items[i] or {}).get('product_id', '')), 'title': (max_items[i] or {}).get('title', ''), 'price': (max_items[i] or {}).get('price')} if max_items[i] else None} for i in range(len(specs))]}, fallback=f'Voucher null-price scan: {len(specs)} specs. Budget={budget}, discount={disc_desc}, allowed_total={allowed:.2f}.')
    V__pipe_append_step(ctx, think_scan, scan_payloads + aux_tools)
    ok_ctx: dict = {'selected_products': enriched, 'total_spent': calc['total_after'], 'total_before_discount': calc['total'], 'allowed_total': allowed, 'budget_constraint': ctxv}
    if len(specs) == len(enriched):
        ok_ctx['constraint_checks'] = [V__verify_pick(title=e.get('title', ''), price=e.get('price'), parsed_spec=s or {}) for s, e in zip(specs, enriched)]
    _ns_leaders = [leader_map.get(i) for i in range(len(specs))]
    _ns_pools = [pool_map.get(i, []) for i in range(len(specs))]
    prefer_multi = V__clause_compare_multi(_ns_leaders, _ns_pools, list(specs), ctx.query)
    think_ok = V__narrate_step(ctx.query, ok_ctx, fallback=f"Selected {len(pids)} products. total_before={calc['total']:.2f}, discount={calc['discount']:.2f}, total_after={calc['total_after']:.2f}, budget={budget:.2f}. Products: {pids}.{prefer_multi}")
    V__pipe_finalize(ctx, pids, 'success', think=(think_ok or '') + (prefer_multi if prefer_multi not in (think_ok or '') else ''))
    return True

def V__pipe_run_voucher(ctx, params: dict) -> None:
    products = params.get('products', [])
    n_specs = len(products)
    if not products:
        V__pipe_finalize(ctx, [V_SENTINEL_PID], 'failure', think='No product specs found in voucher query.')
        return
    voucher = V__norm_voucher(params.get('voucher'))
    allowed_total = V__voucher_ceiling(voucher)
    if not allowed_total or allowed_total <= 0:
        V__pipe_finalize(ctx, [V_SENTINEL_PID], 'failure', think='Could not calculate allowed total from voucher parameters.')
        return
    null_all = bool(products) and all((not p.get('price_range') and (not p.get('service')) for p in products))
    if null_all and len(ctx.steps) <= 1:
        _tC14 = V__bz_try_blank_scan(ctx, products, voucher)
        if _tC14:
            return
    if allowed_total > 0:
        voucher_ceiling_int = int(allowed_total)
    else:
        voucher_ceiling_int = None
    kw_list = [p.get('keywords', '') for p in products]
    if n_specs <= 2:
        default_pages, sort_variants = (3, [None, 'pricedesc', 'priceasc'])
    elif n_specs == 3:
        default_pages, sort_variants = (3, [None, 'pricedesc'])
    else:
        default_pages, sort_variants = (3, [None])
    pools, tool_trace = V__bz_voucher_gather_pools(products, voucher_ceiling_int, default_pages, sort_variants)
    if tool_trace:
        top_cands = [{'keywords': kw_list[i] if i < len(kw_list) else '', 'results_found': len(pools[i]) if i < len(pools) else 0, 'top_product': {'product_id': str(pools[i][0].get('product_id', '')), 'title': pools[i][0].get('title', ''), 'price': pools[i][0].get('price')} if i < len(pools) and pools[i] else None} for i in range(n_specs)]
        think_pools = V__narrate_step(ctx.query, {'budget_constraint': voucher, 'max_allowed_total': allowed_total, 'candidates_per_product': top_cands}, fallback=f"Voucher task: {n_specs} product(s). Budget={voucher.get('budget')}, threshold={voucher.get('threshold')}, discount={voucher.get('discount_type')} {voucher.get('discount_value')}, max allowed total: {allowed_total}.")
        V__pipe_append_step(ctx, think_pools, tool_trace)
    _tC15 = V__bz_try_grid_pick(ctx, pools, products, voucher)
    if _tC15:
        return
    ok, pools = V__bz_try_direct(ctx, pools, products, voucher)
    if ok:
        return
    _tC16 = V__bz_try_swap(ctx, pools, products, voucher)
    if _tC16:
        return
    V__bz_try_fill(ctx, pools, products, voucher)

def V_agent_main(problem_data: dict) -> list[dict]:
    import random
    time.sleep(random.uniform(1, 10))
    ctx = V__PipeCtx()
    _rR241 = V_run(ctx, problem_data)
    return _rR241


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

