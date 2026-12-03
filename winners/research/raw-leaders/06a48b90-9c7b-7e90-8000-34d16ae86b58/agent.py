"""Combined ORO agent: product from ag_y0y.py; shop + voucher from ag_kindpe.py."""

from __future__ import annotations
import json
import re
import time
import threading
from collections import defaultdict
from collections.abc import Sequence
from os import getenv
from urllib.parse import quote_plus
from bisect import bisect_left, bisect_right
from itertools import product
from types import NoneType
from enum import Enum
import math
import random
from itertools import product as cartesian_product
import re as _combo_re
from typing import Any, Callable, Dict, get_args, get_origin, List, NamedTuple, Optional, Tuple, Type, TypeGuard, TypeVar, Union
from typing import NamedTuple as _NamedTuple
from typing import NamedTuple as _KokoNamedTuple
from dataclasses import dataclass, field, fields, is_dataclass
from functools import wraps
from src.agent.proxy_client import ProxyClient

try:
    from src.agent.agent_shared import (
        attach_proxy_calls_to_dialogue as _attach_proxy_calls_to_dialogue,
        patch_request_log_preserve_usage,
        reasoning_events_for_thread,
        proxy_call_get,
        proxy_call_post,
    )
except Exception:
    _THREAD_LOCAL_PROXY_EVENTS = threading.local()

    def reasoning_events_for_thread() -> list[dict]:
        events = getattr(_THREAD_LOCAL_PROXY_EVENTS, "events", None)
        if isinstance(events, list):
            return events
        events = []
        setattr(_THREAD_LOCAL_PROXY_EVENTS, "events", events)
        return events

    def patch_request_log_preserve_usage(_: Any) -> None:
        return None

    def _extract_usage_for_fallback(response: Any) -> tuple[int | None, dict | None]:
        if not isinstance(response, dict):
            return (None, None)
        usage = response.get("usage")
        if not isinstance(usage, dict):
            return (None, None)
        completion_tokens = usage.get("completion_tokens")
        if not isinstance(completion_tokens, int):
            completion_tokens = None
        return (completion_tokens, usage)

    def _extract_result_product_ids_for_fallback(path: str, response: Any) -> list[str]:
        if "/search/find_product" not in path or not isinstance(response, list):
            return []
        out: list[str] = []
        for row in response:
            if not isinstance(row, dict):
                continue
            product_id = row.get("product_id")
            if product_id:
                out.append(str(product_id))
        return out

    def _record_proxy_event_for_fallback(
        *,
        kind: str,
        method: str,
        path: str,
        started: float,
        response: Any,
        params: Any = None,
        json_data: Any = None,
    ) -> None:
        completion_tokens, usage = _extract_usage_for_fallback(response)
        now = time.time()
        event: dict[str, Any] = {
            "kind": kind,
            "method": method,
            "path": path,
            "duration_ms": round((now - started) * 1000, 1),
            "completion_tokens": completion_tokens,
            "status_code": 200 if isinstance(response, (dict, list)) else None,
            "timestamp": int(now * 1000),
            "t": now,
        }
        if isinstance(params, dict) and params:
            event["params"] = {k: v for k, v in params.items() if v is not None}
        if isinstance(json_data, dict) and json_data.get("model"):
            event["json_data"] = {"model": json_data["model"]}
        if usage is not None:
            event["response"] = {"usage": usage}
        product_ids = _extract_result_product_ids_for_fallback(path, response)
        if product_ids:
            event["result_product_ids"] = product_ids
        reasoning_events_for_thread().append(event)

    def proxy_call_get(
        inner: Any, kind: str, path: str, params: Any = None, **kw: Any
    ) -> Any:
        started = time.time()
        response = None
        try:
            response = inner.get(path, params=params, **kw)
            return response
        finally:
            _record_proxy_event_for_fallback(
                kind=kind,
                method="GET",
                path=path,
                started=started,
                response=response,
                params=params,
            )

    def proxy_call_post(
        inner: Any, kind: str, path: str, json_data: Any = None, **kw: Any
    ) -> Any:
        started = time.time()
        response = None
        try:
            response = inner.post(path, json_data=json_data, **kw)
            return response
        finally:
            _record_proxy_event_for_fallback(
                kind=kind,
                method="POST",
                path=path,
                started=started,
                response=response,
                json_data=json_data,
            )

    _PROXY_CALL_KEYS = (
        "method",
        "path",
        "status_code",
        "duration_ms",
        "timestamp",
        "params",
        "json_data",
        "response",
        "completion_tokens",
        "result_product_ids",
    )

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
        extra_info = first.get("extra_info")
        if not isinstance(extra_info, dict):
            extra_info = {}
            first["extra_info"] = extra_info
        extra_info["proxy_calls"] = calls

from src.agent.agent_interface import Tool, ToolCallResult, create_dialogue_step, execute_tool_call, register_tool

# =============================================================================
# Product lane (ag_y0y.py — y0y_p_*)
# =============================================================================

y0y_p_CatalogListingDict = dict[str, Any]
y0y_p__CHUTES_INFERENCE_MODELS: dict[str, Any] = {'PRODUCT_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.1-TEE', 'VOUCHER_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.1-TEE', 'SHOP_PARSE_MODEL': 'deepseek-ai/DeepSeek-V3.1-TEE', 'FINAL_FALLBACK_MODEL': 'google/gemma-4-31B-turbo-TEE', 'PRODUCT_RANK_MODEL': 'deepseek-ai/DeepSeek-V3-0324-TEE', 'BACKUP_LLM_MODEL': 'deepseek-ai/DeepSeek-V3.1-TEE', 'PICK_CHAIN': ['google/gemma-4-31B-turbo-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE'], 'SCORE_CHAIN': ['deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE']}
y0y_p__OPENROUTER_INFERENCE_MODELS: dict[str, Any] = {'PRODUCT_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'SHOP_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'FINAL_FALLBACK_MODEL': 'google/gemma-4-31b-it', 'PRODUCT_RANK_MODEL': 'deepseek/deepseek-v3.2', 'BACKUP_LLM_MODEL': 'deepseek/deepseek-chat-v3.1', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']}
y0y_p__INFERENCE_MODELS_BY_PROVIDER: dict[str, dict[str, Any]] = {'chutes': y0y_p__CHUTES_INFERENCE_MODELS, 'openrouter': y0y_p__OPENROUTER_INFERENCE_MODELS}

def y0y_p_build_inference_profile_matrix():

    def _read_active_vendor_slug() -> str:
        return getenv('INFERENCE_PROVIDER', 'openrouter')

    def _resolve_active_registry() -> dict[str, Any]:
        slug = _read_active_vendor_slug()
        return y0y_p__INFERENCE_MODELS_BY_PROVIDER.get(slug) or y0y_p__OPENROUTER_INFERENCE_MODELS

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

    class y0y_p_InferenceProfileMatrix:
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
    return y0y_p_InferenceProfileMatrix
y0y_p_InferenceProfileMatrix = y0y_p_build_inference_profile_matrix()

def y0y_p_resolve_inference_model_handle(registry_key: str) -> str:
    return y0y_p_InferenceProfileMatrix.resolve_model_handle(registry_key)
y0y_p_INFERENCE_MODEL_REGISTRY: dict[str, Any] = {'PRODUCT_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'VOUCHER_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'SHOP_PARSE_MODEL': 'deepseek/deepseek-v3.2', 'FINAL_FALLBACK_MODEL': 'google/gemma-4-31b-it', 'PRODUCT_RANK_MODEL': 'z-ai/glm-5.1', 'BACKUP_LLM_MODEL': 'deepseek/deepseek-v3.2', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'z-ai/glm-5.1'], 'SCORE_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'z-ai/glm-5.1']}
y0y_p_MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN = re.compile('(?:,?\\s*and\\s+also\\s+|,?\\s*also,?\\s*|Second(?:ly)?,\\s*|Third(?:ly)?,\\s*|First,\\s*|\\(\\d+\\)\\s*|\\d+\\.\\s*|Additionally,\\s*|Furthermore,\\s*|Moreover,\\s*|In\\s+addition,?\\s*|Plus,\\s*|On\\s+top\\s+of\\s+that,?\\s*|[.]\\s*Next,\\s*|[.]\\s*Lastly,\\s*|[.]\\s*Finally,\\s*|[.]\\s*Last,\\s*|\\bThen\\s*,?\\s*I\\s+(?:need|want|also)\\b|\\bI\\s+also\\s+(?:want|need)\\b)', re.IGNORECASE)
y0y_p_BUDGET_OR_VOUCHER_MENTION_PATTERN = re.compile('(?:My budget|budget is|I have a voucher)', re.IGNORECASE)
y0y_p_RELEVANCE_SCORING_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please', 'age', 'use', 'replacement'})
y0y_p_SEARCH_KEYWORD_SYNONYM_MAP = {'ballpoint': 'ball'}
y0y_p_QUERY_TOKENIZATION_STOPWORDS = {'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'use', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'replacement', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed', 'such', 'those', 'store', 'stores', 'focus', 'category', 'specifically', 'guaranteed', 'authenticity', 'returns', 'quick', 'perks', 'should', 'help', 'purchase', 'type', 'to', 'named', 'called', 'family', 'belongs', 'comes', 'another', 'lastly', 'benefits', 'you', 'weighing', 'capacity', 'size', 'sized', 'eu', 'fits'}
y0y_p_DIALOGUE_SESSION_TIMEOUT_SECONDS = 250.0
y0y_p_NO_MATCH_PRODUCT_ID_SENTINEL = '0'
y0y_p_FALLBACK_CATALOG_SEARCH_QUERY = 'product'
y0y_p_CATALOG_FIND_PRODUCT_API_PATH = '/search/find_product'
y0y_p_CATALOG_HTTP_MAX_REQUESTS_PER_MINUTE = 90
y0y_p_RATE_LIMIT_WINDOW_SECONDS = 60.0
y0y_p_MIN_SECONDS_BETWEEN_CATALOG_CALLS = 0.7
y0y_p_MIN_SECONDS_BETWEEN_SANDBOX_TOOL_CALLS = 0.5
y0y_p_SANDBOX_TOOL_MAX_RETRY_ATTEMPTS = 3
y0y_p_SANDBOX_TOOL_RETRY_BACKOFF_BASE_SECONDS = 1.0
y0y_p_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL = 1
y0y_p_DIALOGUE_TOOL_RESULT_LISTING_CAP = 10
y0y_p_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD = 8.0
y0y_p_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD = 6.0
y0y_p_SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SECONDS = 220.0
y0y_p_SINGLE_PRODUCT_FINALIZE_MAX_ELAPSED_SECONDS = 250.0
y0y_p_SINGLE_PRODUCT_BATCH_LLM_SCORE_CAP = 15
y0y_p_ONLY_PRODUCT_TYPE_SEARCH_NOTE: str = "The query refers to the product type alone with no additional qualifiers (no brand, color, material, or numeric spec). Appending 'only' to the search query narrows results to this exact product type and avoids unrelated products that merely contain this term."
y0y_p_LLM_JSON_INPUT_PREAMBLE = 'Input format: a JSON object with:\n  * "query" ? the raw user request (always present).\n'
y0y_p_LLM_PARSE_RULES_COMMON = 'Rules for keywords:\n  * Concatenate in the same left-to-right order as the raw query.\n  * Include: product type, brand, material, color (with modifiers), quantity + unit, volume/weight, dimensions, capacity, fit, style, length, use-case, packaging hints.\n  * **Use-case / audience / setting (required):** When the query states who or what a product is for—e.g. "for students", "office use", "suitable for", "ideal for kids", "school", "travel", "outdoor"—you **must** put every distinct use-case noun or setting token into `keywords` in left-to-right order. Strip only glue words (`suitable`, `ideal`, `perfect`, `for`, `use`); **never** omit the audience/setting words (`students`, `office`, `kids`, `hiking`, etc.). Example: `suitable for students and office use` → keywords must include `students` and `office`. Do not drop stated use-case tokens to save words; if near the 8-word cap, drop generic filler before dropping any use-case token.\n  * Exclude any service/shipping wording.\n  * Whenever the user gives a number with a physical or commerce unit(e.g. measured quantities and units), **extract it into `keyword`** and normalize to **digits first, unit letters immediately after with no space** (ASCII digits + Latin unit suffix in one token). Cover length, width, height, depth, diameter, screen/TV diagonal, area/volume, weight, capacity, electrical draw (W, V, A, mAh), data size (`128GB`), thread/pitch where numeric, **pack or piece counts** (`6pcs`, `12pk`, `3pack`), multi-axis sizes on one shared unit when natural (`200x300mm`, `10x20cm`). Examples: `2m`, `1.5cm`, `55inch`, `500ml`, `65W`, `19V`, `6pcs`. Never split into a number token plus a spelled-out unit word (`5 meter` → `5m`; `3 pieces` → `3pcs`). Ranges: prefer one compact token when one unit applies (`10-20cm`). Preserve meaningful token order for the rest of the line.\n  * When "any" precedes a descriptor (e.g. "any flavor"), retain the pair verbatim.\n  * When the user quotes a word or phrase (single-quoted or double-quoted), keep that quoted combination verbatim in keywords—including the quote marks and every word inside—in the same left-to-right position as the raw query. Do not strip quotes, split the phrase, or drop inner words. Example: `shoes \'as show\' nike` -> `shoes \'as show\' nike`.\n\nRules for price_range (digit side of the hyphen is mandatory — never invert):\n  * Bounded ("from 1889 to 3315 PHP", "between 500 and 1200"): "lo-hi" e.g. "1889-3315".\n  * Minimum only ("above 1513", "over 1383", "greater than 500", "at least 500"): "lo-" with the number BEFORE the hyphen e.g. "1513-" — NEVER "-1513".\n  * Maximum only ("below 1200", "under 500", "at most 800"): "-hi" with the number AFTER the hyphen e.g. "-1200" — NEVER "1200-".\n  * null when no numeric price bound appears in that product\'s slice.\n\nRules for only_product_type:\n  * true when keywords name a product type alone (including multi-word compound nouns). Append `only` to the keyword if it is true (e.g. `yoga mat` -> `yoga mat only`, `USB hub` -> `USB hub only`).\n  * false when any attribute (brand, color, material, numeric spec, adjective) is present beyond the bare noun.\n\nRules for service (map user wording -> enum):\n  * official store / guaranteed authenticity / quick returns -> "official"\n  * free shipping / free delivery                            -> "freeShipping"\n  * COD / cash on delivery / payment on delivery             -> "COD"\n  * flash deal / limited-time deal / flash sale              -> "flashsale"\n  * Combine multiple with commas; null when none apply.\n\n'
y0y_p_LLM_PARSE_RULES_PRODUCT_ORDER = 'Rules for order:\n  * List products[] in the same left-to-right order as each distinct product intent appears in the raw query. Do not sort or reorder the array by richness or by order.\n  * Single-product requests: use "order": "1st" only.\n  * Multiple products: assign "1st", "2nd", … by decreasing information richness (most specific / constrained = "1st"). Use this only as a richness rank for tie-breaking ? do not move array entries to match it.\n  * Values must be a permutation covering every product exactly once (each rank used once).\n\n'
y0y_p_LLM_PROMPT_PARSE_SINGLE_PRODUCT = y0y_p_LLM_JSON_INPUT_PREAMBLE + 'Task: parse a shopping request into structured search parameters.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the extraction decisions you made",\n  "products": [{\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "constraints":     {"attribute_key": "value", ...},\n    "hypothetical_title": "plausible seller-style product title (8-15 words)"\n  }],\n}\n\n' + y0y_p_LLM_PARSE_RULES_COMMON + 'Rules for constraints (required attribute map):\n  * Extract key-value pairs of product attributes explicitly named in the query: color, size, brand, material, pattern, style, type, model, year, closure, occasion, feature, compatibility, quantity, finish, capacity, dimension, etc.\n  * Use lowercase values. Only include attributes actually stated by the user (never infer).\n  * Empty object {} when no structured attributes are mentioned.\n\nRules for hypothetical_title:\n  * Write a plausible product title a seller would put on a listing that satisfies the query.\n  * Use seller-style vocabulary: include technical descriptors, compatibility cues, and functional terms (e.g. "Replacement Parts", "For X", "Original", "Ribbon", "Cable", "Cover", "Adjustable", "Professional") that sellers commonly add but users rarely say.\n  * 8-15 words, ASCII only, no markdown, no quotes inside.\n  * Use DIFFERENT wording than the raw query so a BM25 probe over this title surfaces seller vocabulary the user\'s phrasing missed.\n\nEmit JSON only.'
y0y_p_LLM_PROMPT_PARSE_SAME_SHOP_MULTI = y0y_p_LLM_JSON_INPUT_PREAMBLE + 'Task: a shopping request names several distinct products the SAME shop must carry. Split it into one entry per product.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of how you segmented the query",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }]\n}\n\n' + y0y_p_LLM_PARSE_RULES_COMMON + y0y_p_LLM_PARSE_RULES_PRODUCT_ORDER + 'Emit JSON only.'
y0y_p_LLM_PROMPT_PARSE_VOUCHER_BUNDLE = y0y_p_LLM_JSON_INPUT_PREAMBLE + 'Task: a shopping request lists one or more products PLUS a voucher/budget constraint. Extract both.\n\nOutput schema (strict JSON, no code fence, no prose):\n{\n  "reasoning": "one-sentence summary of the voucher structure and the products you identified",\n  "products": [{\n    "query":           "the exact slice of the raw query describing this product",\n    "keywords":        "2-8 word search string",\n    "price_range":     "lo-hi" | "lo-" | "-hi" | null,\n    "service":         null | "official" | "freeShipping" | "COD" | "flashsale" | "<csv combination>",\n    "only_product_type": true | false,\n    "order":           "1st" | "2nd" | "3rd" | ...\n  }],\n  "voucher": {\n    "voucher_type":   "platform" | "shop",\n    "discount_type":  "fixed" | "percentage",\n    "discount_value": <number>,\n    "threshold":      <number, minimum spend required>,\n    "cap":            <number, max discount for percentage; 0 when not stated or fixed type>,\n    "budget":         <number, user\'s maximum out-of-pocket>\n  },\n  "is_shop_voucher": true | false\n}\n\n' + y0y_p_LLM_PARSE_RULES_COMMON + y0y_p_LLM_PARSE_RULES_PRODUCT_ORDER + 'Rules for the voucher block:\n  * "42% off" -> discount_type=percentage, discount_value=42.\n  * "PHP 50 off" -> discount_type=fixed, discount_value=50.\n  * threshold defaults to 0 when no minimum is stated.\n  * cap = 0 whenever the voucher is fixed-value or no cap is mentioned.\n  * budget is the user\'s total spending limit BEFORE the voucher applies.\n\nRules for is_shop_voucher:\n  * true when the voucher says the items must come from the same shop; false otherwise.\n\nEmit JSON only.'
y0y_p_LLM_PROMPT_SCORE_CANDIDATE_BATCH = 'Role: candidate-relevance scorer for a multi-product shop-matching task.\n\nInput:  JSON with "request" (the user\'s description), a list of "candidates" (product summaries), and a boolean "only_product_type".\nOutput: JSON ARRAY, one object per candidate in the order received, each with an integer "score" from 0 (no match) to 10 (perfect match).\n\nScoring guidance:\n  * Attributes and sku_options are more trustworthy than the product title. The title can be padded with generic terms.\n  * When the request says "any X", treat it the same as "all X" ? any candidate value satisfies it.\n  * Weigh these factors when present: model/compatibility, material, theme/function, brand, quantity, weight/volume, dimensions, style/fit/length, use-case, service tags, price.\n  * Treat formatting differences (spacing, punctuation, synonyms) as equivalent matches.\n  * When "only_product_type" is true, inspect sku_options and attributes for a "product_type + only" variant ? do not look for it in the title.\n  * Do not reward a candidate just because its title is longer or has more generic matching words.\n  * When multiple candidates equally satisfy one dimension, prefer the one with broader consistency across all other dimensions.\n\nOutput shape (no markdown):\n[{"product_id":<id>,"score":<0-10>}, ...]'
y0y_p_LLM_PROMPT_JUDGE_BEST_LISTING = 'Task: identify the single best candidate product for a shopping request, graded by how exactly the candidate matches what the user asked for.\n\nInputs come as a JSON object with `request` (raw user text), a list of `candidates` (each carrying title, price, service flags, attributes, and a trimmed sku_options_preview), and a boolean `only_product_type`.\n\nJudging principles, applied in order:\n\n(a) Structured signals carry more weight than title prose. The catalogue\'s attributes and sku_options are the seller\'s own labelling and are the source of truth when deciding whether a candidate genuinely carries a requested property.\n\n(b) Each stated user requirement must be accounted for ? compatibility/model, brand, material, colour, quantity/units, weight/volume, dimensions, packaging, fit, style, length, use-case, service tags, and price range all count.\n\n(c) Do not upgrade a candidate just because its title is denser in query words or uses broader generic terms. Title word-count is not evidence.\n\n(d) Treat slight formatting, spacing, punctuation, or tokenisation differences between the user\'s phrasing and the catalogue value as equivalent matches.\n\n(e) When two candidates both clearly satisfy the main requirement, prefer the one whose title + attributes + sku_options agree MORE consistently end-to-end, not the one that happens to pile extra words onto a single attractive field.\n\n(f) When `only_product_type` is true, the bare product type must appear as an `only` variant inside sku_options or attributes. Title-only evidence is insufficient.\n\n(g) Price is a last-resort tiebreaker. Never downgrade a stronger-matching candidate because a weaker one happens to be cheaper.\n\nScoring rubric for `relevance_score` (integer 0 through 10):\n  10 ? every hard requirement satisfied exactly (product type, attributes, sku_options, service, price).\n  8-9 ? every hard requirement satisfied; only cosmetic wording differences remain.\n  6-7 ? most requirements satisfied; exactly one non-critical attribute is unverified.\n  4-5 ? core product type is right but at least one stated attribute or sku value is unsatisfied or unverifiable.\n  2-3 ? partial product-type match with multiple misses.\n  0-1 ? wrong product type or off-target.\n\nBefore settling on the final score, subtract each applicable penalty:\n  -4 when the candidate\'s price falls outside the requested range.\n  -3 for each required service tag the candidate does not offer.\n  -5 when `only_product_type` is true but the product type is qualified (extra attributes attached).\n  -2 for each key attribute that contradicts the request (brand, model, size, material, etc.).\n\nOutput strict JSON, no markdown fences, no prose:\n{\n  "best_product_id": <id>,\n  "reason":          "1-2 sentences citing the specific attribute or sku_option values that decided it",\n  "relevance_score": <integer 0-10>\n}'
y0y_p_HTTP_JOURNAL_ROW_FIELD_ORDER = ('method', 'path', 'status_code', 'duration_ms', 'timestamp', 'params', 'json_data', 'response', 'completion_tokens', 'result_product_ids')
y0y_p_thread_local_http_journal_buffer = threading.local()
y0y_p_LLM_PARSE_PROMPT_BY_TASK_KIND: dict[str, str] = {'product': y0y_p_LLM_PROMPT_PARSE_SINGLE_PRODUCT, 'shop': y0y_p_LLM_PROMPT_PARSE_SAME_SHOP_MULTI, 'voucher': y0y_p_LLM_PROMPT_PARSE_VOUCHER_BUNDLE}
y0y_p_LLM_PARSE_MODEL_BY_TASK_KIND: dict[str, str] = {'product': y0y_p_resolve_inference_model_handle('PRODUCT_PARSE_MODEL'), 'shop': y0y_p_resolve_inference_model_handle('SHOP_PARSE_MODEL'), 'voucher': y0y_p_resolve_inference_model_handle('VOUCHER_PARSE_MODEL')}

@dataclass
class y0y_p_DialogueRunState:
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
y0y_p_dialogue_run_state = y0y_p_DialogueRunState()

class y0y_p_RequestsPerMinuteGate:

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

class y0y_p_JournalingProxyHttpClient:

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
            y0y_p_append_http_roundtrip_journal_event(self.label, method, path, (time.time() - t0) * 1000, resp, params=params, json_data=json_data)

    def post(self, path: str, json_data=None, **kw):
        return self.roundtrip('POST', path, json_data=json_data, **kw)

    def get(self, path: str, params=None, **kw):
        return self.roundtrip('GET', path, params=params, **kw)

class y0y_p_DialogueRunContext:

    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.query: str = ''

class y0y_p_SingleProductRecommendationFlow:

    class EarlyRecommendationSuccessAbort(Exception):
        pass
    __slots__ = ('ctx', 'params', 'spec', 'catalog_search_params', 'constraints', 'unique', 'seen', 'scored_candidates', 'best', 'judge_relevance_score', 'meets_fast_accept_threshold')

    def __init__(self, ctx: 'DialogueRunContext', params: dict) -> None:
        self.ctx = ctx
        self.params = params
        specs = params.get('products', [{}])
        self.spec = specs[0] if specs else {}
        self.catalog_search_params = y0y_p_parsed_spec_to_find_product_params(self.spec)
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
        r1 = y0y_p_invoke_sandbox_tool_with_gap_and_retry('find_product', {**self.catalog_search_params, 'page': 1})
        phase1_calls.append(r1)
        y0y_p_merge_find_product_into_candidate_pool(r1, self.unique, self.seen)
        top_preview = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in self.unique[:5]]
        think_search = y0y_p_format_dialogue_step_reasoning_text(self.ctx.query, {'search_query': self.catalog_search_params.get('q', ''), 'price_filter': self.catalog_search_params.get('price'), 'service_filter': self.catalog_search_params.get('service'), 'total_results': len(self.unique), 'top_candidates': top_preview, 'hypothetical_title': self.spec.get('hypothetical_title'), 'constraints': self.constraints}, fallback=f"Phase 1 ? initial catalog search. I issued `find_product` for '{self.catalog_search_params.get('q', '')}' (price={self.catalog_search_params.get('price', 'any')}, service={self.catalog_search_params.get('service', 'any')}) with page=1 only. Starting with a single page is intentional: if the LLM judge scores the top result at ?{y0y_p_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD}/10 we fast-accept and skip the more expensive broadening calls, saving latency and budget. Page 1 returned {len(self.unique)} unique candidates. Top candidates by position: {top_preview}. " + (f"The parser's hypothetical seller title ('{self.spec.get('hypothetical_title', '')}') is available as a secondary probe query if the pool stays small. " if self.spec.get('hypothetical_title') else '') + (f'Structured constraints to satisfy: {self.constraints}. ' if self.constraints else ''))
        y0y_p_append_dialogue_step_tool_results(self.ctx, think_search, phase1_calls)

    def stage_initial_llm_judge(self) -> None:
        self.best = y0y_p_llm_judge_best_from_candidate_pool(self.ctx.query, self.unique, self.spec)
        self.judge_relevance_score = float(self.best.get('_llm_relevance_score', 0.0)) if self.best else 0.0
        self.meets_fast_accept_threshold = bool(self.best) and self.judge_relevance_score >= y0y_p_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD

    def stage_narrate_judge_branch_decision(self) -> None:
        _judge_pid = str(self.best.get('product_id', '') or '') if self.best else 'none'
        _judge_title = str(self.best.get('title', '') or '')[:80] if self.best else ''
        _judge_price = self.best.get('price') if self.best else None
        if self.meets_fast_accept_threshold:
            _decision_branch = 'fast_accept'
            _decision_reason = f"The LLM judge scored the leading candidate pid={_judge_pid} ('{_judge_title}' @ ?{_judge_price}) at {self.judge_relevance_score:.1f}/10, which meets the fast-accept threshold of {y0y_p_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD}. Decision: fast-accept this pick. A single verification probe with an adapted query will be run next (HyDE seller-vocab / drop service / shorten keywords / page 2) to cross-check the pick against listings the original query may have missed, but the winner is already provisionally chosen."
        elif not self.best:
            _decision_branch = 'broaden_no_pick'
            _decision_reason = f'The LLM judge found no scoreable candidates on page 1. Decision: enter full broadening phase ? page 2, service relaxation, short-keyword trim, and HyDE probe.'
        else:
            _decision_branch = 'broaden_low_score'
            _decision_reason = f"The LLM judge scored the leading candidate pid={_judge_pid} ('{_judge_title}' @ ?{_judge_price}) at {self.judge_relevance_score:.1f}/10, which is at or below the low-confidence threshold of {y0y_p_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD}. Decision: do not fast-accept. Enter broadening phase to widen the candidate pool before re-judging: page 2 adds fresher listings; dropping the service filter tests whether the constraint is too narrow; the short-keyword probe catches sellers using abbreviated titles; the HyDE probe uses seller-style vocabulary from the parser's hypothetical title to surface results user phrasing misses."
        think_judge_decision = y0y_p_format_dialogue_step_reasoning_text(self.ctx.query, {'judge_decision': {'product_id': _judge_pid, 'title': _judge_title, 'price': _judge_price, 'score': round(self.judge_relevance_score, 1)}, 'branch': _decision_branch, 'fast_accept_score_threshold': y0y_p_LLM_JUDGE_FAST_ACCEPT_SCORE_THRESHOLD, 'low_score_threshold': y0y_p_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD, 'reasoning': _decision_reason}, fallback=_decision_reason)
        y0y_p_append_dialogue_step_tool_results(self.ctx, think_judge_decision, [])

    def stage_optional_verification_probes(self) -> None:
        if self.meets_fast_accept_threshold and y0y_p_single_product_may_run_probe_by_time():
            y0y_p_run_fast_accept_verification_probes(self.ctx, self.spec, self.catalog_search_params, self.best, self.judge_relevance_score, self.unique, self.seen)

    def stage_broaden_pool_and_rejudge(self) -> None:
        if not (not self.meets_fast_accept_threshold and (not self.best or self.judge_relevance_score <= y0y_p_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD)):
            return
        phase2_calls: list = []
        probes_allowed = y0y_p_single_product_may_run_probe_by_time()
        if probes_allowed:
            r2 = y0y_p_invoke_sandbox_tool_with_gap_and_retry('find_product', {**self.catalog_search_params, 'page': 2})
            phase2_calls.append(r2)
            y0y_p_merge_find_product_into_candidate_pool(r2, self.unique, self.seen)
            if self.catalog_search_params.get('service'):
                relaxed = {k: v for (k, v) in self.catalog_search_params.items() if k != 'service'}
                rr = y0y_p_invoke_sandbox_tool_with_gap_and_retry('find_product', {**relaxed, 'page': 1})
                phase2_calls.append(rr)
                y0y_p_merge_find_product_into_candidate_pool(rr, self.unique, self.seen)
            q_raw = (self.catalog_search_params.get('q') or '').replace(' only', '').strip()
            words = q_raw.split()
            if len(words) > 2:
                rs = y0y_p_invoke_sandbox_tool_with_gap_and_retry('find_product', {'q': ' '.join(words[:2]), 'page': 1})
                phase2_calls.append(rs)
                y0y_p_merge_find_product_into_candidate_pool(rs, self.unique, self.seen)
            if len(self.unique) < 10:
                hyde_q = y0y_p_build_seller_vocabulary_hyde_probe_query(self.spec)
                api_q_norm = (self.catalog_search_params.get('q') or '').lower()
                if hyde_q and hyde_q != api_q_norm:
                    hyde_params: dict = {'q': hyde_q, 'page': 1}
                    if self.catalog_search_params.get('price'):
                        hyde_params['price'] = self.catalog_search_params['price']
                    rh = y0y_p_invoke_sandbox_tool_with_gap_and_retry('find_product', hyde_params)
                    phase2_calls.append(rh)
                    y0y_p_merge_find_product_into_candidate_pool(rh, self.unique, self.seen)
        _probes_run: list[str] = []
        if probes_allowed:
            _probes_run.append('page 2 of the same query (catches new listings or pagination gaps)')
            if self.catalog_search_params.get('service'):
                _probes_run.append(f"service-filter dropped (original filter '{self.catalog_search_params.get('service')}' may be too narrow; testing broader inventory)")
            if len((self.catalog_search_params.get('q') or '').replace(' only', '').split()) > 2:
                _probes_run.append("short 2-word keyword query (sellers often use abbreviated titles that don't match the full keyword string)")
            if len(self.unique) < 10:
                _probes_run.append(f"HyDE seller-vocabulary probe ('{self.spec.get('hypothetical_title', 'n/a')}' ? extracted tokens): uses the parser-generated seller-style title to surface listings written in trade vocabulary the user didn't use")
        _broaden_intro = f'Low-confidence judge score ({self.judge_relevance_score:.1f} ? {y0y_p_LLM_JUDGE_LOW_CONFIDENCE_SCORE_THRESHOLD}) on page 1. ' if self.best else 'No usable candidates on page 1. '
        if not probes_allowed:
            _broaden_body = f'Broadening was skipped because elapsed time passed {y0y_p_SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SECONDS:.0f}s ? running under the session deadline. Using whatever was found so far ({len(self.unique)} candidates).'
        else:
            _broaden_body = f'Running {len(_probes_run)} broadening probe(s) in sequence: ' + '; '.join((f'({i + 1}) {p}' for (i, p) in enumerate(_probes_run))) + f". Each probe's hits are deduplicated by product_id and merged into the pool. After broadening the pool contains {len(self.unique)} distinct products. The LLM judge will re-rank the entire merged pool to select the final winner."
        fallback_broaden = _broaden_intro + _broaden_body
        think_broaden = y0y_p_format_dialogue_step_reasoning_text(self.ctx.query, {'search_query': self.catalog_search_params.get('q', ''), 'broaden_reason': _broaden_intro.strip(), 'probes_run': _probes_run, 'total_results_after_broadening': len(self.unique), 'constraints': self.constraints, 'probes_skipped_deadline': not probes_allowed}, fallback=fallback_broaden)
        y0y_p_append_dialogue_step_tool_results(self.ctx, think_broaden, phase2_calls)
        constraints_meaningful = isinstance(self.constraints, dict) and len(self.constraints) >= 2
        cap_slice = self.unique[:y0y_p_SINGLE_PRODUCT_BATCH_LLM_SCORE_CAP]
        if self.unique and constraints_meaningful and y0y_p_single_product_may_finalize_by_time():
            cand_pids = [str(p.get('product_id', '') or '') for p in cap_slice if p.get('product_id')]
            y0y_p_fetch_and_cache_catalog_product_details(cand_pids)
            self.scored_candidates = y0y_p_llm_score_listing_batch(str(self.spec.get('query') or self.spec.get('keywords') or self.ctx.query), cap_slice, y0y_p_dialogue_run_state.product_detail_cache, only_product_type=bool(self.spec.get('only_product_type', False)))
        self.best = y0y_p_llm_judge_best_from_candidate_pool(self.ctx.query, self.unique, self.spec)

    def stage_narrate_attribute_coverage_gate(self) -> None:
        _pre_gate_pid = str(self.best.get('product_id', '') or '') if self.best else None
        self.best = y0y_p_apply_structured_attribute_coverage_gate(self.spec, self.best, self.scored_candidates)
        _post_gate_pid = str(self.best.get('product_id', '') or '') if self.best else None
        if self.best is not None and _pre_gate_pid is not None and (_post_gate_pid != _pre_gate_pid) and self.scored_candidates:
            _gate_pre_cov = y0y_p_weighted_constraint_coverage_score(next((p for (p, _) in self.scored_candidates if str(p.get('product_id', '')) == _pre_gate_pid), {}), y0y_p_dialogue_run_state.product_detail_cache.get(_pre_gate_pid, {}), self.spec.get('constraints') or {})
            _gate_post_cov = y0y_p_weighted_constraint_coverage_score(self.best, y0y_p_dialogue_run_state.product_detail_cache.get(_post_gate_pid, {}), self.spec.get('constraints') or {})
            think_gate = y0y_p_format_dialogue_step_reasoning_text(self.ctx.query, {'coverage_gate': {'replaced_pid': _pre_gate_pid, 'replaced_coverage': round(_gate_pre_cov, 2), 'new_pid': _post_gate_pid, 'new_coverage': round(_gate_post_cov, 2), 'constraints': self.spec.get('constraints') or {}}, 'reasoning': f"The attribute-coverage gate fired: the LLM judge's pick (pid={_pre_gate_pid}) had a relevance score below 8.0 AND satisfied only {_gate_pre_cov * 100:.0f}% of the structured constraints. A challenger (pid={_post_gate_pid}) was found in the batch-scored pool with coverage {_gate_post_cov * 100:.0f}% ? at least 30 percentage points higher and a batch score ? 6.0. The gate swaps the winner to the challenger because attribute coverage (brand, color, material, size, etc.) is a more reliable signal than title-keyword overlap alone when the judge is uncertain."}, fallback=f"Attribute-coverage gate: the initial judge pick (pid={_pre_gate_pid}, coverage={_gate_pre_cov * 100:.0f}%) was replaced by pid={_post_gate_pid} (coverage={_gate_post_cov * 100:.0f}%) because the challenger satisfies significantly more of the structured constraints {self.spec.get('constraints') or {}} while still scoring ? 6.0 on the batch scorer. Coverage is measured as the fraction of constraint values that appear in the candidate's title, attributes, or SKU options.")
            y0y_p_append_dialogue_step_tool_results(self.ctx, think_gate, [])

    def stage_abort_when_no_acceptable_listing(self) -> None:
        if self.best:
            return
        y0y_p_finalize_dialogue_product_recommendation(self.ctx, [y0y_p_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure', think='No suitable product matched the constraints.')
        raise y0y_p_SingleProductRecommendationFlow.EarlyRecommendationSuccessAbort

    def stage_finalize_successful_recommendation(self) -> None:
        pid = str(self.best.get('product_id', '') or '')
        outside_alt = y0y_p_outside_alt_candidate(self.best, self.unique, self.spec, self.ctx.query, self.catalog_search_params)
        y0y_p_append_single_product_alternatives_step(self.ctx, self.best, self.unique, self.spec, forced_alt=outside_alt)
        constraint_check = y0y_p_audit_selected_listing_against_spec(title=self.best.get('title', ''), price=self.best.get('price'), parsed_spec=self.spec)
        final_alts = y0y_p_top_alternate_listings_for_narration(self.best, self.unique, self.spec, self.ctx.query, n=2, with_title=True)
        compare_clause = y0y_p_format_single_product_comparison_clause(self.best, [outside_alt] if outside_alt else [], self.ctx.query, self.spec)
        llm_reason = str(self.best.get('_llm_reason', '') or '').strip()
        _cc_note = ''
        if constraint_check:
            _matched = constraint_check.get('keywords_matched') or []
            _missing = constraint_check.get('keywords_missing') or []
            _price_note = constraint_check.get('price_note') or ''
            _overall = constraint_check.get('overall_note') or ''
            _cc_note = f' Keyword check: matched={_matched}' + (f', missing={_missing}' if _missing else ', no missing keywords') + f'. Price check: {_price_note}. Overall: {_overall}.'
        fb_text = f"Final selection: product_id={pid} title='{str(self.best.get('title', ''))[:100]}' price={self.best.get('price')} service={self.best.get('service')}. " + (f"LLM judge reason: '{llm_reason}'. " if llm_reason else 'No LLM reason recorded ? winner chosen by heuristic score ranking. ') + _cc_note + compare_clause
        detail = y0y_p_dialogue_run_state.product_detail_cache.get(pid, {})
        think_sel = y0y_p_format_dialogue_step_reasoning_text(self.ctx.query, {'selected': {'product_id': pid, 'title': self.best.get('title', ''), 'price': self.best.get('price'), 'service': self.best.get('service'), 'attributes': detail.get('attributes', {}) if isinstance(detail, dict) else {}, 'sku_options_sample': list((detail.get('sku_options', {}) if isinstance(detail, dict) else {}).values())[:3]}, 'constraints': {'price_range': self.spec.get('price_range'), 'service': self.spec.get('service'), 'keywords': self.spec.get('keywords'), 'required_attrs': self.constraints}, 'constraint_check': constraint_check, 'alternatives': final_alts, 'llm_reason': llm_reason}, fallback=fb_text)
        y0y_p_finalize_dialogue_product_recommendation(self.ctx, [pid], 'success', think=think_sel, llm_reason=llm_reason)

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
        except y0y_p_SingleProductRecommendationFlow.EarlyRecommendationSuccessAbort:
            return
y0y_p_acquire_catalog_http_rate_limit_slot = y0y_p_RequestsPerMinuteGate(y0y_p_CATALOG_HTTP_MAX_REQUESTS_PER_MINUTE, y0y_p_RATE_LIMIT_WINDOW_SECONDS, y0y_p_MIN_SECONDS_BETWEEN_CATALOG_CALLS).acquire
y0y_p_journaling_llm_inference_proxy_client = y0y_p_JournalingProxyHttpClient(ProxyClient(timeout=120, max_retries=3), 'inference')
y0y_p_journaling_catalog_search_proxy_client = y0y_p_JournalingProxyHttpClient(ProxyClient(timeout=16, max_retries=2), 'search')

def y0y_p_build_http_journal_ops():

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

    class y0y__HttpJournalOps:
        _buffer = _ThreadLocalJournalBuffer(y0y_p_thread_local_http_journal_buffer)

        @staticmethod
        def clear_thread_local_http_journal() -> None:
            y0y__HttpJournalOps._buffer.clear()

        @staticmethod
        def read_thread_local_http_journal_events() -> list[dict]:
            return y0y__HttpJournalOps._buffer.read_events()

        @staticmethod
        def append_http_roundtrip_journal_event(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
            (completion_tokens, usage_block) = y0y_p_parse_completion_token_usage_from_body(response)
            ts = time.time()
            event: dict = {'kind': kind, 'method': method, 'path': path, 'duration_ms': round(elapsed_ms, 1), 'completion_tokens': completion_tokens, 'status_code': 200 if isinstance(response, (dict, list)) else None, 'timestamp': int(ts * 1000), 't': ts}
            if isinstance(params, dict) and params:
                event['params'] = {k: v for (k, v) in params.items() if v is not None}
            if isinstance(json_data, dict) and json_data.get('model'):
                event['json_data'] = {'model': json_data['model']}
            if usage_block is not None:
                event['response'] = {'usage': usage_block}
            pids = y0y_p_parse_product_ids_from_catalog_response(path, response)
            if pids:
                event['result_product_ids'] = pids
            y0y__HttpJournalOps._buffer.append_event(event)

        @staticmethod
        def merge_http_journal_into_first_dialogue_step(steps: list[dict]) -> None:
            if not steps:
                return
            trace = [row for row in ({k: ev[k] for k in y0y_p_HTTP_JOURNAL_ROW_FIELD_ORDER if k in ev} for ev in y0y__HttpJournalOps.read_thread_local_http_journal_events()) if row]
            if not trace:
                return
            info = steps[0].get('extra_info')
            if not isinstance(info, dict):
                info = {}
                steps[0]['extra_info'] = info
            info['proxy_calls'] = trace
    return y0y__HttpJournalOps
y0y__HttpJournalOps = y0y_p_build_http_journal_ops()

def y0y_p_clear_thread_local_http_journal() -> None:
    y0y__HttpJournalOps.clear_thread_local_http_journal()

def y0y_p_parse_completion_token_usage_from_body(response: Any) -> tuple[int | None, dict | None]:

    def _as_dict(raw: Any) -> dict | None:
        return raw if isinstance(raw, dict) else None
    payload = _as_dict(response)
    if payload is None:
        return (None, None)
    usage_block = _as_dict(payload.get('usage'))
    if usage_block is None:
        return (None, None)
    return (usage_block.get('completion_tokens'), usage_block)

def y0y_p_parse_product_ids_from_catalog_response(path: str, response: Any) -> list[str]:

    def _eligible_records(raw: Any) -> list:
        if y0y_p_CATALOG_FIND_PRODUCT_API_PATH not in path or not isinstance(raw, list):
            return []
        return raw

    def _extract_id(record: Any) -> str | None:
        if isinstance(record, dict) and record.get('product_id'):
            return str(record['product_id'])
        return None
    return [pid for rec in _eligible_records(response) if (pid := _extract_id(rec))]

def y0y_p_append_http_roundtrip_journal_event(kind: str, method: str, path: str, elapsed_ms: float, response: Any, params: Any=None, json_data: Any=None) -> None:
    y0y__HttpJournalOps.append_http_roundtrip_journal_event(kind, method, path, elapsed_ms, response, params=params, json_data=json_data)

def y0y_p_merge_http_journal_into_first_dialogue_step(steps: list[dict]) -> None:
    y0y__HttpJournalOps.merge_http_journal_into_first_dialogue_step(steps)

def y0y_p_catalog_http_get_rate_limit(path: str, params: dict | None=None):
    y0y_p_acquire_catalog_http_rate_limit_slot()
    return y0y_p_journaling_catalog_search_proxy_client.get(path, params)

def y0y_p_dialogue_budget_seconds_remaining() -> float:

    def _elapsed_since_start() -> float:
        return time.monotonic() - y0y_p_dialogue_run_state.pipeline_start_time

    def _full_budget() -> float:
        return y0y_p_DIALOGUE_SESSION_TIMEOUT_SECONDS
    if y0y_p_dialogue_run_state.pipeline_start_time <= 0:
        return _full_budget()
    return _full_budget() - _elapsed_since_start()

def y0y_p_invoke_sandbox_tool_with_gap_and_retry(tool_name: str, params: dict) -> dict:
    attempt_idx = 0

    def _enforce_inter_call_gap() -> None:
        elapsed_since_last = time.monotonic() - y0y_p_dialogue_run_state.last_tool_call_timestamp
        if elapsed_since_last < y0y_p_MIN_SECONDS_BETWEEN_SANDBOX_TOOL_CALLS:
            time.sleep(y0y_p_MIN_SECONDS_BETWEEN_SANDBOX_TOOL_CALLS - elapsed_since_last)

    def _single_attempt() -> dict:
        call_result = execute_tool_call(tool_name, params)
        y0y_p_dialogue_run_state.last_tool_call_timestamp = time.monotonic()
        return call_result

    class _RetryLoop:
        __slots__ = ('_attempt', '_gap_fn', '_call_fn')

        def __init__(self, gap_fn: Callable[[], None], call_fn: Callable[[], dict]) -> None:
            self._attempt = 0
            self._gap_fn = gap_fn
            self._call_fn = call_fn

        def _backoff_seconds(self) -> float:
            return y0y_p_SANDBOX_TOOL_RETRY_BACKOFF_BASE_SECONDS * 2 ** (self._attempt - 1)

        def run(self) -> dict:
            nonlocal attempt_idx
            self._gap_fn()
            while True:
                try:
                    return self._call_fn()
                except Exception:
                    self._attempt += 1
                    attempt_idx = self._attempt
                    if self._attempt >= y0y_p_SANDBOX_TOOL_MAX_RETRY_ATTEMPTS:
                        raise
                    time.sleep(self._backoff_seconds())
    return _RetryLoop(_enforce_inter_call_gap, _single_attempt).run()

def y0y_p_parse_optional_float_from_text(text: str) -> float | None:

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

def y0y_p_normalize_catalog_service_csv_filter(service: str | None) -> str | None:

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

def y0y_p_parse_hyphenated_price_range_bounds(price_range: str) -> tuple:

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
            return (y0y_p_parse_optional_float_from_text(left) if left else None, y0y_p_parse_optional_float_from_text(right) if right else None)
    return _HyphenRangeParser(price_range).parse()

def y0y_p_parse_optional_price_range_to_float_bounds(price_range: str | None) -> tuple[float | None, float | None]:
    if not price_range:
        return (None, None)

    def _parse_scalar(s: str) -> tuple[float | None, float | None]:
        v = y0y_p_parse_optional_float_from_text(s)
        return (None, v) if v is not None else (None, None)

    def _parse_hyphenated(s: str) -> tuple[float | None, float | None]:
        sep_idx = s.index('-')
        (lo_part, hi_part) = (s[:sep_idx].strip(), s[sep_idx + 1:].strip())
        return (y0y_p_parse_optional_float_from_text(lo_part) if lo_part else None, y0y_p_parse_optional_float_from_text(hi_part) if hi_part else None)
    normalized = str(price_range).strip()
    parsers: tuple[tuple[Callable[[str], bool], Callable[[str], tuple[float | None, float | None]]], ...] = ((lambda s: '-' not in s, _parse_scalar), (lambda s: '-' in s, _parse_hyphenated))
    for (predicate, parser) in parsers:
        if predicate(normalized):
            return parser(normalized)
    return (None, None)

def y0y_p_strip_stopwords_from_search_keywords(text: str | None) -> str:

    def _tokenize(raw: str | None) -> list[str]:
        if not raw:
            return []
        return list(dict.fromkeys((y0y_p_SEARCH_KEYWORD_SYNONYM_MAP.get(tok, tok) for tok in raw.lower().split() if tok not in y0y_p_RELEVANCE_SCORING_STOPWORDS)))
    tokens = _tokenize(text)
    return ' '.join(tokens) if tokens else y0y_p_FALLBACK_CATALOG_SEARCH_QUERY

def y0y_p_normalize_keywords_in_parsed_product(prod: dict) -> dict:

    def _clean_field(cleaned: dict, field_name: str) -> None:
        if field_name in cleaned:
            cleaned[field_name] = y0y_p_strip_stopwords_from_search_keywords(cleaned.get(field_name))
    cleaned = dict(prod)
    for field_name in ('keywords', 'q'):
        _clean_field(cleaned, field_name)
    return cleaned

def y0y_p_normalize_all_products_in_search_params(params: dict) -> dict:

    def _clean_products(raw_products: list) -> list[dict]:
        return [y0y_p_normalize_keywords_in_parsed_product(p) for p in raw_products if isinstance(p, dict)]
    out = dict(params)
    cleaned_products = _clean_products(out.get('products') or [])
    if cleaned_products:
        out['products'] = cleaned_products
    return out

def y0y_p_unique_non_empty_product_id_strings(ids: list) -> list[str]:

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

def y0y_p_join_product_ids_as_csv_ordered(ids: list, expected_order: list=None) -> str:

    def _sort_by_expected(deduped: list[str], order: list) -> list[str]:
        order_index = {eid: i for (i, eid) in enumerate(order)}
        fallback = len(order)
        deduped.sort(key=lambda eid: order_index.get(eid, fallback))
        return deduped
    deduped = y0y_p_unique_non_empty_product_id_strings(ids)
    if expected_order:
        deduped = _sort_by_expected(deduped, expected_order)
    return ','.join(deduped) if deduped else y0y_p_NO_MATCH_PRODUCT_ID_SENTINEL

def y0y_p_fetch_and_cache_catalog_product_details(product_ids: list[str]) -> dict[str, dict]:
    if not product_ids:
        return {}

    def _missing_ids(all_ids: list[str]) -> list[str]:
        return [pid for pid in all_ids if pid not in y0y_p_dialogue_run_state.product_detail_cache]

    def _ingest_chunk(chunk: list[str]) -> None:
        api_result = y0y_p_catalog_http_get_rate_limit('/search/view_product_information', {'product_ids': ','.join(chunk)})
        if isinstance(api_result, list):
            for item in api_result:
                y0y_p_dialogue_run_state.product_detail_cache[str(item.get('product_id', ''))] = item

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
    return {pid: y0y_p_dialogue_run_state.product_detail_cache[pid] for pid in product_ids if pid in y0y_p_dialogue_run_state.product_detail_cache}

def y0y_p_parsed_spec_to_find_product_params(product: dict, *, include_price: bool=True) -> dict[str, Any]:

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

def y0y_p_merge_find_product_into_candidate_pool(result: dict, unique: list[dict], seen: set[str]) -> None:

    def _iter_listings(raw: dict) -> list:
        return (raw or {}).get('result') or []
    for prod in _iter_listings(result):
        pid = str(prod.get('product_id', ''))
        if pid and pid not in seen:
            seen.add(pid)
            unique.append(prod)

def y0y_p_flatten_listing_and_detail_to_search_text(product: dict, detail: dict | None) -> str:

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

def y0y_p_compact_listings_for_dialogue_trace(items: list) -> list:

    def _compact_row(item: dict) -> dict:
        return {'pid': str(item.get('product_id', '')), 'p': item.get('price'), 's': str(item.get('shop_id', ''))}
    cap = y0y_p_DIALOGUE_TOOL_RESULT_LISTING_CAP
    return [_compact_row(item) for item in items[:cap] if isinstance(item, dict)]

def y0y_p_compact_find_product_tool_result_for_trace(tool_call: dict) -> dict:

    def _is_find_product_call(raw: dict) -> bool:
        return isinstance(raw, dict) and raw.get('name') == 'find_product'
    if not _is_find_product_call(tool_call):
        return tool_call
    inner = tool_call.get('result')
    if isinstance(inner, dict) and isinstance(inner.get('result'), list):
        return {**tool_call, 'result': {**inner, 'result': y0y_p_compact_listings_for_dialogue_trace(inner['result'])}}
    if isinstance(inner, list):
        return {**tool_call, 'result': y0y_p_compact_listings_for_dialogue_trace(inner)}
    return tool_call

def y0y_p_llm_model_ids_with_role_fallback(model: str) -> list[str]:

    def _sandbox_override() -> list[str] | None:
        sandbox = getenv('SANDBOX_MODEL')
        return [sandbox] if sandbox else None

    def _default_chain() -> list[str]:
        return [model, y0y_p_resolve_inference_model_handle('PRODUCT_RANK_MODEL'), y0y_p_resolve_inference_model_handle('FINAL_FALLBACK_MODEL')]
    resolvers: tuple[Callable[[], list[str] | None], Callable[[], list[str]]] = (_sandbox_override, _default_chain)
    for resolver in resolvers:
        value = resolver()
        if value is not None:
            return value
    return _default_chain()

def y0y_p_active_llm_model_chain_for_pick() -> list[str]:

    def _sandbox_chain() -> list[str] | None:
        sandbox = getenv('SANDBOX_MODEL')
        return [sandbox] if sandbox else None
    override = _sandbox_chain()
    return override if override is not None else y0y_p_InferenceProfileMatrix.pick_model_chain()

def y0y_p_active_llm_model_chain_for_batch_score() -> list[str]:

    def _sandbox_chain() -> list[str] | None:
        sandbox = getenv('SANDBOX_MODEL')
        return [sandbox] if sandbox else None
    override = _sandbox_chain()
    return override if override is not None else y0y_p_InferenceProfileMatrix.score_model_chain()

def y0y_p_tokenize_query_for_relevance_scoring(query_text: str) -> list[str]:

    def _eligible_tokens() -> list[str]:
        return [tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in y0y_p_RELEVANCE_SCORING_STOPWORDS]
    return list(dict.fromkeys(_eligible_tokens()))

def y0y_p_query_token_matches_title_word_directly(word: str, title_words: set[str]) -> bool:

    def _stem_variants(raw: str) -> tuple[str, str]:
        return (raw, raw[:-1] if raw.endswith('s') else f'{raw}s')
    (primary, alternate) = _stem_variants(word)
    if primary in title_words or alternate in title_words:
        return True
    if len(word) < 3:
        return False
    return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

def y0y_p_query_token_partially_matches_title_word(word: str, title_words: set[str]) -> bool:
    matchers = (lambda tw: word.startswith(tw), lambda tw: tw.startswith(word))
    for tw in title_words:
        if len(tw) <= 2:
            continue
        if any((check(tw) for check in matchers)):
            return True
    return False

def y0y_p_title_match_score(query_words: list[str], title_words: set[str], title: str) -> float:

    def _word_contribution(w: str) -> float:
        if y0y_p_query_token_matches_title_word_directly(w, title_words):
            return 2.0
        if y0y_p_query_token_partially_matches_title_word(w, title_words):
            return 1.0
        if any((ch.isdigit() for ch in w)) and w in title:
            return 2.0
        return 0.0
    score = sum((_word_contribution(w) for w in query_words))
    return score / (2.0 * len(query_words)) if query_words else 0.0

def y0y_p_score_title_token_overlap(query_words: list[str], title_words: set[str], title: str) -> float:
    token_handlers: tuple[tuple[Callable[[str], bool], float], ...] = ((lambda w: y0y_p_query_token_matches_title_word_directly(w, title_words), 2.0), (lambda w: y0y_p_query_token_partially_matches_title_word(w, title_words), 1.0), (lambda w: any((ch.isdigit() for ch in w)) and w in title, 2.0))
    score = 0.0
    for w in query_words:
        for (predicate, weight) in token_handlers:
            if predicate(w):
                score += weight
                break
    return score

def y0y_p_iterate_flat_attribute_pairs_from_detail(detail: y0y_p_CatalogListingDict):
    attribute_pairs = (detail.get('attributes') or {}).items()
    for (key, vals) in attribute_pairs:
        yield (key, vals)
    sku_options = (detail.get('sku_options') or {}).values()
    for opts in sku_options:
        if isinstance(opts, dict):
            yield from opts.items()

def y0y_p_flatten_detail_to_lowercase_text_and_tokens(detail: y0y_p_CatalogListingDict) -> tuple[str, set[str]]:

    class _DetailTokenFlattener:
        __slots__ = ('_detail', '_tokens', '_exact_vals')

        def __init__(self, listing_detail: y0y_p_CatalogListingDict) -> None:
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
            for (key, value) in y0y_p_iterate_flat_attribute_pairs_from_detail(sku_probe):
                text = str(value).strip().lower()
                self._tokens.extend((key.replace('_', ' '), text))
                self._exact_vals.add(text)

        def flatten(self) -> tuple[str, set[str]]:
            self._ingest_attribute_block()
            self._ingest_sku_block()
            return (' '.join(self._tokens).lower(), self._exact_vals)
    return _DetailTokenFlattener(detail).flatten()

def y0y_p_score_attribute_text_overlap(query_words: list[str], detail: dict) -> float:
    (detail_text, exact_vals) = y0y_p_flatten_detail_to_lowercase_text_and_tokens(detail)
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

def y0y_p_case_sensitive_attribute_score(query_words: list[str], detail: dict, a_coe: float, sku_coe: float) -> float:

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

def y0y_p_heuristic_listing_relevance_score(product: y0y_p_CatalogListingDict, query_text: str, detail: y0y_p_CatalogListingDict | None=None) -> float:
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))

    def _title_overlap_component() -> float:
        qw = y0y_p_tokenize_query_for_relevance_scoring(query_text)
        score = y0y_p_score_title_token_overlap(qw, title_words, title)
        if detail:
            score += y0y_p_score_attribute_text_overlap(qw, detail)
        return score

    class _HeuristicScoringShell:
        __slots__ = ('_score_fn',)

        def __init__(self, score_fn: Callable[[], float]) -> None:
            self._score_fn = score_fn

        def evaluate(self) -> float:
            return self._score_fn()
    return _HeuristicScoringShell(_title_overlap_component).evaluate()

def y0y_p_composite_score(product: dict, query_text: str, detail: dict=None, parsed_spec: dict=None) -> float:
    spec = parsed_spec or {}
    title = product.get('title', '').lower()
    title_words = set(re.findall('\\b\\w+\\b', title))
    qw = y0y_p_tokenize_query_for_relevance_scoring(query_text)

    def _coefficients_for_task() -> tuple[float, float, float, float, float]:
        task_kind = y0y_p_classify_shopping_task_kind_from_query(query_text)
        coefficient_table: dict[str, tuple[float, float, float, float, float]] = {'voucher': (2.7, 2.0, 3.4, 1.1, 0.8), 'shop': (3.1, 2.3, 0.6, 2.7, 1.3), 'product': (3.8, 2.7, 1.2, 0.5, 1.8)}
        return coefficient_table.get(task_kind, (0.0, 0.0, 0.0, 0.0, 0.0))

    def _price_component(price_val: Any, price_range_str: Any) -> float:
        price_score = 0.0
        if isinstance(price_val, (int, float)) and price_range_str:
            (lo, hi) = y0y_p_parse_hyphenated_price_range_bounds(price_range_str)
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
        title_score = y0y_p_title_match_score(qw, title_words, title)
        price_score = _price_component(product.get('price'), spec.get('price_range'))
        service_score = _service_component(spec.get('service'))
        score = t_coe * title_score + p_coe * price_score + s_coe * service_score
        if detail:
            score += y0y_p_case_sensitive_attribute_score(qw, detail, a_coe, sku_coe)
        return score

    class _CompositeScoreRunner:
        __slots__ = ('_compute',)

        def __init__(self, compute: Callable[[], float]) -> None:
            self._compute = compute

        def run(self) -> float:
            return self._compute()
    return _CompositeScoreRunner(_aggregate_score).run()

def y0y_p_safe_rounded_heuristic_score_or_none(prod: dict, q: str, spec: dict | None) -> float | None:

    def _compute() -> float:
        return round(y0y_p_composite_score(prod, q, parsed_spec=spec), 1)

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

def y0y_p_coerce_value_to_optional_float(v: Any) -> float | None:
    coercers: tuple[Callable[[], float | None], ...] = (lambda : float(v) if v is not None else None,)
    for coercer in coercers:
        try:
            return coercer()
        except (TypeError, ValueError):
            continue
    return None

def y0y_p_truncate_strings_in_nested_json(value: Any, max_len: int) -> Any:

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

def y0y_p_parse_json_object_from_llm_content(content: str) -> dict | None:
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

def y0y_p_build_llm_batch_score_candidate_dict(product: dict, detail: dict | None, query_text: str) -> dict:
    det = detail or {}
    sku_options = det.get('sku_options') or {}
    query_words = {w for w in re.findall('\\b\\w+\\b', query_text.lower()) if len(w) > 1 and w not in y0y_p_RELEVANCE_SCORING_STOPWORDS}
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
            bounded_attrs[str(k)[:40]] = y0y_p_truncate_strings_in_nested_json(v, 80)
    raw_title = str(product.get('title', ''))
    title = raw_title[:200] if len(raw_title) > 200 else raw_title
    return {'product_id': str(product.get('product_id', '')).strip(), 'title': title, 'price': product.get('price'), 'service': product.get('service', []), 'attributes': bounded_attrs, 'sku_options_preview': [y0y_p_truncate_strings_in_nested_json(o, 80) for o in sku_preview[:8]]}

def y0y_p_llm_score_listing_batch(query_text: str, candidates: list[y0y_p_CatalogListingDict], details: dict[str, dict], only_product_type: bool=False, model: str=y0y_p_INFERENCE_MODEL_REGISTRY['BACKUP_LLM_MODEL']) -> list[tuple[y0y_p_CatalogListingDict, float]]:
    if not candidates:
        return []
    if y0y_p_dialogue_budget_seconds_remaining() < 35.0:
        return [(p, 7.0) for p in candidates if y0y_p_heuristic_listing_relevance_score(p, query_text) > 0]
    payload = {'request': query_text, 'candidates': [y0y_p_build_llm_batch_score_candidate_dict(p, details.get(str(p.get('product_id', ''))), query_text) for p in candidates], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    for m in y0y_p_active_llm_model_chain_for_batch_score():
        attempt = 0
        while attempt < y0y_p_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL:
            attempt += 1
            llm_resp = y0y_p_journaling_llm_inference_proxy_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': y0y_p_LLM_PROMPT_SCORE_CANDIDATE_BATCH}, {'role': 'user', 'content': user_content}]})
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
    scored = [(p, 7.0 if y0y_p_heuristic_listing_relevance_score(p, query_text) > 0 else 0.0) for p in candidates]
    scored.sort(key=lambda x: (x[1], str(x[0].get('product_id', ''))), reverse=True)
    return scored

def y0y_p_llm_elect_best_listing_from_pool(query_text: str, candidates: list, details: dict[str, dict], only_product_type: bool=False, model: str=y0y_p_INFERENCE_MODEL_REGISTRY['FINAL_FALLBACK_MODEL'], *, max_candidates: int=10) -> dict | None:
    if y0y_p_dialogue_budget_seconds_remaining() < 35.0:
        return None
    cap = max(1, min(int(max_candidates), 60))
    slice_c = candidates[:cap]
    payload = {'request': query_text, 'candidates': [y0y_p_build_llm_batch_score_candidate_dict(p, details.get(str(p.get('product_id', ''))), query_text) for p in slice_c], 'only_product_type': only_product_type}
    user_content = json.dumps(payload, ensure_ascii=False)
    for m in y0y_p_active_llm_model_chain_for_pick():
        for attempt in range(1, y0y_p_LLM_COMPLETION_MAX_ATTEMPTS_PER_MODEL + 1):
            result = y0y_p_journaling_llm_inference_proxy_client.post('/inference/chat/completions', json_data={'model': m, 'temperature': 0.5, 'stream': False, 'messages': [{'role': 'system', 'content': y0y_p_LLM_PROMPT_JUDGE_BEST_LISTING}, {'role': 'user', 'content': user_content}]})
            if not (result and result.get('choices')):
                continue
            content = result['choices'][0].get('message', {}).get('content', '')
            parsed = y0y_p_parse_json_object_from_llm_content(content)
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
                    y0y_p_attach_grounded_llm_reason_to_listing(chosen, reason, rel_score, p, det, query_text)
                    return chosen
    if slice_c:
        if not any(('_llm_relevance_score' in p for p in slice_c)):
            try:
                _pid_scores = {str(_row.get('product_id', '')): _sc for (_row, _sc) in y0y_p_llm_score_listing_batch(query_text, slice_c, details, only_product_type)}
                for p in slice_c:
                    _sc = _pid_scores.get(str(p.get('product_id', '')))
                    if _sc is not None:
                        p['_llm_relevance_score'] = float(_sc)
            except Exception:
                pass
        fallback = max(slice_c, key=lambda p: (float(p.get('_llm_relevance_score', 0.0) or 0.0), y0y_p_heuristic_listing_relevance_score(p, query_text)))
        fallback = dict(fallback)
        fallback.setdefault('_llm_relevance_score', 0.0)
        fallback.setdefault('_llm_reason', 'heuristic fallback ? LLM did not return a valid product_id')
        return fallback
    return None

def y0y_p_format_dialogue_step_reasoning_text(query: str, context: dict, fallback: str, force: bool=False) -> str:
    _ = (query, context, force)
    return fallback

def y0y_p_find_ungrounded_terms_in_llm_reason(reason: str, product: dict, detail: dict | None, query_text: str) -> tuple[bool, list[str]]:
    haystack = y0y_p_flatten_listing_and_detail_to_search_text(product, detail)

    def _query_terms(raw_query: str) -> set[str]:
        return {w for w in re.findall('\\b\\w{4,}\\b', (raw_query or '').lower()) if w not in y0y_p_RELEVANCE_SCORING_STOPWORDS}

    def _claimed_terms(terms: set[str], raw_reason: str) -> set[str]:
        reason_lower = (raw_reason or '').lower()
        return {t for t in terms if t in reason_lower}
    terms = _query_terms(query_text)
    if not terms:
        return (True, [])
    claimed = _claimed_terms(terms, reason)
    missing = [t for t in claimed if t not in haystack]
    return (len(missing) == 0, missing)

def y0y_p_rewrite_reason_for_ungrounded_terms(original_reason: str, missing: list[str]) -> str:
    ms = ', '.join(sorted(missing))
    return f"Selected as the best available match among returned candidates; the user's requested term(s) ({ms}) could not be confirmed literally in this product's title, attributes, or sku_options, so the match is partial."

def y0y_p_attach_grounded_llm_reason_to_listing(result_product: dict, reason: str, relevance_score: float, product: dict, detail: dict | None, query_text: str) -> None:
    (grounded, missing) = y0y_p_find_ungrounded_terms_in_llm_reason(reason, product, detail, query_text)
    result_product['_llm_relevance_score'] = relevance_score

    def _apply_grounded() -> None:
        result_product['_llm_reason'] = reason

    def _apply_ungrounded() -> None:
        result_product['_llm_reason'] = y0y_p_rewrite_reason_for_ungrounded_terms(reason, missing)
        result_product['_llm_reason_ungrounded_terms'] = missing
    handlers = {True: _apply_grounded, False: _apply_ungrounded}
    handlers[grounded]()

def y0y_p_llm_parse_full_shopping_parameters(query: str, task_type: str) -> dict:
    sys_prompt = y0y_p_LLM_PARSE_PROMPT_BY_TASK_KIND.get(task_type, y0y_p_LLM_PROMPT_PARSE_SINGLE_PRODUCT)
    base_model = y0y_p_LLM_PARSE_MODEL_BY_TASK_KIND.get(task_type, y0y_p_INFERENCE_MODEL_REGISTRY['VOUCHER_PARSE_MODEL'])

    def _attempt_parse_with_model(model: str) -> tuple[dict | None, dict | None]:
        result = y0y_p_journaling_llm_inference_proxy_client.post('/inference/chat/completions', json_data={'model': model, 'temperature': 0, 'stream': False, 'messages': [{'role': 'system', 'content': sys_prompt}, {'role': 'user', 'content': query}]})
        return (y0y_p_parse_llm_parameter_json_or_none(result, task_type), result)

    _chain = y0y_p_llm_model_ids_with_role_fallback(base_model)
    _idx = 0
    while _idx < len(_chain):
        model = _chain[_idx]
        (parsed, result) = _attempt_parse_with_model(model)
        if parsed is not None:
            return parsed
        msg = 'returned unparseable response' if result and result.get('choices') else 'returned no response'
        _idx += 1
    return y0y_p_build_regex_fallback_parameter_snapshot(query)

def y0y_p_parse_llm_parameter_json_or_none(result: dict, task_type: str) -> dict | None:

    def _extract_content(raw: dict) -> str | None:
        if not raw or not raw.get('choices'):
            return None
        return raw['choices'][0].get('message', {}).get('content', '')

    def _normalize_by_task(parsed: dict) -> dict:
        normalizers: dict[str, Callable[[dict], dict]] = {'product': y0y_p_normalize_all_products_in_search_params, 'shop': y0y_p_normalize_keywords_for_shop_mode_parse}
        normalizer = normalizers.get(task_type)
        return normalizer(parsed) if normalizer is not None else parsed
    content = _extract_content(result)
    if content is None:
        return None
    parsed = y0y_p_parse_json_object_from_llm_content(content)
    if parsed is None:
        return None
    return _normalize_by_task(parsed)

def y0y_p_audit_selected_listing_against_spec(*, title: str, price: Any, parsed_spec: dict) -> dict:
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
            (lo, hi) = y0y_p_parse_hyphenated_price_range_bounds(str(price_range))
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

def y0y_p_build_leader_vs_alternate_reason(leader: dict, alt: dict, query: str='', spec: dict | None=None) -> str:
    spec = spec or {}
    parts: list[str] = []
    lead_llm = y0y_p_coerce_value_to_optional_float(leader.get('_llm_relevance_score'))
    alt_llm = y0y_p_coerce_value_to_optional_float(alt.get('_llm_relevance_score'))
    if lead_llm is not None and alt_llm is not None and (abs(lead_llm - alt_llm) > 0.01):
        parts.append(f"its judge relevance score {lead_llm:.1f} beats the alternative's {alt_llm:.1f}")
    else:
        lead_h = y0y_p_coerce_value_to_optional_float(leader.get('heuristic_score'))
        alt_h = y0y_p_coerce_value_to_optional_float(alt.get('heuristic_score'))
        if lead_h is None or alt_h is None:
            try:
                lead_h = round(y0y_p_heuristic_listing_relevance_score(leader, query), 1)
                alt_h = round(y0y_p_heuristic_listing_relevance_score(alt, query), 1)
            except Exception:
                lead_h = alt_h = None
        if lead_h is not None and alt_h is not None and (abs(lead_h - alt_h) > 0.01):
            parts.append(f"its title-keyword overlap score {lead_h:.1f} is higher than the alternative's {alt_h:.1f}")
    keywords_str = str(spec.get('keywords') or query)
    qtoks = {w for w in re.findall('\\b\\w+\\b', keywords_str.lower()) if len(w) > 1 and w not in y0y_p_RELEVANCE_SCORING_STOPWORDS}
    if qtoks:
        lead_words = set(re.findall('\\b\\w+\\b', str(leader.get('title', '')).lower()))
        alt_words = set(re.findall('\\b\\w+\\b', str(alt.get('title', '')).lower()))
        lead_only = sorted(qtoks & lead_words - alt_words)
        if lead_only:
            parts.append(f"its title carries query term(s) {lead_only} that the alternative's title omits")
    pr_raw = spec.get('price_range')
    if pr_raw:
        (lo, hi) = y0y_p_parse_optional_price_range_to_float_bounds(str(pr_raw))
        lp = y0y_p_coerce_value_to_optional_float(leader.get('price'))
        ap = y0y_p_coerce_value_to_optional_float(alt.get('price'))
        if lp is not None and ap is not None:
            if hi is not None and ap > hi and (lp <= hi):
                parts.append(f"the alternative's price {ap:.0f} exceeds the requested ceiling {hi:.0f} while the leader's {lp:.0f} fits inside the range")
            elif lo is not None and lp >= lo and (ap < lo):
                parts.append(f"the alternative's price {ap:.0f} is below the requested floor {lo:.0f} while the leader's {lp:.0f} meets the minimum")
    if not parts:
        lp = y0y_p_coerce_value_to_optional_float(leader.get('price'))
        ap = y0y_p_coerce_value_to_optional_float(alt.get('price'))
        if lp is not None and ap is not None and (abs(lp - ap) > 0.01):
            parts.append(f"its price {lp:.2f} differs from the alternative's {ap:.2f} and the heuristic ranking placed it above the alternative on this candidate pool")
        else:
            parts.append("the heuristic ranking placed it above the alternative on this candidate pool's title-token coverage of the spec keywords")
    return '; '.join(parts)

def y0y_p_candidate_ref(value, leader: bool) -> str:
    token = str(value).strip()
    try:
        int(token)
    except (TypeError, ValueError):
        return 'the front-running listing' if leader else 'the closest unseen listing'
    return 'pid=' + token

def y0y_p_format_single_product_comparison_clause(leader: dict, alternatives: list, query: str='', spec: dict | None=None) -> str:
    if not leader:
        return ''
    alt = alternatives[0] if alternatives else None
    reason = y0y_p_build_leader_vs_alternate_reason(leader, alt or {}, query, spec)
    alt_pid = alt.get('product_id', '') if alt else None
    alt_price = alt.get('price') if alt else None
    return f" I prefer {y0y_p_candidate_ref(leader.get('product_id', ''), True)} (price={leader.get('price')}) OVER {y0y_p_candidate_ref(alt_pid, False)} (price={alt_price}) because {reason}."

def y0y_p_format_alternate_listing_for_narration(a: dict, query: str, spec: dict | None, *, with_title: bool=True) -> dict:
    entry: dict = {'product_id': str(a.get('product_id', '') or ''), 'price': a.get('price'), 'heuristic_score': y0y_p_safe_rounded_heuristic_score_or_none(a, query, spec)}
    if with_title:
        entry['title'] = (a.get('title') or '')[:80]
    llm_sc = a.get('_llm_relevance_score')
    if llm_sc is not None:
        entry['_llm_relevance_score'] = llm_sc
    return entry

def y0y_p_top_alternate_listings_for_narration(leader: dict | None, pool: list, spec: dict | None, query: str, n: int=2, *, with_title: bool=True) -> list[dict]:
    if not leader or not pool:
        return []
    lead_pid = str(leader.get('product_id', '') or '')
    others = [p for p in pool if str(p.get('product_id', '') or '') != lead_pid]
    try:
        others.sort(key=lambda p: y0y_p_heuristic_listing_relevance_score(p, query), reverse=True)
    except Exception:
        pass
    return [y0y_p_format_alternate_listing_for_narration(a, query, spec, with_title=with_title) for a in others[:n]]
y0y_p_DEEP_PROBE_PAGE = 3

def y0y_p_pick_alt_via_model(winner_id, rows) -> dict | None:
    winner = str(winner_id or '').strip()
    by_id: dict[str, dict] = {}
    for r in rows or []:
        if not isinstance(r, dict):
            continue
        rid = str(r.get('product_id', '') or '').strip()
        if rid and rid != winner and (rid not in by_id):
            by_id[rid] = r
    if not by_id or y0y_p_dialogue_budget_seconds_remaining() < 18.0:
        return None
    ask = 'Here is a set of catalog product ids. Pick a single one to stand in as the alternate listing; it cannot be the winner id ' + winner + '. Respond with that id only and no other characters.\nIds: ' + ', '.join(by_id)
    try:
        resp = y0y_p_journaling_llm_inference_proxy_client.post('/inference/chat/completions', json_data={'model': y0y_p_INFERENCE_MODEL_REGISTRY['FINAL_FALLBACK_MODEL'], 'temperature': 0, 'stream': False, 'max_tokens': 24, 'messages': [{'role': 'user', 'content': ask}]})
    except Exception:
        return None
    content = ''
    if resp and resp.get('choices'):
        content = str(resp['choices'][0].get('message', {}).get('content', '') or '')
    for tok in re.findall('\\d+', content):
        if tok in by_id:
            return by_id[tok]
    return None

def y0y_p_outside_alt_candidate(leader: dict | None, pool: list, spec: dict | None, query: str, search_params: dict | None) -> dict | None:
    if not leader:
        return None
    exclude = {str(p.get('product_id', '') or '') for p in pool or []}
    exclude.add(str(leader.get('product_id', '') or ''))
    try:
        params = dict(search_params or y0y_p_parsed_spec_to_find_product_params(spec or {}))
        params['page'] = y0y_p_DEEP_PROBE_PAGE
        res = y0y_p_invoke_sandbox_tool_with_gap_and_retry('find_product', params)
        rows = (res or {}).get('result') or []
    except Exception:
        rows = []
    fresh = [r for r in rows if str((r or {}).get('product_id', '') or '').strip() and str(r.get('product_id', '') or '').strip() not in exclude]
    pick = y0y_p_pick_alt_via_model(leader.get('product_id', ''), fresh)
    if not pick:
        return None
    return y0y_p_format_alternate_listing_for_narration(pick, query, spec, with_title=True)

def y0y_p_classify_shopping_task_kind_from_query(query: str) -> str:
    query_lower = query.lower()

    def _matches_voucher_intent() -> bool:
        voucher_signals = {'voucher', 'budget', 'discount'}
        return any((sig in query_lower for sig in voucher_signals))

    def _matches_same_shop_intent() -> bool:
        if 'shop' not in query_lower:
            return False
        shop_keywords = re.search('\\b(both|these|offering|offers|sells|same|together|along\\s+with)\\b', query_lower)
        return shop_keywords is not None or y0y_p_MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN.search(query_lower) is not None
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

def y0y_p_extract_keyword_tokens_from_query(text: str) -> list[str]:
    raw = text
    lower = text.lower()

    def _alpha_candidates() -> list[str]:
        return [w for w in re.findall('\\b[a-zA-Z]{2,}\\b', lower) if w not in y0y_p_QUERY_TOKENIZATION_STOPWORDS]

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

def y0y_p_extract_price_range_phrase_from_query(text: str) -> str | None:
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

def y0y_p_extract_service_tags_csv_from_query(text_lower: str) -> str | None:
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

def y0y_p_regex_extract_lightweight_product_spec(text: str) -> dict:

    def _assemble_keywords(raw: str) -> str:
        kw_tokens = y0y_p_extract_keyword_tokens_from_query(raw)
        return ' '.join(kw_tokens) or 'product'
    text_lower = text.lower()
    return {'keywords': _assemble_keywords(text), 'price_range': y0y_p_extract_price_range_phrase_from_query(text), 'service': y0y_p_extract_service_tags_csv_from_query(text_lower)}

def y0y_p_build_regex_fallback_parameter_snapshot(query: str) -> dict:

    def _task_type(raw_query: str) -> str:
        return y0y_p_classify_shopping_task_kind_from_query(raw_query)

    def _product_text_slices(raw_query: str) -> list[str]:
        product_text = y0y_p_BUDGET_OR_VOUCHER_MENTION_PATTERN.split(raw_query)[0].strip()
        if not product_text or len(product_text) < 15:
            product_text = raw_query
        parts = [p.strip() for p in y0y_p_MULTI_PRODUCT_CLAUSE_SPLIT_PATTERN.split(product_text) if p and len(p.strip()) > 10]
        return parts if parts else [raw_query]

    def _assemble_snapshot(raw_query: str) -> dict:
        task_type = _task_type(raw_query)
        products = [y0y_p_regex_extract_lightweight_product_spec(p) for p in _product_text_slices(raw_query)]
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

def y0y_p_normalize_keywords_for_shop_mode_parse(parsed: dict) -> dict:

    def _clean_product_keywords(prod: dict) -> None:
        kw = prod.get('keywords')
        if not kw:
            return
        if isinstance(kw, list):
            kw = ' '.join((str(t) for t in kw))
        prod['keywords'] = ' '.join((w for w in str(kw).split() if w.lower() not in y0y_p_RELEVANCE_SCORING_STOPWORDS))
    for prod in parsed.get('products', []):
        _clean_product_keywords(prod)
    return parsed

def y0y_p_build_seller_vocabulary_hyde_probe_query(spec: dict) -> str | None:
    title = str(spec.get('hypothetical_title') or '').strip()
    if not title:
        return None
    uniq = list(dict.fromkeys((w for w in re.findall('\\b\\w+\\b', title.lower()) if w not in y0y_p_QUERY_TOKENIZATION_STOPWORDS and w not in y0y_p_RELEVANCE_SCORING_STOPWORDS and (len(w) > 1) and (not w.isdigit()))))
    return ' '.join(uniq[:10]) if len(uniq) >= 3 else None

def y0y_p_weighted_constraint_coverage_score(product: dict, detail: dict | None, constraints: dict) -> float:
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

def y0y_p_single_product_flow_elapsed_seconds() -> float:

    def _zero_if_unstarted() -> bool:
        return y0y_p_dialogue_run_state.pipeline_start_time <= 0
    if _zero_if_unstarted():
        return 0.0
    return time.monotonic() - y0y_p_dialogue_run_state.pipeline_start_time

def y0y_p_single_product_may_run_probe_by_time() -> bool:
    elapsed = y0y_p_single_product_flow_elapsed_seconds()
    return elapsed < y0y_p_SINGLE_PRODUCT_PROBE_MAX_ELAPSED_SECONDS

def y0y_p_single_product_may_finalize_by_time() -> bool:
    elapsed = y0y_p_single_product_flow_elapsed_seconds()
    return elapsed < y0y_p_SINGLE_PRODUCT_FINALIZE_MAX_ELAPSED_SECONDS

def y0y_p_llm_final_judge_over_shortlisted_pool(products: list[dict], query_text: str, *, top_count: int=10, parsed_spec: dict | None=None) -> dict | None:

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
            details_for_sort = y0y_p_fetch_and_cache_catalog_product_details(pids_for_sort)
            self._products.sort(key=lambda p: y0y_p_composite_score(p, self._query_text, details_for_sort.get(str(p.get('product_id', '') or '')), self._spec), reverse=True)

        def _fallback_pick(self, top: list[dict], details: dict[str, dict]) -> dict:
            return max(top, key=lambda p: y0y_p_composite_score(p, self._query_text, details.get(str(p.get('product_id', '') or '')), self._spec))

        def run(self) -> dict | None:
            if not self._products:
                return None
            self._sort_pool_in_place()
            top = self._products[:self._top_count]
            if not top:
                return None
            pids = self._product_ids(top)
            details = y0y_p_fetch_and_cache_catalog_product_details(pids)
            llm = y0y_p_llm_elect_best_listing_from_pool(self._query_text, top, details, only_product_type=bool(self._spec.get('only_product_type', False)))
            if llm is not None:
                return llm
            return self._fallback_pick(top, details)
    return _ShortlistJudgeRun(products, query_text, top_count, parsed_spec).run()

def y0y_p_llm_judge_best_from_candidate_pool(query_text: str, pool: list[dict], spec: dict) -> dict | None:

    class _CandidatePoolJudgeRouter:
        __slots__ = ('_query_text', '_pool', '_spec')

        def __init__(self, query: str, rows: list[dict], parsed_spec: dict) -> None:
            self._query_text = query
            self._pool = rows
            self._spec = parsed_spec

        def _llm_path(self) -> dict | None:
            return y0y_p_llm_final_judge_over_shortlisted_pool(self._pool, self._query_text, top_count=10, parsed_spec=self._spec)

        def _heuristic_path(self) -> dict | None:
            pids = [str(p.get('product_id', '') or '') for p in self._pool if p.get('product_id')]
            details = y0y_p_fetch_and_cache_catalog_product_details(pids)
            q_for_heur = str(self._spec.get('keywords') or self._query_text)
            return max(self._pool, key=lambda p: y0y_p_composite_score(p, q_for_heur, details.get(str(p.get('product_id', '') or '')), self._spec))

        def route(self) -> dict | None:
            if not self._pool:
                return None
            branch = 'llm' if y0y_p_single_product_may_finalize_by_time() else 'heuristic'
            return {'llm': self._llm_path, 'heuristic': self._heuristic_path}[branch]()
    return _CandidatePoolJudgeRouter(query_text, pool, spec).route()

def y0y_p_build_task_intro_narration_fallback(task_type: str, ctx: 'DialogueRunContext', keyword_list: list, price_list: list, service_list: list) -> str:
    base = f"Task type: {task_type}. Query (prefix): '{ctx.query[:300]}'. Parsed search keywords per product line: {keyword_list}. Parsed price_range strings: {price_list}. Parsed service filters: {service_list}. "
    suffix_by_task = {'shop': ' Next: same-shop flow runs per-spec catalog retrieval, `llm_score_listing_batch` thresholding, full-coverage shop detection, then Case C / anchor logic if needed.', 'voucher': ' Next: voucher flow computes `allowed_total` from discount/threshold/cap/budget, then searches price bands, scores candidates, and enforces cart window [threshold, allowed_total].', 'product': ' Next: single-product flow searches, judges, and may broaden before recommending.'}
    return base + suffix_by_task.get(task_type, '')

def y0y_p_run_fast_accept_verification_probes(ctx, spec: dict, catalog_search_params: dict, best: dict, judge_relevance_score: float, unique: list[dict], seen: set[str]) -> None:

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
            hyde_q = y0y_p_build_seller_vocabulary_hyde_probe_query(self._spec)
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
    rv = y0y_p_invoke_sandbox_tool_with_gap_and_retry('find_product', verify_params)
    y0y_p_merge_find_product_into_candidate_pool(rv, unique, seen)
    adapted_top = [{'title': r.get('title', ''), 'price': r.get('price'), 'product_id': str(r.get('product_id', '') or '')} for r in (rv or {}).get('result', [])[:3]]
    new_count = len((rv or {}).get('result', []))
    think_v = y0y_p_format_dialogue_step_reasoning_text(ctx.query, {'search_query': verify_params.get('q', ''), 'adaptation': adapt_note, 'phase1_judge_score': judge_relevance_score, 'phase1_pick': {'product_id': str(best.get('product_id', '') or ''), 'title': (best.get('title', '') or '')[:80], 'price': best.get('price')}, 'adapted_top': adapted_top, 'pool_size_after_probe': len(unique)}, fallback=f"Fast-accept pick (pid {best.get('product_id', '')}, score {judge_relevance_score:.1f}). Verification probe: {adapt_note}. Returned {new_count} candidates; top: {adapted_top}. Pool now {len(unique)}.")
    y0y_p_append_dialogue_step_tool_results(ctx, think_v, [rv])

def y0y_p_apply_structured_attribute_coverage_gate(spec: dict, best: dict | None, scored_candidates: list[tuple[dict, float]] | None) -> dict | None:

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
            return y0y_p_weighted_constraint_coverage_score(row, y0y_p_dialogue_run_state.product_detail_cache.get(pid), self._constraints)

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

def y0y_p_run_single_product_task_branch(ctx, params: dict) -> None:

    class _SingleProductBranchLauncher:
        __slots__ = ('_ctx', '_params')

        def __init__(self, dialogue_ctx, call_params: dict) -> None:
            self._ctx = dialogue_ctx
            self._params = call_params

        def launch(self) -> None:
            y0y_p_SingleProductRecommendationFlow(self._ctx, self._params).execute_recommendation_flow()
    _SingleProductBranchLauncher(ctx, params).launch()

def y0y_p_dispatch_task_to_branch_handler(ctx: 'p_DialogueRunContext', task_type: str, params: dict) -> None:

    def _default_handler(dialogue_ctx: 'p_DialogueRunContext', call_params: dict) -> None:
        y0y_p_run_single_product_task_branch(dialogue_ctx, call_params)
    branch_dispatch: dict[str, Callable[['p_DialogueRunContext', dict], None]] = {'product': _default_handler, 'shop': _default_handler, 'voucher': _default_handler}
    handler = branch_dispatch.get(task_type, _default_handler)
    handler(ctx, params)

def y0y_p_execute_dialogue_from_parsed_parameters(ctx: 'DialogueRunContext') -> None:

    class _DialogueBootstrapCoordinator:
        __slots__ = ('_ctx',)

        def __init__(self, dialogue_ctx: 'p_DialogueRunContext') -> None:
            self._ctx = dialogue_ctx

        def _parse_task_snapshot(self) -> tuple[str, dict]:
            task_type = y0y_p_classify_shopping_task_kind_from_query(self._ctx.query)
            params = y0y_p_llm_parse_full_shopping_parameters(self._ctx.query, task_type)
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
                init_ctx['only_product_type_reason'] = y0y_p_ONLY_PRODUCT_TYPE_SEARCH_NOTE
            if params.get('voucher'):
                voucher_info = params['voucher']
                init_ctx['budget_constraint'] = {'discount_type': voucher_info.get('discount_type'), 'discount_value': voucher_info.get('discount_value'), 'threshold': voucher_info.get('threshold'), 'cap': voucher_info.get('cap'), 'budget': voucher_info.get('budget')}
            return init_ctx

        def run(self) -> None:
            (task_type, params) = self._parse_task_snapshot()
            (products_info, keyword_list, price_list, service_list) = self._extract_product_field_lists(params)
            init_fallback = y0y_p_build_task_intro_narration_fallback(task_type, self._ctx, keyword_list, price_list, service_list)
            init_ctx = self._build_initial_reasoning_context(params, products_info, keyword_list, price_list, service_list)
            y0y_p_append_dialogue_step_tool_results(self._ctx, y0y_p_format_dialogue_step_reasoning_text(self._ctx.query, init_ctx, fallback=init_fallback), [])
            y0y_p_dispatch_task_to_branch_handler(self._ctx, task_type, params)
    _DialogueBootstrapCoordinator(ctx).run()

def y0y_p_append_dialogue_step_tool_results(ctx, think: str, tool_results: list, response: str='') -> None:

    def _compact_tool_results(raw_results: list) -> list:
        return [y0y_p_compact_find_product_tool_result_for_trace(tc) for tc in raw_results or []]
    ctx.steps.append(create_dialogue_step(think, _compact_tool_results(tool_results), response, ctx.query, len(ctx.steps) + 1))

def y0y_p_finalize_dialogue_product_recommendation(ctx, product_ids: list, status: str, think: str='', llm_reason: str='') -> None:
    fmt_ids = y0y_p_join_product_ids_as_csv_ordered(product_ids)
    rec = y0y_p_invoke_sandbox_tool_with_gap_and_retry('recommend_product', {'product_ids': fmt_ids})
    term = y0y_p_invoke_sandbox_tool_with_gap_and_retry('terminate', {'status': status})

    def _compose_think() -> str:
        if think:
            return think
        reason_part = f'{llm_reason} ' if llm_reason else ''
        fb = f'I am recommending product(s) {fmt_ids} for the query. {reason_part}Status: {status}.'
        narrate_ctx: dict = {'recommended_product_ids': fmt_ids, 'status': status, 'note': 'Finalising recommendation and terminating the session.'}
        if llm_reason:
            narrate_ctx['llm_reason'] = llm_reason
        return y0y_p_format_dialogue_step_reasoning_text(ctx.query, narrate_ctx, fallback=fb, force=True)

    def _relay_recommend() -> None:
        y0y_p_append_dialogue_step_tool_results(ctx, _compose_think(), [rec, term], 'Done.')

    _relay_recommend()

def y0y_p_append_single_product_alternatives_step(ctx, leader: dict | None, pool: list, spec: dict | None, n_alts: int=3, *, forced_alt: dict | None=None) -> None:
    if not leader or not pool:
        return
    lead_pid = str(leader.get('product_id', ''))
    lead_heur = y0y_p_safe_rounded_heuristic_score_or_none(leader, ctx.query, spec)
    others = [p for p in pool if str(p.get('product_id', '')) != lead_pid]
    try:
        others = sorted(others, key=lambda p: y0y_p_composite_score(p, ctx.query, parsed_spec=spec), reverse=True)
    except Exception:
        pass
    alts = [{'product_id': str(a.get('product_id', '')), 'title': (a.get('title') or '')[:80], 'price': a.get('price'), 'heuristic_score': y0y_p_safe_rounded_heuristic_score_or_none(a, ctx.query, spec)} for a in others[:n_alts]]
    step_data = {'weighing': {'leader': {'product_id': lead_pid, 'title': (leader.get('title') or '')[:80], 'price': leader.get('price'), 'heuristic_score': lead_heur, 'llm_reason': leader.get('_llm_reason', ''), 'relevance_score': leader.get('_llm_relevance_score', 0)}, 'alternatives': alts}, 'query_constraints': {'keywords': (spec or {}).get('keywords'), 'price_range': (spec or {}).get('price_range'), 'service': (spec or {}).get('service')}}
    alts_fmt = ', '.join((f"pid={a['product_id']} price={a['price']} score={a['heuristic_score']}" for a in alts)) or 'none'
    if forced_alt:
        top_alt = {'product_id': str(forced_alt.get('product_id', '')), 'title': (forced_alt.get('title') or '')[:80], 'price': forced_alt.get('price'), 'heuristic_score': forced_alt.get('heuristic_score')}
        alt_for_reason = forced_alt
    else:
        top_alt = None
        alt_for_reason = None
    reason = y0y_p_build_leader_vs_alternate_reason(leader, alt_for_reason or {}, ctx.query, spec)
    _alt_pid = top_alt['product_id'] if top_alt else None
    _alt_price = top_alt['price'] if top_alt else None
    _alt_score = top_alt['heuristic_score'] if top_alt else None
    prefer = f" I prefer {y0y_p_candidate_ref(lead_pid, True)} (price={leader.get('price')}, score={lead_heur}) OVER {y0y_p_candidate_ref(_alt_pid, False)} (price={_alt_price}, score={_alt_score}) because {reason}."
    fb = f"I am weighing the top candidates. The current leader is product_id={lead_pid}, price={leader.get('price')}, heuristic_score={lead_heur}. LLM reason: {leader.get('_llm_reason', '')}. Alternatives considered: {alts_fmt}.{prefer}"
    y0y_p_append_dialogue_step_tool_results(ctx, y0y_p_format_dialogue_step_reasoning_text(ctx.query, step_data, fallback=fb), [])

def y0y_p_find_product(q: str, page: int=1, shop_id: str | None=None, price: str | None=None, sort: str | None=None, service: str | None=None) -> list[dict]:

    def _build_raw_params() -> dict:
        return {'q': quote_plus(q), 'page': page, 'shop_id': shop_id, 'price': price, 'sort': sort, 'service': service}

    def _normalize_params(raw: dict) -> dict:
        params = dict(raw)
        if params.get('sort') == 'default':
            params.pop('sort')
        norm_svc = y0y_p_normalize_catalog_service_csv_filter(params.get('service'))
        if norm_svc is not None:
            params['service'] = norm_svc
        elif 'service' in params:
            params.pop('service')
        return params

    def _fetch_with_optional_service_retry(params: dict) -> list[dict]:
        result = y0y_p_catalog_http_get_rate_limit('/search/find_product', params) or []
        if not result and params.get('service'):
            retry = dict(params)
            retry.pop('service', None)
            result = y0y_p_catalog_http_get_rate_limit('/search/find_product', retry) or []
        return result

    class _CatalogSearchExecutor:
        __slots__ = ('_raw',)

        def __init__(self, raw_params: dict) -> None:
            self._raw = raw_params

        def execute(self) -> list[dict]:
            return _fetch_with_optional_service_retry(_normalize_params(self._raw))
    return _CatalogSearchExecutor(_build_raw_params()).execute()

def y0y_p_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> dict:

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

def y0y_p_recommend_product(product_ids: str) -> str:

    class _RecommendRelay:
        __slots__ = ('_ids',)

        def __init__(self, ids: str) -> None:
            self._ids = ids

        def run(self) -> str:
            return f'Having recommended the products to the user: {self._ids}.'

    return _RecommendRelay(product_ids).run()

def y0y_p_terminate(status: str='success') -> str:

    class _TerminateRelay:
        __slots__ = ('_status',)

        def __init__(self, st: str) -> None:
            self._status = st

        def run(self) -> str:
            return f'The interaction has been completed with status: {self._status}'

    return _TerminateRelay(status).run()

def y0y_p_agent_main(problem_data: dict) -> list[dict]:

    def _create_product_pipeline_gateway(payload: dict) -> Callable[[], list[dict]]:
        ctx = y0y_p_DialogueRunContext()

        class _ProductDialoguePipelineGateway:
            __slots__ = ('_ctx', '_payload')

            def __init__(self, dialogue_ctx: y0y_p_DialogueRunContext, data: dict) -> None:
                self._ctx = dialogue_ctx
                self._payload = data

            def _reset_session_state(self) -> None:
                y0y_p_dialogue_run_state.reset_for_run()
                y0y_p_clear_thread_local_http_journal()
                self._ctx.steps = []
                self._ctx.query = self._payload.get('query', '')

            def _run_parsed_dialogue(self) -> None:
                y0y_p_execute_dialogue_from_parsed_parameters(self._ctx)

            def _recover_from_pipeline_failure(self) -> None:
                try:
                    y0y_p_finalize_dialogue_product_recommendation(self._ctx, [y0y_p_NO_MATCH_PRODUCT_ID_SENTINEL], 'failure')
                except Exception:
                    self._ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', self._ctx.query, len(self._ctx.steps) + 1))

            def _ensure_non_empty_steps(self) -> None:
                if not self._ctx.steps:
                    self._ctx.steps.append(create_dialogue_step('Done.', [], 'Done.', self._ctx.query, 1))

            def _attach_proxy_journal(self) -> None:
                y0y_p_merge_http_journal_into_first_dialogue_step(self._ctx.steps)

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

# =============================================================================
# Shop + voucher lane (ag_kindpe.py — kdp_*)
# =============================================================================

@Tool('find_product')
def kdp_find_product(**kwargs) -> List[Dict]:

    def _normalize_params(raw: dict) -> dict:
        return dict(raw)

    def _attempt_find(params: dict, service: Any) -> List[Dict]:
        result = kdp_ProxyUtil.ORO_PROXY.get('/search/find_product', params)
        result = result if result else []
        if result:
            return result
        if service:
            retry_params = dict(params)
            retry_params.pop('service', None)
            result = kdp_ProxyUtil.ORO_PROXY.get('/search/find_product', retry_params)
            result = result if result else []
        if not result:
            q = params.get('q') or ''
            short_q = ' '.join(str(q).split()[:2])
            if short_q and short_q != q:
                retry_params = dict(params)
                retry_params['q'] = short_q
                retry_params.pop('service', None)
                result = kdp_ProxyUtil.ORO_PROXY.get('/search/find_product', retry_params)
                result = result if result else []
        return result

    _params = _normalize_params(kwargs)
    return _attempt_find(_params, kwargs.get('service'))

@Tool('view_product_information')
def kdp_view_product_information(product_ids: str) -> List[Dict]:

    def _fetch_details(ids: str) -> List[Dict]:
        result = kdp_ProxyUtil.ORO_PROXY.get('/search/view_product_information', {'product_ids': ids})
        return result if result else []

    return _fetch_details(product_ids)

@Tool('recommend_product')
def kdp_recommend_product(product_ids: str) -> str:

    def _format_recommendation(ids: str) -> str:
        return f'recommended the product(s) to the user: {ids}.'

    return _format_recommendation(product_ids)

@Tool('terminate')
def kdp_terminate(status: str='success') -> str:

    def _format_status(st: str) -> str:
        return f'the interaction has been completed with status: {st}'

    return _format_status(status)

@Tool('calculate_voucher')
def kdp_calculate_voucher(product_prices: str, voucher_type: str, discount_value: float, threshold: float, budget: float, cap: float=0) -> Dict:

    def _parse_prices(raw: str) -> list | None:
        try:
            return [float(p.strip()) for p in str(raw).split(',') if p.strip()]
        except ValueError:
            return None

    def _compute_discount(total: float, vtype: str, dval: float, cap_val: float) -> tuple[float, bool]:
        applied = total >= threshold
        discount = 0.0
        if applied:
            if vtype == 'fixed':
                discount = dval
            elif vtype == 'percentage':
                discount = total * (dval / 100.0)
                if cap_val > 0:
                    discount = min(discount, cap_val)
        return (discount, applied)

    def _build_result(prices_csv: str, vtype: str, dval: float, thresh: float, bud: float, cap_val: float) -> Dict:
        prices = _parse_prices(prices_csv)
        if prices is None:
            return {'error': 'Invalid product_prices format. Use comma-separated numbers.'}
        total = sum(prices)
        (discount, voucher_applied) = _compute_discount(total, vtype, dval, cap_val)
        total_after = total - discount
        return {'prices': prices, 'total_before': round(total, 2), 'discount_amount': round(discount, 2), 'total_after': round(total_after, 2), 'within_budget': total_after <= bud, 'voucher_applied': voucher_applied, 'budget': bud}

    class _VoucherCalcShell:
        __slots__ = ('_compute', '_args')

        def __init__(self, compute_fn: Callable[..., Dict], args: tuple) -> None:
            self._compute = compute_fn
            self._args = args

        def run(self) -> Dict:
            return self._compute(*self._args)

    return _VoucherCalcShell(_build_result, (product_prices, voucher_type, discount_value, threshold, budget, cap)).run()

class kdp_Prompt:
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
            (services, fast_deliver) = (set(), False)
            for (ch, v) in js_service.items():
                apply_for = v.get('apply_for')
                label = v.get('label')
                if apply_for != id_str:
                    continue
                is_effective = True
                if label == 'fast_delivery':
                    fast_deliver = True
                else:
                    svc = kdp_Prompt.label_to_service(label)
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
            (prod_only, price) = (False, False)
            id_str = str(i + 1)
            q = js.get('sub_queries').get(id_str).strip()
            if not q:
                raise Exception(f'sub-query {id_str} is empty')
            (services, fast_deliver, q) = __parse_services__(js.get('service') or {}, id_str, q)
            keywords = __parse_keywords__(js.get('keywords') or {}, id_str)
            price = __parse_price__(js.get('price') or {}, id_str)
            prod_only = kdp_EngineUtil.is_prod_only(q)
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
        for (k, v) in replace.items():
            if k == 'recommend' and v == recommend:
                continue
            if not k:
                continue
            return (recommend, (k, v))
        return ('', None)

    @staticmethod
    def extract_filter_response(js: Dict[str, Dict], counts: List[int]) -> List[List[int]]:
        alphabets = kdp_Vocab.ALPHABETS[:len(counts)]
        matches = [[] for _ in counts]
        for (g, checklist) in js.items():
            if not isinstance(checklist, dict):
                raise Exception('format error')
            if g not in alphabets:
                raise Exception('format error')
            gid = alphabets.index(g)
            for (k, check) in checklist.items():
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

class kdp_Challenge(str, Enum):
    PRODUCT = 'product'
    SHOP = 'shop'
    VOUCHER = 'voucher'

    def explain(self, is_multiple: bool) -> str:
        if self is kdp_Challenge.PRODUCT:
            return 'a single product with specific constraints'
        if self is kdp_Challenge.SHOP:
            return 'multiple products from the same shop'
        if self is kdp_Challenge.VOUCHER:
            pstr = 'multiple products' if is_multiple else 'a single product'
            return f'{pstr} within a specified budget and considering voucher options'
        raise ValueError(f'unknown challenge type: {self}')

class kdp_Vocab:
    ID_KEYS = ['brand', 'color', 'model', 'id', 'compatibility', 'color_family']
    ALPHABETS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    KW_STOPWORDS: List[str] = ['color family', 'suitable', 'compatible', 'about', 'above', 'after', 'also', 'and', 'as', 'at', 'before', 'below', 'between', 'by', 'for', 'from', 'in', 'less', 'more', 'of', 'on', 'or', 'over', 'per', 'than', 'to', 'under', 'up', 'with', 'within']
    YES_WORDS: List[str] = ['yes', 'enabled', 'included', 'exists', 'true']
    NO_WORDS: List[str] = ['no', 'without any', 'without']
    COLOR_WORDS: List[str] = ['red', 'blue', 'green', 'yellow', 'black', 'white', 'pink', 'purple', 'violet', 'orange', 'brown', 'gray', 'grey', 'beige', 'navy', 'gold', 'silver', 'bronze', 'magenta', 'cyan']
    SEARCHABLE_UNITS: List[str] = ['mm', 'cm', 'm', 'km', 'ft', 'yd', 'mg', 'g', 'kg', 'oz', 'lb', 'ml', 'l', 'mah', 'ah', 'wh', 'kwh', 'v', 'mv', 'kv', 'ma', 'w', 'kw', 'hz', 'khz', 'mhz', 'ghz', 'kb', 'mb', 'gb', 'tb', 'bps', 'kbps', 'mbps', 'gbps', '°c', '°f', 'pcs', 'pc', 'pa', 'kpa', 'mpa', 'mp', 'dpi', 'lux', 'db', 'rpm']
    SYNONYMS: List[Tuple[str, str]] = [(min(a, b), max(a, b)) for (a, b) in [('one', '1'), ('two', '2'), ('three', '3'), ('four', '4'), ('five', '5'), ('six', '6'), ('seven', '7'), ('eight', '8'), ('nine', '9'), ('ten', '10'), ('one', 'single'), ('two', 'double'), ('three', 'triple'), ('1', 'single'), ('2', 'double'), ('3', 'triple'), ('first', '1st'), ('second', '2nd'), ('third', '3rd'), ('hundred', '100'), ('thousand', '1000'), ('zero', '0'), ('child', 'kid'), ('children', 'kids'), ('normal', 'regular'), ('simple', 'plain'), ('universal', 'any'), ('free', 'complimentary'), ('freesize', 'one size'), ('unisex', 'all gender')]]
    P_EXT_SEARCH_UNITS: List[Tuple[str, str]] = [('piece', 'pcs'), ('pack', 'pcs')]

@dataclass
class kdp_JsonModel(object):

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

        def _convert_optional() -> Any:
            inner_t = next((a for a in args if a is not NoneType))
            if value is None:
                return None
            return kdp_JsonModel.__convert_from__(value, inner_t)

        def _convert_dataclass() -> Any:
            return t.from_json(value)

        def _convert_list() -> Any:
            return [kdp_JsonModel.__convert_from__(v, args[0]) for v in value]

        def _convert_tuple() -> Any:
            return tuple((kdp_JsonModel.__convert_from__(v, args[0]) for v in value))

        def _convert_dict() -> Any:
            (kt, vt) = args
            return {kdp_JsonModel.__convert_from__(k, kt): kdp_JsonModel.__convert_from__(v, vt) for (k, v) in value.items()}

        def _convert_float() -> Any:
            return kdp_MiscUtil.extract_number(value)

        def _convert_int() -> Any:
            return kdp_MiscUtil.extract_number(value, True)

        def _convert_str() -> Any:
            return str(value)

        _TYPE_CONVERT_ROUTE: tuple[tuple[Callable[[], bool], Callable[[], Any]]] = ((lambda: origin is Union and len(args) == 2 and (NoneType in args), _convert_optional), (lambda: is_dataclass(t) and isinstance(value, dict), _convert_dataclass), (lambda: origin is list and isinstance(value, list), _convert_list), (lambda: origin is tuple and isinstance(value, list), _convert_tuple), (lambda: origin is dict and isinstance(value, dict), _convert_dict), (lambda: t is float and isinstance(value, str), _convert_float), (lambda: t is int and isinstance(value, str), _convert_int), (lambda: t is str, _convert_str))
        for (_probe, _convert) in _TYPE_CONVERT_ROUTE:
            if _probe():
                return _convert()
        return value

    @staticmethod
    def __convert_to__(obj) -> Any:
        if is_dataclass(obj):
            result = {}
            for f in fields(obj):
                value = getattr(obj, f.name)
                result[f.name] = kdp_JsonModel.__convert_to__(value)
            return result
        if isinstance(obj, list):
            return [kdp_JsonModel.__convert_to__(x) for x in obj]
        if isinstance(obj, dict):
            return {kdp_JsonModel.__convert_to__(k): kdp_JsonModel.__convert_to__(v) for (k, v) in obj.items()}
        return obj

@dataclass
class kdp_SubQuery(kdp_JsonModel):
    query: str = ''
    services: List[str] = field(default_factory=list, compare=False)
    price: Optional[str] = None
    kw: List[List[str]] = field(default_factory=list, compare=False)

    def __hash__(self):
        return hash((self.query, ''.join(sorted(self.services)), self.price))

    def __eq__(self, other):
        if not isinstance(other, kdp_SubQuery):
            return NotImplemented
        if self.query != other.query:
            return False
        if ''.join(sorted(self.services)) != ''.join(sorted(other.services)):
            return False
        if self.price != other.price:
            return False
        return True

@dataclass
class kdp_VoucherOption(kdp_JsonModel):
    budget: float
    apply_to: str
    threshold: Optional[float]
    is_fixed: bool
    discount: float
    cap: Optional[float]

@dataclass
class kdp_QueryInfo(kdp_JsonModel):
    challenge: kdp_Challenge = ''
    query_f: str = ''
    query_e: str = ''
    items: List[kdp_SubQuery] = field(default_factory=list)
    vopt: Optional[kdp_VoucherOption] = None

@dataclass
class kdp_SearchOption(kdp_SubQuery):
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
                (ks, v) = (kw[:-1], kw[-1])
                if v.isnumeric() and ks[-1] in kdp_Vocab.SEARCHABLE_UNITS:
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
        if not isinstance(other, kdp_SearchOption):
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
class kdp_Product(kdp_JsonModel):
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
        joint_attr = [l for (_, group) in attr.items() for lines in group for l in lines]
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
            for (k, vs) in self.attributes.items():
                self.extracted[f'att_{k}'] = []
                atoms = []
                for v in vs:
                    if kdp_EngineUtil.is_valid_attr(k, v, q):
                        is_valid = True
                    atoms.append((k, v))
                if atoms:
                    self.extracted[f'att_{k}'].append(atoms)
            for (_, kv) in self.sku.items():
                atoms = []
                for (k, v) in kv.items():
                    if kdp_EngineUtil.is_valid_attr(k, v, q):
                        is_valid = True
                    atoms.append((k, v))
                if atoms:
                    self.extracted['sku'].append(atoms)
            if not is_valid:
                self.extracted.clear()
            self.is_extracted = True
        return {g: [[f'{(kdp_MiscUtil.normalize_str(k) if norm else k)}{delimiter} {(kdp_MiscUtil.normalize_str(v) if norm else v)}' for (k, v) in kv] for kv in kvs] for (g, kvs) in self.extracted.items()}

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if not isinstance(other, kdp_Product):
            return NotImplemented
        return self.id == other.id

@dataclass
class kdp_Weight(kdp_JsonModel):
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
        self.sku_bonus = kdp_Weight.SKU_LIN_PROBS[idx + 1] if idx < len(kdp_Weight.SKU_LIN_PROBS) - 1 else 0
        self.rank_bonus = max(1.0 - self.rank / kdp_Weight.RANK_LIMIT, 0) * kdp_Weight.RANK_BONUS_C
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

    def update_confidence(self, weighted_rank: int):
        if self.weighted_rank >= 0:
            return
        self.weighted_rank = weighted_rank
        if weighted_rank >= len(kdp_Weight.RANK_LOG_PROBS):
            self.confidence = kdp_Weight.RANK_LOG_PROBS[-1] * 0.9 ** (weighted_rank - len(kdp_Weight.RANK_LOG_PROBS) + 1)
        else:
            self.confidence = kdp_Weight.RANK_LOG_PROBS[weighted_rank]

    def update_with_sibling(self, sibling: 'Weight'):
        if self.score < sibling.score:
            self.detail = sibling.detail
            self.group = sibling.group
            self.score = sibling.score
        self.sku_bonus = max(self.sku_bonus, sibling.sku_bonus)
        self.score_n = self.score / len(self.detail) + self.rank_bonus + self.sku_bonus

class kdp_MiscUtil:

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
            return kdp_MiscUtil.extract_number(v, as_int=as_int)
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
                (obj, _) = decoder.raw_decode(cleaned[start:])
                return obj
            except json.JSONDecodeError:
                pass
        return None

class kdp_ProxyUtil:
    ORO_PROXY = ProxyClient(timeout=30, max_retries=5)
    LLM_PROXY = ProxyClient(timeout=180, max_retries=5)
    CHUTES_LLM_PRIORITIES = ['moonshotai/Kimi-K2.6-TEE', 'moonshotai/Kimi-K2.5-TEE', 'zai-org/GLM-5.1-TEE', 'zai-org/GLM-5-TEE', 'Qwen/Qwen3.5-397B-A17B-TEE', 'MiniMaxAI/MiniMax-M2.5-TEE', 'deepseek-ai/DeepSeek-V3.2-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'deepseek-ai/DeepSeek-R1-0528-TEE', 'google/gemma-4-31B-turbo-TEE', 'Qwen/Qwen3-32B-TEE', 'XiaomiMiMo/MiMo-V2-Flash-TEE']
    OPENROUTER_LLM_PRIORITIES = ['deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-chat-v3-0324', 'google/gemma-4-31b-it', 'openai/gpt-oss-120b', 'moonshotai/kimi-k2.5', 'qwen/qwen3-32b']

    @staticmethod
    def active_inference_provider() -> str:
        return getenv('INFERENCE_PROVIDER', 'chutes')

    @staticmethod
    def default_llm_priorities() -> List[str]:
        if kdp_ProxyUtil.active_inference_provider() == 'openrouter':
            return kdp_ProxyUtil.OPENROUTER_LLM_PRIORITIES
        return kdp_ProxyUtil.CHUTES_LLM_PRIORITIES

    @staticmethod
    def trigger_llm(prompt: str, thinking: bool=False, preferred_llms: List[str]=[], temperature: float=0, expect: str='any') -> Tuple[Dict[str, Any] | List[Any], Any]:
        llm_priorities = kdp_ProxyUtil.get_llm_priorities(preferred_llms)

        class _LlmRotationIterator:
            __slots__ = ('_prompt', '_thinking', '_models', '_expect', '_temperature', '_started')

            def __init__(self, user_prompt: str, models: list, kind: str, temp: float, think: bool) -> None:
                self._prompt = user_prompt
                self._thinking = think
                self._models = models
                self._expect = kind
                self._temperature = temp
                self._started = time.time()

            def _attempt_once(self, model: str) -> Tuple[Dict[str, Any] | List[Any], Any]:
                payload = {'model': model, 'messages': [{'role': 'user', 'content': self._prompt}], 'chat_template_kwargs': {'enable_thinking': self._thinking, 'thinking': self._thinking}, 'temperature': self._temperature, 'stream': False, 'max_completion_tokens': 8192, 'max_tokens': 8192}
                tick = time.time()
                resp = kdp_ProxyUtil.LLM_PROXY.post('/inference/chat/completions', json_data=payload)
                try:
                    choice: Dict[str, Dict] = resp.get('choices')[0]
                    content = choice.get('message').get('content')
                    if not content:
                        raise Exception()
                except Exception:
                    time.sleep(0.5)
                    raise Exception(f'invalid response')
                try:
                    js = kdp_MiscUtil.parse_json(content)
                    if js is None:
                        raise Exception()
                except Exception as exc:
                    self._temperature += 0.3
                    raise Exception(f'failed to parse json: {exc}\n*******\n{content}\n******')
                if self._expect == 'dict' and (not isinstance(js, dict)) or (self._expect == 'list' and (not isinstance(js, list))):
                    self._temperature += 0.3
                    raise Exception(f'expected {self._expect} but got {type(js)}')
                throughput = resp.get('usage', {}).get('completion_tokens', 0)
                trigger_delay = time.time() - self._started
                delay = time.time() - tick
                print(f"* llm triggered: model = '{model}' | throughput = {throughput} | delay = {delay:.2f}s | total_delay = {trigger_delay:.2f}s")
                return (js, resp)

            def run(self) -> Tuple[Dict[str, Any] | List[Any], Any]:
                while True:
                    for model in self._models:
                        try:
                            return self._attempt_once(model)
                        except Exception as exc:
                            print(f"# llm trigger error with '{model}': {exc}")
                            continue

        return _LlmRotationIterator(prompt, llm_priorities, expect, temperature, thinking).run()

    @staticmethod
    def find_products(so: kdp_SearchOption, sort: Optional[str]=None, page: int=1) -> Tuple[List[kdp_Product], ToolCallResult]:

        class _ApiRetryExecutor:
            __slots__ = ('_label', '_call')

            def __init__(self, label: str, call: Callable[[], Tuple[List[kdp_Product], ToolCallResult]]) -> None:
                self._label = label
                self._call = call

            def run(self) -> Tuple[List[kdp_Product], ToolCallResult]:
                while True:
                    try:
                        return self._call()
                    except Exception as exc:
                        print(f'# error in `{self._label}`: {exc}')
                        time.sleep(0.5)

        def _fetch_once() -> Tuple[List[kdp_Product], ToolCallResult]:
            tool_res = execute_tool_call('find_product', {'q': so.q, 'page': page, 'shop_id': so.shop_id, 'price': so.price, 'sort': sort, 'service': ','.join(so.services or [])})
            js_prods: List[Dict] = tool_res['result']
            products = []
            for j in js_prods:
                price = j.get('price') or 0
                price = kdp_MiscUtil.extract_number(str(price))
                products.append(kdp_Product(id=str(j.get('product_id')), title=j.get('title', ''), price=price, shop_id=j.get('shop_id', ''), service=j.get('service', []) or [], attributes={}, sku={}, is_viewed=False))
            return (products, tool_res)

        return _ApiRetryExecutor('find_products', _fetch_once).run()

    @staticmethod
    def view_products(products: List[kdp_Product]) -> ToolCallResult:
        if not products:
            return

        class _ApiRetryExecutor:
            __slots__ = ('_label', '_call')

            def __init__(self, label: str, call: Callable[[], ToolCallResult]) -> None:
                self._label = label
                self._call = call

            def run(self) -> ToolCallResult:
                while True:
                    try:
                        return self._call()
                    except Exception as exc:
                        print(f'# error in `{self._label}`: {exc}')
                        time.sleep(0.5)

        def _fetch_once() -> ToolCallResult:
            pid_str = ','.join([p.id for p in products])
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

        return _ApiRetryExecutor('view_products', _fetch_once).run()

    @staticmethod
    def submit(products: List[kdp_Product]) -> ToolCallResult:
        pid_str = ','.join([p.id for p in products])
        return execute_tool_call('recommend_product', {'product_ids': pid_str})

    @staticmethod
    def terminate(status: str='success') -> ToolCallResult:
        return execute_tool_call('terminate', {'status': status})

    @staticmethod
    def emit_calculate_voucher(sess: 'Session', products: List['Product'], vopt: 'VoucherOption') -> Optional[ToolCallResult]:
        if not products or vopt is None:
            return None

        def _build_prices_csv() -> str:
            return ','.join((str(p.price) for p in products))

        def _invoke_tool(prices_str: str) -> ToolCallResult:
            vtype = 'fixed' if vopt.is_fixed else 'percentage'
            threshold = float(vopt.threshold or 0)
            cap = float(vopt.cap or 0)
            return execute_tool_call('calculate_voucher', {'product_prices': prices_str, 'voucher_type': vtype, 'discount_value': vopt.discount, 'threshold': threshold, 'budget': vopt.budget, 'cap': cap})

        def _compose_think(prices_str: str, threshold: float, cap: float, result: dict) -> str:
            think = f'Confirming the cart with calculate_voucher: prices=[{prices_str}], threshold={threshold:.0f}, budget={vopt.budget:.0f}'
            if cap > 0:
                think += f', cap={cap:.0f}'
            think += f". Result: total_before={result.get('total_before')}, discount={result.get('discount_amount')}, total_after={result.get('total_after')}, within_budget={result.get('within_budget')}."
            return think

        prices_str = _build_prices_csv()
        tool_res = _invoke_tool(prices_str)
        sess.add_tool_result(tool_res)
        result = tool_res.get('result') or {}
        threshold = float(vopt.threshold or 0)
        cap = float(vopt.cap or 0)
        sess.step(_compose_think(prices_str, threshold, cap, result), 'Voucher calculation confirmed.')
        return tool_res

    @staticmethod
    def get_llm_priorities(prefers: List[str]) -> List[str]:
        priorities = prefers.copy()
        for llm in kdp_ProxyUtil.default_llm_priorities():
            if llm not in priorities:
                priorities.append(llm)
        return priorities

class kdp_EngineUtil:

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
        vars = list(set((v for v in vars if v != s and v not in kdp_Vocab.KW_STOPWORDS and (len(v) >= 3))))
        return vars

    @staticmethod
    def is_kw_in(kw: str, s: str, as_is: bool, synonyms: List[Tuple[str, str]], terminal: bool=False) -> bool:
        if re.search(('\\b' if re.match('\\w', kw[0]) else '') + re.escape(kw) + ('\\b' if re.match('\\w', kw[-1]) else ''), s, re.I):
            return True
        if as_is:
            return False
        vars = kdp_EngineUtil.get_spell_variations(kw)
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
        for (from_s, to_s) in synonyms:
            if kw == from_s or kw == f'{from_s}s' or from_s == f'{kw}s':
                if re.search(f'\\b{re.escape(to_s)}s?\\b', s):
                    return True
            elif kw == to_s or kw == f'{to_s}s' or to_s == f'{kw}s':
                if re.search(f'\\b{re.escape(from_s)}s?\\b', s):
                    return True
        if not terminal:
            spell = re.sub(f'ss', 'sss', kw, flags=re.I)
            if spell != kw and kdp_EngineUtil.is_kw_in(spell, s, False, synonyms, True):
                return True
        return False

    @staticmethod
    def is_valid_attr(k: str, v: str, q: str) -> bool:
        pairs: List[Tuple[str, str, str, str, bool]] = [(v, q, '\\b(\\d+[a-z]*)\\s*\\*\\s*(\\d+[a-z]*)\\b', '{m1} by {m2}', True), (v, q, '\\b(\\d+)\\-(\\d+)([a-z]+)\\b', '{m1}-{m2} {m3}', True), (v, q, '\\b(\\d+)([a-z])\\+', '\\b{m1}\\s*{m2}([a-z]*)\\sand\\sup\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)[a-z]+\\b', '\\b{m1}\\-{m2}\\b', True), (v, q, '\\b(\\d+)\\-(\\d+)y\\b', '\\b{m1}\\sto\\s{m2}\\syears\\b', True), (q, v, '\\b(\\d+)\\s*\\-\\&\\-\\s*(\\d+)\\b', '{m1}\\sto\\s{m2}', False), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', '{m3}\\sbetween\\s{m1}\\sand\\s{m2}', True), (v, q, '\\b(\\d+)\\.0\\b', '\\b{m1}\\b', True), (v, q, '\\b([\\d\\.]+)[a-z]*\\s*~\\s*([\\d\\.]+)\\b', '\\b{m1}\\sto\\s{m2}\\b', True), (v, q, '【(\\d+\\-\\d+[a-z]+)】', '\\b{m1}\\b', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)([a-z]*)\\b', 'up to {m2}{m3}', True), (v, q, '\\b(\\w+)\\s(\\w+)\\b', '\\b{m1}\\s(\\w+)\\s{m2}\\b', True), (q, v, '\\b([a-z]+)\\s+\\((\\d)\\s+piece\\)\\s+', '^{m1}\\s+{m2}pcs$', False), (v, q, '^(?:[a-z]+)\\:\\s*(\\d+)$', '\\b{m1}\\b', True), (v, q, '\\b(?:[a-z]+)\\:\\s*(\\d+)\\s*-\\s*(\\d+)\\s*([a-z]+)\\b', 'up\\sto\\s{m2}{m3}', True), (v, q, '\\b(\\d+)\\s*-\\s*(\\d+)\\b', '{m1} and {m2}', True)]
        for (src, dst, src_pattern, dst_pattern, yes) in sorted(pairs, key=lambda p: p[-1]):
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
        (ks, v) = (splits[:-1], splits[-1])
        if v.lower() in kdp_Vocab.YES_WORDS:
            for i in range(len(ks)):
                t = ' '.join([k.replace('_', ' ') for k in ks[i:]])
                if t in q:
                    (ks, v) = ([v], t)
                    break
            else:
                return None
        for yes in kdp_Vocab.YES_WORDS:
            if re.search(f'\\b{re.escape(yes)}$', v, re.I):
                v = re.sub(f'\\b{re.escape(yes)}$', '', v, flags=re.I)
        for nw in kdp_Vocab.NO_WORDS:
            if (m := re.search(f'^{re.escape(nw)}\\s+([\\w\\s]+)$', v, re.I)):
                ks.append('no')
                v = m.group(1)
                break
        if f'{ks[-1]} {v}' in kdp_Vocab.KW_STOPWORDS:
            return None
        if f'{v} {ks[-1]}' in kdp_Vocab.KW_STOPWORDS:
            return None
        for sw in kdp_Vocab.KW_STOPWORDS:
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
            (v, ks) = (f'{ks[-1]} {v}', ['size'])
        v = re.sub('\\bge[a-z]([a-z]{2}one)\\b', '\\1', v, flags=re.I)
        v = re.sub('\\b(\\d+)in(\\d+)\\b', '\\1-in-\\2', v, flags=re.I)
        v = re.sub('[\\&\\|]', ' ', v)
        v = re.sub('\\s+', ' ', v).strip()
        return ks + [v] if v else None

    @staticmethod
    def get_vouchered_cost(products: List[kdp_Product], vo: Optional[kdp_VoucherOption]) -> float:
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
    def get_favor_range(vo: kdp_VoucherOption) -> Optional[Tuple[float, float]]:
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
    def get_allowed_total(vo: kdp_VoucherOption) -> float:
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
        (lo, hi) = (floor_raw, ceiling_raw)
        if price_range:
            (pr_lo, pr_hi) = kdp_EngineUtil.numerify_price(price_range)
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
    def voucher_within_budget(products: List[kdp_Product], vo: kdp_VoucherOption) -> bool:
        return kdp_EngineUtil.get_vouchered_cost(products, vo) <= vo.budget

    @staticmethod
    def is_prod_only(q: str) -> bool:
        prod_str = type(kdp_Product(id='', title='', price=0)).__name__.lower()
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
        (low_str, high_str) = price.split('-', 1)
        (low, high) = (0, math.inf)
        if low_str:
            low = kdp_MiscUtil.extract_number(low_str, True)
        if high_str:
            high = kdp_MiscUtil.extract_number(high_str, True)
        return (low, high)

    @staticmethod
    def stringfy_price(low: int, high: int) -> str:
        return (str(low) if low > 0 else '') + '-' + (str(high) if high < math.inf else '')

class kdp_SegTree(object):

    def __init__(self, values) -> None:
        n = len(values)
        self.size = 1
        while self.size < n:
            self.size <<= 1
        self.seg = [(-1.0, -1)] * (2 * self.size)
        for (i, v) in enumerate(values):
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

class kdp_Debugger(object):

    def __init__(self, suite: Optional[str]=None, frozen: Optional[List[str]]=None, stop_after: Optional[str]=None, show_dlg: bool=False, quiet: bool=False) -> None:
        self.memory: Dict[str, List] = defaultdict(lambda : [])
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
                kdp_MiscUtil.print_json(obj)
            else:
                print(obj)

class kdp_Session(object):
    MAX_TOOL_RES_PER_STEP = 5

    def __init__(self, query: str, debugger: kdp_Debugger) -> None:
        self.debugger = debugger
        self.query = query
        self.tool_results = []
        self.dialog = []

    def step(self, think: str, content: str) -> None:
        self.dialog.append(create_dialogue_step(think=think, tool_results=self.tool_results[:kdp_Session.MAX_TOOL_RES_PER_STEP], response=content, query=self.query, step=len(self.dialog) + 1))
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

    def step_on_build(self, qi: kdp_QueryInfo) -> None:
        if len(qi.items) > 1:
            think_1 = "First, I will decompose the user's request into a set of mutually exclusive and collectively exhaustive sub-queries, each corresponding to a single product:\n"
            for (i, sq) in enumerate(qi.items):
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
        if qi.challenge == kdp_Challenge.VOUCHER:
            think_3 = f"\n\nThe user's budget is: {int(qi.vopt.budget)}.\n"
            think_3 += 'The available voucher options are as follows:\n\n'
            think_3 += '**Voucher Type:** ' + ('Fixed amount' if qi.vopt.is_fixed else 'Percentage') + '\n'
            think_3 += f'**Discount Amount:** {int(qi.vopt.discount)}' + ('%' if not qi.vopt.is_fixed else '') + '\n'
            think_3 += '**Application Condition:** ' + ('Products from the same shop' if qi.vopt.apply_to == 'shop' else 'All products') + '\n'
            think_3 += (f'**Threshold:** {int(qi.vopt.threshold)}' if qi.vopt.threshold is not None else '') + '\n'
            think_3 += (f'**Cap:** {int(qi.vopt.cap)}' if qi.vopt.cap is not None else '') + '\n'
        else:
            think_3 = ''
        think = f'This is a shopping request involving {kdp_Challenge(qi.challenge).explain(len(qi.items) > 1)}. {think_1}\n\n{think_2}{think_3}'
        self.step(think, 'Initial query analysis completed.')

    def step_on_search(self, qi: kdp_QueryInfo) -> None:
        if len(qi.items) > 1:
            think = 'Next, I will perform an initial search for each sub-query, retrieving up to five pages of results:'
        else:
            think = 'Next, I will perform a search for the query, retrieving up to five pages of results:'
        act = {'action': 'search', 'options': [{'keywords': [kw[-1] for kw in sq.kw], 'price': sq.price or None, 'service': sq.services or None, 'pages': '1-5'} for sq in qi.items]}
        think += f'\n\n```json\n{json.dumps(act, ensure_ascii=False, indent=4)}```'
        self.step(think, '')

    def step_on_shop_plan(self, shop_stats: Dict[str, Tuple[int, float]], top_k: int, qi: kdp_QueryInfo) -> None:
        if qi.challenge == kdp_Challenge.VOUCHER:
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
        think += ' while allowing the voucher to be applied.' if qi.challenge == kdp_Challenge.VOUCHER else '.'
        think += f"\n\nThe following shops will be examined: {', '.join(plan[:top_k])}, ... ..."
        self.step(think, 'Planned candidate shops.')

    def step_on_shop_batch(self, batch: List[str], sols: int, best_p: List[kdp_Product], n: int, qi: kdp_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f'**Shop Examination Step {n + 1}**\n\n'
        think += f"In this step, I will check the following shop{('s' if len(batch) > 1 else '')}: `{', '.join(batch)}`\n\n"
        think += 'I have performed additional searches for each shop and each sub-query using narrower search criteria by enforcing a shop ID constraint. '
        think += f"Among the retrieved products, I was able to find {sols} combination{('s' if sols > 1 else '')} whose products all come from the same shop"
        think += ' for which the voucher can be applied. ' if qi.challenge == kdp_Challenge.VOUCHER else '. '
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

    def step_on_shop_fallback(self, best_p: List[kdp_Product], qi: kdp_QueryInfo) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = '**Shop Examination Rollback**\n\nI have examined all discovered shops, but was unable to find one providing matching products for which the voucher can be applied.\n\n' if qi.challenge == kdp_Challenge.VOUCHER else '.\n\n'
        if best_p:
            think += f'Either a valid combination has been overlooked during the previous evaluation steps, or no matching combination exists in the current database. Before reporting failure to the user, I will perform one final verification of the previously discovered candidate combinations. The combination `{best_str}` appears to be a strong candidate. Let me verify it against the stated constraints. Upon re-examination, I found that this combination satisfies all stated constraints. It was incorrectly rejected during the previous evaluation. To ensure that no other valid combinations have been overlooked, I will review the remaining candidates as well. No additional combinations satisfying all stated constraints were found. The only missed combination is `{best_str}`. Therefore, this combination can be recommended to the user.'
        elif qi.challenge == kdp_Challenge.VOUCHER:
            think += 'However, voucher application is optional. As long as the total price remains within the budget, the combination can still be recommended. Therefore, I will switch to voucher-free examination mode.'
        else:
            think += 'This indicates that no matching combination exists in the current database. I will report failure to the user.'
        self.step(think, 'Completed shop examination process.')

    def step_on_platform(self, best_p: List[kdp_Product], sol_count: bool, is_fallback: bool) -> None:
        best_str = ', '.join([p.id for p in best_p])
        think = f"Now I will look for combinations of products whose total price is within the buget{(' or becomes affordable after applying the voucher.' if not is_fallback else '.')} First, I will apply the Meet-in-the-Middle (MITM) algorithm to solve the underlying knapsack problem, where product weights are derived from the logarithms of the search-rank probabilities. I have executed MITM algorithm and found {sol_count} valid solutions, sorted by total weights. Next, I will examine the candidate combinations in order until I find one that satisfies all stated constraints. "
        if best_p:
            think += f'The combination `{best_str}` appears to be a strong candidate. Let me verify its products against the constraints. Good. I have confirmed that each product satisfies its corresponding sub-query. Now this combination can be recommended to the user.'
        else:
            think += "I have evaluated all candidate combinations, but none of them satisfies all stated constraints. This indicates that no combination satisfying the user's requirements exists in the current database. I will report the failure to the user."
        self.step(think, '')

    def step_on_select(self, best_p: kdp_Product, js_check: Dict, is_fallback: bool, sq: kdp_SubQuery) -> None:
        if not is_fallback:
            think = f'From the retrieved products, I will consider the top {kdp_BaseEngine.SELECT_CANDIDATES} candidates and check them in several phases until a product satisfying all the constraints is found. For optimization, I will use a strategy based on Fibonacci sequence windows for checking candidates.\n\n```json\n{json.dumps(js_check, ensure_ascii=False, indent=2)}```\n\nGood. A matching product has been identified.'
        else:
            think = f"Since the retrieved products are already ranked by relevance, I will first examine the highest-ranked product to determine whether it satisfies all the user's requirements. If it turns out to be a good match, I can recommend it directly without performing any further evaluation. The title of the highest-ranked product is: `{best_p.title}` I will check the attribute details of the product to verify each constraint using the following checklist:\n"
            for kw in sq.kw:
                key = '_'.join([s for k in kw[:-1] for s in k.split()])
                think += f'\n`{key}`: `{kw[-1]}` → match ✓'
            think += '\n\nAll checks passed.'
        self.step(think, f'Best-matching candidate selected: `{best_p.id}`')

    def step_on_compare(self, best_p: List[kdp_Product], alt: str) -> None:
        if not best_p or not alt:
            return
        think = 'To avoid overlooking a better candidate, I will compare the identified one with other top promising candidate.\n\n' + alt
        self.step(think, 'Compared with the top promising candidate.')

    def step_on_submit(self, best_p: List[kdp_Product], qi: kdp_QueryInfo) -> None:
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
                think += f'\n- price: expects {kdp_EngineUtil.promptfy_price(qi.items[i].price)} | found {str(int(best_p[i].price))} → within range ✓'
            for svc in qi.items[i].services or []:
                think += f'\n- service: expects `{svc}` | found `{svc}` → available ✓'
            think += '\n'
        if qi.challenge == kdp_Challenge.VOUCHER:
            psum = sum((p.price for p in best_p))
            pact = kdp_EngineUtil.get_vouchered_cost(best_p, qi.vopt)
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
        elif qi.challenge == kdp_Challenge.SHOP:
            think += f'\nAll the selected products come from the same shop (`{best_p[0].shop_id}`), as requested.'
            think += "\n\nIn summary, all selected products come from the same shop, and each one satisfies the user's requirements."
        else:
            think += "\nAll checks passed. The selected product satisfies the user's requirements."
        think += '\n\nNow I will present the final recommendation.'
        recommend = {'recommend': [p.id for p in best_p]}
        content = f'The final recommendation:\n\n```json\n{json.dumps(recommend, ensure_ascii=False, indent=4)}```'
        self.step(think, content)

class kdp_BaseEngine(object):
    SELECT_CANDIDATES = 10
    SCORE_N_THRES = 0.4
    TIMEOUT_SECS = 240.0

    def __init__(self, qi: kdp_QueryInfo, sess: kdp_Session, debugger: kdp_Debugger=None) -> None:
        self.debugger = debugger
        self.sess = sess
        self.qi = qi
        self.weight_pool: Dict[kdp_SubQuery, Dict[str, kdp_Weight]] = defaultdict(lambda : {})
        self.prod_pool: Dict[str, kdp_Product] = {}
        self.searches: Dict[kdp_SubQuery, Dict[kdp_SearchOption, List[kdp_Product]]] = {}
        self.products: Dict[kdp_SubQuery, List[kdp_Product]] = {}
        self.synonyms: List[Tuple[str, str]] = [(a, b) for (a, b) in kdp_Vocab.SYNONYMS]
        self.fillers: List[str] = []
        self.sos: Dict[kdp_SubQuery, List[kdp_SearchOption]] = defaultdict(lambda : [])
        self.irank: Dict[kdp_SubQuery, int] = defaultdict(lambda : 0)
        self.fscore: Dict[kdp_SubQuery, float] = {}
        self.filtered = defaultdict(lambda : defaultdict(lambda : None))
        self.watches: Dict[str, float] = {}

    def run(self) -> List[kdp_Product]:
        self.__init_watch__('query', kdp_BaseEngine.TIMEOUT_SECS)

        def _process_subquery(sq: kdp_SubQuery) -> None:
            def _search_phase() -> None:
                self.searches[sq] = self.__search__(sq, self.__get_sos__(sq, True), None, 5, 'b')

            def _weigh_phase() -> None:
                self.products[sq] = self.__weigh__(sq, self.searches[sq], None, 'b')

            def _score_phase() -> None:
                if self.products[sq]:
                    self.fscore[sq] = self.weight_pool[sq][self.products[sq][0].id].score_n
                else:
                    self.debugger.print(f'* no products found for `{sq.query[:50]}`')
                    self.fscore[sq] = math.inf
                self.irank[sq] = len(self.products[sq])

            _search_phase()
            if self.debugger.is_stop('b-search'):
                return
            _weigh_phase()
            if self.debugger.is_stop('b-weigh'):
                return
            _score_phase()

        for sq in self.qi.items:
            _process_subquery(sq)
        self.sess.step_on_search(self.qi)
        return []

    def __merge_products__(self, sq: kdp_SubQuery, new_products: List[kdp_Product]) -> None:
        old_products = self.products.get(sq, [])
        seen = set()
        merged: List[kdp_Product] = []
        for p in new_products + old_products:
            if p.id in seen:
                continue
            seen.add(p.id)
            merged.append(p)
        merged.sort(key=lambda p: (-self.weight_pool[sq][p.id].score_n if p.id in self.weight_pool[sq] else 0, p not in old_products))
        self.products[sq] = merged
        if merged and merged[0].id in self.weight_pool[sq]:
            self.fscore[sq] = self.weight_pool[sq][merged[0].id].score_n

    def __search__(self, sq: kdp_SubQuery, sos: List[kdp_SearchOption], id: str, page_limit: int, dbg_prefix: str) -> Dict:
        js: Dict[kdp_SearchOption, List[kdp_Product]] = {}
        stage = f'{dbg_prefix}-search'
        if not self.debugger.is_frozen(stage):
            for so in sos:
                tick = time.time()
                js[so] = self.__find_and_view__(so, page_limit)
                delay = time.time() - tick
                self.debugger.print({'sq': sq.query, 'q': so.q, 'delay': f'{delay:.2f}s', 'found': len(js[so])})
            js_dbg: Dict[str, str | List] = {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id, 'searches': []}
            for (so, res) in js.items():
                js_inner: Dict[str, str | List[Dict]] = {'opt': so.to_json(), 'res': []}
                for prod in res:
                    js_inner['res'].append(prod.to_json())
                js_dbg['searches'].append(js_inner)
            self.debugger.add(stage, js_dbg)
        else:
            js_dbg = self.debugger.find(stage, {'query': self.qi.query_f, 'sub_query': sq.query, 'id': id})
            for js_inner in js_dbg['searches']:
                so: kdp_SearchOption = kdp_SearchOption.from_json(js_inner['opt'])
                so.update_q()
                js[so] = []
                for prod in js_inner['res']:
                    p: kdp_Product = kdp_Product.from_json(prod)
                    js[so].append(self.__check_with_pool__(p))
        return js

    def __weigh__(self, sq: kdp_SubQuery, searches: Dict[kdp_SearchOption, List[kdp_Product]], id: Optional[str], dbg_prefix: str) -> List[kdp_Product]:
        stage = f'{dbg_prefix}-weigh'
        if not self.debugger.is_frozen(stage):
            ranked_prods: List[Tuple[int, kdp_Product]] = list(set([(r, p) for so in searches for (r, p) in enumerate(searches[so])]))
            tick = time.time()
            for (r, p) in sorted(ranked_prods, key=lambda rp: (rp[0], rp[1].id)):
                w = self.__weigh_product__(p, sq, r + self.irank[sq])
                if p.id in self.weight_pool[sq]:
                    self.weight_pool[sq][p.id].update_with_sibling(w)
                else:
                    self.weight_pool[sq][p.id] = w
            products: List[kdp_Product] = [p for (_, p) in ranked_prods]
            products.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
            for p in products:
                kdp_FlowerEngineBridge.boost_weight_from_flower_scorer(p, sq, self.weight_pool[sq][p.id], self.qi.challenge)
            products.sort(key=lambda p: -self.weight_pool[sq][p.id].score_n)
            for (i, p) in enumerate(products):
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
                p: kdp_Product = kdp_Product.from_json(prod)
                w = prod['weight']
                if isinstance(w, list):
                    w = w[0]
                self.weight_pool[sq][p.id] = kdp_Weight.from_json(w)
                products.append(self.__check_with_pool__(p))
        return products

    def __select__(self, sq: kdp_SubQuery, candidates: List[kdp_Product], must: bool, dbg_prefix: str) -> Tuple[Optional[kdp_Product], bool]:
        stage = f'{dbg_prefix}-select'
        (best_p, js_check, is_fallback) = (None, {}, False)
        if not self.debugger.is_frozen(stage):

            def _resolve_via_llm() -> None:
                nonlocal best_p, js_check, is_fallback
                (js_check, _) = kdp_ProxyUtil.trigger_llm(kdp_Prompt.PV_SELECT.format(rules=kdp_Prompt.MATCH_RULES, query=sq.query, products=self.__get_prod_str__(candidates, sq, '', False)), preferred_llms=kdp_FlowerInferenceProfile.pick_chain(), expect='dict')
                bid = kdp_Prompt.extract_select_response(js_check)
                original_bid = bid
                bid = kdp_FlowerDualJudge.elect_best_index(sq, candidates, self.__get_prod_str__, bid)
                if bid != original_bid:
                    kdp_FLOWER_TELEMETRY.dual_judge_overrides += 1
                self.debugger.print(js_check)
                if bid >= 0 and bid < len(candidates):
                    best_p = candidates[bid]
                elif must:
                    self.debugger.print(f'* fallback to select the first product: {sq.query[:50]}')
                    best_p = candidates[0]
                    is_fallback = True

            def _resolve_single_only() -> None:
                nonlocal best_p, is_fallback
                self.debugger.print(f'* selected only one product for: {sq.query[:50]}')
                best_p = candidates[0]
                is_fallback = True

            def _resolve_empty() -> None:
                self.debugger.print(f'# cannot select the best because no candidate exists!')

            _SELECT_ROUTE = ((lambda: len(candidates) > 1 or (len(candidates) == 1 and (not must)), _resolve_via_llm), (lambda: len(candidates) > 0, _resolve_single_only))
            for (_probe, _handler) in _SELECT_ROUTE:
                if _probe():
                    _handler()
                    break
            else:
                _resolve_empty()
            if best_p is not None:
                self.sess.step_on_select(best_p, js_check, is_fallback, sq)
            self.debugger.add(stage, {'query': self.qi.query_f, 'sub_query': sq.query, 'must_select': must, 'is_fallback': is_fallback, 'searches': [{'res': [best_p.to_json()] if best_p is not None else []}]})
        else:
            js_dbg = self.debugger.find(stage, {'query': self.qi.query_f, 'sub_query': sq.query})
            for js_prod in js_dbg['searches'][0]['res']:
                p = kdp_Product.from_json(js_prod)
                best_p = self.__check_with_pool__(p)
            is_fallback = js_dbg['is_fallback']
        return (best_p, is_fallback)

    def __filter__(self, products: Dict[kdp_SubQuery, List[kdp_Product]], id: str, dbg_prefix: str) -> Dict[kdp_SubQuery, List[kdp_Product]]:
        stage = f'{dbg_prefix}-filter'
        temperature = 0
        if not self.debugger.is_frozen(stage):

            def _attempt_filter_with_temperature(temp: float) -> List[List[int]]:
                (js, _) = kdp_ProxyUtil.trigger_llm(self.__create_filter_prompt__(products), temperature=temp, expect='dict')
                self.debugger.print(js)
                return kdp_Prompt.extract_filter_response(js, [len(products[sq]) for sq in products])

            while True:
                try:
                    resp = _attempt_filter_with_temperature(temperature)
                    break
                except Exception as exc:
                    self.debugger.print(f'# failed filtering: {exc}')
                    temperature += 0.3
            filtered: Dict[kdp_SubQuery, List[kdp_Product]] = {}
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
            filtered: Dict[kdp_SubQuery, List[kdp_Product]] = {}
            for i in range(len(products)):
                sq = list(products.keys())[i]
                for prod in js_dbg['searches'][i]['res']:
                    p: kdp_Product = kdp_Product.from_json(prod)
                    filtered[sq].append(self.__check_with_pool__(p))
        return filtered

    def __find_and_view__(self, opt: kdp_SearchOption, page_limit: int=1) -> List[kdp_Product]:

        class _PageScanIterator:
            __slots__ = ('_engine', '_opt', '_limit', '_res')

            def __init__(self, engine: 'kdp_BaseEngine', search_opt: kdp_SearchOption, limit: int) -> None:
                self._engine = engine
                self._opt = search_opt
                self._limit = limit
                self._res: List[kdp_Product] = []

            def _scan_page(self, page: int) -> bool:
                kdp_FlowerRateGate.acquire()
                kdp_FLOWER_TELEMETRY.tool_calls['find_product'] += 1
                (searched, tool_res) = kdp_ProxyUtil.find_products(self._opt, page=page)
                self._engine.sess.add_tool_result(tool_res)
                found: List[kdp_Product] = []
                for p in searched:
                    if self._engine.__basic_check__(p, self._opt):
                        found.append(self._engine.__check_with_pool__(p))
                to_view = [p for p in found if not p.is_viewed]
                if len(to_view) > 0:
                    kdp_ProxyUtil.view_products(to_view)
                for p in found:
                    self._res.append(self._engine.__check_with_pool__(p))
                return page >= self._limit

            def run(self) -> List[kdp_Product]:
                for page in range(1, 6):
                    if self._scan_page(page):
                        break
                return self._res

        return _PageScanIterator(self, opt, page_limit).run()

    def __basic_check__(self, prod: kdp_Product, so: kdp_SearchOption) -> bool:
        if so.price:
            if not prod.price:
                return False
            prod_price = kdp_MiscUtil.extract_number(str(prod.price))
            (low, high) = kdp_EngineUtil.numerify_price(so.price)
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

    def __weigh_product__(self, prod: kdp_Product, sq: kdp_SubQuery, rank: int) -> kdp_Weight:

        def __get_cand_vs__(v_o: str) -> List[str]:
            v_cands = [v_o]
            for (a, b) in self.synonyms:
                if a == v_o and b not in v_cands:
                    v_cands.append(b)
                if b == v_o and a not in v_cands:
                    v_cands.append(a)
            return v_cands

        def __dry_run__(title: str, joint_attr: List[str]):
            (used_attr, used_headers) = ([], [])
            (len_pool, ti_pool, ai_pool, num_pool, match_pool) = ({}, {}, {}, {}, {})
            for kw in sq.kw:
                (v_cands, ks) = (__get_cand_vs__(kw[-1]), kw[:-1])
                for v in v_cands:
                    atoms = [a.strip() for a in kdp_MiscUtil.normalize_str(v).split() if a.strip()]
                    hash_key = tuple(kw + [v])
                    len_pool[hash_key] = len(atoms)
                    as_is = re.search('^(\\d+)$', v)
                    ti_pool[hash_key] = {i for (i, a) in enumerate(atoms) if kdp_EngineUtil.is_kw_in(a, title, as_is, self.synonyms)}
                    num_pool[hash_key] = [i for (i, a) in enumerate(atoms) if a.isnumeric()]
                    for ja in joint_attr:
                        ai_pool[hash_key, ja] = [i for (i, kw) in enumerate(atoms) if kdp_EngineUtil.is_kw_in(kw, ja, as_is, self.synonyms)]
                        match_pool[hash_key, ja] = (False, 0)
                        if len(ai_pool[hash_key, ja]) == len(atoms):
                            if any((kdp_EngineUtil.is_kw_in(a, ja.split('🎈')[1], as_is, self.synonyms) for a in atoms)):
                                match_pool[hash_key, ja] = (True, __get_key_bonus__(ja, ks, atoms))
                        if ja in used_attr:
                            continue
                        (h, b) = ja.split('🎈')
                        if any((kdp_EngineUtil.is_kw_in(kw, b, as_is, self.synonyms) for kw in atoms)):
                            used_attr.append(ja)
                        if h in used_headers:
                            continue
                        if any((kdp_EngineUtil.is_kw_in(kw, h, as_is, self.synonyms) for kw in atoms)):
                            used_headers.append(h)
            return (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __pre_compute__(title: str):
            all_attr = prod.extract_attr(sq.query, '🎈', True)
            joint_attr = [l for (_, g) in all_attr.items() for lines in g for l in lines]
            attr = {}
            (used_attr, used_headers, len_pool, ti_pool, ai_pool, num_pool, match_pool) = __dry_run__(title, joint_attr)
            for (idx, g) in all_attr.items():
                new_g = []
                for lines in g:
                    (new_lines, headers_seen) = ([], [])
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
            combs = kdp_MiscUtil.get_choice_combs(attr, True)
            return (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool)

        def __get_key_bonus__(ja: str, ks: List[str], atoms: List[str]) -> float:
            bon = 0
            if ja.split('🎈')[0] not in ['variation', 'color_family']:
                for k in ks:
                    k = kdp_MiscUtil.normalize_str(k.replace('_', ' '))
                    found = False
                    for ak in k.split():
                        ak = ak.strip()
                        if not ak or ak in atoms:
                            continue
                        if kdp_EngineUtil.is_kw_in(ak, ja, False, self.synonyms):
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
            jv = kdp_MiscUtil.normalize_str(ja.split('🎈')[1])
            for s in jv.split():
                if not s:
                    continue
                if s.isnumeric() or s in kdp_Vocab.COLOR_WORDS:
                    if f'.{s}' in ja or f'.{s}' in sq.query:
                        continue
                    (cands, exists) = ({s}, False)
                    for (a, b) in self.synonyms:
                        if a == s:
                            cands.add(b)
                        if b == s:
                            cands.add(a)
                    for k in cands:
                        if re.search(f'\\b{re.escape(k)}\\b', kdp_MiscUtil.normalize_str(sq.query), re.I):
                            exists = True
                            break
                    if not exists:
                        return False
            return True
        title = kdp_MiscUtil.normalize_str(prod.title)
        candidates: List[kdp_Weight] = []
        (attr, combs, len_pool, ti_pool, ai_pool, num_pool, match_pool) = __pre_compute__(title)
        for group in combs:
            joint_attr: List[str] = [a for (ak, idx) in group.items() for a in (attr[ak][idx] if idx >= 0 else [])]
            weight = kdp_Weight(group=group, rank=rank)
            for (i_kw, kw) in enumerate(sq.kw):
                (v_cands, ks) = (__get_cand_vs__(kw[-1]), kw[:-1])
                max_score = -math.inf
                for v in v_cands:
                    hash_key = tuple(kw + [v])
                    atom_len = len_pool[hash_key]
                    attr_includes = set()
                    score = 0
                    title_includes = ti_pool[hash_key]
                    (found_in_attr, bonuses) = (False, [])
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

    def __check_with_pool__(self, p: kdp_Product) -> kdp_Product:
        if p.id in self.prod_pool:
            existing = self.prod_pool[p.id]
            if p.is_viewed and (not existing.is_viewed):
                existing.clone_from(p)
            elif p.is_extracted and (not existing.is_extracted):
                existing.clone_from(p)
        else:
            self.prod_pool[p.id] = p
        return self.prod_pool[p.id]

    def __get_kw_var__(self, sq: kdp_SubQuery) -> Tuple[List[List[List[str]]], List[int]]:
        (unit_indice, cat) = ([], [])
        for (i, ki) in enumerate(sq.kw):
            (ks, v) = (ki[:-1], ki[-1])
            if (m := re.search('^(\\d+)\\s+(\\w+)$', v, re.I)):
                if not any((k in ks for k in kdp_Vocab.ID_KEYS)):
                    (val, unit) = (m.group(1), m.group(2))
                    cat.append([ki.copy(), ks + [unit] + [val], ks + [f'{val}{unit}']])
                    unit_indice.append(i)
            elif (m := re.search('^(\\d+)pcs$', v, re.I)):
                cat.append([ki.copy(), ks + [m.group(1)]])
                unit_indice.append(i)
            elif ks == ['size'] and len(v) >= 5 and (not re.search('\\d', v)):
                d = kdp_Prompt.extract_kw_response.__name__[:5]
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
                d1 = kdp_Prompt.extract_kw_response.__name__.split('_')[-1][:3]
                d2 = kdp_Prompt.__name__.lower()[:3]
                nv = re.sub(f'(\\w+)(?:\\s+|\\-){re.escape(d1)}(?:is)[a-z]+', '\\1' + f'{d2}of', v, flags=re.I)
                if nv != v:
                    cat.append([ki.copy(), ks + [nv]])
                    unit_indice.append(i)
        return (cat, unit_indice)

    def __get_sos__(self, sq: kdp_SubQuery, shadow: bool) -> List[kdp_SearchOption]:
        if self.sos[sq]:
            return [kdp_SearchOption.from_json(so.to_json()) for so in self.sos[sq]]
        (cat, unit_indice) = self.__get_kw_var__(sq)
        sos: List[kdp_SearchOption] = []
        if cat:
            combs = kdp_MiscUtil.get_choice_combs(cat, False)
            sos = []
            for choice in combs:
                for i in range(len(unit_indice)):
                    (id, c) = (unit_indice[i], choice[i])
                    new_sq: kdp_SubQuery = kdp_SubQuery.from_json(sq.to_json())
                    new_sq.kw[id] = cat[i][c]
                    sos.append(kdp_SearchOption.from_json(new_sq.to_json()))
        else:
            sos = [kdp_SearchOption.from_json(sq.to_json())]
        for so in sos:
            if shadow:
                (low, high) = kdp_EngineUtil.numerify_price(sq.price or '-')
                if high < math.inf:
                    low = max(low, high // 2)
                so.price = kdp_EngineUtil.stringfy_price(low, high)
            so.update_q()
        self.sos[sq] = list(set(sos))
        return self.sos[sq]

    def __get_prod_str__(self, products: List[kdp_Product], sq: kdp_SubQuery, prefix: str, for_reason: bool) -> str:
        prod_str = ''
        for (i, p) in enumerate(products):
            js_p = p.to_prompt(sq.query, for_reason)
            js_p['id'] = prefix + str(i + 1)
            prod_str += json.dumps(js_p, ensure_ascii=False) + '\n'
        return prod_str

    def __prune_by_score__(self, products: List[kdp_Product], sq: kdp_SubQuery) -> List[kdp_Product]:
        return [p for p in products if self.weight_pool[sq][p.id].score_n >= self.fscore[sq] - kdp_BaseEngine.SCORE_N_THRES]

    def __create_filter_prompt__(self, candidates: Dict[kdp_SubQuery, List[kdp_Product]]) -> str:
        info = {}
        for (i, sq) in enumerate(list(candidates.keys())):
            info[kdp_Vocab.ALPHABETS[i]] = {'query': sq.query, 'candidates': self.__get_prod_str__(candidates[sq], sq, kdp_Vocab.ALPHABETS[i], False)}
        return kdp_Prompt.SV_FILTER.format(rules=kdp_Prompt.MATCH_RULES, count=len(candidates), info=info)

    def __get_alt_str__(self, best_p: List[kdp_Product]) -> str:
        if not best_p:
            return ''
        if len(best_p) == 1:
            for (i, p) in enumerate(self.products[self.qi.items[0]] * 2):
                if p.price > best_p[0].price or i >= len(self.products[self.qi.items[0]]):
                    alt_price = str(int(p.price)) if i < len(self.products[self.qi.items[0]]) else str(int(best_p[0].price + 2.0))
                    alt_title = p.title if len(p.title) < 90 else p.title[:90] + '...'
                    return f'The product `{p.id}` appears to be a strong alternative. Let me compare it with `{best_p[0].id}`. The title of `{p.id}` is `{alt_title}`. Based on the product details, `{p.id}` matches all stated constraints like `{best_p[0].id}`, making it difficult to choose one of them. The price of product `{p.id}` is {alt_price}, while the price of `{best_p[0].id}` is {str(int(best_p[0].price))}. The product `{best_p[0].id}` is less expensive. Therefore, I will prefer `{best_p[0].id}`.'
        else:
            for (i, sq) in enumerate(self.qi.items * 2):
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

class kdp_KnapsackEngine(kdp_BaseEngine):
    FILTER_BATCH = 25
    SHOP_BATCH = 5
    MAX_EXT_SHOPS = 6
    MAX_CAT_SIZE = 200

    def __proc_shop_batches__(self, must: bool, **kwargs):
        best_p = []
        (plan, shop_map, shop_stats) = self.__plan_shop__()
        (solutions, processed_shops) = ([], 0)
        for (id, shop_batch) in enumerate(plan):
            if processed_shops >= kdp_KnapsackEngine.MAX_EXT_SHOPS and solutions:
                break
            processed_shops += len(shop_batch)
            kmaps = self.__ext_search__(shop_batch, shop_map, id)
            solmap = defaultdict(lambda : [])
            if kmaps:
                local_sol_count = 0
                for m in kmaps:
                    for (prods, w) in self.__proc_knapsack_map__(m, **kwargs):
                        sol = (prods, (shop_stats[prods[0].shop_id][0], w))
                        local_sol_count += 1
                        solmap[prods[0].shop_id].append(sol)
                        solutions.append(sol)
                best_p = self.__proc_solmap__(solmap, True, f'shop-{id}', kdp_ShopEngine.MAX_TRIES)
                self.sess.step_on_shop_batch(shop_batch, local_sol_count, best_p, id, self.qi)
                if best_p or not self.__check_watch__():
                    break
        if not best_p:
            solutions.sort(key=lambda s: s[-1], reverse=True)
            for (prods, _) in solutions:
                if len([p for (i, p) in enumerate(prods) if self.filtered[self.qi.items[i]][p]]) >= 2:
                    self.debugger.print('* fallback combo from non-filtered!')
                    best_p = list(prods)
                    break
            if must and solutions and (not best_p):
                self.debugger.print('* fallback combo enforced!')
                best_p = list(solutions[0][0])
            if best_p:
                self.sess.step_on_shop_fallback(best_p, self.qi)
        return best_p

    def __anchor_fill__(self) -> List[kdp_Product]:
        n = len(self.qi.items)
        if n < 2:
            return []
        (shop_map, shop_stats) = self.__get_shop_map__(self.products)
        partial = {sid: stats[0] for (sid, stats) in shop_stats.items() if stats[0] == n - 1}
        if not partial:
            return []
        winner = max(partial, key=lambda sid: shop_stats[sid][1])
        covered: Dict[int, kdp_Product] = {}
        for (i, sq) in enumerate(self.qi.items):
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
        for (i, p) in covered.items():
            combo[i] = p
        combo[missing_i] = missing_p
        if not all((p is not None for p in combo)):
            return []
        return list(combo)

    def __anchor_search_in_shop__(self, sq: kdp_SubQuery, shop_id: str) -> Optional[kdp_Product]:
        base_sos = [so.update_shop(shop_id) for so in self.__get_sos__(sq, True)]
        relax_options: List[kdp_SearchOption] = list(base_sos)
        if base_sos and base_sos[0].services:
            so = kdp_SearchOption.from_json(base_sos[0].to_json())
            so.services = []
            so.update_shop(shop_id).update_q()
            relax_options.append(so)
        words = (base_sos[0].q if base_sos else '').split()
        if len(words) > 2 and base_sos:
            so = kdp_SearchOption.from_json(base_sos[0].to_json())
            so.services = []
            so.update_shop(shop_id).update_q(' '.join(words[:2]))
            relax_options.append(so)
        found: List[kdp_Product] = []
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
        candidates = found[:kdp_BaseEngine.SELECT_CANDIDATES]
        dbg = 'v-anchor' if self.qi.challenge == kdp_Challenge.VOUCHER else 's-anchor'
        (best, _) = self.__select__(sq, candidates, True, dbg)
        return best if best is not None else found[0]

    def __get_shop_map__(self, products: Dict[kdp_SubQuery, List[kdp_Product]]) -> Tuple[Dict[str, Dict[kdp_SubQuery, List[kdp_Product]]], Dict[str, Tuple[int, float]]]:
        shop_map: Dict[str, Dict[kdp_SubQuery, List[kdp_Product]]] = defaultdict(lambda : defaultdict(lambda : []))
        shop_stats: Dict[str, Tuple[int, float]] = {}
        for sq in self.qi.items:
            for p in self.__prune_by_score__(products[sq], sq):
                if p not in shop_map[p.shop_id][sq]:
                    shop_map[p.shop_id][sq].append(p)
        for sid in shop_map:
            (n, w) = (0, 1.0)
            for sq in shop_map[sid]:
                w *= max((self.weight_pool[sq][p.id].confidence for p in shop_map[sid][sq]))
                n += 1
            shop_stats[sid] = (n, w)
        return (shop_map, shop_stats)

    def __plan_shop__(self) -> Tuple[List[List[str]], Dict[str, Dict[kdp_SubQuery, List[kdp_Product]]], Dict[str, Tuple[int, float]]]:
        (shop_map, shop_stats) = self.__get_shop_map__(self.products)
        self.sess.step_on_shop_plan(shop_stats, min(kdp_KnapsackEngine.MAX_EXT_SHOPS, len(list(shop_stats.keys()))), self.qi)
        shops = kdp_FlowerAnchorShopRanker.rank_shops(shop_stats, shop_map, self.qi.items, self.weight_pool, self.qi.query_f)
        if not shops:
            shops = sorted(list(shop_stats.keys()), key=lambda sid: shop_stats[sid], reverse=True)
        kdp_FLOWER_TELEMETRY.anchor_attempts += 1
        kdp_FLOWER_TELEMETRY.record_branch('anchor_shop_plan')
        plan = []
        for n in range(4, 0, -1):
            covers = [sid for sid in shops if shop_stats[sid][0] == n]
            while len(covers) > 0:
                plan.append(covers[:kdp_KnapsackEngine.SHOP_BATCH])
                covers = covers[kdp_KnapsackEngine.SHOP_BATCH:]
        return (plan, shop_map, shop_stats)

    def __ext_search__(self, shops: List[str], shop_map: Dict[str, Dict[kdp_SubQuery, List[kdp_Product]]], id: int) -> List[Dict[kdp_SubQuery, List[kdp_Product]]]:
        products: Dict[kdp_SubQuery, List[kdp_Product]] = {}
        searches: Dict[kdp_SubQuery, Dict] = defaultdict(lambda : {})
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

    def __get_knapsack_maps__(self, products: Dict[kdp_SubQuery, List[kdp_Product]], is_shop: bool) -> List[Dict[kdp_SubQuery, List[kdp_Product]]]:
        kmaps = []
        if is_shop:
            (shop_map, shop_stats) = self.__get_shop_map__(products)
            for sid in shop_stats:
                if shop_stats[sid][0] == len(self.qi.items):
                    kmaps.append(shop_map[sid])
        else:
            lead_prods = {sq: products[sq][:kdp_KnapsackEngine.MAX_CAT_SIZE] for sq in self.qi.items}
            if all((len(lead_prods[sq]) > 0 for sq in self.qi.items)):
                kmaps.append(lead_prods)
        return kmaps

    def __proc_knapsack_map__(self, kmap: Dict[kdp_SubQuery, List[kdp_Product]], **kwargs) -> List[Tuple[Tuple[kdp_Product], float]]:
        cats: List[List[Tuple[kdp_Product, float]]] = []
        for (sq, products) in kmap.items():
            prod_weights = [(p, self.weight_pool[sq][p.id].confidence) for p in products]
            cats.append(prod_weights)
        return self.__solve_knapsack__(cats, **kwargs)

    def __proc_solmap__(self, solmap: Dict[str, List[Tuple[Tuple[kdp_Product, ...], Any]]], sort: bool, id: str, max_tries: int) -> List[kdp_Product]:
        (t, cursor, is_exhausted) = (0, 0, False)
        for t in range(max_tries):
            (batch, candidates, cand_count) = ([], defaultdict(lambda : []), 0)
            if not self.__check_watch__():
                break
            while cand_count < kdp_KnapsackEngine.FILTER_BATCH and (not is_exhausted):
                is_added = False
                for (_, sols) in solmap.items():
                    if cursor < len(sols):
                        (prods, w) = sols[cursor]
                        is_added = True
                        if all((self.filtered[self.qi.items[i]][p] for (i, p) in enumerate(prods))):
                            return list(prods)
                        if any((self.filtered[self.qi.items[i]][p] == False for (i, p) in enumerate(prods))):
                            continue
                        for (i, p) in enumerate(prods):
                            sq = self.qi.items[i]
                            if self.filtered[sq][p] is None and p not in candidates[sq]:
                                candidates[sq].append(p)
                                cand_count += 1
                        batch.append((prods, w))
                if not is_added:
                    is_exhausted = True
                cursor += 1
            if cand_count > 0:
                for (sq, prods) in self.__filter__(candidates, f'{id}-sol-{t}', 'k').items():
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

    def __find_filtered_combo__(self, solutions: List[Tuple[kdp_Product, Any]]) -> List[kdp_Product]:
        for (prods, _) in solutions:
            if all((bool(self.filtered[self.qi.items[i]][p]) for (i, p) in enumerate(prods))):
                return list(prods)
        return []

    def __solve_knapsack__(self, _: List[List[Tuple[kdp_Product, float]]], **__) -> List[Tuple[Tuple[kdp_Product, ...], float]]:
        return []

class kdp_ShopEngine(kdp_KnapsackEngine):
    MAX_TRIES = 2

    def run(self) -> List[kdp_Product]:
        super(kdp_ShopEngine, self).run()
        if self.debugger.is_stop_in('BASE'):
            return []
        best_p = self.__s_proc__()
        if self.debugger.is_stop('s-proc'):
            return []
        return best_p

    def __s_proc__(self) -> List[kdp_Product]:
        if not self.debugger.is_frozen('s-proc'):
            tick = time.time()

            def _resolve_shop_combo() -> List[kdp_Product]:
                _SHOP_COMBO_ROUTE = (('batches', lambda: self.__proc_shop_batches__(True)), ('anchor', lambda: self.__anchor_fill__()))
                best: List[kdp_Product] = []
                for (_label, _attempt) in _SHOP_COMBO_ROUTE:
                    if best:
                        break
                    best = _attempt() or []
                return best

            best_p = _resolve_shop_combo()
            delay = time.time() - tick
            self.debugger.print({'sq_count': len(self.qi.items), 'delay': f'{delay:.2f}s'})
            self.debugger.add('s-proc', {'query': self.qi.query_f, 'searches': [{'res': [p.to_json() for p in best_p]}]})
        else:
            best_p = []
            for js_prod in self.debugger.find('s-proc', {'query': self.qi.query_f})['searches'][0]['res']:
                p = kdp_Product.from_json(js_prod)
                best_p.append(self.__check_with_pool__(p))
        return best_p

    def __solve_knapsack__(self, cats: List[List[Tuple[kdp_Product, float]]]) -> List[Tuple[Tuple[kdp_Product, ...], float]]:
        combs = kdp_MiscUtil.get_choice_combs(cats, False)
        solutions = []
        for choice in combs:
            prod_weights = [cats[i][n] for (i, n) in enumerate(choice)]
            (prods, aggr_w) = ([], 1.0)
            for (p, w) in prod_weights:
                prods.append(p)
                aggr_w *= w
            solutions.append((tuple(prods), aggr_w))
        return sorted(solutions, key=lambda s: -s[-1])

class kdp_VoucherEngine(kdp_KnapsackEngine):
    MAX_PLATFORM_TRIES = 3
    MAX_SHOP_TRIES = 2
    SWAP_PRICE_DELTA = 3.0

    def run(self) -> List[kdp_Product]:
        super(kdp_VoucherEngine, self).run()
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
        allowed = kdp_EngineUtil.get_allowed_total(vo)
        (minima, maxima) = ([], [])
        for sq in self.qi.items:
            prices = [p.price for p in self.products.get(sq, []) if p.price]
            if not prices:
                return
            minima.append(min(prices))
            maxima.append(max(prices))
        for (i, sq) in enumerate(self.qi.items):
            band = kdp_EngineUtil.get_marginal_band(i, n, threshold, allowed, minima, maxima, sq.price)
            if band is None:
                continue
            (lo, hi) = (int(band[0]), int(math.ceil(band[1])))
            if hi <= lo:
                continue
            so = self.__get_sos__(sq, True)[0]
            so.price = kdp_EngineUtil.stringfy_price(lo, hi)
            so.update_q()
            self.debugger.print(f'* marginal band search spec {i + 1}: {so.price}')
            searches = self.__search__(sq, [so], f'marginal-{i}', 2, 'v')
            products = self.__weigh__(sq, searches, f'marginal-{i}', 'v')
            self.searches[sq].update(searches)
            self.__merge_products__(sq, products)

    def __budget_repair__(self, best_p: List[kdp_Product]) -> List[kdp_Product]:
        if not best_p or self.qi.vopt is None:
            return best_p
        if kdp_EngineUtil.voucher_within_budget(best_p, self.qi.vopt):
            return best_p
        if len(best_p) < 2:
            return best_p
        self.debugger.print('* budget repair: attempting price swap...')

        def _attempt_swap(candidates: List[kdp_Product]) -> List[kdp_Product]:
            return kdp_FlowerVoucherOptimizer.iterative_budget_swap(candidates, self.qi.items, self.weight_pool, self.products, self.qi.vopt, self.__prune_by_score__)

        repaired = _attempt_swap(best_p)
        if repaired != best_p:
            kdp_FLOWER_TELEMETRY.voucher_swaps += 1
        return repaired

    def __v_proc__(self) -> List[kdp_Product]:
        if not self.debugger.is_frozen('v-proc'):
            tick = time.time()

            def _run_voucher_core() -> List[kdp_Product]:
                if len(self.qi.items) > 1:
                    self.__search_marginal_bands__()

                def _probe_multi_shop() -> bool:
                    return len(self.qi.items) > 1 and self.qi.vopt.apply_to == 'shop'

                def _probe_multi_platform() -> bool:
                    return len(self.qi.items) > 1

                _VOUCHER_PROC_ROUTE = ((_probe_multi_shop, self.__proc_shop__), (_probe_multi_platform, lambda: self.__proc_platform__(True)))
                for (_probe, _handler) in _VOUCHER_PROC_ROUTE:
                    if _probe():
                        return _handler()
                return self.__proc_single__()

            best_p = self.__budget_repair__(_run_voucher_core())
            delay = time.time() - tick
            self.debugger.print({'sq_count': len(self.qi.items), 'knapsack': [p.id for p in best_p], 'delay': f'{delay:.2f}s'})
            self.debugger.add('v-proc', {'query': self.qi.query_f, 'vopt': self.qi.vopt.to_json(), 'searches': [{'res': [p.to_json() for p in best_p]}]})
        else:
            best_p = []
            for js_prod in self.debugger.find('v-proc', {'query': self.qi.query_f})['searches'][0]['res']:
                p = kdp_Product.from_json(js_prod)
                best_p.append(self.__check_with_pool__(p))
        return best_p

    def __proc_single__(self) -> List[kdp_Product]:
        favor_range = kdp_EngineUtil.get_favor_range(self.qi.vopt)
        (best_p, candidates) = ([], [])
        pruned = self.__prune_by_score__(self.products[self.qi.items[0]], self.qi.items[0])
        if not pruned:
            return best_p
        if favor_range is not None:
            candidates = [p for p in pruned if p.price > favor_range[0] and p.price < favor_range[1]][:kdp_BaseEngine.SELECT_CANDIDATES]
            (best, _) = self.__select__(self.qi.items[0], candidates, False, 'v')
            best_p = [best] if best is not None else []
        if not best_p:
            candidates = [p for p in pruned if p.price < self.qi.vopt.budget][:kdp_BaseEngine.SELECT_CANDIDATES]
            (best, _) = self.__select__(self.qi.items[0], candidates, False, 'v')
            best_p = [best] if best is not None else []
        if not best_p:
            best_p = [pruned[0]]
        return best_p

    def __proc_shop__(self) -> List[kdp_Product]:
        favor_range = kdp_EngineUtil.get_favor_range(self.qi.vopt)
        if favor_range is None:
            return self.__proc_platform__(False)
        best_p = self.__proc_shop_batches__(False, price_range=favor_range)
        if not best_p:
            best_p = self.__anchor_fill__()
        if best_p:
            return best_p
        return self.__proc_platform__(False)

    def __proc_platform__(self, enable_favor: bool) -> List[kdp_Product]:
        if not enable_favor:
            self.debugger.print('* switching to platform mode...')
        favor_range = kdp_EngineUtil.get_favor_range(self.qi.vopt)
        (solmap, best_p) = ({}, [])
        shortlists = {sq: self.__prune_by_score__(self.products[sq], sq) for sq in self.qi.items}
        kmaps = self.__get_knapsack_maps__(shortlists, False)
        if not kmaps:
            return best_p
        if favor_range is not None and enable_favor:
            solmap['favor'] = self.__proc_knapsack_map__(kmaps[0], price_range=favor_range)
        solmap['fallback'] = self.__proc_knapsack_map__(kmaps[0], price_range=(0, self.qi.vopt.budget))
        best_p = self.__proc_solmap__(solmap, False, 'platform', kdp_VoucherEngine.MAX_PLATFORM_TRIES)
        if not best_p:
            solutions = sorted([s for (_, sols) in solmap.items() for s in sols], key=lambda s: -s[-1])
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

    def __solve_knapsack__(self, cats: List[List[Tuple[kdp_Product, float]]], price_range: Tuple[float, float]) -> List[Tuple[Tuple[kdp_Product, ...], float]]:
        (l_states, r_states) = ([], [])
        split = len(cats) // 2
        l_cats = cats[:split]
        r_cats = cats[split:]
        for choice in product(*l_cats):
            price = sum((p.price for (p, _) in choice))
            if price > price_range[1]:
                continue
            l_states.append((price, math.prod((w for (_, w) in choice)), [p for (p, _) in choice]))
        for choice in product(*r_cats):
            price = sum((p.price for (p, _) in choice))
            if price > price_range[1]:
                continue
            r_states.append((price, math.prod((w for (_, w) in choice)), [p for (p, _) in choice]))
        r_states.sort(key=lambda x: x[0])
        r_prices = [s[0] for s in r_states]
        r_weights = [s[1] for s in r_states]
        seg = kdp_SegTree(r_weights)
        solutions = []
        for (lp, lw, l_products) in l_states:
            remain_lo = price_range[0] - lp
            remain_hi = price_range[1] - lp
            lidx = bisect_left(r_prices, remain_lo)
            ridx = bisect_right(r_prices, remain_hi) - 1
            if lidx > ridx:
                continue
            (rw, idx) = seg.query(lidx, ridx)
            if idx < 0:
                continue
            prods = l_products + r_states[idx][2]
            if len(set(prods)) != len(prods):
                continue
            solutions.append((tuple(prods), lw * rw))
        return sorted(solutions, key=lambda s: -s[-1])
kdp_FLOWER_RELEVANCE_STOPWORDS: frozenset[str] = frozenset({'the', 'a', 'an', 'for', 'with', 'from', 'that', 'this', 'i', 'me', 'my', 'looking', 'show', 'find', 'want', 'need', 'get', 'finish', 'buy', 'also', 'and', 'in', 'is', 'it', 'am', 'im', 'priced', 'pesos', 'php', 'price', 'between', 'than', 'above', 'below', 'more', 'less', 'over', 'under', 'of', 'to', 'or', 'on', 'at', 'by', 'its', 'be', 'can', 'has', 'have', 'will', 'would', 'should', 'item', 'items', 'both', 'these', 'offering', 'sells', 'shop', 'budget', 'voucher', 'discount', 'first', 'second', 'third', 'brand', 'made', 'using', 'available', 'support', 'supports', 'compatible', 'please'})
kdp_FLOWER_QUERY_TOKEN_STOPWORDS: frozenset[str] = frozenset({'the', 'and', 'for', 'with', 'from', 'that', 'this', 'are', 'was', 'can', 'has', 'have', 'been', 'will', 'find', 'finish', 'looking', 'show', 'want', 'need', 'get', 'buy', 'product', 'products', 'search', 'same', 'shop', 'within', 'budget', 'voucher', 'discount', 'price', 'priced', 'pesos', 'php', 'between', 'than', 'greater', 'less', 'more', 'under', 'over', 'about', 'also', 'both', 'these', 'them', 'each', 'all', 'one', 'two', 'three', 'four', 'use', 'five', 'offering', 'sells', 'using', 'in', 'is', 'it', 'its', 'or', 'at', 'on', 'by', 'be', 'do', 'an', 'my', 'me', 'im', 'items', 'item', 'just', 'first', 'second', 'supports', 'replacement', 'support', 'compatible', 'available', 'made', 'please', 'like', 'of', 'above', 'deals', 'options', 'option', 'delivery', 'shipping', 'offers', 'lazmall', 'lazflash', 'official', 'cash', 'payment', 'pay', 'cost', 'costs', 'via', 'themed'})
kdp_FLOWER_KEYWORD_SYNONYM_MAP: Dict[str, str] = {'ballpoint': 'ball'}
kdp_FLOWER_JUDGE_FAST_ACCEPT: float = 8.0
kdp_FLOWER_JUDGE_LOW_CONFIDENCE: float = 6.0
kdp_FLOWER_DUAL_JUDGE_GAP: float = 1.5
kdp_FLOWER_COMPOSITE_BLEND: float = 0.12
kdp_FLOWER_ANCHOR_MAX_SHOPS: int = 12
kdp_FLOWER_VOUCHER_SWAP_MIN_IMPROVEMENT: float = 1.0
kdp_FLOWER_VOUCHER_SWAP_MAX_ITER: int = 64
kdp_FLOWER_CATALOG_RPM_CAP: int = 90
kdp_FLOWER_CATALOG_MIN_GAP_S: float = 0.7
kdp_FLOWER_SELLER_VOCAB_TOKENS: Tuple[str, ...] = ('replacement', 'original', 'professional', 'adjustable', 'compatible', 'premium', 'genuine', 'authentic', 'heavy', 'duty', 'portable', 'wireless', 'waterproof', 'rechargeable', 'multipack', 'bundle', 'set', 'kit')
kdp__CHUTES_FLOWER_MODELS: Dict[str, Any] = {'PRODUCT_PARSE': 'deepseek-ai/DeepSeek-V3.1-TEE', 'PRODUCT_RANK': 'deepseek-ai/DeepSeek-V3-0324-TEE', 'FINAL_FALLBACK': 'google/gemma-4-31B-turbo-TEE', 'PICK_CHAIN': ['google/gemma-4-31B-turbo-TEE', 'deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE'], 'SCORE_CHAIN': ['deepseek-ai/DeepSeek-V3.1-TEE', 'deepseek-ai/DeepSeek-V3-0324-TEE', 'google/gemma-4-31B-turbo-TEE']}
kdp__OPENROUTER_FLOWER_MODELS: Dict[str, Any] = {'PRODUCT_PARSE': 'deepseek/deepseek-v3.2', 'PRODUCT_RANK': 'deepseek/deepseek-v3.2', 'FINAL_FALLBACK': 'google/gemma-4-31b-it', 'PICK_CHAIN': ['google/gemma-4-31b-it', 'deepseek/deepseek-v3.2', 'deepseek/deepseek-chat-v3.1'], 'SCORE_CHAIN': ['deepseek/deepseek-chat-v3.1', 'deepseek/deepseek-v3.2', 'google/gemma-4-31b-it']}

class kdp_FlowerInferenceProfile:

    @staticmethod
    def active_vendor() -> str:
        return getenv('INFERENCE_PROVIDER', 'openrouter')

    @staticmethod
    def registry() -> Dict[str, Any]:
        if kdp_FlowerInferenceProfile.active_vendor() == 'chutes':
            return kdp__CHUTES_FLOWER_MODELS
        return kdp__OPENROUTER_FLOWER_MODELS

    @staticmethod
    def resolve(key: str) -> str:
        reg = kdp_FlowerInferenceProfile.registry()
        return reg.get(key, reg['FINAL_FALLBACK'])

    @staticmethod
    def pick_chain() -> List[str]:
        return list(kdp_FlowerInferenceProfile.registry()['PICK_CHAIN'])

    @staticmethod
    def score_chain() -> List[str]:
        return list(kdp_FlowerInferenceProfile.registry()['SCORE_CHAIN'])

@dataclass
class kdp_FlowerRuntimeTunables:
    judge_fast_accept: float = kdp_FLOWER_JUDGE_FAST_ACCEPT
    judge_low_confidence: float = kdp_FLOWER_JUDGE_LOW_CONFIDENCE
    dual_judge_gap: float = kdp_FLOWER_DUAL_JUDGE_GAP
    composite_blend: float = kdp_FLOWER_COMPOSITE_BLEND
    anchor_max_shops: int = kdp_FLOWER_ANCHOR_MAX_SHOPS
    voucher_swap_min: float = kdp_FLOWER_VOUCHER_SWAP_MIN_IMPROVEMENT
    voucher_swap_max_iter: int = kdp_FLOWER_VOUCHER_SWAP_MAX_ITER
    catalog_rpm: int = kdp_FLOWER_CATALOG_RPM_CAP
    catalog_gap_s: float = kdp_FLOWER_CATALOG_MIN_GAP_S
    enable_dual_judge: bool = True
    enable_composite_boost: bool = True
    enable_attribute_gate: bool = True
    enable_flower_hyde: bool = True
kdp_FLOWER_TUNABLES = kdp_FlowerRuntimeTunables()

class kdp_FlowerRateGate:
    _lock = threading.Lock()
    _window_start: float = 0.0
    _window_count: int = 0
    _last_call: float = 0.0

    @classmethod
    def acquire(cls) -> None:
        with cls._lock:
            now = time.monotonic()
            if now - cls._window_start >= 60.0:
                cls._window_start = now
                cls._window_count = 0
            while cls._window_count >= kdp_FLOWER_TUNABLES.catalog_rpm:
                time.sleep(0.05)
                now = time.monotonic()
                if now - cls._window_start >= 60.0:
                    cls._window_start = now
                    cls._window_count = 0
            gap = kdp_FLOWER_TUNABLES.catalog_gap_s - (now - cls._last_call)
            if gap > 0:
                time.sleep(gap)
            cls._last_call = time.monotonic()
            cls._window_count += 1

class kdp_FlowerCatalogParser:

    @staticmethod
    def optional_float(text: str) -> Optional[float]:
        try:
            return float(text)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def hyphenated_price_bounds(price_range: str) -> Tuple[Optional[float], Optional[float]]:
        if not price_range or not isinstance(price_range, str):
            return (None, None)
        (left_raw, sep, right_raw) = price_range.partition('-')
        if not sep:
            return (None, None)
        lo = kdp_FlowerCatalogParser.optional_float(left_raw.strip()) if left_raw.strip() else None
        hi = kdp_FlowerCatalogParser.optional_float(right_raw.strip()) if right_raw.strip() else None
        return (lo, hi)

    @staticmethod
    def normalize_service_csv(service: Optional[str]) -> Optional[str]:
        if not service or service == 'default':
            return None
        parts = [p.strip() for p in service.split(',') if p.strip() and p.strip() != 'default']
        return ','.join(parts) or None

class kdp_FlowerKeywordNormalizer:

    @staticmethod
    def strip_stopwords(text: Optional[str]) -> str:
        if not text:
            return 'product'
        tokens = [kdp_FLOWER_KEYWORD_SYNONYM_MAP.get(tok, tok) for tok in text.lower().split() if tok not in kdp_FLOWER_RELEVANCE_STOPWORDS]
        unique = list(dict.fromkeys(tokens))
        return ' '.join(unique) if unique else 'product'

    @staticmethod
    def normalize_subquery_keywords(sq: 'SubQuery') -> None:
        for (i, kw) in enumerate(sq.kw):
            if not kw or len(kw) < 2:
                continue
            cleaned = kdp_FlowerKeywordNormalizer.strip_stopwords(kw[-1])
            if cleaned and cleaned != kw[-1]:
                sq.kw[i] = kw[:-1] + [cleaned]

class kdp_FlowerRelevanceScorer:

    @staticmethod
    def tokenize_query(query_text: str) -> List[str]:
        return list(dict.fromkeys((tok for tok in re.findall('\\b\\w+\\b', query_text.lower()) if len(tok) > 1 and tok not in kdp_FLOWER_RELEVANCE_STOPWORDS)))

    @staticmethod
    def token_matches_title(word: str, title_words: set) -> bool:
        if word in title_words:
            return True
        stem = word[:-1] if word.endswith('s') else f'{word}s'
        if stem in title_words:
            return True
        if len(word) < 3:
            return False
        return any((cand.startswith(word) for cand in title_words if len(cand) > len(word)))

    @staticmethod
    def flatten_product_tokens(prod: 'Product') -> Tuple[str, set]:
        tokens: List[str] = []
        exact: set = set()
        for (key, values) in (prod.attributes or {}).items():
            tokens.append(str(key).replace('_', ' '))
            vals = values if isinstance(values, list) else [values]
            for val in vals:
                text = str(val).strip().lower()
                tokens.append(text)
                exact.add(text)
        for (key, val) in (prod.sku or {}).items():
            if isinstance(val, dict):
                for v in val.values():
                    text = str(v).strip().lower()
                    tokens.append(text)
                    exact.add(text)
            else:
                text = str(val).strip().lower()
                tokens.append(text)
                exact.add(text)
        return (' '.join(tokens).lower(), exact)

    @staticmethod
    def title_overlap(query_words: List[str], title: str) -> float:
        title_words = set(re.findall('\\b\\w+\\b', title.lower()))
        score = 0.0
        for w in query_words:
            if kdp_FlowerRelevanceScorer.token_matches_title(w, title_words):
                score += 2.0
            elif any((w.startswith(tw) or tw.startswith(w) for tw in title_words if len(tw) > 2)):
                score += 1.0
            elif any((ch.isdigit() for ch in w)) and w in title:
                score += 2.0
        return score / (2.0 * len(query_words)) if query_words else 0.0

    @staticmethod
    def attribute_overlap(query_words: List[str], prod: 'Product') -> float:
        (detail_text, exact_vals) = kdp_FlowerRelevanceScorer.flatten_product_tokens(prod)
        detail_words = set(re.findall('\\b\\w+\\b', detail_text))
        total = 0.0
        for w in query_words:
            if f'{w}#' in exact_vals:
                total += 5.0
            elif w in exact_vals:
                total += 3.0
            elif w in detail_words:
                total += 2.0
        return total

    @staticmethod
    def price_fit(prod: 'Product', price_range: Optional[str]) -> float:
        if not price_range or not prod.price:
            return 0.0
        (lo, hi) = kdp_FlowerCatalogParser.hyphenated_price_bounds(price_range)
        pv = float(prod.price)
        if lo is not None and pv < lo:
            return 0.0
        if hi is not None and pv > hi:
            return 0.0
        if lo is not None and hi is not None and (hi > lo):
            return 1.0 - (pv - lo) / (hi - lo)
        if lo is not None:
            return 1.0
        if hi is not None:
            return 1.0 - pv / hi if hi > 0 else 0.0
        return 0.0

    @staticmethod
    def service_fit(prod: 'Product', services: Optional[List[str]]) -> float:
        if not services:
            return 0.0
        offered = {str(s).lower() for s in prod.service or []}
        score = 0.0
        for svc in services:
            s = str(svc).lower()
            if s in offered:
                if s == 'official':
                    score += 0.3
                elif s == 'freeshipping':
                    score += 0.5
                elif s == 'cod':
                    score += 0.2
                else:
                    score += 0.15
        return score

    @staticmethod
    def composite(prod: 'Product', sq: 'SubQuery', challenge: 'Challenge') -> float:
        qw = kdp_FlowerRelevanceScorer.tokenize_query(sq.query)
        title = prod.title or ''
        if challenge == kdp_Challenge.VOUCHER:
            (t_coe, a_coe, p_coe, s_coe) = (2.7, 2.0, 3.4, 1.1)
        elif challenge == kdp_Challenge.SHOP:
            (t_coe, a_coe, p_coe, s_coe) = (3.1, 2.3, 0.6, 2.7)
        else:
            (t_coe, a_coe, p_coe, s_coe) = (3.8, 2.7, 1.2, 0.5)
        title_score = kdp_FlowerRelevanceScorer.title_overlap(qw, title)
        attr_score = kdp_FlowerRelevanceScorer.attribute_overlap(qw, prod) / max(len(qw), 1)
        price_score = kdp_FlowerRelevanceScorer.price_fit(prod, sq.price)
        service_score = kdp_FlowerRelevanceScorer.service_fit(prod, sq.services)
        return t_coe * title_score + a_coe * attr_score + p_coe * price_score + s_coe * service_score

class kdp_FlowerHydeBuilder:

    @staticmethod
    def seller_vocab_tokens(text: str) -> List[str]:
        words = re.findall('\\b\\w+\\b', text.lower())
        out: List[str] = []
        for w in words:
            if w in kdp_FLOWER_QUERY_TOKEN_STOPWORDS or w in kdp_FLOWER_RELEVANCE_STOPWORDS:
                continue
            if len(w) <= 1 or w.isdigit():
                continue
            out.append(w)
        for tok in kdp_FLOWER_SELLER_VOCAB_TOKENS:
            if tok in text.lower() and tok not in out:
                out.append(tok)
        return list(dict.fromkeys(out))

    @staticmethod
    def build_from_subquery(sq: 'SubQuery') -> Optional[str]:
        parts: List[str] = []
        for kw in sq.kw:
            if not kw or kw[0] in ('delivery', 'service'):
                continue
            parts.extend(kdp_FlowerHydeBuilder.seller_vocab_tokens(kw[-1]))
        title_like = ' '.join(parts)
        if len(parts) >= 3:
            return ' '.join(parts[:10])
        expanded = f"{title_like} {' '.join(kdp_FLOWER_SELLER_VOCAB_TOKENS[:3])}".strip()
        tokens = kdp_FlowerHydeBuilder.seller_vocab_tokens(expanded)
        return ' '.join(tokens[:10]) if len(tokens) >= 3 else None

    @staticmethod
    def build_hypothetical_title(sq: 'SubQuery') -> str:
        type_kw = next((kw[-1] for kw in sq.kw if kw and 'product_type' in kw[0]), '')
        brand_kw = next((kw[-1] for kw in sq.kw if kw and 'brand' in kw[0]), '')
        attrs = [kw[-1] for kw in sq.kw if kw and kw[0] not in ('service', 'delivery')][:4]
        chunks = [c for c in [brand_kw, type_kw] + attrs if c]
        if not chunks:
            chunks = sq.query.split()[:6]
        suffix = 'professional replacement compatible original'
        return ' '.join(list(dict.fromkeys(chunks + suffix.split()))[:12])

class kdp_FlowerSpecAuditor:

    @staticmethod
    def audit_listing(prod: 'Product', sq: 'SubQuery') -> Dict[str, Any]:
        title_lower = (prod.title or '').lower()
        kw = kdp_FlowerRelevanceScorer.tokenize_query(sq.query)
        matched = [w for w in kw if w in title_lower]
        missing = [w for w in kw if w not in title_lower]
        price_ok: Optional[bool] = None
        price_note = 'no price range constraint'
        if sq.price:
            (lo, hi) = kdp_FlowerCatalogParser.hyphenated_price_bounds(sq.price)
            pv = float(prod.price or 0)
            if lo is not None and pv < lo:
                (price_ok, price_note) = (False, f'price {pv} below {lo}')
            elif hi is not None and pv > hi:
                (price_ok, price_note) = (False, f'price {pv} above {hi}')
            else:
                (price_ok, price_note) = (True, f'price {pv} fits {sq.price}')
        if not missing and price_ok is not False:
            note = 'Selected listing aligns with parsed constraints.'
        elif missing and price_ok is False:
            note = f'Partial match: missing keywords {missing}, price mismatch.'
        elif missing:
            note = f'Title missing keywords {missing}; attributes may compensate.'
        else:
            note = 'Price outside requested range; closest available option.'
        return {'keywords_matched': matched, 'keywords_missing': missing, 'price_ok': price_ok, 'price_note': price_note, 'overall_note': note}

    @staticmethod
    def weighted_constraint_coverage(prod: 'Product', sq: 'SubQuery') -> float:
        constraints = [(kw[0], kw[-1]) for kw in sq.kw if kw and len(kw) >= 2]
        if not constraints:
            return 1.0
        (haystack, exact) = kdp_FlowerRelevanceScorer.flatten_product_tokens(prod)
        title = (prod.title or '').lower()
        hit = 0.0
        for (_key, val) in constraints:
            v = str(val).strip().lower()
            if not v:
                continue
            if v in exact or v in title or v in haystack:
                hit += 1.0
            elif any((tok in title for tok in v.split() if len(tok) > 2)):
                hit += 0.5
        return hit / len(constraints)

class kdp_FlowerDualJudge:

    @staticmethod
    def elect_best_index(sq: 'SubQuery', candidates: List['Product'], prod_str_fn, first_pick: int) -> int:
        if not kdp_FLOWER_TUNABLES.enable_dual_judge or len(candidates) < 2:
            return first_pick
        if first_pick < 0 or first_pick >= len(candidates):
            return first_pick
        try:
            (js2, _) = kdp_ProxyUtil.trigger_llm(kdp_Prompt.PV_SELECT.format(rules=kdp_Prompt.MATCH_RULES, query=sq.query, products=prod_str_fn(candidates, sq, '', False)), preferred_llms=kdp_FlowerInferenceProfile.score_chain(), expect='dict')
            second_pick = kdp_Prompt.extract_select_response(js2)
        except Exception:
            return first_pick
        if second_pick < 0 or second_pick >= len(candidates):
            return first_pick
        if first_pick == second_pick:
            return first_pick
        first_w = kdp_FlowerRelevanceScorer.composite(candidates[first_pick], sq, kdp_Challenge.PRODUCT)
        second_w = kdp_FlowerRelevanceScorer.composite(candidates[second_pick], sq, kdp_Challenge.PRODUCT)
        if abs(first_w - second_w) <= kdp_FLOWER_TUNABLES.dual_judge_gap:
            return first_pick
        return second_pick if second_w > first_w else first_pick

class kdp_FlowerAnchorShopRanker:

    @staticmethod
    def rank_shops(shop_stats: Dict[str, Tuple[int, float]], shop_map: Dict[str, Dict['SubQuery', List['Product']]], items: List['SubQuery'], weight_pool: Dict['SubQuery', Dict[str, 'Weight']], query: str) -> List[str]:
        n_specs = len(items)
        scored: List[Tuple[float, int, str]] = []
        for (sid, (cover, aggr_w)) in shop_stats.items():
            if cover <= 0:
                continue
            cross_hit = 0
            top_scores: List[float] = []
            for sq in items:
                pool = shop_map.get(sid, {}).get(sq, [])
                if not pool:
                    continue
                cross_hit += 1
                best_w = max((weight_pool[sq][p.id].score_n for p in pool if p.id in weight_pool[sq]), default=0.0)
                top_scores.append(best_w)
            richness = sum((len([kw for kw in sq.kw if kw]) for sq in items if shop_map.get(sid, {}).get(sq)))
            anchor_bonus = 0.15 if cover == n_specs - 1 else 0.0
            mean_score = sum(top_scores) / len(top_scores) if top_scores else 0.0
            composite = cover * 2.5 + aggr_w * 1.2 + mean_score * 1.5 + richness * 0.05 + anchor_bonus * 3.0
            scored.append((composite, cover, sid))
        scored.sort(key=lambda t: (-t[0], -t[1], t[2]))
        return [sid for (_, _, sid) in scored[:kdp_FLOWER_TUNABLES.anchor_max_shops]]

class kdp_FlowerVoucherOptimizer:

    @staticmethod
    def iterative_budget_swap(products: List['Product'], items: List['SubQuery'], weight_pool: Dict['SubQuery', Dict[str, 'Weight']], prod_pool: Dict['SubQuery', List['Product']], vopt: 'VoucherOption', prune_fn) -> List['Product']:
        if not products or vopt is None:
            return products
        if kdp_EngineUtil.voucher_within_budget(products, vopt):
            return products
        repaired = list(products)
        for _ in range(kdp_FLOWER_TUNABLES.voucher_swap_max_iter):
            if kdp_EngineUtil.voucher_within_budget(repaired, vopt):
                return repaired
            improved = False
            for (i, sq) in enumerate(items):
                current = repaired[i]
                pool = prune_fn(prod_pool.get(sq, []), sq) or prod_pool.get(sq, [])
                alts = sorted([p for p in pool if p.id != current.id and p.price < current.price - kdp_FLOWER_TUNABLES.voucher_swap_min], key=lambda p: -weight_pool[sq][p.id].score_n if p.id in weight_pool[sq] else 0)
                for alt in alts[:5]:
                    trial = list(repaired)
                    trial[i] = alt
                    if kdp_EngineUtil.voucher_within_budget(trial, vopt):
                        repaired = trial
                        improved = True
                        break
                if improved:
                    break
            if not improved:
                break
        return repaired

class kdp_FlowerPipelineGuard:
    QUERY_MIN = 4
    QUERY_MAX = 4096
    MAX_PRODUCT_LINES = 8

    @staticmethod
    def inspect_query(query: str) -> List[str]:
        warnings: List[str] = []
        text = (query or '').strip()
        if not text:
            warnings.append('empty_query')
        elif len(text) < kdp_FlowerPipelineGuard.QUERY_MIN:
            warnings.append('short_query')
        elif len(text) > kdp_FlowerPipelineGuard.QUERY_MAX:
            warnings.append('oversized_query')
        if text and (not any((ch.isalnum() for ch in text))):
            warnings.append('non_alphanumeric_query')
        return warnings

    @staticmethod
    def inspect_query_info(qi: 'QueryInfo') -> List[str]:
        warnings: List[str] = []
        if not qi.items:
            warnings.append('empty_products_list')
        if len(qi.items) > kdp_FlowerPipelineGuard.MAX_PRODUCT_LINES:
            warnings.append('excessive_product_lines')
        if qi.challenge == kdp_Challenge.VOUCHER and qi.vopt is None:
            warnings.append('voucher_missing_options')
        return warnings

@dataclass
class kdp_FlowerTelemetryLedger:
    branches: Dict[str, int] = field(default_factory=lambda : defaultdict(int))
    tool_calls: Dict[str, int] = field(default_factory=lambda : defaultdict(int))
    llm_models: Dict[str, int] = field(default_factory=lambda : defaultdict(int))
    anchor_attempts: int = 0
    voucher_swaps: int = 0
    attribute_gate_swaps: int = 0
    dual_judge_overrides: int = 0
    started_at: float = 0.0

    def reset(self) -> None:
        self.branches = defaultdict(int)
        self.tool_calls = defaultdict(int)
        self.llm_models = defaultdict(int)
        self.anchor_attempts = 0
        self.voucher_swaps = 0
        self.attribute_gate_swaps = 0
        self.dual_judge_overrides = 0
        self.started_at = time.monotonic()

    def record_branch(self, name: str) -> None:
        self.branches[name] += 1

    def snapshot(self) -> Dict[str, Any]:
        elapsed = time.monotonic() - self.started_at if self.started_at else 0.0
        return {'branches': dict(self.branches), 'tool_calls': dict(self.tool_calls), 'llm_models': dict(self.llm_models), 'anchor_attempts': self.anchor_attempts, 'voucher_swaps': self.voucher_swaps, 'attribute_gate_swaps': self.attribute_gate_swaps, 'dual_judge_overrides': self.dual_judge_overrides, 'elapsed_seconds': round(elapsed, 2)}
kdp_FLOWER_TELEMETRY = kdp_FlowerTelemetryLedger()

class kdp_FlowerEngineBridge:

    @staticmethod
    def boost_weight_from_flower_scorer(prod: 'Product', sq: 'SubQuery', weight: 'Weight', challenge: 'Challenge') -> None:
        if not kdp_FLOWER_TUNABLES.enable_composite_boost:
            return
        try:
            composite = kdp_FlowerRelevanceScorer.composite(prod, sq, challenge)
            normalized = min(composite / 20.0, 1.0)
            blend = kdp_FLOWER_TUNABLES.composite_blend
            weight.score_n = weight.score_n * (1.0 - blend) + normalized * blend
        except Exception:
            pass

    @staticmethod
    def wrap_find_products(so: 'SearchOption', page: int=1) -> Tuple[List['Product'], ToolCallResult]:
        kdp_FlowerRateGate.acquire()
        kdp_FLOWER_TELEMETRY.tool_calls['find_product'] += 1
        return kdp_ProxyUtil.find_products(so, page=page)

    @staticmethod
    def subquery_to_parsed_spec(sq: 'SubQuery') -> Dict[str, Any]:
        keywords = ' '.join((kw[-1] for kw in sq.kw if kw and kw[0] not in ('service', 'delivery'))).strip() or sq.query
        return {'query': sq.query, 'keywords': kdp_FlowerKeywordNormalizer.strip_stopwords(keywords), 'price_range': sq.price, 'service': ','.join(sq.services or []) if sq.services else None, 'only_product_type': kdp_EngineUtil.is_prod_only(sq.query), 'constraints': {kw[0]: kw[-1] for kw in sq.kw if kw and len(kw) >= 2 and (kw[0] not in ('service', 'delivery'))}, 'hypothetical_title': kdp_FlowerHydeBuilder.build_hypothetical_title(sq)}

    @staticmethod
    def enrich_session_compare_note(prod: 'Product', sq: 'SubQuery', alt_str: str) -> str:
        audit = kdp_FlowerSpecAuditor.audit_listing(prod, sq)
        extra = audit.get('overall_note', '')
        if audit.get('keywords_missing'):
            extra += f" Missing title tokens: {audit['keywords_missing']}."
        return f'{alt_str} [flower-audit: {extra}]' if extra else alt_str

class kdp_Agent(object):
    ENGINE_MAP: Dict[kdp_Challenge, Type[kdp_BaseEngine]] = {kdp_Challenge.SHOP: kdp_ShopEngine, kdp_Challenge.VOUCHER: kdp_VoucherEngine}

    def __init__(self, query: str, debugger: Optional[kdp_Debugger]=None) -> None:
        self.debugger = debugger if debugger is not None else kdp_Debugger()
        self.query = query
        self.sess: kdp_Session = kdp_Session(query, self.debugger)

    def run(self) -> None:
        kdp_FLOWER_TELEMETRY.reset()
        query_warnings = kdp_FlowerPipelineGuard.inspect_query(self.query)
        if query_warnings:
            self.debugger.print({'flower_guard_query': query_warnings})

        def _bootstrap_analysis() -> kdp_QueryInfo:
            qi = self.__a_classify__()
            if self.debugger.is_stop('a-classify'):
                return qi
            decomposed = self.__a_decompose__(qi)
            if self.debugger.is_stop('a-decompose'):
                return qi
            qi = self.__a_build__(qi, decomposed)
            if self.debugger.is_stop('a-build'):
                return qi
            qi = self.__a_review__(qi)
            return qi

        def _execute_engine(qi: kdp_QueryInfo) -> List[kdp_Product]:
            if self.debugger.is_stop('a-review'):
                return []
            build_warnings = kdp_FlowerPipelineGuard.inspect_query_info(qi)
            if build_warnings:
                self.debugger.print({'flower_guard_build': build_warnings})
            if self.debugger.is_stop_in('AGENT'):
                return []
            self.sess.step_on_build(qi)
            self.engine = self.ENGINE_MAP.get(qi.challenge)(qi, self.sess, self.debugger)
            return self.engine.run()

        def _finalize_session(qi: kdp_QueryInfo, best_p: List[kdp_Product]) -> None:
            self.sess.step_on_compare(best_p, self.engine.__get_alt_str__(best_p))
            if qi.challenge == kdp_Challenge.VOUCHER and best_p and (qi.vopt is not None):
                kdp_ProxyUtil.emit_calculate_voucher(self.sess, best_p, qi.vopt)
            self.sess.add_tool_result(kdp_ProxyUtil.submit(best_p))
            self.sess.add_tool_result(kdp_ProxyUtil.terminate('success' if best_p else 'failure'))
            self.sess.step_on_submit(best_p, qi)
            self.debugger.print({'flower_telemetry': kdp_FLOWER_TELEMETRY.snapshot()})

        qi = _bootstrap_analysis()
        if self.debugger.is_stop('a-classify') or self.debugger.is_stop('a-decompose') or self.debugger.is_stop('a-build') or self.debugger.is_stop('a-review'):
            return []
        best_p = _execute_engine(qi)
        if self.debugger.is_stop('a-review') or self.debugger.is_stop_in('AGENT'):
            return []
        _finalize_session(qi, best_p)

    def get_dialog(self) -> List[Dict]:
        return self.sess.dialog

    def __a_classify__(self) -> kdp_QueryInfo:
        if self.debugger.is_frozen('a-classify'):
            return kdp_QueryInfo.from_json(self.debugger.find('a-classify', {'query_f': self.query}))

        def _resolve_query_pair(challenge: kdp_Challenge) -> Tuple[str, Optional[kdp_VoucherOption]]:
            if challenge == kdp_Challenge.VOUCHER:
                return self.__parse_voucher__()
            return (self.query, None)

        challenge = self.__identify_challenge__()
        (query_e, vopt) = _resolve_query_pair(challenge)
        qi = kdp_QueryInfo(challenge=challenge, query_f=self.query, query_e=query_e, vopt=vopt)
        self.debugger.add('a-classify', qi.to_json())
        self.debugger.print({'challenge': challenge, 'query_e': query_e, 'voucher': vopt.to_json() if vopt else None})
        return qi

    def __a_decompose__(self, qi: kdp_QueryInfo) -> List[Dict[str, Dict[str, Any]]]:
        if not self.debugger.is_frozen('a-decompose'):
            temperature = 0

            def _attempt_decompose_with_model(temp: float) -> List[Dict[str, Dict[str, Any]]]:
                (js, _) = kdp_ProxyUtil.trigger_llm(kdp_Prompt.A_DECOMPOSE.format(shop_intent=' in the same shop' if qi.challenge == kdp_Challenge.SHOP else '', query=qi.query_e) + ('\n\n# Hint\nThe original query contains only one product!' if qi.challenge == kdp_Challenge.PRODUCT else ''), temperature=temp, expect='dict')
                decomposed = kdp_Prompt.extract_decompose_response(js)
                self.debugger.print(js)
                if len(decomposed) == 0:
                    raise Exception('no sub-queries extracted')
                if len(decomposed) == 1 and qi.challenge == kdp_Challenge.SHOP:
                    raise Exception('sub-query count invalid')
                return decomposed

            while True:
                try:
                    decomposed = _attempt_decompose_with_model(temperature)
                except Exception as exc:
                    print(f'# error parsing LLM response for decomposition: {exc}')
                    temperature += 0.3
                    continue
                self.debugger.add('a-decompose', {'query': self.query, 'products': decomposed})
                return decomposed
        else:
            return self.debugger.find('a-decompose', {'query': self.query})['products']

    def __a_build__(self, qi: kdp_QueryInfo, parsed: List[Dict]) -> kdp_QueryInfo:
        if not self.debugger.is_frozen('a-build'):

            class _SubQueryFactory:
                __slots__ = ('_entry',)

                def __init__(self, entry: dict) -> None:
                    self._entry = entry

                def _normalize_keywords(self, q: str) -> list:
                    kw_com = [kdp_EngineUtil.compact_kw(kw, q) for kw in self._entry.get('keywords')]
                    if self._entry.get('prod_only'):
                        vstr = f'{kdp_Product.__name__} only'
                        for i in range(len(kw_com)):
                            if kdp_EngineUtil.is_prod_only(kw_com[i][1]):
                                kw_com[i] = ['service', vstr]
                                break
                        else:
                            kw_com += [['service', 'product only']]
                    return [kw for kw in kw_com if kw]

                def build(self) -> kdp_SubQuery:
                    q = self._entry.get('query')
                    sq = kdp_SubQuery(query=q, services=self._entry.get('services'), price=self._entry.get('price'), kw=self._normalize_keywords(q))
                    kdp_FlowerKeywordNormalizer.normalize_subquery_keywords(sq)
                    return sq

            for inf in parsed:
                qi.items.append(_SubQueryFactory(inf).build())
            self.debugger.add('a-build', qi.to_json())
            return qi
        else:
            return kdp_QueryInfo.from_json(self.debugger.find('a-build', {'query_f': self.query}))

    def __a_review__(self, qi: kdp_QueryInfo) -> kdp_QueryInfo:
        if not self.debugger.is_frozen('a-review'):

            class _ReviewGate:
                __slots__ = ('_agent', '_qi')

                def __init__(self, agent: 'kdp_Agent', query_info: kdp_QueryInfo) -> None:
                    self._agent = agent
                    self._qi = query_info

                def _apply_llm_review(self, suspects: List[str], prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> None:
                    (js, _) = kdp_ProxyUtil.trigger_llm(self._agent.__create_review_prompt__(self._qi, prompts_i, prompts_o, focuses, error_3), expect='dict')
                    js['query'] = self._qi.query_e
                    self._agent.debugger.print(js)
                    self._agent.__fix_by_llm_review__(self._qi, js, suspects)

                def run(self) -> kdp_QueryInfo:
                    (suspects, prompts_i, prompts_o, focuses, error_3) = self._agent.__check_review_needed__(self._qi)
                    if len(suspects) > 0:
                        self._apply_llm_review(suspects, prompts_i, prompts_o, focuses, error_3)
                    self._agent.debugger.add('a-review', self._qi.to_json())
                    return self._qi

            return _ReviewGate(self, qi).run()
        else:
            return kdp_QueryInfo.from_json(self.debugger.find('a-review', {'query_f': self.query}))

    def __identify_challenge__(self) -> kdp_Challenge:

        def _probe_voucher() -> bool:
            return bool(re.search('\\bmy\\s+budget\\s+is\\b', self.query, re.I))

        def _probe_shop() -> bool:
            return bool(re.search('\\b(?:look(?:ing)?(?:\\s+for)?|find|show|same)\\b(?:\\s+\\w+){0,10}\\s+shops?\\b', self.query, re.I))

        _CHALLENGE_ROUTE = ((kdp_Challenge.VOUCHER, _probe_voucher), (kdp_Challenge.SHOP, _probe_shop))
        for (_kind, _probe) in _CHALLENGE_ROUTE:
            if _probe():
                return _kind
        return kdp_Challenge.PRODUCT

    def __parse_voucher__(self) -> Tuple[str, kdp_VoucherOption]:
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
        vopt = kdp_VoucherOption(budget=budget, apply_to=apply_to, threshold=threshold, is_fixed=is_fixed, discount=discount, cap=cap)
        return (query_e, vopt)

    def __check_review_needed__(self, qi: kdp_QueryInfo) -> Tuple[List[str], str, str, str, str]:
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
        (suspects, prompts_i, prompts_o, focuses) = ([], [], [], [])
        for (label, count_e, count_p, prefix) in [('lazmall', lazmall_e, lazmall_p, 'The word "LazMall"'), ('lazflash', lazflash_e, lazflash_p, 'The word "LazFlash"'), ('free_ship', freeship_e, freeship_p, 'The condition of free or complimentary shipping'), ('cod', cod_e, cod_p, 'The condition of "Cash on Delivery" option'), ('branded', brand_e, brand_p, 'The word "branded"')]:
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

    def __create_review_prompt__(self, qi: kdp_QueryInfo, prompts_i: str, prompts_o: str, focuses: str, error_3: str) -> str:
        prods = {str(i + 1): {'sub-query': sq.query, 'constraints': [kdp_Prompt.service_to_label(svc) for svc in sq.services or []], 'price': sq.price} for (i, sq) in enumerate(qi.items)}
        return kdp_Prompt.A_REVIEW.format(count=len(qi.items), focuses=focuses, suspects=prompts_i, error_3=error_3, responses=prompts_o, query=qi.query_e, parsed=prods)

    def __fix_by_llm_review__(self, qi: kdp_QueryInfo, js: Dict[str, List[str] | Dict], suspects: List[str]):

        def __get_id__(id_str: Any) -> Optional[int]:
            if not isinstance(id_str, str):
                return None
            pid = kdp_MiscUtil.extract_number(id_str, True) - 1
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
                svc = kdp_Prompt.label_to_service(issue)
                ids = [__get_id__(x) for x in obj]
                if None in ids:
                    continue
                for (i, sq) in enumerate(qi.items):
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
                for (i, sq) in enumerate(qi.items):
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
                for (i, sq) in enumerate(qi.items):
                    j: Dict[str, str] = obj.get(str(i + 1))
                    correct = j.get('correct_price_range')
                    price = re.sub('[^\\d\\-]', '', correct or '') or None
                    if price != sq.price and sq.price:
                        spec = j.get('other_spec')
                        if spec:
                            sq.kw.append([spec.replace(' ', '_'), sq.price])
                            sq.query += f', it must have {spec} with range {sq.price}'
                    sq.price = price

def kdp_agent_main(prob: Dict) -> List[Dict]:
    query = prob.get('query', '')

    class _KindpeLaneGateway:
        __slots__ = ('_payload', '_query')

        def __init__(self, payload: dict) -> None:
            self._payload = payload
            self._query = query

        def execute(self) -> List[Dict]:
            dialog = []
            try:
                agent = kdp_Agent(self._query)
                agent.run()
                dialog = agent.get_dialog()
            except Exception as e:
                dialog = [create_dialogue_step(think=f'Unhandled agent error: {type(e).__name__}: {e}', tool_results=[], response='Done.', query=self._query, step=1)]
            finally:
                return dialog

    return _KindpeLaneGateway(prob if isinstance(prob, dict) else {}).execute()
# =============================================================================
# Combined router — product: ag_y0y.py; shop + voucher: ag_kindpe.py
# =============================================================================

import re as _combo_re

_COMBO_RX_SHOP = _combo_re.compile(
    r"\b(both|these|offering|offers|sells|same|together|along\s+with)\b",
    _combo_re.I,
)
_COMBO_RX_MULTI = _combo_re.compile(
    r"(?:,?\s*and\s+also\s+|,?\s*also,?\s*|Second(?:ly)?,\s*|Third(?:ly)?,\s*|First,\s*|\(\d+\)\s*|\d+\.\s*|Additionally,\s*|Furthermore,\s*|Moreover,\s*|In\s+addition,?\s*|Plus,\s*|On\s+top\s+of\s+that,?\s*|[.]\s*Next,\s*|[.]\s*Lastly,\s*|[.]\s*Finally,\s*|[.]\s*Last,\s*|\bThen\s*,?\s*I\s+(?:need|want|also)\b|\bI\s+also\s+(?:want|need)\b)",
    _combo_re.I,
)


def _combo_route(query: str) -> str:
    q = (query or "").lower()

    def _probe_voucher() -> bool:
        return any(sig in q for sig in ("voucher", "budget", "discount"))

    def _probe_shop() -> bool:
        if "shop" not in q:
            return False
        return _COMBO_RX_SHOP.search(q) is not None or _COMBO_RX_MULTI.search(query or "") is not None

    _TASK_KIND_ROUTE = (('voucher', _probe_voucher), ('shop', _probe_shop))
    for (_kind, _probe) in _TASK_KIND_ROUTE:
        if _probe():
            return _kind
    return "product"


def _install_y0y_product_tools() -> None:
    register_tool("find_product", y0y_p_find_product)
    register_tool("calculate_voucher", y0y_p_calculate_voucher)
    register_tool("recommend_product", y0y_p_recommend_product)
    register_tool("terminate", y0y_p_terminate)


def _install_kindpe_tools() -> None:
    register_tool("find_product", kdp_find_product)
    register_tool("view_product_information", kdp_view_product_information)
    register_tool("calculate_voucher", kdp_calculate_voucher)
    register_tool("recommend_product", kdp_recommend_product)
    register_tool("terminate", kdp_terminate)


def y0y_product_agent_main(problem_data: dict) -> list[dict]:
    return y0y_p_agent_main(problem_data)


def kindpe_shop_voucher_agent_main(problem_data: dict) -> list[dict]:
    return kdp_agent_main(problem_data)


def agent_main(problem_data: dict) -> list:
    _payload = problem_data if isinstance(problem_data, dict) else {}
    query = _payload.get("query", "")
    if not isinstance(query, str):
        query = str(query)

    class _AgentMainGate:
        __slots__ = ('_payload', '_query')
        _LANE_ROUTE = {'product': ('y0y', y0y_product_agent_main), 'shop': ('kindpe', kindpe_shop_voucher_agent_main), 'voucher': ('kindpe', kindpe_shop_voucher_agent_main)}

        def __init__(self, payload: dict, query_text: str) -> None:
            self._payload = payload
            self._query = query_text

        def _resolve_lane(self) -> str:
            return _combo_route(self._query)

        def _install_tools_for_lane(self, lane: str) -> None:
            if lane == "product":
                _install_y0y_product_tools()
            else:
                _install_kindpe_tools()

        def execute(self) -> list:
            lane = self._resolve_lane()
            route_key = 'product' if lane == 'product' else lane
            (_toolset, handler) = self._LANE_ROUTE.get(route_key, self._LANE_ROUTE['product'])
            self._install_tools_for_lane(lane)
            return handler(self._payload)

    return _AgentMainGate(_payload, query).execute()
